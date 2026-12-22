# What each fighter has on the feet.
from gear_shoes import *; from gear_mats import *
import gear_shoes as SH
BACK = [(1, -7.0, 1.2), (2.4, -7.2, 1.2), (4.5, -7.35, 1.1), (6.5, -6.95, .9), (8, -6.75, .6), (10, -6.75, .3), (15, -7.2, 0), (30, -8.6, -.2)]
def leg(b, z, side=1):
    """leg section at height z → (x centre − X0, half width, front F, back F)"""
    v = b['v']; k = (v[:, 0] > 0) & (np.abs(v[:, 2] - z) < .013); q = v[k]; return (q[:, 0].min() + q[:, 0].max()) / 2 - X0, (q[:, 0].max() - q[:, 0].min()) / 2, -q[:, 1].min(), -q[:, 1].max()
def shaft_back(b, zt, off): B = [r for r in BACK if r[0] < 8]; return B + [(z, leg(b, z / 100)[3] * 100 - off, leg(b, z / 100)[0] * 100) for z in np.linspace(9, zt, 5)]
U21 = lambda us: np.r_[0, .04, .1, .17, .25, .33, .39, .5 - us - .013, .5 - us, .5 - us * .4]
def us_(us): a = U21(us); return np.r_[a, 1 - a[::-1]]
def bend(m, t, n=1.): """creases over the ball of the foot"""; m.h += crease(t, t.F - .118 + .10 * (t.x - X0) ** 2 * 10, t.x, .0062, 2.6, .0011 * n) * ss(.03, .05, t.z); return m
def tread(col, kind='herring', dirt=.5):
    def f(t):
        x, F = t.x - X0, t.F; k = {'herring': np.sin((F + .35 * np.abs((x / .016) % 1 - .5) * .032) / .0075 * 2 * np.pi), 'lug': np.minimum(np.sin(F / .022 * 2 * np.pi), np.cos(x / .032 * 2 * np.pi)) * 1.6, 'smooth': fbm(t.P, 200, 2) * .4 - .2 + 0 * F, 'dots': np.cos(F / .010 * 2 * np.pi) * np.cos(x / .010 * 2 * np.pi)}[kind]; h = ss(-.3, .3, k); m = M(t, hexc(col), h * .0018, .85); m.mul(.62 + .38 * h); e = np.minimum(t.U, 1 - t.U); m.mix(ss(.09, .05, e), col, .0016 * 1); m.c *= .9; n = fbm(t.P, 50, 3); m.mix(dirt * (.3 + .6 * n) * (1 - .5 * h), '#3b352d', None, .95); return m.out()
    return f
def sidewall(col, stripes=(), rough=.6, dirt=.4, tex=None, shine=0):
    def f(t):
        m = rubber(t, col, rough); 
        for a, b, c in stripes: m.mix(ss(a - .03, a + .02, t.V) * ss(b + .03, b - .02, t.V), c, .0003)
        if tex: tex(m, t)
        m.dirt(dirt, .016); m.scuff('#8d8478' if hexc(col).mean() > .4 else '#6f6a62', .35); return m.out()
    return f
