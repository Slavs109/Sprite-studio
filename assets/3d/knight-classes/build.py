"""Six classes, male and female, on the modular knight rig.

blender -b --python build.py -- OUT_DIR             writes KnightClasses.blend
blender -b --python build.py -- OUT_DIR Samurai ... also exports those classes as GLB
Source parts: ../modular-knight/v4/ModularKnightV4.glb.gz (CC0 KayKit based).
"""
import bpy,bmesh,gzip,math,os,sys,tempfile
from mathutils import Vector as V, Matrix
HERE=os.path.dirname(os.path.abspath(__file__))
ARGS=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
OUT=os.path.abspath(ARGS[0]) if ARGS else HERE;os.makedirs(OUT,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
with tempfile.TemporaryDirectory() as td:
    glb=os.path.join(td,'V4.glb')
    with gzip.open(os.path.join(HERE,'..','modular-knight','v4','ModularKnightV4.glb.gz')) as z,open(glb,'wb') as f:f.write(z.read())
    bpy.ops.import_scene.gltf(filepath=glb)
S=bpy.data.objects; RIG=S['PrototypeRig']; RIG.data.pose_position='REST'
SRCCOLS=list(bpy.context.scene.collection.children); SRCOBJ=list(S)
if RIG.animation_data:
    for t in RIG.animation_data.nla_tracks: t.mute=True
    RIG.animation_data.action=None
bpy.context.view_layer.update()
ROOT=bpy.data.collections.new('Knight Classes'); bpy.context.scene.collection.children.link(ROOT)

TILES={k:[r.split() for r in v] for k,v in {
 "Rogue":["S L D F D L L U","A A F F D L L L","S A G L L L U D","G T G G G S S S"],
 "Mage":["S D D F F T L U","A A C A A L U A","F C G L U U G S","T T T D D D U S"],
 "Barbarian":["S U D A D L L U","A A F F U L L U","T T A U U U D U","D S S D D D D D"]}.items()}
DUSK={'Forged blue steel':'A','Antique brass':'T','Blackened iron':'D','Oxblood leather':'L','Deep wine cloth':'C','Honed silver':'F','Dark leather lining':'D','Chestnut hair':'H'}

def mat(name,c,m=0,r=.7,glow=0):
    a=bpy.data.materials.new(name); a.diffuse_color=(*c,1)
    if not a.node_tree: a.use_nodes=True
    p=next(n for n in a.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=m;p.inputs['Roughness'].default_value=r
    if glow:p.inputs['Emission Color'].default_value=(*c,1);p.inputs['Emission Strength'].default_value=glow
    return a
def palette(n,armor,**c):
    spec=dict(A=(.65,.38) if armor else (.0,.8),T=(.75,.35),L=(0,.7),F=(.8,.28),D=(.25,.6),G=(.1,.25),U=(0,.9),C=(0,.85),H=(0,.75))
    nm=dict(A='primary',T='trim',L='leather',F='steel',D='dark',G='gem',U='lining',C='cloth',H='hair')
    glow=c.pop('glow',0)
    return {k:mat(f'{n} {nm[k]}',c[k],*spec[k],glow=glow if k=='G' else 0) for k in spec}

SUFFIX={'primary':'A','trim':'T','leather':'L','steel':'F','shadow':'D','crystal':'G','fur/lining':'U','cloth':'C','hair':'H','highlight':'H'}
def tint(src,name,col):
    k=bpy.data.materials.get(name)
    if k:return k
    k=src.copy();k.name=name;nt=k.node_tree;p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');inp=p.inputs['Base Color']
    if not inp.links:
        inp.default_value=(*[a*b for a,b in zip(inp.default_value,col)],1);return k
    l=inp.links[0].from_socket;mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.inputs[0].default_value=1
    nt.links.new(l,mx.inputs[6]);mx.inputs[7].default_value=(*col,1);nt.links.new(mx.outputs[2],inp);return k

class Cls:
    def __init__(s,name,pal,skin=None):
        s.name=name;s.p=pal;s.skin=skin;s.objs=[]
        s.col=bpy.data.collections.new(name);ROOT.children.link(s.col)
        s.rig=RIG.copy();s.rig.data=RIG.data.copy();s.rig.name=name+'_Rig';s.rig.animation_data_clear();s.col.objects.link(s.rig)
        s.rig.data.name=name+'_Armature'
    def take(s,src,atlas=None,remap={}):
        a=S[src];o=a.copy();o.data=a.data.copy();o.name=f'{s.name}_{src}';o.data.name=o.name
        s.col.objects.link(o);o.parent=s.rig;o.matrix_parent_inverse=a.matrix_parent_inverse.copy()
        for m in o.modifiers:
            if m.type=='ARMATURE':m.object=s.rig
        me=o.data;old=list(me.materials);codes=list(s.p)
        base=next((m for m in old if m and 'texture' in m.name),None)
        if base and s.skin:
            sk=tint(base,s.name+' skin '+base.name,s.skin)
            base=sk
        uv=me.uv_layers.active.data if me.uv_layers.active else None;idx=[]
        for p in me.polygons:
            m=old[p.material_index] if old else None;k='S'
            if m and m.name.split('.')[0] in DUSK:k=DUSK[m.name.split('.')[0]]
            elif atlas and uv:
                u=sum(uv[i].uv.x for i in p.loop_indices)/len(p.loop_indices);v=sum(uv[i].uv.y for i in p.loop_indices)/len(p.loop_indices)
                k=TILES[atlas][max(0,min(3,int((1-v)*4)))][max(0,min(7,int(u*8)))]
            elif m and 'texture' not in m.name:
                w=m.name.split('.')[0].split(' ')[-1]
                if w in SUFFIX:k=SUFFIX[w]
                else:k=tint(m,s.name+' '+m.name,s.skin) if s.skin and w in('skin','ears') else m
            idx.append(remap.get(k,k) if isinstance(k,str) else k)
        me.materials.clear();used=[]
        for k in idx:
            if k not in used:used.append(k);me.materials.append(k if not isinstance(k,str) else base if k=='S' else s.p[k])
        for p,k in zip(me.polygons,idx):p.material_index=used.index(k)
        s.objs.append(o);return o
    def new(s,name,bone):return Part(s,name,bone)

class Part:
    """Mesh sculpted in rest-pose world space, fully weighted to one bone."""
    def __init__(s,c,name,bone):s.c=c;s.name=name;s.bone=bone;s.v=[];s.f=[];s.m=[];s.sm=[]
    def add(s,bm,m,smooth=True):
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.verts.index_update();o=len(s.v)
        s.v+=[v.co.copy() for v in bm.verts]
        for f in bm.faces:s.f.append([o+v.index for v in f.verts]);s.m.append(m)
        bm.free();return s
    def ball(s,c,r,m,u=14,w=9,rot=None):
        bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=u,v_segments=w,radius=1)
        r=(r,)*3 if not hasattr(r,'__len__') else r
        M=Matrix.Translation(c)@(rot or Matrix())@Matrix.Diagonal((*r,1));bm.transform(M);return s.add(bm,m)
    def lathe(s,prof,m,c=(0,0),sx=1,sy=1,arc=None,n=28,th=0,wave=None):
        bm=bmesh.new();a0,a1=arc or (0,360);full=arc is None;k=n if full else n+1;rows=[]
        for r,z in prof:
            row=[]
            for i in range(k):
                a=math.radians(a0+(a1-a0)*i/n);rr,zz=(r,z) if not wave else wave(math.degrees(a),r,z)
                row.append(bm.verts.new((c[0]+rr*sx*math.cos(a),c[1]+rr*sy*math.sin(a),zz)))
            rows.append(row)
        for A,B in zip(rows,rows[1:]):
            for i in range(n):bm.faces.new((A[i],A[(i+1)%k],B[(i+1)%k],B[i]))
        bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-4);bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
        if th:bmesh.ops.solidify(bm,geom=list(bm.faces),thickness=th)
        return s.add(bm,m)
    def tube(s,pts,rad,m,n=10,flat=(1,1),up=(0,0,1)):
        pts=[V(p) for p in pts];rad=[rad]*len(pts) if not hasattr(rad,'__len__') else list(rad)
        if m in 'HGUC' and n>=8 and len(pts)>=4:  # smooth hair, horns and feathers
            P=[pts[0]]+pts+[pts[-1]];Q=[rad[0]]+rad+[rad[-1]];np_=[];nr=[];K=3
            cr=lambda a,b,c,d,t:.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3)
            for i in range(1,len(pts)):
                for j in range(K):np_.append(cr(P[i-1],P[i],P[i+1],P[i+2],j/K));nr.append(max(.003,cr(Q[i-1],Q[i],Q[i+1],Q[i+2],j/K)))
            pts=np_+[pts[-1]];rad=nr+[rad[-1]]
        bm=bmesh.new();rows=[]
        for i,p in enumerate(pts):
            t=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized();h=V(up)
            if abs(t.dot(h))>.97:h=V((1,0,0)) if abs(t.x)<.9 else V((0,1,0))
            a=t.cross(h).normalized();b=a.cross(t)
            rows.append([bm.verts.new(p+rad[i]*(a*flat[0]*math.cos(j*math.tau/n)+b*flat[1]*math.sin(j*math.tau/n))) for j in range(n)])
        for A,B in zip(rows,rows[1:]):
            for j in range(n):bm.faces.new((A[j],A[(j+1)%n],B[(j+1)%n],B[j]))
        bm.faces.new(rows[0]);bm.faces.new(rows[-1]);return s.add(bm,m)
    def plate(s,pts,m,th=.03,o=(0,0,0),u=(1,0,0),v=(0,0,1),bev=.008):
        """2D outline extruded both ways along u x v."""
        o,u,v=V(o),V(u).normalized(),V(v).normalized();w=u.cross(v);bm=bmesh.new()
        a=[bm.verts.new(o+u*x+v*y-w*th/2) for x,y in pts];b=[bm.verts.new(o+u*x+v*y+w*th/2) for x,y in pts];n=len(pts)
        bm.faces.new(a);bm.faces.new(b)
        for i in range(n):bm.faces.new((a[i],a[(i+1)%n],b[(i+1)%n],b[i]))
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
        if bev:bmesh.ops.bevel(bm,geom=[e for e in bm.edges if e.calc_face_angle(0)>.6],offset=bev,segments=1,affect='EDGES')
        bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4]);return s.add(bm,m)
    def box(s,c,d,m,u=(1,0,0),v=(0,0,1),bev=.012):
        x,y,z=d;return s.plate([(-x/2,-z/2),(x/2,-z/2),(x/2,z/2),(-x/2,z/2)],m,y,c,u,v,bev)
    def blade(s,pts,wid,th,m,side=(1,0,0)):
        pts=[V(p) for p in pts];bm=bmesh.new();rows=[]
        for i,p in enumerate(pts):
            t=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized();a=(V(side)-t*V(side).dot(t)).normalized();b=t.cross(a);w=wid[i];h=th*min(1,w/max(wid)+.25)
            rows.append([bm.verts.new(q) for q in (p-a*w,p+b*h,p+a*w,p-b*h)])
        for A,B in zip(rows,rows[1:]):
            for j in range(4):bm.faces.new((A[j],A[(j+1)%4],B[(j+1)%4],B[j]))
        bm.faces.new(rows[0]);bm.faces.new(rows[-1]);return s.add(bm,m)
    def done(s):
        me=bpy.data.meshes.new(f'{s.c.name}_{s.name}');me.from_pydata(s.v,[],s.f);ks=list(dict.fromkeys(s.m))
        for k in ks:me.materials.append(s.c.p[k])
        for p,k in zip(me.polygons,s.m):p.material_index=ks.index(k);p.use_smooth=True
        me.set_sharp_from_angle(angle=math.radians(38));me.validate()
        o=bpy.data.objects.new(me.name,me);s.c.col.objects.link(o);o.parent=s.c.rig
        g=o.vertex_groups.new(name=s.bone);g.add(range(len(me.vertices)),1,'REPLACE')
        o.modifiers.new('Armature','ARMATURE').object=s.c.rig;s.c.objs.append(o);return o
