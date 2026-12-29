extends Node3D
## godot --path . res://demo/test.tscn   Exits 0 only when every check passes.
var fails: Array[String] = []

func check(ok: bool, what: String) -> void:
	if not ok: fails.append(what)

func _ready() -> void:
	# Undrawn frames keep software-rendered runs short. Needs --fixed-fps; remove if GPU particles are added.
	RenderingServer.render_loop_enabled = false
	var demo: Node = load("res://demo/demo.tscn").instantiate()
	add_child(demo)
	var ch: ModularCharacter = demo.ch
	check(ch.skeleton.get_bone_count() == 94, "94 joints, got %d" % ch.skeleton.get_bone_count())
	for c in ch.catalog.clips: check(ch.player.has_animation(c), "clip " + c)
	for id in ch.catalog.items:
		var d: Dictionary = ch.catalog.items[id]
		ch.equip(d.slot, id)
		for m: MeshInstance3D in ch._items[d.slot].meshes:
			if d.slot in ch.WEAPON_SLOTS: continue
			check(m.skin != null and m.get_node(m.skeleton) == ch.skeleton, id + " bound to live skeleton")
			for b in m.skin.get_bind_count(): check(ch.skeleton.find_bone(m.skin.get_bind_name(b)) >= 0 if m.skin.get_bind_name(b) != &"" else m.skin.get_bind_bone(b) < 94, id + " bind")
	for p in ch.catalog.presets:
		ch.load_preset(ch.catalog.presets[p])
		for i in 3: await get_tree().process_frame
	ch.load_preset(ch.catalog.presets["Iron Warlord"])
	ch.play("run")
	for i in 12: await get_tree().process_frame
	var hand := ch.skeleton.find_bone("hand_r")
	var before := ch.skeleton.get_bone_global_pose(hand).origin
	var pos: float = ch.tree.get("parameters/run/current_position")
	ch.equip("cape", "cape_fur")
	await get_tree().process_frame
	var pos2: float = ch.tree.get("parameters/run/current_position")
	check(pos2 != 0.0 and absf(pos2 - pos) < 0.4, "swap must not restart the clip")
	for i in 10: await get_tree().process_frame
	check(ch.skeleton.get_bone_global_pose(hand).origin.distance_to(before) > 0.005, "skeleton animates")
	check(ch._body.any(func(m): return m.name.begins_with("body__torso") and not m.visible), "covered skin is masked")
	ch.play("draw_weapon")
	ch.set_sheathed(true)
	for i in 90: await get_tree().process_frame
	check(not ch.sheathed, "draw_weapon event moves the weapon to the hand")
	if DisplayServer.get_name() != "headless":
		var shots := [["Ember Ranger", "combat_idle", "", 0.3], ["Iron Warlord", "attack_heavy", "", 0.45], ["Hedge Villager", "walk", "talk", 0.4]]
		for s in shots:
			ch.load_preset(ch.catalog.presets[s[0]])
			ch.play(s[1], s[2])
			for i in 60: await get_tree().process_frame
			RenderingServer.render_loop_enabled = true
			for i in 5: await get_tree().process_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("user://godot_%s.png" % s[0].to_snake_case().replace(" ", "_"))
			RenderingServer.render_loop_enabled = false
	var tail := ch.skeleton.find_bone("skirt_front")
	var down := ch.skeleton.get_bone_global_pose(tail).basis * Vector3.DOWN
	check(down.y < -0.6, "front cloth hangs down")
	print("GODOT CHECKS ", "PASSED" if fails.is_empty() else "FAILED %d: %s" % [fails.size(), ", ".join(fails.slice(0, 12))])
	get_tree().quit(0 if fails.is_empty() else 1)
