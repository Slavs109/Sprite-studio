"""Build the modular witch: python3 build.py OUT_DIR   (needs MPFB_DATA, KNIGHT_GLB, CITIZEN_GLB; see README)"""
import sys, os, json, time, numpy as np, bpy
import rk, tex, mats, parts_face, geo
from parts import *; from rig import *; from glb import *
from mathutils import Vector; from mathutils.bvhtree import BVHTree
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); REPO = os.environ.get('SPRITE_STUDIO', os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../..'))); QUICK = os.environ.get('QUICK')
KN = os.environ.get('KNIGHT_GLB', REPO + '/assets/3d/modular-knight/v4/ModularKnightV4.glb.gz'); CI = os.environ.get('CITIZEN_GLB', REPO + '/assets/3d/exports-glb/mage.glb')
TX = OUT + '/textures'; os.makedirs(OUT + '/modules', exist_ok=True); T0 = time.time()
def log(*a): print(f'[{time.time() - T0:6.1f}s]', *a, flush=True)
rk.reset(); k = Kit()
if not os.path.exists(TX + '/page_orm.png'): tex.all_shared(TX); tex.skin(k.b, TX + '/skin'); tex.iris(TX + '/iris_green_albedo.png'); tex.iris(TX + '/iris_violet_albedo.png', 'd9a8ff', '7a3fb8', '2b1140'); tex.iris(TX + '/iris_amber_albedo.png', 'ffd070', 'b8691c', '4a2408')
FN = ['hair_long', 'hat', 'bodice', 'skirt', 'sleeves', 'belt', 'boots', 'stockings', 'stocking_tops', 'necklace', 'staff', 'broom', 'wand', 'book', 'bottle', 'shield', 'cape', 'gloves', 'circlet', 'pauldrons', 'hair_bob', 'cauldron']
P = parts_face.head_parts(k, Part, M, geo) + [getattr(k, f)() for f in FN]; r = Rig(k)
for a in ('tool', 'offhand'):   # props are modelled around the grip, then placed in the hand
    for p in P:
        for m, mt, w, q in p.items:
            if w == a and p.slot != 'prop': m.V = m.V @ r.Rr[r.ix[a]].T + r.P[r.ix[a]]
for p in P:
    if p.name == 'Prop_Cauldron':
        for m, *_ in p.items: m.V = m.V + [.55, -.25, 0]
MASKUP = {'Legwear_StockingTops': ['Lower_LayeredSkirt']}
PRE = {'witch': ['Head_Witch', 'Body_Hands', 'Hair_LongWaves', 'Hat_Witch', 'Torso_Robe', 'Lower_LayeredSkirt', 'Sleeves_Bell', 'Belt_Apothecary', 'Boots_Pointed', 'Legwear_Stockings', 'Jewelry_MoonChoker', 'Weapon_CrescentStaff']}
base = [x for x in PRE['witch'] if x != 'Weapon_CrescentStaff']; PRE['witch_spellbook'] = base + ['Weapon_HexWand', 'Offhand_Spellbook']; PRE['witch_broom'] = base + ['Weapon_Broom']; PRE['witch_traveller'] = base + ['Weapon_CrescentStaff', 'Cape_Nightfall', 'Gloves_Fingerless']
nh = [x for x in base if x not in ('Hat_Witch', 'Hair_LongWaves')]; PRE['star_seer'] = nh + ['Hair_BraidedCrown', 'Headgear_StarCirclet', 'Weapon_HexWand', 'Offhand_PotionFlask']; PRE['battle_witch'] = nh + ['Hair_BraidedCrown', 'Armor_MoonPauldrons', 'Gloves_Fingerless', 'Weapon_CrescentStaff', 'Cape_Nightfall']; PRE['moon_warden'] = base + ['Armor_MoonPauldrons', 'Gloves_Fingerless', 'Weapon_HexWand', 'Shield_MoonWard']
BP = {p.name: p for p in P}
def bvh(ps):
    V, F, o = [], [], 0
    for p in ps:
        for m, mt, w, q in p.items:
            if mt in ('glass',): continue
            V += [Vector(v) for v in m.V]; F += [[int(i) + o for i in f] for f in m.F]; o += len(m.V)
    return BVHTree.FromPolygons(V, F)
g = np.random.default_rng(1).standard_normal((28, 3)); g = geo.unit(g)
def ao(p, tree):
    for m, mt, w, q in p.items:
        T, _ = tris(m); N = vnormals(m.V, T); c = np.zeros(len(m.V))
        if mt in ('eye', 'crystal', 'glass', 'page') or mt.startswith('potion') or QUICK: m.ao = np.ones(len(m.V)); continue
        D = g[:, None] * np.sign((g @ N.T))[..., None]
        for i, v in enumerate(m.V):
            o = Vector(v + N[i] * .0025); h = 0.
            for j in range(0, 28, 2):
                e = tree.ray_cast(o, Vector(D[j, i]), .11)[3]
                if e is not None: h += 1 - (e / .11) ** .7
            c[i] = h / 14
        m.ao = np.clip(1 - 1.05 * c, .22, 1)
dflt = [BP[n] for n in base] + [BP['Body_Torso'], BP['Body_Legs'], BP['Body_Arms']]; import wind; bad = [(p.name, mt, v) for p in P for m, mt, w, q in p.items for v, bo, nt in wind.audit(m, tris) if bo == 0 and v < 0]; assert not bad, bad[:5]
tree = bvh(dflt); body = [x for x in P if x.name.startswith(('Body', 'Head_W'))]
for p in P: ao(p, tree if p in dflt else bvh([p] + (body if p.slot not in ('main_hand', 'off_hand', 'prop') else [])))
log('ao')
def color(m, mt, seed):
    a = m.ao[:, None]; c = np.repeat(a, 3, 1)
    if mt in ('gold', 'steel', 'cord') or mt.startswith('trim'): c = .62 + .38 * c
    if mt in ('robe', 'accent', 'accent2'): c = .30 + .70 * c
    if mt in ('teeth', 'tongue', 'lash'): c = .82 + .18 * c
    if mt == 'skin': c = np.concatenate([a ** .45, a ** .85, a ** .95], 1); c = .35 + .65 * c
    if mt in ('hair', 'brow'): v = np.random.default_rng(seed).uniform(.84, 1.); z = m.V[:, 2:3]; c = (.35 + .65 * a) * v * (1 - .22 * geo.smooth((z - .97) / .10)) * np.array([[1, 1, 1.]]) * np.concatenate([np.ones_like(z), 1 + .0 * z, 1 + 0 * z], 1); c[:, 1:] *= 1 - .10 * geo.smooth((z - .85) / .2)
    return np.clip(c, 0, 1)
GEO = {}
for p in P:
    ps = [prim(m, {'LIQ': 'potion_a'}.get(mt, mt), r.weights(m, w), color(m, mt, i), q) for i, (m, mt, w, q) in enumerate(p.items)]; GEO[p.name] = merge(ps)
EXPR = list(k.b.expr); log('geometry', {n: sum(len(x['I']) for x in g_) for n, g_ in GEO.items()})
# ---- animation -----------------------------------------------------------------------------------
KR = Retarget(r, Src(KN), KK); CR = Retarget(r, Src(CI), CT, mirror=True)
CLIPS = [('idle', 'Idle', 1), ('idle_combat', '2H_Melee_Idle', 1), ('walk', 'Walking_A', 1), ('walk_back', 'Walking_Backwards', 1), ('run', 'Running_A', 1), ('sprint', 'Running_B', 1), ('strafe_left', 'Running_Strafe_Left', 1), ('strafe_right', 'Running_Strafe_Right', 1), ('jump', 'Jump_Full_Short', 0), ('jump_start', 'Jump_Start', 0), ('jump_air', 'Jump_Idle', 1), ('land', 'Jump_Land', 0),
 ('dodge_forward', 'Dodge_Forward', 0), ('dodge_back', 'Dodge_Backward', 0), ('dodge_left', 'Dodge_Left', 0), ('dodge_right', 'Dodge_Right', 0), ('block', 'Block', 0), ('block_idle', 'Blocking', 1), ('block_hit', 'Block_Hit', 0), ('melee_1h_chop', '1H_Melee_Attack_Chop', 0), ('melee_1h_slice', '1H_Melee_Attack_Slice_Diagonal', 0), ('melee_1h_stab', '1H_Melee_Attack_Stab', 0), ('melee_2h_chop', '2H_Melee_Attack_Chop', 0), ('melee_2h_slice', '2H_Melee_Attack_Slice', 0), ('melee_2h_spin', '2H_Melee_Attack_Spin', 0), ('melee_2h_stab', '2H_Melee_Attack_Stab', 0),
 ('ranged_1h_aim', '1H_Ranged_Aiming', 1), ('ranged_1h_shoot', '1H_Ranged_Shoot', 0), ('ranged_2h_aim', '2H_Ranged_Aiming', 1), ('ranged_2h_shoot', '2H_Ranged_Shoot', 0), ('throw', 'Throw', 0), ('cast_1h', 'Spellcast_Shoot', 0), ('cast_2h', 'Spellcast_Long', 0), ('cast_channel', 'Spellcasting', 1), ('heal', 'Spellcast_Raise', 0), ('summon', None, 0), ('hit_a', 'Hit_A', 0), ('hit_b', 'Hit_B', 0), ('death_a', 'Death_A', 0), ('death_b', 'Death_B', 0), ('sit_down', 'Sit_Chair_Down', 0), ('sit_idle', 'Sit_Chair_Idle', 1), ('sit_up', 'Sit_Chair_StandUp', 0), ('sit_floor_idle', 'Sit_Floor_Idle', 1), ('interact', 'Interact', 0), ('pickup', 'PickUp', 0), ('use_item', 'Use_Item', 0), ('cheer', 'Cheer', 0),
 ('idle_staff', None, 1), ('walk_staff', None, 1), ('idle_spellbook', None, 1), ('turn_left', None, 0), ('turn_right', None, 0), ('broom_ride', None, 1)]
if QUICK: CLIPS = [c for c in CLIPS if c[0] in QUICK.split(',')]
def slerp3(A, B, w): a, b = m2q(A), m2q(B); b = np.where((a * b).sum(-1, keepdims=True) < 0, -b, b); q = a * (1 - w) + b * w; return q2m(q / np.linalg.norm(q, axis=-1, keepdims=True))
def make(n, src):
    if src: return KR.clip(src)
    ph = lambda T: np.arange(T) / (T - 1) * 2 * np.pi
    if n == 'idle_staff': d, L, R = KR.clip('Idle'); p = ph(len(L)); t = np.stack([-.285 + 0 * p, -.190 + .001 * np.sin(p), .590 + .0025 * np.sin(p)], 1); L = arm_ik(r, L, R, 'r', t, (-.20, -.05, 1), (.85, -.45, 0)); return d, L, R
    if n == 'walk_staff': d, L, R = KR.clip('Walking_A'); p = ph(len(L)); t = np.stack([-.285 + 0 * p, -.175 - .030 * np.cos(p), .600 + .018 * np.abs(np.sin(p))], 1); L = arm_ik(r, L, R, 'r', t, np.stack([-.20 + 0 * p, -.05 - .06 * np.cos(p), 1 + 0 * p], 1), (.75, -.65, 0)); return d, L, R
    if n == 'idle_spellbook':
        d, L, R = KR.clip('Idle'); p = ph(len(L)); hd = r.ix['head']; tilt = rot((1, 0, 0), 10) @ rot((0, 0, 1), 8); L[:, hd] = L[:, hd] @ tilt; t = np.stack([.125 + 0 * p, -.205 + 0 * p, .640 + .003 * np.sin(p)], 1); L = arm_ik(r, L, R, 'l', t, (0., -.62, .60), (0, .55, .60)); t = np.stack([-.200 + .012 * np.sin(p), -.200 + .008 * np.cos(p), .655 + .010 * np.sin(2 * p)], 1); L = arm_ik(r, L, R, 'r', t, (.10, -.45, .9), (.8, -.4, -.2)); return d, L, R
    if n == 'summon':
        d, L, R = KR.clip('Spellcast_Raise'); T = int(1.5 * len(L)); x = np.linspace(0, len(L) - 1, T); i = np.minimum(np.floor(x).astype(int), len(L) - 2); f = (x - i)[:, None, None]; L = slerp3(L[i], L[i + 1], f); R = R[i] * (1 - f[..., 0]) + R[i + 1] * f[..., 0]; e = np.linspace(0, 1, T); w = geo.smooth(e / .25) * geo.smooth((1 - e) / .22); b = .02 * np.sin(e * 25)
        for s_, sg in (('l', 1), ('r', -1)): L = arm_ik(r, L, R, s_, np.stack([sg * (.24 + .05 * w), -.13 - .03 * w, .70 + .13 * w + b], 1), (sg * .25, -.9, .35), (0, .25, 1), w=w)
        return d * 1.5, L, R
    if n in ('turn_left', 'turn_right'):
        d, L, R = KR.clip('Walking_A'); Li = KR.clip('Idle')[1][:1]; T = len(L); e = np.linspace(0, 1, T); w = (geo.smooth(e / .25) * geo.smooth((1 - e) / .25))[:, None, None] * .62; L = slerp3(np.repeat(Li, T, 0), L, w); sg = 1 if n == 'turn_left' else -1; q = np.stack([rot((0, 0, 1), sg * 90 * x) for x in geo.smooth(e)]); L[:, 0] = q; lead = np.stack([rot((0, 0, 1), sg * 14 * np.sin(np.pi * x)) for x in e]); L[:, r.ix['head']] = lead @ L[:, r.ix['head']]; return d * .75, L, R * w[:, 0] / .62 + 0 * R
    if n == 'broom_ride':
        d, L, R = KR.clip('Sit_Chair_Idle'); T = len(L); p = ph(T); lean = np.stack([rot((1, 0, 0), 13 + 2 * np.sin(x)) @ rot((0, 1, 0), 2.5 * np.cos(x)) for x in p]); L[:, r.ix['pelvis']] = lean @ L[:, r.ix['pelvis']]; hd = r.ix['head']; L[:, hd] = np.stack([rot((1, 0, 0), -11 - np.sin(x)) for x in p]) @ L[:, hd]
        for s_, sg in (('l', 1), ('r', -1)): t = r.ix['thigh_' + s_]; L[:, t] = rot((0, 0, 1), -sg * 8) @ L[:, t]; sh = r.ix['shin_' + s_]; L[:, sh] = L[:, sh] @ rot((1, 0, 0), 24)
        R = R + np.stack([0 * p, 0 * p, .18 + .02 * np.sin(p)], 1); W, X = r.fk(L, R); pv = X[:, r.ix['pelvis']]; ax = np.array([0, -1, .13]); a = geo.unit(ax)
        L = arm_ik(r, L, R, 'r', pv + np.array([-.012, -.215, .040]), a, (.75, 0, -.65)); L = arm_ik(r, L, R, 'l', pv + np.array([.012, -.285, .050]), a, (-.75, 0, -.65)); return d, L, R
ANIM = {}
for n, src, lp in CLIPS:
    d, L, R = make(n, src); L = secondary(r, L, R, d, bool(lp)); mo = None
    T = len(L); W = np.zeros((T, len(EXPR))); e = {x: i for i, x in enumerate(EXPR)}; t = np.linspace(0, d, T)
    for c in ([d * .55] if d > .9 else []): b = np.clip(1 - np.abs(t - c) / .11, 0, 1); W[:, e['blink_l']] = b; W[:, e['blink_r']] = b
    env = np.clip(np.minimum(t, d - t) / .15, 0, 1)
    if n.startswith(('melee', 'cast', 'summon', 'block', 'ranged', 'idle_combat', 'throw')): W[:, e['combat']] = .8 * (1 if lp else env)
    if n.startswith('hit') or n.startswith('death'): W[:, e['angry' if n == 'hit_b' else 'surprised']] = .8 * env
    if n.startswith('death'): z = geo.smooth((t - d * .45) / .25); W[:, e['blink_l']] = z; W[:, e['blink_r']] = z; W[:, e['surprised']] *= 1 - z
    if n in ('cheer', 'heal', 'broom_ride'): W[:, e['happy']] = .8 * (1 if lp else env)
    ANIM[n] = (d, L, R, W, bool(lp))
SEAT = round(float(r.fk(*ANIM['sit_idle'][1:3])[1][:, r.ix['pelvis'], 2].mean() - .075), 3) if 'sit_idle' in ANIM else None
log('clips', len(ANIM)); EXTRA = {}
if not QUICK:
    for n in CR.s.clips:
        d, L, R = CR.clip(n); lp = not n.lower().startswith(('die', 'death', 'fall', 'hit', 'hurt', 'jump')); EXTRA['citizen_' + n] = (d, secondary(r, L, R, d, lp), R, None, lp)
    log('citizen clips', len(EXTRA))
def small(k):   # reduced texture sets for the distance models
    from PIL import Image
    d = f'/tmp/witch_tex_{k}'; os.makedirs(d, exist_ok=True)
    for f in os.listdir(TX): i = Image.open(f'{TX}/{f}').convert('RGB'); i.resize((max(64, i.width // k), max(64, i.height // k)), Image.LANCZOS).save(f'{d}/{f}', optimize=True)
    return d
def write(path, names, clips, ratio=1., tx=None, err=.02, uri=None):
    G = GLB(tx or TX); G.uri = uri; G.skeleton(r); tot = 0
    for n in names:
        ps = [simplify(p, max(ratio, .55) if (n == 'Head_Witch' and ratio < 1) else ratio, err) for p in GEO[n]]; tot += sum(len(p['I']) for p in ps); i = G.mesh(n, ps, EXPR if n == 'Head_Witch' else None, {'slot': BP[n].slot})
        if n == 'Head_Witch': G.face = i
    for c, (d, L, R, W, lp) in clips.items(): G.clip(c + ('-loop' if lp else ''), d, L, R, W)
    G.save(path); log(os.path.basename(path), tot, 'tris', round(os.path.getsize(path) / 1e6, 2), 'MB'); return tot
TR = {'Witch.glb': write(OUT + '/Witch.glb', PRE['witch'], ANIM)}
allp = [p.name for p in P]; TR['WitchLibrary.glb'] = write(OUT + '/WitchLibrary.glb', allp, ANIM)
if not QUICK:
    TR['Witch_LOD1.glb'] = write(OUT + '/Witch_LOD1.glb', PRE['witch'], ANIM, .36, err=.02, tx=small(2)); TR['Witch_LOD2.glb'] = write(OUT + '/Witch_LOD2.glb', PRE['witch'], ANIM, .10, err=.08, tx=small(4)); write(OUT + '/WitchCitizenAnimations.glb', ['Body_Hands'], EXTRA)
    for n in allp: write(f'{OUT}/modules/{n}.glb', [n], {}, uri='../textures/')
slots = {}
for p in P: slots.setdefault(p.slot, []).append(p.name)
json.dump({'version': 1, 'source': 'CC0 MPFB2/MakeHuman base mesh and targets; CC0 KayKit Adventurers motions via modular-knight V4; Sprite Studio citizen motions; all hair, clothing, props and textures original', 'default': 'witch', 'slots': slots, 'presets': PRE, 'required': ['head'], 'two_handed': ['Weapon_CrescentStaff', 'Weapon_Broom'],
 'body_mask': {'Body_Torso': ['torso'], 'Body_Arms': ['sleeves'], 'Body_Legs': ['legwear', 'boots']}, 'covered_by': MASKUP, 'mask_note': 'body_mask: a body region is hidden while every listed slot is filled; covered_by: a part is hidden while any listed part is worn', 'chair_seat_height': SEAT, 'expressions': EXPR, 'sockets': {'main_hand': 'tool', 'off_hand': 'offhand', 'projectile': 'nock'}, 'hair_colors': {'auburn': 'd9662a', 'raven': '2b2733', 'silver': 'c9cbd8', 'honey': 'd9a04a', 'plum': '6a2f6e'}, 'cloth_colors': {'nightshade': ['2c2833', '6a34a6'], 'crimson': ['2f2326', 'a3283a'], 'forest': ['232d27', '3f8a4c'], 'frost': ['3a4458', '7fb2d9']}, 'eye_textures': ['iris_green', 'iris_violet', 'iris_amber'],
 'clips': {n: {'duration': round(a[0], 3), 'loop': a[4]} for n, a in ANIM.items()}, 'citizen_clips': {n: {'duration': round(a[0], 3), 'loop': a[4]} for n, a in EXTRA.items()}, 'joints': r.names, 'triangles': {**TR, **{n: int(sum(len(x['I']) for x in GEO[n])) for n in allp}}, 'rest_height_m': round(float(k.b.V[:13380, 2].max()), 3)}, open(OUT + '/witch.json', 'w'), indent=1)
log('done')
cu = {}
for d in 'lr':   # finger flexion axes: across the knuckles, towards the palm
    fd, ac, pn, _ = r.palm[d]; ax = geo.unit(np.cross(fd, pn)); tx = geo.unit(np.cross(r.P[r.ix['thumb_tip_' + d]] - r.P[r.ix['thumb_' + d]], pn * 1. - ac * 1.1)); cu[d] = {f'index_{d}': (ax.tolist(), 58), f'index_tip_{d}': (ax.tolist(), 84), f'fingers_{d}': (ax.tolist(), 66), f'fingers_tip_{d}': (ax.tolist(), 88), f'thumb_{d}': (tx.tolist(), 26), f'thumb_tip_{d}': (tx.tolist(), 34)}
m = json.load(open(OUT + '/witch.json')); m['grip'] = {d: {n: {'axis': (C @ np.array(a)).round(5).tolist(), 'degrees': g} for n, (a, g) in v.items()} for d, v in cu.items()}; json.dump(m, open(OUT + '/witch.json', 'w'), indent=1); open(os.path.dirname(os.path.abspath(__file__)) + '/fingers.py', 'w').write('# generated by build.py: rest-space (Blender) flexion axis and full-grip angle per finger joint\nCURL = ' + repr(cu) + '\n')
