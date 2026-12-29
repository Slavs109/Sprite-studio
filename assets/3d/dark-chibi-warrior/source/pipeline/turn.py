import bpy,math,sys,os
O=os.path.abspath('..')+'/'
from mathutils import Vector
from PIL import Image
bpy.ops.wm.open_mainfile(filepath=O+'dark_chibi_warrior.blend');s=bpy.context.scene;a=bpy.data.objects['humanoid'];a.hide_render=True;ac=bpy.data.actions['combat_idle'];a.animation_data.action=ac;a.animation_data.action_slot=ac.slots[0];s.frame_set(20)
s.render.engine='CYCLES';s.cycles.samples=28;s.cycles.use_denoising=True;s.render.resolution_x,s.render.resolution_y=900,1240;s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.035,.033,.042,1)
s.render.film_transparent=True;me=bpy.data.meshes.new('f');me.from_pydata([(-20,-20,0),(20,-20,0),(20,20,0),(-20,20,0)],[],[(0,1,2,3)]);f=bpy.data.objects.new('f',me);s.collection.objects.link(f);f.is_shadow_catcher=True;m=bpy.data.materials.new('f');m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(.03,.028,.035,1);m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.7;me.materials.append(m)
piv=bpy.data.objects.new('p',None);s.collection.objects.link(piv)
c=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',c);s.collection.objects.link(co);s.camera=co;c.lens=75
for o in bpy.data.objects:
    if o.type=='LIGHT':o.parent=piv
piv2=piv
def shot(az,p,t=(0,0,.72),d=3.75,el=5):
    q=math.radians(az);e=math.radians(el);t=Vector(t);co.location=t+Vector((math.sin(q)*math.cos(e),-math.cos(q)*math.cos(e),math.sin(e)))*d;co.rotation_euler=(t-co.location).to_track_quat('-Z','Y').to_euler();piv.rotation_euler=(0,0,q);s.render.filepath=p;bpy.ops.render.render(write_still=True)
V=[0,40,90,180]
for i,z in enumerate(V):shot(z,f'{O}tv{i}.png')
import numpy as np
def bg(w,h):
    y,x=np.mgrid[0:h,0:w];k=np.clip(1-np.hypot((x-w/2)/w,(y-h*.42)/h)*1.25,0,1)[...,None];return Image.fromarray((np.array([20,18,25])+k*np.array([48,42,50])).astype('uint8'))
im=Image.new('RGB',(3600,1240))
for i in range(4):q=Image.open(f'{O}tv{i}.png');z=bg(900,1240);z.paste(q,(0,0),q);im.paste(z,(900*i,0))
im.save(O+'turnaround.png')
s.render.resolution_x,s.render.resolution_y=1500,1500;shot(18,O+'portrait.png',(0,0,1.12),2.3,2)

q=Image.open(O+'portrait.png');z=bg(1500,1500);z.paste(q,(0,0),q);z.save(O+'portrait.png')
