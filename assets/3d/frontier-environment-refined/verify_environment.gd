extends SceneTree
func _initialize():
	call_deferred("run")
func run():
	var root_model=Node3D.new()
	root.add_child(root_model)
	for file in ["Farmhouse","Landscape","Woodland","Hushed-Ruins"]:
		var p=load("res://modules/"+file+".glb")
		assert(p is PackedScene)
		root_model.add_child(p.instantiate())
	var count:=0
	var mats={}
	var tris:=0
	for n in root_model.find_children("*","MeshInstance3D",true,false):
		count+=1
		for i in n.mesh.get_surface_count():
			var m=n.get_active_material(i)
			if m is BaseMaterial3D and m.albedo_texture!=null and m.normal_enabled and m.normal_texture!=null:
				mats[m.resource_name]=true
			var a=n.mesh.surface_get_arrays(i)
			if a[Mesh.ARRAY_INDEX]!=null:tris+=a[Mesh.ARRAY_INDEX].size()/3
			else:tris+=a[Mesh.ARRAY_VERTEX].size()/3
	assert(count>=20)
	assert(mats.size()>=7)
	print("PASS real imported environment surfaces ",count," textured PBR materials ",mats.size()," source tris ",tris)
	for pair in [["Farmhouse-close",12000],["Farmhouse-standard",4000],["Mature-Oak-close",5000],["Mature-Oak-standard",1500]]:
		var p=load("res://lod/"+pair[0]+".glb")
		assert(p is PackedScene)
		var instance=p.instantiate()
		root.add_child(instance)
		var ntris:=0
		for n in instance.find_children("*","MeshInstance3D",true,false):
			for i in n.mesh.get_surface_count():
				var a=n.mesh.surface_get_arrays(i)
				if a[Mesh.ARRAY_INDEX]!=null:ntris+=a[Mesh.ARRAY_INDEX].size()/3
				else:ntris+=a[Mesh.ARRAY_VERTEX].size()/3
		assert(ntris>0 and ntris<=pair[1])
		print("PASS standalone LOD ",pair[0]," tris ",ntris," limit ",pair[1])
		instance.queue_free()
	quit()
