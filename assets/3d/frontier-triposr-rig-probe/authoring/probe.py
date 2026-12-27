import bpy,bmesh,math,os,json,numpy as np
from mathutils import Vector,Matrix,Quaternion
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath('source-upright.glb'))
o=next(o for o in bpy.context.scene.objects if o.type=='MESH');bpy.context.view_layer.objects.active=o;o.select_set(True)
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
# remove only tiny disconnected islands; preserve fused main topology
bm=bmesh.new();bm.from_mesh(o.data);bm.verts.ensure_lookup_table()
seen=set();islands=[]
for v in bm.verts:
 if v in seen:continue
 q=[v];seen.add(v);comp=[]
 while q:
  x=q.pop();comp.append(x)
  for e in x.link_edges:
   n=e.other_vert(x)
   if n not in seen:seen.add(n);q.append(n)
 islands.append(comp)
islands.sort(key=len,reverse=True);sizes=[len(x) for x in islands];remove=[v for c in islands[1:] if len(c)<100 for v in c]
bmesh.ops.delete(bm,geom=remove,context='VERTS')
bm.to_mesh(o.data);bm.free();o.data.update()
# Normalize to an upright +Z 1.6m candidate facing -Y; raw +X front.
raw=np.array([list(v.co) for v in o.data.vertices]);floor=float(raw[:,2].min());top=float(raw[:,2].max());scale=1.60/(top-floor);center_lateral=.025
def tr(v):return Vector(((v[1]-center_lateral)*scale,-v[0]*scale,(v[2]-floor)*scale))
for v in o.data.vertices:v.co=tr(v.co)
for p in o.data.polygons:p.use_smooth=True
# candidate cleanup decimation retains colored surface and source fused topology.
dec=o.modifiers.new('Probe decimation','DECIMATE');dec.ratio=.66;dec.use_collapse_triangulate=True;bpy.ops.object.modifier_apply(modifier=dec.name)
o.name='Reconstructed farmer fused sculpt (probe only)'
o.data.calc_loop_triangles(); print('source islands',sizes,'removed',len(remove),'remaining verts',len(o.data.vertices),'tris',len(o.data.loop_triangles),'colors',[x.name for x in o.data.color_attributes])
arm=bpy.data.armatures.new('Limited head tilt probe');rig=bpy.data.objects.new('Limited head tilt probe',arm);bpy.context.collection.objects.link(rig);bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
base=arm.edit_bones.new('FixedBody');base.head=tr((.12,.02,-.15));base.tail=tr((.11,.02,.17))
head=arm.edit_bones.new('ProbeHead');head.head=base.tail;head.tail=tr((.11,.02,.40));head.parent=base
bpy.ops.object.mode_set(mode='OBJECT')
g0=o.vertex_groups.new(name='FixedBody');g1=o.vertex_groups.new(name='ProbeHead')
# Preserve pitchfork at x-lateral left and basket at back; only upper face/hat weighted.
def smooth(v,a,b):
 t=max(0,min(1,(v-a)/(b-a)));return t*t*(3-2*t)
weights=[]
for v in o.data.vertices:
 # convert current normalized coordinate back to raw normalized TripoSR axes
 xx=-v.co.y/scale; yy=v.co.x/scale+center_lateral;zz=v.co.z/scale+floor
 w=smooth(zz,.145,.275)*smooth(yy,-.21,-.145)*smooth(xx,-.15,-.055)
 # fully weight crown region, except left fork tip
 if zz>.35 and yy>-.17:w=1.
 g0.add([v.index],1-w,'REPLACE');g1.add([v.index],w,'REPLACE');weights.append(w)
o.parent=rig;mod=o.modifiers.new('Probe skin','ARMATURE');mod.object=rig
p=rig.pose.bones['ProbeHead'];p.rotation_mode='QUATERNION'
q=p.bone.matrix_local.to_quaternion()
for fr,deg in [(1,0),(31,7),(61,0)]:
 p.rotation_quaternion=q.inverted()@Quaternion(Vector((0,0,1)),math.radians(deg))@q
 p.keyframe_insert(data_path='rotation_quaternion',frame=fr)
rig.animation_data.action.name='HeadTilt_Probe_ONLY'
sc=bpy.context.scene
def deformed(fr):
 sc.frame_set(fr);bpy.context.view_layer.update();ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();a=np.array([list(v.co) for v in m.vertices]);ev.to_mesh_clear();return a
a=deformed(1);b=deformed(31);d=np.linalg.norm(b-a,axis=1);w=np.array(weights)
report={'source_islands':sizes,'removed_disconnected_vertices':len(remove),'remaining_vertices':len(o.data.vertices),'remaining_triangles':len(o.data.loop_triangles),'bone_count':2,'clip':'HeadTilt_Probe_ONLY','frames':[1,31,61],'head_turn_deg':7,'vertices_moved_over_1mm':int((d>.001).sum()),'max_displacement_m':float(d.max()),'fixed_weight_vertices':int((w<.0001).sum()),'fixed_max_displacement_m':float(d[w<.0001].max()),'blended_transition_vertices':int(((w>.0001)&(w<.9999)).sum()),'result':'LIMITED_RIG_PROBE_NOT_APPROVED','limitation':'One main fused component contains fork, gripping hand, boot, basket and body; no independent accessory or limb animation; no production retopology.'}
print(json.dumps(report));json.dump(report,open('probe-report.json','w'),indent=2)
sc.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('farmer-rig-probe.blend'));bpy.ops.export_scene.gltf(filepath=os.path.abspath('farmer-rig-probe.glb'),export_format='GLB',export_animations=True)
sc.render.engine='BLENDER_WORKBENCH';sc.display.shading.light='STUDIO';sc.display.shading.color_type='VERTEX';sc.display.shading.show_shadows=True;sc.display.shading.show_cavity=True;sc.display.shading.background_type='WORLD';sc.world=bpy.data.worlds.new('Probe world');sc.world.color=(.10,.10,.10)
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=1.92;cam.location=(1.0,-4,1.45);cam.rotation_euler=(Vector((0,-.04,.8))-cam.location).to_track_quat('-Z','Y').to_euler();sc.camera=cam;sc.render.resolution_x=700;sc.render.resolution_y=780;sc.render.resolution_percentage=100
for fr,name in [(1,'probe-neutral.png'),(31,'probe-headturn.png')]:
 sc.frame_set(fr);sc.render.filepath=os.path.abspath(name);bpy.ops.render.render(write_still=True)
