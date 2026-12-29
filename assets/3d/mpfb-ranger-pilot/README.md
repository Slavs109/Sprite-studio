# MPFB2 Ranger — single-character visual approval candidate
Studio review only, not a released or production-approved asset.

- Blender 4.3.2, MPFB2 2.0.18, source commit 30c159e4632ce72a6c0c6ec9650987cf432608cc.
- Official MakeHuman system assets CC0 pack, source https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip
- Pack SHA256 b542127a8e25547c7c29c19f2d1d2adb9a664c80396ecd694095dbc8028a0107
- Locally built extension zip SHA256 3dd3e0eca0ad1bb8a07c7a3183159d67051ce34c3d7160157601ef706ce2983a
- Upstream LICENSE.md identifies data as CC0 and code GPL-3.0-or-later. Used official skin, low-poly eyes, eyebrow001, eyelashes01, short03, male_casualsuit01 and shoes01. The bundled source model/texture derivatives are CC0; new original styling authored for the studio. No upstream executable code or full asset pack is included.
- Editable dressed donor preset is separate from stylized Blender model. Body mask baked for existing clothes; use original preset to rebuild and refit alternate outfits, not merely remove the current garments.
- Stylized model: 22 meshes, 53-joint MPFB game-engine skeleton, 39,178 triangles, 3 original pilot clips (Idle/Walk/Guard). Separate cloak, belt, bow, quiver, arrows and strap are editable and removable.
- Actual Blender CPU Cycles image. No concept image projection. Actual Godot 4.8 headless import and clip playback/seek succeeded. Not tested on Android, not canonical 43-joint retargeted, not fully wardrobe interchangeable across body shapes; clothing weights and cape need wider pose testing, triangles exceed existing citizen baseline, and style needs owner review. Do not bulk promote.
- Rendering fallback: Eevee failed headless EGL; Cycles CPU without denoising succeeded. GLB exporter warns about multi-image eyebrow/eyelash samplers; check their appearance in engine before production.
- Reproduction: enable MPFB 2.0.18 built from reviewed source in Blender >=4.2; unpack official CC0 system assets and point MPFB user data at their directories. With MPFB_ASSETS set to unpacked root, run create_ranger_preset.py; use shared humanoid-pilot.py with --preset human.ranger.json --output raw-pilot. Open raw-pilot/mpfb-source.blend with Blender and run style_ranger.py. Open ranger-review/Ranger.blend and run animate_ranger.py. Render with render_ranger.py. Set RANGER_OUT to change output. Run the included Godot import smoke against the exported GLB.
