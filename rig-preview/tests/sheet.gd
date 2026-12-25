extends SceneTree
## Contact sheets for looking at:  godot --path rig-preview -s tests/sheet.gd -- OUT.png COLUMNS CELL SCALE entry entry ...
## entry: who|clip|time|key=value,...   who: a figure of the pack, or species:breed
const Figure := preload("res://addons/sprite_rigs/figure.gd")
class Page extends Node2D:
	var list := []
	var cols := 6
	var cell := 260
	var k := 1.0
	func _draw() -> void:
		for i in list.size():
			var o := Vector2((i % cols) * cell, (i / cols) * cell)
			draw_rect(Rect2(o, Vector2(cell - 1, cell - 1)), Color("7fa98c"))
			draw_line(o + Vector2(0, cell - 24), o + Vector2(cell - 1, cell - 24), Color("5f8a6c"), 2)
			draw_string(ThemeDB.fallback_font, o + Vector2(4, 12), list[i][1], HORIZONTAL_ALIGNMENT_LEFT, -1, 11)
		for i in list.size():
			var f: RefCounted = list[i][0]
			var o := Vector2((i % cols) * cell + cell * 0.45, (i / cols) * cell + cell - 24)
			f.draw(get_canvas_item(), f.transform(o, k * list[i][2] / f.size if f.kind == "animals" else k * list[i][2]))
		RenderingServer.canvas_item_add_set_transform(get_canvas_item(), Transform2D.IDENTITY)

static func make(entry: String) -> Array:
	var a := entry.split("|")
	var o := {}
	if a.size() > 3:
		for kv in a[3].split(",", false):
			o[kv.get_slice("=", 0)] = kv.get_slice("=", 1)
	var f := Figure.new()
	if a[0].contains(":"):
		var v := {"breed": a[0].get_slice(":", 1)}
		for x in ["coat", "marking", "sex", "age"]:
			if o.has(x): v[x] = o[x]
		if o.has("gear"): v["gear"] = Array(o["gear"].split("+"))
		f.dress_animal(a[0].get_slice(":", 0), v)
	else:
		var wear := {}
		for x in o:
			if x in ["hat", "beard", "torso", "arms", "legs", "boots", "belt", "armour", "cape", "scarf", "back", "pouch", "pauldron", "apron", "offhand", "mantle", "hairback"]:
				wear[x] = null if o[x] == "none" else o[x]
		var paint := {}
		for x in ["skin", "hair", "cloth", "pants"]:
			if o.has(x): paint[x] = Color(o[x])
		f.dress_human(a[0], wear, o.get("age", "adult"), paint, null if o.get("tool", "") == "none" else o.get("tool", ""))
	if a.size() > 1 and a[1] != "":
		f.pose_at(a[1], float(a[2]) if a.size() > 2 else 0.0)
	return [f, entry, float(o.get("k", "1"))]

func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	var p := Page.new()
	p.cols = int(a[1]); p.cell = int(a[2]); p.k = float(a[3])
	for e in a.slice(4): p.list.append(make(e))
	var v := SubViewport.new()
	v.size = Vector2i(p.cols * p.cell, ceili(float(p.list.size()) / p.cols) * p.cell)
	v.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(v)
	v.add_child(p)
	p.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	for i in 3: await process_frame
	v.get_texture().get_image().save_png(a[0])
	quit()
