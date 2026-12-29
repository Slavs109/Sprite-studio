"""Skeleton (43 citizen joints + documented extensions), skin weights, retargeting and baked secondary motion.
Working space is Blender (Z up, facing -Y); C converts to glTF (Y up, facing +Z)."""
import numpy as np, json, gzip, struct, os
from geo import *
C = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0.]])
CITIZEN = [('root', None), ('pelvis', 'root'), ('spine_lower', 'pelvis'), ('spine_upper', 'spine_lower'), ('chest', 'spine_upper'), ('neck', 'chest'), ('head', 'neck'), ('jaw', 'head'), ('eye_l', 'head'), ('eye_r', 'head'), ('brow_l', 'head'), ('brow_r', 'head'), ('hair_front', 'head'), ('hair_back', 'head')] + \
 [x for d in 'lr' for x in [(f'clavicle_{d}', 'chest'), (f'upper_arm_{d}', f'clavicle_{d}'), (f'forearm_{d}', f'upper_arm_{d}'), (f'hand_{d}', f'forearm_{d}'), (f'thumb_{d}', f'hand_{d}'), (f'fingers_{d}', f'hand_{d}')] + ([('offhand', 'hand_l')] if d == 'l' else [('tool', 'hand_r'), ('nock', 'tool')])] + \
 [('cape_upper', 'chest'), ('cape_lower', 'cape_upper')] + [x for d in 'lr' for x in [(f'thigh_{d}', 'pelvis'), (f'shin_{d}', f'thigh_{d}'), (f'foot_{d}', f'shin_{d}'), (f'toe_{d}', f'foot_{d}')]] + [('coat_l', 'pelvis'), ('coat_r', 'pelvis'), ('skirt_front', 'pelvis'), ('skirt_back', 'pelvis')]
SK = ['skirt_front', 'skirt_fl', 'coat_l', 'skirt_bl', 'skirt_back', 'skirt_br', 'coat_r', 'skirt_fr']   # every 45 deg from the front towards her left
EXT = [x for d in 'lr' for x in [(f'thumb_tip_{d}', f'thumb_{d}'), (f'index_{d}', f'hand_{d}'), (f'index_tip_{d}', f'index_{d}'), (f'fingers_tip_{d}', f'fingers_{d}')]] + [(n, 'pelvis') for n in SK if n[-3:-1] in ('_f', '_b') and n not in ('skirt_front', 'skirt_back')] + \
 [x for n in SK for x in [(n + '_2', n), (n + '_3', n + '_2')]] + [x for c in ('hair_l', 'hair_r', 'hair_bl', 'hair_br') for x in [(c + '_1', 'head'), (c + '_2', c + '_1'), (c + '_3', c + '_2')]] + [('sleeve_l', 'forearm_l'), ('sleeve_r', 'forearm_r'), ('hat_1', 'head'), ('hat_2', 'hat_1'), ('hat_3', 'hat_2'), ('cape_tip', 'cape_lower')]
MP = {'spine_01': 'spine_lower', 'spine_02': 'spine_upper', 'spine_03': 'chest', 'neck_01': 'neck', 'head': 'head', 'pelvis': 'pelvis'}
for d in 'lr':
    MP.update({f'clavicle_{d}': f'clavicle_{d}', f'upperarm_{d}': f'upper_arm_{d}', f'lowerarm_{d}': f'forearm_{d}', f'hand_{d}': f'hand_{d}', f'thigh_{d}': f'thigh_{d}', f'calf_{d}': f'shin_{d}', f'foot_{d}': f'foot_{d}', f'ball_{d}': f'toe_{d}', f'thumb_01_{d}': f'thumb_{d}', f'thumb_02_{d}': f'thumb_{d}', f'thumb_03_{d}': f'thumb_tip_{d}', f'index_01_{d}': f'index_{d}', f'index_02_{d}': f'index_tip_{d}', f'index_03_{d}': f'index_tip_{d}'})
    for f in ('middle', 'ring', 'pinky'): MP.update({f'{f}_01_{d}': f'fingers_{d}', f'{f}_02_{d}': f'fingers_tip_{d}', f'{f}_03_{d}': f'fingers_tip_{d}'})
def q2m(q): x, y, z, w = np.moveaxis(np.asarray(q, float), -1, 0); return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1), np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1), np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)
def m2q(M):
    from scipy.spatial.transform import Rotation as Ro
    s = M.shape[:-2]; return Ro.from_matrix(M.reshape(-1, 3, 3)).as_quat().reshape(*s, 4)
