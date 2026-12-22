# Wardrobe of the custom fighter. System Python: python tools/blender/parts_cloth_me.py --items top_tee,bottom_jeans [--stage geo|all]
# → blender_src/parts/me/<item>.blend with <item>_color/_normal/_orm.png. Bodies first: cloth_blender.py -- bodies me_m,me_f | shoes me_m | me
# Bottoms are made first: every top is simulated over all of them, so that any pair fits. Tinted cloth is painted in neutral greys around NE; every colour that is not grey keeps itself (Ctx._fixed).
from parts_cloth import *
import pickle
from cloth_ten import ten_fit
NE = '#cbcbcb'; HI = '#e6e6e6'; LO_ = '#a4a4a4'; CR = '#e6dfcd'; CRD = '#c3b99f'; OCH = '#b98d4c'
def win(z, a, b, c, d): return ss(a, b, z) * ss(d, c, z)
trunk = lambda v: np.abs(v[:, 0]) < .27
def leg_room(v): z = v[:, 2]; return puff(.014, .13)(v) + .004 * win(z, .36, .44, .54, .62) * trunk(v) # shoes, and spare cloth at the knees for the other nine bodies
def top_room(v): z = v[:, 2]; return trunk(v) * (.0125 * win(z, .74, .82, 1.07, 1.13) + .003 * win(z, 1.07, 1.12, 1.30, 1.38) * (v[:, 1] < .02)) # waistbands go below, and a little spare on belly and chest
class Under:
    """finished garment read back as something to wear others over"""
    def __init__(s, d): s.P1, s.W1, s.T, s.bd = d; s.M1 = s
    def border(s): return s.bd
def under(*names): return [Under(q) for n in names for q in pickle.load(open(f'{TMP}/me_m/{n}/under.pkl', 'rb'))]
def over_all(b, amt=.8, t=.002):
    """distance grid of the body in guard with all four bottoms on"""
    f = f'{TMP}/me_m/bottoms_{amt}_{t}_{b.puff(b.v).sum():.3f}.npy'; s = [f'{TMP}/me_m/bottom_{n}/under.pkl' for n in ('jeans', 'cargo', 'shorts', 'boxing')]
    if not os.path.exists(f) or os.path.getmtime(f) < max(map(os.path.getmtime, s)): np.save(f, collider(b, under('bottom_jeans', 'bottom_cargo', 'bottom_shorts', 'bottom_boxing'), 'guard', amt, t))
    return np.load(f)

def fit10(b, M, B, W, th=.0035, extra=()):
    """room for the other bodies, over what is already worn; cached like the simulation"""
    h = hashlib.md5(b.id.encode()); [h.update(np.round(x, 6).tobytes()) for x in (B, W, *[l.P1 for l in [*b.layers, *extra]])]; h.update(open(HERE + '/cloth_ten.py', 'rb').read()); f = f'{TMP}/{b.id}/sim_t{h.hexdigest()[:11]}.npz'
    if not os.path.exists(f): np.savez(f, y=ten_fit(M.sub(), B, joint_rule(W, B, b.J), [*b.layers, *extra], th, 'f' if b.id == 'me_f' else 'm', rounds=2 if b.layers or extra else 1, **({} if b.layers or b.puff is not leg_room else dict(poses=('guard', 'cross', 'round', 'power', 'stomp'), even_out=14))))
    y = np.load(f)['y']; E = edges_of(M.sub().T); l0 = np.linalg.norm(M.sub().P0[E[:, 0]] - M.sub().P0[E[:, 1]], axis=1); L = laplace(len(y), E)
    for _ in range(12): # single edges that the simulation or the fit has pulled out
        r = np.linalg.norm(y[E[:, 0]] - y[E[:, 1]], axis=1) / np.maximum(l0, .004); m = np.zeros(len(y)); m[E[r > 1.7]] = 1
        if not m.any(): break
        m = np.maximum(m, .6 * np.minimum(1, 2 * (L @ m))); y = y + .5 * m[:, None] * (L @ y - y)
    return y
# ---------------------------------------------------------------- bottoms
heel = lambda front=.045, z=.022: lambda p: z + front * ss(.035, -.05, p[:, 1])
wst = lambda p: 1.0 + .10 * p[:, 1] - p[:, 2]
def waist_work(c, thread, loops=True, metal='#a8743e'):
    """waistband, belt loops and the button, painted"""
    e = c.lines(c.runs(['waist'], 0), .068); c.h += (e > .5) * .0008; c.stitch(c.runs(['waist'], .004), thread, .0009); c.stitch(c.runs(['waist'], .031), thread, .0009); c.mul(1 - .3 * c.lines(c.runs(['waist'], .0345), .0014)); zt = wst(c.p0)
    if loops:
        for x0, bk in ((.075, 0), (-.075, 0), (.0, 1), (.105, 1), (-.105, 1)): k = ((c.p0[:, 1] > 0) == bool(bk)) * (zt > .000) * (zt < .042); d = np.abs(c.p0[:, 0] - x0); m = k * ss(.0062, .0056, d); c.h += m * .0012; c.mul(1 - .35 * k * band(d, .0066, .0012)); c.mix(thread, k * band(d, .0040, .0007) * dash(c.p0[:, 2]) * .9)
    p, o = c.l.at((.006, -.13, .968)); x, y = c.local(p, o)
    if metal: button(c, x, y, metal, .0082, .35, 0); c.metal[:] = np.maximum(c.metal, .9 * ss(.0082, .0076, np.hypot(x, y)))
