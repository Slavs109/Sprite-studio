# 3D Asset Library

Separate from the existing 2D paper-craft sprites and rigs. This is the shared location for future original or properly licensed 3D game assets, beginning with Tiny Kingdom's stylized chibi citizens.

## Folder layout

- `citizens/`
- `animals/`
- `buildings/`
- `crops/`
- `props/`
- `clothing-gear/`
- `rigs/`
- `animations/`
- `materials-textures/`
- `source-blender/`
- `exports-glb/`
- `references/`

## Asset guidelines

- Mobile-friendly, stylized low-poly models; target roughly 2–5k triangles per citizen as a starting budget, adjusted after profiling.
- Keep editable Blender sources and game-ready GLB/glTF exports. Use modular clothing, hair, accessories and equipment with compatible rigs; keep animation clips reusable.
- Include asset provenance, license, triangle count, texture sizes, rig/animation compatibility and validation results in the existing asset manifest before integration.
- Reference artwork is concept guidance, not a finished 3D model. The first models and clips are listed below.

## Citizens (first pass)

- `exports-glb/`: eight base citizens and `citizen_kit.glb`, which holds every module on one skeleton (show one of each slot, hide the rest).
- `source-blender/citizen_kit.blend`: editable source.
- `rigs/manifest.json`: 18 bones, the clips (Idle, Walk, Run, Jump, Work, Interact, Emote, Sleep), parts and triangle counts.
- `references/previews/`: renders of the exported files.
- Rebuild: `pip install bpy`, then `python tools/citizens3d/build.py` and `python tools/citizens3d/render.py`. Check: `python -m unittest test_citizens3d`. Rebuilding overwrites the GLB and .blend files.

In Godot 4.5.1 the clips import without looping: set the loop mode for every clip except Jump.

Not yet done: faces and expressions, the 20 professions, female and youth/elder body shapes, faction palettes. The build variants cover torso, legs and boots only. Triangle counts run 4,000 to 6,600, above the 2-5k starting budget for some; not profiled on a phone.
