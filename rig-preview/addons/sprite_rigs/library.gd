extends RefCounted
## The rig library: parts and atlases, skeletons, clips and the catalog, read once. All of data/ is written by
## tools/rigs/build.py from the paper-craft pack and the master rigs.
const DIR := "res://addons/sprite_rigs/data/"
const RATE := 32
## Sockets that are no bones of the master rigs: what a hand holds, the bowstring, the mouth, a folded wing.
const EXTRA := {"humans": [["tool", "hand_r"], ["offhand", "hand_l"], ["nock", "tool"], ["arrow", "nock"], ["mouth", "jaw"]], "animals": [["fold_l", "wing_l"]]}
static var data := {}
static var catalog := {}
static var clips := {}          ## kind -> name -> {dur, loop, frames: RATE + 1 rows of channels, ...}
static var channel := {}        ## kind -> channel name -> column
static var skeletons := {}      ## rig -> [[bone, parent index], ...] parents first
static var textures := {}

static func json(name: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(DIR + name))

static func open() -> void:
	if not data.is_empty():
		return
	data = json("library.json")
	catalog = json("catalog.json")
	var table := json("clips.json")
	for kind in ["humans", "animals"]:
		textures[kind] = load(DIR + data[kind]["atlas"])
		channel[kind] = {}
		var names: Array = table[kind]["channels"]
		for i in names.size():
			channel[kind][names[i]] = i
		clips[kind] = {}
		for id in table[kind]["clips"]:
			clips[kind][id] = bake(table[kind]["clips"][id], names)
	var rigs := json("skeletons.json")
	for rig in rigs:
		var list: Array = rigs[rig] + EXTRA["humans" if rig == "citizen" else "animals"]
		var at := {}
		var out := []
		for b in list:
			if b[1] != null and not at.has(b[1]):
				continue        # no wings on this one
			at[b[0]] = out.size()
			out.append([b[0], -1 if b[1] == null else at[b[1]]])
		skeletons[rig] = out

## Keys, eased between, to evenly spaced rows.
static func bake(src: Dictionary, names: Array) -> Dictionary:
	var c := src.duplicate()
	c.erase("ch")
	var f := PackedFloat32Array()
	f.resize((RATE + 1) * names.size())
	for k in names.size():
		var rest := 1.0 if names[k] in ["scale_x", "scale_y"] else 0.0
		var keys: Array = src["ch"].get(names[k], [[0.0, rest], [1.0, rest]])
		var j := 0
		for i in RATE + 1:
			var t := float(i) / RATE
			while j < keys.size() - 2 and t > keys[j + 1][0]:
				j += 1
			var a: Array = keys[j]
			var b: Array = keys[j + 1]
			var u := clampf((t - a[0]) / (b[0] - a[0]), 0.0, 1.0)
			if keys.size() < 9:
				u = u * u * (3.0 - 2.0 * u)
			f[i * names.size() + k] = lerpf(a[1], b[1], u)
	c["frames"] = f
	return c

static func part(kind: String, id: String) -> Dictionary:
	return data[kind]["parts"][id]
