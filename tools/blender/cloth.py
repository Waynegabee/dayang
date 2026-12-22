# Garment framework (system Python with numpy, scipy, numba, PIL). Garments are cut as flat pattern pieces from a shell around
# the body, sewn together, simulated against the body's distance field in a half-crouched guard pose, and taken back to the bind pose.
# Axes as in Blender: x left of the fighter, -y front, z up, metres.
import os, json, hashlib, numpy as np, numba as nb, scipy.sparse as sp, scipy.sparse.linalg as spl
from scipy.spatial import cKDTree, Delaunay
from scipy.sparse.csgraph import connected_components
from scipy.spatial.transform import Rotation as Rot, Slerp
from scipy.ndimage import gaussian_filter
from skimage.measure import marching_cubes
from skeleton import BONES, BI, PARENT, spread_twist, twist_bones
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(HERE + '/../..'); SRC = ROOT + '/blender_src'; TMP = SRC + '/cloth'
POSES = json.load(open(HERE + '/poses.json'))
ss = lambda a, b, t: (lambda q: q * q * (3 - 2 * q))(np.clip((t - a) / (b - a), 0, 1))
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)

# ---------------------------------------------------------------- mesh helpers
def edges_of(T): e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); return np.unique(e, axis=0)
def laplace(n, E):
    A = sp.coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (n, n)); A = (A + A.T).tocsr(); A.data[:] = 1; return sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
def vnormals(P, T):
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]; n = np.cross(b - a, c - a); N = np.zeros_like(P)
    for i in range(3): np.add.at(N, T[:, i], n)
    return nrm(N)
def midsub(T, *attr):
    """split every triangle in four; attr = per-vertex arrays → (T2, attrs2, edges)"""
    e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); E, inv = np.unique(e, axis=0, return_inverse=True); m = inv.reshape(3, -1).T + int(max(T.max() + 1, len(attr[0]) if attr else 0))
    T2 = np.stack([np.c_[T[:, 0], m[:, 0], m[:, 2]], np.c_[m[:, 0], T[:, 1], m[:, 1]], np.c_[m[:, 2], m[:, 1], T[:, 2]], np.c_[m[:, 0], m[:, 1], m[:, 2]]], 1).reshape(-1, 3)
    return T2, [np.concatenate([a, a[E].mean(1)]) for a in attr], E
@nb.njit(cache=True)
def locate(P, T, cand, Q):
    """triangle and barycentric coordinates of 2-d points among candidate triangles (closest when outside)"""
    n = len(Q); ti = np.zeros(n, np.int64); bc = np.zeros((n, 3))
    for i in range(n):
        best = -1e9
        for t in cand[i]:
            a = P[T[t, 0]]; b = P[T[t, 1]]; c = P[T[t, 2]]; d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if abs(d) < 1e-14: continue
            u = ((b[0] - Q[i, 0]) * (c[1] - Q[i, 1]) - (b[1] - Q[i, 1]) * (c[0] - Q[i, 0])) / d; v = ((c[0] - Q[i, 0]) * (a[1] - Q[i, 1]) - (c[1] - Q[i, 1]) * (a[0] - Q[i, 0])) / d; w = 1 - u - v; m = min(u, v, w)
            if m > best: best = m; ti[i] = t; bc[i, 0] = u; bc[i, 1] = v; bc[i, 2] = w
            if m >= 0: break
        for k in range(3): bc[i, k] = max(0., bc[i, k])
        bc[i] /= bc[i].sum()
    return ti, bc
def find2d(P, T, Q, k=24):
    if not len(Q): return np.zeros(0, int), np.zeros((0, 3))
    _, c = cKDTree(P[T].mean(1)).query(Q, k=min(k, len(T))); return locate(P, T, c.reshape(len(Q), -1), np.asarray(Q, float))

# ---------------------------------------------------------------- body
def fk(J, pose, amt=1.0, only=None):
    """skin matrices (bones × 3 × 4) of a stored game pose, blended from the bind pose by amt (a number or a function of the bone name)"""
    p = POSES[pose] if isinstance(pose, str) else pose; G = {}; out = np.zeros((len(BONES), 3, 4))
    for b in BONES:
        q = p['q'].get(b, [0, 0, 0, 1]); a = amt(b) if callable(amt) else amt; r = Rot.from_quat([q[0], -q[2], q[1], q[3]]); r = Rot.from_rotvec(r.as_rotvec() * a).as_matrix()
        if b == 'hips': h = np.array(p['hip']); t = J[b] + (np.array([h[0], -h[2], h[1]]) - J[b]) * (amt('hips') if callable(amt) else amt); G[b] = (r, t)
        else: R, t = G[PARENT[b]]; G[b] = (R @ r, R @ (J[b] - J[PARENT[b]]) + t)
        R, t = G[b]; out[BI[b], :, :3] = R; out[BI[b], :, 3] = t - R @ J[b]
    out = np.concatenate([out, twist_bones(out, J)]).view(Pose); out.J = J; return out
class Pose(np.ndarray):
    """skin matrices of the bones and of the 12 that hand out the twist of upper arms and thighs (skeleton.py); J = the joints they belong to"""
    def __array_finalize__(s, o): s.J = getattr(o, 'J', None)
FOLD = [99] # how many of the stored poses relax_weights looks at
TWIST = [True] # [False]: as before the twist bones, for a garment that was tuned without them
def mats(W, P, M): return np.einsum('nb,bij->nij', spread_twist(W, P, M.J), np.asarray(M)) if TWIST[0] else np.einsum('nb,bij->nij', W, np.asarray(M)[:len(BONES)]) # P in the bind pose
def skin(P, W, M): A = mats(W, P, M); return np.einsum('nij,nj->ni', A[:, :, :3], P) + A[:, :, 3]
def unskin(P, W, M, P0):
    """P0: about where the points are in the bind pose"""
    for _ in range(3): A = mats(W, P0, M); P0 = np.linalg.solve(A[:, :, :3], (P - A[:, :, 3])[..., None])[..., 0]
    return P0
LO = np.array([-.68, -.36, -.02]); HI = np.array([.68, .36, 1.68]); H = .006; DIM = np.ceil((HI - LO) / H).astype(int) + 1
def grid():
    return np.stack(np.meshgrid(*[LO[i] + H * np.arange(DIM[i]) for i in range(3)], indexing='ij'), -1).astype(np.float32)
@nb.njit(cache=True, fastmath=True)
def tri_sample(G, lo, h, p, g):
    """trilinear value, gradient into g"""
    x = (p[0] - lo[0]) / h; y = (p[1] - lo[1]) / h; z = (p[2] - lo[2]) / h; n0, n1, n2 = G.shape
    x = min(max(x, 0.), n0 - 1.001); y = min(max(y, 0.), n1 - 1.001); z = min(max(z, 0.), n2 - 1.001); i = int(x); j = int(y); k = int(z); x -= i; y -= j; z -= k
    a = G[i, j, k]; b = G[i + 1, j, k]; c = G[i, j + 1, k]; d = G[i + 1, j + 1, k]; e = G[i, j, k + 1]; f = G[i + 1, j, k + 1]; l = G[i, j + 1, k + 1]; m = G[i + 1, j + 1, k + 1]
    g[0] = ((b - a) * (1 - y) * (1 - z) + (d - c) * y * (1 - z) + (f - e) * (1 - y) * z + (m - l) * y * z) / h
    g[1] = ((c - a) * (1 - x) * (1 - z) + (d - b) * x * (1 - z) + (l - e) * (1 - x) * z + (m - f) * x * z) / h
    g[2] = ((e - a) * (1 - x) * (1 - y) + (f - b) * x * (1 - y) + (l - c) * (1 - x) * y + (m - d) * x * y) / h
    return a * (1 - x) * (1 - y) * (1 - z) + b * x * (1 - y) * (1 - z) + c * (1 - x) * y * (1 - z) + d * x * y * (1 - z) + e * (1 - x) * (1 - y) * z + f * x * (1 - y) * z + l * (1 - x) * y * z + m * x * y * z
@nb.njit(cache=True, fastmath=True)
def push_out(P, G, lo, h, d, it=3):
    P = P.copy(); g = np.zeros(3); v = np.zeros(len(P))
    for i in range(len(P)):
        for _ in range(it):
            s = tri_sample(G, lo, h, P[i], g); v[i] = s
            if s >= d[i]: break
            l = max(1e-6, (g[0] ** 2 + g[1] ** 2 + g[2] ** 2) ** .5)
            for k in range(3): P[i, k] += g[k] / l * (d[i] - s)
    return P, v
def sheet_field(P, T, border=None):
    """signed distance grid around a mesh (sign from normals); border: open-edge vertices, whose surroundings count as outside"""
    N = vnormals(P, T); bd = np.zeros(len(P)); T0 = T
    if border is not None: bd[border] = 1
    e = np.linalg.norm(P[T[:, 0]] - P[T[:, 1]], axis=1).mean(); A = [P, N, bd]
    while e > .006: T, A, _ = midsub(T, *A); e /= 2
    P, N, bd = A; N = nrm(N); X = grid().reshape(-1, 3); m = ((X > P.min(0) - .09) & (X < P.max(0) + .09)).all(1); D = np.full(len(X), .3, np.float32)
    dist, i = cKDTree(P).query(X[m], workers=-1); s = np.einsum('ij,ij->i', X[m] - P[i], N[i]); d = np.where(dist < .007, s, np.sign(s) * dist); d = np.where(bd[i] > .5, dist, d); D[m] = d
    return gaussian_filter(D.reshape(DIM), .6)
ARM = [i for i, n in enumerate(BONES) if n[:4] in ('uarm', 'farm', 'hand') or n[-2] in '123' and n[:3] in ('thb', 'idx', 'mid', 'rng', 'lit')]
class Body:
    def __init__(s, cid):
        s.id = cid; d = np.load(f'{TMP}/{cid}/body.npz'); s.v = d['v']; s.T = d['T']; s.W = d['W']; s.J = {b: d['J'][i] for i, b in enumerate(BONES)}; s.E = edges_of(s.T); s.key = hashlib.md5(s.v.tobytes()).hexdigest()[:8]; s._f = {}; s.puff = None; s.layers = []; global BODY; BODY = s
        T, A, _ = midsub(s.T, s.v, s.W); T, A, _ = midsub(T, *A); s.dv, s.dW = A; s.tree = cKDTree(s.dv)
    def field(s, pose=None, amt=1.0, puff=False):
        """distance grid of the (posed) body; puff: with the shoes, i.e. s.puff(v) metres added along the normals"""
        k = f'{pose}{amt if not callable(amt) else amt("key")}' + (f'p{s.puff(s.v).sum():.3f}' if puff and s.puff else '')
        if k in s._f: return s._f[k]
        f = f'{TMP}/{s.id}/sdf_{s.key}_{k}{"_t" if pose and s.id[:3] == "me_" else ""}.npy' # _t: posed with the twist bones (the eight keep their stored simulations)
        if not os.path.exists(f):
            v = s.v + vnormals(s.v, s.T) * s.puff(s.v)[:, None] if puff and s.puff else s.v; v = v if pose is None else skin(v, s.W, fk(s.J, pose, amt)); np.save(f, sheet_field(v, s.T).astype(np.float32))
        s._f[k] = np.load(f); return s._f[k]
    def weights(s, P, rule=None):
        """body weights at the nearest skin points; rule(W, P) → W moves weight between bones"""
        W = s.dW[s.tree.query(P, k=6, workers=-1)[1]].mean(1); return W if rule is None else rule(W, P)
def move(W, src, dst): W = W.copy(); W[:, BI[dst]] += W[:, BI[src]]; W[:, BI[src]] = 0; return W
def trouser_rule(W, P):
    """no feet or hands; every leg follows its own side"""
    W = W.copy(); k = [BI[b] for b in BONES if b[:4] in ('hand', 'farm', 'uarm') or b[-2] in '123' and b[:3] in ('thb', 'idx', 'mid', 'rng', 'lit')]; W[:, BI['hips']] += W[:, k].sum(1); W[:, k] = 0
    for s in 'LR':
        for b in ('foot', 'toe'): W = move(W, b + s, 'shin' + s)
    for a, b, g in (('L', 'R', 1), ('R', 'L', -1)):
        f = ss(-.02, .02, P[:, 0] * g)
        for n in ('thigh', 'shin'): t = W[:, BI[n + b]] * f; W[:, BI[n + a]] += t; W[:, BI[n + b]] -= t
        t = W[:, BI['thigh' + a]] * .65 * ss(.89, .985, P[:, 2]); W[:, BI['hips']] += t; W[:, BI['thigh' + a]] -= t # the waistband stays on the hips
    return W

# ---------------------------------------------------------------- shell and cutting
def cone(X, a, b, r0, r1):
    a, b = np.asarray(a, np.float32), np.asarray(b, np.float32); u = b - a; L = np.linalg.norm(u); u = u / L; q = X - a; t = np.clip(q @ u, 0, L); return np.linalg.norm(q - t[..., None] * u, axis=-1) - (r0 + (r1 - r0) * t / L)
