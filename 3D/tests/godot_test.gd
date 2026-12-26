extends SceneTree
## godot --headless --path 3D --script res://tests/godot_test.gd   (copied into the project by run_godot.sh)

var failures := 0

func check(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
		print("FAIL ", what)

func _init() -> void:
	run.call_deferred()

func frames(n: int) -> void:
	for i in n:
		await physics_frame

func pose(c: Citizen, bone: String) -> Transform3D:
	return c.skeleton.get_bone_global_pose(c.skeleton.find_bone(bone))

## Bone pose including skeleton modifiers (Godot only exposes it during skeleton_updated).
func shown(c: Citizen, bone: String, n := 40, drive := false) -> Transform3D:
	var seen := [Transform3D.IDENTITY]
	var grab := func(): seen[0] = pose(c, bone)
	c.skeleton.skeleton_updated.connect(grab)
	for i in n:
		await physics_frame
		if drive:
			c.animate(1.0 / 60.0)
		await process_frame
	c.skeleton.skeleton_updated.disconnect(grab)
	return seen[0]

func run() -> void:
	var lib := CitizenData.animation_library()
	var clips := CitizenData.clips()
	check(lib.get_animation_list().size() == clips.size() and clips.size() >= 150, "clip count %d" % lib.get_animation_list().size())
	var floor_body := StaticBody3D.new()
	for spec in [[Vector3(30, 1, 30), Vector3(0, -0.5, 0)], [Vector3(1, 0.12, 1), Vector3(5.6, 0.06, 0)]]:
		var shape := CollisionShape3D.new()
		shape.shape = BoxShape3D.new()
		shape.shape.size = spec[0]
		shape.position = spec[1]
		floor_body.add_child(shape)
	root.add_child(floor_body)
	for job in CitizenData.professions():
		var c := Citizen.new()
		c.profession = job
		root.add_child(c)
		var wanted: Array = CitizenData.professions()[job]["modules"]
		check(c.modules().size() == wanted.size(), "%s modules %d/%d" % [job, c.modules().size(), wanted.size()])
		c.free()
	var c := Citizen.new()
	c.profession = "farmer"
	root.add_child(c)
	await frames(10)
	check(c.skeleton.get_bone_count() == 59, "bones %d" % c.skeleton.get_bone_count())
	# every clip's tracks point at bones that exist
	for clip in clips:
		var a := lib.get_animation(clip)
		for t in a.get_track_count():
			var bone := String(a.track_get_path(t).get_concatenated_subnames())
			if bone != "" and c.skeleton.find_bone(bone) < 0:
				check(false, "%s track %s" % [clip, a.track_get_path(t)])
				break
	var still := pose(c, "foot.L").origin
	c.set_velocity_wish(Vector3(0, 0, 0.9))
	var moved := 0.0
	for i in 40:
		await physics_frame
		moved = maxf(moved, still.distance_to(pose(c, "foot.L").origin))
	check(c.global_position.z > 0.3, "walks forward z=%f" % c.global_position.z)
	check(moved > 0.05, "legs move %f" % moved)
	# upper body layer must leave the legs walking
	c.play_action("wave", "upper")
	await frames(30)
	check(pose(c, "hand.R").origin.y > 0.85, "waving hand up y=%f" % pose(c, "hand.R").origin.y)
	var a1 := pose(c, "foot.L").origin
	await frames(8)
	check(a1.distance_to(pose(c, "foot.L").origin) > 0.01, "legs still walk while waving")
	c.stop_action()
	c.move_to(Vector3(-1, 0, 1), true)
	await frames(200)
	check(Vector2(c.global_position.x + 1, c.global_position.z - 1).length() < 0.3, "move_to reaches target %s" % c.global_position)
	# one-shot with root motion moves the body and reports when done
	c.set_velocity_wish(Vector3.ZERO)
	await frames(30)
	var done := []
	c.action_finished.connect(func(n): done.append(n))
	var before := c.global_position
	c.play_action("dodge_back")
	await frames(70)
	check(done == ["dodge_back"], "action_finished %s" % [done])
	check(before.distance_to(c.global_position) > 0.2, "root motion %f" % before.distance_to(c.global_position))
	# appearance changes
	c.wear("Hat_crown")
	check("Hat_crown" in c.modules() and not "Hat_straw" in c.modules(), "hat swap")
	c.wear("", "hat")
	check(not "Hat_crown" in c.modules(), "hat removed")
	c.set_body("child", "heavy", true)
	c.set_faction("merchant")
	c.equip("right", "sword")
	c.set_expression("surprised")
	var face: MeshInstance3D = c.skeleton.find_child("Face_*", false, false)
	check(face.get_blend_shape_value(face.find_blend_shape_by_name("wide")) == 1.0, "expression applied")
	c.set_expression("neutral")
	check(face.get_blend_shape_value(face.find_blend_shape_by_name("wide")) == 0.0, "expression cleared")
	check(CitizenData.random_definition(42) == CitizenData.random_definition(42), "seed is deterministic")
	c.set_body("adult")
	c.look_at_point(c.global_position + c.global_transform.basis * Vector3(2, 1.3, 1))
	var looked: Transform3D = await shown(c, "head")
	check(absf(looked.basis.get_euler().y) > 0.25, "head turns to look %s" % looked.basis.get_euler())
	# terrain: left foot over a 12 cm step
	var t := Citizen.new()
	t.use_foot_ik = true
	root.add_child(t)
	t.global_position = Vector3(5.0, 0, 0)
	t.set_physics_process(false)      # hold the body on the flat floor, beside the step
	var left: float = (await shown(t, "foot.L", 40, true)).origin.y
	var right: float = (await shown(t, "foot.R", 4, true)).origin.y
	check(left - right > 0.07, "foot IK lifts the foot on the step: %f" % (left - right))
	print("RESULT ", "PASS" if failures == 0 else "FAIL %d" % failures, " (", clips.size(), " clips, ", CitizenData.professions().size(), " citizens)")
	quit(1 if failures else 0)
