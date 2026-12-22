# Garment building blocks (trousers, tops, tubes, towels, knots) and fabric painters used by parts_cloth.py.
from cloth import *
Q = 2 ** -.5; X = grid(); GX, GY, GZ = X[..., 0], X[..., 1], X[..., 2]
def side_of(p): return np.where(p[:, 0] >= 0, 1., -1.)
def arm_t(b, p): a = b.J['uarmL']; return (np.abs(p[:, 0]) - a[0]) * Q - (p[:, 2] - a[2]) * Q
def limb_up(c): return np.array([-np.sign(c[0]) * Q, 0, Q]) if abs(c[0]) > .235 and c[2] > 1.05 else np.array([0, 0, 1.])
def ecyl(cy, prof):
    """upright elliptic hull: prof = [(z, rx, ry)…]"""
    p = np.array(prof, float); o = np.argsort(p[:, 0]); p = p[o]; rx = np.interp(GZ, p[:, 0], p[:, 1]); ry = np.interp(GZ, p[:, 0], p[:, 2]); r = np.sqrt((GX / rx) ** 2 + ((GY - cy) / ry) ** 2); F = (r - 1) * np.minimum(rx, ry); return np.maximum(F, np.maximum(p[0, 0] - GZ, GZ - p[-1, 0])).astype(np.float32)
def leg_clip(F, g, z=.79): return -smin(-F, -(.009 - g * GX - 1.2 * np.maximum(GZ - z, 0)), .015) # keeps wide legs apart below the crotch
def split_legs(F, z=.735, w=.013): return -smin(-F, -(w - np.abs(GX) - 1.5 * np.maximum(GZ - z, 0)), .008) # a clear gap between the legs, cut after the parts are blended
def trouser_shell(b, off=.010, thigh=.098, knee=None, open_=.085, top=1.10, k=.03, taut=25, extra=None, gap=.007):
    D = b.field(puff=True); J = b.J; kn = knee or (thigh + open_) / 2; F = D - off * (1 - .7 * ss(.93, .985, GZ))
    for g in (1, -1): a, m, c = (np.array([J[n + 'L'][0] * g, y, z]) for n, y, z in (('thigh', .006, .955 - .55 * thigh), ('shin', .006, .48), ('foot', .014, .02))); F = smin(F, leg_clip(np.minimum(cone(X, a, m, thigh, kn), cone(X, m, c, kn, open_)), g), k)
    if extra is not None: F = smin(F, extra, k)
    return shell(np.where((np.abs(GX) > .31) | (GZ > top), .05, split_legs(F)), b, taut, gap)
def ease2(u, v, z0=None, z1=None, rest=(1., 1.)):
    """cloth ease that fades to rest towards z0 (e.g. a waistband)"""
    return lambda m: tuple(np.where(True, r + (e - r) * (1 if z0 is None else ss(z0, z1, m[:, 2])), 1.) for e, r in ((u, rest[0]), (v, rest[1])))
def trousers(b, waist=lambda p: 1.0 - p[:, 2], hem=.05, e=.015, ease=(1.03, 1.09), wz=1.0, pin=.3, amt=.9, ys=.01, cuff=None, sim=None, wit=45, hug_=True, **sh):
    P, T = trouser_shell(b, **sh); c = Cutter(P, T); c.trim('waist', waist); c.trim('hem', lambda p: p[:, 2] - (hem(p) if callable(hem) else hem)); c.seam('centre', lambda p: p[:, 0]); c.seam('side', lambda p: p[:, 1] - ys - .02 * ss(.8, 1.0, p[:, 2]))
    M = c.finish(e); D = M.sub(); zz = ss(.80, .66, D.P0[:, 2])[:, None]; W = garment_weights(D, b, trouser_rule, wit) * zz + garment_weights(D, b, trouser_rule, 24) * (1 - zz); W = centred(W, D.P0); zz = ss(.92, .975, D.P0[:, 2])[:, None]; W = W * (1 - zz) + garment_weights(D, b, trouser_rule, 3) * zz; ea = ease if callable(ease) else ease2(*ease, wz - .02, wz - .10); x, B = simulate(D, W, b, 'guard', amt, ease=ea, pins=(D.seam('waist'), pin), **(sim or {})); B = over_shoe(b, D, calm(b, D, unfold(D, B, 6))); return M, hug_waist(b, D, B, waist) if hug_ else B, W
