extends SceneTree
const CitizenScene = preload("res://addons/tiny_citizen/citizen.tscn")
var arrived := false
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var floor_body := StaticBody3D.new()
	floor_body.collision_layer = 1
	var floor_shape := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(20, 0.1, 20)
	floor_shape.shape = shape
	floor_shape.position.y = -0.05
	floor_body.add_child(floor_shape)
	root.add_child(floor_body)
	var nav_region := NavigationRegion3D.new()
	var mesh := NavigationMesh.new()
	# A navigable rectangle with a central notch; AI should route along the bottom strip.
	mesh.vertices = PackedVector3Array([Vector3(-4,0,-4),Vector3(-0.5,0,-4),Vector3(-0.5,0,1),Vector3(-4,0,1),Vector3(0.5,0,-4),Vector3(4,0,-4),Vector3(4,0,1),Vector3(0.5,0,1),Vector3(-4,0,4),Vector3(-0.5,0,4),Vector3(0.5,0,4),Vector3(4,0,4)])
	for polygon in [[0,3,2,1],[4,7,6,5],[3,8,9,2],[2,9,10,7],[7,10,11,6]]:
		mesh.add_polygon(PackedInt32Array(polygon))
	nav_region.navigation_mesh = mesh
	root.add_child(nav_region)
	var citizen: TinyCitizen = CitizenScene.instantiate()
	citizen.auto_lod = false
	citizen.enable_foot_ik = false
	root.add_child(citizen)
	citizen.position = Vector3(-2, 0.02, -1)
	var target := Vector3(2, 0.0, -1)
	citizen.arrived.connect(func(): arrived = true)
	for i in 4:
		await physics_frame
	var nav_map := citizen.navigation_agent.get_navigation_map()
	var path := NavigationServer3D.map_get_path(nav_map, citizen.position, target, true)
	if path.size() <= 2:
		push_error("Navigation obstacle did not produce a multi-point path: " + str(path))
		quit(1)
		return
	citizen.move_to(target, true)
	var max_z := citizen.position.z
	# Cap the test; never leave an indefinite Godot process.
	for frame in 600:
		await physics_frame
		max_z = maxf(max_z, citizen.position.z)
		if arrived:
			break
	var dist := citizen.position.distance_to(target)
	if not arrived or dist > 0.45 or max_z < 0.85:
		push_error("Navigation failed: arrived=%s distance=%f route_max_z=%f pos=%s" % [arrived, dist, max_z, citizen.position])
		quit(1)
		return
	print("Navigation passed: ", path.size(), " route points; arrival distance=", dist, "; notch avoided at z=", max_z)
	quit(0)
