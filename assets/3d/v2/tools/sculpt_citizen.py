"""Sculpted chibi asset authoring. Blender 4.3+; original geometry, no reference pixels.
The visual benchmark is the owner-supplied Tiny Kingdom atlas. Build high-detail source
before generating standard gameplay LOD. Reuses Sprite Studio's proven mesh/retarget APIs.
"""
import argparse, math, json, sys, pathlib, random, os
from mathutils import Vector, Matrix
from math import sin, cos, pi, sqrt
import bpy
HERE=pathlib.Path(__file__).resolve()
V2=HERE.parents[1]; V1=V2.parent/'source-blender'
sys.path.insert(0,str(V1))
import build_citizens as legacy
import retarget_citizen_rig as old_rig
sys.path.insert(0,str(V2/'rigs'/'humanoid'))
sys.path.insert(0,str(V2/'animations'))
sys.path.insert(0,str(V2/'citizens'/'professions'))
import wardrobe
import hairstyles
P=pathlib.Path
SKIN='ecad72'; HAIR='4d2b1b'; BROWN='70422b'; CREAM='f4e1b9'; LEATHER='6b3a22'; BLUE='333b45'; GOLD='dda334'
def vec(a):return Vector(a)
def mix(a,b,t):return a*(1-t)+b*t
def rgba(h):return legacy.rgb(h)
def scaled_color(h,f):
    return ''.join('%02x'%int(min(255,max(0,int(h[i:i+2],16)*f))) for i in (0,2,4))
