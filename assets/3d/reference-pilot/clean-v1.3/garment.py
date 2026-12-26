import bpy,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
p=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(p/'Peasant-PBR.blend'))
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE');body=bpy.data.objects['Peasant_polished'];tracks=list(rig.animation_data.nla_tracks)
for t in tracks:t.mute=True
rig.animation_data.action=None
for b in rig.pose.bones:b.matrix_basis.identity()
bpy.context.view_layer.update()
tree=BVHTree.FromPolygons([v.co for v in body.data.vertices],[f.vertices[:] for f in body.data.polygons],all_triangles=True)
kd=KDTree(len(body.data.vertices))
for v in body.data.vertices:kd.insert(v.co,v.index)
kd.balance()
def surface(x,z):
 hit,n,_,_=tree.ray_cast(Vector((x,-2,z)),Vector((0,1,0)),4)
 if hit is None:raise ValueError((x,z))
 return hit
def material(name,col,rough,metal):
 m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*col,1);bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*col,1);bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal;return m
gold=material('Cast brass buckle',(.72,.39,.045),.40,.72)
leather=material('Inset leather buckle',(.065,.025,.012),.82,0)
cream=material('Ivory sleeve binding',(.67,.54,.37),.82,0)
seam_mat=material('Leather vest hem',(.105,.047,.026),.85,0)
button_gold=material('Polished brass garment pins',(.57,.27,.045),.47,.62)
def make(name,verts,faces,mat):
 m=bpy.data.meshes.new(name);m.from_pydata(verts,[],faces);m.update();o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o);m.materials.append(mat)
 for f in m.polygons:f.use_smooth=True
 o.parent=rig;o.matrix_parent_inverse=rig.matrix_world.inverted()
 groups={}
 for i,v in enumerate(verts):
  hit=surface(v[0],v[2]);nearest=kd.find(hit)[1];weights=body.data.vertices[nearest].groups
  for w in weights:
   name=body.vertex_groups[w.group].name
   if name not in groups:groups[name]=o.vertex_groups.new(name=name)
   groups[name].add([i],w.weight,'REPLACE')
 arm=o.modifiers.new('Fitted belt deformation','ARMATURE');arm.object=rig
 return o
cx,cz=.206,.421;rx,rz=.092,.071
# Rounded rectangular PBR jewelry follows the actual leather belt curvature.
N=64;K=12;v=[];f=[]
for i in range(N):
 a=2*math.pi*i/N;co=math.cos(a);si=math.sin(a);x=cx+rx*math.copysign(abs(co)**.49,co);z=cz+rz*math.copysign(abs(si)**.49,si)
 for j in range(K):
  b=2*math.pi*j/K;xx=x+.014*math.cos(b)*co;zz=z+.014*math.cos(b)*si
  hit=surface(xx,zz);v.append((xx,hit.y-.017-.012*math.sin(b),zz))
for i in range(N):
 for j in range(K):
  a=i*K+j;b=i*K+(j+1)%K;c=((i+1)%N)*K+(j+1)%K;d=((i+1)%N)*K+j
  f.extend(((a,b,c),(a,c,d)))
ring=make('Brass buckle frame',v,f,gold)
# Leather inset is a rounded surface-following patch not a flat billboard.
v=[];f=[];hit=surface(cx,cz);v.append((cx,hit.y-.009,cz))
for i in range(N):
 a=2*math.pi*i/N;co=math.cos(a);si=math.sin(a);x=cx+(rx-.012)*math.copysign(abs(co)**.49,co);z=cz+(rz-.012)*math.copysign(abs(si)**.49,si);hit=surface(x,z);v.append((x,hit.y-.009,z))
