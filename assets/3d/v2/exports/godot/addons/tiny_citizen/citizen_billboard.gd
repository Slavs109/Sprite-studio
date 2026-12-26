extends Sprite3D
## LOD3 billboard fallback for actual rendered Sprite Studio 2D atlas pages.
## Keep this node under the citizen transform and turn off the skinned model for
## distant NPCs. Pixel size determines world scale; pivot follows authored feet.
## Use configure(path, pixels_per_world_unit), play_clip(name, direction), and
## advance_animation(delta) for deterministic staggered updates.
var atlas_pages: Array[Texture2D] = []
var atlas_groups: Dictionary = {}
var current_frames: Array = []
var clip_id := ""
var direction_id := ""
var frame_index := 0
var elapsed := 0.0
var loop := true
var auto_advance := true
var configured := false
var current_page := -1

func configure(metadata_path: String, pixels_per_world_unit: float = 96.0) -> bool:
	configured = false
	atlas_pages.clear()
	atlas_groups.clear()
	current_frames.clear()
	var file := FileAccess.open(metadata_path, FileAccess.READ)
	if file == null or pixels_per_world_unit <= 0.0:
		push_error("Cannot read citizen billboard metadata")
		return false
	var value = JSON.parse_string(file.get_as_text())
	if not value is Dictionary or not value.has("pages") or not value.has("frames"):
		push_error("Invalid citizen billboard metadata")
		return false
	var basedir := metadata_path.get_base_dir()
	for page in value.pages:
		var pth: String = basedir.path_join(String(page.file))
		var texture_: Texture2D = null
		if ResourceLoader.exists(pth):
			texture_ = load(pth)
		else:
			var img := Image.new()
			if img.load(pth) == OK:
				texture_ = ImageTexture.create_from_image(img)
		if texture_ == null:
			push_error("Cannot load citizen billboard texture "+pth)
			return false
		if texture_.get_width() != int(page.size[0]) or texture_.get_height() != int(page.size[1]):
			push_error("Billboard dimensions disagree with metadata")
			return false
		atlas_pages.append(texture_)
	for fr in value.frames:
		var page := int(fr.page)
		if page < 0 or page >= atlas_pages.size() or fr.rect.size() != 4 or fr.pivot.size() != 2:
			push_error("Invalid citizen billboard frame")
			return false
		var group := String(fr.clip)+"|"+String(fr.direction)
		if not atlas_groups.has(group):
			atlas_groups[group] = []
		atlas_groups[group].append(fr)
	for group in atlas_groups:
		atlas_groups[group].sort_custom(func(a,b): return int(a.index)<int(b.index))
	if atlas_groups.is_empty():
		return false
	loop=bool(value.get("loop",true))
	billboard=BaseMaterial3D.BILLBOARD_ENABLED
	region_enabled=true
	centered=true
	pixel_size=1.0/pixels_per_world_unit
	shaded=false
	double_sided=true
	configured=true
	var first: String=atlas_groups.keys()[0]
	var parts:=first.split("|")
	return play_clip(parts[0],parts[1])

func play_clip(clip: String, direction: String = "front") -> bool:
	if not configured:
		return false
	var group:=clip+"|"+direction
	if not atlas_groups.has(group):
		return false
	current_frames=atlas_groups[group]
	clip_id=clip
	direction_id=direction
	frame_index=0
	elapsed=0.
	_apply_frame()
	return true

func _apply_frame():
	if current_frames.is_empty():
		return
	var f: Dictionary=current_frames[frame_index]
	var page:=int(f.page)
	if current_page!=page or texture==null:
		texture=atlas_pages[page]
		current_page=page
	var r: Array=f.rect
	region_rect=Rect2(float(r[0]),float(r[1]),float(r[2]),float(r[3]))
	var pivot: Array=f.pivot
	offset=Vector2(float(r[2])*.5-float(pivot[0]),float(r[3])*.5-float(pivot[1]))

func _process(delta: float):
	if auto_advance:
		advance_animation(delta)

func advance_animation(delta: float):
	if not configured or current_frames.is_empty() or delta <= 0:
		return
	elapsed+=delta
	if loop:
		var duration:=0.
		for f in current_frames:duration+=maxf(0.,float(f.duration_s))
		if duration>0.:
			elapsed=fmod(elapsed,duration)
		else:
			return
	# At most one cycle, including one-shot endpoint frames with zero duration.
	for _step in range(current_frames.size()+1):
		var dur:=float(current_frames[frame_index].duration_s)
		if not loop and frame_index==current_frames.size()-1:
			elapsed=0.
			break
		if dur>0. and elapsed<dur:
			break
		elapsed=maxf(0.,elapsed-dur)
		frame_index=(frame_index+1)%current_frames.size()
		_apply_frame()