def arc(c,r,a0,a1,n):return [(c[0]+r*math.cos(math.radians(a0+(a1-a0)*i/n)),c[1]+r*math.sin(math.radians(a0+(a1-a0)*i/n))) for i in range(n+1)]
def crescent(R,r,off,a0,a1,n=14):return arc((0,0),R,a0,a1,n)+arc((0,off),r,a1-8,a0+8,n)
RH=(-.883,0,1.049);LH=(.883,0,1.049)
def R(x=0,y=0,z=0):return (RH[0]+x,y,RH[2]+z)
def L(x=0,y=0,z=0):return (LH[0]+x,y,LH[2]+z)
def body(c,src,atlas=None,cape=None,remap={}):
    for t in ('Body','ArmLeft','ArmRight','LegLeft','LegRight'):c.take(f'{src}_{t}',atlas,remap)
    if cape:c.take(cape,None if 'Dusk' in cape else atlas,{**remap,'S':'C','L':'C','U':'C','D':'C','F':'C','G':'C','A':'C'})

def waist(c,k,m,r=.405,z=.52,h=.11,w=.03):
    # belt: front and sides only, so it never pokes through a cape
    k.lathe([(r,z),(r+w,z+.015),(r+w,z+h-.02),(r,z+h)],m,(0,0),sx=1.0,sy=.98,arc=(172,368))
def panels(k,prof,m,gap=22,back=20,th=.025,wave=None,n=16):
    for a0,a1 in((180-back,270-gap),(270+gap,360+back)):k.lathe(prof,m,(0,0),arc=(a0,a1),n=n,th=th,wave=wave)
def backhair(c):
    # covers the bare lower back of the donor heads, stopping short of the ears
    k=c.new('Back_Hair','head');k.lathe([(.36,1.20),(.47,1.27),(.535,1.42),(.55,1.60),(.55,1.80),(.52,1.97),(.42,2.08)],'H',(0,0),sx=1.0,sy=.95,arc=(17,163),n=20,th=.03,wave=lambda a,rr,z:(rr+.012*math.sin(math.radians(a*12)),z-(.05*abs(math.sin(math.radians(a*6))) if z<1.25 else 0)));k.done()
