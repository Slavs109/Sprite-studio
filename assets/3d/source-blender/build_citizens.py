"""Original Tiny Kingdom modular chibi character builder. Blender 4.3+.
Run: blender -b -t 2 --python assets/3d/source-blender/build_citizens.py -- --output assets/3d
"""
import argparse, json, math, sys, pathlib, copy, struct
from mathutils import Vector, Matrix
import bpy
from math import sin, cos, pi, sqrt
P=pathlib.Path
sys.path.insert(0,str(P(__file__).resolve().parent))
import retarget_citizen_rig as retarget
def rgb(h):
    h=h.lstrip('#')
    # Convert artist sRGB swatches to linear vertex color.
    def linear(x): return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
    return tuple(linear(int(h[i:i+2],16)/255) for i in (0,2,4))+(1,)
SKIN=['efb17e','d98e5e','9f603e','f6c299','bd7856']
HAIR=['63331f','3a2928','b35b28','d6a649','c7c6c3','842b25','2a3440']
DARK='402620'; INK='201b1c'; GOLD='d49b36'; SHIRT='f1dfb7'; LEATHER='754728'; SOLE='372a26'; STEEL='a4b3b9'; SILVER='e2e9e8'
# Each role has a deliberate silhouette, garment, headwear, and held accessory.
ROLES={
'peasant':('795437','cream','none','none'),
'farmer':('84612c','cream','straw','pitchfork'),
'rancher':('80583b','cream','cowboy','rope'),
'fisher':('345f8b','blue','cap','fishing_rod'),
'miner':('855c36','dark','miner','pickaxe'),
'lumberjack':('9d362f','red','beanie','axe'),
'builder':('c19732','blue','hardhat','hammer'),
'blacksmith':('674435','dark','none','hammer'),
'carpenter':('927048','cream','none','plank'),
'tailor':('6e4c70','cream','none','scissors'),
'chef':('f3e6ce','cream','chef','pan'),
'merchant':('527085','cream','none','pack'),
'innkeeper':('964a32','cream','none','mug'),
'healer':('467d7a','white','healer','satchel'),
'alchemist':('567748','purple','alchemist','flask'),
'mage':('6445a1','purple','wizard','staff'),
'scholar':('425d90','blue','none','book'),
'guard':('536b79','dark','helmet','spear'),
'knight':('a3aeb5','dark','knight','shield'),
'archer':('4b733c','green','hood','bow'),
'bard':('944d3e','cream','bard','lute'),
'king':('a52b38','white','crown','scepter'),
'queen':('bf4c79','pink','tiara','none'),
}
PALETTES={'kingdom':'365caa','village':'517b41','merchant':'a97831','guild':'694c9d','royal':'b82d3d','undead':'525a68'}
FACES=['neutral','happy','excited','sad','angry','surprised','thinking','wink','tired','sleep']
CLIPS=retarget.CLIPS
MATS={}
def material(kind):
    if kind in MATS: return MATS[kind]
    mat=bpy.data.materials.new('Citizen_'+kind); mat.use_nodes=True
    n=mat.node_tree.nodes; bs=n.get('Principled BSDF')
    bs.inputs['Roughness'].default_value={'matte':.72,'metal':.38,'gloss':.24}[kind]
    bs.inputs['Metallic'].default_value=.55 if kind=='metal' else 0
    attr=n.new('ShaderNodeVertexColor'); attr.layer_name='Palette'
    mat.node_tree.links.new(attr.outputs['Color'],bs.inputs['Base Color'])
    MATS[kind]=mat;return mat
