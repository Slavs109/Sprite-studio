class_name TinyCitizen
extends CharacterBody3D
const BillboardScript = preload("res://addons/tiny_citizen/citizen_billboard.gd")
## Reusable citizen controller for imported Blender GLBs. AI calls set_move(), move_to(),
## play_action(), work(), equip(), set_tint(), replace_module() and set_look_target().
signal action_finished(clip: StringName)
signal animation_event(clip: StringName, event_name: StringName, normalized_time: float)
signal arrived()
signal navigation_failed(target: Vector3)
signal setup_complete
signal lod_changed(level: int)
@export var definition: TinyCitizenDefinition
@export var active_controller := true
@export var enable_foot_ik := true
@export var use_navigation := true
@export var auto_lod := true
@export var collision_ground_mask: int = 1
@export var animation_speed: float = 1.0
@export var appearance_seed: int = 1
@export var procedural_blinking: bool = true
@export var procedural_leaning: bool = true
@export var appearance: TinyCitizenAppearance
var visual: Node3D
var rig: Skeleton3D
var player: AnimationPlayer
var tree: AnimationTree
var modifier: TinyCitizenPoseModifier
var sockets: Dictionary = {}
var equipped: Dictionary = {}
var modules: Dictionary = {}
var lod_level := 0
var _lod_models: Dictionary = {}
var _billboard: Sprite3D
var _animated_billboard: Sprite3D
var _move := Vector2.ZERO
var _run := false
var _move_local := Vector2.ZERO
var _movement_direction := Vector2.ZERO
var _turn_active := false
var _turn_target := 0.0
var _blink_rng := RandomNumberGenerator.new()
var _blink_until := 2.0
var _blink_phase := -1.0
var _manual_blink := -1.0
var _grip_weight := 1.0
var _speed := 0.0
var _nav_active := false
var _nav_target: Vector3
var _action_node: AnimationNodeAnimation
var _full_node: AnimationNodeAnimation
var _full_alternate: AnimationNodeAnimation
var _full_state_name: StringName = &"FullActionA"
var _face_node: AnimationNodeAnimation
var _locomotion: AnimationNodeBlendSpace2D
var _speed_blend: AnimationNodeBlendSpace1D
var _state: AnimationNodeStateMachinePlayback
var _available: Dictionary = {}
var _motion_meta: Dictionary = {}
var _active_events: Array = []
var _event_cursor := 0
var _action_duration := 0.0
var _morph_values: Dictionary = {}
var _slot_tints: Dictionary = {}
var _slot_visibility: Dictionary = {}
static var _shared_animation_libraries: Dictionary = {}
static var _retargeted_libraries: Dictionary = {}
static var _source_models: Dictionary = {}
static var _motion_manifests: Dictionary = {}
var root_motion_enabled := false
var _root_pending := Vector3.ZERO
var _root_yaw_pending := 0.0
var _action_clip: StringName = &""
var _remaining := 0.0
var _action_upper := false
var _action_loop := false
var _express_clip: StringName = &""
var _express_remaining := 0.0
var _anim_accum := 0.0
var _frame_accum := 0.0
var _foot_lock: Dictionary = {}
var current_profession: StringName = &"peasant"
var current_occupation: StringName = &""
var _manual_look: Variant = null
var _look_weight := 0.0
var _grip_target: Node3D
var _input_enabled := false
var _last_heading := 0.0
var _lod_timer := 0.0
var _action_path := &"parameters/Grounded/UpperShot/request"
var _face_path := &"parameters/Grounded/FaceShot/request"

@onready var model_root: Node3D = $Visual
@onready var navigation_agent: NavigationAgent3D = $NavigationAgent3D

func _ready() -> void:
	if definition == null:
		definition = TinyCitizenDefinition.new()
	_blink_rng.seed = appearance_seed
	_blink_until = _blink_rng.randf_range(1.0, 4.0)
	current_profession = definition.profession
	current_occupation = definition.occupation_clip
	if definition.character_scene != null:
		set_model(definition.character_scene)
		if appearance != null:
			apply_appearance(appearance)
	_configure_physics()

func _configure_physics() -> void:
	var collision := $CollisionShape3D as CollisionShape3D
	var shape := CapsuleShape3D.new()
	shape.radius = definition.radius
	shape.height = maxf(definition.height, definition.radius * 2.0)
	collision.shape = shape
	collision.position.y = shape.height * 0.5
	navigation_agent.path_desired_distance = 0.25
	navigation_agent.target_desired_distance = 0.35

func _find_nodes(node: Node, kind: StringName, into: Array) -> void:
	if node.is_class(kind):
		into.push_back(node)
	for child in node.get_children():
		_find_nodes(child, kind, into)

func _find_first(node: Node, kind: StringName) -> Node:
	var found: Array = []
	_find_nodes(node, kind, found)
	return found[0] if not found.is_empty() else null

func set_model(resource: PackedScene) -> bool:
	if resource == null:
		return false
	var instance := resource.instantiate()
	if not instance is Node3D:
		instance.free()
		return false
	return set_model_node(instance)

func set_model_from_glb(path: String) -> bool:
	# Preview convenience. PackedScenes share imported mesh/animation resources.
	var packed := _packed_source(path)
	if packed == null:
		push_warning("GLB could not be loaded: " + path)
		return false
	return set_model(packed)

