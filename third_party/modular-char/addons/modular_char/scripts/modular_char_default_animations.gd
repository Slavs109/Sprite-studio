class_name ModularCharDefaultAnimations


static func _pose(pos: Dictionary = {}, rot: Dictionary = {}, scl: Dictionary = {}) -> ModularCharPose:
	var p: ModularCharPose = ModularCharPose.new()
	p.position_offsets = pos
	p.rotation_offsets = rot
	p.scale_multipliers = scl
	return p


static func idle() -> ModularCharAnimation:
	var anim: ModularCharAnimation = ModularCharAnimation.new()
	anim.loop = true
	anim.default_duration = 1.2
	anim.keyframes = [0.0, 0.5, 1.0]
	var down: ModularCharPose = _pose(
		{"body": Vector2(0, 0.6), "head": Vector2(0, 0.3), "mouth": Vector2(0, 0.3)},
		{"cape": deg_to_rad(-1.0), "shield": deg_to_rad(1.0)}
	)
	var up: ModularCharPose = _pose(
		{"body": Vector2(0, -0.6), "head": Vector2(0, -0.3), "mouth": Vector2(0, -0.3)},
		{"cape": deg_to_rad(-5.0), "shield": deg_to_rad(-1.0)}
	)
	anim.poses = [down, up, down]
	return anim


static func walk() -> ModularCharAnimation:
	var anim: ModularCharAnimation = ModularCharAnimation.new()
	anim.loop = true
	anim.default_duration = 0.55
	anim.keyframes = [0.0, 0.25, 0.5, 0.75, 1.0]
	var stride_r: ModularCharPose = _pose(
		{"body": Vector2(0, -2.0), "head": Vector2(0, -0.8), "mouth": Vector2(0, -0.8), "leg_front": Vector2(1.4, 4.6), "leg_back": Vector2(-1.4, 0.0)},
		{"body": 0.03, "cape": 0.14, "shield": 0.1, "leg_front": 0.28, "leg_back": -0.28}
	)
	var center_up: ModularCharPose = _pose(
		{"body": Vector2(0, -1.0), "head": Vector2(0, -0.4), "mouth": Vector2(0, -0.4)},
		{}
	)
	var stride_l: ModularCharPose = _pose(
		{"body": Vector2(0, -2.0), "head": Vector2(0, -0.8), "mouth": Vector2(0, -0.8), "leg_front": Vector2(-1.4, 0.0), "leg_back": Vector2(1.4, 4.6)},
		{"body": -0.03, "cape": -0.14, "shield": -0.1, "leg_front": -0.28, "leg_back": 0.28}
	)
	anim.poses = [center_up, stride_r, center_up, stride_l, center_up]
	return anim


static func run() -> ModularCharAnimation:
	var anim: ModularCharAnimation = ModularCharAnimation.new()
	anim.loop = true
	anim.default_duration = 0.38
	anim.keyframes = [0.0, 0.25, 0.5, 0.75, 1.0]
	var stride_r: ModularCharPose = _pose(
		{"body": Vector2(0, -3.2), "head": Vector2(0, -1.3), "mouth": Vector2(0, -1.3), "leg_front": Vector2(2.2, 7.0), "leg_back": Vector2(-2.2, 0.0)},
		{"body": 0.05, "cape": 0.22, "shield": 0.18, "leg_front": 0.42, "leg_back": -0.42}
	)
	var center_up: ModularCharPose = _pose(
		{"body": Vector2(0, -1.6), "head": Vector2(0, -0.7), "mouth": Vector2(0, -0.7)},
		{}
	)
	var stride_l: ModularCharPose = _pose(
		{"body": Vector2(0, -3.2), "head": Vector2(0, -1.3), "mouth": Vector2(0, -1.3), "leg_front": Vector2(-2.2, 0.0), "leg_back": Vector2(2.2, 7.0)},
		{"body": -0.05, "cape": -0.22, "shield": -0.18, "leg_front": -0.42, "leg_back": 0.42}
	)
	anim.poses = [center_up, stride_r, center_up, stride_l, center_up]
	return anim


