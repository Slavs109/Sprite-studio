extends SceneTree
# Headless animation update benchmark. No display driver or GPU rendering.
# Each citizen is a real imported scene, with its original skinned meshes,
# AnimationPlayer and Skeleton3D. Mesh and animation resources can be shared.
# Timing measures explicit AnimationPlayer.advance + forced bone transform update,
# not a rendered frame, game loop, AI/navigation, or Android FPS.
const DEFAULT_COUNTS: Array[int] = [25,100,250,500]
var packed: PackedScene
var packed_lods: Array = []
var result: Dictionary = {}
var wanted_counts: Array[int] = DEFAULT_COUNTS.duplicate()
var measured_frames := 80
var warmup_frames := 16
var delta_seconds := 1.0/60.0
var mode := "both"
var output_path := "user://benchmark_results.json"
var billboard_metadata := ""
var billboard_prototype: Sprite3D
const Billboard=preload("res://citizen_billboard.gd")

func descendants(node: Node, class_name_: String) -> Array:
	var found := []
	if node.is_class(class_name_):
		found.append(node)
	for c in node.get_children():
		found.append_array(descendants(c,class_name_))
	return found

func rss_kib() -> int:
	# Actual current process resident memory on Linux; -1 on platforms without procfs.
	if not FileAccess.file_exists("/proc/self/status"):
		return -1
	var f := FileAccess.open("/proc/self/status", FileAccess.READ)
	if f == null:
		return -1
	for line in f.get_as_text().split("\n"):
		if line.begins_with("VmRSS:"):
			var fields := line.split(" ",false)
			return int(fields[1])
	return -1

func hwm_kib() -> int:
	if not FileAccess.file_exists("/proc/self/status"):
		return -1
	var f := FileAccess.open("/proc/self/status",FileAccess.READ)
	if f == null:
		return -1
	for line in f.get_as_text().split("\n"):
		if line.begins_with("VmHWM:"):
			var fields := line.split(" ",false)
			return int(fields[1])
	return -1

func pctl(sorted: Array, percentile: float) -> float:
	if sorted.is_empty():
		return 0.
	var j := clampi(int(ceil(float(sorted.size())*percentile))-1,0,sorted.size()-1)
	return float(sorted[j])

func fatal(message: String):
	push_error(message)
	quit(1)

func _initialize():
	call_deferred("run")

func run():
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--frames="):
			measured_frames = int(arg.trim_prefix("--frames="))
		elif arg.begins_with("--warmup="):
			warmup_frames = int(arg.trim_prefix("--warmup="))
		elif arg.begins_with("--counts="):
			wanted_counts = []
			for item in arg.trim_prefix("--counts=").split(","):
				wanted_counts.append(int(item))
		elif arg.begins_with("--output="):
			output_path = arg.trim_prefix("--output=")
		elif arg.begins_with("--mode="):
			mode = arg.trim_prefix("--mode=")
		elif arg.begins_with("--billboard="):
			billboard_metadata=arg.trim_prefix("--billboard=")
		elif arg.begins_with("--fps="):
			delta_seconds = 1.0/float(arg.trim_prefix("--fps="))
	if measured_frames < 10 or warmup_frames < 2 or wanted_counts.is_empty() or mode not in ["both","full","throttled","billboard_mix","all"]:
		fatal("Invalid benchmark arguments");return
	packed = load("res://models/citizen.glb")
	if packed == null:
		fatal("Import real GLB to res://models/citizen.glb first");return
	packed_lods = [packed]
	for n in range(1,3):
		var pth := "res://models/citizen_lod%d.glb" % n
		packed_lods.append(load(pth) if ResourceLoader.exists(pth) else packed)
	if mode in ["billboard_mix","all"]:
		if billboard_metadata.is_empty():
			fatal("Billboard mode needs --billboard=actual_lod3.json");return
		billboard_prototype=Billboard.new()
		root.add_child(billboard_prototype)
		billboard_prototype.auto_advance=false
		if not billboard_prototype.configure(billboard_metadata):
			fatal("Failed to load real LOD3 atlas");return
		billboard_prototype.visible=false
	result = {
		"schema": 1, "scope": "headless CPU animation update + skeleton transform computation, not rendered FPS",
		"warning": "No GPU render, no Android/mobile inference, no physics/AI/navigation/game logic. Memory is whole-process resident usage on Linux, not Android RSS. Animation sampling explicitly forced.",
		"godot_version": Engine.get_version_info(), "os": OS.get_name(),
		"logical_cpus": OS.get_processor_count(),"processor_name":OS.get_processor_name(),
		"rendering_driver": DisplayServer.get_name(),"warmup_frames":warmup_frames,
		"measured_frames":measured_frames,"simulated_step_s":delta_seconds,
		"lod_glbs": {"lod1":packed_lods[1] != packed,"lod2":packed_lods[2] != packed},
		"measurements": []
	}
	for amount in wanted_counts:
		if amount <= 0:
			fatal("Count must be positive");return
		if mode in ["both","full","all"]:
			var full: Dictionary = await population(amount,false,false)
			if full.is_empty():return
			result["measurements"].append(full)
		if mode in ["both","throttled","all"]:
			var throttled: Dictionary = await population(amount,true,false)
			if throttled.is_empty():return
			result["measurements"].append(throttled)
		if mode in ["billboard_mix","all"]:
			var mixed:Dictionary=await population(amount,true,true)
			if mixed.is_empty():return
			result["measurements"].append(mixed)
	var file := FileAccess.open(output_path, FileAccess.WRITE)
	if file == null:
		fatal("Cannot write benchmark result to "+output_path);return
	file.store_string(JSON.stringify(result,"  "))
	file.close()
	print("BENCHMARK_PASS ",output_path)
	quit(0)

