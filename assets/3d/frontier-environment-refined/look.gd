extends Node3D
# Real imported 3D environment, generated from the editable Blender source.
var env := Environment.new()
var shared_sky := Sky.new()
var sky_material := ProceduralSkyMaterial.new()
var sun := DirectionalLight3D.new()
var camera := Camera3D.new()
var model: Node3D
var hero: Node3D
var hearth: OmniLight3D
var porch: OmniLight3D
var capture := false
var mode := 0
func _ready():
	model=Node3D.new()
	add_child(model)
	for file in ["Farmhouse","Landscape","Woodland","Hushed-Ruins"]:
		model.add_child(load("res://modules/"+file+".glb").instantiate())
	hero=load("res://frontier-citizen-close.glb").instantiate()
	add_child(hero)
	hero.position=Vector3(-1.05,0,2.1)
	hero.rotation.y=deg_to_rad(-12)
	var anim: AnimationPlayer=hero.find_children("*","AnimationPlayer",true,false)[0]
	anim.play("idle")
	anim.seek(.15,true)
	anim.pause()
	# Material pass for alpha clip: textured cutouts, no translucent rectangular cards.
	var pbr_count:=0
	var shared_materials={}
	for mesh_node in model.find_children("*","MeshInstance3D",true,false):
		for s in mesh_node.mesh.get_surface_count():
			var mat=mesh_node.get_active_material(s)
			if mat is BaseMaterial3D:
				if shared_materials.has(mat.resource_name):
					mat=shared_materials[mat.resource_name]
					mesh_node.set_surface_override_material(s,mat)
				else:shared_materials[mat.resource_name]=mat
				if mat.albedo_texture!=null and mat.normal_enabled and mat.normal_texture!=null:pbr_count+=1
				if "leaf" in mat.resource_name.to_lower() or mat.transparency==BaseMaterial3D.TRANSPARENCY_ALPHA:
					mat.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
					mat.alpha_scissor_threshold=.40
					mat.cull_mode=BaseMaterial3D.CULL_DISABLED
	print("Imported env PBR textured surfaces ",pbr_count)
	var w=WorldEnvironment.new()
	w.environment=env
	add_child(w)
	shared_sky.sky_material=sky_material
	env.sky=shared_sky
	env.background_mode=Environment.BG_SKY
	add_child(sun)
	sun.shadow_enabled=true
	sun.directional_shadow_mode=DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_max_distance=22.0
	sun.shadow_blur=2.1
	hearth=OmniLight3D.new()
	add_child(hearth)
	hearth.position=Vector3(-2.45,2.07,1.02)
	hearth.light_color=Color("ffb65e")
	hearth.omni_range=4.2
	porch=OmniLight3D.new()
	add_child(porch)
	porch.position=Vector3(-5.2,1.65,.85)
	porch.light_color=Color("f4b763")
	porch.omni_range=3.6
	add_child(camera)
	camera.current=true
	camera.fov=38
	capture="--capture" in OS.get_cmdline_user_args()
	set_view(0)
	if capture:
		await get_tree().process_frame
		for i in range(5):
			set_view(i)
			for j in range(10): await get_tree().process_frame
			await RenderingServer.frame_post_draw
			var im=get_viewport().get_texture().get_image()
			assert(im.save_png("res://capture-%s.png"%i)==OK)
			print("CAPTURE ",i," ",im.get_size()," tris=",Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)," calls=",Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
		for child in get_children():child.queue_free()
		for j in range(5):await get_tree().process_frame
		get_tree().quit()
func _unhandled_key_input(event):
	if event.pressed and event.keycode>=KEY_1 and event.keycode<=KEY_5:
		set_view(event.keycode-KEY_1)
func set_view(i):
	mode=i
	var night=i==4
	var hush=i==3
	sky_material.sky_top_color=Color("485c82") if night else (Color("7c8794") if hush else Color("375b88"))
	sky_material.sky_horizon_color=Color("b57868") if night else (Color("aeb7bf") if hush else Color("96adbf"))
	sky_material.ground_bottom_color=Color("303b37")
	sky_material.ground_horizon_color=sky_material.sky_horizon_color
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color("9dafca") if night or hush else Color("b9cfda")
	env.ambient_light_energy=.29 if night else (.34 if hush else .36)
	env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
	env.fog_enabled=true
	env.fog_light_color=Color("6d8393") if hush else (Color("6b768e") if night else Color("b6c4bf"))
	env.fog_density=.033 if hush else (.011 if night else .004)
	env.adjustment_enabled=true
	env.adjustment_saturation=.62 if hush else 1.15
	sun.light_color=Color("f9a96a") if night else (Color("b6c9d5") if hush else Color("ffe0ae"))
	sun.light_energy=.65 if night else (.38 if hush else 1.02)
	sun.rotation_degrees=Vector3(-17,-58,0) if night else Vector3(-39,-46,0)
	hearth.light_energy=2.2 if night else .10
	porch.light_energy=1.45 if night else .05
	hero.visible=i in [0,1,4]
	camera.position=[Vector3(1.7,2.3,6.3),Vector3(1.15,3.4,10.1),Vector3(4.5,2.25,7.3),Vector3(13.0,2.6,-3.2),Vector3(1.15,3.4,10.1)][i]
	camera.look_at([Vector3(-1.05,1.25,2.1),Vector3(-3.15,2.84,-.45),Vector3(6.6,1.60,-8.5),Vector3(15.0,2.35,-10.7),Vector3(-3.15,2.84,-.45)][i])
	camera.fov=29 if i==0 else (46 if i==2 else 47)
