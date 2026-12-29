"""Material table shared by the Blender source and the GLB writer."""
import bpy, os
# name: (texture set, linear-looking sRGB tint, roughness scale, metallic scale, options)
T = {
 'skin': ('skin', 'ffffff', 1, 0, {'sss': .10}), 'eye': ('iris_green', 'ffffff', .07, 0, {'orm': 0}), 'lash': (None, '1b1114', .55, 0, {}), 'brow': ('hair', '9c4218', 1.2, 0, {}), 'teeth': (None, 'f3ece2', .25, 0, {}), 'tongue': (None, 'b5525a', .45, 0, {}),
 'hair': ('hair', 'd9662a', 1, 0, {}), 'robe': ('cloth', '2c2833', 1, 0, {'n': 1.}), 'accent': ('cloth', '6a34a6', .92, 0, {}), 'accent2': ('cloth', '4a2478', .92, 0, {}), 'trim': ('trim', 'ffffff', 1, 1, {}), 'trim2': ('trim_dark', 'ffffff', 1, 1, {}),
 'leather': ('leather', '6b4028', 1, 0, {}), 'leather2': ('leather', '4a2a1c', 1, 0, {}), 'bootleather': ('leather', '3a2b30', .85, 0, {}), 'sole': ('leather', '2a1c18', 1.1, 0, {}), 'glove': ('leather', '3b2a4a', .9, 0, {}), 'cord': (None, 'c9a25a', .7, 0, {}), 'cork': ('wood', 'b08a5c', 1.1, 0, {}),
 'gold': ('metal', 'e6b04a', .85, 1, {}), 'steel': ('metal', 'aab0bd', .95, 1, {}), 'iron': ('metal', '4b4a52', 1.45, .9, {}), 'stocking': ('stocking', 'ffffff', 1, 0, {}), 'wood': ('wood', '7a4e30', 1, 0, {}), 'wood2': ('wood', '4d3030', 1, 0, {}), 'straw': ('hair', 'c9974a', 1.7, 0, {}),
 'crystal': (None, 'a45cff', .08, 0, {'emit': ('8a3cff', 1.0)}), 'glass': (None, 'dfeaf2', .04, 0, {'alpha': .24}), 'potion_a': (None, '9a3dff', .15, 0, {'emit': ('7a1cff', .35)}), 'potion_b': (None, '47d67a', .15, 0, {'emit': ('1fb052', .25)}), 'potion_c': (None, 'ff7a3c', .15, 0, {'emit': ('ff4a10', .3)}), 'brew': (None, '7ce04a', .12, 0, {'emit': ('48c018', .5)}), 'page': ('page', 'ffffff', 1, 0, {}), 'paper': ('wood', 'e6d6b0', 1.2, 0, {}), 'cover': ('leather', '4b2470', .85, 0, {})}
def lin(h): c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]; return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]
def build(texdir, layer='Col'):
    out = {}
    for n, (tx, tint, rs, ms, o) in T.items():
        m = bpy.data.materials.new('Witch_' + n); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']; c = (*lin(tint), 1)
        def img(k, cs):
            p = f'{texdir}/{tx}_{k}.png' if tx else ''
            if not os.path.exists(p): return None
            t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p, check_existing=True); t.image.colorspace_settings.name = cs; return t
        def mul(a, bb): x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; (L.new(a, x.inputs[6])); (L.new(bb, x.inputs[7]) if hasattr(bb, 'links') else setattr(x.inputs[7], 'default_value', bb)); return x.outputs[2]
        v = N.new('ShaderNodeVertexColor'); v.layer_name = layer; s = mul(v.outputs[0], c); a = img('albedo', 'sRGB')
        if a: s = mul(a.outputs[0], s)
        L.new(s, b.inputs['Base Color']); r = img('orm', 'Non-Color')
        if r:
            sp = N.new('ShaderNodeSeparateColor'); L.new(r.outputs[0], sp.inputs[0])
            for ch, inp, k in ((1, 'Roughness', rs), (2, 'Metallic', ms)): q = N.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; q.inputs[1].default_value = k; L.new(sp.outputs[ch], q.inputs[0]); L.new(q.outputs[0], b.inputs[inp])
        else: b.inputs['Roughness'].default_value = rs; b.inputs['Metallic'].default_value = ms
        nm = img('normal', 'Non-Color')
        if nm: q = N.new('ShaderNodeNormalMap'); q.inputs[0].default_value = o.get('n', 1.); L.new(nm.outputs[0], q.inputs[1]); L.new(q.outputs[0], b.inputs['Normal'])
        if 'sss' in o: b.inputs['Subsurface Weight'].default_value = o['sss']; b.inputs['Subsurface Radius'].default_value = (.018, .007, .004); b.inputs['Subsurface Scale'].default_value = 1
        if 'emit' in o: b.inputs['Emission Color'].default_value = (*lin(o['emit'][0]), 1); b.inputs['Emission Strength'].default_value = o['emit'][1]
        if 'alpha' in o: b.inputs['Alpha'].default_value = o['alpha']; m.surface_render_method = 'BLENDED'
        out[n] = m
    return out
