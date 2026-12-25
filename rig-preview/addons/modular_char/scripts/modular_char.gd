extends Node2D
class_name ModularChar

signal animation_finished(anim_name: String)
signal animation_looped(anim_name: String)
signal animation_started(anim_name: String)
signal attack_finished
signal facing_changed(new_sign: float)

const Z_SHADOW: int = 0
const Z_LEG_BACK: int = 1
const Z_LEG_FRONT: int = 2
const Z_BODY: int = 4
const Z_CAPE: int = 5
const Z_HEAD: int = 6
const Z_MOUTH: int = 7
const Z_SHIELD: int = 8
const Z_WEAPON: int = 9

@export_group("Body Parts")
@export var body_part: ModularCharBodyPart
@export var head_part: ModularCharBodyPart
@export var mouth_part: ModularCharBodyPart
@export var leg_front_part: ModularCharBodyPart
@export var leg_back_part: ModularCharBodyPart
@export var cape_part: ModularCharBodyPart

@export_group("Equipment")
@export var weapon: ModularCharWeapon
@export var shield_part: ModularCharBodyPart

@export_group("Shadow")
@export var shadow_part: ModularCharBodyPart
@export var show_shadow: bool = true
@export_range(0.0, 1.0, 0.05) var shadow_opacity: float = 0.3

var facing_sign: float = 1.0
var _anim_player: ModularCharAnimationPlayer = ModularCharAnimationPlayer.new()
var _weapon_attacking: bool = false
var _weapon_attack_elapsed: float = 0.0
var _weapon_attack_duration: float = 0.0
var _shadow_distance_percent: float = 100.0
var _weapon_aim_override: bool = false
var _weapon_aim_angle: float = 0.0

var _body_instance: Node2D = null
var _head_instance: Node2D = null
var _mouth_instance: Node2D = null
var _leg_front_instance: Node2D = null
var _leg_back_instance: Node2D = null
var _cape_instance: Node2D = null
var _shield_instance: Node2D = null
var _weapon_instance: Node2D = null
var _shadow_instance: Node2D = null

var _default_marker_positions: Dictionary = {}
var _default_marker_rotations: Dictionary = {}
var _body_anchor_default_position: Vector2 = Vector2.ZERO
var _body_anchor_default_rotation: float = 0.0
var _shadow_default_position: Vector2 = Vector2.ZERO

@onready var rig: Node2D = $Rig
@onready var body_anchor: Node2D = $Rig/BodyAnchor
@onready var head_marker: Marker2D = $Rig/BodyAnchor/HeadMarker
@onready var mouth_marker: Marker2D = $Rig/BodyAnchor/MouthMarker
@onready var cape_marker: Marker2D = $Rig/BodyAnchor/CapeMarker
@onready var shield_marker: Marker2D = $Rig/BodyAnchor/ShieldMarker
@onready var weapon_marker: Marker2D = $Rig/BodyAnchor/WeaponMarker
@onready var leg_front_marker: Marker2D = $Rig/LegFrontMarker
@onready var leg_back_marker: Marker2D = $Rig/LegBackMarker
@onready var shadow_marker: Marker2D = $Rig/ShadowMarker


func _ready() -> void:
	_cache_defaults()
	_instantiate_all_parts()


func _process(delta: float) -> void:
	_reset_pose()
	_apply_weapon_base()
	var result: Dictionary = _anim_player.advance(delta)
	var pose: ModularCharPose = result.get("pose") as ModularCharPose
	if pose != null:
		_apply_pose(pose)
	_advance_weapon_animation(delta)
	_sync_instances_to_markers()
	_apply_facing()
	_apply_shadow()
	var started: String = result.get("started", "")
	if not started.is_empty():
		animation_started.emit(started)
	var finished: String = result.get("finished", "")
	if not finished.is_empty():
		animation_finished.emit(finished)
	var looped: String = result.get("looped", "")
	if not looped.is_empty():
		animation_looped.emit(looped)


# --- initialization ---