def centred(W, P, z1=1.0):
    """near the crotch seam the two thighs share the cloth evenly across the seam, or the seam zigzags once the legs part"""
    x, z = P[:, 0], P[:, 2]; I = [BI[n + s] for s in 'LR' for n in ('thigh', 'shin')]; w = np.interp(z, [.70, .735, .80, .90], [.014, .020, .06, .08]); k = ss(1.7, 1., np.abs(x) / w) * ss(.70, .735, z); t = ss(-w, w, x) * .5 + .5 * np.clip(x / w / 2 + .5, 0, 1)
    W = W.copy(); s = W[:, I].sum(1); W[:, I] *= (1 - k)[:, None]; W[:, I[0]] += k * s * t; W[:, I[2]] += k * s * (1 - t); return W
def tank_rule(W, P):
    """armholes stay on the trunk"""
    W = top_rule()(W, P)
    for s in 'LR': k = W[:, BI['uarm' + s]] * .7; W[:, BI['uarm' + s]] -= k; W[:, BI['clav' + s]] += .5 * k; W[:, BI['chest']] += .5 * k
    return W
def over_shoe(b, D, B, d=.006, most=.024):
    """trouser legs clear the shafts, tongues and laces of the finished shoes (shoe.npy, see cloth_blender.py shoes)"""
    f = f'{TMP}/{b.id}/shoe.npy'
    if not os.path.exists(f): return B
    S = np.load(f).astype(float); m = np.zeros(len(B))
    for g in (1, -1):
        c = np.array([b.J['footL'][0] * g, .015]); q = S[S[:, 0] * g > 0]; k = np.where((B[:, 0] * g > 0) & (B[:, 2] < .28))[0]; pol = lambda p: (lambda e: (np.hypot(*e.T), np.arctan2(e[:, 1], e[:, 0])))(p[:, :2] - c); (rs, ts), (rc, tc) = pol(q), pol(B[k]); u = lambda t, z: np.c_[np.cos(t) * .06, np.sin(t) * .06, z]; T = cKDTree(u(ts, q[:, 2]))
        for i, near in enumerate(T.query_ball_point(u(tc, B[k][:, 2]), .016)):
            if near: m[k[i]] = np.clip(rs[near].max() + d - rc[i], 0, most) * (rs[near].max() < .125)
    L = laplace(len(B), edges_of(D.T)); e = m.copy()
    for _ in range(8): e = np.maximum(m, L @ e)
    for _ in range(3): e = .5 * e + .5 * (L @ e)
    c = np.c_[np.sign(B[:, 0]) * b.J['footL'][0], np.full(len(B), .015), B[:, 2]]; print(f'  over_shoe {(m > 0).sum()} max {m.max() * 1000:.0f} mm'); return B + nrm(B - c) * (e * (B[:, 2] < .32))[:, None]
def calm(b, D, B, z0=.66, z1=.92, w=.060):
    """the crotch crumples and folds through itself: lead it back to the cut shape and smooth it"""
    k = np.exp(-(D.P0[:, 0] / w) ** 2) * ss(z0, z0 + .07, D.P0[:, 2]) * ss(z1 + .03, z1 - .06, D.P0[:, 2]); B = B + (D.P0 - B) * np.minimum(1, 1.3 * k)[:, None]; L = laplace(len(B), edges_of(D.T)); k = ss(.02, .4, k); k[D.border()] = 0
    d = B - D.P0
    for _ in range(40): d = d + .6 * k[:, None] * (L @ d - d) # the offset, not the position: that would drift along the seam
    B = D.P0 + d
    return push_out(B, b.field().astype(np.float64), LO, H, np.where(k > 0, .004, -9.))[0]
def hug_waist(b, D, B, waist, d=.004, over=.078):
    """draw the top edge onto the skin, fading out below"""
    f = ss(over, .03, waist(D.P0)); m = f > 0; G = b.field(); B = B.copy(); B[m] -= grad(G, B[m]) * ((samp(G, B[m]) - d) * f[m])[:, None]; return B
