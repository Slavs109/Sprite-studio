# Project state
Last updated: 2026-12-25, branch main.

## Desktop studio
Source committed; "Desktop tests" pass on Windows in GitHub Actions. No model weights, installer or Android companion. Next: workflow result retrieval, background removal, frame alignment, identity reference workflows and packaging.

## Rig library (issue 1)
Working:
- Layers with calibrated pivots for the 16 people and 10 animals. The 139 original pictures are unchanged: `test_rigs.py` checks their hashes.
- Every garment fits every body; skin, hair, cloth and hats can be dyed. Tools, shields, saddles, barding, collars.
- 38 human and 14 animal clips with overlays, leg IK on uneven ground, arm IK to a target, springs for hair, capes, tails and ears, ages, breeds and sexes.
- Interactive demo with everything above, including Modular Char figures.
- Used by Tiny Kingdom, branch godot-rebuild, `godot/addons/sprite_rigs` (its SOURCE_COMMIT names the version).

Evidence: `tools/check.sh` (13 groups, no failures), `test_rigs.py` (10 tests), the workflow "Rig library" (rebuild gives the same files, demo pictures, APK on an Android 14 emulator). Pictures in `docs/evidence`; the emulator measurements in `docs/evidence/android/bench.txt`. The emulator screenshots are in the workflow artifact `android-evidence`; nobody has reviewed them yet.

Performance: posing a figure costs about 0.07 ms on a desktop core at full detail and 0.015 ms at the lowest. On the emulator (four shared cores, graphics in software) 60 figures take 13.82 ms to pose at full detail and 1.44 ms at the lowest. Its frame rate says nothing about phones: one figure alone runs at 13.7 fps there.

Known limits:
- Not measured on a phone.
- The pack shows each figure from one side, so there are no front or back views.
- Small flecks at the feet of the tuxedo cat when it lies; a faint line at the horse's shoulder.

Decisions:
- One mesh per figure from one atlas per kind (at most 2048 x 2152), so a figure is one draw call.
- A paint only claims the parts it can be on (`paints` in build.py). Before that, the brown of boots took half the hair and dyes came out in patches.
- `itsybit-agent/godot-paper-doll` has no license and is not used. The other candidates in assets/rigs/UPSTREAM_REUSE.md were not needed.

## 3D citizen atlas (2026-12-26)

- 45 original low-poly chibi GLB prefabs: 20 professions, three base/royal roles, age/body/gender variants, six factions and ten expression presets. Separate body, face, hair, clothes, helmets and gear meshes; Blender base and reproducible source under `assets/3d/source-blender`.
- Retargeted the existing citizen 40-joint hierarchy and all 38 authored human animations directly from the shared `skeletons.json` and `clips.json`. Three socket joints and role-specific work/talk/cheer aliases result in 43 joints and 41 clips per model. Source duration and gameplay event/gear metadata are retained. No changes to the existing 2D sprite assets.
- Local verification: Blender 4.3.2 exports; all 16 desktop/regression tests passed, 45 GLBs validated for geometry/weights/joint hierarchy/durations and aliases, 1,845 actual animation clips imported and exercised in Godot 4.8 headless, checksum list verified. Three Blender renders visually reviewed for the atlas, turnaround and motion. Approx. 94 MB standalone GLB total, 4,768–7,276 triangles per model.
- Limitations: baked motion retargeting is not the original 2D live terrain/target IK solver. Dynamic tool switching, precise two-handed grips, mobile profiling and integration into Tiny Kingdom are not yet done. No APK claimed for this asset-only update.

## Citizen library v2 (development branch citizen-library-production-v2)
Owner rejected v1 visual style. v2 preserves main and previous branches; source and actual exports under assets/3d/v2 and assets/2d/v2. 32 roles/presets, 95-joint runtime + 103-joint artist control rig, 80 modular wardrobe/appearance objects, 221 distinct motions + 3 aliases + 41 root variants, seven runtime category files and six editable Blender category libraries. All 32 actual models and 265 clips imported/played in Godot; 64 LOD1/2 models separately imported, 540 clip instances and 1,822 morph controls tested. Actual all-role three-view and select PBR renders, three-resolution 2D sample atlases, and actual CPU benchmark evidence included. Reference-perfect art remains unapproved; visible garment overlaps, full contextual IK/contact and real Android/GPU profiling remain open. No Tiny Kingdom APK update.
