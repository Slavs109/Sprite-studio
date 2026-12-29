"""Semi-chibi humanoid base: CC0 MakeHuman hm08 mesh + CC0 targets -> 3.7-head body, shared skeleton, weights, morphs.
Space: metres, Y up, facing +Z, character's left = +X."""
import numpy as np, json, gzip, os
D=os.environ.get('MPFB_DATA','third_party/mpfb2/src/mpfb/data/')
def load_obj():
    V=[];T=[];F=[];FT=[];G=[];g=''
    for l in open(D+'3dobjs/base.obj'):
        p=l.split()
        if not p: continue
        if p[0]=='v': V.append([float(x) for x in p[1:4]])
        elif p[0]=='vt': T.append([float(x) for x in p[1:3]])
        elif p[0]=='g': g=p[1]
        elif p[0]=='f':
            q=[x.split('/') for x in p[1:]]
            F.append([int(x[0])-1 for x in q]);FT.append([int(x[1])-1 if len(x)>1 and x[1] else 0 for x in q]);G.append(g)
    return np.array(V),np.array(T),F,FT,np.array(G)
V0,UV,F,FT,G=load_obj();N=len(V0)
def tgt(name):
    d=np.zeros((N,3))
    with gzip.open(D+'targets/'+name+'.target.gz','rt') as f:
        for l in f:
            p=l.split()
            if len(p)==4 and p[0]!='#': d[int(p[0])]=[float(x) for x in p[1:]]
    return d
def both(n,part): return tgt(f'{part}/l-{n}')+tgt(f'{part}/r-{n}')
M='macrodetails/universal-male-young-'
# --- identity: athletic young man with stylised, softened features
V=V0+tgt('macrodetails/caucasian-male-young')
avg=tgt(M+'averagemuscle-averageweight');mus=tgt(M+'maxmuscle-averageweight')
V=V+avg*.2+mus*.8
for n,w in {'nose/nose-scale-horiz-decr':.55,'nose/nose-scale-depth-decr':.35,'nose/nose-point-up':.22,'nose/nose-scale-vert-decr':.6,'nose/nose-flaring-decr':.7,'nose/nose-nostrils-width-decr':.6,'nose/nose-point-width-decr':.2,'nose/nose-hump-decr':.3,
 'nose/nose-width3-decr':.3,'mouth/mouth-scale-horiz-decr':1.0,'mouth/mouth-lowerlip-height-incr':.25,'mouth/mouth-laugh-lines-out':.6,'mouth/mouth-trans-up':.15,'mouth/mouth-angles-down':.30,'mouth/mouth-lowerlip-volume-incr':.3,
 'chin/chin-height-decr':.35,'chin/chin-prominent-incr':.25,'chin/chin-width-decr':.1,'head/head-oval':.25,'head/head-fat-incr':.12,'forehead/forehead-scale-vert-incr':.0,
 'eyebrows/eyebrows-trans-down':.5,'chin/chin-bones-incr':.2}.items():
    if w: V=V+tgt(n)*w
V=V+both('eye-height2-incr','eyes')*1.2+both('eye-height1-incr','eyes')*.9+both('eye-height3-incr','eyes')*.9+both('eye-bag-decr','eyes')*.6+tgt('expression/units/caucasian/eye-left-slit')*.22+tgt('expression/units/caucasian/eye-right-slit')*.22+both('eye-corner2-up','eyes')*.25+both('cheek-volume-incr','cheek')*.2+both('ear-scale-incr','ears')*.15
# --- skeleton
def grp(name): return sorted({i for f,g in zip(F,G) if g==name for i in f})
JG={g:grp(g) for g in set(G) if g.startswith('joint-')}
RIG=json.load(open(D+'rigs/standard/rig.default.json'));RIG=RIG.get('bones',RIG)
def jpos(b,X,end='head'):
    e=RIG[b][end]
    if e['strategy']=='CUBE': return X[JG[e['cube_name']]].mean(0)
    if e['strategy']=='MEAN': return X[e['vertex_indices']].mean(0)
    return X[e['vertex_index']]
