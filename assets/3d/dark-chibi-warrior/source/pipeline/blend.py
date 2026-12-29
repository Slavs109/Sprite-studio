"""Editable Blender source with IK/FK control rig, every item, every action; plus FBX export and rig check."""
import bpy,pickle,numpy as np,sys,os,json
from mathutils import Matrix,Vector,Quaternion
sys.argv=['x','/tmp/_exp'];os.makedirs('/tmp/_exp/items',exist_ok=True)
import export as X
D,UV,AN,NM,PAR,J,IX=X.D,X.UV,X.AN,X.NM,X.PAR,X.J,X.IX;OUT=os.path.abspath('..');os.makedirs(OUT,exist_ok=True)
geo={}
for id,o in D['items'].items():
    dy=o['dyes'];FM=[m.rstrip('~') for m in o['FM']];geo[id]=(X.decimate(o,UV[id],X.BUD[id],[f'{r}|{"gem" if m=="gem" else dy.get(m,"")}' for r,m in zip(o['REG'],FM)]),o)
geo['body']=(X.decimate(D['parts']['body'],UV['body'],10**9,D['parts']['body']['REG']),D['parts']['body'])
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.fps=30;C3=Matrix(((1,0,0),(0,0,-1),(0,1,0)));b=lambda v:Vector((v[0],-v[2],v[1]))
arm=bpy.data.armatures.new('humanoid');ao=bpy.data.objects.new('humanoid',arm);sc.collection.objects.link(ao);bpy.context.view_layer.objects.active=ao;bpy.ops.object.mode_set(mode='EDIT')
kids={n:[NM[i] for i,p in enumerate(PAR) if p==IX[n]] for n in NM};AIM={'pelvis':'spine_lower','chest':'neck','hand_l':'middle_01_l','hand_r':'middle_01_r','head':None}
for i,n in enumerate(NM):
    e=arm.edit_bones.new(n);h=b(J[i]);e.head=h;c=AIM.get(n,next((k for k in kids[n] if 'twist' not in k and 'socket' not in k),None))
    e.tail=b(J[IX[c]]) if c and (J[IX[c]]-J[i])@(J[IX[c]]-J[i])>1e-5 and n!='root' else h+Vector((0,0,.05)) if n!='head' else h+Vector((0,0,.2))
    if PAR[i]>=0:e.parent=arm.edit_bones[NM[PAR[i]]]
for s in 'lr': # controls: feet, hands, poles
    for n,src,off in((f'ctrl_foot_{s}','foot_'+s,(0,0,0)),(f'ctrl_knee_{s}','shin_'+s,(0,-.45,0)),(f'ctrl_hand_{s}','hand_'+s,(0,0,0)),(f'ctrl_elbow_{s}','forearm_'+s,(0,.45,0))):
        e=arm.edit_bones.new(n);e.head=b(J[IX[src]])+Vector(off);e.tail=e.head+Vector((0,.12 if 'foot' in n else .06,0));e.use_deform=False;e.parent=arm.edit_bones['root']
bpy.ops.object.mode_set(mode='OBJECT')
for n in NM:
    if 'socket' in n:arm.bones[n].use_deform=False
