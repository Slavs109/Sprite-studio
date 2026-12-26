"""Tiny Kingdom v2: reusable sculpted profession clothing, hats and equipment.

Coordinates: Blender Y-negative is face; default anchors match v1. Supply v2
anchor values in spec for fitting. Modules are all original procedural meshes.
Part accepts add(vertices, faces, bone, hex_color, material_kind), ell(), etc.
"""
from math import sin, cos, pi, sqrt
from mathutils import Vector
from dataclasses import dataclass

GOLD='dba84e'; STEEL='b9c7cb'; IRON='66747c'; SILVER='e7e8df'; LEATHER='704322'
CREAM='f5deb5'; WHITE='fff3dc'; BLACK='33262a'; WOOD='825127'
RED='a52531'; GREEN='47794c'; BROWN='86512c'; PURPLE='6449a0'
ROLE_STYLES = {
    'peasant':     dict(palette='77462a',shirt=CREAM,trim='ae783e',hat='none',gear='none',garment='none',hairstyle='swept'),
    'farmer':      dict(palette='867036',shirt=CREAM,trim='bf9352',hat='straw',gear='pitchfork',garment='overalls',hairstyle='short'),
    'rancher':     dict(palette='845132',shirt='efcfa4',trim='ac784a',hat='ranch',gear='rope',garment='workvest',hairstyle='swept'),
    'fisher':      dict(palette='3a6d9d',shirt='93acc0',trim='bf8a46',hat='cap',gear='fishing_rod',garment='workvest',hairstyle='short'),
    'miner':       dict(palette='70513a',shirt='b08d61',trim='cb8b34',hat='miner',gear='pickaxe',garment='apron',hairstyle='short'),
    'lumberjack':  dict(palette='a83b3a',shirt='b44b42',trim='61442d',hat='beanie',gear='axe',garment='suspenders',hairstyle='short'),
    'builder':     dict(palette='c18b35',shirt='6694af',trim='d6a64b',hat='hardhat',gear='hammer',garment='toolbelt',hairstyle='short'),
    'blacksmith':  dict(palette='59382b',shirt='936442',trim='a47849',hat='none',gear='smith_hammer',garment='smith_apron',hairstyle='swept'),
    'carpenter':   dict(palette='967144',shirt=CREAM,trim='c09260',hat='none',gear='plank',garment='apron',hairstyle='swept'),
    'tailor':      dict(palette='76517e',shirt=CREAM,trim='ae81aa',hat='none',gear='shears',garment='sewing_apron',hairstyle='side_part'),
    'chef':        dict(palette='e6d6bb',shirt=WHITE,trim='7b4836',hat='chef',gear='pan',garment='chef_apron',hairstyle='short'),
    'merchant':    dict(palette='557b93',shirt='dec4a6',trim=GOLD,hat='none',gear='pack',garment='merchant_vest',hairstyle='swept'),
    'innkeeper':   dict(palette='9f503b',shirt='f3dfbd',trim='8d603a',hat='none',gear='mug',garment='apron',hairstyle='side_part'),
    'healer':      dict(palette='edf1df',shirt=WHITE,trim='8ab1ac',hat='healer',gear='medical_bag',garment='healer_apron',hairstyle='side_part'),
    'alchemist':   dict(palette='58784d',shirt='b084cf',trim='cbb178',hat='alchemist',gear='potion',garment='alchemist_robe',hairstyle='swept'),
    'mage':        dict(palette='614696',shirt='9679c5',trim=GOLD,hat='wizard',gear='staff',garment='mage_robe',hairstyle='swept'),
    'scholar':     dict(palette='435f92',shirt='b9c6d0',trim='ceb080',hat='none',gear='book',garment='scholar_robe',hairstyle='side_part'),
    'guard':       dict(palette='566e77',shirt='5e594f',trim=STEEL,hat='guard',gear='spear',garment='guard_armor',hairstyle='short'),
    'knight':      dict(palette='98a5b2',shirt='5d6777',trim=SILVER,hat='knight',gear='sword_shield',garment='knight_armor',hairstyle='short'),
    'archer':      dict(palette='507643',shirt='7b9054',trim='a9a85e',hat='hood',gear='bow',garment='archer_tunic',hairstyle='swept'),
    'bard':        dict(palette='a74446',shirt='d5b78c',trim=GOLD,hat='bard',gear='lute',garment='bard_tunic',hairstyle='swept'),
    'king':        dict(palette='ae2636',shirt=CREAM,trim=GOLD,hat='crown',gear='scepter',garment='royal_cape',hairstyle='royal'),
    'queen':       dict(palette='ba517d',shirt='f4b3c3',trim=GOLD,hat='tiara',gear='none',garment='queen_gown',hairstyle='long'),
    'noble':       dict(palette='815a9d',shirt='e9c9a7',trim=GOLD,hat='noble',gear='scroll',garment='noble_cape',hairstyle='side_part'),
    'undead':      dict(palette='373a45',shirt='636575',trim='a9a89e',hat='undead_hood',gear='lantern',garment='undead_robe',hairstyle='bald'),
}
ROLE_ALIASES={'fisherman':'fisher','lumber_jack':'lumberjack','undead_citizen':'undead'}
PROFESSIONS=tuple(ROLE_STYLES)
def role_style(role):
    return ROLE_STYLES[ROLE_ALIASES.get(role,role)].copy()
def tint(hex_color,factor):
    vals=[max(0,min(255,round(int(hex_color[i:i+2],16)*factor))) for i in (0,2,4)]
    return ''.join(f'{x:02x}' for x in vals)

