// Editor interface. All character logic lives in character.js, all scene logic in stage.js.
import * as THREE from 'three';
import { Stage, FX } from './stage.js';
import { Character, CONDITIONS, generate } from './character.js';

const $ = i => document.getElementById(i), el = (t, p = {}) => Object.assign(document.createElement(t), p), press = (b, v) => b.setAttribute('aria-pressed', !!v);
const say = t => { $('msg').textContent = t || ''; }; const cap = s => s[0].toUpperCase() + s.slice(1).replaceAll('_', ' ');
const store = { get(k, d) { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } }, set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch { return false; } } };
const choose = (box, list, on, cur) => { const bs = list.map(([v, label]) => { const b = el('button', { textContent: label, onclick: () => { bs.forEach(x => press(x, x === b)); on(v); } }); b.val = v; press(b, v === cur); return b; }); $(box).replaceChildren(...bs); return v => bs.forEach(x => press(x, x.val === v)); };
const toggles = (box, list) => $(box).replaceChildren(...list.map(([label, v, on]) => { const b = el('button', { textContent: label }); press(b, v); b.onclick = () => { v = !v; press(b, v); on(v); }; return b; }));
const slider = (label, v, on, min = 0, max = 1, step = .05) => { const l = el('label', { className: 'sl', textContent: label }), i = el('input', { type: 'range', min, max, step, value: v }), o = el('output', { textContent: v }); i.oninput = () => { o.textContent = (+i.value).toFixed(2).replace(/\.?0+$/, ''); on(+i.value); }; l.append(i, o); return l; };
const swatches = (box, list, cur, on) => { const node = typeof box === 'string' ? $(box) : box, all = list.includes(cur) ? list : [cur, ...list]; const bs = all.map(c => { const b = el('button', { title: c, onclick: () => { bs.forEach(x => press(x, x === b)); on(c); } }); b.setAttribute('aria-label', 'Colour ' + c); b.style.background = c; press(b, c === cur); return b; }); const pick = el('input', { type: 'color', value: cur }); pick.setAttribute('aria-label', 'Custom colour'); pick.oninput = () => { bs.forEach(x => press(x, 0)); on(pick.value); }; node.replaceChildren(...bs, pick); };

let ch, stage, cat, slot = 'head', busy = 0, dbg = {};
const TABS = [['presets', 'Sets'], ['gear', 'Gear'], ['look', 'Looks'], ['move', 'Motion'], ['wear', 'Wear and magic'], ['stage', 'Stage']];
const setTab = choose('tabs', TABS, t => { for (const [k] of TABS) $('s-' + k).hidden = k !== t; $('panel').scrollTop = 0; }, 'presets');
const wrap = async (label, f) => { const n = ++busy; say(label); try { await f(); if (n === busy) say(''); } catch (e) { console.error(e); say('That did not load. Check your connection and try again.'); } };

