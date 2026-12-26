class_name Citizen
extends CharacterBody3D
## A citizen for AI code to drive. Set a profession (or a seed), then call move_to / play_action / set_expression.

signal action_finished(clip: String)
signal arrived

const HANDS := {"right": "socket_hand.R", "left": "socket_hand.L", "head": "socket_head", "back": "socket_back",
	"chest": "socket_chest", "waist": "socket_waist", "hip_r": "socket_hip.R", "hip_l": "socket_hip.L",
	"shoulder_r": "socket_shoulder.R", "shoulder_l": "socket_shoulder.L"}
const AGES := {"child": [0.68, 1.16], "teen": [0.84, 1.07], "adult": [1.0, 1.0], "elder": [0.95, 1.0]}
const WALK := 0.81
const RUN := 1.53

@export var profession := "peasant"
@export var walk_speed := WALK
@export var acceleration := 3.5
@export var turn_speed := 8.0
@export var use_navigation := true
@export var use_foot_ik := false
## Beyond this camera distance the animation updates at a third of the rate and extras switch off.
@export var throttle_distance := 12.0

var skeleton: Skeleton3D
var tree: AnimationTree
var head_look: CitizenHeadLook
var foot_ik: CitizenFootIK
var agent: NavigationAgent3D
var expression := "neutral"
var wish := Vector3.ZERO            # desired velocity, set by move_to() or set_velocity_wish()
var lod_camera: Camera3D
## LOD3: past this distance the model is swapped for an 8-direction sprite (needs lod_camera).
@export var billboard_distance := 28.0
var billboard: Sprite3D

var _model: Node3D
var _meshes := {}                   # module slot -> MeshInstance3D
var _attached := {}
var _materials := {}
var _moving_to := false
var _loop_full := 0.0
var _loop_upper := 0.0
var _want_full := 0.0
var _want_upper := 0.0
var _blink := 2.0
var _skipped := 0.0
var _frame := 0
var _shot := {}
var _rng := RandomNumberGenerator.new()

static var _faction_materials := {}

func _ready() -> void:
	_rng.seed = hash(name) ^ get_instance_id()
	_model = CitizenData.kit().instantiate()
	add_child(_model)
	skeleton = _model.find_children("*", "Skeleton3D", true, false)[0]
	for p in _model.find_children("*", "AnimationPlayer", true, false):
		p.free()
	_dress()
	_build_tree()
	foot_ik = CitizenFootIK.new()
	foot_ik.body = self
	foot_ik.active = use_foot_ik
	skeleton.add_child(foot_ik)
	head_look = CitizenHeadLook.new()
	skeleton.add_child(head_look)
	var shape := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.28
	capsule.height = 1.9
	shape.shape = capsule
	shape.position.y = 0.95
	add_child(shape)
	agent = NavigationAgent3D.new()
	agent.radius = 0.3
	agent.path_desired_distance = 0.2
	agent.target_desired_distance = 0.25
	add_child(agent)
	var data: Dictionary = CitizenData.professions()[profession]
	equip("right", data["items"]["right"])
	equip("left", data["items"]["left"])

# ---------------------------------------------------------------- looks
func _dress() -> void:
	var data: Dictionary = CitizenData.professions()[profession]
	var slots := CitizenData.manifest()["modules"] as Dictionary
	var wanted: Array = data["modules"]
	for mesh in skeleton.find_children("*", "MeshInstance3D", false, false):
		if mesh.name in wanted:
			_meshes[_slot_key(slots, mesh.name)] = mesh
		else:
			mesh.free()
	_apply_morphs(data["morphs"])

func _slot_key(slots: Dictionary, module: String) -> String:
	var slot: String = slots[module]["slot"]
	return slot + ":" + module if slot in ["acc"] else slot

## Swap one module at runtime without touching the rest, e.g. wear("Hat_crown"); wear("", "hat") removes it.
func wear(module: String, slot := "") -> void:
	var slots := CitizenData.manifest()["modules"] as Dictionary
	if module != "":
		slot = _slot_key(slots, module)
	if _meshes.has(slot):
		_meshes[slot].free()
		_meshes.erase(slot)
	if module == "":
		return
	var source: Node = CitizenData.kit().instantiate()
	var mesh: MeshInstance3D = source.find_child(module, true, false)
	mesh.get_parent().remove_child(mesh)
	mesh.owner = null
	source.free()
	skeleton.add_child(mesh)
	mesh.skeleton = NodePath("..")
	_meshes[slot] = mesh

