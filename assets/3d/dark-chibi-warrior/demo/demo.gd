extends Node3D
## Tap or press Space: next outfit. Swipe up or press A: next clip.
var ch: ModularCharacter
var outfit := 0
var clip := 0
const SHOW := ["combat_idle", "walk", "run", "attack_combo", "wave", "roll", "draw_weapon"]

func _ready() -> void:
	ch = ModularCharacter.new()
	add_child(ch)
	ch.load_preset(ch.catalog.presets["Ember Ranger"])
	ch.play("combat_idle")

func _input(e: InputEvent) -> void:
	if e is InputEventScreenDrag and e.velocity.y < -900 or e is InputEventKey and e.pressed and e.keycode == KEY_A:
		clip = (clip + 1) % SHOW.size()
		ch.play(SHOW[clip])
	elif e is InputEventMouseButton and e.pressed or e is InputEventKey and e.pressed and e.keycode == KEY_SPACE:
		var names: Array = ch.catalog.presets.keys()
		outfit = (outfit + 1) % names.size()
		ch.load_preset(ch.catalog.presets[names[outfit]])