class SculptPart(legacy.Part):
    """Manifold lofts and hand-designed taper curves, material and semantic joint data."""
    def sweep(self,centers,radii,bone,col,*,sides=16,kind='matte',flat=1.,roll=0.):
        # Ring plane follows the tangent to keep hair, limbs and tailoring continuously sculpted.
        points=[vec(p) for p in centers];verts=[];faces=[]
        for i,(p,rr) in enumerate(zip(points,radii)):
            tangent=(points[min(i+1,len(points)-1)]-points[max(0,i-1)]).normalized()
            across=vec((1,0,0))
            if abs(tangent.dot(across))>.83:across=vec((0,1,0))
            across=(across-tangent*across.dot(tangent)).normalized();other=tangent.cross(across).normalized()
            across,other=across*cos(roll)+other*sin(roll),other*cos(roll)-across*sin(roll)
            if isinstance(rr,(tuple,list)):ra,rb=rr
            else:ra=rr;rb=rr*flat
            for j in range(sides):
                a=2*pi*j/sides
                verts.append(tuple(p+across*ra*cos(a)+other*rb*sin(a)))
        faces.append(tuple(reversed(range(sides))))
        for i in range(len(points)-1):
            for j in range(sides):
                a=i*sides+j;d=i*sides+(j+1)%sides;faces.append((a,d,d+sides,a+sides))
        faces.append(tuple(range((len(points)-1)*sides,len(points)*sides)))
        start=len(self.v);self.add(verts,faces,bone,col,kind)
        return start,len(verts)
    def curve(self,control,widths,bone,col,*,sides=14,steps=12,flat=.76,kind='matte'):
        ps=[vec(p) for p in control]
        def bez(t):
            return ps[0]*(1-t)**3+ps[1]*3*(1-t)**2*t+ps[2]*3*(1-t)*t*t+ps[3]*t**3
        def radius(t):
            q=t*(len(widths)-1);i=min(int(q),len(widths)-2);return mix(widths[i],widths[i+1],q-i)
        return self.sweep([bez(i/steps) for i in range(steps+1)],[radius(i/steps) for i in range(steps+1)],bone,col,sides=sides,flat=flat,kind=kind)
    def loft(self,center,rings,bone,col,*,sides=32,kind='matte',power=.9,shade=0.):
        # Noncircular ring coordinates, elliptical front/back, custom silhouette and material gradient.
        x0,y0,z0=center;verts=[];faces=[]
        for z,rx,ry,cy in rings:
            for j in range(sides):
                a=2*pi*j/sides
                x=math.copysign(abs(cos(a))**power,cos(a));y=math.copysign(abs(sin(a))**power,sin(a))
                verts.append((x0+x*rx,y0+cy+y*ry,z0+z))
        faces.append(tuple(reversed(range(sides))))
        for i in range(len(rings)-1):
            for j in range(sides):
                a=i*sides+j;d=i*sides+(j+1)%sides;faces.append((a,d,d+sides,a+sides))
        faces.append(tuple(range((len(rings)-1)*sides,len(verts))))
        start=len(self.v);self.add(verts,faces,bone,col,kind)
        if shade:
            for i,v in enumerate(verts):
                f=1-shade*(.5+.5*cos(2*pi*(v[2]-z0)))
                self.c[start+i]=rgba(scaled_color(col,f))
    def panel(self,rings,bone,col,*,kind='matte'):
        # Closed front/back tailored panels; row controls are exact sculpted silhouettes.
        verts=[tuple(v) for ring in rings for v in ring];n=len(rings[0]);faces=[tuple(reversed(range(n)))]
        for i in range(len(rings)-1):
            for j in range(n):
                a=i*n+j;d=i*n+(j+1)%n;faces.append((a,d,d+n,a+n))
        faces.append(tuple(range((len(rings)-1)*n,len(verts))))
        self.add(verts,faces,bone,col,kind)
    def mesh(self,name,rig,collection):
        ob=super().mesh(name,rig,collection)
        if not ob:return ob
        # Actual normalized blend weights around elbow/knee/wrist, preserving sculpted continuity.
        for v in ob.data.vertices:
            if not v.groups:continue
            bone=ob.vertex_groups[v.groups[0].group].name
            x,y,z=v.co
            for side in ['l','r']:
                arm='forearm_'+side
                if bone==arm and .51<z<.62:
                    w=max(0.,min(1.,(.62-z)/.11))
                    if w>.001:
                        ob.vertex_groups[arm].add([v.index],1-w,'REPLACE')
                        g=ob.vertex_groups.get('hand_'+side) or ob.vertex_groups.new(name='hand_'+side)
                        g.add([v.index],w,'REPLACE')
                if bone=='upper_arm_'+side and .72<z<.80:
                    w=max(0.,min(1.,(.80-z)/.08))
                    if w>.001:
                        ob.vertex_groups[bone].add([v.index],1-w,'REPLACE')
                        g=ob.vertex_groups.get(arm) or ob.vertex_groups.new(name=arm)
                        g.add([v.index],w,'REPLACE')
        # Distribute soft joint transitions to the anatomically named auxiliary twist bones.
        def split_weight(v,from_b,to_b,part):
            if part<=1e-4 or to_b not in rig.data.bones:return
            g=ob.vertex_groups.get(from_b)
            if not g:return
            amount=next((grp.weight for grp in v.groups if grp.group==g.index),0.)
            if amount<=1e-5:return
            ng=ob.vertex_groups.get(to_b) or ob.vertex_groups.new(name=to_b)
            g.add([v.index],amount*(1-part),'REPLACE')
            existing=next((grp.weight for grp in v.groups if grp.group==ng.index),0.)
            ng.add([v.index],existing+amount*part,'REPLACE')
        for v in ob.data.vertices:
            x,y,z=v.co
            for side in ('l','r'):
                if .77<z<.91:split_weight(v,'upper_arm_'+side,'upper_arm_twist_'+side,.35*math.sin(pi*(z-.77)/.14))
                if .60<z<.759:split_weight(v,'forearm_'+side,'forearm_twist_'+side,.3*math.sin(pi*(z-.60)/.159))
                if .30<z<.49:split_weight(v,'thigh_'+side,'thigh_twist_'+side,.25*math.sin(pi*(z-.30)/.19))
                if .14<z<.29:split_weight(v,'shin_'+side,'shin_twist_'+side,.25*math.sin(pi*(z-.14)/.15))
                if name=='body' and .47<z<.54 and abs(x)>.37:
                    center=.45 if side=='r' else -.45;idx=min(3,max(0,int((x-center+.09)/.045)))
                    finger=('index','middle','ring','little')[idx]
                    split_weight(v,'hand_'+side,finger+'_base_'+side,.32*max(0.,1-(z-.47)/.07))
                if name=='face' and .225+1.0<z<1.27 and abs(x)>.027:
                    side_n='l' if x<0 else 'r'
                    split_weight(v,'jaw','lip_corner_'+side_n,.45*min(1,abs(x)/.065))
            if name=='hair' and z<1.77:
                split_weight(v,'hair_front','hair_front_tip',.3*max(0,min(1,(1.77-z)/.26)))
                split_weight(v,'hair_back','hair_back_tip',.25*max(0,min(1,(1.77-z)/.45)))
        # Armature weights normalized across all actual deform assignments.
        for v in ob.data.vertices:
            weights=[(g.group,g.weight) for g in v.groups if g.weight>1e-7]
            if weights:
                total=sum(w for _,w in weights)
                for index,w in weights:ob.vertex_groups[index].add([v.index],w/total,'REPLACE')
        # Pack real per-island UV coordinates to permit texture baking and paint edits.
        bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob
        bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(72),island_margin=.012)
        bpy.ops.object.mode_set(mode='OBJECT');ob.select_set(False)
        return ob
