"""Shared geometry: palette texture, skinned parts, smooth primitives, baked ambient occlusion.
Coordinates: Z up, the citizen faces -Y, the citizen's left is +X."""
import math, random
from pathlib import Path
import bpy
from mathutils import Vector, Quaternion
from mathutils.bvhtree import BVHTree

LIB = Path(__file__).resolve().parents[1]
CELLS = 8
COLORS = dict(  # order fixes the atlas cell: append only
    skin="f6bd8c", cheek="ee9a7c", eye="231410", white="ffffff", mouth="8e3a30", tongue="d8695c",
    brown="6e3a20", dbrown="47261a", black="2a2422", red="b9342c", auburn="a2432a", grey="d8d3ca",
    blond="e9b13c", ginger="cc6a26", skin2="e7a574", skin3="c98556", skin4="9a5f3c", skin5="ffd6b0",
    cream="ecd9b4", linen="f6f0e2", leather="7d4b28", dleather="553019", navy="363c55", green="4f8030",
    dgreen="35591f", blue="2d5ca8", purple="50379a", pink="ea6f98", lpink="f8abc2", gold="f6bb2c",
    steel="b4bdc8", dsteel="6d7686", wood="a26c38", dwood="6e4524", straw="e8bc55", orange="e2792a",
    yellow="f1c12e", teal="2f8c86", stone="8d8a86", glass="86d97a", crystal="d465e8", fish="8fb6d6",
    bone="ded5bd", shadow="353141", paper="f3e8c8", bread="d79a4c", faction="2d5ca8", faction2="f6bb2c",
    lblue="7ea6dc", plaid="7e1f1c",
)
FACTIONS = {"kingdom": ("2d5ca8", "f6bb2c"), "village": ("4f8030", "ecd9b4"), "merchant": ("b07a22", "8e2f28"),
            "guild": ("50379a", "f6bb2c"), "royal": ("b9342c", "f6bb2c"), "undead": ("393b44", "8d8a86")}
METAL = {"steel", "dsteel", "gold"}
NAMES = list(COLORS)

