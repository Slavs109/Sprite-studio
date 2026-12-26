extends SceneTree
const Billboard=preload("res://citizen_billboard.gd")
func _initialize():
	call_deferred("verify")
func fail(s:String):
	push_error(s)
	quit(1)
func verify():
	var args:=OS.get_cmdline_user_args()
	if args.is_empty():
		fail("Provide real static billboard metadata");return
	var file:=FileAccess.open(args[0],FileAccess.READ)
	if file==null:
		fail("Cannot read metadata");return
	var metadata:Dictionary=JSON.parse_string(file.get_as_text())
	var node:=Billboard.new()
	root.add_child(node)
	node.auto_advance=false
	if not node.configure(args[0],float(metadata.pixels_per_world_unit)):
		fail("Configure static billboard failed");return
	if node.atlas_groups.size()!=4 or node.atlas_pages.size()!=1 or node.loop:
		fail("Wrong static direction/page/hold configuration");return
	var regions:Dictionary={}
	for direction in ["front","right","rear","left"]:
		if not node.play_clip("idle",direction) or node.current_frames.size()!=1:
			fail("Missing static direction "+direction);return
		var rect:Rect2=node.region_rect
		var pivot:Vector2=node.offset
		var initial_index:int=node.frame_index
		if rect.size!=Vector2(128,128) or node.texture==null:
			fail("Bad atlas region");return
		if regions.has(rect):
			fail("Directions not separate real cells");return
		regions[rect]=true
		node.advance_animation(10000.)
		if node.frame_index!=initial_index or node.region_rect!=rect or node.offset!=pivot:
			fail("Static frame did not hold");return
	if node.play_clip("walk","front"):
		fail("Static fallback must not claim a walk animation");return
	if not node.play_clip("idle","front"):
		fail("Idle fallback unavailable");return
	print("STATIC_BILLBOARD_RUNTIME_PASS groups=",node.atlas_groups.size()," pages=",node.atlas_pages.size()," pixel_size=",node.pixel_size)
	quit(0)
