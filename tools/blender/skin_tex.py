# python tools/blender/skin_tex.py ice,basil      paints head_* and body_* textures from the arrays parts_skin.py leaves in blender_src/tmp.
# Everything is painted in 3D: K = position on the un-shaped male head/body in millimetres (features sit at the same K on every fighter), P = position on this fighter.
import sys, os, numpy as np, numba as nb, ast, re
from scipy import ndimage as ndi
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import skin_look as SL
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); SRC = ROOT + '/blender_src'; S = int(os.environ.get('SKIN_S', 2048)) # 1024 for quick looks
TEETH = (.60, .012, .385, .10); TONGUE = (.60, .125, .08, .08); LASH = (.70, .13, .02, .02)
@nb.njit(cache=True)
def raster(uv, S, idx, bar):
    for t in range(uv.shape[0]):
        x0, y0, x1, y1, x2, y2 = uv[t, 0, 0], uv[t, 0, 1], uv[t, 1, 0], uv[t, 1, 1], uv[t, 2, 0], uv[t, 2, 1]; d = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(d) < 1e-12: continue
        for j in range(max(0, int(np.floor(min(y0, y1, y2) - .5))), min(S - 1, int(np.ceil(max(y0, y1, y2) - .5))) + 1):
            for i in range(max(0, int(np.floor(min(x0, x1, x2) - .5))), min(S - 1, int(np.ceil(max(x0, x1, x2) - .5))) + 1):
                px, py = i + .5, j + .5; b = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / d; c = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / d; a = 1 - b - c
                if a > -.02 and b > -.02 and c > -.02 and (idx[j, i] < 0 or min(a, b, c) > 0): idx[j, i] = t; bar[j, i, 0] = a; bar[j, i, 1] = b; bar[j, i, 2] = c
@nb.njit(cache=True, parallel=True)
def noise(p, seed=0):
    n = p.shape[0]; o = np.empty(n, np.float32)
    for q in nb.prange(n):
        x, y, z = p[q, 0] + 1000.5, p[q, 1] + 1000.5, p[q, 2] + 1000.5; i, j, k = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); fx, fy, fz = x - i, y - j, z - k; fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy); fz = fz * fz * (3 - 2 * fz); s = 0.
        for c in range(8):
            a, b, d = c & 1, (c >> 1) & 1, c >> 2; h = ((i + a) * 374761393 + (j + b) * 668265263 + (k + d) * 1274126177 + seed * 974711) & 0xffffffff; h = ((h ^ (h >> 13)) * 1103515245) & 0xffffffff; h = (h ^ (h >> 16)) & 0xffff; s += h / 65535. * (fx if a else 1 - fx) * (fy if b else 1 - fy) * (fz if d else 1 - fz)
        o[q] = s
    return o
@nb.njit(cache=True, parallel=True)
def cells(p, seed=0):
    """distance to the nearest jittered point and a random number of that point"""
    n = p.shape[0]; o = np.empty((n, 2), np.float32)
    for q in nb.prange(n):
        x, y, z = p[q, 0] + 1000., p[q, 1] + 1000., p[q, 2] + 1000.; i, j, k = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); best = 9.; r = 0.
        for a in range(-1, 2):
            for b in range(-1, 2):
                for c in range(-1, 2):
                    h = ((i + a) * 374761393 + (j + b) * 668265263 + (k + c) * 1274126177 + seed * 974711) & 0xffffffff; h = ((h ^ (h >> 13)) * 1103515245) & 0xffffffff; h = h ^ (h >> 16); u, v, w = (h & 1023) / 1023., ((h >> 10) & 1023) / 1023., ((h >> 20) & 1023) / 1023.; e = (i + a + u - x) ** 2 + (j + b + v - y) ** 2 + (k + c + w - z) ** 2
                    if e < best: best = e; r = ((h >> 5) & 1023) / 1023.
        o[q, 0] = np.sqrt(best); o[q, 1] = r
    return o
@nb.njit(cache=True, parallel=True)
def strokes(q, seg, wd, own):
    """coverage of thin tapered hair strokes; q (n,2) mm, seg (m,4), wd (m,2) half width at both ends"""
    n = q.shape[0]; o = np.zeros(n, np.float32)
    for i in nb.prange(n):
        x, y = q[i, 0], q[i, 1]; k = 1.
        for s in range(seg.shape[0]):
            ax, ay, bx, by = seg[s]; dx, dy = bx - ax, by - ay
            if x < min(ax, bx) - 1 or x > max(ax, bx) + 1 or y < min(ay, by) - 1 or y > max(ay, by) + 1: continue
            t = ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy + 1e-9); t = min(1., max(0., t)); d = np.sqrt((x - ax - dx * t) ** 2 + (y - ay - dy * t) ** 2); w = wd[s, 0] * (1 - t) + wd[s, 1] * t; c = min(1., max(0., (w - d) / .16 + .5)) * own[s]; k *= 1 - c
        o[i] = 1 - k
    return o
@nb.njit(cache=True, parallel=True)
def polyd(q, pts):
    """distance to a 3D polyline and position along it (0..1)"""
    n = q.shape[0]; o = np.empty((n, 2), np.float32); m = pts.shape[0] - 1
    for i in nb.prange(n):
        best = 1e9; bt = 0.
        for s in range(m):
            t = 0.; l = 1e-9
            for c in range(3): e = pts[s + 1, c] - pts[s, c]; t += (q[i, c] - pts[s, c]) * e; l += e * e
            t = min(1., max(0., t / l)); d = 0.
            for c in range(3): e = q[i, c] - pts[s, c] - (pts[s + 1, c] - pts[s, c]) * t; d += e * e
            if d < best: best = d; bt = (s + t) / m
        o[i, 0] = np.sqrt(best); o[i, 1] = bt
    return o
