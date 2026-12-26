"""Shared Blender citizen rig v2. Blender 4.3+, no third-party add-ons.

Coordinate convention: metres, -Y = front, Z = up. Canonical joint names
and parenting come directly from sprite_rigs/skeletons.json. Extra runtime
joints preserve the existing retargeter's keys. Authoring IK controls do
not deform meshes and are excluded from deform-only GLB export. Native
Blender constraints require baked FK transforms before Godot export.
"""
from __future__ import annotations
import importlib.util
import json
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

_REPO = Path(__file__).resolve().parents[6]
# This module can be imported even if the working directory is elsewhere.
if not (_REPO / "rig-preview").exists():
    _REPO = next(p for p in Path(__file__).resolve().parents if (p / "rig-preview").exists())
_SOURCE = _REPO / "assets/3d/source-blender/retarget_citizen_rig.py"
_spec = importlib.util.spec_from_file_location("sprite_canonical_retarget", _SOURCE)
canonical = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(canonical)

CANONICAL_HIERARCHY = tuple((n, p) for n, p in canonical.HIERARCHY)
CANONICAL_NAMES = frozenset(n for n, _ in CANONICAL_HIERARCHY)
SOCKETS = {
    "socket_hand_l": "hand_l", "socket_hand_r": "hand_r",
    "socket_head": "head", "socket_back": "chest", "socket_chest": "chest",
    "socket_waist": "pelvis", "socket_hip_l": "pelvis", "socket_hip_r": "pelvis",
    "socket_shoulder_l": "clavicle_l", "socket_shoulder_r": "clavicle_r",
}
LEGACY_SOCKETS = frozenset(("tool", "offhand", "nock"))
ATTACHMENT_JOINTS = frozenset(SOCKETS) | LEGACY_SOCKETS
LIMBS = {
    **{"arm_"+s: ("upper_arm_"+s, "forearm_"+s, "hand_"+s) for s in ("l", "r")},
    **{"leg_"+s: ("thigh_"+s, "shin_"+s, "foot_"+s) for s in ("l", "r")},
}
TWISTS = {
    **{"upper_arm_twist_"+s: ("upper_arm_"+s, "forearm_"+s) for s in ("l","r")},
    **{"forearm_twist_"+s: ("forearm_"+s, "hand_"+s) for s in ("l","r")},
    **{"thigh_twist_"+s: ("thigh_"+s, "shin_"+s) for s in ("l","r")},
    **{"shin_twist_"+s: ("shin_"+s, "foot_"+s) for s in ("l","r")},
}
def _v(a): return Vector(a)
def _pair(a,b): return tuple(a),tuple(b)

