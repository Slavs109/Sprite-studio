"""Render helpers (Cycles CPU)."""
import bpy, math, numpy as np
RIGFOLLOW = 1.0
from mathutils import Vector
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def mesh(name, V, F, uv=None, smooth=True, col=None):
    m = bpy.data.meshes.new(name); m.from_pydata([tuple(map(float, v)) for v in V], [], [list(map(int, f)) for f in F]); 
    if uv is not None:
        l = m.uv_layers.new(name='UVMap'); l.data.foreach_set('uv', np.asarray(uv, 'f').ravel())
    if smooth: m.polygons.foreach_set('use_smooth', [True] * len(m.polygons))
    if col is not None:
        a = m.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.asarray(col, 'f').ravel())
    m.update(); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); return o
def mat(name, c, rough=.5, metal=0, sss=0, **k):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (.02, .008, .004); b.inputs['Subsurface Scale'].default_value = 1
    return m
def studio(res=(700, 900), samples=48, bg=(.105, .10, .13)):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = samples; s.cycles.use_denoising = True; s.cycles.max_bounces = 5
    s.render.resolution_x, s.render.resolution_y = res; s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'
    s.render.use_persistent_data = True; s.render.threads_mode = 'AUTO'
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.50, .52, .62, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .38
    def area(loc, tgt, e, size, c):
        l = bpy.data.lights.new('a', 'AREA'); l.energy = e; l.size = size; l.color = c; o = bpy.data.objects.new('a', l); o.location = loc
        o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); s.collection.objects.link(o); return o
    area((-1.7, -3.0, 1.75), (0, 0, .85), 98, 1.3, (1, .93, .84)); area((2.4, -1.9, 1.5), (0, 0, .9), 32, 2., (.78, .84, 1))
    area((1.6, 2.2, 2.6), (0, 0, 1.1), 110, 1., (.80, .74, 1)); area((-2., 1.9, 1.9), (0, 0, 1.), 60, .9, (1, .80, .6))
    # backdrop
    n = 24; V = []; F = []
    for i in range(n + 1):
        t = i / n; y, z = (-3 + 6 * t * 1.3, 0) if t < .6 else (0, 0)
        if t >= .6: a = (t - .6) / .4 * math.pi / 2; y, z = 1.68 + 1.5 * math.sin(a), 1.5 - 1.5 * math.cos(a)
        V += [(-9, y, z), (9, y, z)]
    V += [(-9, 3.18, 7), (9, 3.18, 7)]
    F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n + 1)]
    o = mesh('Backdrop', V, F); o.data.materials.append(mat('bg', bg, .85)); return o
def cam(yaw, target=(0, 0, .8), dist=5.2, lens=70, pitch=4):
    s = bpy.context.scene; c = bpy.data.objects.get('cam'); rig = bpy.data.objects.get('StudioRig')
    if not rig:
        rig = bpy.data.objects.new('StudioRig', None); s.collection.objects.link(rig)
        for o in s.objects:
            if o.type == 'LIGHT' or o.name == 'Backdrop': o.parent = rig
    rig.rotation_euler = (0, 0, math.radians(yaw * RIGFOLLOW))
    if not c: c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(c); s.camera = c
    c.data.lens = lens; y = math.radians(yaw); p = math.radians(pitch); t = Vector(target)
    c.location = t + dist * Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p))); c.rotation_euler = (t - c.location).to_track_quat('-Z', 'Y').to_euler()
def shot(path):
    bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)
def sheet(files, out, cols, w=None):
    from PIL import Image
    im = [Image.open(f).convert('RGB') for f in files]
    if w: im = [i.resize((w, int(i.height * w / i.width)), Image.LANCZOS) for i in im]
    W, H = im[0].size; r = -(-len(im) // cols); S = Image.new('RGB', (W * cols, H * r))
    for k, i in enumerate(im): S.paste(i, (k % cols * W, k // cols * H))
    S.save(out)
