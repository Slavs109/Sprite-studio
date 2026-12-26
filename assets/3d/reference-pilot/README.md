# Reference reconstruction pilot — Peasant
**Visual candidate only**, not an approved production asset or a replacement for V2.
This is actual image-conditioned 3D surface reconstruction, not a flat sprite.
It is saved separately to protect existing models.

## Deliverables
- Editable Blender 4.3 source: full-detail reconstruction (hidden) and decimated, skinned mesh.
- GLB: 9,000 triangles, vertex colors, one skin, 95 joints, 10 inherited animations.
- Actual mesh turnaround and sampled walk poses, rendered in Blender.
- Godot 4.8 validation: imported skinned mesh; all ten clips change skeletal poses.
- Reproduction tools and upstream CPU compatibility patch.

## Source and licenses
- User's Tiny Kingdom atlas: `character-library` branch, commit
  `c4a1bb3d4e86b4d65625a126510cf48423526041`, `3D/references/citizen_atlas.png`.
  The original reference was provided by the repository owner; not newly redistributed here.
- TripoSR source: <https://github.com/VAST-AI-Research/TripoSR> commit
  `107cefdc244c39106fa830359024f6a2f1c78871` (MIT; license included).
- Weights: <https://huggingface.co/stabilityai/TripoSR> (MIT as identified by official model card).
  Weights were downloaded and inference was performed locally on CPU; the reference was not sent
  to an external inference service. Weights are not included.
- Rig and clips: existing Sprite-studio V2 original assets, commit
  `7de9ce2078f1636b03102495f9079fac9a94ce7f`, `assets/3d/v2/exports/glb/peasant_sculpt.glb`.

## Reproduction notes
Copy tools into a working folder. Obtain matching TripoSR source/weights/config and apply the
included local CPU patch. Use Python with torch 2.6 CPU, scikit-image, scipy, trimesh, Pillow,
and upstream dependencies. Set TRIPOSR_SOURCE to the upstream checkout and TRIPOSR_DINO_CONFIG
to the downloaded ViT configuration directory as expected by the patch. Place weights plus config
in model/. The source atlas peasant crop (19,109,151,285) was manually foreground-masked and
upscaled 4x, then centered on gray as peasant-model-input.png; retain the alpha cutout as
peasant-isolated.png. Set MC_RES=256 for reconstruct.py. Run refine_reference_mesh.py. Copy
the above V2 reference rig as source-rig.glb. Execute Blender headlessly with bind_pilot.py.
Copy the GLB and both validation scripts/files into a temporary Godot project, run
`godot --headless --editor --path . --import`, then `godot --headless --path . --script validate.gd`.
The preprocessed source images are not included, so reproducing the exact mask requires manual
work. The full editable mesh is retained in the .blend.

## Quality findings and next gate
The prior procedural model was rejected as not matching the atlas. Image-conditioned
reconstruction gets much closer in head silhouette, hair, clothes and body proportions.
The single-view mesh initially had 145,090 triangles, including two tiny fragments; the
largest component is watertight. Refinement preserves actual shape and transfers visible
source color onto front-facing 3D surface vertices. The rear is inferred from one view.
Face detail remains softer than reference. Wrist/arm deformation is not production quality.
Transferred skin weights were smoothed and normalized, but the unified surface needs
retopology with independent head, eyes, hair, garment and limb meshes, corrected weights,
and visual review. No face articulation, interchangeable clothing, mobile performance
benchmark or Tiny Kingdom integration has been verified for this pilot. The 9k mesh is
above the 2k–5k standard citizen target. Do not replace production models or mass-generate
the professions until visual acceptance and modular deformation gates pass.
