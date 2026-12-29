// Modular character runtime: equipment, masking, dyes, morphs, springs, IK, layered animation, weathering.
// Data driven: every item comes from catalog.json, so new gear needs no change here.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { VRMSpringBoneManager, VRMSpringBoneJoint, VRMSpringBoneCollider, VRMSpringBoneColliderShapeCapsule } from 'three-vrm-springbone';

const V = (a) => new THREE.Vector3().fromArray(a);
const UPPER = /^(spine_upper|chest|neck|head|jaw|eye|clavicle|upper_arm|forearm|hand|thumb|index|middle|ring|pinky)/;
const WEAPON_SLOTS = ['main_hand', 'off_hand'];

const PROPS = {
  eat: { file: 'bread', bone: 'hand_socket_r', s: .75, p: [0, .03, .02], r: [0, 1.57, 0] }, drink: { file: 'mug', bone: 'hand_socket_r', s: .85, p: [0, 0, .035], r: [0, 1.57, 0] },
  carry_idle: { file: 'crate', bone: 'chest', s: 1.55, p: [0, -.10, .325], r: [0, 0, 0] }, sit_idle: { file: 'bench', s: 1.62, p: [0, 0, -.62], r: [0, 0, 0] },
};
PROPS.carry_walk = PROPS.carry_idle; PROPS.sit_down = PROPS.sit_up = PROPS.sit_idle;

/** Weather and wear, computed in the shader from the rest position, so it needs no extra textures. */
export const CONDITIONS = ['dirty', 'muddy', 'wet', 'worn', 'rusted', 'damaged', 'burned', 'bloodstained', 'snow', 'frost', 'enchanted'];
const shared = { uTime: { value: 0 }, uGlow: { value: new THREE.Color('#ff6a1e') } };
CONDITIONS.forEach(c => { shared['c_' + c] = { value: 0 }; });
function weather(mat, kind) {
  mat.onBeforeCompile = s => {
    Object.assign(s.uniforms, shared, { uSkin: { value: kind === 'skin' ? 1 : 0 } });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vRest;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvRest = position;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vRest; uniform float uTime, uSkin; uniform vec3 uGlow; uniform float ${CONDITIONS.map(c => 'c_' + c).join(', ')};
float h3(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fb(vec3 p){return n3(p)*.55+n3(p*2.3)*.28+n3(p*5.1)*.17;}`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
{ float a=fb(vRest*11.+3.), b=fb(vRest*26.), k; float metal=step(.5,metalnessFactor); vec3 wn=inverseTransformDirection(normal,viewMatrix);
 k=c_worn*(1.-uSkin)*smoothstep(.50,.72,b); diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*1.5+.05,k*.6); roughnessFactor=mix(roughnessFactor,.85,k*.5);
 k=c_dirty*smoothstep(.34,.66,a)*.80; diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.075,.055,.038),k); roughnessFactor=mix(roughnessFactor,.95,k); metalnessFactor*=1.-k*.7;
 k=c_rusted*metal*smoothstep(.36,.58,b+.12*a); diffuseColor.rgb=mix(diffuseColor.rgb,mix(vec3(.20,.065,.022),vec3(.36,.15,.05),a),k); roughnessFactor=mix(roughnessFactor,.95,k); metalnessFactor*=1.-k*.85;
 k=c_damaged*(1.-uSkin)*(1.-smoothstep(.0,.055,abs(fb(vRest*17.+9.)-.5)-.004)); diffuseColor.rgb*=1.-k*.85; roughnessFactor=mix(roughnessFactor,1.,k);
 k=c_burned*smoothstep(.30,.62,a); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.012,.010,.010),k*.94); roughnessFactor=mix(roughnessFactor,1.,k); totalEmissiveRadiance+=vec3(1.,.22,.03)*c_burned*smoothstep(.05,.0,abs(a-.44))*(.35+.35*sin(uTime*2.+b*20.));
 k=c_muddy*smoothstep(.02,.35,.62-vRest.y*1.15+(a-.5)*1.1); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.105,.068,.040)*(.6+.8*b),k); roughnessFactor=mix(roughnessFactor,.72,k); metalnessFactor*=1.-k;
 k=c_bloodstained*smoothstep(.56,.62,fb(vRest*7.+21.)+.10*(b-.5)); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.13,.006,.006),k*.9); roughnessFactor=mix(roughnessFactor,.28,k); metalnessFactor*=1.-k;
 k=c_wet; diffuseColor.rgb*=1.-.42*k*(1.-metal); roughnessFactor=mix(roughnessFactor,.10+.18*b,k*.85);
 k=c_frost*smoothstep(.38,.68,b+.25*wn.y); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.62,.78,.90),k*.75); roughnessFactor=mix(roughnessFactor,.35,k); metalnessFactor*=1.-k*.6;
 k=c_snow*smoothstep(.42,.78,wn.y+(a-.5)*.7); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.86,.90,.96),k); roughnessFactor=mix(roughnessFactor,.85,k); metalnessFactor*=1.-k;
 k=c_enchanted*(1.-uSkin)*smoothstep(.045,.0,abs(fb(vRest*9.+vec3(0,-uTime*.12,0))-.5)); totalEmissiveRadiance+=uGlow*k*(1.2+.6*sin(uTime*2.5+vRest.y*9.)); }`);
  };
  mat.customProgramCacheKey = () => 'weather-' + kind;
}

