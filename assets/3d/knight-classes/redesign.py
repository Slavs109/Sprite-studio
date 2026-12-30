"""Rebuild the six women and give all twelve classes the approved Dusk Knight finish, on screen.

Run with the studio-blender tool. Needs KnightClasses-base.blend, written by build.py in this folder.
"""
import math, os, sys

PROJECT = "knight_classes"
MEN = ["Samurai", "Necromancer", "Dragoon", "Corsair", "Plague_Doctor", "Archer"]
FULL, FAR = 20000, 8000


def run(live, tk, base, code, who=None, pictures=True, game_ready=True):
    import bpy
    sys.path.insert(0, code)
    for m in ("ladies", "women", "finish"):
        sys.modules.pop(m, None)
    import women, finish
    sys.path.remove(code)
    sc = bpy.context.scene
    live.play(False)
    tk.clear_scene()
    yield "Opening the twelve classes"
    with bpy.data.libraries.load(base) as (a, b):
        b.collections, b.actions = ["Knight Classes"], a.actions
    root = b.collections[0]
    sc.collection.children.link(root)
    for a in bpy.data.actions:
        a.use_fake_user = True
    names = who or MEN + [m + "_F" for m in MEN]
    for c in list(root.children):
        if c.name not in names:
            for o in list(c.objects):
                bpy.data.objects.remove(o)
            bpy.data.collections.remove(c)
    cols = {c.name: c for c in root.children}
    rig = {n: next(o for o in c.objects if o.type == "ARMATURE") for n, c in cols.items()}
    sc.frame_set(12)
    meshes = lambda n: [o for o in cols[n].objects if o.type == "MESH"]
    for n, r in rig.items():
        i = MEN.index(n.replace("_F", ""))
        r.location = (1.75 * (i - 2.5), -2.4 if n.endswith("_F") else 0, 0)
        r.hide_set(True)
    live.shade("MATERIAL")
    live.turn_view(18, 12, (0, -1.2, 1.1), 14)
    yield 1.5

    make = {f.__name__: f for f in women.ALL}
    for n in [n for n in names if n.endswith("_F")]:
        nice = n.replace("_F", "").replace("_", " ")
        key = nice.split()[0].lower()
        yield f"Redesigning the {nice} woman"
        live.frame(meshes(n))
        make[key]()
        new = [o for o in meshes(n)]
        for o in new:
            o.hide_set(True)
        for o in sorted(new, key=lambda o: ("Leg" not in o.name, "Neck" not in o.name, "Bodice" not in o.name, "Arm" not in o.name, "Hair" in o.name, "Skirt" not in o.name)):
            o.hide_set(False)
            yield .12
        yield .6
    live.checkpoint("women redesigned")

    for n in names:
        yield "Finish: " + n.replace("_F", " woman").replace("_", " ")
        live.frame(meshes(n))
        yield .1
        finish.finish(cols[n])
        yield .4
    live.checkpoint("finish")
    facts = {n: tk.check_rig(rig[n])["problems"] for n in names}

    yield "Checking motion"
    live.turn_view(18, 9, (0, -1.2, 1.1), 13)
    for clip in ("Walking_A", "1H_Melee_Attack_Chop"):
        for n in names:
            tk.set_clip(rig[n], clip)
        live.play(True)
        yield 3.0
        live.play(False)
    idle = {n: "2H_Melee_Idle" if n.startswith(("Necro", "Dragoon")) or n == "Samurai_F" else "Idle" for n in names}
    for n in names:
        tk.set_clip(rig[n], idle[n])
    sc.frame_set(12)
    out = {"rig_problems": {k: v for k, v in facts.items() if v}, "triangles": {n: tk.triangles(meshes(n)) for n in names}}

    if pictures:
        yield "Lighting"
        tk.backdrop()
        sc.view_settings.view_transform = "AgX"
        for tag, group in (("women", [n for n in names if n.endswith("_F")]), ("men", [n for n in names if not n.endswith("_F")])):
            if not group:
                continue
            for n in names:
                cols[n].hide_render = cols[n].hide_viewport = n not in group
            for n in group:
                i = MEN.index(n.replace("_F", ""))
                rig[n].location = (1.62 * (i - 2.5), .12 * abs(i - 2.5), 0)
                rig[n].rotation_mode, rig[n].rotation_euler = "XYZ", (0, 0, .20 - .05 * (i - 2.5))
            for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
                bpy.data.objects.remove(o)
            tk.three_point_light((0, 0, 1.1), power=3.4)
            tk.camera((0, -19, 2.7), (0, 0, 1.12), 64, (1920, 760))
            live.shade("RENDERED")
            live.turn_view(0, 8, (0, 0, 1.1), 11)
            yield f"Final render: the {tag}"
            live.render(True, tag)
            yield from live.wait_render()
        for n in names:
            cols[n].hide_render = cols[n].hide_viewport = False
        live.checkpoint("finished")

    if game_ready:
        live.shade("MATERIAL")
        out["glb"] = {}
        for n in names:
            yield f"Baking and exporting {n.replace('_', ' ')}"
            r, keep, turn = rig[n], rig[n].location.copy(), rig[n].rotation_euler.copy()
            r.location, r.rotation_euler = (0, 0, 0), (0, 0, 0)
            bpy.context.view_layer.update()
            baked = tk.bake_atlas(meshes(n), n, 1024, 4)
            t = tk.triangles([baked])
            for tag, goal in (("", FULL), ("-lod1", FAR)):
                o = tk.lod([baked], (min(1, goal / t),))[0]
                o.name = n + "_mesh" + tag
                for y in bpy.context.view_layer.objects:             # bake the reduction in, or every exported frame recomputes it
                    y.select_set(y == o)
                bpy.context.view_layer.objects.active = o
                g = o.vertex_groups.new(name="face")                   # spend the triangles on eyes and mouth
                front = [v.index for v in o.data.vertices if 1.30 < v.co.z < 1.75 and v.co.y < -.32 and abs(v.co.x) < .34]
                g.add(range(len(o.data.vertices)), 1, "REPLACE")
                g.add(front, .12, "REPLACE")
                o.modifiers["LOD"].vertex_group, o.modifiers["LOD"].vertex_group_factor = "face", 1
                bpy.ops.object.modifier_apply(modifier="LOD")
                o.vertex_groups.remove(o.vertex_groups["face"])
                tk.clean_weights(o)
                x = yield from tk.export_apart([o, r], live.folder("exports") / f"{n}{tag}.glb", animations=not tag)
                out["glb"][n + tag] = [x[k] for k in ("kb", "triangles", "draw_calls", "joints", "clips")]
                bpy.data.objects.remove(o)
            m = baked.data
            mats = list(m.materials)
            bpy.data.objects.remove(baked)
            bpy.data.meshes.remove(m)
            for q in mats:
                ims = [x.image for x in q.node_tree.nodes if x.type == "TEX_IMAGE" and x.image]
                bpy.data.materials.remove(q)
                for im in ims:
                    if im.users == 0:
                        bpy.data.images.remove(im)
            r.location, r.rotation_euler = keep, turn
    return out