# ---------------------------------------------------------------- low sneakers, high-tops, boxing boots share one plan
def sneaker(g, b, high, zt, paint, tpaint, lace, solepaint, treadp, vs, us=.066, toe=0, narrow=1, slot=.44, roll=.006, dip=.012, solez=.026, zrow=None, tongue_h=.028, lace2=None, lacew=.0068, bow=True):
    lift = lambda F: .0035 * ss(.06, -.03, F); zf = lambda F: solez + lift(F) + spring(F, .012)
    zw = 100 * solez
    if not high:
        st = [(0, 0, -1.9, 20.2, zw + 1.2, 0, 1), (.05, .045, -1.9, 19.75, zw + 2.5, 0, .9), (.12, .12, -1.8, 18.4, zw + 3.15, 0, .86), (.22, .23, -1.6, 16.2, zw + 3.5, 0, .88), (.34, .37, -1.25, 13.2, zw + 3.9, 0, .95), (.46, .5, -1.0, 10.6, zw + 4.7, 0, 1.02), (.6, .66, -.8, 8.0, zw + 5.8, 3.9, 1.05), (.74, .83, -.6, 6.2, zw + 6.8, 3.85, 1.05), (.87, 1.02, -.5, 5.4, zw + 7.3, 3.8, 1), (1, 2, -.4, 5.0, zw + 7.6, 3.75, 1)]; bk = BACK
    else:
        x, w, F1, F0 = leg(b, zt / 100); k = (zt - 11.4) / 4; hw = lambda z, o=.8: leg(b, z / 100)[1] * 100 + o; fr = lambda z, o=.6: max(leg(b, z / 100)[2] * 100 + o, 2.2)
        st = [(0, 0, -1.9, 20.2, zw + 1.2, 0, 1), (.04, .045, -1.9, 19.75, zw + 2.4, 0, .9), (.1, .12, -1.8, 18.4, zw + 3.0, 0, .86), (.18, .23, -1.6, 16.2, zw + 3.4, 0, .88), (.27, .37, -1.25, 13.2, zw + 3.8, 0, .95), (.36, .5, -1.0, 10.6, zw + 4.6, 0, 1.02), (.46, .66, -.8, 8.0, zw + 5.7, 4.0, 1.05), (.56, .82, -.55, 6.1, zw + 7.0, 4.05, 1.05), (.65, .98, -.4, 5.0, zw + 8.3, 4.1, 1.02), (.74, 1.0 + .22, -.25, max(4.1, fr(11.5)), 11.6 + .3 * k, hw(10.5), 1)]
        for j in range(1, 4): q = j / 3; z = lerp(12.2, zt, q); zz = lerp(4 + .22 * (zt - 3), zt, q ** .85); st.append((lerp(.74, 1, q), 1 + (zz - 3) / (zt - 3) if q < 1 else 2, lerp(-.25, x * 100, q), fr(z), z + .5 * (1 - q) + .4, hw(z), 1))
        bk = shaft_back(b, zt, .65)
    S = Shoe(b, st, zt / 100, bk, zf, toe, narrow, slot, us, roll, dip); S.solez = solez
    nv = 24 if high else 20; vm = np.r_[0, .012, .03, .055, .085, np.linspace(.12, 1, nv - 5)]; vm = S.rows(np.r_[vm, slot, slot + .02]); vs_ = np.r_[vm * S.vr, S.vr + (1 - S.vr) * A_([.2, .4, .6, 1])]
    S.grid = us_(us), vs_; f = lambda u, v: S.up(u, v); g.surface('upper', f, us_(us), vs_, wf_shoe(), lambda t: paint(t, S), (.25, .40 if high else .33), flip=True, cover=1)
    ey = laces(g, S, vs, None, lacew, bow=bow); S.ey = ey; g.panel('lace', .16, .010, flat_src(.16, .0065), lace_paint(lace, lace2)); tongue(g, S, tpaint, .86 if high else .8, tongue_h)
    rows = zrow or [(-.0015, 0), (.0025, .06), (.0042, .3), (.0040, .62), (.0036, .93), (.0022, 1.0), (-.006, 1.02)]
    zb = lambda F: spring(F, .010, .13); sole(g, S, 'sole', zb, rows, solepaint, treadp); return S
def eyestay(t, S, w=.052, lo=None): """> 0 inside the lace stay panel"""; lo = lo if lo is not None else S.slot - .055; v = np.minimum(t.V / S.vr, 1); a = (S.us + w) - np.abs(t.U - .5); b_ = v - lo - 1.2 * np.maximum(np.abs(t.U - .5) - S.us * .6, 0) ** 1.4; return np.minimum(a, b_ * .9)
def eyelets(m, t, S, col='#c9c6bd', metal=1., r=.0030):
    d = t.near(S.eyp); m.mix(ss(r + .0012, r + .0006, d) * ss(r - .0010, r - .0006, d), col, .0007, .3, metal); m.mix(ss(r - .0008, r - .0014, d), '#0b0a09', -.0012, .9, 0); return m
def with_eyes(vs, us, paint):
    def f(t, S):
        S.eyp = np.concatenate([S.up(np.array([.5 - us - .022, .5 + us + .022]), np.full(2, v * S.vr)) for v in vs]); return paint(t, S)
    return f
def slot_mask(t, S): v = t.V / S.vr; return ss(S.us + .011, S.us + .003, np.abs(t.U - .5)) * ss(S.slot + .004, S.slot + .016, v)
def collar(m, t, S, col, at=.985, lining=None, rough=.9):
    d = t.V - S.vr * at; m.mix(ss(0, .004, t.V - S.vr * 1.012), lining or col, 0, .95); return m