def rig_layout(proportions=None):
    """Return ordered hierarchy and head/tail mapping for the high-detail rig.

    proportions: numeric width or dict(width, height, layout). Overrides
    canonical joints via layout={name:(head,tail)}, in metres before extra
    joints are computed. Full per-bone overrides accepted for fine tuning.
    """
    p = {"width":float(proportions)} if isinstance(proportions,(int,float)) else dict(proportions or {})
    width=float(p.get("width",1.0));height=float(p.get("height",1.0))
    if width <= 0 or height <= 0: raise ValueError("body dimensions must be positive")
    layout={n:_pair(_v(h)*height,_v(t)*height) for n,(h,t) in canonical.bone_layout(width).items()}
    custom=p.get("layout",{})
    layout.update({n:_pair(h,t) for n,(h,t) in custom.items() if n in CANONICAL_NAMES})
    hierarchy=list(CANONICAL_HIERARCHY)
    def add(n,parent,head,end):
        hierarchy.append((n,parent));layout[n]=_pair(head,end)
    # Twist segments are siblings of the next canonical distal bone.
    for n,(parent,following) in TWISTS.items():
        h,t=map(_v,layout[parent]); add(n,parent,h.lerp(t,.45),t)
    # Fingers, thumb tips, and articulation suitable for a stylized mitten.
    for s,side in ((-1,"l"),(1,"r")):
        h,t=map(_v,layout["hand_"+side]);d=t-h
        L=max(d.length,.05); down=d.normalized(); lateral=Vector((s,0,0))
        front=Vector((0,-1,0))
        th,tt=map(_v,layout["thumb_"+side])
        add("thumb_tip_"+side,"thumb_"+side,tt,tt+(tt-th)*.62)
        for i,finger in enumerate(("index","middle","ring","little")):
            # Fan across a compact palm; slightly differing finger lengths.
            q=h+d*.72+lateral*((i-1.5)*L*.30)+front*L*.06
            leng=L*(.48,.57,.52,.41)[i]
            m=q+down*leng*.62
            add(finger+"_base_"+side,"fingers_"+side,q,m)
            add(finger+"_tip_"+side,finger+"_base_"+side,m,q+down*leng)
        eh,et=map(_v,layout["eye_"+side]); wh=max((et-eh).length,.07)
        add("eyelid_upper_"+side,"head",eh+Vector((0,0,wh*.42)),eh+Vector((0,0,wh*.95)))
        add("eyelid_lower_"+side,"head",eh-Vector((0,0,wh*.35)),eh-Vector((0,0,wh*.8)))
        add("cheek_"+side,"head",eh+Vector((s*wh*.44,0,-wh*.62)),eh+Vector((s*wh*.74,0,-wh*.52)))
        jh,jt=map(_v,layout["jaw"])
        add("lip_corner_"+side,"jaw",jh+Vector((s*wh*.42,-wh*.33,0)),jh+Vector((s*wh*.78,-wh*.33,0)))
        hh,ht=map(_v,layout["hair_back"])
        add("hair_side_"+side,"head",hh+Vector((s*.15*height,0,.016*height)),hh+Vector((s*.20*height,0,-.17*height)))
        ch,ct=map(_v,layout["cape_lower"])
        add("cape_edge_"+side,"cape_lower",ch+Vector((s*.12*width*height,0,0)),ct+Vector((s*.17*width*height,0,0)))
    jh,jt=map(_v,layout["jaw"]);l=(jt-jh).length
    add("lip_upper","head",jh+Vector((0,-l*.24,l*.55)),jh+Vector((0,-l*.24,l*.9)))
    add("lip_lower","jaw",jh+Vector((0,-l*.26,l*.08)),jh+Vector((0,-l*.26,-l*.24)))
    for n,parent in (("hair_front_tip","hair_front"),("hair_back_tip","hair_back")):
        h,t=map(_v,layout[parent]);add(n,parent,t,t+(t-h)*.44)
    # Attachments are explicit, stable joints. They intentionally use deform=True
    # to survive glTF's deformation-bones-only export even with no skin weights.
    for n,parent in SOCKETS.items():
        h,t=map(_v,layout[parent])
        if n=="socket_head": h=t+Vector((0,0,.05*height))
        elif n=="socket_back": h=h.lerp(t,.6)+Vector((0,.18*height,0))
        elif n=="socket_chest": h=h.lerp(t,.6)+Vector((0,-.18*height,0))
        elif n=="socket_waist": h=h.lerp(t,.25)+Vector((0,-.12*height,0))
        elif n.startswith("socket_hip_"): h=h+Vector(((1 if n.endswith("_r") else -1)*.18*width*height,0,0))
        elif n.startswith("socket_shoulder_"): h=t
        add(n,parent,h,h+Vector((0,0,.075*height)))
    layout.update({n:_pair(h,t) for n,(h,t) in custom.items() if n in layout})
    unknown=set(custom)-set(layout)
    if unknown: raise ValueError("unknown override joints: "+str(sorted(unknown)))
    for n,(h,t) in layout.items():
        if (_v(h)-_v(t)).length<1e-5: raise ValueError("zero-length joint: "+n)
    return tuple(hierarchy),layout

