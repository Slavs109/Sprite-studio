extends Control
## The library to try out: everyone, everything they can wear, hold and do, on any ground.
const Library := preload("res://addons/sprite_rigs/library.gd")
const Stage := preload("res://demo/stage.gd")
const Bones := preload("res://demo/bones.gd")
const PANEL := 452.0
const ORDER := ["hat", "face", "beard", "torso", "arms", "legs", "boots", "armour", "pauldron", "belt", "apron", "mantle", "scarf", "cape", "back", "pouch", "offhand", "tool"]

var stage := Stage.new()
var tabs := HBoxContainer.new()
var pages := {}
var page := "Who"
var note := Label.new()
var perf := Label.new()
var who := "villager"
var animal_view := false
var doing := "idle"
var walking := false            ## do it with the upper body while walking
var tour := -1.0
var _tour_i := 0
var _acc := [0.0, 0, 0.0]
var _hits := 0

func _ready() -> void:
	Library.open()
	var th := Theme.new()
	th.default_font_size = 19
	for state in ["normal", "hover", "pressed", "disabled"]:
		var b := StyleBoxFlat.new()
		b.bg_color = {"normal": Color("f4e6c8"), "hover": Color("fff2d8"), "pressed": Color("e8a848"), "disabled": Color("c8bca4")}[state]
		b.border_color = Color("3a2a20")
		b.set_border_width_all(2)
		b.set_corner_radius_all(7)
		b.content_margin_left = 9
		b.content_margin_right = 9
		b.content_margin_top = 6
		b.content_margin_bottom = 6
		th.set_stylebox(state, "Button", b)
	th.set_stylebox("focus", "Button", StyleBoxEmpty.new())
	for c in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "font_hover_pressed_color"]:
		th.set_color(c, "Button", Color("2c1e18"))
	th.set_color("font_color", "Label", Color("2c1e18"))
	theme = th
	add_child(stage)
	var bones := Bones.new()
	bones.stage = stage
	stage.add_child(bones)
	bones.z_index = 5
	var side := PanelContainer.new()
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color("e2cfa6")
	bg.border_color = Color("3a2a20")
	bg.border_width_left = 3
	bg.set_content_margin_all(10)
	side.add_theme_stylebox_override("panel", bg)
	add_child(side)
	side.set_anchors_and_offsets_preset(PRESET_RIGHT_WIDE)
	side.offset_left = -PANEL
	stage.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	stage.offset_right = -PANEL
	var col := VBoxContainer.new()
	side.add_child(col)
	col.add_child(tabs)
	for t in ["Who", "Wear", "Do", "World", "Test"]:
		var b := _button(t, func(): open(t))
		b.toggle_mode = true
		b.size_flags_horizontal = SIZE_EXPAND_FILL
		b.name = t
		tabs.add_child(b)
		var scroll := ScrollContainer.new()
		scroll.size_flags_vertical = SIZE_EXPAND_FILL
		scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
		var box := VBoxContainer.new()
		box.size_flags_horizontal = SIZE_EXPAND_FILL
		scroll.add_child(box)
		col.add_child(scroll)
		pages[t] = scroll
	note.position = Vector2(14, 10)
	note.add_theme_font_size_override("font_size", 22)
	stage.add_child(note)
	perf.position = Vector2(14, 40)
	perf.add_theme_font_size_override("font_size", 16)
	stage.add_child(perf)
	stage.rig.struck.connect(func(_p): _hits += 1)
	stage.rig.activity_finished.connect(func(id): if doing == id and not stage.rig.figure.info(id).get("hold", false): doing = "idle")
	choose("villager")
	open("Who")
	if OS.has_feature("bench") or OS.get_cmdline_user_args().has("--bench"):
		var b: Node = preload("res://demo/bench.gd").new()
		b.demo = self
		add_child(b)

func _button(text: String, f: Callable, on := false) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(44, 44)
	b.mouse_filter = MOUSE_FILTER_PASS
	if on:
		b.toggle_mode = true
		b.set_pressed_no_signal(true)
	b.pressed.connect(f)
	return b

func open(t: String) -> void:
	page = t
	for p in pages:
		pages[p].visible = p == t
		(tabs.get_node(p) as Button).set_pressed_no_signal(p == t)
	fill()

func _flow(title: String, names: Array, current, f: Callable) -> void:
	var box: VBoxContainer = pages[page].get_child(0)
	var l := Label.new()
	l.text = title
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	box.add_child(l)
	var flow := HFlowContainer.new()
	box.add_child(flow)
	for n in names:
		var on: bool = current.has(n) if current is Array else n == current
		flow.add_child(_button(str(n).trim_prefix("gear.").replace("_", " "), func(): f.call(n); fill(), on))

