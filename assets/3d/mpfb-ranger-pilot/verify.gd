extends SceneTree
func _initialize():
    var packed = load("res://Ranger.glb") as PackedScene
    if packed == null:
        push_error("GLB could not load")
        quit(1)
        return
    var node = packed.instantiate()
    root.add_child(node)
    var players = node.find_children("*", "AnimationPlayer", true, false)
    var rigs = node.find_children("*", "Skeleton3D", true, false)
    if players.size() != 1 or rigs.size() != 1:
        push_error("Expected one rig and one animation player")
        quit(2)
        return
    var anim = players[0]
    var names = anim.get_animation_list()
    print("RANGER_RIG ", rigs[0].get_bone_count(), " CLIPS ", names)
    for n in ["Idle","Walk","Guard"]:
        if not anim.has_animation(n):
            push_error("Missing clip "+n)
            quit(3)
            return
        anim.play(n)
        anim.seek(anim.get_animation(n).length * 0.5,true)
    print("RANGER_IMPORT_PASS")
    quit(0)
