# Free external 3D asset library

Added 2026-12-28. Curated for the Hollowmere / Tiny Kingdom stylized low-poly fantasy art direction. 582 GLB/glTF model files listed across seven verified CC0 packs (including animation files, variants and duplicates, not 582 unique designs).

| Pack | Model files | Delivery |
|---|---:|---|
| [kaykit-adventurers](https://github.com/KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0) | 32 | Pinned official Git submodule |
| [kaykit-skeletons](https://github.com/KayKit-Game-Assets/KayKit-Character-Pack-Skeletons-1.0) | 17 | Pinned official Git submodule |
| [kaykit-medieval-hexagon](https://github.com/KayKit-Game-Assets/KayKit-Medieval-Hexagon-Pack-1.0) | 221 | Pinned official Git submodule |
| [kaykit-dungeon-remastered](https://github.com/KayKit-Game-Assets/KayKit-Dungeon-Remastered-1.0) | 203 | Pinned official Git submodule |
| [kaykit-furniture-bits](https://github.com/KayKit-Game-Assets/KayKit-Furniture-Bits-1.0) | 53 | Pinned official Git submodule |
| [quaternius-ultimate-animated-animals](https://quaternius.com/packs/ultimateanimatedanimals.html) | 12 | Vendored GLBs |
| [quaternius-medieval-village](https://quaternius.com/packs/medievalvillage.html) | 44 | Vendored GLBs |

## Use

Run from the Sprite Studio repository root:

```sh
python tools/external_assets.py --list
python tools/external_assets.py --fetch kaykit-adventurers kaykit-skeletons
python tools/external_assets.py --verify quaternius-ultimate-animated-animals quaternius-medieval-village
# All packs (network and disk required for KayKit submodules):
python tools/external_assets.py --fetch
```

KayKit source packs retain their official layouts, licenses, materials, textures and animations. Git submodules pin the exact upstream commits, avoiding copying large source packs and alternative formats into the main repository. A normal non-recursive clone does not contain KayKit payloads until initialized. Quaternius 56 GLBs are directly checked in and ready to import; 12 animated animal GLBs carry 150 animation entries. No showcase code is vendored. The [catalog](catalog.json) contains source evidence, Git blob SHA-1, model paths, known exact-duplicate pointers, and pending sources. Duplicate references avoid redundant inclusion in new games; upstream files are not removed from their packs.

The remaining free-source recommendations (Farm Animal, Fantasy Props, Fantasy Outfits, Universal Animation Library 2, Poly Pizza, Kenney and Poly Haven) are recorded as an acquisition queue, not marked downloaded. Only free tiers with verified redistribution rights may be added. These libraries are intentionally not copied wholesale into games. Select assets per art direction, adapt palette/scale, retain licensing and validate actual Godot imports and mobile performance before production.

No existing Hollowmere asset was replaced. No gameplay or APK changed. The model verification script checks all selected files against Git blob IDs, GLB headers and local glTF dependencies; it does not certify render quality or performance.
