from items2 import *
# ---- body split into maskable regions
HB={IX[n] for n in('head','jaw','eye_l','eye_r')};bh=BO.W[:,list(HB)].sum(1);BO.X['h']=bh
HAND=sum(BO.W[:,IX[n]] for n in NM if n.startswith('hand_l') or n.startswith('hand_r') or n[-4:-3]=='0' and 'cape' not in n);BO.X['hd']=HAND
BODYP=region(BO,[('head',lambda p,x:x['h']>.35 or p[1]>1.0),('hand',lambda p,x:x['a']>1.78),('farm',lambda p,x:x['a']>1.32),('uarm',lambda p,x:x['a']>.25),('foot',lambda p,x:p[1]<.10),('shin',lambda p,x:p[1]<.30),('thigh',lambda p,x:p[1]<.56),('hips',lambda p,x:p[1]<.655),('torso',lambda p,x:p[1]<.88 and abs(p[0])<.13),('yoke',lambda p,x:True)])
# ---------------------------------------------------------------- vest and gloves
def vest():
    g=TI.clip(mn(mn(Y(TI)-.60,.22-A(TI)),neck(TI,.80,.965,.965)));g.relax(6);g.offset(.031);op=np.where(g.V[:,2]>.03,abs(g.V[:,0])-.028,1.);g=g.clip(op).sub();lp=[g.V[l].copy() for l in g.loops()];g.hem(.006,.014);o=[g.mat('leather')]+[tube(p,.0040,5,True,'leather_dark') for p in lp];s=g
    for y in np.linspace(.655,.80,5):
        L=[surf(s,(x,y,.14)) for x in(-.042,.042)];p,q=L[0][0]+[0,0,.004],L[1][0]+[0,0,.004];o.append(tube([p,(p+q)/2+[0,.0,.006],q],.0035,5,m='cord'));o+=[rivet(L[k][0]+L[k][1]*.002,L[k][1],.005,'brass') for k in(0,1)]
    return join(*o).fit(TO)
item('vest_leather','Leather vest','torso_over',2,[('vest',vest())],[],{'leather':'A'},{'A':'#5b3f2a'})
HS=BO.keep(lambda i,f:np.mean([BO.X['al'][k] for k in f])>1.45)
def glove(a0,off,m):
    g=HS.clip(HS.X['al']-a0);g.relax(1,.3);g.offset(off+.006*np.exp(-((g.X['al']-a0)/.10)**2));lp=[l for l in g.loops()];tp=[g.V[l].copy() for l in lp];g.hem(.004,.012,loops=lp);return g.mat(m),tp
def gauntlets():
    g,tp=glove(1.62,.0045,'leather_dark');o=[g];sf=TI.clip(mn(TI.X['al']-1.12,1.93-TI.X['al']));sf.relax(6);a=sf.X['al'];sf.offset(.017+.022*np.exp(-((a-1.12)/.14)**2)+.010*np.exp(-((a-1.93)/.10)**2));sf=sf.sub();o.append(plate(sf,.005,'steel',.0045).mat('steel_dark'));o+=[tube(sf.V[l],.0045,6,True,'steel') for l in sf.loops()]
    ax=J[IX['hand_l']]-J[IX['forearm_l']];ax/=np.linalg.norm(ax);hd=J[IX['middle_01_l']]-J[IX['hand_l']];hd/=np.linalg.norm(hd);kn=J[IX['pinky_01_l']]-J[IX['index_01_l']];nb_=np.cross(kn,hd);nb_/=np.linalg.norm(nb_);nb_=nb_ if nb_[1]>0 else -nb_;xh=np.cross(nb_,hd);Mh=basis(xh,nb_,hd)
    for k in range(3):
        c=J[IX['hand_l']]+hd*(.012+.030*k)+nb_*.018;pl=dome([0,0,0],np.eye(3),.050-.002*k,.024,.030,8,88,'steel_dark',12,4,(-180,180)).weld(1e-5);o.append(plate(pl,.004,'steel',.0028).mv(Mh,c))
    for f in('thumb','index','middle','ring','pinky'):
        for k in(1,2,3):
            a=J[IX[f'{f}_0{k}_l']];b=J[IX[f'{f}_0{k+1}_l']] if k<3 else a+(a-J[IX[f'{f}_02_l']])*.8;d=b-a;L=np.linalg.norm(d);d/=L;u=nb_-d*(nb_@d);u/=np.linalg.norm(u);pl=dome([0,0,0],np.eye(3),.0165,.0135,L*.62,15,90,'steel_dark',8,3,(-180,180)).weld(1e-5);pl=solid(pl,.003).mv(basis(np.cross(u,d),u,d),(a+b)/2+u*.0075);o.append(pl)
    G_=join(*o).fit(join(BO,TI));return G_
