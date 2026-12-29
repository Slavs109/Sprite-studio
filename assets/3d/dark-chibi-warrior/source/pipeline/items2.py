from items import *
hvv=np.array([i for i in B.Bv if W[i,IX['head']]>.5 and P[i,1]>1.02]);HC=np.array([0,1.17,.055])
_d=P[hvv]-HC;_r=np.linalg.norm(_d,axis=1);_k=cKDTree(_d/_r[:,None])
def skull(d):
    d=np.atleast_2d(d);d=d/np.linalg.norm(d,axis=1,keepdims=True);q,i=_k.query(d,6);w=1/(q+.02);return (np.sort(_r[i],1)[:,2:].mean(1))
def dirv(az,el): a,e=np.radians(az),np.radians(el);return np.array([np.sin(a)*np.cos(e),np.sin(e),np.cos(a)*np.cos(e)])
def lock(az0,el0,az1,el1,w,lift=.012,th=.35,drop=0.,out=0.,bend=0.,n=9,curl=0.,sides=6,root=.55):
    "one sculpted lock: runs over the skull, then falls free by `drop`"
    pts=[];up=[]
    for i in range(n):
        t=i/(n-1);e=el0+(el1-el0)*t**1.15;a=az0+(az1-az0)*(t**.8)+bend*np.sin(np.pi*t);d=dirv(a,e);r=skull(d)[0]
        p=HC+d*(r+lift*(.35+1.1*np.sin(np.pi*min(1,t*.72+.1)))+out*t*t);f=max(0,(t-.55)/.45);p=p+np.array([0,-drop*f**1.3,0])+curl*f*f*np.array([np.sin(np.radians(a)),.25,np.cos(np.radians(a))]);pts.append(p);up.append(d)
    pts=np.array(pts);t=np.linspace(0,1,n);r=w*np.clip(np.minimum((t+.10)/.3,1),root,1)*(1-t**2.6)**.75+.0012;return tube(pts,r,sides,m='hair',flat=th,up=np.array(up))
def over(az0,el0,az1,el1,w,lift=.016,th=.4,n=12):
    "lock combed straight over the skull along a great circle"
    a,b=dirv(az0,el0),dirv(az1,el1);om=np.arccos(np.clip(a@b,-1,1));pts=[];up=[]
    for t in np.linspace(0,1,n):d=(np.sin((1-t)*om)*a+np.sin(t*om)*b)/np.sin(om);pts.append(HC+d*(skull(d)[0]+lift*(.35+np.sin(np.pi*min(1,t*.8+.1)))));up.append(d)
    t=np.linspace(0,1,n);return tube(pts,w*np.clip((t+.12)/.3,.6,1)*(1-.35*t**3),6,m='hair',flat=th,up=np.array(up))
def cap(off=.012,front=62,back=-40):
    "scalp shell so no skin shows between the locks"
    g=BO.clip(W[:,0]*0+1) if 0 else BO.keep(lambda i,f:BO.V[list(f)][:,1].mean()>1.10 and BO.W[list(f)][:,IX['head']].mean()>.9)
    d=g.V-HC;l=np.linalg.norm(d,axis=1);el=np.degrees(np.arcsin(d[:,1]/l));az=abs(np.degrees(np.arctan2(d[:,0],d[:,2])));lim=np.interp(az,[0,40,70,88,100,180],[front-14,front-22,14,2,-4,back]);g=g.clip(el-lim);g.relax(4);g.offset(off);return g.mat('hair')
def hairset(ls,capargs=()):
    g=join(cap(*capargs),*ls).rigid('head');y=g.V[:,1];z=g.V[:,2];lo=ss((1.16-y)/.12)
    f=ss((z-.16)/.08)*(1-ss((y-1.36)/.05))*ss((1.30-y)/.1)*.6;b=ss((-.02-z)/.08)*lo;sd=lo*(1-ss((-.02-z)/.08))
    for n,k in(('hair_front',f*(1-lo)),('hair_back',b),('hair_l',sd*(g.V[:,0]>0)),('hair_r',sd*(g.V[:,0]<=0))):g.W[:,IX[n]]=k*.8;g.W[:,IX['head']]-=k*.8
    # shape that tucks the hair in under a hood or helmet
    d=g.V-HC;l=np.linalg.norm(d,axis=1);r=skull(d);t=np.minimum(l,r+.010);k=np.maximum(ss((y-1.27)/.05),1-ss((z-.13)/.05));g.D['fit_hat']=(HC+d*(t/l)[:,None]-g.V)*k[:,None];return g
