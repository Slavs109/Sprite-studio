import bpy
from pathlib import Path
# Technical visual LOD correction: thin equipment/shells may never collapse.
# Base body already includes reconstructed vest/patch/belt appearance, so optional
# duplicate detail shell is omitted at distance rather than creating holes.
for label in ['close','standard']:
 bpy.ops.wm.open_mainfile(filepath=str(Path('farmer-apose-benchmark.blend').resolve()))
 for o in list(bpy.context.scene.objects):
  if o.type!='MESH':continue
  name=o.name
  if name.startswith(('Freestanding farming pitchfork shaft','Separate curved pitchfork tine')):
   # Keep actual original shaft/tines intact at both LODs.
   continue
  if name.startswith(('Separate stitched knee patch','Knee patch sewn edge','Separate fitted waist belt','Brass buckle frame','Vest panel stitched edge')):
   bpy.data.objects.remove(o,do_unlink=True);continue
  if name.startswith(('Separate fitted leather vest panel','Vest lacing')):
   if label=='standard':bpy.data.objects.remove(o,do_unlink=True)
   # Close keeps full solid panel and light laces exactly; avoid collapse holes.
   continue
  o.data.calc_loop_triangles();n=len(o.data.loop_triangles)
  if n<12:continue
  if name.startswith('Friendly separate'):r=.215 if label=='close' else .053
  elif name.startswith('Reconstructed draped'):r=.195 if label=='close' else .073
  elif name.startswith('Modular anatomical'):r=.18 if label=='close' else .070
  elif name.startswith('Actual wrist'):r=.60 if label=='close' else .20
  else:r=.060 if label=='close' else .025
  # Keep small sewn/cloth accessory geometry; no ratio collapse below 4 triangles.
  if n*r<4:r=min(1,4/n)
  bpy.context.view_layer.objects.active=o;md=o.modifiers.new('Targeted LOD','DECIMATE');md.ratio=r;md.use_collapse_triangulate=True
  if len(o.modifiers)>1:bpy.ops.object.modifier_move_up(modifier=md.name)
  bpy.ops.object.modifier_apply(modifier=md.name)
 bpy.ops.export_scene.gltf(filepath='../farmer-apose-benchmark-'+label+'.glb',export_format='GLB',export_animations=True)
