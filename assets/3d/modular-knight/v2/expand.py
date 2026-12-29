"""Add original gear and armor variations to the pinned modular Knight V1 source."""
import bpy,bmesh,json,math,os,struct
from pathlib import Path
from mathutils import Vector
ROOT=Path(os.environ.get("KNIGHT_V1",Path.cwd()/"knight-pilot/out"))
OUT=Path(os.environ.get("KNIGHT_OUT",Path.cwd()/"knight-expansion/out"));OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/"ModularKnight.blend"))
rig=bpy.data.objects["PrototypeRig"]
manifest=json.loads((ROOT/"equipment.json").read_text())
parts={n:bpy.data.objects[n] for names in manifest["slots"].values() for n in names}
rig.data.pose_position="REST"
for o in parts.values():o.hide_set(False);o.hide_render=False
bpy.context.view_layer.update()
def mkmat(name,c,m=0,r=.7,glow=0):
    a=bpy.data.materials.new(name);a.diffuse_color=(*c,1);a.use_nodes=True
    p=a.node_tree.nodes.get("Principled BSDF");p.inputs["Base Color"].default_value=(*c,1);p.inputs["Metallic"].default_value=m;p.inputs["Roughness"].default_value=r
    if glow:p.inputs["Emission Color"].default_value=(*c,1);p.inputs["Emission Strength"].default_value=glow
    return a
# Names, role and colors are deliberate new designs; retain original silhouette/weights.
# Each palette has main fabric/armor, trim, leather, steel, dark, gem, fur.
SETUPS=[
 ("Sunwarden","knight","Knight",(.49,.56,.63),(.69,.38,.085),(.16,.075,.035),(.73,.79,.83),(.09,.11,.15),(.12,.35,.64),(.28,.23,.17)),
 ("Graveguard","knight","Knight",(.065,.09,.12),(.46,.18,.085),(.095,.038,.026),(.32,.39,.46),(.035,.04,.055),(.46,.035,.055),(.13,.11,.12)),
 ("Thornwatch","ranger","Rogue",(.06,.18,.105),(.44,.31,.12),(.19,.095,.042),(.47,.52,.46),(.035,.08,.055),(.31,.65,.22),(.24,.18,.12)),
 ("Nightveil","ranger","Rogue",(.095,.10,.18),(.25,.39,.43),(.075,.048,.085),(.43,.49,.61),(.034,.034,.06),(.34,.15,.57),(.14,.13,.2)),
 ("Frostweaver","mage","Mage",(.09,.24,.39),(.55,.67,.77),(.10,.14,.20),(.51,.67,.76),(.05,.08,.18),(.20,.73,.92),(.35,.48,.57)),
 ("Emberbinder","mage","Mage",(.30,.055,.035),(.79,.43,.095),(.17,.065,.035),(.55,.37,.21),(.10,.035,.04),(.95,.24,.045),(.30,.15,.1)),
 ("Ironfang","barbarian","Barbarian",(.21,.26,.25),(.50,.40,.25),(.21,.105,.048),(.43,.48,.50),(.075,.09,.09),(.2,.37,.32),(.28,.24,.18)),
 ("Bloodoath","barbarian","Barbarian",(.27,.055,.055),(.59,.28,.095),(.15,.052,.033),(.32,.32,.36),(.07,.06,.07),(.72,.08,.035),(.24,.12,.11)),
]
# source atlas tiles in visual (top-to-bottom) rows; S stays original skin where applicable.
TILES={
 "Knight":["S L D A D L L A","C F A A D T L D","F U C L U U D D","D D D D D D D D"],
 "Rogue":["S L D F D L L U","A A F F D L L L","S A G L L L U D","G T G G G S S S"],
 "Mage":["S D D F F T L U","A A C A A L U A","F C G L U U G S","T T T D D D U S"],
 "Barbarian":["S U D A D L L U","A A F F U L L U","T T A U U U D U","D S S D D D D D"]}
def palette(setup):
    name,role,src,*rgb=setup
    a,t,l,f,d,g,u=rgb
    return {"A":mkmat(name+" primary",a,.65 if role=="knight" else .06,.38 if role=="knight" else .79),
            "T":mkmat(name+" trim",t,.72,.38),"L":mkmat(name+" leather",l,.04,.72),
            "F":mkmat(name+" steel",f,.78,.29),"D":mkmat(name+" shadow",d,.25,.63),
            "G":mkmat(name+" crystal",g,.14,.26,.35 if role=="mage" else 0),
            "U":mkmat(name+" fur/lining",u,.0,.91),"C":mkmat(name+" cloth",a,.0,.81)}
