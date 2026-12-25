extends RefCounted
## One person or animal: parts hung on a skeleton, a pose, and one triangle list to draw it with.
## dress_human()/dress_animal() say who it is, play() and speed what it does, advance() moves it on, draw() paints it.
## Lengths are those of the painted cell (a grown person is about 236 high); the feet stand on the origin, facing right.
const Library := preload("library.gd")
const IK := preload("two_bone_ik.gd")
const HEAD := ["face", "eyes", "mouth", "brow_l", "brow_r", "beard", "hat", "ear_l", "ear_r", "hairback"]
const LIMB := ["arm_l", "arm_r", "fore_l", "fore_r", "leg_l", "leg_r", "shoe_l", "shoe_r", "boot_l", "boot_r"]
## Bones that swing after the body: stiffness, damping, how much a jolt moves them, how much air does, the widest angle.
const SPRINGS := {
	"cape_upper": [70.0, 9.0, 0.0022, 0.05, 0.5], "cape_lower": [46.0, 6.5, 0.0034, 0.09, 0.8], "hair_back": [90.0, 9.0, 0.0024, 0.03, 0.45], "hair_front": [160.0, 10.0, 0.0012, 0.01, 0.2],
	"coat_l": [95.0, 10.0, 0.0018, 0.03, 0.4], "skirt_front": [110.0, 11.0, 0.0014, 0.02, 0.3], "coat_r": [95.0, 10.0, 0.0018, 0.03, 0.4],
	"ear_l": [150.0, 11.0, 0.0020, 0.03, 0.5], "ear_r": [150.0, 11.0, 0.0020, 0.03, 0.5], "ear_tip_l": [110.0, 8.0, 0.0026, 0.04, 0.6], "ear_tip_r": [110.0, 8.0, 0.0026, 0.04, 0.6],
	"tail_1": [80.0, 8.0, 0.0022, 0.03, 0.6], "tail_2": [70.0, 7.0, 0.0024, 0.03, 0.6], "tail_3": [65.0, 7.0, 0.0024, 0.03, 0.6], "mane": [120.0, 9.0, 0.0016, 0.03, 0.4], "mane_tip": [80.0, 7.0, 0.0026, 0.05, 0.6]}
const UPPER := ["spine", "chest", "head", "arm_l", "fore_l", "hand_l", "arm_r", "fore_r", "hand_r", "tool", "jaw", "gaze", "strike", "draw", "nock", "feed"]

var kind := "humans"
var rig := "citizen"
var slots := {}                 ## slot -> part
var scales := {}                ## slot -> Vector2
var tints := {}                 ## paint zone -> Color
var slot_tints := {}            ## slot -> {zone: Color}
var size := 1.0
var pace := 1.0                 ## how fast this one moves about (age)
var stoop := 0.0

var clip := "idle"
var overlay := ""               ## an activity done with the upper body while the legs walk
var phase := 0.0
var over_phase := 0.0
var speed := 0.0                ## along the ground, in units of the cell; a walk keeps its feet in step with it
var wind := Vector2.ZERO
var target = null               ## where a tool should land, from the feet; null: where the clip says
var look := 0.0
var ground := Callable()        ## x -> height of the ground below the feet (down is positive); empty: level
var lod := 0                    ## 0 all, 1 no springs, 2 no springs and twelve poses a second
var scrub := -1.0               ## 0 to 1: a blow timed from outside, in the overlay or, without one, the clip
var hits := 0                   ## counts blows, so whoever watches can tell a new one
var finished := false

var bones: Array = []
var at := {}                    ## bone -> index
var par := PackedInt32Array()
var rest := PackedVector2Array()
var off := PackedVector2Array()
var W := PackedFloat32Array()   ## world angles
var P := PackedVector2Array()   ## world places
var S := PackedVector2Array()
var sockets := {}
var points := PackedVector2Array()
var uvs := PackedVector2Array()
var colors := PackedColorArray()
var orders := {}
var order_key := ""
var texture: Texture2D
var bounds := Rect2()
var squash := Vector2.ONE

var _keys: Array = []           # [bone a, bone b, points]
var _layers: Array = []         # [z, slot, indices]
var _from := PackedFloat32Array()
var _blend := 1.0
var _over_w := 0.0
var _grip := 0.0
var _cur := PackedFloat32Array()
var _springs: Array = []        # [bone, constants, direction, angle, velocity, last place, last velocity]
var _legs := {}
var _wait := 0.0
var _blink := 2.0
var _time := 0.0
var _seed := 0.0
var _dirty := true
var _ch := {}
var _head_floor := 40.0
var _leg := 40.0
var _seated := false
var _sit_slots := {}
var _span := 60.0