func set_model_node(instance: Node3D) -> bool:
	var new_rig := _find_first(instance, &"Skeleton3D") as Skeleton3D
	var new_player := _find_first(instance, &"AnimationPlayer") as AnimationPlayer
	if new_rig == null:
		instance.free()
		push_warning("Citizen model requires a Skeleton3D.")
		return false
	if new_player == null:
		new_player = AnimationPlayer.new()
		new_player.name = "AnimationPlayer"
		instance.add_child(new_player)
	if is_instance_valid(visual):
		visual.free()
	for lod_model in _lod_models.values():
		if is_instance_valid(lod_model):
			lod_model.free()
	_lod_models.clear()
	if is_instance_valid(_billboard):
		_billboard.free()
		_billboard = null
		_animated_billboard = null
	visual = instance
	model_root.add_child(visual)
	rig = new_rig
	player = new_player
	modules.clear()
	_morph_values.clear()
	_slot_tints.clear()
	_slot_visibility.clear()
	sockets.clear()
	equipped.clear()
	_foot_lock.clear()
	_action_clip = &""
	_available.clear()
	_lod_models[0] = visual
	lod_level = 0
	_index_modules()
	_configure_physics()
	_build_sockets()
	_load_motion_metadata()
	if definition.animation_source_scene != null or definition.animation_source_glb != "" or not definition.animation_source_scenes.is_empty() or not definition.animation_source_glbs.is_empty():
		if not _load_shared_animations():
			push_warning("Optional shared animation source was rejected; using local clips.")
	_build_animation_tree()
	modifier = TinyCitizenPoseModifier.new()
	modifier.name = "CitizenIK"
	modifier.model_forward = Vector3.BACK if definition.model_forward_positive_z else Vector3.FORWARD
	rig.add_child(modifier)
	# GLB v2 may be imported without animations in LOD scenes. Root switches only at safe points.
	_register_lod(1, definition.lod1_scene)
	_register_lod(2, definition.lod2_scene)
	if definition.billboard_metadata_path != "":
		var animated = BillboardScript.new()
		animated.name = "AnimatedBillboardLOD3"
		animated.auto_advance = false
		model_root.add_child(animated)
		var pixels := definition.billboard_pixels_per_world_unit
		var metadata_file := FileAccess.open(definition.billboard_metadata_path, FileAccess.READ)
		if metadata_file != null:
			var metadata = JSON.parse_string(metadata_file.get_as_text())
			if metadata is Dictionary:
				pixels = float(metadata.get("pixels_per_world_unit", pixels))
		if animated.configure(definition.billboard_metadata_path, pixels):
			_billboard = animated
			_animated_billboard = animated
			_billboard.visible = false
		else:
			animated.free()
	if not is_instance_valid(_billboard) and definition.billboard_texture != null:
		_billboard = Sprite3D.new()
		_billboard.name = "BillboardLOD3"
		_billboard.texture = definition.billboard_texture
		_billboard.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		_billboard.pixel_size = definition.height / maxf(1.0, definition.billboard_texture.get_height())
		_billboard.position.y = definition.height * 0.5
		_billboard.visible = false
		model_root.add_child(_billboard)
	setup_complete.emit()
	return true

func _load_motion_metadata() -> void:
	_motion_meta = {}
	var path := definition.motion_manifest_path
	if path.is_empty():
		return
	if _motion_manifests.has(path):
		_motion_meta = _motion_manifests[path]
		return
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		push_warning("Motion manifest could not be opened: " + path)
		return
	var data: Variant = JSON.parse_string(file.get_as_text())
	if data is Dictionary and data.get("clips") is Dictionary:
		_motion_meta = data["clips"]
		_motion_manifests[path] = _motion_meta

func _packed_source(path: String) -> PackedScene:
	if path.begins_with("res://") and ResourceLoader.exists(path, "PackedScene"):
		return load(path)
	if _source_models.has(path):
		return _source_models[path]
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(path, state) != OK:
		return null
	var node := doc.generate_scene(state)
	if not node is Node3D:
		if is_instance_valid(node):
			node.free()
		return null
	var result := PackedScene.new()
	var err := result.pack(node)
	node.free()
	if err != OK:
		return null
	_source_models[path] = result
	return result

func _load_shared_animations() -> bool:
	var sources: Array[PackedScene] = []
	if definition.animation_source_scene != null:
		sources.append(definition.animation_source_scene)
	sources.append_array(definition.animation_source_scenes)
	var paths := definition.animation_source_glbs.duplicate()
	if not definition.animation_source_glb.is_empty():
		paths.append(definition.animation_source_glb)
	for source_path in paths:
		var packed := _packed_source(source_path)
		if packed != null:
			sources.append(packed)
	var seen := {}
	var success := 0
	for source_scene in sources:
		if source_scene == null or seen.has(source_scene.get_instance_id()):
			continue
		seen[source_scene.get_instance_id()] = true
		if add_shared_animations(source_scene):
			success += 1
		else:
			push_warning("Rejected shared animation source %s" % source_scene.resource_path)
	return success > 0

func add_shared_animations(source_scene: PackedScene, library_name: StringName = &"") -> bool:
	# Compatible rest hierarchy required: copy skeletal tracks only and remap their
	# NodePath to the target model's Skeleton3D, not to the source GLB root.
	var source := source_scene.instantiate()
	var source_rig := _find_first(source, &"Skeleton3D") as Skeleton3D
	var source_player := _find_first(source, &"AnimationPlayer") as AnimationPlayer
	if source_rig == null or source_player == null or not _matching_rig(source_rig):
		source.free()
		return false
	var source_root := source_player.get_node_or_null(source_player.root_node)
	var dest_root := player.get_node_or_null(player.root_node)
	if source_root == null or dest_root == null:
		source.free()
		return false
	var source_path := String(source_root.get_path_to(source_rig))
	var target_path := String(dest_root.get_path_to(rig))
	var cache_key := "%s:%s" % [source_scene.get_instance_id(), target_path]
	var entry: Dictionary = _retargeted_libraries.get(cache_key, {})
	var shared: AnimationLibrary
	if not entry.is_empty() and entry.get("source") == source_scene:
		shared = entry["library"]
	else:
		shared = AnimationLibrary.new()
		for fullname in source_player.get_animation_list():
			var clip_name := StringName(String(fullname).get_file().to_lower())
			if shared.has_animation(clip_name):
				continue
			var copied := source_player.get_animation(fullname).duplicate(true) as Animation
			for i in range(copied.get_track_count() - 1, -1, -1):
				var track := String(copied.track_get_path(i))
				if not track.begins_with(source_path + ":"):
					copied.remove_track(i)
					continue
				copied.track_set_path(i, NodePath(target_path + track.substr(source_path.length())))
			if copied.get_track_count() > 0:
				shared.add_animation(clip_name, copied)
		_retargeted_libraries[cache_key] = {"source": source_scene, "library": shared}
	source.free()
	if shared.get_animation_list().is_empty():
		return false
	if library_name == &"":
		var index := 0
		library_name = &"shared"
		while player.has_animation_library(library_name):
			if player.get_animation_library(library_name) == shared:
				return true
			index += 1
			library_name = StringName("shared_" + str(index))
	elif player.has_animation_library(library_name):
		player.remove_animation_library(library_name)
	player.add_animation_library(library_name, shared)
	return true

func _register_lod(level: int, scene: PackedScene) -> void:
	if scene == null:
		return
	var lod_model := scene.instantiate()
	if not lod_model is Node3D:
		lod_model.free()
		return
	var lod_rig := _find_first(lod_model, &"Skeleton3D") as Skeleton3D
	if lod_rig == null or not _matching_rig(lod_rig):
		lod_model.free()
		push_warning("Rejected incompatible LOD %s" % level)
		return
	# The source rig remains authoritative. Duplicate render-only LOD meshes onto it,
	# preserving the live wardrobe, equipment, and skeleton state.
	var container := Node3D.new()
	container.name = "LOD%sMeshes" % level
	rig.add_child(container)
	var meshes: Array = []
	_find_nodes(lod_model, &"MeshInstance3D", meshes)
	for mesh_node in meshes:
		var src := mesh_node as MeshInstance3D
		if src.skin == null:
			continue
		var mesh := _clone_mesh_to(src, lod_rig, container)
		mesh.visible = true
	lod_model.free()
	if container.get_child_count() == 0:
		container.free()
		return
	container.visible = false
	_lod_models[level] = container