func _cache_defaults() -> void:
	var markers: Array[Marker2D] = [
		head_marker, mouth_marker, cape_marker, shield_marker,
		weapon_marker, leg_front_marker, leg_back_marker
	]
	for marker: Marker2D in markers:
		_default_marker_positions[marker.name] = marker.position
		_default_marker_rotations[marker.name] = marker.rotation
	_body_anchor_default_position = body_anchor.position
	_body_anchor_default_rotation = body_anchor.rotation
	_shadow_default_position = shadow_marker.position


func _instantiate_all_parts() -> void:
	_body_instance = _instantiate_part(body_part, Z_BODY)
	_head_instance = _instantiate_part(head_part, Z_HEAD)
	_mouth_instance = _instantiate_part(mouth_part, Z_MOUTH)
	_leg_front_instance = _instantiate_part(leg_front_part, Z_LEG_FRONT)
	_leg_back_instance = _instantiate_part(leg_back_part, Z_LEG_BACK)
	_cape_instance = _instantiate_part(cape_part, Z_CAPE)
	_shield_instance = _instantiate_part(shield_part, Z_SHIELD)
	_weapon_instance = _instantiate_weapon(weapon)
	_shadow_instance = _instantiate_part(shadow_part, Z_SHADOW)


# --- part management ---

func _instantiate_part(part: ModularCharBodyPart, z: int) -> Node2D:
	if part == null or part.scene == null:
		return null
	var instance: Node2D = part.scene.instantiate() as Node2D
	instance.z_index = z
	instance.scale = part.scale
	rig.add_child(instance)
	return instance


func _instantiate_weapon(w: ModularCharWeapon) -> Node2D:
	if w == null or w.scene == null:
		return null
	var instance: Node2D = w.scene.instantiate() as Node2D
	instance.z_index = Z_WEAPON
	rig.add_child(instance)
	return instance


func _free_instance(instance: Node2D) -> void:
	if instance != null and is_instance_valid(instance):
		instance.queue_free()


# --- body part setters ---

func set_body(part: ModularCharBodyPart) -> void:
	body_part = part
	_free_instance(_body_instance)
	_body_instance = _instantiate_part(part, Z_BODY)


func set_head(part: ModularCharBodyPart) -> void:
	head_part = part
	_free_instance(_head_instance)
	_head_instance = _instantiate_part(part, Z_HEAD)


func set_mouth(part: ModularCharBodyPart) -> void:
	mouth_part = part
	_free_instance(_mouth_instance)
	_mouth_instance = _instantiate_part(part, Z_MOUTH)


func set_leg_front(part: ModularCharBodyPart) -> void:
	leg_front_part = part
	_free_instance(_leg_front_instance)
	_leg_front_instance = _instantiate_part(part, Z_LEG_FRONT)


func set_leg_back(part: ModularCharBodyPart) -> void:
	leg_back_part = part
	_free_instance(_leg_back_instance)
	_leg_back_instance = _instantiate_part(part, Z_LEG_BACK)


func set_cape(part: ModularCharBodyPart) -> void:
	cape_part = part
	_free_instance(_cape_instance)
	_cape_instance = _instantiate_part(part, Z_CAPE)


func clear_cape() -> void:
	cape_part = null
	_free_instance(_cape_instance)
	_cape_instance = null


func set_shield(part: ModularCharBodyPart) -> void:
	shield_part = part
	_free_instance(_shield_instance)
	_shield_instance = _instantiate_part(part, Z_SHIELD)


func clear_shield() -> void:
	shield_part = null
	_free_instance(_shield_instance)
	_shield_instance = null


func set_weapon(w: ModularCharWeapon) -> void:
	weapon = w
	_free_instance(_weapon_instance)
	_weapon_instance = _instantiate_weapon(w)
	_weapon_attacking = false


func clear_weapon() -> void:
	weapon = null
	_free_instance(_weapon_instance)
	_weapon_instance = null
	_weapon_attacking = false


func set_shadow(part: ModularCharBodyPart) -> void:
	shadow_part = part
	_free_instance(_shadow_instance)
	_shadow_instance = _instantiate_part(part, Z_SHADOW)


# --- facing ---

func set_facing(sign_value: float) -> void:
	var new_sign: float = 1.0 if sign_value >= 0.0 else -1.0
	if facing_sign == new_sign:
		return
	facing_sign = new_sign
	facing_changed.emit(facing_sign)


func get_facing() -> float:
	return facing_sign


