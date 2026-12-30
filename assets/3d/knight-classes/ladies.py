"""New bodies, faces, hair and outfits for the six women. Same rig, clips, weapons and class colours."""
import bpy, bmesh, math
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree

CL = lambda x, a=0., b=1.: max(a, min(b, x))
SS = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(CL((x - a) / (b - a)))
TAU, RAD = math.tau, math.radians


def spline(pts, t):
    """Smooth curve through points (tuples of any length), t in 0..1."""
    n = len(pts) - 1
    x = CL(t) * n
    i = min(int(x), n - 1)
    x -= i
    a, b, c, d = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n)]
    return [.5 * (2 * q + (r - p) * x + (2 * p - 5 * q + 4 * r - s) * x * x + (3 * q - p - 3 * r + s) * x ** 3) for p, q, r, s in zip(a, b, c, d)]


# ------------------------------------------------------------------ bone weights, by position
def w_bone(b):
    return lambda p: {b: 1}


def w_torso(p):
    a, b = SS(.52, .68, p.z), SS(.84, 1.02, p.z)
    return {"hips": 1 - a, "spine": a * (1 - b), "chest": a * b}


def w_skirt(p):
    t, s = (.92 if p.y < .05 else .72) * (1 - SS(.33, .60, p.z)), SS(-.15, .15, p.x)
    return {"hips": 1 - t, "upperleg.l": t * s, "upperleg.r": t * (1 - s)}


def w_hair(p):
    t = .75 * (1 - SS(.85, 1.25, p.z))
    return {"head": 1 - t, "chest": t}


def w_arm(p):
    e, x = ".l" if p.x > 0 else ".r", abs(p.x)
    a, b, c = SS(.15, .24, x), SS(.39, .51, x), SS(.67, .75, x)
    return {"chest": 1 - a, "upperarm" + e: a * (1 - b), "lowerarm" + e: a * b * (1 - c), "wrist" + e: a * b * c}


def w_leg(p):
    e = ".l" if p.x > 0 else ".r"
    a, b, c, d = SS(.50, .44, p.z) if p.z > .44 else 1, 1 - SS(.24, .34, p.z), 1 - SS(.10, .19, p.z), SS(-.06, -.14, p.y) if p.y > -.14 else 1
    d = CL((-.06 - p.y) / .08)
    c = max(c, d)
    return {"hips": (1 - a) * .5, "upperleg" + e: 1 - (1 - a) * .5 - b, "lowerleg" + e: b * (1 - c), "foot" + e: b * c * (1 - d), "toes" + e: b * c * d}


