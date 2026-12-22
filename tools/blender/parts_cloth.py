# Clothes of the eight fighters. System Python: python tools/blender/parts_cloth.py --ids tuna,scale [--stage geo|all]
# → blender_src/parts/<id>/cloth.blend with cloth_color/_normal/_orm.png. Blender is called for the bodies, the occlusion bake and the .blend.
import sys, argparse, subprocess, time
from cloth_kit import *
BLENDER = os.environ.get('BLENDER', 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'); THREAD = '#d9d2bf'
def blender(*a):
    r = subprocess.run([BLENDER, '-b', '--factory-startup', '-P', HERE + '/cloth_blender.py', '--', *a], capture_output=True, text=True, encoding='utf8', errors='replace'); o = r.stdout + r.stderr
    if 'Traceback' in o or r.returncode: print(o[-3000:]); raise SystemExit('blender failed')
def puff(boot, h): return lambda v: boot * ss(h + .02, h - .02, v[:, 2]) * (np.abs(v[:, 0]) < .3)
outer = lambda c: abs(c[0]) > .13 or c[2] > .8

def wrench(b):
    b.puff = puff(.016, .22); L = []; O = '#b85a1e'; CR = '#e8dfc8'
    # charcoal tank, tucked in
    (P, T), F = top_shell(b, .005, lo=.90, taut=40, gap=.0045); c = Cutter(P, T); xs = b.J['uarmL'][0]
    c.trim('hem', lambda p: p[:, 2] - .96); c.trim('neck', u_line(b, 1.355, 1.435, .092)); c.trim('arm', tank_arm(b, F)); c.seam('side', lambda p: p[:, 1] - .012)
    M = c.finish(.0155); D = M.sub(); W = garment_weights(D, b, tank_rule); x, B = simulate(D, W, b, amt=.8, ease=(1.02, 1.05), bend=4e-5, pins=(D.seam('hem'), .3), thick=.0042, short=[(D.seam('neck'), .97), (D.seam('arm'), .97)])
    W, B = snug(b, D, B, W)
    def pt(c):
        jersey(c, '#2b2c2e', .9, .0042); e = c.lines(c.runs(['neck', 'arm'], .0), .026); c.h += e * .0004; c.mul(1 - .12 * e); c.stitch(c.runs(['neck', 'arm'], .0125), '#3c3d40', .0009); c.seam(['side']); smudge(c, '#101010', .55); c.mix('#5c5d60', c.wear(.35)); shade(c)
    L.append(Layer('tank', M, B, W, pt, .0022, .012, .92))
    L[-1].hide = 'under' # nothing is dropped below the roll: it twists away in kicks
    # coveralls
    M, B, W = trousers(b, lambda p: 1.022 + .25 * (p[:, 1]) - p[:, 2], .055, .0155, (1.07, 1.15), 1.0, .3, .9, hug_=False, off=.012, thigh=.106, open_=.090, sim=dict(bend=4e-4)); cov = Layer('coverall', M, B, W, None, .003, .016); cov.hide = 'under'
    def pc(c):
        c.base(O); c.rough[:] = .86; weave(c, .0024, .00014, .06); mottled(c, .09, .12); mottled(c, .05, .02, 7); s = c.lines(c.runs(['side'], 0, lambda q: abs(q[0]) > .135 or q[2] > .85), .038); c.mix(CR, s > .5); c.h += s * .0004
        c.stitch(c.runs(['side'], .0165, lambda q: abs(q[0]) > .135 or q[2] > .85), '#c9bfa6'); c.seam(['side', 'centre']); c.stitch(c.runs(['centre'], .004), '#e08a45'); c.stitch(c.runs(['centre'], .009), '#e08a45'); c.stitch(c.runs(['hem'], .013), '#e08a45')
        k = np.exp(-((c.p0[:, 2] - .50) / .09) ** 2) * (c.p0[:, 1] < 0); c.mix('#d98a52', .35 * k * c.noise(.05, 9)); c.mix('#e0a070', c.wear(.55)); low = ss(.30, .06, c.p0[:, 2]); dirt(c, '#4a2c18', .55 * low); smudge(c, '#3a2214', .33 * ss(.95, .6, c.p0[:, 2]), 33, .035); shade(c)
    cov.paint = pc; L.append(cov)
    for g in (1, -1): # cargo pocket with flap on the outer thigh
        p, o = cov.at((g * .20, .012 - .038, .63)); up = lambda dx, dy: o + np.array([dx, dy]); s = 1 if cov.at((g * .19, -.06, .63), p)[1][0] > o[0] else -1; cx = s * .030
        def pp(c, flap=False):
            c.base(O); c.rough[:] = .86; weave(c, .0024, .00014, .06); mottled(c, .1, .05, 3); r = [(0, c.l.M.uv[c.l.M.pid == 0].reshape(-1, 2)[:0])]; c.stitch(c.runs(['edge'], .005), '#e08a45'); c.stitch(c.runs(['edge'], .010), '#e08a45'); c.mix('#e0a070', c.wear(.8)); smudge(c, '#3a2214', .4, 41, .05); shade(c)
        L.append(applique('pocket', cov, [up(cx - .072, -.10), up(cx + .072, -.10), up(cx + .072, .075), up(cx - .072, .075)], pp, p, .004, .009, .0145, .006, .003)); L.append(applique('flap', cov, [up(cx - .076, .034), up(cx, .022), up(cx + .076, .034), up(cx + .076, .088), up(cx - .076, .088)], pp, p, .0175, .003, .0145, .006, .003))
    # the rolled-down top: bunched cloth round the waist, sleeves knotted in front
    R = ring(cov.M1, cov.P1, 'waist'); n = 78; R = resample(R, n, True); ctr = R.mean(0); rad = nrm((R - ctr) * [1, 1, 0]); prof = [(.002, -.082), (.016, -.074), (.024, -.050), (.027, -.024), (.026, -.002), (.021, .012), (.012, .020), (-.003, .014)]; G = np.stack([R + rad * a + [0, 0, z] for a, z in prof]); Gt = collider(b, [L[0]], None, 0, .001)
    for i, f in ((-3, .25), (-2, .6), (-1, 1.)): G[i] -= grad(Gt, G[i]) * (f * (samp(Gt, G[i]) - (.004 if i == -1 else .012)))[:, None] # the top edge lies on the tank
    M = sheet(G, ('low', '', 'high', ''), True); D = M.sub(); W = follow(D.P, [cov], 6, 6, D.T); zz = ss(-.03, .012, D.P[:, 2] - R[cKDTree(R[:, :2]).query(D.P[:, :2])[1], 2])[:, None]; W = W * (1 - zz) + follow(D.P, [L[0]], 6, 6, D.T) * zz; x, B = simulate(D, W, b, amt=.9, flat=False, ease=(1.06, 1.55), bend=3e-5, pins=(np.r_[D.seam('low'), D.seam('high')], .35), coll=collider(b, [L[0], cov], 'guard', .9, .002), selfr=.0055, thick=np.where(np.isin(np.arange(len(D.P)), np.r_[D.seam('low'), D.seam('high')]), -.012, .004), relax=2)
    def pr(c): c.base(O); c.rough[:] = .86; weave(c, .0024, .00014, .06); mottled(c, .1, .05, 3); c.mix('#e0a070', c.wear(.8)); smudge(c, '#3a2214', .35, 45, .05); shade(c, .8)
    roll = Layer('roll', M, B, W, pr, .003, 0, .85, hide='outer'); L.append(roll)
    Gc = collider(b, [cov, roll], None, 0, .001); zc = ctr[2] - .022
    K = hug(np.array([[0, -.20, zc]]), Gc, .016, 1)[0]
    def ps(c):
        pr(c); q = ss(.055, .05, c.l.M.uv[..., 1].max() - c.v) if c.l.name == 'tail' else 0; c.mul(1 - .25 * band(c.v, c.l.M.uv[..., 1].max() - .055, .002) * (c.l.name == 'tail')); 
        if c.l.name == 'tail': c.stitch([(0, np.array([[u0, c.l.M.uv[..., 1].max() - y] for u0 in np.linspace(0, c.l.M.uv[..., 0].max(), 30)])) for y in (.006, .048)], '#e08a45')
    for g in (1, -1): # sleeves: round the hips to the knot
        C = hug(spline([(g * .175, .0, zc + .016), (g * .160, -.06, zc + .008), (g * .105, -.13, zc - .002), (g * .06, -.155, zc - .003), (g * .015, -.17, zc)], 20), Gc, .011); C[:5] -= nrm(C[:5] - [0, 0, C[0, 2]]) * np.array([.034, .030, .022, .013, .005])[:, None]; M = tube(C, (0, 0, 1), .050, .024, 14); D = M.sub(); r = np.random.default_rng(3 + g); W = follow(D.P, [cov], 8, 8, D.T); nn = len(D.P)
        x, B = simulate(D, W, b, amt=.9, ease=(1.06, 1.22), bend=3e-5, pins=(np.r_[D.seam('start'), D.seam('end')], .5), coll=collider(b, [cov, roll], 'guard', .9, .001), selfr=.005, relax=0, frames=70, struts=struts(D, .024)); L.append(Layer('sleeve', M, B, W, ps, .003, 0, .8, hide='outer'))
        C = K + spline([(g * -.012, .004, -.006), (g * .020, -.010, -.034), (g * .034, -.012, -.072), (g * .040, -.006, -.118), (g * .046, -.002, -.168 - .015 * g)], 16); M = tube(C, (0, -1, 0), .058, .020, 14, taper=lambda t: np.array([.72 + .45 * ss(0, .4, t), 1 - .62 * ss(.55, .95, t)])); D = M.sub(); W = follow(D.P, [cov], 24, 25, D.T)
        x, B = simulate(D, W, b, amt=.9, ease=(1.05, 1.16), bend=4e-5, pins=(D.seam('start'), .6), coll=collider(b, [cov], 'guard', .9, .003), selfr=.005, relax=0, frames=90, struts=struts(D, .02), fit=False); L.append(Layer('tail', M, B, W, ps, .003, .012, .85, hide='outer'))
    L += knot(b, K + [0, -.004, 0], cov, ps, .046, .030); return L
def knot(b, K, base, paint, w=.04, th=.026, s=1.0):
    """two interlocked short turns of cloth"""
    o = []
    for i, C in enumerate(([(-.040, .012, .012), (-.022, -.010, .020), (.004, -.022, .010), (.020, -.016, -.016), (.012, .006, -.034)], [(.040, .010, .010), (.024, -.006, .016), (.006, -.010, -.006), (-.016, -.018, -.014), (-.022, .004, -.036)])):
        C = K + spline(np.array(C) * s, 11); M = tube(C, nrm(np.array([0, -1, .25])), w, th, 14, taper=lambda t: np.array([.75 + .3 * np.sin(np.pi * t), .8 + .3 * np.sin(np.pi * t)])); D = M.sub(); W = np.repeat(follow(K[None] + [0, .03, 0], [base], 12), len(D.P), 0); r = np.random.default_rng(i); u = np.arctan2(*(D.P - D.P.mean(0))[:, [2, 0]].T); n = vnormals(D.P, D.T); f = np.sin(D.uv[..., 0].max() and (D.P @ np.array([.3, .2, 1.])) * 420 + i) * .0016; o.append(Layer('knot', M, D.P + n * f[:, None], W, paint, .003, 0, .8, hide='outer'))
    return o

def ice(b):
    b.puff = puff(.013, .20); L = []; BL = '#2a6f9e'; WH = '#e9edf0'
    M, B, W = trousers(b, lambda p: 1.005 + .15 * p[:, 1] - p[:, 2], .585, .0118, (1.10, 1.05), 1.0, .3, .9, off=.014, thigh=.110, knee=.117, open_=.118, sim=dict(bend=3e-4, thick=.004))
    def ps(c):
        satin(c, BL); o = lambda q: abs(q[0]) > .13 or q[2] > .85; s = c.lines(c.runs(['side'], 0, o), .052); c.mix(WH, s > .5); c.mul(1 - .3 * c.lines(c.runs(['side'], .026, o), .0016)); h = c.lines(c.runs(['hem'], 0), .062); c.mix(WH, h > .5); c.h += (h > .5) * .0004; c.stitch(c.runs(['hem'], .029), '#cfd6da'); c.stitch(c.runs(['hem'], .004), '#cfd6da'); c.seam(['centre', 'side']); c.stitch(c.runs(['centre'], .004), '#5b9ac4'); shade(c, .6, .7)
    sh = Layer('shorts', M, B, W, ps, .0028, .02); L.append(sh); G = collider(b, [sh], None, 0, .001)
    def pw(c): c.base(WH); c.rough[:] = .55; g = np.sin(c.u * 2 * np.pi / .0062 + 2 * c.noise(.03, 3)); c.h += g * .0008; c.mul(.96 + .04 * g); [c.stitch([(0, np.stack([np.linspace(0, c.u.max(), 400), np.full(400, y)], 1))], '#d3dadf', .0009) for y in (.008, c.v.max() - .012)]; shade(c)
    L.append(waistband('band', sh, G, [(.004, -.058), (.0065, -.050), (.0075, -.028), (.0055, -.006), (.0015, .006)], pw, 84, t=.003, hem=.010)); L[-1].margin = .010
    # towel round the neck
    k = b.J['neck']; up = lambda x, y, z: (x, y, z); C = spline([(.092, -.175, 1.03), (.090, -.168, 1.20), (.086, -.125, 1.36), (.088, -.04, 1.462), (.075, .055, 1.515), (.0, .098, 1.525), (-.075, .055, 1.515), (-.088, -.04, 1.462), (-.086, -.125, 1.36), (-.086, -.165, 1.24), (-.088, -.174, 1.10)], 74)
    G = b.field(); G0 = G.astype(np.float64); C = hug(C, G, .015, 3); C = resample(C, 78); up = grad(G, C)
    for _ in range(10): up[1:-1] = nrm(up[:-2] + up[1:-1] + up[2:])
    a = np.linspace(-1, 1, 11)
    def pr(t): e = ss(.0, .30, min(t, 1 - t)); w = .092 - .030 * e; return np.stack([a * w / 2, .004 + (.012 * (1 - a * a) + .005 * np.sin(a * 6.5 + 8 * t)) * (.35 + .65 * e)], 1)
    P = np.swapaxes(sweep(C, up, pr), 0, 1); s_ = P.shape; P = push_out(P.reshape(-1, 3), G0, LO, H, np.full(s_[0] * s_[1], .007))[0].reshape(s_)
    M = sheet(P, ('end', 'e1', 'end', 'e2'), False, lambda q: grad(G, q)); D = M.sub(); W = garment_weights(D, b, torso_rule, 30); x, B = simulate(D, W, b, amt=.8, ease=(1.12, 1.02), bend=6e-6, thick=.0065, fr=.9, frames=70, selfr=.006, pins=(np.arange(len(D.P0)), np.where(D.P0[:, 1] > .0, .05, .006 + .02 * ss(1.15, 1.35, D.P0[:, 2]))))
    def pt(c):
        c.base('#dfe9ee'); c.rough[:] = .95; n = c.noise(.0034, 4, 2); c.h += n * .0016; c.mul(.80 + .26 * n); mottled(c, .05, .07, 2); L_ = c.l.M.uv[..., 1].max(); e = np.minimum(c.v, L_ - c.v)
        for a, w in ((.040, .010), (.056, .004), (.064, .004)): m = np.abs(e - a) < w / 2; c.mix('#3b7fae', m * .9); c.h -= m * .0006
        c.stitch(c.runs(['end'], .006), '#b8c6cd'); shade(c, .6)
    L.append(Layer('towel', M, B, W, pt, .006, .010, .9, hide='outer')); return L

def basil(b):
    b.puff = puff(.013, .17); L = []; Y = '#e2a62b'; RD = '#7a1f12'; BK = '#26241f'
    M, B, W = trousers(b, lambda p: 1.0 - p[:, 2], .60, .0155, (1.08, 1.06), 1.0, .3, .9, off=.012, thigh=.108, knee=.116, open_=.116, sim=dict(bend=1e-4))
    def ps(c):
        c.base(BK); c.rough[:] = .8; weave(c, .0022, .0001, .06); mottled(c, .1, .08); o = lambda q: abs(q[0]) > .12 or q[2] > .85; s = c.lines(c.runs(['side'], 0, o), .030); c.mix(Y, s > .5); h = c.lines(c.runs(['hem'], 0), .044); c.mix(Y, h > .5); c.h += (h > .5) * .0003; c.stitch(c.runs(['hem'], .020), '#f0c860'); c.stitch(c.runs(['hem'], .024), '#4a463c'); c.seam(['centre', 'side']); c.stitch(c.runs(['centre'], .004), '#4a463c'); c.mix('#58544a', c.wear(.4)); shade(c)
    sh = Layer('shorts', M, B, W, ps, .0028, .018); L.append(sh)
    ts = .505; (P, T), F = top_shell(b, .016, (.071, .060, ts), ecyl(.012, [(.86, .168, .128), (1.0, .176, .134), (1.2, .178, .142), (1.36, .13, .10)]), .04, 30, .008, .88); c = Cutter(P, T)
    c.trim('hem', lambda p: p[:, 2] - .925); c.trim('neck', neck_f(b, .0, .004)); c.trim('sleeve', lambda p: np.where(np.abs(p[:, 0]) < .3, .05, ts - arm_t(b, p))); c.seam('armhole', armhole(b, F, .012)); c.seam('side', lambda p: p[:, 1] - .012); c.seam('rib', lambda p: p[:, 2] - .978, lambda q: np.abs(q[:, 0]) < .24); c.seam('cuff', lambda p: ts - .055 - arm_t(b, p), lambda q: np.abs(q[:, 0]) > .3)
    M = c.finish(.0165, limb_up); D = M.sub(); W = garment_weights(D, b, top_rule(.9), 25)
    def ease(m): t = arm_t(b, m); s = (np.abs(m[:, 0]) > .26) & (m[:, 2] > 1.0); r = np.where(s, t > ts - .055, m[:, 2] < .978); return np.where(r, .90, np.where(s, 1.06, 1.05)), np.where(r, 1.0, np.where(s, 1.17, 1.10))
    G = collider(b, [sh], 'guard', .8, .002); x, B = simulate(D, W, b, amt=.8, ease=ease, bend=2.5e-5, thick=.006, coll=G, pins=(D.seam('neck'), .1))
    def ph(c):
        jersey(c, Y, .92); rb = np.where((np.abs(c.p0[:, 0]) > .26) & (c.p0[:, 2] > 1.0), arm_t(b, c.p0) > ts - .055, c.p0[:, 2] < .978).astype(float); ribbing(c, rb, None, .0050, .0011, .22); c.seam(['armhole', 'side', 'rib', 'cuff'], .0014); [c.stitch(c.runs(['armhole', 'rib', 'cuff'], d), '#c58a1c') for d in (.004,)]
        fr = c.p0[:, 1] < -.02; bk = c.p0[:, 1] > .03; tx = text_mask(c, c.p0[:, 0], c.p0[:, 2] - 1.285, '塔塔', .080) * fr; ink = np.clip(tx * (.86 + .14 * c.noise(.004, 8)), 0, 1); c.mix(RD, ink); c.h += tx * .00025; tb = text_mask(c, -c.p0[:, 0], c.p0[:, 2] - 1.235, '趁熱', .125) * bk; c.mix(RD, tb * (.86 + .14 * c.noise(.004, 8))); c.h += tb * .00025; c.rough -= .25 * np.maximum(tx, tb); c.mix('#efc466', c.wear(.35)); smudge(c, '#b87a1c', .35 * ss(1.25, 1.0, c.p0[:, 2]), 61, .04); shade(c)
    ho = Layer('hoodie', M, B, W, ph, .004, .012); L.append(ho); p, o = ho.at((0, -.16, 1.075)); uu = 1
    def pk(c): jersey(c, Y, .92); c.stitch(c.runs(['edge'], .0045), '#c58a1c'); c.stitch(c.runs(['edge'], .009), '#c58a1c'); c.mix('#efc466', c.wear(.5)); shade(c)
    L.append(applique('pocket', ho, o + np.array([[-.128, -.088], [.128, -.088], [.128, -.030], [.082, .078], [-.082, .078], [-.128, -.030]]), pk, p, .004, .009, .0155, .006, .003))
    # hood lying on the back
    R = ring(ho.M1, ho.P1, 'neck'); c0 = R.mean(0); a = np.arctan2(R[:, 0] - c0[0], -(R[:, 1] - c0[1])); o = np.argsort(a); n = 72; ph_ = np.linspace(-np.pi, np.pi, n, endpoint=False); R = np.stack([np.interp(ph_, a[o], R[o, q], period=2 * np.pi) for q in range(3)], 1)
    for _ in range(4): R = .5 * R + .25 * (np.roll(R, 1, 0) + np.roll(R, -1, 0))
    e = nrm((R - c0) * [1, 1, 0]); bk = ss(.40, .97, (1 - np.cos(ph_)) / 2)[:, None, None]
    fr_ = np.array([(.004, -.014), (.012, .004), (.017, .018), (.013, .029), (.003, .031), (-.005, .022), (-.007, .008), (-.006, -.012)]); ba = np.array([(.008, -.020), (.030, -.035), (.050, -.105), (.066, -.150), (.092, -.120), (.078, -.030), (.040, .026), (-.004, .006)])
    pf = (1 - bk) * fr_[None] + bk * ba[None]; pf = np.stack([spline(q, 17) for q in pf]); pf[..., 0] += .30 * np.maximum(-pf[..., 1] - .02, 0) * bk[..., 0]; P = R[:, None] + e[:, None] * pf[..., :1] + np.array([0, 0, 1.]) * pf[..., 1:]
    P += e[:, None] * (.004 * np.sin(ph_ * 9)[:, None, None] * bk * np.sin(np.linspace(0, np.pi, 17))[None, :, None]); G0 = collider(b, [ho], None, 0, .001).astype(np.float64); sh_ = P.shape; P = push_out(P.reshape(-1, 3), G0, LO, H, np.full(sh_[0] * sh_[1], .004))[0].reshape(sh_)
    M = sheet(np.swapaxes(P, 0, 1), ('base', '', 'in', ''), True); D = M.sub(); W = garment_weights(D, b, torso_rule, 40); ed = np.r_[D.seam('base'), D.seam('in')]; x, B = simulate(D, W, b, amt=.8, ease=(1.02, 1.0), bend=2e-5, thick=.0045, coll=collider(b, [ho], 'guard', .8, .002), pins=(ed, .7), frames=70, selfr=.006, relax=2)
    def pd(c): jersey(c, Y, .92); um = c.l.M.uv[..., 0].max(); [c.stitch([(0, np.stack([np.linspace(0, um, 600), np.full(600, y)], 1))], '#c58a1c', .0010) for y in (.012, c.v.max() * .62)]; c.mix('#efc466', c.wear(.4)); shade(c)
    hd = Layer('hood', M, B, W, pd, .003, 0, .85, hide='outer'); L.append(hd); Gc = collider(b, [ho, hd], None, 0, .001)
    for g in (1, -1):
        C = spline([(g * .034, -.105, 1.432), (g * .042, -.135, 1.395), (g * .046, -.16, 1.33), (g * (.05 + .004 * g), -.175, 1.235 + .012 * g)], 16); C = hug(C, Gc, .0045, 4); M = tube(C, (0, -1, .2), .0062, .0062, 6); D = M.sub()
        def pc(c): c.base('#efe3c4'); c.rough[:] = .85; a = np.sin(c.v * 2 * np.pi / .006 + c.u * 900); c.h += a * .0004; c.mul(.9 + .1 * a); c.mix('#8a8d90', c.v > c.l.M.uv[..., 1].max() - .016); shade(c)
        L.append(Layer('cord', M, D.P, follow(D.P, [ho], 10, 6, D.T), pc, .001, 0, 1.2, 0, 'outer'))
    return L

def apron_rule(W, P):
    """one sheet over both thighs: their share runs evenly from one side to the other"""
    W = trouser_rule(W, P); I = [BI[n + s] for n in ('thigh', 'shin') for s in 'LR']; h = W[:, I].sum(1) + W[:, BI['hips']]; W[:, I] = 0; k = .85 * ss(.99, .74, P[:, 2]) * h; t = ss(-.13, .13, P[:, 0]); t = .5 * t + .5 * np.clip(P[:, 0] / .26 + .5, 0, 1); W[:, BI['thighL']] = k * t; W[:, BI['thighR']] = k * (1 - t); W[:, BI['hips']] = h - k; return W
def scale(b):
    b.puff = puff(.014, .16); L = []; RD = '#9e3040'; GR = '#335a33'; DG = '#24401f'
    M, B, W = trousers(b, lambda p: 1.0 + .1 * p[:, 1] - p[:, 2], lambda p: .060 + .040 * ss(.035, -.05, p[:, 1]), .0165, (1.03, 1.10), 1.0, .3, .9, off=.006, thigh=.090, knee=.072, open_=.070, sim=dict(bend=8e-5))
    def pj(c):
        denim(c, '#2d3440', '#6d7d96'); Y = '#b98d4c'; c.seam(['side', 'centre']); c.stitch(c.runs(['side'], .004, lambda q: abs(q[0]) < .12), Y); c.stitch(c.runs(['centre'], .004), Y); c.stitch(c.runs(['centre'], .009), Y); c.stitch(c.runs(['hem'], .015), Y); fly(c, .985, Y)
        for g in (1, -1): p, o = c.l.at((g * .085, .12, .875)); x, y = c.local(p, o); pocket(c, x, y, .125, .135, Y, .02); a = np.abs(x) * .45 + y; [c.mix(Y, (np.abs(x) < .055) * band(a, k, .0008) * dash(x) * .9) for k in (.018, .023)]
        dirt(c, '#4b4338', .3 * ss(.3, .06, c.p0[:, 2])); shade(c)
    je = Layer('jeans', M, B, W, pj, .0028, .016); L.append(je)
    ts = .185; (P, T), F = top_shell(b, .009, (.070, .074, ts), ecyl(.010, [(.88, .172, .128), (1.05, .160, .128), (1.2, .165, .135), (1.34, .13, .10)]), .035, 30, .005, .88); c = Cutter(P, T); c.trim('hem', lambda p: p[:, 2] - .915); c.trim('neck', neck_f(b, -.006, .008)); c.trim('sleeve', lambda p: np.where(np.abs(p[:, 0]) < .2, .05, ts - arm_t(b, p))); c.seam('armhole', armhole(b, F, .004)); c.seam('side', lambda p: p[:, 1] - .012); M = c.finish(.0165, limb_up); D = M.sub(); W = garment_weights(D, b, top_rule(1.), 30); x, B = simulate(D, W, b, amt=.8, ease=(1.05, 1.08), bend=5e-5, coll=collider(b, [je], 'guard', .8, .002), pins=(D.seam('neck'), .1), thick=.0042)
    def pt(c): jersey(c, RD, .9); e = c.lines(c.runs(['neck'], 0), .036); ribbing(c, e, None, .0032, .0006, .12); c.h += e * .0005; c.stitch(c.runs(['neck'], .0185), '#8c2c3b', .0009); c.stitch(c.runs(['sleeve', 'hem'], .017), '#8c2c3b', .0009); c.stitch(c.runs(['sleeve', 'hem'], .020), '#8c2c3b', .0009); c.seam(['armhole', 'side']); c.mix('#c96a78', c.wear(.35)); shade(c)
    te = Layer('tee', M, B, W, pt, .0025, .014); L.append(te)
    # canvas apron
    F = smin(b.field() - .017, ecyl(.012, [(.50, .200, .150), (.75, .196, .152), (.92, .190, .148), (1.06, .170, .142), (1.2, .165, .150), (1.32, .15, .135)]), .03); P, T = shell(np.where((np.abs(GX) > .24) | (GZ > 1.36) | (GZ < .44), .05, F), b, 25, .016); c = Cutter(P, T); wb = lambda z: .112 + .075 * ss(1.17, 1.05, z) + .30 * ss(1.075, 1.035, z)
    c.trim('hem', lambda p: p[:, 2] - .565); c.trim('top', lambda p: 1.292 - p[:, 2]); c.trim('edge', lambda p: smin(.045 + .02 * ss(1.0, .6, p[:, 2]) - p[:, 1], np.where(p[:, 1] < .09, wb(p[:, 2]) - np.abs(p[:, 0]), -.05), .02)); M = c.finish(.0165); D = M.sub(); W = garment_weights(D, b, apron_rule, 40)
    ti = np.where((np.abs(D.P0[:, 2] - 1.035) < .014) & (D.P0[:, 1] > .0))[0]; G = collider(b, [je, te], 'guard', .9, .003); x, B = simulate(D, W, b, amt=.9, ease=(1.02, 1.03), bend=6e-6, thick=.007, coll=G, pins=(np.r_[D.seam('top'), ti, np.where((D.P0[:, 2] > 1.10) & (D.P0[:, 2] < 1.27))[0]], np.r_[np.full(len(D.seam('top')), .7), np.full(len(ti), .4), np.full(((D.P0[:, 2] > 1.10) & (D.P0[:, 2] < 1.27)).sum(), .012)]), frames=130)
    def pa(c):
        c.base(GR); c.rough[:] = .87; weave(c, .0027, .00022, .09); mottled(c, .1, .10); mottled(c, .06, .012, 7); r = c.runs(['hem', 'edge', 'top'], .010); c.h += c.lines(c.runs(['hem', 'edge', 'top'], 0), .022) * .0005; c.stitch(r, '#c9c79a'); c.mul(1 - .1 * c.lines(r, .003)); x, z = c.p0[:, 0], c.p0[:, 2]; ink = np.maximum(text_mask(c, x, z - 1.205, '秤仔', .088), text_mask(c, x, z - 1.128, '現秤現算', .034, 1.12)); c.mix('#f3e9c8', ink * (.80 + .20 * ss(.3, .5, c.noise(.004, 8)))); c.h += ink * .0002
        c.mix('#7d9a6c', c.wear(.7)); smudge(c, '#2a2f1c', .3 * ss(1.1, .8, z), 71, .04); dirt(c, '#5a4a30', .4 * ss(.75, .56, z), .03); shade(c)
    ap = Layer('apron', M, B, W, pa, .003, .014); ap.reach = .10; ap.above = .90; ap.inset = .016; L.append(ap); p, o = ap.at((0, -.17, .845)); Gc = collider(b, [te, je, ap], None, 0, .001)
    def pp(c): c.base(GR); c.rough[:] = .87; weave(c, .0027, .00022, .09); mottled(c, .1, .06); r = c.runs(['edge'], .005); c.stitch(r, '#c9c79a'); y = c.v - o[1]; t = band(y, .062, .0008); c.mix('#c9c79a', t * dash(c.u)); m = band(np.abs(c.u - o[0] - .02), .003, .0008); c.h -= m * .0004; c.mix('#c9c79a', m * dash(c.v)); c.mix('#7d9a6c', c.wear(.9)); smudge(c, '#2a2f1c', .3, 73, .04); shade(c)
    L.append(applique('pocket', ap, o + np.array([[-.150, -.085], [.150, -.085], [.150, .085], [-.150, .085]]), pp, p, .003, .006, .0165, .008, .003))
    st = plain(DG, .86, '#8f9a70', edge=.004); y0 = lambda x, z: ap.P[np.argmin(np.abs(ap.P[:, 0] - x) + np.abs(ap.P[:, 2] - z) + (ap.P[:, 1] > 0)), 1]
    a = [np.array([g * .098, y0(g * .098, 1.26) - .005, 1.258]) for g in (1, -1)]; C = spline([a[0], (.094, -.085, 1.39), (.088, -.005, 1.462), (.055, .066, 1.478), (0, .092, 1.474), (-.055, .066, 1.478), (-.088, -.005, 1.462), (-.094, -.085, 1.39), a[1]], 48); L.append(ribbon('strap', C, .024, st, [te], Gc, .0045))
    kb = np.array([0, .16, 1.035]); kb = hug(kb[None], Gc, .005, 1)[0]
    for g in (1, -1): e = ap.P[np.argmin(np.linalg.norm(ap.P - [g * .165, .05, 1.035], axis=1))]; L.append(ribbon('tie', spline([e - [g * .004, .012, 0], e + [-g * .002, .02, 0], (g * .10, .11, 1.035), (g * .05, .14, 1.034), kb], 20), .022, st, [te], Gc, .0045))
    L += bow('bow', kb, (0, 1, 0), Gc, [te, je], st, .021, 1.0, .22); return L

def tuna(b):
    b.puff = None; L = []; TE = '#1f4d57'
    (P, T), F = top_shell(b, .008, lo=.90, taut=45, gap=.007); c = Cutter(P, T); c.trim('hem', lambda p: p[:, 2] - 1.045); c.trim('neck', u_line(b, 1.375, 1.44, .098)); c.trim('arm', tank_arm(b, F, .046)); c.seam('side', lambda p: p[:, 1] - .012); M = c.finish(.017); D = M.sub(); W = garment_weights(D, b, tank_rule); x, B = simulate(D, W, b, amt=.8, ease=(1.03, 1.04), bend=4e-5, pins=(D.seam('hem'), .3), thick=.0065, short=[(D.seam('neck'), .96), (D.seam('arm'), .92)])
    W, B = snug(b, D, B, W)
    def pt(c): jersey(c, '#e6e0d0', .9, .0048, .0003); e = c.lines(c.runs(['neck', 'arm'], 0), .030); c.h += e * .0004; c.mul(1 - .07 * e); c.stitch(c.runs(['neck', 'arm'], .0145), '#c9c0a8', .0009); c.seam(['side']); smudge(c, '#b7a98a', .35, 81, .06); smudge(c, '#8f7560', .25 * ss(1.35, 1.1, c.p0[:, 2]), 83, .035); shade(c)
    tk = Layer('tank', M, B, W, pt, .0025, .012); L.append(tk)
    # rubber bib waders, legs gathered into the boots
    F = b.field() - .016; J = b.J
    for g in (1, -1): a, m, k = (np.array([J[n + 'L'][0] * g, y, z]) for n, y, z in (('thigh', .006, .90), ('shin', .008, .48), ('foot', .022, .20))); F = smin(F, leg_clip(np.minimum(cone(X, a, m, .114, .092), cone(X, m, k, .092, .066)), g), .03)
    F = smin(F, ecyl(-.006, [(.90, .180, .150), (1.05, .198, .188), (1.18, .192, .172), (1.30, .17, .14)]), .03); F = split_legs(F); P, T = shell(np.where((np.abs(GX) > np.where(GZ < .92, .36, .285)) | (GZ > 1.36) | ((np.abs(GX) > .245) & (GZ < 1.12) & (GZ > .98)), .05, F), b, 25, .013); c = Cutter(P, T); xp, zp = armpit(b.field() - .016, b)
    top = lambda p: np.where(p[:, 1] < .0, 1.275, 1.275) - .165 * ss(-.055, .045, p[:, 1]) - .10 * ss(.112, .165, np.abs(p[:, 0])) * ss(.05, -.05, p[:, 1]); c.trim('top', lambda p: top(p) - p[:, 2]); c.trim('hem', lambda p: p[:, 2] - .235); c.seam('centre', lambda p: p[:, 0]); c.seam('side', lambda p: p[:, 1] - .012); M = c.finish(.0175); D = M.sub(); rl = lambda W, P: trouser_rule(top_rule(1.)(W, P), P); zz = ss(.80, .66, D.P0[:, 2])[:, None]; W = garment_weights(D, b, rl, 40) * zz + garment_weights(D, b, rl, 24) * (1 - zz); W = centred(W, D.P0); G = collider(b, [tk], 'guard', .9, .003)
    ease = lambda m: (np.where(m[:, 2] < .27, .84, 1.02), np.where(m[:, 2] < .9, 1.015, 1.01)); bt = np.r_[D.seam('top'), D.seam('hem')]; x, B = simulate(D, W, b, amt=.9, ease=ease, bend=3e-6, thick=np.where(D.P0[:, 2] < .27, .005, .005), coll=G, pins=(bt, .7), frames=130); B = hug_waist(b, D, calm(b, D, unfold(D, B, 6)), lambda p: np.maximum(p[:, 2] - .235, 0), .005, .10)
    def pr(c):
        c.base(TE); c.rough[:] = .30 + .16 * c.noise(.05, 3) + .05 * c.noise(.006, 4); mottled(c, .10, .14); mottled(c, .05, .03, 5); c.h += c.noise(.012, 6) * .00022
        for nm, w in (('side', .026), ('centre', .026), ('top', .034)): a = c.lines(c.runs([nm], 0), w); c.h += (a > .5) * .0009; c.mul(1 + .06 * (a > .5)); e = c.lines(c.runs([nm], w / 2), .0014); c.mul(1 - .3 * e)
        k = np.exp(-((c.p0[:, 2] - .50) / .075) ** 2) * (c.p0[:, 1] < .0); c.h += ss(.35, .45, k) * .0009; c.mul(1 + .07 * ss(.35, .45, k)); c.mix('#5d8d94', c.wear(.45)); d = c.noise(.06, 12) * ss(.95, .35, c.p0[:, 2]); c.mix('#6f7a6a', .22 * ss(.35, .8, d)); c.rough += .25 * ss(.35, .8, d); w = ss(.74, .80, c.noise(.02, 14)); c.rough -= .14 * w; shade(c, .6, .6); c.rough[:] = np.clip(c.rough, .16, .9)
    wd = Layer('waders', M, B, W, pr, .0045, .014); wd.margin = .045; wd.fork = True; L.append(wd); Gc = collider(b, [tk, wd], None, 0, .001)
    def rub(c): c.base('#17363d'); c.rough[:] = .42; c.h += np.sin(c.v * 2 * np.pi / .004) * .00012; mottled(c, .1, .04); c.stitch(c.runs(['e1', 'e2'], .004), '#5f8f96', .0009); c.mix('#5d8d94', c.wear(.5)); shade(c)
    Fp = wd.P; near = lambda x, z, back: Fp[np.argmin(np.abs(Fp[:, 0] - x) + np.abs(Fp[:, 2] - z) + ((Fp[:, 1] > 0) != back) * 1.)]
    for g in (1, -1):
        a = near(g * .098, 1.245, False); e = near(-g * .055, 1.085, True); C = spline([a - [0, .001, .012], (g * .105, -.115, 1.36), (g * .112, -.03, 1.468), (g * .100, .07, 1.44), (g * .052, .13, 1.32), (g * .006, .15, 1.215), (-g * .036, .15, 1.13), e + [0, .004, -.012]], 46); s = ribbon('strap', C, .034, rub, [tk], Gc if g > 0 else Gc2, .006 if g > 0 else .007, t=.0035, it=14, smoothw=14); Gc2 = np.minimum(Gc, sheet_field(s.P1, s.M1.T, s.M1.border()) - .0015) if g > 0 else None; L.append(s); vm = s.M.uv[..., 1].max()
        def bk(c, o=None): x, y = c.u - c.l.o[0], c.v - c.l.o[1]; c.base('#17363d'); q, _ = sdbox(x, y, .030, .018, .003); m = np.maximum(ss(-.0005, .0005, q), (np.abs(x) < .002)); c.mix('#b9b4a4', m); c.metal[:] = m * .9; c.rough[:] = .34; c.h += m * .0012; shade(c, .4)
        for d in (.040, .075): l = applique('buckle', s, np.array([s.M.uv[..., 0].max() / 2, d]) + np.array([[-.022, -.016], [.022, -.016], [.022, .016], [-.022, .016]]), bk, 0, .0045, .001, .010, .005, .003); l.o = np.array([s.M.uv[..., 0].max() / 2, d]); L.append(l) if d < .05 else None
    return L

def smart_trousers(b, col, waist, thread, wz, stripe=None, crease=True, **k):
    kw = dict(off=.010, thigh=.098, knee=.086, open_=.080, sim=dict(bend=1e-4)); kw.update(k); M, B, W = trousers(b, waist, kw.pop('hem_z', lambda p: .054 + .046 * ss(.035, -.05, p[:, 1])), .0165, kw.pop('ease', (1.04, 1.08)), wz, .3, .9, **kw)
    def pt(c):
        c.base(col); c.rough[:] = .84; weave(c, .0020, .00008, .035); mottled(c, .05, .12); mottled(c, .03, .006, 7); lt = np.clip(rgb(col) * 1.12 + .03, 0, 1); dk = rgb(col) * .72; o = lambda q: abs(q[0]) > .13 or q[2] > .85
        if stripe: s = c.lines(c.runs(['side'], 0, o), .036); c.mix(stripe, s > .5); c.h += (s > .5) * .0004; c.stitch(c.runs(['side'], .016, o), rgb(stripe) * .7)
        c.seam(['side'], .001, .0014, .3); c.seam(['centre'], .001, .0012, .16); c.stitch(c.runs(['centre'], .003), thread if sum(rgb(col)) < 1.5 else rgb(col) * .86, .0007); fly(c, wz - .03, thread)
        if crease: # pressed crease down the middle of every leg panel
            for p in c.l.fit: x0, z0 = [c.l.M.P0[c.l.M.T[c.l.M.pid == p]].reshape(-1, 3)[:, i].mean() for i in (0, 1)]; g = np.sign(x0); k = c.piece == p; xa = np.interp(c.p0[:, 2], [.05, .5, .93], [b.J['footL'][0], b.J['shinL'][0], b.J['thighL'][0] + .008]) * g; d = c.p0[:, 0] - xa; f = k * ss(.90, .80, c.p0[:, 2]); m = band(d, 0, .0016) * f; c.h += band(d, 0, .007) * f * .0011; c.mix(lt, m * .5); c.mul(1 - .10 * f * band(d, .005, .005) - .10 * f * band(d, -.005, .005))
        for g in (1, -1): p, o_ = c.l.at((g * .085, .12, .90)); x, y = c.local(p, o_); s, t = sdbox(x, y, .13, .009, .002); c.mul(1 - .4 * band(s, 0, .0012)); c.h += (s < 0) * .0006; c.mix(thread, band(s, .003, .0007) * dash(t) * .8); button(c, x, y + .016, thread, .0055)
        c.mix(lt, c.wear(.35)); dirt(c, '#8a7a5c' if sum(rgb(col)) > 1.5 else '#6b5c4c', .28 * ss(.25, .05, c.p0[:, 2])); shade(c, .5)
    return Layer('trousers', M, B, W, pt, .0028, .02)

def lucky(b):
    b.puff = puff(.014, .16); L = []; wf = lambda p: .985 + .22 * p[:, 1] - p[:, 2]; tr = smart_trousers(b, '#e5dcc4', wf, '#b8aa88', .97); L.append(tr); G0 = collider(b, [tr], None, 0, .0); L += belt(b, tr, G0, '#5a2d16', '#c9a45a')
    ts = .215; (P, T), F = top_shell(b, .013, (.076, .090, ts), ecyl(-.004, [(.82, .196, .160), (1.0, .196, .176), (1.15, .188, .165), (1.36, .14, .10)]), .04, 25, .009, .86); c = Cutter(P, T); c.trim('hem', lambda p: p[:, 2] - .865); c.trim('neck', neck_f(b, .0, .0)); gap = lambda z: np.interp(z, [.85, 1.05, 1.25, 1.42], [.112, .088, .066, .052])
    c.trim('front', lambda p: np.maximum(np.abs(p[:, 0]) - gap(p[:, 2]), p[:, 1] + .012)); c.trim('sleeve', lambda p: np.where(np.abs(p[:, 0]) < .2, .05, ts - arm_t(b, p))); c.seam('armhole', armhole(b, F, .010)); c.seam('side', lambda p: p[:, 1] - .012); M = c.finish(.0165, limb_up); D = M.sub(); W = garment_weights(D, b, top_rule(1.), 30); x, B = simulate(D, W, b, amt=.8, ease=(1.05, 1.06), bend=6e-5, thick=.005, coll=collider(b, L[:2], 'guard', .8, .003), pins=(D.seam('neck'), .25), fr=.7)
    im = aloha_print()
    def ps(c):
        printed(c, im, .30); c.rough[:] = .62; weave(c, .0018, .00006, .03); c.mul(.94 + .1 * c.noise(.09, 3)); c.seam(['armhole', 'side']); r = c.runs(['front'], .024) if c.l.name == 'shirt' else []; c.stitch(r, '#cfe0c8', .0008); c.stitch(c.runs(['hem', 'sleeve'], .018), '#cfe0c8', .0008); c.stitch(c.runs(['e1', 'e2', 'leaf'], .005), '#cfe0c8', .0008)
        if c.l.name == 'shirt':
            q = [(p, U) for p, U in c.runs(['front'], .012)]
            for p, U in q:
                if c.l.M.P0[c.l.M.T[c.l.M.pid == p]].reshape(-1, 3)[:, 0].mean() < 0: continue
                l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(U, axis=0), axis=1))]; [button(c, *c.local(p, [np.interp(t, l, U[:, j]) for j in (0, 1)]), '#e9dcc0', .0056) for t in np.arange(.05, l[-1] - .02, .085)]
            p, o = c.l.at((.105, -.14, 1.27)); x, y = c.local(p, o); pocket(c, x, y, .095, .105, '#cfe0c8', .008, d=.004, double=False)
        c.mix('#cfe6c4', c.wear(.18)); shade(c)
    sh = Layer('shirt', M, B, W, ps, .0024, .018); L.append(sh); L.append(collar('collar', sh, b, collider(b, [sh], None, 0, .001), ps, .018, .052, .030, .022, 42, .0026, flat=.55)); return L

