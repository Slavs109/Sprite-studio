# Actual 3D-to-2D citizen sprite production

This reusable Blender 4.3+ pipeline evaluates the named animation on a real skinned `.glb` character or editable `.blend` armature, renders RGBA PNG images, then packs those original pixels into GPU-friendly atlas pages with a JSON index. It does **not** crop illustrated concept art, impersonate 3D with painted sprites, or include any generated starter geometry.

## Dependencies

- Blender 4.3+, command-line executable `blender` (or `--blender /path/to/blender`)
- Python 3.11+ with Pillow (`python -m pip install -r requirements.txt`)
- Blender uses its own Python for scene evaluation, so no pip install is required inside Blender.

Blender is GPL-licensed software; Pillow is HPND-licensed. These tools are used, not redistributed in this folder. Source Blender/GLB assets retain their own documented licenses. No external artwork or model is bundled, and rendered images are derivatives of the user's source model.

## Render the same character at multiple sprite resolutions

From this folder:

```bash
python sprite_atlas.py --model ../../../exports-glb/peasant.glb \
  --clip walk --output /tmp/peasant-256-walk \
  --size 256 --frames 16 --directions 8 --engine cycles --samples 32 --gif

python sprite_atlas.py --model /path/to/citizen.blend \
  --clip harvest --output /tmp/citizen-iso-harvest \
  --size 512 --frames 24 --directions iso4 --engine eevee --gif

python validate_atlas.py /tmp/peasant-256-walk
```

Output must be a **new** directory: the tool refuses to overwrite an existing asset export. Renders are staged in a temporary folder and only published to that output path after all checks pass.

Options:

- `--size 128|256|512`, `--frames 8|16|24|32`
- `--directions 4`: front/right/rear/left, or `8` including diagonals; `iso4`: four diagonals at 35.264° elevation; `iso8`: eight azimuths at that elevation.
- `--engine workbench` for rapid vertex-color QA, `eevee` for PBR if a compatible graphics device is available, or `cycles` for CPU-based PBR offline. Use `--samples` for PBR quality. Workbench is not a production substitute for UV-textured models.
- `--ortho-scale 2.9 --target-height 1.1 --pivot 0 0 0`: fixed world-space framing. Keep these fixed across citizens, directions, sizes and clips to avoid scale drift; adjust to the art bible if source units/proportions differ. Default camera faces the source model's `-Y` forward direction, with a 10° elevation for non-isometric views. `--elevation` can override.
- `--clip` exact NLA track or Action name. Use an existing named action; a missing or ambiguous action fails rather than silently rendering the rest pose.
- `--once` renders the final frame inclusive for one-shots; looping clips sample evenly without duplicating their terminal pose.
- `--rig` selects a named armature in a multi-rig file. Meshes outside that rig's hierarchy or without a modifier targeting it are hidden in the temporary render scene; the source file is never modified. Nonparented gear must be skinned/parented before export.
- `--max-page 512|1024|2048|4096` and `--padding 2` split the sprite atlas into bounded pages.
- `--gif` writes an animated preview from one direction (`--preview-direction front_right`, etc.). By default GIF is composited over neutral dark color to preserve antialiased edges. Use `--gif-transparent` for a separate binary-alpha transparent GIF preview (threshold 128); game PNG pages always retain full alpha and antialiasing.
- `--keep-frames` preserves individual PNG renders plus source render metadata.
- `--threads` controls Blender CPU threads.

The renderer uses one orthographic camera and a fixed three-light studio rig for PBR. Source lights/cameras are disabled only for the temporary render. Models must be rigged and already exported with named animation tracks/art-compatible material assets. Root-motion clips can leave the frame; use an in-place clip or a larger, deliberately chosen uniform frame scale (clipped silhouettes fail validation).

## Generate multiple variants reproducibly

```bash
python batch_atlases.py sample_batch.json --output /tmp/citizen-batch --dry-run
python batch_atlases.py sample_batch.json --output /tmp/citizen-batch
python batch_atlases.py sample_batch.json --output /tmp/citizen-batch --resume
```

The batch manifest is relative to its own directory. Add any modular GLB/Blend source and clip list; size, frame count and direction settings constitute a cross-product. Mark non-loop clips in `once`. The runner refuses overwrites; `--resume` only skips outputs whose source SHA-256, settings, geometry, alpha and timing still validate.

The included sample batch references the preserved v1 model **only as a technical smoke-test asset**. Its appearance is not endorsed as the approved visual target. Point the production manifest at the quality-approved replacement models.

## Godot/2D import metadata

`atlas.json` schema `tinykingdom-sprite-atlas-1` contains:

- `pages` file, SHA-256, width and height.
- `frames`: direction, frame index, page, `rect_px=[x,y,w,h]` with top-left origin, content bounds, `pivot_px=[x,y]` relative to the untrimmed frame, `pivot_normalized`, source frame/time, display duration and original PNG SHA-256.
- Fixed camera settings, source file SHA-256, clip, Blender version and original clip duration.
- Frame counts and playback time; for non-looping clips the final sample has zero-duration endpoint and the final pose should be held after playback completes. For loops, each frame has duration `source_duration_seconds/frame_count`.

