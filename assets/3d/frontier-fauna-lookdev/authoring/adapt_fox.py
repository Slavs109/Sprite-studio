import bpy,math,random,os
from mathutils import Vector
import numpy as np
from pathlib import Path
P=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(P/'source-fox.glb'))
fox=bpy.data.objects['fox'];rig=bpy.data.objects['root'];
for ob in list(bpy.context.scene.objects):
 if ob.type=='MESH' and ob!=fox:bpy.data.objects.remove(ob,do_unlink=True)
# Preserve original hierarchy and skin matrices. Units in source are centimetres.
empty=bpy.data.objects.new('Fox metre conversion',None);bpy.context.collection.objects.link(empty); rig.parent=empty;empty.scale=(.01,.01,.01)
# Weld coincident export seams before subdivision: preserve original UV loops and vertex groups.
bpy.context.view_layer.objects.active=fox;fox.select_set(True);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.remove_doubles(threshold=.00001);bpy.ops.object.mode_set(mode='OBJECT')
for face in fox.data.polygons:face.use_smooth=True
# UV-based microfur normal and roughness, independent of lighting; deterministic.
rng=np.random.default_rng(23);n=256; y,x=np.mgrid[:n,:n]; h=(np.sin(x*1.7+y*.06)+.55*np.sin(x*2.7-y*.09)+rng.normal(0,.22,(n,n)))*.025
dy,dx=np.gradient(h);v=np.stack([-dx*2,-dy*2,np.ones_like(h)],axis=-1);v/=np.linalg.norm(v,axis=-1,keepdims=True); rgba=np.concatenate([v*.5+.5,np.ones((n,n,1))],axis=-1).astype('float32')
def img(name,val):
 i=bpy.data.images.new(name,width=n,height=n);i.colorspace_settings.name='Non-Color';i.pixels.foreach_set(val.flatten());i.pack();return i
mi=img('Microfur normal',rgba);rough=np.clip(.79+.07*np.sin(x*.13)*np.sin(y*.1)+.035*rng.normal(size=(n,n)),.62,.94);ri=img('Fur roughness',np.stack([rough,rough,rough,np.ones_like(rough)],-1).astype('float32'))
m=fox.data.materials[0];nodes=m.node_tree.nodes;links=m.node_tree.links;bs=next(z for z in nodes if z.type=='BSDF_PRINCIPLED');bs.inputs['Metallic'].default_value=0;bs.inputs['Roughness'].default_value=.84
norm=nodes.new('ShaderNodeTexImage');norm.image=mi; normal=nodes.new('ShaderNodeNormalMap');normal.inputs['Strength'].default_value=.42;links.new(norm.outputs['Color'],normal.inputs['Color']);links.new(normal.outputs['Normal'],bs.inputs['Normal']);rt=nodes.new('ShaderNodeTexImage');rt.image=ri;links.new(rt.outputs['Color'],bs.inputs['Roughness']);
# Original image uses nearest filtering for faceted colors, use linear for softened texture transitions.
for node in nodes:
 if node.type=='TEX_IMAGE':node.interpolation='Linear'
# Hand-directed texture redevelopment: retain licensed coat pattern; reduce flatness with directional tonal variation, muted russet and cream.
base=next(n.image for n in nodes if n.type=='TEX_IMAGE' and n.image not in (mi,ri)); w,h=base.size; px=np.array(base.pixels[:],dtype='float32').reshape(h,w,4); rr,gg,bb=px[:,:,:3].transpose(2,0,1); orange=(rr>gg*1.15)&(gg>bb*1.12); white=(abs(rr-gg)<.15)&(abs(gg-bb)<.15)&(rr>.45); yy,xx=np.mgrid[:h,:w]; strand=(.012*np.sin(xx*2.1+yy*.19)+.009*np.sin(xx*4.8-yy*.11)+.055*np.sin(xx*.11+yy*.12)+.015*rng.normal(size=(h,w)));
px[orange,0]*=.82;px[orange,1]*=.62;px[orange,2]*=.66;px[:,:,:3]*=(1+strand[:,:,None]);px[white,:3]*=.89;px=np.clip(px,0,1); base.pixels.foreach_set(px.flatten());base.pack()

for a in bpy.data.actions:
 a.name=a.name.removesuffix('_root')
# Keep animated bones and NLA tracks; Catmull-Clark before skinning with export_morph disabled.
sub=fox.modifiers.new('Organic silhouette','SUBSURF');sub.levels=1;sub.render_levels=1;bpy.ops.object.modifier_move_up(modifier=sub.name)
# Apply the subdiv to geometry only, preserve armature modifier. Export original motions.
bpy.ops.object.modifier_apply(modifier=sub.name)
# Recover crisp fox facial landmarks after silhouette smoothing. Attach these authored details to the original skinned head group.
rig.data.pose_position='REST';bpy.context.view_layer.update()
head='b_Head_05'
for v in fox.data.vertices:
 q=fox.matrix_world@v.co
 if q.y<-.40 and q.z>.67 and abs(q.x)>.052:
  influence=min(1,(q.z-.67)/.065)*min(1,(abs(q.x)-.052)/.04)
  q.z+=.10*influence; q.x+=math.copysign(.022*influence,q.x);v.co=fox.matrix_world.inverted()@q