def drum(b):
    b.puff = puff(.014, .18); L = []; RD = '#b3262b'; wf = lambda p: 1.0 + .1 * p[:, 1] - p[:, 2]; tr = smart_trousers(b, '#1f1c1c', wf, '#4a4444', .985, RD, False, thigh=.108, knee=.098, open_=.082, ease=(1.06, 1.12), hem_z=.06, sim=dict(bend=1.5e-4)); L.append(tr)
    # sash: several turns of thin cloth, tied at the left hip
    R = resample(ring(tr.M1, tr.P1, 'waist'), 84, True); c0 = R.mean(0); rad = nrm((R - c0) * [1, 1, 0]); pr = [(-.004, -.082), (.008, -.078), (.013, -.060), (.015, -.040), (.016, -.020), (.015, .0), (.012, .016), (.006, .026), (-.004, .026)]; M = sheet(np.stack([R + rad * a + [0, 0, z] for a, z in pr]), ('low', '', 'high', ''), True); D = M.sub(); W = follow(D.P, [tr], 6, 8, D.T); ed = np.r_[D.seam('low'), D.seam('high')]
    x, B = simulate(D, W, b, amt=.9, ease=(1.02, 1.55), bend=5e-5, pins=(ed, .4), coll=collider(b, [tr], 'guard', .9, .001), selfr=.005, thick=np.where(np.isin(np.arange(len(D.P)), ed), -.012, .004), relax=2)
    def ps(c):
        c.base(RD); c.rough[:] = .66; weave(c, .0019, .00008, .05); mottled(c, .1, .06); L_ = c.l.M.uv[..., 1].max()
        if c.l.name == 'tail': e = L_ - c.v; m = (e < .030); f = .5 + .5 * np.sin(c.u * 2 * np.pi / .0042); c.h += m * f * .0009; c.mul(1 - .35 * m * (1 - f)); [c.mix('#e9b64a', np.abs(e - a) < w / 2) for a, w in ((.040, .006), (.050, .002))]; c.stitch(c.runs(['e1', 'e2'], .004), '#8c1a1f', .0008)
        if c.l.name == 'sash':
            for i, (z0, a, ph) in enumerate(((.022, .007, 0.), (.043, .009, 2.1), (.064, .006, 4.4))): d = c.v - z0 - a * np.sin(c.u / c.u.max() * 2 * np.pi + ph) - .0025 * np.sin(c.u * 34 + i); c.h += ss(-.0012, .0, d) * .0022 * np.exp(-np.maximum(d, 0) / .012); c.mul(1 - .42 * np.exp(-np.abs(np.minimum(d, 0)) / .003) * (d < 0)); c.mul(1 + .07 * np.exp(-np.maximum(d, 0) / .003) * (d >= 0))
        c.mix('#d9565a', c.wear(.4)); shade(c)
    sa = Layer('sash', M, B, W, ps, .003, 0, .95, hide='outer'); L.append(sa); Gc = collider(b, [tr, sa], None, 0, .001); K = hug(np.array([[.085, -.20, c0[2] - .032]]), Gc, .012, 1)[0]; Gp = collider(b, [tr, sa], 'guard', .9, .002)
    for i, (dx, ln) in enumerate(((-.024, .36), (.026, .30))):
        C = spline([K + [0, 0, 0], K + [dx * .5, -.008, -.04], K + [dx, -.004, -.15], K + [dx * 1.3, .01, -ln]], 26); w = np.linspace(-.5, .5, 7); f = .55 + .45 * ss(0, .3, np.linspace(0, 1, 26)); P = np.stack([C + np.outer(f * a * .074, [1, 0, 0]) + np.outer(np.cos(a * 9 + i) * .004 * f, [0, -1, 0]) for a in w], 1); G2 = Gc.astype(np.float64); s = P.shape; P = push_out(P.reshape(-1, 3), G2, LO, H, np.full(s[0] * s[1], .005 + .004 * i))[0].reshape(s); M = sheet(P, ('start', 'e1', 'end', 'e2'), False, lambda q: np.tile([0, -1., 0], (len(q), 1))); D = M.sub(); W = follow(D.P, [tr], 30, 40, D.T); x, B = simulate(D, W, b, amt=.9, ease=(1.06, 1.02), bend=6e-5, coll=Gp, pins=(D.seam('start'), .6), frames=110, relax=0, thick=.0045 + .003 * i); L.append(Layer('tail', M, B, W, ps, .0024, 0, .95, hide='outer'))
    L += knot(b, K + [0, -.004, 0], tr, ps, .036, .024, .9); return L