rs=np.random.RandomState(5);u=rs.uniform
def bob():
    o=[]
    for s in(1,-1): # curtain bangs from an off-centre part, then side curtains to the jaw
        for i,(a1,e1,w) in enumerate(((14,20,.020),(27,13,.021),(39,6,.021),(50,-4,.022))):o.append(lock(8+s*2,66-i*2,s*a1+(6 if s<0 else 0),e1,w,.022,.42,drop=.02+.012*i,bend=s*9,out=.010))
        for a in np.arange(56,128,8.5):o.append(lock(s*a*.55,74-u(0,8),s*(a+u(-3,3)),-14,.025,.024,.45,drop=.085+u(-.015,.03),out=.012,curl=-.018,bend=s*u(0,8),n=11))
        for a in np.arange(60,120,13):o.append(lock(s*a*.7,60,s*(a+5),-6,.019,.034,.5,drop=.075+u(0,.03),out=.014,curl=.014))
    for a in np.arange(128,234,9.5):o.append(lock(a,80-u(0,8),a+u(-4,4),-20,.028,.024,.45,drop=.07+u(-.01,.03),curl=-.012,bend=u(-7,7),n=11))
    for a in np.arange(0,360,21):o.append(lock(a+10,84,a+u(-8,8)+10,36 if abs((a+190)%360-180)>40 else 44,.026,.030,.45,bend=u(-10,10),n=8))
    return o
def swept():
    o=[]
    for r_,(e0,e1,w,l) in enumerate(((46,20,.026,.040),(60,34,.028,.046),(74,46,.028,.050))):
        for a in np.arange(-62,63,13-r_):o.append(lock(a*.9,e0-8+6*r_,a*1.25+(18 if a>=0 else -18)+u(-6,6),e0+30-r_*8,w,l,.5,out=.045+u(0,.03),bend=u(-6,6),n=8))
    for a in np.arange(66,300,10):o.append(lock(a,62-u(0,10),a+u(-5,5),-4 if a<115 or a>245 else -24,.026,.022,.45,out=.016,drop=.018,bend=u(-7,7),curl=.012,n=8));o.append(lock(a+5,80,a+5+u(-6,6),24,.027,.030,.48,out=.03,bend=u(-9,9),n=8))
    for a,b in((-20,-34),(-4,-22),(12,-6),(26,20)):o.append(lock(a,58,b,22,.019,.030,.5,out=.016,bend=-10))
    return o
def tied():
    o=[]
    for a in np.arange(-88,89,8):o.append(over(a,np.interp(abs(a),[0,40,70,90],[47,42,22,8])+u(-2,2),180-a*.10,32+abs(a)*.02,.025,.014+u(0,.008),.42))
    for a in np.arange(96,265,10):o.append(lock(a,0 if 120<a<240 else 6,180+(a-180)*.25,30,.021,.016,.4,n=9))
    k=HC+dirv(180,30)*(skull(dirv(180,30))[0]+.018);o.append(tube([k+[0,.012,.004],k+[0,.004,-.016],k+[0,-.006,-.032]],[.032,.034,.030],10,m='cord'))
    for i in range(9):
        a=i*2*np.pi/9;c=np.array([np.cos(a),np.sin(a)*.6])*.018;q=[k+[c[0]*(1+t*1.5)+.012*np.sin(3*t+i),c[1]-.02*t-.24*t**1.4,-.03-.075*np.sin(t*2.2)-c[1]*.3] for t in np.linspace(0,1,9)];o.append(tube(q,.018*np.array([.8,1,1.1,1.1,1,.85,.65,.4,.07]),6,m='hair',flat=.7))
    for s in(1,-1):o.append(lock(s*34,46,s*62,-8,.013,.026,.5,drop=.13,out=.012,curl=-.01,n=11));o.append(lock(s*40,46,s*70,-4,.011,.030,.5,drop=.09,out=.014,n=11))
    return o
item('hair_bob','Ranger cut','hair',1,[('hair',hairset(bob()))],[],{'hair':'H'},{});item('hair_swept','Swept crop','hair',1,[('hair',hairset(swept()))],[],{'hair':'H'},{});item('hair_tied','Tied back','hair',1,[('hair',hairset(tied(),(.011,60,-40)))],[],{'hair':'H'},{})
# ---- brows and beards ride on the face, so they copy every facial morph (added in assemble)
def onface(pts,off): 
    o=[]
    for p in pts:
        i=fv[np.argmin(((P[fv]-p)*[1,1,.25]@np.eye(3))**2@np.ones(3))];k=fv[np.argsort((((P[fv]-P[i]))**2).sum(1))[:5]];o.append([p[0],p[1],P[k,2].mean()+off])
    return np.array(o)