def add_slot(o,slot):
    parts[o.name]=o;manifest["slots"][slot].append(o.name)
    o["equipment_slot"]=slot;o["source_part"]=o.name
def copy(name,src,slot,pal,atlas,weapon=False):
    a=parts[src];o=a.copy();o.data=a.data.copy();o.name=name;bpy.context.collection.objects.link(o)
    old=o.data.materials[0]
    uv=o.data.uv_layers.active.data if o.data.uv_layers.active else None
    o.data.materials.clear();o.data.materials.append(old)
    codes=list(pal)
    for m in pal.values():o.data.materials.append(m)
    tiles=[r.split() for r in TILES[atlas]]
    if uv:
        for p in o.data.polygons:
            u=sum(uv[i].uv.x for i in p.loop_indices)/len(p.loop_indices);v=sum(uv[i].uv.y for i in p.loop_indices)/len(p.loop_indices)
            k=tiles[max(0,min(3,int((1-v)*4)))][max(0,min(7,int(u*8)))]
            if "Grimoire" in name and k in ("F","U"):k="S"
            elif weapon and k=="S":k="L"
            p.material_index=0 if k=="S" else codes.index(k)+1
    o.hide_set(False);o.hide_render=False
    add_slot(o,slot);return o
def meshappend(o,verts,faces,mat,weight=None):
    bm=bmesh.new();bm.from_mesh(o.data)
    if mat.name not in o.data.materials: o.data.materials.append(mat)
    mi=list(o.data.materials).index(mat)
    inv=o.matrix_world.inverted();vs=[bm.verts.new(inv@Vector(v)) for v in verts]
    if weight:
        deform=bm.verts.layers.deform.verify();idx=o.vertex_groups[weight].index
        for v in vs:v[deform][idx]=1.0
    for face in faces:
        p=bm.faces.new([vs[i] for i in face]);p.material_index=mi;p.smooth=False
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update()
def ellipsoid(o,center,radii,mat,weight=None,n=10):
    x,y,z=center;rx,ry,rz=radii
    verts=[(x,y,z-rz)]
    for ang in [-math.pi/4,0,math.pi/4]:
        for i in range(n):
            th=2*math.pi*i/n;verts.append((x+rx*math.cos(ang)*math.cos(th),y+ry*math.cos(ang)*math.sin(th),z+rz*math.sin(ang)))
    verts.append((x,y,z+rz));faces=[]
    for i in range(n):faces.append((0,1+(i+1)%n,1+i))
    for j in range(2):
        for i in range(n): a=1+j*n+i;b=1+j*n+(i+1)%n;faces.append((a,b,b+n,a+n))
    for i in range(n):faces.append((1+2*n+i,1+2*n+(i+1)%n,len(verts)-1))
    meshappend(o,verts,faces,mat,weight)
def prism(o,points,y0,y1,mat,weight=None): # outline on front XZ plane
    n=len(points);vs=[(x,y,z) for y in (y0,y1) for x,z in points]
    fs=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    meshappend(o,vs,fs,mat,weight)
def shaft(o,a,b,r1,r2,m,n=8):
    a,b=Vector(a),Vector(b);axis=(b-a).normalized();ref=Vector((0,0,1))
    if abs(axis.dot(ref))>.98:ref=Vector((1,0,0))
    u=axis.cross(ref).normalized();v=axis.cross(u)
    vs=[tuple(c+r*(u*math.cos(i*math.tau/n)+v*math.sin(i*math.tau/n))) for c,r in ((a,r1),(b,r2)) for i in range(n)]
    fs=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    meshappend(o,vs,fs,m)
def fresh_weapon(name,slot,template,pal):
    a=parts[template];o=a.copy();o.data=bpy.data.meshes.new(name+"_mesh");o.name=name;bpy.context.collection.objects.link(o);o.hide_set(False);o.hide_render=False
    add_slot(o,slot);bpy.context.view_layer.update()
    return o
