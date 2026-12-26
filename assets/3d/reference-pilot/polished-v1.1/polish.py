"""Re-fit the reference pilot rig to its actual reconstructed anatomy.
Use full source detail, explicit region weights and bounded original choreographies.
"""
import bpy, math, json, os
from pathlib import Path
from mathutils import Vector, Quaternion, Matrix
import numpy as np
p=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(p/'pilot.blend'))
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
old=bpy.data.objects['Peasant_reference_mesh']
hi=bpy.data.objects['High_detail_reference_source']
# Clear incompatible animations before changing rest pose.
rig.animation_data_clear()
for a in list(bpy.data.actions):bpy.data.actions.remove(a)
for b in rig.pose.bones:b.matrix_basis.identity()
bpy.context.view_layer.update()
# Original artist reconstruction preserved without change. A new 30k mesh
# retains five times the face/hair sample density of the previous 9k candidate.
o=hi.copy();o.data=hi.data.copy();bpy.context.scene.collection.objects.link(o)
o.name='Peasant_polished';o.hide_viewport=False;o.hide_render=False
o.hide_set(False);bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
mod=o.modifiers.new('Reference detail budget','DECIMATE');mod.ratio=30000/len(o.data.polygons)
bpy.ops.object.modifier_apply(modifier=mod.name)
for poly in o.data.polygons:poly.use_smooth=True
bpy.data.objects.remove(old,do_unlink=True)
# Fit anatomy in rig local coords (same world units as mesh).
bpy.context.view_layer.objects.active=rig;rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
bones=rig.data.edit_bones
def lerpmap(x, pairs):return float(np.interp(x,[q[0] for q in pairs],[q[1] for q in pairs]))
zmap=[(0,0),(.13,.08),(.30,.15),(.50,.31),(.61,.44),(.73,.56),(.86,.69),(1.0,.82),(1.15,.93),(2.1,2.1)]
armmap=[(.50,.34),(.597,.42),(.759,.59),(.925,.77),(1.0,.82)]
armnames=('clavicle','upper_arm','forearm','hand','thumb','fingers','index','middle','ring','little','socket_hand','socket_shoulder')
headnames=('head','eye','brow','eyelid','jaw','lip','cheek','hair','socket_head')
# Capture old edit positions before any dependent connected joints update.
oldposes={b.name:(b.head.copy(),b.tail.copy(),b.roll) for b in bones}
for b in bones:b.use_connect=False
for b in bones:
 name=b.name;head,tail,roll=oldposes[name]
 def fit(v):
  x,y,z=v
  if name.startswith(armnames) or name in ('tool','offhand','nock'):
   s=1 if x>=0 else -1
   x=s*lerpmap(abs(x),[(0,0),(.238,.325),(.367,.465),(.438,.515),(.65,.66)])
   z=lerpmap(z,armmap)
   y=y*1.12-.02
  elif name.startswith(headnames):
   # The large reconstructed head extends to z=.89; pivot directly beneath it.
   z=.93+(z-1.15)*1.03
  else:
   z=lerpmap(z,zmap)
   if name.startswith(('thigh','shin','foot','toe')):x*=1.25;y*=1.25
  return Vector((x,y,z))
 b.head=fit(head);b.tail=fit(tail)
 if (b.tail-b.head).length<.015:b.tail=b.head+Vector((0,0,.025))
 b.roll=roll
bpy.ops.object.mode_set(mode='OBJECT')
# Anatomically constrained weight assignment: preserve rigid head and hands;
# taper weights over joints rather than interpolating across the torso.
for g in list(o.vertex_groups):o.vertex_groups.remove(g)
groups={name:o.vertex_groups.new(name=name) for name in ('head','neck','chest','spine_upper','spine_lower','pelvis','upper_arm_l','forearm_l','hand_l','upper_arm_r','forearm_r','hand_r','thigh_l','shin_l','foot_l','thigh_r','shin_r','foot_r')}
def smooth(a,b,x):
 t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
