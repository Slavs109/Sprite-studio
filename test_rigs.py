"""The rig library as data: the originals untouched, and every layer, mesh and pivot sound. Needs only Pillow."""
import hashlib, json, os, unittest
from PIL import Image, ImageChops

ROOT = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.join(ROOT, 'assets/medieval-paper-craft')
DATA = os.path.join(ROOT, 'rig-preview/addons/sprite_rigs/data')


def read(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


class RigTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lib, cls.clips, cls.cat, cls.rigs = (read(os.path.join(DATA, n + '.json')) for n in ('library', 'clips', 'catalog', 'skeletons'))
        cls.atlas = {k: Image.open(os.path.join(DATA, cls.lib[k]['atlas'])).convert('RGBA') for k in ('humans', 'animals')}

    def parts(self):
        for k in ('humans', 'animals'):
            for n, p in self.lib[k]['parts'].items():
                yield k, n, p

    def test_originals_unchanged(self):
        with open(os.path.join(ROOT, 'tools/rigs/originals.sha256'), encoding='utf-8') as f:
            want = dict(reversed(l.split()) for l in f if l.strip())
        self.assertEqual(len(want), 139)
        for n, h in want.items():
            with open(os.path.join(PACK, n), 'rb') as f:
                self.assertEqual(hashlib.sha256(f.read()).hexdigest(), h, n)

    def test_atlas(self):
        for k, im in self.atlas.items():
            self.assertEqual(list(im.size), self.lib[k]['size'])
            self.assertLessEqual(max(im.size), 4096, 'more than a phone takes')
            taken, seen = Image.new('L', im.size), set()
            for n, p in self.lib[k]['parts'].items():
                w, h = p['box'][2:]
                for x, y in [p['uv']] + list(p['zones'].values()):
                    if (x, y, w, h) in seen:        # the same picture, used twice
                        continue
                    seen.add((x, y, w, h))
                    self.assertTrue(x >= 0 and y >= 0 and x + w <= im.width and y + h <= im.height, n)
                    r = (x, y, x + w, y + h)
                    self.assertIsNone(taken.crop(r).getbbox(), n + ' lies on another part')
                    taken.paste(255, r)

    def test_layers_are_cut_out(self):
        for k, n, p in self.parts():
            x, y = p['uv']
            w, h = p['box'][2:]
            a = self.atlas[k].crop((x, y, x + w, y + h)).getchannel('A')
            self.assertGreater(a.histogram()[255], 12, n + ' is empty')
            if w * h > 900:
                self.assertGreater(a.histogram()[0], 0, n + ' has no transparent ground')

    def test_meshes(self):
        for k, n, p in self.parts():
            count = len(p['v']) // 2
            self.assertEqual(sum(g[2] for g in p['g']), count, n)
            self.assertEqual(len(p['i']) % 3, 0, n)
            self.assertTrue(all(0 <= i < count for i in p['i']), n)
            x, y, w, h = p['box']
            self.assertTrue(all(x - 1 <= a <= x + w + 1 for a in p['v'][::2]) and all(y - 1 <= b <= y + h + 1 for b in p['v'][1::2]), n)

    def test_pivots(self):
        """A limb turns about a point on it; what is worn may hang a little beside the neck or hip it is fixed to."""
        for k, n, p in self.parts():
            self.assertIn(p['on'], p['at'], n)
            x, y, w, h = p['box']
            px, py = p['at'][p['on']]
            far = max(x - px, px - x - w, y - py, py - y - h, 0)
            limb = not (k == 'humans' and p['slot'].startswith('ear')) and p['slot'].split('_')[0] in ('arm', 'fore', 'leg', 'shoe', 'hind', 'front', 'head', 'face', 'tail', 'wing', 'ear', 'horn', 'tool')
            self.assertLessEqual(far, 14 if limb else 70, '%s hangs %d px beside itself' % (n, far))

    def test_bones_exist(self):
        extra = {'tool', 'offhand', 'nock', 'arrow', 'mouth', 'fold_l'}
        human = {b[0] for b in self.rigs['citizen']} | extra
        beast = extra.union(*({b[0] for b in v} for k, v in self.rigs.items() if k != 'citizen'))
        for k, n, p in self.parts():
            for g in p['g']:
                self.assertTrue(set(g[:2]) <= (human if k == 'humans' else beast), (n, g))

    def test_who_there_is(self):
        self.assertEqual(len(self.lib['humans']['figures']), 16)
        var = read(os.path.join(ROOT, 'assets/rigs/animal_variations_v2.json'))
        for sp, v in var['species'].items():
            c = self.cat['animals'][sp]
            self.assertEqual(set(v['breeds']), set(c['breeds']))
            self.assertTrue(set(v['equipment']) <= set(c['gear']))
            self.assertEqual(set(c['sex']), {'male', 'female'})
        self.assertEqual(set(var['age_profiles']), set(self.cat['animal_ages']))
        ids = {k: set(self.lib[k]['parts']) for k in ('humans', 'animals')}
        for k in ids:
            for n, f in self.lib[k]['figures'].items():
                self.assertTrue(set(f['slots'].values()) <= ids[k], n)
        for s, l in self.cat['slots'].items():
            for p in l:
                self.assertTrue({p, p + '_l'} & ids['humans'], p)
        for sp in self.cat['animals'].values():
            for g in sp['gear'].values():
                self.assertTrue(set(g.values()) <= ids['animals'], g)

    def test_every_master_activity_is_animated(self):
        have = set(self.clips['humans']['clips'])
        self.assertGreaterEqual(len(have), 30)
        for k in ('humans', 'animals'):
            for n, c in self.clips[k]['clips'].items():
                moving = [ch for ch, v in c['ch'].items() if len({q[1] for q in v}) > 1]
                self.assertGreaterEqual(len(moving), 3 if c.get('still') else 5, n + ' hardly moves')

    def test_looks_like_the_original(self):
        """The layers of a figure, laid on each other as cut, cover the painting they were cut from."""
        cells = {n: Image.open(os.path.join(PACK, a['file'])).convert('RGBA') for n, a in self.sources().items()}
        for n, src in cells.items():
            a = self.sources()[n]
            x, y, w, h = a['hitbox']
            k = min(236 / h, 246 / w)
            cut = src.crop((x - 3, y - 3, x + w + 3, y + h + 3))
            cut = cut.resize((round(cut.width * k), round(cut.height * k)), Image.LANCZOS)
            foot = (a['pivot_px'][0] - x + 3) * k
            want = Image.new('RGBA', (256, 256))
            want.paste(cut, (round(min(max(127 - foot, 2), 252 - cut.width)), round(241 - (h + 3) * k)))
            f = self.lib['humans']['figures'][n]
            P = self.lib['humans']['parts']
            ids = [i for i in f['slots'].values() if i.startswith(n + '.') and not i.startswith(n + '.leg') and '.arm_r' not in i]
            for i in list(ids):
                ids += P[i].get('with', {}).values()
            got = Image.new('RGBA', (256, 256))
            for i in sorted(ids, key=lambda i: P[i]['z']):
                p = P[i]
                bx, by, bw, bh = p['box']
                u = p['uv']
                piece = Image.new('RGBA', (256, 256))
                piece.paste(self.atlas['humans'].crop((u[0], u[1], u[0] + bw, u[1] + bh)), (bx, by))
                got = Image.alpha_composite(got, piece)
            area = (20, 8, 236, 150)
            m = [q.getchannel('A').crop(area).point(lambda v: 255 if v > 127 else 0) for q in (want, got)]
            both = ImageChops.multiply(*m).histogram()[255]
            self.assertGreater(both / m[0].histogram()[255], .8, n)

    def test_dyes_reach_the_whole_garment(self):
        """Hats, beards and hair take a new color all over, not in patches."""
        P = self.lib['humans']['parts']
        for n, p in P.items():
            who, slot = n.split('.', 1)
            if slot not in ('hat', 'beard', 'hairback') or n == 'blacksmith.hat' or who in ('gear', 'king', 'queen', 'knight'):      # metal and glass stay as they are
                continue
            zone = 'hair' if slot != 'hat' else [z for z in p['zones'] if z in ('hat', 'cloth')][0]
            w, h = p['box'][2:]
            u, z = p['uv'], p['zones'][zone]
            im = self.atlas['humans']
            own, dye = im.crop((u[0], u[1], u[0] + w, u[1] + h)), im.crop((z[0], z[1], z[0] + w, z[1] + h))
            a, b = ([q[i:i + 4] for i in range(0, len(q), 4)] for q in (own.tobytes(), dye.tobytes()))      # the same in every Pillow
            lit = [i for i, c in enumerate(a) if c[3] > 200 and max(c[:3]) > 80 and not (slot == 'hat' and (c[0] > 200 and c[2] < 110 and who != 'farmer' or who == 'healer' and c[1] < c[0] * .6)) and not (slot == 'beard' and c[0] > 225 and c[0] - c[2] > 70)]      # nor trimmings, nor skin
            done = sum(b[i][3] > 100 for i in lit) / len(lit)
            self.assertGreater(done, .8, n)

    def sources(self):
        man = read(os.path.join(PACK, 'manifest.json')) if os.path.exists(os.path.join(PACK, 'manifest.json')) else None
        assert man, 'no manifest'
        items = man['assets'] if isinstance(man, dict) else man
        by = {a.get('id', a.get('name')): a for a in items}
        return {n: by[n] for n in self.lib['humans']['figures'] if n in by}


if __name__ == '__main__':
    unittest.main()
