extends SceneTree
## Controlled camera comparison of the actual LOD component: identical angle,
## orthographic size, lighting and asset pose, with only camera distance changed.
const DistanceLod = preload("res://distance_lod.gd")

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var stage := Node3D.new()
	root.add_child(stage)
	var world := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("637078")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("b9c2c8")
	env.ambient_light_energy = 0.60
	world.environment = env
	stage.add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-37, -45, 0)
	sun.light_color = Color("ffe0b8")
	sun.light_energy = 0.95
	sun.shadow_enabled = true
	stage.add_child(sun)
	var camera := Camera3D.new()
	stage.add_child(camera)
	camera.current = true
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.far = 100.0
	var direction := Vector3(0.36, 0.20, 1.0).normalized()
	for family in ["Farmhouse", "Mature-Oak"]:
		var asset := DistanceLod.new()
		stage.add_child(asset)
		var close_scene := load("res://lod/" + family + "-close.glb") as PackedScene
		var standard_scene := load("res://lod/" + family + "-standard.glb") as PackedScene
		if not asset.configure(close_scene, standard_scene, 12.0, 18.0):
			push_error("LOD preview could not configure " + family)
			quit(1)
			return
		camera.size = 10.0 if family == "Farmhouse" else 9.0
		var target := Vector3(0, 2.9, 0)
		for pair in [[8.0, DistanceLod.Tier.CLOSE, "close"], [26.0, DistanceLod.Tier.STANDARD, "standard"]]:
			camera.position = target + direction * float(pair[0])
			camera.look_at(target)
			for frame in range(8):
				await process_frame
			await RenderingServer.frame_post_draw
			if asset.current_tier() != pair[1] or asset.visible_tier_count() != 1:
				push_error("LOD preview failed automatic camera tier: " + family)
				quit(1)
				return
			var path: String = "res://lod-switch-" + family + "-" + str(pair[2]) + ".png"
			var image := root.get_texture().get_image()
			if image == null or image.save_png(path) != OK:
				push_error("LOD preview failed capture: " + path)
				quit(1)
				return
			print("LOD CAPTURE ", family, " ", pair[2], " tris=", Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME), " calls=", Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
		asset.free()
	stage.queue_free()
	for frame in range(5):
		await process_frame
	quit(0)
