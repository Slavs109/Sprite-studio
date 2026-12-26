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
    parts.append(supere((0, face_y(0, 1.315)+.004, 1.315), (.038,.026,.028), skin))
    for x in (-1, 1):
        parts.append(supere((.512*x, .015, 1.31), (.082,.090,.130), skin))
    o = fuse(parts, "Head", .011, 3)
    for x in (-1, 1):   # inner ear
        supere((.572*x, -.018, 1.31), (.030,.040,.070), mat("inner", "e89064", .5))
    eye = mat("eye", "140a08", .22, spec=.22); white = mat("glint", "ffffff", .3)
    brow = mat("brow", "3d2014", .55)
    for x in (-1, 1):
        cx, cz = .185*x, 1.425
        y = face_y(cx, cz)
        rot = Matrix.Rotation(math.atan2(cx, .42)*.85, 3, "Z")
        supere((cx, y+.018, cz), (.072,.042,.124), eye, 2.2, shape=lambda p: rot @ p)
        supere((cx-.016, y-.026, cz+.055), (.013,.006,.018), white)
        pts = [(cx+dx*x, cz+dz) for dx, dz in ((-.088,.158), (-.015,.200), (.082,.180))]
        path = [((px, face_y(px, pz)-.004, pz), r) for (px, pz), r in zip(pts, (.022,.033,.015))]
        tube(path, brow, 12, flat=.6, normal=(cx*1.4, -.8, .1))
        blush = mat("blush", "ff9a6c", .55, spec=.2)
        supere((.295*x, face_y(.295*x, 1.27)+.036, 1.27), (.070,.036,.042), blush,
               shape=lambda p, a=math.atan2(.295*x, .34): Matrix.Rotation(a, 3, "Z") @ p)
    mouth = mat("mouth", "a4442f", .5)
    path = [((x, face_y(x, z)-.003, z), r) for x, z, r in ((-.072,1.205,.005), (-.035,1.190,.008), (.0,1.186,.009), (.04,1.192,.008), (.075,1.212,.005))]
    tube(path, mouth, 10)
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
    m = mat("hair", "6a3a26", .44, spec=.38, bump=.04)
    parts = [supere((0, .125, 1.675), (.505,.430,.360), m, 2.3)]
    parts.append(supere((0, .215, 1.53), (.455,.325,.305), m, 2.2))
    T = lambda a, b, c, r, f=.62: parts.append(tuft(P(*a), P(*b), P(*c), r, m, f))
    # crown
    T((420,150,-.02), (355,58,-.10), (258,74,-.14), .125)
    T((330,150,.05), (400,42,.02), (325,30,-.02), .105)
    T((350,140,-.10), (465,60,-.12), (548,108,-.12), .130)
    T((430,160,.02), (555,95,.02), (622,98,.05), .110)
    T((440,170,-.08), (575,150,-.06), (668,238,-.05), .140)
    T((510,200,.05), (615,240,.08), (640,335,.08), .115)
    T((530,260,.10), (615,330,.12), (585,430,.14), .105)
    T((300,130,-.05), (195,85,-.02), (158,150,.0), .110)
    T((310,145,-.06), (150,135,-.10), (66,232,-.08), .135)
    T((270,190,.02), (130,215,-.02), (62,300,.06), .120)
    T((240,220,.24), (120,295,.28), (135,395,.30), .105)
    T((225,290,.34), (140,370,.36), (200,450,.34), .095)
    # fringe
    T((330,120,-.33), (500,105,-.47), (438,252,-.50), .120, .55)
    T((420,120,-.30), (545,165,-.42), (548,268,-.40), .095, .55)
    T((430,110,-.30), (330,140,-.50), (292,262,-.49), .125, .55)
    T((330,115,-.34), (232,150,-.47), (212,262,-.42), .108, .55)
    T((262,150,-.22), (170,170,-.34), (125,262,-.18), .085)
    T((285,200,-.34), (262,262,-.43), (272,352,-.39), .042)
    T((515,195,-.34), (578,278,-.33), (572,362,-.28), .060)
    # back, for the turnaround: big clumps swirling out of one crown point, as in the atlas
    def S(az, el, grow=1.0):     # point on the hair's outer surface; az 90 = straight back
        az, el = math.radians(az), math.radians(el)
        return Vector((.515*math.cos(el)*math.cos(az)*grow, .125 + .445*math.cos(el)*math.sin(az)*grow, 1.675 + .375*math.sin(el)*grow))
    for az0, el0, az1, el1, az2, el2, r in (
            (90,80, 55,48, 22,30, .15), (90,82, 92,45, 62,8, .16), (90,80, 128,46, 156,22, .15),
            (60,45, 52,8, 30,-28, .13), (95,35, 100,0, 80,-40, .15), (130,38, 130,5, 152,-30, .13),
            (35,28, 24,0, 8,-30, .11), (148,25, 158,-2, 174,-26, .11),
            (75,0, 62,-26, 48,-52, .11), (112,2, 118,-28, 104,-55, .12)):
        parts.append(tuft(S(az0, el0, .96), S(az1, el1, 1.05), S(az2, el2, 1.04), r, m, .5))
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
    for x in (-1, 1):   # collar points and studs
        tube([((.135*x,-.165,1.045), .012), ((.085*x,-.232,.985), .040), ((.018*x,-.262,.905), .007)], shirt, 12, flat=.35, normal=(0,-1,.35))
        supere((.195*x, -.262, .865), (.024,.014,.024), mat("stud", "c8752c", .35, metal=.7))
    supere((0, -.222, .975), (.078,.040,.085), skin)
    for i in range(3): supere((0, -.262, .80-i*.085), (.016,.010,.016), belt)
    shell([(.455,.372,.282), (.475,.385,.295), (.545,.385,.295), (.565,.372,.282)], belt, name="Belt")
    by, bz = -.300, .510
    for a, b in (((-.090,.070),(.090,.070)), ((.090,.070),(.090,-.070)), ((.090,-.070),(-.090,-.070)), ((-.090,-.070),(-.090,.070))):
        tube([((a[0], by, bz+a[1]), .026), ((b[0], by, bz+b[1]), .026)], gold, 14, flat=.8)
    tube([((-.07, by-.012, bz), .013), ((.02, by-.018, bz), .013)], gold, 8)
    # hips and short legs
    hips = [supere((0,0,.40), (.305,.225,.115), pants, 2.6)]
    for x in (-1, 1): hips.append(tube([((.155*x,0,.42), .140), ((.185*x,-.005,.19), .128)], pants))
    fuse(hips, "Pants", .010, 3)
    for x in (-1, 1):
        def flat_sole(p):
            if p.z < -.062: p.z = -.062 + (p.z+.062)*.12
            if p.y > 0: p.y *= .72
            return p
        toe = supere((.208*x,-.058,.088), (.170,.245,.108), boot, 2.3, shape=flat_sole)
        ankle = tube([((.198*x,.0,.135), .143), ((.192*x,.0,.215), .143)], boot)
        fuse([toe, ankle], f"Boot{x}", .009, 3)
        pass
        supere((.208*x,-.060,.024), (.150,.222,.020), sole, 3.0, shape=lambda p: Vector((p.x, p.y*(.74 if p.y > 0 else 1), p.z)))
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

