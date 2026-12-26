"""Run Blender technical validation against actual final GLB and authoring BLEND.

    blender -b --factory-startup --python-exit-code 1 --python check_final_sculpt_rig.py --         peasant_sculpt.glb peasant_authoring.blend report.json

Checks real exported auxiliary skin weights/motion, shape key deformation,
and reopening/matched IK of the existing 103-joint editable model.
"""
from pathlib import Path
import bpy,json,math,sys,hashlib
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"rigs/humanoid"))
import advanced_rig as a

def actual_rig():
    return next(o for o in bpy.context.scene.objects if o.type=="ARMATURE" and set(a.CANONICAL_NAMES)<=set(o.pose.bones.keys()))

def bound_meshes(rig):
    return [o for o in bpy.context.scene.objects if o.type=="MESH" and any(m.type=="ARMATURE" and m.object==rig for m in o.modifiers)]

def rest(rig):
    # Preserve FK/IK switch drivers on the authoring armature.
    if rig.animation_data:
        rig.animation_data.action=None
        for t in rig.animation_data.nla_tracks:t.mute=True
    for p in rig.pose.bones:p.matrix_basis.identity()
    bpy.context.view_layer.update()

def coords(o):
    bpy.context.view_layer.update()
    return [v.co.copy() for v in o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices]

def ids(o,n,min_weight=.0001):
    g=o.vertex_groups.get(n)
    return [v.index for v in o.data.vertices if g and any(x.group==g.index and x.weight>min_weight for x in v.groups)]

def articulation(rig,meshes,joint,other):
    o=next((ob for ob in meshes if ids(ob,joint) and ids(ob,other)),None)
    assert o is not None,(joint,"missing skin weights")
    before=coords(o);p=rig.pose.bones[joint];orig=p.matrix_basis.copy();mode=p.rotation_mode
    p.rotation_mode="XYZ";p.rotation_euler.x=.3
    after=coords(o)
    p.rotation_mode=mode;p.matrix_basis=orig
    moved=max((after[i]-before[i]).length for i in ids(o,joint))
    stable=max((after[i]-before[i]).length for i in ids(o,other))
    assert moved>1e-5 and stable<1e-5,(joint,moved,stable)
    return {"module":o.name,"weighted_vertices":len(ids(o,joint)),"max_displacement_m":moved,"unchanged_opposite_max_m":stable}

def morph_check(meshes):
    result={}
    for o in meshes:
        if not o.data.shape_keys:continue
        keys=o.data.shape_keys.key_blocks
        if o.data.shape_keys.animation_data:o.data.shape_keys.animation_data_clear()
        for k in list(keys)[1:]:k.value=0.
        before=coords(o);result[o.name]={}
        for k in list(keys)[1:]:
            k.value=1.;after=coords(o);k.value=0.
            moved=sum((u-v).length>1e-6 for u,v in zip(before,after))
            length=max((u-v).length for u,v in zip(before,after))
            result[o.name][k.name]={"moving_vertices":moved,"max_displacement_m":length}
    face=next(v for v in result.values() if "Smile" in v)
    for key in ("Smile","Frown","Wink","Surprised"):
        assert face[key]["moving_vertices"]>0,(key,face)
    for morph in ("Body_Slim","Body_Stocky","Body_Heavy"):
        active=[m for m,v in result.items() if v.get(morph,{}).get("moving_vertices",0)>0]
        assert len(active)>=4,(morph,active)
    return result

def run(glb,blend,out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    rig=actual_rig();assert len(rig.data.bones)==95
    assert not any(b.name.startswith("CTRL_") for b in rig.data.bones)
    meshes=bound_meshes(rig)
    rest(rig)
    controls=[("upper_arm_twist_l","upper_arm_twist_r"),("forearm_twist_l","forearm_twist_r"),
              ("thigh_twist_l","thigh_twist_r"),("shin_twist_l","shin_twist_r"),
              ("hair_front_tip","hair_back_tip"),("lip_corner_l","lip_corner_r"),
              ("index_base_l","index_base_r")]
    articulations={n:articulation(rig,meshes,n,o) for n,o in controls}
    morphs=morph_check(meshes)
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    rig=actual_rig();assert len(rig.data.bones)==103 and len(a.runtime_bone_names(rig))==95
    assert all("ik_"+limb in rig.pose.bones["root"] for limb in a.LIMBS)
    saved_actions=len(bpy.data.actions);meshes=bound_meshes(rig)
    assert all(a.validate_weights(o,rig)["valid"] for o in meshes)
    rest(rig);ik={}
    for limb,(n,b,c) in a.LIMBS.items():
        a.set_ik(rig,limb,1.)
        target=rig.pose.bones["CTRL_"+limb+"_target"]
        world=rig.matrix_world@(target.head+(rig.pose.bones[n].head-target.head).normalized()*.03+Vector((0,-.025,0)))
        err=a.place_ik_target(rig,limb,world)
        matched=rig.pose.bones[c].head.copy();a.set_ik(rig,limb,0.)
        switch_err=(matched-rig.pose.bones[c].head).length
        assert err<.001 and switch_err<.001,(limb,err,switch_err)
        ik[limb]={"target_error_m":err,"ik_to_fk_match_error_m":switch_err}
    result={"source_glb":glb.name,"source_authoring_blend":blend.name,
            "glb_sha256":hashlib.sha256(glb.read_bytes()).hexdigest(),"blend_sha256":hashlib.sha256(blend.read_bytes()).hexdigest(),"runtime_joints":95,
            "authoring_joints":103,"authoring_saved_actions":saved_actions,
            "auxiliary_articulation":articulations,"morph_deformation":morphs,
            "authoring_ik":ik,
            "notes":["Body morphs only affect torso-height region. Boots intentionally stay fixed; no-op boot keys are not counted as active morph deformation.",
                     "Independent technical checks only; no guarantee of global clipping-free art or final device performance."]}
    out.write_text(json.dumps(result,indent=2)+"\n")
    print("FINAL SCULPT RIG VERIFIED",json.dumps(result))

if __name__=="__main__":
    run(*(Path(x).resolve() for x in sys.argv[sys.argv.index("--")+1:]))