def circlet(k,m,z=1.98,r=.56,arc=None):k.lathe([(r-.01,z-.035),(r+.02,z-.03),(r+.02,z+.03),(r-.01,z+.035)],m,(0,-.02),sx=.96,arc=arc)
# ---------------------------------------------------------------- SAMURAI
def samurai(f=False):
    c=Cls('Samurai',palette('Samurai',True,A=(.30,.022,.018),T=(.72,.42,.10),L=(.05,.03,.025),F=(.72,.77,.82),D=(.022,.022,.03),G=(.8,.1,.05),U=(.75,.70,.58),C=(.42,.025,.02),H=(.015,.012,.012)))
    if f:
        c=Cls('Samurai_F',palette('Samurai F',True,A=(.50,.10,.20),T=(.74,.46,.14),L=(.05,.03,.04),F=(.74,.79,.84),D=(.035,.03,.075),G=(.9,.2,.35),U=(.80,.74,.68),C=(.78,.70,.66),H=(.012,.010,.016)))
        body(c,'Dawnshield',remap={'L':'D','G':'T','C':'A'});c.take('RavenPony_Head');backhair(c)
        k=c.new('Hachimaki','head');circlet(k,'C');k.plate(crescent(.34,.30,.09,-170,-10),'T',.035,(0,-.63,2.34));k.ball((0,-.64,2.03),(.075,.045,.075),'A');k.ball((0,-.675,2.03),(.04,.025,.04),'T')
        for sx in(-1,1):k.tube([(sx*.03,.56,1.97),(sx*.10,.74,1.86),(sx*.16,.80,1.62)],[.05,.07,.05],'C',8,(1,.3))
        for i in range(5):  # cherry blossom hair ornament
            a=i*math.tau/5;k.ball((.565,-.16+.085*math.cos(a),2.06+.085*math.sin(a)),(.025,.06,.06),'G',8,6)
        k.ball((.60,-.16,2.06),(.02,.03,.03),'T',8,6);k.tube([(0,.62,1.95),(0,.86,1.72),(0,.90,1.35),(0,.78,.98)],[.13,.16,.13,.01],'H',10);k.tube([(0,.66,1.92),(0,.72,1.87)],.155,'A',10);k.done()
    else:
        body(c,'Dusk_Knight',remap={'L':'D'});c.take('Cropped_Head')
    k=None if f else c.new('Kabuto','head');cy=(0,-.03)
    if k:
        k.lathe([(.60,1.78),(.61,1.90),(.55,2.08),(.41,2.24),(.2,2.34),(.0,2.36)],'D',cy,th=.03)
        for i in range(10):
            a=math.radians(i*36+18);k.tube([(r*math.cos(a),-.03+r*math.sin(a),z) for r,z in [(.615,1.86),(.605,1.95),(.56,2.08),(.42,2.245),(.2,2.35)]],.016,'T',6)
        k.lathe([(.625,1.78),(.64,1.80),(.64,1.85),(.625,1.87)],'T',cy);k.ball((0,-.03,2.37),(.09,.09,.06),'T')
        for r0,r1,z0,z1,m in [(.61,.71,1.80,1.63,'A'),(.66,.78,1.66,1.47,'A'),(.72,.86,1.50,1.30,'A')]:
            k.lathe([(r0,z0),(r1,z1)],m,cy,arc=(-28,208),th=.028);k.lathe([(r1-.012,z1+.02),(r1+.016,z1+.01),(r1+.016,z1-.025),(r1-.012,z1-.02)],'T',cy,arc=(-28,208))
        k.lathe([(.60,1.86),(.70,1.83),(.76,1.77)],'A',cy,arc=(222,318),th=.03)
        for s in (-1,1):k.plate([(-.10,-.13),(.08,-.10),(.12,.12),(-.08,.13)],'A',.03,(s*.60,-.42,1.72),(s*.8,-.6,0))
        k.plate(crescent(.50,.44,.13,-172,-8),'T',.035,(0,-.72,2.36));k.ball((0,-.72,1.93),(.085,.045,.085),'A');k.ball((0,-.755,1.93),(.045,.03,.045),'T');k.done()
    for s,b in ((1,'l'),(-1,'r')):
        q=c.new('Sode_'+b.upper(),'upperarm.'+b)
        for i in range(4):q.box((s*(.27+i*.095),0,1.305-.010*i),(.115,.40+.015*i,.035),'A' if i%2==0 else 'D',(1,0,-s*.12),(s*.12,0,1))
        q.box((s*.60,0,1.262),(.03,.45,.045),'T');q.done()
    k=c.new('Kusazuri','hips')
    for i in range(8):
        a=math.radians(i*45+22.5);n=V((math.cos(a),math.sin(a),0));u=V((-n.y,n.x,0))
        for j,(r,z) in enumerate([(.405,.47),(.435,.385),(.465,.30)]):k.box((n.x*r,n.y*r,z),(.29+.02*j,.03,.10),'A' if j%2==0 else 'D',u,V((0,0,1))-n*.28)
        k.box((n.x*.482,n.y*.482,.243),(.33,.035,.028),'T',u)
    k.lathe([(.40,.50),(.42,.52),(.42,.60),(.40,.62)],'C',(0,0));k.ball((0,-.43,.56),(.09,.05,.06),'C')
    for s in (-1,1):k.box((s*.05,-.47,.45),(.06,.03,.2),'C',(1,0,s*.15),(-s*.15,0,1))
    # sheathed wakizashi
    k.tube([(.40,-.52,.60),(.45,-.2,.56),(.47,.15,.50),(.46,.5,.45)],.04,'D',8,(.6,1));k.tube([(.38,-.72,.63),(.40,-.53,.60)],.032,'U',8);k.box((.40,-.53,.60),(.12,.025,.12),'T');k.done()
    if not f:
        k=c.new('Banner','chest');k.tube([(0,.42,.75),(0,.44,3.0)],.022,'D',8);k.tube([(-.02,.44,2.95),(.52,.44,2.95)],.018,'D',8);k.ball((0,.44,3.03),.045,'T')
        k.plate([(.02,2.93),(.50,2.93),(.50,1.75),(.38,1.82),(.26,1.72),(.14,1.82),(.02,1.75)],'C',.02,(0,.44,0))
        k.plate(arc((.26,2.5),.15,0,342,18),'U',.032,(0,.44,0),bev=0);k.box((0,.40,.95),(.16,.10,.3),'D');k.done()
    if f:
        w=c.new('Naginata','handslot.r');w.tube([R(0,.95),R(0,-.95)],.036,'D',9);w.tube([R(0,.93),R(0,1.02)],[.05,.03],'T',9)
        for y in(.2,-.15,-.86):w.tube([R(0,y),R(0,y-.09)],.046,'A',9)
        w.tube([R(0,-.95),R(0,-.98)],.10,'T',14);w.tube([R(.0,-.93),R(.02,-.80),R(.05,-.66)],[.05,.075,.004],'A',8)
        w.blade([R(0,-.97),R(0,-1.2),R(.03,-1.42),R(.10,-1.60),R(.21,-1.74)],[.05,.06,.08,.075,.003],.02,'F');w.done();return c,'2H_Melee_Idle'
    w=c.new('Katana','handslot.r');w.tube([R(-.01,.30),R(0,.1),R(0,-.14)],.043,'D',8)
    for i in range(6):w.tube([R(0,.27-i*.07),R(0,.25-i*.07)],.05,'U',8)
    w.tube([R(0,-.14),R(0,-.17)],.12,'T',16);w.tube([R(-.01,.30),R(-.01,.33)],.05,'T',8)
    w.blade([R(0,-.16),R(.01,-.5),R(.045,-.85),R(.10,-1.17),R(.155,-1.36)],[.05,.05,.048,.044,.003],.016,'F');w.done()
    return c,'Idle'