def blend(d,e,t):
 out={k:(1-t)*v for k,v in d.items()}
 for k,v in e.items():out[k]=out.get(k,0)+t*v
 return out
def one(name):return{name:1.}
weight_maps=[]
for v in o.data.vertices:
 x,y,z=v.co;u=abs(x);side='r' if x>=0 else 'l'
 # Continuous transitions across pants/torso (no discontinuous cutoff).
 leg=blend(one('foot_'+side),one('shin_'+side),smooth(.09,.17,z))
 leg=blend(leg,one('thigh_'+side),smooth(.17,.26,z))
 w=blend(one('pelvis'),one('spine_lower'),smooth(.34,.48,z))
 w=blend(w,one('spine_upper'),smooth(.48,.62,z))
 w=blend(w,one('chest'),smooth(.61,.75,z))
 w=blend(leg,w,smooth(.23,.35,z))
 # A continuous mask encompasses the entire fist and excludes the boots.
 shoulder=.27+.12*max(0,min(1,(.76-z)/.30))
 if x<0:shoulder-=.035
 arm=smooth(shoulder-.09,shoulder+.095,u)
 arm*=smooth(.145,.245,z)*(1-smooth(.81,.94,z))
 aw=blend(one('hand_'+side),one('forearm_'+side),smooth(.39,.5,z))
 aw=blend(aw,one('upper_arm_'+side),smooth(.53,.68,z))
 w=blend(w,aw,arm)
 h=smooth(.82,.96,z)
 if z>.78 and u>.39:h=max(h,smooth(.79,.94,z))
 w=blend(w,one('head'),h)
 weight_maps.append(w)
# Mesh adjacency smoothing removes local spikes and discontinuities, while
# keeping the facial area rigid. Preserve exact normalization each pass.
neighbors=[[] for _ in weight_maps]
for e in o.data.edges:
 i,j=e.vertices;neighbors[i].append(j);neighbors[j].append(i)
for iteration in range(8):
 smoothed=[]
 for i,cur in enumerate(weight_maps):
  if o.data.vertices[i].co.z>.97:smoothed.append(one('head'));continue
  adj=neighbors[i];out={k:v*.5 for k,v in cur.items()}
  for j in adj:
   for k,value in weight_maps[j].items():out[k]=out.get(k,0)+.5*value/max(1,len(adj))
  smoothed.append(out)
 weight_maps=smoothed
for v,w in zip(o.data.vertices,weight_maps):
 vals=sorted(w.items(),key=lambda q:q[1],reverse=True)[:4];total=sum(q[1] for q in vals)
 for name,value in vals:
  if value>1e-6:groups[name].add([v.index],value/total,'REPLACE')
o.parent=rig;o.matrix_parent_inverse=rig.matrix_world.inverted()
arm=o.modifiers.new('Fitted reference rig','ARMATURE');arm.object=rig;arm.use_deform_preserve_volume=True
hi.hide_viewport=True;hi.hide_render=True
scene=bpy.context.scene;scene.render.fps=24
# Author bounded pose curves directly against the fitted anatomy.
# Euler instructions are expressed in global anatomical axes, converted to
# each bone's rest-local basis. No bone scaling or limb translations.
def rot(name,x=0,y=0,z=0):
 if name.startswith(('upper_arm','forearm')):x*=.73;y*=.82;z*=.82
 if name.startswith(('thigh','shin','foot')):x*=.82;y*=.82;z*=.82
 b=rig.pose.bones[name];q=b.bone.matrix_local.to_quaternion()
 r=Quaternion((1,0,0),math.radians(x)) @ Quaternion((0,1,0),math.radians(y)) @ Quaternion((0,0,1),math.radians(z))
 b.rotation_mode='QUATERNION';b.rotation_quaternion=q.inverted()@r@q