class Shape:
    """Build a closed, smoothly normalled surface via transformed Part vertices."""
    def __init__(self,part,old=(0,0,0),new=(0,0,0),scale=(1,1,1)):
        self.part=part;self.old=Vector(old);self.new=Vector(new);self.scale=Vector(scale);self.lean=0.
    def p(self,v):
        d=Vector(v)-self.old
        if self.lean:d=Vector((d[0]*cos(self.lean)+d[2]*sin(self.lean),d[1],d[2]*cos(self.lean)-d[0]*sin(self.lean)))
        return tuple(self.new+Vector((d[0]*self.scale[0],d[1]*self.scale[1],d[2]*self.scale[2])))
    def sz(self,s):return tuple(s[i]*self.scale[i] for i in range(3))
    def add(self,v,f,b,c,k='matte'):self.part.add([self.p(p) for p in v],f,b,c,k)
    def ell(self,center,size,b,c,k='matte',seg=16,rings=9,power=1):
        self.part.ell(self.p(center),self.sz(size),b,c,k,seg=seg,rings=rings,power=power)
    def sweep(self,points,radii,b,c,k='matte',seg=12):
        """Continuous swept curved solid with smooth ring topology, no intersecting cylinders.
        Each radius scalar or (normal,binormal). Ends close with n-gon caps.
        """
        pts=[Vector(p) for p in points]; verts=[]
        for i,(p,r) in enumerate(zip(pts,radii)):
            t=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
            # front-back is preferred frame; if tangent parallel to Y use X
            ref=Vector((0,1,0))
            if abs(t.dot(ref))>.96:ref=Vector((1,0,0))
            n=t.cross(ref).normalized(); binorm=t.cross(n).normalized()
            a,d=(r,r) if isinstance(r,(int,float)) else r
            for j in range(seg):
                u=2*pi*j/seg
                verts.append(tuple(p+n*(a*cos(u))+binorm*(d*sin(u))))
        faces=[tuple(reversed(range(seg)))]
        for i in range(len(pts)-1):
            for j in range(seg):
                a=i*seg+j;d=i*seg+(j+1)%seg;faces.append((a,d,d+seg,a+seg))
        faces.append(tuple(range((len(pts)-1)*seg,len(pts)*seg)))
        self.add(verts,faces,b,c,k)
    def pipe(self,pts,r,b,c,k='matte',seg=10):
        self.sweep(pts,[r]*len(pts),b,c,k,seg)
    def revolve(self,center,profile,b,c,k='matte',seg=32,ratio=1.,waves=None):
        """Turned profile with optional non-axisymmetric crown/brim fold callback."""
        verts=[]
        for idx,(z,radius) in enumerate(profile):
            for j in range(seg):
                a=2*pi*j/seg
                dr,dz=waves(idx,a) if waves else (0,0)
                verts.append((center[0]+(radius+dr)*cos(a),center[1]+(radius+dr)*ratio*sin(a),center[2]+z+dz))
        faces=[tuple(reversed(range(seg)))]
        for i in range(len(profile)-1):
            for j in range(seg):
                q=i*seg+j;d=i*seg+(j+1)%seg;faces.append((q,d,d+seg,q+seg))
        faces.append(tuple(range((len(profile)-1)*seg,len(profile)*seg)))
        self.add(verts,faces,b,c,k)
    def plate(self,outline,y,depth,b,c,k='matte',bevel=.1,dome=.02):
        """Rounded bevel/extruded panel with convex face. Outline is (x,z).
        Distinct leather/metal cloth plates maintain profile rather than cubes.
        """
        n=len(outline); mx=sum(p[0] for p in outline)/n; mz=sum(p[1] for p in outline)/n
        rings=[(1.,y+depth*.40), (1.,y-depth*.18), (1-bevel,y-depth*.56), (.43,y-depth*.72-dome)]
        v=[]
        for s,yy in rings:
            for x,z in outline:v.append((mx+(x-mx)*s,yy,mz+(z-mz)*s))
        f=[tuple(reversed(range(n)))]
        for i in range(len(rings)-1):
            for j in range(n):
                a=i*n+j;d=i*n+(j+1)%n;f.append((a,d,d+n,a+n))
        f.append(tuple(range((len(rings)-1)*n,len(rings)*n)))
        self.add(v,f,b,c,k)
    def cloth(self,rows,b,c,k='matte',folds=0.012,cols=15):
        """Tailored drape following row width/depth, scalloped hem and soft folds.
        rows: (z,width,front_y,side_y); creates finite shell with hem thickness.
        """
        v=[]
        for i,(z,w,y,edge) in enumerate(rows):
            for j in range(cols):
                t=j/(cols-1)*2-1
                v.append((t*w, y+(edge-y)*abs(t)**2+folds*cos(t*pi*3+i*.22),z+(abs(t)**2)*.014*sin(i*.8)))
        front_n=len(v);v.extend((x,y+.012,z) for x,y,z in list(v))
        f=[]
        for i in range(len(rows)-1):
            for j in range(cols-1):
                a=i*cols+j;f.append((a,a+1,a+cols+1,a+cols))
                f.append(tuple(front_n+x for x in reversed(f[-1])))
        edges=list(range(cols))+[i*cols+cols-1 for i in range(1,len(rows))]+list(reversed(range((len(rows)-1)*cols,len(rows)*cols-1)))+[i*cols for i in reversed(range(1,len(rows)-1))]
        for a,d in zip(edges,edges[1:]+edges[:1]):f.append((a,d,d+front_n,a+front_n))
        self.add(v,f,b,c,k)
    def ring(self,center,rx,ry,tube,b,c,k='matte',vertical=False,seg=28):
        pts=[]
        for j in range(seg+1):
            a=2*pi*j/seg
            pts.append((center[0]+rx*cos(a),center[1]+(0 if vertical else ry*sin(a)),center[2]+(ry*sin(a) if vertical else 0)))
        self.pipe(pts,tube,b,c,k,8)

def _coords(spec,part,kind):
    if kind=='head':
        nr=spec.get('head_radii',(.388,.317,.394))
        return Shape(part,(0,0,1.43),spec.get('head_center',(0,0,1.43)),tuple(nr[i]/v for i,v in enumerate((.388,.317,.394))))
    if kind=='chest':
        build=float(spec.get('build',1.0))
        nr=spec.get('chest_radii',(.31*build,.225*build,.27))
        return Shape(part,(0,0,.78),spec.get('chest_center',(0,0,.78)),(nr[0]/.31,max(nr[1]/.225,1.10),nr[2]/.27))
    side=-1 if kind=='left' else 1
    build=float(spec.get('build',1.0))
    origin=(side*.45,-.015,.57)
    scale=spec.get('gear_scale',1.0)
    if isinstance(scale,(int,float)):scale=(scale,)*3
    return Shape(part,origin,spec.get('hand_left' if side==-1 else 'hand_right',(side*.45*build,-.015,.57)),scale)

def _hat_brim(g,style):
    color={'straw':'dab56d','ranch':'92572e','bard':'a13d42','noble':'6e4689'}[style]
    brim={'straw':.53,'ranch':.51,'bard':.51,'noble':.49}[style]
    z=1.70
    def wave(i,a):
        amp=.055 if style=='ranch' else .018 if style=='bard' else .008
        return (0,amp*cos(a*2)-.022*sin(a) if style=='ranch' else amp*sin(a+0.4))
    g.revolve((0,0,z),[(-.015,.338),(-.02,brim-.04),(-.006,brim),(.018,brim-.004),(.037,brim-.044),(.04,.345)],'head',color,seg=40,ratio=.88,waves=wave)
    prof=[(.01,.354),(.045,.36),(.11,.345),(.155,.324),(.207,.29),(.236,.235),(.246,.18),(.248,.02)]
    if style=='ranch':prof=[(.03,.345),(.064,.354),(.13,.325),(.2,.316),(.236,.29),(.25,.24),(.244,.17),(.216,.04)]
    if style=='bard':prof=[(.025,.35),(.085,.39),(.16,.373),(.203,.31),(.236,.225),(.237,.03)]
    g.revolve((0,0,z),prof,'head',color,seg=40,ratio=.90,
        waves=(lambda i,a:(.009*cos(a*2),-.026*max(0,1-abs(cos(a)))*min(1,i/3))) if style=='ranch' else None)
    band='96602d' if style=='straw' else '442e2a' if style=='ranch' else GOLD
    g.revolve((0,0,z),[(.051,.357),(.055,.364),(.097,.352),(.101,.348)],'head',band,seg=32,ratio=.903)
    if style=='straw':
        for zz,rr in ((.122,.341),(.155,.325),(.184,.307),(.214,.282)):
            g.ring((0,0,z+zz),rr,rr*.90,.005,'head','b38d49',seg=36)
        # concentric straw stitch on visible brim, softly colored
        for rr in (.42,.47,.505):
            pts=[]
            for j in range(41):
                a=j*2*pi/40;pts.append((rr*cos(a),.88*rr*sin(a),z+.028+wave(3,a)[1]))
            g.pipe(pts,.0035,'head','edc77b',seg=6)
    elif style in ('bard','noble'):
        g.ell((.31,-.06,z+.095),(.045,.035,.052),'head',GOLD,'metal',seg=12,rings=7)
        # A deliberately tapered patterned feather, sweeping upward and sideways.
        g.sweep([(.32,-.03,z+.10),(.40,-.02,z+.20),(.44,.015,z+.32),(.40,.05,z+.44),(.33,.07,z+.48)],
                [(.012,.009),(.055,.024),(.057,.026),(.033,.014),(.004,.003)],'head','efe0ba',seg=12)
        g.pipe([(.32,-.06,z+.10),(.38,-.047,z+.20),(.42,-.012,z+.32),(.39,.03,z+.44),(.33,.065,z+.48)],.006,'head','a78c57',seg=6)

