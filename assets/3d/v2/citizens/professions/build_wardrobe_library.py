"""Generate a reusable editable .blend with separate wardrobe mesh collections.
Run: blender -b -t 2 --python-exit-code 1 --python build_wardrobe_library.py -- --output /absolute/file.blend
"""
import argparse,sys,json
from pathlib import Path
import bpy
HERE=Path(__file__).resolve().parent;V2=HERE.parents[1]
sys.path[:0]=[str(HERE),str(V2/'tools'),str(V2.parent/'source-blender')]
import sculpt_citizen as sc
import build_citizens as legacy
import wardrobe as w
import hairstyles as hh
from verify_wardrobe import SPEC

def build(path):
    legacy.clear();scene=bpy.context.scene
    common=bpy.data.collections.new('COMMON_DEFORM_RIG');scene.collection.children.link(common)
    rig=sc.create_rig(common,'wardrobe',controls=False)
    rig['description']='Shared compatible deform rig; link individual wardrobe Asset objects to the citizen matched skeleton.'
    root=bpy.data.collections.new('PROFESSION_WARDROBES');scene.collection.children.link(root)
    index=[]
    for role in w.PROFESSIONS:
        cfg=w.role_style(role);collection=bpy.data.collections.new(role);root.children.link(collection)
        parts={p:sc.SculptPart() for p in ('outfit','headwear','gear','hair','body','face')}
        w.apply_profession(role,parts,SPEC)
        row={'role':role,'selection':cfg,'modules':[]}
        for slot in ('outfit','headwear','gear','accessory_face'):
            if slot not in parts:continue
            ob=parts[slot].mesh(slot,rig,collection)
            if ob:
                ob.name=role+'_'+slot;ob['slot']=slot;ob['profession']=role;ob.asset_mark()
                ob.asset_data.description=f'Original Tiny Kingdom {role} {slot}; common deform skeleton. Atlas V2.'
                row['modules'].append(ob.name)
        # Display only one profession's overlays by default; others remain editable.
        collection.hide_viewport=role!='farmer';collection.hide_render=role!='farmer'
        index.append(row)
    hairs=bpy.data.collections.new('HAIR_AND_BEARD_VARIANTS');scene.collection.children.link(hairs)
    for cat,names,fn in [('hair',hh.HAIRSTYLES,hh.apply_hairstyle),('beard',hh.BEARDS,hh.apply_beard)]:
        for style in names:
            c=bpy.data.collections.new(cat+'_'+style);hairs.children.link(c);p=sc.SculptPart();fn(style,p,SPEC)
            ob=p.mesh(cat,rig,c)
            if ob:
                ob.name=cat+'_'+style;ob['slot']=cat;ob.asset_mark()
                ob.asset_data.description=f'Original Tiny Kingdom modular {cat}: {style}.'
            c.hide_viewport=True;c.hide_render=True
    # Blender opened on meaningful orientation and selectable rig, with source modules available.
    for o in bpy.context.selected_objects:o.select_set(False)
    rig.select_set(True);bpy.context.view_layer.objects.active=rig
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    path.with_suffix('.json').write_text(json.dumps({'rig_bones':len(rig.data.bones),'roles':index,'hairstyles':list(hh.HAIRSTYLES),'beards':list(hh.BEARDS),'license':'CC0-1.0; original generated geometry'},indent=2))
    print('WARDROBE_BLEND',path,'modules',sum(len(r['modules']) for r in index),'bones',len(rig.data.bones))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',default=str(HERE/'wardrobe_library.blend'))
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    build(args.output)
