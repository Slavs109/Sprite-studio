extends SceneTree
## Headless checks of the runtime:  godot --headless --path rig-preview -s tests/run.gd [-- group ...]
const Library := preload("res://addons/sprite_rigs/library.gd")
const Figure := preload("res://addons/sprite_rigs/figure.gd")
const Modular := preload("res://addons/sprite_rigs/modular.gd")
const Stage := preload("res://demo/stage.gd")
var bad := 0
var good := 0

func check(ok: bool, what: String) -> void:
	if ok:
		good += 1
	else:
		bad += 1
		if bad <= 40:
			print("FAIL ", what)

func sound(f: Figure, what: String) -> bool:
	for p in f.points:
		if not p.is_finite():
			check(false, what + ": a point is not a number")
			return false
	var e := f.extent()
	var ok := f.triangles().size() > 60 and f.points.size() == f.uvs.size() and e.size.y > 24.0 and e.size.length() < 640.0
	check(ok, "%s: %d triangles, extent %s" % [what, f.triangles().size() / 3, e])
	return ok

func human(id: String, wear := {}, age := "adult", tool = "") -> Figure:
	var f := Figure.new()
	f.dress_human(id, wear, age, {}, tool)
	return f

func beast(id: String, v := {}) -> Figure:
	var f := Figure.new()
	f.dress_animal(id, v)
	return f

func _initialize() -> void:
	Library.open()
	var only := OS.get_cmdline_user_args()
	for t in ["clips", "legs", "terrain", "joints", "tools", "wardrobe", "beasts", "motion", "node", "modular", "demo", "speed"]:
		if only.is_empty() or only.has(t):
			var before := bad
			var n := good
			await call("test_" + t)
			print("%-9s %d checks, %d failed" % [t, good + bad - n - before, bad - before])
	print("PASSED" if bad == 0 else "FAILED: %d" % bad)
	quit(1 if bad else 0)

## Everyone through everything they can do, and something has to move in it.
func test_clips() -> void:
	for id in Library.data["humans"]["figures"]:
		var f := human(id)
		for c in Library.clips["humans"]:
			_through(f, id, c)
	for sp in Library.catalog["animals"]:
		var f := beast(sp)
		for c in Library.catalog["animals"][sp]["clips"]:
			_through(f, sp, c)

func _through(f: Figure, who: String, c: String) -> void:
	var first := PackedFloat32Array()
	var turned := {}
	for i in 13:
		f.pose_at(c, i / 12.0)
		if not sound(f, "%s %s %d" % [who, c, i]):
			return
		if i == 0:
			first = f.W.duplicate()
		for b in f.W.size():
			if absf(f.W[b] - first[b]) > 0.004:
				turned[b] = true
	check(turned.size() >= 4, "%s %s: only %d bones turn" % [who, c, turned.size()])

## Soles on the ground and no skating: a planted foot stays where it is while the body goes by.
func test_legs() -> void:
	var all := [human("villager"), human("knight"), human("orc"), human("villager", {}, "child")]
	for sp in Library.catalog["animals"]:
		all.append(beast(sp))
	for f: Figure in all:
		for c in ["walk", "run"]:
			f.play(c, true)
			f._blend = 1.0
			f.speed = f.stride(c) / f.info(c)["dur"]
			var x := 0.0
			var was := {}
			var slid := 0.0
			var planted := 0
			for i in 90:
				f.advance(1.0 / 60.0)
				x += f.speed / 60.0
				for l in f._legs:
					var q: Array = f._legs[l]
					var foot := f.P[q[2]]
					if absf(foot.y - q[8].y) < 0.4:
						planted += 1
						if was.has(l):
							slid = maxf(slid, absf(foot.x + x - was[l]))
						was[l] = foot.x + x
					else:
						was.erase(l)
					check(foot.y < q[8].y + 1.0, "%s %s: %s in the ground" % [f.rig, c, l])
			check(planted > 20, "%s %s: feet never stand" % [f.rig, c])
			check(slid < 2.6, "%s %s: a planted foot slides %.1f a frame" % [f.rig, c, slid])

func test_terrain() -> void:
	for f: Figure in [human("villager"), human("king"), beast("dog"), beast("cow"), beast("horse"), beast("bird")]:
		for g in [func(x): return x * 0.2, func(x): return -x * 0.2, func(x): return 10.0 * sin(x / 30.0)]:
			f.ground = g
			f.pose_at("idle", 0.0)
			for l in f._legs:
				var q: Array = f._legs[l]
				var foot := f.P[q[2]]
				check(absf(foot.y - q[8].y - g.call(foot.x)) < 3.0, "%s %s: %.1f off the slope" % [f.rig, l, foot.y - q[8].y - g.call(foot.x)])
			sound(f, f.rig + " on a slope")
		f.ground = Callable()

