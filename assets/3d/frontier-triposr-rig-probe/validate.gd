extends SceneTree
func _initialize():
	call_deferred("run")
func run():
	var p=load("res://farmer-rig-probe.glb")
	if p==null:
		quit(1)
		return
	var m=p.instantiate()
	root.add_child(m)
	await process_frame
	var sk=m.find_children("*","Skeleton3D",true,false)[0]
	var ap=m.find_children("*","AnimationPlayer",true,false)[0]
	if sk.get_bone_count()!=2 or ap.get_animation_list().is_empty():
		quit(1)
		return
	var i=sk.find_bone("ProbeHead")
	ap.play(ap.get_animation_list()[0])
	ap.advance(.02)
	var q0=sk.get_bone_pose_rotation(i)
	ap.advance(.55)
	var q1=sk.get_bone_pose_rotation(i)
	if q0.is_equal_approx(q1):
		push_error("Head bone did not change")
		quit(1)
		return
	print("PASS LIMITED probe bones=",sk.get_bone_count()," clip=",ap.current_animation," head_rotation_delta_rad=",q0.angle_to(q1))
	quit()