func _matching_rig(other: Skeleton3D) -> bool:
	if rig == null or other.get_bone_count() != rig.get_bone_count():
		return false
	for index in rig.get_bone_count():
		var other_index := other.find_bone(rig.get_bone_name(index))
		if other_index < 0:
			return false
		if not rig.get_bone_rest(index).is_equal_approx(other.get_bone_rest(other_index)):
			return false
		var parent_idx := rig.get_bone_parent(index)
		var other_parent := other.get_bone_parent(other_index)
		if (parent_idx < 0) != (other_parent < 0):
			return false
		if parent_idx >= 0 and rig.get_bone_name(parent_idx) != other.get_bone_name(other_parent):
			return false
	return true

func _index_modules() -> void:
	var all_meshes: Array = []
	_find_nodes(visual, &"MeshInstance3D", all_meshes)
	for node in all_meshes:
		var mesh := node as MeshInstance3D
		var name_key := StringName(mesh.name.to_lower())
		modules[name_key] = mesh
		if mesh.get_meta("module", "") != "":
			modules[StringName(mesh.get_meta("module"))] = mesh

func _bone(candidates: Array) -> StringName:
	if rig != null:
		for candidate in candidates:
			if rig.find_bone(candidate) >= 0:
				return StringName(candidate)
	return &""

func _build_sockets() -> void:
	var candidates := {
		&"right_hand": ["socket_right_hand", "socket_hand_r", "tool", "hand_r", "hand.R"],
		&"left_hand": ["socket_left_hand", "socket_hand_l", "offhand", "hand_l", "hand.L"],
		&"head": ["socket_head", "headwear", "head"],
		&"back": ["socket_back", "upper_chest", "chest"],
		&"chest": ["socket_chest", "upper_chest", "chest"],
		&"waist": ["socket_waist", "belt", "pelvis"],
		&"hip_l": ["socket_hip_l", "pelvis"],
		&"hip_r": ["socket_hip_r", "pelvis"],
		&"shoulder_l": ["socket_shoulder_l", "clavicle_l", "upper_arm_l"],
		&"shoulder_r": ["socket_shoulder_r", "clavicle_r", "upper_arm_r"]
	}
	for slot in candidates:
		var bone := _bone(candidates[slot])
		if bone == &"":
			continue
		var attachment := BoneAttachment3D.new()
		attachment.name = "Socket_" + String(slot)
		rig.add_child(attachment)
		attachment.bone_name = bone
		var mount := Node3D.new()
		mount.name = "Mount"
		attachment.add_child(mount)
		if definition.socket_offsets.has(slot) and definition.socket_offsets[slot] is Transform3D:
			mount.transform = definition.socket_offsets[slot]
		sockets[slot] = mount

func equip(slot: StringName, item_scene: PackedScene) -> bool:
	if not sockets.has(slot):
		return false
	unequip(slot)
	if item_scene == null:
		return true
	var item := item_scene.instantiate()
	if not item is Node3D:
		item.free()
		return false
	sockets[slot].add_child(item)
	equipped[slot] = item
	if slot == &"right_hand":
		var grip := item.find_child("GripLeft", true, false) as Node3D
		if grip == null:
			grip = item.find_child("grip_left", true, false) as Node3D
		if grip != null:
			set_two_hand_grip(grip)
	return true

func equip_id(slot: StringName, item_id: StringName) -> bool:
	var item: Variant = definition.equipment_library.get(item_id)
	return item is PackedScene and equip(slot, item)

func unequip(slot: StringName) -> void:
	if equipped.has(slot):
		if is_instance_valid(equipped[slot]):
			equipped[slot].queue_free()
		equipped.erase(slot)
		if slot == &"right_hand":
			_grip_target = null

func get_socket(slot: StringName) -> Node3D:
	return sockets.get(slot) as Node3D

func set_module_visible(slot: StringName, value: bool) -> bool:
	if not modules.has(slot):
		return false
	_slot_visibility[slot] = value
	(modules[slot] as MeshInstance3D).set_meta("citizen_module_visible", value)
	_invalidate_baked_lods()
	return true

func _clone_mesh_to(source: MeshInstance3D, source_rig: Skeleton3D, destination: Node3D) -> MeshInstance3D:
	var clone := MeshInstance3D.new()
	clone.name = source.name
	clone.mesh = source.mesh
	clone.skin = source.skin.duplicate() as Skin if source.skin != null else null
	if clone.skin != null:
		# Some GLBs bind by index, others by name. Remap the indices to the authoritative rig.
		for bind in clone.skin.get_bind_count():
			var bone_name := clone.skin.get_bind_name(bind)
			if bone_name == &"":
				var original := clone.skin.get_bind_bone(bind)
				if original >= 0 and original < source_rig.get_bone_count():
					bone_name = source_rig.get_bone_name(original)
			if bone_name != &"":
				var target := rig.find_bone(bone_name)
				if target >= 0:
					clone.skin.set_bind_bone(bind, target)
					clone.skin.set_bind_name(bind, bone_name)
	destination.add_child(clone)
	clone.skeleton = clone.get_path_to(rig)
	# Imported skinned mesh transform is relative to the donor skeleton. Rebuild that same
	# relative transform under the destination parent, avoiding arbitrary donor root offsets.
	var local_to_rig := _local_transform_from(source_rig, source)
	clone.transform = _local_transform_from(rig, destination).affine_inverse() * local_to_rig
	clone.material_override = source.material_override
	for surface in source.mesh.get_surface_count() if source.mesh != null else 0:
		clone.set_surface_override_material(surface, source.get_surface_override_material(surface))
	return clone

func _local_transform_from(ancestor: Node3D, child: Node3D) -> Transform3D:
	# Works even on a donor instantiated outside the active SceneTree.
	var accumulated := Transform3D.IDENTITY
	var cursor: Node = child
	while is_instance_valid(cursor) and cursor != ancestor:
		if cursor is Node3D:
			accumulated = (cursor as Node3D).transform * accumulated
		cursor = cursor.get_parent()
	if cursor == ancestor:
		return accumulated
	# Sibling placement: compare transforms from their common GLB origin.
	var rig_acc := Transform3D.IDENTITY
	cursor = ancestor
	while cursor is Node3D:
		rig_acc = (cursor as Node3D).transform * rig_acc
		cursor = cursor.get_parent()
	return rig_acc.affine_inverse() * accumulated

