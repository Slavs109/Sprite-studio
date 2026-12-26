"""Preview pictures, rendered from the exported GLB files (so they show what a game loads)."""
import math, sys
from pathlib import Path
import bpy
from mathutils import Vector
ROOT = Path(__file__).resolve().parents[2]
GLB, OUT = ROOT/"assets/3d/exports-glb", ROOT/"assets/3d/references/previews"
NAMES = ["peasant","villager","smith","knight","mage","archer","king","princess"]
CLIPS = ["Idle","Walk","Run","Jump","Work","Interact","Emote","Sleep"]

def stage(w, h, width_m, center):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.samples = 16; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (.75,.80,.90,1); bg.inputs[1].default_value = .55
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 2.6; sun.data.angle = .25; sun.rotation_euler = (math.radians(48), 0, math.radians(-32))
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = "ORTHO"; cam.data.ortho_scale = width_m
    tilt = math.radians(10)
    cam.location = Vector(center) + Vector((0, -math.cos(tilt), math.sin(tilt)))*20
    cam.rotation_euler = (math.radians(90)-tilt, 0, 0)
    bpy.ops.mesh.primitive_plane_add(size=60); floor = bpy.context.object
    m = bpy.data.materials.new("floor"); m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.20,.22,.28,1)
    floor.data.materials.append(m)

def load(name, loc, turn=0, clip=None, t=0.0):
    before = set(bpy.data.objects); acts = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=str(GLB/f"{name}.glb"))
    new = [o for o in bpy.data.objects if o not in before]
    rig = next(o for o in new if o.type == "ARMATURE")
    for o in new:
        if o.type == "MESH" and o.name.startswith("Icosphere"): o.hide_render = True
    ad = rig.animation_data
    for tr in list(ad.nla_tracks): ad.nla_tracks.remove(tr)
    ad.action = None
    for pb in rig.pose.bones: pb.matrix_basis.identity()
    if clip:
        act = next(a for a in bpy.data.actions if a not in acts and a.name.split(".")[0].startswith(clip))
        ad.action = act
        if act.slots: ad.action_slot = act.slots[0]
    rig.rotation_mode = "XYZ"
    rig.location = loc; rig.rotation_euler.z = math.radians(turn)
    return rig, act if clip else None

def shot(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.scene.render.filepath = str(path); bpy.ops.render.render(write_still=True)

def lineup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    stage(1600, 800, 8.0, (0,0,1.05))
    for i, n in enumerate(NAMES):
        load(n, ((i%4-1.5)*1.9, 0 if i < 4 else 0, 0) if False else ((i%4-1.5)*1.9, 0, 0)) if i < 4 else None
    shot(OUT/"citizens_a.png")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    stage(1600, 800, 8.0, (0,0,1.05))
    for i, n in enumerate(NAMES[4:]): load(n, ((i-1.5)*1.9, 0, 0))
    shot(OUT/"citizens_b.png")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    stage(1600, 500, 8.0, (0,0,1.0))
    for i, a in enumerate((0,45,90,135,180)): load("peasant", ((i-2)*1.55, 0, 0), a)
    shot(OUT/"turnaround.png")

def clips(frames=6):
    from PIL import Image, ImageDraw
    tmp = OUT/"_tmp"; rows = []
    for clip in CLIPS:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        stage(1440, 300, 12.0, (0,0,1.05))
        who = {"Work": "smith"}.get(clip, "peasant")
        n_frames = None
        rigs = []
        for i in range(frames):
            rig, act = load(who, ((i-(frames-1)/2)*1.9, 0, 0), 35, clip)
            start, end = act.frame_range
            f = start + (end-start)*i/frames
            bpy.context.scene.frame_set(int(round(f)))
            bpy.context.view_layer.update()
            # freeze this copy at its own moment
            pose = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
            rigs.append((rig, pose))
        for rig, pose in rigs:
            rig.animation_data.action = None
            for pb in rig.pose.bones: pb.matrix_basis = pose[pb.name]
        shot(tmp/f"{clip}.png")
        im = Image.open(tmp/f"{clip}.png").convert("RGB")
        ImageDraw.Draw(im).text((10,10), clip, fill="white", font_size=30)
        rows.append(im)
    sheet = Image.new("RGB", (1440, 300*len(rows)))
    for i, r in enumerate(rows): sheet.paste(r, (0, i*300))
    sheet.save(OUT/"animations.png")
    for p in tmp.iterdir(): p.unlink()
    tmp.rmdir()

def motion(frames=32):
    """Looping GIF of four citizens, each playing a different clip."""
    from PIL import Image
    tmp = OUT/"_gif"
    bpy.ops.wm.read_factory_settings(use_empty=True)
    stage(720, 300, 7.6, (0,0,1.1)); bpy.context.scene.cycles.samples = 8
    cast = [("peasant","Walk",1), ("smith","Work",1), ("mage","Interact",1), ("princess","Emote",1)]
    rigs = []
    for i, (who, clip, _) in enumerate(cast):
        rig, act = load(who, ((i-1.5)*1.8, 0, 0), 30, clip); rigs.append((rig, act))
    ims = []
    for f in range(frames):
        # each clip loops a whole number of times over the GIF
        for rig, act in rigs:
            start, end = act.frame_range; length = end-start
            loops = max(1, round(frames*2/length))
            pos = (start + (f/frames*loops % 1)*length)
            tr = rig.animation_data.nla_tracks
            if not tr:
                s = tr.new().strips.new("loop", 0, act); rig.animation_data.action = None
                s.use_animated_time = True
                if act.slots: s.action_slot = act.slots[0]
            strip = tr[0].strips[0]; strip.frame_end = frames+1
            strip.strip_time = pos; strip.keyframe_insert("strip_time", frame=f)
    for f in range(frames):
        bpy.context.scene.frame_set(f); shot(tmp/f"{f:02}.png")
        ims.append(Image.open(tmp/f"{f:02}.png").convert("RGB"))
    ims[0].save(OUT/"motion.gif", save_all=True, append_images=ims[1:], duration=83, loop=0)
    for p in tmp.iterdir(): p.unlink()
    tmp.rmdir()

if __name__ == "__main__":
    if "gif" in sys.argv: motion(); sys.exit()
    if "clips" not in sys.argv: lineup()
    if "lineup" not in sys.argv: clips()
