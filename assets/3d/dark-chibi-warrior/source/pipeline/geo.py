"""Polygon toolkit: garments are cut from the body's own fitting surfaces, so skin weights and body morphs come with them."""
import numpy as np
from scipy.spatial import cKDTree
import base as B
from base import P,W as W0,F as F0,G as G0,J as J0,NM as NM0,SK,PA,mor,tgt,both,M,N,ss,H
R=lambda *a:np.array(a,float)
# ---------- full skeleton: base joints + twist, cloth, hair, brow and socket joints
EX=[]
def ex(n,p,pos): EX.append((n,p,np.array(pos,float)))
j=lambda n:J0[B.IX[n]]
for s,x in(('l',1),('r',-1)):
    ex('upper_arm_twist_'+s,'upper_arm_'+s,j('upper_arm_'+s)+.35*(j('forearm_'+s)-j('upper_arm_'+s)));ex('forearm_twist_'+s,'forearm_'+s,j('forearm_'+s)+.6*(j('hand_'+s)-j('forearm_'+s)))
    ex('thigh_twist_'+s,'thigh_'+s,j('thigh_'+s)+.35*(j('shin_'+s)-j('thigh_'+s)));ex('brow_'+s,'head',j('eye_'+s)+R(0,.06,.03));ex('hair_'+s,'head',[x*.15,1.20,.10]);ex('coat_'+s,'pelvis',[x*.13,.65,0])
    ex('hand_socket_'+s,'hand_'+s,j('hand_'+s))   # moved to the palm below
    ex('back_socket_'+s,'chest',[x*.09,.90,-.15]);ex('hip_socket_'+s,'pelvis',[x*.17,.63,.03]);ex('shoulder_socket_'+s,'clavicle_'+s,j('upper_arm_'+s)+R(0,.05,0))
ex('hair_front','head',[0,1.36,.17]);ex('hair_back','head',[0,1.22,-.13]);ex('skirt_front','pelvis',[0,.64,.12]);ex('skirt_back','pelvis',[0,.64,-.12]);ex('belt_socket','pelvis',[.0,.64,-.14]);ex('head_socket','head',[0,1.39,.06])
CY=[.93,.75,.56,.38]
for c,x in(('l',.15),('c',0),('r',-.15)):
    for k in range(4): ex(f'cape_{c}_0{k+1}','chest' if k==0 else f'cape_{c}_0{k}',[x*(1+.35*k),CY[k],-.12-.03*k])
for s in 'lr': # palm centre
    e=[e for e in EX if e[0]=='hand_socket_'+s][0];e[2][:]=.42*j('hand_'+s)+.58*j('middle_01_'+s)
NM=NM0+[e[0] for e in EX];IX={n:i for i,n in enumerate(NM)};PAR=list(PA)+[IX[e[1]] for e in EX];J=np.vstack([J0,[e[2] for e in EX]]);NB=len(NM)
W=np.zeros((N,NB));W[:,:len(NM0)]=W0
def par(X,a,b): d=J[IX[b]]-J[IX[a]];return ((X-J[IX[a]])@d)/(d@d)
def split(w,X):
    w=w.copy()
    for s in 'lr':
        t=par(X,'upper_arm_'+s,'forearm_'+s);k=1-ss((t-.05)/.7);a=w[:,IX['upper_arm_'+s]]*k;w[:,IX['upper_arm_twist_'+s]]+=a;w[:,IX['upper_arm_'+s]]-=a
        t=par(X,'forearm_'+s,'hand_'+s);k=ss((t-.3)/.7);a=w[:,IX['forearm_'+s]]*k;w[:,IX['forearm_twist_'+s]]+=a;w[:,IX['forearm_'+s]]-=a
        t=par(X,'thigh_'+s,'shin_'+s);k=1-ss((t-.05)/.7);a=w[:,IX['thigh_'+s]]*k;w[:,IX['thigh_twist_'+s]]+=a;w[:,IX['thigh_'+s]]-=a
    return w
