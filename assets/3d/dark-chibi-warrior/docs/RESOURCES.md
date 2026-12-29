# External resource registry

Every shipped source is CC0 or MIT. No ripped, unlicensed or AI-generated meshes are included.

| Resource | Author | Licence | Version | Used for | Changes |
|---|---|---|---|---|---|
| [MPFB2 / MakeHuman hm08 base, targets, weights](https://github.com/makehumancommunity/mpfb2) | MakeHuman team, Data Collection AB, Joel Palmius, Jonas Hauquier | CC0 1.0 for assets (code is GPLv3 and is not used or shipped) | `30c159e4632c` | Body, eyelids, teeth, tongue, clothing fitting surfaces, face and body morphs, base skin weights | Re-proportioned to semi-chibi, face restyled, weights merged to the studio joints, new UV use and textures |
| [KayKit Adventurers 1.0](https://github.com/KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0) | Kay Lousberg | CC0 1.0 | `672074b73ba2` | Source motion for 44 clips | Retargeted, leg IK, retimed, blended into a combo |
| Quaternius Medieval Village (`Crate`, `Bench_2`) | Quaternius | CC0 1.0 | copy already in this repository | Carry and sit props | None |
| Sprite Studio `character-library` (`bread`, `mug`) | This studio | Studio original | `6b2c8db` | Eat and drink props | None |
| [three.js](https://github.com/mrdoob/three.js) | three.js authors | MIT | 0.170.0 | Browser rendering | None, loaded from a CDN |
| [three-vrm-springbone](https://github.com/pixiv/three-vrm) | pixiv Inc. | MIT | 3.3.3 | Cape, hair and cloth motion in the browser | None, loaded from a CDN |
| [Godot Engine](https://godotengine.org) | Godot contributors | MIT | 4.5.1 | `SpringBoneSimulator3D`, `AnimationTree`, import | None |
| [Blender (bpy)](https://www.blender.org) | Blender Foundation | GPL, tool only | 5.2.6 | Baking, decimation, source file | Not shipped |
| [glTF Validator](https://github.com/KhronosGroup/glTF-Validator) | Khronos | Apache 2.0 | npm | File validation | Not shipped |

## Looked at and not used

| Resource | Why |
|---|---|
| Existing `farmer-apose-benchmark` | Closest existing style, but a fused reconstruction that cannot be split into layers |
| Existing citizen, Knight Studio and Hollowmere models | Different style and no layered bodies. Their rig names and CC0 motion are reused |
| Mixamo | Skipped without a trial. The brief flags its redistribution limits, and this repository is public |
| Poly Haven, ambientCG, CMU mocap, Rigify, MB-Lab, Material Maker | Not evaluated in this pass. The sources above covered the need |

## Made here, and why

Clothing, armour, hair, weapons, textures and 19 clips are original. No CC0 set was found in this style that also shares one skeleton, one set of body morphs and one masking scheme. The generated output is offered under CC0 1.0, matching the library's existing 3D models.
