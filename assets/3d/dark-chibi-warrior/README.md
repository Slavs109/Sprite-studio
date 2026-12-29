# Dark chibi warrior: modular character prototype

One adult male warrior in the dark fantasy semi-chibi direction, built as a reusable character system. **Status: prototype 1, waiting for the owner's approval.** Nothing else in the library has been converted.

![Turnaround](docs/turnaround.png)

Art target: the owner's hooded-warrior reference sent on 2026-12-28. It replaces the earlier Frontier sheets for this work. The reference is about 2.6 heads tall and the written brief asks for 3.5 to 4; the presets sit near 2.8, and the Head size control moves between the two.

## What is here

| Folder | Contents |
|---|---|
| `runtime/` | `warrior_base.glb` (body, eyes, teeth, tongue, 3 overlays, 63 clips), 39 item GLBs, a `_lod1` of each, `catalog.json`, 4 reused props |
| `source/` | `dark_chibi_warrior.blend` (all items, all actions, IK/FK controls), `ember_ranger.fbx`, and `pipeline/`, the scripts that build everything |
| `viewer/` | The interactive editor. `character.js` is the reusable runtime, `stage.js` the scene, `editor.js` the interface |
| `addons/modular_character/`, `demo/` | Godot 4.5 runtime, demo scene and test |
| `docs/` | Turnaround, portrait, rig view, validation report, resource registry |

## Use it

Godot: open this folder as a project and run it. In code:

```gdscript
var hero := ModularCharacter.new()
add_child(hero)
hero.load_preset(hero.catalog.presets["Ember Ranger"])
hero.equip("cape", "cape_fur")      # swaps live, the clip keeps playing
hero.dye("tunic_dark", "A", "#3b4a3c")
hero.play("walk", "talk")            # legs walk, upper body talks
```

Viewer: `npm i three@0.170.0 @pixiv/three-vrm-springbone@3.3.3`, serve the folder over HTTP, and copy `runtime/` files beside `viewer/index.html` (it loads both libraries from jsDelivr).

Blender: set `ik_leg_l`, `ik_leg_r`, `ik_arm_l`, `ik_arm_r` on the armature object to 1 for IK, 0 for FK. Move the `ctrl_` bones.

## Add an item

1. Write a builder in `source/pipeline/items*.py` and register it with `item(id, name, slot, layer, parts, covers, dyes, colors)`.
2. Run `bash all.sh <id>`. It unwraps, bakes, decimates, exports both detail levels and rebuilds `catalog.json`.

The runtimes need no change. `layer` and `covers` drive masking: an item hides the listed regions on every lower layer. Any skinned mesh made elsewhere also works if it uses these joint names.

Naming: item ids are `type_variant`; meshes are `<id>__<region>`; materials are `<id>__fixed`, `<id>__dyeA`, `<id>__dyeB`, `<id>__dyeM` (metal) or `<id>__gem`.

## Skeleton

94 joints, metres, Y up, facing +Z, world-aligned rests. It keeps the names and parenting of the existing 43-joint citizen rig and adds finger, thumb, twist, cape, hair and socket joints. Two differences matter when moving old content across:

- The old rig's `_l` is the viewer's left. Here `_l` is the character's own left, so mirror the suffix.
- `thumb_*` and `fingers_*` became three joints per finger. `tool` and `offhand` became `hand_socket_r` and `hand_socket_l`. `nock` has no equivalent yet.

The original citizen rig and models are unchanged.

## Known limits

- **Not tested on a phone.** No frame rate, memory or battery figure exists for real hardware.
- Close-up detail is above the art bible's 16,000 triangle ceiling (see the validation report). Gameplay gear is within reach, but the browser and Godot demos still use the close-up body with it; `warrior_base_lod1.glb` exists for games.
- Textures are JPEG inside GLB. Godot recompresses them to ETC2/ASTC on import; KTX2 is not set up.
- Clipping is low in ordinary motion and visible in the roll. Figures are in the validation report.
- Weathering is a shader in the browser runtime only. Godot has the dyes, morphs, masks, layers and springs, but not weathering, foot IK, look-at or effects.
- Facial expressions use position-only blend shapes.
- Not built: ragdoll, partial ragdoll, motion warping, motion matching, terrain IK in Godot, GPU instancing, asset streaming, skeleton LOD, dagger, bow, quiver and spear.