def ss(a, b, t): q = np.clip((t - a) / (b - a), 0, 1); return q * q * (3 - 2 * q)
def hexc(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255.
def nrmz(a): return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)
def fbm(p, o=3, seed=0): return sum(noise((p * 2 ** i).astype(np.float32), seed + i) * .5 ** i for i in range(o)) / sum(.5 ** i for i in range(o))
def mix(a, b, t): return a + (b - a) * (t[:, None] if np.ndim(t) else t)
class Atlas:
    def __init__(s, Z, head):
        s.head = head; tri = Z['tri']; sel = Z['head'] == head; can = Z['can']; v = Z['lf'][tri]
        if not head: sel &= can[v].mean(1)[:, 0] > 0
        tri = tri[sel]; v = v[sel]; uv = Z['luv'][tri].astype(float) - [0 if head else 2, 0]; px = np.stack([uv[..., 0] * S, (1 - uv[..., 1]) * S], -1); idx = np.full((S, S), -1, np.int32); bar = np.zeros((S, S, 3), np.float32); raster(px, S, idx, bar); s.m = idx >= 0; s.idx = i = idx[s.m]; b = bar[s.m]; f = lambda a: (a[v[i]] * b[..., None]).sum(1)
        s.K = f(can).astype(np.float32); s.P = f(Z['lv']).astype(np.float32); s.N = nrmz(f(Z['lN'])); s.set = Z['ls'][sel][i]; s.W = f(Z['W']); s.px = np.argwhere(s.m)
        # gradients of u and v on the low surface, as the shader's screen-space tangent frame sees them
        p = Z['lv'][v]; e1, e2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]; d1, d2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]; n = np.cross(e1, e2); A = (n * n).sum(1)[:, None] + 1e-20; a1, a2 = np.cross(e2, n) / A, np.cross(n, e1) / A; gu = a1 * d1[:, :1] + a2 * d2[:, :1]; gv = a1 * d1[:, 1:] + a2 * d2[:, 1:]; s.gu, s.gv = gu[i], gv[i]
        # detailed surface: normals, occlusion and curvature
        hu = Z['uv'].astype(float); F = Z['F'].reshape(-1, 4); c = hu.reshape(-1, 4, 2).mean(1); hs = (c[:, 0] < 1.5) == head; HP = Z['P'] * 1000
        if not head: hs &= HP[F].mean(1)[:, 0] > -1e-4
        F = F[hs]; q = hu.reshape(-1, 4, 2)[hs] - [0 if head else 2, 0]; T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); tu = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); px = np.stack([tu[..., 0] * S, (1 - tu[..., 1]) * S], -1); hi = np.full((S, S), -1, np.int32); hb = np.zeros((S, S, 3), np.float32); raster(px, S, hi, hb); A = np.concatenate([Z['N'], Z['ao'][:, None], Z['cur'][:, None], Z['cur2'][:, None]], 1).astype(np.float32); o = np.zeros((S, S, 6), np.float32); k = hi >= 0; o[k] = (A[T[hi[k]]] * hb[k][..., None]).sum(1)
        if (~k & s.m).any(): j = ndi.distance_transform_edt(~k, return_distances=False, return_indices=True); o = o[j[0], j[1]]
        o = o[s.m]; s.H = nrmz(o[:, :3]); s.al = None; s.ao = np.clip(o[:, 3], 0, 1); s.cur = o[:, 4]; s.cur2 = o[:, 5]; s.n = len(s.K); s.h = np.zeros(s.n, np.float32)
    def grid(s, a, fillv=0): g = np.full((S, S) + a.shape[1:], fillv, np.float32); g[s.m] = a; return g
    def normals(s):
        """detailed normal + painted height (metres) → tangent-space map (+Y up)"""
        if not hasattr(s, 'near'): s.near = ndi.distance_transform_edt(~s.m, return_distances=False, return_indices=True)
        g = s.grid(s.h)[s.near[0], s.near[1]]; du = np.gradient(g, axis=1)[s.m] * S; dv = -np.gradient(g, axis=0)[s.m] * S; e = -(s.gu * du[:, None] + s.gv * dv[:, None]); n = nrmz(s.H + e); N = s.N; T = s.gu - N * (s.gu * N).sum(1)[:, None]; B = s.gv - N * (s.gv * N).sum(1)[:, None]; k = 1 / np.sqrt(np.maximum((T * T).sum(1), (B * B).sum(1)))[:, None]; T = T * k; B = B * k
        a, b, c = (T * T).sum(1), (T * B).sum(1), (B * B).sum(1); r, t = (n * T).sum(1), (n * B).sum(1); D = np.maximum(a * c - b * b, 1e-6); x = (r * c - t * b) / D; y = (t * a - r * b) / D; z = np.maximum((n * N).sum(1), .15); return nrmz(np.stack([x, y, z], 1))
    def save(s, path, col, nor, rough, extra=None):
        if not hasattr(s, 'near'): s.near = ndi.distance_transform_edt(~s.m, return_distances=False, return_indices=True)
        i, j = s.near; C = s.grid(np.clip(col, 0, 1))[i, j]; Nn = s.grid(nor)[i, j]; O = s.grid(np.stack([s.ao, np.clip(rough, .05, 1), np.zeros(s.n)], 1))[i, j]
        if extra: extra(C, Nn, O)
        if s.al is not None: # how much of the game's skin tint applies; teeth, tongue and lashes keep their colour
            M = s.grid(s.al.astype(np.float32))[i, j]
            for b in (TEETH, TONGUE, LASH) if s.head else (): M[int((1 - b[1] - b[3]) * S):int((1 - b[1]) * S), int(b[0] * S):int((b[0] + b[2]) * S)] = 0
            C = np.dstack([C, M])
        for n, a, z in (('color', C, S), ('normal', Nn * .5 + .5, S), ('orm', O, S // 2)): m = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)); (m.resize((z, z), Image.BOX) if z != S else m).save(f'{path}_{n}.png', compress_level=2)
def plain(A, look):
    """smooth skin: drops the sculpted detail inside the given ellipsoids (canonical mm)"""
    for c, r in look.get('plain', ()): w = ss(1, .7, np.sqrt((((np.abs(A.K) * [1, 0, 0] + A.K * [0, 1, 1] - c) / r) ** 2).sum(1))); A.H = nrmz(mix(A.H, A.N, w)); A.ao = A.ao + (np.maximum(A.ao, .92) - A.ao) * w; A.cur = A.cur * (1 - w); A.cur2 = A.cur2 * (1 - w)
def surf(can, x, z, ymax=-55):
    """canonical point on the front of the face above (x, z)"""
    c = can[can[:, 1] < ymax]; d = (c[:, 0] - x) ** 2 + (c[:, 2] - z) ** 2; j = np.argsort(d)[:5]; w = 1 / (d[j] + .3); return np.array([x, (c[j, 1] * w).sum() / w.sum(), z])
def gauss(K, c, r, side=0): x = np.abs(K[:, 0]) if side == 0 else K[:, 0] * side; return np.exp(-((x - c[0]) / r[0]) ** 2 - ((K[:, 1] - c[1]) / r[1]) ** 2 - ((K[:, 2] - c[2]) / r[2]) ** 2)
def line3(can, pts, n=24):
    p = np.array(pts, float); t = np.linspace(0, len(p) - 1, n); q = np.stack([np.interp(t, np.arange(len(p)), p[:, i]) for i in (0, 1)], 1); q = ndi.gaussian_filter1d(q, n / len(p) * .35, axis=0, mode='nearest'); return np.array([surf(can, *a) for a in q])
def lips(K, L):
    """1 inside the red of the lips (canonical outline)"""
    x = np.abs(K[:, 0]); z = K[:, 2]; t = np.clip(x / 31.0, 0, 1); top = 1578.3 + L.get('up', 14.2) * np.clip(1 - t ** 2.1, 0, 1) ** .85 - 1.7 * np.exp(-(x / 3.6) ** 2) + .5 * np.exp(-((x - 7) / 4) ** 2); bot = 1577.8 - L.get('lo', 12.6) * np.clip(1 - t ** 2.3, 0, 1) ** .8; e = L.get('edge', .9); return ss(-e, e, top - z) * ss(-e, e, z - bot) * (x < 31.5) * (K[:, 1] < -118)
def hairline(K, H):
    """signed distance-ish (mm) to the edge of the hair: + inside"""
    th = np.degrees(np.arctan2(np.abs(K[:, 0]), -K[:, 1])); a = np.array([0, 15, 28, 38, 45, 52, 58, 66, 71, 96, 110, 125, 150, 180.]); z = np.array([1738, 1738, 1733, 1713, 1692, 1672, 1634, 1630, 1674, 1682, 1640, 1592, 1558, 1552.]) + H.get('dz', 0) * np.clip(1 - np.maximum(a - 40, 0) / 20, 0, 1); z[1:5] += H.get('recess', 0) * np.array([.2, 1, .8, .4]); return K[:, 2] - np.interp(th, a, z) 
def beardmask(K, B):
    x = np.abs(K[:, 0]); y, z = K[:, 1], K[:, 2]; line = np.interp(x, [0, 26, 36, 50, 62, 70, 80], [1604, 1601, 1592, 1586, 1594, 1612, 1640]) + B.get('dz', 0); m = ss(9, -9, z - line + (fbm(K / 5, 2, 33) - .5) * 14) * ss(1494, 1512, z + np.clip(y + 60, 0, 60) * -.35) * ss(6, -24, y + 30); must = gauss(K, (0, -148, 1598), (27, 30, 6)); under = gauss(K, (0, -146, 1563), (9, 20, 5)); pale = gauss(K, (22, -138, 1562), (9, 14, 6)); m = np.clip(np.maximum(m, must) * (1 - .55 * pale) + .2 * under, 0, 1); return m * (y < -8)
def paint_head(Z, cid, look, tone):
    A = Atlas(Z, True); K = A.K; can = Z['can'][np.unique(Z['lf'][Z['tri']][np.isin(Z['ls'], (17, 22))])]; rng = np.random.default_rng(sum(map(ord, cid))); X = K.copy(); X[:, 0] = np.abs(X[:, 0]); c0 = hexc(look.get('tone', tone)); n = A.n; age = look.get('age', 0); red = np.zeros(n); sets = A.set; ear = np.isin(sets, (4, 5)); sock = np.isin(sets, (2, 3)); y, z, x = K[:, 1], K[:, 2], X[:, 0]
    bag = ((sets == 7) | (sets == 8) | ((sets == 1) & (x < 50) & (z < 1660))) & (y < 0); lp = lips(K, look.get('lip_shape', {})); inside = bag & (lp < .5) & (y > -141.5) | (bag & (y > -138)); inside = inside.astype(float)
    # --- broad colour zones
    body = SL_common(A, X, c0, look); col, red = body
    for c, r, k in (((47, -118, 1627), (20, 26, 15), .55), ((0, -163, 1619), (15, 16, 10), .55), ((21, -142, 1615), (9, 12, 8), .45), ((0, -143, 1538), (22, 18, 12), .22), ((38, -125, 1675), (15, 14, 6), .28), ((0, -138, 1690), (12, 12, 10), .10)): red += gauss(K, c, r) * k * look.get('flush', 1)
    red += ear * .55 * ss(1690, 1600, z) + ear * .1; red += gauss(K, (0, -153, 1597), (10, 12, 5)) * .12; sal = gauss(K, (0, -128, 1715), (45, 30, 18)) * .5 + gauss(K, (26, -138, 1560), (12, 16, 12)) * .3 * look.get('sallow', 1)
    m = fbm(K / 9, 3, 3); red = np.clip(red * (.65 + .7 * m) + (m - .5) * .22, 0, 1.2); col = mix(col, col * [1.03, .80, .75], np.clip(red, 0, 1)); col = mix(col, col * [1.0, 1.0, .90], sal * .6)
    ue = gauss(K, (36, -125, 1649), (15, 14, 5)) * look.get('tired', .35) + gauss(K, (25, -122, 1660), (6, 8, 7)) * .35; col = mix(col, col * [.80, .74, .80], np.clip(ue, 0, 1)); sun = look.get('sun', 0)
    if sun: t = np.clip(gauss(K, (0, -150, 1640), (40, 30, 14)) + gauss(K, (0, -130, 1722), (60, 40, 18)) * .7 + gauss(K, (50, -115, 1640), (22, 30, 14)), 0, 1); col = mix(col, col * [.93, .82, .76], t * sun)
    # --- lids and brow bone
    lu, ld = Z['lidU'], Z['lidD']; Kl = X.astype(np.float32); near = (x > 15) & (x < 75) & (y < -85) & (z > 1630) & (z < 1705); du = np.full(n, 99.); dl = np.full(n, 99.); a = polyd(Kl[near], lu.astype(np.float32)); b = polyd(Kl[near], ld.astype(np.float32)); du[near] = a[:, 0]; tu = np.zeros(n); tu[near] = a[:, 1]; dl[near] = b[:, 0]; tl = np.zeros(n); tl[near] = b[:, 1]; above = z > np.interp(x, lu[:, 0], lu[:, 2]) - .6
    lid = np.exp(-(du / 7.5) ** 2) * above * near; col = mix(col, col * np.array(look.get('shadow', (.90, .80, .77))), lid * look.get('shadow_k', .55)); out = np.exp(-(du / 9) ** 2) * above * ss(.45, 1, tu) * near; col = mix(col, col * np.array(look.get('shadow', (.90, .80, .77))) ** 1.4, out * look.get('shadow_k', .55) * .6)
    lw = look.get('liner', .75); ln = np.exp(-(du / (lw * (.55 + .75 * tu))) ** 4) * look.get('liner_k', .62); wing = look.get('wing', 0)
    if wing: p = lu[-1] + np.array([[-4., 0, 1.2], [0, 1.0, 1.5], [wing * .6, 2.4, 1.6 + wing * .32], [wing, 4, 2.2 + wing * .62]]); w = polyd(Kl[near], p.astype(np.float32)); q = np.zeros(n); q[near] = np.exp(-(w[:, 0] / (.95 * (1.08 - w[:, 1] * .9))) ** 4); ln = np.maximum(ln, q * .85)
    lnl = np.exp(-(dl / .8) ** 2) * look.get('low_k', .30) * ss(.1, .6, tl); dark = np.array(look.get('liner_c', (.10, .065, .055))); wet = sock.astype(float); col = mix(col, np.array([.60, .33, .29]) * (.6 + .6 * c0.mean()), wet * .9); col = mix(col, dark, np.clip(np.maximum(ln * (above | (du < .6)), lnl), 0, 1))
    # --- lips
    lc = hexc(look.get('lip', '#a8675a')); lk = look.get('lip_k', .7); f = fbm(np.stack([K[:, 0] / .9, y / 6, z / 5], 1), 2, 11); lb = mix(col, np.broadcast_to(lc, col.shape), np.clip(lp * lk, 0, 1)); lb = lb * (1 + (f - .5)[:, None] * .22 * lp[:, None]); mid = np.exp(-((z - 1578) / 2.2) ** 2) * lp; col = mix(lb, lb * [.62, .48, .46], mid * .6); A.h -= (.00016 * (f - .5) * lp).astype(np.float32)
    # --- hair: scalp, brows, stubble
    H = look.get('scalp', {}); hc = hexc(H.get('c', '#17110f')); sd = hairline(K, H); jag = (fbm(np.stack([K[:, 0] / 2.2, y / 2.2, z / 9], 1), 2, 21) - .5) * 14; hm = ss(-H.get('soft', 5), H.get('soft', 5) * 1.6, sd + jag) * (~ear); dots = cells((K / H.get('grain', 1.0)).astype(np.float32), 4); dt = ss(.62, .30, dots[:, 0]); k = H.get('k', .8); hk = hm * np.clip(k * (.55 + .6 * dt), 0, 1)
    if 'fade' in H: hk *= np.interp(z, H['fade'][0], H['fade'][1])
    skinblue = col * [.80, .82, .88]; col = mix(mix(col, skinblue, hm * .5 * min(1, k * 1.2)), np.broadcast_to(hc, col.shape), hk)
    beard = np.zeros(n); B = look.get('stubble')
    if B: bm = beardmask(K, B) * (1 - lp) * (1 - inside) * (.55 + .7 * fbm(K / 7, 2, 31)); dd = cells((K * [1.0, 1.0, .8] / .95).astype(np.float32), 8); dt = ss(.50, .24, dd[:, 0]) * (dd[:, 1] > .18); beard = np.clip(bm * B['k'], 0, 1); col = mix(col, col * [.70, .73, .80], beard * .55); col = mix(col, np.broadcast_to(hexc(B.get('c', '#1c1512')), col.shape), np.clip(beard * dt * .75, 0, 1)); A.h += (.00006 * dt * beard).astype(np.float32)
    BR = look['brow']; bz = (y < -85) & (z > 1665) & (z < 1722) & (x < 80); pts = np.array(BR['p'], float); th = np.array(BR['w'], float); t = np.linspace(0, len(pts) - 1, 60); sp = np.stack([np.interp(t, np.arange(len(pts)), pts[:, i]) for i in (0, 1)], 1); sp = ndi.gaussian_filter1d(sp, 5, axis=0, mode='nearest'); wd = ndi.gaussian_filter1d(np.interp(t, np.linspace(0, len(pts) - 1, len(th)), th), 4, mode='nearest') * np.interp(np.arange(60), [0, 14], [.62, 1]); tan = np.gradient(sp, axis=0); tan /= np.linalg.norm(tan, axis=1)[:, None]; nor = np.stack([-tan[:, 1], tan[:, 0]], 1); seg, sw, so = [], [], []
    for side in (1, -1):
        gap = BR.get('gap') if side == 1 else None; nn = BR.get('n', 300)
        for q in range(nn):
            i = min(59, abs(rng.uniform(-1.5, 59))); j = int(i); v = np.clip(rng.normal(0, .55), -1.15, 1.15); p0 = sp[j] + nor[j] * v * wd[j]; e = i / 59; lean = np.interp(e, [0, .12, .35, 1], [74, 52, 28, 6]) * np.pi / 180 * (BR.get('lean', 1) if e < .4 else 1) * (1 if v < .25 else .55) - (max(v, 0) * np.interp(e, [0, .4, 1], [0, .55, .45])); d = tan[j] * np.cos(lean) + nor[j] * np.sin(lean); L = BR.get('len', 6.5) * rng.uniform(.65, 1.1) * np.interp(e, [0, .15, .8, 1], [.75, 1, 1, .7]); d2 = nrmz(d * .75 + tan[j] * .5 - nor[j] * max(v, -.2) * .35); p1 = p0 + d * L * .5; p2 = p1 + d2 * L * .5; o = rng.uniform(.6, 1) * BR.get('k', .9) * (np.interp(e, [0, .16, .36], [.10, .5, 1]) if 'lean' in BR else np.interp(e, [0, .10, .26], [.22, .55, 1]))
            if gap and gap[0] < p1[0] < gap[1]: o *= .06
            w = BR.get('hw', .24); seg += [[p0[0] * side, p0[1], p1[0] * side, p1[1]], [p1[0] * side, p1[1], p2[0] * side, p2[1]]]; sw += [[w * .9, w], [w, w * .15]]; so += [o, o]
    q = K[bz][:, [0, 2]].astype(np.float32); hr = np.zeros(n); hr[bz] = strokes(q, np.array(seg, np.float32), np.array(sw, np.float32), np.array(so, np.float32)); s3 = np.stack([sp[:, 0], np.zeros(60), sp[:, 1]], 1).astype(np.float32); d = polyd(np.stack([x[bz], np.zeros(bz.sum()), z[bz]], 1).astype(np.float32), s3); under = np.zeros(n); under[bz] = np.exp(-(d[:, 0] / (np.interp(d[:, 1], np.linspace(0, 1, 60), wd) * 1.05 + .4)) ** 2) * BR.get('fill', .5) * np.interp(d[:, 1], [0, .12, .8, 1], [.0, .75, 1, .4])
    if BR.get('gap'): under *= 1 - ((K[:, 0] > BR['gap'][0]) & (K[:, 0] < BR['gap'][1])) * .9
    bc = hexc(BR['c']); col = mix(col, mix(col * .5, np.broadcast_to(bc, col.shape), .6), np.clip(under, 0, 1)); col = mix(col, np.broadcast_to(bc, col.shape) * (.85 + .3 * fbm(K / 1.2, 1, 7))[:, None], np.clip(hr, 0, 1)); A.h += (.00012 * hr).astype(np.float32)
    # --- folds and lines
    fr = y < -40; Kf = K.astype(np.float32); dl_ = np.zeros(n)
    for pts, w, dep, *o in look.get('lines', ()):
        for side in ((1, -1) if not (o and o[0]) else (o[0],)):
            P3 = line3(can, [[a * side, b] for a, b in pts]).astype(np.float32); d = polyd(Kf, P3); e = np.maximum(np.sin(np.clip(d[:, 1], 0, 1) * np.pi), 0) ** .6; g = np.exp(-(d[:, 0] / w) ** 2) * e * fr; sh = np.exp(-(d[:, 0] / (w * 2.6)) ** 2) * e * fr; A.h += (dep / 1000 * (-g + .45 * sh)).astype(np.float32); dl_ = np.maximum(dl_, g * min(1, dep / .5) * min(1, 1.25 / w))
    col = mix(col, col * [.74, .62, .58], np.clip(dl_ * .62, 0, 1))
    sc = look.get('scar')
    if sc:
        for pts in sc: P3 = line3(can, pts, 30).astype(np.float32); d = polyd(Kf, P3); wob = 1 + .5 * (fbm(K / 3, 2, 41) - .5) * 2; e = np.maximum(np.sin(np.clip(d[:, 1], .03, .97) * np.pi), 0) ** .35; g = np.exp(-(d[:, 0] / (1.15 * wob)) ** 4) * e * (y < -70) * ~sock; r = np.exp(-(d[:, 0] / 3.0) ** 2) * e * (y < -70) * ~sock; col = mix(col, col * [1.0, .76, .72], r * .55); col = mix(col, np.clip(c0 * [1.12, 1.06, 1.08], 0, 1), g * .85); A.h += (.00055 * g - .00025 * r).astype(np.float32)
    # --- skin texture
    po = look.get('pores', 1); zone = np.clip(.35 + gauss(K, (0, -160, 1625), (24, 26, 18)) + .8 * gauss(K, (32, -130, 1622), (20, 20, 16)) + .4 * gauss(K, (0, -130, 1715), (50, 40, 20)), 0, 1.2) * (1 - lp) * (1 - wet) * (1 - inside); c1 = cells((K / 1.25).astype(np.float32), 1); pit = ss(.42, .12, c1[:, 0]) * (.4 + .6 * c1[:, 1]) * zone * po; A.h -= (.00006 * pit).astype(np.float32); A.h += (.00009 * (fbm(K / 2.1, 2, 9) - .5) * (1 - lp) * po).astype(np.float32); col *= (1 - .10 * pit)[:, None]
    for i in range(look.get('moles', 2)): p = surf(can, rng.uniform(-62, 62), rng.uniform(1545, 1640)); d = np.linalg.norm((K - p), axis=1); g = np.exp(-(d / rng.uniform(.7, 1.1)) ** 4); col = mix(col, np.broadcast_to(np.array([.27, .15, .11]), col.shape), g * .7 * (1 - lp)); A.h += (.0002 * g).astype(np.float32)
    if look.get('mole'): p = surf(can, *look['mole']); d = np.linalg.norm(K - p, axis=1); g = np.exp(-(d / 1.05) ** 4); col = mix(col, np.broadcast_to(np.array([.16, .09, .07]), col.shape), g * .85); A.h += (.0003 * g).astype(np.float32)
    if look.get('freckles'): c2 = cells((K / 3.1).astype(np.float32), 77); g = ss(.34, .16, c2[:, 0]) * (c2[:, 1] > .45) * np.clip(gauss(K, (30, -130, 1634), (26, 26, 12)) + gauss(K, (0, -150, 1640), (16, 20, 12)), 0, 1); col = mix(col, col * [.80, .66, .58], g * look['freckles'])
    ro = .55 - .10 * gauss(K, (0, -155, 1640), (15, 26, 40)) - .07 * gauss(K, (0, -132, 1712), (40, 30, 20)) - .05 * gauss(K, (50, -115, 1642), (18, 24, 12)) + .04 * pit - .06 * lid; ro = ro + (fbm(K / 1.6, 2, 13) - .5) * .10 - look.get('oil', 0) * .06; ro = mix(ro[:, None], np.full((n, 1), look.get('lip_r', .42)), lp * .9)[:, 0]; ro = ro + hk * .10 + beard * .06; ro = np.where(sock, .25, ro)
    if look.get('grease'): g, ro = grease(K, A, look['grease'], ro); col = mix(col, np.broadcast_to(np.array([.085, .075, .07]), col.shape), g)
    A.ao = np.where(inside > .5, .35, np.where(sock, np.maximum(A.ao, .7), A.ao)); hid = np.exp(-(du / 8) ** 4) * above * near; A.ao = np.maximum(A.ao, .85 * hid); A.cur = A.cur * (1 - .8 * hid); lipline = np.exp(-((z - 1578) / 1.6) ** 2) * (x < 30) * (y < -118); A.ao = A.ao * (1 - .7 * lipline)
    col = shade_ao(A, col); col = mix(col, np.array([.30, .085, .075]) * np.ones_like(col), inside); ro = np.where(inside > .5, .6, ro);
    if look.get('mask'): A.al = (1 - inside) * (1 - .6 * wet) * (1 - .14 * lp)
    def extra(C, Nn, O):
        def box(r): return slice(int((1 - r[1] - r[3]) * S), int((1 - r[1]) * S)), slice(int(r[0] * S), int((r[0] + r[2]) * S))
        a, b = box(TEETH); h, w = a.stop - a.start, b.stop - b.start; u = (np.arange(w) + .5) / w * 2 - 1; v = 1 - (np.arange(h) + .5) / h; u, v = np.meshgrid(u, v); up = v > .5; q = np.where(up, (v - .52) / .46, (v - .02) / .46); ed = np.array([-1, -.80, -.62, -.45, -.28, 0, .28, .45, .62, .80, 1]); el = np.array([-1, -.80, -.60, -.42, -.21, 0, .21, .42, .60, .80, 1]); de = np.where(up, np.abs(u[..., None] - ed).min(-1), np.abs(u[..., None] - el).min(-1)); gum = ss(-.05, .05, q - .74 - .10 * ss(.10, 0, de)); t = look.get('teeth', (.86, .81, .72)); c = np.array(t) * (1 - .10 * q[..., None]) * (1 - .30 * np.abs(u)[..., None] ** 2); c = c * (1 - .62 * ss(.016, .002, de)[..., None] * [.8, 1, 1.1]); c = c * (1 - gum[..., None]) + np.array([.55, .25, .24]) * gum[..., None]; C[a, b] = c; O[a, b, 0] = 1 - .35 * np.abs(u); O[a, b, 1] = .22; hh = -np.exp(-(de / .035) ** 2); gx = np.gradient(hh, axis=1) * -4; Nn[a, b] = nrmz(np.stack([gx, 0 * gx, np.ones_like(gx)], -1))
        a, b = box(TONGUE); C[a, b] = [.60, .28, .27]; O[a, b] = [.7, .4, 0]; Nn[a, b] = [0, 0, 1]; a, b = box(LASH); C[a, b] = look.get('lash_c', (.05, .035, .03)); O[a, b] = [1, .7, 0]; Nn[a, b] = [0, 0, 1]
    A.save(f'{SRC}/parts/{cid}/head', col, A.normals(), ro, extra); return A
def shade_ao(A, c):
    """creases go red-brown rather than grey, hollows of the sculpt a little deeper"""
    o = 1 - A.ao; c = c * (1 - o[:, None] * [.30, .46, .50]); q = np.clip(-A.cur, 0, 1)[:, None]; w = np.clip(A.cur, 0, 1)[:, None]; return c * (1 - q * [.10, .17, .18]) * (1 + w * [.05, .035, .03])
def SL_common(A, X, c0, look):
    """tone shared by head and body, so the neck needs no blending"""
    a = fbm(X / 34, 3, 1); b = fbm(X / 6, 3, 2); v = fbm(X / 90, 2, 5); col = c0 * (1 + (a - .5)[:, None] * [.13, .18, .19] + (b - .5)[:, None] * [.08, .12, .12]); col = mix(col, col * [1.02, .93, .86], np.clip(v * 1.6 - .5, 0, 1) * .5); return col, np.zeros(A.n)
def grease(K, A, blobs, ro):
    g = np.zeros(A.n)
    for c, r, k in blobs: d = np.exp(-(((K - np.array(c)) / np.array(r)) ** 2).sum(1)); s = fbm(np.stack([(K[:, 0] * .8 + K[:, 2] * .6) / 14, K[:, 1] / 14, (K[:, 2] * .8 - K[:, 0] * .6) / 5.5], 1), 3, 51); g = np.maximum(g, ss(.12, 1.0, d * 1.05 + (s - .5) * .6 * d ** .5) * k * (.62 + .45 * fbm(K / 1.5, 2, 53)))
    return g, ro - g * .12
def paint_body(Z, cid, look, tone):
    A = Atlas(Z, False); A.H = nrmz(A.H * np.stack([ss(0, 9, np.abs(A.K[:, 0])), np.ones(A.n), np.ones(A.n)], 1) + np.stack([A.N[:, 0] * (1 - ss(0, 9, np.abs(A.K[:, 0]))), np.zeros(A.n), np.zeros(A.n)], 1)); plain(A, look); # mirrored halves meet without a crease
    K = A.K; P = A.P * 1000; J = {n: p * 1000 for n, p in zip(Z['jn'], Z['jp'])}; X = K.copy(); X[:, 0] = np.abs(X[:, 0]); c0 = hexc(look.get('tone', tone)); n = A.n; col, red = SL_common(A, X, c0, look); g = lambda c, r: np.exp(-(((P - c) / r) ** 2).sum(1)); hand = A.W[:, SL.HAND].sum(1); arm = A.W[:, SL.ARM].sum(1)
    red += .45 * g(J['farmL'] + [12, 28, 0], (34, 30, 34)) + .3 * g(J['uarmL'] + [22, 0, 20], (46, 50, 40)) + .4 * g(J['shinL'] + [0, -45, 0], (40, 34, 44)) + .16 * hand + .10 * ss(1395, 1300, K[:, 2]) * 0
    palm = np.zeros(n); D = J['mid1L'] - J['handL']; D /= np.linalg.norm(D); side = J['idx1L'] - J['lit1L']; side -= D * (side @ D); side /= np.linalg.norm(side); back = np.cross(side, D); back *= np.sign(back[2] + back[0]) or 1
    pn = (A.H * -back).sum(1); palm = hand * ss(-.1, .5, pn); red += palm * .25
    for f in ('idx', 'mid', 'rng', 'lit'):
        for i, r, k in ((1, 11, .7), (2, 8.5, .6), (3, 7, .4)): red += k * g(J[f'{f}{i}L'] + back * 7, r) * (1 - palm)
        a, b = J[f'{f}3L'], J[f'{f}2L']; d = nrmz(a - b); L = np.linalg.norm(a - b); q = P - a; u = q @ d; w = np.abs(q @ nrmz(np.cross(d, back))); nail = ss(L * .22, L * .34, u) * ss(6.4, 5.0, w) * ss(.25, .55, (A.H * back).sum(1)) * (np.linalg.norm(q, axis=1) < 30); red += .35 * g(a + d * L * .8, 9); col = mix(col, np.clip(c0 * [1.06, .95, .93] + [.05, .04, .045], 0, 1), nail * .6)
    m = fbm(X / 9, 3, 3); red = np.clip(red * (.6 + .8 * m) + (m - .5) * .20, 0, 1); col = mix(col, col * [1.04, .80, .75], red); col = mix(col, np.clip(c0 * [1.08, .98, .96] + .04, 0, 1), palm * .45); sh = look.get('chest', 0)
    np_ = look.get('nipple')
    if np_: c = np.array(SL.NIPPLE); d = np.linalg.norm((K - c) * [1, .5, 1], axis=1); ar = ss(12.5, 9, d + (fbm(K / 3, 2, 61) - .5) * 4) * (A.K[:, 1] < -60); col = mix(col, np.broadcast_to(c0 * [.74, .52, .46], col.shape), ar * .8); A.h += (.0010 * np.exp(-(d / 3.2) ** 2) + .0002 * ss(12, 8, d)).astype(np.float32)
    c1 = cells((X / 1.9).astype(np.float32), 1); A.h += (.00016 * (fbm(X / 3.6, 2, 9) - .5) - .00005 * ss(.4, .15, c1[:, 0])).astype(np.float32); ro = .57 + (fbm(X / 4, 2, 13) - .5) * .12 - .05 * ss(1200, 1330, K[:, 2]) - look.get('oil', 0) * .06; ink = np.zeros(n)
    for i in range(look.get('spots', 5)): r = np.random.default_rng(i + sum(map(ord, cid))); q = K[r.integers(0, n)]; d = np.linalg.norm(K - q, axis=1); col = mix(col, np.broadcast_to(np.array([.28, .16, .12]), col.shape), np.exp(-(d / r.uniform(1.0, 1.7)) ** 4) * .6)
    if look.get('tattoo'):
        ax = J['handL'] - J['uarmL']; La = np.linalg.norm(ax); ax /= La; q = P - J['uarmL']; t = q @ ax; r = q - np.outer(t, ax); fr = np.array([0, -1., 0]); ot = np.cross(fr, ax); ot *= np.sign(ot[0]); an = np.arctan2(r @ fr, r @ ot); T = SL.TATTOO[look['tattoo']](t, an, np.linalg.norm(r, axis=1), La, K, dict(noise=fbm, ss=ss, polyd=polyd, cells=cells)); a, c = T; soft = .86 + .14 * fbm(K / 2.5, 2, 71); aw = A.W[:, SL.ARM + SL.HAND].sum(1); cut = np.maximum(84 + 5 * np.sin(an * 5) - np.linalg.norm(q * [1, 1, 1.05], axis=1), np.minimum(t - 30, (aw - .42) * 90)); arm_ = ss(-.7, .7, cut); a = np.clip(a * soft, 0, 1); rimk = ss(2.7, 1.6, np.abs(cut - 1)) * (look['tattoo'] != 'gears') * (t < 150); a = np.maximum(a, rimk * .95) * arm_; c = mix(c, np.broadcast_to(SL.INK, c.shape), rimk); inkc = c * (.72 + .5 * c0); col = mix(col, inkc * (.82 + .36 * (col.mean(1) / c0.mean()))[:, None], a * .88)
    if look.get('grease_body'): gr, ro = grease(P, A, [(np.array(J[j] + np.array(o)), r, k) for j, o, r, k in look['grease_body']], ro); col = mix(col, np.broadcast_to(np.array([.085, .075, .07]), col.shape), gr)
    k = look.get('cut', .15); q = A.cur2; col = col * (1 - k * np.clip(-q, 0, 1)[:, None] * [.75, 1, 1.05]) * (1 + k * .22 * np.clip(q, 0, 1)[:, None]) # muscle definition
    col = shade_ao(A, col)
    if look.get('mask'): A.al = 1 - .14 * palm; col = np.minimum(col, [.90, .78, .66]) # room for the lightest tint
    A.save(f'{SRC}/parts/{cid}/body', col, A.normals(), ro); return A
def curvature(Z):
    """convexity of the detailed surface at two scales, about -1..1"""
    F = Z['F'].reshape(-1, 4); P = Z['P'].astype(float); n = len(P); E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); deg = np.bincount(E.ravel(), minlength=n).astype(float); L = np.sqrt(np.bincount(E.ravel(), np.repeat(((P[E[:, 0]] - P[E[:, 1]]) ** 2).sum(1), 2), n) / deg)
    def sm(x, k):
        for _ in range(k): x = np.stack([(np.bincount(E[:, 0], x[E[:, 1], c], n) + np.bincount(E[:, 1], x[E[:, 0], c], n)) / deg for c in range(x.shape[1])], 1)
        return x
    a = sm(P, 3); c1 = ((P - a) * Z['N']).sum(1); b = sm(a, 14); c2 = ((P - b) * Z['N']).sum(1); f = lambda c, s: np.tanh(sm(c[:, None], 2)[:, 0] / s); return f(c1, .00022), f(c2, .0012)
if __name__ == '__main__':
    import time; tones = SL.tones(); only = sys.argv[2] if len(sys.argv) > 2 else 'head,body'
    for cid in sys.argv[1].split(','):
        t = time.time(); Z = dict(np.load(f'{SRC}/tmp/skin_{cid}.npz')); Z['cur'], Z['cur2'] = curvature(Z); look = SL.LOOK[cid]
        if 'head' in only: paint_head(Z, cid, look, tones[cid])
        if 'body' in only: paint_body(Z, cid, look, tones[cid])
        print('TEX', cid, round(time.time() - t, 1))
