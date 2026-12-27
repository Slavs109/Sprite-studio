import bpy, math, numpy as np
from mathutils import Vector
from math import sin,cos,pi
bpy.ops.wm.read_factory_settings(use_empty=True)
V=[];F={};G='';UV=[] 
for s in open('base.obj'):
 q=s.split()
 if not q:continue
 if q[0]=='v': V.append(tuple(map(float,q[1:4])))
 if q[0]=='g':G=q[1]
 if q[0]=='f': F.setdefault(G,[]).append([int(x.split('/')[0])-1 for x in q[1:]])
A=np.array(V)
# Original anatomical crown/chin landmark: hair excluded; chin estimated from frontal body contour.
CHIN=6.10; TOP=8.4913; FLOOR=-8.1676
def tr(v):
 x,y,z=v; t=max(0,min(1,(y-5.82)/.38)); sx=1+0.8*t
 h=(y-FLOOR)*.85 if y<=CHIN else (CHIN-FLOOR)*.85+(y-CHIN)*1.90
 return (x*sx*.1,-z*sx*.1,h*.1)
def mat(name,c,rough=.65,metal=0):
 m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;return m
skin=mat('Warm complexion',(0.50,.30,.195),.58); tunic=mat('Indigo wool',(.055,.11,.13),.87); pants=mat('Ochre linen',(.20,.14,.08),.91); leather=mat('Oxblood boot leather',(.105,.046,.023),.54); trim=mat('Warm edging',(.25,.14,.045),.65); brass=mat('Patinated brass',(.42,.26,.075),.37,.66); hair=mat('Dark chestnut hair',(.075,.027,.012),.68); iris=mat('Green hazel iris',(.12,.16,.04),.36); black=mat('Pupil',(.006,.004,.003),.25); white=mat('Ivory sclera',(.72,.65,.55),.38)
for m,strength in [(tunic,.22),(leather,.10),(pants,.18),(hair,.12)]:
 n=m.node_tree.nodes; l=m.node_tree.links; p=n.get('Principled BSDF'); noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=120 if m!=hair else 45; noise.inputs['Detail'].default_value=3; bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=strength;bump.inputs['Distance'].default_value=.004;l.new(noise.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs['Normal'],p.inputs['Normal'])
def groupmesh(name,faces,materials,assign=None,warp=None):
 idx=sorted(set(i for f in faces for i in f));mp={i:j for j,i in enumerate(idx)}
 verts=[tr(V[i]) if warp is None else warp(V[i]) for i in idx]
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],[[mp[i] for i in f] for f in faces]);mesh.update();o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o)
 for m in materials:mesh.materials.append(m)
 for p,f in zip(mesh.polygons,faces):
  p.use_smooth=True
  if assign:p.material_index=assign(A[f].mean(0))
 return o
# Body is fully clothed below neckline; individual anatomical hands retained.
def am(c):
 x,y,z=c
 if y>5.83 or abs(x)>3.8 and y<3.1 and y>0.6:return 0
 if y<-5.0:return 3
 if y<.6:return 2
 return 1
body=groupmesh('MakeHuman anatomical base, garment-covered',F['body'],[skin,tunic,pants,leather],am)
# actual helper garments with silhouette and offset, omit sleeves distal of elbow. 
def garment(v):
 x,y,z=v; p=tr(v); return (p[0]*1.05,p[1]*1.10,p[2])
top=[f for f in F['helper-tights'] if (lambda c:c[1]>.0 and c[1]<5.8 and not(abs(c[0])>3.5))(A[f].mean(0))]
cloth=None
# Layered skirt shell: top portion of helper-skirt, cloth hem.
sk=[f for f in F['helper-skirt'] if A[f].mean(0)[1]>-1.65]
skirt=groupmesh('Split tunic skirt',sk,[tunic],warp=garment)
def ell(name,loc,scale,m):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,location=loc);o=bpy.context.object;o.name=name;o.scale=scale;o.data.materials.append(m)
 for p in o.data.polygons:p.use_smooth=True
 return o
# eyes from anatomical eye joints; aim sclera forward (-Y).
for side in ['l','r']:
 f=F['joint-'+side+'-eye']; ids=set(i for f0 in f for i in f0); center=tr(A[list(ids)].mean(0));r=.029
 ell(side+' sclera',(center[0],center[1]-.035,center[2]),(r,r,r),white)
 ell(side+' iris',(center[0],center[1]-.062,center[2]),(.012,.004,.013),iris)
 ell(side+' pupil',(center[0],center[1]-.066,center[2]),(.006,.002,.007),black)
# helper-hair scalp group: geometric scalp from helper topology, trim low face opening
# Continuous sculpted scalp cap; varied hairline and directional waves.
hv=[];faces=[];steps=64;rows=18
for j0 in range(rows+1):
 for i in range(steps):
  theta=2*pi*i/steps
  # forehead higher; temples and nape lower
  limit=1.62+.40*(.5+.5*sin(theta))
  phi=.015+(limit-.015)*j0/rows
  wave=.008*sin(11*theta+.9*sin(phi*3))*sin(phi)**2
  hv.append(((.207+wave)*sin(phi)*cos(theta),-.05+(.203+wave)*sin(phi)*sin(theta),1.475+(.207+wave)*cos(phi)))
