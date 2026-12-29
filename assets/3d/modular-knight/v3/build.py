"""V3 female character/class expansion on the verified modular Knight V2 rig."""
import bpy,bmesh,json,math,os,struct
from pathlib import Path
from collections import defaultdict
from mathutils import Vector
ROOT=Path(os.environ.get("KNIGHT_V2",Path.cwd()/"knight-expansion/out"))
OUT=Path(os.environ.get("KNIGHT_OUT",Path.cwd()/"knight-female/out"));OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/"ModularKnightV2.blend"))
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
            if any(q in name for q in ("Grimoire","Tome","Hexbook","Prayerbook")) and k in ("F","U"):k="S"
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
# V3 new sculpted hairstyles & facial variants. The original head topology, skin atlas and rig remain.
def copy_head(name,src,color,style="crop",elf=False):
    o=parts[src].copy();o.data=parts[src].data.copy();o.name=name;bpy.context.collection.objects.link(o);o.hide_set(False);o.hide_render=False
    add_slot(o,"face");bpy.context.view_layer.update()
    uv=o.data.uv_layers.active.data
    hair=mkmat(name+" hair",color,.0,.63)
    highlight=mkmat(name+" hair highlight",tuple(min(1,c*1.25+.012) for c in color),.0,.65)
    o.data.materials.append(hair);hairidx=len(o.data.materials)-1
    island_verts=defaultdict(set);pallet=defaultdict(set)
    for p in o.data.polygons:
        u=sum(uv[i].uv.x for i in p.loop_indices)/len(p.loop_indices)
        c=int(u*8);pallet[c].update(p.vertices)
        if c==1:p.material_index=hairidx
    # Use connected components welded by coordinate so UV seams do not split a brow.
    def islands(ids):
        ids=set(ids);adj=defaultdict(set);byco=defaultdict(set)
        for i in ids:byco[tuple(round(x,5) for x in o.data.vertices[i].co)].add(i)
        for g in byco.values():
            for i in g:adj[i].update(g)
        for e in o.data.edges:
            a,b=e.vertices
            if a in ids and b in ids:adj[a].add(b);adj[b].add(a)
        while ids:
            seed=ids.pop();stack=[seed];island={seed}
            while stack:
                for n in adj[stack.pop()]&ids:ids.remove(n);island.add(n);stack.append(n)
            yield island
    hair_islands=sorted(islands(pallet[1]),key=len,reverse=True)
    eye_islands=sorted(islands(pallet[2]),key=len,reverse=True)
    # Slightly finer and softer brows, proportionately larger stylized eyes. Face and skin share original UVs.
    for g in hair_islands[1:]:
        if len(g)<8:continue
        z=sum(o.data.vertices[i].co.z for i in g)/len(g)
        for i in g:o.data.vertices[i].co.z=z+(o.data.vertices[i].co.z-z)*.68
    for g in eye_islands:
        if len(g)<8:continue
        c=sum((o.data.vertices[i].co for i in g),Vector())/len(g)
        for i in g:
            v=o.data.vertices[i].co
            v.z=c.z+(v.z-c.z)*1.10
            v.x=c.x+(v.x-c.x)*1.05
    # A subtle narrower jaw retains the original toy-like head proportions.
    for i in pallet[0]:
        v=o.data.vertices[i].co
        if v.z<1.55:v.x*=.96
    # Shape ear tips only, on selected druid variants; one design choice, not a new species rig.
    if elf:
        inv=o.matrix_world.inverted()
        for i in pallet[0]:
            v=o.data.vertices[i];w=o.matrix_world@v.co
            if abs(w.x)>.43 and 1.48<w.z<1.88:
                fac=min(1,max(0,(abs(w.x)-.43)/.1));w.x+=math.copysign(.09*fac,w.x);w.z+=.1*fac;v.co=inv@w
    # Parametric swept locks in world rest, weighted to the head joint. Low-poly segmented curves.
    def lock(points,radii,material,n=8):
        # Catmull-Rom sample the sculpted locks instead of leaving angular elbow joints.
        ps=[Vector(p) for p in points];rs=radii[:];points=[];radii=[]
        for j in range(len(ps)-1):
            a,b,c,d=ps[max(0,j-1)],ps[j],ps[j+1],ps[min(len(ps)-1,j+2)]
            for k in range(3):
                t=k/3
                points.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t))
                radii.append(rs[j]*(1-t)+rs[j+1]*t)
        points.append(ps[-1]);radii.append(rs[-1])
        verts=[]
        for j,p in enumerate(points):
            p=Vector(p);a=Vector(points[max(0,j-1)]);b=Vector(points[min(len(points)-1,j+1)])
            axis=(b-a).normalized();ref=Vector((0,1,0))
            if abs(axis.dot(ref))>.95:ref=Vector((1,0,0))
            u=axis.cross(ref).normalized();v=axis.cross(u)
            r=radii[j]
            for i in range(n):verts.append(tuple(p+r*(u*math.cos(i*math.tau/n)+v*math.sin(i*math.tau/n))))
        fs=[tuple(reversed(range(n)))]+[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(points)-1) for i in range(n)]+[tuple(range((len(points)-1)*n,len(points)*n))]
        meshappend(o,verts,fs,material,"head")
    # Full sculpted styles use the unmodified scalp; cropped versions fit closed helmets.
    if style in ("braids","bob","pony","long"):
        for sign in (-1,1):
            # Swept side locks skirt the face rather than covering the eyes.
            lock([(sign*.24,-.23,2.12),(sign*.37,-.29,2.02),(sign*.46,-.23,1.78),(sign*.46,-.14,1.60)], [.09,.105,.095,.018],hair)
        if style=="bob":
            for sign in (-1,1):
                lock([(sign*.29,.20,2.04),(sign*.43,.24,1.83),(sign*.43,.17,1.50),(sign*.36,.08,1.34)],[.16,.18,.14,.025],hair,10)
            lock([(0,.26,2.03),(0,.35,1.79),(0,.32,1.43)],[.31,.31,.14],hair,10)
        if style=="braids":
            for sign in (-1,1):
                for i in range(5):
                    x=sign*(.435+.025*math.sin(i*1.7));y=-.095-.025*(i%2);z=1.57-i*.115
                    ellipsoid(o,(x,y,z),(.09-.008*i,.085-.007*i,.12-.009*i),hair if i%2 else highlight,"head",n=8)
                ellipsoid(o,(sign*.43,-.11,1.055),(.055,.055,.055),mkmat(name+" braid clasp "+str(sign),(.48,.27,.08),.62,.42),"head",n=8)
        if style=="pony":
            ellipsoid(o,(0,.44,1.99),(.20,.15,.16),hair,"head",n=10)
            lock([(0,.43,1.99),(.15,.54,1.82),(.26,.47,1.58),(.33,.32,1.40),(.30,.21,1.25)],[.15,.17,.135,.09,.015],hair,10)
        if style=="long":
            for sign in (-1,1):
                lock([(sign*.29,.20,2.02),(sign*.43,.25,1.81),(sign*.45,.22,1.54),(sign*.40,.14,1.30),(sign*.33,.03,1.15)],[.18,.18,.15,.12,.03],hair,10)
            lock([(0,.26,2.00),(0,.36,1.74),(0,.35,1.44),(0,.29,1.18)],[.31,.31,.24,.11],hair,10)
    if style=="hatbob":
        for sign in (-1,1):
            lock([(sign*.39,.04,1.76),(sign*.46,-.03,1.63),(sign*.43,-.035,1.43),(sign*.37,-.10,1.30)],[.095,.105,.095,.025],hair,10)
    # Smooth the sculpted hair surfaces while keeping the low-poly silhouette and original face shading.
    for poly in o.data.polygons:
        if o.data.materials[poly.material_index] in (hair,highlight):poly.use_smooth=True
    return o
