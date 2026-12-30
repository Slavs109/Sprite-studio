# Dusk Knight, refined

The [Dusk Knight](../README.md) with better-made armour: rounded worn edges, belt, helmet and shield rivets, a wrapped sword grip, and hammered metal, leather and cloth surfaces. His face, proportions, colours, 41-bone rig and 76 clips are unchanged, and the earlier model stays as it was. **The owner approved this look on 2026-12-29.** Use it as the reference for dark-fantasy knights.

| File | Triangles | Contents |
| --- | --- | --- |
| `DuskKnightRefined.glb` | 14,782 | Rig, 76 clips, one material with 1024 px textures |
| `DuskKnightRefined-lod1.glb` | 7,391 | Same rig and look, no clips |
| `DuskKnightRefined-lod2.glb` | 3,252 | Same rig and look, no clips |
| `DuskKnightRefined.blend` | | Editable parts, materials, lights and the baked version |

Made live in Blender 5.3.1 with [`recipes/dusk_knight.py`](https://github.com/Slavs109/android-build-tools/blob/studio/blender-live/studio-runtime/blender/recipes/dusk_knight.py). Source: `../DuskKnight.glb`, from the CC0 KayKit Adventurers pack ([licence](../LICENSE-KayKit.txt)).

Checked: Godot 4.8 imports the full model with 41 bones and 76 clips; all three files were re-imported and rendered (`game-files.png`). In Blender the baked model matches the separate parts' outer bounds in a test pose. Not checked: phone performance, gear clipping in every clip, use in a game.
