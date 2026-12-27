# GL shutdown texture leak: closed for this look-development scene

Candidate 01/02/03 Xvfb/Mesa llvmpipe / Godot 4.5.1 compatibility captured five real frames but logged two shutdown texture errors of 349524 bytes each. Candidate 03 geometry/draw-call budget passed; errors were not ignored.

## Controlled reproduction
Run [52035273371](https://github.com/Slavs109/Sprite-studio/actions/runs/52035273371) added leak_probe.gd, holding camera/renderer/capture lifecycle constant. Blank 0; sky 0; static sky+capture 0; swapping newly-created sky resources+capture 2, same sizes; actual scene without capture and swapping 0. This reproduces with no project mesh or texture, isolating the GL sky replacement route rather than establishing a general asset memory leak.

## Repair and regression
Commit b8b1e0a66a9b9420bf1b4f4c07da31ea7db2d4fe, [run 52035437780](https://github.com/Slavs109/Sprite-studio/actions/runs/52035437780), [artifact 17945787368](https://github.com/Slavs109/Sprite-studio/actions/runs/52035437780/artifacts/17945787368) passed import, all 30 clip motion checks, PBR on all three meshes, five actual captures, triangle/call ceilings, and leak diagnostic. Reuse one Sky and ProceduralSkyMaterial, modify colors in place, no per-camera sky construction. Actual capture log zero leaked textures (now mandatory regression). Independent minimal mutation + capture 0, blank 0, sky 0, sky+capture 0, real scene/no capture 0. Swap control intentionally reproduces two errors and logs them without suppressing. Not claiming an upstream Godot fix or other renderer/physical-device outcome.

Verified desktop software-render metrics: 203972–225024 triangles / 100–110 draw calls; all 1280×800 camera views. No Android performance or visual approval. Visual QA still REVISE.

## Visual gate
Independent candidate03 report `candidate-03.json` points to exact captured commit a00a5e5485c7549637f93ba7aa875da4e6415490. The mesh's bare anatomical head ratio is not verified and must remain null. Need fresh licensed/owner-authored sculpt + retopology, detailed eyes/hands/face/hair/clothing and organic foliage rather than further stretching the old atlas mesh. Candidate preflight and promotion intentionally fail. Preserve previous reference source, main, rig animation library, and current gameplay.
