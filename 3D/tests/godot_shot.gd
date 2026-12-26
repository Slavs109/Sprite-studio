extends SceneTree
## Renders the preview stage with five working citizens to previews/godot.png.
func _init() -> void:
	run.call_deferred()

func run() -> void:
	var scene: Node = load("res://godot/preview/preview.tscn").instantiate()
	root.add_child(scene)
	scene.citizen.free()
	scene.citizen = null
	scene.set_process(false)
	var jobs := ["farmer", "blacksmith", "base_princess", "knight", "bard"]
	var acts := ["till_hoe", "forge_hammer", "wave", "sword_slash", "play_lute"]
	for i in jobs.size():
		var c := Citizen.new()
		c.profession = jobs[i]
		scene.add_child(c)
		c.position = Vector3((i - 2) * 1.05, 0, 0)
		c.rotation.y = 0.25
		c.play_action(acts[i])
		if i == 0:
			scene.citizen = c
	for n in scene.get_children():
		if n is CanvasLayer:
			n.visible = false
	for i in 45:
		await process_frame
	root.get_texture().get_image().save_png("res://previews/godot.png")
	quit()
