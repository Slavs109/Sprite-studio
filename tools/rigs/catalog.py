"""What the library offers: outfits, breeds, coats, ages and sexes. The names of breeds, coats, markings and tack come from
assets/rigs/animal_variations_v2.json; this file says what each of them looks like."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
RIGS = os.path.join(HERE, '../../assets/rigs')

COATS = {'natural': None, 'black': '4c4850', 'white': 'fffaf0', 'brown': 'a4693f', 'gray': 'a8a6ae'}
# scales: body [long, high], limb, head, neck, tail; tint: paint zone -> color; mark: color of patches and spots; parts: other layers
BREEDS = {
    'dog': {
        'corgi': {},
        'shepherd': dict(limb=[1, 1.75], body=[1, .98], head=.88, tail=[1.05, 1.1], tint=dict(coat='b8793c', belly='e8c090'), marking='saddle', mark='4a4044'),
        'retriever': dict(limb=[1, 1.6], body=[1.04, 1], head=.92, ears='flop', tint=dict(coat='f0c070', belly='fbe6c0')),
        'hound': dict(limb=[.94, 1.7], body=[1, .9], head=.86, ears='flop', tint=dict(coat='fdf0e0', belly='fff8ee'), tints={'ear_l': dict(coat='9a5a34'), 'ear_r': dict(coat='854a2a'), 'head': dict(coat='b06a3c')}, marking='patches', mark='8a5236'),
        'terrier': dict(limb=[.86, 1.25], body=[.82, .88], head=.86, tail=[.7, .8], tint=dict(coat='8c8a94', belly='e6d2b4'))},
    'cat': {
        'shorthair': {},
        'longhair': dict(body=[1.04, 1.12], head=1.04, tail=[1.45, 1.05], tint=dict(coat='f6e6d2', mark='e0b88c', belly='fffaf2')),
        'tabby': dict(tint=dict(coat='e8a050', mark='b06a28', belly='fdeacc'), marking='stripes', mark='b06a28'),
        'tuxedo': dict(tint=dict(coat='4a4650', mark='3a3640', belly='fdf8f0'))},
    'cow': {
        'holstein': dict(tint=dict(mark='4a4448', coat='fffaf2'), limb=[1, 1.12]),
        'jersey': dict(tint=dict(mark='b87a48', coat='e0b080'), body=[.94, .92], head=.94),
        'highland': dict(tint=dict(mark='b0602c', coat='cc7c3c'), parts=dict(wool='cow.fringe'), tints={'wool': dict(coat='d08844')}, horn=1.5, body=[1.02, 1.06], limb=[1.05, .92]),
        'angus': dict(tint=dict(mark='464048', coat='5a5058'), horn=0, body=[1.06, 1.04], limb=[1.04, .94])},
    'sheep': {
        'merino': dict(tint=dict(face='e0b890'), body=[1.02, 1.04]),
        'suffolk': dict(tint=dict(face='585058'), body=[1, .94], limb=[1, 1.25], parts=dict(wool=None)),
        'blackface': dict(tint=dict(face='3e383e', coat='f2e4d0'), limb=[1, 1.12])},
    'horse': {
        'draft': dict(body=[1.06, 1.14], limb=[1.3, 1], head=1.05, tint=dict(coat='a8683c', hair='4a3430')),
        'pony': dict(body=[.84, .9], limb=[.94, .66], head=1.0, neck=.88, tint=dict(coat='f4e2c8', hair='c08a50')),
        'riding': {},
        'desert': dict(body=[.96, .88], limb=[.84, 1.12], head=.88, tail=[.9, 1.1], tint=dict(coat='d8b080', hair='503830'))},
    'rabbit': {
        'lop': dict(ears='flop'),
        'upright': dict(tint=dict(coat='b08a68', belly='f4e2cc')),
        'dwarf': dict(body=[.76, .8], limb=[.8, .8], head=.92, ear=.7, tint=dict(coat='8e8a92', belly='f0eaea'))},
    'bird': {
        'chicken': {},
        'duck': dict(parts=dict(comb=None, wattle=None, beak='bird.bill'), limb=[1, .7], body=[1.08, .92], tint=dict(coat='b89a78'), tints={'head': dict(coat='3e8a5c'), 'wing_l': dict(coat='8a7460')}),
        'goose': dict(parts=dict(comb=None, wattle=None, beak='bird.bill', head='bird.head_long', eyes='bird.head_long_eye'), body=[1.14, 1.0], head=.86, limb=[1, .95]),
        'crow': dict(parts=dict(comb=None, wattle=None, beak='bird.beak_dark'), body=[1, .82], head=.86, tail=[1.35, .8], limb=[.8, .9], tint=dict(coat='52506a'), tints={'hind_l': dict(beak='605c66'), 'hind_r': dict(beak='4c4852')}),
        'pigeon': dict(parts=dict(comb=None, wattle=None, beak='bird.beak_small'), body=[.94, .82], head=.76, tail=[1.2, .8], limb=[.8, .7], tint=dict(coat='a4aabc'), tints={'head': dict(coat='6e8a9c'), 'hind_l': dict(beak='e07868'), 'hind_r': dict(beak='c06458')})},
    'dragon': {
        'forest': dict(tint=dict(coat='6a9a44', wing='b8c860')),
        'fire': {},
        'ice': dict(tint=dict(coat='78b4dc', wing='c8e8f4', belly='f0faff')),
        'earth': dict(tint=dict(coat='a47c54', wing='d8b07c', belly='ecd4a8'), body=[1.06, 1.1])},
    'wolf': {'gray': {}, 'black': dict(tint=dict(coat='565460', belly='b0a8a8')), 'white': dict(tint=dict(coat='f0f0f6', belly='ffffff')), 'red': dict(tint=dict(coat='b87850', belly='fae0c0'))},
}
SIZE = {'dog': .46, 'cat': .36, 'cow': 1.0, 'sheep': .62, 'horse': 1.12, 'rabbit': .3, 'bird': .3, 'dragon': 1.6, 'wolf': .7}
BREED_SIZE = {'shepherd': 1.18, 'retriever': 1.12, 'hound': 1.1, 'terrier': .8, 'longhair': 1.05, 'jersey': .92, 'angus': 1.04, 'draft': 1.14, 'pony': .74, 'desert': .96, 'dwarf': .72, 'duck': .95, 'goose': 1.3, 'crow': .8, 'pigeon': .66}
# how the sexes differ, beyond size
SEX = {
    'dog': dict(male=dict(size=1.05, head=1.03), female=dict(size=.96)),
    'cat': dict(male=dict(size=1.05, head=1.05), female=dict(size=.97)),
    'cow': dict(male=dict(size=1.08, horn=1.35, head=1.08, body=[1, 1.08]), female=dict(horn=.85)),
    'sheep': dict(male=dict(size=1.06, parts=dict(horn_l='sheep.horn_l', horn_r='sheep.horn_r')), female=dict()),
    'horse': dict(male=dict(size=1.04, neck=1.06), female=dict(size=.98)),
    'rabbit': dict(male=dict(head=1.05), female=dict(size=1.05, head=.97)),
    'bird': dict(male=dict(size=1.08, comb=1.25, wattle=1.35, tail=[1.35, 1.5]), female=dict(comb=.72, wattle=.7)),
    'dragon': dict(male=dict(size=1.05, wing=1.06), female=dict(size=.95, head=.95)),
    'wolf': dict(male=dict(size=1.05), female=dict(size=.95)),
}
AGES = {        # people; animals take theirs from animal_variations_v2.json
    'child': dict(body=[.7, .6], limb=[.74, .62], head=.8, speed=1.18, size=1.0),
    'teen': dict(body=[.84, .84], limb=[.84, .84], head=.92, speed=1.06, size=1.0),
    'adult': dict(),
    'elder': dict(body=[1, .96], limb=[.96, .95], stoop=9, speed=.72, hair='e8e2de'),
}
OUTFITS = {     # wardrobe pieces that exist beyond what each figure of the pack wears
    'hat': ['gear.greathelm', 'gear.flower_crown', 'gear.bandana'], 'armour': ['gear.breastplate'], 'pauldron': ['gear.pauldron_steel'], 'belt': ['gear.belt_leather', 'gear.tool_belt'],
    'apron': ['gear.apron'], 'cape': ['gear.cloak'], 'back': ['gear.backpack'], 'boots': ['gear.boots_leather'],
}
SEX_OF = {'market_woman': 'female', 'queen': 'female', 'healer': 'female'}


def build(lib):
    var = json.load(open(os.path.join(RIGS, 'animal_variations_v2.json')))
    animals = {}
    P = lib['animals']['parts']
    for sp, breeds in BREEDS.items():
        v = var['species'].get(sp, {'breeds': list(breeds), 'coat_palettes': list(COATS), 'markings': ['solid'], 'equipment': ['collar', 'harness', 'barding']})
        assert set(v['breeds']) == set(breeds), (sp, v['breeds'])
        assert set(v['coat_palettes']) <= set(COATS), sp
        gear = {'coat': {'coat': 'gear.%s_coat' % sp}, 'harness': {'harness': 'gear.%s_harness' % sp}, 'headgear': {'headgear': 'gear.straw_hat'}, 'wreath': {'headgear': 'gear.flower_wreath'}, 'tail_ribbon': {'tail_accessory': 'gear.tail_ribbon'},
                'collar': {'collar': {'cat': 'gear.bell_collar', 'cow': 'gear.cow_bell'}.get(sp, 'gear.collar')}, 'saddle': {'saddle': 'gear.saddle'}}
        if sp == 'horse':
            gear.update(halter={'halter': 'gear.halter'}, blanket={'blanket': 'gear.blanket_rear', 'blanket2': 'gear.blanket_chest'})
        if sp == 'bird':
            gear.update(leg_band={'legband': 'gear.leg_band'})
            del gear['saddle'], gear['tail_ribbon']
        if sp in ('wolf', 'dog'):
            gear['barding'] = {'plate_' + k: 'gear.plate_' + k for k in ('rump', 'thigh', 'back', 'chest')}
        if sp in ('rabbit',):
            del gear['saddle'], gear['tail_ribbon']
        assert set(v['equipment']) <= set(gear), (sp, v['equipment'])
        for g in gear.values():
            assert all(p in P for p in g.values()), g
        for b in breeds.values():
            assert all(p is None or p in P for p in b.get('parts', {}).values()), b
        clips = [c for c in ('idle', 'walk', 'run', 'eat', 'drink', 'graze', 'sit', 'play', 'sleep', 'hurt', 'attack', 'takeoff', 'fly', 'land') if c not in ('takeoff', 'fly', 'land') or sp in ('bird', 'dragon')]
        animals[sp] = {'breeds': breeds, 'coats': v['coat_palettes'], 'markings': v['markings'], 'gear': gear, 'sex': SEX[sp], 'size': SIZE[sp], 'breed_size': {b: BREED_SIZE.get(b, 1.) for b in breeds}, 'clips': clips}
    ages = {}
    for k, a in var['age_profiles'].items():
        ages[k] = dict(size=a['body_scale'], head=a['head_relative_scale'], limb=[1, a['limb_relative_scale']], speed=a.get('gait_speed', 1.15 if k == 'juvenile' else 1.))
    ages['elder']['stoop'] = 7
    ages['elder']['grey'] = .38
    H = lib['humans']['parts']
    slots = {}
    for n, p in H.items():
        s = p['slot']
        if s in ('eyes', 'mouth', 'string', 'arrow', 'fore_l', 'fore_r', 'shoe_l', 'shoe_r') or s.startswith('brow'):
            continue
        s = s[:-2] if s[:-2] in ('arm', 'leg', 'boot') and s[-2:] in ('_l', '_r') else s
        n = n[:-2] if s in ('arm', 'leg', 'boot') else n
        slots.setdefault({'arm': 'arms', 'leg': 'legs', 'boot': 'boots'}.get(s, s), [])
        q = slots[{'arm': 'arms', 'leg': 'legs', 'boot': 'boots'}.get(s, s)]
        if n not in q:
            q.append(n)
    figs = lib['humans']['figures']
    for n, f in figs.items():
        f['sex'] = SEX_OF.get(n, 'male')
        f['size'] = {'goblin': .82, 'orc': 1.12}.get(n, 1.)
        f['tool'] = {'farmer': 'gear.pitchfork', 'blacksmith': 'gear.hammer', 'adventurer': 'gear.wood_sword', 'knight': 'gear.sword', 'wizard': 'gear.magic_staff', 'healer': 'gear.healer_staff', 'goblin': 'gear.dagger', 'orc': 'gear.battle_axe', 'skeleton': 'gear.bone_sword', 'market_woman': 'gear.basket', 'archer': 'gear.bow'}.get(n)
        f['offhand'] = {'knight': 'gear.shield', 'skeleton': 'gear.round_shield'}.get(n)
        for s in list(f['slots']):
            assert f['slots'][s] in H, (n, s)
    return {'version': 1, 'coats': COATS, 'human_ages': AGES, 'animal_ages': ages, 'animals': animals, 'slots': slots, 'skin': ['fac896', 'f4b886', 'd99a6a', 'b0754c', '8a5636', '63402c'], 'hair': ['705036', '966030', 'c4582a', 'e4b45c', '3c3036', 'e8e2de'], 'cloth': ['783e32', '46689e', '4e8a4c', 'b83c34', '8a5aa8', 'd8a040', '56505c', 'ece0cc']}
