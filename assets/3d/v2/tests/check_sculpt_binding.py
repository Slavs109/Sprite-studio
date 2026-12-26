"""Verify independent deformation on a sculpted citizen, no placeholder mesh.

With no input builds the shared peasant source in memory; alternatively pass
an exported BLEND/GLB after --, and optional output report path. Does not save
or modify source art. Role-specific outfits/equipment are allowed.
"""
import bpy,sys,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"rigs/humanoid"))
import advanced_rig as a

def coords(ob):
    bpy.context.view_layer.update()
    return [v.co.copy() for v in ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices]

def group_vertices(ob,group):
    vg=ob.vertex_groups.get(group)
    return [v.index for v in ob.data.vertices if vg and any(g.group==vg.index and g.weight>0.5 for g in v.groups)]

def verify_motion(rig,ob,bone,change,unaffected):
    p=rig.pose.bones[bone]
    ids=group_vertices(ob,bone);other=group_vertices(ob,unaffected)
    assert len(ids)>5 and len(other)>5,(ob.name,bone,len(ids),len(other))
    before=coords(ob);rotation=p.rotation_mode;oldmatrix=p.matrix_basis.copy()
    change(p)
    after=coords(ob);p.rotation_mode=rotation;p.matrix_basis=oldmatrix;bpy.context.view_layer.update()
    moved=max((after[i]-before[i]).length for i in ids)
    stable=max((after[i]-before[i]).length for i in other)
    assert moved>.001 and stable<1e-5,(ob.name,bone,moved,stable)
    return {"weighted_vertices":len(ids),"max_motion_m":moved,"unaffected_group":unaffected,"unaffected_max_motion_m":stable}

def turn(p):
    p.rotation_mode="XYZ";p.rotation_euler.x=.32

def blink(p):p.scale.y=.58

def scene_meshes(source):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if source:
        if source.suffix.lower()==".blend":bpy.ops.wm.open_mainfile(filepath=str(source))
        elif source.suffix.lower()==".glb":bpy.ops.import_scene.gltf(filepath=str(source))
        else:raise ValueError("expected .blend or .glb")
        rig=next(o for o in bpy.context.scene.objects if o.type=="ARMATURE" and set(a.CANONICAL_NAMES)<=set(o.pose.bones.keys()))
        # Isolate direct pose validation from autoplay/imported animation.
        if rig.animation_data:rig.animation_data_clear()
        for pb in rig.pose.bones:pb.matrix_basis.identity()
        for limb in a.LIMBS:
            if "ik_"+limb in rig.pose.bones["root"]:rig.pose.bones["root"]["ik_"+limb]=0.
        meshes=[ob for ob in bpy.context.scene.objects if ob.type=="MESH" and any(m.type=="ARMATURE" and m.object==rig for m in ob.modifiers)]
        return rig,meshes
    sys.path.insert(0,str(root/"tools"));import sculpt_citizen as sculpt
    coll=bpy.context.scene.collection;rig=sculpt.create_rig(coll,"SculptQA",controls=False)
    meshes=[]
    for n,part in sculpt.peasant_parts({}).items():
        ob=part.mesh(n,rig,coll)
        if ob is not None:meshes.append(ob)
    return rig,meshes

def main(source=None,out=None):
    rig,meshes=scene_meshes(source);bpy.context.view_layer.update()
    reports={ob.name:a.validate_weights(ob,rig) for ob in meshes}
    assert reports and all(x["valid"] for x in reports.values()),reports
    def test(bone,unaffected,fn):
        ob=next(o for o in meshes if len(group_vertices(o,bone))>5 and len(group_vertices(o,unaffected))>5)
        return verify_motion(rig,ob,bone,fn,unaffected)
    motions={"left_forearm":test("forearm_l","forearm_r",turn),
             "hair_front":test("hair_front","hair_back",turn),
             "left_eye":test("eye_l","eye_r",blink),
             "jaw":test("jaw","eye_l",turn)}
    report={"source":source.name if source else "in-memory shared sculpt source",
            "runtime_joints":len(a.runtime_bone_names(rig)),"mesh_weights":reports,"motion":motions,
            "scope":"Technical deformation only. No claim of clipping, artistic likeness, or device performance."}
    print("SCULPT TECHNICAL WEIGHTS",json.dumps(report,indent=2))
    if out:out.write_text(json.dumps(report,indent=2)+"\n")

if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    main(Path(args[0]).resolve() if args and args[0]!="source" else None,Path(args[1]).resolve() if len(args)>1 else None)