# --- who it is ----------------------------------------------------------------------------------------------------------
## figure: one of the sixteen of the pack. wear: slot -> part (null takes it off); "arms", "legs" and "boots" name both sides.
func dress_human(figure: String, wear := {}, age := "adult", paint := {}, tool = "") -> void:
	Library.open()
	kind = "humans"
	rig = "citizen"
	var f: Dictionary = Library.data["humans"]["figures"][figure]
	slots = f["slots"].duplicate()
	var bare: bool = wear.has("hat") and wear["hat"] == null
	if f["tool"] != null and tool is String and tool == "":
		tool = f["tool"]
	if f["offhand"] != null:
		slots["offhand"] = f["offhand"]
	for s in wear:
		var id = wear[s]
		if s in ["arms", "legs", "boots"]:
			for side in ["_l", "_r"]:
				_put(s.trim_suffix("s") + side, null if id == null else id + side)
		else:
			_put(s, id)
	var a: Dictionary = Library.catalog["human_ages"][age]
	var hair = Color(f["tint"]["hair"]) if f["tint"].has("hair") else null
	# what is under a hat was never painted: another head of the pack lends its hair, in this one's color
	var foreign: bool = slots.has("hat") and slots["hat"] != figure + ".hat"
	var same_face: bool = slots["face"] == figure + ".face"
	if same_face and f["hair"] != null and (bare or foreign) and figure not in ["adventurer", "elder"]:
		var long: bool = f["sex"] == "female"
		var lend: String = ("queen" if long else "adventurer") if bare else ("market_woman" if long else "villager")
		if lend != figure or bare:
			slots["face"] = lend + ".face"
			slots["eyes"] = lend + ".eyes"
			if long and not slots.has("hairback"):
				slots["hairback"] = ("queen" if bare else "market_woman") + ".hairback"
	tints = {}
	slot_tints = {}
	if hair != null and (slots["face"] != figure + ".face" or slots.get("hairback", figure + ".hairback") != figure + ".hairback"):
		tints["hair"] = hair
	if a.has("hair") and f["hair"] != null:
		tints["hair"] = Color(a["hair"])
	for z in paint:
		if paint[z] is Dictionary:
			slot_tints[z] = paint[z]
		elif paint[z] != null:
			tints[z] = paint[z]
	if age in ["child", "teen"] and not wear.has("beard"):
		slots.erase("beard")
	slots["mouth"] = "gear.mouth"
	if f["hair"] == null:
		slots.erase("mouth")
	var body := _pair(a.get("body"))
	var limb := _pair(a.get("limb"))
	var head: float = a.get("head", 1.0)
	size = f["size"] * a.get("size", 1.0)
	pace = a.get("speed", 1.0)
	stoop = deg_to_rad(a.get("stoop", 0.0))
	scales = {"": body}
	for s in HEAD:
		scales[s] = Vector2(head, head)
	for s in LIMB:
		scales[s] = limb
	for s in ["tool", "offhand", "string", "arrow"]:
		scales[s] = Vector2.ONE * lerpf(1.0, limb.y, 0.7)
	hold(tool, false)
	_compose()

## variety: {breed, coat, marking, sex, age, gear: [names]}
func dress_animal(species: String, variety := {}) -> void:
	Library.open()
	kind = "animals"
	rig = species
	var c: Dictionary = Library.catalog["animals"][species]
	var breed: String = variety.get("breed", c["breeds"].keys()[0])
	var b: Dictionary = c["breeds"][breed]
	var sex: Dictionary = c["sex"][variety.get("sex", "female")]
	var age: String = variety.get("age", "adult")
	var a: Dictionary = Library.catalog["animal_ages"][age]
	var figs: Dictionary = Library.data["animals"]["figures"]
	var chick: bool = species == "bird" and age == "juvenile"
	slots = figs["chick" if chick else species]["slots"].duplicate()
	tints = {}
	slot_tints = {}
	if not chick:
		for src in [b, sex]:
			for s in src.get("parts", {}):
				_put(s, src["parts"][s])
		if b.get("ears", "") == "flop":
			for side in ["l", "r"]:
				_put("ear_" + side, "%s.flop_%s" % [species, side])
	for z in b.get("tint", {}):
		if not chick:
			tints[z] = Color(b["tint"][z])
	for s in b.get("tints", {}):
		var t := {}
		for z in b["tints"][s]:
			t[z] = Color(b["tints"][s][z])
		if not chick:
			slot_tints[s] = t
	if chick and breed != "chicken":
		tints["coat"] = Color({"duck": "f4d860", "goose": "e8e0b0", "crow": "7a7488", "pigeon": "cfc0a0"}[breed])
	var coat = Library.catalog["coats"].get(variety.get("coat", "natural"))
	if coat != null:
		tints["coat"] = Color(coat)
		if species == "cow":
			tints["mark"] = Color(coat)
			tints["coat"] = Color(coat).lerp(Color.WHITE, 0.35)
		elif species == "cat":
			tints["mark"] = Color(coat).darkened(0.25)
		slot_tints.clear()
	if a.has("grey"):           # an old animal goes pale
		for z in ["coat", "mark"]:
			tints[z] = tints.get(z, {"coat": Color("f0c896") if species == "dog" else Color("d8c8c0"), "mark": Color("b09488")}[z]).lerp(Color("dcd8d6"), a["grey"])
	var marking: String = variety.get("marking", "natural")
	if marking == "natural":
		marking = b.get("marking", "solid")
	if marking != "solid" and not chick:
		var body_tint: Dictionary = slot_tints.get("body", {}).duplicate()
		var base: Color = tints.get("coat", Color("e8c8a0"))
		body_tint[marking] = Color(b["mark"]) if b.has("mark") and coat == null else (base.darkened(0.45) if base.get_luminance() > 0.45 else base.lightened(0.4))
		slot_tints["body"] = body_tint
	for g in variety.get("gear", []):
		var set: Dictionary = c["gear"].get(g, {})
		for s in set:
			_put(s, set[s])
	for z in variety.get("paint", {}):
		if variety["paint"][z] is Dictionary:
			slot_tints[z] = variety["paint"][z]
		else:
			tints[z] = variety["paint"][z]
	size = c["size"] * c["breed_size"][breed] * sex.get("size", 1.0) * a.get("size", 1.0)
	if chick:
		size *= 0.8
	pace = a.get("speed", 1.0)
	stoop = deg_to_rad(a.get("stoop", 0.0))
	var body := _pair(b.get("body")) * _pair(sex.get("body"))
	var limb := _pair(b.get("limb")) * _pair(a.get("limb"))
	var head: float = b.get("head", 1.0) * sex.get("head", 1.0) * a.get("head", 1.0)
	scales = {"": body}
	for s in ["head", "eyes", "jaw", "ear_l", "ear_r", "horn_l", "horn_r", "wool", "forelock", "comb", "wattle", "beak", "halter", "headgear"]:
		scales[s] = Vector2.ONE * head
	for s in ["ear_l", "ear_r"]:
		scales[s] *= b.get("ear", 1.0)
	for s in ["horn_l", "horn_r"]:
		scales[s] *= b.get("horn", 1.0) * sex.get("horn", 1.0)
		if b.get("horn", 1.0) == 0.0 or age == "juvenile":
			slots.erase(s)
	for s in ["comb", "wattle"]:
		scales[s] *= sex.get(s, 1.0)
	for s in ["hind_l", "hind_r", "front_l", "front_r", "legband", "hind_l_foot", "hind_r_foot", "front_l_foot", "front_r_foot"]:
		scales[s] = limb
	scales["neck"] = Vector2.ONE * b.get("neck", 1.0) * sex.get("neck", 1.0)
	scales["mane"] = scales["neck"]
	scales["tail"] = _pair(b.get("tail")) * _pair(sex.get("tail"))
	for s in ["wing_l", "wing_r"]:
		scales[s] = Vector2.ONE * sex.get("wing", 1.0)
	_sit_slots = {}
	if species == "cat":
		_sit_slots = {"body": "cat.sit"}
	_seated = false
	_compose()

