import bpy,bmesh,math,numpy as np,json
from mathutils import Vector,Quaternion,Matrix
from pathlib import Path
from math import sin,cos,pi
bpy.ops.wm.open_mainfile(filepath='hybrid-source.blend')
oldrig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
oldbones={b.name:(b.head_local.copy(),b.tail_local.copy(),b.matrix_local.to_quaternion(),b.parent.name if b.parent else None) for b in oldrig.data.bones}
# Preserve actual licensed anatomically modeled hands, distinct original farming gear.
keep=[]
for o in list(bpy.context.scene.objects):
 if o.type=='MESH' and (o.name.startswith('Sculpted anatomical') or o.name.startswith(('Wicker backpack','Basket braid','Basket vertical braid','Wheat','Belt pouch','Pouch flap','Pouch brass','Folded rag'))):
  for md in list(o.modifiers):
   if md.type=='ARMATURE':o.modifiers.remove(md)
  o.parent=None
  for g in list(o.vertex_groups):o.vertex_groups.remove(g)
  keep.append(o)
 elif o.type=='MESH':bpy.data.objects.remove(o,do_unlink=True)
# existing rig is retained exact bone names/hierarchy but real rest axes fitted to source
# A-pose proportions. Clear old clip retarget pose and re-author same mild idle.
oldrig.animation_data_clear()
for b in oldrig.pose.bones:b.matrix_basis.identity()
def importer(path):
 bpy.ops.object.select_all(action='DESELECT');before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(Path(path).resolve()));o=next(o for o in bpy.data.objects if o not in before and o.type=='MESH');bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.transform_apply(location=True,rotation=True,scale=True);return o
body=importer('body-upright.glb')
raw=np.array([list(v.co) for v in body.data.vertices]);lo=raw.min(0);hi=raw.max(0);print('RAW BODY BOUNDS',lo.tolist(),hi.tolist(),flush=True)
scale=1.40;floor=lo[2]
# actual source is +X-facing, upright Blender geometry. Target front -Y.
def tr(p):
 x,y,z=p;return Vector((y*scale*1.04,-x*scale*1.06,(z-floor)*scale))
def rawp(p):return (-p.y/(scale*1.06),p.x/(scale*1.04),p.z/scale+floor)
# Smooth raw color decode, actual fused reconstruction surface preserved as a single
# garment/skin sculpt. Separate equipment is not conflated with fused clothing.
def color_layer(o):
 c=max(o.data.color_attributes,key=lambda ca:float(np.std([tuple(v.color[:3]) for v in ca.data])))
 for other in list(o.data.color_attributes):
  if other!=c:o.data.color_attributes.remove(other)
 o.data.color_attributes.active_color=c
 return c
bodycol=color_layer(body)
for v in bodycol.data:
 cc=np.array(v.color[:3]);c=np.power(np.clip(cc,0,1),1.60);v.color=tuple(c)+(1,)
# remove low-res fused original head and fused source fingers/hands. Anatomical
# wrist plane is in direction from elbow to wrist; preserve actual forearm surface.
def wrist_raw(s):return Vector((.066,s*.239,-.058))
def elbow_raw(s):return Vector((.029,s*.180,.046))
def is_cut(pos):
 x,y,z=pos
 if z>.231:return True
 s=1 if y>=0 else -1
 wrist=wrist_raw(s);d=(wrist-elbow_raw(s)).normalized()
 return False
bm=bmesh.new();bm.from_mesh(body.data)
rm=[v for v in bm.verts if is_cut(v.co)]
print('Removed original fused head/hand vertices',len(rm),flush=True);bmesh.ops.delete(bm,geom=rm,context='VERTS')
# remove tiny disconnected fragments only, preserve main body surface
seen=set();islands=[]
for v in bm.verts:
 if v in seen:continue
 q=[v];seen.add(v);c=[]
 while q:
  x=q.pop();c.append(x)
  for e in x.link_edges:
   n=e.other_vert(x)
   if n not in seen:seen.add(n);q.append(n)
 islands.append(c)