def landlord(b):
    b.puff = puff(.014, .16); L = []; CR = '#cfc6b0'; WN = '#7a1a20'; wf = lambda p: 1.0 + .12 * p[:, 1] - p[:, 2]; tr = smart_trousers(b, '#e6dfcd', wf, '#b5a98c', .985); L.append(tr); L += belt(b, tr, collider(b, [tr], None, 0, 0.), '#3a1c10', '#c9a45a')
    # shirt
    (P, T), F = top_shell(b, .006, None, None, .03, 35, .0045, .92); c = Cutter(P, T); c.trim('hem', lambda p: p[:, 2] - .965); c.trim('neck', neck_f(b, .012)); vz = 1.265; c.trim('front', lambda p: np.maximum(np.abs(p[:, 0]) - .30 * (p[:, 2] - vz), p[:, 1] + .02)); c.trim('arm', tank_arm(b, F, .010, 1.40, 1.26, .10)); c.seam('side', lambda p: p[:, 1] - .012); M = c.finish(.017, limb_up); D = M.sub(); W = garment_weights(D, b, top_rule()); x, B = simulate(D, W, b, amt=.8, ease=(1.02, 1.05), bend=4e-5, pins=(np.r_[D.seam('hem'), D.seam('neck')], .3), thick=.0042)
    def pw(c):
        c.base(WN); c.rough[:] = .52; weave(c, .0016, .00005, .03); mottled(c, .07, .08); c.stitch(c.runs(['e1', 'e2', 'leaf'], .005), '#5c1016', .0008); c.stitch(c.runs(['front'], .004), '#5c1016', .0008)
        if c.l.name == 'shirt':
            x, z = c.p0[:, 0], c.p0[:, 2]; fr = (c.p0[:, 1] < -.03) * (z < vz); m = band(x, -.016, .0009); c.h += fr * (np.abs(x) < .016) * .0007; c.mul(1 - .3 * fr * m); [c.mix('#5c1016', fr * band(np.abs(x), .013, .0007) * dash(z))]; [button(c, np.where(fr > 0, x, 9), z - q, '#d8c8b8', .0052) for q in np.arange(1.235, 1.0, -.072)]
        c.mix('#a8404a', c.wear(.3)); shade(c)
    st = Layer('shirt', M, B, W, pw, .0024, .012); st.drop = lambda c: (np.abs(c[:, 0]) > .150) & (c[:, 2] > 1.12); L.append(st) # the armholes are always under the jacket; L.append(collar('shirtcollar', st, b, collider(b, [st], None, 0, .001), pw, .030, .044, .034, .010, 40, .003, flat=.1))
    # jacket
    ts = .520; hull = ecyl(.010, [(.72, .206, .150), (.90, .200, .150), (1.05, .184, .146), (1.2, .196, .152), (1.36, .15, .11)]); (P, T), F = top_shell(b, .019, (.082, .064, ts), hull, .045, 28, .014, .78); c = Cutter(P, T); c.trim('hem', lambda p: p[:, 2] - .775); c.trim('neck', neck_f(b, -.004)); gap = lambda z: np.interp(z, [.76, .95, 1.05, 1.44], [.105, .070, .066, .060])
    c.trim('front', lambda p: np.maximum(np.abs(p[:, 0]) - gap(p[:, 2]), p[:, 1] + .012)); c.trim('sleeve', lambda p: np.where(np.abs(p[:, 0]) < .3, .05, ts - arm_t(b, p))); c.seam('armhole', armhole(b, F, .014)); c.seam('side', lambda p: p[:, 1] - .016); c.seam('cb', lambda p: p[:, 0], lambda q: (q[:, 1] > .016) & (np.abs(q[:, 0]) < .12)); M = c.finish(.0172, limb_up); D = M.sub(); W = garment_weights(D, b, top_rule(1.), 40); Gj = collider(b, [tr, st], 'guard', .8, .004)
    def ease(m): s = (np.abs(m[:, 0]) > .26) & (m[:, 2] > 1.0); return np.where(s, 1.04, 1.02), np.where(s, 1.09, 1.025)
    x, B = simulate(D, W, b, amt=.8, ease=ease, bend=6e-6, thick=.007, coll=Gj, pins=(D.seam('neck'), .3), fr=.7, frames=130)
    def wool(c):
        c.base(CR); c.rough[:] = .82; weave(c, .0019, .00007, .03); mottled(c, .04, .12); s = np.mod(c.u + .009, .0165) - .00825; m = ss(.0011, .0005, np.abs(s)) * (1 if c.l.name != 'jacket' else 1 - c.lines(c.runs(['cb'], 0), .020)); c.mix('#857a62', m * .85); c.h += m * .0001
    def pj(c):
        wool(c); c.seam(['armhole', 'side', 'cb'], .0011, .0014, .28); D_ = '#9c9079'; c.stitch(c.runs(['front', 'hem'], .005), D_, .0007)
        for g in (1, -1):
            for t in (.022, .042, .062): p, o = c.l.at(np.array([g * (b.J['uarmL'][0] + Q * (ts - t)), .075, b.J['uarmL'][2] - Q * (ts - t)])); button(c, *c.local(p, o), '#4a3a26', .0062)
        for z in (1.035, .935):
            for g in (1,): q = c.l.M.P0[c.l.M.seam('front')]; q = q[(q[:, 0] * g > 0)]; a = q[np.argmin(np.abs(q[:, 2] - z))]; p, o = c.l.at(a + [g * .016, 0, 0]); button(c, *c.local(p, o), '#4a3a26', .0095)
        for z in (1.035, .935): q = c.l.M.P0[c.l.M.seam('front')]; q = q[q[:, 0] < 0]; a = q[np.argmin(np.abs(q[:, 2] - z))]; p, o = c.l.at(a + [-.018, 0, 0]); x_, y_ = c.local(p, o); s, t = sdbox(x_, y_, .020, .0022, .001); c.mix('#7b6f58', ss(.0006, -.0002, s)); c.h -= (s < 0) * .0004
        p, o = c.l.at((.125, -.15, 1.262)); x_, y_ = c.local(p, o, .10); s, t = sdbox(x_, y_, .095, .022, .002); c.h += (s < 0) * .0011; c.mul(1 - .35 * band(s, 0, .0012)); c.mix('#e9e2d2', c.wear(.3)); shade(c, .5)
    ja = Layer('jacket', M, B, W, pj, .0045, .018, soft=4); ja.reach = .09; ja.margin = .07; L.append(ja)
    def pf(c): wool(c); c.stitch(c.runs(['edge', 'e1', 'e2', 'leaf'], .004), '#9c9079', .0007); c.mix('#e9e2d2', c.wear(.35)); shade(c, .5)
    U = {}
    for g in (1, -1): # pocket flaps and lapels
        p, o = ja.at((g * .135, -.13, .915)); L.append(applique('flap', ja, o + np.array([[-.070, -.026], [.070, -.026], [.070, .026], [-.070, .026]]), pf, p, .0045, .002, .0155, .008, .003, dens=.9))
        q = ja.M.P0[ja.M.seam('front')]; q = q[q[:, 0] * g > 0]; E_ = lambda z: ja.at(q[np.argmin(np.abs(q[:, 2] - z))], p)[1]; sg = 1 if ja.at((g * .15, -.12, 1.2), p)[1][0] > E_(1.2)[0] else -1; zs = np.linspace(1.055, 1.415, 9); ed = np.array([E_(z) for z in zs]) - [sg * .004, 0]; e1, e2 = ed[-3], ed[-1]; out = np.array([ed[1] + [sg * .030, .004], ed[3] + [sg * .070, .004], ed[6] + [sg * .095, .010], ed[6] + [sg * .099, .036], ed[6] + [sg * .060, .040], ed[7] + [sg * .058, .036]]); pts = np.r_[ed, out[::-1]]
        L.append(applique('lapel', ja, pts, pf, p, 0, 0, .0145, .003, .0035, edge_lift=lambda q_, d, ed=ed: .0075 + .005 * ss(.03, .0, cKDTree(resample(ed, 200)).query(q_)[0])))
    L.append(collar('collar', ja, b, collider(b, [ja] + [l for l in L if l.name == 'lapel'], None, 0, .001), pf, .026, .050, .012, .0, 44, .004, flat=.25)); return L