def jeans(b):
    b.puff = leg_room; M, B, W = trousers(b, wst, heel(), .0180, (1.03, 1.10), 1.0, .3, .9, off=.008, thigh=.100, knee=.086, open_=.080, sim=dict(bend=8e-5)); B = fit10(b, M, B, W)
    def pj(c):
        denim(c, '#c2c2c2', '#f4f4f4'); c.seam(['side', 'centre']); c.stitch(c.runs(['side'], .004, lambda q: abs(q[0]) < .14), OCH); c.stitch(c.runs(['centre'], .004), '#d6d6d6', .0009); c.stitch(c.runs(['hem'], .015), OCH); fly(c, .955, OCH)
        for g in (1, -1):
            p, o = c.l.at((g * .088, .12, .865)); x, y = c.local(p, o); pocket(c, x, y, .130, .140, OCH, .02); a = np.abs(x) * .45 + y; [c.mix(OCH, (np.abs(x) < .055) * band(a, k, .0008) * dash(x) * .9) for k in (.018, .023)]
            for dx in (-.058, .058): d = np.hypot(x - dx, y - .062); c.mix('#a8743e', ss(.0032, .0026, d)); c.h += ss(.0032, .0022, d) * .0008
        waist_work(c, OCH); c.mul(1 - .16 * ss(.30, .04, c.p0[:, 2]) * c.noise(.05, 12)); shade(c)
    l = Layer('jeans', M, B, W, pj, .0040, .010); l.fork = 'soft'; l.belt = True; return [l]
def camo(c, seed=3):
    n = lambda s, k: c.noise(s, seed + k, 3); c.base('#6b6f49'); soft = lambda v, t: ss(t - .012, t + .012, v); c.mix('#a3946a', soft(n(.085, 0), .56)); c.mix('#4a3a29', soft(n(.075, 5), .58)); c.mix('#2b3024', soft(n(.060, 9), .615))
def cargo(b, look_=None):
    b.puff = leg_room; M, B, W = trousers(b, wst, heel(), .0202, (1.05, 1.13), 1.0, .3, .9, off=.011, thigh=.108, knee=.098, open_=.088, sim=dict(bend=3e-4)); B = fit10(b, M, B, W); mode = {'camo': False}
    def cloth_(c):
        if mode['camo']: camo(c)
        else: c.base(NE)
        c.rough[:] = .87; weave(c, .0026, .00016, .06); mottled(c, .07, .11); mottled(c, .05, .02, 7)
    th = lambda: '#8d8a66' if mode['camo'] else HI
    def pc(c):
        cloth_(c); c.seam(['side', 'centre']); c.stitch(c.runs(['side'], .004, lambda q: abs(q[0]) > .13 or q[2] > .85), th()); [c.stitch(c.runs(['centre'], d), th()) for d in (.004, .009)]; c.stitch(c.runs(['hem'], .018), th()); fly(c, .955, th())
        k = np.exp(-((c.p0[:, 2] - .49) / .10) ** 2) * (c.p0[:, 1] < .01); s = band(np.abs(c.p0[:, 2] - .49), .105, .0012) * (c.p0[:, 1] < .012); c.h += (np.abs(c.p0[:, 2] - .49) < .105) * (c.p0[:, 1] < .012) * .0006; c.mul(1 - .3 * s); c.mix(th(), band(np.abs(c.p0[:, 2] - .49), .100, .0008) * (c.p0[:, 1] < .012) * dash(c.p0[:, 0]) * .8); c.mul(1 + .12 * k * c.noise(.03, 9))
        for g in (1, -1): p, o = c.l.at((g * .088, .12, .872)); x, y = c.local(p, o); pocket(c, x, y, .125, .125, th(), .006)
        waist_work(c, th(), True, '#5b5346'); c.mix('#c0b48e' if mode['camo'] else HI, c.wear(.5)); c.mul(1 - .2 * ss(.30, .04, c.p0[:, 2]) * c.noise(.05, 12)); shade(c)
    cg = Layer('trousers', M, B, W, pc, .0040, .010); cg.fork = 'soft'; cg.belt = True; L = [cg]
    def pp(c): cloth_(c); [c.stitch(c.runs(['edge'], d), th()) for d in (.005, .010)]; c.mix('#c0b48e' if mode['camo'] else HI, c.wear(.8)); shade(c)
    def pf(c):
        pp(c); o = c.l.M.uv.reshape(-1, 2); lo, hi = o.min(0), o.max(0)
        for q in (.18, .82): button(c, c.u - (lo[0] + (hi[0] - lo[0]) * q), c.v - (lo[1] + .019), '#4c473c' if mode['camo'] else '#6d675a', .0062)
    for g in (1, -1):
        p, o = cg.at((g * .20, .012 - .032, .655)); up = lambda dx, dy: o + np.array([dx, dy]); s = 1 if cg.at((g * .19, -.06, .655), p)[1][0] > o[0] else -1; cx = s * .024
        L.append(applique('pocket', cg, [up(cx - .072, -.10), up(cx + .072, -.10), up(cx + .072, .075), up(cx - .072, .075)], pp, p, .004, .011, .0180, .006, .003)); L.append(applique('flap', cg, [up(cx - .076, .030), up(cx + .076, .030), up(cx + .076, .088), up(cx - .076, .088)], pf, p, .0185, .003, .0180, .006, .003))
    L[0].mode = mode; return L
def gather(c, w=.034, col=None):
    """elastic waistband"""
    e = c.lines(c.runs(['waist'], 0), 2 * w); e = (e > .5).astype(float)
    if col: c.mix(col, e)
    r = .5 + .5 * np.sin(c.p0[:, 0] * 900 * (np.abs(c.p0[:, 0]) < .13) + c.p0[:, 1] * 900 * (np.abs(c.p0[:, 0]) >= .13) + 4 * c.noise(.02, 5)); c.h += e * (.0006 + r * .0008); c.mul(1 - e * .16 * (1 - r)); [c.stitch(c.runs(['waist'], d), CRD if col else HI, .0009) for d in (.006, w - .004)]; c.mul(1 - .3 * c.lines(c.runs(['waist'], w + .001), .0014))
