import bpy, json, math, os, sys
from pathlib import Path
from mathutils import Vector
from collections import defaultdict
import struct
ROOT=Path(os.environ.get('KAYKIT_ROOT',Path.cwd()/'kaykit-adventure/addons/kaykit_character_pack_adventures/Characters/gltf'))
OUT=Path(os.environ.get('KNIGHT_OUT',Path.cwd()/'knight-pilot/out')); OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
def load(name):
 bpy.ops.import_scene.gltf(filepath=str(ROOT/(name+'.glb')))
 objs=list(bpy.context.selected_objects); rig=next(o for o in objs if o.type=='ARMATURE')
 return rig,[o for o in objs if o.type=='MESH']
rig,knight=load('Knight')
rig.name='PrototypeRig'
source_bones={b.name:b.matrix_local.copy() for b in rig.data.bones}
parts={}
for o in knight: parts[o.name]=o
# combine donor skins into one animation rig; fail instead of silently retargeting nonmatching rigs
for donor in ['Rogue','Mage','Barbarian']:
 r,objs=load(donor)
 assert set(source_bones)=={b.name for b in r.data.bones}
 for b in r.data.bones:
  assert max(abs(a-c) for row1,row2 in zip(b.matrix_local,source_bones[b.name]) for a,c in zip(row1,row2))<1e-5,b.name
 for o in objs:
  if o.name.endswith('_Head') or o.name in ('Mug','Throwable'): 
   bpy.data.objects.remove(o,do_unlink=True);continue
  # preserve exactly the donor bone-relative transforms
  typ,bone,loc,rot,scale,inv=o.parent_type,o.parent_bone,o.location.copy(),o.rotation_quaternion.copy() if o.rotation_mode=='QUATERNION' else o.rotation_euler.copy(),o.scale.copy(),o.matrix_parent_inverse.copy()
  o.parent=rig;o.parent_type=typ;o.parent_bone=bone;o.matrix_parent_inverse=inv;o.location=loc;o.scale=scale
  if o.rotation_mode=='QUATERNION':o.rotation_quaternion=rot
  else:o.rotation_euler=rot
  for mod in o.modifiers:
   if mod.type=='ARMATURE':mod.object=rig
  parts[o.name]=o
 bpy.data.objects.remove(r,do_unlink=True)
# keep original face and base meshes, create a second armor palette
def mat(name,col,metal,rough):
 m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*col,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
 return m
steel=mat('Forged blue steel',(.115,.175,.225),.77,.32)
trim=mat('Antique brass',(.48,.265,.075),.72,.35)
dark=mat('Blackened iron',(.035,.052,.068),.66,.43)
leather=mat('Oxblood leather',(.12,.04,.025),.04,.7)
cloth=mat('Deep wine cloth',(.19,.018,.033),.0,.82)
blade=mat('Honed silver',(.52,.62,.69),.82,.24)
lining=mat('Dark leather lining',(.072,.035,.021),.0,.7)
# Source atlas is divided into eight columns, four rows. Preserve the exact face material.
def recolor(o):
 uv=o.data.uv_layers.active.data
 mats=[steel,trim,dark,leather,cloth,blade,lining]
 o.data.materials.clear()
 for m in mats:o.data.materials.append(m)
 for p in o.data.polygons:
  u=sum(uv[i].uv.x for i in p.loop_indices)/len(p.loop_indices)
  v=sum(uv[i].uv.y for i in p.loop_indices)/len(p.loop_indices)
  c,r=int(u*8),int((1-v)*4)
  if r==0:
   m=steel if c==3 else trim if c==7 else dark if c==4 else leather
  elif r==1:
   m=cloth if c==0 else trim if c==1 or c==5 else blade if c==3 else dark if c in (2,7) else lining
  else:m=cloth if c==2 else dark
  if 'Shield' in o.name and r==1 and c==5:m=cloth
  p.material_index=mats.index(m)