func _apply_facing() -> void:
	rig.scale = Vector2(facing_sign, 1.0)


# --- shadow ---

func set_shadow_visible(value: bool) -> void:
	show_shadow = value


func set_shadow_opacity(opacity: float) -> void:
	shadow_opacity = opacity


func set_shadow_distance(percent: float) -> void:
	_shadow_distance_percent = clampf(percent, 0.0, 100.0)


func _apply_shadow() -> void:
	if _shadow_instance == null:
		return
	var factor: float = _shadow_distance_percent / 100.0
	_shadow_instance.visible = show_shadow and factor > 0.01
	_shadow_instance.modulate.a = shadow_opacity
	if shadow_part != null:
		_shadow_instance.scale = shadow_part.scale * factor


# --- block ---

func set_blocking(enabled: bool, transition_time: float = 0.08) -> void:
	if enabled:
		play_animation("block", -1.0, transition_time)
	else:
		play_animation("idle", -1.0, transition_time)


func is_blocking() -> bool:
	return get_current_animation() == "block"


# --- animation api ---

func register_animation(anim_name: String, animation: ModularCharAnimation) -> void:
	_anim_player.register(anim_name, animation)


func unregister_animation(anim_name: String) -> void:
	_anim_player.unregister(anim_name)


func has_animation(anim_name: String) -> bool:
	return _anim_player.has(anim_name)


func get_animation_names() -> PackedStringArray:
	return _anim_player.get_names()


func play_animation(anim_name: String, duration: float = -1.0, transition_time: float = 0.1) -> void:
	if _anim_player.play(anim_name, duration, transition_time):
		animation_started.emit(anim_name)


func queue_animation(anim_name: String, duration: float = -1.0, transition_time: float = 0.1) -> void:
	_anim_player.queue(anim_name, duration, transition_time)


func stop_animation() -> void:
	var stopped: String = _anim_player.stop()
	if not stopped.is_empty():
		animation_finished.emit(stopped)


func is_animation_playing() -> bool:
	return _anim_player.is_playing()


func get_current_animation() -> String:
	return _anim_player.get_current_name()


func get_animation_progress() -> float:
	return _anim_player.get_progress()


# --- weapon attack ---

func attack() -> void:
	if weapon == null or _weapon_attacking:
		return
	var config: Dictionary = _get_weapon_anim_config(weapon.animation_type)
	_weapon_attack_duration = config["attack_duration"] as float
	_weapon_attack_elapsed = 0.0
	_weapon_attacking = true


func is_attacking() -> bool:
	return _weapon_attacking


func _advance_weapon_animation(delta: float) -> void:
	if not _weapon_attacking:
		return
	_weapon_attack_elapsed += delta
	if _weapon_attack_elapsed >= _weapon_attack_duration:
		_weapon_attacking = false
		attack_finished.emit()


# --- weapon aim ---

func set_weapon_aim_override(enabled: bool, angle_rad: float = 0.0) -> void:
	_weapon_aim_override = enabled
	_weapon_aim_angle = angle_rad


func is_weapon_aim_override() -> bool:
	return _weapon_aim_override


func get_weapon_tip_position() -> Vector2:
	if weapon == null or _weapon_instance == null:
		return global_position
	var config: Dictionary = _get_weapon_anim_config(weapon.animation_type)
	return _weapon_instance.to_global(config["marker_position"] as Vector2)


# --- pose system ---

func _reset_pose() -> void:
	body_anchor.position = _body_anchor_default_position
	body_anchor.rotation = _body_anchor_default_rotation
	var all_markers: Array[Marker2D] = [
		head_marker, mouth_marker, cape_marker, shield_marker,
		weapon_marker, leg_front_marker, leg_back_marker
	]
	for marker: Marker2D in all_markers:
		marker.position = _default_marker_positions[marker.name]
		marker.rotation = _default_marker_rotations[marker.name]
	shadow_marker.position = _shadow_default_position


