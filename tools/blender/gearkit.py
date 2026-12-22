# Toolkit for parts_gear.py: surfaces given as functions, one texture atlas per fighter painted texel by texel from
# the 3D position under each texel (colour, height → normal, roughness, metalness), ambient occlusion baked in Cycles.
import bpy, os, sys, zlib, struct, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from body import *; import export as X
from mathutils.bvhtree import BVHTree
A_ = np.asarray
def ss(a, b, t): q = np.clip((t - a) / (b - a), 0, 1); return q * q * (3 - 2 * q)
def lerp(a, b, t): return a + (b - a) * t
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def hexc(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
_r = np.random.default_rng(7); PERM = np.r_[_r.permutation(256), _r.permutation(256)].astype(np.int32); RV = _r.random(512).astype(np.float32)
def vnoise(p):
    i = np.floor(p).astype(np.int32); f = (p - i).astype(np.float32); f = f * f * (3 - 2 * f); i &= 255; o = 0
    for dx in (0, 1):
        a = PERM[(i[..., 0] + dx) & 255]; wx = f[..., 0] if dx else 1 - f[..., 0]
        for dy in (0, 1):
            b = PERM[(a + i[..., 1] + dy) & 255]; wy = wx * (f[..., 1] if dy else 1 - f[..., 1])
            for dz in (0, 1): o = o + wy * (f[..., 2] if dz else 1 - f[..., 2]) * RV[(b + i[..., 2] + dz) & 511]
    return o
def fbm(p, freq, oct=3): return sum(vnoise(p * freq * 2.03 ** k + 17.3 * k) * .5 ** k for k in range(oct)) / sum(.5 ** k for k in range(oct))
def ridge(p, freq, oct=2): return sum((1 - np.abs(2 * vnoise(p * freq * 2.1 ** k + 9.1 * k) - 1)) * .55 ** k for k in range(oct)) / sum(.55 ** k for k in range(oct))
def cubic(xs, ys, x):
    """Catmull-Rom (finite-difference tangents) through keys; ys may be n×k"""
    xs = A_(xs, float); ys = A_(ys, float); x = np.clip(x, xs[0], xs[-1]); i = np.clip(np.searchsorted(xs, x, 'right') - 1, 0, len(xs) - 2); m = np.gradient(ys, xs, axis=0); h = xs[i + 1] - xs[i]; t = (x - xs[i]) / h
    e = (...,) + (None,) * (ys.ndim - 1); t = t[e]; h = h[e]; return (2 * t ** 3 - 3 * t ** 2 + 1) * ys[i] + (t ** 3 - 2 * t ** 2 + t) * h * m[i] + (3 * t ** 2 - 2 * t ** 3) * ys[i + 1] + (t ** 3 - t ** 2) * h * m[i + 1]
def resample(p, n, closed=False):
    p = A_(p, float); q = np.vstack([p, p[:1]]) if closed else p; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; t = np.linspace(0, s[-1], n + (1 if closed else 0))[:n]; return np.stack([np.interp(t, s, q[:, k]) for k in range(q.shape[1])], 1)
def smooth_closed(p, it=6):
    for _ in range(it): p = p * .5 + (np.roll(p, 1, 0) + np.roll(p, -1, 0)) * .25
    return p
def hull2(p):
    p = p[np.lexsort((p[:, 1], p[:, 0]))]
    def half(q):
        h = []
        for r in q:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (r[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (r[0] - h[-2][0]) <= 0: h.pop()
            h.append(r)
        return h
    a = half(p); b = half(p[::-1]); return A_(a[:-1] + b[:-1])
def edges_of(f, l):
    st = np.r_[0, np.cumsum(l)[:-1]]; nx = np.arange(len(f)) + 1; nx[np.cumsum(l) - 1] = st; return np.unique(np.sort(np.stack([f, f[nx]], 1), 1), axis=0)
def hulls(v, e, o, ax, ref, ts, M=48, off=0, taut=True, sm=2):
    """convex sections of a body region along an axis → (T, M+1, 3); point 0 lies in direction ref, turning ref → ax×ref"""
    ax = unit(A_(ax, float)); ref = unit(ref - ax * (ref @ ax)); r2 = np.cross(ax, ref); d = (v - o) @ ax; R = []
    for t in ts:
        a, b = d[e[:, 0]] - t, d[e[:, 1]] - t; k = (a * b < 0); q = v[e[k, 0]] + (v[e[k, 1]] - v[e[k, 0]]) * (a[k] / (a[k] - b[k]))[:, None]; q = q - o; h = hull2(np.stack([q @ ref, q @ r2], 1))
        h = smooth_closed(resample(h, 180, True), 10); c = h.mean(0); n = unit(np.roll(h, -1, 0) - np.roll(h, 1, 0)); h = h + np.stack([n[:, 1], -n[:, 0]], 1) * (off + .0004); an = np.arctan2(h[:, 1] - c[1], h[:, 0] - c[0]); i = np.argmin(np.abs(an)); h = np.roll(h, -i, 0); h = resample(h, M, True); R.append(h)
    R = A_(R)
    for _ in range(sm):
        if len(R) > 2: R[1:-1] = R[1:-1] * .5 + (R[:-2] + R[2:]) * .25
    P = o + ax * A_(ts)[:, None, None] + R[..., :1] * ref + R[..., 1:] * r2; return np.concatenate([P, P[:, :1]], 1)
class Table:
    """smooth surface through a grid of points; u along axis 1 (closed), v along axis 0"""
    def __init__(s, P, ts=None): s.P = P; s.T = len(P); s.M = P.shape[1] - 1; s.ts = A_(ts if ts is not None else np.linspace(0, 1, s.T), float)
    def __call__(s, u, v):
        x = (u % 1) * s.M; j = np.floor(x).astype(int); f = (x - j)[..., None]; y = np.interp(v, s.ts, np.arange(s.T)); i = np.clip(np.floor(y).astype(int), 0, max(s.T - 2, 0)); g = (y - i)[..., None]; P = s.P[:, :-1]; M = s.M
        cr = lambda a, b, c, d, t: b + .5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a)))
        row = lambda k: cr(P[k, (j - 1) % M], P[k, j % M], P[k, (j + 1) % M], P[k, (j + 2) % M], f); k = lambda q: np.clip(q, 0, s.T - 1); return cr(row(k(i - 1)), row(i), row(k(i + 1)), row(k(i + 2)), g)
