extends Node3D
const CLIPS = ["Idle","LookAround","Walk","Trot","Run","Eat","Attack","Hit","Call","Jump","Die"]
const MODELS = [preload("res://frontier-fox-v3-close.glb"),preload("res://frontier-fox-v3-standard.glb")]
func _ready():
    var env=WorldEnvironment.new();env.environment=Environment.new();env.environment.background_mode=Environment.BG_COLOR;env.environment.background_color=Color("817168");env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR;env.environment.ambient_light_color=Color("d6cbbe");env.environment.ambient_light_energy=0.72;add_child(env)
    var ground=MeshInstance3D.new();ground.mesh=PlaneMesh.new();ground.mesh.size=Vector2(15,15);var gm=StandardMaterial3D.new();gm.albedo_color=Color("82776f");ground.material_override=gm;ground.position.y=-0.006;add_child(ground)
    var light=DirectionalLight3D.new();light.rotation_degrees=Vector3(-42,-38,0);light.light_color=Color("f4e7d9");light.light_energy=0.95;light.shadow_enabled=true;add_child(light)
    var fill=DirectionalLight3D.new();fill.rotation_degrees=Vector3(-30,145,0);fill.light_color=Color("d7dde4");fill.light_energy=0.55;add_child(fill)
    var cam=Camera3D.new();add_child(cam);cam.projection=Camera3D.PROJECTION_ORTHOGONAL;cam.size=0.94;cam.current=true
    for idx in range(MODELS.size()):
        var animal=MODELS[idx].instantiate();add_child(animal)
        var player: AnimationPlayer=animal.find_child("AnimationPlayer",true,false)
        if not player: push_error("AnimationPlayer missing");get_tree().quit(1);return
        for clip in CLIPS:
            if not player.has_animation(clip): push_error("Missing "+clip);get_tree().quit(1);return
            player.play(clip);player.advance(0.12);print("LOD",idx," PLAYED: ",clip," ",player.current_animation_position)
        player.play("Idle");player.advance(0.0);player.pause()
        if DisplayServer.get_name()!="headless" and "--capture" in OS.get_cmdline_user_args():
            for view in [{"name":"three-quarter","pos":Vector3(1.35,0.58,1.1)},{"name":"profile","pos":Vector3(2.0,0.4,0.0)},{"name":"front","pos":Vector3(0,0.45,2.0)}]:
                cam.position=view.pos;cam.look_at(Vector3(0,0.28,0));await get_tree().create_timer(0.2).timeout;await RenderingServer.frame_post_draw
                get_viewport().get_texture().get_image().save_png("res://fox-v3-lod%d-%s.png"%[idx,view.name])
        animal.queue_free();await get_tree().process_frame
    get_tree().quit(0)
