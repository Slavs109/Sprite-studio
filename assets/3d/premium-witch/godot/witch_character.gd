class_name WitchCharacter
extends Node3D
## Modular character controller. Instance WitchLibrary.glb under this node (or set `library`), keep witch.json beside it.
## Equipment swaps only toggle skinned modules that share one skeleton; nothing is rebuilt.
signal equipment_changed(slot: String, part: String)
@export_file("*.json") var manifest_path := "res://witch.json"
@export var library: PackedScene
@export var initial_preset := "witch"
@export var auto_blink := true
var catalog: Dictionary = {}
var parts: Dictionary = {}
var worn: Dictionary = {}
var skeleton: Skeleton3D
var player: AnimationPlayer
var _face: MeshInstance3D
var _blink := 3.0
var _expr: Dictionary = {}

func _ready() -> void:
	if library: add_child(library.instantiate())
	catalog = JSON.parse_string(FileAccess.get_file_as_string(manifest_path))
	for n in find_children("*", "MeshInstance3D", true, false): parts[String(n.name)] = n
	skeleton = find_children("*", "Skeleton3D", true, false)[0]
	var players := find_children("*", "AnimationPlayer", true, false)
	if players: player = players[0]
	_face = parts.get("Head_Witch")
	if not apply_preset(initial_preset): push_error("Unknown preset " + initial_preset)

func slot_of(part: String) -> String:
	for slot in catalog.slots:
		if part in catalog.slots[slot]: return slot
	return ""

func apply_preset(preset: String) -> bool:
	if not catalog.presets.has(preset): return false
	var next := {}
	for part in catalog.presets[preset]:
		if not parts.has(part): return false
		next[slot_of(part)] = part
	worn = next
	_refresh()
	return true

## Pass "" to clear a slot. Returns false (and changes nothing) for invalid combinations.
func equip(slot: String, part: String) -> bool:
	if not catalog.slots.has(slot): return false
	if part == "":
		if slot in catalog.required: return false
		worn.erase(slot)
	else:
		if part not in catalog.slots[slot] or not parts.has(part): return false
		if slot == "off_hand" and worn.get("main_hand", "") in catalog.two_handed: return false
		worn[slot] = part
		if slot == "main_hand" and part in catalog.two_handed: worn.erase("off_hand")
	_refresh()
	equipment_changed.emit(slot, part)
	return true

func _refresh() -> void:
	var on := worn.values()
	for part in parts: parts[part].visible = part in on
	for region in catalog.body_mask:   # bare skin appears wherever clothing is removed
		if parts.has(region): parts[region].visible = not catalog.body_mask[region].all(func(s): return worn.has(s))
	if parts.has("Body_Hands"): parts["Body_Hands"].visible = true
	for part in catalog.covered_by:
		if parts.has(part) and worn.has("legwear"): parts[part].visible = not catalog.covered_by[part].any(func(p): return p in on)
	set_grip("r", 1.0 if worn.has("main_hand") else 0.0)
	set_grip("l", 1.0 if String(worn.get("off_hand", "")).begins_with("Shield") else (0.35 if worn.has("off_hand") else 0.0))

## Finger joints carry no animation tracks, so the grip persists through every clip.
func set_grip(side: String, amount: float) -> void:
	for bone in catalog.grip[side]:
		var i := skeleton.find_bone(bone)
		if i < 0: continue
		var g: Dictionary = catalog.grip[side][bone]
		var rest := skeleton.get_bone_rest(i).basis.get_rotation_quaternion()
		skeleton.set_bone_pose_rotation(i, rest * Quaternion(Vector3(g.axis[0], g.axis[1], g.axis[2]).normalized(), deg_to_rad(g.degrees * amount)))

func play(clip: String, blend := 0.18) -> bool:
	for n in [clip, clip + "-loop"]:
		if player and player.has_animation(n):
			player.play(n, blend)
			return true
	return false

## Layer an expression on top of clips, e.g. set_expression("happy"). "" returns to neutral.
func set_expression(expression: String, weight := 1.0) -> void:
	_expr = {} if expression == "" else {expression: weight}
	if auto_blink == false: _apply_face(0.0)

func _process(delta: float) -> void:
	if not _face: return
	_blink -= delta
	if _blink < -0.18: _blink = randf_range(2.2, 5.5)
	if auto_blink or not _expr.is_empty(): _apply_face(clampf(1.0 - absf(_blink + 0.09) / 0.09, 0.0, 1.0) if auto_blink else 0.0)

func _apply_face(blink: float) -> void:
	for e in catalog.expressions:
		var i := _face.find_blend_shape_by_name(e)
		if i >= 0: _face.set_blend_shape_value(i, maxf(_expr.get(e, 0.0), blink if e.begins_with("blink") else 0.0))

func set_hair_color(c: Color) -> void: _tint("Witch_hair", c); _tint("Witch_brow", c.darkened(0.3))
func set_cloth_colors(main: Color, accent: Color) -> void: _tint("Witch_robe", main); _tint("Witch_accent", accent); _tint("Witch_accent2", accent.darkened(0.3))
func set_eye_texture(t: Texture2D) -> void: _each("Witch_eye", func(m): m.albedo_texture = t)
func _tint(mat: String, c: Color) -> void: _each(mat, func(m): m.albedo_color = c)
func _each(mat: String, f: Callable) -> void:
	for mi: MeshInstance3D in parts.values():
		for s in mi.mesh.get_surface_count():
			var m: Material = mi.get_active_material(s)
			if m and m.resource_name == mat:
				if mi.get_surface_override_material(s) == null:
					m = m.duplicate(); m.resource_name = mat; mi.set_surface_override_material(s, m)
				f.call(m)

## Attach any scene (VFX, pickups) to a named socket: main_hand, off_hand or projectile.
func attach(socket: String, node: Node3D) -> BoneAttachment3D:
	var a := BoneAttachment3D.new()
	a.bone_name = catalog.sockets[socket]
	skeleton.add_child(a)
	a.add_child(node)
	return a
