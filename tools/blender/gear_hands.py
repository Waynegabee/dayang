# Gloves (from the hand mesh itself, so they close like the hand does) and hand wraps (a wound strip on the taut section of the hand).
from gear_mats import *
D_ = np.array([Q, 0, -Q]); N_ = np.array([-Q, 0, -Q]); Z_ = np.array([0, -1., 0]) # left hand in bind pose: along the arm, out of the palm, to the thumb
def vnormals(v, f):
    n = np.zeros_like(v); 
    for q in f: p = v[list(q)]; n[list(q)] += np.cross(p[2] - p[0], p[-1] - p[1])
    return unit(n)
class Hand:
    def __init__(s, b, smooth_it=3):
        d = base(b['t']); s.b = b; v, W, J = b['v'], b['W'], b['J']; sv = setverts(); st = np.r_[0, np.cumsum(d['lo_l'])]; ids = [i for i in range(len(d['lo_l'])) if d['lo_s'][i] == 9 or 64 <= d['lo_s'][i] <= 83]; F = [d['lo_f'][st[i]:st[i + 1]] for i in ids]; uv = np.concatenate([d['lo_uv'][st[i]:st[i + 1]] for i in ids]).astype(float)
        s.used, inv = np.unique(np.concatenate(F), return_inverse=True); o = 0; s.f = []
        for q in F: s.f.append(tuple(inv[o:o + len(q)])); o += len(q)
        s.v = v[s.used].copy(); s.W = W[s.used].copy(); s.uv = uv; s.H = J['handL']; s.J = J
        e = np.unique(np.sort(np.array([(q[i - 1], q[i]) for q in s.f for i in range(len(q))]), 1), axis=0); c = np.zeros((len(s.v), 2)); hist = {}
        for q in s.f:
            for i in range(len(q)): k = tuple(sorted((q[i - 1], q[i]))); hist[k] = hist.get(k, 0) + 1
        bd = np.array(sorted({i for k, n in hist.items() if n == 1 for i in k})); s.e = e; m = np.ones(len(s.v)); m[bd] = 0; s.bd = bd
        n0 = vnormals(s.v, s.f); a = s.v; x = smooth(a, e, smooth_it, .5, m); s.v = x + n0 * np.maximum(((a - x) * n0).sum(1), 0)[:, None] # nails and creases go, volume stays
        s.n = vnormals(s.v, s.f); s.isl = s.islands(); s.attrs()
    def attrs(s):
        J = s.J; n = len(s.v); s.fs = np.full(n, -1.); s.fi = np.full(n, -1); w = np.stack([sum(s.W[:, BI[f'{f}{i}L']] for i in (1, 2, 3)) for f in FING], 1); k = w.argmax(1); on = w.max(1) > .30
        for i, f in enumerate(FING):
            p = [J[f + '1L'], J[f + '2L'], J[f + '3L']]; m = on & (k == i); tip = s.v[m][np.argmax((s.v[m] - p[2]) @ unit(p[2] - p[1]))]; p.append(tip); best = np.full(m.sum(), 9.); q = s.v[m]; o = np.zeros(m.sum())
            for a in range(3): d = p[a + 1] - p[a]; t = ((q - p[a]) @ d) / (d @ d); tc = np.clip(t, -.6 if a == 0 else 0, 1); r = np.linalg.norm(q - p[a] - tc[:, None] * d, axis=1); g = r < best; o[g] = a + tc[g]; best[g] = r[g]
            s.fs[m] = o; s.fi[m] = i
        s.pn = s.n @ N_
    def islands(s):
        key = {}; par = list(range(len(s.f)))
        def fd(a):
            while par[a] != a: a = par[a]
            return a
        o = 0
        for i, q in enumerate(s.f):
            for j in range(len(q)):
                k = tuple(np.round(s.uv[o + j], 4)); 
                if k in key: par[fd(i)] = fd(key[k])
                else: key[k] = i
            o += len(q)
        r = np.array([fd(i) for i in range(len(s.f))]); u, c = np.unique(r, return_counts=True); return [r == x for x in u[np.argsort(-c)][:2]]
    def cut(s, fld, lip=.0011, deep=.003):
        """keep the part where fld < 0; the cut gets a rolled hem"""
        V = list(s.v); W = list(s.W); A = [list(s.fs), list(s.pn), list(s.fi)]; new = {}; F, U, I0 = [], [], []; o = 0; ce = []
        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in new: t = fld[k[0]] / (fld[k[0]] - fld[k[1]]); new[k] = len(V); V.append(lerp(V[k[0]], V[k[1]], t)); W.append(lerp(W[k[0]], W[k[1]], t)); [x.append(lerp(x[k[0]], x[k[1]], t)) for x in A]
            t = fld[a] / (fld[a] - fld[b]); return new[k], t
        for fi, q in enumerate(s.f):
            uv = s.uv[o:o + len(q)]; o += len(q); p, u, cutv = [], [], []
            for i in range(len(q)):
                a, b_ = q[i], q[(i + 1) % len(q)]
                if fld[a] < 0: p.append(a); u.append(uv[i])
                if (fld[a] < 0) != (fld[b_] < 0): m, t = mid(a, b_); p.append(m); u.append(lerp(uv[i], uv[(i + 1) % len(q)], t)); cutv.append((m, u[-1], fld[a] < 0))
            if len(p) > 2: F.append(tuple(p)); U += u; I0.append(fi)
            if len(cutv) == 2: x, y = cutv if cutv[0][2] else cutv[::-1]; ce.append((x, y, fi))
        s.v = A_(V); s.W = A_(W); s.fs, s.pn, s.fi = map(A_, A); s.n = vnormals(s.v, F); r1, r2 = {}, {}; v = list(s.v); w = list(s.W)
        for x, y, fi in ce:
            for m in (x[0], y[0]):
                if m not in r1: r1[m] = len(v); v.append(s.v[m] + s.n[m] * lip); w.append(s.W[m]); r2[m] = len(v); v.append(s.v[m] - s.n[m] * deep); w.append(s.W[m])
            a, b_ = x[0], y[0]; F += [(b_, a, r1[a], r1[b_]), (r1[b_], r1[a], r2[a], r2[b_])]; U += [y[1], x[1], x[1], y[1]] * 2; I0 += [fi, fi]
        n = len(v) - len(s.v); 
        for x in ('fs', 'pn', 'fi'): setattr(s, x, np.r_[getattr(s, x), np.zeros(n)])
        for m in r1: 
            for q in (r1[m], r2[m]): s.fs[q], s.pn[q], s.fi[q] = s.fs[m], s.pn[m], s.fi[m]
        s.v, s.W, s.f, s.uv = A_(v), A_(w), F, A_(U); s.isl = [k[A_(I0)] for k in s.isl]
    def emit(s, g, paint, cover=1, k=1.):
        """two texture panels: the back and the palm island of the body UV map"""
        o = np.r_[0, np.cumsum([len(q) for q in s.f])]; uv = s.uv.copy(); P = [None] * len(s.f); at = dict(fs=s.fs.astype(float), pn=s.pn, fi=s.fi.astype(float)); c = np.concatenate([np.full(len(q), i) for i, q in enumerate(s.f)]); L3 = np.median([np.linalg.norm(s.v[q[0]] - s.v[q[1]]) / max(1e-6, np.linalg.norm(s.uv[o[i]] - s.uv[o[i] + 1])) for i, q in enumerate(s.f[:300])])
        for n, m in enumerate(s.isl):
            q = m[c]; lo, hi = uv[q].min(0), uv[q].max(0); uv[q] = (uv[q] - lo) / (hi - lo); name = f'hand{n}'
            for i in np.where(m)[0]: P[i] = name
            g.panel(name, *((hi - lo) * L3), Raster(s.v, [s.f[i] for i in np.where(m)[0]], uv[q], at), paint, k)
        if all(P): g.mesh(s.v, s.f, s.W, uv, P, cover=cover, name='glove')
        else: raise RuntimeError('hand face without uv island')