func _apply_pose(pose: ModularCharPose) -> void:
	# body anchor
	body_anchor.position += pose.get_position_offset("body")
	body_anchor.rotation += pose.get_rotation_offset("body")
	# markers
	head_marker.position += pose.get_position_offset("head")
	head_marker.rotation += pose.get_rotation_offset("head")
	mouth_marker.position += pose.get_position_offset("mouth")
	mouth_marker.rotation += pose.get_rotation_offset("mouth")
	cape_marker.position += pose.get_position_offset("cape")
	cape_marker.rotation += pose.get_rotation_offset("cape")
	shield_marker.position += pose.get_position_offset("shield")
	shield_marker.rotation += pose.get_rotation_offset("shield")
	leg_front_marker.position += pose.get_position_offset("leg_front")
	leg_front_marker.rotation += pose.get_rotation_offset("leg_front")
	leg_back_marker.position += pose.get_position_offset("leg_back")
	leg_back_marker.rotation += pose.get_rotation_offset("leg_back")
	# shadow
	var shadow_scale_mult: Vector2 = pose.get_scale_multiplier("shadow")
	if not shadow_scale_mult.is_equal_approx(Vector2.ONE) and _shadow_instance != null and shadow_part != null:
		_shadow_instance.scale = shadow_part.scale * shadow_scale_mult
	shadow_marker.position = _shadow_default_position + pose.get_position_offset("shadow")


func _apply_weapon_base() -> void:
	if weapon == null:
		return
	var config: Dictionary = _get_weapon_anim_config(weapon.animation_type)
	var rot: float = config["idle_rotation"] as float
	var pos: Vector2 = config["idle_position"] as Vector2
	if _weapon_attacking:
		var t: float = clampf(_weapon_attack_elapsed / _weapon_attack_duration, 0.0, 1.0)
		rot += _lerp_keyframes_float(config["keyframes"] as Array, config["rotations"] as Array, t)
		pos += _lerp_keyframes_vector2(config["keyframes"] as Array, config["positions"] as Array, t)
	weapon_marker.rotation += deg_to_rad(rot)
	weapon_marker.position += pos + weapon.offset


# --- sync instances to markers ---

func _sync_instances_to_markers() -> void:
	_sync_body_part(_body_instance, body_part, body_anchor)
	_sync_body_part(_head_instance, head_part, head_marker)
	_sync_body_part(_mouth_instance, mouth_part, mouth_marker)
	_sync_body_part(_leg_front_instance, leg_front_part, leg_front_marker)
	_sync_body_part(_leg_back_instance, leg_back_part, leg_back_marker)
	_sync_body_part(_cape_instance, cape_part, cape_marker)
	_sync_body_part(_shield_instance, shield_part, shield_marker)
	_sync_weapon_instance()
	_sync_shadow_instance()


func _sync_body_part(instance: Node2D, part: ModularCharBodyPart, marker: Node2D) -> void:
	if instance == null:
		return
	instance.global_position = marker.global_position
	instance.global_rotation = marker.global_rotation
	if part != null and part.offset != Vector2.ZERO:
		instance.position += part.offset


func _sync_weapon_instance() -> void:
	if _weapon_instance == null:
		return
	_weapon_instance.global_position = weapon_marker.global_position
	if _weapon_aim_override:
		_weapon_instance.global_rotation = _weapon_aim_angle
	else:
		_weapon_instance.global_rotation = weapon_marker.global_rotation


func _sync_shadow_instance() -> void:
	if _shadow_instance == null:
		return
	_shadow_instance.global_position = shadow_marker.global_position
	if shadow_part != null and shadow_part.offset != Vector2.ZERO:
		_shadow_instance.position += shadow_part.offset


# --- weapon animation interpolation ---

func _lerp_keyframes_float(keyframes: Array, values: Array, t: float) -> float:
	var idx: int = 0
	for i: int in range(keyframes.size()):
		if (keyframes[i] as float) <= t:
			idx = i
	var next_idx: int = mini(idx + 1, keyframes.size() - 1)
	if idx == next_idx:
		return values[idx] as float
	var span: float = (keyframes[next_idx] as float) - (keyframes[idx] as float)
	if span <= 0.0:
		return values[next_idx] as float
	var local_t: float = (t - (keyframes[idx] as float)) / span
	return lerpf(values[idx] as float, values[next_idx] as float, local_t)


