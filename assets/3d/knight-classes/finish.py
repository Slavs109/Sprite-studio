"""The approved Dusk Knight finish: worn metal edges, hammered metal, grained leather, woven cloth, streaked hair."""
import bpy, bmesh, math
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
import studio_toolkit as tk

KINDS = {  # word at the end of the material name: roughness, metal, detail scale, bump
    "trim": (.30, .95, 40, .06), "steel": (.34, .85, 60, .03), "leather": (.56, 0, 55, .22), "cloth": (.85, 0, 90, .18),
    "lining": (.82, 0, 90, .16), "U": (.82, 0, 90, .16), "C": (.85, 0, 90, .18), "B": (.7, 0, 90, .12), "dark": (.52, 0, 60, .14)}


def name_of(m):
    return m.name.split(".")[0].split(" ")[-1]


def materials(col, armour):
    """armour: the class colour is lacquered metal, not cloth."""
    seen = {m for o in col.objects if o.type == "MESH" for m in o.data.materials if m}
    for m in seen:
        k = name_of(m)
        spec = (.30, .82, 26, .05) if k == "primary" and armour else (.80, 0, 90, .18) if k == "primary" else KINDS.get(k)
        if k == "dark" and armour:
            spec = (.42, .75, 34, .07)
        p = tk.core.bsdf(m)
        if k == "hair":
            hair(m)
        elif spec:
            p.inputs["Roughness"].default_value, p.inputs["Metallic"].default_value = spec[:2]
            if spec[1] == 0 and k != "leather":
                p.inputs["Sheen Weight"].default_value = 0 if k == "dark" else .05
            if not p.inputs["Emission Strength"].default_value:
                tk.surface_detail(m, spec[2], spec[3], .10, .20)


def hair(m):
    nt, p = m.node_tree, tk.core.bsdf(m)
    if nt.nodes.get("Studio detail") or p.inputs["Base Color"].is_linked:
        return
    N, L = nt.nodes, nt.links
    c = V(p.inputs["Base Color"].default_value[:3])
    p.inputs["Roughness"].default_value, p.inputs["Coat Weight"].default_value, p.inputs["Coat Roughness"].default_value = .46, .12, .35
    co, mp, tx, rp, bp = (N.new("ShaderNode" + x) for x in ("TexCoord", "Mapping", "TexNoise", "ValToRGB", "Bump"))
    tx.name = "Studio detail"
    mp.inputs["Scale"].default_value = (34, 34, 2.2)
    tx.inputs["Scale"].default_value, tx.inputs["Detail"].default_value = 1, 3
    rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = .34, .70
    rp.color_ramp.elements[0].color = (*(c * .68), 1)
    rp.color_ramp.elements[1].color = (*[min(1, x * 1.22 + .006) for x in c], 1)
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = .12, .02
    L.new(co.outputs["Object"], mp.inputs[0]); L.new(mp.outputs[0], tx.inputs["Vector"]); L.new(tx.outputs[0], rp.inputs[0])
    L.new(rp.outputs[0], p.inputs["Base Color"]); L.new(tx.outputs[0], bp.inputs["Height"]); L.new(bp.outputs[0], p.inputs["Normal"])


def wear(o, width=.0075, crease=30):
    """Bevel hard edges. Where both sides are metal the new faces become bright worn metal."""
    me = o.data
    metal = {}
    for i, m in enumerate(me.materials):
        p = tk.core.bsdf(m) if m and m.node_tree else None
        if p and p.inputs["Metallic"].default_value > .6:
            metal[i] = "gold" if name_of(m) == "trim" else "steel"
    look = {"gold": ((.98, .80, .46), .22), "steel": ((.52, .58, .64), .22)}
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    for kind in ("gold", "steel", None):
        E = []
        for e in bm.edges:
            if len(e.link_faces) != 2 or e.calc_length() < .012 or e.calc_face_angle(0) < math.radians(crease):
                continue
            a, b = (metal.get(f.material_index) for f in e.link_faces)
            if (kind and a and b and a == kind) or (kind is None and not a and not b):
                E.append(e)
        if not E:
            continue
        idx = -1
        if kind:
            w = tk.material("Worn " + kind, *look[kind], .95)
            if me.materials.find(w.name) < 0:
                me.materials.append(w)
            idx = me.materials.find(w.name)
        bmesh.ops.bevel(bm, geom=E, offset=width, offset_type="OFFSET", segments=1, profile=.7, affect="EDGES", clamp_overlap=True, material=idx)
    if me.attributes.get("custom_normal"):
        me.attributes.remove(me.attributes["custom_normal"])
    bm.to_mesh(me)
    bm.free()
    tk.smooth(me, .9)
    for g in o.vertex_groups and me.vertices or ():
        t = sum(x.weight for x in g.groups)
        if not t and len(o.vertex_groups) == 1:
            o.vertex_groups[0].add([g.index], 1, "REPLACE")
        if t and abs(t - 1) > 1e-3:
            for x in g.groups:
                x.weight /= t


