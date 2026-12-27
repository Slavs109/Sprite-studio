"""Create natural branch-spray cutout from the CC0 Poly Haven leaf scan atlas."""
from PIL import Image,ImageDraw,ImageFilter,ImageOps
import math,random,numpy as np
from pathlib import Path
p=Path(__file__).parent/'assets/textures'
src=Image.open(p/'oak_leaf_color.png').convert('RGBA')
# isolated vein-bearing actual leaves inside the source scan, clipped by hand to their edge.
boxes=[(44,38,145,111),(15,140,132,217),(17,241,127,299),(146,322,273,390),(153,509,281,574),(29,456,144,534),(136,677,250,751)]
patches=[]
for a,b,c,d in boxes:
 im=src.crop((a,b,c,d)).convert('RGB').resize((150,86))
 # Soft elliptical cutout leaves; colors and veins derived from the CC0 scan.
 mask=Image.new('L',(150,86));dr=ImageDraw.Draw(mask)
 dr.polygon([(1,43),(19,19),(50,5),(89,3),(120,16),(147,36),(127,59),(93,78),(52,82),(18,65)],fill=255)
 mask=mask.filter(ImageFilter.GaussianBlur(.8));im.putalpha(mask);patches.append(im)
random.seed(22)
atlas=Image.new('RGBA',(512,512),(50,79,35,0));draw=ImageDraw.Draw(atlas)
# Three connected fine branches; texture cutout follows physical twig geometry/shadow.
for end in [(90,65),(265,35),(450,96)]:
 draw.line([(256,500),(256,300),end],fill=(93,79,42,255),width=6)
for branch,end in enumerate([(90,65),(265,35),(450,96)]):
 for step in range(1,6):
  t=step/6;bx=256+(end[0]-256)*t;by=300+(end[1]-300)*t
  for sg in [-1,1]:
   leaf=patches[(branch*4+step*2+sg)%len(patches)].copy()
   factor=random.uniform(.68,.90);leaf=leaf.resize((int(150*factor),int(86*factor)),Image.Resampling.LANCZOS)
   ang=sg*random.uniform(24,58)+(end[0]-256)*.055
   leaf=leaf.rotate(ang,expand=True,resample=Image.Resampling.BICUBIC)
   dx=sg*leaf.width*.34;dy=-leaf.height*.25
   atlas.alpha_composite(leaf,(round(bx+dx-leaf.width/2),round(by+dy-leaf.height/2)))
atlas.save(p/'oak_leaf_color.png')
# Normal map follows luminance vein and subtle relief; replace incorrect UV-atlas source normals.
a=np.array(atlas.convert('RGB'),dtype=np.float32).mean(-1)/255
dy,dx=np.gradient(a);nz=np.ones_like(a);n=np.stack([-dx*1.8,-dy*1.8,nz],-1);n/=np.linalg.norm(n,axis=-1,keepdims=True)
Image.fromarray(np.uint8((n*.5+.5)*255),'RGB').save(p/'oak_leaf_normal.jpg',quality=92)
Image.new('RGB',(512,512),(215,215,215)).save(p/'oak_leaf_rough.jpg',quality=92)