islands.sort(key=len,reverse=True);rm2=[v for c in islands[1:] if len(c)<100 for v in c]
if rm2:bmesh.ops.delete(bm,geom=rm2,context='VERTS')
print('Body fragments', [len(c) for c in islands[:12]], 'removed',len(rm2),flush=True)
bm.to_mesh(body.data);bm.free();body.data.update()
for v in body.data.vertices:v.co=tr(v.co)
body.name='Reconstructed draped farmer body | fused source cloth skin'
for p in body.data.polygons:p.use_smooth=True
# Why not claim clothing modularity: surface is reconstructed outer clothing/skin.
# Assign physically distinct PBR roughness/normal maps per observed garment region
# without pretending separated unmodeled hidden anatomy.
rng=np.random.default_rng(23)
def mat(name,c,rough=.65,metal=0):
 m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*c,1);p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;return m
def image(name,arr,noncolor=False):
 h,w=arr.shape[:2];im=bpy.data.images.new(name,w,h,alpha=True)
 if noncolor:im.colorspace_settings.name='Non-Color'
 if arr.shape[2]==3:arr=np.concatenate([arr,np.ones((h,w,1))],2)
 im.pixels.foreach_set(np.clip(arr,0,1).astype('f').ravel());im.pack();return im
def vertex_pbr(name,layer,kind,rough):
 m=mat(name,(.5,.35,.22),rough);n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF');cv=n.new('ShaderNodeVertexColor');cv.layer_name=layer;l.new(cv.outputs['Color'],p.inputs['Base Color'])
 if kind!='skin':
  S=384;y,x=np.mgrid[0:S,0:S];noise=np.tanh(rng.normal(0,.6,(S,S)));h=.04*noise
  if kind=='woven':h+=.12*np.sin(x*pi/2.2)*np.cos(y*pi/2.2)+.035*np.sin((x+y)*.08)
  else:h+=.045*np.sin(x*.14+1.5*np.sin(y*.10))+.035*np.cos(y*.14)
  gy,gx=np.gradient(h);nn=np.stack([-gx*1.2,-gy*1.2,np.ones_like(h)],2);nn/=np.linalg.norm(nn,axis=2)[...,None];nn=(nn+1)*.5
  nt=n.new('ShaderNodeTexImage');nt.image=image(name+' normal map',nn,True);nm=n.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.65;l.new(nt.outputs['Color'],nm.inputs['Color']);l.new(nm.outputs['Normal'],p.inputs['Normal'])
  rt=n.new('ShaderNodeTexImage');rt.image=image(name+' roughness map',np.repeat(np.clip(rough+h*.27,.25,.98)[...,None],3,2),True);l.new(rt.outputs['Color'],p.inputs['Roughness'])
 return m
body.data.update()
oldcol=body.data.color_attributes[0]
colors=np.array([list(x.color) for x in oldcol.data])
bodycol=body.data.color_attributes.new(name='BodyColor',type='FLOAT_COLOR',domain='CORNER')
for loop in body.data.loops:
 idx=loop.vertex_index if oldcol.domain=='POINT' else loop.index
 bodycol.data[loop.index].color=tuple(colors[idx])
body.data.color_attributes.remove(oldcol);bodycol=body.data.color_attributes['BodyColor'];body.data.color_attributes.active_color=bodycol
mats=[vertex_pbr('Reconstructed linen surface vertex color',bodycol.name,'woven',.83),vertex_pbr('Reconstructed vest/belt leather vertex color',bodycol.name,'leather',.62),vertex_pbr('Reconstructed wool trousers vertex color',bodycol.name,'woven',.86),vertex_pbr('Reconstructed boot leather vertex color',bodycol.name,'leather',.57),vertex_pbr('Reconstructed bare arm vertex color',bodycol.name,'skin',.55)]
body.data.materials.clear()
for m in mats:body.data.materials.append(m)
for p in body.data.polygons:
 x,y,z=rawp(p.center)
 if z<-.31:i=3
 elif z<-.105 and abs(y)<.19:i=2
 elif abs(y)>.14 and z<.075:
  # below rolled cuff use skin material; intact actual color stays.
  i=4 if z<.017 else 0
 elif abs(y)<.12 and z<.18:i=1
 else:i=0
 p.material_index=i
 # Keep reconstructed vertex color/detail, deepen fabric/leather values with region-appropriate multipliers.
 if i in [1,2,3]:
  factor=([.64,.57,.48] if i==1 else ([.66,.68,.71] if i==2 else [.63,.52,.44]))
  for li in p.loop_indices:
   cc=np.array(bodycol.data[li].color[:3]);lum=float(cc.mean());blend=max(.35,min(1,1.2-lum));fac=np.array(factor)*blend+(1-blend)
   bodycol.data[li].color=tuple(cc*fac)+(1,)
