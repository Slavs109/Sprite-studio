extends SceneTree
const CitizenScene := preload("res://addons/tiny_citizen/citizen.tscn")
var checks := 0
var failed := false
func _initialize() -> void:
	call_deferred("run")
func check(condition: bool, label: String) -> void:
	checks += 1
	if not condition:
		failed = true
		push_error(label)
func packed(path: String) -> PackedScene:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(path, state) != OK:
		return null
	var node := doc.generate_scene(state)
	var p := PackedScene.new()
	p.pack(node)
	node.free()
	return p
func triangles(meshes: Array) -> int:
	var count := 0
	for node in meshes:
		var mesh := (node as MeshInstance3D).mesh
		for surface in mesh.get_surface_count():
			var arrays := mesh.surface_get_arrays(surface)
			var indices: Variant = arrays[Mesh.ARRAY_INDEX]
			count += (indices.size() if indices != null and not indices.is_empty() else arrays[Mesh.ARRAY_VERTEX].size()) / 3
	return count
func run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() < 4:
		push_error("provide lod0, lod1, lod2, billboard metadata")
		quit(2)
		return
	var citizen: TinyCitizen = CitizenScene.instantiate()
	var definition := TinyCitizenDefinition.new()
	definition.character_scene = packed(args[0])
	definition.lod1_scene = packed(args[1])
	definition.lod2_scene = packed(args[2])
	definition.billboard_metadata_path = args[3]
	citizen.definition = definition
	citizen.active_controller = false
	root.add_child(citizen)
	check(citizen._lod_models.has(1) and citizen._lod_models.has(2), "compatible lower LOD meshes loaded")
	check(citizen._animated_billboard != null, "real atlas attached")
	var original := triangles(citizen.modules.values())
	if citizen._lod_models.has(1) and citizen._lod_models.has(2):
		var l1 := triangles(citizen._lod_models[1].get_children())
		var l2 := triangles(citizen._lod_models[2].get_children())
		check(l1 < original and l2 <= l1, "lower triangle count LODs")
		for level in [1, 2]:
			citizen.set_lod(level)
			check(citizen._lod_models[level].visible, "LOD mesh visible")
			for node in citizen.modules.values():
				check(not node.visible, "master mesh hidden while lower LOD rendered")
			for mesh in citizen._lod_models[level].get_children():
				check(mesh.get_node(mesh.skeleton) == citizen.rig, "lower LOD shares authoritative rig")
	citizen.set_lod(3)
	check(citizen._animated_billboard.visible, "billboard visible in LOD3")
	check(not citizen.get_socket(&"right_hand").visible, "billboard hides separately rendered gear")
	var sprite = citizen._animated_billboard
	var rect = sprite.region_rect
	var frame_index: int = sprite.frame_index
	citizen.advance_animation(0.12)
	check(sprite.frame_index != frame_index or sprite.region_rect != rect, "real billboard atlas advances")
	citizen.set_lod(0)
	check(not sprite.visible, "3D restored")
	check(citizen.get_socket(&"right_hand").visible, "3D gear restored")
	# Runtime wardrobe edits invalidate pre-baked lower meshes (they would show wrong clothing).
	var profile := TinyCitizenAppearance.new()
	profile.profession = &"farmer"
	var garment := &"outfit" if citizen.modules.has(&"outfit") else &"vest"
	profile.tints = {garment: Color(0.8, 0.4, 0.3)}
	profile.module_visibility = {&"hair": false}
	var result := citizen.apply_appearance(profile)
	check(result.rejected.is_empty() and result.updated.size() == 2, "resource appearance applied")
	check(citizen.current_profession == &"farmer", "per-citizen role changed")
	check(not citizen._lod_models.has(1) and not citizen._lod_models.has(2), "outdated static LOD meshes dropped after customization")
	check(not citizen.modules[&"hair"].visible, "appearance visibility persisted")
	citizen.queue_free()
	await process_frame
	print("LOD/appearance runtime checks: ", checks, " checks ", "FAILED" if failed else "passed")
	quit(1 if failed else 0)
