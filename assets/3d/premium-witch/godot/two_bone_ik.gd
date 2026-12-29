class_name TwoBoneIK
extends SkeletonModifier3D
## Runtime limb IK applied after animation. Hands: set `target`. Feet: set `ground_ray` to plant soles on uneven ground.
@export var upper_bone := "thigh_l"
@export var lower_bone := "shin_l"
@export var tip_bone := "foot_l"
@export var target: Node3D
@export var pole := Vector3(0, 0, 1)      ## bend direction in skeleton space (knees +Z, elbows -Z)
@export var ground_ray := false
@export var max_step := 0.18
@export_flags_3d_physics var ground_mask := 1

func _process_modification() -> void:
	var sk := get_skeleton()
	if sk == null: return
	var a := sk.find_bone(upper_bone); var b := sk.find_bone(lower_bone); var c := sk.find_bone(tip_bone)
	if a < 0 or b < 0 or c < 0: return
	var pa := sk.get_bone_global_pose(a); var pb := sk.get_bone_global_pose(b); var pc := sk.get_bone_global_pose(c)
	var goal := pc.origin
	if ground_ray:
		var world := sk.global_transform * pc.origin
		var floor_y := sk.global_position.y
		var q := PhysicsRayQueryParameters3D.create(world + Vector3.UP * 0.5, world + Vector3.DOWN * (max_step + 0.5), ground_mask)
		var hit := sk.get_world_3d().direct_space_state.intersect_ray(q)
		if hit.is_empty(): return
		var lift := clampf(hit.position.y - floor_y, -max_step, max_step)
		if absf(lift) < 0.002: return
		goal = sk.global_transform.affine_inverse() * (world + Vector3.UP * lift)
	elif target: goal = sk.global_transform.affine_inverse() * target.global_position
	else: return
	var la := pa.origin.distance_to(pb.origin); var lb := pb.origin.distance_to(pc.origin)
	var d := goal - pa.origin
	var l := clampf(d.length(), absf(la - lb) + 0.002, la + lb - 0.002)
	var dir := d.normalized()
	var bend := (pole - dir * pole.dot(dir)).normalized()
	var ca := clampf((la * la + l * l - lb * lb) / (2.0 * la * l), -1.0, 1.0)
	var knee := pa.origin + dir * la * ca + bend * la * sqrt(1.0 - ca * ca)
	var tip := pa.origin + dir * l
	pa.basis = Basis(_arc(pb.origin - pa.origin, knee - pa.origin)) * pa.basis
	pb.basis = Basis(_arc(pc.origin - pb.origin, tip - knee)) * pb.basis
	pb.origin = knee; pc.origin = tip
	sk.set_bone_global_pose(a, pa); sk.set_bone_global_pose(b, pb); sk.set_bone_global_pose(c, pc)

static func _arc(from: Vector3, to: Vector3) -> Quaternion:
	return Quaternion(from.normalized(), to.normalized())