# Develop cheek ruff, a fuller tapering brush and narrower shoulder silhouette. Modest displacements preserve skin weights.
for v in fox.data.vertices:
 q=fox.matrix_world@v.co
 if -.46<q.y<-.28 and .49<q.z<.67:
  u=max(0,1-abs(q.y+.36)/.10)*max(0,1-abs(q.z-.58)/.105);q.x*=1+.40*u;q.z-=.018*u
 if .43<q.y and q.z>.20:
  taper=min(1,max(0,(q.y-.43)/.40));q.x*=1+.35*math.sin(taper*math.pi);q.z+=.035*math.sin(taper*math.pi)
  if q.y>.78:q.x*=max(.66,1-(q.y-.78)*1.4)
 if q.z<.115:
  u=max(0,1-q.z/.115); side=math.copysign(1,q.x);q.x=side*.071+(q.x-side*.071)*(1+.31*u);q.y-=.045*u
 if .14<q.z<.32 and q.y>.15:
  q.y+=.027*math.sin((q.z-.14)/.18*math.pi)
 v.co=fox.matrix_world.inverted()@q
# Preserve substantial mobile budget for modeled eyes and nose.
dec=fox.modifiers.new('Mobile reduction','DECIMATE');dec.ratio=.76;bpy.ops.object.modifier_move_up(modifier=dec.name);bpy.ops.object.modifier_apply(modifier=dec.name)
def mat(name,color,rough):
 ma=bpy.data.materials.new(name); ma.use_nodes=True; p=ma.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;return ma
nosemat=mat('Fox nose',(.028,.018,.013),.57);eye=mat('Amber iris',(.28,.10,.018),.36);pupil=mat('Dark pupil',(.012,.008,.004),.28);lid=mat('Dark eye surround',(.045,.025,.015),.78)
parts=[]
def ellipsoid(name,loc,scale,ma):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=8,ring_count=4,location=loc);ob=bpy.context.object;ob.name=name;ob.scale=scale;ob.data.materials.append(ma)
 for p in ob.data.polygons:p.use_smooth=True
 vg=ob.vertex_groups.new(name=head);vg.add(list(range(len(ob.data.vertices))),1,'REPLACE');parts.append(ob);return ob
for side in [-1,1]:
 ellipsoid('Eye socket',(side*.094,-.493,.619),(.016,.029,.018),lid)
 ellipsoid('Amber iris',(side*.106,-.494,.62),(.009,.020,.0135),eye)
 ellipsoid('Pupil',(side*.113,-.496,.620),(.004,.010,.012),pupil)
ellipsoid('Nose',(0,-.663,.551),(.027,.019,.019),nosemat)
# Fine tapered mouth corners, not an oversized cartoon grin.
for side in [-1,1]:
 p=ellipsoid('Muzzle lip',(side*.037,-.593,.533),(.007,.052,.0045),lid);p.rotation_euler.z=side*.30

# join to weighted original mesh in rest space
bpy.ops.object.select_all(action='DESELECT');fox.select_set(True)
for ob in parts:ob.select_set(True)
bpy.context.view_layer.objects.active=fox;bpy.ops.object.join();rig.data.pose_position='POSE';bpy.context.view_layer.update()
print('LOD standard face count',len(fox.data.polygons),'triangles',sum(len(p.vertices)-2 for p in fox.data.polygons),'bones',len(rig.data.bones),'actions',[(a.name,a.frame_range[:]) for a in bpy.data.actions]);
bpy.ops.wm.save_as_mainfile(filepath=str(P/'frontier-fox.blend'));bpy.ops.export_scene.gltf(filepath=str(P.parent/'frontier-fox.glb'),export_format='GLB',export_animations=True,export_animation_mode='NLA_TRACKS')
# Studio still in Blender (not engine evidence).
scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
print('bounds',[(o.name,tuple(o.dimensions)) for o in [fox,rig]])
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.05)); ground=bpy.context.object;gm=bpy.data.materials.new('Slate olive'); gm.diffuse_color=(.105,.135,.09,1);ground.data.materials.append(gm)
def aim(obj,target):obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
# Rig conversion changes world bounds; use mesh evaluated world bounding box.
bb=[fox.matrix_world@Vector(c) for c in fox.bound_box];center=sum(bb,Vector())/8;dim=max(max(v[i] for v in bb)-min(v[i] for v in bb) for i in range(3)); print('world center',center,'dim',dim)
# auto-frame model based on bound size and set ground at soles
ground.location.z=min(v.z for v in bb)-.01; ground.scale=(dim,dim,dim)
bpy.ops.object.camera_add(location=center+Vector((2.6,-3.0,1.0))*dim);cam=bpy.context.object;aim(cam,center);cam.data.type='ORTHO';cam.data.ortho_scale=dim*1.35;scene.camera=cam
for name,loc,power,size,col in [('Key',(2,-3,4),1000,3,(1,.83,.64)),('Fill',(-3,-1,2),550,4,(.55,.72,1)),('Rim',(0,3,4),1300,2,(1,.7,.35))]:
 bpy.ops.object.light_add(type='AREA',location=center+Vector(loc)*dim);l=bpy.context.object;l.name=name;l.data.energy=power*dim*dim;l.data.shape='DISK';l.data.size=size*dim;l.data.color=col;aim(l,center)
scene.world=bpy.data.worlds.new('World');scene.world.color=(.14,.14,.14);scene.render.engine='CYCLES';scene.cycles.use_denoising=False;scene.cycles.samples=24;scene.render.resolution_x=1000;scene.render.resolution_y=750;scene.render.resolution_percentage=100;scene.render.filepath=str(P.parent/'frontier-fox-preview.png');bpy.ops.render.render(write_still=True)