def top_rule(legs=.5):
    def f(W, P):
        W = W.copy()
        for s in 'LR':
            for n in [q for q in BONES if q[-1] == s and (q[:4] == 'hand' or q[-2] in '123' and q[:3] in ('thb', 'idx', 'mid', 'rng', 'lit'))]: W = move(W, n, 'farm' + s)
            k = W[:, BI['thigh' + s]] * (1 - legs * (1 - ss(.89, .985, P[:, 2]))); W[:, BI['hips']] += k; W[:, BI['thigh' + s]] -= k
        W = move(W, 'head', 'neck'); n = W[:, BI['neck']] * .5; W[:, BI['neck']] -= n; W[:, BI['chest']] += n; return W
    return f
def top_shell(b, off=.008, arm=None, hull=None, k=.035, taut=25, gap=.006, lo=.85, hang=0, inner=None):
    """arm = (radius at the shoulder, radius at the end, length) or None for sleeveless"""
    F = b.field() - off; a = b.J['uarmL']; u = np.array([Q, 0, -Q])
    if hull is not None: F = smin(F, hull, k)
    if arm:
        for g in (1, -1): G = np.array([g, 1, 1]); r0, r1, L = arm; F = smin(F, cone(X, (a + u * .03) * G, (a + u * (L + .06) + [0, 0, -hang]) * G, r0, r1), k)
    return shell(np.where((GZ < lo - .06) | (GZ > 1.60), .05, F), b, taut, gap), F
def armpit(F, b):
    """highest point of the gap between arm and body on the mid-depth slice"""
    j = int((.012 - LO[1]) / H); xs = LO[0] + H * np.arange(DIM[0]); best = None
    for k in range(int((1.05 - LO[2]) / H), int((1.42 - LO[2]) / H)):
        z = LO[2] + H * k; xa = b.J['uarmL'][0] + (b.J['uarmL'][2] - z); f = F[:, j, k]; m = (xs > .08) & (xs < xa) & (f > 0)
        if m.any(): i = np.where(m)[0]; best = (xs[i[f[i].argmax()]], z)
    return best
def armhole(b, F, dx=.0, lean=.16):
    xp, zp = armpit(F, b); xs = b.J['uarmL'][0] + dx
    def f(p): x, z = np.abs(p[:, 0]), p[:, 2]; return smin(x - (xs + .004 - lean * (1.46 - z)), (x - xp) * .924 + (z - zp) * .383, .03)
    return f
def neck_f(b, dz=.0, front=.0):
    """neckline round the root of the neck: low at the pit of the throat, higher at the nape and over the trapezius; dz raises it, front drops the throat"""
    z0 = b.J['neck'][2] - .045 + dz
    def f(p): x, y, z = p.T; return z0 + .43 * (y + .075) + 5.4 * x * x - front * ss(0, -.08, y) - z
    return f
def tank_arm(b, F, strap=.052, z0=1.40, z1=1.235, flare=.145, low=.018):
    """armhole of a tank top: strap edge in front view, then under the armpit"""
    xp, zp = armpit(F, b); xs = b.J['uarmL'][0]
    def f(p): x, z = np.abs(p[:, 0]), p[:, 2]; return smin(xs - strap + flare * ss(z0, z1, z) ** 1.6 + .01 * ss(0, .06, p[:, 1]) - x, -((x - xp) * .924 + (z - zp) * .383 + low), .02)
    return f
def u_line(b, z0f, z0b, w, pw=2.4, depth=.16, dz=.0):
    nk = neck_f(b, dz)
    """tank-top neckline: keep what lies under a U in front view, separate for front and back"""
    def f(p): x = np.abs(p[:, 0]); g = lambda z0: z0 + depth * (x / w) ** pw - p[:, 2]; t = ss(.03, -.03, p[:, 1]); return smin(np.clip(g(z0f) * t + g(z0b) * (1 - t), -.1, .1), nk(p), .015)
    return f
def tube(C, up, w, th, n=12, name=('start', '', 'end', ''), sq=.8, taper=None):
    """flattened hose along a curve → Mesh (pattern v runs along it)"""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); c, s = np.cos(a), np.sin(a); prof = np.stack([np.sign(c) * np.abs(c) ** sq * w / 2, np.sign(s) * np.abs(s) ** sq * th / 2], 1); f = (lambda t: prof * taper(t)) if taper else prof; return sheet(np.swapaxes(sweep(C, up, f), 0, 1), name, True)
