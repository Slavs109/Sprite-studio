extends SceneTree
func _initialize():
    call_deferred("verify")
func verify():
    var packed = load("res://Peasant-Polished.glb")
    assert(packed is PackedScene)
    var model = packed.instantiate()
    root.add_child(model)
    var skeleton: Skeleton3D = model.find_children("*", "Skeleton3D", true, false)[0]
    var player: AnimationPlayer = model.find_children("*", "AnimationPlayer", true, false)[0]
    assert(skeleton.get_bone_count() == 95)
    var clips=player.get_animation_list()
    assert(clips.size() == 10)
    for name in clips:
        player.play(name)
        var length=player.get_animation(name).length
        player.seek(0,true)
        var pose=[]
        for b in skeleton.get_bone_count():
            pose.append(skeleton.get_bone_pose(b))
        var changed=false
        for fraction in [0.25,0.5,0.75]:
            player.seek(length*fraction,true)
            for b in skeleton.get_bone_count():
                if not pose[b].is_equal_approx(skeleton.get_bone_pose(b)):
                    changed=true
        assert(changed,name)
        print("PASS ",name)
    quit()