W=split(W,P)
# ---------- body morphs shared by every garment
MACRO='macrodetails/universal-male-young-'
_b=tgt(MACRO+'averagemuscle-averageweight')*.2+tgt(MACRO+'maxmuscle-averageweight')*.8
BODY={'body_heavy':mor(tgt(MACRO+'averagemuscle-maxweight')-tgt(MACRO+'averagemuscle-averageweight'))*.75,'body_slim':mor(tgt(MACRO+'minmuscle-averageweight')*.6+tgt(MACRO+'averagemuscle-minweight')*.4-_b)*.85,
 'body_muscular':mor(tgt(MACRO+'maxmuscle-maxweight')-_b)*.5}
for k,d in BODY.items(): # proportions only: the head keeps its own controls, feet stay on the floor
    d*=(1-np.clip(W[:,IX['head']]+W[:,IX['jaw']]+W[:,IX['eye_l']]+W[:,IX['eye_r']],0,1))[:,None]*ss((P[:,1]-.01)/.09)[:,None]
    d[:,1]*=.4
# the source targets have a few stray vertices; smooth every body delta over its own surface
from scipy.sparse import csr_matrix as _csr
_r=[];_c=[]
for f in F0:
    for q in range(len(f)):_r+=[f[q],f[q]];_c+=[f[q-1],f[(q+1)%len(f)]]
_A=_csr((np.ones(len(_r)),(_r,_c)),(N,N));_A=_csr(_A.multiply(1/np.maximum(np.asarray(_A.sum(1)),1)))
for k in BODY:
    d=BODY[k]
    for _ in range(4):
        m=_A@d;e=np.linalg.norm(d-m,axis=1);bad=e>np.maximum(.0025,.35*np.linalg.norm(m,axis=1));d=np.where(bad[:,None],m,d)
    for _ in range(10):d=.5*d+.5*(_A@d)
    BODY[k]=d
