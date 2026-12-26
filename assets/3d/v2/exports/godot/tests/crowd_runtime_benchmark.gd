extends SceneTree
## Actual CPU animation/runtime microbenchmark; headless intentionally excludes rendering.
## Run each size in a separate process to keep resource and memory measurements independent.
const CitizenScene := preload("res://addons/tiny_citizen/citizen.tscn")
func _initialize() -> void:
	call_deferred("run")
func rss_kib() -> int:
	if not FileAccess.file_exists("/proc/self/status"):
		return -1
	var status := FileAccess.get_file_as_string("/proc/self/status")
	for line in status.split("\n"):
		if line.begins_with("VmRSS:"):
			return int(line.get_slice(":", 1).strip_edges().get_slice(" ", 0).strip_edges())
	return -1
func run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() < 1:
		push_error("Provide GLB [population=25] [frames=60]")
		quit(2)
		return
	var count := int(args[1]) if args.size() > 1 else 25
	var frames := int(args[2]) if args.size() > 2 else 60
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(args[0], state) != OK:
		quit(1)
		return
	var node := doc.generate_scene(state)
	var model := PackedScene.new()
	model.pack(node)
	node.free()
	var definition := TinyCitizenDefinition.new()
	definition.character_scene = model
	var baseline := rss_kib()
	var create_start := Time.get_ticks_usec()
	var citizens: Array[TinyCitizen] = []
	for index in count:
		var citizen: TinyCitizen = CitizenScene.instantiate()
		citizen.definition = definition
		citizen.active_controller = false
		citizen.auto_lod = false
		citizen.appearance_seed = index + 1
		root.add_child(citizen)
		if citizen.tree == null:
			push_error("Failed crowd citizen")
			quit(1)
			return
		citizen.position = Vector3(index % 25 * 2.0, 0, index / 25 * 2.0)
		citizen.tree.set("parameters/Grounded/Directional/blend_position", Vector2(0, 0.5))
		citizens.append(citizen)
	var create_ms := (Time.get_ticks_usec() - create_start) / 1000.0
	var reports := []
	for mixed in [false, true]:
		for index in count:
			citizens[index].set_lod(index % 4 if mixed else 0)
		for prewarm in 4:
			for citizen in citizens:
				citizen.advance_animation(1.0 / 60.0)
		var samples: Array[float] = []
		for frame in frames:
			var begin := Time.get_ticks_usec()
			for citizen in citizens:
				citizen.advance_animation(1.0 / 60.0)
			samples.append((Time.get_ticks_usec() - begin) / 1000.0)
		samples.sort()
		var mean := 0.0
		for sample in samples:
			mean += sample / samples.size()
		reports.append({"mode": "mixed_lod" if mixed else "lod0", "mean_ms": mean, "p50_ms": samples[samples.size()/2], "p95_ms": samples[mini(samples.size()-1, int(samples.size()*0.95))], "peak_ms": samples.back(), "rss_kib": rss_kib()})
	print(JSON.stringify({"engine":Engine.get_version_info()["string"],"headless":true,"population":count,"frames_each":frames,"joints":citizens[0].rig.get_bone_count(),"clip_count":citizens[0].available_clips().size(),"creation_ms":create_ms,"baseline_rss_kib":baseline,"reports":reports,"scope":"CPU AnimationTree.advance only with shared PackedScene; no rendering, nav, or actual Android device"}, "  "))
	for citizen in citizens:
		citizen.free()
	quit(0)