def create_rig(collection,name,controls=False):
    try:
        from advanced_rig import build_rig
        layout={}
        for sign,side in [(-1,'l'),(1,'r')]:
            sh=(sign*.238,.012,.925);el=(sign*.367,-.018,.759);wr=(sign*.438,-.058,.597);palm=(sign*.455,-.086,.503)
            layout.update({'clavicle_'+side:((0,.008,1.0),sh),'upper_arm_'+side:(sh,el),'forearm_'+side:(el,wr),'hand_'+side:(wr,palm),
            'eye_'+side:((sign*.173,-.341,1.424),(sign*.173,-.341,1.54)),
            'brow_'+side:((sign*.173,-.355,1.60),(sign*.173,-.355,1.65)),
            'thumb_'+side:((sign*.41,-.105,.59),(sign*.382,-.134,.521)),
            'fingers_'+side:((sign*.45,-.075,.55),(sign*.45,-.085,.49))})
        layout.update({'jaw':((0,-.25,1.247),(0,-.25,1.31)),
                       'tool':((.438,-.058,.597),(.438,-.058,.735)),
                       'offhand':((-.438,-.058,.597),(-.438,-.058,.735))})
        return build_rig(name,collection,proportions={'width':1.0,'height':1.0,'layout':layout},controls=controls)
    except ImportError:
        # Preview during artist iteration only; final library uses the advanced rig.
        arm=bpy.data.armatures.new(name+'_skeleton');rig=bpy.data.objects.new(name+'_rig',arm);collection.objects.link(rig)
        bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
        layout=old_rig.bone_layout(1.0);bones={}
        for n,parent in old_rig.HIERARCHY:
            b=arm.edit_bones.new(n);b.head,b.tail=layout[n];bones[n]=b
            if parent:b.parent=bones[parent]
        bpy.ops.object.mode_set(mode='OBJECT');rig.select_set(False)
        return rig
def hair_cap(p, hair):
    # Organic scalp cap, varying hairline: high forehead, lower at temple and nape.
    sides=40;rings=16;verts=[(0,.02,1.92)];faces=[]
    for i in range(1,rings+1):
        for j in range(sides):
            a=2*pi*j/sides;front=max(0,-sin(a));back=max(0,sin(a))
            max_theta=1.58-.46*front+.52*back+.055*sin(5*a)
            t=max_theta*i/rings
            verts.append((.508*sin(t)*cos(a),.395*sin(t)*sin(a)+.035,1.465+.466*cos(t)))
    for j in range(sides):faces.append((0,1+j,1+(j+1)%sides))
    for k in range(rings-1):
        for j in range(sides):
            a=1+k*sides+j;d=1+k*sides+(j+1)%sides;faces.append((a,a+sides,d+sides,d))
    faces.append(tuple(reversed(range(1+(rings-1)*sides,1+rings*sides))))
    p.add(verts,faces,'hair_back',hair)
