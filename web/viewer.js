import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
const $ = id => document.getElementById(id);
const actions = [
  ['idle','Idle','◉'], ['walk','Walk','↟'], ['run','Run','»'], ['sit','Sit','⌑'], ['sleep','Sleep','☾'],
  ['talk','Talk','⋯'], ['work','Work','⚒'], ['dig','Dig','⛏'], ['harvest','Harvest','♧'], ['attack','Attack','⚔']
];
const stage = $('stage'), canvas = $('view');
let renderer, mixer, active, model, toolGroups = new Map(), clock = new THREE.Clock(), clips = new Map(), actionName = 'idle', paused=false, auto=false, elapsed=0, speedIndex=1;
const speeds=[0.5,1,1.5,2], scene=new THREE.Scene(), camera=new THREE.PerspectiveCamera(35,1,.05,100);
const center = new THREE.Vector3(0,1,0);
let orbit=0, elevation=.08, distance=4.7, previousView=null;
const root=new THREE.Group(); scene.add(root);
// The imported atlas colors already carry lighting; the extra ambient light is
// intentionally diffuse, so the rear and face remain visible.
scene.add(new THREE.HemisphereLight(0xfff2d8,0xb2b9ab,2.2));
const key=new THREE.DirectionalLight(0xfff3df,2.5);key.position.set(3,5,4);scene.add(key);
const rim=new THREE.DirectionalLight(0xffdcb2,1.1);rim.position.set(-3,4,-4);scene.add(rim);
const plinth=new THREE.Mesh(new THREE.CylinderGeometry(1.06,1.14,.09,64),new THREE.MeshStandardMaterial({color:0x817558,roughness:1}));
plinth.position.y=-.055;scene.add(plinth);
const ring=new THREE.Mesh(new THREE.TorusGeometry(.99,.010,8,64),new THREE.MeshBasicMaterial({color:0xd2bc8b}));ring.rotation.x=-Math.PI/2;ring.position.y=-.003;scene.add(ring);
const updateCamera=()=>{camera.position.set(center.x+distance*Math.sin(orbit)*Math.cos(elevation),center.y+distance*Math.sin(elevation),center.z+distance*Math.cos(orbit)*Math.cos(elevation));camera.lookAt(center);};
function resize(){if(!renderer)return;const w=stage.clientWidth,h=stage.clientHeight;if(w<1||h<1)return;renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();updateCamera();}
// Rigid handheld tools parented to the actual fitted hand joints. Geometry is
// original, lightweight, and kept separate from character skinning.
function buildTools(){
 const hand=model.getObjectByName('hand_r'), left=model.getObjectByName('hand_l');
 if(!hand||!left)throw new Error('Fitted hand joints missing');
 model.updateMatrixWorld(true);
 const wood=new THREE.MeshStandardMaterial({color:0x79512e,roughness:.88});
 const metal=new THREE.MeshStandardMaterial({color:0x9aaba3,roughness:.42,metalness:.35});
 const dark=new THREE.MeshStandardMaterial({color:0x555e56,roughness:.77});
 const wicker=new THREE.MeshStandardMaterial({color:0xa37743,roughness:.95});
 const rim=new THREE.MeshStandardMaterial({color:0xe1b66b,roughness:.9});
 function add(g,geo,mat,x,y,z,rx=0,ry=0,rz=0){
   const m=new THREE.Mesh(geo,mat);m.position.set(x,y,z);m.rotation.set(rx,ry,rz);g.add(m);return m;
 }
 function anchor(bone,key){
   const g=new THREE.Group();g.name='Tool_'+key;
   // Fit handle to fist centre below and slightly in front of wrist in rest space.
   const inv=bone.getWorldQuaternion(new THREE.Quaternion()).invert();
   const offset=new THREE.Vector3(0,-.06,.075).applyQuaternion(inv);
   g.position.copy(offset);g.quaternion.copy(inv);bone.add(g);
   g.visible=false;toolGroups.set(key,g);return g;
 }
 const shovel=anchor(hand,'dig');
 // Handle points down, with blade below the grip. A modest forward tilt
 // keeps the spade clear of the reconstructed sleeve.
 shovel.rotateZ(.35);add(shovel,new THREE.CylinderGeometry(.025,.03,.58,10),wood,0,.08,0);
 add(shovel,new THREE.CylinderGeometry(.034,.034,.12,10),dark,0,-.18,0);
 const blade=new THREE.Shape();blade.moveTo(-.115,0);blade.quadraticCurveTo(-.139,-.105,0,-.16);blade.quadraticCurveTo(.139,-.105,.115,0);blade.lineTo(-.115,0);
 const bladeMesh=add(shovel,new THREE.ExtrudeGeometry(blade,{depth:.026,bevelEnabled:true,bevelThickness:.012,bevelSize:.012,bevelSegments:2,steps:1}),metal,0,-.21,-.013);
 add(shovel,new THREE.TorusGeometry(.061,.018,8,16),wood,0,.37,0);
 const hammer=anchor(hand,'work');hammer.rotateZ(.15);add(hammer,new THREE.CylinderGeometry(.024,.029,.39,10),wood,0,.133,0);
 add(hammer,new THREE.BoxGeometry(.22,.11,.12,1,1,1),metal,0,.34,0);
 add(hammer,new THREE.BoxGeometry(.075,.125,.128),dark,-.09,.34,0);
 const basket=anchor(left,'harvest');
 add(basket,new THREE.CylinderGeometry(.18,.135,.18,16,1,true),wicker,0,-.19,0);
 add(basket,new THREE.CylinderGeometry(.138,.138,.018,16),wicker,0,-.28,0);
 add(basket,new THREE.TorusGeometry(.18,.019,8,24),rim,0,-.10,0,Math.PI/2);
 add(basket,new THREE.TorusGeometry(.15,.018,8,24),rim,0,-.24,0,Math.PI/2);
 add(basket,new THREE.TorusGeometry(.145,.017,8,24,Math.PI),rim,0,-.10,0,0,0,0);
 const practice=anchor(hand,'attack');practice.rotateZ(.16);add(practice,new THREE.CylinderGeometry(.026,.03,.18,10),wood,0,.025,0);
 add(practice,new THREE.BoxGeometry(.17,.035,.07),dark,0,.125,0);
 add(practice,new THREE.BoxGeometry(.075,.40,.038),wood,0,.33,0);
 add(practice,new THREE.ConeGeometry(.053,.09,4),wood,0,.565,0,0,Math.PI/4,0);
 const stool=new THREE.Group();stool.name='Tool_sit';stool.visible=false;root.add(stool);toolGroups.set('sit',stool);
 add(stool,new THREE.CylinderGeometry(.34,.33,.055,24),wood,0,.235,-.075);
 for(const x of [-.19,.19])for(const z of [-.13,-.38])add(stool,new THREE.CylinderGeometry(.035,.042,.22,10),wood,x,.11,z);
 const bed=new THREE.Group();bed.name='Tool_sleep';bed.visible=false;root.add(bed);toolGroups.set('sleep',bed);
 add(bed,new THREE.BoxGeometry(1.33,.065,1.98),wicker,0,.035,-.03);
 add(bed,new THREE.BoxGeometry(.69,.06,.43),rim,0,.09,-.71);

}
function select(name, manual=true){
  if(!clips.has(name))return false;
  if(name==='sleep' && actionName!=='sleep'){
    previousView={orbit,elevation,distance};orbit=1.0;elevation=.70;distance=4.65;updateCamera();$('orbit').value=String(THREE.MathUtils.radToDeg(orbit));
  }else if(actionName==='sleep'&&name!=='sleep'&&previousView){
    ({orbit,elevation,distance}=previousView);previousView=null;updateCamera();$('orbit').value=String(THREE.MathUtils.radToDeg(orbit));
  }
  if(manual){auto=false;$('auto').setAttribute('aria-pressed','false');}
  const next=mixer.clipAction(clips.get(name));if(active!==next){next.reset().play();if(active)active.crossFadeTo(next,.18,false);active=next;}else next.reset().play();
  for(const [key,group] of toolGroups)group.visible=key===name;
  stage.dataset.activeProp=toolGroups.has(name)?name:'none';
  actionName=name;elapsed=0;paused=false;mixer.timeScale=speeds[speedIndex];$('play').textContent='Pause';$('play').setAttribute('aria-pressed','false');$('play').setAttribute('aria-label','Pause animation');
  $('current').textContent=actions.find(a=>a[0]===name)[1];
  document.querySelectorAll('.motions button').forEach(b=>{const s=b.dataset.action===name;b.classList.toggle('selected',s);b.setAttribute('aria-pressed',String(s));});
  return true;
}
for(const [name,label,icon] of actions){const b=document.createElement('button');b.dataset.action=name;b.id='motion-'+name;b.setAttribute('aria-pressed','false');b.setAttribute('aria-label',label);b.innerHTML='<span class="icon" aria-hidden="true">'+icon+'</span><span class="label">'+label+'</span>';b.addEventListener('click',()=>select(name));$('motions').append(b);}
$('play').addEventListener('click',()=>{if(!mixer)return;paused=!paused;mixer.timeScale=paused?0:speeds[speedIndex];$('play').textContent=paused?'Resume':'Pause';$('play').setAttribute('aria-label',paused?'Resume animation':'Pause animation');$('play').setAttribute('aria-pressed',String(paused));});
$('speed').addEventListener('click',()=>{speedIndex=(speedIndex+1)%speeds.length;$('speed').textContent=speeds[speedIndex]+'× speed';$('speed').setAttribute('aria-label','Change playback speed: '+speeds[speedIndex]+'× speed');if(mixer&&!paused)mixer.timeScale=speeds[speedIndex]});
$('auto').addEventListener('click',()=>{if(!mixer)return;auto=!auto;$('auto').setAttribute('aria-pressed',String(auto));elapsed=0;if(auto)select(actionName,false);});
function zoom(factor){distance=THREE.MathUtils.clamp(distance*factor,2.15,7);updateCamera();}
$('zoom-in').addEventListener('click',()=>zoom(.85));$('zoom-out').addEventListener('click',()=>zoom(1.18));
$('reset').addEventListener('click',()=>{orbit=0;elevation=.08;distance=4.7;$('orbit').value='0';updateCamera();});
$('orbit').addEventListener('input',()=>{orbit=THREE.MathUtils.degToRad(Number($('orbit').value));updateCamera();});
const pointers=new Map();let oldPinch=0;
function pinch(){const [a,b]=pointers.values();return a&&b?Math.hypot(a.x-b.x,a.y-b.y):0;}
canvas.addEventListener('pointerdown',e=>{canvas.setPointerCapture(e.pointerId);pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});oldPinch=pinch();});
canvas.addEventListener('pointermove',e=>{const prev=pointers.get(e.pointerId);if(!prev)return;const dx=e.clientX-prev.x,dy=e.clientY-prev.y;pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});if(pointers.size===2){const p=pinch();if(oldPinch>0&&p>0)zoom(oldPinch/p);oldPinch=p;}else if(pointers.size===1){orbit-=dx*.013;elevation=THREE.MathUtils.clamp(elevation+dy*.009,-.2,.75);$('orbit').value=String(THREE.MathUtils.radToDeg(Math.atan2(Math.sin(orbit),Math.cos(orbit))));updateCamera();}});
const end=e=>{pointers.delete(e.pointerId);oldPinch=pinch();};canvas.addEventListener('pointerup',end);canvas.addEventListener('pointercancel',end);canvas.addEventListener('lostpointercapture',end);
canvas.addEventListener('wheel',e=>{e.preventDefault();zoom(Math.exp(e.deltaY*.001));},{passive:false});
try{
 renderer=new THREE.WebGLRenderer({canvas,antialias:true,alpha:true,powerPreference:'high-performance'});renderer.setPixelRatio(Math.min(devicePixelRatio,1.7));renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.NoToneMapping;
 const bytes=Uint8Array.from(atob(window.PEASANT_GLB),c=>c.charCodeAt(0));
 new GLTFLoader().parse(bytes.buffer,'',gltf=>{
   model=gltf.scene;
   // Pilot uses baked vertex colors; preserving these directly is closest to
   // the reference comparison from Blender and avoids re-lighting baked AO.
   model.traverse(o=>{if(o.isMesh&&o.geometry.attributes.color){o.material=new THREE.MeshBasicMaterial({vertexColors:true,side:THREE.FrontSide});o.frustumCulled=false;}});
   root.add(model);
   const bounds=new THREE.Box3().setFromObject(model), size=bounds.getSize(new THREE.Vector3()), mid=bounds.getCenter(new THREE.Vector3());
   model.position.set(-mid.x,-bounds.min.y,-mid.z);const k=1.98/size.y;root.scale.setScalar(k);
   buildTools();
   mixer=new THREE.AnimationMixer(model);for(const clip of gltf.animations)clips.set(clip.name.toLowerCase(),clip);
   if(actions.some(([name])=>!clips.has(name)))throw new Error('Missing required animation');
   $('status').textContent='3D ready · 10 motions';document.body.dataset.ready='true';select('idle',false);resize();
 },e=>{$('status').textContent='Model failed to load';console.error(e);document.body.dataset.ready='false';});
 new ResizeObserver(resize).observe(stage);
 renderer.setAnimationLoop(frame);
 document.addEventListener('visibilitychange',()=>{if(document.hidden)renderer.setAnimationLoop(null);else{clock.getDelta();renderer.setAnimationLoop(frame);}});
 // Single frame callback is restored after activity resumes.
 function frame(){const dt=Math.min(clock.getDelta(),.05);if(mixer){mixer.update(dt);if(auto&&!paused){elapsed+=dt*speeds[speedIndex];if(elapsed>=Math.max(2.8,clips.get(actionName).duration*1.6)){select(actions[(actions.findIndex(a=>a[0]===actionName)+1)%actions.length][0],false);}}}renderer.render(scene,camera);}
 resize();
}catch(e){$('status').textContent='3D unavailable on this device';console.error(e);document.body.dataset.ready='false';}
