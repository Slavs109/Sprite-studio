"""Original procedural water PBR texture; no third-party source."""
from PIL import Image
import numpy as np
from pathlib import Path
p=Path(__file__).parent/'assets/textures';n=512;idx=np.arange(n)/n;u,v=np.meshgrid(idx,idx)
h=.58*np.sin(2*np.pi*(8*u+2*v))+.26*np.sin(2*np.pi*(15*u-3*v)+np.sin(v*2*np.pi)*2)+.21*np.sin(2*np.pi*(6*v+3*u))
gy,gx=np.gradient(h);normal=np.stack([-gx*7,-gy*7,np.ones_like(h)],-1);normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
Image.fromarray(np.uint8((normal*.5+.5)*255)).save(p/'river_normal.jpg',quality=92)
c=np.stack([33+10*h,83+12*h,91+15*h],-1);Image.fromarray(np.uint8(np.clip(c,0,255))).save(p/'river_color.jpg',quality=92)
Image.new('RGB',(n,n),(75,75,75)).save(p/'river_rough.jpg',quality=92)
