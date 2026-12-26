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