export class Character extends THREE.EventDispatcher {
  constructor(root = './') {
    super();
    this.root = root; this.group = new THREE.Group(); this.loader = new GLTFLoader();
    this.items = {}; this.pending = {}; this.lod = 0; this.time = 0; this.speed = 1; this.paused = false;
    this.opts = { springs: true, footIK: true, handIK: true, lookAt: true, blink: true };
    this.state = { equip: {}, colors: {}, marks: [], morphs: {}, expression: 'neutral', exprWeight: 1, skin: '#ffffff', hair: '#a34a22', eyes: '#1fd6b8', conditions: {}, scale: { height: 1, head: 1, hands: 1, feet: 1 }, sheathed: false };
    this.ground = () => 0; this.lookTarget = null; this.vis = {}; this.fade = { from: null, t: 1 };
  }
  async fetchGLB(file, note) {
    const r = await fetch(this.root + file); if (!r.ok) throw Error(`${file}: HTTP ${r.status}`);
    const parts = []; let got = 0;
    for (const rd = r.body.getReader(); ;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); got += value.length; note?.(got); }
    return this.loader.parseAsync(await new Blob(parts).arrayBuffer(), '');
  }
  async init(note) {
    this.cat = await (await fetch(this.root + 'catalog.json')).json();
    const g = await this.fetchGLB(this.lod ? 'warrior_base_lod1.glb' : 'warrior_base.glb', note);
    this.base = g.scene; this.group.add(g.scene); this.bones = {}; this.rest = {}; this.bodyMeshes = [];
    g.scene.traverse(o => {
      if (o.isBone) { this.bones[o.name] = o; this.rest[o.name] = { p: o.position.clone(), q: o.quaternion.clone() }; }
      // glTF meshes with several materials arrive as a group; keep the region on every piece
      if (o.isMesh) { const h = o.userData.region ? o : o.parent; o.userData = { ...h.userData, ...o.userData, part: h.name }; this.prep(o); this.bodyMeshes.push(o); }
    });
    // nodes without skin weights import as plain objects
    g.scene.traverse(o => { if (!o.isMesh && this.cat && !this.bones[o.name] && /socket|root|pelvis|_0\d|clavicle|twist|head|neck/.test(o.name)) { this.bones[o.name] = o; this.rest[o.name] = { p: o.position.clone(), q: o.quaternion.clone() }; } });
    this.mixer = new THREE.AnimationMixer(g.scene); this.clips = Object.fromEntries(g.animations.map(c => [c.name, c])); this.partClips = {};
    this.buildSprings(); this.rebindTones();
    this.mixer.addEventListener('finished', e => { if (e.action === this.action) this.dispatchEvent({ type: 'finished', clip: this.clipName }); });
    return this;
  }
  prep(o) {
    o.castShadow = o.receiveShadow = true; o.frustumCulled = false;
    if (o.material.transparent) { o.castShadow = false; o.renderOrder = 2; o.material.depthWrite = false; o.material.polygonOffset = true; o.material.polygonOffsetFactor = -2; }
    const n = o.material.name; if (!/iris|eyewhite|gem|teeth|tongue/.test(n)) weather(o.material, /skin|mark|lash/.test(n) ? 'skin' : 'gear');
    if (o.material.normalMap) o.material.normalScale.setScalar(1);
  }
  // ---- equipment -------------------------------------------------------------------------------
  async equip(slot, id) {
    const want = id || null; this.state.equip[slot] = want || undefined; if (!want) delete this.state.equip[slot];
    const ticket = this.pending[slot] = (this.pending[slot] || 0) + 1;
    if (!want) { this.drop(slot); this.refresh(); return; }
    const def = this.cat.items[id]; if (!def) throw Error('Unknown item ' + id);
    const g = await this.fetchGLB(this.lod ? def.lod1 : def.file);
    if (ticket !== this.pending[slot]) return;
    this.drop(slot); const meshes = []; const weapon = WEAPON_SLOTS.includes(slot);
    g.scene.updateMatrixWorld(true); g.scene.traverse(o => { if (o.isMesh) meshes.push(o); });
    const holder = new THREE.Group(); holder.name = id;
    for (const m of meshes) {
      const h = m.userData.region ? m : m.parent; m.userData = { ...h.userData, ...m.userData }; this.prep(m);
      if (m.isSkinnedMesh) { // rebind to the live skeleton: same joint names, the item's own inverse binds
        const sk = m.skeleton; m.bind(new THREE.Skeleton(sk.bones.map(b => this.bones[b.name]), sk.boneInverses), new THREE.Matrix4());
      }
      holder.add(m);
    }
    this.items[slot] = { def, meshes, holder, weapon };
    if (!weapon) this.base.add(holder);
    this.refresh(); this.dispatchEvent({ type: 'equipped', slot, id });
  }
  drop(slot) {
    const it = this.items[slot]; if (!it) return; it.holder.removeFromParent();
    for (const m of it.meshes) { m.geometry.dispose(); if (m.isSkinnedMesh) m.skeleton.dispose(); for (const v of Object.values(m.material)) v?.isTexture && v.dispose(); m.material.dispose(); }
    delete this.items[slot];
  }
  /** masks, sockets, dyes and morphs after any change; animation keeps playing */
  refresh() {
    const L = Object.values(this.items), hide = (r, layer) => L.some(i => i.def.layer > layer && i.def.covers.includes(r));
    const hat = L.some(i => i.def.hat), plate = !!this.items.legs_over;
    for (const i of L) for (const m of i.meshes) m.visible = !(hide(m.userData.region, i.def.layer)) && this.vis[i.def.slot] !== false;
    for (const m of this.bodyMeshes) { const r = m.userData.region; m.visible = m.userData.mark ? this.state.marks.includes(m.userData.mark) : !hide(r, -1); }
    this.setMorph('fit_hat', hat ? 1 : 0); this.setMorph('fit_armor', plate ? 1 : 0);
    for (const s of WEAPON_SLOTS) { const i = this.items[s]; if (i) this.mount(s); }
    this.applyMorphs(); this.rebindTones();
  }
  mount(slot) { const i = this.items[slot]; const b = this.bones[this.state.sheathed && i.def.sheath ? i.def.sheath : i.def.socket]; b.add(i.holder); }
  sheathe(v) { this.state.sheathed = v; for (const s of WEAPON_SLOTS) if (this.items[s]) this.mount(s); }
  rebindTones() {
    const all = [...(this.bodyMeshes || []), ...Object.values(this.items).flatMap(i => i.meshes)];
    for (const m of all) {
      const n = m.material.name, id = n.split('__')[0], ch = n.match(/__dye(.)$/)?.[1];
      if (n === 'skin') m.material.color.set(this.state.skin);
      else if (n === 'iris') { m.material.color.set(this.state.eyes); m.material.emissive.set(this.state.eyes).multiplyScalar(.22); }
      else if (ch === 'H') m.material.color.set(this.state.hair);
      else if (ch) m.material.color.set(this.state.colors[id]?.[ch] || this.cat.items[id].dyes[ch]);
      else if (n.endsWith('__gem')) { const c = this.state.colors[id]?.G || '#ff6a1e'; m.material.color.set(c); m.material.emissive.set(c); m.material.emissiveIntensity = 1.4; }
    }
  }
  setColor(id, ch, hex) { (this.state.colors[id] ||= {})[ch] = hex; this.rebindTones(); }
  setMorph(name, v) { for (const m of this.meshes()) { const i = m.morphTargetDictionary?.[name]; if (i !== undefined) m.morphTargetInfluences[i] = v; } }
  *meshes() { yield* this.bodyMeshes; for (const i of Object.values(this.items)) yield* i.meshes; }
  applyMorphs() {
    for (const k of [...this.cat.morphs.body, ...this.cat.morphs.face]) this.setMorph(k[0], this.state.morphs[k[0]] || 0);
    for (const [k] of this.cat.expressions) if (k !== 'neutral') this.setMorph(k, k === this.state.expression ? this.state.exprWeight : 0);
    const s = this.state.scale; this.group.scale.setScalar(s.height); this.bones.head.scale.setScalar(s.head);
    for (const x of 'lr') { this.bones['hand_' + x].scale.setScalar(s.hands); this.bones['foot_' + x].scale.setScalar(s.feet); }
  }
  setCondition(name, v) { this.state.conditions[name] = v; shared['c_' + name].value = v; }
  setGlow(hex) { shared.uGlow.value.set(hex); }
  // ---- animation -------------------------------------------------------------------------------
  part(name, which) {
    const k = name + which; if (this.partClips[k]) return this.partClips[k]; const c = this.clips[name].clone();
    c.tracks = c.tracks.filter(t => UPPER.test(t.name) === (which === '-upper')); c.name = k; return this.partClips[k] = c;
  }
  play(name, { fade = .22, upper = null } = {}) {
    if (!this.clips[name]) return; const d = this.cat.clips[name];
    const start = (clip, loop) => { const a = this.mixer.clipAction(clip); a.reset(); a.setLoop(loop ? THREE.LoopRepeat : THREE.LoopOnce); a.clampWhenFinished = true; a.enabled = true; a.setEffectiveWeight(1); a.fadeIn(fade); a.play(); return a; };
    for (const a of [this.action, this.upperAction]) if (a) a.fadeOut(fade);
    const same = this.action && this.clipName === name;
    if (same) { this.action.stop(); }
    // living clips free the hands: weapons go to the back, then return for the next fight
    const act = this.cat.clips[upper || name], stow = act.group === 'interaction' && !/gather|sit|sleep|lie/.test(upper || name); if (stow && !this.state.sheathed) { this.sheathe(true); this.autoStow = true; } else if (!stow && this.autoStow) { this.sheathe(false); this.autoStow = false; }
    if (name === 'draw_weapon') this.sheathe(true); if (name === 'sheathe_weapon') this.sheathe(false);
    this.prop(PROPS[upper || name] || PROPS[name]);
    this.clipName = name; this.upperName = upper; this.fired = 0; this.lastT = 0;
    if (upper) { this.action = start(this.part(name, '-lower'), d.loop); this.upperAction = start(this.part(upper, '-upper'), this.cat.clips[upper].loop || true); }
    else { this.action = start(this.clips[name], d.loop); this.upperAction = null; }
  }
  /** hand and scene props for the living clips */
  async prop(p) {
    if (this.propNode) { this.propNode.removeFromParent(); this.propNode = null; } this.propId = p?.file; if (!p) return;
    const g = this.propCache ||= {}; const n = (g[p.file] ||= await this.fetchGLB(`props/${p.file}.glb`).then(x => x.scene).catch(() => null)); if (!n || this.propId !== p.file) return;
    const h = this.propNode = new THREE.Group(); h.add(n); n.traverse(o => { if (o.isMesh) o.castShadow = o.receiveShadow = true; }); h.scale.setScalar(p.s); h.position.fromArray(p.p); h.rotation.set(...p.r); (p.bone ? this.bones[p.bone] : this.group).add(h);
  }
  seek(t) { for (const a of [this.action, this.upperAction]) if (a) a.time = Math.min(t, a.getClip().duration); this.lastT = t; }
  get duration() { return this.action?.getClip().duration || 1; }
  // ---- springs ---------------------------------------------------------------------------------
  buildSprings() {
    const mk = (d) => { const c = new VRMSpringBoneCollider(new VRMSpringBoneColliderShapeCapsule({ radius: d.r, offset: V(d.a), tail: V(d.b) })); this.bones[d.bone].add(c); return c; };
    const G = {}; for (const [k, l] of Object.entries(this.cat.colliders)) G[k] = { name: k, colliders: l.map(mk) };
    this.springs = new VRMSpringBoneManager(); this.springBones = new Set();
    for (const s of this.cat.springs) {
      const ch = s.chain.map(n => this.bones[n]); const end = new THREE.Object3D(); end.position.fromArray(s.tail); ch.at(-1).add(end); ch.push(end);
      for (let i = 0; i < ch.length - 1; i++) { this.springBones.add(ch[i].name); this.springs.addJoint(new VRMSpringBoneJoint(ch[i], ch[i + 1], { stiffness: s.stiffness, dragForce: s.drag, gravityPower: s.gravity, gravityDir: new THREE.Vector3(0, -1, 0), hitRadius: s.radius }, s.colliders.map(k => G[k]))); }
    }
    this.group.updateMatrixWorld(true); this.springs.setInitState();
  }
  kick(dir, power = 1) { this.impulse = { v: dir.clone().multiplyScalar(power), t: 0 }; }
  // ---- frame -----------------------------------------------------------------------------------
  update(dt) {
    const step = this.paused ? 0 : dt * this.speed; this.time += dt; shared.uTime.value = this.time;
    this.mixer.update(step); this.events(); const B = this.bones;
    this.gripPose();
    if (this.impulse) { const i = this.impulse; i.t += dt; const k = Math.exp(-i.t * 7) * Math.sin(i.t * 16) * .35; B.chest.rotateX(-k * i.v.z); B.chest.rotateZ(k * i.v.x); B.spine_upper.rotateX(-k * .6 * i.v.z); B.head.rotateX(k * .8 * i.v.z); if (i.t > .9) this.impulse = null; }
    this.face(dt); this.group.updateMatrixWorld(true);
    if (this.opts.lookAt && this.lookTarget) this.look(dt); else this.lookQ?.identity();
    if (this.opts.footIK) this.feet(dt);
    if (this.opts.handIK) this.offhandIK();
    if (this.opts.springs && dt > 0) { this.springs.update(Math.min(dt, 1 / 30)); }
    else if (!this.opts.springs) for (const n of this.springBones) B[n].quaternion.copy(this.rest[n].q);
  }
  events() {
    const ev = this.cat.clips[this.clipName]?.events; if (!this.action) return; const t = this.action.time / this.duration;
    if (t < this.lastT) this.fired = 0;
    while (ev && this.fired < ev.length && t >= ev[this.fired][0]) { const e = ev[this.fired++][1]; if (e === 'attach_hand') this.sheathe(false); if (e === 'attach_back') this.sheathe(true); this.dispatchEvent({ type: 'event', name: e }); }
    this.lastT = t;
  }
  gripPose() {
    const held = s => this.items[s] && !(this.state.sheathed && this.items[s].def.sheath); const w = { r: held('main_hand'), l: held('off_hand') || (held('main_hand') && this.items.main_hand.def.prop === 'staff' && this.opts.handIK && this.twoHand()) };
    this.gw ||= { l: 0, r: 0 };
    for (const s of 'lr') { this.gw[s] += ((w[s] ? 1 : 0) - this.gw[s]) * .25; if (this.gw[s] < .01) continue; for (const f of ['thumb', 'index', 'middle', 'ring', 'pinky']) for (const k of [1, 2, 3]) { const n = `${f}_0${k}_${s}`; this.bones[n].quaternion.slerp(_q.fromArray(this.cat.grip[n]), this.gw[s]); } }
  }
  twoHand() { return ['combat_idle', 'attack_two_hand', 'attack_spin', 'gather'].includes(this.clipName) && !this.items.off_hand; }
  face(dt) {
    this.blinkT = (this.blinkT ?? 2) - dt; let b = 0; if (this.opts.blink) { if (this.blinkT < 0) { const k = -this.blinkT / .17; b = k < 1 ? Math.sin(k * Math.PI) : 0; if (k >= 1) this.blinkT = 1.6 + Math.random() * 3.6; } }
    const sleep = /sleep|lie_down|death|knockdown/.test(this.clipName || '') && this.lastT > (this.clipName === 'sleep' ? 0 : .7) ? 1 : 0; b = Math.max(b, sleep); this.setMorph('blink_l', b); this.setMorph('blink_r', b);
    const talk = this.clipName === 'talk' || this.upperName === 'talk' || this.opts.talk, t = this.time; const v = talk ? [Math.max(0, Math.sin(t * 13)) * .7 * (.5 + .5 * Math.sin(t * 3.1)), Math.max(0, Math.sin(t * 9 + 1.7)) * .55, Math.max(0, Math.sin(t * 11 + 4)) * .5] : [0, 0, 0];
    ['vis_aa', 'vis_oo', 'vis_ee'].forEach((k, i) => this.setMorph(k, v[i]));
  }
  look(dt) {
    const h = this.bones.head, p = h.getWorldPosition(_a); p.y += .08; _b.copy(this.lookTarget).sub(p); h.parent.getWorldQuaternion(_q); const inv = _q.clone().invert(); _b.applyQuaternion(inv);
    const yaw = THREE.MathUtils.clamp(Math.atan2(_b.x, _b.z), -1.0, 1.0), pit = THREE.MathUtils.clamp(-Math.atan2(_b.y, Math.hypot(_b.x, _b.z)), -.45, .45), back = _b.z < -.15 ? 0 : 1;
    const ok = !/roll|death|knock|lie|sleep|crawl|recover/.test(this.clipName || ''); this.lookQ ||= new THREE.Quaternion();
    this.lookQ.slerp(ok && back ? _r.setFromEuler(_e.set(pit * .55, yaw * .55, 0, 'YXZ')) : _r.identity(), 1 - Math.exp(-dt * 6)); h.quaternion.premultiply(this.lookQ); h.updateMatrixWorld(true);
    if (ok && back) for (const s of 'lr') { const e = this.bones['eye_' + s]; e.quaternion.setFromEuler(_e.set(THREE.MathUtils.clamp(pit * .4, -.18, .18), THREE.MathUtils.clamp(yaw * .40, -.26, .26), 0, 'YXZ')); }
  }
  /** plant the feet on uneven ground: drop the pelvis to the lower foot, then solve each leg */
  feet(dt) {
    if (!this.uneven || /roll|death|knock|lie|sleep|crawl|recover|climb|sit|jump/.test(this.clipName || '')) return; const B = this.bones, h = {}; let low = 9;
    for (const s of 'lr') { const p = B['foot_' + s].getWorldPosition(new THREE.Vector3()); h[s] = { p, g: this.ground(p.x, p.z), gf: this.ground(p.x, p.z + .12) }; low = Math.min(low, h[s].g); }
    this.pel = THREE.MathUtils.lerp(this.pel ?? 0, low, 1 - Math.exp(-dt * 14)); B.pelvis.position.y += this.pel / this.state.scale.height; B.pelvis.updateMatrixWorld(true);
    for (const s of 'lr') { const t = h[s].p.clone(); t.y += h[s].g; const q = B['foot_' + s].getWorldQuaternion(new THREE.Quaternion()); this.solve('thigh_' + s, 'shin_' + s, 'foot_' + s, t); const sl = Math.atan2(h[s].g - h[s].gf, .12); q.premultiply(_r.setFromAxisAngle(_a.set(1, 0, 0), sl)); this.setWorldQ(B['foot_' + s], q); B['foot_' + s].updateMatrixWorld(true); }
  }
  offhandIK() {
    const it = this.items.main_hand; if (!it || it.def.prop !== 'staff' || this.state.sheathed || !this.twoHand()) return;
    const t = it.holder.localToWorld(_c.set(0, -.20, 0)); const ls = this.bones.hand_socket_l, hd = this.bones.hand_l; const off = ls.getWorldPosition(new THREE.Vector3()).sub(hd.getWorldPosition(new THREE.Vector3())); this.solve('upper_arm_l', 'forearm_l', 'hand_l', t.clone().sub(off));
  }
  setWorldQ(o, q) { o.parent.getWorldQuaternion(_r); o.quaternion.copy(_r.invert().multiply(q)); }
  /** analytic two-bone IK that keeps the animated bend direction */
  solve(a, b, c, target) {
    const A = this.bones[a], M = this.bones[b], E = this.bones[c], pa = A.getWorldPosition(new THREE.Vector3()), pm = M.getWorldPosition(new THREE.Vector3()), pe = E.getWorldPosition(new THREE.Vector3());
    const l1 = pa.distanceTo(pm), l2 = pm.distanceTo(pe), d = THREE.MathUtils.clamp(pa.distanceTo(target), Math.abs(l1 - l2) + .001, (l1 + l2) * .999), n = target.clone().sub(pa).normalize();
    const pole = pm.clone().sub(pa); pole.addScaledVector(n, -pole.dot(n)); if (pole.lengthSq() < 1e-8) pole.set(0, 0, 1); pole.normalize(); const x = (l1 * l1 - l2 * l2 + d * d) / (2 * d), y = Math.sqrt(Math.max(0, l1 * l1 - x * x)); const nm = pa.clone().addScaledVector(n, x).addScaledVector(pole, y), ne = pa.clone().addScaledVector(n, d);
    const turn = (o, f, t) => { const q = o.getWorldQuaternion(new THREE.Quaternion()); q.premultiply(new THREE.Quaternion().setFromUnitVectors(f.normalize(), t.normalize())); this.setWorldQ(o, q); o.updateMatrixWorld(true); };
    turn(A, pm.clone().sub(pa), nm.clone().sub(pa)); M.getWorldPosition(pm); E.getWorldPosition(pe); turn(M, pe.clone().sub(pm), ne.sub(pm));
  }
  // ---- presets ---------------------------------------------------------------------------------
  toJSON() { const { equip, colors, marks, morphs, expression, exprWeight, skin, hair, eyes, conditions, scale } = this.state; return structuredClone({ format: 'dark-chibi-character', version: 1, skeleton: this.cat.skeleton, equip, colors, marks, morphs, expression, exprWeight, skin, hair, eyes, conditions, scale }); }
  /** returns the slots an outfit had to give up, so the editor can say why */
  check(equip) { const out = []; for (const r of this.cat.rules) { const id = equip[r.if_slot]; if (id && (r.item === id || (r.is_prop && this.cat.items[id].prop === r.is_prop)) && equip[r.then_clear]) { delete equip[r.then_clear]; out.push(r); } } return out; }
  async load(p) {
    const ids = this.cat.items, eq = Object.fromEntries(Object.entries(p.equip || {}).filter(([s, i]) => ids[i]?.slot === s)); this.check(eq); eq.under = 'briefs';
    Object.assign(this.state, { colors: {}, marks: [], morphs: {}, expression: 'neutral', exprWeight: 1, scale: { height: 1, head: 1, hands: 1, feet: 1 } }, structuredClone({ colors: p.colors || {}, marks: p.marks || [], morphs: p.morphs || {}, expression: p.expression || 'neutral', exprWeight: p.exprWeight ?? 1, skin: p.skin || '#ffffff', hair: p.hair || '#a34a22', eyes: p.eyes || '#1fd6b8', scale: { height: 1, head: 1, hands: 1, feet: 1, ...p.scale } }));
    for (const c of CONDITIONS) this.setCondition(c, p.conditions?.[c] || 0);
    const slots = new Set([...Object.keys(this.items), ...Object.keys(eq)]); await Promise.all([...slots].filter(s => this.items[s]?.def.id !== eq[s] || this.state.equip[s] !== eq[s]).map(s => this.equip(s, eq[s]))); this.refresh();
  }
  async setLOD(l) { if (l === this.lod) return; this.lod = l; await Promise.all(Object.entries(this.state.equip).map(([s, i]) => this.equip(s, i))); }
}
const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _c = new THREE.Vector3(), _q = new THREE.Quaternion(), _r = new THREE.Quaternion(), _e = new THREE.Euler();