def peasant_parts(spec):
    skin=spec.get('skin_color',SKIN);hair=spec.get('hair_color',HAIR);outf=spec.get('outfit_color',BROWN);cream=spec.get('shirt_color',CREAM);style=spec.get('hairstyle','swept');pants=spec.get('pants_color',BLUE)
    parts={x:SculptPart() for x in ('body','face','hair','shirt','vest','belt','pants','boots','skirt','outfit','headwear','gear')}
    body,face,hp=parts['body'],parts['face'],parts['hair'];clothes=parts['skirt']
    # Sculpted broad cheeks, rounded jaw and crown, flattened front plane (not a sphere).
    head_rings=[
        (.985,.05,.055,.012),(1.00,.20,.18,-.006),(1.045,.335,.253,-.03),
        (1.112,.425,.31,-.025),(1.19,.473,.345,-.016),(1.32,.493,.365,0),
        (1.45,.49,.358,.012),(1.58,.462,.337,.026),(1.70,.398,.294,.03),
        (1.79,.31,.238,.03),(1.855,.175,.143,.02),(1.88,.04,.038,.02)]
    body.loft((0,0,0),head_rings,'head',skin,sides=48,power=.90)
    # Gentle neck collar, round ears with a single recessed inner accent seam.
    body.loft((0,0,0),[(.94,.12,.13,0),(1.03,.135,.13,0),(1.12,.12,.12,0)],'neck',skin,sides=20)
    for side,s in [('l',-1),('r',1)]:
        body.ell((s*.458,-.015,1.295),(.102,.079,.126),'head',skin,seg=18,rings=12,power=.88)
        face.ell((s*.485,-.069,1.29),(.048,.020,.069),'head','e59767',seg=14,rings=8)
        # Expressive oval eyes integrated into cheek plane, subtle catchlights, curving brows.
        eye_x=s*.173
        face.ell((eye_x,-.341,1.424),(.100 if spec.get('undead') else .073,.035 if spec.get('undead') else .031,.120 if spec.get('undead') else .116),'eye_'+side,'26262b' if spec.get('undead') else '2a1c19','gloss',22,14,power=.91)
        if not spec.get('undead'):face.ell((eye_x-.018,-.368,1.472),(.018,.006,.033),'eye_'+side,'fff0cf','gloss',12,8)
        # slight asymmetric hair/brow to avoid generic symmetrical toy
        face.curve([(eye_x-.073,-.337,1.585),(eye_x-.03,-.365,1.620),(eye_x+.045,-.363,1.614),(eye_x+.075,-.334,1.584)], [.006,.029,.029,.006], 'brow_'+side,'593323',sides=12,flat=.53)
    # Tiny soft sculpted nose, smile curve, no button-nose blobs or artificial blush dots.
    if spec.get('undead'):
        face.curve([(-.038,-.362,1.32),(-.012,-.372,1.40),(.012,-.372,1.40),(.038,-.362,1.32)],[.027,.023,.023,.027],'head','222329',sides=12,flat=.45)
        face.ell((0,-.352,1.181),(.126,.021,.048),'jaw','4c4847',seg=20,rings=10,power=.7)
        for j in range(-3,4):
            face.ell((j*.033,-.378,1.184),(.015,.010,.037),'jaw','e9e4cc',seg=10,rings=6,power=.42)
    else:face.ell((0,-.362,1.318),(.046,.027,.041),'head',skin,seg=16,rings=10)
    if not spec.get('undead'):face.curve([(-.057,-.350,1.247),(-.023,-.372,1.235),(.027,-.372,1.234),(.061,-.350,1.250)],[.003,.006,.006,.003],'jaw','a45c3b',sides=8,flat=.8)
    # Sculpted asymmetric layered hair with tapered broad locks and directional flow.
    custom_hair=style in ('bun','braids','curly','elder','royal')
    if style!='bald' and not custom_hair:hair_cap(hp,hair)
    strands=[
      ([(.05,.13,1.90),(-.09,-.11,2.04),(-.34,-.26,1.90),(-.52,-.22,1.73)],[.06,.14,.125,.072,.005],1.06),
      ([(.24,.12,1.86),(.10,-.12,2.02),(-.12,-.36,1.91),(-.26,-.43,1.56)],[.06,.16,.145,.085,.004],1.10),
      ([(.36,.08,1.79),(.29,-.12,1.96),(.13,-.33,1.90),(.035,-.43,1.59)],[.055,.15,.13,.075,.004],1.04),
      ([(.39,.14,1.72),(.43,-.10,1.89),(.38,-.29,1.80),(.29,-.38,1.53)],[.045,.115,.115,.065,.003],.98),
      ([(-.15,.18,1.89),(-.38,.05,2.00),(-.55,-.02,1.84),(-.58,-.10,1.64)],[.04,.115,.105,.06,.004],.95),
      ([(-.32,.13,1.75),(-.48,.06,1.79),(-.52,-.11,1.59),(-.45,-.14,1.39)],[.042,.103,.09,.058,.004],.99),
      ([(.30,.18,1.79),(.48,.14,1.80),(.54,.05,1.57),(.47,-.04,1.38)],[.04,.115,.10,.058,.004],.92),
      ([(.13,.17,1.87),(.34,.38,1.86),(.23,.43,1.63),(.05,.40,1.53)],[.05,.12,.13,.04,.004],.94),
      ([(-.12,.19,1.88),(-.35,.39,1.82),(-.31,.44,1.59),(-.18,.37,1.42)],[.05,.12,.12,.06,.004],.96),
      ([(.03,.25,1.84),(-.11,.41,1.80),(-.06,.44,1.48),(.08,.35,1.29)],[.05,.115,.11,.06,.004],.92),
    ]
    for i,(c,w,f) in enumerate(strands):
        if style=='bald' or custom_hair:continue
        if style in ('short','compact'):
            # Trim top volume to fit caps; keep a recognizable fringe.
            c=[(x*.93,y*.92,1.57+(z-1.57)*.68) for x,y,z in c];w=[x*.76 for x in w]
            if i in (0,4,7,8,9):continue
        if style=='side_part':
            c=[(x*.88+.055,y,1.6+(z-1.6)*.83) for x,y,z in c]
        hp.curve(c,w,'hair_front' if i<5 else 'hair_back',scaled_color(hair,f),sides=20,steps=18,flat=.70)
    if custom_hair:hairstyles.apply_hairstyle(style,hp,spec,hair)
    if style=='long':
        for side,s in [('l',-1),('r',1)]:
            for j in range(3):
                hp.curve([(s*(.27+.05*j),.19,1.81),(s*(.46+.028*j),.22,1.55),(s*(.35+.04*j),.27,1.18),(s*(.27+.045*j),.12,1.03-.04*j)],
                         [.05,.12,.135,.08,.007],'hair_back',scaled_color(hair,.95+.035*j),sides=16,steps=15,flat=.85)
    if spec.get('beard'):
        bc=spec.get('beard_color',hair)
        hairstyles.apply_beard(spec.get('beard_style','full'),hp,spec,bc)
    if spec.get('gender')=='female':
        # Separate softly flared skirt with contrasting hem, adjustable via body-shape morphs.
        clothes.loft((0,0,0),[(.16,.38,.241,.0),(.195,.385,.235,0),(.30,.344,.221,0),(.43,.29,.207,0),(.53,.251,.189,0)],'skirt_front',spec.get('skirt_color',outf),sides=40,power=.90)
        clothes.loft((0,0,0),[(.155,.375,.240,0),(.171,.386,.244,0),(.195,.386,.238,0)],'skirt_front','e4c797',sides=40,power=.9)
    # Rounded tailored base tunic, fitted dark vest, separate belt and trouser shapes.
    clothes=parts['shirt']
    clothes.loft((0,0,0),[(.475,.245,.168,.012),(.50,.277,.19,0),(.61,.294,.195,0),(.74,.304,.198,.005),(.84,.282,.19,0),(.92,.246,.16,0),(.975,.15,.13,0)],'chest',cream,sides=32,power=.83)
    # Vest front is a custom-shaped split open neckline. Separate left/right piece, thick rounded edges.
    clothes=parts['vest']
    for side,s in [('l',-1),('r',1)]:
        # Hand-shaped vest sides from shoulders to waist; 8-point gently rounded cross sections.
        rows=[]
        for z,outer,inner,depth in [(.50,.255,.018,-.198),(.55,.285,.015,-.216),(.69,.30,.022,-.224),(.80,.285,.066,-.209),(.88,.247,.103,-.177),(.945,.195,.122,-.143)]:
            rows.append([(s*inner,depth-.010,z),(s*(inner*.8+outer*.2),depth-.018,z),(s*(outer*.75+inner*.25),depth-.013,z),(s*outer,depth+.037,z),(s*(outer+.012),.018,z),(s*outer,.143,z),(s*inner,.157,z),(s*inner,depth+.055,z)])
        if s<0:rows=[list(reversed(row)) for row in rows]
        clothes.panel(rows,'chest',outf)
        # Rounded stitched binding around lapel; a continuous softly beveled seam with color separation.
        clothes.curve([(s*.12,-.15,.95),(s*.12,-.21,.85),(s*.022,-.24,.71),(s*.018,-.222,.54)],[.013,.014,.013,.008],'chest','93603d',sides=10,flat=.70)
        clothes.curve([(s*.19,.12,.94),(s*.30,.09,.83),(s*.29,.04,.70),(s*.28,.035,.53)],[.009,.009,.009,.005],'chest','56351f',sides=8,flat=.75)
        # small functional rivets near edge, not major buttons.
        for z in (.59,.71):
            clothes.ell((s*.065,-.235,z),(.018,.012,.018),'chest',GOLD,'metal',10,6)
    clothes=parts['vest']
    # Back vest panel follows the rounded torso while leaving collar and sleeves exposed.
    rows=[]
    for z,rx,back in [(.50,.25,.183),(.57,.285,.204),(.70,.303,.213),(.82,.282,.204),(.91,.239,.178),(.955,.15,.133)]:
        rows.append([(-rx,.025,z),(-rx*.92,back*.55,z),(-rx*.55,back*.91,z),(0,back,z),(rx*.55,back*.91,z),(rx*.92,back*.55,z),(rx,.025,z),(rx*.8,.00,z),(-rx*.8,.00,z)])
    clothes.panel(rows,'chest',outf)
    clothes.curve([(0,.135,.95),(0,.195,.83),(0,.223,.69),(0,.203,.53)],[.006,.007,.008,.005],'chest','925f3a',sides=8,flat=.75)
    clothes=parts['belt']
    clothes.loft((0,0,0),[(.47,.246,.175,0),(.493,.28,.195,0),(.56,.285,.198,0),(.58,.272,.19,0)],'pelvis',LEATHER,sides=32,power=.83)
    # Rectangular gold buckle built from four rounded metallic bars; inset leather and tongue.
    def rbox(part,c,size,b,col,kind='matte'):
        part.ell(c,size,b,col,kind,seg=16,rings=10,power=.34)
    rbox(clothes,(0,-.222,.527),(.087,.029,.062),'pelvis',GOLD,'metal')
    rbox(clothes,(0,-.247,.527),(.054,.008,.034),'pelvis','54311e')
    rbox(clothes,(.007,-.258,.527),(.009,.009,.032),'pelvis',GOLD,'metal')
    # Clothes and hands are contiguous rounded character shapes rather than exposed ball joints.
    for side,s in [('l',-1),('r',1)]:
        up='upper_arm_'+side; fore='forearm_'+side; hand='hand_'+side
        clothes=parts['shirt']
        clothes.sweep([(s*.198,.014,.932),(s*.238,.012,.925),(s*.280,.006,.906),(s*.318,.003,.868),(s*.348,-.004,.808),(s*.363,-.01,.758)],[(.044,.049),(.102,.106),(.136,.137),(.143,.134),(.124,.115),(.097,.096)],up,cream,sides=22)
        clothes.sweep([(s*.354,-.005,.788),(s*.361,-.01,.767),(s*.37,-.018,.738)],[(.107,.107),(.113,.109),(.092,.092)],up,'e5c798',sides=20)
        # Skin continuously follows upper to lower arm then palm, tapering thumb side.
        body.sweep([(s*.367,-.018,.759),(s*.395,-.030,.703),(s*.42,-.047,.645),(s*.438,-.058,.597),(s*.448,-.072,.548),(s*.455,-.086,.503),(s*.443,-.086,.468)],[(.086,.083),(.103,.097),(.104,.092),(.10,.087),(.114,.085),(.100,.077),(.038,.04)],fore,skin,sides=22)
        body.curve([(s*.412,-.10,.592),(s*.368,-.117,.562),(s*.382,-.134,.521),(s*.415,-.13,.509)],[.029,.048,.045,.018],'thumb_'+side,skin,sides=14,flat=.85)
        # Compact fabric trousers, thick boot top cuff and rounded toe.
        cl='thigh_'+side;sh='shin_'+side;foot='foot_'+side
        clothes=parts['pants']
        clothes.sweep([(s*.135,0,.50),(s*.16,0,.45),(s*.172,.001,.35),(s*.173,-.005,.29)],[(.12,.128),(.137,.128),(.122,.115),(.095,.094)],cl,pants,sides=22)
        clothes=parts['boots']
        clothes.sweep([(s*.17,0,.33),(s*.17,-.005,.29),(s*.17,-.01,.19)],[(.112,.116),(.117,.105),(.112,.108)],sh,LEATHER,sides=20)
        clothes.loft((s*.17,0,0),[(.26,.117,.118,-.012),(.276,.133,.135,-.012),(.30,.137,.138,-.010),(.325,.126,.126,-.008)],sh,'815031',sides=22)
        # Rounded sculpt boot geometry: toe extended toward front with thick sewn welt.
        clothes.loft((s*.17,0,0),[(.025,.117,.178,-.064),(.045,.149,.213,-.074),(.069,.159,.228,-.077),(.123,.157,.223,-.078),(.177,.137,.187,-.061),(.217,.112,.136,-.017),(.24,.103,.117,-.008)],foot,LEATHER,sides=28,power=.72)
        clothes.loft((s*.17,0,0),[(.015,.119,.18,-.065),(.028,.151,.218,-.073),(.052,.158,.226,-.077),(.065,.154,.22,-.077)],foot,'3c291f',sides=28,power=.72)
        clothes.curve([(s*.11,-.255,.10),(s*.14,-.286,.125),(s*.20,-.283,.124),(s*.24,-.248,.10)],[.004,.005,.005,.003],foot,'a36a43',sides=7,flat=.8)
    return parts
