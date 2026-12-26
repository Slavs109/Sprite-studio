"""Sculpt-style peasant, traced from the atlas. Coordinates come from a 5x crop of the reference
(750x900 px), so shapes can be checked against it point by point.
    python 3D/tools/hero.py compare|turn"""
import math, sys
from pathlib import Path
import bpy, bmesh
from mathutils import Vector, Matrix, noise
LIB = Path(__file__).resolve().parents[1]
YAW = math.radians(18)

def lin(h):
    return tuple(((int(h[i:i+2],16)/255)**2.2) for i in (0,2,4)) + (1,)
def mat(name, color, rough=.5, metal=0.0, sss=0.0, bump=0.0, spec=.4):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(color); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["Specular IOR Level"].default_value = spec
    if sss:
        b.inputs["Subsurface Weight"].default_value = 1; b.inputs["Subsurface Scale"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (1, .45, .25)
    if bump:
        tex = nt.nodes.new("ShaderNodeTexNoise"); tex.inputs["Scale"].default_value = 70
        co = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(co.outputs["Object"], tex.inputs["Vector"])
        bn = nt.nodes.new("ShaderNodeBump"); bn.inputs["Strength"].default_value = bump; bn.inputs["Distance"].default_value = .02
        nt.links.new(tex.outputs["Fac"], bn.inputs["Height"]); nt.links.new(bn.outputs["Normal"], b.inputs["Normal"])
    return m

def obj(name, bm, material):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    me.materials.append(material)
    for p in me.polygons: p.use_smooth = True
    return o

def apply(o, kind, **kw):
    m = o.modifiers.new(kind, kind)
    for k, v in kw.items(): setattr(m, k, v)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=m.name)

def fuse(parts, name, voxel=.012, smooth=4, factor=.6):
    """Join overlapping pieces into one clay-like surface."""
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1: bpy.ops.object.join()
    o = parts[0]; o.name = name
    apply(o, "REMESH", mode="VOXEL", voxel_size=voxel, use_smooth_shade=True)
    if smooth: apply(o, "SMOOTH", iterations=smooth, factor=factor)
    return o