function drawGear() {
  $('slots').replaceChildren(...cat.slots.filter(s => !s.hidden).map(s => { const b = el('button', { textContent: s.name + (ch.state.equip[s.id] ? ' •' : '') }); press(b, s.id === slot); b.onclick = () => { slot = s.id; drawGear(); }; return b; }));
  $('slotname').textContent = cat.slots.find(s => s.id === slot).name; const cur = ch.state.equip[slot];
  const tile = (id, name, k) => { const b = el('button'); press(b, (cur || '') === id); if (id) { const i = el('i'); i.style.backgroundPosition = `${k % 7 / 6 * 100}% ${Math.floor(k / 7) / 5 * 100}%`; b.append(i, name); } else b.append(el('b', { textContent: 'None' })); b.onclick = () => wear(slot, id); return b; };
  $('items').replaceChildren(tile('', 'None'), ...Object.values(cat.items).filter(i => i.slot === slot).map(i => tile(i.id, i.name, i.thumb)));
  const d = cur && cat.items[cur]; $('dyes').replaceChildren(); $('why').textContent = d ? `${d.triangles.toLocaleString()} triangles, ${d.materials} materials` : '';
  const palette = { A: slot === 'main_hand' ? 'metal' : /cloth|tunic|shirt|trous|hood|scarf|hauberk|cape/.test(cur) ? 'cloth' : 'leather', B: 'accent', M: 'metal', G: 'glow' }, label = { A: 'Main colour', B: 'Accent colour', M: 'Metal', G: 'Gem glow' };
  for (const c of Object.keys(d?.dyes || {})) if (c !== 'H') { const w = el('div', { className: 'sw' }); swatches(w, cat.palettes[palette[c]], ch.state.colors[cur]?.[c] || d.dyes[c], v => { ch.setColor(cur, c, v); sync(); }); $('dyes').append(el('p', { className: 'n', textContent: label[c] }), w); }
  const vis = el('button', { textContent: 'Hide this slot' }); press(vis, ch.vis[slot] === false); vis.onclick = () => { ch.vis[slot] = ch.vis[slot] === false; press(vis, ch.vis[slot] === false); ch.refresh(); }; if (cur) $('dyes').append(vis);
}
const wear = (s, id) => wrap(id ? `Loading ${cat.items[id].name}…` : '', async () => {
  const next = { ...ch.state.equip, [s]: id || undefined }; if (!id) delete next[s]; const lost = ch.check(next);
  await Promise.all([ch.equip(s, id), ...lost.filter(r => r.then_clear !== s).map(r => ch.equip(r.then_clear, null))]); if (lost.some(r => r.then_clear === s)) await ch.equip(s, null);
  drawGear(); if (lost.length) $('why').textContent = `Removed the ${lost.map(r => cat.slots.find(x => x.id === r.then_clear).name.toLowerCase()).join(', ')}: ${lost[0].why}.`; sync();
});
function drawLook() {
  const S = ch.state; swatches('skin', cat.palettes.skin, S.skin, v => { S.skin = v; ch.rebindTones(); sync(); }); swatches('eyes', cat.palettes.eyes, S.eyes, v => { S.eyes = v; ch.rebindTones(); sync(); }); swatches('hairc', cat.palettes.hair, S.hair, v => { S.hair = v; ch.rebindTones(); sync(); });
  toggles('marks', cat.marks.map(([k, n]) => [n, S.marks.includes(k), v => { S.marks = v ? [...S.marks, k] : S.marks.filter(x => x !== k); ch.refresh(); sync(); }]));
  const m = ([k, n]) => slider(n, S.morphs[k] || 0, v => { S.morphs[k] = v; ch.applyMorphs(); sync(); }), sc = (k, n, a, b) => slider(n, S.scale[k], v => { S.scale[k] = v; ch.applyMorphs(); sync(); }, a, b, .01);
  $('body').replaceChildren(sc('height', 'Height', .85, 1.15), sc('head', 'Head size', .80, 1.15), sc('hands', 'Hand size', .8, 1.25), sc('feet', 'Foot size', .85, 1.2), ...cat.morphs.body.map(m)); $('facem').replaceChildren(...cat.morphs.face.map(m));
}
function drawMove() {
  const groups = { locomotion: 'Moving', combat: 'Fighting', interaction: 'Living' }; $('clips').replaceChildren(...Object.entries(groups).flatMap(([g, n]) => { const r = el('div', { className: 'row' }); r.append(...Object.entries(cat.clips).filter(([, c]) => c.group === g).map(([k]) => { const b = el('button', { textContent: cap(k), onclick: () => play(k) }); b.clip = k; return b; })); return [el('h2', { textContent: n }), r]; }));
  choose('upper', [['', 'Off'], ['talk', 'Talk'], ['wave', 'Wave'], ['carry_idle', 'Carry'], ['block_idle', 'Block'], ['attack_light', 'Slash'], ['cast_channel', 'Cast'], ['eat', 'Eat']], v => play(ch.clipName, v || null), '');
  dbg.setExpr = choose('expr', cat.expressions, v => { ch.state.expression = v; ch.applyMorphs(); sync(); }, ch.state.expression);
  toggles('behave', [['Cape and hair physics', true, v => { ch.opts.springs = v; }], ['Look at camera', true, v => { ch.opts.lookAt = v; }], ['Blink', true, v => { ch.opts.blink = v; }], ['Lip sync', false, v => { ch.opts.talk = v; }], ['Uneven ground', false, v => { ch.uneven = v; bumps.visible = v; }], ['Foot IK', true, v => { ch.opts.footIK = v; }], ['Two-hand IK', true, v => { ch.opts.handIK = v; }]]);
  const hit = el('button', { textContent: 'Take a hit' }); hit.onclick = () => { const a = Math.random() * 6.28; ch.kick(new THREE.Vector3(Math.sin(a), 0, Math.cos(a)), 1.2); stage.hit(ch.bones.chest.getWorldPosition(new THREE.Vector3())); }; $('behave').append(hit);
}
let queue = null;
function play(k, upper = null) {
  ch.play(k, { upper }); ch.paused = false; press($('pause'), 0); for (const b of document.querySelectorAll('#clips button')) press(b, b.clip === k); queue = cat.clips[k].loop ? null : performance.now();
}
function bringBack() { const k = ch.clipName; if (/death|knockdown|lie_down|sit_down/.test(k)) play({ death: 'recover', knockdown: 'recover', lie_down: 'sleep', sit_down: 'sit_idle' }[k]); else play(/attack|draw|parry|counter|hit|knockback|block/.test(k) ? 'combat_idle' : 'idle'); }
function drawWear() {
  const S = ch.state; $('cond').replaceChildren(...CONDITIONS.map(c => slider(cap(c), S.conditions[c] || 0, v => { ch.setCondition(c, v); sync(); })));
}
function sync() { $('json').value = JSON.stringify(ch.toJSON(), null, 1); }
function redraw() { drawGear(); drawLook(); drawWear(); dbg.setExpr?.(ch.state.expression); $('exprw').value = ch.state.exprWeight; $('o-exprw').textContent = ch.state.exprWeight; sync(); }
const load = (p, name) => wrap(`Loading ${name}…`, async () => { await ch.load(p); $('who').textContent = name; redraw(); });

