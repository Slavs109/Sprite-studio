extends SceneTree
func _initialize() -> void:
	var packed: PackedScene = load("res://advanced_rig_fixture.glb")
	if packed == null:
		printerr("GLB import failed"); quit(1); return
	var scene = packed.instantiate()
	root.add_child(scene)
	var skels = scene.find_children("*", "Skeleton3D", true, false)
	var players = scene.find_children("*", "AnimationPlayer", true, false)
	if skels.size()!=1 or players.size()!=1:
		printerr("Unexpected skeleton/animation player");quit(2);return
	var skel: Skeleton3D = skels[0]
	var player: AnimationPlayer = players[0]
	if skel.get_bone_count()!=95 or player.get_animation_list().size()<1:
		printerr("Missing imported joints or clips");quit(3);return
	for name in ["socket_hand_l","socket_head","socket_back","socket_shoulder_r","tool","jaw","eyelid_upper_l","index_tip_r"]:
		if skel.find_bone(name)<0:
			printerr("Missing ",name);quit(4);return
	var target=skel.find_bone("forearm_l")
	var clip=player.get_animation_list()[0]
	player.play(clip);player.seek(0.0,true)
	var a=skel.get_bone_pose_rotation(target)
	player.seek(player.get_animation(clip).length*0.8,true)
	var b=skel.get_bone_pose_rotation(target)
	# Ensure actual imported playback modifies canonical pose, not just clip names.
	if a.angle_to(b)<0.0005:
		printerr("Expected animation not played");quit(5);return
	print("GODOT IMPORT VERIFIED: ",skel.get_bone_count()," joints, animation ",clip,", motion radians ",a.angle_to(b))
	quit(0)