def desc(root):
    o=[root]
    for b in RIG:
        p=b
        while p and p!=root: p=RIG[p]['parent']
        if p==root and b!=root:o.append(b)
    return o
SK=[]  # name,parent,position source bone
def add(n,p,src): SK.append((n,p,src))
add('root',None,None);add('pelvis','root','spine05');add('spine_lower','pelvis','spine04');add('spine_upper','spine_lower','spine03');add('chest','spine_upper','spine02')
add('neck','chest','neck01');add('head','neck','head');add('jaw','head','jaw')
FN=[('thumb','1'),('index','2'),('middle','3'),('ring','4'),('pinky','5')]
for s,S in(('l','.L'),('r','.R')):
    add('eye_'+s,'head','eye'+S)
    add('clavicle_'+s,'chest','clavicle'+S);add('upper_arm_'+s,'clavicle_'+s,'upperarm01'+S);add('forearm_'+s,'upper_arm_'+s,'lowerarm01'+S);add('hand_'+s,'forearm_'+s,'wrist'+S)
    for f,i in FN:
        for k in(1,2,3): add(f'{f}_0{k}_{s}',f'{f}_0{k-1}_{s}' if k>1 else 'hand_'+s,f'finger{i}-{k}{S}')
    add('thigh_'+s,'pelvis','upperleg01'+S);add('shin_'+s,'thigh_'+s,'lowerleg01'+S);add('foot_'+s,'shin_'+s,'foot'+S);add('toe_'+s,'foot_'+s,'toe1-1'+S)
NM=[b[0] for b in SK];IX={n:i for i,n in enumerate(NM)};PA=[IX[b[1]] if b[1] else -1 for b in SK]
def joints(X):
    J=np.array([jpos(b[2],X) if b[2] else [0,0,0] for b in SK])
    for s,S in(('l','.L'),('r','.R')): # toe hinge = ball of the foot
        J[IX['toe_'+s]]=np.mean([jpos(f'toe{k}-1'+S,X) for k in range(1,6)],0)
    J[0]=[0,X[Bv][:,1].min(),0]
    return J
Bv=np.array(grp('body'))
J0=joints(V)
# --- weights
W=np.zeros((N,len(SK)));WJ=json.load(open(D+'rigs/standard/weights.default.json'))['weights']
MAP={}
for b in desc('head'): MAP[b]='head'
for b in desc('jaw'): MAP[b]='jaw'
MAP.update({'root':'pelvis','spine05':'pelvis','spine04':'spine_lower','spine03':'spine_upper','spine02':'chest','spine01':'chest','neck01':'neck','neck02':'neck','neck03':'neck'})
for s,S in(('l','.L'),('r','.R')):
    MAP.update({'pelvis'+S:'pelvis','breast'+S:'chest','eye'+S:'eye_'+s,'clavicle'+S:'clavicle_'+s,'shoulder01'+S:'clavicle_'+s,'upperarm01'+S:'upper_arm_'+s,'upperarm02'+S:'upper_arm_'+s,
     'lowerarm01'+S:'forearm_'+s,'lowerarm02'+S:'forearm_'+s,'wrist'+S:'hand_'+s,'upperleg01'+S:'thigh_'+s,'upperleg02'+S:'thigh_'+s,'lowerleg01'+S:'shin_'+s,'lowerleg02'+S:'shin_'+s,'foot'+S:'foot_'+s})
    for k in range(1,5): MAP[f'metacarpal{k}{S}']='hand_'+s
    for f,i in FN:
        for k in(1,2,3): MAP[f'finger{i}-{k}{S}']=f'{f}_0{k}_{s}'
    for t in range(1,6):
        for k in(1,2,3): MAP[f'toe{t}-{k}{S}']='toe_'+s
for b,l in WJ.items():
    for i,w in l: W[int(i),IX[MAP[b]]]+=w
