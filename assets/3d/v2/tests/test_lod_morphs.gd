extends SceneTree
# Actual imported GLB morph names and runtime weight-setting test.
func descendants(node:Node,kind:String)->Array:
	var result:=[]
	if node.is_class(kind):result.append(node)
	for child in node.get_children():result.append_array(descendants(child,kind))
	return result
func _initialize():
	call_deferred("verify")
func fail(msg:String):
	push_error(msg);quit(1)
func verify():
	var all_names:Array=[]
	for level in range(3):
		var packed:PackedScene=load("res://models/lod%d.glb"%level)
		if packed==null:
			fail("Missing imported tier %d"%level);return
		var instance:Node=packed.instantiate()
		root.add_child(instance)
		var skels:=descendants(instance,"Skeleton3D")
		if skels.size()!=1:
			fail("Tier %d lacks imported skeleton"%level);return
		var names:Array=[]
		var count:=0
		for child in descendants(instance,"MeshInstance3D"):
			var mesh:MeshInstance3D=child
			if mesh.mesh==null or not mesh.mesh is ArrayMesh:continue
			var arraymesh:ArrayMesh=mesh.mesh
			for i in range(arraymesh.get_blend_shape_count()):
				var name:=String(arraymesh.get_blend_shape_name(i))
				mesh.set_blend_shape_value(i,.65)
				if absf(mesh.get_blend_shape_value(i)-.65)>.0001:
					fail("Godot morph control did not update "+name);return
				names.append(name);count+=1
		names.sort()
		if count==0:
			fail("No retained morph targets at LOD%d"%level);return
		if level==0:all_names=names
		elif names!=all_names:
			fail("Morph names/count differ at LOD%d"%level);return
		print("MORPH_TIER_PASS ",level," targets=",count," joints=",skels[0].get_bone_count())
		instance.free()
	print("LOD_MORPH_PASS tiers=3 targets_per_tier=",all_names.size())
	quit(0)