def hug(C, G, d, it=8):
    """curve pushed to distance d from a collider grid and smoothed"""
    for _ in range(it): C, _ = push_out(C, G.astype(np.float64), LO, H, np.full(len(C), d)); C[1:-1] += .3 * ((C[:-2] + C[2:]) / 2 - C[1:-1])
    return push_out(C, G.astype(np.float64), LO, H, np.full(len(C), d))[0]
def collider(b, layers, pose=None, amt=0., t=.003):
    """body plus finished layers as one distance grid, posed"""
    G = b.field(pose, amt, True); MM = fk(b.J, pose, amt) if pose else None
    for l in layers: P = l.P1 if pose is None else skin(l.P1, l.W1, MM); G = np.minimum(G, sheet_field(P, l.M1.T, l.M1.border()) - t)
    return G
def rib_sheet(ringpts, z0, z1, rows, out=.0): return None

# ---------------------------------------------------------------- fabrics
def weave(c, scale=.0022, amp=.00012, tone=.05):
    scale = max(scale, .0038 / c.mm); a, b = np.sin(c.u * 2 * np.pi / scale), np.sin(c.v * 2 * np.pi / scale); w = np.where(np.sin(c.u * np.pi / scale) * np.sin(c.v * np.pi / scale) > 0, np.abs(a), np.abs(b)); c.h += w * amp; c.mul(1 - tone + tone * 1.6 * w)
def mottled(c, a=.08, scale=.06, seed=1): c.mul(1 - a + 2 * a * c.noise(scale, seed))
def jersey(c, col, rough=.88, rib=None, amp=.0002):
    c.base(col); c.rough[:] = rough; mottled(c, .05, .09, 2); mottled(c, .035, .008, 3); c.h += c.noise(.004, 4) * .00012
    if rib: r = .5 + .5 * np.cos(c.u * 2 * np.pi / rib); c.h += r * amp * 2.2; c.mul(.86 + .16 * r)
def ribbing(c, m, axis=None, pitch=.0045, amp=.0009, dark=.24): r = .5 + .5 * np.cos((c.u if axis is None else axis) * 2 * np.pi / pitch); c.h += m * r * amp; c.mul(1 - m * dark * (1 - r))
def shade(c, ao=.55, cav=.5):
    """soft contact shadow and fold depth painted into the colour"""
    k = 1 - .8 * np.exp(-(c.p0[:, 0] / .03) ** 2) * ss(.70, .74, c.p0[:, 2]) * ss(1.0, .96, c.p0[:, 2]) * (c.l.name in ('trousers', 'shorts', 'jeans', 'coverall')); c.mul(1 - ao * (1 - c.ao) ** 1.3 * k); c.mul(1 + np.clip(c.cav / .004, -1, .6) * cav * .3 * k)
def dirt(c, col, a, scale=.05, seed=11): c.mix(col, np.clip(a, 0, 1) * ss(.42, .72, c.noise(scale, seed)))
def smudge(c, col, a, seed=21, scale=.09): n = c.noise(scale, seed) * .7 + .3 * c.noise(.012, seed + 1); m = np.clip(a, 0, 1) * ss(.56, .70, n); c.mix(col, m); return m
def pocket(c, x, y, w, h, thread, r=.012, open_=True, d=.0045, double=True):
    """patch pocket drawn into the maps: raised cloth, turned edge, stitch lines; x, y centred"""
    s, t = sdbox(x, y, w, h, r); inn = s < 0; c.h += np.where(inn, .0014, 0) * ss(0, -.0012, s); c.mul(1 - .45 * band(s, .0008, .0016) * (s > -.0004)); topy = h / 2
    for k in ([d, d + .005] if double else [d]): m = band(s, -k, .0008) * (1 if not open_ else (y < topy - .004)); a = m * dash(t); c.h -= m * .0003 - a * .0005; c.mul(1 - .18 * m); c.mix(thread, a * .9)
    if open_: m = band(y, topy - .018, .0008) * inn; a = m * dash(x); c.mix(thread, a * .9); c.h += a * .0002; c.h += inn * ss(topy - .019, topy - .017, y) * .0006
    return s
def button(c, x, y, col, r=.0058, rough=.35, holes=4, thread='#d8d0c0'):
    d = np.hypot(x, y); m = ss(r, r - .0006, d); c.h += m * (.0016 + .0006 * band(d, r - .0012, .0012)); c.mul(1 - .5 * band(d, r + .0008, .0014) * (d > r)); c.mix(col, m); c.rough += (rough - c.rough) * m
    for k in range(holes): a = np.pi / 4 + k * np.pi / 2; q = np.hypot(x - np.cos(a) * r * .32, y - np.sin(a) * r * .32); c.mul(1 - .8 * ss(.0011, .0006, q))
