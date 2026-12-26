extends SceneTree
const Scene = preload("res://addons/tiny_citizen/citizen.tscn")
var failures: Array[String] = []
var checks := 0
func _initialize() -> void:
	call_deferred("run")
func assert_that(condition: bool, name: String) -> void:
	checks += 1
	if not condition:
		failures.append(name)
		push_error("FAIL: " + name)
func pack_model(path: String) -> PackedScene:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(path, state) != OK:
		return null
	var scene := doc.generate_scene(state)
	var packed := PackedScene.new()
	var result := packed.pack(scene)
	scene.free()
	return packed if result == OK else null
func find_player(node: Node) -> AnimationPlayer:
	if node is AnimationPlayer:
		return node
	for child in node.get_children():
		var found := find_player(child)
		if found != null:
			return found
	return null

func has_mesh_named(node: Node, wanted: StringName) -> bool:
	if node is MeshInstance3D and StringName(String(node.name).to_lower()) == wanted:
		return true
	for child in node.get_children():
		if has_mesh_named(child, wanted):
			return true
	return false

func test_source(path: String) -> PackedScene:
	var base := pack_model(path)
	var model := base.instantiate()
	var player := find_player(model)
	var source_anim := player.get_animation(&"walk")
	var library := AnimationLibrary.new()
	library.add_animation(&"shared_only", source_anim.duplicate(true))
	var root_clip := source_anim.duplicate(true) as Animation
	var found_root := false
	var root_path := NodePath()
	for track in root_clip.get_track_count():
		var path_string := String(root_clip.track_get_path(track))
		if root_path.is_empty() and path_string.ends_with(":pelvis"):
			root_path = NodePath(path_string.get_slice(":", 0) + ":root")
	for track in root_clip.get_track_count():
		if String(root_clip.track_get_path(track)).ends_with(":root") and root_clip.track_get_type(track) == Animation.TYPE_POSITION_3D:
			found_root = true
			var count := root_clip.track_get_key_count(track)
			for i in count:
				var position: Vector3 = root_clip.track_get_key_value(track, i)
				position.z += root_clip.track_get_key_time(track, i) * 0.75
				root_clip.track_set_key_value(track, i, position)
	if not found_root and not root_path.is_empty():
		var track := root_clip.add_track(Animation.TYPE_POSITION_3D)
		root_clip.track_set_path(track, root_path)
		root_clip.position_track_insert_key(track, 0.0, Vector3.ZERO)
		root_clip.position_track_insert_key(track, root_clip.length, Vector3(0, 0, root_clip.length * 0.75))
	library.add_animation(&"walk_root", root_clip)
	player.add_animation_library(&"test_shared", library)
	var result := PackedScene.new()
	result.pack(model)
	model.free()
	return result

func world_bone(citizen: TinyCitizen, name: StringName) -> Vector3:
	return citizen.rig.to_global(citizen.rig.get_bone_global_pose(citizen.rig.find_bone(name)).origin)