func _put(slot: String, id) -> void:
	if id == null:
		slots.erase(slot)
	else:
		slots[slot] = id

static func _pair(v) -> Vector2:
	return Vector2.ONE if v == null else Vector2(v[0], v[1])

## A tool for the right hand; null leaves it empty.
func hold(tool, now := true) -> void:
	for s in ["tool", "string", "arrow"]:
		slots.erase(s)
	if tool is String and tool != "":
		slots["tool"] = tool
		if tool == "gear.bow":
			slots["string"] = "gear.bowstring"
			slots["arrow"] = "gear.arrow"
	if now:
		_compose()

func equip(slot: String, id: String) -> void:
	if not Library.data[kind]["parts"].has(id):
		push_error("No such part: " + id)
		return
	if slot in ["arms", "legs", "boots"]:
		push_error("Dress both sides: " + slot)
		return
	if slot == "tool":
		hold(id)
		return
	slots[slot] = id
	_compose()

func unequip(slot: String) -> void:
	if slot == "tool":
		hold(null)
		return
	slots.erase(slot)
	_compose()


# --- putting it together ------------------------------------------------------------------------------------------------
func _compose() -> void:
	var parts: Dictionary = Library.data[kind]["parts"]
	texture = Library.textures[kind]
	_ch = Library.channel[kind]
	var trunk := "torso" if kind == "humans" else "body"
	var use: Dictionary = slots.duplicate()
	if _seated:
		for s in _sit_slots:
			use[s] = _sit_slots[s]
		for s in ["hind_l", "hind_r", "front_l", "front_r", "neck", "coat", "harness"]:
			use.erase(s)
	for s in use.keys():            # a forearm comes with its sleeve
		use.merge(parts[use[s]].get("with", {}))
	var list: Array = use.keys()
	var rank := {trunk: -9, "neck": -8, "head": -7, "face": -7, "leg_l": -6, "leg_r": -6, "arm_l": -6, "arm_r": -6, "hind_l": -6, "hind_r": -6, "front_l": -6, "front_r": -6, "tail": -6, "tool": -5}
	list.sort_custom(func(a, b): return rank.get(a, 0) < rank.get(b, 0) or (rank.get(a, 0) == rank.get(b, 0) and a < b))
	# 1. every part hangs by its socket and brings its own
	sockets = {"pelvis": Vector2.ZERO}
	var held := {}
	for s in list:
		var p: Dictionary = parts[use[s]]
		var on: String = p["on"]
		if not sockets.has(on):
			continue
		var src := Vector2(p["at"][on][0], p["at"][on][1])
		var k: Vector2 = scales.get(s, scales[""])
		if p.has("width"):
			var wide: float = parts[use[trunk]].get("width", 0.0)
			if kind == "humans" and s != trunk and wide > 0.0:
				k = Vector2(k.x * clampf(wide / p["width"], 0.8, 1.3), k.y)
			elif s == "headgear" and use.has("head"):
				k *= clampf(parts[use["head"]].get("span", 80.0) / p["width"], 0.5, 1.2)
		if p.has("height"):
			var b: Dictionary = parts[use["body"]]
			k *= float(b["box"][3]) / p["height"]
		held[s] = [sockets[on], src, k]
		for n in p["at"]:
			if not sockets.has(n):
				sockets[n] = sockets[on] + (Vector2(p["at"][n][0], p["at"][n][1]) - src) * k
	# 2. the soles go to the ground, the middle over the origin
	var near := "leg_l" if kind == "humans" else "hind_l"
	var floor_y := 60.0
	if held.has(near):
		var h: Array = held[near]
		floor_y = h[0].y + (238.0 - h[1].y) * h[2].y
		if use[near].begins_with("bird") or use[near].begins_with("chick"):
			floor_y = h[0].y + (parts[use[near]]["box"][1] + parts[use[near]]["box"][3] - h[1].y) * h[2].y
	elif _seated:
		floor_y = held[trunk][0].y + (238.0 - held[trunk][1].y) * held[trunk][2].y
	var mid := 0.0
	if kind == "animals" and sockets.has("front_upper_l"):
		mid = (sockets["front_upper_l"].x + sockets["hind_upper_l"].x) * 0.5
	elif kind == "animals" and sockets.has("chest") and rig != "bird":
		mid = sockets["chest"].x * 0.5
	var shift := Vector2(-mid, -floor_y)
	for n in sockets:
		sockets[n] += shift
	# 3. the skeleton
	var skel: Array = Library.skeletons[rig]
	if bones != skel:
		bones = skel
		at = {}
		par.resize(skel.size())
		for i in skel.size():
			at[skel[i][0]] = i
			par[i] = skel[i][1]
		_cur = PackedFloat32Array()
	var n_bones := skel.size()
	rest.resize(n_bones)
	off.resize(n_bones)
	W.resize(n_bones)
	P.resize(n_bones)
	S.resize(n_bones)
	S.fill(Vector2.ONE)
	for i in n_bones:
		var p := par[i]
		rest[i] = Vector2.ZERO if p < 0 else sockets.get(bones[i][0], rest[p])
		off[i] = rest[i] if p < 0 else rest[i] - rest[p]
	# 4. vertices by bone, triangles by layer
	var keys := {}
	_keys.clear()
	_layers.clear()
	uvs.clear()
	colors.clear()
	var total := Vector2(texture.get_width(), texture.get_height())
	var raw := []
	for s in list:
		if not held.has(s):
			continue
		var p: Dictionary = parts[use[s]]
		var h: Array = held[s]
		var paint := {}
		var own: Dictionary = slot_tints.get(s.replace("fore_", "arm_").replace("shoe_", "leg_").trim_suffix("_foot"), {})
		for z in p["zones"]:
			if own.has(z) or (tints.has(z) and z not in ["patches", "spotted", "stripes", "saddle"]):
				paint[z] = own.get(z, tints.get(z))
		var sheets := [[p["uv"], Color.WHITE]]
		for z in paint:
			sheets.append([p["zones"][z], paint[z]])
		var v: Array = p["v"]
		var tri: Array = p["i"]
		var ids := PackedInt32Array()
		var box: Array = p["box"]
		for sheet in sheets:
			var place := []         # vertex -> [key, index in key]
			var i := 0
			for g in p["g"]:
				var a: int = at.get(g[0], 0)
				var b: int = at.get(g[1], a)
				var key := a * 256 + b
				if not keys.has(key):
					keys[key] = _keys.size()
					_keys.append([a, b, PackedVector2Array()])
					raw.append([PackedVector2Array(), PackedColorArray()])
				var slot: int = keys[key]
				for j in int(g[2]):
					var q := Vector2(v[i * 2], v[i * 2 + 1])
					place.append([slot, _keys[slot][2].size()])
					_keys[slot][2].append(h[0] + shift + (q - h[1]) * h[2] - rest[b])
					raw[slot][0].append(Vector2(q.x - box[0] + sheet[0][0], q.y - box[1] + sheet[0][1]) / total)
					raw[slot][1].append(sheet[1])
					i += 1
			for t in tri:
				var q: Array = place[int(t)]
				ids.append(q[0])
				ids.append(q[1])
		_layers.append([p["z"], s, ids])
	var start := PackedInt32Array()
	var n := 0
	for i in _keys.size():
		start.append(n)
		n += _keys[i][2].size()
		uvs.append_array(raw[i][0])
		colors.append_array(raw[i][1])
	for l in _layers:
		var ids: PackedInt32Array = l[2]
		var out := PackedInt32Array()
		out.resize(ids.size() / 2)
		for i in out.size():
			out[i] = start[ids[i * 2]] + ids[i * 2 + 1]
		l[2] = out
	orders.clear()
	# 5. what the solver needs to know
	_legs.clear()
	for l in (["leg_l", "leg_r"] if kind == "humans" else ["hind_l", "front_l", "hind_r", "front_r"]):
		if not held.has(l):
			continue
		var n3: Array = (["thigh_%s", "shin_%s", "foot_%s"] if kind == "humans" else [l.substr(0, l.length() - 2) + "_upper_%s", l.substr(0, l.length() - 2) + "_lower_%s", l.substr(0, l.length() - 2) + "_foot_%s"]).map(func(t): return at[t % l.right(1)])
		var u := rest[n3[1]] - rest[n3[0]]
		var w := rest[n3[2]] - rest[n3[1]]
		var bend := 1.0
		if kind == "animals":
			bend = -1.0 if u.cross(w) < 0.0 else 1.0
		_legs[l] = [n3[0], n3[1], n3[2], u.length(), w.length(), u.angle(), w.angle(), bend, rest[n3[2]], at.get(bones[n3[2]][0].replace("foot", "toe"), -1)]
		_leg = u.length() + w.length()
	_springs.clear()
	for b in SPRINGS:
		if at.has(b) and (sockets.has(b)):
			var d := Vector2.DOWN
			if b.begins_with("tail") or b.begins_with("ear_tip"):
				d = off[at[b]].normalized() if off[at[b]].length() > 1.0 else Vector2.LEFT
			elif b.begins_with("ear"):
				d = Vector2.UP if not slots.get(b, "").contains("flop") else Vector2.DOWN
			var kids := PackedInt32Array()
			for i in range(at[b] + 1, n_bones):
				if par[i] == at[b]:
					kids.append(i)
			_springs.append([at[b], SPRINGS[b], d, 0.0, 0.0, Vector2.INF, Vector2.ZERO, kids])
	if kind == "animals" and use.has("head"):
		var hp: Dictionary = parts[use["head"]]
		var hb: Array = hp["box"]
		_head_floor = (hb[1] + hb[3] - hp["at"]["head"][1]) * scales["head"].y
		_span = hp.get("span", 60.0) * scales["head"].y
	if not Library.clips[kind].has(clip):      # was the other kind a moment ago
		clip = "idle"
		phase = 0.0
	if not Library.clips[kind].has(overlay) or kind != "humans":
		overlay = ""
		_over_w = 0.0
	if _cur.size() != _ch.size():
		_cur.resize(_ch.size())
		_cur.fill(0.0)
		_blend = 1.0
	_dirty = true
	order_key = ""
	_pose()