def supere(center, radii, material, n=2.0, seg=64, rings=48, shape=None, name="s"):
    """Superellipsoid: n=2 ellipsoid, higher = boxier."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1)
    for v in bm.verts:
        d = v.co.normalized()
        k = (abs(d.x)**n + abs(d.y)**n + abs(d.z)**n) ** (-1/n)
        p = Vector((d.x*k*radii[0], d.y*k*radii[1], d.z*k*radii[2]))
        if shape: p = shape(p)
        v.co = p + Vector(center)
    return obj(name, bm, material)

def tube(path, material, seg=20, name="t", flat=1.0, normal=None):
    """path: [(point, radius)], smoothly interpolated, round ends."""
    pts = []
    n = len(path)
    for i in range(n-1):
        p0 = path[max(0,i-1)]; p1 = path[i]; p2 = path[i+1]; p3 = path[min(n-1,i+2)]
        for s in range(8):
            t = s/8
            def cr(a,b,c,d): return .5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3)
            pts.append((cr(Vector(p0[0]),Vector(p1[0]),Vector(p2[0]),Vector(p3[0])), max(.004, cr(p0[1],p1[1],p2[1],p3[1]))))
    pts.append((Vector(path[-1][0]), path[-1][1]))
    bm = bmesh.new(); loops = []
    def frame(i):
        a = pts[max(0,i-1)][0]; b = pts[min(len(pts)-1,i+1)][0]
        d = (b-a).normalized()
        up = Vector(normal) if normal else Vector((0,0,1) if abs(d.z) < .9 else (0,1,0))
        w = d.cross(up).normalized(); h = w.cross(d).normalized()
        return d, w, h
    def ring(c, r, w, h):
        return [bm.verts.new(c + w*(math.cos(a)*r) + h*(math.sin(a)*r*flat)) for a in (2*math.pi*k/seg for k in range(seg))]
    for end, sign in ((0,-1),):
        d, w, h = frame(0); c, r = pts[0]
        for e in (1.2, .8, .4):
            loops.append(ring(c - d*math.sin(e)*r*.8, r*math.cos(e), w, h))
    for i, (c, r) in enumerate(pts):
        d, w, h = frame(i); loops.append(ring(c, r, w, h))
    d, w, h = frame(len(pts)-1); c, r = pts[-1]
    for e in (.4, .8, 1.2):
        loops.append(ring(c + d*math.sin(e)*r*.8, r*math.cos(e), w, h))
    for a, b in zip(loops, loops[1:]):
        for k in range(seg):
            bm.faces.new((a[k], a[(k+1)%seg], b[(k+1)%seg], b[k]))
    bm.faces.new(list(reversed(loops[0]))); bm.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj(name, bm, material)

def P(px, py, y):
    """Model point that lands on reference pixel (px, py) at depth y after the 3/4 turn."""
    X, Z = (px-395)/400, (895-py)/400
    return Vector(((X + y*math.sin(YAW))/math.cos(YAW), y, Z))

# ------------------------------------------------------------------ tracing: outlines in atlas pixels, inflated in 3D
TILT, CZ = math.radians(5), 1.1125

def world(px, py, y):
    """The point at depth y that the compare camera shows on atlas pixel (px, py)."""
    X = ((px-395)/400 + y*math.sin(YAW))/math.cos(YAW)
    Z = CZ + ((895-py)/400 - CZ - y*math.sin(TILT))/math.cos(TILT)
    return Vector((X, y, Z))

def on_head(px, py):
    for i in range(400):
        y = -.65 + i*.002
        p = world(px, py, y)
        if abs(p.x) < .53 and abs(p.z-HC.z) < .47 and y >= face_y(p.x, p.z): return y
    return 0.0

def on_hair(px, py):
    best, by = 9.0, 0.0
    for i in range(180):
        y = -.55 + i*.005
        p = world(px, py, y)
        v = abs(p.x/.545)**2.3 + abs((y-.09)/.47)**2.3 + abs((p.z-1.62)/.41)**2.3
        if v <= 1: return y
        if v < best: best, by = v, y
    return by

def on_torso(px, py):
    p = world(px, py, -.22)
    return -.262 if p.z < .9 else -.262 + (p.z-.9)*.55

def smooth_loop(pts, n=8):
    out = []
    m = len(pts)
    for i in range(m):
        a, b, c, d = (Vector(pts[(i+k-1) % m]) for k in range(4))
        for j in range(n):
            t = j/n
            out.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return out

def pillow(name, outline, material, surf, lift=.0, front=.05, back=.05, round_px=28, step=4, sharp=False):
    """Inflate a traced outline: rounded in the middle, thin at the rim, draped on surf(px, py)."""
    from mathutils.geometry import delaunay_2d_cdt, intersect_point_line
    loop = [Vector((v.x, v.y)) for v in (Vector((q[0], q[1], 0)) for q in (outline if sharp else smooth_loop(outline)))]
    def dist(q):
        best = 1e9
        for a, b in zip(loop, loop[1:]+loop[:1]):
            h, t = intersect_point_line(q, a, b)
            h = a if t < 0 else b if t > 1 else h
            best = min(best, (q-h).length)
        return best
    def inside(q):
        c = False
        for a, b in zip(loop, loop[1:]+loop[:1]):
            if (a.y > q.y) != (b.y > q.y) and q.x < a.x + (q.y-a.y)*(b.x-a.x)/(b.y-a.y): c = not c
        return c
    xs, ys = [v.x for v in loop], [v.y for v in loop]
    pts = list(loop)
    y = min(ys)
    while y < max(ys):
        x = min(xs)
        while x < max(xs):
            q = Vector((x, y))
            if inside(q) and dist(q) > step*.7: pts.append(q)
            x += step
        y += step
    n = len(loop)
    verts, _, faces, orig, _, _ = delaunay_2d_cdt(pts, [], [list(range(n))], 1, 1e-4)
    ds = [dist(v) for v in verts]
    base = [surf(v.x, v.y) for v in verts]
    bm = bmesh.new()
    def side(sign, amp):
        out = []
        for v, d, b in zip(verts, ds, base):
            t = min(1.0, d/round_px)
            h = math.sqrt(max(0, t*(2-t)))
            out.append(bm.verts.new(world(v.x, v.y, b - lift + sign*amp*h)))
        return out
    f, k = side(-1, front), side(1, back)
    for tri in faces:
        bm.faces.new([f[i] for i in tri]); bm.faces.new([k[i] for i in reversed(tri)])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0008)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = obj(name, bm, material)
    if name == "Clump":
        apply(o, "REMESH", mode="VOXEL", voxel_size=.008, use_smooth_shade=True)
        apply(o, "SMOOTH", iterations=6, factor=.6)
    return o

def oval(cx, cy, rx, ry, n=2.0, k=28):
    out = []
    for i in range(k):
        a = 2*math.pi*i/k; c, s = math.cos(a), math.sin(a)
        q = (abs(c)**n + abs(s)**n)**(-1/n)
        out.append((cx + rx*c*q, cy + ry*s*q))
    return out

# ------------------------------------------------------------------ head
HC, HR, HN = Vector((0, 0, 1.49)), Vector((.505, .455, .475)), 2.35
def cheeks(p):
    low = max(0.0, 1 - ((p.z + .20)/.22)**2)
    p.x *= 1 + .055*low
    if p.z < -.25: p.x *= 1 - .9*(-.25-p.z)**1.3
    return p
def face_y(x, z):
    q = cheeks(Vector((1, 0, z-HC.z))).x
    t = 1 - abs(x/(HR.x*q))**HN - abs((z-HC.z)/HR.z)**HN
    return -HR.y * max(.02, t)**(1/HN)

def head():
    skin = mat("skin", "ffb272", .46, spec=.3)
    parts = [supere(HC, HR, skin, HN, shape=cheeks)]
    o = fuse(parts, "Head", .011, 3)
    ear_y = lambda px, py: -.055
    pillow("Ear", [(150,368),(170,340),(196,336),(218,352),(234,385),(232,425),(214,446),(188,444),(162,425),(148,398)], skin, ear_y, front=.055, back=.09, round_px=20)
    pillow("EarIn", [(176,368),(194,356),(210,366),(218,392),(214,420),(202,424),(206,398),(198,378),(184,374),(170,388)], mat("inner", "d9713f", .5), ear_y, lift=.056, front=.012, back=.02, round_px=9)
    eye = mat("eye", "140a08", .24, spec=.2); white = mat("glint", "ffffff", .3); brow = mat("brow", "35190e", .55)
    for ex, rx, gx in ((366, 24, 376), (519, 20, 525)):
        pillow("Eye", oval(ex, 326, rx, 50, 2.7), eye, on_head, lift=.006, front=.022, back=.02, round_px=20)
        pillow("Glint", oval(gx, 297, 7, 9), white, on_head, lift=.030, front=.006, back=.006, round_px=6, step=3)
    pillow("BrowL", [(313,272),(320,252),(343,237),(372,234),(394,248),(391,267),(370,257),(346,257),(326,274)], brow, on_head, lift=.008, front=.022, back=.02, round_px=10, step=3)
    pillow("BrowR", [(491,256),(500,244),(521,240),(541,250),(551,275),(537,270),(521,260),(498,264)], brow, on_head, lift=.008, front=.022, back=.02, round_px=10, step=3)
    pillow("Mouth", [(413,414),(431,419),(449,421),(467,418),(485,412),(470,423),(450,426),(429,424)], mat("mouth", "c4622e", .5), on_head, lift=.004, front=.008, back=.01, round_px=6, step=3)
    return o

# ------------------------------------------------------------------ hair: thick tufts traced from the atlas
def tuft(a, b, c, r, material, flat=.55):
    """A broad leaf-shaped clump with a soft centre ridge and a pointed tip. Kept as its own mesh
    so the creases between clumps stay visible, as in the atlas."""
    mid = (a+b+c)/3
    out = (mid - Vector((0,.05,1.55))).normalized()
    ab, bc = a.lerp(b, .55), b.lerp(c, .5)
    R = r*1.30
    o = tube([(a, R*.62), (ab, R*.98), (b, R), (bc, R*.66), (c, .006)], material, 24, flat=.46, normal=tuple(out))
    for v in o.data.vertices:       # ridge: lift the outer side along the centre line
        p = v.co.copy()
        pts = [a, ab, b, bc, c]
        best = min((((p - (u + (w-u)*max(0, min(1, (p-u).dot(w-u)/max(1e-9, (w-u).length_squared))))), u) for u, w in zip(pts, pts[1:])), key=lambda q: q[0].length)[0]
        d = best.length
        if d > 1e-5 and best.dot(out) > 0:
            v.co = p + out * (.022 * max(0, best.dot(out)/d)**5)
    return o

def hair():
    m = mat("hair", "6a3a26", .66, spec=.18, bump=.02)
    parts = [supere((0, .16, 1.66), (.47,.39,.345), m, 2.3)]
    parts.append(supere((0, .215, 1.53), (.455,.325,.305), m, 2.2))
    hull = lambda px, py: min(on_hair(px, py), on_head(px, py) - .02 if on_head(px, py) else 9)
    def clump(pts, lift, front=.095, round_px=36):
        return pillow("Clump", pts, m, hull, lift=lift, front=front*1.15, back=.085, round_px=round_px, step=5)
    clump([(68,232),(120,180),(158,122),(215,88),(262,75),(280,48),(400,42),(475,50),(490,80),(560,82),(610,100),(600,140),(630,180),(664,232),(625,245),(632,300),(628,335),(604,345),(588,398),(572,330),(545,255),(500,215),(440,200),(360,215),(300,262),(262,320),(245,345),(232,335),(195,322),(150,340),(143,400),(150,420),(128,405),(104,388),(68,384),(62,330),(95,262),(70,245)], -.02, .03, 40)
    pillow("Clump", [(100,340),(160,315),(225,330),(250,400),(252,450),(232,480),(185,474),(140,452),(108,405)], m, lambda px, py: .13, front=.10, back=.09, round_px=40, step=5)
    clump([(548,238),(592,280),(602,350),(588,400),(570,368),(560,300)], .02, .05, 22)
    clump([(228,170),(180,214),(138,235),(106,268),(84,305),(63,384),(108,376),(150,328),(198,292),(228,252),(236,200)], .045)
    clump([(498,182),(560,198),(610,238),(634,300),(626,342),(602,348),(574,298),(540,240)], .045)
    clump([(152,142),(172,122),(202,93),(262,80),(302,98),(312,126),(250,134),(200,148)], .045, .13, 26)
    clump([(256,92),(276,48),(326,44),(348,70),(332,100),(342,128),(300,122),(262,112)], .05, .13, 26)
    clump([(470,84),(545,77),(614,98),(596,128),(560,152),(500,142),(468,112)], .05, .13, 26)
    clump([(486,128),(560,138),(602,174),(668,236),(620,242),(576,218),(530,192),(492,166)], .07)
    clump([(318,96),(346,56),(400,43),(470,50),(484,90),(472,112),(420,100),(370,106),(330,128)], .08, .13, 26)
    clump([(348,118),(300,112),(232,128),(170,158),(118,196),(62,236),(108,248),(160,242),(228,204),(298,172),(350,142)], .09)
    clump([(350,128),(344,178),(322,214),(280,254),(228,288),(220,246),(226,196),(258,158),(300,132)], .11)
    clump([(214,258),(264,262),(270,308),(262,350),(253,392),(232,376),(214,332),(204,290)], .11, .055, 22)
    clump([(340,138),(388,100),(450,106),(492,140),(482,194),(446,226),(418,252),(396,226),(362,192),(344,166)], .13, .085)
    clump([(470,140),(520,160),(552,205),(556,262),(528,232),(492,206),(468,180)], .09, .06, 24)

    # back, for the turnaround: big clumps swirling out of one crown point, as in the atlas
    def S(az, el, grow=1.0):     # point on the hair's outer surface; az 90 = straight back
        az, el = math.radians(az), math.radians(el)
        return Vector((.515*math.cos(el)*math.cos(az)*grow, .125 + .445*math.cos(el)*math.sin(az)*grow, 1.675 + .375*math.sin(el)*grow))
    for az0, el0, az1, el1, az2, el2, r in (
            (90,80, 55,48, 22,30, .15), (90,82, 92,45, 62,8, .16), (90,80, 128,46, 156,22, .15),
            (60,45, 52,8, 30,-28, .13), (95,35, 100,0, 80,-40, .15), 
            (40,28, 36,0, 26,-24, .10), 
            (75,0, 66,-18, 56,-30, .11), (112,2, 116,-18, 108,-32, .12)):
        parts.append(tuft(S(az0, el0, .90), S(az1, el1, .98), S(az2, el2, .95), r, m, .5))
    for o in parts: o.scale = (.975, 1, .975); o.location.z = .036

# ------------------------------------------------------------------ body
def shell(rows, material, gap=None, seg=72, thick=0.0, name="shell"):
    """Lofted surface. rows: [(z, rx, ry)]; gap(z) = half-angle left open at the front."""
    fine = []
    for (z0,a0,b0), (z1,a1,b1) in zip(rows, rows[1:]):
        for s in range(6):
            t = s/6; fine.append((z0+(z1-z0)*t, a0+(a1-a0)*t, b0+(b1-b0)*t))
    fine.append(rows[-1])
    bm = bmesh.new(); grid = []
    for z, rx, ry in fine:
        g = gap(z) if gap else 0.0
        row = []
        for k in range(seg+1):
            a = -math.pi/2 + g + (2*math.pi - 2*g)*k/seg
            c, s = math.cos(a), math.sin(a)
            q = (abs(c)**2.5 + abs(s)**2.5) ** (-1/2.5)
            row.append(bm.verts.new((rx*c*q, ry*s*q, z)))
        grid.append(row)
    for a, b in zip(grid, grid[1:]):
        for k in range(seg): bm.faces.new((a[k], a[k+1], b[k+1], b[k]))
    if not gap:
        for row, flip in ((grid[0], True), (grid[-1], False)):
            bm.faces.new(list(reversed(row[:-1])) if flip else row[:-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0005)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = obj(name, bm, material)
    if thick:
        apply(o, "SOLIDIFY", thickness=thick, offset=1.0)
        apply(o, "BEVEL", width=thick*.45, segments=3, limit_method="ANGLE")
    return o

def body():
    shirt = mat("shirt", "eedfc4", .65, bump=.10); vest = mat("vest", "573528", .55, bump=.18)
    belt = mat("belt", "68391f", .45, bump=.2); gold = mat("gold", "f5b73a", .28, metal=.85)
    pants = mat("pants", "2e3044", .7, bump=.12); boot = mat("boot", "82451f", .36, bump=.15)
    sole = mat("sole", "3c2014", .6); skin = mat("skin", "ffb77a")
    TORSO = [(.44,.335,.245), (.58,.325,.240), (.76,.340,.245), (.91,.335,.228), (1.00,.270,.190), (1.06,.140,.130)]
    shell(TORSO, shirt, name="Shirt")
    out = [(z, rx+.014, ry+.014) for z, rx, ry in TORSO[:-1]]
    shell(out, vest, gap=lambda z: .045 + max(0, z-.58)*1.35, thick=.030, name="Vest")
    skin = mat("skin", "ffb77a")
    pillow("NeckV", [(392,498),(424,490),(458,498),(442,515),(426,530),(408,515)], skin, on_torso, lift=.004, front=.012, back=.03, round_px=10)
    for pts in ([(368,500),(388,496),(412,520),(430,540),(424,556),(398,532)], [(462,496),(482,500),(458,532),(436,556),(430,540),(446,518)]):
        pillow("Collar", pts, shirt, on_torso, lift=.014, front=.018, back=.03, round_px=10, step=3)
    for x in (-1, 1):
        supere((.195*x, -.262, .865), (.024,.014,.024), mat("stud", "c8752c", .35, metal=.7))
    for i in range(3): supere((0, -.262, .80-i*.085), (.016,.010,.016), belt)
    shell([(.455,.372,.282), (.475,.385,.295), (.545,.385,.295), (.565,.372,.282)], belt, name="Belt")
    by, bz = -.300, .505
    for a, b in (((-.090,.070),(.090,.070)), ((.090,.070),(.090,-.070)), ((.090,-.070),(-.090,-.070)), ((-.090,-.070),(-.090,.070))):
        tube([((.115+a[0], by, bz+a[1]), .026), ((.115+b[0], by, bz+b[1]), .026)], gold, 14, flat=.8)
    tube([((.045, by-.012, bz), .013), ((.135, by-.018, bz), .013)], gold, 8)
    # hips and short legs
    hips = [supere((0,0,.40), (.305,.225,.115), pants, 2.6)]
    for x in (-1, 1): hips.append(tube([((.155*x,0,.42), .140), ((.185*x,-.005,.19), .128)], pants))
    fuse(hips, "Pants", .010, 3)
    for x in (-1, 1):
        def flat_sole(p):
            if p.z < -.062: p.z = -.062 + (p.z+.062)*.12
            if p.y > 0: p.y *= .72
            return p
        toe = supere((.232*x,-.058,.086), (.205,.250,.108), boot, 2.3, shape=flat_sole)
        ankle = tube([((.215*x,.0,.110), .150), ((.205*x,.0,.150), .140)], boot)
        fuse([toe, ankle], f"Boot{x}", .009, 3)
        pass
        supere((.232*x,-.060,.022), (.182,.228,.020), sole, 3.0, shape=lambda p: Vector((p.x, p.y*(.74 if p.y > 0 else 1), p.z)))
        # arms: puffed short sleeve, rolled cuff, chunky forearm and fist
        sl = [supere((.305*x,0,.915), (.130,.140,.115), shirt),
              tube([((.305*x,0,.915), .112), ((.430*x,0,.800), .146), ((.495*x,-.005,.685), .133)], shirt)]
        fuse(sl, f"Sleeve{x}", .009, 4)
        tube([((.480*x,-.004,.710), .146), ((.503*x,-.006,.660), .146)], shirt)
        arm = [tube([((.488*x,-.005,.68), .100), ((.530*x,-.015,.560), .112), ((.545*x,-.025,.480), .095)], skin),
               supere((.552*x,-.035,.425), (.132,.128,.128), skin, 2.4),
               tube([((.495*x,-.085,.470), .050), ((.480*x,-.140,.405), .044)], skin, 14)]
        for i in range(3):
            arm.append(supere(((.525+.012*i)*x, -.135+.012*i, .388+.004*i - .045*(i-1)), (.078,.045,.030), skin))
        fuse(arm, f"Arm{x}", .008, 3)

TINT = {}
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    head(); hair(); body()
    for name, c in TINT.items():
        b = bpy.data.materials[name].node_tree.nodes["Principled BSDF"].inputs["Base Color"]
        b.default_value = (*c, 1)
    root = bpy.data.objects.new("Peasant", None); bpy.context.collection.objects.link(root)
    for o in list(bpy.context.collection.objects):
        if o is not root: o.parent = root
    return root

# ------------------------------------------------------------------ studio lighting like the atlas
def studio(w, h, span, cz, samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
    nt = world.node_tree; out = nt.nodes["World Output"]
    amb = nt.nodes["Background"]; amb.inputs[0].default_value = lin("8d6f86"); amb.inputs[1].default_value = .75
    sc.render.film_transparent = True
    def area(pos, energy, size, color):
        l = bpy.data.lights.new("a", "AREA"); l.energy = energy; l.size = size; l.color = color
        o = bpy.data.objects.new("a", l); sc.collection.objects.link(o); o.location = pos
        o.rotation_euler = (Vector((0,0,1.1))-Vector(pos)).to_track_quat("-Z","Y").to_euler()
    k = max(1.0, span/2.25)
    area((-2.2*k,-3.8,2.7), 225*k, 2.2, (1.0,.80,.58))
    area((.4*k,-4.0,1.2), 34*k, 3.0, (1.0,.76,.55))
    area((3.2*k,-2.2,1.2), 30*k, 3.0, (.80,.80,1.0))
    area((2.4*k,1.9,2.4), 230*k, .9, (1.0,.50,.22))
    area((-2.6*k,2.2,2.0), 70*k, 1.0, (1.0,.70,.50))
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = "ORTHO"; cam.data.ortho_scale = span
    tilt = math.radians(5)
    cam.location = Vector((0,0,cz)) + Vector((0,-math.cos(tilt), math.sin(tilt)))*12
    cam.rotation_euler = (math.radians(90)-tilt, 0, 0)

def shot(path):
    """Render, then lay the cut-out over the atlas's navy backdrop with a soft contact shadow."""
    from PIL import Image, ImageDraw, ImageFilter
    sc = bpy.context.scene; sc.render.filepath = str(path); bpy.ops.render.render(write_still=True)
    fg = Image.open(path).convert("RGBA"); w, h = fg.size
    bg = Image.new("RGBA", (w, h), (21, 20, 32, 255))
    sh = Image.new("RGBA", (w, h)); d = ImageDraw.Draw(sh)
    unit = w / sc.camera.data.ortho_scale if w >= h else h / sc.camera.data.ortho_scale
    feet = h/2 + sc.camera.location.z*unit*.99
    for o in sc.collection.all_objects:
        if o.type == "EMPTY":
            x = w/2 + o.location.x*unit
            d.ellipse((x-.52*unit, feet-.07*unit, x+.52*unit, feet+.07*unit), fill=(0, 0, 0, 170))
    bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(unit*.04))); bg.alpha_composite(fg)
    bg.convert("RGB").save(path)

