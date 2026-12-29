"""Three original pilot motion clips, not a canonical Sprite Studio retarget."""
import bpy, math, os
from mathutils import Vector,Quaternion
from pathlib import Path
out=Path(os.environ.get("RANGER_OUT","ranger-review")).resolve()
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
rig.animation_data_create()
def pose(name,axis,degrees,frame):
    b=rig.pose.bones[name]
    local=b.bone.matrix_local.to_quaternion().inverted() @ Vector(axis)
    b.rotation_mode='QUATERNION';b.rotation_quaternion=Quaternion(local,math.radians(degrees))
    b.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=name)
def clip(name,frames,fn):
    action=bpy.data.actions.new(name);rig.animation_data.action=action
    for f in frames:
        for b in rig.pose.bones:
            b.rotation_mode='QUATERNION';b.rotation_quaternion=(1,0,0,0);b.location=(0,0,0)
        fn(f)
    track=rig.animation_data.nla_tracks.new();track.name=name
    track.strips.new(name,1,action);rig.animation_data.action=None;track.mute=True
def idle(f):
    v=math.sin((f-1)*2*math.pi/60)
    pose('spine_03',(1,0,0),v*2,f)
    pose('head',(0,0,1),v*4,f)
    for s in ['l','r']:pose('upperarm_'+s,(0,1,0),(-1 if s=='l' else 1)*4*v,f)
def walk(f):
    a=math.sin((f-1)*2*math.pi/32)
    for s,sign in [('l',1),('r',-1)]:
        pose('thigh_'+s,(1,0,0),sign*a*22,f)
        pose('calf_'+s,(1,0,0),max(0,-sign*a)*29,f)
        pose('upperarm_'+s,(1,0,0),-sign*a*16,f)
        pose('lowerarm_'+s,(1,0,0),4+max(0,sign*a)*10,f)
    pose('spine_02',(0,0,1),a*4,f)
    pose('head',(0,0,1),-a*3,f)
def guard(f):
    v=math.sin((f-1)*math.pi/40)
    pose('spine_03',(1,0,0),-v*5,f)
    for s,sign in [('l',1),('r',-1)]:
        pose('upperarm_'+s,(0,1,0),sign*10*v,f)
        pose('lowerarm_'+s,(1,0,0),-v*22,f)
    pose('head',(0,0,1),v*8,f)
clip('Idle',[1,16,31,46,61],idle)
clip('Walk',[1,5,9,13,17,21,25,29,33],walk)
clip('Guard',[1,11,21,31,41],guard)
for b in rig.pose.bones:b.rotation_quaternion=(1,0,0,0)
bpy.context.scene.render.fps=30;bpy.context.scene.frame_set(1)
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
for o in bpy.context.scene.objects:
    if o.type=='MESH':o.select_set(True)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Ranger.blend'),compress=True)
for tr in rig.animation_data.nla_tracks:tr.mute=False
bpy.ops.export_scene.gltf(filepath=str(out/'Ranger.glb'),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='NLA_TRACKS',export_force_sampling=True,export_all_influences=False)