def _base_cap(g,col,style):
    z=1.70
    g.revolve((0,0,z),[(-.016,.344),(.015,.363),(.065,.361),(.123,.345),(.177,.31),(.218,.25),(.24,.16),(.247,.018)],'head',col,seg=36,ratio=.90)
    # curved layered crescent bill, downturned front
    vs=[]
    for layer in (0,1):
        for j in range(17):
            a=-pi+pi*j/16
            for radial in (.30,.37,.45 if style in ('cap','hardhat','miner') else .40):
                t=(radial-.30)/.15
                vs.append((radial*cos(a),radial*sin(a)*1.04,z+.025-.056*t+.015*cos(a*2)+layer*.017))
    n=51; fs=[]
    for j in range(16):
        for k in range(2):
            a=j*3+k; fs.append((a,a+1,a+4,a+3));fs.append(tuple(n+x for x in reversed(fs[-1])))
    edges=[0,1,2]+[j*3+2 for j in range(1,17)]+[49,48]+[j*3 for j in reversed(range(1,16))]
    for a,b in zip(edges,edges[1:]+edges[:1]):fs.append((a,b,b+n,a+n))
    g.add(vs,fs,'head',tint(col,.88))
    if style=='cap':
        for a in [pi/3,pi*2/3,pi+pi/3,pi+2*pi/3]:
            pts=[(.015*cos(a),.014*sin(a),z+.253),(.16*cos(a),.145*sin(a),z+.245),(.26*cos(a),.234*sin(a),z+.211),(.33*cos(a),.297*sin(a),z+.147),(.366*cos(a),.33*sin(a),z+.054)]
            g.pipe(pts,.0045,'head',tint(col,.76),seg=6)
        g.ell((0,0,z+.25),(.032,.031,.018),'head',tint(col,.8),seg=12,rings=6)
    elif style in ('hardhat','miner'):
        for x in (-.12,0,.12):
            rr=sqrt(max(.09,.36**2-x*x))
            pts=[(x,-rr*.89,z+.045),(x,-rr*.70,z+.15),(x,-rr*.34,z+.224),(x,0,z+.249),
                 (x,rr*.34,z+.224),(x,rr*.70,z+.15),(x,rr*.87,z+.044)]
            g.sweep(pts,[(.017,.01),(.024,.018),(.027,.021),(.029,.022),(.027,.021),(.024,.018),(.017,.01)],'head',tint(col,1.08),seg=10)
        if style=='miner':
            g.ell((0,-.325,z+.086),(.10,.062,.104),'head',LEATHER,seg=16,rings=10)
            g.ring((0,-.386,z+.086),.079,.079,.020,'head',GOLD,'metal',vertical=True)
            g.ell((0,-.392,z+.086),(.063,.035,.063),'head','ffe7a1','gloss',seg=20,rings=12)

def _hood(g,col,trim):
    # Spherical hood shell with open face and sculpted hem, open front = -Y.
    center=(0,.022,1.53); v=[]
    # axis angle around +Y back; front opening irregular ellipse; rear pole sphere
    seg=40; rows=11
    for layer in (0,1):
        for i in range(rows):
            t=i/(rows-1)
            for j in range(seg):
                a=2*pi*j/seg
                # Hood wraps sides and brow. Narrow pointed front at upper tip.
                theta=.012+t*(2.228-.08*cos(a)+.08*sin(a))
                rr=.96 if layer else 1.03
                v.append((center[0]+.415*rr*sin(theta)*cos(a),
                          center[1]+.42*rr*cos(theta),
                          center[2]+.47*rr*sin(theta)*sin(a)+.03*(1-t)))
    n=rows*seg;f=[tuple(reversed(range(seg))),tuple(n+j for j in range(seg))]
    for i in range(rows-1):
        for j in range(seg):
            a=i*seg+j;b=i*seg+(j+1)%seg
            f.append((a,b,b+seg,a+seg));f.append(tuple(n+x for x in reversed(f[-1])))
    for j in range(seg):
        a=(rows-1)*seg+j;b=(rows-1)*seg+(j+1)%seg;f.append((a,b,b+n,a+n))
    g.add(v,f,'head',col)
    pts=v[(rows-1)*seg:rows*seg];pts=pts+[pts[0]]
    g.pipe(pts,.031,'head',trim,seg=10)
    # Two soft shoulder folds/collar
    g.revolve((0,.015,1.10),[(-.065,.275),(-.026,.315),(.039,.30),(.070,.225)],'chest',col,seg=28,ratio=.78)

def _helmet(g,knight=True):
    # rounded bascinet shell, side ear flaps and open face; not a full steel sphere.
    z=1.68
    g.revolve((0,.025,z),[(-.075,.375),(-.012,.395),(.069,.383),(.145,.34),(.215,.265),(.266,.17),(.287,.025)],'head',STEEL,'metal',seg=40,ratio=.89)
    for s in (-1,1):
        g.ell((s*.343,.008,1.49),(.09,.19,.245),'head',IRON,'metal',seg=20,rings=12,power=.72)
        g.ell((s*.383,-.012,1.557),(.047,.083,.080),'head',SILVER,'metal',seg=16,rings=9)
        g.ell((s*.424,-.012,1.557),(.022,.045,.043),'head',GOLD,'metal',seg=12,rings=8)
    # Curved visor brow, visible bottom margin + dark slit engravings (actual inset overlays)
    outline=[(-.363,1.626),(-.30,1.74),(-.185,1.812),(0,1.838),(.185,1.812),(.30,1.74),(.363,1.626),(.255,1.596),(0,1.614),(-.255,1.596)]
    g.plate(outline,-.308,.077,'head',SILVER,'metal',bevel=.09,dome=.023)
    for x in (-.21,-.105,0,.105,.21):
        top=1.776-.08*abs(x)/.21
        g.plate([(x-.025,top-.012),(x+.025,top),(x+.021,top-.10),(x-.021,top-.10)],-.403,.008,'head',BLACK,bevel=.10,dome=.0)
    # Upper and lower rim, center ridge
    g.pipe([(-.32,-.351,1.64),(-.2,-.374,1.628),(0,-.38,1.641),(.2,-.374,1.628),(.32,-.351,1.64)],.013,'head',STEEL,'metal')
    g.pipe([(0,-.372,1.84),(0,-.30,1.89),(0,-.18,1.941),(0,.04,1.972)],.017,'head',SILVER,'metal')
    if knight:
        # Sculpted continuous crest: asymmetrically swept layered plume locks, not short cylinders.
        from mathutils import Vector
        layers=[
            ([(-.025,-.070,1.936),(-.015,-.124,2.170),(-.025,.12,2.225),(-.012,.315,1.958)],[.032,.100,.105,.062,.008],1.02),
            ([(.048,-.066,1.943),(.085,-.076,2.154),(.093,.16,2.20),(.084,.298,1.968)],[.029,.085,.090,.055,.006],.93),
            ([(-.074,-.025,1.932),(-.112,.026,2.121),(-.107,.22,2.158),(-.065,.338,1.943)],[.025,.071,.078,.041,.006],.90),
            ([(.012,.021,1.941),(.021,.12,2.105),(.025,.30,2.084),(.018,.358,1.911)],[.023,.071,.073,.039,.005],.84),
        ]
        for c,rs,f in layers:
            ps=[Vector(p) for p in c];pts=[];rad=[]
            for j in range(21):
                t=j/20;pts.append(ps[0]*(1-t)**3+ps[1]*(3*t*(1-t)**2)+ps[2]*(3*t*t*(1-t))+ps[3]*t**3)
                a=t*(len(rs)-1);i=min(int(a),len(rs)-2);r=rs[i]*(1-a+i)+rs[i+1]*(a-i);rad.append((r,r*.79))
            g.sweep(pts,rad,'head',tint('bd2c3a',f),seg=16)
        g.revolve((0,0,1.931),[(-.018,.087),(.027,.077)],'head',GOLD,'metal',seg=20,ratio=.60)

