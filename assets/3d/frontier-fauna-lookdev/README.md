# Frontier fauna: red fox exploratory candidate (REVISE)

A real rigged and animated fox with reusable, editable Blender source, GLB runtime export, a reproducible adaptation script, and Godot 4.8 look scene. This candidate is not approved: despite rounded forms and modeled amber eyes, nose, and raised ears, source-based anatomy, body silhouette and color detail remain too simplified for premium semi-realistic art. Improve sculpted paws, muzzle, ear shape, body and fur color breakup before promotion.

- Source: KhronosGroup glTF Sample Assets Fox model (PixelMannen, CC0 1.0); rig and animation tomkranis, CC BY 4.0; glTF conversion AsoboStudio and scurest, CC BY 4.0. See authoring/SOURCE.md for original attribution and license terms. Source SHA256 d97044e701822bac5a62696459b27d7b375aada5de8574ed4362edbba94771f7.
- Modifications: weld exported seams, subdivide and smooth, reshape ears, model skinned eyes and nose, optimize geometry; add UV-based microfur normal map and roughness texture, normalize centimetres to metres; retain three source skeletal clips. Modified composite remains CC BY 4.0.
- Rebuild: Blender 4.3.2 --background --python authoring/adapt_fox.py. Source and .blend retained; .gdignore isolates authoring. Final GLB SHA256 f1d6b9e39359f83d1272530372730b96e768b60914cb4d9fa5edafb0958fb4c1.
- GLB binary inspection: 2,962 triangles, 24 joints, five materials; normal, base color and packed roughness texture; three animation tracks Run, Walk and Survey (72 channels each). Estimated dimensions 1.395 x 0.834 m length/height incl ears; scale needs final review. No mobile profiling or LOD chain.
- Godot local actual headless import and entry point: all three clip names present, each played and advanced 0.25s; graphical capture separate CI; no animation visual/foot-lock approval. 
- Quality: visually inspected actual Blender render; recognizable species with improved features but still clay-like and flat fur. REVISE. Not designated production or visual benchmark.
- CI tests import/playback and outputs actual Godot viewport PNG. 