def _pole_position(a,b,c,scale=1):
    u=c-a
    d=b-(a+u*((b-a).dot(u)/max(u.length_squared,1e-8)))
    if d.length<1e-3:
        d=Vector((0,-1,0));d-=u.normalized()*d.dot(u.normalized())
    if d.length<1e-4: d=Vector((1,0,0))
    return b+d.normalized()*max((b-a).length+(c-b).length,.15)*scale

def _pole_angle(a,b,c,pole,base_x):
    axis=(b-a).normalized()
    n=(c-a).cross(pole-a)
    if n.length<1e-5:return 0.
    proj=n.cross(axis).normalized()
    return math.atan2(axis.dot(base_x.cross(proj)),base_x.dot(proj))

def runtime_bone_names(rig):
    return tuple(b.name for b in rig.data.bones if b.use_deform)

def deform_bone_names(rig):
    """Weight-bearing candidates; excludes attachment sockets and animator controls."""
    return tuple(n for n in runtime_bone_names(rig) if n not in ATTACHMENT_JOINTS)

def _new_edit_bone(arm,n,parent,h,t,deform):
    bone=arm.edit_bones.new(n);bone.head=h;bone.tail=t
    if parent is not None:
        bone.parent=arm.edit_bones[parent]
        # Canonical joints with deliberately separated offsets are never connected.
        bone.use_connect=False
    bone.use_deform=deform
    return bone

def _control_widget(name,kind):
    # Widgets are unlinked datablocks referenced by pose bones, not runtime
    # scene geometry. This avoids accidental extra draw calls / GLB meshes.
    ob=bpy.data.objects.get(name)
    if ob:return ob
    if kind=="target":
        v=[(x,y,z) for x in (-.5,.5) for y in (-.5,.5) for z in (-.5,.5)]
        edges=[(i,j) for i in range(8) for j in range(i+1,8) if sum(a!=b for a,b in zip(v[i],v[j]))==1]
    else:
        v=[(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]
        edges=[(i,j) for i in range(6) for j in range(i+1,6) if i//2!=j//2]
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(v,edges,[]);mesh.update()
    ob=bpy.data.objects.new(name,mesh);ob.hide_render=True;ob.use_fake_user=True
    return ob

def build_rig(name, collection, proportions=None, controls=True):
    """Build a complete high-detail rig. Return bpy.types.Object (armature).

    controls=False: clean FK runtime rig for canonical retarget/export.
    controls=True: identical runtime bones plus eight control bones and four
    IK/FK drivers. The default mode is FK, preserving legacy motion data.
    """
    hierarchy,layout=rig_layout(proportions)
    arm=bpy.data.armatures.new(name+"_Armature");rig=bpy.data.objects.new(name,arm)
    collection.objects.link(rig)
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True);bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode="EDIT")
    for n,parent in hierarchy:_new_edit_bone(arm,n,parent,*layout[n],True)
    if controls:
        for limb,(a,b,c) in LIMBS.items():
            aa,bb,cc=map(_v,(layout[a][0],layout[b][0],layout[c][0]))
            head,tail=map(_v,layout[c])
            _new_edit_bone(arm,"CTRL_"+limb+"_target","root",head,tail,False)
            pole=_pole_position(aa,bb,cc)
            _new_edit_bone(arm,"CTRL_"+limb+"_pole","root",pole,pole+Vector((0,0,.10)),False)
    bpy.ops.object.mode_set(mode="OBJECT")
    rig.show_in_front=True;arm.display_type="OCTAHEDRAL"
    rig["rig_version"]="2.0";rig["axis_convention"]="-Y forward,+Z up"
    rig["rig_role"]="authoring" if controls else "runtime"
    runtime_col=arm.collections.new("Runtime deform")
    socket_col=arm.collections.new("Runtime sockets")
    control_col=arm.collections.new("IK targets & poles") if controls else None
    for bone in arm.bones:
        if bone.name.startswith("CTRL_"):
            control_col.assign(bone);bone.color.palette="THEME04"
        elif bone.name in ATTACHMENT_JOINTS:
            socket_col.assign(bone);bone.color.palette="THEME03"
        else:
            runtime_col.assign(bone);bone.color.palette="THEME01"
    for n,(parent,following) in TWISTS.items():
        pb=rig.pose.bones[n]
        # Half of the adjacent segment's local longitudinal roll to distribute
        # torsion; the parent already propagates swing. No doubled swing.
        con=pb.constraints.new("COPY_ROTATION");con.name="Distributed local twist"
        con.target=rig;con.subtarget=following
        con.target_space="LOCAL";con.owner_space="LOCAL"
        con.use_x=False;con.use_y=True;con.use_z=False;con.influence=.5
    if controls:_configure_controls(rig)
    bpy.context.view_layer.update()
    rig["runtime_joints"]=len(runtime_bone_names(rig))
    return rig


