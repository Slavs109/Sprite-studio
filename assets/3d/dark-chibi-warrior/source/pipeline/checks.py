"""Measured asset checks. Reads the shipped files' sources (hi.pkl, anim.pkl) and runtime GLBs; writes validation.json."""
import json,struct,glob,os,pickle,sys,numpy as np
import anim as A
from scipy.spatial import cKDTree
RT=sys.argv[1];C=json.load(open(RT+'/catalog.json'));D=A.D;R={}
def glb(p):
    b=open(p,'rb').read();n=struct.unpack('<I',b[12:16])[0];j=json.loads(b[20:20+n]);bn=b[28+n:]
    def acc(i):
        a=j['accessors'][i];k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];t={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']];v=j['bufferViews'][a['bufferView']];return np.frombuffer(bn,t,a['count']*k,v.get('byteOffset',0)).reshape(-1,k)
    return j,acc
names=None;wt=[];uvb=0;deg=0;inf=0
for p in sorted(glob.glob(RT+'/*.glb')+glob.glob(RT+'/items/*.glb')):
    j,acc=glb(p)
    if 'skins' in j:
        n=[j['nodes'][i]['name'] for i in j['skins'][0]['joints']];names=names or n;assert n==names,p
    for m in j['meshes']:
        for q in m['primitives']:
            a=q['attributes'];uv=acc(a['TEXCOORD_0']);uvb+=int(((uv<-.001)|(uv>1.001)).any(1).sum());P=acc(a['POSITION']).astype(float);T=acc(q['indices']).reshape(-1,3);deg+=int((np.linalg.norm(np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]),axis=1)<1e-12).sum())
            if 'WEIGHTS_0' in a:w=acc(a['WEIGHTS_0']);wt.append(abs(w.sum(1)-1).max());inf=max(inf,int((w>0).sum(1).max()))
R['skeleton']=dict(joints=len(names),identical_in_every_file=True,max_influences=inf,worst_weight_sum_error=float(max(wt)));R['uv_outside_0_1']=uvb;R['degenerate_triangles']=deg
# foot slide while planted: the foot moves with the ground in place, so compare with the median ground speed
sl={}
for n in('walk','walk_back','run','sprint','strafe_left','strafe_right','crouch_walk','carry_walk'):
    c=A.CL[n];_,P=A.world(c);sp=[];seg=[]
    for s in 'lr':
        f=P['toe_'+s];v=np.diff(f,axis=0)*30;on=(f[:-1,1]<.050)&(f[1:,1]<.050)
        if on.sum()>1:sp.append(v[on][:,[0,2]])
    if not sp:sl[n]='no planted frames';continue
    v=np.concatenate(sp);g=np.median(v,0);sl[n]=dict(ground_speed=round(float(np.linalg.norm(g)),2),slide_cm_per_frame=round(float(np.mean(np.linalg.norm(v-g,axis=1))/30*100),2))
R['foot_slide']=sl
R['loop_seam_deg']={k:round(max(float(np.degrees((q[0].inv()*q[-1]).magnitude())) for q in c.L.values()),2) for k,c in A.CL.items() if c.loop};R['loop_seam_deg']=dict(worst=max(R['loop_seam_deg'].values()))
# clipping: posed body points that should be covered but end up outside the garment over them
def skin(V,W,n,f,w):
    o=np.zeros_like(V)
    for j_,b in enumerate(A.NM):
        q=W[:,j_]
        if q.any():o+=q[:,None]*(w[0][b][f].apply(V-A.J[j_])+w[1][b][f]) if b in w[0] else 0
    return o
def nrm(V,F):
    n=np.zeros_like(V)
    for f in F:
        p=V[list(f)];a=np.cross(p[1]-p[0],p[2]-p[0]);n[list(f)]+=a
    return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
clip={};PAIRS=[('trousers_wool','thigh','legplates_steel'),('tunic_dark','uarm','harness_leather'),('shirt_linen','torso','vest_leather'),('trousers_baggy','shin','boots_strapped'),('hauberk','uarm','pauldrons_steel')]
CLIPS=('idle','walk','run','crouch_idle','attack_heavy','attack_light','sit_idle','cheer','roll')
for lo,reg,hi in PAIRS:
    a,b=D['items'][lo],D['items'][hi];ix=sorted({i for f,r in zip(a['F'],a['REG']) if r==reg for i in f})[::3];worst=(0,'');tot=[]
    Va=a['V'][ix]+(a['D']['fit_armor'][ix] if 'fit_armor' in a['D'] and hi=='legplates_steel' else 0);Wa=a['W'][ix];F=[f for f,m in zip(b['F'],b['FM']) if not m.endswith('~')]
    d0,i0=cKDTree(b['V']).query(Va);N0=nrm(b['V'],F);near=(d0<.035)&(((Va-b['V'][i0])*N0[i0]).sum(1)<-.001)
    for c in CLIPS:
        cl=A.CL[c];w=A.world(cl)
        for f in np.linspace(0,cl.n-1,4).astype(int):
            Pa=skin(Va[near],Wa[near],0,f,w);Pb=skin(b['V'],b['W'],0,f,w);n=nrm(Pb,F);d,i=cKDTree(Pb).query(Pa);out=((Pa-Pb[i])*n[i]).sum(1)>.004;x=float(out.mean()) if len(out) else 0;tot.append(x);worst=max(worst,(x,f'{c} frame {f}'))
    clip[f'{lo}/{reg} under {hi}']=dict(points=int(near.sum()),mean_percent=round(100*float(np.mean(tot)),1),worst_percent=round(100*worst[0],1),worst_at=worst[1])
R['clipping']=clip
def tri(ids,l=''):return sum(C['items'][i]['triangles' if not l else 'lod1_triangles'] for i in ids)
P={}
for n,p in C['presets'].items():
    e=list(p['equip'].values());P[n]=dict(items=len(e),gear_triangles_close=tri(e),gear_triangles_gameplay=tri(e,1),download_mb=round((sum(os.path.getsize(f'{RT}/items/{i}.glb') for i in e)+os.path.getsize(RT+'/warrior_base.glb'))/1e6,1))
R['presets']=P;R['clips']=len(C['clips']);R['items']=len(C['items']);json.dump(R,open(sys.argv[2],'w'),indent=1);print(json.dumps(R,indent=1))