def near_w(v, W, p, k=4, only=None):
    """weights of the closest body vertices (inverse distance)"""
    if only is not None: v = v[only]; W = W[only]
    o = np.zeros((len(p), W.shape[1]))
    for a in range(0, len(p), 2000):
        d = np.linalg.norm(p[a:a + 2000, None] - v[None], axis=2); i = np.argpartition(d, k, 1)[:, :k]; w = 1 / (np.take_along_axis(d, i, 1) + 1e-4) ** 2; w /= w.sum(1, keepdims=True); o[a:a + 2000] = (W[i] * w[..., None]).sum(1)
    return o
def bone(n, *b):
    W = np.zeros((n, len(BONES))); 
    for q in b: W[:, BI[q if isinstance(q, str) else q[0]]] = 1 if isinstance(q, str) else q[1]
    return W
def mirror_w(W):
    o = W.copy(); i = np.arange(len(BONES))
    for a, b in enumerate(BONES):
        c = b[:-1] + {'L': 'R', 'R': 'L'}.get(b[-1], b[-1]); i[a] = BI.get(c, a)
    return o[:, i]
def png(path, a):
    a = np.clip(np.round(a[::-1] * 255), 0, 255).astype(np.uint8); h, w, c = a.shape; raw = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, -1)], 1).tobytes(); ck = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ck(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, {3: 2, 4: 6, 1: 0}[c], 0, 0, 0)) + ck(b'IDAT', zlib.compress(raw, 4)) + ck(b'IEND', b''))
