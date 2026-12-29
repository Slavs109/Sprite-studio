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
    scale=1+.94*t
    return Vector((x*scale,y*scale,z*.78+max(0,min(z,1.53)-pivot)*1.20+max(0,z-1.53)*.79))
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
cloth=mat('Forest dyed linen',(.034,.048,.041),.86)
pants=mat('Umber woven trousers',(.029,.032,.035),.9)
leather=mat('Weathered saddle leather',(.075,.034,.019),.69)
dark=mat('Dark leather',(.024,.020,.018),.8)
brass=mat('Antique brass',(.38,.22,.078),.36,.74)
steel=mat('Weathered iron',(.12,.15,.15),.46,.7)
cape=mat('Moss wool cloak',(.018,.050,.041),.92)
wood=mat('Yew bow',(.24,.115,.045),.65)
string=mat('Bowstring',(.62,.55,.39),.82)
for obj in meshes:
    if 'casualsuit' in obj.name:
        obj.name='Outfit_Linen_and_Trousers';obj.data.materials.clear();obj.data.materials.append(cloth);obj.data.materials.append(pants)
        for p in obj.data.polygons:p.material_index=int(p.center.z<.69 and abs(p.center.x)<.30)
    elif 'shoes' in obj.name:
        obj.name='Outfit_Boots';obj.data.materials.clear();obj.data.materials.append(dark)
    elif obj==body:
        obj.name='Body_MakeHuman'
        for ma in obj.data.materials:
            if ma and ma.use_nodes:
                bs=ma.node_tree.nodes.get('Principled BSDF')
                if bs: bs.inputs['Roughness'].default_value=.65
    elif 'short01' in obj.name:obj.name='Hair_MakeHuman'
    elif 'low-poly' in obj.name:
        obj.name='Eyes_MakeHuman'
        # Use the licensed blue-green iris texture, keeping original UVs.
        for ma in obj.data.materials:
            if ma and ma.use_nodes:
                for node in ma.node_tree.nodes:
                    if node.type=='TEX_IMAGE' and node.image and 'eye' in node.image.name.lower():
                        node.image=bpy.data.images.load(str(Path('system-assets/eyes/materials/grey_eye.png').resolve()),check_existing=True)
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
# Original dark-fantasy modular outfit. All elements are genuine geometry.
lining=mat('Weathered charcoal cloth',(.025,.032,.036),.94)
edging=mat('Oxidized bronze trim',(.19,.11,.043),.53,.68)
oxblood=mat('Oxblood wool lining',(.13,.025,.024),.89)
scar=mat('Healed scar',(.21,.075,.055),.74)
def ellipsoid(name,center,scale,material,bone,segments=16,rings=8):
    x,y,z=center;rx,ry,rz=scale
    vs=[(x,y,z-rz)]
    for i in range(1,rings):
        a=-pi/2+pi*i/rings
        for j in range(segments):
            v=2*pi*j/segments;vs.append((x+rx*cos(a)*cos(v),y+ry*cos(a)*sin(v),z+rz*sin(a)))
    vs.append((x,y,z+rz));last=len(vs)-1
    fs=[(0,(j+1)%segments+1,j+1) for j in range(segments)]
    for i in range(rings-2):
        for j in range(segments):
            a=1+i*segments+j;b=1+i*segments+(j+1)%segments;fs.append((a,b,b+segments,a+segments))
    fs.extend([(last,1+(rings-2)*segments+j,1+(rings-2)*segments+(j+1)%segments) for j in range(segments)])
    return mesh(name,vs,fs,material,bone)
# Tapered surface with proper elliptical body contour and open front seam.
def coat_panel(name,profile,a0,a1,material,bone,segments=26,fold=.006):
    vs=[]
    for row,(z,rx,ry,cy) in enumerate(profile):
        for j in range(segments+1):
            a=a0+(a1-a0)*j/segments
            wave=fold*cos(a*8)*(1+row*.10)
            dz=(.028*cos(a*3)+.015*cos(a*7)) if row==len(profile)-1 else 0
            vs.append(((rx+wave)*sin(a),cy-(ry+wave)*cos(a),z+dz))
    fs=[(k*(segments+1)+i,k*(segments+1)+i+1,(k+1)*(segments+1)+i+1,(k+1)*(segments+1)+i) for k in range(len(profile)-1) for i in range(segments)]
    o=mesh(name,vs,fs,material,bone)
    return o,vs
