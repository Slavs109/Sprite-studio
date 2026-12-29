"""Small modelling kit: swept locks, draped shells, trims that follow folds, clean cuts, body collision."""
import numpy as np
from scipy.spatial import cKDTree
from scipy.interpolate import CubicSpline
def smooth(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def unit(a): return a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-12)
def spline(P, n):
    P = np.asarray(P, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; return CubicSpline(d / d[-1], P)(np.linspace(0, 1, n))
def resample(P, n):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, d[-1], n); return np.stack([np.interp(t, d, P[:, i]) for i in range(P.shape[1])], 1)
class M:
    'verts, faces, per-corner uv'
    def __init__(s, V, F, U): s.V = np.asarray(V, float); s.F = F; s.U = np.asarray(U, float)
    def move(s, f): s.V = f(s.V); return s
def join(ms):
    V, F, U, o = [], [], [], 0
    for m in ms: V.append(m.V); F += [[i + o for i in f] for f in m.F]; U.append(m.U); o += len(m.V)
    return M(np.concatenate(V), F, np.concatenate(U))
def grid(G, closed=False, tile=.15, uv=None, flip=False):
    n, k = G.shape[:2]; F, U = [], []
    if uv is None:
        H = np.concatenate([G, G[:, :1]], 1) if closed else G
        a = np.linalg.norm(np.diff(H, axis=1), axis=2).mean(0); u = np.r_[0, np.cumsum(a)]; l = np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1); v = np.r_[0, np.cumsum(l)]
        if closed: u = u * max(1, round(u[-1] / tile)) / u[-1] * tile
        uv = np.stack(np.meshgrid(u, v), -1) / tile
    kk = k if closed else k - 1
    for i in range(n - 1):
        for j in range(kk):
            j2 = (j + 1) % k; f = [i * k + j, i * k + j2, (i + 1) * k + j2, (i + 1) * k + j]; t = [uv[i, j], uv[i, j + 1], uv[i + 1, j + 1], uv[i + 1, j]]
            if flip: f, t = f[::-1], t[::-1]
            F.append(f); U += t
    return M(G.reshape(-1, 3), F, U)
def gnormal(G, closed):
    du = np.roll(G, -1, 1) - np.roll(G, 1, 1) if closed else np.gradient(G, axis=1); dv = np.gradient(G, axis=0); return unit(np.cross(du, dv))
def shell(G, th, closed=False, tile=.15, flip=False, edges=('start', 'end')):
    """Cloth with real thickness -> (outer, lining incl. rolled rims)."""
    N = gnormal(G, closed) * (-1 if flip else 1); I = G - N * th; outer = grid(G, closed, tile, flip=flip); parts = [grid(I, closed, tile, flip=not flip)]
    mid = lambda a, b, d: np.stack([a, (a + b) / 2 + d * th * .5, b])
    if 'end' in edges: parts.append(grid(mid(G[-1], I[-1], unit(G[-1] - G[-2])), closed, tile, flip=flip))
    if 'start' in edges: parts.append(grid(mid(I[0], G[0], unit(G[0] - G[1])), closed, tile, flip=flip))
    if not closed:
        for c, c1, fl in ((0, 1, True), (-1, -2, False)):
            parts.append(grid(np.stack([G[:, c], (G[:, c] + I[:, c]) / 2 + unit(G[:, c] - G[:, c1]) * th * .5, I[:, c]], 1), False, tile, flip=(flip != fl) != True))
    return outer, join(parts)
def frames(P, up):
    T = unit(np.gradient(P, axis=0)); up = np.broadcast_to(up, P.shape); B = unit(np.cross(T, up)); N = np.cross(B, T); return T, N, B
def sweep(P, prof, W, H, up=(0, 0, 1.), closed=False, tile=.1, cap=True, uvu=1):
    """Sweep a closed profile (k,2) along P; W,H scale it per ring. up may be per-ring."""
    prof = np.asarray(prof, float); x_, y_ = prof.T
    if (x_ * np.roll(y_, -1) - np.roll(x_, -1) * y_).sum() > 0: prof = prof[::-1]   # clockwise profile = outward faces
    n = len(P); W = np.broadcast_to(W, n); H = np.broadcast_to(H, n)
    if closed: T = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)); upp = np.broadcast_to(up, P.shape); B = unit(np.cross(T, upp)); N = np.cross(B, T)
    else: T, N, B = frames(P, np.asarray(up, float))
    G = P[:, None] + B[:, None] * (prof[None, :, 0] * W[:, None])[..., None] + N[:, None] * (prof[None, :, 1] * H[:, None])[..., None]
    L = np.linalg.norm(np.diff(np.concatenate([P, P[:1]]) if closed else P, axis=0), axis=1); v = np.r_[0, np.cumsum(L)] / tile
    if closed: v = v * max(1, round(v[-1])) / v[-1]; G = np.concatenate([G, G[:1]])
    k = len(prof); uv = np.stack(np.meshgrid(np.linspace(0, uvu, k + 1), v), -1); m = grid(G, True, uv=uv)
    if closed:
        nn = len(P) * k; m.V = m.V[:nn]; m.F = [[i % nn for i in f] for f in m.F]
    elif cap:
        for r, fl in ((0, 0), (n - 1, 1)):
            f = [r * k + j for j in range(k)]; f = f if fl else f[::-1]; m.F.append(f); m.U = np.concatenate([m.U, .5 + .4 * np.stack([np.cos(np.arange(k)), np.sin(np.arange(k))], 1)])
    return m