def shell(F, body, taut=30, gap=.006, box=None):
    """iso-surface of a field grid, pulled taut over hollows without entering the body (+gap)"""
    lo = np.zeros(3, int); hi = DIM.copy()
    if box is not None: lo = np.maximum(0, np.floor((np.array(box[0]) - LO) / H).astype(int)); hi = np.minimum(DIM, np.ceil((np.array(box[1]) - LO) / H).astype(int))
    P, T, _, _ = marching_cubes(F[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]], 0); P = P * H + LO + lo * H; T = T.astype(int)
    n, l = connected_components(sp.coo_matrix((np.ones(len(T) * 2), (np.r_[T[:, 0], T[:, 1]], np.r_[T[:, 1], T[:, 2]])), (len(P),) * 2), False)
    if n > 1: k = np.bincount(l).argmax(); T = T[l[T[:, 0]] == k]; u, i = np.unique(T, return_inverse=True); P = P[u]; T = i.reshape(-1, 3)
    c = P[T]; 
    if np.einsum('ij,ij->i', np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]), c.mean(1) - [0, 0, 1]).sum() < 0: T = T[:, ::-1]
    L = laplace(len(P), edges_of(T)); D = body.field(puff=True); g = np.full(len(P), gap) if np.isscalar(gap) else gap(P)
    for i in range(taut): P = P + .6 * (L @ P - P); P, _ = push_out(P, D, LO, H, g)
    for i in range(6): P = P + .5 * (L @ P - P); P = P - .52 * (L @ P - P)
    return P, T
class Cutter:
    """cuts a triangle mesh along zero lines of functions; keeps track of which line every new edge lies on"""
    def __init__(s, P, T): s.P = P; s.T = T; s.names = []; s.kind = []; s.A = np.zeros((len(P), 0)); s.key = np.zeros((len(T), 0), int)
    def _cut(s, name, f, on, kind):
        P, T = s.P, s.T; a = np.asarray(f(P), float).copy(); E = edges_of(T); d = np.abs(a[E[:, 0]] - a[E[:, 1]]); m = np.zeros(len(P)); np.maximum.at(m, E[:, 0], d); np.maximum.at(m, E[:, 1], d); a[np.abs(a) < np.minimum(.1 * m, .0012)] = 0
        on = np.ones(len(T), bool) if on is None else on; e = np.sort(np.stack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], 1), 2); cr = (a[e[..., 0]] * a[e[..., 1]] < 0) & on[:, None]; n = len(P)
        U = np.unique(e[cr], axis=0); s.names.append(name); s.kind.append(kind); s.A = np.c_[s.A, a]
        if len(U):
            t = (a[U[:, 0]] / (a[U[:, 0]] - a[U[:, 1]]))[:, None]; s.P = np.r_[P, P[U[:, 0]] * (1 - t) + P[U[:, 1]] * t]; Z = s.A[U[:, 0]] * (1 - t) + s.A[U[:, 1]] * t; Z[(s.A[U[:, 0]] == 0) & (s.A[U[:, 1]] == 0)] = 0; Z[:, -1] = 0; s.A = np.r_[s.A, Z]
            h = U[:, 0] * n + U[:, 1]; k = e[..., 0] * n + e[..., 1]; j = np.searchsorted(h, k).clip(0, len(h) - 1); mid = np.where(h[j] == k, j + n, -1); c = (mid >= 0).sum(1); out = [T[c == 0]]; src = [np.where(c == 0)[0]]
            for q in range(3):
                i = np.where((c == 1) & (mid[:, q] >= 0))[0]; A, B, C, M = T[i, q], T[i, (q + 1) % 3], T[i, (q + 2) % 3], mid[i, q]; out += [np.c_[A, M, C], np.c_[M, B, C]]; src += [i, i]
                i = np.where((c == 2) & (mid[:, q] < 0))[0]; A, B, C, M, K = T[i, q], T[i, (q + 1) % 3], T[i, (q + 2) % 3], mid[i, (q + 1) % 3], mid[i, (q + 2) % 3]; out += [np.c_[C, K, M], np.c_[A, B, M], np.c_[A, M, K]]; src += [i, i, i]
            i = np.where(c == 3)[0]; A, B, C = T[i].T; X, Y, Z_ = mid[i].T; out += [np.c_[A, X, Z_], np.c_[X, B, Y], np.c_[Z_, Y, C], np.c_[X, Y, Z_]]; src += [i] * 4
            s.T = np.concatenate(out); src = np.concatenate(src); s.key = s.key[src]; on = on[src]
        return np.sign(np.where(np.abs(s.A[s.T, -1]) > 0, s.A[s.T, -1], 0).sum(1)).astype(int), on
    def trim(s, name, f, on=None):
        """keep the part where f > 0 (only looking at faces where on() holds)"""
        o = None if on is None else on(s.P[s.T].mean(1)); g, o = s._cut(name, f, o, 'hem'); k = (g > 0) | ~o; s.T = s.T[k]; s.key = np.c_[s.key[k], np.zeros(k.sum(), int)]
        n, l = connected_components(sp.coo_matrix((np.ones(len(s.T) * 2), (np.r_[s.T[:, 0], s.T[:, 1]], np.r_[s.T[:, 1], s.T[:, 2]])), (len(s.P),) * 2), False); c = np.bincount(l[s.T[:, 0]], minlength=n); k = l[s.T[:, 0]] == c.argmax(); s.T = s.T[k]; s.key = s.key[k]
    def seam(s, name, f, on=None):
        o = None if on is None else on(s.P[s.T].mean(1)); g, o = s._cut(name, f, o, 'seam'); s.key = np.c_[s.key, np.where(o, g, 0)]
    def finish(s, edge=.014, grain=None):
        """→ Mesh: pieces flattened, remeshed evenly in the flat, sewn along shared outlines. grain(c) → up direction per piece centre"""
        u, i = np.unique(s.T, return_inverse=True); P, T, A = s.P[u], i.reshape(-1, 3), s.A[u]; kk = np.unique(s.key, axis=0, return_inverse=True)[1].ravel()
        he = np.sort(np.stack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], 1), 2).reshape(-1, 2); fi = np.repeat(np.arange(len(T)), 3); U, inv, cnt = np.unique(he, axis=0, return_inverse=True, return_counts=True); inv = inv.ravel(); o = np.argsort(inv, kind='stable'); st = np.r_[0, np.cumsum(cnt)[:-1]]; f0 = fi[o[st]]; f1 = np.where(cnt > 1, fi[o[np.minimum(st + 1, len(o) - 1)]], -1)
        same = (f1 >= 0) & (kk[f0] == kk[f1]); np_, pid = connected_components(sp.coo_matrix((np.ones(same.sum()), (f0[same], f1[same])), (len(T),) * 2), False)
        ar = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1) / 2; el = np.linalg.norm(P[U[:, 0]] - P[U[:, 1]], axis=1)
        for _ in range(12): # slivers where seams meet go to the neighbour they share most edge with
            sm = np.where(np.bincount(pid, ar) < 6 * edge * edge)[0]
            if not len(sm): break
            for p_ in sm[:1]:
                m = (f1 >= 0) & ((pid[f0] == p_) != (pid[np.maximum(f1, 0)] == p_)); nb = np.where(pid[f0[m]] == p_, pid[f1[m]], pid[f0[m]])
                if not len(nb): break
                kk[pid == p_] = kk[np.where(pid == np.bincount(nb, el[m]).argmax())[0][0]]
            same = (f1 >= 0) & (kk[f0] == kk[f1]); np_, pid = connected_components(sp.coo_matrix((np.ones(same.sum()), (f0[same], f1[same])), (len(T),) * 2), False)
        ce = np.where((f1 < 0) | (pid[f0] != pid[np.maximum(f1, 0)]))[0]; nm = np.zeros(len(ce), int)
        for j, e in enumerate(ce):
            z = [k for k in range(len(s.names)) if A[U[e, 0], k] == 0 and A[U[e, 1], k] == 0 and ((s.kind[k] == 'hem') == (f1[e] < 0))]; nm[j] = z[-1] if z else -1
        adj = {}
        for j, e in enumerate(ce):
            for a, b in (U[e], U[e][::-1]): adj.setdefault(int(a), []).append((int(b), j))
        tag = lambda j: (nm[j], *sorted((pid[f0[ce[j]]], pid[f1[ce[j]]] if f1[ce[j]] >= 0 else -1)))
        junc = {a for a, l in adj.items() if len(l) != 2 or tag(l[0][1]) != tag(l[1][1])}; used = np.zeros(len(ce), bool); chains = []
        def walk(a, b, j):
            c = [a, b]; used[j] = True
            while c[-1] not in junc and c[-1] != c[0]:
                nx = [(q, k) for q, k in adj[c[-1]] if not used[k]]
                if not nx: break
                q, k = nx[0]; used[k] = True; c.append(q)
            return c
        for a in sorted(junc):
            for b, j in adj[a]:
                if not used[j]: chains.append((walk(a, b, j), j))
        for a in sorted(adj):
            for b, j in adj[a]:
                if not used[j]: chains.append((walk(a, b, j), j))
        V = []; gid = {}; seams = []; samp = {}
        def gv(o, p):
            if o not in gid: gid[o] = len(V); V.append(p)
            return gid[o]
        for c, j in chains:
            c = np.array(c); q = P[c].copy(); q0 = q.copy()
            for _ in range(4): q[1:-1] += .5 * ((q[:-2] + q[2:]) / 2 - q[1:-1])
            l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; n = max(1 if c[0] != c[-1] else 3, int(round(l[-1] / edge))); t = np.linspace(0, l[-1], n + 1); S = np.stack([np.interp(t, l, q[:, k]) for k in range(3)], 1)
            ids = [gv(int(c[0]), q0[0])] + [gv(('s', len(seams), k), S[k]) for k in range(1, n)] + [gv(int(c[-1]), q0[-1])]; pa, pb = pid[f0[ce[j]]], pid[f1[ce[j]]] if f1[ce[j]] >= 0 else -1
            seams.append(dict(name=s.names[nm[j]] if nm[j] >= 0 else '?', ids=np.array(ids), p=(int(pa), int(pb)), closed=bool(c[0] == c[-1])))
            for p_ in (pa, pb):
                if p_ >= 0: samp.setdefault(int(p_), []).append((c, l / l[-1], t / t[-1], ids))
        TT, UV, PI, info = [], [], [], []
        for p_ in range(np_):
            t = T[pid == p_]; u, i = np.unique(t, return_inverse=True); t = i.reshape(-1, 3); q = P[u]; ctr = q.mean(0); up = np.array([0, 0, 1.]) if grain is None else np.asarray(grain(ctr), float); f = flatten(q, t, up); loc = {int(a): b for b, a in enumerate(u)}
            bp, bi, seg = [], [], []
            for c, l, tt, ids in samp[p_]:
                w = f[[loc[int(x)] for x in c]]; B = np.stack([np.interp(tt, l, w[:, k]) for k in range(2)], 1)
                for k, g in enumerate(ids):
                    if g not in bi: bi.append(g); bp.append(B[k])
                seg += [(bi.index(ids[k]), bi.index(ids[k + 1])) for k in range(len(ids) - 1)]
            bp = np.array(bp); tri, pts = fill(bp, np.array(seg), edge, f'{s.names[0]}/{p_}'); ti, bc = find2d(f, t, pts[len(bp):]); X = np.einsum('nk,nkj->nj', bc, q[t[ti]]); m = np.array(bi + list(range(len(V), len(V) + len(X)))); V.extend(X)
            TT.append(m[tri]); UV.append(pts[tri]); PI.append(np.full(len(tri), p_)); info.append(dict(c=ctr, key=None, up=up))
        M = Mesh(np.array(V), np.concatenate(TT), np.concatenate(UV), np.concatenate(PI), seams, info)
        n0 = np.cross(M.P[M.T[:, 1]] - M.P[M.T[:, 0]], M.P[M.T[:, 2]] - M.P[M.T[:, 0]]); w = vnormals(P, T)[cKDTree(P).query(M.P[M.T].mean(1))[1]]; b = np.einsum('ij,ij->i', n0, w) < 0
        if b.mean() > .01: print('  flipped tris', b.mean().round(3))
        return M
def cotw(P, T):
    c = []
    for k in range(3): a = P[T[:, k]]; u = P[T[:, (k + 1) % 3]] - a; v = P[T[:, (k + 2) % 3]] - a; c.append(np.einsum('ij,ij->i', u, v) / np.maximum(np.linalg.norm(np.cross(u, v), axis=1), 1e-12))
    return np.clip(np.stack(c, 1) * .5, .02, 5)