# ---------------------------------------------------------------- NECROMANCER
def necromancer(f=False):
    c=Cls('Necromancer',palette('Necromancer',False,A=(.045,.028,.075),T=(.55,.50,.38),L=(.035,.025,.03),F=(.30,.33,.36),D=(.018,.014,.028),G=(.16,1,.38),U=(.10,.055,.15),C=(.032,.018,.055),H=(.6,.6,.6),glow=4),skin=(.62,.80,.72))
    if f:
        c=Cls('Necromancer_F',palette('Necromancer F',False,A=(.10,.018,.075),T=(.60,.54,.44),L=(.04,.02,.035),F=(.34,.34,.40),D=(.02,.012,.025),G=(.95,.12,.75),U=(.16,.05,.14),C=(.055,.010,.045),H=(.62,.60,.68),glow=3),skin=(.80,.80,.90))
        body(c,'Hexweaver','Mage','Hexweaver_Cape',{'G':'T'});c.take('MoonLong_Head')
        k=c.new('High_Collar','chest');k.lathe([(.30,1.18),(.44,1.26),(.60,1.50)],'C',(0,.04),arc=(-15,195),n=22,th=.025);k.lathe([(.592,1.49),(.615,1.50),(.605,1.52)],'T',(0,.04),arc=(-15,195),n=22);k.done()
    else:
        body(c,'Mage','Mage','Mage_Cape',{'G':'U'});c.take('Hooded_Head','Rogue',{'A':'C','L':'C','F':'C','D':'C','U':'C','T':'C','G':'C'})
    k=c.new('Bone_Crown','head')
    for i in range(7):
        a=math.radians(180+i*30);x,y=math.cos(a),math.sin(a);h=.40 if i==3 else .32 if i in(1,5) else .22
        k.tube([(x*.56,y*.56,1.93),(x*.64,y*.64,2.02+h*.3),(x*.62,y*.62,2.02+h*.75),(x*.56,y*.56,2.02+h)],[.062,.052,.03,.004],'T',7)
    k.lathe([(.565,1.90),(.60,1.91),(.60,1.98),(.565,1.99)],'T',(0,0),arc=(172,368),th=.02);k.ball((0,-.63,1.96),(.06,.04,.07),'G',8,6);k.done()
    k=c.new('Ribs','chest')
    for z,r in((1.08,.40),(.97,.415),(.86,.42)):
        for s in(-1,1):k.tube([(s*.035,-r*.93,z-.02),(s*.16,-r*.95,z+.015),(s*.30,-r*.72,z+.03),(s*.385,-r*.35,z+.05)],[.026,.028,.024,.012],'T',7)
    k.tube([(0,-.40,1.14),(0,-.41,.80)],.032,'T',8);k.done()
    for s,b in((1,'l'),(-1,'r')):
        q=c.new('Skull_Pauldron_'+b.upper(),'upperarm.'+b);x=s*.36
        q.ball((x,-.02,1.28),(.17,.19,.135),'T');q.box((x,-.185,1.215),(.19,.09,.09),'T')
        for e in(-1,1):q.ball((x+e*.07,-.195,1.30),(.045,.035,.042),'D',10,7);q.ball((x+e*.07,-.222,1.30),(.018,.012,.018),'G',8,6)
        for e in(-1,0,1):q.box((x+e*.055,-.235,1.19),(.035,.02,.05),'U')
        q.done()
    k=c.new('Skirt','hips');panels(k,[(.40,.56),(.45,.40),(.52,.20),(.55,.10)],'A',gap=20 if f else 32,wave=lambda a,r,z:(r,z+(.045*math.sin(math.radians(a*9)) if z<.15 else 0)))
    waist(c,k,'L');k.ball((0,-.44,.58),(.075,.05,.075),'T')
    for e in(-1,1):k.ball((e*.028,-.482,.59),(.018,.012,.02),'G',8,6)
    k.done()
    w=c.new('Scythe','handslot.r');w.tube([R(.03,.85),R(-.01,.4),R(0,0),R(.02,-.5),R(0,-1.0),R(0,-1.25)],[.03,.036,.04,.038,.042,.045],'L',9)
    for y in(.12,-.18,-.95):w.tube([R(0,y),R(0,y-.05)],.056,'T',9)
    w.ball(R(0,-1.27),(.10,.12,.10),'T')
    for e in(-1,1):w.ball(R(.0,-1.33,e*.055),.028,'G',8,6)
    pts=[];wd=[]
    for i in range(11):
        t=i/10;a=math.radians(100*t);pts.append(R(-.08-.95*math.sin(a),-1.22+.62*(1-math.cos(a))));wd.append(.13*(1-t)**.65+.003)
    w.blade(pts,wd,.022,'F',side=(0,1,0))
    for i in(1,2,3,4):
        p=V(pts[i*2]);w.ball(p,(.022,.022,.028),'G',8,6)
    w.tube([R(.03,.85),R(.035,.98)],[.045,.004],'T',8);w.done()
    return c,'2H_Melee_Idle'

