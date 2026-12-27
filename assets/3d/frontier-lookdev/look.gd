extends Node3D
# Original procedural set: editable scene composition, not a finalized production asset.
var rng := RandomNumberGenerator.new()
var env := Environment.new()
var shared_sky := Sky.new()
var shared_sky_material := ProceduralSkyMaterial.new()
var sun := DirectionalLight3D.new()
var camera := Camera3D.new()
var hero: Node3D
var player: AnimationPlayer
var hearth: OmniLight3D
var mode = 0
var stone: StandardMaterial3D
var wood: StandardMaterial3D
var plaster: StandardMaterial3D
var roof: StandardMaterial3D
var turf: StandardMaterial3D
var pathmat: StandardMaterial3D
var leafy: Array[StandardMaterial3D]=[]
var mats = {}
var capture = false
func _ready():
	rng.seed=32917
	stone=mat(Color("77766a"),.94,12)
	wood=mat(Color("5b3725"),.88,7)
	plaster=mat(Color("bbae89"),.95,13)
	roof=mat(Color("664a43"),.88,15)
	turf=mat(Color("657344"),.98,13)
	pathmat=mat(Color("9c8056"),.93,18)
	for c in ["455c34","66804a","37533b","71834f"]:
		leafy.append(mat(Color(c),.97,14))
	land()
	cottage(Vector3(-2.7,0,-1.8))
	hearth=OmniLight3D.new()
	add_child(hearth)
	hearth.position=Vector3(-2.7,1.3,-.1)
	hearth.light_color=Color("f6bd6b")
	hearth.omni_range=3.4
	for i in range(18):
		var p=Vector3(rng.randf_range(-10,10),0,rng.randf_range(-11,-3))
		if p.distance_to(Vector3(-2.7,0,-1.8))>4: tree(p,rng.randf_range(2.8,5.8))
	for p in [Vector3(5,0,1),Vector3(5,0,-2),Vector3(-7,0,1),Vector3(7,0,-5)]:
		tree(p,4.2)
	for i in range(65):
		var p=Vector3(rng.randf_range(-10,10),.025,rng.randf_range(-8,7))
		if abs(p.x)>3.8 or p.z < -4: rock(p,rng.randf_range(.06,.28))
	batch_static()
	hero=load("res://frontier-citizen-close.glb").instantiate()
	add_child(hero)
	hero.position=Vector3(1.4,0,1.1)
	hero.rotation.y=deg_to_rad(-12)
	player=hero.find_children("*","AnimationPlayer",true,false)[0]
	player.play("idle")
	player.seek(.15,true)
	player.pause()
	var w=WorldEnvironment.new()
	w.environment=env
	add_child(w)
	add_child(sun)
	sun.shadow_enabled=true
	sun.directional_shadow_mode=DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_max_distance=22
	sun.shadow_blur=2.2
	add_child(camera)
	camera.current=true
	camera.fov=39
	capture="--capture" in OS.get_cmdline_user_args()
	set_view(0)
	if capture:
		await get_tree().process_frame
		for i in range(5):
			set_view(i)
			for j in range(7): await get_tree().process_frame
			await RenderingServer.frame_post_draw
			var im=get_viewport().get_texture().get_image()
			im.save_png("res://capture-%s.png"%i)
			print("CAPTURE ",i," ",im.get_size()," tris=",Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)," calls=",Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
		for child in get_children():
			child.queue_free()
		stone=null;wood=null;plaster=null;roof=null;turf=null;pathmat=null
		leafy.clear()
		env=null
		for j in range(5): await get_tree().process_frame
		get_tree().quit()
func _unhandled_key_input(event):
	if event.pressed and event.keycode>=KEY_1 and event.keycode<=KEY_5:
		set_view(event.keycode-KEY_1)
