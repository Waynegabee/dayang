# Shoes: one last (outline + ridge + back seam) lofted into the upper, separate sole, tongue, laces. Left foot, mirrored later.
# Local units: centimetres in the tables; x is measured from X0 (+ = outside of the left foot), F = forward (−y).
from gearkit import *
X0 = .147
LAT = [(.8, 19.5), (3.2, 17.3), (4.5, 14.2), (5.35, 11.2), (5.4, 8.3), (4.9, 5.4), (4.5, 2.5), (4.5, -.5), (4.3, -3.4), (3.3, -5.8)]
MED = [(-1.1, -6.1), (-2.4, -3.6), (-2.9, -.5), (-3.2, 2.5), (-3.8, 5.2), (-4.8, 8), (-5.7, 10.8), (-6.0, 13.5), (-5.8, 16.2), (-4.5, 18.7)]
def outline(toe=0., narrow=1.0, tip=(-1.9, 20.2), heel=(1.2, -7.2)):
    """-> lateral, medial curves tip → heel, 200 points each (m); toe: extra length of a pointed toe in cm"""
    p = [tip] + LAT + [heel] + MED; p = A_(p, float); f = np.clip((p[:, 1] - 11) / 9, 0, 1); p[:, 1] += toe * f; p[:, 0] = -1.6 * f + (p[:, 0] + 1.6 * f) * (1 - (1 - narrow) * f) if narrow != 1 else p[:, 0]
    n = len(p); q = []
    for i in range(n):
        a, b, c, d = p[i - 1], p[i], p[(i + 1) % n], p[(i + 2) % n]; t = (np.arange(24) / 24)[:, None]; q.append(b + .5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a))))
    q = smooth_closed(np.concatenate(q), 30) / 100; k = 24 * (len(LAT) + 1); return resample(q[:k + 1], 200), resample(np.vstack([q[k:], q[:1]])[::-1], 200)
