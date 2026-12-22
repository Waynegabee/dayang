"""python hull.py <ids>: the outside of a dressed person as one closed surface (blender_src/crowd/<id>_hull.npz), however many layers there are underneath. low.py thins it out in Blender."""
import sys, os, numpy as np, time
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from skimage import measure
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from cloud import *
H = .004
def lids(s):
    """closes sleeves, hems and trouser legs: straight lines from every open edge of a garment to whatever is nearest inside it"""
    out = []
    for i, q in enumerate(s.parts):
        if q['cls'] != CLOTH: continue
        key = np.round(q['P'] / 2e-4).astype(np.int64); _, w = np.unique(key, axis=0, return_inverse=True); w = w.reshape(-1); E = np.sort(np.concatenate([w[q['I'][:, [0, 1]]], w[q['I'][:, [1, 2]]], w[q['I'][:, [2, 0]]]]), axis=1); u, n = np.unique(E, axis=0, return_counts=True); b = np.unique(u[n == 1])
        if not len(b): continue
        first = np.zeros(w.max() + 1, int); first[w] = np.arange(len(w)); p, nn = q['P'][first[b]], q['N'][first[b]]; o = np.concatenate([r['P'][np.unique(r['I'])] for j, r in enumerate(s.parts) if j != i and r['cls'] in (SKIN, CLOTH) and r['kind'] != 'eye']); d, j = cKDTree(o).query(p, k=6)
        for a in range(6): z = o[j[:, a]] - p; ok = (d[:, a] > .004) & (d[:, a] < .075); t = np.linspace(0, 1, 28)[None, :, None]; out.append((p[ok][:, None] + z[ok][:, None] * t).reshape(-1, 3))
    return np.concatenate(out) if out else np.empty((0, 3))
@nb.njit(cache=True)
def openness(free):
    """in how many of 26 directions one sees out from every free cell"""
    X, Y, Z = free.shape; out = np.zeros(free.shape, np.uint8)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if dx == 0 and dy == 0 and dz == 0: continue
                see = np.zeros(free.shape, np.bool_)
                for i in range(X):
                    x = i if dx <= 0 else X - 1 - i # the neighbour towards the outside comes first
                    for j in range(Y):
                        y = j if dy <= 0 else Y - 1 - j
                        for k in range(Z):
                            z = k if dz <= 0 else Z - 1 - k
                            if free[x, y, z]:
                                a, b, c = x + dx, y + dy, z + dz
                                if a < 0 or b < 0 or c < 0 or a >= X or b >= Y or c >= Z or see[a, b, c]: see[x, y, z] = True; out[x, y, z] += 1
    return out
def run(pid):
    t0 = time.time(); s = Person(pid); c = s.cloud(); lo = c['p'].min(0) - 8 * H; n = np.ceil((c['p'].max(0) + 8 * H - lo) / H).astype(int)
    def put(p): g = np.zeros(n, bool); i = np.clip(np.round((p - lo) / H).astype(int), 0, n - 1); g[i[:, 0], i[:, 1], i[:, 2]] = True; return g
    dist = lambda g: ndi.distance_transform_edt(~g).astype(np.float32) * H
    def fill(g): l, _ = ndi.label(~g); return l != l[0, 0, 0]
    near = lambda p, r: dist(put(p)) < r
    core = fill(near(s.body(), .0105)); core = dist(~core) > .015 # the body itself, a little too thin
    hair = c['k'] == HAIR; solid = put(np.r_[c['p'][~hair], lids(s)]) | core
    if hair.any(): h = near(c['p'][hair], .009); solid |= dist(~fill(h)) > .0075
    R, B = .0055, .016; d = dist(solid); l, _ = ndi.label(d > B); solid = ~((d > R) & (dist(l == l[0, 0, 0]) < B)) # outside is what a ball of 16 mm reaches, and up to 16 mm further into folds: it does not get in through a sleeve
    solid = fill(fill(solid) | (openness(~solid) < 4)); f = dist(solid) - dist(~solid); f = ndi.gaussian_filter(f, .8) # < 0 inside; the surface lies R too far out
    V, F, _, _ = measure.marching_cubes(f, -R + H * .5); V = V * H + lo
    # largest piece only
    import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components
    G = sp.coo_matrix((np.ones(len(F) * 3), (F[:, [0, 1, 2]].ravel(), F[:, [1, 2, 0]].ravel())), shape=(len(V),) * 2); _, l = connected_components(G, directed=False); big = np.bincount(l).argmax(); ok = l[F[:, 0]] == big; F = F[ok]; u, F = np.unique(F, return_inverse=True); V = V[u]; F = F.reshape(-1, 3)
    def normals(V): n = np.zeros_like(V); f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); [np.add.at(n, F[:, k], f) for k in range(3)]; return unit(n)
    N = normals(V)
    if (N * (V - V.mean(0))).sum() < 0: F = F[:, ::-1]; N = -N
    # onto the real surface: along the normal to the mean of the points nearby
    d, i = cKDTree(c['p']).query(V, k=12, distance_upper_bound=.009, workers=-1); ok = i < len(c['p']); i = np.where(ok, i, 0); w = np.where(ok, np.exp(-(np.where(ok, d, 1) / .004) ** 2) * ((c['g'][i] * N[:, None]).sum(2) > -.2), 0); t = w.sum(1); m = (c['p'][i] * w[..., None]).sum(1) / np.maximum(t, 1e-9)[:, None]; h = np.where(t > .02, ((m - V) * N).sum(1), 0)
    A = sp.coo_matrix((np.ones(len(F) * 6), (np.r_[F[:, 0], F[:, 1], F[:, 2], F[:, 1], F[:, 2], F[:, 0]], np.r_[F[:, 1], F[:, 2], F[:, 0], F[:, 0], F[:, 1], F[:, 2]])), shape=(len(V),) * 2).tocsr(); A.data[:] = 1; A = sp.diags(1 / A.sum(1).A1) @ A
    for _ in range(3): h = .5 * h + .5 * (A @ h)
    V = V + N * h[:, None]
    for k in (.5, -.52, .5, -.52): V = V + k * (A @ V - V) # evens out the steps of the grid without shrinking
    np.savez(os.path.join(SRC, pid + '_hull.npz'), V=V.astype(np.float32), F=F.astype(np.int32), N=normals(V).astype(np.float32)); print(pid, len(c['p']), 'points', n, len(F), 'triangles', f'{V.max(0).round(2)} {time.time() - t0:.1f}s', flush=True)
if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    ids = sys.argv[1:] or [p['id'] for p in PEOPLE]
    if len(ids) == 1: run(ids[0])
    else:
        with ProcessPoolExecutor(5) as ex: list(ex.map(run, ids))