e_=EYEC['l'];br=[]
for s in(1,-1):
    c=onface([[s*x,y,.25] for x,y in((.027,e_[1]+.056),(.046,e_[1]+.064),(.073,e_[1]+.074),(.101,e_[1]+.080),(.125,e_[1]+.074))],.003);from scipy.interpolate import CubicSpline
    q=CubicSpline(np.linspace(0,1,5),c)(np.linspace(0,1,11));br.append(tube(q,.0085*np.array([.75,1,1.1,1.05,1,.9,.8,.66,.5,.32,.08]),6,m='hair',flat=.42,up=np.tile([s*.25,.1,1.],(11,1))))
item('brows','Brows','brows',0,[('brows',join(*br).rigid('head'))],[],{'hair':'A'},{'A':'#35190f'},face=True)
JV=fv[(P[fv,1]<NT[1]-.03)]
def beardlock(p,l,w,out=.012,side=0,m='hair',sweep=0.,n=7):
    i=JV[np.argmin(((P[JV]-p)**2).sum(1))];nr=BN[i];q=[P[i]+nr*(-.002+out*np.sin(np.pi*min(1,.25+t*.6)))+np.array([side*t,-l*t,sweep*t*t]) for t in np.linspace(0,1,n)];t=np.linspace(0,1,n);return tube(q,w*np.minimum(.7+t,1)*(1-t**2.4)**.8+.0008,5,m=m,flat=.5,up=np.tile(nr,(n,1)))
_g=Geo(P,[f for f,g in zip(F0,G0) if g=='body']);BN=_g.normals()
def moust(l=.050): 
    o=[]
    for s in(1,-1):
        for k,(y,w,z) in enumerate(((-.040,.0085,.004),(-.046,.0075,.002))):c=onface([[s*x*l/.05,NT[1]+y+d,.29] for x,d in((.002,.0),(.018,-.001),(.034,-.008),(.050,-.024))],.003+z);o.append(tube(CubicSpline(np.linspace(0,1,4),c)(np.linspace(0,1,8)),w*np.array([.8,1,1.05,1,.85,.65,.4,.06]),6,m='hair',flat=.6,up=np.tile([0,0,1.],(8,1))))
    return o
JL=lambda a,y:np.array([np.sin(np.radians(a))*.125,y,.10+np.cos(np.radians(a))*.19])
o=[beardlock([x,NT[1]-.105+abs(x)*.3,.29],.030+.02*(1-abs(x)/.03),.010,.006,-x*.3) for x in np.linspace(-.03,.03,7)]+[beardlock([x,NT[1]-.122,.28],.045-abs(x)*.5,.011,.008,-x*.5) for x in np.linspace(-.026,.026,5)]
fb=lambda g:join(*g).rigid('jaw')
item('beard_goatee','Goatee','beard',1,[('beard',join(fb(o),join(*moust(.042)).rigid({'head':.75,'jaw':.25})))],[],{'hair':'H'},{},face=True)
o=[]
for r_,(y,l) in enumerate(((1.045,.05),(1.015,.05),(.985,.055),(.960,.05))):
    for a in np.linspace(-78,78,15-r_):
        if abs(a)<22 and r_<1.5:continue
        o.append(beardlock(JL(a+u(-3,3),y-.02*np.cos(np.radians(a))),l+u(0,.015),.0135,.010,u(-.006,.006)))
item('beard_full','Full beard','beard',1,[('beard',join(fb(o),join(*moust()).rigid({'head':.75,'jaw':.25})))],[],{'hair':'H'},{},face=True)
o2=[g for g in o]
for s in(-1,0,1):
    b0=np.array([s*.032,.955,.265])
    for k in range(3):q=[b0+np.array([.009*np.sin(t*15+k*2.094)*(1-t*.5),-.17*t*(1 if s==0 else .72),.022*np.sin(t*2)+.006*np.cos(t*15+k*2.094)]) for t in np.linspace(0,1,14)];o2.append(tube(q,np.linspace(.0085,.0045,14),5,m='hair'))
    o2.append(lathe([(.012,-.008),(.0135,-.004),(.0135,.004),(.012,.008)],10,'brass').mv(t=b0+np.array([0,-.135*(1 if s==0 else .72),.020])))
