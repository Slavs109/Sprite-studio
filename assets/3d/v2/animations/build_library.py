"""Produce an editable shared Blender animation asset library.
blender -b -t 2 --python-exit-code 1 --python build_library.py -- --fps 24
Actions are not duplicated per character. Select an action from Blender's asset
browser; meshes with matching bind proportions reuse the action. For different
skeleton offsets bake from the checked-in curves using bake.apply().
"""
from pathlib import Path
import sys,argparse,json,time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE));sys.path.insert(0,str(HERE.parent/'rigs'/'humanoid'))
import bpy,advanced_rig,bake
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--fps',type=int,default=24)
    p.add_argument('--output',type=Path,default=HERE/'citizen_motion_library.blend')
    p.add_argument('--root-alternatives',action='store_true')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    start=time.monotonic()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    rig=advanced_rig.build_rig('CitizenMotionLibrary',bpy.context.scene.collection,controls=False)
    rig['role']='peasant';rig.animation_data_create()
    bpy.context.scene.render.fps=a.fps
    count=0;tested=0;motions=[]
    for n in bake.C:
        action=bake.bake_action(rig,n,a.fps,False)
        motions.append(action);count+=1
        if count%25==0:print('BAKED',count,flush=True)
    core_count=count
    if a.root_alternatives:
        for n,c in bake.C.items():
            if c.get('trajectory') or c.get('move') and c.get('stride'):
                motions.append(bake.bake_action(rig,n,a.fps,True));count+=1
    signatures=set()
    for action in motions:
        rig.animation_data.action=action
        p=[]
        for phase in (0,.23,.49,.73,1):
            f=1+phase*action['source_duration_seconds']*a.fps
            base=int(f);bpy.context.scene.frame_set(base,subframe=f-base)
            p.append(tuple(round(x,4) for b in rig.pose.bones for x in tuple(b.location)+tuple(b.rotation_quaternion)+tuple(b.scale)))
        assert len(set(p))>1,action.name
        if action['root_motion']:pass
        else:
            sig=tuple(p);assert sig not in signatures,('duplicate evaluated motion',action.name);signatures.add(sig)
        if action['source_loop'] and not action['root_motion']:
            # Curves can end in equivalent quaternion hemispheres; compare transforms.
            def snapshot(f):
                base=int(f);bpy.context.scene.frame_set(base,subframe=f-base)
                return [(tuple(b.location),b.rotation_quaternion.copy(),tuple(b.scale)) for b in rig.pose.bones]
            first=snapshot(1);last=snapshot(action.frame_range[1])
            for (loc,q,s),(loc2,q2,s2) in zip(first,last):
                assert max(abs(x-y) for x,y in zip(loc,loc2))<1e-3,('loop location',action.name)
                assert abs(q.dot(q2))>.999,('loop rotation',action.name)
                assert max(abs(x-y) for x,y in zip(s,s2))<1e-3,('loop scale',action.name)
        tested+=1
    rig.animation_data.action=None
    bake.pose(rig,'idle',0)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(a.output),compress=True)
    report={'blender':bpy.app.version_string,'rig_joints':len(rig.data.bones),'sample_fps':a.fps,'unique_actions':core_count,'root_motion_alternatives':count-core_count,'actions_played_and_checked':tested,'unique_evaluated_signatures':len(signatures),'size_bytes':a.output.stat().st_size,'seconds':round(time.monotonic()-start,2)}
    (HERE/'full_library_validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print('FULL_MOTION_LIBRARY',json.dumps(report),flush=True)
if __name__=='__main__':main()
