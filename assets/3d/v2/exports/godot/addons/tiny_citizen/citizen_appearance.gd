class_name TinyCitizenAppearance
extends Resource
## Saveable resource-based citizen appearance. Module donors must share the same bind rig.
@export var profession: StringName = &"peasant"
@export var occupation_clip: StringName
@export var module_scenes: Dictionary = {}
@export var module_visibility: Dictionary = {}
@export var tints: Dictionary = {}
@export var morphs: Dictionary = {}
@export var equipment: Dictionary = {}