_txt = {}
def text_mask(c, x, z, s, size, spacing=1.0):
    """lettering s centred on x, z = 0; x to the reader's right, z up; size = glyph height in metres"""
    from PIL import Image, ImageDraw, ImageFont
    k = 256; f = ImageFont.truetype(ROOT + '/assets/fonts/WDXLLubrifontTC-Regular.ttf', k); im = Image.new('L', (int(k * (len(s) * spacing + 1)), 2 * k)); d = ImageDraw.Draw(im)
    for i, ch in enumerate(s): d.text((im.width / 2 + (i - (len(s) - 1) / 2) * k * spacing, k), ch, 255, f, anchor='mm')
    im = gaussian_filter(np.asarray(im, np.float32) / 255, 1.5); q = k / size; return look(im, x * q + im.shape[1] / 2, k - z * q)

# ---------------------------------------------------------------- straps, belts, collars, prints
def samp(G, P):
    g = np.zeros(3); G = G.astype(np.float64); return np.array([tri_sample(G, LO, H, p, g) for p in np.asarray(P, float)])
def grad(G, P):
    G = G.astype(np.float64); o = np.zeros((len(P), 3)); g = np.zeros(3)
    for i, p in enumerate(np.asarray(P, float)): tri_sample(G, LO, H, p, g); o[i] = g
    return nrm(o)
def torso_rule(W, P):
    """hangs on the trunk: arms and head hand their share to the chest"""
    W = W.copy()
    for s in 'LR':
        for n in [q for q in BONES if q[-1] == s and (q[:4] in ('hand', 'farm', 'uarm') or q[-2] in '123' and q[:3] in ('thb', 'idx', 'mid', 'rng', 'lit'))]: k = W[:, BI[n]]; W[:, BI['clav' + s]] += .5 * k; W[:, BI['chest']] += .5 * k; W[:, BI[n]] = 0
    W = move(W, 'head', 'chest'); return move(W, 'neck', 'chest')
def ribbon(name, C, w, paint, base, G=None, d=.003, wdir=None, cols=3, t=.0024, it=6, dens=.9, hide='outer', smoothw=4, hem=0.):
    """strap along a curve lying on a collider grid (or free, with wdir across it)"""
    C = np.asarray(C, float); C = C if G is None else hug(C, G, d, it); tn = nrm(np.gradient(C, axis=0)); n = grad(G, C) if G is not None else None
    if wdir is None:
        for _ in range(smoothw): n[1:-1] = nrm(n[:-2] + n[1:-1] + n[2:])
        wd = nrm(np.cross(tn, n))
    else: wd = nrm(np.broadcast_to(np.asarray(wdir, float), C.shape) - tn * np.einsum('ij,ij->i', np.broadcast_to(np.asarray(wdir, float), C.shape), tn)[:, None])
    P = np.stack([C + wd * a for a in np.linspace(-w / 2, w / 2, cols)], 1)
    if G is not None: s = P.shape; P = push_out(P.reshape(-1, 3), G.astype(np.float64), LO, H, np.full(s[0] * s[1], d))[0].reshape(s)
    nn = np.cross(tn, wd) if G is None else n; out = (lambda q: nn[cKDTree(C).query(q)[1]]) if G is not None else (lambda q: nn[cKDTree(C).query(q)[1]]); M = sheet(P, ('start', 'e1', 'end', 'e2'), False, out); D = M.sub(); l = Layer(name, M, D.P, follow(D.P, base, 6, 6, D.T), paint, t, hem, dens, 0, hide); return l