def _crown(g,queen=False):
    z=1.872;radius=.352; seg=48; tips=5 if queen else 8
    # alternating scalloped peaks in a complete thick ring with bevel.
    vv=[]
    for layer in range(4):
        for j in range(seg):
            a=2*pi*j/seg
            crest=(.5+.5*cos(tips*a))**2.9
            height=.055+(.16 if queen else .18)*crest
            r=[radius-.018,radius+.018,radius+.023,radius-.007][layer]
            zh=[-.022,-.015,height,height-.016][layer]
            vv.append((r*cos(a),r*.88*sin(a),z+zh))
    ff=[]
    for i in range(4):
        for j in range(seg):
            a=i*seg+j;b=i*seg+(j+1)%seg;u=((i+1)%4)*seg+j;w=((i+1)%4)*seg+(j+1)%seg
            ff.append((a,b,w,u))
    g.add(vv,ff,'head',GOLD,'metal')
    g.revolve((0,0,z),[(-.047,.33),(-.04,.366),(-.011,.369),(.0,.35)],'head','f3ce6e','metal',seg=36,ratio=.88)
    for i in range(tips):
        a=i*2*pi/tips
        h=.215 if queen else .238
        g.ell((.351*cos(a),.309*sin(a),z+h),(.032,.03,.035),'head','ffdb73','metal',seg=12,rings=7)
    # faceted jewels positioned around outer band
    for j,a in enumerate([-2.72,-2.12,-pi/2,-1.02,-.43]):
        r=.370
        g.ell((r*cos(a),r*.88*sin(a),z+.036),(.034,.028,.041),'head',GOLD,'metal',seg=12,rings=8)
        g.ell((r*cos(a),r*.88*sin(a)-.024,z+.037),(.022,.015,.028),'head',['e64f61','77b7d9','d93b47','80bf6d','cf4759'][j],'gloss',seg=10,rings=6)
    if queen:g.ell((0,-.316,z+.145),(.049,.027,.072),'head','ed507a','gloss',seg=12,rings=8)

def apply_headwear(hat,g,palette=None):
    if hat in ('','none',None):return
    if hat in ('straw','ranch','bard','noble'):_hat_brim(g,hat);return
    if hat in ('cap','hardhat','miner'):
        _base_cap(g,{'cap':'3779b4','hardhat':'f0b831','miner':'9c7136'}[hat],hat);return
    if hat=='beanie':
        z=1.70
        g.revolve((0,0,z),[(-.06,.365),(-.035,.385),(.035,.39),(.11,.37),(.18,.33),(.235,.24),(.262,.13),(.272,.025)],'head','a6333f',seg=36,ratio=.91,waves=lambda i,a:(.009*cos(18*a),.005*sin(3*a)))
        g.revolve((0,0,z),[(-.067,.367),(-.060,.398),(-.006,.402),(.01,.385)],'head','792c33',seg=36,ratio=.92)
        for a in range(0,18):
            th=2*pi*a/18; pts=[(.391*cos(th),.356*sin(th),z-.052),(.396*cos(th),.363*sin(th),z),(.37*cos(th),.339*sin(th),z+.07)]
            g.pipe(pts,.006,'head','bb5050',seg=6)
        return
    if hat=='chef':
        z=1.75
        g.revolve((0,0,z),[(-.08,.31),(-.064,.363),(.039,.367),(.048,.345)],'head','e6d4ba',seg=32,ratio=.86)
        g.revolve((0,0,z),[(.025,.35),(.12,.405),(.205,.393),(.28,.34),(.337,.22),(.35,.028)],'head',WHITE,seg=48,ratio=.93,waves=lambda i,a:(.017*cos(12*a)*sin(pi*min(i,5)/5),.007*cos(6*a)))
        return
    if hat=='healer':
        g.revolve((0,.018,1.69),[(-.046,.355),(.012,.39),(.12,.37),(.185,.30),(.201,.17),(.205,.025)],'head',WHITE,seg=32,ratio=.87)
        g.plate([(-.11,1.65),(-.105,1.83),(.104,1.83),(.11,1.65)],-.302,.032,'head',WHITE,bevel=.14)
        g.plate([(-.022,1.697),(-.022,1.798),(.022,1.798),(.022,1.697)],-.333,.013,'head',RED,bevel=.08)
        g.plate([(-.07,1.725),(-.07,1.767),(.07,1.767),(.07,1.725)],-.336,.013,'head',RED,bevel=.08)
        return
    if hat in ('wizard','alchemist'):
        col='61439d' if hat=='wizard' else '735292';z=1.716
        g.revolve((0,0,z),[(-.018,.335),(-.036,.474),(-.024,.525),(.007,.531),(.034,.483),(.052,.337)],'head',col,seg=40,ratio=.86,waves=lambda i,a:(.013*sin(3*a),.021*cos(a+.4)))
        pts=[(0,.016,z+.016),(0,.025,z+.077),(-.023,.040,z+.18),(-.066,.062,z+.29),(-.135,.044,z+.41),(-.147,.024,z+.46)]
        g.sweep(pts,[(.34,.29),(.32,.275),(.252,.226),(.172,.150),(.074,.071),(.012,.01)],'head',col,seg=36)
        g.revolve((0,.02,z+.039),[(-.016,.335),(.03,.321),(.052,.312)],'head',GOLD if hat=='wizard' else 'cdb377',seg=32,ratio=.89)
        # faceted clasp star / alchemist goggles
        if hat=='wizard':
            star=[]
            for i in range(10):
                a=pi/2+i*pi/5;r=.068 if i%2==0 else .030;star.append((r*cos(a),z+.09+r*sin(a)))
            g.plate(star,-.286,.024,'head','ffdb72','metal')
        else:
            for x in (-.12,.12):
                g.ell((x,-.286,z+.065),(.09,.05,.074),'head',BROWN,seg=14,rings=8)
                g.ring((x,-.337,z+.067),.069,.058,.014,'head',GOLD,'metal',vertical=True)
                g.ell((x,-.341,z+.067),(.055,.018,.047),'head','a4d6db','gloss',seg=14,rings=9)
        return
    if hat in ('hood','undead_hood'):
        _hood(g,'49784b' if hat=='hood' else '383c47','a3b66b' if hat=='hood' else '777c85');return
    if hat in ('guard','knight'):_helmet(g,hat=='knight');return
    if hat in ('crown','tiara'):_crown(g,hat=='tiara');return
    raise ValueError('unknown hat '+hat)

def _apron(g,style,col,trim):
    white=style in ('chef_apron','healer_apron')
    apron=WHITE if white else ('6e432d' if style=='smith_apron' else 'bea473' if style=='sewing_apron' else '94663d')
    light=tint(apron,1.12)
    g.cloth([( .98,.139,-.194,-.163),(.93,.158,-.224,-.194),(.85,.171,-.252,-.206),(.72,.181,-.257,-.210),(.61,.18,-.238,-.205)],'chest',apron,folds=.005)
    g.cloth([(.61,.19,-.235,-.206),(.52,.224,-.243,-.191),(.40,.231,-.232,-.176),(.32,.219,-.211,-.169)],'pelvis',apron,folds=.012)
    g.pipe([(-.14,-.197,.98),(-.159,-.224,.92),(-.18,-.226,.76),(-.181,-.222,.62)],.009,'chest',light,seg=8)
    g.pipe([(.14,-.197,.98),(.159,-.224,.92),(.18,-.226,.76),(.181,-.222,.62)],.009,'chest',light,seg=8)
    g.pipe([(-.214,-.174,.32),(-.13,-.213,.317),(0,-.229,.318),(.13,-.213,.317),(.214,-.174,.32)],.011,'pelvis',light,seg=8)
    for s in (-1,1):
        g.sweep([(s*.145,-.12,1.037),(s*.142,-.171,1.008),(s*.135,-.204,.975),(s*.137,-.231,.91)],[(.024,.012),(.023,.012),(.022,.013),(.021,.012)],'chest',trim,seg=9)
        g.ell((s*.133,-.249,.914),(.026,.014,.028),'chest',GOLD if not white else 'ac9277','metal',seg=12,rings=7)
    g.plate([(-.101,.675),(-.092,.751),(.092,.751),(.10,.675),(.069,.649),(-.07,.649)],-.269,.019,'chest',light,bevel=.12)
    g.pipe([(-.093,-.286,.754),(0,-.289,.754),(.093,-.286,.754)],.005,'chest',trim,seg=7)
    if style=='sewing_apron':
        for x,z,r in [(-.087,.69,.018),(-.04,.69,.016),(.006,.69,.019)]:
            g.ell((x,-.293,z),(.016,.015,.031),'chest',['c95a64','7ca6c4','d4b164'][int((x+.09)*20)%3],seg=10,rings=6)
    if style=='healer_apron':
        g.plate([(-.012,.785),(.012,.785),(.012,.88),(-.012,.88)],-.284,.01,'chest',RED)
        g.plate([(-.051,.82),(.051,.82),(.051,.844),(-.051,.844)],-.286,.01,'chest',RED)

