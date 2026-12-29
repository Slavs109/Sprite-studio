"""MakeHuman/MPFB2 CC0 base mesh -> stylised semi-chibi adult female. Pure numpy.
Blender axes: Z up, character faces -Y, her left is +X. Units: metres."""
import gzip, json, os, numpy as np
D = os.environ.get('MPFB_DATA', 'mpfb2/src/mpfb/data')
def load_obj():
    V, VT, F, FT, G = [], [], [], [], []
    g = None
    for l in open(D + '/3dobjs/base.obj'):
        t = l.split()
        if not t: continue
        if t[0] == 'v': V.append([float(a) for a in t[1:4]])
        elif t[0] == 'vt': VT.append([float(a) for a in t[1:3]])
        elif t[0] == 'g': g = t[1]
        elif t[0] == 'f':
            F.append([int(a.split('/')[0]) - 1 for a in t[1:]]); FT.append([int(a.split('/')[1]) - 1 for a in t[1:]]); G.append(g)
    return np.array(V), np.array(VT), F, FT, np.array(G)
def target(V, path, w):
    with gzip.open(f'{D}/targets/{path}.target.gz', 'rt') as f:
        for l in f:
            if l[0] == '#' or not l.strip(): continue
            i, x, y, z = l.split(); V[int(i)] += w * np.array([float(x), float(y), float(z)])
def lr(d): return {**{k.replace('@', 'l'): v for k, v in d.items()}, **{k.replace('@', 'r'): v for k, v in d.items()}}
MACRO = {'macrodetails/caucasian-female-young': .55, 'macrodetails/asian-female-young': .30, 'macrodetails/african-female-young': .15,
         'macrodetails/universal-female-young-averagemuscle-averageweight': 1.}
SHAPE = lr({'head/head-round': .55, 'head/head-fat-incr': .15, 'cheek/@-cheek-volume-incr': .55, 'cheek/@-cheek-bones-decr': .5,
  'chin/chin-width-decr': 1., 'chin/chin-height-decr': .35, 'chin/chin-prominent-incr': .25, 'chin/chin-bones-decr': 1., 'mouth/mouth-dimples-in': .5,
  'nose/nose-scale-vert-decr': .75, 'nose/nose-scale-horiz-decr': .6, 'nose/nose-scale-depth-decr': .55, 'nose/nose-point-up': .45,
  'nose/nose-width1-decr': .4, 'nose/nose-hump-decr': .5, 'nose/nose-curve-concave': .5, 'nose/nose-nostrils-width-decr': .4, 'nose/nose-flaring-decr': .5,
  'mouth/mouth-scale-horiz-decr': .45, 'mouth/mouth-lowerlip-volume-decr': .1, 'mouth/mouth-upperlip-volume-decr': .1, 'mouth/mouth-scale-vert-decr': .55, 'mouth/mouth-trans-up': .15, 'mouth/mouth-angles-up': 1.,
  'mouth/mouth-cupidsbow-incr': .4, 'mouth/mouth-laugh-lines-in': .4, 'eyes/@-eye-bag-decr': .8, 'eyes/@-eye-height2-incr': .55, 'eyes/@-eye-height3-incr': .5, 'eyes/@-eye-corner2-up': .35,
  'ears/@-ear-scale-decr': .5})
UNITS = {  # expression -> facial action units
 'blink_l': {'eye-left-closure': 1.}, 'blink_r': {'eye-right-closure': 1.},
 'happy': {'mouth-corner-puller': .80, 'mouth-part-later': .35, 'mouth-open': .13, 'eyebrows-left-up': .45, 'eyebrows-right-up': .45, 'eye-left-slit': .30, 'eye-right-slit': .30},
 'angry': {'eyebrows-left-down': 1.75, 'eyebrows-right-down': 1.75, 'eyebrows-left-extern-up': .5, 'eyebrows-right-extern-up': .5, 'mouth-depression': 1.5, 'mouth-compression': .4, 'nose-compression': .5, 'eye-left-slit': .3, 'eye-right-slit': .3},
 'surprised': {'eyebrows-left-up': 1.2, 'eyebrows-right-up': 1.2, 'eyebrows-left-inner-up': .4, 'eyebrows-right-inner-up': .4, 'eye-left-opened-up': .9, 'eye-right-opened-up': .9, 'mouth-open': .5, 'mouth-protusion': .4},
 'combat': {'eyebrows-left-down': 1.7, 'eyebrows-right-down': 1.7, 'eyebrows-left-extern-up': .5, 'eyebrows-right-extern-up': .5, 'eye-left-slit': .25, 'eye-right-slit': .25, 'mouth-retraction': .55, 'mouth-part-later': .5, 'mouth-corner-puller': .25},
 'smirk': {'mouth-corner-puller': .5, 'eyebrows-left-extern-up': .8, 'eyebrows-right-down': .3},
 'mouth_open': {'mouth-open': .55}, 'mouth_o': {'mouth-open': .35, 'mouth-pursing': .6, 'mouth-protusion': .5}, 'brows_up': {'eyebrows-left-up': 1., 'eyebrows-right-up': 1.}}
