import bpy,sys,os,math
from mathutils import Vector
out=sys.argv[-1];os.makedirs(out,exist_ok=True)
rig=bpy.data.objects['Dante_Seated_Rig']
for t in rig.animation_data.nla_tracks:t.mute=True
rig.animation_data.action=bpy.data.actions['Happy_Tail_Wag']
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=8;scene.cycles.use_denoising=False;scene.render.resolution_x=320;scene.render.resolution_y=320;scene.render.resolution_percentage=100
scene.world.color=(.42,.42,.42)
bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.004));m=bpy.data.materials.new('Backdrop');m.diffuse_color=(.16,.20,.19,1);bpy.context.object.data.materials.append(m)
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
for pos,power,col,size in [((2,-2,3),220,(1,.95,.85),2.3),((-2,1,2),160,(.9,.95,1),2.0),((0,-2,3),180,(1,.9,.8),2)]:
 bpy.ops.object.light_add(type='AREA',location=pos);o=bpy.context.object;o.data.energy=power;o.data.color=col;o.data.size=size;aim(o,(0,0,.45))
bpy.ops.object.camera_add(location=(2.65,-.46,.65));cam=bpy.context.object;scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=1.24;aim(cam,(0,0,.47));scene.view_settings.view_transform='Standard'
for i in range(0,12):
 scene.frame_set(1+i*4);scene.render.filepath=os.path.join(out,f'{i:02d}.png');bpy.ops.render.render(write_still=True)
