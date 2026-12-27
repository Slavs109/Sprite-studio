"""Export reusable modules with authored UVs and PBR, preserving shared world placement."""
import bpy,struct,json
from pathlib import Path
R=Path(__file__).parent
bpy.ops.wm.open_mainfile(filepath=str(R/'authoring/Frontier-Environment.blend'))
mods={'Farmhouse':('farmhouse__','walkway__'),'Landscape':('terrain_','river__','river_rocks__','ridge_'),'Woodland':('oak_','scans_'),'Hushed-Ruins':('Hushed_ruins__',)}
allmesh=[o for o in bpy.data.objects if o.type=='MESH']
assigned=set()
for name,prefix in mods.items():
 bpy.ops.object.select_all(action='DESELECT')
 selected=[o for o in allmesh if o.name.startswith(prefix)]
 for o in selected:o.select_set(True);assigned.add(o.name)
 assert selected,name
 bpy.context.view_layer.objects.active=selected[0]
 p=R/'modules'/f'{name}.glb'
 bpy.ops.export_scene.gltf(filepath=str(p),export_format='GLB',use_selection=True,export_yup=True,export_animations=False,export_texcoords=True,export_normals=True)
 with open(p,'rb') as f:
  f.read(12);n,t=struct.unpack('<II',f.read(8));d=json.loads(f.read(n));b=f.read()
 for m in d['materials']:
  if m.get('alphaMode')=='BLEND':
   m['alphaMode']='MASK';m['alphaCutoff']=.40;m['doubleSided']=True
 out=json.dumps(d,separators=(',',':')).encode();out+=b' '*((-len(out))%4)
 p.write_bytes(struct.pack('<4sII',b'glTF',2,12+8+len(out)+len(b))+struct.pack('<II',len(out),0x4E4F534A)+out+b)
 a=d['accessors'];print('MODULE',name,sum(a[x['indices']]['count']//3 for m in d['meshes'] for x in m['primitives']),p.stat().st_size,flush=True)
assert len(assigned)==len(allmesh),(len(assigned),len(allmesh),[o.name for o in allmesh if o.name not in assigned])
