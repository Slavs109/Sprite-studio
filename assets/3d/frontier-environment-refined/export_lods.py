"""Non-destructive standalone building and vegetation LOD examples from authored mesh.
Preserve opaque plaster wall/gable, dark structural roof backing and window glass;
aggressive collapse of these closed volumes was rejected in actual Godot screenshot.
Output geometry, camera view comparison still required for promotion.
"""
import bpy,bmesh,math,struct,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).parent
def tri(mesh):mesh.calc_loop_triangles();return len(mesh.loop_triangles)
def patch(p):
 with open(p,'rb') as f:
  f.read(12);n,t=struct.unpack('<II',f.read(8));d=json.loads(f.read(n));tail=f.read()
 for m in d['materials']:
  if m.get('alphaMode')=='BLEND':
   m['alphaMode']='MASK';m['alphaCutoff']=.4;m['doubleSided']=True
 out=json.dumps(d,separators=(',',':')).encode();out+=b' '*((-len(out))%4)
 p.write_bytes(struct.pack('<4sII',b'glTF',2,12+8+len(out)+len(tail))+struct.pack('<II',len(out),0x4E4F534A)+out+tail)
 a=d['accessors'];return sum(a[x['indices']]['count']//3 for m in d['meshes'] for x in m['primitives'])
for family,prefix,pivot,levels in [
 ('Farmhouse','farmhouse__',(-2.6,1.0,0),[('close',.39,12000),('standard',.125,4000)]),
 ('Mature-Oak','oak_0__',(-9.2,-5.0,0),[('close',1.0,5000),('standard',.45,1500)])]:
 for name,ratio,target in levels:
  bpy.ops.wm.open_mainfile(filepath=str(R/'authoring/Frontier-Environment.blend'))
  src=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith(prefix)]
  assert src
  bpy.ops.object.select_all(action='DESELECT');out=[]
  for orig in src:
   ob=orig.copy();ob.data=orig.data.copy();bpy.context.scene.collection.objects.link(ob)
   ob.location-=Vector(pivot)
   preserve_shell=(family=="Farmhouse" and any(name in orig.name for name in ["Old lime render","Shadowed opening","Amber glass"]))
   if ratio<1 and tri(ob.data)>20 and not preserve_shell:
    if 'Textured leaf clusters' in orig.name:
     # Preserve the geometry and UV boundaries of individual leaf cutouts.
     bm=bmesh.new();bm.from_mesh(ob.data);bm.faces.ensure_lookup_table()
     bmesh.ops.delete(bm,geom=[f for i,f in enumerate(bm.faces) if i%3==2],context='FACES')
     bm.to_mesh(ob.data);bm.free()
    else:
     bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob
     mod=ob.modifiers.new('Non-destructive source LOD','DECIMATE');mod.ratio=ratio
     bpy.ops.object.modifier_apply(modifier=mod.name)
   ob.data.validate(verbose=True,clean_customdata=False)
   ob.data.update()
   out.append(ob)
  bpy.ops.object.select_all(action='DESELECT')
  for ob in out:ob.select_set(True)
  bpy.context.view_layer.objects.active=out[0]
  p=R/'lod'/f'{family}-{name}.glb'
  bpy.ops.export_scene.gltf(filepath=str(p),export_format='GLB',use_selection=True,export_yup=True,export_animations=False)
  count=patch(p);print('LOD',p.name,count,'target',target,'PASS' if count<=target else 'FAIL',flush=True)
  assert count<=target,(p.name,count,target)