def add_morphs(ob):
    mesh=ob.data
    if not mesh.vertices:return
    ob.shape_key_add(name='Basis',from_mix=False)
    def morph(name,fn):
        key=ob.shape_key_add(name=name,from_mix=False)
        for i,v in enumerate(mesh.vertices):key.data[i].co=fn(v.co.copy(),v)
    if ob.name in ('body','shirt','vest','belt','pants','boots','skirt','outfit','headwear','gear'):
        # Same bind offsets: torso volume changes continuously; sleeves and tools stay at joint anchors.
        for name,f in [('Body_Slim',-.105),('Body_Stocky',.10),('Body_Heavy',.19)]:
            def transform(p,v,f=f):
                z=p.z;central=max(0.,1.-abs(p.x)/.40)
                if .43<=z<=1.02:
                    w=(math.sin(pi*(z-.43)/.59))**.7*central
                    p.x*=1+f*w;p.y*=1+f*w*.8
                return p
            morph(name,transform)
    if ob.name=='face':
        def eye(v):
            return any(ob.vertex_groups[g.group].name.startswith('eye_') and g.weight>.25 for g in v.groups)
        def mouth(v):
            return any(ob.vertex_groups[g.group].name in ('jaw','lip_lower','lip_upper','lip_corner_l','lip_corner_r') and g.weight>.25 for g in v.groups)
        def smile(p,v):
            if mouth(v):p.z+=.034*(abs(p.x)/.062)**.7;p.y-=.004
            return p
        def sad(p,v):
            if mouth(v):p.z-=.029*(abs(p.x)/.062)**.7
            return p
        def wink(p,v):
            if eye(v) and p.x>0:p.z=1.424+(p.z-1.424)*.11
            return p
        def surprise(p,v):
            if eye(v):p.z=1.424+(p.z-1.424)*1.13
            return p
        for n,fn in [('Smile',smile),('Frown',sad),('Wink',wink),('Surprised',surprise)]:morph(n,fn)
    if len(ob.data.shape_keys.key_blocks)==1:
        ob.shape_key_clear()
