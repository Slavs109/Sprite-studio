"""Rebuild role prefabs and cross-view evidence from shared sculpt/rig/wardrobe source.
Run from repo root in Blender 4.3+. No third-party meshes; source-derived motions.
"""
import argparse, json, pathlib, sys, os, math, hashlib
from mathutils import Vector
import bpy
HERE=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import sculpt_citizen as s
import wardrobe,bake
V2=HERE.parent
WORK={
'peasant':['hoe','carry','water','harvest'],'farmer':['plant','water','harvest','hoe'],'rancher':['feed_animals','carry','pet_animal','milk_cow'],
'fisher':['fish','carry','eat'],'miner':['mine','carry','hurt'],'lumberjack':['chop','carry','saw'],'builder':['hammer','build','repair'],
'blacksmith':['hammer','blacksmith','repair'],'carpenter':['saw','hammer','carry'],'tailor':['sew','trade','talk'],'chef':['cook','eat','drink'],
'merchant':['trade','carry','talk'],'innkeeper':['drink','cook','talk'],'healer':['heal','kneel','talk'],'alchemist':['brew_potion','cast','read'],
'mage':['cast','read','magic_attack'],'scholar':['read','write','talk'],'guard':['patrol','ready','block','attack'],'knight':['attack','block','sword_attack','parry'],
'archer':['shoot','ready','bow_attack'],'bard':['play_instrument','dance','cheer'],'king':['talk','wave','kneel'],'queen':['talk','wave','dance'],
'noble':['talk','read','trade'],'undead':['attack','hurt','die','ready']
}
def available(role):
    core=['idle','walk','run','talk','work','interact','emote']
    return list(dict.fromkeys(core+[c for c in WORK.get(role,[]) if c in bake.C]))
def pack_header(path):
    import struct
    raw=path.read_bytes();l=struct.unpack_from('<I',raw,12)[0]
    return json.loads(raw[20:20+l])
def asset_record(path,role,variant,clips):
    g=pack_header(path);pr=[p for m in g['meshes'] for p in m['primitives']]
    tri=sum(g['accessors'][p['indices']]['count']//3 for p in pr)
    return {'role':role,'variant':variant,'file':str(path.name),'size_bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'joints':len(g['skins'][0]['joints']),'triangles':tri,'clips':[a['name'] for a in g.get('animations',[])],
            'mesh_modules':[n['name'] for n in g['nodes'] if 'mesh' in n],'materials':len(g.get('materials',[])),
            'texture_images':len(g.get('images',[]))}
def build(out,roles,variants=False):
    out.mkdir(parents=True,exist_ok=True)
    records=[]
    for role in roles:
        rig,objs=s.run(out,export=True,role=role,skip_render=True,clips=available(role))
        p=out/'exports/glb'/f'{role}_sculpt.glb'; records.append(asset_record(p,role,role,available(role)))
        print('ROLE_COMPLETE',role,records[-1]['triangles'],len(records[-1]['clips']),flush=True)
        # Avatar categories are shared meshes/rigs; keep source .blend for actual artist editing.
    if variants:
        for name,spec in s.PRESETS.items():
            rig,objs=s.run(out,export=True,role='peasant',spec=spec,variant_name='citizen_'+name,skip_render=True,clips=['idle','walk','run','talk','work'])
            p=out/'exports/glb'/f'citizen_{name}_sculpt.glb';records.append(asset_record(p,'peasant','citizen_'+name,['idle','walk','run','talk','work']))
    (out/'citizens').mkdir(exist_ok=True);(out/'citizens'/'asset_manifest.json').write_text(json.dumps(records,indent=2))
    print('LIBRARY_COMPLETE',len(records),flush=True)
def main():
    p=argparse.ArgumentParser();p.add_argument('--output',default=str(V2));p.add_argument('--roles',default='all');p.add_argument('--variants',action='store_true')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    roles=list(wardrobe.PROFESSIONS) if args.roles=='all' else args.roles.split(',')
    build(pathlib.Path(args.output).resolve(),roles,args.variants)
if __name__=='__main__':main()