def waistband(name, base, G, prof, paint, n=72, ringname='waist', t=.003, dens=.95, hem=0., hide=True, dz=0., smooth_=2):
    """closed band round a finished waist: prof = [(out, up)…] relative to the edge"""
    R = resample(ring(base.M1, base.P1, ringname), n, True); c = R.mean(0); r = nrm((R - c) * [1, 1, 0])
    for _ in range(smooth_): R = (np.roll(R, 1, 0) + np.roll(R, -1, 0) + 2 * R) / 4
    P = np.stack([R + r * a + [0, 0, z + dz] for a, z in prof]); s = P.shape; k = np.array([[a] * n for a, _ in prof]).ravel(); Q_ = push_out(P.reshape(-1, 3), G.astype(np.float64), LO, H, np.maximum(k, .001))[0]; P = np.where((k > 0)[:, None], Q_, P.reshape(-1, 3)).reshape(s); M = sheet(P, ('low', '', 'high', ''), True); D = M.sub(); return Layer(name, M, D.P, follow(D.P, [base], 6, 6, D.T), paint, t, hem, dens, 1, hide)
def collar(name, base, b, G, paint, stand=.026, leaf=.045, point=.03, spread=.012, n=40, t=.003, ringname='neck', open_=0., dens=1., flat=0.):
    """folded shirt collar on the neck edge of an open-fronted garment"""
    R = resample(ring(base.M1, base.P1, ringname), n); 
    if R[0, 0] > R[-1, 0]: R = R[::-1]
    for _ in range(3): R[1:-1] = (R[:-2] + R[2:] + 2 * R[1:-1]) / 4
    a, h = b.J['neck'], b.J['head']; ax = nrm(h - a); q = R - a; r = nrm(q - np.outer(q @ ax, ax)); up = np.broadcast_to(ax, R.shape); s = np.abs(np.linspace(-1, 1, n)); f = ss(.62, 1, s); tn = nrm(np.gradient(R, axis=0)) * np.sign(np.linspace(-1, 1, n))[:, None]; L = leaf + point * f; st = stand * (1 - .75 * ss(.7, 1, s)); O = lambda x, z, e=0: R + r * np.reshape(x, (-1, 1)) + up * np.reshape(z, (-1, 1)) + tn * np.reshape(e, (-1, 1))
    sl = flat; rows = [O(-.002 + 0 * s, -.004 + 0 * s), O(-.004 + 0 * s, st * .5), O(-.003 + 0 * s, st), O(.002 + 0 * s, st + .0045)] + [O(.004 + L * k * (.45 + .4 * sl) + .003, st + .003 - L * k * (.88 - .5 * sl), spread * f * k) for k in (.2, .45, .72, 1.)]
    P = np.stack(rows); sh = P.shape; q = P[4:].reshape(-1, 3); q = push_out(q, G.astype(np.float64), LO, H, np.full(len(q), .0055))[0]; P[4:] = q.reshape(P[4:].shape); M = sheet(P, ('base', 'e1', 'leaf', 'e2'), False, lambda p: p - (a + np.outer((p - a) @ ax, ax))); 
    D = M.sub(); l = Layer(name, M, D.P, follow(D.P, [base], 10, 10, D.T), paint, t, 0, dens, 2); return l
def bow(name, K, n, G, base, paint, w=.022, size=1., tails=.24, side=(1, 0, 0)):
    """bow tied on a flat place: two loops, two hanging ends and the knot; K centre, n outward"""
    n = nrm(np.asarray(n, float)); s = np.asarray(side, float); u = np.array([0, 0, 1.]); o = []; F = lambda pts: K + np.array([s * a + u * c + n * e for a, c, e in np.array(pts) * size])
    for g in (1, -1):
        o.append(ribbon(name, spline(F([(0, 0, .006), (g * .030, .016, .018), (g * .064, .012, .020), (g * .076, -.010, .012), (g * .050, -.018, .006), (g * .018, -.008, .006), (0, 0, .004)]), 18), w, paint, base, None, wdir=u * .8 + n * .5, t=.002))
        C = spline(np.r_[F([(0, 0, .006), (g * .014, -.022, .010)]), K[None] + s * g * .030 * size + u * -tails * .5 + n * .004, K[None] + s * g * (.040 + .012 * g) * size - u * tails * (1 + .08 * g) + n * .002], 16); o.append(ribbon(name, C, w, paint, base, G, .004, None, it=2, t=.002))
    M = tube(K + n * .010 + np.outer(np.linspace(-1, 1, 7), nrm(u + .25 * s)) * .017 * size, s, .020 * size, .016 * size, 10, taper=lambda t: np.array([1, 1]) * (.6 + .5 * np.sin(np.pi * t))); D = M.sub(); o.append(Layer(name, M, D.P, follow(D.P, base, 12), paint, .002, 0, .8, 1, 'outer')); return o
