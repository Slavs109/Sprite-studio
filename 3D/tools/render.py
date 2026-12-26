"""Preview pictures, rendered from the exported GLB files (so they show what a game loads).
    python 3D/tools/render.py lineup|compare|turn|sheet|gif|faces"""
import math, sys
from pathlib import Path
import bpy
from mathutils import Vector
LIB = Path(__file__).resolve().parents[1]
GLB, OUT = LIB/"exports/glb", LIB/"previews"

def stage(w, h, width_m, center, samples=16, floor=True, tilt_deg=8, transparent=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.film_transparent = transparent; sc.render.fps = 30
    sc.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (.88,.82,.80,1); bg.inputs[1].default_value = .50
    for name, energy, angle, rot, color in (("key", 2.4, .5, (48,0,-35), (1,.93,.84)), ("fill", .5, 1.0, (70,0,55), (.78,.85,1)),
                                            ("rim", 1.8, .3, (-50,0,25), (1,.86,.70))):
        sun = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
        sun.data.energy = energy; sun.data.angle = angle; sun.data.color = color
        sun.rotation_euler = tuple(map(math.radians, rot)); sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = "ORTHO"; cam.data.ortho_scale = width_m
    tilt = math.radians(tilt_deg)
    cam.location = Vector(center) + Vector((0, -math.cos(tilt), math.sin(tilt)))*20
    cam.rotation_euler = (math.radians(90)-tilt, 0, 0)
    if floor and not transparent:
        bpy.ops.mesh.primitive_plane_add(size=60); plane = bpy.context.object
        m = bpy.data.materials.new("floor"); m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.055,.04,.035,1)
        m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .9
        plane.data.materials.append(m)
    return cam

def load(path, loc=(0,0,0), turn=0):
    """Imports a GLB. Returns (rig, {clip name: action})."""
    before, acts = set(bpy.data.objects), set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in before]
    rig = next((o for o in new if o.type == "ARMATURE"), None)
    for o in new:
        if o.type == "MESH" and o.name.startswith("Icosphere"): o.hide_render = True
    found = {a.name.split(".")[0]: a for a in bpy.data.actions if a not in acts}
    root = rig or new[0]
    if rig and rig.animation_data:
        for tr in list(rig.animation_data.nla_tracks): rig.animation_data.nla_tracks.remove(tr)
        rig.animation_data.action = None
        for pb in rig.pose.bones: pb.matrix_basis.identity()
    root.rotation_mode = "XYZ"; root.location = loc; root.rotation_euler.z = math.radians(turn)
    return rig, found

def pose(rig, act, frame):
    """Freeze a rig at one frame of an action."""
    ad = rig.animation_data
    ad.action = act; ad.action_slot = act.slots[0]
    bpy.context.scene.frame_set(int(frame)); bpy.context.view_layer.update()
    keep = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
    ad.action = None
    for pb in rig.pose.bones: pb.matrix_basis = keep[pb.name]

def shot(path):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.scene.render.filepath = str(path); bpy.ops.render.render(write_still=True)

BASE = ["base_peasant","base_villager","base_elder","base_knight","base_mage","base_archer","base_king","base_princess"]
def char(n): return GLB/"professions"/f"{n}.glb"

def lineup(out=OUT/"lineup_base.png", names=BASE, w=1900, h=440, turn=14, samples=24):
    stage(w, h, len(names)*1.27, (0,0,1.07), samples)
    for i, n in enumerate(names): load(char(n), ((i-(len(names)-1)/2)*1.25, 0, 0), turn)
    shot(out)

def compare():
    """Atlas front row above the models, same crop widths."""
    from PIL import Image, ImageDraw
    lineup(OUT/"_models.png", w=1936, h=448)
    ref = Image.open(LIB/"references/citizen_atlas.png").convert("RGB").crop((10, 105, 978, 285))
    ref = ref.resize((1936, int(180*2)), Image.LANCZOS)
    got = Image.open(OUT/"_models.png").convert("RGB")
    sheet = Image.new("RGB", (1936, ref.height+got.height+80), (28,20,16))
    d = ImageDraw.Draw(sheet)
    d.text((16, 6), "Reference atlas", fill=(240,220,190), font_size=28); sheet.paste(ref, (0, 40))
    d.text((16, ref.height+46), "Models (rendered from the exported GLB files)", fill=(240,220,190), font_size=28)
    sheet.paste(got, (0, ref.height+80)); sheet.save(OUT/"compare_reference.png"); (OUT/"_models.png").unlink()

