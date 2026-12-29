"""Decimate to LODs, transfer weights/morphs/normals from the high mesh, write GLB files and the equipment catalogue."""
import bpy,pickle,numpy as np,json,struct,io,os,sys
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as Ro
from PIL import Image
OUT=sys.argv[1] if len(sys.argv)>1 else 'out';os.makedirs(OUT+'/items',exist_ok=True)
D=pickle.load(open('hi.pkl','rb'));UV=pickle.load(open('uv.pkl','rb'));AN=pickle.load(open('anim.pkl','rb'));NM=D['NM'];PAR=D['PAR'];J=D['J'];IX={n:i for i,n in enumerate(NM)}
# triangle budgets: LOD0 hero/close, LOD1 gameplay
BUD=dict(trousers_baggy=1900,trousers_wool=1700,tunic_dark=2800,shirt_linen=2600,hauberk=2800,harness_leather=1700,bracers_leather=2400,belt_ember=4200,belt_simple=900,boots_strapped=3200,boots_low=2200,hair_bob=5200,hair_swept=5200,hair_tied=4600,brows=256,beard_goatee=900,beard_full=2400,beard_braided=3200,hood_crested=1480,scarf=1900,sword_fang=1300,vest_leather=2600,gauntlets_plate=5600,cuirass_steel=5200,pauldrons_steel=3400,legplates_steel=4600,sabatons_steel=3400,belt_warlord=3600,helm_warlord=4200,cap_fur=2600,cape_tattered=2200,cape_fur=3200,axe_bearded=1300,staff_ember=1600,shield_round=1900,shield_heater=2100,backpack=1500,amulet=700,briefs=900)
lin=lambda h:[round(((c/255)/12.92 if c/255<=.04045 else ((c/255+.055)/1.055)**2.4),5) for c in bytes.fromhex(h[1:])]
def bas(d,h):d=d/np.linalg.norm(d);h=h-d*(h@d);h/=np.linalg.norm(h);return np.array([d,h,np.cross(d,h)]).T
# sockets carry the rest rotation that points a canonical prop (grip at 0, blade +Y, edge/face +Z) the right way
RR={}
for s in 'lr':
    hd=J[IX['middle_01_'+s]]-J[IX['hand_'+s]];kn=J[IX['index_01_'+s]]-J[IX['pinky_01_'+s]];dn=np.cross(kn,hd)*(1 if s=='l' else -1);dn/=np.linalg.norm(dn)
    if dn[1]<0:dn=-dn
    if s=='r':y=kn/np.linalg.norm(kn);z=hd-y*(hd@y);z/=np.linalg.norm(z);RR['hand_socket_r']=np.array([np.cross(y,z),y,z]).T;J[IX['hand_socket_r']]=.40*J[IX['hand_r']]+.60*J[IX['middle_01_r']]-dn*.034
    else:y=kn/np.linalg.norm(kn);z=dn-y*(dn@y);z/=np.linalg.norm(z);RR['hand_socket_l']=np.array([np.cross(y,z),y,z]).T;J[IX['hand_socket_l']]=.40*J[IX['hand_l']]+.60*J[IX['middle_01_l']]-dn*.020
c,s_=np.cos(np.radians(152)),np.sin(np.radians(152));RR['back_socket_l']=np.array([[c,-s_,0],[s_,c,0],[0,0,1]])@np.array([[0,0,1],[0,1,0],[-1,0,0.]]);RR['back_socket_r']=np.diag([-1.,1,-1]);J[IX['back_socket_l']]=[-.13,1.00,-.185];J[IX['back_socket_r']]=[0,.80,-.155]
def loadimg(id,ps,size=None):
    im=Image.open(f'tex/{id}_{ps}.png').convert('RGB');im=im.resize((size,size),Image.LANCZOS) if size and im.width!=size else im;b=io.BytesIO();im.save(b,'JPEG',quality=90 if ps!='nrm' else 93,subsampling=0 if ps=='nrm' else 2);return b.getvalue(),im.width
