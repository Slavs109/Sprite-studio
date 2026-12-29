"""Modular wardrobe. Every item: slot, layer, covers (regions it hides on lower layers), parts [(region,Geo)], dyes {material:channel}."""
from geo import *
from base import EYEC,EYER,NT,fv
TI=src('helper-tights');SKT=src('helper-skirt');BO=src('body');Y=lambda g:g.X['y'];A=lambda g:g.X['a']
ALL=join(BO,TI)
ITEMS={}
def item(id,name,slot,layer,parts,covers=(),dyes=None,colors=None,**k): ITEMS[id]=dict(id=id,name=name,slot=slot,layer=layer,parts=parts,covers=list(covers),dyes=dyes or {},colors=colors or {},**k)
mn=np.minimum;mx=np.maximum
def neck(g,front=.90,back=.955,side=.955):
    "signed field, positive below the neckline"
    x,y,z=g.V.T;line=np.where(z>0,front+(side-front)*np.clip(abs(x)/.10,0,1),back);return np.where((abs(x)<.13)&(A(g)<0.1),line-y,1.)
def wrinkle(g,amp,f=40,seed=1,dirv=(0,1,0)):
    n=g.normals();q=np.sin((g.V@np.array(dirv,float))*f+2.2*noise(g.V,14,seed))+.6*noise(g.V,30,seed+3);g.V+=n*(q*amp)[:,None];return g
def region(g,rules):
    "split by face centre so covered parts can be hidden"
    out=[];done=set()
    for name,fn in rules:
        k=[i for i,f in enumerate(g.F) if i not in done and fn(g.V[list(f)].mean(0),{q:x[list(f)].mean() for q,x in g.X.items()})];done|=set(k);s=set(k)
        if k:out.append((name,g.keep(lambda i,f:i in s)))
    return out
UP=[('uarm',lambda p,x:.25<x['a']<=1.32),('farm',lambda p,x:x['a']>1.32),('hips',lambda p,x:p[1]<.655),('torso',lambda p,x:x['a']<.25 and p[1]<.88 and abs(p[0])<.13),('yoke',lambda p,x:True)]
LO=[('foot',lambda p,x:p[1]<.10),('shin',lambda p,x:p[1]<.30),('thigh',lambda p,x:p[1]<.56),('hips',lambda p,x:True)]
# ---------------------------------------------------------------- trousers
def trousers(low,puff,off=.012,seed=2,knee=False):
    g=TI.clip(mn(Y(TI)-low,.70-Y(TI)));g=g.keep(lambda i,f:np.mean([g.X['a'][k] for k in f])<0);g.relax(4);y=Y(g)
    g.offset(off+puff*np.exp(-((y-(low+.085))/.055)**2)+.010*np.exp(-((y-.42)/.09)**2)-.006*np.exp(-((y-low)/.014)**2));g=g.sub();g=wrinkle(g,.0032,60,seed,(.35,1,.2));g.relax(1,.4);g.X=fields(g.V,g.W);yy=Y(g);ex_=puff*np.exp(-((yy-(low+.085))/.055)**2)+.010*np.exp(-((yy-.42)/.09)**2)+max(0,off-.010);g.D['fit_armor']=-g.normals()*ex_[:,None];g.hem(.004,.012);g.X=fields(g.V,g.W);return g
