"""V4 feminine sculpt pass: new actual face surfaces, eyes, lips and tailored armor silhouettes."""
import bpy,bmesh,json,math,os
from pathlib import Path
from mathutils import Vector
ROOT=Path(os.environ.get("KNIGHT_V3",Path.cwd()/"knight-female/out"))
OUT=Path(os.environ.get("KNIGHT_OUT",Path.cwd()/"knight-refine/out"));OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/"ModularKnightV3.blend"))
rig=bpy.data.objects["PrototypeRig"]
manifest=json.loads((ROOT/"equipment.json").read_text())
parts={n:bpy.data.objects[n] for ns in manifest["slots"].values() for n in ns}
rig.data.pose_position="REST"
for o in parts.values():o.hide_set(False);o.hide_render=False
bpy.context.view_layer.update()
def material(name,c,rough=.63):
    m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF");p.inputs["Base Color"].default_value=(*c,1);p.inputs["Roughness"].default_value=rough
    return m
skin=material("Female sculpt | warm porcelain skin",(.67,.405,.30),.72)
skin_dark=material("Female sculpt | ear shading",(.53,.265,.19),.78)
upperlip=material("Soft rose lip",(.34,.105,.092),.68)
lowerlip=material("Soft rose lip highlight",(.46,.19,.15),.62)
mouth=material("Smile crease",(.19,.047,.042),.78)
white=material("Warm ivory sclera",(.87,.84,.75),.40)
pupil=material("Deep espresso pupil and lashes",(.013,.010,.016),.43)
highlight=material("Catchlight",(.95,.95,.94),.3)
inner=material("Iris outer rim",(.032,.042,.038),.44)
SKINS={"CopperBraid_Head":(.69,.37,.255),"ChestnutBraid_Head":(.60,.34,.235),"MoonLong_Head":(.71,.50,.42),"SilverBob_Head":(.69,.43,.32),"RavenPony_Head":(.56,.32,.235),"RavenHatBob_Head":(.65,.38,.29),"SilverHatBob_Head":(.71,.49,.38),"EmberCrop_Head":(.69,.37,.255),"SilverCrop_Head":(.71,.50,.42),"RavenCrop_Head":(.56,.32,.235),"GoldenCrop_Head":(.69,.43,.32)}
# Face outline: gentle oval/heart taper, broad rounded cheeks, much smaller chin and sculpted nose.
# Rings define z, half-width, front y, back y.
RINGS=[(1.225,.025,-.055,.015),(1.25,.125,-.28,.20),(1.29,.228,-.355,.27),(1.34,.30,-.407,.329),(1.39,.368,-.443,.37),(1.45,.414,-.454,.404),(1.51,.447,-.462,.427),(1.57,.463,-.456,.446),(1.63,.468,-.453,.455),(1.70,.467,-.447,.459),(1.77,.45,-.426,.447),(1.84,.421,-.391,.425),(1.91,.377,-.346,.384),(1.97,.30,-.27,.31),(2.025,.195,-.16,.20),(2.061,.025,-.025,.025)]
def ring(z):
    for a,b in zip(RINGS,RINGS[1:]):
        if a[0]<=z<=b[0]:
            t=(z-a[0])/(b[0]-a[0]);return tuple(a[i]*(1-t)+b[i]*t for i in range(1,4))
    return RINGS[max(0, min(len(RINGS)-1,0 if z<RINGS[0][0] else len(RINGS)-1))][1:]
def face_y(x,z):
    rx,fy,by=ring(z)
    cy=(fy+by)/2;ry=(by-fy)/2
    return cy-ry*(max(0,1-(x/rx)**2)**.33)
def sculpt_nose(x,z):
    # Integrated small button tip and shallow bridge, rather than the old protruding wedge.
    return .048*math.exp(-((x/.060)**2+((z-1.488)/.047)**2))+.026*math.exp(-((x/.043)**2+((z-1.556)/.075)**2))
def surface(x,z):
    return face_y(x,z)-sculpt_nose(x,z)
def add(o,verts,faces,mat,smooth=True,colors=None):
    bm=bmesh.new();bm.from_mesh(o.data)
    if mat.name not in o.data.materials:o.data.materials.append(mat)
    mi=list(o.data.materials).index(mat)
    inv=o.matrix_world.inverted();vs=[bm.verts.new(inv@Vector(v)) for v in verts]
    deform=bm.verts.layers.deform.verify();idx=o.vertex_groups["head"].index
    for v in vs:v[deform][idx]=1.0
    cmap={v:i for i,v in enumerate(vs)}
    layer=bm.loops.layers.float_color.get("FaceTint") or (bm.loops.layers.float_color.new("FaceTint") if colors else None)
    for f in faces:
        p=bm.faces.new([vs[i] for i in f]);p.material_index=mi;p.smooth=smooth
        if colors:
            for loop in p.loops:loop[layer]=(*colors[cmap[loop.vert]],1)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update()