for name in ['Knight_Helmet','Knight_Cape','Knight_Body','Knight_ArmLeft','Knight_ArmRight','Knight_LegLeft','Knight_LegRight','1H_Sword','1H_Sword_Offhand','2H_Sword','Badge_Shield','Round_Shield','Rectangle_Shield','Spike_Shield']:
 o=parts[name].copy();o.data=parts[name].data.copy();o.name='Dusk_'+name;bpy.context.collection.objects.link(o);parts[o.name]=o;recolor(o)
# Keep the same sculpted face, and offer full and helmet-compatible cropped hairstyles.
# The hair is one connected mesh island; two smaller islands are eyebrows.
hairmat=mat('Chestnut hair',(.075,.029,.012),0,.65)
for short in (False,True):
 src=parts['Knight_Head'];o=src.copy();o.data=src.data.copy();o.name='Cropped_Head' if short else 'Dusk_Head'
 bpy.context.collection.objects.link(o);parts[o.name]=o
 uv=o.data.uv_layers.active.data
 o.data.materials.append(hairmat)
 hair_polys=[p for p in o.data.polygons if int(sum(uv[i].uv.x for i in p.loop_indices)/len(p.loop_indices)*8)==1]
 adjacent=defaultdict(list)
 for p in hair_polys:
  p.material_index=1
  for i in p.vertices:adjacent[tuple(round(x,5) for x in o.data.vertices[i].co)].append(p.index)
 remaining=set(p.index for p in hair_polys);islands=[]
 while remaining:
  island=set();stack=[remaining.pop()]
  while stack:
   pi=stack.pop();island.add(pi)
   for vi in o.data.polygons[pi].vertices:
    for other in adjacent[tuple(round(x,5) for x in o.data.vertices[vi].co)]:
     if other in remaining:remaining.remove(other);stack.append(other)
  islands.append(island)
 if short:
  hair=max(islands,key=len)
  for i in {i for pi in hair for i in o.data.polygons[pi].vertices}:
   v=o.data.vertices[i].co
   v.x*=.91;v.y*=.91;v.z=1.496+(v.z-1.496)*.64
# matching armor swaps are full weighted parts instead of overlapping layers
def outfit(prefix):
 return [prefix+'_'+x for x in ('Body','ArmLeft','ArmRight','LegLeft','LegRight')]
presets={
 'dusk_knight': ['Dusk_Head']+['Dusk_'+n for n in outfit('Knight')]+['Dusk_Knight_Helmet','Dusk_Knight_Cape','Dusk_1H_Sword','Dusk_Round_Shield'],
 'original_knight':['Knight_Head']+outfit('Knight')+['Knight_Helmet','Knight_Cape','1H_Sword','Round_Shield'],
 'leather_ranger':['Dusk_Head']+outfit('Rogue')+['Rogue_Cape','1H_Crossbow','Knife_Offhand'],
 'battle_mage':['Cropped_Head']+outfit('Mage')+['Mage_Hat','Mage_Cape','1H_Wand','Spellbook_open'],
 'axe_guard':['Cropped_Head']+outfit('Barbarian')+['Barbarian_Hat','Barbarian_Cape','1H_Axe','Barbarian_Round_Shield'],
 'greatsword':['Dusk_Head']+['Dusk_'+n for n in outfit('Knight')]+['Dusk_Knight_Helmet','Dusk_Knight_Cape','Dusk_2H_Sword']
}
for key,items in presets.items():
 assert all(n in parts for n in items),(key,set(items)-set(parts))
# slots map parts to mutually exclusive equipment groups
slots=defaultdict(list)
for name,o in parts.items():
 if o.parent_type=='BONE':
  slot={'head':'helmet','chest':'cape','handslot.r':'main_hand','handslot.l':'off_hand'}[o.parent_bone]
 else:
  slot=next((s for suffix,s in [('ArmLeft','arm_left'),('ArmRight','arm_right'),('LegLeft','leg_left'),('LegRight','leg_right'),('Body','torso'),('Head','face')] if name.endswith('_'+suffix)),None)
 assert slot,name
 slots[slot].append(name)
 o['equipment_slot']=slot
 o['source_part']=name
