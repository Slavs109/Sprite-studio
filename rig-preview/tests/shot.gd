extends SceneTree
## Pictures of the demo as a user gets to it:  godot --path rig-preview -s tests/shot.gd -- FOLDER
func _initialize() -> void:
	var out := OS.get_cmdline_user_args()[0]
	root.size = Vector2i(1280, 720)
	var m: Control = load("res://demo/main.tscn").instantiate()
	root.add_child(m)
	for i in 3: await process_frame
	var steps := [
		["who", func(): m.open("Who")], ["wear", func(): m.mix(); m.open("Wear")], ["hills", func(): m.choose("farmer"); m.stage.set_shape(3); m.act("dig"); m.stage.bones = true; m.open("World")],
		["steps", func(): m.stage.bones = false; m.choose("knight"); m.stage.set_shape(4); m.act("run"); m.open("Do")], ["fish", func(): m.stage.set_shape(0); m.choose("elder"); m.act("fish")],
		["horse", func(): m.choose("horse"); m.stage.set_shape(1); m.stage.rig.equip("saddle"); m.act("walk"); m.open("Who")], ["wind", func(): m.stage.set_shape(0); m.choose("king"); m.stage.rig.figure.wind = Vector2(-180, 0); m.open("World")],
		["modular", func(): m.choose("villager"); m.stage.show_modular("knight"); m.open("Test"); m.stage.modular.play_animation("walk")], ["modular2", func(): m.stage.modular.attack()], ["crowd", func(): m.stage.show_modular(""); m.stage.set_crowd(60); m.fill()]]
	for s in steps:
		s[1].call()
		for i in 26: await process_frame
		root.get_texture().get_image().save_png("%s/%s.png" % [out, s[0]])
	quit()
