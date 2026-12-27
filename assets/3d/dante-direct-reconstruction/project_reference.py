"""Project the exact supplied 2D drawing colors onto only the visible surface of an inferred 3D mesh.
Hidden sides retain generated colors. The projection is intentionally view-dependent and candidate-only.
"""
import sys,json
from pathlib import Path
import numpy as np
from PIL import Image
import trimesh
from scipy.ndimage import binary_dilation,binary_fill_holes,maximum_filter,gaussian_filter,distance_transform_edt
from scipy.spatial import cKDTree
from matplotlib import pyplot as plt
from matplotlib.collections import PolyCollection
src=Path(sys.argv[1]);raw=Path(sys.argv[2]);out=Path(sys.argv[3]);out.mkdir(exist_ok=True)
im=Image.open(src).convert('RGBA');im=im.crop(im.getchannel('A').point(lambda x:255 if x>100 else 0).getbbox())
crop=im.resize((240,300),Image.Resampling.LANCZOS)
rawm=trimesh.load(raw,force='mesh');v=np.array(rawm.vertices);f=np.array(rawm.faces);col=np.array(rawm.visual.vertex_colors,dtype=np.float64)[:,:3]
mask=np.array(crop)[:,:,3]>120
ys,xs=np.where(mask);target=(xs.min(),ys.min(),xs.max(),ys.max())
def coords(yaw,pitch):
 a,b=np.radians([yaw,pitch]);front=np.array([np.cos(a)*np.cos(b),np.sin(a)*np.cos(b),np.sin(b)]);r=np.array([-np.sin(a),np.cos(a),0]);u=np.cross(front,r)
 pp=v@np.array([r,u,front]).T
 lo,hi=np.percentile(pp[:,:2], [.05,99.95],axis=0)
 scale=min((target[2]-target[0])/(hi[0]-lo[0]),(target[3]-target[1])/(hi[1]-lo[1]))
 x=(pp[:,0]-(lo[0]+hi[0])/2)*scale+(target[2]+target[0])/2
 y=-(pp[:,1]-(lo[1]+hi[1])/2)*scale+(target[3]+target[1])/2
 return x,y,pp[:,2],front
best=None
for yaw in range(-30,31,5):
 for pitch in range(-15,16,5):
  x,y,z,n=coords(yaw,pitch);ix=np.clip(np.rint(x).astype(int),0,239);iy=np.clip(np.rint(y).astype(int),0,299)
  pix=np.zeros((300,240),bool);pix[iy,ix]=1;pix=binary_fill_holes(binary_dilation(pix,iterations=2))
  iou=(pix&mask).sum()/(pix|mask).sum()
  if best is None or iou>best[0]:best=(iou,yaw,pitch)
iou,yaw,pitch=best;x,y,z,front=coords(yaw,pitch)
ix=np.clip(np.rint(x).astype(int),0,239);iy=np.clip(np.rint(y).astype(int),0,299)
# Depth check and feathered transition. Keep rear and occluded surfaces from the reconstructed model.
d=np.full((300,240),-1e5);np.maximum.at(d,(iy,ix),z)
d=maximum_filter(d,size=5)
facing=rawm.vertex_normals@front
visibility=np.clip((z-d[iy,ix]+.045)/.035,0,1)*np.clip((facing+.05)/.45,0,1)
img=np.array(crop).astype(float)
alpha=img[iy,ix,3]/255
edge=np.clip(distance_transform_edt(mask)[iy,ix]/3.,0,1)
w=visibility*alpha*edge
newcol=np.round(col*(1-w[:,None])+img[iy,ix,:3]*w[:,None]).clip(0,255).astype(np.uint8)
rawm.visual.vertex_colors=np.column_stack([newcol,np.full(len(newcol),255,np.uint8)])
rawm.export(out/'projected.glb')
# Compare exact source, projected 0° and side/rear actual geometry with independent face sampling.
fig,axes=plt.subplots(1,4,figsize=(13,4),facecolor='#e7e7e7')
axes[0].imshow(crop);axes[0].axis('off');axes[0].set_title('Original crop')
for ax,delta in zip(axes[1:],[0,70,180]):
 x,y,z,_=coords(yaw+delta,pitch);p=np.column_stack([x,-y]);order=np.argsort(z[f].mean(axis=1))
 ax.add_collection(PolyCollection(p[f][order],facecolors=newcol[f].mean(axis=1)[order]/255,edgecolors='none'))
 ax.set_xlim(-30,270);ax.set_ylim(-330,30);ax.set_aspect('equal');ax.axis('off');ax.set_title(f'Actual mesh {delta}°')
fig.savefig(out/'projection-views.png',dpi=150,bbox_inches='tight');plt.close(fig)
(out/'projection.json').write_text(json.dumps({'silhouette_iou_estimate':iou,'yaw':yaw,'pitch':pitch,'vertex_count':len(v),'triangles':len(f),'foreground_texture_weight_mean':float(w.mean()),'rear_surface':'inferred vertex colors','status':'unrigged_candidate'},indent=2))
print(best,len(v),len(f))
