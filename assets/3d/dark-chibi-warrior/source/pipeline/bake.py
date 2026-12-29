"""Unwrap each item, bake procedural PBR (albedo / ORM / normal) with Cycles, write textures and UVs."""
import bpy,pickle,sys,os,numpy as np,time
D=pickle.load(open('hi.pkl','rb'));os.makedirs('tex',exist_ok=True)
HC=D['HC'];NT=D['NT']
only=sys.argv[1].split(',') if len(sys.argv)>1 and sys.argv[1]!='all' else None
SIZE={'body':2048,'briefs':256,'amulet':256,'brows':256,'belt_simple':512,'boots_low':512,'beard_goatee':256,'beard_full':512,'beard_braided':512,'staff_ember':512,'axe_bearded':512,'sword_fang':1024,'trousers_wool':512,'backpack':512,'hair_swept':512,'hair_tied':512,'hair_bob':512}
class N_:
    "tiny expression helper over shader nodes"
    def __init__(s,t):s.t=t;s.n=t.nodes;s.l=t.links
    def v(s,x,sock): 
        if hasattr(x,'is_output'):s.l.new(x,sock)
        elif isinstance(x,(tuple,list)):sock.default_value=(*x,1)[:len(sock.default_value)]
        else:sock.default_value=x
    def m(s,op,a,b=0,c=0,clamp=False):
        n=s.n.new('ShaderNodeMath');n.operation=op;n.use_clamp=clamp;[s.v(x,n.inputs[i]) for i,x in enumerate((a,b,c))];return n.outputs[0]
    def add(s,a,b):return s.m('ADD',a,b)
    def mul(s,a,b):return s.m('MULTIPLY',a,b)
    def sub(s,a,b):return s.m('SUBTRACT',a,b)
    def rng(s,x,a,b,c=0,d=1):n=s.n.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';[s.v(q,n.inputs[i]) for i,q in enumerate((x,a,b,c,d))];return n.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        n=s.n.new('ShaderNodeMix');n.data_type='RGBA';n.blend_type=mode;s.v(f,n.inputs[0]);s.v(a,n.inputs[6]);s.v(b,n.inputs[7]);return n.outputs[2]
    def pos(s):return s.n.new('ShaderNodeNewGeometry').outputs['Position']
    def scale(s,v,k):n=s.n.new('ShaderNodeVectorMath');n.operation='MULTIPLY';s.v(v,n.inputs[0]);n.inputs[1].default_value=k;return n.outputs[0]
    def noise(s,v,sc,det=4,ro=.55,dist=0):n=s.n.new('ShaderNodeTexNoise');s.v(v,n.inputs['Vector']);n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;n.inputs['Roughness'].default_value=ro;n.inputs['Distortion'].default_value=dist;return n.outputs[0]
    def vor(s,v,sc,rand=1,feat='F1'):n=s.n.new('ShaderNodeTexVoronoi');n.feature=feat;s.v(v,n.inputs['Vector']);n.inputs['Scale'].default_value=sc;n.inputs['Randomness'].default_value=rand;return n.outputs['Distance']
    def attr(s,k):n=s.n.new('ShaderNodeAttribute');n.attribute_name=k;return n.outputs['Fac']
    def ao(s,d,inside=False):n=s.n.new('ShaderNodeAmbientOcclusion');n.samples=6;n.inputs['Distance'].default_value=d;n.inside=inside;return n.outputs['AO']
    def edge(s,r):
        b=s.n.new('ShaderNodeBevel');b.samples=5;b.inputs[0].default_value=r;g=s.n.new('ShaderNodeNewGeometry');d=s.n.new('ShaderNodeVectorMath');d.operation='DOT_PRODUCT';s.l.new(b.outputs[0],d.inputs[0]);s.l.new(g.outputs['Normal'],d.inputs[1]);return s.rng(d.outputs['Value'],.985,.80)
