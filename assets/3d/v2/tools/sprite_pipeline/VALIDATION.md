# Validation evidence

Environment: Blender 4.3.2, Python 3.12, Pillow 13.0.0, cloud Linux CPU/software graphics (no physical device tested). The preserved v1 character is deliberately used here as an animation and format fixture, **not an art-quality approval**.

- `python -m unittest -v`: 5/5 tests passed. Covers exact input-to-atlas pixels, padding and page splitting, normalized pivots, frame timing, alpha/background guard, rejecting empty/clipped/missing/static frames, independent checksum validation, rejecting a tampered page and binary-alpha transparent GIF playback (all eight frames).
- Actual GLB `exports-glb/peasant.glb`, `walk`, 128 px, 8 frames, four orthographic directions, Workbench: 32 rendered PNGs and packed atlas plus real animation preview; 0.708333 seconds source track.
- Actual editable `source-blender/citizen_base.blend`, `walk`, 128 px, eight frames, four isometric diagonals, Workbench: 32 rendered PNGs, four atlas pages under 512px; all eight frames unique per direction; 0.708333 seconds source track.
- Same editable Blender model, `jump`, 128 px, eight frames, four isometric diagonals, Workbench, one-shot: 32 rendered PNGs, four atlas pages under 512px, terminal sample at source duration 0.7916667s, per-frame pixel digests, normalized pivots and alpha isolation passed independent atlas validation; animation GIF contains the actual sampled poses.
- Actual GLB `peasant.glb`, `walk`, 128 px, eight frames, four isometric diagonals, EEVEE eight samples: 32 rendered transparent PBR PNGs, single 2048-limit atlas page, 0.708333 seconds source track. Verified page, pixel, alpha and timing metadata; pixel digest migration was applied to this earlier smoke export after the validator added that field. Software EEVEE startup emitted EGL context/cache warnings but rendered all 32 frames successfully; approximately 2–5 seconds per frame after shader initialization. Wrapper now supplies a temporary writable XDG cache rather than altering host preferences. EEVEE hardware performance or Android runtime is not claimed.
- `turnaround.py` verified the actual jump atlas, generated four-angle one-phase contact sheet.
- Batch manifest dry-run: 4 planned jobs / 128 frames, all source paths resolved. Actual one-job batch execution at 256 px, 8 directions, 8 frames rendered 64 unique-frame samples in eight pages under 1024 px, validated all pixel/page checksums and timing, then `--resume` skipped the verified matching source/settings. No production library generated from the rejected v1 models.

All tests generated temporary outputs outside the repository. Production outputs must be rendered afresh from quality-approved replacement models and evaluated visually, including animation contact/foot sliding, material texture fidelity and clothing clipping.

## New sculpt validation (development sample)

An actual new sculpt GLB, `peasant_sculpt.glb` SHA-256 `663aced85fb7a10deeb3439eff3b4c08a79379f6a351ac2894fcd8ee053167c9`, contains skinned UV/vertex-color meshes and nine animation tracks. Rendered `walk` at 256 pixels, eight directions × eight frames = **64 real RGBA frames**. All eight samples per direction were distinct; packed into 1820×1820 and 1820×780 pages, no content at cell borders; page and frame pixel digests, pivot, alpha, frame indices and playback timing independently validated. Eight-frame transparent GIF binary-alpha preview (0 and 255 alpha per frame) plays in 710ms, close to true 0.708333s source loop. The PNG turnaround consists of all eight view angles at the same phase, preserving alpha. Visually reviewed front/rear and complete turnaround; substantially improved swept hair and chibi silhouette over v1, but Workbench lighting is darker than premium reference and rear vest color coverage differs. This is a technical production pipeline checkpoint, **not visual approval** or evidence that all professions are complete.

Any revised sculpt, rig or animation GLB changes the source hash and requires re-rendering the sprite export. Use the source hash in `atlas.json` to determine exact provenance.

## Corrected modular sculpt + full role library development QA

Corrected modular final GLB SHA-256 `b4b6a4cee4d5921166e8af7233b5912d39baecb7fd1f64061c8da8ada4349300` independently verified in all three requested sprite resolutions:

| clip | resolution | directions × samples | distinct real RGBA frames | atlas pages | source duration |
|---|---:|---|---:|---:|---:|
| idle | 128 | 4×8 | 32 | 1 | 2.7916667s |
| walk | 256 | 8×8 | 64 | 2 | 0.7083333s |
| idle | 512 | 4×8 | 32 | 4 | 2.7916667s |

Entire 256px transparent walk GIF: eight actual poses, binary alpha present each frame, 710ms loop; eight-view transparent turnaround PNG also inspected. All output pages/frames/pivots/timings/alpha validated. Does not imply exhaustive generation of every profession × every clip × resolution matrix.

Role-review run loaded all **32** actual generated roles/profile GLBs in an isolated Blender process, rendered their first idle pose from three fixed-scale angles and independently checked **96** transparent PNG renders, input source SHA-256s, and valid image cell margins. No role render failed in the completed Workbench pass. Three model-only labeled contact sheets (2192×1274 each) visually reviewed. The privately provided authoritative concept and actual workbench comparison was reviewed separately without adding source concept pixels to the project.

Visual review identified real strengths (distinct profession hats and tools, sculpted swept hair, consistent stylized forms, age and gender variants), but still not exact reference art: the reference has warmer brighter lighting, more plush/compact broader forms, more elaborate tools/hair/outfits and greater body-build differentiation. Several rear clothing silhouettes show pale triangular overlap patches; scholar glasses absent in reviewed silhouette; undead looks pale/hooded instead of distinctive skull; knight plume and beard segmentation less rounded than intended. These are concrete unresolved art refinements, not passing claims for exact reference match, clipping-free clothing or production art approval.

Optional Cycles CPU trial initially failed because this Blender distribution has no optional OpenImageDenoise support. Changed pipeline to disable the optional denoiser rather than requiring unavailable build features; bounded repeated role-render failure attempts. Workbench evidence is independent and remains passed.

Cycles CPU retry at 32 samples passed: selected knight, mage and peasant role GLBs, three 512px views each (nine genuine PBR renders), all alpha margins, input digests and PNG digests validated, no recurring error. Visually inspected front three-quarter contact: rich purple/gold and brighter warm skin, actual reflective armor, substantially closer material presentation than Workbench; still grain without denoising, very bright helmet highlights and less rounded crest. Optional preview does not substitute for broad 96-image silhouette review or imply exact visual match.

Incremental visual revision: exact changed models (blacksmith, king, knight, lumberjack, miner, noble, scholar, undead) re-rendered from refined GLBs; merged with 24 unchanged actual reviews using source/PNG digest checks and staged symlink union (no overwrite). Core peasant then replaced with final exact branch model (same SHA as 128/256/512 sprite samples and LOD) and re-rendered. Final 32 names and SHA-256s verified directly against branch `assets/3d/v2/exports/glb/`, all 96 frame checks still pass. Final actual updated visuals show round scholar glasses, clear skull-like undead face, rounded knight crest and more distinctive facial hair. Remaining visual gaps include rear clothing overlap patches and less exaggerated body proportions. Additional PBR final branch card displays four exact-source models (knight, mage, peasant, scholar) at 512 px under CPU Cycles studio lights with 32 samples, no optional denoiser; actual render digests verified. Private comparisons are outside version control.
