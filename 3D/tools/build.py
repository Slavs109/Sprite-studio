"""Builds every model and clip.   python 3D/tools/build.py      (needs `pip install bpy numpy`)"""
import json, shutil, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
from mathutils import Vector
import core, rig as R, models as M, characters as C, anim, motion
from core import LIB

EXPORTS = LIB/"exports"; GLB = EXPORTS/"glb"
ITEMS = ["hammer","sledge","axe","pickaxe","pitchfork","hoe","shovel","scythe","broom","saw","sword","spear","shield","staff",
         "wand","scepter","bow","arrow","fishing_rod","pan","ladle","mug","flask","book","scroll","quill","lute","scissors",
         "needle","plank","rope","basket_hand","bucket","watering_can","torch","herbs","bread","coin_pouch","bandage"]
LEFT_ITEMS = {"shield","bow","plank","coin_pouch","lute","bucket","basket_hand","scroll"}

def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = anim.FPS
    rig = R.make_rig(); motion.set_rest(rig)
    return rig

_blockers = None
def blockers(slot):
    global _blockers
    if _blockers is None:
        _blockers = ([M.head()], [M.top("tunic"), M.legs()])
    return _blockers[0] if slot in ("face", "hair", "beard", "hat") else _blockers[1] if slot != "item" else []

def add(part, rig):
    morphs = C.MORPHS if part.slot != "item" else None
    shapes = M.FACE_SHAPES if part.slot == "face" else None
    block = [b for b in blockers(part.slot) if b.name != part.name]
    return core.to_object(part, rig, block, morphs, shapes)

def held(kind, side):
    """An item skinned to a hand socket, for the all-in-one GLB files."""
    p = M.item(kind)
    at = R.BONES[f"socket_hand.{side}"][0]
    p.v = [v + at for v in p.v]
    p.w = [{f"socket_hand.{side}": 1.0} for _ in p.v]
    p.name = f"Held_{kind}_{side}"
    return p

def export(path, objects):
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects: o.hide_set(False); o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True, export_animations=False,
                              export_yup=True, export_morph=True, export_morph_normal=False, export_skins=True,
                              export_def_bones=False, export_rest_position_armature=True)

def tris(objs):
    return sum(len(p.vertices)-2 for o in objs for p in o.data.polygons)

def clips_of(d):
    base = ["idle", "walk_fwd", "run_fwd", "emo_happy"]
    return base + [w for w in d["work"] if w not in base]

def build_kit():
    """One skeleton with every module; a game shows one per slot."""
    rig = fresh()
    seen = {}
    for d in [*C.PROFESSIONS.values(), *C.BASE.values()]:
        for fn, a in C.modules(d):
            p = fn(*a)
            if p.name not in seen: seen[p.name] = p
    extra = [M.head(s) for s in C.SKINS] + [M.hat(h) for h in C.HATS]
    extra += [M.hair(s, c) for s in [*C.HAIR_STYLES, "under"] for c in C.HAIR_COLORS]
    extra += [M.hair(s, c, True) for s in ("under","long","braids","ponytail","bun") for c in C.HAIR_COLORS]
    extra += [M.beard(s, c) for s in C.BEARDS for c in ("brown", "dbrown", "black", "grey", "blond", "ginger")]
    extra += [M.face(s, c, f) for s in C.SKINS for c in ("brown", "dbrown", "black", "auburn", "ginger", "blond", "stone", "red") for f in (False, True)]
    extra += [M.cape(c, style="cape") for c in ("faction", "green", "red")]
    extra += [M.accessory(a) for a in ("backpack","quiver","basket","satchel","necklace","pouches","scarf","shoulder_fur")]
    extra += [M.top("tunic", "faction", None, "dleather", "leather"), M.legs("trousers", "faction")]
    for p in extra: seen.setdefault(p.name, p)
    objs = [add(p, rig) for p in seen.values()]
    export(GLB/"citizens_kit.glb", [rig, *objs])
    return {o.name: {"slot": o["slot"], "triangles": tris([o])} for o in objs}