def weapon(name,kind,slot,template,pal):
    o=fresh_weapon(name,slot,template,pal);x=-.883 if slot=="main_hand" else .883;z=1.049
    # The handle shares the original hand socket center; sculpt along forward -Y.
    length={"mace":.94,"hammer":1.12,"dagger":.63,"sabre":1.05,"wand":.68,"staff":1.20,"greatsword":1.41}[kind]
    rear=.78 if kind=="staff" else .37 if kind=="greatsword" else .22
    front=-.19 if kind in ("dagger","sabre","greatsword") else -length
    shaft(o,(x,rear,z),(x,front,z),.055,.043,pal["L"])
    for yy in (rear-.025,.11,-.15):shaft(o,(x,yy-.025,z),(x,yy+.025,z),.085,.085,pal["T"])
    if kind in ("mace","hammer"):
        y=-length+.08
        if kind=="mace":
            ellipsoid(o,(x,y,z),(.17,.22,.17),pal["F"],n=8)
            for i in range(6):
                a=i*math.tau/6;cx=x+.15*math.cos(a);cz=z+.15*math.sin(a)
                ellipsoid(o,(cx,y,cz),(.065,.17,.065),pal["T"],n=6)
        else:
            shaft(o,(x-.28,y,z),(x+.28,y,z),.18,.18,pal["F"],n=6)
            for s in (-1,1):shaft(o,(x+s*.23,y,z),(x+s*.32,y,z),.195,.156,pal["T"],n=6)
    elif kind in ("dagger","sabre","greatsword"):
        # Faceted diamond cross-section blade with authored tapered/canted tip.
        width={"dagger":.105,"sabre":.15,"greatsword":.21}[kind]
        yy=-.19; tipx=x+(.17 if kind=="sabre" else 0)
        stations=[(x,yy,width*.62),(x,-.33,width),(x+(tipx-x)*.6,-length+.13,width*.77),(tipx,-length,0.006)]
        vs=[]
        for cx,y,w in stations:vs += [(cx-w,y,z),(cx,y,z+.048),(cx+w,y,z),(cx,y,z-.048)]
        fs=[(0,1,2,3)]+[(j*4+i,j*4+(i+1)%4,(j+1)*4+(i+1)%4,(j+1)*4+i) for j in range(len(stations)-1) for i in range(4)]+[(12,15,14,13)]
        meshappend(o,vs,fs,pal["F"])
        shaft(o,(x-width-.055,-.19,z),(x+width+.055,-.19,z),.055,.055,pal["T"],n=6)
        ellipsoid(o,(x,rear,z),(.08,.08,.08),pal["G"],n=8)
    else:
        cy=-length+.06
        for yy in (-.22,cy+.23):shaft(o,(x,yy-.035,z),(x,yy+.035,z),.085,.085,pal["T"])
        size=.13 if kind=="wand" else .19
        ellipsoid(o,(x,cy,z),(size,.22 if kind=="staff" else .14,size),pal["G"],n=6)
        for i in range(3):
            a=i*math.tau/3;shaft(o,(x+.06*math.cos(a),cy+.25,z+.06*math.sin(a)),(x+size*math.cos(a),cy-.025,z+size*math.sin(a)),.032,.025,pal["T"],n=6)
    return o
# For a hood, reuse the official same-rig Hooded Rogue head only. No new unverified licenses.
hoodroot=Path(os.environ.get("KAYKIT_ROOT",Path.cwd()/"kaykit-adventure/addons/kaykit_character_pack_adventures/Characters/gltf"))
bpy.ops.import_scene.gltf(filepath=str(hoodroot/"Rogue_Hooded.glb"))
imported=list(bpy.context.selected_objects);dr=next(o for o in imported if o.type=="ARMATURE")
assert set(b.name for b in dr.data.bones)==set(b.name for b in rig.data.bones)
for b in dr.data.bones:assert max(abs(a-c) for row1,row2 in zip(b.matrix_local,rig.data.bones[b.name].matrix_local) for a,c in zip(row1,row2))<1e-5
hood=next(o for o in imported if o.type=="MESH" and o.name.startswith("Rogue_Head_Hooded"))
hood.parent=rig
for modifier in hood.modifiers:
    if modifier.type=="ARMATURE":modifier.object=rig
hood.name="Hooded_Head";add_slot(hood,"face")
for o in imported:
    if o not in (hood,dr) and o.type=="MESH":bpy.data.objects.remove(o,do_unlink=True)
