import numpy as np,io
from PIL import Image
from scipy.ndimage import gaussian_filter as G
def raster(V,T,uv,S):
    "position of every texel"
    P=np.full((S,S,3),np.nan)
    for t,c in zip(T,uv):
        c=c*S;x0,y0=np.floor(c.min(0)-1).astype(int);x1,y1=np.ceil(c.max(0)+1).astype(int);x0,y0=max(x0,0),max(y0,0);x1,y1=min(x1,S),min(y1,S)
        if x1<=x0 or y1<=y0:continue
        X,Y=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5);a,b,d=c;den=(b[1]-d[1])*(a[0]-d[0])+(d[0]-b[0])*(a[1]-d[1])
        if abs(den)<1e-9:continue
        u=((b[1]-d[1])*(X-d[0])+(d[0]-b[0])*(Y-d[1]))/den;v=((d[1]-a[1])*(X-d[0])+(a[0]-d[0])*(Y-d[1]))/den;w=1-u-v;k=(u>-.06)&(v>-.06)&(w>-.06);q=u[...,None]*V[t[0]]+v[...,None]*V[t[1]]+w[...,None]*V[t[2]];R=P[S-1-np.arange(y0,y1)][:,x0:x1];R[k]=q[k];P[S-1-np.arange(y0,y1),x0:x1]=R
    return P
def seg(P,a,b,w0,w1):
    a,b=np.array(a),np.array(b);d=b-a;t=np.clip(((P-a)@d)/(d@d),0,1);l=np.linalg.norm(P-a-t[...,None]*d,axis=-1);w=w0+(w1-w0)*t;return np.clip(1.2-l/w,0,1)
