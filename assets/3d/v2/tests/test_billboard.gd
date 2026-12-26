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
		fail("Billboard metadata absolute path required");return
	var billboard=Billboard.new()
	root.add_child(billboard)
	billboard.auto_advance=false
	if not billboard.configure(args[0],96.0):
		fail("Billboard configuration error");return
	if not billboard.configured or billboard.texture==null or billboard.current_frames.size()<2:
		fail("No billboard frame sequence");return
	var original:Rect2=billboard.region_rect
	var f: Dictionary=billboard.current_frames[0]
	billboard.advance_animation(float(f.duration_s)*1.1)
	if billboard.frame_index==0 or billboard.region_rect==original:
		fail("Billboard animation not advancing");return
	var current:int=billboard.frame_index
	billboard.advance_animation(100.0)
	if billboard.frame_index<0 or billboard.frame_index>=billboard.current_frames.size():
		fail("Invalid frame index after large delta");return
	for group in billboard.atlas_groups:
		var parts:=String(group).split("|")
		if not billboard.play_clip(parts[0],parts[1]):
			fail("Cannot pick directional group");return
		if billboard.texture==null or billboard.region_rect.size.x<=0:
			fail("Invalid direction texture/region");return
	print("BILLBOARD_PASS groups=",billboard.atlas_groups.size()," pages=",billboard.atlas_pages.size()," previous=",current)
	quit(0)