/** Seeded generator: the same seed and catalogue always give the same character. */
export function generate(cat, seed) {
  let h = 2166136261; for (const c of String(seed)) h = Math.imul(h ^ c.charCodeAt(0), 16777619); const R = () => { h = h + 0x6D2B79F5 | 0; let t = Math.imul(h ^ h >>> 15, 1 | h); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const pick = a => a[Math.floor(R() * a.length)], cl = Object.entries(cat.classes); let w = R() * cl.reduce((s, [, c]) => s + c.weight, 0), name = cl[0][0]; for (const [n, c] of cl) { if ((w -= c.weight) <= 0) { name = n; break; } }
  const c = cat.classes[name], equip = { brows: 'brows' }; for (const [slot, l] of Object.entries(c)) if (slot !== 'weight') { const v = pick(l); if (v) equip[slot] = v; }
  equip.hair = pick(['hair_bob', 'hair_swept', 'hair_tied']); const b = pick([null, null, 'beard_goatee', 'beard_full', 'beard_braided']); if (b) equip.beard = b;
  const fac = pick(Object.keys(cat.factions)), F = cat.factions[fac], P = cat.palettes, age = R() < .25 ? .4 + R() * .6 : R() * .15, colors = {};
  for (const id of Object.values(equip)) for (const ch of Object.keys(cat.items[id].dyes)) { const it = cat.items[id]; if (ch === 'H') continue; if (ch === 'M' || it.slot === 'main_hand' && ch === 'A') { if (R() < .3) (colors[id] ||= {})[ch] = pick(P.metal); } else if (ch === 'B') (colors[id] ||= {})[ch] = F.accent; else if (/tunic|shirt|trousers|hauberk|hood|scarf|cape/.test(id)) { if (R() < .75) (colors[id] ||= {})[ch] = R() < .5 ? F.cloth : pick(P.cloth); } else if (R() < .6) (colors[id] ||= {})[ch] = pick(P.leather); }
  const m = {}, r2 = v => +(R() * v).toFixed(2); const build = R(); if (build < .35) m.body_muscular = r2(1); else if (build < .6) m.body_heavy = r2(1); else if (build < .8) m.body_slim = r2(.9); for (const [k] of cat.morphs.face) if (k !== 'face_age' && R() < .4) m[k] = r2(.85); if (m.face_jaw_wide) delete m.face_jaw_narrow; if (R() < .93) delete m.face_ears_pointed; m.face_age = +age.toFixed(2);
  const cond = {}; if (R() < .6) cond[pick(['dirty', 'worn', 'muddy', 'rusted'])] = +(.25 + R() * .5).toFixed(2);
  return { seed: String(seed), class: name, faction: fac, equip, colors, marks: cat.marks.map(k => k[0]).filter(() => R() < .28), morphs: m, skin: pick(P.skin.slice(0, 6)), hair: age > .55 && R() < .7 ? pick(['#8d8f93', '#d9d6cf']) : pick(P.hair), eyes: pick(P.eyes), expression: pick(['neutral', 'exp_happy', 'exp_angry', 'neutral']), exprWeight: .4, conditions: cond, scale: { height: +(.93 + R() * .14).toFixed(3), head: +(.96 + R() * .08).toFixed(3), hands: 1, feet: 1 } };
}