for j0 in range(rows):
 for i in range(steps):
  a=j0*steps+i;b=j0*steps+(i+1)%steps;faces.append((a,b,b+steps,a+steps))
mesh=bpy.data.meshes.new('Layered scalp sweep');mesh.from_pydata(hv,[],faces);mesh.update();h=bpy.data.objects.new('Sculpted chestnut scalp',mesh);bpy.context.collection.objects.link(h);mesh.materials.append(hair)
for p in mesh.polygons:p.use_smooth=True
# Boots with broad toes and stiff soles rather than body-material feet.
for sgn in [-1,1]:
 cx=sgn*.167
 ell('Leather toe box',(cx,-.11,.055),(.075,.157,.054),leather)
 ell('Heel',(cx,.02,.046),(.071,.067,.045),leather)
 ell('Boot upper',(cx,-.015,.16),(.071,.073,.14),leather)
# Cord belt and brass buckle, calibrated on original body waist ring.
def torus(name,z,major,minor,sy,m):
 bpy.ops.mesh.primitive_torus_add(major_segments=40,minor_segments=8,location=(0,-.008,z),major_radius=major,minor_radius=minor);o=bpy.context.object;o.name=name;o.scale.y=sy;o.data.materials.append(m);return o
belt=torus('Leather waist cord',tr((0,1.13,0))[2],.205,.018,.69,leather)
ell('Buckle',(0,-.15,tr((0,1.13,0))[2]),(.045,.014,.032),brass)
# Rig using anatomical joint centers; nearest bone weighting (retarget candidate only).
def j(n):
 fs=F['joint-'+n];ids=set(i for f in fs for i in f);return Vector(tr(A[list(ids)].mean(0)))
arm=bpy.data.armatures.new('Anatomical retarget skeleton');rig=bpy.data.objects.new('Frontier rig',arm);bpy.context.collection.objects.link(rig);bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
def bone(n,h,t,pa=None):
 b=arm.edit_bones.new(n);b.head=h;b.tail=t
 if pa:b.parent=arm.edit_bones[pa]
 return b
bone('pelvis',j('pelvis'),j('spine-2'));bone('spine',j('spine-2'),j('neck'),'pelvis');bone('neck',j('neck'),j('head'),'spine');bone('head',j('head'),Vector(tr((0,TOP,0))),'neck')
for s in ['l','r']:
 bone(s+'_upperarm',j(s+'-shoulder'),j(s+'-elbow'),'spine');bone(s+'_forearm',j(s+'-elbow'),j(s+'-hand'),s+'_upperarm');bone(s+'_hand',j(s+'-hand'),j(s+'-finger-3-2'),s+'_forearm');bone(s+'_thigh',j(s+'-upper-leg'),j(s+'-knee'),'pelvis');bone(s+'_shin',j(s+'-knee'),j(s+'-ankle'),s+'_thigh');bone(s+'_foot',j(s+'-ankle'),j(s+'-foot-2'),s+'_shin')
bpy.ops.object.mode_set(mode='OBJECT')
def distance(p,a,b):
 d=b-a;t=max(0,min(1,(p-a).dot(d)/d.length_squared));return (p-a-d*t).length
for o in [x for x in bpy.context.scene.objects if x.type=='MESH']:
 # apply scale and world location before weighting
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
 groups={b.name:o.vertex_groups.new(name=b.name) for b in arm.bones}
 for v in o.data.vertices:
  ranks=sorted((distance(v.co,b.head_local,b.tail_local),b.name) for b in arm.bones)[:2]; ws=[1/(.015+d)**3 for d,_ in ranks]; total=sum(ws)
  for (d,n),w in zip(ranks,ws):groups[n].add([v.index],w/total,'REPLACE')
 o.parent=rig;mod=o.modifiers.new('Anatomical skin deformation','ARMATURE');mod.object=rig
# studio portrait sample. Save export before studio light/ground.
bpy.ops.wm.save_as_mainfile(filepath='frontier-alt.blend')
bpy.ops.export_scene.gltf(filepath='frontier-alt.glb',export_format='GLB')
bpy.ops.mesh.primitive_plane_add(size=200);fl=bpy.context.object;fl.data.materials.append(mat('Studio ground',(.14,.18,.16),.97))
def lamp(loc,power,size,color):
 bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.data.color=color;o.rotation_euler=(Vector((0,0,.9))-o.location).to_track_quat('-Z','Y').to_euler()
lamp((-3,-4,5),650,4,(1,.79,.55));lamp((3,-2,3),450,3,(.6,.78,1));lamp((0,3,4),850,3,(1,.78,.55))
bpy.ops.object.camera_add(location=(2.6,-5,2.4));cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,.86))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=2.15;bpy.context.scene.camera=cam
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=20;sc.cycles.use_denoising=False;sc.render.resolution_x=700;sc.render.resolution_y=800;sc.render.resolution_percentage=100;sc.world=bpy.data.worlds.new('World');sc.world.color=(.16,.18,.2);sc.render.filepath='frontier-alt.png';bpy.ops.render.render(write_still=True)
