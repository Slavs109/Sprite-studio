# Peasant 1.1 — repaired reference-derived reconstruction
Source: Peasant-Reference-Rigged-Pilot.blend from Sprite-studio
reference-reconstruction-pilot commit 99c78b07c01463b499fc5a767c840cc34bd91836.
Existing reference-conditioned watertight source retained. This retains actual
reference-based geometry. The original source and TripoSR provenance/licensing
remain in the original pilot README. No new third-party models.
Editable .blend and rigged 30,000-triangle GLB with 95 bones, normalized
weights, 10 new motion clips. Bone pivots were adapted to the original image
reconstruction, notably wrists shifted down to match the fist. Head rigid
except blended neck; smoothed spatial weight masks; limited local rotations;
no stretching bones. True lying sleep, sit pose, compensated boot pitch.
Validation: stretch reports sample each clip at 4 phases. Each comparison
uses the mesh's own rest edge lengths (edges longer than 0.007 local units).
Max sampled P99 Dig ratio 7.09 -> 1.62; this is not a max-edge guarantee.
Some small local skin distortion remains. 30k triangles chosen for this
one-character viewer; not the 2–5k crowd target. No crowd benchmarks.
Reproduce using Blender 4.3, copy original editable .blend as pilot.blend,
run baseline.py and polish.py. The app separately renders original procedural
tool meshes attached to fitted hand joints. The full source detail is
preserved in the .blend hidden mesh.
