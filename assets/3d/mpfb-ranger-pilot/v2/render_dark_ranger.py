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
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=32;scene.cycles.use_denoising=False;scene.render.resolution_x=900;scene.render.resolution_y=1050;scene.render.resolution_percentage=100
scene.world.color=(.12,.13,.15)
bpy.ops.mesh.primitive_plane_add(size=200); floor=bpy.context.object;floor.data.materials.append(mat('Stage',(.045,.052,.055),.9))
for name,loc,power,size in [('Key',(-3,-4,5),420,4),('Fill',(3,-2,3),130,3),('Rim',(1,3,4),650,3)]:
    bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.name=name;o.data.energy=power;o.data.shape='DISK';o.data.size=size;aim(o,(0,0,.8))
bpy.ops.object.camera_add(location=(2.4,-5,2.0));cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=1.98;aim(cam,(0,0,.83));scene.camera=cam
scene.view_settings.view_transform='AgX'
scene.render.image_settings.file_format='PNG';scene.render.filepath=str(OUT/'Ranger-review.png')
bpy.ops.render.render(write_still=True)
cam.location=(.6,-4,1.62);cam.data.ortho_scale=.75;aim(cam,(0,0,1.38));scene.render.resolution_x=800;scene.render.resolution_y=850;scene.render.filepath=str(OUT/'Ranger-face.png');bpy.ops.render.render(write_still=True)
print('FINISHED',OUT)
