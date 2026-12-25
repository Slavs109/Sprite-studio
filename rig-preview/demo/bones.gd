extends Node2D
## The skeleton over the figure.
var stage: Control

func _process(_dt: float) -> void:
	visible = stage.bones and stage.rig.visible
	if visible:
		position = stage.rig.position
		queue_redraw()

func _draw() -> void:
	var f: RefCounted = stage.rig.figure
	var xf: Transform2D = stage.rig._xf()
	for i in f.bones.size():
		var p: Vector2 = xf * f.P[i]
		if f.par[i] > 0:
			draw_line(xf * f.P[f.par[i]], p, Color("17131a"), 5.0)
			draw_line(xf * f.P[f.par[i]], p, Color("ffe066"), 2.5)
	for i in range(1, f.bones.size()):
		draw_circle(xf * f.P[i], 4.0, Color("17131a"))
		draw_circle(xf * f.P[i], 2.6, Color("4ad0ff"))
