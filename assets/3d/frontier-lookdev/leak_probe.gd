extends SceneTree
# Minimal reproduction to separate engine sky/capture lifecycle from Frontier assets.
func _initialize():
	call_deferred("run")
func run():
	var flags=OS.get_cmdline_user_args()
	var n=Node3D.new()
	root.add_child(n)
	var camera=Camera3D.new()
	n.add_child(camera)
	camera.position=Vector3(0,0,3)
	camera.look_at(Vector3.ZERO)
	camera.current=true
	var e=Environment.new()
	var w=WorldEnvironment.new()
	w.environment=e
	n.add_child(w)
	if "--sky" in flags:
		e.background_mode=Environment.BG_SKY
		e.sky=create_sky(Color.CORNFLOWER_BLUE)
	else:
		e.background_mode=Environment.BG_COLOR
		e.background_color=Color.DARK_SLATE_GRAY
	for i in range(6):
		for j in range(4): await process_frame
		if "--capture" in flags:
			await RenderingServer.frame_post_draw
			var im=root.get_texture().get_image()
			print("Read pixel ",im.get_pixel(0,0))
		if "--swap-sky" in flags: e.sky=create_sky(Color(.2+i*.08,.3,.5))
		if "--mutate-sky" in flags: e.sky.sky_material.sky_top_color=Color(.2+i*.08,.3,.5)
	n.queue_free()
	e=null
	for j in range(8): await process_frame
	print("MINIMAL PROBE FINISHED ",flags)
	quit()
func create_sky(color:Color)->Sky:
	var sky=Sky.new()
	var material=ProceduralSkyMaterial.new()
	material.sky_top_color=color
	sky.sky_material=material
	return sky
