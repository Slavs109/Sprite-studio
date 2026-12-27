import bpy, math, os
from mathutils import Vector, Matrix
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=os.path.abspath('head.glb'))
ob=next(o for o in bpy.context.scene.objects if o.type=='MESH');bpy.context.view_layer.objects.active=ob;ob.select_set(True)
bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
if ob.dimensions.y>ob.dimensions.z: ob.data.transform(Matrix.Rotation(-math.pi/2,4,'X'));bpy.context.view_layer.update()
for p in ob.data.polygons:p.use_smooth=True
mat=bpy.data.materials.new('Reconstructed vertex color only');mat.use_nodes=True;n=mat.node_tree.nodes;c=n.new('ShaderNodeVertexColor');c.layer_name=ob.data.color_attributes[0].name;b=n.get('Principled BSDF');g=n.new('ShaderNodeGamma');g.inputs['Gamma'].default_value=2.2;mat.node_tree.links.new(c.outputs['Color'],g.inputs['Color']);mat.node_tree.links.new(g.outputs['Color'],b.inputs['Base Color']);b.inputs['Roughness'].default_value=.82;ob.data.materials.clear();ob.data.materials.append(mat)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('head.blend'));bpy.ops.export_scene.gltf(filepath=os.path.abspath('head-upright.glb'),export_format='GLB',export_animations=False)
print('HEAD',len(ob.data.vertices),len(ob.data.polygons),ob.dimensions[:],flush=True)
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=False;scene.render.threads_mode='FIXED';scene.render.threads=2;scene.world.color=(.12,.12,.12);scene.view_settings.view_transform='Standard';scene.view_settings.look='None';scene.render.resolution_x=480;scene.render.resolution_y=540;scene.render.resolution_percentage=100
bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=1.18
center=sum((ob.matrix_world@Vector(c) for c in ob.bound_box),Vector())/8
for k,(pos,power,size) in enumerate([((2,-2,2),100,3),((-2,-1,2),80,3),((0,2,2),45,2),((2,0,2),100,3)]):
 bpy.ops.object.light_add(type='AREA',location=center+Vector(pos));l=bpy.context.object;l.data.energy=power;l.data.shape='DISK';l.data.size=size;l.rotation_euler=(center-l.location).to_track_quat('-Z','Y').to_euler()
for i,a in enumerate([0,45,45,270]):
 t=math.radians(a);cam.location=center+Vector((math.cos(t)*2,math.sin(t)*2,.05));cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();scene.render.filepath=os.path.abspath(f'head-view-{i}.png');bpy.ops.render.render(write_still=True)
