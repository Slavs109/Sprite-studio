class_name CitizenData
extends RefCounted
## Shared, read-only data: definitions, clips, the module kit and one animation library for every citizen.

const KIT := "res://exports/glb/citizens_kit.glb"
const ANIMS := "res://exports/glb/animations.glb"

static var _cache := {}

static func _json(path: String) -> Dictionary:
	if not _cache.has(path):
		_cache[path] = JSON.parse_string(FileAccess.get_file_as_string(path))
	return _cache[path]

static func clips() -> Dictionary: return _json("res://exports/godot/clips.json")
static func professions() -> Dictionary: return _json("res://exports/godot/citizens.json")
static func expressions() -> Dictionary: return _json("res://exports/godot/expressions.json")
static func manifest() -> Dictionary: return _json("res://manifest.json")

static func kit() -> PackedScene:
	if not _cache.has(KIT):
		_cache[KIT] = load(KIT)
	return _cache[KIT]

static func animation_library() -> AnimationLibrary:
	if _cache.has("lib"):
		return _cache["lib"]
	var scene: Node = (load(ANIMS) as PackedScene).instantiate()
	var player: AnimationPlayer = scene.find_children("*", "AnimationPlayer", true, false)[0]
	var lib := AnimationLibrary.new()
	var info := clips()
	for name in info:
		var anim: Animation = player.get_animation(name).duplicate()
		anim.loop_mode = Animation.LOOP_LINEAR if info[name]["loop"] else Animation.LOOP_NONE
		lib.add_animation(name, anim)
	scene.free()
	_cache["lib"] = lib
	return lib

## Deterministic random citizen: the same seed always gives the same person.
static func random_definition(seed_value: int) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var names := professions().keys().filter(func(n): return not n.begins_with("base_"))
	names.sort()
	var job: String = names[rng.randi() % names.size()]
	var builds := ["slim", "average", "average", "average", "stocky", "heavy"]
	var ages := ["child", "teen", "adult", "adult", "adult", "adult", "elder"]
	var factions := ["kingdom", "village", "merchant", "guild"]
	return {
		"seed": seed_value, "profession": job,
		"age": ages[rng.randi() % ages.size()], "build": builds[rng.randi() % builds.size()],
		"faction": factions[rng.randi() % factions.size()],
	}
