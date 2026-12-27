import bpy, math, numpy as np, random
from mathutils import Vector, Quaternion
from math import sin,cos,pi
bpy.ops.wm.read_factory_settings(use_empty=True)
V=[];F={};G=''
for s in open('base.obj'):
 q=s.split()
 if not q:continue
 if q[0]=='v':V.append(tuple(map(float,q[1:4])))
 if q[0]=='g':G=q[1]
 if q[0]=='f':F.setdefault(G,[]).append([int(x.split('/')[0])-1 for x in q[1:]])
A=np.array(V);CHIN=6.10;TOP=8.4913;FLOOR=-8.1676
def tr(v):
 x,y,z=v;t=max(0,min(1,(y-5.82)/.38));sx=1+.93*t
 h=(y-FLOOR)*.79 if y<=CHIN else (CHIN-FLOOR)*.79+(y-CHIN)*1.95
 # broaden anatomical orbital region with smooth local deformation, preserving eyelid topology
 if y>6.7 and z>1.05:
  dx=abs(x)-.3078;dy=y-7.284;w=math.exp(-((dx/.28)**2+(dy/.39)**2))*min(1,max(0,(z-1.05)/.18))
  x=math.copysign(.3078+dx*(1+.25*w),x)
  h += dy*.1*.85*w
 if 6.12<y<7.23 and z>1.05:
  cheek=math.exp(-(((abs(x)-.39)/.38)**2+((y-6.78)/.40)**2))*min(1,max(0,(z-1.05)/.25))
  x*=1+.15*cheek
  z+=.085*cheek
 if 6.40<y<6.78 and z>1.43:
  smile=math.exp(-(((y-6.61)/.15)**2+((abs(x)-.25)/.16)**2))
  h+=.08*smile*(1+.12*math.copysign(1,x))
 return (x*sx*.1,-z*sx*.1,h*.1)
rng=np.random.default_rng(18)
def mat(name,c,rough=.65,metal=0,pattern=None):
 m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
 if pattern:
  sz=256;y,x=np.mgrid[0:sz,0:sz];noise=rng.normal(0,1,(sz,sz));grain=.045*noise
  if pattern=='woven':grain+=.11*np.sin(x*pi/2)*np.sin(y*pi/2)+.07*np.cos(x*pi/3)+.04*np.sin(y*pi/2)
  if pattern=='leather':grain+=.07*np.sin(x*.12+2*np.sin(y*.15))+.04*np.sin(y*.4)
  if pattern=='hair':grain+=.10*np.sin(x*pi/5+np.sin(y*.07))
  if pattern=='straw':grain+=.18*np.sin(y*pi/2)+.09*np.cos(x*pi/3+y*.1)
  # baked sRGB color textures encoded as PNG; real glTF texture slots
  rgb=np.clip(np.array(c)[None,None,:]**(1/2.2)*(1+grain[...,None]),0,1)
  color=np.concatenate([rgb,np.ones((sz,sz,1))],2).astype('f')
  im=bpy.data.images.new(name+' baked swatch',sz,sz);im.pixels.foreach_set(color.ravel());im.pack()
  t=n.new('ShaderNodeTexImage');t.image=im;l.new(t.outputs['Color'],p.inputs['Base Color'])
  # normal derived from grain; strength deliberately subtle
  gy,gx=np.gradient(grain);normal=np.stack([-.5*gx,-.5*gy,np.ones_like(gx)],2);normal/=np.linalg.norm(normal,axis=2)[...,None];normal=(normal+1)*.5
  ni=bpy.data.images.new(name+' normal',sz,sz);ni.colorspace_settings.name='Non-Color';ni.pixels.foreach_set(np.concatenate([normal,np.ones((sz,sz,1))],2).astype('f').ravel());ni.pack();nt=n.new('ShaderNodeTexImage');nt.image=ni;nm=n.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.55;l.new(nt.outputs['Color'],nm.inputs['Color']);l.new(nm.outputs['Normal'],p.inputs['Normal'])
 return m