class Tx:
    """texels handed to a paint function: P position, U V local 0..1, extra attributes; metric distances to implicit lines f = 0"""
    def __init__(s, P, U, V, ok, at={}):
        s.P, s.U, s.V, s.ok = P, U, V, ok; s.__dict__.update(at); s.x, s.y, s.z = P[..., 0], P[..., 1], P[..., 2]; s.F = -s.y
        a = np.gradient(P, axis=1); b = np.gradient(P, axis=0); E = (a * a).sum(-1); G = (b * b).sum(-1); C = (a * b).sum(-1); D = np.maximum(E * G - C * C, 1e-16)
        cap = 4 / max(1e-7, np.median(np.sqrt(np.maximum(E, 1e-14))[ok])), 4 / max(1e-7, np.median(np.sqrt(np.maximum(G, 1e-14))[ok])); s.gu = np.minimum(np.sqrt(G / D), cap[0]); s.gv = np.minimum(np.sqrt(E / D), cap[1]); s.c = np.clip(-C / np.sqrt(np.maximum(E * G, 1e-16)), -.95, .95)
        s.um = np.cumsum(np.sqrt(E), 1); s.vm = np.cumsum(np.sqrt(G), 0)
    def dist(s, f): a = np.gradient(f, axis=1) * s.gu; b = np.gradient(f, axis=0) * s.gv; return f / np.maximum(np.sqrt(np.maximum(a * a + b * b + 2 * a * b * s.c, 0)), 1e-6)
    def near(s, pts):
        o = np.full(s.U.shape, 1., np.float32)
        for p in A_(pts): o = np.minimum(o, np.linalg.norm(s.P - p, axis=-1))
        return o
    def normal(s, h): a = np.gradient(h, axis=1); b = np.gradient(h, axis=0); m = np.maximum(s.gu, s.gv); n = np.stack([np.clip(-a * m, -2, 2), np.clip(-b * m, -2, 2), np.ones_like(a)], -1); return unit(n)
def stitch(d, s, at=.002, pitch=.0042, w=.0006): """thread mask along the line d = at"""; return np.exp(-((d - at) / w) ** 2) * ss(.12, .3, np.abs((s / pitch) % 1 - .5) * -1 + .5)
def blur(a, r):
    for ax in (0, 1):
        for _ in range(2): c = np.cumsum(np.pad(a, [(r + 1, r) if k == ax else (0, 0) for k in (0, 1)], 'edge'), ax, dtype=np.float64); n = c.shape[ax]; a = ((np.take(c, np.arange(2 * r + 1, n), ax) - np.take(c, np.arange(n - 2 * r - 1), ax)) / (2 * r + 1)).astype(np.float32)
    return a
def grid_faces(nu, nv, closed=False, flip=False):
    """(faces, uv index) for an (nv+1)×(nu+1) grid; closed: last column reuses column 0"""
    j, i = np.meshgrid(np.arange(nv), np.arange(nu), indexing='ij'); j = j.ravel(); i = i.ravel(); q = np.stack([j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i], 1); q = q[:, ::-1] if flip else q; return q