# ---------- geometry
class Geo:
    def __init__(s,V,F,W=None,D=None,m='cloth',FM=None,X=None):
        s.V=np.array(V,float);s.F=[tuple(int(i) for i in f) for f in F];n=len(s.V);s.W=np.zeros((n,NB)) if W is None else W;s.D={k:np.zeros((n,3)) for k in BODY} if D is None else D
        s.FM=list(FM) if FM is not None else [m]*len(s.F);s.X=X or {}
    def copy(s): return Geo(s.V.copy(),list(s.F),s.W.copy(),{k:d.copy() for k,d in s.D.items()},FM=list(s.FM),X={k:x.copy() for k,x in s.X.items()})
    def take(s,ix): return s.V[ix],s.W[ix],{k:d[ix] for k,d in s.D.items()},{k:x[ix] for k,x in s.X.items()}
    def compact(s):
        u=sorted({i for f in s.F for i in f});r=-np.ones(len(s.V),int);r[u]=range(len(u));V,W,D,X=s.take(u);return Geo(V,[tuple(r[i] for i in f) for f in s.F],W,D,FM=s.FM,X=X)
    def keep(s,fn): 
        k=[i for i,f in enumerate(s.F) if fn(i,f)];g=s.copy();g.F=[s.F[i] for i in k];g.FM=[s.FM[i] for i in k];return g.compact()
    def clip(s,q):
        "keep the part where q>0, cutting faces exactly on the line"
        q=np.asarray(q,float);q=np.where(abs(q)<1e-5,1e-5,q);V=list(s.V);new=[];cut={};F=[];FM=[]
        def c(a,b):
            k=(min(a,b),max(a,b))
            if k not in cut: a,b=k;cut[k]=len(s.V)+len(new);new.append((a,b,q[a]/(q[a]-q[b])))
            return cut[k]
        for f,m in zip(s.F,s.FM):
            o=[]
            for i in range(len(f)):
                a,b=f[i],f[(i+1)%len(f)]
                if q[a]>0:o.append(a)
                if (q[a]>0)!=(q[b]>0):o.append(c(a,b))
            if len(o)>2:F.append(tuple(o));FM.append(m)
        if new:
            a,b,t=[np.array(x) for x in zip(*new)];a=a.astype(int);b=b.astype(int);t=t[:,None];mix=lambda A:np.concatenate([A,A[a]*(1-t)+A[b]*t]) if A.ndim==2 else np.concatenate([A,A[a]*(1-t[:,0])+A[b]*t[:,0]])
            g=Geo(mix(s.V),F,mix(s.W),{k:mix(d) for k,d in s.D.items()},FM=FM,X={k:mix(x) for k,x in s.X.items()})
        else: g=Geo(s.V,F,s.W,s.D,FM=FM,X=s.X)
        g=g.compact();return g.weld(2e-4)
    def weld(s,e):
        t=cKDTree(s.V);r=np.arange(len(s.V))
        for a,b in sorted(t.query_pairs(e)): r[b]=min(r[b],r[a])
        F=[];FM=[]
        for f,m in zip(s.F,s.FM):
            o=[]
            for i in f:
                i=r[i]
                if not o or o[-1]!=i:o.append(int(i))
            if len(o)>1 and o[0]==o[-1]:o.pop()
            if len(set(o))>2:F.append(tuple(o));FM.append(m)
        g=s.copy();g.F=F;g.FM=FM;return g.compact()
    def nb(s):
        n=[set() for _ in s.V]
        for f in s.F:
            for i in range(len(f)): n[f[i]].update((f[i-1],f[(i+1)%len(f)]))
        return n
    def edges(s):
        e={}
        for fi,f in enumerate(s.F):
            for i in range(len(f)): e.setdefault((min(f[i],f[(i+1)%len(f)]),max(f[i],f[(i+1)%len(f)])),[]).append((f[i],f[(i+1)%len(f)]))
        return e
    def loops(s):
        nx={v[0][0]:v[0][1] for v in s.edges().values() if len(v)==1};out=[]
        while nx:
            a=next(iter(nx));l=[a];b=nx.pop(a)
            while b!=a and b in nx:l.append(b);b=nx.pop(b)
            if len(l)>5:out.append(l)
        return out
    def relax(s,n=5,k=.5,mask=None,taubin=False,w=True):
        nb=s.nb();bd={i for l in s.loops() for i in l};lp={i:(l[(q-1)],l[(q+1)%len(l)]) for l in s.loops() for q,i in enumerate(l)}
        r=[];c=[]
        for i,x in enumerate(nb):
            x=lp[i] if i in lp else x
            for y in x:r.append(i);c.append(y)
        from scipy.sparse import csr_matrix
        A=csr_matrix((np.ones(len(r)),(r,c)),(len(nb),len(nb)));A=csr_matrix(A.multiply(1/np.maximum(np.asarray(A.sum(1)),1)))
        m=np.ones(len(s.V)) if mask is None else np.asarray(mask,float);m=m[:,None]
        for q in range(n):
            s.V=s.V+m*k*(A@s.V-s.V)
            if taubin:s.V=s.V-m*(k*1.03)*(A@s.V-s.V)
            if w:
                s.W=s.W+m*k*(A@s.W-s.W)
                for d in s.D:s.D[d]=s.D[d]+m*k*(A@s.D[d]-s.D[d])
        return s
    def normals(s):
        n=np.zeros_like(s.V)
        for f in s.F:
            p=s.V[list(f)];a=np.zeros(3)
            for i in range(1,len(f)-1):a+=np.cross(p[i]-p[0],p[i+1]-p[0])
            for i in f:n[i]+=a
        return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
    def offset(s,d): s.V=s.V+s.normals()*np.broadcast_to(np.asarray(d,float).reshape(-1,1) if np.ndim(d) else d,(len(s.V),1));return s
    def sub(s):
        e=s.edges();ek={k:len(s.V)+i for i,k in enumerate(e)};fc=len(s.V)+len(e);ea=np.array(list(e));
        def ext(A):
            fa=np.array([A[list(f)].mean(0) for f in s.F]);return np.concatenate([A,(A[ea[:,0]]+A[ea[:,1]])/2,fa])
        F=[];FM=[]
        for i,(f,m) in enumerate(zip(s.F,s.FM)):
            n=len(f);g=[ek[(min(f[q],f[(q+1)%n]),max(f[q],f[(q+1)%n]))] for q in range(n)]
            for q in range(n):F.append((f[q],g[q],fc+i,g[q-1]));FM.append(m)
        g=Geo(ext(s.V),F,ext(s.W),{k:ext(d) for k,d in s.D.items()},FM=FM,X={k:ext(x) for k,x in s.X.items()});g.relax(1,.5);return g
    def hem(s,t=.004,depth=.018,m=None,loops=None):
        "turn every open edge inward so cloth and plate show real thickness"
        nr=s.normals()
        for l in (loops if loops is not None else s.loops()):
            c=np.array(l);nbv=s.nb();inn=np.array([s.V[[k for k in nbv[i] if k not in set(l)] or [i]].mean(0) for i in l])-s.V[c];inn/=np.maximum(np.linalg.norm(inn,axis=1,keepdims=True),1e-9)
            b=len(s.V);a=s.V[c]-nr[c]*t;d=a+inn*depth-nr[c]*t*.3;n=len(l)
            s.V=np.concatenate([s.V,a,d]);s.W=np.concatenate([s.W,s.W[c],s.W[c]]);s.D={k:np.concatenate([x,x[c],x[c]]) for k,x in s.D.items()};s.X={k:np.concatenate([x,x[c],x[c]]) for k,x in s.X.items()}
            nr=np.concatenate([nr,nr[c],nr[c]])
            for q in range(n):
                r=(q+1)%n;s.F+=[(l[r],l[q],b+q,b+r),(b+r,b+q,b+n+q,b+n+r)];s.FM+=[m or s.FM[0]]*2
        return s
    def fit(s,src,k=6,smooth=0,only=None):
        "take weights and body morphs from the nearest surface points"
        d,i=cKDTree(src.V).query(s.V,k);w=1/(d+2e-3)**2;w/=w.sum(1,keepdims=True);s.W=np.einsum('nk,nkb->nb',w,src.W[i]);s.D={**{q:x for q,x in s.D.items() if q not in BODY},**{q:np.einsum('nk,nkb->nb',w,x[i]) for q,x in src.D.items()}};return s
    def rigid(s,b): s.W=np.zeros((len(s.V),NB));(b:=b if isinstance(b,dict) else {b:1});[s.W.__setitem__((slice(None),IX[k]),v) for k,v in b.items()];return s
    def mv(s,M=None,t=(0,0,0)): s.V=(s.V@np.asarray(M).T if M is not None else s.V)+np.array(t);return s
    def flip(s): s.F=[f[::-1] for f in s.F];return s
    def mat(s,m): s.FM=[m+('~' if x.endswith('~') else '') for x in s.FM];return s
    def mirror(s):
        g=s.copy();g.V[:,0]*=-1;g.F=[f[::-1] for f in g.F];w=g.W.copy()
        for n,i in IX.items():
            o=n[:-2]+('_r' if n.endswith('_l') else '_l') if n[-2:] in('_l','_r') else n.replace('cape_l','cape_Q').replace('cape_r','cape_l').replace('cape_Q','cape_r')
            w[:,IX[o]]=s.W[:,i]
        g.W=w
        for k in g.D:g.D[k]=g.D[k]*R(-1,1,1)
        return g