bpy.data.objects.remove(dr,do_unlink=True)
bpy.context.view_layer.update()
slots=[("Body","torso"),("ArmLeft","arm_left"),("ArmRight","arm_right"),("LegLeft","leg_left"),("LegRight","leg_right")]
preview=[]
for i,setup in enumerate(SETUPS):
    name,role,src,*_=setup;pal=palette(setup);key=name.lower()
    equip=[]
    for tail,slot in slots:
        o=copy(name+"_"+tail,src+"_"+tail,slot,pal,src)
        if tail=="Body":
            # layered geometric front badge, and trim clasp; weighted to chest.
            prism(o,[(-.095,1.14),(0,1.19),(.095,1.14),(.075,1.02),(0,.96),(-.075,1.02)],-.365,-.315,pal["T"],"chest")
            prism(o,[(-.047,1.105),(0,1.145),(.047,1.105),(0,1.025)],-.392,-.36,pal["G"],"chest")
        if tail.startswith("Arm"):
            sign=1 if tail.endswith("Left") else -1;bn="upperarm.l" if sign==1 else "upperarm.r"
            if role in ("knight","barbarian"):
                # Shoulder guards are attached to the upperarm; varied thickness and bevels.
                ellipsoid(o,(sign*.30,-.015,1.20),(.19,.205,.12 if role=="knight" else .145),pal["T"] if i%2==0 else pal["D"],bn)
                ellipsoid(o,(sign*.305,-.025,1.235),(.16,.18,.105),pal["A"] if role=="knight" else pal["U"],bn)
            else:
                ellipsoid(o,(sign*.28,-.02,1.20),(.125,.16,.075),pal["L"],bn)
        if tail.startswith("Leg") and role in ("knight","barbarian"):
            sign=1 if tail.endswith("Left") else -1;bn="lowerleg.l" if sign==1 else "lowerleg.r"
            ellipsoid(o,(sign*.171,-.115,.265),(.091,.072,.085),pal["T"],bn,n=8)
        equip.append(o.name)
    cape=copy(name+"_Cape",src+"_Cape","cape",pal,src)
    # shorten scout and barbarian capes via a smooth taper of bottom vertices in world rest.
    if role in ("ranger","barbarian"):
        inv=cape.matrix_world.inverted()
        for v in cape.data.vertices:
            w=cape.matrix_world@v.co
            w.z=.45+(w.z-.45)*(.76 if role=="ranger" else .88) if w.z<.45 else w.z
            v.co=inv@w
    equip.append(cape.name)
    face="Dusk_Head"
    if role=="knight":
        helmet=copy(name+"_Helm","Knight_Helmet","helmet",pal,"Knight")
        # Raised central forehead emblem; no visor alteration.
        prism(helmet,[(-.07,2.05),(0,2.18),(.07,2.05),(0,1.98)],-.61,-.55,pal["T"])
        equip.append(helmet.name);face="Cropped_Head"
        if name=="Graveguard":
            for sign in (-1,1):
                shaft(helmet,(sign*.39,.10,2.24),(sign*.48,.14,2.46),.10,.055,pal["D"],n=6)
                shaft(helmet,(sign*.48,.14,2.46),(sign*.43,.20,2.58),.055,.007,pal["T"],n=6)
        if i%2==0:
            w=weapon(name+"_Flanged_Mace","mace","main_hand","1H_Sword",pal);shield=copy(name+"_Tower_Shield","Rectangle_Shield","off_hand",pal,"Knight",True)
        else:
            w=weapon(name+"_Greatblade","greatsword","main_hand","2H_Sword",pal);shield=None;manifest["two_handed"].append(w.name)
    elif role=="ranger":
        if i%2==0:
            w=copy(name+"_Hunting_Crossbow","2H_Crossbow","main_hand",pal,"Rogue",True);shield=None;manifest["two_handed"].append(w.name)
        else:
            h=copy(name+"_Hooded_Head","Hooded_Head","face",pal,"Rogue");face=h.name
            w=weapon(name+"_Curved_Blade","sabre","main_hand","1H_Sword",pal)
            shield=weapon(name+"_Parrying_Dagger","dagger","off_hand","Knife_Offhand",pal)
    elif role=="mage":
        helmet=copy(name+"_Spellhat","Mage_Hat","helmet",pal,"Mage");equip.append(helmet.name);face="Cropped_Head";manifest["helmet_faces"][helmet.name]=face
        # A faceted gemstone clasp below crown, positioned on original band.
        ellipsoid(helmet,(0,-.58,1.91),(.105,.055,.12),pal["G"],n=8)
        if i%2==0:
            w=weapon(name+"_Crystal_Staff","staff","main_hand","2H_Staff",pal);shield=None;manifest["two_handed"].append(w.name)
        else:
            w=weapon(name+"_Ember_Wand","wand","main_hand","1H_Wand",pal);shield=copy(name+"_Grimoire","Spellbook_open","off_hand",pal,"Mage",True)
    else:
        helmet=copy(name+"_Pelt_Helm","Barbarian_Hat","helmet",pal,"Barbarian");equip.append(helmet.name);face="Cropped_Head";manifest["helmet_faces"][helmet.name]=face
        if name=="Bloodoath":
            for sign in (-1,1):
                shaft(helmet,(sign*.40,-.05,2.13),(sign*.63,.02,2.25),.12,.077,pal["T"],n=7)
                shaft(helmet,(sign*.63,.02,2.25),(sign*.67,.08,2.45),.077,.006,pal["U"],n=7)
        if i%2==0:
            w=weapon(name+"_Warhammer","hammer","main_hand","1H_Sword",pal);shield=copy(name+"_Hide_Shield","Barbarian_Round_Shield","off_hand",pal,"Barbarian",True)
        else:
            w=copy(name+"_Greataxe","2H_Axe","main_hand",pal,"Barbarian",True);shield=None;manifest["two_handed"].append(w.name)
    equip += [face,w.name]
    if shield:equip.append(shield.name)
    # keep optional head/hand slots mutually exclusive
    manifest["presets"][key]=equip
    preview.append((key,("2H_Ranged_Aiming" if name=="Thornwatch" else "Spellcasting" if name=="Emberbinder" else "Idle" if name in ("Graveguard","Frostweaver") else "2H_Melee_Idle" if w.name in manifest["two_handed"] else "Idle")))