def make(D,UV,tri):
    o=D['parts']['body'];F=o['F'];T=[];U=[]
    for f,u,r in zip(F,UV['body'],o['REG']):
        if r in('head','uarm','torso','yoke'):
            for i in range(1,len(f)-1):T.append((f[0],f[i],f[i+1]));U.append((u[0],u[i],u[i+1]))
    S=2048;P=raster(o['V'],np.array(T),np.array(U),S);ok=~np.isnan(P[...,0]);Q=np.where(ok[...,None],P,9.);rs=np.random.RandomState(6);nz=G(rs.normal(size=(S,S)),2.2);nz/=nz.std();n2=G(rs.normal(size=(S,S)),9);n2/=n2.std();EC=D['EYEC'];x,y,z=np.moveaxis(Q,-1,0);fr=z>.10
    def png(rgb,a,dil=3):
        a=np.where(ok,a,0);im=np.dstack([np.broadcast_to(np.array(rgb),(S,S,3)) if np.ndim(rgb)==1 else rgb,np.clip(a,0,1)]);im=np.asarray(Image.fromarray((im*255).astype('uint8')).resize((1024,1024),Image.LANCZOS));b=io.BytesIO();Image.fromarray(im).save(b,'PNG',optimize=True);return b.getvalue()
    out=[]
    # ember paint: smoked eyes, a red smear under one eye, claw scars under the other
    k=np.zeros((S,S))
    for s,sg in(('l',1),('r',-1)):
        c=EC[s];dx=(x-c[0])*sg;dy=y-c[1]-.10*np.maximum(dx,0);l=np.hypot(dx/.064,dy/np.where(dy>0,.052,.050));k=np.maximum(k,np.clip(1.62-l,0,1)**1.15*fr*(z>.12));w=np.clip(1.25-np.hypot((dx-.058)/.040,(dy-.004)/.014),0,1);k=np.maximum(k,w*fr*.9)
    k=np.clip(k*(1+.10*nz),0,1);c=EC['r'];sm=np.clip(1.35-np.hypot((x-c[0]+.012)/.050,(y-c[1]+.066)/.024),0,1)*np.clip(.72+.40*nz+.3*n2,0,1)
    for i in range(6):a0=c[0]-.045+.017*i;sm=np.maximum(sm,seg(np.dstack([x,y]),(a0,c[1]-.060),(a0+.004*(i-2),c[1]-.094-.012*(i%3)),.0045,.0012)*.8)
    sm*=fr;c=EC['l'];cl=np.zeros((S,S));
    for i,(dx,l_) in enumerate(((.012,.050),(.026,.058),(.040,.046))):cl=np.maximum(cl,seg(np.dstack([x,y]),(c[0]+dx+.016,c[1]-.052),(c[0]+dx-.012,c[1]-.052-l_),.0030,.0010));cl=np.maximum(cl,.45*seg(np.dstack([x,y]),(c[0]+dx+.016,c[1]-.052),(c[0]+dx-.012,c[1]-.052-l_),.0075,.003))
    cl*=fr*np.clip(.9+.25*nz,0,1);A=np.maximum(np.maximum(k*.90,sm*.88),cl*.72);rgb=np.where((sm>k)[...,None],np.array([.60,.12,.05]),np.array([.075,.050,.055]));rgb=np.where((cl>np.maximum(k,sm))[...,None],np.array([.27,.12,.12]),rgb);out.append(('ember_paint',png(rgb,A),['head']))
    # old scars
    XY=np.dstack([x,y]);c=EC['l'];s_=np.zeros((S,S));L=np.zeros((S,S))
    for a,b,w in(((c[0]+.030,c[1]+.105),(c[0]+.012,c[1]+.052),.0042),((c[0]+.004,c[1]-.050),(c[0]-.010,c[1]-.105),.0042),((-.072,1.018),(-.030,.988),.0036)):s_=np.maximum(s_,seg(XY,a,b,w,w*.5));L=np.maximum(L,seg(XY,a,b,w*2.6,w*1.4))
    s_*=fr;L*=fr;rgb=np.where((s_>.3)[...,None],np.array([.93,.72,.64]),np.array([.52,.20,.17]));out.append(('old_scars',png(rgb,np.maximum(s_*.85,L*.50)),['head']))
    # rune tattoo on brow, cheek and both upper arms
    t=np.zeros((S,S));p2=lambda a,b,w=.0026:seg(XY,a,b,w,w)*fr
    for a,b in(((0,1.255),(0,1.335)),((0,1.335),(.018,1.31)),((0,1.335),(-.018,1.31)),((0,1.295),(.022,1.272)),((0,1.295),(-.022,1.272)),((-.012,1.245),(.012,1.245))):t=np.maximum(t,p2(a,b))
    c=EC['r']
    for i in range(3):u=c[0]-.010-.018*i;t=np.maximum(t,p2((u,c[1]-.060),(u-.006,c[1]-.092)));t=np.maximum(t,p2((u-.006,c[1]-.092),(u-.016,c[1]-.078)))
    ax=D['J'];ix={n:i for i,n in enumerate(D['NM'])}
    for s in 'lr':
        a,b=ax[ix['upper_arm_'+s]],ax[ix['forearm_'+s]];d=(b-a)/np.linalg.norm(b-a);q=Q-a;h=q@d;v=q-h[...,None]*d;r=np.linalg.norm(v,axis=-1);u=np.cross(d,[0,0,1.]);u/=np.linalg.norm(u);w=np.cross(d,u);an=np.arctan2(v@w,v@u);arm=(r<.11)&(h>.05)&(h<.20);t=np.maximum(t,np.clip(1.3-abs(h-.075)/.0032,0,1)*arm);t=np.maximum(t,np.clip(1.3-abs(h-.150)/.0032,0,1)*arm);t=np.maximum(t,np.clip(1.3-abs(h-.1125-.022*np.sign(np.sin(an*5))*(2*abs(((an*5/np.pi)%1)-.5)-.0))/.0040,0,1)*arm)
    out.append(('rune_tattoo',png([.06,.11,.15],t*np.clip(.82+.12*nz,0,1)),['head','uarm','torso','yoke']));return out