def join(*gs):
    gs=[g for g in gs if len(g.F)];V=[];F=[];FM=[];o=0
    for g in gs:V.append(g.V);F+=[tuple(i+o for i in f) for f in g.F];FM+=g.FM;o+=len(g.V)
    return Geo(np.concatenate(V),F,np.concatenate([g.W for g in gs]),{k:np.concatenate([g.D.get(k,np.zeros_like(g.V)) for g in gs]) for k in sorted({k for g in gs for k in g.D})},FM=FM,X={k:np.concatenate([g.X.get(k,np.full(len(g.V),-1.)) for g in gs]) for k in('tu','tv','ts')})
def src(name):
    f=[f for f,g in zip(F0,G0) if g==name];g=Geo(P,f,W,{k:d for k,d in BODY.items()});c=g.compact();c.X=fields(c.V,c.W);return c
def fields(V,w):
    X={'y':V[:,1].copy()}
    for s in 'lr':
        a=sum(w[:,IX[n+s]] for n in('upper_arm_','upper_arm_twist_','forearm_','forearm_twist_','hand_'))+sum(w[:,IX[n]] for n in NM if n[-4:-3]=='0' and n.endswith('_'+s) and 'cape' not in n)
        t1=par(V,'upper_arm_'+s,'forearm_'+s);t2=1+par(V,'forearm_'+s,'hand_'+s);wf=sum(w[:,IX[n+s]] for n in('forearm_','forearm_twist_','hand_'))
        t=np.where(t1<.75,t1,np.where((t2>1.25)|(wf>.6),t2,np.minimum(np.maximum(t1,t2),1.25)));t=np.where((wf>.5)&(t2<1.25),np.clip(t2,.8,None),t)
        X['a'+s]=-1+(t+1)*np.clip(a*2.0,0,1)
    X['a']=np.maximum(X['al'],X['ar']);return X