class Part:
    def __init__(self): self.v=[]; self.f=[]; self.b=[]; self.c=[]; self.k=[]
    def add(self,v,f,b,c,k='matte'):
        start=len(self.v); self.v.extend(v); self.f.extend(tuple(i+start for i in face) for face in f)
        self.b.extend([b]*len(v));self.c.extend([rgb(c)]*len(v));self.k.extend([k]*len(f))
    def ell(self,center,size,b,c,k='matte',seg=12,rings=8,power=1,rot=None):
        # True pole topology, no coincident pole vertices.
        def sp(x):return math.copysign(abs(x)**power,x)
        def transform(v):
            v=Vector(v)
            return tuple(Vector(center)+(rot@v if rot else v))
        vertices=[transform((0,0,-size[2]))]
        for i in range(1,rings):
            a=-pi/2+pi*i/rings
            for j in range(seg):
                p=2*pi*j/seg
                vertices.append(transform((size[0]*sp(cos(a))*sp(cos(p)),size[1]*sp(cos(a))*sp(sin(p)),size[2]*sp(sin(a)))))
        vertices.append(transform((0,0,size[2])))
        faces=[]
        for j in range(seg): faces.append((0,1+(j+1)%seg,1+j))
        for i in range(rings-2):
            for j in range(seg):
                a=1+i*seg+j; d=1+i*seg+(j+1)%seg
                faces.append((a,d,d+seg,a+seg))
        top=len(vertices)-1
        for j in range(seg): faces.append((top,1+(rings-2)*seg+j,1+(rings-2)*seg+(j+1)%seg))
        self.add(vertices,faces,b,c,k)
    def lathe(self,center,profile,b,c,k='matte',seg=16,ratio=1.0,rot=None):
        verts=[]
        for z,r in profile:
            for j in range(seg):
                a=2*pi*j/seg;v=Vector((r*cos(a),r*ratio*sin(a),z))
                verts.append(tuple(Vector(center)+(rot@v if rot else v)))
        faces=[tuple(reversed(range(seg)))]
        for i in range(len(profile)-1):
            for j in range(seg):
                a=i*seg+j;d=i*seg+(j+1)%seg;faces.append((a,d,d+seg,a+seg))
        faces.append(tuple(range((len(profile)-1)*seg,len(profile)*seg)))
        self.add(verts,faces,b,c,k)
    def rod(self,a,d,r,b,c,k='matte',r2=None,seg=8):
        a=Vector(a);d=Vector(d);delta=d-a
        if delta.length<.0001:return
        self.lathe(tuple((a+d)/2),[(-delta.length/2,r),(delta.length/2,r if r2 is None else r2)],b,c,k,seg,rot=delta.to_track_quat('Z','Y').to_matrix())
    def link_ell(self,a,d,r,b,c,k='matte',power=1):
        a=Vector(a);d=Vector(d);delta=d-a
        self.ell((a+d)/2,(r,r,delta.length*.64),b,c,k,10,6,power,delta.to_track_quat('Z','Y').to_matrix())
    def tube(self,points,r,b,c,k='matte',seg=7):
        for a,d in zip(points,points[1:]):self.rod(a,d,r,b,c,k,seg=seg)
    def mesh(self,name,rig,collection):
        if not self.v:return
        mesh=bpy.data.meshes.new(name+'_mesh');mesh.from_pydata(self.v,[],self.f);mesh.update()
        ob=bpy.data.objects.new(name,mesh);collection.objects.link(ob)
        kinds=list(dict.fromkeys(self.k))
        for k in kinds:mesh.materials.append(material(k))
        for p,k in zip(mesh.polygons,self.k):p.material_index=kinds.index(k);p.use_smooth=True
        color=mesh.color_attributes.new(name='Palette',type='FLOAT_COLOR',domain='POINT')
        for d,c in zip(color.data,self.c):d.color=c
        mesh.color_attributes.active_color=color
        groups={}
        self.b=[('tool' if name=='gear' and x=='hand.R' else 'offhand' if name=='gear' and x=='hand.L' else retarget.alias(x)) for x in self.b]
        for bone in sorted(set(self.b)):
            group=ob.vertex_groups.new(name=bone);groups[bone]=group
            group.add([i for i,x in enumerate(self.b) if x==bone],1.0,'REPLACE')
        mod=ob.modifiers.new('CitizenSkin','ARMATURE');mod.object=rig
        ob.parent=rig
        return ob
def crown(part,z,b,style):
    part.lathe((0,0,z),[(-.04,.35),(0,.39),(.064,.38)],b,GOLD,'metal',18)
    count=7
    for i in range(count):
        a=2*pi*i/count; r=.33
        part.ell((r*cos(a),r*sin(a),z+.12),(.075,.075,.15),b,GOLD,'metal',8,5)
        part.ell((r*cos(a),r*sin(a),z+.205),(.035,.035,.045),b,'e74448','gloss',8,5)