## The far arm of a gesture goes behind the head, a raised near arm in front of it.
func _order(key: String) -> PackedInt32Array:
	if not orders.has(key):
		var l := _layers.duplicate()
		var z := {}
		if key.contains("up"):
			z["arm_l"] = 48.5
			z["fore_l"] = 48
		if key.contains("feed"):        # bread and mug before the hand
			z["tool"] = 99
		l.sort_custom(func(a, b): return z.get(a[1], a[0]) < z.get(b[1], b[0]))
		var out := PackedInt32Array()
		for x in l:
			out.append_array(x[2])
		orders[key] = out
	return orders[key]


# --- moving -------------------------------------------------------------------------------------------------------------
func info(id := "") -> Dictionary:
	return Library.clips[kind].get(clip if id == "" else id, {})

func play(id: String, restart := false) -> void:
	if not Library.clips[kind].has(id):
		push_error("No such clip: " + id)
		return
	if id == clip and not restart:
		return
	_from = _cur.duplicate()
	_blend = 0.0
	clip = id
	phase = 0.0
	finished = false
	if not _sit_slots.is_empty() and _seated != (id == "sit"):
		_seated = id == "sit"
		_compose()
		_blend = 1.0

func over(id: String) -> void:
	if id != overlay:
		if id != "":
			over_phase = 0.0
		overlay = id