SAMPLES = dict(skin=[(300,440),(450,225),(530,400),(140,720)], hair=[(300,140),(150,200),(390,150),(100,330),(580,230)],
    vest=[(270,655),(300,585),(505,610)], shirt=[(185,615),(420,585)], belt=[(290,710),(530,710)], pants=[(300,775),(500,775)], boot=[(285,855),(510,855)])

def _lin(img, pts):
    px = []
    for x, y in pts:
        px += list(img.crop((x-7, y-7, x+7, y+7)).getdata())
    return [sorted((q[i]/255)**2.2 for q in px)[len(px)//2] for i in range(3)]

def reference():
    from PIL import Image
    return Image.open(LIB/"references/citizen_atlas.png").convert("RGB").crop((15,105,165,285)).resize((750,900), Image.LANCZOS)

def render_hero(samples):
    root = build(); root.rotation_euler.z = YAW
    studio(750, 900, 2.25, CZ, samples)
    shot(LIB/"previews/_hero.png")
    from PIL import Image
    return Image.open(LIB/"previews/_hero.png").convert("RGB")

def fit():
    """Nudge each material's colour until the render's pixels match the atlas's."""
    import json
    ref = reference(); TINT.clear()
    for it in range(4):
        got = render_hero(12)
        for name, pts in SAMPLES.items():
            cur = TINT.get(name) or list(bpy.data.materials[name].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value)[:3]
            a, b = _lin(ref, pts), _lin(got, pts)
            if cur[0] >= .999 and b[0] < a[0]:
                a = [u*b[0]/a[0] for u in a]
            TINT[name] = [min(1.0, c*max(.6, min(1.6, (u+.004)/(v+.004)))**.8) for c, u, v in zip(cur, a, b)]
    (LIB/"tools/hero_colors.json").write_text(json.dumps(TINT))

def compare():
    import json
    from PIL import Image, ImageDraw
    f = LIB/"tools/hero_colors.json"
    if f.exists(): TINT.update(json.loads(f.read_text()))
    got = render_hero(64); ref = reference()
    s = Image.new("RGB", (1510, 960), (12,12,18)); s.paste(ref, (0,60)); s.paste(got, (760,60))
    d = ImageDraw.Draw(s); d.text((375,30), "Your atlas", fill="white", font_size=32, anchor="mm"); d.text((1135,30), "New model", fill="white", font_size=32, anchor="mm")
    s.save(LIB/"previews/peasant_compare.png"); (LIB/"previews/_hero.png").unlink()

def turn():
    import json
    f = LIB/"tools/hero_colors.json"
    if f.exists(): TINT.update(json.loads(f.read_text()))
    root = build()
    studio(1600, 500, 7.5, 1.09, 40)
    kids = list(root.children)
    for i, a in enumerate((0, 35, 90, 145, 180)):
        r = root if i == 0 else bpy.data.objects.new(f"r{i}", None)
        if i:
            bpy.context.collection.objects.link(r)
            for k in kids:
                c = k.copy(); bpy.context.collection.objects.link(c); c.parent = r
        r.rotation_euler.z = math.radians(a); r.location.x = (i-2)*1.46
    shot(LIB/"previews/peasant_turnaround.png")

if __name__ == "__main__":
    {"compare": compare, "turn": turn, "fit": fit}[sys.argv[1] if len(sys.argv) > 1 else "compare"]()
