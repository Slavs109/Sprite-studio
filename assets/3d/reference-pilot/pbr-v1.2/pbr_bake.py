"""Bake UV PBR maps for the actual reference peasant: base color from the
cleaned reference surface, tangent normals from high-detail reconstruction,
geometry AO, and authored material-region roughness/metalness.
"""
import bpy, numpy as np, math, os, json, time
from pathlib import Path
p=Path(__file__).resolve().parent;size=int(os.getenv('PBR_SIZE','1024'))
bpy.ops.wm.open_mainfile(filepath=str(p/'Peasant-Facial.blend'))
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE');body=bpy.data.objects['Peasant_polished'];high=bpy.data.objects['High_detail_reference_source'];scene=bpy.context.scene
tracks=list(rig.animation_data.nla_tracks)
for t in tracks:t.mute=True
rig.animation_data.action=None
for b in rig.pose.bones:b.matrix_basis.identity()
bpy.context.view_layer.update()
def sel(o):
 bpy.ops.object.select_all(action='DESELECT');o.hide_set(False);o.hide_viewport=False;o.select_set(True);bpy.context.view_layer.objects.active=o
sel(body)
# Smart chart unwrap from the actual triangle surface, not a generated sprite.
if not body.data.uv_layers:body.data.uv_layers.new(name='PeasantUV')
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(66),island_margin=.006,area_weight=.18,correct_aspect=True,scale_to_bounds=True)
bpy.ops.object.mode_set(mode='OBJECT');print('UV unwrap complete',flush=True)
# Generate the roughness and metalness attributes from explicit skin, hair,
# garment/boot/leather and gold-buckle regions. Values are PBR data, not colors.
mesh=body.data;source_name=mesh.color_attributes.active_color.name
prior=mesh.color_attributes.get('PBR_Material')
if prior:mesh.color_attributes.remove(prior)
attr=mesh.color_attributes.new(name='PBR_Material',type='FLOAT_COLOR',domain='CORNER');source=mesh.color_attributes[source_name]
stats={'hair':0,'skin':0,'cloth':0,'leather':0,'gold':0}
for l in mesh.loops:
 x,y,z=mesh.vertices[l.vertex_index].co
 rgb=np.array(source.data[l.index].color[:3]);rgb=np.where(rgb<=.0031308,12.92*rgb,1.055*rgb**(1/2.4)-.055);r,g,b=rgb
 skin=(r>.63 and g>.35 and r>g*1.10 and g>b*1.12)
 if (z>1.56 or (z>.88 and not skin and r<.65 and (r>b*1.12 or g<.30))):
  # Sculpted hair has modest satin sheen, slight per-pixel variation.
  region='hair';rough=max(.32,min(.58,.40+.09*(.55-r)));metal=0
 elif z>.90 or (z>.20 and z<.63 and abs(x)>.36 and skin):
  region='skin';rough=.59;metal=0
 elif .34<z<.55 and .035<x<.34 and y<-.13 and r>.60 and g>.40 and b<g*.68:
  region='gold';rough=.27;metal=.78
 elif z<.16 or .33<z<.50 and not skin:
  region='leather';rough=.66;metal=0
 else:
  region='cloth';rough=.84;metal=0
 stats[region]+=1;attr.data[l.index].color=(1,rough,metal,1)
print('Material-region samples',stats,flush=True)
# UV texture bake via Cycles.
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=8
scene.render.bake.margin=10;scene.render.bake.use_clear=True;scene.render.bake.use_selected_to_active=False
scene.render.threads_mode='FIXED';scene.render.threads=6
material=bpy.data.materials.new('Peasant texture bake');material.use_nodes=True
body.data.materials.clear();body.data.materials.append(material)
nodes=material.node_tree.nodes;links=material.node_tree.links
def image(name,noncolor):
 i=bpy.data.images.new(name,width=size,height=size,alpha=False,float_buffer=False)
 i.colorspace_settings.name='Non-Color' if noncolor else 'sRGB';return i