def tongue_paint(mat, edge=None, st=None):
    def f(t):
        m = mat(t); e = np.minimum(t.U, 1 - t.U) * .036; q = np.abs(t.V - .5) * .1; d = np.minimum(e, q); 
        if edge: m.mix(ss(.0045, .0040, d), edge, .0006)
        if st: m.mix(stitch(d, t.um + t.vm, .0055) * .9, st, .0004)
        m.h += .0012 * ss(0, .006, d); return m.out()
    return f
# ---- fighters
def scale(g, b):
    vs = [.47, .56, .65, .74, .83, .92]; us = .07; W, R = '#d9d3c4', '#a83a4a'
    def paint(t, S):
        m = leather(t, W, .62, .7); bend(m, t); v = t.V / S.vr; side = np.abs(t.U - .5)
        toe = t.F - .148 - .10 * (t.x - X0 + .012) ** 2 * 12; m.seam(toe, 1, .0010, '#b9b2a2', along=t.x); m.mix(ss(-.0004, .0004, t.dist(toe)), '#cfc8b8')
        p = np.sin((t.x - X0) / .008 * 2 * np.pi) * np.sin(t.F / .008 * 2 * np.pi); m.mix(ss(.75, .9, p) * (toe > .004) * (t.F < .172), '#6b6557', -.0007)
        heel = -.030 - t.F - .55 * (t.z - .06); m.seam(heel, 1, .0011, W, along=t.z); m.mix(ss(-.0004, .0004, t.dist(heel)) * .95, R); tab = np.minimum(heel, t.z - .076); m.mix(ss(-.0004, .0004, t.dist(tab)), '#8f2f3e')
        e = eyestay(t, S); m.seam(e, 1, .0012, '#b9b2a2', along=v * .2)
        st = np.abs(np.abs(t.F - .040 - .8 * (t.z - .05)) - .0085) - .0042; st = np.maximum(st, np.maximum(-(side - .22), .03 - t.z) * .2); m.seam(-st, 1, .0009, '#7f2836', at=.0015, along=t.z); m.mix(ss(-.0004, .0004, t.dist(-st)), R)
        m.over(canvas(t, '#cfc8b6'), slot_mask(t, S)); eyelets(m, t, S, '#b9b2a2', 0); collar(m, t, S, '#a83a4a', lining='#8f3340'); m.dirt(.42, .06); m.scuff('#a79f8f', .5); return m.out()
    sneaker(g, b, False, 7.8, with_eyes(vs, us, paint), tongue_paint(lambda t: leather(t, W, .65), None, '#a83a4a'), R, sidewall(R, [(.78, .86, '#d9d3c4')], .62, .45), tread(R, 'herring'), vs, us, lacew=.0072, tongue_h=.022)
def hightop(body, sole_, toe_, lace, trim, stitchc, lining, cap=True, foxstripe=None, st_l=1):
    def f(g, b):
        vs = [.40, .475, .55, .625, .70, .775, .85, .93]; us = .064
        def paint(t, S):
            m = canvas(t, body); bend(m, t, 1.2); v = t.V / S.vr; m.h += crease(t, t.z - .095 - .25 * (t.F - .02), t.F, .007, 2.6, .0013) * ss(.06, .02, t.F)
            e = eyestay(t, S, .048); m.seam(e, 1, .0011, stitchc, along=v * .3, row2=.0022); hs = .0095 - np.abs(np.where(t.U < .5, t.U, 1 - t.U)) * .25; hs = np.where(v > .5, hs, -1.); m.seam(hs, 1, .0010, stitchc, along=t.z); m.mix(ss(-.0004, .0004, t.dist(hs)), trim)
            ct = -.012 - t.F - 1.2 * (t.z - .068); m.seam(ct, 1, .0009, stitchc, along=t.z, row2=.0022)
            tb = v - .955; m.seam(tb, 1, .0008, stitchc, along=t.um); 
            if cap: tc = t.F - .152 - .10 * (t.x - X0 + .012) ** 2 * 10; r = rubber(t, toe_, .55); m.over(r, ss(-.0005, .0005, t.dist(tc))); m.seam(tc, 1, .0016, None); m.mix(ss(.0035, .0028, np.abs(t.dist(tc) - .0045)), foxstripe or toe_, .0004)
            fx = t.dist(S.solez + .0145 + SH.spring(t.F) - t.z); k = ss(-.0005, .0005, fx) * (0 if not cap else 1); m.over(rubber(t, toe_, .55), k); m.h += .0014 * k; m.mix(k * ss(.0022, .0016, np.abs(fx - .004)), foxstripe or toe_, .0003)
            m.over(canvas(t, body), slot_mask(t, S)); eyelets(m, t, S, '#d5d2ca'); 
            vent = np.minimum(np.linalg.norm(t.P - S.up(np.float64(.80), .52 * S.vr), axis=-1), np.linalg.norm(t.P - S.up(np.float64(.86), .47 * S.vr), axis=-1)); m.mix(ss(.0044, .0038, vent), '#d5d2ca', .0007, .35, 1); m.mix(ss(.0024, .0018, vent), '#0b0a09', -.001, .9, 0)
            collar(m, t, S, body, lining=lining); m.dirt(.38 if hexc(body).mean() > .2 else .3, .07, '#4a4036' if hexc(body).mean() > .2 else '#6a6055'); m.scuff(hexc(body) * .5 + .3, .35); return m.out()
        def swt(m, t): pass
        sneaker(g, b, True, 15.2, with_eyes(vs, us, paint), tongue_paint(lambda t: canvas(t, body), None, stitchc), lace, sidewall(sole_, [(.70, .78, foxstripe or sole_)], .6, .45), tread(sole_, 'herring'), vs, us, slot=.37, solez=.020, roll=.0045, dip=.008, tongue_h=.026, lacew=.0074)
    return f
