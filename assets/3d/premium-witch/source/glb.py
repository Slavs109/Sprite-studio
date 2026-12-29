"""Minimal, dependency-free GLB writer: skinned modular meshes, morph targets, shared PBR textures, clips."""
import numpy as np, json, struct, os
from geo import *; from rig import C, m2q
import mats
class GLB:
    def __init__(s, texdir=None, gen='Sprite Studio premium-witch pipeline'):
        s.d = {'asset': {'version': '2.0', 'generator': gen, 'copyright': 'CC0-1.0; see LICENSES.md'}, 'scene': 0, 'scenes': [{'nodes': []}], 'nodes': [], 'meshes': [], 'skins': [], 'materials': [], 'textures': [], 'images': [], 'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}], 'animations': [], 'accessors': [], 'bufferViews': [], 'buffers': []}; s.b = bytearray(); s.mt = {}; s.im = {}; s.td = texdir; s.ext = set()
    def view(s, by, target=None):
        while len(s.b) % 4: s.b.append(0)
        v = {'buffer': 0, 'byteOffset': len(s.b), 'byteLength': len(by)}; 
        if target: v['target'] = target
        s.b += by; s.d['bufferViews'].append(v); return len(s.d['bufferViews']) - 1
    def acc(s, a, typ, ct='f', mm=False, target=None, norm=False):
        a = np.asarray(a); dt = {'f': ('<f4', 5126), 'H': ('<u2', 5123), 'I': ('<u4', 5125), 'B': ('u1', 5121)}[ct]; x = a.astype(dt[0]); r = {'bufferView': s.view(x.tobytes(), target), 'componentType': dt[1], 'count': len(a), 'type': typ}
        if mm: r['min'] = np.atleast_1d(x.min(0)).tolist(); r['max'] = np.atleast_1d(x.max(0)).tolist()
        if norm: r['normalized'] = True
        s.d['accessors'].append(r); return len(s.d['accessors']) - 1
    def tex(s, n):
        if n not in s.im:
            p = f'{s.td}/{n}.png'
            if not os.path.exists(p): return None
            s.d['images'].append({'name': n, 'uri': s.uri + n + '.png'} if s.uri else {'name': n, 'mimeType': 'image/png', 'bufferView': s.view(open(p, 'rb').read())}); s.d['textures'].append({'sampler': 0, 'source': len(s.d['images']) - 1}); s.im[n] = len(s.d['textures']) - 1
        return s.im[n]
    def mat(s, n):
        if n in s.mt: return s.mt[n]
        tx, tint, rs, ms, o = mats.T[n]; pb = {'baseColorFactor': [*mats.lin(tint), o.get('alpha', 1)], 'roughnessFactor': min(1., rs), 'metallicFactor': ms}; m = {'name': 'Witch_' + n, 'pbrMetallicRoughness': pb}
        if s.td and tx:
            for k, sl in (('albedo', 'baseColorTexture'), ('orm', 'metallicRoughnessTexture')):
                i = s.tex(f'{tx}_{k}'); 
                if i is not None: pb[sl] = {'index': i}
            i = s.tex(f'{tx}_normal'); 
            if i is not None: m['normalTexture'] = {'index': i, 'scale': o.get('n', 1.)}
        if 'emit' in o:
            m['emissiveFactor'] = mats.lin(o['emit'][0]); st = o['emit'][1]
            if st > 1: m['extensions'] = {'KHR_materials_emissive_strength': {'emissiveStrength': st}}; s.ext.add('KHR_materials_emissive_strength')
            else: m['emissiveFactor'] = [x * st for x in m['emissiveFactor']]
        if n in ('lash', 'page', 'paper', 'brew', 'glass'): m['doubleSided'] = True
        if 'alpha' in o: m['alphaMode'] = 'BLEND'
        s.d['materials'].append(m); s.mt[n] = len(s.d['materials']) - 1; return s.mt[n]
    def skeleton(s, r):
        s.r = r; base = len(s.d['nodes'])
        for i, n in enumerate(r.names):
            p = r.par[i]; R = r.Rr[i] if p is None else r.Rr[p].T @ r.Rr[i]; t = r.P[i] if p is None else r.Rr[p].T @ (r.P[i] - r.P[p]); nd = {'name': n, 'translation': (C @ t).tolist()}; q = m2q((C @ R @ C.T)[None])[0]
            if abs(q[3]) < .999999: nd['rotation'] = q.tolist()
            s.d['nodes'].append(nd)
            if p is not None: s.d['nodes'][base + p].setdefault('children', []).append(base + i)
        IB = []
        for i in range(len(r.names)): M4 = np.eye(4); M4[:3, :3] = C @ r.Rr[i] @ C.T; M4[:3, 3] = C @ r.P[i]; IB.append(np.linalg.inv(M4).T.ravel())
        s.d['skins'].append({'name': 'WitchSkeleton', 'inverseBindMatrices': s.acc(np.array(IB), 'MAT4'), 'skeleton': base, 'joints': list(range(base, base + len(r.names)))}); s.base = base; s.top = len(s.d['nodes']); s.d['nodes'].append({'name': 'Witch', 'children': [base]}); s.d['scenes'][0]['nodes'].append(s.top)
    def mesh(s, name, prims, morphs=None, extras=None, skin=True):
        """prims: list of dict(mat, V, N, U, Col, J, W, I, morph{name:(dV,dN)})"""
        P = []
        for p in prims:
            at = {'POSITION': s.acc(p['V'] @ C.T, 'VEC3', mm=True, target=34962), 'NORMAL': s.acc(p['N'] @ C.T, 'VEC3', target=34962), 'TEXCOORD_0': s.acc(p['U'], 'VEC2', target=34962)}
            if p.get('Col') is not None: at['COLOR_0'] = s.acc(np.c_[np.clip(p['Col'], 0, 1) * 255 + .5, np.full(len(p['V']), 255)], 'VEC4', 'B', target=34962, norm=True)
            if skin: at['JOINTS_0'] = s.acc(p['J'], 'VEC4', 'B', target=34962); at['WEIGHTS_0'] = s.acc(p['W'], 'VEC4', target=34962)
            q = {'attributes': at, 'indices': s.acc(p['I'].ravel(), 'SCALAR', 'H' if len(p['V']) < 65535 else 'I', target=34963), 'material': s.mat(p['mat'])}
            if morphs and 'morph' not in p: z = np.zeros_like(p['V']); p['morph'] = {k: (z, z) for k in morphs}
            if morphs: q['targets'] = [{'POSITION': s.acc(p['morph'][k][0] @ C.T, 'VEC3', mm=True, target=34962), 'NORMAL': s.acc(p['morph'][k][1] @ C.T, 'VEC3', target=34962)} for k in morphs]
            P.append(q)
        me = {'name': name, 'primitives': P}
        if morphs: me['weights'] = [0.] * len(morphs); me['extras'] = {'targetNames': list(morphs)}
        s.d['meshes'].append(me); nd = {'name': name, 'mesh': len(s.d['meshes']) - 1}
        if skin: nd['skin'] = 0
        if extras: nd['extras'] = extras
        s.d['nodes'].append(nd); i = len(s.d['nodes']) - 1
        if skin: s.d['nodes'][s.top].setdefault('children', []).append(i)
        else: s.d['scenes'][0]['nodes'].append(i)
        return i
    def clip(s, name, dur, L, root, morph=None, fingers=False):
        r = s.r; T = len(L); t = s.acc(np.linspace(0, dur, T), 'SCALAR', mm=True); a = {'name': name, 'samplers': [], 'channels': []}; one = None
        def ch(node, path, v, typ, tt=None): a['samplers'].append({'input': t if tt is None else tt, 'output': s.acc(v, typ), 'interpolation': 'LINEAR'}); a['channels'].append({'sampler': len(a['samplers']) - 1, 'target': {'node': node, 'path': path}})
        for i, n in enumerate(r.names):
            if n in ('tool', 'offhand', 'nock', 'jaw', 'hair_front', 'hair_back') or n[:4] == 'brow' or n[:3] == 'eye' or (not fingers and n.split('_')[0] in ('thumb', 'index', 'fingers')): continue
            p = r.par[i]; R = L[:, i] @ r.Rr[i] if p is None else r.Rr[p].T @ L[:, i] @ r.Rr[i]; q = m2q(C @ R @ C.T); 
            for k in range(1, T):
                if q[k] @ q[k - 1] < 0: q[k] = -q[k]
            if np.ptp(q, 0).max() < 1e-4:
                if one is None: one = s.acc(np.array([0.]), 'SCALAR', mm=True)
                ch(s.base + i, 'rotation', q[:1], 'VEC4', one)
            else: ch(s.base + i, 'rotation', q, 'VEC4')
        i = r.ix['pelvis']; ch(s.base + i, 'translation', (root + r.P[i] - r.P[r.par[i]]) @ C.T, 'VEC3')
        if morph is not None and s.face is not None: ch(s.face, 'weights', morph.reshape(-1), 'SCALAR')
        s.d['animations'].append(a)
    face = None; uri = None
    def save(s, path):
        while len(s.b) % 4: s.b.append(0)
        d = {k: v for k, v in s.d.items() if v or k in ('scene',)}; 
        if s.ext: d['extensionsUsed'] = sorted(s.ext)
        d['buffers'] = [{'byteLength': len(s.b)}]; j = json.dumps(d, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
        with open(path, 'wb') as f: f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(j) + 8 + len(s.b)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(s.b), 0x004E4942) + bytes(s.b))
        return path