class Shoe:
    def __init__(s, body, st, zt, back, zf, toe=0, narrow=1, slot=None, us=.066, roll=.004, dip=0, fat=.004, shaft=None, margin=.004, scale=1.0):
        """st: stations (v, q, ridge x, F, z [cm], half width [cm] or 0, squareness); q ≤ 1 runs along the outline, 1..2 up the back seam to zt; back: [(z, F)]; zf(F): height of the feather line"""
        s.L, s.M = outline(toe, narrow); s.st = A_(st, float); s.zt, s.back, s.zf, s.slot, s.us, s.roll, s.dip, s.shaft, s.margin = zt, A_(back, float), zf, slot, us, roll, dip, shaft, margin; s.vr = .94 if roll else 1; s.toe = toe
    def path(s, which, t): i = np.clip(t, 0, 1) * 199; return np.stack([np.interp(i, np.arange(200), which[:, k]) for k in (0, 1)], -1)
    def body(s, U, v):
        T = s.st; k = cubic(T[:, 0], T[:, 1:], v); q = k[..., 0]; R = k[..., 1:4] / 100; w = k[..., 4] / 100; p = k[..., 5]; a = s.path(s.L, q); b = s.path(s.M, q); up = np.clip(q - 1, 0, 1); zh = s.zf(-.071)
        zb = lerp(zh, s.zt, up); fb = np.interp(zb * 100, s.back[:, 0], s.back[:, 1]) / 100; xb = np.interp(zb * 100, s.back[:, 0], s.back[:, 2]) / 100; k = (q > 1)[..., None]; bk = np.stack([xb, fb], -1); j = ss(1, 1.12, q)[..., None]; a = np.where(k, lerp(s.L[-1] + (bk - s.L[-1]) * 1, bk, j), a); b = np.where(k, a, b)
        za = np.where(q > 1, zb, s.zf(a[..., 1])); zm = np.where(q > 1, zb, s.zf(b[..., 1])); A = np.concatenate([a, za[..., None]], -1); B = np.concatenate([b, zm[..., None]], -1); mid = (A + B) / 2; ch = A - B; hw = np.linalg.norm(ch, axis=-1) / 2; w = np.maximum(w, hw * 1.012 + 1e-6); d = unit(ch + np.array([.006, 0, 0])); C = np.stack([R[..., 0], R[..., 1], R[..., 2]], -1); C[..., 2] = np.where(v <= 0, zm, C[..., 2])
        al = np.pi - np.arcsin(np.clip((hw + 1e-6) / w, 0, 1)); ph = al * (2 * U - 1); H = 1 / (1 - np.cos(al)); sn, cs = np.sin(ph), np.cos(ph); x = np.sign(-sn) * np.abs(sn) ** p; c2 = np.sign(cs) * np.abs(cs) ** (.5 + .5 * p); h = H * (c2 - np.cos(al)); h = np.clip(h, -.02, 1.001); P = mid + (C - mid) * h[..., None] + d * (x * w)[..., None]
        for sg, E, m in ((-1, A, U < .5), (1, B, U > .5)): e = E - (mid + d * (-sg * np.sin(al) ** p * w)[..., None]); g = (np.clip(np.abs(2 * U - 1), 0, 1) ** 8) * m; P = P + e * g[..., None]
        if s.dip: P[..., 2] -= s.dip * np.sin(ph) ** 2 * ss(.6, 1, v) * (np.abs(ph) > .5)
        return P
    def up(s, U, V):
        """upper with the lacing slot pressed in and the rolled collar; (x, y, z)"""
        U, V = np.broadcast_arrays(A_(U, float), A_(V, float)); v = np.minimum(V / s.vr, 1); P = s.body(U, v)
        if s.slot is not None: e = 1e-3; g = lambda a, b: s.body(np.clip(U + a, 0, 1), np.clip(v + b, 0, 1)); n = unit(np.cross(g(0, e) - g(0, -e), g(e, 0) - g(-e, 0))); k = (1 - ss(s.us, s.us + .012, np.abs(U - .5))) * ss(s.slot, s.slot + .02, v); P = P - n * (.0032 * k)[..., None]
        if s.roll:
            t = np.clip((V - s.vr) / (1 - s.vr), 0, 1); c = s.body(np.array([0, .25, .5, .75]), np.ones(4)).mean(0); n = P - c; n[..., 2] = 0; n = unit(n); a = np.minimum(t / .6, 1) * np.pi; P = P - n * ((1 - np.cos(a)) * s.roll * .55)[..., None]; P[..., 2] += np.sin(a) * s.roll * .7 - ss(.6, 1, t) * .02
        return np.stack([P[..., 0] + X0, -P[..., 1], P[..., 2]], -1)
    def outer(s, u, v):
        """the upper without the pressed-in slot, for things that lie on top"""
        a, s.slot = s.slot, None; P = s.up(u, v); s.slot = a; return P
    def nrm(s, u, v, e=2e-3): f = lambda a, b: s.up(np.clip(u + a, 0, 1), np.clip(v + b, 0, 1)); return unit(np.cross(f(0, e) - f(0, -e), f(e, 0) - f(-e, 0)))
    def rows(s, vm):
        """v rows, denser where the sections swing round the heel"""
        q = np.linspace(0, 1, 2001); r = cubic(s.st[:, 0], s.st[:, 1], q); a = np.interp([.88, .94, .98, 1.02, 1.07, 1.14, 1.24, 1.38], np.maximum.accumulate(r), q); vm = np.unique(np.r_[vm, a]); k = np.r_[True, np.diff(vm) > .006]; return vm[k]
    def edge(s, t, off):
        """outline point by perimeter parameter t: 0 tip → .5 heel (outside) → 1 tip (inside), pushed out by off"""
        t = A_(t, float); f = lambda t: np.where((t % 1 < .5)[..., None], s.path(s.L, np.minimum((t % 1) * 2, 1)), s.path(s.M, np.clip(2 - (t % 1) * 2, 0, 1))); T = unit(f(t + .004) - f(t - .004)); n = np.stack([-T[..., 1], T[..., 0]], -1); return f(t) + n * A_(off)[..., None]
