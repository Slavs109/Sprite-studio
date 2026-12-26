"""Blender 4.3+ curve baker for the existing or advanced Citizen skeleton.
Source curves stay untouched. All rotations use normalized quaternions sampled
with linear interpolation (no Bezier overshoot). Authoring FK mode exports
deform joints; runtime terrain IK is separate.
"""
from __future__ import annotations
import math
import sys
import importlib.util
from pathlib import Path
from mathutils import Quaternion,Vector
import bpy
HERE=Path(__file__).resolve().parent
if str(HERE) not in sys.path:sys.path.insert(0,str(HERE))
import catalog
PY_SOURCE=HERE.parent.parent/'source-blender'/'retarget_citizen_rig.py'
spec=importlib.util.spec_from_file_location('citizen_retarget_v1',PY_SOURCE)
v1=importlib.util.module_from_spec(spec);spec.loader.exec_module(v1)
C=catalog.clips()
ALIASES=dict(v1.ALIASES)
WORK=dict(v1.WORK);WORK.update({'fisherman':'fish','noble':'talk','undead':'patrol'})
ROOT_AXES={'yaw':Vector((0,0,1)),'roll':Vector((0,-1,0)),'pitch':Vector((1,0,0))}
def resolve(rig,name):
    if name=='work':return WORK.get(rig.get('role','peasant'),'hoe')
    return ALIASES.get(name,name)
def get_curve(ch,name,t,d=0):
    return v1.sample(ch.get(name),t,d)
def _mul(rig,bname,axis,deg):
    if bname not in rig.pose.bones or abs(deg)<1e-8:return
    b=rig.pose.bones[bname]
    local=b.bone.matrix_local.to_3x3().inverted()@ROOT_AXES[axis]
    b.rotation_quaternion=(b.rotation_quaternion@Quaternion(local,math.radians(deg))).normalized()
def _move(rig,bname,v):
    if bname not in rig.pose.bones:return
    b=rig.pose.bones[bname];b.location+=b.bone.matrix_local.to_3x3().inverted()@Vector(v)
def _length(rig,n,default=.08):
    return rig.pose.bones[n].bone.length if n in rig.pose.bones else default
def _set_fk(rig):
    root=rig.pose.bones.get('root')
    if root:
        for s in ('l','r'):
            for k in ('ik_arm_'+s,'ik_leg_'+s):
                if k in root:root[k]=0.