func stride(id := "") -> float:
	return info(id).get("stride", 0.0) * (_leg if kind == "animals" else scales["leg_l"].y)

func advance(delta: float) -> void:
	_time += delta
	_wait += delta
	if lod >= 2 and _wait < 0.083 and not _dirty:
		return
	var dt := _wait
	_wait = 0.0
	var c := info()
	var before := phase
	var st := stride()
	if c.get("move", false) and st > 0.0 and absf(speed) > 0.0:
		phase += speed * dt / st
	elif scrub >= 0.0 and overlay == "":
		phase = minf(scrub, 0.999)
	else:
		phase += dt / c["dur"] * (pace if not c.get("move", false) else 1.0)
	if c["loop"]:
		phase = fposmod(phase, 1.0)
	elif phase >= 1.0:
		phase = 1.0
		if not finished:
			finished = true
			if c.has("then"):
				play(c["then"])
			elif not c.get("hold", false):
				play("idle")
	if c.has("hit") and (before < c["hit"] or before > phase) and phase >= c["hit"] and clip in Library.clips[kind]:
		hits += 1
	if overlay != "":
		var o := info(overlay)
		var b := over_phase
		over_phase = minf(scrub, 0.999) if scrub >= 0.0 else over_phase + dt / o["dur"]
		if over_phase >= 1.0:
			if not o["loop"]:
				overlay = ""
			over_phase = fposmod(over_phase, 1.0)
		if o.has("hit") and b < o["hit"] and over_phase >= o["hit"]:
			hits += 1
	_over_w = move_toward(_over_w, 1.0 if overlay != "" else 0.0, dt * 7.0)
	_blend = minf(1.0, _blend + dt * 6.0)
	_sample()
	_blink -= dt
	if _blink < 0.0:
		_blink = 2.2 + fposmod(_time * 7.31 + _seed, 2.6)
	_pose(dt)

## Straight to a moment of a clip, without blending; for tests and pictures.
func pose_at(id: String, t: float) -> void:
	if not _sit_slots.is_empty() and _seated != (id == "sit"):
		_seated = id == "sit"
		_compose()
	clip = id
	phase = t
	_blend = 1.0
	_grip = 1.0
	_over_w = 0.0
	_blink = 2.0
	_sample()
	_pose()

func _sample() -> void:
	var n := _cur.size()
	var f: PackedFloat32Array = Library.clips[kind][clip]["frames"]
	var x := clampf(phase, 0.0, 1.0) * Library.RATE
	var i := mini(int(x), Library.RATE - 1)
	var u := x - i
	var a := i * n
	var b := a + n
	if _blend < 1.0 and _from.size() == n:
		var w := _blend * _blend * (3.0 - 2.0 * _blend)
		for k in n:
			_cur[k] = lerpf(_from[k], lerpf(f[a + k], f[b + k], u), w)
	else:
		for k in n:
			_cur[k] = lerpf(f[a + k], f[b + k], u)
	if _over_w > 0.0 and overlay != "" and kind == "humans":
		f = Library.clips[kind][overlay]["frames"]
		x = clampf(over_phase, 0.0, 1.0) * Library.RATE
		i = mini(int(x), Library.RATE - 1)
		for name in UPPER:
			var k: int = _ch[name]
			_cur[k] = lerpf(_cur[k], lerpf(f[i * n + k], f[i * n + n + k], x - i), _over_w)

func _g(x: float) -> float:
	return ground.call(x) if ground.is_valid() else 0.0

func _fk(b: int, angle := 0.0) -> void:
	var p := par[b]
	W[b] = W[p] + angle
	P[b] = P[p] + off[b].rotated(W[p])

func _leg_ik(l: Array, to: Vector2, turn: float, bend := 0.0) -> void:
	_fk(l[0])
	var a := IK.angles(to - P[l[0]], l[3], l[4], bend if bend != 0.0 else l[7])
	W[l[0]] = a.x - l[5]
	P[l[1]] = P[l[0]] + Vector2.from_angle(a.x) * l[3]
	W[l[1]] = a.y - l[6]
	# a leg may stretch a little sooner than its foot leaves the place it stands on
	P[l[2]] = P[l[0]] + (to - P[l[0]]).limit_length((l[3] + l[4]) * 1.3)
	W[l[2]] = turn
	if l[9] >= 0:
		_fk(l[9])

func _arm_ik(side: String, to: Vector2, weight: float) -> void:
	var u: int = at["upper_arm_" + side]
	var f: int = at["forearm_" + side]
	var h: int = at["hand_" + side]
	var a := IK.angles(to - P[u], off[f].length(), off[h].length(), -1.0)
	var turn_u := wrapf(a.x - off[f].angle() - W[u], -PI, PI) * weight
	var bent := wrapf(a.y - off[h].angle() - W[f], -PI, PI) * weight
	W[u] += turn_u
	W[f] += bent
	P[f] = P[u] + off[f].rotated(W[u])
	P[h] = P[f] + off[h].rotated(W[f])
	W[h] = W[f]

