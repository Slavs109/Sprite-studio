extends SceneTree
func _initialize():
	call_deferred("run")
func run():
	for filename in ["farmer-apose-benchmark.glb","farmer-apose-benchmark-close.glb","farmer-apose-benchmark-standard.glb"]:
		var packed=load("res://"+filename)
		if packed==null: quit(1);return
		var model=packed.instantiate()
		root.add_child(model)
		await process_frame
		var skels=model.find_children("*","Skeleton3D",true,false)
		var players=model.find_children("*","AnimationPlayer",true,false)
		if skels.size()!=1 or skels[0].get_bone_count()!=16 or players.is_empty():
			push_error("Missing aligned skeleton or idle");quit(1);return
		var sk=skels[0]
		var player=players[0]
		var i=sk.find_bone("head")
		var j=sk.find_bone("spine")
		player.play(player.get_animation_list()[0])
		player.advance(.02)
		var q0=sk.get_bone_pose_rotation(i)
		var s0=sk.get_bone_pose_rotation(j)
		player.advance(.5)
		var q1=sk.get_bone_pose_rotation(i)
		var s1=sk.get_bone_pose_rotation(j)
		if q0.is_equal_approx(q1) or s0.is_equal_approx(s1):
			push_error("Actual idle head/body pose does not change");quit(1);return
		var colored_skin=0
		var normal_maps=0
		var roughness_maps=0
		for mi in model.find_children("*","MeshInstance3D",true,false):
			for idx in range(mi.mesh.get_surface_count()):
				var mat=mi.mesh.surface_get_material(idx)
				if mat is StandardMaterial3D and mat.normal_texture!=null:normal_maps+=1
				if mat is StandardMaterial3D and mat.roughness_texture!=null:roughness_maps+=1
				var arr=mi.mesh.surface_get_arrays(idx)
				if arr[Mesh.ARRAY_COLOR]!=null and arr[Mesh.ARRAY_COLOR].size()>0 and mi.skin!=null:colored_skin+=1
		if colored_skin<2 or normal_maps<1 or roughness_maps<1:
			push_error("Missing colored body/head skin or actual normal/rough maps");quit(1);return
		print("PASS ",filename," bones=16 colored_skinned_surfaces=",colored_skin," head_rotation_delta=",q0.angle_to(q1)," spine_rotation_delta=",s0.angle_to(s1)," normal_maps=",normal_maps," roughness_maps=",roughness_maps)
		model.queue_free()
		await process_frame
	quit()