func run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() < 1:
		push_error("Provide a GLB path with --.")
		quit(2)
		return
	var citizen: TinyCitizen = Scene.instantiate()
	var definition := TinyCitizenDefinition.new()
	var manifest := ProjectSettings.globalize_path("res://../../animations/motion_manifest.json")
	if FileAccess.file_exists(manifest):
		definition.motion_manifest_path = manifest
	citizen.definition = definition
	root.add_child(citizen)
	citizen.active_controller = false
	citizen.auto_lod = false
	assert_that(citizen.set_model_from_glb(args[0]), "GLB import")
	if citizen.rig == null or citizen.tree == null:
		quit(1)
		return
	assert_that(citizen.rig.get_bone_count() >= 40, "runtime rig imported")
	var min_clips := int(args[2]) if args.size() >= 3 else 38
	assert_that(citizen.available_clips().size() >= min_clips, "animation library discovered")
	var gesture := &"wave" if citizen.available_clips().has("wave") else &"talk"
	assert_that(citizen.tree.tree_root is AnimationNodeStateMachine, "state machine built")
	assert_that(citizen.get_socket(&"right_hand") != null, "right-hand socket")
	assert_that(citizen.get_socket(&"left_hand") != null, "left-hand socket")
	assert_that(citizen.sockets.size() == 10, "all equipment sockets")
	assert_that(not citizen.play_action(&"not_a_real_clip"), "unknown action rejected")
	assert_that(citizen.play_action(gesture), "full-body action")
	for i in 10:
		citizen.advance_animation(0.025)
		await process_frame
	var hand_a := world_bone(citizen, &"hand_r")
	for i in 10:
		citizen.advance_animation(0.025)
		await process_frame
	var hand_b := world_bone(citizen, &"hand_r")
	assert_that(hand_a.distance_to(hand_b) > 0.003, "animation tree drives real hand skeleton")
	assert_that(citizen.play_action(&"talk", true), "masked upper-body action")
	citizen.tree.set("parameters/Grounded/Directional/blend_position", Vector2(0, 0.75))
	for i in 20:
		citizen.advance_animation(0.05)
		await process_frame
	var foot_a := world_bone(citizen, &"foot_l")
	for i in 4:
		citizen.advance_animation(0.04)
		await process_frame
	assert_that(foot_a.distance_to(world_bone(citizen, &"foot_l")) > 0.002, "locomotion still moves during upper-body overlay")
	citizen.cancel_action()
	assert_that(citizen.current_action() == &"", "action cancellation")
	assert_that(citizen.play_expression(&"idle"), "face animation layer accepts clip")
	if not citizen._motion_meta.is_empty() and citizen.available_clips().has("harvest"):
		var events := []
		citizen.animation_event.connect(func(clip, name_key, time): events.append([clip, name_key, time]))
		citizen.play_action(&"harvest")
		for i in 60:
			citizen.advance_animation(0.04)
		var hits := events.filter(func(event): return event[0] == &"harvest" and event[1] == &"hit")
		assert_that(hits.size() == 1 and absf(hits[0][2] - 0.5) < 0.01, "authored harvest event marker emitted exactly once")
	# Equipment scene can be independent geometry, with transform retained by attachment.
	var equipment := MeshInstance3D.new()
	equipment.mesh = SphereMesh.new()
	equipment.name = "GripTest"
	var item := PackedScene.new()
	item.pack(equipment)
	equipment.free()
	assert_that(citizen.equip(&"right_hand", item), "equipment mounted")
	var mounted: Node3D = citizen.equipped[&"right_hand"]
	assert_that(mounted.get_parent() == citizen.get_socket(&"right_hand"), "equipment actual parent")
	var mount_position := mounted.global_position
	citizen.play_action(gesture)
	for i in 14:
		citizen.advance_animation(0.05)
		await process_frame
	assert_that(mount_position.distance_to(mounted.global_position) > 0.001, "equipment follows animated hand bone")
	citizen.unequip(&"right_hand")
	assert_that(not citizen.equipped.has(&"right_hand"), "equipment removed")
	assert_that(citizen.set_module_visible(&"hair", false), "modular hair visibility")
	assert_that(not (citizen.modules[&"hair"] as MeshInstance3D).visible, "hair hidden")
	citizen.set_module_visible(&"hair", true)
	var garment := &"outfit" if citizen.modules.has(&"outfit") else &"vest"
	assert_that(citizen.set_tint(garment, Color(0.8, 0.3, 0.5)), "wardrobe tint")
	if args.size() >= 2 and args[1] != "-":
		var donor := pack_model(args[1])
		assert_that(donor != null, "donor scene packed")
		if donor != null:
			var original_rig := citizen.rig
			assert_that(citizen.replace_module(garment, donor), "same-rig modular outfit swapped")
			assert_that(citizen.rig == original_rig, "wardrobe keeps original rig state")
			var test_donor := donor.instantiate()
			if not citizen.modules.has(&"headwear") and has_mesh_named(test_donor, &"headwear"):
				assert_that(citizen.replace_module(&"headwear", donor), "new hat module can be added")
				assert_that(citizen.modules.has(&"headwear"), "new module indexed")
				assert_that(citizen.remove_module(&"headwear"), "added module removable")
			test_donor.free()
	# Verify library sharing and remapping with a synthetic unique source clip.
	var source := test_source(args[0])
	assert_that(citizen.add_shared_animations(source), "compatible source rig shares animation library")
	citizen.refresh_animation_tree()
	assert_that(citizen.available_clips().has("shared_only"), "source-only motion is available")
	assert_that(citizen.play_action(&"shared_only"), "shared motion plays")
	for i in 4:
		citizen.advance_animation(0.06)
		await process_frame
	assert_that(citizen.play_root_motion_action(&"walk"), "explicit root trajectory accepted")
	var moved := Vector3.ZERO
	for i in 12:
		citizen.advance_animation(0.04)
		await process_frame
		moved += citizen.consume_root_motion()
	assert_that(absf(moved.z) > 0.02, "root motion extraction accumulates authored trajectory")
	citizen.cancel_action()
	assert_that(not citizen.root_motion_enabled, "root motion stopped after cancel")
	# IK solve actually moves wrist toward reachable target. Test in same skeleton, no fake pose.
	citizen.cancel_action()
	citizen.tree.advance(0.1)
	var old_wrist := world_bone(citizen, &"hand_l")
	var shoulder := world_bone(citizen, &"upper_arm_l")
	var target := shoulder.lerp(old_wrist, 0.65) + Vector3(0.0, 0.04, 0.10)
	var before_dist := old_wrist.distance_to(target)
	assert_that(citizen.modifier.solve_two_bone(citizen.rig, &"upper_arm_l", &"forearm_l", &"hand_l", target, shoulder + Vector3(-1, 0, 0.5), 1.0), "two bone solver")
	var after_dist := world_bone(citizen,&"hand_l").distance_to(target)
	assert_that(after_dist < before_dist and after_dist < 0.03, "hand IK reaches target")
	# Procedural eye squash and slope orientation operate on real skeleton joints.
	var eye := citizen.rig.find_bone(&"eye_l")
	if eye >= 0:
		var old_scale := citizen.rig.get_bone_pose_scale(eye)
		citizen.modifier.blink_weight = 1.0
		citizen.modifier._process_modification()
		assert_that(citizen.rig.get_bone_pose_scale(eye).y < old_scale.y * 0.3, "procedural blink deforms the eye")
		citizen.rig.set_bone_pose_scale(eye, old_scale)
		citizen.modifier.blink_weight = 0.0
	var foot_idx := citizen.rig.find_bone(&"foot_l")
	var old_foot_pose := citizen.rig.get_bone_global_pose(foot_idx)
	citizen.modifier.orient_foot(citizen.rig, &"foot_l", Vector3(0.0, 0.9, 0.3).normalized(), 1.0)
	assert_that(not citizen.rig.get_bone_global_pose(foot_idx).basis.is_equal_approx(old_foot_pose.basis), "foot normal adjusts foot rotation on slope")
	# Adapt every available mesh morph by its shared name; v1 may have no morphs.
	var has_morph := false
	for mesh_node in citizen.modules.values():
		if mesh_node.find_blend_shape_by_name(&"Body_Stocky") >= 0:
			has_morph = true
	if has_morph:
		assert_that(citizen.set_morph(&"Body_Stocky", 0.65), "shared body/garment morph applied")
		for mesh_node in citizen.modules.values():
			var index: int = mesh_node.find_blend_shape_by_name(&"Body_Stocky")
			if index >= 0:
				assert_that(is_equal_approx(mesh_node.get_blend_shape_value(index), 0.65), "morph value synchronized on " + String(mesh_node.name))
	for level in 4:
		citizen.set_lod(level)
		assert_that(citizen.lod_level == level, "LOD selection " + str(level))
		citizen.advance_animation(0.25)
	assert_that(not citizen.modifier.enabled, "far LOD disables procedural IK")
	citizen.set_lod(0)
	assert_that(citizen.modifier.enabled, "close LOD enables procedural IK")
	assert_that(citizen.get_socket(&"right_hand").get_parent() is BoneAttachment3D, "native bone attachment")
	citizen.queue_free()
	await process_frame
	print("Citizen runtime test: %d of %d checks passed" % [checks - failures.size(), checks])
	for failure in failures:
		print("FAILED " + failure)
	quit(0 if failures.is_empty() else 1)