func _spring(dt: float) -> void:
	if dt <= 0.0 or lod > 0:
		for s in _springs:
			s[3] = lerpf(s[3], 0.0, 0.2)
		return
	dt = minf(dt, 0.05)
	var air := wind * (0.7 + 0.3 * sin(_time * 3.1 + _seed) + 0.25 * sin(_time * 7.7)) - Vector2(speed, 0.0)
	for s in _springs:
		var b: int = s[0]
		var k: Array = s[1]
		var at_now := P[b]
		if s[5] == Vector2.INF:
			s[5] = at_now
		var vel: Vector2 = (at_now - s[5]) / dt + Vector2(speed, 0.0)
		var jolt: Vector2 = (vel - s[6]).limit_length(400.0)
		s[5] = at_now
		s[6] = vel
		var d: Vector2 = s[2].rotated(W[b])
		var push: float = clampf(d.cross(air) * k[3] / 10.0, -1.0, 1.0) * k[4] * 0.8
		s[4] -= d.cross(jolt) * k[2] * 3.0
		for step in 2:
			s[4] += (-k[0] * (s[3] - push) - k[1] * s[4]) * dt * 0.5
			s[3] = clampf(s[3] + s[4] * dt * 0.5, -k[4], k[4])

func _swing(b: String, angle := 0.0) -> void:
	if at.has(b):
		_fk(at[b], angle)

func _pose(dt := 0.0) -> void:
	if _keys.is_empty():
		return
	if _cur[_ch["scale_y"]] == 0.0:
		_sample()
	W[0] = deg_to_rad(_cur[_ch["root"]])
	P[0] = Vector2(_cur[_ch["root_x"]], _cur[_ch["root_y"]]) * (scales[""].y if kind == "humans" else 1.0)
	squash = Vector2(_cur[_ch["scale_x"]], _cur[_ch["scale_y"]])
	if kind == "humans":
		_pose_human()
	else:
		_pose_animal()
	_spring(dt)
	for s in _springs:
		if s[3] != 0.0:
			var b: int = s[0]
			W[b] += s[3]
			for c in s[7]:          # what hangs from it follows
				_fk(c, W[c] - (W[b] - s[3]))
	points.clear()
	for k in _keys:
		var a: int = k[0]
		var b: int = k[1]
		if a == b:
			points.append_array(Transform2D(W[a], S[a], 0.0, P[a]) * k[2])
		else:
			points.append_array(Transform2D(W[a] + wrapf(W[b] - W[a], -PI, PI) * 0.5, S[b], 0.0, P[b]) * k[2])
	if kind == "humans" and absf(W[0]) > 0.6:       # whoever lies down lies on the ground, whatever they wear
		var low := -INF
		for q in points:
			low = maxf(low, q.y)
		var up := Vector2(0.0, (2.0 + _g(P[0].x) - low) * smoothstep(0.6, 1.3, absf(W[0])))
		for j in points.size():
			points[j] += up
		for j in P.size():
			P[j] += up
	_dirty = false

