"""Interchangeable sculpted hair and beard shells for the chibi head.
Uses same Part interface and hair_front/hair_back/jaw bones; original geometry.
For hats choose compact or bald to avoid excessive clipping.
"""
from math import sin,cos,pi
from mathutils import Vector
from wardrobe import Shape,tint
HAIRSTYLES=('compact','side_part','long','swept','royal','bun','braids','curly','elder','bald')
BEARDS=('clean','stubble','short','goatee','full','elder','royal')
HAIR_COLORS={'brown':'57321f','dark':'312320','black':'251d22','chestnut':'9b4930','auburn':'7b2e24','blond':'dba04b','gray':'c3c7c8','white':'ece2d5'}

def hair_shape(part,spec):
    center=spec.get('head_center',(0,.012,1.43));rs=spec.get('head_radii',(.493,.365,.465))
    return Shape(part,(0,.012,1.43),center,tuple(rs[i]/r for i,r in enumerate((.493,.365,.465))))

def _curve(g,c,w,b,col,flat=.74):
    ps=[Vector(p) for p in c];steps=17
    out=[];r=[]
    for i in range(steps+1):
        t=i/steps;out.append(ps[0]*(1-t)**3+3*t*(1-t)**2*ps[1]+3*t*t*(1-t)*ps[2]+t**3*ps[3])
        k=t*(len(w)-1);j=min(int(k),len(w)-2);x=w[j]*(1-(k-j))+w[j+1]*(k-j);r.append((x,x*flat))
    g.sweep(out,r,b,col,seg=16)

def _cap(g,color,compact=False,long=False):
    seg=40; rings=14; v=[(0,.022,1.919)]; f=[]
    for i in range(1,rings+1):
        for j in range(seg):
            a=2*pi*j/seg;front=max(0,-sin(a));back=max(0,sin(a));theta=(1.56-.44*front+(.6 if long else .48)*back+.033*sin(5*a))*i/rings
            fac=1 if compact else 1.018
            v.append((.502*fac*sin(theta)*cos(a),.391*fac*sin(theta)*sin(a)+.030,1.465+.463*cos(theta)))
    for j in range(seg):f.append((0,1+j,1+(j+1)%seg))
    for k in range(rings-1):
        for j in range(seg):
            a=1+k*seg+j;d=1+k*seg+(j+1)%seg;f.append((a,a+seg,d+seg,d))
    f.append(tuple(reversed(range(1+(rings-1)*seg,1+rings*seg))))
    g.add(v,f,'hair_back',color)

def apply_hairstyle(style,part,spec=None,color=None):
    """Replace (do not append to) base hair module. No base head modifications."""
    spec=dict(spec or {});color=color or spec.get('hair_color','57321f')
    g=hair_shape(part,spec)
    if style=='bald':return
    if style not in HAIRSTYLES:raise ValueError(style)
    compact=style=='compact'
    _cap(g,color,compact,style in ('long','braids','elder'))
    if compact:
        # Curl exactly at the forehead, no upper peaks: hats sit flush above cap.
        for s in (-1,1):
            _curve(g,[(s*.25,-.17,1.784),(s*.40,-.205,1.77),(s*.49,-.17,1.60),(s*.45,-.102,1.39)],
                   [.014,.062,.07,.040,.004],'hair_front',tint(color,1.08))
        return
    if style in ('side_part','royal','bun','long','braids','elder'):
        # Large side swept, graceful taper and layered cheek contour.
        seq=[
           ([(.18,.08,1.895),(.08,-.15,1.98),(-.23,-.40,1.86),(-.46,-.301,1.51)],[.055,.146,.143,.069,.003],1.11),
           ([(.32,.09,1.82),(.31,-.16,1.93),(.29,-.38,1.78),(.43,-.28,1.52)],[.05,.121,.12,.05,.003],.97),
           ([(-.13,.15,1.88),(-.37,.07,1.955),(-.56,-.03,1.76),(-.52,-.10,1.47)],[.044,.111,.113,.06,.003],.94),
        ]
        for c,r,f in seq:_curve(g,c,r,'hair_front',tint(color,f))
        for s in (-1,1):
            _curve(g,[(s*.32,.13,1.77),(s*.48,.08,1.67),(s*.54,-.045,1.45),(s*.46,-.05,1.27)],
                   [.035,.101,.091,.046,.005],'hair_back',tint(color,.96))
    else:
        for i,(x,d) in enumerate([(-.27,-.23),(-.10,-.27),(.09,-.22),(.28,-.12)]):
            _curve(g,[(x,.13,1.845),(x-.06,-.12,2.035),(x+d,-.30,1.89),(x+d*.6,-.38,1.55+.06*abs(x))],
                   [.045,.137,.127,.068,.004],'hair_front',tint(color,1.09-i*.035))
    if style in ('long','elder','braids'):
        for s in (-1,1):
            for i in range(3):
                x=s*(.26+i*.063)
                _curve(g,[(x,.16,1.77),(s*(.39+i*.049),.29,1.51),(s*(.43+i*.036),.17,1.17),(s*(.23+i*.074),.24,.91+i*.065)],
                       [.064,.109,.116,.081,.004],'hair_back',tint(color,.88+i*.045),flat=.83)
            _curve(g,[(s*.385,-.066,1.60),(s*.51,-.12,1.42),(s*.46,-.15,1.16),(s*.36,-.08,1.003)],
                   [.039,.103,.115,.070,.003],'hair_front',tint(color,1.05))
    if style=='bun':
        g.ell((0,.347,1.465),(.217,.153,.213),'hair_back',color,seg=22,rings=12)
        for j in range(6):
            a=j*pi/3
            pts=[(0,.38,1.465),(.13*cos(a),.477,1.465+.13*sin(a)),(.181*cos(a+.2),.42,1.465+.181*sin(a+.2))]
            g.sweep(pts,[.023,.043,.004],'hair_back',tint(color,1.10),seg=13)
    if style=='braids':
        for s in (-1,1):
            for i in range(12):
                t=i/11;z=1.31-t*.44;x=s*(.46-.095*t)
                for j in range(3):
                    a=2*pi*j/3+i*1.54
                    g.ell((x+.034*cos(a),-.035+.028*sin(a),z),(.049*(1-.4*t),.041*(1-.4*t),.043),'hair_front',tint(color,.94+.045*j),seg=12,rings=8)
            g.ell((s*.365,-.035,.864),(.063,.056,.027),'hair_front','c58e4e',seg=14,rings=7)
    if style=='curly':
        for i in range(12):
            a=2*pi*i/12;x=.39*cos(a);y=.31*sin(a);z=1.77+.09*cos(a*.5)
            _curve(g,[(x*.69,y*.7,1.90),(x*1.3,y*1.3,z+.16),(x*1.34,y*1.34,z-.06),(x*.92,y*.98,z-.135)],[.045,.099,.089,.06,.004],'hair_front' if y<0 else 'hair_back',tint(color,.94+.06*(i%3)))

