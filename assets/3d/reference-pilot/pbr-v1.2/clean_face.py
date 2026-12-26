import numpy as np
from scipy.ndimage import gaussian_filter, distance_transform_edt
from PIL import Image
d=np.load('face.npz');im=d['image'].astype(float)/255
h,w=im.shape[:2];X,Z=np.meshgrid(np.linspace(-.38,.62,w),np.linspace(1.65,.90,h))
# Ellipses match the visible reference projection. Oversize masks erase the
# old aliased eye/brow paint and its yellow rim without altering hair.
regions=[(-.005,1.325,.093,.145),(.367,1.325,.078,.145),(-.025,1.494,.11,.063),(.365,1.493,.085,.055),(.187,1.101,.112,.037)]
mask=np.zeros((h,w),float)
for cx,cz,rx,rz in regions:
 r=np.sqrt(((X-cx)/rx)**2+((Z-cz)/rz)**2)
 m=np.clip((1.12-r)/.20,0,1);m=m*m*(3-2*m);mask=np.maximum(mask,m)
# Use actual surrounding warm skin samples, exclude dark hair and ink.
R,G,B=im.transpose(2,0,1);skin=(R>.63)&(G>.35)&(R>G*1.09)&(G>B*1.10)&(B>.16)&np.isfinite(d['depth'])&(mask<.03)
# local nearest clean-skin field, with smoothing to avoid texture seams
inds=distance_transform_edt(~skin,return_distances=False,return_indices=True)
samples=im[inds[0],inds[1]]
samples=gaussian_filter(samples,(12,12,0))
new=im*(1-mask[:,:,None])+samples*mask[:,:,None]
Image.fromarray(np.uint8(np.clip(new,0,1)*255)).save('clean-face.png')
np.savez('clean-face.npz',image=new.astype('float32'),mask=mask.astype('float32'),depth=d['depth'])