# source bone: (target joint name, along scale, girth scale)
S_LEG, S_TOR, S_ARM = .575, .63, .61
def smooth(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
class Base:
    def __init__(s):
        V, s.VT, s.F, s.FT, s.G = load_obj()
        for d in (MACRO, SHAPE):
            for k, w in d.items(): target(V, k, w)
        s.src = V; s.J = {}
        for g in set(s.G):
            if g.startswith('joint-'):
                s.J[g[6:]] = np.unique(np.concatenate([s.F[i] for i in np.where(s.G == g)[0]]))
        s.W = json.load(open(D + '/rigs/standard/weights.game_engine.json'))['weights']
        s.setup(V)
        s.V = s.stylise(V)
        s.expr = {}
        for n, u in UNITS.items():
            X = V.copy()
            for k, w in u.items(): target(X, 'expression/units/caucasian/' + k, w)
            s.expr[n] = s.stylise(X) - s.V
        s.joints = {k: s.V[i].mean(0) for k, i in s.J.items()}
        s.polish()
    def b(s, V): return np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1) * .1
    def setup(s, V):
        B = s.b(V); j = {k: B[i].mean(0) for k, i in s.J.items()}; s.j0 = j
        s.floor = B[:13380, 2].min()
        X = {}   # bone -> (origin, target origin, axis, along, girth)
        def unit(a): return a / np.linalg.norm(a)
        def add(n, o, to, tail, al, gi): X[n] = (o, np.array(to), unit(tail - o), al, gi)
        for d, D_ in (('l', 1), ('r', -1)):
            hip = j[f'{d}-upper-leg']; kn = j[f'{d}-knee']; an = j[f'{d}-ankle']; ft = j[f'{d}-foot-1']; tt = j[f'{d}-foot-2']
            s.hz = getattr(s, 'hz', None)
            foot = .86
            anT = np.array([an[0] * .80, an[1] * .8, (an[2] - s.floor) * foot])
            knT = np.array([kn[0] * .84, kn[1] * .8, anT[2] + (kn - an)[2] * S_LEG]); hipT = np.array([hip[0] * .88, hip[1] * .8, knT[2] + (hip - kn)[2] * S_LEG])
            add('foot_' + d, an, anT, ft, foot, foot); add('ball_' + d, ft, anT + (ft - an) * foot, tt, foot, foot)
            s._leg(X, 'calf_' + d, an, kn, anT, knT, .70); s._leg(X, 'thigh_' + d, kn, hip, knT, hipT, .69)
        pel = j['pelvis']; pT = np.array([0, pel[1] * .8, hipT[2] + (pel - hip)[2] * S_TOR])
        def tor(p): q = pT + (p - pel) * np.array([.69, .73, S_TOR]); return q
        s.tor = tor
        for n, a, c, gx in (('pelvis', 'pelvis', 'spine-4', .77), ('spine_01', 'spine-3', 'spine-2', .66), ('spine_02', 'spine-2', 'spine-1', .66), ('spine_03', 'spine-1', 'neck', .71)):
            X[n] = (j[a], tor(j[a]), np.array([0, 0, 1.]), S_TOR, gx)
        nk = tor(j['neck']); hdT = nk + (j['head'] - j['neck']) * np.array([1, .75, .85])
        X['neck_01'] = (j['neck'], nk, np.array([0, 0, 1.]), .85, .74)
        X['head'] = (j['head'], hdT, np.array([0, 0, 1.]), s.HEAD, s.HEAD)
        for d in 'lr':
            cl = j[f'{d}-clavicle']; sh = j[f'{d}-shoulder']; el = j[f'{d}-elbow']; ha = j[f'{d}-hand']
            X['clavicle_' + d] = (cl, tor(cl), unit(sh - cl), .69, .67)
            shT = tor(cl) + (sh - cl) * .69; elT = shT + (el - sh) * S_ARM; haT = elT + (ha - el) * S_ARM
            s._leg(X, 'upperarm_' + d, sh, el, shT, elT, .62); s._leg(X, 'lowerarm_' + d, el, ha, elT, haT, .66)
            HS = .84
            for b in s.W:
                if b.endswith('_' + d) and b.split('_')[0] in ('hand', 'index', 'middle', 'ring', 'pinky', 'thumb'):
                    X[b] = (ha, haT, np.array([0, 0, 1.]), HS, HS)
        s.X = X
        n = len(V); W = np.zeros((n, len(X))); s.bn = list(X)
        for i, b in enumerate(s.bn):
            for v, w in s.W.get(b, []): W[v, i] += w
        # helper joints: follow nearest body vertex
        s.WX = W
        miss = np.where(W.sum(1) < 1e-6)[0]; have = np.where(W[:13380].sum(1) > 1e-6)[0]
        from scipy.spatial import cKDTree
        t = cKDTree(B[have]); W[miss] = W[have[t.query(B[miss])[1]]]
        W /= W.sum(1, keepdims=True)
    HEAD = 1.62
    def _leg(s, X, n, a, c, aT, cT, g):
        X[n] = (a, aT, (c - a) / np.linalg.norm(c - a), np.linalg.norm(cT - aT) / np.linalg.norm(c - a), g, (cT - aT) / np.linalg.norm(cT - aT))
    def lbs(s, B):
        out = np.zeros_like(B)
        for i, b in enumerate(s.bn):
            x = s.X[b]; o, to, ax, al, gi = x[:5]; ax2 = x[5] if len(x) > 5 else ax
            d = B - o; t = d @ ax; per = d - t[:, None] * ax
            if len(x) > 5: per = per - (per @ ax2)[:, None] * ax2 + (per @ ax2)[:, None] * ax2 * 0
            out += s.WX[:, i:i + 1] * (to + t[:, None] * al * ax2 + per * gi)
        return out
    def stylise(s, V):
        B = s.lbs(s.b(V))
        if not hasattr(s, 'face'):
            jj = {k: B[i].mean(0) for k, i in s.J.items()}
            s.face = jj
        return s.headwarp(B)
    def headwarp(s, P):
        P = P.copy(); f = s.face; w = s.WX[:, s.bn.index('head')]
        H = f['head']; crown = 0
        eye = .5 * (f['l-eye'] + f['r-eye'])
        # 1. eyes: enlarge around each centre with smooth falloff; lower and widen
        for d, sg in (('l', 1), ('r', -1)):
            c = f[d + '-eye']; q = P - c
            r = np.sqrt((q[:, 0] / .056) ** 2 + (q[:, 2] / .058) ** 2 + (q[:, 1] / .080) ** 2)
            k = (1 - smooth((r - .30) / 1.15))[:, None] * w[:, None]
            P = P + k * (q * (np.array(s.EYE) - 1) + np.array([sg * s.EYEOUT, 0, 0]))
        # 2. skull: bigger cranium, narrower jaw
        z = (P[:, 2] - eye[2]) / .12
        up = smooth((z + .2) / 1.6)
        sx = 1 + s.SKULL[0] * up - s.JAW * smooth((-z - .15) / 1.3); sz = 1 + s.SKULL[2] * up; sy = 1 + s.SKULL[1] * up
        c = np.array([0, H[1], eye[2]])
        Q = c + (P - c) * np.stack([sx, sy, sz], 1)
        P = P + (Q - P) * w[:, None]
        # 3. shorten the lower face
        low = np.clip((eye[2] - .035 - P[:, 2]), 0, None); P[:, 2] += w * low * s.SHORT
        return P
    EYE = (1.58, .74, 2.06); EYEOUT = .0045; SKULL = (.13, .05, .07); JAW = .19; SHORT = .06
    def warp_points(s, B):
        'Carry extra head-space geometry (eyeballs) through the same proportion and face warps.'
        x = s.X['head']; P = x[1] + (B - x[0]) * s.HEAD
        keep = s.WX; s.WX = np.zeros((len(B), len(s.bn))); s.WX[:, s.bn.index('head')] = 1
        try: return s.headwarp(P)
        finally: s.WX = keep
    def polish(s):
        'Soft figurine planes: relax brow ridge, eye bags and cheek hollows while protecting lids, nose, lips and ears.'
        n = 13380; F = [f for f, g in zip(s.F, s.G) if g == 'body']
        from scipy.sparse import csr_matrix
        e = np.array([(f[i], f[(i + 1) % 4]) for f in F for i in range(4)]); e = np.concatenate([e, e[:, ::-1]])
        A = csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)); A.data[:] = 1; A = A.multiply(1 / A.sum(1)).tocsr()
        P = s.V[:n].copy(); O = P.copy(); j = s.joints; m = np.zeros(n)
        head = s.WX[:n, s.bn.index('head')]; el, er = j['l-eye'], j['r-eye']; s.eyeL, s.eyeR = el, er
        def rr(c, a, b): return np.sqrt(((P[:, 0] - c[0]) / a) ** 2 + ((P[:, 2] - c[2]) / b) ** 2)
        front = smooth((-P[:, 1] - .02) / .05)
        de = np.minimum(rr(el, .040, .036), rr(er, .040, .036)); s.de = de
        nose = rr((0, 0, el[2] - .050), .022, .030); mouth = rr((0, 0, el[2] - .083), .036, .020)
        m = head * front * smooth((de - .95) / .35) * smooth((nose - 1) / .7) * smooth((mouth - 1) / .6)
        m = m * (1 - smooth((P[:, 2] - el[2] - .05) / .05))
        for _ in range(45):
            P += (m * .6)[:, None] * (A @ P - P); P -= (m * .59)[:, None] * (A @ P - P)
        nz = head * front * (1 - smooth((nose - .8) / .5))
        for _ in range(4): P += (nz * .45)[:, None] * (A @ P - P)
        ring = head * front * smooth((de - np.where(P[:, 2] < el[2] - .01, .80, 1.0)) / .22) * (1 - smooth((de - 2.3) / .5)) * np.maximum(smooth((P[:, 2] - el[2] + .03) / .03) * smooth((np.abs(P[:, 0]) - .035) / .02), .7 * smooth((nose - 1.2) / .6))
        for _ in range(70): P += (ring * .5)[:, None] * (A @ P - P)
        cheek = head * front * smooth((mouth - .75) / .6) * smooth((de - .9) / .3)
        for k, E_ in s.expr.items():
            if 'blink' in k: continue
            for _ in range(9): E_[:n] += (cheek * .55)[:, None] * (A @ E_[:n] - E_[:n])
        # shrinkage compensation and sculpted volumes: (centre x, z, radius, forward, out)
        N = s.normals(P, F)
        for cx, cz, r, h in s.PUFF:
            for sg in ((1, -1) if cx else (1,)):
                d = np.sqrt((P[:, 0] - sg * cx) ** 2 + (P[:, 2] - el[2] - cz) ** 2) / r
                P += (np.exp(-d * d * 1.5) * h * head * front * smooth((de - .8) / .4))[:, None] * N
        s.V[:n] = P; s.Fbody = F
    PUFF = [(.052, -.052, .036, .0075), (0, .075, .070, .004), (.055, .055, .04, .002)]
    def normals(s, P, F):
        F = np.array([f if len(f) == 4 else list(f) + [f[-1]] for f in F]); N = np.zeros_like(P)
        c = np.cross(P[F[:, 2]] - P[F[:, 0]], P[F[:, 3]] - P[F[:, 1]])
        for k in range(4): np.add.at(N, F[:, k], c)
        return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
    def faces(s, *groups):
        i = [k for k, g in enumerate(s.G) if g in groups]
        return [s.F[k] for k in i], [s.FT[k] for k in i]
if __name__ == '__main__':
    b = Base(); B = b.V[:13380]; h = B[:, 2].max() - B[:, 2].min()
    print('height', h, B[:, 2].min(), {k: b.joints[k].round(3).tolist() for k in ('head', 'neck', 'l-eye', 'mouth', 'jaw', 'l-hand', 'l-shoulder', 'l-elbow', 'l-knee', 'l-ankle', 'pelvis', 'l-upper-leg')})
    hd = b.WX[:13380, b.bn.index('head')] > .9; print('head h', np.ptp(B[hd], 0), 'heads', h / np.ptp(B[hd][:, 2]))