def _suspenders(g,col,trim):
    for s in (-1,1):
        g.sweep([(s*.11,-.185,.60),(s*.14,-.239,.71),(s*.15,-.231,.84),(s*.17,-.18,.99),(s*.17,-.095,1.05),(s*.16,.015,1.045),(s*.15,.157,.98),(s*.11,.184,.71)],
                [(.036,.015)]*8,'chest',trim,seg=10)
        g.ell((s*.115,-.209,.633),(.038,.022,.037),'chest',GOLD,'metal',seg=12,rings=8,power=.65)
        g.ell((s*.155,-.25,.83),(.025,.01,.03),'chest',tint(trim,.65),seg=10,rings=7,power=.75)

def _workvest(g,style,col,trim):
    for s in (-1,1):
        points=[(s*.03,.62),(s*.13,.62),(s*.247,.67),(s*.241,.91),(s*.20,1.005),(s*.115,1.04),(s*.049,.925)]
        # Two lapel panels are tailored onto the chest; no flat rectangles.
        g.plate(points,-.217,.040,'chest',col,bevel=.10,dome=.012)
        g.pipe([(s*.04,-.25,.635),(s*.04,-.258,.78),(s*.07,-.252,.93),(s*.134,-.227,1.008)],.012,'chest',trim,seg=9)
        g.plate([(s*.11,.684),(s*.207,.684),(s*.203,.761),(s*.112,.774)],-.258,.015,'chest',tint(col,1.10))
        g.ell((s*.145,-.278,.75),(.015,.009,.016),'chest',GOLD,'metal',seg=10,rings=6)
    if style=='merchant_vest':
        for z in (.7,.815,.913):
            g.ell((0,-.282,z),(.023,.014,.018),'chest',GOLD,'metal',seg=12,rings=7)
    if style=='toolbelt':
        g.revolve((0,0,.585),[(-.045,.286),(-.039,.31),(.035,.31),(.042,.285)],'pelvis',LEATHER,seg=28,ratio=.76)
        for s in (-1,1):
            x=s*.235
            g.ell((x,-.195,.50),(.08,.057,.10),'pelvis','a77645',seg=16,rings=8,power=.65)
            g.ell((x,-.246,.546),(.058,.027,.040),'pelvis',LEATHER,seg=12,rings=7,power=.6)
            g.ell((x,-.266,.536),(.016,.008,.016),'pelvis',GOLD,'metal',seg=9,rings=6)

def _robe(g,col,trim,style):
    # Cloth radial shape with lower flared hem, nonuniform broad woven folds.
    skirt=style in ('queen_gown','mage_robe','undead_robe','alchemist_robe','scholar_robe')
    bottom=.16 if skirt else .31
    g.revolve((0,0,0),[(bottom,.375),(bottom+.024,.384),(bottom+.09,.36),(.39,.322),(.55,.275),(.602,.264)],'pelvis',col,seg=40,ratio=.74,
              waves=lambda i,a:(.013*cos(9*a)*(1-i/7),.012*cos(9*a)*(1-i/7)))
    g.revolve((0,0,0),[(bottom-.006,.373),(bottom+.007,.389),(bottom+.043,.38),(bottom+.049,.371)],'pelvis',trim,seg=40,ratio=.746,
              waves=lambda i,a:(.013*cos(9*a),.011*cos(9*a)))
    # Crossing collar and outer robe front seam
    for s in (-1,1):
        g.pipe([(s*.185,-.177,1.035),(s*.133,-.214,.953),(s*.053,-.253,.851),(-s*.032,-.261,.748)],.019,'chest',trim,seg=10)
        if style in ('mage_robe','alchemist_robe'):
            g.pipe([(s*.153,-.234,.60),(s*.171,-.263,.44),(s*.208,-.279,.27),(s*.235,-.283,bottom+.047)],.013,'pelvis',trim,seg=9)
    g.ell((0,-.253,.806),(.054,.023,.054),'chest',GOLD,'metal',seg=14,rings=9)
    g.ell((0,-.276,.806),(.033,.019,.033),'chest','9471bc' if 'mage' in style else trim,'gloss',seg=12,rings=7)
    if style=='queen_gown':
        g.cloth([(.59,.06,-.243,-.23),(.49,.105,-.267,-.244),(.29,.205,-.294,-.234),(bottom+.03,.25,-.288,-.211)],'pelvis','ef9fb9',folds=.016)
        for s in (-1,1):
            g.pipe([(s*.045,-.266,.59),(s*.111,-.275,.42),(s*.209,-.289,.24),(s*.251,-.285,bottom+.025)],.012,'pelvis','f7d6c6',seg=9)
            g.ell((s*.205,-.119,.989),(.086,.073,.065),'chest','eaa6bb',seg=16,rings=9)

def _cape(g,col,trim,fur=False,length=.17):
    # Cape as draped posterior shell, naturally visible to sides and rear.
    rows=13;cols=25; v=[]
    for i in range(rows):
        t=i/(rows-1); z=1.035*(1-t)+length*t
        w=.27*(1-t)+.43*t
        for j in range(cols):
            u=j/(cols-1)*2-1
            y=.185+.08*t+.112*(1-u*u)+.025*cos(3*pi*u+.5*t)*t
            v.append((u*w,y,z+.04*t*cos(u*2*pi)))
    n=len(v);v.extend((x,y+.018,z) for x,y,z in list(v));f=[]
    for i in range(rows-1):
        for j in range(cols-1):
            a=i*cols+j;f.append((a,a+1,a+cols+1,a+cols));f.append(tuple(n+x for x in reversed(f[-1])))
    edges=list(range(cols))+[i*cols+cols-1 for i in range(1,rows)]+list(reversed(range((rows-1)*cols,rows*cols-1)))+[i*cols for i in reversed(range(1,rows-1))]
    for a,b in zip(edges,edges[1:]+edges[:1]):f.append((a,b,b+n,a+n))
    g.add(v,f,'cape_upper',col)
    for s in (0,cols-1):
        g.pipe([v[i*cols+s] for i in range(rows)],.014,'cape_upper',trim,seg=9)
    g.pipe(v[(rows-1)*cols:rows*cols],.015,'cape_upper',trim,seg=9)
    if fur:
        g.revolve((0,0,1.047),[(-.052,.303),(-.017,.326),(.033,.277),(.055,.222)],'chest','fff1d6',seg=32,ratio=.80)
        for x in (-.228,-.12,0,.12,.228):
            y=-.202+.052*abs(x)/.228
            g.ell((x,y,1.026),(.014,.017,.024),'chest','675044',seg=10,rings=7)
    for s in (-1,1):
        g.ell((s*.218,-.17,1.011),(.05,.02,.049),'chest',GOLD,'metal',seg=14,rings=7)
    g.pipe([(-.216,-.193,1.008),(-.1,-.232,.968),(0,-.245,.954),(.1,-.232,.968),(.216,-.193,1.008)],.009,'chest',GOLD,'metal',seg=9)

def _armor(g,knight):
    col=STEEL if knight else '819093'
    # Convex sculpted cuirass, shaped throat opening, rolled rims and segmented waist lames
    outline=[(-.263,.994),(-.21,1.039),(-.106,1.011),(0,.96),(.106,1.011),(.21,1.039),(.263,.994),(.28,.9),(.247,.75),(.191,.667),(0,.631),(-.191,.667),(-.247,.75),(-.28,.9)]
    g.plate(outline,-.226,.091,'chest',col,'metal',bevel=.15,dome=.048)
    g.pipe([(-.224,-.28,.99),(-.14,-.3,1.014),(0,-.31,.972),(.14,-.3,1.014),(.224,-.28,.99)],.016,'chest',SILVER,'metal')
    g.pipe([(0,-.32,.968),(0,-.363,.865),(0,-.359,.746),(0,-.313,.67)],.011,'chest',SILVER,'metal')
    for s in (-1,1):
        for i in range(3):
            zz=.685-i*.055
            g.plate([(s*.065,zz+.04),(s*.252,zz+.055),(s*.256,zz-.015),(s*.078,zz-.024)],-.219-i*.005,.054,'pelvis',tint(col,1-i*.06),'metal',bevel=.12)
        # Round overlapping pauldrons. Use the existing upper-arm deform bone.
        bone='upper_arm.'+('L' if s<0 else 'R')
        g.ell((s*.278,-.003,1.00),(.154,.181,.126),bone,col,'metal',seg=20,rings=12,power=.74)
        g.ell((s*.315,-.02,.934),(.13,.159,.081),bone,SILVER,'metal',seg=18,rings=10,power=.78)
    if knight:_cape(g,'ae283e','d59c48',False,.14)
    else:
        g.plate([(-.075,.88),(.075,.88),(.074,.776),(0,.735),(-.074,.776)],-.349,.019,'chest','92703c','metal')
        g.ell((0,-.367,.817),(.033,.012,.036),'chest',GOLD,'metal',seg=10,rings=7)

