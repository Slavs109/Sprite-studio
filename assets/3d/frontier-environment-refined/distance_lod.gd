extends Node3D
## Reusable visual-only, two-tier distance LOD. Each source keeps its local pivot.
## Both PackedScenes are cached in memory; switching removes hidden draw/shadow
## work, not memory. Keep collision, navigation and game logic outside these nodes.

enum Tier { CLOSE, STANDARD }

var _close: Node3D
var _standard: Node3D
var _enter_close_squared: float
var _enter_standard_squared: float
var _tier: Tier = Tier.CLOSE
var _switches: int = 0

func _ready() -> void:
	set_process(_close != null)

func configure(close_scene: PackedScene, standard_scene: PackedScene,
		enter_close_m: float, enter_standard_m: float) -> bool:
	# Reject malformed or repeated configuration without modifying the scene tree.
	if _close != null or close_scene == null or standard_scene == null:
		return false
	if not is_finite(enter_close_m) or not is_finite(enter_standard_m):
		return false
	if enter_close_m < 0.0 or enter_standard_m <= enter_close_m:
		return false
	var close_node := close_scene.instantiate()
	var standard_node := standard_scene.instantiate()
	if not close_node is Node3D or not standard_node is Node3D:
		close_node.free()
		standard_node.free()
		return false
	_close = close_node as Node3D
	_standard = standard_node as Node3D
	_enter_close_squared = enter_close_m * enter_close_m
	_enter_standard_squared = enter_standard_m * enter_standard_m
	_close.visible = true
	_standard.visible = false
	add_child(_close)
	add_child(_standard)
	set_process(true)
	return true

func _process(_delta: float) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera != null:
		update_camera_position(camera.global_position)

func update_camera_position(camera_world_position: Vector3) -> void:
	if _close == null or not is_inside_tree() or not camera_world_position.is_finite():
		return
	var distance_squared := global_position.distance_squared_to(camera_world_position)
	# Hold the current tier in the hysteresis band. The thresholds are inclusive
	# at their respective transitions, and far/near crossings each switch once.
	if _tier == Tier.CLOSE and distance_squared >= _enter_standard_squared:
		_set_tier(Tier.STANDARD)
	elif _tier == Tier.STANDARD and distance_squared <= _enter_close_squared:
		_set_tier(Tier.CLOSE)

func _set_tier(tier: Tier) -> void:
	if tier == _tier:
		return
	_tier = tier
	_close.visible = _tier == Tier.CLOSE
	_standard.visible = _tier == Tier.STANDARD
	_switches += 1

func current_tier() -> Tier:
	return _tier

func switch_count() -> int:
	return _switches

func visible_tier_count() -> int:
	if _close == null:
		return 0
	return int(_close.visible) + int(_standard.visible)
