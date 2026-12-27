"""Rig the directly reconstructed seated Dante candidate without inventing movable legs.
Run from Blender 4.3.2 on the exact projected mesh. Three limited seated motion clips.
"""
import bpy,math,sys,os,json
from mathutils import Vector,Quaternion
from math import sin,cos,pi
raw=sys.argv[-2];out=sys.argv[-1];os.makedirs(out,exist_ok=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=raw)
o=next(x for x in bpy.context.scene.objects if x.type=='MESH')
bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
for v in o.data.vertices:
 x,y,z=v.co;v.co=(x,z,-y)
minz=min(v.co.z for v in o.data.vertices)
for v in o.data.vertices:v.co.z-=minz
o.name='Dante_DirectMesh'
# Remove floating islands; retain the main connected asset.
import bmesh
bm=bmesh.new();bm.from_mesh(o.data);unseen=set(bm.verts);islands=[]
while unseen:
 v=unseen.pop();group=[v];front=[v]
 while front:
  v=front.pop()
  for e in v.link_edges:
   w=e.other_vert(v)
   if w in unseen:unseen.remove(w);front.append(w);group.append(w)
 islands.append(group)
big=max(islands,key=len);removed=sum(len(g) for g in islands if g is not big)
bmesh.ops.delete(bm,geom=[v for g in islands if g is not big for v in g],context='VERTS');bm.to_mesh(o.data);bm.free()
# Source artwork uses sRGB. glTF vertex attributes are linear.
def lin(c):return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
for a in o.data.color_attributes:
 for v in a.data:
  c=v.color;v.color=(*[lin(x) for x in c[:3]],c[3])
m=bpy.data.materials.new('Dante_Original_Artwork_PBR');m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Roughness'].default_value=.82;p.inputs['Specular IOR Level'].default_value=.13
a=m.node_tree.nodes.new('ShaderNodeVertexColor');a.layer_name=o.data.color_attributes[0].name;m.node_tree.links.new(a.outputs['Color'],p.inputs['Base Color']);o.data.materials.clear();o.data.materials.append(m)
for f in o.data.polygons:f.use_smooth=True
sm=o.modifiers.new('Surface relaxation','SMOOTH');sm.factor=.40;sm.iterations=3;bpy.ops.object.modifier_apply(modifier=sm.name)
# Keep a real editable UV unwrap, not a billboard.
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(island_margin=.01);bpy.ops.object.mode_set(mode='OBJECT')
arm=bpy.data.armatures.new('Dante_Seated_Skeleton');rig=bpy.data.objects.new('Dante_Seated_Rig',arm);bpy.context.collection.objects.link(rig);bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
def bone(name,head,tail,parent=None):
 b=arm.edit_bones.new(name);b.head=head;b.tail=tail
 if parent:b.parent=arm.edit_bones[parent]
bone('Root',(0,0,0),(0,0,.12));bone('Chest',(-.08,.015,.15),(-.04,.07,.40),'Root')
bone('Head',(-.025,.10,.40),(-.025,.10,.69),'Chest')
bone('Ear.Near',(.04,-.03,.70),(.04,-.10,.85),'Head')
bone('Ear.Far',(-.088,.16,.73),(-.087,.17,.935),'Head')
bone('Tail.Base',(-.14,-.16,.13),(-.14,-.265,.18),'Chest')
bone('Tail.Tip',(-.14,-.265,.18),(-.145,-.29,.32),'Tail.Base')
bpy.ops.object.mode_set(mode='OBJECT')
for b in rig.pose.bones:b.rotation_mode='QUATERNION'
def ease(t,a,b):q=min(1,max(0,(t-a)/(b-a)));return q*q*(3-2*q)
groups={b.name:o.vertex_groups.new(name=b.name) for b in rig.data.bones}
for v in o.data.vertices:
 x,y,z=v.co
 head=ease(z,.35,.48)
 ear1=head*ease(z,.69,.79)*(1-ease(y,-.03,.075))
 ear2=head*ease(z,.73,.84)*ease(y,.02,.09)
 tail=(1-ease(y,-.25,-.15))*(1-ease(z,.36,.43))
 tail2=tail*ease(z,.19,.29)
 w={'Head':max(0,head-ear1-ear2)*(1-tail),'Ear.Near':ear1*(1-tail),'Ear.Far':ear2*(1-tail),'Chest':(1-head)*(1-tail)*ease(z,.035,.15),'Root':(1-head)*(1-tail)*(1-ease(z,.035,.15)),'Tail.Base':tail-tail2,'Tail.Tip':tail2}
 total=sum(w.values());assert total>0
 for n,x in w.items():
  if x>.000001:groups[n].add([v.index],x/total,'REPLACE')