def pose(a,t):
 s=math.sin(t*math.tau);c=math.cos(t*math.tau)
 for b in rig.pose.bones:b.matrix_basis.identity();b.rotation_mode='QUATERNION'
 if a=='idle':
  rot('head',1.5*s,0,2*s);rot('chest',1.8*s);rot('upper_arm_l',2*s,-2);rot('upper_arm_r',-2*s,2)
 elif a in ('walk','run'):
  scale=1 if a=='walk' else 1.45
  rot('thigh_l',15*scale*s);rot('thigh_r',-15*scale*s)
  rot('shin_l',-9*scale*max(0,-s));rot('shin_r',-9*scale*max(0,s))
  rot('foot_l',-(15*scale*s-9*scale*max(0,-s))+2*s);rot('foot_r',-(-15*scale*s-9*scale*max(0,s))-2*s)
  rot('upper_arm_l',-17*scale*s,-3);rot('upper_arm_r',17*scale*s,3)
  rot('forearm_l',-7-5*max(0,s));rot('forearm_r',-7-5*max(0,-s))
  rot('chest',2+3*(scale-1),0,3*s)
  rot('head',-1.5,1.7*s,-2*s)
  rig.pose.bones['pelvis'].location=rig.pose.bones['pelvis'].bone.matrix_local.to_quaternion().inverted()@Vector((0,0,.012*(1-c*c)))
 elif a in ('work','dig','harvest','attack'):
  # Distinct rhythms and arcs, not slowed versions of the same clip.
  phase=.5-.5*c
  if a=='dig':
   lift=math.sin(math.pi*phase);rot('chest',9+5*phase);rot('head',-4+5*s)
   rot('upper_arm_r',-12-27*lift,4);rot('forearm_r',-8-18*lift)
   rot('upper_arm_l',-10-18*lift,-4);rot('forearm_l',-8-10*lift)
  elif a=='work':
   rot('chest',2+4*phase);rot('head',2*math.sin(t*math.tau))
   rot('upper_arm_r',-15-22*phase,6);rot('forearm_r',-9-14*phase)
   rot('upper_arm_l',-10,-3);rot('forearm_l',-13)
  elif a=='harvest':
   rot('chest',6+9*phase);rot('head',2+3*s)
   rot('upper_arm_r',-10-20*phase,4);rot('forearm_r',-10-10*phase)
   rot('upper_arm_l',-9-14*phase,-4);rot('forearm_l',-7-7*phase)
  else:
   rot('chest',3+3*phase,0,7*s);rot('head',-1,0,-4*s)
   rot('upper_arm_r',-20-12*s,8+7*c);rot('forearm_r',-10-10*phase)
   rot('upper_arm_l',-7,-6);rot('forearm_l',-10)
 elif a=='talk':
  rot('head',3*s,2*s,5*s);rot('chest',-1.8*s)
  rot('upper_arm_r',-12-14*(.5-.5*c),5);rot('forearm_r',-13-9*(.5-.5*c))
  rot('upper_arm_l',-3,-4)
 elif a=='sit':
  rot('thigh_l',-37);rot('thigh_r',-37);rot('shin_l',25);rot('shin_r',25)
  rot('chest',5);rot('head',-2+2*s);rot('upper_arm_l',-13,-2);rot('upper_arm_r',-13,2)
  rig.pose.bones['pelvis'].location=rig.pose.bones['pelvis'].bone.matrix_local.to_quaternion().inverted()@Vector((0,0,-.085))
 elif a=='sleep':
  # Supine rest with tiny breath/nod (not a standing idle).
  rot('root',-75)
  rig.pose.bones['root'].location=rig.pose.bones['root'].bone.matrix_local.to_quaternion().inverted()@Vector((0,-.75,.29))
  rot('chest',1.0*s);rot('head',2+1.2*s,0,2)
  rot('upper_arm_l',-3,-4);rot('upper_arm_r',-3,4)
  rot('thigh_l',-6);rot('thigh_r',-6);rot('shin_l',4);rot('shin_r',4)