b=gauntlets();item('gauntlets_plate','Plate gauntlets','hands',2,[('bracers',join(b,b.mirror()))],['farm','hand'],{'steel_dark':'M'},{'M':'#a4a8b2'})
# ---------------------------------------------------------------- plate harness
def cuirass():
    g=TI.clip(mn(mn(Y(TI)-.655,.16-A(TI)),neck(TI,.925,.955,.955)));g.relax(14,.6);z=g.V[:,2];g.offset(.026);x,y=g.V[:,0],g.V[:,1];f=ss((g.V[:,2]-.02)/.06);g.V[:,2]+=f*(.026*np.exp(-(x/.045)**2)*ss((y-.67)/.10)+.010*np.exp(-((y-.80)/.07)**2));g=g.sub();o=[plate(g,.006,'steel_dark',.0062).mat('steel')];o+=[tube(g.V[l],.0062,7,True,'steel_dark') for l in g.loops()];s=g
    # fauld: three lames below the waist
    for k in range(3):
        l=skirtlet(.672-.030*k,.628-.034*k,.034+.007*k,'steel',.010);l=SKT.clip(mn(.675-.031*k-Y(SKT),Y(SKT)-(.630-.033*k)));n=l.normals();n[:,1]=0;l.V+=n*(.030+.008*k+.10*np.clip(.675-.031*k-l.V[:,1],0,1))[:,None];o.append(plate(l,.005,'steel_dark',.0045).mat('steel'));o+=[tube(l.V[q],.0045,6,True,'steel_dark') for q in l.loops()]
    # keel emblem and rivets
    p,n=surf(s,(0,.86,.2),3);o.append(diamond(.52).mv(look(n),p+n*.003));
    for q in((.085,.92,.1),(-.085,.92,.1),(.095,.70,.1),(-.095,.70,.1),(.10,.80,.08),(-.10,.80,.08)):p,n=surf(s,q,3);o.append(rivet(p+n*.001,n,.007,'brass'))
    r_=join(*o).fit(TO,smooth=0);r_.W=.55*r_.W;t=ss((r_.V[:,1]-.66)/.12);r_.W[:,IX['chest']]+=.45*t;r_.W[:,IX['pelvis']]+=.45*(1-t);return r_
item('cuirass_steel','Forged cuirass','torso_over',2,[('vest',cuirass())],['torso'],{'steel':'M'},{'M':'#a4a8b2'})
sp=shoulder(1.22,3,'steel','steel_dark')
SPK=lathe([(.016,-.004),(.018,.004),(.012,.012),(.0085,.030),(0,.055)],8,'steel_dark').mv(basis([0,0,1.],[.55,.80,0]/np.linalg.norm([.55,.80,0]),np.cross([0,0,1.],[.55,.80,0]/np.linalg.norm([.55,.80,0]))),SH+np.array([.012,.004,0])+np.array([.55,.80,0])/np.linalg.norm([.55,.80,0])*.082).rigid({'clavicle_l':.55,'upper_arm_l':.45})
sp=join(sp,SPK).fit(join(TI)) if 0 else join(sp,SPK);item('pauldrons_steel','Steel pauldrons','shoulders',3,[('shoulders',join(sp,sp.mirror()))],[],{'steel':'M'},{'M':'#a4a8b2'})
def legplates():
    o=[];Lx=lambda g:np.where(g.V[:,0]>0,1.,-1.)
    for y0,y1,ff,b in((.365,.535,.032,'thigh_l'),(.155,.325,.022,'shin_l')):
        g=TI.clip(mn(mn(Y(TI)-y0,y1-Y(TI)),TI.V[:,0]-.0));g.relax(8);c=J[IX['thigh_l' if y0>.3 else 'shin_l']];g=g.clip(np.where(1,(g.V[:,2]-J[IX['shin_l']][2])+.030,1.)) if y0>.3 else g;x=g.V[:,0]-g.V[:,0].mean();g.offset(ff+(.010 if y0<.3 else .008));g.V[:,2]+=.012*np.exp(-(x/.022)**2)*ss((g.V[:,2]-.02)/.04);g=g.sub();o+=[plate(g,.005,'steel_dark',.0046).mat('steel')]+[tube(g.V[l],.0046,6,True,'steel_dark') for l in g.loops()]
    k=J[IX['shin_l']];pl=dome([0,0,0],np.eye(3),.052,.034,.056,0,92,'steel',18,6,(-180,180)).weld(1e-5);o.append(plate(pl,.005,'steel_dark',.0045).mv(rot([1,0,0],88),k+np.array([.004,.004,.052])));o.append(diamond(.30).mv(t=k+np.array([.004,.006,.083])))
    G_=join(*o).fit(TI);return G_
