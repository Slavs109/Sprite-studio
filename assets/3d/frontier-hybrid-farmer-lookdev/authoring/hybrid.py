import bpy,bmesh,math,numpy as np,json
from mathutils import Vector,Matrix
from pathlib import Path
bpy.ops.wm.open_mainfile(filepath=str(Path('body-v4.blend').resolve()))
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
print('SOURCE OBJECTS',[o.name for o in bpy.context.scene.objects if o.type=='MESH'],flush=True)
deleted=[]
for ob in list(bpy.context.scene.objects):
 if ob.type!='MESH':continue
 if any(k in ob.name.lower() for k in ['eye almond','expressive eyebrow','scalp base','swept temple','swept fringe','woven farmer straw hat','raised straw braid']):
  deleted.append(ob.name);bpy.data.objects.remove(ob,do_unlink=True)
 elif ob.name.startswith('Sculpted anatomical'):
  bm=bmesh.new();bm.from_mesh(ob.data);verts=[v for v in bm.verts if v.co.z>1.081];count=len(verts);bmesh.ops.delete(bm,geom=verts,context='VERTS');bm.to_mesh(ob.data);bm.free();ob.data.update();print('REMOVED OLD HEAD VERTICES',count,flush=True)
print('REMOVED OLD HEAD OBJECTS',deleted,flush=True)
# Source head front in Blender is +Y; rotate around Z to face body forward (-Y).
bpy.ops.object.select_all(action='DESELECT');before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(Path('head-upright.glb').resolve()));new=next(o for o in bpy.data.objects if o not in before and o.type=='MESH')
bpy.context.view_layer.objects.active=new;new.select_set(True);bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
raw=np.array([list(v.co) for v in new.data.vertices]);lo=raw.min(0);hi=raw.max(0);neck=raw[raw[:,2]<lo[2]+.065]
nlo=neck.min(0);nhi=neck.max(0);nc=(nlo+nhi)*.5
print('HEAD BOUNDS',lo.tolist(),hi.tolist(),'neck bounds',nlo.tolist(),nhi.tolist(),flush=True)
# Head from hair crown to neck base; localized lower neck taper only. Anatomical
# crown and chin estimated from source front view; preserve actual 3D facial mesh.
height=.592;scale=height/(hi[2]-lo[2]);base_z=1.073;neck_y=-.027
for v in new.data.vertices:
 x,y,z=v.co;h=(z-lo[2])/(hi[2]-lo[2]);t=max(0,min(1,(h-.06)/.23));t=t*t*(3-2*t)
 # neck center aligned to collar at bottom, blend to head center offset
 sx=.65+.35*t;sy=.58+.42*t
 # rotation by 180 around Z, and center on neck
 v.co=((y-nc[1])*scale*sx,neck_y+(nc[0]-x)*scale*sy,base_z+(z-lo[2])*scale)
new.name='Friendly reconstructed head | actual 3D vertex-color candidate'
# Imported GLB can have white COLOR_0 plus meaningful COLOR_1. Choose actual
# populated color layer, not white placeholder. Decode encoded color to linear
# for consistent PBR lighting; preserve underlying 3D geometry.
for ca in new.data.color_attributes:
 print('COLOR LAYER',ca.name,ca.domain,ca.data_type,flush=True)
col=max(new.data.color_attributes,key=lambda ca:float(np.std([tuple(v.color[:3]) for v in ca.data])))
for v in col.data:
 cc=tuple(v.color);v.color=tuple(max(0,min(1,c))**2.0 for c in cc[:3])+(cc[3],)
new.data.color_attributes.active_color=col
for ca in list(new.data.color_attributes):
 if ca!=col:new.data.color_attributes.remove(ca)