class GLB:
    def __init__(s):s.j=dict(asset=dict(version='2.0',generator='sprite-studio dark-chibi pipeline'),scene=0,scenes=[dict(nodes=[])],nodes=[],meshes=[],accessors=[],bufferViews=[],buffers=[],materials=[],textures=[],images=[],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071)]);s.b=bytearray()
    def view(s,d,t=None):
        while len(s.b)%4:s.b.append(0)
        s.j['bufferViews'].append({**dict(buffer=0,byteOffset=len(s.b),byteLength=len(d)),**({'target':t} if t else {})});s.b+=d;return len(s.j['bufferViews'])-1
    def acc(s,a,typ,ct,t=None,mm=False):
        a=np.ascontiguousarray(a,dict([(5126,'<f4'),(5123,'<u2'),(5125,'<u4'),(5121,'u1')])[ct]);r=dict(bufferView=s.view(a.tobytes(),t),componentType=ct,count=len(a),type=typ)
        if mm:r['min']=np.atleast_1d(a.min(0)).tolist();r['max']=np.atleast_1d(a.max(0)).tolist()
        s.j['accessors'].append(r);return len(s.j['accessors'])-1
    def sparse(s,a):
        a=np.asarray(a,'<f4');k=np.where(np.abs(a).max(1)>2e-5)[0]
        if len(k)==0:k=np.array([0])
        if len(k)>len(a)*.6:return s.acc(a,'VEC3',5126,mm=True)
        z=np.zeros_like(a);z[k]=a[k];s.j['accessors'].append(dict(componentType=5126,count=len(a),type='VEC3',min=z.min(0).tolist(),max=z.max(0).tolist(),sparse=dict(count=len(k),indices=dict(bufferView=s.view(k.astype('<u2').tobytes()),componentType=5123),values=dict(bufferView=s.view(a[k].tobytes())))));return len(s.j['accessors'])-1
    def tex(s,data):s.j['images'].append(dict(bufferView=s.view(data),mimeType='image/png' if data[:4]==b'\x89PNG' else 'image/jpeg'));s.j['textures'].append(dict(sampler=0,source=len(s.j['images'])-1));return len(s.j['textures'])-1
    def skel(s):
        o=len(s.j['nodes']);L=[];
        for i,n in enumerate(NM):
            Rp=RR.get(NM[PAR[i]],np.eye(3)) if PAR[i]>=0 else np.eye(3);d=dict(name=n,translation=[round(float(x),6) for x in (Rp.T@(J[i]-J[PAR[i]]) if PAR[i]>=0 else J[i])])
            if n in RR:d['rotation']=[round(float(x),6) for x in Ro.from_matrix(RR[n]).as_quat()]
            ch=[o+k for k,p in enumerate(PAR) if p==i]
            if ch:d['children']=ch
            s.j['nodes'].append(d)
        ib=np.zeros((len(NM),16))
        for i,n in enumerate(NM):m=np.eye(4);R=RR.get(n,np.eye(3));m[:3,:3]=R.T;m[:3,3]=-R.T@J[i];ib[i]=m.T.ravel()
        s.j['skins']=[dict(name='humanoid',joints=list(range(o,o+len(NM))),skeleton=o,inverseBindMatrices=s.acc(ib,'MAT4',5126))];s.rootn=o;return o
    def save(s,p):
        while len(s.b)%4:s.b.append(0)
        s.j['buffers']=[dict(byteLength=len(s.b))];[s.j.pop(k) for k in list(s.j) if s.j[k]==[]];js=json.dumps(s.j,separators=(',',':')).encode();js+=b' '*(-len(js)%4);open(p,'wb').write(struct.pack('<4sIIII',b'glTF',2,28+len(js)+len(s.b),len(js),0x4E4F534A)+js+struct.pack('<II',len(s.b),0x4E4942)+bytes(s.b))
def vnorm(V,T):
    n=np.zeros_like(V);p=V[T];f=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);[np.add.at(n,T[:,k],f) for k in range(3)];return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