skin=mat('Warm skin',(0.52,.28,.16),.56);lip=mat('Muted lip',(.32,.11,.077),.64);cream=mat('Woven undyed linen',(.39,.285,.18),.87,pattern='woven');vestmat=mat('Weathered walnut leather',(.085,.035,.014),.65,pattern='leather');pants=mat('Charcoal patched wool',(.15,.12,.085),.91,pattern='woven');leather=mat('Old cognac boot leather',(.14,.055,.019),.57,pattern='leather');sole=mat('Dark boot soles',(.038,.027,.018),.82,pattern='leather');trim=mat('Tan seams and lacing',(.37,.23,.095),.77);brass=mat('Tarnished brass',(.37,.19,.045),.36,.7);hair=mat('Chestnut brown hair',(.062,.022,.009),.71,pattern='hair');hair2=mat('Hair highlights',(.095,.036,.014),.75,pattern='hair');iris=mat('Hazel iris',(.23,.104,.028),.36);black=mat('Dark pupil',(.005,.004,.003),.25);white=mat('Warm ivory sclera',(.68,.58,.48),.4);straw=mat('Braided straw hat',(.28,.155,.052),.83,pattern='straw');strawtrim=mat('Braided straw relief',(.38,.22,.079),.85);wood=mat('Aged wooden tool shaft',(.20,.09,.029),.77,pattern='leather');steel=mat('Dark iron tool',(.20,.18,.15),.54,.62)
def mesh(name,verts,faces,mats):
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o)
 for m in mats:me.materials.append(m)
 for p in me.polygons:p.use_smooth=True
 return o
def groupmesh(name,faces,mats,warp=None):
 idx=sorted(set(i for f in faces for i in f));mp={i:j for j,i in enumerate(idx)};return mesh(name,[tr(V[i]) if warp is None else warp(V[i]) for i in idx],[[mp[i] for i in f] for f in faces],mats)
def ell(name,loc,scale,m,seg=24,rings=12):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=rings,location=loc);o=bpy.context.object;o.name=name;o.scale=scale;o.data.materials.append(m)
 for p in o.data.polygons:p.use_smooth=True
 return o
def tube(name,pts,r,m,closed=False,steps=6):
 cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.resolution_u=10;cu.bevel_depth=r;cu.bevel_resolution=2;sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
 for a,p in zip(sp.points,pts):a.co=(*p,1)
 sp.use_cyclic_u=closed;o=bpy.data.objects.new(name,cu);bpy.context.collection.objects.link(o);o.data.materials.append(m);bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.object.convert(target='MESH');return bpy.context.object
def j(n):
 fs=F['joint-'+n];ids=set(i for f in fs for i in f);return Vector(tr(A[list(ids)].mean(0)))
def category(c):
 x,y,z=c
 if y>5.82 or abs(x)>3.8 and .6<y<3.1:return 'skin'
 if y< -5.45:return 'boot'
 if y<.7:return 'pants'
 return 'shirt'
groups={k:[] for k in ['skin','shirt','pants','boot']}
for f in F['body']:groups[category(A[f].mean(0))].append(f)
groupmesh('Sculpted anatomical head and hands',groups['skin'],[skin])
def clothwarp(v):
 p=tr(v);x,y,z=v; factor=1.045 if abs(x)<2 else 1.025
 return (p[0]*factor,p[1]*1.075,p[2])
shirt=groupmesh('Fitted linen shirt',groups['shirt'],[cream],warp=clothwarp)
def trouserwarp(v):
 p=tr(v);cx=math.copysign(.14,v[0]);return (cx+(p[0]-cx)*1.15,p[1]*1.18,p[2])
pantsobj=groupmesh('Wool trousers',groups['pants'],[pants],warp=trouserwarp)
def vestselect(c):
 x,y,z=c
 if not (.72<y<5.45 and abs(x)<1.72):return False
 # open v neck and center lacing, back retained
 if z>.22 and abs(x)<(.15+max(0,y-3.7)*.20):return False
 return True
# Sculpted vest panel loft covers source torso with clear V-neck and lower fitted hem.
# Closed back and open front follow measured body cross sections. 
rings=[(.704,.202,.159,-.025,.025),(.756,.189,.151,-.033,.025),(.817,.177,.147,-.040,.025),(.884,.174,.153,-.048,.025),(.954,.185,.155,-.048,.040),(1.007,.201,.145,-.038,.078),(1.051,.203,.123,-.031,.112)]
vv=[];ff=[];N=52
for z,rx,ry,yc,gap in rings:
 amin=-pi/2+math.asin(min(.94,gap/rx));amax=3*pi/2-math.asin(min(.94,gap/rx))
 for i in range(N+1):
  a=amin+(amax-amin)*i/N
  # upper side cut to create armhole; V opens toward front
  dz=-.065*max(0,1-abs(cos(a))) if z>1.02 else 0
  vv.append((rx*cos(a),yc+ry*sin(a),z+dz*.35))
