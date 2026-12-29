"""Load an exported GLB back into Blender, dress it, pose it, render it. Everything shown is the shipped asset."""
import bpy, json, math, os, numpy as np, rk, mats
from mathutils import Quaternion, Vector
FLEX = {'thumb': (0, 0), 'index': 0, 'fingers': 0}
class Show:
    def __init__(s, out, glb='WitchLibrary.glb', res=(700, 950), samples=48, bg=(.105, .10, .13)):
        rk.reset(); s.man = json.load(open(out + '/witch.json')); bpy.ops.import_scene.gltf(filepath=out + '/' + glb); s.arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); s.mesh = {}
        for o in [o for o in bpy.data.objects if o.type == 'EMPTY']: bpy.data.objects.remove(o)
        for o in bpy.data.objects:
            n = o.name.split('.')[0]
            if o.type == 'MESH' and n in s.man['triangles']: o.name = n; s.mesh[n] = o
        for o in list(bpy.data.objects):
            if o.type == 'MESH' and o not in s.mesh.values(): bpy.data.objects.remove(o)
        
        layer = next(iter(s.mesh.values())).data.color_attributes[0].name; MT = s.MT = mats.build(out + '/textures', layer)
        for o in s.mesh.values():
            for i, m in enumerate(o.data.materials): o.data.materials[i] = MT[m.name.split('.')[0][6:]]
        if s.arm.animation_data:
            for t in list(s.arm.animation_data.nla_tracks): s.arm.animation_data.nla_tracks.remove(t)
        s.key = s.mesh['Head_Witch'].data.shape_keys
        if s.key.animation_data: s.key.animation_data_clear()
        s.act = {a.name.split('.')[0].replace('-loop', '').replace('_Armature', ''): a for a in bpy.data.actions if len(a.name) and 'weights' not in a.name}; rk.studio(res, samples, bg); s.preset('witch')
        for m in bpy.data.objects:
            if m.type == 'MESH' and m.name in ('Icosphere',): bpy.data.objects.remove(m)
    def preset(s, n): s.wear(s.man['presets'][n])
    def wear(s, names):
        names = [n for n in names if not any(c in names for c in s.man['covered_by'].get(n, []))]
        for n, o in s.mesh.items(): o.hide_render = o.hide_viewport = n not in names
        s.now = names
    def pose(s, clip=None, t=0., grip=None, exp=None, look=(0, 0)):
        a = s.arm; a.animation_data_create()
        for b in a.pose.bones: b.matrix_basis.identity(); b.rotation_mode = 'QUATERNION'
        if clip:
            ac = s.act[clip]; a.animation_data.action = ac
            if hasattr(ac, 'slots') and len(ac.slots): a.animation_data.action_slot = next((q for q in ac.slots if q.target_id_type == 'OBJECT'), ac.slots[0])
            f = ac.frame_range[0] + t * (ac.frame_range[1] - ac.frame_range[0]); bpy.context.scene.frame_set(int(f), subframe=f % 1)
        else: a.animation_data.action = None; bpy.context.scene.frame_set(0)
        if grip is None: grip = {'r': any(x.startswith('Weapon') for x in s.now), 'l': any(x.startswith('Shield') for x in s.now)}
        M = {b.name: b.matrix.copy() for b in a.pose.bones}
        for d in 'lr':
            k = float(grip.get(d, 0)); s.curl(d, k)
        for kb in s.key.key_blocks[1:]: kb.value = (exp or {}).get(kb.name, 0)
        bpy.context.view_layer.update()
    def curl(s, d, k):
        from fingers import CURL
        for n, (ax, deg) in CURL[d].items():
            b = s.arm.pose.bones[n]; R = s.arm.data.bones[n].matrix_local.to_3x3(); q = Quaternion(R.inverted() @ Vector(ax), math.radians(deg * k)); b.rotation_quaternion = q
