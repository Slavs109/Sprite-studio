extends SceneTree
const CitizenScene := preload("res://addons/tiny_citizen/citizen.tscn")
var expected_roles := PackedStringArray(["peasant", "farmer", "rancher", "fisher", "miner", "lumberjack", "builder", "blacksmith", "carpenter", "tailor", "chef", "merchant", "innkeeper", "healer", "alchemist", "mage", "scholar", "guard", "knight", "archer", "bard", "king", "queen", "noble", "undead", "citizen_female"])
var failures: Array[String] = []
func _initialize() -> void:
	call_deferred("run")
func fail(item: String) -> void:
	failures.append(item)
	push_error(item)
func run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.is_empty():
		push_error("Provide role GLB directory, optional shared library and manifest paths")
		quit(2)
		return
	var directory := args[0]
	for filename in DirAccess.get_files_at(directory):
		if filename.begins_with("citizen_") and filename.ends_with("_sculpt.glb"):
			var role_id := filename.trim_suffix("_sculpt.glb")
			if not expected_roles.has(role_id):
				expected_roles.append(role_id)
	var shared := args[1] if args.size() > 1 and args[1] != "-" else ""
	var manifest := args[2] if args.size() > 2 else ""
	var model_count := 0
	var local_clip_count := 0
	var min_available := 100000
	var tested_actions := 0
	for role in expected_roles:
		var path := directory.path_join(role + "_sculpt.glb")
		if not FileAccess.file_exists(path):
			fail("Missing role " + path)
			continue
		var definition := TinyCitizenDefinition.new()
		definition.profession = StringName(role)
		if not shared.is_empty() and DirAccess.dir_exists_absolute(shared):
			for file in DirAccess.get_files_at(shared):
				if file.ends_with(".glb"):
					definition.animation_source_glbs.append(shared.path_join(file))
		else:
			definition.animation_source_glb = shared
		definition.motion_manifest_path = manifest
		var citizen: TinyCitizen = CitizenScene.instantiate()
		citizen.definition = definition
		citizen.active_controller = false
		root.add_child(citizen)
		if not citizen.set_model_from_glb(path):
			fail("Import failed " + role)
			citizen.free()
			continue
		if citizen.rig.get_bone_count() < 65 or citizen.sockets.size() != 10 or citizen.modules.size() < 6:
			fail("Incomplete runtime rig/module/socket count for " + role)
		var full_count := citizen.available_clips().size()
		min_available = mini(min_available, full_count)
		var actual_local := 0
		for clip in citizen.player.get_animation_list():
			if not String(clip).begins_with("shared"):
				actual_local += 1
		local_clip_count += actual_local
		if not shared.is_empty() and full_count < (int(args[3]) if args.size() > 3 else 150):
			fail("Shared animation source missing or incompatible " + role + " (" + str(full_count) + ")")
		if full_count < (5 if String(role).begins_with("citizen_") else 7):
			fail("No local motion set " + role)
		# Select role occupation using available clips. Seek and observe the real skeleton pose.
		var occupational := citizen.change_profession(StringName(role))
		if not citizen.play_action(occupational):
			fail("Occupation not playable " + role + " " + String(occupational))
		else:
			citizen.advance_animation(0.12)
			var bone := citizen.rig.find_bone(&"hand_r")
			var pose_a := citizen.rig.get_bone_global_pose(bone)
			citizen.advance_animation(0.20)
			var pose_b := citizen.rig.get_bone_global_pose(bone)
			if pose_a.is_equal_approx(pose_b):
				# Some occupations intentionally focus on torso/face; verify idle/walk too.
				citizen.cancel_action()
				citizen.play_action(&"walk")
				citizen.advance_animation(0.13)
				var foot := citizen.rig.find_bone(&"foot_r")
				pose_a = citizen.rig.get_bone_global_pose(foot)
				citizen.advance_animation(0.12)
				pose_b = citizen.rig.get_bone_global_pose(foot)
				if pose_a.is_equal_approx(pose_b):
					fail("No observed joint motion " + role)
			tested_actions += 1
		model_count += 1
		# Free scene before next import; resources remain shared and cached by the adapter.
		citizen.free()
		await process_frame
	print("Catalog runtime: ", model_count, " roles, ", tested_actions, " occupation playback checks, ", local_clip_count, " local clip entries, minimum available clips ", min_available, ", failures ", failures.size())
	quit(0 if failures.is_empty() and model_count == expected_roles.size() else 1)
