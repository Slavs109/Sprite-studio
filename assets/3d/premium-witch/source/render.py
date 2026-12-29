"""Final review renders of the shipped WitchLibrary.glb. python3 render.py OUT_DIR [blend|hero|turn|face|expr|equip|pose|gear ...]"""
import sys; from scene import *; from PIL import Image, ImageDraw, ImageFont
O = sys.argv[1]; R = O + '/renders'; os.makedirs(R, exist_ok=True); what = sys.argv[2:] or ['blend', 'hero', 'turn', 'face', 'expr', 'equip', 'pose', 'gear']; s = Show(O, res=(700, 950), samples=32); sc = bpy.context.scene
def tint(mat, h):
    for n in s.MT[mat].node_tree.nodes:
        if n.type == 'MIX' and not n.inputs[7].is_linked: n.inputs[7].default_value = (*mats.lin(h), 1)
def atlas(items, out, cols, res, title):
    sc.render.resolution_x, sc.render.resolution_y = res; fs = []; ft = ImageFont.load_default(26)
    for i, (label, fn) in enumerate(items):
        fn(); f = f'/tmp/r_{i}.png'; rk.shot(f); im = Image.open(f).convert('RGB'); d = ImageDraw.Draw(im); w = d.textlength(label, font=ft); d.text(((im.width - w) / 2, im.height - 44), label, font=ft, fill=(235, 228, 240)); im.save(f); fs.append(f)
    rk.sheet(fs, f'{R}/{out}', cols)
def V(pre, clip=None, t=.4, yaw=22, z=.70, dist=4.2, exp=None, grip=None, lens=85, pitch=3):
    def f(): s.preset(pre) if isinstance(pre, str) else s.wear(pre); s.pose(clip, t, grip=grip, exp=exp); rk.cam(yaw, (0, 0, z), dist, lens, pitch)
    return f
if 'blend' in what:
    s.preset('witch'); s.pose('idle_staff', .3); rk.cam(22, (0, 0, .70), 4.2, 85, 3)
    for a in bpy.data.actions: a.use_fake_user = True
    os.makedirs(O + '/source', exist_ok=True); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=O + '/source/Witch.blend', compress=True)
if 'hero' in what:
    sc.render.resolution_x, sc.render.resolution_y = 1200, 1600; sc.cycles.samples = 64; V('witch', 'idle_staff', .3, 20, .72, 4.15)(); s.pose('idle_staff', .3, exp={'smirk': .35}); rk.shot(R + '/hero.png'); sc.cycles.samples = 32
bare = [x for x in s.man['presets']['witch'] if not x.startswith('Weapon')]
if 'turn' in what: atlas([(l, V(bare, None, 0, y, .69, 4.0)) for l, y in (('Front', 0), ('Three-quarter', 35), ('Side', 90), ('Back three-quarter', 145), ('Back', 180))], 'turnaround_atlas.png', 5, (620, 900), '')
if 'face' in what: sc.render.resolution_x, sc.render.resolution_y = 1200, 1200; sc.cycles.samples = 56; V(bare, None, 0, 14, .965, 1.42, exp={'smirk': .3})(); rk.shot(R + '/face_closeup.png'); sc.cycles.samples = 32
if 'expr' in what: atlas([(l, V(bare, 'idle', .1, 78 if l == 'Side' else 12, .965, 1.32, exp=e)) for l, e in (('Neutral', {}), ('Happy', {'happy': 1}), ('Angry', {'angry': 1}), ('Surprised', {'surprised': 1}), ('Combat-ready', {'combat': 1}), ('Blink', {'blink_l': 1, 'blink_r': 1}), ('Wink', {'smirk': 1, 'blink_l': 1}), ('Side', {}))], 'expression_atlas.png', 4, (560, 600), '')
if 'pose' in what: atlas([(l, V(*a)) for l, a in (('Neutral A-pose', (bare, None, 0, 22)), ('Combat', ('battle_witch', 'idle_combat', .5, 25)), ('Two-handed cast', ('witch', 'cast_2h', .5, 25)), ('One-handed cast', ('witch_spellbook', 'cast_1h', .5, 25)), ('Summon', ('witch_spellbook', 'summon', .5, 12)), ('Run', ('witch', 'run', .1, 50)), ('Staff spin', ('witch', 'melee_2h_spin', .55, 25, .68, 4.6)), ('Dodge', ('witch', 'dodge_left', .45, 25, .60, 4.6)), ('Spellbook', ('witch_spellbook', 'idle_spellbook', .3, 15)), ('Broom ride', ('witch_broom', 'broom_ride', .4, 48, .84, 4.8, {'happy': .8})))], 'pose_atlas.png', 5, (620, 820), '')
if 'equip' in what:
    I = [(n.replace('_', ' ').title(), V(n, c, .35, y)) for n, c, y in (('witch', 'idle_staff', 20), ('witch_spellbook', 'idle_spellbook', 20), ('witch_traveller', 'walk_staff', 25), ('moon_warden', 'block_idle', 15), ('battle_witch', 'idle_combat', 25), ('witch_broom', 'idle', 25))]
    def rc(h, c, a, f):
        def g(): tint('hair', h); tint('brow', h); tint('robe', c); tint('accent', a); tint('accent2', a); f()
        return g
    I += [('Star Seer · silver / frost', rc('c9cbd8', '3a4458', '7fb2d9', V('star_seer', 'idle_spellbook', .3, 20))), ('Recolour · raven / crimson', rc('2b2733', '2f2326', 'a3283a', V('witch', 'idle_staff', .3, 20)))]
    atlas(I, 'equipment_atlas.png', 4, (620, 820), ''); tint('hair', mats.T['hair'][1]); tint('brow', mats.T['brow'][1]); [tint(k, mats.T[k][1]) for k in ('robe', 'accent', 'accent2')]
if 'gear' in what:
    def one(n):
        def f():
            s.wear([n]); s.mesh[n].hide_render = False; s.pose(None, 0); o = s.mesh[n]; P = np.array([o.matrix_world @ v.co for v in o.data.vertices]); a, b = P.min(0), P.max(0); c = (a + b) / 2; r = max(np.linalg.norm(b - a), .12); rk.cam(28, tuple(map(float, c)), float(r) * 3.5, 85, 10)
        return f
    N = [n for n in s.mesh if not n.startswith('Body') and n != 'Legwear_StockingTops']; atlas([(n.split('_', 1)[1] if '_' in n else n, one(n)) for n in N], 'module_atlas.png', 6, (400, 420), '')