def professions():
    from PIL import Image, ImageDraw
    names = [n for n in sorted(p.stem for p in (GLB/"professions").glob("*.glb")) if not n.startswith("base_")]
    rows = []
    for r in range(0, len(names), 7):
        row = names[r:r+7]; row += [None]*(7-len(row))
        stage(1540, 430, 7*1.27, (0,0,1.08), 12)
        for i, n in enumerate(row):
            if n: load(char(n), ((i-3)*1.27, 0, 0), 12)
        shot(OUT/"_row.png")
        im = Image.open(OUT/"_row.png").convert("RGB"); d = ImageDraw.Draw(im)
        for i, n in enumerate(row):
            if n: d.text((i*220+110, 418), n, fill="white", font_size=18, anchor="ms")
        rows.append(im)
    sheet = Image.new("RGB", (1540, 430*len(rows)))
    for i, r in enumerate(rows): sheet.paste(r, (0, i*430))
    sheet.save(OUT/"professions.png"); (OUT/"_row.png").unlink()

def turnaround():
    stage(1600, 520, 8.0, (0,0,.99), 20)
    for i, a in enumerate((0,45,90,135,180,270)): load(char("base_peasant"), ((i-2.5)*1.32, 0, 0), a)
    shot(OUT/"turnaround.png")

def clip_frames(clips, who, n=6, turn=30, out="sheet.png"):
    from PIL import Image, ImageDraw
    rows = []
    for c in clips:
        stage(1320, 280, 8.4, (0,0,.95), 8)
        for i in range(n):
            rig, acts = load(GLB/"animations.glb", (0,0,0), 0) if False else load(char(who.get(c, "base_peasant")), ((i-(n-1)/2)*1.36, 0, 0), turn)
            rig2, lib = load(GLB/"animations.glb", (100,0,0))
            act = lib[c]; a, b = act.frame_range
            pose(rig, act, round(a + (b-a)*i/n))
        shot(OUT/"_row.png")
        im = Image.open(OUT/"_row.png").convert("RGB")
        ImageDraw.Draw(im).text((10,6), c, fill="white", font_size=24)
        rows.append(im)
    sheet = Image.new("RGB", (1320, 280*len(rows)))
    for i, r in enumerate(rows): sheet.paste(r, (0, i*280))
    sheet.save(OUT/out); (OUT/"_row.png").unlink()

if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "compare"
    if what == "gif": what = None
    if what: {"compare": compare, "lineup": lineup, "professions": professions, "turn": turnaround}[what]()

def gif(frames=36):
    """Six citizens at work, one seamless loop each, rendered from the GLB files."""
    from PIL import Image
    cast = [("base_peasant","walk_fwd"),("blacksmith","forge_hammer"),("base_mage","cast_spell_circle"),
            ("bard","play_lute"),("farmer","till_hoe"),("base_princess","wave")]
    stage(960, 280, 8.6, (0,0,1.12), 8)
    _, lib = load(GLB/"animations.glb", (100,0,0))
    rigs = [(load(char(who), ((i-2.5)*1.38, 0, 0), 24)[0], lib[c]) for i, (who, c) in enumerate(cast)]
    ims = []
    for f in range(frames):
        for rig, act in rigs:
            a, b = act.frame_range
            loops = max(1, round(72/(b-a)))
            pose(rig, act, round(a + (f/frames*loops % 1)*(b-a)))
        shot(OUT/"_f.png"); ims.append(Image.open(OUT/"_f.png").convert("RGB"))
    ims[0].save(OUT/"motion.gif", save_all=True, append_images=ims[1:], duration=int(1000*72/30/frames), loop=0)
    (OUT/"_f.png").unlink()

if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "gif":
    gif()
