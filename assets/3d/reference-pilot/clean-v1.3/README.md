# Peasant 1.3 reference study
Original Tiny Kingdom citizen atlas peasant is the visual benchmark. Starting
from the fitted reference-conditioned source (1.1.4, 95 joints, original
high-detail reconstruction), this revision explicitly corrects the previous
projected/baked look rather than replacing it with generic character shapes.
- Taubin smooth cleanup retains hair lobe silhouettes and the original
  3D reconstructed proportions; local quadratic skin fits remove inherited
  eye, brow and mouth relief artifacts, applied to low- and high-detail mesh.
- Actual separate smooth surface-fitted eye lenses, thin lids, sculpted brows
  and smile with blink/talk animation; separate brass buttons and belt buckle.
- Reference-sampled semantic material palette, geometric shirt sleeve/V
  neckline masks, controlled low-frequency source tone and warm soft sculpt
  shading. This is artist-authored stylized albedo, not a claim of measured
  physical material reflectance. Retained actual UV PBR with normal bake,
  authored roughness/metalness and baked AO. 
- Refit Sit pose with compensated feet and hips. Existing 10 clips and 95
  joints retained; user-facing viewport includes labeled original 2D ref
  toggle, light presets, face zoom and scrub. The actual 3D remains visible.
- Separate character study: not a production-ready crowd/multiple outfit
  library or exact reference match. Existing user project and main unchanged.
Pipeline: copy v1.1.4 source as source-original.blend; Blender clean_sculpt.py,
face_polish.py, pbr_bake.py, garment.py. Render via render_studio.py and measure
sampled deformation with stretch.py. Maps and actual editable source included.
Source project and TripoSR provenance unchanged; new colors and garment
details original and based on user reference.

Final UV edge correction (after garment.py): run uv_tailor.py in Blender
to bake actual 3D surface positions into the existing UV layout. Copy
Peasant_BaseColor.png to base-before-tailor.png and Peasant_ORM.png to
orm-before-tailor.png, then run tailor_texture.py with NumPy/Pillow. This
uses precise 3D-position-based texel masks instead of raised vest panels.
Run repack_uv.py in Blender to pack updated BaseColor and ORM and export
Peasant-Clean-Final.blend and Peasant-Clean-Final.glb. The actual UV
position data is reproducibly generated, not included in the repository.
A floating-panel prototype was rejected in visual review; it is not
included in the final GLB. The final cleaned body retains original
reference-derived mesh geometry, true PBR maps, original fitted joints
and all ten actions. Geometry P99 sampled stretch Dig 1.57 (v1.2: 1.62);
worst sampled clip P99 <=1.79. This is not a max-edge or production
quality guarantee. Actual rendered comparison uses the original
cropped atlas and final Blender render at matched character height.