def tris(m):
    T, K = [], []; c = 0
    for f in m.F:
        for a in range(1, len(f) - 1): T.append((f[0], f[a], f[a + 1])); K.append((c, c + a, c + a + 1))
        c += len(f)
    return np.array(T), np.array(K)
def vnormals(V, T, weld=True):
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); N = np.zeros_like(V); 
    if weld: _, inv = np.unique(np.round(V, 6), axis=0, return_inverse=True); inv = inv.ravel()
    else: inv = np.arange(len(V))
    for k in range(3): np.add.at(N, inv[T[:, k]], n)
    N = N[inv]; return unit(N)
def prim(m, mat, W, col, keys=None):
    """M + dense weights -> deduplicated GPU vertices."""
    T, K = tris(m); sharp = getattr(m, 'sharp', False)
    ar = np.linalg.norm(np.cross(m.V[T[:, 1]] - m.V[T[:, 0]], m.V[T[:, 2]] - m.V[T[:, 0]]), axis=1); ok = ar > 1e-12; T, K = T[ok], K[ok]
    if sharp: N = None; fn = unit(np.cross(m.V[T[:, 1]] - m.V[T[:, 0]], m.V[T[:, 2]] - m.V[T[:, 0]])); vi = T.ravel(); uv = m.U[K.ravel()]; Nn = np.repeat(fn, 3, 0); I = np.arange(len(vi)).reshape(-1, 3)
    else:
        N = getattr(m, 'N', None); N = vnormals(m.V, T) if N is None else N; key = np.c_[T.ravel(), np.round(m.U[K.ravel()] * 4096)]; u, fi, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); vi = T.ravel()[fi]; uv = m.U[K.ravel()][fi]; Nn = N[vi]; I = inv.reshape(-1, 3)
    w = W[vi]; J = np.argsort(-w, 1)[:, :4]; ww = np.take_along_axis(w, J, 1); ww[ww < .004] = 0; ww /= ww.sum(1, keepdims=True); J[ww == 0] = 0; uv = np.c_[uv[:, 0], 1 - uv[:, 1]]
    p = dict(mat=mat, V=m.V[vi], N=Nn, U=uv, Col=col[vi], J=J, W=ww, I=I)
    if keys: p['morph'] = {k: (d[vi], (vnormals(m.V + d, T) - vnormals(m.V, T))[vi]) for k, d in keys.items()}
    return p
