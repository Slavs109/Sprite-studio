extends SceneTree
func _initialize():
	call_deferred("run")
func run():
	var root = Node3D.new()
	root.set_script(load("res://ModularEquipment.gd"))
	var model = load("res://ModularKnightV2.glb").instantiate()
	root.add_child(model)
	get_root().add_child(root)
	await process_frame
	assert(root.equipped.size() == 10)
	assert(root.parts.size() == 131)
	var player = model.find_child("AnimationPlayer",true,false)
	assert(player != null)
	var names = player.get_animation_list()
	print("ANIMATIONS: ", names.size(), " ", names)
	var visible_count := 0
	for preset in root.catalog.presets:
		assert(root.set_preset(preset),preset)
		visible_count = 0
		for part in root.parts:
			if root.parts[part].visible:
				visible_count += 1
		assert(visible_count == root.catalog.presets[preset].size(),preset)
		print("PRESET PASS ",preset," visible=",visible_count)
	assert(root.set_preset("dusk_knight"))
	assert(root.equip("main_hand","Dusk_2H_Sword"))
	assert(not root.equipped.has("off_hand"))
	assert(not root.equip("off_hand","Round_Shield"))
	assert(root.equip("main_hand","1H_Axe"))
	assert(root.equip("off_hand","Round_Shield"))
	assert(not root.equip("helmet","1H_Axe"))
	assert(not root.equip("face",""))
	assert(root.equip("helmet","Mage_Hat"))
	assert(root.equipped.face == "Cropped_Head")
	assert(not root.equip("face","Dusk_Head"))
	assert(root.set_preset("nightveil"))
	assert(root.equip("helmet","Sunwarden_Helm"))
	assert(root.equipped.face == "Cropped_Head")
	assert(root.equip("face","Nightveil_Hooded_Head"))
	assert(not root.equipped.has("helmet"))
	assert(root.set_preset("sunwarden"))
	assert(root.equip("main_hand","Graveguard_Greatblade"))
	assert(not root.equipped.has("off_hand"))
	assert(not root.equip("off_hand","Sunwarden_Tower_Shield"))
	assert(root.set_preset("frostweaver"))
	assert(root.equipped.main_hand == "Frostweaver_Crystal_Staff")
	assert(root.set_preset("emberbinder"))
	assert(root.equipped.off_hand == "Emberbinder_Grimoire")
	assert(names.size() == 76)
	for animation in names:
		assert(player.has_animation(animation), animation)
		player.play(animation)
		player.advance(0.1)
	print("PASS: ",root.parts.size()," modular parts; 14 presets; helmet/hood and slot validation, two-handed rules and all 76 animation clips.")
	quit()