HEADS={
 "CopperBraid_Head":("Dusk_Head",(.23,.065,.022),"braids",True),
 "SilverBob_Head":("Dusk_Head",(.42,.25,.085),"bob",False),
 "RavenPony_Head":("Dusk_Head",(.028,.026,.057),"pony",False),
 "MoonLong_Head":("Dusk_Head",(.31,.38,.46),"long",True),
 "ChestnutBraid_Head":("Dusk_Head",(.16,.055,.025),"braids",False),
 "EmberCrop_Head":("Cropped_Head",(.24,.065,.026),"crop",False),
 "RavenCrop_Head":("Cropped_Head",(.025,.025,.045),"crop",False),
 "SilverCrop_Head":("Cropped_Head",(.40,.45,.52),"crop",False),
 "SilverHatBob_Head":("Cropped_Head",(.40,.45,.52),"hatbob",False),
 "RavenHatBob_Head":("Cropped_Head",(.025,.025,.045),"hatbob",False),
 "GoldenCrop_Head":("Cropped_Head",(.42,.25,.085),"crop",False),
}
for name,(src,col,sty,elf) in HEADS.items():copy_head(name,src,col,sty,elf)
# Styled leaves, circlets and new equipment modelled as real meshes.
def leaf(o,center,axis,width,length,material,weight=None):
    p=Vector(center);a=Vector(axis).normalized();side=a.cross(Vector((0,1,0))).normalized()
    if side.length<.1:side=Vector((1,0,0))
    v=[p-a*length*.5,p+side*width*.5-a*length*.07,p+a*length*.5,p-side*width*.5-a*length*.07,p+Vector((0,-.045,0))]
    meshappend(o,[tuple(q) for q in v],[(0,1,4),(1,2,4),(2,3,4),(3,0,4),(3,2,1,0)],material,weight)
