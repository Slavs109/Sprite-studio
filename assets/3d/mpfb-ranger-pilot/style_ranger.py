"""Adapt a clothed MPFB donor into a single semi-chibi ranger review candidate."""
import bpy, math, os, importlib, json
from mathutils import Vector
from pathlib import Path
from math import pi,sin,cos
OUT=Path(os.environ.get("RANGER_OUT","ranger-review")).resolve(); OUT.mkdir(exist_ok=True)
S=importlib.import_module("bl_ext.user_default.mpfb.services")
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
body=next(o for o in bpy.context.scene.objects if o.type=='MESH' and len(o.data.vertices)==19158)
# Freeze donor shape and baked helpers/masks; retain deform armature.
bpy.context.view_layer.objects.active=body
S.TargetService.bake_targets(body)
for obj in list(bpy.context.scene.objects):
    if obj.type!='MESH':continue
    bpy.context.view_layer.objects.active=obj
    if obj.data.shape_keys:
        obj.shape_key_add(name='Baked',from_mix=True)
        obj.active_shape_key_index=len(obj.data.shape_keys.key_blocks)-1
        bpy.ops.object.shape_key_remove(all=True,apply_mix=True)
    for mod in list(obj.modifiers):
        if mod.type=='MASK':
            bpy.ops.object.modifier_apply(modifier=mod.name)
        elif mod.type=='SUBSURF':obj.modifiers.remove(mod)
# Proportions: keep adult face anatomy, enlarge skull, shorten limbs/torso.
# Smooth neck blend; same transform for garments, eyes, body and edit bone endpoints.
def transform(v):
    x,y,z=v; pivot=1.42
    t=max(0,min(1,(z-1.31)/.14)); t=t*t*(3-2*t)
    scale=1+.62*t
    return Vector((x*scale,y*scale,z*.78+max(0,z-pivot)*1.02))
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
for obj in meshes:
    for v in obj.data.vertices:
        v.co=obj.matrix_world.inverted()@transform(obj.matrix_world@v.co)
    for p in obj.data.polygons:p.use_smooth=True
bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
for bone in rig.data.edit_bones:
    bone.head=transform(bone.head);bone.tail=transform(bone.tail)
bpy.ops.object.mode_set(mode='OBJECT')
rig.name='Ranger_MPFBRig'
def mat(name,color,rough=.8,metal=0):
    m=bpy.data.materials.new(name);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
    return m
cloth=mat('Forest dyed linen',(.09,.16,.075),.86)
pants=mat('Umber woven trousers',(.095,.065,.045),.9)
leather=mat('Weathered saddle leather',(.15,.075,.035),.69)
dark=mat('Dark leather',(.045,.028,.019),.8)
brass=mat('Antique brass',(.48,.29,.10),.36,.74)
steel=mat('Weathered iron',(.22,.255,.24),.46,.7)
cape=mat('Moss wool cloak',(.047,.10,.055),.92)
wood=mat('Yew bow',(.24,.115,.045),.65)
string=mat('Bowstring',(.62,.55,.39),.82)
for obj in meshes:
    if 'casualsuit' in obj.name:
        obj.name='Outfit_Linen_and_Trousers';obj.data.materials.clear();obj.data.materials.append(cloth);obj.data.materials.append(pants)
        for p in obj.data.polygons:p.material_index=int(p.center.z<.69 and abs(p.center.x)<.30)
    elif 'shoes' in obj.name:
        obj.name='Outfit_Boots';obj.data.materials.clear();obj.data.materials.append(dark)
    elif obj==body:obj.name='Body_MakeHuman'
    elif 'short03' in obj.name:obj.name='Hair_MakeHuman'
    elif 'low-poly' in obj.name:obj.name='Eyes_MakeHuman'
# All new equipment is separate and can be toggled or replaced.
def mesh(name,vs,fs,material,bones):
    data=bpy.data.meshes.new(name);data.from_pydata(vs,[],fs);data.update()
    obj=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    if isinstance(bones,str):bones=[bones]*len(vs)
    for b in set(bones):
        vg=obj.vertex_groups.new(name=b);vg.add([i for i,v in enumerate(bones) if v==b],1,'REPLACE')
    mod=obj.modifiers.new('Rig','ARMATURE');mod.object=rig;obj.parent=rig
    for p in data.polygons:p.use_smooth=True
    obj['equipment_slot']=name.split('_')[0]
    return obj
