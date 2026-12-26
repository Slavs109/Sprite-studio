"""Surface-fitted three-dimensional facial details for the reference peasant.
Uses the existing reconstruction (not a cropped billboard) and existing 95
bone skeleton. Cleaned color field is generated from surrounding source skin.
"""
import bpy, numpy as np, math, json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
p=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(p/'source.blend'))
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
body=bpy.data.objects['Peasant_polished'];mesh=body.data
tracks=list(rig.animation_data.nla_tracks)
for t in tracks:t.mute=True
rig.animation_data.action=None
for b in rig.pose.bones:b.matrix_basis.identity()
bpy.context.view_layer.update()
verts=[v.co.copy() for v in mesh.vertices]
polys=[f.vertices[:] for f in mesh.polygons]
tree=BVHTree.FromPolygons(verts,polys,all_triangles=True)
def surface(x,z):
 hit,n,_,_=tree.ray_cast(Vector((x,-2,z)),Vector((0,1,0)),4)
 if hit is None:raise ValueError(f'No source surface at {x:.3f},{z:.3f}')
 return hit
# The cleaned source already carries the reference-based semantic albedo.
# No second color projection or inpaint is applied to the de-lit surface.
# Face anchors in the fitted atlas projection. The asymmetric x positions
# preserve the original reference's 3/4 face rather than mirror it.
eye_specs=[('eye_l',-.003,1.330,.055,.111),('eye_r',.368,1.323,.047,.111)]
brow_specs=[('brow_l',-.018,1.484,.094,.027,.028),('brow_r',.357,1.487,.078,.024,.019)]
# The existing eye, brow and jaw bones were retained but not weighted in v1.1.
# Retarget their pivots to the actual projected facial detail.
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
for name,x,z,*_ in eye_specs+brow_specs+[('jaw',.18,1.105)]:
 b=rig.data.edit_bones[name];v=surface(x,z);b.use_connect=False;b.head=(v.x,v.y-.008,v.z);b.tail=b.head+Vector((0,0,.09));b.roll=0
bpy.ops.object.mode_set(mode='OBJECT')
def linear(rgb):
 return tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in rgb)
def mat(name,srgb,roughness=.5,metal=0):
 m=bpy.data.materials.new(name);m.diffuse_color=(*linear(srgb),1);m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*linear(srgb),1);bs.inputs['Roughness'].default_value=roughness;bs.inputs['Metallic'].default_value=metal
 return m
black=mat('Glossy warm black eye',(.093,.063,.047),.36)
edge=mat('Warm eyelid edge',(.96,.73,.47),.69)
highlight=mat('Soft eye highlight',(.60,.58,.53),.46)
browmat=mat('Sculpted brown eyebrow',(.245,.13,.066),.62)
smilemat=mat('Warm smile',(.68,.31,.12),.68)
created=[]
def make(name,vs,fs,material,bone):
 m=bpy.data.meshes.new(name);m.from_pydata(vs,[],fs);m.update();o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o)
 o.data.materials.append(material)
 for f in m.polygons:f.use_smooth=True
 o.parent=rig;o.matrix_parent_inverse=rig.matrix_world.inverted()
 g=o.vertex_groups.new(name=bone);g.add(list(range(len(vs))),1.,'REPLACE')
 arm=o.modifiers.new('Facial joint','ARMATURE');arm.object=rig
 created.append(o);return o
eye_fits={}
for bone,cx,cz,rx,rz in eye_specs:
 samples=[]
 for r in np.linspace(0,1.0,8):
  for a in np.linspace(0,math.tau,48,endpoint=False):
   x=cx+(rx+.012)*r*math.cos(a);z=cz+(rz+.012)*r*math.sin(a)
   h=surface(x,z);samples.append(((x-cx)/rx,(z-cz)/rz,h.y))
 samples=np.array(samples);x,z,ys=samples.T
 A=np.column_stack((np.ones(len(x)),x,z,x*x,x*z,z*z));coef=np.linalg.lstsq(A,ys,rcond=None)[0]
 # A single small offset makes the entire smooth lens sit outside the skin,
 # removing jagged normals and z-fighting caused by per-vertex ray sampling.
 shift=max(0.,float(np.max(A@coef-ys)))
 eye_fits[bone]=(cx,cz,rx,rz,coef,shift)
def lens_depth(bone,x,z):
 cx,cz,rx,rz,coef,shift=eye_fits[bone];u=(x-cx)/rx;v=(z-cz)/rz
 return float(np.dot(coef,[1,u,v,u*u,u*v,v*v]))-shift