def pose(rig,name,t,root_motion=False):
    """Set deform transforms at normalized phase t. Runtime props use sockets."""
    src=resolve(rig,name)
    if src not in C:raise KeyError(src)
    a=C[src];ch=a['ch'];t=max(0,min(1,float(t)))
    # Analytical stance progression prevents eased-between-key speed oscillation.
    # Source canonical gait data is unmodified; this logic is only new gait recipes.
    if a.get('foot_lock'):
        ch=dict(ch);lock=a['foot_lock'];stance=lock['stance']
        for side in ('l','r'):
            q=(t+lock['phase_'+side])%1
            u=(q-stance)/(1-stance) if q>=stance else 0
            longitudinal=.5-q/stance if q<stance else -.5+3*u*u-2*u*u*u
            lift=-lock.get('lift_'+side+'_px',lock['lift_px'])*math.sin(math.pi*u)**1.2 if q>=stance else 0
            values={'x':a['stride']*lock['forward']*longitudinal,'y':lift+lock['slope']*longitudinal*3,'z':a['stride']*lock['lateral']*longitudinal}
            for axis,v in values.items():ch['foot_'+side+'_'+axis]=[[0,v],[1,v]]
    _set_fk(rig);v1.pose(rig,ch,t,rig.get('role','peasant'),src)
    get=lambda n,d=0:get_curve(ch,n,t,d)
    if root_motion:
        traj=a.get('trajectory')
        if traj is None and a.get('move') and a.get('stride'):
            traj=[a['stride']*v1.PIX,0.]
        if traj:_move(rig,'root',(traj[1]*t,-traj[0]*t,0.))
    _mul(rig,'root','yaw',get('root_yaw'))
    _mul(rig,'pelvis','roll',get('body_roll')*.65)
    _mul(rig,'pelvis','yaw',get('body_yaw')*.35)
    _mul(rig,'spine_lower','yaw',get('body_yaw')*.30)
    _mul(rig,'spine_upper','yaw',get('body_yaw')*.35)
    _mul(rig,'chest','roll',get('body_roll')*.35)
    _mul(rig,'neck','pitch',get('neck'))
    _mul(rig,'neck','yaw',get('head_yaw')*.32)
    _mul(rig,'head','yaw',get('head_yaw')*.68)
    for s,sign in [('l',-1),('r',1)]:
        _mul(rig,'upper_arm_'+s,'roll',get('arm_'+s+'_roll'))
        _mul(rig,'forearm_'+s,'yaw',get('fore_'+s+'_yaw'))
        _mul(rig,'hand_'+s,'yaw',get('hand_'+s+'_yaw'))
        # Approximate lateral two-link IK using abduction around forward axis.
        z=get('foot_'+s+'_z')*v1.PIX
        leg=_length(rig,'thigh_'+s)+_length(rig,'shin_'+s)
        abduction=math.degrees(math.asin(v1.clamp(z/max(leg,.08),-.7,.7)))
        _mul(rig,'thigh_'+s,'roll',abduction)
        _mul(rig,'foot_'+s,'roll',-abduction)
        curl=v1.clamp(get('fingers_'+s+'_curl',max(0,get('strike'))*.35+get('draw')*.45),0,1)
        _mul(rig,'thumb_tip_'+s,'pitch',curl*28)
        for idx,f in enumerate(('index','middle','ring','little')):
            c=curl*(.75+idx*.08)
            _mul(rig,f+'_base_'+s,'pitch',-c*58)
            _mul(rig,f+'_tip_'+s,'pitch',-c*70)
        _mul(rig,'upper_arm_twist_'+s,'yaw',get('fore_'+s+'_yaw')*.3)
        _mul(rig,'forearm_twist_'+s,'yaw',get('hand_'+s+'_yaw')*.5)
        _mul(rig,'thigh_twist_'+s,'roll',abduction*.15)
        _mul(rig,'shin_twist_'+s,'roll',abduction*.15)
        blink=v1.clamp(get('blink_'+s,get('blink')),0,1)
        wide=v1.clamp(get('eye_wide'),0,1)
        eye=rig.pose.bones.get('eye_'+s)
        if eye:eye.scale=(1+blink*.13,max(.13,1-blink*.78+wide*.18),1+wide*.05)
        _move(rig,'eye_'+s,(0,0,.016*get('gaze_vertical')))
        eye_len=_length(rig,'eye_'+s)
        _move(rig,'eyelid_upper_'+s,(0,0,-eye_len*.47*blink+eye_len*.10*wide))
        _move(rig,'eyelid_lower_'+s,(0,0,eye_len*.18*blink))
        brow=get('brow_'+s,get('brow'))+get('brow_inner')*.7
        _move(rig,'brow_'+s,(0,0,eye_len*.25*brow))
        _mul(rig,'brow_'+s,'roll',sign*(brow*14+get('brow_inner')*8))
        smile=get('smile_'+s,get('smile'));frown=get('frown')
        _move(rig,'lip_corner_'+s,(sign*.009*(smile+frown*.1),0,.015*(smile-frown)))
        _move(rig,'cheek_'+s,(sign*.005*get('cheek'),-.008*get('cheek'),.006*get('cheek')))
    _move(rig,'lip_upper',(0,0,.007*get('eye_wide')))
    _move(rig,'lip_lower',(0,0,-.006*get('jaw')))
    past=(t-.075)%1 if a.get('loop') else max(0,t-.075)
    lag=get_curve(ch,'head',past)-get('head')
    bodylag=get_curve(ch,'spine',past)-get('spine')
    _mul(rig,'hair_front_tip','pitch',v1.clamp(lag*.7,-13,13))
    _mul(rig,'hair_back_tip','pitch',v1.clamp(lag*.95,-21,21))
    for s,sign in [('l',-1),('r',1)]:
        _mul(rig,'hair_side_'+s,'roll',sign*v1.clamp((lag+get('body_roll'))*.5,-10,10))
        _mul(rig,'cape_edge_'+s,'roll',sign*v1.clamp(bodylag*.75,-14,14))
    return a

