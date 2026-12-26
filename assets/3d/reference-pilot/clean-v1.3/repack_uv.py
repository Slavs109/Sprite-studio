import bpy
from pathlib import Path
p=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(p/'Peasant-Clean.blend'))
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE');tracks=list(rig.animation_data.nla_tracks)
for t in tracks:t.mute=True
rig.animation_data.action=None
for b in rig.pose.bones:b.matrix_basis.identity()
bpy.context.view_layer.update()
for name in ['Peasant_BaseColor','Peasant_ORM']:
 im=bpy.data.images[name]
 # unpacks previous pixels without overwriting updated PNG, reload then pack
 if im.packed_file:im.unpack(method='REMOVE')
 im.filepath_raw=str(p/(name+'.png'));im.reload();im.pack()
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
for o in bpy.data.objects:
 if o.type=='MESH' and not o.hide_viewport and not o.hide_render:o.select_set(True)
for t in tracks:t.mute=False
bpy.ops.export_scene.gltf(filepath=str(p/'Peasant-Clean-Final.glb'),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='NLA_TRACKS',export_force_sampling=True,export_yup=True,export_vertex_color='NONE')
for t in tracks:t.mute=True
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p/'Peasant-Clean-Final.blend'),compress=True)