def between(a, b):
    a, b = unit(np.asarray(a, float)), unit(np.asarray(b, float)); v = np.cross(a, b); c = (a * b).sum(-1)[..., None, None]; K = np.zeros(v.shape[:-1] + (3, 3)); K[..., 0, 1] = -v[..., 2]; K[..., 0, 2] = v[..., 1]; K[..., 1, 0] = v[..., 2]; K[..., 1, 2] = -v[..., 0]; K[..., 2, 0] = -v[..., 1]; K[..., 2, 1] = v[..., 0]; return np.eye(3) + K + K @ K / np.maximum(1 + c, 1e-3)
class Rig:
    def __init__(s, kit):
        j = kit.j; s.kit = kit; s.names = [n for n, _ in CITIZEN + EXT]; s.par = [None if p is None else s.names.index(p) for p in [p for _, p in CITIZEN + EXT]]; s.ix = {n: i for i, n in enumerate(s.names)}
        assert all(p is None or p < i for i, p in enumerate(s.par)); P = {'root': (0, 0, 0), 'pelvis': j['pelvis'], 'spine_lower': j['spine-3'], 'spine_upper': j['spine-2'], 'chest': j['spine-1'], 'neck': j['neck'], 'head': j['head'] + [0, .015, -.045], 'jaw': [0, -.075, .895], 'hair_front': [0, -.12, 1.07], 'hair_back': [0, .06, 1.03]}
        s.R0 = {}
        for d, sg in (('l', 1), ('r', -1)):
            f = lambda i, k: j[f'{d}-finger-{i}-{k}']; P.update({f'eye_{d}': kit.b.eyeL * [sg, 1, 1], f'brow_{d}': kit.b.eyeL * [sg, 1, 1] + [0, -.03, .045], f'clavicle_{d}': j[f'{d}-clavicle'], f'upper_arm_{d}': j[f'{d}-shoulder'], f'forearm_{d}': j[f'{d}-elbow'], f'hand_{d}': j[f'{d}-hand'], f'thumb_{d}': f(1, 2), f'thumb_tip_{d}': f(1, 3), f'index_{d}': f(2, 1), f'index_tip_{d}': f(2, 2), f'fingers_{d}': (f(3, 1) + f(4, 1)) / 2, f'fingers_tip_{d}': (f(3, 2) + f(4, 2)) / 2, f'thigh_{d}': j[f'{d}-upper-leg'], f'shin_{d}': j[f'{d}-knee'], f'foot_{d}': j[f'{d}-ankle'], f'toe_{d}': j[f'{d}-foot-1']})
            H = j[f'{d}-hand']; mid = (f(2, 1) + f(5, 1)) / 2; fd = unit((f(3, 1) + f(4, 1)) / 2 - H); ac = unit(f(2, 1) - f(5, 1)); ac = unit(ac - fd * (ac @ fd)); pn = np.cross(ac, fd) * sg; thumbside = f(1, 3) - mid
            if pn @ (f(3, 4) - f(3, 1)) < 0: pn = -pn     # palm normal: relaxed fingers curl towards the palm
            s.palm = getattr(s, 'palm', {}); s.palm[d] = (fd, ac, pn, mid); n = 'offhand' if d == 'l' else 'tool'; P[n] = mid + pn * .0225 + fd * .006; z = ac; x = unit(pn) * -1; x = unit(x - z * (x @ z)); s.R0[n] = np.stack([x, np.cross(z, x), z], 1)
        P['nock'] = P['tool'] + s.R0['tool'][:, 2] * .10; s.R0['nock'] = s.R0['tool']
        for i, n in enumerate(SK):
            a = np.radians(45 * i); u = np.array([np.sin(a), -np.cos(a), 0])
            for q, (z, r) in enumerate(((.535, .095), (.395, .138), (.255, .178))): P[n + ('', '_2', '_3')[q]] = u * r * [1, .93, 1] + [0, kit.cy(z), z]
        for c, az in (('hair_l', 78), ('hair_r', -78), ('hair_bl', 150), ('hair_br', -150)):
            a = np.radians(az); u = np.array([np.sin(a), -np.cos(a), 0])
            for q, (z, r) in enumerate(((.905, .150), (.780, .172), (.655, .170))): P[f'{c}_{q + 1}'] = u * r + [0, -.035, z]
        for d in 'lr': e, h = P[f'forearm_{d}'], P[f'hand_{d}']; P[f'sleeve_{d}'] = e + (h - e) * .62 + [0, 0, -.012]
        R, O, cen = kit.hatf; n = len(cen)
        for q, t in enumerate((.30, .55, .78)): P[f'hat_{q + 1}'] = R @ cen[int(t * (n - 1))] + O
        s.hatend = R @ cen[-1] + O; P.update({'cape_upper': (0, .055, .775), 'cape_lower': (0, .125, .56), 'cape_tip': (0, .165, .35)}); s.P = np.array([np.asarray(P[n], float) for n in s.names]); s.Rr = np.stack([s.R0.get(n, np.eye(3)) for n in s.names])
        # chains for the secondary bake: joints, end point, stiffness, gravity share, collision radius
        e = lambda n, end, k, g, rad, coll: ([s.ix[x] for x in n], np.asarray(end, float), k, g, rad, coll); s.chains = []
        for i, n in enumerate(SK): a = np.radians(45 * i); s.chains.append(e([n, n + '_2', n + '_3'], np.array([np.sin(a) * .218, -np.cos(a) * .203, .118]) + [0, -.03, 0], 60, .80, (.030, .022, .006, .004, .004, .004, .006, .022)[i], 'legs'))
        for c, az in (('hair_l', 78), ('hair_r', -78), ('hair_bl', 150), ('hair_br', -150)): a = np.radians(az); s.chains.append(e([f'{c}_{q}' for q in (1, 2, 3)], np.array([np.sin(a) * .165, -np.cos(a) * .165 - .035, .53]), 75, .72, .030, 'torso'))
        for d in 'lr': s.chains.append(e([f'sleeve_{d}'], s.P[s.ix[f'sleeve_{d}']] + [0, 0, -.105], 85, .82, .012, None))
        s.chains.append(e(['hat_1', 'hat_2', 'hat_3'], s.hatend, 190, .0, 0, None)); s.chains.append(e(['cape_upper', 'cape_lower', 'cape_tip'], (0, .20, .15), 60, .70, .035, 'torso'))
    # ---- weights -----------------------------------------------------------
    def bodyw(s, V):
        b = s.kit.b
        if not hasattr(s, 'BW'): s.BW = np.zeros((13380, len(s.names))); [np.add.at(s.BW, (slice(None), s.ix[MP[n]]), b.WX[:13380, i]) for i, n in enumerate(b.bn)]
        d, i = s.kit.body.t.query(V, k=5); w = 1 / (d + 2e-3) ** 2; w /= w.sum(1, keepdims=True); return (s.BW[i] * w[..., None]).sum(1)
    def one(s, n, V): W = np.zeros((len(V), len(s.names))); W[:, s.ix[n]] = 1; return W
    def weights(s, m, w):
        V = m.V; n = len(V); ix = s.ix; W = np.zeros((n, len(s.names)))
        if w == 'body': return s.bodyw(V)
        if w == 'pel': W = s.bodyw(V * [.6, 1, 1]); W[:, [i for i, x in enumerate(s.names) if x not in ('pelvis', 'spine_lower', 'spine_upper')]] = 0; W[:, ix['pelvis']] += 1e-3; return W / W.sum(1, keepdims=True)
        if w in ('tool', 'offhand'): return s.one(w, V)
        if w == 'prop': return s.one('root', V)
        if w[0] == 'bone': return s.one(w[1], V)
        if w[0] == 'two': return .5 * s.one(w[1], V) + .5 * s.one(w[2], V)
        if w[0] == 'eye': return s.one('eye_l' if w[1] else 'eye_r', V)
        if w[0] == 'leg':
            W = s.bodyw(V); keep = [ix[f'{b}_{w[1]}'] for b in ('shin', 'foot', 'toe')]; X = np.zeros_like(W); X[:, keep] = W[:, keep]; X[:, keep[0]] += 1e-6; return X / X.sum(1, keepdims=True)
        if w[0] == 'sleeve':
            d = w[1]; W = s.bodyw(V); ok = [ix[f'{b}_{d}'] for b in ('clavicle', 'upper_arm', 'forearm')] + [ix['chest']]; X = np.zeros_like(W); X[:, ok] = W[:, ok]; E, H = s.P[ix[f'forearm_{d}']], s.P[ix[f'hand_{d}']]; ax = unit(H - E); t = (V - E) @ ax / np.linalg.norm(H - E); X[t > .25] = 0; X[t > .25, ix[f'forearm_{d}']] = 1; X[:, ix[f'forearm_{d}']] += 1e-6; X /= X.sum(1, keepdims=True)
            perp = V - E - ((V - E) @ ax)[:, None] * ax; low = smooth((-perp[:, 2] - .012) / .085) * smooth((t - .30) / .45); X *= (1 - low)[:, None]; X[:, ix[f'sleeve_{d}']] += low; return X
        if w == 'skirt':
            c = V - np.stack([0 * V[:, 2], s.kit.cy(V[:, 2]), 0 * V[:, 2]], 1); a = np.degrees(np.arctan2(c[:, 0], -c[:, 1])) % 360 / 45; i0 = np.floor(a).astype(int) % 8; f = smooth(a - np.floor(a)); z = V[:, 2]
            lv = np.stack([smooth((z - .515) / .06), np.zeros(n), np.zeros(n), np.zeros(n)], 1); r = 1 - lv[:, 0]; a3 = 1 - smooth((z - .215) / .09); a2 = (1 - smooth((z - .355) / .09)) * (1 - a3); lv[:, 3] = r * a3; lv[:, 2] = r * a2; lv[:, 1] = r * (1 - a3 - a2); B = s.weights(M(V, [], np.zeros((0, 2))), 'pel'); W = B * lv[:, :1]
            for q, sfx in enumerate(('', '_2', '_3')):
                for k, ff in ((i0, 1 - f), ((i0 + 1) % 8, f)): W[np.arange(n), [ix[SK[x] + sfx] for x in k]] += lv[:, q + 1] * ff
            return W
        if w[0] == 'hair':
            sg, az = w[1], w[2]; f = smooth((az - 95) / 40); cs = [('hair_l' if sg > 0 else 'hair_r', 1 - f), ('hair_bl' if sg > 0 else 'hair_br', f)]; z = V[:, 2]; h = smooth((z - .865) / .075); a3 = 1 - smooth((z - .615) / .08); a2 = (1 - smooth((z - .740) / .08)) * (1 - a3); W[:, ix['head']] = h
            for c, k in cs:
                for q, x in ((1, 1 - a2 - a3), (2, a2), (3, a3)): W[:, ix[f'{c}_{q}']] += (1 - h) * x * k
            return W
        if w[0] == 'hat':
            k = w[1]; L = w[2]
            if k == 'hat0': return s.one('head', V)
            if k == 'hatt': return s.one('hat_3', V)
            cen = s.kit.hatf[2]; t = L; g = [smooth((t - c) / .16 + .5) for c in (.30, .55, .78)]; W[:, ix['head']] = 1 - g[0]; W[:, ix['hat_1']] = g[0] - g[0] * g[1]; W[:, ix['hat_2']] = g[0] * g[1] * (1 - g[2]); W[:, ix['hat_3']] = g[0] * g[1] * g[2]; return W
        if w == 'cape':
            z = V[:, 2]; B = np.zeros_like(W); B[:, ix['chest']] = 1; h = smooth((z - .69) / .08); a3 = 1 - smooth((z - .31) / .09); a2 = (1 - smooth((z - .51) / .09)) * (1 - a3); W[:, ix['chest']] = h
            for nme, x in (('cape_upper', 1 - a2 - a3), ('cape_lower', a2), ('cape_tip', a3)): W[:, ix[nme]] = (1 - h) * x
            return W
        raise KeyError(w)
    # ---- kinematics -------------------------------------------------------------
    def fk(s, L, root):
        """L: (T,B,3,3) local rotations relative to a rest where every joint frame is its Rr; root: pelvis offset (T,3)."""
        T = len(L); W = np.zeros((T, len(s.names), 3, 3)); X = np.zeros((T, len(s.names), 3))
        for i, p in enumerate(s.par):
            if p is None: W[:, i] = L[:, i]; X[:, i] = s.P[i]
            else: W[:, i] = W[:, p] @ L[:, i]; o = s.P[i] - s.P[p]; X[:, i] = X[:, p] + np.einsum('tij,j->ti', W[:, p], o) + (root if s.names[i] == 'pelvis' else 0)
        return W, X
    # W here is the *delta* rotation (world, from rest); mesh and rest-frame handling stay trivial
