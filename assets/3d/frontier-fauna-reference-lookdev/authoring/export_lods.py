import bpy,bmesh,math,json
from pathlib import Path
from mathutils import Vector
P=Path(__file__).resolve().parent;ROOT=P.parent
bpy.ops.wm.open_mainfile(filepath=str(P/'frontier-fox-v3.blend'));rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE');body=bpy.data.objects['Red Fox'];fur=next(o for o in bpy.context.scene.objects if o.name.startswith('Reference directional fur'))
# Preserve source authoring in separate original GLB, make close and smaller mobile texture copies.
def image_res(maxsize):
 for im in bpy.data.images:
  w,h=im.size
  if max(w,h)>maxsize:
   f=maxsize/max(w,h);im.scale(round(w*f),round(h*f));im.pack()
def export(name):
 rig.data.pose_position='POSE';bpy.context.view_layer.update();bpy.ops.export_scene.gltf(filepath=str(ROOT/name),export_format='GLB',export_animations=True,export_animation_mode='NLA_TRACKS',export_image_format='AUTO');
image_res(1024);export('frontier-fox-v3-close.glb')
# Authoring test: sample evaluated geometry sole bounds in rest/idle/walk at several frame positions, after saving exported close animations.
rig.data.pose_position='REST';bpy.context.view_layer.update();
def bounds():
 dep=bpy.context.evaluated_depsgraph_get();ev=body.evaluated_get(dep);me=ev.to_mesh();pts=[ev.matrix_world@v.co for v in me.vertices];ev.to_mesh_clear();return min(p.z for p in pts),max(p.z for p in pts)
report={'rest_close_z':bounds()};rig.data.pose_position='POSE';tracks=list(rig.animation_data.nla_tracks)
for t in tracks:t.mute=True
for name in ['Idle','Walk','Run']:
 a=bpy.data.actions.get(name)
 if a:
  rig.animation_data.action=a;report[name]=[]
  for factor in [0,.25,.5,.75,1]:
   fr=a.frame_range[0]+factor*(a.frame_range[1]-a.frame_range[0]);bpy.context.scene.frame_set(int(fr));bpy.context.view_layer.update();report[name].append([fr,*bounds()])
rig.animation_data.action=None
for t in tracks:t.mute=False
rig.data.pose_position='REST';bpy.context.view_layer.update()
# Standard mobile mesh: retain fewer tuft roots, preserving existing skin and vertex colors.
bm=bmesh.new();bm.from_mesh(fur.data);bm.verts.ensure_lookup_table();remove=[v for v in bm.verts if (v.index//9)%4!=0];bmesh.ops.delete(bm,geom=remove,context='VERTS');bm.to_mesh(fur.data);bm.free()
bpy.ops.object.select_all(action='DESELECT');body.select_set(True);bpy.context.view_layer.objects.active=body;d=body.modifiers.new('Mobile reduction','DECIMATE');d.ratio=2450/6400;bpy.ops.object.modifier_move_up(modifier=d.name);bpy.ops.object.modifier_apply(modifier=d.name)
image_res(512);export('frontier-fox-v3-standard.glb');report['standard_triangles']=sum(len(p.vertices)-2 for o in [body,fur] for p in o.data.polygons);report['rig_bones']=len(rig.data.bones);report['status']='pose bounds only; no claim of planted feet across full gait';(ROOT/'pose-bounds.json').write_text(json.dumps(report,indent=2));print(report)
