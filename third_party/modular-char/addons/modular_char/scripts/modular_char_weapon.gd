extends Resource
class_name ModularCharWeapon

enum AnimationType { SWORD, SPEAR, THROW, CROSSBOW, GUN, BOW }

@export var scene: PackedScene
@export var offset: Vector2 = Vector2.ZERO
@export var animation_type: AnimationType = AnimationType.SWORD