b=legplates();item('legplates_steel','Cuisses and greaves','legs_over',2,[('plates',join(b,b.mirror()))],['shin'],{'steel':'M'},{'M':'#a4a8b2'})
item('sabatons_steel','Sabatons','feet',2,[('boots',boot(.175,.014,'leather_dark',None,((.112,.016),),toe='steel'))],['foot','shin_low'],{'steel':'M'},{'M':'#a4a8b2'})
wb=join(wa,ITEMS['cuirass_steel']['parts'][0][1]);wbq=wb.keep(lambda i,f:wb.V[list(f)][:,1].mean()<.70)
bw=ring(wbq,lambda a:.655-.012*np.cos(a),.044,.011,'leather',.004);z_=max(bw.V[abs(bw.V[:,0])<.02][:,2]);o=[bw,gem([0,.643,z_-.002],[0,0,1],.026,'brass')]
for a in(1.2,-1.2):
    d=np.array([np.sin(a),0,np.cos(a)]);q=wbq.V;p=d*(q[abs(q[:,1]-.60)<.03]@d).max()+[0,.590,0];o.append(hip_plate(1,1).mv(np.eye(3)*1.15).mv(look(d),p+d*.004))
g=join(*o).fit(TO);g.W*=.5;g.W[:,IX['pelvis']]+=.5
tb=cloth_panel(-.062,.062,.625,.235,z_+.004,'skirt_front','cloth_accent',21,rag=.012,point=.045,spread=.20);bz2=-min(wbq.V[(abs(wbq.V[:,0])<.05)&(abs(wbq.V[:,1]-.6)<.05)][:,2]);tk=cloth_panel(-.085,.085,.625,.25,bz2+.006,'skirt_back','cloth_accent',23,True,rag=.02,point=.04,spread=.25)
item('belt_warlord','Warbelt and tabard','belt',3,[('belt',join(g,tb)),('backcloth',tk)],[],{'leather':'A','cloth_accent':'B'},{'A':'#40291d','B':'#7a2019'})
# ---------------------------------------------------------------- head coverings
def helm():
    f=lambda u,v:(lambda a,b:[.216*np.sin(b)*np.sin(a),1.165+.285*np.cos(b),.045+(.300 if np.cos(a)>0 else .245)*np.sin(b)*np.cos(a)])(2*np.pi*u,np.pi*(.004+.775*v))
    g=grid(f,64,26,'steel',True);p=g.V[list(g.F[400])]
    if np.cross(p[1]-p[0],p[2]-p[0])@(p.mean(0)-HC)<0:g.flip()
    g=g.weld(1e-3);x,y,z=g.V.T;az=np.degrees(np.arctan2(x,z-.045))
    open_=mx(1.225+.018*np.clip(abs(x)/.1,0,1)-y,0);slot=mn(1.215-.10*np.clip(abs(x)/.15,0,1)*0-y,.128-abs(x)+0*y);t_=mn(1.23-y,.026+.45*np.clip(1.16-y,0,1)-abs(x)) # T-shaped opening
    eye=mn(mn(1.215-y,y-1.082),.150-abs(x));opn=np.where(z>.09,mx(eye,mn(1.10-y,.030-abs(x))),-1.);nas=np.where(z>.09,mn(.016-abs(x),y-1.10),-1);q=-mx(mn(opn,-nas),-9);g=g.clip(q);low=np.where(g.V[:,2]>.0,g.V[:,1]-.955,g.V[:,1]-.985);g=g.clip(low);gs=g.copy();o=[plate(g,.007,'steel_dark',.0055).mat('steel')]+[tube(g.V[l],.0060,6,True,'steel_dark') for l in g.loops()]
    cr=[[0,1.165+.285*np.cos(b)+.004,.045+(.300 if b>0 else -.245)*np.sin(abs(b))] for b in np.linspace(-1.5,1.12,22)];cr=np.array(cr);nr=cr-np.array([0,1.165,.045]);nr/=np.linalg.norm(nr,axis=1,keepdims=True);o.append(band(cr,nr,.030,.012,'steel_dark'));o.append(diamond(.62).mv(rot([1,0,0],-22),(0,1.335,.285)))
    for s in(1,-1):
        for k,(b0,L) in enumerate(((1.02,.11),)): # short swept horns
            c=np.array([s*.205,1.27,.05]);o.append(tube([c+np.array([s*(.02+.10*t),.13*max(t,0)**1.6,-.05*t]) for t in np.linspace(-.15,1,9)],.026*np.array([1.05,1,.93,.84,.72,.58,.42,.24,.04]),10,m='bone'));o.append(lathe([(.034,-.006),(.036,.0),(.034,.010),(.027,.014)],12,'steel_dark').mv(basis([0,0,1],[s*.95,.3,0],np.cross([0,0,1],[s*.95,.3,0])),c+[s*.004,0,0]))
        for y,z in((1.02,.06),(1.12,.0),(1.02,-.06)):d,i=cKDTree(gs.V).query([s*.225,y,z]);n=gs.normals()[i];o.append(rivet(gs.V[i]+n*.001,n,.006,'brass'))
    return join(*o).rigid('head')
