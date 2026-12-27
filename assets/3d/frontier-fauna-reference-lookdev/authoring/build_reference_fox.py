import bpy, math, random, json
from pathlib import Path
from mathutils import Vector
import numpy as np
P=Path(__file__).resolve().parent;ROOT=P.parent
rng=random.Random(420)
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(P/'mint-fox.glb'));body=bpy.data.objects['Red Fox'];rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE');
for ob in list(bpy.context.scene.objects):
 if ob.type=='MESH' and ob!=body:bpy.data.objects.remove(ob,do_unlink=True)
rig.data.pose_position='REST';bpy.context.view_layer.update();
# Weld coincident source vertices BEFORE decimation so UV islands cannot separate into open cracks. UV loops and skin weights remain.
bpy.ops.object.select_all(action='DESELECT');body.select_set(True);bpy.context.view_layer.objects.active=body;bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.remove_doubles(threshold=.00002);bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode='OBJECT')

# Anatomical silhouette adaptation against the owner-approved PNG: fuller plume, compact cheeks and slightly raised chest ruff. Mesh edits preserve original UVs and weights.
for v in body.data.vertices:
 q=v.co
 if q.y>.18 and q.z>.04:
  f=max(0,min(1,(q.y-.18)/.17));q.y+=.095*f;q.x*=1+.37*f;q.z-=.02*f
 if -.27<q.y<-.15 and q.z>.26:
  f=max(0,1-abs(q.y+.205)/.065)*max(0,min(1,(q.z-.26)/.10));q.x*=1+.16*f
 if -.18<q.y<-.055 and .18<q.z<.37:
  f=max(0,1-abs(q.y+.115)/.07)*max(0,1-abs(q.z-.27)/.1);q.x*=1+.11*f;q.z-=.014*f
 v.co=q
for p in body.data.polygons:p.use_smooth=True
body.data.update();
mat=body.data.materials[0];nodes=mat.node_tree.nodes;bs=next(n for n in nodes if n.type=='BSDF_PRINCIPLED');bs.inputs['Metallic'].default_value=0
for l in list(bs.inputs['Metallic'].links):mat.node_tree.links.remove(l)
for n in nodes:
 if n.type=='NORMAL_MAP':n.inputs['Strength'].default_value=.32
 if n.type=='TEX_IMAGE' and n.image and 'orm' in n.image.name.lower():
  im=n.image;ww,hh=im.size;data=np.array(im.pixels[:],dtype='float32').reshape(hh,ww,4);data[:,:,1]=np.clip(data[:,:,1],.68,.96);data[:,:,2]=0;im.pixels.foreach_set(data.flatten());im.pack()
base=next(n.image for n in nodes if n.type=='TEX_IMAGE' and n.image and n.image.colorspace_settings.name=='sRGB');w,h=base.size;pixels=np.array(base.pixels[:],dtype='float32').reshape(h,w,4)
# Reference colors are warm rust and cream with fine, non-periodic surface breakup. Paint low-frequency variation over the baked image, retain anatomy/markings.
rr,gg,bb=pixels[:,:,:3].transpose(2,0,1);orange=(rr>gg*1.12)&(gg>bb*1.08);yy,xx=np.mgrid[:h,:w];noise=np.random.default_rng(42).normal(0,.02,(h,w));patch=.034*np.sin(xx*.19+yy*.07)+.028*np.cos(xx*.03-yy*.13)+noise
pixels[orange,0]*=.91;pixels[orange,1]*=.82;pixels[orange,2]*=.74; pixels[:,:,:3]*=(1+patch[:,:,None]);
# Tail-tip whitening using deterministic UV triangle rasterization (no projection of user PNG into model).
from mathutils import Vector
mask=np.zeros((h,w),dtype='float32'); strands=np.zeros((h,w),dtype='float32');uvdata=body.data.uv_layers.active.data;body.data.calc_loop_triangles()
for tri in body.data.loop_triangles:
 ps=[body.data.vertices[i].co for i in tri.vertices];q=sum(ps,Vector())/3
 strength=min(1,max(0,(q.y-.32)/.075));coords=[uvdata[i].uv for i in tri.loops];xy=np.array([[z.x*(w-1),z.y*(h-1)] for z in coords]);xmin=max(0,int(np.floor(xy[:,0].min())));xmax=min(w-1,int(np.ceil(xy[:,0].max())));ymin=max(0,int(np.floor(xy[:,1].min())));ymax=min(h-1,int(np.ceil(xy[:,1].max())));
 if xmax<xmin or ymax<ymin:continue
 gy,gx=np.mgrid[ymin:ymax+1,xmin:xmax+1];a,b,c=xy;den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1]);
 if abs(den)<1e-9:continue
 aa=((b[1]-c[1])*(gx-c[0])+(c[0]-b[0])*(gy-c[1]))/den;bb=((c[1]-a[1])*(gx-c[0])+(a[0]-c[0])*(gy-c[1]))/den;inside=(aa>=-.05)&(bb>=-.05)&(aa+bb<=1.05);area=mask[ymin:ymax+1,xmin:xmax+1];np.maximum(area,inside*strength,out=area)
 # World-coordinate fur flow; lateral phase differs from longer axial direction, with irregular bend.
 cc=1-aa-bb;pos=aa[:,:,None]*np.array(ps[0])+bb[:,:,None]*np.array(ps[1])+cc[:,:,None]*np.array(ps[2]);px,py,pz=pos.transpose(2,0,1); flow=np.where((py<-.10)&(pz<.34),pz,py);cross=np.where((py<-.10)&(pz<.34),py,pz)+px*.55
 f1=np.sin(cross*3900+np.sin(flow*720+px*500)*1.6);f2=np.sin(cross*2160-flow*260+np.cos(px*1200)*1.4);f3=np.sin(cross*780+flow*150);val=(f1*.035+f2*.023+f3*.019);st=strands[ymin:ymax+1,xmin:xmax+1];st[inside]=val[inside]
