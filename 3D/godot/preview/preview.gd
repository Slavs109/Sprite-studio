extends Node3D
## Interactive preview: pick a citizen, a clip and an expression; walk with W A S D, hold Shift to run.

var citizen: Citizen
var names: Array
var clip_box: OptionButton
var job_box: OptionButton
var face_box: OptionButton

func _ready() -> void:
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.22, 0.18, 0.17)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.85, 0.82, 0.85)
	env.environment.ambient_light_energy = 0.45
	add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-45, -35, 0)
	sun.shadow_enabled = true
	sun.light_energy = 0.85
	add_child(sun)
	var floor_body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(40, 1, 40)
	shape.shape = box
	shape.position.y = -0.5
	floor_body.add_child(shape)
	var plane := MeshInstance3D.new()
	plane.mesh = PlaneMesh.new()
	plane.mesh.size = Vector2(40, 40)
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.28, 0.23, 0.19)
	plane.material_override = mat
	floor_body.add_child(plane)
	add_child(floor_body)
	var cam := Camera3D.new()
	cam.position = Vector3(0, 1.7, 4.2)
	cam.rotation_degrees.x = -10
	cam.fov = 38
	add_child(cam)
	var ui := VBoxContainer.new()
	ui.position = Vector2(16, 16)
	var layer := CanvasLayer.new()
	layer.add_child(ui)
	add_child(layer)
	names = CitizenData.professions().keys()
	job_box = _options(ui, "Citizen", names, func(i): spawn(names[i]))
	var clips := CitizenData.clips().keys()
	clip_box = _options(ui, "Animation", clips, func(i): citizen.stop_action(); citizen.play_action(clips[i]))
	var faces := CitizenData.expressions().keys()
	face_box = _options(ui, "Expression", faces, func(i): citizen.set_expression(faces[i]))
	_options(ui, "Faction", ["kingdom", "village", "merchant", "guild", "royal", "undead"],
		func(i): citizen.set_faction(["kingdom", "village", "merchant", "guild", "royal", "undead"][i]))
	spawn("base_peasant")

func _options(parent: Control, title: String, items: Array, on_pick: Callable) -> OptionButton:
	var label := Label.new()
	label.text = title
	parent.add_child(label)
	var box := OptionButton.new()
	for item in items:
		box.add_item(item)
	box.item_selected.connect(on_pick)
	box.focus_mode = Control.FOCUS_NONE
	parent.add_child(box)
	return box

func spawn(job: String) -> void:
	if citizen:
		citizen.free()
	citizen = Citizen.new()
	citizen.profession = job
	add_child(citizen)

func _process(_delta: float) -> void:
	var dir := Vector3(float(Input.is_key_pressed(KEY_D)) - float(Input.is_key_pressed(KEY_A)), 0,
		float(Input.is_key_pressed(KEY_S)) - float(Input.is_key_pressed(KEY_W)))
	if dir.length() > 0:
		citizen.stop_action()
		citizen.rotation.y = lerp_angle(citizen.rotation.y, atan2(dir.x, dir.z), 0.2)
	citizen.set_velocity_wish(dir.normalized() * (Citizen.RUN if Input.is_key_pressed(KEY_SHIFT) else Citizen.WALK))