def _new_fcurve(action,path,index,frames,values,group):
    if len(values)>2 and max(values)-min(values)<1e-6:
        frames=[frames[0],frames[-1]];values=[values[0],values[-1]]
    fc=action.fcurves.new(path,index=index,action_group=group)
    fc.keyframe_points.add(len(frames))
    fc.keyframe_points.foreach_set('co',[v for pair in zip(frames,values) for v in pair])
    for k in fc.keyframe_points:k.interpolation='LINEAR'
    fc.update()
    return fc

def bake_action(rig,name,fps=24,root_motion=False,action_name=None):
    src=resolve(rig,name);a=C[src]
    if fps<8 or fps>120:raise ValueError("sample FPS must be 8..120")
    n=max(2,math.ceil(a['dur']*fps))
    times=sorted({round(i/n,7) for i in range(n+1)}|{round(float(pt[0]),7) for k in a['ch'].values() for pt in k})
    frames=[1+t*a['dur']*fps for t in times]
    bones=[b for b in rig.pose.bones if b.bone.use_deform and not b.name.startswith('CTRL_')]
    paths={b.name: {p:[[] for _ in range(k)] for p,k in [('location',3),('rotation_quaternion',4),('scale',3)]} for b in bones}
    previous={}
    for t in times:
        pose(rig,name,t,root_motion=root_motion)
        for b in bones:
            vals={'location':tuple(b.location),'rotation_quaternion':tuple(b.rotation_quaternion.normalized()),'scale':tuple(b.scale)}
            q=vals['rotation_quaternion'];last=previous.get(b.name)
            if last and sum(x*y for x,y in zip(q,last))<0:q=tuple(-v for v in q)
            previous[b.name]=q;vals['rotation_quaternion']=q
            for p,values in vals.items():
                for j,x in enumerate(values):
                    if not math.isfinite(x):raise ValueError(f'non-finite {name} {b.name} {p}')
                    paths[b.name][p][j].append(x)
    title=action_name or (name+'_root' if root_motion else name)
    action=bpy.data.actions.new(title);action.use_fake_user=True
    action['source_clip']=src
    action['source_duration_seconds']=a['dur']
    action['source_loop']=a['loop']
    action['source_category']=catalog.M[src]['category']
    action['source_metadata_json']=__import__('json').dumps({k:v for k,v in a.items() if k!='ch'})
    action['root_motion']=bool(root_motion);action['fps_sampled']=fps
    for bone,groups in paths.items():
        for prop,components in groups.items():
            p=rig.pose.bones[bone].path_from_id(prop)
            for i,values in enumerate(components):_new_fcurve(action,p,i,frames,values,bone)
    action['loop_behavior']='LOOP_LINEAR' if a.get('loop') else 'LOOP_NONE'
    action.asset_mark()
    if action.asset_data:action.asset_data.description=f"{catalog.M[src]['category']}: {catalog.M[src]['provenance']}"
    return action

def apply(rig,names=None,fps=24,root_motion=False,nla=True):
    """Build reusable actions, named NLA strips. Root alternatives get _root."""
    bpy.context.scene.render.fps=fps;rig.animation_data_create();_set_fk(rig)
    selected=list(C) if names is None else list(dict.fromkeys(names))
    actions=[]
    for n in selected:
        action=bake_action(rig,n,fps,root_motion);actions.append(action)
        if nla:
            track=rig.animation_data.nla_tracks.new();track.name=action.name
            strip=track.strips.new(action.name,1,action);strip.name=action.name
            track.mute=True
    rig.animation_data.action=None
    if actions:pose(rig,selected[0],0,root_motion=root_motion)
    return actions
