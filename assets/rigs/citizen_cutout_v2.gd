extends Node2D
## Modular cutout runtime. Bind offsets and textures must be supplied by the art pipeline.
@export var definition: JSON
@export var bind_offsets: Dictionary = {}
@export var textures: Dictionary = {}
var joints: Dictionary = {}
var layers: Dictionary = {}
var phase := 0.0
var motion := "idle"
var blend := 0.0
func _ready() -> void:
	if definition == null:
		push_error("Citizen rig definition missing")
		return
	for entry in definition.data["bones"]:
		var id: String = entry[0]
		var parent: Node2D = self if entry[1] == null else joints[entry[1]]
		var joint := Node2D.new()
		joint.name = id
		parent.add_child(joint)
		joint.position = bind_offsets.get(id, Vector2.ZERO)
		joints[id] = joint
		if textures.has(id):
			equip(id, id, textures[id])
func equip(slot: String, bone: String, texture: Texture2D, offset := Vector2.ZERO, order := 0) -> void:
	if not joints.has(bone):
		push_error("Unknown attachment bone: " + bone)
		return
	if layers.has(slot):
		layers[slot].queue_free()
	var sprite := Sprite2D.new()
	sprite.texture = texture
	sprite.position = offset
	sprite.z_index = order
	joints[bone].add_child(sprite)
	layers[slot] = sprite
func unequip(slot: String) -> void:
	if layers.has(slot):
		layers[slot].queue_free()
		layers.erase(slot)
func set_motion(value: String) -> void:
	if value in ["idle", "walk", "run"]:
		motion = value
func _process(delta: float) -> void:
	if joints.is_empty():
		return
	var target := 0.0 if motion == "idle" else (1.0 if motion == "run" else 0.55)
	blend = move_toward(blend, target, delta * 4.0)
	phase += delta * lerpf(5.0, 11.0, blend)
	for side in ["l", "r"]:
		var sign_value := 1.0 if side == "l" else -1.0
		var swing := sin(phase) * sign_value
		joints["thigh_" + side].rotation = swing * blend * 0.7
		joints["shin_" + side].rotation = maxf(0.0, -swing) * blend * 0.9
		joints["upper_arm_" + side].rotation = -swing * blend * 0.5
		joints["forearm_" + side].rotation = -blend * 0.25
	joints["spine_upper"].rotation = sin(phase) * blend * 0.04
	joints["head"].rotation = -joints["spine_upper"].rotation
	joints["cape_lower"].rotation = sin(phase - 0.5) * blend * 0.15
	apply_activity(delta)

@export var activity_library: JSON
var activity := ""
var activity_time := 0.0
func play_activity(id: String) -> void:
	if activity_library != null and activity_library.data["clips"].has(id):
		activity = id
		activity_time = 0.0
func stop_activity() -> void:
	activity = ""
func apply_activity(delta: float) -> void:
	if activity.is_empty() or activity_library == null:
		return
	var clip: Dictionary = activity_library.data["clips"][activity]
	activity_time += delta
	var progress: float = activity_time / float(clip["duration"])
	if progress >= 1.0 and not clip["loop"]:
		stop_activity()
		return
	progress = fposmod(progress, 1.0)
	var keys: Array = clip["keys"]
	var channels: Array = activity_library.data["channels"]
	for i in range(keys.size() - 1):
		var a: Array = keys[i]
		var b: Array = keys[i+1]
		if progress >= float(a[0]) and progress <= float(b[0]):
			var weight := inverse_lerp(float(a[0]), float(b[0]), progress)
			for j in range(channels.size()):
				if joints.has(channels[j]):
					joints[channels[j]].rotation = lerpf(float(a[j+1]), float(b[j+1]), weight)
			break
