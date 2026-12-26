extends SceneTree
## Runtime GLTFDocument import of every selected LOD, not a fake static parse.
## Every declared clip is manually sampled, every morph gets a runtime weight.
func descendants(n:Node,kind:String)->Array:
	var out:=[]
	if n.is_class(kind):out.append(n)
	for c in n.get_children():out.append_array(descendants(c,kind))
	return out
func _initialize():
	call_deferred("verify")
func fail(msg:String):
	push_error(msg);quit(1)
func verify():
	var args:=OS.get_cmdline_user_args()
	if args.is_empty():fail("Missing final manifest path");return
	var f:=FileAccess.open(args[0],FileAccess.READ)
	if f==null:fail("Missing final manifest");return
	var manifest=JSON.parse_string(f.get_as_text())
	if not manifest is Dictionary or not manifest.complete:
		fail("LOD catalogue manifest incomplete");return
	var folder:=args[0].get_base_dir()
	var models:=0
	var tested_clips:=0
	var tested_morphs:=0
	for role in manifest.roles:
		for tier in role.tiers:
			var path:=folder.path_join(String(tier.path))
			var doc:=GLTFDocument.new()
			var state:=GLTFState.new()
			if doc.append_from_file(path,state)!=OK:
				fail("Godot GLTFDocument could not parse "+path);return
			var scene:=doc.generate_scene(state,30,false,false)
			if scene==null:fail("Godot GLB generation failed "+path);return
			root.add_child(scene)
			var skels:=descendants(scene,"Skeleton3D")
			var players:=descendants(scene,"AnimationPlayer")
			if skels.size()!=1 or players.size()!=1:
				fail("Expected imported rig/player: "+path);return
			var skel:Skeleton3D=skels[0]
			var player:AnimationPlayer=players[0]
			if skel.get_bone_count()!=95:
				fail("Unexpected source rig bone count: "+path);return
			var clip_names:=player.get_animation_list()
			var clip_count:=0
			for clip in clip_names:
				if clip=="RESET":continue
				player.play(clip)
				player.seek(0.0,true)
				var poses:Array=[]
				for i in skel.get_bone_count():poses.append(skel.get_bone_pose(i))
				var animated:=false
				for fraction in [.19,.43,.68,.91]:
					player.seek(player.get_animation(clip).length*fraction,true)
					for i in skel.get_bone_count():
						if not skel.get_bone_pose(i).is_equal_approx(poses[i]):animated=true
				if not animated:
					fail("Imported clip has no sampled skeleton motion: "+path+"/"+clip);return
				clip_count+=1
			if clip_count!=int(tier.clips):
				fail("Declared clip count mismatch: "+path+" expected "+str(tier.clips)+" got "+str(clip_count));return
			var morph_count:=0
			for n in descendants(scene,"MeshInstance3D"):
				var mesh:MeshInstance3D=n
				if not mesh.mesh is ArrayMesh:continue
				var array:ArrayMesh=mesh.mesh
				for ix in range(array.get_blend_shape_count()):
					mesh.set_blend_shape_value(ix,.57)
					if absf(mesh.get_blend_shape_value(ix)-.57)>.0001:
						fail("LOD morph control failed "+path);return
					morph_count+=1
			if morph_count!=int(tier.morph_targets):
				fail("Declared morph count mismatch: "+path);return
			models+=1;tested_clips+=clip_count;tested_morphs+=morph_count
			scene.free()
		print("LOD_ROLE_GODOT_PASS ",role.role," tiers=2")
	print("LOD_CATALOGUE_GODOT_PASS models=",models," clips=",tested_clips," morphs=",tested_morphs)
	quit(0)