class Gear:
    def __init__(s, cid, size=1024, dens=1200, ssaa=1): s.cid, s.size, s.dens, s.ssaa = cid, size, dens, ssaa; s.panels = {}; s.geo = []; s.sw = {}
    def panel(s, name, w, h, src, paint, k=1): """w,h metres; src: surface function(u, v) or raster source"""; s.panels[name] = dict(w=w * k, h=h * k, src=src, paint=paint); return name
    def swatch(s, col, rough=.5, metal=0): k = (col, rough, metal); s.sw.setdefault(k, len(s.sw)); return k
    def mesh(s, v, f, W, uv=None, panel=None, sw=None, mirror=True, cover=0, flat=False, name=''):
        """f: list of corner tuples or (n,4) array; uv: per corner, local 0..1 of the panel"""
        f = [tuple(int(i) for i in q) for q in f]; s.geo.append(dict(v=A_(v, float), f=f, W=W, uv=None if uv is None else A_(uv, float), panel=panel, sw=sw, mirror=mirror, cover=cover, flat=flat, name=name))
    def surface(s, name, surf, us, vs, wf, paint, size, closed=False, flip=False, mirror=True, cover=0, k=1, weld=None, panel=None):
        """tessellate surf at the given parameter values, texture from the same function"""
        us, vs = A_(us, float), A_(vs, float); U, V = np.meshgrid(us, vs); P = surf(U, V).reshape(-1, 3); q = grid_faces(len(us) - 1, len(vs) - 1, flip=flip); uv = np.stack([U.ravel(), V.ravel()], 1)[q].reshape(-1, 2); n = len(us)
        ix = np.arange(len(P))
        if closed: ix = np.where(ix % n == n - 1, ix - n + 1, ix)
        if weld is not None: _, a, b = np.unique(np.round(P / weld).astype(int), axis=0, return_index=True, return_inverse=True); ix = a[b.reshape(-1)][ix] if not closed else ix
        used, inv = np.unique(ix[q], return_inverse=True); q = inv.reshape(q.shape); P = P[used]
        fs, uvs = [], []
        for a, b in zip(q, uv.reshape(-1, 4, 2)):
            k2 = [i for i in range(4) if a[i] != a[i - 1]]
            if len(k2) >= 3: fs.append(tuple(a[k2])); uvs += [b[i] for i in k2]
        if panel is None: s.panel(name, *size, surf, paint, k)
        s.mesh(P, fs, wf(P), uvs, panel or name, mirror=mirror, cover=cover, name=name); return P
    def layout(s):
        pad = 6; R = []
        for n, p in s.panels.items(): R.append([n, p['w'], p['h']])
        def fit(k):
            q = sorted([(n, max(6, round(w * k)), max(6, round(h * k))) for n, w, h in R], key=lambda r: -r[2]); sky = [(0, s.size, 0)]; o = {}
            if s.sw: q.append(('_sw', min(s.size - pad, 12 * len(s.sw)), 12))
            for n, w, h in q:
                w2, h2 = w + pad, h + pad; best = None
                for i in range(len(sky)): # skyline, bottom-left
                    x = sky[i][0]; y = 0; r = w2; j = i
                    if x + w2 > s.size: continue
                    while r > 0: y = max(y, sky[j][2]); r -= sky[j][1] - (x - sky[j][0] if j == i else 0); j += 1
                    if y + h2 <= s.size and (best is None or y < best[1]): best = (x, y)
                if best is None: return None
                x, y = best; o[n] = (x + pad // 2, y + pad // 2, w, h); new = []
                for a, b, c in sky:
                    if a + b <= x or a >= x + w2: new.append((a, b, c)); continue
                    if a < x: new.append((a, x - a, c))
                    if a + b > x + w2: new.append((x + w2, a + b - x - w2, c))
                new.append((x, w2, y + h2)); sky = sorted(new)
            return o
        k = s.dens * 1.6
        while (o := fit(k)) is None: k *= .97
        s.rect = o; print('ATLAS', s.cid, 'px/m', int(k), 'fill', round(sum(r[2] * r[3] for r in o.values()) / s.size ** 2, 2)); return o
    def paint(s):
        N = s.size; K = s.ssaa; M = N * K; col = np.full((M, M, 3), .3, np.float32); nor = np.zeros((M, M, 3), np.float32); nor[..., 2] = 1; rg = np.full((M, M), .7, np.float32); mt = np.zeros((M, M), np.float32); cav = np.ones((M, M), np.float32); mask = np.zeros((M, M), bool); tn = np.zeros((M, M), np.float32)
        for n, p in s.panels.items():
            x, y, w, h = [q * K for q in s.rect[n]]; U, V = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h)
            if callable(p['src']): t = Tx(p['src'](U, V), U, V, np.ones((h, w), bool))
            else: P, ok, at = p['src'].raster(w, h); t = Tx(P, U, V, ok, at)
            c, hh, r, m, *k = p['paint'](t); c = np.broadcast_to(c, (h, w, 3)); hh = np.broadcast_to(hh, (h, w)).astype(np.float32); q = np.s_[y:y + h, x:x + w]
            rad = max(1, round(.0035 / max(1e-5, np.median(1 / np.maximum(np.minimum(t.gu, t.gv), 1))))); ca = np.clip(1 + (hh - blur(hh, min(rad, min(h, w) // 3))) * 320, .45, 1.06)
            col[q] = c; nor[q] = t.normal(hh); rg[q] = np.broadcast_to(r, (h, w)); mt[q] = np.broadcast_to(m, (h, w)); cav[q] = ca; mask[q] = t.ok; tn[q] = np.broadcast_to(k[0], (h, w)) if k else 0
        for (c, r, m), i in s.sw.items(): x, y, *_ = s.rect['_sw']; q = np.s_[(y) * K:(y + 12) * K, (x + 12 * i) * K:(x + 12 * i + 12) * K]; col[q] = hexc(c); rg[q] = r; mt[q] = m; mask[q] = True
        if K > 1: # box filter
            f = lambda a: a.reshape(N, K, N, K, *a.shape[2:]).mean((1, 3)); col, nor, rg, mt, cav, tn, mask = f(col), unit(f(nor)), f(rg), f(mt), f(cav), f(tn), f(mask.astype(np.float32)) > .5
        L = [col, nor, rg[..., None], mt[..., None], cav[..., None], tn[..., None]]; # tn: how much of the game's tint a texel takes
        s.L = [a if a.shape[-1] == 3 else a[..., 0] for a in dilate(L, mask, 5)]
    def build(s, side_only=False, geo=None):
        """merged mesh objects; side_only: left side + singles, for baking"""
        out = []; st = {}
        for g in s.geo if geo is None else geo:
            for mir in ((0,) if side_only or not g['mirror'] else (0, 1)):
                b = st.setdefault(0 if side_only else g['cover'], dict(v=[], W=[], f=[], uv=[], n=0, flat=[])); v = g['v'].copy(); W = g['W']; f = g['f']; m = len(b['f'])
                if g['uv'] is not None: # panel: one name, or one per face
                    R = np.array([s.rect[g['panel']]] * sum(map(len, f)) if isinstance(g['panel'], str) else [s.rect[p] for p, q in zip(g['panel'], f) for _ in q], float); e = .35; uv = (R[:, :2] + np.clip(g['uv'] * R[:, 2:], e, R[:, 2:] - e)) / s.size
                else: x, y, *_ = s.rect['_sw']; uv = np.tile([(x + 12 * s.sw[g['sw']] + 6) / s.size, (y + 6) / s.size], (sum(map(len, f)), 1))
                if mir:
                    v[:, 0] *= -1; W = mirror_w(W); o = 0; u2 = []
                    for q in f: u2.append(uv[o:o + len(q)][::-1]); o += len(q)
                    uv = np.concatenate(u2); f = [q[::-1] for q in f]
                b['v'].append(v); b['W'].append(W); b['f'] += [tuple(i + b['n'] for i in q) for q in f]; b['uv'].append(uv); b['n'] += len(v); b['flat'] += [not g['flat']] * len(f)
        for c, b in st.items():
            o = mesh_obj('gear' + (str(c) if c else ''), np.concatenate(b['v']), np.array([i for q in b['f'] for i in q]), np.array([len(q) for q in b['f']]), np.concatenate(b['uv'])); 
            if len(o.data.polygons) == len(b['flat']): o.data.polygons.foreach_set('use_smooth', np.array(b['flat'], bool))
            else: print('WARN dropped faces', len(b['flat']) - len(o.data.polygons))
            o['c'] = c; out.append((o, np.concatenate(b['W'])))
        return out
    def ao(s, dist=.03, samples=48, groups=None):
        """groups: lists of geometry baked one after the other into the same image, so that they do not darken each other"""
        S = bpy.context.scene; wd = bpy.data.worlds.new('w'); S.world = wd; wd.light_settings.distance = dist; S.cycles.samples = samples; S.cycles.use_denoising = False
        im = bpy.data.images.new('ao', s.size, s.size, float_buffer=True); m = bpy.data.materials.new('m'); m.use_nodes = True; n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = im; m.node_tree.nodes.active = n; S.render.bake.margin = 5; S.render.bake.margin_type = 'EXTEND'; S.render.bake.use_clear = False
        for geo in groups or [s.geo]:
            o = s.build(True, geo)[0][0]; o.data.materials.append(m)
            for q in bpy.context.selected_objects: q.select_set(False)
            o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type='AO'); bpy.data.objects.remove(o)
        a = np.empty(s.size ** 2 * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(s.size, s.size, 4)[..., 0]
        use = {}; [use.__setitem__(q, use.get(q, 0) + 1) for g in s.geo if g['uv'] is not None for q in ({g['panel']} if isinstance(g['panel'], str) else set(g['panel']))]
        for n, (x, y, w, h) in s.rect.items(): # texels shared by several surfaces cannot hold one surface's occlusion
            lo = 1. if n == '_sw' or use.get(n, 0) > 1 else s.panels[n].get('aomin', 0); q = np.s_[max(y - 3, 0):y + h + 3, max(x - 3, 0):x + w + 3]; a[q] = np.maximum(a[q], lo)
        return a
    def save(s, preview=False):
        s.layout(); s.paint(); col, nor, rg, mt, cav, _ = s.L; ao = s.ao() if not preview else np.ones((s.size, s.size), np.float32); ao = np.clip(blur(ao, 1), 0, 1); d = f'{SRC}/parts/{s.cid}'; os.makedirs(d, exist_ok=True)
        dk = .62 + .38 * ao; col = np.clip(col * (dk ** .8 * (.55 + .45 * cav))[..., None], 0, 1); png(f'{d}/gear_color.png', col); png(f'{d}/gear_normal.png', nor * .5 + .5); png(f'{d}/gear_orm.png', np.concatenate([np.clip((ao * np.minimum(cav, 1))[..., None], 0, 1), np.clip(rg, .04, 1)[..., None], np.clip(mt, 0, 1)[..., None]], -1))
        for o, W in s.build():
            W = np.where(W < .004, 0, W); q = np.sort(W, 1)[:, -4][:, None]; W = np.where(W < q, 0, W); W /= W.sum(1, keepdims=True); X.give_weights(o, W); c = o['c']; del o['c']; o['kind'] = 'gear'; o['tex'] = 'gear'; o['texsize'] = s.size
            if c == 0: o['nocover'] = 1
            if c == 1: o['poke'] = .026; o['near'] = .16
            if c == 2: o['near'] = .02; o['poke'] = .013
            print('GEAR', s.cid, o.name, 'verts', len(o.data.vertices), 'faces', len(o.data.polygons))
        for o in list(bpy.data.objects):
            if 'kind' not in o.keys(): bpy.data.objects.remove(o)
        for im in list(bpy.data.images): bpy.data.images.remove(im)
        bpy.ops.wm.save_as_mainfile(filepath=f'{d}/gear.blend', compress=True); b = f'{d}/gear.blend1'; os.path.exists(b) and os.remove(b)
def dilate(L, mask, it):
    A = np.concatenate(L, -1).copy(); m = mask.copy(); cut = np.cumsum([a.shape[-1] for a in L])[:-1]
    for _ in range(it):
        s = np.zeros_like(A); n = np.zeros(m.shape, np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)): q = np.roll(m, (dy, dx), (0, 1)); s += np.roll(A, (dy, dx), (0, 1)) * q[..., None]; n += q
        k = ~m & (n > 0); A[k] = s[k] / n[k][:, None]; m |= k
    return np.split(A, cut, -1)
class Raster:
    """texel source for an arbitrary mesh with its own UVs (gloves): interpolates per-vertex attributes"""
    def __init__(s, v, f, uv, at): s.v, s.f, s.uv, s.at = v, f, uv, at
    def raster(s, w, h):
        ks = list(s.at); D = np.concatenate([s.v] + [s.at[k][:, None] for k in ks], 1); B = np.zeros((h, w, D.shape[1]), np.float32); m = np.zeros((h, w), bool); o = 0
        for q in s.f:
            c = s.uv[o:o + len(q)] * [w, h] - .5; o += len(q)
            for t in range(1, len(q) - 1):
                p = c[[0, t, t + 1]]; d = D[[q[0], q[t], q[t + 1]]]; x0, y0 = np.maximum(np.floor(p.min(0)).astype(int) - 1, 0); x1, y1 = np.minimum(np.ceil(p.max(0)).astype(int) + 2, (w, h)); X_, Y_ = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1)); a, b = p[1] - p[0], p[2] - p[0]; k = a[0] * b[1] - a[1] * b[0]
                if abs(k) < 1e-9: continue
                u = ((X_ - p[0, 0]) * b[1] - (Y_ - p[0, 1]) * b[0]) / k; g = ((Y_ - p[0, 1]) * a[0] - (X_ - p[0, 0]) * a[1]) / k; i = (u >= -.02) & (g >= -.02) & (u + g <= 1.02); B[Y_[i], X_[i]] = d[0] + u[i][:, None] * (d[1] - d[0]) + g[i][:, None] * (d[2] - d[0]); m[Y_[i], X_[i]] = True
        L = dilate([B[..., :3], B[..., 3:]] if len(ks) else [B[..., :3]], m, 4); return L[0], m, {k: L[1][..., i] for i, k in enumerate(ks)}
def ribbon(path, nrm, width, thick, taper=0, n=None):
    """flat closed strip (4-sided) along path; → v, f, uv (u along, v across)"""
    p = A_(path, float); T = unit(np.gradient(p, axis=0)); N = unit(nrm - T * (nrm * T).sum(1, keepdims=True)); S = np.cross(T, N); w = np.full(len(p), width / 2) if np.isscalar(width) else A_(width) / 2; w = w[:, None]; h = thick / 2; n = len(p)
    v = np.stack([p - S * w, p + N * h - S * w * .55, p + N * h + S * w * .55, p + S * w, p - N * h], 1).reshape(-1, 3); K = 5; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; f, uv = [], []; vc = [0, .25, .75, 1, .5]
    for i in range(n - 1):
        for k in range(K): a, b = i * K + k, i * K + (k + 1) % K; f.append((a, b, b + K, a + K)); uv += [(s[i], vc[k]), (s[i], vc[(k + 1) % K]), (s[i + 1], vc[(k + 1) % K]), (s[i + 1], vc[k])]
    f.append(tuple(range(K))[::-1]); uv += [(0, vc[k]) for k in range(K)][::-1]; f.append(tuple((n - 1) * K + k for k in range(K))); uv += [(s[-1], vc[k]) for k in range(K)]; return v, f, A_(uv)
def tube(path, r, k=6, up=None, closed=False, caps=True):
    p = A_(path, float); n = len(p); T = unit((np.roll(p, -1, 0) - np.roll(p, 1, 0)) if closed else np.gradient(p, axis=0)); r = np.broadcast_to(r, (n,)); N = np.zeros_like(p); a = A_(up if up is not None else (.123, .456, .88)); N[0] = unit(a - T[0] * (a @ T[0]))
    for i in range(1, n): N[i] = unit(N[i - 1] - T[i] * (N[i - 1] @ T[i]))
    B = np.cross(T, N); t = np.arange(k) / k * 2 * np.pi; v = (p[:, None] + r[:, None, None] * (np.cos(t)[None, :, None] * N[:, None] + np.sin(t)[None, :, None] * B[:, None])).reshape(-1, 3); f = []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        for q in range(k): f.append((i * k + q, i * k + (q + 1) % k, j * k + (q + 1) % k, j * k + q))
    if caps and not closed: f += [tuple(range(k))[::-1], tuple((n - 1) * k + q for q in range(k))]
    return v, f
def lathe(c, ax, ref, prof, k=16, cap0=False, cap1=False):
    """profile [(radius, height)] around ax"""
    ax = unit(A_(ax, float)); ref = unit(ref - ax * (A_(ref) @ ax)); b = np.cross(ax, ref); t = np.arange(k) / k * 2 * np.pi; d = np.cos(t)[:, None] * ref + np.sin(t)[:, None] * b; v = np.concatenate([c + r * d + ax * h for r, h in prof]); f = [(i * k + q, i * k + (q + 1) % k, (i + 1) * k + (q + 1) % k, (i + 1) * k + q) for i in range(len(prof) - 1) for q in range(k)]
    if cap0: f.append(tuple(range(k))[::-1])
    if cap1: f.append(tuple((len(prof) - 1) * k + q for q in range(k)))
    return v, f