def apply_garment(style,g,col,trim):
    if style in ('none','',None):return
    if style in ('apron','smith_apron','sewing_apron','chef_apron','healer_apron'):
        _apron(g,style,col,trim);return
    if style=='overalls':
        _suspenders(g,col,'9b723f')
        g.plate([(-.15,.64),(.15,.64),(.16,.865),(.08,.925),(-.08,.925),(-.16,.865)],-.239,.054,'chest','9d743e',bevel=.13,dome=.014)
        g.plate([(-.097,.71),(.097,.71),(.095,.81),(-.095,.81)],-.284,.016,'chest','bb9050')
        return
    if style=='suspenders':
        _suspenders(g,col,'66412f')
        # Visible red/cream woven bands following front; not sharp checkerboard boxes.
        for z in (.745,.84,.928):
            g.pipe([(-.19,-.222,z),(-.09,-.252,z),(0,-.26,z),(.09,-.252,z),(.19,-.222,z)],.005,'chest','7d302d',seg=6)
        return
    if style in ('workvest','merchant_vest','toolbelt'):
        _workvest(g,style,col,trim);return
    if style in ('mage_robe','alchemist_robe','scholar_robe','undead_robe','queen_gown'):
        _robe(g,col,trim,style)
        if style=='queen_gown':_cape(g,'b75180','f7cc9f',False,.21)
        return
    if style in ('archer_tunic','bard_tunic'):
        _robe(g,col,trim,style)
        for s in (-1,1):
            g.pipe([(s*.10,-.23,.65),(s*.145,-.249,.49),(s*.17,-.264,.35)],.013,'pelvis',trim,seg=9)
        if style=='archer_tunic':_cape(g,'497344','a9a35b',False,.39)
        return
    if style in ('royal_cape','noble_cape'):
        _cape(g,col,trim,style=='royal_cape',.14)
        g.plate([(-.091,.96),(-.091,.73),(.091,.73),(.091,.96),(.055,1.0),(-.055,1.0)],-.255,.039,'chest',trim,bevel=.12)
        if style=='royal_cape':
            g.plate([(-.025,.94),(.025,.94),(.025,.81),(-.025,.81)],-.294,.025,'chest',GOLD,'metal')
            g.plate([(-.064,.86),(.064,.86),(.064,.906),(-.064,.906)],-.296,.025,'chest',GOLD,'metal')
        return
    if style=='guard_armor':_armor(g,False);return
    if style=='knight_armor':_armor(g,True);return
    raise ValueError(style)

def _handle(g,top=1.35,col=WOOD,r=.028):
    # Rounded shaped wooden haft held snugly in the attached hand.
    g.sweep([(.45,-.046,.36),(.45,-.046,.39),(.45,-.046,.57),(.45,-.046,.82),(.45,-.046,top-.035),(.45,-.046,top)],
            [r*.75,r,r*1.07,r,r*.90,r*.7],'tool',col,seg=12)
def _head_for_handle(g,outline,y=-.046,depth=.067,col=STEEL):
    g.plate(outline,y,depth,'tool',col,'metal',bevel=.14,dome=.018)