def shorts(b):
    b.puff = leg_room; M, B, W = trousers(b, wst, .590, .0168, (1.07, 1.06), 1.0, .3, .9, off=.011, thigh=.106, knee=.110, open_=.110, sim=dict(bend=1e-4)); B = fit10(b, M, B, W)
    def ps(c):
        c.base(NE); c.rough[:] = .82; weave(c, .0022, .0001, .05); mottled(c, .07, .08); o = lambda q: abs(q[0]) > .13 or q[2] > .85; s = c.lines(c.runs(['side'], 0, o), .036); c.mix(CR, s > .5); h = c.lines(c.runs(['hem'], 0), .046); c.mix(CR, h > .5); c.h += (np.maximum(s, h) > .5) * .0004; c.mul(1 - .22 * c.lines(c.runs(['hem'], .0235), .0014) - .22 * c.lines(c.runs(['side'], .0185, o), .0014)); c.stitch(c.runs(['hem'], .019), CRD); c.stitch(c.runs(['hem'], .004), CRD); c.stitch(c.runs(['side'], .015, o), CRD); c.seam(['centre', 'side']); c.stitch(c.runs(['centre'], .004), HI); c.mix(HI, c.wear(.4)); gather(c); shade(c)
        x, zt = c.p0[:, 0], wst(c.p0); fr = c.p0[:, 1] < 0 # drawstring
        for g, ln in ((1, .115), (-1, .095)): d = x - g * (.010 + .10 * zt + .004 * np.sin(zt * 60)); m = fr * (zt > .014) * (zt < ln) * ss(.0030, .0022, np.abs(d)); c.mix('#f0ead9', m); c.h += m * .0018; c.mul(1 - .4 * fr * (zt > .014) * (zt < ln) * band(np.abs(d), .0036, .0014)); m = fr * (zt > ln - .012) * (zt < ln) * (np.abs(d) < .0032); c.mix('#8d8264', m)
    l = Layer('shorts', M, B, W, ps, .0040, .011); l.fork = 'soft'; l.belt = True; return [l]
def boxing(b):
    b.puff = leg_room; M, B, W = trousers(b, lambda p: 1.0 + .13 * p[:, 1] - p[:, 2], .600, .0176, (1.12, 1.06), 1.0, .3, .9, off=.013, thigh=.112, knee=.121, open_=.124, sim=dict(bend=3e-4, thick=.004)); B = fit10(b, M, B, W)
    def ps(c):
        satin(c, NE); o = lambda q: abs(q[0]) > .13 or q[2] > .85; s = c.lines(c.runs(['side'], 0, o), .062); c.mix(CR, s > .5); c.mul(1 - .3 * c.lines(c.runs(['side'], .031, o), .0016)); c.stitch(c.runs(['side'], .027, o), CRD); c.stitch(c.runs(['hem'], .016), HI); c.stitch(c.runs(['hem'], .004), HI); c.seam(['centre', 'side']); c.stitch(c.runs(['centre'], .004), HI); shade(c, .6, .7)
    sh = Layer('shorts', M, B, W, ps, .0040, .011); sh.fork = 'soft'; G = collider(b, [sh], None, 0, .0005)
    def pw(c): c.base(CR); c.rough[:] = .60; g = np.sin(c.u * 2 * np.pi / .0066 + 2 * c.noise(.03, 3)); c.h += g * .0009; c.mul(.95 + .05 * g); [c.stitch([(0, np.stack([np.linspace(0, c.u.max(), 400), np.full(400, y)], 1))], CRD, .0009) for y in (.008, c.v.max() * .5, c.v.max() - .012)]; shade(c)
    w = waistband('band', sh, G, [(.0022, -.056), (.0036, -.044), (.0036, -.020), (.0028, -.004), (.0008, .005)], pw, 60, t=.0024, hem=.010); w.margin = .010; w.belt = True; return [sh, w]

# ---------------------------------------------------------------- tops
def top_layers(b): b.layers += [l for l in under('bottom_jeans', 'bottom_boxing') if len(l.P1) > 3000]; return over_all(b) # posefit keeps clear of these as well
def print_(c, y=1.300, x=.082, w=.104, h=.052):
    """新來的 on a dark patch, left chest"""
    fr = c.p0[:, 1] < -.03; px, pz = c.p0[:, 0] - x, c.p0[:, 2] - y; s, _ = sdbox(px, pz, w, h, .006); n = .90 + .10 * ss(.25, .45, c.noise(.004, 8)); m = ss(.0004, -.0004, s) * fr; c.mix('#1f1d19', m * n); t = text_mask(c, px, pz, '新來的', .034, .92) * fr; c.mix('#f1e7cb', t * n); c.mix('#f1e7cb', band(s, -.0035, .0007) * fr * .9); c.h += m * .0002 + t * .0002; c.rough -= .22 * m
def hem_ribs(c, names, w, thread=HI): c.stitch(c.runs(names, w), thread, .0009); c.stitch(c.runs(names, w + .003), thread, .0009)
def tank(b):
    b.puff = top_room; G = top_layers(b); (P, T), F = top_shell(b, .009, None, ecyl(.006, [(.86, .184, .140), (1.0, .178, .134), (1.2, .176, .140), (1.34, .13, .10)]), .035, 35, .006, .86); c = Cutter(P, T); c.trim('hem', lambda p: p[:, 2] - .895); c.trim('neck', u_line(b, 1.372, 1.425, .088)); c.trim('arm', tank_arm(b, F, .046, low=.004)); c.seam('side', lambda p: p[:, 1] - .012)
    M = c.finish(.0165); D = M.sub(); W = garment_weights(D, b, tank_rule, 25); x, B = simulate(D, W, b, amt=.8, ease=(1.03, 1.06), bend=5e-5, coll=G, pins=(D.seam('neck'), .1), thick=.0045, short=[(D.seam('neck'), .97), (D.seam('arm'), .95)]); B = fit10(b, M, B, W)
    def pt(c):
        jersey(c, NE, .9, .0050, .00028); e = c.lines(c.runs(['neck', 'arm'], 0), .030); c.h += e * .0004; c.mul(1 - .10 * e); c.stitch(c.runs(['neck', 'arm'], .0140), HI, .0009); c.mul(1 - .25 * c.lines(c.runs(['neck', 'arm'], .0155), .0012)); c.seam(['side']); hem_ribs(c, ['hem'], .017); c.mix(HI, c.wear(.35)); shade(c)
    return [Layer('tank', M, B, W, pt, .0048, .012)]
