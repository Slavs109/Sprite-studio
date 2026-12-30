# Knight classes

Six classes, each with a male and a female version, on the [modular knight](../modular-knight/README.md) rig, finished to match the approved [refined Dusk Knight](../modular-knight/dusk-refined/README.md). **Owner approval of this look is pending.**

![Women](women.jpg)
![Men](men.jpg)

[Women from the back](women-back.jpg)

| Class | Male | Female |
|---|---|---|
| Samurai | Crested helmet, back banner, katana | Kimono under lacquered plates, obi bow, hair knot with blossoms, naginata |
| Necromancer | Hood, bone crown, scythe | Rib corset, split gown with bell sleeves, long silver hair, scythe |
| Dragoon | Dragon helmet, wings, lance | Scale bodice, plated battle skirt, horned circlet, side braid, wings, lance |
| Corsair | Tricorn, eyepatch, cutlass, flintlock | Off-shoulder blouse, laced corset, ruffled skirt with coat tails, ringlets |
| Plague Doctor | Beak mask, lantern cane, flask | Capelet and cravat, corset, tiered skirt, roses on the hat, mask at her hip |
| Archer | Hood, longbow, quiver | Leaf bodice and petal skirt, cloak, long hair with gathered braids, longbow |

`NAME.glb` or `NAME_F.glb` carries the 41-joint skeleton, all 76 clips and one material with 1024 px textures (one draw call). `NAME-lod1.glb` is the lighter version for distance, without clips. `KnightClasses.blend` holds all twelve with separate, editable parts. Triangle counts and checksums: [manifest.json](manifest.json).

## Rebuild and check

Blender 5.3.1, with the live Blender tools from `android-build-tools`:

1. `blender -b --python build.py -- OUT_DIR` writes the base scene. Rename it `KnightClasses-base.blend`.
2. Run `redesign.py` as a Studio Blender recipe with `base` (that file) and `code` (this folder). It rebuilds the women, applies the finish, renders and exports.
3. `blender -b --python slim.py -- OUT_DIR FILE.glb ...` stores the textures as JPEG, then `python validate.py`.

`ladies.py` holds the body, face, hair and clothing builders, `women.py` the six designs, `finish.py` the metal, leather, cloth and hair finish.

## Source and license

Male bodies, faces, capes and the skeleton come from [modular knight V4](../modular-knight/v4/README.md), adapted from KayKit Adventurers 1.0 by Kay Lousberg (CC0, [license](LICENSE-KayKit.txt)). The women keep its face base and hands; their bodies, hair and outfits are generated here. No other outside assets.

## Limits

- Idle, running and overhead attack were reviewed as pictures. Other clips may show clipping, most likely with long weapons, the bow and skirts.
- The bow does not bend and the arrow is fixed to the right hand.
- Skirts follow the legs and long hair follows the chest, but nothing is simulated.
- Not measured on a phone, and not connected to a game.
