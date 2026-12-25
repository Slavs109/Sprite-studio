extends RefCounted
## Two-link planar IK in a shared coordinate space. Returns absolute segment angles.
static func solve(origin: Vector2, target: Vector2, upper: float, lower: float, bend: float = 1.0) -> Dictionary:
	if upper <= 0.0 or lower <= 0.0:
		return {"valid": false}
	var offset := target - origin
	var distance := offset.length()
	var minimum := absf(upper - lower)
	var maximum := upper + lower
	var epsilon := minf(0.0001, minf(upper, lower) * 0.1)
	var d := clampf(distance, minimum + epsilon, maximum - epsilon)
	var heading := offset.angle() if distance > epsilon else 0.0
	var sign_value := -1.0 if bend < 0.0 else 1.0
	var shoulder := heading - sign_value * acos(clampf((upper * upper + d * d - lower * lower) / (2.0 * upper * d), -1.0, 1.0))
	var elbow := sign_value * acos(clampf((d * d - upper * upper - lower * lower) / (2.0 * upper * lower), -1.0, 1.0))
	var joint := origin + Vector2.from_angle(shoulder) * upper
	var endpoint := joint + Vector2.from_angle(shoulder + elbow) * lower
	return {"valid": true, "upper_angle": shoulder, "lower_angle": shoulder + elbow, "relative_angle": elbow, "joint": joint, "endpoint": endpoint, "reachable": distance >= minimum and distance <= maximum}

## The same solution as solve(), as bare angles (upper, lower) for code that runs many times a frame.
static func angles(offset: Vector2, upper: float, lower: float, bend: float) -> Vector2:
	var d := clampf(offset.length(), absf(upper - lower) + 0.001, upper + lower - 0.001)
	var first := offset.angle() - bend * acos(clampf((upper * upper + d * d - lower * lower) / (2.0 * upper * d), -1.0, 1.0))
	return Vector2(first, first + bend * acos(clampf((d * d - upper * upper - lower * lower) / (2.0 * upper * lower), -1.0, 1.0)))
