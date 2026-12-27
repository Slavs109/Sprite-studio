extends Node3D
func _ready():
    var animal = preload("res://frontier-fox.glb").instantiate()
    add_child(animal)
    var player: AnimationPlayer = animal.find_child("AnimationPlayer",true,false)
    if not player:
        push_error("AnimationPlayer missing"); get_tree().quit(1); return
    var clips = player.get_animation_list()
    print("CLIPS: ",clips)
    for clip in ["Survey","Walk","Run"]:
        if not player.has_animation(clip):
            push_error("Missing "+clip); get_tree().quit(1); return
        player.play(clip); player.advance(0.25)
        print("PLAYED: ",clip," ",player.current_animation_position)
    player.play("Survey")
    var env = WorldEnvironment.new(); env.environment = Environment.new()
    env.environment.background_mode=Environment.BG_COLOR; env.environment.background_color=Color("637368")
    env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR; env.environment.ambient_light_color=Color("b7c3d0"); env.environment.ambient_light_energy=0.5;add_child(env)
    var ground=MeshInstance3D.new(); ground.mesh=PlaneMesh.new(); ground.mesh.size=Vector2(15,15); var m=StandardMaterial3D.new();m.albedo_color=Color("57634a");ground.material_override=m;add_child(ground)
    var light=DirectionalLight3D.new(); light.rotation_degrees=Vector3(-42,-38,0);light.light_color=Color("ffd9b1");light.light_energy=1.7;light.shadow_enabled=true;add_child(light)
    var fill=DirectionalLight3D.new();fill.rotation_degrees=Vector3(-30,145,0);fill.light_color=Color("bacfee");fill.light_energy=0.6;add_child(fill)
    var cam=Camera3D.new();add_child(cam);cam.position=Vector3(2.2,1.1,2.6);cam.look_at(Vector3(0,0.45,0));cam.projection=Camera3D.PROJECTION_ORTHOGONAL;cam.size=1.8;cam.current=true
    if DisplayServer.get_name()=="headless": get_tree().quit(0); return
    await get_tree().create_timer(0.5).timeout
    if "--capture" in OS.get_cmdline_user_args():
        await RenderingServer.frame_post_draw
        get_viewport().get_texture().get_image().save_png("res://fox-engine.png")
        get_tree().quit()
