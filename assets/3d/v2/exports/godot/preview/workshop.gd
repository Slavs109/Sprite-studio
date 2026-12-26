extends Node3D
## Standalone interactive character and animation preview.
@onready var citizen: TinyCitizen = $Citizen
@onready var camera: Camera3D = $Camera3D
@onready var status: Label = $CanvasLayer/Workshop/Controls/Status
@onready var clip_picker: OptionButton = $CanvasLayer/Workshop/Controls/Clips
@onready var role_picker: OptionButton = $CanvasLayer/Workshop/Controls/Roles
@onready var module_picker: OptionButton = $CanvasLayer/Workshop/Controls/Module
var model_paths: Array[String] = []
var angle := 0.2
var elevation := 0.25
var distance := 4.7
var rotating := true
var moving := false

func _ready() -> void:
	citizen.auto_lod = false
	citizen.enable_foot_ik = false
	citizen.position = Vector3.ZERO
	# The preview can load a single GLB passed after -- or a folder of exported GLBs.
	var args := OS.get_cmdline_user_args()
	var directory := ProjectSettings.globalize_path("res://models")
	if args.size() == 0:
		var repo_default := ProjectSettings.globalize_path("res://../../../exports-glb")
		if DirAccess.dir_exists_absolute(repo_default):
			directory = repo_default
	for index in args.size():
		if args[index] == "--model" and index + 1 < args.size():
			model_paths.append(args[index + 1])
		elif args[index] == "--models" and index + 1 < args.size():
			directory = args[index + 1]
	if model_paths.is_empty():
		for file in DirAccess.get_files_at(directory):
			if file.ends_with(".glb"):
				model_paths.append(directory.path_join(file))
	if model_paths.is_empty():
		status.text = "No GLB found. Start with -- --model /path/to/character.glb"
		return
	for path in model_paths:
		role_picker.add_item(path.get_file().get_basename())
	var default := 0
	for index in model_paths.size():
		if model_paths[index].get_file().begins_with("peasant"):
			default = index
			break
	role_picker.select(default)
	role_picker.item_selected.connect(_load_character)
	$CanvasLayer/Workshop/Controls/Play.pressed.connect(func(): _play(false, false))
	$CanvasLayer/Workshop/Controls/Upper.pressed.connect(func(): _play(true, false))
	$CanvasLayer/Workshop/Controls/Face.pressed.connect(func(): _play(false, true))
	$CanvasLayer/Workshop/Controls/Loop.toggled.connect(func(value): if value: _play(false, false))
	$CanvasLayer/Workshop/Controls/Cancel.pressed.connect(func(): citizen.cancel_action())
	$CanvasLayer/Workshop/Controls/Walk.toggled.connect(func(value): moving = value; if not value: citizen.stop_move())
	$CanvasLayer/Workshop/Controls/Spin.toggled.connect(func(value): rotating = value)
	$CanvasLayer/Workshop/Controls/Tint.color_changed.connect(func(color): if module_picker.selected >= 0: citizen.set_tint(StringName(module_picker.get_item_text(module_picker.selected)), color))
	$CanvasLayer/Workshop/Controls/LOD.item_selected.connect(func(level): citizen.set_lod(level))
	$CanvasLayer/Workshop/Controls/Speed.value_changed.connect(func(value): citizen.animation_speed = value)
	_load_character(default)
	_setup_camera()

func _load_character(index: int) -> void:
	if not citizen.set_model_from_glb(model_paths[index]):
		status.text = "Import failed: " + model_paths[index]
		return
	clip_picker.clear()
	for name in citizen.available_clips():
		clip_picker.add_item(name)
	for i in clip_picker.item_count:
		if clip_picker.get_item_text(i) == "idle":
			clip_picker.select(i)
			break
	module_picker.clear()
	for key in citizen.modules:
		module_picker.add_item(String(key))
	status.text = "%s | %s joints | %s clips" % [model_paths[index].get_file(), citizen.rig.get_bone_count(), citizen.available_clips().size()]

func _play(upper: bool, expression: bool) -> void:
	if clip_picker.selected < 0:
		return
	var clip := StringName(clip_picker.get_item_text(clip_picker.selected))
	if expression:
		citizen.play_expression(clip)
	else:
		citizen.play_action(clip, upper, $CanvasLayer/Workshop/Controls/Loop.button_pressed)

func _setup_camera() -> void:
	var pivot := citizen.global_position + Vector3.UP * 0.96
	camera.position = pivot + Vector3(sin(angle), elevation, cos(angle)).normalized() * distance
	camera.look_at(pivot)

func _process(delta: float) -> void:
	if moving:
		citizen.set_move(Vector2(sin(angle), cos(angle)) * 0.65)
		if citizen.position.length() > 2.8:
			citizen.position = Vector3.ZERO
	if rotating:
		angle += delta * 0.28
	_setup_camera()

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
		rotating = false
		angle -= event.relative.x * 0.008
		elevation = clampf(elevation + event.relative.y * 0.004, -0.05, 0.7)
	elif event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_WHEEL_UP:
			distance = maxf(2.2, distance - 0.3)
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			distance = minf(9.0, distance + 0.3)