z=W.sum(1)==0;W[z,IX['head']]=1;W/=W.sum(1,keepdims=True)
# --- semi-chibi proportions: per-bone scale around each joint, blended with the skin weights
S=.1
def axis(b,c): d=J0[IX[c]]-J0[IX[b]];return d/np.linalg.norm(d)
Ms=[np.eye(3)*S for _ in SK]
def setm(b,along,across,ax): a=np.outer(ax,ax);Ms[IX[b]]=S*(across*(np.eye(3)-a)+along*a)
Y=np.array([0,1,0.])
HEAD=2.38
for b in('pelvis','spine_lower','spine_upper'): Ms[IX[b]]=S*np.diag([.92,.60,1.0])
Ms[IX['chest']]=S*np.diag([.90,.66,.98]);Ms[IX['neck']]=S*np.diag([1.05,.95,1.05])
for b in('head','jaw','eye_l','eye_r'): Ms[IX[b]]=S*HEAD*np.diag([1.06,.93,.97])
for s in 'lr':
    setm('clavicle_'+s,.92,.98,axis('clavicle_'+s,'upper_arm_'+s))
    setm('upper_arm_'+s,.62,1.16,axis('upper_arm_'+s,'forearm_'+s));setm('forearm_'+s,.62,1.26,axis('forearm_'+s,'hand_'+s))
    for b in NM:
        if b.endswith('_'+s) and (b=='hand_'+s or b[-4]=='0'): Ms[IX[b]]=S*np.eye(3)*1.32
        if b.endswith('_'+s) and b[-4:-3]=='0': # shorter, thicker fingers
            nx=b[:-3]+str(min(3,int(b[-3])+1))+b[-2:];pv=b[:-3]+str(max(1,int(b[-3])-1))+b[-2:]
            setm(b,1.08,1.62,axis(b,nx) if nx!=b else axis(pv,b))
    setm('thigh_'+s,.60,1.08,axis('thigh_'+s,'shin_'+s));setm('shin_'+s,.60,1.22,axis('shin_'+s,'foot_'+s))
    Ms[IX['foot_'+s]]=S*np.diag([1.45,1.22,1.22]);Ms[IX['toe_'+s]]=S*np.diag([1.5,1.3,1.22])
J=np.zeros_like(J0)
for i,p in enumerate(PA):
    J[i]=J[p]+Ms[p]@(J0[i]-J0[p]) if p>=0 else J0[i]*S
Ms=np.array(Ms);T=J-np.einsum('bij,bj->bi',Ms,J0)
L=np.einsum('vb,bij->vij',W,Ms)              # linear part per vertex: also carries every morph delta
P=np.einsum('vij,vj->vi',L,V)+W@T
# --- face stylisation: smooth spatial fields; the numeric Jacobian keeps every morph delta consistent
def field(f):
    global P,J,L
    e=1e-4;A=np.stack([(f(P+e*np.eye(3)[k])-f(P-e*np.eye(3)[k]))/(2*e) for k in range(3)],-1)
    L=np.einsum('vij,vjk->vik',A,L);P=f(P);J=f(J)
def ss(x): x=np.clip(x,0,1);return x*x*(3-2*x)
hs=np.isin(np.arange(N),Bv)&(W[:,IX['head']]+W[:,IX['jaw']]>.6)
ye=J[IX['eye_l']][1];yc=P[hs][P[hs][:,2]>.12][:,1].min();ZF=P[hs][:,2].max()
def face(X):
    X=X.copy();x,y,z=X.T;t=np.clip((ye-y)/(ye-yc),0,None);fr=ss((z+.02)/.12)
    lift=np.where(t<=1,FC*(ye-y),FC*(ye-yc)*(1-ss((yc-y)/.085)))*(t>0)
    side=np.exp(-((y-(ye-.055))/.055)**2)*ss((z-.02)/.1)            # full cheeks
    chin=ss((t-.45)/.6)*(t<1.35)*ss((z-.02)/.08)
    up=ss((y-ye)/.12)
    X[:,0]=x*(1+.09*side-.12*chin+.045*up);X[:,1]=y+lift;X[:,2]=z-.10*np.clip(z-.06,0,None)*ss(t)*.5
    return X
