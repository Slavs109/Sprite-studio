extends Resource
class_name ModularCharPose

@export var position_offsets: Dictionary = {}
@export var rotation_offsets: Dictionary = {}
@export var scale_multipliers: Dictionary = {}


func get_position_offset(part: String) -> Vector2:
	return position_offsets.get(part, Vector2.ZERO)


func get_rotation_offset(part: String) -> float:
	return rotation_offsets.get(part, 0.0)


func get_scale_multiplier(part: String) -> Vector2:
	return scale_multipliers.get(part, Vector2.ONE)


static func rest() -> ModularCharPose:
	var pose: ModularCharPose = ModularCharPose.new()
	return pose


static func lerp_pose(from: ModularCharPose, to: ModularCharPose, weight: float) -> ModularCharPose:
	var result: ModularCharPose = ModularCharPose.new()
	var all_keys: Dictionary = {}
	for key: Variant in from.position_offsets.keys():
		all_keys[key] = true
	for key: Variant in to.position_offsets.keys():
		all_keys[key] = true
	for key: Variant in from.rotation_offsets.keys():
		all_keys[key] = true
	for key: Variant in to.rotation_offsets.keys():
		all_keys[key] = true
	for key: Variant in from.scale_multipliers.keys():
		all_keys[key] = true
	for key: Variant in to.scale_multipliers.keys():
		all_keys[key] = true
	for key: Variant in all_keys.keys():
		var part: String = String(key)
		var from_pos: Vector2 = from.get_position_offset(part)
		var to_pos: Vector2 = to.get_position_offset(part)
		var lerped_pos: Vector2 = from_pos.lerp(to_pos, weight)
		if lerped_pos.length() > 0.001:
			result.position_offsets[part] = lerped_pos
		var from_rot: float = from.get_rotation_offset(part)
		var to_rot: float = to.get_rotation_offset(part)
		var lerped_rot: float = lerp_angle(from_rot, to_rot, weight)
		if absf(lerped_rot) > 0.0001:
			result.rotation_offsets[part] = lerped_rot
		var from_scale: Vector2 = from.get_scale_multiplier(part)
		var to_scale: Vector2 = to.get_scale_multiplier(part)
		var lerped_scale: Vector2 = from_scale.lerp(to_scale, weight)
		if not lerped_scale.is_equal_approx(Vector2.ONE):
			result.scale_multipliers[part] = lerped_scale
	return result
