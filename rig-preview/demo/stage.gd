extends Control
## Where the demo's figures stand: ground that scrolls under a walker, a target to strike, bones on show, a crowd, Modular Char.
const Library := preload("res://addons/sprite_rigs/library.gd")
const Modular := preload("res://addons/sprite_rigs/modular.gd")
const SHAPES := ["Flat", "Slope up", "Slope down", "Hills", "Steps"]
const SHOW := 1.35              ## of a grown person at zoom 1

var rig := SpriteRig.new()
var crowd: Array = []
var modular: ModularChar
var modular_who := ""
var shape := 0
var travel := 0.0
var zoom := 1.0
var bones := false
var aim := false
var aim_at := Vector2(130, -60)
var paused := false
var rate := 1.0
var frame_ms := 0.0
var _drag := false

func _ready() -> void:
	clip_contents = true
	add_child(rig)
	rig.process_mode = Node.PROCESS_MODE_DISABLED       # stepped from here, for pause and slow motion
	resized.connect(place)
	place()

func place() -> void:
	rig.position = Vector2(size.x * 0.46, floor_y())
	rig.zoom = view()
	if modular != null:
		modular.position = Vector2(size.x * 0.46, floor_y() - _modular_lift)
	for i in crowd.size():
		crowd[i].position = _spot(i)
	queue_redraw()

func floor_y() -> float:
	return size.y * 0.8

## The smaller the animal the closer the look; the sizes among them stay right in the crowd.
func view() -> float:
	var tall := 236.0
	if rig.is_animal():
		rig.figure.pose_at("idle", 0.0)
		var e := rig.figure.extent()
		tall = maxf(236.0 * 0.62, maxf(e.size.y, e.size.x * 0.8)) * rig.figure.size
	return SHOW * zoom * minf(236.0 / tall, 3.2) if rig.is_animal() else SHOW * zoom

func height(x: float) -> float:         # of the ground, stage pixels, down is positive
	match shape:
		1: return -x * 0.22
		2: return x * 0.22
		3: return -26.0 * sin(x / 110.0) - 12.0 * sin(x / 47.0 + 1.0)
		4: return -26.0 * floorf(x / 150.0 + 0.4)
	return 0.0

func set_shape(i: int) -> void:
	shape = i
	refresh()

func refresh() -> void:
	var f := rig.figure
	f.ground = Callable() if shape == 0 else func(x: float) -> float:
		var k := rig.zoom * rig.figure.size         # not f: the figure would hold itself
		return (height(travel + x * k * rig.facing) - height(travel)) / k
	f.target = aim_at if aim else null
	queue_redraw()

func show_modular(id: String) -> void:
	if modular != null:
		modular.queue_free()
		modular = null
	modular_who = id
	rig.visible = id == "" and crowd.is_empty()
	if id == "":
		return
	modular = Modular.make(id)
	modular.scale = Vector2.ONE * SHOW / Modular.UNIT
	add_child(modular)
	Modular.ready(modular)
	modular.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_modular_lift = modular.get_node("Rig/ShadowMarker").position.y * modular.scale.y
	modular.play_animation("idle")
	place()

var _modular_lift := 0.0

func set_crowd(n: int) -> void:
	while crowd.size() > n:
		crowd.pop_back().queue_free()
	var people: Array = Library.data["humans"]["figures"].keys()
	var animals: Array = Library.catalog["animals"].keys()
	while crowd.size() < n:
		var r := SpriteRig.new()
		var i := crowd.size()
		r.zoom = 0.42
		add_child(r)
		if i % 3 == 2:
			var sp: String = animals[(i / 3) % animals.size()]
			var breeds: Array = Library.catalog["animals"][sp]["breeds"].keys()
			r.animal(sp, {"breed": breeds[(i / 27) % breeds.size()], "sex": ["female", "male"][i % 2]})
			var acts: Array = Library.catalog["animals"][sp]["clips"].filter(func(c): return c not in ["hurt", "attack", "takeoff", "land", "walk", "run", "fly"])
			if i % 2 == 0:
				r.set_motion("walk")
			else:
				r.play_activity(acts[i % acts.size()])
		else:
			r.person(people[i % people.size()], {}, ["adult", "adult", "elder", "teen", "child"][i % 5])
			var acts: Array = Library.clips["humans"].keys().filter(func(c): return Library.clips["humans"][c]["loop"])
			var id: String = acts[(i * 7) % acts.size()]
			if Library.clips["humans"][id].get("move", false):
				r.set_motion(id)
			else:
				r.play_activity(id)
		r.figure.phase = fposmod(i * 0.37, 1.0)
		r.facing = 1.0 if i % 4 < 2 else -1.0
		crowd.append(r)
	rig.visible = n == 0 and modular == null
	place()

func _spot(i: int) -> Vector2:
	var cols := maxi(4, int(ceil(sqrt(crowd.size() * size.x / maxf(size.y, 1.0)))))
	var rows := int(ceil(float(crowd.size()) / cols))
	return Vector2((i % cols + 0.5 + 0.25 * ((i / cols) % 2)) * size.x / (cols + 0.3), size.y * (0.24 + 0.72 * (i / cols) / maxf(1.0, rows - 0.99)))

func _process(dt: float) -> void:
	var f := rig.figure
	if paused or not rig.visible:
		return
	rig.step(dt * rate)
	if f.speed != 0.0:
		travel += f.speed * dt * rate * rig.zoom * f.size * rig.facing
	queue_redraw()

func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color("9cc4b8"))
	draw_rect(Rect2(0, 0, size.x, size.y * 0.5), Color("b4d6cc"))
	if not crowd.is_empty():
		draw_rect(Rect2(Vector2.ZERO, size), Color("84b07c"))
		return
	var y := floor_y()
	var x0 := rig.position.x
	var from := travel - x0
	var top := PackedVector2Array()
	for i in int(size.x / 6.0) + 2:
		top.append(Vector2(i * 6.0, y + height(from + i * 6.0) - height(travel)))
	var earth := top.duplicate()
	earth.append(Vector2(size.x + 12.0, size.y + 400.0))
	earth.append(Vector2(-6.0, size.y + 400.0))
	draw_colored_polygon(earth, Color("7ba86c"))
	draw_polyline(top, Color("4f7a4c"), 5.0)
	var i0 := floori(from / 90.0)
	for i in range(i0, i0 + int(size.x / 90.0) + 2):      # tufts, so that one sees it move
		var x := i * 90.0 + 23.0 * sin(i * 2.3) - from
		var g := y + height(from + x) - height(travel)
		for b in 3:
			draw_line(Vector2(x + b * 5.0, g), Vector2(x + b * 8.0 - 4.0, g - 13.0 - 4.0 * (b % 2)), Color("4f7a4c"), 3.0)
	if aim and modular == null:
		var p := rig.position + rig._xf() * aim_at
		draw_circle(p, 13.0, Color("17131a"))
		draw_circle(p, 10.0, Color("e0483c"))
		draw_circle(p, 5.0, Color.WHITE)

func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		_drag = e.pressed
	if (e is InputEventMouseMotion and _drag) or (e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT):
		var p: Vector2 = rig._xf().affine_inverse() * (e.position - rig.position)
		if aim:
			aim_at = p
			rig.figure.target = p
		else:           # look where the finger is
			rig.figure.look = clampf((p - rig.figure.spot("head")).angle() if p.x > 0.0 else 0.0, -0.35, 0.35)
	elif e is InputEventMouseButton and not e.pressed:
		rig.figure.look = 0.0