func fill() -> void:
	var box: VBoxContainer = pages[page].get_child(0)
	for c in box.get_children():
		box.remove_child(c)
		c.queue_free()
	var r := stage.rig
	match page:
		"Who":
			_flow("People", Library.data["humans"]["figures"].keys(), who, choose)
			_flow("Animals", Library.catalog["animals"].keys(), who, choose)
			if r.is_animal():
				var c: Dictionary = Library.catalog["animals"][who]
				_flow("Breed", c["breeds"].keys(), r.variety.get("breed"), _vary.bind("breed"))
				_flow("Age", Library.catalog["animal_ages"].keys(), r.age, r.apply_age)
				_flow("Sex", ["female", "male"], r.variety.get("sex", "female"), _vary.bind("sex"))
				_flow("Coat", c["coats"], r.variety.get("coat", "natural"), _vary.bind("coat"))
				_flow("Marking", ["natural"] + c["markings"], r.variety.get("marking", "natural"), _vary.bind("marking"))
			else:
				_flow("Age", Library.catalog["human_ages"].keys(), r.age, r.apply_age)
		"Wear":
			if r.is_animal():
				var c: Dictionary = Library.catalog["animals"][who]
				_flow("Tack and dress (tap to put on or take off)", c["gear"].keys(), r.variety.get("gear", []), func(g):
					if r.variety.get("gear", []).has(g): r.unequip(g)
					else: r.equip(g))
			else:
				box.add_child(_button("Mix an outfit", func(): mix(); fill()))
				box.add_child(_button("Back to %s's own" % who.replace("_", " "), func(): r.person(who, {}, r.age); fill()))
				for s in ORDER:
					if Library.catalog["slots"].has(s):
						_row(box, s)
				_colors(box, "skin", Library.catalog["skin"])
				_colors(box, "hair", Library.catalog["hair"])
				_colors(box, "cloth", Library.catalog["cloth"])
		"Do":
			var clips: Array = Library.catalog["animals"][who]["clips"] if r.is_animal() else Library.clips["humans"].keys()
			_flow("Activity", clips, doing, act)
			if not r.is_animal():
				var b := _button("While walking (upper body)", func(): walking = not walking; act(doing); fill(), walking)
				b.toggle_mode = true
				box.add_child(b)
				var t := _button("Bring the right tool", func(): r.own_tool = not r.own_tool; fill(), r.own_tool)
				t.toggle_mode = true
				box.add_child(t)
			_slider(box, "Speed of time", 0.1, 2.0, stage.rate, func(v): stage.rate = v)
			box.add_child(_button("Go on" if stage.paused else "Pause", func(): stage.paused = not stage.paused; fill()))
			if stage.paused:
				_slider(box, "Moment", 0.0, 1.0, r.figure.phase, func(v): r.figure.pose_at(r.figure.clip, v); r.queue_redraw())
			box.add_child(_button("Turn round", func(): r.facing = -r.facing; stage.refresh()))
		"World":
			_flow("Ground (feet find it by IK)", Stage.SHAPES, Stage.SHAPES[stage.shape], func(n): stage.set_shape(Stage.SHAPES.find(n)))
			_slider(box, "Wind (cloaks, hair, ears, tails)", -200.0, 200.0, r.figure.wind.x, func(v): r.figure.wind = Vector2(v, 0))
			_slider(box, "Zoom", 0.5, 2.5, stage.zoom, func(v): stage.zoom = v; stage.place())
			var a := _button("Aim tools: drag the mark", func(): stage.aim = not stage.aim; stage.refresh(); fill(), stage.aim)
			a.toggle_mode = true
			box.add_child(a)
			var b := _button("Show the bones", func(): stage.bones = not stage.bones; fill(), stage.bones)
			b.toggle_mode = true
			box.add_child(b)
			_flow("Detail (0 all, 1 no springs, 2 twelve poses a second)", [0, 1, 2], r.figure.lod, func(n): r.figure.lod = n)
		"Test":
			var b := _button("Stop the tour" if tour >= 0.0 else "Tour of everything", func(): tour = -1.0 if tour >= 0.0 else 0.0; _tour_i = 0; fill(), tour >= 0.0)
			b.toggle_mode = true
			box.add_child(b)
			_flow("Crowd (watch the milliseconds)", [0, 12, 30, 60, 120], stage.crowd.size(), func(n): stage.show_modular(""); stage.set_crowd(n))
			_flow("Modular Char (MIT) wearing our parts", ["off"] + Library.data["humans"]["figures"].keys(), "off" if stage.modular_who == "" else stage.modular_who, func(n):
				stage.set_crowd(0)
				stage.show_modular("" if n == "off" else n))
			if stage.modular != null:
				_flow("Its own animations", Array(stage.modular.get_animation_names()) + ["attack"], "", func(n):
					if n == "attack": stage.modular.attack()
					else: stage.modular.play_animation(n))

func _slider(box: Control, text: String, lo: float, hi: float, now: float, f: Callable) -> void:
	var l := Label.new()
	l.text = text
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	box.add_child(l)
	var s := HSlider.new()
	s.min_value = lo
	s.max_value = hi
	s.step = (hi - lo) / 200.0
	s.value = now
	s.custom_minimum_size.y = 40
	s.value_changed.connect(f)
	box.add_child(s)