def flatten(P, T, up, it=12):
    """LSCM start, then as-rigid-as-possible; +v follows the up direction, u keeps the surface facing the viewer"""
    n = len(P); a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]; x1 = np.linalg.norm(b - a, axis=1); e1 = (b - a) / x1[:, None]; N = nrm(np.cross(b - a, c - a)); e2 = np.cross(N, e1); x2 = np.einsum('ij,ij->i', c - a, e1); y2 = np.einsum('ij,ij->i', c - a, e2)
    L2 = np.stack([np.zeros((len(T), 2)), np.c_[x1, 0 * x1], np.c_[x2, y2]], 1); ar = np.sqrt(np.maximum(x1 * y2, 1e-12)); W = [((L2[:, (k + 2) % 3] - L2[:, (k + 1) % 3]) / ar[:, None]) for k in range(3)]; r = np.arange(len(T)); I, Jj, S = [], [], []
    for k in range(3): wr, wi = W[k][:, 0], W[k][:, 1]; I += [r, r, r + len(T), r + len(T)]; Jj += [T[:, k], T[:, k] + n, T[:, k], T[:, k] + n]; S += [wr, -wi, wi, wr]
    A = sp.coo_matrix((np.concatenate(S), (np.concatenate(I), np.concatenate(Jj))), (2 * len(T), 2 * n)).tocsr(); p0 = int((P @ up).argmin()); p1 = int((P @ up).argmax()); h = np.linalg.norm(P[p1] - P[p0]); fix = np.array([p0, p1, p0 + n, p1 + n]); val = np.array([0, 0, 0, h]); fr = np.setdiff1d(np.arange(2 * n), fix); B = A[:, fr]; x = np.zeros(2 * n); x[fix] = val; x[fr] = spl.spsolve((B.T @ B).tocsc(), -(B.T @ (A[:, fix] @ val))); U = np.c_[x[:n], x[n:]]
    w = cotw(P, T); I = np.concatenate([T[:, (k + 1) % 3] for k in range(3)] + [T[:, (k + 2) % 3] for k in range(3)]); K = np.concatenate([T[:, (k + 2) % 3] for k in range(3)] + [T[:, (k + 1) % 3] for k in range(3)]); ww = np.tile(w.T.ravel(), 2); Lm = sp.coo_matrix((-ww, (I, K)), (n, n)).tocsr(); Lm = Lm + sp.diags(-np.asarray(Lm.sum(1)).ravel()) + sp.coo_matrix(([1e-6], ([0], [0])), (n, n)); lu = spl.splu(Lm.tocsc())
    for _ in range(it):
        Sg = np.zeros((len(T), 2, 2))
        for k in range(3): i, j = (k + 1) % 3, (k + 2) % 3; Sg += w[:, k, None, None] * np.einsum('ni,nj->nij', U[T[:, i]] - U[T[:, j]], L2[:, i] - L2[:, j])
        q = np.c_[Sg[:, 0, 0] + Sg[:, 1, 1], Sg[:, 1, 0] - Sg[:, 0, 1]]; q = nrm(q); R = np.stack([np.stack([q[:, 0], -q[:, 1]], 1), np.stack([q[:, 1], q[:, 0]], 1)], 1); b = np.zeros((n, 2))
        for k in range(3): i, j = (k + 1) % 3, (k + 2) % 3; d = w[:, k, None] * np.einsum('nij,nj->ni', R, L2[:, i] - L2[:, j]); np.add.at(b, T[:, i], d); np.add.at(b, T[:, j], -d)
        U = lu.solve(b)
    h = P @ up; h = h - h.mean(); G = np.linalg.lstsq(np.c_[U - U.mean(0), np.ones(n)], h, rcond=None)[0][:2]; G /= np.linalg.norm(G); U = (U - U.mean(0)) @ np.array([[G[1], G[0]], [-G[0], G[1]]]); return U
@nb.njit(cache=True)
def inside(poly, Q):
    r = np.zeros(len(Q), np.bool_); n = len(poly)
    for i in range(len(Q)):
        x, y = Q[i]; c = False; j = n - 1
        for k in range(n):
            if (poly[k, 1] > y) != (poly[j, 1] > y) and x < (poly[j, 0] - poly[k, 0]) * (y - poly[k, 1]) / (poly[j, 1] - poly[k, 1]) + poly[k, 0]: c = not c
            j = k
        r[i] = c
    return r
def loop_of(seg):
    nx = {}
    for a, b in seg: nx.setdefault(a, []).append(b); nx.setdefault(b, []).append(a)
    l = [seg[0][0], seg[0][1]]
    while True:
        q = [b for b in nx[l[-1]] if b != l[-2]]
        if not q or q[0] == l[0]: return np.array(l)
        l.append(q[0])
def fill(bp, seg, e, tag='', depth=0, G0=None):
    """even triangles inside a closed outline"""
    lp = loop_of(seg); poly = bp[lp]
    if len(lp) != len(bp): print('  outline is not one loop', tag, len(lp), len(bp))
    lo, hi = bp.min(0), bp.max(0); dy = e * .866; y = np.arange(lo[1] + dy / 2, hi[1], dy); G = np.concatenate([np.c_[np.arange(lo[0] + (e / 2 if i % 2 else 0), hi[0], e), np.full(len(np.arange(lo[0] + (e / 2 if i % 2 else 0), hi[0], e)), v)] for i, v in enumerate(y)])
    s = bp[seg]; dn = (s[:, 0, None] + (s[:, 1] - s[:, 0])[:, None] * np.linspace(0, 1, 6)[None, :, None]).reshape(-1, 2); G = G[inside(poly, G)]; G = G[cKDTree(dn).query(G)[0] > .62 * e] if len(G) else G; G = G if G0 is None else G0; pts = np.r_[bp, G]; n = len(bp)
    for r in range(5):
        t = Delaunay(pts).simplices; c = pts[t].mean(1); t = t[inside(poly, c)]
        if r < 4 and len(G): L = laplace(len(pts), edges_of(t)); q = pts + .7 * (L @ pts - pts); d = cKDTree(dn).query(q[n:])[0] > .5 * e; pts[n:][d] = q[n:][d]
    a, b, c = pts[t[:, 0]], pts[t[:, 1]], pts[t[:, 2]]; A = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]); t[A < 0] = t[A < 0][:, ::-1]; t = t[np.abs(A) > 1e-8]
    have = {tuple(x) for x in edges_of(t)}; mis = [x for x in seg if tuple(sorted(x)) not in have]
    if mis and depth < 4 and len(pts) > n: # thin out inner points that push through the outline
        d = np.min([np.linalg.norm(pts[n:] - bp[list(x)].mean(0), axis=1) for x in mis], 0); return fill(bp, seg, e, tag, depth + 1, pts[n:][d > .75 * e])
    if mis: print('  missing outline edges', tag, len(mis), 'of', len(seg))
    return t, pts

class Mesh:
    """sewn garment: P vertices, T triangles, uv flat pattern coordinates per corner (metres), pid piece per triangle, seams outline runs"""
    def __init__(s, P, T, uv, pid, seams, info): s.P = P; s.T = T; s.uv = uv; s.pid = pid; s.seams = seams; s.info = info; s.P0 = P.copy()
    def sub(s):
        T2, (P2, Q2), E = midsub(s.T, s.P, s.P0); n = len(s.P); k = {(int(a), int(b)): n + i for i, (a, b) in enumerate(E)}; u = s.uv; m = [(u[:, 0] + u[:, 1]) / 2, (u[:, 1] + u[:, 2]) / 2, (u[:, 2] + u[:, 0]) / 2]
        uv = np.stack([np.stack([u[:, 0], m[0], m[2]], 1), np.stack([m[0], u[:, 1], m[1]], 1), np.stack([m[2], m[1], u[:, 2]], 1), np.stack([m[0], m[1], m[2]], 1)], 1).reshape(-1, 3, 2); se = []
        for q in s.seams:
            i = q['ids']; o = np.empty(2 * len(i) - 1, int); o[::2] = i; o[1::2] = [k.get((min(a, b), max(a, b)), a) for a, b in zip(i[:-1], i[1:])]; se.append({**q, 'ids': o})
        M = Mesh(P2, T2, uv, np.repeat(s.pid, 4), se, s.info); M.P0 = Q2; return M
    def join(s, o):
        n, k = len(s.P), len(s.info); M = Mesh(np.r_[s.P, o.P], np.r_[s.T, o.T + n], np.r_[s.uv, o.uv], np.r_[s.pid, o.pid + k], s.seams + [{**q, 'ids': q['ids'] + n, 'p': tuple(x + k if x >= 0 else -1 for x in q['p'])} for q in o.seams], s.info + o.info); M.P0 = np.r_[s.P0, o.P0]; return M
    def seam(s, *names): return np.unique(np.concatenate([q['ids'] for q in s.seams if q['name'] in names] or [np.zeros(0, int)]))
    def border(s): return np.unique(np.concatenate([q['ids'] for q in s.seams if q['p'][1] < 0] or [np.zeros(0, int)]))
def sheet(P, name=('bottom', 'right', 'top', 'left'), closed=False, out=None):
    """grid of points (rows bottom→top, columns along u) → Mesh of one piece; closed joins last column to the first; out(p) → outward direction for open sheets"""
    P = np.asarray(P, float); r, c = P.shape[:2]; Q = np.concatenate([P, P[:, :1]], 1) if closed else P
    u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=1), axis=2).mean(0))]; v = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=2).mean(1))]; cc = Q.shape[1]; w = 1.0
    I = np.arange(r * c).reshape(r, c); I = np.concatenate([I, I[:, :1]], 1) if closed else I; UV = np.stack(np.meshgrid(u, v), -1); T, X = [], []
    for i in range(r - 1):
        for j in range(cc - 1):
            q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            for t in (((0, 1, 2), (0, 2, 3)) if (i + j) % 2 else ((0, 1, 3), (1, 2, 3))): T.append([I[q[k]] for k in t]); X.append([UV[q[k]] for k in t])
    T = np.array(T); X = np.array(X); n = np.cross(P.reshape(-1, 3)[T[:, 1]] - P.reshape(-1, 3)[T[:, 0]], P.reshape(-1, 3)[T[:, 2]] - P.reshape(-1, 3)[T[:, 0]]); q = P.reshape(-1, 3)[T].mean(1); o = q - (np.repeat(P.mean(1)[:-1], 2 * (cc - 1), 0) if closed else 0) if out is None else out(q)
    if np.einsum('ij,ij->i', n, o).sum() < 0: X[..., 0] = X[..., 0].max() - X[..., 0]; T = T[:, ::-1]; X = X[:, ::-1] # keep the lettering side outwards
    se = [dict(name=name[0], ids=I[0], p=(0, -1), closed=closed), dict(name=name[2], ids=I[-1], p=(0, -1), closed=closed)] + ([] if closed else [dict(name=name[1], ids=I[:, -1], p=(0, -1), closed=False), dict(name=name[3], ids=I[:, 0], p=(0, -1), closed=False)])
    return Mesh(P.reshape(-1, 3), np.array(T), np.array(X), np.zeros(len(T), int), se, [dict(c=P.reshape(-1, 3).mean(0), up=np.array([0, 0, 1.]))])

# ---------------------------------------------------------------- simulation
@nb.njit(cache=True, fastmath=True)
def _sim(x, w, E, L, ka, B, BL, kb, G, lo, h, thick, fr, pin, pk, pt, grav, dt, steps, damp, selfr, S, SL, ks):
    n = len(x); v = np.zeros_like(x); g = np.zeros(3); ia = 1 / (dt * dt); cell = selfr * 1.05 if selfr > 0 else 1.; NH = 1 << 17
    for it in range(steps):
        p = x.copy()
        for i in range(n):
            if w[i] > 0:
                v[i, 2] -= grav * dt
                for k in range(3): v[i, k] *= damp; x[i, k] += v[i, k] * dt
        for q in range(3):
            I, R, C = (E, L, ka) if q == 0 else (B, BL, kb) if q == 1 else (S, SL, ks)
            for j in range(len(I)):
                a, b = I[j, 0], I[j, 1]; ws = w[a] + w[b]
                if ws == 0: continue
                d0 = x[a, 0] - x[b, 0]; d1 = x[a, 1] - x[b, 1]; d2 = x[a, 2] - x[b, 2]; l = (d0 * d0 + d1 * d1 + d2 * d2) ** .5 + 1e-12; c = l - R[j]
                if q == 1 and c > 0: continue
                s = -c / (ws + C[j] * ia) / l; x[a, 0] += s * w[a] * d0; x[a, 1] += s * w[a] * d1; x[a, 2] += s * w[a] * d2; x[b, 0] -= s * w[b] * d0; x[b, 1] -= s * w[b] * d1; x[b, 2] -= s * w[b] * d2
        for j in range(len(pin)):
            i = pin[j]
            for k in range(3): x[i, k] += pk[j] * (pt[j, k] - x[i, k])
        if selfr > 0 and it % 3 == 0:
            head = np.full(NH, -1, np.int64); nxt = np.full(n, -1, np.int64); H_ = np.zeros((n, 3), np.int64)
            for i in range(n):
                for k in range(3): H_[i, k] = int(np.floor(x[i, k] / cell))
                a = ((H_[i, 0] * 73856093) ^ (H_[i, 1] * 19349663) ^ (H_[i, 2] * 83492791)) & (NH - 1); nxt[i] = head[a]; head[a] = i
            for i in range(n):
                for dx in range(-1, 2):
                    for dy in range(-1, 2):
                        for dz in range(-1, 2):
                            a = (((H_[i, 0] + dx) * 73856093) ^ ((H_[i, 1] + dy) * 19349663) ^ ((H_[i, 2] + dz) * 83492791)) & (NH - 1); j = head[a]
                            while j >= 0:
                                if j > i:
                                    d0 = x[i, 0] - x[j, 0]; d1 = x[i, 1] - x[j, 1]; d2 = x[i, 2] - x[j, 2]; l2 = d0 * d0 + d1 * d1 + d2 * d2
                                    if 1e-14 < l2 < selfr * selfr and w[i] + w[j] > 0:
                                        l = l2 ** .5; s = .5 * (selfr - l) / l * .5
                                        x[i, 0] += s * d0; x[i, 1] += s * d1; x[i, 2] += s * d2; x[j, 0] -= s * d0; x[j, 1] -= s * d1; x[j, 2] -= s * d2
                                j = nxt[j]
        for i in range(n):
            if w[i] == 0: continue
            s = tri_sample(G, lo, h, x[i], g); t = thick[i]
            if s < t:
                l = (g[0] ** 2 + g[1] ** 2 + g[2] ** 2) ** .5 + 1e-9; dep = min(t - s, .01); m0 = g[0] / l; m1 = g[1] / l; m2 = g[2] / l; x[i, 0] += m0 * dep; x[i, 1] += m1 * dep; x[i, 2] += m2 * dep
                d0 = x[i, 0] - p[i, 0]; d1 = x[i, 1] - p[i, 1]; d2 = x[i, 2] - p[i, 2]; dn = d0 * m0 + d1 * m1 + d2 * m2; d0 -= dn * m0; d1 -= dn * m1; d2 -= dn * m2; tl = (d0 * d0 + d1 * d1 + d2 * d2) ** .5 + 1e-12; f = min(1., fr * (dep + 2e-6) / tl); x[i, 0] -= f * d0; x[i, 1] -= f * d1; x[i, 2] -= f * d2
        for i in range(n):
            q2 = 0.
            for k in range(3): v[i, k] = (x[i, k] - p[i, k]) / dt; q2 += v[i, k] ** 2
            if q2 > 9.: 
                for k in range(3): v[i, k] *= 3. / q2 ** .5
    return x