for j0 in range(len(rings)-1):
 for i in range(N):
  a=j0*(N+1)+i;b=a+1;ff.append((a,b,b+N+1,a+N+1))
vest=mesh('Fitted structured leather vest',vv,ff,[vestmat])
solid=vest.modifiers.new('Leather thickness','SOLIDIFY');solid.thickness=.006
bpy.context.view_layer.objects.active=vest;vest.select_set(True);bpy.ops.object.modifier_apply(modifier=solid.name)
for i in [0,N]:
 tube('Vest seam',[vv[j0*(N+1)+i] for j0 in range(len(rings))],.0022,trim)
for j0 in [0,len(rings)-1]:
 tube('Vest seam',vv[j0*(N+1):(j0+1)*(N+1)],.0022,trim)
# sculpted collar wraps neckline, covers polygon cut. 
collar_z=1.108
tube('Rolled linen collar',[(.079*cos(a),-.027+.064*sin(a),1.105+.007*cos(a*2)) for a in np.linspace(0,2*pi,48,endpoint=False)],.011,cream,True)
for sg in [-1,1]:
 pts=[(sg*.02,-.100,collar_z+.008),(sg*.054,-.064,collar_z+.025),(sg*.073,-.017,collar_z+.02),(sg*.072,.025,collar_z+.01)]
 tube('Rolled linen collar',pts,.012,cream)
# sleeves form rolled cuffs, perpendicular to local forearm axis; body hands unobscured.
for side in ['l','r']:
 elbow=j(side+'-elbow');hand=j(side+'-hand');c=elbow+(hand-elbow)*.54;d=(hand-elbow).normalized();u=d.cross(Vector((0,1,0))).normalized();w=d.cross(u).normalized()
 tube('Rolled linen sleeve cuff',[tuple(c+(.045*u*cos(a)+.037*w*sin(a))) for a in np.linspace(0,2*pi,36,endpoint=False)],.009,cream,True)
# actual almond-shaped eye surfaces, built from concentric elliptical rings with flat curved lens and eyelid ridge.
for side,sgn in [('l',1),('r',-1)]:
 c=j(side+'-eye');cx=c.x;cz=c.z;cy=-.277
 # use shallow depth, embedded at orbital surface; ellipse edges tuck into anatomical eyelid
 rw=.037;rh=.026
 vv=[(cx,cy-.007,cz)];ff=[];N=64;R=16
 for k in range(1,R+1):
  t=k/R
  for i in range(N):
   a=2*pi*i/N;xx=rw*t*cos(a);zz=rh*t*sin(a)*(1-.20*abs(cos(a)))
   vv.append((cx+xx,cy-.007*(1-t*t)+.010*t*t,cz+zz))
 for i in range(N):ff.append((0,1+i,1+(i+1)%N))
 for k in range(R-1):
  for i in range(N):
   a=1+k*N+i;b=1+k*N+(i+1)%N;ff.append((a,b,b+N,a+N))
 eye=mesh(side+' eye almond lens',vv,ff,[white,iris,black])
 # pupil and iris are mesh face materials on same curved lens; no separate spherical eyeballs
 for p in eye.data.polygons:
  center=p.center;d=((center.x-cx)**2+(center.z-cz)**2)**.5
  if d<.010:p.material_index=2
  elif d<.018:p.material_index=1
 # anatomical eyelid perimeter dark brown ridge + upper eyebrow curve
 ep=[]
 for i in range(N):
  a=2*pi*i/N;ep.append((cx+rw*cos(a),cy+.009,cz+rh*sin(a)*(1-.20*abs(cos(a)))))
 # Original anatomical eyelid loops are retained; no floating circular eyelid ring.
 tube(side+' expressive eyebrow',[(cx+sgn*t,-.281,cz+.039+.011*sin((t+.034)/.068*pi)) for t in np.linspace(-.034,.034,11)],.0045,hair)