def tee(b):
    ts = .205; b.puff = top_room; G = top_layers(b); (P, T), F = top_shell(b, .010, (.076, .082, ts), ecyl(.006, [(.86, .186, .142), (1.0, .180, .138), (1.2, .180, .144), (1.34, .13, .10)]), .035, 30, .006, .86); c = Cutter(P, T); c.trim('hem', lambda p: p[:, 2] - .888); c.trim('neck', neck_f(b, -.006, .008)); c.trim('sleeve', lambda p: np.where(np.abs(p[:, 0]) < .2, .05, ts - arm_t(b, p))); c.seam('armhole', armhole(b, F, .006)); c.seam('side', lambda p: p[:, 1] - .012)
    M = c.finish(.0178, limb_up); D = M.sub(); W = shoulder_rule(garment_weights(D, b, top_rule(), 30), D.P0, b.J); x, B = simulate(D, W, b, amt=.8, ease=(1.05, 1.07), bend=5e-5, coll=G, pins=(D.seam('neck'), .1), thick=.0045); B = fit10(b, M, B, W)
    def pt(c): jersey(c, NE, .9); e = c.lines(c.runs(['neck'], 0), .038); ribbing(c, e, None, .0036, .0007, .13); c.h += e * .0005; c.stitch(c.runs(['neck'], .0195), HI, .0009); c.mul(1 - .28 * c.lines(c.runs(['neck'], .0185), .0013)); hem_ribs(c, ['sleeve', 'hem'], .017); c.seam(['armhole', 'side']); print_(c); c.mix(HI, c.wear(.35)); shade(c)
    return [Layer('tee', M, B, W, pt, .0048, .012)]
def bra(b):
    """sports crop top, made on the woman's body: high neckline, wide straps, elastic band below the ribs"""
    b.puff = None; (P, T), F = top_shell(b, .0055, lo=1.05, taut=45, gap=.0045); c = Cutter(P, T); c.trim('hem', lambda p: p[:, 2] - 1.085); c.trim('neck', u_line(b, 1.352, 1.375, .080)); c.trim('arm', tank_arm(b, F, .040, low=.012)); c.seam('side', lambda p: p[:, 1] - .012)
    M = c.finish(.0165); D = M.sub(); W = garment_weights(D, b, tank_rule, 20); x, B = simulate(D, W, b, amt=.8, ease=(1.0, 1.0), bend=4e-4, pins=(D.seam('hem', 'neck', 'arm'), .3), thick=.0042, short=[(D.seam('neck'), .98), (D.seam('arm'), .98)]); B = fit10(b, M, B, W)
    def pb(c):
        c.base(NE); c.rough[:] = .66; mottled(c, .04, .08, 3); k = np.sin(c.u * 2 * np.pi / .0028); c.h += k * .00006; e = c.lines(c.runs(['neck', 'arm'], 0), .024); c.h += (e > .5) * .0005; c.stitch(c.runs(['neck', 'arm'], .0105), HI, .0009); c.mul(1 - .25 * c.lines(c.runs(['neck', 'arm'], .0125), .0012)); h = c.lines(c.runs(['hem'], 0), .064) > .5; ribbing(c, h * 1., c.v, .0052, .0007, .14); c.h += h * .0006; c.mul(1 - .3 * c.lines(c.runs(['hem'], .0325), .0014)); c.mix(CR, band(c.lines(c.runs(['hem'], .017), .007), 1, .5)); c.seam(['side']); c.mix(HI, c.wear(.3)); shade(c, .5, .6)
    return [Layer('bra', M, B, W, pb, .0025, .010)]