def arm(b, thumb=None):
    """verts, weights, edges of the left forearm + hand; the thumb is left out, or kept up to `thumb` metres beyond its first knuckle"""
    v, W = b['v'], b['W']; sv = setverts(); d = base(b['t']); ids = np.concatenate([sv[i] for i in [12, 9] + list(range(64, 80)) + ([80, 81] if thumb is not None else [])]); m = np.zeros(len(v), bool); m[ids] = True
    if thumb is None: m &= ~(sum(W[:, BI[f'thb{i}L']] for i in (2, 3)) > .30)
    else: J = b['J']; m &= ~((sum(W[:, BI[f'thb{i}L']] for i in (1, 2, 3)) > .6) & ((v - J['thb2L']) @ unit(J['thb3L'] - J['thb2L']) > thumb))
    e = edges_of(d['lo_f'], d['lo_l']); return v, W, e[m[e].all(1)], m
def sleeve(b, t0, t1, n=8, M=40, sm=2, thumb=None): v, W, e, m = arm(b, thumb); ts = np.linspace(t0, t1, n); return Table(hulls(v, e, b['J']['handL'], D_, N_, ts, M, sm=sm), ts), (lambda P: near_w(v, W, P, 4, m))
def band(T, ctr, off, vs):
    """surface over a hull table: off(v') = outward offset, vs(v') = position on the table"""
    def f(u, v): t = vs(v); P = T(u, t); c = ctr + D_ * t[..., None]; n = P - c; n = unit(n - D_ * (n @ D_)[..., None]); return P + n * A_(off(v))[..., None]
    return f
