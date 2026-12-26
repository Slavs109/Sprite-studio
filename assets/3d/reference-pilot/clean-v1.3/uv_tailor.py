"""Bake actual surface coordinates into the existing UV atlas. This lets
precise garment borders be authored per texel instead of creating raised
vest panels that can float above the sculpt."""
import bpy,numpy as np,json
from pathlib import Path
p=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(p/'Peasant-Clean.blend'))
body=bpy.data.objects['Peasant_polished'];rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
for t in rig.animation_data.nla_tracks:t.mute=True
rig.animation_data.action=None
for b in rig.pose.bones:b.matrix_basis.identity()
bpy.context.view_layer.update()
v=np.array([x.co for x in body.data.vertices]);print(v.min(0),v.max(0),flush=True)
(p/'uv-bounds.json').write_text(json.dumps({'min':v.min(0).tolist(),'max':v.max(0).tolist()}))
m=bpy.data.materials.new('UV position bake');m.use_nodes=True;n=m.node_tree.nodes;n.clear();l=m.node_tree.links
out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission');t=n.new('ShaderNodeTexCoord');l.new(t.outputs['Generated'],em.inputs['Color']);l.new(em.outputs[0],out.inputs['Surface'])
im=bpy.data.images.new('Position',width=1024,height=1024,alpha=False,float_buffer=True);im.colorspace_settings.name='Non-Color'
tex=n.new('ShaderNodeTexImage');tex.image=im;n.active=tex
body.data.materials.clear();body.data.materials.append(m)
bpy.ops.object.select_all(action='DESELECT');body.select_set(True);bpy.context.view_layer.objects.active=body
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.render.bake.margin=8;scene.render.bake.use_selected_to_active=False;scene.render.threads_mode='FIXED';scene.render.threads=6
bpy.ops.object.bake(type='EMIT')
a=np.empty(1024*1024*4,np.float32);im.pixels.foreach_get(a);np.save(p/'uv-positions.npy',a.reshape(1024,1024,4))
print('Position bake written, actual UV space')
