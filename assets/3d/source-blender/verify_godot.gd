extends SceneTree
# Run from an isolated Godot project with the GLBs at res://models/.
const CLIPS = ["idle", "walk", "run", "carry", "dig", "hoe", "hammer", "chop", "mine", "saw", "water", "plant", "harvest", "cook", "fish", "eat", "drink", "sleep", "sit", "talk", "wave", "dance", "cheer", "hurt", "attack", "block", "shoot", "cast", "climb", "jump", "sweep", "read", "kneel", "sad", "hug", "ready", "crouch", "die", "work", "interact", "emote"]
func _initialize():
	call_deferred("check")
func descendants(node: Node, kind: String) -> Array:
	var result = []
	if node.is_class(kind):
		result.append(node)
	for child in node.get_children():
		result.append_array(descendants(child, kind))
	return result
func fail(message: String):
	push_error(message)
	quit(1)
func check():
	var paths = DirAccess.get_files_at("res://models")
	var tested = 0
	var clips_tested = 0
	for path in paths:
		if not path.ends_with(".glb"): continue
		var packed = load("res://models/" + path)
		if not packed is PackedScene:
			fail("Not imported: " + path); return
		var character = packed.instantiate()
		root.add_child(character)
		var skeletons = descendants(character, "Skeleton3D")
		var players = descendants(character, "AnimationPlayer")
		if skeletons.size() != 1 or players.size() != 1:
			fail("No unique rig/animation player: " + path); return
		var skeleton: Skeleton3D = skeletons[0]
		var player: AnimationPlayer = players[0]
		if skeleton.get_bone_count() != 43:
			fail("Wrong joint count: " + path); return
		for clip in CLIPS:
			if not player.has_animation(clip):
				fail("Missing " + clip + " in " + path + ": " + str(player.get_animation_list())); return
			player.play(clip)
			player.seek(0.0, true)
			var before = []
			for i in skeleton.get_bone_count():
				before.append(skeleton.get_bone_pose(i))
			var moving = false
			var length = player.get_animation(clip).length
			for frac in [0.2, 0.43, 0.68]:
				player.seek(length * frac, true)
				for i in skeleton.get_bone_count():
					if not skeleton.get_bone_pose(i).is_equal_approx(before[i]):
						moving = true
			if not moving:
				fail("No skeleton motion: " + path + "/" + clip); return
			clips_tested += 1
		character.free()
		tested += 1
	if tested != 45 or clips_tested != 1845:
		fail("Unexpected coverage " + str(tested) + " " + str(clips_tested)); return
	print("Godot verified ", tested, " imported models and ", clips_tested, " animated skeleton clips.")
	quit(0)