def keyed(*k): k = A_(k, float); return lambda v: np.interp(v, k[:, 0], k[:, 1])
def hc(t, H): p = t.P - H; return p @ D_, p @ Z_, p @ N_
def knuckles(t, amp=.0012):
    h = 0
    for j, w in ((1., .16), (2., .2)):
        q = t.fs - j + (fbm(t.P, 140, 2) - .5) * .22; h = h + .55 * amp * np.cos(q / w * np.pi * 1.6) * np.exp(-(q / w) ** 2) * (t.fs > .2) * ss(.35, -.2, t.pn)
    return h
# ---------------------------------------------------------------- gloves
def rubber_glove(col, inner, dark):
    def f(g, b):
        h = Hand(b, 5); J, H = b['J'], h.H; h.v = h.v + h.n * (.0024 + .0012 * (h.fs < 0) * ss(-.03, .05, (h.v - H) @ D_))[:, None]
        def paint(t):
            m = rubber(t, col, .34); d, z, n = hc(t, H); palm = ss(-.05, .35, t.pn); m.h += (fbm(t.P * [1, 1, 1], 45, 2) - .5) * .0016 + knuckles(t, .0013) * (1 - palm * .4)
            m.h += crease(t, d - .055 + .4 * z, z, .007, 3, .0012) * palm + crease(t, d - .012, z, .009, 2.4, .0010)
            grip = np.maximum(np.cos((d + z) / .0052 * 2 * np.pi), np.cos((d - z) / .0052 * 2 * np.pi)); gz = palm * ss(.045, .06, d); m.h += gz * ss(.55, .9, grip) * .0007; m.mul(1 - .10 * gz * (1 - ss(.55, .9, grip)))
            fade = fbm(t.P, 30, 3); m.mix(.35 * ss(.52, .72, fade), '#d96a46', None, .5); m.mix(ss(2.2, 3, t.fs) * .3 + .25 * gz * fade, dark, None, .55); m.dirt(0.0); m.scuff('#e08a66', .4); return m.out()
        h.emit(g, paint, k=.9); T, wf = sleeve(b, -.135, .026, 9)
        off = keyed((0, .0020), (.06, .0060), (.12, .0066), (.18, .0052), (.45, .0060), (.80, .0095), (.84, .0098), (.87, .0128), (.90, .0142), (.94, .0118), (.96, .0100), (1, .0055)); pos = keyed((0, .020), (.12, .016), (.80, -.116), (.84, -.1205), (.87, -.1215), (.90, -.119), (.94, -.1165), (.96, -.1130), (1, -.095))
        def cp(t):
            m = rubber(t, col, .34); d, z, n = hc(t, H); m.h += (fbm(t.P, 28, 2) - .5) * .0030 + crease(t, d + .030, z, .010, 2.2, .0010); 
            for q in (-.098, -.104, -.110): m.h += .0012 * np.exp(-((d - q) / .0016) ** 2)
            m.mix(ss(.965, .985, t.V), inner, None, .9); m.mix(ss(.85, .88, t.V) * ss(.96, .94, t.V) * .35, '#e07a50'); m.mix(.3 * ss(.55, .75, fbm(t.P, 30, 3)), '#d96a46', None, .5); m.scuff('#e08a66', .4); return m.out()
        g.surface('cuff', band(T, H, off, pos), np.linspace(0, 1, 25), [0, .06, .12, .18, .32, .5, .68, .80, .84, .87, .90, .94, .96, 1], wf, cp, (.21, .14), closed=True, flip=True, cover=1)
    return f
