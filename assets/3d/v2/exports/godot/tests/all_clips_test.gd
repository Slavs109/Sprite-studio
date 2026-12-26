extends SceneTree
## Test every actual imported clip directly on the final role skeleton.
const CitizenScene := preload("res://addons/tiny_citizen/citizen.tscn")
func _initialize() -> void: call_deferred("run")
func snapshots(citizen: TinyCitizen) -> Array:
	var poses := []
	for index in citizen.rig.get_bone_count():
		var pose := citizen.rig.get_bone_pose(index)
		poses.append(pose)
	for node in citizen.modules.values():
		var mesh: MeshInstance3D = node
		for i in mesh.get_blend_shape_count():
			poses.append(mesh.get_blend_shape_value(i))
	return poses
func different(a: Array, b: Array) -> bool:
	for i in a.size():
		if a[i] is Transform3D and not a[i].is_equal_approx(b[i]):
			return true
		if a[i] is float and not is_equal_approx(a[i], b[i]):
			return true
	return false
func run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() < 3:
		push_error("Provide model, minimum unique count, all category GLBs")
		quit(2)
		return
	var definition := TinyCitizenDefinition.new()
	for i in range(2,args.size()):
		definition.animation_source_glbs.append(args[i])
	var citizen: TinyCitizen = CitizenScene.instantiate()
	citizen.definition = definition
	citizen.active_controller = false
	root.add_child(citizen)
	if not citizen.set_model_from_glb(args[0]):
		quit(1)
		return
	citizen.tree.active = false
	citizen.modifier.enabled = false
	var tested := 0
	var moving := 0
	var static_poses := []
	var missing := []
	for name_key in citizen.available_clips():
		var resolved := citizen._clip(name_key)
		if not citizen.player.has_animation(resolved):
			missing.append(name_key)
			continue
		var animation := citizen.player.get_animation(resolved)
		if animation.length <= 0.0001:
			missing.append(name_key)
			continue
		citizen.player.play(resolved)
		citizen.player.seek(0.0, true)
		var initial := snapshots(citizen)
		var motion := false
		for frac in [0.16,0.37,0.61,0.83]:
			citizen.player.seek(animation.length*frac,true)
			if different(initial,snapshots(citizen)):
				motion = true
				break
		if motion:
			moving += 1
		else:
			static_poses.append(name_key)
		tested += 1
	print("All actual Godot clip tests: ",tested," sampled, ",moving," contain pose movement; static poses ", static_poses,"; missing ",missing)
	quit(0 if tested>=int(args[1]) and missing.is_empty() and moving >= 150 else 1)
