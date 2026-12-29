"""Adapt a clothed MPFB donor into a single semi-chibi ranger review candidate."""
import bpy, math, os, importlib, json
from mathutils import Vector
from pathlib import Path
from math import pi,sin,cos
OUT=Path(os.environ.get("RANGER_OUT","ranger-review")).resolve(); OUT.mkdir(exist_ok=True)
def mat(name,color,rough=.8,metal=0):
    m=bpy.data.materials.new(name);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
    return m
# Review stage (not exported).
bpy.ops.object.select_all(action='DESELECT')
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
scene=bpy.context.scene
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=32;scene.cycles.use_denoising=False;scene.render.resolution_x=750;scene.render.resolution_y=900;scene.render.resolution_percentage=100
scene.world.color=(.18,.18,.18)
bpy.ops.mesh.primitive_plane_add(size=200); floor=bpy.context.object;floor.data.materials.append(mat('Stage',(.065,.072,.063),.9))
for name,loc,power,size in [('Key',(-3,-4,5),350,4),('Fill',(3,-2,3),170,3),('Rim',(1,3,4),500,3)]:
    bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.name=name;o.data.energy=power;o.data.shape='DISK';o.data.size=size;aim(o,(0,0,.8))
bpy.ops.object.camera_add(location=(2.4,-5,2.0));cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=1.92;aim(cam,(0,0,.79));scene.camera=cam
scene.view_settings.view_transform='AgX'
scene.render.image_settings.file_format='PNG';scene.render.filepath=str(OUT/'Ranger-review.png')
bpy.ops.render.render(write_still=True)
print('FINISHED',OUT)