DYE={'cloth','linen','cloth_accent','hair'}
def surface(k,x,dyed):
    "returns colour, roughness, metallic, height(metres), occlusion"
    P=x.pos();ao=x.ao(.035);big=x.noise(P,9,3);fine=x.noise(P,120,3);cav=x.rng(ao,.25,.95)
    if k in('cloth','linen','cloth_accent','cloth_trim'):
        s=x.n.new('ShaderNodeSeparateXYZ');x.v(P,s.inputs[0]);f=720 if k!='linen' else 560
        a=x.m('SINE',x.mul(x.add(s.outputs[0],s.outputs[1]),f));b=x.m('SINE',x.mul(x.sub(s.outputs[2],s.outputs[1]),f));weave=x.mul(a,b);e=x.edge(.004)
        w=x.noise(P,38,5,.65);folds=x.noise(x.scale(P,(1,.35,1)),24,3,.5,.6)
        col=x.mix(x.rng(big,.3,.7),(.52,.52,.53),(.74,.73,.72));col=x.mix(x.rng(w,.52,.72,0,.45),col,(.88,.86,.83));col=x.mix(x.mul(e,.55),col,(1,.97,.92));col=x.mix(x.rng(cav,1,.0,0,.75),col,(.16,.15,.17));col=x.mix(x.rng(x.noise(P,16,6,.7),.60,.75,0,.30),col,(.34,.30,.26))
        if k=='cloth_trim':col=x.mix(1.,col,(.20,.20,.215),'MULTIPLY')
        return col,x.add(.80,x.mul(fine,.16)),0.,x.add(x.add(x.mul(weave,.00018),x.mul(w,.0014)),x.mul(folds,.0045)),ao
    if k in('leather','leather_dark'):
        cr=x.vor(P,240,1,'DISTANCE_TO_EDGE');cr2=x.rng(cr,.0,.10);w=x.noise(P,45,6,.7);e=x.edge(.0035)
        base=((.62,.55,.50),(.86,.78,.70)) if dyed else ((.060,.033,.022),(.125,.070,.045))
        col=x.mix(x.rng(big,.3,.7),*base);col=x.mix(x.rng(w,.55,.75,0,.6),col,tuple(min(1,c*1.45) for c in base[1]));col=x.mix(x.mul(e,x.rng(w,.3,.6,.35,1)),col,(1,.88,.74) if dyed else (.30,.185,.12));col=x.mix(x.rng(cr2,1,0,0,.5),col,tuple(c*.45 for c in base[0]));col=x.mix(x.rng(cav,1,0,0,.8),col,tuple(c*.22 for c in base[0]))
        return col,x.sub(x.add(.50,x.mul(w,.34)),x.mul(e,.12)),0.,x.add(x.mul(cr2,.00035),x.mul(w,.0026)),ao
    if k in('steel','steel_dark','brass'):
        dent=x.noise(P,28,2,.5);sc=x.noise(x.scale(P,(1,7,1)),170,3,.8,1.);sc2=x.noise(x.scale(P,(6,1,3)),130,3,.8,2.);scr=x.m('MAXIMUM',x.rng(sc,.66,.74),x.rng(sc2,.67,.75));e=x.edge(.0035);blot=x.noise(P,55,6,.72)
        c={'steel':((.40,.41,.43),(.52,.53,.55)),'steel_dark':((.135,.142,.155),(.195,.203,.22)),'brass':((.34,.20,.075),(.66,.43,.17))}[k]
        col=x.mix(x.rng(blot,.35,.65),*c);col=x.mix(x.mul(x.m('MAXIMUM',e,x.mul(scr,.55)),.9),col,(.86,.87,.89) if k!='brass' else (.95,.74,.40));col=x.mix(x.rng(cav,1,.05,0,.88),col,tuple(q*.18 for q in c[0]))
        rust=x.mul(x.rng(x.noise(P,34,6,.75),.63,.76),x.rng(cav,1,.4,.08,1)) if k!='brass' else 0.
        col=x.mix(x.mul(rust,.75) if k!='brass' else 0.,col,(.16,.062,.026));met=x.sub(1.,x.mul(rust,.8)) if k!='brass' else 1.
        ro=x.add(x.rng(blot,.25,.75,.33 if k!='steel_dark' else .38,.47),x.rng(cav,1,.2,0,.25));ro=x.sub(ro,x.mul(e,.10));return col,ro,met,x.add(x.add(x.mul(dent,.0030),x.mul(scr,-.00025)),x.mul(blot,.0003)),ao
    if k=='mail':
        s=x.n.new('ShaderNodeSeparateXYZ');x.v(P,s.inputs[0]);u=x.mul(x.m('ARCTAN2',s.outputs[0],s.outputs[2]),13.);v=x.mul(s.outputs[1],88.);co=x.n.new('ShaderNodeCombineXYZ');x.v(u,co.inputs[0]);x.v(x.add(v,x.mul(x.m('FLOOR',u),0.)),co.inputs[1]);d=x.vor(co.outputs[0],1.45,0);ring=x.sub(1.,x.m('ABSOLUTE',x.sub(x.mul(d,2.6),.95),0));rg=x.rng(ring,.35,.95)
        col=x.mix(rg,(.035,.035,.04),(.42,.43,.45));col=x.mix(x.rng(big,.35,.65,0,.4),col,(.13,.12,.12));return col,x.rng(rg,0,1,.75,.36),x.rng(rg,.0,.4),x.mul(rg,.0028),ao
    if k=='wood':
        g=x.noise(x.scale(P,(9,1,9)),26,6,.7,.6);e=x.edge(.004);base=((.48,.42,.36),(.86,.78,.68)) if dyed else ((.075,.038,.018),(.21,.115,.055));col=x.mix(x.rng(g,.32,.68),*base);col=x.mix(x.mul(e,.6),col,tuple(min(1,q*1.5) for q in base[1]));col=x.mix(x.rng(cav,1,0,0,.8),col,tuple(q*.25 for q in base[0]));return col,x.add(.55,x.mul(g,.3)),0.,x.mul(g,.0032),ao
    if k=='hair':
        s=x.n.new('ShaderNodeVectorMath');s.operation='SUBTRACT';x.v(P,s.inputs[0]);s.inputs[1].default_value=(HC[0],-HC[2],HC[1]);sp=x.n.new('ShaderNodeSeparateXYZ');x.v(s.outputs[0],sp.inputs[0]);az=x.m('ARCTAN2',sp.outputs[0],sp.outputs[1]);c=x.n.new('ShaderNodeCombineXYZ');x.v(x.mul(az,15.),c.inputs[0]);x.v(x.mul(sp.outputs[2],2.2),c.inputs[1]);st=x.noise(c.outputs[0],7.,4,.7);
        col=x.mix(x.rng(st,.30,.70),(.38,.34,.32),(1.,.94,.88));col=x.mix(x.rng(cav,1,.0,0,.85),col,(.10,.07,.06));return col,x.add(.40,x.mul(st,.22)),0.,x.mul(st,.0045),ao
    if k=='fur':
        f=x.noise(x.scale(P,(1,.35,1)),150,5,.8,.8);col=x.mix(x.rng(f,.3,.7),(.045,.036,.032),(.36,.30,.25));col=x.mix(x.rng(cav,1,0,0,.7),col,(.02,.016,.014));return col,.92,0.,x.mul(f,.009),ao
    if k=='bone':g=x.noise(x.scale(P,(1,4,1)),40,5,.7);col=x.mix(x.rng(g,.3,.7),(.16,.12,.085),(.52,.44,.33));return x.mix(x.rng(cav,1,0,0,.7),col,(.05,.035,.025)),.5,0.,x.mul(g,.0025),ao
    if k=='gem':return (1,1,1),.12,0.,0.,1.
    if k=='cord':return x.mix(x.rng(fine,.3,.7),(.055,.04,.03),(.16,.12,.09)),.85,0.,x.mul(fine,.001),ao
    if k=='skin':
        lip=x.attr('lip');fl=x.attr('flush');so=x.attr('socket');mi=x.attr('mouthin');mot=x.noise(P,30,5,.65);pore=x.noise(P,420,2,.6);fr_=x.vor(P,75);
        col=x.mix(x.rng(mot,.35,.65),(.74,.555,.455),(.83,.655,.555));col=x.mix(x.mul(fl,.62),col,(.80,.38,.29));fre=x.mul(x.rng(fr_,.16,.08),x.mul(fl,x.rng(x.noise(P,55,2),.50,.62)));col=x.mix(x.mul(fre,.55),col,(.50,.27,.17))
        col=x.mix(x.mul(so,.78),col,(.30,.165,.15));col=x.mix(x.mul(lip,.72),col,(.66,.27,.235));col=x.mix(mi,col,(.13,.03,.03));col=x.mix(x.rng(x.ao(.02),.9,.25,0,.55),col,(.34,.15,.12));ro=x.sub(x.add(.50,x.mul(mot,.14)),x.mul(lip,.17));return col,ro,0.,x.add(x.mul(pore,.00030),x.mul(mot,.0008)),x.ao(.05)