def leather_glove(g, b):
    h = Hand(b, 4); J, H = b['J'], h.H; h.v = h.v + h.n * (.0014 + .0005 * (h.fs < 0))[:, None]; K = '#1b1717'
    kn = [J[f + '1L'] for f in FING[1:]]
    def paint(t):
        m = leather(t, '#211c1b', .36, 1., 1.2); d, z, n = hc(t, H); back = ss(.15, -.25, t.pn); m.h += knuckles(t, .0012) + (fbm(t.P * [1.6, 1, 1.6], 40, 2) - .5) * .0014
        sd = np.where(t.fs > -.2, t.pn, 1.); dd = t.dist(t.pn - .02); k = np.exp(-(dd / .0009) ** 2) * (d > -.03); m.h += -.0009 * k; m.mul(1 - .4 * k); st = stitch(np.abs(dd), d * 1.0 + z * .3, .0021, .0040, .0006) * (t.gu < 1e5); m.mix(st * .8, '#6a6260', .0004, .7)
        for i in range(3): # the three points on the back
            a = (kn[i] + kn[i + 1]) / 2 - H; za = a @ Z_; ln = z - lerp(za * .55, za, ss(.01, .1, d)); q = t.dist(ln); w = (d > .022) * (d < a @ D_ - .016) * back; m.h += w * (.0012 * np.exp(-(q / .0011) ** 2)); m.mix(w * stitch(np.abs(q), d, .0022, .0040, .0006), '#6a6260', .0003); m.mul(1 - w * .3 * np.exp(-((np.abs(q) - .0016) / .0007) ** 2))
        m.h += crease(t, d - .055 + .4 * z, z, .006, 3, .0011) * (1 - back) + crease(t, d - .010, z, .007, 3, .0014)
        wear = ss(.5, .8, fbm(t.P, 50, 3)) * (np.exp(-((t.fs - 1) / .22) ** 2) + np.exp(-((t.fs - .0) / .25) ** 2) * (t.fs > -.6) + .4 * ss(2.4, 3, t.fs)); m.mix(np.clip(wear, 0, 1) * .35, '#4b413d', None, .5); return m.out()
    h.emit(g, paint, k=.9); T, wf = sleeve(b, -.075, .030, 7)
    off = keyed((0, .0008), (.06, .0042), (.80, .0044), (.88, .0044), (.94, .0030), (1, .0)); pos = keyed((0, .019), (.06, .017), (.80, -.040), (.88, -.0425), (.94, -.0425), (1, -.034))
    def cp(t):
        m = leather(t, '#211c1b', .38, 1.); d, z, n = hc(t, H); a = np.minimum(np.abs(t.V - .12), np.abs(t.V - .74)) * .06; m.mix(stitch(a, t.um, 0, .004, .0006), '#6a6260', .0004); m.h += (fbm(t.P, 40, 2) - .5) * .0014
        sl = np.minimum(t.U, 1 - t.U) * .19; k = ss(.0045, .0035, sl) * (t.V > .3); m.mix(k, '#0c0a0a', -.0016, .9); e = np.exp(-((sl - .0058) / .0008) ** 2) * (t.V > .28); m.mix(e * .5, '#6a6260', .0003); m.mix(ss(.90, .93, t.V), '#3a1512', None, .8); return m.out()
    P = g.surface('cuff', band(T, H, off, pos), np.linspace(0, 1, 23), [0, .06, .2, .4, .6, .80, .88, .94, 1], wf, cp, (.19, .068), closed=True, flip=True, cover=1)
    c = band(T, H, off, pos)(np.float64(.035), np.float64(.5)); c2 = band(T, H, off, pos)(np.float64(.965), np.float64(.5)); n = unit(c - (H + D_ * -.012) - D_ * ((c - H - D_ * -.012) @ D_)); m_ = (c + c2) / 2; tan = unit(np.cross(n, D_)); q = [m_ + tan * a + n * .0006 for a in np.linspace(-.011, .011, 5)]; v, f, uv = ribbon(q, np.tile(n, (5, 1)), .010, .0022); g.mesh(v, f, wf(v), sw=g.swatch('#211c1b', .42), cover=0)
    v, f = lathe(m_ + tan * .005, n, D_, [(.0038, 0), (.0042, .0022), (.0034, .0030), (.0012, .0032)], 10, cap1=True); g.mesh(v, f, wf(v), sw=g.swatch('#e0a63c', .42, .5), cover=0)
