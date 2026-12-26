import bpy, math
from mathutils import Vector
from pathlib import Path
p=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(p/'Peasant-Clean-Final.blend'))
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
for t in rig.animation_data.nla_tracks:t.mute=True
rig.animation_data.action=None
for b in rig.pose.bones:b.matrix_basis.identity()
bpy.context.view_layer.update()
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=128;scene.cycles.use_denoising=False
scene.render.threads_mode='FIXED';scene.render.threads=6
world=bpy.data.worlds.new('Reference studio');world.use_nodes=True;scene.world=world
world.node_tree.nodes.get('Background').inputs['Color'].default_value=(.035,.042,.061,1);world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.5
def area(name,pos,energy,size,color):
 l=bpy.data.lights.new(name,'AREA');l.energy=energy;l.shape='DISK';l.size=size;l.color=color
 o=bpy.data.objects.new(name,l);scene.collection.objects.link(o);o.location=pos;o.rotation_euler=(Vector((0,0,1.0))-o.location).to_track_quat('-Z','Y').to_euler()
area('Soft warm key',(-3,-4,5),480,4.0,(1,.87,.75))
area('Neutral fill',(3,-3,2.5),185,3.0,(.96,.96,1))
area('Large hair rim',(1,2.5,4),300,3.5,(1,.83,.68))
camera=bpy.data.objects.new('Atlas camera',bpy.data.cameras.new('Atlas camera'));scene.collection.objects.link(camera);scene.camera=camera;camera.data.type='ORTHO';camera.data.ortho_scale=2.18
scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast';scene.view_settings.exposure=.25
scene.render.resolution_x=600;scene.render.resolution_y=650;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
for name,pos in [('atlas',(0,-4,1.05))]:
 camera.location=pos;camera.rotation_euler=(Vector((0,0,1.0))-camera.location).to_track_quat('-Z','Y').to_euler();scene.render.filepath=str(p/f'tailored-{name}.png');bpy.ops.render.render(write_still=True)