sc=bpy.context.scene
def run(id,o):
    global sc
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=5;sc.cycles.use_denoising=False;sc.render.bake.margin=6;sc.render.bake.use_clear=True
    S=SIZE.get(id,1024);V=o['V'];me=bpy.data.meshes.new(id);me.from_pydata([(x,-z,y) for x,y,z in V],[],[list(f) for f in o['F']]);me.update();me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    ob=bpy.data.objects.new(id,me);sc.collection.objects.link(ob);bpy.context.view_layer.objects.active=ob;ob.select_set(True);cell=np.array([m.endswith('~') for m in o['FM']]);o['FM']=[m.rstrip('~') for m in o['FM']];mats=sorted(set(o['FM']));mt=[]
    dy=o.get('dyes',{})
    for k in mats:
        m=bpy.data.materials.new(k);m.use_nodes=True;me.materials.append(m);mt.append(m)
    me.polygons.foreach_set('material_index',[mats.index(k) for k in o['FM']])
    if 'ZONE' in o:
        for k,z in o['ZONE'].items():a=me.attributes.new(k,'FLOAT','POINT');a.data.foreach_set('value',np.asarray(z,float))
    uv=me.uv_layers.new(name='UVMap')
    if 'UV' in o:uv.data.foreach_set('uv',np.array([c for f in o['UV'] for c in f]).ravel())
    else:
        # sharp plates keep crisp edges in the unwrap
        bpy.ops.object.mode_set(mode='EDIT');bpy.ops.object.mode_set(mode='OBJECT');me.polygons.foreach_set('select',~cell);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.uv.smart_project(angle_limit=1.22,island_margin=.0025,scale_to_bounds=False);bpy.ops.object.mode_set(mode='OBJECT')
        w=np.array([1.]*len(me.polygons))
    uv=me.uv_layers[0];L=np.zeros(len(me.loops)*2);uv.data.foreach_get('uv',L);UVs=[];q=0
    rs=np.random.RandomState(3)
    if 'UV' not in o and cell.any():
        A=L.reshape(-1,2)
        for p in me.polygons:
            ix=list(p.loop_indices)
            if cell[p.index]:
                c=.0588*(rs.randint(17));n=len(ix)
                A[ix]=[[c+.006+.046*(.5+.5*np.cos(2*np.pi*(k+.5)/n)),.004+.046*(.5+.5*np.sin(2*np.pi*(k+.5)/n))] for k in range(n)]
            else:A[ix,1]=.056+A[ix,1]*.944
        L=A.ravel();uv.data.foreach_set('uv',L)
    for p in me.polygons:UVs.append([tuple(L[2*i:2*i+2]) for i in p.loop_indices])
    ims={}
    for ps in('alb','orm','nrm'):
        im=bpy.data.images.new(ps,S,S,alpha=False,float_buffer=False);im.colorspace_settings.name='sRGB' if ps=='alb' else 'Non-Color';ims[ps]=im
        for k,m in zip(mats,mt):
            t=m.node_tree;t.nodes.clear();x=N_(t);out=t.nodes.new('ShaderNodeOutputMaterial');c,r,me_,h,ao=surface(k,x,k in dy or k in DYE)
            if ps=='nrm':
                b=t.nodes.new('ShaderNodeBsdfPrincipled');bp=t.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=1.;bp.inputs['Distance'].default_value=1.;x.v(h,bp.inputs['Height']);bv=t.nodes.new('ShaderNodeBevel');bv.samples=4;bv.inputs[0].default_value=.0022;t.links.new(bv.outputs[0],bp.inputs['Normal']);t.links.new(bp.outputs[0],b.inputs['Normal']);t.links.new(b.outputs[0],out.inputs[0])
            else:
                e=t.nodes.new('ShaderNodeEmission')
                if ps=='alb':x.v(c,e.inputs[0])
                else:co=t.nodes.new('ShaderNodeCombineColor');x.v(ao,co.inputs[0]);x.v(r,co.inputs[1]);x.v(me_,co.inputs[2]);t.links.new(co.outputs[0],e.inputs[0])
                t.links.new(e.outputs[0],out.inputs[0])
            n=t.nodes.new('ShaderNodeTexImage');n.image=im;t.nodes.active=n
        bpy.ops.object.bake(type='NORMAL' if ps=='nrm' else 'EMIT');im.filepath_raw=os.path.abspath(f'tex/{id}_{ps}.png');im.file_format='PNG';im.save()
    return UVs
UVD=pickle.load(open('uv.pkl','rb')) if os.path.exists('uv.pkl') else {}
for id,o in {**D['items'],'body':D['parts']['body']}.items():
    if only and id not in only or 'hair' in o['FM']:continue
    t=time.time();UVD[id]=run(id,o);print('baked',id,round(time.time()-t,1),flush=True);pickle.dump(UVD,open('uv.pkl','wb'))
