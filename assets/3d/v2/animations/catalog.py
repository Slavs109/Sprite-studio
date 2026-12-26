"""Deterministic authored and source-derived animation curves for Tiny Kingdom.

Canonical 38 curves are loaded unchanged from Sprite Studio. New activities use
authored key poses and physically motivated periodic gait/secondary channels.
Normalized time 0..1; original 2D lengths are in source pixels, angles degrees,
new root-motion trajectories in metres. No third-party animation assets.
"""
from __future__ import annotations
import math,json,copy
from pathlib import Path

REPO=Path(__file__).resolve().parents[4]
SOURCE=REPO/'rig-preview'/'addons'/'sprite_rigs'/'data'/'clips.json'
CATEGORIES={
    'locomotion': 'idle walk run carry climb jump sit kneel crouch ready die'.split(),
    'daily_life': 'eat drink sleep talk wave dance cheer read sweep hug sad'.split(),
    'farming':'dig hoe water plant harvest'.split(),
    'professions':'hammer chop mine saw cook fish'.split(),
    'combat':'hurt attack block shoot cast'.split(),
    'emotions':[],
}
# Prefix masks correspond to deform-bone names; bind at runtime by exact skeleton.
MASKS={
 'lower_body':['root','pelvis','thigh','shin','foot','toe'],
 'upper_body':['spine','chest','neck','clavicle','upper_arm','forearm','hand','arm_twist'],
 'hands_equipment':['hand','thumb','fingers','finger','tool','offhand','nock','socket'],
 'look':['neck','head','eye'],
 'face':['jaw','eye','brow','lip','cheek','mouth','lid'],
 'secondary':['hair','cape','skirt','coat','hat','belt','pendant'],
}
DEFAULT={'scale_y':1,'scale_x':1}
D={}
M={}
def add(name,cat,dur,ch,loop=False,**meta):
    assert name not in D,name
    D[name]={'dur':round(dur,4),'loop':loop,'ch':ch,**meta}
    M[name]={'category':cat,'provenance':'original authored / procedural motion','root_motion':bool(meta.get('trajectory'))}
    return name
def K(*v):
    # Equal intervals for authored keys; always declare both endpoints.
    if len(v)==1: return [[0,float(v[0])],[1,float(v[0])]]
    return [[round(i/(len(v)-1),6),round(float(x),5)] for i,x in enumerate(v)]
def sequential(name,cat,dur,poses,loop=False,**meta):
    # Each pose is a complete explicit stance, omitted channels are rest.
    keys=set().union(*(p.keys() for p in poses))
    channels={k:K(*(p.get(k,DEFAULT.get(k,0)) for p in poses)) for k in sorted(keys)}
    return add(name,cat,dur,channels,loop,**meta)
def variant(name,src,cat,duration=None,scales=None,offsets=None,channels=None,**meta):
    c=copy.deepcopy(D[src]);c['dur']=duration or c['dur'];scales=scales or {};offsets=offsets or {}
    for k in set(scales)|set(offsets):
        c['ch'][k]=[[t,round(v*scales.get(k,1)+offsets.get(k,0),5)] for t,v in c['ch'].get(k,K(DEFAULT.get(k,0)))]
    c['ch'].update(channels or {})
    c.update(meta)
    D[name]=c;M[name]={'category':cat,'provenance':f'derived from {src} with authored pose changes','root_motion':bool(c.get('trajectory'))}
def cyc(fn,n=16):
    v=[[i/n,round(fn(i/n),5)] for i in range(n+1)];v[-1][1]=v[0][1];return v

def gait(name, speed, stride, cycle, knee_lift, forward=1, side=0, lean=4, arm=22, crouch=0, holding=0, slope=0, turn=0):
    """Foot target moves linearly back over planted phase; swing follows a smooth
    lift arc. Coordinates match canonical retarget; trajectory optional/in-place.
    """
    ch={}
    for suffix,phase in [('l',0),('r',.5)]:
        def longitudinal(t):
            q=(t+phase)%1
            # A 60% stance phase, standard walk; less during fast gaits.
            stance=.56 if speed<1.55 else .43
            if q<stance:return (0.5-q/stance)
            u=(q-stance)/(1-stance)
            return -.5+(3*u*u-2*u*u*u)
        def lifting(t):
            q=(t+phase)%1;stance=.56 if speed<1.55 else .43
            return -knee_lift*math.sin(math.pi*(q-stance)/(1-stance))**1.2 if q>=stance else 0
        ch['foot_'+suffix+'_x']=cyc(lambda t: stride*forward*longitudinal(t))
        ch['foot_'+suffix+'_z']=cyc(lambda t: stride*side*longitudinal(t))
        ch['foot_'+suffix+'_y']=cyc(lambda t: lifting(t)+slope*longitudinal(t)*3)
        ch['foot_'+suffix+'_a']=cyc(lambda t: -10*math.sin(2*math.pi*((t+phase)%1))*forward)
        ch['arm_'+suffix]=cyc(lambda t: holding-arm*forward*math.cos(2*math.pi*(t+phase))*(1 if not holding else .20))
        ch['fore_'+suffix]=cyc(lambda t: -5-abs(holding)*.65+arm*.25*math.sin(2*math.pi*(t+phase)))
    ch.update(pelvis_y=cyc(lambda t:crouch+2.2*math.cos(4*math.pi*t)),pelvis=cyc(lambda t:3*math.sin(2*math.pi*t)),body_yaw=cyc(lambda t:7*math.sin(2*math.pi*t)),spine=K(lean),body_roll=cyc(lambda t:side*5*math.cos(2*math.pi*t)),head=cyc(lambda t:-lean*.55+2*math.sin(4*math.pi*t)),head_yaw=K(turn),chest=cyc(lambda t:2.5*math.sin(2*math.pi*t)),blink=K(0,0,0,0,.95,0,0,0,0))
    stance=.56 if speed<1.55 else .43
    distance=stride*.007/stance
    add(name,'locomotion',cycle,ch,True,move=True,speed=distance/cycle,nominal_speed=speed,trajectory=[forward*distance,side*distance],stride=stride,holding=bool(holding),foot_lock={'stance':stance,'phase_l':0,'phase_r':.5,'forward':forward,'lateral':side,'lift_px':knee_lift,'slope':slope})

def stance(**a):return dict(a)
def reach(base, **overrides):return {**base,**overrides}