## Bones keep their length and what is worn stays where it is fixed.
func test_joints() -> void:
	for id in Library.data["humans"]["figures"]:
		var f := human(id)
		for c in ["dig", "run", "attack", "dance", "sleep", "drink", "shoot"]:
			for i in 9:
				f.pose_at(c, i / 8.0)
				for b in ["forearm_l", "forearm_r", "hand_l", "hand_r", "head", "chest", "tool", "offhand"]:
					var n: int = f.at[b]
					var d := f.P[n].distance_to(f.P[f.par[n]])
					check(absf(d - f.off[n].length()) < 0.05, "%s %s: %s is %.1f from its joint, not %.1f" % [id, c, b, d, f.off[n].length()])
				for l in f._legs:
					var q: Array = f._legs[l]
					check(f.P[q[2]].distance_to(f.P[q[0]]) <= (q[3] + q[4]) * 1.31, "%s %s: leg out of joint" % [id, c])
	var ik := preload("res://addons/sprite_rigs/two_bone_ik.gd")
	for i in 40:
		var to := Vector2.from_angle(i * 0.7) * (6.0 + i)
		var a: Vector2 = ik.angles(to, 24.0, 22.0, 1.0)
		var end := Vector2.from_angle(a.x) * 24.0 + Vector2.from_angle(a.y) * 22.0
		check(end.distance_to(to.limit_length(46.0)) < 0.2 or to.length() < 2.5, "two bones miss %s by %.2f" % [to, end.distance_to(to)])

## At the moment of the blow the tool is where it should land.
func test_tools() -> void:
	for c in Library.clips["humans"]:
		var o: Dictionary = Library.clips["humans"][c]
		if o.has("target") and o.has("hit"):
			for age in ["adult", "elder"]:
				var f := human("villager", {}, age, "gear." + o["gear"])
				f.pose_at(c, o["hit"])
				var goal: Vector2 = Vector2(o["target"][0], o["target"][1]) * f.scales["tool"]
				check(f.tip().distance_to(goal) < 9.0, "%s (%s): the %s lands %.1f away" % [c, age, o["gear"], f.tip().distance_to(goal)])
				f.target = goal + Vector2(6, -14)
				f.pose_at(c, o["hit"])
				check(f.tip().distance_to(f.target) < 9.0, "%s (%s): aimed elsewhere it misses by %.1f" % [c, age, f.tip().distance_to(f.target)])
		if o.get("two", false):
			var f := human("villager", {}, "adult", "gear." + o["gear"])
			for i in 5:
				f.pose_at(c, i / 5.0)
				if f.sockets.has("grip2"):
					var grip: Vector2 = f.P[f.at["tool"]] + (f.sockets["grip2"] - f.sockets["tool"]).rotated(f.W[f.at["tool"]])
					var reach: float = f.off[f.at["forearm_l"]].length() + f.off[f.at["hand_l"]].length()
					if grip.distance_to(f.P[f.at["upper_arm_l"]]) < reach:
						check(f.P[f.at["hand_l"]].distance_to(grip) < 2.0, "%s: the other hand is %.1f off the handle" % [c, f.P[f.at["hand_l"]].distance_to(grip)])
	for id in ["villager", "queen", "blacksmith", "orc"]:
		var f := human(id, {}, "adult", "gear.bread")
		f.pose_at("eat", 0.33)
		check(f.spot("hand_r").distance_to(f.spot("mouth")) < 62.0, "%s: bread stays %.0f from the mouth" % [id, f.spot("hand_r").distance_to(f.spot("mouth"))])

## Every piece of the wardrobe on, worn through a walk, and off again.
func test_wardrobe() -> void:
	for id in ["villager", "queen", "orc"]:
		for age in Library.catalog["human_ages"]:
			var f := human(id, {}, age)
			for s in Library.catalog["slots"]:
				for part in Library.catalog["slots"][s]:
					if s in ["arms", "legs", "boots"]:
						f.dress_human(id, {s: part}, age)
						check(f.slots[s.trim_suffix("s") + "_l"] == part + "_l", "%s not on %s" % [part, id])
					else:
						f.equip(s, part)
						check(f.slots[s] == part, "%s not on %s" % [part, id])
					f.pose_at("walk", 0.3)
					sound(f, "%s %s in %s" % [age, id, part])
					if s not in ["arms", "legs", "boots", "torso", "face"]:
						var n := f.triangles().size()
						f.unequip(s)
						check(f.triangles().size() < n, "%s cannot be taken off" % part)
	for id in Library.data["humans"]["figures"]:
		for age in Library.catalog["human_ages"]:
			for hat in [null, "wizard.hat", "gear.greathelm", "gear.flower_crown"]:
				var f := human(id, {"hat": hat}, age)
				f.pose_at("idle", 0.0)
				sound(f, "%s %s with hat %s" % [age, id, hat])
		var tall := {}
		for age in Library.catalog["human_ages"]:
			var f := human(id, {"hat": null}, age)
			f.pose_at("idle", 0.0)
			tall[age] = f.extent().size.y * f.size
		check(tall["child"] < tall["teen"] and tall["teen"] < tall["adult"], "%s does not grow up: %s" % [id, tall])