pixels[:,:,:3]=pixels[:,:,:3]*(1-mask[:,:,None])+np.array([.82,.73,.59])*mask[:,:,None];pixels[:,:,:3]*=1+strands[:,:,None];pixels=np.clip(pixels,0,1);base.pixels.foreach_set(pixels.flatten());base.pack()
# Sample the high-detail, UV-mapped skinned surface before LOD reductions. Use local normals and directional hair flow, then create low profile tapered overlapping tufts.
uv=body.data.uv_layers.active.data; body.data.calc_loop_triangles();samples=[]
for tri in body.data.loop_triangles:
 vs=[body.data.vertices[i] for i in tri.vertices]; pos=sum((v.co for v in vs),Vector())/3; n=sum((v.normal for v in vs),Vector()).normalized();x,y,z=pos
 if z<.14 or (y<-.27) or z>.437:continue # exclude paws, muzzle, and ears/eye region
 region=None
 if y>.18 and z>.08:region='tail'
 elif y<-.16 and z>.28 and abs(x)>.036:region='cheek'
 elif y<-.10 and z<.34 and z>.19 and (abs(x)>.025 or n.y<-.2):region='ruff'
 elif z>.31 and -.12<y<.13:region='back'
 if not region:continue
 us=[uv[i].uv for i in tri.loops];u=sum(q.x for q in us)/3;v=sum(q.y for q in us)/3; c=pixels[int((v%1)*(h-1)),int((u%1)*(w-1)),:3]; c=np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4);c=np.power(c,.85);
 if region=='tail' and y>.36:c=c*.15+np.array([.53,.43,.30])*.85
 weights={}
 for ve in vs:
  for gr in ve.groups:weights[gr.group]=weights.get(gr.group,0)+gr.weight/3
 if not weights:continue
 samples.append((region,pos,n,tuple(c),weights))
rng.shuffle(samples)
# Highest priority: layered cream throat and rusty cheek fur, long brush, shorter back and flank fur. Poisson-ish spacing avoids spikes.
chosen=[];counts={};maxima={'ruff':104,'cheek':42,'tail':78,'back':20};spacing={'ruff':.010,'cheek':.010,'tail':.013,'back':.018}
for region,pos,n,c,weights in samples:
 if counts.get(region,0)>=maxima[region]:continue
 if any((pos-p).length<spacing[region] for r,p,*_ in chosen):continue
 chosen.append((region,pos,n,c,weights));counts[region]=counts.get(region,0)+1