clips={'idle':64,'walk':32,'run':22,'talk':56,'work':43,'dig':51,'harvest':58,'attack':32,'sit':64,'sleep':78}
rig.animation_data_create()
for name,duration in clips.items():
 action=bpy.data.actions.new(name);rig.animation_data.action=action
 for frame in range(1,duration+2,2):
  t=(frame-1)/duration;pose(name,t)
  for b in rig.pose.bones:
   b.keyframe_insert('rotation_quaternion',frame=frame,group=b.name)
   if b.name in ('pelvis','root'):b.keyframe_insert('location',frame=frame,group=b.name)
 # force exact closure
 pose(name,1.0)
 for b in rig.pose.bones:
  b.keyframe_insert('rotation_quaternion',frame=duration+1,group=b.name)
  if b.name in ('pelvis','root'):b.keyframe_insert('location',frame=duration+1,group=b.name)
 for fc in action.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
 rig.animation_data.action=None
 track=rig.animation_data.nla_tracks.new();track.name=name
 strip=track.strips.new(name,1,action);track.mute=True
# skin integrity
assert all(v.groups and abs(sum(g.weight for g in v.groups)-1)<1e-4 for v in o.data.vertices)
print('Triangles',sum(len(f.vertices)-2 for f in o.data.polygons),'Bones',len(rig.data.bones),flush=True)
for b in rig.pose.bones:b.matrix_basis.identity()
bpy.context.view_layer.update()
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);o.select_set(True);bpy.context.view_layer.objects.active=rig
for t in rig.animation_data.nla_tracks:t.mute=False
bpy.ops.export_scene.gltf(filepath=str(p/'Peasant-Polished.glb'),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='NLA_TRACKS',export_force_sampling=True,export_yup=True)
for t in rig.animation_data.nla_tracks:t.mute=True
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p/'Peasant-Polished.blend'),compress=True)
# Render actual model across critical poses.
world=bpy.data.worlds.new('Studio');scene.world=world;world.color=(.055,.069,.053)
cam=bpy.data.objects.new('Polish camera',bpy.data.cameras.new('Polish camera'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=2.35
scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='FLAT';scene.display.shading.show_shadows=False;scene.display.shading.show_cavity=False;scene.display.shading.color_type='VERTEX';scene.display.shading.background_type='WORLD'
scene.view_settings.view_transform='Standard';scene.view_settings.exposure=0
scene.render.resolution_x=480;scene.render.resolution_y=480;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
# Edge length ratio evaluates actual skinned geometry in Blender. Nonzero rest
# edges only; report percentile and extreme ratios, not just keys.
rest=np.array([v.co for v in o.data.vertices]);edges=np.array([e.vertices[:] for e in o.data.edges]);length=np.linalg.norm(rest[edges[:,0]]-rest[edges[:,1]],axis=1);mask=length>0.007
report={}
for a in clips:
 track=next(t for t in rig.animation_data.nla_tracks if t.name==a);track.mute=False
 ratios=[]
 for phase in (0,.25,.5,.75):
  frame=1+round(clips[a]*phase);scene.frame_set(frame);bpy.context.view_layer.update()
  dep=bpy.context.evaluated_depsgraph_get();ev=o.evaluated_get(dep);m=ev.to_mesh();positions=np.array([v.co for v in m.vertices]);ev.to_mesh_clear()
  # Decimation already applied; only the armature deforms vertices.
  lengths=np.linalg.norm(positions[edges[:,0]]-positions[edges[:,1]],axis=1);ratio=lengths[mask]/length[mask]
  ratios.append({'phase':phase,'p99':float(np.percentile(ratio,99)),'max':float(ratio.max()),'p01':float(np.percentile(ratio,1))})
  if a in ('idle','dig','harvest','walk','run','work','sit','sleep','attack','talk') and phase in (.25,.5,.75):
   for label,loc in [('front',(0,-4,1.06)),('side',(4,-.5,1.06))]:
    cam.location=loc;cam.rotation_euler=(Vector((0,0,1))-cam.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(p/f'polished-{a}-{label}-{int(phase*100)}.png');bpy.ops.render.render(write_still=True)
 track.mute=True;report[a]=ratios
(p/'stretch-report.json').write_text(json.dumps(report,indent=2))
print('STRETCH',json.dumps({a:max(k['p99'] for k in r) for a,r in report.items()}))
