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
        delta=.038*math.exp(-((p.x-.12)/.085)**2-((p.z-1.54)/.066)**2)
        if p.y<-.16:p.y-=delta
        v.co=inv@p
# Distinguish eye glaze from broad clay appearance; original eye materials retained.
for mat in bpy.data.materials:
    if not mat.use_nodes:continue
    p=next((n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if p and 'eye lens' in mat.name.lower():
        p.inputs['Roughness'].default_value=.28
# Add non-exported authoring camera? source export selected only.
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
for o in bpy.data.objects:
 if o.type=='MESH' and not o.hide_viewport and not o.hide_render:o.select_set(True)
for t in tracks:t.mute=False
bpy.ops.export_scene.gltf(filepath=str(out/'frontier-citizen.glb'),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='NLA_TRACKS',export_force_sampling=True,export_yup=True,export_vertex_color='NONE')
for t in tracks:t.mute=True
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'authoring/frontier-citizen.blend'),compress=True)