static func jump() -> ModularCharAnimation:
	var anim: ModularCharAnimation = ModularCharAnimation.new()
	anim.loop = false
	anim.default_duration = 0.42
	anim.keyframes = [0.0, 0.15, 0.5, 0.85, 1.0]
	var squat: ModularCharPose = _pose(
		{"body": Vector2(0, 2.0), "leg_front": Vector2(0.5, 1.0), "leg_back": Vector2(-0.5, 1.0)},
		{"cape": deg_to_rad(3.0)}
	)
	var launch: ModularCharPose = _pose(
		{"body": Vector2(0, -3.0), "head": Vector2(0, -2.0), "mouth": Vector2(0, -2.0)},
		{"cape": deg_to_rad(-12.0)}
	)
	var peak: ModularCharPose = _pose(
		{"body": Vector2(0, -5.0), "head": Vector2(0, -3.0), "mouth": Vector2(0, -3.0)},
		{"cape": deg_to_rad(-18.0), "shield": deg_to_rad(10.0)}
	)
	var descend: ModularCharPose = _pose(
		{"body": Vector2(0, -2.0), "head": Vector2(0, -1.0), "mouth": Vector2(0, -1.0)},
		{"cape": deg_to_rad(-6.0)}
	)
	var land: ModularCharPose = _pose(
		{"body": Vector2(0, 2.5), "leg_front": Vector2(0.8, 1.5), "leg_back": Vector2(-0.8, 1.5)},
		{"cape": deg_to_rad(4.0)}
	)
	anim.poses = [squat, launch, peak, descend, land]
	return anim


static func hit() -> ModularCharAnimation:
	var anim: ModularCharAnimation = ModularCharAnimation.new()
	anim.loop = false
	anim.default_duration = 0.18
	anim.keyframes = [0.0, 0.4, 1.0]
	var rest: ModularCharPose = _pose({}, {})
	var impact: ModularCharPose = _pose(
		{"body": Vector2(-1.5, 0.0), "head": Vector2(0, 2.5), "mouth": Vector2(0, 2.0)},
		{"head": deg_to_rad(-10.0), "mouth": deg_to_rad(-8.0)}
	)
	anim.poses = [rest, impact, rest]
	return anim


static func block() -> ModularCharAnimation:
	var anim: ModularCharAnimation = ModularCharAnimation.new()
	anim.loop = true
	anim.default_duration = 0.2
	anim.keyframes = [0.0, 1.0]
	var pose: ModularCharPose = _pose(
		{"body": Vector2(-2.0, 0.0), "head": Vector2(0, -1.5), "shield": Vector2(10.0, -5.0)},
		{"shield": deg_to_rad(-30.0), "cape": deg_to_rad(-7.0)}
	)
	anim.poses = [pose, pose]
	return anim


static func death() -> ModularCharAnimation:
	var anim: ModularCharAnimation = ModularCharAnimation.new()
	anim.loop = false
	anim.default_duration = 0.48
	anim.keyframes = [0.0, 1.0]
	var rest: ModularCharPose = _pose({}, {})
	var collapsed: ModularCharPose = _pose(
		{"body": Vector2(0, 12.0), "head": Vector2(-4.0, 6.0), "mouth": Vector2(-4.0, 6.0), "leg_front": Vector2(3.0, 2.0), "leg_back": Vector2(1.5, 1.0)},
		{"body": deg_to_rad(90.0), "shield": deg_to_rad(-20.0)},
		{"shadow": Vector2(1.08, 1.08)}
	)
	anim.poses = [rest, collapsed]
	return anim


static func register_defaults(character: Node) -> void:
	character.register_animation("idle", idle())
	character.register_animation("walk", walk())
	character.register_animation("run", run())
	character.register_animation("jump", jump())
	character.register_animation("hit", hit())
	character.register_animation("block", block())
	character.register_animation("death", death())
