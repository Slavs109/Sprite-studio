"""High-resolution color reconstruction from a real TripoSR mesh.
Front projection transfers only source surface color onto visible vertices;
depth, backside, shape and silhouette always come from the reconstructed 3D mesh.
"""
import numpy as np
from scipy import ndimage
from PIL import Image
import trimesh
from pathlib import Path
import sys
root=Path(__file__).parent
src=root/'peasant-reconstructed-256.glb'
mesh=trimesh.load(src,force='mesh',process=False)
mesh=max(mesh.split(only_watertight=False),key=lambda c:len(c.faces))
print('Original',len(mesh.vertices),len(mesh.faces),flush=True)
# Smooth high-frequency marching-cubes artifacts while preserving silhouette/volume.
mesh=mesh.copy()
trimesh.smoothing.filter_taubin(mesh,lamb=.45,nu=.50,iterations=65)
mesh.fix_normals()
v=np.asarray(mesh.vertices);n=np.asarray(mesh.vertex_normals)
color=np.asarray(mesh.visual.vertex_colors).copy()
# Reconstruct exact source input RGB + matching foreground alpha on 768 canvas.
orig=Image.open(root/'peasant-isolated.png').convert('RGBA')
box=orig.getchannel('A').getbbox();orig=orig.crop(box);orig.thumbnail((660,660),Image.Resampling.LANCZOS)
canvas=Image.new('RGBA',(768,768));canvas.paste(orig,((768-orig.width)//2,(768-orig.height)//2))
rgba=np.asarray(canvas,dtype=float)/255
mask=rgba[:,:,3]
ys,xs=np.where(mask>.5)
# Fit projection in y/z using model silhouette and source alpha bounding box.
bb=mesh.bounds
ylo,yhi=bb[0,1],bb[1,1];zlo,zhi=bb[0,2],bb[1,2]
sx=(xs.max()-xs.min())/(yhi-ylo);sz=(ys.max()-ys.min())/(zhi-zlo)
# Model learned near-orthographic input; use separate tiny alignment corrections.
u=xs.min()+(v[:,1]-ylo)*sx
t=ys.max()-(v[:,2]-zlo)*sz
ix=np.clip(np.rint(u).astype(int),0,767);iy=np.clip(np.rint(t).astype(int),0,767)
depth=np.full((768,768),-100.,dtype=np.float32)
np.maximum.at(depth,(iy,ix),v[:,0].astype(np.float32))
# Approximate visible surface, rejecting deep rear vertices; small 3x3 expansion avoids gaps.
depth=ndimage.maximum_filter(depth,size=5)
visible=np.clip(1-(depth[iy,ix]-v[:,0])/.045,0,1)
angle=np.clip((n[:,0]+.02)/.60,0,1)
sample=np.stack([ndimage.map_coordinates(rgba[:,:,i],[t,u],order=1,mode='nearest') for i in range(4)],axis=1)
alpha=sample[:,3];a=np.clip((alpha-.75)/.24,0,1)*visible*angle*.99
# Retain locally predicted backside colors, modestly restoring original warm palette.
c=color[:,:3].astype(float)/255
grey=c.mean(axis=1,keepdims=True); back=np.clip(grey+(c-grey)*1.22,0,1)
# Front source color is actual texture transfer on a 3D surface, not a plane.
out=np.clip(back*(1-a[:,None])+sample[:,:3]*a[:,None],0,1)
linear=np.where(out<=.04045,out/12.92,((out+.055)/1.055)**2.4)
color[:,:3]=np.rint(linear*255).astype('uint8');color[:,3]=255
mesh.visual.vertex_colors=color
mesh.export(root/'peasant-reference-color-corrected.glb')
print('Refined',len(mesh.vertices),len(mesh.faces),'strong projected vertices',int((a>.5).sum()),'watertight',mesh.is_watertight,flush=True)