func test_beasts() -> void:
	for sp in Library.catalog["animals"]:
		var c: Dictionary = Library.catalog["animals"][sp]
		var looks := {}
		for breed in c["breeds"]:
			for sex in ["female", "male"]:
				for age in Library.catalog["animal_ages"]:
					var f := beast(sp, {"breed": breed, "sex": sex, "age": age, "gear": c["gear"].keys()})
					for id in ["walk", "sleep", "eat"]:
						f.pose_at(id, 0.4)
						sound(f, "%s %s %s %s %s" % [age, sex, breed, sp, id])
					f.pose_at("idle", 0.0)
					looks["%s %s %s %s %.2f %s" % [f.points, f.colors, f.slots, f.uvs.size(), f.size, ""]] = true
			for coat in c["coats"]:
				for m in c["markings"]:
					sound(beast(sp, {"breed": breed, "coat": coat, "marking": m}), "%s %s %s" % [coat, m, breed])
		check(looks.size() == c["breeds"].size() * 6, "%s: %d looks for %d breeds of two sexes and three ages" % [sp, looks.size(), c["breeds"].size()])
		for g in c["gear"]:
			var bare := beast(sp)
			var f := beast(sp, {"gear": [g]})
			check(f.triangles().size() > bare.triangles().size(), "%s does not get %s" % [sp, g])

## Changes of activity blend, cloaks swing and settle, blows count, wind blows.
func test_motion() -> void:
	var f := human("king")
	var last := f.W.duplicate()
	var jump := 0.0
	for i in 300:
		if i % 40 == 0:
			f.play(["walk", "dig", "idle", "run", "wave", "dance", "sit", "talk"][i / 40])
			f.speed = 60.0 if i % 80 == 0 else 0.0
		f.advance(1.0 / 60.0)
		for b in ["chest", "head", "upper_arm_l"]:
			jump = maxf(jump, absf(wrapf(f.W[f.at[b]] - last[f.at[b]], -PI, PI)))
		last = f.W.duplicate()
	check(jump < 0.42, "a bone jumps %.2f rad between frames" % jump)
	for who: Figure in [human("king"), human("queen"), beast("dog"), beast("horse")]:
		var most := 0.0
		who.wind = Vector2(150, 0)
		for i in 120:
			who.advance(1.0 / 60.0)
			for s in who._springs:
				check(is_finite(s[3]) and absf(s[3]) <= s[1][4] + 0.001, "a spring breaks")
				most = maxf(most, absf(s[3]))
		check(most > 0.03, "the wind moves nothing")
		who.wind = Vector2.ZERO
		for i in 400:
			who.advance(1.0 / 60.0)
		var left := 0.0
		for s in who._springs:
			left = maxf(left, absf(s[3]))
		check(left < 0.2, "springs do not settle: %.2f" % left)
	f = human("villager")
	f.hits = 0
	f.play("hammer")
	for i in 60 * 4:
		f.advance(1.0 / 60.0)
	check(absi(f.hits - int(4.0 / 0.86)) <= 1, "%d blows in four seconds" % f.hits)
	f.play("attack")
	for i in 60:
		f.advance(1.0 / 60.0)
	check(f.clip == "idle", "an attack ends in %s" % f.clip)
	f.play("walk")
	f.over("wave")
	f.speed = 60.0
	for i in 30:
		f.advance(1.0 / 60.0)
	check(f.spot("hand_r").y < f.spot("upper_arm_r").y + 24.0 and f.clip == "walk", "no waving while walking")
	f.play("sleep")
	f.dress_animal("dog")
	f.play("play")
	f.dress_human("villager")
	f.advance(0.1)
	check(f.clip == "idle", "a person keeps the clip of a dog")

