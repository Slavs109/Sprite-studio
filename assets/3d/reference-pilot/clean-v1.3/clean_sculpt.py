"""Reference-driven sculpt cleanup and semantic, de-lit material palette.
The body remains a reconstructed 3D mesh with the existing fitted skin.
"""
import bpy, numpy as np, math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
p=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(p/'source-original.blend'))
body=bpy.data.objects['Peasant_polished'];high=bpy.data.objects['High_detail_reference_source'];mesh=body.data
# Taubin smoothing protects the silhouette/volume while removing scan chatter.
def smooth_mesh(ob,iterations,lam,mu):
 m=ob.data;v=np.array([x.co for x in m.vertices],dtype=np.float64);base=v.copy()
 edges=np.array([e.vertices[:] for e in m.edges],dtype=np.int32)
 a=np.concatenate((edges[:,0],edges[:,1]));b=np.concatenate((edges[:,1],edges[:,0]));count=np.bincount(a,minlength=len(v)).clip(1)
 for k in range(iterations):
  for value in (lam,mu):
   sums=np.zeros_like(v);np.add.at(sums,a,v[b]);delta=sums/count[:,None]-v;v+=value*delta
 for x,value in zip(m.vertices,v):x.co=value
 m.update();return float(np.max(np.linalg.norm(v-base,axis=1)))
print('Surface cleanup max displacement, low/high',smooth_mesh(body,14,.43,-.45),smooth_mesh(high,8,.40,-.42),flush=True)
# The image-conditioned mesh encoded dark painted eye/mouth marks as
# actual ridges and cavities. Remove those artifacts with local quadratic
# skin-surface fits computed from the surrounding anatomical patch.
bv=BVHTree.FromPolygons([v.co for v in mesh.vertices],[f.vertices[:] for f in mesh.polygons],all_triangles=True)
def surface(x,z):
 hit,n,_,_=bv.ray_cast(Vector((x,-2,z)),Vector((0,1,0)),4)
 return (hit,n) if hit is not None else (None,None)
regions=[(-.003,1.330,.10,.142),(.368,1.323,.09,.14),(-.018,1.484,.105,.064),(.357,1.487,.094,.058),(.185,1.113,.105,.043)]
fits=[]
for cx,cz,rx,rz in regions:
 samples=[]
 for rad in (1.18,1.36,1.55):
  for a in np.linspace(0,math.tau,56,endpoint=False):
   xx=cx+rad*rx*math.cos(a);zz=cz+rad*rz*math.sin(a)
   hit,n=surface(xx,zz)
   if hit is None or n.y>-.15:continue
   samples.append(((xx-cx)/rx,(zz-cz)/rz,hit.y))
 if len(samples)<12:continue
 ar=np.array(samples);xx,zz,dep=ar.T;A=np.column_stack((np.ones(len(ar)),xx,zz,xx*xx,xx*zz,zz*zz))
 keep=np.ones(len(ar),bool)
 for _ in range(4):
  coef=np.linalg.lstsq(A[keep],dep[keep],rcond=None)[0];err=np.abs(A@coef-dep);med=np.median(err[keep]);keep=err<max(.014,4*med)
 fits.append((cx,cz,rx,rz,coef))
def fit_skin(ob):
 m=ob.data;coords=np.array([v.co[:] for v in m.vertices]);normals=np.array([v.normal[:] for v in m.vertices])
 x,y,z=coords.T;valid=(z>=.92)&(z<=1.62)&(normals[:,1]<-.08);target=np.zeros(len(coords));weight=np.zeros(len(coords))
 for cx,cz,rx,rz,coef in fits:
  dx=(x-cx)/rx;dz=(z-cz)/rz;radius=np.hypot(dx,dz)
  pred=coef[0]+coef[1]*dx+coef[2]*dz+coef[3]*dx*dx+coef[4]*dx*dz+coef[5]*dz*dz
  w=np.clip((1.32-radius)/.37,0,1);w=w*w*(3-2*w);w*=valid*(np.abs(pred-y)<.16)
  target+=pred*w;weight+=w
 use=weight>0
 coords[use,1]+=(target[use]/weight[use]-y[use])*np.minimum(1,weight[use])*.92
 m.vertices.foreach_set('co',coords.astype(np.float32).ravel());m.update()
 return int(use.sum())
print('Skin surface rebuilt, low/high vertices',fit_skin(body),fit_skin(high),flush=True)
# Round the flattened upper quiff inherited from the cropped image.
for ob in (body,high):
 m=ob.data;coords=np.array([v.co[:] for v in m.vertices]);xq,yq,zq=coords.T
 top=np.clip((zq-1.86)/.10,0,1);top=top*top*(3-2*top)
 # broad centre of the original sweep, not a replacement primitive
 crest=np.exp(-((xq-.02)/.23)**2-((yq+.17)/.22)**2)
 coords[:,2]+=top*(.018*crest-.018*(1-crest))
 m.vertices.foreach_set('co',coords.astype(np.float32).ravel());m.update()