func set_view(i):
	mode=i
	var night=i==4
	var hush=i==3
	hearth.light_energy=.75 if night else .0
	var sm=shared_sky_material
	sm.sky_top_color=Color("2a425b") if night else (Color("758894") if hush else Color("6b9bbb"))
	sm.sky_horizon_color=Color("5a6175") if night else (Color("aab1af") if hush else Color("9cb4bf"))
	sm.ground_bottom_color=Color("111926")
	sm.ground_horizon_color=sm.sky_horizon_color
	if shared_sky.sky_material != sm: shared_sky.sky_material=sm
	env.background_mode=Environment.BG_SKY
	if env.sky != shared_sky: env.sky=shared_sky
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color("9faabf") if night or hush else Color("c5d7e3")
	env.ambient_light_energy=.36 if night else .43
	env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
	env.fog_enabled=true
	env.fog_light_color=Color("8796a4") if hush else (Color("42536f") if night else Color("b6c4c2"))
	env.fog_density=.075 if hush else .004
	env.adjustment_enabled=true
	env.adjustment_saturation=.48 if hush else 1.05
	sun.light_color=Color("b8c7ff") if night else (Color("ced9dd") if hush else Color("ffe0b7"))
	sun.light_energy=.28 if night else (.55 if hush else .83)
	sun.rotation_degrees=Vector3(-39,-42,0)
	camera.position=[Vector3(4.2,2.35,6.4),Vector3(5.3,3.7,8.7),Vector3(9.0,4.2,7.9),Vector3(9.0,4.2,7.9),Vector3(9.0,4.2,7.9)][i]
	camera.look_at([Vector3(1.4,1.0,1.1),Vector3(-2.7,1.6,-1.8),Vector3(-1.2,1.4,-3),Vector3(-1.2,1.4,-3),Vector3(-1.2,1.4,-3)][i])
	camera.fov=29 if i==0 else 40

func mat(c:Color, rough:float, freq:float)->StandardMaterial3D:
	var m=StandardMaterial3D.new()
	var noise=FastNoiseLite.new()
	noise.seed=int(freq*100)
	noise.frequency=.12
	var tex=NoiseTexture2D.new()
	tex.width=128
	tex.height=128
	tex.seamless=true
	tex.noise=noise
	var grad=Gradient.new()
	grad.colors=PackedColorArray([c.darkened(.25),c.lightened(.16)])
	tex.color_ramp=grad
	m.albedo_texture=tex
	m.roughness=rough
	var norm=NoiseTexture2D.new()
	norm.width=128
	norm.height=128
	norm.seamless=true
	norm.noise=noise
	norm.as_normal_map=true
	norm.bump_strength=1.6
	m.normal_enabled=true
	m.normal_texture=norm
	m.normal_scale=.45
	m.uv1_scale=Vector3(2,2,2)
	m.uv1_triplanar=true
	return m
func mesh(m:Mesh, p:Vector3, material:Material, parent:Node3D=null)->MeshInstance3D:
	var n=MeshInstance3D.new()
	if parent==null: parent=self
	n.mesh=m
	n.material_override=material
	parent.add_child(n)
	n.position=p
	return n
func box(p:Vector3,s:Vector3,m:Material,parent:Node3D=null)->MeshInstance3D:
	var q=BoxMesh.new()
	q.size=s
	return mesh(q,p,m,parent)
func beam(a:Vector3,b:Vector3,w:float,m:Material,parent:Node3D=null):
	var n=box((a+b)/2,Vector3(w,a.distance_to(b),w),m,parent)
	n.quaternion=Quaternion(Vector3.UP,a.direction_to(b))
func tapered(a:Vector3,b:Vector3,r1:float,r2:float,m:Material,parent:Node3D=null):
	var q=CylinderMesh.new()
	q.bottom_radius=r1
	q.top_radius=r2
	q.height=a.distance_to(b)
	q.radial_segments=10
	var n=mesh(q,(a+b)/2,m,parent)
	n.quaternion=Quaternion(Vector3.UP,a.direction_to(b))
func rock(p:Vector3,r:float):
	var q=SphereMesh.new()
	q.radius=r
	q.height=r*1.35
	q.radial_segments=7
	q.rings=4
	var n=mesh(q,p,stone)
	n.scale.x=rng.randf_range(.8,1.65)
	n.rotation.y=rng.randf_range(0,TAU)
