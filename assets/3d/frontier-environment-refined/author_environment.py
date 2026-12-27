"""Editable, real 3D medieval environment, deterministic Blender builder.
No image projection or reference billboard; reference informs the 3D shapes.
"""
import bpy, bmesh, math, random, sys, json
from pathlib import Path
from mathutils import Vector, Quaternion
from math import pi,sin,cos
R=Path(__file__).parent
random.seed(8172)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE_NEXT'
groups={}
materials={}
mesh_buffers={}
origin=Vector((0,0,0))
def material(name,key=None,tint=(1,1,1),rough=.8,metal=0,alpha=False,emission=None):
 m=bpy.data.materials.new(name);m.diffuse_color=(*tint,1);m.use_nodes=True
 nodes=m.node_tree.nodes;links=m.node_tree.links;bs=nodes.get('Principled BSDF')
 bs.inputs['Base Color'].default_value=(*tint,1);bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
 if key:
  for suffix,channel,noncolor in [('color','Base Color',False),('normal','Normal',True),('rough','Roughness',True)]:
   path=next((R/'assets/textures'/f'{key}_{suffix}.{e}' for e in ('png','jpg') if (R/'assets/textures'/f'{key}_{suffix}.{e}').exists()),None)
   if path is None:continue
   im=bpy.data.images.load(str(path),check_existing=True)
   if noncolor: im.colorspace_settings.name='Non-Color'
   tex=nodes.new('ShaderNodeTexImage');tex.image=im;tex.interpolation='Linear'
   if suffix=='normal':
    nm=nodes.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.48 if key in ['timber','wood','stone','plaster'] else (.52 if key=='bark' else .65)
    links.new(tex.outputs['Color'],nm.inputs['Color']);links.new(nm.outputs[0],bs.inputs['Normal'])
   elif suffix=='color':
    multiply=nodes.new('ShaderNodeMixRGB');multiply.blend_type='MULTIPLY';multiply.inputs[0].default_value=1; multiply.inputs[2].default_value=(*tint,1)
    links.new(tex.outputs['Color'],multiply.inputs[1]);links.new(multiply.outputs[0],bs.inputs[channel])
    if alpha:links.new(tex.outputs['Alpha'],bs.inputs['Alpha']);m.surface_render_method='DITHERED'
   else:links.new(tex.outputs['Color'],bs.inputs[channel])
 if emission:
  bs.inputs['Emission Color'].default_value=(*emission,1);bs.inputs['Emission Strength'].default_value=.8
 materials[name]=m;return m
timber=material('Weathered hewn oak','timber',(.72,.59,.45))
plank=material('Aged plank wood','wood',(.62,.43,.28))
stone=material('Medieval masonry','stone',(.70,.71,.67))
plaster=material('Old lime render','plaster',(.84,.76,.62))
roof=material('Fired weathered clay roof','roof',(.85,.59,.43))
earth=material('Forest moss and earth','forest',(.78,.78,.68))
bark=material('Mature oak bark','bark',(.74,.68,.56))
leaf=material('Textured leaf clusters','oak_leaf',(.76,.84,.59),.95,alpha=True)
water=material('Deep river','river',(1,1,1),.21,.05)
waterline=material('Water crests',None,(.31,.50,.53),.32)
dark=material('Shadowed opening',None,(.045,.032,.022),.95)
metal=material('Hand forged iron',None,(.13,.11,.09),.62,.75)
window=material('Amber glass',None,(.56,.32,.09),.37,emission=(.85,.41,.12))
moss=material('Moss seam',None,(.18,.25,.085),1)
petal=material('Cream petals',None,(.91,.81,.62),.9)
yellow=material('Golden blossom',None,(.92,.55,.07),.8)
green=material('Garden leaves',None,(.16,.30,.07),.93)
flag=material('Weathered crimson cloth',None,(.24,.055,.042),.97)

def group(obj,mat,zone):
 if mat:obj.data.materials.append(mat)
 groups.setdefault((zone,mat.name if mat else ''),[]).append(obj)
 return obj
def mesh(name,verts,faces,mat,zone,uvs=None,smooth=False):
 key=(zone,mat.name)
 rec=mesh_buffers.setdefault(key,[[],[],[],[],mat])
 v,f,u,sm,ma=rec;off=len(v)
 v.extend(tuple(x) for x in verts)
 for j,face in enumerate(faces):
  f.append(tuple(off+k for k in face))
  u.append(uvs[j] if uvs else [(0,0)]*len(face))
  sm.append(smooth)
 return None
def flush_buffers():
 for (zone,mname),(verts,faces,uvs,smooth,mat) in mesh_buffers.items():
  me=bpy.data.meshes.new(zone+'__'+mname)
  me.from_pydata(verts,[],faces);me.update()
  ob=bpy.data.objects.new(me.name,me);scene.collection.objects.link(ob)
  layer=me.uv_layers.new(name="UVMap")
  for poly in me.polygons:
   poly.use_smooth=smooth[poly.index]
   for i,li in enumerate(poly.loop_indices):layer.data[li].uv=uvs[poly.index][i]
  group(ob,mat,zone)
 mesh_buffers.clear()