// ---- inspection: skeleton, hitboxes, clipping ----
const bumps = new THREE.Group();
const groundAt = (x, z) => ch?.uneven ? .055 * Math.sin(x * 9 + .6) + .045 * Math.sin(z * 11) + .02 * Math.sin((x + z) * 17) + .06 : 0;
function buildBumps() { const g = new THREE.PlaneGeometry(1.6, 1.6, 40, 40); g.rotateX(-Math.PI / 2); const p = g.attributes.position; ch.uneven = true; for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), e = Math.min(1, (0.8 - Math.max(Math.abs(x), Math.abs(z))) * 8); p.setY(i, groundAt(x, z) * e - (1 - e) * .02); } ch.uneven = false; g.computeVertexNormals(); const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: '#4a4650', roughness: .95 })); m.receiveShadow = true; bumps.add(m); bumps.visible = false; stage.scene.add(bumps); ch.ground = groundAt; }
function buildInspect() {
  dbg.skel = new THREE.SkeletonHelper(ch.bones.root); dbg.skel.material.depthTest = false; dbg.skel.material.transparent = true; dbg.skel.renderOrder = 20; dbg.skel.frustumCulled = false; dbg.skel.visible = false; stage.scene.add(dbg.skel);
  dbg.hit = new THREE.Group(); dbg.hit.visible = true; dbg.boxes = cat.hitboxes.map(h => { const a = new THREE.Vector3().fromArray(h.a), b = new THREE.Vector3().fromArray(h.b), m = new THREE.Mesh(new THREE.CapsuleGeometry(h.r, a.distanceTo(b), 4, 12), new THREE.MeshBasicMaterial({ color: h.damage > 1.2 ? '#ff4b3a' : h.damage < .75 ? '#ffd24a' : '#ff8f3a', wireframe: true, transparent: true, opacity: .35, depthTest: false })); m.position.copy(a).lerp(b, .5); m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), b.clone().sub(a).normalize()); m.visible = false; m.renderOrder = 9; ch.bones[h.bone].add(m); return m; });
  toggles('inspect', [['Skeleton', false, v => { dbg.skel.visible = v; for (const m of ch.meshes()) m.material.opacity = 1; ghost(v); }], ['Wireframe', false, v => { dbg.wire = v; tint(); }], ['Hitboxes', false, v => dbg.boxes.forEach(b => { b.visible = v; })], ['Show clipping', false, v => { dbg.clip = v; tint(); $('bone').textContent = v ? 'The body underneath is painted magenta. Any magenta you see on clothed parts is skin poking through.' : ''; }], ['Show hidden parts', false, v => { dbg.all = v; if (v) for (const m of ch.meshes()) m.visible = true; else ch.refresh(); }], ['Turntable', false, v => { stage.controls.autoRotate = v; }]]);
  choose('lod', [[0, 'Close-up'], [1, 'Gameplay']], v => wrap('Changing detail…', async () => { await ch.setLOD(v); tint(); }), 0);
}
const ghost = v => { for (const m of ch.meshes()) { if (m.userData.mark) continue; m.material.transparent = v; m.material.opacity = v ? .32 : 1; m.material.depthWrite = !v; m.material.needsUpdate = true; } };
const tint = () => { for (const m of ch.meshes()) m.material.wireframe = !!dbg.wire; for (const m of ch.bodyMeshes) if (m.material.name === 'skin') { m.material.emissive.set(dbg.clip ? '#ff00ff' : '#000'); m.material.emissiveIntensity = 1; } };
function facts(fps, ms) {
  let tri = 0; const tx = new Set(); for (const m of ch.meshes()) { if (!m.visible) continue; tri += (m.geometry.index?.count || 0) / 3; for (const k of ['map', 'normalMap', 'roughnessMap', 'emissiveMap']) if (m.material[k]) tx.add(m.material[k].source); }
  let b = 0; tx.forEach(s => { b += (s.data?.width || 0) * (s.data?.height || 0) * 4 * 1.333; }); const f = { 'Triangles': Math.round(tri).toLocaleString(), 'Bones': Object.keys(ch.bones).length, 'Texture memory': (b / 1048576).toFixed(0) + ' MB', 'Textures': tx.size, 'Draw calls': stage.renderer.info.render.calls, 'Frame rate': fps + ' fps', 'Script time': ms.toFixed(1) + ' ms', 'Clips': Object.keys(cat.clips).length };
  $('facts').replaceChildren(...Object.entries(f).map(([k, v]) => { const d = el('div'); d.append(el('span', { textContent: k }), v); return d; })); $('stat').textContent = `${f.Triangles} triangles, ${f.Bones} bones, ${fps} fps`;
}

