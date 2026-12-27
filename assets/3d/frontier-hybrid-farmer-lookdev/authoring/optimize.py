import bpy
from pathlib import Path
for label in ['close','standard']:
 bpy.ops.wm.open_mainfile(filepath=str(Path('hybrid-farmer.blend').resolve()))
 for ob in [o for o in bpy.context.scene.objects if o.type=='MESH']:
  ob.data.calc_loop_triangles()
  if len(ob.data.loop_triangles)<8:continue
  bpy.context.view_layer.objects.active=ob;ratio=.10 if label=='close' else .045
  if ob.name.startswith('Friendly reconstructed'):ratio=.275 if label=='close' else .066
  if ob.name.startswith('Sculpted anatomical'):ratio=.22 if label=='close' else .12
  if ob.name.startswith(('Wheat seed','Basket braid','Boot eyelet','Boot cuff seam')):ratio=.045 if label=='close' else .018
  md=ob.modifiers.new('Targeted LOD collapse','DECIMATE');md.ratio=ratio;md.use_collapse_triangulate=True
  bpy.ops.object.modifier_move_up(modifier=md.name);bpy.ops.object.modifier_apply(modifier=md.name)
 bpy.ops.export_scene.gltf(filepath='hybrid-farmer-'+label+'.glb',export_format='GLB',export_animations=True)