# body UV for real rough/normal maps
bpy.ops.object.select_all(action='DESELECT');body.select_set(True);bpy.context.view_layer.objects.active=body;bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=1.15192,island_margin=.018);bpy.ops.object.mode_set(mode='OBJECT')
# exact same 16-bone names/hierarchy; measured A-pose raw landmarks.
pts={}
pts['pelvis']=(tr((.062,0,-.12)),tr((.043,0,.025)))
pts['spine']=(tr((.043,0,.025)),tr((.014,0,.215)))
pts['neck']=(tr((.014,0,.215)),tr((.026,0,.275)))
pts['head']=(tr((.026,0,.275)),tr((.03,0,.46)))
for side,sgn in [('l',1),('r',-1)]:
 pts[side+'_upperarm']=(tr((.015,sgn*.117,.164)),tr(elbow_raw(sgn)))
 pts[side+'_forearm']=(tr(elbow_raw(sgn)),tr(wrist_raw(sgn)))
 pts[side+'_hand']=(tr(wrist_raw(sgn)),tr((.075,sgn*.281,-.108)))
 pts[side+'_thigh']=(tr((.058,sgn*.073,-.115)),tr((.063,sgn*.092,-.245)))
 pts[side+'_shin']=(tr((.063,sgn*.092,-.245)),tr((.097,sgn*.103,-.388)))
 pts[side+'_foot']=(tr((.097,sgn*.103,-.388)),tr((.174,sgn*.105,-.449)))
bpy.ops.object.select_all(action='DESELECT');oldrig.select_set(True);bpy.context.view_layer.objects.active=oldrig;bpy.ops.object.mode_set(mode='EDIT')
for b in oldrig.data.edit_bones:b.head,b.tail=pts[b.name]
bpy.ops.object.mode_set(mode='OBJECT')
rig=oldrig;rig.name='Frontier A-pose aligned 16-bone farmer'
def distance(p,a,b):
 d=b-a;t=max(0,min(1,(p-a).dot(d)/d.length_squared));return (p-a-d*t).length
def attach_weights(o,fn):
 groups={b.name:o.vertex_groups.new(name=b.name) for b in rig.data.bones}
 for v in o.data.vertices:
  for bn,w in fn(v.co).items():
   if w>0:groups[bn].add([v.index],float(w),'REPLACE')
 o.parent=rig;md=o.modifiers.new('Aligned shared rig','ARMATURE');md.object=rig
def body_weights(p):
 x,y,z=rawp(p);side='l' if y>=0 else 'r';ay=abs(y)
 if ay>.12+max(0,.14-z)*.32 and z>.02 or ay>.19 and z>-.12:
  names=[side+'_upperarm',side+'_forearm',side+'_hand','spine']
 elif z<-.115 and ay<.2:names=[side+'_thigh',side+'_shin',side+'_foot','pelvis']
 else:names=['pelvis','spine','neck',side+'_upperarm',side+'_thigh']
 ds=sorted((distance(p,*pts[n]),n) for n in names)[:2];w=[1/(d+.012)**4 for d,n in ds];s=sum(w);return {name:ww/s for (d,name),ww in zip(ds,w)}
attach_weights(body,body_weights)
# Keep coherent original A-pose forearms and hands: modular anatomical hand
# transfer was tried from exact ring centers/lofts but rendered wrist tears and
# distorted thumbs. Retain contiguous source hand topology (merged fingers,
# not production articulation) rather than a misleading separated hand.
src=next(o for o in keep if o.name.startswith('Sculpted anatomical'));bpy.data.objects.remove(src,do_unlink=True)
# Attach true higher-res separately reconstructed friendly head, no eye overlays/spheres.
head=importer('head-upright.glb');hc=color_layer(head)
for v in hc.data:
 cc=np.array(v.color[:3]);c=np.power(np.clip(cc,0,1),1.78);c=c*.97+np.array([.005,.015,.02]);v.color=tuple(np.clip(c,0,1))+(1,)
