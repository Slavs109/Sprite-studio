"""Build standalone editable citizen control-rig FK/IK asset and JSON schema.

Usage: blender -b --factory-startup --python build_control_rig.py -- OUTPUT_DIRECTORY
"""
import bpy,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import advanced_rig as a

def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rig=a.build_rig("CitizenAdvancedControlRig",bpy.context.scene.collection,controls=True)
    hierarchy,coords=a.rig_layout()
    layout={n:{"parent":p,"head":list(h),"tail":list(t)} for n,p in hierarchy for h,t in (coords[n],)}
    data={"version":"2.0","units":"metres","up":"+Z","front":"-Y",
          "runtime_joints":len(a.runtime_bone_names(rig)),"weight_bearing_joints":len(a.deform_bone_names(rig)),
          "runtime_sockets":sorted(a.ATTACHMENT_JOINTS),
          "hierarchy":layout,"controls":{limb:{"target":"CTRL_"+limb+"_target","pole":"CTRL_"+limb+"_pole","switch":"root.ik_"+limb} for limb in a.LIMBS},
          "lod_remap":{str(i):a.lod_joint_mapping(rig,i) for i in (1,2,3)},
          "provenance":"Canonical joint names from the existing Sprite Studio citizen rig; newly authored supplementary bones and controls."}
    out.mkdir(parents=True,exist_ok=True)
    (out/"citizen_advanced_rig.json").write_text(json.dumps(data,indent=2)+"\n")
    # Save in pose mode so animator can immediately manipulate root and targets.
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.select_all(action="DESELECT")
    rig.data.bones.active=rig.data.bones["root"]
    rig.data.bones["root"].select=True
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"citizen_advanced_control_rig.blend"),compress=True)
    print("CONTROL RIG SAVED",out)
if __name__=="__main__":
    out=Path(sys.argv[sys.argv.index("--")+1]) if "--" in sys.argv else Path(__file__).resolve().parent
    build(out)