func worn(s: String):
	var slots: Dictionary = stage.rig.figure.slots
	if s in ["arms", "legs", "boots"]:
		var id: String = slots.get(s.trim_suffix("s") + "_l", "")
		return null if id == "" else id.trim_suffix("_l")
	return slots.get(s)

func _row(box: Control, s: String) -> void:
	var list: Array = ([] if s in ["face", "torso", "arms"] else [null]) + Library.catalog["slots"][s]
	var i := maxi(0, list.find(worn(s)))
	var row := HBoxContainer.new()
	var go := func(d: int):
		stage.rig.equip(s, list[posmod(i + d, list.size())])
		fill()
	var l := Label.new()
	l.text = s
	l.custom_minimum_size.x = 92
	row.add_child(l)
	row.add_child(_button("<", go.bind(-1)))
	var n := Label.new()
	n.text = "nothing" if list[i] == null else str(list[i]).trim_prefix("gear.").replace("_", " ").replace(".", ": ")
	n.size_flags_horizontal = SIZE_EXPAND_FILL
	n.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	n.clip_text = true
	row.add_child(n)
	row.add_child(_button(">", go.bind(1)))
	box.add_child(row)

func _colors(box: Control, zone: String, list: Array) -> void:
	var row := HFlowContainer.new()
	var l := Label.new()
	l.text = zone
	l.custom_minimum_size.x = 56
	row.add_child(l)
	for c in [null] + list:
		var b := _button("-" if c == null else "", func():
			if c == null: stage.rig.paint.erase(zone)
			else: stage.rig.paint[zone] = Color(c)
			stage.rig._dress())
		if c != null:
			for st in ["normal", "hover", "pressed"]:
				var x := theme.get_stylebox("normal", "Button").duplicate() as StyleBoxFlat
				x.bg_color = Color(c)
				b.add_theme_stylebox_override(st, x)
		row.add_child(b)
	box.add_child(row)

func choose(id: String) -> void:
	who = id
	stage.set_crowd(0)
	stage.show_modular("")
	var r := stage.rig
	if Library.catalog["animals"].has(id):
		r.animal(id, {"breed": Library.catalog["animals"][id]["breeds"].keys()[0]})
	else:
		r.person(id)
	stage.place()
	act("idle")

func _vary(value: String, key: String) -> void:
	stage.rig.variety[key] = value
	stage.rig._dress()
	stage.place()

func act(id: String) -> void:
	doing = id
	var r := stage.rig
	if r.figure.info(id).get("move", false):
		r.figure.over("")
		r.set_motion(id)
	elif walking and not r.is_animal() and id != "idle":
		r.set_motion("walk")
		r.play_activity(id, true)
	else:
		r.play_activity(id)
	stage.refresh()

func mix() -> void:
	var w := {}
	for s in ORDER:
		if s == "tool" or not Library.catalog["slots"].has(s):
			continue
		var list: Array = Library.catalog["slots"][s].filter(func(p): return not (p.begins_with("orc") or p.begins_with("skeleton") or p.begins_with("goblin")))
		if list.is_empty() or s == "face":
			continue
		if s in ["torso", "arms", "legs", "hat"] or randf() < 0.22:
			w[s] = list.pick_random()
		else:
			w[s] = null
	stage.rig.person(who, w, stage.rig.age, stage.rig.paint)

func _tour(dt: float) -> void:
	tour -= dt
	if tour > 0.0:
		return
	tour = 1.6
	var all: Array = Library.data["humans"]["figures"].keys() + Library.catalog["animals"].keys()
	var id: String = all[_tour_i % all.size()]
	choose(id)
	var r := stage.rig
	if r.is_animal():
		var breeds: Array = Library.catalog["animals"][id]["breeds"].keys()
		_vary(breeds[(_tour_i / all.size()) % breeds.size()], "breed")
	elif _tour_i >= all.size():
		mix()
	var clips: Array = Library.catalog["animals"][id]["clips"] if r.is_animal() else Library.clips["humans"].keys()
	act(clips[(_tour_i * 5 + 1) % clips.size()])
	_tour_i += 1

func _process(dt: float) -> void:
	if tour >= 0.0:
		_tour(dt)
	_acc[0] += dt
	_acc[1] += 1
	_acc[2] = maxf(_acc[2], dt)
	if _acc[0] >= 0.5:
		perf.text = "%d fps, slowest frame %.0f ms" % [roundi(_acc[1] / _acc[0]), _acc[2] * 1000.0]
		_acc = [0.0, 0, 0.0]
	if stage.modular != null:
		note.text = "Modular Char: " + stage.modular_who.replace("_", " ")
	elif not stage.crowd.is_empty():
		note.text = "%d figures" % stage.crowd.size()
	else:
		var f := stage.rig.figure
		note.text = "%s   %s%s" % [who.replace("_", " "), f.clip, "" if f.overlay == "" else " + " + f.overlay]