# ---------------------------------------------------------------- DRAGOON
def dragoon(f=False):
    c=Cls('Dragoon',palette('Dragoon',True,A=(.02,.17,.19),T=(.70,.40,.10),L=(.10,.045,.025),F=(.66,.74,.78),D=(.012,.04,.055),G=(1,.42,.05),U=(.60,.48,.28),C=(.33,.05,.03),H=(.3,.1,.03),glow=2.5))
    if f:
        c=Cls('Dragoon_F',palette('Dragoon F',True,A=(.33,.025,.03),T=(.78,.50,.16),L=(.09,.04,.03),F=(.74,.78,.82),D=(.10,.012,.02),G=(1,.55,.08),U=(.70,.60,.42),C=(.72,.34,.05),H=(.62,.36,.10),glow=2.5))
        body(c,'Dawnshield',remap={'C':'D','G':'T'});c.take('ChestnutBraid_Head');backhair(c)
        k=c.new('Horned_Circlet','head');circlet(k,'T');k.ball((0,-.63,2.0),(.055,.04,.075),'G',10,7)
        for i in(-2,-1,1,2):
            a=math.radians(270+i*17);k.tube([(.60*math.cos(a),-.02+.60*math.sin(a),2.0),(.64*math.cos(a),-.02+.64*math.sin(a),2.2-.035*abs(i))],[.045,.003],'T',7)
        for sx in(-1,1):
            k.tube([(sx*.46,-.10,2.08),(sx*.62,.06,2.22),(sx*.74,.34,2.28),(sx*.76,.64,2.42),(sx*.70,.84,2.62)],[.095,.085,.065,.04,.004],'U',9);k.tube([(sx*.45,-.11,2.07),(sx*.50,-.06,2.115)],.11,'T',9)
        k.done()
    else:
        body(c,'Dusk_Knight');c.take('Cropped_Head');c.take('Dusk_Knight_Helmet')
    k=None if f else c.new('Dragon_Crest','head')
    if k:
        for s in(-1,1):
            k.tube([(s*.42,-.12,2.10),(s*.60,.10,2.26),(s*.70,.42,2.36),(s*.68,.76,2.52),(s*.60,.96,2.74)],[.12,.105,.08,.048,.005],'U',9)
            k.tube([(s*.42,-.12,2.10),(s*.47,-.05,2.14)],.135,'T',9)
            k.tube([(s*.55,-.02,1.62),(s*.72,.18,1.62),(s*.80,.42,1.72)],[.07,.05,.004],'U',8)
            k.ball((s*.29,-.63,2.12),(.075,.055,.045),'G',10,7,Matrix.Rotation(s*.35,4,'Y'));k.tube([(s*.13,-.72,2.13),(s*.29,-.68,2.19),(s*.43,-.53,2.24)],[.03,.045,.02],'A',7)
        k.ball((0,-.68,1.99),(.20,.24,.12),'A');k.ball((0,-.86,1.96),(.13,.10,.08),'A')
        for s in(-1,1):
            k.ball((s*.065,-.945,1.985),(.022,.02,.018),'D',8,6)
            for i in range(3):k.tube([(s*(.075+.045*i),-.90+.075*i,1.92),(s*(.075+.045*i),-.90+.075*i,1.82)],[.024,.002],'F',6)
        for i in range(6):
            y=-.42+i*.17;z=2.36-.0*i-(max(0,i-2)**2)*.045;h=.24-.018*i
            k.plate([(-.09,-.06),(.09,-.10),(.17,h*.9),(.03,h*.45)],'T' if i%2 else 'C',.03,(0,y,z),(0,1,0),(0,0,1))
        k.done()
    k=c.new('Scales','chest')
    for r in range(4):
        for i in range(5-r%2):
            x=(i-(4-r%2)/2)*.115;z=1.13-r*.085;y=-math.sqrt(max(.01,.40**2-(x*.95)**2))-.004
            k.ball((x*(.86 if f else 1),y*(.97 if f else 1),z),(.066,.03,.062),'A' if (r+i)%2 else 'D',8,6)
    k.done()
    for s,b in((1,'l'),(-1,'r')):
        q=c.new('Wyrm_Pauldron_'+b.upper(),'upperarm.'+b)
        for i in range(3):q.ball((s*(.27+.10*i),0,1.21-.012*i),(.13,.23-.02*i,.125-.012*i),'A' if i%2==0 else 'T')
        for i in range(3):q.tube([(s*(.27+.10*i),0,1.30-.02*i),(s*(.24+.10*i),.02,1.50-.05*i)],[.045,.003],'U',7)
        q.done()
    k=c.new('Wings','chest')
    for s in(-1,1):
        o=V((s*.14,.34,1.05));wr=V((s*.62,.55,1.95));tips=[V((s*1.45,.72,1.72)),V((s*1.38,.72,1.12)),V((s*1.02,.66,.70)),V((s*.55,.56,.55))]
        k.tube([o,(o+wr)/2+V((s*.10,.03,0)),wr],[.06,.05,.045],'A',8);k.tube([wr,wr+V((-s*.04,-.02,.22))],[.045,.003],'U',7)
        for t in tips:k.tube([wr,(wr+t)/2+V((s*.06,.03,.05)),t],[.034,.025,.006],'A',7)
        ed=tips+[o]
        for a,b in zip(ed,ed[1:]):
            m=(a+b)/2;m=m.lerp(wr,.24);bm=bmesh.new();q=[bm.verts.new(p) for p in(wr,a,a.lerp(m,.55).lerp(wr,.04),m,b.lerp(m,.55).lerp(wr,.04),b)]
            for i in range(1,5):bm.faces.new((q[0],q[i],q[i+1]))
            bmesh.ops.solidify(bm,geom=list(bm.faces),thickness=.014);k.add(bm,'C')
    k.done()
    w=c.new('Dragon_Lance','handslot.r');w.tube([R(0,.95),R(0,-.95)],.04,'L',9);w.tube([R(0,.95),R(0,1.12)],[.06,.004],'F',8)
    for y in(.9,.16,-.2,-.9):w.tube([R(0,y),R(0,y-.06)],.058,'T',9)
    w.tube([R(0,-.92),R(0,-1.06)],[.09,.075],'A',10);w.blade([R(0,-1.02),R(0,-1.18),R(0,-1.32),R(0,-1.80)],[.06,.14,.125,.003],.035,'F')
    for s in(-1,1):w.blade([R(s*.05,-1.02),R(s*.18,-1.08),R(s*.25,-1.20),R(s*.23,-1.36)],[.045,.045,.032,.003],.02,'T',side=(0,1,0))
    w.ball(R(0,-1.06,.06),.045,'G',10,7);w.ball(R(0,-1.06,-.06),.045,'G',10,7);w.done()
    return c,'2H_Melee_Idle'

