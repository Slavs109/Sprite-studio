"""Run: blender --background --factory-startup --python tests/test_advanced_rig_blender.py -- /tmp/rig-v2-validation

This test is isolated: it builds an explicit skinning fixture, checks native
constraint solving, weight correction, reduced skeletons, animation baking
and real GLB bytes. It does not purport to validate character art quality.
"""
import bpy
from mathutils import Vector
import json,math,struct,sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"rigs/humanoid"))
import advanced_rig as riglib

def close(a,b,tol=2e-4):
    return (a-b).length<tol

def make_skin(name,collection,rig):
    s=rig.pose.bones["forearm_l"].bone.head_local
    d=(rig.pose.bones["forearm_l"].bone.tail_local-s).normalized()
    v=[s+d*x+Vector((0,y,z)) for x,y,z in [
        (-.055,-.02,0),(-.055,.02,0),(.0,-.02,0),(.0,.02,0),(.055,-.02,0),(.055,.02,0)]]
    me=bpy.data.meshes.new(name);me.from_pydata(v,[],[(0,1,3,2),(2,3,5,4)]);me.update()
    ob=bpy.data.objects.new(name,me);collection.objects.link(ob)
    weights=[{"upper_arm_l":1}]*2+[{"upper_arm_l":.5,"forearm_l":.5}]*2+[{"forearm_l":1}]*2
    result=riglib.bind_mesh(ob,rig,weights=weights,overrides={2:{"upper_arm_l":.55,"forearm_l":.45}})
    assert result["valid"],result
    return ob

def glb_json(path):
    data=path.read_bytes()
    assert data[:4]==b"glTF"
    size,typ=struct.unpack_from("<I4s",data,12)
    assert typ==b"JSON"
    return json.loads(data[20:20+size])