FIGHTERS = dict(tuna=tuna, scale=scale, wrench=wrench, ice=ice, basil=basil, lucky=lucky, drum=drum, landlord=landlord)

def preview(cid, layers, out, tex=None):
    """guard-pose and bind-pose render of the light mesh"""
def main():
    a = argparse.ArgumentParser(); a.add_argument('--ids', default=','.join(FIGHTERS)); a.add_argument('--stage', default='all'); a.add_argument('--size', type=int, default=2048); A = a.parse_args(); ids = A.ids.split(',')
    for cid in ids:
        t0 = time.time(); d = f'{TMP}/{cid}'
        if not os.path.exists(d + '/body.npz'): blender('bodies', cid)
        if not os.path.exists(d + '/shoe.npy') and os.path.exists(f'{SRC}/parts/{cid}/gear.blend'): blender('shoes', cid)
        FOLD[0] = 24 if cid == 'landlord' else 99; b = Body(cid); L = FIGHTERS[cid](b); print(cid, f'{time.time() - t0:.0f}s layers', [(l.name, len(l.P)) for l in L]); settle(b, L); cover(L); [l.__setattr__('keep', l.keep & ~l.drop(l.P1[:l.n0][l.M.T].mean(1))) for l in L if hasattr(l, 'drop')]; pack_uv(L, A.size); low = lowmesh(L); np.savez(d + '/low.npz', **low); np.savez(d + '/dense.npz', **densemesh(L, b)); print(f'  {time.time() - t0:.0f}s geometry')
        if A.stage == 'geo': continue
        blender('bake', cid); from PIL import Image, ImageFilter; X_ = Tex(L, low, A.size); ao = lambda g: np.asarray(Image.open(f'{d}/ao{g}.png').convert('L').filter(ImageFilter.GaussianBlur(1.6)).resize((A.size, A.size), Image.BICUBIC), np.float32)[X_.m] / 255
        lo_ = np.array([l.hide == 'outer' for l in L])[X_.lay]; a0 = ao(0); X_.ao[:] = .38 + .62 * np.clip((np.where(lo_, ao(1), a0) if lo_.any() else a0) * 1.15, 0, 1)
        x_, z_ = X_.P0[:, 0], X_.P0[:, 2]; k_ = np.exp(-(x_ / .10) ** 2) * ss(.50, .60, z_) * ss(.97, .88, z_) * ~lo_; X_.ao[:] += np.maximum(.84 - X_.ao, 0) * k_ # no black hole between the legs
        for i, l in enumerate(L): c = Ctx(X_, i); l.paint(c); c.done()
        os.makedirs(f'{SRC}/parts/{cid}', exist_ok=True); finish_maps(X_, f'{SRC}/parts/{cid}/cloth'); blender('write', cid); print(f'  {time.time() - t0:.0f}s done')
if __name__ == '__main__': main()
