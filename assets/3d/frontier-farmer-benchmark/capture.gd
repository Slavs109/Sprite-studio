extends SceneTree
func _initialize():
	call_deferred("run")
func run():
	var model=load("res://farmer-apose-benchmark-close.glb").instantiate()
	root.add_child(model)
	var player=model.find_children("*","AnimationPlayer",true,false)[0]
	player.play(player.get_animation_list()[0])
	player.advance(.5)
	var world=WorldEnvironment.new()
	var env=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color(.12,.09,.065)
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color(.72,.68,.62)
	env.ambient_light_energy=.55
	world.environment=env
	root.add_child(world)
	var key=DirectionalLight3D.new()
	key.rotation_degrees=Vector3(-38,-34,0)
	key.light_energy=.85
	key.shadow_enabled=true
	root.add_child(key)
	var fill=DirectionalLight3D.new()
	fill.rotation_degrees=Vector3(-25,122,0)
	fill.light_color=Color(.79,.85,1)
	fill.light_energy=.25
	root.add_child(fill)
	var ground=MeshInstance3D.new()
	var plane=PlaneMesh.new()
	plane.size=Vector2(20,20)
	ground.mesh=plane
	var material=StandardMaterial3D.new()
	material.albedo_color=Color(.17,.13,.09)
	material.roughness=.94
	ground.material_override=material
	ground.position.y=-.005
	root.add_child(ground)
	var cam=Camera3D.new()
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.size=1.98
	root.add_child(cam)
	cam.position=Vector3(1.7,1.9,4.6)
	cam.look_at(Vector3(0,.84,0))
	cam.current=true
	for i in range(8):
		await process_frame
	await RenderingServer.frame_post_draw
	var im=root.get_texture().get_image()
	im.save_png("res://capture-apose.png")
	model.queue_free()
	await process_frame
	var high=load("res://farmer-apose-benchmark.glb").instantiate()
	root.add_child(high)
	var high_player=high.find_children("*","AnimationPlayer",true,false)[0]
	high_player.play(high_player.get_animation_list()[0])
	high_player.advance(.5)
	cam.size=.78
	cam.position=Vector3(.8,1.8,4.6)
	cam.look_at(Vector3(0,1.36,0))
	for i in range(8):await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("res://capture-face.png")
	print("PASS actual graphical viewport captures")
	quit()
