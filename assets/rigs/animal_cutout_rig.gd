extends Node2D
## Reusable Godot 4 procedural cutout rig. Assign transparent textures by bone name.
@export var parts: Dictionary = {}
@export var species: String = "bird"
@export var flying: bool = true
var joints: Dictionary = {}
var rest: Dictionary = {}
var elapsed := 0.0
func joint(id: String, parent: Node2D, offset: Vector2) -> Node2D:
	var n := Node2D.new()
	n.name = id
	parent.add_child(n)
	n.position = offset
	joints[id] = n
	rest[id] = offset
	var texture = parts.get(id)
	if texture is Texture2D:
		var sprite := Sprite2D.new()
		sprite.texture = texture
		n.add_child(sprite)
	return n
func _ready() -> void:
	var root := joint("root", self, Vector2.ZERO)
	var body := joint("body", root, Vector2.ZERO)
	match species:
		"bird", "bat":
			joint("head", body, Vector2(18,-15))
			joint("tail", body, Vector2(-24,5))
			for side in [-1,1]:
				var suffix := "l" if side == -1 else "r"
				var wing := joint("wing_"+suffix, body, Vector2(0,side*8))
				joint("wing_tip_"+suffix, wing, Vector2(-20,side*12))
				joint("leg_"+suffix, body, Vector2(side*7,15))
		"fish", "serpent":
			var parent := body
			for i in range(5):
				parent = joint("segment_"+str(i), parent, Vector2(-12,0))
		"insect":
			joint("head", body, Vector2(15,0))
			for side in [-1,1]:
				var suffix := "l" if side == -1 else "r"
				joint("wing_"+suffix, body, Vector2(0,side*6))
				for i in range(3):
					joint("leg_"+suffix+str(i),body,Vector2(i*9-9,side*9))
		_:
			joint("head",body,Vector2(20,-12))
			joint("tail",body,Vector2(-24,0))
			for i in range(4):
				var upper := joint("leg_"+str(i),body,Vector2(-16 if i<2 else 16,10))
				joint("foot_"+str(i),upper,Vector2(0,15))
func _process(delta: float) -> void:
	elapsed += delta
	var phase := elapsed * 9.0
	for id in joints:
		var n: Node2D = joints[id]
		if id.begins_with("wing"):
			n.rotation = sin(phase + (0.4 if "tip" in id else 0.0)) * (0.65 if flying else 0.0) * (-1.0 if id.ends_with("l") else 1.0)
		elif id.begins_with("segment"):
			n.rotation = sin(phase - float(id.get_slice("_",1).to_int())*0.7)*0.18
		elif id.begins_with("leg"):
			n.rotation = sin(phase + float(id.hash()%2)*PI)*0.3 if not flying else 0.0
		elif id == "tail":
			n.rotation = sin(phase*0.5)*0.15
	if joints.has("body"):
		joints["body"].position = rest["body"] + Vector2(0,sin(phase)*2.0)