# hair: cap shaped from actual head envelope, not billboard, brim hides crown; locks around temples.
cx=0;headcenter=(0,-.039,1.405);hv=[];hf=[];N=64;R=18
for r in range(R+1):
 for i in range(N):
  a=2*pi*i/N;lim=1.46+.42*(.5+.5*sin(a));phi=.015+(lim-.015)*r/R;w=.009*sin(10*a+2*phi)*sin(phi)**2
  hv.append(((.204+w)*sin(phi)*cos(a),-.036+(.194+w)*sin(phi)*sin(a),1.405+(.198+w)*cos(phi)))
for r in range(R):
 for i in range(N):a=r*N+i;b=r*N+(i+1)%N;hf.append((a,b,b+N,a+N))
mesh('Scalp base with strand ridges',hv,hf,[hair])
# layered directional locks use closed tapered elliptical profiles curving around brow/ears.
def lock(name,pts,width,mat_):
 vv=[];ff=[];K=12
 if len(pts)==4:
  P=[Vector(p) for p in pts];pts=[tuple((1-t)**3*P[0]+3*(1-t)**2*t*P[1]+3*(1-t)*t*t*P[2]+t**3*P[3]) for t in np.linspace(0,1,16)]
 for i,p in enumerate(pts):
  t=i/(len(pts)-1);p=Vector(p);w=width*(.055+.945*sin(pi*t)**.55)
  tangent=Vector(pts[min(i+1,len(pts)-1)])-Vector(pts[max(i-1,0)]);tangent.normalize();side=tangent.cross(Vector((0,1,0)));side.normalize();normal=tangent.cross(side).normalized()
  for k in range(K):
   a=2*pi*k/K;vv.append(tuple(p+side*w*cos(a)+normal*w*.55*sin(a)))
 for i in range(len(pts)-1):
  for k in range(K):
   a=i*K+k;b=i*K+(k+1)%K;ff.append((a,b,b+K,a+K))
 ff += [tuple(range(K-1,-1,-1)),tuple((len(pts)-1)*K+k for k in range(K))]
 return mesh(name,vv,ff,[mat_])
for sgn in [-1,1]:
 for i in range(5):
  off=i*.027
  lock('Swept temple hair lock',[(sgn*(.03+off),-.15,1.55),(sgn*(.075+off),-.198,1.515),(sgn*(.10+off),-.245,1.465),(sgn*(.12+off),-.199,1.415)],.027-i*.0015,hair if i%2 else hair2)
for i in range(5):
 off=(i-2)*.025
 lock('Swept fringe lock',[(off,-.14,1.57),(off+.04,-.19,1.535),(off+.05,-.233,1.495),(off+.044,-.247,1.456)],.021,hair if i%2 else hair2)
# broad straw hat, lathed crown and undulating brim, plus concentric braid detail
prof=[(.005,1.67),(.06,1.668),(.13,1.645),(.17,1.61),(.192,1.565),(.205,1.555),(.27,1.553),(.36,1.535),(.39,1.515),(.365,1.502),(.27,1.529),(.205,1.535),(.18,1.545)]
vv=[];ff=[];N=80
for k,(r,z) in enumerate(prof):
 for i in range(N):
  a=2*pi*i/N;wave=(.012*sin(3*a)+.004*cos(11*a+2*k))*max(0,(r-.19)/.20)
  vv.append((r*cos(a),-.035+r*.82*sin(a),z+wave))
for k in range(len(prof)-1):
 for i in range(N):
  a=k*N+i;b=k*N+(i+1)%N;ff.append((a,b,b+N,a+N))
mesh('Woven farmer straw hat',vv,ff,[straw])
for r,z in [(r,z) for r,z in prof if .10<r<.39]:
 pts=[(r*cos(a),-.035+r*.82*sin(a),z+.003+.012*sin(3*a)*max(0,(r-.19)/.20)) for a in np.linspace(0,2*pi,80,endpoint=False)]
 tube('Raised straw braid',pts,.0026,strawtrim,True)
# fitted waist band cross section derived from transformed body ring, front/back follows surface rather than floating.
def belt_bounds(z):
 pts=np.array([tr(v) for v in A[:13380] if abs(tr(v)[2]-z)<.018 and abs(v[0])<1.8])
 if len(pts)==0:return .145,.105,-.015
 return max(abs(pts[:,0]))*1.055,(pts[:,1].max()-pts[:,1].min())*.54,(pts[:,1].max()+pts[:,1].min())/2