def make_character(name,spec,collect):
    role=spec.get('role','peasant'); palette,shirt_kind,hat,tool=ROLES[role]
    color=spec.get('palette',palette); skin=SKIN[spec.get('skin',0)%len(SKIN)]; hair=HAIR[spec.get('hair',0)%len(HAIR)]
    undead=spec.get('undead',False)
    if undead:skin='d5cfc3';hair='383a41';hat='hood'
    female=spec.get('female',False); build=spec.get('build',1.0); age=spec.get('age','adult'); face=spec.get('face','neutral')
    # Common joint layout and named deform bones. Outfit/gear meshes can be removed or swapped on this rig.
    parts={x:Part() for x in ['body','face','hair','outfit','headwear','gear']}
    body,fac,hairp,out,headwear,gear=parts.values()
    arm=bpy.data.armatures.new(name+'_skeleton'); rig=bpy.data.objects.new(name+'_rig',arm);collect.objects.link(rig)
    bpy.context.view_layer.objects.active=rig;rig.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
    bones={}
    def bone(n,h,t,parent=None):
        b=arm.edit_bones.new(n);b.head=h;b.tail=t
        if parent:b.parent=bones[parent]
        bones[n]=b
    layout=retarget.bone_layout(build)
    for joint,parent in retarget.HIERARCHY:
        h,t=layout[joint];bone(joint,h,t,parent)
    bpy.ops.object.mode_set(mode='OBJECT');rig.select_set(False)
    rig['role']=role;rig['style']='Tiny Kingdom original chibi';rig['modular']=True
    # Compact proportions, layered tailor-made silhouettes.
    out.lathe((0,0,.78),[(-.28,.23*build),(-.18,.29*build),(.02,.31*build),(.18,.27*build),(.28,.22*build)],'chest',color,ratio=.72)
    body.ell((0,0,1.12),(.15,.14,.12),'chest',skin,seg=12,rings=6)
    # collar, belt, seam, gold clasp
    shirt={'cream':SHIRT,'dark':'453e39','blue':'7191a4','red':'d75d49','white':'fff1d7','purple':'8871c0','green':'739c51','pink':'f6a2bd'}[shirt_kind]
    out.ell((0,-.15,1.03),(.18,.08,.12),'chest',shirt,seg=12,rings=6,power=.65)
    out.lathe((0,0,.58),[(-.043,.277*build),(.043,.277*build)],'pelvis',LEATHER,ratio=.76)
    out.ell((0,-.217*build,.58),(.073,.025,.058),'pelvis',GOLD,'metal',8,5,power=.4)
    out.ell((0,-.241*build,.58),(.044,.01,.029),'pelvis',DARK,seg=8,rings=5,power=.45)
    for z in (.77,.89):out.ell((0,-.232*build,z),(.027,.016,.027),'chest',GOLD,'metal',8,5)
    if female or role in ('queen','mage','alchemist'):
        out.lathe((0,0,.48),[(-.31,.37*build),(-.26,.36*build),(-.10,.32*build),(.11,.25*build)],'pelvis',color,ratio=.73)
        out.lathe((0,0,.20),[(-.02,.373*build),(.021,.367*build)],'pelvis',shirt,ratio=.73)
    if role in ('farmer','rancher','builder','miner','blacksmith','carpenter','innkeeper','chef','tailor'):
        apron='b78a52' if role!='chef' else 'fff0db'
        out.ell((0,-.222*build,.71),(.19*build,.041,.22),'chest',apron,seg=10,rings=6,power=.45)
        for s in (-1,1):out.rod((s*.125,-.17,1.01),(s*.14,-.22,.79),.027,'chest',LEATHER)
    for s,side in [(-1,'L'),(1,'R')]:
        xa=s*.27*build; xe=s*.39*build; xw=s*.45*build
        out.link_ell((xa,0,1.03),(xe,0,.79),.132,'upper_arm.'+side,shirt if role not in ('guard','knight') else STEEL)
        out.link_ell((xe,0,.79),(s*.43*build,-.006,.65),.097,'forearm.'+side,color)
        body.ell((xw,-.015,.57),(.091,.087,.12),'hand.'+side,skin,seg=10,rings=7)
        body.ell((xw-s*.06,-.065,.59),(.041,.043,.061),'thumb_'+side.lower(),skin,seg=8,rings=5)
        out.link_ell((s*.16*build,0,.50),(s*.17*build,0,.27),.124,'thigh.'+side,'534235')
        out.link_ell((s*.17*build,0,.33),(s*.17*build,0,.12),.118,'shin.'+side,LEATHER)
        out.ell((s*.17*build,-.07,.105),(.145,.22,.105),'foot.'+side,LEATHER,seg=12,rings=7,power=.65)
        out.ell((s*.17*build,-.07,.042),(.151,.225,.042),'foot.'+side,SOLE,seg=10,rings=5,power=.55)
        if role in ('guard','knight'):
            out.ell((xa,0,1.02),(.17,.16,.14),'upper_arm.'+side,STEEL,'metal',10,6)
            out.ell((xe,0,.73),(.112,.10,.13),'forearm.'+side,STEEL,'metal',10,6)
    # Large rounded sculpted head and ears.
    body.ell((0,-.015,1.43),(.388,.317,.394),'head',skin,seg=20,rings=12,power=.87)
    for s in (-1,1):
        body.ell((s*.365,0,1.42),(.092,.073,.114),'head',skin,seg=10,rings=7)
        fac.ell((s*.385,-.052,1.42),(.039,.016,.06),'head','d88d6a',seg=8,rings=5)
    # Glossy expressive black oval eyes, highlights, sculpted nose and mouth.
    for s in (-1,1):
        x=s*.136;y=-.300
        ey=.093 if face not in ('tired','sleep') else .031
        if face=='wink' and s==1:ey=.016
        if face=='excited':ey=.104
        if face=='surprised':ey=.11
        eye_bone='eye_'+('l' if s<0 else 'r')
        brow_bone='brow_'+('l' if s<0 else 'r')
        fac.ell((x,y,1.463),(.083 if undead else .056,.028,ey),eye_bone,INK,'gloss',10,8)
        if ey>.04: fac.ell((x-.012,y-.026,1.49),(.023 if undead else .015,.006,.024),eye_bone,'a5e6ff' if undead else 'fff6de','gloss',8,5)
        tilt=(.045*s if face=='angry' else -.04*s if face=='sad' else .018 if face=='thinking' else 0)
        brow=1.586+(.035 if face in ('surprised','excited') else .03 if face=='thinking' and s==1 else -.025 if face in ('tired','sleep') else 0)
        fac.link_ell((x-.064,-.306,brow+tilt),(x+.064,-.306,brow-tilt),.021,brow_bone,hair)
    fac.ell((0,-.329,1.388),(.044,.045,.047),'head',skin,seg=10,rings=7)
    if undead:
        for j in range(-2,3):fac.ell((j*.032,-.302,1.296),(.014,.014,.038),'head','b1aaa0',seg=8,rings=5)
    elif face in ('surprised','excited'):
        fac.ell((0,-.303,1.312),(.042,.019,.043),'jaw','633327',seg=10,rings=7)
    else:
        curve=-.029 if face in ('sad','angry') else .035 if face in ('happy','wink') else -.009 if face=='thinking' else .002 if face in ('sleep','tired') else .008
        fac.tube([(-.055,-.294,1.313+curve),(0,-.315,1.307),(.055,-.294,1.313+curve)],.009,'jaw','88472f')
    for s in (-1,1):fac.ell((s*.233,-.27,1.357),(.055,.014,.025),'head','d78a6a',seg=8,rings=5)
    # Hair crown, asymmetrical tapered clumps and varying side locks.
    if role not in ('guard','knight') and not undead:
        hairp.ell((0,.012,1.67),(.399,.327,.245),'hair_back',hair,seg=16,rings=9)
        for s in (-1,1):
            hairp.link_ell((s*.29,.03,1.67),(s*.321,-.01,1.43 if not female else 1.18),.11,'hair_back',hair)
        for i,(x,z,dx) in enumerate([(-.25,1.71,-.13),(-.13,1.77,-.12),(0,1.81,-.10),(.13,1.77,-.09),(.25,1.70,-.06)]):
            hairp.link_ell((x,.015,z),(x+dx,-.305,z-.125),.103,'hair_front',hair)
        if female:
            hairp.ell((.04,.21,1.36),(.30,.17,.38),'hair_back',hair,seg=12,rings=8)
            hairp.link_ell((.24,.05,1.48),(.28,-.095,1.05),.111,'hair_back',hair)
        if age=='elder' or role in ('king','blacksmith','lumberjack','miner'):
            beard='cbd0cb' if age=='elder' else hair
            hairp.ell((0,-.238,1.21),(.25,.135,.16),'jaw',beard,seg=14,rings=8)
            for s in (-1,1):
                hairp.link_ell((s*.05,-.31,1.35),(s*.135,-.27,1.32),.04,'head',beard)
    # Distinct hats and accessories.
    if hat in ('straw','cowboy','bard'):
        hc={'straw':'d3b06a','cowboy':'8b512e','bard':'873a3a'}[hat]
        headwear.lathe((0,0,1.72),[(-.025,.49),(0,.50),(.035,.45)],'head',hc,ratio=.84)
        headwear.lathe((0,0,1.76),[(0,.34),(.07,.34),(.20,.24),(.22,.15)],'head',hc,ratio=.91)
        headwear.lathe((0,0,1.8),[(0,.342),(.055,.336)],'head',LEATHER,ratio=.91)
        if hat=='bard':headwear.link_ell((.31,.05,1.8),(.49,.03,2.04),.053,'head','f4e4c1')
    elif hat in ('cap','miner','hardhat','beanie','healer'):
        hc={'cap':'376d9b','miner':'ad833a','hardhat':'e7b92c','beanie':'aa3535','healer':'f4edda'}[hat]
        headwear.ell((0,.015,1.735),(.423,.352,.22),'head',hc,seg=16,rings=8)
        headwear.ell((0,-.25,1.68),(.32,.20,.038),'head',hc,seg=12,rings=6)
        if hat=='miner':
            headwear.ell((0,-.34,1.79),(.088,.045,.087),'head',STEEL,'metal')
            headwear.ell((0,-.381,1.79),(.062,.018,.062),'head','fff3a1','gloss')
        if hat=='healer':
            headwear.rod((-.075,-.30,1.77),(.075,-.30,1.77),.023,'head','bd3440')
            headwear.rod((0,-.30,1.70),(0,-.30,1.84),.023,'head','bd3440')
    elif hat=='chef':
        headwear.lathe((0,0,1.77),[(0,.30),(.15,.33),(.19,.33)],'head','fff1db')
        for j in range(7):
            a=j*2*pi/7;headwear.ell((.18*cos(a),.18*sin(a),1.98),(.17,.17,.17),'head','fff1db',seg=10,rings=6)
    elif hat in ('wizard','alchemist'):
        hc='6943a6' if hat=='wizard' else '4b3269'
        headwear.lathe((0,0,1.75),[(-.02,.49),(0,.51),(.045,.44)],'head',hc,ratio=.86)
        headwear.lathe((0,0,1.76),[(0,.32),(.16,.25),(.30,.16),(.43,.065),(.51,.015)],'head',hc)
        headwear.lathe((0,0,1.80),[(0,.315),(.06,.294)],'head',GOLD)
    elif hat in ('helmet','knight'):
        headwear.ell((0,.025,1.60),(.405,.335,.28),'head',STEEL,'metal',18,10)
        headwear.ell((0,-.25,1.60),(.34,.105,.13),'head','73858a','metal',12,6)
        for s in (-1,1):
            headwear.rod((s*.22,-.335,1.68),(s*.22,-.34,1.53),.021,'head',SILVER,'metal')
        if hat=='knight':
            headwear.link_ell((0,.04,1.81),(0,-.02,2.06),.11,'head','ae283d')
    elif hat=='hood':
        headwear.ell((0,.104,1.655),(.439,.39,.345),'head','3b3b45' if undead else '496c3d',seg=16,rings=9)
        for s in (-1,1):headwear.link_ell((s*.27,-.13,1.68),(s*.36,-.11,1.28),.095,'head','54535b' if undead else '71944c')
    elif hat in ('crown','tiara'): crown(headwear,1.78,'head',hat)
    if role in ('king','queen','knight','mage','archer'):
        out.ell((0,.14,.81),(.33,.105,.35),'cape_upper',color,seg=12,rings=8,power=.55)
        out.ell((0,.16,.50),(.33,.10,.24),'cape_lower',color,seg=12,rings=7,power=.55)
        out.ell((0,0,1.02),(.32,.20,.06),'chest',GOLD if role=='mage' else SHIRT,seg=12,rings=6)
    if role in ('king','queen'):
        for z in (.84,.96):
            for s in (-1,1):out.ell((s*.21,-.13,z),(.067,.032,.038),'chest',GOLD,'metal',8,5)
    if role=='knight':
        # Chest breastplate and layered placket, distinct from leather guard.
        out.ell((0,-.13,.83),(.275,.125,.24),'chest',STEEL,'metal',14,8,power=.78)
        out.ell((0,-.255,.81),(.045,.018,.115),'chest',SILVER,'metal',8,6,power=.48)
    if role=='lumberjack':
        for z in (.72,.84,.96):
            out.rod((-.2,-.203,z),(.2,-.203,z),.018,'chest','632a2a')
        for s in (-1,1):out.rod((s*.12,-.207,.68),(s*.12,-.207,1.0),.019,'chest','632a2a')
    if role=='scholar':
        for s in (-1,1):
            pts=[(s*.136+.079*cos(j*2*pi/12),-.34,1.463+.104*sin(j*2*pi/12)) for j in range(13)];fac.tube(pts,.012,'head',GOLD)
        fac.rod((-.055,-.34,1.48),(.055,-.34,1.48),.011,'head',GOLD)
    # Prop is a separate named mesh weighted to the hand/back.
    x=.52*build; B='hand.R'; handle='8a5b36'
    def rod(a,d,r,col=handle,k='matte',b=B):gear.rod(a,d,r,b,col,k)
    def box(c,s,col,k='matte',b=B):gear.ell(c,s,b,col,k,10,6,power=.38)
    if tool in ('pitchfork','pickaxe','axe','hammer','spear','staff','scepter','fishing_rod'):
        top=1.62 if tool in ('pitchfork','spear','staff','fishing_rod') else 1.11
        rod((x,-.04,.30),(x,-.04,top),.036)
        if tool=='pitchfork':
            rod((x-.13,-.04,top),(x+.13,-.04,top),.025,STEEL,'metal')
            for i in (-1,0,1):rod((x+i*.13,-.04,top),(x+i*.13,-.04,top+.22),.024,STEEL,'metal')
        elif tool=='spear':gear.lathe((x,-.04,top),[(0,.065),(.21,.014)],B,STEEL,'metal',8)
        elif tool=='fishing_rod':
            gear.tube([(x,-.04,top),(x+.03,-.06,top+.2),(x+.16,-.09,top+.25)],.016,B,LEATHER)
            rod((x+.16,-.09,top+.25),(x+.16,-.09,1.05),.008,'e2d5bd')
            gear.ell((x+.16,-.09,1.0),(.055,.038,.10),B,'5786a5',seg=10,rings=6)
        elif tool=='staff':
            gear.ell((x,-.04,top+.08),(.115,.115,.12),B,'8e61e5','gloss')
            gear.lathe((x,-.04,top),[(0,.09),(.09,.125)],B,GOLD,'metal',10)
        elif tool=='scepter':gear.ell((x,-.04,top+.08),(.095,.095,.095),B,GOLD,'metal')
        elif tool=='pickaxe':gear.tube([(x-.20,-.04,top-.08),(x-.09,-.04,top+.055),(x+.11,-.04,top+.05),(x+.23,-.04,top-.12)],.035,B,STEEL,'metal')
        elif tool=='axe':box((x+.09,-.04,top),(.15,.045,.14),STEEL,'metal')
        else:box((x,-.04,top),(.16,.075,.075),STEEL,'metal')
    elif tool=='rope':
        pts=[(x+.12*cos(j*2*pi/16),-.08,.60+.17*sin(j*2*pi/16)) for j in range(17)];gear.tube(pts,.032,B,'d2ac6a')
    elif tool=='plank':box((x,-.10,.66),(.10,.041,.29),'b7824e')
    elif tool=='scissors':
        for s in (-1,1):rod((x,-.1,.58),(x+s*.10,-.1,.91),.024,STEEL,'metal')
    elif tool=='pan':
        rod((x,-.05,.57),(x,-.27,.63),.037,LEATHER)
        gear.lathe((x,-.32,.63),[(0,.115),(.035,.14),(.055,.15)],B,'525359','metal')
        gear.ell((x,-.32,.695),(.075,.075,.018),B,'efb14d',seg=10,rings=5)
    elif tool=='pack':
        box((0,.24,.82),(.24,.17,.28),'9a6a40',b='chest')
        for s in (-1,1):rod((s*.18,.25,.96),(s*.18,.18,.63),.035,LEATHER,b='chest')
    elif tool=='mug':
        gear.lathe((x,-.12,.60),[(-.06,.09),(.09,.10)],B,'bd8947',seg=12)
        gear.lathe((x,-.12,.69),[(0,.101),(.02,.101)],B,'f2bd72',seg=12)
    elif tool=='satchel':box((x,-.08,.52),(.14,.09,.13),'916847')
    elif tool=='flask':
        gear.ell((x,-.08,.70),(.102,.102,.13),B,'6ca779','gloss')
        gear.lathe((x,-.08,.78),[(0,.042),(.11,.038)],B,'a1d1aa','gloss')
        gear.lathe((x,-.08,.90),[(0,.048),(.025,.048)],B,LEATHER)
    elif tool=='book':
        box((x,-.10,.66),(.12,.052,.16),'743e35');box((x,-.16,.66),(.10,.009,.14),'eee0b5')
    elif tool=='shield':
        box((-x,-.16,.72),(.21,.045,.28),'a8323e',b='hand.L')
        box((-x,-.21,.72),(.04,.015,.20),'e6ded0',b='hand.L');box((-x,-.22,.73),(.15,.015,.037),'e6ded0',b='hand.L')
        rod((x,-.04,.46),(x,-.04,.70),.039,LEATHER)
        box((x,-.04,.69),(.12,.047,.03),GOLD,'metal')
        gear.lathe((x,-.04,.70),[(0,.064),(.47,.053),(.59,.008)],B,STEEL,'metal',4,ratio=.46)
        gear.ell((x,-.04,.45),(.047,.047,.05),B,GOLD,'metal',8,5)

    elif tool=='bow':
        pts=[(x+.17*cos(-pi/2+j*pi/12),-.06,.85+.43*sin(-pi/2+j*pi/12)) for j in range(13)]
        gear.tube(pts,.03,B,LEATHER);rod(pts[0],pts[-1],.009,'efe4c5')
        box((0,.22,.83),(.10,.10,.31),'6c4c36',b='chest')
    elif tool=='lute':
        gear.ell((x,-.13,.55),(.17,.075,.21),B,'bc8043')
        gear.ell((x,-.21,.61),(.05,.014,.05),B,'523326')
        rod((x,-.14,.65),(x+.12,-.14,1.05),.042,LEATHER)
    objs=[]
    for cat,part in parts.items():
        ob=part.mesh(cat,rig,collect)
        if ob:ob['module']=cat;objs.append(ob)
    if age=='youth':rig.scale=(.83,.83,.83)
    elif age=='elder':rig.scale=(.96,.96,.93)
    return rig,objs