for p in new.data.polygons:p.use_smooth=True
# No PNG projection. Use source vertex color data on PBR-compatible material,
# no fabricated normal or roughness image claim.
m=bpy.data.materials.new('Friendly head vertex color PBR');m.use_nodes=True;n=m.node_tree.nodes;p=n.get('Principled BSDF');c=n.new('ShaderNodeVertexColor');c.layer_name=new.data.color_attributes[0].name;m.node_tree.links.new(c.outputs['Color'],p.inputs['Base Color']);p.inputs['Roughness'].default_value=.68;new.data.materials.clear();new.data.materials.append(m)
# Remove tiny disconnected islands only before candidate decimation.
bm=bmesh.new();bm.from_mesh(new.data);seen=set();islands=[]
for v in bm.verts:
 if v in seen:continue
 q=[v];seen.add(v);co=[]
 while q:
  x=q.pop();co.append(x)
  for e in x.link_edges:
   vv=e.other_vert(x)
   if vv not in seen:seen.add(vv);q.append(vv)
 islands.append(co)
islands.sort(key=len,reverse=True);remove=[v for c in islands[1:] if len(c)<250 for v in c]
if remove:bmesh.ops.delete(bm,geom=remove,context='VERTS')
bm.to_mesh(new.data);bm.free();new.data.update()
print('HEAD ISLANDS',[len(x) for x in islands[:20]],'removed',len(remove),flush=True)
# preserve 34k high head (not mobile), original 102k source retained in separate archive.
d=new.modifiers.new('Lookdev head decimation','DECIMATE');d.ratio=.34;d.use_collapse_triangulate=True;bpy.context.view_layer.objects.active=new;bpy.ops.object.modifier_apply(modifier=d.name)
g=new.vertex_groups.new(name='head');g.add(list(range(len(new.data.vertices))),1,'REPLACE');new.parent=rig;md=new.modifiers.new('Existing V4 head bone attachment','ARMATURE');md.object=rig
# Existing body clip preserved. Add independent small head rotation to the same
# candidate animation only; proves joint attachment, not a facial rig.
q=rig.pose.bones['head'];q.rotation_mode='XYZ'
for fr,y in [(1,0),(31,.08),(61,0)]:
 q.rotation_euler.z=y;q.keyframe_insert(data_path='rotation_euler',frame=fr)
rig.animation_data.action.name='Idle_Sway_HeadAttachment_Candidate'
sc=bpy.context.scene;sc.frame_set(1);bpy.context.view_layer.update()
new.data.calc_loop_triangles();print('HEAD TRIANGLES',len(new.data.loop_triangles),'vertex color',new.data.color_attributes[0].name,flush=True)
print('TOTAL TRIANGLES',sum(len(o.data.loop_triangles) for o in bpy.context.scene.objects if o.type=='MESH'),flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(Path('hybrid-farmer.blend').resolve()))
bpy.ops.export_scene.gltf(filepath=str(Path('hybrid-farmer.glb').resolve()),export_format='GLB',export_animations=True)
# Genuine Blender scene, V4 pose, full + closeup
def mat(name,c):
 m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);return m
bpy.ops.mesh.primitive_plane_add(size=200);bpy.context.object.data.materials.append(mat('Warm studio ground',(.10,.075,.055)))
def lamp(loc,power,size,color):
 bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.data.color=color;o.rotation_euler=(Vector((0,0,.9))-o.location).to_track_quat('-Z','Y').to_euler()
lamp((-2,-3,4),480,3,(1,.82,.66));lamp((3,-3,2),280,3,(.80,.88,1));lamp((0,3,3),500,3,(1,.73,.50))
bpy.ops.object.camera_add(location=(1.5,-5,2.0));cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,.84))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=1.90;sc.camera=cam
sc.render.engine='CYCLES';sc.cycles.samples=24;sc.cycles.use_denoising=False;sc.render.resolution_x=760;sc.render.resolution_y=900;sc.render.resolution_percentage=100;sc.world=bpy.data.worlds.new('World');sc.world.color=(.14,.12,.10);sc.render.filepath='hybrid-full.png';bpy.ops.render.render(write_still=True)
cam.location=(0,-5,1.55);cam.rotation_euler=(Vector((0,0,1.42))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.78;sc.render.resolution_x=800;sc.render.resolution_y=800;sc.render.filepath='hybrid-face.png';bpy.ops.render.render(write_still=True)