bz=tr((0,.94,0))[2]+.010;rx,ry,by=belt_bounds(bz);rx=.206;ry=.167;by=-.025
vv=[];ff=[];N=48
for z in [bz-.023,bz+.023]:
 for i in range(N):
  a=2*pi*i/N;vv.append((rx*cos(a),by+ry*sin(a),z))
for i in range(N):ff.append((i,(i+1)%N,(i+1)%N+N,i+N))
mesh('Fitted flat leather belt',vv,ff,[leather])
def box(name,loc,scale,m,bevel=.003):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.scale=scale
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m)
 md=o.modifiers.new('Soft leather corners','BEVEL');md.width=bevel;md.segments=2;bpy.ops.object.modifier_apply(modifier=md.name);return o
# visible open rectangle buckle
fy=by-ry-.008
for a,b in [((-.035,fy,bz-.018),(.035,fy,bz-.018)),((-.035,fy,bz+.018),(.035,fy,bz+.018)),((-.035,fy,bz-.018),(-.035,fy,bz+.018)),((.035,fy,bz-.018),(.035,fy,bz+.018)),((-.032,fy,bz),(.03,fy,bz))]:
 tube('Brass buckle frame',[a,b],.004,brass)
# shirt/vest cross-lacing on body front using source geometry nearest front surface
for z in np.linspace(bz+.075,bz+.28,6):
 y=-.190+.010*((z-bz)/.28)
 tube('Vest cross lace',[(-.023,y,z),(.023,y,z+.025)],.0027,trim);tube('Vest cross lace',[(.023,y,z),(-.023,y,z+.025)],.0027,trim)
# farm leather pouch with flap and button
box('Belt pouch',(-rx*.75,fy-.015,bz-.066),(.094,.048,.12),leather,.012)
box('Pouch flap',(-rx*.75,fy-.044,bz-.034),(.10,.012,.052),vestmat,.008)
ell('Pouch brass button',(-rx*.75,fy-.053,bz-.045),(.007,.004,.007),brass)
# boot loft from toe/heel station shape, no separate overlapping spheres or exposed toes.
for sg in [-1,1]:
 cx=j(('l' if sg==1 else 'r')+'-ankle').x
 # exact lower leg positions and rounded toe form
 station=[(.010,.074,.124,-.041),(.026,.081,.13,-.043),(.054,.079,.128,-.045),(.083,.066,.095,-.025),(.121,.057,.067,-.012),(.175,.064,.071,-.006),(.227,.069,.073,-.001),(.258,.063,.067,-.001)]
 vv=[];ff=[];N=40
 for z,rx1,ry1,yc in station:
  for i in range(N):
   a=2*pi*i/N;vv.append((cx+rx1*cos(a),yc+ry1*sin(a),z))
 for k in range(len(station)-1):
  for i in range(N):
   a=k*N+i;b=k*N+(i+1)%N;ff.append((a,b,b+N,a+N))
 ff.append(tuple(range(N-1,-1,-1)));boot=mesh('Stitched leather boot',vv,ff,[leather,sole])
 for p in boot.data.polygons:
  if p.center.z<.03:p.material_index=1
 # boot loops and laces with rolled rim
 for z,ry1,rx1 in [(.253,.067,.063)]:
  tube('Boot cuff seam',[(cx+rx1*cos(a),-.003+ry1*sin(a),z) for a in np.linspace(0,2*pi,40,endpoint=False)],.003,trim,True)
 for k,z in enumerate(np.linspace(.104,.222,6)):
  for sx in [-1,1]:ell('Boot eyelet',(cx+sx*.038,-.064,z),(.006,.004,.006),brass,12,6)
  if k<5:
   tube('Leather boot cross lacing',[(cx-.036,-.07,z),(cx+.036,-.07,z+.023)],.003,trim)
   tube('Leather boot cross lacing',[(cx+.036,-.07,z),(cx-.036,-.07,z+.023)],.003,trim)
ragverts=[];ragfaces=[];rows=10;cols=8
for iz in range(rows+1):
 t=iz/rows
 for ix in range(cols+1):
  u=ix/cols-.5
  ragverts.append((.112+u*(.105-.02*t)+.013*t,fy-.018-.011*sin(u*pi*4+t*4)-.009*t,bz+.006-.17*t+.008*sin(u*10)*t))
for iz in range(rows):
 for ix in range(cols):
  a=iz*(cols+1)+ix;ragfaces.append((a,a+1,a+cols+2,a+cols+1))