def cell_uv(color, shade):
    """shade 0..1 picks the row inside the cell: darker at the bottom of a part, lighter on top."""
    i = NAMES.index(color)
    return ((i % CELLS + .5) / CELLS, (i // CELLS + .12 + .76 * shade) / CELLS)

def palette_image(faction="kingdom"):
    name = f"palette_{faction}"
    if name in bpy.data.images: return bpy.data.images[name]
    size = 256; cell = size // CELLS
    colors = dict(COLORS); colors["faction"], colors["faction2"] = FACTIONS[faction]
    img = bpy.data.images.new(name, size, size, alpha=True)
    px = [1.0] * (size * size * 4)
    rnd = random.Random(7)
    for i, n in enumerate(NAMES):
        rgb = [int(colors[n][k:k+2], 16) / 255 for k in (0, 2, 4)]
        for y in range(cell):
            light = .90 + .16 * (y / (cell - 1))
            for x in range(cell):
                grain = 1 + (rnd.random() - .5) * (.035 if n not in ("skin", "eye", "white") else .006)
                o = ((i // CELLS * cell + y) * size + i % CELLS * cell + x) * 4
                px[o:o+3] = [min(1, c * light * grain) for c in rgb]
    img.pixels.foreach_set(px)
    path = LIB / "textures" / f"{name}.png"; path.parent.mkdir(exist_ok=True)
    img.filepath_raw = str(path); img.file_format = "PNG"; img.save(); img.pack()
    return img

def material(kind):
    name = "citizen_" + kind
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = palette_image()
    ao = nt.nodes.new("ShaderNodeVertexColor"); ao.layer_name = "ao"
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1
    nt.links.new(tex.outputs["Color"], mix.inputs[6]); nt.links.new(ao.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = .6 if kind == "metal" else 0
    b.inputs["Roughness"].default_value = .34 if kind == "metal" else .62
    return m

class Part:
    """One modular mesh. Every vertex has a palette colour, skin weights and an optional face tag."""
    def __init__(self, name, slot):
        self.name, self.slot = name, slot
        self.v, self.w, self.c, self.tag, self.f = [], [], [], [], []
    def add(self, verts, faces, color, weights, tag=None):
        base = len(self.v)
        for p in verts:
            p = Vector(p); self.v.append(p); self.c.append(color); self.tag.append(tag)
            self.w.append(dict(weights(p)) if callable(weights) else {weights: 1.0})
        self.f += [[base + i for i in f] for f in faces]
    def ball(self, c, r, color, bone, seg=12, rings=8, rot=None, keep=None, tag=None, squash=None):
        r = (r,) * 3 if isinstance(r, (int, float)) else r
        c = Vector(c)
        def pos(j, i):
            a = math.pi * j / rings - math.pi / 2; b = 2 * math.pi * i / seg
            p = Vector((r[0]*math.cos(a)*math.cos(b), r[1]*math.cos(a)*math.sin(b), r[2]*math.sin(a)))
            if squash: p = squash(p)
            return (rot @ p if rot else p) + c
        vs = [pos(0, 0)] + [pos(j, i) for j in range(1, rings) for i in range(seg)] + [pos(rings, 0)]
        idx = lambda j, i: 0 if j == 0 else len(vs) - 1 if j == rings else 1 + (j-1)*seg + i % seg
        if keep:
            raw = [v - c for v in vs]
            inside = [keep(v) for v in raw]
            near = {}
            for j in range(rings + 1):
                for i in range(seg):
                    a = idx(j, i)
                    if inside[a]: continue
                    for nj, ni in ((j-1, i), (j+1, i), (j, i-1), (j, i+1)):
                        if 0 <= nj <= rings and inside[idx(nj, ni)]:
                            near.setdefault(a, []).append(idx(nj, ni))
            for a, others in near.items():
                b = others[0]; lo, hi = 0.0, 1.0      # 0 = inside neighbour
                for _ in range(10):
                    m = (lo+hi)/2
                    if keep(raw[b].lerp(raw[a], m)): lo = m
                    else: hi = m
                vs[a] = c + raw[b].lerp(raw[a], lo)
                inside[a] = True
        fs = []
        for j in range(rings):
            for i in range(seg):
                q = [idx(j, i), idx(j, i+1), idx(j+1, i+1), idx(j+1, i)]
                q = [k for n, k in enumerate(q) if k not in q[:n]]
                if keep and not (all(inside[k] for k in q) and keep((sum((vs[k] for k in q), Vector()) / len(q) - c)*.999)): continue
                fs.append(q)
        used = sorted({k for q in fs for k in q}); m = {k: n for n, k in enumerate(used)}
        self.add([vs[k] for k in used], [[m[k] for k in q] for q in fs], color, bone, tag)
    def tube(self, rings, color, weights, seg=12, cap=True, tag=None, folds=0):
        """rings: (centre, rx, ry). folds>0 ripples the surface like hanging cloth."""
        cs = [Vector(r[0]) for r in rings]
        axis = (cs[-1] - cs[0]).normalized(); down = axis.z < 0
        q = Vector((0, 0, 1)).rotation_difference(-axis if down else axis)
        vs, fs = [], []
        for c, rx, ry in rings:
            for i in range(seg):
                b = 2 * math.pi * i / seg
                k = 1 + (folds * math.cos(b * 8) if folds else 0)
                vs.append(Vector(c) + q @ Vector((rx*k*math.cos(b), ry*k*math.sin(b), 0)))
        for j in range(len(rings) - 1):
            for i in range(seg):
                fs.append([j*seg+i, j*seg+(i+1) % seg, (j+1)*seg+(i+1) % seg, (j+1)*seg+i])
        if cap:
            n = (len(rings) - 1) * seg
            fs.append(list(range(seg))[::-1]); fs.append([n + i for i in range(seg)])
        if down: fs = [f[::-1] for f in fs]
        self.add(vs, fs, color, weights, tag)
    def lock(self, a, b, c, width, color, bone, thick=.55, seg=7, steps=7, normal=None, tag=None):
        """A sculpted tapered lock (hair, beard, feather) along a curve a -> b -> c."""
        a, b, c = Vector(a), Vector(b), Vector(c)
        centre = Vector(normal) if normal else Vector((0, 0, 1.45))
        pts = [a*(1-t)**2 + b*2*t*(1-t) + c*t*t for t in (i/steps for i in range(steps+1))]
        vs = []
        for i, p in enumerate(pts):
            t = i / steps
            d = (pts[min(i+1, steps)] - pts[max(i-1, 0)]).normalized()
            out = p - centre; out -= d * out.dot(d); out.normalize()
            side = d.cross(out)
            r = width * (math.sin(math.pi * (.18 + .82*t)) ** .8) if t < 1 else .002
            for k in range(seg):
                ang = 2 * math.pi * k / seg
                vs.append(p + side * math.cos(ang) * r + out * math.sin(ang) * r * thick)
        fs = [[j*seg+k, j*seg+(k+1) % seg, (j+1)*seg+(k+1) % seg, (j+1)*seg+k]
              for j in range(steps) for k in range(seg)]
        fs.append(list(range(seg))[::-1])
        self.add(vs, fs, color, bone, tag)
    def box(self, c, size, color, bone, rot=None, bevel=.25, tag=None):
        """Rounded box."""
        h = Vector(size) / 2
        e = lambda x: math.copysign(abs(x) ** (.28 + bevel), x)
        def sq(p): return Vector((e(p.x)*h.x, e(p.y)*h.y, e(p.z)*h.z))
        self.ball(c, 1.0, color, bone, 12, 8, rot, tag=tag, squash=sq)
    def plate(self, outline, depth, color, bone, at=(0, 0, 0), tag=None):
        """Flat shape from an (x, z) outline, extruded along y."""
        n = len(outline); at = Vector(at)
        vs = [at + Vector((x, y, z)) for y in (-depth/2, depth/2) for x, z in outline]
        fs = [list(range(n)), list(range(2*n-1, n-1, -1))]
        fs += [[i, i+n, (i+1) % n+n, (i+1) % n] for i in range(n)]
        self.add(vs, fs, color, bone, tag)

    def bvh(self):
        return BVHTree.FromPolygons(self.v, self.f)

def occlusion(part, blockers, samples=20, reach=.22):
    """Per-vertex ambient occlusion, plus a soft darkening toward the ground."""
    trees = [b.bvh() for b in blockers]
    normals = [Vector() for _ in part.v]
    for f in part.f:
        p = [part.v[i] for i in f]
        n = (p[1]-p[0]).cross(p[-1]-p[0])
        for i in f: normals[i] += n
    rnd = random.Random(3); dirs = []
    while len(dirs) < samples:
        d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))
        if .1 < d.length <= 1: dirs.append(d.normalized())
    out = []
    for p, n in zip(part.v, normals):
        n = n.normalized(); o = p + n * .006; hit = total = 0.0
        for d in dirs:
            if d.dot(n) < 0: d = -d
            total += 1
            best = None
            for t in trees:
                r = t.ray_cast(o, d, reach)
                if r[0] is not None and (best is None or r[3] < best): best = r[3]
            if best is not None: hit += 1 - best / reach
        out.append(max(.45, 1 - .75 * hit / total) * min(1.0, .82 + p.z * .5))
    return out

def to_object(part, rig, blockers=(), morphs=None, shapes=None, collection=None):
    me = bpy.data.meshes.new(part.name)
    me.from_pydata(part.v, [], part.f)
    me.materials.append(material("matte")); me.materials.append(material("metal"))
    zs = [v.z for v in part.v]; lo, span = min(zs), max(max(zs) - min(zs), .001)
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        color = part.c[poly.vertices[0]]
        poly.material_index = int(color in METAL); poly.use_smooth = True
        for li in poly.loop_indices:
            v = me.loops[li].vertex_index
            uv.data[li].uv = cell_uv(color, min(1, max(0, (part.v[v].z - lo) / span)))
    ao = occlusion(part, [part, *blockers])
    attr = me.color_attributes.new("ao", "BYTE_COLOR", "POINT")
    for d, a in zip(attr.data, ao): d.color = (a, a * .985, a * .975, 1)
    me.color_attributes.active_color = attr
    me.set_sharp_from_angle(angle=math.radians(55))
    ob = bpy.data.objects.new(part.name, me)
    (collection or bpy.context.collection).objects.link(ob)
    ob["slot"] = part.slot
    if rig:
        groups = {}
        for i, w in enumerate(part.w):
            total = sum(w.values())
            for bone, val in w.items():
                g = groups.get(bone) or groups.setdefault(bone, ob.vertex_groups.new(name=bone))
                g.add([i], val / total, "REPLACE")
        ob.parent = rig
        ob.modifiers.new("Armature", "ARMATURE").object = rig
    keys = {}
    for name, fn in {**(morphs or {}), **(shapes or {})}.items():
        moved = [fn(part.v[i], part.w[i], part.tag[i]) for i in range(len(part.v))]
        if any(m.length > 1e-5 for m in moved): keys[name] = moved
    if keys:
        ob.shape_key_add(name="Basis", from_mix=False)
        for name, moved in keys.items():
            k = ob.shape_key_add(name=name, from_mix=False); k.value = 0.0
            for i, m in enumerate(moved): k.data[i].co = part.v[i] + m
    return ob
