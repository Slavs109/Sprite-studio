import bpy,numpy as np,json
from pathlib import Path
p=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(p/'pilot.blend'))
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE');o=bpy.data.objects['Peasant_reference_mesh'];scene=bpy.context.scene
for t in rig.animation_data.nla_tracks:t.mute=True
rig.animation_data.action=None
for b in rig.pose.bones:b.matrix_basis.identity()
rest=np.array([v.co for v in o.data.vertices]);edges=np.array([e.vertices[:] for e in o.data.edges]);length=np.linalg.norm(rest[edges[:,0]]-rest[edges[:,1]],axis=1);mask=length>.007
report={}
for t in rig.animation_data.nla_tracks:
 t.mute=False;start=t.strips[0].frame_start;end=t.strips[0].frame_end
 vals=[]
 for phase in (0,.25,.5,.75):
  scene.frame_set(round(start+(end-start)*phase));bpy.context.view_layer.update();dep=bpy.context.evaluated_depsgraph_get();ev=o.evaluated_get(dep);m=ev.to_mesh();v=np.array([v.co for v in m.vertices]);ev.to_mesh_clear()
  ratio=np.linalg.norm(v[edges[:,0]]-v[edges[:,1]],axis=1)[mask]/length[mask];vals.append({'phase':phase,'p99':float(np.percentile(ratio,99)),'max':float(ratio.max()),'p01':float(np.percentile(ratio,1))})
 t.mute=True;report[t.name]=vals
print(json.dumps({a:max(x['p99'] for x in r) for a,r in report.items()}))
(p/'baseline-stretch-report.json').write_text(json.dumps(report,indent=2))