# ---------------------------------------------------------------- CORSAIR
def corsair(f=False):
    c=Cls('Corsair',palette('Corsair',False,A=(.025,.055,.16),T=(.75,.45,.11),L=(.13,.055,.025),F=(.72,.77,.80),D=(.02,.018,.025),G=(.75,.03,.04),U=(.78,.73,.62),C=(.50,.03,.03),H=(.22,.07,.02)))
    if f:
        c=Cls('Corsair_F',palette('Corsair F',False,A=(.27,.02,.05),T=(.78,.50,.15),L=(.10,.045,.025),F=(.74,.79,.82),D=(.025,.02,.03),G=(.05,.45,.40),U=(.82,.77,.68),C=(.03,.26,.27),H=(.33,.055,.015)))
        body(c,'Briarshot','Rogue',remap={'G':'T','S':'L'});c.take('EmberCrop_Head')
    else:
        body(c,'Rogue','Rogue',remap={'G':'U'});c.take('Cropped_Head')
    k=c.new('Tricorn','head');cy=(0,-.02)
    def fold(a,r,z):
        t=max(0,(r-.60)/.42);l=abs(math.sin(math.radians((a-270)*1.5)))  # 0 at the front/side points
        return .60+(r-.60)*(1-.62*l),z+t*l*.42+t*.03
    k.lathe([(.60,1.86),(.80,1.87),(1.02,1.89)],'D',cy,n=48,th=.03,wave=fold)
    k.lathe([(1.00,1.90),(1.035,1.915),(1.04,1.88),(1.0,1.87)],'T',cy,n=48,wave=fold)
    k.lathe([(.60,1.84),(.585,2.05),(.50,2.20),(.30,2.28),(0,2.30)],'D',cy);k.lathe([(.603,1.86),(.62,1.88),(.612,1.98),(.592,2.0)],'C',cy)
    for i in range(2):
        s=.46;k.tube([(.50,.10+i*.05,2.0),(.66,.28+i*.08,2.38-.1*i),(.62,.58+i*.08,2.62-.18*i),(.48,.86+i*.05,2.58-.25*i)],[.03,.10,.09,.01],'C' if i==0 else 'U',8,(.28,1))
    # eyepatch and strap, gold earring, ponytail
    if not f:
        n=V((.42,-.90,.05)).normalized();e=V((.20,-.455,1.60));k.tube([e-n*.02,e+n*.035,e+n*.05],[.115,.11,.06],'D',14,(1,.95))
        k.tube([e+n*.02+V((.07,.03,.05)),(.42,-.27,1.72),(.50,-.05,1.80)],.018,'D',6);k.tube([e+n*.02+V((-.06,0,.07)),(.02,-.485,1.74),(-.18,-.46,1.84)],.018,'D',6)
    else:
        for sx in(-1,1):k.ball((sx*.565,-.10,1.33),(.03,.03,.05),'T',8,6)
    k.done()
    k=c.new('Hair','head')
    if f:
        for i in range(9):  # loose wavy locks under the hat
            a=math.radians(-28+i*29.5);x,y=math.cos(a),math.sin(a);l=.95 if abs(i-4)<3 else 1.12;w_=.06*(-1)**i
            k.tube([(x*.42,y*.42,1.86),(x*.53,y*.53,1.62),(x*(.60+w_),y*(.60+w_),1.38),(x*(.57-w_),y*(.57-w_),1.16),(x*(.62+w_),y*(.62+w_),l)],[.13,.15,.14,.11,.008],'H',9)
    else:k.tube([(0,.40,1.62),(0,.60,1.55),(0,.68,1.35),(0,.62,1.12)],[.13,.15,.12,.01],'H',9)
    if not f:k.tube([(0,.44,1.61),(0,.50,1.59)],.15,'C',9)
    k.done()
    k=c.new('Coat','hips')
    k.lathe([(.40,.60),(.45,.42),(.52,.24),(.56,.13)],'A',(0,0),arc=(-52,232),n=30,th=.03);k.lathe([(.555,.17),(.585,.165),(.59,.11),(.55,.105)],'T',(0,0),arc=(-52,232),n=30)
    k.lathe([(.405,.50),(.435,.52),(.435,.63),(.405,.65)],'C',(0,0));k.box((0,-.435,.575),(.17,.05,.14),'T');k.box((0,-.455,.575),(.10,.03,.075),'D')
    k.ball((.33,-.31,.55),(.075,.06,.07),'C')
    for i in range(2):k.box((.36+.05*i,-.34,.40-.03*i),(.075,.025,.25),'C',(1,.8,.25*(i*2-1)),(-.2*(i*2-1),0,1))
    k.done()
    k=c.new('Chest_Trim','chest')
    k.tube([(.28,-.27,1.18),(.10,-.42,1.0),(-.12,-.43,.82),(-.33,-.30,.64)],.045,'L',8,(.45,1));k.box((-.01,-.44,.92),(.10,.04,.10),'T',(.8,0,-.6),(.6,0,.8))
    k.done()
    for s,b in((1,'l'),(-1,'r')):
        q=c.new('Epaulette_'+b.upper(),'upperarm.'+b);q.ball((s*.29,0,1.215),(.15,.18,.075),'T')
        for i in range(9):
            a=math.radians(-80+i*20);q.tube([(s*(.29+.14*math.cos(a)),.17*math.sin(a),1.21),(s*(.29+.20*math.cos(a)),.21*math.sin(a),1.185),(s*(.29+.23*math.cos(a)),.22*math.sin(a),1.13)],.019,'T',6)
        q.done()
        q=c.new('Cuff_'+b.upper(),'lowerarm.'+b)
        q.tube([(s*.56,0,1.11),(s*.68,0,1.11)],[.135,.165],'A',12);q.tube([(s*.665,0,1.11),(s*.69,0,1.11)],.172,'T',12);q.done()
    w=c.new('Cutlass','handslot.r');w.tube([R(0,.13),R(0,-.14)],.042,'L',8);w.ball(R(0,.16),.06,'T',10,7)
    w.tube([R(0,.16),R(-.15,.10),R(-.18,-.02),R(-.11,-.14),R(0,-.15)],.024,'T',7,(1,2.2));w.tube([R(0,-.13),R(0,-.17)],.10,'T',12)
    w.blade([R(0,-.16),R(-.01,-.45),R(.0,-.75),R(.07,-1.0),R(.18,-1.18)],[.055,.065,.085,.095,.003],.02,'F');w.done()
    w=c.new('Flintlock','handslot.l');w.tube([L(.10,.10),L(.03,.03),L(-.02,-.08)],[.055,.045,.05],'L',8);w.ball(L(.11,.11),.06,'T',10,7)
    w.tube([L(-.03,-.05),L(-.03,-.42)],[.055,.045],'L',8);w.tube([L(-.06,-.06),L(-.06,-.58)],.036,'F',10);w.tube([L(-.06,-.55),L(-.06,-.61)],[.045,.058],'T',10);w.tube([L(-.06,-.605),L(-.06,-.613)],.03,'D',10)
    w.tube([L(-.09,-.04),L(-.15,.0),L(-.17,-.05)],[.022,.022,.012],'F',6);w.tube([L(.0,-.02),L(.07,-.08),L(.02,-.15)],.012,'T',6);w.done()
    return c,'Idle'