def clear():
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    for c in list(bpy.data.collections):
        if c.name!='Collection':bpy.data.collections.remove(c)
    for block in list(bpy.data.actions):
        if block.users==0:bpy.data.actions.remove(block)
ANIM_CACHE={}
def load_glb(path):
    blob=path.read_bytes(); n=struct.unpack_from('<I',blob,12)[0]
    data=json.loads(blob[20:20+n]); off=20+n
    length=struct.unpack_from('<I',blob,off)[0]
    return data,blob[off+8:off+8+length]
def write_glb(path,data,binary):
    data['buffers'][0]['byteLength']=len(binary)
    j=json.dumps(data,separators=(',',':')).encode();j+=b' '*((-len(j))%4)
    binary=bytes(binary)+b'\0'*((-len(binary))%4)
    path.write_bytes(struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(binary))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(binary),b'BIN\0')+binary)
def apply_aliases(data,role):
    table={a['name']:a for a in data.get('animations',[])}
    selected=[]
    for clip in CLIPS:
        src=retarget.WORK.get(role,'hoe') if clip=='work' else retarget.ALIASES.get(clip,clip)
        a=copy.deepcopy(table[src]);a['name']=clip
        selected.append(a)
    data['animations']=selected
def copy_animations(path,template,role):
    dst,db=load_glb(path);src,sb=template;binary=bytearray(db)
    dnodes={n.get('name'):i for i,n in enumerate(dst['nodes'])}
    # Import only animation accessors, not another character's mesh or skin buffers.
    views={};accessors={}
    def copy_accessor(index):
        if index in accessors:return accessors[index]
        ac=copy.deepcopy(src['accessors'][index]);vi=ac['bufferView']
        if vi not in views:
            view=copy.deepcopy(src['bufferViews'][vi]);beg=view.get('byteOffset',0)
            binary.extend(b'\0'*((-len(binary))%4));view['byteOffset']=len(binary)
            binary.extend(sb[beg:beg+view['byteLength']])
            views[vi]=len(dst['bufferViews']);dst['bufferViews'].append(view)
        ac['bufferView']=views[vi];accessors[index]=len(dst['accessors']);dst['accessors'].append(ac)
        return accessors[index]
    for animation in src['animations']:
        if animation['name'] not in retarget.SOURCE:continue
        a=copy.deepcopy(animation)
        for sampler in a['samplers']:
            sampler['input']=copy_accessor(sampler['input']);sampler['output']=copy_accessor(sampler['output'])
        for channel in a['channels']:
            target=channel['target'];node=src['nodes'][target['node']]['name'];target['node']=dnodes[node]
        dst.setdefault('animations',[]).append(a)
    apply_aliases(dst,role);write_glb(path,dst,binary)
