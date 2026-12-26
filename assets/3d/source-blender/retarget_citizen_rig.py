"""Retarget Sprite Studio's existing 2D citizen skeleton and authored channels to 3D.
The source pair is the canonical source; never fork or duplicate its animation curves.
"""
import json, math
from pathlib import Path
from mathutils import Vector, Quaternion
import bpy
REPO=Path(__file__).resolve().parents[3]
RIG_DATA=REPO/'rig-preview'/'addons'/'sprite_rigs'/'data'
SKELETON=json.loads((RIG_DATA/'skeletons.json').read_text())['citizen']
SOURCE=json.loads((RIG_DATA/'clips.json').read_text())['humans']['clips']
ALIASES={'work':'hoe','interact':'talk','emote':'cheer'}
WORK={'farmer':'harvest','rancher':'carry','fisher':'fish','miner':'mine','lumberjack':'chop','builder':'hammer','blacksmith':'hammer','carpenter':'saw','tailor':'sweep','chef':'cook','merchant':'carry','innkeeper':'drink','healer':'kneel','alchemist':'cast','mage':'cast','scholar':'read','guard':'ready','knight':'attack','archer':'shoot','bard':'dance','king':'talk','queen':'talk'}
CLIPS=list(SOURCE)+list(ALIASES)
# The input pixels refer to the 256px sprite cell. This ratio matches chibi leg reach.
PIX=.007
SIDE_MAP={'L':'l','R':'r'}
def alias(name):
    if '.' in name:
        base,side=name.split('.')
        return base+'_'+SIDE_MAP[side]
    return name
def bone_layout(build):
    # Identical names and parenting to skeletons.json; artist-calibrated 3D bind transforms.
    layout={
    'root':((0,0,0),(0,0,.15)),
    'pelvis':((0,0,.48),(0,0,.61)),
    'spine_lower':((0,0,.61),(0,0,.73)),
    'spine_upper':((0,0,.73),(0,0,.86)),
    'chest':((0,0,.86),(0,0,1.05)),
    'neck':((0,0,1.05),(0,0,1.15)),
    'head':((0,0,1.15),(0,0,1.72)),
    'jaw':((0,-.19,1.31),(0,-.19,1.37)),
    'hair_front':((0,-.11,1.69),(0,-.11,1.87)),
    'hair_back':((0,.10,1.69),(0,.10,1.87)),
    'cape_upper':((0,.12,1.02),(0,.13,.73)),
    'cape_lower':((0,.13,.73),(0,.15,.35)),
    'skirt_front':((0,-.09,.56),(0,-.10,.21)),
    'skirt_back':((0,.09,.56),(0,.10,.21))}
    for s,side in [(-1,'l'),(1,'r')]:
        x=s*build;sh=(x*.27,0,1.03);el=(x*.39,0,.79);wr=(x*.45,-.015,.57)
        layout.update({
            'clavicle_'+side:((0,0,1.03),sh),
            'upper_arm_'+side:(sh,el),'forearm_'+side:(el,wr),
            'hand_'+side:(wr,(x*.46,-.015,.48)),
            'thumb_'+side:((x*.45-s*.05,-.04,.59),(x*.45-s*.085,-.055,.56)),
            'fingers_'+side:((x*.46,-.015,.54),(x*.46,-.015,.46)),
            'thigh_'+side:((x*.16,0,.50),(x*.17,0,.30)),
            'shin_'+side:((x*.17,0,.30),(x*.17,0,.13)),
            'foot_'+side:((x*.17,0,.13),(x*.17,-.13,.08)),
            'toe_'+side:((x*.17,-.13,.08),(x*.17,-.23,.065)),
            'coat_'+side:((x*.16,0,.55),(x*.18,0,.22)),
            'eye_'+side:((s*.136,-.30,1.463),(s*.136,-.30,1.56)),
            'brow_'+side:((s*.136,-.30,1.586),(s*.136,-.30,1.63))})
    # The existing 2D runtime adds tool/offhand/arrow sockets dynamically.
    layout['tool']=((.45*build,-.015,.57),(.45*build,-.015,.71))
    layout['offhand']=((-.45*build,-.015,.57),(-.45*build,-.015,.71))
    layout['nock']=((.52*build,-.06,.85),(.52*build,-.20,.85))
    assert set(layout)=={n for n,_ in SKELETON}|{'tool','offhand','nock'}
    return layout
HIERARCHY=SKELETON+[['tool','hand_r'],['offhand','hand_l'],['nock','tool']]
def sample(keys,t,default=0.):
    if not keys:return default
    if t<=keys[0][0]:return keys[0][1]
    for (a,x),(b,y) in zip(keys,keys[1:]):
        if t<=b:
            f=(t-a)/max(1e-8,b-a);w=f*f*(3-2*f)
            return x+(y-x)*w
    return keys[-1][1]
