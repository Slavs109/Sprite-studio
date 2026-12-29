"""Signed-volume winding audit per connected component (closed or capped) and outward test for open cloth."""
import numpy as np
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
def audit(m, tris):
    T, _ = tris(m); _, inv = np.unique(np.round(m.V, 6), axis=0, return_inverse=True); inv = inv.ravel(); W = inv[T]; n = inv.max() + 1
    e = np.concatenate([W[:, [0, 1]], W[:, [1, 2]], W[:, [2, 0]]]); k, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), False); tl = lab[W[:, 0]]; out = []
    ek = np.sort(e, 1); u, c = np.unique(ek, axis=0, return_counts=True); bl = lab[u[c == 1][:, 0]]
    for q in range(k):
        t = T[tl == q]
        if not len(t): continue
        c_ = m.V[np.unique(t)].mean(0); p = m.V[t] - c_; v = np.einsum('ij,ij->i', p[:, 0], np.cross(p[:, 1], p[:, 2])).sum() / 6; out.append((v, int((bl == q).sum()), len(t)))
    return out
if __name__ == '__main__':
    import rk, geo, parts_face; from parts import *; from glb import tris
    rk.reset(); k = Kit(); P = parts_face.head_parts(k, Part, M, geo) + [getattr(k, f)() for f in ['hair_long', 'hat', 'bodice', 'skirt', 'sleeves', 'belt', 'boots', 'stockings', 'necklace', 'staff', 'broom', 'wand', 'book', 'bottle', 'shield', 'cape', 'gloves', 'circlet', 'pauldrons', 'hair_bob', 'cauldron']]
    for p in P:
        r = {}
        for m, mt, w, q in p.items:
            for v, b, n in audit(m, tris): a = r.setdefault((mt, 'open' if b else 'closed'), [0, 0]); a[0 if v > 0 else 1] += 1
        print(p.name, {k_: tuple(v) for k_, v in r.items()})
