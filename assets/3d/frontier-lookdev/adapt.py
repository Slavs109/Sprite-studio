import bpy, math, sys
from mathutils import Vector
from pathlib import Path
out=Path(__file__).parent
bpy.ops.wm.open_mainfile(filepath=str(out.parent/'reference-pilot/clean-v1.3/Peasant-Clean-Final.blend'))
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
tracks=list(rig.animation_data.nla_tracks)
for t in tracks:t.mute=True
rig.animation_data.action=None
for b in rig.pose.bones:b.matrix_basis.identity()
bpy.context.view_layer.update()
# Crown to chin is roughly 1.0 original. Shape transform lengthens legs/torso and reduces head.
# Coordinate warp in rig/model common space. Maintain rig connectivity, mesh weights, UVs and facial meshes.
def warp(v):
    x,y,z=v
    if z<.37: nz=z*1.65
    elif z<.91: nz=.37*1.65+(z-.37)*1.43
    else: nz=.37*1.65+(.91-.37)*1.43+(z-.91)*.64
    s=1.0 if z<.78 else 1.0-.34*min(1,(z-.78)/.2)
    return Vector((x*s,y*s,nz))
for o in bpy.data.objects:
    if o.type!='MESH':continue
    m=o.matrix_world.copy(); inv=m.inverted()
    if o.data.shape_keys:
        for k in o.data.shape_keys.key_blocks:
            for v in k.data:v.co=inv@warp(m@v.co)
    else:
        for v in o.data.vertices:v.co=inv@warp(m@v.co)
bpy.context.view_layer.objects.active=rig; rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
for b in rig.data.edit_bones:
    b.head=warp(b.head);b.tail=warp(b.tail)
bpy.ops.object.mode_set(mode='OBJECT')
# Skin sculpt: localized nose relief across front cheek under eyes; use actual mesh points.
body=bpy.data.objects.get('Peasant_polished')
if body:
    m=body.matrix_world.copy(); inv=m.inverted()
    for v in body.data.vertices:
        p=m@v.co
        # face facing -Y and center slightly +X in original reconstruction
        delta=.061*math.exp(-((p.x-.12)/.071)**2-((p.z-1.60)/.068)**2)
        if p.y<-.16:p.y-=delta
        v.co=inv@p
# Distinguish eye glaze from broad clay appearance; original eye materials retained.
for mat in bpy.data.materials:
    if not mat.use_nodes:continue
    p=next((n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if p and 'eye lens' in mat.name.lower():
        p.inputs['Roughness'].default_value=.28
# Assign actual three-dimensional eye lens mesh material zones, not projected flat sprites.
def paint(name,color,roughness):
 m=bpy.data.materials.new(name); m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF')
 bs.inputs['Base Color'].default_value=(*color,1)
 bs.inputs['Roughness'].default_value=roughness
 return m
sclera=paint('Warm ivory sclera',(.52,.46,.38),.46)
iris=paint('Hazel iris',(.16,.069,.023),.35)
rim=paint('Deep warm limbus',(.046,.021,.010),.36)
pupil=paint('Dark pupil',(.012,.008,.005),.27)
for eye in [o for o in bpy.data.objects if o.name.startswith('Eye lens ')]:
 coords=[v.co.copy() for v in eye.data.vertices]
 xmin,xmax=min(v.x for v in coords),max(v.x for v in coords)
 zmin,zmax=min(v.z for v in coords),max(v.z for v in coords)
 cx=(xmin+xmax)/2;cz=(zmin+zmax)/2
 rx=(xmax-xmin)/2;rz=(zmax-zmin)/2
 eye.data.materials.clear()
 for ma in [sclera,rim,iris,pupil]:eye.data.materials.append(ma)
 for po in eye.data.polygons:
  c=sum((coords[i] for i in po.vertices),Vector())/len(po.vertices)
  u=(c.x-cx)/max(.001,rx);v=(c.z-cz)/max(.001,rz)
  rr=math.sqrt((u/.75)**2+(v/.63)**2)
  po.material_index=3 if rr<.38 else (2 if rr<.87 else (1 if rr<1.0 else 0))
# Hair/skin sheen control: keep existing normal/AO/metal maps; roughen low-roughness nonmetallic
# texels, preserving distinct already-matte fabric and metallic buckle.
import numpy as np
orm=bpy.data.images.get('Peasant_ORM')
if orm:
 arr=np.empty(len(orm.pixels),dtype=np.float32);orm.pixels.foreach_get(arr);a=arr.reshape((-1,4))
 sel=(a[:,2]<.08)&(a[:,1]<.56)
 a[sel,1]=np.minimum(.68,a[sel,1]+.12)
 orm.pixels.foreach_set(arr);orm.update();orm.pack()
for ma in bpy.data.materials:
 if ma.name.startswith('Warm smile') and ma.use_nodes:
  ma.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.22,.051,.025,1)
# selected geometry only; high-detail reconstruction source remains editable.

bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
for o in bpy.data.objects:
 if o.type=='MESH' and not o.hide_viewport and not o.hide_render:o.select_set(True)
for t in tracks:t.mute=False
bpy.ops.export_scene.gltf(filepath=str(out/'frontier-citizen.glb'),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='NLA_TRACKS',export_force_sampling=True,export_yup=True,export_vertex_color='NONE')
for t in tracks:t.mute=True
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'authoring/frontier-citizen.blend'),compress=True)