def _configure_controls(rig):
    arm=rig.data
    root=rig.pose.bones["root"]
    target_widget=_control_widget("WGT_CitizenTarget","target")
    pole_widget=_control_widget("WGT_CitizenPole","pole")
    for limb in LIMBS:
        for suffix,widget in (("_target",target_widget),("_pole",pole_widget)):
            pb=rig.pose.bones["CTRL_"+limb+suffix];pb.custom_shape=widget
            pb.custom_shape_scale_xyz=(1.0,1.0,1.0)
    for limb,(a,b,c) in LIMBS.items():
        prop="ik_"+limb;root[prop]=float(root.get(prop,0.0))
        root.id_properties_ui(prop).update(min=0.,max=1.,description="0 FK / 1 IK; match current pose before switching")
        pb=rig.pose.bones[b];con=pb.constraints.new("IK")
        con.name="FK/IK "+limb;con.target=rig;con.subtarget="CTRL_"+limb+"_target"
        con.pole_target=rig;con.pole_subtarget="CTRL_"+limb+"_pole"
        con.chain_count=2;con.use_stretch=False;pb.ik_stretch=0.;rig.pose.bones[a].ik_stretch=0.
        aa,bb,cc=(arm.bones[n].head_local.copy() for n in (a,b,c))
        con.pole_angle=_pole_angle(aa,bb,cc,arm.bones[con.pole_subtarget].head_local,arm.bones[a].matrix_local.to_3x3().col[0])
        rot=rig.pose.bones[c].constraints.new("COPY_ROTATION")
        rot.name="IK target orientation "+limb;rot.target=rig;rot.subtarget=con.subtarget
        rot.target_space="POSE";rot.owner_space="POSE"
        for constraint in (con,rot):
            constraint.influence=0.
            fc=constraint.driver_add("influence");driver=fc.driver;driver.type="AVERAGE"
            var=driver.variables.new();var.name="blend";var.type="SINGLE_PROP"
            var.targets[0].id=rig;var.targets[0].data_path='pose.bones["root"]["'+prop+'"]'
        # Anatomical boundaries are applied by Blender's IK solver, not
        # imposed on canonical FK actions (legacy actions remain valid).
        pb.use_ik_limit_x=True;pb.ik_min_x=-math.pi*.88;pb.ik_max_x=math.pi*.88
        pb.use_ik_limit_y=True;pb.ik_min_y=-math.pi*.35;pb.ik_max_y=math.pi*.35
        pb.use_ik_limit_z=True;pb.ik_min_z=-math.pi*.35;pb.ik_max_z=math.pi*.35


