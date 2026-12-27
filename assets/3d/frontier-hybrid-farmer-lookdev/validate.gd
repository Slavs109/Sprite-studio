extends SceneTree
func _initialize():
	call_deferred("run")
func run():
	for filename in ["hybrid-farmer.glb","hybrid-farmer-close.glb","hybrid-farmer-standard.glb"]:
		var packed=load("res://"+filename)
		if packed==null: quit(1);return
		var model=packed.instantiate()
		root.add_child(model)
		await process_frame
		var skels=model.find_children("*","Skeleton3D",true,false)
		var players=model.find_children("*","AnimationPlayer",true,false)
		if skels.size()!=1 or skels[0].get_bone_count()!=16 or players.is_empty():
			push_error("Missing body rig or clip");quit(1);return
		var sk=skels[0]
		var player=players[0]
		var i=sk.find_bone("head")
		player.play(player.get_animation_list()[0])
		player.advance(.02)
		var q0=sk.get_bone_pose_rotation(i)
		player.advance(.5)
		var q1=sk.get_bone_pose_rotation(i)
		if q0.is_equal_approx(q1):
			push_error("Head attachment animation does not change bone");quit(1);return
		var colored_heads=0
		var pbr=0
		for mi in model.find_children("*","MeshInstance3D",true,false):
			if mi.name.to_lower().contains("eye almond") or mi.name.to_lower().contains("scalp base"):
				push_error("Old head geometry remains");quit(1);return
			for idx in range(mi.mesh.get_surface_count()):
				var mat=mi.mesh.surface_get_material(idx)
				if mat is StandardMaterial3D and mat.albedo_texture!=null and mat.normal_texture!=null:pbr+=1
				if mat is StandardMaterial3D and mat.resource_name.contains("Friendly head vertex color PBR"):
					var arr=mi.mesh.surface_get_arrays(idx)
					if arr[Mesh.ARRAY_COLOR]==null or arr[Mesh.ARRAY_COLOR].size()==0 or mi.skin==null:
						push_error("Head lacks actual color or skin attachment");quit(1);return
					colored_heads+=1
		if colored_heads!=1 or pbr==0:
			push_error("Missing unique head/color or clothing PBR");quit(1);return
		print("PASS ",filename," bones=16 head_colored_skinned_surfaces=",colored_heads," head_rotation_delta=",q0.angle_to(q1)," body_PBR_surfaces=",pbr)
		model.queue_free()
		await process_frame
	quit()