def plain(col, rough=.85, thread=None, fab=weave, edge=.004, wear_=.4, **k):
    """simple woven part: colour, weave, a stitch line along its edges"""
    def f(c):
        c.base(col); c.rough[:] = rough; fab(c, **k); mottled(c, .07, .05, 3)
        if thread: c.stitch(c.runs(['edge', 'e1', 'e2', 'low', 'high', 'leaf'], edge), thread)
        w = np.clip(rgb(col) * 1.25 + .06, 0, 1); c.mix(w, c.wear(wear_)); shade(c)
    return f
def satin(c, col): c.base(col); c.h += np.sin(c.v * 2 * np.pi / .0016) * .00003; mottled(c, .04, .08, 3); c.rough[:] = .36 + .10 * c.noise(.02, 8)
def denim(c, col, light='#7486a0', seed=5):
    c.base(col); c.rough[:] = .88; tw = np.sin((c.u * .7 + c.v) * 2 * np.pi / .0030); c.h += tw * .00013; c.mul(1 + .07 * tw); sl = c.X.n2(np.c_[c.u, c.v * .06], .006, seed); c.mul(.90 + .2 * sl); mottled(c, .08, .10, 2)
    f = (c.p0[:, 1] < .01) * np.exp(-((c.p0[:, 2] - .70) / .14) ** 2) * np.exp(-((np.abs(c.p0[:, 0]) - .11) / .06) ** 2) + .8 * np.exp(-((c.p0[:, 2] - .49) / .06) ** 2) * (c.p0[:, 1] < 0) + .5 * (c.p0[:, 1] > .03) * np.exp(-((c.p0[:, 2] - .86) / .09) ** 2); c.mix(light, np.clip(f, 0, 1) * (.18 + .22 * c.noise(.03, 6)))
    e = c.lines(c.runs(['side', 'centre', 'hem'], 0), .02); c.mix(light, .16 * e * c.noise(.007, 9)); c.mix(light, c.wear(.6))
def fly(c, z1, col, x0=0., length=.15, w=.032):
    """J-shaped fly stitching and front hip pockets, front view coordinates"""
    x, z = c.p0[:, 0], c.p0[:, 2]; fr = c.p0[:, 1] < -.02; zz = z1 - z; edge = w * np.sqrt(np.clip(1 - np.clip((zz - length + w) / w, 0, 1) ** 2, 0, 1)); m = fr * (zz < length) * (zz > -.02) * band(x - x0, edge, .0009); c.h -= m * .0003; c.mix(col, m * dash(z) * .9)
    for g in (1, -1): d = (x * g - .070) - .55 * zz; m = fr * (zz > .0) * (zz < .125) * (x * g > .05); c.h += m * ss(.0, -.0015, d) * .0008; c.mul(1 - .45 * m * band(d, 0, .0014)); [c.mix(col, m * band(d, -k, .0008) * dash(z) * .9) for k in (.005, .010)]