item('helm_warlord','Horned warhelm','head',3,[('hood',helm())],['ears'],{'steel':'M'},{'M':'#a4a8b2'},hat=True)
def capf():
    g=cap(.024,58,-20);g.relax(6);g=g.sub();lp=g.loops();l=max(lp,key=len);r_=g.V[l].copy();g.hem(.006,.02);o=[g.mat('leather')]
    m=len(r_);fr_=np.array([r_[int(i*m/60)] for i in range(60)])
    for _ in range(6):fr_=.5*fr_+.25*(np.roll(fr_,1,0)+np.roll(fr_,-1,0))
    c=fr_.mean(0);t=tube(fr_+(fr_-c)*[.05,0,.05],.030,12,True,'fur',flat=1.1);n=t.normals();t=t.sub();n=t.normals();t.V+=n*(.0055*np.abs(noise(t.V,120,3)))[:,None];o.append(t)
    for a in(0,60,120):q=[HC+rot([0,1,0],a)@np.array([0,np.sin(b),np.cos(b)])*(skull(rot([0,1,0],a)@np.array([0,np.sin(b),np.cos(b)]))[0]+.026) for b in np.linspace(.75,np.pi-.75,14)];q=np.array(q);nn=q-HC;nn/=np.linalg.norm(nn,axis=1,keepdims=True);o.append(tube(q,.0032,5,m='leather_dark'))
    return join(*o).rigid('head')