item('trousers_baggy','Baggy trousers','legs',0,region(trousers(.165,.026).mat('cloth'),LO),['hips','thigh','shin'],{'cloth':'A'},{'A':'#46525f'})
item('trousers_wool','Wool trousers','legs',0,region(trousers(.13,.012,.010,5).mat('linen'),LO),['hips','thigh','shin'],{'linen':'A'},{'A':'#5d5142'})
g=TI.clip(mn(mn(Y(TI)-.485,.640-Y(TI)),1-2*A(TI)-2.5));g=g.keep(lambda i,f:np.mean([g.X['a'][k] for k in f])<-.5);g.relax(4);g.offset(.0125);g=g.sub();lp=[g.V[l].copy() for l in g.loops()];g.hem(.003,.008);bt=[tube(p,.0042,5,True,'linen') for p in lp if len(p)>20 and p[:,1].mean()>.6]
item('briefs','Linen undergarment','under',-.5,[('hips',join(g.mat('linen'),*[t.fit(TI) for t in bt]))],[],{'linen':'A'},{'A':'#8c8274'})
# ---------------------------------------------------------------- tops
def top(cuff,low,off,m,seed,nk,skirt=0,puffs=.0,sub=True):
    g=TI.clip(mn(mn(Y(TI)-low,cuff-A(TI)),neck(TI,*nk)));g=g.keep(lambda i,f:np.mean([g.X['y'][k] for k in f])>low-.01);g.relax(5);a=A(g)
    g.offset(off+puffs*np.exp(-((a-(cuff-.28))/.22)**2)-.4*off*np.exp(-((a-cuff)/.05)**2));g=g.sub() if sub else g;g=wrinkle(g,.0026,55,seed,(.5,1,.3));g.relax(1,.35);g.X=fields(g.V,g.W);g.hem(.004,.012);g.X=fields(g.V,g.W);return g.mat(m)
def skirtlet(y0,y1,off,m,flare=.03,slit=0,seed=3):
    g=SKT.clip(mn(y0-Y(SKT),Y(SKT)-y1));t=np.clip((y0-Y(g))/(y0-y1),0,1);n=g.normals();n[:,1]=0;g.V+=n*(off+flare*t+.007*t*np.sin(np.arctan2(g.V[:,0],g.V[:,2])*11+seed))[:,None]
    a=np.arctan2(g.V[:,0],g.V[:,2]);w=np.zeros_like(g.W);k=ss(t*1.1)*.85;c=[('skirt_front',np.clip(np.cos(a),0,1)**1.5),('skirt_back',np.clip(-np.cos(a),0,1)**1.5),('coat_l',np.clip(np.sin(a),0,1)**1.5),('coat_r',np.clip(-np.sin(a),0,1)**1.5)];s=sum(x for _,x in c)
    for q,x in c:w[:,IX[q]]=k*x/s
    g.W=w+(1-k)[:,None]*g.W;g.hem(.004,.012);return g.mat(m)
g=top(1.72,.62,.011,'cloth',4,(.93,.965,.96),puffs=.012)
item('tunic_dark','Shadow tunic','torso',1,region(g,UP)+[('skirt',skirtlet(.665,.50,.016,'cloth',.022))],['torso','uarm','yoke','farm','hips'],{'cloth':'A'},{'A':'#33323a'})
g=top(1.78,.63,.012,'linen',9,(.86,.955,.95),puffs=.020)
item('shirt_linen','Linen shirt','torso',1,region(g,UP)+[('skirt',skirtlet(.665,.53,.014,'linen',.018,seed=1))],['torso','uarm','yoke','farm','hips'],{'linen':'A'},{'A':'#b3a68c'})
g=top(1.02,.62,.012,'mail',12,(.93,.965,.96));g2=TI.clip(mn(A(TI)-.9,1.80-A(TI)));g2.relax(3).offset(.009);g2=g2.sub();g2=wrinkle(g2,.002,60,3);g2.X=fields(g2.V,g2.W);g2.hem(.003,.01)
item('hauberk','Mail hauberk','torso',1,region(g,UP)+[('farm',g2.mat('cloth')),('skirt',skirtlet(.665,.45,.018,'mail',.030))],['torso','uarm','yoke','farm','hips'],{'cloth':'A'},{'A':'#4a2a28'})
# ---------------------------------------------------------------- helpers for straps and plates
def ring(g,yfun,h,t,m,off,n=56,sel=lambda p:True):
    "belt: a flat band hugging the garment at height yfun(angle)"
    V=g.V;C=np.array([0,0,V[(V[:,1]>.6)&(V[:,1]<.7)][:,2].mean()]);P0=[];N0=[]
    for k in range(n):
        a=2*np.pi*k/n;d=np.array([np.sin(a),0,np.cos(a)]);y=yfun(a);q=V[abs(V[:,1]-y)<.016]-C;q[:,1]=0;l=np.linalg.norm(q,axis=1);c=(q@d)/np.maximum(l,1e-6);r=np.percentile(q[c>.975]@d,72) if (c>.975).any() else (q@d).max();P0.append(C+d*(r+off)+[0,y,0]);N0.append(d)
    P0=np.array(P0)
    for _ in range(3):P0=.5*P0+.25*(np.roll(P0,1,0)+np.roll(P0,-1,0))
    return band(P0,np.array(N0),h,t,m,True)