cc=arm.collections.new('Controls');dc=arm.collections.new('Deform')
for x in arm.bones:(cc if x.name.startswith('ctrl') else dc).assign(x)
pb=ao.pose.bones
for s in 'lr':
    for p,k,g,t in((f'ik_leg_{s}','shin_'+s,f'ctrl_foot_{s}',f'ctrl_knee_{s}'),(f'ik_arm_{s}','forearm_'+s,f'ctrl_hand_{s}',f'ctrl_elbow_{s}')):
        ao[p]=0.;ao.id_properties_ui(p).update(min=0,max=1,description='0 = FK, 1 = IK');c=pb[k].constraints.new('IK');c.name='IK';c.target=ao;c.subtarget=g;c.pole_target=ao;c.pole_subtarget=t;c.chain_count=2;c.use_stretch=False;c.pole_angle=-1.5708
        f=c.driver_add('influence').driver;f.type='AVERAGE';v=f.variables.new();v.targets[0].id=ao;v.targets[0].data_path=f'["{p}"]'
        cp=pb[('foot_' if 'leg' in p else 'hand_')+s].constraints.new('COPY_ROTATION');cp.name='IK rotation';cp.target=ao;cp.subtarget=g;cp.target_space=cp.owner_space='LOCAL_WITH_PARENT' if False else 'WORLD';cp.mix_mode='REPLACE';cp.influence=0
    for n,(a,z) in {'shin_'+s:((-5,150),(0,0)),'forearm_'+s:((-150,150),(0,0))}.items():
        q=pb[n];q.use_ik_limit_x=True;q.ik_min_x,q.ik_max_x=np.radians(a[0]),np.radians(a[1]);q.ik_stiffness_y=.4
    tw=pb['forearm_twist_'+s].constraints.new('COPY_ROTATION');tw.name='twist (mute when clips play)';tw.target=ao;tw.subtarget='hand_'+s;tw.use_x=tw.use_z=False;tw.target_space=tw.owner_space='LOCAL';tw.influence=.5;tw.mute=True
def img(id,ps,cs):
    n=f'{id}_{ps}'
    if n in bpy.data.images:return bpy.data.images[n]
    d,_=X.loadimg(id,ps,1024 if id!='body' else 2048);p=f'/tmp/_exp/{n}.jpg';open(p,'wb').write(d);i=bpy.data.images.load(p);i.name=n;i.colorspace_settings.name=cs;i.pack();return i
def material(name,tx,col,gem=False):
    m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree;p=t.nodes['Principled BSDF']
    if gem:p.inputs['Base Color'].default_value=(*col,1);p.inputs['Emission Color'].default_value=(*col,1);p.inputs['Emission Strength'].default_value=1.4;p.inputs['Roughness'].default_value=.12;return m
    a,o,n=[t.nodes.new('ShaderNodeTexImage') for _ in range(3)];a.image=img(tx,'alb','sRGB');o.image=img(tx,'orm','Non-Color');n.image=img(tx,'nrm','Non-Color');mx=t.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.inputs[0].default_value=1;mx.inputs[7].default_value=(*col,1);mx.label='Dye';sp=t.nodes.new('ShaderNodeSeparateColor');nm=t.nodes.new('ShaderNodeNormalMap');L=t.links.new
    L(a.outputs[0],mx.inputs[6]);L(mx.outputs[2],p.inputs['Base Color']);L(o.outputs[0],sp.inputs[0]);L(sp.outputs[1],p.inputs['Roughness']);L(sp.outputs[2],p.inputs['Metallic']);L(n.outputs[0],nm.inputs['Color']);L(nm.outputs[0],p.inputs['Normal']);return m
def obj(name,V,T,cu,slot,W,Dm,mats,coll,skin=True):
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(b(v)) for v in V],[],[tuple(int(i) for i in t) for t in T]);me.polygons.foreach_set('use_smooth',[True]*len(T));u=me.uv_layers.new(name='UVMap');u.data.foreach_set('uv',np.asarray(cu,float).ravel());k=sorted(set(slot));[me.materials.append(mats(x)) for x in k];me.polygons.foreach_set('material_index',[k.index(x) for x in slot]);o=bpy.data.objects.new(name,me);coll.objects.link(o)
    if skin:
        for j,n in enumerate(NM):
            i=np.where(W[:,j]>1e-4)[0]
            if len(i):
                g=o.vertex_groups.new(name=n);[g.add([int(q)],float(W[q,j]),'REPLACE') for q in i]
        o.parent=ao;m=o.modifiers.new('Armature','ARMATURE');m.object=ao
    if Dm:
        o.shape_key_add(name='Basis')
        for n,d in Dm.items():
            if abs(d).max()<1e-4:continue
            s=o.shape_key_add(name=n,from_mix=False);s.value=0.;Q=V+d;s.data.foreach_set('co',np.array([b(q) for q in Q]).ravel())
    return o