func _pose_human() -> void:
	var c := _cur
	var h := _ch
	var lie := W[0] != 0.0
	var k: Vector2 = scales["leg_l"]
	var feet := {}
	var low := -INF
	for l in _legs:
		var q: Array = _legs[l]
		var side: String = l.right(1)
		var to: Vector2 = q[8] + Vector2(c[h["foot_%s_x" % side]], c[h["foot_%s_y" % side]]) * k
		var slope := 0.0
		if lie:
			to = P[0] + to.rotated(W[0])
		elif ground.is_valid():
			var g := _g(to.x)
			to.y += g
			slope = atan2(_g(to.x + 8.0) - _g(to.x - 8.0), 16.0)
			low = maxf(low, g)
		feet[l] = [to, slope + W[0] + deg_to_rad(c[h["foot_%s_a" % side]])]
	if low == -INF:
		low = 0.0
	var i: int = at["pelvis"]
	P[i] = P[0] + (off[i] + Vector2(c[h["pelvis_x"]], c[h["pelvis_y"]]) * k + Vector2(0.0, low)).rotated(W[0])
	W[i] = W[0] + deg_to_rad(c[h["pelvis"]])
	var bend := deg_to_rad(c[h["spine"]]) + stoop
	_fk(at["spine_lower"], bend * 0.6)
	_fk(at["spine_upper"], bend * 0.4)
	_fk(at["chest"], deg_to_rad(c[h["chest"]]))
	# a trunk that bends takes the head along but does not hang it
	_fk(at["neck"], -bend * 0.3)
	_fk(at["head"], deg_to_rad(c[h["head"]]) - bend * 0.35 + stoop * 0.5 + look)
	var jaw: float = c[h["jaw"]]
	var shut := maxf(c[h["blink"]], 1.0 if _blink < 0.13 else 0.0)
	var gaze := Vector2(c[h["gaze"]] * 1.3, 0.0)
	var hw := W[at["head"]]
	for n in ["eye_l", "eye_r"]:
		_fk(at[n])
		P[at[n]] += gaze.rotated(hw)
		S[at[n]] = Vector2(1.0 + shut * 0.15, 1.0 - shut * 0.78)
	for n in ["jaw", "brow_l", "brow_r", "hair_front", "hair_back"]:
		_fk(at[n])
	P[at["jaw"]] += Vector2(0.0, jaw * 2.2).rotated(hw)
	_fk(at["mouth"])
	S[at["mouth"]] = Vector2(0.7 + 0.3 * jaw, jaw) if jaw > 0.14 else Vector2.ZERO
	for n in ["cape_upper", "cape_lower", "coat_l", "coat_r", "skirt_front"]:
		_fk(at[n])
	var swing := 0.0
	for l in _legs:
		_leg_ik(_legs[l], feet[l][0], feet[l][1])
		swing += (P[_legs[l][2]].x - _legs[l][8].x) * (1.0 if l == "leg_l" else -1.0)
	if not lie:      # a skirt goes with the knees
		W[at["coat_l"]] += clampf(-(P[_legs["leg_l"][2]].x - _legs["leg_l"][8].x - 6.0) * 0.007, -0.16, 0.2)
		W[at["coat_r"]] += clampf(-(P[_legs["leg_r"][2]].x - _legs["leg_r"][8].x + 6.0) * 0.007, -0.2, 0.16)
	for side in ["l", "r"]:
		_fk(at["clavicle_" + side])
		_fk(at["upper_arm_" + side], deg_to_rad(c[h["arm_" + side]]) - bend * 0.5)
		_fk(at["forearm_" + side], deg_to_rad(c[h["fore_" + side]]))
		_fk(at["hand_" + side], deg_to_rad(c[h["hand_" + side]]))
	# the tool: its direction is the clip's; in a blow the arm brings the head of it to the target
	var t: int = at["tool"]
	var info_ := info(overlay if overlay != "" and _over_w > 0.5 else clip)
	W[t] = W[0] + deg_to_rad(c[h["tool"]])
	var strike: float = c[h["strike"]]
	if slots.has("tool") and strike > 0.01 and lod < 2 and (target != null or info_.has("target")):
		var goal: Vector2 = target if target != null else Vector2(info_["target"][0], info_["target"][1]) * scales["tool"]
		if target == null:
			goal.y += _g(goal.x)
		var tip: Vector2 = sockets.get("tip", sockets["tool"]) - sockets["tool"]
		var from: Vector2 = P[at["upper_arm_r"]]
		var reach: float = off[at["forearm_r"]].length() + off[at["hand_r"]].length()
		var turn := W[t]
		var hand := goal
		for pass_ in 3:     # what the arm cannot reach the wrist makes up for
			hand = goal - tip.rotated(turn)
			hand = from + (hand - from).limit_length(reach * 0.98)
			turn = (goal - hand).angle() - tip.angle()
		W[t] = lerp_angle(W[t], turn, strike)
		_arm_ik("r", hand, strike)
	if slots.has("tool") and strike < 0.5 and not lie and sockets.has("tip"):       # nothing trails through the ground
		var end: Vector2 = P[at["hand_r"]] + (sockets["tip"] - sockets["tool"]).rotated(W[t])
		var deep := end.y - _g(end.x) + 4.0
		if deep > 0.0:
			_arm_ik("r", P[at["hand_r"]] - Vector2(0.0, deep), 1.0 - strike * 2.0)
	var feed: float = c[h["feed"]]
	if feed > 0.01:         # to the mouth, wherever the head is
		_arm_ik("r", P[at["jaw"]] + Vector2(32.0, 16.0) * scales["face"].x, feed)
	for side in ["l", "r"]:
		_fk(at["thumb_" + side])
		_fk(at["fingers_" + side])
	P[t] = P[at["hand_r"]] + off[t].rotated(W[at["hand_r"]])
	# the other hand on a long handle, or on the bowstring
	var two: bool = slots.has("tool") and sockets.has("grip2") and info_.get("two", false) and not slots.has("offhand")
	var bow: bool = slots.get("tool", "") == "gear.bow"
	var draw_: float = c[h["draw"]]
	var nocked: float = c[h["nock"]]
	_grip = move_toward(_grip, 1.0 if two or (bow and nocked > 0.0) else 0.0, 0.12)
	if bow:
		var n: int = at["nock"]
		P[n] = P[t] + ((sockets["nock"] if sockets.has("nock") else sockets["tool"]) - sockets["tool"] + Vector2(-30.0 * draw_, 0.0) * scales["tool"].x).rotated(W[t])
		W[n] = W[t]
		P[at["arrow"]] = P[n]
		W[at["arrow"]] = W[t]
		S[at["arrow"]] = Vector2.ONE * (1.0 if nocked > 0.5 else 0.0)
		if nocked > 0.0 and _grip > 0.0:
			_arm_ik("l", P[n], _grip)
	elif two and _grip > 0.0:
		_arm_ik("l", P[t] + (sockets["grip2"] - sockets["tool"]).rotated(W[t]), _grip)
	var o: int = at["offhand"]
	P[o] = P[at["hand_l"]] + off[o].rotated(W[at["hand_l"]])
	W[o] = W[at["chest"]]
	var key := ""
	if P[at["hand_l"]].y < P[at["upper_arm_l"]].y - 6.0:
		key = "up"
	if feed > 0.3:
		key += "feed"
	order_key = key