func land():
	var st=SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for x in range(-16,16):
		for z in range(-14,14):
			var a=Vector3(x,ground(x,z),z)
			var b=Vector3(x+1,ground(x+1,z),z)
			var c=Vector3(x+1,ground(x+1,z+1),z+1)
			var d=Vector3(x,ground(x,z+1),z+1)
			for v in [a,b,c,a,c,d]:
				st.set_uv(Vector2(v.x*.15,v.z*.15))
				st.add_vertex(v)
	st.generate_normals()
	mesh(st.commit(),Vector3.ZERO,turf)
	var road=SurfaceTool.new()
	road.begin(Mesh.PRIMITIVE_TRIANGLES)
	for j in range(42):
		var z=5.7-j*.19
		var z2=z-.19
		var x=1.15+sin(j*.10)*.6
		var x2=1.15+sin((j+1)*.10)*.6
		var w=.76+sin(j*.49)*.10
		var w2=.76+sin((j+1)*.49)*.10
		var a=Vector3(x-w,.003,z)
		var b=Vector3(x+w,.003,z)
		var c=Vector3(x2+w2,.003,z2)
		var d=Vector3(x2-w2,.003,z2)
		for v in [a,d,c,a,c,b]:
			road.set_uv(Vector2(v.x*.5,v.z*.5))
			road.add_vertex(v)
	road.generate_normals()
	road.index()
	mesh(road.commit(),Vector3.ZERO,pathmat)
	var grassmat=mat(Color("4b6035"),.99,11)
	grassmat.cull_mode=BaseMaterial3D.CULL_DISABLED
	var g=SurfaceTool.new()
	g.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in range(1450):
		var p=Vector3(rng.randf_range(-10,10),0,rng.randf_range(-10,7))
		if abs(p.x-1.4)<1.13 and p.z>-.8:continue
		if p.distance_to(Vector3(-2.7,0,-1.8))<2.5:continue
		p.y=ground(p.x,p.z)+.02
		for j in range(3):
			var h=rng.randf_range(.11,.27)
			var dr=Vector3(cos(j*2.1),0,sin(j*2.1))
			var side=Vector3(-dr.z,0,dr.x)*.018
			for v in [p-side,p+side,p+dr*h*.35+Vector3.UP*h]:
				g.set_uv(Vector2(0,0) if v.y< p.y+.04 else Vector2(.5,1))
				g.add_vertex(v)
	g.generate_normals()
	g.index()
	mesh(g.commit(),Vector3.ZERO,grassmat)
func ground(x,z):
	if abs(x)<6 and z>-4:return -.03
	return -.03+sin(x*.34)*sin(z*.25)*.45
func cottage(p:Vector3):
	var n=Node3D.new()
	n.name="Hearth cottage"
	add_child(n)
	n.position=p
	box(Vector3(0,.24,0),Vector3(3.7,.45,2.9),stone,n)
	box(Vector3(0,1.32,0),Vector3(3.5,1.9,2.65),plaster,n)
	# visible individual ashlar courses, hand-hewn timber posts and braces
	for j in range(2):
		for k in range(8):
			var bx=-1.58+k*.45
			box(Vector3(bx,.14+j*.21,1.46),Vector3(.41,.18,.18),stone,n)
	for x in [-1.8,-.58,.58,1.8]:
		beam(Vector3(x,.42,1.34),Vector3(x,2.3,1.34),.15,wood,n)
	for x in [-1.8,1.8]:
		for z in [-1.35,1.35]: beam(Vector3(x,.42,z),Vector3(x,2.32,z),.17,wood,n)
	for y in [.46,1.47,2.28]:
		beam(Vector3(-1.84,y,1.39),Vector3(1.84,y,1.39),.13,wood,n)
	beam(Vector3(-1.74,1.5,1.42),Vector3(-.65,2.29,1.42),.1,wood,n)
	beam(Vector3(.65,2.29,1.42),Vector3(1.74,1.5,1.42),.1,wood,n)
	var dark=mat(Color("292d2c"),.97,11)
	box(Vector3(0,.94,1.41),Vector3(.82,1.47,.15),dark,n)
	for k in range(5):
		box(Vector3(-.32+k*.16,.95,1.51),Vector3(.15,1.39,.07),wood,n)
	for y in [.43,1.24]:box(Vector3(0,y,1.58),Vector3(.76,.10,.07),wood,n)
	for x in [-1.18,1.18]:
		box(Vector3(x,1.56,1.47),Vector3(.54,.65,.1),wood,n)
		var glow=StandardMaterial3D.new()
		glow.albedo_color=Color("ba9a57")
		glow.emission_enabled=true
		glow.emission=Color("eac286")
		glow.emission_energy_multiplier=.5
		box(Vector3(x,1.56,1.53),Vector3(.38,.46,.045),glow,n)
		beam(Vector3(x,1.32,1.56),Vector3(x,1.79,1.56),.055,wood,n)
		beam(Vector3(x-.2,1.56,1.56),Vector3(x+.2,1.56,1.56),.055,wood,n)
	for s in [-1,1]:
		# tightly lapped roof tiles, no giant featureless block roof.
		for row in range(9):
			for k in range(12):
				var zz=s*(.10+row*.185)
				var yy=3.43-row*.145+rng.randf_range(-.004,.004)+(row%2)*.012
				var tile=box(Vector3(-1.95+k*.35+(row%2)*.055,yy,zz),Vector3(.348,.085,.24),roof,n)
				tile.rotation.x=s*.66
		beam(Vector3(-2.05,2.24,s*1.7),Vector3(2.05,2.24,s*1.7),.16,wood,n)
		for x in [-2.04,2.04]:beam(Vector3(x,3.47,0),Vector3(x,2.25,s*1.72),.16,wood,n)
	beam(Vector3(-2.08,3.48,0),Vector3(2.08,3.48,0),.145,roof,n)
	box(Vector3(1.1,3.16,-.7),Vector3(.52,1.65,.55),stone,n)
	box(Vector3(1.1,4.02,-.7),Vector3(.68,.17,.69),stone,n)