def rest_lengths(M, ease=(1.0, 1.0)):
    """edge lengths from the flat pattern; ease = extra cloth along (u, v), numbers or a function(P0 of edge mid, uv dir) → factor"""
    T = M.T; e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); u = np.concatenate([M.uv[:, 1] - M.uv[:, 0], M.uv[:, 2] - M.uv[:, 1], M.uv[:, 0] - M.uv[:, 2]]); mid = M.P0[e].mean(1)
    if callable(ease): eu, ev = ease(mid)
    else: eu, ev = ease
    l = np.hypot(u[:, 0] * eu, u[:, 1] * ev); s = np.sort(e, 1); E, inv = np.unique(s, axis=0, return_inverse=True); inv = inv.ravel(); c = np.bincount(inv); return E, np.bincount(inv, l) / c
def bends(T, E, L):
    n = int(T.max()) + 1; k = lambda a, b: np.searchsorted(E[:, 0] * n + E[:, 1], np.minimum(a, b) * n + np.maximum(a, b)); he = np.concatenate([np.c_[T[:, i], T[:, (i + 1) % 3], T[:, (i + 2) % 3]] for i in range(3)]); id_ = k(he[:, 0], he[:, 1]); o = np.argsort(id_, kind='stable'); id_, he = id_[o], he[o]; j = np.where(id_[1:] == id_[:-1])[0]; a, b, c, d = he[j, 0], he[j, 1], he[j, 2], he[j + 1, 2]
    l0 = L[id_[j]]; f = lambda p: (lambda la, lb: (lambda x: (x, np.sqrt(np.maximum(la * la - x * x, 0))))((la * la - lb * lb + l0 * l0) / (2 * l0)))(L[k(a, p)], L[k(b, p)]); x1, y1 = f(c); x2, y2 = f(d); return np.c_[c, d], np.hypot(x1 - x2, y1 + y2)
def simulate(M, W, body, *a, flat=True, fit=True, **k):
    """cached _simulate: the same garment and settings are only run once"""
    h = hashlib.md5(); [h.update(np.ascontiguousarray(np.round(x, 6)).tobytes()) for x in (M.P, M.T, M.uv, W)]
    def feed(x):
        if isinstance(x, np.ndarray): h.update(np.ascontiguousarray(x).tobytes())
        elif isinstance(x, (tuple, list)): [feed(y) for y in x]
        elif isinstance(x, dict): [(h.update(q.encode()), feed(y)) for q, y in sorted(x.items())]
        elif callable(x): g = np.random.default_rng(1).uniform([-.6, -.3, 0], [.6, .3, 1.6], (4000, 3)); feed(x(g))
        else: h.update(repr(x).encode())
    feed(a); feed(k); h.update(body.key.encode()); h.update(repr(body.puff(body.v).sum() if body.puff else 0).encode()); f = f'{TMP}/{body.id}/sim_{h.hexdigest()[:12]}.npz'
    if not os.path.exists(f): x, b = _simulate(M, W, body, *a, **k); np.savez(f, x=x, b=b)
    d = np.load(f); th = np.broadcast_to(np.asarray(k.get('thick', .003), float), (len(M.P),)); y = unfold(M, d['b']) if flat else d['b']
    y = posefit(M, y, W, body, np.minimum(th * .8, .005)) if fit else y; return d['x'], y
FIT = ('guard', 'round', 'cross', 'power', 'block', 'knee', 'duck')
def unfold(M, y, rounds=10):
    """cloth that ended up inside out (folded over itself) is led back to the smoothed shape"""
    L = laplace(len(y), edges_of(M.T)); fn = lambda P: nrm(np.cross(P[M.T[:, 1]] - P[M.T[:, 0]], P[M.T[:, 2]] - P[M.T[:, 0]]) + 1e-15); n0 = nrm(vnormals(M.P, M.T)[M.T].sum(1)); y = y.copy(); c = []
    for _ in range(rounds):
        bad = np.einsum('ij,ij->i', fn(y), n0) < .05; c.append(int(bad.sum()))
        if not bad.any(): break
        m = np.zeros(len(y)); m[M.T[bad]] = 1
        for _ in range(3): m = np.maximum(m, .85 * (L @ m) * 1.3).clip(0, 1)
        d = y - M.P
        for _ in range(12): d = d + .7 * m[:, None] * (L @ d - d)
        y = M.P + d
    print('  unfold', c[0], '->', c[-1]); return y
def posefit(M, y, W, body, th, rounds=2, most=.05, poses=None, quiet=False):
    """push the finished cloth out of the body, and out of the large layers below it, in the main fighting poses. Signed distance to the nearest posed skin point, only against skin that is also near in the bind pose (arms resting on the chest do not count); the correction fades over the neighbours and is stored in the bind pose."""
    L = laplace(len(y), edges_of(M.T)); D = np.zeros_like(y); cnt = []; lim = (1 - .75 * ss(.86, .93, M.P0[:, 2]) * ss(1.08, 1.02, M.P0[:, 2]))[:, None] * (1 - .5 * (W[:, ARM].sum(1) > .5))[:, None]; bn = vnormals(body.v, body.T)
    T, A, _ = midsub(body.T, body.v, body.W, bn); bv, bW, bn = A; keep = np.unique(cKDTree(y).query(bv, distance_upper_bound=.12)[0] < .12, return_index=False) if 0 else cKDTree(y).query(bv)[0] < .12; src = [(bv[keep], bW[keep], bn[keep], th)] + [(l.P1, l.W1, vnormals(l.P1, l.M1.T), np.full(len(y), .0025)) for l in body.layers]
    edge = {id(l.P1): l.edge for l in body.layers if getattr(l, 'edge', None) is not None} # beyond the edge of a short layer there is nothing to stay outside of
    for rd in range(rounds):
        for p in poses or FIT:
            MM = fk(body.J, p, 1.); A = mats(W, y + D, MM); q = np.einsum('nij,nj->ni', A[:, :, :3], y + D) + A[:, :, 3]; q0 = q.copy()
            for v, w, n, t in src:
                R = mats(w, v, MM); pv = np.einsum('nij,nj->ni', R[:, :, :3], v) + R[:, :, 3]; pn = nrm(np.einsum('nij,nj->ni', R[:, :, :3], n)); dd, k = cKDTree(pv).query(q, k=4, workers=-1); s = np.einsum('nkj,nkj->nk', q[:, None] - pv[k], pn[k]); near = (np.linalg.norm(v[k] - y[:, None], axis=2) < .13) & (dd < .06); near &= np.einsum('nkj,nkj->nk', y[:, None] - v[k], n[k]) > -.012; near &= True if n is bn or edge.get(id(v)) is None else ~edge[id(v)][k]; s = np.where(near, s, 9.); ww = near / (dd + .002) ** 2; ok = (near.any(1)) & (th > 0); sm = (np.where(near, s, 0) * ww).sum(1) / np.maximum(ww.sum(1), 1e-9); nn = nrm((pn[k] * ww[..., None]).sum(1) + 1e-12); q = q + nn * np.where(ok, np.maximum(t - sm, 0), 0)[:, None]
            d = np.linalg.solve(A[:, :, :3], (q - q0)[..., None])[..., 0]; l = np.linalg.norm(d, axis=1, keepdims=True); cap = (.03 if p in ('guard', 'cross', 'block', 'power') else .018 if p == 'duck' else .010) * lim; d = d * np.minimum(1, cap / np.maximum(l, 1e-9)); cnt.append(int((l > .002).sum())); e = d.copy()
            for _ in range(5): e = np.where(l > 1e-5, d, .8 * (L @ e))
            D += e
        l = np.linalg.norm(D, axis=1, keepdims=True); D *= np.minimum(1, most / np.maximum(l, 1e-9))
    for _ in range(2): D = .5 * D + .5 * (L @ D)
    if not quiet: print('  posefit', cnt, f'mean {np.linalg.norm(D, axis=1).mean() * 1000:.1f} mm')
    return y + D
def _simulate(M, W, body, pose='guard', amt=.6, coll=None, ease=(1.02, 1.02), stretch=2e-8, bend=2e-5, stiff=None, thick=.003, fr=.5, pins=None, frames=110, sub=20, grav=1.6, damp=.997, selfr=.0045, short=None, seed=0, relax=20, struts=None, bindfix=True):
    """M dense garment in bind pose, W its weights; coll: distance grid in the posed space (default the body). pins: (ids, strength) hold to the posed shell. short: (ids of runs, factor) elastic edges → positions in bind pose"""
    MM = fk(body.J, pose, amt) if pose else fk(body.J, 'guard', 0.); G = body.field(pose, amt, True) if coll is None else coll; x = skin(M.P, W, MM); E, L = rest_lengths(M, ease)
    if short is not None:
        for ids, k in short: z = np.zeros(len(M.P), bool); z[ids] = True; f = z[E].all(1); L[f] *= k
    B, BL = bends(M.T, E, L); r = np.random.default_rng(seed); o = r.permutation(len(E)); E, L = E[o], L[o]; o = r.permutation(len(B)); B, BL = B[o], BL[o]
    a = np.zeros(len(M.P)); np.add.at(a, M.T.ravel(), np.repeat(np.linalg.norm(np.cross(M.P[M.T[:, 1]] - M.P[M.T[:, 0]], M.P[M.T[:, 2]] - M.P[M.T[:, 0]]), axis=1) / 6, 3)); w = np.median(a) / np.maximum(a, .1 * np.median(a))
    if struts is not None: B = np.r_[B, struts[0]]; BL = np.r_[BL, struts[1]]
    sb = np.ones(len(M.P)) if stiff is None else stiff; kb = bend / np.maximum(sb[B].mean(1), 1e-3); kb = kb if struts is None else np.where(np.arange(len(BL)) >= len(BL) - len(struts[1]), 1e-7, kb); x = x + r.normal(0, 2e-4, x.shape)
    if relax: # the skinned shell is pinched at bent joints: let it breathe before the cloth starts
        lp = laplace(len(x), edges_of(M.T)); hold = np.ones(len(x)); hold[M.border()] = 0
        for _ in range(relax): x = x + (.5 * hold)[:, None] * (lp @ x - x); x, _ = push_out(x, G.astype(np.float64), LO, H, np.full(len(x), .003), 1)
    pi, pk = (np.zeros(0, int), np.zeros(0)) if pins is None else (np.asarray(pins[0]), np.broadcast_to(np.asarray(pins[1], float), (len(pins[0]),)).copy()); th = np.broadcast_to(np.asarray(thick, float), (len(x),)).copy()
    x0 = x.copy(); x = _sim(x.copy(), w, E, L, np.full(len(E), stretch), B, BL, kb, G.astype(np.float64), LO, H, th, fr, pi, pk, x0[pi], grav, 1 / 60 / sub, frames * sub, damp, selfr, np.zeros((0, 2), int), np.zeros(0), np.zeros(0))
    x, _ = push_out(x, G.astype(np.float64), LO, H, th * .9); y = unskin(x, W, MM, M.P)
    if bindfix: y = np.where((th > 0)[:, None], push_out(y, body.field(puff=True).astype(np.float64), LO, H, th * .8)[0], y)
    return x, y