func replace_module(slot: StringName, donor: PackedScene) -> bool:
	if donor == null:
		return false
	var source := donor.instantiate()
	var donor_rig := _find_first(source, &"Skeleton3D") as Skeleton3D
	if donor_rig == null or not _matching_rig(donor_rig):
		source.free()
		return false
	var meshes: Array = []
	_find_nodes(source, &"MeshInstance3D", meshes)
	var replacement: MeshInstance3D
	for node in meshes:
		if StringName(String(node.name).to_lower()) == slot or node.get_meta("module", "") == slot:
			replacement = node
			break
	if replacement == null or replacement.skin == null:
		source.free()
		return false
	var original: MeshInstance3D = modules.get(slot)
	var destination := original.get_parent() as Node3D if is_instance_valid(original) else rig
	# Install a new slot or replace only that module; the authoritative rig stays untouched.
	var new_mesh := _clone_mesh_to(replacement, donor_rig, destination)
	if is_instance_valid(original):
		original.free()
	new_mesh.name = replacement.name
	modules[slot] = new_mesh
	for morph in _morph_values:
		var index := new_mesh.find_blend_shape_by_name(morph)
		if index >= 0:
			new_mesh.set_blend_shape_value(index, _morph_values[morph])
	if _slot_visibility.has(slot):
		new_mesh.set_meta("citizen_module_visible", _slot_visibility[slot])
	if _slot_tints.has(slot):
		set_tint(slot, _slot_tints[slot])
	source.free()
	_invalidate_baked_lods()
	return true

func remove_module(slot: StringName) -> bool:
	if not modules.has(slot):
		return false
	var node: MeshInstance3D = modules[slot]
	modules.erase(slot)
	_slot_tints.erase(slot)
	_slot_visibility.erase(slot)
	node.free()
	_invalidate_baked_lods()
	return true

func _invalidate_baked_lods() -> void:
	# A pre-baked alternate mesh or atlas has the old appearance, not the new wardrobe.
	# Keep throttled master geometry until the caller supplies an updated LOD definition.
	for level in [1, 2]:
		if _lod_models.has(level):
			_lod_models[level].free()
			_lod_models.erase(level)
	if is_instance_valid(_billboard):
		_billboard.free()
		_billboard = null
		_animated_billboard = null
	set_lod(lod_level)

func set_tint(slot: StringName, color: Color) -> bool:
	if not modules.has(slot):
		return false
	var mesh := modules[slot] as MeshInstance3D
	if mesh.mesh == null:
		return false
	var changed := false
	if mesh.material_override is BaseMaterial3D:
		var material := mesh.material_override.duplicate() as BaseMaterial3D
		material.albedo_color = color
		mesh.material_override = material
		changed = true
	for surface in mesh.mesh.get_surface_count():
		var mat := mesh.get_active_material(surface)
		if mat is BaseMaterial3D:
			var override := mat.duplicate() as BaseMaterial3D
			override.albedo_color = color
			mesh.set_surface_override_material(surface, override)
			changed = true
	if changed:
		_slot_tints[slot] = color
		_invalidate_baked_lods()
	return changed

func set_morph(name_key: StringName, value: float) -> bool:
	var set_any := false
	for slot in modules:
		var mesh: MeshInstance3D = modules[slot]
		var index := mesh.find_blend_shape_by_name(name_key)
		if index >= 0:
			mesh.set_blend_shape_value(index, clampf(value, 0.0, 1.0))
			set_any = true
	if set_any:
		_morph_values[name_key] = clampf(value, 0.0, 1.0)
		_invalidate_baked_lods()
	return set_any

func _clip(name_key: StringName, fallback: StringName = &"idle") -> StringName:
	if _available.has(name_key):
		return _available[name_key]
	if _available.has(fallback):
		return _available[fallback]
	return StringName(player.get_animation_list()[0]) if player != null and not player.get_animation_list().is_empty() else &""

func _has_clip(name_key: StringName) -> bool:
	return _available.has(name_key)

func available_clips() -> PackedStringArray:
	var names := PackedStringArray()
	for key in _available:
		names.append(String(key))
	names.sort()
	return names

func _animation_node(clip_name: StringName, fallback: StringName = &"idle") -> AnimationNodeAnimation:
	var node := AnimationNodeAnimation.new()
	node.animation = _clip(clip_name, fallback)
	return node

func _filter(shot: AnimationNodeOneShot, parts: PackedStringArray) -> void:
	shot.filter_enabled = true
	var anim_root := player.get_node_or_null(player.root_node)
	if anim_root == null:
		return
	var skeleton_path := String(anim_root.get_path_to(rig))
	# Generate masks directly from actual bone paths; no per-NPC scanning of all
	# animation keyframes or clip tracks, even with 150+ clips shared by a population.
	for index in rig.get_bone_count():
		var bone := String(rig.get_bone_name(index))
		for part in parts:
			if bone.to_lower().begins_with(part):
				shot.set_filter_path(NodePath(skeleton_path + ":" + bone), true)
				break

func _named_blend_point(space: AnimationRootNode, node: AnimationRootNode, position: Variant, name_key: StringName) -> void:
	# Named blend points were added in later Godot 4 versions. Keep the 4.3 signature.
	for info in space.get_method_list():
		if info["name"] == "add_blend_point":
			if info["args"].size() >= 4:
				space.call("add_blend_point", node, position, -1, name_key)
			else:
				space.call("add_blend_point", node, position)
			return

