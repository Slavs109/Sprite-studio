extends SceneTree
## Walking crowds of 25/100/250/500. Headless = CPU animation + movement only; with a display it also
## counts draw calls and triangles. Writes documentation/benchmark_<mode>.json.
func _init() -> void:
	run.call_deferred()

func run() -> void:
	var headless := DisplayServer.get_name() == "headless"
	var cam := Camera3D.new()
	root.add_child(cam)
	cam.position = Vector3(0, 14, 24)
	cam.look_at(Vector3.ZERO)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-45, -35, 0)
	root.add_child(sun)
	var jobs := CitizenData.professions().keys()
	var rows := []
	for throttle in [false, true]:
		for count in ([25, 100, 250, 500] if headless else [25, 100]):
			var crowd := []
			var mem_before := OS.get_static_memory_usage()
			var start := Time.get_ticks_msec()
			var side := int(ceil(sqrt(count)))
			for i in count:
				var c := Citizen.new()
				c.profession = jobs[i % jobs.size()]
				root.add_child(c)
				c.position = Vector3((i % side - side / 2.0) * 1.2, 0, (i / side - side / 2.0) * 1.2)
				c.set_physics_process(false)
				if throttle:
					c.lod_camera = cam
				c.velocity = Vector3(0, 0, 0.9)
				crowd.append(c)
			var spawn_ms := Time.get_ticks_msec() - start
			await process_frame
			for i in (10 if headless else 3):
				for c in crowd: c.animate(1.0 / 30.0)
				await process_frame
			var anim_us := 0
			var frame_start := Time.get_ticks_usec()
			var frames := 60 if headless else 3
			for i in frames:
				var t := Time.get_ticks_usec()
				for c in crowd: c.animate(1.0 / 30.0)
				anim_us += Time.get_ticks_usec() - t
				await process_frame
			var row := {"citizens": count, "distance_throttle": throttle, "spawn_ms": spawn_ms,
				"static_memory_mb": snappedf((OS.get_static_memory_usage() - mem_before) / 1048576.0, 0.1)}
			if headless:
				row["animate_ms_per_frame"] = snappedf(anim_us / 1000.0 / frames, 0.01)
				row["cpu_frame_ms"] = snappedf((Time.get_ticks_usec() - frame_start) / 1000.0 / frames, 0.01)
			else:
				row["draw_calls"] = Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
				row["primitives"] = Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)
				row["video_memory_mb"] = snappedf(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0, 0.1)
			rows.append(row)
			print(row)
			for c in crowd: c.free()
	var out := {"mode": "headless_cpu" if headless else "software_render_counts", "cpu": OS.get_processor_name(),
		"cores": OS.get_processor_count(), "engine": Engine.get_version_info().string,
		"note": "Cloud container, not an Android device. No phone performance is implied.", "results": rows}
	FileAccess.open("res://documentation/benchmark_%s.json" % ("cpu" if headless else "render"), FileAccess.WRITE).store_string(JSON.stringify(out, "  "))
	quit()