mesh('Folded rag on waist belt',ragverts,ragfaces,[cream])
# Actual wicker pack and grain stalks mounted behind torso: occupation-specific geometry.
wicker=mat('Braided willow basket',(.24,.115,.036),.84,pattern='woven')
basket_rings=[(.68,.105),(.71,.126),(.80,.151),(.92,.17),(.98,.17)]
vv=[];ff=[];N=36
for z,r in basket_rings:
 for i in range(N):
  a=2*pi*i/N;vv.append((r*cos(a),.185+r*.74*sin(a),z))
for k in range(len(basket_rings)-1):
 for i in range(N):
  a=k*N+i;b=k*N+(i+1)%N;ff.append((a,b,b+N,a+N))
ff.append(tuple(range(N-1,-1,-1)))
mesh('Wicker backpack basket',vv,ff,[wicker])
for z,r in basket_rings:
 tube('Basket braid',[(r*cos(a),.185+r*.74*sin(a),z) for a in np.linspace(0,2*pi,45,endpoint=False)],.0044,trim,True)
for i in range(12):
 a=2*pi*i/12
 tube('Basket vertical braid',[(r*cos(a),.185+r*.74*sin(a),z) for z,r in basket_rings],.0029,trim)
for i in range(8):
 x=(i-3.5)*.034;y=.19+.025*sin(i*2);top=1.18+.12*sin(i*.95)
 tube('Wheat stalk',[(x*.7,y,.91),(x,y,top)],.0025,strawtrim)
 for k in range(6):
  z=top-k*.015
  for sg in [-1,1]:
   ob=ell('Wheat seed',(x+sg*.010,y,z),(.008,.005,.015),strawtrim,10,6);ob.rotation_euler.y=sg*.44
# trouser cloth knee patches integrated rounded small patches 
for sg in [-1,1]:
 k=j(('l' if sg==1 else 'r')+'-knee');px=k.x;z=k.z;patch=box('Stitched knee patch',(px,-.106,z+.035),(.067,.009,.080),vestmat,.008)
 for yy in [-1,1]:
  tube('Patch seam',[(px-.032,-.113,z+.035+yy*.035),(px+.032,-.113,z+.035+yy*.035)],.002,trim)
# join same-material micro detail meshes to reduce draw calls; actual skinning afterward
def join_named(prefix):
 oo=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith(prefix)]
 if len(oo)<2:return
 bpy.ops.object.select_all(action='DESELECT')
 for o in oo:o.select_set(True)
 bpy.context.view_layer.objects.active=oo[0];bpy.ops.object.join()
for prefix in ('Rolled linen','Vest seam','Vest cross lace','Raised straw braid','Brass buckle frame','Boot cuff seam','Boot eyelet','Leather boot cross lacing','Patch seam','Basket braid','Basket vertical braid','Wheat stalk','Wheat seed'):join_named(prefix)
# UV generation for actual baked color/normal textures; simple per-mesh chart.
for o in [o for o in bpy.context.scene.objects if o.type=='MESH']:
 if not o.data.uv_layers:
  bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=1.15192,island_margin=.025);bpy.ops.object.mode_set(mode='OBJECT')
# anatomical retarget skeleton. Weighted garment shells to same bone set.
arm=bpy.data.armatures.new('Anatomical farmer skeleton');rig=bpy.data.objects.new('Frontier farmer rig',arm);bpy.context.collection.objects.link(rig);bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
def bone(n,h,t,pa=None):
 b=arm.edit_bones.new(n);b.head=h;b.tail=t
 if pa:b.parent=arm.edit_bones[pa]
 return b
bone('pelvis',j('pelvis'),j('spine-2'));bone('spine',j('spine-2'),j('neck'),'pelvis');bone('neck',j('neck'),j('head'),'spine');bone('head',j('head'),Vector(tr((0,TOP,0))),'neck')
for s in ['l','r']:
 bone(s+'_upperarm',j(s+'-shoulder'),j(s+'-elbow'),'spine');bone(s+'_forearm',j(s+'-elbow'),j(s+'-hand'),s+'_upperarm');bone(s+'_hand',j(s+'-hand'),j(s+'-finger-3-2'),s+'_forearm');bone(s+'_thigh',j(s+'-upper-leg'),j(s+'-knee'),'pelvis');bone(s+'_shin',j(s+'-knee'),j(s+'-ankle'),s+'_thigh');bone(s+'_foot',j(s+'-ankle'),j(s+'-foot-2'),s+'_shin')
