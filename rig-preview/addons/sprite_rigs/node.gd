extends Node2D
class_name SpriteRig
## A person or an animal to put in a scene. Feet on the node's origin.
##   var r := SpriteRig.new(); r.person("knight"); r.play_activity("attack")
##   r.animal("dog", {"breed": "corgi", "age": "juvenile"}); r.set_motion("run")
signal struck(place: Vector2)          ## a tool or a blow landed there (global)
signal activity_finished(id: String)
const Figure := preload("figure.gd")
const Fx := preload("fx.gd")
const Library := preload("library.gd")

@export var zoom := 1.0
@export var facing := 1.0
@export var shadow := true
@export var effects := true
var figure := Figure.new()
var fx := Fx.new()
var who := ""
var variety := {}               ## of an animal
var wear := {}                  ## of a person
var paint := {}
var age := "adult"
var tool = ""                   ## "" the figure's own, null none
var own_tool := true            ## an activity brings the tool it needs
var arrows: Array = []
var _hung := {}                 ## bone -> nodes that go with it
var _hits := 0
var _fetched = null
var _told := false

func person(id: String, wear_ := {}, age_ := "adult", paint_ := {}, tool_ = "") -> void:
	who = id
	wear = wear_.duplicate()
	age = age_
	paint = paint_.duplicate()
	tool = tool_
	_fetched = null
	_dress()

func animal(species: String, variety_ := {}) -> void:
	who = species
	variety = variety_.duplicate()
	age = variety.get("age", "adult")
	_fetched = null
	figure.kind = "animals"
	_dress()

func is_animal() -> bool:
	return who in Library.catalog["animals"]

func _dress() -> void:
	Library.open()
	if is_animal():
		variety["age"] = age
		figure.dress_animal(who, variety)
	else:
		figure.dress_human(who, wear, age, paint, tool if _fetched == null else null if _fetched == "none" else _fetched)
	if not Library.clips[figure.kind].has(figure.clip):
		figure.play("idle")
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	queue_redraw()

## A part, or null to go without it; "arms", "legs" and "boots" are pairs. Animals take whole pieces: equip("saddle").
func equip(slot: String, part = null) -> void:
	if is_animal():
		var gear: Array = variety.get("gear", []).duplicate()
		if not gear.has(slot):
			gear.append(slot)
		variety["gear"] = gear
	elif slot == "tool":
		tool = part
		_fetched = null
	else:
		wear[slot] = part
	_dress()

func unequip(slot: String) -> void:
	if is_animal():
		variety["gear"] = variety.get("gear", []).filter(func(g): return g != slot)
	elif slot == "tool":
		tool = null
		_fetched = null
	else:
		wear[slot] = null
	_dress()

func apply_age(profile: String) -> void:
	age = profile
	_dress()

## idle, walk, run (and fly): speed along the ground in units of the figure, 0 for its natural pace.
func set_motion(id: String, speed := 0.0) -> void:
	_fetch(id)
	figure.play(id)
	figure.speed = 0.0 if not figure.info(id).get("move", false) else speed if speed > 0.0 else natural(id)

func natural(id: String) -> float:
	var c := figure.info(id)
	return figure.stride(id) / c["dur"] * figure.pace if c.get("stride", 0.0) > 0.0 else (150.0 if id == "fly" else 0.0)

## Something done on the spot, or with moving = true with the upper body while the legs go on walking.
func play_activity(id: String, moving := false) -> void:
	_fetch(id)
	if moving and figure.kind == "humans":
		figure.over(id)
		return
	figure.over("")
	figure.speed = 0.0
	figure.play(id, true)

func _fetch(id: String) -> void:
	if figure.kind != "humans" or not own_tool:
		return
	var c := figure.info(id)
	var want = null
	if c.has("gear"):
		want = "gear." + c["gear"]
		var has: String = figure.slots.get("tool", "")
		if id == "attack" and has in ["gear.sword", "gear.wood_sword", "gear.dagger", "gear.bone_sword", "gear.battle_axe", "gear.axe", "gear.hammer"]:
			want = has
		if id == "cast" and has in ["gear.healer_staff", "gear.magic_staff"]:
			want = has
	elif c.get("empty", false):
		want = "none"
	if want != _fetched:
		_fetched = want
		figure.hold(null if want == "none" else want if want != null else (Library.data["humans"]["figures"][who]["tool"] if tool is String and tool == "" else tool))

## Hangs a node on a bone; it moves and turns with it.
func attach(bone: String, node: Node2D) -> void:
	if not figure.at.has(bone):
		push_error("No such bone: " + bone)
		return
	if node.get_parent() == null:
		add_child(node)
	_hung.get_or_add(bone, []).append(node)