def circle(k): a = np.arange(k) * 2 * np.pi / k; return np.stack([np.cos(a), np.sin(a)], 1)
def tube(P, r, k=8, **kw): return sweep(np.asarray(P, float), circle(k), r, r, **kw)
def lathe(prof, k=20, axis=None, tile=.1, center=(0, 0, 0), flip=False):
    prof = np.asarray(prof, float); a = np.arange(k) * 2 * np.pi / k
    G = np.stack([np.outer(prof[:, 0], np.cos(a)), np.outer(prof[:, 0], np.sin(a)), np.repeat(prof[:, 1:2], k, 1)], -1) + np.asarray(center); return grid(G, True, tile, flip=flip)
def rbox(sx, sy, sz, r=.18, n=5, tile=.1, p=5.):
    'soft superellipsoid block'
    a = np.linspace(-np.pi / 2, np.pi / 2, 2 * n + 1); b = np.arange(4 * n) * 2 * np.pi / (4 * n) + np.pi / 4 / n * 0; f = lambda c: np.sign(c) * np.abs(c) ** (2 / p)
    G = np.stack([np.outer(f(np.cos(a)), f(np.cos(b))) * sx, np.outer(f(np.cos(a)), f(np.sin(b))) * sy, np.repeat(f(np.sin(a))[:, None] * sz, 4 * n, 1)], -1); return grid(G, True, tile)
def rot(ax, deg):
    ax = unit(np.asarray(ax, float)); a = np.radians(deg); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
def place(m, R=np.eye(3), t=(0, 0, 0)): m.V = m.V @ np.asarray(R).T + np.asarray(t); return m
def basis(z, x=(1, 0, 0)):
    z = unit(np.asarray(z, float)); x = np.asarray(x, float); x = unit(x - z * (x @ z)); return np.stack([x, np.cross(z, x), z], 1)
def cut(m, field):
    """Keep the part of m where field(V)>0 with a clean interpolated boundary; returns mesh and ordered boundary loops."""
    f = field(m.V); V = list(m.V); F, U, c = [], [], {}; ui = 0
    for face in m.F:
        uv = m.U[ui:ui + len(face)]; ui += len(face); s = [f[i] > 0 for i in face]
        if all(s): F.append(list(face)); U += list(uv); continue
        if not any(s): continue
        nf, nu = [], []
        for a in range(len(face)):
            i, j = face[a], face[(a + 1) % len(face)]; b = (a + 1) % len(face)
            if s[a]: nf.append(i); nu.append(uv[a])
            if s[a] != s[b]:
                k = (min(i, j), max(i, j)); t = f[i] / (f[i] - f[j])
                if k not in c: c[k] = len(V); V.append(m.V[i] + t * (m.V[j] - m.V[i]))
                nf.append(c[k]); nu.append(uv[a] + t * (uv[b] - uv[a]))
        if len(nf) >= 3: F.append(nf); U += nu
    V = np.array(V); u = np.unique(np.concatenate(F).astype(int)); mp = -np.ones(len(V), int); mp[u] = np.arange(len(u)); F = [[int(mp[i]) for i in g] for g in F]
    return M(V[u], F, U), loops(F)
def loops(F):
    E = {}
    for f in F:
        for a in range(len(f)): E[(f[a], f[(a + 1) % len(f)])] = 1
    nx = {b: a for a, b in E if (b, a) not in E}; out = []
    while nx:
        s, l = next(iter(nx)), []; i = s
        while i in nx: l.append(i); i = nx.pop(i)
        if len(l) > 5: out.append(l)
    return sorted(out, key=len, reverse=True)
def smooth_loop(P, it=3):
    for _ in range(it): P = .5 * P + .25 * (np.roll(P, 1, 0) + np.roll(P, -1, 0))
    return P
class Body:
    def __init__(s, V, N): s.V, s.N = V, N; s.t = cKDTree(V)
    def sd(s, P, k=6):
        d, i = s.t.query(P, k=k); w = 1 / (d + 1e-5); w /= w.sum(1, keepdims=True); q = (s.V[i] * w[..., None]).sum(1); n = unit((s.N[i] * w[..., None]).sum(1)); return ((P - q) * n).sum(1), n
    def push(s, P, margin, it=3):
        for _ in range(it):
            d, n = s.sd(P); k = np.clip(margin - d, 0, .05); P = P + n * k[:, None]
        return P
