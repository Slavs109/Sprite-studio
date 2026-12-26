extends SceneTree
const CitizenScene := preload("res://addons/tiny_citizen/citizen.tscn")
func _initialize(): call_deferred("run")
func run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() < 3:
		push_error("Pass model, minimum merged clips, and one or more category GLBs")
		quit(2)
		return
	var definition := TinyCitizenDefinition.new()
	for i in range(2,args.size()):
		definition.animation_source_glbs.append(args[i])
	var citizen: TinyCitizen = CitizenScene.instantiate()
	citizen.definition = definition
	citizen.active_controller = false
	root.add_child(citizen)
	if not citizen.set_model_from_glb(args[0]):
		quit(1)
		return
	var clips := citizen.available_clips()
	var libraries := citizen.player.get_animation_library_list()
	print("Merged ", clips.size(), " clips; library names ", libraries)
	if clips.size() < int(args[1]) or libraries.size() < args.size() - 1:
		push_error("Category merge did not provide expected library coverage")
		quit(1)
		return
	if String(citizen._clip(&"walk")).begins_with("shared"):
		push_error("Local role clip was overwritten")
		quit(1)
		return
	var played := 0
	for clip in ["sprint","walk_backward","sleep","read","dance","face_happy","mine","cast"]:
		if clips.has(clip):
			if not citizen.play_action(StringName(clip)):
				push_error("Unable to play shared " + clip)
				quit(1)
				return
			citizen.advance_animation(0.15)
			citizen.advance_animation(0.2)
			citizen.cancel_action()
			played += 1
	if clips.has("walk_root"):
		if not citizen.play_root_motion_action(&"walk"):
			push_error("Actual root clip failed acceptance")
			quit(1)
			return
		for _i in 10:
			citizen.advance_animation(0.04)
		var motion := citizen.consume_root_motion()
		print("Actual root-motion delta: ", motion)
		if motion.length() <= 0.01:
			push_error("No actual extracted trajectory")
			quit(1)
			return
	print("Shared category playback checks: ",played,"; local walk retained")
	quit(0)