def fingerless(g, b):
    h = Hand(b, 4); J, H = b['J'], h.H; cutat = np.array([1.62, 1.30, 1.30, 1.30, 1.30]); fld = np.where(h.fi >= 0, h.fs - cutat[np.maximum(h.fi, 0)], -1.); fld = np.where(np.abs(fld) < 1e-4, 1e-4, fld); h.v = h.v + h.n * (.0015 + .0005 * (h.fs < 0))[:, None]; h.cut(fld); kn = [J[f + '1L'] for f in FING[1:]]; K = '#26282b'
    def paint(t):
        m = leather(t, K, .55, 1., 1.1); d, z, n = hc(t, H); back = ss(.12, -.2, t.pn); palm = ss(.05, .3, t.pn); m.over(suede(t, '#33322f'), palm * .95); m.h += knuckles(t, .0010) + (fbm(t.P, 42, 2) - .5) * .0012
        dd = t.dist(t.pn - .02); k = np.exp(-(dd / .0009) ** 2); m.h -= .0008 * k; m.mul(1 - .35 * k); m.mix(stitch(np.abs(dd), d + z * .3, .0021, .0040, .0006) * .8, '#8d8a80', .0004)
        for i, p in enumerate(kn): # padded knuckles
            q = p - H; r = np.sqrt(((d - q @ D_ + .006) / .0150) ** 2 + ((z - q @ Z_) / .0088) ** 2 + 1e-9); e = t.dist(1 - r); k = ss(-.0004, .0006, e) * back; m.over(leather(t, '#1b1c1e', .42, .8), k); m.h += (.0030 * np.sqrt(np.clip(1 - r ** 2.4, 0, 1))) * back; m.mix(stitch(e, d + z, -.0016, .004, .0006) * back, '#8d8a80', .0003)
        for i in range(4): q = kn[i] - H; mr = (np.abs(((d - (q @ D_) + .034) / .0065) % 1 - .5) * .0065) ** 2 + (((z - q @ Z_ * .8) / .006 - np.round(np.clip((z - q @ Z_ * .8) / .006, -1, 1))) * .006) ** 2; w = back * (d > (q @ D_) - .062) * (d < (q @ D_) - .030) * (np.abs(z - q @ Z_ * .8) < .008); m.mix(w * ss(.0013, .0008, np.sqrt(mr)), '#070707', -.0009, .9)
        pad = 1 - np.sqrt(((d - .040) / .030) ** 2 + ((z + .022) / .017) ** 2); e = t.dist(pad); m.h += .0014 * ss(-.0005, .0006, e) * palm; m.mix(stitch(e, d + z, .002, .004, .0006) * palm, '#8d8a80', .0003)
        hem = np.where(t.fi >= -.5, (t.fs - np.where(t.fi < .5, 1.62, 1.30)) * .028, -1.); m.mix(stitch(hem, z + n + d, -.0030, .0036, .0006), '#8d8a80', .0003); wear = ss(.45, .75, fbm(t.P, 44, 3)); m.mix(wear * .30, '#5b5650', None, .8); m.scuff('#6d675f', .7); return m.out()
    h.emit(g, paint, cover=2, k=.9); T, wf = sleeve(b, -.050, .024, 6)
    off = keyed((0, .0016), (.08, .0032), (.90, .0036), (.96, .0030), (1, -.0005)); pos = keyed((0, .012), (.08, .010), (.90, -.030), (.96, -.0315), (1, -.030))
    def cp(t): d, z, n = hc(t, H); m = suede(t, '#1d1e20'); m.h += .0006 * np.cos(d / .0036 * 2 * np.pi); m.mul(.85 + .15 * np.cos(d / .0036 * 2 * np.pi)); m.mix(.3 * fbm(t.P, 40, 3), '#5b5650'); return m.out()
    g.surface('cuff', band(T, H, off, pos), np.linspace(0, 1, 23), [0, .08, .35, .62, .90, .96, 1], wf, cp, (.19, .05), closed=True, flip=True, cover=2, k=.7)
    vs = keyed((0, .0045), (1, -.0225)); so = keyed((0, .0034), (.06, .0058), (.94, .0058), (1, .0034)); B = band(T, H, so, vs)
    def sp(t):
        m = leather(t, '#1b1c1e', .5, .8); e = np.minimum(np.minimum(t.V, 1 - t.V) * .027, (1 - t.U) * .2); m.mix(stitch(e, t.um + t.vm, .0026, .004, .0006), '#8d8a80', .0004); k = ss(.80, .81, t.U); m.mix(k * .0, '#000000'); tab = ss(.86, .865, t.U) * ss(.985, .98, t.U) * ss(.14, .17, t.V) * ss(.86, .83, t.V); m.mix(tab, '#b85a1e', .0005, .8); return m.scuff('#6d675f', .5).out()
    g.surface('strap', lambda u, v: B(.40 + u * 1.10, v) + (lambda P: unit(P - (H + D_ * -.009)) * (.0016 * ss(.86, .92, u))[..., None])(B(.40 + u * 1.10, v)), np.linspace(0, 1, 25), [0, .06, .5, .94, 1], wf, sp, (.22, .032), flip=True, cover=0)