def attach_controls(rig):
    """Add the eight authoring controls to an already skinned v2 runtime rig.
    The original armature object, bind matrices, mesh modifiers, actions and
    existing FK transforms are unchanged; default switches stay at FK.
    Repeated calls are idempotent. Partial foreign CTRL rigs are rejected.
    """
    if rig.type!="ARMATURE":raise TypeError("expected armature")
    if not set(CANONICAL_NAMES)<=set(rig.data.bones.keys()):raise ValueError("canonical runtime skeleton missing")
    names={"CTRL_"+limb+suffix for limb in LIMBS for suffix in ("_target","_pole")}
    existing=names&set(rig.data.bones.keys())
    if existing:
        if existing!=names:raise ValueError("incomplete existing authoring controls")
        if not all("ik_"+limb in rig.pose.bones["root"] for limb in LIMBS):raise ValueError("foreign existing authoring controls")
        return rig
    arm=rig.data;active=bpy.context.view_layer.objects.active
    old_mode=active.mode if active else "OBJECT";selected=list(bpy.context.selected_objects)
    if active and old_mode!="OBJECT":bpy.ops.object.mode_set(mode="OBJECT")
    for ob in list(bpy.context.selected_objects):ob.select_set(False)
    rig.select_set(True);bpy.context.view_layer.objects.active=rig
    # Snapshot runtime bind transforms, verifying no deformation of legacy data.
    rest={b.name:b.matrix_local.copy() for b in arm.bones}
    bpy.ops.object.mode_set(mode="EDIT")
    for limb,(a,b,c) in LIMBS.items():
        aa,bb,cc=(arm.edit_bones[n].head.copy() for n in (a,b,c))
        head,tail=cc,arm.edit_bones[c].tail.copy()
        target=_new_edit_bone(arm,"CTRL_"+limb+"_target","root",head,tail,False)
        # Match the end-effector's actual authored bind roll as well as its endpoints.
        target.roll=arm.edit_bones[c].roll
        pole=_pole_position(aa,bb,cc)
        _new_edit_bone(arm,"CTRL_"+limb+"_pole","root",pole,pole+Vector((0,0,.10)),False)
    bpy.ops.object.mode_set(mode="OBJECT")
    for name,mat in rest.items():
        if any(abs(x-y)>1e-6 for row_a,row_b in zip(mat,arm.bones[name].matrix_local) for x,y in zip(row_a,row_b)):
            raise RuntimeError("adding controls changed runtime bind pose: "+name)
    control_col=arm.collections.get("IK targets & poles") or arm.collections.new("IK targets & poles")
    for n in names:
        control_col.assign(arm.bones[n]);arm.bones[n].color.palette="THEME04"
    _configure_controls(rig)
    rig["rig_role"]="authoring"
    bpy.context.view_layer.update()
    rig.select_set(False)
    for ob in selected:ob.select_set(True)
    if active:
        bpy.context.view_layer.objects.active=active
        if old_mode!="OBJECT":bpy.ops.object.mode_set(mode=old_mode)
    return rig

def set_ik(rig,limb,value,match=True):
    """Switch/blend canonical FK and authoring IK; match endpoints at 0/1."""
    if limb not in LIMBS: raise ValueError(limb)
    if not 0.<=value<=1.: raise ValueError("IK influence must be between zero and one")
    root=rig.pose.bones["root"];prop="ik_"+limb
    if prop not in root: raise ValueError("rig has no authoring IK controls")
    a,b,c=LIMBS[limb];pb=rig.pose.bones;prev=float(root[prop])
    if match and value>0 and prev==0.:
        # Match armature-space end-effector position and orientation.
        pb["CTRL_"+limb+"_target"].matrix=pb[c].matrix.copy()
        pole=_pole_position(pb[a].head.copy(),pb[b].head.copy(),pb[c].head.copy())
        mat=pb["CTRL_"+limb+"_pole"].matrix.copy();mat.translation=pole
        pb["CTRL_"+limb+"_pole"].matrix=mat
    saved={n:pb[n].matrix.copy() for n in (a,b,c)} if match and value==0. and prev>0. else {}
    root[prop]=float(value);rig.update_tag();bpy.context.view_layer.update()
    # For IK→FK, write evaluated transforms parent-first after disabling IK.
    for n,mat in saved.items():
        pb[n].matrix=mat;bpy.context.view_layer.update()
    return rig

