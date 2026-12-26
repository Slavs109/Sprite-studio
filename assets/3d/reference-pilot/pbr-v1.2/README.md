# Peasant 1.2 PBR and facial polish
Source: Slavs109/Sprite-studio, commit fbdf8d93b8c7787cd1ac5bb2d9f1c77d4741faf3,
assets/3d/reference-pilot/polished-v1.1/Peasant-Polished.blend.
The pre-existing reference-conditioned reconstruction and provenance are
retained. This update adds original surface-conforming 3D eye lenses, rims,
catchlights, brows, mouth and metal buckle geometry; existing 95-joint
armature includes newly weighted facial controls. Eyes blink and close
during sleep; talk has small mouth and brow animation. No external assets.
The 30k body receives a real 1024x1024 UV unwrap and physically based maps:
- BaseColor: baked cleaned vertex color from the user reference surface,
  preserving its stylized baked shading (not pure measured albedo).
- Normal: actual tangent normal bake from the retained 145,086-triangle
  reconstruction to the 30k triangle body, moderated after bake.
- AO: Cycles geometry bake.
- Roughness/Metallic: explicitly authored per skin, hair, cloth, leather,
  and gold surface regions; packed ORM = AO R, roughness G, metallic B.
Final editable Blender file packs the PBR maps; GLB embeds BaseColor, Normal
and ORM for Godot/Three.js. Eye and buckle surfaces use their own physical
materials. UV source layer and original full-detail source remain editable.
The maps are authentic UV textures, not a render or screenshot.
Reproduce from source.blend: inspect_face.py (Blender), clean_face.py
(Python/NumPy/SciPy/Pillow), face_polish.py (Blender), pbr_bake.py (Blender
Cycles, PBR_SIZE=1024), buckle.py (Blender). The final GLB has 12 meshes, 1 skin,
95 bones and 10 clips. Actual Godot validation tests texture imports and
pose change; Android CI separately validates decoded PBR maps. 
The single-character viewer is ~40k total triangles including face/buckle,
not a validated crowd asset. This is a reference pilot, not a claim of exact
visual match. Actual bake-time errors fixed by reacquiring mesh color attribute
after adding a new one. Exporter warned about multiple shader references to
the same packed ORM sampler; final glTF has the same image index for AO and
metallicRoughness, verified by JSON and Godot import.