FC=.20
field(face)
EYE=2.0
for s,sx in(('l',1),('r',-1)):
    c=J[IX['eye_'+s]].copy()
    def eye(X,c=c,sx=sx):
        d=(X-c)/np.array([.150,.150,.20]);d[:,1]*=np.where(X[:,1]<c[1],1.45,1);q=np.sqrt((d**2).sum(1));k=(1-ss(q))[:,None]
        # the inner side fades sooner so the nose bridge keeps its width
        k=k*(1-.75*ss((-sx*(X[:,0]-c[0])-.030)/.034))[:,None]
        return X+k*((X-c)*(np.array([EYE*.96,EYE*1.16,EYE*.70])-1)+np.array([sx*.006,-.004,-.012])+np.c_[0*k,.26*sx*(X[:,:1]-c[0]),0*k])
    field(eye)
def snout(X):
    X=X.copy();c=NT;d=(X-c)/np.array([.035,.045,.05]);k=1-ss(np.sqrt((d**2).sum(1)));X[:,0]*=1-.16*k;X[:,2]-=.022*k;return X
fv=Bv[hs[Bv]];NT=P[fv[np.argmax(P[fv,2]-abs(P[fv,0])*9)]].copy()
field(snout)
# relax the creases under the eyes and beside the mouth
nb=[set() for _ in range(N)]
for f,g in zip(F,G):
    if g=='body':
        for k in range(len(f)): nb[f[k]].update((f[k-1],f[(k+1)%len(f)]))
fz=[i for i in fv if P[i,2]>.03]
def gau(c,r): return np.exp(-(((P-np.array(c))/np.array(r))**2).sum(1))
el=J[IX['eye_l']];rel=np.zeros(N)
for sx in(1,-1):
    rel=np.maximum(rel,gau([sx*(el[0]+.006),el[1]-.095,el[2]+.01],[.075,.036,.09]))
    rel=np.maximum(rel,.8*gau([sx*.062,NT[1]-.035,NT[2]-.05],[.045,.05,.07]))
    rel=np.maximum(rel,.6*gau([sx*.02,el[1]+.045,el[2]+.03],[.06,.04,.07]))
for sx in(1,-1):
    q=np.sqrt(((P[:,0]-sx*el[0])/.056)**2+((P[:,1]-el[1])/.047)**2)
    ring=ss((q-1.12)/.4)*(1-ss((q-2.4)/1.2))*ss((P[:,2]-.10)/.06)*ss((abs(P[:,0])-.022)/.014)
    rel=np.maximum(rel,ring)
rel*=1-np.clip(1.6*gau([0,NT[1]-.075,NT[2]-.02],[.050,.030,.06]),0,1);rel=np.clip(rel*1.3,0,1)
for _ in range(60):
    Q=P.copy()
    for i in fz:
        if rel[i]>.03: Q[i]=P[i]+rel[i]*.6*(P[list(nb[i])].mean(0)-P[i])
    P=Q
# full cheeks, soft brow, and skin kept clear of the eyeballs
for sx in(1,-1):
    k=gau([sx*.105,NT[1]-.030,.17],[.050,.060,.07])*np.isin(np.arange(N),fv);P+=k[:,None]*np.array([sx*.017,0,.017])
    k=gau([sx*.07,el[1]+.075,.23],[.075,.035,.07])*np.isin(np.arange(N),fv);P[:,2]+=k*.010
jw=W[:,IX['jaw']];lipz=fv[(abs(P[fv,1]-(NT[1]-.068))<.022)&(P[fv,2]>NT[2]-.06)&(abs(P[fv,0])<.055)]
bx=np.linspace(-.036,.036,13);gu=[];gl=[]
for x in bx:
    n_=lipz[abs(P[lipz,0]-x)<.006];gu.append(P[n_[jw[n_]<.4],1].min());gl.append(P[n_[jw[n_]>=.4],1].max())