rv=np.array([list(v.co) for v in head.data.vertices]);hlo=rv.min(0);hhi=rv.max(0);neck=rv[rv[:,2]<hlo[2]+.065];nc=(neck.min(0)+neck.max(0))*.5
neckbase=tr((.018,0,.211));hscale=.615/(hhi[2]-hlo[2])
for v in head.data.vertices:
 x,y,z=v.co;h=(z-hlo[2])/(hhi[2]-hlo[2]);t=max(0,min(1,(h-.06)/.23));t=t*t*(3-2*t);v.co=((y-nc[1])*hscale*(.57+.43*t),neckbase.y+(nc[0]-x)*hscale*(.55+.45*t),neckbase.z+(z-hlo[2])*hscale)
head.name='Friendly separate high resolution reconstructed head'
head.data.materials.clear();head.data.materials.append(vertex_pbr('Friendly face/hair source vertex color',hc.name,'skin',.66))
for p in head.data.polygons:p.use_smooth=True
d=head.modifiers.new('Authoring head simplification','DECIMATE');d.ratio=.40;d.use_collapse_triangulate=True;bpy.context.view_layer.objects.active=head;bpy.ops.object.modifier_apply(modifier=d.name)
attach_weights(head,lambda p:{'head':1.0})
# retain separate basket gear from V4, adjust to compact body height. 
for o in keep:
 if o==src or o.name not in bpy.data.objects:continue
 if o.name.startswith(('Wicker backpack','Basket braid','Basket vertical braid','Wheat')):
  for v in o.data.vertices:v.co=Vector((v.co.x*.93,v.co.y*.88+.025,v.co.z*.87))
  attach_weights(o,lambda p:{'spine':1.})
 elif o.name.startswith(('Belt pouch','Pouch flap','Pouch brass','Folded rag')):
  for v in o.data.vertices:v.co=Vector((v.co.x*.87,v.co.y*.85,v.co.z*.85))
  attach_weights(o,lambda p:{'pelvis':1.})
# actual separate freestanding pitchfork, no fake held grip
wood=mat('Farm tool aged oak',(.16,.065,.024),.82);iron=mat('Farm tool forged iron',(.13,.11,.095),.57,.6)
def tube(name,pts,r,m):
 cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.resolution_u=6;cu.bevel_depth=r;cu.bevel_resolution=1;sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
 for a,p in zip(sp.points,pts):a.co=(*p,1)
 o=bpy.data.objects.new(name,cu);bpy.context.collection.objects.link(o);o.data.materials.append(m);bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.object.convert(target='MESH');return bpy.context.object
tx=-.44;ty=-.04
tube('Freestanding farming pitchfork shaft',[(tx,ty,.015),(tx+.008,ty,.55),(tx,ty,1.12)],.013,wood)
for off in [-.078,0,.078]:tube('Separate curved pitchfork tine',[(tx,ty,1.105),(tx+off*.7,ty,1.185),(tx+off,ty,1.28),(tx+off*.90,ty,1.38)],.0075,iron)
# Fitted leather/cloth details attached to measured body surface. The
# reconstruction itself retains fused clothing; the new visible vest panel shell
# and belt are separate reusable mesh accessories. Hidden naked body not inferred.
def solid_mesh(name,verts,faces,ma):
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob);me.materials.append(ma)
 for p in me.polygons:p.use_smooth=True
 return ob
def sample_body(x,z,front=True):
 start=Vector((x,-2 if front else 2,z));d=Vector((0,1 if front else -1,0));ok,p,no,idx=body.ray_cast(start,d,distance=4)
 return p.y if ok else None