def tri(F):return np.array([(f[0],f[i],f[i+1]) for f in F for i in range(1,len(f)-1)])
def decimate(o,uv,target,slots):
    "returns V, tris, corner uv, slot per tri, normals, weights, morphs"
    bpy.ops.wm.read_factory_settings(use_empty=True);me=bpy.data.meshes.new('m');me.from_pydata([tuple(v) for v in o['V']],[],[list(f) for f in o['F']]);u=me.uv_layers.new();u.data.foreach_set('uv',np.array([c for f in uv for c in f],float).ravel())
    ss=sorted(set(slots));[me.materials.append(bpy.data.materials.new(str(i))) for i in range(len(ss))];me.polygons.foreach_set('material_index',[ss.index(x) for x in slots]);ob=bpy.data.objects.new('m',me);bpy.context.scene.collection.objects.link(ob);bpy.context.view_layer.objects.active=ob
    T0=tri(o['F']);nt=len(T0);m=ob.modifiers.new('t','TRIANGULATE')
    if target<nt:d=ob.modifiers.new('d','DECIMATE');d.ratio=target/nt;d.use_collapse_triangulate=True
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();n=len(me.vertices);V=np.zeros(n*3);me.vertices.foreach_get('co',V);V=V.reshape(-1,3);k=len(me.polygons);li=np.zeros(k*3,int);me.loops.foreach_get('vertex_index',li);T=li.reshape(-1,3);cu=np.zeros(k*6);me.uv_layers[0].data.foreach_get('uv',cu);cu=cu.reshape(-1,3,2);mi=np.zeros(k,int);me.polygons.foreach_get('material_index',mi)
    ar=np.linalg.norm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]),axis=1);gd=ar>1e-9;T=T[gd];cu=cu[gd];mi=mi[gd]
    N0=vnorm(o['V'],T0);Nl=vnorm(V,T);dd,ii=cKDTree(o['V']).query(V,10);al=(N0[ii]*Nl[:,None]).sum(2);w=1/(dd+1.5e-4)**2*np.clip(al,.02,1)**3;w[:,6:]*=.05;w/=w.sum(1,keepdims=True);N_=np.einsum('nk,nkb->nb',w,N0[ii]);N_/=np.maximum(np.linalg.norm(N_,axis=1,keepdims=True),1e-9);bad=(N_*Nl).sum(1)<.3;N_[bad]=Nl[bad];N_[np.linalg.norm(N_,axis=1)<.5]=[0,1,0];N_/=np.linalg.norm(N_,axis=1,keepdims=True)
    W=np.einsum('nk,nkb->nb',w,o['W'][ii]);q=np.argsort(-W,1)[:,4:];np.put_along_axis(W,q,0,1);W/=np.maximum(W.sum(1,keepdims=True),1e-9);return V,T,cu,[ss[i] for i in mi],N_,W,{a:np.einsum('nk,nkb->nb',w,x[ii]) for a,x in o['D'].items()}
def prims(g,geo,sel,mat,morphs):
    "vertex buffer for the chosen triangles"
    V,T,cu,_,Nn,W,Dm=geo;t=T[sel];c=cu[sel];key=np.c_[t.reshape(-1),np.round(c.reshape(-1,2)*8192)].astype(int);un,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);inv=np.ravel(inv);vi=t.reshape(-1)[first];uv=c.reshape(-1,2)[first].copy();uv[:,1]=1-uv[:,1];at=dict(POSITION=g.acc(V[vi],'VEC3',5126,34962,True),NORMAL=g.acc(Nn[vi],'VEC3',5126,34962),TEXCOORD_0=g.acc(uv,'VEC2',5126,34962))
    if W is not None:
        w=W[vi];o=np.argsort(-w,1)[:,:4];ww=np.take_along_axis(w,o,1);ww/=ww.sum(1,keepdims=True);o[ww<=0]=0;at['JOINTS_0']=g.acc(o,'VEC4',5121,34962);at['WEIGHTS_0']=g.acc(ww,'VEC4',5126,34962)
    p=dict(attributes=at,indices=g.acc(inv.astype(np.uint16) if len(un)<65535 else inv,'SCALAR',5123 if len(un)<65535 else 5125,34963),material=mat)
    if morphs:p['targets']=[dict(POSITION=g.sparse(Dm[m][vi])) for m in morphs]
    return p,len(vi),len(t)
def mesh(g,name,ps,morphs,skin=True,extras=None):
    m=dict(name=name,primitives=ps)
    if morphs:m['extras']=dict(targetNames=morphs);m['weights']=[0]*len(morphs)
    g.j['meshes'].append(m);nd=dict(name=name,mesh=len(g.j['meshes'])-1)
    if skin:nd['skin']=0
    if extras:nd['extras']=extras
    g.j['nodes'].append(nd);return len(g.j['nodes'])-1