# ---------- primitives
def frame(t):
    t=t/np.linalg.norm(t);u=np.cross(t,[0,1,0] if abs(t[1])<.9 else [1,0,0]);u/=np.linalg.norm(u);return u,np.cross(t,u)
def tube(pts,r,sides=6,closed=False,m='steel',cap=True,flat=1.0,up=None):
    pts=np.array(pts,float);n=len(pts);r=np.broadcast_to(r,(n,)) if np.ndim(r)<2 else r;V=[];F=[]
    tg=np.array([pts[(i+1)%n]-pts[i-1] if closed else pts[min(i+1,n-1)]-pts[max(i-1,0)] for i in range(n)]);u=None
    for i in range(n):
        t=tg[i]/max(np.linalg.norm(tg[i]),1e-9)
        if up is not None:
            v=np.array(up[i] if np.ndim(up)>1 else up,float);v=v-t*(v@t);v/=np.linalg.norm(v);u=np.cross(v,t)
        elif u is None:u,v=frame(t)
        else:u=u-t*(u@t);u/=np.linalg.norm(u);v=np.cross(t,u)
        for k in range(sides):a=2*np.pi*(k+.5)/sides;V.append(pts[i]+r[i]*(np.cos(a)*u+flat*np.sin(a)*v))
    for i in range(n if closed else n-1):
        for k in range(sides):a,b=i*sides+k,i*sides+(k+1)%sides;c,d=((i+1)%n)*sides+k,((i+1)%n)*sides+(k+1)%sides;F.append((a,b,d,c))
    if cap and not closed:F.append(tuple(range(sides))[::-1]);F.append(tuple(range((n-1)*sides,n*sides)))
    if (closed or m=='cord') and np.max(r)<.0075:m+='~'
    g=Geo(V,F,m=m,X={'tu':np.array([abs(2*k/sides-1) for i in range(n) for k in range(sides)]),'tv':np.array([i/max(1,n-1) for i in range(n) for k in range(sides)]),'ts':np.full(len(V),(hash((round(float(pts[0][0]),4),round(float(pts[-1][1]),4)))%8)/1.)});return fixwind(g)
def fixwind(g):
    v=0
    for f in g.F:
        p=g.V[list(f)]
        for i in range(1,len(f)-1):v+=np.dot(p[0],np.cross(p[i],p[i+1]))
    return g if v>0 else g.flip()
