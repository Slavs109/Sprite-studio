"""Alternative to a monolithic glTF serialization: export category subsets from actual baked source.
Usage: blender -b peasant_sculpt.blend -t 3 --python-exit-code 1 --python ... -- --category locomotion --output DIR
"""
import argparse, json, pathlib, sys, bpy
P=pathlib.Path
here=P(__file__).resolve().parent; manifest=json.loads((here.parent/'animations/motion_manifest.json').read_text())
def main():
    p=argparse.ArgumentParser();p.add_argument('--category',required=True);p.add_argument('--output',required=True);args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    names={k for k,v in manifest['clips'].items() if v['category']==args.category}
    if args.category=='root_motion':names={k+'_root' for k,v in manifest['clips'].items() if v.get('root_motion')}
    if args.category=='daily_life':names.update(['work','interact','emote'])
    rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
    if not rig.animation_data:raise RuntimeError('No baked motion')
    for tr in list(rig.animation_data.nla_tracks):
        if tr.name not in names:rig.animation_data.nla_tracks.remove(tr)
        else:tr.mute=False
    if args.category=='root_motion':
        sys.path.insert(0,str(here.parent/'animations'))
        import bake
        bake.apply(rig,names=[n[:-5] for n in sorted(names)],root_motion=True,nla=True)
        for tr in rig.animation_data.nla_tracks:tr.mute=False
    expected={t.name for t in rig.animation_data.nla_tracks}
    assert expected==names,(expected^names)
    rig.animation_data.action=None
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    for ob in rig.children:
        if ob.type=='MESH':ob.select_set(True)
    bpy.context.view_layer.objects.active=rig
    out=P(args.output);out.mkdir(parents=True,exist_ok=True)
    path=out/(args.category+'_motion.glb')
    bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='NLA_TRACKS',export_force_sampling=True,export_materials='EXPORT',export_texcoords=True)
    import struct
    raw=path.read_bytes();n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n])
    actual={x['name'] for x in g.get('animations',[])};assert actual==expected,(actual^expected)
    print('CATEGORY_COMPLETE',args.category,len(actual),path.stat().st_size,flush=True)
if __name__=='__main__':main()