def emit_bake(name,layer,noncolor):
 t=time.monotonic();nodes.clear();out=nodes.new('ShaderNodeOutputMaterial');em=nodes.new('ShaderNodeEmission');vc=nodes.new('ShaderNodeVertexColor');vc.layer_name=layer;links.new(vc.outputs['Color'],em.inputs['Color']);links.new(em.outputs[0],out.inputs['Surface'])
 im=image(name,noncolor);tex=nodes.new('ShaderNodeTexImage');tex.image=im;nodes.active=tex;sel(body)
 bpy.ops.object.bake(type='EMIT')
 im.filepath_raw=str(p/(name+'.png'));im.file_format='PNG';im.save();print(name,'baked',round(time.monotonic()-t,1),'sec',flush=True);return im
base=emit_bake('Peasant_BaseColor',source_name,False)
region=emit_bake('Peasant_MaterialRegions','PBR_Material',True)
# Native geometry occlusion from the sculpt, separate from painted source AO.
nodes.clear();out=nodes.new('ShaderNodeOutputMaterial');bs=nodes.new('ShaderNodeBsdfPrincipled');links.new(bs.outputs[0],out.inputs['Surface'])
ao=image('Peasant_AO',True);tex=nodes.new('ShaderNodeTexImage');tex.image=ao;nodes.active=tex
sel(body);scene.cycles.samples=12
t=time.monotonic();bpy.ops.object.bake(type='AO');ao.filepath_raw=str(p/'Peasant_AO.png');ao.file_format='PNG';ao.save();print('AO baked',round(time.monotonic()-t,1),'sec',flush=True)
# Tangent-space normals from the actual full-detail mesh (145k triangles)
# onto the repaired, fitted 30k body. Avoid baking animated transforms.
normal=image('Peasant_Normal',True);tex.image=normal;nodes.active=tex
high.hide_viewport=False;high.hide_render=False;high.hide_set(False);high.select_set(True);bpy.context.view_layer.objects.active=body
scene.render.bake.use_selected_to_active=True;scene.render.bake.cage_extrusion=.030;scene.render.bake.max_ray_distance=.075;scene.render.bake.normal_space='TANGENT'
t=time.monotonic();bpy.ops.object.bake(type='NORMAL')
high.hide_viewport=True;high.hide_render=True;high.hide_set(True)
scene.render.bake.use_selected_to_active=False
# The high-poly source is noisy in places; temper tangent perturbations, not
# invent a normal map. Re-normalize measured normals for a smooth figurine.
def pixels(im):
 a=np.empty(size*size*4,np.float32);im.pixels.foreach_get(a);return a.reshape(size,size,4)
a=pixels(normal);n=a[:,:,:3]*2-1;n[:,:,:2]*=.70
ln=np.linalg.norm(n,axis=-1,keepdims=True);valid=ln>.1
n=np.where(valid,n/np.maximum(.1,ln),np.array([0,0,1],np.float32));a[:,:,:3]=(n+1)/2;a[:,:,3]=1
normal.pixels.foreach_set(a.reshape(-1));normal.filepath_raw=str(p/'Peasant_Normal.png');normal.file_format='PNG';normal.save();print('Normal baked',round(time.monotonic()-t,1),'sec',flush=True)
# Khronos convention: occlusion R, roughness G, metallic B.
o=pixels(ao);r=pixels(region);orm=image('Peasant_ORM',True)
packed=np.ones_like(r);packed[:,:,0]=o[:,:,0];packed[:,:,1]=r[:,:,1];packed[:,:,2]=r[:,:,2]
orm.pixels.foreach_set(packed.reshape(-1));orm.filepath_raw=str(p/'Peasant_ORM.png');orm.file_format='PNG';orm.save()
# Standalone maps are supplied as actual files, plus packed ORM for engine.
for name,channel,arr in [('Peasant_Roughness',1,packed),('Peasant_Metallic',2,packed)]:
 im=image(name,True);grey=np.ones_like(packed);grey[:,:,:3]=arr[:,:,channel:channel+1];im.pixels.foreach_set(grey.reshape(-1));im.filepath_raw=str(p/(name+'.png'));im.file_format='PNG';im.save()