def rivets(col, rig):
    """Brass studs around belts and along leather, only where the ray meets leather or armour."""
    objs = [o for o in col.objects if o.type == "MESH" and o.parent_type == "OBJECT" and any(w in o.name for w in ("Body", "Belt", "Coat", "Kusazuri", "Skirt", "Robe", "Chest_Trim", "Quiver"))]
    brass = next((m for o in objs for m in o.data.materials if name_of(m) == "trim"), None)
    if not brass:
        return None
    trees = [(o, BVHTree.FromPolygons([v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])) for o in objs]
    hits = []
    for z in (.575,):
        for i in range(26):
            a = i * math.tau / 26 + .12
            d = V((-math.cos(a), -math.sin(a), 0))
            best = None
            for o, t in trees:
                p, n, f, l = t.ray_cast(V((math.cos(a) * 2, math.sin(a) * 2, z)), d)
                if p and (not best or l < best[2]):
                    best = (p, n, l, name_of(o.data.materials[o.data.polygons[f].material_index]))
            if best and best[3] in ("leather", "dark", "primary") and math.sin(a) > -.95:
                hits.append((best[0], best[1] if best[1].dot(d) < 0 else -best[1]))
    if not hits:
        return None
    o = tk.studs(col.name + "_Rivets", hits, .017, brass, seg=8)
    for c in list(o.users_collection):
        c.objects.unlink(o)
    col.objects.link(o)
    o.parent = rig
    o.vertex_groups.new(name="hips").add(range(len(o.data.vertices)), 1, "REPLACE")
    o.modifiers.new("Armature", "ARMATURE").object = rig
    return o


def eyes(col):
    """The hooded men had eyes and brows in the hood's colour. Give them their own."""
    o = next((o for o in col.objects if "Hooded_Head" in o.name), None)
    if not o:
        return
    me, dark = o.data, tk.material(col.name + " eyes", (.012, .010, .012), .25)
    brow = tk.material(col.name + " brows", (.10, .045, .02), .7)
    bm = bmesh.new()
    bm.from_mesh(me)
    n = len(me.materials)
    me.materials.append(dark); me.materials.append(brow)
    cloth = {i for i, m in enumerate(me.materials) if m and name_of(m) in ("cloth", "leather", "hair")}
    todo = {f for f in bm.faces if f.material_index in cloth}
    while todo:
        isl, st = [], [todo.pop()]
        while st:
            f = st.pop()
            isl.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g in todo:
                        todo.discard(g); st.append(g)
        P = [v.co for f in isl for v in f.verts]
        lo, hi = [min(p[i] for p in P) for i in range(3)], [max(p[i] for p in P) for i in range(3)]
        if hi[0] - lo[0] < .30 and hi[2] - lo[2] < .25 and hi[1] < -.3 and hi[2] < 1.745 and len(isl) > 1:
            k = n if (hi[2] - lo[2]) > (hi[0] - lo[0]) * .8 else n + 1
            for f in isl:
                f.material_index = k
    bm.to_mesh(me)
    bm.free()


def finish(col):
    rig = next(o for o in col.objects if o.type == "ARMATURE")
    female = col.name.endswith("_F")
    materials(col, col.name.startswith(("Samurai", "Dragoon")))
    for o in list(col.objects):
        if o.type != "MESH" or o.name.endswith(("_Hair", "_Face", "_Lips", "_Neck", "_Head")) or "Cape" in o.name:
            continue
        wear(o, crease=30 if not female or "Hand" in o.name or len(o.data.vertices) < 700 else 62)
    if not female:
        eyes(col)
        rivets(col, rig)