def ice(g, b):
    W, B = '#eef1f2', '#2a6f9e'; vs = list(np.linspace(.36, .955, 11)); us = .056
    def paint(t, S):
        m = leather(t, W, .5, .8); bend(m, t, 1.1); v = t.V / S.vr; m.h += crease(t, t.z - .098 - .25 * (t.F - .02), t.F, .008, 3, .0016) * ss(.07, .02, t.F); m.h += (fbm(t.P * [1, 1, 2.5], 26, 2) - .5) * .0022 * ss(.1, .14, t.z)
        mesh_ = np.minimum(np.minimum(t.F - .02, .10 - t.F), .082 - t.z); mesh_ = np.minimum(mesh_, np.abs(t.U - .5) - S.us - .06); hx = np.cos(t.F / .0042 * 2 * np.pi) * np.cos(t.z / .0042 * 2 * np.pi); m.seam(-mesh_, 1, .0009, '#c9d2d6', along=t.F); k = ss(-.0004, .0004, t.dist(mesh_)); m.mix(k, '#dfe6e9', 0, .9); m.mix(k * ss(.35, .6, hx), '#9fb0b9', -.0005)
        tc = t.F - .150 - .10 * (t.x - X0 + .012) ** 2 * 12; m.seam(tc, 1, .0010, '#c9d2d6', along=t.x); m.mix(ss(-.0004, .0004, t.dist(tc)), B, None, .45)
        hc = -.026 - t.F - .9 * (t.z - .055); hc = np.minimum(hc, .082 - t.z + .2 * np.clip(-.05 - t.F, 0, 1)); m.seam(hc, 1, .0011, '#dfe6e9', along=t.z); m.mix(ss(-.0004, .0004, t.dist(hc)), B, None, .45)
        e = eyestay(t, S, .042); m.seam(e, 1, .0012, '#c9d2d6', along=v * .4); pd = np.minimum(np.abs(e - .0005), 1); m.mix(ss(.0020, .0015, np.abs(t.dist(e) + .0022)) * (v > S.slot - .02), B, .0004)
        band = np.abs(v - .955) - .035; m.seam(-band, 1, .0008, '#dfe6e9', along=t.um); m.mix(ss(-.0004, .0004, t.dist(-band)), B, None, .5)
        bs = .006 - np.where(t.U < .5, t.U, 1 - t.U) * .25; bs = np.where(t.z > .085, bs, -1.); m.mix(ss(-.0004, .0004, t.dist(bs)), B, .0006)
        m.over(suede(t, '#e3e8ea'), slot_mask(t, S)); eyelets(m, t, S, '#d9dde0'); collar(m, t, S, W, lining='#2a5f86'); m.dirt(.3, .05); m.scuff('#a9b0b2', .5); return m.out()
    sneaker(g, b, True, 23.5, with_eyes(vs, us, paint), tongue_paint(lambda t: suede(t, '#e3e8ea'), B, '#c9d2d6'), '#f4f4f0', sidewall(B, [(.72, .8, W)], .6, .3), tread(B, 'dots', .35), vs, us, slot=.335, solez=.018, roll=.0045, dip=0, tongue_h=.020, lacew=.0066, narrow=.95)