def hoodie(b):
    b.puff = top_room; G = top_layers(b); L = []; ts = .515; (P, T), F = top_shell(b, .016, (.073, .060, ts), ecyl(.008, [(.85, .188, .146), (1.0, .194, .150), (1.2, .194, .156), (1.36, .14, .10)]), .04, 30, .009, .84); c = Cutter(P, T)
    c.trim('hem', lambda p: p[:, 2] - .885); c.trim('neck', neck_f(b, .0, .004)); c.trim('sleeve', lambda p: np.where(np.abs(p[:, 0]) < .3, .05, ts - arm_t(b, p))); c.seam('armhole', armhole(b, F, .012)); c.seam('side', lambda p: p[:, 1] - .012); c.seam('rib', lambda p: p[:, 2] - .940, lambda q: np.abs(q[:, 0]) < .26); c.seam('cuff', lambda p: ts - .055 - arm_t(b, p), lambda q: np.abs(q[:, 0]) > .3)
    M = c.finish(.0220, limb_up); D = M.sub(); W = (shoulder_rule(garment_weights(D, b, top_rule(.9), 25), D.P0, b.J)); sl = lambda p: (np.abs(p[:, 0]) > .28) & (p[:, 2] > 1.0); rib_ = lambda p: np.where(sl(p), arm_t(b, p) > ts - .055, p[:, 2] < .940)
    def ease(m): s, r = sl(m), rib_(m); return np.where(r, .90, np.where(s, 1.06, 1.05)), np.where(r, 1.0, np.where(s, 1.16, 1.09))
    x, B = simulate(D, W, b, amt=.8, ease=ease, bend=3e-5, thick=.006, coll=G, pins=(D.seam('neck'), .1)); B = fit10(b, M, B, W)
    def ph(c): jersey(c, NE, .92); ribbing(c, rib_(c.p0) * 1., None, .0056, .0012, .20); c.seam(['armhole', 'side', 'rib', 'cuff'], .0014); c.stitch(c.runs(['armhole', 'rib', 'cuff'], .004), HI); print_(c); c.mix(HI, c.wear(.35)); shade(c)
    ho = Layer('hoodie', M, B, W, ph, .0052, .009); ho.elbow = True; L.append(ho); p, o = ho.at((0, -.17, 1.040))
    def pk(c): jersey(c, NE, .92); [c.stitch(c.runs(['edge'], d), HI) for d in (.0045, .009)]; c.mix(HI, c.wear(.5)); shade(c)
    L.append(applique('pocket', ho, o + np.array([[-.140, -.088], [.140, -.088], [.140, -.030], [.090, .080], [-.090, .080], [-.140, -.030]]), pk, p, .004, .009, .0230, .006, .003))
    R = ring(ho.M1, ho.P1, 'neck'); c0 = R.mean(0); a = np.arctan2(R[:, 0] - c0[0], -(R[:, 1] - c0[1])); o = np.argsort(a); n = 56; nr = 13; ph_ = np.linspace(-np.pi, np.pi, n, endpoint=False); R = np.stack([np.interp(ph_, a[o], R[o, q], period=2 * np.pi) for q in range(3)], 1)
    for _ in range(4): R = .5 * R + .25 * (np.roll(R, 1, 0) + np.roll(R, -1, 0))
    e = nrm((R - c0) * [1, 1, 0]); bk = ss(.40, .97, (1 - np.cos(ph_)) / 2)[:, None, None]
    fr_ = np.array([(.004, -.014), (.012, .004), (.017, .016), (.013, .025), (.003, .026), (-.005, .018), (-.007, .006), (-.006, -.012)]); ba = np.array([(.006, -.016), (.018, -.040), (.026, -.110), (.040, -.172), (.074, -.160), (.082, -.080), (.052, .012), (.006, .016)])
    pf = (1 - bk) * fr_[None] + bk * ba[None]; pf = np.stack([spline(q, nr) for q in pf]); pf[..., 0] += .30 * np.maximum(-pf[..., 1] - .02, 0) * bk[..., 0]; P = R[:, None] + e[:, None] * pf[..., :1] + np.array([0, 0, 1.]) * pf[..., 1:]
    P += e[:, None] * ((.005 * np.sin(ph_ * 9) + .004 * np.sin(ph_ * 5 + 1))[:, None, None] * bk * np.sin(np.linspace(0, np.pi, nr))[None, :, None]); G0 = collider(b, [ho], None, 0, .001).astype(np.float64); s_ = P.shape; P = push_out(P.reshape(-1, 3), G0, LO, H, np.full(s_[0] * s_[1], .004))[0].reshape(s_)
    M = sheet(np.swapaxes(P, 0, 1), ('base', '', 'in', ''), True); D = M.sub(); W = garment_weights(D, b, torso_rule, 40); B = D.P # shaped, not simulated: hanging free it slid up into a collar
    def pd(c): jersey(c, NE, .92); um = c.l.M.uv[..., 0].max(); [c.stitch([(0, np.stack([np.linspace(0, um, 600), np.full(600, y)], 1))], HI, .0010) for y in (.012, c.v.max() * .62)]; c.mix(HI, c.wear(.4)); shade(c)
    hd = Layer('hood', M, B, W, pd, .003, 0, .85, hide='outer'); L.append(hd); Gc = collider(b, [ho, hd], None, 0, .001)
    for g in (1, -1):
        C = spline([(g * .034, -.112, 1.425), (g * .042, -.145, 1.392), (g * .046, -.170, 1.33), (g * (.05 + .004 * g), -.185, 1.235 + .012 * g)], 14); C = hug(C, Gc, .0045, 4); M = tube(C, (0, -1, .2), .0066, .0066, 5); D = M.sub()
        def pc(c): c.base('#efe6cc'); c.rough[:] = .85; a = np.sin(c.v * 2 * np.pi / .006 + c.u * 900); c.h += a * .0004; c.mul(.9 + .1 * a); c.mix('#8f8a80', c.v > c.l.M.uv[..., 1].max() - .016); shade(c)
        L.append(Layer('cord', M, D.P, follow(D.P, [ho], 10, 6, D.T), pc, .001, 0, 1.0, 0, 'outer'))
    return L
def aloha_mask(im):
    """1 where the print shows its ground colour, which takes the tint"""
    d = np.abs(im - rgb('#1c5c50')).max(-1); return ss(.02, .004, d).astype(np.float32)
def bra_():
    """what women wear under the open shirt; build the bra first"""
    q = [Under(q) for q in pickle.load(open(f'{TMP}/me_f/top_bra/under.pkl', 'rb'))]; 
    for l in q: l.on = 'f'; l.edge = np.isin(np.arange(len(l.P1)), l.bd)
    return q
def open_front(b, gap, y=.012): return lambda p: np.maximum(np.abs(p[:, 0]) - gap(p[:, 2]), p[:, 1] + y)
def aloha(b):
    b.puff = top_room; G = top_layers(b); ts = .220; (P, T), F = top_shell(b, .013, (.080, .094, ts), ecyl(.0, [(.82, .200, .158), (1.0, .196, .156), (1.2, .194, .158), (1.36, .14, .10)]), .04, 25, .009, .84); c = Cutter(P, T); c.trim('hem', lambda p: p[:, 2] - .868); c.trim('neck', neck_f(b)); gap = lambda z: np.interp(z, [.85, 1.05, 1.25, 1.42], [.100, .080, .062, .052])
    c.trim('front', open_front(b, gap)); c.trim('sleeve', lambda p: np.where(np.abs(p[:, 0]) < .2, .05, ts - arm_t(b, p))); c.seam('armhole', armhole(b, F, .010)); c.seam('side', lambda p: p[:, 1] - .012); M = c.finish(.0190, limb_up); D = M.sub(); W = shoulder_rule(garment_weights(D, b, top_rule(), 30), D.P0, b.J); x, B = simulate(D, W, b, amt=.8, ease=(1.05, 1.06), bend=6e-5, thick=.005, coll=G, pins=(D.seam('neck'), .25), fr=.7); B = fit10(b, M, B, W, .005, bra_()); im = aloha_print(); mk = aloha_mask(im); im = np.where(mk[..., None] > .5, rgb('#b4b4b4').astype(np.float32), im); im4 = np.dstack([im, mk])
    def ps(c):
        printed(c, im4, .30) if 0 else None; S = 1024; pad = np.pad(im4, ((0, 1), (0, 1), (0, 0)), 'wrap'); u = np.mod(c.u + c.piece * .173, .30) / .30 * S; v = np.mod(-c.v + c.piece * .091, .30) / .30 * S; q = np.stack([look(pad[..., k].copy(), u, v) for k in range(4)], 1); c.col[:] = q[:, :3]; c.tint[:] = q[:, 3]
        c.rough[:] = .62; weave(c, .0018, .00006, .03); c.mul(.94 + .1 * c.noise(.09, 3)); c.seam(['armhole', 'side']); th = '#e4dfc6'; c.stitch(c.runs(['front'], .024) if c.l.name == 'shirt' else [], th, .0008); c.stitch(c.runs(['hem', 'sleeve'], .018), th, .0008); c.stitch(c.runs(['e1', 'e2', 'leaf'], .005), th, .0008)
        if c.l.name == 'shirt':
            for p, U in c.runs(['front'], .012):
                if c.l.M.P0[c.l.M.T[c.l.M.pid == p]].reshape(-1, 3)[:, 0].mean() < 0: continue
                l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(U, axis=0), axis=1))]; [button(c, *c.local(p, [np.interp(t, l, U[:, j]) for j in (0, 1)]), '#e9dcc0', .0060) for t in np.arange(.05, l[-1] - .02, .085)]
            p, o = c.l.at((.110, -.14, 1.27)); x, y = c.local(p, o); pocket(c, x, y, .095, .105, th, .008, d=.004, double=False)
        c.mix(HI, c.wear(.18)); shade(c)
    sh = Layer('shirt', M, B, W, ps, .0042, .009); return [sh, collar('collar', sh, b, collider(b, [sh], None, 0, .001), ps, .018, .052, .030, .022, 34, .0026, flat=.55)]

