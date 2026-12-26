"""Texel-accurate material edge cleanup using actual UV surface positions."""
import json,numpy as np
from PIL import Image
from pathlib import Path
p=Path(__file__).resolve().parent
b=json.loads((p/'uv-bounds.json').read_text());lo=np.array(b['min']);hi=np.array(b['max'])
coords=np.load(p/'uv-positions.npy')[::-1,:,:3];x,y,z=(lo+coords*(hi-lo)).transpose(2,0,1);u=abs(x)
base=np.asarray(Image.open(p/'base-before-tailor.png').convert('RGB'),dtype=float)/255
orm=np.asarray(Image.open(p/'orm-before-tailor.png').convert('RGB'),dtype=float)/255
valid=(coords.sum(axis=-1)>0.004)&(z>.20)&(z<.92)
def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
front=(1-smooth(-.13,.025,y))*valid
lum=base@np.array([.2126,.7152,.0722])
# Paint smooth tailored V panels at UV texel resolution using 3D coordinates.
left_outer=np.interp(z,[.483,.57,.68,.78,.854],[-.32,-.31,-.32,-.27,-.205])
left_inner=np.interp(z,[.483,.55,.72,.854],[.176,.165,.095,.025])
right_inner=np.interp(z,[.483,.55,.72,.854],[.177,.179,.247,.294])
right_outer=np.interp(z,[.483,.57,.68,.78,.854],[.387,.39,.405,.365,.302])
# narrow antialias transition for real UV garment boundaries
vl=smooth(left_outer-.006,left_outer+.006,x)*(1-smooth(left_inner-.006,left_inner+.006,x))
vr=smooth(right_inner-.006,right_inner+.006,x)*(1-smooth(right_outer-.006,right_outer+.006,x))
panel_domain=smooth(.47,.505,z)*(1-smooth(.825,.878,z))*front
vest=np.maximum(vl,vr)*panel_domain
# Preserve broad real volume, not old color bleed.
brown=np.array([.425,.279,.217])
brownshade=.90+.15*smooth(.48,.86,z)
old_brown=(base[:,:,0]<.65)&(base[:,:,1]<.48)
brown_rgb=brownshade[:,:,None]*brown
brown_rgb=brown_rgb*(1-.35*old_brown[:,:,None])+.35*old_brown[:,:,None]*base
base=base*(1-vest[:,:,None])+brown_rgb*vest[:,:,None];orm[:,:,1]=orm[:,:,1]*(1-vest)+.77*vest;orm[:,:,2]*=1-vest
# Shirt V gets a matching clean edge rather than a white paint smear.
shirt_v=smooth(left_inner-.006,left_inner+.006,x)*(1-smooth(right_inner-.006,right_inner+.006,x))
shirt_v*=panel_domain*smooth(.535,.58,z)
ivory=np.array([.9,.84,.755])
shirtshade=.90+.12*smooth(.54,.86,z)
shirt_rgb=ivory*shirtshade[:,:,None]
base=base*(1-shirt_v[:,:,None])+shirt_rgb*shirt_v[:,:,None];orm[:,:,1]=orm[:,:,1]*(1-shirt_v)+.84*shirt_v
# Reference folded linen cuffs: a narrow real-material seam in UV space
# everywhere surrounding the arm's existing sculpted hem.
cuff=.547+.067*(1-smooth(.34,.59,u))
armdom=smooth(.325,.36,u)*(1-smooth(.62,.68,u))*smooth(.46,.49,z)*(1-smooth(.66,.70,z))*valid
above=smooth(cuff-.006,cuff+.006,z);cuffband=armdom*above
# Only the cuff region and adjacent upper sleeve pigment are touched.
upper_weight=cuffband*.93
cuffline=np.exp(-((z-cuff-.017)/.012)**2)*armdom*above
sleeve=ivory*(.91+.10*smooth(.53,.70,z))[:,:,None]+cuffline[:,:,None]*np.array([.035,.035,.028])
base=base*(1-upper_weight[:,:,None])+sleeve*upper_weight[:,:,None];orm[:,:,1]=orm[:,:,1]*(1-upper_weight)+.84*upper_weight
# Keep the actual reconstructed hands clean and warm on the edge below cuff.
below=armdom*(1-above)*smooth(.46,.49,z)
hand=np.array([.955,.715,.435])*(.88+.11*smooth(.46,.57,z))[:,:,None]
base=base*(1-below[:,:,None])+hand*below[:,:,None];orm[:,:,1]=orm[:,:,1]*(1-below)+.57*below
# subtle dark brown seam under the V edge, no floating patch.
seam=np.maximum(np.exp(-((x-left_inner)/.008)**2),np.exp(-((x-right_inner)/.008)**2))*panel_domain*.12
base*=1-seam[:,:,None]
Image.fromarray(np.uint8(np.clip(base,0,1)*255)).save(p/'Peasant_BaseColor.png')
Image.fromarray(np.uint8(np.clip(orm,0,1)*255)).save(p/'Peasant_ORM.png')
for name,idx in [('Peasant_Roughness.png',1),('Peasant_Metallic.png',2)]:
 a=np.uint8(np.clip(orm[:,:,idx],0,1)*255);Image.fromarray(a,'L').save(p/name)
print('Texel garment masks written, vest/neck/cuff pixels',int((vest>.5).sum()),int((shirt_v>.5).sum()),int((cuffband>.5).sum()))