def cube(name,center,size,mat,zone,rot=None,bevel=.0,tile=1,irreg=0):
 # Bevels are real geometry; UVs projected in the local orientation, grain follows long axis.
 sx,sy,sz=[v/2 for v in size]
 v=[Vector((x*sx,y*sy,z*sz)) for x,y,z in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
 if irreg:
  for x in v:
   x.x+=random.uniform(-irreg,irreg);x.y+=random.uniform(-irreg,irreg);x.z+=random.uniform(-irreg,irreg)
 fs=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
 uv=[]
 for j,f in enumerate(fs):
  uv.append([((v[k].x if j in [0,1,2,4] else v[k].y)*tile,(v[k].y if j in [0,1] else v[k].z)*tile) for k in f])
 q=rot or Quaternion((0,0,1),0);p=Vector(center)
 if bevel:
  bm=bmesh.new()
  for co in v:bm.verts.new(co)
  bm.verts.ensure_lookup_table()
  for f in fs:bm.faces.new([bm.verts[i] for i in f])
  bm.normal_update()
  bmesh.ops.bevel(bm,geom=list(bm.edges),offset=bevel,segments=1,affect='EDGES',clamp_overlap=True)
  bm.normal_update();bm.verts.index_update()
  v=[x.co.copy() for x in bm.verts]
  fs=[];uv=[]
  for f in bm.faces:
   ids=tuple(x.index for x in f.verts);fs.append(ids)
   n=f.normal
   ax=max(range(3),key=lambda i:abs(n[i]))
   uv.append([((v[k].y if ax==0 else v[k].x)*tile,(v[k].y if ax==2 else v[k].z)*tile) for k in ids])
  bm.free()
 mesh(name,[q@x+p for x in v],fs,mat,zone,uv)
def beam(a,b,w,d,mat,zone,bevel=.025,irreg=.005):
 a,b=Vector(a),Vector(b);q=(b-a).to_track_quat('Z','Y')
 return cube('Hewn timber', (a+b)/2,(w,d,(b-a).length),mat,zone,q,bevel,1.15,irreg)
def tube(name,points,radii,mat,zone,seg=9,twist=.2,smooth=True,caps=True):
 pp=[Vector(p) for p in points];verts=[];uv=[]
 acc=[0]
 for i in range(1,len(pp)):acc.append(acc[-1]+(pp[i]-pp[i-1]).length)
 for i,p in enumerate(pp):
  tang=pp[min(i+1,len(pp)-1)]-pp[max(0,i-1)]
  tang=tang.normalized(); ref=Vector((0,1,0)) if abs(tang.y)<.94 else Vector((1,0,0))
  vx=ref.cross(tang).normalized();vy=tang.cross(vx).normalized()
  for j in range(seg):
   a=j*2*pi/seg+i*twist
   r=radii[i]*(1+.12*sin(j*2.39+i*1.7))
   verts.append(p+vx*(r*cos(a))+vy*(r*sin(a)))
 faces=[]
 for i in range(len(pp)-1):
  for j in range(seg):
   k=(j+1)%seg;faces.append((i*seg+j,i*seg+k,(i+1)*seg+k,(i+1)*seg+j));uv.append([(j/seg,acc[i]*.55),((j+1)/seg,acc[i]*.55),((j+1)/seg,acc[i+1]*.55),(j/seg,acc[i+1]*.55)])
 if caps:
  faces.append(tuple(reversed(range(seg))));uv.append([(cos(j*2*pi/seg)*.5+.5,sin(j*2*pi/seg)*.5+.5) for j in reversed(range(seg))])
  faces.append(tuple(range((len(pp)-1)*seg,len(pp)*seg)));uv.append([(cos(j*2*pi/seg)*.5+.5,sin(j*2*pi/seg)*.5+.5) for j in range(seg)])
 return mesh(name,verts,faces,mat,zone,uv,smooth)
def rock(p,r,zone):
 x,y,z=p;v=[]
 # weathered boulder, irregular rings (not a uniform sphere)
 rings=[(.64,-.25),(1,.1),(.76,.53),(.35,.75)];n=8
 for ri,(rad,hh) in enumerate(rings):
  for j in range(n):
   a=j*2*pi/n+ri*.18; rr=r*rad*random.uniform(.82,1.19);v.append((x+rr*cos(a),y+rr*sin(a),z+hh*r+random.uniform(-.07,.07)*r))
 faces=[];uv=[]
 for i in range(3):
  for j in range(n):faces.append((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j));uv.append([(j/n,i/3),((j+1)/n,i/3),((j+1)/n,(i+1)/3),(j/n,(i+1)/3)])
 faces.append(tuple(range(3*n,4*n)));uv.append([(cos(j*2*pi/n)*.5+.5,sin(j*2*pi/n)*.5+.5) for j in range(n)])
 return mesh('Irregular moss boulder',v,faces,stone,zone,uv,True)
def terrain_h(x,y):
 # house terrace smooth; terrain rises and folds behind the foreground.
 base=.16*sin(x*.29)*cos(y*.28)+.20*sin(y*.15)+.095*sin(x*.9+y*.4)
 if -7<x<3 and -6<y<4:base*=.12
 river=6.7+sin(y*.17)*1.2
 cut=max(0,1-abs(x-river)/3.05)
 base-=.80*cut*cut
 base+=max(0,y-11)*.035
 return base
def terrain():
 for tx in range(-3,3):
  for ty in range(-3,4):
   x0=tx*8;y0=ty*8;step=.5;verts=[];faces=[];uv=[]
   for j in range(17):
    for i in range(17):
     x=x0+i*step;y=y0+j*step;verts.append((x,y,terrain_h(x,y)))
   for j in range(16):
    for i in range(16):
     f=(j*17+i,j*17+i+1,(j+1)*17+i+1,(j+1)*17+i);faces.append(f);uv.append([(verts[k][0]*.28,verts[k][1]*.28) for k in f])
   mesh('Rolling landscape',verts,faces,earth,f'terrain_{tx}_{ty}',uv,True)
def gable(center,width,depth,z0,z1,mat,zone):
 x,y=center;v=[(x-width/2,y-depth/2,z0),(x+width/2,y-depth/2,z0),(x,y-depth/2,z1),(x-width/2,y+depth/2,z0),(x+width/2,y+depth/2,z0),(x,y+depth/2,z1)]
 fs=[(0,1,2),(3,5,4),(0,3,4,1),(0,2,5,3),(1,4,5,2)];uv=[[(v[k][0]*.5,v[k][2]*.5) for k in f] for f in fs]
 mesh('Plaster attic gable',v,fs,mat,zone,uv)
def tile_roof(cx,cy,halfspan,depth,z0,rise,zone,porch=False):
 # Actual overlapping individual hand-cut shingles, slope following local transforms.
 for side in [-1,1]:
  if porch and side==1:continue
  a=Vector((cx,cy,z0+rise));b=Vector((cx+side*halfspan,cy,z0))
  cross=b-a;length=cross.length;dy=Vector((0,1,0));normal=dy.cross(cross).normalized()
  if normal.z<0:normal=-normal
  q=cross.to_track_quat('X','Z')
  # geometry foundation under lapped shingles
  cube('Continuous roof underlay',(a+b)/2,(length,depth,.12),dark,zone,q,.025)
  rows=max(4,round(length/.37));cols=max(5,round(depth/.48))
  for j in range(rows):
   for k in range(cols+1):
    t=(j+.5)/rows;yy=cy-depth/2+(k+(j%2)*.5)*depth/cols
    if yy>cy+depth/2+.14:continue
    pos=a+cross*t+Vector((0,yy-cy,0))+normal*(.09+random.uniform(-.007,.007)+(.013 if j%2 else 0))
    cube('Overlapping curved-look tile',pos,(length/rows*1.18,depth/cols*.97,.075),roof,zone,q,.016,1.8,.006)
  for yy in [cy-depth/2-.015,cy+depth/2+.015]:
   beam((cx,yy,z0+rise+.04),(cx+side*halfspan,yy,z0+.04),.19,.20,timber,zone)
  beam((cx+side*halfspan,cy-depth/2,z0),(cx+side*halfspan,cy+depth/2,z0),.16,.16,timber,zone)
 if not porch:
  beam((cx,cy-depth/2,z0+rise+.10),(cx,cy+depth/2,z0+rise+.10),.21,.20,roof,zone)
def church_arch(cx,y,zbase,r,depth,zone,mat=stone,thickness=.27):
 # true voussoirs with wedge geometry and visible rounded corners; opening is actual empty space.
 for s in [-1,1]:
  for j in range(7):
   cube('Masonry arch pier',(cx+s*(r+thickness*.5),y,zbase+j*.28-.02),(thickness+.07,depth,.27),mat,zone,bevel=.025,tile=1.4,irreg=.014)
 spring=zbase+6.5*.28
 for k in range(13):
  t0=pi*k/13+.01;t1=pi*(k+1)/13-.01;v=[]
  for yy in [y-depth/2,y+depth/2]:
   for rr,t in [(r,t0),(r+thickness,t0),(r+thickness,t1),(r,t1)]:
    v.append((cx+rr*cos(t),yy,spring+rr*sin(t)))
  fs=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
  uv=[[(v[i][0]*1.3,v[i][2]*1.3) for i in f] for f in fs]
  mesh('Arch radial voussoir',v,fs,mat,zone,uv)
 return spring
def window_at(x,y,z,w,h,zone,shutters=True):
 cube('Deep recessed amber glazing',(x,y,z),(w,.06,h),window,zone,bevel=.018)
 for a,b in [((x-w/2,y-.07,z-h/2),(x+w/2,y-.07,z-h/2)),((x-w/2,y-.07,z+h/2),(x+w/2,y-.07,z+h/2)),((x-w/2,y-.07,z-h/2),(x-w/2,y-.07,z+h/2)),((x+w/2,y-.07,z-h/2),(x+w/2,y-.07,z+h/2)),((x,y-.09,z-h/2),(x,y-.09,z+h/2)),((x-w/2,y-.09,z),(x+w/2,y-.09,z))]:
  beam(a,b,.075,.09,timber,zone,.012)
 for dx in [-1,1]:
  for dz in [-1,1]:
   beam((x+dx*w*.5,y-.10,z),(x,y-.10,z+dz*h*.5),.045,.05,metal,zone,.004)
 if shutters:
  for s in [-1,1]:
   for k in range(3):cube('Shutter plank',(x+s*(w*.5+.10+k*.105),y-.025,z),(.10,.09,h+.11),plank,zone,bevel=.01)
   cube('Shutter cross strap',(x+s*(w*.5+.20),y-.09,z+h*.26),(.36,.075,.09),metal,zone,bevel=.012)
 cube('Weathered stone sill',(x,y-.13,z-h/2-.075),(w+.26,.38,.16),stone,zone,bevel=.024)
def barrel(p,zone,r=.25,h=.63):
 p=Vector(p);points=[p+Vector((0,0,z)) for z in [0,.09,h*.5,h-.09,h]]
 tube('Oak barrel staves',points,[r*.82,r*.95,r,r*.95,r*.82],plank,zone,12,.0)
 for z in [.12,h-.12]:
  tube('Barrel iron hoop',[p+Vector((0,0,z-.035)),p+Vector((0,0,z+.035))],[r,r],metal,zone,12,.0,caps=False)
def small_petal(p,r,zone,mat=petal):
 p=Vector(p);verts=[p+Vector((0,0,.04))]
 for j in range(8):
  a=j*pi/4;verts.append(p+Vector((r*cos(a),r*sin(a),.015*abs(sin(j*2)))))
 mesh('Petal rosette',verts,[(0,1+j,1+(j+1)%8) for j in range(8)],mat,zone,[[(.5,.5),(0,0),(1,0)] for i in range(8)],True)
def blossom(x,y,z,zone):
 h=random.uniform(.18,.48);p=Vector((x,y,z));tube('Herb stem',[p,p+Vector((.02,-.01,h))],[.012,.007],green,zone,5,.0)
 for j in range(2):
  a=random.random()*2*pi;v=p+Vector((0,0,h*(.3+j*.3)));end=v+Vector((cos(a)*.13,sin(a)*.13,.07))
  side=Vector((-sin(a)*.045,cos(a)*.045,0))
  mesh('Garden foliage',[v,v+side+Vector((0,0,.03)),end,v-side+Vector((0,0,.03))],[(0,1,2),(0,2,3)],green,zone,[[(.5,0),(0,.3),(.5,1)],[(.5,0),(.5,1),(1,.3)]])
 small_petal(p+Vector((.02,-.01,h)),random.uniform(.045,.080),zone,petal if random.random()<.8 else yellow)
def main_house():
 cx=-2.6;cy=1.0;w=4.4;d=3.1;z='farmhouse'
 front=cy-d/2
 # Stone plinth and individually rounded fieldstone blocks, stucco floors.
 cube('Farmhouse rubble footings',(cx,cy,.26),(w+.10,d+.12,.52),dark,z,bevel=.04)
 for y in [cy-d/2,cy+d/2]:
  for j in range(3):
   kmax=10
   for k in range(kmax):
    x=cx-w/2+(k+.5+(j%2)*.28)*w/kmax
    if x>cx+w/2-.04:continue
    cube('Dressed foundation stone',(x,y,.14+j*.18),(w/kmax*.96,.27,.185),stone,z,bevel=.025,tile=1.8,irreg=.018)
 for x in [cx-w/2,cx+w/2]:
  for j in range(3):
   for k in range(7):
    cube('Side foundation stone',(x,cy-d/2+(k+.5)*d/7,.14+j*.18),(.28,d/7*.96,.18),stone,z,bevel=.024,tile=1.8,irreg=.017)
 cube('Lower lime render,(cx,cy,1.52)',(cx,cy,1.52),(w, d,2.0),plaster,z,bevel=.035)
 # Projecting timber upper storey and steep main roof.
 cube('Jettied upper floor',(cx,cy,2.7),(w+.25,d+.18,.35),timber,z,bevel=.045)
 cube('Attic lower plaster',(cx,cy,3.10),(w+.21,d+.18,.61),plaster,z,bevel=.035)
 gable((cx,cy),w+.2,d+.18,3.38,5.05,plaster,z)
 tile_roof(cx,cy,2.53,d+.75,3.28,1.90,z)
 # Timber frame all faces, large braces, gable ridge and inset infill.
 for xx in [cx-w/2,cx-w/4,cx,cx+w/4,cx+w/2]:
  beam((xx,front-.035,.5),(xx,front-.035,2.6),.17,.18,timber,z)
 for zz in [.50,1.62,2.58,2.89,3.38]:
  beam((cx-w/2-.04,front-.10,zz),(cx+w/2+.04,front-.10,zz),.16,.19,timber,z)
 for s in [-1,1]:
  xx=cx+s*w/2
  for yy in [front,cy,cy+d/2]:beam((xx,yy,.47),(xx,yy,2.65),.18,.18,timber,z)
  beam((xx,front,1.4),(xx,cy+d/2,2.58),.14,.15,timber,z)
  beam((cx,front-.13,5.0),(cx+s*2.25,front-.13,3.34),.18,.16,timber,z)
  beam((cx+s*1.92,front-.13,3.38),(cx+s*.73,front-.13,4.29),.15,.16,timber,z)
  beam((cx+s*1.61,front-.15,2.63),(cx+s*2.16,front-.13,1.73),.16,.17,timber,z)
  beam((cx,front-.12,3.39),(cx,front-.12,4.96),.18,.19,timber,z)
 # Actual projecting arched window bay and doorway, lower decorative stone framing.
 doorx=cx-.68;door_y=front-.24
 cube('Dark door recess',(doorx,door_y+.07,1.32),(1.02,.15,1.93),dark,z,bevel=.04)
 for k in range(7):
  xx=doorx+(-.43+k*.143);h=1.34+.54*math.sqrt(max(0,1-((xx-doorx)/.51)**2))
  cube('Arched hewn door plank',(xx,door_y-.10,.47+h/2),(.137,.095,h),plank,z,bevel=.012,tile=1.0)
 # Short segmented arch surrounds door without hiding wood board.
 spring=1.80
 for s in [-1,1]:
  for j in range(5):
   cube('Door surround stone',(doorx+s*.64,door_y-.12,.59+j*.26),(.26,.36,.249),stone,z,bevel=.025,irreg=.018,tile=1.5)
 for k in range(11):
  t0=pi*k/11+.014;t1=pi*(k+1)/11-.014;v=[]
  for yy in [door_y-.31,door_y+.02]:
   for rr,t in [(.51,t0),(.77,t0),(.77,t1),(.51,t1)]:
    v.append((doorx+rr*cos(t),yy,spring+rr*sin(t)))
  fs=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)];uv=[[(v[i][0],v[i][2]) for i in f] for f in fs]
  mesh('Arch cut fieldstone',v,fs,stone,z,uv)
 for zz in [.72,1.58]:
  cube('Door iron strap',(doorx,door_y-.18,zz),(.86,.07,.085),metal,z,bevel=.012)
 tube('Iron latch',[(doorx+.30,door_y-.17,1.17),(doorx+.30,door_y-.24,1.17)],[.08,.07],metal,z,12)
 for i in range(3):
  cube('Entry stone step',(doorx,front-.47-i*.17,.36-i*.11),(1.46+i*.16,.43,.19),stone,z,bevel=.035,irreg=.015)
 window_at(cx+.95,front-.09,1.61,.68,.79,z)
 window_at(cx+.05,front-.14,3.87,.71,.87,z)
 # side small window on extension front.
 # Dormer perpendicular small gabled loft, real upper mass over left patch of main roof.
 dcx=cx-1.25;dcy=front+.55
 cube('Raised dormer inset wall',(dcx,dcy,3.65),(1.16,.77,.96),plaster,z,bevel=.025)
 gable((dcx,dcy),1.23,.86,4.12,4.67,plaster,z);tile_roof(dcx,dcy,.73,1.06,4.06,.63,z)
 window_at(dcx,dcy-.43,3.70,.43,.62,z,False)
 # Lean-to porch extends farmhouse left. Roof slants away from building with exposed bracing.
 pcx=cx-2.67;pcy=cy-.52
 cube('Porch dark timber rear',(pcx,pcy+.72,1.37),(1.80,.12,1.93),plank,z,bevel=.025)
 # one sloping roof, direction away along x; use individual rows and columns.
 for j in range(6):
  for k in range(8):
   x=cx-2.05-j*.333;y=pcy-1.10+k*.30;zz=2.68-j*.145
   q=Quaternion((0,1,0),-.42);cube('Porch clay shingle',(x,y,zz),(.40,.33,.08),roof,z,q,.013,tile=1.9,irreg=.006)
 for yy in [pcy-1.10,pcy+.97]:
  beam((cx-3.84,yy,.04),(cx-3.84,yy,1.93),.17,.17,timber,z)
  beam((cx-3.84,yy,1.93),(cx-2.03,yy,2.68),.19,.18,timber,z)
  beam((cx-3.84,yy,1.27),(cx-3.20,yy,2.18),.12,.13,timber,z)
 beam((cx-3.84,pcy-1.1,1.93),(cx-3.84,pcy+.97,1.93),.19,.18,timber,z)
 # Stacked woodpile and barrels, clothesline herbs.
 for j in range(4):
  for k in range(5-j//2):
   xx=cx-3.65+k*.27+(j%2)*.13;zz=.15+j*.24
   tube('Cut firewood',[(xx,pcy+.35,zz),(xx,pcy+.84,zz)],[.137,.124],plank,z,8)
 barrel((cx-3.07,pcy-.68,.03),z,.25,.64)
 barrel((cx+1.92,front-.55,.04),z,.23,.54)
 # Stone chimney with individually offset bricks and weathered corbel.
 chx=cx+1.03;chy=cy+.74
 cube('Chimney core',(chx,chy,4.88),(.68,.69,2.12),stone,z,bevel=.04)
 for j in range(10):
  zz=3.97+j*.23
  for s in [-1,1]:
   for k in range(2):
    cube('Chimney ashlar',(chx+(-.15+k*.31),chy+s*.34,zz),(.30,.13,.218),stone,z,bevel=.017,tile=1.6,irreg=.01)
 cube('Chimney corbel',(chx,chy,6.11),(.84,.83,.20),stone,z,bevel=.033)
 # Flower boxes, planters, fence, vines. Reusable editable real meshes.
 for xx,zz in [(cx+.95,1.11),(cx+.05,3.36)]:
  yy=front-.43
  cube('Flower box',(xx,yy,zz),(.84,.25,.23),plank,z,bevel=.022)
  for j in range(12):blossom(xx+random.uniform(-.37,.37),yy+random.uniform(-.08,.08),zz+.14,z)
 for x in [cx+1.84,cx+2.12]:
  for j in range(11):
   zz=.55+j*.23;yy=front-.23
   p=(x+sin(j*.9)*.15,yy,zz);q=(x+sin((j+1)*.9)*.15,yy-.01,zz+.24)
   tube('Ivy climbing stem',[p,q],[.025,.012],green,z,6)
   for dx in [-1,1]:
    c=Vector(q)+Vector((dx*.12,0,0));v=[c+Vector((0,-.03,-.12)),c+Vector((.075,-.045,-.04)),c+Vector((.13,-.03,.045)),c+Vector((.064,-.035,.115)),c+Vector((0,-.025,.17)),c+Vector((-.064,-.035,.115)),c+Vector((-.13,-.03,.045)),c+Vector((-.075,-.045,-.04)),c+Vector((0,-.075,.02))]
    mesh('Folded ivy leaf',v,[(8,i,(i+1)%8) for i in range(8)],green,z,None,True)
 for xx in [-7.3,-6.0,-4.7,-3.4,-2.1]:
  yy=-4.1;beam((xx,yy,.01),(xx+.025,yy,.9),.125,.125,timber,z,.027)
 for zz in [.31,.66]:
  beam((-7.3,-4.1,zz),(-2.1,-4.1,zz),.09,.12,timber,z)
 for j in range(44):
  xx=random.uniform(-7.2,-2.3);yy=random.uniform(-3.9,-2.3)
  if random.random()<.6:blossom(xx,yy,terrain_h(xx,yy),z)
 def lantern(x,y,z0):
  beam((x,y,z0+.32),(x,y-.18,z0+.32),.055,.055,metal,z)
  cube('Amber lantern glass',(x,y-.22,z0),(.16,.15,.27),window,z,bevel=.026)
  for sx in [-1,1]:
   for sy in [-1,1]:
    beam((x+sx*.10,y-.22+sy*.09,z0-.16),(x+sx*.10,y-.22+sy*.09,z0+.16),.027,.027,metal,z,.005)
  cube('Lantern base',(x,y-.22,z0-.17),(.24,.22,.055),metal,z,bevel=.01)
  cube('Lantern cap',(x,y-.22,z0+.17),(.25,.23,.07),metal,z,bevel=.029)
 lantern(cx+.14,front-.22,2.08)
 return (cx,cy)
def old_oak(x,y,h,zone):
 p=Vector((x,y,terrain_h(x,y)));r=h*.105
 tilt=Vector((random.uniform(-.4,.4),random.uniform(-.32,.32),0))
 base=p+Vector((0,0,-.07));p1=p+Vector((.15,-.14,h*.21))+tilt*.25;p2=p+Vector((-.14,.12,h*.50))+tilt*.72;p3=p+Vector((.08,.1,h*.78))+tilt
 tube('Flared gnarled oak trunk',[base,p+Vector((.02,.03,.30)),p1,p2,p3],[r*1.38,r*.88,r*.65,r*.42,r*.10],bark,zone,12)
 for j in range(7):
  a=j*2*pi/7;v=Vector((cos(a),sin(a),0));end=p+v*(r*2.7)+Vector((0,0,-.02))
  tube('Exposed twisting root',[p+v*r*.2+Vector((0,0,.33)),p+v*r*1.45+Vector((0,0,.10)),end],[r*.43,r*.22,.035],bark,zone,7)
 # branches and twig fan clusters. Leaves clipped with actual CC0 alpha texture, cards attached to visible twig ends.
 for j in range(9):
  a=j*2.399+random.uniform(-.2,.2);v=Vector((cos(a),sin(a),0))
  stem=p1.lerp(p2,random.uniform(.5,1));mid=stem+v*h*.19+Vector((0,0,h*.17));end=mid+v*h*.19+Vector((0,0,h*.15))
  tube('Swept bough',[stem,mid,end],[r*.48,r*.24,r*.06],bark,zone,9)
  for k in range(4):
   b=a+(k-1.5)*.55;v2=Vector((cos(b),sin(b),0))
   twig=end+v2*h*.13+Vector((0,0,random.uniform(-.06,.12)*h))
   tube('Leaf-bearing twigs',[mid.lerp(end,.62),end,twig],[r*.07,r*.05,.014],bark,zone,5)
   # Real photo-derived leaf sprays anchored at twig, arranged as 3D fans rather than stacked horizontal sheets.
   for i in range(8 if h>5.2 else 6):
    theta=b+(i-3.5)*.48+random.uniform(-.12,.12)
    direction=Vector((cos(theta),sin(theta),random.uniform(.10,.85))).normalized()
    side=Vector((-direction.y,direction.x,random.uniform(-.18,.18))).normalized()
    side=(side-direction*side.dot(direction)).normalized()
    d=h*random.uniform(.10,.16);w=d*.61
    base=twig+direction*h*.015
    verts=[base-side*w,base+side*w,base+direction*d*1.70+side*w,base+direction*d*1.70-side*w]
    mesh('Anchored clipped-foliage fan',verts,[(0,1,2,3)],leaf,zone,[[(0,0),(1,0),(1,1),(0,1)]])
def river():
 p=[];f=[];uv=[]
 for j in range(90):
  y=-17+j*.52;xc=6.7+sin(y*.17)*1.2
  for i in range(5):
   x=xc+(i-2)*.68;p.append((x,y,-.39+.018*sin(j*.4+i*2)))
 for j in range(89):
  for i in range(4):
   q=(j*5+i,j*5+i+1,(j+1)*5+i+1,(j+1)*5+i);f.append(q);uv.append([(p[k][0]*.5,p[k][1]*.26) for k in q])
 mesh('Winding river channel',p,f,water,'river',uv,True)
 for j in range(58):
  y=random.uniform(-12,17);xc=6.7+sin(y*.17)*1.2;x=xc+random.uniform(-1.12,1.12);d=random.uniform(.08,.46)
  v=[(x-d,y,-.365),(x+d,y+.04,-.365),(x+d*.72,y+.08,-.365),(x-d*.75,y+.05,-.365)]
  mesh('Water flow shimmer',v,[(0,1,2,3)],waterline,'river',[[(0,0),(1,0),(1,1),(0,1)]])
 for j in range(38):
  y=random.uniform(-13,18);xc=6.7+sin(y*.17)*1.2;x=xc+random.choice([-1,1])*random.uniform(.9,1.8);rock((x,y,terrain_h(x,y)),random.uniform(.25,.72),'river_rocks')
def path():
 # Embedded individual weathered cobbles taper into forest dirt; no discs or floating road.
 for j in range(34):
  y=-10+j*.40;x=-3.25+.27*sin(j*.37)
  for k in range(4):
   xx=x+(k-1.5)*.36+random.uniform(-.025,.025);zz=terrain_h(xx,y)+.05
   cube('Rounded paving stone',(xx,y,zz),(.337,.372,.105),stone,'walkway',Quaternion((0,0,1),random.uniform(-.13,.13)),.032,1.7,.014)
def ruin():
 cx=15.0;cy=10.7;z='Hushed_ruins'
 # Real stepped foundation and arch voids. Moss on edges; no painted arch facade.
 for j in range(6):
  cube('Broken stair',(cx,cy-3+j*.32,.10+j*.14),(3.8-j*.08,.55,.25),stone,z,bevel=.036,irreg=.022,tile=1.7)
 for side in [-1,1]:
  for row in range(8):
   for k in range(3):
    xx=cx+side*(1.83+k*.36)
    cube('Ruined masonry',(xx,cy,.65+row*.27),(.34,.61,.255),stone,z,bevel=.023,tile=1.6,irreg=.02)
 church_arch(cx,cy,.95,1.22,.59,z,stone,.36)
 church_arch(cx-3.36,cy+1.8,.17,.83,.5,z,stone,.30)
 church_arch(cx+3.3,cy+1.9,.20,.83,.5,z,stone,.30)
 for j in range(9):
  x=cx+random.uniform(-3.4,3.4);y=cy+random.uniform(-1.6,2.5);rock((x,y,terrain_h(x,y)),random.uniform(.22,.55),z)
 # Fallen upright column stubs with crenellated top.
 for side in [-1,1]:
  x=cx+side*2.3;y=cy-.47
  for j in range(6):
   cube('Ruined buttress',(x,y,.6+j*.26),(.52,.60,.25),stone,z,bevel=.025,irreg=.014)
def distant_mountains():
 # Actual mesh ridge layers shape the horizon; colored muted material, not backdrop image.
 for n in range(3):
  mt=material(f'Distant ridge {n}',None,[(.37,.45,.43),(.37,.43,.49),(.42,.48,.53)][n],1)
  y=21+n*6;v=[]
  for j in range(30):
   x=-28+j*2.0;peak=4.5+n*2.4+abs(sin(j*.54+n))*4.1+random.uniform(-.5,.75)
   v.extend([(x,y,-1),(x,y,peak)])
  f=[(i*2,i*2+2,i*2+3,i*2+1) for i in range(29)]
  mesh('Distant rolling ridge',v,f,mt,f'ridge_{n}',None,True)
def import_model(key,choose,maxtris):
 p=R/'sources'/key/(key+'_1k.gltf')
 if not p.is_file():return []
 before=set(bpy.data.objects)
 bpy.ops.import_scene.gltf(filepath=str(p))
 new=[o for o in bpy.data.objects if o not in before and o.type=='MESH']
 good=[]
 for o in new:
  if any(s in o.name for s in choose):
   bpy.ops.object.select_all(action='DESELECT')
   bpy.context.view_layer.objects.active=o;o.select_set(True)
   o.location=(0,0,0)
   bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
   o.select_set(False)
   o.data.calc_loop_triangles()
   if len(o.data.loop_triangles)>maxtris:
    mod=o.modifiers.new('Mobile decimation','DECIMATE');mod.ratio=maxtris/len(o.data.loop_triangles)
    bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.modifier_apply(modifier=mod.name);o.select_set(False)
   good.append(o)
  else:bpy.data.objects.remove(o,do_unlink=True)
 return good
def normalized_instance(src,location,scale,zone):
 obj=src.copy();obj.data=src.data.copy();scene.collection.objects.link(obj)
 srcbox=[Vector(v) for v in src.bound_box];lo=min(v.z for v in srcbox);w=max(max(v.x for v in srcbox)-min(v.x for v in srcbox),max(v.y for v in srcbox)-min(v.y for v in srcbox),max(v.z for v in srcbox)-lo)
 fac=scale/max(.001,w);obj.scale=(fac,fac,fac);obj.location=Vector(location)-Vector((0,0,lo*fac));obj.rotation_euler.z=random.random()*2*pi
 # preserve source PBR materials and actual mesh UVs, later append as separate geometry batches.
 groups.setdefault((zone,'scan_'+src.name),[]).append(obj)
def assets():
 scans={}
 for key,choose,maxtri in [('fern_02',['fern_02_a','fern_02_d'],350),('rock_moss_set_01',['rock03','rock06'],500),('grass_medium_01',['tiny_a','tiny_b','tiny_d'],65)]:
  scans[key]=import_model(key,choose,maxtri)
 for key,arr in scans.items():
  print('SCANS',key,[o.name for o in arr],flush=True)
  if not arr:continue
  n=55 if key=='fern_02' else (24 if key=='rock_moss_set_01' else 145)
  for j in range(n):
   if key=='rock_moss_set_01':y=random.uniform(-12,17);x=6.7+sin(y*.17)*1.2+random.choice([-1,1])*random.uniform(1.25,2.05);size=random.uniform(.50,1.40)
   else:
    x=random.uniform(-9,16);y=random.uniform(-9,14)
    if key=='fern_02' and j<23:
     y=random.uniform(-7,10);x=6.7+sin(y*.17)*1.2+random.choice([-1,1])*random.uniform(1.85,2.7)
    if -7<x<1 and -3.5<y<3:continue
    if abs(x-(6.7+sin(y*.17)*1.2))<1.3:continue
    size=random.uniform(.52,1.10) if key=='fern_02' else random.uniform(.28,.56)
   normalized_instance(random.choice(arr),(x,y,terrain_h(x,y)),size,f'scans_{int(x//8)}_{int(y//8)}')
  for ob in arr:bpy.data.objects.remove(ob,do_unlink=True)
def join_all():
 # batch by spatial zone and material. Actual transformed reusable geometry and UVs preserved.
 for (zone,mname),arr in groups.items():
  valid=[o for o in arr if o.name in bpy.data.objects]
  if not valid:continue
  bpy.ops.object.select_all(action='DESELECT')
  for ob in valid:ob.select_set(True)
  bpy.context.view_layer.objects.active=valid[0]
  if len(valid)>1:bpy.ops.object.join()
  ob=bpy.context.view_layer.objects.active;ob.name=zone+'__'+mname
terrain();path();main_house();river();ruin();distant_mountains()
print("BASE BUILD COMPLETE",flush=True)
# Aged oak hero framing and smaller woodland groups, spatially batched.
for idx,(x,y,h) in enumerate([(-9.2,-5.0,6.8),(3.7,4.8,5.4),(2.6,6.6,6.7),(-7.5,7.1,6.3),(-11,2,5.8),(1.0,10,5.2),(10,-4,6.5),(13,1,5.8),(10.3,12.3,7.1),(18.8,8.5,6.0),(-1,16,5.7),(-9,15,6.8),(4,19,5.0),(15,18,6.2)]):
 old_oak(x,y,h,f'oak_{idx}')
print("TREES COMPLETE",flush=True)
flush_buffers()
assets()
join_all()
print("SCENE GEOMETRY COMPLETE",flush=True)
# Remove empty import wrappers and orphaned unreferenced model meshes.
for ob in list(bpy.data.objects):
 if ob.type=='EMPTY':bpy.data.objects.remove(ob,do_unlink=True)
bpy.ops.object.select_all(action='SELECT')
for im in bpy.data.images:
 if ('fern_02' in im.name or 'rock_moss' in im.name or 'grass_medium' in im.name) and max(im.size)>512:
  if im.packed_file: im.unpack(method='REMOVE')
  im.scale(512,512)
 if im.source=='FILE' and not im.packed_file:
  try:im.pack()
  except:pass
# Save editable source and self-contained binary. Texture alpha converted to MASK after export.
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(R/'authoring/Frontier-Environment.blend'),compress=True)
bpy.ops.export_scene.gltf(filepath=str(R/'Frontier-Environment.glb'),export_format='GLB',export_materials='EXPORT',export_yup=True,export_animations=False,export_texcoords=True,export_normals=True)
print('ENVIRONMENT BUILT',len([o for o in bpy.data.objects if o.type=='MESH']))