def ring(name,center,rx,ry,height,material,bone,segments=32):
    x,y,z=center;vs=[(x+rx*cos(2*pi*i/segments),y+ry*sin(2*pi*i/segments),z+dz) for dz in [-height/2,height/2] for i in range(segments)]
    fs=[(i,(i+1)%segments,(i+1)%segments+segments,i+segments) for i in range(segments)]
    return mesh(name,vs,fs,material,bone)
def box(name,center,half,material,bone):
    x,y,z=center;a,b,c=half
    vs=[(x+i*a,y+j*b,z+k*c) for k in (-1,1) for j in (-1,1) for i in (-1,1)]
    return mesh(name,vs,[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)],material,bone)
def tube(name,points,r,material,bone,segments=10):
    vs=[];fs=[]
    for i,p in enumerate(points):
        p=Vector(p);d=Vector(points[min(i+1,len(points)-1)])-Vector(points[max(0,i-1)])
        q=d.normalized().to_track_quat('Z','Y')
        vs.extend([tuple(p+q@Vector((r*cos(2*pi*j/segments),r*sin(2*pi*j/segments),0))) for j in range(segments)])
    for i in range(len(points)-1):
        for j in range(segments):
            a=i*segments+j;b=i*segments+(j+1)%segments;fs.append((a,b,b+segments,a+segments))
    fs.extend([tuple(reversed(range(segments))),tuple((len(points)-1)*segments+j for j in range(segments))])
    return mesh(name,vs,fs,material,bone)
ring('Belt_Leather',(0,-.030,.755),.205,.147,.052,leather,'spine_01')
box('Belt_Buckle',(0,-.184,.755),(.034,.012,.025),brass,'spine_01')
box('Belt_BuckleInset',(0,-.197,.755),(.021,.005,.014),dark,'spine_01')
# cloak fitted to shoulders, flowing behind; weighted across three torso regions.
vs=[];weights=[];n=22
for k in range(7):
    t=k/6;z=1.035-.64*t
    for i in range(n+1):
        a=pi*i/n
        x=(.19+.16*t)*cos(a);y=(.065+.14*t)*sin(a)+.045
        z2=z-.035*cos(3*a)*t
        vs.append((x,y,z2));weights.append('spine_03' if t<.25 else ('spine_02' if t<.6 else 'pelvis'))
fs=[(k*(n+1)+i,k*(n+1)+i+1,(k+1)*(n+1)+i+1,(k+1)*(n+1)+i) for k in range(6) for i in range(n)]
mesh('Cloak_Wool',vs,fs,cape,weights)
# Chest strap, clasp and shoulder accents.
tube('Strap_Crossbody',[(-.13,-.138,1.016),(-.07,-.165,.95),(0,-.173,.88),(.065,-.17,.81),(.12,-.15,.75)],.018,leather,'spine_03')
box('Strap_Clasp',(-.10,-.169,.976),(.027,.011,.025),brass,'spine_03')
# quiver and bow attach at back, independent equipment modules.
tube('Quiver_Leather',[(.16,.14,.63),(.11,.17,.92),(.075,.17,1.12)],.054,leather,'spine_03')
for i in range(3):
    x=.052+i*.025;tube('Arrow_%d'%i,[(x+.055,.174,.88),(x,.174,1.25)],.005,wood,'spine_03')
    box('Arrow_Fletching_%d'%i,(x,.174,1.224),(.013,.015,.03),string,'spine_03')
pts=[(-.28+.125*sin(pi*i/16),.17,.44+.87*i/16) for i in range(17)]
tube('Bow_Yew',pts,.013,wood,'spine_03')
tube('Bow_String',[pts[0],pts[-1]],.003,string,'spine_03')
# Source-only donor rig, no silent claim of canonical retarget.
rig['pilot_status']='MPFB donor rig, canonical retarget pending'
bpy.context.scene.frame_set(1)
# Save model and export independent GLB; retain source materials packed.
bpy.ops.object.select_all(action='DESELECT'); rig.select_set(True)
for o in bpy.context.scene.objects:
    if o.type=='MESH':o.select_set(True)
bpy.context.view_layer.objects.active=rig
bpy.ops.file.pack_all();bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Ranger.blend'))
bpy.ops.export_scene.gltf(filepath=str(OUT/'Ranger.glb'),export_format='GLB',use_selection=True,export_animations=False,export_all_influences=False)
print("Styled editable source and static GLB saved.",OUT)