def apply_beard(style,part,spec=None,color=None):
    spec=dict(spec or {});color=color or spec.get('hair_color','57321f')
    if style=='clean':return
    if style not in BEARDS:raise ValueError(style)
    if style=='elder':color=spec.get('beard_color','dfd8ca')
    g=hair_shape(part,spec)
    if style=='stubble':
        for s in (-1,1):
            for i in range(17):
                t=i/16;x=s*(.065+.24*t);z=1.147+.09*t
                g.ell((x,-.317+.036*t,z),(.009,.008,.01),'jaw',tint(color,.95),seg=8,rings=5)
        return
    length={'elder':.19,'royal':.135,'full':.115,'short':.074,'goatee':.16}.get(style,.1)
    if style=='goatee':
        _curve(g,[(0,-.337,1.19),(0,-.40,1.155),(.015,-.395,1.05),(.0,-.33,1.03)],
               [.04,.095,.069,.029,.004],'jaw',color)
    else:
        # Foundation follows jaw shape: broad, contiguous rounded beard under the chin.
        # It unifies roots of curved overlapping pointed locks instead of exposing individual rods.
        g.ell((0,-.262,1.171),(.263,.118,.146+length*.19),'jaw',tint(color,.87),seg=24,rings=15,power=.89)
        locks=[
          (-.251, -.316, 1.30, -.286, -.397, 1.20, -.222, -.372, 1.091, -.112, -.29,1.075-length*.35, .089,.97),
          (.251, -.316, 1.30, .286, -.397, 1.20, .222, -.372, 1.091, .112, -.29,1.075-length*.35, .089,.95),
          (-.166,-.351,1.247,-.207,-.411,1.155,-.157,-.409,1.074,-.036,-.337,1.025-length*.45,.104,1.05),
          (.166,-.351,1.247,.207,-.411,1.155,.157,-.409,1.074,.036,-.337,1.025-length*.45,.101,.99),
          (-.085,-.370,1.213,-.110,-.448,1.14,-.053,-.435,1.05,.015,-.349,1.026-length*.58,.091,1.1),
          (.079,-.369,1.213,.11,-.442,1.134,.055,-.434,1.048,-.009,-.344,1.020-length*.57,.085,1.04),
        ]
        for x,y,z,x1,y1,z1,x2,y2,z2,x3,y3,z3,w,f in locks:
            # Short/full/royal retain same contour but shorten the lower sweep.
            z3+=max(0,.135-length)*.62;z2+=max(0,.135-length)*.35
            _curve(g,[(x,y,z),(x1,y1,z1),(x2,y2,z2),(x3,y3,z3)],
                   [.018,w,w*.97,w*.56,.003],'jaw',tint(color,f),flat=.70)
        # Offset center tuft lifts silhouettes and avoids symmetrical stalactites.
        _curve(g,[(-.016,-.383,1.205),(.016,-.448,1.112),(.041,-.423,1.025),(.002,-.318,1.02-length*.71)],
               [.024,.101,.093,.038,.004],'jaw',tint(color,1.02),flat=.72)
    # Rounded swept moustache: two flowing locks taper toward slightly curled ends.
    for s in (-1,1):
        _curve(g,[(s*.022,-.367,1.291),(s*.093,-.420,1.303),(s*.157,-.417,1.235),(s*.229,-.334,1.255)],
               [.009,.046,.043,.020,.003],'jaw',tint(color,1.14),flat=.72)

ROLE_BEARD={'king':'royal','miner':'elder','blacksmith':'full','lumberjack':'short','noble':'goatee'}
