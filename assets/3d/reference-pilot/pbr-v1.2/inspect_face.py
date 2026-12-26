import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath='source.blend')
o=bpy.data.objects['Peasant_polished'];m=o.data
print('mesh',len(m.vertices),len(m.polygons),o.matrix_world)
for b in next(o for o in bpy.data.objects if o.type=='ARMATURE').data.bones:
 if b.name in ['eye_l','eye_r','head','jaw','brow_l','brow_r']:print(b.name,b.head_local[:],b.tail_local[:],b.parent.name)
# Dump front depth/color at dense grid using original surface raycast.
verts=[v.co for v in m.vertices];polys=[p.vertices[:] for p in m.polygons];tree=BVHTree.FromPolygons(verts,polys,all_triangles=True)
col=m.color_attributes.active_color
w,h=600,450;out=np.zeros((h,w,3),np.uint8);depth=np.full((h,w),np.nan)
for j,z in enumerate(np.linspace(1.65,.90,h)):
 for i,x in enumerate(np.linspace(-.38,.62,w)):
  hit,n,idx,dist=tree.ray_cast(Vector((x,-2,z)),Vector((0,1,0)),4)
  if hit is None:continue
  depth[j,i]=hit.y
  poly=m.polygons[idx]
  # Color interpolate via barycentric coords.
  a,b,c=[verts[k] for k in poly.vertices];v0=b-a;v1=c-a;v2=hit-a
  d00=v0.dot(v0);d01=v0.dot(v1);d11=v1.dot(v1);d20=v2.dot(v0);d21=v2.dot(v1);den=d00*d11-d01*d01
  bb=(d11*d20-d01*d21)/den if den else 0;cc=(d00*d21-d01*d20)/den if den else 0;aa=1-bb-cc
  arr=np.array([col.data[l].color[:3] for l in poly.loop_indices])
  v=np.clip(aa*arr[0]+bb*arr[1]+cc*arr[2],0,1)
  s=np.where(v>.0031308,1.055*v**(1/2.4)-.055,12.92*v)
  out[j,i]=(np.clip(s,0,1)*255).astype('uint8')
# Blender bundled Python doesn't have PIL; output numpy for external plotting
np.savez('face.npz',image=out,depth=depth)