manifest={'source':'KayKit Adventurers 1.0, CC0; pinned 672074b73ba276876a19e8816ecdc5241817ab47','default':'dusk_knight','slots':dict(slots),'presets':presets,'two_handed':['Dusk_2H_Sword','2H_Sword','2H_Axe','2H_Crossbow','2H_Staff'],'helmet_faces':{'Mage_Hat':'Cropped_Head','Barbarian_Hat':'Cropped_Head'},'animations':[t.name for t in rig.animation_data.nla_tracks]}
(OUT/'equipment.json').write_text(json.dumps(manifest,indent=2)+'\n')
def show(key):
 for n,o in parts.items():o.hide_render=n not in presets[key];o.hide_set(n not in presets[key]);o.hide_viewport=False
def pose(anim,frame=12):
 for tr in rig.animation_data.nla_tracks:tr.mute=True
 rig.animation_data.action=None
 tr=next(t for t in rig.animation_data.nla_tracks if t.name==anim);tr.mute=False
 bpy.context.scene.frame_set(frame)
 bpy.context.view_layer.update()
# portable runtime asset contains all gear; hide all non-equipped meshes on load via manifest/controller.
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True)
for o in parts.values():o.hide_set(False);o.hide_render=False;o.select_set(True)
bpy.context.view_layer.objects.active=rig
# Blender NLA track output keeps original animation names.
for tr in rig.animation_data.nla_tracks:tr.mute=False
bpy.ops.export_scene.gltf(filepath=str(OUT/'ModularKnight.glb'),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='NLA_TRACKS',export_extras=True,export_yup=True)
# Standalone viewer-friendly GLB keeps the same rig, animations, and only the default gear visible.
raw=(OUT/'ModularKnight.glb').read_bytes();n=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+n])
for node in doc['nodes']:
 if 'mesh' in node and node.get('name') not in presets['dusk_knight']:
  node.pop('mesh');node.pop('skin',None)
chunk=json.dumps(doc,separators=(',',':')).encode();chunk+=b' '*((-len(chunk))%4)
rest=raw[20+n:];(OUT/'DuskKnight.glb').write_bytes(struct.pack('<III',0x46546c67,2,20+len(chunk)+len(rest))+struct.pack('<II',len(chunk),0x4e4f534a)+chunk+rest)
# Blender working file defaults to curated dark fantasy variant.
show('dusk_knight');pose('Idle',12)
bpy.ops.file.pack_all()
# Studio render setup as actual model, no concept art
scene=bpy.context.scene
scene.render.engine='CYCLES';scene.cycles.samples=100;scene.cycles.use_denoising=False
scene.render.resolution_x=760;scene.render.resolution_y=900;scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('Studio World');scene.world.use_nodes=True;scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.19,.22,.27,1);scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.35
scene.view_settings.view_transform='AgX'
floor=mat('Studio slate',(.055,.066,.078),0,.8)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.06));bpy.context.object.data.materials.append(floor)
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
def light(name,loc,power,color,size):
 bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.name=name;o.data.energy=power;o.data.color=color;o.data.shape='DISK';o.data.size=size;aim(o,(0,0,1.1))
light('Key',(-3,-4,6),430,(1,.86,.72),4)
light('Fill',(4,-2,3),260,(.66,.8,1),3)
light('Rim',(1,3,5),560,(.74,.85,1),2.8)
bpy.ops.object.camera_add(location=(3.5,-6.5,3.15));cam=bpy.context.object;aim(cam,(0,0,1.12));cam.data.type='ORTHO';cam.data.ortho_scale=3.75;scene.camera=cam
# Keep source setup in blend, with default gear visible and all other parts hidden from view.
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'ModularKnight.blend'))
for key,anim in [('dusk_knight','Idle'),('leather_ranger','1H_Ranged_Aiming'),('battle_mage','Spellcasting'),('axe_guard','Idle')]:
 show(key);pose(anim,12)
 scene.render.filepath=str(OUT/(key+'.png'));bpy.ops.render.render(write_still=True)
print('DONE',len(parts),len(manifest['animations']))