PR=json.load(open('../../runtime/catalog.json'))['presets']['Ember Ranger']['equip'].values();cols={}
def coll(n,p=None):
    if n not in cols:cols[n]=bpy.data.collections.new(n);(p or sc.collection).children.link(cols[n])
    return cols[n]
for id,(g,o) in geo.items():
    if id=='body':
        sk=material('skin','body',X.lin('#f6d3bb'));B=obj('body',g[0],g[1],g[2],['skin']*len(g[1]),g[5],g[6],lambda x:sk,coll('Body'));continue
    hair='hair' in ''.join(o['FM']);wp=o['slot'] in('main_hand','off_hand');mt={}
    def mats(x,o=o,id=id,mt=mt,hair=hair):
        if x not in mt:
            c=X.lin(X.HAIRC) if x=='H' else X.lin(o['colors'].get('G' if x in('gem','G') else x,'#ff6a1e' if x in('gem','G') else '#ffffff'));mt[x]=material(f'{id}_{x or "fixed"}','hair' if hair else id,c,x in('gem','G'))
        return mt[x]
    ob=obj(id,g[0],g[1],g[2],[s.split('|')[1] for s in g[3]],g[5],{} if wp else g[6],mats,coll(o['slot'],coll('Wardrobe')),not wp);ob['slot']=o['slot'];ob['layer']=o['layer'];ob['covers']=','.join(o['covers'])
    if wp:
        ob.parent=ao;ob.parent_type='BONE';ob.parent_bone='hand_socket_r' if o['slot']=='main_hand' else 'hand_socket_l';bn=ob.parent_bone;R4=Matrix(X.RR[bn].tolist());W4=(C3@R4@C3.transposed()).to_4x4();W4.translation=b(J[IX[bn]]);bpy.context.view_layer.update();ob.matrix_world=W4
    ob.hide_viewport=ob.hide_render=id not in PR
for s in 'lr':
    e=D['parts']['eye_'+s];T=X.tri(e['F']);m=bpy.data.materials.get('eye') or bpy.data.materials.new('eye');
    if not m.use_nodes or 'tex' not in m:
        m.use_nodes=True;m['tex']=1;open('/tmp/_exp/eye.png','wb').write(X.eyetex());i=bpy.data.images.load('/tmp/_exp/eye.png');i.pack();t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=i;mx=m.node_tree.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.inputs[0].default_value=1;mx.inputs[7].default_value=(*X.lin('#1fd6b8'),1);p=m.node_tree.nodes['Principled BSDF'];m.node_tree.links.new(t.outputs[0],mx.inputs[6]);m.node_tree.links.new(mx.outputs[2],p.inputs['Base Color']);p.inputs['Roughness'].default_value=.06
        w=m.copy();w.name='eyewhite';w.node_tree.nodes['Mix'].inputs[7].default_value=(.95,.93,.9,1)
    sl=[mm for f,mm in zip(e['F'],e['FM']) for _ in range(len(f)-2)];d=(e['V']-e['C'])/e['R'];uv=np.c_[.5+.5*d[:,0]/np.sin(1.32)*.8,.5+.5*d[:,1]/np.sin(1.32)*.8];obj('eye_'+s,e['V'],T,uv[T],sl,e['W'],{},lambda x:bpy.data.materials['eye' if x=='iris' else 'eyewhite'],coll('Body'))
for n,cl in(('lashes',{'lash':(.012,.009,.01)}),('mouth',{'teeth':(.72,.67,.58),'tongue':(.45,.12,.11)})):
    e=D['parts'][n];T=X.tri(e['F']);sl=[mm for f,mm in zip(e['F'],e['FM']) for _ in range(len(f)-2)];ms={}
    for k,c in cl.items():ms[k]=bpy.data.materials.new(k);ms[k].use_nodes=True;ms[k].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(*c,1)
    obj(n,e['V'],T,np.zeros((len(T),3,2)),sl,e['W'],e['D'],lambda x:ms[x],coll('Body'))
