"""Verify actual persisted Blender Asset objects and compatible skin bindings."""
import bpy,json,math
from pathlib import Path
from mathutils import Vector
def validate():
    rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
    bones={x.name for x in rig.data.bones}
    count=0;triangles=0;bad=[]
    for ob in bpy.data.objects:
        if ob.type!='MESH':continue
        if not ob.asset_data:bad.append((ob.name,'not Asset Browser marked'))
        if not any(m.type=='ARMATURE' and m.object==rig for m in ob.modifiers):bad.append((ob.name,'missing matching rig'))
        if not ob.data.uv_layers:bad.append((ob.name,'UV unwrapped missing'))
        for group in ob.vertex_groups:
            if group.name not in bones:bad.append((ob.name,'unknown joint',group.name))
        for v in ob.data.vertices:
            weights=[g.weight for g in v.groups]
            if not weights or abs(sum(weights)-1.)>1e-5:bad.append((ob.name,'invalid skin weight',v.index))
        count+=1
        ob.data.calc_loop_triangles();triangles+=len(ob.data.loop_triangles)
    assert count>=70,(count,'not enough modules')
    assert not bad,bad[:25]
    report={'objects':count,'triangles':triangles,'deform_bones':sum(x.use_deform for x in rig.data.bones),'bones':len(bones),'checks':['marked Blender Asset objects','matching armature','UV coordinates','joint names','normalized weights']}
    print('WARDROBE_SAVED_VALIDATION',json.dumps(report))
    Path(bpy.data.filepath).with_name('wardrobe_blend_validation.json').write_text(json.dumps(report,indent=2))
validate()
