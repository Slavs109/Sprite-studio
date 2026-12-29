// Review stage: studio and dark-fantasy sets, lights, camera presets, weapon trails and particle effects.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
// The page may not fetch blob: URLs, so GLTFLoader must decode textures through <img>.
window.createImageBitmap = undefined;

const dot = (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d'), g = x.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, '#fff'); g.addColorStop(.35, '#fff9'); g.addColorStop(1, '#fff0'); x.fillStyle = g; x.fillRect(0, 0, 64, 64); return new THREE.CanvasTexture(c); })();
export const FX = { none: 'No effect', fire: 'Fire', ice: 'Ice', lightning: 'Lightning', poison: 'Poison', heal: 'Healing', arcane: 'Arcane aura' };
const FXDEF = { fire: ['#ff7a1e', '#ffd27a', 1.0, .9], ice: ['#8fd4ff', '#ffffff', -.25, .8], lightning: ['#9fb8ff', '#ffffff', .2, 1.6], poison: ['#7bd43a', '#2f6a1a', .35, .7], heal: ['#7dffb0', '#fff6c8', .55, .8], arcane: ['#b06bff', '#4fd8ff', .4, 1] };

export class Stage {
  constructor(canvas) {
    const r = this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
    r.toneMapping = THREE.NeutralToneMapping; r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap; r.info.autoReset = true;
    this.canvas = canvas; this.scene = new THREE.Scene(); this.camera = new THREE.PerspectiveCamera(30, 1, .05, 60);
    this.controls = new OrbitControls(this.camera, canvas); Object.assign(this.controls, { enableDamping: true, dampingFactor: .08, minDistance: .7, maxDistance: 9, autoRotateSpeed: 1.4 }); this.controls.target.set(0, .74, 0);
    this.scene.environment = new THREE.PMREMGenerator(r).fromScene(new RoomEnvironment(), .04).texture;
    const L = (c, i) => { const l = new THREE.DirectionalLight(c, i); this.scene.add(l, l.target); l.target.position.set(0, .7, 0); return l; };
    this.key = L('#ffe2bd', 3); this.rim = L('#ff9a5a', 2.4); this.fill = L('#8fb4e8', .7);
    this.key.castShadow = true; this.key.shadow.mapSize.set(1024, 1024); this.key.shadow.bias = -.0004; this.key.shadow.normalBias = .012; this.key.shadow.radius = 4; Object.assign(this.key.shadow.camera, { left: -1.5, right: 1.5, top: 2, bottom: -1, near: .5, far: 9 });
    this.light = { bright: 1, warm: .5, angle: 35, rim: 1 };
    this.floor = new THREE.Mesh(new THREE.CircleGeometry(14, 64), new THREE.MeshStandardMaterial({ color: '#4c4a4e', roughness: .95 })); this.floor.rotation.x = -Math.PI / 2; this.floor.receiveShadow = true; this.scene.add(this.floor);
    this.set = new THREE.Group(); this.scene.add(this.set); this.buildCrypt(); this.buildFX(); this.setEnv('dark'); this.view('three');
    new ResizeObserver(() => this.resize()).observe(canvas); this.resize();
  }
  resize() { const w = this.canvas.clientWidth, h = this.canvas.clientHeight; if (!w || !h) return; this.renderer.setPixelRatio(Math.min(devicePixelRatio, this.maxDpr || 2)); this.renderer.setSize(w, h, false); this.camera.aspect = w / h; this.camera.fov = w / h < .75 ? 36 : 30; this.camera.updateProjectionMatrix(); }
  view(name) {
    const a = { front: 0, three: 32, left: 90, right: -90, rear: 180, face: 14 }[name], face = name === 'face', d = (face ? 2.0 : 3.5) * (this.camera.aspect < 1.2 && !face ? 1.06 : 1), t = this.controls.target.set(0, face ? 1.08 : this.camera.aspect < 1.2 ? .77 : .74, 0);
    this.camera.position.set(Math.sin(a * Math.PI / 180) * d, t.y + (face ? .04 : .28), Math.cos(a * Math.PI / 180) * d); this.controls.update();
  }
  /** ruined floor slabs, pillars and braziers built from code; the character is the only loaded asset */
  buildCrypt() {
    const rs = (() => { let s = 7; return () => (s = (s * 16807) % 2147483647) / 2147483647; })(), stone = new THREE.MeshStandardMaterial({ color: '#33363f', roughness: .92, flatShading: true }), dark = new THREE.MeshStandardMaterial({ color: '#24262d', roughness: .95, flatShading: true });
    const jit = (g, k) => { const p = g.attributes.position; const seen = {}; for (let i = 0; i < p.count; i++) { const key = [p.getX(i), p.getY(i), p.getZ(i)].map(v => v.toFixed(3)).join(); const o = seen[key] ||= [rs() - .5, rs() - .5, rs() - .5]; p.setXYZ(i, p.getX(i) + o[0] * k, p.getY(i) + o[1] * k, p.getZ(i) + o[2] * k); } g.computeVertexNormals(); return g; };
    for (let x = -4; x <= 4; x++) for (let z = -5; z <= 3; z++) { const m = new THREE.Mesh(jit(new THREE.BoxGeometry(.80, .12, .80, 2, 1, 2), .035), rs() < .5 ? stone : dark); m.position.set(x * .84 + (z % 2 ? .42 : 0), -.082 - rs() * .012, z * .84); m.rotation.y = (rs() - .5) * .04; m.receiveShadow = true; this.set.add(m); }
    for (const [x, z, h] of [[-1.9, -2.4, 3.4], [1.9, -2.4, 2.1], [-3.2, -.9, 2.7], [3.2, -.9, 3.4], [0, -3.9, 3.8]]) { const g = new THREE.Group(); const c = new THREE.Mesh(jit(new THREE.CylinderGeometry(.25, .29, h, 9, 7), .05), stone); c.position.y = h / 2; const b = new THREE.Mesh(jit(new THREE.BoxGeometry(.82, .26, .82, 2, 1, 2), .04), dark); b.position.y = .10; g.add(c, b); g.position.set(x, 0, z); g.traverse(o => { o.receiveShadow = o.castShadow = true; }); this.set.add(g); }
    for (let i = 0; i < 26; i++) { const m = new THREE.Mesh(jit(new THREE.IcosahedronGeometry(.05 + rs() * .13, 0), .05), stone); const a = rs() * 6.28, d = 1.5 + rs() * 2; m.position.set(Math.cos(a) * d, .02, Math.sin(a) * d - .6); m.castShadow = m.receiveShadow = true; this.set.add(m); }
    this.torches = []; for (const x of [-1.35, 1.35]) { const bowl = new THREE.Mesh(new THREE.CylinderGeometry(.17, .08, .14, 8), new THREE.MeshStandardMaterial({ color: '#2b2523', metalness: .8, roughness: .55, flatShading: true })); bowl.position.set(x, .86, -1.5); const st = new THREE.Mesh(new THREE.CylinderGeometry(.022, .05, .82, 6), bowl.material); st.position.set(x, .42, -1.5); const l = new THREE.PointLight('#ff9148', 3.2, 4, 1.8); l.position.set(x, 1.15, -1.4); this.set.add(bowl, st, l); this.torches.push(l); }
    this.fire = this.points(90, '#ff8a2a', .13); this.set.add(this.fire); this.motes = this.points(70, '#ffb06a', .018); this.set.add(this.motes);
  }
  points(n, color, size) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(n * 3).fill(1), 3)); const p = new THREE.Points(g, new THREE.PointsMaterial({ map: dot, color, size, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexColors: true })); p.frustumCulled = false; p.userData.seed = Float32Array.from({ length: n * 4 }, Math.random); return p; }
  setEnv(e) { this.env = e; const d = e === 'dark'; this.set.visible = d; this.floor.visible = !d; const c = d ? '#15131a' : '#5c6066'; this.scene.background = new THREE.Color(c); this.scene.fog = new THREE.Fog(c, d ? 4.2 : 7, d ? 11 : 15); this.floor.material.color.set('#6a6e74'); this.applyLight(); }
  applyLight() {
    const { bright: b, warm: w, angle, rim } = this.light, d = this.env === 'dark', a = angle * Math.PI / 180; this.key.position.set(Math.sin(a) * 3.2, 3.4, Math.cos(a) * 3.2); this.key.color.set('#cfe0ff').lerp(new THREE.Color('#ffc98a'), w); this.key.intensity = (d ? 2.9 : 2.2) * b;
    this.rim.position.set(-Math.sin(a) * 2.6, 2.3, -3); this.rim.color.set(d ? '#ffc08a' : '#dfe8ff'); this.rim.intensity = (d ? 2.2 : 1.6) * rim * b; this.fill.position.set(-Math.cos(a) * 3, 1.2, 1.6); this.fill.intensity = (d ? .75 : .9) * b; this.scene.environmentIntensity = (d ? .55 : .6) * b; this.renderer.toneMappingExposure = d ? .98 : .92;
  }
  // ---- effects: aura particles, weapon trail, impact burst ----
  buildFX() {
    this.fx = this.points(130, '#fff', .06); this.scene.add(this.fx); this.fx.visible = false; this.fxName = 'none'; this.burst = this.points(40, '#ffd9a0', .05); this.burst.visible = false; this.scene.add(this.burst); this.bv = [];
    const n = this.tn = 22, g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 6), 3)); g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(n * 6), 3)); const ix = []; for (let i = 0; i < n - 1; i++) ix.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2); g.setIndex(ix);
    this.trail = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, depthWrite: false })); this.trail.frustumCulled = false; this.scene.add(this.trail); this.tp = []; this.trailOn = 0; this.trailColor = new THREE.Color('#ffb27a');
  }
  setFX(n) { this.fxName = n; this.fx.visible = n !== 'none'; if (FXDEF[n]) { this.trailColor.set(FXDEF[n][0]); } else this.trailColor.set('#ffb27a'); }
  hit(p, dust) { this.burst.visible = true; this.burst.material.color.set(dust ? '#8d7d6c' : this.trailColor); const a = this.burst.geometry.attributes.position, n = dust ? 14 : 40; this.bv = []; for (let i = 0; i < a.count; i++) { a.setXYZ(i, p.x, i < n ? p.y : -9, p.z); const t = Math.random() * 6.28, u = Math.random(); this.bv.push([Math.cos(t) * (dust ? .5 : 1.4) * u, (dust ? .35 : 1.2) * Math.random(), Math.sin(t) * (dust ? .5 : 1.4) * u]); } this.bt = 0; }
  update(dt, t, ch) {
    if (this.set.visible) {
      this.torches.forEach((l, i) => { l.intensity = 3.2 + Math.sin(t * 11 + i * 2) * .7 + Math.sin(t * 23 + i) * .5; }); const f = this.fire, a = f.geometry.attributes.position, s = f.userData.seed, c = f.geometry.attributes.color; for (let i = 0; i < a.count; i++) { const k = (t * (.9 + s[i * 4] * .6) + s[i * 4 + 1]) % 1, w = (1 - k) * .11; a.setXYZ(i, (i % 2 ? 1.35 : -1.35) + (s[i * 4 + 2] - .5) * w * 2 + Math.sin(t * 5 + i) * .015 * k, .93 + k * .42, -1.5 + (s[i * 4 + 3] - .5) * w * 2); const q = (1 - k) * .75; c.setXYZ(i, q, q * (1 - k * .6), q * (.5 - k * .4)); } a.needsUpdate = c.needsUpdate = true;
      const m = this.motes.geometry.attributes.position, u = this.motes.userData.seed; for (let i = 0; i < m.count; i++) m.setXYZ(i, (u[i * 4] - .5) * 5 + Math.sin(t * .4 + i) * .2, (u[i * 4 + 1] * 2.6 + t * (.05 + u[i * 4 + 2] * .09)) % 2.6, (u[i * 4 + 3] - .6) * 4); m.needsUpdate = true;
    }
    if (this.fx.visible && ch) {
      const [c1, c2, up, sp] = FXDEF[this.fxName], w = ch.items.main_hand, a = this.fx.geometry.attributes.position, c = this.fx.geometry.attributes.color, s = this.fx.userData.seed, A = new THREE.Color(c1), B = new THREE.Color(c2), p = new THREE.Vector3(), tr = w?.def.trail;
      for (let i = 0; i < a.count; i++) { const k = (t * sp * (.6 + s[i * 4] * .8) + s[i * 4 + 1]) % 1; if (tr && !ch.state.sheathed && i < 85) { const v = s[i * 4 + 2]; p.set((s[i * 4 + 3] - .5) * .04, tr[0][1] + (tr[1][1] - tr[0][1]) * v, tr[0][2] + (tr[1][2] - tr[0][2]) * v); w.holder.localToWorld(p); p.y += k * up * .18; } else { const g = s[i * 4 + 2] * 6.28 + t * .8, r = .34 + .12 * s[i * 4 + 3]; p.set(Math.cos(g) * r, up > 0 ? k * 1.35 : (1 - k) * 1.35, Math.sin(g) * r); } if (this.fxName === 'lightning') { p.x += (Math.random() - .5) * .05; p.y += (Math.random() - .5) * .05; } a.setXYZ(i, p.x, p.y, p.z); const q = Math.sin(k * Math.PI) * .9, C = A.clone().lerp(B, s[i * 4 + 3]); c.setXYZ(i, C.r * q, C.g * q, C.b * q); } a.needsUpdate = c.needsUpdate = true;
    }
    if (this.burst.visible) { this.bt += dt; const a = this.burst.geometry.attributes.position, q = Math.max(0, 1 - this.bt * 2.4); this.bv.forEach((v, i) => a.setXYZ(i, a.getX(i) + v[0] * dt, a.getY(i) + (v[1] - this.bt * 2) * dt, a.getZ(i) + v[2] * dt)); a.needsUpdate = true; this.burst.material.opacity = q; if (!q) this.burst.visible = false; }
    const w = ch?.items.main_hand; this.trailOn = Math.max(0, this.trailOn - dt); if (w?.def.trail && this.trailOn > 0 && !ch.state.sheathed) { const [a, b] = w.def.trail.map(v => w.holder.localToWorld(new THREE.Vector3().fromArray(v))); this.tp.unshift([a, b]); } else this.tp.pop(); this.tp.length = Math.min(this.tp.length, this.tn);
    this.trail.visible = this.tp.length > 2; if (this.trail.visible) { const p = this.trail.geometry.attributes.position, c = this.trail.geometry.attributes.color; for (let i = 0; i < this.tn; i++) { const q = this.tp[Math.min(i, this.tp.length - 1)], k = Math.max(0, 1 - i / this.tp.length) * .55; p.setXYZ(i * 2, ...q[0].toArray()); p.setXYZ(i * 2 + 1, ...q[1].toArray()); c.setXYZ(i * 2, 0, 0, 0); c.setXYZ(i * 2 + 1, this.trailColor.r * k, this.trailColor.g * k, this.trailColor.b * k); } p.needsUpdate = c.needsUpdate = true; }
  }
  render() { this.controls.update(); this.renderer.render(this.scene, this.camera); }
}
