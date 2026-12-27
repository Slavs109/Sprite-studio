"""Second-look material corrections using exact CC0 source photos, not image projection."""
import urllib.request,hashlib,zipfile,io,json
from pathlib import Path
from PIL import Image,ImageEnhance
import numpy as np
R=Path(__file__).parent;P=R/'assets/textures'
H={'User-Agent':'Slavs109 Sprite Studio owner-requested individual asset preparation (https://github.com/Slavs109/Sprite-studio)'}
def download(key,name):
 url=f'https://ambientcg.com/get?file={key}_1K-JPG.zip'
 raw=urllib.request.urlopen(urllib.request.Request(url,headers=H),timeout=80).read()
 z=zipfile.ZipFile(io.BytesIO(raw))
 result={"provider":"ambientCG","asset_id":key,"license":"CC0 1.0","source":f"https://ambientcg.com/view?id={key}","download":url,"zip_sha256":hashlib.sha256(raw).hexdigest(),"derived":{}}
 for kind,match in [('color','Color'),('normal','NormalGL'),('rough','Roughness')]:
  n=next(n for n in z.namelist() if f'_{match}.' in n)
  im=Image.open(io.BytesIO(z.read(n))).convert('RGB');im.thumbnail((768,768))
  dst=P/f'{name}_{kind}.jpg';im.save(dst,quality=87,subsampling=0 if kind=='normal' else 2)
  result['derived'][dst.name]={'source':n,'sha256':hashlib.sha256(dst.read_bytes()).hexdigest()}
 return result
rows=[download('Ground037','forest'),download('Bark006','bark')]
# Weathered grain on actual beams: use Wood001 oak grain rather than transverse siding texture.
for suffix in ['color','normal','rough']:
 im=Image.open(P/f'wood_{suffix}.jpg')
 im.save(P/f'timber_{suffix}.jpg',quality=92)
# Clip single tile from authentic clay atlas and recolor weathered terracotta to reference palette.
for suffix in ['color','normal','rough']:
 im=Image.open(P/f'roof_{suffix}.jpg');w,h=im.size
 im=im.crop((int(w*.274),int(h*.17),int(w*.395),int(h*.285))).resize((512,512),Image.Resampling.LANCZOS)
 im.save(P/f'roof_{suffix}.jpg',quality=94)
def tone(name,factors,sat):
 p=P/f'{name}_color.jpg';im=Image.open(p).convert('RGB')
 im=ImageEnhance.Color(im).enhance(sat);a=np.asarray(im,dtype=np.float32)*np.array(factors)
 Image.fromarray(np.uint8(np.clip(a,0,255))).save(p,quality=94)
tone('timber',(.61,.47,.37),1.2);tone('wood',(.77,.62,.48),1.17)
tone('roof',(1.26,.81,.58),1.3);tone('bark',(.79,.67,.52),1.15)
tone('forest',(.91,.99,.77),1.10);tone('stone',(.79,.82,.84),.9);tone('plaster',(.94,.86,.75),1.15)
p=R/'sources/source-manifest.json';old=json.loads(p.read_text());old.extend(rows);old.append({'derivations':'Reference candidate v2: Wood001 maps for hewn timber (toned), real tile crop from RoofingTiles015C, darker clay/wood/stone/plaster and forest/bark photo tones; source assets remain CC0','derived_after_tone':{x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in P.glob('*_color.jpg')}})
p.write_text(json.dumps(old,indent=2))
