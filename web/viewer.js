import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
const $ = id => document.getElementById(id);
const actions = [
  ['idle','Idle','◉'], ['walk','Walk','↟'], ['run','Run','»'], ['sit','Sit','⌑'], ['sleep','Sleep','☾'],
  ['talk','Talk','⋯'], ['work','Work','⚒'], ['dig','Dig','⛏'], ['harvest','Harvest','♧'], ['attack','Attack','⚔']
];
const stage = $('stage'), canvas = $('view');
let renderer, mixer, active, model, toolGroups = new Map(), dirtParticles=[], lastDigPhase=-1, lowGPU=false, frameBudget=0, dirty=true, clock = new THREE.Clock(), clips = new Map(), actionName = 'idle', paused=false, auto=false, elapsed=0, speedIndex=1;
const speeds=[0.5,1,1.5,2], scene=new THREE.Scene(), camera=new THREE.PerspectiveCamera(35,1,.05,100);
const center = new THREE.Vector3(0,1,0);
let orbit=0, elevation=.08, distance=4.7, previousView=null;
const root=new THREE.Group(); scene.add(root);
// The imported atlas colors already carry lighting; the extra ambient light is
// intentionally diffuse, so the rear and face remain visible.
const hemi=new THREE.HemisphereLight(0xfffaf4,0xbcbcc8,.65);scene.add(hemi);
const key=new THREE.DirectionalLight(0xfff9ed,1.45);key.position.set(3,5,4);scene.add(key);
const rim=new THREE.DirectionalLight(0xc2d9ff,.48);rim.position.set(-3,4,-4);scene.add(rim);
let lightIndex=0, faceView=false, facePrevious=null, compareDistance=null;
const lightPresets=[
 {name:'Studio',pos:[-3,5,4],color:0xfff9ed,intensity:1.68,rim:0xc2d9ff,env:.73},
 {name:'Warm',pos:[-4,3,3],color:0xffb96e,intensity:1.45,rim:0xffe4b7,env:.50},
 {name:'Cool',pos:[4,4,-2],color:0xafcfff,intensity:1.65,rim:0xffe5c4,env:.52}
];
function applyLight(){dirty=true;const p=lightPresets[lightIndex];key.position.set(...p.pos);key.color.setHex(p.color);key.intensity=p.intensity*(lowGPU?1.12:1);rim.color.setHex(p.rim);scene.environmentIntensity=p.env*(lowGPU?2.0:1);$('lighting').textContent=p.name+' light';$('lighting').setAttribute('aria-label','Lighting: '+p.name);stage.dataset.lighting=p.name;}
$('lighting').addEventListener('click',()=>{lightIndex=(lightIndex+1)%lightPresets.length;applyLight();});
$('reference').addEventListener('click',()=>{
 const shown=$('reference-panel').hidden;$('reference-panel').hidden=!shown;stage.classList.toggle('compare-mode',shown);
 $('reference').setAttribute('aria-pressed',String(shown));$('reference').textContent=shown?'Hide ref':'Reference';
 if(shown){compareDistance=distance;distance=Math.max(distance,5.25);}else if(compareDistance!==null){distance=compareDistance;compareDistance=null;}
 resize();updateCamera();
});

const plinth=new THREE.Mesh(new THREE.CylinderGeometry(1.06,1.14,.09,64),new THREE.MeshStandardMaterial({color:0x6f675c,roughness:1}));
plinth.position.y=-.055;scene.add(plinth);plinth.receiveShadow=true;
const ring=new THREE.Mesh(new THREE.TorusGeometry(.99,.010,8,64),new THREE.MeshBasicMaterial({color:0xc9b47e}));ring.rotation.x=-Math.PI/2;ring.position.y=-.003;scene.add(ring);
// Cheap, only-on-ground soft contact shadow, especially helpful on a
// slower GPU using baked AO instead of the dynamic shadow pass.
const shadowCanvas=document.createElement('canvas');shadowCanvas.width=64;shadowCanvas.height=64;
const shadowCtx=shadowCanvas.getContext('2d');const grad=shadowCtx.createRadialGradient(32,32,3,32,32,31);grad.addColorStop(0,'rgba(0,0,0,.43)');grad.addColorStop(.4,'rgba(0,0,0,.25)');grad.addColorStop(1,'rgba(0,0,0,0)');shadowCtx.fillStyle=grad;shadowCtx.fillRect(0,0,64,64);
const contact=new THREE.Mesh(new THREE.PlaneGeometry(1.52,1.05),new THREE.MeshBasicMaterial({map:new THREE.CanvasTexture(shadowCanvas),transparent:true,depthWrite:false}));contact.rotation.x=-Math.PI/2;contact.position.set(0,.002,.02);scene.add(contact);