def normalize_weights(weights,limit=4):
    """Normalize a dict of influences, keeping the strongest four."""
    if not 1<=limit<=8: raise ValueError("invalid influence limit")
    if any(not math.isfinite(float(w)) or float(w)<0 for w in weights.values()):
        raise ValueError("negative or nonfinite skin weight")
    ranked=sorted(((n,float(w)) for n,w in weights.items() if w>1e-9),key=lambda x:(-x[1],x[0]))[:limit]
    total=sum(w for _,w in ranked)
    if total<=1e-9:raise ValueError("vertex has no positive weights")
    return {n:w/total for n,w in ranked}

def _segment_distance(v,h,t):
    d=t-h;k=max(0.,min(1.,(v-h).dot(d)/max(d.length_squared,1e-10)))
    return (v-h-d*k).length

def bind_mesh(mesh,rig,weights=None,candidates=None,overrides=None,limit=4):
    """Bind vertex weights or distance-based skin restricted to caller-selected
    candidates; overrides are manual corrections by vertex index.
    All assignments must be normalized and runtime joints in this rig.
    Uses armature-space geometry, respects existing transforms and does not
    destructively replace shape keys or materials.
    """
    if mesh.type!="MESH":raise TypeError("mesh must be a Blender MESH object")
    allow=set(runtime_bone_names(rig));candidate_list=list(candidates or ())
    if weights is None and not candidate_list:raise ValueError("supply explicit weights or anatomically relevant candidate joints")
    if set(candidate_list)-set(deform_bone_names(rig)):raise ValueError("invalid candidate joints")
    overrides=overrides or {}
    if weights is not None and len(weights)!=len(mesh.data.vertices):raise ValueError("wrong number of vertex assignments")
    result=[];to_arm=rig.matrix_world.inverted()@mesh.matrix_world
    for v in mesh.data.vertices:
        if v.index in overrides:w=overrides[v.index]
        elif weights is not None:w=weights[v.index]
        else:
            pos=to_arm@v.co
            nearest=sorted(((_segment_distance(pos,rig.data.bones[n].head_local,rig.data.bones[n].tail_local),n) for n in candidate_list))[:limit]
            w={n:1/max(d,.012)**2 for d,n in nearest}
        w=normalize_weights(w,limit)
        if set(w)-allow:raise ValueError("invalid skin weight joint: "+str(set(w)-allow))
        result.append(w)
    # Preserve unrelated groups (e.g. corrective mask groups).
    for vg in list(mesh.vertex_groups):
        if vg.name in rig.data.bones:mesh.vertex_groups.remove(vg)
    groups={n:mesh.vertex_groups.new(name=n) for n in sorted({n for w in result for n in w})}
    for idx,w in enumerate(result):
        for n,k in w.items():groups[n].add([idx],k,"REPLACE")
    mod=next((m for m in mesh.modifiers if m.type=="ARMATURE" and m.object==rig),None)
    if not mod:mod=mesh.modifiers.new("Citizen runtime skin","ARMATURE")
    mod.object=rig;mod.use_deform_preserve_volume=True
    return validate_weights(mesh,rig,limit)

def validate_weights(mesh,rig,limit=4,tolerance=2e-4):
    """Return diagnostic report. Rigid attachments are valid weighted joints
    when supplied by a legacy asset; controls and unknown bones are not."""
    names={g.index:g.name for g in mesh.vertex_groups}
    runtime=set(runtime_bone_names(rig))
    bad=[];max_seen=0;max_error=0.
    for v in mesh.data.vertices:
        weights=[g.weight for g in v.groups if names.get(g.group) in runtime and g.weight>1e-8]
        bad_names=[names.get(g.group) for g in v.groups if names.get(g.group,"").startswith("CTRL_") and g.weight>1e-8]
        total=sum(weights);err=abs(total-1);max_error=max(max_error,err);max_seen=max(max_seen,len(weights))
        if len(weights)>limit or err>tolerance or any(not math.isfinite(w) for w in weights) or bad_names:bad.append(v.index)
    return {"valid":not bad,"vertices":len(mesh.data.vertices),"invalid_vertices":bad,"max_influences":max_seen,"max_sum_error":max_error}