def apply_equipment(gear,g,left,torso):
    if gear in ('none','',None):return
    if gear=='pitchfork':
        _handle(g,1.45)
        g.ell((.45,-.046,1.42),(.055,.043,.07),'tool',IRON,'metal',seg=14,rings=8)
        g.pipe([(.31,-.046,1.56),(.345,-.046,1.48),(.45,-.046,1.44),(.555,-.046,1.48),(.59,-.046,1.56)],.025,'tool',STEEL,'metal',seg=12)
        for x in (.31,.45,.59):
            g.sweep([(x,-.046,1.54 if x!=.45 else 1.46),(x,-.05,1.66),(x,-.045,1.73)],
                    [.022,.017,.005],'tool',STEEL,'metal',seg=11)
        return
    if gear=='rope':
        for j in range(3):
            pts=[(.48+.115*cos(i*2*pi/36),-.075-j*.023,.59+.174*sin(i*2*pi/36)) for i in range(38)]
            g.pipe(pts,.019,'tool','bb8a52',seg=9)
        g.pipe([(.48,-.14,.73),(.52,-.15,.79),(.57,-.16,.69),(.62,-.12,.61),(.59,-.14,.55)],.027,'tool','c59c62')
        return
    if gear=='fishing_rod':
        pts=[(.45,-.046,.39),(.45,-.046,.58),(.47,-.04,.98),(.53,-.038,1.37),(.66,-.032,1.60),(.76,-.018,1.76)]
        g.sweep(pts,[.028,.027,.020,.014,.010,.0045],'tool','9d6233',seg=10)
        g.ell((.507,-.067,.51),(.071,.04,.074),'tool',IRON,'metal',seg=15,rings=9)
        g.ring((.51,-.102,.51),.045,.045,.014,'tool',GOLD,'metal',vertical=True,seg=20)
        # Closed rod eyelets with actual thin line + miniature fish.
        for x,z,r in [(.53,1.37,.020),(.66,1.6,.016),(.76,1.76,.013)]:
            g.ring((x,-.012,z),r,r,.005,'tool',STEEL,'metal',vertical=True,seg=12)
        g.pipe([(.76,-.018,1.76),(.775,-.02,1.45),(.766,-.024,1.20)],.0038,'tool','c6bd9f',seg=6)
        g.ell((.766,-.024,1.12),(.07,.045,.134),'tool','6ca9c6',seg=18,rings=10)
        g.ell((.766,-.065,1.17),(.019,.007,.019),'tool','172e40','gloss',seg=9,rings=6)
        g.plate([(.766,1.01),(.698,.94),(.766,.957),(.834,.94)],-.024,.02,'tool','5088ae')
        return
    if gear=='pickaxe':
        _handle(g,1.245)
        _head_for_handle(g,[(.12,1.16),(.20,1.28),(.38,1.32),(.53,1.31),(.69,1.24),(.78,1.10),(.64,1.18),(.49,1.233),(.37,1.24),(.25,1.215)])
        g.ell((.45,-.045,1.25),(.055,.052,.077),'tool',IRON,'metal',seg=14,rings=8)
        return
    if gear=='axe':
        _handle(g,1.34)
        _head_for_handle(g,[(.40,1.32),(.51,1.35),(.61,1.43),(.70,1.425),(.725,1.335),(.713,1.224),(.663,1.203),(.58,1.25),(.40,1.254)],depth=.075)
        g.pipe([(.699,-.103,1.421),(.715,-.113,1.34),(.705,-.105,1.235)],.010,'tool',SILVER,'metal',seg=9)
        return
    if gear in ('hammer','smith_hammer'):
        _handle(g,1.117,col='85512c',r=.030)
        wide=.14 if gear=='smith_hammer' else .112
        _head_for_handle(g,[(.45-wide,1.058),(.45-wide-.015,1.10),(.45-wide,1.178),(.45+.09,1.178),(.45+wide,1.15),(.45+wide,1.084),(.45+.09,1.058)],
                         depth=.105,col=IRON if gear=='smith_hammer' else STEEL)
        for x in (.45-wide+.012,.45+wide-.012):g.ell((x,-.046,1.118),(.024,.069,.073),'tool',STEEL,'metal',seg=13,rings=8,power=.55)
        return
    if gear=='plank':
        # Several softly beveled planks held with visible grain.
        for i,(x,z) in enumerate([(.46,.79),(.55,.81)]):
            g.plate([(x-.058,z-.25),(x+.052,z-.25),(x+.060,z+.22),(x-.06,z+.25)],-.105-i*.033,.055,'tool','b98248' if i==0 else 'd1a36b',bevel=.08)
            for off in (-.023,.018):
                g.pipe([(x+off,-.141-i*.033,z-.205),(x+off-.008,-.147-i*.033,z-.05),(x+off+.005,-.147-i*.033,z+.10),(x+off,-.141-i*.033,z+.21)],.0038,'tool','926232',seg=6)
        return
    if gear=='shears':
        for s in (-1,1):
            g.ring((.45+s*.055,-.047,.55),.048,.069,.015,'tool',IRON,'metal',vertical=True,seg=20)
            _head_for_handle(g,[(.45+s*.05,.597),(.45+s*.019,.655),(.45-s*.118,.90),(.45-s*.146,.86),(.45-s*.022,.659)],depth=.023)
        g.ell((.45,-.075,.667),(.022,.016,.022),'tool',GOLD,'metal',seg=11,rings=6)
        return
    if gear=='pan':
        # Hollow bowl wall; rounded lip and food detail.
        g.pipe([(.45,-.046,.57),(.52,-.046,.60),(.61,-.042,.632)],.030,'tool',WOOD,seg=13)
        g.revolve((.735,-.042,.64),[(-.07,.072),(-.053,.141),(-.026,.178),(.027,.192),(.044,.183),(.030,.169),(-.020,.142),(-.041,.068)],'tool','51494b','metal',seg=32)
        for x,y,z,w,c in [(.695,-.08,.641,.05,'f2a63a'),(.754,-.03,.645,.047,'d4b75c'),(.792,-.09,.643,.035,'7f9844'),(.75,.025,.647,.042,'cd6335')]:
            g.ell((x,y,z),(w,w*.75,.025),'tool',c,seg=11,rings=7)
        return
    if gear=='pack':
        torso.ell((0,.267,.78),(.226,.132,.30),'chest','ae7b47',seg=20,rings=12,power=.66)
        torso.ell((0,.345,.925),(.247,.094,.124),'chest','81522d',seg=18,rings=10,power=.70)
        torso.ell((0,.37,.675),(.20,.057,.105),'chest','c3975b',seg=15,rings=9,power=.68)
        for s in (-1,1):
            torso.pipe([(s*.16,.335,.93),(s*.16,.376,.81),(s*.15,.382,.62)],.027,'chest',LEATHER,seg=10)
            torso.pipe([(s*.17,.235,.99),(s*.18,.035,1.05),(s*.19,-.14,.99),(s*.18,-.24,.73)],.026,'chest',LEATHER,seg=10)
            torso.ell((s*.15,.399,.73),(.035,.016,.037),'chest',GOLD,'metal',seg=12,rings=7,power=.52)
        return
    if gear=='mug':
        g.revolve((.45,-.085,.64),[(-.087,.075),(-.08,.10),(.098,.111),(.112,.106),(.095,.093),(-.049,.079),(-.063,.048)],'tool','a7773d',seg=28)
        for z in (.577,.72):
            g.revolve((.45,-.085,z),[(-.014,.105),(-.012,.111),(.012,.111),(.015,.105)],'tool','8d9291','metal',seg=24)
        g.pipe([(.542,-.085,.725),(.60,-.085,.725),(.618,-.085,.675),(.60,-.085,.61),(.543,-.085,.599)],.016,'tool',WOOD,seg=11)
        g.ell((.45,-.085,.729),(.088,.088,.024),'tool','f8e0b8',seg=24,rings=8)
        return
    if gear=='medical_bag':
        g.plate([(.335,.485),(.35,.743),(.55,.753),(.58,.72),(.58,.49),(.55,.46),(.37,.46)],-.036,.14,'tool','99613d',bevel=.12,dome=.022)
        g.pipe([(.397,-.035,.731),(.40,-.035,.79),(.52,-.035,.79),(.531,-.035,.731)],.023,'tool',LEATHER)
        g.plate([(.36,.64),(.55,.64),(.55,.72),(.36,.72)],-.13,.026,'tool','bc9563')
        g.plate([(.434,.515),(.465,.515),(.465,.607),(.434,.607)],-.151,.014,'tool',WHITE)
        g.plate([(.404,.545),(.496,.545),(.496,.577),(.404,.577)],-.155,.014,'tool',WHITE)
        return
    if gear=='potion':
        c=(.45,-.05,.67)
        g.revolve(c,[(-.12,.024),(-.105,.073),(-.07,.124),(-.015,.137),(.043,.121),(.091,.062),(.124,.044),(.175,.042),(.185,.052),(.205,.05)],'tool','97d4aa','gloss',seg=28)
        g.revolve((.45,-.05,.67),[(-.09,.06),(-.07,.104),(-.018,.119),(.006,.119),(.013,.102)],'tool','7c69c4','gloss',seg=24)
        g.revolve((.45,-.05,.884),[(-.023,.039),(-.018,.052),(.045,.051),(.055,.044)],'tool','a07143',seg=20)
        return
    if gear in ('staff','scepter'):
        top=1.52 if gear=='staff' else 1.15
        _handle(g,top,col='80573c',r=.027)
        for z in (.53,.61,top-.10):
            g.revolve((.45,-.046,z),[(-.025,.04),(-.019,.049),(.019,.048),(.027,.038)],'tool',GOLD,'metal',seg=20)
        rad=.095 if gear=='staff' else .071
        g.ell((.45,-.045,top+.11),(rad,rad*.84,rad*1.04),'tool','b690ef' if gear=='staff' else 'e24b54','gloss',seg=20,rings=12)
        for s in (-1,1):
            g.sweep([(.45+s*.024,-.046,top-.04),(.45+s*.103,-.046,top+.035),(.45+s*.111,-.046,top+.13),(.45+s*.065,-.046,top+.184)],
                    [.020,.024,.019,.008],'tool',GOLD,'metal',seg=10)
        return
    if gear=='book':
        # Closed embossed tome with bevel covers and layered page block.
        g.plate([(.326,.466),(.565,.466),(.576,.734),(.337,.736)],-.088,.073,'tool','d8c29c',bevel=.05)
        for yy in (-.139,-.035):
            g.plate([(.315,.453),(.578,.453),(.59,.75),(.327,.753)],yy,.028,'tool','6b493d',bevel=.09)
        g.pipe([(.322,-.082,.46),(.322,-.082,.60),(.333,-.082,.746)],.026,'tool','503124',seg=11)
        for zz in (.49,.718):
            g.pipe([(.348,-.158,zz),(.45,-.158,zz),(.565,-.158,zz)],.006,'tool',GOLD,'metal',seg=7)
        g.ell((.45,-.159,.604),(.045,.008,.059),'tool','ad8350','metal',seg=12,rings=8,power=.68)
        return
    if gear=='spear':
        _handle(g,1.57,r=.025)
        _head_for_handle(g,[(.45,1.83),(.518,1.656),(.479,1.61),(.464,1.55),(.436,1.55),(.422,1.61),(.382,1.656)],depth=.04)
        g.pipe([(.45,-.083,1.55),(.45,-.09,1.654),(.45,-.074,1.815)],.009,'tool',SILVER,'metal',seg=8)
        return
    if gear=='sword_shield':
        _handle(g,.72,r=.030,col=LEATHER)
        g.ell((.45,-.047,.38),(.045,.034,.045),'tool',GOLD,'metal',seg=13,rings=8)
        g.pipe([(.33,-.046,.73),(.40,-.046,.704),(.50,-.046,.704),(.57,-.046,.73)],.026,'tool',GOLD,'metal',seg=12)
        _head_for_handle(g,[(.407,.721),(.493,.721),(.507,1.25),(.45,1.40),(.393,1.25)],depth=.048)
        g.pipe([(.45,-.092,.734),(.45,-.097,1.23),(.45,-.077,1.385)],.009,'tool',SILVER,'metal',seg=8)
        s_outline=[(-.65,.88),(-.58,.943),(-.31,.943),(-.25,.88),(-.263,.651),(-.309,.516),(-.45,.435),(-.59,.516),(-.637,.651)]
        left.plate(s_outline,-.136,.075,'offhand',IRON,'metal',bevel=.06,dome=.032)
        center=(-.45,.69)
        ins=[(center[0]+(x-center[0])*.86,center[1]+(z-center[1])*.86) for x,z in s_outline]
        left.plate(ins,-.191,.038,'offhand','b12e3e',bevel=.07,dome=.025)
        left.plate([(-.475,.543),(-.425,.543),(-.425,.846),(-.475,.846)],-.245,.014,'offhand',WHITE,bevel=.04)
        left.plate([(-.563,.714),(-.337,.714),(-.337,.764),(-.563,.764)],-.249,.014,'offhand',WHITE,bevel=.04)
        for x,z in s_outline[::2]:left.ell((x*.94-.027,-.216,.69+(z-.69)*.94),(.014,.008,.014),'offhand',SILVER,'metal',seg=9,rings=6)
        return
    if gear=='bow':
        pts=[(.48,-.045,.355),(.63,-.045,.48),(.64,-.045,.69),(.57,-.045,.94),(.49,-.045,1.20),(.48,-.045,1.39)]
        g.sweep(pts,[.017,.034,.039,.036,.027,.012],'tool','a9733e',seg=12)
        g.pipe([(.48,-.045,.355),(.48,-.045,1.39)],.004,'tool','d3c2a5',seg=6)
        torso.sweep([(.166,.288,.48),(.164,.30,.80),(.161,.32,1.004)],[(.077,.064),(.071,.059),(.09,.066)],'chest','98663b',seg=16)
        for j in range(4):
            x=.121+j*.032; z=1.19+j*.027
            torso.pipe([(x,.32,.69),(x,.32,z)],.008,'chest',WOOD,seg=8)
            torso.plate([(x-.021,z-.10),(x+.021,z-.077),(x+.020,z),(x-.020,z-.03)],.312,.015,'chest','efe1c6')
        return
    if gear=='lute':
        # Sculpted pear-shaped soundbox and curved fingerboard, hole and strings.
        g.ell((.45,-.075,.62),(.146,.088,.20),'tool','a66c35',seg=24,rings=14)
        g.ell((.45,-.137,.626),(.139,.029,.185),'tool','d29a54',seg=24,rings=12,power=.89)
        g.ell((.45,-.17,.666),(.054,.009,.059),'tool','5c3928',seg=20,rings=10)
        g.ring((.45,-.181,.666),.059,.064,.007,'tool',GOLD,vertical=True,seg=24)
        g.sweep([(.45,-.10,.75),(.46,-.10,.92),(.47,-.078,1.095)],[(.034,.024),(.031,.022),(.027,.024)],'tool','6e4329',seg=12)
        g.ell((.47,-.078,1.107),(.049,.029,.065),'tool','805639',seg=14,rings=9,power=.68)
        for x in (.42,.52):g.ell((x,-.078,1.112),(.028,.021,.023),'tool',GOLD,'metal',seg=11,rings=7)
        g.pipe([(.397,-.168,.55),(.504,-.168,.55)],.010,'tool','62422a',seg=9)
        for i in range(4):
            x=.427+i*.012;g.pipe([(x,-.182,.55),(x+.005,-.172,.73),(x+.020,-.131,.929),(x+.020,-.117,1.103)],.003,'tool','f2d9b8',seg=6)
        return
    if gear=='scroll':
        g.sweep([(.33,-.07,.64),(.43,-.065,.644),(.56,-.07,.65)],[.047,.042,.046],'tool','e4c994',seg=16)
        g.ring((.45,-.07,.646),.045,.045,.006,'tool',RED,vertical=True,seg=18)
        g.ell((.45,-.122,.61),(.032,.017,.032),'tool','a33d3c',seg=12,rings=7)
        return
    if gear=='lantern':
        g.revolve((.45,-.073,.49),[(-.08,.084),(-.07,.108),(-.05,.111),(-.04,.09)],'tool',IRON,'metal',seg=24)
        g.ell((.45,-.073,.56),(.077,.077,.101),'tool','d4c188','gloss',seg=18,rings=10)
        for j in range(4):
            a=pi/4+2*pi*j/4;x=.45+.08*cos(a);y=-.073+.08*sin(a)
            g.pipe([(x,y,.44),(x,y,.66)],.012,'tool',IRON,'metal',seg=9)
        g.revolve((.45,-.073,.665),[(-.02,.11),(.004,.115),(.04,.073),(.066,.048),(.071,.016)],'tool',IRON,'metal',seg=24)
        g.pipe([(.405,-.073,.708),(.401,-.073,.779),(.45,-.073,.801),(.499,-.073,.779),(.495,-.073,.708)],.010,'tool',IRON,'metal',seg=10)
        return
    raise ValueError(gear)