class Part:
    def __init__(s, lady, name, weight, head=False):
        s.lady, s.name, s.w, s.head, s.bm, s.mats = lady, name, weight, head, bmesh.new(), []

    def _m(s, k):
        if k not in s.mats:
            s.mats.append(k)
        return s.mats.index(k)

    def grid(s, fn, nu, nv, mat, closed=True, thick=0, cap=False):
        """fn(u, v) -> point. mat is a key or fn(u, v) -> key."""
        b = bmesh.new()
        n = nu if closed else nu + 1
        R = [[b.verts.new(fn(i / nu, j / nv)) for i in range(n)] for j in range(nv + 1)]
        for j in range(nv):
            for i in range(nu):
                f = b.faces.new((R[j][i], R[j][(i + 1) % n], R[j + 1][(i + 1) % n], R[j + 1][i]))
                f.material_index = s._m(mat((i + .5) / nu, (j + .5) / nv) if callable(mat) else mat)
        if cap:
            for r in (R[0], R[-1]):
                f = b.faces.new(r)
                f.material_index = s._m(mat(0, 0 if r is R[0] else 1) if callable(mat) else mat)
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5)
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        if thick:
            bmesh.ops.solidify(b, geom=list(b.faces), thickness=thick)
        return s._add(b)

    def _add(s, b):
        me = bpy.data.meshes.new("t")
        b.to_mesh(me)
        b.free()
        s.bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        return s

    def ball(s, at, r, mat, seg=14, rot=None):
        b = bmesh.new()
        r = r if hasattr(r, "__len__") else (r, r, r)
        bmesh.ops.create_uvsphere(b, u_segments=seg, v_segments=max(5, seg * 2 // 3), radius=1,
                                  matrix=Matrix.Translation(at) @ (rot or Matrix()) @ Matrix.Diagonal((*r, 1)))
        for f in b.faces:
            f.material_index = s._m(mat)
        return s._add(b)

    def tube(s, pts, rad, mat, sides=8, steps=0, closed=False):
        rad = list(rad) if hasattr(rad, "__len__") else [rad] * len(pts)
        P = [(*p, r) for p, r in zip(pts, rad)]
        if steps:
            P = [spline(P, i / steps) for i in range(steps + 1)]
        b = bmesh.new()
        import studio_toolkit as tk
        tk.core.tube(b, [p[:3] for p in P], [max(.002, p[3]) for p in P], sides, s._m(mat), closed)
        return s._add(b)

    def ribbon(s, pts, wid, thick, mat, out, sides=10, steps=10, groove=.16, twist=0):
        """A tapered lock of hair or cloth, flat side towards out (a point it faces away from)."""
        P = [spline([(*p, w) for p, w in zip(pts, wid)], i / steps) for i in range(steps + 1)]
        b, rows = bmesh.new(), []
        for i, p in enumerate(P):
            q = V(p[:3])
            t = (V(P[min(i + 1, steps)][:3]) - V(P[max(i - 1, 0)][:3])).normalized()
            c = V(out(q)) if callable(out) else q - V(out)
            n = (c - t * c.dot(t)).normalized()
            a = t.cross(n)
            w = max(.004, p[3])
            h = min(thick, w * .7)
            row = []
            for j in range(sides):
                th = j * TAU / sides + twist * i / steps
                g = 1 + groove * math.cos(3 * th)
                row.append(b.verts.new(q + a * (w * math.cos(th)) + n * (h * g * math.sin(th))))
            rows.append(row)
        for A, B in zip(rows, rows[1:]):
            for j in range(sides):
                b.faces.new((A[j], A[(j + 1) % sides], B[(j + 1) % sides], B[j]))
        b.faces.new(rows[0]); b.faces.new(rows[-1])
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        for f in b.faces:
            f.material_index = s._m(mat)
        return s._add(b)

    def plate(s, outline, at, u, v, thick, mat, bend=0):
        o, u, v = V(at), V(u).normalized(), V(v).normalized()
        w = u.cross(v)
        b = bmesh.new()
        f = [[b.verts.new(o + u * x + v * y + w * (k * thick / 2 - bend * x * x)) for x, y in outline] for k in (-1, 1)]
        n = len(outline)
        b.faces.new(f[0]); b.faces.new(f[1])
        for i in range(n):
            b.faces.new((f[0][i], f[0][(i + 1) % n], f[1][(i + 1) % n], f[1][i]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        for q in b.faces:
            q.material_index = s._m(mat)
        return s._add(b)

    def flower(s, at, out, r, mat, mid="T", n=5):
        o = V(out).normalized()
        a = o.orthogonal().normalized()
        c = o.cross(a)
        for i in range(n):
            d = a * math.cos(i * TAU / n) + c * math.sin(i * TAU / n)
            s.ball(V(at) + d * r * .62, 1, mat, 8, Matrix((d * r * .5, o.cross(d) * r * .42, o * r * .2)).transposed().to_4x4())
        s.ball(V(at) + o * r * .15, r * .24, mid, 8)
        return s

    def done(s, crease=.75):
        L = s.lady
        if s.head:
            s.bm.transform(HEAD)
        me = bpy.data.meshes.new(f"{L.name}_{s.name}")
        s.bm.to_mesh(me)
        s.bm.free()
        for k in s.mats:
            me.materials.append(L.m[k])
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.set_sharp_from_angle(angle=crease)
        o = bpy.data.objects.new(me.name, me)
        L.col.objects.link(o)
        o.parent = L.rig
        G = {}
        for v in me.vertices:
            for b, w in s.w(v.co).items():
                if w > .004:
                    if b not in G:
                        G[b] = o.vertex_groups.new(name=b)
                    G[b].add([v.index], w, "REPLACE")
        o.modifiers.new("Armature", "ARMATURE").object = L.rig
        return o


HEAD = Matrix.Translation((0, 0, 1.285)) @ Matrix.Scale(.90, 4) @ Matrix.Translation((0, 0, -1.235))
MID = V((0, 0, 1.64))


def skull(az, pol, k=1.):
    """Point on the hair volume. az: -90 is the face, 90 the back. pol: degrees down from the crown."""
    a, p = RAD(az), RAD(pol)
    return MID + V((.50 * k * math.cos(a) * math.sin(p), .50 * k * math.sin(a) * math.sin(p) + .012, .475 * k * math.cos(p)))


class Lady:
    def __init__(s, name, keep, colors):
        s.name, s.col = name, bpy.data.collections[name]
        s.rig = next(o for o in s.col.objects if o.type == "ARMATURE")
        nice = name.replace("_F", " F").replace("_", " ")
        key = dict(A="primary", T="trim", L="leather", F="steel", D="dark", G="gem", U="lining", C="cloth", H="hair")
        s.m = {}
        for k, n in key.items():
            s.m[k] = bpy.data.materials.get(f"{nice} {n}") or bpy.data.materials.new(f"{nice} {n}")
        import studio_toolkit as tk
        for k, c in colors.items():
            if k not in s.m:
                s.m[k] = tk.material(f"{nice} {k}", c, .7)
            else:
                s.m[k].diffuse_color = (*c, 1)
                tk.core.bsdf(s.m[k]).inputs["Base Color"].default_value = (*c, 1)
        s.old = {o.name[len(name) + 1:]: o for o in s.col.objects if o.type == "MESH"}
        s.head = next(o for n, o in s.old.items() if n.endswith("_Head"))
        s.arms_src = [o for n, o in s.old.items() if "_Arm" in n]
        s.keep = {k: s.old[k] for k in keep}
        for n, o in s.old.items():
            if o is not s.head and o not in s.arms_src and n not in keep:
                bpy.data.objects.remove(o)
        for n, M in keep.items():
            if M is not None:
                s.keep[n].data.transform(M)

    def part(s, name, w, head=False):
        return Part(s, name, w, head)

    # -------------------------------------------------------------- face
    def face(s, lips=(.42, .07, .08), blush=(.80, .20, .17), eye=1.13, lash=True, skin=None):
        o = s.head
        me = o.data
        o.name = me.name = s.name + "_Face"
        bm = bmesh.new()
        bm.from_mesh(me)
        name = [m.name for m in me.materials]
        drop = ("hair", "clasp", "stud", "lip", "crease")
        bad = [f for f in bm.faces if any(w in name[f.material_index].lower() for w in drop)]
        bmesh.ops.delete(bm, geom=bad, context="FACES")
        sk = {v for f in bm.faces if name[f.material_index].endswith("skin") for v in f.verts}
        fl = {v for f in bm.faces if "brow" in name[f.material_index] for v in f.verts}
        ears = {v for f in bm.faces if name[f.material_index].endswith("ears") for v in f.verts}
        for v in bm.verts:
            p = v.co
            if v in ears:
                sx = 1 if p.x > 0 else -1
                p.x, p.z = sx * (.40 + (abs(p.x) - .415) * .85), 1.55 + (p.z - 1.55) * .85
                continue
            if v not in sk:
                sx = 1 if p.x > 0 else -1
                if v in fl:                                      # slimmer, softly raised brows
                    p.z = 1.785 + (p.z - 1.754) * .62
                    p.x, p.y = p.x * 1.03, p.y - .004
                else:
                    p.x, p.z = sx * (.200 + (abs(p.x) - .195) * eye), 1.612 + (p.z - 1.611) * eye * 1.05
                    p.y -= .006
        for v in bm.verts:                                       # heart-shaped face, small chin, small nose
            p = v.co
            t = CL((1.58 - p.z) / .35)
            k = 1 - .36 * t ** 1.5
            p.x *= k
            p.y = p.y * (1 - .10 * t ** 2) - (.02 * t if p.y < 0 else 0)
            if v in sk:
                p.y -= .042 * math.exp(-(p.x / .040) ** 2 - ((p.z - 1.500) / .038) ** 2) if p.y < 0 else 0
                p.y += .012 * math.exp(-(p.x / .30) ** 2 - ((p.z - 1.62) / .07) ** 2) if p.y < 0 else 0
        bm.to_mesh(me)
        bm.free()
        # blush and lid shadow live in the face's own colour attribute
        col = me.color_attributes.get("Color") or (me.color_attributes[0] if len(me.color_attributes) else None)
        s.skin_color = (.62, .36, .26)
        if col:
            S, n = V((0, 0, 0)), 0
            for f in me.polygons:
                if not me.materials[f.material_index].name.endswith("skin"):
                    continue
                for li in f.loop_indices:
                    i = li if col.domain == "CORNER" else me.loops[li].vertex_index
                    p, c = me.vertices[me.loops[li].vertex_index].co, V(col.data[i].color[:3])
                    if skin:
                        c = V(skin)
                    S += c
                    n += 1
                    if p.y < -.1:
                        for sx in (-1, 1):
                            g = .34 * math.exp(-((p.x - sx * .27) / .085) ** 2 - ((p.z - 1.475) / .05) ** 2)
                            c = c.lerp(V(blush), g)
                    col.data[i].color = (*c, 1)
            s.skin_color = tuple(S / max(1, n))
        # tinted skins multiply that colour: read the tint so the body matches
        m = next(x for x in me.materials if x.name.endswith("skin"))
        for nd in m.node_tree.nodes:
            if nd.type == "MIX" and nd.blend_type == "MULTIPLY":
                s.skin_color = tuple(a * b for a, b in zip(s.skin_color, nd.inputs[7].default_value[:3]))
        import studio_toolkit as tk
        s.m["S"] = tk.material(s.name + " body skin", s.skin_color, .55)
        tk.core.bsdf(m).inputs["Roughness"].default_value = .55
        s.m["lip"] = tk.material(s.name + " lips", lips, .28, coat=.4)
        s.m["ink"] = next(x for x in me.materials if "lashes" in x.name)
        tree = BVHTree.FromPolygons([v.co for v in me.vertices], [list(p.vertices) for p in me.polygons if me.materials[p.material_index] is m])

        def on(x, z, lift=0):
            h = tree.ray_cast(V((x, -2, z)), V((0, 1, 0)))[0]
            return V((x, (h.y if h else -.45) - lift, z))
        q = s.part("Lips", w_bone("head"), True)
        W = .074
        n = 14
        up = lambda t: (.013 + .009 * math.exp(-((abs(t) - .28) / .2) ** 2) - .006 * math.exp(-(t / .12) ** 2)) * (1 - abs(t) ** 2.4)
        lo = lambda t: .021 * (1 - t * t) ** .8
        line = lambda t: 1.408 + .012 * abs(t) ** 2
        for fn, sg in ((up, 1), (lo, -1)):
            q.grid(lambda u, v: (lambda t: on(W * t, line(t) + sg * fn(t) * v, .004 + .012 * math.sin(math.pi * CL(.12 + v * .88)) * (1 - t * t)))(2 * u - 1), n, 5, "lip", closed=False)
        q.tube([on(W * t, line(t), .010) for t in (-1, -.5, 0, .5, 1)], [.002, .003, .003, .003, .002], "ink", 5, 8)
        if lash:
            for sx in (-1, 1):
                for x, z, dx, dz in ((.300, 1.690, .052, .030), (.312, 1.668, .056, .012), (.277, 1.712, .040, .040)):
                    a = on(sx * x, z, .012)
                    q.tube([a, a + V((sx * dx * .55, -.006, dz * .35)), a + V((sx * dx, .004, dz))], [.0085, .006, .001], "ink", 5, 5)
        q.done()
        me.transform(HEAD)
        s.neck()

    def neck(s):
        q = s.part("Neck", lambda p: {"chest": 1 - SS(1.20, 1.30, p.z), "head": SS(1.20, 1.30, p.z)})
        q.grid(lambda u, v: (lambda r, z: V((r * math.cos(u * TAU), r * .92 * math.sin(u * TAU) + .012, z)))(*spline([(.17, 1.165), (.105, 1.205), (.082, 1.25), (.085, 1.33), (.09, 1.38)], v)), 18, 8, "S")
        q.done()

    # -------------------------------------------------------------- body
    PROFILE = [(.46, .285, .245), (.54, .290, .250), (.62, .238, .205), (.70, .190, .165), (.78, .198, .170), (.88, .232, .192), (.97, .250, .200), (1.06, .240, .180), (1.13, .215, .155), (1.18, .165, .125), (1.205, .115, .10)]

    def radius(s, z, az, grow=0):
        P = s.PROFILE
        z = CL(z, P[0][0], P[-1][0])
        i = next(k for k in range(len(P) - 1) if z <= P[k + 1][0] + 1e-9)
        t = (z - P[i][0]) / (P[i + 1][0] - P[i][0])
        rx, ry = [spline([p[1:] for p in P], (i + t) / (len(P) - 1))[k] for k in (0, 1)]
        x, y = (rx + grow) * math.cos(az), (ry + grow) * math.sin(az)
        for sx in (-1, 1):
            if y < 0:
                y -= .062 * math.exp(-((x - sx * .098) / .078) ** 2 - ((z - .955) / (.075 if z < .955 else .10)) ** 2)
        return x, y

    def torso(s, mat, grow=0, z0=.46, z1=1.205, name="Bodice", nu=40, nv=30, fn=None):
        q = s.part(name, w_torso)
        q.grid(lambda u, v: (lambda z: V((*s.radius(z, u * TAU, grow), z)))(z0 + (z1 - z0) * v), nu, nv,
               lambda u, v: mat(math.degrees(math.atan2(math.sin(u * TAU + math.pi / 2), math.cos(u * TAU + math.pi / 2))), z0 + (z1 - z0) * v))
        if fn:
            fn(q)
        return q.done()

    def at(s, z, deg, lift=0):
        """Point on the bodice. deg 0 is the front, positive to her left."""
        az = RAD(deg - 90)
        x, y = s.radius(z, az, lift)
        return V((x, y, z))

    def limbs(s, sleeve="S", glove="S", boot=.27, leg="S", shoe="L", cuff="T", slim=1., heel=True, plate=None):
        q = s.part("Arms", w_arm)
        arm = [(.13, .070), (.20, .074), (.30, .066), (.42, .056), (.50, .057), (.60, .050), (.72, .040), (.76, .040)]
        for sx in (-1, 1):
            q.grid(lambda u, v: (lambda x, r: V((sx * x, r * math.cos(u * TAU), 1.11 - .0 * x + r * math.sin(u * TAU))))(*spline(arm, v)), 14, 20,
                   lambda u, v: (lambda x: sleeve if x < .47 else glove)(spline(arm, v)[0]))
        q.done()
        for o in s.arms_src:                                       # keep the donor hands so every grip still fits
            sx = 1 if sum(v.co.x for v in o.data.vertices) > 0 else -1
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if abs(v.co.x) < .735], context="VERTS")
            c = V((sx * .883, 0, 1.075))
            for v in bm.verts:
                v.co = c + (v.co - c) * .80
                v.co.z += (1.11 - v.co.z) * .25 * SS(.86, .76, abs(v.co.x)) if abs(v.co.x) < .86 else 0
            bm.to_mesh(o.data)
            bm.free()
            o.data.materials.clear()
            o.data.materials.append(s.m[glove])
            o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons))
            o.name = o.data.name = s.name + ("_Hand_L" if sx > 0 else "_Hand_R")
        q = s.part("Legs", w_leg)
        L = [(.50, .118, .150), (.42, .112, .158), (.34, .088, .166), (.28, .076, .170), (.22, .080, .170), (.15, .062, .170), (.09, .054, .170), (.045, .056, .170)]
        for sx in (-1, 1):
            q.grid(lambda u, v: (lambda z, r, x: V((sx * x + (r + (.008 if z < boot else 0)) * math.cos(u * TAU), .012 + (r + (.008 if z < boot else 0)) * math.sin(u * TAU), z)))(*spline(L, v)), 16, 22,
                   lambda u, v: shoe if spline(L, v)[0] < boot else leg, cap=True)
            q.ball((sx * .17, -.075, .052), (.060, .150, .050), shoe, 16)
            q.ball((sx * .17, -.17, .040), (.050, .070, .034), shoe, 12)
            if heel:
                q.tube([(sx * .17, .050, .07), (sx * .17, .062, .002)], [.040, .028], shoe, 10)
            if cuff:
                a = spline(L, CL((.50 - boot) / .455))
                q.grid(lambda u, v: V((sx * .170 + (.094 + .012 * math.sin(v * math.pi)) * math.cos(u * TAU), .012 + (.094 + .012 * math.sin(v * math.pi)) * math.sin(u * TAU), boot - .02 + .035 * v)), 16, 4, cuff, thick=.008)
            if plate:
                q.ball((sx * .17, -.055, .285), (.062, .055, .058), plate, 12)
        q.done()

    def skirt(s, name, prof, mat, hem=None, ruffle=(9, .03), gap=0, back=0, thick=.014, n=72, nv=14, scallop=0, hem_v=.92, wave=0):
        """prof: (z, radius) from the waist down. gap/back: half-angles left open at the front/back."""
        q = s.part(name, w_skirt)
        k, amp = ruffle
        a0, a1 = -90 + gap, 270 - gap
        closed = gap == 0
        n = max(24, int(n * (a1 - a0) / 360))

        def fn(u, v):
            a = RAD(a0 + (a1 - a0) * u)
            z, r = spline(prof, v)
            r += amp * v ** 1.3 * math.cos(k * a + 1.1 * math.sin(2 * a))
            z -= (scallop * abs(math.sin(k * a / 2)) + wave * max(0, math.sin(a))) * v ** 3
            return V((r * math.cos(a), r * .90 * math.sin(a), z))
        q.grid(fn, n, nv, (lambda u, v: hem if hem and (v > hem_v or (gap and (u < .02 or u > .98))) else mat(u, v) if callable(mat) else mat), closed=closed, thick=thick)
        return q.done(1.2)

    def puff(s, x0=.17, x1=.42, r=.125, mat="A", band="T", w=w_arm, ribs=9, flare=0):
        q = s.part("Sleeves", w)
        for sx in (-1, 1):
            q.grid(lambda u, v: (lambda rr, a: V((sx * (x0 + (x1 - x0) * v), rr * math.cos(a), 1.11 + rr * math.sin(a) * 1.02)))(
                .06 + (r - .06) * math.sin(math.pi * CL(v * (.92 if not flare else .55))) ** .6 * (1 + .05 * math.cos(ribs * u * TAU)), u * TAU), 36, 12, mat, thick=.008)
            if band:
                q.tube([(sx * x1, .07 * math.cos(a), 1.11 + .07 * math.sin(a)) for a in (i * TAU / 16 for i in range(16))], .013, band, 8, 0, True)
        return q.done()

    def bell(s, x0=.42, x1=.80, r0=.062, r1=.17, drop=.16, mat="A", trim="T", lining="C"):
        """Long hanging sleeve: narrow at the elbow, falling open at the wrist."""
        q = s.part("Bell_Sleeves", w_arm)
        for sx in (-1, 1):
            def fn(u, v):
                a = u * TAU
                r = r0 + (r1 - r0) * v ** 1.5
                y, z = r * .62 * math.cos(a), r * math.sin(a)
                if z < 0:
                    z *= 1 + drop / r1 * v ** 1.4 * 1.6
                return V((sx * (x0 + (x1 - x0) * v - .03 * v * max(0, math.sin(a))), y, 1.11 + z * (1 if z < 0 else .55)))
            q.grid(fn, 28, 12, lambda u, v: trim if v > .92 else mat, thick=.009)
        return q.done()

    # -------------------------------------------------------------- hair
    def hair(s, bangs="side", length=.95, wave=.03, curls=2.5, volume=1., flare=.0, back=11, sides=None, fringe_z=66, tuck=False, layers=2, tip=.012, hat=0):
        q = s.part("Hair", w_hair, True)

        def lim(az):
            f = math.cos(RAD(az + 90))
            return 54 + 20 * CL((.8 - f) / .35) + 30 * CL((.45 - f) / .4) + 24 * CL((.05 - f) / .9)

        def cap(u, v):
            az = u * 360 - 90
            pol = 2 + (lim(az) - 2) * v
            g = .010 * math.cos(RAD(az) * 22 + 1.2 * math.sin(RAD(az) * 3)) * SS(.1, .5, v)
            return skull(az, pol, 1.03 + g - .10 * SS(.90, 1., v))
        q.grid(cap, 88, 16, "H")
        out = lambda p: V((p.x, p.y, (p.z - 1.62) * .8 if p.z > 1.62 else 0))
        # back: overlapping locks that follow the head, then fall
        for layer in range(layers):
            n = back - layer * 2
            for i in range(n):
                t = (i / (n - 1)) * 2 - 1
                az = 90 + t * (104 - layer * 16)
                a = RAD(az)
                L = length + layer * .10 * (1.65 - length) + .05 * abs(t) ** 2 + .025 * math.sin(i * 2.4)
                w = (.125 if n < 11 else .108) * volume
                P, W = [skull(az, 34, 1.03), skull(az, 62, 1.07), skull(az, 92, 1.08)], [w * .5, w * .9, w]
                m = 6
                for j in range(1, m + 1):
                    k = j / m
                    z = 1.60 + (L - 1.60) * k
                    sw = wave * math.sin(curls * TAU * k + i * 1.7) * SS(0, .35, k)
                    r = (.545 - .13 * SS(0, .5, k) * (0 if L > 1.2 else 1) + flare * k * k + layer * .02) * (1 + .5 * sw)
                    aa = a * 1. + (sw * 1.6) - t * .22 * k * (1 if L < 1.2 else .0)
                    yy = r * math.sin(aa) + .012
                    if L < 1.2:
                        yy = max(yy, .20 - .34 * abs(t) ** 3)
                    P.append(V((r * math.cos(aa) * (1 - .20 * SS(.1, .6, k) * (L < 1.2)), yy, z)))
                    W.append(w * (1.05 if k < .5 else 1.05 - .95 * SS(.5, 1., k) ** 1.6) + (tip if k > .99 else 0))
                q.ribbon(P, W, .050 * volume, "H", out, 10, 20)
        # fringe
        if bangs == "hime":
            for i in range(9):
                t = i / 4 - 1
                az = -90 + t * 46
                q.ribbon([skull(-90 + t * 30, 12, 1.05), skull(-90 + t * 40, 34, 1.08), skull(az, 56, 1.10), skull(az, fringe_z + 5 * t * t, 1.07)], [.04, .075, .078, .062], .030, "H", out, 10, 10)
        else:
            part = {"side": 34, "center": 0, "curtain": 12}[bangs]
            for sx in (-1, 1):
                span = 5
                for i in range(span):
                    t = (i + .6) / span
                    far = (sx * 62 - part) * t
                    a0, a1 = -90 + part + sx * 3, -90 + part + far
                    e = fringe_z - (8 if bangs == "curtain" else 0) + 34 * t ** 1.5 - (14 * (1 - t) if i == 0 else 0)
                    q.ribbon([skull(a0, 8 + 4 * i, 1.05), skull(a0 + far * .28, 30 + 3 * i, 1.11), skull(a0 + far * .62, 44 + 9 * t, 1.125), skull(a1, e * .86, 1.11), skull(a1 + sx * 7, e, 1.07)],
                             [.03, .075, .088, .070, .010], .036, "H", out, 10, 12)
        # face-framing locks in front of the ears
        if sides:
            for sx in (-1, 1):
                for i, (dz, dx) in enumerate(((0, 0), (.10, .05))):
                    x, z1 = .455 + dx, sides + dz
                    P = [skull(-90 + sx * 58, 40, 1.06), skull(-90 + sx * 66, 72, 1.08)]
                    for j in range(1, 6):
                        k = j / 5
                        P.append(V((sx * (x + wave * 1.2 * math.sin(curls * TAU * k + i * 2)), -.17 + i * .07 - .03 * k + wave * .8 * math.cos(curls * TAU * k + i), 1.56 + (z1 - 1.56) * k)))
                    q.ribbon(P, [.05, .066, .066, .062, .056, .045, .008], .036, "H", out, 10, 18)
        if hat:                                                  # keep the crown of the hair inside the hat
            for v in q.bm.verts:
                k = SS(hat - .10, hat, v.co.z)
                d = math.hypot(v.co.x, v.co.y)
                if d > .42 and k:
                    v.co.x *= 1 - k * (1 - .42 / d)
                    v.co.y *= 1 - k * (1 - .42 / d)
        return q

    def ringlet(s, q, top, end, r=.062, thick=.040, turns=4, phase=0):
        a, b, n = V(top), V(end), turns * 9
        P, R = [], []
        for i in range(n + 1):
            t = i / n
            c = a.lerp(b, t) + V((0, 0, 0))
            k = SS(0, .15, t) * (1 - .35 * t)
            P.append(c + V((r * k * math.cos(phase + t * turns * TAU), r * k * math.sin(phase + t * turns * TAU), 0)))
            R.append(thick * (1 if t < .75 else 1 - .9 * (t - .75) / .25))
        q.tube(P, R, "H", 7)

    def braid(s, q, pts, r, mat="H", n=11):
        """Three-strand look: overlapping leaf shapes along a path, alternating sides."""
        for i in range(n):
            t = i / (n - 1)
            p, p2 = V(spline(pts, t)), V(spline(pts, min(1, t + .06)))
            d = (p2 - p) if (p2 - p).length > 1e-4 else V((0, 0, -1))
            d.normalize()
            o = V((p.x, p.y, 0)).normalized()
            a = d.cross(o).normalized()
            rr = r * (1 - .45 * t)
            for k in (-1, 1):
                c = p + a * k * rr * .42
                ax = (d + a * -k * .75).normalized()
                q.ball(c, 1, mat, 10, Matrix((ax * rr * 1.05, ax.cross(o).normalized() * rr * .58, o * rr * .72)).transposed().to_4x4())