def clamp(x,a,b):return min(b,max(a,x))
def pose(rig, channels, t, role, source_name):
    pb=rig.pose.bones
    def get(n,d=0):return sample(channels.get(n),t,d)
    def pitch(b,deg):
        # Rest-local axis corresponding to character-space X. Same sagittal plane as 2D source.
        mat=pb[b].bone.matrix_local.to_3x3()
        axis=mat.inverted()@Vector((1,0,0))
        pb[b].rotation_quaternion=Quaternion(axis,math.radians(deg))
    def move(b,v):
        pb[b].location=pb[b].bone.matrix_local.to_3x3().inverted()@Vector(v)
    def orient(b,deg):
        pitch(b,deg)
    for b in pb:
        b.rotation_mode='QUATERNION';b.rotation_quaternion=(1,0,0,0);b.location=(0,0,0);b.scale=(1,1,1)
    root=get('root')
    pitch('root',root)
    # 2D source death/sleep root translations are sprite pivots. Offset onto floor in 3D.
    if abs(root)>10:
        move('root',(0,-get('root_x')*PIX*.35,.30*abs(math.sin(math.radians(root)))))
    else:
        move('root',(0,-get('root_x')*PIX,-get('root_y')*PIX))
    pb['root'].scale=(get('scale_x',1),get('scale_y',1),get('scale_x',1))
    px=get('pelvis_x')*PIX; pz=-get('pelvis_y')*PIX
    move('pelvis',(0,-px,pz));pitch('pelvis',get('pelvis'))
    bend=get('spine')
    pitch('spine_lower',bend*.6);pitch('spine_upper',bend*.4)
    pitch('chest',get('chest'));pitch('neck',-bend*.3);pitch('head',get('head')-bend*.35)
    move('jaw',(0,0,-.019*get('jaw')));pitch('jaw',get('jaw')*16)
    shut=clamp(get('blink'),0,1)
    for side in ['l','r']:
        eye=pb['eye_'+side];eye.scale=(1+shut*.15,1-shut*.78,1)
        move('eye_'+side,(get('gaze')*.006,0,0))
        pitch('brow_'+side,get('gaze')*.8)
        arm=get('arm_'+side)-bend*.5; fore=get('fore_'+side)
        # Upper/lower arm curves from the existing 2D animator, not replacement cycles.
        pitch('upper_arm_'+side,arm);pitch('forearm_'+side,fore);pitch('hand_'+side,get('hand_'+side))
        move('clavicle_'+side,(0,0,0))
        # Source foot targets, calibrated to each character's two segment lengths.
        thigh=pb['thigh_'+side].bone.length;shin=pb['shin_'+side].bone.length
        forward=get('foot_'+side+'_x')*PIX-px
        down=thigh+shin+pz+get('foot_'+side+'_y')*PIX
        dist=clamp(math.hypot(forward,down),abs(thigh-shin)+.012,thigh+shin-.004)
        aim=math.atan2(forward,max(.035,down))
        bend1=math.acos(clamp((thigh*thigh+dist*dist-shin*shin)/(2*thigh*dist),-1,1))
        knee=math.pi-math.acos(clamp((thigh*thigh+shin*shin-dist*dist)/(2*thigh*shin),-1,1))
        a=-math.degrees(aim+bend1);b=math.degrees(knee)
        pitch('thigh_'+side,a);pitch('shin_'+side,b)
        pitch('foot_'+side,get('foot_'+side+'_a')-a-b-get('pelvis'))
        pitch('toe_'+side,get('foot_'+side+'_a')*.25)
        pitch('coat_'+side,clamp(a*.18,-12,12))
        pitch('fingers_'+side,clamp(-abs(get('strike'))*16-get('draw')*10, -30,0))
        pitch('thumb_'+side,-get('strike')*10)
    # Retarget secondary movement to the named garment/hair parts.
    pitch('hair_front',-get('head')*.16);pitch('hair_back',-get('head')*.35)
    pitch('cape_upper',-bend*.35);pitch('cape_lower',-bend*.55-get('pelvis')*.5)
    pitch('skirt_front',clamp(-bend*.2,-12,12));pitch('skirt_back',clamp(bend*.2,-12,12))
    arm=get('arm_r')-bend*.5;fore=get('fore_r');hand=get('hand_r')
    # Tool posture originates in the same source angle; preserve the grip at the wrist.
    pitch('tool',clamp(get('tool',0)-get('pelvis')-bend-get('chest')-arm-fore-hand,-165,165))
    pitch('offhand',-get('arm_l')-get('fore_l')-get('hand_l')-bend)
    move('nock',(0,get('draw')*.16,0))
def apply(rig):
    rig.animation_data_create()
    fps=24; scene=bpy.context.scene;scene.render.fps=fps
    role=rig.get('role','peasant')
    for name in CLIPS:
        src=(WORK.get(role,'hoe') if name=='work' else ALIASES.get(name,name))
        data=SOURCE[src];action=bpy.data.actions.new(name)
        action['source_clip']=src;action['source_duration_seconds']=data['dur'];action['source_loop']=data.get('loop',True)
        rig.animation_data.action=action
        # Include canonical channel key times + fixed 24Hz samples for eased, IK-curved motion.
        frames=max(2,round(data['dur']*fps))
        times=sorted({i/frames for i in range(frames+1)}|{float(k[0]) for curve in data['ch'].values() for k in curve})
        animated=['root','pelvis','spine_lower','spine_upper','chest','neck','head','jaw','hair_front','hair_back','cape_upper','cape_lower','skirt_front','skirt_back','tool','offhand','nock']+[kind+'_'+s for s in ('l','r') for kind in ('eye','brow','upper_arm','forearm','hand','thigh','shin','foot','toe','coat','fingers','thumb')]
        for t in times:
            pose(rig,data['ch'],t,role,src)
            frame=1+t*frames
            for name_b in animated:
                b=rig.pose.bones[name_b]
                # Rotation only for articulated meshes, translation and scale only where meaningful.
                if name_b not in ('eye_l','eye_r','nock'):b.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=name_b)
                if name_b in ('root','pelvis','jaw','eye_l','eye_r','nock'):b.keyframe_insert(data_path='location',frame=frame,group=name_b)
                if name_b in ('root','eye_l','eye_r'):b.keyframe_insert(data_path='scale',frame=frame,group=name_b)
        rig.animation_data.action=None
        track=rig.animation_data.nla_tracks.new();track.name=name;strip=track.strips.new(name,1,action);strip.name=name;track.mute=False
    return CLIPS
