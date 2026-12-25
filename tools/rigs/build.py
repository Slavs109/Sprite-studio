"""Builds the rig library: cuts the paintings into layers, hangs every layer on the bones of the master rigs and packs the
result into two atlases and library.json.   python3 build.py [OUT_DIR]
A part knows the socket it hangs by ("on"), the sockets it brings along, and a mesh whose vertices are sorted by bone. The
skeleton of a figure is whatever the sockets of the parts it wears add up to, so every torso, head, arm and leg fits every other."""
import json, os, shutil, sys
import cv2
import numpy as np
from PIL import Image
import cutting as C
import humans
import animals
import gear
import clips
import catalog

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '../../rig-preview/addons/sprite_rigs/data')


def cut_figure(name, f, cellname=None):
    src = C.cell(cellname or name)
    if 'strings' in f:          # a bowstring painted across the body
        w = np.zeros((256, 256), np.uint8)
        for a, b in f['strings']:
            cv2.line(w, a, b, 255, 9)
        w[src[..., 3] < 200] = 0
        src[..., :3] = cv2.inpaint(src[..., :3].copy(), w, 5, cv2.INPAINT_TELEA)
    outline = {k: v['poly'] for k, v in f['layers'].items()}
    outline.update(f.get('extra', {}))
    layers = {}
    for k, v in f['layers'].items():
        o = dict(v)
        o['holes'] = [(outline[u[0]], u[1]) if isinstance(u, tuple) else outline[u] for u in o.pop('under', [])]
        layers[k] = C.layer(src, o.pop('poly'), **o)
    return {'cell': cellname or name, 'layers': layers, 'joints': dict(f['joints'])}


def cut_humans():
    return {n: cut_figure(n, f) for n, f in humans.F.items()}


def cut_animals():
    return {n: cut_figure(n, f, f.get('cell')) for n, f in animals.F.items()}


# --- paint -------------------------------------------------------------------------------------------------------------
def repaint(im, refs, cols):
    """Gives zones of a layer another color, keeping light, shade and ink. cols: {zone: color}"""
    m = C.sort_paint(im, {k.lstrip('_'): v for k, v in refs.items()})
    out = im.astype(np.float32)
    for k, c in cols.items():
        if k not in m:
            continue
        t = C.tint_layer(im, m[k])
        if t is None:
            continue
        a = np.clip(t[..., 3:] / np.maximum(im[..., 3:], 1), 0, 1)
        out[..., :3] = out[..., :3] * (1 - a) + t[..., :3] / 255. * np.array(c, np.float32) * a
    return out.clip(0, 255).astype(np.uint8)


def shade(im, k=.72):
    im = im.copy()
    im[..., :3] = (im[..., :3] * k).astype(np.uint8)
    return im


def stretch(im, y0, y1, k):
    """Makes the rows between y0 and y1 longer, upwards; what is above moves up."""
    m = np.arange(C.N, dtype=np.float32)
    src = np.where(m > y1, m, np.where(m > y1 - (y1 - y0) * k, y1 - (y1 - m) / k, m + (y1 - y0) * (k - 1)))
    mx, my = np.meshgrid(np.arange(C.N, dtype=np.float32), src.astype(np.float32))
    pre = im.astype(np.float32)
    pre[..., :3] *= pre[..., 3:] / 255
    q = cv2.remap(pre, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    q[..., :3] = np.where(q[..., 3:] > 0, q[..., :3] * 255 / np.maximum(q[..., 3:], 1e-3), C.INK)
    return q.clip(0, 255).astype(np.uint8)


def knee(a, k, f):
    """The knee halfway between hip and ankle, as far to its side as it was painted; a shorter shin would whip about."""
    a, k, f = (np.array(p, float) for p in (a, k, f))
    d = (f - a) / np.hypot(*(f - a))
    n = np.array((-d[1], d[0]))
    return tuple((a + f) / 2 + n * ((k - a) @ n))


def split_joint(im, a, j, c, shift=0., low=False):
    """Cuts a limb at a joint for a clean bend: the upper piece lies on the lower one, whose end is rounded off under it."""
    a, j, c = (np.array(p, float) for p in (a, j, c))
    d = (j - a) / np.hypot(*(j - a)) + (c - j) / np.hypot(*(c - j))
    d /= np.hypot(*d)
    y, x = np.mgrid[0:C.N, 0:C.N].astype(np.float32)
    s = (x - j[0]) * d[0] + (y - j[1]) * d[1] - shift
    side = (x - j[0]) * -d[1] + (y - j[1]) * d[0]
    solid = im[..., 3] > 128
    row = solid & (np.abs(s) < 1.2) & (np.abs(side) < 45)
    lo, hi = side[row].min(), side[row].max()
    mid, r = (lo + hi) / 2, (hi - lo) / 2 - 1.
    q = j + d * shift + np.array((-d[1], d[0])) * mid
    room = (-s[solid].min()) - 2 if low else r        # over a foot the round end stays well above the sole
    flat = max(1., r / max(room, 2.))
    dist = np.hypot(side - mid, s * flat)
    up, down = im.copy(), im.copy()
    up[..., 3] = (up[..., 3] * np.clip((2.5 - s) / 2.5, 0, 1)).astype(np.uint8)
    cap = (s < 1) & (dist < r)
    rgb = down[..., :3].astype(np.float32)
    good = solid & (s > 4) & (rgb.max(-1) > 95) & (s < 18)
    if good.any():
        good &= rgb.sum(-1) >= np.percentile(rgb.sum(-1)[good], 45)
    rgb = C.spread(rgb, good, cap, 1.) if good.any() else rgb
    ink = cap & (np.hypot((side - mid) / (r - 4.6), s / max(1., r / flat - 4.6)) > 1)
    rgb[ink] = C.INK
    down[..., :3] = rgb.clip(0, 255)
    down[..., 3] = np.where(s < 1, np.clip(r - dist, 0, 1) * 255, down[..., 3]).astype(np.uint8)
    return up, down


# --- meshes ------------------------------------------------------------------------------------------------------------
def box(im):
    ys, xs = np.nonzero(im[..., 3] > 6)
    return max(0, xs.min() - 1), max(0, ys.min() - 1), min(C.N, xs.max() + 2), min(C.N, ys.max() + 2)


def chain(bones, at, r):
    """Which bone holds a point: the chain is cut at each joint along the bisector; a strip of 2r around it goes half and half."""
    J = [np.array(at[b], float) for b in bones]

    def f(v):
        for i in range(len(J) - 1, 0, -1):
            d = J[i] - J[i - 1]
            d /= max(1e-6, np.hypot(*d))
            if i + 1 < len(J):
                e = J[i + 1] - J[i]
                d = d + e / max(1e-6, np.hypot(*e))
            d /= max(1e-6, np.hypot(*d))
            s = float((v - J[i]) @ d)
            if s > r:
                return bones[i], bones[i]
            if s > -r:
                return bones[i - 1], bones[i]
        return bones[0], bones[0]
    return f


def legrule(bones, at):
    """A leg is cut level: thigh, shin, foot; so the sole stays in one piece."""
    k, f = at[bones[1]][1], at[bones[1]][1] * .4 + at[bones[2]][1] * .6

    def r(v):
        y = v[1]
        return (bones[0],) * 2 if y < k - 3 else (bones[0], bones[1]) if y < k + 3 else (bones[1],) * 2 if y < f - 3 else (bones[1], bones[2]) if y < f + 2 else (bones[2],) * 2
    return r


def mesh(im, rule, step):
    x0, y0, x1, y1 = box(im)
    if step is None:
        P, T = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], [0, 1, 2, 0, 2, 3]
    else:
        nx, ny = max(1, round((x1 - x0) / step)), max(1, round((y1 - y0) / step))
        X, Y = np.round(np.linspace(x0, x1, nx + 1)).astype(int), np.round(np.linspace(y0, y1, ny + 1)).astype(int)
        P, T, ids = [], [], {}

        def at(i, j):
            if (i, j) not in ids:
                ids[i, j] = len(P)
                P.append((int(X[i]), int(Y[j])))
            return ids[i, j]
        for j in range(ny):
            for i in range(nx):
                if (im[Y[j]:Y[j + 1], X[i]:X[i + 1], 3] > 6).any():
                    a, b, c, d = at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)
                    T += [a, b, c, a, c, d] if (i + j) % 2 else [a, b, d, b, c, d]
    keys = [rule(np.array(p, float)) for p in P]
    order = sorted(range(len(P)), key=lambda i: keys[i])
    new = {o: n for n, o in enumerate(order)}
    g = []
    for o in order:
        if g and tuple(g[-1][:2]) == tuple(keys[o]):
            g[-1][2] += 1
        else:
            g.append([*keys[o], 1])
    return {'box': [int(v) for v in (x0, y0, x1 - x0, y1 - y0)], 'v': [int(c) for o in order for c in P[o]], 'g': g, 'i': [new[t] for t in T]}