# Create a packed, editable physical material. The glTF exporter recognizes
# the glTF Material Output/Occlusion socket for AO.
nodes.clear();out=nodes.new('ShaderNodeOutputMaterial');out.location=(560,0);bs=nodes.new('ShaderNodeBsdfPrincipled');bs.location=(280,0);links.new(bs.outputs[0],out.inputs['Surface'])
base_node=nodes.new('ShaderNodeTexImage');base_node.label='Reference surface base color';base_node.location=(-520,170);base_node.image=base;links.new(base_node.outputs['Color'],bs.inputs['Base Color'])
orm_node=nodes.new('ShaderNodeTexImage');orm_node.label='Packed occlusion / roughness / metallic';orm_node.location=(-520,-100);orm_node.image=orm
sep=nodes.new('ShaderNodeSeparateColor');sep.location=(-220,-100);links.new(orm_node.outputs['Color'],sep.inputs[0]);links.new(sep.outputs['Green'],bs.inputs['Roughness']);links.new(sep.outputs['Blue'],bs.inputs['Metallic'])
normal_node=nodes.new('ShaderNodeTexImage');normal_node.location=(-520,-400);normal_node.image=normal
nm=nodes.new('ShaderNodeNormalMap');nm.location=(-210,-400);nm.inputs['Strength'].default_value=.72;links.new(normal_node.outputs['Color'],nm.inputs['Color']);links.new(nm.outputs['Normal'],bs.inputs['Normal'])
# Ensure clean facial skin remains soft, no overly sharp highlights.
bs.inputs['Specular IOR Level'].default_value=.38
group=bpy.data.node_groups.get('glTF Material Output')
if not group:
 group=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree');group.interface.new_socket(name='Occlusion',in_out='INPUT',socket_type='NodeSocketFloat');group.nodes.new('NodeGroupInput')
gn=nodes.new('ShaderNodeGroup');gn.node_tree=group;gn.location=(280,-300);links.new(sep.outputs['Red'],gn.inputs['Occlusion'])
material.name='Peasant UV PBR - 1.2'
# Remove vertex color from export: use PBR textures exclusively. Preserve
# the source-color attribute in the editable .blend with export_colors=False.
for im in (base,normal,orm,ao,region):
 im.pack()
# A separate material with lower gloss on eyebrows, eye lenses and mouth.
for m in bpy.data.materials:
 if m.name.startswith('Glossy warm black eye'):
  b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Roughness'].default_value=.37;b.inputs['Specular IOR Level'].default_value=.27
# Save editable source and actual GLB with embedded maps.
sel(rig);body.select_set(True)
for o in bpy.data.objects:
 if o.type=='MESH' and o!=high and o!=body and not o.hide_viewport:o.select_set(True)
for t in tracks:t.mute=False
try:
 bpy.ops.export_scene.gltf(filepath=str(p/'Peasant-PBR.glb'),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='NLA_TRACKS',export_force_sampling=True,export_yup=True,export_colors=False)
except TypeError:
 # Blender 4.3 renamed vertex-color export. Use documented property if present.
 bpy.ops.export_scene.gltf(filepath=str(p/'Peasant-PBR.glb'),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='NLA_TRACKS',export_force_sampling=True,export_yup=True,export_vertex_color='NONE')
for t in tracks:t.mute=True
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p/'Peasant-PBR.blend'),compress=True)
(p/'pbr-bake-report.json').write_text(json.dumps({'resolution':size,'uv_layer':mesh.uv_layers.active.name,'material_region_samples':stats,'maps':['Peasant_BaseColor.png','Peasant_Normal.png','Peasant_AO.png','Peasant_Roughness.png','Peasant_Metallic.png','Peasant_ORM.png'],'normal_source_triangles':len(high.data.polygons),'body_triangles':len(mesh.polygons)},indent=2))
print('Created actual UV PBR texture set',flush=True)