def build_character(name, d):
    rig = fresh()
    parts = [fn(*a) for fn, a in C.modules(d)]
    objs = [add(p, rig) for p in parts]
    for o in objs:                      # body shape as the default morph value, everything else off
        if not o.data.shape_keys: continue
        for k in o.data.shape_keys.key_blocks[1:]: k.value = C.body_weights(d).get(k.name, 0.0)
    body = list(objs)
    for side, key in (("R", "right"), ("L", "left")):
        if d[key]: objs.append(add(held(d[key], side), rig))
    path = GLB/"professions"/f"{name}.glb"
    export(path, [rig, *objs])
    motion.add_animations(path, clips_of(d))
    info = {"file": f"exports/glb/professions/{name}.glb", "triangles": tris(body), "triangles_with_items": tris(objs),
            "modules": [o.name for o in body], "items": {"right": d["right"], "left": d["left"]},
            "morphs": C.body_weights(d), "clips": clips_of(d)}
    for level, target in ((1, 5000), (2, 1600)):
        ratio = min(1.0, target/tris(objs))
        copies = []
        for o in objs:
            c = o.copy(); c.data = o.data.copy(); bpy.context.collection.objects.link(c)
            if c.data.shape_keys:
                mix = c.shape_key_add(name="_mix", from_mix=True)
                co = [k.co.copy() for k in mix.data]
                c.shape_key_clear()
                for v, p in zip(c.data.vertices, co): v.co = p
            mod = c.modifiers.new("decimate", "DECIMATE"); mod.ratio = ratio
            bpy.context.view_layer.objects.active = c
            bpy.ops.object.modifier_move_to_index(modifier="decimate", index=0)
            bpy.ops.object.modifier_apply(modifier="decimate")
            c.data.validate()
            copies.append(c)
        export(LIB/"lod"/f"{name}_lod{level}.glb", [rig, *copies])
        info[f"lod{level}_triangles"] = tris(copies)
        for c in copies: bpy.data.objects.remove(c)
    return info

def build_items():
    out = {}
    for kind in ITEMS:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        o = core.to_object(M.item(kind), None)
        export(GLB/"items"/f"{kind}.glb", [o])
        out[kind] = {"file": f"exports/glb/items/{kind}.glb", "triangles": tris([o]),
                     "hand": "left" if kind in LEFT_ITEMS else "right", "grip": "origin; +Y (glTF) points along the tool"}
    return out

def build_animation_glb():
    rig = fresh()
    head = add(M.head(), rig)
    path = GLB/"animations.glb"
    export(path, [rig, head])
    motion.add_animations(path, list(anim.CLIPS))

def build_blend():
    rig = fresh()
    objs = [add(fn(*a), rig) for fn, a in C.modules(C.PROFESSIONS["peasant"])]
    for name in anim.CLIPS: motion.blender_action(rig, name)
    rig.animation_data_create()
    rig.animation_data.action = bpy.data.actions["idle"]
    rig.animation_data.action_slot = bpy.data.actions["idle"].slots[0]
    bpy.context.scene.frame_end = anim.CLIPS["idle"]["frames"]
    bpy.context.preferences.filepaths.save_version = 0
    (LIB/"rigs/humanoid").mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(LIB/"rigs/humanoid/citizen_animated.blend"), compress=True)
    rig.animation_data.action = None
    for pb in rig.pose.bones: pb.matrix_basis.identity()
    R.add_controls(rig)
    (LIB/"rigs/control_rigs").mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(LIB/"rigs/control_rigs/citizen_control_rig.blend"), compress=True)

def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True); path.write_text(json.dumps(obj, indent=1)+"\n")

def main():
    t = time.time()
    for f in ("kingdom", *core.FACTIONS):
        bpy.ops.wm.read_factory_settings(use_empty=True); core.palette_image(f)
    modules = build_kit(); print("kit", len(modules), round(time.time()-t))
    models = {}
    for name, d in {**C.BASE, **C.PROFESSIONS}.items():
        models[name] = build_character(name, d)
    print("characters", len(models), round(time.time()-t))
    items = build_items(); print("items", len(items), round(time.time()-t))
    build_animation_glb(); print("animations", len(anim.CLIPS), round(time.time()-t))
    build_blend(); print("blend", round(time.time()-t))
    clips = {n: {"category": c["category"], "frames": c["frames"], "fps": anim.FPS, "seconds": round(c["frames"]/anim.FPS, 3),
                 "loop": c["loop"], "upper_body_ok": c["upper"], "expression": c["face"], "items": c["items"],
                 "root_motion": c["root"], "ground_speed": c["speed"]} for n, c in anim.CLIPS.items()}
    dump(EXPORTS/"godot/clips.json", clips)
    for cat in sorted({c["category"] for c in clips.values()}):
        dump(LIB/"animations"/cat/"clips.json", {n: c for n, c in clips.items() if c["category"] == cat})
    dump(EXPORTS/"godot/expressions.json", M.EXPRESSIONS)
    dump(EXPORTS/"godot/citizens.json", {n: {"modules": m["modules"], "morphs": m["morphs"], "items": m["items"],
         "work": {**C.PROFESSIONS, **C.BASE}[n]["work"]} for n, m in models.items()})
    dump(LIB/"manifest.json", {"skeleton": {"bones": {n: p for n, (_, p, _) in R.BONES.items()},
         "deform_bones": len(R.DEFORM), "sockets": len(R.BONES)-len(R.DEFORM)},
         "characters": models, "modules": modules, "items": items, "clip_count": len(clips)})
    tri = [m["triangles"] for m in models.values()]
    print("triangles", min(tri), max(tri), "seconds", round(time.time()-t))

if __name__ == "__main__":
    main()
