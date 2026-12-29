"""One strand texture shared by every hairstyle, beard and brow: 8 lock strips (u across, v root->tip) plus cord, brass and scalp patches."""
import numpy as np,pickle
from PIL import Image
from scipy.ndimage import gaussian_filter as G
S=512;rs=np.random.RandomState(2);H=np.zeros((S,S));A=np.zeros((S,S));v=np.linspace(0,1,448)
for k in range(8):
    x=np.linspace(0,1,64);h=np.zeros((448,64))
    for q in range(26):
        c=rs.uniform(0,1);w=rs.uniform(.012,.05);a=rs.uniform(.3,1);dr=rs.uniform(-.10,.10);h=np.maximum(h,a*np.exp(-((x[None]-c-dr*v[:,None]**2)/w)**2))
    h=.75*h+.25*np.cos(x*np.pi/2)[None]**.5;H[:448,k*64:k*64+64]=h;A[:448,k*64:k*64+64]=.34+.66*h*(.72+.28*rs.uniform())
A[:448]*=(.52+.48*np.clip(v/.35,0,1)+.12*np.clip((v-.7)/.3,0,1))[:,None]
alb=np.stack([A,A*.93,A*.88],-1);orm=np.stack([.55+.45*H,.62-.24*H,np.zeros_like(H)],-1)
n=G(rs.normal(size=(64,S)),1.5);n/=abs(n).max()
alb[448:,:170]=np.array([.12,.09,.07])*(1+.5*n[:,:170,None]);alb[448:,170:340]=np.array([.62,.42,.18])*(1+.3*n[:,170:340,None]);alb[448:,340:]=.26*(1+.35*G(rs.normal(size=(64,172)),(.5,1))[...,None])
orm[448:,170:340]=[.9,.38,1.];orm[448:,:170]=[.8,.85,0];orm[448:,340:]=[.6,.75,0]
gy,gx=np.gradient(G(H,.7));N=np.stack([-gx*2.6,gy*2.6,np.ones_like(H)],-1);N/=np.linalg.norm(N,axis=-1,keepdims=True)
sv=lambda a,f:Image.fromarray((np.clip(a,0,1)*255).astype('uint8')).save(f'tex/hair_{f}.png')
sv(np.clip(alb,0,1)**(1/2.2),'alb');sv(orm,'orm');sv(N*.5+.5,'nrm')
D=pickle.load(open('hi.pkl','rb'));U=pickle.load(open('uv.pkl','rb'));r=np.random.RandomState(1)
for id,o in D['items'].items():
    if 'hair' not in o['FM']:continue
    X=o['X'];uv=[]
    for f,m in zip(o['F'],o['FM']):
        f=list(f);m=m.rstrip('~')
        if m!='hair' or X['tu'][f[0]]<0:
            a,b={'cord':(.02,.30),'brass':(.36,.63),'hair':(.69,.97)}[m];n_=len(f);c=r.uniform(a+.03,b-.03);uv.append([(c+.025*np.cos(2*np.pi*k/n_),.0625+.025*np.sin(2*np.pi*k/n_)) for k in range(n_)])
        else:
            s=int(X['ts'][f[0]]);uv.append([((s+.03+.94*X['tu'][i])/8,1-(.01+.97*X['tv'][i])*448/S) for i in f])
    U[id]=uv
pickle.dump(U,open('uv.pkl','wb'))