def role_spec(role,custom=None):
    st=wardrobe.role_style(role)
    spec={'outfit_color':st['palette'],'shirt_color':st['shirt'],'hairstyle':st['hairstyle'],
          'head_center':(0,.012,1.43),'head_radii':(.493,.365,.465),
          'chest_center':(0,0,.76),'chest_radii':(.30,.20,.25),'hand_right':(.438,-.058,.597),'hand_left':(-.438,-.058,.597)}
    if role in ('queen','healer','tailor','innkeeper'):spec.update(gender='female',hairstyle='long' if st['hat']=='none' else 'short',hair_color='8f482b')
    if role in ('king','blacksmith','miner','lumberjack','noble'):spec.update(beard=True,beard_style=hairstyles.ROLE_BEARD.get(role,'full'),beard_color='c5c2b9' if role=='miner' else '5f3521')
    if role in ('guard','knight','undead'):spec.update(hairstyle='bald')
    if role=='undead':spec.update(skin_color='d4cfc0',hair_color='373a40',undead=True)
    if st['hat'] in ('straw','ranch','cap','miner','hardhat','beanie','chef','healer','wizard','alchemist','hood','bard'):spec['hairstyle']='compact' if role not in ('archer','mage') else 'short'
    if role=='peasant':spec.update(outfit_color=BROWN,shirt_color=CREAM,hairstyle='swept')
    if custom:spec.update(custom)
    return spec

