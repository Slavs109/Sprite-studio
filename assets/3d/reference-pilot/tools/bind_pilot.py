"""Bind actual reconstructed mesh to the existing verified 95-joint citizen rig.
This is a visual/locomotion pilot; face and garment separations still require retopology.
"""
import bpy, math, json, os
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.kdtree import KDTree
p=Path(__file__).parent
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(p/'source-rig.glb'))
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
for t in rig.animation_data.nla_tracks:t.mute=True
rig.animation_data.action=None
for b in rig.pose.bones:b.matrix_basis.identity()
bpy.context.view_layer.update()
source=[o for o in bpy.data.objects if o.type=='MESH' and len(o.vertex_groups)>0]
points=[];weights=[]
for ob in source:
    for v in ob.data.vertices:
        w={ob.vertex_groups[g.group].name:g.weight for g in v.groups if g.weight>1e-5}
        if w:points.append(ob.matrix_world@v.co);weights.append(w)
kd=KDTree(len(points))
for i,co in enumerate(points):kd.insert(co,i)
kd.balance()
before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(p/'peasant-reference-color-corrected.glb'))
o=next(x for x in bpy.data.objects if x not in before and x.type=='MESH');o.name='Peasant_reference_mesh'
bpy.context.view_layer.update()
rot=Matrix.Rotation(-math.pi/2,4,'Z')@Matrix.Rotation(-math.pi/2,4,'X')
coords=[rot@o.matrix_world@v.co for v in o.data.vertices]
lo=Vector(tuple(min(x[i] for x in coords) for i in range(3)));hi=Vector(tuple(max(x[i] for x in coords) for i in range(3)))
center=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z));scale=1.98/(hi.z-lo.z)
for v,co in zip(o.data.vertices,coords):v.co=(co-center)*scale
o.matrix_world=Matrix.Identity(4)
# Color-aware surface detail remains in vertex colors; output is actual 3D geometry.
# Decimate before binding, allowing an artist to compare a lighter mobile candidate to the full source.
hi_detail=o.copy();hi_detail.data=o.data.copy();bpy.context.scene.collection.objects.link(hi_detail);hi_detail.name='High_detail_reference_source';hi_detail.hide_render=True;hi_detail.hide_viewport=True
bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
mod=o.modifiers.new('Sculpt topology reduction','DECIMATE');mod.ratio=9000/(len(o.data.polygons))
bpy.ops.object.modifier_apply(modifier=mod.name)
for poly in o.data.polygons:poly.use_smooth=True
groups={b.name:o.vertex_groups.new(name=b.name) for b in rig.data.bones}
# The merged surface cannot articulate fingers independently. Collapse small
# finger, accessory and twist weights onto their corresponding limb segments.
def body_bone(name):
    for side in ("l","r"):
        if name.endswith("_"+side):
            if any(t in name for t in ("thumb","index","middle","ring","little","fingers")):return "hand_"+side
            if "_twist_" in name:return name.replace("_twist_","_")
    if name.startswith(("socket_","cape_","coat_","skirt_")) or name in ("tool","offhand","nock"):return "chest"
    return name
maps=[]
for v in o.data.vertices:
    co=v.co
    nearest=kd.find_n(co,12);acc={}
    for _,i,dist in nearest:
        f=1./(dist*dist+.002)
        for name,w in weights[i].items():
            name=body_bone(name)
            if not any(t in name for t in ("eye","brow","jaw","lip","cheek","hair")):
                acc[name]=acc.get(name,0)+f*w
    total=sum(acc.values()) or 1.
    acc={k:w/total for k,w in acc.items()}
    if not acc:acc={"chest":1.}
    head=max(0.,min(1.,(co.z-1.00)/.15))
    head=head*head*(3-2*head)
    acc={k:w*(1-head) for k,w in acc.items()}
    acc["head"]=acc.get("head",0)+head
    maps.append(acc)