def disk(name,cx,cz,rx,rz,bone,material,base=.008,bulge=.012,power=2.35):
 N=48;R=10;vs=[];fs=[]
 def point(x,z,r):
  return (x,lens_depth(bone,x,z)-base-bulge*(1-r*r),z)
 vs.append(point(cx,cz,0))
 for ri in range(1,R+1):
  r=ri/R
  for j in range(N):
   a=math.tau*j/N;co=math.cos(a);si=math.sin(a)
   x=cx+rx*r*math.copysign(abs(co)**(2/power),co)
   z=cz+rz*r*math.copysign(abs(si)**(2/power),si)
   vs.append(point(x,z,r))
 for j in range(N):fs.append((0,1+j,1+(j+1)%N))
 for ri in range(1,R):
  for j in range(N):
   a=1+(ri-1)*N+j;b=1+(ri-1)*N+(j+1)%N;c=1+ri*N+(j+1)%N;d=1+ri*N+j
   fs.extend([(a,d,c),(a,c,b)])
 return make(name,vs,fs,material,bone)
for bone,x,z,rx,rz in eye_specs:
 disk('Eyelid rim '+bone,x,z,rx+.006,rz+.007,bone,edge,base=.002,bulge=.004)
 disk('Eye lens '+bone,x,z,rx,rz,bone,black,base=.007,bulge=.012)
 # Reflected glint under the upper eyelid, subtle and attached to the lens.
 disk('Eye catchlight '+bone,x-rx*.25,z+rz*.59,rx*.18,rz*.105,bone,highlight,base=.021,bulge=.001,power=2)
# Continuous raised, surface-conforming strokes (rounded ends and tapered
# outline). These are geometric meshes, not billboard cards.
def stroke(name,cx,cz,w,h,arch,bone,material):
 N=32;K=10;vs=[];fs=[]
 for i in range(N+1):
  u=-1+2*i/N;x=cx+w*u;center=cz+arch*(1-u*u)
  half=h*(.045+.955*math.sqrt(max(0,1-u*u)))
  for j in range(K):
   a=math.tau*j/K;z=center+half*math.cos(a)
   hit=surface(x,z);deep=.005+.009*math.sin(a)
   vs.append((x,hit.y-deep,z))
 for i in range(N):
  for j in range(K):
   a=i*K+j;b=i*K+(j+1)%K;c=(i+1)*K+(j+1)%K;d=(i+1)*K+j
   fs.extend(((a,b,c),(a,c,d)))
 fs.append(tuple(reversed(range(K))));fs.append(tuple(N*K+j for j in range(K)))
 return make(name,vs,fs,material,bone)
for name,cx,cz,w,h,arch in brow_specs:stroke('Eyebrow '+name,cx,cz,w,h,arch,name,browmat)
stroke('Smile mouth',.185,1.113,.078,.007,-.010,'jaw',smilemat)
# Bone-scale blink controls and subtle expression movement are baked into
# every clip; sleep uses closed eyelids; talk uses a responsive mouth arc.
for t in tracks:
 a=t.strips[0].action;rig.animation_data.action=a
 name=t.name;start,end=a.frame_range;duration=end-start
 for eye,*_ in eye_specs:
  b=rig.pose.bones[eye]
  frames=[(start,1),(end,1)]
  if name=='sleep':frames=[(start,.055),(end,.055)]
  elif name=='idle':
   f=start+duration*.52;frames += [(f-3,1),(f,.065),(f+3,1)]
  elif name=='talk':
   f=start+duration*.43;frames += [(f-2,1),(f,.08),(f+3,1)]
  elif duration>24:
   f=start+duration*.70;frames += [(f-2,1),(f,.08),(f+2,1)]
  for frame,y in sorted(frames):
   b.scale=(1,y,1);b.keyframe_insert('scale',frame=frame,group=b.name)
 b=rig.pose.bones['jaw']
 for i in range(9):
  f=start+duration*i/8;b.scale=(1,1+(1.65*(.5-.5*math.cos(i*math.pi)) if name=='talk' else 0),1);b.keyframe_insert('scale',frame=f,group=b.name)
 for nameb,*_ in brow_specs:
  b=rig.pose.bones[nameb];q=b.bone.matrix_local.to_quaternion().inverted()
  for i in range(5):
   f=start+duration*i/4
   v=.010*math.sin(math.tau*i/4) if name=='talk' else 0
   b.location=q@Vector((0,0,v));b.keyframe_insert('location',frame=f,group=b.name)
 rig.animation_data.action=None
for b in rig.pose.bones:b.matrix_basis.identity()
bpy.context.view_layer.update()
# Export original body + new actual mesh facial features, preserving all motions.
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);body.select_set(True)
for o in created:o.select_set(True)
bpy.context.view_layer.objects.active=rig
for t in tracks:t.mute=False
bpy.ops.export_scene.gltf(filepath=str(p/'Peasant-Facial.glb'),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='NLA_TRACKS',export_force_sampling=True,export_yup=True)
for t in tracks:t.mute=True
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p/'Peasant-Facial.blend'),compress=True)
print('Exported',len(created),'real facial meshes',flush=True)