def pbr(g,name,ts,color=(1,1,1),emis=None,**k):
    m=dict(name=name,pbrMetallicRoughness=dict(baseColorFactor=[*color,1]))
    if ts:m['pbrMetallicRoughness'].update(baseColorTexture=dict(index=ts[0]),metallicRoughnessTexture=dict(index=ts[1]));m['normalTexture']=dict(index=ts[2]);m['occlusionTexture']=dict(index=ts[1])
    else:m['pbrMetallicRoughness'].update(metallicFactor=k.pop('metal',0),roughnessFactor=k.pop('rough',.5))
    if emis:m['emissiveFactor']=list(emis)
    m.update(k);g.j['materials'].append(m);return len(g.j['materials'])-1
CAT={};STAT={}
HAIRC='#a34a22'
def item(id,o,lod):
    FM=[m.rstrip('~') for m in o['FM']];dy=o['dyes'];ch=[('gem' if m=='gem' else dy.get(m,'')) for m in FM];slots=[f'{r}|{c}' for r,c in zip(o['REG'],ch)];weapon=o['slot'] in('main_hand','off_hand')
    geo=decimate(o,UV[id],int(BUD[id]*(1 if lod==0 else .34)),slots);g=GLB();tx='hair' if 'hair' in FM else id;ts=[g.tex(loadimg(tx,p,None if lod==0 else 512)[0]) for p in('alb','orm','nrm')];mats={};nodes=[];tris=0
    if not weapon:root=g.skel()
    morphs=[] if weapon else [k for k in geo[6] if abs(geo[6][k]).max()>1e-4 and not(lod and k.startswith('vis'))]
    SL=np.array(geo[3]);chd=dict.fromkeys(sorted(set(ch)))
    for r in sorted(set(o['REG'])):
        ps=[]
        for c in chd:
            sel=np.where(SL==f'{r}|{c}')[0]
            if not len(sel):continue
            if c not in mats:
                col=lin(HAIRC) if c=='H' else lin(o['colors'].get(c,'#ffffff')) if c not in('','gem') else (1,1,1)
                if c=='gem' or c=='G':gc=lin(o['colors'].get('G','#ff6a1e'));mats[c]=pbr(g,f'{id}__gem',None,gc,[min(1,x*.9+.02) for x in gc],rough=.12)
                else:mats[c]=pbr(g,f'{id}__{"dye"+c if c else "fixed"}',ts,col,**({'doubleSided':True} if r in('cape','backcloth','skirt','hood') else {}))
            p,nv,nt=prims(g,(geo[0],geo[1],geo[2],None,geo[4],None if weapon else geo[5],geo[6]),sel,mats[c],morphs);ps.append(p);tris+=nt
        nodes.append(mesh(g,f'{id}__{r}',ps,morphs,not weapon,dict(region=r)))
    g.j['scenes'][0]['nodes']=nodes+([] if weapon else [root]);p=f'{OUT}/items/{id}{"" if lod==0 else "_lod1"}.glb';g.save(p)
    if lod==0:
        CAT[id]=dict(id=id,name=o['name'],slot=o['slot'],layer=o['layer'],file=f'items/{id}.glb',lod1=f'items/{id}_lod1.glb',regions=sorted(set(o['REG'])),covers=o['covers'],dyes={c:o['colors'].get(c,HAIRC if c=='H' else '#ffffff') for c in sorted(set(dy.values()))},triangles=tris,materials=len(mats),bytes=os.path.getsize(p));CAT[id].update({k:o[k] for k in('hat','prop','trail','sheath') if k in o})
        if weapon:CAT[id]['socket']='hand_socket_r' if o['slot']=='main_hand' else 'hand_socket_l'
    else:CAT[id]['lod1_triangles']=tris
