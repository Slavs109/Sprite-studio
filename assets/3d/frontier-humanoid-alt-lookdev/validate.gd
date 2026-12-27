extends SceneTree
func _initialize():
	var packed = load("res://frontier-alt.glb")
	if not packed:
		push_error("GLB failed to load")
		quit(1)
		return
	var model = packed.instantiate()
	root.add_child(model)
	print("GLB imported and instantiated; root=",model.name)
	for s in model.find_children("*","Skeleton3D",true,false):
		print("Skeleton bones=",s.get_bone_count())
	quit()
