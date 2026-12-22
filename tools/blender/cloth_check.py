"""python cloth_check.py wrench,ice … [--raw]: finished layers in every stored fighting pose: folded-over faces per layer and inner layers that come out through an outer one"""
import sys, contextlib, io
from cloth import *
import parts_cloth as pc
def stack(layers, k=8):
    """for every pair inner/outer: inner points that lie under the outer one in the bind pose"""
    o = []
    for i, a in enumerate(layers):
        used = np.zeros(len(a.P), bool); used[a.M.T[a.keep].ravel()] = True
        for b in layers[i + 1:]:
            if b.n0 < 60: continue
            bd = b.M1.border(); db = cKDTree(b.P1[bd]).query(b.P1)[0] if len(bd) else np.full(len(b.P1), 9.); d, j = cKDTree(b.P1).query(a.P); n = vnormals(b.P1, b.M1.T)[j]; v = b.P1[j] - a.P; m = used & (d < .05) & (np.einsum('ij,ij->i', v, a.N) > .5 * d) & (np.einsum('ij,ij->i', n, a.N) > .2) & (db[j] > .012)
            if m.any(): o.append((a, b, np.where(m)[0]))
    return o
def check(b, layers, poses=None, quiet=False):
    S = stack(layers); r = {}
    for p in poses or POSES:
        MM = fk(b.J, p, 1.); Q = [skin(l.P1, l.W1, MM) for l in layers]; I = {id(l): i for i, l in enumerate(layers)}
        for l, q in zip(layers, Q):
            T = l.M.T[l.keep]; A = mats(l.W1[T].mean(1), l.P1[T].mean(1), MM)[:, :, :3]; fn = lambda P: np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); n0 = nrm(fn(l.P1) + 1e-15); n1 = nrm(np.einsum('nij,nj->ni', np.linalg.inv(A + np.eye(3) * 1e-6).transpose(0, 2, 1) * np.linalg.det(A)[:, None, None], n0)); k = int((np.einsum('ij,ij->i', nrm(fn(q) + 1e-15), n1) < -.1).sum())
            if k > 3: r.setdefault('fold ' + l.name, {})[p] = r.get('fold ' + l.name, {}).get(p, 0) + k
        for a, c, m in S:
            qa, qc = Q[I[id(a)]][m], Q[I[id(c)]]; nc = vnormals(qc, c.M1.T); d, j = cKDTree(qc).query(qa, k=4); s = np.einsum('nkj,nkj->nk', qc[j] - qa[:, None], nc[j]); k = int(((s < -.0005).sum(1) >= 3).sum())
            if k > 2: r.setdefault(f'{a.name} through {c.name}', {})[p] = k
    if not quiet:
        for k, v in r.items(): print('   ', k, ' '.join(f'{p}:{n}' for p, n in v.items()))
    return r
if __name__ == '__main__':
    for cid in sys.argv[1].split(','):
        b = Body(cid)
        with contextlib.redirect_stdout(io.StringIO()): L = pc.FIGHTERS[cid](b)
        print(cid, flush=True)
        if '--raw' not in sys.argv: t=__import__('time').time(); settle(b, L); print('  settle', round(__import__('time').time()-t), 's')
        cover(L); print(cid); check(b, L)
