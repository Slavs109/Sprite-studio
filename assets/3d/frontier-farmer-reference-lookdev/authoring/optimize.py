import bpy
from pathlib import Path
for label,ratio in [('close',.245),('standard',.075)]:
 bpy.ops.wm.open_mainfile(filepath=str(Path('frontier-farmer.blend').resolve()))
 for ob in [o for o in bpy.context.scene.objects if o.type=='MESH']:
  ob.data.calc_loop_triangles()
  if len(ob.data.loop_triangles)<8:continue
  bpy.context.view_layer.objects.active=ob
  ar=[md for md in ob.modifiers if md.type=='ARMATURE'][0]
  md=ob.modifiers.new('LOD collapse','DECIMATE');md.ratio=ratio;md.use_collapse_triangulate=True
  bpy.ops.object.modifier_move_up(modifier=md.name)
  bpy.ops.object.modifier_apply(modifier=md.name)
 bpy.ops.export_scene.gltf(filepath='frontier-farmer-'+label+'.glb',export_format='GLB',export_animations=True)
 print(label,'triangle count',sum(len(o.data.loop_triangles) for o in bpy.context.scene.objects if o.type=='MESH'))