def garment_weights(M, body, rule=None, it=20):
    W = body.weights(M.P0, rule); L = laplace(len(M.P), edges_of(M.T))
    for _ in range(it): W = .5 * W + .5 * (L @ W)
    if not np.isfinite(W).all() or W.sum(1).min() < .5: print('  bad weights', (~np.isfinite(W)).any(1).sum(), M.P0[W.sum(1) < .5][:4])
    q = np.sort(W, 1)[:, -4][:, None]; W = np.where(W < q, 0, W); W[W < .008] = 0; return W / W.sum(1, keepdims=True)

# ---------------------------------------------------------------- layers: finished cloth → light mesh + dense surface
class Layer:
    """one garment part. M light mesh, P1/W1 positions and weights of M.sub() in bind pose; t thickness, hem width of the turned-in edge, paint(ctx) fills colour/roughness/height"""
    def __init__(s, name, M, P1, W1, paint, t=.003, hem=.014, dens=1.0, soft=1, hide=True):
        s.name = name; s.M = M; s.M1 = M.sub(); s.P1 = np.asarray(P1, float); s.W1 = W1; s.paint = paint; s.t = t; s.hem = hem; s.dens = dens; s.hide = hide; s.reach = .05; s.margin = .04; s.above = -9.; s.n0 = len(M.P); L = s._lap(s.M1); P = s.P1
        for _ in range(soft): P = P + .5 * (L @ P - P)
        s.P1 = P; s.M1.P = P; M2 = s.M1.sub(); L = s._lap(M2); P = M2.P
        for _ in range(3): P = P + .5 * (L @ P - P)
        s.M2 = M2; M2.P = P; s.N2 = vnormals(P, M2.T); s.P = P[:s.n0]; q = P.copy(); L = laplace(len(P), edges_of(M2.T))
        for _ in range(10): q = q + .5 * (L @ q - q)
        s.cav = np.einsum('ij,ij->i', P - q, s.N2); s.keep = np.ones(len(M.T), bool); n = vnormals(s.P, M.T); lo = laplace(len(s.P), edges_of(M.T)); s.N = nrm(.75 * n + .25 * (lo @ n))
        if s.n0 > 1000: BODY.layers.append(s)
    @staticmethod
    def _lap(M):
        E = edges_of(M.T); b = np.zeros(len(M.P), bool); b[M.border()] = True; bE = np.unique(np.sort(np.concatenate([np.stack([q['ids'][:-1], q['ids'][1:]], 1) for q in M.seams if q['p'][1] < 0] or [np.zeros((0, 2), int)]), 1), axis=0)
        A = sp.coo_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (len(M.P),) * 2).tocsr(); A = sp.diags((~b).astype(float)) @ A
        if len(bE): A = A + sp.coo_matrix((np.ones(2 * len(bE)), (np.r_[bE[:, 0], bE[:, 1]], np.r_[bE[:, 1], bE[:, 0]])), (len(M.P),) * 2).tocsr()
        return sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    def at(s, p, piece=None):
        """pattern position of the shell point nearest to p (bind pose, before simulation) → (piece, uv)"""
        c = s.M.P0[s.M.T].mean(1); d = np.linalg.norm(c - np.asarray(p, float), axis=1)
        if piece is not None: d[s.M.pid != piece] = 9
        k = np.argsort(d)[:8]; T = s.M.T[k]; w = 1 / (np.linalg.norm(s.M.P0[T] - p, axis=2) + 1e-4) ** 2; w[s.M.pid[k] != s.M.pid[k[0]]] = 0; w = w / w.sum(); return int(s.M.pid[k[0]]), (s.M.uv[k] * w[..., None]).sum((0, 1))
    def surf(s, piece, Q):
        """3-d point, normal and weights on the finished dense surface at pattern points"""
        m = s.M2; k = np.where(m.pid == piece)[0]; uv = m.uv[k]; _, c = cKDTree(uv.mean(1)).query(Q, k=16); tri = np.arange(len(k) * 3).reshape(-1, 3); ti, bc = locate(uv.reshape(-1, 2), tri, c, np.asarray(Q, float)); T = m.T[k[ti]]; P = np.einsum('nk,nkj->nj', bc, m.P[T]); N = nrm(np.einsum('nk,nkj->nj', bc, s.N2[T])); W = s.W1[cKDTree(s.P1).query(P)[1]]; return P, N, W
def poly_shape(pts, e, r=0):
    """outline through corner points, corners rounded by r, sampled about every e"""
    pts = np.asarray(pts, float); n = len(pts); o = []
    for i in range(n):
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]; q = min(r, .45 * np.linalg.norm(a - b), .45 * np.linalg.norm(c - b)); u = b + nrm(a - b) * q; v = b + nrm(c - b) * q; o += [u] if q == 0 else [(1 - t) ** 2 * u + 2 * t * (1 - t) * b + t * t * v for t in (0, .33, .67, 1)]
    o = np.array(o); o2 = np.r_[o, o[:1]]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(o2, axis=0), axis=1))]; keep = [0]
    for i in range(len(o)):
        m = max(1, int(round((l[i + 1] - l[i]) / e))); keep += list(l[i] + (l[i + 1] - l[i]) * np.arange(1, m + 1) / m)
    t = np.array(keep[:-1]); return np.stack([np.interp(t, l, o2[:, k]) for k in range(2)], 1)
def applique(name, base, pts, paint, piece, lift=.003, bulge=0., e=.012, r=.004, t=.002, hem=.0, dens=1., edge_lift=None):
    """patch sewn onto a finished layer (pockets, flaps, lapels): outline in the pattern coordinates of a piece; bulge raises the middle"""
    B = poly_shape(pts, e, r); n = len(B); seg = np.c_[np.arange(n), (np.arange(n) + 1) % n]; tri, Q = fill(B, seg, e, name); M = Mesh(np.c_[Q, 0 * Q[:, 0]], tri, Q[tri], np.zeros(len(tri), int), [dict(name='edge', ids=np.r_[np.arange(n), 0], p=(0, -1), closed=True)], [dict(c=None, up=None)]); M1 = M.sub(); q = M1.P[:, :2]
    P, N, W = base.surf(piece, q); d = cKDTree(poly_shape(pts, e / 6, r)).query(q)[0]; h = lift + bulge * ss(0, .035, d) if edge_lift is None else edge_lift(q, d); P = P + N * h[:, None]; M.P0 = P[:len(M.P)]; l = Layer(name, M, P, W, paint, t, hem, dens, 0); return l
def resample(C, n, closed=False):
    C = np.asarray(C, float); C = np.r_[C, C[:1]] if closed else C; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; t = np.linspace(0, l[-1], n + 1 if closed else n); o = np.stack([np.interp(t, l, C[:, k]) for k in range(C.shape[1])], 1); return o[:-1] if closed else o
def spline(C, n, closed=False):
    """smooth curve through control points"""
    from scipy.interpolate import CubicSpline
    C = np.asarray(C, float); C = np.r_[C, C[:1]] if closed else C; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; o = CubicSpline(l, C, bc_type='periodic' if closed else 'natural')(np.linspace(0, l[-1], 8 * n)); return resample(o[:-1] if closed else o, n, closed)
def sweep(C, up, prof, closed=False):
    """cross-sections along a curve: prof(t) → k×2 points (side, up) or one fixed array; returns points[k, n]"""
    C = np.asarray(C, float); n = len(C); d = nrm(np.roll(C, -1, 0) - np.roll(C, 1, 0)) if closed else nrm(np.gradient(C, axis=0)); U = np.broadcast_to(np.asarray(up, float), C.shape); S = nrm(np.cross(d, U)); U = np.cross(S, d); t = np.linspace(0, 1, n); q = np.stack([prof(x) if callable(prof) else prof for x in t], 1); return C + S * q[..., :1] + U * q[..., 1:]
def ring(M, P, name):
    """ordered points of the closed outline run(s) called name on a finished mesh"""
    r = [q['ids'] for q in M.seams if q['name'] == name and q['p'][1] < 0]; o = list(r.pop(0))
    while r:
        for i, q in enumerate(r):
            if q[0] == o[-1]: o += list(q[1:]); r.pop(i); break
            if q[-1] == o[-1]: o += list(q[::-1][1:]); r.pop(i); break
            if q[0] == o[0]: o = list(q[::-1][:-1]) + o; r.pop(i); break
            if q[-1] == o[0]: o = list(q[:-1]) + o; r.pop(i); break
        else: # a gap where the outline was repaired: go on with the closest end
            i, j = min(((i, j) for i in range(len(r)) for j in (0, -1)), key=lambda k: np.linalg.norm(P[r[k[0]][k[1]]] - P[o[-1]])); q = r.pop(i); o += list(q if j == 0 else q[::-1])
    if o[0] == o[-1]: o = o[:-1]
    return P[o]
def rigid(W, bone):  W = np.zeros_like(W); W[:, BI[bone]] = 1; return W
def follow(P, parents, k=4, it=0, T=None, W=None):
    """weights copied from finished layers near the points"""
    A = np.concatenate([l.P1 for l in parents]); B = np.concatenate([l.W1 for l in parents]) if W is None else W; d, i = cKDTree(A).query(P, k=k); w = 1 / (d + 1e-4); w /= w.sum(1, keepdims=True); W = (B[i] * w[..., None]).sum(1)
    if it: L = laplace(len(P), edges_of(T)); 
    for _ in range(it): W = .5 * W + .5 * (L @ W)
    q = np.sort(W, 1)[:, -4][:, None]; W = np.where(W < q, 0, W); return W / W.sum(1, keepdims=True)

def joint_rule(W, P, J, knee=True, waist=True):
    """transitions at hip, waist and knee. The further cloth lies from the axis of a joint, the wider its transition: a narrow one at the back of the knee, the groin or the seat turns inside out or parts when the joint bends by 90° and more. The numbers come from a scan over eleven poses for the smallest folded area (knee 1114 → 94 cm², hip 450 → 58 cm² against the skin's own weights)."""
    W = W.copy(); z = P[:, 2]; y = P[:, 1]; f = ss(-.02, -.09, y); k = ss(.0, .08, y); c = 1 - f - k; lo = f * .70 + k * .72 + c * .76; hi = f * 1.06 + k * 1.0 + c * 1.02; h = np.clip((z - lo) / (hi - lo), 0, 1)
    I = [BI[n + s] for s in 'LR' for n in ('thigh', 'shin')]; t = W[:, I].sum(1); q = t + W[:, BI['hips']]; new = q * (1 - h); g = ss(-.09, .09, P[:, 0]) * .06; W[:, I[0]] += g; W[:, I[2]] += .06 - g # where the thighs have hardly any share, the side of the body decides which one
    W[:, I] *= (new / (t + .06))[:, None]; W[:, BI['hips']] = q - new
    if waist: # the trunk takes over from the pelvis between 1.02 and 1.20, on every layer alike
        I = [i for i, n in enumerate(BONES) if n != 'hips' and n[:5] not in ('thigh', 'shinL', 'shinR') and n[:4] != 'foot' and n[:3] != 'toe']; t = W[:, I].sum(1); u = np.clip((z - 1.015) / .185, 0, 1); u = .4 * u + .6 * u * u * (3 - 2 * u); new = np.where(np.abs(P[:, 0]) < .24, np.minimum(t, u), t); new = np.where(z > 1.2, t, new); W[:, I] *= (new / np.maximum(t, 1e-9))[:, None]; W[:, BI['hips']] += t - new
    if knee:
        for s in 'LR':
            a, b = BI['thigh' + s], BI['shin' + s]; t = W[:, a] + W[:, b]; r = y - J['shin' + s][1] + .02; w = np.minimum(.04 + np.where(r < 0, -.4 * r, 1.5 * r), .22); u = np.clip((J['shin' + s][2] - z) / w * .5 + .5, 0, 1); W[:, a] = t * (1 - u); W[:, b] = t * u
    return W
def snug(b, D, B, W, seam='arm', reach=.12, gap=.008):
    """the armholes of a tank: near them the cloth takes the weights of the skin below it and lies on it. With less of the arm than the skin has, the edge stays behind when the arms come forward (6 cm off the back in the guard)"""
    L = laplace(len(B), edges_of(D.T)); d = cKDTree(B[np.unique(D.seam(seam))]).query(B)[0]; zm = B[np.unique(D.seam(seam)), 2].min(); k = (ss(reach, .03, d) * (.55 + .45 * ss(.0, .06, B[:, 2] - zm)))[:, None] # not the lowest part under the arm, which would ride up with it
    G = b.field().astype(np.float64); g = np.zeros((len(B), 3)); s = np.array([tri_sample(G, LO, H, p, q) for p, q in zip(np.asarray(B, float), g)]); e = np.minimum(np.maximum(s - gap, 0), .03) * ss(.07, .01, d)
    for _ in range(3): e = .5 * e + .5 * (L @ e)
    B = B - nrm(g) * e[:, None]; S = b.weights(B)
    for _ in range(10): S = .5 * S + .5 * (L @ S)
    return top4(W * (1 - k) + S * k), B
