"""Retarget KayKit CC0 clips to the shared skeleton (world-space rotation transfer + leg IK), and author the clips the pack lacks."""
import numpy as np,struct,json,pickle,copy
from scipy.spatial.transform import Rotation as Ro,Slerp
D=pickle.load(open('hi.pkl','rb'));NM=D['NM'];IX={n:i for i,n in enumerate(NM)};PAR=D['PAR'];J=D['J'];NB=len(NM);FPS=30
SRC='third_party/kaykit/addons/kaykit_character_pack_adventures/Characters/gltf/Knight.glb'
def e1(a,v,degrees=False):v=np.asarray(v,float);return Ro.from_euler(a,v.reshape(-1,1) if v.ndim else float(v),degrees=degrees)
b=open(SRC,'rb').read();n=struct.unpack('<I',b[12:16])[0];G=json.loads(b[20:20+n]);BIN=b[28+n:]
def acc(i):
    a=G['accessors'][i];v=G['bufferViews'][a['bufferView']];k={'SCALAR':1,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];return np.frombuffer(BIN,'<f4',a['count']*k,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k)
ND=G['nodes'];SI={x['name']:i for i,x in enumerate(ND)};SP={}
for i,x in enumerate(ND):
    for c in x.get('children',[]):SP[c]=i
SB=['root','hips','spine','chest','head']+[x+s for s in('.l','.r') for x in('upperarm','lowerarm','wrist','hand','upperleg','lowerleg','foot','toes')]
def fk(anim,t):
    "world rotation and position of the source bones at times t"
    T={};loc={}
    if anim:
        for c in anim['channels']:
            s=anim['samplers'][c['sampler']];tt=acc(s['input'])[:,0];v=acc(s['output']);k=(c['target']['node'],c['target']['path'])
            if len(tt)==1:loc[k]=np.repeat(v,len(t),0)
            elif k[1]=='rotation':loc[k]=Slerp(tt,Ro.from_quat(v))(np.clip(t,tt[0],tt[-1])).as_quat()
            else:loc[k]=np.stack([np.interp(t,tt,v[:,q]) for q in range(3)],1)
    def w(i):
        if i in T:return T[i]
        x=ND[i];r=Ro.from_quat(loc.get((i,'rotation'),np.repeat([x.get('rotation',[0,0,0,1])],len(t),0)));p=loc.get((i,'translation'),np.repeat([x.get('translation',[0,0,0])],len(t),0))
        if i in SP:R,P=w(SP[i]);T[i]=(R*r,P+R.apply(p))
        else:T[i]=(r,p)
        return T[i]
    return {n:w(SI[n]) for n in SB}
