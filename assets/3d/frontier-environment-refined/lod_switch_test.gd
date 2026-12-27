extends SceneTree

const DistanceLod = preload("res://distance_lod.gd")
var failures := 0

func check(condition: bool, label: String) -> void:
	if not condition:
		failures += 1
		push_error("FAIL LOD: " + label)

func fixture() -> PackedScene:
	var mesh := MeshInstance3D.new()
	mesh.mesh = BoxMesh.new()
	var packed := PackedScene.new()
	packed.pack(mesh)
	mesh.free()
	return packed

func triangles(node: Node3D) -> int:
	var meshes: Array[Node] = node.find_children("*", "MeshInstance3D", true, false)
	if node is MeshInstance3D:
		meshes.append(node)
	var total := 0
	for entry in meshes:
		var m := entry as MeshInstance3D
		if m.mesh == null or not m.is_visible_in_tree():
			continue
		for surface in m.mesh.get_surface_count():
			var arrays := m.mesh.surface_get_arrays(surface)
			var indices = arrays[Mesh.ARRAY_INDEX]
			var vertices = arrays[Mesh.ARRAY_VERTEX]
			var count: int = indices.size() if indices != null and not indices.is_empty() else vertices.size()
			total += int(count / 3.0)
	return total

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var test := DistanceLod.new()
	root.add_child(test)
	# Non-origin and rotated anchor verifies world distance, not camera-local distance.
	test.position = Vector3(25, 4, -7)
	test.rotation.y = 0.7
	var near := fixture()
	var far := fixture()
	check(not test.configure(near, far, 12.0, 12.0), "equal thresholds rejected")
	check(not test.configure(near, far, -1.0, 12.0), "negative threshold rejected")
	check(not test.configure(near, far, NAN, 12.0), "non-finite threshold rejected")
	check(test.get_child_count() == 0, "invalid configuration has no side effects")
	check(test.configure(near, far, 10.0, 12.0), "valid configuration")
	check(not test.configure(near, far, 10.0, 12.0), "duplicate configure rejected")
	check(test.get_child_count() == 2, "one instance per tier")
	test.set_process(false)
	var origin := test.global_position
	for distance in [0.0, 10.0, 11.9, 12.0, 11.9, 10.1, 10.0, 11.9, 12.0]:
		test.update_camera_position(origin + Vector3(distance, 0, 0))
		check(test.visible_tier_count() == 1, "exactly one visible tier at %.1f" % distance)
	check(test.current_tier() == DistanceLod.Tier.STANDARD, "close to far")
	check(test.switch_count() == 3, "hysteresis avoids oscillation and switches exactly three times")
	test.update_camera_position(Vector3(NAN, 0, 0))
	check(test.switch_count() == 3, "non-finite camera ignored")
	test.update_camera_position(origin)
	check(test.current_tier() == DistanceLod.Tier.CLOSE, "far to close")
	for child in test.get_children():
		check(child.transform.is_equal_approx(Transform3D.IDENTITY), "source local pivot preserved")
	# The automatic path follows the viewport's actual camera.
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.current = true
	camera.position = origin + Vector3(20.0, 0, 0)
	test.set_process(true)
	await process_frame
	await process_frame
	check(test.current_tier() == DistanceLod.Tier.STANDARD, "live camera drove standard")
	camera.position = origin
	await process_frame
	await process_frame
	check(test.current_tier() == DistanceLod.Tier.CLOSE, "live camera drove close")
	test.free()
	camera.free()
	print("LOD fixture tests finished; failures=", failures)

	# Test the real checked-in family pairs, unless intentionally running the
	# fixture-only local option. CI must run the asset path and verify its marker.
	if not "--fixtures-only" in OS.get_cmdline_user_args():
		for pair in [["Farmhouse", 12000, 4000], ["Mature-Oak", 5000, 1500]]:
			var family: String = pair[0]
			var close_path := "res://lod/" + family + "-close.glb"
			var standard_path := "res://lod/" + family + "-standard.glb"
			if not ResourceLoader.exists(close_path) or not ResourceLoader.exists(standard_path):
				check(false, family + ": missing actual GLB imports")
				continue
			var actual := DistanceLod.new()
			root.add_child(actual)
			var ok := actual.configure(load(close_path), load(standard_path), 10.0, 12.0)
			check(ok, family + ": configured actual GLBs")
			if not ok:
				actual.free()
				continue
			actual.set_process(false)
			var close_triangles := triangles(actual)
			actual.update_camera_position(Vector3(20, 0, 0))
			var standard_triangles := triangles(actual)
			check(actual.visible_tier_count() == 1, family + ": exclusive standard tier")
			check(close_triangles > 0 and close_triangles <= pair[1], family + ": close budget")
			check(standard_triangles > 0 and standard_triangles <= pair[2], family + ": standard budget")
			check(standard_triangles < close_triangles, family + ": reduced visible geometry")
			actual.update_camera_position(Vector3.ZERO)
			check(actual.visible_tier_count() == 1 and triangles(actual) == close_triangles, family + ": same close geometry restored")
			print("LOD actual ", family, " close=", close_triangles, " standard=", standard_triangles)
			actual.free()
		print("LOD actual family tests finished")
	print("LOD tests total failures=", failures)
	quit(0 if failures == 0 else 1)
