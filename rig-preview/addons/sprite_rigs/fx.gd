extends RefCounted
## What work throws about: earth, sparks, chips, water, steam, sleep. Small dots in one list; the oldest go first.
const KINDS := {        # colors, how many, spread, throw, weight, seconds, size
	"earth": [["7a5638", "a07a50"], 7, 60.0, 120.0, 420.0, 0.5, 5.0], "spark": [["ffd860", "ff9a3c", "fff6c8"], 8, 90.0, 190.0, 380.0, 0.32, 3.2],
	"wood": [["e0b070", "b47c44"], 6, 80.0, 140.0, 420.0, 0.5, 5.0], "stone": [["a8a8b0", "7c7c88", "d0d0d6"], 7, 80.0, 150.0, 440.0, 0.45, 5.0],
	"seed": [["d8b860", "8a6a34"], 5, 40.0, 40.0, 420.0, 0.45, 3.0], "leaf": [["8cb850", "d8c050"], 6, 70.0, 110.0, 160.0, 0.7, 5.0],
	"water": [["8cd0f0", "c8ecfa"], 2, 12.0, 60.0, 420.0, 0.5, 3.6], "steam": [["ffffff"], 1, 10.0, 26.0, -30.0, 1.1, 8.0],
	"magic": [["7ce0ff", "c8a0ff", "ffffff"], 12, 80.0, 120.0, -40.0, 0.7, 5.0], "zzz": [["ffffff"], 1, 6.0, 22.0, -10.0, 1.8, 15.0]}
const MOST := 60
var dots: Array = []
var _wait := 0.0

func burst(kind: String, at: Vector2, facing := 1.0) -> void:
	var k: Array = KINDS[kind]
	for i in int(k[1]):
		var v := Vector2(randf_range(-1.0, 1.0) * k[2] + facing * k[3] * 0.1, -k[3] * randf_range(0.5, 1.0))
		dots.append([kind, at, v, 0.0, k[5] * randf_range(0.7, 1.0), k[6] * randf_range(0.7, 1.1), Color(k[0][randi() % k[0].size()])])
	while dots.size() > MOST:
		dots.pop_front()

## A steady stream; called every frame while it lasts.
func stream(kind: String, at: Vector2, dt: float, facing := 1.0) -> void:
	_wait -= dt
	if _wait <= 0.0:
		_wait = {"zzz": 0.9, "steam": 0.25}.get(kind, 0.04)
		burst(kind, at, facing)

func advance(dt: float) -> void:
	for i in range(dots.size() - 1, -1, -1):
		var d: Array = dots[i]
		d[3] += dt
		if d[3] >= d[4]:
			dots.remove_at(i)
			continue
		d[2].y += KINDS[d[0]][4] * dt
		d[1] += d[2] * dt

func draw(on: CanvasItem, scale := 1.0) -> void:
	for d in dots:
		var left: float = 1.0 - d[3] / d[4]
		var c: Color = d[6]
		var r: float = d[5] * scale
		match d[0]:
			"zzz":
				var s := r * (1.0 - left * 0.5)
				var z := PackedVector2Array([d[1] + Vector2(-s, -s) * 0.5, d[1] + Vector2(s, -s) * 0.5, d[1] + Vector2(-s, s) * 0.5, d[1] + Vector2(s, s) * 0.5])
				on.draw_polyline(z, Color(0.1, 0.08, 0.12, minf(1.0, left * 2.0)), 6.0 * scale)
				on.draw_polyline(z, Color(1, 1, 1, minf(1.0, left * 2.0)), 2.6 * scale)
			"steam":
				on.draw_circle(d[1], r * (1.6 - left * 0.8), Color(1, 1, 1, left * 0.4))
			_:
				on.draw_circle(d[1], r + 1.6 * scale, Color(0.1, 0.08, 0.1, minf(1.0, left * 2.0)))
				on.draw_circle(d[1], r, Color(c, minf(1.0, left * 2.0)))