A Godot importer can instantiate an AtlasTexture per `rect_px`, assign its region to the corresponding page texture, group by direction and clip, then use SpriteFrames or a shader/MultiMesh billboard. Translate the visual origin so its ground pivot is stable across frames; the page packing does not trim character canvases.

## Quality gates

`python -m unittest -v` tests pixel-exact packing with transparent padding, page splits, metadata/pivots, empty/clipped/static/missing-frame errors. `python validate_atlas.py OUTPUT` checks actual page checksums, mode/size, nonoverlapping frame rectangles, alpha isolation/bounds and consistent pivot and source playback timing. The renderer rejects all-static output across all directions. These are technical checks; review visual quality, clothing clipping, animation quality, contact and frame readability independently before adopting a source character.

The pipeline is offline. No mobile frame-rate claim is made by these image exports; device crowd/render benchmarks belong to the Godot runtime validation.

To make an actual-render turnaround or a visual-review comparison board from an exported clip:

```bash
python turnaround.py /tmp/citizen-iso-harvest --output /tmp/citizen-turnaround.png --index 0
python turnaround.py /tmp/citizen-iso-harvest --output /tmp/compare.png --index 0 --reference /path/to/approved-atlas-reference.png
```

Use `--transparent` to output a transparent PNG turnaround without preview panel backgrounds. The review board displays the independently validated atlas pixels at one shared animation phase, not a generated concept image. Reference and actual pixels remain separate; do not infer artistic approval from this utility.

GIF preview delays are quantized to centiseconds and distribute rounding across samples to preserve overall loop timing. The actual atlas JSON retains unquantized timing for Godot.

### Role library visual QA (multi-angle)

```bash
python role_review.py --library /path/to/exports/glb --output /tmp/role-review \
  --size 256 --columns 8 --engine workbench
# If a generator is producing a known number of GLBs incrementally:
python role_review.py --library /path/to/exports/glb --output /tmp/role-review-live \
  --expected 32 --timeout-sec 480 --size 256 --engine workbench
```

The role-review worker waits for complete GLB headers/files, loads each actual model, selects its named `idle` clip, and renders the same initial animation phase from front three-quarter (+35°), right profile (+90°), and rear (+180°) at a shared camera target/framing. It removes only the temporary scene's character objects between renders, preserving the stage. Each role's source SHA-256 and rendered PNG checksums are retained in `review_frames.json`; the packer validates alpha, framing and checksums before making three labeled contact sheets. `--pack-only` repacks existing verified frames without running Blender. It does not score visual fidelity: a reviewer must actually inspect and compare against the reference and note remaining differences. Use Cycles/EEVEE review shots for final material presentation, Workbench for inexpensive silhouette checks.

For a role-library refinement, re-render only the changed models using the same Workbench camera settings; merge the independently checked results into a new staged union:

```bash
python merge_role_review.py --original-library /tmp/original-glbs \
  --refined-library /tmp/refined-glbs --original-review /tmp/role-review \
  --refined-review /tmp/refined-role-review --staged-library /tmp/merged-glbs \
  --output /tmp/merged-role-review
```

The merger refuses overwrites, validates every source GLB and source-render hash before merging, and verifies a common camera/render setup. By default the new staged source library links to exact originals/refinements; add `--copy-models` for a physically copied staging tree. The model-only final contact sheets can be committed without the private concept comparison. The optional Cycles path does not require OpenImageDenoise; this CPU Blender package had no denoiser, so expect grain at lower sample counts.

### Static LOD3 role billboards

For distant NPCs requiring only a stationary directional silhouette (not a claimed animation), render actual final GLBs with the same production camera scale and the first authored idle pose. Render front, right, rear and left independently; no image mirror is used.

```bash
# Stage a library containing exact final role GLBs. Skip any role with an existing
# quality-checked animated LOD3 (e.g. the peasant) to avoid replacing it.
blender -b -t 2 --disable-autoexec --python-exit-code 1 \
  --python render_review_blender.py -- \
  --library /tmp/exact-role-glbs --output /tmp/static-role-renders \
  --expected 31 --size 128 --engine workbench --ortho-scale 2.9 \
  --target-height 1.1 --views front right rear left
python pack_static_billboards.py --render-directory /tmp/static-role-renders \
  --source-library /path/to/final/glb --output /tmp/static-role-billboards --expected 31
bash test_static_billboard.sh /tmp/static-role-billboards/alchemist_sculpt_lod3.json
```

The packer verifies every actual render and source SHA-256 and outputs flat `<role>_lod3.json` and `<role>_lod3_00.png` files using the existing Godot billboard schema. Four 128px RGBA cells are packed with transparent 2px margins in a 264×264 page, one frame per cardinal direction with a fixed ground pivot and matching pixels/world unit. The `static:true`, `loop:false`, `clip:"idle"` metadata deliberately holds its one real pose and lets the citizen runtime choose nearest supported direction / idle fallback. It makes no claim of occupational or locomotion animation while in a static LOD. The animated peasant uses its separately verified 256px eight-direction walk atlas unchanged.