def open_headgear(name,pal,kind):
    o=fresh_weapon(name,"helmet","Knight_Helmet",pal)
    # A thin open crown, resting at the forehead, preserves visible face and hairstyle.
    cx,cy,z=0,0,1.99
    n=16
    vs=[]
    for r,dz in ((1,-.038),(1,.038),(.91,.038),(.91,-.038)):
        for i in range(n):
            ang=i*math.tau/n
            vs.append((cx+.49*r*math.cos(ang),cy+.455*r*math.sin(ang),z+dz+.025*math.cos(ang*2)))
    fs=[]
    for j in range(4):
        for i in range(n):fs.append((j*n+i,j*n+(i+1)%n,((j+1)%4)*n+(i+1)%n,((j+1)%4)*n+i))
    meshappend(o,vs,fs,pal["T"])
    if kind in ("druid","moon"):
        for s in (-1,1):
            # swept antler branches rooted at the external sides of the crown.
            a=(s*.41,.075,2.01);b=(s*.58,.11,2.23);c=(s*.64,.16,2.47);d=(s*.60,.21,2.67)
            shaft(o,a,b,.066,.055,pal["L"]);shaft(o,b,c,.055,.034,pal["L"]);shaft(o,c,d,.034,.008,pal["L"])
            shaft(o,b,(s*.78,.04,2.39),.041,.009,pal["L"]);shaft(o,c,(s*.82,.14,2.56),.026,.007,pal["L"])
            leaf(o,(s*.56,-.025,2.22),(s*.8,0,.5),.14,.22,pal["A"])
            leaf(o,(s*.36,-.43,2.025),(s*.7,0,.5),.12,.22,pal["G"])
        ellipsoid(o,(0,-.49,2.03),(.075,.05,.095),pal["G"],n=8)
    elif kind=="cleric":
        for s in (-1,1):
            leaf(o,(s*.16,-.48,2.03),(s*.7,0,.8),.11,.24,pal["T"])
        prism(o,[(-.09,2.02),(0,2.23),(.09,2.02),(0,1.95)],-.53,-.46,pal["T"])
        ellipsoid(o,(0,-.55,2.06),(.065,.04,.08),pal["G"],n=8)
    elif kind=="barbarian":
        for s in (-1,1):
            shaft(o,(s*.46,.08,2.01),(s*.61,.10,2.17),.105,.063,pal["T"],n=7)
            shaft(o,(s*.61,.10,2.17),(s*.65,.15,2.39),.063,.005,pal["U"],n=7)
    else:
        prism(o,[(-.14,1.98),(0,2.14),(.14,1.98),(.09,1.93),(-.09,1.93)],-.53,-.46,pal["T"])
        ellipsoid(o,(0,-.55,2.015),(.058,.037,.072),pal["G"],n=8)
    return o
