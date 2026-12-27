extends SceneTree
func _initialize():
	call_deferred("run")
func run():
	for filename in ["frontier-farmer.glb","frontier-farmer-close.glb","frontier-farmer-standard.glb"]:
		var pack=load("res://"+filename)
		if pack==null:
			push_error("GLB load failure: "+filename)
			quit(1)
			return
		var model=pack.instantiate()
		root.add_child(model)
		await process_frame
		var skels=model.find_children("*","Skeleton3D",true,false)
		var players=model.find_children("*","AnimationPlayer",true,false)
		if skels.size()!=1 or skels[0].get_bone_count()!=16 or players.is_empty():
			push_error("Missing skeletal structure or animation "+filename)
			quit(1)
			return
		var player=players[0]
		var clips=player.get_animation_list()
		if clips.is_empty():
			push_error("No animation clips "+filename)
			quit(1)
			return
		player.play(clips[0])
		player.advance(.25)
		var pose0=skels[0].get_bone_pose_rotation(skels[0].find_bone("spine"))
		var p0=player.current_animation_position
		player.advance(.25)
		if player.current_animation_position<=p0 or pose0.is_equal_approx(skels[0].get_bone_pose_rotation(skels[0].find_bone("spine"))):
			push_error("Animation did not advance "+filename)
			quit(1)
			return
		var pbr=0
		for m in model.find_children("*","MeshInstance3D",true,false):
			for i in range(m.mesh.get_surface_count()):
				var mat=m.mesh.surface_get_material(i)
				if mat is StandardMaterial3D and mat.albedo_texture!=null and mat.normal_texture!=null:pbr+=1
		if pbr==0:
			push_error("Missing baked PBR map surfaces "+filename)
			quit(1)
			return
		print("PASS ",filename," bones=",skels[0].get_bone_count()," clip=",clips[0]," position=",player.current_animation_position," PBR surfaces=",pbr)
		model.queue_free()
		await process_frame
	quit()