item('cap_fur','Fur-lined cap','head',3,[('hood',capf())],[],{'leather':'A'},{'A':'#5c3d29'},hat=True)
# ---------------------------------------------------------------- capes on nine spring bones
def cape(y1,seed,m,ragged,fur):
    rs=np.random.RandomState(seed);jag=rs.uniform(0,1,14)
    def f(u,v):
        a=(u-.5)*2;y0=.965-.045*a*a;end=y1+(.09*np.interp(u,np.linspace(0,1,14),jag) if ragged else .025*a*a);w=.150+.115*v**.8;y=y0+(end-y0)*v;wrap=(1-v)**2;z=-.118-.085*v+.150*wrap*abs(a)**2.6+.05*(1-wrap)*abs(a)**3-.030*np.sin(np.pi*min(1,v*2.2))*(1-a*a)
        fd=(.004+.020*v)*np.cos(a*np.pi*3.5+seed)+.008*v*np.sin(a*9+seed*2);return [a*(w+.012*np.sin(v*5)),y,z-fd]
    g=grid(f,43,22,m);p=g.V[list(g.F[len(g.F)//2])]
    if np.cross(p[1]-p[0],p[2]-p[0])[2]>0:g.flip()
    v=np.repeat(np.linspace(0,1,22),43);a=np.tile(np.linspace(-1,1,43),22);ed=g.V[-43:].copy();sd=[g.V[0::43].copy(),g.V[42::43].copy()]
    s=solid(g,.005);v=np.tile(v,2);a=np.tile(a,2);s.W[:]=0;yy=s.V[:,1];rowc=np.array(CY);k=np.clip(np.interp(-yy,-rowc,[0,1,2,3]),0,3);lo=np.floor(k).astype(int);fr_=k-lo;hi=np.minimum(lo+1,3);cl=np.clip(a,0,1);cr=np.clip(-a,0,1)
    for i in range(len(s.V)):
        for c,wc in(('l',cl[i]),('r',cr[i]),('c',1-abs(a[i]))):
            for q,wq in((lo[i],1-fr_[i]),(hi[i],fr_[i])):s.W[i,IX[f'cape_{c}_0{q+1}']]+=wc*wq
    t=ss((yy-.90)/.05);s.W*=(1-t)[:,None];s.W[:,IX['chest']]+=t;o=[s]
    top=g.V[:43]+[0,.004,0]
    if fur:c=tube(top[2:-2],.034*np.interp(np.linspace(-1,1,39),[-1,-.6,0,.6,1],[.7,1.05,1,1.05,.7]),12,m='fur').sub();c.V+=c.normals()*(.007*np.abs(noise(c.V,110,4)))[:,None];o.append(c.rigid('chest'))
    else:o.append(tube(top,.012,8,m=m).rigid('chest'))
    hm=tube(ed,.005,5,m='cloth_trim').fit(s,3);hm.D={q:np.zeros_like(hm.V) for q in BODY};o.append(hm)
    for sx in(1,-1):e=top[-1 if sx>0 else 0];o.append(lathe([(.020,0),(.020,.004),(.014,.008),(.012,.006),(0,.010)],12,'brass').mv(look([sx*.45,.25,1])@rot([1,0,0],90),e+np.array([-sx*.004,-.004,.012])).rigid('chest'))
    c0,c1=top[0],top[-1];o.append(tube([c0+(c1-c0)*t+[0,-.055*np.sin(np.pi*t),.055*np.sin(np.pi*t)] for t in np.linspace(0,1,15)],.0042,5,m='brass').rigid('chest'));r_=join(*o);n_=TI.keep(lambda i,f:TI.V[list(f)][:,1].mean()>.6);cf=r_.copy().fit(n_);r_.D={k:d*ss((r_.V[:,1]-.45)/.4)[:,None]*.9 for k,d in cf.D.items()};return r_
item('cape_tattered','Tattered cape','cape',4,[('cape',cape(.24,3,'cloth_accent',True,False))],['backcloth'],{'cloth_accent':'B'},{'B':'#6e1f1a'});item('cape_fur','Wolf-collar cloak','cape',4,[('cape',cape(.17,8,'cloth',False,True))],['backcloth'],{'cloth':'A'},{'A':'#2c3036'})
# ---------------------------------------------------------------- axe, staff, shields, back and neck items
def axe():
    h=tube([[0,-.16+.62*t,.010*np.sin(t*3)] for t in np.linspace(0,1,14)],[.013]*3+[.0125]*9+[.014,.012],10,m='wood',flat=1.3);w=tube([[np.sin(t*40)*.0145,-.07+.14*t,np.cos(t*40)*.018] for t in np.linspace(0,1,64)],.0028,4,m='cord')
    def bl(u,v): # u along the edge, v socket->edge
        a=(u-.5)*2;R_=.145;y=a*(.030+.095*v**1.3);z=.018+.125*v-.030*v*a*a+(-.012*v if abs(a)>.98 else 0);return [0,y,z]
    L=grid(bl,17,8);t=np.repeat(np.linspace(0,1,8),17);n=len(L.V);hh=.0135*(1-t**2.2)+.0006;V=np.concatenate([L.V+np.c_[hh,0*hh,0*hh],L.V-np.c_[hh,0*hh,0*hh]]);F=list(L.F)+[tuple(i+n for i in f[::-1]) for f in L.F]
    for l in L.loops():F+=[(l[(i+1)%len(l)],l[i],l[i]+n,l[(i+1)%len(l)]+n) for i in range(len(l))]
    b=fixwind(Geo(V,F,m='steel')).mv(t=(0,.375,0));sk=box(.019,.040,.024,.3,'steel_dark').mv(t=(0,.375,.004));sp_=lathe([(.014,0),(.012,.02),(.007,.045),(0,.075)],8,'steel_dark').mv(rot([1,0,0],-90),(0,.375,-.018));tp=lathe([(.015,-.01),(.017,0),(.010,.012),(0,.035)],8,'steel_dark').mv(t=(0,.455,0));bt=lathe([(0,-.022),(.013,-.015),(.017,0),(.014,.010)],10,'steel_dark').mv(t=(0,-.155,0));bn=[lathe([(.0165,-.005),(.0185,-.003),(.0185,.003),(.0165,.005)],10,'steel_dark').mv(t=(0,y,.006)) for y in(.09,.30)];return join(h,w,b,sk,sp_,tp,bt,*bn).rigid('hand_socket_r')
item('axe_bearded','War axe','main_hand',5,[('weapon',axe())],[],{'steel':'A'},{'A':'#ffffff'},prop='one_hand',trail=[[0,.30,.10],[0,.44,.12]],sheath='back_socket_l')
def staff():
    s=tube([[.006*np.sin(t*9),-.42+1.02*t,.008*np.sin(t*7+1)] for t in np.linspace(0,1,26)],np.r_[.012,np.linspace(.0135,.0155,24)+.0012*np.sin(np.arange(24)*2.1),.017],9,m='wood');o=[s,tube([[np.sin(t*50)*.0165,-.09+.18*t,np.cos(t*50)*.0165] for t in np.linspace(0,1,80)],.0028,4,m='cord')]
    for k in range(4):a=k*np.pi/2+.4;c=np.array([np.cos(a),0,np.sin(a)]);o.append(tube([[0,.585+.21*t,0]+c*(.012+.058*np.sin(np.pi*min(1,t*.86)**.9)) for t in np.linspace(0,1,10)],.0115*np.array([1.1,1.05,1,.95,.9,.8,.68,.52,.34,.08]),7,m='wood'))
    g=lathe([(0,-.052),(.022,-.026),(.030,.004),(.021,.030),(0,.060)],6,'gem').mv(t=(0,.70,0));r_=[lathe([(.019,-.007),(.023,-.003),(.023,.004),(.019,.008)],12,'brass').mv(t=(0,y,0)) for y in(.575,.14,-.13)];f=lathe([(0,-.03),(.010,-.012),(.015,0),(.015,.018)],10,'steel_dark').mv(t=(0,-.42,0));return join(*o,g,*r_,f).rigid('hand_socket_r')
item('staff_ember','Ember staff','main_hand',5,[('weapon',staff())],[],{'gem':'G'},{'G':'#ff6a1e'},prop='staff',trail=[[0,.62,0],[0,.78,0]],sheath='back_socket_l')
def shield(outline,depth,face,trim,extra):
    "domed board: outline(angle)->radius point, front is +Z"
    n=48;ring_=np.array([outline(2*np.pi*k/n) for k in range(n)]);V=[[0,0,depth]];F=[]
    for q in range(1,8):
        t=q/7;V+=[[x*t,y*t,depth*(1-t**2.1)] for x,y in ring_]
    for k in range(n):
        F.append((0,1+k,1+(k+1)%n))
        for q in range(6):a=1+q*n;F.append((a+k,a+n+k,a+n+(k+1)%n,a+(k+1)%n))
    g=Geo(V,F,m=face);p=g.V[list(F[0])]
    if np.cross(p[1]-p[0],p[2]-p[0])[2]<0:g.flip()
    ed=g.V[-n:].copy();o=[solid(g,.012,'wood'),tube(ed-[0,0,.005],.0095,8,True,trim)]+extra(g)
    o.append(tube([[-.035,0,-.004],[-.030,0,-.032],[0,0,-.040],[.030,0,-.032],[.035,0,-.004]],.0075,7,m='leather_dark'));o.append(band([[-.02,.075,.01],[-.015,.075,-.05],[.05,.075,-.055],[.07,.075,0]],[[-1,0,0],[0,0,-1],[0,0,-1],[1,0,0]],.026,.005,'leather_dark'));g=join(*o);g.V=g.V+[0,0,.062];return g.rigid('hand_socket_l')
def rx(g):
    o=[lathe([(.056,0),(.056,.006),(.044,.012),(.036,.030),(.018,.044),(0,.048)],18,'steel').mv(rot([1,0,0],90),(0,0,.040))]
    for k in range(4):a=k*np.pi/2+np.pi/4;q=[np.array([np.cos(a)*r,np.sin(a)*r,0]) for r in np.linspace(.05,.180,8)];q=[surf(g,p,4)[0]*[0,0,1]+p*[1,1,0]+[0,0,.001] for p in q];o.append(band(q,[[0,0,1]]*8,.024,.005,'steel_dark'));o+=[rivet(q[i]+[0,0,.006],[0,0,1],.006,'steel') for i in(2,6)]
    return o
item('shield_round','Oak round shield','off_hand',5,[('weapon',shield(lambda a:(.195*np.cos(a),.195*np.sin(a)),.050,'wood','steel_dark',rx))],[],{'wood':'A'},{'A':'#8a5a36'},prop='shield',sheath='back_socket_r')
def heat(a):
    x,y=np.cos(a),np.sin(a);return (.165*np.sign(x)*abs(x)**.72*(1-.20*max(0,-y)**2),.175*y+.02*abs(x)**3 if y>0 else .27*y)
def hx(g):
    o=[];q=[surf(g,np.array([0,y,.1]),4)[0]*[0,0,1]+[0,y,.002] for y in np.linspace(.165,-.250,16)];o.append(band(q,[[0,0,1]]*16,.020,.008,'steel_dark'));o.append(diamond(.85).mv(t=(0,.0,.060)))
    for s in(1,-1):q=[surf(g,np.array([s*x,.06+x*.5,.1]),4)[0]*[0,0,1]+[s*x,.06+x*.35,.002] for x in np.linspace(.03,.145,7)];o.append(band(q,[[0,0,1]]*7,.014,.006,'steel_dark'))
    for a in np.linspace(0,2*np.pi,15)[:-1]:x,y=heat(a);p=np.array([x*.88,y*.88,0]);o.append(rivet(surf(g,p+[0,0,.02],3)[0]*[0,0,1]+p+[0,0,.001],[0,0,1],.006,'brass'))
    return o
item('shield_heater','Warlord heater','off_hand',5,[('weapon',shield(heat,.055,'cloth_accent','steel',hx))],[],{'cloth_accent':'B'},{'B':'#7a2019'},prop='shield',sheath='back_socket_r')
def pack():
    b=box(.085,.105,.050,.35,'leather').sub();b.V+=b.normals()*(.006*noise(b.V,25,2))[:,None];f=box(.090,.050,.056,.4,'leather_dark').sub().mv(t=(0,.075,.002));o=[b,f]
    for s in(1,-1):o.append(band([[s*.04,.10,.058],[s*.04,.04,.062],[s*.04,-.02,.058]],[[0,0,1]]*3,.018,.005,'leather_dark'));o.append(buckle([s*.04,.015,.062],[0,0,1],.013,.012,'brass',.0045))
    r_=tube([[x,.150,0] for x in np.linspace(-.105,.105,9)],[.030,.036,.037,.038,.038,.038,.037,.036,.030],12,m='cloth');o.append(r_);o+=[tube([[x,.150+.040*np.sin(a),.040*np.cos(a)] for a in np.linspace(0,6.283,17)[:-1]],.0045,5,True,'leather_dark') for x in(-.05,.05)];g=join(*o).mv(rot([0,1,0],180),(0,.80,-.195)).rigid('chest')
    for s in(1,-1):
        st=strap(TUs,[(s*.055,.90,-.12),(s*.072,.955,-.02),(s*.078,.93,.07),(s*.085,.85,.115),(s*.115,.76,.06),(s*.09,.72,-.08)],.024,.006,'leather_dark',.010).fit(TI);g=join(g,st)
    return g
item('backpack','Travel pack','back',4,[('back',pack())],[],{'leather':'A','cloth':'B'},{'A':'#5d412c','B':'#4b5146'})
am=[tube([[np.sin(a)*(.075+.02*max(0,np.cos(a))),.93-.075*max(0,np.cos(a))**1.5,.045+np.cos(a)*(.088+.050*max(0,np.cos(a)))] for a in np.linspace(0,2*np.pi,49)[:-1]],.0036,5,True,'brass'),gem([0,.842,.188],[0,.05,1],.013,'brass')]
item('amulet','Ember amulet','accessory',4,[('neck',join(*am).rigid('chest'))],[],{'gem':'G'},{'G':'#ff6a1e'})