func tree(p:Vector3,h:float):
	var n=Node3D.new()
	n.name="Layered oak"
	add_child(n)
	n.position=p
	var a=Vector3.ZERO
	var b=Vector3(.12,h*.4,-.11)
	var c=Vector3(-.10,h*.72,.17)
	tapered(a,b,.24,.15,wood,n)
	tapered(b,c,.15,.08,wood,n)
	tapered(c,Vector3(.02,h*.92,-.14),.08,.025,wood,n)
	for k in range(8):
		var ang=k*2.399
		var from=b.lerp(c,rng.randf_range(.1,.9))
		var tip=Vector3(cos(ang)*h*.25,h*rng.randf_range(.7,.96),sin(ang)*h*.24)
		tapered(from,tip,.075,.02,wood,n)
		# Hundreds of angled, folded leaf meshes wrap a branching crown. Compact
		# core removes holes from distant views while the actual leaf edges break silhouettes.
		var q=SphereMesh.new()
		q.radius=h*.105
		q.height=q.radius*1.5
		q.radial_segments=9
		q.rings=5
		mesh(q,tip,leafy[k%leafy.size()],n)
		var st=SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var leafmat=leafy[(k+1)%leafy.size()]
		leafmat.cull_mode=BaseMaterial3D.CULL_DISABLED
		for j in range(48):
			var theta=rng.randf_range(0,TAU)
			var zz=rng.randf_range(-1,1)
			var rr=sqrt(1-zz*zz)
			var radial=Vector3(cos(theta)*rr,zz*.70,sin(theta)*rr)
			var center=tip+radial*h*rng.randf_range(.10,.22)
			var axis=Vector3(cos(j*2.4),rng.randf_range(-.6,.6),sin(j*2.4)).normalized()*h*rng.randf_range(.045,.065)
			var side=Vector3(-axis.z,rng.randf_range(-.12,.12),axis.x).normalized()*axis.length()*.56
			var crest=center+Vector3.UP*axis.length()*.15
			var left=center-side
			var right=center+side
			var end=center+axis
			var start=center-axis
			for v in [start,crest,left,left,crest,end,start,right,crest,crest,right,end]:
				st.set_uv(Vector2(v.x,v.z))
				st.add_vertex(v)
		st.generate_normals()
		st.index()
		mesh(st.commit(),Vector3.ZERO,leafmat,n)

func batch_static():
	var batches={}
	var materials={}
	for obj in find_children("*","MeshInstance3D",true,false):
		var material=obj.material_override
		if material==null:continue
		var cell=Vector2i(floori(obj.global_position.x/12.0),floori(obj.global_position.z/12.0))
		var key=str(material.get_instance_id())+":"+str(cell)
		if not batches.has(key):
			var st=SurfaceTool.new()
			st.begin(Mesh.PRIMITIVE_TRIANGLES)
			batches[key]=st
			materials[key]=material
		var st:SurfaceTool=batches[key]
		for surf in obj.mesh.get_surface_count():
			st.append_from(obj.mesh,surf,obj.global_transform)
		obj.get_parent().remove_child(obj)
		obj.free()
	for key in batches:
		var st:SurfaceTool=batches[key]
		var merged=st.commit()
		mesh(merged,Vector3.ZERO,materials[key])
	print("Static environment batches ",batches.size())