def aloha_print(S=1024, seed=5):
    """tileable flower print: red and yellow blossoms over palm leaves"""
    import cv2
    r = np.random.default_rng(seed); im = np.zeros((S, S, 3), np.float32) + rgb('#1c5c50'); put = lambda f: [f(dx, dy) for dx in (-S, 0, S) for dy in (-S, 0, S)]
    def leaf(x, y, a, L, c):
        d = np.array([np.cos(a), np.sin(a)]); n = np.array([-d[1], d[0]])
        def f(dx, dy):
            o = np.array([x + dx, y + dy])
            for i in range(9):
                t = i / 9; p = o + d * L * t; q = L * .46 * (1 - t * .75)
                for s in (1, -1): e = p + d * q * .75 + n * s * q; m = (p + e) / 2 + d * q * .16; cv2.fillPoly(im, [np.array([p, m + n * s * q * .05 + d * 5, e, m - d * 9]).astype(np.int32)], c.tolist(), cv2.LINE_AA)
            cv2.line(im, tuple(o.astype(int).tolist()), tuple((o + d * L).astype(int).tolist()), (c * 1.25).tolist(), 3, cv2.LINE_AA)
        put(f)
    def flower(x, y, s, a0, c, hi):
        def f(dx, dy):
            o = np.array([x + dx, y + dy])
            for i in range(5):
                a = a0 + i * 2 * np.pi / 5; t = np.linspace(-1, 1, 24); w = .62 * np.cos(t * np.pi / 2) ** .55; rr = s * (.30 + .70 * np.cos(t * 1.15) + .05 * np.cos(t * 9)); th = a + t * .66; p = np.r_[[o], np.stack([o[0] + rr * np.cos(th), o[1] + rr * np.sin(th)], 1)]; cv2.fillPoly(im, [p.astype(np.int32)], (c * (.93 + .07 * (i % 2))).tolist(), cv2.LINE_AA); cv2.polylines(im, [p[1:].astype(np.int32)], False, hi.tolist(), 3, cv2.LINE_AA)
                for k in (-.25, 0, .25): e = o + s * .72 * np.array([np.cos(a + k), np.sin(a + k)]); cv2.line(im, tuple(o.astype(int).tolist()), tuple(e.astype(int).tolist()), (c * .72).tolist(), 2, cv2.LINE_AA)
            cv2.circle(im, tuple(o.astype(int).tolist()), int(s * .20), (c * .5).tolist(), -1, cv2.LINE_AA); e = o + s * .55 * np.array([np.cos(a0 + .6), np.sin(a0 + .6)]); cv2.line(im, tuple(o.astype(int).tolist()), tuple(e.astype(int).tolist()), rgb('#fff0c0').tolist(), 6, cv2.LINE_AA); cv2.circle(im, tuple(e.astype(int).tolist()), 9, rgb('#ffd24a').tolist(), -1, cv2.LINE_AA)
        put(f)
    for i in range(20): leaf(*(r.random(2) * S), r.random() * 6.28, 190 + 60 * r.random(), rgb(['#2f8a6d', '#154a41', '#3d9a72', '#0f3b36'][i % 4]))
    for i in range(16): gx, gy = i % 4, i // 4; y = (gy + .5 * (gx % 2)) * S / 4 + r.normal() * 16; x = (gx + .2) * S / 4 + r.normal() * 16; red = (gx + gy) % 2; flower(x, y, 88 + 14 * r.random(), r.random() * 6, rgb('#d8432f' if red else '#f0b23a'), rgb('#f58a6a' if red else '#ffe08a'))
    return im
def printed(c, im, tile): S = im.shape[0]; p = np.pad(im, ((0, 1), (0, 1), (0, 0)), 'wrap'); u = np.mod(c.u + c.piece * .173, tile) / tile * S; v = np.mod(-c.v + c.piece * .091, tile) / tile * S; c.col[:] = np.stack([look(p[..., k].copy(), u, v) for k in range(3)], 1)
def belt(b, base, G, col, buckle='#c9a45a', w=.034, zc=0., n=72):
    def pb(c): c.base(col); c.rough[:] = .42 + .15 * c.noise(.01, 3); c.h += c.noise(.0025, 6) * .00018; mottled(c, .12, .03, 4); c.stitch(c.runs(['low', 'high'], .004), np.clip(rgb(col) * 1.7 + .08, 0, 1), .0009); c.mix(np.clip(rgb(col) * 1.6 + .05, 0, 1), c.wear(.6)); shade(c)
    l = waistband('belt', base, G, [(.0045, -w), (.0062, -w * .5), (.0055, 0)], pb, n, dz=zc, t=.003); i = np.argsort(np.abs(l.M.P0[:, 0]) + (l.M.P0[:, 1] > 0) * 9)[0]; p, o = l.at([0, l.M.P0[i, 1], l.M.P0[:, 2].min() / 2 + l.M.P0[l.M.P0[:, 1] < 0, 2].max() / 2]); uv = l.M.uv[..., 1]; o = np.array([o[0], uv.max() / 2])
    def pm(c): x, y = c.local(0, o); c.base('#2a1c12' if buckle != '#c8ccd0' else '#1c1c1e'); s, _ = sdbox(x, y, .030, .022, .003); m = np.maximum(ss(-.0005, .0005, s), (np.abs(y) < .0022) * (x > -.016)); c.mix(buckle, m); c.metal[:] = m * .95; c.rough[:] = .28 + .3 * (1 - m); c.h += m * .0012; shade(c, .5)
    return [l, applique('buckle', l, o + np.array([[-.024, -.0215], [.024, -.0215], [.024, .0215], [-.024, .0215]]), pm, 0, .0045, .001, .010, .006, .003)]
