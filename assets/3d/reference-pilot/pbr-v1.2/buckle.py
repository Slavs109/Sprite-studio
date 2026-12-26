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
gold=material('Cast brass buckle',(.72,.42,.052),.31,.78)
leather=material('Inset leather buckle',(.075,.036,.018),.72,0)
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
cx,cz=.206,.421;rx,rz=.094,.077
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
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);body.select_set(True);bpy.context.view_layer.objects.active=rig
for o in bpy.data.objects:
 if o.type=='MESH' and not o.hide_viewport and not o.hide_render:o.select_set(True)
for t in tracks:t.mute=False
bpy.ops.export_scene.gltf(filepath=str(p/'Peasant-PBR-final.glb'),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='NLA_TRACKS',export_force_sampling=True,export_yup=True,export_vertex_color='NONE')
for t in tracks:t.mute=True
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p/'Peasant-PBR-final.blend'),compress=True)
print('Actual separate metal buckle, PBR leather inset; preserved all rig clips.')