func modules() -> Array:
	return _meshes.values().map(func(m): return String(m.name))

func set_body(age := "adult", build := "average", female := false) -> void:
	var values := {}
	if build != "average":
		values[build] = 1.0
	if female:
		values["female"] = 1.0
	_apply_morphs(values)
	_model.scale = Vector3.ONE * AGES[age][0]
	skeleton.set_bone_pose_scale(skeleton.find_bone("head"), Vector3.ONE * AGES[age][1])

func _apply_morphs(values: Dictionary) -> void:
	for mesh in skeleton.find_children("*", "MeshInstance3D", false, false):
		for key in ["slim", "stocky", "heavy", "female"]:
			var i: int = mesh.find_blend_shape_by_name(key)
			if i >= 0:
				mesh.set_blend_shape_value(i, values.get(key, 0.0))

## Recolours the faction cloth by swapping the palette texture.
func set_faction(faction: String) -> void:
	var texture: Texture2D = load("res://textures/palette_%s.png" % faction)
	for mesh in _meshes.values():
		for s in mesh.mesh.get_surface_count():
			var base: BaseMaterial3D = mesh.mesh.surface_get_material(s)
			var key := [faction, base]
			if not _faction_materials.has(key):
				var copy: BaseMaterial3D = base.duplicate()
				copy.albedo_texture = texture
				_faction_materials[key] = copy
			mesh.set_surface_override_material(s, _faction_materials[key])

## Put an item (or "" for none) on a socket: right, left, head, back, chest, waist, hip_r ...
func equip(socket: String, item: Variant) -> void:
	if _attached.has(socket):
		_attached[socket].free()
		_attached.erase(socket)
	if item == null or item == "":
		return
	var holder := BoneAttachment3D.new()
	holder.bone_name = HANDS[socket]
	skeleton.add_child(holder)
	var node: Node3D = (load("res://exports/glb/items/%s.glb" % item) as PackedScene).instantiate()
	var rest := skeleton.get_bone_global_rest(skeleton.find_bone(HANDS[socket]))
	node.transform = Transform3D(rest.basis.inverse(), Vector3.ZERO)
	holder.add_child(node)
	_attached[socket] = holder

# ---------------------------------------------------------------- animation
func _anim(clip: String) -> AnimationNodeAnimation:
	var node := AnimationNodeAnimation.new()
	node.animation = clip
	return node

func _build_tree() -> void:
	var player := AnimationPlayer.new()
	_model.add_child(player)
	player.add_animation_library("", CitizenData.animation_library())
	var info := CitizenData.clips()
	var space := AnimationNodeBlendSpace2D.new()
	space.min_space = Vector2(-2.6, -2.6)
	space.max_space = Vector2(2.6, 2.6)
	space.sync = true
	space.add_blend_point(_anim("idle"), Vector2.ZERO)
	for n in ["walk_fwd", "walk_fwd_left", "walk_left", "walk_back_left", "walk_back", "walk_back_right",
			"walk_right", "walk_fwd_right", "run_fwd", "run_left", "run_back", "run_right", "sprint"]:
		var angle := 0.0
		for pair in [["fwd_left", 45], ["fwd_right", -45], ["back_left", 135], ["back_right", -135],
				["left", 90], ["right", -90], ["back", 180]]:
			if n.ends_with(pair[0]):
				angle = deg_to_rad(pair[1])
				break
		space.add_blend_point(_anim(n), Vector2(sin(angle), cos(angle)) * float(info[n]["ground_speed"]))

	var blend := AnimationNodeBlendTree.new()
	blend.add_node("move", space)
	blend.add_node("stride", AnimationNodeTimeScale.new())
	blend.add_node("full_clip", _anim("idle"))
	blend.add_node("upper_clip", _anim("idle"))
	blend.add_node("full_loop", AnimationNodeBlend2.new())
	blend.add_node("upper_loop", _upper_only(AnimationNodeBlend2.new()))
	blend.add_node("full_shot_clip", _anim("wave"))
	blend.add_node("upper_shot_clip", _anim("wave"))
	for n in ["full_shot", "upper_shot"]:
		var shot := AnimationNodeOneShot.new()
		shot.fadein_time = 0.15
		shot.fadeout_time = 0.2
		if n == "upper_shot":
			_upper_only(shot)
		blend.add_node(n, shot)
	blend.connect_node("stride", 0, "move")
	blend.connect_node("full_loop", 0, "stride")
	blend.connect_node("full_loop", 1, "full_clip")
	blend.connect_node("upper_loop", 0, "full_loop")
	blend.connect_node("upper_loop", 1, "upper_clip")
	blend.connect_node("full_shot", 0, "upper_loop")
	blend.connect_node("full_shot", 1, "full_shot_clip")
	blend.connect_node("upper_shot", 0, "full_shot")
	blend.connect_node("upper_shot", 1, "upper_shot_clip")
	blend.connect_node("output", 0, "upper_shot")
	tree = AnimationTree.new()
	tree.tree_root = blend
	_model.add_child(tree)
	tree.anim_player = tree.get_path_to(player)
	var path := String(_model.get_path_to(skeleton))
	tree.root_motion_track = NodePath(path + ":root")
	tree.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	tree.active = true