func test_node() -> void:
	# a game that times the blow itself: the clip follows, and counts one hit
	var timed := human("knight")
	for way in ["", "attack"]:
		timed.play("walk" if way != "" else "attack", true)
		timed.over(way)
		var before := timed.hits
		for i in 21:
			timed.scrub = i / 20.0
			timed.advance(1.0 / 60.0)
			check(absf((timed.over_phase if way != "" else timed.phase) - minf(timed.scrub, 0.999)) < 0.001 or i == 20, "a timed blow runs by itself")
		check(timed.hits == before + 1, "a timed blow lands %d times" % (timed.hits - before))
		timed.scrub = -1.0
		timed.over("")
	var r := SpriteRig.new()
	root.add_child(r)
	r.person("villager")
	var lamp := Node2D.new()
	r.attach("hand_r", lamp)
	r.play_activity("dig")
	check(r.figure.slots.get("tool", "") == "gear.shovel", "digs without a shovel")
	var was := lamp.position
	for i in 20:
		r.step(1.0 / 30.0)
	check(lamp.position.distance_to(was) > 4.0 and lamp.position.distance_to(r.bone_place("hand_r")) < 0.01, "what hangs on a hand stays behind")
	r.play_activity("sleep")
	check(not r.figure.slots.has("tool"), "sleeps with a tool in hand")
	r.apply_age("child")
	r.equip("cape", "knight.cape")
	check(r.figure.slots["cape"] == "knight.cape" and r.age == "child", "the child gets no cloak")
	r.unequip("cape")
	check(not r.figure.slots.has("cape"), "the cloak stays on")
	r.set_motion("run")
	check(r.figure.speed > 50.0, "runs on the spot")
	r.animal("horse", {"breed": "riding"})
	r.equip("saddle")
	check(r.figure.slots.has("saddle"), "no saddle")
	r.unequip("saddle")
	check(not r.figure.slots.has("saddle"), "the saddle stays on")
	var ended := []
	r.activity_finished.connect(func(id): ended.append(id))
	r.person("knight")
	r.play_activity("attack")
	for i in 30:
		r.step(1.0 / 30.0)
	check(ended == ["attack"], "ended: %s" % [ended])
	r.queue_free()

func test_modular() -> void:
	for id in Library.data["humans"]["figures"]:
		var c := Modular.make(id)
		root.add_child(c)
		if not c.is_node_ready():
			await process_frame
		Modular.ready(c)
		check(c._body_instance != null and c._head_instance != null, id + " is not dressed")
		for a in c.get_animation_names():
			c.play_animation(a)
			check(c.get_current_animation() == a, "%s will not %s" % [id, a])
			c._process(0.1)
			c._process(0.1)
			check(c._head_instance.global_position.distance_to(c.head_marker.global_position) < 0.01, "%s loses the head in %s" % [id, a])
		if c.weapon != null:
			c.attack()
			check(c.is_attacking(), id + " will not strike")
		c.queue_free()

## The demo itself: every page, every button, for a person and an animal.
func test_demo() -> void:
	var m: Control = load("res://demo/main.tscn").instantiate()
	root.add_child(m)
	await process_frame
	var pressed := 0
	for who in ["knight", "horse"]:
		for t in ["Who", "Wear", "Do", "World", "Test"]:
			var i := 0
			while true:
				if m.who != who:
					m.choose(who)
				m.open(t)
				var list: Array = m.pages[t].find_children("*", "Button", true, false)
				if i >= list.size():
					break
				list[i].pressed.emit()
				pressed += 1
				i += 1
				if i % 6 == 0:
					await process_frame
			m.stage.paused = false
			m.stage.set_crowd(0)
			m.stage.show_modular("")
			m.tour = -1.0
	check(pressed > 200, "only %d buttons" % pressed)
	sound(m.stage.rig.figure, "after pressing everything")
	m.tour = 0.0
	for i in 60:
		m._tour(2.0)
		if i % 10 == 0:
			await process_frame
	check(m._tour_i >= 60, "the tour stops at %d" % m._tour_i)
	m.queue_free()
	await process_frame

## Time for one pose, without drawing. The limit is generous: build machines differ.
func test_speed() -> void:
	for lod in 3:
		var all := []
		for id in Library.data["humans"]["figures"]:
			all.append(human(id))
			all[-1].play("walk")
		for sp in Library.catalog["animals"]:
			all.append(beast(sp))
			all[-1].play("walk")
		for f: Figure in all:
			f.lod = lod
			f.speed = 50.0
			f.advance(0.016)
		var t := Time.get_ticks_usec()
		for i in 60:
			for f: Figure in all:
				f.advance(1.0 / 60.0)
		var each := (Time.get_ticks_usec() - t) / 60.0 / all.size()
		print("  detail %d: %.0f microseconds a figure a frame" % [lod, each])
		check(each < 1500.0, "too slow: %.0f" % each)