# masks for the default outfit: covered regions sit in a 'covered' vertex group; delete or edit the Mask modifier to see them
eq=[geo[i][1] for i in PR]+[geo['briefs'][1]]
for id,(g,o) in geo.items():
    ob=bpy.data.objects[id];lay=-1 if id=='body' else o['layer'];rg=[x.split('|')[0] for x in g[3]];hid={r for r in set(rg) if any(q['layer']>lay and r in q['covers'] for q in eq)}
    for r in sorted(set(rg)):
        v=np.unique(g[1][[i for i,x in enumerate(rg) if x==r]]);vg=ob.vertex_groups.new(name='region_'+r);vg.add([int(i) for i in v],1,'REPLACE')
    if hid and (id=='body' or not ob.hide_viewport):
        keep=np.unique(g[1][[i for i,x in enumerate(rg) if x not in hid]]);cv=np.setdiff1d(np.arange(len(g[0])),keep);vg=ob.vertex_groups.new(name='covered');vg.add([int(i) for i in cv],1,'REPLACE');m=ob.modifiers.new('Covered by outfit','MASK');m.vertex_group='covered';m.invert_vertex_group=True
    if id!='body' and ob.data.shape_keys and 'fit_hat' in ob.data.shape_keys.key_blocks and any(q.get('hat') for q in eq):ob.data.shape_keys.key_blocks['fit_hat'].value=1
for n in('body','brows'):
    k=bpy.data.objects[n].data.shape_keys.key_blocks.get('exp_angry')
    if k:k.value=.85
import marks
nme,png,regs=marks.make(D,UV,X.tri)[0];open('/tmp/_exp/paint.png','wb').write(png);im=bpy.data.images.load('/tmp/_exp/paint.png');im.pack();g=geo['body'][0];sel=[i for i,r in enumerate(g[3]) if r in regs];mk=bpy.data.materials.new('mark_ember_paint');mk.use_nodes=True;tx=mk.node_tree.nodes.new('ShaderNodeTexImage');tx.image=im;pr=mk.node_tree.nodes['Principled BSDF'];mk.node_tree.links.new(tx.outputs[0],pr.inputs['Base Color']);mk.node_tree.links.new(tx.outputs[1],pr.inputs['Alpha']);pr.inputs['Roughness'].default_value=.62
us=np.unique(g[1][sel]);rm=-np.ones(len(g[0]),int);rm[us]=range(len(us));mo=obj('mark_ember_paint',g[0][us]+g[4][us]*.0008,rm[g[1][sel]],g[2][sel],['m']*len(sel),g[5][us],{k:d[us] for k,d in g[6].items()},lambda x:mk,coll('Body'));mo.data.shape_keys.key_blocks['exp_angry'].value=.85
pb['head'].scale=(1.15,)*3
for s_ in 'lr':pb['hand_'+s_].scale=(1.08,)*3;pb['foot_'+s_].scale=(1.06,)*3
for n in('lashes',):bpy.data.objects[n].data.shape_keys.key_blocks['exp_angry'].value=.85
# actions: world-axis rotations converted to each bone's own rest frame
RB={n:arm.bones[n].matrix_local.to_3x3() for n in NM};bpy.context.view_layer.update()
for n in NM:pb[n].rotation_mode='QUATERNION'
def fc(act,path,i):
    try:return act.fcurve_ensure_for_datablock(ao,path,index=i)
    except AttributeError:return act.fcurves.new(path,index=i)
