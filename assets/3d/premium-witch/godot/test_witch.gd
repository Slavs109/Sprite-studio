extends SceneTree
## Headless regression: import integrity, modular rules, masks, morphs, recolour, every clip on every joint, IK.
var fails := 0
var checks := 0
func ok(c: bool, what: String) -> void:
	checks += 1
	if not c: fails += 1; print("FAIL ", what)
func _initialize() -> void: _run.call_deferred()
func _run() -> void:
	var w := WitchCharacter.new(); w.library = load("res://WitchLibrary.glb"); w.auto_blink = false; root.add_child(w); await process_frame
	var cat := w.catalog
	ok(w.skeleton.get_bone_count() == cat.joints.size(), "joint count %d" % w.skeleton.get_bone_count())
	for j in cat.joints: ok(w.skeleton.find_bone(j) >= 0, "joint " + j)
	for s in cat.slots: for p in cat.slots[s]: ok(w.parts.has(p), "module " + p)
	for p in cat.presets:
		ok(w.apply_preset(p), "preset " + p)
		for part in cat.presets[p]: ok(w.parts[part].visible, p + " shows " + part)
	w.apply_preset("witch")
	ok(not w.parts["Body_Torso"].visible and not w.parts["Legwear_StockingTops"].visible, "masks hide covered geometry")
	ok(w.equip("torso", "") and w.parts["Body_Torso"].visible, "body returns when torso is removed"); w.equip("torso", "Torso_Robe")
	ok(not w.equip("off_hand", "Offhand_Spellbook"), "two-handed staff blocks off hand")
	ok(w.equip("main_hand", "Weapon_HexWand") and w.equip("off_hand", "Offhand_Spellbook"), "wand plus book")
	ok(w.equip("main_hand", "Weapon_Broom") and not w.worn.has("off_hand"), "broom clears off hand")
	ok(not w.equip("head", "") and not w.equip("hair", "Hat_Witch") and not w.equip("nope", "x"), "invalid requests rejected")
	var combos := 0
	for h in cat.slots.hair: for g in cat.slots.headgear: for m in cat.slots.main_hand: for c in ["", "Cape_Nightfall"]: ok(w.equip("hair", h) and w.equip("headgear", g) and w.equip("main_hand", m) and w.equip("cape", c), "combo"); combos += 1
	w.apply_preset("witch")
	for e in cat.expressions: w.set_expression(e); ok(is_equal_approx(w._face.get_blend_shape_value(w._face.find_blend_shape_by_name(e)), 1.0), "expression " + e)
	w.set_expression("")
	w.set_hair_color(Color("c9cbd8")); var found := false
	for i in w.parts["Hair_LongWaves"].mesh.get_surface_count(): found = found or w.parts["Hair_LongWaves"].get_active_material(i).albedo_color.is_equal_approx(Color("c9cbd8"))
	ok(found, "hair recolour")
	var clips := 0
	for src in ["res://WitchLibrary.glb", "res://WitchCitizenAnimations.glb", "res://Witch.glb", "res://Witch_LOD1.glb", "res://Witch_LOD2.glb"]:
		var n: Node = load(src).instantiate(); root.add_child(n)
		var ap: AnimationPlayer = n.find_children("*", "AnimationPlayer", true, false)[0]; var sk: Skeleton3D = n.find_children("*", "Skeleton3D", true, false)[0]
		ok(sk.get_bone_count() == cat.joints.size(), src + " skeleton")
		var want: Dictionary = cat.citizen_clips if "Citizen" in src else cat.clips
		for c in want:
			var nm: String = c if ap.has_animation(c) else c + "-loop"
			ok(ap.has_animation(nm), src + " clip " + c)
			if not ap.has_animation(nm): continue
			var a := ap.get_animation(nm); ok(absf(a.length - want[c].duration) < 0.05, c + " length")
			ok((a.loop_mode == Animation.LOOP_LINEAR) == bool(want[c].loop), c + " loop flag")
			for tr in a.get_track_count(): ok(ap.get_node(ap.root_node).get_node_or_null(NodePath(String(a.track_get_path(tr)).get_slice(":", 0))) != null, "%s track %s" % [nm, a.track_get_path(tr)])
			for f in [0.0, 0.35, 0.7, 1.0]:
				ap.play(nm); ap.seek(a.length * f, true)
				for b in ["pelvis", "head", "hand_l", "hand_r", "foot_l", "foot_r"]:
					var o := sk.get_bone_global_pose(sk.find_bone(b)).origin; ok(o.is_finite() and o.length() < 3.0 and o.y > -0.05, "%s %s %s" % [nm, b, o])
			clips += 1
		n.queue_free()
	for f in DirAccess.get_files_at("res://modules"):
		if f.ends_with(".glb"): var n: Node = load("res://modules/" + f).instantiate(); ok(n.find_children("*", "Skeleton3D", true, false).size() == 1, "module file " + f); n.free()
	var ik := TwoBoneIK.new(); ik.upper_bone = "upper_arm_l"; ik.lower_bone = "forearm_l"; ik.tip_bone = "hand_l"; ik.pole = Vector3(0.4, -0.5, -0.6); var t := Node3D.new(); root.add_child(t); t.position = Vector3(0.22, 0.72, 0.18); ik.target = t; w.player.stop(); w.skeleton.add_child(ik)
	var hit := [9.0]; w.skeleton.skeleton_updated.connect(func(): hit[0] = minf(hit[0], w.skeleton.get_bone_global_pose(w.skeleton.find_bone("hand_l")).origin.distance_to(t.position)))
	for i in 4: await process_frame
	ok(hit[0] < 0.004, "hand IK reaches target (%.4f m)" % hit[0])
	print("combos=%d clip_instances=%d checks=%d failures=%d" % [combos, clips, checks, fails])
	quit(1 if fails else 0)