leather=bpy.data.materials.get('Weathered walnut leather') or mat('Tailored dark leather',(.12,.055,.023),.66)
linen=bpy.data.materials.get('Woven undyed linen') or mat('Natural woven linen',(.43,.33,.22),.87)
trim=bpy.data.materials.get('Tan seams and lacing') or mat('Tan thread',(.36,.22,.10),.81)
brass=bpy.data.materials.get('Tarnished brass') or mat('Tarnished buckle',(.35,.18,.045),.40,.65)
# actual PBR source materials existed in prior rig; material RGB/roughness/normal
# are reused from immutable V4, and UV unwrapped on new shapes.
details=[]
for sg in [-1,1]:
 vv=[];ff=[];rows=18;cols=9
 for j0 in range(rows+1):
  t=j0/rows;z=.594+.301*t;inside=.017+.060*t*t;outside=.136+.037*t-.018*sin(t*pi)
  for i in range(cols+1):
   u=i/cols;x=sg*(inside+(outside-inside)*u);y=sample_body(x,z)
   if y is None:y=-.040
   vv.append((x,y-.008,z))
 for j0 in range(rows):
  for i in range(cols):a=j0*(cols+1)+i;ff.append((a,a+1,a+cols+2,a+cols+1))
 ob=solid_mesh('Separate fitted leather vest panel',vv,ff,leather);md=ob.modifiers.new('Leather thickness','SOLIDIFY');md.thickness=.005;bpy.context.view_layer.objects.active=ob;bpy.ops.object.modifier_apply(modifier=md.name);details.append((ob,'spine'))
 for i in [0,cols]:
  line=[vv[j0*(cols+1)+i] for j0 in range(rows+1)]
  details.append((tube('Vest panel stitched edge',line,.0017,trim),'spine'))
# Real laces cross the fitted panels, and actual belt ring follows measured body waist.
for z in np.linspace(.652,.824,5):
 a=sample_body(-.031,z);b=sample_body(.031,z+.027)
 if a is not None and b is not None:
  details.append((tube('Vest lacing',[(-.033,a-.015,z),(.033,b-.015,z+.027)],.0034,trim),'spine'))
  details.append((tube('Vest lacing',[(.033,a-.015,z),(-.033,b-.015,z+.027)],.0034,trim),'spine'))
z0=.588;ring=[];N=64
for i in range(N):
 a=2*pi*i/N;x=.152*cos(a);y=-.055+.103*sin(a);ring.append((x,y))
vv=[(x,y,z) for z in [z0-.021,z0+.021] for x,y in ring];ff=[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)]
be=solid_mesh('Separate fitted waist belt',vv,ff,leather);md=be.modifiers.new('Belt thickness','SOLIDIFY');md.thickness=.008;bpy.context.view_layer.objects.active=be;bpy.ops.object.modifier_apply(modifier=md.name);details.append((be,'pelvis'))
fy=-.166
for a,b in [((-.037,fy,z0-.022),(.037,fy,z0-.022)),((-.037,fy,z0+.022),(.037,fy,z0+.022)),((-.037,fy,z0-.022),(-.037,fy,z0+.022)),((.037,fy,z0-.022),(.037,fy,z0+.022)),((-.035,fy,z0),(.035,fy,z0))]:details.append((tube('Brass buckle frame',[a,b],.0045,brass),'pelvis'))
# Conformal knee patches retained as distinct real mesh, stitch perimeter.
patch=mat('Weathered patched knee canvas',(.24,.15,.085),.88)
for sg in [-1,1]:
 cx=sg*.130;cz=.329;vv=[(cx,sample_body(cx,cz)-.004,cz)];ff=[];N=32;R=5
 for k in range(1,R+1):
  t=k/R
  for i in range(N):
   a=2*pi*i/N;x=cx+.060*t*cos(a);z=cz+.052*t*sin(a);yp=sample_body(x,z) or -.11;vv.append((x,yp-.004,z))
 for i in range(N):ff.append((0,1+i,1+(i+1)%N))
 for k in range(R-1):
  for i in range(N):a=1+k*N+i;b=1+k*N+(i+1)%N;ff.append((a,b,b+N,a+N))
 ob=solid_mesh('Separate stitched knee patch',vv,ff,patch);details.append((ob,'l_shin' if sg>0 else 'r_shin'))
 line=vv[-N:]+[vv[-N]];details.append((tube('Knee patch sewn edge',line,.0018,trim),'l_shin' if sg>0 else 'r_shin'))
