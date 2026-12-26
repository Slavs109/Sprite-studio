extends SceneTree
const Billboard=preload("res://citizen_billboard.gd")
func _initialize():
	call_deferred("verify")
func fail(s:String) -> bool:
	push_error(s)
	return false
func verify_asset(path:String) -> bool:
	var file:=FileAccess.open(path,FileAccess.READ)
	if file==null:
		return fail("Cannot read metadata "+path)
	var metadata:Dictionary=JSON.parse_string(file.get_as_text())
	var node:=Billboard.new()
	root.add_child(node)
	node.auto_advance=false
	if not node.configure(path,float(metadata.pixels_per_world_unit)):
		node.free();return fail("Configure static billboard failed: "+path)
	if node.atlas_groups.size()!=4 or node.atlas_pages.size()!=1 or node.loop:
		node.free();return fail("Wrong static direction/page/hold configuration: "+path)
	var regions:Dictionary={}
	for direction in ["front","right","rear","left"]:
		if not node.play_clip("idle",direction) or node.current_frames.size()!=1:
			node.free();return fail("Missing static direction "+direction+" for "+path)
		var rect:Rect2=node.region_rect
		var pivot:Vector2=node.offset
		var initial_index:int=node.frame_index
		if rect.size!=Vector2(128,128) or node.texture==null:
			node.free();return fail("Bad atlas region: "+path)
		if regions.has(rect):
			node.free();return fail("Directions not separate real cells: "+path)
		regions[rect]=true
		node.advance_animation(10000.)
		if node.frame_index!=initial_index or node.region_rect!=rect or node.offset!=pivot:
			node.free();return fail("Static frame did not hold: "+path)
	if node.play_clip("walk","front"):
		node.free();return fail("Static fallback must not claim a walk animation: "+path)
	if not node.play_clip("idle","front"):
		node.free();return fail("Idle fallback unavailable: "+path)
	print("STATIC_BILLBOARD_RUNTIME_PASS ",path.get_file()," groups=",node.atlas_groups.size()," pages=",node.atlas_pages.size()," pixel_size=",node.pixel_size)
	node.free()
	return true
func verify():
	var args:=OS.get_cmdline_user_args()
	if args.is_empty():
		push_error("Provide real static billboard metadata files")
		quit(1);return
	var completed:=0
	for path in args:
		if not verify_asset(path):
			quit(1);return
		completed+=1
	print("STATIC_CATALOG_RUNTIME_PASS roles=",completed)
	quit(0)