def wf_shoe(tall=False):
    def f(P):
        F = -P[:, 1]; z = P[:, 2]; W = np.zeros((len(P), len(BONES))); t = ss(.082, .134, F) * (1 - ss(.075, .10, z)); s = ss(.078, .150, z - .30 * np.clip(F - .005, 0, .1)); W[:, BI['toeL']] = t * (1 - s); W[:, BI['shinL']] = s; W[:, BI['footL']] = (1 - t) * (1 - s); return W
    return f
def spring(F, h=.012, a=.115, b=.205): return h * np.clip((F - a) / (b - a), 0, 1.2) ** 2
def sole(g, S, name, zb, rows, paint, bpaint, n=56, k=.62, hue=None, wf=None, bk=.8):
    """side wall: rows = [(outward offset, height fraction)], bottom face closes it"""
    r = A_(rows, float); m = len(r) - 1
    def side(u, v): i = v * m; o = np.interp(i, np.arange(m + 1), r[:, 0]); h = np.interp(i, np.arange(m + 1), r[:, 1]); p = S.edge(u, o); f = np.clip(p[..., 1], -.073, None); b = zb(f); return np.stack([p[..., 0] + X0, -p[..., 1], b + (S.zf(f) - b) * h], -1)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(side(np.full(m + 1, .3), np.arange(m + 1) / m), axis=0), axis=1))]
    g.surface(name + '_side', side, np.linspace(0, 1, n + 1), np.arange(m + 1) / m, wf or wf_shoe(), paint, (.74, max(L[-1], .02)), closed=True, k=1, cover=1); g.panels[name + '_side']['w'] *= k
    def bot(u, v): t = v * .5; a = S.edge(np.clip(t, 1e-3, .4999), r[0, 0]); b = S.edge(np.clip(1 - t, .5001, .999), r[0, 0]); p = a + (b - a) * u[..., None]; return np.stack([p[..., 0] + X0, -p[..., 1], zb(p[..., 1]) + (S.zf(p[..., 1]) - zb(p[..., 1])) * r[0, 1]], -1)
    g.surface(name + '_bot', bot, np.linspace(0, 1, 5), np.linspace(0, 1, n // 2 + 1), wf or wf_shoe(), bpaint, (.1, .28), cover=1, k=bk)
def laces(g, S, vs, us=None, w=.0065, th=.0016, col='lace', bow=True, bv=None, lift=.0, size=1.0, tails=1.0):
    us = us or S.us + .022; E = lambda sd, v: S.up(.5 + sd * us, v * S.vr); N = lambda sd, v: S.nrm(.5 + sd * us, v * S.vr); wf = wf_shoe(); out = []; e = []
    def bar(sa, va, sb, vb, up):
        t = np.linspace(0, 1, 8); u = .5 + us * (sa + (sb - sa) * t); v = (va + (vb - va) * t) * S.vr; p = S.outer(u, v); n = S.nrm(u, v); k = ss(0, .1, t) * ss(1, .9, t); n = unit(S.nrm(np.full(8, .5), v) * .5 + n); out.append(ribbon(p + n * (-.0014 + k * (.0032 + up))[:, None], n, w, th))
    for i, v in enumerate(vs):
        for sd in (-1, 1): e.append(E(sd, v))
        if i == 0: bar(-1, v, 1, v, .0002)
        if i + 1 < len(vs):
            for sd in (-1, 1): bar(sd, v, -sd, vs[i + 1], .0003 + (.0013 if sd > 0 else 0))
    if bow:
        v = (bv or vs[-1]) * S.vr; c = S.outer(np.float64(.5), np.float64(v)); n = S.nrm(np.float64(.5), v); up = unit(S.up(.5, min(v + .02, 1)) - S.up(.5, v - .02)); sd = unit(np.cross(up, n)); c = c + n * (.0065 + lift)
        for q in (-1, 1):
            q2 = A_([(0, 0, 0), (1.5, .55, .5), (3.1, .35, .75), (3.9, -.55, .55), (3.2, -1.25, .25), (1.6, -.75, .15), (0, 0, 0)]) * size / 100; p = resample(q2, 13); p = smooth_open(p, 2); p = c + sd * p[:, :1] * q + up * p[:, 1:2] + n * p[:, 2:]; ro = unit(n + up * .35); out.append(ribbon(p, np.tile(ro, (13, 1)), w * 1.1, th))
            q2 = A_([(0, 0, 0), (.9, -.9, .25), (1.9, -2.3, -.1), (2.5, -3.9, -.75)]) * [size, tails, size] / 100; p = smooth_open(resample(q2, 8), 1); p = c + sd * p[:, :1] * q + up * p[:, 1:2] + n * p[:, 2:]; out.append(ribbon(p, np.tile(n, (8, 1)), w, th))
        kv, kf = lathe(c + n * .0004, sd, n, [(.001, -.0052), (.0034, -.004), (.0042, 0), (.0034, .004), (.001, .0052)], 8, True, True); g.mesh(kv, kf, wf(kv), [(.5, .5)] * sum(map(len, kf)), col, cover=0)
    for v, f, uv in out: uv[:, 0] = np.clip(.02 + uv[:, 0] / .16, 0, .98); g.mesh(v, f, wf(v), uv, col, cover=0)
    return A_(e)
def smooth_open(p, it):
    p = p.copy()
    for _ in range(it): p[1:-1] = p[1:-1] * .5 + (p[:-2] + p[2:]) * .25
    return p
def lace_paint(col, col2=None):
    c0 = hexc(col); c1 = hexc(col2) if col2 else c0
    def f(t):
        x = t.U * .16; y = (t.V - .5) * .0065; w = np.sin(x / .0011 * np.pi + np.abs(y) * 2400) * .5 + .5; n = fbm(t.P * 0 + np.stack([x, y, x * 0], -1), 220, 2); return (c0 * (.84 + .16 * w[..., None]) * (.9 + .2 * n[..., None])), w * .0002, .86, 0
    return f
def flat_src(w, h): return lambda u, v: np.stack([u * w, v * h, u * 0], -1)
def tongue(g, S, paint, v0=.8, h=.028, w=None, lift=.0008, lean=.12, wf=None):
    """padded flap standing above the collar in front of the ankle"""
    us = (w or S.us) * 1.06; a = v0 * S.vr
    def f(u, v):
        t = v * 1.0; body = S.up(.5 + (u - .5) * -2 * us, np.minimum(a + (S.vr - .003 - a) * np.minimum(t / .45, 1), S.vr)); n = S.nrm(.5 + (u - .5) * -2 * us, np.full(u.shape, a)); k = np.clip((t - .45) / .55, 0, 1); up = unit(S.up(.5, S.vr * .985) - S.up(.5, S.vr * .9)); nn = S.nrm(np.float64(.5), S.vr * .95); r = (1 - .34 * np.clip(k, 0, 1) ** 2 * (np.abs(2 * u - 1) ** 3)); return body + n * (lift + .0012) + up * (k * h * r)[..., None] + nn * (lean * h * k ** 1.5 + .001 * np.cos((u - .5) * 2.6))[..., None]
    def both(u, v): # front, over the edge, back
        t = np.where(v < .5, v * 2, 2 - v * 2); P = f(u, t); n = S.nrm(np.float64(.5), S.vr * .95); return P - n * (np.where(v < .5, 0, 1) * .004 * ss(0, .1, v - .5) + .0)[..., None]
    g.surface('tongue', both, np.linspace(0, 1, 6), [0, .12, .25, .38, .47, .5, .53, .62, .75], wf or wf_shoe(), paint, (.036, h * 3.4), cover=0)