# Tailored leather front torso, over dark undershirt.
vest_profile=[(1.015,.137,.126,-.012),(.967,.194,.145,-.022),(.902,.193,.158,-.022),(.825,.163,.16,-.027),(.755,.178,.149,-.025)]
for tag,a0,a1 in [('Left',.025,1.55),('Right',-1.55,-.025)]:
    o,v=coat_panel('Armor_Vest_'+tag,vest_profile,a0,a1,leather,'spine_03',18,.003)
    for idx in [0,18]:
        tube('Armor_Trim_'+tag+str(idx),[v[k*19+idx] for k in range(len(vest_profile))],.006,edging,'spine_03',6)
# tapered quilt stitch seams along chest, with rivets following the surface.
for sign in (-1,1):
    for j in range(1,5):
        a=sign*(.18+j*.205)
        points=[((rx+.008)*sin(a),cy-(ry+.008)*cos(a),z) for z,rx,ry,cy in vest_profile]
        tube('Armor_Quilt_%s_%s'%(sign,j),points,.0035,dark,'spine_03',5)
    for z,rx,ry,cy in vest_profile[1:-1]:
        for a in (sign*.38,sign*.90):
            ellipsoid('Armor_Rivet',(rx*sin(a),cy-(ry+.006)*cos(a),z),(.009,.005,.009),edging,'spine_03',8,4)
# long split tunic, dark teal panels with oxblood inner tab.
coat_profile=[(.78,.178,.150,-.015),(.64,.193,.159,-.008),(.53,.221,.171,.001),(.405,.245,.182,.020)]
for tag,a0,a1 in [('Left',.105,3.05),('Right',-3.05,-.105)]:
    o,v=coat_panel('Coat_Skirt_'+tag,coat_profile,a0,a1,cape,'pelvis',24,.012)
    tube('Coat_Hem_'+tag,v[-25:],.0045,edging,'pelvis',6)
    tube('Coat_Front_'+tag,[v[k*25+(0 if tag=='Left' else 24)] for k in range(len(coat_profile))],.005,edging,'pelvis',6)
coat_panel('Coat_InnerTab',[(.69,.115,.147,-.015),(.56,.12,.164,-.005),(.44,.125,.182,.006)],-.34,.34,oxblood,'pelvis',12,.002)
# Fitted belt and metal buckle, additional pouch and hanging strap.
ring('Belt_Leather',(0,-.03,.765),.194,.150,.058,dark,'spine_01')
box('Belt_Buckle',(0,-.185,.765),(.037,.012,.028),brass,'spine_01')
box('Belt_BuckleInset',(0,-.199,.765),(.022,.005,.016),dark,'spine_01')
ellipsoid('Belt_Pouch',(.165,-.06,.705),(.045,.056,.065),leather,'pelvis')
ellipsoid('Belt_PouchClasp',(.168,-.112,.718),(.013,.006,.012),brass,'pelvis',10,6)
# dark high collar, brooch and a folded scarf layered into the neckline.
for i in range(3):
    ring('Collar_Wrap'+str(i),(0,-.018,1.035+i*.018),.125-i*.010,.104-i*.009,.022,lining,'neck_01',28)
ellipsoid('Collar_Brooch',(-.070,-.13,1.045),(.027,.010,.027),brass,'spine_03')
ellipsoid('Collar_Gem',(-.070,-.140,1.045),(.012,.005,.014),mat('Deep garnet',(.21,.022,.018),.2,.35),'spine_03')
# asymmetrical shaped iron shoulder plates with a bronze border.
for sign,side in ((1,'l'),(-1,'r')):
    bone='upperarm_'+side;center=rig.data.bones[bone].head_local
    for tier in range(2):
        center2=(center.x+sign*(.035+(.025*tier)),center.y,.995-tier*.034)
        ellipsoid('Armor_Pauldron_%s_%s'%(side,tier),center2,(.105-tier*.02,.104-tier*.02,.046),steel if tier==0 else dark,bone,18,8)
        for k in range(3):
            ellipsoid('Armor_PauldronRivet',(center2[0]+sign*(k-1)*.036,-.105,center2[2]+.006),(.010,.007,.010),brass,bone,8,4)
