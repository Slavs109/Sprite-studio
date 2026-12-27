import bpy,sys
from pathlib import Path
out=Path(__file__).parent
for name,ratio in [('close',.36),('standard',.11)]:
 bpy.ops.wm.open_mainfile(filepath=str(out/'authoring/frontier-citizen.blend'))
 rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
 meshes=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and not o.hide_viewport]
 tracks=list(rig.animation_data.nla_tracks)
 for t in tracks:t.mute=True
 rig.animation_data.action=None
 for b in rig.pose.bones:b.matrix_basis.identity()
 bpy.context.view_layer.update()
 for ob in meshes:
  ob.data.calc_loop_triangles()
  if len(ob.data.loop_triangles)<150 or ob.data.shape_keys:continue
  bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob
  mod=ob.modifiers.new('Frontier '+name+' LOD','DECIMATE'); mod.ratio=ratio
  # Keep the decimator before armature, retaining original skin weights and UVs.
  bpy.ops.object.modifier_move_to_index(modifier=mod.name,index=0)
  bpy.ops.object.modifier_apply(modifier=mod.name)
 bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
 for ob in meshes:ob.select_set(True)
 for t in tracks:t.mute=False
 bpy.ops.export_scene.gltf(filepath=str(out/f'frontier-citizen-{name}.glb'),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='NLA_TRACKS',export_force_sampling=True,export_yup=True,export_vertex_color='NONE')