def strip_old_face(o):
    # Remove only the old skin/nose/eyes and eyebrow islands, preserving authored hairstyles/clasps.
    bm=bmesh.new();bm.from_mesh(o.data)
    uv=bm.loops.layers.uv.active
    delete=[]
    for p in bm.faces:
        c=sum((o.matrix_world@v.co for v in p.verts),Vector())/len(p.verts)
        u=sum(l[uv].uv.x for l in p.loops)/len(p.loops) if uv else 0
        old_brow=int(u*8)==1 and 1.65<c.z<1.80 and abs(c.x)<.37 and c.y<-.25
        if p.material_index==0 or old_brow:delete.append(p)
    bmesh.ops.delete(bm,geom=delete,context="FACES")
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context="VERTS")
    bm.to_mesh(o.data);bm.free();o.data.update()
def make_face(o,base):
    # Smooth, mostly flat-fronted parametric surface with cheek color in a vertex-color material.
    mat=skin.copy();mat.name=o.name+" skin";p=mat.node_tree.nodes.get("Principled BSDF")
    node=mat.node_tree.nodes.new("ShaderNodeVertexColor");node.layer_name="FaceTint";mat.node_tree.links.new(node.outputs["Color"],p.inputs["Base Color"])
    vs=[];colors=[];fs=[];n=64
    for z,rx,fy,by in RINGS:
        cy=(fy+by)/2;ry=(by-fy)/2
        for j in range(n):
            t=j*math.tau/n;x=rx*math.sin(t);c=math.cos(t)
            y=cy-ry*(math.copysign(abs(c)**.66,c))
            if c>0:y-=sculpt_nose(x,z)*min(1,c*2)
            vs.append((x,y,z))
            cheek=.24*math.exp(-(((abs(x)-.285)/.11)**2+((z-1.47)/.09)**2))*max(0,c)
            rose=(.76,.25,.21)
            colors.append(tuple(base[i]*(1-cheek)+rose[i]*cheek for i in range(3)))
    for k in range(len(RINGS)-1):
        for j in range(n):fs.append((k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j))
    fs += [tuple(reversed(range(n))),tuple(range((len(RINGS)-1)*n,len(RINGS)*n))]
    add(o,vs,fs,mat,True,colors)
    # Ears: softly shaped ovals / pointed tips for the two elven druid faces.
    ear=material(o.name+" ears",base,.70)
    for s in (-1,1):
        elf=o.name in ("CopperBraid_Head","MoonLong_Head")
        center=Vector((s*.445,.015,1.56))
        profile=[(-.025,-.10),(.055,-.085),(.115,.005),(.085,.095),(.04,.12),(-.035,.08)] if not elf else [(-.03,-.11),(.06,-.095),(.14,.025),(.22,.16),(.08,.12),(-.03,.09)]
        vs=[(center.x+s*x,center.y-.065,center.z+z) for x,z in profile]+[(center.x+s*x,center.y+.045,center.z+z) for x,z in profile]
        k=len(profile);fs=[tuple(range(k)),tuple(reversed(range(k,2*k)))]+[(i,(i+1)%k,(i+1)%k+k,i+k) for i in range(k)]
        add(o,vs,fs,ear,True)
        # small earring studs for long-haired and hat-bob designs, safely inside ear profile
        if o.name not in ("EmberCrop_Head","SilverCrop_Head","GoldenCrop_Head","RavenCrop_Head"):
            gem=material(o.name+" ear stud",(.63,.36,.11),.26)
            sphere(o,(s*.49,-.080,1.49),(.025,.020,.026),gem,n=10)
def sphere(o,center,rad,mat,n=16):
    x,y,z=center;rx,ry,rz=rad;vs=[(x,y,z-rz)]
    for k in range(1,8):
        phi=-math.pi/2+k*math.pi/8
        for i in range(n):
            th=i*math.tau/n;vs.append((x+rx*math.cos(phi)*math.cos(th),y+ry*math.cos(phi)*math.sin(th),z+rz*math.sin(phi)))
    vs.append((x,y,z+rz));fs=[(0,1+(i+1)%n,1+i) for i in range(n)]
    for j in range(6):
        for i in range(n):
            a=1+j*n+i;b=1+j*n+(i+1)%n;fs.append((a,b,b+n,a+n))
    fs += [(1+6*n+i,1+6*n+(i+1)%n,len(vs)-1) for i in range(n)]
    add(o,vs,fs,mat)