# ---------------------------------------------------------------- hand wraps
def wraps(col, edge, dirtc='#7a6a55', stripe=None, lift=.0034, thick=0., nth=13, low=-.013): # lift: headroom of the front edge over the knuckles; thick: extra cloth round the thumb; low: where that turn starts, from the second thumb joint
    def f(g, b):
        J, H = b['J'], b['J']['handL']; t1 = np.mean([(J[f + '1L'] - H) @ D_ for f in FING[1:]]) - .008; t0 = -.062; T, wf0 = sleeve(b, t0 - .004, t1 + .002, 18, 48, 2, .004); n = 10; p = (t1 - t0) / (n - .6); M_ = 20; rows = [(0, .0008), (.012, .0034), (.45, .0029), (.98, .0022), (1.25, .0014)]; V, F, U, off = [], [], [], 0; c0 = H; L = t1 - t0
        def wf(P):
            W = wf0(P); i = [BI[f'{f}{k}L'] for f in FING[1:] for k in (1, 2, 3)]; m = W[:, i].sum(1); W[:, i] *= .98; W[:, BI['handL']] += m * .02; return W # taut cloth lags a little behind the knuckles
        for k in range(n * M_ + 1): # wound from the knuckles' far end to the wrist, every turn over the one before
            th = k / M_; 
            for r, o in rows: t = np.clip(t0 - .6 * p + p * th + r * p - p * .4, t0, t1); P = T(np.float64(th), np.float64(t)); c = H + D_ * t; q = unit(P - c - D_ * ((P - c) @ D_)); V.append(P + q * (o + .0004 + lift * ss(t1 - .046, t1 - .014, t))); U.append((th, (t - t0) / L))
        R = len(rows)
        for k in range(n * M_):
            for r in range(R - 1):
                a, b_, c, d = k * R + r, (k + 1) * R + r, (k + 1) * R + r + 1, k * R + r + 1; pz = [V[i] for i in (a, b_, c, d)]
                if np.linalg.norm(np.cross(pz[2] - pz[0], pz[3] - pz[1])) < 1e-8: continue
                F.append((a, b_, c, d))
        uv = []
        for q in F: u = A_([U[i] for i in q]); u[:, 0] -= np.floor(u[:, 0].min() + 1e-6); uv += list(u)
        V = A_(V); src = lambda u, v: T(u, t0 + v * L)
        def cloth_(t, a, c, m=None):
            """gauze: a along the strip, c across (metres)"""
            w = np.cos(a / .0026 * 2 * np.pi) * np.cos(c / .0021 * np.pi) ; n_ = fbm(t.P, 90, 3); x = fbm(np.stack([a * 26, c * 160, a * 0], -1), 1, 2); q = M(t, hexc(col), w * .00016 + n_ * .0008 + (x - .5) * .0016, .95); return q.mul(.84 + .05 * w + .12 * n_ + .10 * (x - .5) * 2)
        def paint(t):
            per = .2; ph = (t.V * L + .6 * p + p * .4) / p - t.U; fr = ph % 1; m = cloth_(t, t.U * per, fr * p); nxt = 1 - fr; m.mul(1 - .42 * np.exp(-nxt * p / .0018)); m.mix(np.exp(-((fr * p - .0014) / .0008) ** 2) * .6, edge, .0003); m.c += (.05 * np.exp(-(fr * p / .0012) ** 2))[..., None]
            if stripe: m.mix(ss(.0005, .0002, np.abs(fr * p - .0045) - .0006) * .7, stripe)
            d = t.V * L + t0; n_ = fbm(t.P, 36, 3); m.mix(np.clip(ss(.55, .8, n_) * .34 + .30 * ss(t1 - .03, t1, d) * n_, 0, 1), dirtc, None, .97); return m.out()
        g.panel('wrap', .20, L, src, paint, .95); g.panels['wrap']['aomin'] = .85; g.mesh(V, F, wf(V), uv, 'wrap', cover=2)
        def sp(t): x = t.V * .034; m = cloth_(t, t.U * .16, x); e = np.minimum(x, .034 - x); m.mix(np.exp(-((e - .0014) / .0008) ** 2) * .6, edge, .0003); m.mul(1 - .12 * ss(.6, .8, fbm(t.P, 40, 2))); m.mix(.25 * ss(.5, .8, fbm(t.P, 36, 3)), dirtc); return m.out()
        g.panel('strip', .15, .034, src, sp, .9)
        def strip(pts, w, o, cut=(0, 1), n=11, lift=0): # a flat turn laid over the winding: pts = (u, t)
            c = resample(A_(pts) * [.2, 1], n); d = unit(np.gradient(c, axis=0)); s_ = np.stack([-d[:, 1], d[:, 0]], 1); prof = [(-1, o - .0016), (-.985, o), (-.5, o + .0004), (.0, o + .0005), (.5, o + .0004), (.985, o), (1, o - .0016)]; v, uv_ = [], []
            for i in range(n):
                for a, h in prof: h = h * min(1, .10 + .45 * i, .10 + .45 * (n - 1 - i)); q = c[i] + s_[i] * a * w / 2; t = np.clip(q[1], t0, t1 + .0015); P = T(np.float64(q[0] / .2), np.float64(t)); k = H + D_ * t; v.append(P + unit(P - k - D_ * ((P - k) @ D_)) * h); uv_.append((i / (n - 1), (a + 1) / 2))
            m = len(prof); fs = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)]; v = A_(v); g.mesh(v, fs, wf(v), [uv_[i] for q in fs for i in q], 'strip', cover=0)
        strip([(.24, .000), (.36, .022), (.50, .050), (.64, .076), (.80, t1 - .017)], .030, .0052); strip([(.76, .000), (.64, .022), (.50, .050), (.36, .076), (.20, t1 - .017)], .030, .0066)
        a, c = J['thb2L'], J['thb3L']; ax = unit(c - a); v, W = b['v'], b['W']; sv = setverts(); d = base(b['t']); m = np.zeros(len(v), bool); m[np.concatenate([sv[i] for i in (80, 81, 82)])] = True; e = edges_of(d['lo_f'], d['lo_l']); e = e[m[e].all(1)]; ts = np.linspace(low, .019, 7); X_ = Table(hulls(v, e, a, ax, N_, ts, 16, sm=1), ts); so = keyed((0, .0010), (.03, .0040), (.42, .0032), (.44, .0044), (.72, .0030), (.74, .0040), (.97, .0026), (1, -.0005))
        def th(u, v_): t = lerp(low, .019, v_); P = X_(u, t); k = a + ax * t[..., None]; q = P - k; return P + unit(q - ax * (q @ ax)[..., None]) * (so(v_) + thick * ss(0, .06, v_) * ss(1, .8, v_))[..., None]
        wt = lambda P: near_w(v, W, P, 4, m); g.surface('thumb', th, np.linspace(0, 1, nth), [0, .03, .42, .44, .72, .74, .97, 1], wt, None, None, closed=True, panel='strip', cover=2)
    return f
HANDS = dict(tuna=rubber_glove('#c94b2c', '#e8d9b8', '#8c2f1a'), landlord=leather_glove, wrench=fingerless, scale=wraps('#ded6c2', '#b9ae95'), ice=wraps('#eee8da', '#c5beae', '#8a7f70'), basil=wraps('#a5281b', '#c9604f', '#5a1a12'), drum=wraps('#b3262b', '#d1605f', '#5c1518'))