try {
  stage = new Stage($('c')); ch = new Character('./'); const total = 5.9e6;
  await ch.init(g => say(`Loading the character: ${(g / 1e6).toFixed(1)} of ${(total / 1e6).toFixed(1)} MB`)); cat = ch.cat; stage.scene.add(ch.group); ch.lookTarget = stage.camera.position; window.ch = ch; window.stage = stage;
  ch.addEventListener('event', e => { if (e.name === 'swing_start') stage.trailOn = 1; if (e.name === 'swing_end') stage.trailOn = 0; if (e.name === 'hit') { const w = ch.items.main_hand; if (w && !ch.state.sheathed) stage.hit(w.holder.localToWorld(new THREE.Vector3().fromArray(w.def.trail[1]))); } if (e.name === 'cast') stage.hit(ch.bones.hand_socket_r.getWorldPosition(new THREE.Vector3())); });
  ch.addEventListener('finished', () => { if (queue && !ch.paused) bringBack(); });
  play('idle'); say('Loading the outfit…');
  const setCam = choose('cams', [['three', 'Three-quarter'], ['front', 'Front'], ['face', 'Face'], ['left', 'Left'], ['right', 'Right'], ['rear', 'Rear']], v => stage.view(v), 'three'); stage.controls.addEventListener('start', () => setCam(''));
  choose('presets', Object.keys(cat.presets).map(k => [k, k]), k => { load(cat.presets[k], k); play(cat.presets[k].clip); }, 'Ember Ranger');
  drawMove(); buildBumps(); buildInspect();
  choose('env', [['dark', 'Dark fantasy crypt'], ['neutral', 'Neutral studio']], v => stage.setEnv(v), 'dark'); const L = (k, n, a, b) => slider(n, stage.light[k], v => { stage.light[k] = v; stage.applyLight(); }, a, b, k === 'angle' ? 5 : .05); $('light').replaceChildren(L('bright', 'Brightness', .2, 2.2), L('warm', 'Warmth', 0, 1), L('angle', 'Direction', -180, 180), L('rim', 'Rim light', 0, 2.5));
  choose('fx', Object.entries(FX), v => stage.setFX(v), 'none'); swatches('glow', cat.palettes.glow, '#ff6a1e', v => { ch.setGlow(v); });
  $('rand').onclick = () => { $('seed').value = Math.random().toString(36).slice(2, 8); $('seedgo').click(); };
  $('seedgo').onclick = () => { const g = generate(cat, $('seed').value.trim() || 'hollow'); load(g, cap(g.class)); $('gen').textContent = `${cap(g.class)} of the ${g.faction}, seed ${g.seed}. The same seed always gives the same character.`; };
  const mine = () => { const m = store.get('presets', {}); $('mine').replaceChildren(...Object.keys(m).flatMap(k => [el('button', { textContent: k, onclick: () => load(m[k], k) }), Object.assign(el('button', { textContent: '×', onclick: () => { delete m[k]; store.set('presets', m); mine(); } }), { ariaLabel: 'Delete ' + k })])); }; mine();
  $('save').onclick = () => { const k = $('pname').value.trim() || $('who').textContent, m = store.get('presets', {}); m[k] = ch.toJSON(); say(store.set('presets', m) ? `Saved ${k}` : 'This browser blocks saving. Copy the settings instead.'); mine(); setTimeout(() => say(''), 1800); };
  $('copy').onclick = async () => { sync(); try { await navigator.clipboard.writeText($('json').value); say('Copied'); } catch { $('json').select(); say('Select the text in the box and copy it'); } setTimeout(() => say(''), 1800); };
  $('paste').onclick = () => { try { const p = JSON.parse($('json').value); if (p.format !== 'dark-chibi-character') throw 0; load(p, 'Imported'); } catch { say('That text is not a character from this editor.'); } };
  $('pause').onclick = () => { ch.paused = !ch.paused; press($('pause'), ch.paused); }; const frame = d => { ch.paused = true; press($('pause'), 1); ch.seek(THREE.MathUtils.euclideanModulo(ch.action.time + d / 30, ch.duration + .001)); }; $('back1').onclick = () => frame(-1); $('fwd1').onclick = () => frame(1);
  $('scrub').oninput = () => { ch.paused = true; press($('pause'), 1); ch.seek($('scrub').value * ch.duration); }; $('speed').oninput = () => { ch.speed = +$('speed').value; $('o-speed').textContent = ch.speed; }; $('exprw').oninput = () => { ch.state.exprWeight = +$('exprw').value; $('o-exprw').textContent = ch.state.exprWeight; ch.applyMorphs(); };
  let last = performance.now(), acc = 0, n = 0, js = 0; const ray = new THREE.Raycaster();
  $('c').addEventListener('click', e => { if (!dbg.skel.visible) return; const r = $('c').getBoundingClientRect(), m = new THREE.Vector2((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2); let best = null, d = .06; const p = new THREE.Vector3(); for (const [k, b] of Object.entries(ch.bones)) { b.getWorldPosition(p).project(stage.camera); const q = Math.hypot(p.x - m.x, (p.y - m.y)); if (q < d) { d = q; best = k; } } if (best) { say(`${best}, child of ${ch.bones[best].parent.name}`); } });
  stage.renderer.setAnimationLoop(() => {
    const t = performance.now(), dt = Math.min((t - last) / 1000, .1); last = t; ch.update(dt); stage.update(dt, t / 1000, ch); stage.render(); js += performance.now() - t; acc += dt; n++;
    if (!ch.paused && document.activeElement !== $('scrub')) $('scrub').value = ch.action.time / ch.duration; $('o-scrub').textContent = Math.round(ch.action.time * 30);
    if (acc > .7) { const fps = Math.round(n / acc); facts(fps, js / n); if (fps < 26 && (stage.maxDpr || 2) > 1 && !document.hidden) { stage.slow = (stage.slow || 0) + 1; if (stage.slow > 3) { stage.maxDpr = Math.max(1, (stage.maxDpr || 2) - .5); stage.slow = 0; stage.resize(); } } acc = n = js = 0; }
  });
  await load(cat.presets['Ember Ranger'], 'Ember Ranger'); play('combat_idle');
} catch (e) { console.error(e); say('The 3D editor could not start in this browser.'); }