item('beard_braided','Braided beard','beard',1,[('beard',join(fb(o2),join(*moust()).rigid({'head':.75,'jaw':.25})))],[],{'hair':'H'},{},face=True)
# ---------------------------------------------------------------- hood with steel crest
def hoodshape(off=0.,tail=1.):
    def f(u,v): # u round the face opening (chin right -> crown -> chin left), v front rim -> back
        a=np.radians((-150+300*u)*(1+.21*ss(v/.45)));pk=np.exp(-(a/.42)**2);sd=np.exp(-((abs(a)-1.95)/.34)**2)
        rimp=np.array([np.sin(a)*(.212+.078*sd),1.160+np.cos(a)*(.222 if np.cos(a)>0 else .235)+.020*pk-.045*sd,.170+.095*np.cos(a)*(np.cos(a)>0)+.065*pk-.02*sd])
        c=np.array([0,1.185,.03]);d=np.array([np.sin(a),np.cos(a),0]);
        mid=np.array([np.sin(a)*(.252-.03*max(0,-np.cos(a))),1.185+np.cos(a)*(.300 if np.cos(a)>0 else .245)+.030*pk,.02]);bk=np.array([np.sin(a)*.150,1.19+np.cos(a)*.195,-.215]);tip=np.array([0,1.20,-.245])
        tail_=np.array([0,1.25,-.36])
        P4=[rimp,.5*(rimp+mid)+np.array([np.sin(a)*.012,np.cos(a)*.012,.012]),mid,.5*(mid+bk)+np.array([np.sin(a)*.036,np.cos(a)*.040,-.030]),bk,.5*(bk+tail_)+np.array([0,.0,.012]),tail_]
        return CubicSpline(np.linspace(0,1,7),P4)(v)
    g=grid(f,37,17,'cloth');p=g.V[list(g.F[len(g.F)//2])]
    g=g.weld(1e-4);v=sum(np.cross(g.V[f[1]]-g.V[f[0]],g.V[f[2]]-g.V[f[0]])@(g.V[f[0]]-np.array([0,1.17,.0])) for f in g.F);return g if v>0 else g.flip()
h=hoodshape();h=wrinkle(h,.0030,26,8,(.3,.4,1.));hs=h.copy();lpH=[l for l in h.loops()];h.hem(.006,.030)
def skullw(g):
    t=ss((1.02-g.V[:,1])/.09);g.rigid('head');g.W[:,IX['head']]=1-t*.75;g.W[:,IX['neck']]=t*.45;g.W[:,IX['chest']]=t*.30;return g
fr=max(hs.V[abs(hs.V[:,0])<.02],key=lambda p:p[2]);
def diamond(s=1.):
    "faceted steel crest: raised keel inside a stepped frame"
    out=[(0,.100),(.030,.072),(.066,.030),(.044,.006),(.028,-.030),(0,-.074),(-.028,-.030),(-.044,.006),(-.066,.030),(-.030,.072)];n=len(out);V=[];F=[]
    for k,z in((1.0,-.006),(1.0,.008),(.88,.014),(.74,.013),(.68,.006)):V+=[[x*k*s,(y*k+.004*(1-k))*s,z*s] for x,y in out]
    for i in range(4):F+=[(i*n+j_,i*n+(j_+1)%n,(i+1)*n+(j_+1)%n,(i+1)*n+j_) for j_ in range(n)]
    b=len(V);V+=[[0,.045*s,.024*s],[0,-.012*s,.028*s]];
    for j_ in range(n):a,c=4*n+j_,4*n+(j_+1)%n;top=b if (out[j_][1]+out[(j_+1)%n][1])/2>.018 else b+1;F.append((a,c,top))
    for j_ in range(n):
        if ((out[j_][1]+out[(j_+1)%n][1])/2>.018)!=((out[(j_+1)%n][1]+out[(j_+2)%n][1])/2>.018):F.append((4*n+(j_+1)%n,b,b+1))
    g=Geo(V,F,m='steel');o=[]
    for f in g.F:p=g.V[list(f)];o.append(f if np.cross(p[1]-p[0],p[2]-p[0])@(p.mean(0)-[0,.01*s,-.05*s])>0 else f[::-1])
    g.F=o;return g
cr=diamond(1.22).mv(rot([1,0,0],-30),(0,fr[1]-.034,fr[2]-.014))
HOOD=join(skullw(h),cr.rigid('head'))
item('hood_crested','Crested hood','head',3,[('hood',HOOD)],['ears'],{'cloth':'A'},{'A':'#2f2c33'},hat=True)
# ---------------------------------------------------------------- scarf
def wrapring(cy,rx,rz,r,ph,cz=.045,tilt=.04,m='cloth',n=44,fr_=.03):
    P0=[];R_=[]
    for k in range(n):a=2*np.pi*k/n;P0.append([np.sin(a)*rx,cy-tilt*np.cos(a)+.006*np.sin(3*a+ph),cz+np.cos(a)*(rz+fr_*max(0,np.cos(a)))]);R_.append(r*(1+.16*np.sin(2*a+ph)+.10*np.sin(5*a+ph*2)))
    g=tube(P0,np.array(R_),14,True,m,flat=1.25);n_=g.normals();a=np.arctan2(g.V[:,0],g.V[:,2]-cz);g.V+=n_*(.0055*np.sin(a*4+g.V[:,1]*150+ph)+.003*np.sin(a*9-g.V[:,1]*230))[:,None];return g
sc=join(wrapring(.955,.128,.105,.038,0),wrapring(.915,.158,.128,.036,2.,tilt=.055),wrapring(.985,.105,.090,.026,4.,tilt=.02,cz=.05))
sc.rigid({'chest':.45,'neck':.55});t=ss((.95-sc.V[:,1])/.07);sc.W[:,IX['chest']]=.35+.55*t;sc.W[:,IX['neck']]=.65-.55*t
tl=cloth_panel(-.045,.045,.93,.62,.165,'cape_c_02','cloth',11,True,7,12,.04,.02,.25,'chest')
item('scarf','Heavy scarf','neck',4,[('scarf',sc),('backcloth',tl)],[],{'cloth':'A'},{'A':'#2c2a30'})
# ---------------------------------------------------------------- blades (grip centre at origin, blade +Y, edge +Z)
def bladeprof(fn,n,m='steel',bev=.30):
    "flat blade with ground bevels: fn(t)->(y, back z, edge z, half thickness)"
    V=[];F=[]
    for i in range(n):
        y,a,b,h=fn(i/(n-1));c=a+(b-a)*(1-bev);V+=[[0,y,b],[h,y,c],[h*.8,y,a],[-h*.8,y,a],[-h,y,c]]
    for i in range(n-1):
        for k in range(5):F.append((i*5+k,i*5+(k+1)%5,(i+1)*5+(k+1)%5,(i+1)*5+k))
    F+=[tuple(range(5))[::-1],tuple(range((n-1)*5,n*5))];return fixwind(Geo(V,F,m=m))
def grip(l,r,m='leather_dark'):
    g=tube([[0,-l+2*l*t,0] for t in np.linspace(0,1,9)],r*np.array([.92,1,1.08,1.1,1.08,1.05,1,.95,.9]),10,m=m,flat=1.2);w=tube([[np.sin(t*44)*r*1.06,-l+2*l*t,np.cos(t*44)*r*1.26] for t in np.linspace(.03,.97,70)],r*.16,4,m='cord');return join(g,w)
def notch(t): # sweeping blade with bites taken from the edge, hooked tip
    y=.062+.43*t;sw=.075*t**2.2;ed=.036+.012*np.sin(t*3.0)-(.013*max(0,1-abs(t-.30)/.05)+.016*max(0,1-abs(t-.52)/.05)+.020*max(0,1-abs(t-.70)/.045));bw=.030-.014*max(0,1-abs(t-.62)/.09);k=1 if t<.80 else max(0,(1-t)/.2)**.6;return y,sw-bw*k+.030*(1-k),sw+ed*k+.030*(1-k),.0072*(1-.6*t)*max(k,.08)
def guard():
    q=tube([[0,.050+.014*abs(x)**2*1.0-.0,x*.085] for x in np.linspace(-1,1,13)],np.array([.013,.012,.010,.0095,.0095,.011,.014,.011,.0095,.0095,.010,.012,.013]),8,m='steel_dark');e=[lathe([(0,-.016),(.012,-.010),(.0155,0),(.012,.010),(0,.016)],8,'steel_dark').mv(rot([1,0,0],90),(0,.064,s*.090)) for s in(1,-1)];c=box(.017,.014,.022,.3,'steel').mv(t=(0,.052,0));return join(q,c,*e)
pom=lathe([(.010,-.052),(.014,-.056),(.021,-.066),(.021,-.076),(.013,-.086),(0,-.088)],10,'steel_dark')
item('sword_fang','Fang blade','main_hand',5,[('weapon',join(bladeprof(notch,45),grip(.046,.0125),guard(),pom).rigid('hand_socket_r'))],[],{'steel':'A'},{'A':'#d4d8e0'},prop='one_hand',trail=[[0,.10,.03],[0,.49,.09]],sheath='back_socket_l')