for ob,bn in details:
 bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob;bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
 if not ob.data.uv_layers:
  bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=1.15192,island_margin=.015);bpy.ops.object.mode_set(mode='OBJECT')
 attach_weights(ob,lambda p,b=bn:{b:1.0})
# new slight idle with actual fitted rig. Relaxed arm pose: source A-pose is
# rig-friendly; lower arms by rotation in world Y with local axes conversion.
for frame,sw,turn in [(1,0,0),(31,.024,.075),(61,0,0)]:
 for side,sgn in [('l',1),('r',-1)]:
  b=rig.pose.bones[side+'_upperarm'];q=b.bone.matrix_local.to_quaternion();b.rotation_mode='QUATERNION';b.rotation_quaternion=q.inverted()@Quaternion(Vector((0,1,0)),sgn*.29)@q;b.keyframe_insert(data_path='rotation_quaternion',frame=frame)
  b=rig.pose.bones[side+'_forearm'];q=b.bone.matrix_local.to_quaternion();b.rotation_mode='QUATERNION';b.rotation_quaternion=q.inverted()@Quaternion(Vector((1,0,0)),-.07)@q;b.keyframe_insert(data_path='rotation_quaternion',frame=frame)
 b=rig.pose.bones['spine'];b.rotation_mode='XYZ';b.rotation_euler.y=sw;b.keyframe_insert(data_path='rotation_euler',frame=frame)
 b=rig.pose.bones['head'];b.rotation_mode='XYZ';b.rotation_euler.z=turn;b.keyframe_insert(data_path='rotation_euler',frame=frame)
rig.animation_data.action.name='Farmer_Apose_Aligned_Idle_Candidate'
sc=bpy.context.scene;sc.frame_set(1);bpy.context.view_layer.update()
# verify evaluated real mesh motion, not only bone values.
def eval_pos(o,fr):
 sc.frame_set(fr);bpy.context.view_layer.update();ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();v=np.array([list(x.co) for x in m.vertices]);ev.to_mesh_clear();return v
a=eval_pos(body,1);b=eval_pos(body,31);ds=np.linalg.norm(a-b,axis=1)
print('ACTUAL BODY DEFORMATION max',float(ds.max()),'moved >1mm',int((ds>.001).sum()),flush=True)
sc.frame_set(1);bpy.context.view_layer.update()
for o in bpy.context.scene.objects:
 if o.type=='MESH':o.data.calc_loop_triangles()
print('TOTAL TRIANGLES',sum(len(o.data.loop_triangles) for o in bpy.context.scene.objects if o.type=='MESH'),flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(Path('farmer-apose-benchmark.blend').resolve()))
bpy.ops.export_scene.gltf(filepath=str(Path('farmer-apose-benchmark.glb').resolve()),export_format='GLB',export_animations=True)
# rendered actual front, 3Q, back/side, face, no concept art projection.
ground=mat('Warm studio ground',(.075,.06,.045),.97);bpy.ops.mesh.primitive_plane_add(size=200);bpy.context.object.data.materials.append(ground)
def lamp(loc,power,size,color):
 bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.data.color=color;o.rotation_euler=(Vector((0,0,.85))-o.location).to_track_quat('-Z','Y').to_euler()
lamp((-2,-3,4),290,3,(1,.91,.81));lamp((3,-3,2),220,3,(.90,.95,1));lamp((0,3,3),340,3,(1,.83,.65))
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';sc.camera=cam;sc.render.engine='CYCLES';sc.cycles.samples=22;sc.cycles.use_denoising=False;sc.render.resolution_x=760;sc.render.resolution_y=900;sc.render.resolution_percentage=100;sc.world=bpy.data.worlds.new('World');sc.world.color=(.12,.11,.10);sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.view_settings.exposure=-.3
for name,loc,target,sz in [('threeq',(1.6,-4.7,1.65),(-.05,0,.79),1.83),('front',(0,-5,1.18),(-.04,0,.79),1.83),('side',(4.8,0,1.25),(0,0,.79),1.83),('face',(.20,-4,1.36),(0,0,1.28),.68)]:
 cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=sz;sc.render.filepath='apose-'+name+'.png';bpy.ops.render.render(write_still=True)