func _lerp_keyframes_vector2(keyframes: Array, values: Array, t: float) -> Vector2:
	var idx: int = 0
	for i: int in range(keyframes.size()):
		if (keyframes[i] as float) <= t:
			idx = i
	var next_idx: int = mini(idx + 1, keyframes.size() - 1)
	if idx == next_idx:
		return values[idx] as Vector2
	var span: float = (keyframes[next_idx] as float) - (keyframes[idx] as float)
	if span <= 0.0:
		return values[next_idx] as Vector2
	var local_t: float = (t - (keyframes[idx] as float)) / span
	return (values[idx] as Vector2).lerp(values[next_idx] as Vector2, local_t)


# --- weapon animation configs ---

static func _get_weapon_anim_config(anim_type: ModularCharWeapon.AnimationType) -> Dictionary:
	match anim_type:
		ModularCharWeapon.AnimationType.SWORD:
			return {
				"idle_rotation": -120.0,
				"idle_position": Vector2(-14.0, -2.0),
				"attack_duration": 0.5,
				"marker_position": Vector2(12.0, -2.0),
				"keyframes": [0.0, 0.4, 0.65, 1.0],
				"rotations": [0.0, 125.0, 125.0, 0.0],
				"positions": [Vector2.ZERO, Vector2(24.0, 4.0), Vector2(22.8, 3.5), Vector2.ZERO],
			}
		ModularCharWeapon.AnimationType.SPEAR:
			return {
				"idle_rotation": -10.0,
				"idle_position": Vector2.ZERO,
				"attack_duration": 0.45,
				"marker_position": Vector2(18.0, -1.0),
				"keyframes": [0.0, 0.3, 0.55, 0.75, 1.0],
				"rotations": [0.0, 10.0, 13.0, 11.7, 0.0],
				"positions": [Vector2.ZERO, Vector2(-6.0, 0.0), Vector2(16.0, -2.0), Vector2(14.0, -1.0), Vector2.ZERO],
			}
		ModularCharWeapon.AnimationType.THROW:
			return {
				"idle_rotation": -30.0,
				"idle_position": Vector2(-3.0, -10.0),
				"attack_duration": 0.38,
				"marker_position": Vector2(8.0, -4.0),
				"keyframes": [0.0, 0.35, 0.6, 1.0],
				"rotations": [0.0, 50.0, 35.0, 0.0],
				"positions": [Vector2.ZERO, Vector2(17.0, 8.0), Vector2(15.0, 10.0), Vector2.ZERO],
			}
		ModularCharWeapon.AnimationType.CROSSBOW:
			return {
				"idle_rotation": 0.0,
				"idle_position": Vector2(4.0, 0.0),
				"attack_duration": 0.35,
				"marker_position": Vector2(16.0, 0.0),
				"keyframes": [0.0, 0.15, 0.35, 0.65, 1.0],
				"rotations": [0.0, -3.0, 8.0, 3.0, 0.0],
				"positions": [Vector2.ZERO, Vector2(3.0, 0.0), Vector2(-10.0, 0.0), Vector2(-4.0, 0.0), Vector2.ZERO],
			}
		ModularCharWeapon.AnimationType.GUN:
			return {
				"idle_rotation": 20.0,
				"idle_position": Vector2(0.0, 2.0),
				"attack_duration": 0.3,
				"marker_position": Vector2(18.0, 0.0),
				"keyframes": [0.0, 0.25, 0.45, 0.7, 1.0],
				"rotations": [0.0, -20.0, -28.0, -15.0, 0.0],
				"positions": [Vector2.ZERO, Vector2(-8.0, 0.0), Vector2(-5.0, -1.0), Vector2(-2.0, 0.0), Vector2.ZERO],
			}
		ModularCharWeapon.AnimationType.BOW:
			return {
				"idle_rotation": 20.0,
				"idle_position": Vector2(3.0, 0.0),
				"attack_duration": 0.5,
				"marker_position": Vector2(14.0, -1.0),
				"keyframes": [0.0, 0.4, 0.55, 0.75, 1.0],
				"rotations": [0.0, -20.0, -25.0, -10.0, 0.0],
				"positions": [Vector2.ZERO, Vector2(-10.0, -1.0), Vector2(3.0, 0.0), Vector2(1.0, 0.0), Vector2.ZERO],
			}
	return {}
