extends RefCounted
## Dresses the vendored Modular Char (addons/modular_char, MIT) in layers of this library. Its markers go to our sockets, its
## own animations, weapon swings, block and shadow then work on the painted parts. Upstream files stay as they are.
const Library := preload("library.gd")
const SCENE := preload("res://addons/modular_char/scenes/modular_char.tscn")
const UNIT := 44.0 / 236.0      ## its animations are made for a figure about 44 high

static func sprite(kind: String, id: String, socket: Vector2) -> Sprite2D:
	var p := Library.part(kind, id)
	var t := AtlasTexture.new()
	t.atlas = Library.textures[kind]
	t.region = Rect2(p["uv"][0], p["uv"][1], p["box"][2], p["box"][3])
	var s := Sprite2D.new()
	s.texture = t
	s.centered = false
	s.position = Vector2(p["box"][0], p["box"][1]) - socket
	return s

static func at(id: String, bone: String) -> Vector2:
	var a: Array = Library.part("humans", id)["at"][bone]
	return Vector2(a[0], a[1])

## parts: [[id, where its own socket goes, from the pivot], ...] painted in that order
static func body_part(parts: Array) -> ModularCharBodyPart:
	var root := Node2D.new()
	for q in parts:
		var id: String = q[0]
		var s := sprite("humans", id, at(id, Library.part("humans", id)["on"]) - q[1])
		root.add_child(s)
		s.owner = root
	var scene := PackedScene.new()
	scene.pack(root)
	root.free()
	var b := ModularCharBodyPart.new()
	b.scene = scene
	b.scale = Vector2.ONE * UNIT
	return b

static func make(figure: String, tool = "") -> ModularChar:
	Library.open()
	var f: Dictionary = Library.data["humans"]["figures"][figure]
	var s: Dictionary = f["slots"]
	var c: ModularChar = SCENE.instantiate()
	var torso: String = s["torso"]
	var hip := at(torso, "pelvis")
	var rel := func(bone: String) -> Vector2: return at(torso, bone) - hip
	var body := [[torso, Vector2.ZERO]]
	var hand := Vector2.ZERO
	var off := Vector2.ZERO
	for side in ["r", "l"]:
		var arm: String = s["arm_" + side]
		var shoulder: Vector2 = rel.call("upper_arm_" + side)
		var elbow: Vector2 = shoulder + at(arm, "forearm_" + side) - at(arm, "upper_arm_" + side)
		body.append([Library.part("humans", arm)["with"]["fore_" + side], elbow])
		body.append([arm, shoulder])
		var h: Vector2 = shoulder + at(arm, "hand_" + side) - at(arm, "upper_arm_" + side)
		if side == "r":
			hand = h
		else:
			off = h
	c.body_part = body_part(body)
	var face: String = s["face"]
	var head := [[face, Vector2.ZERO]]
	var top := at(face, Library.part("humans", face)["on"])
	for id in ["hairback", "eyes", "beard", "hat"]:
		if s.has(id):
			var on: String = Library.part("humans", s[id])["on"]
			if Library.part("humans", face)["at"].has(on):
				var item := [s[id], at(face, on) - top]
				if id == "hairback":
					head.push_front(item)
				else:
					head.append(item)
	c.head_part = body_part(head)
	for side in [["leg_front_part", "leg_l"], ["leg_back_part", "leg_r"]]:
		if not s.has(side[1]):
			continue            # a long gown
		var leg: String = s[side[1]]
		var x: String = side[1].right(1)
		var parts := [[leg, Vector2.ZERO]]
		if Library.part("humans", leg).has("with"):
			parts.append([Library.part("humans", leg)["with"]["shoe_" + x], at(leg, "foot_" + x) - at(leg, "thigh_" + x)])
		c.set(side[0], body_part(parts))
	if s.has("cape"):
		c.cape_part = body_part([[s["cape"], Vector2.ZERO]])
	if f["offhand"] != null:
		c.shield_part = body_part([[f["offhand"], Vector2.ZERO]])
	var hold = f["tool"] if tool is String and tool == "" else tool
	if hold != null:
		c.weapon = ModularCharWeapon.new()
		c.weapon.scene = body_part([[hold, Vector2.ZERO]]).scene
		c.weapon.animation_type = ModularCharWeapon.AnimationType.BOW if hold == "gear.bow" else ModularCharWeapon.AnimationType.SPEAR if hold in ["gear.pitchfork", "gear.magic_staff", "gear.healer_staff"] else ModularCharWeapon.AnimationType.SWORD
	var put := func(path: String, v: Vector2): c.get_node("Rig/" + path).position = v * UNIT
	put.call("BodyAnchor/HeadMarker", rel.call("neck"))
	put.call("BodyAnchor/WeaponMarker", hand)
	put.call("BodyAnchor/ShieldMarker", off)
	put.call("BodyAnchor/CapeMarker", rel.call(Library.part("humans", s["cape"])["on"] if s.has("cape") else "chest"))
	put.call("LegFrontMarker", rel.call("thigh_l"))
	put.call("LegBackMarker", rel.call("thigh_r"))
	put.call("ShadowMarker", Vector2(0.0, 238.0 - hip.y))
	return c

## Once it is in the tree: its stock animations, and the weapon at the size of the rest.
static func ready(c: ModularChar) -> void:
	ModularCharDefaultAnimations.register_defaults(c)
	if c._weapon_instance != null:
		c._weapon_instance.scale = Vector2.ONE * UNIT
