"""Witch wardrobe. Every function returns Part objects: modular, independently swappable meshes."""
import numpy as np, bpy
from geo import *; from mh import Base
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import parts_face
class Part:
    def __init__(s, name, slot): s.name, s.slot, s.items, s.keys = name, slot, [], None
    def add(s, m, mat, w='body', keys=None): s.items.append((m, mat, w, keys)); return s
def subdiv(V, F, U, lv=1):
    me = bpy.data.meshes.new('t'); me.from_pydata([tuple(v) for v in V], [], [list(map(int, f)) for f in F]); me.uv_layers.new(name='u').data.foreach_set('uv', np.asarray(U, 'f').ravel())
    o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o); d = o.modifiers.new('s', 'SUBSURF'); d.levels = d.render_levels = lv; d.uv_smooth = 'NONE'
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); n = len(e.vertices); X = np.empty(n * 3, 'f'); e.vertices.foreach_get('co', X)
    F2 = [list(p.vertices) for p in e.polygons]; u = np.empty(len(e.loops) * 2, 'f'); e.uv_layers[0].data.foreach_get('uv', u); bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    return M(X.reshape(-1, 3).astype(float), F2, u.reshape(-1, 2))
class Kit:
    def __init__(s):
        b = s.b = Base(); j = s.j = b.joints; s.N = b.normals(b.V[:13380], b.Fbody); s.body = Body(b.V[:13380], s.N)
        F, T = b.faces('helper-tights'); u = np.unique(np.concatenate(F)); mp = -np.ones(len(b.V), int); mp[u] = np.arange(len(u)); V = b.V[u]; F = [mp[f] for f in F]
        s.tights = subdiv(V, F, np.concatenate([b.VT[t] for t in T]) * 9, 1); Vt = s.tights.V; s.tN = b.normals(Vt, s.tights.F); s.tb = Body(Vt, s.tN)
        F = b.Fbody; hv = b.V[:13380]; s.bvh = BVHTree.FromPolygons([Vector(v) for v in hv], [list(map(int, f)) for f in F if hv[f][:, 2].mean() > .84]); s.C = np.array([0, -.045, .985]); s.eye = b.eyeL[2]
        # solid proxy used to keep hair and cloth outside the figure
        s.solid = s.tb
    def headr(s, az, pol):
        d = np.array([np.sin(az) * np.sin(pol), -np.cos(az) * np.sin(pol), np.cos(pol)]); h = s.bvh.ray_cast(Vector(s.C + d * .6), Vector(-d)); return d, (np.linalg.norm(np.array(h[0]) - s.C) if h[0] else .14)
    # ---- hair -------------------------------------------------------------
    FREQ = 9.2
    LOCK = np.array([(-1, 0), (-.80, .50), (-.46, .82), (-.20, .76), (.06, 1.0), (.36, .84), (.80, .50), (1, 0), (.42, -.58), (-.42, -.58)])
    def lock(s, P, w, th, up, root=.45, n=22, tip=1., seed=0):
        t = np.linspace(0, 1, len(P)); W = w * (root + (1 - root) * smooth(t / .30)) * (1 - smooth((t - .62) / .38) ** 1.3 * .97) ** tip
        r = np.random.default_rng(seed); pr = s.LOCK.copy(); pr[2:6, 1] *= r.uniform(.88, 1.10, 4); m = sweep(P, pr, W, th / w * W + .0006, up=up, tile=.16, uvu=1)
        m.U[:, 0] = m.U[:, 0] * .5 + r.uniform(0, 1); return m
    def hairpath(s, az0, az1, pol0, pol1, zend, off, flare, wave, ph, curl, seed, fwd=0.):
        """Rooted at the part, follows the skull, then falls with gravity, bulk and a curling tip."""
        r = np.random.default_rng(seed); P = []
        for t in np.linspace(0, 1, 9):
            az = az0 + (az1 - az0) * smooth(t * 1.15); pol = pol0 + (pol1 - pol0) * t; d, R = s.headr(az, pol); P.append(s.C + d * (R + off * (.55 + .45 * smooth(t * 3)) + .010 * np.sin(np.pi * t)))
        p = P[-1]; out = np.array([np.sin(az1), -np.cos(az1), 0]); side = np.array([np.cos(az1), np.sin(az1), 0]); L = p[2] - zend
        for t in np.linspace(.12, 1, 11):
            e = flare * (np.sin(np.pi * min(1, t * .72)) * .9) + curl * smooth((t - .72) / .28) * .7
            w_ = wave * (.25 + 1.0 * t) * smooth(t * 2.5); q = p + out * e + side * (w_ * np.sin(t * s.FREQ + ph)) + out * w_ * .75 * np.cos(t * s.FREQ + ph) + np.array([0, -fwd * smooth(t * 1.6), -L * t]); q[2] += curl * .55 * smooth((t - .82) / .18); P.append(q)
        P = spline(P, 64); fr = P[:, 2] < s.C[2] - .10
        if fr.any(): P[fr] = s.solid.push(P[fr], .012 + off * .8, 4)
        for _ in range(6): P[1:-1] = .5 * P[1:-1] + .25 * (P[:-2] + P[2:])
        hl = (P - np.array([0, -.030, 1.040])) @ rot((1, 0, 0), -9); top = hl[:, 2] > -.022   # stay inside every hat: hug the skull above the hat line
        if top.any(): d, n = Body(s.b.V[:13380], s.N).sd(P[top]); P[top] -= n * (np.clip(d - .0115, 0, 1) * smooth((hl[top][:, 2] + .022) / .02))[:, None]
        return P
    def hair_long(s):
        p = Part('Hair_LongWaves', 'hair'); D = np.radians; rng = np.random.default_rng(12); items = []
        def go(sg, az1, layer, **k):
            q = dict(az0=D(-8), pol0=D(14), pol1=D(88), zend=.53, off=.016, flare=.03, wave=.012, ph=rng.uniform(0, 6), curl=.02, w=.027, th=.012, fwd=0.); q.update(k); w, th = q.pop('w'), q.pop('th')
            P = s.hairpath(q['az0'], D(az1) * sg, q['pol0'], q['pol1'], q['zend'], q['off'], q['flare'], q['wave'], q['ph'], q['curl'], len(items) + 5, q['fwd'])
            up = unit((P - s.C) * [1, 1, .15] + 1e-6); up[P[:, 2] > s.C[2]] = unit(P - s.C)[P[:, 2] > s.C[2]]; items.append((s.lock(resample(P, 38), w, th, up=resample(up, 38), seed=len(items)), P, sg, az1))
        # under layer: broad masses closing the silhouette
        for sg in (1, -1):
            for az in (82, 104, 126, 148, 170): go(sg, az, 0, off=.009, w=.046, th=.016, zend=rng.uniform(.52, .58), flare=.036, az0=D(az * .55) * sg, wave=.012)
        for sg in (1, -1):
            for i, az in enumerate((72, 89, 107, 125, 143, 161, 177)): go(sg, az + rng.uniform(-3, 3), 1, off=.019 + .004 * (i % 2), w=rng.uniform(.034, .042), th=.019, zend=rng.uniform(.49, .57) + (.03 if i < 2 else 0), flare=.060, az0=D(az * .35 - 6 * sg) * sg, wave=.022, curl=rng.uniform(.022, .042) * rng.choice([1, 1, -1]))
            for i, az in enumerate((80, 98, 116, 134, 152, 170)): go(sg, az + rng.uniform(-4, 4), 2, off=.029, w=rng.uniform(.024, .030), th=.016, zend=rng.uniform(.58, .72), flare=.078, az0=D(az * .3) * sg, wave=.024, curl=rng.uniform(.02, .036) * rng.choice([1, 1, -1]))
            # front tresses resting on the chest
            for i, (az, z, w, f) in enumerate(((67, .575, .034, .050), (75, .63, .027, .042), (61, .665, .019, .058))): go(sg, az, 3, off=.016 + .006 * i, w=w, th=.017, zend=z, flare=.026, az0=D(18) * sg, wave=.019, curl=.026, fwd=f, pol1=D(94))
        # fringe: swept from an off-centre part, framing the brows
        for az0, az1, pol, w, z in ((-6, 57, 80, .031, .872), (-7, 50, 70, .028, .915), (-8, 43, 61, .022, .955), (-18, -56, 80, .031, .868), (-17, -49, 69, .027, .915), (-16, -42, 60, .020, .958)):
            sg = 1 if az1 > 0 else -1; go(sg, abs(az1), 4, az0=D(az0), pol0=D(26), pol1=D(pol), off=.010 + .0045 * (abs(az1) < 52) + .004 * (abs(az1) < 45), w=w, th=.015, zend=z, flare=.016, wave=.0, curl=.020)
        for m, P, sg, az in items: p.add(m, 'hair', ('hair', sg, az))
        cap = s.scalp(.0085); p.add(cap, 'hair', ('bone', 'head')); return p
    def scalp(s, off):
        n, k = 16, 48; G = np.zeros((n, k, 3))
        for a in range(k):
            az = 2 * np.pi * a / k; c = abs((az + np.pi) % (2 * np.pi) - np.pi); lim = np.radians(np.interp(np.degrees(c), [0, 35, 55, 72, 95, 180], [50, 52, 68, 88, 112, 128]))
            for i in range(n): d, R = s.headr(az, max(.02, lim * i / (n - 1))); G[i, a] = s.C + d * (R + off * (1 if i < n - 1 else -.3))
        return grid(G, True, .16, flip=True)
    def hair_bob(s):
        p = Part('Hair_BraidedCrown', 'hair'); D = np.radians; rng = np.random.default_rng(4); k = 0
        for lay, off, w in ((0, .012, .038), (1, .024, .029)):
            for sg in (1, -1):
                for az in np.arange(62 + 7 * lay, 181, 15):
                    P = s.hairpath(D(az * .8) * sg, D(az) * sg, D(3), D(86), (.835 if az > 80 else .850) + rng.uniform(-.012, .02) + .018 * lay, off, .030, .004, rng.uniform(0, 6), -.026, k, .012 if az < 80 else 0); up = unit(P - s.C + 1e-6)
                    p.add(s.lock(resample(P, 18), w, .012, up=resample(up, 18), seed=k, tip=.7), 'hair', ('bone', 'head')); k += 1
        for az0, az1, pol, w, z in ((-10, 48, 72, .030, .93), (-9, 38, 62, .024, .965), (-13, -48, 73, .029, .925), (-15, -38, 62, .021, .97)):
            P = s.hairpath(D(az0), D(az1), D(30), D(pol), z, .014, .010, .003, 1, .014, k); up = unit(P - s.C); p.add(s.lock(resample(P, 20), w, .010, up=resample(up, 20), seed=k), 'hair', ('bone', 'head')); k += 1
        # plaited crown
        A = np.linspace(-np.pi, np.pi, 97)[:-1]; C = []
        for a in A: d, R = s.headr(a, np.radians(47 + 16 * (1 - np.cos(a)) / 2)); C.append(s.C + d * (R + .031))
        C = np.array(C); U = unit(C - s.C); T = unit(np.roll(C, -1, 0) - np.roll(C, 1, 0)); B = np.cross(T, U)
        for i in range(3):
            q = 13 * A + i * 2 * np.pi / 3; P = C + B * (.0105 * np.sin(q))[:, None] + U * (.005 * np.sin(2 * q))[:, None]; p.add(sweep(P, circle(8), .0088, .0072, up=U, closed=True, tile=.1), 'hair', ('bone', 'head'))
        p.add(s.scalp(.0085), 'hair', ('bone', 'head')); return p
    # ---- hat --------------------------------------------------------------
    def hat(s):
        p = Part('Hat_Witch', 'headgear'); k = 56; a = np.arange(k) * 2 * np.pi / k; ca, sa = np.cos(a), np.sin(a); O = np.array([0, -.030, 1.040]); R = rot((1, 0, 0), -9) @ rot((0, 1, 0), 3)
        rx, ry = .166, .181
        def ring(r, z): return np.stack([ca * rx * r, sa * ry * r, np.broadcast_to(z, k)], 1)
        wob = lambda r: .030 * np.cos(2 * a + .5) * r + .016 * np.sin(3 * a + 1.1) * r + .008 * np.sin(7 * a) * r * r - .030 * r * r * (1 + .5 * sa * -1)
        br = []
        for t in np.linspace(0, 1, 11): r = 1 + 1.13 * t; br.append(ring(r * (1 + .035 * np.sin(3 * a + .6) * t), wob(t) + .012 * np.sin(np.pi * t) + .020 * smooth((t - .82) / .18)))
        B = np.stack(br); th = .008; out, ins = shell(B[:, ::-1], th, True, .15, flip=False)
        # cone: bent, slouched and creased
        n = 36; t = np.linspace(0, 1, n); cen = spline([(0, 0, -.006), (0, .004, .07), (0, .012, .15), (.010, .040, .235), (.045, .095, .290), (.115, .135, .285), (.170, .150, .235), (.185, .150, .195)], n)
        T = unit(np.gradient(cen, axis=0)); rad = np.interp(t, [0, .12, .3, .5, .68, .85, 1], [1.0, .93, .70, .46, .27, .12, .018]); G = np.zeros((n, k, 3))
        for i in range(n):
            z = T[i]; x = unit(np.array([1., 0, 0]) - z * z[0]); y = np.cross(z, x); tt = t[i]
            cr = 1 + .055 * np.sin(5 * a + 8 * tt) * smooth(tt / .2) * (1 - tt) + .075 * np.sin(tt * 46 + 1.3 * np.sin(a) + .8) * smooth((tt - .18) / .15) * (1 - smooth((tt - .75) / .2)) * (.55 + .45 * np.cos(a - 1.2)) ; r = rad[i] * cr
            G[i] = cen[i] + x * (ca * rx * r)[:, None] + y * (sa * ry * r)[:, None]
        cone = grid(G, True, .15); edge = tube(smooth_loop((B[-1] + (B[-1] - B[-2]) * .3) - [0, 0, th / 2]), .0062, 8, closed=True, tile=.05)
        bandG = np.stack([G[i] + unit(G[i] - cen[i]) * (.0045 if 0 < q < 6 else .001) for q, i in enumerate((0, 1, 2, 3, 4, 5, 6))]); band = grid(bandG, True, uv=np.stack(np.meshgrid(np.linspace(0, 7, k + 1), np.linspace(.02, .98, 7)), -1))
        cords = [tube(smooth_loop(G[i] + unit(G[i] - cen[i]) * .004), .0034, 6, closed=True, tile=.05) for i in (0, 6)]
        # crescent-moon brooch at the front of the band
        fr = np.argmin(np.abs(a - 1.5 * np.pi)); mid = bandG[3, fr]; nn = unit(mid - cen[3]); br_ = s.crescent(.030, .0075); place(br_, basis(nn, (1, 0, 0)), mid + nn * .006); gem = place(s.gem(.0085), basis(nn), mid + nn * .010 + [.004, 0, 0])
        # charm chain from the tip
        tip = G[-1].mean(0); ch = s.chain(tip, tip + [0, 0, -.045], 4, .0060); st = place(s.star(.018, .005), basis((0, -1, .0)), tip + [0, 0, -.064])
        for m, mt, w in ((out, 'robe', 'hat0'), (ins, 'accent', 'hat0'), (cone, 'robe', 'hat'), (edge, 'accent', 'hat0'), (band, 'trim', 'hat0'), (cords[0], 'gold', 'hat0'), (cords[1], 'gold', 'hat0'), (br_, 'gold', 'hat0'), (gem, 'crystal', 'hat0'), (ch, 'gold', 'hatt'), (st, 'gold', 'hatt')):
            loc = np.repeat(np.linspace(0, 1, n), k) if mt == 'robe' and w == 'hat' else None; m.V = m.V @ R.T + O; p.add(m, mt, ('hat', w, loc))
        s.hatf = (R, O, cen); return p
    def crescent(s, r, th):
        n = 25; a = np.linspace(np.radians(35), np.radians(325), n); t = np.linspace(-1, 1, n); w = r * .34 * np.sqrt(np.clip(1 - t * t, 0, 1)) + .0004; P = np.stack([np.cos(a), np.sin(a), 0 * a], 1) * (r - w * .75)[:, None]; return sweep(P, circle(8), w, th * (.35 + .65 * np.sqrt(np.clip(1 - t * t, 0, 1))), up=(0, 0, 1.), tile=.05)
    def star(s, r, th, n=5):
        a = np.arange(2 * n) * np.pi / n + np.pi / 2; q = np.stack([np.cos(a), np.sin(a), 0 * a], 1) * np.where(np.arange(2 * n) % 2, r * .45, r)[:, None]; V = np.concatenate([q * .93 + [0, 0, th * .3], q * .93 - [0, 0, th * .3], [[0, 0, th], [0, 0, -th]], q]); N = 2 * n; F = []
        for i in range(N): k = (i + 1) % N; F += [[2 * N, i, k], [2 * N + 1, N + k, N + i], [i, 2 * N + 2 + i, 2 * N + 2 + k, k], [2 * N + 2 + i, N + i, N + k, 2 * N + 2 + k]]
        return M(V, F, np.concatenate([[V[i][:2] * 8 for i in f] for f in F]))
    def gem(s, r, h=.7):
        k = 8; return M(*s._gem(r, h, k))
    def _gem(s, r, h, k):
        a = np.arange(k) * 2 * np.pi / k; pr = [(1, 0), (.92, .35), (.58, h)]; V = [[np.cos(x) * q * r, np.sin(x) * q * r, z * r] for q, z in pr for x in a] + [[0, 0, h * r * 1.02], [0, 0, -.5 * r]]; F = [[i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j] for i in range(2) for j in range(k)] + [[2 * k + j, 2 * k + (j + 1) % k, 3 * k] for j in range(k)] + [[(j + 1) % k, j, 3 * k + 1] for j in range(k)]
        return np.array(V), F, np.concatenate([[(.5, .5)] * len(f) for f in F])
    def chain(s, a, b, n, r, sag=0.):
        a, b = np.asarray(a, float), np.asarray(b, float); ms = []; t = np.linspace(0, 1, n + 1); P = a + (b - a) * t[:, None]; P[:, 2] -= sag * 4 * t * (1 - t)
        for i in range(n):
            c = (P[i] + P[i + 1]) / 2; d = P[i + 1] - P[i]; L = np.linalg.norm(d) / 2 + r * .32; x = np.array([1, 0, 0]) if i % 2 else np.array([0, 1, 0]); q = circle(10); loop = np.stack([q[:, 0] * r * .62, 0 * q[:, 0], q[:, 1] * L], 1); ms.append(place(tube(loop, r * .21, 5, up=(0, 1., 0), closed=True, tile=.05), basis(d, x), c))
        return join(ms)
    # ---- clothing -----------------------------------------------------------
    WZ, HEM = .612, .115
    def cy(s, z): return np.interp(z, [.1, .45, .52, .612, .70], [-.030, -.024, -.030, -.043, -.040])
    def bodice(s, name='Torso_Robe', mt='robe'):
        p = Part(name, 'torso'); t = s.tights; W = s.WZ
        def lift(off): return M(t.V + s.tN * off, t.F, t.U)
        sh = s.j['l-shoulder']; ax = lambda V: np.abs(V[:, 0])
        neck = lambda V: np.where(V[:, 1] < s.cy(.7) + .012, .700 + .085 * np.clip(ax(V) / .062, 0, 1.6) ** 1.15, .800) - V[:, 2]
        arm = lambda V: .118 + .22 * (V[:, 2] - .74) - ax(V)
        f = lambda V: np.minimum(np.minimum(neck(V), arm(V)), V[:, 2] - (W - .012)) * 1.
        base = lift(.0065); base.V = s.relax(base, 6, f); m, L = cut(base, f); 
        p.add(m, mt)
        for l in L:
            P = m.V[l]
            if len(l) < 20: continue
            if P[:, 2].max() > .72 and np.ptp(P[:, 0]) > .1: p.add(tube(resample(np.r_[Q := smooth_loop(P, 8), Q[:1]], 72)[:-1], .0043, 8, closed=True, tile=.05), 'gold')
        # chemise showing in the neckline
        c = lift(.0032); g = lambda V: np.minimum(np.minimum(np.where(V[:, 1] < s.cy(.7) + .012, .738 + .062 * np.clip(ax(V) / .062, 0, 1.6) ** 1.3, .806) - V[:, 2], .080 - ax(V)), V[:, 2] - .66); c, L2 = cut(c, g); p.add(c, 'accent')
        # front lacing on a stiff placket and sculpted princess seams
        def front(x, z, off): 
            h = s.fr(x, z); return h + np.array([0, -1, 0]) * off
        Z = np.linspace(.628, .703, 14); pl = np.stack([[front(x, z, .0095 + .0015 * (abs(x) < .008)) for x in np.linspace(-1, 1, 7) * (.013 + .010 * (z - .628) / .075)] for z in Z]); o, i = shell(pl, .003, False, .15, flip=False); p.add(o, 'accent'); p.add(i, 'accent')
        for sg in (1, -1): p.add(tube([front(sg * (.0145 + .010 * (z - .628) / .075), z, .0105) for z in Z], .0026, 6, tile=.05), 'gold')
        for q, z in enumerate(np.linspace(.636, .690, 5)):
            w = .0125 + .010 * (z - .628) / .075
            for sg in (1, -1): p.add(tube(spline([front(-sg * w, z - .004, .012), front(0, z + .003, .0155), front(sg * w, z + .010, .012)], 7), .0021, 6, tile=.05), 'cord'); p.add(place(tube(np.stack([np.cos(b_ := np.arange(10) * .6283), np.sin(b_), 0 * b_], 1) * .0036, .0014, 5, closed=True, tile=.05), basis((0, -1, .1)), front(sg * w, z - .004, .0125)), 'gold')
        for x0, x1 in ((.040, .052), (-.040, -.052)): p.add(tube([front(x0 + (x1 - x0) * u + .004 * np.sin(u * 3) * np.sign(x0), .606 + .118 * u, .0078) for u in np.linspace(0, 1, 14)], .0014, 5, tile=.05), mt)
        return p
    def fr(s, x, z):
        if not hasattr(s, 'tbvh'): s.tbvh = BVHTree.FromPolygons([Vector(v) for v in s.tights.V], [list(f) for f in s.tights.F])
        h = s.tbvh.ray_cast(Vector((x, -.6, z)), Vector((0, 1, 0)))[0]; return np.array(h) if h else np.array([x, -.1, z])
    def ringat(s, z, off, k=64, yc=None):
        yc = s.cy(z) if yc is None else yc; s.fr(0, .6); P = []
        for a in np.arange(k) * 2 * np.pi / k:
            d = Vector((np.cos(a), np.sin(a), 0)); h = s.tbvh.ray_cast(Vector((0, yc, z)), d)[0]; r = (Vector(h) - Vector((0, yc, z))).length if h else .1; P.append([np.cos(a) * (min(r, .16) + off), yc + np.sin(a) * (min(r, .16) + off), z])
        return smooth_loop(np.array(P), 4)
    def relax(s, m, it, f=None):
        from scipy.sparse import csr_matrix
        e = np.array([(a, b) for g in m.F for a, b in zip(g, g[1:] + g[:1])]); e = np.concatenate([e, e[:, ::-1]]); n = len(m.V); A = csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)); A.data[:] = 1; A = A.multiply(1 / A.sum(1)).tocsr(); P = m.V
        for _ in range(it): P = P + .5 * (A @ P - P); P = P - .5 * (A @ P - P)
        return P
    def skirtgrid(s, z0, z1, hemr, folds, amp, seed, n=22, k=112, lift=0., hem=lambda a: 0 * a, a0=None):
        r_ = np.random.default_rng(seed); a = np.arange(k) * 2 * np.pi / k if a0 is None else np.linspace(a0, 2 * np.pi - a0, k); a = a - np.pi / 2; G = np.zeros((n, k, 3)); ph = r_.uniform(0, 6, 4)
        aa = a + .16 * np.sin(3 * a + ph[0]) + .09 * np.sin(5 * a + ph[1]); waist = s.ringat(z0, .008 + lift, 64); hip = s.ringat(.50, .010 + lift, 64)
        an = np.arange(65) * 2 * np.pi / 64; W = np.linalg.norm((waist - [0, s.cy(z0), z0])[:, :2], axis=1); H = np.linalg.norm((hip - [0, s.cy(.50), .5])[:, :2], axis=1); am = a % (2 * np.pi); W = np.interp(am, an, np.r_[W, W[0]]); H = np.interp(am, an, np.r_[H, H[0]]); H = .5 * H + .5 * H.max() * np.sqrt(np.cos(a) ** 2 + (.86 * np.sin(a)) ** 2)
        for i in range(n):
            t = (i / (n - 1)); z = z0 + (z1 + hem(a) - z0) * t; zz = z0 + (z1 - z0) * t; th = np.clip((z0 - zz) / (z0 - .50), 0, 1); R = W + (H - W) * np.sin(th * np.pi / 2)
            g = np.clip((.50 - zz) / (.50 - z1), 0, 1); R = R + (hemr - H) * (g ** .92 * .9 + g ** 3 * .10)
            sh = np.cos(folds * aa + .8 * np.sin(2.2 * t + ph[2])); sh = np.sign(sh) * np.abs(sh) ** .8; s2 = np.cos((folds * 2 + 1) * aa + ph[3]); A = amp * (.10 * smooth(t / .12) + .90 * smooth((t - .10) / .9) ** 1.1)
            R = R + A * (sh * .8 + .28 * s2 * t); G[i] = np.stack([np.cos(a) * R, s.cy(zz) + np.sin(a) * R * .93, z], 1)
        return G, a
    def skirt(s):
        p = Part('Lower_LayeredSkirt', 'lower'); W = s.WZ + .004; hz = s.HEM
        U, a = s.skirtgrid(W - .004, hz - .006, .192, 15, .0150, 3, n=16, k=108)
        # front panel is narrow at the waist and sweeps open: warp the angular opening per row
        n, k = 22, 112; G, a = s.skirtgrid(W, hz + .012, .215, 13, .0215, 8, n=n, k=k, lift=.004, hem=lambda a: .010 * np.cos(6 * a), a0=.0)
        full = a + np.pi / 2; G2 = np.zeros_like(G)
        for r in range(n):
            t = r / (n - 1); op = .10 + .62 * smooth(t * 1.05) ** .9; q = op + (2 * np.pi - 2 * op) * np.linspace(0, 1, k); pw = np.arange(k + 0); 
            for c in range(3): G2[r, :, c] = np.interp(q, full, G[r, :, c])
            G2[r, :, 2] += .050 * t * (np.exp(-((q - op) / .35) ** 2) + np.exp(-((2 * np.pi - op - q) / .35) ** 2))
        # keep the underskirt strictly inside the outer layer
        for r in range(U.shape[0]):
            zz = U[r, :, 2]; c = np.stack([0 * zz, s.cy(zz), zz], 1); d = U[r] - c; ru = np.linalg.norm(d[:, :2], axis=1); au = np.arctan2(d[:, 1], d[:, 0])
            lim = np.full(len(zz), 9.)
            for q in range(n):
                D_ = G2[q] - np.stack([0 * G2[q, :, 2], s.cy(G2[q, :, 2]), G2[q, :, 2]], 1); close = np.abs(G2[q, :, 2].mean() - zz) < .028
                if not close.any(): continue
                ao = np.arctan2(D_[:, 1], D_[:, 0]); ro = np.linalg.norm(D_[:, :2], axis=1); dd = np.abs((au[:, None] - ao[None] + np.pi) % (2 * np.pi) - np.pi) < .085; mn = np.where(dd, ro[None], 9.).min(1); lim = np.where(close, np.minimum(lim, mn), lim)
            f = np.minimum(1, (lim - .0075) / ru); f = np.minimum(f, np.minimum(np.roll(f, 1), np.roll(f, -1))); f = .5 * f + .25 * (np.roll(f, 1) + np.roll(f, -1)); U[r] = c + d * np.c_[f, f, 1 + 0 * f]
        o, i = shell(U, .003, True, .15, flip=True); p.add(o, 'accent2', 'skirt'); p.add(i, 'accent2', 'skirt')
        for e in range(4): G2[:, e] += (np.array([0, -1, 0]) * .006 * (3 - e) / 3 * np.linspace(0, 1, n)[:, None]); G2[:, -1 - e] += (np.array([0, -1, 0]) * .006 * (3 - e) / 3 * np.linspace(0, 1, n)[:, None])
        o, i = shell(G2, .0042, False, .15, flip=True); p.add(o, 'robe', 'skirt'); p.add(i, 'accent', 'skirt')
        N = -gnormal(G2, False); lift = .0022
        L = np.linalg.norm(np.diff(G2[-3], axis=0), axis=1).sum()
        def band(rows, cols, rep, along_row=True):
            g = G2[rows][:, cols] + N[rows][:, cols] * lift; g[0] -= N[rows[0], cols] * lift * .9; g[-1] -= N[rows[-1], cols] * lift * .2
            q = np.linspace(0, rep, len(cols)); v = np.linspace(.02, .98, len(rows)); return grid(g, False, uv=np.stack(np.meshgrid(q, v), -1), flip=True)
        p.add(band(np.arange(n - 4, n), np.arange(k), round(L / .13)), 'trim', 'skirt')
        for r, rr in ((n - 4, .0022), (n - 1, .0030)): p.add(tube(G2[r] + N[r] * .0022, rr, 6, tile=.05, up=N[r]), 'gold', 'skirt')
        for c, c2 in ((0, 1), (k - 1, k - 2)): p.add(tube(G2[:, c] + N[:, c] * .001, .0036, 6, tile=.05, up=N[:, c]), 'gold', 'skirt')
        ub = U[-4:] - 0; UN = -gnormal(U, True)[-4:]; g = ub + UN * .0018; g[0] -= UN[0] * .0016; p.add(grid(np.concatenate([g], 1), True, uv=np.stack(np.meshgrid(np.linspace(0, 11, 109), np.linspace(.02, .98, 4)), -1), flip=True), 'trim2', 'skirt')
        return p
    def sleeves(s):
        p = Part('Sleeves_Bell', 'sleeves')
        for sg, d in ((1, 'l'), (-1, 'r')):
            S, E, H = s.j[d + '-shoulder'], s.j[d + '-elbow'], s.j[d + '-hand']; k = 48; inn = S + (S - E) * .14; ext = H + (H - E) * .20
            cen = spline([inn, S + (E - S) * .35, E - (E - S) * .12, E + (H - E) * .28, E + (H - E) * .65, ext], 28); T = unit(np.gradient(cen, axis=0)); t = np.linspace(0, 1, 28); a = np.arange(k) * 2 * np.pi / k; G = np.zeros((28, k, 3)); dn = np.array([0, 0, -1.])
            for i in range(28):
                z = T[i]; y = unit(-dn - z * (-dn @ z)); x = np.cross(y, z); tt = t[i]; f = smooth((tt - .46) / .54)
                r = np.interp(tt, [0, .08, .20, .40, .50, .62, .80, 1], [.036, .0445, .0430, .0345, .0340, .0400, .0560, .0760]); low = np.clip(-np.sin(a), 0, 1)
                fo = (np.cos(9 * a + 1.5 * np.sin(2 * a) + sg) * .8 + .3 * np.cos(17 * a + 1)) * .0085 * f ** 1.2 + .0022 * np.sin(tt * 62 + 1.5 * np.cos(a)) * np.exp(-((tt - .42) / .10) ** 2) + .0030 * np.cos(11 * a) * np.exp(-((tt - .05) / .06) ** 2)
                R = r + fo; G[i] = cen[i] + x * (np.cos(a) * R * (1 - .12 * f))[:, None] + y * (np.sin(a) * R)[:, None] + (dn * .088 + z * -.004) * (low ** 1.3 * f ** 1.5)[:, None]
            arm = s.tb; q = G[:14].reshape(-1, 3); G[:14] = arm.push(q, .0065, 3).reshape(14, k, 3)
            o, i = shell(G, .0038, True, .15, flip=False, edges=('end',)); i = shell(G[11:], .0038, True, .15, flip=False, edges=('end',))[1]; p.add(o, 'robe', ('sleeve', d)); p.add(i, 'accent', ('sleeve', d)); N = gnormal(G, True)
            g = G[-4:] + N[-4:] * .0022; g[0] -= N[-4] * .002; p.add(grid(g, True, uv=np.stack(np.meshgrid(np.linspace(0, 5, k + 1), np.linspace(.02, .98, 4)), -1)), 'trim', ('sleeve', d))
            for r, rr in ((-4, .0021), (-1, .0030)): p.add(tube(G[r] + N[r] * .002, rr, 6, closed=True, tile=.05, up=N[r]), 'gold', ('sleeve', d))
            p.add(tube(G[10] + N[10] * .0015, .0028, 6, closed=True, tile=.05, up=N[10]), 'gold', ('sleeve', d)); g = G[8:11] + N[8:11] * .0025; g[0] -= N[8] * .002; p.add(grid(g, True, uv=np.stack(np.meshgrid(np.linspace(0, 2, k + 1), np.linspace(.02, .98, 3)), -1)), 'trim', ('sleeve', d)); p.add(tube(G[8] + N[8] * .0015, .0022, 6, closed=True, tile=.05, up=N[8]), 'gold', ('sleeve', d))
        return p
    def belt(s):
        p = Part('Belt_Apothecary', 'belt'); z = s.WZ; k = 80
        def ring(z, off, tilt=0.):
            P = s.ringat(z, off, k); P[:, 2] += tilt * P[:, 0]; return P
        rows = [ring(z + dz, .0125 + e) for dz, e in ((.019, -.003), (.017, .0015), (.008, .0030), (0, .0033), (-.010, .0034), (-.017, .0030), (-.019, -.002))]; sash = np.stack([ring(z + dz, .0085 + .003 * np.sin(q * 2.2)) for q, dz in enumerate(np.linspace(.030, -.032, 12))]); a = np.arange(k) * 2 * np.pi / k
        sash += (sash - sash.mean((0, 1))) * [1, 1, 0] * (.012 * np.sin(np.arange(12)[:, None] * 2.1 + 2 * np.sin(2 * a)))[..., None]; p.add(grid(sash, True, .15, flip=True), 'accent', 'pel'); p.add(grid(np.stack(rows), True, .10, flip=True), 'leather', 'pel')
        for dz in (.0165, -.0165): p.add(tube(ring(z + dz, .0155), .0016, 5, closed=True, tile=.05), 'cord', 'pel')
        f = np.argmin(np.linalg.norm(rows[3] - [0, -1, z], axis=1)); c = rows[3][f] + [0, -.004, 0]; B = basis((0, -1, 0), (1, 0, 0)); q = np.array([(np.sign(np.cos(t)) * abs(np.cos(t)) ** .55 * .027, np.sign(np.sin(t)) * abs(np.sin(t)) ** .55 * .0245, 0) for t in np.arange(28) * 2 * np.pi / 28]); p.add(place(sweep(q, circle(8), .0042, .0036, up=(0, 0, 1.), closed=True, tile=.05), B, c), 'gold', 'pel'); p.add(place(s.crescent(.0165, .0058), B, c + [0, -.004, 0]), 'gold', 'pel'); p.add(place(s.gem(.0068), B, c + [.004, -.0045, 0]), 'crystal', 'pel')
        def at(ang, dz, out): i = int(round((ang % 360) / 360 * k)) % k; q = rows[3][i]; n = unit(q - [0, s.cy(z), z]); return q + n * out + [0, 0, dz], n
        # pouch (her right hip), potion vials (left hip), second pouch behind, hanging charms
        for ang, sc in ((222, 1.), (28, .82)):
            c, n = at(ang, -.048 * sc, .022); B = basis((0, 0, 1), np.cross([0, 0, 1], n) * -1); 
            b_ = rbox(.031 * sc, .017 * sc, .033 * sc, p=3.6); b_.V[:, 0] *= 1 - .10 * b_.V[:, 2] / (.033 * sc); fl = rbox(.0335 * sc, .0195 * sc, .019 * sc, p=3.6); fl.V[:, 2] += .017 * sc - .0055 * (1 - (fl.V[:, 0] / (.0335 * sc)) ** 2) * (fl.V[:, 2] < 0); 
            B = np.stack([np.cross(n, [0, 0, 1.]) * -1, n * 1., [0, 0, 1.]], 1); B[:, 0] = np.cross(B[:, 1], B[:, 2]); cl = place(s.star(.0085 * sc, .003), basis((0, 1, 0), (1, 0, 0)), (0, .0215 * sc, .004 * sc)); lp = [place(rbox(.0045, .004, .024, p=4), t=(x * sc, -.004, .042 * sc)) for x in (-.016, .016)]
            for m, mt in ((b_, 'leather'), (fl, 'leather2'), (cl, 'gold'), *[(l, 'leather2') for l in lp]): p.add(place(m, B, c), mt, 'pel')
        for ang, col, h in ((312, 'potion_a', 1.), (330, 'potion_b', .88), (347, 'potion_c', 1.05)):
            c, n = at(ang, -.052, .017); 
            for m, mt in s.vial(.0135 * h, .034 * h): p.add(place(m, rot(n, 4) , c - [0, 0, .017]), col if mt == 'LIQ' else mt, 'pel')
            p.add(tube(spline([c + [0, 0, .024], c + [0, 0, .036] + n * .003, c + [0, 0, .052] - n * .006], 6), .0022, 5, tile=.05), 'leather2', 'pel')
        c1, n1 = at(238, -.016, .006); c2, n2 = at(262, -.016, .006); p.add(s.chain(c1, c2, 9, .0052, sag=.022), 'gold', 'pel'); m_ = (c1 + c2) / 2 + [0, -.006, -.040]; p.add(place(s.star(.0125, .0035), basis((-.1, -1, 0)), m_), 'gold', 'pel')
        return p
    def vial(s, r, h):
        body = [(0, 0), (r * .75, .0004), (r, r * .35), (r, h * .55), (r * .82, h * .72), (r * .42, h * .84), (r * .40, h * .98), (r * .52, h * 1.0), (r * .52, h * 1.05), (r * .40, h * 1.07)]; liq = [(0, .0012), (r * .70, .0014), (r * .90, r * .4), (r * .90, h * .5), (0, h * .5)]; cork = [(0, h * .94), (r * .38, h * .94), (r * .44, h * 1.2), (r * .30, h * 1.24), (0, h * 1.24)]
        return [(lathe(liq, 14), 'LIQ'), (lathe(body, 14), 'glass'), (lathe(cork, 10), 'cork')]
    def boots(s):
        p = Part('Boots_Pointed', 'boots'); t = s.tights; top = .205
        for sg, d in ((1, 'l'), (-1, 'r')):
            an = s.j[d + '-ankle']; f1 = s.j[d + '-foot-2']; fw = unit((f1 - an) * [1, 1, 0]); sd = np.cross([0, 0, 1.], fw); V = t.V + s.tN * .0085; q = V - an; fo = q @ fw; la = q @ sd; k = smooth((fo - .085) / .085); low = 1 - smooth((V[:, 2] - .06) / .05)
            V = V + low[:, None] * (fw * (k * .026)[:, None] - sd * (la * k * .55)[:, None]); V[:, 2] += low * k ** 2 * .012 + low * .012 * smooth((.05 - fo) / .09) * 1.
            V[:, 2] = np.maximum(V[:, 2], .013 + low * k ** 2 * .010); V[:, 2] += .0016 * np.sin(V[:, 2] * 260 + 2 * np.cos(np.arctan2(la, fo))) * np.exp(-((V[:, 2] - .085) / .03) ** 2)
            b_ = M(V, t.F, t.U); b_.V = s.relax(b_, 5); m, L = cut(b_, lambda V: np.minimum(top + .008 * np.cos(np.arctan2(la if len(V) == len(la) else 0, 1)) - V[:, 2], V[:, 0] * sg)); w = ('leg', d); p.add(m, 'bootleather', w); P = smooth_loop(m.V[L[0]], 5); cc = P.mean(0)
            cu = [P + unit((P - cc) * [1, 1, 0]) * o + [0, 0, z] for o, z in ((-.004, -.010), (.000, .006), (.004, .0095), (.0085, .004), (.0105, -.010), (.0115, -.024), (.0085, -.027))]; cu = [resample(np.r_[c, c[:1]], 49)[:-1] for c in cu]; cu[4] += [0, 0, 0]; G = np.stack(cu); G[5:, :, 2] += .006 * np.cos(np.arange(48) * 2 * np.pi / 48 * 6); p.add(grid(G, True, .10, flip=s._fl(G)), 'accent', w); p.add(tube(G[5], .0024, 6, closed=True, tile=.05), 'gold', w)
            # sole and heel
            ft = m.V[m.V[:, 2] < .030]; u = (ft - an) @ fw; v = (ft - an) @ sd; ks = np.linspace(u.min() + .002, u.max() - .004, 16); hi = np.array([v[np.abs(u - x) < .011].max() for x in ks]); lo = np.array([v[np.abs(u - x) < .011].min() for x in ks]); c0 = (hi + lo) / 2; c0 = np.convolve(np.r_[c0[:1], c0, c0[-1:]], [.25, .5, .25], 'valid'); hw = np.maximum((hi - lo) / 2 + .0030, .003); hw[[0, 1, -2, -1]] *= [.55, .88, .80, .35]
            ol = np.concatenate([np.stack([ks, c0 + hw], 1), np.stack([ks, c0 - hw], 1)[::-1]]); ol = smooth_loop(ol, 2); zt = lambda u: .0225 + .010 * smooth((u - .085) / .085) ** 2; o3 = lambda z, sc: an * [1, 1, 0] + fw * ((ol[:, :1] - ol[:, 0].mean()) * sc + ol[:, 0].mean()) + sd * (ol[:, 1:] * sc) + np.stack([0 * ol[:, 0], 0 * ol[:, 0], (zt(ol[:, 0]) + z)], 1)
            G = np.stack([o3(-.003, .1), o3(-.0130, .94), o3(-.0120, 1.0), o3(-.003, 1.015), o3(0, .97)]); G[:, :, 2] = np.maximum(G[:, :, 2], .0105); p.add(grid(G, True, .1, flip=s._fl(G)), 'sole', w)
            he = [(0, 0), (.0215, 0), (.0225, .002), (.0205, .010), (.0225, .020), (0, .021)]; H = lathe(he, 18); H.V[:, 1] *= 1.05; p.add(place(H, basis((0, 0, 1), sd), an * [1, 1, 0] + fw * (u.min() + .026) + sd * c0[2]), 'sole', w)
            # laces with eyelets up the front
            bv = BVHTree.FromPolygons([Vector(x) for x in m.V], m.F)
            def fp(x, z, off): o = an * [1, 1, 0] + sd * x + np.array([0, 0, z]) + fw * .25; h = bv.ray_cast(Vector(o), Vector(-fw)); return (np.array(h[0]) if h[0] else o - fw * .2) + fw * off
            for z in np.linspace(.080, .165, 6):
                for a_ in (1, -1): p.add(tube(spline([fp(-a_ * .0125, z - .004, .001), fp(0, z + .002, .0035), fp(a_ * .0125, z + .008, .001)], 7), .0019, 5, tile=.05), 'cord', w); p.add(place(tube(np.stack([np.cos(b_ := np.arange(8) * np.pi / 4), np.sin(b_), 0 * b_], 1) * .0032, .0012, 5, closed=True, tile=.05), basis(fw, sd), fp(a_ * .0135, z - .004, .0012)), 'gold', w)
        return p
    def _fl(s, G): c = G.mean((0, 1)); N = gnormal(G, True); return bool((N * (G - c)).sum() < 0)
    def stockings(s, lo=.15, hi=.262, name='Legwear_Stockings', slot='legwear'):
        p = Part(name, slot); m = M(s.tights.V + s.tN * .0022, s.tights.F, s.tights.U); m, L = cut(m, lambda V: np.minimum(hi - V[:, 2], V[:, 2] - lo)); m.U = np.concatenate([[(m.V[i][0] * 3, m.V[i][2] / .046) for i in f] for f in m.F]); p.add(m, 'stocking'); return p
    def stocking_tops(s): return s.stockings(.258, .52, 'Legwear_StockingTops', 'legwear_upper')   # masked under long skirts
    def gloves(s):
        p = Part('Gloves_Fingerless', 'gloves'); b = s.b; m0 = subdiv(b.V[:13380], b.Fbody, np.concatenate([b.VT[t] for t in b.faces('body')[1]]) * 9, 1); N = b.normals(m0.V, m0.F)
        for sg, d in ((1, 'l'), (-1, 'r')):
            E, H = s.j[d + '-elbow'], s.j[d + '-hand']; ax = unit(H - E); fing = [s.j[f'{d}-finger-{i}-2'] for i in (2, 3, 4, 5)] + [s.j[f'{d}-finger-1-3']]; kn = [s.j[f'{d}-finger-{i}-1'] for i in (2, 3, 4, 5)] + [s.j[f'{d}-finger-1-2']]
            from scipy.spatial import cKDTree
            def f(V):
                out = (V - H) @ ax + .058; c = np.array(kn); dd, i = cKDTree(c).query(V); tip = np.array([-(V[r] - (c[i[r]] * .35 + .65 * fing[i[r]])) @ unit(fing[i[r]] - c[i[r]]) for r in range(len(V))]); far = (V - H) @ ax > .012; r = np.where(far, np.minimum(out, tip), out); near = np.linalg.norm(V - H, axis=1) < .16; return np.where(near & (V[:, 0] * sg > .1), r, -.01)
            m, L = cut(M(m0.V + N * .0026, m0.F, m0.U), f); p.add(m, 'glove')
            for l in L: Q = smooth_loop(m.V[l], 3); p.add(tube(Q, .0024 if len(l) > 40 else .0017, 6, closed=True, tile=.05), 'accent')
        return p
    def necklace(s):
        p = Part('Jewelry_MoonChoker', 'jewelry'); k = 48; P = []
        for a in np.arange(k) * 2 * np.pi / k:
            o = np.array([0, -.012, .806 + .011 * np.sin(a)]); u = np.array([np.cos(a), np.sin(a), 0]); h = s.bvh2().ray_cast(Vector(o), Vector(u))[0]; P.append(o + u * (min(np.linalg.norm(np.array(h) - o), .043) + .0026))
        P = smooth_loop(np.array(P), 4); p.add(sweep(P, np.array([(-1, 0), (-.8, .5), (0, .7), (.8, .5), (1, 0), (0, -.5)]), .0062, .0028, up=unit(P - P.mean(0)), closed=True, tile=.1), 'accent', 'body'); f = P[np.argmin(P[:, 1])]; p.add(place(s.crescent(.0115, .0036), basis((0, -1, .15)), f + [0, -.006, -.013]), 'gold', 'body'); p.add(place(s.gem(.0045), basis((0, -1, .15)), f + [.003, -.0065, -.013]), 'crystal', 'body')
        for sg in (1, -1): pass
        return p
    def bvh2(s):
        if not hasattr(s, 'bb'): s.bb = BVHTree.FromPolygons([Vector(v) for v in s.b.V[:13380]], [list(map(int, f)) for f in s.b.Fbody])
        return s.bb
    def cape(s):
        p = Part('Cape_Nightfall', 'cape'); n, k = 34, 90; a = np.linspace(-1, 1, k); G = np.zeros((n, k, 3)); r = np.random.default_rng(2)
        for i in range(n):
            t = i / (n - 1); z = .800 - .655 * t; th = a * np.radians(118 - 34 * smooth(t * 1.6)); R = .070 + .085 * smooth(t / .22) + .115 * t; f = .016 * smooth((t - .05) / .9) * (np.cos(8.5 * th * 1.6 + .6 * np.sin(3 * t)) + .3 * np.cos(17 * th))
            G[i] = np.stack([np.sin(th) * (R * 1.04 + f), .000 + np.cos(th) * (R * (.70 + .30 * t) + f) + .025 * t, z - .030 * np.abs(a) ** 2 * (1 - t) - .012 * np.abs(np.sin(6 * a)) * t], 1)
        up = G[:14].reshape(-1, 3); G[:14] = s.tb.push(up, .022, 4).reshape(14, k, 3)
        for _ in range(3): G[1:-1] = .5 * G[1:-1] + .25 * (G[2:] + G[:-2])
        o, i = shell(G, .004, False, .15); p.add(o, 'robe', 'cape'); p.add(i, 'accent', 'cape'); N = gnormal(G, False); g = G[-4:] + N[-4:] * .002; p.add(grid(g, False, uv=np.stack(np.meshgrid(np.linspace(0, 9, k), np.linspace(.02, .98, 4)), -1)), 'trim', 'cape')
        for P, u in ((G[-1], N[-1]), (G[:, 0], N[:, 0]), (G[:, -1], N[:, -1]), (G[0], N[0])): p.add(tube(P, .0032, 6, tile=.05, up=u), 'gold', 'cape')
        A, B = G[0, 0], G[0, -1]; p.add(s.chain(A, B, 13, .006, sag=.012), 'gold', 'cape'); 
        for q in (A, B): p.add(place(s.star(.016, .005), basis((0, -1, .2)), q + [0, -.004, 0]), 'gold', 'cape')
        return p
    def circlet(s):
        p = Part('Headgear_StarCirclet', 'headgear'); k = 72; P = []
        for a in np.arange(k) * 2 * np.pi / k - np.pi: d, R = s.headr(a, np.radians(66 + 6 * np.cos(a) * -1)); P.append(s.C + d * (R + .030))
        P = smooth_loop(np.array(P), 5); U = unit(P - s.C); p.add(sweep(P, circle(8), .0042, .0032, up=U, closed=True, tile=.05), 'gold', ('bone', 'head'))
        for i, r in ((k // 2, .021), (k // 2 - 5, .013), (k // 2 + 5, .013), (k // 2 - 10, .009), (k // 2 + 10, .009)): n = U[i]; p.add(place(s.star(r, r * .3), basis(n, (1, 0, 0)), P[i] + n * .003 + [0, 0, r * .4]), 'gold', ('bone', 'head'))
        p.add(place(s.gem(.0085), basis(U[k // 2]), P[k // 2] + U[k // 2] * .008 + [0, 0, .008]), 'crystal', ('bone', 'head')); return p
    def pauldrons(s):
        p = Part('Armor_MoonPauldrons', 'armor')
        for sg, d in ((1, 'l'), (-1, 'r')):
            S, E = s.j[d + '-shoulder'], s.j[d + '-elbow']; ax = unit(E - S); up = unit(np.array([sg * .55, 0, 1.])); B = basis(up, ax)
            for q, (sc, off, dn) in enumerate(((1., .036, -.002), (.95, .027, .022), (.90, .018, .046))):
                t = np.linspace(0, 1, 9); a = np.linspace(-1, 1, 21) * 1.75; G = np.stack([np.stack([np.full(21, -.030 + .062 * u), np.sin(a) * (.060 * sc + .004 * u), np.cos(a) * (.060 * sc + .004 * u) - .03 + .010 * np.sin(np.pi * u)], 1) for u in t]); o, i = shell(G, .004, False, .1, flip=True); T_ = S + ax * dn + up * (off - .018); 
                ed = tube(G[-1] + [0, 0, .001], .0034, 6, tile=.05, up=(1., 0, 0)); 
                for m, mt in ((o, 'steel'), (i, 'leather'), (ed, 'gold')): p.add(place(m, B, T_), mt, ('bone', 'upper_arm_' + d) if q else ('two', 'clavicle_' + d, 'upper_arm_' + d))
            p.add(place(s.crescent(.018, .005), basis(up, ax), S + up * .053 + ax * .012), 'gold', ('two', 'clavicle_' + d, 'upper_arm_' + d))
        return p

    # ---- hand-held props: built around the grip, shaft along +Z ------------------
    def wood_shaft(s, pts, r, k=12, n=40, seed=0, knots=5):
        P = spline(pts, n); t = np.linspace(0, 1, n); g = np.random.default_rng(seed); q = np.interp(t, np.linspace(0, 1, len(r)), r)
        for c in np.linspace(.08, .92, knots) + g.uniform(-.04, .04, knots): q = q * (1 + .22 * np.exp(-((t - c) / .012) ** 2))
        return sweep(P, circle(k) * (1 + .07 * np.sin(np.arange(k) * 2.6))[:, None], q, q, up=(0, 1., .01), tile=.12, uvu=1)
    def staff(s):
        p = Part('Weapon_CrescentStaff', 'main_hand'); w = 'tool'; z0, z1 = -.575, .60; p.add(s.wood_shaft([(0, 0, z0), (.004, 0, -.3), (0, 0, 0), (-.003, .002, .3), (0, 0, z1)], [.0095, .0110, .0105, .0115, .0140], 12, 34), 'wood2', w)
        p.add(lathe([(0, z0 - .02), (.008, z0 - .012), (.0135, z0), (.0140, z0 + .035), (.0165, z0 + .040), (.0110, z0 + .046)], 14), 'gold', w)
        for z, h in ((-.045, .012), (.045, .012)): p.add(tube(circle3(.0135, z), .003, 6, closed=True, tile=.05), 'gold', w)
        t = np.linspace(0, 1, 90); q = t * 2 * np.pi * 8; p.add(sweep(np.stack([np.cos(q) * .0118, np.sin(q) * .0118, -.045 + .09 * t], 1), circle(5), .0034, .0022, up=np.stack([np.cos(q), np.sin(q), 0 * q], 1), tile=.05), 'leather', w)
        # cradle: twisted roots opening into a crescent that holds the crystal
        for i in range(4):
            a = i * np.pi / 2 + .4; T = np.linspace(0, 1, 22); ang = a + T * 2.2; r = np.interp(T, [0, .25, .55, .8, 1], [.012, .016, .040, .036, .017]); z = z1 - .05 + T * .175; p.add(tube(np.stack([np.cos(ang) * r, np.sin(ang) * r, z], 1), np.interp(T, [0, .5, 1], [.0085, .0065, .0014]), 7, tile=.1), 'wood2', w)
        m = place(s.crescent(.082, .0095), rot((0, 0, 1), 90) , (0, 0, 0)); m = place(m, np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0.]]) @ np.diag([1, 1, -1]) @ np.eye(3), (0, .0, z1 + .085)); m.F = [f[::-1] for f in m.F] if False else m.F; p.add(m, 'gold', w)
        k = 7; a = np.arange(k) * 2 * np.pi / k; rr = [(.001, -.044), (.0175, -.022), (.0225, .006), (.0155, .030), (.001, .056)]; g = lathe(rr, k); g.sharp = True; p.add(place(g, rot((1, .3, 0), 5), (0, 0, z1 + .055)), 'crystal', w)
        p.add(tube(circle3(.0165, z1 - .052), .0042, 6, closed=True, tile=.05), 'gold', w); c = np.array([.030, 0, z1 - .040]); p.add(s.chain((.016, 0, z1 - .050), (.034, 0, z1 - .105), 5, .0052), 'gold', w); p.add(place(s.star(.015, .004), basis((0, -1, 0)), (.036, 0, z1 - .124)), 'gold', w); return p
    def broom(s):
        p = Part('Weapon_Broom', 'main_hand'); w = 'tool'; rng = np.random.default_rng(9); p.add(s.wood_shaft([(0, 0, .56), (.008, .006, .34), (0, 0, 0), (-.008, 0, -.22), (0, 0, -.40)], [.0105, .0125, .0115, .0130, .0120], 12, 34, 3), 'wood', w)
        def tw(a, r0, r1, z1, wd, sd): T = np.linspace(0, 1, 9); r = r0 + (r1 - r0) * np.sin(T * np.pi * .62) ** 1.1 / .93; b = a + .25 * np.sin(sd) * T; return np.stack([np.cos(b) * r, np.sin(b) * r, -.31 + (z1 + .31) * T], 1)
        core = lathe([(.012, -.29), (.024, -.315), (.040, -.38), (.050, -.45), (.046, -.52), (.030, -.565), (.0, -.57)], 18, flip=True); p.add(core, 'straw', w)
        for i in range(54):
            a = i * 2.39996; lay = i % 3; P = tw(a, .013 + .003 * lay, rng.uniform(.044, .060), -.575 + rng.uniform(-.03, .03), 0, i); T = np.linspace(0, 1, 9); up = unit(P * [1, 1, 0] + 1e-6); p.add(sweep(P, s.LOCK[:, :], .0095 * (.7 + .5 * T) * (1 - .92 * smooth((T - .72) / .28)), .0050 * (1 - .8 * smooth((T - .72) / .28)), up=up, tile=.12), 'straw', w)
        for z, r in ((-.305, .0215), (-.318, .0255), (-.331, .0300), (-.375, .0465)): p.add(tube(circle3(r, z), .0042, 6, closed=True, tile=.05), 'leather' if z > -.35 else 'accent', w)
        p.add(place(s.crescent(.018, .005), basis((0, -1, 0)), (0, -.034, -.330)), 'gold', w); return p
    def wand(s):
        p = Part('Weapon_HexWand', 'main_hand'); w = 'tool'; p.add(s.wood_shaft([(0, 0, -.05), (0, 0, .05), (.006, 0, .15), (0, 0, .24)], [.0088, .0080, .0062, .0040], 10, 24, 5, 3), 'wood2', w); g = lathe([(.0005, .232), (.0085, .246), (.0095, .258), (.0005, .284)], 6); g.sharp = True; p.add(g, 'crystal', w)
        for z in (-.05, .042, .232): p.add(tube(circle3(.0095 if z < .1 else .0055, z), .0026, 6, closed=True, tile=.05), 'gold', w)
        return p
    def book(s, name='Offhand_Spellbook', w='offhand'):
        """Open grimoire resting on the left palm; local +Z is the grip axis, pages face -X (up when held)."""
        p = Part(name, 'off_hand'); hw, hh, op = .108, .074, np.radians(16); X = lambda u: u  # u across, z along spine
        def leafs(z0, z1, off, n=12):
            r = []
            for sg in (-1, 1):
                u = np.linspace(0, 1, n); x = sg * hw * u * .95; y = np.abs(x) * np.sin(op) + .016 * np.sin(np.pi * np.minimum(1, u * 1.15 + .02)) * (1 - u * .35) + off; r.append(np.stack([x, y], 1))
            L = np.concatenate([r[0][::-1], r[1][1:]]); return np.stack([np.stack([L[:, 0], L[:, 1], np.full(len(L), z)], 1) for z in (z0, z1)])
        A = leafs(-hh * .95, hh * .95, .004); k = A.shape[1]; pg = grid(A, False, uv=np.stack(np.meshgrid(np.linspace(0, 1, k), [0, 1]), -1)); 
        cx = np.linspace(-1, 1, 21); C = np.stack([np.stack([cx * hw, np.abs(cx) * hw * np.sin(op) - .0045 + .004 * np.exp(-(cx / .08) ** 2) * -1, np.full(21, z)], 1) for z in np.linspace(-hh, hh, 5)]); o, i = shell(C, .0055, False, .15); sides = []
        low = A.copy(); low[:, :, 1] = np.abs(A[:, :, 0]) * np.sin(op) - .002
        for e in (0, 1): sides.append(grid(np.stack([A[e], low[e]]), False, .05, flip=(e == 1)))
        for e in (0, -1): sides.append(grid(np.stack([A[:, e], low[:, e]]), False, .05, flip=(e == 0)))
        T = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1.]]); L = [(pg, 'page'), (o, 'cover'), (i, 'cover')] + [(q, 'paper') for q in sides]
        for x in (-1, 1):
            for z in (-1, 1): L.append((place(rbox(.012, .0040, .012, p=3.), t=(x * (hw - .009), hw * np.sin(op) - .006, z * (hh - .009))), 'gold'))
        L.append((place(s.crescent(.024, .004), np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]]), (-.045, .045 * np.sin(op) - .0115, 0)), 'gold')); L.append((tube(spline([(.004, .020, hh * .9), (.008, .012, hh * 1.12), (.012, .001, hh * 1.32), (.006, -.012, hh * 1.5)], 12), .0030, 6, tile=.05), 'accent'))
        # sit the spine on the palm: palm normal is local -X, so rotate page-up (+Y) onto -X
        Rm = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.]])
        for m, mt in L: p.add(place(m, Rm, (-.004, .0, .0)), mt, w)
        return p
    def bottle(s):
        p = Part('Offhand_PotionFlask', 'off_hand'); r, h = .034, .085
        for m, mt in s.vial(r, h): p.add(place(m, t=(0, 0, -.030)), 'potion_b' if mt == 'LIQ' else mt, 'offhand')
        p.add(tube(circle3(.0165, .042), .003, 6, closed=True, tile=.05), 'gold', 'offhand'); return p
    def shield(s):
        p = Part('Shield_MoonWard', 'off_hand'); k = 40; Rm = np.array([[0, 0, 1.], [1, 0, 0], [0, 1, 0]])
        prof = [(0, .030), (.045, .028), (.09, .021), (.128, .008), (.135, .004)]; fr = lathe(prof[::-1], k); bk = lathe([(.135, .002), (.128, .001), (.09, .012), (.045, .019), (0, .021)], k, flip=False); rim = tube(circle3(.135, .004, k), .0068, 8, closed=True, tile=.05)
        for m, mt in ((fr, 'steel'), (bk, 'leather'), (rim, 'gold'), (tube(circle3(.092, .0215, k), .003, 6, closed=True, tile=.05), 'gold'), (place(s.crescent(.058, .010), t=(0, 0, .029)), 'gold'), (place(s.star(.026, .008), t=(.022, 0, .031)), 'gold')): p.add(place(m, Rm, (.030, 0, 0)), mt, 'offhand')
        return p
    def cauldron(s):
        p = Part('Prop_Cauldron', 'prop'); R = .15; prof = [(.001, .030), (.075, .040), (.130, .080), (.152, .135), (.145, .190), (.122, .225), (.128, .238), (.142, .246), (.140, .256), (.126, .258), (.116, .240), (.132, .190), (.138, .140)]; p.add(lathe(prof, 36), 'iron', 'prop'); 
        a = np.arange(36) * 2 * np.pi / 36; br = np.stack([np.stack([np.cos(a) * r, np.sin(a) * r, .206 + .004 * np.sin(3 * a + r * 60) * (r / .12)], 1) for r in (.128, .09, .05, .001)]); p.add(grid(br, True, .1), 'brew', 'prop')
        for i, (x, y, r) in enumerate(((.04, .02, .018), (-.05, .03, .013), (.0, -.055, .015), (.07, -.03, .009), (-.03, -.03, .008))): p.add(place(rbox(r, r, r * .8, p=2.), t=(x, y, .208)), 'brew', 'prop')
        for i in range(3): b = i * 2 * np.pi / 3 + .5; p.add(tube(spline([(np.cos(b) * .085, np.sin(b) * .085, .055), (np.cos(b) * .118, np.sin(b) * .118, .030), (np.cos(b) * .128, np.sin(b) * .128, .003)], 8), np.linspace(.017, .010, 8), 8), 'iron', 'prop')
        for sg in (1, -1): p.add(tube(np.stack([sg * (.146 + .030 * np.sin(t_ := np.linspace(0, np.pi, 12))), .030 * np.cos(t_), .195 + 0 * t_], 1), .006, 7, tile=.05), 'iron', 'prop')
        p.add(tube(circle3(.1535, .150, 36), .005, 6, closed=True, tile=.05), 'gold', 'prop'); return p
def circle3(r, z, k=20): a = np.arange(k) * 2 * np.pi / k; return np.stack([np.cos(a) * r, np.sin(a) * r, np.full(k, float(z))], 1)