def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    head(); hair(); body()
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
    amb = nt.nodes["Background"]; amb.inputs[0].default_value = lin("8d7f9a"); amb.inputs[1].default_value = .85
    sc.render.film_transparent = True
    def area(pos, energy, size, color):
        l = bpy.data.lights.new("a", "AREA"); l.energy = energy; l.size = size; l.color = color
        o = bpy.data.objects.new("a", l); sc.collection.objects.link(o); o.location = pos
        o.rotation_euler = (Vector((0,0,1.1))-Vector(pos)).to_track_quat("-Z","Y").to_euler()
    k = max(1.0, span/2.25)
    area((-2.2*k,-3.8,2.7), 138*k, 2.4, (1.0,.86,.68))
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

def compare():
    from PIL import Image, ImageDraw, ImageFont
    root = build(); root.rotation_euler.z = YAW
    studio(750, 900, 2.25, 1.125 - .0125, 64)
    shot(LIB/"previews/_hero.png")
    ref = Image.open(LIB/"references/citizen_atlas.png").convert("RGB").crop((15,105,165,285)).resize((750,900), Image.LANCZOS)
    got = Image.open(LIB/"previews/_hero.png").convert("RGB")
    s = Image.new("RGB", (1510, 960), (12,12,18)); s.paste(ref, (0,60)); s.paste(got, (760,60))
    d = ImageDraw.Draw(s); d.text((375,30), "Your atlas", fill="white", font_size=32, anchor="mm"); d.text((1135,30), "New model", fill="white", font_size=32, anchor="mm")
    s.save(LIB/"previews/peasant_compare.png"); (LIB/"previews/_hero.png").unlink()

def turn():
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
    {"compare": compare, "turn": turn}[sys.argv[1] if len(sys.argv) > 1 else "compare"]()
