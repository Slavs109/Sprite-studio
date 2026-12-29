class_name ModularCharacter
extends Node3D
## Data-driven modular character. Items, slots, dyes, springs and presets come from catalog.json,
## so new clothing, weapons and accessories need no change to this script or to the skeleton.

signal equipped(slot: String, id: String)
signal clip_event(event: String)

const WEAPON_SLOTS := ["main_hand", "off_hand"]
@export var runtime_dir := "res://runtime/"
@export var physics_enabled := true:
	set(v):
		physics_enabled = v
		if springs: springs.active = v

var catalog: Dictionary
var skeleton: Skeleton3D
var player: AnimationPlayer
var tree: AnimationTree
var springs: SpringBoneSimulator3D
var state := {"equip": {}, "colors": {}, "marks": [], "morphs": {}, "expression": "neutral", "exprWeight": 1.0, "skin": "#ffffff", "hair": "#a34a22", "eyes": "#1fd6b8"}
var sheathed := false
var _items := {}       # slot -> {def, meshes: Array[MeshInstance3D]}
var _body: Array[MeshInstance3D] = []
var _sockets := {}
var _fired := 0
var _clip := ""

func _ready() -> void:
	catalog = JSON.parse_string(FileAccess.get_file_as_string(runtime_dir + "catalog.json"))
	var base: Node = load(runtime_dir + "warrior_base.glb").instantiate()
	add_child(base)
	skeleton = base.find_children("*", "Skeleton3D", true, false)[0]
	player = base.find_children("*", "AnimationPlayer", true, false)[0]
	for m: MeshInstance3D in skeleton.find_children("*", "MeshInstance3D", true, false):
		_own_materials(m)
		_body.append(m)
	for c in catalog.clips:
		if player.has_animation(c):
			player.get_animation(c).loop_mode = Animation.LOOP_LINEAR if catalog.clips[c].loop else Animation.LOOP_NONE
	_build_springs()
	_build_tree()
	refresh()

func _own_materials(m: MeshInstance3D) -> void:
	for i in m.mesh.get_surface_count():
		var mat: StandardMaterial3D = m.mesh.surface_get_material(i).duplicate()
		mat.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY # glTF multiplies colour and texture
		m.set_surface_override_material(i, mat)

func _region(m: MeshInstance3D) -> String:
	return m.name.get_slice("__", 1).rstrip("0123456789")

# ---- equipment ------------------------------------------------------------------------------
func equip(slot: String, id: String) -> void:
	unequip(slot, false)
	if id == "":
		refresh()
		return
	var def: Dictionary = catalog.items[id]
	assert(def.slot == slot, "%s belongs in %s" % [id, def.slot])
	var scene: Node = load(runtime_dir + def.file).instantiate()
	var meshes: Array[MeshInstance3D] = []
	for m: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		var tag := m.name
		m.get_parent().remove_child(m)
		m.owner = null
		_own_materials(m)
		if slot in WEAPON_SLOTS:
			_socket(def.socket).add_child(m)
			m.transform = Transform3D.IDENTITY
		else: # the imported skin binds by joint name, so the live skeleton can drive it directly
			skeleton.add_child(m)
			m.skeleton = NodePath("..")
		m.name = tag
		m.set_meta("tag", tag)
		meshes.append(m)
	scene.free()
	_items[slot] = {"def": def, "meshes": meshes}
	state.equip[slot] = id
	refresh()
	equipped.emit(slot, id)

func unequip(slot: String, update := true) -> void:
	if _items.has(slot):
		for m: MeshInstance3D in _items[slot].meshes:
			m.get_parent().remove_child(m)
			m.queue_free()
		_items.erase(slot)
	state.equip.erase(slot)
	if update: refresh()

func _socket(bone: String) -> BoneAttachment3D:
	if not _sockets.has(bone):
		var a := BoneAttachment3D.new()
		a.name = bone
		skeleton.add_child(a)
		a.bone_name = bone
		_sockets[bone] = a
	return _sockets[bone]