func population(amount: int, throttled: bool, mixed:bool):
	var before_rss := rss_kib()
	var before_static := Performance.get_monitor(Performance.MEMORY_STATIC)
	var scene_root := Node3D.new()
	scene_root.name = "Population"
	root.add_child(scene_root)
	var actors: Array = []
	var build_start := Time.get_ticks_usec()
	var bone_total := 0
	var counts := [0,0,0,0]
	var clip_names := {}
	var motion_checksum := 0.0
	for i in range(amount):
		# Full baseline uses LOD0 for every actor. Staggered variant uses
		# approximately 25% LOD0 every step, 25% LOD1 every two, 50% LOD2 every four.
		var tier := (i%4 if mixed else (0 if i % 4 == 0 else (1 if i % 4 == 1 else 2))) if throttled else 0
		var cadence := (1 << tier) if throttled else 1
		if tier==3:
			# All distant sprites share one atlas resource and frame metadata,
			# just as the runtime should. Actually update Sprite3D frame regions.
			var sprite=Billboard.new()
			scene_root.add_child(sprite)
			sprite.position=Vector3(float(i%25)*2.,0,float(i/25)*2.)
			sprite.auto_advance=false
			sprite.atlas_pages=billboard_prototype.atlas_pages
			sprite.atlas_groups=billboard_prototype.atlas_groups
			sprite.configured=true
			sprite.region_enabled=true
			sprite.billboard=BaseMaterial3D.BILLBOARD_ENABLED
			sprite.pixel_size=billboard_prototype.pixel_size
			sprite.loop=billboard_prototype.loop
			var group:String=sprite.atlas_groups.keys()[i%sprite.atlas_groups.size()]
			var parts:=group.split("|")
			sprite.play_clip(parts[0],parts[1])
			actors.append({"sprite":sprite,"interval":cadence,"phase":int(counts[3])%cadence,"dt":0.})
			counts[3]+=1
			continue
		var inst: Node3D = packed_lods[tier].instantiate()
		inst.position = Vector3(float(i%25)*2.0,0,float(i/25)*2.0)
		scene_root.add_child(inst)
		var skeletons := descendants(inst,"Skeleton3D")
		var players := descendants(inst,"AnimationPlayer")
		if skeletons.size() != 1 or players.size() != 1:
			fatal("Expected one skeleton and AnimationPlayer per actor");return {}
		var skeleton: Skeleton3D = skeletons[0]
		var player: AnimationPlayer = players[0]
		player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
		var choices := []
		for c in ["walk","run","idle","carry","attack","dig","talk","harvest","locomotion_walk_forward","walk_forward"]:
			if player.has_animation(c):choices.append(c)
		if choices.is_empty():
			for c in player.get_animation_list():
				if c != "RESET": choices.append(c)
		if choices.is_empty():
			fatal("No animation clips in loaded GLB");return {}
		var clip: String = choices[i%choices.size()]
		var length := player.get_animation(clip).length
		# External code wraps clips deterministically; not dependent on GLB loop metadata.
		player.play(clip)
		player.seek(float(i%31)/31.0*length,true)
		player.advance(0.0)
		skeleton.force_update_all_bone_transforms()
		bone_total += skeleton.get_bone_count()
		var phase := int(counts[tier]) % cadence
		counts[tier] += 1
		clip_names[clip] = clip_names.get(clip,0)+1
		actors.append({"player":player,"skeleton":skeleton,"interval":cadence,"length":length,"clip":clip,
			"phase":phase,"dt":0.0})
	# A real event-loop tick settles scene instantiation; measured workload below
	# is manual and does not rely on engine idle processing cadence.
	await process_frame
	var build_ms := (Time.get_ticks_usec()-build_start)/1000.0
	var after_rss := rss_kib()
	var after_static := Performance.get_monitor(Performance.MEMORY_STATIC)
	var timing: Array = []
	var updates := 0
	for step in range(warmup_frames + measured_frames):
		var start := Time.get_ticks_usec()
		for actor in actors:
			var dt: float = actor["dt"]+delta_seconds
			actor["dt"] = dt
			if (step+int(actor["phase"])) % int(actor["interval"]) != 0:
				continue
			if actor.has("sprite"):
				var sprite=actor["sprite"]
				sprite.advance_animation(dt)
				motion_checksum+=sprite.region_rect.position.x
				actor["dt"]=0.
				if step>=warmup_frames:updates+=1
				continue
			var player: AnimationPlayer = actor["player"]
			var skeleton: Skeleton3D = actor["skeleton"]
			var length: float = actor["length"]
			if player.current_animation_position+dt >= length:
				player.play(actor["clip"])
				player.seek(fmod(player.current_animation_position+dt,length),true)
			else:
				player.advance(dt)
			skeleton.force_update_all_bone_transforms()
			# Access computed pose; make sure measured work really produced pose matrices.
			var b := skeleton.get_bone_global_pose(skeleton.get_bone_count()-1)
			motion_checksum += b.origin.x + b.basis.y.z
			actor["dt"] = 0.0
			if step >= warmup_frames: updates += 1
		var ms := (Time.get_ticks_usec()-start)/1000.0
		if step >= warmup_frames:timing.append(ms)
	var after_workload_rss := rss_kib()
	timing.sort()
	var sum_ms := 0.0
	for x in timing:sum_ms+=x
	var measurement := {
		"count":amount, "mode":"staggered_1_2_4_billboard_8" if mixed else ("staggered_1_2_4" if throttled else "all_actors_every_step"),
		"lod_instance_counts":counts, "unique_clip_names":clip_names, "bones_total":bone_total,
		"instantiation_ms_including_one_process_tick":build_ms, "mean_update_ms":sum_ms/timing.size(),
		"median_update_ms":pctl(timing,.5),"p95_update_ms":pctl(timing,.95),"p99_update_ms":pctl(timing,.99),
		"min_update_ms":timing[0],"max_update_ms":timing[-1], "number_of_updates":updates,
		"updates_per_step":updates/float(measured_frames),
		"rss_kib_before_instances":before_rss,"rss_kib_after_instances":after_rss,
		"rss_kib_after_workload":after_workload_rss,"rss_kib_high_water_mark_process":hwm_kib(),
		"engine_static_bytes_before":before_static,"engine_static_bytes_after":after_static,
		"sampled_pose_checksum":motion_checksum
	}
	print("BENCH ",JSON.stringify(measurement))
	scene_root.free()
	actors.clear()
	await process_frame
	return measurement