func _build_animation_tree() -> void:
	if player.get_animation_list().is_empty():
		return
	if is_instance_valid(tree):
		tree.free()
		tree = null
	_available.clear()
	# Normalize loop flags in a shared copy, never mutate imported resources. Per-citizen
	# state remains in AnimationTree; NPCs reuse animation libraries when using PackedScene.
	for library_name in player.get_animation_library_list():
		var original := player.get_animation_library(library_name)
		if original.get_meta("citizen_normalized", false):
			continue
		# PackedScene instances share the original library resource; cache one immutable
		# normalized copy per original identity, not one huge copy per NPC.
		var library_id := original.get_instance_id()
		var entry: Dictionary = _shared_animation_libraries.get(library_id, {})
		var cloned: AnimationLibrary
		if not entry.is_empty() and entry.get("source") == original:
			cloned = entry["library"]
		else:
			cloned = original.duplicate(true) as AnimationLibrary
			cloned.set_meta("citizen_normalized", true)
			_shared_animation_libraries[library_id] = {"source": original, "library": cloned}
		player.remove_animation_library(library_name)
		player.add_animation_library(library_name, cloned)
	for full_name in player.get_animation_list():
		var canonical := String(full_name).get_file().to_lower()
		if not _available.has(StringName(canonical)) or not String(full_name).begins_with("shared"):
			_available[StringName(canonical)] = StringName(full_name)
		if canonical in ["idle","walk","run","jog","sprint","strafe_left","strafe_right","walk_brisk","walk_backward","walk_forward_left","walk_forward_right","walk_back_left","walk_back_right"]:
			player.get_animation(full_name).loop_mode = Animation.LOOP_LINEAR
	# A real directional blend tree plus a speed-only lane for simpler AI.
	var blend := AnimationNodeBlendTree.new()
	_locomotion = AnimationNodeBlendSpace2D.new()
	_locomotion.min_space = Vector2(-1.0, -1.0)
	_locomotion.max_space = Vector2(1.0, 1.0)
	_named_blend_point(_locomotion, _animation_node(&"idle"), Vector2.ZERO, &"idle")
	_named_blend_point(_locomotion, _animation_node(&"walk_brisk", &"walk"), Vector2(0, 0.5), &"walk")
	_named_blend_point(_locomotion, _animation_node(&"sprint", &"run"), Vector2(0, 1.0), &"run")
	_named_blend_point(_locomotion, _animation_node(&"walk_backward", &"walk"), Vector2(0, -1), &"back")
	_named_blend_point(_locomotion, _animation_node(&"strafe_left", &"walk"), Vector2(-1, 0), &"left")
	_named_blend_point(_locomotion, _animation_node(&"strafe_right", &"walk"), Vector2(1, 0), &"right")
	_named_blend_point(_locomotion, _animation_node(&"walk_forward_left", &"walk"), Vector2(-0.7, 0.7), &"forward_left")
	_named_blend_point(_locomotion, _animation_node(&"walk_forward_right", &"walk"), Vector2(0.7, 0.7), &"forward_right")
	_named_blend_point(_locomotion, _animation_node(&"walk_back_left", &"walk"), Vector2(-0.7, -0.7), &"back_left")
	_named_blend_point(_locomotion, _animation_node(&"walk_back_right", &"walk"), Vector2(0.7, -0.7), &"back_right")
	blend.add_node(&"Directional", _locomotion, Vector2(0, 0))
	_speed_blend = AnimationNodeBlendSpace1D.new()
	_speed_blend.min_space = 0
	_speed_blend.max_space = 1
	_named_blend_point(_speed_blend, _animation_node(&"idle"), 0.0, &"idle")
	_named_blend_point(_speed_blend, _animation_node(&"walk"), 0.5, &"walk")
	_named_blend_point(_speed_blend, _animation_node(&"run", &"walk"), 1.0, &"run")
	blend.add_node(&"Speed", _speed_blend, Vector2(0, 180))
	var selector := AnimationNodeBlend2.new()
	blend.add_node(&"DirectionalMode", selector, Vector2(240, 0))
	blend.connect_node(&"DirectionalMode", 0, &"Speed")
	blend.connect_node(&"DirectionalMode", 1, &"Directional")
	var gait_rate := AnimationNodeTimeScale.new()
	blend.add_node(&"StrideRate", gait_rate, Vector2(360, 0))
	blend.connect_node(&"StrideRate", 0, &"DirectionalMode")
	_action_node = _animation_node(&"talk")
	blend.add_node(&"UpperAction", _action_node, Vector2(240, 180))
	var upper := AnimationNodeOneShot.new()
	upper.fadein_time = 0.16
	upper.fadeout_time = 0.19
	_filter(upper, definition.mask_upper)
	blend.add_node(&"UpperShot", upper, Vector2(460, 0))
	blend.connect_node(&"UpperShot", 0, &"StrideRate")
	blend.connect_node(&"UpperShot", 1, &"UpperAction")
	_face_node = _animation_node(&"idle")
	blend.add_node(&"FaceAction", _face_node, Vector2(460, 180))
	var face := AnimationNodeOneShot.new()
	face.fadein_time = 0.1
	face.fadeout_time = 0.12
	_filter(face, definition.mask_face)
	blend.add_node(&"FaceShot", face, Vector2(690, 0))
	blend.connect_node(&"FaceShot", 0, &"UpperShot")
	blend.connect_node(&"FaceShot", 1, &"FaceAction")
	blend.connect_node(&"output", 0, &"FaceShot")
	var machine := AnimationNodeStateMachine.new()
	machine.add_node(&"Grounded", blend, Vector2(0, 0))
	_full_node = _animation_node(&"idle")
	_full_alternate = _animation_node(&"idle")
	machine.add_node(&"FullActionA", _full_node, Vector2(260, 0))
	machine.add_node(&"FullActionB", _full_alternate, Vector2(260, 180))
	for a in [&"Grounded", &"FullActionA", &"FullActionB"]:
		for b in [&"Grounded", &"FullActionA", &"FullActionB"]:
			if a == b:
				continue
			var transition := AnimationNodeStateMachineTransition.new()
			transition.xfade_time = 0.18
			machine.add_transition(a, b, transition)
	tree = AnimationTree.new()
	tree.name = "CitizenAnimationTree"
	player.get_parent().add_child(tree)
	tree.anim_player = tree.get_path_to(player)
	tree.root_node = player.root_node
	tree.tree_root = machine
	tree.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	player.stop()
	tree.active = true
	_state = tree.get("parameters/playback") as AnimationNodeStateMachinePlayback
	_state.start(&"Grounded")
	tree.set("parameters/Grounded/DirectionalMode/blend_amount", 1.0)
	tree.advance(0.0)

func refresh_animation_tree() -> void:
	# Call after replacing a shared source on a running citizen.
	cancel_action(false)
	_build_animation_tree()

func use_directional_locomotion(enabled: bool) -> void:
	if tree != null:
		tree.set("parameters/Grounded/DirectionalMode/blend_amount", 1.0 if enabled else 0.0)

func set_move(input_vector: Vector2, run: bool = false) -> void:
	_move = input_vector.limit_length(1.0)
	_run = run
	_nav_active = false
	if not input_vector.is_zero_approx():
		_turn_active = false

func move_to(target_world: Vector3, run: bool = false) -> void:
	_nav_target = target_world
	_nav_active = true
	_run = run
	navigation_agent.target_position = target_world

func stop_move() -> void:
	_nav_active = false
	_move = Vector2.ZERO

func set_look_target(target_world: Vector3, weight: float = 0.75) -> void:
	_manual_look = target_world
	_look_weight = clampf(weight, 0.0, 1.0)

func clear_look_target() -> void:
	_manual_look = null

func set_two_hand_grip(target: Node3D, weight: float = 1.0) -> void:
	_grip_target = target
	_grip_weight = clampf(weight, 0.0, 1.0)

func turn_to_direction(direction_world: Vector3) -> bool:
	var horizontal := Vector2(direction_world.x, direction_world.z)
	if horizontal.length_squared() < 0.001:
		return false
	stop_move()
	_turn_target = atan2(horizontal.x, horizontal.y) + (0.0 if definition.model_forward_positive_z else PI)
	var difference := angle_difference(model_root.rotation.y, _turn_target)
	_turn_active = true
	var degrees := absf(rad_to_deg(difference))
	var suffix := "180" if degrees > 135.0 else "90" if degrees > 65.0 else "45"
	var direction := "right" if difference > 0 else "left"
	var clip := StringName("turn_" + direction + "_" + suffix)
	if _has_clip(clip):
		play_action(clip)
	return true

