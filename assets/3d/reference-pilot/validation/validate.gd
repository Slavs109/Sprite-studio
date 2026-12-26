extends SceneTree

func _initialize() -> void:
    call_deferred("validate")

func validate() -> void:
    var scene = load("res://Peasant-Reference-Rigged-Pilot.glb")
    if not scene is PackedScene:
        push_error("GLB failed to load")
        quit(1)
        return
    var model = scene.instantiate()
    root.add_child(model)
    var skeleton: Skeleton3D = model.find_children("*", "Skeleton3D", true, false)[0]
    var player: AnimationPlayer = model.find_children("*", "AnimationPlayer", true, false)[0]
    var mesh: MeshInstance3D = model.find_children("*", "MeshInstance3D", true, false)[0]
    assert(skeleton.get_bone_count() == 95)
    assert(mesh.skin != null)
    var names = player.get_animation_list()
    assert(names.size() >= 10)
    for clip in names:
        if clip == "RESET":
            continue
        var animation = player.get_animation(clip)
        assert(animation.length > 0)
        player.play(clip)
        player.seek(0, true)
        var pose: Array[Transform3D] = []
        for i in skeleton.get_bone_count():
            pose.append(skeleton.get_bone_pose(i))
        var moved := false
        for factor in [0.23, 0.48, 0.73]:
            player.seek(animation.length * factor, true)
            for i in skeleton.get_bone_count():
                if not pose[i].is_equal_approx(skeleton.get_bone_pose(i)):
                    moved = true
        assert(moved, "No changing skeletal pose in " + clip)
        print("PASS ", clip, " skeletal pose changes")
    print("PASS Godot imported skinned mesh, ", skeleton.get_bone_count(), " bones, ", names.size(), " clips")
    quit(0)