func _pose_animal() -> void:
	var c := _cur
	var h := _ch
	var lie: float = c[h["lie"]]
	var sit: float = 0.0 if _seated else c[h["sit"]]
	var tuck: float = c[h["tuck"]]
	var leg := _leg
	var four := _legs.has("front_l")
	var gh := 0.0
	var gf := 0.0
	var pitch := 0.0
	var i: int = at["pelvis"]
	if ground.is_valid():
		gh = _g(rest[i].x)
		if four:
			gf = _g(rest[at["chest"]].x)
			pitch = atan2(gf - gh, maxf(20.0, rest[at["chest"]].x - rest[i].x))
	P[i] = P[0] + off[i] + Vector2(c[h["pelvis_x"]], c[h["pelvis_y"]] + gh + leg * (0.62 * lie + 0.42 * sit) * (1.0 if four else 0.9))
	W[i] = W[0] + pitch - deg_to_rad(26.0) * sit * (1.0 if four else 0.2)
	if rig == "bird":       # a bird tips over to peck
		W[i] += c[h["down"]] * 0.62 * (1.0 - lie)
	_fk(at["body"], deg_to_rad(c[h["body"]]) * 0.5)
	_fk(at["chest"], deg_to_rad(c[h["body"]]) * 0.5 + deg_to_rad(c[h["chest"]]))
	# neck and head; "down" brings the muzzle to the ground
	var down: float = c[h["down"]] * (0.3 if lie > 0.5 and rig == "bird" else 1.0)
	var n0: int = at["neck_0"]
	var hd: int = at["head"]
	_fk(n0, deg_to_rad(c[h["neck"]]) + stoop - (W[at["chest"]]) * 0.6)
	var n := 1
	while at.has("neck_%d" % n):
		_fk(at["neck_%d" % n], deg_to_rad(c[h["neck"]]) * 0.25)
		n += 1
	_fk(hd, deg_to_rad(c[h["head"]]) - W[n0] * 0.55 + look)
	if down > 0.001:
		var gx := P[n0].x + (rest[hd].x - rest[n0].x) * 0.6 + _span * (0.35 + 0.15 * lie)
		var low := Vector2(gx, _g(gx) - _head_floor * (0.86 if lie < 0.5 else 0.95))
		var from := P[n0]
		var goal := P[hd].lerp(low, down)
		var turn := wrapf((goal - from).angle() - (P[hd] - from).angle(), -PI, PI)
		W[n0] += turn
		var m := 1
		while at.has("neck_%d" % m):
			_fk(at["neck_%d" % m])
			P[at["neck_%d" % m]] = from.lerp(goal, clampf(off[at["neck_%d" % m]].length() * m / maxf(1.0, rest[hd].distance_to(rest[n0])), 0.0, 1.0)) if rig in ["horse", "bird", "dragon"] else P[at["neck_%d" % m]]
			m += 1
		P[hd] = goal
		W[hd] = lerp_angle(W[hd], W[0] + pitch + deg_to_rad(24.0 * (1.0 - lie) + c[h["head"]]), down)
	var jaw: float = c[h["jaw"]]
	_fk(at["jaw"], deg_to_rad(jaw * 16.0))
	if slots.get("jaw", "") == "dog.jaw":        # the tongue: out when panting, in when the mouth is shut
		S[at["jaw"]] = Vector2(1.0, 0.75 + 0.35 * jaw)
	var shut := maxf(c[h["blink"]], 1.0 if _blink < 0.13 else 0.0)
	for e in ["eye_l", "eye_r"]:
		_fk(at[e])
		S[at[e]] = Vector2(1.0 + shut * 0.12, 1.0 - shut * 0.78)
	var ear := deg_to_rad(c[h["ear"]])
	for e in ["ear_l", "ear_r"]:
		if at.has(e):
			_fk(at[e], ear)
			_fk(at[e.replace("ear", "ear_tip")], ear * 0.5)
	for e in ["horn_l", "horn_r"]:
		if at.has(e):
			_fk(at[e])
	if at.has("mane"):
		_fk(at["mane"])
		_fk(at["mane_tip"])
	var tl := deg_to_rad(c[h["tail"]])
	n = 0
	while at.has("tail_%d" % n):
		_fk(at["tail_%d" % n], (tl - (W[at["pelvis"]]) * (0.7 if n == 0 else 0.0)) * (0.7 if n == 0 else 0.35) + (0.0 if n == 0 else tl * 0.3 * sin(_time * 4.0 - n * 0.9)))
		n += 1
	if at.has("wing_l"):
		var open: float = c[h["open"]]
		var folds := slots.has("fold_l")
		for side in ["l", "r"]:
			_fk(at["wing_" + side], deg_to_rad(c[h["wing"]]))
			_fk(at["wing_mid_" + side], deg_to_rad(c[h["wing_mid"]]))
			_fk(at["wing_tip_" + side], deg_to_rad(c[h["wing_tip"]]))
			if folds:
				for b in ["wing_", "wing_mid_", "wing_tip_"]:
					S[at[b + side]] = Vector2.ONE * open
		if folds:
			_fk(at["fold_l"], -deg_to_rad(c[h["wing"]]) * 0.4 * (1.0 - open))
			P[at["fold_l"]] = P[at["wing_l"]]
			S[at["fold_l"]] = Vector2.ONE * (1.0 - open)
	for l in _legs:
		var q: Array = _legs[l]
		var to: Vector2 = q[8]
		var hind: bool = l.begins_with("hind")
		to += Vector2(c[h[l + "_x"]], c[h[l + "_y"]]) * leg
		to.y += _g(to.x)
		var turn: float = deg_to_rad(c[h[l + "_a"]]) + (pitch if ground.is_valid() else 0.0)
		if lie > 0.0:
			to += Vector2((0.55 if hind else 0.6) * leg, 0.0) * lie
		if sit > 0.0 and four:
			to += Vector2(0.5 * leg, 0.0) * sit if hind else Vector2(-0.1 * leg, 0.0) * sit
		if tuck > 0.0:
			_fk(q[0])
			to = to.lerp(P[q[0]] + Vector2(-0.55, 0.6) * leg, tuck)
			turn += deg_to_rad(38.0) * tuck
		_leg_ik(q, to, turn, 1.0 if lie > 0.5 or (sit > 0.5 and hind) else 0.0)
	order_key = ""


# --- drawing ------------------------------------------------------------------------------------------------------------
func triangles() -> PackedInt32Array:
	return _order(order_key)

func transform(place: Vector2, scale: float, flip := false) -> Transform2D:
	var k := scale * size
	return Transform2D(0.0, Vector2(-k if flip else k, k) * squash, 0.0, place)

func draw(canvas: RID, place: Transform2D, tint := Color.WHITE) -> void:
	if points.is_empty():
		return
	RenderingServer.canvas_item_add_set_transform(canvas, place)
	var paint := colors
	if tint != Color.WHITE:
		paint = colors.duplicate()
		for i in paint.size():
			paint[i] *= tint
	RenderingServer.canvas_item_add_triangle_array(canvas, triangles(), points, paint, uvs, PackedInt32Array(), PackedFloat32Array(), texture.get_rid())

## Where a bone is, in the units of the cell.
func spot(bone: String) -> Vector2:
	return P[at[bone]] if at.has(bone) else Vector2.ZERO

func tip() -> Vector2:
	return P[at["tool"]] + (sockets.get("tip", sockets["tool"]) - sockets["tool"]).rotated(W[at["tool"]]) if slots.has("tool") and sockets.has("tool") else spot("hand_r")

func extent() -> Rect2:
	if points.is_empty():
		return Rect2()
	var r := Rect2(points[0], Vector2.ZERO)
	for i in triangles():
		r = r.expand(points[i])
	return r