def jacket(b):
    """baseball jacket, open, over a plain tee that belongs to the item; mode['tarp'] paints the same cut as striped market-bag tarpaulin"""
    b.puff = top_room; G = top_layers(b); L = []; mode = {'tarp': False, 'camo': False}; (P, T), F = top_shell(b, .0095, None, ecyl(.006, [(.86, .184, .140), (1.0, .178, .134), (1.2, .176, .140), (1.34, .13, .10)]), .035, 35, .006, .86); c = Cutter(P, T); c.trim('hem', lambda p: p[:, 2] - .882 - .022 * ss(-.02, .08, p[:, 1])); c.trim('neck', neck_f(b, -.004, .006)); c.trim('arm', tank_arm(b, F, .012, 1.40, 1.26, .10)); c.seam('side', lambda p: p[:, 1] - .012)
    M = c.finish(.0200); D = M.sub(); W = garment_weights(D, b, top_rule(), 25); x, B = simulate(D, W, b, amt=.8, ease=(1.02, 1.05), bend=6e-5, coll=G, pins=(D.seam('neck'), .1), thick=.0045); B = fit10(b, M, B, W)
    def pt(c): jersey(c, '#26241f' if mode['tarp'] else '#e8e2d2', .9); e = c.lines(c.runs(['neck'], 0), .038); ribbing(c, e, None, .0036, .0007, .13); c.h += e * .0005; th = '#3a3730' if mode['tarp'] else '#cfc7b2'; c.stitch(c.runs(['neck'], .0195), th, .0009); c.stitch(c.runs(['hem'], .018), th, .0009); shade(c)
    te = Layer('tee', M, B, W, pt, .0040, .012); te.mode = mode; te.inset = .010; te.drop = lambda c: (np.abs(c[:, 0]) > .145) & (c[:, 2] > 1.02); L.append(te); G2 = np.minimum(G, collider(b, [te], 'guard', .8, .003))
    ts = .520; (P, T), F = top_shell(b, .021, (.077, .061, ts), ecyl(.008, [(.85, .196, .152), (1.0, .200, .154), (1.2, .200, .158), (1.36, .15, .11)]), .045, 28, .012, .84); c = Cutter(P, T); gap = lambda z: np.interp(z, [.85, 1.05, 1.25, 1.44], [.082, .072, .064, .056])
    c.trim('hem', lambda p: p[:, 2] - .872); c.trim('neck', neck_f(b, -.002, .002)); c.trim('front', open_front(b, gap)); c.trim('sleeve', lambda p: np.where(np.abs(p[:, 0]) < .3, .05, ts - arm_t(b, p))); c.seam('armhole', armhole(b, F, .010)); c.seam('side', lambda p: p[:, 1] - .016); c.seam('rib', lambda p: p[:, 2] - .932, lambda q: np.abs(q[:, 0]) < .27); c.seam('cuff', lambda p: ts - .055 - arm_t(b, p), lambda q: np.abs(q[:, 0]) > .3)
    M = c.finish(.0216, limb_up); D = M.sub(); W = (shoulder_rule(garment_weights(D, b, top_rule(.9), 30), D.P0, b.J)); sl = lambda p: (np.abs(p[:, 0]) > .28) & (p[:, 2] > 1.0); rib_ = lambda p: np.where(sl(p), arm_t(b, p) > ts - .055, p[:, 2] < .932)
    def ease(m): s, r = sl(m), rib_(m); return np.where(r & s, .80, np.where(r, .92, np.where(s, 1.05, 1.03))), np.where(r, 1.0, np.where(s, 1.12, 1.05))
    x, B = simulate(D, W, b, amt=.8, ease=ease, bend=1.5e-5, thick=.006, coll=G2, pins=(D.seam('neck'), .3), fr=.7); B = fit10(b, M, B, W)
    RED, WHI, BLU = '#b5302a', '#e6e3da', '#27498a'
    def round_arm(p, n=7):
        """stripe coordinate once round the arm: a whole number of repeats, so that no stripe breaks at a cut between two pieces of a sleeve"""
        a = b.J['uarmL']; return np.arctan2(a[1] - p[:, 1], (np.abs(p[:, 0]) - a[0] + p[:, 2] - a[2]) * Q) / (2 * np.pi) * n * .088 + .058
    def tarp(c, u):
        s = np.mod(u, .088); c.base(WHI); c.mix(RED, (s < .028) * 1.); c.mix(BLU, ((s > .044) & (s < .072)) * 1.); c.mix(BLU, band(s, .036, .0036)); c.mix(RED, band(s, .080, .0036)); a, b_ = np.sin(c.u * 2 * np.pi / .0046), np.sin(c.v * 2 * np.pi / .0046); q = a * b_; c.h += np.abs(q) * .00022; c.mul(.90 + .14 * np.abs(q)); c.rough[:] = .42 + .16 * c.noise(.03, 4); mottled(c, .06, .09, 5)
    def rib(c, k, d):
        """knitted rib with two stripes; k where, d distance from the open edge"""
        col, st_ = (BLU, WHI) if mode['tarp'] else (NE, CR); c.mix(col, k * 1.); ribbing(c, k * 1., None, .0056, .0012, .20); [c.mix(st_, k * band(d, a, .0085)) for a in (.020, .036)]; c.rough[:] = np.where(k > .5, .9, c.rough)
    def edge_d(c, z): return np.where(sl(c.p0), ts - arm_t(b, c.p0), c.p0[:, 2] - z)
    def pj(c):
        sv = np.zeros(int(c.l.M.pid.max()) + 1); cx = np.abs(c.l.M.P0[c.l.M.T].mean(1)[:, 0]); [sv.__setitem__(p, cx[c.l.M.pid == p].mean() > .25) for p in np.unique(c.l.M.pid)]; sv = sv[c.piece] > .5; th = '#d8d4c8' if mode['tarp'] else HI
        if mode['tarp']: far = np.array([cx[c.l.M.pid == p].mean() if (c.l.M.pid == p).any() else 0 for p in range(len(cx))][:int(c.l.M.pid.max()) + 1]) > .2; tarp(c, np.where(far[c.piece], round_arm(c.p0), c.u))
        else: c.base(NE); c.rough[:] = .88; mottled(c, .06, .05, 3); weave(c, .0021, .00012, .05); c.mix(CR, sv * ~rib_(c.p0) * 1.); c.rough[:] = np.where(sv, .50 + .1 * c.noise(.02, 6), c.rough); c.h += sv * c.noise(.004, 7) * .00025
        rib(c, rib_(c.p0) * 1., edge_d(c, .872)); c.seam(['armhole', 'side', 'rib', 'cuff'], .0014); c.stitch(c.runs(['armhole'], .005), th if mode['tarp'] else CRD); c.stitch(c.runs(['front'], .022), th, .0009); c.mul(1 - .25 * c.lines(c.runs(['front'], .0245), .0012))
        for g in (1, -1): # slanted welt pockets
            p, o = c.l.at((g * .135, -.14, 1.035)); x, y = c.local(p, o); a = .42 * g * (1 if c.l.at((g * .16, -.13, 1.035), p)[1][0] > o[0] else -1) * g; q, _ = sdbox(x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a), .018, .120, .003); c.mix(CR if not mode['tarp'] else WHI, ss(.0006, -.0004, q)); c.h += ss(.001, -.001, q) * .0010; c.mul(1 - .4 * band(q, .0006, .0014))
        for p, U in c.runs(['front'], .012): # snaps on the left edge
            if c.l.M.P0[c.l.M.T[c.l.M.pid == p]].reshape(-1, 3)[:, 0].mean() < 0: continue
            l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(U, axis=0), axis=1))]
            for t in np.arange(.045, l[-1] - .02, .088): x, y = c.local(p, [np.interp(t, l, U[:, j]) for j in (0, 1)]); r = np.hypot(x, y); m = ss(.0088, .0080, r); c.mix('#efe8d6', m); c.h += m * .0014 - ss(.0050, .0040, r) * .0005; c.mul(1 - .35 * band(r, .0090, .0014)); c.rough[:] = np.where(m > .5, .34, c.rough)
        c.mix('#f2efe6' if mode['tarp'] else HI, c.wear(.35)); shade(c, .5)
    ja = Layer('jacket', M, B, W, pj, .0052, .010, soft=2); ja.elbow = True; ja.reach = .09; ja.margin = .06; ja.inset = .004; L.append(ja)
    R = resample(ring(ja.M1, ja.P1, 'neck'), 44); R = R[::-1] if R[0, 0] > R[-1, 0] else R
    for _ in range(3): R[1:-1] = (R[:-2] + R[2:] + 2 * R[1:-1]) / 4
    a, h_ = b.J['neck'], b.J['head']; ax = nrm(h_ - a); q = R - a; r = nrm(q - np.outer(q @ ax, ax)); s = np.abs(np.linspace(-1, 1, len(R))); hgt = 1 - .45 * ss(.72, 1, s); prof = [(.004, -.010), (.007, .004), (.007, .018), (.003, .032), (-.002, .035), (-.006, .030), (-.006, .012), (-.005, -.006)]
    P = np.stack([R + r * o + ax * (z * np.where(z > 0, hgt, 1))[:, None] for o, z in prof]); sh = P.shape; P = push_out(P.reshape(-1, 3), collider(b, [te], None, 0, .001).astype(np.float64), LO, H, np.full(sh[0] * sh[1], .003))[0].reshape(sh); M = sheet(P, ('base', 'e1', 'in', 'e2'), False, lambda p: p - (a + np.outer((p - a) @ ax, ax))); D = M.sub()
    def pn(c): c.base(BLU if mode['tarp'] else NE); c.rough[:] = .9; rib(c, np.ones(len(c.u)), c.v - .006); c.mix(HI if not mode['tarp'] else WHI, c.wear(.3)); shade(c, .5)
    L.append(Layer('collar', M, D.P, follow(D.P, [ja], 10, 8, D.T), pn, .003, 0, .9, 1)); return L

