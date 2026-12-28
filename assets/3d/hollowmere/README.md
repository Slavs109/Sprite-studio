# Hollowmere 3D model pack

Imported byte-for-byte from [Hollowmere at 6b89af7](https://github.com/Slavs109/Hollowmere/tree/6b89af7064909333a995516fc1ecbaaecd9a1c47) on 2026-12-28. These are the actual game-ready files, not approximations. The original library and Hollowmere are unchanged.

| Category | Models | Contents |
|---|---:|---|
| Characters | 7 | Knight, Barbarian, Mage, Rogue, Smith, Skeleton Warrior and Minion |
| Animals | 3 | Chicken, dog and sheep, each with idle/walk and skin |
| Props, buildings, vegetation | 37 | Village buildings, fences, trees, resources, furniture, dungeon props and scenery |
| Studio pilot | 7 | Knight, Farmer, Undead, farmhouse and oak close/standard variants |

54 GLB/glTF model files, 95 total model/dependency files (~29 MB decimal); 13 GLBs with embedded skeletons and 138 animation entries. Nine terrain PBR maps plus the shared medieval atlas are preserved. [Animation library](animations/) also includes the Godot-specific 24-clip Knight combat library, its original receipt and license. It is not a general retargetable animation pack; use a matching Knight rig and Godot 4.8.

## Use

- GLB assets can be imported directly into Godot or Blender. For glTF props copy the full `props/` directory so linked .bin files and shared PNG remain beside the models.
- For the new pilot models, retain the close/standard variants and choose according to your quality budget. These are Hollowmere's game-ready variants, not replacements for canonical Sprite Studio source models.
- The original `characters/`, `animals/`, `props/`, `textures/`, and `studio_pilot/` layouts are preserved beneath this folder.
- See [manifest.json](manifest.json) for exact blob IDs, sizes, dependency URIs, skeleton and embedded animation inventories. See [provenance](provenance/) for source-level license information and receipts. KayKit assets are CC0-1.0; studio original/derivative assets retain their individual source license declarations. No blanket relicensing of owner-authored assets.

## Validation

Every one of the 95 source assets was fetched from the pinned commit, checked against the source's declared Git blob SHA and size, uploaded with an identical resulting Git blob SHA. All GLBs were checked for v2 header and matching file length, and their JSON inventories parsed. All glTF external buffer/image URIs resolve to imported files. Additional receipts and combat library also retain original Git blobs. No new game build, Godot import, rendering or mobile performance test was run for this transfer; those remain required before shipping a new game using these assets.