def export_model(out,name,sp,save_blend=False):
    clear();c=bpy.data.collections.new(name);bpy.context.scene.collection.children.link(c)
    rig,objs=make_character(name,sp,c)
    build=sp.get('build',1.0);fresh=build not in ANIM_CACHE
    if fresh:retarget.apply(rig)
    for ob in bpy.context.selected_objects:ob.select_set(False)
    for ob in [rig,*objs]:ob.select_set(True)
    bpy.context.view_layer.objects.active=rig
    if fresh:
        for t in rig.animation_data.nla_tracks:t.mute=True
    bpy.context.scene.frame_set(1)
    if fresh:
        for t in rig.animation_data.nla_tracks:t.mute=False
    p=out/'exports-glb'/f'{name}.glb'
    bpy.ops.export_scene.gltf(filepath=str(p),export_format='GLB',use_selection=True,export_animations=fresh,export_animation_mode='NLA_TRACKS',export_anim_slide_to_zero=True,export_force_sampling=True,export_all_influences=False,export_materials='EXPORT',export_yup=True)
    if fresh:
        data,binary=load_glb(p);ANIM_CACHE[build]=(copy.deepcopy(data),binary)
        apply_aliases(data,sp.get('role','peasant'));write_glb(p,data,binary)
    else:copy_animations(p,ANIM_CACHE[build],sp.get('role','peasant'))
    data,_=load_glb(p);anim=[a['name'] for a in data.get('animations',[])]
    tris=sum(len(o.data.polygons) and sum(len(f.vertices)-2 for f in o.data.polygons) for o in objs)
    assert anim and data.get('skins') and sorted(anim)==sorted(CLIPS),(name,anim)
    assert tris<=8000,(name,tris)
    if save_blend:
        for t in rig.animation_data.nla_tracks:t.mute=True
        bpy.context.scene.frame_set(1);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out/'source-blender'/'citizen_base.blend'),compress=True)
    return {'name':name,'spec':sp,'triangles':tris,'bytes':p.stat().st_size,'clips':anim,'modules':[o.name for o in objs],'joints':len(rig.data.bones)}
