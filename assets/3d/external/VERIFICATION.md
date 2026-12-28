# External asset checkout verification — 2026-12-28

Tested import commit f12ddfa9cf6ffc99377725ff78755020e589b365 using local sparse checkout of Sprite Studio and actual Git submodule initialization (no upstream code executed). Python syntax compilation passed.

| Pack | Model files checked | Result |
|---|---:|---|
| KayKit Adventurers | 32 | Pass |
| KayKit Skeletons | 17 | Pass |
| KayKit Medieval Hexagon | 221 | Pass |
| KayKit Dungeon Remastered | 203 | Pass |
| KayKit Furniture Bits | 53 | Pass |
| Quaternius Ultimate Animated Animals | 12 | Pass |
| Quaternius Medieval Village | 44 | Pass |

Total: 582/582 model files passed exact Git blob SHA, GLB/glTF parsing and in-pack URI dependency resolution. The five KayKit checkout commits and upstream CC0 license files were checked. The 56 directly vendored Quaternius files have their recorded source sizes and identical blob hashes. 37 identical model-file references identified across sources and the existing Hollowmere pack. No game integration, rendering, Godot import, APK, or Android performance test was performed. Pending free archives remain unacquired.

Reproduce: `git submodule update --init -- assets/3d/external/kaykit/adventurers assets/3d/external/kaykit/skeletons assets/3d/external/kaykit/medieval-hexagon assets/3d/external/kaykit/dungeon-remastered assets/3d/external/kaykit/furniture-bits` then `python tools/external_assets.py --verify`.
