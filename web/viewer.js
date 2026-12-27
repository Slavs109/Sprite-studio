import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
const $=i=>document.getElementById(i),stage=$('stage'), canvas=$('view');
let renderer, active=null, mixer=null, clips=[], paused=false, token=0, mode='farmer', theta=0, phi=.12, dist=4, target=new THREE.Vector3(), zoomBase=4, activeAction=null, last=0;
const scene=new THREE.Scene(), camera=new THREE.PerspectiveCamera(44,1,.02,250), group=new THREE.Group();
scene.add(group);
const hemi=new THREE.HemisphereLight(0xfff0d6,0x7d887b,1.85), key=new THREE.DirectionalLight(0xffe1bd,2.1), rim=new THREE.DirectionalLight(0xb2d7ff,.65);
key.position.set(5,7,6);rim.position.set(-5,5,-4);scene.add(hemi,key,rim);
const loader=new GLTFLoader(),cache=new Map();
function cameraUpdate(){camera.position.set(target.x+dist*Math.sin(theta)*Math.cos(phi),target.y+dist*Math.sin(phi),target.z+dist*Math.cos(theta)*Math.cos(phi));camera.lookAt(target);}
function reset(){theta=mode==='fox'?.65:0;phi=.12;dist=zoomBase;if(mode==='environment')envCamera();else cameraUpdate();}
function envCamera(){
 const i=$('views').selectedIndex;
 const positions=[[1.15,3.4,10.1],[4.5,2.25,7.3],[13,2.6,-3.2],[1.15,3.4,10.1]], centers=[[-3.15,2.84,-.45],[6.6,1.6,-8.5],[15,2.35,-10.7],[-3.15,2.84,-.45]];
 target.set(...centers[i]);
 const offset=new THREE.Vector3(...positions[i]).sub(target);
 dist=zoomBase=offset.length();theta=Math.atan2(offset.x,offset.z);phi=Math.asin(offset.y/dist);cameraUpdate();
 scene.background=new THREE.Color(i===3?0x5f6481:(i===2?0xa6b3b9:0x9db6c5));
 scene.fog=new THREE.FogExp2(scene.background,i===2?.025:.006);key.color.setHex(i===3?0xffad72:0xffe1bd);key.intensity=i===3?1.2:2.1;hemi.intensity=i===3?1.2:1.85;
 if(active)for(const c of active.children){c.visible=i===0||i===3?c.name!=='ruins':i===1?c.name!=='ruins':c.name!=='farmhouse';}
}
function resize(){const w=stage.clientWidth,h=stage.clientHeight;if(!w||!h)return;renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();cameraUpdate();}
function zoom(f){dist=THREE.MathUtils.clamp(dist*f,zoomBase*.32,zoomBase*3);cameraUpdate();}
function parse(id){
 if(!cache.has(id)){const str=window.FRONTIER_ASSETS[id];if(!str)return Promise.reject(Error('Missing model '+id));const arr=Uint8Array.from(atob(str),c=>c.charCodeAt(0));cache.set(id,new Promise((ok,bad)=>loader.parse(arr.buffer,'',ok,bad)));}
 return cache.get(id);
}
function selectClip(index){if(!mixer||!clips[index])return; if(activeAction)activeAction.stop();activeAction=mixer.clipAction(clips[index]);activeAction.reset().play();mixer.timeScale=paused?0:1;}
async function show(name){const mine=++token; mode=name; $('status').textContent='Loading model';$('ref-panel').hidden=true;$('reference').textContent='Reference';
 for(const n of ['farmer','fox','environment'])$(n).setAttribute('aria-pressed',String(n===name));
 $('views').hidden=name!=='environment';$('clips').hidden=name==='environment';$('play').disabled=true;
 try{const gs=await Promise.all((name==='environment'?['farmhouse','landscape','woodland','ruins']:[name]).map(parse));if(mine!==token)return;
  if(mixer)mixer.stopAllAction();mixer=null;group.clear();active=new THREE.Group();group.add(active);
  if(name==='environment'){const ids=['farmhouse','landscape','woodland','ruins'];gs.forEach((g,i)=>{g.scene.name=ids[i];active.add(g.scene)});envCamera();}
  else{scene.background=null;scene.fog=null;hemi.intensity=1.85;key.intensity=2.1;key.color.setHex(0xffe1bd);
  const model=gs[0].scene;active.add(model);model.position.set(0,0,0);model.updateMatrixWorld(true);
  const box=new THREE.Box3().setFromObject(model), mid=box.getCenter(new THREE.Vector3()), size=box.getSize(new THREE.Vector3());
  model.position.sub(mid);active.updateMatrixWorld(true);target.set(0,0,0);
  zoomBase=Math.max(size.x,size.y,size.z)*1.9;reset();}
  let meshes=0; active.traverse(o=>{if(o.isMesh){meshes++;o.frustumCulled=false;const mats=Array.isArray(o.material)?o.material:[o.material];for(const m of mats){if(m&&(m.name||'').toLowerCase().includes('leaf')){m.alphaTest=.34;m.transparent=false;m.side=THREE.DoubleSide;m.needsUpdate=true;}}}});
  if(!meshes)throw Error('No mesh instances');
  clips=name==='environment'?[]:gs[0].animations;paused=false;$('clips').replaceChildren();
  if(clips.length){mixer=new THREE.AnimationMixer(gs[0].scene);clips.forEach((c,i)=>{const opt=document.createElement('option');opt.value=i;opt.textContent=c.name.replaceAll('_',' ');$('clips').append(opt);});let preferred=clips.findIndex(c=>/idle/i.test(c.name));$('clips').value=String(Math.max(0,preferred));selectClip(Math.max(0,preferred));}
  $('play').disabled=!clips.length;$('play').textContent=clips.length?'Pause':'Static';$('model-title').textContent={farmer:'Farmer · hybrid face',fox:'Fox · refined mesh',environment:'Environment · refined'}[name];$('detail').textContent=clips.length?clips.length+' actual animation'+(clips.length===1?'':'s'):'Four real environment modules';
  stage.dataset.ready=name;$('status').textContent='Ready: '+name;$('ref-image').src='reference-'+name+'.png';resize();
 }catch(e){if(mine===token){$('status').textContent='Model failed';console.error(e);}}
}
for(const n of ['farmer','fox','environment'])$(n).addEventListener('click',()=>show(n));
$('views').onchange=()=>envCamera();$('clips').onchange=()=>selectClip(Number($('clips').value));
$('play').onclick=()=>{if(!mixer)return;paused=!paused;mixer.timeScale=paused?0:1;$('play').textContent=paused?'Resume':'Pause';};
$('reset').onclick=reset;$('plus').onclick=()=>zoom(.81);$('minus').onclick=()=>zoom(1.23);
$('reference').onclick=()=>{const panel=$('ref-panel');panel.hidden=!panel.hidden;$('reference').textContent=panel.hidden?'Reference':'Hide ref';};
const pointers=new Map();let oldPinch=0;function pinch(){let [a,b]=pointers.values();return a&&b?Math.hypot(a.x-b.x,a.y-b.y):0;}
canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});oldPinch=pinch();};
canvas.onpointermove=e=>{let a=pointers.get(e.pointerId);if(!a)return;pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});if(pointers.size===2){let p=pinch();if(oldPinch&&p)zoom(oldPinch/p);oldPinch=p;}else if(pointers.size===1){theta-=(e.clientX-a.x)*.012;phi=THREE.MathUtils.clamp(phi+(e.clientY-a.y)*.009,-.4,1.15);cameraUpdate();}};
canvas.onpointerup=canvas.onpointercancel=canvas.onlostpointercapture=e=>{pointers.delete(e.pointerId);oldPinch=pinch();};canvas.addEventListener('wheel',e=>{e.preventDefault();zoom(Math.exp(e.deltaY*.001));},{passive:false});
try{renderer=new THREE.WebGLRenderer({canvas,antialias:false,alpha:true});renderer.setPixelRatio(Math.min(devicePixelRatio,1.2));renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.NeutralToneMapping;renderer.toneMappingExposure=.9;window.addEventListener('resize',resize);show('farmer');function loop(t){requestAnimationFrame(loop);if(t-last<41)return;const delta=Math.min((t-last)/1000,.1);last=t;if(mixer)mixer.update(delta);renderer.render(scene,camera);}requestAnimationFrame(loop);}catch(e){$('status').textContent='3D renderer unavailable';console.error(e);}