def druid_staff(name,pal,moon=False):
    o=fresh_weapon(name,"main_hand","2H_Staff",pal);x=-.883;z=1.049
    pts=[(x,.77,z),(x+.033,.24,z+.025),(x,-.18,z),(x-.055,-.65,z+.02),(x+.012,-1.08,z),(x+.05,-1.29,z)]
    for i in range(len(pts)-1):shaft(o,pts[i],pts[i+1],.054 if i<3 else .07,.053,pal["L"],n=7)
    for y in (.14,-.19):shaft(o,(x,y-.035,z),(x,y+.035,z),.078,.078,pal["T"])
    if moon:
        # Crescent crescent-shaped rim built from short tapered curved segments; glowing center stone.
        center=Vector((x+.03,-1.39,z));angles=[-.55,0,.65,1.3,1.95,2.6,3.25,3.85]
        path=[center+Vector((.21*math.cos(a),.21*math.sin(a),0)) for a in angles]
        for i in range(len(path)-1):shaft(o,path[i],path[i+1],.033,.033,pal["T"],n=6)
        ellipsoid(o,tuple(center),(.10,.12,.095),pal["G"],n=8)
    else:
        for s in (-1,1):
            shaft(o,(x,-1.04,z),(x+s*.15,-1.24,z),.045,.02,pal["L"],n=7)
            shaft(o,(x+s*.15,-1.24,z),(x+s*.17,-1.43,z),.02,.006,pal["L"],n=7)
        ellipsoid(o,(x,-1.33,z),(.135,.18,.135),pal["G"],n=8)
        for s in (-1,1):
            ellipsoid(o,(x+s*.14,-1.21,z),(.075,.11,.045),pal["A"],n=8)
    return o