# ---------------------------------------------------------------- PLAGUE DOCTOR
def plague(f=False):
    c=Cls('Plague_Doctor',palette('Plague Doctor',False,A=(.035,.036,.042),T=(.55,.33,.12),L=(.17,.08,.035),F=(.45,.47,.48),D=(.012,.012,.015),G=(.35,.95,.08),U=(.62,.53,.38),C=(.024,.024,.03),H=(.02,.02,.02),glow=1.2),skin=(.03,.03,.035))
    
    if f:c=Cls('Plague_Doctor_F',palette('Plague Doctor F',False,A=(.075,.05,.12),T=(.60,.38,.15),L=(.20,.09,.05),F=(.48,.50,.52),D=(.02,.015,.03),G=(.10,.85,.62),U=(.70,.60,.46),C=(.045,.03,.075),H=(.025,.018,.03),glow=1.2))
    c.p['E']=mat('Plague Doctor lens',(1,.42,.04),.1,.15,2.5);c.p['V']=mat('Plague Doctor violet',(.55,.08,.9),.1,.2,2)
    if f:
        body(c,'Hexweaver','Mage','Hexweaver_Cape',{'G':'T'});c.take('RavenHatBob_Head');backhair(c)
        k=c.new('Hanging_Mask','chest')  # beak mask lowered to the chest so the face shows
        k.ball((0,-.42,1.02),(.17,.11,.15),'U',14,9);k.tube([(0,-.46,1.0),(0,-.60,.97),(0,-.74,.89),(0,-.83,.79)],[.115,.09,.055,.006],'U',11);k.tube([(0,-.585,.975),(0,-.61,.97)],.10,'L',11)
        for sx in(-1,1):
            k.tube([(sx*.085,-.49,1.08),(sx*.095,-.545,1.085)],.062,'T',12);k.tube([(sx*.094,-.54,1.085),(sx*.096,-.553,1.086)],.046,'E',12);k.tube([(sx*.15,-.42,1.06),(sx*.24,-.40,1.20),(sx*.20,-.25,1.30)],.018,'L',6)
        k.done()
        k=c.new('Goggles','head')
        for sx in(-1,1):k.tube([(sx*.135,-.555,2.10),(sx*.15,-.655,2.11)],.105,'T',14);k.tube([(sx*.149,-.65,2.11),(sx*.151,-.667,2.111)],.08,'E',14)
        k.tube([(-.04,-.63,2.11),(.04,-.63,2.11)],.02,'T',7);k.done()
    else:
        body(c,'Mage','Mage','Mage_Cape',{'G':'L'});c.take('Hooded_Head','Rogue',{'A':'C','L':'C','F':'C','D':'C','U':'C','T':'C','G':'C'})
    k=None if f else c.new('Beak_Mask','head')
    if k:k.ball((0,-.24,1.58),(.40,.32,.33),'U',18,12)
    if k:
        k.tube([(0,-.42,1.53),(0,-.62,1.53),(0,-.84,1.47),(0,-1.04,1.36),(0,-1.17,1.23)],[.24,.19,.135,.08,.012],'U',12)
        k.tube([(0,-.60,1.53),(0,-.64,1.525)],.205,'L',12);k.tube([(0,-.86,1.46),(0,-.89,1.445)],.137,'T',12)
        for s in(-1,1):
            k.tube([(s*.19,-.48,1.68),(s*.215,-.565,1.69)],[.125,.125],'T',14);k.tube([(s*.213,-.56,1.69),(s*.218,-.58,1.69)],[.092,.085],'E',14)
            for i in range(4):k.ball((s*.13*(1-.16*i),-.68-.10*i,1.50-.03*i),.014,'T',6,5)
        k.done()
    k=c.new('Hat','head');cy=(0,.0);k.lathe([(.56,1.95),(.80,1.93),(1.0,1.89),(1.02,1.87)],'D',cy,n=36,th=.035)
    k.lathe([(.585,1.94),(.55,2.12),(.51,2.36),(.46,2.41),(0,2.42)],'D',cy);k.lathe([(.59,1.955),(.605,1.97),(.585,2.07),(.572,2.08)],'L',cy);(None if f else (k.box((0,-.605,2.02),(.16,.04,.13),'T'),k.box((0,-.622,2.02),(.09,.03,.065),'D')));k.done()
    k=c.new('Mantle','chest');k.lathe([(.30,1.27),(.40,1.20),(.485,1.05),(.50,1.0)],'L',(0,.0),n=28,th=.03);k.lathe([(.49,1.02),(.515,1.015),(.515,.985),(.49,.98)],'T',(0,0));k.done()
    k=c.new('Robe','hips');panels(k,[(.40,.58),(.45,.40),(.52,.20),(.55,.11)],'A',gap=20);waist(c,k,'L');k.box((0,-.44,.57),(.13,.04,.11),'T')
    for i,m in enumerate('GVEG'):
        a=math.radians([205,232,308,335][i]);x,y=.475*math.cos(a),.475*math.sin(a);k.tube([(x,y,.42),(x,y,.52)],.045,m,9);k.tube([(x,y,.52),(x,y,.58)],[.045,.022],'F',9);k.tube([(x,y,.575),(x,y,.61)],.027,'U',8);k.tube([(x,y,.46),(x,y,.485)],.05,'L',9)
    k.done()
    k=c.new('Satchel','hips');k.box((.50,.12,.38),(.28,.16,.25),'L',(0,1,0));k.box((.57,.12,.46),(.30,.05,.12),'U',(0,1,0));k.box((.60,.12,.41),(.05,.03,.06),'T',(0,1,0));k.done()
    w=c.new('Lantern_Cane','handslot.r');w.tube([R(0,.55),R(0,-.75)],.034,'L',9);w.tube([R(0,.55),R(0,.60)],.045,'T',9)
    for y in(.12,-.16,-.72):w.tube([R(0,y),R(0,y-.05)],.05,'T',9)
    w.tube([R(0,-.76),R(.10,-.90),R(.12,-1.05),R(.0,-1.16),R(-.12,-1.10)],[.034,.034,.032,.028,.018],'T',8)
    lx=-.14;w.tube([R(lx,-1.10),R(lx-.09,-1.10)],.012,'F',6)
    w.tube([R(lx-.09,-1.10),R(lx-.15,-1.10)],[.03,.12],'T',8);w.tube([R(lx-.15,-1.10),R(lx-.35,-1.10)],[.085,.085],'G',8);w.tube([R(lx-.35,-1.10),R(lx-.39,-1.10)],.12,'T',8)
    for i in range(4):
        a=math.radians(45+90*i);y,z=.1*math.cos(a),.1*math.sin(a);w.tube([R(lx-.14,-1.10+y,z),R(lx-.36,-1.10+y,z)],.012,'T',6)
    w.done()
    w=c.new('Flask','handslot.l');w.ball(L(0,-.24),(.125,.125,.125),'G',14,10);w.tube([L(0,-.12),L(0,.05)],[.06,.05],'F',10);w.tube([L(0,.04),L(0,.11)],.055,'U',9);w.tube([L(0,-.11),L(0,-.14)],.09,'T',10);w.done()
    return c,'Idle'

