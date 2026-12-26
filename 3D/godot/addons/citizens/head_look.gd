class_name CitizenHeadLook
extends SkeletonModifier3D
## Turns neck, head and eyes toward a world position, within joint limits.

var target: Variant = null        # Vector3 or null
var weight := 0.0
const LIMIT_YAW := 1.2
const LIMIT_PITCH := 0.6
var _yaw := 0.0
var _pitch := 0.0

func _process_modification_with_delta(delta: float) -> void:
	var skel := get_skeleton()
	if skel == null:
		return
	var head := skel.find_bone("head")
	var want_yaw := 0.0
	var want_pitch := 0.0
	weight = move_toward(weight, 0.0 if target == null else 1.0, delta * 3.0)
	if target != null:
		var local: Vector3 = skel.global_transform.affine_inverse() * (target as Vector3)
		var to := local - skel.get_bone_global_pose(head).origin
		var yaw := atan2(to.x, to.z)
		if absf(yaw) < 2.2:   # ignore things behind
			want_yaw = clampf(yaw, -LIMIT_YAW, LIMIT_YAW)
			want_pitch = clampf(-atan2(to.y, Vector2(to.x, to.z).length()), -LIMIT_PITCH, LIMIT_PITCH)
	var k := 1.0 - exp(-8.0 * delta)
	_yaw = lerp_angle(_yaw, want_yaw, k)
	_pitch = lerpf(_pitch, want_pitch, k)
	for pair in [["neck", 0.4], ["head", 0.6]]:
		var bone := skel.find_bone(pair[0])
		var pose := skel.get_bone_global_pose(bone)
		var turn := Basis(Vector3.UP, _yaw * pair[1] * weight) * Basis(Vector3.RIGHT, _pitch * pair[1] * weight)
		pose.basis = turn * pose.basis
		skel.set_bone_global_pose(bone, pose)
