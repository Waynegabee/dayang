# Painted materials: each returns [colour, height (m), roughness, metalness] for the texels of a panel; colours are sRGB.
from gearkit import *
NEUTRAL = '#cbcbcb' # linear 0.6, the grey a tinted surface is painted in
class M:
    def __init__(s, t, col, h=0., rough=.7, metal=0.): sh = t.U.shape; s.k = None; s.t = t; s.c = np.broadcast_to(col, sh + (3,)).astype(np.float32).copy(); s.h = np.broadcast_to(h, sh).astype(np.float32).copy(); s.r = np.broadcast_to(rough, sh).astype(np.float32).copy(); s.m = np.broadcast_to(metal, sh).astype(np.float32).copy()
    def tint(s): """the whole layer takes the colour chosen in the game; paint it with NEUTRAL"""; s.k = np.ones_like(s.h); return s
    def mix(s, k, col=None, h=None, rough=None, metal=None):
        k = np.broadcast_to(np.clip(k, 0, 1), s.h.shape); e = k[..., None]
        if col is not None and s.k is not None: s.k = s.k * (1 - np.clip(k, 0, 1))
        if col is not None: s.c = s.c * (1 - e) + (hexc(col) if isinstance(col, str) else A_(col)) * e
        if h is not None: s.h = s.h + h * k
        if rough is not None: s.r = s.r * (1 - k) + rough * k
        if metal is not None: s.m = s.m * (1 - k) + metal * k
        return s
    def mul(s, f): s.c = s.c * (f[..., None] if np.ndim(f) == 2 else f); return s
    def over(s, o, k): """layer o on top where k"""; k = np.clip(k, 0, 1); e = k[..., None]; s.k = None if s.k is None and o.k is None else (0 if s.k is None else s.k) * (1 - k) + (0 if o.k is None else o.k) * k; s.c = s.c * (1 - e) + o.c * e; s.h = s.h * (1 - k) + o.h * k; s.r = s.r * (1 - k) + o.r * k; s.m = s.m * (1 - k) + o.m * k; return s
    def seam(s, f, side=1, step=.0012, st=None, at=.0022, along=None, row2=0, dark=.35, w=.0007):
        """panel edge along f = 0: the side f·side > 0 lies on top; optional stitch rows in colour st"""
        d = s.t.dist(f) * side; k = ss(-w, w, d); s.h += step * k; s.mul(1 - dark * np.exp(-((d + w) / .0009) ** 2)); s.c += (.05 * np.exp(-((d - .0009) / .0006) ** 2))[..., None]
        if st is not None:
            al = along if along is not None else s.t.z + s.t.F
            for q in ([at, at + row2] if row2 else [at]): m = stitch(d, al, q); s.h -= .0004 * np.exp(-((d - q) / .0009) ** 2); s.mix(m * .9, st, .0005, .8)
        return d
    def dirt(s, amt=.5, z=.05, col='#4a4036'):
        t = s.t; n = fbm(t.P, 38, 3); k = amt * np.clip(ss(z, 0, t.z) * .75 + ss(.55, .8, n) * .4, 0, 1) * (.35 + .65 * n); s.mix(k, col, None, .9); return s
    def scuff(s, col, amt=.6, where=1.): n = ridge(s.t.P * [1, 1, 2.2], 120, 2); m = fbm(s.t.P, 45, 2); k = amt * ss(.86, .97, n) * ss(.52, .74, m) * where * .7; s.mix(k, col, -.00012, .85); return s
    def out(s): return (np.clip(s.c, 0, 1), s.h, s.r, s.m) + (() if s.k is None else (s.k,))
def weave(t, p=.0021, a=.00018): x = t.um / p; y = t.vm / p; k = np.sin(np.pi * x) ** 2 * (np.floor(y) % 2 < 1) + np.sin(np.pi * y) ** 2 * (np.floor(y) % 2 >= 1); w = .5 + .25 * (np.cos(2 * np.pi * x) * np.cos(np.pi * y) + np.cos(2 * np.pi * y) * np.cos(np.pi * x)); return (w * .7 + k * .3)
def canvas(t, col, p=.0021):
    w = weave(t, p); n = fbm(t.P, 60, 3); f = fbm(t.P, 420, 1); m = M(t, hexc(col), w * .00028 + n * .0009, .9); return m.mul(.80 + .14 * w + .16 * n + .08 * f)
def leather(t, col, rough=.45, grain=1., soft=1.):
    g = ridge(t.P, 330, 2); n = fbm(t.P, 34, 3); w = ridge(t.P * [1, 1, 1.4], 60, 2); m = M(t, hexc(col), -g * .00016 * grain + n * .0010 * soft, rough + .16 * (n - .5) + .08 * (g - .5)); return m.mul(.86 + .22 * n - .08 * grain * ss(.7, .95, g))
def suede(t, col): n = fbm(t.P, 260, 2); q = fbm(t.P, 40, 3); return M(t, hexc(col), n * .00022 + q * .0008, .95).mul(.8 + .2 * n + .16 * q)
def rubber(t, col, rough=.4): n = fbm(t.P, 26, 3); f = fbm(t.P, 300, 2); return M(t, hexc(col), n * .0009 + f * .00005, rough + .18 * (n - .5)).mul(.92 + .14 * n)
def crease(t, f, s, w=.0035, k=3, amp=.0010): """bending folds across the line f = 0 (metres), s = coordinate along it"""; e = fbm(t.P, 70, 2) * .012 + .003 * np.sin(s * 160); d = f + e; q = np.cos(d / w * np.pi) * np.exp(-(d / (w * k * .6)) ** 2); return q * amp