func _upper_only(node: AnimationNode) -> AnimationNode:
	node.filter_enabled = true
	var path := String(_model.get_path_to(skeleton))
	for i in skeleton.get_bone_count():
		var b := i
		while b >= 0 and skeleton.get_bone_name(b) != "spine_01":
			b = skeleton.get_bone_parent(b)
		if b >= 0:
			node.set_filter_path(NodePath("%s:%s" % [path, skeleton.get_bone_name(i)]), true)
	return node

## Play any clip. layer "full" takes the whole body, "upper" keeps the legs walking.
func play_action(clip: String, layer := "full") -> bool:
	var info: Dictionary = CitizenData.clips().get(clip, {})
	if info.is_empty():
		push_warning("unknown clip " + clip)
		return false
	var blend: AnimationNodeBlendTree = tree.tree_root
	set_expression(info["expression"])
	if info["loop"]:
		(blend.get_node(layer + "_clip") as AnimationNodeAnimation).animation = clip
		if layer == "full":
			_want_full = 1.0
		else:
			_want_upper = 1.0
	else:
		(blend.get_node(layer + "_shot_clip") as AnimationNodeAnimation).animation = clip
		tree.set("parameters/%s_shot/request" % layer, AnimationNodeOneShot.ONE_SHOT_REQUEST_FIRE)
		_shot[layer] = [clip, float(info["seconds"])]
	return true

func stop_action() -> void:
	_want_full = 0.0
	_want_upper = 0.0
	for layer in _shot:
		tree.set("parameters/%s_shot/request" % layer, AnimationNodeOneShot.ONE_SHOT_REQUEST_FADE_OUT)
	_shot.clear()
	set_expression("neutral")

func set_expression(value: String) -> void:
	expression = value if CitizenData.expressions().has(value) else "neutral"
	_face(0.0)

func _face(blink: float) -> void:
	if not _meshes.has("face"):
		return
	var face: MeshInstance3D = _meshes["face"]
	var values: Dictionary = CitizenData.expressions()[expression]
	for i in face.get_blend_shape_count():
		var key := String(face.mesh.get_blend_shape_name(i))
		if key in ["slim", "stocky", "heavy", "female"]:
			continue
		var v: float = values.get(key, 0.0)
		if key.begins_with("blink"):
			v = maxf(v, blink)
		face.set_blend_shape_value(i, v)

func look_at_point(point: Variant) -> void:
	head_look.target = point

# ---------------------------------------------------------------- movement
func move_to(point: Vector3, running := false) -> void:
	_moving_to = true
	walk_speed = RUN if running else WALK
	agent.target_position = point

func set_velocity_wish(value: Vector3) -> void:
	_moving_to = false
	wish = value

