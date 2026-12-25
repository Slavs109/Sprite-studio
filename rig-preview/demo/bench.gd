extends Node
## Measures the library on the machine it runs on and writes RIG_BENCH lines to the log; then shows everything once.
## In a build with the feature "bench", or:  godot --path rig-preview -- --bench
const Library := preload("res://addons/sprite_rigs/library.gd")
var demo: Control

func _ready() -> void:
	await get_tree().create_timer(2.0).timeout
	print("RIG_BENCH device %s, %s, %s" % [OS.get_model_name(), OS.get_processor_name(), RenderingServer.get_video_adapter_name()])
	for n in [0, 12, 30, 60, 120]:
		demo.stage.set_crowd(n)
		await get_tree().create_timer(1.0).timeout
		var times := []
		var t0 := Time.get_ticks_usec()
		var last := t0
		while times.size() < 240 and last - t0 < 6000000:
			await get_tree().process_frame
			var now := Time.get_ticks_usec()
			times.append(now - last)
			last = now
		times.sort()
		var draws := RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
		var pose := 0.0
		for lod in 3:
			for r in demo.stage.crowd:
				r.figure.lod = lod
			var t := Time.get_ticks_usec()
			for i in 12:
				for r in demo.stage.crowd:
					r.figure.advance(1.0 / 60.0)
			pose = (Time.get_ticks_usec() - t) / 12000.0
			if n > 0:
				print("RIG_BENCH figures %d detail %d pose_ms %.2f each_us %.0f" % [n, lod, pose, pose * 1000.0 / n])
		for r in demo.stage.crowd:
			r.figure.lod = 0
		print("RIG_BENCH figures %d fps %.1f median_ms %.1f p95_ms %.1f draw_calls %d" % [maxi(n, 1), times.size() * 1e6 / (last - t0), times[times.size() / 2] / 1000.0, times[int(times.size() * 0.95)] / 1000.0, draws])
	print("RIG_BENCH memory_mb %.0f texture_mb %.0f" % [OS.get_static_memory_usage() / 1048576.0, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576.0])
	demo.stage.set_crowd(0)
	var all: Array = Library.data["humans"]["figures"].keys() + Library.catalog["animals"].keys()
	for i in all.size():
		demo.choose(all[i])
		var clips: Array = Library.catalog["animals"][all[i]]["clips"] if demo.stage.rig.is_animal() else Library.clips["humans"].keys()
		demo.act(clips[(i * 5 + 1) % clips.size()])
		print("RIG_SHOW %s %s" % [all[i], demo.doing])
		await get_tree().create_timer(0.7).timeout
	demo.choose("villager")
	demo.stage.show_modular("knight")
	demo.open("Test")
	print("RIG_BENCH done")
	if not OS.has_feature("android"):
		get_tree().quit()