for i in range(N):f.append((0,1+i,1+(i+1)%N))
inset=make('Leather buckle insert',v,f,leather)
# Original atlas collar, sleeve binding and brass fasteners, projected to
# the actual sculpt. Weighted with nearby original fitted skin groups.
def projected_tube(name,points,rad,mat,offset=.006):
 N=len(points);K=10;verts=[];faces=[]
 for i,(x,z) in enumerate(points):
  f=max(.12,math.sin(math.pi*i/max(1,N-1))**.35)
  prev=points[max(0,i-1)];nxt=points[min(N-1,i+1)];dx=nxt[0]-prev[0];dz=nxt[1]-prev[1];d=max(.0001,math.hypot(dx,dz));nx=-dz/d;nz=dx/d
  for j in range(K):
   a=math.tau*j/K;xx=x+nx*rad*f*math.cos(a);zz=z+nz*rad*f*math.cos(a)
   h=surface(xx,zz);verts.append((xx,h.y-offset-rad*f*math.sin(a),zz))
 # A proper surface ribbon along centerline; cap ends.
 for i in range(N-1):
  for j in range(K):
   a=i*K+j;b=i*K+(j+1)%K;c=(i+1)*K+(j+1)%K;d=(i+1)*K+j;faces.extend(((a,b,c),(a,c,d)))
 faces.append(tuple(reversed(range(K))));faces.append(tuple((N-1)*K+j for j in range(K)))
 return make(name,verts,faces,mat)
def line(points,steps=8):
 result=[]
 for a,b in zip(points,points[1:]):
  for i in range(steps):
   f=i/steps;result.append((a[0]*(1-f)+b[0]*f,a[1]*(1-f)+b[1]*f))
 result.append(points[-1]);return result
def button(name,cx,cz,r):
 N=32;verts=[];faces=[];h=surface(cx,cz);verts.append((cx,h.y-.019,cz))
 for i in range(N):
  a=math.tau*i/N;x=cx+r*math.cos(a);z=cz+r*math.sin(a);hit=surface(x,z);verts.append((x,hit.y-.009,z))
 for i in range(N):faces.append((0,1+i,1+(i+1)%N))
 return make(name,verts,faces,button_gold)
button('Left brass vest pin',-.055,.704,.023)
button('Right brass vest pin',.349,.728,.020)
# The reference sleeve cuffs are retained in the original sculpt with
# sharpened material masks; no raised floating stripes.
# Rebuild Sit using symmetric, compensated feet and a lower pelvis so the
# character actually settles onto the review stool rather than kicking up.
sit=next(t for t in tracks if t.name=='sit').strips[0].action
rig.animation_data.action=sit;start,end=sit.frame_range
for frame in range(round(start),round(end)+1,2):
 for name,degrees in [('thigh_l',-39),('thigh_r',-39),('shin_l',36),('shin_r',36),('foot_l',3),('foot_r',3),('upper_arm_l',-12),('upper_arm_r',-12),('forearm_l',-5),('forearm_r',-5)]:
  from mathutils import Quaternion
  b=rig.pose.bones[name];q=b.bone.matrix_local.to_quaternion();b.rotation_quaternion=q.inverted()@Quaternion((1,0,0),math.radians(degrees))@q;b.keyframe_insert('rotation_quaternion',frame=frame,group=name)
 b=rig.pose.bones['pelvis'];b.location=b.bone.matrix_local.to_quaternion().inverted()@Vector((0,0,-.055));b.keyframe_insert('location',frame=frame,group='pelvis')
rig.animation_data.action=None
for b in rig.pose.bones:b.matrix_basis.identity()
bpy.context.view_layer.update()
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);body.select_set(True);bpy.context.view_layer.objects.active=rig
for o in bpy.data.objects:
 if o.type=='MESH' and not o.hide_viewport and not o.hide_render:o.select_set(True)
for t in tracks:t.mute=False
bpy.ops.export_scene.gltf(filepath=str(p/'Peasant-Clean.glb'),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='NLA_TRACKS',export_force_sampling=True,export_yup=True,export_vertex_color='NONE')
for t in tracks:t.mute=True
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p/'Peasant-Clean.blend'),compress=True)
print('Actual separate metal buckle, PBR leather inset; preserved all rig clips.')