def shoulder_rule(W, P, J, amt=.3):
    """and for the shoulder of tops with sleeves: the share of the arm fades over ± 15 cm along it, and downwards from the armpit (scan: folded area at a tee's shoulders 4562 → 2890 cm² at amt 1, but then the shoulders puff up; so only a part of it)"""
    W0 = W; W = W.copy()
    for s, g in (('L', 1), ('R', -1)):
        a = J['uarm' + s]; ax = nrm(J['farm' + s] - a); dn = np.array([-g, 0, -1.]); dn = nrm(dn - ax * (dn @ ax)); q = P - a; r = q @ dn; w = np.minimum(.15 + .8 * np.abs(r), .22); on = g * P[:, 0] > .03; I = [BI['uarm' + s], BI['farm' + s]]; t = W[:, I].sum(1); u = np.where(on, np.clip((q @ ax - .02) / w * .5 + .5, 0, 1) * ss(.20, -.05, r), t)
        rest = 1 - t; bare = rest < 1e-3; Z = W * np.where(bare, 0, (1 - u) / np.maximum(rest, 1e-6))[:, None]; Z[:, BI['chest']] += bare * (1 - u); has = t > 1e-6; Z[:, I[0]] = np.where(has, W[:, I[0]] / np.maximum(t, 1e-6), 1) * u; Z[:, I[1]] = np.where(has, W[:, I[1]] / np.maximum(t, 1e-6), 0) * u; W = np.where(on[:, None], Z, W)
    return top4(W0 * (1 - amt) + amt * W / W.sum(1, keepdims=True))
def elbow(l, J, out=.014, inn=.075):
    """long sleeves: at the point of the elbow the change from upper arm to forearm is short, so that it does not collapse, and in the crook it is long; otherwise the crook comes out through the point when the arm is fully bent"""
    M = fk(J, 'guard'); W = l.W1.copy()
    for s in 'LR':
        u, f = BI['uarm' + s], BI['farm' + s]; e = J['farm' + s]; ax = nrm(e - J['uarm' + s]); q = l.P1 - e; h = q @ ax; to = M[u, :, :3].T @ (M[f, :, :3] @ ax); to = nrm(to - ax * (to @ ax)); r = q - h[:, None] * ax; c = (r @ to) / np.maximum(np.linalg.norm(r, axis=1), 1e-6)
        t = W[:, u] + W[:, f]; w = out + (inn - out) * ss(-.7, .6, c); g = ss(-1, 1, h / w); k = ss(.13, .09, np.abs(h)) * (np.linalg.norm(r, axis=1) < .14) * (t > .5); v = np.where(t > 1e-6, W[:, f] / np.maximum(t, 1e-6), 0); v = v * (1 - k) + g * k; W[:, u], W[:, f] = t * (1 - v), t * v
    l.W1 = top4(W)
def fork(l):
    """where trouser legs part: the two sides are kept off each other (they had crossed the middle by some mm, which showed as torn scraps when a leg went up), creases there are smoothed, and below the fork each side belongs to its own leg"""
    from scipy.sparse.csgraph import connected_components
    P, T = l.P1.copy(), l.M1.T; E = edges_of(T); n = len(P); L = laplace(n, E); low = [np.where((P[:, 0] * g > .03) & (P[:, 2] < P[:, 2].min() + .06))[0] for g in (1, -1)]; zf = None
    for z in np.arange(P[:, 2].min() + .07, .9, .004):
        e = E[(P[E] [:, :, 2] < z).all(1)]; c = connected_components(sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), directed=False)[1]
        if np.bincount(c[low[0]]).argmax() == np.bincount(c[low[1]]).argmax(): zf = z; break
        cc = c
    if zf is None: return
    side = np.where(cc == np.bincount(cc[low[0]]).argmax(), 1, np.where(cc == np.bincount(cc[low[1]]).argmax(), -1, 0)) * (P[:, 2] < zf); k = (np.hypot(P[:, 0], P[:, 2] - zf) < .06); lim = .004 + .10 * np.clip(zf - .01 - P[:, 2], 0, .08); m = ss(.07, .03, np.hypot(P[:, 0], P[:, 2] - zf))[:, None]; m2 = m * ((side == 0) | (P[:, 2] > zf - .03))[:, None]
    soft = l.fork == 'soft' # short or wide legs: only keeps the sides apart and lets each leg take over gradually
    if soft: lim = .003 + .05 * np.clip(zf - .01 - P[:, 2], 0, .08)
    for _ in range(3 if soft else 12):
        P = P + .5 * m2 * (L @ P - P); x = P[:, 0]; near = np.abs(x) < .05; P[:, 0] = np.where(near & (side > 0), np.maximum(x, lim), np.where(near & (side < 0), np.minimum(x, -lim), x))
    d = P - l.P1
    if soft:
        for _ in range(25): d = .4 * d + .6 * (L @ d)
        P = l.P1 + d
    W = l.W1.copy()
    for a, b, g in (('L', 'R', 1), ('R', 'L', -1)):
        for q in ('thigh', 'shin'): on = (side == g) * (ss(.0, .07, zf - P[:, 2]) if soft else 1.); x = W[:, BI[q + b]] * on; W[:, BI[q + a]] += x; W[:, BI[q + b]] -= x
    r = ss(.10, .03, np.hypot(P[:, 0], P[:, 2] - zf - .01))[:, None] * (1. if soft else (side == 0)[:, None])
    for _ in range(60): W = W + .7 * r * (L @ W - W)
    dd, kk = cKDTree(l.P1).query(l.M2.P, k=3); w = 1 / (dd + 1e-4); l.M2.P = l.M2.P + (d[kk] * (w / w.sum(1, keepdims=True))[..., None]).sum(1); l.P1 = P; l.P = P[:l.n0]; l.M1.P = P; l.W1 = top4(W); print(f'  fork {l.name} z {zf:.3f} moved {int((np.linalg.norm(d, axis=1) > .001).sum())} max {np.linalg.norm(d, axis=1).max() * 1000:.0f} mm')
SIDE = ('roll', 'sash', 'band', 'sleeve', 'tail', 'knot', 'pocket', 'flap', 'strap', 'tie', 'bow', 'buckle', 'belt', 'lapel', 'collar', 'shirtcollar', 'hood', 'label', 'cord', 'loop')
def flipped(P, T, W, MM):
    """faces that a pose turns inside out"""
    A = mats(W[T].mean(1), P[T].mean(1), MM)[:, :, :3]; fn = lambda P: np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); n0 = nrm(fn(P) + 1e-15); n1 = nrm(np.einsum('nij,nj->ni', np.linalg.inv(A + np.eye(3) * 1e-6).transpose(0, 2, 1) * np.linalg.det(A)[:, None, None], n0)); return np.einsum('ij,ij->i', nrm(fn(skin(P, W, MM)) + 1e-15), n1) < -.05
def relax_weights(J, P, T, W, rounds=14, poses=None, hold=None):
    """weights are evened out where a fighting pose turns the cloth inside out"""
    L = laplace(len(P), edges_of(T)); Ms = [fk(J, p, 1.) for p in poses or list(POSES)[:FOLD[0]]]; c = []; W = W.copy()
    for r in range(rounds):
        m = np.zeros(len(P)); n = 0
        for MM in Ms: f = flipped(P, T, W, MM); f &= True if hold is None else hold[T].mean(1) > .3; n += int(f.sum()); m[T[f]] = 1
        c.append(n)
        if n < 10: break
        m = m if hold is None else m * hold
        for _ in range(4): m = np.maximum(m, .9 * np.minimum(1, 1.5 * (L @ m)))
        for _ in range(6): W = W + .6 * m[:, None] * (L @ W - W)
    return top4(W), c
def top4(W): q = np.sort(W, 1)[:, -4][:, None]; W = np.where(W < q, 0, W); W[W < .008] = 0; return W / W.sum(1, keepdims=True)
def settle(b, layers, inset=.005, joints=True, relax=True, poses=None, dressed=None):
    """last step before the light mesh: hip and knee transitions, folds, and inner layers that move with the outer layer above them and lie a little deeper, so that they cannot come through. Bind positions of visible cloth stay as they are."""
    main = [l for l in layers if l.name not in SIDE]; W0 = [l.W1.copy() for l in main]
    if dressed is None: dressed = any((np.abs(l.P1[:, 0]) < .1).any() and l.P1[:, 2].min() < 1.06 and l.P1[:, 2].max() > 1.25 and l.name != 'towel' for l in main)
    for l in layers: l.Wb = l.W1.copy()
    for l in main:
        if joints: l.W1 = joint_rule(l.W1, l.P1, b.J, waist=dressed)
        if joints and not dressed and l.P1[:, 2].max() < 1.1: k = (.75 * ss(.945, .995, l.P1[:, 2]) * ss(.03, -.05, l.P1[:, 1]))[:, None]; l.W1 = l.W1 * (1 - k) + b.weights(l.P1) * k # over a bare belly the waistband bends with it
        if getattr(l, 'fork', 0): fork(l)
        if relax: l.W1, c = relax_weights(b.J, l.P1, l.M1.T, l.W1, poses=poses, hold=ss(.99, 1.06, l.P1[:, 2])); print('  relax', l.name, c[0], '->', c[-1], f'({len(c)})')
        if getattr(l, 'elbow', 0): elbow(l, b.J)
    Q = np.concatenate([l.P1 for l in main]); dW = np.concatenate([l.W1 - w for l, w in zip(main, W0)]); t = cKDTree(Q)
    for l in layers:
        if l not in main: d, k = t.query(l.P1, k=8); w = 1 / (d + .003) ** 2; l.W1 = np.maximum(l.W1 + (dW[k] * (w / w.sum(1, keepdims=True))[..., None]).sum(1), 0); l.W1 = top4(l.W1)
        if l.name in ('lapel', 'flap'): l.W1 = follow(l.P1, [q for q in main if q.name == 'jacket'] or main, 4, 2, l.M1.T)
        if l.name in ('roll', 'sleeve', 'sash', 'band', 'belt', 'buckle'): # what is wound round the waist moves exactly like the cloth straight below it
            base = [q for q in main if q.P1[:, 2].min() < .9][:1] or main; l.W1 = follow(l.P1, base, 6, 3, l.M1.T)
        if l.name == 'tail': # one cross-section moves as a whole
            v = np.zeros(len(l.P1)); v[l.M1.T.ravel()] = l.M1.uv.reshape(-1, 2)[:, 1]; A = np.exp(-((v[:, None] - v[None]) / .012) ** 2); l.W1 = top4(A @ l.W1 / A.sum(1, keepdims=True))
        if l.name == 'tail' and abs(l.P1[:, 0].mean()) < .06: # hangs between the legs: neither of them takes it along
            for n in ('thigh', 'shin'): i, j = BI[n + 'L'], BI[n + 'R']; m = .5 * (l.W1[:, i] + l.W1[:, j]); l.W1[:, BI['hips']] += .8 * m; l.W1[:, i] = l.W1[:, j] = .6 * m
            l.W1 = top4(l.W1)
    for i in range(len(layers) - 2, -1, -1): # from the outside in
        a = layers[i]; n = vnormals(a.P1, a.M1.T); L = laplace(len(a.P1), edges_of(a.M1.T)); K = np.zeros(len(a.P1)); deep = K.copy(); W = a.W1.copy()
        for c in layers[i + 1:]:
            if len(c.P1) < 900: continue
            bd = c.M1.border(); db = cKDTree(c.P1[bd]).query(c.P1)[0] if len(bd) else np.full(len(c.P1), 9.); d, j = cKDTree(c.P1).query(a.P1, k=6); v = c.P1[j] - a.P1[:, None]; ok = (d < max(.06, c.reach)) & (np.einsum('nkj,nj->nk', v, n) > .45 * d) & (np.einsum('nkj,nj->nk', vnormals(c.P1, c.M1.T)[j], n) > .2); w = ok / (d + .003) ** 2; sw = w.sum(1)
            e = (np.where(ok, db[j], 0) * w).sum(1) / np.maximum(sw, 1e-9); k = np.where(ok.sum(1) >= 3, ss(.0, .028, e), 0)
            for _ in range(2): k = .5 * k + .5 * (L @ k)
            k[sw <= 0] = 0; t_ = (c.W1[j] * w[..., None]).sum(1) / np.maximum(sw, 1e-9)[:, None]; W = W * (1 - k)[:, None] + t_ * k[:, None]; deep = np.maximum(deep, k * c.__dict__.get('inset', inset)); K = np.maximum(K, k)
        if K.max() > 0:
            for _ in range(4): W = W + .5 * ss(0, .3, K)[:, None] * (L @ W - W)
            for _ in range(3): deep = .5 * deep + .5 * (L @ deep)
            a.W1 = top4(W); a.P1 = a.P1 - n * deep[:, None]; a.P = a.P1[:a.n0]; a.M1.P = a.P1; L2 = laplace(len(a.M2.P), edges_of(a.M2.T)); m2 = np.zeros((len(a.M2.P), 3)); u = a.M2.P; dd, kk = cKDTree(a.P1).query(u, k=3); ww = 1 / (dd + 1e-4); m2 = -(n[kk] * deep[kk][..., None] * (ww / ww.sum(1, keepdims=True))[..., None]).sum(1); a.M2.P = u + m2