manifest["source"] += "; Rogue_Hooded from same upstream pin; V2 original gear geometry and recolors"
manifest["expansion_classes"]={role:[s[0].lower() for s in SETUPS if s[1]==role] for role in ["knight","ranger","mage","barbarian"]}
manifest["version"]=2
manifest["face_blocks_helmet"]=["Hooded_Head","Nightveil_Hooded_Head"]
manifest["default"]="dusk_knight"
for name,items in manifest["presets"].items():
    assert all(n in parts for n in items),name
    assert len({parts[n]["equipment_slot"] for n in items})==len(items),name
(OUT/"equipment.json").write_text(json.dumps(manifest,indent=2)+"\n")
# export all gear on the one original skeleton; source scene lights excluded
rig.data.pose_position="POSE"
for tr in rig.animation_data.nla_tracks:tr.mute=False
bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
for o in parts.values():o.hide_set(False);o.hide_render=False;o.select_set(True)
bpy.context.view_layer.objects.active=rig
bpy.ops.export_scene.gltf(filepath=str(OUT/"ModularKnightV2.glb"),export_format="GLB",use_selection=True,export_animations=True,export_animation_mode="NLA_TRACKS",export_extras=True,export_yup=True)
def show(key):
    for n,o in parts.items():o.hide_render=n not in manifest["presets"][key];o.hide_set(n not in manifest["presets"][key])
def pose(anim,frame=12):
    for tr in rig.animation_data.nla_tracks:tr.mute=True
    rig.animation_data.action=None
    next(t for t in rig.animation_data.nla_tracks if t.name==anim).mute=False
    bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
show("sunwarden");pose("Idle")
bpy.ops.file.pack_all()
scene=bpy.context.scene
scene.cycles.samples=40;scene.render.resolution_x=530;scene.render.resolution_y=640;scene.render.resolution_percentage=100
scene.camera.data.ortho_scale=4.1
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"ModularKnightV2.blend"))
for key,anim in preview:
    show(key);pose(anim,12)
    scene.render.filepath=str(OUT/(key+".png"));bpy.ops.render.render(write_still=True)
print("DONE",len(parts),len(manifest["presets"]),len(manifest["animations"]))