def wrench(g, b):
    K = '#231d19'; vs = [.42, .50, .58, .66, .745, .83, .92]; us = .062
    def paint(t, S):
        m = leather(t, '#2a2420', .50, 1.2, 1.3); bend(m, t, 1.6); v = t.V / S.vr; m.h += crease(t, t.z - .100 - .25 * (t.F - .02), t.F, .008, 3, .0018) * ss(.07, .02, t.F)
        tc = t.F - .142 - .10 * (t.x - X0 + .012) ** 2 * 12; m.seam(tc, 1, .0014, '#8a7a5e', along=t.x, row2=.0026); m.h += .0012 * ss(0, .02, tc); ct = -.008 - t.F - .9 * (t.z - .075); m.seam(ct, 1, .0012, '#8a7a5e', along=t.z, row2=.0026)
        e = eyestay(t, S, .055); m.seam(e, 1, .0013, '#8a7a5e', along=v * .3, row2=.0026); tb = v - .90; m.seam(tb, 1, .0010, '#8a7a5e', along=t.um); q = suede(t, '#1c1816'); m.over(q, ss(-.0004, .0004, t.dist(tb)) * .9); m.h += .0012 * np.sin(np.clip((v - .9) / .1, 0, 1) * np.pi) 
        m.over(leather(t, '#1b1714', .7), slot_mask(t, S)); eyelets(m, t, S, '#8d8a84'); collar(m, t, S, K, lining='#3a332d')
        wear = ss(.45, .75, fbm(t.P, 34, 3)) * np.clip(ss(.165, .2, t.F) * 1.1 + ss(.055, .03, t.z) * .5 + ss(-.055, -.072, t.F) * .5, 0, 1); m.mix(wear * .75, '#6e5a49', -.0002, .85); m.scuff('#7d6a58', .8); m.dirt(.5, .06, '#5a5046'); return m.out()
    S = sneaker(g, b, True, 17.0, with_eyes(vs, us, paint), tongue_paint(lambda t: leather(t, '#241e1a', .6), None, '#8a7a5e'), '#4a3b28', sidewall('#17120f', [(.80, .97, '#2a2019')], .75, .6, lambda m, t: m.mix(stitch((t.V - .90) * .02, t.um, 0, .0052, .0009) * .75, '#8a7448', .0004)), lambda t: tread('#2b2420', 'lug', .5)(t), vs, us, slot=.385, solez=.031, roll=.006, dip=0, tongue_h=.024, lacew=.0052, lace2='#8a6a34', zrow=[(-.004, .30), (.004, .32), (.0062, .5), (.0062, .74), (.0085, .78), (.0085, .93), (.006, .97), (-.006, .98)])
    # lugs
    g.panel('lug', .03, .016, flat_src(.03, .016), lambda t: rubber(t, '#26201c', .8).dirt(.0).mix(ss(.5, .8, fbm(t.P, 160, 2)) * .5, '#4f463c', None, .95).out()); V, F_, uv = [], [], []
    for i, t0 in enumerate(np.r_[np.arange(.012, .99, .0305)]):
        F = -S.edge(t0, 0)[1] * -1
        if -.0 < F < .035: continue
        d = .0118; a = [S.edge(t0 - d + q * 2 * d, o) for q, o in ((0, .005), (1, .005), (.92, -.020), (.08, -.020))]; zb = SH.spring(F, .010, .13); zt = S.zf(F) * .45 + zb * .55; p = [(x + X0, -y, zb) for x, y in a] + [(x + X0, -y, zt) for x, y in a]; n = len(V) * 1; p = A_(p); p[:4, :2] = p[:4, :2] * .92 + p[:4, :2].mean(0) * .08
        for q in ((0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7), (3, 2, 1, 0)): k = len(V); V += [p[j] for j in q]; F_.append((k, k + 1, k + 2, k + 3)); uv += [(0.02, .05), (.98, .05), (.98, .95), (.02, .95)]
    g.mesh(A_(V), F_, wf_shoe()(A_(V)), uv, 'lug', cover=0, flat=True)
