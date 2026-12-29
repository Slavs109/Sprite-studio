extends Node3D
## Actual Godot screenshots of the imported asset (gl_compatibility renderer).
func _ready() -> void:
	var env := WorldEnvironment.new(); env.environment = Environment.new(); env.environment.background_mode = Environment.BG_COLOR; env.environment.background_color = Color("2c2a38"); var sm := ProceduralSkyMaterial.new(); sm.sky_top_color = Color("8d90b8"); sm.sky_horizon_color = Color("d9cdc4"); sm.ground_bottom_color = Color("3a3444"); sm.ground_horizon_color = Color("b0a6a8"); env.environment.sky = Sky.new(); env.environment.sky.sky_material = sm; env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; env.environment.reflected_light_source = Environment.REFLECTION_SOURCE_SKY; env.environment.ambient_light_energy = 0.38; env.environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC; add_child(env)
	for l in [[Vector3(-38, -35, 0), Color("ffe9cf"), 0.62, true], [Vector3(-15, 60, 0), Color("a9b8ff"), 0.16, false], [Vector3(-25, 165, 0), Color("c9b0ff"), 0.4, false]]: var d := DirectionalLight3D.new(); d.rotation_degrees = l[0]; d.light_color = l[1]; d.light_energy = l[2]; d.shadow_enabled = l[3]; d.shadow_normal_bias = 1.2; d.directional_shadow_max_distance = 12.0; add_child(d)
	var fl := MeshInstance3D.new(); fl.mesh = PlaneMesh.new(); fl.mesh.size = Vector2(14, 14); var fm := StandardMaterial3D.new(); fm.albedo_color = Color("2a2833"); fl.material_override = fm; add_child(fl)
	get_viewport().msaa_3d = Viewport.MSAA_4X
	var x := -2.2
	for cfg in [["witch", "idle_staff", ""], ["witch_spellbook", "idle_spellbook", "happy"], ["battle_witch", "cast_2h", "combat"], ["star_seer", "cheer", "happy"], ["witch_broom", "broom_ride", "happy"]]:
		var w := WitchCharacter.new(); w.library = load("res://WitchLibrary.glb"); w.initial_preset = cfg[0]; w.auto_blink = false; w.position.x = x; w.rotation_degrees.y = 18; add_child(w); w.play(cfg[1], 0); w.player.seek(w.player.current_animation_length * 0.45, true); w.player.pause(); w.set_expression(cfg[2], 0.85); x += 1.1
		if cfg[0] == "star_seer": w.set_hair_color(Color("c9cbd8")); w.set_cloth_colors(Color("3a4458"), Color("7fb2d9"))
	var cam := Camera3D.new(); cam.position = Vector3(0, 1.1, 6.2); cam.fov = 30; add_child(cam); cam.look_at(Vector3(0, 0.78, 0))
	for i in 12: await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("res://godot_lineup.png"); get_tree().quit()