func detach(node: Node2D) -> void:
	for b in _hung:
		_hung[b].erase(node)

func bone_place(bone: String) -> Vector2:
	return _xf() * figure.spot(bone)

func _xf() -> Transform2D:
	return figure.transform(Vector2.ZERO, zoom, facing < 0.0)

func _process(dt: float) -> void:
	step(dt)

func step(dt: float) -> void:
	if figure.points.is_empty():
		return
	var id: String = figure.clip
	figure.advance(dt)
	if figure.clip != id or (figure.finished and not _told):        # it went on by itself, or stays as it ended
		_told = figure.finished
		activity_finished.emit(id)
	elif not figure.finished:
		_told = false
	var xf := _xf()
	if figure.hits != _hits:
		_hits = figure.hits
		var c := figure.info(figure.overlay if figure.overlay != "" else id)
		var place := xf * figure.tip()
		if effects:
			if c.has("dust"):
				fx.burst(c["dust"], place, facing)
			elif id == "cast" or figure.overlay == "cast":
				fx.burst("magic", place, facing)
		if "shoot" in [id, figure.overlay]:
			arrows.append([xf * figure.spot("nock"), Vector2(620.0 * facing, -60.0) * zoom, 0.0])
		struck.emit(to_global(place))
	if effects:
		var c := figure.info()
		if c.has("emit") and figure.phase >= c["emit"][0] and figure.phase <= c["emit"][1]:
			var from: Vector2 = figure.spot("head") + Vector2(20, -46) if c["emit"][2] == "zzz" else figure.tip()
			fx.stream(c["emit"][2], xf * from, dt, facing)
		fx.advance(dt)
	for i in range(arrows.size() - 1, -1, -1):
		var a: Array = arrows[i]
		a[2] += dt
		a[1].y += 260.0 * zoom * dt
		a[0] += a[1] * dt
		if a[2] > 0.9:
			arrows.remove_at(i)
	for b in _hung:
		if figure.at.has(b):
			for n in _hung[b]:
				if is_instance_valid(n):
					n.position = xf * figure.spot(b)
					n.rotation = figure.W[figure.at[b]] * signf(facing)
	queue_redraw()

func _draw() -> void:
	if figure.points.is_empty():
		return
	var g: float = figure._g(0.0) if figure.ground.is_valid() else 0.0
	var k: float = zoom * figure.size
	if shadow:
		var up: float = clampf(-(figure.P[figure.at["pelvis"]].y - figure.rest[figure.at["pelvis"]].y) / 120.0, 0.0, 0.7) if figure.info().get("air", false) else 0.0
		var half: float = (52.0 if figure.kind == "humans" else 0.62 * absf(figure.rest[figure.at["head"]].x) + 34.0) * k * figure.scales[""].x
		if absf(figure.W[0]) > 0.6:
			half *= 1.9
		draw_set_transform(Vector2(0.0, g * k), 0.0, Vector2(1.0, 0.16))
		draw_circle(Vector2.ZERO, half * (1.0 - up * 0.5), Color(0.08, 0.1, 0.14, 0.24 * (1.0 - up)))
		draw_set_transform(Vector2.ZERO)
	figure.draw(get_canvas_item(), _xf(), Color.WHITE)
	RenderingServer.canvas_item_add_set_transform(get_canvas_item(), Transform2D.IDENTITY)
	var c := figure.info()
	if c.has("line") and figure.phase > c["line"][0] and figure.phase < c["line"][1]:
		var from := _xf() * figure.tip()
		var to := Vector2(from.x + 46.0 * k * signf(facing), (g + 6.0 + 3.0 * sin(figure._time * 3.0)) * k)
		var pts := PackedVector2Array()
		for i in 9:
			var u := i / 8.0
			pts.append(from.lerp(to, u) + Vector2(0.0, 14.0 * k * 4.0 * u * (1.0 - u)))
		draw_polyline(pts, Color(0.95, 0.95, 0.95), 1.4 * maxf(k, 0.7), true)
		draw_circle(to, 6.5 * k, Color("17131a"))
		draw_circle(to, 4.6 * k, Color("e0483c"))
	for a in arrows:
		var d: Vector2 = a[1].normalized() * 46.0 * k
		draw_line(a[0], a[0] + d, Color("17131a"), 7.0 * k)
		draw_line(a[0], a[0] + d, Color("b07840"), 3.0 * k)
	fx.draw(self, k)