AN={a['name']:a for a in G['animations']};sk=G['skins'][0];ibm=acc(sk['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1);BR={};BP={}
for k,jn in enumerate(sk['joints']):
    nme=ND[jn]['name']
    if nme in SB:m=np.linalg.inv(ibm[k]);BR[nme]=Ro.from_matrix(m[:3,:3]/np.linalg.norm(m[:3,:3],axis=0));BP[nme]=m[:3,3]
nz=lambda v:v/np.linalg.norm(v)
def bas(d,h):d=nz(np.array(d,float));h=nz(np.array(h,float)-d*(np.array(h,float)@d));return np.array([d,h,np.cross(d,h)]).T
C={}
for s in 'lr':
    sg=1 if s=='l' else -1;u=nz(J[IX['forearm_'+s]]-J[IX['upper_arm_'+s]]);f=nz(J[IX['hand_'+s]]-J[IX['forearm_'+s]]);nr=np.cross(u,f);S=lambda n:n+'.'+s
    su=nz(BP[S('lowerarm')]-BP[S('upperarm')]);sf=nz(BP[S('hand')]-BP[S('lowerarm')]);C['upper_arm_'+s]=Ro.from_matrix(bas(su,np.cross(su,[0,0,1.]))@bas(u,nr).T);C['forearm_'+s]=Ro.from_matrix(bas(sf,np.cross(sf,[0,0,1.]))@bas(f,nr).T)
    hd=nz(J[IX['middle_01_'+s]]-J[IX['hand_'+s]]);kn=J[IX['index_01_'+s]]-J[IX['pinky_01_'+s]]
    C['hand_'+s]=Ro.from_matrix(bas([sg,0,0],[0,0,1.])@bas(hd,kn).T)  # T-pose: fingers out, thumb side forward, palm down
    th=nz(J[IX['shin_'+s]]-J[IX['thigh_'+s]]);sh=nz(J[IX['foot_'+s]]-J[IX['shin_'+s]])
    al=lambda a,b:Ro.align_vectors([b],[a])[0]
    C['thigh_'+s]=al(th,nz(BP[S('lowerleg')]-BP[S('upperleg')]));C['shin_'+s]=al(sh,nz(BP[S('foot')]-BP[S('lowerleg')]))
    fd=J[IX['toe_'+s]]-J[IX['foot_'+s]];C['foot_'+s]=e1('y',-np.arctan2(fd[0],fd[2])*.45)
PH=J[IX['pelvis']][1];SC=PH/BP['hips'][1];BONES=[n for n in NM if 'socket' not in n]
class Clip:
    def __init__(s,n):s.n=n;s.W={};s.pel=np.tile(J[IX['pelvis']],(n,1));s.loop=False;s.ev=[]
    def copy(s):return copy.deepcopy(s)
ID=lambda n:Ro.identity(n)
def cur(f,s,c):
    "finger curl in the rest frame: flexion about the knuckle line"
    kn=nz(J[IX['index_01_'+s]]-J[IX['pinky_01_'+s]]);sg=1 if s=='l' else -1
    if f=='thumb':
        ax=nz(np.cross(J[IX['thumb_03_'+s]]-J[IX['thumb_01_'+s]],J[IX['middle_01_'+s]]-J[IX['thumb_01_'+s]]));return Ro.from_rotvec(ax*c)
    return Ro.from_rotvec(kn*c*(-sg))
def slerp(a,b,k):return a*Ro.from_rotvec((a.inv()*b).as_rotvec()*k)
def ik(a,L1,L2,tg,pole):
    "two-bone solve: returns mid joint and reachable end"
    v=tg-a;d=np.linalg.norm(v,axis=1,keepdims=True);dm=np.clip(d,abs(L1-L2)*1.02+1e-4,(L1+L2)*.9985);dr=v/np.maximum(d,1e-9);end=a+dr*dm;x=(L1**2-L2**2+dm**2)/(2*dm);h=np.sqrt(np.maximum(L1**2-x**2,0));p=pole-dr*(pole*dr).sum(1,keepdims=True);p/=np.maximum(np.linalg.norm(p,axis=1,keepdims=True),1e-6);return a+dr*x+p*h,end
def swing_to(R,rest,vec):
    "rotate world rotations R so the rest direction lands on vec"
    c=R.apply(rest);o=[]
    a=c/np.linalg.norm(c,axis=1,keepdims=True);b=vec/np.maximum(np.linalg.norm(vec,axis=1,keepdims=True),1e-9);ax=np.cross(a,b);sn=np.linalg.norm(ax,axis=1);cs=(a*b).sum(1);an=np.arctan2(sn,cs);return Ro.from_rotvec(ax/np.maximum(sn,1e-9)[:,None]*an[:,None])*R
def pos(W,pel,upto):
    "world position of a joint from world rotations"
    ch=[];i=IX[upto]
    while NM[i]!='pelvis':ch.append(i);i=PAR[i]
    p=pel.copy()
    for i in ch[::-1]:p=p+W[NM[PAR[i]]].apply(J[i]-J[PAR[i]])
    return p
def twist(rel,ax):
    q=rel.as_quat();d=q[:,:3]@ax;t=2*np.arctan2(d,q[:,3]);t=(t+np.pi)%(2*np.pi)-np.pi;return t
def finish(c,feet=None,frot=None,hands=None,curl=(.35,.35),jaw=None,plant=True):
    n=c.n;W=c.W
    for b in('eye_l','eye_r','jaw'):W[b]=W['head']
    if jaw is not None:W['jaw']=W['head']*Ro.from_rotvec(np.outer(jaw,[1,0,0]))
    for s in 'lr':
        cl='clavicle_'+s
        if cl not in W:
            up=(W['chest'].inv()*W['upper_arm_'+s]).apply(nz(J[IX['forearm_'+s]]-J[IX['upper_arm_'+s]]))[:,1];W[cl]=W['chest']*Ro.from_rotvec(np.outer(np.clip(up+.15,0,1)*(.42 if s=='l' else -.42),[0,0,1]))
        if hands and hands.get(s) is not None:
            a=pos(W,c.pel,'upper_arm_'+s);L1=np.linalg.norm(J[IX['forearm_'+s]]-J[IX['upper_arm_'+s]]);L2=np.linalg.norm(J[IX['hand_'+s]]-J[IX['forearm_'+s]]);h=hands[s];k=h.get('k',np.ones(n))[:,None]
            fk_e=pos(W,c.pel,'hand_'+s);tg=fk_e*(1-k)+h['p']*k;pole=np.tile(np.array(h.get('pole',[(.6 if s=='l' else -.6),-.55,-.55])),(n,1));fp=pos(W,c.pel,'forearm_'+s)-a;pole=pole*k+fp*(1-k)*3;m,e=ik(a,L1,L2,tg,pole)
            u=nz(J[IX['forearm_'+s]]-J[IX['upper_arm_'+s]]);f=nz(J[IX['hand_'+s]]-J[IX['forearm_'+s]]);nr=nz(np.cross(u,f))
            U1=m-a;F1=e-m;Ru=[];Rf=[]
            for i in range(n):
                x=np.cross(U1[i],F1[i]);x=x if np.linalg.norm(x)>1e-6 else W['upper_arm_'+s][i].apply(nr);Ru.append(bas(U1[i],x)@bas(u,nr).T);Rf.append(bas(F1[i],x)@bas(f,nr).T)
            Ru=Ro.from_matrix(np.array(Ru));Rf=Ro.from_matrix(np.array(Rf));W['upper_arm_'+s]=Ru if k.min()>.999 else Ro.concatenate([slerp(W['upper_arm_'+s][i],Ru[i],k[i,0]) for i in range(n)]);W['forearm_'+s]=Rf if k.min()>.999 else Ro.concatenate([slerp(W['forearm_'+s][i],Rf[i],k[i,0]) for i in range(n)])
            if 'd' in h: # hand frame: finger direction + thumb-side direction in world space
                hd=nz(J[IX['middle_01_'+s]]-J[IX['hand_'+s]]);kn=J[IX['index_01_'+s]]-J[IX['pinky_01_'+s]];Rh=Ro.from_matrix(np.array([bas(h['d'][i],h['t'][i])@bas(hd,kn).T for i in range(n)]));W['hand_'+s]=Rh if k.min()>.999 else Ro.concatenate([slerp(W['hand_'+s][i],Rh[i],k[i,0]) for i in range(n)])
            else:W['hand_'+s]=W['forearm_'+s]*Ro.from_rotvec(np.zeros((n,3)))
    for s in 'lr':
        if feet is not None:
            a=pos(W,c.pel,'thigh_'+s);k0=pos(W,c.pel,'shin_'+s);L1=np.linalg.norm(J[IX['shin_'+s]]-J[IX['thigh_'+s]]);L2=np.linalg.norm(J[IX['foot_'+s]]-J[IX['shin_'+s]]);tg=feet[s].copy();mid=(a+tg)/2;pole=(k0-mid)*0+W['pelvis'].apply([.22 if s=='l' else -.22,0,1.])*.35+(k0-mid)*2
            if frot is not None and plant:
                T_=J[IX['toe_'+s]]-J[IX['foot_'+s]];tr=W.get('toe_'+s,frot[s]);low=np.minimum((frot[s].apply([0,-.089,-.055]))[:,1],np.minimum((frot[s].apply(T_)+frot[s].apply([0,-.036,0]))[:,1],(frot[s].apply(T_)+tr.apply([0,-.034,.075]))[:,1]));tg[:,1]=np.maximum(tg[:,1],-low)
            m,e=ik(a,L1,L2,tg,pole);W['thigh_'+s]=swing_to(W['thigh_'+s],J[IX['shin_'+s]]-J[IX['thigh_'+s]],m-a);W['shin_'+s]=swing_to(W['shin_'+s],J[IX['foot_'+s]]-J[IX['shin_'+s]],e-m)
            if frot is not None:W['foot_'+s]=frot[s]
        if 'toe_'+s not in W:W['toe_'+s]=W['foot_'+s]
        # keep the sole out of the ground
        for bn,off in(('foot_'+s,-.088),('toe_'+s,-.034)):
            pass
        cu=curl[0] if s=='l' else curl[1];cu=np.broadcast_to(cu,(n,))
        for f,g in(('thumb',.45),('index',.80),('middle',1.),('ring',1.1),('pinky',1.15)):
            r=W['hand_'+s]
            for k in(1,2,3):
                r=r*(Ro.concatenate([cur(f,s,x*g*(1. if f!='thumb' else (.5 if k==1 else .9))) for x in cu]));W[f'{f}_0{k}_{s}']=r
    L={}
    for b in BONES:
        if b in W and b!='root':p=NM[PAR[IX[b]]];L[b]=(W[p].inv() if p in W else ID(n))*W[b]
    for s in 'lr':
        ax=nz(J[IX['hand_'+s]]-J[IX['forearm_'+s]]);L['forearm_twist_'+s]=Ro.from_rotvec(np.outer(twist(L['hand_'+s],ax)*.55,ax))
        for a,ch in(('upper_arm_','forearm_'),('thigh_','shin_')):
            ax=nz(J[IX[ch+s]]-J[IX[a+s]]);L[a+'twist_'+s]=Ro.from_rotvec(np.outer(-twist(L[a+s],ax)*.65,ax))
    c.L=L;return c
def feetpos(F,n):
    return {s:J[IX['foot_'+s]]+SC*(F['foot.'+s][1]-BP['foot.'+s])*[1,1,1] for s in 'lr'}
LYING={'Death_A','Death_B','Lie_Down','Lie_Idle','Lie_StandUp','Sit_Floor_Idle'}
def retarget(src,loop=False,speed=1.,curl=(.35,.35),rootlock=True,arms_out=.10,t0=0,t1=None):
    a=AN[src];d=max(acc(s['input']).max() for s in a['samplers']);t1=t1 or d;n=max(2,int(round((t1-t0)/speed*FPS))+1);t=np.linspace(t0,t1,n);F=fk(a,t);c=Clip(n);c.loop=loop;W=c.W
    dl=lambda b:F[b][0]*BR[b].inv()
    W['pelvis']=dl('hips');W['spine_upper']=dl('spine');W['spine_lower']=slerp(W['pelvis'],W['spine_upper'],.5);W['chest']=dl('chest');W['head']=dl('head');W['neck']=slerp(W['chest'],W['head'],.45)
    if src.startswith('Sit_Chair'): # the source chair is far too tall for these legs
        dz=np.clip((BP['hips'][2]-F['hips'][1][:,2])*SC/.589,0,1);dz=dz*dz*(3-2*dz)*.33/SC
        for b in('hips','foot.l','foot.r'):F[b]=(F[b][0],F[b][1]-np.outer(dz,[0,1,0]))
    for s in 'lr':
        o=Ro.from_rotvec(np.outer(np.ones(n)*arms_out*(1 if s=='l' else -1),[0,0,1]));oo=W['chest']*o*W['chest'].inv()
        for m,k in(('upper_arm_','upperarm.'),('forearm_','lowerarm.'),('hand_','hand.')):W[m+s]=oo*dl(k+s)*C[m+s]
        for m,k in(('thigh_','upperleg.'),('shin_','lowerleg.'),('foot_','foot.')):W[m+s]=dl(k+s)*C[m+s]
        W['toe_'+s]=dl('toes.'+s)*C['foot_'+s]
    c.pel=J[IX['pelvis']]+SC*(F['hips'][1]-BP['hips']);fp=feetpos(F,n)
    c.root=F['root'][1]*SC
    return finish(c,None if src in LYING else fp,None if src in LYING else {s:W['foot_'+s] for s in 'lr'},curl=curl)
# ------------------------------------------------------------ authored clips
def keys(n,ks):
    "smooth keyframes: [(time 0..1, value...)]"
    from scipy.interpolate import PchipInterpolator
    t=np.array([k[0] for k in ks],float);v=np.array([np.atleast_1d(k[1]) for k in ks],float);x=np.linspace(0,1,n);r=PchipInterpolator(t,v,axis=0)(np.clip(x,t[0],t[-1]));return r if r.shape[1]>1 else r[:,0]
eul=lambda x,y,z:Ro.from_euler('YXZ',np.stack(np.broadcast_arrays(np.atleast_1d(y),np.atleast_1d(x),np.atleast_1d(z)),-1),degrees=True)
REST={s:J[IX['foot_'+s]] for s in 'lr'};PEL=J[IX['pelvis']]
def pose(n,pel=0,pelr=0,sp=0,hd=0,hands=None,foot=None,footr=None,curl=(.4,.4),jaw=None,breathe=1.,clav=None,loop=False,stance=.012):
    "pel: (dx,dy,dz); pelr/sp/hd: degrees (pitch,yaw,roll); hands: {side:dict(p,d,t)}"
    f3=lambda x:np.broadcast_to(np.asarray(x,float),(n,3));c=Clip(n);W=c.W;c.loop=loop;br=np.sin(np.linspace(0,2*np.pi,n))*breathe
    pr=eul(*f3(pelr).T);W['pelvis']=pr;s_=f3(sp);h_=f3(hd)
    W['spine_lower']=pr*eul(*(s_*.3).T);W['spine_upper']=W['spine_lower']*eul(*(s_*.3).T);W['chest']=W['spine_upper']*eul(*((s_*.4)+np.outer(br,[-1.2,0,0])).T);W['neck']=W['chest']*eul(*(h_*.4).T);W['head']=W['neck']*eul(*(h_*.6+np.outer(br,[.8,0,0])).T)
    c.pel=PEL+f3(pel)+np.outer(br,[0,.002,0])-[0,.010,0];foot=foot or {};footr=footr or {}
    fp={};fr={}
    for s in 'lr':
        fr[s]=eul(*f3(footr.get(s,0)).T)*C['foot_'+s];fp[s]=REST[s]+f3(foot.get(s,0));W['thigh_'+s]=pr*C['thigh_'+s];W['shin_'+s]=pr*C['shin_'+s];W['foot_'+s]=fr[s]
    hh={}
    for s in 'lr':
        sg=1 if s=='l' else -1;h=dict((hands or {}).get(s) or {});rel=h.get('rel',True);d0=dict(p=[sg*.265,.600,.075],d=[sg*.12,-1,.28],t=[-sg*.25,.2,1.])
        for k in 'pdt':
            v=f3(h.get(k,d0[k]))
            if rel: # targets move with the chest
                v=(W['chest'].apply(v-J[IX['chest']])+pos(W,c.pel,'chest')) if k=='p' else W['chest'].apply(v)
            h[k]=v
        hh[s]=h
        for b in('upper_arm_','forearm_','hand_'):W[b+s]=W['chest']
    return finish(c,fp,fr,hh,curl,jaw)
wav=lambda n,k=1,ph=0:np.sin(np.linspace(0,2*np.pi*k,n)+ph)
def cyc(n,stride,lift,width=0,phase=0,duty=.55,back=False):
    "foot path of a gait cycle: planted part moves at constant speed, so it never slides"
    o=[]
    for i in range(n):
        p=((i/(n-1))+phase)%1
        if p<duty:q=p/duty;o.append([0,0,stride*(.5-q)])
        else:q=(p-duty)/(1-duty);s=q*q*(3-2*q);o.append([0,lift*np.sin(np.pi*q),stride*(s-.5)])
    o=np.array(o);return o*[1,1,-1 if back else 1]
CL={}
def put(name,c,group,**k):c.group=group;c.meta=k;CL[name]=c
rt=lambda name,src,group,loop=False,speed=1.,curl=(.35,.35),ev=None,**k:put(name,retarget(src,loop,speed,curl,**k),group,source='KayKit:'+src,events=ev or [])
F=1.25;fst=(.35,1.15);fb=(1.1,1.1)
def build():
    n=91;put('idle',pose(n,pel=np.stack([.006*wav(n),0*wav(n),0*wav(n)],1),sp=np.stack([2+.8*wav(n,1,.5),1.5*wav(n),0*wav(n)],1),hd=np.stack([-2+1.2*wav(n,1,1),3*wav(n,1,.6),0*wav(n)],1),foot={'l':[.012,0,.035],'r':[-.012,0,-.03]},footr={'l':[0,8,0],'r':[0,-14,0]},loop=True,curl=(.45,.45)),'locomotion')
    rt('walk','Walking_A','locomotion',True);rt('walk_back','Walking_Backwards','locomotion',True);rt('run','Running_A','locomotion',True,curl=(.9,.9));rt('strafe_left','Running_Strafe_Left','locomotion',True,curl=(.8,.8));rt('strafe_right','Running_Strafe_Right','locomotion',True,curl=(.8,.8))
    rt('sprint','Running_B','locomotion',True,1.75,curl=(1.,1.));c=CL['sprint']
    rt('jump','Jump_Full_Short','locomotion');rt('jump_long','Jump_Full_Long','locomotion');rt('land','Jump_Land','locomotion');rt('dodge_forward','Dodge_Forward','locomotion');rt('dodge_back','Dodge_Backward','locomotion');rt('dodge_left','Dodge_Left','locomotion');rt('dodge_right','Dodge_Right','locomotion')
    for nm,sg in(('turn_left',1),('turn_right',-1)):
        n=31;y=keys(n,[(0,0),(.5,45*sg),(1,90*sg)]);R=e1('y',y,degrees=True);ft={};fr={}
        for s,(a,b) in(('l',(.05,.5) if sg>0 else (.45,.95)),('r',(.45,.95) if sg>0 else (.05,.5))):
            q=np.clip((np.linspace(0,1,n)-a)/(b-a),0,1);yy=90*sg*q*q*(3-2*q);ft[s]=e1('y',yy,degrees=True).apply(REST[s])-REST[s]+np.outer(np.sin(np.pi*q)*.05,[0,1,0]);fr[s]=np.stack([0*yy,yy,0*yy],1)
        put(nm,pose(n,pel=R.apply(PEL)-PEL+[0,-.01,0],pelr=np.stack([0*y,y,0*y],1),hd=np.stack([0*y,14*sg*np.sin(np.pi*np.linspace(0,1,n)),0*y],1),foot=ft,footr=fr,breathe=0),'locomotion',root_yaw=90*sg)
    n=61;cr=dict(l=dict(p=[.21,.66,.20],d=[-.2,-.2,1],t=[-.6,.8,0]),r=dict(p=[-.21,.66,.20],d=[.2,-.2,1],t=[.6,.8,0]))
    put('crouch_idle',pose(n,pel=[0,-.17,-.045],pelr=[24,0,0],sp=np.stack([14+1.5*wav(n),0*wav(n),0*wav(n)],1),hd=[-30,0,0],hands=cr,foot={'l':[.05,0,.09],'r':[-.05,0,-.07]},footr={'l':[0,10,0],'r':[0,-16,0]},loop=True),'locomotion')
    n=31;put('crouch_walk',pose(n,pel=np.stack([.012*wav(n),-.155+.010*wav(n,2),-.03+0*wav(n)],1),pelr=np.stack([22+0*wav(n),6*wav(n),0*wav(n)],1),sp=np.stack([14+0*wav(n),-7*wav(n),0*wav(n)],1),hd=[-28,0,0],hands=cr,foot={'l':cyc(n,.26,.055)+[.03,0,.02],'r':cyc(n,.26,.055,phase=.5)+[-.03,0,.02]},loop=True,breathe=0),'locomotion',speed=.26/.55)
    # crawl on hands and knees
    n=37;ph=wav(n);hl=cyc(n,.20,.04,phase=.5);hr=cyc(n,.20,.04);kz=-.30
    put('crawl',pose(n,pel=np.stack([.012*ph,-.255+0*ph,0*ph],1),pelr=np.stack([76+0*ph,5*ph,3*ph],1),sp=np.stack([6+0*ph,-6*ph,0*ph],1),hd=[-52,0,0],hands={'l':dict(rel=False,p=hl+[.17,.115,.40],d=[.1,-.25,1],t=[-1,0,.1],pole=[.7,.6,-.6]),'r':dict(rel=False,p=hr+[-.17,.115,.40],d=[-.1,-.25,1],t=[1,0,.1],pole=[-.7,.6,-.6])},foot={'l':cyc(n,.18,.02)+[-.03,.02,-.34],'r':cyc(n,.18,.02,phase=.5)+[.03,.02,-.34]},footr={'l':[78,0,0],'r':[78,0,0]},loop=True,breathe=0,curl=(.15,.15)),'locomotion',speed=.33)
    n=25;tk=np.linspace(0,1,n);an=keys(n,[(0,0),(.16,35),(.80,345),(1,360)]);cu=keys(n,[(0,0),(.22,1),(.72,1),(1,0)]);h=PEL[1]*(1-cu)+.235*cu;pv=np.stack([0*tk,h-PEL[1]+.02*cu,0*tk],1);R=e1('x',an,degrees=True)
    ft={s:(PEL+pv+R.apply(REST[s]-PEL+np.outer(cu,[0,.40,.13])))-REST[s] for s in 'lr'}
    put('roll',pose(n,pel=pv,pelr=np.stack([an,0*an,0*an],1),sp=np.stack([62*cu,0*cu,0*cu],1),hd=np.stack([48*cu,0*cu,0*cu],1),hands={'l':dict(p=np.outer(1-cu,[.265,.60,.075])+np.outer(cu,[.13,.60,.24]),d=[-.4,-.5,.8],t=[-.5,.6,.3]),'r':dict(p=np.outer(1-cu,[-.265,.60,.075])+np.outer(cu,[-.13,.60,.24]),d=[.4,-.5,.8],t=[.5,.6,.3])},foot=ft,footr={s:np.stack([an+18*cu,0*an,0*an],1) for s in 'lr'},breathe=0,curl=(.9,.9)),'locomotion',root_distance=1.1)
    n=41;a=wav(n);put('climb',pose(n,pel=np.stack([.02*a,.02*np.abs(a),.02+0*a],1),pelr=np.stack([6+0*a,0*a,4*a],1),hd=[-22,0,0],hands={'l':dict(rel=False,p=np.stack([.15+0*a,1.13+.13*a,.36+0*a],1),d=[0,1,.25],t=[-1,0,0],pole=[.8,-.5,-.1]),'r':dict(rel=False,p=np.stack([-.15+0*a,1.13-.13*a,.36+0*a],1),d=[0,1,.25],t=[1,0,0],pole=[-.8,-.5,-.1])},foot={'l':np.stack([-.02+0*a,.13-.11*a,.17+0*a],1),'r':np.stack([.02+0*a,.13+.11*a,.17+0*a],1)},footr={'l':[-12,0,0],'r':[-12,0,0]},loop=True,breathe=0,curl=(1.,1.)),'locomotion')
    n=28;k=keys(n,[(0,0),(.2,1),(.55,.7),(1,0)]);put('stumble',pose(n,pel=np.stack([.03*k,-.05*k,.06*k],1),pelr=np.stack([16*k,8*k,6*k],1),sp=np.stack([22*k,-10*k,0*k],1),hd=np.stack([-14*k,0*k,8*k],1),hands={'l':dict(p=np.outer(1-k,[.265,.60,.075])+np.outer(k,[.36,.80,.20]),d=[.6,-.2,.6],t=[0,.7,.6]),'r':dict(p=np.outer(1-k,[-.265,.60,.075])+np.outer(k,[-.36,.74,.05]),d=[-.7,-.3,.3],t=[0,.6,.7])},foot={'l':np.stack([0*k,.0*k,.18*k],1),'r':np.stack([0*k,.05*np.sin(np.pi*np.linspace(0,1,n)),-.05*k],1)},breathe=0,curl=(.15,.15)),'locomotion')
    # combat
    n=61;a=wav(n);g=dict(l=dict(p=[.30,.82,.20],d=[.05,.55,.85],t=[-.3,1,-.2]),r=dict(p=[-.31,.74,.17],d=[-.10,.0,1],t=[.15,.95,-.05]))
    put('combat_idle',pose(n,pel=np.stack([0*a,-.090+.008*a,0*a],1),pelr=[5,-20,0],sp=np.stack([7+1.2*a,-6+0*a,0*a],1),hd=[-6,24,0],hands=g,foot={'l':[.085,0,.130],'r':[-.105,0,-.115]},footr={'l':[0,4,0],'r':[0,-38,0]},loop=True,curl=(1.,1.15)),'combat')
    rt('attack_light','1H_Melee_Attack_Slice_Horizontal','combat',False,F,fst,[[.38,'swing_start'],[.46,'hit'],[.60,'swing_end']]);rt('attack_diagonal','1H_Melee_Attack_Slice_Diagonal','combat',False,F,fst,[[.36,'swing_start'],[.44,'hit'],[.58,'swing_end']]);rt('attack_heavy','1H_Melee_Attack_Chop','combat',False,.95,fst,[[.36,'swing_start'],[.48,'hit'],[.60,'swing_end']]);rt('attack_stab','1H_Melee_Attack_Stab','combat',False,1.5,fst,[[.34,'swing_start'],[.42,'hit'],[.5,'swing_end']])
    rt('attack_two_hand','2H_Melee_Attack_Chop','combat',False,1.2,fb,[[.40,'swing_start'],[.50,'hit'],[.6,'swing_end']]);rt('attack_spin','2H_Melee_Attack_Spin','combat',False,1.5,fb,[[.30,'swing_start'],[.5,'hit'],[.72,'swing_end']])
    rt('block_idle','Blocking','combat',True,1,(1.1,1.1));rt('block_hit','Block_Hit','combat',False,1.1,(1.1,1.1));rt('parry','Block_Attack','combat',False,1.35,(1.1,1.1),[[.4,'parry']]);rt('counter','1H_Melee_Attack_Stab','combat',False,1.9,(1.1,1.15),[[.34,'swing_start'],[.42,'hit'],[.5,'swing_end']])
    rt('hit_light','Hit_A','combat');rt('hit_heavy','Hit_B','combat');rt('death','Death_B','combat');rt('knockdown','Death_A','combat');rt('recover','Lie_StandUp','combat',False,1.25);rt('throw','Throw','combat',curl=(.3,.9))
    rt('cast_bolt','Spellcast_Shoot','combat',curl=(.3,1.1),ev=[[.45,'cast']]);rt('cast_raise','Spellcast_Raise','combat',curl=(.3,1.1),ev=[[.55,'cast']]);rt('cast_channel','Spellcasting','combat',True,curl=(.2,1.1))
    n=31;k=keys(n,[(0,0),(.22,1),(.6,.8),(1,0)]);put('knockback',pose(n,pel=np.stack([0*k,-.07*k,-.10*k],1),pelr=np.stack([-16*k,0*k,0*k],1),sp=np.stack([26*k,0*k,0*k],1),hd=np.stack([10*k,0*k,0*k],1),hands={'l':dict(p=np.outer(1-k,[.265,.60,.075])+np.outer(k,[.27,.78,.30]),d=[.1,.1,1],t=[-.3,.9,0]),'r':dict(p=np.outer(1-k,[-.265,.60,.075])+np.outer(k,[-.27,.74,.30]),d=[-.1,.1,1],t=[.3,.9,0])},foot={'l':np.stack([0*k,0*k,-.03*k],1),'r':np.stack([0*k,.03*np.sin(np.pi*np.linspace(0,1,n)),-.22*k],1)},breathe=0),'combat',events=[[.05,'impact']])
    # draw from the back over the right... sword sits over the left shoulder blade, grip up at the right hand's reach
    def reach(n,ks):return dict(p=keys(n,[(t,p) for t,p,d,q in ks]),d=keys(n,[(t,d) for t,p,d,q in ks]),t=keys(n,[(t,q) for t,p,d,q in ks]),pole=[-.9,.15,-.2])
    r0=([-.265,.60,.075],[-.12,-1,.28],[.25,.2,1.]);rb=([-.215,1.085,-.115],[.15,.55,-.8],[.0,-.75,-.6]);rm=([-.36,.98,.18],[-.35,.6,.7],[.0,.75,-.65]);rg=([-.24,.70,.20],[.15,0,1],[.35,.9,-.05])
    n=31;dr=[(0,*r0),(.34,*rb),(.46,*rb),(.70,*rm),(1,*rg)];k=keys(n,[(0,0),(.4,1),(.8,.3),(1,0)]);put('draw_weapon',pose(n,sp=np.stack([4*k,-14*k,0*k],1),hd=np.stack([0*k,-10*k,0*k],1),hands={'r':reach(n,dr)},foot={'l':[.012,0,.035],'r':[-.012,0,-.03]},footr={'l':[0,8,0],'r':[0,-14,0]},breathe=0,curl=(.45,keys(n,[(0,.4),(.3,.2),(.42,1.1),(1,1.15)]))),'combat',events=[[.42,'attach_hand']])
    sh=[(0,*rg),(.30,*rm),(.56,*rb),(.68,*rb),(1,*r0)];k=keys(n,[(0,0),(.6,1),(1,0)]);put('sheathe_weapon',pose(n,sp=np.stack([4*k,-14*k,0*k],1),hd=np.stack([0*k,-10*k,0*k],1),hands={'r':reach(n,sh)},foot={'l':[.012,0,.035],'r':[-.012,0,-.03]},footr={'l':[0,8,0],'r':[0,-14,0]},breathe=0,curl=(.45,keys(n,[(0,1.15),(.62,1.1),(.72,.2),(1,.45)]))),'combat',events=[[.62,'attach_back']])
    # interaction
    rt('sit_down','Sit_Chair_Down','interaction');rt('sit_idle','Sit_Chair_Idle','interaction',True,1.);rt('sit_up','Sit_Chair_StandUp','interaction');rt('sit_floor','Sit_Floor_Idle','interaction',True);rt('lie_down','Lie_Down','interaction');rt('sleep','Lie_Idle','interaction',True);rt('pick_up','PickUp','interaction',ev=[[.45,'grab']]);rt('open_door','Interact','interaction',ev=[[.5,'use']]);rt('use_item','Use_Item','interaction');rt('cheer','Cheer','interaction',True,curl=(.9,.9))
    rt('gather','2H_Melee_Attack_Chop','interaction',True,1.1,fb,[[.5,'hit']])
    st=dict(foot={'l':[.012,0,.035],'r':[-.012,0,-.03]},footr={'l':[0,8,0],'r':[0,-14,0]})
    n=91;a=wav(n,3);b_=wav(n,2,1.);put('talk',pose(n,sp=np.stack([2+1.5*b_,4*wav(n),0*a],1),hd=np.stack([-2+3*a,6*wav(n,1,.8),2*b_],1),hands={'r':dict(p=np.stack([-.22+.02*a,.76+.035*b_,.27+.02*a],1),d=np.stack([-.15+.2*a,.35+.25*b_,.9+0*a],1),t=[.6,.7,0]),'l':dict(p=np.stack([.24+.015*b_,.68+.02*a,.22+0*a],1),d=np.stack([.1+0*a,.05+.15*a,1+0*a],1),t=[-.6,.7,0])},jaw=.05+.055*np.abs(wav(n,7))*(.6+.4*wav(n,2)),loop=True,curl=(.35+.1*a,.3+.12*b_),**st),'interaction',facial='talk')
    n=61;k=keys(n,[(0,0),(.18,1),(.82,1),(1,0)]);w=np.sin(np.linspace(0,1,n)*2*np.pi*4)*k;put('wave',pose(n,sp=np.stack([0*k,-4*k,-4*k],1),hd=np.stack([-2*k,0*k,-5*k],1),hands={'r':dict(p=np.outer(1-k,r0[0])+np.outer(k,[-.36,1.09,.14])+np.outer(w,[.045,0,0]),d=np.outer(1-k,r0[1])+np.outer(k,[-.1,1,0])+np.outer(w,[.38,0,0]),t=np.outer(1-k,r0[2])+np.outer(k,[1,.1,0]),pole=[-.8,-.6,-.1])},curl=(.4,.4-.32*k),**st),'interaction',facial='happy')
    def bite(n,reps,up):
        x=np.linspace(0,1,n)*reps%1;return np.clip(np.minimum(x/.28,(1-x)/.34),0,1)**1*(1) 
    ss=lambda x:x*x*(3-2*x)
    n=91;k=ss(bite(n,2,1));put('eat',pose(n,sp=np.stack([3+2*k,0*k,0*k],1),hd=np.stack([6*k,0*k,0*k],1),hands={'r':dict(p=np.outer(1-k,[-.17,.74,.27])+np.outer(k,[-.075,.945,.345]),d=np.outer(1-k,[.5,.2,.8])+np.outer(k,[.55,.60,-.35]),t=np.outer(1-k,[.3,.9,0])+np.outer(k,[.55,.3,.7]),pole=[-.9,-.45,.1])},jaw=.16*k**4+.05*np.abs(wav(n,9))*(1-k),loop=True,curl=(.45,.75),**st),'interaction',prop='bread')
    put('drink',pose(n,sp=np.stack([2-5*k,0*k,0*k],1),hd=np.stack([-15*k,0*k,0*k],1),hands={'r':dict(p=np.outer(1-k,[-.18,.74,.27])+np.outer(k,[-.10,.945,.350]),d=np.outer(1-k,[.4,.0,.9])+np.outer(k,[.75,.25,-.1]),t=np.outer(1-k,[.1,1,0])+np.outer(k,[.0,.75,-.65]),pole=[-.9,-.3,.1])},jaw=.07*k**3,loop=True,curl=(.45,.95),**st),'interaction',prop='mug')
    hc={'l':dict(p=[.135,.735,.300],d=[-.35,-.15,1],t=[.35,1,.1]),'r':dict(p=[-.135,.735,.300],d=[.35,-.15,1],t=[-.35,1,.1])}
    n=61;put('carry_idle',pose(n,pelr=[-3,0,0],sp=[-6,0,0],hd=[4,0,0],hands=hc,loop=True,curl=(.35,.35),**st),'interaction',prop='crate')
    n=33;a=wav(n);put('carry_walk',pose(n,pel=np.stack([.014*a,-.022+.008*wav(n,2,1.2),0*a],1),pelr=np.stack([-2+0*a,5*a,2*a],1),sp=np.stack([-6+0*a,-5*a,-2*a],1),hd=[4,0,0],hands=hc,foot={'l':cyc(n,.30,.06),'r':cyc(n,.30,.06,phase=.5)},loop=True,breathe=0,curl=(.35,.35)),'interaction',prop='crate',speed=.5)
    # three-hit combo: the strikes blended end to start
    def seq(names,cut):
        o=None
        for nme,(a0,a1) in zip(names,cut):
            c=CL[nme];i0,i1=int(a0*(c.n-1)),int(a1*(c.n-1));d={b:c.L[b].as_quat()[i0:i1+1] for b in c.L};p=c.pel[i0:i1+1]
            if o is None:o=(d,p,[0]);continue
            m=6;D0,P0,st_=o;st_.append(len(P0)-m)
            for b in D0:
                A=Ro.from_quat(D0[b][-m:]);Bq=Ro.from_quat(d[b][:m]);w=np.linspace(0,1,m);X=Ro.concatenate([slerp(A[i],Bq[i],w[i]) for i in range(m)]).as_quat();D0[b]=np.concatenate([D0[b][:-m],X,d[b][m:]])
            w=np.linspace(0,1,m)[:,None];P0=np.concatenate([P0[:-m],P0[-m:]*(1-w)+p[:m]*w,p[m:]]);o=(D0,P0,st_)
        c=Clip(len(o[1]));c.L={b:Ro.from_quat(q) for b,q in o[0].items()};c.pel=o[1];return c,o[2]
    c,s0=seq(['attack_diagonal','attack_light','attack_heavy'],[(0,.72),(.12,.72),(.10,1)]);ev=[]
    for s_,nme,(a0,a1) in zip(s0,['attack_diagonal','attack_light','attack_heavy'],[(0,.72),(.12,.72),(.10,1)]):
        for t,e in CL[nme].meta['events']:ev.append([round((s_+(t-a0)*(CL[nme].n-1))/(c.n-1),3),e])
    put('attack_combo',c,'combat',events=ev,source='KayKit: blended')
    # sprint leans harder than the source run
    c=CL['sprint'];c.L['spine_lower']=c.L['spine_lower']*e1('x',10,degrees=True);c.L['head']=c.L['head']*e1('x',-9,degrees=True)
    for c in CL.values():
        if c.loop: # close the loop exactly
            m=min(5,c.n//5);w=np.linspace(0,1,m+1)[1:]
            for b in c.L:
                q=c.L[b];e=q[-m:];c.L[b]=Ro.concatenate([q[:-m]]+[slerp(e[i],e[i]*(q[-1].inv()*q[0]),w[i]) for i in range(m)])
            c.pel[-m:]+=np.outer(w,c.pel[0]-c.pel[-1])
def world(c):
    "forward kinematics for checks"
    W={'root':ID(c.n)};P={'root':np.zeros((c.n,3))}
    for i,b in enumerate(NM):
        if b=='root':continue
        p=NM[PAR[i]];l=c.L.get(b,ID(c.n));W[b]=W[p]*l;P[b]=c.pel if b=='pelvis' else P[p]+W[p].apply(J[i]-J[PAR[i]])
    return W,P
build()
# lying and tumbling clips: rest the skinned body on the floor instead of the source rig's thinner one
_b=D['parts']['body'];_k=np.arange(0,len(_b['V']),5);_v=_b['V'][_k];_w=_b['W'][_k]
for nme in('death','knockdown','recover','lie_down','sleep','sit_floor','crawl','roll'):
    c=CL[nme];Wd,Pd=world(c);low=np.full(c.n,9.)
    for i in range(c.n):
        p=np.zeros_like(_v)
        for j_,bn in enumerate(NM):
            w=_w[:,j_]
            if w.any() and bn in Wd:p+=w[:,None]*(Wd[bn][i].apply(_v-J[j_])+Pd[bn][i])
        low[i]=p[:,1].min()-.018
    k=np.clip((PEL[1]*.86-c.pel[:,1])/(PEL[1]*.25),0,1)
    from scipy.ndimage import gaussian_filter1d
    c.pel[:,1]-=gaussian_filter1d(low*k+np.minimum(low,0)*(1-k),1.2,mode='nearest')
pickle.dump({k:dict(n=c.n,loop=c.loop,group=c.group,meta=c.meta,L={b:q.as_quat() for b,q in c.L.items()},pel=c.pel) for k,c in CL.items()},open('anim.pkl','wb'))
if __name__=='__main__':
    print(len(CL),'clips');
    for k,c in CL.items():
        W_,P_=world(c);print(k,c.n,'minfoot',round(min((P_['foot_l'][:,1]).min(),(P_['foot_r'][:,1]).min())-.089,3),'mintoe',round(min(P_['toe_l'][:,1].min(),P_['toe_r'][:,1].min())-.036,3),'nan' if any(np.isnan(q.as_quat()).any() for q in c.L.values()) else '')