neighbors=[set() for _ in maps]
for e in o.data.edges:
    a,b=e.vertices;neighbors[a].add(b);neighbors[b].add(a)
# Diffuse adjacent weights, preventing abrupt deformation discontinuities.
for _ in range(5):
    smooth=[]
    for i,a in enumerate(maps):
        if o.data.vertices[i].co.z>=1.15:smooth.append({"head":1.});continue
        adj=neighbors[i];out={k:v*.45 for k,v in a.items()}
        for j in adj:
            for k,w in maps[j].items():out[k]=out.get(k,0)+(.55/max(1,len(adj)))*w
        smooth.append(out)
    maps=smooth
for v,acc in zip(o.data.vertices,maps):
    result=dict(sorted(acc.items(),key=lambda z:z[1],reverse=True)[:4])
    total=sum(result.values())
    for name,w in result.items():
        if w>0:groups[name].add([v.index],w/total,"REPLACE")
o.parent=rig;o.matrix_parent_inverse=rig.matrix_world.inverted()
arm=o.modifiers.new('Shared citizen rig','ARMATURE');arm.object=rig;arm.use_deform_preserve_volume=True
for ob in source:bpy.data.objects.remove(ob,do_unlink=True)
for ob in list(bpy.data.objects):
    if ob.type=='MESH' and ob not in (o,hi_detail):bpy.data.objects.remove(ob,do_unlink=True)
# Preserve exact rig animation names; isolate tracks on demand.
for t in rig.animation_data.nla_tracks:t.mute=True
bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
tris=sum(len(f.vertices)-2 for f in o.data.polygons)
errs=[abs(sum(g.weight for g in v.groups)-1) for v in o.data.vertices]
assert max(errs)<1e-5 and all(v.groups for v in o.data.vertices)
print('Rigged triangle count',tris,'joints',len(rig.data.bones),'maximum weight error',max(errs),flush=True)
# Export only the working rigged mesh. The editable Blender file separately preserves full reconstruction.
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True);o.select_set(True);bpy.context.view_layer.objects.active=rig
for t in rig.animation_data.nla_tracks:t.mute=False
scene=bpy.context.scene;scene.render.fps=24
bpy.ops.export_scene.gltf(filepath=str(p/'Peasant-Reference-Rigged-Pilot.glb'),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='NLA_TRACKS',export_force_sampling=True,export_materials='EXPORT',export_yup=True)
for t in rig.animation_data.nla_tracks:t.mute=True
scene.frame_set(1)
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p/'Peasant-Reference-Rigged-Pilot.blend'),compress=True)
# Real mesh renders for body silhouette and one animated clip. Flat vertex colors show baked/reference color without extra lighting.
world=bpy.data.worlds.new('Studio');scene.world=world;world.color=(.065,.08,.105)
cam=bpy.data.objects.new('Preview',bpy.data.cameras.new('Preview'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=2.45
scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='FLAT';scene.display.shading.show_shadows=False;scene.display.shading.show_cavity=False;scene.display.shading.color_type='VERTEX';scene.display.shading.background_type='WORLD'
scene.view_settings.view_transform='Standard';scene.view_settings.exposure=0
scene.render.resolution_x=560;scene.render.resolution_y=560;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
for i,a in enumerate((0,90,180,270)):
    theta=math.radians(a);cam.location=(4*math.sin(theta),-4*math.cos(theta),1.03);cam.rotation_euler=(Vector((0,0,1.00))-cam.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(p/f'rigged-{i}.png');bpy.ops.render.render(write_still=True)
cam.location=(2.8,-4,1.35);cam.rotation_euler=(Vector((0,0,1.0))-cam.location).to_track_quat('-Z','Y').to_euler()
track=next(t for t in rig.animation_data.nla_tracks if t.name=='walk');track.mute=False
for i,f in enumerate((1,5,9,13)):
    scene.frame_set(f);bpy.context.view_layer.update()
    scene.render.filepath=str(p/f'walk-{i}.png');bpy.ops.render.render(write_still=True)