def band(P0,N0,h,t,m,closed=False):
    "rectangular bevelled strap swept along points with outward normals"
    P0=np.array(P0,float);N0=np.array(N0,float);n=len(P0);T=np.roll(P0,-1,0)-np.roll(P0,1,0)
    if not closed:T[0]=P0[1]-P0[0];T[-1]=P0[-1]-P0[-2]
    T/=np.linalg.norm(T,axis=1,keepdims=True);S_=np.cross(N0,T);S_/=np.linalg.norm(S_,axis=1,keepdims=True);h=np.broadcast_to(h,(n,));b=.28
    prof=[(-1,0),(-1,.6),(-.86,1),(.86,1),(1,.6),(1,0)];V=[];F=[]
    for i in range(n):
        for u,v in prof:V.append(P0[i]+S_[i]*h[i]/2*u+N0[i]*t*v)
    q=len(prof)
    for i in range(n if closed else n-1):
        for k in range(q-1):a=i*q+k;c=((i+1)%n)*q+k;F.append((a,a+1,c+1,c))
    if not closed:F+=[tuple(range(q)),tuple(range((n-1)*q,n*q))[::-1]]
    g=Geo(V,F,m=m);f=g.F[2];p=g.V[list(f)]
    return g if np.cross(p[1]-p[0],p[2]-p[0])@N0[0]>0 else g.flip()
def surf(g,p,k=4):
    d,i=cKDTree(g.V).query(p,k);n=g.normals()[i].mean(0);return g.V[i].mean(0),n/np.linalg.norm(n)
def strap(g,pts,h,t,m,off=.004,n=26):
    "strap laid over a garment through 3D waypoints"
    pts=np.array(pts,float);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))];from scipy.interpolate import CubicSpline
    q=CubicSpline(s,pts)(np.linspace(0,s[-1],n));P0=[];N0=[]
    for p in q:a,b=surf(g,p,6);P0.append(p+b*((a-p)@b+off));N0.append(b)
    P0=np.array(P0);N0=np.array(N0)
    for _ in range(4):P0[1:-1]=.5*P0[1:-1]+.25*(P0[2:]+P0[:-2]);N0[1:-1]=.5*N0[1:-1]+.25*(N0[2:]+N0[:-2])
    N0/=np.linalg.norm(N0,axis=1,keepdims=True);return band(P0,N0,h,t,m)
def rivet(p,n,r=.006,m='steel'): return lathe([(r,0),(r*.92,r*.5),(r*.5,r*.85),(0,r)],8,m).mv(look(n)@rot([1,0,0],90),p)
def buckle(p,n,w,h,m='brass',t=.006,up=(0,1,0)):
    M=look(n,up);c=[(-w,-h),(w,-h),(w,h),(-w,h)];pts=[]
    for i in range(4):
        a=np.array(c[i]);b=np.array(c[(i+1)%4]);pts+=[a*.86+b*.14,a*.14+b*.86]
    r=tube([[x,y,t] for x,y in pts],t*.8,6,True,m);r=join(r,tube([[-w,0,t*1.5],[w*.95,0,t*1.6]],t*.5,5,m=m));return r.mv(M,p)
def pouch(p,n,w=.034,h=.036,d=.020,m='leather'):
    b=box(w,h,d,.30,m).sub();b.V[:,2]*=1+.12*np.cos(b.V[:,1]/h*1.4);fl=box(w*1.06,h*.50,d*1.10,.35,'leather_dark').sub().mv(t=(0,h*.55,.002));st=lathe([(.007,0),(.006,.004),(0,.005)],8,'brass').mv(rot([1,0,0],90),(0,h*.16,d*1.12));return join(b,fl,st).mv(look(n),np.array(p)+np.array(n)*d)
def rim(g,r,m='steel',which=None,sides=6,inset=0):
    o=[]
    for l in g.loops():
        if which is None or which(g.V[l].mean(0)):o.append(tube(g.V[l]+g.normals()[l]*inset,r,sides,True,m))
    return o
