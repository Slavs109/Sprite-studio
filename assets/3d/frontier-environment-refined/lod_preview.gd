extends SceneTree
func _initialize():
	call_deferred("run")
func run():
	var n=Node3D.new()
	root.add_child(n)
	var w=WorldEnvironment.new()
	var e=Environment.new()
	e.background_mode=Environment.BG_COLOR
	e.background_color=Color("637078")
	e.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color=Color("b9c2c8")
	e.ambient_light_energy=.60
	w.environment=e
	n.add_child(w)
	var sun=DirectionalLight3D.new()
	sun.rotation_degrees=Vector3(-37,-45,0)
	sun.light_color=Color("ffe0b8")
	sun.light_energy=.95
	sun.shadow_enabled=true
	n.add_child(sun)
	var camera=Camera3D.new()
	n.add_child(camera)
	camera.current=true
	camera.projection=Camera3D.PROJECTION_ORTHOGONAL
	for family in ["Farmhouse","Mature-Oak"]:
		var models=[]
		for k in range(2):
			var lod=["close","standard"][k]
			var m=load("res://lod/"+family+"-"+lod+".glb").instantiate()
			n.add_child(m)
			m.position.x=(-1 if k==0 else 1)*(4.1 if family=="Farmhouse" else 3.3)
			for mn in m.find_children("*","MeshInstance3D",true,false):
				for i in mn.mesh.get_surface_count():
					var ma=mn.get_active_material(i)
					if ma is BaseMaterial3D and ("leaf" in ma.resource_name.to_lower() or ma.transparency!=BaseMaterial3D.TRANSPARENCY_DISABLED):
						ma.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
						ma.alpha_scissor_threshold=.4
						ma.cull_mode=BaseMaterial3D.CULL_DISABLED
			models.append(m)
		camera.size=19 if family=="Farmhouse" else 15.5
		var views=["front","side","rear"] if family=="Farmhouse" else ["front"]
		for view in views:
			camera.position=Vector3(3.2,5.0,18.0) if view=="front" else (Vector3(10.0,6.0,17.0) if view=="side" else Vector3(-3.2,5.0,-18.0))
			camera.look_at(Vector3(0,2.9,0))
			for i in range(8):await process_frame
			await RenderingServer.frame_post_draw
			var im=root.get_texture().get_image()
			var suffix="" if view=="front" else "-"+view
			assert(im.save_png("res://lod-preview-"+family+suffix+".png")==OK)
			print("PASS LOD render ",family," ",view)
		for m in models:m.queue_free()
		await process_frame
	n.queue_free()
	for i in range(5):await process_frame
	quit()