def curve(o,pts,radii,mat,n=8):
    vs=[]
    for j,(point,r) in enumerate(zip(pts,radii)):
        p=Vector(point);a=Vector(pts[max(0,j-1)]);b=Vector(pts[min(len(pts)-1,j+1)])
        axis=(b-a).normalized();u=axis.cross(Vector((0,1,0))).normalized();v=axis.cross(u)
        for i in range(n):vs.append(tuple(p+r*(u*math.cos(i*math.tau/n)+v*math.sin(i*math.tau/n))))
    fs=[tuple(reversed(range(n))),tuple(range(len(vs)-n,len(vs)))]+[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(pts)-1) for i in range(n)]
    add(o,vs,fs,mat)
def lens(o,x,z,rx,rz,mat,offset,bulge,tilt=0,n=32,almond=False):
    vs=[(x,surface(x,z)-offset-bulge,z)]
    for rad in (.33,.66,1):
        for i in range(n):
            t=i*math.tau/n;dx=rx*rad*math.cos(t);dz=rz*rad*math.sin(t)
            if almond:dz*=.85+.15*abs(math.sin(t))
            X=x+dx;Z=z+dz+tilt*dx/rx
            y=surface(X,Z)-offset-bulge*(1-rad*rad)
            vs.append((X,y,Z))
    fs=[(0,1+i,1+(i+1)%n) for i in range(n)]
    for j in range(2):
        for i in range(n):
            a=1+j*n+i;b=1+j*n+(i+1)%n;fs.append((a,b,b+n,a+n))
    add(o,vs,fs,mat)
def eyes(o):
    # deliberately feminine stylized almond eyes: dark upper lashes, colored irises, highlight and fine brows
    col=(.16,.34,.19) if "Copper" in o.name or "Chestnut" in o.name else (.14,.34,.51) if "Silver" in o.name or "Moon" in o.name else (.25,.13,.085)
    iris=material(o.name+" iris",col,.39)
    hair=next(m for m in o.data.materials if m and m.name.startswith(o.name+" hair"))
    hair_color=tuple(hair.diffuse_color[:3]);brow=material(o.name+" fine brow",tuple(c*.53 for c in hair_color),.73)
    for sign in (-1,1):
        x=sign*.195;z=1.611;rx=.112;rz=.092;tilt=sign*.021
        lens(o,x,z,rx,rz,white,.014,.039,tilt=tilt,almond=True)
        # mostly filled iris rather than human-realistic wide whites, retains toy-like art direction
        irisx=x-sign*.009
        lens(o,irisx,z+.004,.068,.082,inner,.051,.009,tilt=tilt*.35)
        lens(o,irisx,z+.004,.058,.073,iris,.060,.006,tilt=tilt*.35)
        lens(o,irisx,z+.012,.035,.052,pupil,.067,.006)
        for dx,dz,rad in [(-.020,.037,.017),(.014,-.026,.008)]:
            X=irisx+dx;Z=z+dz;sphere(o,(X,surface(X,Z)-.079,Z),(rad,.010,rad),highlight,n=10)
        # fine curved upper eyelid and a two tapered lash flicks on the outer edge
        pts=[]
        for i in range(13):
            t=math.pi-i*math.pi/12
            dx=rx*math.cos(t);Z=z+rz*math.sin(t)*(.85+.15*abs(math.sin(t)))+tilt*dx/rx;X=x+dx
            pts.append((X,surface(X,Z)-.020,Z))
        curve(o,pts,[.005+.006*math.sin(i*math.pi/12) for i in range(13)],pupil)
        X=x+sign*rx;Z=z+tilt*sign;Y=surface(X,Z)-.024
        for p in [(.023,.036),(.036,.017)]:
            q=(X+sign*p[0],surface(X+sign*p[0],Z+p[1])-.026,Z+p[1])
            curve(o,[(X-sign*.012,Y,Z+.013),(X,Y,Z),q],[.009,.009,.0015],pupil,n=6)
        # brow follows an arc; clean tapered shape, less heavy than the male eyebrow.
        pts=[]
        for i in range(9):
            f=i/8;X=sign*(.09+.215*f);Z=1.738+.044*math.sin(math.pi*f)-.015*f
            pts.append((X,surface(X,Z)-.012,Z))
        curve(o,pts,[.006+.010*math.sin(math.pi*i/8) for i in range(9)],brow)
