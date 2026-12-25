extends Resource
class_name ModularCharAnimation

@export var keyframes: Array[float] = [0.0, 1.0]
@export var poses: Array[ModularCharPose] = []
@export var loop: bool = false
@export var default_duration: float = 0.5
@export_range(0.1, 5.0, 0.1) var easing: float = 1.0


func sample(normalized_time: float) -> ModularCharPose:
	if poses.is_empty():
		return ModularCharPose.rest()
	if poses.size() == 1:
		return poses[0]
	var t: float = clampf(normalized_time, 0.0, 1.0)
	# find surrounding keyframes
	var idx_b: int = 0
	for i: int in range(keyframes.size()):
		if keyframes[i] <= t:
			idx_b = i
	var idx_a: int = mini(idx_b + 1, keyframes.size() - 1)
	if idx_b == idx_a:
		return poses[idx_b]
	var span: float = keyframes[idx_a] - keyframes[idx_b]
	if span <= 0.0:
		return poses[idx_a]
	var local_t: float = (t - keyframes[idx_b]) / span
	return ModularCharPose.lerp_pose(poses[idx_b], poses[idx_a], local_t)


func validate() -> bool:
	if keyframes.size() != poses.size():
		return false
	if keyframes.size() < 1:
		return false
	for i: int in range(1, keyframes.size()):
		if keyframes[i] < keyframes[i - 1]:
			return false
	return true