func play_action(clip_name: StringName, upper_only: bool = false, loop: bool = false) -> bool:
	if tree == null or not _has_clip(clip_name):
		return false
	if _action_clip == clip_name and _action_upper == upper_only and _action_loop == loop and loop:
		return true
	cancel_action(false)
	_action_clip = clip_name
	_action_upper = upper_only
	_action_loop = loop
	var resolved := _clip(clip_name)
	_remaining = player.get_animation(resolved).length
	_action_duration = maxf(_remaining, 0.001)
	_load_action_events(clip_name)
	_dispatch_events(0.0)
	if upper_only:
		_state.travel(&"Grounded")
		_action_node.animation = resolved
		tree.set(_action_path, AnimationNodeOneShot.ONE_SHOT_REQUEST_FIRE)
	else:
		# Alternate slots support crossfades between distinct full-body actions and
		# restart the target animation rather than reusing the previous playhead.
		_full_state_name = &"FullActionB" if _state.get_current_node() == &"FullActionA" else &"FullActionA"
		var target_node := _full_alternate if _full_state_name == &"FullActionB" else _full_node
		target_node.animation = resolved
		_state.travel(_full_state_name)
	return true

func play_root_motion_action(clip_name: StringName, loop: bool = false) -> bool:
	# Root variants can be explicitly authored or exported as <clip>_root. Avoid
	# treating in-place animation bob as trajectory: only explicit root variants qualify.
	var resolved_name := StringName(String(clip_name) + "_root") if not String(clip_name).ends_with("_root") else clip_name
	if not _has_clip(resolved_name):
		return false
	var anim := player.get_animation(_clip(resolved_name))
	var motion_track := NodePath()
	for index in anim.get_track_count():
		var track := anim.track_get_path(index)
		if String(track).ends_with(":root") and anim.track_get_type(index) == Animation.TYPE_POSITION_3D:
			motion_track = track
			break
	if motion_track.is_empty():
		return false
	if not play_action(resolved_name, false, loop):
		return false
	tree.root_motion_track = motion_track
	root_motion_enabled = true
	_root_pending = Vector3.ZERO
	_root_yaw_pending = 0.0
	return true

func consume_root_motion() -> Vector3:
	var pending := _root_pending
	_root_pending = Vector3.ZERO
	return pending

func _load_action_events(clip_name: StringName) -> void:
	_active_events.clear()
	_event_cursor = 0
	var name_key := String(clip_name).trim_suffix("_root")
	var data: Dictionary = _motion_meta.get(name_key, {})
	for event in data.get("events", []):
		if event is Array and event.size() >= 2:
			_active_events.append([StringName(event[0]), clampf(float(event[1]), 0, 1)])
	if data.has("hit") and not _active_events.any(func(event): return event[0] == &"hit"):
		_active_events.append([&"hit", clampf(float(data["hit"]), 0, 1)])
	var emit_window: Variant = data.get("emit")
	if emit_window is Array and emit_window.size() >= 3:
		_active_events.append([StringName(String(emit_window[2]) + "_start"), clampf(float(emit_window[0]), 0, 1)])
		_active_events.append([StringName(String(emit_window[2]) + "_end"), clampf(float(emit_window[1]), 0, 1)])
	_active_events.sort_custom(func(a, b): return a[1] < b[1])

func _dispatch_events(progress: float) -> void:
	while _event_cursor < _active_events.size() and _active_events[_event_cursor][1] <= clampf(progress, 0.0, 1.0):
		var event: Array = _active_events[_event_cursor]
		animation_event.emit(_action_clip, event[0], event[1])
		_event_cursor += 1

func _repeat_action() -> void:
	if _action_clip == &"":
		return
	_remaining = player.get_animation(_clip(_action_clip)).length
	_event_cursor = 0
	_dispatch_events(0.0)
	if _action_upper:
		tree.set(_action_path, AnimationNodeOneShot.ONE_SHOT_REQUEST_FIRE)
	else:
		_state.start(_full_state_name, true)

func change_profession(role: StringName, occupation: StringName = &"") -> StringName:
	current_profession = role
	var role_clips := {&"peasant": &"dig", &"farmer": &"harvest", &"rancher": &"feed_animals",
		&"fisherman": &"fish", &"fisher": &"fish", &"miner": &"mine", &"lumberjack": &"chop",
		&"builder": &"hammer", &"blacksmith": &"hammer", &"carpenter": &"saw", &"tailor": &"sew",
		&"chef": &"cook", &"merchant": &"carry", &"innkeeper": &"sweep", &"healer": &"heal",
		&"alchemist": &"brew_potion", &"mage": &"cast", &"scholar": &"read", &"guard": &"patrol",
		&"knight": &"attack", &"archer": &"shoot", &"bard": &"play_lute", &"king": &"talk",
		&"queen": &"talk", &"noble": &"talk", &"undead": &"walk"}
	var choice := occupation if occupation != &"" else StringName(definition.profession_clips.get(role, role_clips.get(role, definition.occupation_clip)))
	current_occupation = choice if _has_clip(choice) else definition.occupation_clip
	if not _has_clip(current_occupation):
		current_occupation = &"idle"
	return current_occupation

func apply_appearance(profile: TinyCitizenAppearance) -> Dictionary:
	# Fail each incompatible module gracefully; successful changes don't destroy the rig.
	var result := {"updated": [], "rejected": []}
	if profile == null:
		return result
	change_profession(profile.profession, profile.occupation_clip)
	for slot in profile.module_scenes:
		var resource: Variant = profile.module_scenes[slot]
		var ok := resource is PackedScene and replace_module(slot, resource)
		result["updated" if ok else "rejected"].append("module:" + String(slot))
	for morph in profile.morphs:
		var ok := set_morph(morph, float(profile.morphs[morph]))
		result["updated" if ok else "rejected"].append("morph:" + String(morph))
	for slot in profile.tints:
		var ok := profile.tints[slot] is Color and set_tint(slot, profile.tints[slot])
		result["updated" if ok else "rejected"].append("tint:" + String(slot))
	for slot in profile.module_visibility:
		var ok := set_module_visible(slot, bool(profile.module_visibility[slot]))
		result["updated" if ok else "rejected"].append("visibility:" + String(slot))
	for slot in profile.equipment:
		var resource: Variant = profile.equipment[slot]
		var ok := resource is PackedScene and equip(slot, resource)
		result["updated" if ok else "rejected"].append("equipment:" + String(slot))
	return result

func work(loop: bool = true, upper_only: bool = false) -> bool:
	var role_clip := current_occupation if current_occupation != &"" else definition.occupation_clip
	return play_action(role_clip, upper_only, loop)

func play_expression(clip_name: StringName) -> bool:
	if tree == null or not _has_clip(clip_name):
		return false
	_express_clip = clip_name
	_express_remaining = player.get_animation(_clip(clip_name)).length
	_face_node.animation = _clip(clip_name)
	tree.set(_face_path, AnimationNodeOneShot.ONE_SHOT_REQUEST_FIRE)
	return true