def dress(col, dark, lacec, wing=False):
    def f(g, b):
        vs = [.58, .67, .76, .85]; us = .030; zw = 2.55
        zb = lambda F: SH.spring(F, .010, .115, .215) + .0170 * ss(.055, .0, F); zf = lambda F: zb(F) + .0062 + .0018 * ss(.06, 0, F)
        st = [(0, 0, -2.3, 20.95, zw - .6, 0, 1), (.05, .045, -2.2, 20.4, zw + .3, 0, 1.0), (.12, .12, -2.0, 18.8, zw + 1.15, 0, .96), (.22, .24, -1.7, 16.6, zw + 2.0, 0, .95), (.34, .38, -1.3, 13.4, zw + 2.9, 0, 1.0), (.46, .52, -1.0, 10.6, zw + 4.1, 0, 1.06), (.6, .67, -.8, 7.9, zw + 5.5, 3.6, 1.1), (.74, .84, -.6, 6.0, zw + 6.6, 3.55, 1.08), (.87, 1.02, -.5, 5.2, zw + 7.1, 3.5, 1), (1, 2, -.4, 4.8, zw + 7.4, 3.5, 1)]
        S = Shoe(b, st, .080, BACK, zf, .9, .88, .545, us, .0030, .016); S.solez = .0
        def paint(t, S=S):
            m = leather(t, col, .24, .35, .5); v = t.V / S.vr; bend(m, t, .8)
            if wing: tc = t.F - .140 - .035 * np.abs(np.cos((t.x - X0 + .016) * 75)) + .0; 
            else: tc = t.F - .152 - .07 * (t.x - X0 + .012) ** 2 * 10
            m.seam(tc, 1, .0009, '#7d5a3a' if not wing else '#5e2a20', along=t.x, row2=.0022); pf = lambda d, s, at: ss(.0011, .0007, np.sqrt((d - at) ** 2 + ((s / .0052) % 1 - .5) ** 2 * .0052 ** 2)); d = t.dist(tc); m.mix(pf(d, t.x, .0078) * .9, dark, -.0006)
            e = eyestay(t, S, .075, .50); m.seam(e, 1, .0010, '#7d5a3a' if not wing else '#5e2a20', along=v * .3, row2=.0022); m.mix(pf(t.dist(e), v * .33, .0072) * .8, dark, -.0005)
            hc = -.030 - t.F - .5 * (t.z - .05); m.seam(hc, 1, .0009, '#7d5a3a' if not wing else '#5e2a20', along=t.z, row2=.0022); m.over(leather(t, col, .35), slot_mask(t, S)); S.eyp = np.concatenate([S.up(np.array([.5 - us - .022, .5 + us + .022]), np.full(2, q * S.vr)) for q in vs]); eyelets(m, t, S, dark, .3, .0021)
            burn = np.clip(ss(.16, .205, t.F) + ss(-.045, -.07, t.F) + ss(.035, .02, t.z - zf(t.F) + .02) * .5, 0, 1) * (.6 + .4 * fbm(t.P, 40, 2)); m.mix(burn * .7, dark); hi = np.exp(-((t.F - .10) / .05) ** 2) * ss(.03, .06, t.z); m.mul(1 + .22 * hi * fbm(t.P, 30, 2)); m.r -= .05 * burn; collar(m, t, S, dark, lining='#6b4a33'); m.dirt(.16, .028); m.scuff(hexc(col) * 1.25 + .06, .25); m.r = np.clip(m.r, .16, 1); return m.out()
        vm = np.r_[0, .012, .03, .055, .085, np.linspace(.12, 1, 15)]; vm = S.rows(np.r_[vm, .545, .565]); g.surface('upper', lambda u, v: S.up(u, v), us_(us), np.r_[vm * S.vr, S.vr + (1 - S.vr) * A_([.3, .6, 1])], wf_shoe(), paint, (.25, .33), flip=True, cover=1)
        laces(g, S, vs, None, .0034, .0018, bow=True, size=.72, tails=.7); g.panel('lace', .16, .010, flat_src(.16, .0065), lace_paint(lacec)); tongue(g, S, tongue_paint(lambda t: leather(t, col, .4), None, dark), .82, .013, w=.05, lift=-.001)
        welt = lambda t: M(t, hexc(dark) * .8, 0, .5).mix(ss(.55, .6, t.V), dark, .0004, .55).mix(stitch((t.V - .86) * .012, t.um, 0, .0036, .0008), '#b08a55', .0004).dirt(.2, .01).out()
        sole(g, S, 'sole', zb, [(-.001, 0), (.0040, .06), (.0046, .5), (.0044, .9), (.0034, 1.0), (-.006, 1.03)], welt, tread('#7a5636', 'smooth', .35))
        # heel block: outline behind the breast line, closed by a slightly hollow front
        q = np.linspace(.325, .675, 19); e = S.edge(q, .0030); br = [lerp(e[-1], e[0], k) + [0, .004 * np.sin(np.pi * k) * -1] for k in (.25, .5, .75)]; loop = np.vstack([e, br]); n = len(loop); rows = []
        for h, o in ((0, .94), (.04, .965), (.9, 1.0), (1, 1.0)): c = loop.mean(0); p = c + (loop - c) * o; z = np.array([zb(max(-.073, r[1])) for r in p]) + .001; rows.append(np.c_[p[:, 0] + X0, -p[:, 1], z * h])
        P = np.concatenate(rows); f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(3) for j in range(n)]; uv = [((j + a) / n, r / 3) for r in range(3) for j in range(n) for a, r in ((0, r), (1, r), (1, r + 1), (0, r + 1))]
        def hp(t): m = leather(t, dark, .4, .4); m.mul(.9 + .1 * np.sin(t.V * .02 / .0035 * 2 * np.pi)); m.mix(ss(.22, .18, t.V), '#0d0a08', None, .85); return m.dirt(.0).scuff('#6b5a4a', .4).out()
        g.panel('heel', .13, .02, flat_src(.24, .02), hp); g.mesh(P, f, wf_shoe()(P), uv, 'heel', cover=1); g.mesh(P[:n], [tuple(range(n))[::-1]], wf_shoe()(P[:n]), sw=g.swatch('#15100c', .85), cover=1)
        v, d = b['v'], base(b['t']); k = (v[:, 0] > .02) & (v[:, 2] < .3); e = edges_of(d['lo_f'], d['lo_l']); zs = np.linspace(.055, .165, 8); T = Table(hulls(v, e[k[e].all(1)], np.array([X0, .01, 0]), np.array([0, 0, 1.]), np.array([0, 1., 0]), zs, 18, off=.0036), zs - .0); T.ts = np.linspace(0, 1, 8); c = T.P[..., :2].mean(1, keepdims=True); T.P[..., :2] = c + (T.P[..., :2] - c) * (1 - .17 * ss(.100, .074, T.P[..., 2:3])); T.P[..., 1] -= .0035 * ss(0, .02, c[..., 1] - T.P[..., 1]) * ss(.078, .092, T.P[..., 2]) * ss(.135, .115, T.P[..., 2]) # tucked inside the collar, slack over the instep
        T.P[..., 1] = np.maximum(T.P[..., 1], -np.interp(T.P[..., 2], [.05, .09, .12], [.034, .040, .06])) # sock
        g.surface('sock', T, np.linspace(0, 1, 19), np.linspace(0, 1, 8), wf_shoe(), lambda t: M(t, hexc('#22201f' if wing else '#d8cdb4'), .0003 * np.cos(t.U * 60 * np.pi * 2), .95).out(), (.12, .06), closed=True, cover=1)
    return f