def neckTowel(b):
    """ice's towel, hung a little further out so that it also lies over a tee"""
    b.puff = None; k = b.J['neck']; C = spline([(.092, -.175, 1.03), (.090, -.168, 1.20), (.086, -.125, 1.36), (.088, -.04, 1.462), (.075, .055, 1.515), (.0, .098, 1.525), (-.075, .055, 1.515), (-.088, -.04, 1.462), (-.086, -.125, 1.36), (-.086, -.165, 1.24), (-.088, -.174, 1.10)], 74); G = b.field(); G0 = G.astype(np.float64); C = hug(C, G, .026, 3); C = resample(C, 66); up = grad(G, C)
    for _ in range(10): up[1:-1] = nrm(up[:-2] + up[1:-1] + up[2:])
    a = np.linspace(-1, 1, 9)
    def pr(t): e = ss(.0, .30, min(t, 1 - t)); w = .092 - .030 * e; return np.stack([a * w / 2, .004 + (.012 * (1 - a * a) + .005 * np.sin(a * 6.5 + 8 * t)) * (.35 + .65 * e)], 1)
    P = np.swapaxes(sweep(C, up, pr), 0, 1); s_ = P.shape; P = push_out(P.reshape(-1, 3), G0, LO, H, np.full(s_[0] * s_[1], .020))[0].reshape(s_)
    M = sheet(P, ('end', 'e1', 'end', 'e2'), False, lambda q: grad(G, q)); D = M.sub(); W = garment_weights(D, b, torso_rule, 30); x, B = simulate(D, W, b, amt=.8, ease=(1.12, 1.02), bend=6e-6, thick=.019, fr=.9, frames=70, selfr=.006, pins=(np.arange(len(D.P0)), np.where(D.P0[:, 1] > .0, .05, .006 + .02 * ss(1.15, 1.35, D.P0[:, 2]))))
    def pt(c):
        c.base('#dfe9ee'); c.rough[:] = .95; n = c.noise(.0034, 4, 2); c.h += n * .0016; c.mul(.80 + .26 * n); mottled(c, .05, .07, 2); L_ = c.l.M.uv[..., 1].max(); e = np.minimum(c.v, L_ - c.v)
        for q, w in ((.040, .010), (.056, .004), (.064, .004)): m = np.abs(e - q) < w / 2; c.mix('#3b7fae', m * .9); c.h -= m * .0006
        c.stitch(c.runs(['end'], .006), '#b8c6cd'); shade(c, .6)
    return [Layer('towel', M, B, W, pt, .006, .010, .9)]

