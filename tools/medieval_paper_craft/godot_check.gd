extends SceneTree
## Loads every resource of the pack inside a real project and checks it against manifest.json. PACK says where it is,
## CAPTURE (optional) is a picture to save: all drawings, and one frame of every action.
var bad := 0

func check(ok: bool, what: String):
	if not ok:
		bad += 1
		printerr("FAILED ", what)

func _init():
	start()

func start():
	var base := OS.get_environment("PACK")
	var manifest: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(base + "/manifest.json"))
	var stage := Node2D.new()
	var paper := ColorRect.new()
	paper.color = Color(0.43, 0.62, 0.42)
	paper.size = Vector2(1920, 1500)
	stage.add_child(paper)
	root.size = Vector2i(1920, 1500)
	root.add_child(stage)
	var at := Vector2(10, 10)
	var row := 0.0
	var clips := 0
	for a in manifest.assets:
		var tile = load(base + "/" + a.godot)
		check(tile is AtlasTexture and tile.atlas != null, a.name + " texture")
		if not tile is AtlasTexture: continue
		check(tile.get_size() == Vector2(a.size[0], a.size[1]), a.name + " size")
		var seen: Image = tile.get_image()
		var own: Image = load(base + "/" + a.file).get_image()
		check(seen.get_data() == own.get_data(), a.name + " differs from its own file")
		if at.x + a.size[0] * 0.8 > 1910: at = Vector2(10, at.y + row + 6); row = 0
		var s := Sprite2D.new()
		s.texture = tile
		s.centered = false
		s.scale = Vector2.ONE * 0.8
		s.position = at
		stage.add_child(s)
		at.x += a.size[0] * 0.8 + 6
		row = maxf(row, a.size[1] * 0.8)
	at = Vector2(0, at.y + row + 10)
	for a in manifest.assets:
		if not a.has("animation"): continue
		var frames = load(base + "/" + a.animation.godot)
		check(frames is SpriteFrames, a.name + " frames")
		if not frames is SpriteFrames: continue
		check(frames.get_animation_names().size() == a.animation.clips.size(), a.name + " clips")
		for clip in a.animation.clips:
			var info: Dictionary = a.animation.clips[clip]
			clips += 1
			check(frames.has_animation(clip) and frames.get_frame_count(clip) == int(info.frames), a.name + " " + clip + " count")
			check(frames.get_animation_loop(clip) == info.loop and is_equal_approx(frames.get_animation_speed(clip), info.fps), a.name + " " + clip + " timing")
			for i in int(info.frames):
				var t: Texture2D = frames.get_frame_texture(clip, i)
				check(t != null and t.get_size() == Vector2(a.animation.cell[0], a.animation.cell[1]) and t.get_image().get_used_rect().size.x > 20, "%s %s %d" % [a.name, clip, i])
		var p := AnimatedSprite2D.new()
		p.sprite_frames = frames
		p.centered = false
		p.scale = Vector2.ONE * 0.7
		if at.x > 1750: at = Vector2(0, at.y + 150)
		p.position = at + Vector2(-40, -20)
		stage.add_child(p)
		p.play("action")
		p.set_frame_and_progress(4, 0.0)
		p.pause()
		at.x += 146
	print("Godot resource checks: %d drawings, %d clips, failed %d" % [manifest.assets.size(), clips, bad])
	var out := OS.get_environment("CAPTURE")
	if out != "" and DisplayServer.get_name() != "headless":
		await process_frame
		await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(out)
	quit(1 if bad else 0)