def cover(layers):
    """drop triangles of inner layers that lie well under an outer one (list goes inside → outside)"""
    for i, a in enumerate(layers):
        if not a.hide or a.hide == 'under': continue
        hid = np.zeros(len(a.P), bool)
        for b in layers[i + 1:]:
            if b.hide != True: continue
            bd = b.M1.border(); d, k = cKDTree(b.P1).query(a.P, k=12); v = b.P1[k] - a.P[:, None]; db = cKDTree(b.P1[bd]).query(b.P1)[0][k] if len(bd) else np.full(d.shape, 9.)
            hid |= ((d < b.reach) & (np.einsum('nkj,nj->nk', v, a.N) > .5 * d) & (db > b.margin) & (np.einsum('nkj,nj->nk', vnormals(b.P1, b.M1.T)[k], a.N) > .2)).any(1) & (a.M.P0[:, 2] > b.above)
        E = edges_of(a.M.T)
        for _ in range(2): bad = ~hid; k = bad.copy(); k[E[bad[E[:, 0]], 1]] = True; k[E[bad[E[:, 1]], 0]] = True; hid = ~k
        a.keep &= ~hid[a.M.T].all(1)

# ---------------------------------------------------------------- texture space
@nb.njit(cache=True)
def raster(X, S, ti, bc, off):
    for t in range(len(X)):
        a, b, c = X[t, 0], X[t, 1], X[t, 2]; d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(d) < 1e-12: continue
        x0 = max(0, int(min(a[0], b[0], c[0]) - 1)); x1 = min(S - 1, int(max(a[0], b[0], c[0]) + 1)); y0 = max(0, int(min(a[1], b[1], c[1]) - 1)); y1 = min(S - 1, int(max(a[1], b[1], c[1]) + 1)); e = -.9 / (abs(d) ** .5)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                qx = x + .5; qy = y + .5; u = ((b[0] - qx) * (c[1] - qy) - (b[1] - qy) * (c[0] - qx)) / d; v = ((c[0] - qx) * (a[1] - qy) - (c[1] - qy) * (a[0] - qx)) / d; w = 1 - u - v; m = min(u, v, w)
                if m >= e and (ti[y, x] < 0 or m > min(bc[y, x, 0], bc[y, x, 1], bc[y, x, 2])): ti[y, x] = t + off; bc[y, x, 0] = u; bc[y, x, 1] = v; bc[y, x, 2] = w
def pack_uv(layers, S=2048, pad=5, res=512):
    """places all pieces in the unit square at one common scale (times each layer's density); fills l.fit[piece] = (scale, rot, offset)"""
    import cv2; from scipy.signal import fftconvolve
    it = []
    for l in layers:
        l.fit = {}
        for p in np.unique(l.M.pid[l.keep]): q = l.M.uv[l.keep & (l.M.pid == p)] * l.dens; it.append((l, p, q, (l.hem + l.t * 2) * l.dens))
    def tryfit(k, place=False):
        occ = np.zeros((res, res), np.float32); order = sorted(range(len(it)), key=lambda i: -np.prod(np.ptp(it[i][2].reshape(-1, 2), 0)))
        for i in order:
            l, p, q, m = it[i]; best = None
            for rot in range(4):
                R = np.array([[1, 0], [0, 1]]) if rot == 0 else np.array([[0, 1], [-1, 0]]) if rot == 1 else -np.eye(2) if rot == 2 else np.array([[0, -1], [1, 0]]); x = (q @ R.T) * k * res; mg = m * k * res + pad * res / S; o = x.reshape(-1, 2).min(0) - mg; x = x - o; w = np.ceil(x.reshape(-1, 2).max(0) + mg).astype(int)
                if (w >= res).any(): continue
                a = np.zeros((w[1], w[0]), np.uint8); cv2.fillPoly(a, [np.round(t).astype(np.int32) for t in x], 1); r = max(1, int(np.ceil(mg))); a = cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))).astype(np.float32)
                c = fftconvolve(occ, a[::-1, ::-1], 'valid') < .5; yy, xx = np.where(c)
                if len(yy): j = np.argmin(np.maximum((yy + w[1]), (xx + w[0])) * 1000. + yy + xx); s = max(yy[j] + w[1], xx[j] + w[0]) * 1000 + yy[j] + xx[j]
                if len(yy) and (best is None or s < best[0]): best = (s, yy[j], xx[j], a, R, o)
            if best is None: return False
            _, y, x, a, R, o = best; occ[y:y + a.shape[0], x:x + a.shape[1]] += a
            if place: l.fit[int(p)] = (R * k * l.dens, (np.array([x, y]) - o) / res)
        return True
    lo, hi = .15, 3.
    for _ in range(9): m = (lo + hi) / 2; lo, hi = (m, hi) if tryfit(m) else (lo, m)
    tryfit(lo, True); print(f'  uv scale {lo * S / 1000:.2f} px/mm'); return lo
def to_uv(l, pid, q): o = np.empty_like(q); [o.__setitem__(pid == p, q[pid == p] @ l.fit[p][0].T + l.fit[p][1]) for p in np.unique(pid)]; return o
LEGS = ('trousers', 'jeans', 'waders', 'coverall') # long legs: the skin inside is always hidden
def lowmesh(layers):
    """joined light mesh with turned-in edges → dict(P, N, T, uv, W, lay)"""
    out = dict(P=[], N=[], T=[], uv=[], W=[], F=[]); n = 0
    for l in layers:
        T = l.M.T[l.keep]; pid = l.M.pid[l.keep]; uv0 = l.M.uv[l.keep]; uv = to_uv(l, pid, uv0); P, N, W = [l.P], [l.N], [l.W1[:l.n0]]; TT, UU = [T], [uv]; m = l.n0; used = np.zeros(l.n0, bool); used[T.ravel()] = True; l.rows = []
        runs = []; OO = np.zeros_like(l.P)
        if l.t > 0:
            for q in l.M.seams:
                if q['p'][1] >= 0: continue
                ids = q['ids']; p = q['p'][0]; k = np.where(pid == p)[0]; cl = ids[0] == ids[-1]; mp = {}
                for t in k:
                    for c in range(3): mp.setdefault(int(T[t, c]), uv0[t, c])
                if not all(int(i) in mp for i in ids): continue
                U = np.array([mp[int(i)] for i in ids]); 
                if cl and np.linalg.norm(U[0] - U[-1]) < 1e-6 and len(ids) > 3: pass
                d = nrm(np.gradient(U, axis=0)); o = np.c_[d[:, 1], -d[:, 0]]; g = uv0[k].mean(1); near = g[np.argsort(np.linalg.norm(g[:, None] - U[None], axis=2).min(1))[:max(4, len(U))]]; j = np.linalg.norm(near[:, None] - U[None], axis=2).argmin(1)
                if np.einsum('ij,ij->i', near - U[j], o[j]).sum() > 0: o = -o
                X = l.P[ids]; Nn = l.N[ids]; D = nrm(np.gradient(X, axis=0)); 
                if cl: D[0] = D[-1] = nrm(X[1] - X[-2])
                O = nrm(np.cross(D, Nn)); T3 = l.P[T[k]].mean(1); e = T3[cKDTree(T3).query(X)[1]] - X
                O *= np.where(np.einsum('ij,ij->i', e, O) > 0, -1, 1)[:, None]
                np.add.at(OO, ids[:-1] if cl else ids, O[:-1] if cl else O); runs.append((ids, p, cl, U, o, X, Nn, D))
            for ids, p, cl, U, o, X, Nn, D in runs:
                O = nrm(OO[ids]); belt = getattr(l, 'belt', False) and X[:, 2].min() > .93; hem, deep = (min(l.hem, .005), 2.8) if belt else (l.hem, 1.7) # a waist that shows: a short, deep turning, which stays inside on the other bodies
                rows = [(.45 * l.t, -.5 * l.t, .55 * l.t, .9)] + ([(-hem, -1.0 * l.t, hem, -.6)] if l.hem > 0 else [(-.3 * l.t, -1. * l.t, 1.2 * l.t, .2)]); prev = ids; pu = U; w = l.W1[ids]; acc = 0
                for a, b, du, nz in rows:
                    acc += du; R = X + O * a + Nn * b
                    if a < -.004: j = cKDTree(np.c_[l.M2.P, l.N2 * .03]).query(np.c_[X + O * a, Nn * .03])[1]; R = l.M2.P[j] - l.N2[j] * (deep * l.t) # the inside follows the cloth
                    NN = nrm(O * (1 if nz > 0 else .3) + Nn * (nz - .4 if nz > 0 else nz)) ; I = np.arange(m, m + len(ids)); 
                    if cl: I[-1] = I[0]
                    m += len(ids); P.append(R); N.append(NN); W.append(w); V = U + o * acc; A = np.arange(len(ids) - 1); B = A + 1; t1 = np.c_[prev[A], prev[B], I[B]]; t2 = np.c_[prev[A], I[B], I[A]]; u1 = np.stack([pu[A], pu[B], V[B]], 1); u2 = np.stack([pu[A], V[B], V[A]], 1)
                    TT += [t1, t2]; pp = np.full(len(A), p); UU += [to_uv(l, pp, u1.reshape(-1, 2).reshape(-1, 3, 2)), to_uv(l, pp, u2.reshape(-1, 2).reshape(-1, 3, 2))]; prev = I; pu = V
        P, N, W, T, U = map(np.concatenate, (P, N, W, TT, UU)); fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); fl = np.einsum('ij,ij->i', fn, N[T].mean(1)) < 0; fl[:l.keep.sum()] = False; T[fl] = T[fl][:, ::-1]; U[fl] = U[fl][:, ::-1]
        out['F'].append((P[T].mean(1)[:, 2] < .93) if l.name in LEGS else np.zeros(len(T), bool)); out['P'].append(P); out['N'].append(N); out['W'].append(W); out['T'].append(T + n); out['uv'].append(U); n += len(P)
    o = {k: np.concatenate(v) for k, v in out.items()}; u, i = np.unique(o['T'], return_inverse=True); o['T'] = i.reshape(-1, 3); o['P'], o['N'], o['W'] = o['P'][u], o['N'][u], o['W'][u]; k = np.linalg.norm(np.cross(o['P'][o['T'][:, 1]] - o['P'][o['T'][:, 0]], o['P'][o['T'][:, 2]] - o['P'][o['T'][:, 0]]), axis=1) > 1e-10; o['T'] = o['T'][k]; o['uv'] = o['uv'][k]; o['F'] = o['F'][k]
    c = np.unique(np.c_[o['T'].ravel(), np.round(o['uv'].reshape(-1, 2) * 65535)], axis=0); print(f"  light mesh {len(c)} verts {len(o['T'])} tris"); return o
def struts(M, th, k=.7):
    """pairs across a flat hose that keep its two sides apart"""
    N = vnormals(M.P, M.T); d, j = cKDTree(M.P).query(M.P - N * th); i = np.arange(len(j)); ok = (np.einsum('ij,ij->i', N, N[j]) < 0) & (i != j); p = np.unique(np.sort(np.c_[i, j][ok], 1), axis=0); return p, k * np.linalg.norm(M.P[p[:, 0]] - M.P[p[:, 1]], axis=1)
def densemesh(layers, body):
    """dense surface with the same UVs, for the occlusion bake; legs apart as in the guard so that they do not black each other out"""
    MM = fk(body.J, "guard", lambda b: 1. if b[:5] in ("thigh", "shinL", "shinR") or b == "hips" else 0.)
    P, T, U, G, n = [], [], [], [], 0
    for l in layers: G.append(np.full(16 * l.keep.sum(), l.hide == 'outer')); k = np.repeat(l.keep, 16); w = follow(l.M2.P, [l], 3, W=getattr(l, 'Wb', None)); P.append(skin(l.M2.P, w, MM)); T.append(l.M2.T[k] + n); U.append(to_uv(l, l.M2.pid[k], l.M2.uv[k])); n += len(l.M2.P)
    return dict(P=np.concatenate(P), T=np.concatenate(T), uv=np.concatenate(U), loose=np.concatenate(G), bv=skin(body.v, body.W, MM))