# Conforming tapered bracers and split boots following actual bone geometry.
def sleeve(name,bone,a,b,r0,r1,matr):
    bo=rig.data.bones[bone];h=bo.head_local;t=bo.tail_local
    v0=h.lerp(t,a);v1=h.lerp(t,b);direction=v1-v0;q=direction.normalized().to_track_quat('Z','Y')
    n=18;vs=[]
    for p,r in [(v0,r0),(v0.lerp(v1,.5),(r0+r1)*.5*1.04),(v1,r1)]:
        for j in range(n):vs.append(tuple(p+q@Vector((r*cos(2*pi*j/n),r*sin(2*pi*j/n),0))))
    fs=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(2) for j in range(n)]
    obj=mesh(name,vs,fs,matr,bone)
    return obj
for side in ('l','r'):
    bn='lowerarm_'+side
    sleeve('Bracer_Leather_'+side,bn,.18,.98,.065,.047,leather)
    sleeve('Bracer_Cuff_'+side,bn,.17,.27,.068,.066,steel)
    sleeve('Bracer_Wrist_'+side,bn,.90,.99,.051,.050,brass)
    bn='calf_'+side
    sleeve('Boot_Tall_'+side,bn,.10,.98,.088,.066,dark)
    sleeve('Boot_Cuff_'+side,bn,.08,.20,.094,.092,leather)
    sleeve('Boot_Band_'+side,bn,.38,.48,.090,.088,leather)
    sleeve('Boot_Ankle_'+side,bn,.78,.88,.074,.072,leather)
# cape with sculpted folds, varied hem and red inner edge; exaggerated silhouette.
vs=[];weights=[];n=32
for k in range(11):
    t=k/10;z=1.06-.77*t
    for j in range(n+1):
        a=pi*j/n
        wave=(.012+.025*t)*cos(9*a)
        x=(.205+.19*t+wave)*cos(a);y=(.085+.19*t+wave)*sin(a)+.085
        z2=z-(.045*cos(3*a)+.025*cos(11*a))*t*t
        vs.append((x,y,z2));weights.append('spine_03' if t<.30 else ('spine_02' if t<.55 else 'pelvis'))
fs=[(k*(n+1)+j,k*(n+1)+j+1,(k+1)*(n+1)+j+1,(k+1)*(n+1)+j) for k in range(10) for j in range(n)]
mesh('Cloak_WeatheredWool',vs,fs,cape,weights)
tube('Cloak_Hem',vs[-(n+1):],.005,oxblood,'pelvis',5)
# Back-mounted quiver, arrows and recurved bow; recognizable original attachments.
tube('Quiver_Leather',[(.19,.17,.61),(.145,.22,.92),(.11,.23,1.15)],.057,leather,'spine_03',16)
for z in [.72,.97,1.10]:
    ellipsoid('Quiver_Band',(.19-(z-.61)*.145,.19+(z-.61)*.10,z),(.061,.059,.018),brass,'spine_03',14,6)
for i in range(4):
    x=.075+i*.023;tube('Arrow_%d'%i,[(x+.06,.22,.89),(x,.23,1.32)],.005,wood,'spine_03')
    ellipsoid('Arrow_Fletching_%d'%i,(x,.23,1.295),(.005,.017,.030),string,'spine_03',8,6)
pts=[(-.30+.125*sin(pi*i/20)-.022*sin(3*pi*i/20),.22,.38+1.00*i/20) for i in range(21)]
tube('Bow_Yew',pts,.016,wood,'spine_03')
tube('Bow_String',[pts[0],pts[-1]],.003,string,'spine_03')
# Fine scar on right cheek, projected onto actual skinned head surface in rest pose.
points=[]
for i in range(7):
    t=i/6;x=-.075-.028*t;z=1.35-.061*t
    ok,loc,norm,_=body.ray_cast(Vector((x,-1,z)),Vector((0,1,0)))
    if ok: points.append(tuple(loc+norm*.002))
# Raised test scar intentionally omitted from final review model.
rig['pilot_status']='Dark fantasy V2; MPFB donor rig, canonical retarget pending'
bpy.context.scene.frame_set(1)
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True)
for o in bpy.context.scene.objects:
    if o.type=='MESH':o.select_set(True)
bpy.context.view_layer.objects.active=rig
bpy.ops.file.pack_all();bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Ranger.blend'),compress=True)
bpy.ops.export_scene.gltf(filepath=str(OUT/'Ranger.glb'),export_format='GLB',use_selection=True,export_animations=False,export_all_influences=False)
print("Styled V2 model saved",OUT)