def variants():
    specs={}
    for i,r in enumerate(ROLES):
        specs[r]={'role':r,'skin':i%5,'hair':i%7,'female':r in ('queen','tailor','healer','innkeeper','merchant'),'build':1.04 if r in ('blacksmith','rancher','king') else 1.0}
    specs['citizen_female']={'role':'peasant','female':True,'hair':5,'skin':3}
    specs['citizen_youth']={'role':'peasant','age':'youth','hair':3,'skin':3}
    specs['citizen_elder']={'role':'peasant','age':'elder','hair':4,'skin':1}
    specs['citizen_slim']={'role':'peasant','build':.83,'hair':1,'skin':2}
    specs['citizen_stocky']={'role':'peasant','build':1.18,'hair':2,'skin':4}
    specs['citizen_heavy']={'role':'peasant','build':1.32,'hair':0,'skin':1}
    for k,col in PALETTES.items():specs['faction_'+k]={'role':'peasant','palette':col,'hair':1,'skin':2,'undead':k=='undead'}
    for face in FACES:specs['expression_'+face]={'role':'peasant','face':face}
    return specs
def preview(out,specs):
    clear()
    scene=bpy.context.scene
    names=['peasant','citizen_female','citizen_elder','farmer','miner','lumberjack','knight','mage','archer','chef','king','queen']
    for i,n in enumerate(names):
        c=bpy.data.collections.new(n);scene.collection.children.link(c);rig,objs=make_character(n,specs[n],c)
        # Rows in X/Z plane; camera looking along -Y.
        rig.location=((i%6-2.5)*1.48,0,(1-i//6)*2.45)
    cam_data=bpy.data.cameras.new('AtlasCamera');cam=bpy.data.objects.new('AtlasCamera',cam_data);scene.collection.objects.link(cam)
    cam.location=(.1,-16,6.0);cam.rotation_euler=(Vector((0,0,2.23))-cam.location).to_track_quat('-Z','Y').to_euler();cam_data.type='ORTHO';cam_data.ortho_scale=10.2;scene.camera=cam
    scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.studiolight_rotate_z=.25;scene.display.shading.color_type='VERTEX';scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True;scene.display.shading.cavity_type='WORLD';scene.display.shading.cavity_ridge_factor=.8;scene.display.shading.cavity_valley_factor=.7;scene.display.shading.background_type='WORLD';scene.world.color=(.055,.075,.105);scene.view_settings.view_transform='Standard';scene.view_settings.look='None';scene.view_settings.exposure=.65
    scene.render.resolution_x=1560;scene.render.resolution_y=860;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.filepath=str(out/'references'/'citizen_atlas_preview.png');bpy.ops.render.render(write_still=True)
def turnaround(out,specs):
    clear();scene=bpy.context.scene
    for i,angle in enumerate([0,45,90,135,180]):
        collection=bpy.data.collections.new('view_'+str(angle));scene.collection.children.link(collection)
        rig,_=make_character('farmer',specs['farmer'],collection)
        rig.location=((i-2)*1.6,0,0);rig.rotation_euler.z=math.radians(angle)
    cam_data=bpy.data.cameras.new('TurnaroundCamera');cam=bpy.data.objects.new('TurnaroundCamera',cam_data);scene.collection.objects.link(cam)
    cam.location=(0,-15,3.8);cam.rotation_euler=(Vector((0,0,1.02))-cam.location).to_track_quat('-Z','Y').to_euler();cam_data.type='ORTHO';cam_data.ortho_scale=8.8;scene.camera=cam
    scene.render.resolution_x=1400;scene.render.resolution_y=510;scene.render.filepath=str(out/'references'/'farmer_turnaround.png');bpy.ops.render.render(write_still=True)
def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--only');p.add_argument('--skip-preview',action='store_true')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    out=P(args.output).resolve()
    for d in ('exports-glb','source-blender','references','citizens'): (out/d).mkdir(parents=True,exist_ok=True)
    specs=variants()
    if args.only:specs={k:v for k,v in specs.items() if k in args.only.split(',')}
    manifest=[]
    for name,sp in specs.items():
        manifest.append(export_model(out,name,sp,save_blend=name=='peasant'));print('VERIFIED',name,manifest[-1]['triangles'],flush=True)
    (out/'citizens'/'manifest.json').write_text(json.dumps({'schema':1,'generator':'build_citizens.py','source':'Original procedural models using supplied concept atlas as visual reference; no copied mesh','license':'CC0-1.0','canonical_rig':'rig-preview/addons/sprite_rigs/data/skeletons.json:citizen','canonical_clips':'rig-preview/addons/sprite_rigs/data/clips.json:humans','clip_metadata':{k:{x:v for x,v in c.items() if x!='ch'} for k,c in retarget.SOURCE.items()},'work_aliases':retarget.WORK,'role_presets':ROLES,'palette_presets':PALETTES,'facial_presets':FACES,'models':manifest},indent=2))
    if not args.skip_preview:preview(out,variants());turnaround(out,variants())
if __name__=='__main__':main()