SETUPS=[
 ("Dawnshield","knight","Knight",(.41,.51,.61),(.77,.47,.12),(.16,.07,.04),(.68,.76,.83),(.10,.13,.20),(.20,.49,.77),(.30,.24,.18)),
 ("Briarshot","ranger","Rogue",(.10,.24,.12),(.55,.32,.10),(.23,.11,.045),(.52,.59,.51),(.05,.09,.07),(.60,.34,.12),(.22,.15,.10)),
 ("Starweaver","mage","Mage",(.105,.17,.36),(.58,.63,.83),(.12,.11,.18),(.55,.67,.80),(.033,.05,.13),(.39,.44,.93),(.32,.34,.49)),
 ("Wildheart","barbarian","Barbarian",(.24,.08,.055),(.66,.37,.12),(.20,.075,.04),(.43,.45,.49),(.08,.07,.09),(.60,.22,.07),(.34,.21,.13)),
 ("Grovekeeper","druid","Mage",(.09,.24,.07),(.58,.38,.10),(.16,.075,.024),(.42,.52,.35),(.05,.10,.04),(.37,.69,.19),(.28,.20,.08)),
 ("Moonbloom","druid","Mage",(.13,.15,.27),(.58,.67,.75),(.12,.085,.15),(.48,.55,.68),(.04,.06,.13),(.24,.72,.69),(.24,.28,.43)),
 ("Dawnsage","cleric","Mage",(.55,.49,.35),(.76,.48,.13),(.20,.10,.045),(.69,.68,.59),(.11,.10,.075),(.83,.67,.27),(.40,.34,.23)),
 ("Hexweaver","witch","Mage",(.155,.055,.27),(.47,.30,.57),(.11,.035,.085),(.39,.35,.53),(.05,.025,.10),(.63,.23,.81),(.21,.115,.25)),
]
slot_specs=[("Body","torso"),("ArmLeft","arm_left"),("ArmRight","arm_right"),("LegLeft","leg_left"),("LegRight","leg_right")]
preview=[]
for setup in SETUPS:
    name,role,src,*_=setup;pal=palette(setup);key=name.lower();equip=[]
    for tail,slot in slot_specs:
        o=copy(name+"_"+tail,src+"_"+tail,slot,pal,src)
        if tail=="Body":
            if role=="druid":
                for s in (-1,1):
                    leaf(o,(s*.13,-.37,1.08),(s*.8,0,.6),.20,.36,pal["T"],"chest")
                    leaf(o,(s*.17,-.37,.58),(s*.25,0,-1),.19,.31,pal["A"],"hips")
                leaf(o,(0,-.40,1.03),(0,0,1),.16,.29,pal["G"],"chest")
            elif role in ("cleric","witch"):
                prism(o,[(-.11,1.15),(0,1.23),(.11,1.15),(.07,.98),(0,.91),(-.07,.98)],-.39,-.34,pal["T"],"chest")
                ellipsoid(o,(0,-.42,1.07),(.065,.04,.095),pal["G"],"chest",n=8)
            else:
                prism(o,[(-.085,1.14),(0,1.19),(.085,1.14),(.075,1.02),(0,.96),(-.075,1.02)],-.365,-.315,pal["T"],"chest")
        if tail.startswith("Arm"):
            s=1 if tail.endswith("Left") else -1;bn="upperarm.l" if s==1 else "upperarm.r"
            if role=="druid":
                leaf(o,(s*.34,-.115,1.22),(s*.75,0,.3),.19,.32,pal["A"],bn)
                leaf(o,(s*.38,-.145,1.18),(s*.45,0,-.7),.16,.25,pal["T"],bn)
            else:
                ellipsoid(o,(s*.29,-.02,1.20),(.15,.18,.10),pal["T"] if role in ("knight","barbarian") else pal["L"],bn,n=10)
                if role in ("knight","barbarian"):ellipsoid(o,(s*.30,-.03,1.235),(.13,.15,.09),pal["A"],bn,n=10)
        equip.append(o.name)
    cape=copy(name+"_Cape",src+"_Cape","cape",pal,src);equip.append(cape.name)
    if name=="Dawnshield":
        face="SilverBob_Head";h=open_headgear(name+"_Open_Crown",pal,"knight")
        w=weapon(name+"_Longsword","sabre","main_hand","1H_Sword",pal);off=copy(name+"_Kite_Shield","Badge_Shield","off_hand",pal,"Knight",True)
        equip += [h.name,w.name,off.name,face];anim="Idle"
    elif name=="Briarshot":
        face="RavenPony_Head";w=copy(name+"_Tracker_Crossbow","2H_Crossbow","main_hand",pal,"Rogue",True)
        manifest["two_handed"].append(w.name);equip += [w.name,face];anim="2H_Ranged_Aiming"
    elif name=="Starweaver":
        face="SilverHatBob_Head";h=copy(name+"_Starhat","Mage_Hat","helmet",pal,"Mage")
        manifest["helmet_faces"][h.name]=face
        w=weapon(name+"_Star_Wand","wand","main_hand","1H_Wand",pal)
        off=copy(name+"_Astral_Tome","Spellbook_open","off_hand",pal,"Mage",True)
        equip += [h.name,w.name,off.name,face];anim="Spellcasting"
    elif name=="Wildheart":
        face="ChestnutBraid_Head";h=open_headgear(name+"_Horn_Crown",pal,"barbarian")
        w=copy(name+"_Battle_Axe","1H_Axe","main_hand",pal,"Barbarian",True);off=copy(name+"_Round_Shield","Barbarian_Round_Shield","off_hand",pal,"Barbarian",True)
        equip += [h.name,w.name,off.name,face];anim="Idle"
    elif role=="druid":
        face="CopperBraid_Head" if name=="Grovekeeper" else "MoonLong_Head"
        h=open_headgear(name+"_Antler_Crown",pal,"druid" if name=="Grovekeeper" else "moon")
        w=druid_staff(name+"_Root_Staff" if name=="Grovekeeper" else name+"_Crescent_Staff",pal,name=="Moonbloom")
        manifest["two_handed"].append(w.name);equip += [h.name,w.name,face];anim="Idle"
    elif role=="cleric":
        face="SilverBob_Head";h=open_headgear(name+"_Sun_Circlet",pal,"cleric")
        w=weapon(name+"_Healing_Scepter","mace","main_hand","1H_Sword",pal)
        off=copy(name+"_Prayerbook","Spellbook","off_hand",pal,"Mage",True);equip += [h.name,w.name,off.name,face];anim="Idle"
    else:
        face="RavenHatBob_Head";h=copy(name+"_Witchhat","Mage_Hat","helmet",pal,"Mage");manifest["helmet_faces"][h.name]=face
        w=weapon(name+"_Hex_Wand","wand","main_hand","1H_Wand",pal);off=copy(name+"_Hexbook","Spellbook_open","off_hand",pal,"Mage",True)
        equip += [h.name,w.name,off.name,face];anim="Spellcasting"
    manifest["presets"][key]=equip;preview.append((key,anim))