def lips(o):
    # Small stylized smiling lips shaped on the surface, no protruding legacy male mouth.
    xw=.095;z=1.378
    def strip(mat,top,bottom):
        vs=[]
        for i in range(15):
            x=-xw+2*xw*i/14;f=x/xw
            for zz in (top(f),bottom(f)):
                vs.append((x,surface(x,zz)-.006-.010*(1-f*f),zz))
        faces=[(2*i,2*i+1,2*i+3,2*i+2) for i in range(14)]
        add(o,vs,faces,mat,True)
    def smile(f):return z+.016*f*f
    strip(upperlip,lambda f:smile(f)+.018*(1-f*f)+.004*math.sin(abs(f)*math.pi*2),smile)
    strip(lowerlip,smile,lambda f:smile(f)-.017*(1-f*f))
    pts=[]
    for i in range(15):
        f=-1+2*i/14;x=xw*f;zz=smile(f);pts.append((x,surface(x,zz)-.020,zz))
    curve(o,pts,[.0015+.0028*math.sin(math.pi*i/14) for i in range(15)],mouth,n=6)
for name in manifest["female_faces"]:
    o=parts[name];strip_old_face(o);make_face(o,SKINS[name]);eyes(o);lips(o)
# Tailored female armor, not exaggerated proportions: a tighter waist and gently flared hips,
# rounded chest silhouette, slightly more tapered boots and arm widths. Bone centres stay put.
for preset in manifest["female_presets"]:
    for name in manifest["presets"][preset]:
        o=parts[name];slot=o["equipment_slot"]
        if slot not in ("torso","arm_left","arm_right","leg_left","leg_right"):continue
        inv=o.matrix_world.inverted()
        for v in o.data.vertices:
            p=o.matrix_world@v.co;x,y,z=p
            if slot=="torso":
                # Waist below the belt; broad shoulder armor and original hand positions remain intact.
                waist=.19*math.exp(-((z-.76)/.175)**2)
                hip=.10*math.exp(-((z-.48)/.14)**2)
                shoulder=.035*math.exp(-((z-1.15)/.12)**2)
                p.x=x*(1-waist+hip-shoulder)
                if y<0:
                    p.y=y*(1-.09*math.exp(-((z-.78)/.16)**2))
                    p.y-=.025*math.exp(-((z-1.01)/.13)**2)*math.exp(-((abs(x)-.16)/.18)**2)
            elif slot.startswith("arm"):
                # Reduce thickness around the original T-pose bone axis rather than shifting the skeleton.
                p.y=y*.94;p.z=1.107+(z-1.107)*.93
            else:
                s=1 if slot=="leg_left" else -1;center=s*.171
                p.x=center+(x-center)*.92
            v.co=inv@p
# Preserve all male meshes and existing preset names; regenerated female face/armor geometry only.
manifest["version"]=4
manifest["source"]+="; V4 original feminine face sculpt and tailored armor silhouettes"
manifest["female_revision"]="V4 feminine face: rounded jaw, integrated small nose, almond eyes with lashes and colored iris, soft lips, skin-tone variation; tailored armor silhouette"
(OUT/"equipment.json").write_text(json.dumps(manifest,indent=2)+"\n")
rig.data.pose_position="POSE"
def show(key):
    for n,o in parts.items():o.hide_render=n not in manifest["presets"][key];o.hide_set(n not in manifest["presets"][key])
def pose(anim,frame=12):
    for tr in rig.animation_data.nla_tracks:tr.mute=True
    rig.animation_data.action=None
    next(t for t in rig.animation_data.nla_tracks if t.name==anim).mute=False
    bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
scene=bpy.context.scene;scene.cycles.samples=64;scene.render.resolution_x=650;scene.render.resolution_y=780;scene.render.resolution_percentage=100
scene.camera.data.ortho_scale=3.55
preview=[("grovekeeper","Idle"),("dawnshield","Idle"),("briarshot","2H_Ranged_Aiming"),("starweaver","Spellcasting"),("wildheart","Idle"),("moonbloom","Idle"),("dawnsage","Idle"),("hexweaver","Spellcasting")]
pilot=os.environ.get("PILOT_ONLY")=="1"
if not pilot:
    for tr in rig.animation_data.nla_tracks:tr.mute=False
    bpy.ops.object.select_all(action="DESELECT");rig.select_set(True)
    for o in parts.values():o.hide_set(False);o.hide_render=False;o.select_set(True)
    bpy.context.view_layer.objects.active=rig
    bpy.ops.export_scene.gltf(filepath=str(OUT/"ModularKnightV4.glb"),export_format="GLB",use_selection=True,export_animations=True,export_animation_mode="NLA_TRACKS",export_extras=True,export_yup=True,export_vertex_color="MATERIAL")
    show("grovekeeper");pose("Idle");bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"ModularKnightV4.blend"))
if not pilot:scene.cycles.samples=40
for key,anim in preview[:2] if pilot else [(k,a) for k,a in preview if not (OUT/(k+".png")).exists()]:
    show(key);pose(anim,12);scene.render.filepath=str(OUT/(key+".png"));bpy.ops.render.render(write_still=True)
print("DONE",len(parts),len(manifest["presets"]),len(manifest["animations"]))
