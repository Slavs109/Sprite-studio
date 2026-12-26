# Validation report

## Checked (cloud Linux container, no GPU, no phone)
- `3D/tests/test_library.py`, 6 tests: every GLB skinned with normalised weights and UV/colour data; only the
  intended body morph on by default; loops close and main bones do not jump; planted feet move at the clip's
  ground speed (walk forward, back, left); sprite atlas sizes match metadata.
- `3D/tests/godot_test.gd`, Godot 4.5.1 headless: all clips import and target real bones; every citizen gets
  its modules; walking, upper-body layer, move_to, root motion and its signal, hat swap, expressions, head
  tracking, deterministic seeds, foot IK on a 12 cm step.
- By eye: front line-up against the atlas, turnaround, all professions, sampled frames of walk, run, forge,
  sword slash, get up and sit down, a Godot render, sprite atlases.

## Falls short of the brief
- **Look:** close in proportions, faces, colours and outfits, but not the atlas. Surfaces are flat colour with
  soft shading; there is no painted texture detail or stitching. Hair is chunkier. The kerchief, the hood and
  the knight's visor are the weakest matches.
- **Rig:** 59 bones (49 deform, 10 sockets), under the 65-100 asked. Each hand has a thumb and one finger
  group. The face uses 9 blend shapes, not facial bones.
- **Weights and deformation:** assigned by code. No hand correction and no corrective shape keys.
- **Control rig:** IK targets and FK/IK switches exist; joint limits are not active. Not tried by hand in Blender.
- **Clips:** all authored from code. Most were not looked at one by one. Clipping (items, skirts, beards
  against arms) has no automatic check. Sitting clips need a chair prop. No retargeting tool.
- **Runtime:** start, stop and turn clips are not wired into locomotion automatically. Ages are scaling, not
  separate proportions. Items are not held with two-hand IK; two-handed grips are authored in the clips.
- **Performance:** triangle counts are above the 2,000-5,000 guide at full detail (about 10k-20k). LOD1 is
  about 5k and LOD2 about 1.6k, but `Citizen` uses Godot's automatic mesh LOD and the billboard, not those
  two files. About 11 draw calls per citizen; meshes are not merged.
- **2D:** only sample atlases are rendered; `tools/sprites.py` makes the others.
- **Not done:** no test on an Android device, no APK, not integrated into Tiny Kingdom.

## Performance numbers
`benchmark_cpu.json` (animation and movement on the container CPU, nothing drawn) and `benchmark_render.json`
(draw calls, primitives and video memory with software rendering, 25 and 100 citizens). Neither says
anything about phone frame rate, and rendering 250 and 500 was not measured.