o.parent=rig;mod=o.modifiers.new('Dante skin','ARMATURE');mod.object=rig
def rot(name,axis,a):
 b=rig.pose.bones[name];q=b.bone.matrix_local.to_quaternion().inverted()@Vector(axis);b.rotation_quaternion=Quaternion(q,a)
def motion(t,kind):
 s=sin(2*pi*t)
 rot('Chest',(1,0,0),.012*s)
 rot('Head',(0,0,1),(.065 if kind=='Idle' else .13)*s)
 rot('Ear.Near',(0,1,0),(.035 if kind=='Idle' else .10)*sin(2*pi*t+.4))
 rot('Ear.Far',(0,1,0),-.035*sin(2*pi*t+.5))
 rot('Tail.Base',(0,0,1),(.10 if kind=='Idle' else .28)*sin(4*pi*t))
 rot('Tail.Tip',(0,0,1),(.08 if kind=='Idle' else .18)*sin(4*pi*t-.55))
 if kind=='Look_Around':rot('Head',(0,0,1),.28*s)
def clip(n,frames):
 a=bpy.data.actions.new(n);a.use_fake_user=True;rig.animation_data_create();rig.animation_data.action=a
 for i in range(0,frames+1,2):
  for b in rig.pose.bones:b.rotation_quaternion=(1,0,0,0)
  motion(i/frames,n)
  for b in rig.pose.bones:b.keyframe_insert('rotation_quaternion',frame=i+1,group=b.name)
 for f in a.fcurves:
  for k in f.keyframe_points:k.interpolation='LINEAR'
 rig.animation_data.action=None;t=rig.animation_data.nla_tracks.new();t.name=n;t.strips.new(n,1,a);t.mute=True
for n,f in [('Idle',60),('Happy_Tail_Wag',48),('Look_Around',72)]:clip(n,f)
for b in rig.pose.bones:b.rotation_quaternion=(1,0,0,0)
scene=bpy.context.scene;scene.render.fps=30;scene.frame_set(1)
# Measure actual animated surface before exporting.
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();rest=[v.co.copy() for v in o.evaluated_get(dg).data.vertices]
rig.animation_data.action=bpy.data.actions['Happy_Tail_Wag'];scene.frame_set(7);bpy.context.view_layer.update();animated=o.evaluated_get(dg).data.vertices;delta=[(a.co-b).length for a,b in zip(animated,rest)]
assert max(delta)>.01 and sum(d>.001 for d in delta)>100
rig.animation_data.action=None;scene.frame_set(1)
for b in rig.pose.bones:b.rotation_quaternion=(1,0,0,0)
bpy.ops.wm.save_as_mainfile(filepath=out+'/Dante-Direct.blend',compress=True)
source=o.data.copy();report={'removed_island_vertices':removed,'bones':len(arm.bones),'clips':['Idle','Happy_Tail_Wag','Look_Around'],'vertices_moved_over_1mm':sum(d>.001 for d in delta),'max_displacement':max(delta),'lods':{}}
for level,cap in [('close',9500),('standard',3400)]:
 o.data=source.copy();bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;o.data.calc_loop_triangles()
 dec=o.modifiers.new('LOD reduction','DECIMATE');dec.ratio=cap/len(o.data.loop_triangles);dec.use_collapse_triangulate=True;bpy.ops.object.modifier_move_up(modifier=dec.name);bpy.ops.object.modifier_apply(modifier=dec.name)
 o.data.calc_loop_triangles();report['lods'][level]=len(o.data.loop_triangles);assert len(o.data.loop_triangles)<=cap
 for t in rig.animation_data.nla_tracks:t.mute=False
 bpy.ops.export_scene.gltf(filepath=out+'/Dante-Direct-'+level+'.glb',export_format='GLB',export_animations=True,export_animation_mode='NLA_TRACKS',export_apply=False)
 for t in rig.animation_data.nla_tracks:t.mute=True
(open(out+'/rig-validation.json','w')).write(json.dumps(report,indent=2));print(report)