# Keep both original source color (editable) and artist-authored material colors.
source=mesh.color_attributes.get('Color') or mesh.color_attributes.active_color
source_name=source.name
for name in ('CleanAlbedo','PBR_Material'):
 old=mesh.color_attributes.get(name)
 if old:mesh.color_attributes.remove(old)
mesh.color_attributes.new(name='CleanAlbedo',type='FLOAT_COLOR',domain='CORNER')
mesh.color_attributes.new(name='PBR_Material',type='FLOAT_COLOR',domain='CORNER')
source=mesh.color_attributes[source_name];albedo=mesh.color_attributes['CleanAlbedo'];pbr=mesh.color_attributes['PBR_Material']
v=np.array([x.co for x in mesh.vertices]);x,y,z=v.T;u=abs(x)
rgb=np.zeros((len(v),3));counts=np.zeros(len(v))
for l in mesh.loops:rgb[l.vertex_index]+=source.data[l.index].color[:3];counts[l.vertex_index]+=1
rgb/=np.maximum(1,counts[:,None]);srgb=np.where(rgb<=.0031308,12.92*rgb,1.055*np.power(np.clip(rgb,0,1),1/2.4)-.055)
R,G,B=srgb.T
def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
# Reference-aware region labels, not global hue shifting:
# original skin/shirt/hair pigment plus anatomical location. Soft labels then
# edge-aware sharpening preserve clean garment boundaries.
skincolor=smooth(.48,.71,R)*smooth(.21,.40,G)*smooth(.055,.16,R-B)*smooth(.035,.12,G-B)
head=smooth(.83,.94,z)
# More reliable face interior mask removes muddy projected ink; the
# eyes/brows/mouth will be rebuilt as independent geometry.
front=1-smooth(-.30,-.12,y)
face_box=smooth(-.27,-.14,x)*(1-smooth(.49,.59,x))*smooth(.85,.97,z)*(1-smooth(1.45,1.57,z))*front
face_force=face_box*smooth(.35,.56,R)
for cx,cz,rx,rz in [(-.005,1.325,.10,.15),(.367,1.325,.085,.15),(-.025,1.494,.115,.07),(.365,1.493,.095,.065),(.187,1.101,.12,.05)]:
 rr=((x-cx)/rx)**2+((z-cz)/rz)**2
 face_force=np.maximum(face_force,(1-smooth(.82,1.35,rr))*front)
# Preserve ear shape/skin without baked black lines.
head_skin=np.maximum(skincolor,face_force)*(1-smooth(1.53,1.64,z))
hair=head*(1-head_skin);skin=head*head_skin
remaining=1-head
# Hands in original pose are separate region even when z overlaps pants/belt.
arms=smooth(.31,.43,u)*(1-smooth(.55,.69,z))*smooth(.14,.24,z)
force_hand=smooth(.365,.43,u)*smooth(.17,.25,z)*(1-smooth(.50,.57,z))
hands=remaining*np.maximum(arms*skincolor,force_hand)
skin+=hands;remaining-=hands
# Ivory shirt and cuffs, with lower local saturation than skin.
shirtcolor=smooth(.53,.75,R)*smooth(.43,.61,G)*smooth(.32,.50,B)*(1-smooth(.25,.40,R-B))
shirtarea=smooth(.47,.58,z)*(1-smooth(.89,.98,z))
sleeve_threshold=.32-.075*smooth(.65,.84,z)
cuff_height=.547+.067*(1-smooth(.34,.59,u))
force_sleeve=smooth(sleeve_threshold-.012,sleeve_threshold+.018,u)*smooth(cuff_height-.009,cuff_height+.014,z)*(1-smooth(.86,.91,z))
v_width=.02+.135*smooth(.55,.88,z)
v_center=.17+.02*smooth(.65,.9,z)
vneck=(1-smooth(v_width-.009,v_width+.012,abs(x-v_center)))*smooth(.545,.585,z)*(1-smooth(.87,.92,z))*front
shirt=remaining*np.maximum(force_sleeve,vneck);remaining-=shirt
# Leather belt follows the flattened reconstructed belt's height.
beltband=smooth(.345,.375,z)*(1-smooth(.475,.505,z))*(1-smooth(.38,.51,u))
belt=remaining*beltband;remaining-=belt
# Coat/vest, trousers and boots. Color distinction supports the actual
# visible clothing seam, not a painted line across the whole model.
vest=remaining*smooth(.36,.51,z);remaining-=vest
bootprob=(1-smooth(.135,.235,z))*(.68+.32*smooth(.025,.12,R-B))
boots=remaining*bootprob;pants=remaining-boots
labels=np.stack((skin,hair,shirt,vest,belt,pants,boots),axis=1)
labels=np.clip(labels,0,1);labels/=np.maximum(1e-8,labels.sum(1,keepdims=True))
# Smooth local segmentation across existing topology. Then sharpen
# high-confidence labels while retaining antialiased transition.
edges=np.array([e.vertices[:] for e in mesh.edges],dtype=np.int32)
aa=np.concatenate((edges[:,0],edges[:,1]));bb=np.concatenate((edges[:,1],edges[:,0]));counts=np.bincount(aa,minlength=len(v)).clip(1)
for _ in range(2):
 sums=np.zeros_like(labels);np.add.at(sums,aa,labels[bb]);labels=.75*labels+.25*sums/counts[:,None]
