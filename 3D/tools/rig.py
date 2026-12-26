"""The shared citizen skeleton (49 deform bones, 10 sockets) and the Blender control rig."""
import math
import bpy
from mathutils import Vector

BONES, DEFORM = {}, set()
def _b(name, head, parent, deform=True, tail=None):
    BONES[name] = (Vector(head), parent, Vector(tail) if tail else None)
    if deform: DEFORM.add(name)
for n, h, p in [("root", (0,0,0), None), ("pelvis", (0,0,.50), "root"), ("spine_01", (0,0,.62), "pelvis"),
                ("spine_02", (0,0,.71), "spine_01"), ("chest", (0,0,.80), "spine_02"),
                ("upper_chest", (0,0,.89), "chest"), ("neck", (0,0,1.00), "upper_chest"),
                ("head", (0,0,1.08), "neck"), ("jaw", (0,-.10,1.30), "head"), ("eye.L", (.155,-.37,1.44), "head"),
                ("eye.R", (-.155,-.37,1.44), "head"), ("hair_back", (0,.24,1.45), "head"), ("hat", (0,0,1.74), "head"),
                ("cape_01", (0,.16,.96), "upper_chest"), ("cape_02", (0,.25,.60), "cape_01"),
                ("skirt_front", (0,-.16,.58), "pelvis"), ("skirt_back", (0,.16,.58), "pelvis")]:
    _b(n, h, p)
for s, x in (("L", 1), ("R", -1)):
    for n, h, p in [("clavicle", (.06,0,.95), "upper_chest"), ("upper_arm", (.22,0,.93), "clavicle"),
                    ("upper_arm_twist", (.275,0,.845), "upper_arm"), ("forearm", (.33,0,.76), "upper_arm"),
                    ("forearm_twist", (.37,-.005,.68), "forearm"), ("hand", (.41,-.01,.60), "forearm"),
                    ("thumb_01", (.385,-.055,.575), "hand"), ("thumb_02", (.378,-.082,.548), "thumb_01"),
                    ("fingers_01", (.43,-.015,.545), "hand"), ("fingers_02", (.44,-.018,.505), "fingers_01"),
                    ("thigh", (.12,0,.50), "pelvis"), ("thigh_twist", (.125,-.004,.405), "thigh"),
                    ("shin", (.13,-.008,.31), "thigh"), ("shin_twist", (.135,-.004,.21), "shin"),
                    ("foot", (.14,0,.11), "shin"), ("toe", (.14,-.11,.05), "foot")]:
        par = p if p in ("upper_chest", "pelvis") else f"{p}.{s}"
        _b(f"{n}.{s}", (h[0]*x, h[1], h[2]), par)
    for n, h, p in [("socket_hand", (.425,-.035,.56), f"hand.{s}"), ("socket_hip", (.23,0,.56), "pelvis"),
                    ("socket_shoulder", (.26,0,1.0), "upper_chest")]:
        _b(f"{n}.{s}", (h[0]*x, h[1], h[2]), p, False)
for n, h, p in [("socket_head", (0,0,1.86), "head"), ("socket_back", (0,.21,.86), "upper_chest"),
                ("socket_chest", (0,-.19,.86), "upper_chest"), ("socket_waist", (0,-.19,.62), "pelvis")]:
    _b(n, h, p, False)

def make_rig(name="CitizenRig", collection=None):
    arm = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new(name, arm)
    (collection or bpy.context.scene.collection).objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (head, parent, tail) in BONES.items():
        b = arm.edit_bones.new(n)
        kids = [h for k, (h, p, _) in BONES.items() if p == n and k in DEFORM and (h-head).length > .02]
        b.head = head
        b.tail = tail or (kids[0] if len(kids) == 1 else head + Vector((0, 0, .06)))
        b.use_deform = n in DEFORM
        if parent: b.parent = arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob

def add_controls(rig):
    """IK targets, pole targets, an IK/FK slider per limb and joint limits (authoring only, not exported)."""
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    eb = rig.data.edit_bones
    limbs = []
    for s, x in (("L", 1), ("R", -1)):
        for limb, end, mid, pole_at in (("arm", f"hand.{s}", f"forearm.{s}", (.45*x, .5, .76)),
                                        ("leg", f"foot.{s}", f"shin.{s}", (.13*x, -.6, .31))):
            t = eb.new(f"ik_{limb}.{s}"); t.head = eb[end].head; t.tail = t.head + Vector((0, 0, .1))
            p = eb.new(f"pole_{limb}.{s}"); p.head = Vector(pole_at); p.tail = p.head + Vector((0, 0, .08))
            for b in (t, p): b.use_deform = False; b.parent = eb["root"]
            limbs.append((limb, s, end, mid))
    bpy.ops.object.mode_set(mode="POSE")
    for limb, s, end, mid in limbs:
        prop = f"ik_{limb}_{s}"
        rig[prop] = 0.0
        rig.id_properties_ui(prop).update(min=0.0, max=1.0, description="0 = FK, 1 = IK")
        c = rig.pose.bones[mid].constraints.new("IK")
        c.target = c.pole_target = rig
        c.subtarget, c.pole_subtarget, c.chain_count = f"ik_{limb}.{s}", f"pole_{limb}.{s}", 2
        c.pole_angle = math.radians(-90 if limb == "arm" else 90)
        d = c.driver_add("influence").driver
        v = d.variables.new(); v.name = "v"; v.type = "SINGLE_PROP"
        v.targets[0].id = rig; v.targets[0].data_path = f'["{prop}"]'
        d.expression = "v"
        for name, lo, hi in ((mid, -5, 150),):
            lim = rig.pose.bones[name].constraints.new("LIMIT_ROTATION")
            lim.owner_space = "LOCAL"; lim.use_limit_x = True
            lim.min_x, lim.max_x = math.radians(-150), math.radians(150); lim.mute = True
    bpy.ops.object.mode_set(mode="OBJECT")
