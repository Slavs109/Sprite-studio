import bpy, math, os
from mathutils import Vector
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=os.path.abspath('body.glb'))
ob=next(o for o in bpy.context.scene.objects if o.type=='MESH'); bpy.context.view_layer.objects.active=ob; ob.select_set(True)
bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
from mathutils import Matrix
if ob.dimensions.y>ob.dimensions.z:
 ob.data.transform(Matrix.Rotation(-math.pi/2,4,'X')); bpy.context.view_layer.update()
# Source GLB +Z is anatomical top; importer translates to -Y; after normalization check upright in actual views

for p in ob.data.polygons:p.use_smooth=True
print('VERTS',len(ob.data.vertices),'POLYS',len(ob.data.polygons),'DIMS',ob.dimensions[:], 'COLORS',[c.name for c in ob.data.color_attributes]);
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('body.blend'),compress=True)
bpy.ops.export_scene.gltf(filepath=os.path.abspath('body-upright.glb'),export_format='GLB',export_animations=False)
