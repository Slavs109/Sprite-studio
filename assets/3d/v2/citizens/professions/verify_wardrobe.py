"""Blender technical smoke tests and optional real preview render.
Run: blender -b -t 2 --python verify_wardrobe.py -- --render /tmp/contact.png
"""
import argparse,json,math,sys
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent
V2=HERE.parents[1]
sys.path.insert(0,str(V2/'tools'))
sys.path.insert(0,str(V2.parent/'source-blender'))
sys.path.insert(0,str(HERE))
import build_citizens as legacy
import sculpt_citizen as sc
import wardrobe as w
import hairstyles as hh

SPEC={'head_center':(0,.012,1.43),'head_radii':(.493,.365,.465),'chest_center':(0,0,.76),'chest_radii':(.30,.20,.25),'hand_right':(.438,-.058,.597),'hand_left':(-.438,-.058,.597),'gear_scale':1.0}
def parts():return {p:legacy.Part() for p in ['outfit','headwear','gear','hair','body','face']}
def test_all():
    reports={}
    for role in w.PROFESSIONS:
        ps=parts();chosen=w.apply_profession(role,ps,SPEC)
        stats={}
        for name,p in ps.items():
            assert len(p.c)==len(p.v)==len(p.b),(role,name)
            assert len(p.f)==len(p.k)
            assert all(all(math.isfinite(c) for c in v) for v in p.v)
            assert all(len(f)>=3 and all(0<=i<len(p.v) for i in f) and len(set(f))==len(f) for f in p.f)
            for f in p.f:
                a=Vector(p.v[f[0]])
                # Every polygon has nonzero area.
                area=sum((Vector(p.v[f[i]])-a).cross(Vector(p.v[f[i+1]])-a).length for i in range(1,len(f)-1))
                assert area>1e-12,(role,name,'degenerate polygon',f)
            stats[name]={'vertices':len(p.v),'triangles':sum(len(f)-2 for f in p.f)}
        if chosen['hat']!='none':assert stats['headwear']['vertices']>100
        if chosen['gear']!='none':assert stats['gear']['vertices']+stats['outfit']['vertices']>100
        reports[role]={'selection':chosen,'stats':stats}
    assert len(w.PROFESSIONS)==25
    print('WARDROBE_VALIDATED',len(reports),'roles',sum(sum(p['triangles'] for p in r['stats'].values()) for r in reports.values()),'triangles of distinct modular components')
    return reports
def actual_render(path, roles):
    legacy.clear();scene=bpy.context.scene
    for i,role in enumerate(roles):
        opts=w.role_style(role);c=bpy.data.collections.new(role);scene.collection.children.link(c)
        rig=sc.create_rig(c,role,controls=False)
        root_spec=sc.role_spec(role); root_spec['beard']=False
        ps=sc.peasant_parts(root_spec)
        ps['hair']=legacy.Part()
        hairstyle='long' if role=='queen' else ('bald' if opts['hat'] in ('knight','guard','hood','undead_hood') else ('compact' if opts['hat'] not in ('none','crown','tiara') else opts['hairstyle']))
        hh.apply_hairstyle(hairstyle if hairstyle in hh.HAIRSTYLES else 'compact',ps['hair'],SPEC,color='783825' if role=='queen' else '57321f')
        if role in hh.ROLE_BEARD:hh.apply_beard(hh.ROLE_BEARD[role],ps['hair'],SPEC,color='c9c2b9' if role=='miner' else '57321f')
        w.apply_profession(role,ps,SPEC)
        for name,p in ps.items():
            # bypass per-object unwrap for contact sheet speed, geometry unchanged
            ob=legacy.Part.mesh(p,name,rig,c)
            if ob:ob['module']=name
        row=i//4;col=i%4;rig.location=((col-1.5)*1.63,0, (1-row)*2.95 if len(roles)>4 else 0)
        rig.rotation_euler.z=math.radians(-12)
    bpy.context.view_layer.update()
    d=bpy.data.cameras.new('WardrobePreview');cam=bpy.data.objects.new('WardrobePreview',d);scene.collection.objects.link(cam)
    cam.location=(1.6,-16,6.2 if len(roles)>4 else 4.4);target=Vector((0,0,2.68 if len(roles)>4 else 1.11));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=7.8;scene.camera=cam
    scene.render.engine='BLENDER_WORKBENCH'
    sh=scene.display.shading;sh.light='STUDIO';sh.color_type='VERTEX';sh.show_shadows=True;sh.show_cavity=True;sh.cavity_type='BOTH';sh.studiolight_rotate_z=.65;sh.background_type='WORLD'
    scene.world.color=(.055,.062,.081);scene.view_settings.view_transform='Standard';scene.render.resolution_x=1280;scene.render.resolution_y=1024 if len(roles)>4 else 545;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--render');p.add_argument('--json');p.add_argument('--roles',default='farmer,miner,mage,knight,king,queen,bard,fisher')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    report=test_all()
    if a.json:Path(a.json).write_text(json.dumps(report,indent=2))
    if a.render:actual_render(a.render,a.roles.split(','))
