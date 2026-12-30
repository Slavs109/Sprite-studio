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

## Hollowmere model import (2026-12-28)

Imported [Hollowmere's 3D model pack](assets/3d/hollowmere/README.md) from pinned main commit `6b89af7064909333a995516fc1ecbaaecd9a1c47`: 54 model files, 95 exact model/dependency blobs, 13 rigged animated GLBs, and the separately licensed Knight combat AnimationLibrary with provenance. Byte counts, Git blob identities and glTF dependency closure verified; no engine import/render or APK run for the asset-only transfer. Existing library retained.

## External CC0 source library (2026-12-28)

Added [free source pack catalog](assets/3d/external/README.md): five official pinned KayKit Git submodules (526 indexed GLB/glTF files) plus 56 directly vendored Quaternius models, including 12 rigged animals with 150 clip entries and 44 village GLBs. 37 known exact-duplicate references recorded; no existing assets replaced. Remaining sources queued for free archive acquisition. Run tools/external_assets.py to fetch and check selected packs; no APK or runtime visual test for asset-only import.

Local checkout verified all five exact pinned KayKit submodules, CC0 licenses and all 582 model blobs / glTF dependencies (7/7 packs, 582/582 files). [Verification record](assets/3d/external/VERIFICATION.md). No render or engine test claim.

## Knight classes (2026-12-29)

Added [twelve characters](assets/3d/knight-classes/README.md) on the modular knight rig: Samurai, Necromancer, Dragoon, Corsair, Plague Doctor and Archer, each male and female, with editable Blender source and generator. Existing assets unchanged.

- Redesign: the six women have new bodies, faces, hair and outfits; all twelve carry the approved Dusk Knight finish, one texture set each and a lighter distance version. Owner approval of the look is pending.
- Local evidence: `validate.py` passes for all 12 (41 joints, 76 clips, clip lengths and skin weights match V4). Godot 4.8 imports all 24 GLBs without errors. Pictures reviewed for idle, walking, running and overhead attack.
- Not verified: gear clipping in the other clips, two-handed grips, mobile performance, use in a game. No APK for this asset-only update.

## Dusk Knight refinement (2026-12-29)
Added [a refined Dusk Knight](assets/3d/modular-knight/dusk-refined/README.md) beside the unchanged original. Godot 4.8 import verified (41 bones, 76 clips). The owner approved the look on 2026-12-29. Phone performance and in-game use are pending. No APK for this asset-only update.