def look(im, x, y):
    """bilinear lookup of many points in an image"""
    import cv2
    n = len(x); w = 8192; m = -(-n // w) * w; g = lambda a: np.pad(a.astype(np.float32), (0, m - n)).reshape(-1, w); return cv2.remap(im, g(x), g(y), cv2.INTER_LINEAR).ravel()[:n]
class Tex:
    """per-texel buffers of a fighter's cloth atlas and the drawing tools the paint functions use"""
    def __init__(s, layers, low, S=2048):
        s.S = S; s.layers = layers; T, uv = low['T'], low['uv']; X = np.stack([uv[..., 0] * S, (1 - uv[..., 1]) * S], -1); ti = np.full((S, S), -1, np.int64); bc = np.zeros((S, S, 3)); raster(X, S, ti, bc, 0); s.ti = ti; m = ti >= 0; s.m = m; t = ti[m]; b = bc[m]; s.yx = np.where(m)
        Pq, Nq = low['P'][T], low['N'][T]; e1, e2 = Pq[:, 1] - Pq[:, 0], Pq[:, 2] - Pq[:, 0]; d1, d2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]; s.NL = nrm(np.einsum('nk,nkj->nj', b, Nq[t])); s.frame = (e1[t], e2[t], d1[t], d2[t]); s.ND = s.NL.copy()
        n = m.sum(); s.lay = np.full(n, -1); s.pid = np.zeros(n, int); s.pu = np.zeros((n, 2)); s.P = np.einsum('nk,nkj->nj', b, Pq[t]); s.P0 = s.P.copy(); s.cav = np.zeros(n); idx = np.full((S, S), -1, np.int64); idx[m] = np.arange(n)
        # outer faces again, straight from the dense mesh: exact normals, no ray casting
        for li, l in enumerate(layers):
            k = np.where(l.keep)[0]; uvl = to_uv(l, l.M.pid[k], l.M.uv[k]); X = np.stack([uvl[..., 0] * S, (1 - uvl[..., 1]) * S], -1); t2 = np.full((S, S), -1, np.int64); b2 = np.zeros((S, S, 3)); raster(X, S, t2, b2, 0); mm = t2 >= 0; q = idx[mm]; ok = q >= 0; q = q[ok]; f = k[t2[mm][ok]]; B = np.clip(b2[mm][ok], 0, 1); B /= B.sum(1, keepdims=True); s.lay[q] = li; s.pid[q] = l.M.pid[f]; s.pu[q] = np.einsum('nk,nkj->nj', b2[mm][ok], l.M.uv[f])
            for _ in range(2): c = np.where(B[:, 0] >= .5, 0, np.where(B[:, 1] >= .5, 1, np.where(B[:, 2] >= .5, 2, 3))); u, v, w = B.T; B = np.stack([np.select([c == 0, c == 1, c == 2], [2 * u - 1, 2 * u, 2 * u], 1 - 2 * w), np.select([c == 0, c == 1, c == 2], [2 * v, 2 * v - 1, 2 * v], 1 - 2 * u), np.select([c == 0, c == 1, c == 2], [2 * w, 2 * w, 2 * w - 1], 1 - 2 * v)], 1); B = np.where((c == 3)[:, None], np.stack([1 - 2 * w, 1 - 2 * u, 1 - 2 * v], 1), B); f = 4 * f + c
            V = l.M2.T[f]; s.ND[q] = nrm(np.einsum('nk,nkj->nj', B, l.N2[V])); s.cav[q] = np.einsum('nk,nk->n', B, l.cav[V]); s.P0[q] = np.einsum('nk,nkj->nj', B, l.M2.P0[V])
        # turned-in edges belong to the nearest layer texel
        if (s.lay < 0).any(): from scipy.ndimage import distance_transform_edt as edt; g = np.full((S, S), -1); g[m] = s.lay; j = edt(g < 0, return_distances=False, return_indices=True); r = np.where(s.lay < 0)[0]; a = idx[j[0][s.yx[0][r], s.yx[1][r]], j[1][s.yx[0][r], s.yx[1][r]]]; s.lay[r] = s.lay[a]; s.pid[r] = s.pid[a]; s.P0[r] = s.P0[a]; s.pu[r] = np.array([[0., 0.]]); s._edgefix(r)
        s.hem_px = np.zeros(n, bool); s.hem_px[r if (g < 0).any() and len(r) else []] = True
        s.col = np.ones((n, 3)); s.rough = np.full(n, .85); s.metal = np.zeros(n); s.h = np.zeros(n); s.ao = np.ones(n); s.noise = {}
    def _edgefix(s, r):
        for li, l in enumerate(s.layers):
            for p, (R, o) in l.fit.items(): k = r[(s.lay[r] == li) & (s.pid[r] == p)]; q = np.stack([(s.yx[1][k] + .5) / s.S, 1 - (s.yx[0][k] + .5) / s.S], 1); s.pu[k] = (q - o) @ np.linalg.inv(R).T
    def n2(s, u, scale, seed=0, oct=3):
        """tileable value noise 0..1 at pattern positions; scale = feature size in metres"""
        import cv2
        if seed not in s.noise: g = np.random.default_rng(seed).normal(size=(512, 512)); g = gaussian_filter(g, 2, mode='wrap'); s.noise[seed] = ((g - g.min()) / np.ptp(g)).astype(np.float32)
        f = s.noise[seed]; r = np.zeros(len(u)); a = 1.; t = 0
        for o in range(oct): q = (u * (2 ** o) / scale * 5 + 17.3 * o) % 512; r += a * look(np.pad(f, ((0, 1), (0, 1)), 'wrap'), q[:, 0], q[:, 1]); t += a; a *= .5
        return np.clip((r / t - .5) * 1.9 + .5, 0, 1)
    def px(s, l, p, q): u = np.asarray(q) @ l.fit[p][0].T + l.fit[p][1]; return np.stack([u[:, 0] * s.S, (1 - u[:, 1]) * s.S], 1)
class Ctx:
    """view of one layer's texels for its paint function: c.u, c.v pattern metres, c.p0 shell position, c.p position, c.piece, c.cav (+ridge −hollow, metres), c.ao"""
    def __init__(s, X, li): s.X = X; s.l = X.layers[li]; s.i = np.where(X.lay == li)[0]; s.uv = X.pu[s.i]; s.u, s.v = s.uv.T; s.p0 = X.P0[s.i]; s.p = X.P[s.i]; s.piece = X.pid[s.i]; s.cav = X.cav[s.i]; s.ao = X.ao[s.i]; n = len(s.i); s.col = np.ones((n, 3)); s.rough = np.full(n, .85); s.metal = np.zeros(n); s.h = np.zeros(n); s.tint = np.ones(n) if hasattr(X, 'tint') else None; s.mm = X.S / 1000 * np.linalg.norm(next(iter(s.l.fit.values()))[0][0]) if s.l.fit else 1
    def _fixed(s, c, a):
        """on tinted items neutral greys take the game's colour, every other colour stays as painted"""
        if s.tint is not None: s.tint *= 1 - np.asarray(a) * (np.ptp(rgb(c)) > .004)
    def base(s, c): s.col[:] = rgb(c); s._fixed(c, 1.)
    def mix(s, c, a): s._fixed(c, a); a = np.asarray(a)[..., None] if np.ndim(a) else a; s.col += (rgb(c) - s.col) * a
    def mul(s, a): s.col *= np.asarray(a)[..., None] if np.ndim(a) else a
    def noise(s, scale, seed=0, oct=3): return s.X.n2(s.uv + s.piece[:, None] * .37, scale, seed, oct)
    def done(s): X, i = s.X, s.i; X.col[i] = s.col; X.rough[i] = s.rough; X.metal[i] = s.metal; X.h[i] = s.h; getattr(X, 'tint', np.zeros(len(X.h)))[i] = 0 if s.tint is None else s.tint
    def lines(s, runs, width, val=1., aa=True):
        """draws polylines [(piece, pts n×2 pattern)] of a width in metres → 0..1 mask per texel"""
        import cv2
        im = np.zeros((s.X.S, s.X.S), np.uint8); w = max(1, int(round(width * 1000 * s.mm)))
        for p, q in runs:
            if p in s.l.fit and len(q) > 1: cv2.polylines(im, [np.round((s.X.px(s.l, p, q) - .5) * 16).astype(np.int32)], False, 255, w, cv2.LINE_AA, 4)
        return im[s.X.yx[0][s.i], s.X.yx[1][s.i]] / 255.
    def runs(s, names, d=0., only=None):
        """outline runs of the named seams, moved d metres into the piece, on every piece they touch"""
        o = []; M = s.l.M1
        if not hasattr(s.l, '_vuv'):
            s.l._vuv = {}
            for p in np.unique(M.pid): k = M.pid == p; s.l._vuv[int(p)] = (dict(zip(M.T[k].ravel().tolist(), M.uv[k].reshape(-1, 2))), M.uv[k].mean(1))
        for q in M.seams:
            if q['name'] not in names or (only and not only(M.P0[q['ids']].mean(0))): continue
            for p in q['p']:
                if p < 0 or p not in s.l._vuv: continue
                mp, cen = s.l._vuv[p]; U = np.array([mp[int(i)] for i in q['ids'] if int(i) in mp])
                if len(U) < 2: continue
                if d and len(U) > 1:
                    t = nrm(np.gradient(U, axis=0)); n = np.c_[t[:, 1], -t[:, 0]]; k = len(U) // 2; c = cen[np.argsort(np.linalg.norm(cen - U[k], axis=1))[:6]].mean(0) - U[k]; n *= 1 if n[k] @ c > 0 else -1; U = U + n * d
                o.append((p, U))
        return o
    def stitch(s, runs, col, w=.0011, L=.0034, gap=.0018, depth=.0004, strength=.9):
        """dashed thread along runs, with a dent in the cloth"""
        D = []; import cv2
        for p, q in runs:
            l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
            for a in np.arange(0, l[-1] - L, L + gap): t = np.array([a, a + L]); D.append((p, np.stack([np.interp(t, l, q[:, k]) for k in (0, 1)], 1)))
        a = s.lines(D, w); g = s.lines(runs, w * 2.2); s.h -= g * depth; s.h += a * depth * 1.4; s.mul(1 - .22 * g * (1 - a)); s.mix(col, a * strength); return a
    def seam(s, names, depth=.0012, w=.0016, dark=.35, only=None):
        r = s.runs(names, 0, only); a = s.lines(r, w); b = s.lines(r, w * 5); s.h -= a * depth; s.h += (b - a) * depth * .25; s.mul(1 - dark * a)
    def local(s, piece, o, rot=0.):
        """pattern coordinates around a point; far away on other pieces"""
        d = s.uv - np.asarray(o); c, n = np.cos(rot), np.sin(rot); x, y = d[:, 0] * c + d[:, 1] * n, -d[:, 0] * n + d[:, 1] * c; f = s.piece != piece; return np.where(f, 9., x), np.where(f, 9., y)
    def wear(s, amt=.5, scale=.0012, seed=5): """0..1 on ridges and turned edges"""; return np.clip(np.clip(s.cav / scale, 0, 1) * .8 + .5 * s.X.hem_px[s.i], 0, 1) * (.35 + .65 * s.noise(.03, seed)) * amt
def rgb(c): return np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)]) / 255. if isinstance(c, str) else np.asarray(c, float)
def dash(s, L=.0034, gap=.0018): return (np.mod(s, L + gap) < L).astype(float)
def sdbox(x, y, w, h, r=.0):
    """signed distance to a rounded box and a running coordinate along its edge"""
    a, b = np.abs(x) - w / 2 + r, np.abs(y) - h / 2 + r; d = np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - r; return d, np.where(a > b, y, x)
band = lambda d, c, w: np.clip(1 - np.abs(d - c) / w, 0, 1)
def finish_maps(X, out, detail=1.0):
    """writes <out>_color/_normal/_orm.png"""
    from PIL import Image; import cv2; from scipy.ndimage import distance_transform_edt as edt
    S, m = X.S, X.m; j = edt(~m, return_distances=False, return_indices=True); full = lambda a: (lambda I: (I.__setitem__(m, a), I[j[0], j[1]])[1])(np.zeros((S, S) + np.shape(a)[1:], np.float32)); tx = 1 / (S * np.mean([np.linalg.norm(R[0]) for l in X.layers for R, _ in l.fit.values()]))
    h = full(X.h); gy, gx = np.gradient(h); gx = gx[m] / tx * detail; gy = gy[m] / tx * detail; e1, e2, d1, d2 = X.frame; N = X.NL; a = np.cross(e2, N); b = np.cross(N, e1); T = a * d1[:, :1] + b * d2[:, :1]; B = a * d1[:, 1:] + b * d2[:, 1:]; k = 1 / np.maximum(np.sqrt(np.maximum((T * T).sum(1), (B * B).sum(1))), 1e-15); T *= k[:, None]; B *= k[:, None]
    ok = np.abs(np.linalg.det(np.stack([T, B, N], 2))) > .05; n = np.tile([0., 0., 1.], (len(N), 1)); n[ok] = np.linalg.solve(np.stack([T, B, N], 2)[ok], X.ND[ok][..., None])[..., 0]; n[:, 2] = np.maximum(n[:, 2], .15); n = nrm(n); n[:, 0] -= gx * n[:, 2]; n[:, 1] += gy * n[:, 2]; n = nrm(n)
    nm = full(n * .5 + .5); Image.fromarray(np.clip(nm * 255 + .5, 0, 255).astype(np.uint8)).save(out + '_normal.png'); Image.fromarray(np.clip(full(np.c_[X.col, X.tint] if hasattr(X, 'tint') else X.col) * 255 + .5, 0, 255).astype(np.uint8)).save(out + '_color.png'); Image.fromarray(np.clip(full(np.stack([X.ao, X.rough, X.metal], 1)) * 255 + .5, 0, 255).astype(np.uint8)).save(out + '_orm.png')