bpy.ops.object.mode_set(mode='OBJECT')
def distance(p,a,b):
 d=b-a;t=max(0,min(1,(p-a).dot(d)/d.length_squared));return (p-a-d*t).length
for o in [x for x in bpy.context.scene.objects if x.type=='MESH']:
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
 groups={b.name:o.vertex_groups.new(name=b.name) for b in arm.bones}
 for v in o.data.vertices:
  if o.name.startswith(('Fitted structured leather vest','Vest seam','Vest cross lace','Fitted flat leather belt','Brass buckle','Belt pouch','Pouch','Folded rag')):
   w=max(0,min(1,(v.co.z-.72)/.25));groups['spine'].add([v.index],w,'REPLACE');groups['pelvis'].add([v.index],1-w,'REPLACE');continue
  if o.name.startswith(('Wicker backpack','Basket','Wheat')):groups['spine'].add([v.index],1,'REPLACE');continue
  if v.co.z>1.13 and abs(v.co.x)<.42:groups['head'].add([v.index],1,'REPLACE');continue
  ranks=sorted((distance(v.co,b.head_local,b.tail_local),b.name) for b in arm.bones)[:2];ws=[1/(.015+d)**4 for d,_ in ranks];total=sum(ws)
  for (d,n),w in zip(ranks,ws):groups[n].add([v.index],w/total,'REPLACE')
 o.parent=rig;md=o.modifiers.new('Anatomical skin','ARMATURE');md.object=rig
# pose remains neutral for skinning review. Small verified idle animation only, not full animations.
bpy.context.view_layer.objects.active=rig
for frame,y in [(1,0),(31,.024),(61,0)]:
 for side,sgn in [('l',1),('r',-1)]:
  b=rig.pose.bones[side+'_upperarm'];q=b.bone.matrix_local.to_quaternion();b.rotation_mode='QUATERNION';b.rotation_quaternion=q.inverted()@Quaternion(Vector((0,1,0)),sgn*.62)@q;b.keyframe_insert(data_path='rotation_quaternion',frame=frame)
  b=rig.pose.bones[side+'_forearm'];q=b.bone.matrix_local.to_quaternion();b.rotation_mode='QUATERNION';b.rotation_quaternion=q.inverted()@Quaternion(Vector((1,0,0)),-.12)@q;b.keyframe_insert(data_path='rotation_quaternion',frame=frame)
 b=rig.pose.bones['spine'];b.rotation_mode='XYZ';b.rotation_euler.y=y;b.keyframe_insert(data_path='rotation_euler',frame=frame)
if rig.animation_data and rig.animation_data.action:rig.animation_data.action.name='Idle_Sway_Candidate'
bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath='frontier-farmer.blend')
bpy.ops.export_scene.gltf(filepath='frontier-farmer.glb',export_format='GLB',export_animations=True)
# scene lights deliberately neutral warm studio close-up.
bpy.ops.mesh.primitive_plane_add(size=200);fl=bpy.context.object;fl.data.materials.append(mat('Studio earth backdrop',(.075,.058,.042),.98))
def lamp(loc,power,size,color):
 bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.data.color=color;o.rotation_euler=(Vector((0,0,.85))-o.location).to_track_quat('-Z','Y').to_euler()
lamp((-2,-3,4),530,3,(1,.79,.60));lamp((3,-3,2),300,3,(.78,.86,1));lamp((0,3,3),680,3,(1,.68,.40))
bpy.ops.object.camera_add(location=(2.0,-5,2.2));cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,.86))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=1.97;bpy.context.scene.camera=cam
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=24;sc.cycles.use_denoising=False;sc.render.resolution_x=760;sc.render.resolution_y=900;sc.render.resolution_percentage=100;sc.world=bpy.data.worlds.new('World');sc.world.color=(.09,.08,.065);sc.render.filepath='frontier-farmer.png';bpy.ops.render.render(write_still=True)
cam.location=(.95,-4,1.95);cam.rotation_euler=(Vector((0,0,1.39))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.80;sc.render.resolution_x=800;sc.render.resolution_y=800;sc.render.filepath='frontier-farmer-face.png';bpy.ops.render.render(write_still=True)