def merge(ps):
    out = {}
    for p in ps: out.setdefault(p['mat'], []).append(p)
    R = []
    for k, L in out.items():
        o = 0; I = []
        for p in L: I.append(p['I'] + o); o += len(p['V'])
        q = {a: np.concatenate([p[a] for p in L]) for a in ('V', 'N', 'U', 'Col', 'J', 'W')}; q['mat'] = k; q['I'] = np.concatenate(I)
        if any('morph' in p for p in L):
            ks = next(p['morph'] for p in L if 'morph' in p); q['morph'] = {a: tuple(np.concatenate([p['morph'][a][e] if 'morph' in p else np.zeros_like(p['V']) for p in L]) for e in (0, 1)) for a in ks}
        R.append(q)
    return R
def simplify(p, ratio, err=.02):
    import meshoptimizer as mo
    n = len(p['I']) * 3; I = p['I'].astype(np.uint32).ravel(); V = p['V'].astype(np.float32); out = np.zeros(n, np.uint32); r = np.zeros(1, np.float32); k = mo.simplify(out, I, V, target_index_count=max(12, int(n * ratio) // 3 * 3), target_error=err, result_error=r) if ratio < 1 else n
    if ratio >= 1: return p
    I2 = out[:k].reshape(-1, 3); u, inv = np.unique(I2, return_inverse=True); q = {a: p[a][u] for a in ('V', 'N', 'U', 'Col', 'J', 'W')}; q['I'] = inv.reshape(-1, 3); q['mat'] = p['mat']
    if 'morph' in p: q['morph'] = {a: (b[u], c[u]) for a, (b, c) in p['morph'].items()}
    return q
