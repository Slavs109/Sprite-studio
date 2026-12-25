class_name ModularCharAnimationPlayer
extends RefCounted

var _registry: Dictionary = {}
var _current_name: String = ""
var _current_anim: ModularCharAnimation = null
var _current_duration: float = 0.0
var _elapsed: float = 0.0
var _queue: Array[Dictionary] = []
var _transition_from_pose: ModularCharPose = null
var _transition_duration: float = 0.0
var _transition_elapsed: float = 0.0
var _last_pose: ModularCharPose = null


func register(anim_name: String, animation: ModularCharAnimation) -> void:
	_registry[anim_name] = animation


func unregister(anim_name: String) -> void:
	_registry.erase(anim_name)


func has(anim_name: String) -> bool:
	return _registry.has(anim_name)


func get_names() -> PackedStringArray:
	return PackedStringArray(_registry.keys())


func play(anim_name: String, duration: float = -1.0, transition_time: float = 0.0) -> bool:
	if not _registry.has(anim_name):
		return false
	var anim: ModularCharAnimation = _registry[anim_name] as ModularCharAnimation
	# capture current pose for blending
	if transition_time > 0.0 and _last_pose != null:
		_transition_from_pose = _last_pose
		_transition_duration = transition_time
		_transition_elapsed = 0.0
	else:
		_transition_from_pose = null
		_transition_duration = 0.0
		_transition_elapsed = 0.0
	_current_name = anim_name
	_current_anim = anim
	_current_duration = duration if duration > 0.0 else anim.default_duration
	_elapsed = 0.0
	_queue.clear()
	return true


func queue(anim_name: String, duration: float = -1.0, transition_time: float = 0.1) -> void:
	_queue.append({
		"name": anim_name,
		"duration": duration,
		"transition_time": transition_time,
	})


func stop() -> String:
	var name: String = _current_name
	_current_name = ""
	_current_anim = null
	_elapsed = 0.0
	_transition_from_pose = null
	return name


func is_playing() -> bool:
	return _current_anim != null


func get_current_name() -> String:
	return _current_name


func get_progress() -> float:
	if _current_anim == null or _current_duration <= 0.0:
		return 0.0
	return clampf(_elapsed / _current_duration, 0.0, 1.0)


func advance(delta: float) -> Dictionary:
	var result: Dictionary = { "pose": null, "finished": "", "looped": "", "started": "" }
	if _current_anim == null:
		if _last_pose != null:
			result["pose"] = _last_pose
		return result
	_elapsed += delta
	# compute normalized time with easing
	var raw_t: float = clampf(_elapsed / _current_duration, 0.0, 1.0)
	var eased_t: float = ease(raw_t, _current_anim.easing)
	var sampled_pose: ModularCharPose = _current_anim.sample(eased_t)
	# apply transition blending
	if _transition_from_pose != null:
		_transition_elapsed += delta
		var blend_weight: float = clampf(_transition_elapsed / _transition_duration, 0.0, 1.0)
		sampled_pose = ModularCharPose.lerp_pose(_transition_from_pose, sampled_pose, blend_weight)
		if blend_weight >= 1.0:
			_transition_from_pose = null
	_last_pose = sampled_pose
	result["pose"] = sampled_pose
	# check completion
	if _elapsed >= _current_duration:
		if _current_anim.loop:
			_elapsed = fmod(_elapsed, _current_duration)
			result["looped"] = _current_name
		else:
			var finished_name: String = _current_name
			# try to play next from queue
			if not _queue.is_empty():
				var next: Dictionary = _queue.pop_front()
				play(next["name"], next["duration"], next["transition_time"])
				result["started"] = _current_name
			else:
				# hold last pose, stop advancing
				_current_anim = null
			result["finished"] = finished_name
	return result
