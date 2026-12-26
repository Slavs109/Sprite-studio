class_name TinyCitizenPoseModifier
extends SkeletonModifier3D
## Blended two-bone IK for grip/foot placement and head gaze. Runtime skeleton remains reusable.
## Input targets use world coordinates; they are transformed into current skeleton space.
var targets: Dictionary = {}
var gaze_target: Variant = null
var gaze_weight := 0.0
var blink_weight := 0.0
var body_lean := Vector2.ZERO
var foot_normals: Dictionary = {}
var model_forward := Vector3(0, 0, 1)
var enabled := true

func _process_modification() -> void:
	if not enabled:
		return
	var rig := get_skeleton()
	if not is_instance_valid(rig):
		return
	if body_lean.length_squared() > 0.000001:
		var spine := _find(rig, ["spine_upper", "chest"])
		if spine >= 0:
			var pose := rig.get_bone_global_pose(spine)
			pose.basis = Basis(Quaternion(Vector3.RIGHT, body_lean.y)) * Basis(Quaternion(Vector3.BACK, -body_lean.x)) * pose.basis
			rig.set_bone_global_pose(spine, pose)
	for key in targets:
		var info: Dictionary = targets[key]
		solve_two_bone(rig, info["upper"], info["lower"], info["end"], info["target"], info["pole"], info["weight"])
		if foot_normals.has(key):
			orient_foot(rig, info["end"], foot_normals[key], info["weight"])
	if blink_weight > 0.001:
		for side in ["l", "r"]:
			var eye := rig.find_bone("eye_" + side)
			if eye >= 0:
				var eye_scale := rig.get_bone_pose_scale(eye)
				eye_scale.y *= lerpf(1.0, 0.06, blink_weight)
				rig.set_bone_pose_scale(eye, eye_scale)
	if gaze_target is Vector3 and gaze_weight > 0.001:
		look_at_target(rig, gaze_target, gaze_weight)

func set_limb(key: StringName, upper: StringName, lower: StringName, end: StringName, target_world: Vector3, pole_world: Vector3, weight: float) -> void:
	targets[key] = {"upper": upper, "lower": lower, "end": end, "target": target_world, "pole": pole_world, "weight": clampf(weight, 0.0, 1.0)}

func clear_limb(key: StringName) -> void:
	targets.erase(key)
	foot_normals.erase(key)

func set_foot_normal(key: StringName, normal_world: Vector3) -> void:
	foot_normals[key] = normal_world.normalized()

func orient_foot(rig: Skeleton3D, bone: StringName, normal_world: Vector3, weight: float) -> void:
	var index := rig.find_bone(bone)
	if index < 0:
		return
	var normal := (rig.global_basis.inverse() * normal_world).normalized()
	var delta := Quaternion(Vector3.UP, normal)
	var limit := minf(1.0, deg_to_rad(35.0) / maxf(0.0001, delta.get_angle()))
	var pose := rig.get_bone_global_pose(index)
	pose.basis = Basis(Quaternion.IDENTITY.slerp(delta, clampf(weight, 0.0, 1.0) * limit)) * pose.basis
	rig.set_bone_global_pose(index, pose)

func _find(rig: Skeleton3D, candidates: PackedStringArray) -> int:
	for candidate in candidates:
		var idx := rig.find_bone(candidate)
		if idx >= 0:
			return idx
	return -1

func solve_two_bone(rig: Skeleton3D, upper: StringName, lower: StringName, endpoint: StringName, target_world: Vector3, pole_world: Vector3, weight: float) -> bool:
	var a := rig.find_bone(upper)
	var b := rig.find_bone(lower)
	var c := rig.find_bone(endpoint)
	if min(a, min(b, c)) < 0 or weight <= 0.001:
		return false
	var pa := rig.get_bone_global_pose(a)
	var pb := rig.get_bone_global_pose(b)
	var pc := rig.get_bone_global_pose(c)
	var origin := pa.origin
	var current_ab := pb.origin - origin
	var current_bc := pc.origin - pb.origin
	var l1 := current_ab.length()
	var l2 := current_bc.length()
	if minf(l1, l2) < 0.0001:
		return false
	var target := rig.to_local(target_world)
	var reach := target - origin
	if reach.length_squared() < 0.00001:
		return false
	var distance := clampf(reach.length(), absf(l1 - l2) + 0.001, l1 + l2 - 0.002)
	var axis := reach.normalized()
	var pole := rig.to_local(pole_world) - origin
	var bend := pole - axis * pole.dot(axis)
	if bend.length_squared() < 0.00001:
		bend = current_ab - axis * current_ab.dot(axis)
	if bend.length_squared() < 0.00001:
		bend = axis.cross(Vector3.RIGHT)
		if bend.length_squared() < 0.00001:
			bend = axis.cross(Vector3.UP)
	bend = bend.normalized()
	var along := (l1 * l1 + distance * distance - l2 * l2) / (2.0 * distance)
	var height := sqrt(maxf(0.0, l1 * l1 - along * along))
	var elbow := origin + axis * along + bend * height
	var desired_end := origin + axis * distance
	var qa := Quaternion(current_ab.normalized(), (elbow - origin).normalized())
	var upper_pose := pa
	upper_pose.basis = Basis(Quaternion.IDENTITY.slerp(qa, weight)) * pa.basis
	rig.set_bone_global_pose(a, upper_pose)
	rig.force_update_all_bone_transforms()
	pb = rig.get_bone_global_pose(b)
	pc = rig.get_bone_global_pose(c)
	current_bc = pc.origin - pb.origin
	var desired_bc := desired_end - pb.origin
	if current_bc.length_squared() < 0.00001 or desired_bc.length_squared() < 0.00001:
		return false
	var qb := Quaternion(current_bc.normalized(), desired_bc.normalized())
	pb.basis = Basis(Quaternion.IDENTITY.slerp(qb, weight)) * pb.basis
	rig.set_bone_global_pose(b, pb)
	rig.force_update_all_bone_transforms()
	return true

func look_at_target(rig: Skeleton3D, target_world: Vector3, weight: float) -> void:
	var head := _find(rig, ["head", "Head"])
	if head < 0:
		return
	var pose := rig.get_bone_global_pose(head)
	var desired := rig.to_local(target_world) - pose.origin
	if desired.length_squared() < 0.00001:
		return
	# Limit relative to the character's current heading, not the target's absolute yaw.
	var fwd := model_forward.normalized()
	var local_forward := (pose.basis.orthonormalized() * fwd).normalized()
	var delta := Quaternion(local_forward, desired.normalized())
	var angle := delta.get_angle()
	if angle > PI:
		angle = TAU - angle
	var max_angle := deg_to_rad(45.0)
	var factor := clampf(max_angle / maxf(angle, 0.0001), 0.0, 1.0) * clampf(weight, 0.0, 1.0)
	pose.basis = Basis(Quaternion.IDENTITY.slerp(delta, factor)) * pose.basis
	rig.set_bone_global_pose(head, pose)
