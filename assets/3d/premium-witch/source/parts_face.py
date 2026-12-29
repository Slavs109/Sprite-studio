import numpy as np
def eyeballs(b, nr=14, ns=32):
    out = []
    for d in 'lr':
        F, _ = b.faces(f'helper-{d}-eye'); u = np.unique(np.concatenate(F)); B = b.b(b.src[u]); c = (B.min(0) + B.max(0)) / 2; r = np.ptp(B[:, 0]) / 2
        V = [[0, -1, 0]]; 
        for i in range(1, nr + 1):
            t = i / nr * np.pi * .46
            for k in range(ns): a = 2 * np.pi * k / ns; V.append([np.sin(t) * np.cos(a), -np.cos(t), np.sin(t) * np.sin(a)])
        V = np.array(V); ang = np.arccos(np.clip(-V[:, 1], -1, 1)); h = np.linalg.norm(V[:, [0, 2]], axis=1) + 1e-9
        U = .5 + .5 * V[:, [0, 2]] * np.minimum(1, ang[:, None] / 1.35 / h[:, None] * 1.)
        Fc = [(0, 1 + k, 1 + (k + 1) % ns) for k in range(ns)]
        for i in range(nr - 1):
            for k in range(ns): a = 1 + i * ns + k; e = 1 + i * ns + (k + 1) % ns; Fc.append((a, a + ns, e + ns, e))
        V = V * (1 - .075 * np.clip((ang - .55) / .9, 0, 1) ** 1.5)[:, None]; out.append((b.warp_points(c + V * r), Fc, np.concatenate([U[list(f)] for f in Fc])))
    return out
def head_parts(k, Part, M, geo):
    """Face module: skin, eyes, lashes, sculpted brows, teeth, tongue; all share one set of expression morphs."""
    b = k.b; p = Part('Head_Witch', 'head'); names = list(b.expr)
    def sub(groups):
        F, T = b.faces(*groups); u = np.unique(np.concatenate(F)); mp = -np.ones(len(b.V), int); mp[u] = np.arange(len(u)); return M(b.V[u], [list(mp[f]) for f in F], np.concatenate([b.VT[t] for t in T])), u
    W = b.WX[:13380]; hi = [b.bn.index(x) for x in ('head', 'neck_01')]; hw = W[:, hi].sum(1); F, T = b.faces('body'); F0 = np.array([f if len(f) == 4 else f + f[-1:] for f in F]); isH = (hw[F0].min(1) > .02) | ((b.V[F0][:, :, 2].min(1) > .715) & (np.abs(b.V[F0][:, :, 0]).max(1) < .088))
    reg = {'Head_Witch': isH}; bone = np.array([b.bn[i] for i in W.argmax(1)]); hand = np.isin(bone, [x for x in b.bn if x.split('_')[0] in ('hand', 'index', 'middle', 'ring', 'pinky', 'thumb')]); arm = np.isin(bone, ['upperarm_l', 'upperarm_r', 'lowerarm_l', 'lowerarm_r']); leg = np.isin(bone, ['thigh_l', 'thigh_r', 'calf_l', 'calf_r', 'foot_l', 'foot_r', 'ball_l', 'ball_r'])
    h = hand[F0].any(1); a = arm[F0].any(1) & ~h; l = leg[F0].all(1); out = [p]
    def reg_mesh(mask):
        ix = np.where(mask)[0]; u = np.unique(F0[ix]); mp = -np.ones(13380, int); mp[u] = np.arange(len(u)); m = M(b.V[u], [list(mp[F[i]]) for i in ix], np.concatenate([b.VT[T[i]] for i in ix])); m.N = k.N[u]; return m, u
    m, u = reg_mesh(isH); p.add(m, 'skin', 'body', {n: b.expr[n][u] for n in names})
    for V, Fc, U in eyeballs(b): p.add(M(V, Fc, U), 'eye', ('eye', V[:, 0].mean() > 0))
    for g, mt in ((['helper-l-eyelashes-2', 'helper-r-eyelashes-2'], 'lash'), (['helper-upper-teeth'], 'teeth'), (['helper-lower-teeth'], 'teeth'), (['helper-tongue'], 'tongue')): m, u = sub(g); m.V = m.V + ([0, -.0015, -.0062] if 'upper' in g[0] else [0, 0, 0]); p.add(m, mt, ('bone', 'head'), {n: b.expr[n][u] for n in names})
    from mathutils import Vector
    for sg in (1, -1):
        e = b.eyeL * [sg, 1, 1]; P = []
        for t in np.linspace(0, 1, 16):
            x = sg * (.0185 + .062 * t); z = e[2] + .0405 + .0125 * np.sin(np.pi * min(1, t * .82 + .06)) - .001 * t; ht = k.bvh.ray_cast(Vector((x, -.4, z)), Vector((0, 1, 0)))[0]; P.append(np.array(ht) + [0, -.0012, 0])
        P = geo.spline(P, 18); t = np.linspace(0, 1, 18); w = .0058 * (.55 + .45 * geo.smooth(t / .30)) * (1 - .88 * geo.smooth((t - .45) / .55)); m = geo.sweep(P, geo.circle(8), w, w * .42, up=(0, -1., 0), tile=.03); d, i = k.body.t.query(np.repeat(P, 8, 0) if len(m.V) == 8 * len(P) else m.V, k=28); q = 1 / (d + 4e-3) ** 2; q /= q.sum(1, keepdims=True); p.add(m, 'brow', ('bone', 'head'), {n: (b.expr[n][:13380][i] * q[..., None]).sum(1) for n in names})
    for nm, mask in (('Body_Torso', ~isH & ~h & ~a & ~l), ('Body_Arms', a & ~isH), ('Body_Hands', h), ('Body_Legs', l)): m, _ = reg_mesh(mask); out.append(Part(nm, nm.lower()).add(m, 'skin', 'body'))
    return out
