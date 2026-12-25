extends Node2D
var figures: Array[Sprite2D] = []
var elapsed := 0.0
func _ready() -> void:
	var paths := ["characters/farmer/farmer.png", "animals/corgi/corgi.png", "animals/cow/cow.png"]
	for i in range(paths.size()):
		var img := Image.load_from_file(ProjectSettings.globalize_path("res://../assets/medieval-paper-craft/" + paths[i]))
		if img == null or img.is_empty():
			push_error("Missing preview asset: " + paths[i])
			continue
		var sprite := Sprite2D.new()
		sprite.texture = ImageTexture.create_from_image(img)
		sprite.position = Vector2(160 + i * 230, 240)
		sprite.scale = Vector2.ONE * 150.0 / maxf(img.get_width(), img.get_height())
		add_child(sprite)
		figures.append(sprite)
func _process(delta: float) -> void:
	elapsed += delta
	for i in range(figures.size()):
		figures[i].position.y = 240.0 + sin(elapsed * 3.0 + i) * 3.0