const updateCamera=()=>{dirty=true;camera.position.set(center.x+distance*Math.sin(orbit)*Math.cos(elevation),center.y+distance*Math.sin(elevation),center.z+distance*Math.cos(orbit)*Math.cos(elevation));camera.lookAt(center);};
function resize(){if(!renderer)return;const w=canvas.clientWidth,h=stage.clientHeight;if(w<1||h<1)return;renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();updateCamera();}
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
 // Contact context for the shovel: a separate soil patch and a small set
 // of deterministic particles on the downstroke. These are original meshes.
 const soil=new THREE.Group();soil.name='Soil patch';soil.visible=false;root.add(soil);
 const groundMat=new THREE.MeshStandardMaterial({color:0x61432e,roughness:.96});
 add(soil,new THREE.CylinderGeometry(.28,.33,.045,20),groundMat,.63,.023,.23);
 for(let i=0;i<5;i++){const angle=i*2.4;add(soil,new THREE.IcosahedronGeometry(.035,0),groundMat,.63+Math.cos(angle)*.19,.055,.23+Math.sin(angle)*.19);}
 for(let i=0;i<8;i++){const clump=new THREE.Mesh(new THREE.IcosahedronGeometry(.018+(i%3)*.005,0),groundMat);clump.visible=false;root.add(clump);dirtParticles.push({mesh:clump,age:0,v:new THREE.Vector3()});}
 let previousDig=toolGroups.get('dig');const digGroup=new THREE.Group();
 // Tool groups and fixed scene props share the action key via visibility hooks.
 digGroup.userData.parts=[previousDig,soil];toolGroups.set('dig',digGroup);
 const bed=new THREE.Group();bed.name='Tool_sleep';bed.visible=false;root.add(bed);toolGroups.set('sleep',bed);
 add(bed,new THREE.BoxGeometry(1.33,.065,1.98),wicker,0,.035,-.03);
 add(bed,new THREE.BoxGeometry(.69,.06,.43),rim,0,.09,-.71);

}
function select(name, manual=true){
  if(!clips.has(name))return false;
  if(name==='sleep' && actionName!=='sleep'){
    if(faceView){faceView=false;center.set(0,1,0);$('face').textContent='Face';$('face').setAttribute('aria-label','Inspect face');if(facePrevious)({orbit,elevation,distance}=facePrevious);facePrevious=null;}
    previousView={orbit,elevation,distance};orbit=1.0;elevation=.70;distance=4.65;updateCamera();$('orbit').value=String(THREE.MathUtils.radToDeg(orbit));
  }else if(actionName==='sleep'&&name!=='sleep'&&previousView){
    ({orbit,elevation,distance}=previousView);previousView=null;updateCamera();$('orbit').value=String(THREE.MathUtils.radToDeg(orbit));
  }
  if(manual){auto=false;$('auto').setAttribute('aria-pressed','false');}
  const next=mixer.clipAction(clips.get(name));if(active!==next){next.reset().play();if(active)active.crossFadeTo(next,.18,false);active=next;}else next.reset().play();
  for(const [key,group] of toolGroups){group.visible=key===name;if(group.userData.parts)for(const part of group.userData.parts)part.visible=key===name;}
  stage.dataset.activeProp=toolGroups.has(name)?name:'none';
  actionName=name;dirty=true;elapsed=0;lastDigPhase=-1;for(const p of dirtParticles)p.mesh.visible=false;paused=false;mixer.timeScale=speeds[speedIndex];$('play').textContent='Pause';$('play').setAttribute('aria-pressed','false');$('play').setAttribute('aria-label','Pause animation');
  $('current').textContent=actions.find(a=>a[0]===name)[1];
  document.querySelectorAll('.motions button').forEach(b=>{const s=b.dataset.action===name;b.classList.toggle('selected',s);b.setAttribute('aria-pressed',String(s));});
  return true;
}
for(const [name,label,icon] of actions){const b=document.createElement('button');b.dataset.action=name;b.id='motion-'+name;b.setAttribute('aria-pressed','false');b.setAttribute('aria-label',label);b.innerHTML='<span class="icon" aria-hidden="true">'+icon+'</span><span class="label">'+label+'</span>';b.addEventListener('click',()=>select(name));$('motions').append(b);}
$('play').addEventListener('click',()=>{if(!mixer)return;paused=!paused;dirty=true;mixer.timeScale=paused?0:speeds[speedIndex];$('play').textContent=paused?'Resume':'Pause';$('play').setAttribute('aria-label',paused?'Resume animation':'Pause animation');$('play').setAttribute('aria-pressed',String(paused));});
$('pose').addEventListener('input',()=>{
 if(!active||!mixer)return;
 auto=false;$('auto').setAttribute('aria-pressed','false');paused=true;mixer.timeScale=0;
 const phase=Number($('pose').value)/100;active.time=Math.min(clips.get(actionName).duration-.00001,phase*clips.get(actionName).duration);
 active.setEffectiveWeight(1);mixer.update(0);dirty=true;$('pose-value').textContent=Math.round(phase*100)+'%';
 $('play').textContent='Resume';$('play').setAttribute('aria-label','Resume animation');$('play').setAttribute('aria-pressed','true');
});
$('speed').addEventListener('click',()=>{speedIndex=(speedIndex+1)%speeds.length;$('speed').textContent=speeds[speedIndex]+'× speed';$('speed').setAttribute('aria-label','Change playback speed: '+speeds[speedIndex]+'× speed');if(mixer&&!paused)mixer.timeScale=speeds[speedIndex]});
$('auto').addEventListener('click',()=>{if(!mixer)return;auto=!auto;$('auto').setAttribute('aria-pressed',String(auto));elapsed=0;if(auto)select(actionName,false);});
function zoom(factor){distance=THREE.MathUtils.clamp(distance*factor,2.15,7);updateCamera();}
$('zoom-in').addEventListener('click',()=>zoom(.85));$('zoom-out').addEventListener('click',()=>zoom(1.18));
$('reset').addEventListener('click',()=>{faceView=false;facePrevious=null;center.set(0,1,0);$('face').textContent='Face';$('face').setAttribute('aria-label','Inspect face');orbit=0;elevation=.08;distance=4.7;$('orbit').value='0';updateCamera();});
 $('face').addEventListener('click',()=>{if(!faceView){facePrevious={orbit,elevation,distance};faceView=true;center.set(.05,1.42,0);orbit=0;elevation=.02;distance=2.48;$('face').textContent='Full body';$('face').setAttribute('aria-label','Full body');}else{faceView=false;center.set(0,1,0);if(facePrevious)({orbit,elevation,distance}=facePrevious);facePrevious=null;$('face').textContent='Face';$('face').setAttribute('aria-label','Inspect face');}updateCamera();$('orbit').value=String(THREE.MathUtils.radToDeg(orbit));});