labels=np.power(labels,1.75);labels/=np.maximum(1e-8,labels.sum(1,keepdims=True))
# Albedo colors are calibrated to the original atlas' figurine palette
# (face ~253,201,131; hair ~140,80,51; ivory shirt ~227,206,187;
# vest ~113,73,59; trousers ~39,37,43; boot ~123,68,42).
palette=np.array([[.98,.77,.49],[.46,.255,.18],[.91,.86,.77],[.405,.267,.215],[.46,.267,.155],[.175,.185,.23],[.445,.245,.145]])
new=labels@palette
# Preserve only broad luminance structure from the original material
# (not its dirty RGB projection). Mesh-neighbour smoothing filters spots,
# makes the reference's soft sculpted shadows, and keeps a clean hue.
luma=srgb@np.array([.2126,.7152,.0722]);mean=np.array([.69,.32,.72,.34,.29,.16,.27]);expected=labels@mean
ratio=np.clip(luma/np.maximum(.10,expected),.40,1.62)
for _ in range(5):
 sums=np.zeros(len(v));np.add.at(sums,aa,ratio[bb]);ratio=.67*ratio+.33*sums/counts
strength=labels@np.array([.17,.58,.32,.43,.36,.28,.45])
shade=np.clip(1+(ratio-1)*strength,.66,1.29)
new=np.clip(new*shade[:,None],0,1)
# Controlled, smooth geometric studio shading in the albedo, deliberately
# gentle on skin. It replaces random baked scan shadows with the atlas'
# warm rounded miniature finish. Physical lights still react to UV normals.
norm=np.array([v.normal[:] for v in mesh.vertices]);light=np.array([-.40,-.70,1.0]);light/=np.linalg.norm(light);nd=np.clip(norm@light,-1,1)
form=.65+.40*(.5+.5*nd)
skin_grad=.78+.24*smooth(.94,1.46,z)
hand_grad=.82+.20*smooth(.20,.57,z)
skin_grad=np.where(z>.86,skin_grad,hand_grad)
art=labels[:,0]*(.88+.16*(.5+.5*nd))*skin_grad+labels[:,1]*(.72+.36*(.5+.5*nd))+(labels[:,2]+labels[:,3]+labels[:,4]+labels[:,5]+labels[:,6])*(.79+.25*(.5+.5*nd))
new*=art[:,None]
# A small source-chroma contribution on confident hair/leather/fabric
# interiors retains hand-crafted detail without restoring blurred borders.
source_sm=srgb.copy()
for _ in range(4):
 sums=np.zeros_like(source_sm);np.add.at(sums,aa,source_sm[bb]);source_sm=.72*source_sm+.28*sums/counts[:,None]
blend=(labels@np.array([.055,.24,.13,.18,.13,.15,.21]))*np.max(labels,axis=1)**2
blend*=1-.9*face_force
new=(1-blend[:,None])*new+blend[:,None]*source_sm
cheek=(np.exp(-((x+.12)/.13)**2-((z-1.17)/.085)**2)+np.exp(-((x-.43)/.12)**2-((z-1.16)/.08)**2))*front*labels[:,0]
new+=cheek[:,None]*np.array([.016,-.024,-.012])
# Faint deterministic fabric micro variation only, no speckled skin.
cloth=labels[:,2]+labels[:,3]+labels[:,5]
noise=np.sin(x*137+z*41)*np.sin(y*121-z*91)*.0035*cloth
new=np.clip(new+noise[:,None],0,1)
lin=np.where(new<=.04045,new/12.92,((new+.055)/1.055)**2.4)
rough=labels@np.array([.57,.47,.85,.76,.67,.85,.58]);metal=np.zeros(len(v))
for l in mesh.loops:
 i=l.vertex_index;albedo.data[l.index].color=tuple(lin[i])+(1.,);pbr.data[l.index].color=(1,float(rough[i]),float(metal[i]),1)
mesh.color_attributes.active_color=albedo
# Report palette region volumes for reproducibility.
print('Semantic vertex populations',dict(zip(['skin','hair','shirt','vest','belt','pants','boots'],np.bincount(np.argmax(labels,axis=1),minlength=7).tolist())),flush=True)
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p/'source.blend'),compress=True)