def lathe(prof,sides=16,m='steel',axis='y'):
    V=[];F=[];n=len(prof)
    for r,y in prof:
        for k in range(sides):a=2*np.pi*k/sides;V.append([r*np.cos(a),y,r*np.sin(a)])
    for i in range(n-1):
        for k in range(sides):a,b=i*sides+k,i*sides+(k+1)%sides;F.append((a,b,b+sides,a+sides))
    if prof[0][0]>1e-4:F.append(tuple(range(sides)))
    if prof[-1][0]>1e-4:F.append(tuple(range((n-1)*sides,n*sides))[::-1])
    g=Geo(V,F,m=m).weld(1e-6)
    if axis=='z':g.V=g.V[:,[0,2,1]]
    return fixwind(g)
def box(sx,sy,sz,bev=.12,m='leather'):
    "bevelled box"
    b=min(sx,sy,sz)*bev;V=[];ix={}
    for a in(-1,1):
        for c in(-1,1):
            for d in(-1,1):
                for q in range(3):p=[sx*a,sy*c,sz*d];p=[p[k]-(b*[a,c,d][k] if k!=q else 0) for k in range(3)];ix[(a,c,d,q)]=len(V);V.append(p)
    F=[]
    for q in range(3):
        o=[k for k in range(3) if k!=q]
        for sg in(-1,1):
            r=[]
            for a,c in((-1,-1),(1,-1),(1,1),(-1,1)):t=[0,0,0];t[q]=sg;t[o[0]]=a;t[o[1]]=c;r.append(ix[(*t,q)])
            F.append(tuple(r))
    for q in range(3):
        o=[k for k in range(3) if k!=q]
        for a in(-1,1):
            for c in(-1,1):
                k=[]
                for d in(-1,1):t=[0,0,0];t[q]=d;t[o[0]]=a;t[o[1]]=c;k.append((ix[(*t,o[0])],ix[(*t,o[1])]))
                F.append((k[0][0],k[0][1],k[1][1],k[1][0]))
    for a in(-1,1):
        for c in(-1,1):
            for d in(-1,1):F.append(tuple(ix[(a,c,d,q)] for q in range(3)))
    g=Geo(V,F,m=m);o=[]
    for f in g.F:
        p=g.V[list(f)];n=np.cross(p[1]-p[0],p[2]-p[0]);o.append(f if n@p.mean(0)>0 else f[::-1])
    g.F=o;return g
def grid(fn,nu,nv,m='cloth',closeu=False):
    V=[fn(u/(nu if closeu else nu-1),v/(nv-1)) for v in range(nv) for u in range(nu)];F=[]
    for v in range(nv-1):
        for u in range(nu if closeu else nu-1):a=v*nu+u;b=v*nu+(u+1)%nu;F.append((a,b,b+nu,a+nu))
    return Geo(V,F,m=m)
def solid(g,t,m=None):
    "give an open sheet a back face and an edge"
    n=g.normals();k=len(g.V);h=g.copy();h.V=g.V-n*t;lp=g.loops();o=Geo(np.concatenate([g.V,h.V]),g.F+[tuple(i+k for i in f[::-1]) for f in g.F],np.concatenate([g.W,g.W]),{q:np.concatenate([d,d]) for q,d in g.D.items()},FM=g.FM+[(m or x)+('~' if x in('steel','steel_dark') else '') for x in g.FM])
    for l in lp:
        for i in range(len(l)):a,b=l[i],l[(i+1)%len(l)];o.F.append((b,a,a+k,b+k));o.FM.append(g.FM[0])
    return o
def rot(ax,deg):
    ax=np.array(ax,float);ax/=np.linalg.norm(ax);a=np.radians(deg);K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]);return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K
def basis(x,y,z): return np.array([x,y,z],float).T
def look(n,up=(0,1,0)):
    n=np.array(n,float);n/=np.linalg.norm(n);x=np.cross(up,n);x/=np.linalg.norm(x);return basis(x,np.cross(n,x),n)
def noise(X,f=1.,seed=0):
    r=np.random.RandomState(seed);o=np.zeros(len(X))
    for k in range(7):d=r.normal(size=3);d/=np.linalg.norm(d);o+=np.sin(X@d*f*r.uniform(.6,1.6)+r.uniform(0,6.28))
    return o/3.5