$('orbit').addEventListener('input',()=>{orbit=THREE.MathUtils.degToRad(Number($('orbit').value));updateCamera();});
const pointers=new Map();let oldPinch=0;
function pinch(){const [a,b]=pointers.values();return a&&b?Math.hypot(a.x-b.x,a.y-b.y):0;}
canvas.addEventListener('pointerdown',e=>{canvas.setPointerCapture(e.pointerId);pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});oldPinch=pinch();});
canvas.addEventListener('pointermove',e=>{const prev=pointers.get(e.pointerId);if(!prev)return;const dx=e.clientX-prev.x,dy=e.clientY-prev.y;pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});if(pointers.size===2){const p=pinch();if(oldPinch>0&&p>0)zoom(oldPinch/p);oldPinch=p;}else if(pointers.size===1){orbit-=dx*.013;elevation=THREE.MathUtils.clamp(elevation+dy*.009,-.2,.75);$('orbit').value=String(THREE.MathUtils.radToDeg(Math.atan2(Math.sin(orbit),Math.cos(orbit))));updateCamera();}});
const end=e=>{pointers.delete(e.pointerId);oldPinch=pinch();};canvas.addEventListener('pointerup',end);canvas.addEventListener('pointercancel',end);canvas.addEventListener('lostpointercapture',end);
canvas.addEventListener('wheel',e=>{e.preventDefault();zoom(Math.exp(e.deltaY*.001));},{passive:false});
try{
 renderer=new THREE.WebGLRenderer({canvas,antialias:true,alpha:true,powerPreference:'high-performance'});const gl=renderer.getContext();const debug=gl.getExtension('WEBGL_debug_renderer_info');
 const gpu=debug?String(gl.getParameter(debug.UNMASKED_RENDERER_WEBGL)):'';
 lowGPU=/SwiftShader|llvmpipe|Software Renderer/i.test(gpu)||navigator.hardwareConcurrency<=4;
 renderer.setPixelRatio(Math.min(devicePixelRatio,lowGPU?1.0:1.4));
 stage.dataset.renderTier=lowGPU?'efficient':'studio';renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.NeutralToneMapping;renderer.toneMappingExposure=lowGPU?1.24:1.04;
 renderer.shadowMap.enabled=!lowGPU;renderer.shadowMap.type=THREE.PCFSoftShadowMap;key.castShadow=!lowGPU;key.shadow.mapSize.set(256,256);key.shadow.camera.left=-2;key.shadow.camera.right=2;key.shadow.camera.top=2;key.shadow.camera.bottom=-2;key.shadow.normalBias=.025;key.shadow.bias=-.0004;
 if(!lowGPU){
   const pmrem=new THREE.PMREMGenerator(renderer);const envScene=new RoomEnvironment();scene.environment=pmrem.fromScene(envScene,.06).texture;envScene.dispose();pmrem.dispose();
 }else{
   // The direct BRDF lighting and every UV map remain active. Use a modest
   // direct-light rig instead of costly cube-convolution/shadow passes on
   // software GPUs. No unlit material fallback.
   hemi.intensity=.74;rim.intensity=.60;
   // Tiny procedural studio equirectangular map (64x32) creates a very
   // inexpensive 16px PMREM cubemap; unlike RoomEnvironment's default
   // cube render it avoids repeated high-res software rendering.
   const w=64,h=32,pix=new Uint8Array(w*h*4);
   for(let y=0;y<h;y++)for(let x=0;x<w;x++){
     const theta=Math.PI*y/(h-1),phi=Math.PI*2*x/(w-1),dy=Math.cos(theta);
     const dome=.54+.40*Math.max(0,dy),glow=Math.pow(Math.max(0,Math.cos(phi-.7)*Math.sin(theta)),8)*.18;
     const i=(y*w+x)*4;pix[i]=Math.round(255*Math.min(1,dome+glow+.025));pix[i+1]=Math.round(255*Math.min(1,dome+glow));pix[i+2]=Math.round(255*Math.min(1,dome+glow-.015));pix[i+3]=255;
   }
   const tinyEnv=new THREE.DataTexture(pix,w,h,THREE.RGBAFormat);tinyEnv.colorSpace=THREE.SRGBColorSpace;tinyEnv.mapping=THREE.EquirectangularReflectionMapping;tinyEnv.needsUpdate=true;
   const pmrem=new THREE.PMREMGenerator(renderer);scene.environment=pmrem.fromEquirectangular(tinyEnv).texture;pmrem.dispose();tinyEnv.dispose();
 }applyLight();
 const bytes=Uint8Array.from(atob(window.PEASANT_GLB),c=>c.charCodeAt(0));
 const onModel=gltf=>{
   model=gltf.scene;
   // Pilot uses baked vertex colors; preserving these directly is closest to
   // the reference comparison from Blender and avoids re-lighting baked AO.
   let pbrMaterial=null;
   model.traverse(o=>{
     if(o.isMesh){o.frustumCulled=false;o.castShadow=true;o.receiveShadow=true;}
     if(o.isMesh&&o.material?.map&&o.material.normalMap&&o.material.roughnessMap&&o.material.metalnessMap&&o.material.aoMap){
       pbrMaterial=o.material;
       // Imported PBR material remains active. A tiny warm albedo emission
       // preserves the reference's hand-painted miniature color.
       o.material.emissiveMap=o.material.map;o.material.emissive.setHex(0x4d3828);o.material.emissiveIntensity=.055;
     }
   });
   if(!pbrMaterial)throw new Error('Missing imported PBR material slots');
   const slots=['map','normalMap','roughnessMap','metalnessMap','aoMap'];
   if(!slots.every(k=>pbrMaterial[k]?.image&&(pbrMaterial[k].image.width||pbrMaterial[k].image.videoWidth)>0))throw new Error('PBR image decoding failed');
   stage.dataset.pbrReady='true';$('pbr-badge').textContent='PBR · 5 maps loaded';

   root.add(model);
   const bounds=new THREE.Box3().setFromObject(model), size=bounds.getSize(new THREE.Vector3()), mid=bounds.getCenter(new THREE.Vector3());
   model.position.set(-mid.x,-bounds.min.y,-mid.z);const k=1.98/size.y;root.scale.setScalar(k);
   buildTools();
   mixer=new THREE.AnimationMixer(model);for(const clip of gltf.animations)clips.set(clip.name.toLowerCase(),clip);
   if(actions.some(([name])=>!clips.has(name)))throw new Error('Missing required animation');
   $('status').textContent='3D ready · 10 motions';document.body.dataset.ready='true';select('idle',false);resize();
 };
 function dataUriGLB(buffer){
   const u=new Uint8Array(buffer),d=new DataView(buffer);
   const n=d.getUint32(12,true),j=JSON.parse(new TextDecoder().decode(u.subarray(20,20+n)));
   const binStart=28+n;
   for(const im of j.images||[]){
     if(im.bufferView===undefined)continue;
     const v=j.bufferViews[im.bufferView],start=binStart+(v.byteOffset||0);
     const raw=u.subarray(start,start+v.byteLength);let str='';
     for(let i=0;i<raw.length;i+=16384)str+=String.fromCharCode(...raw.subarray(i,i+16384));
     im.uri='data:'+im.mimeType+';base64,'+btoa(str);delete im.bufferView;delete im.mimeType;
   }
   const json=new TextEncoder().encode(JSON.stringify(j));const padded=(json.length+3)&~3;
   const bin=u.subarray(20+n),result=new Uint8Array(20+padded+bin.length),rv=new DataView(result.buffer);
   result.set(u.subarray(0,12));rv.setUint32(8,result.length,true);rv.setUint32(12,padded,true);rv.setUint32(16,0x4e4f534a,true);
   result.fill(0x20,20,20+padded);result.set(json,20);result.set(bin,20+padded);return result.buffer;
 }
 const fail=e=>{$('status').textContent='Model failed to load';console.error(e);document.body.dataset.ready='false';};
 // Both sources are the identical embedded PNG bytes; local data URLs
 // avoid WebView blob-image fetch issues on efficient/legacy software GPUs.
 const loaded=gltf=>{try{onModel(gltf)}catch(e){fail(e)}};
 new GLTFLoader().parse(lowGPU?dataUriGLB(bytes.buffer):bytes.buffer,'',loaded,e=>{
   if(lowGPU){fail(e);return;}new GLTFLoader().parse(dataUriGLB(bytes.buffer),'',loaded,fail);
 });
 new ResizeObserver(resize).observe(stage);
 renderer.setAnimationLoop(frame);
 document.addEventListener('visibilitychange',()=>{if(document.hidden)renderer.setAnimationLoop(null);else{clock.getDelta();renderer.setAnimationLoop(frame);}});
 // Single frame callback is restored after activity resumes.
 function updateDirt(dt){
 if(actionName!=='dig'||!active){for(const p of dirtParticles)p.mesh.visible=false;return;}
 const phase=active.time/Math.max(.001,clips.get('dig').duration);
 if(lastDigPhase>=0&&phase>=.48&&lastDigPhase<.48){
  for(let i=0;i<dirtParticles.length;i++){const p=dirtParticles[i],angle=i*2.4;p.mesh.position.set(.63,.08,.23);p.v.set(Math.cos(angle)*.24,.35+(i%3)*.08,Math.sin(angle)*.24);p.age=0;p.mesh.visible=true;}
 }
 lastDigPhase=phase;
 if(paused)return;
 for(const p of dirtParticles){if(!p.mesh.visible)continue;p.age+=dt;p.v.y-=1.7*dt;p.mesh.position.addScaledVector(p.v,dt);if(p.age>.55||p.mesh.position.y<.035)p.mesh.visible=false;}
}
function frame(){frameBudget+=clock.getDelta();if(lowGPU&&frameBudget<1/24)return;const dt=Math.min(frameBudget,.12);frameBudget=0;if(paused&&!dirty)return;if(mixer){mixer.update(dt);if(active&&!paused){const percent=Math.round(100*active.time/Math.max(.001,clips.get(actionName).duration));$('pose').value=String(percent);$('pose-value').textContent=percent+'%';}if(auto&&!paused){elapsed+=dt*speeds[speedIndex];if(elapsed>=Math.max(2.8,clips.get(actionName).duration*1.6)){select(actions[(actions.findIndex(a=>a[0]===actionName)+1)%actions.length][0],false);}}}updateDirt(dt);renderer.render(scene,camera);dirty=false;}
 resize();
}catch(e){$('status').textContent='3D unavailable on this device';console.error(e);document.body.dataset.ready='false';}