def eyetex():
    S=256;y,x=np.mgrid[0:S,0:S];x=(x+.5)/S*2-1;y=1-(y+.5)/S*2;r=np.hypot(x,y);a=np.arctan2(y,x);rs=np.random.RandomState(4)
    # planar map: radius .80 of the tile = 74 degrees round the eyeball
    ri=r/.80*np.sin(1.32);ir=np.sin(.60);t=np.clip(ri/ir,0,1);st=sum(np.sin(a*k+rs.uniform(0,6))*rs.uniform(.3,1) for k in(9,17,23,31,47,61))/4
    I=.42+.58*np.clip(t*1.15,0,1)**1.4+.13*st*(t>.35);I*=1+.45*np.clip(-y/.5,-.9,1);I*=1-.93/(1+np.exp((.37-t)*-42))*0;pup=1/(1+np.exp((t-.36)*46));lim=np.clip((t-.84)/.16,0,1)**1.5;I=np.clip(I*(1-pup)*(1-.88*lim),0,1)
    W=np.clip(.90-.38*np.clip(y/.9,-0.2,1)-.25*np.clip((r-.55)/.3,0,1),0,1);rgb=np.where((ri<ir)[...,None],np.stack([I,I,I],-1),np.stack([W,W*.95,W*.92],-1));hl=np.exp(-(((x+.13)/.060)**2+((y-.17)/.055)**2)**2)
    b=io.BytesIO();Image.fromarray((np.clip(rgb,0,1)**(1/2.2)*255).astype('uint8')).save(b,'PNG');return b.getvalue()