def tuna(g, b):
    Y, B = '#d9a520', '#6b4a12'; zw = 2.8; zf = lambda F: .028 + .003 * ss(.06, -.03, F) + spring(F, .012); zt = 27.; hw = lambda z, o: leg(b, z / 100)[1] * 100 + o; fr = lambda z, o: leg(b, z / 100)[2] * 100 + o
    st = [(0, 0, -1.9, 20.6, zw + 1.4, 0, 1), (.04, .045, -1.9, 20.2, zw + 2.7, 0, .85), (.09, .12, -1.8, 18.9, zw + 3.7, 0, .80), (.16, .23, -1.6, 16.6, zw + 4.2, 0, .82), (.24, .37, -1.25, 13.4, zw + 4.6, 0, .9), (.32, .5, -1.0, 10.8, zw + 5.3, 0, .98), (.40, .66, -.8, 8.6, zw + 6.6, 4.5, 1.0), (.48, .82, -.6, 7.2, zw + 8.2, 4.7, 1.), (.55, .98, -.4, 6.4, zw + 9.8, 4.9, 1), (.62, 1.22, -.3, 5.9, 14.2, 5.0, 1)]
    for q in (.2, .4, .6, .8, 1): z = lerp(14.2, zt, q); zz = lerp(8.2, zt, q ** .9); st.append((lerp(.62, 1, q), 1 + (zz - 3) / (zt - 3) if q < 1 else 2, lerp(-.3, leg(b, .26)[0] * 100, q), max(5.0, fr(z, 2.0)) + .3 * q, z, max(5.0, hw(z, 1.5)) + .35 * q, 1))
    bk = [(1, -7.2, 1.2), (3, -7.5, 1.2), (6, -7.7, 1.1), (9, -7.6, .6), (13, -8.0, .2), (18, -8.8, 0), (27, -10.2, -.3)]; S = Shoe(b, st, zt / 100, bk, zf, .3, 1.02, None, .06, .006, 0); S.solez = .028
    def paint(t):
        m = rubber(t, Y, .30); v = t.V / S.vr; w = (fbm(t.P * [1, 1, 1.8], 22, 2) - .5); m.h += w * .0035 * ss(.09, .14, t.z) + crease(t, t.z - .125 - .5 * (t.F - .03), t.F, .010, 3.2, .0030) * ss(.10, .02, np.abs(t.F - .03)); bend(m, t, 1.3)
        fx = S.solez + .017 + SH.spring(t.F) - t.z; d = t.dist(fx); k = ss(-.0006, .0006, d); r = rubber(t, '#c48f16', .45); m.over(r, k); m.h += .0018 * k; m.h += k * .0006 * np.cos((t.F * 1.0 + t.x * .0) / .0042 * 2 * np.pi) * ss(.002, .004, d) * (np.abs(t.F - .07) < .11)
        tc = t.F - .148 - .10 * (t.x - X0 + .012) ** 2 * 10; dt = t.dist(tc); kt = ss(-.0006, .0006, dt); m.h += .0014 * kt; m.mul(1 - .10 * kt); m.mul(1 - .3 * np.exp(-((dt + .0008) / .001) ** 2) * (1 - k))
        hc = -.028 - t.F - .5 * (t.z - .05); hc = np.minimum(hc, .10 - t.z); m.h += .0014 * ss(-.0006, .0006, t.dist(hc)); m.mul(1 - .25 * np.exp(-((t.dist(hc) + .0008) / .001) ** 2))
        for z in (.225, .236): m.h += .0012 * np.exp(-((t.z - z) / .0016) ** 2)
        sp = np.where(t.U < .5, t.U, 1 - t.U) * .3; m.h += .0014 * np.exp(-(sp / .0016) ** 2) * (v > .55); m.mix(ss(.97, .985, v) * .8, '#b98314', 0); collar(m, t, S, Y, lining='#8f7a4a')
        n = fbm(t.P, 30, 3); m.mix(.35 * ss(.10, .03, t.z) * n + .22 * ss(.6, .8, n), '#7a6a35', None, .6); sc = ss(.55, .75, fbm(t.P * [1, 1, .4], 60, 2)); m.mix(sc * .18, '#e9c766', None, .5); m.scuff('#8d6b1c', .6); return m.out()
    vm = S.rows(np.r_[0, .012, .03, .055, .085, np.linspace(.12, 1, 18)]); f = lambda u, v: S.up(u, v); g.surface('upper', f, np.linspace(0, 1, 19), np.r_[vm * S.vr, S.vr + (1 - S.vr) * A_([.2, .4, .6, 1])], wf_shoe(), paint, (.27, .52), flip=True, cover=1)
    def grooves(m, t): g_ = np.cos(t.um / .011 * 2 * np.pi); m.mix(ss(.2, .5, g_) * ss(.5, .42, t.V), '#3a270a', -.0022)
    zb = lambda F: spring(F, .010, .13) + .004 * ss(.0, .012, F) * ss(.045, .033, F); sole(g, S, 'sole', zb, [(-.002, 0), (.0040, .05), (.0065, .3), (.0060, .55), (.0082, .62), (.0082, .92), (.006, 1.0), (-.006, 1.03)], sidewall(B, [(.60, .97, '#7d5716')], .7, .5, grooves), tread('#5c3f10', 'lug'))
SHOES = dict(scale=scale, basil=hightop('#a5281b', '#efe8d6', '#efe8d6', '#f1ecdf', '#8a2016', '#d9b7a0', '#e8dcc4', foxstripe='#a5281b'), drum=hightop('#1a1818', '#b3262b', '#b3262b', '#d8d2c6', '#b3262b', '#b3262b', '#7d1c20', foxstripe='#1a1818'), ice=ice, wrench=wrench, lucky=dress('#5a2616', '#2a120a', '#3a1a0f'), landlord=dress('#4a1610', '#1f0906', '#1d0a07', True), tuna=tuna)