func cancel_action(emit_finish: bool = true, preserve_root_delta: bool = false) -> void:
	if _action_clip == &"":
		return
	var previous := _action_clip
	_action_clip = &""
	_remaining = 0
	_action_loop = false
	root_motion_enabled = false
	if not preserve_root_delta:
		_root_pending = Vector3.ZERO
		_root_yaw_pending = 0.0
	if tree != null:
		tree.root_motion_track = NodePath()
		tree.set(_action_path, AnimationNodeOneShot.ONE_SHOT_REQUEST_ABORT)
		_state.travel(&"Grounded")
	if emit_finish:
		action_finished.emit(previous)

func current_action() -> StringName:
	return _action_clip

func set_blink(weight: float) -> void:
	# Negative weight restores procedural blinking. Positive weights may drive facial morphs
	# or eye-bone squash via the post-animation modifier on compatible rigs.
	_manual_blink = clampf(weight, -1.0, 1.0)

func _update_blink(delta: float) -> void:
	if modifier == null:
		return
	if _manual_blink >= 0:
		modifier.blink_weight = _manual_blink
		return
	if not procedural_blinking or lod_level >= 2 or _action_clip in [&"sleep", &"die"] or _express_clip in [&"face_sleeping", &"face_blink", &"face_winking"]:
		modifier.blink_weight = 0.0
		return
	if _blink_phase >= 0.0:
		_blink_phase += delta / 0.17
		if _blink_phase >= 1.0:
			_blink_phase = -1.0
			_blink_until = _blink_rng.randf_range(2.0, 5.0)
			modifier.blink_weight = 0.0
		else:
			modifier.blink_weight = sin(_blink_phase * PI)
	else:
		_blink_until -= delta
		if _blink_until <= 0.0:
			_blink_phase = 0.0

func set_lod(level: int) -> void:
	var requested := clampi(level, 0, 3)
	var previous := lod_level
	lod_level = requested
	# Do not render two bodies. If a lower authored mesh isn't available, use the master rig
	# and keep the animation throttling active rather than inventing triangle reductions.
	var actual := 0
	if requested == 3 and is_instance_valid(_billboard):
		actual = 3
	elif requested >= 2 and _lod_models.has(2):
		actual = 2
	elif requested >= 1 and _lod_models.has(1):
		actual = 1
	for slot in modules:
		var mesh: MeshInstance3D = modules[slot]
		mesh.visible = actual == 0 and mesh.get_meta("citizen_module_visible", true)
	for lod in [1, 2]:
		if _lod_models.has(lod):
			(_lod_models[lod] as Node3D).visible = actual == lod
	if is_instance_valid(_billboard):
		_billboard.visible = actual == 3
	for slot in sockets:
		(sockets[slot] as Node3D).visible = actual != 3
	if modifier != null:
		modifier.enabled = requested < 2
	if previous != requested:
		# Stable per-citizen phase avoids synchronized 30/15/6 Hz updates across crowds.
		var interval: float = [0.0, 1.0 / 30.0, 1.0 / 15.0, 1.0 / 6.0][requested]
		_anim_accum = interval * float(posmod(appearance_seed * 7919, 997)) / 997.0
		lod_changed.emit(requested)

func _update_lod(delta: float) -> void:
	if not auto_lod:
		return
	_lod_timer += delta
	if _lod_timer < 0.24:
		return
	_lod_timer = 0.0
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	var distance := global_position.distance_to(camera.global_position)
	var thresholds := definition.lod_distances
	var target := 3 if distance > thresholds.z else 2 if distance > thresholds.y else 1 if distance > thresholds.x else 0
	# Two meter hysteresis keeps NPCs from flickering around distance boundaries.
	if target > lod_level:
		if distance < thresholds[mini(target-1, 2)] + 1.0:
			return
	elif target < lod_level:
		if distance > thresholds[mini(lod_level-1, 2)] - 1.0:
			return
	set_lod(target)

func _update_navigation() -> Vector2:
	if not _nav_active:
		return _move
	if global_position.distance_to(_nav_target) <= navigation_agent.target_desired_distance:
		_nav_active = false
		arrived.emit()
		_move = Vector2.ZERO
		return Vector2.ZERO
	var next := _nav_target
	var navigation_map := navigation_agent.get_navigation_map()
	if use_navigation and navigation_map.is_valid() and NavigationServer3D.map_get_iteration_id(navigation_map) > 0 and not NavigationServer3D.map_get_regions(navigation_map).is_empty():
		next = navigation_agent.get_next_path_position()
		if navigation_agent.get_current_navigation_path().is_empty():
			_nav_active = false
			_move = Vector2.ZERO
			navigation_failed.emit(_nav_target)
			return Vector2.ZERO
	var offset := next - global_position
	return Vector2(offset.x, offset.z).normalized()

func _physics_process(delta: float) -> void:
	if not active_controller:
		return
	var input_vector := _update_navigation()
	# Full-body work/action overrides locomotion and can finish before new AI orders.
	if _action_clip != &"" and not _action_upper:
		input_vector = Vector2.ZERO
	var speed_target := (definition.run_speed if _run else definition.walk_speed) * input_vector.length()
	_speed = move_toward(_speed, speed_target, (definition.acceleration if speed_target > _speed else definition.deceleration) * delta)
	if _turn_active:
		model_root.rotation.y = lerp_angle(model_root.rotation.y, _turn_target, minf(1.0, definition.turn_speed * delta))
		if absf(angle_difference(model_root.rotation.y, _turn_target)) < 0.015:
			_turn_active = false
	if input_vector.length_squared() > 0.0001:
		if _movement_direction.is_zero_approx():
			_movement_direction = input_vector.normalized()
		else:
			_movement_direction = _movement_direction.lerp(input_vector.normalized(), minf(1.0, 9.0 * delta)).normalized()
		var heading := atan2(input_vector.x, input_vector.y)
		if not definition.model_forward_positive_z:
			heading += PI
		_last_heading = heading
		model_root.rotation.y = lerp_angle(model_root.rotation.y, heading, minf(1.0, definition.turn_speed * delta))
	var movement := _movement_direction * _speed
	if _speed < 0.001:
		_movement_direction = Vector2.ZERO
	velocity.x = movement.x
	velocity.z = movement.y
	if root_motion_enabled or not _root_pending.is_zero_approx():
		var local_motion := consume_root_motion()
		var motion := model_root.global_basis * local_motion
		velocity.x = motion.x / maxf(delta, 0.0001)
		velocity.z = motion.z / maxf(delta, 0.0001)
		model_root.rotation.y += _root_yaw_pending
		_root_yaw_pending = 0.0
	if not is_on_floor():
		velocity.y -= definition.gravity * delta
	else:
		velocity.y = -0.01
	move_and_slide()
	var blend_speed := clampf(_speed / maxf(0.001, definition.run_speed), 0, 1)
	# Move-relative blend coordinates. A facing turn smoothly settles into forward motion.
	var local_direction := model_root.global_basis.inverse() * Vector3(_movement_direction.x, 0, _movement_direction.y)
	if not definition.model_forward_positive_z:
		local_direction *= -1.0
	_move_local = _move_local.lerp(Vector2(local_direction.x, local_direction.z) * blend_speed, minf(1.0, 9.0 * delta))
	if tree != null:
		tree.set("parameters/Grounded/Directional/blend_position", _move_local)
		tree.set("parameters/Grounded/Speed/blend_position", blend_speed)
		var preferred := "sprint" if _run and _has_clip(&"sprint") else "run" if _run else "walk_brisk" if _has_clip(&"walk_brisk") else "walk"
		var meta: Dictionary = _motion_meta.get(preferred, {})
		var nominal := float(meta.get("speed", meta.get("nominal_speed", definition.run_speed if _run else definition.walk_speed)))
		var gait_rate := 1.0 if _speed < 0.08 else clampf(_speed / maxf(0.1, nominal), 0.55, 1.6)
		tree.set("parameters/Grounded/StrideRate/scale", gait_rate)
	_update_lod(delta)
	advance_animation(delta)
	_update_blink(delta)
	if modifier != null:
		var lean_target := _move_local * 0.075 if procedural_leaning else Vector2.ZERO
		modifier.body_lean = modifier.body_lean.lerp(lean_target, minf(1.0, delta * 5.0))
	_update_ik()