def build():
    raw=json.loads(SOURCE.read_text())['humans']['clips']
    for name,data in raw.items():
        cat=next((c for c,a in CATEGORIES.items() if name in a),'daily_life')
        D[name]=data;M[name]={'category':cat,'provenance':'canonical Sprite Studio source','root_motion':bool(data.get('move'))}
    # Directional locomotion, different contact patterns, load and grade.
    for cfg in [
        ('walk_slow',.58,35,.95,7,1,0,2,16,0,0,0,0),
        ('walk_brisk',1.18,60,.6,10,1,0,7,28,0,0,0,0),
        ('jog',1.65,67,.56,16,1,0,10,35,0,0,0,0),
        ('sprint',3.25,90,.38,22,1,0,20,43,0,0,0,0),
        ('walk_backward',.7,38,.8,8,-1,0,-3,15,0,0,0,0),
        ('jog_backward',1.4,55,.55,12,-1,0,-5,22,3,0,0,0),
        ('strafe_left',.85,36,.74,10,0,-1,3,11,2,0,0,12),
        ('strafe_right',.85,36,.74,10,0,1,3,11,2,0,0,-12),
        ('walk_forward_left',.93,46,.72,9,.707,-.707,4,22,0,0,0,8),
        ('walk_forward_right',.93,46,.72,9,.707,.707,4,22,0,0,0,-8),
        ('walk_back_left',.75,37,.82,8,-.707,-.707,-3,14,2,0,0,10),
        ('walk_back_right',.75,37,.82,8,-.707,.707,-3,14,2,0,0,-10),
        ('run_strafe_left',1.7,65,.5,15,0,-1,8,20,4,0,0,15),
        ('run_strafe_right',1.7,65,.5,15,0,1,8,20,4,0,0,-15),
        ('sneak',.48,26,1.15,6,1,0,17,9,12,-35,0,0),
        ('crouch_walk',.54,30,.88,6,1,0,19,10,17,0,0,0),
        ('walk_uphill',.72,37,.9,13,1,0,17,17,0,0,1,0),
        ('walk_downhill',.86,50,.78,6,1,0,-10,16,4,0,-1,0),
        ('carry_light',.79,43,.83,9,1,0,2,12,0,-65,0,0),
        ('carry_heavy',.41,25,1.05,5,1,0,-12,1,9,-83,0,0),
        ('carry_shoulder',.64,38,.94,8,1,0,-4,9,4,-115,0,0),
        ('walk_torch',.87,43,.8,8,1,0,1,8,0,-88,0,12),
        ('run_armed',1.9,73,.5,16,1,0,13,18,2,-62,0,0),
        ('patrol',.68,34,.92,8,1,0,2,14,0,-20,0,24),
        ('limp_left',.4,23,1.08,5,1,0,10,8,10,0,0,-8),
    ]:gait(*cfg)
    # Asymmetric limp contact: protect injured left limb.
    D['limp_left']['ch']['foot_l_y']=cyc(lambda t: -2*max(0,math.sin(2*math.pi*t)))
    D['limp_left']['ch']['body_roll']=K(-6,-11,-4,-3,-6)
    D['limp_left']['foot_lock']['lift_l_px']=2
    neutral={}
    squat=stance(pelvis_y=18,spine=20,head=-8,arm_l=-20,arm_r=-20,fore_l=-40,fore_r=-40,foot_l_x=6,foot_r_x=6)
    sit=stance(pelvis_y=30,spine=7,chest=-5,head=2,arm_l=-50,arm_r=-50,fore_l=-45,fore_r=-45,foot_l_x=33,foot_r_x=33,foot_l_y=-4,foot_r_y=-4)
    # Locomotion transitions/contact events, no duplicate timing aliases.
    sequential('sit_down','locomotion',.95,[neutral,reach(squat,arm_l=-58,arm_r=-58),sit],events=[['seat',.83]])
    sequential('stand_up','locomotion',1.08,[sit,reach(squat,spine=38,arm_l=-60,arm_r=-60),neutral],events=[['stand',1]])
    sequential('kneel_down','locomotion',.92,[neutral,reach(squat,foot_r_x=-14,foot_r_y=-8),stance(pelvis_y=23,spine=9,foot_r_x=-22,foot_l_x=15,arm_l=-35,arm_r=-35)])
    sequential('rise_from_kneel','locomotion',.94,[stance(pelvis_y=23,spine=14,foot_r_x=-22,foot_l_x=15,arm_l=-35,arm_r=-35),reach(squat,pelvis_y=13,spine=36,foot_l_x=17),neutral])
    sequential('landing_soft','locomotion',.55,[stance(pelvis_y=-12,foot_l_y=-10,foot_r_y=-10,arm_l=-55,arm_r=-55),reach(squat,pelvis_y=12,spine=24),neutral],events=[['ground_contact',.35]])
    sequential('landing_hard','locomotion',.88,[stance(pelvis_y=-18,arm_l=-85,arm_r=-85,foot_l_y=-15,foot_r_y=-15),reach(squat,pelvis_y=25,spine=45,arm_l=-70,arm_r=-70),reach(squat,pelvis_y=7),neutral],events=[['ground_contact',.28]])
    sequential('falling','locomotion',.9,[stance(arm_l=-70,arm_r=-70,foot_l_y=-12,foot_r_y=-12),stance(arm_l=-110,arm_r=-95,fore_l=-35,fore_r=-35,pelvis_y=-18,root=10,foot_l_y=-17,foot_r_y=-12),stance(arm_l=-70,arm_r=-70,foot_l_y=-12,foot_r_y=-12)],True)
    sequential('jump_forward','locomotion',.87,[neutral,reach(squat,pelvis_y=15),stance(pelvis_y=-29,foot_l_y=-20,foot_r_y=-23,arm_l=-65,arm_r=-65,spine=14),reach(squat,pelvis_y=9),neutral],trajectory=[.85,0],events=[['takeoff',.28],['land',.76]])
    sequential('jump_high','locomotion',1.08,[neutral,reach(squat,pelvis_y=23),stance(pelvis_y=-45,foot_l_y=-33,foot_r_y=-32,arm_l=-115,arm_r=-115,spine=4),reach(squat,pelvis_y=18),neutral],events=[['takeoff',.26],['land',.80]])
    for direction,sign in [('left',-1),('right',1)]:
        for angle in (45,90,180):
            sequential(f'turn_{direction}_{angle}','locomotion',.52+angle/330,[neutral,stance(root_yaw=sign*angle*.28,foot_l_y=-8,foot_l_z=-4,arm_l=-9,arm_r=12,head_yaw=sign*16),stance(root_yaw=sign*angle*.76,foot_r_y=-11,foot_r_z=5,body_yaw=sign*8,head_yaw=sign*7),stance(root_yaw=sign*angle)],turn_degrees=sign*angle)
    sequential('walk_start','locomotion',.55,[neutral,stance(spine=8,pelvis_y=5,arm_l=-15,arm_r=15,foot_r_y=-11,foot_r_x=10),stance(spine=4,arm_l=25,arm_r=-22,foot_l_x=10,foot_r_x=-18)],trajectory=[.31,0])
    sequential('walk_stop','locomotion',.55,[stance(spine=4,arm_r=-20,arm_l=20,foot_l_x=15,foot_r_x=-14),stance(spine=-7,pelvis_y=5,foot_r_x=11,arm_r=-6),neutral],trajectory=[.19,0])
    sequential('run_start','locomotion',.65,[neutral,reach(squat,pelvis_y=6,spine=21,foot_r_x=-17),stance(spine=17,arm_l=-40,arm_r=40,fore_l=-36,fore_r=-30,foot_l_x=18,foot_r_y=-17)],trajectory=[.65,0])
    sequential('run_stop','locomotion',.72,[stance(spine=14,arm_l=-36,arm_r=36,foot_l_x=21,foot_r_x=-20),stance(spine=-14,pelvis_y=12,foot_r_x=24,arm_l=-22,arm_r=-25),neutral],trajectory=[.58,0])
    # Crawl and swim are authored full-body cycles, not rescaled walk.
    sequential('crawl','locomotion',1.24,[stance(root=55,pelvis_y=16,spine=18,arm_l=-70,fore_l=-42,arm_r=-42,fore_r=-58,foot_l_x=14,foot_r_x=-8),stance(root=55,pelvis_y=18,spine=16,arm_l=-43,fore_l=-52,arm_r=-75,fore_r=-38,foot_l_x=-10,foot_r_x=14),stance(root=55,pelvis_y=16,spine=18,arm_l=-70,fore_l=-42,arm_r=-42,fore_r=-58,foot_l_x=14,foot_r_x=-8)],True,trajectory=[.42,0])
    sequential('swim_front','locomotion',1.14,[stance(root=82,arm_l=-145,arm_r=35,fore_l=-35,foot_l_x=9,foot_r_x=-9,head=-13),stance(root=79,arm_l=-35,arm_r=-90,fore_r=-47,body_roll=12,foot_l_x=-13,foot_r_x=13),stance(root=82,arm_l=35,arm_r=-145,fore_r=-35,head=-13,body_roll=-8),stance(root=79,arm_l=-90,arm_r=-35,fore_l=-47,body_roll=-12,foot_l_x=-9,foot_r_x=9),stance(root=82,arm_l=-145,arm_r=35,fore_l=-35,foot_l_x=9,foot_r_x=-9,head=-13)],True,trajectory=[.65,0])
    sequential('swim_tread','locomotion',1.55,[stance(arm_l=-37,arm_r=-37,arm_l_roll=-28,arm_r_roll=28,foot_l_x=16,foot_r_x=-12),stance(arm_l=-70,arm_r=-70,arm_l_roll=-65,arm_r_roll=65,foot_l_x=-16,foot_r_x=12,pelvis_y=-4),stance(arm_l=-37,arm_r=-37,arm_l_roll=-28,arm_r_roll=28,foot_l_x=16,foot_r_x=-12)],True)

    # Idle variation with independently timed gaze, head/body shifts, and blink.
    variant('idle_weight_left','idle','daily_life',3.9,channels={'body_roll':K(2,4,6,4,2),'head_yaw':K(0,-9,-13,-7,0),'blink':K(0,0,0,1,0,0,0,0,0),'arm_r':K(0,4,2,1,0)})
    variant('idle_weight_right','idle','daily_life',4.2,channels={'body_roll':K(-2,-4,-6,-4,-2),'head_yaw':K(0,12,3,8,0),'blink':K(0,0,0,0,1,0,0,0,0),'arm_l':K(0,7,3,7,0)})
    variant('idle_look_around','idle','daily_life',5.1,channels={'head_yaw':K(0,-27,-27,4,29,29,0),'head':K(0,-4,3,5,-7,3,0),'gaze':K(0,-4,-4,0,4,4,0),'blink':K(0,0,1,0,0,1,0)})
    variant('idle_stretch','idle','daily_life',3.3,channels={'arm_l':K(-2,-80,-148,-148,-15,-2),'arm_r':K(2,-90,-145,-145,-16,2),'arm_l_roll':K(0,-18,-45,-45,-9,0),'arm_r_roll':K(0,18,45,45,9,0),'spine':K(1,-3,-13,-12,2,1),'jaw':K(0,.1,.6,.8,.1,0)})
    variant('listen','idle','daily_life',3.15,channels={'head':K(3,-4,4,-6,3),'head_yaw':K(0,-10,-10,-5,0),'gaze':K(0,-2,-2,1,0),'blink':K(0,1,0,0,0),'arm_r':K(4,1,2,4,4)})
    variant('listen_nod','listen','daily_life',2.4,channels={'head':K(4,-11,13,-9,8,4),'neck':K(0,-3,5,-4,2,0)})
    variant('talk_calm','talk','daily_life',3.2,scales={'arm_r':.45,'fore_r':.65,'chest':.5},channels={'head_yaw':K(0,-9,5,-3,0),'jaw':K(.1,.65,.2,.7,.35,1,.1)})
    variant('talk_excited','talk','daily_life',1.9,scales={'arm_r':1.25,'fore_r':.86,'arm_l':1.55},channels={'arm_l_roll':K(0,-25,-48,-20,0),'arm_r_roll':K(0,20,48,15,0),'jaw':K(.2,.9,.2,.75,.2),'head':K(1,-9,4,-10,1)})
    variant('talk_explain','talk','daily_life',3.5,channels={'arm_l':K(-8,-55,-85,-40,-8),'arm_l_roll':K(0,-30,-45,-22,0),'arm_r':K(-30,-65,-36,-76,-30),'fore_r':K(-35,-70,-45,-20,-35),'head_yaw':K(0,14,-7,7,0)})
    variant('signal_point','talk','daily_life',1.45,channels={'arm_r':K(0,-80,-98,-90,0),'fore_r':K(0,-6,-8,-6,0),'arm_r_roll':K(0,22,24,12,0),'head_yaw':K(0,15,18,12,0),'fingers_r_curl':K(0,.82,.82,.7,0)},loop=False)
    variant('drink_long','drink','daily_life',3.2,channels={'head':K(0,-12,-24,-26,-9,0),'fore_r':K(-22,-58,-78,-80,-53,-22),'blink':K(0,0,.8,.8,0,0),'jaw':K(.1,.2,.5,.35,.2,.1)})
    variant('eat_hungry','eat','daily_life',1.05,channels={'jaw':K(0,.9,.05,.8,.05,.65,0),'head':K(2,12,-7,9,-3,2),'fore_r':K(-15,-85,-34,-86,-15)})
    variant('read_page_turn','read','daily_life',3.8,channels={'hand_r':K(0,30,48,30,-25,0),'fore_r':K(-55,-32,-48,-67,-65,-55),'gaze':K(-3,-1,2,4,-4,-3),'head':K(10,12,13,10,9,10)},events=[['page_turn',.55]])
    variant('wave_left','wave','daily_life',1.28,channels={'arm_l':D['wave']['ch']['arm_r'],'fore_l':D['wave']['ch']['fore_r'],'hand_l':D['wave']['ch']['hand_r'],'arm_r':K(4,7,3,4),'fore_r':K(0),'hand_r':K(0),'head_yaw':K(0,-9,-9,0)})
    variant('wave_both','wave','daily_life',1.5,channels={'arm_l':K(-4,-110,-108,-110,-4),'arm_r':K(4,-112,-108,-112,4),'fore_l':K(-5,-25,-54,-25,-5),'fore_r':K(-5,-54,-25,-54,-5),'arm_l_roll':K(0,-40,-45,-40,0),'arm_r_roll':K(0,40,45,40,0)})
    variant('sleep_restless','sleep','daily_life',4.2,channels={'root_yaw':K(0,6,12,6,0),'arm_l':K(-90,-50,-35,-50,-90),'head':K(-8,-12,8,-12,-8),'jaw':K(.16,.2,.42,.2,.16)})
    sequential('wake_up','daily_life',2.25,[stance(root=80,blink=1,pelvis_y=15,arm_r=-10,arm_l=-10),stance(root=32,pelvis_y=26,head=-14,arm_r=-30,arm_l=-30,blink=.4,jaw=.5),reach(sit,arm_l=-95,arm_r=-95,jaw=.8,head=-12),sit])
    sequential('yawn','daily_life',2.4,[neutral,stance(head=-12,jaw=.85,blink=.8,arm_r=-80,fore_r=-82),stance(head=-19,jaw=1,blink=.9,arm_r=-90,fore_r=-88),neutral])
    sequential('rest_bench','daily_life',3.8,[reach(sit,spine=-12,head=-7,arm_l=-30,arm_r=-30),reach(sit,spine=-13,head=4,blink=1,arm_l=-30,arm_r=-30),reach(sit,spine=-12,head=-7,arm_l=-30,arm_r=-30)],True)
    sequential('write','daily_life',1.25,[stance(spine=13,head=22,arm_l=-48,fore_l=-65,arm_r=-59,fore_r=-68,hand_r=10),stance(spine=14,head=23,arm_l=-48,fore_l=-65,arm_r=-61,fore_r=-70,hand_r=-14,tool=18),stance(spine=13,head=22,arm_l=-48,fore_l=-65,arm_r=-59,fore_r=-68,hand_r=10)],True,gear='quill')
    sequential('shop_browse','daily_life',2.8,[stance(head=11,gaze=-2),stance(head=18,head_yaw=22,arm_r=-34,fore_r=-34),stance(head=-2,head_yaw=-12,arm_r=-52,fore_r=-58,jaw=.3),stance(head=11,gaze=-2)],True)
    sequential('trade_offer','daily_life',1.65,[neutral,stance(arm_r=-76,fore_r=-32,arm_l=-46,fore_l=-45,head=9),stance(arm_r=-85,fore_r=-28,arm_l=-50,fore_l=-42,head=-4),neutral],events=[['offer',.62]])
    sequential('trade_receive','daily_life',1.6,[neutral,stance(arm_r=-67,fore_r=-17,arm_l=-67,fore_l=-17,head=8),stance(arm_r=-56,fore_r=-70,arm_l=-56,fore_l=-70,head=18),neutral],events=[['receive',.51]])
    sequential('open_door','daily_life',1.05,[neutral,stance(arm_r=-80,fore_r=-30,arm_r_roll=18,head_yaw=12),stance(arm_r=-91,fore_r=-13,hand_r=25,body_yaw=24,root_yaw=18),neutral],events=[['door_open',.55]])
    sequential('close_door','daily_life',1.08,[stance(arm_r=-86,fore_r=-16,body_yaw=23,arm_r_roll=25),stance(arm_r=-70,fore_r=-49,body_yaw=4,hand_r=-18),neutral],events=[['door_close',.44]])
    pickup_low=stance(pelvis_y=24,spine=54,chest=14,head=8,arm_l=-44,arm_r=-44,fore_l=-32,fore_r=-32)
    holding=stance(arm_l=-56,arm_r=-56,fore_l=-66,fore_r=-66,spine=-5,head=7)
    sequential('pickup_ground','daily_life',1.5,[neutral,pickup_low,holding],events=[['grab',.5]])
    sequential('putdown_ground','daily_life',1.35,[holding,pickup_low,neutral],events=[['release',.5]])
    sequential('pickup_table','daily_life',1.0,[neutral,stance(arm_l=-91,arm_r=-91,fore_l=-10,fore_r=-10,spine=9,head=10),holding],events=[['grab',.5]])
    sequential('putdown_table','daily_life',.95,[holding,stance(arm_l=-91,arm_r=-91,fore_l=-10,fore_r=-10,spine=9,head=10),neutral],events=[['release',.5]])
    sequential('pet_animal','daily_life',1.8,[reach(squat,spine=42,arm_r=-49,fore_r=-32),reach(squat,spine=43,arm_r=-65,fore_r=-20,hand_r=-17),reach(squat,spine=42,arm_r=-49,fore_r=-32)],True,events=[['pet',.45]])
    sequential('carry_injured','daily_life',1.23,[reach(holding,arm_l=-76,arm_r=-85,fore_l=-45,fore_r=-53,head=-6,pelvis_y=5,foot_l_x=10,foot_r_x=-10),reach(holding,arm_l=-76,arm_r=-85,fore_l=-45,fore_r=-53,head=-3,pelvis_y=7,foot_l_x=-10,foot_r_x=10,foot_l_y=-5),reach(holding,arm_l=-76,arm_r=-85,fore_l=-45,fore_r=-53,head=-6,pelvis_y=5,foot_l_x=10,foot_r_x=-10)],True,trajectory=[.45,0])
    sequential('dance_spin','daily_life',1.8,[neutral,stance(root_yaw=90,arm_l=-78,arm_r=-77,arm_l_roll=-55,arm_r_roll=54,foot_l_y=-10),stance(root_yaw=180,arm_l=-110,arm_r=-30,pelvis_y=-6,foot_r_y=-9),stance(root_yaw=270,arm_l=-40,arm_r=-110,foot_l_y=-9),stance(root_yaw=360)],True,turn_degrees=360)
    variant('dance_clap','dance','daily_life',1.3,channels={'arm_l':K(-61,-70,-70,-55,-61),'arm_r':K(-61,-70,-70,-55,-61),'arm_l_roll':K(-20,-6,-6,-30,-20),'arm_r_roll':K(20,6,6,30,20),'fore_l':K(-45,-72,-72,-35,-45),'fore_r':K(-45,-72,-72,-35,-45)},events=[['clap',.3],['clap',.72]])
    sequential('celebrate_jump','daily_life',1.25,[neutral,reach(squat,arm_l=-30,arm_r=-30),stance(pelvis_y=-29,arm_l=-155,arm_r=-155,fore_l=-10,fore_r=-10,arm_l_roll=-29,arm_r_roll=29,jaw=.8,foot_l_y=-22,foot_r_y=-22),reach(squat,arm_l=-42,arm_r=-42),neutral])
    # Occupational libraries. Events and tools are animation/gameplay metadata.
    variant('till_soil_wide','hoe','farming',1.3,channels={'foot_l_x':K(13,9,4,12,13),'foot_r_x':K(-6,-14,-18,-9,-6),'pelvis_x':K(-4,-10,12,8,-4),'body_yaw':K(-12,-32,19,14,-12),'tool':K(5,-31,115,55,5)})
    variant('dig_hard','dig','farming',1.9,scales={'pelvis_y':1.22,'spine':1.18,'arm_r':1.13},channels={'foot_r_y':K(0,-15,0,0,0),'fore_r':K(-38,-16,-50,-78,-38),'head':K(-4,8,13,-5,-4)})
    variant('sow_seeds','plant','farming',1.7,channels={'hand_r':K(0,16,-30,14,0),'arm_r_roll':K(10,18,45,23,10),'fore_r':K(-45,-64,-4,-42,-45),'fingers_r_curl':K(.8,.8,.1,.2,.8)},events=[['seed_release',.52]])
    variant('water_large_can','water','farming',2.8,channels={'spine':K(-9,9,18,-5,-9),'arm_r':K(-50,-71,-67,-56,-50),'fore_r':K(-55,-39,-14,-46,-55),'arm_l':K(-60,-78,-80,-60,-60),'tool':K(0,48,72,25,0)})
    sequential('pull_weeds','farming',1.4,[pickup_low,reach(pickup_low,arm_l=-58,arm_r=-64,fore_r=-6,fore_l=-14),reach(squat,spine=-8,arm_r=-78,fore_r=-82,arm_l=-43,fore_l=-51),pickup_low],True,events=[['pull',.5]])
    variant('harvest_overhead','harvest','farming',1.6,channels={'spine':K(-4,-10,-14,2,-4),'arm_r':K(-90,-148,-130,-55,-90),'fore_r':K(-44,-14,-62,-58,-44),'head':K(-11,-21,-17,-3,-11),'fingers_r_curl':K(.4,.2,.85,.85,.4)},events=[['collect',.52]])
    sequential('feed_animals','farming',1.78,[holding,stance(spine=16,head=21,arm_r=-60,fore_r=-64,arm_l=-65,fore_l=-62,hand_r=15),stance(spine=26,arm_r=-72,fore_r=-24,arm_l=-65,fore_l=-62,hand_r=-24,fingers_r_curl=.1),holding],True,gear='feed_bag',events=[['feed',.61]])
    milking=stance(pelvis_y=24,spine=17,head=13,arm_l=-61,arm_r=-61,fore_l=-53,fore_r=-53,foot_l_x=7,foot_r_x=9)
    sequential('milk_cow','farming',1.02,[reach(milking,fingers_l_curl=.2,fingers_r_curl=.9),reach(milking,arm_l=-66,arm_r=-61,fore_l=-65,fore_r=-41,fingers_l_curl=.9,fingers_r_curl=.2),reach(milking,fingers_l_curl=.2,fingers_r_curl=.9)],True,events=[['milk',.25],['milk',.75]])
    sequential('collect_eggs','farming',1.7,[reach(squat,spine=38,arm_r=-54,fore_r=-16),reach(squat,spine=30,arm_r=-61,fore_r=-64,arm_l=-58,fore_l=-60,fingers_r_curl=.8),holding,reach(squat,spine=38,arm_r=-54,fore_r=-16)],True,events=[['egg_pickup',.32]])
    variant('cut_grass','harvest','farming',1.35,channels={'pelvis_x':K(-7,9,12,-8,-7),'body_yaw':K(-28,-15,32,10,-28),'spine':K(21,31,23,18,21),'arm_l_roll':K(-20,-45,-16,-8,-20),'arm_r_roll':K(32,48,16,10,32),'tool':K(105,40,-85,80,105)},gear='scythe')
    variant('carry_produce','carry','farming',.91,channels={'arm_r':K(-65,-69,-65,-69,-65),'arm_l':K(-65,-68,-65,-68,-65),'fore_l':K(-69),'fore_r':K(-69),'head_yaw':K(2,8,2,-4,2)},gear='produce_basket',trajectory=[.52,0])
    sequential('load_produce_cart','farming',1.95,[pickup_low,holding,stance(arm_l=-107,arm_r=-107,fore_l=-20,fore_r=-20,spine=2,head=7),neutral],events=[['collect',.24],['load',.73]])
    sequential('unload_produce_cart','farming',1.7,[neutral,stance(arm_l=-114,arm_r=-114,fore_l=-21,fore_r=-21,spine=3,head=7),holding,pickup_low],events=[['grab',.35],['unload',.9]])
    variant('rake_garden','sweep','farming',1.55,channels={'spine':K(16,32,26,12,16),'arm_r':K(-55,-31,-72,-47,-55),'fore_r':K(-44,-9,-35,-50,-44),'arm_l':K(-38,-69,-60,-38,-38),'pelvis_x':K(4,11,-6,-8,4)},gear='rake')
    sequential('prune_branch','farming',1.22,[stance(arm_r=-128,fore_r=-35,arm_l=-104,fore_l=-20,head=-21),stance(arm_r=-135,fore_r=-58,hand_r=12,fingers_r_curl=.9,arm_l=-107,fore_l=-20,head=-18),stance(arm_r=-128,fore_r=-35,arm_l=-104,fore_l=-20,head=-21)],True,gear='shears',events=[['snip',.43]])

    variant('mine_low_vein','mine','professions',1.23,channels={'spine':K(23,35,39,17,23),'head':K(9,17,12,6,9),'arm_r':K(-70,-126,-76,-51,-70),'tool':K(45,-40,130,75,45),'pelvis_y':K(6,12,17,9,6)})
    variant('mine_overhead','mine','professions',1.45,channels={'spine':K(-9,-18,-7,-5,-9),'head':K(-17,-24,-17,-10,-17),'arm_r':K(-105,-161,-141,-87,-105),'fore_r':K(-40,-18,-70,-48,-40),'tool':K(35,-30,135,65,35)})
    variant('chop_heavy_trunk','chop','professions',1.65,channels={'body_yaw':K(-21,-60,45,24,-21),'arm_r_roll':K(18,42,31,9,18),'arm_l_roll':K(-30,-46,-22,-14,-30),'pelvis_x':K(-9,-17,15,8,-9),'tool':K(20,-48,138,83,20)})
    variant('saw_high','saw','professions',.72,channels={'arm_r':K(-104,-126,-104,-78,-104),'arm_l':K(-78,-84,-78,-71,-78),'fore_r':K(-22,-36,-22,-48,-22),'spine':K(5,8,5,2,5),'tool':K(95,100,95,90,95)})
    variant('hammer_small','hammer','professions',.64,scales={'spine':.35,'arm_r':.66,'fore_r':.83},channels={'hand_r':K(2,-24,30,2),'tool':K(55,-25,105,55)})
    variant('blacksmith_forge','hammer','professions',1.36,channels={'arm_r':K(-45,-130,-75,-44,-45),'fore_r':K(-40,-22,-8,-43,-40),'arm_l':K(-65,-72,-65,-65,-65),'head':K(12,1,18,9,12),'pelvis_y':K(1,6,3,1,1),'tool':K(0,-32,136,45,0)},gear='blacksmith_hammer',events=[['forge_strike',.51]])
    sequential('forge_tongs','professions',1.54,[stance(spine=19,head=12,arm_l=-67,fore_l=-40,arm_r=-75,fore_r=-32),stance(spine=21,head=17,arm_l=-69,fore_l=-11,arm_r=-80,fore_r=-39,hand_l=24),stance(spine=19,head=12,arm_l=-67,fore_l=-40,arm_r=-75,fore_r=-32)],True,gear='tongs')
    variant('cook_stir','cook','professions',1.3,channels={'arm_r_roll':K(12,35,22,5,12),'hand_r':K(-16,18,28,-18,-16),'fore_r':K(-59,-65,-52,-42,-59),'head':K(12,13,9,15,12)})
    sequential('cook_knead','professions',1.2,[stance(spine=22,head=23,arm_l=-61,arm_r=-61,fore_l=-46,fore_r=-46),stance(spine=29,head=19,arm_l=-89,arm_r=-89,fore_l=-18,fore_r=-18,hand_l=19,hand_r=19),stance(spine=22,head=23,arm_l=-61,arm_r=-61,fore_l=-46,fore_r=-46)],True,gear='dough',events=[['press',.5]])
    sequential('cook_slice','professions',.88,[stance(spine=19,head=16,arm_l=-66,fore_l=-44,arm_r=-67,fore_r=-56),stance(spine=23,head=21,arm_l=-66,fore_l=-44,arm_r=-62,fore_r=-21,hand_r=18),stance(spine=19,head=16,arm_l=-66,fore_l=-44,arm_r=-67,fore_r=-56)],True,gear='kitchen_knife',events=[['slice',.5]])
    variant('fish_cast','fish','professions',1.6,channels={'arm_r':K(-45,-148,-121,-65,-45),'fore_r':K(-42,-47,-12,-15,-42),'arm_l':K(-43,-89,-65,-49,-43),'tool':K(5,-40,95,70,5),'body_yaw':K(0,-33,22,9,0)},loop=False,events=[['cast_line',.47]])
    variant('fish_reel','fish','professions',1.2,channels={'hand_r':K(-10,35,-10,35,-10),'fore_r':K(-33,-65,-33,-65,-33),'arm_r':K(-73,-69,-73,-69,-73),'tool':K(28,31,28,31,28),'head':K(8,11,8,11,8)},events=[['reel',.25],['reel',.75]])
    sequential('sew','professions',1.0,[stance(pelvis_y=14,spine=14,head=19,arm_l=-59,arm_r=-61,fore_l=-78,fore_r=-56),stance(pelvis_y=14,spine=15,head=20,arm_l=-59,arm_r=-54,fore_l=-78,fore_r=-94,hand_r=25),stance(pelvis_y=14,spine=14,head=19,arm_l=-59,arm_r=-61,fore_l=-78,fore_r=-56)],True,gear='needle',events=[['stitch',.35]])
    sequential('tailor_measure','professions',1.7,[stance(arm_l=-73,arm_r=-73,fore_l=-41,fore_r=-41),stance(arm_l=-82,arm_l_roll=-55,arm_r=-82,arm_r_roll=55,fore_l=-16,fore_r=-16,head=11),stance(arm_l=-73,arm_r=-73,fore_l=-41,fore_r=-41)],True,gear='measure_tape')
    sequential('build_bricklay','professions',1.66,[pickup_low,holding,stance(arm_l=-91,arm_r=-91,fore_l=-21,fore_r=-21,head=8),pickup_low],True,gear='brick',events=[['place_brick',.65]])
    variant('build_wall_hammer','hammer','professions',1.05,channels={'arm_l':K(-104),'fore_l':K(-14),'arm_r':K(-105,-132,-94,-109,-105),'fore_r':K(-44,-68,-12,-37,-44),'head':K(-4,-2,4,-4,-4),'tool':K(15,-22,90,44,15)})
    variant('repair_low','hammer','professions',1.18,offsets={'pelvis_y':17,'spine':28,'head':14},channels={'arm_r':K(-51,-90,-40,-58,-51),'fore_r':K(-36,-28,-12,-35,-36),'tool':K(36,-30,130,70,36)})
    sequential('brew_potion','professions',1.8,[stance(arm_l=-68,fore_l=-57,arm_r=-62,fore_r=-62,head=15),stance(arm_l=-68,fore_l=-57,arm_r=-71,fore_r=-35,arm_r_roll=27,hand_r=36,head=19),stance(arm_l=-68,fore_l=-57,arm_r=-62,fore_r=-62,head=15)],True,gear='potion_vial',events=[['pour',.5]])
    variant('stir_cauldron','cook','professions',2.3,channels={'body_yaw':K(0,-11,6,12,0),'arm_r_roll':K(9,29,12,2,9),'fore_r':K(-51,-12,-37,-67,-51),'spine':K(11,19,23,12,11)},gear='wooden_stirrer')
    sequential('play_lute','professions',.95,[stance(arm_l=-63,fore_l=-63,arm_l_roll=-38,arm_r=-59,fore_r=-57,hand_r=-14,head=7),stance(arm_l=-63,fore_l=-63,arm_l_roll=-38,arm_r=-67,fore_r=-45,hand_r=31,head=4),stance(arm_l=-63,fore_l=-63,arm_l_roll=-38,arm_r=-59,fore_r=-57,hand_r=-14,head=7)],True,gear='lute')
    sequential('play_flute','professions',1.8,[stance(arm_l=-83,arm_r=-83,fore_l=-80,fore_r=-80,arm_l_roll=-35,arm_r_roll=32,jaw=.2,fingers_l_curl=.3,fingers_r_curl=.8),stance(arm_l=-83,arm_r=-83,fore_l=-80,fore_r=-80,arm_l_roll=-35,arm_r_roll=32,jaw=.2,fingers_l_curl=.9,fingers_r_curl=.2,head=-3),stance(arm_l=-83,arm_r=-83,fore_l=-80,fore_r=-80,arm_l_roll=-35,arm_r_roll=32,jaw=.2,fingers_l_curl=.3,fingers_r_curl=.8)],True,gear='flute')
    sequential('heal_bandage','professions',2.2,[reach(squat,spine=16,arm_l=-65,arm_r=-58,fore_l=-50,fore_r=-30),reach(squat,spine=22,arm_l=-69,arm_r=-73,fore_l=-67,fore_r=-66,hand_r=34),reach(squat,spine=16,arm_l=-65,arm_r=-58,fore_l=-50,fore_r=-30)],True,gear='bandage',events=[['wrap',.52]])
    sequential('heal_spell','professions',1.92,[neutral,stance(arm_l=-86,arm_r=-108,arm_l_roll=-32,arm_r_roll=45,fore_l=-43,fore_r=-31,head=-7),stance(arm_l=-98,arm_r=-105,arm_l_roll=-16,arm_r_roll=25,fore_l=-12,fore_r=-4,head=4,jaw=.45),neutral],events=[['heal',.62]])
    variant('guard_watch','ready','professions',3.3,channels={'head_yaw':K(0,-22,-22,14,0),'head':K(0,-2,-3,4,0),'body_roll':K(2,3,2,0,2),'gaze':K(0,-3,-3,4,0)})
    variant('guard_alert','ready','professions',1.45,channels={'head_yaw':K(0,27,-24,0),'head':K(-2,4,-5,-2),'arm_r':K(-45,-62,-57,-45),'fore_r':K(-50,-54,-65,-50),'pelvis_y':K(5,8,7,5)})
    sequential('guard_salute','professions',1.65,[neutral,stance(arm_r=-84,fore_r=-82,arm_r_roll=24,hand_r=15,head=-6),stance(arm_r=-87,fore_r=-78,arm_r_roll=24,hand_r=9,head=3),neutral])
    sequential('merchant_count_coins','professions',1.7,[stance(head=23,arm_l=-58,fore_l=-75,arm_r=-62,fore_r=-63,fingers_r_curl=.1),stance(head=26,arm_l=-58,fore_l=-75,arm_r=-60,fore_r=-81,fingers_r_curl=.9),stance(head=23,arm_l=-58,fore_l=-75,arm_r=-62,fore_r=-63,fingers_r_curl=.1)],True,gear='coins')
    sequential('innkeeper_polish','professions',1.3,[stance(arm_l=-57,fore_l=-63,arm_r=-64,fore_r=-55,hand_r=-35,head=11),stance(arm_l=-57,fore_l=-63,arm_r=-58,fore_r=-71,hand_r=40,head=12),stance(arm_l=-57,fore_l=-63,arm_r=-64,fore_r=-55,hand_r=-35,head=11)],True,gear='cup')
    sequential('shepherd_call','professions',1.15,[neutral,stance(arm_r=-85,fore_r=-88,hand_r=-24,jaw=.9,head=-11),stance(arm_r=-87,fore_r=-84,jaw=.35,head=-9),neutral])

    # Combat key poses for game animation only.
    ready=stance(pelvis_y=6,spine=7,arm_l=-45,arm_r=-43,fore_l=-72,fore_r=-75,foot_l_x=8,foot_r_x=-8)
    for n, dur, wind, contact, follow in [
        ('punch_jab',.46,reach(ready,arm_l=-55,fore_l=-82,body_yaw=-12),reach(ready,arm_l=-92,fore_l=-9,body_yaw=24,head=-3),reach(ready,arm_l=-80,fore_l=-41,body_yaw=13)),
        ('punch_cross',.54,reach(ready,arm_r=-48,fore_r=-91,body_yaw=28),reach(ready,arm_r=-94,fore_r=-7,body_yaw=-31,pelvis_x=10),reach(ready,arm_r=-75,fore_r=-35,body_yaw=-15)),
        ('unarmed_hook',.62,reach(ready,arm_r=-74,fore_r=-91,arm_r_roll=55,body_yaw=-35),reach(ready,arm_r=-87,fore_r=-46,arm_r_roll=-8,body_yaw=39),reach(ready,arm_r=-62,fore_r=-58,body_yaw=19)),
        ('kick_front',.72,reach(ready,pelvis_y=11,foot_r_x=9,foot_r_y=-21,body_roll=-6),reach(ready,foot_r_x=50,foot_r_y=-35,foot_r_a=10,spine=-21,pelvis_x=-10),reach(ready,foot_r_x=20,foot_r_y=-21,spine=-9)),
        ('sword_overhead',.81,reach(ready,arm_r=-156,fore_r=-46,arm_l=-106,fore_l=-23,tool=-18,spine=-15),reach(ready,arm_r=-92,fore_r=-14,arm_l=-71,fore_l=-22,tool=138,spine=28),reach(ready,arm_r=-54,fore_r=-21,tool=175,spine=14)),
        ('sword_horizontal',.69,reach(ready,body_yaw=-42,arm_r=-88,arm_r_roll=68,fore_r=-37,tool=-20),reach(ready,body_yaw=55,arm_r=-91,arm_r_roll=-26,fore_r=-12,tool=113),reach(ready,body_yaw=25,arm_r=-63,fore_r=-31,tool=134)),
        ('sword_thrust',.62,reach(ready,arm_r=-52,fore_r=-92,tool=28,pelvis_x=-6),reach(ready,arm_r=-89,fore_r=-6,tool=89,pelvis_x=21,foot_l_x=27,spine=16),reach(ready,arm_r=-77,fore_r=-31,tool=82,pelvis_x=13)),
        ('axe_swing',1.04,reach(ready,arm_r=-132,arm_l=-102,fore_l=-52,fore_r=-57,tool=-28,body_yaw=-40),reach(ready,arm_r=-74,arm_l=-65,fore_l=-12,fore_r=-16,tool=122,body_yaw=43,spine=22),reach(ready,arm_r=-49,arm_l=-48,tool=151,spine=17)),
        ('hammer_slam',1.18,reach(ready,arm_r=-164,arm_l=-130,fore_r=-35,fore_l=-32,tool=-31,spine=-19),reach(ready,pelvis_y=20,spine=41,arm_r=-53,arm_l=-57,fore_l=-8,fore_r=-10,tool=161),reach(ready,pelvis_y=15,spine=26,arm_r=-39,arm_l=-41,tool=150)),
        ('spear_thrust',.78,reach(ready,arm_r=-52,arm_l=-68,fore_r=-86,fore_l=-63,tool=81,pelvis_x=-12),reach(ready,arm_r=-96,arm_l=-81,fore_r=-9,fore_l=-16,tool=92,pelvis_x=26,foot_l_x=32),reach(ready,arm_r=-66,arm_l=-66,fore_r=-39,fore_l=-28,tool=88)),
        ('staff_sweep',.92,reach(ready,arm_r=-85,arm_l=-85,arm_r_roll=48,arm_l_roll=-14,tool=-21,body_yaw=-51),reach(ready,body_yaw=46,arm_r=-89,arm_l=-81,fore_l=-24,fore_r=-20,tool=132),reach(ready,body_yaw=23,arm_r=-60,arm_l=-63,tool=134)),
    ]: sequential(n,'combat',dur,[ready,wind,contact,follow,ready],events=[['hit',.5]])
    variant('bow_quick','shoot','combat',1.08,scales={'arm_r':.92,'fore_r':.83},channels={'draw':K(0,.28,1,.1,0),'nock':K(0,1,1,0,0),'head_yaw':K(0,16,22,10,0)},hit=.5,loop=False)
    variant('bow_aimed','shoot','combat',2.35,channels={'draw':K(0,.7,1,1,1,0,0),'nock':K(0,1,1,1,1,0,0),'head_yaw':K(0,17,20,21,19,6,0)},hit=.71,loop=False)
    sequential('magic_cast_aoe','combat',2.02,[ready,stance(arm_r=-147,arm_l=-130,fore_r=-45,fore_l=-39,arm_l_roll=-41,arm_r_roll=44,head=-17,jaw=.65),stance(arm_l=-90,arm_r=-91,arm_l_roll=-72,arm_r_roll=73,fore_l=-15,fore_r=-11,pelvis_y=10,spine=18,tool=128,jaw=.75),ready],events=[['spell',.6]])
    sequential('magic_cast_projectile','combat',1.18,[ready,reach(ready,arm_r=-108,fore_r=-81,tool=-29,head=-5),reach(ready,arm_r=-95,fore_r=-5,tool=92,spine=13,pelvis_x=14),ready],events=[['spell',.64]])
    sequential('shield_bash','combat',.65,[ready,reach(ready,arm_l=-51,fore_l=-86,body_yaw=-24),reach(ready,arm_l=-92,fore_l=-12,body_yaw=22,pelvis_x=18,foot_l_x=21),ready],events=[['hit',.55]])
    variant('block_high','block','combat',1.6,channels={'arm_l':K(-131,-144,-131),'fore_l':K(-46,-50,-46),'head':K(-6,-8,-6),'pelvis_y':K(4,7,4)})
    variant('block_low','block','combat',1.6,channels={'arm_l':K(-33,-42,-33),'fore_l':K(-37,-45,-37),'head':K(11,16,11),'pelvis_y':K(15,19,15),'spine':K(17,21,17)})
    for direction,s in [('left',-1),('right',1),('back',0)]:
        sequential('dodge_'+direction,'combat',.68,[ready,reach(squat,body_roll=s*18,foot_l_z=s*9,foot_r_z=s*12,spine=-3 if s==0 else 17),reach(ready,body_roll=-s*9,foot_l_z=s*13,foot_r_z=s*12)],trajectory=[-.55 if s==0 else 0,s*.55])
    sequential('parry','combat',.55,[ready,reach(ready,arm_r=-82,fore_r=-41,tool=-14,body_yaw=-14),reach(ready,arm_r=-94,fore_r=-30,tool=105,body_yaw=24),ready],events=[['parry',.62]])
    variant('hurt_heavy','hurt','combat',.95,scales={'pelvis_x':1.45,'spine':1.5},channels={'head':K(2,-26,13,7,2),'body_roll':K(0,-18,12,6,0),'arm_l_roll':K(0,-29,-35,-10,0),'arm_r_roll':K(0,20,25,10,0)})
    sequential('stagger','combat',1.2,[ready,reach(ready,spine=-21,head=-23,foot_r_x=-21,foot_r_y=-8,arm_l_roll=-39,arm_r_roll=25),reach(ready,spine=25,head=15,foot_l_x=-23,foot_l_y=-9,arm_l_roll=-20,arm_r_roll=40),ready],trajectory=[-.35,0])
    sequential('knockdown','combat',1.03,[ready,reach(ready,root=-25,spine=-18,head=-14,arm_l_roll=-39,arm_r_roll=39),stance(root=-88,arm_l=-20,arm_r=-35,arm_l_roll=-36,arm_r_roll=32,blink=1,jaw=.15,foot_l_x=8,foot_r_x=-8)],events=[['ground_contact',.73]])
    sequential('get_up','combat',1.68,[stance(root=-88,arm_l=-20,arm_r=-35,arm_l_roll=-36,arm_r_roll=32,blink=.7,foot_l_x=8,foot_r_x=-8),stance(root=-30,pelvis_y=25,arm_l=-70,arm_r=-70,fore_l=-45,fore_r=-45),reach(squat,spine=32,arm_l=-35,arm_r=-35),ready])
    sequential('victory_pose','combat',1.9,[ready,stance(arm_r=-155,fore_r=-15,arm_l=-79,fore_l=-45,arm_l_roll=-38,arm_r_roll=28,head=-12,tool=0,jaw=.8),stance(arm_r=-148,fore_r=-22,arm_l=-85,fore_l=-42,head=-5,tool=4,jaw=.45)])
    sequential('victory_salute','combat',1.5,[ready,stance(arm_r=-82,fore_r=-81,tool=20,head=-8,arm_l=-36,fore_l=-48),neutral])

    # Facial layers are local controls. These have real jaw, gaze, blink, brow,
    # cheek and mouth control deltas in addition to optional neck motion.
    expressions={
        'neutral': dict(blink=(0,0,1,0,0),jaw=(0,.04,0,.03,0),gaze=(0,1,0,-1,0)),
        'happy': dict(smile=(.55,.85,.85,.6,.55),cheek=(.3,.64,.6,.4,.3),jaw=(.04,.2,.15,.12,.04),blink=(.02,.25,.15,.32,.02),head=(1,-4,3,1,1)),
        'excited': dict(smile=(.7,1,.85,1,.7),jaw=(.25,.85,.45,.75,.25),brow=(.45,.84,.62,.93,.45),blink=(0,.1,0,.3,0),head=(0,-9,5,-6,0)),
        'sad': dict(frown=(.56,.86,.73,.65,.56),brow_inner=(.55,.8,.65,.7,.55),jaw=(.1,.18,.24,.13,.1),head=(9,15,12,16,9),blink=(0,.5,.12,.45,0)),
        'angry': dict(brow=(-.6,-.9,-.82,-.95,-.6),frown=(.5,.66,.85,.66,.5),jaw=(.08,.45,.22,.58,.08),blink=(.15,.32,.16,.31,.15),head=(4,9,5,9,4)),
        'afraid': dict(brow=(.6,.98,.8,.95,.6),jaw=(.23,.65,.48,.8,.23),head=(-4,-14,0,-8,-4),gaze=(0,-3,3,-2,0),frown=(.15,.4,.3,.5,.15)),
        'surprised': dict(brow=(0,1,.9,.8,0),jaw=(0,.95,.7,.45,0),head=(0,-12,-9,-4,0),eye_wide=(0,1,.8,.7,0)),
        'confused': dict(brow_l=(.1,.85,.62,.75,.1),brow_r=(-.1,-.55,-.32,-.4,-.1),head_yaw=(0,-13,10,-6,0),body_roll=(0,3,0,2,0),jaw=(.05,.2,.05,.3,.05)),
        'thinking': dict(brow_l=(.1,.55,.2,.42,.1),brow_r=(0,-.2,-.4,-.25,0),gaze=(0,4,3,-2,0),head=(2,-6,-9,-5,2),jaw=(.02,.08,.12,.05,.02)),
        'embarrassed': dict(smile=(.1,.4,.52,.3,.1),cheek=(.2,.7,.85,.4,.2),blink=(0,.7,.29,.57,0),head=(2,9,14,7,2),gaze=(0,-3,-4,2,0)),
        'tired': dict(blink=(.35,.8,.7,.85,.35),jaw=(.08,.65,.3,.1,.08),brow=(-.2,-.35,-.1,-.2,-.2),head=(3,8,14,8,3)),
        'laughing': dict(smile=(.6,1,.9,1,.6),cheek=(.5,.9,.8,.95,.5),jaw=(.2,.9,.3,.85,.2),blink=(.1,.8,.3,.75,.1),head=(-3,-12,6,-9,-3)),
        'crying': dict(frown=(.6,.92,.7,.98,.6),brow_inner=(.7,.9,.6,.95,.7),jaw=(.18,.7,.41,.78,.18),blink=(.1,.8,.2,.9,.1),head=(8,15,7,15,8)),
        'winking': dict(blink_l=(0,1,1,0,0),blink_r=(0,.05,.08,0,0),smile=(.1,.7,.75,.25,.1),cheek=(0,.5,.6,.3,0),head_yaw=(0,4,6,2,0)),
        'sleeping': dict(blink=(1,1,1,1,1),jaw=(.06,.18,.08,.17,.06),head=(2,4,3,4,2),cheek=(.04,.12,.04,.12,.04)),
        'blink': dict(blink=(0,.25,1,.23,0)),
        'look_left': dict(gaze=(0,-4,-4,-3,0),head_yaw=(0,-11,-14,-10,0),blink=(0,0,.3,0,0)),
        'look_right': dict(gaze=(0,4,4,3,0),head_yaw=(0,11,14,10,0),blink=(0,0,.3,0,0)),
        'look_up': dict(head=(0,-13,-17,-12,0),gaze_vertical=(0,.6,.8,.6,0),brow=(0,.35,.5,.35,0)),
        'look_down': dict(head=(0,13,17,12,0),gaze_vertical=(0,-.6,-.8,-.6,0),brow=(0,-.15,-.4,-.15,0)),
        'smirk': dict(smile_r=(.1,.7,.55,.4,.1),smile_l=(0,.2,.22,.06,0),brow_l=(0,.7,.65,.3,0),head_yaw=(0,8,6,3,0)),
        'sigh': dict(jaw=(.04,.28,.6,.16,.04),head=(0,-8,7,2,0),blink=(0,.45,.8,.25,0),brow=(0,.2,-.3,-.1,0)),
        'determined': dict(brow=(-.2,-.75,-.65,-.7,-.2),jaw=(.08,.22,.08,.16,.08),eye_wide=(.1,.3,.2,.25,.1),head=(3,5,3,4,3)),
        'disgusted': dict(frown=(.2,.8,.55,.6,.2),brow_l=(-.1,.6,.2,.4,-.1),brow_r=(-.1,-.45,-.2,-.3,-.1),jaw=(.1,.4,.15,.35,.1),head=(-2,-11,-5,-8,-2)),
    }
    for face,channels in expressions.items():
        add('face_'+face,'emotions',.24 if face=='blink' else 1.25 if face in ['surprised','winking'] else 2.6,{k:K(*v) for k,v in channels.items()},face not in ('blink','surprised','winking'),layer='face',mask=MASKS['face']+MASKS['look'])
    sequential('emotion_shy','emotions',2.8,[neutral,stance(head=18,head_yaw=-13,arm_l=-15,arm_r=-31,fore_r=-74,arm_r_roll=17,smile=.4,blink=.3),stance(head=13,head_yaw=13,arm_l=-26,arm_r=-15,fore_l=-55,smile=.2),neutral])
    sequential('emotion_frustrated','emotions',1.8,[neutral,stance(arm_l=-119,arm_r=-107,fore_l=-55,fore_r=-66,body_roll=-8,head=-8,brow=-.8,jaw=.4),stance(arm_l=-70,arm_r=-75,fore_l=-42,fore_r=-41,spine=18,brow=-.6,frown=.75),neutral])
    sequential('emotion_afraid','emotions',1.8,[neutral,reach(squat,head=-15,arm_l=-69,arm_r=-69,fore_l=-75,fore_r=-75,eye_wide=.9,brow=.7,jaw=.75),reach(squat,pelvis_y=11,head_yaw=-17,blink=.8,fore_l=-90,fore_r=-90),neutral])
    sequential('emotion_think','emotions',3.3,[neutral,stance(arm_r=-66,fore_r=-98,head=-4,gaze=3,brow_l=.6,head_yaw=8),stance(arm_r=-68,fore_r=-91,head=-8,gaze=-3,brow_r=-.3,head_yaw=-5),neutral])
    sequential('emotion_laugh','emotions',1.9,[neutral,stance(spine=-12,head=-14,arm_l=-44,arm_r=-44,fore_l=-55,fore_r=-55,smile=.9,jaw=.9,blink=.7),stance(spine=13,head=8,arm_l=-55,arm_r=-55,fore_l=-65,fore_r=-65,smile=1,jaw=.4,blink=.6),neutral])
    sequential('emotion_cry','emotions',2.5,[neutral,stance(spine=14,head=15,arm_l=-74,arm_r=-74,fore_l=-91,fore_r=-91,blink=.85,frown=.9,jaw=.6,brow_inner=.8),stance(spine=17,head=18,arm_l=-64,arm_r=-70,fore_l=-84,fore_r=-90,blink=1,frown=.98,jaw=.4,brow_inner=.8),neutral])

def clips():
    if not D:build()
    return copy.deepcopy(D)
def metadata():
    if not D:build()
    return copy.deepcopy(M)
def manifest():
    data=clips()
    return {'schema':2,'coordinate_system':'Blender Z-up, character faces -Y; source 2D pixels .007m; normalized t. Trajectories [forward_m, left_to_right_m].',
      'source':'rig-preview/addons/sprite_rigs/data/clips.json:humans','clip_count':len(data),'masks':MASKS,
      'clips':{n:{**{k:v for k,v in a.items() if k!='ch'},**M[n],'channels':sorted(a['ch'])} for n,a in data.items()}}
def write(folder=None):
    folder=Path(folder or Path(__file__).parent);folder.mkdir(parents=True,exist_ok=True)
    (folder/'motion_catalog.json').write_text(json.dumps({'schema':2,'clips':clips()},indent=1,sort_keys=True)+'\n')
    (folder/'motion_manifest.json').write_text(json.dumps(manifest(),indent=1,sort_keys=True)+'\n')
if __name__=='__main__':
    write()
    print(f'Wrote {len(clips())} motion clips')