func set_sheathed(v: bool) -> void:
	sheathed = v
	for s in WEAPON_SLOTS:
		if _items.has(s):
			var d: Dictionary = _items[s].def
			for m: MeshInstance3D in _items[s].meshes:
				m.reparent(_socket(d.sheath if v and d.has("sheath") else d.socket), false)

func _hidden(region: String, layer: float) -> bool:
	for i in _items.values():
		if i.def.layer > layer and region in i.def.covers: return true
	return false

func refresh() -> void:
	var hat := false
	for s in _items:
		var it: Dictionary = _items[s]
		hat = hat or it.def.get("hat", false)
		for m: MeshInstance3D in it.meshes:
			m.visible = not _hidden(String(m.get_meta("tag")).get_slice("__", 1).rstrip("0123456789"), it.def.layer)
	for m in _body:
		if m.name.begins_with("mark__"): m.visible = String(m.name).trim_prefix("mark__") in state.marks
		else: m.visible = not _hidden(_region(m), -1.0)
	set_morph("fit_hat", 1.0 if hat else 0.0)
	set_morph("fit_armor", 1.0 if _items.has("legs_over") else 0.0)
	for k in state.morphs: set_morph(k, state.morphs[k])
	set_expression(state.expression, state.exprWeight)
	_tint()

func all_meshes() -> Array[MeshInstance3D]:
	var r := _body.duplicate()
	for i in _items.values(): r.append_array(i.meshes)
	return r

func set_morph(morph: String, value: float) -> void:
	for m in all_meshes():
		var i := m.find_blend_shape_by_name(morph)
		if i >= 0: m.set_blend_shape_value(i, value)

func set_expression(id: String, weight := 1.0) -> void:
	state.expression = id
	state.exprWeight = weight
	for e in catalog.expressions:
		if e[0] != "neutral": set_morph(e[0], weight if e[0] == id else 0.0)

func _tint() -> void:
	for m in all_meshes():
		for i in m.mesh.get_surface_count():
			var mat: StandardMaterial3D = m.get_surface_override_material(i)
			var n := m.mesh.surface_get_material(i).resource_name
			var id := n.get_slice("__", 0)
			if n == "skin": mat.albedo_color = Color(state.skin)
			elif n == "iris": mat.albedo_color = Color(state.eyes)
			elif n.ends_with("__dyeH"): mat.albedo_color = Color(state.hair)
			elif "__dye" in n:
				var ch := n.right(1)
				mat.albedo_color = Color(state.colors.get(id, {}).get(ch, catalog.items[id].dyes[ch]))

func dye(id: String, channel: String, color: String) -> void:
	if not state.colors.has(id): state.colors[id] = {}
	state.colors[id][channel] = color
	_tint()

func load_preset(p: Dictionary) -> void:
	for s in _items.keys(): unequip(s, false)
	for k in ["skin", "hair", "eyes", "expression", "exprWeight"]:
		if p.has(k): state[k] = p[k]
	for m in state.morphs: set_morph(m, 0.0)
	state.morphs = p.get("morphs", {}).duplicate()
	state.marks = p.get("marks", []).duplicate()
	state.colors = p.get("colors", {}).duplicate(true)
	var sc: Dictionary = p.get("scale", {})
	scale = Vector3.ONE * sc.get("height", 1.0)
	for b in [["head", "head"], ["hand_l", "hands"], ["hand_r", "hands"], ["foot_l", "feet"], ["foot_r", "feet"]]:
		skeleton.set_bone_pose_scale(skeleton.find_bone(b[0]), Vector3.ONE * sc.get(b[1], 1.0))
	equip("under", "briefs")
	for s in p.equip: equip(s, p.equip[s])