PRESETS={
'female':{'gender':'female','hairstyle':'long','hair_color':'914c32','skin_color':'f2b67b'},
'teen':{'hairstyle':'side_part','hair_color':'5b3427','skin_color':'e7a06f','scale':.90},
'child':{'hairstyle':'curly','hair_color':'8c4d2a','skin_color':'edb179','scale':.74},
'elder':{'hairstyle':'elder','hair_color':'c9c6bd','beard':True,'beard_style':'elder','beard_color':'d7d4ca','skin_color':'dda77e','scale':.96},
'slim':{'body_morph':'Body_Slim'},'stocky':{'body_morph':'Body_Stocky'},'heavy':{'body_morph':'Body_Heavy'},
}
def apply_preset(rig,objs,spec):
    if spec.get('scale'):rig.scale=(spec['scale'],)*3
    morph=spec.get('body_morph')
    if morph:
        for ob in objs:
            if ob.data.shape_keys and morph in ob.data.shape_keys.key_blocks:ob.data.shape_keys.key_blocks[morph].value=1.0
def texture_materials(out):
    # Subtle original tiled roughness texture, exported via PBR roughness. Vertex palette remains editable.
    import numpy as np
    texdir=out/'textures';texdir.mkdir(parents=True,exist_ok=True)
    rng=np.random.default_rng(12344);n=256
    y,x=np.mgrid[0:n,0:n]
    weave=.64+.035*np.sin(x*2*pi/7)*np.sin(y*2*pi/7)+rng.normal(0,.028,(n,n))
    weave=np.clip(weave,0,1).astype('float32');rgba=np.stack([weave,weave,weave,np.ones_like(weave)],axis=-1)
    img=bpy.data.images.new('clay_fabric_micro_roughness',width=n,height=n);img.colorspace_settings.name='Non-Color';img.pixels.foreach_set(rgba.ravel());img.filepath_raw=str(texdir/'clay_fabric_micro_roughness.png');img.file_format='PNG';img.save();img.pack()
    mat=legacy.MATS.get('matte')
    if mat:
        nodes=mat.node_tree.nodes;tex=nodes.new('ShaderNodeTexImage');tex.image=img;tex.label='Original subtle material roughness';mat.node_tree.links.new(tex.outputs['Color'],nodes.get('Principled BSDF').inputs['Roughness'])
    # Warm visible figurine finish; a skin tint is part of the actual editable geometry color.
    for mat in legacy.MATS.values():
        bs=mat.node_tree.nodes.get('Principled BSDF')
        if 'Specular IOR Level' in bs.inputs:bs.inputs['Specular IOR Level'].default_value=.37
        if mat.name.endswith('gloss'):bs.inputs['Roughness'].default_value=.26