def paints(paint, slot):
    """The paints that can be on this part at all. Without this, the brown of boots and trousers claims half the hair."""
    if not paint:
        return paint
    if slot == 'hat':
        shade = 'cloth' if paint.get('hat', 0) == paint.get('cloth', 1) or 'hat' not in paint else 'hat'
        return {k: v for k, v in paint.items() if k == shade or k in ('_gold', '_steel', '_band', '_red')}
    keep = {'face': ('skin', 'hair', '_steel', '_bone'), 'beard': ('skin', 'hair'), 'hairback': ('hair',)}.get(slot)
    return {k: v for k, v in paint.items() if k in keep} if keep else paint


class Library:
    def __init__(self):
        self.parts, self.pics = {}, {}

    def add(self, name, im, slot, z, on, bones, sockets=None, step=None, r=4, paint=None, zones=None, rule=None, fit=None, extra=None):
        """bones: a name, or a chain of names whose sockets (own, in cell coordinates) say where the layer bends."""
        s = {k: [round(float(c), 1) for c in v] for k, v in (sockets or {}).items()}
        ch = bones if isinstance(bones, list) else [bones]
        assert on in s, (name, on)
        m = mesh(im, rule or (chain(ch, s, r) if len(ch) > 1 else lambda v: (ch[0], ch[0])), step)
        p = {'slot': slot, 'z': z, 'on': on, 'at': s, **m}
        x, y, w, h = m['box']
        self.pics[name, ''] = im[y:y + h, x:x + w]
        zs = []
        paint = paints(paint, slot) if name.split('.')[0] in humans.F else paint
        masks = C.sort_paint(im, paint) if paint else {}
        if slot == 'face' and {'skin', 'hair'} <= set(masks) and name.split('.')[0] in humans.F:
            C.settle(masks)
        for k, q in masks.items():
            t = C.tint_layer(im, q)
            if t is not None:
                zs.append((k, t))
        for k, t in zs + list((zones or {}).items()):
            self.pics[name, k] = t[y:y + h, x:x + w]
        p['zones'] = {k: None for k, _ in zs + list((zones or {}).items())}
        if fit:
            p['fit'] = fit
        if extra:
            p.update(extra)
        assert name not in self.parts, name
        self.parts[name] = p

    def pack(self, path, width=2048):
        """Shelves, tallest first, 4 px apart; identical pictures share a place."""
        seen, todo = {}, []
        for key, im in self.pics.items():
            h = (im.shape, im.tobytes())
            if h in seen:
                seen[h].append(key)
            else:
                seen[h] = [key]
                todo.append((h, im))
        todo.sort(key=lambda t: (-t[1].shape[0], -t[1].shape[1]))
        shelves, H, place = [], 2, {}
        for h, im in todo:
            ph, pw = im.shape[0] + 4, im.shape[1] + 4
            for s in shelves:
                if s[2] >= ph and s[1] + pw <= width:
                    break
            else:
                s = [H, 2, ph]
                shelves.append(s)
                H += ph
            place[h] = (s[1], s[0])
            s[1] += pw
        H = -(-H // 4) * 4
        A = np.zeros((H, width, 4), np.uint8)
        for h, im in todo:
            x, y = place[h]
            A[y:y + im.shape[0], x:x + im.shape[1]] = im
            for name, zone in seen[h]:
                if zone:
                    self.parts[name]['zones'][zone] = [x, y]
                else:
                    self.parts[name]['uv'] = [x, y]
        # colors run on under the clear pixels, so filtering finds no dark or light seam
        a = A[..., 3] > 0
        _, lb = cv2.distanceTransformWithLabels((~a).astype(np.uint8), cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL)
        tab = np.zeros((lb.max() + 1, 3), np.uint8)
        tab[lb[a]] = A[a][:, :3]
        near = cv2.dilate(a.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
        A[..., :3] = np.where((~a & near)[..., None], tab[lb], A[..., :3])
        A[~near] = 0
        Image.fromarray(A).save(path, optimize=True)
        return [width, H]


# --- people ------------------------------------------------------------------------------------------------------------
def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def put(p, d):
    return (p[0] + d[0], p[1] + d[1])


ZH = dict(cape=0, hairback=2, back=4, leg_r=10, boot_r=11, leg_l=12, boot_l=13, torso=20, apron=21, belt=22, armour=23, scarf=24, mantle=26, pouch=28,
          arm_l=30, offhand=31, pauldron=32, ear_r=40, face=41, eyes=42, mouth=43, brows=43, beard=44, hat=45, ear_l=46, tool=50, string=49, arrow=51, arm_r=52)


def build_humans(H, L):
    figs = {}
    for n, f in humans.F.items():
        ls, j, paint = H[n]['layers'], H[n]['joints'], f['paint']
        j.setdefault('shoulder_r', (2 * j['neck'][0] - j['shoulder_l'][0], j['shoulder_l'][1] - 6))
        legsrc = f.get('legs')
        lj = H[legsrc]['joints'] if legsrc else j
        pelvis = lerp(j['hip_l'], j['hip_r'], .5)
        neck = j['neck']
        robe = 'skirt' in j
        sp = lambda t: lerp(pelvis, neck, t)
        sk = j.get('skirt', pelvis)
        body = {'pelvis': pelvis, 'spine_lower': sp(.22), 'spine_upper': sp(.45), 'chest': sp(.62), 'neck': neck, 'waist': sp(.24),
                'clavicle_l': lerp(j['shoulder_l'], neck, .55), 'clavicle_r': lerp(j['shoulder_r'], neck, .55),
                'upper_arm_l': j['shoulder_l'], 'upper_arm_r': j['shoulder_r'], 'thigh_l': j['hip_l'], 'thigh_r': j['hip_r'],
                'cape_upper': j.get('cape', put(neck, (-20, 12))), 'coat_l': (j['hip_l'][0] - 6, sk[1] + 6), 'skirt_front': (pelvis[0], sk[1] + 6), 'coat_r': (j['hip_r'][0] + 6, sk[1] + 6)}
        trunk = chain(['pelvis', 'spine_lower', 'chest'], body, 5)
        if robe:
            a, b = (body['coat_l'][0] * .4 + pelvis[0] * .6), (body['coat_r'][0] * .4 + pelvis[0] * .6)

            def rule(v, a=a, b=b, y=sk[1] + 6, t=trunk):
                k = 'coat_l' if v[0] < a else 'coat_r' if v[0] > b else 'skirt_front'
                return t(v) if v[1] < y - 8 else ('pelvis', k) if v[1] < y + 10 else (k, k)
        else:
            rule = trunk
        L.add(n + '.torso', ls['torso'], 'torso', ZH['torso'], 'pelvis', 'pelvis', body, 15, paint=paint, rule=rule, extra={'robe': robe, 'width': round(j['shoulder_r'][0] - j['shoulder_l'][0], 1)})
        fig = {'torso': n + '.torso'}

        # legs
        for s in 'lr':
            src = H[legsrc]['layers'] if legsrc else ls
            im = src.get('leg_' + s)
            js = {k: lj.get(k + '_' + s) for k in ('hip', 'knee', 'foot')}
            if im is None:                          # the orc hides one leg behind the axe
                d = (lj['hip_r'][0] - lj['hip_l'][0], 0)
                im, js = shade(src['leg_l'], .9), {k: lj[k + '_l'] for k in js}
            pt = humans.F[legsrc]['paint'] if legsrc else paint
            if not legsrc:
                js['foot'] = lerp(js['knee'], js['foot'], .35)       # a boot turns at its top
                js['knee'] = knee(js['hip'], js['knee'], js['foot'])
                s1 = {'thigh_' + s: js['hip'], 'shin_' + s: js['knee'], 'foot_' + s: js['foot'], 'toe_' + s: put(js['foot'], (14, 4))}
                boot, shank = split_joint(im, (js['foot'][0], js['foot'][1] + 20), js['foot'], (js['foot'][0], js['foot'][1] - 20), low=True)
                L.add(n + '.leg_' + s, shank, 'leg_' + s, ZH['leg_' + s], 'thigh_' + s, 0, s1, 9, paint=pt, rule=legrule(['thigh_' + s, 'shin_' + s, 'foot_' + s], {**s1, 'foot_' + s: (0, 400)}))
                L.add(n + '.shoe_' + s, boot, 'shoe_' + s, ZH['leg_' + s] + .5, 'foot_' + s, 'foot_' + s, {'foot_' + s: js['foot']}, paint=pt)
                L.parts[n + '.leg_' + s]['with'] = {'shoe_' + s: n + '.shoe_' + s}
            fig['leg_' + s] = (legsrc or n) + '.leg_' + s

        # arms: the near one was painted whole; the far one is its mirror image, a little darker
        donor = 'villager' if f.get('arm_r') == 'villager' else n
        recol = {}
        if 'arms' in f:
            donor, recol = f['arms']
        for s in 'lr':
            an, cols = (n, {}) if ('arms' not in f and s == 'l') else (donor, recol)
            dj, im, pt = H[an]['joints'], H[an]['layers']['arm_l'], humans.F[an]['paint']
            if cols:
                im = repaint(im, pt, cols)
                pt = dict(pt)
                for k, c in cols.items():
                    key = k if k in pt else '_' + k
                    pt[key] = [tuple(c), tuple(v * .62 for v in c)]
                if n in ('merchant', 'king', 'healer', 'elder'):
                    pt = {('cloth' if k.lstrip('_') in cols and k.lstrip('_') != 'gold' else k): v for k, v in pt.items() if k.lstrip('_') != 'cloth' or 'cloth' in cols}
            js = [dj['shoulder_l'], dj['elbow_l'], dj['hand_l']]
            if s == 'r':
                im = shade(C.warp(im, (128, 128), (128, 128), flip=True), .94)
                js = [(256 - p[0], p[1]) for p in js]
            s1 = {'upper_arm_' + s: js[0], 'forearm_' + s: js[1], 'hand_' + s: js[2]}
            s1['thumb_' + s] = s1['fingers_' + s] = put(js[2], (0, 6))
            s1['tool' if s == 'r' else 'offhand'] = put(js[2], (0, 1))
            bare = an == 'blacksmith'       # no sleeve to hide the elbow: the forearm lies on top
            if bare:
                low, up = split_joint(im, js[2], js[1], js[0], -3)
            else:
                up, low = split_joint(im, js[0], js[1], js[2], humans.CUFF.get(an, 0))
            L.add(n + '.arm_' + s, up, 'arm_' + s, ZH['arm_' + s] + (.0 if bare else .5), 'upper_arm_' + s, 'upper_arm_' + s, s1, paint=pt)
            L.add(n + '.fore_' + s, low, 'fore_' + s, ZH['arm_' + s] + (.5 if bare else .0), 'forearm_' + s, ['forearm_' + s, 'hand_' + s], {k: s1[k] for k in ('forearm_' + s, 'hand_' + s)}, 9, 2, paint=pt)
            L.parts[n + '.arm_' + s]['with'] = {'fore_' + s: n + '.fore_' + s}
            fig['arm_' + s] = n + '.arm_' + s

        # head: everything on it hangs by the middle of the eyes
        e = j['eyes']
        face, eyes = C.eyes_of(ls['face'], f['eyes']) if f['eyes'] else (ls['face'], [])
        hs = {'neck': neck, 'head': put(neck, (0, -4)), 'eyes': e, 'jaw': put(e, (0, 22)), 'mouth': put(e, (6, 25)), 'hair_front': put(e, (0, -34)), 'hair_back': put(e, (-44, 6)),
              'eye_l': eyes[0][1] if eyes else put(e, (-14, 0)), 'eye_r': eyes[1][1] if eyes else put(e, (14, 0))}
        hs['brow_l'], hs['brow_r'] = put(hs['eye_l'], (0, -21)), put(hs['eye_r'], (0, -21))
        L.add(n + '.face', face, 'face', ZH['face'], 'neck', 'head', hs, paint=paint)
        fig['face'] = n + '.face'
        if eyes:
            two = C.over(eyes[0][0], eyes[1][0])
            mid = (hs['eye_l'][0] + hs['eye_r'][0]) / 2
            # two quads in one part, one for each eye
            m0, m1 = mesh(eyes[0][0], lambda v: ('eye_l', 'eye_l'), None), mesh(eyes[1][0], lambda v: ('eye_r', 'eye_r'), None)
            L.add(n + '.eyes', two, 'eyes', ZH['eyes'], 'eyes', 'eye_l', {'eyes': e})
            L.parts[n + '.eyes'].update(v=m0['v'] + m1['v'], g=[['eye_l', 'eye_l', 4], ['eye_r', 'eye_r', 4]], i=m0['i'] + [i + 4 for i in m1['i']])
            fig['eyes'] = n + '.eyes'
        if n == 'farmer':       # only the end of his cloak shows in the painting; the rest is behind the arm
            up = C.shape([((112, 68, 44), [(96, 118), (150, 118), (150, 170), (104, 214), (70, 230), (30, 206), (30, 188), (56, 152)]), ((88, 52, 36), [(120, 122), (148, 122), (148, 168), (104, 210), (84, 214), (96, 160)])])
            ls['cape'] = C.over(up, ls['cape'])
        neckbound = dict(scarf='chest', mantle='chest', back='chest', cape='cape')
        for k, im in ls.items():
            if k in ('torso', 'face', 'arm_l', 'arm_r', 'leg_l', 'leg_r', 'tool', 'basket', 'offhand'):
                continue
            if k in ('hat', 'beard', 'ear_l', 'ear_r'):
                b = {'hat': 'head', 'beard': 'jaw', 'ear_l': 'head', 'ear_r': 'head'}[k]
                L.add(n + '.' + k, im, k, ZH[k], 'eyes', b, {'eyes': e}, paint=paint)
            elif k == 'hairback':
                L.add(n + '.hairback', im, k, ZH[k], 'eyes', 'hair_back', {'eyes': e}, paint=paint)
            elif k in ('cape', 'mantle'):
                top = body['cape_upper']
                cs = {'neck': neck, 'cape_upper': top, 'cape_lower': put(top, (-8, 44))}
                L.add(n + '.' + k, im, k, ZH[k], 'neck', ['cape_upper', 'cape_lower'] if k == 'cape' else ['chest', 'cape_lower'], {**cs, 'chest': body['chest']} if k == 'mantle' else cs, 15, 8, paint=paint, extra={'width': L.parts[n + '.torso']['width']})
            elif k in ('scarf', 'back'):
                L.add(n + '.' + k, im, k, ZH[k], 'neck', 'chest', {'neck': neck}, paint=paint)
            elif k == 'pauldron':
                L.add(n + '.' + k, im, k, ZH[k], 'upper_arm_l', 'clavicle_l', {'upper_arm_l': j['shoulder_l']}, paint=paint)
            elif k == 'pouch':
                L.add(n + '.' + k, im, k, ZH[k], 'pelvis', 'pelvis', {'pelvis': pelvis}, paint=paint)
            fig[k] = n + '.' + k
        fig['own'] = {k: True for k in ls}
        figs[n] = {'slots': {k: v for k, v in fig.items() if k != 'own'}, 'hair': f['hair'], 'tint': {k: '%02x%02x%02x' % v for k, v in f['tint'].items()}}

    # what a hand can hold
    for n, (im, s) in gear.held(H).items():
        if n == 'arrow':
            L.add('gear.arrow', im, 'arrow', ZH['arrow'], 'nock', 'arrow', {'nock': (100, 180)})
            continue
        side = n in ('shield', 'round_shield')
        b = 'offhand' if side else 'tool'
        so = {b: gear.G, **s}
        L.add('gear.' + n, im, b, ZH[b], b, b, so, extra={'two': 'grip2' in s})
    im = np.zeros((C.N, C.N, 4), np.uint8)          # the bowstring: its middle follows the hand
    im[118:243, 97:104] = (236, 226, 206, 255)
    im[118:243, 97:99, :3] = im[118:243, 102:104, :3] = C.INK
    L.add('gear.bowstring', im, 'string', ZH['string'], 'tool', 'tool', {'tool': gear.G})
    L.parts['gear.bowstring'].update(v=[97, 118, 104, 118, 97, 243, 104, 243, 97, 180, 104, 180], g=[['tool', 'tool', 4], ['nock', 'nock', 2]], i=[0, 1, 5, 0, 5, 4, 4, 5, 3, 4, 3, 2])
    L.parts['gear.bowstring']['at']['nock'] = [100, 180]
    grey = {'cloth': (116, 126, 148)}
    on = {'armour': ('neck', 'chest'), 'pauldron': ('upper_arm_l', 'clavicle_l'), 'belt': ('waist', 'spine_lower'), 'hat': ('eyes', 'head'), 'back': ('neck', 'chest'), 'apron': ('neck', 'pelvis')}
    for n, (im, slot, at) in gear.worn().items():
        if slot == 'boots':
            for s in 'lr':
                L.add('gear.%s_%s' % (n, s), im if s == 'l' else shade(im, .94), 'boot_' + s, ZH['boot_' + s], 'foot_' + s, 'foot_' + s, {'foot_' + s: at})
        elif slot == 'cape':
            L.add('gear.' + n, im, slot, ZH[slot], 'neck', ['cape_upper', 'cape_lower'], {'neck': at, 'cape_upper': put(at, (-14, 10)), 'cape_lower': put(at, (-20, 54))}, 15, 8, paint=dict(cloth=[(116, 126, 148), (86, 94, 118)]), extra={'width': 76})
        elif slot == 'apron':
            L.add('gear.' + n, im, slot, ZH[slot], 'neck', ['chest', 'pelvis', 'skirt_front'], {'neck': put(at, (0, -16)), 'chest': (128, 140), 'pelvis': (128, 172), 'skirt_front': (128, 196)}, 15, 5, paint=dict(cloth=[(236, 222, 200), (206, 186, 160)]), extra={'width': 76})
        else:
            o, b = on[slot]
            L.add('gear.' + n, im, slot, ZH[slot], o, b, {o: at}, paint=dict(cloth=[(62, 110, 170), (48, 86, 140)]) if n == 'bandana' else None, extra={'width': 76} if slot in ('armour', 'belt') else None)
    # a mouth, shown only while it is open, and brows for faces that have none painted
    L.add('gear.mouth', C.shape([((150, 52, 50), gear.ring(128, 128, 7, 6)), ((236, 130, 120), gear.ring(128, 132, 4, 2.5))], 2.4), 'mouth', ZH['mouth'], 'mouth', 'mouth', {'mouth': (128, 125)})
    br = C.shape([((84, 52, 42), [(118, 125), (138, 125), (138, 129), (118, 129)])], 1.2)
    for s in 'lr':
        L.add('gear.brow_' + s, br, 'brow_' + s, ZH['brows'], 'brow_' + s, 'brow_' + s, {'brow_' + s: (128, 127)})
    return figs


# --- animals -----------------------------------------------------------------------------------------------------------
ZA = dict(wing_r=1, horn_r=2, ear_r=3, tail=4, hind_r=5, front_r=6, neck=8, body=10, band_r=9, coat=11, harness=12, blanket=12, saddle=14, plate=15, hind_l=20, front_l=21, legband=22,
          mane=30, collar=31, jaw=32, head=33, eyes=34, halter=35, beak=36, wattle=35, wool=37, forelock=37, ear_l=38, horn_l=39, comb=39, headgear=40, wing_l=42)


def spots(body, kind, seed):
    """Markings: a light layer that covers part of the coat. Drawn over it in the color of the marking."""
    rs = np.random.RandomState(seed)
    x0, y0, x1, y1 = box(body)
    m = np.zeros((C.N * 2, C.N * 2), np.uint8)
    if kind == 'stripes':
        for x in range(x0 + 14, x1 - 8, 17):
            w, d = rs.uniform(6, 9), rs.uniform(24, 40)
            cv2.fillPoly(m, [np.round(np.array([(x - w / 2, y0), (x + w / 2, y0), (x + 5, y0 + d)]) * 2).astype(np.int32)], 255)
    if kind == 'saddle':
        cv2.fillPoly(m, [np.round(np.array([(x0, y0), (x1, y0), (x1 - 12, y0 + 34), (x1 - 40, y0 + 44), (x0 + 30, y0 + 40), (x0, y0 + 52)]) * 2).astype(np.int32)], 255)
    for _ in range({'patches': 4, 'spotted': 26}.get(kind, 0)):
        r = rs.uniform(15, 24) if kind == 'patches' else rs.uniform(3, 5.5)
        cx, cy = rs.uniform(x0, x1), rs.uniform(y0, y0 + (y1 - y0) * .8)
        a = np.linspace(0, 2 * np.pi, 9)[:-1]
        p = np.stack([cx + np.cos(a) * r * rs.uniform(.75, 1.25, 8), cy + np.sin(a) * r * rs.uniform(.65, 1.05, 8)], 1)
        cv2.fillPoly(m, [np.round(p * 2).astype(np.int32)], 255)
    m = cv2.GaussianBlur(cv2.resize(m, (C.N, C.N), interpolation=cv2.INTER_AREA).astype(np.float32) / 255, (0, 0), .7)
    lum = body[..., :3].astype(np.float32) @ np.array((.35, .5, .15), np.float32)
    ink = body[..., :3].max(-1) < 66
    ink = cv2.dilate(ink.astype(np.uint8), np.ones((2, 2), np.uint8)) > 0
    out = np.zeros((C.N, C.N, 4), np.uint8)
    lit = lum[(body[..., 3] > 200) & ~ink]
    out[..., :3] = (np.clip(lum / np.percentile(lit, 75), .55, 1) * 255)[..., None]
    out[..., 3] = (np.clip(m, 0, 1) * ~ink * body[..., 3]).clip(0, 255)
    return out


def capsule(a, b, ra, rb, col, k=26):
    """A neck: hidden behind the head while the animal stands, there when it bends down."""
    d = np.array(b, float) - a
    t = np.arctan2(d[1], d[0])
    p = [(a[0] + ra * np.cos(t + w), a[1] + ra * np.sin(t + w)) for w in np.linspace(np.pi / 2, 3 * np.pi / 2, 9)] + \
        [(b[0] + rb * np.cos(t + w), b[1] + rb * np.sin(t + w)) for w in np.linspace(-np.pi / 2, np.pi / 2, 9)]
    return C.shape([(col, p)], 4.2)


def build_animals(A, H, L):
    B = {}

    def legs(n, src, j, paint, cols=None, order=('hind_l', 'front_l', 'hind_r', 'front_r')):
        """The far legs are the near ones in the shade, set where the painting shows them."""
        for k in order:
            near = k[:-1] + 'l'
            im, J = src[near], j[near]
            if cols:
                im = repaint(im, cols[0], cols[1])
            if k.endswith('r'):
                im = shade(im, .74)
            q = k.replace('_', '_%s_')
            J = [J[0], J[1], lerp(J[1], J[2], .4)]
            J[1] = knee(*J)
            s = {q % 'upper': J[0], q % 'lower': J[1], q % 'foot': J[2], q % 'toe': put(J[2], (12, 5))}
            paw, shank = split_joint(im, (J[2][0], J[2][1] + 20), J[2], (J[2][0], J[2][1] - 20), low=True)
            L.add('%s.%s' % (n, k), shank, k, ZA[k], q % 'upper', 0, s, 10, paint=paint, rule=legrule([q % 'upper', q % 'lower', q % 'foot'], {**s, q % 'foot': (0, 400)}))
            L.add('%s.%s_foot' % (n, k), paw, k + '_foot', ZA[k] + .5, q % 'foot', q % 'foot', {q % 'foot': J[2]}, paint=paint)
            L.parts['%s.%s' % (n, k)]['with'] = {k + '_foot': '%s.%s_foot' % (n, k)}
            B[n]['slots'][k] = '%s.%s' % (n, k)

    def body(n, im, j, paint, hips, extra=None, seed=1):
        p, c = j['pelvis'], j['chest']
        s = {'pelvis': p, 'body': j['body'], 'chest': c, 'neck_0': j['neck_0'], 'head_at': j['head'], 'tail_0': j['tail_0'], **{k.replace('_', '_upper_'): v for k, v in hips.items()}, **(extra or {})}
        L.add(n + '.body', im, 'body', ZA['body'], 'pelvis', ['pelvis', 'body', 'chest'], s, 15, 6, paint=paint, zones={k: spots(im, k, seed) for k in ['patches', 'spotted'] + {'dog': ['saddle'], 'cat': ['stripes']}.get(n, [])})
        B[n] = {'slots': {'body': n + '.body'}}

    def head(n, src, j, paint, eyes, parts, h=None, on='head_at', extra=None):
        h = src['head'] if h is None else h
        e = []
        if eyes:
            h, e = C.eyes_of(h, eyes)
        s = {'head_at': j['head'], 'head': j['head'], 'jaw': j['jaw'], **(extra or {})}
        for k in ('ear_l', 'ear_r', 'horn_l', 'horn_r'):
            if k in j:
                s[k] = j[k]
                if k[0] == 'e':
                    s[k.replace('ear', 'ear_tip')] = put(j[k], (0, -20))
        s['hat'] = put(lerp(j.get('ear_l', j['head']), j.get('ear_r', j['head']), .5), (0, -2))
        for i, x in enumerate(e):
            s['eye_' + 'lr'[i]] = x[1]
        L.add(n + '.head', h, 'head', ZA['head'], on, 'head', s, paint=paint, extra={'span': round(abs(j.get('ear_r', (0,))[0] - j.get('ear_l', (0,))[0]), 1) or 60})
        B[n]['slots']['head'] = n + '.head'
        if e:
            m = [mesh(x[0], lambda v, b='eye_' + 'lr'[i]: (b, b), None) for i, x in enumerate(e)]
            L.add(n + '.eyes', C.over(e[0][0], e[1][0]) if len(e) > 1 else e[0][0], 'eyes', ZA['eyes'], 'head_at', 'eye_l', {'head_at': j['head']})
            L.parts[n + '.eyes'].update(v=sum((q['v'] for q in m), []), g=sum((q['g'] for q in m), []), i=[i + 4 * k for k, q in enumerate(m) for i in q['i']])
            B[n]['slots']['eyes'] = n + '.eyes'
        for slot, im in parts.items():
            if slot in ('ear_l', 'ear_r'):
                tip = s[slot.replace('ear', 'ear_tip')]
                L.add('%s.%s' % (n, slot), im, slot, ZA[slot], slot, [slot, slot.replace('ear', 'ear_tip')], {slot: j[slot], slot.replace('ear', 'ear_tip'): tip}, 12, 4, paint=paint)
            elif slot in ('horn_l', 'horn_r'):
                L.add('%s.%s' % (n, slot), im, slot, ZA[slot], slot, slot, {slot: j[slot]}, paint=paint)
            else:
                L.add('%s.%s' % (n, slot), im, slot, ZA[slot], 'head_at', 'jaw' if slot == 'jaw' else 'head', {'head_at': j['head'], 'jaw': j['jaw']}, paint=paint)
            B[n]['slots'][slot] = '%s.%s' % (n, slot)

    def tail(n, im, j, paint, k):
        t = ['tail_%d' % i for i in range(k)]
        L.add(n + '.tail', im, 'tail', ZA['tail'], 'tail_0', t, {b: j[b] for b in t}, 11, 4, paint=paint)
        B[n]['slots']['tail'] = n + '.tail'

    def neck(n, j, ra, rb, col, paint, end='head'):
        im = capsule(j['neck_0'], j['head'], ra, rb, col)
        L.add(n + '.neck', im, 'neck', ZA['neck'], 'neck_0', ['neck_0', 'head'], {'neck_0': j['neck_0'], 'head': j['head']}, 12, 5, paint=paint)
        B[n]['slots']['neck'] = n + '.neck'

    def wear(n, j, im):
        """Coat and harness cut from the body they are made for."""
        x0, y0, x1, y1 = box(im)
        a, c = j['pelvis'][0], j['chest'][0]
        cl = gear.band(im, [(a - 14, y0 - 8), (c + 10, y0 - 8), (c + 4, y0 + (y1 - y0) * .72), (a - 4, y0 + (y1 - y0) * .78)], (190, 60, 54))
        s = {'pelvis': j['pelvis'], 'body': j['body'], 'chest': j['chest']}
        red = dict(cloth=[(190, 60, 54), (140, 44, 40)])
        L.add('gear.%s_coat' % n, cl, 'coat', ZA['coat'], 'pelvis', ['pelvis', 'body', 'chest'], s, 15, 6, paint=red)
        m = j['chest'][0] * .72 + j['body'][0] * .28
        ha = C.over(gear.band(im, [(m - 8, y0 - 8), (m + 6, y0 - 8), (m + 8, y1 + 8), (m - 6, y1 + 8)], (132, 78, 48), 2.6),
                    gear.band(im, [(m, y0 + (y1 - y0) * .42), (x1 + 9, y0 + (y1 - y0) * .3), (x1 + 9, y0 + (y1 - y0) * .46), (m, y0 + (y1 - y0) * .6)], (132, 78, 48), 2.6))
        L.add('gear.%s_harness' % n, ha, 'harness', ZA['harness'], 'pelvis', ['pelvis', 'body', 'chest'], s, 15, 6, paint=dict(cloth=(132, 78, 48)))

    F = animals.F
    # dog: the corgi, whose layers also build the cat that walks and the rabbit
    d, dj, dp = A['dog']['layers'], A['dog']['joints'], F['dog']['paint']
    hips = {'hind_l': dj['hind_l'][0], 'front_l': dj['front_l'][0], 'hind_r': (92, 186), 'front_r': (184, 190)}
    body('dog', d['body'], dj, dp, hips, seed=4)
    legs('dog', d, dj, dp)
    neck('dog', dj, 26, 24, (246, 160, 48), dp)
    head('dog', d, dj, dp, F['dog']['eyes'], {k: d[k] for k in ('ear_l', 'ear_r', 'jaw')})
    tail('dog', d['tail'], dj, dp, 3)
    wear('dog', dj, d['body'])
    flop = C.shape([((214, 124, 30), [(112, 78), (134, 70), (150, 80), (150, 108), (138, 132), (120, 136), (108, 120), (106, 96)])])
    flop2 = C.shape([((190, 108, 28), [(206, 72), (218, 72), (228, 84), (230, 104), (222, 116), (212, 106), (208, 88)])])
    for s, im, at in (('l', flop, (130, 82)), ('r', flop2, (212, 78))):
        L.add('dog.flop_' + s, im, 'ear_' + s, ZA['ear_l'] if s == 'l' else ZA['ear_r'], 'ear_' + s, ['ear_' + s, 'ear_tip_' + s], {'ear_' + s: at, 'ear_tip_' + s: put(at, (0, 24))}, 12, 4, paint=dict(coat=[(214, 124, 30), (190, 108, 28)]), extra={'on_flop': True})

    # cat
    c, cj, cp = A['cat']['layers'], A['cat']['joints'], F['cat']['paint']
    tocat = (dp, {'coat': (172, 160, 160), 'belly': (254, 240, 224)})
    im = repaint(d['body'], *tocat)
    j = dict(dj, head=(154, 140), neck_0=(150, 156))
    hp = {k: v for k, v in hips.items()}
    cpw = dict(coat=cp['coat'], belly=cp['belly'])
    body('cat', im, j, cpw, hp, seed=11)
    legs('cat', d, dj, cpw, tocat)
    neck('cat', j, 24, 22, (172, 160, 160), cpw)
    head('cat', c, cj, cp, F['cat']['eyes'], {k: c[k] for k in ('ear_l', 'ear_r')})
    tail('cat', c['tail'], dict(cj, tail_2=(16, 140), tail_3=(38, 104)), cp, 4)
    wear('cat', j, im)
    s = {'pelvis': cj['pelvis'], 'body': cj['body'], 'chest': cj['chest'], 'neck_0': cj['neck_0'], 'head_at': cj['head'], 'tail_0': cj['tail_0']}
    L.add('cat.sit', c['sit'], 'body', ZA['body'], 'pelvis', ['pelvis', 'body', 'chest'], s, 15, 6, paint=cp, extra={'seated': True, 'floor': 238})
    L.add('gear.bell_collar', c['collar'], 'collar', ZA['collar'], 'head_at', 'neck_0', {'head_at': cj['head']}, paint=dict(cloth=cp['collar'], _gold=cp['_gold'], _w=(254, 240, 224)))

    # rabbit: the dog's body made short, the cat's head without its stripes, long ears
    white = {'coat': (214, 190, 166), 'belly': (250, 240, 228)}
    j = {k: ((v[0] - 110) * .8 + 110, v[1]) if isinstance(v, tuple) else v for k, v in dj.items()}
    im = C.warp(repaint(d['body'], dp, white), (110, 170), sx=.8)
    rp = dict(coat=[white['coat'], (160, 140, 122)], belly=white['belly'], _pink=(252, 180, 172))
    rh = {k: ((v[0] - 110) * .8 + 110, v[1]) for k, v in hips.items()}
    j['head'] = (148, 144)
    body('rabbit', im, j, rp, rh, seed=23)
    legs('rabbit', d, dj, rp, (dp, white))
    neck('rabbit', j, 23, 21, white['coat'], rp)
    face = repaint(c['head'], cp, {'coat': white['coat'], 'mark': white['coat'], 'belly': white['belly']})
    lum = cv2.morphologyEx(face[..., :3], cv2.MORPH_CLOSE, C.disc(5))       # the stripes were ink-dark; closing them leaves plain fur
    hole = np.zeros((C.N, C.N), bool)
    for q in ([(112, 60), (150, 42), (196, 44), (196, 72), (150, 76), (120, 112), (100, 108)], [(214, 100), (236, 90), (236, 122), (214, 122)]):
        hole |= C.small(C.big_mask(q)) > .5
    inner = cv2.erode((face[..., 3] > 200).astype(np.uint8), C.disc(6)) > 0
    eye = np.zeros((C.N, C.N), bool)
    for x0, y0, x1, y1 in F['cat']['eyes']:
        eye[y0 - 2:y1 + 2, x0 - 2:x1 + 2] = True
    face[..., :3] = np.where((hole & inner & ~eye)[..., None], lum, face[..., :3])
    ear = C.warp(d['ear_l'], (128, 100), (128, 100), sx=.62, sy=1.0)
    ear = repaint(ear, dp, white)
    ears = {}
    for s, at, k in (('l', (124, 66), 1.), ('r', (196, 54), .88)):
        im = C.shape([(white['coat'], [(116, 140), (106, 90), (110, 46), (126, 30), (142, 46), (146, 90), (138, 140)]), ((244, 178, 168), [(122, 128), (117, 92), (120, 60), (127, 50), (134, 60), (136, 92), (132, 128)])], 4.4)
        ears['ear_' + s] = im if s == 'l' else shade(im, k)
    rj = dict(cj, ear_l=(122, 62), ear_r=(188, 52))
    head('rabbit', c, rj, rp, F['cat']['eyes'], {}, h=face)
    for s in 'lr':
        for nm, dg in (('ear_', 0), ('flop_', 1)):
            im = ears['ear_' + s]
            at, tip = (127, 134), (127, 80)
            if dg:
                im = C.warp(im, at, at, 158 if s == 'l' else -158, .95, .84)
                tip = (118 if s == 'l' else 140, 176)
            L.add('rabbit.%s%s' % (nm, s), im, 'ear_' + s, ZA['ear_l'] if s == 'l' or dg == 0 and False else ZA['ear_r'], 'ear_' + s, ['ear_' + s, 'ear_tip_' + s], {'ear_' + s: at, 'ear_tip_' + s: tip}, 14, 5, paint=rp)
        B['rabbit']['slots']['ear_' + s] = 'rabbit.ear_' + s
    puff = C.shape([((250, 240, 228), [(46, 150), (56, 140), (70, 140), (80, 150), (82, 164), (74, 176), (60, 178), (48, 170), (43, 160)])], 4.2)
    L.add('rabbit.tail', puff, 'tail', ZA['tail'], 'tail_0', 'tail_0', {'tail_0': (74, 158)}, paint=dict(belly=(250, 240, 228)))
    B['rabbit']['slots']['tail'] = 'rabbit.tail'
    wear('rabbit', j, C.warp(repaint(d['body'], dp, white), (110, 170), sx=.8))

    # cow
    w, j, p = A['cow']['layers'], A['cow']['joints'], F['cow']['paint']
    body('cow', w['body'], j, p, {k: j[k][0] for k in ('hind_l', 'front_l', 'hind_r', 'front_r')}, seed=5)
    legs('cow', w, j, p)
    neck('cow', dict(j, neck_0=(146, 142), head=(166, 138)), 32, 28, (150, 88, 56), dict(mark=p['mark']))
    head('cow', w, j, p, F['cow']['eyes'], {k: w[k] for k in ('ear_l', 'ear_r', 'horn_l', 'horn_r')})
    tail('cow', w['tail'], j, p, 3)
    wear('cow', j, w['body'])
    L.add('gear.cow_bell', w['collar'], 'collar', ZA['collar'] - 1, 'head_at', 'neck_0', {'head_at': j['head']})
    ram = C.shape([((226, 200, 160), [(128, 124), (108, 120), (92, 132), (88, 152), (98, 170), (116, 172), (126, 160), (122, 148), (112, 146), (110, 154), (104, 154), (102, 144), (110, 134), (126, 138)])], 4)
    fringe = A['sheep']['layers']['wool']

    # horse
    w, j, p = A['horse']['layers'], A['horse']['joints'], F['horse']['paint']
    j = dict(j, neck_2=(174, 98), neck_3=(177, 95))
    # saddle and blanket hid nearly all of the trunk, so it is drawn new
    w['body'] = C.shape([((254, 232, 206), [(47, 160), (51, 124), (63, 110), (120, 112), (149, 116), (187, 133), (196, 160), (192, 178), (174, 186), (130, 193), (84, 183), (61, 188)])])
    belly = C.shape([((226, 196, 168), [(60, 176), (84, 172), (130, 182), (174, 176), (193, 168), (191, 178), (174, 186), (130, 193), (84, 183), (61, 188)])], 0)
    w['body'] = C.over(w['body'], belly)
    body('horse', w['body'], j, p, {k: j[k][0] for k in ('hind_l', 'front_l', 'hind_r', 'front_r')}, {'mane': j['mane'], 'neck_1': j['neck_1'], 'neck_2': j['neck_2'], 'neck_3': j['neck_3']}, seed=8)
    legs('horse', w, j, p)
    ns = {k: j[k] for k in ('neck_0', 'neck_1')}
    L.add('horse.neck', w['neck'], 'neck', 13, 'neck_0', ['chest', 'neck_0', 'neck_1'], {**ns, 'chest': (150, 158)}, 12, 6, paint=p)
    L.add('horse.mane', w['mane'], 'mane', ZA['mane'], 'neck_1', ['mane', 'mane_tip'], {'neck_1': j['neck_1'], 'mane': j['mane'], 'mane_tip': (142, 92)}, 13, 5, paint=p)
    B['horse']['slots'].update(neck='horse.neck', mane='horse.mane')
    head('horse', w, j, p, F['horse']['eyes'], {k: w[k] for k in ('ear_l', 'ear_r', 'forelock')})
    tail('horse', w['tail'], dict(j, tail_3=(18, 200)), p, 4)
    wear('horse', j, w['body'])
    L.add('gear.halter', w['halter'], 'halter', ZA['halter'], 'head_at', 'head', {'head_at': j['head']})
    L.add('gear.saddle', w['saddle'], 'saddle', ZA['saddle'], 'body', 'body', {'body': j['body']}, paint=dict(cloth=[(112, 66, 52), (84, 50, 44)], _g=[(240, 190, 90), (200, 140, 80)]), extra={'height': 91})
    bl = {'cloth': p['blanket'], '_gold': p['_gold']}
    L.add('gear.blanket_rear', w['b_rear'], 'blanket', ZA['blanket'], 'pelvis', 'pelvis', {'pelvis': j['pelvis']}, paint=bl)
    L.add('gear.blanket_chest', w['b_chest'], 'blanket2', 14, 'chest', 'chest', {'chest': j['chest']}, paint=bl)

    # sheep
    w, j, p = A['sheep']['layers'], A['sheep']['joints'], F['sheep']['paint']
    j = dict(j, tail_1=(8, 160))
    body('sheep', w['body'], j, p, {k: j[k][0] for k in ('hind_l', 'front_l', 'hind_r', 'front_r')}, seed=6)
    legs('sheep', w, j, p)
    neck('sheep', dict(j, neck_0=(160, 156), head=(172, 142)), 34, 26, (128, 116, 116), dict(face=[(140, 126, 126), (100, 90, 94)]))
    head('sheep', w, dict(j, horn_l=(158, 112), horn_r=(212, 104)), p, F['sheep']['eyes'], {k: w[k] for k in ('ear_l', 'ear_r', 'wool')})
    tl = C.shape([((240, 212, 178), [(4, 140), (22, 134), (34, 146), (32, 166), (18, 178), (4, 170), (-2, 156)])])
    tail('sheep', tl, dict(tail_0=(26, 150), tail_1=(12, 160)), p, 2)
    wear('sheep', j, w['body'])
    L.add('sheep.horn_l', ram, 'horn_l', ZA['horn_l'], 'horn_l', 'horn_l', {'horn_l': (126, 130)})
    L.add('sheep.horn_r', shade(C.warp(ram, (128, 128), flip=True, sx=.8, sy=.9), .86), 'horn_r', ZA['horn_r'], 'horn_r', 'horn_r', {'horn_r': (130, 130)})
    L.add('cow.fringe', fringe, 'wool', ZA['wool'], 'hat', 'head', {'hat': (184, 108)}, paint=dict(coat=p['coat']))

    # wolf
    w, j, p = A['wolf']['layers'], A['wolf']['joints'], F['wolf']['paint']
    body('wolf', w['body'], j, p, {k: j[k][0] for k in ('hind_l', 'front_l', 'hind_r', 'front_r')}, seed=9)
    legs('wolf', w, j, p)
    neck('wolf', j, 30, 24, (104, 108, 126), p)
    head('wolf', w, dict(j, ear_r=(206, 64)), p, None, {'ear_l': w['ear_l']})
    tail('wolf', w['tail'], j, p, 3)
    wear('wolf', j, w['body'])
    for k, b in (('rump', 'pelvis'), ('thigh', 'pelvis'), ('back', 'body'), ('chest', 'chest')):
        L.add('gear.plate_' + k, w['plate_' + k], 'plate_' + k, ZA['plate'] if k != 'chest' else 22, b, b, {b: j[b]}, extra={'height': 90})

    # dragon
    w, j, p = A['dragon']['layers'], A['dragon']['joints'], F['dragon']['paint']
    j = dict(j, neck_2=(172, 132), neck_3=(174, 128), tail_1=(76, 190), tail_2=(54, 194), tail_3=(38, 206), tail_4=(44, 226), tail_5=(70, 232), wing_l=(146, 160), wing_mid_l=(114, 122), wing_tip_l=(70, 96), hind_r=j['hind_l'])
    body('dragon', w['body'], j, p, {'hind_l': j['hind_l'][0], 'front_l': j['front_l'][0], 'hind_r': (128, 196), 'front_r': j['front_r'][0]},
         {k: j[k] for k in ('neck_1', 'neck_2', 'neck_3', 'wing_l')} | {'wing_r': (166, 152)}, seed=7)
    legs('dragon', w, j, p)
    L.add('dragon.neck', w['neck'], 'neck', 13, 'neck_0', ['neck_0', 'neck_1', 'neck_2'], {k: j[k] for k in ('neck_0', 'neck_1', 'neck_2')}, 12, 5, paint=p)
    B['dragon']['slots']['neck'] = 'dragon.neck'
    head('dragon', w, dict(j, horn_l=(140, 96), horn_r=(176, 86)), p, None, {'jaw': w['jaw']})
    tail('dragon', w['tail'], j, p, 6)
    wear('dragon', j, w['body'])
    for s, im in (('l', w['wing_l']), ('r', shade(w['wing_l'], .66))):
        c3 = ['wing_' + s, 'wing_mid_' + s, 'wing_tip_' + s]
        L.add('dragon.wing_' + s, im, 'wing_' + s, ZA['wing_' + s] if s == 'r' else 18, c3[0], c3, dict(zip(c3, (j['wing_l'], j['wing_mid_l'], j['wing_tip_l']))), 14, 6, paint=p)
        B['dragon']['slots']['wing_' + s] = 'dragon.wing_' + s

    # birds: one hen, five beaks and necks
    w, j, p = A['bird']['layers'], A['bird']['joints'], F['bird']['paint']
    j = dict(j, pelvis=(108, 168), tail_1=(48, 128), tail_2=(40, 118), neck_1=(158, 114), neck_2=(160, 102))
    sock = {'neck_1': j['neck_1'], 'neck_2': j['neck_2'], 'wing_l': j['wing'], 'wing_r': (146, 134)}
    long_ = stretch(w['head'], 104, 150, 1.75)
    up = -(150 - 104) * .75
    B0 = {}
    for n in ('bird', 'goose'):
        q = dict(j)
        so = dict(sock)
        hd = w['head']
        if n == 'goose':
            hd = long_
            for k in ('head', 'jaw', 'beak', 'comb', 'wattle'):
                q[k] = put(q[k], (0, up))
            q['neck_1'], q['neck_2'] = (156, 104), (158, 80)
            so['neck_1'], so['neck_2'] = q['neck_1'], q['neck_2']
        ey = [(x0, y0 + (up if n == 'goose' else 0), x1, y1 + (up if n == 'goose' else 0)) for x0, y0, x1, y1 in F['bird']['eyes']]
        ey = [tuple(int(v) for v in e) for e in ey]
        if n == 'bird':
            body('bird', w['body'], q, p, {'hind_l': j['leg_l'][0], 'hind_r': j['leg_r'][0]}, so, seed=12)
            for s in 'lr':
                J = j['leg_' + s]
                bn = ['hind_upper_' + s, 'hind_lower_' + s, 'hind_foot_' + s]
                L.add('bird.leg_' + s, w['leg_' + s], 'hind_' + s, ZA['hind_' + s] if s == 'r' else 9, bn[0], bn, {**dict(zip(bn, J)), 'hind_toe_' + s: put(J[2], (12, 4))}, 9, 3, paint=dict(beak=p['beak'] + [(150, 80, 30)]))
                B['bird']['slots']['hind_' + s] = 'bird.leg_' + s
            big = lambda p: [(136 + (x - 136) * 1.3, 142 + (y - 142) * 1.3) for x, y in p]
            fan = C.shape([((254, 236, 214), big([(140, 150), (118, 156), (84, 158), (70, 146), (60, 142), (56, 126), (44, 118), (46, 102), (38, 88), (50, 80), (72, 86), (100, 104), (128, 124), (146, 134)]))], 4)
            fan = C.over(fan, C.shape([((226, 198, 170), big([(126, 147), (104, 152), (86, 153), (74, 143), (64, 137), (78, 138), (94, 140), (112, 138)]))], 0))
            for s in 'lr':
                b3 = ['wing_' + s, 'wing_mid_' + s, 'wing_tip_' + s]
                bs = dict(zip(b3, ((136, 142), (94, 121), (56, 100))))
                if s == 'l':
                    L.add('bird.fold_l', w['wing'], 'fold_l', ZA['wing_l'] - 24, 'wing_l', 'fold_l', {'wing_l': j['wing'], 'fold_l': j['wing']}, paint=p)
                    B['bird']['slots']['fold_l'] = 'bird.fold_l'
                L.add('bird.wing_' + s, fan if s == 'l' else shade(fan, .82), 'wing_' + s, ZA['wing_l'] if s == 'l' else ZA['wing_r'], b3[0], b3, bs, 14, 6, paint=p, extra={'opens': True})
                B['bird']['slots']['wing_' + s] = 'bird.wing_' + s
            tail('bird', w['tail'], j, p, 2)
            wear('bird', j, w['body'])
        else:
            B[n] = B0
            B0['slots'] = {}
        face, e = C.eyes_of(hd, ey)
        hs = {'neck_0': j['neck_0'], 'neck_1': q['neck_1'], 'neck_2': q['neck_2'], 'head': q['head'], 'jaw': q['jaw'], 'beak': q['beak'], 'comb': q['comb'], 'wattle': q['wattle'], 'hat': put(q['comb'], (0, -2)), 'eye_l': e[0][1], 'ear_l': put(q['comb'], (-20, 6)), 'ear_r': put(q['comb'], (20, 6))}
        hn = 'bird.head' if n == 'bird' else 'bird.head_long'
        L.add(hn, face, 'head', ZA['head'], 'neck_0', ['neck_0', 'neck_1', 'neck_2', 'head'], {**hs, 'head': put(q['head'], (0, 8)), 'head_at': q['head']}, 11, 4, paint=p, extra={'span': 60})
        L.add(hn + '_eye', e[0][0], 'eyes', ZA['eyes'], 'eye_l', 'eye_l', {'eye_l': e[0][1]})
        B[n]['slots'].update(head=hn, eyes=hn + '_eye')
    del B['goose']
    for k, b in (('comb', 'head'), ('wattle', 'jaw'), ('beak', 'head')):
        L.add('bird.' + k, w[k], k, ZA[k], k, b, {k: j[k]}, paint=dict(comb=p['comb'], beak=p['beak']))
        B['bird']['slots'][k] = 'bird.' + k
    bill = C.shape([((246, 160, 40), [(186, 82), (204, 80), (222, 86), (246, 88), (250, 96), (240, 104), (212, 106), (190, 104)]), ((214, 120, 30), [(192, 97), (244, 97), (236, 103), (212, 105), (192, 103)])], 3.4)
    dark = C.shape([((92, 92, 104), [(184, 78), (206, 76), (232, 88), (246, 100), (226, 102), (188, 106)]), ((66, 66, 78), [(188, 96), (240, 99), (222, 103), (190, 105)])], 3.4)
    tiny = C.shape([((150, 140, 150), [(186, 84), (202, 82), (220, 92), (224, 100), (206, 102), (188, 102)]), ((244, 240, 240), gear.ring(196, 84, 5, 4))], 3)
    for k, im in (('bill', bill), ('beak_dark', dark), ('beak_small', tiny)):
        L.add('bird.' + k, im, 'beak', ZA['beak'], 'beak', 'head', {'beak': (190, 92)}, paint=dict(beak=[(246, 160, 40), (214, 120, 30)]) if k == 'bill' else None)
    # the chick, as painted: one round body
    w, j, p = A['chick']['layers'], A['chick']['joints'], F['chick']['paint']
    face, e = C.eyes_of(w['body'], F['chick']['eyes'])
    s = {'pelvis': (180, 176), 'body': (180, 150), 'chest': (180, 140), 'neck_0': (180, 132), 'neck_1': (180, 124), 'neck_2': (180, 118), 'head': (180, 112), 'head_at': (180, 112), 'jaw': (190, 126), 'tail_0': (128, 166), 'hat': (190, 62), 'wing_l': (160, 140), 'wing_r': (200, 140),
         'eye_l': e[0][1], 'eye_r': e[1][1], 'hind_upper_l': j['leg_l'][0], 'hind_upper_r': j['leg_r'][0], 'ear_l': (160, 66), 'ear_r': (212, 66)}
    L.add('chick.body', face, 'body', ZA['body'], 'pelvis', ['pelvis', 'body', 'head'], s, 15, 6, paint=p, extra={'span': 60})
    B['chick'] = {'slots': {'body': 'chick.body'}}
    m = [mesh(x[0], lambda v, b='eye_' + 'lr'[i]: (b, b), None) for i, x in enumerate(e)]
    L.add('chick.eyes', C.over(e[0][0], e[1][0]), 'eyes', ZA['eyes'], 'head', 'eye_l', {'head': (180, 112)})
    L.parts['chick.eyes'].update(v=m[0]['v'] + m[1]['v'], g=m[0]['g'] + m[1]['g'], i=m[0]['i'] + [i + 4 for i in m[1]['i']])
    B['chick']['slots']['eyes'] = 'chick.eyes'
    for s in 'lr':
        J, bn = j['leg_' + s], ['hind_upper_' + s, 'hind_lower_' + s, 'hind_foot_' + s]
        L.add('chick.leg_' + s, w['leg_' + s], 'hind_' + s, 9 if s == 'l' else ZA['hind_r'], bn[0], bn, {**dict(zip(bn, J)), 'hind_toe_' + s: put(J[2], (6, 2))}, 9, 3)
        B['chick']['slots']['hind_' + s] = 'chick.leg_' + s

    # tack that fits any of them
    L.add('gear.collar', C.shape([((200, 36, 32), [(104, 124), (128, 132), (152, 124), (154, 136), (128, 145), (102, 136)]), ((246, 200, 40), gear.ring(130, 143, 7))], 3.4), 'collar', ZA['collar'], 'neck_0', 'neck_0', {'neck_0': (128, 132)}, paint=dict(cloth=(200, 36, 32)), extra={'round': True})
    hat = H['farmer']['layers']['hat']
    L.add('gear.straw_hat', C.warp(hat, (110, 70), (128, 128), 0, .8, .8), 'headgear', ZA['headgear'], 'hat', 'head', {'hat': (128, 132)}, extra={'width': 90})
    L.add('gear.flower_wreath', C.warp(gear.worn()['flower_crown'][0], (145, 42), (128, 128), 0, 1, 1), 'headgear', ZA['headgear'], 'hat', 'head', {'hat': (128, 128)}, extra={'width': 90})
    lb = C.shape([((62, 120, 190), gear.bar(119, 124, 137, 133))], 2.6)
    L.add('gear.leg_band', lb, 'legband', ZA['legband'], 'hind_lower_l', 'hind_lower_l', {'hind_lower_l': (128, 126)}, paint=dict(cloth=(62, 120, 190)))
    L.add('gear.tail_ribbon', C.shape([((226, 90, 130), [(128, 128), (110, 116), (108, 140)]), ((226, 90, 130), [(128, 128), (146, 116), (148, 140)]), ((250, 140, 170), gear.ring(128, 128, 6))], 3), 'tail_accessory', 5, 'tail_1', 'tail_1', {'tail_1': (128, 128)}, paint=dict(cloth=(226, 90, 130)))
    return B


def main(out=OUT):
    os.makedirs(out, exist_ok=True)
    H, A = cut_humans(), cut_animals()
    LH, LA = Library(), Library()
    figs = build_humans(H, LH)
    beasts = build_animals(A, H, LA)
    lib = {'version': 3, 'cell': C.N, 'ground': 238,
           'humans': {'atlas': 'humans.png', 'size': LH.pack(os.path.join(out, 'humans.png')), 'parts': LH.parts, 'figures': figs},
           'animals': {'atlas': 'animals.png', 'size': LA.pack(os.path.join(out, 'animals.png')), 'parts': LA.parts, 'figures': beasts}}
    lib = json.loads(json.dumps(lib, default=float))
    dump = lambda n, d: json.dump(d, open(os.path.join(out, n), 'w'), separators=(',', ':'), default=float)
    dump('clips.json', clips.table())
    dump('catalog.json', catalog.build(lib))
    dump('library.json', lib)
    shutil.copy(os.path.join(HERE, '../../assets/rigs/two_bone_ik.gd'), os.path.join(out, '../two_bone_ik.gd'))
    M = lambda n: json.load(open(os.path.join(HERE, '../../assets/rigs', n)))
    rigs = {'citizen': M('citizen_master_v2.json')['bones'], **{k: v['bones'] for k, v in M('animal_master_v2.json')['rigs'].items()}}
    rigs['wolf'] = rigs['dog']
    dump('skeletons.json', rigs)
    for k in ('humans', 'animals'):
        P = lib[k]['parts']
        print(k, len(P), 'parts, atlas', lib[k]['size'], sum(len(p['v']) // 2 for p in P.values()), 'vertices')


if __name__ == '__main__':
    main(*sys.argv[1:])