gu=np.array(gu);gl=np.array(gl);print('lip gap mm',((gu-gl)*1000).round(1))
gp=np.interp(abs(P[lipz,0]),bx[6:],np.maximum((gu-gl)+(gu-gl)[::-1],0)[6:]/2,right=0)+.0006
up=jw[lipz]<.4;ed=np.interp(P[lipz,0],bx,(gu+gl)/2);fo=1-ss((abs(P[lipz,1]-ed)-.006)/.016)
P[lipz,1]+=np.where(up,-.6,.4)*gp*fo
EV={s:P[np.array(grp(f'helper-{s}-eye'))].copy() for s in 'lr'}
for s in 'lr':
    e=EV[s];q=e[e[:,2]>e[:,2].mean()];x=np.linalg.lstsq(np.c_[2*q,np.ones(len(q))],(q**2).sum(1),rcond=None)[0];c=x[:3];rr=np.sqrt(x[3]+c@c)
    d=P[fv]-c;l=np.linalg.norm(d,axis=1);out=(l<rr+.0065)&(d[:,2]>rr*.52)&(l>rr*.6)
    lid=np.sqrt((d[:,0]/.052)**2+((d[:,1]-.12*abs(d[:,0]))/.031)**2)>.98
    near=(l<rr+.045)&(l>rr*.80)&(d[:,2]>rr*.35)&(np.sqrt((d[:,0]/.056)**2+(d[:,1]/.046)**2)<1.30);jx=fv[near&~(out&lid)];P[jx]=c+d[near&~(out&lid)]/l[near&~(out&lid)][:,None]*np.clip(l[near&~(out&lid)],rr-.004,rr+.003)[:,None]
    ix=fv[out&lid];P[ix]=c+d[out&lid]/l[out&lid][:,None]*(rr+.0065)
nose=P[fv[np.argmax(P[fv,2]-abs(P[fv,0])*9)]].copy()
floor=P[Bv][:,1].min();P[:,1]-=floor;J[:,1]-=floor;J[0]=0
for q in EV:EV[q][:,1]-=floor
nose[1]-=floor;NT=NT-np.array([0,floor,0])
EYEC={};EYER={}
eyeV={s:np.array(grp(f'helper-{s}-eye')) for s in 'lr'}
for s in 'lr':
    e=EV[s];q=e[e[:,2]>e[:,2].mean()];A=np.c_[2*q,np.ones(len(q))];x=np.linalg.lstsq(A,(q**2).sum(1),rcond=None)[0]
    EYEC[s]=x[:3];EYER[s]=float(np.sqrt(x[3]+x[:3]@x[:3]));J[IX['eye_'+s]]=EYEC[s]
def eyeball(s,nu=24,nv=14):
    "sphere with its pole on the pupil; ring angles bunch up at the iris"
    a=np.concatenate([np.linspace(0,.62,nv//2+1)[1:],np.linspace(.62,1.32,nv//2+1)[1:]]);V=[[0,0,1]];Fc=[]
    for t in a:
        for u in range(nu): h=2*np.pi*u/nu;V.append([np.sin(t)*np.cos(h),np.sin(t)*np.sin(h),np.cos(t)])
    V=np.array(V);ang=np.arccos(np.clip(V[:,2],-1,1));V[:,2]+=.028*np.clip(1-(ang/.60)**2,0,1)
    for u in range(nu):
        Fc.append([0,1+u,1+(u+1)%nu])
        for k in range(len(a)-1): b=1+k*nu;Fc.append([b+u,b+nu+u,b+nu+(u+1)%nu,b+(u+1)%nu])
    return V*EYER[s]+EYEC[s],Fc,ang
H=P[Bv][:,1].max();hv=Bv[W[Bv][:,IX['head']]+W[Bv][:,IX['jaw']]>.6];front=hv[abs(P[hv,0])<.012];
def mor(d): return np.einsum('vij,vj->vi',L,d)
E_='expression/units/caucasian/'
if __name__=='__main__':
    chin=P[hv][:,1].min();print('height',H,'chin',chin,'r',EYER,EYEC,'heads',H/(H-chin));print('nose',nose);print({n:J[IX[n]].round(3).tolist() for n in NM if n.endswith('_l') or '_' not in n})
    print(len(Bv),sum(1 for g in G if g=='body'),P[Bv].min(0),P[Bv].max(0))
