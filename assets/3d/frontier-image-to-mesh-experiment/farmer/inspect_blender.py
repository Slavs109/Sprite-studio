import bpy, math, os
from mathutils import Vector
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=os.path.abspath('farmer.glb'))
ob=next(o for o in bpy.context.scene.objects if o.type=='MESH'); bpy.context.view_layer.objects.active=ob; ob.select_set(True)
bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
from mathutils import Matrix
if ob.dimensions.y>ob.dimensions.z:
 ob.data.transform(Matrix.Rotation(-math.pi/2,4,'X')); bpy.context.view_layer.update()
# Source GLB +Z is anatomical top; importer translates to -Y; after normalization check upright in actual views

for p in ob.data.polygons:p.use_smooth=True
print('VERTS',len(ob.data.vertices),'POLYS',len(ob.data.polygons),'DIMS',ob.dimensions[:], 'COLORS',[c.name for c in ob.data.color_attributes]);
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('farmer.blend'))
bpy.ops.export_scene.gltf(filepath=os.path.abspath('farmer-upright.glb'),export_format='GLB',export_animations=False)
scene=bpy.context.scene; scene.render.engine='BLENDER_WORKBENCH'; scene.display.shading.light='STUDIO'; scene.display.shading.color_type='VERTEX'; scene.display.shading.show_shadows=True; scene.display.shading.show_cavity=True; scene.display.shading.background_type='WORLD'; scene.world.color=(0.1,0.1,0.1)
bpy.ops.object.camera_add(); cam=bpy.context.object; scene.camera=cam; cam.data.type='ORTHO';cam.data.ortho_scale=1.3
scene.render.resolution_x=600;scene.render.resolution_y=640;scene.render.resolution_percentage=100
center=sum((ob.matrix_world@Vector(c) for c in ob.bound_box),Vector())/8
for i,a in enumerate([0,90,180,270]):
 t=math.radians(a);cam.location=center+Vector((math.cos(t)*2,math.sin(t)*2,0.08));cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();scene.render.filepath=os.path.abspath(f'view-{i}.png');bpy.ops.render.render(write_still=True)
