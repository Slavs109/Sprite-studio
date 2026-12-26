"""Run: blender -b -t 1 --python-exit-code 1 --python test_blender.py -- [--save]"""
import json,sys,math,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE));sys.path.insert(0,str(HERE.parent/'rigs'/'humanoid'))
import bpy
import advanced_rig
import bake
from mathutils import Vector
def main():
    start=time.monotonic()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    root=bpy.context.scene.collection
    rig=advanced_rig.build_rig('MotionValidation',root,controls=False)
    rig['role']='farmer'
    samples=0;dynamic_count=0
    for n,a in bake.C.items():
        fingerprints=[]
        for t in [.0,.17,.34,.5,.71,.87,1.0]:
            bake.pose(rig,n,t)
            q=[]
            for b in rig.pose.bones:
                v=tuple(b.location)+tuple(b.rotation_quaternion)+tuple(b.scale)
                assert all(math.isfinite(x) for x in v),(n,t,b.name)
                assert abs(b.rotation_quaternion.magnitude-1)<1e-5,(n,t,b.name)
                assert min(b.scale)>0,(n,t,b.name)
                q.extend(round(x,5) for x in v)
            fingerprints.append(tuple(q));samples+=1
        assert len(set(fingerprints))>1,n
        dynamic_count+=1
    # Representative true baked actions inspected through Blender action evaluation.
    names=['idle','walk','strafe_left','run_start','jump_high','turn_right_180','carry_heavy','talk_explain','pet_animal','milk_cow','harvest','blacksmith_forge','play_lute','heal_bandage','sword_thrust','dodge_left','face_winking','face_crying']
    rig.animation_data_create()
    actions=bake.apply(rig,names,fps=24,nla=False)
    checks=0
    for n,a in zip(names,actions):
        rig.animation_data.action=a
        duration=bake.C[n]['dur'];p=[]
        for f in (1,1+.31*duration*24,1+.67*duration*24,1+duration*24):
            base=int(f)
            bpy.context.scene.frame_set(base,subframe=f-base)
            p.append(tuple(round(x,6) for b in rig.pose.bones for x in tuple(b.location)+tuple(b.rotation_quaternion)+tuple(b.scale)))
        assert len(set(p))>1,n
        assert abs(a.frame_range[1]-1-duration*24)<2e-3,(n,a.frame_range,duration)
        checks+=1
    rig.animation_data.action=None
    a=bake.bake_action(rig,'walk_brisk',24,True)
    # The action must accumulate root displacement while in-place equivalent does not.
    endpoint=[]
    rig.animation_data.action=a
    for f in (1,a.frame_range[1]):
        base=int(f);bpy.context.scene.frame_set(base,subframe=f-base)
        endpoint.append(rig.pose.bones['root'].location.copy())
    assert (endpoint[1]-endpoint[0]).length>.2,endpoint
    rig.animation_data.action=None
    r={'blender':bpy.app.version_string,'rig_joint_count':len(rig.data.bones),'definitions_pose_sampled':dynamic_count,'finite_pose_samples':samples,'baked_actions_played':checks,'root_motion_delta_m':(endpoint[1]-endpoint[0]).length,'seconds':round(time.monotonic()-start,3)}
    (HERE/'motion_validation.json').write_text(json.dumps(r,indent=2)+'\n')
    print('MOTION_VALIDATION',json.dumps(r))
    if '--save' in sys.argv:
        for a in actions:a.use_fake_user=True
        bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'citizen_sample_actions.blend'),compress=True)
if __name__=='__main__':main()