def render(out,rig,camera_angle=30,basename='peasant_sculpt'):
    scene=bpy.context.scene
    # Studio lighting designed to match the warm miniature reference; actual model render.
    def area(n,pos,power,col,size,target=(0,0,1)):
        d=bpy.data.lights.new(n,'AREA');d.energy=power;d.color=col;d.shape='DISK';d.size=size
        o=bpy.data.objects.new(n,d);scene.collection.objects.link(o);o.location=pos;o.rotation_euler=(vec(target)-o.location).to_track_quat('-Z','Y').to_euler()
    area('Warm soft key',(-3.2,-4.3,5.3),520,(1,.84,.68),4)
    area('Neutral portrait fill',(3.3,-2.5,3.5),240,(.82,.89,1),3)
    area('Warm sculptural rim',(1.8,3.1,4.1),700,(1,.78,.53),3)
    scene.world.color=(.15,.15,.15);scene.world.use_nodes=True;bg=scene.world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.17,.20,.25,1);bg.inputs['Strength'].default_value=.34
    # Shadow-catching studio plinth/background.
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,0));floor=bpy.context.object;floor.name='Preview only floor'
    mat=bpy.data.materials.new('Backdrop');mat.diffuse_color=(.038,.045,.065,1);mat.use_nodes=True;mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.033,.043,.065,1);mat.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.76;floor.data.materials.append(mat)
    d=bpy.data.cameras.new('Sculpt render camera');cam=bpy.data.objects.new('Sculpt render camera',d);scene.collection.objects.link(cam);a=math.radians(camera_angle);cam.location=(4.7*sin(a),-4.7*cos(a),2.72);cam.rotation_euler=(vec((0,0,1.01))-cam.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=2.53;scene.camera=cam
    scene.render.engine=os.environ.get('CITIZEN_RENDER_ENGINE','CYCLES')
    if scene.render.engine=='CYCLES':
        scene.cycles.device='CPU';scene.cycles.samples=int(os.environ.get('CITIZEN_SAMPLES','40'));scene.cycles.use_denoising=False
    elif scene.render.engine=='BLENDER_WORKBENCH':
        scene.display.shading.light='STUDIO';scene.display.shading.color_type='VERTEX';scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True;scene.display.shading.cavity_type='WORLD'
    scene.render.resolution_x=720;scene.render.resolution_y=720;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast';scene.view_settings.exposure=.3
    scene.render.filepath=str(out/'previews'/f'{basename}.png');bpy.ops.render.render(write_still=True)
def run(out,export=False,angle=25,role='peasant',spec=None,skip_render=False,clips=None,variant_name=None,authoring=False):
    legacy.clear()
    # Rebuild only the current variant. No accidental accumulated fake-user actions/materials.
    for action in list(bpy.data.actions):bpy.data.actions.remove(action,do_unlink=True)
    for mesh in list(bpy.data.meshes):
        if mesh.users==0:bpy.data.meshes.remove(mesh)
    for arm in list(bpy.data.armatures):
        if arm.users==0:bpy.data.armatures.remove(arm)
    legacy.MATS.clear()
    for material in list(bpy.data.materials):
        if material.users==0:bpy.data.materials.remove(material)
    for image in list(bpy.data.images):
        if image.users==0 and image.type!='RENDER_RESULT':bpy.data.images.remove(image)
    scene=bpy.context.scene;collection=bpy.data.collections.new('Sculpted modular citizen');scene.collection.children.link(collection)
    asset_name=variant_name or role;rig=create_rig(collection,'citizen',controls=False);rig['role']=role
    spec=role_spec(role,spec);parts=peasant_parts(spec);wardrobe.apply_profession(role,parts,spec);objs=[]
    for modname,part in parts.items():
        ob=part.mesh(modname,rig,collection)
        if ob:ob['module']=modname;add_morphs(ob);objs.append(ob)
    apply_preset(rig,objs,spec)
    texture_materials(out)
    tris=sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in objs)
    print('SCULPT_TRIANGLES',tris,'JOINTS',len(rig.data.bones),flush=True)
    for d in ('citizens/base_models','exports/glb','previews'):(out/d).mkdir(parents=True,exist_ok=True)
    if export:
        try:
            import bake
            bake.apply(rig, names=clips if clips is not None else ['idle','walk','run','talk','dig','harvest','attack','sit','sleep'],nla=True)
        except ImportError:old_rig.apply(rig)
        for track in rig.animation_data.nla_tracks:track.mute=True
        scene.frame_set(1);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out/'citizens/base_models'/f'{asset_name}_sculpt.blend'),compress=True)
        bpy.ops.object.select_all(action='DESELECT')
        for ob in [rig]+objs:ob.select_set(True)
        for track in rig.animation_data.nla_tracks:track.mute=False
        bpy.ops.export_scene.gltf(filepath=str(out/'exports/glb'/f'{asset_name}_sculpt.glb'),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='NLA_TRACKS',export_force_sampling=True,export_materials='EXPORT',export_texcoords=True)
        for track in rig.animation_data.nla_tracks:track.mute=True
        scene.frame_set(1)
    if export and authoring:
        from advanced_rig import attach_controls
        attach_controls(rig);bpy.ops.wm.save_as_mainfile(filepath=str(out/'citizens/base_models'/f'{asset_name}_authoring.blend'),compress=True)
    if not skip_render:render(out,rig,angle,basename=asset_name+'_sculpt')
    return rig,objs
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',default=str(V2));parser.add_argument('--export',action='store_true');parser.add_argument('--angle',type=float,default=25);parser.add_argument('--skip-render',action='store_true');parser.add_argument('--role',default='peasant');parser.add_argument('--clips');parser.add_argument('--full-library',action='store_true');parser.add_argument('--authoring',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    clips=None
    if args.full_library:
        import catalog
        clips=list(catalog.clips())+['work','interact','emote']
    elif args.clips:clips=args.clips.split(',')
    run(P(args.output).resolve(),args.export,args.angle,args.role,skip_render=args.skip_render,clips=clips,authoring=args.authoring)
if __name__=='__main__':main()