func _update_animated_billboard(delta: float) -> void:
	if not is_instance_valid(_animated_billboard) or not _animated_billboard.visible:
		return
	var billboard_node = _animated_billboard
	var camera := get_viewport().get_camera_3d()
	var view := Vector3.BACK
	if camera != null:
		view = model_root.global_basis.inverse() * (camera.global_position - global_position)
	if not definition.model_forward_positive_z:
		view *= -1
	var degrees := rad_to_deg(atan2(view.x, view.z))
	var dirs := ["front", "front_right", "right", "rear_right", "rear", "rear_left", "left", "front_left"]
	var nearest := posmod(roundi(degrees / 45.0), 8)
	var desired_clip := String(_action_clip) if _action_clip != &"" else ("run" if _run and _speed > 0.2 else "walk" if _speed > 0.2 else "idle")
	# Match the nearest direction available, then a matching idle, then existing first group.
	for clip in [desired_clip, "idle"]:
		var accepted := false
		for offset in [0, 1, -1, 2, -2, 3, -3, 4]:
			var direction: String = dirs[posmod(nearest + offset, 8)]
			if billboard_node.atlas_groups.has(clip + "|" + direction):
				if billboard_node.clip_id != clip or billboard_node.direction_id != direction:
					billboard_node.play_clip(clip, direction)
				accepted = true
				break
		if accepted:
			break
	billboard_node.advance_animation(delta)

func advance_animation(delta: float) -> void:
	_update_animated_billboard(delta)
	if tree == null or not tree.active:
		return
	_anim_accum += delta
	var interval := [0.0, 1.0 / 30.0, 1.0 / 15.0, 1.0 / 6.0][lod_level] as float
	if _anim_accum >= interval or root_motion_enabled:
		tree.advance(_anim_accum * animation_speed)
		if root_motion_enabled:
			_root_pending += tree.get_root_motion_position()
			_root_yaw_pending += tree.get_root_motion_rotation().get_euler().y
		_anim_accum = 0.0
	# Timers use real time even when animation evaluation is throttled.
	if _action_clip != &"":
		_remaining -= delta * animation_speed
		_dispatch_events(1.0 - _remaining / _action_duration)
		if _remaining <= 0:
			if _action_loop:
				_repeat_action()
			else:
				cancel_action(true, true)
	if _express_clip != &"":
		_express_remaining -= delta * animation_speed
		if _express_remaining <= 0.0:
			_express_clip = &""
			tree.set(_face_path, AnimationNodeOneShot.ONE_SHOT_REQUEST_ABORT)

func _update_ik() -> void:
	if modifier == null or rig == null or not modifier.enabled:
		return
	modifier.gaze_target = _manual_look
	modifier.gaze_weight = _look_weight
	# The offhand target is a child of the primary hand equipment (e.g. GripLeft).
	if is_instance_valid(_grip_target):
		var shoulder := _bone(["upper_arm_l", "upper_arm.L"])
		var elbow := _bone(["forearm_l", "forearm.L"])
		var wrist := _bone(["hand_l", "hand.L"])
		if shoulder != &"" and elbow != &"" and wrist != &"":
			var pole := rig.global_position + model_root.global_basis * Vector3(-0.8, 0.9, 0.45)
			modifier.set_limb(&"offhand", shoulder, elbow, wrist, _grip_target.global_position, pole, _grip_weight)
	else:
		modifier.clear_limb(&"offhand")
	if not enable_foot_ik or not is_on_floor() or _action_clip in [&"jump", &"sleep", &"die", &"climb", &"swim", &"sit"]:
		modifier.clear_limb(&"foot_l")
		modifier.clear_limb(&"foot_r")
		_foot_lock.clear()
		return
	var space := get_world_3d().direct_space_state
	for side in ["l", "r"]:
		var thigh := _bone(["thigh_" + side, "thigh." + side.to_upper()])
		var shin := _bone(["shin_" + side, "shin." + side.to_upper()])
		var foot := _bone(["foot_" + side, "foot." + side.to_upper()])
		var key := StringName("foot_" + side)
		if thigh == &"" or shin == &"" or foot == &"":
			continue
		var foot_position := rig.to_global(rig.get_bone_global_pose(rig.find_bone(foot)).origin)
		var query := PhysicsRayQueryParameters3D.create(foot_position + Vector3.UP * 0.23, foot_position - Vector3.UP * 0.32, collision_ground_mask, [get_rid()])
		var ground := space.intersect_ray(query)
		if ground.is_empty():
			modifier.clear_limb(key)
			_foot_lock.erase(key)
			continue
		var desired: Vector3 = ground.position + Vector3.UP * definition.foot_sole_offset
		var difference := foot_position.y - desired.y
		if difference > 0.12:
			modifier.clear_limb(key)
			_foot_lock.erase(key)
			continue
		# Lock only during apparent contact; release for a raised step or excessive reach.
		var anchor: Vector3 = _foot_lock.get(key, desired)
		if anchor.distance_to(desired) > 0.18:
			anchor = desired
		_foot_lock[key] = anchor
		var pole := foot_position + model_root.global_basis * Vector3(0, 0.3, 0.6 if definition.model_forward_positive_z else -0.6)
		modifier.set_limb(key, thigh, shin, foot, anchor, pole, clampf(1.0 - difference / 0.12, 0.0, 0.9))
		modifier.set_foot_normal(key, ground.normal)
