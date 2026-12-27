extends SceneTree
func _initialize():
    call_deferred("verify")
func verify():
    for path in ["res://frontier-citizen.glb","res://frontier-citizen-close.glb","res://frontier-citizen-standard.glb"]:
        verify_model(path)
    quit()
func verify_model(path):
    print("MODEL ",path)
    var packed=load(path)
    assert(packed is PackedScene)
    var model=packed.instantiate()
    root.add_child(model)
    var skeleton: Skeleton3D=model.find_children("*","Skeleton3D",true,false)[0]
    var player: AnimationPlayer=model.find_children("*","AnimationPlayer",true,false)[0]
    assert(skeleton.get_bone_count()==95)
    var found_pbr=false
    for mesh in model.find_children("*","MeshInstance3D",true,false):
        for i in mesh.mesh.get_surface_count():
            var material=mesh.get_active_material(i)
            if material != null and "Peasant UV PBR" in material.resource_name:
                assert(material.albedo_texture != null)
                assert(material.normal_enabled and material.normal_texture != null)
                if material is ORMMaterial3D:
                    assert(material.orm_texture != null and material.ao_enabled)
                else:
                    assert(material.roughness_texture != null and material.metallic_texture != null)
                    assert(material.ao_enabled and material.ao_texture != null)
                print("PASS imported PBR base color, tangent normal, roughness, metallic and occlusion")
                found_pbr=true
    assert(found_pbr)
    var names=player.get_animation_list()
    assert(names.size()==10)
    for clip in names:
        player.play(clip)
        var length=player.get_animation(clip).length
        player.seek(0,true)
        var poses=[]
        for i in skeleton.get_bone_count():poses.append(skeleton.get_bone_pose(i))
        var moved=false
        for f in [0.25,0.50,0.75]:
            player.seek(length*f,true)
            for i in skeleton.get_bone_count():
                if not poses[i].is_equal_approx(skeleton.get_bone_pose(i)):moved=true
        assert(moved)
        print("PASS animation ",clip)
    model.queue_free()
