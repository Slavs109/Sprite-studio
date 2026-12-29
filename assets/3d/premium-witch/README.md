# Premium modular witch — prototype 1

A stylised semi-chibi (about 3.6 heads) dark-fantasy witch, built as a modular, rigged game asset. She replaces the look of the V4 **Hexweaver** preset; V1–V4 of `modular-knight` are untouched.

**Status: awaiting owner visual approval.** The owner's witch reference image did not arrive with the brief, so she was made from the written description and the approved Frontier character sheet. She has not been compared with that image.

![Actual render](renders/hero.png)

[Turnaround](renders/turnaround_atlas.png) · [Face](renders/face_closeup.png) · [Expressions](renders/expression_atlas.png) · [Poses](renders/pose_atlas.png) · [Equipment](renders/equipment_atlas.png) · [Modules](renders/module_atlas.png) · [Godot screenshot](renders/godot_lineup.png)

All pictures are renders of the exported `WitchLibrary.glb`, loaded back into Blender (Cycles) or Godot. None is concept art. The turnaround, pose and equipment sheets were rendered one build earlier; only tooth shading and the angry/combat brow shapes changed afterwards.

## Files

| File | Contents |
|---|---|
| `Witch.glb` | Default outfit, 54 clips, 10 facial morphs (145k triangles, for close-ups) |
| `Witch_LOD1.glb`, `Witch_LOD2.glb` | Same rig, clips and morphs at 55k and 21k triangles, with half and quarter size textures |
| `WitchLibrary.glb` | All 27 modules on one skeleton, plus the 54 clips |
| `modules/*.glb` | Each module alone, skinned to the same skeleton; textures come from `textures/` |
| `WitchCitizenAnimations.glb` | The 41 Sprite Studio citizen clips retargeted to this rig |
| `witch.json` | Slots, presets, masks, sockets, colours, grip angles, clips, joints, triangle counts |
| `source/Witch.blend` | Editable scene: armature, modules, shape keys, actions, packed textures |
| `godot/` | `witch_character.gd` (controller), `two_bone_ik.gd`, tests |

## Use in Godot 4.5+

Copy `WitchLibrary.glb`, `witch.json`, `witch_character.gd` and `two_bone_ik.gd` into a project.

```gdscript
var w := WitchCharacter.new()
w.library = load("res://WitchLibrary.glb")
add_child(w)
w.apply_preset("witch_spellbook")
w.play("idle_spellbook")
w.set_expression("happy", 0.8)
w.equip("cape", "Cape_Nightfall")          # "" clears a slot
w.set_hair_color(Color("2b2733"))
```

Swaps only change which skinned modules are visible. Covered skin and stocking tops are masked automatically. Two-handed weapons clear the off hand. For feet or hands, add `TwoBoneIK` under the skeleton with a `target`, or `ground_ray = true` for uneven ground.

## Rig

89 joints: the 43 citizen joints keep their names and parents. Extensions: finger tips and index fingers, `_2`/`_3` skirt joints and four diagonal skirt chains, four hair chains, sleeves, hat and cape tip. Hair, skirt, sleeve, hat and cape movement is simulated at build time and stored in the clips, so it works in any engine.

`_l` is the character's own left (+X in glTF). The older citizen GLBs name that side `_r`, so their clips are mirrored on import; tools stay in `hand_r`.

`sit_*` clips expect a seat at `chair_seat_height` in `witch.json`.

## Rebuild

```sh
git clone https://github.com/makehumancommunity/mpfb2 && git -C mpfb2 checkout 30c159e4632ce72a6c0c6ec9650987cf432608cc
pip install bpy==5.3.1 numpy scipy pillow meshoptimizer
MPFB_DATA=$PWD/mpfb2/src/mpfb/data python source/build.py OUT_DIR
python source/render.py OUT_DIR
python source/validate.py --write
GODOT=/path/to/godot sh source/godot_test.sh
```

## Validation

- `validate.py`: 32 GLBs; weights, normals, joints, clips, morph names, key times, module and texture references, inside-out parts. Run in CI by `test_premium_witch.py`.
- Godot 4.5.1 headless: 26,311 checks, no failures. Covers 7 presets, 24 equipment combinations, masks, invalid requests, morphs, recolouring, 257 clip instances and hand IK. Log: `validation/godot.log`.

## Known limits

- **Triangle budget:** the art bible allows 16k for a close-up human and 5k standard. LOD2 is 21k, so even that is over. Nothing has been measured on a phone.
- **Seated and high-knee poses:** boots and stockings still poke through the front of the long skirt in `sit_*`, and slightly in `run`.
- **Staff and hat brim:** they can cross in some combat clips.
- **Foot IK** has no automated test; hand IK does.
- **Small mesh flaw:** a tiny loose fleck sits beside the right fingerless glove.
- **Recolouring** does not change the purple embroidered borders, which are textured.
- Only one torso, skirt, sleeve and boot design exists so far.