def apply_round_glasses(part,spec):
    # Open, removable metallic round frames with arcing bridge, side arms and hinge rivets.
    # Existing eye meshes remain unobscured; no opaque lens quads.
    g=_coords(spec,part,'head')
    col='9d713b';edge='edc681'
    for side in (-1,1):
        x=side*.136
        g.ring((x,-.369,1.425),.093,.112,.013,'head',col,'metal',vertical=True,seg=36)
        # Raised light-catching upper rim segment.
        pts=[(x+.093*cos(pi*j/18),-.380,1.425+.112*sin(pi*j/18)) for j in range(19)]
        g.sweep(pts,[.003+.0045*sin(pi*j/18) for j in range(19)],'head',edge,'metal',seg=8)
        g.ell((x+side*.095,-.369,1.438),(.020,.015,.019),'head',GOLD,'metal',seg=12,rings=7)
        g.sweep([(side*.232,-.363,1.444),(side*.282,-.297,1.449),(side*.327,-.193,1.452),(side*.375,-.052,1.449),(side*.377,.001,1.41)],
                [(.015,.013),(.014,.012),(.012,.010),(.010,.009),(.006,.006)],'head',col,'metal',seg=11)
    g.sweep([(-.044,-.370,1.444),(-.027,-.380,1.463),(0,-.382,1.468),(.027,-.380,1.463),(.044,-.370,1.444)],
            [.011,.012,.012,.012,.011],'head',GOLD,'metal',seg=11)
    return part

def apply_profession(role,parts,spec=None):
    """Apply profession overlay. Returns selected configuration. Call once per citizen.

    Base face, body, hair, tunic and pants are provided by caller. Pass anchor
    overrides in spec. Hat/garment/gear may be overridden independently for
    thousands of wardrobe combinations. All props are weighted to existing tool,
    offhand and chest sockets. No separate skeleton or image sprites.
    """
    spec=dict(spec or {})
    role=ROLE_ALIASES.get(role,role)
    opts=role_style(role)
    opts.update({k:spec[k] for k in ('palette','shirt','trim','hat','gear','garment','hairstyle') if k in spec})
    head=_coords(spec,parts['headwear'],'head')
    torso=_coords(spec,parts['outfit'],'chest')
    rg=_coords(spec,parts['gear'],'right'); lg=_coords(spec,parts['gear'],'left')
    rg.lean=spec.get('gear_lean',{'pitchfork':.22,'pickaxe':.18,'axe':.16,'hammer':.13,'smith_hammer':.13,'staff':.17,'spear':.19,'sword_shield':.13,'fishing_rod':.10}.get(opts['gear'],0.))
    apply_headwear(opts['hat'],head,opts['palette'])
    apply_garment(opts['garment'],torso,opts['palette'],opts['trim'])
    apply_equipment(opts['gear'],rg,lg,torso)
    if role=='scholar' or spec.get('glasses')=='round':
        p=parts.setdefault('accessory_face',type(parts['face'])())
        apply_round_glasses(p,spec)
    return opts