def run(out):
    bpy.ops.wm.read_factory_settings(use_empty=True);collection=bpy.context.scene.collection
    rig=riglib.build_rig("AuthoringCitizen",collection,controls=True)
    runtime=riglib.runtime_bone_names(rig)
    assert len(runtime)==95 and len(rig.data.bones)==103
    assert len(riglib.deform_bone_names(rig))==82
    assert set(riglib.CANONICAL_NAMES)<=set(runtime)
    for n,parent in riglib.CANONICAL_HIERARCHY:
        b=rig.data.bones[n]
        assert (b.parent.name if b.parent else None)==parent
    for n in riglib.SOCKETS:
        assert rig.data.bones[n].use_deform and n in runtime
    for n in rig.data.bones:
        if n.name.startswith("CTRL_"):assert not n.use_deform
    skin=make_skin("JointWeightFixture",collection,rig)
    weight_report=riglib.validate_weights(skin,rig)
    # Test actual armature vertex deformation under a direct FK bend.
    before=[v.co.copy() for v in skin.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices]
    p=rig.pose.bones["forearm_l"];p.rotation_mode="XYZ";p.rotation_euler.x=.52
    bpy.context.view_layer.update()
    after=[v.co.copy() for v in skin.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices]
    displacement=max((a-b).length for a,b in zip(before,after))
    assert displacement>.012, displacement
    p.rotation_euler.x=0.;bpy.context.view_layer.update()
    # Four native inverse kinematics chains and matched FK switching.
    ik_errors={};fk_errors={}
    for limb,(a,b,c) in riglib.LIMBS.items():
        riglib.set_ik(rig,limb,1.)
        ctrl=rig.pose.bones["CTRL_"+limb+"_target"]
        world=rig.matrix_world@(ctrl.head+(rig.pose.bones[a].head-ctrl.head).normalized()*.05+Vector((0,-.04,0)))
        err=riglib.place_ik_target(rig,limb,world)
        assert err<.001,(limb,err)
        ik_errors[limb]=err
        matched=rig.pose.bones[c].head.copy();riglib.set_ik(rig,limb,0.)
        fk_err=(rig.pose.bones[c].head-matched).length;assert fk_err<.0001,(limb,fk_err)
        fk_errors[limb]=fk_err
    # Corrective shape driver: bend changes shape weight as actually evaluated.
    key=riglib.add_corrective_shape(skin,"Elbow_volume",{2:(0,-.01,.012),3:(0,.01,.012)},rig,"forearm_l",start=.2,end=1.)
    p.rotation_euler.x=.72;bpy.context.view_layer.update()
    corrective=float(key.value);assert .5<corrective<.9,corrective
    # Matching FB/IK bake: test evaluated source/target positions from keyed IK motion.
    dest=riglib.build_rig("RuntimeCitizen",collection,controls=False)
    runtime_skin=make_skin("RuntimeJointFixture",collection,dest)
    source_ctrl=rig.pose.bones["CTRL_arm_l_target"];riglib.set_ik(rig,"arm_l",1.)
    base=source_ctrl.matrix.copy()
    for frame,offset in ((1,0.),(8,.04),(15,.075)):
        bpy.context.scene.frame_set(frame);m=base.copy();m.translation+=Vector((0,-offset,.03*offset));source_ctrl.matrix=m
        for path in ("location","rotation_quaternion","scale"):source_ctrl.keyframe_insert(data_path=path,frame=frame,group=source_ctrl.name)
    anim=riglib.bake_runtime_action(rig,dest,"IK_pose_bake",range(1,16))
    assert anim.frame_range[0]==1. and anim.frame_range[1]==15.
    bake_error=0.
    for frame in (1,8,15):
        bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
        for n in runtime:
            error=(rig.pose.bones[n].head-dest.pose.bones[n].head).length
            bake_error=max(bake_error,error)
    assert bake_error<.002,bake_error
    # LOD1/2 copies preserve bind points and normalize combined skin.
    lod={}
    for level in (1,2):
        low=riglib.build_lod_rig(dest,"LOD"+str(level),collection,level)
        assert len(low.data.bones)<len(dest.data.bones)
        dupe=runtime_skin.copy();dupe.data=runtime_skin.data.copy();collection.objects.link(dupe)
        report=riglib.remap_skin_for_lod(dupe,dest,low,level)
        assert report["valid"],report
        for n in low.data.bones:
            assert close(n.head_local,dest.data.bones[n.name].head_local,1e-6)
        lod[str(level)]=len(low.data.bones)
    # Add controls to an existing skinned, animated runtime model without changing
    # bind matrices, animation object, material/vertex groups or evaluated vertices.
    bound=riglib.build_rig("BoundCitizen",collection,controls=False)
    bound_skin=make_skin("BoundSkin",collection,bound)
    bound.animation_data_create()
    kept=bpy.data.actions.new("ExistingFK");bound.animation_data.action=kept
    bound.pose.bones["forearm_l"].rotation_mode="XYZ";bound.pose.bones["forearm_l"].rotation_euler.x=.42
    bound.pose.bones["forearm_l"].keyframe_insert(data_path="rotation_euler",frame=1)
    bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
    vertices_before=[v.co.copy() for v in bound_skin.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices]
    riglib.attach_controls(bound);riglib.attach_controls(bound)
    assert len(bound.data.bones)==103 and bound.animation_data.action==kept
    assert bound_skin.modifiers[0].object==bound and riglib.validate_weights(bound_skin,bound)["valid"]
    bpy.context.view_layer.update()
    vertices_after=[v.co.copy() for v in bound_skin.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices]
    attach_error=max((u-v).length for u,v in zip(vertices_before,vertices_after))
    assert attach_error<1e-6,attach_error
    authoring_count=len(rig.data.bones)
    # Actual GLB: controls excluded, sockets and all runtime skin joints survive.
    # Export from a clean runtime-only scene; authoring action data is not part of GLB.
    for ob in list(bpy.context.scene.objects):
        if ob not in (dest,runtime_skin):bpy.data.objects.remove(ob,do_unlink=True)
    for action in list(bpy.data.actions):
        if action!=anim:bpy.data.actions.remove(action)
    bpy.ops.object.select_all(action="DESELECT")
    dest.select_set(True);runtime_skin.select_set(True);bpy.context.view_layer.objects.active=dest
    runtime_skin.parent=dest
    out.mkdir(parents=True,exist_ok=True)
    glb=out/"advanced_rig_fixture.glb"
    bpy.ops.export_scene.gltf(filepath=str(glb),export_format="GLB",use_selection=True,
                              export_def_bones=True,export_force_sampling=True,export_animations=True,
                              export_animation_mode="ACTIVE_ACTIONS")
    data=glb_json(glb);joints=data["skins"][0]["joints"]
    names={data["nodes"][i]["name"] for i in joints}
    assert set(runtime)==names,(len(names),set(runtime)-names)
    assert not any(x.startswith("CTRL_") for x in names)
    assert len(data.get("animations",[]))==1
    channels=data["animations"][0]["channels"]
    targets=[(v["target"].get("node"),v["target"]["path"]) for v in channels]
    assert len(targets)==len(set(targets)),"Duplicate channels in GLB"
    result={"blender_version":bpy.app.version_string,"runtime_joints":len(runtime),
            "skin_bones":len(riglib.deform_bone_names(dest)),"authoring_bones":authoring_count,
            "weight_validation":weight_report,"fk_vertex_displacement_m":displacement,
            "ik_target_error_m":ik_errors,"ik_fk_switch_error_m":fk_errors,
            "corrective_driver_value":corrective,"baked_pose_error_m":bake_error,"attach_controls_vertex_error_m":attach_error,
            "lod_joint_counts":lod,"glb_joint_count":len(joints),
            "baked_glb_animations":len(data["animations"]),
            "scope":"technical fixture only; no character art quality or Android frame-rate claim"}
    (out/"advanced_rig_report.json").write_text(json.dumps(result,indent=2)+"\n")
    print("ADVANCED RIG VERIFIED",json.dumps(result))

if __name__=="__main__":
    out=Path(sys.argv[sys.argv.index("--")+1]) if "--" in sys.argv else Path("/tmp/rig-v2-validation")
    run(out)