BOTTOMS = dict(jeans=jeans, cargo=cargo, shorts=shorts, boxing=boxing); TOPS = dict(tank=tank, tee=tee, bra=bra, hoodie=hoodie, aloha=aloha, jacket=jacket, neckTowel=neckTowel)
FIXED = {'bottom_camo', 'top_tarp', 'acc_neckTowel'}
def main():
    from PIL import Image, ImageFilter; global TOPS
    a = argparse.ArgumentParser(); a.add_argument('--items', required=True); a.add_argument('--stage', default='all'); a.add_argument('--size', type=int, default=2048); A = a.parse_args(); S = A.size
    for item in A.items.split(','):
        t0 = time.time(); slot, k = item.split('_'); body = 'me_f' if item == 'top_bra' else 'me_m'; key = f'{body}/{item}'; d = f'{TMP}/{key}'; os.makedirs(d, exist_ok=True); b = Body(body)
        L = (BOTTOMS if slot == 'bottom' else TOPS)[k](b); print(item, f'{time.time() - t0:.0f}s layers', [(l.name, len(l.P)) for l in L])
        settle(b, L, dressed=True); pickle.dump([(l.P1, l.W1, l.M1.T, l.M1.border()) for l in L if len(l.P) > 100], open(d + '/under.pkl', 'wb'))
        cover(L); [l.__setattr__('keep', l.keep & ~l.drop(l.P1[:l.n0][l.M.T].mean(1))) for l in L if hasattr(l, 'drop')]; pack_uv(L, S); low = lowmesh(L); np.savez(d + '/low.npz', **low); np.savez(d + '/dense.npz', **densemesh(L, b)); print(f'  {time.time() - t0:.0f}s geometry')
        if A.stage == 'geo': continue
        blender('bake', key); ao = lambda g: np.asarray(Image.open(f'{d}/ao{g}.png').convert('L').filter(ImageFilter.GaussianBlur(1.6)).resize((S, S), Image.BICUBIC), np.float32)
        for name in [item] + (['bottom_camo'] if item == 'bottom_cargo' else ['top_tarp'] if item == 'top_jacket' else []):
            X_ = Tex(L, low, S); m = X_.m; lo_ = np.array([l.hide == 'outer' for l in L])[X_.lay]; a0 = ao(0)[m] / 255; X_.ao[:] = .38 + .62 * np.clip((np.where(lo_, ao(1)[m] / 255, a0) if lo_.any() else a0) * 1.15, 0, 1)
            x_, z_ = X_.P0[:, 0], X_.P0[:, 2]; k_ = np.exp(-(x_ / .10) ** 2) * ss(.50, .60, z_) * ss(.97, .88, z_) * ~lo_; X_.ao[:] += np.maximum(.84 - X_.ao, 0) * k_
            X_.ao[:] += np.maximum(.82 - X_.ao, 0) * ss(.26, .34, z_) * ss(.80, .72, z_) * (slot == 'bottom') # no black fold behind a knee
            if name not in FIXED: X_.tint = np.zeros(len(X_.ao))
            if hasattr(L[0], 'mode'): L[0].mode['camo'] = name == 'bottom_camo'; L[0].mode['tarp'] = name == 'top_tarp'
            for i, l in enumerate(L): c = Ctx(X_, i); l.paint(c); c.done()
            finish_maps(X_, f'{SRC}/parts/me/{name}')
            size = 512 if slot == 'acc' else 1024
            for q in ('color', 'normal', 'orm'): f = f'{SRC}/parts/me/{name}_{q}.png'; im = Image.open(f); Image.merge(im.mode, [ch.resize((size, size), Image.LANCZOS) for ch in im.split()]).save(f)
            if name == 'bottom_camo': import shutil; [shutil.copy(f'{SRC}/parts/me/{item}_{q}.png', f'{SRC}/parts/me/{name}_{q}.png') for q in ('normal', 'orm')]
            blender('item', key, name, name, '' if name in FIXED else slot, str(size))
        print(f'  {time.time() - t0:.0f}s done')
if __name__ == '__main__': main()