# ---------------------------------------------------------------- harness, bracers, belt (reference outfit)
TU=join(*[p for _,p in ITEMS['tunic_dark']['parts'] if _!='skirt']);TUs=TU.copy()
s1=strap(TUs,[(.115,.945,-.01),(.075,.90,.09),(.0,.80,.135),(-.075,.71,.12),(-.135,.66,.04)],.040,.007,'leather')
s2=strap(TUs,[(.115,.945,-.01),(.07,.89,-.09),(0,.79,-.125),(-.08,.71,-.11),(-.135,.66,.04)],.040,.007,'leather')
bk=[];p,n=surf(TUs,(.035,.845,.125));bk.append(buckle(p+n*.010,n,.024,.026,'steel',up=(-.6,.8,0)))
for q in((-.035,.765,.13),(-.06,.735,.125)):p,n=surf(TUs,q);bk.append(rivet(p+n*.010,n,.0055))
def dome(c,ax,rx,ry,rz,a0,a1,m,nu=14,nv=6,arc=(-100,100)):
    "curved plate: part of an ellipsoid, local +y = up/outward pole"
    def f(u,v):
        a=np.radians(arc[0]+(arc[1]-arc[0])*u);b=np.radians(a0+(a1-a0)*v);return [rx*np.sin(b)*np.sin(a),ry*np.cos(b),rz*np.sin(b)*np.cos(a)]
    g=grid(f,nu,nv,m);p=g.V[list(g.F[len(g.F)//2])];
    if np.cross(p[1]-p[0],p[2]-p[0])@p.mean(0)<0:g.flip()
    return g.mv(ax,c)
def plate(g,t=.005,trim=None,r=.0042):
    lp=g.loops();o=[solid(g,t)]
    if trim:o+=[tube(g.V[l],r,6,True,trim) for l in lp]
    return join(*o)
SH=J[IX['upper_arm_l']];ARM=J[IX['forearm_l']]-SH;ARM=ARM/np.linalg.norm(ARM)
def shoulder(scale,lames,m,trim,spike=False,tilt=0):
    o=[];up=np.array([.55,.80,0]);up/=np.linalg.norm(up);x=np.cross(up,[0,0,1]);x/=np.linalg.norm(x);Mx=basis(np.cross(up,[0,0,1]),up,[0,0,1])
    for k in range(lames):
        c=SH+np.array([.012,.004,0])+ARM*(.030*k);s=scale*(1-.07*k);g=dome(c,Mx@rot([0,0,1],-22*k-tilt),.088*s,.070*s,.098*s,0 if k==0 else 48,98 if k==0 else 104,m,22,8 if k==0 else 5,(-180,180) if k==0 else (-115-180+90,115+0-90+0) if 0 else (-180,180))
        if k==0:g=g.weld(1e-5)
        g=plate(g.weld(1e-5),.005,trim);g.rigid({'clavicle_l':.55-.15*k if k<3 else .1,'upper_arm_l':.45+.15*k if k<3 else .9});o.append(g)
        for a in(-50,50):
            b=np.radians(86);aa=np.radians(a+90);p=np.array([.088*s*np.sin(b)*np.sin(aa),.070*s*np.cos(b),.098*s*np.sin(b)*np.cos(aa)]);n=p/np.linalg.norm(p);R_=Mx@rot([0,0,1],-22*k-tilt);o.append(rivet(c+R_@p,R_@n,.0055,'brass' if trim=='brass' else 'steel').rigid({'clavicle_l':.55-.15*k,'upper_arm_l':.45+.15*k}))
    return join(*o)
pad=shoulder(1.0,2,'steel_dark','steel');H_=join(s1,s2,*bk).fit(TU)
item('harness_leather','Leather harness','torso_over',2,[('harness',join(H_,pad))],[],{'leather':'A'},{'A':'#6b452e'})
def bracer(a0,a1,off,m,trim,studs='steel'):
    g=TI.clip(mn(TI.X['al']-a0,a1-TI.X['al']));g.relax(6);g.offset(off+.006*np.exp(-((g.X['al']-a0)/.10)**2));g=g.sub();lp=[g.V[l].copy() for l in g.loops()];gs=g.copy();g.hem(.005,.012);o=[g.mat(m)]
    o+=[tube(p,.0048,6,True,trim) for p in lp];ax=J[IX['hand_l']]-J[IX['forearm_l']]
    for t in(.30,.62):
        c=J[IX['forearm_l']]+ax*t;q=gs.V-c;d=q@(ax/np.linalg.norm(ax));k=np.where(abs(d)<.016)[0];n=gs.normals()[k]
        u,v=frame(ax);an=np.arctan2(q[k]@v,q[k]@u);ix=np.argsort(an);pp=gs.V[k][ix][::2];nn=n[ix][::2]
        if len(pp)>5:
            C=pp-((pp-c)@(ax/np.linalg.norm(ax)))[:,None]*(ax/np.linalg.norm(ax));o.append(band(C+nn*.002,nn,.020,.005,'leather_dark',True))
            j_=int(np.argmax(nn@np.array([.5,.3,.8])));o.append(buckle(C[j_]+nn[j_]*.006,nn[j_],.013,.013,studs,.0045,up=ax))
    e=c0=J[IX['forearm_l']]+ax*.45;d=np.array([.75,.60,.25]);d/=np.linalg.norm(d);p,n=surf(gs,e+d*.06);pl=dome([0,0,0],np.eye(3),.030,.012,.050,0,90,'steel_dark',14,5,(-180,180)).weld(1e-5);o.append(plate(pl,.004,'steel',.003).mv(basis(np.cross(n,ax/np.linalg.norm(ax)),n,ax/np.linalg.norm(ax)),p-n*.001))
    return join(*o).fit(TI)
b=bracer(1.18,1.90,.017,'leather','leather_dark')
item('bracers_leather','Leather bracers','hands',2,[('bracers',join(b,b.mirror()))],['farm'],{'leather':'A'},{'A':'#5a3a28'})
def cloth_panel(x0,x1,y0,y1,z,bone,m,seed,back=False,nx=9,ny=13,rag=.035,point=0.,spread=0.,top='pelvis'):
    "hanging cloth with a ragged end; swings on its own bone"
    rs=np.random.RandomState(seed);jag=rs.uniform(0,1,nx);sg=-1 if back else 1
    def f(u,v):
        w=(x0+(x1-x0)*u);end=y1+rag*np.interp(u,np.linspace(0,1,nx),jag)-point*(1-abs(2*u-1));y=y0+(end-y0)*v;return [w*(1+spread*v),y,sg*(z+.018*v+.010*v*np.sin(u*7+seed)+.012*np.cos((u-.5)*2.6))]
    g=grid(f,nx*2-1,ny,m);p=g.V[list(g.F[0])];
    if np.cross(p[1]-p[0],p[2]-p[0])[2]*sg<0:g.flip()
    t=np.clip((y0-g.V[:,1])/(y0-y1),0,1);lp=g.loops()[0];lo=[i for i in range(len(g.V)) if i//(nx*2-1)>=ny-1];ed=g.V[(ny-1)*(nx*2-1):].copy()
    s=solid(g,.004);t2=np.tile(t,2);s.rigid(top);k=ss(t2*1.3);s.W[:]=0;s.W[:,IX[top]]=1-k;s.W[:,IX[bone]]=k;tr=band(ed+[0,.006,sg*.0005],np.tile([0,0,sg*1.],(len(ed),1)),.016,.003,'cloth_trim');tr.rigid(bone);return join(s,tr)
def gem(p,n,r,m='steel'):
    h=lathe([(r*1.55,0),(r*1.55,r*.30),(r*1.25,r*.62),(r*1.0,r*.62),(r*.95,r*.35),(0,r*.35)],6,m);cz=[h]
    for k in range(6):a=np.pi/3*k;cz.append(box(r*.30,r*.22,r*.42,.35,m).mv(rot([0,1,0],np.degrees(a)),(np.sin(a)*r*1.55,r*.24,np.cos(a)*r*1.55)))
    g=lathe([(r*.98,r*.35),(r*.86,r*.72),(r*.50,r*.98),(0,r*1.06)],14,'gem');return join(*cz,g).mv(look(n)@rot([1,0,0],90),p)
def hip_plate(s,seed):
    o=[]
    for k in range(3):
        g=dome([0,-.030*k,.004*k],np.eye(3),.052-.004*k,.050,.026,20,96,'steel_dark',12,5,(-88,88));o.append(plate(g,.004,'steel',.003))
    return join(*o)
wa=join(TU,*[p for r_,p in ITEMS['trousers_baggy']['parts']],ITEMS['tunic_dark']['parts'][-1][1])
def belt(yb,h,m,off=.004): g=ring(wa,lambda a:yb-.012*np.cos(a),h,.010,m,off);return g
b1=belt(.652,.046,'leather');b2=ring(wa,lambda a:.612-.020*np.sin(a+.3),.026,.009,'leather_dark',.007)
fz=max(b1.V[abs(b1.V[:,0])<.02][:,2]);o=[b1,b2,gem([0,.640,fz-.002],[0,0,1],.024)]
for a in np.linspace(.35,5.93,16):
    d=np.array([np.sin(a),0,np.cos(a)]);k=b1.V@d;o.append(rivet(b1.V[np.argmax(k-40*abs(b1.V[:,1]-(.652-.012*np.cos(a)))*.02-abs(b1.V@np.array([np.cos(a),0,-np.sin(a)])))]*[1,0,1]+[0,.652-.012*np.cos(a),0],d,.0045))
def at(a,y,out=0): d=np.array([np.sin(a),0,np.cos(a)]);q=wa.V[(abs(wa.V[:,1]-y)<.03)];k=q-(q@d)[:,None]*d;w=q[np.abs(q@np.array([np.cos(a),0,-np.sin(a)]))<.04];return d*((w@d).max()+out)+[0,y,0],d
for a,s in((1.05,1),(-1.05,2)):p,d=at(a,.590,.012);o.append(hip_plate(1,s).mv(look(d),p))
p,d=at(1.75,.600,.008);o.append(pouch(p,d));p,d=at(-1.72,.600,.008);o.append(pouch(p,d,.030,.032));p,d=at(-2.25,.605,.008);o.append(pouch(p,d,.026,.03,.018,'leather_dark'))
TO=TI.keep(lambda i,f:np.mean([TI.X['a'][k] for k in f])<-.3)
core=join(*o).fit(TO);core.W=.65*core.W;core.W[:,IX['pelvis']]+=.35
lc=cloth_panel(-.050,.050,.625,.215,fz+.004,'skirt_front','cloth_accent',4,rag=.030,point=.035,spread=.18)
bz=-min(wa.V[(abs(wa.V[:,0])<.05)&(abs(wa.V[:,1]-.6)<.05)][:,2])
rb=[cloth_panel(x,x+w,.625,y1,bz+.008+.004*i,'skirt_back','cloth_accent',7+i,True,6,12,.05,.03,.35) for i,(x,w,y1) in enumerate(((-.10,.085,.26),(-.025,.07,.20),(.035,.075,.28)))]
item('belt_ember','Ember belt','belt',3,[('belt',join(core,lc)),('backcloth',join(*rb))],[],{'leather':'A','cloth_accent':'B'},{'A':'#5a3826','B':'#8c2f1f'})
bb=ring(wa,lambda a:.648-.012*np.cos(a),.032,.009,'leather',.004);z_=max(bb.V[abs(bb.V[:,0])<.02][:,2]);o=[bb,buckle([.01,.636,z_-.002],[0,0,1],.022,.020,'brass')];p,d=at(1.3,.60,.008);o.append(pouch(p,d));t_=tube([[.03,.63,z_+.004],[.045,.60,z_+.010],[.05,.53,z_+.012]],[.010,.012,.008],6,m='leather',flat=.35);o.append(t_)
g=join(*o).fit(TO);item('belt_simple','Simple belt','belt',3,[('belt',g)],[],{'leather':'A'},{'A':'#6a4a30'})
# ---------------------------------------------------------------- boots
def boot(top,off,m,cuff,straps,sole='leather_dark',toe=None):
    g=TI.clip(top-Y(TI));g=g.keep(lambda i,f:np.mean(g.V[list(f)][:,0])>0);g.relax(5);f=g.V[:,1]<.10;g.relax(16,.6,ss((.13-g.V[:,1])/.05));n=g.normals();up=ss((.10-g.V[:,1])/.05);g.offset(off+.010*up+.007*np.exp(-((g.V[:,1]-top)/.03)**2));g=g.sub()
    g=wrinkle(g,.0028,75,6,(0,1,.5));g.V[:,1]=np.maximum(g.V[:,1],.012+0*g.V[:,1]);g.X=fields(g.V,g.W);lp=[l for l in g.loops() if g.V[l][:,1].mean()>top-.05];tp=g.V[lp[0]].copy();gs=g.copy();g.hem(.005,.014,loops=lp);o=[g.mat(m)]
    # sole follows the outline of the foot
    q=gs.V[gs.V[:,1]<.045][:,[0,2]];from scipy.spatial import ConvexHull;h=q[ConvexHull(q).vertices];c=h.mean(0);import math
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.vstack([h,h[:1]]),axis=0),axis=1))];t=np.linspace(0,s[-1],35)[:-1];H2=np.c_[np.interp(t,s,np.r_[h[:,0],h[0,0]]),np.interp(t,s,np.r_[h[:,1],h[0,1]])]
    V=[];
    for y,k in((0,.985),(.004,1.02),(.022,1.035),(.028,1.0)):V+=[[c[0]+(x-c[0])*k,y,c[1]+(z-c[1])*k] for x,z in H2]
    nH=len(H2);F=[(i*nH+j_,i*nH+(j_+1)%nH,(i+1)*nH+(j_+1)%nH,(i+1)*nH+j_) for i in range(3) for j_ in range(nH)]+[tuple(range(nH)),tuple(range(3*nH,4*nH))[::-1]];o.append(fixwind(Geo(V,F,m=sole)))
    if cuff:
        r=[tp+(tp-tp.mean(0))*[k,0,k]+[0,y,0] for k,y in((.02,.002),(.10,.006),(.16,-.012),(.17,-.034),(.10,-.038))];V=np.concatenate(r);nn=len(tp);F=[(i*nn+j_,i*nn+(j_+1)%nn,(i+1)*nn+(j_+1)%nn,(i+1)*nn+j_) for i in range(4) for j_ in range(nn)];cg=Geo(V,F,m=cuff);o.append(cg if (np.cross(cg.V[F[nn][1]]-cg.V[F[nn][0]],cg.V[F[nn][2]]-cg.V[F[nn][0]])@(cg.V[F[nn][0]]-tp.mean(0)))>0 else cg.flip())
    for y,w in straps:
        k=np.where(abs(gs.V[:,1]-y)<.012)[0];C=gs.V[k];cc=C.mean(0);an=np.arctan2(C[:,0]-cc[0],C[:,2]-cc[2]);B=[]
        for a in np.linspace(-np.pi,np.pi,25)[:-1]:d=np.array([np.sin(a),0,np.cos(a)]);B.append(cc*[1,0,1]+[0,y,0]+d*(((C-cc)@d).max()*.985+.0015))
        B=np.array(B);nn=np.array([[np.sin(a),0,np.cos(a)] for a in np.linspace(-np.pi,np.pi,25)[:-1]]);o.append(band(B,nn,w,.005,'leather_dark',True));i=int(np.argmax(nn@np.array([.8,0,.6])));o.append(buckle(B[i]+nn[i]*.006,nn[i],.014,.014,'steel',.0045))
    if toe:
        g3=gs.keep(lambda i,f:gs.V[list(f)][:,2].mean()>.165 and gs.V[list(f)][:,1].mean()>.02);g3.offset(.004);o.append(plate(g3,.004,'steel',.003).mat(toe))
    r=join(*o).fit(TI);return join(r,r.mirror())
item('boots_strapped','Strapped boots','feet',2,[('boots',boot(.225,.014,'leather',None,((.205,.020),(.150,.018),(.112,.016))))],['foot','shin_low'],{'leather':'A'},{'A':'#4b3226'})
item('boots_low','Turnshoes','feet',2,[('boots',boot(.165,.011,'leather','leather_dark',()))],['foot','shin_low'],{'leather':'A'},{'A':'#6d4c33'})
