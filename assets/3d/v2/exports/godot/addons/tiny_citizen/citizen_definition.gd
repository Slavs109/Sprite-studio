class_name TinyCitizenDefinition
extends Resource
## A shared authored definition. Individual NPC appearance/state lives on the runtime instance.
@export var character_scene: PackedScene
## Optional compatible base character containing the complete reusable clip library.
@export var animation_source_scene: PackedScene
@export_file("*.glb") var animation_source_glb: String = ""
@export var animation_source_scenes: Array[PackedScene] = []
@export var animation_source_glbs: PackedStringArray = PackedStringArray()
@export var lod1_scene: PackedScene
@export var lod2_scene: PackedScene
@export var billboard_texture: Texture2D
@export_file("*.json") var billboard_metadata_path: String = ""
@export var billboard_pixels_per_world_unit: float = 96.0
@export var profession: StringName = &"peasant"
@export var occupation_clip: StringName = &"work"
@export_file("*.json") var motion_manifest_path: String = ""
@export var walk_speed: float = 1.25
@export var run_speed: float = 2.8
@export var acceleration: float = 7.0
@export var deceleration: float = 9.0
@export var turn_speed: float = 9.0
@export var gravity: float = 9.8
@export var model_forward_positive_z: bool = true
@export var height: float = 1.7
@export var radius: float = 0.35
@export var lod_distances: Vector3 = Vector3(12, 28, 54)
@export var foot_sole_offset: float = 0.035
@export var socket_offsets: Dictionary = {}
@export var profession_clips: Dictionary = {}
@export var equipment_library: Dictionary = {}
@export var mask_upper: PackedStringArray = PackedStringArray(["spine_upper", "chest", "neck", "head", "clavicle", "upper_arm", "forearm", "hand", "thumb", "finger", "wrist", "arm_twist", "tool", "offhand", "nock"])
@export var mask_face: PackedStringArray = PackedStringArray(["eye", "brow", "jaw", "lid", "lip", "mouth", "cheek", "nose", "tongue"])
