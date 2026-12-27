"""Retrieve selected CC0 source materials and models, verified official checksums."""
import urllib.request,json,hashlib,zipfile,io,concurrent.futures
from pathlib import Path
from PIL import Image,ImageOps
import numpy as np
R=Path(__file__).parent
H={"User-Agent":"Slavs109 Sprite Studio individual asset preparation (https://github.com/Slavs109/Sprite-studio)"}
def get(url):
 for attempt in range(3):
  try:return urllib.request.urlopen(urllib.request.Request(url,headers=H),timeout=80).read()
  except Exception:
   if attempt==2:raise
def api(path):return json.loads(get("https://api.polyhaven.com/"+path))
def ambient(pair):
 key,name=pair
 u=f"https://ambientcg.com/get?file={key}_1K-JPG.zip"
 raw=get(u);z=zipfile.ZipFile(io.BytesIO(raw))
 result={"provider":"ambientCG","asset_id":key,"license":"CC0 1.0","source":f"https://ambientcg.com/view?id={key}","download":u,"zip_sha256":hashlib.sha256(raw).hexdigest(),"derived":{}}
 for kind,match in [('color','Color'),('normal','NormalGL'),('rough','Roughness')]:
  matches=[n for n in z.namelist() if f"_{match}." in n]
  if not matches:continue
  img=Image.open(io.BytesIO(z.read(matches[0]))).convert("RGB")
  img.thumbnail((768,768),Image.Resampling.LANCZOS)
  out=R/'assets/textures'/f'{name}_{kind}.jpg';img.save(out,quality=87,subsampling=0 if kind=='normal' else 2)
  result['derived'][out.name]={"source":matches[0],"sha256":hashlib.sha256(out.read_bytes()).hexdigest()}
 return result
def model(key):
 x=api("files/"+key)["gltf"]["1k"]["gltf"]
 p=R/'sources'/key;p.mkdir(exist_ok=True)
 rows={}
 for name,m in [(x['url'].split('/')[-1],x),*x['include'].items()]:
  b=get(m['url']);assert hashlib.md5(b).hexdigest()==m['md5'],name
  dst=p/name;dst.parent.mkdir(exist_ok=True,parents=True);dst.write_bytes(b);rows[name]={"url":m['url'],"md5":m['md5']}
 return {"provider":"Poly Haven","asset_id":key,"source":f"https://polyhaven.com/a/{key}","license":"CC0 1.0","files":rows}
def leaf():
 f=api("files/tree_small_02"); out={}
 for key in ['leaves_alpha','leaves_diff','leaves_nor_gl','leaves_rough']:
  print("leaf",key,list(f[key]['1k']),flush=True)
  # choose jpg or png; masks use grayscale; select highest quality preferred png if offered.
  m=next((f[key]['1k'][x] for x in ['png','jpg','exr'] if x in f[key]['1k']),None)
  raw=get(m['url']);assert hashlib.md5(raw).hexdigest()==m['md5'];out[key]=(Image.open(io.BytesIO(raw)).convert('RGB'),m)
 c=out['leaves_diff'][0];a=ImageOps.grayscale(out['leaves_alpha'][0]).resize(c.size)
 c.putalpha(a);c.thumbnail((768,768),Image.Resampling.LANCZOS);c.save(R/'assets/textures/oak_leaf_color.png')
 for key,name in [('leaves_nor_gl','oak_leaf_normal'),('leaves_rough','oak_leaf_rough')]:
  img=out[key][0];img.thumbnail((768,768),Image.Resampling.LANCZOS);img.save(R/'assets/textures'/f'{name}.jpg',quality=90)
 return {"provider":"Poly Haven","asset_id":"tree_small_02 leaves only","source":"https://polyhaven.com/a/tree_small_02","license":"CC0 1.0","files":{k:{"url":v[1]['url'],"md5":v[1]['md5']} for k,v in out.items()}}
jobs=[('ambient',('WoodSiding008','timber')),('ambient',('Wood001','wood')),('ambient',('Rocks025','stone')),('ambient',('Plaster002','plaster')),('ambient',('RoofingTiles015C','roof')),('ambient',('Ground024','forest')),('ambient',('Bark001','bark')),('model','fern_02'),('model','rock_moss_set_01'),('model','grass_medium_01'),('leaf',None)]
def run(x):
 try:return ambient(x[1]) if x[0]=='ambient' else model(x[1]) if x[0]=='model' else leaf()
 except Exception as e:return {"error":str(e),"job":x}
with concurrent.futures.ThreadPoolExecutor(max_workers=7) as pool:
 rows=[]
 for r in pool.map(run,jobs): print(r.get('asset_id',r),flush=True);rows.append(r)
(R/'sources/source-manifest.json').write_text(json.dumps(rows,indent=2))
assert not any('error' in r for r in rows), rows
