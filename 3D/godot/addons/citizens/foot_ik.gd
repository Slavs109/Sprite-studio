class_name CitizenFootIK
extends SkeletonModifier3D
## Puts the feet on uneven ground: one ray per foot, the hips drop to the lower one, two-bone IK per leg.

var body: CollisionObject3D
var max_step := 0.22
var _offset := {"L": 0.0, "R": 0.0}

func ground_offset(world_foot: Vector3, floor_y: float) -> float:
	var space := body.get_world_3d().direct_space_state
	var from := Vector3(world_foot.x, floor_y + max_step * 1.5, world_foot.z)
	var query := PhysicsRayQueryParameters3D.create(from, from + Vector3.DOWN * max_step * 3.0, 1, [body.get_rid()])
	var hit := space.intersect_ray(query)
	return 0.0 if hit.is_empty() else clampf(hit.position.y - floor_y, -max_step, max_step)

func _process_modification_with_delta(delta: float) -> void:
	var skel := get_skeleton()
	if skel == null or body == null or not body.is_inside_tree():
		return
	var world := skel.global_transform
	var scale_y := world.basis.get_scale().y
	var floor_y := body.global_position.y
	for s in ["L", "R"]:
		var foot_world: Vector3 = world * skel.get_bone_global_pose(skel.find_bone("foot." + s)).origin
		_offset[s] = lerpf(_offset[s], ground_offset(foot_world, floor_y) / scale_y, 1.0 - exp(-14.0 * delta))
	if absf(_offset.L) < 0.002 and absf(_offset.R) < 0.002:
		return
	var drop: float = minf(0.0, minf(_offset.L, _offset.R))
	var targets := {}
	for s in ["L", "R"]:
		targets[s] = skel.get_bone_global_pose(skel.find_bone("foot." + s)).origin + Vector3.UP * _offset[s]
	var pelvis := skel.find_bone("pelvis")
	var hips := skel.get_bone_global_pose(pelvis)
	hips.origin.y += drop
	skel.set_bone_global_pose(pelvis, hips)
	for s in ["L", "R"]:
		_solve(skel, "thigh." + s, "shin." + s, "foot." + s, targets[s])

func _solve(skel: Skeleton3D, upper: String, lower: String, end: String, target: Vector3) -> void:
	var a := skel.find_bone(upper)
	var b := skel.find_bone(lower)
	var c := skel.find_bone(end)
	var foot_basis := skel.get_bone_global_pose(c).basis
	var pa := skel.get_bone_global_pose(a).origin
	var pb := skel.get_bone_global_pose(b).origin
	var pc := skel.get_bone_global_pose(c).origin
	var l1 := pa.distance_to(pb)
	var l2 := pb.distance_to(pc)
	var d := clampf(pa.distance_to(target), absf(l1 - l2) + 0.004, l1 + l2 - 0.001)
	# bend the knee to the needed length, then swing the whole leg onto the target
	var axis := (pa - pb).cross(pc - pb)
	axis = axis.normalized() if axis.length() > 0.00001 else Vector3.RIGHT
	var have := (pa - pb).angle_to(pc - pb)
	var need := acos(clampf((l1 * l1 + l2 * l2 - d * d) / (2.0 * l1 * l2), -1.0, 1.0))
	var knee := skel.get_bone_global_pose(b)
	knee.basis = Basis(axis, need - have) * knee.basis
	skel.set_bone_global_pose(b, knee)
	pc = skel.get_bone_global_pose(c).origin
	var from := (pc - pa).normalized()
	var to := (target - pa).normalized()
	if from.distance_to(to) > 0.0001:
		var hip := skel.get_bone_global_pose(a)
		hip.basis = Basis(Quaternion(from, to)) * hip.basis
		skel.set_bone_global_pose(a, hip)
	var foot := skel.get_bone_global_pose(c)
	foot.basis = foot_basis
	skel.set_bone_global_pose(c, foot)