# ---------------------------------------------------------------- ARCHER
def archer(f=False):
    c=Cls('Archer',palette('Archer',False,A=(.055,.17,.05),T=(.52,.33,.12),L=(.17,.08,.032),F=(.60,.66,.68),D=(.045,.035,.025),G=(.75,.10,.05),U=(.50,.42,.28),C=(.035,.115,.04),H=(.4,.15,.04)))
    if f:
        c=Cls('Archer_F',palette('Archer F',False,A=(.03,.17,.15),T=(.62,.42,.16),L=(.21,.095,.04),F=(.62,.68,.70),D=(.05,.035,.025),G=(.85,.33,.04),U=(.62,.53,.38),C=(.02,.115,.11),H=(.48,.17,.03)))
        body(c,'Briarshot','Rogue','Briarshot_Cape',{'G':'T'});c.take('CopperBraid_Head');backhair(c)
        k=c.new('Lowered_Hood','chest');k.lathe([(.30,1.16),(.43,1.17),(.47,1.27),(.41,1.36),(.33,1.33)],'C',(0,.05),n=24);k.ball((0,.42,1.20),(.27,.16,.17),'C',14,9);k.ball((0,-.42,1.21),(.06,.035,.06),'T');k.done()
        k=c.new('Leaf_Circlet','head');circlet(k,'T',r=.56)
        for i in range(9):
            a=math.radians(270+(i-4)*20);x,y=math.cos(a),math.sin(a);k.plate([(0,-.02),(.05,.07),(0,.19-.012*abs(i-4)),(-.05,.07)],'A' if i%2 else 'T',.02,(x*.575,-.02+y*.575,1.97),(-y,x,0),(x*.25,y*.25,1),0)
        k.ball((0,-.63,1.98),(.04,.03,.05),'G',8,6)
        k.tube([(.56,.02,2.0),(.66,.22,2.18),(.66,.46,2.30),(.58,.68,2.32)],[.02,.075,.065,.006],'G',8,(.25,1));k.done()
    else:
        body(c,'Rogue','Rogue','Rogue_Cape',{'G':'U'});c.take('Hooded_Head','Rogue',{'A':'C','L':'C','F':'C','D':'C','U':'C','T':'C','G':'C'})
        k=c.new('Hood_Trim','head')
        k.tube([(.42,-.30,1.93),(.53,-.10,2.10),(.57,.20,2.32),(.52,.48,2.44)],[.025,.085,.075,.006],'G',8,(.25,1));k.tube([(.43,-.28,1.88),(.56,-.06,2.0),(.60,.22,2.14)],[.02,.07,.006],'U',8,(.25,1));k.ball((.42,-.31,1.91),(.05,.06,.06),'T');k.done()
    k=c.new('Quiver','chest');a,b=V((.24,.42,.62)),V((-.26,.50,1.42));k.tube([a,b],[.115,.145],'L',12);d=(b-a).normalized()
    for t in(.06,.5,.92):k.tube([a.lerp(b,t),a.lerp(b,t)+d*.05],.15-.03*(1-t),'T',12)
    for i in range(6):
        q=V((.075*math.cos(i*1.05),.05*math.sin(i*1.05),0))*(1 if i else 0);p=b+q;e=p+d*(.36+.03*(i%3));k.tube([p-d*.1,e],.012,'U',6)
        for r in range(3):
            th=r*math.tau/3;n=d.cross(V((0,1,0))).normalized();n2=d.cross(n);side=n*math.cos(th)+n2*math.sin(th);k.plate([(0,0),(.055,.02),(.055,.13),(0,.17)],'G' if i%2 else 'U',.01,e-d*.16,side,d,0)
    k.tube([(-.26,.30,1.22),(-.27,-.15,1.21),(-.08,-.42,.98),(.14,-.42,.80),(.36,-.25,.64),(.38,.2,.60)],.04,'L',8,(.4,1));k.box((-.0,-.45,.915),(.10,.04,.10),'T',(.8,0,-.55),(.55,0,.8));k.done()
    for s,b in((1,'l'),(-1,'r')):
        q=c.new('Bracer_'+b.upper(),'lowerarm.'+b);q.tube([(s*.50,0,1.11),(s*.68,0,1.11)],[.125,.14],'L',12)
        for x in(.53,.64):q.tube([(s*x,0,1.11),(s*(x+.025),0,1.11)],.146,'T',12)
        q.done()
    q=c.new('Shoulder_Leaf','upperarm.l')
    for i in range(3):q.ball((.26+.09*i,0,1.215-.014*i),(.12,.21-.025*i,.075),'L' if i%2==0 else 'C')
    q.done()
    k=c.new('Belt','hips');waist(c,k,'L');k.box((0,-.44,.565),(.13,.04,.11),'T')
    panels(k,[(.41,.55),(.45,.40),(.49,.27)],'A',gap=26,th=.022,n=18,wave=lambda a,r,z:(r,z-(.06*abs(math.sin(math.radians(a*4.5))) if z<.3 else 0)));k.box((-.42,-.22,.47),(.15,.10,.15),'L',(.45,-.9,0));k.done()
    w=c.new('Longbow','handslot.l');z=.0;limb=[(-1.02,.20),(-.95,.06),(-.72,-.10),(-.40,-.13),(-.14,-.06),(0,-.03),(.14,-.06),(.40,-.13),(.72,-.10),(.95,.06),(1.02,.20)]
    w.tube([L(x*.92,y-.02,z) for x,y in limb],[.014,.026,.036,.042,.044,.046,.044,.042,.036,.026,.014],'L',9,(1,1.25));w.tube([L(-.12,-.075),L(-.05,-.055),L(.05,-.055),L(.12,-.075)],.058,'D',10)
    for s in(-1,1):w.tube([L(s*.13,-.08),L(s*.17,-.09)],.062,'T',10);w.tube([L(s*.60,-.14),L(s*.64,-.135)],.048,'T',9);w.ball(L(s*.94,.19),.032,'T',8,6)
    w.tube([L(-.93,.18),L(.93,.18)],.007,'U',5);w.done()
    w=c.new('Arrow','handslot.r');w.tube([R(0,.42),R(0,-.62)],.016,'U',7);w.blade([R(0,-.60),R(0,-.66),R(0,-.80)],[.02,.055,.002],.016,'F')
    for r in range(3):
        t=r*math.tau/3;w.plate([(0,0),(.065,.03),(.065,.16),(0,.20)],'G',.01,R(0,.22),(math.cos(t),0,math.sin(t)),(0,1,0),0)
    w.done()
    return c,'Idle'

X0=5.8
BUILT=[fn(g) for g in(False,True) for fn in(samurai,necromancer,dragoon,corsair,plague,archer)]
for i,(c,anim) in enumerate(BUILT):
    r=c.rig;r.data.pose_position='POSE';r.animation_data_create()
    act=bpy.data.actions[anim];r.animation_data.action=act
    if hasattr(r.animation_data,'action_slot') and act.slots:r.animation_data.action_slot=act.slots[0]
    r.data.display_type='STICK';r.show_in_front=False
    if hasattr(r.data,'show_bone_custom_shapes'):r.data.show_bone_custom_shapes=False
    r.location=(X0+2.6*(i%6),-3.2*(i//6),0)
for o in SRCOBJ:
    if o.name in S:bpy.data.objects.remove(o,do_unlink=True)
for col in SRCCOLS:bpy.data.collections.remove(col)
for col in list(ROOT.children):
    if col not in [c.col for c,_ in BUILT]:
        for o in list(col.objects):bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.collections.remove(col)
    else:col.name=col.name.split('.')[0]
for a in bpy.data.actions:a.use_fake_user=True
bpy.context.scene.frame_set(12)
bpy.data.orphans_purge(do_recursive=True)
for c,_ in BUILT:
    print('CLASS',c.name,'parts',len(c.objs),'tris',sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in c.objs))
if len(ARGS)<2:
    bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'KnightClasses.blend'),compress=True)
for c,_ in BUILT:
    if c.name not in ARGS[1:]:continue
    bpy.ops.object.select_all(action='DESELECT');keep=c.rig.location.copy();c.rig.location=(0,0,0)
    for o in [c.rig]+c.objs:o.select_set(True)
    bpy.context.view_layer.objects.active=c.rig
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,c.name+'.glb'),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='ACTIONS',export_yup=True)
    c.rig.location=keep