# ---------------------------------------------------------------------- source clips
class Src:
    def __init__(s, path):
        b = gzip.open(path).read() if path.endswith('.gz') else open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; d = s.d = json.loads(b[20:20 + n]); s.bin = b[28 + n:]; sk = d['skins'][0]; s.j = sk['joints']; s.names = [d['nodes'][i]['name'] for i in s.j]; I = s.acc(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1); W = np.linalg.inv(I); s.bind = W; s.par = {}
        for i, nd in enumerate(d['nodes']):
            for c in nd.get('children', []): s.par[c] = i
        s.clips = {a['name']: a for a in d['animations']}
    def acc(s, i):
        a = s.d['accessors'][i]; v = s.d['bufferViews'][a['bufferView']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]; t = {5126: '<f4', 5123: '<u2', 5121: 'u1', 5122: '<i2'}[a['componentType']]; return np.frombuffer(s.bin, t, a['count'] * k, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(a['count'], k).astype(float)
    def sample(s, name, fps=30):
        a = s.clips[name]; ch = {}; dur = 0
        for c in a['channels']: sm = a['samplers'][c['sampler']]; t = s.acc(sm['input'])[:, 0]; dur = max(dur, t[-1]); ch[(c['target']['node'], c['target']['path'])] = (t, s.acc(sm['output']), sm.get('interpolation', 'LINEAR'))
        T = max(2, int(round(dur * fps)) + 1); tt = np.linspace(0, dur, T); Wm = {}
        def val(n, p, df):
            if (n, p) not in ch: return np.repeat(np.array(s.d['nodes'][n].get(p, df), float)[None], T, 0)
            t, v, itp = ch[(n, p)]
            if len(t) == 1: return np.repeat(v[:1], T, 0)
            if itp == 'CUBICSPLINE': v = v[1::3]
            i = np.clip(np.searchsorted(t, tt, 'right') - 1, 0, len(t) - 2); f = np.clip((tt - t[i]) / np.maximum(t[i + 1] - t[i], 1e-9), 0, 1)[:, None]
            if itp == 'STEP': f = (f >= 1).astype(float)
            A, B = v[i], v[i + 1]
            if p == 'rotation': B = np.where((A * B).sum(1, keepdims=True) < 0, -B, B); q = A + (B - A) * f; return q / np.linalg.norm(q, axis=1, keepdims=True)
            return A + (B - A) * f
        def world(n):
            if n in Wm: return Wm[n]
            M_ = np.zeros((T, 4, 4)); M_[:, 3, 3] = 1; M_[:, :3, :3] = q2m(val(n, 'rotation', [0, 0, 0, 1])) * val(n, 'scale', [1, 1, 1])[:, None, :]; M_[:, :3, 3] = val(n, 'translation', [0, 0, 0]); Wm[n] = world(s.par[n]) @ M_ if n in s.par else M_; return Wm[n]
        return dur, {s.names[i]: world(j) for i, j in enumerate(s.j)}
KK = {'pelvis': 'hips', 'spine_lower': 'spine', 'spine_upper': 'spine', 'chest': 'chest', 'neck': ('chest', 'head'), 'head': 'head'}
for d in 'lr': KK.update({f'clavicle_{d}': 'chest', f'upper_arm_{d}': f'upperarm.{d}', f'forearm_{d}': f'lowerarm.{d}', f'hand_{d}': f'hand.{d}', f'thigh_{d}': f'upperleg.{d}', f'shin_{d}': f'lowerleg.{d}', f'foot_{d}': f'foot.{d}', f'toe_{d}': f'toes.{d}'})
CT = {n: n for n in ['pelvis', 'spine_lower', 'spine_upper', 'chest', 'neck', 'head'] + [f'{b}_{d}' for d in 'lr' for b in ('clavicle', 'upper_arm', 'forearm', 'hand', 'thigh', 'shin', 'foot', 'toe')]}
NEXT = {f'{a}_{d}': f'{b}_{d}' for d in 'lr' for a, b in (('upper_arm', 'forearm'), ('forearm', 'hand'), ('thigh', 'shin'), ('shin', 'foot'))}
def orth(R): U, _, Vt = np.linalg.svd(R); return U @ Vt
class Retarget:
    def __init__(s, rig, src, mp, mirror=False):
        s.r, s.s, s.mp = rig, src, mp; s.Mx = np.diag([-1, 1, 1.]) if mirror else np.eye(3); s.K = C.T @ s.Mx; ix = {n: i for i, n in enumerate(src.names)}; s.B = {n: orth(src.bind[ix[n]][:3, :3]) for n in src.names}; pos = {n: s.K @ src.bind[ix[n]][:3, 3] for n in src.names}; s.pos = pos; s.A = {}
        inv = {v: k for k, v in mp.items() if isinstance(v, str)}
        for n in mp:
            A = np.eye(3)
            if n in NEXT: a, b = mp[n], mp[NEXT[n]]; A = between(rig.P[rig.ix[NEXT[n]]] - rig.P[rig.ix[n]], pos[b] - pos[a])
            s.A[n] = A
        for d in 'lr':  # hands: fingers follow the source hand axis; palm turned with the forearm
            fd, ac, pn, _ = rig.palm[d]; w = mp[f'hand_{d}']; e = mp[f'forearm_{d}']; ax = unit(pos[w] - pos[e]); ref = rig.palm[d]; up = np.array([0, -1, 0.]) if not mirror else None
            A = s.A[f'forearm_{d}']
            if not mirror:   # KayKit T-pose: grip axis points forward (-Y), palm down
                X = np.stack([fd, ac, np.cross(fd, ac)], 1); f2 = ax; a2 = unit(up - f2 * (up @ f2)); Y = np.stack([f2, a2, np.cross(f2, a2)], 1); A = Y @ X.T
            s.A[f'hand_{d}'] = A
        s.ratio = rig.P[rig.ix['pelvis']][2] / pos[mp['pelvis']][2]
        f = [mp[f'foot_{d}'] for d in 'lr']; t = [mp[f'toe_{d}'] for d in 'lr']; s.ft = f, t
    def clip(s, name):
        dur, W = s.s.sample(name); r = s.r; T = len(next(iter(W.values()))); D = np.repeat(np.eye(3)[None, None], T, 0).repeat(len(r.names), 1); full = {}
        def delta(n): R = W[n][:, :3, :3]; R = R / np.linalg.norm(R, axis=1, keepdims=True); return s.K @ (R @ s.B[n].T) @ s.K.T
        for n, m in s.mp.items():
            if isinstance(m, tuple): a, b = m2q(delta(m[0])), m2q(delta(m[1])); b = np.where((a * b).sum(-1, keepdims=True) < 0, -b, b); q = a + b; R = q2m(q / np.linalg.norm(q, axis=-1, keepdims=True))
            else: R = delta(m)
            if n == 'spine_lower' and s.mp is KK: a, b = m2q(delta('hips')), m2q(R); b = np.where((a * b).sum(-1, keepdims=True) < 0, -b, b); q = a + b; R = q2m(q / np.linalg.norm(q, axis=-1, keepdims=True))
            full[n] = R @ s.A[n]
        L = D.copy(); G = {}
        for i, n in enumerate(r.names):
            p = r.par[i]; Gp = G[p] if p is not None else np.repeat(np.eye(3)[None], T, 0); G[i] = full.get(n, Gp); L[:, i] = np.swapaxes(Gp, 1, 2) @ G[i]
        hp = W[s.mp['pelvis']][:, :3, 3] @ s.K.T; root = (hp - s.pos[s.mp['pelvis']]) * s.ratio
        # ground contact: match source sole clearance
        _, X = r.fk(L, root); Wd, _ = r.fk(L, root); sole = []
        for d in 'lr':
            i, t = r.ix[f'foot_{d}'], r.ix[f'toe_{d}']; q = r.P[i]
            for o in (np.array([q[0], q[1] + .035, 0.012]), np.array([r.P[t][0], r.P[t][1] - .03, .012]), np.array([r.P[t][0] + (.004 if d == 'l' else -.004), r.P[t][1] - .085, .014])): sole.append(X[:, i, 2] + (Wd[:, i] @ (o - q))[:, 2])
        ours = np.min(sole, 0) - .012; ss = []
        for d in 'lr':
            for nm in (s.mp[f'foot_{d}'], s.mp[f'toe_{d}']): ss.append((W[nm][:, :3, 3] @ s.K.T)[:, 2] - s.pos[nm][2])
        theirs = np.maximum(np.min(ss, 0), 0) * s.ratio; low = X[:, r.ix['pelvis'], 2] < .24   # lying clips keep the body, not the feet, on the floor
        root[:, 2] += np.where(low, 0, theirs - ours); 
        if low.any():
            _, X = r.fk(L, root); m = np.min([X[:, r.ix[n], 2] - rr for n, rr in (('pelvis', .085), ('chest', .085), ('head', .10), ('foot_l', .035), ('foot_r', .035), ('hand_l', .02), ('hand_r', .02))], 0); root[:, 2] = np.where(low, root[:, 2] - np.minimum(m, 0), root[:, 2])
        return dur, L, root
def arm_ik(r, L, root, side, target, axis=(0, 0, 1.), palm=None, w=1.):
    """Two-bone IK that also aims the held prop: grip axis -> `axis`, palm normal -> `palm` (world, per frame or constant)."""
    T = len(L); W, X = r.fk(L, root); u, f, h, t = (r.ix[n + side] for n in ('upper_arm_', 'forearm_', 'hand_')) + () if False else (r.ix['upper_arm_' + side], r.ix['forearm_' + side], r.ix['hand_' + side], r.ix['tool' if side == 'r' else 'offhand']); fd, ac, pn, _ = r.palm[side]; ax = np.broadcast_to(np.asarray(axis, float), (T, 3)); pl = np.broadcast_to(np.asarray(palm, float), (T, 3)); tg = np.broadcast_to(np.asarray(target, float), (T, 3)); ax = unit(ax); pl = unit(pl - ax * (pl * ax).sum(1, keepdims=True)); p0 = unit(pn - ac * (pn @ ac)); A = np.stack([ac, p0, np.cross(ac, p0)], 1); B = np.stack([ax, pl, np.cross(ax, pl)], 2); Rh = B @ A.T
    wr = tg - np.einsum('tij,j->ti', Rh, r.P[t] - r.P[h]); S = X[:, u]; a, b = np.linalg.norm(r.P[f] - r.P[u]), np.linalg.norm(r.P[h] - r.P[f]); d = wr - S; dl = np.clip(np.linalg.norm(d, axis=1), .02, (a + b) * .995); dn = unit(d); sg = 1 if side == 'l' else -1; pole = np.array([sg * .55, .45, -.75]); pv = unit(pole - dn * (dn @ pole)[:, None]); ca = np.clip((a * a + dl ** 2 - b * b) / (2 * a * dl), -1, 1); E = S + dn * (a * ca)[:, None] + pv * (a * np.sqrt(1 - ca ** 2))[:, None]; Hd = S + dn * dl[:, None]
    r0u, r0f = r.P[f] - r.P[u], r.P[h] - r.P[f]
    def frame(d, p): d = unit(d); q = unit(p - d * (p * d).sum(-1, keepdims=True)); return np.stack([d, q, np.cross(d, q)], -1)
    n0 = np.array([sg * .3, .8, -.3]); Ru = frame(E - S, np.broadcast_to(pv, E.shape)) @ frame(r0u, n0).T; hx = np.einsum('tij,j->ti', Rh, fd); Rf0 = between(np.einsum('tij,j->ti', Ru, r0f), Hd - E) @ Ru
    # share the wrist twist with the forearm
    P_ = r.par[u]; L = L.copy(); Lu = np.swapaxes(W[:, P_], 1, 2) @ Ru; Lf = np.swapaxes(Ru, 1, 2) @ Rf0; Lh = np.swapaxes(Rf0, 1, 2) @ Rh
    q = m2q(Lh); axf = unit(r0f); tw = 2 * np.arctan2((q[:, :3] @ axf) * np.sign(q[:, 3] + 1e-12), np.abs(q[:, 3])); from_ = np.stack([rot(axf, np.degrees(x) * .5) for x in tw]); Lf = Lf @ from_; Lh = np.swapaxes(from_, 1, 2) @ Lh
    def mix(A, B): a, b = m2q(A), m2q(B); b = np.where((a * b).sum(-1, keepdims=True) < 0, -b, b); k = np.broadcast_to(np.asarray(w, float), (T,))[:, None]; q = a * (1 - k) + b * k; return q2m(q / np.linalg.norm(q, axis=-1, keepdims=True))
    L[:, u], L[:, f], L[:, h] = mix(L[:, u], Lu), mix(L[:, f], Lf), mix(L[:, h], Lh); return L
def seg_push(p, a, b, r):
    ab = b - a; t = np.clip(((p - a) * ab).sum(-1) / ((ab * ab).sum(-1) + 1e-9), 0, 1)[..., None]; q = a + ab * t; d = p - q; l = np.linalg.norm(d, axis=-1, keepdims=True); return q + d / (l + 1e-9) * np.maximum(l, r)
def secondary(r, L, root, dur, loop):
    """Damped spring chains with leg and torso collision, baked onto hair, skirt, sleeves, hat and cape joints."""
    T = len(L); L = L.copy(); W, X = r.fk(L, root); N = T - 1 if loop else T; dt = dur / max(T - 1, 1); sub = 4; h = dt / sub; ix = r.ix; passes = 3 if loop else 1
    LS, LR = [], []   # leg samples: thigh, knee, shin, boot
    for d in 'lr':
        A, B, F_, G_ = (X[:, ix[n + d]] for n in ('thigh_', 'shin_', 'foot_', 'toe_'))
        for P_, rr in ((A * .75 + B * .25, .074), (A * .45 + B * .55, .076), (A * .2 + B * .8, .076), (B, .076), (B * .5 + F_ * .5, .068), (F_, .060), (G_, .045)): LS.append(P_); LR.append(rr + .012)
    LS = np.stack(LS, 1); LR = np.array(LR)
    for J, end, k, g, rad, coll in r.chains:
        u0 = unit((end - r.P[ix['pelvis']]) * [1, 1, 0])
        rest = [r.P[i] for i in J] + [end]; p0 = r.par[J[0]]; off0 = rest[0] - r.P[p0]; seg = [rest[i + 1] - rest[i] for i in range(len(J))]; ln = [np.linalg.norm(x) for x in seg]; m = len(J); pos = None; res = np.zeros((T, m, 3))
        for ps in range(passes):
            for f in range(N if loop else T):
                f1 = (f + 1) % N if loop else min(f + 1, T - 1); subs = sub if not (not loop and f == 0 and pos is None) else 1
                for u in range(sub):
                    a = u / sub if (loop or f) else 1.; ff, fg = (f - 1) % N if loop else max(f - 1, 0), f; Rp = W[ff, p0] * (1 - a) + W[fg, p0] * a; Rp = orth(Rp); o = X[ff, p0] * (1 - a) + X[fg, p0] * a + Rp @ off0
                    rg = []; prev = Rp; tgt = []; q = o
                    yaw = np.arctan2(Rp[1, 0], Rp[0, 0]); Ry = rot((0, 0, 1), np.degrees(yaw))
                    if pos is None:
                        pos = []; 
                        for s_ in seg: d = unit((1 - g) * (Rp @ s_) + g * (Ry @ s_)); q = q + d * np.linalg.norm(s_); pos.append(q)
                        pos = np.array(pos); vel = np.zeros_like(pos)
                    base = o; Rc = Rp
                    for i in range(m):
                        dirr = (1 - g) * unit(Rc @ seg[i]) + g * unit(Ry @ seg[i]); t = base + unit(dirr) * ln[i]; c = 2 * np.sqrt(k * (1 + .4 * i)) * .62; acc = k * (1.25 - .22 * i) * 2.2 * (t - pos[i]) - c * vel[i] * 1.25; vel[i] += acc * h; p = pos[i] + vel[i] * h
                        lim = {'legs': 34, 'torso': 46}.get(coll, 60) + 7 * i; td = unit(dirr); pd = unit(p - base); ca = pd @ td   # bounded lag
                        if ca < np.cos(np.radians(lim)): q_ = unit(pd - td * ca); p = base + ln[i] * (td * np.cos(np.radians(lim)) + q_ * np.sin(np.radians(lim)))
                        if coll == 'legs':
                            for _ in range(14):   # drape: stay outside the support function of both legs in this chain's direction
                                p = base + unit(p - base) * ln[i]; dz = p[2] - LS[fg, :, 2]; need = ((LS[fg, :, :2] - X[fg, ix['pelvis'], :2]) @ (Ry @ u0)[:2] + LR - np.where(dz < 0, -.55 * dz, .9 * dz)).max(); have = (p - X[fg, ix['pelvis']])[:2] @ (Ry @ u0)[:2]
                                if need <= have + 1e-4: break
                                p = p + (Ry @ u0) * (need - have) * 1.3; q_ = base + unit(p - base) * ln[i]; p = q_
                        elif coll == 'torso': p = seg_push(p, X[fg, ix['pelvis']], X[fg, ix['neck']], .092 + rad)
                        p[2] = max(p[2], .02)
                        p = base + unit(p - base) * ln[i]; vel[i] = (p - pos[i]) / h * .5 + vel[i] * .5; pos[i] = p; Rc = between(Rc @ seg[i], p - base) @ Rc; base = p
                res[f] = pos
        if loop: res[-1] = res[0]
        G = W[:, p0]; b0 = X[:, p0] + np.einsum('tij,j->ti', G, off0)
        for i, jn in enumerate(J): R = between(np.einsum('tij,j->ti', G, seg[i]), res[:, i] - b0); L[:, jn] = np.swapaxes(G, 1, 2) @ (R @ G); G = R @ G; b0 = res[:, i]
    return L
