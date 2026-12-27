import bpy
from pathlib import Path
for label in ['close','standard']:
 bpy.ops.wm.open_mainfile(filepath=str(Path('farmer-apose-benchmark.blend').resolve()))
 for o in [x for x in bpy.context.scene.objects if x.type=='MESH']:
  o.data.calc_loop_triangles();n=len(o.data.loop_triangles)
  if n<12:continue
  if o.name.startswith('Friendly separate'):r=.215 if label=='close' else .053
  elif o.name.startswith('Reconstructed draped'):r=.195 if label=='close' else .073
  elif o.name.startswith('Modular anatomical'):r=.18 if label=='close' else .070
  elif o.name.startswith('Actual wrist'):r=.60 if label=='close' else .20
  else:r=.060 if label=='close' else .025
  bpy.context.view_layer.objects.active=o;md=o.modifiers.new('Targeted LOD','DECIMATE');md.ratio=r;md.use_collapse_triangulate=True
  if len(o.modifiers)>1:bpy.ops.object.modifier_move_up(modifier=md.name)
  bpy.ops.object.modifier_apply(modifier=md.name)
 bpy.ops.export_scene.gltf(filepath='farmer-apose-benchmark-'+label+'.glb',export_format='GLB',export_animations=True)