# ---- animation: a full-body clip with an optional upper-body layer ----------------------------
func _build_tree() -> void:
	var g := AnimationNodeBlendTree.new()
	var full := AnimationNodeTransition.new()
	full.xfade_time = 0.2
	var clips := player.get_animation_list()
	full.input_count = clips.size()
	for i in clips.size():
		var a := AnimationNodeAnimation.new()
		a.animation = clips[i]
		g.add_node(clips[i], a)
		full.set_input_name(i, clips[i])
		full.set_input_reset(i, true)
	g.add_node("full", full, Vector2(300, 0))
	for i in clips.size(): g.connect_node("full", i, clips[i])
	var up := AnimationNodeAnimation.new()
	up.animation = "talk"
	g.add_node("upper_clip", up, Vector2(300, 300))
	var mix := AnimationNodeBlend2.new()
	mix.filter_enabled = true
	var root := String(player.get_node(player.root_node).get_path_to(skeleton))
	for b in skeleton.get_bone_count():
		var n := skeleton.get_bone_name(b)
		var q := b
		while q >= 0 and skeleton.get_bone_name(q) != "spine_upper": q = skeleton.get_bone_parent(q)
		if q >= 0: mix.set_filter_path(NodePath(root + ":" + n), true)
	g.add_node("mix", mix, Vector2(600, 0))
	g.connect_node("mix", 0, "full")
	g.connect_node("mix", 1, "upper_clip")
	g.connect_node("output", 0, "mix")
	tree = AnimationTree.new()
	tree.tree_root = g
	player.get_parent().add_child(tree)
	tree.anim_player = tree.get_path_to(player)
	tree.root_node = tree.get_path_to(player.get_node(player.root_node))
	tree.active = true

func play(clip: String, upper := "") -> void:
	_clip = clip
	_fired = 0
	tree.set("parameters/full/transition_request", clip)
	if upper != "": ((tree.tree_root as AnimationNodeBlendTree).get_node("upper_clip") as AnimationNodeAnimation).animation = upper
	tree.set("parameters/mix/blend_amount", 1.0 if upper != "" else 0.0)

func _process(_dt: float) -> void:
	if _clip == "": return
	var ev: Array = catalog.clips[_clip].get("events", [])
	var pos: Variant = tree.get("parameters/%s/current_position" % _clip)
	if pos == null: return
	var t: float = float(pos) / maxf(0.01, catalog.clips[_clip].seconds)
	if _fired >= ev.size() and t < 0.05: _fired = 0
	while _fired < ev.size() and t >= ev[_fired][0]:
		var e: String = ev[_fired][1]
		_fired += 1
		if e == "attach_hand": set_sheathed(false)
		if e == "attach_back": set_sheathed(true)
		clip_event.emit(e)

# ---- secondary motion: Godot's own spring bones, set up from the catalogue ---------------------
func _build_springs() -> void:
	springs = SpringBoneSimulator3D.new()
	skeleton.add_child(springs)
	springs.setting_count = catalog.springs.size()
	for i in catalog.springs.size():
		var s: Dictionary = catalog.springs[i]
		springs.set_root_bone_name(i, s.chain[0])
		springs.set_end_bone_name(i, s.chain[-1])
		springs.set_extend_end_bone(i, true)
		# joints have world-aligned rests, and every sprung part hangs down
		springs.set_end_bone_direction(i, SpringBoneSimulator3D.BONE_DIRECTION_MINUS_Y)
		springs.set_end_bone_length(i, Vector3(s.tail[0], s.tail[1], s.tail[2]).length())
		springs.set_stiffness(i, s.stiffness)
		springs.set_drag(i, s.drag)
		springs.set_gravity(i, s.gravity)
		springs.set_radius(i, s.radius)
		springs.set_enable_all_child_collisions(i, not s.colliders.is_empty())
	for group in catalog.colliders.values():
		for c in group:
			var k := SpringBoneCollisionCapsule3D.new()
			springs.add_child(k)
			k.bone_name = c.bone
			var a := Vector3(c.a[0], c.a[1], c.a[2])
			var b := Vector3(c.b[0], c.b[1], c.b[2])
			k.radius = c.r
			k.height = a.distance_to(b) + 2.0 * c.r
			k.position_offset = (a + b) * 0.5
			k.rotation_offset = Quaternion(Vector3.UP, (b - a).normalized())
	springs.active = physics_enabled