def add_corrective_shape(mesh,name,deltas,rig=None,bone=None,axis="ROT_X",start=.35,end=1.3):
    """Add an authored corrective/face morph; optional joint-angle driver.

    deltas={vertex_index:(dx,dy,dz)}. Positive or negative angles use
    absolute local transform magnitude and clamp, so a given bend shape
    can also serve mirrored body pieces. Artist must supply actual deltas.
    """
    if mesh.data.shape_keys is None:mesh.shape_key_add(name="Basis")
    key=mesh.shape_key_add(name=name);key.slider_min=0.;key.slider_max=1.
    for i,d in deltas.items():key.data[i].co+=_v(d)
    if rig and bone:
        if bone not in rig.pose.bones:raise ValueError(bone)
        if end<=start:raise ValueError("corrective driver range")
        fc=key.driver_add("value");drv=fc.driver;drv.type="SCRIPTED"
        var=drv.variables.new();var.name="bend";var.type="TRANSFORMS"
        var.targets[0].id=rig;var.targets[0].bone_target=bone
        var.targets[0].transform_type=axis;var.targets[0].transform_space="LOCAL_SPACE"
        drv.expression=f"min(1,max(0,(abs(bend)-{float(start)})/{float(end-start)}))"
    return key

def lod_joint_mapping(rig,level):
    """Map every runtime joint onto a retained joint at LOD1/2.
    LOD0 preserves all; LOD3 uses a billboard and has no skeletal mapping.
    Use this to sum and renormalize weights before reducing a rig.
    """
    runtime=set(runtime_bone_names(rig))
    if level==0:return {n:n for n in runtime}
    if level==3:return {}
    if level==1:keep=CANONICAL_NAMES|set(SOCKETS)
    elif level==2:
        keep={"root","pelvis","spine_lower","chest","neck","head"}
        keep|={f"{b}_{s}" for b in ("clavicle","upper_arm","forearm","hand","thigh","shin","foot") for s in ("l","r")}
        keep|=ATTACHMENT_JOINTS
    else:raise ValueError("LOD level must be 0–3")
    result={}
    for n in runtime:
        b=rig.data.bones[n]
        while b.name not in keep and b.parent is not None:b=b.parent
        result[n]=b.name
    return result

def place_ik_target(rig,limb,world_position,world_rotation=None,pole_world_position=None,blend=1.0):
    """Place a foot or hand in world coordinates. Intended for real contact targets.

    Caller supplies a raycast/floor point or equipment grip transform. The
    Blender IK solver respects actual reach; unreachable targets are not stretched.
    """
    set_ik(rig,limb,blend)
    target=rig.pose.bones["CTRL_"+limb+"_target"]
    mat=target.matrix.copy()
    if world_rotation is not None:
        rot=rig.matrix_world.inverted().to_3x3()@world_rotation.to_matrix()
        mat=rot.to_4x4()
    mat.translation=rig.matrix_world.inverted()@_v(world_position)
    target.matrix=mat
    if pole_world_position is not None:
        pole=rig.pose.bones["CTRL_"+limb+"_pole"]
        pm=pole.matrix.copy();pm.translation=rig.matrix_world.inverted()@_v(pole_world_position);pole.matrix=pm
    bpy.context.view_layer.update()
    return (rig.matrix_world@rig.pose.bones[LIMBS[limb][2]].head-_v(world_position)).length