def base(lod):
    g=GLB();root=g.skel();o=D['parts']['body'];nodes=[];st=0;ts=[g.tex(loadimg('body',p,2048 if lod==0 and p!='orm' else 1024 if lod==0 else 512)[0]) for p in('alb','orm','nrm')];sk=pbr(g,'skin',ts,lin('#ffffff'));mor=[k for k in D['BODY']+D['FACE']]
    geo=decimate(o,UV['body'],26756 if lod==0 else 7500,o['REG']);SL=np.array(geo[3])
    for r in sorted(set(o['REG'])):
        sel=np.where(SL==r)[0];mm=[m for m in mor if m in geo[6] and abs(geo[6][m][np.unique(geo[1][sel])]).max()>1e-4];p,nv,nt=prims(g,geo,sel,sk,mm);st+=nt;nodes.append(mesh(g,f'body__{r}',[p],mm,True,dict(region=r)))
    et=g.tex(eyetex())
    def em(n,c,e):g.j['materials'].append(dict(name=n,pbrMetallicRoughness=dict(baseColorFactor=[*c,1],baseColorTexture=dict(index=et),metallicFactor=0,roughnessFactor=.06),emissiveTexture=dict(index=et),emissiveFactor=e));return len(g.j['materials'])-1
    mi=em('iris',lin('#1fd6b8'),[.02,.22,.19]);mw=em('eyewhite',[.95,.93,.90],[0,0,0])
    for s in 'lr':
        e=D['parts']['eye_'+s];T0=tri(e['F']);sl=np.array([m for f,m in zip(e['F'],e['FM']) for _ in range(len(f)-2)]);d=(e['V']-e['C'])/e['R'];uv=np.c_[.5+.5*d[:,0]/np.sin(1.32)*.80,.5+.5*d[:,1]/np.sin(1.32)*.80];ge=(e['V'],T0,uv[T0],None,vnorm(e['V'],T0),e['W'],{});ps=[prims(g,ge,np.where(sl==k)[0],m,[])[0] for k,m in(('iris',mi),('eyewhite',mw))];nodes.append(mesh(g,'body__eye_'+s,ps,[],True,dict(region='eyes')));st+=len(T0)
    ml=pbr(g,'lash',None,(.012,.009,.010),rough=.7,doubleSided=True);mt=pbr(g,'teeth',None,(.72,.67,.58),rough=.3);mg=pbr(g,'tongue',None,(.45,.12,.11),rough=.45)
    for nme,mp in(('lashes',{'lash':ml}),('mouth',{'teeth':mt,'tongue':mg})):
        e=D['parts'][nme];T0=tri(e['F']);sl=np.array([m for f,m in zip(e['F'],e['FM']) for _ in range(len(f)-2)]);mm=[m for m in D['FACE'] if m in e['D']];ge=(e['V'],T0,np.zeros((len(T0),3,2)),None,vnorm(e['V'],T0),e['W'],{m:e['D'][m] for m in mm});nodes.append(mesh(g,'body__'+nme,[prims(g,ge,np.where(sl==k)[0],m,mm)[0] for k,m in mp.items()],mm,True,dict(region='head')));st+=len(T0)
    if lod==0:overlays(g,nodes,geo,mor)
    if lod==0:
        g.j['animations']=[]
        tcache={}
        def times(n,c):
            k=(n,c)
            if k not in tcache:tcache[k]=g.acc((np.arange(n)/30 if not c else np.array([0.])).reshape(-1),'SCALAR',5126,mm=True);g.j['accessors'][tcache[k]]['min']=[0.];g.j['accessors'][tcache[k]]['max']=[0. if c else (n-1)/30]
            return tcache[k]
        def rdp(q,tol):
            "keep only keys that linear interpolation cannot rebuild"
            n=len(q);keep=[0];i=0
            while i<n-1:
                j=n-1
                while j>i+1:
                    t=np.linspace(0,1,j-i+1)[:,None];e=q[i]*(1-t)+q[j]*t
                    if q.shape[1]==4:e/=np.linalg.norm(e,axis=1,keepdims=True)
                    if abs(e-q[i:j+1]).max()<tol:break
                    j=i+max(1,(j-i)//2) if j-i>3 else j-1
                keep.append(j);i=j
            return np.array(keep)
        for name,c in AN.items():
            a=dict(name=name,samplers=[],channels=[],extras=dict(group=c['group'],loop=c['loop'],**{k:v for k,v in c['meta'].items()}))
            def chan(node,path,v,typ):
                const=abs(v-v[0]).max()<2e-4
                if const:
                    ti=times(1,True);v=v[:1]
                    if path=='rotation' and abs(v[0][:3]).max()<1e-4 and False:return
                    a['samplers'].append(dict(input=ti,output=g.acc(v,typ,5126),interpolation='LINEAR'))
                else:
                    k=rdp(v,.0012 if path=='rotation' else .0006);t=g.acc((k/30).astype('f4'),'SCALAR',5126,mm=True);a['samplers'].append(dict(input=t,output=g.acc(v[k],typ,5126),interpolation='LINEAR'))
                a['channels'].append(dict(sampler=len(a['samplers'])-1,target=dict(node=root+node,path=path)))
            chan(IX['pelvis'],'translation',c['pel'],'VEC3')
            for b,q in c['L'].items():
                q=q.copy()
                for i in range(1,len(q)):
                    if q[i]@q[i-1]<0:q[i]*=-1
                chan(IX[b],'rotation',q,'VEC4')
            g.j['animations'].append(a)
    g.j['scenes'][0]['nodes']=nodes+[root];p=f'{OUT}/warrior_base{"" if lod==0 else "_lod1"}.glb';g.save(p);STAT['base'+str(lod)]=dict(triangles=st,bytes=os.path.getsize(p))
def overlays(g,nodes,geo,mor):
    "face paint, scars and tattoos: thin alpha shells that share the skin UVs and every facial morph"
    import marks
    for nme,png,regs in marks.make(D,UV,tri):
        tx=g.tex(png);m=len(g.j['materials']);g.j['materials'].append(dict(name='mark_'+nme,alphaMode='BLEND',pbrMetallicRoughness=dict(baseColorTexture=dict(index=tx),metallicFactor=0,roughnessFactor=.62)))
        im=np.asarray(Image.open(io.BytesIO(png)))[...,3];S=im.shape[0];SL=np.array(geo[3]);cu=geo[2];c=(np.clip(cu,0,.9999)*S).astype(int);cen=(np.clip(cu.mean(1),0,.9999)*S).astype(int)
        from scipy.ndimage import maximum_filter;mx=maximum_filter(im,9);hit=(mx[S-1-cen[:,1],cen[:,0]]>4)|(mx[S-1-c[...,1],c[...,0]].max(1)>4);sel=np.where(hit&np.isin(SL,regs))[0];mm=[k for k in mor if k in geo[6] and abs(geo[6][k][np.unique(geo[1][sel])]).max()>1e-4];g2=(geo[0]+geo[4]*.0007,*geo[1:]);nodes.append(mesh(g,'mark__'+nme,[prims(g,g2,sel,m,mm)[0]],mm,True,dict(region='head' if regs==['head'] else 'mark',mark=nme)))
if __name__=='__main__':
    for id,o in D['items'].items():
        for l in(0,1):item(id,o,l)
    for l in(0,1):base(l)
    json.dump(dict(items=CAT,stat=STAT),open(OUT+'/catalog_raw.json','w'),indent=1);print(STAT,sum(c['bytes'] for c in CAT.values())/1e6);print({k:(c['triangles'],c['lod1_triangles'],c['bytes']//1000) for k,c in CAT.items()})