func _steer() -> void:
	if not _moving_to:
		return
	var next := agent.target_position
	if use_navigation and NavigationServer3D.map_get_iteration_id(agent.get_navigation_map()) > 0 \
			and not NavigationServer3D.map_get_regions(agent.get_navigation_map()).is_empty():
		next = agent.get_next_path_position()
	var flat := Vector3(next.x - global_position.x, 0, next.z - global_position.z)
	var remaining := Vector2(agent.target_position.x - global_position.x, agent.target_position.z - global_position.z).length()
	if remaining < 0.15:
		_moving_to = false
		wish = Vector3.ZERO
		arrived.emit()
		return
	wish = flat.normalized() * minf(walk_speed, maxf(0.35, remaining * 2.5))

func _physics_process(delta: float) -> void:
	_steer()
	var flat := Vector3(velocity.x, 0, velocity.z).move_toward(wish, acceleration * delta)
	velocity.x = flat.x
	velocity.z = flat.z
	if not is_on_floor() and get_slide_collision_count() == 0 and global_position.y > 0.001:
		velocity.y -= 9.8 * delta
	else:
		velocity.y = 0.0
	if flat.length() > 0.05 and _moving_to:
		rotation.y = lerp_angle(rotation.y, atan2(flat.x, flat.z), 1.0 - exp(-turn_speed * delta))
	move_and_slide()
	animate(delta)

## Advances the animation; public so tests and benchmarks can drive it.
func animate(delta: float) -> void:
	if _update_billboard():
		return
	var far := lod_camera != null and lod_camera.global_position.distance_to(global_position) > throttle_distance
	_frame += 1
	_skipped += delta
	if far and _frame % 3 != 0:
		return
	var step := _skipped
	_skipped = 0.0
	var scale_y := _model.scale.y
	var local := global_transform.basis.inverse() * Vector3(velocity.x, 0, velocity.z) / scale_y
	var move := Vector2(local.x, local.z)
	tree.set("parameters/move/blend_position", move)
	# never slower than half speed, so idle stays alive
	var fastest := 2.49
	tree.set("parameters/stride/scale", maxf(1.0, move.length() / fastest))
	_loop_full = move_toward(_loop_full, _want_full, step * 5.0)
	_loop_upper = move_toward(_loop_upper, _want_upper, step * 5.0)
	tree.set("parameters/full_loop/blend_amount", _loop_full)
	tree.set("parameters/upper_loop/blend_amount", _loop_upper)
	tree.advance(step)
	var motion := tree.get_root_motion_position()
	if motion.length() > 0.00001:
		global_position += global_transform.basis * (motion * scale_y)
	for layer in _shot.keys():
		_shot[layer][1] -= step
		if _shot[layer][1] <= 0.0:
			var clip: String = _shot[layer][0]
			_shot.erase(layer)
			set_expression("neutral")
			action_finished.emit(clip)
	head_look.active = not far
	foot_ik.active = use_foot_ik and not far
	if far:
		return
	_blink -= step
	if _blink < 0.12:
		_face(1.0)
		if _blink < 0.0:
			_face(0.0)
			_blink = _rng.randf_range(2.0, 5.0)

func _update_billboard() -> bool:
	if lod_camera == null:
		return false
	var away := lod_camera.global_position - global_position
	var use := away.length() > billboard_distance
	if use and billboard == null:
		var path := "res://lod/lod3/%s.png" % profession
		if not ResourceLoader.exists(path):
			return false
		billboard = Sprite3D.new()
		billboard.texture = load(path)
		billboard.vframes = 8
		billboard.billboard = BaseMaterial3D.BILLBOARD_FIXED_Y
		billboard.shaded = false
		billboard.pixel_size = 2.7 / 128.0
		billboard.position.y = 1.12
		billboard.alpha_cut = SpriteBase3D.ALPHA_CUT_DISCARD
		add_child(billboard)
	if billboard != null:
		billboard.visible = use
		_model.visible = not use
		if use:      # rows run s, se, e, ne, n ... counter-clockwise from facing the viewer
			var turn := global_rotation.y - atan2(away.x, away.z)
			billboard.frame = posmod(roundi(turn / (PI / 4.0)), 8)
	return use

## Apply a definition from CitizenData.random_definition().
func apply_definition(d: Dictionary) -> void:
	set_body(d["age"], d["build"], CitizenData.professions()[d["profession"]]["morphs"].has("female"))
	set_faction(d["faction"])