ao.animation_data_create()
for name,c in AN.items():
    a=bpy.data.actions.new(name);a.use_fake_user=True;a['loop']=c['loop'];a['group']=c['group'];ao.animation_data.action=a;fr=np.arange(1,c['n']+1)
    def put(path,vals):
        for i in range(vals.shape[1]):
            v=vals[:,i];k=fc(a,path,i)
            if abs(v-v[0]).max()<1e-5:k.keyframe_points.add(1);k.keyframe_points[0].co=(1,v[0]);continue
            k.keyframe_points.add(len(v));k.keyframe_points.foreach_set('co',np.c_[fr,v].ravel());k.update()
    for n,q in c['L'].items():
        R=np.array(C3.transposed()@RB[n]) if 0 else np.array(RB[n]);M=X.Ro.from_quat(q).as_matrix();c3=np.array(C3);M=R.T@(c3@M@c3.T)@R;Q=X.Ro.from_matrix(M).as_quat()[:,[3,0,1,2]]
        for i in range(1,len(Q)):
            if Q[i]@Q[i-1]<0:Q[i]*=-1
        put(f'pose.bones["{n}"].rotation_quaternion',Q)
    d=(c['pel']-J[IX['pelvis']])@np.array(C3).T@np.array(RB['pelvis']);put('pose.bones["pelvis"].location',d)
ao.animation_data.action=bpy.data.actions['idle'];sc.frame_end=AN['idle']['n']
# numeric check: Blender's posed joints against the source clip
import anim as A
err=0
for nme,f in(('run',8),('attack_heavy',14),('sit_idle',10)):
    ao.animation_data.action=bpy.data.actions[nme]
    if hasattr(ao.animation_data,'action_slot') and bpy.data.actions[nme].slots:ao.animation_data.action_slot=bpy.data.actions[nme].slots[0]
    sc.frame_set(f+1);bpy.context.view_layer.update();_,PP=A.world(A.CL[nme])
    for n in('hand_r','foot_l','head'):err=max(err,(pb[n].head-b(PP[n][f])).length)
print('blend pose error mm',round(err*1000,3))
ao.animation_data.action=bpy.data.actions['idle'];ao.animation_data.action_slot=bpy.data.actions['idle'].slots[0]
for k,l,e,s,c in(('Key',(1.8,-2.6,2.6),160,1.2,(1,.88,.74)),('Rim',(-1.4,2.3,2.2),190,1,(1,.72,.5)),('Fill',(-2.4,-1.6,1.3),40,2,(.7,.82,1))):
    L_=bpy.data.lights.new(k,'AREA');L_.energy=e;L_.size=s;L_.color=c;o=bpy.data.objects.new(k,L_);sc.collection.objects.link(o);o.location=l;o.rotation_euler=(Vector((0,0,.75))-Vector(l)).to_track_quat('-Z','Y').to_euler()
bpy.ops.wm.save_as_mainfile(filepath=OUT+'/dark_chibi_warrior.blend',compress=True);bad=[(o.name,k.name) for o in bpy.data.objects if o.type=='MESH' and o.data.shape_keys for k in o.data.shape_keys.key_blocks[1:] if k.value and k.name not in('fit_hat','exp_angry')];assert not bad,bad
print('blend MB',os.path.getsize(OUT+'/dark_chibi_warrior.blend')/1e6)
# FBX: the default outfit with every action
for o in bpy.data.objects:o.select_set(o.type in('MESH','ARMATURE') and not o.hide_viewport)
bpy.context.view_layer.objects.active=ao
try:
    bpy.ops.export_scene.fbx(filepath=OUT+'/ember_ranger.fbx',use_selection=True,object_types={'ARMATURE','MESH'},add_leaf_bones=False,bake_anim=True,bake_anim_use_all_actions=True,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=1.,use_armature_deform_only=False,path_mode='COPY',embed_textures=True,mesh_smooth_type='OFF');print('fbx MB',os.path.getsize(OUT+'/ember_ranger.fbx')/1e6)
except Exception as e:print('FBX FAILED',repr(e)[:300])
