extends Node3D
## Attach to a Node3D containing one instance of ModularKnight.glb.
## The equipment manifest is adjacent to this script.
@export var initial_preset: String = "dusk_knight"
const MANIFEST_PATH := "equipment.json"
var catalog: Dictionary = {}
var parts: Dictionary = {}
var equipped: Dictionary = {}

func _ready() -> void:
	var file := FileAccess.open(get_script().resource_path.get_base_dir().path_join(MANIFEST_PATH), FileAccess.READ)
	if file == null:
		push_error("Knight equipment manifest missing")
		return
	var data: Variant = JSON.parse_string(file.get_as_text())
	if not data is Dictionary:
		push_error("Knight equipment manifest invalid")
		return
	catalog = data
	_collect(self)
	if not set_preset(initial_preset):
		push_error("Could not equip initial knight preset")

func _collect(root: Node) -> void:
	if root is MeshInstance3D:
		parts[String(root.name)] = root
	for child in root.get_children():
		_collect(child)

func _slot_of(part: String) -> String:
	for slot: String in catalog.get("slots", {}):
		if part in catalog.slots[slot]:
			return slot
	return ""

func set_preset(preset: String) -> bool:
	if not catalog.get("presets", {}).has(preset):
		return false
	var next: Dictionary = {}
	for part: String in catalog.presets[preset]:
		var slot := _slot_of(part)
		if slot.is_empty() or not parts.has(part) or next.has(slot):
			return false
		next[slot] = part
	return _apply(next)

func equip(slot: String, part: String) -> bool:
	if not catalog.get("slots", {}).has(slot):
		return false
	if part.is_empty() and slot in ["face", "torso", "arm_left", "arm_right", "leg_left", "leg_right"]:
		return false
	if not part.is_empty() and (_slot_of(part) != slot or not parts.has(part)):
		return false
	var next := equipped.duplicate()
	if part.is_empty():
		next.erase(slot)
	else:
		next[slot] = part
	# A hood is integrated into the face mesh; it occupies the helmet slot.
	if slot == "face" and part in catalog.get("face_blocks_helmet", []):
		next.erase("helmet")
	if slot == "helmet" and not part.is_empty() and next.get("face", "") in catalog.get("face_blocks_helmet", []):
		next["face"] = "Cropped_Head"
	# Closed helmets crop long female hairstyles without changing the face family.
	if slot == "helmet" and part in catalog.get("closed_helmets", []):
		var face: String = next.get("face", "")
		var crops: Dictionary = catalog.get("face_crops", {})
		if crops.has(face):
			next["face"] = crops[face]
		elif catalog.get("helmet_faces", {}).has(part) and face not in crops.values():
			next["face"] = catalog.helmet_faces[part]
	# A two-handed weapon occupies both hands; equipping an offhand requires changing it.
	if slot == "main_hand" and part in catalog.get("two_handed", []):
		next.erase("off_hand")
	if slot == "off_hand" and not part.is_empty() and next.get("main_hand", "") in catalog.get("two_handed", []):
		return false
	return _apply(next)

func _apply(next: Dictionary) -> bool:
	for slot: String in next:
		if not parts.has(next[slot]):
			return false
	if next.get("face", "") in catalog.get("face_blocks_helmet", []) and next.has("helmet"):
		return false
	if next.has("helmet"):
		var face: String = next.get("face", "")
		var crops: Dictionary = catalog.get("face_crops", {})
		if next.helmet in catalog.get("closed_helmets", []) and crops.has(face) and face != catalog.get("helmet_faces", {}).get(next.helmet, ""):
			return false
		if catalog.get("helmet_faces", {}).has(next.helmet) and face != catalog.helmet_faces[next.helmet] and face not in crops.values():
			return false
	if next.get("main_hand", "") in catalog.get("two_handed", []) and next.has("off_hand"):
		return false
	for slot: String in catalog.slots:
		for part: String in catalog.slots[slot]:
			if parts.has(part):
				parts[part].visible = next.get(slot, "") == part
	equipped = next
	return true