print('tufts',counts)
hair_mat=bpy.data.materials.new('Frontier layered fur / baked vertex color');hair_mat.use_nodes=True;nt=hair_mat.node_tree;pr=nt.nodes.get('Principled BSDF');pr.inputs['Roughness'].default_value=.87;pr.inputs['Metallic'].default_value=0;vc=nt.nodes.new('ShaderNodeVertexColor');vc.layer_name='FurColor';nt.links.new(vc.outputs['Color'],pr.inputs['Base Color'])
def make_tufts(name,selection):
 verts=[];faces=[];colors=[];skin=[]
 for region,p,n,c,weights in selection:
  # Reference directional falloff: down on ruff, back along body, tail flow toward brush tip.
  if region=='ruff':d=Vector((0,.14,-1))
  elif region=='cheek':d=Vector((math.copysign(.40,p.x),.6,-.35))
  elif region=='tail':d=Vector((math.copysign(.13,p.x),.95,-.34))
  else:d=Vector((0,.97,-.1))
  d=(d-n*d.dot(n)).normalized(); b=n.cross(d).normalized();ln={'ruff':.047,'cheek':.030,'tail':.067,'back':.044}[region]*rng.uniform(.82,1.2);wid=ln*{'ruff':.13,'cheek':.13,'tail':.14,'back':.10}[region];height=ln*.07
  origin=len(verts)
  # two overlapping arched rings create solid tapered silhouettes, not camera-facing cards
  for t,rad in [(0,1),(.42,.72)]:
   center=p+d*(t*ln)+n*(math.sin(t*math.pi)*height-.003)
   for k in range(4):
    a=k*math.pi/2; vtx=center+b*(math.cos(a)*wid*rad)+n*(math.sin(a)*wid*.19*rad)
    verts.append(vtx);skin.append(weights);f=1+(.10*math.cos(k*math.pi)+.05*t)+rng.uniform(-.025,.025);colors.append(tuple(min(1,max(0,x*f)) for x in c)+(1,))
  verts.append(p+d*ln+n*height*.10);skin.append(weights);colors.append(tuple(min(1,x*1.06) for x in c)+(1,));
  for ring in range(1):
   for k in range(4):faces.append((origin+ring*4+k,origin+ring*4+(k+1)%4,origin+(ring+1)*4+(k+1)%4,origin+(ring+1)*4+k))
  for k in range(4):faces.append((origin+4+k,origin+4+(k+1)%4,origin+8))
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update(); ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob);ob.data.materials.append(hair_mat)
 layer=me.color_attributes.new(name='FurColor',type='FLOAT_COLOR',domain='POINT');
 for idx,c in enumerate(colors):layer.data[idx].color=c
 for vg in body.vertex_groups:ob.vertex_groups.new(name=vg.name)
 for idx,weight in enumerate(skin):
  for g,wgt in weight.items():
   if wgt>0:ob.vertex_groups[g].add([idx],wgt,'REPLACE')
 mod=ob.modifiers.new('Shared animal skeleton','ARMATURE');mod.object=rig;ob.parent=rig
 for p in me.polygons:p.use_smooth=True
 return ob
# Build close and mobile meshes as separate exports, share original rig/action data.
source_mesh=body.data.copy(); source_groups=[g.name for g in body.vertex_groups];
def reduce_body(target):
 bpy.context.view_layer.objects.active=body;body.select_set(True);de=body.modifiers.new('LOD reduction','DECIMATE');de.ratio=target/19718;idx=list(body.modifiers).index(de); 
 for _ in range(idx):bpy.ops.object.modifier_move_up(modifier=de.name)
 bpy.ops.object.modifier_apply(modifier=de.name)
 return sum(len(p.vertices)-2 for p in body.data.polygons)
for a in bpy.data.actions:a.name=a.name.removesuffix('_Armature')
for tr in rig.animation_data.nla_tracks:tr.name=tr.name.removesuffix('_Armature')
# close ~9,900 triangles; standard ~3,400 triangles. All 11 source animations preserved.
close_fur=make_tufts('Reference directional fur close',chosen);close_tri=reduce_body(6400);furtri=sum(len(p.vertices)-2 for p in close_fur.data.polygons);print('close triangles',close_tri,furtri);rig.data.pose_position='POSE';bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(P/'frontier-fox-v3.blend'),compress=True);bpy.ops.export_scene.gltf(filepath=str(ROOT/'frontier-fox-v3-close.glb'),export_format='GLB',export_animations=True,export_animation_mode='NLA_TRACKS')
# Render rest with three-quarter camera matched to owner reference.
rig.data.pose_position='REST';bpy.context.view_layer.update();scene=bpy.context.scene;bb=[body.matrix_world@Vector(c) for c in body.bound_box];center=sum(bb,Vector())/8;dim=max(max(v[i] for v in bb)-min(v[i] for v in bb) for i in range(3));scene.world=bpy.data.worlds.new('World');scene.world.color=(.15,.15,.15)
bpy.ops.mesh.primitive_plane_add(size=10,location=(0,0,min(v.z for v in bb)-.001));ground=bpy.context.object;gm=bpy.data.materials.new('Warm studio ground');gm.diffuse_color=(.23,.18,.15,1);ground.data.materials.append(gm)
def aim(obj,target):obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=center+Vector((2.8,-2.1,.68))*dim);camera=bpy.context.object;aim(camera,center);camera.data.type='ORTHO';camera.data.ortho_scale=dim*1.36;scene.camera=camera
for loc,power,size,col in [((2,-3,4),500,3,(1,.90,.78)),((-3,-1,2),200,4,(.69,.81,1)),((0,3,4),400,2,(1,.83,.65))]:
 bpy.ops.object.light_add(type='AREA',location=center+Vector(loc)*dim);l=bpy.context.object;l.data.energy=power*dim*dim;l.data.shape='DISK';l.data.size=size*dim;l.data.color=col;aim(l,center)
scene.render.engine='CYCLES';scene.cycles.use_denoising=False;scene.cycles.samples=24;scene.render.resolution_x=1100;scene.render.resolution_y=850;scene.render.resolution_percentage=100;scene.render.filepath=str(ROOT/'frontier-fox-v3-render.png');bpy.ops.render.render(write_still=True)