def bake_runtime_action(source,target,name,frames):
    """Bake evaluated FK+IK+constraints from authoring rig to matching clean
    runtime skeleton. The bake preserves armature-space joint pose even when
    intermediate controls have complex parenting. Existing actions on source
    remain unchanged. Caller must select the intended source action/NLA.
    """
    dest_names=set(runtime_bone_names(target));source_names=set(runtime_bone_names(source))
    if dest_names!=source_names:raise ValueError("target skeleton must exactly match source runtime names")
    for n in dest_names:
        if any(abs(x-y)>1e-5 for row_a,row_b in zip(source.data.bones[n].matrix_local,target.data.bones[n].matrix_local) for x,y in zip(row_a,row_b)):
            raise ValueError("mismatched rest bone: "+n)
    # Runtime target receives final evaluated transforms. Retaining its
    # distributed-roll constraints would apply the twist a second time.
    for pb in target.pose.bones:
        for con in list(pb.constraints):pb.constraints.remove(con)
    target.animation_data_create();action=bpy.data.actions.new(name);target.animation_data.action=action
    scene=bpy.context.scene;old_frame=scene.frame_current
    try:
        for frame in frames:
            scene.frame_set(int(frame),subframe=float(frame)%1);bpy.context.view_layer.update()
            evaluated=source.evaluated_get(bpy.context.evaluated_depsgraph_get())
            for pb in target.pose.bones:
                if pb.name not in dest_names:continue
                bone=pb.bone;pose=evaluated.pose.bones[pb.name]
                kw={}
                if pb.parent:
                    kw={"parent_matrix":evaluated.pose.bones[pb.parent.name].matrix,
                        "parent_matrix_local":pb.parent.bone.matrix_local}
                basis=bone.convert_local_to_pose(pose.matrix,bone.matrix_local,invert=True,**kw)
                pb.rotation_mode="QUATERNION";pb.matrix_basis=basis
                for path in ("location","rotation_quaternion","scale"):pb.keyframe_insert(data_path=path,frame=frame,group=pb.name)
        action.use_fake_user=True
    finally:scene.frame_set(old_frame)
    return action

def build_lod_rig(source,name,collection,level):
    """Create a reduced runtime armature with original global bind matrices.
    Does not mutate the authoring rig. LOD3 is intentionally billboard-only.
    """
    if level==3:return None
    mapping=lod_joint_mapping(source,level);keep=set(mapping.values())
    arm=bpy.data.armatures.new(name+"_Armature");rig=bpy.data.objects.new(name,arm);collection.objects.link(rig)
    rig.matrix_world=source.matrix_world.copy()
    bpy.ops.object.select_all(action="DESELECT");rig.select_set(True);bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode="EDIT")
    for b in source.data.bones:
        if b.name not in keep:continue
        parent=b.parent
        while parent and parent.name not in keep:parent=parent.parent
        e=_new_edit_bone(arm,b.name,parent.name if parent else None,b.head_local,b.tail_local,True)
        e.matrix=b.matrix_local;e.length=b.length
    bpy.ops.object.mode_set(mode="OBJECT")
    rig["lod_level"]=level;rig["runtime_joints"]=len(arm.bones)
    return rig

def remap_skin_for_lod(mesh,source,lod,level):
    """Move a duplicate mesh's skin to a reduced skeleton by summing
    weights of discarded joints onto their retained ancestors."""
    if lod is None:raise ValueError("LOD3 requires billboard geometry, not a skin")
    mapping=lod_joint_mapping(source,level);src_names={g.index:g.name for g in mesh.vertex_groups}
    remapped=[]
    for v in mesh.data.vertices:
        w={}
        for group in v.groups:
            old=src_names.get(group.group);new=mapping.get(old)
            if new and group.weight>0:w[new]=w.get(new,0.)+group.weight
        remapped.append(normalize_weights(w))
    for vg in list(mesh.vertex_groups):
        if vg.name in source.data.bones:mesh.vertex_groups.remove(vg)
    groups={n:mesh.vertex_groups.new(name=n) for n in sorted({n for w in remapped for n in w})}
    for i,w in enumerate(remapped):
        for n,k in w.items():groups[n].add([i],k,"REPLACE")
    for mod in mesh.modifiers:
        if mod.type=="ARMATURE" and mod.object==source:mod.object=lod
    return validate_weights(mesh,lod)
