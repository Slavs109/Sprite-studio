extends Node2D
@export var library: JSON
@export var species: String = "dog"
@export var offsets: Dictionary = {}
@export var textures: Dictionary = {}
var joints: Dictionary = {}
var layers: Dictionary = {}
var activity: String = "idle"
var phase: float = 0.0
var gait: float = 0.0
@export var variations: JSON
@export var age: String = "adult"
var gait_speed: float = 1.0
var base_scale: Vector2 = Vector2.ONE
var base_positions: Dictionary = {}
func _ready() -> void:
	base_scale = scale
	if library == null or not library.data["rigs"].has(species):
		push_error("Missing animal rig")
		return
	for entry in library.data["rigs"][species]["bones"]:
		var joint := Node2D.new()
		joint.name = entry[0]
		var parent: Node2D = self if entry[1] == null else joints[entry[1]]
		parent.add_child(joint)
		var offset = offsets.get(entry[0], Vector2.ZERO)
		joint.position = Vector2(offset[0], offset[1]) if offset is Array else offset
		joints[entry[0]] = joint
		base_positions[entry[0]] = joint.position
		if textures.has(entry[0]):
			attach(entry[0], entry[0], textures[entry[0]])
	apply_age(age)
func attach(slot: String, bone: String, texture: Texture2D, offset := Vector2.ZERO, order := 0) -> void:
	if not joints.has(bone):
		return
	if layers.has(slot):
		layers[slot].queue_free()
	var sprite := Sprite2D.new()
	sprite.texture = texture
	sprite.position = offset
	sprite.z_index = order
	joints[bone].add_child(sprite)
	layers[slot] = sprite
func set_activity(value: String) -> void:
	activity = value
func turn_joint(id: String, angle: float, delta: float) -> void:
	if joints.has(id):
		joints[id].rotation = lerp_angle(joints[id].rotation, angle, minf(delta * 12.0, 1.0))
func _process(delta: float) -> void:
	if joints.is_empty():
		return
	var target := 1.0 if activity == "run" else (0.55 if activity == "walk" else 0.0)
	gait = move_toward(gait, target, delta * 3.0)
	phase += delta * lerpf(3.0, 12.0, gait) * gait_speed
	for side in ["l", "r"]:
		var sign_value := 1.0 if side == "l" else -1.0
		for limb in ["front", "hind"]:
			var swing := sin(phase) * sign_value * (1.0 if limb == "front" else -1.0)
			turn_joint(limb + "_upper_" + side, swing * gait * 0.6, delta)
			turn_joint(limb + "_lower_" + side, maxf(0.0, -swing) * gait * 0.8, delta)
		turn_joint("ear_" + side, sin(phase * 0.4 + sign_value) * 0.08, delta)
		var flap := sin(phase * 3.0) * sign_value if activity == "fly" else 0.0
		turn_joint("wing_" + side, flap * 0.8, delta)
		turn_joint("wing_mid_" + side, flap * 0.4, delta)
	for id in joints:
		if id.begins_with("tail_"):
			turn_joint(id, sin(phase - float(id.get_slice("_", 1)) * 0.5) * (0.12 + gait * 0.12), delta)
	var feeding := activity in ["eat", "graze", "drink"]
	turn_joint("neck_0", 0.45 if feeding else 0.0, delta)
	turn_joint("jaw", maxf(0.0, sin(phase * 4.0)) * 0.15 if feeding else 0.0, delta)

func apply_age(profile: String) -> void:
	if variations == null or not variations.data["age_profiles"].has(profile):
		return
	age = profile
	var data: Dictionary = variations.data["age_profiles"][profile]
	scale = base_scale * float(data.get("body_scale", 1.0))
	gait_speed = float(data.get("gait_speed", 1.0))
	if joints.has("head"):
		joints["head"].scale = Vector2.ONE * float(data.get("head_relative_scale", 1.0))
	for id in joints:
		if id.begins_with("front_") or id.begins_with("hind_"):
			joints[id].position = base_positions[id] * float(data.get("limb_relative_scale", 1.0))