# Open headgear preserves hair silhouettes; closed helmets accept cropped hair variants without losing the character.
manifest["version"]=3
manifest["source"]+="; V3 original hairstyle, headgear, nature equipment and class variants"
manifest["female_presets"]=[name.lower() for name,role,*_ in SETUPS]
manifest["female_faces"]=list(HEADS)
manifest["class_presets"]=dict(manifest["expansion_classes"])
for name,role,*_ in SETUPS:manifest["class_presets"].setdefault(role,[]).append(name.lower())
# For closed helmets on female faces, retain the appropriate trimmed color when possible.
manifest["face_crops"]={name:("GoldenCrop_Head" if name=="SilverBob_Head" else "SilverCrop_Head" if name in ("MoonLong_Head","SilverHatBob_Head") else "RavenCrop_Head" if name in ("RavenPony_Head","RavenHatBob_Head") else "EmberCrop_Head") for name in HEADS if HEADS[name][2]!="crop"}
manifest["closed_helmets"]=[n for n in manifest["slots"]["helmet"] if not any(q in n for q in ("Open_Crown","Horn_Crown","Antler_Crown","Sun_Circlet"))]
for k,items in manifest["presets"].items():
    assert all(n in parts for n in items),k
    assert len({parts[n]["equipment_slot"] for n in items})==len(items),k
(OUT/"equipment.json").write_text(json.dumps(manifest,indent=2)+"\n")
rig.data.pose_position="POSE"
for tr in rig.animation_data.nla_tracks:tr.mute=False
bpy.ops.object.select_all(action="DESELECT");rig.select_set(True)
for o in parts.values():o.hide_set(False);o.hide_render=False;o.select_set(True)
bpy.context.view_layer.objects.active=rig
bpy.ops.export_scene.gltf(filepath=str(OUT/"ModularKnightV3.glb"),export_format="GLB",use_selection=True,export_animations=True,export_animation_mode="NLA_TRACKS",export_extras=True,export_yup=True)
def show(key):
    for n,o in parts.items():o.hide_render=n not in manifest["presets"][key];o.hide_set(n not in manifest["presets"][key])
def pose(anim,frame=12):
    for tr in rig.animation_data.nla_tracks:tr.mute=True
    rig.animation_data.action=None
    next(t for t in rig.animation_data.nla_tracks if t.name==anim).mute=False
    bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
show("grovekeeper");pose("Idle")
bpy.ops.file.pack_all()
scene=bpy.context.scene;scene.cycles.samples=48;scene.render.resolution_x=560;scene.render.resolution_y=700;scene.render.resolution_percentage=100
scene.camera.data.ortho_scale=4.15
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"ModularKnightV3.blend"))
for key,anim in preview:
    show(key);pose(anim,12);scene.render.filepath=str(OUT/(key+".png"));bpy.ops.render.render(write_still=True)
print("DONE",len(parts),len(manifest["presets"]),len(manifest["animations"]))
