# Headwear, jewellery, watch, keys. Everything is placed from the finished mesh (eyes, ears, skull, wrist, hips), so faces may change.
import json
from gear_hands import *
from gear_shoes import ribbon, tube, lathe, flat_src, smooth_open
GOLD = ('#ffc648', .40, .50); STEEL = ('#c9ced2', .38, .60) # half metallic: the arenas give a mirror very little to reflect
UP = np.array([0, 0, 1.]); FW = np.array([0, -1., 0]); BK = -FW
def tree(b, extra=(), drop=()): # drop: vertices whose faces are left out
    d = base(b['t']); st = np.r_[0, np.cumsum(d['lo_l'])]; V = [tuple(q) for q in b['v']]; F = [tuple(int(i) for i in d['lo_f'][st[i]:st[i + 1]]) for i in range(len(d['lo_l']))]; F = [q for q in F if not all(i in drop for i in q)] if drop else F
    for v, f in extra: n = len(V); V += [tuple(q) for q in v]; F += [tuple(i + n for i in q) for q in f]
    return BVHTree.FromPolygons(V, F)
def part_mesh(cid, part, pick=lambda n: True):
    f = f'{SRC}/parts/{cid}/{part}.blend'
    if not os.path.exists(f): return []
    try:
        with bpy.data.libraries.load(f) as (s, t): t.objects = [n for n in s.objects if pick(n)]
    except OSError: return []
    o = [(verts(q), [tuple(p.vertices) for p in q.data.polygons]) for q in t.objects if q and q.type == 'MESH']; [bpy.data.objects.remove(q) for q in list(t.objects) if q]; return o
def push(T, p, r):
    q, n, i, d = T.find_nearest(tuple(p)); q, n = A_(q), A_(n); s = (p - q) @ n; return q + n * r if s < r else p
def put(g, vf, sw, W, **k): v, f = vf[:2]; g.mesh(v, f, W(v) if callable(W) else bone(len(v), W), sw=g.swatch(*sw), mirror=k.pop('mirror', False), **k)
def skull(b, zf, drop, ts, M=40, off=0):
    """taut band round the head: front at height zf, back lower by drop; u = 0 at the back, .5 in front"""
    v, W = b['v'], b['W']; d = base(b['t']); sv = setverts(); ear = np.zeros(len(v), bool); ear[np.concatenate([sv[4], sv[5]])] = True; m = (W[:, BI['head']] > .5) & (v[:, 2] > zf - .09) & ~ear; e = edges_of(d['lo_f'], d['lo_l']); e = e[m[e].all(1)]; f = v[m & (np.abs(v[:, 0]) < .02) & (np.abs(v[:, 2] - zf) < .012)][:, 1].min(); bk = v[m][:, 1].max(); ax = unit(np.array([0, drop / (bk - f), 1])); o = np.array([0, f, zf]); c = o + (np.array([0, bk, zf - drop]) - o) / 2; return Table(hulls(v, e, c, ax, BK, ts, M, off=off, sm=1), ts), c, ax
def around(T, c, ax, off, vs):
    def f(u, v): t = vs(v); P = T(u, t); q = P - (c + ax * t[..., None]); q = unit(q - ax * (q @ ax)[..., None]); return P + q * A_(off(v))[..., None]
    return f
hd = lambda P: bone(len(P), 'head')
def eyes(b): return {s: b['eye'][s].mean(0) for s in 'LR'}
# ---------------------------------------------------------------- head
def goggles(g, b):
    E = eyes(b); z = E['L'][2] + .058; T, c, ax = skull(b, z, .012, np.linspace(-.02, .02, 5), 44, .0015)
    S = around(T, c, ax, keyed((0, -.001), (.06, .0020), (.94, .0020), (1, -.001)), keyed((0, -.0115), (1, .0115)))
    def sp(t): m = canvas(t, '#232326', .0028); e = np.minimum(t.V, 1 - t.V) * .023; m.mix(ss(.0040, .0034, e) * ss(.0018, .0024, e), '#b85a1e', .0002); m.h += .0005 * np.cos(t.um / .0032 * 2 * np.pi); return m.dirt(0).scuff('#6a655c', .5).out()
    g.surface('gstrap', S, np.linspace(0, 1, 33), [0, .06, .5, .94, 1], hd, sp, (.5, .026), closed=True, mirror=False, cover=0, k=.6, flip=False)
    R = .0265; cs = []; f0 = T(np.float64(.5), np.float64(0.))
    for s in (1, -1):
        us = np.linspace(.3, .7, 161); P = T(us, np.zeros(161)); p = P[np.argmin(np.abs(P[:, 0] - s * .0315))]; n = unit(unit(p - c) * [.55, 1, 1] + [0, 0, .10]); p = p - n * .002; cs.append((p, n)); ref = UP
        put(g, lathe(p, n, ref, [(R + .0030, -.006), (R + .0034, .001), (R + .0016, .0045), (R - .001, .0055)], 20), ('#191716', .75, 0), 'head')
        put(g, lathe(p, n, ref, [(R - .0010, .0040), (R - .0006, .0125), (R + .0012, .0135), (R + .0016, .0150), (R + .0012, .0182), (R - .0010, .0192), (R - .0032, .0180), (R - .0036, .0160)], 20), ('#a3a7ab', .36, .65), 'head')
        put(g, lathe(p, n, ref, [(R - .0034, .0166), (R * .62, .0184), (R * .3, .0193), (.0005, .0196)], 20, cap1=True), ('#e08a14', .06, .55), 'head')
        for a in np.arange(6) / 6 * 2 * np.pi: d = unit(np.cross(n, UP)); u2 = np.cross(d, n); q = p + n * .0085 + (d * np.cos(a) + u2 * np.sin(a)) * (R - .0008); put(g, lathe(q, d * np.cos(a) + u2 * np.sin(a), n, [(.0021, 0), (.0019, .0011), (.0005, .0012)], 6, cap1=True), ('#1a1a1a', .6, 0), 'head')
    (p1, n1), (p2, n2) = cs; a = p1 + n1 * .010 + unit(p2 - p1) * (R - .001); d = p2 + n2 * .010 + unit(p1 - p2) * (R - .001); m = (a + d) / 2 + (n1 + n2) / 2 * .002; put(g, tube(smooth_open(resample([a, m, d], 7), 1), .0030, 8), ('#a3a7ab', .36, .65), 'head')
    for (p, n), s in zip(cs, (1, -1)): # side lugs reach the strap
        us = np.linspace(.0, 1, 401); P = T(us, np.zeros(401)); k = np.where(P[:, 0] * s > 0)[0]; q = P[k[np.argmin(np.abs(np.abs(P[k, 0]) - (abs(p[0]) + R + .014)) + (P[k, 1] > c[1]) * 9)]]; n2 = unit(q - c); a = p + n * .009 + unit(q - p) * (R - .003); pts = smooth_open(resample([a, (a + q) / 2 + n2 * .006, q + n2 * .0045], 5), 1); v, f, _ = ribbon(pts, np.linspace(0, 1, 5)[:, None] * (n2 - n) + n, .017, .0035); put(g, (v, f), ('#8d9195', .40, .65), 'head')
def glasses(g, b):
    E = eyes(b); T = tree(b); v = b['v']; r = .0232; e = E['L'] + [.0015, 0, -.001]; fc = lambda x, z: (lambda h: A_(h[0])[1] if h[0] is not None else 9.)(T.ray_cast((x, -.4, z), (0, 1, 0)))
    y = min(fc(e[0] + r * .8 * np.cos(a), e[2] + r * .8 * np.sin(a)) for a in np.linspace(0, 6.28, 24)[:-1] if e[0] + r * .8 * np.cos(a) > .017) - .0035; y = min(y, e[1] - .0165 - .006); c = np.array([e[0], y, e[2]]); n = unit(np.array([.13, -1, .07])); lens = ('#0a0a0c', .05, .25)
    ref = UP; put(g, lathe(c, n, ref, [(r - .0004, .0002), (r * .7, .0019), (r * .35, .0027), (.0004, .0030)], 24, cap1=True), lens, 'head', mirror=True); k, f = lathe(c, n, ref, [(r - .0004, -.0004), (.0004, .0006)], 24, cap1=True); put(g, (k, [q[::-1] for q in f]), lens, 'head', mirror=True)
    t = np.arange(28) / 28 * 2 * np.pi; a1 = unit(np.cross(UP, n)); a2 = np.cross(n, a1); put(g, tube(c + r * (np.cos(t)[:, None] * a1 + np.sin(t)[:, None] * a2), .00125, 6, n, True), GOLD, 'head', mirror=True)
    i = c - np.array([1, 0, 0]) * (r - .001) * 1.0 + [0, .003, .006]; ny = fc(0, i[2] + .003) - .0025; br = np.array([[i[0], i[1], i[2]], [i[0] * .55, min(i[1] - .001, ny + .001), i[2] + .0032], [0, min(i[1] - .0015, ny), i[2] + .0042]]); br = np.vstack([br, br[-2::-1] * [-1, 1, 1]]); put(g, tube(smooth_open(resample(br, 11), 2), .0013, 6), GOLD, 'head')
    pad = np.array([i[0] * .62, 0, i[2] - .012]); pad[1] = max(fc(pad[0], pad[2]) - .001, y); put(g, tube(resample([i + [.0005, .001, -.006], (i + pad) / 2 + [0, .001, -.003], pad], 5), .0007, 4), GOLD, 'head', mirror=True); put(g, lathe(pad + [.0016, 0, 0], unit(np.array([-.8, -.45, .1])), UP, [(.0006, -.0012), (.0032, -.0006), (.0034, .0004), (.0006, .0010)], 8, True, True), ('#d9c9a8', .3, 0), 'head', mirror=True)
    sv = setverts(); ear = v[sv[4]]; top = ear[ear[:, 2] > ear[:, 2].max() - .010]; root = np.array([top[:, 0].min() + .0025, top[:, 1].mean(), top[:, 2].max() - .004]); h = c + a1 * (r + .001) * (1 if a1[0] > 0 else -1) + UP * .007; h[1] = c[1] + .003
    pts = resample([h, h + [.003, .006, 0], lerp(h, root, .45) + [.004, 0, .001], root], 15); pts = smooth_open(pts, 2)
    for i in range(3, 15): pts[i] = A_(push(T, pts[i], .0022))
    # the tip drops behind the ear and lies on the skull: nearest point of the head without the ears, seen from outside
    HT = tree(b, drop=set(np.concatenate([sv[4], sv[5]]).tolist())); tip = []
    for dy, dz in ((.007, -.001), (.012, -.006), (.0145, -.013), (.0155, -.021), (.0155, -.029)): q, n_, _, _ = HT.find_nearest(tuple(root + [0, dy, dz])); tip.append(A_(q) + A_(n_) * .0016)
    pts = resample(np.vstack([pts, tip]), 22)
    pts = smooth_open(pts, 2); v2, f, _ = ribbon(pts, np.tile([1., 0, .0], (22, 1)), .0032, .0018); put(g, (v2, f), GOLD, 'head', mirror=True)
    put(g, lathe(h, np.array([1., 0, 0]), UP, [(.0030, -.002), (.0032, .0012), (.0010, .0018)], 8, cap1=True), GOLD, 'head', mirror=True)
def headband(col, dark, KU=.085, off=.0014): # KU: the knot sits beside the mohawk, not under it; off: distance to the scalp
    def f(g, b):
        z = eyes(b)['L'][2] + .057; T, c, ax = skull(b, z, .020, np.linspace(-.026, .026, 6), 44, off); W_ = .0205; rs = np.random.default_rng(3)
        prof = [(0, -.0012), (.04, .0030), (.12, .0042), (.25, .0030), (.38, .0040), (.52, .0028), (.66, .0043), (.80, .0030), (.92, .0042), (.97, .0030), (1, -.0012)]
        S0 = around(T, c, ax, keyed(*prof), keyed((0, -W_), (1, W_))); S = lambda u, v: S0(u, v) + ax * (.0022 * np.sin(u * 2 * np.pi * 2 + 1) * (1 + .4 * np.sin(u * 31)))[..., None]
        def bp(t):
            x = np.stack([t.U * 7, t.V * 7 + .4 * np.sin(t.U * 23), t.U * 0], -1); w = weave(t, .0022); q = fbm(x, 1, 3); m = M(t, hexc(col), (q - .5) * .0050 + w * .0002, .88); m.mul(.74 + .42 * q + .06 * w); m.mix(.35 * ss(.55, .8, fbm(t.P, 30, 3)), dark); e = np.minimum(t.V, 1 - t.V) * .044; m.mix(stitch(e, t.um, .003, .004, .0006) * .5, '#d98a84', .0002); return m.out()
        g.surface('band', S, np.linspace(0, 1, 41), [p[0] for p in prof], hd, bp, (.56, .046), closed=True, mirror=False, cover=0, k=.8)
        p = S(np.float64(KU), np.float64(.5)); n = unit((p - c) * [1, 1, 0]); sd = unit(np.cross(UP, n)); k = p + n * .006; kv, kf = lathe(k, sd + UP * .12, n, [(.004, -.017), (.0105, -.012), (.0135, -.004), (.0125, .004), (.0115, .011), (.004, .016)], 10, True, True); kv += (rs.random(kv.shape) - .5) * .003; g.mesh(kv, kf, hd(kv), [(.03 + .06 * (i % 4 > 1), .2 + .6 * (i % 4 in (1, 2))) for q in kf for i in range(len(q))], 'band', mirror=False)
        TR = tree(b)
        for s, L, a in ((1, .125, .38), (-1, .098, .55)):
            q = [k + sd * s * i + n * j + UP * h for i, j, h in ((.004, .006, -.002), (.010 + .02 * a, .013, -.012), (.014 + .04 * a, .014, -.05), (.015 + .055 * a, .008, -L))]; q = smooth_open(resample(q, 10), 1); t = np.linspace(0, 1, 10); q += n * (.004 * np.sin(t * 7 + s))[:, None]
            for i in range(1, 10): q[i] = push(TR, q[i], .012)
            q = smooth_open(q, 1); nn = n + sd * (.45 * np.sin(t * 5 + s) + s * .25)[:, None] + UP * .2; w = np.interp(t, [0, .15, .5, .97, 1], [.014, .024, .031, .034, .030]); v, f_, uv = ribbon(q, unit(nn), w, .0026); uv[:, 0] = .1 + uv[:, 0] / .56 + (.3 if s < 0 else 0); g.mesh(v, f_, hd(v), uv, 'band', mirror=False)
    return f
def hoops(g, b):
    sv = setverts(); ear = b['v'][sv[4]]; lo = ear[ear[:, 2] < ear[:, 2].min() + .006]; p = lo.mean(0) + [.001, -.001, .0015]; r = .0125; n = unit(np.array([1, -.35, .05])); a = unit(np.cross(UP, n)); u = np.cross(n, a); c = p - UP * (r - .001) + [.0022, 0, 0]; t = np.arange(22) / 22 * 2 * np.pi; T = tree(b); q = c + r * (np.cos(t)[:, None] * a + np.sin(t)[:, None] * u); d = max((A_(push(T, x, .0012)) - x)[0] for x in q[np.sin(t) < .5]); q[:, 0] += max(d, 0); put(g, tube(q, .00135, 6, n, True), GOLD, 'head', mirror=True)
def pencil(g, b):
    sv = setverts(); v = b['v']; ear = v[sv[5]]; top = ear[ear[:, 2] > ear[:, 2].max() - .010]; root = np.array([top[:, 0].max() - .0045, top[:, 1].mean() + .002, top[:, 2].max() + .0012]); T = tree(b); d = unit(np.array([-.02, -1, -.10])); r = .0036
    for _ in range(30): # swing the point outwards until it clears the temple (and the hair over it)
        q = root[None] + d * np.linspace(-.035, .085, 13)[:, None]; bad = [i for i, x in enumerate(q) if i > 5 and np.linalg.norm(A_(push(T, x, .0095)) - x) > 1e-5]
        if not bad: break
        d = unit(d + [-.02, 0, 0])
    a = root - d * .070; put(g, tube(a + d * np.array([0, .018])[:, None], .0036, 8), ('#c9756a', .8, 0), 'head'); put(g, tube(a + d * np.array([.012, .013, .0215, .0225])[:, None], [.0037, .0040, .0040, .0037], 8), ('#b9bcc0', .3, 1.), 'head')
    v2, f = tube(a + d * np.array([.0225, .138])[:, None], r, 6); g.mesh(np.repeat(v2, 1, 0), f, bone(len(v2), 'head'), sw=g.swatch('#e2b11d', .38, 0), mirror=False, flat=True); put(g, tube(a + d * np.array([.138, .1515])[:, None], [r, .0011], 6), ('#d9b48a', .8, 0), 'head'); put(g, tube(a + d * np.array([.1515, .1555])[:, None], [.0011, .0002], 6), ('#2b2b2e', .4, 0), 'head')
def hairpin(g, b):
    f = f'{SRC}/parts/{g.cid}/hair_info.json'; I = json.load(open(f)) if os.path.exists(f) else {}; v = b['v']; h = v[b['W'][:, BI['head']] > .9]
    if 'bun' in I: B, ax, R = A_(I['bun']), unit(A_(I['bun_axis'])), float(I['bun_radius'])
    else: B, ax, R = np.array([0, h[:, 1].max() + .025, h[:, 2].max() - .135]), np.array([0, .9, .3]), .042
    d = unit(np.array([.86, 0, .50])); d = unit(d - ax * (d @ ax)); c = B + ax * R * .40; p = [c - d * (R + .036), c, c + d * (R + .024)]; t = np.linspace(0, 1, 9); P = np.stack([np.interp(t, [0, .5, 1], [q[k] for q in p]) for k in range(3)], 1) + ax * (.006 * np.sin(np.pi * t))[:, None]; col = ('#e2b11d', .22, 0)
    put(g, tube(P, np.interp(t, [0, .12, .8, 1], [.0008, .0022, .0032, .0034]), 8), col, 'head'); e = P[-1]; put(g, lathe(e, d, ax, [(.0034, -.001), (.0044, .0004), (.0044, .0022), (.0032, .0032)], 8), GOLD, 'head'); a = np.linspace(-np.pi / 2, np.pi / 2, 7); put(g, lathe(e + d * .0098, d, ax, [(max(.0072 * np.cos(x), .0004), .0072 * np.sin(x)) for x in a], 12), col, 'head')
# ---------------------------------------------------------------- body
def chain(L, wire=.00155, step=.0072, cloth=None):
    def f(g, b):
        J = b['J']; T = tree(b, part_mesh(g.cid, 'cloth', cloth) if cloth else ()); n = round(L / step); n += n % 2; t = np.arange(n) / n * 2 * np.pi; c = np.array([0, J['neck'][1] - .012, J['neck'][2] + .045]); r = wire * 2.1 + .001; k = L / (2 * np.pi * .098); x = c + np.stack([np.sin(t) * .098 * k, np.cos(t) * .098 * k * -1 - .015, -.03 * np.cos(t)], 1); o = x.copy(); s = L / n
        for it in range(420):
            v = (x - o) * (.94 if it < 300 else .8); o = x.copy(); x = x + v; x[:, 2] -= 9.8 * .004 ** 2 * 1.4
            for _ in range(8):
                for a in (0, 1): i = np.arange(a, n, 2); j = (i + 1) % n; d = x[j] - x[i]; l = np.linalg.norm(d, axis=1, keepdims=True); e = d * (.5 * (1 - s / np.maximum(l, 1e-6))); x[i] += e; x[j] -= e
            if it % 2 == 0 or it > 380:
                for i in range(n): p = push(T, x[i], r); o[i] += (p - x[i]) * .9; x[i] = p
            x = (x + x[(-np.arange(n)) % n] * [-1, 1, 1]) / 2; o = (o + o[(-np.arange(n)) % n] * [-1, 1, 1]) / 2 # stays centred
        W = near_w(b['v'], b['W'], x, 6); keep = [BI[q] for q in ('chest', 'neck', 'clavL', 'clavR', 'spine')]; Z = np.zeros_like(W); Z[:, keep] = W[:, keep]; W = Z / Z.sum(1, keepdims=True)
        for _ in range(4): W = W * .5 + (np.roll(W, 1, 0) + np.roll(W, -1, 0)) * .25
        a = np.arange(6) / 6 * 2 * np.pi; print('CHAIN', g.cid, 'low point', x[:, 2].min().round(3), 'links', n)
        for i in range(n):
            tg = unit(x[(i + 1) % n] - x[i - 1]); q, nn, _, _ = T.find_nearest(tuple(x[i])); nn = unit(A_(nn) - tg * (A_(nn) @ tg)); sd = np.cross(tg, nn); w = .62; pl = unit(sd * np.cos(w) + nn * np.sin(w)); p = x[i] + step * .80 * np.cos(a)[:, None] * tg + step * .50 * np.sin(a)[:, None] * pl; v2, f2 = tube(p, wire, 4, np.cross(tg, pl), True); g.mesh(v2, f2, np.repeat(W[i][None], len(v2), 0), sw=g.swatch(*GOLD), mirror=False)
    return f
def watch(at=-.046, up=0): # up: worn over a glove cuff of that thickness
    def f(g, b):
        H = b['J']['handL']; T, wf = sleeve(b, at - .022, at + .022, 5, 40, 1); w1 = lambda P: bone(len(P), 'farmL'); hw = .0088
        S = band(T, H, keyed((0, up - .0005), (.08, up + .0034), (.5, up + .0042), (.92, up + .0034), (1, up - .0005)), keyed((0, at + hw), (1, at - hw)))
        def bp(t):
            x = t.U * 24; y = t.V; row = (y > .30) * (y < .70); h = ss(.0, .10, np.minimum(x % 1, 1 - x % 1)); h2 = ss(.0, .10, np.abs(((x + .5) % 1) - .5)); k = np.where(row, h2, h) * ss(0, .035, np.minimum(np.abs(y - .30), np.abs(y - .70))); m = M(t, hexc('#dfaa42'), k * .0012, .30, 1.); m.mul(.55 + .45 * k); m.r += .10 * fbm(t.P, 200, 2) + np.where(row, -.10, .06); return m.out()
        g.surface('wband', S, np.linspace(0, 1, 27), [0, .08, .3, .7, .92, 1], w1, bp, (.21, .022), closed=True, flip=True, mirror=False, cover=0, k=.8)
        p = S(np.float64(.5), np.float64(.5)); c0 = H + D_ * at; n = unit(p - c0 - D_ * ((p - c0) @ D_)); p = p - n * .002; R = .0178; put(g, lathe(p, n, D_, [(R * .90, -.001), (R, .0015), (R, .0062), (R * .97, .0078), (R * .86, .0088), (R * .80, .0080), (R * .80, .0072)], 24), GOLD, 'farmL')
        def dial(t):
            X_, Y_ = (t.U - .5) * 2, (t.V - .5) * 2; r = np.hypot(X_, Y_); a = np.arctan2(X_, Y_); m = M(t, hexc('#f1e7cf'), 0, .16, 0); tick = np.abs(((a / (2 * np.pi) * 12 + .5) % 1) - .5) * r; m.mix(ss(.055, .035, tick) * (r > .66) * (r < .88), '#8a5a14', .0002, .3, 1.); m.mix(ss(.012, .008, np.abs(((a / (2 * np.pi) * 60 + .5) % 1) - .5) * r / 5) * (r > .90) * (r < .97), '#3a2a12')
            for an, l, w in ((-1.05, .48, .055), (1.05, .72, .04), (2.6, .78, .016)): al = X_ * np.sin(an) + Y_ * np.cos(an); ac = X_ * np.cos(an) - Y_ * np.sin(an); m.mix(ss(w + .015, w, np.abs(ac)) * (al > -.12) * (al < l), '#2a1c0c', .0002, .3)
            m.mix(ss(.09, .06, r), '#b9893a', .0003, .3, 1.); m.mul(1 - .25 * ss(.85, 1, r)); return m.out()
        k = 24; v, _ = lathe(p, n, D_, [(R * .81, .0075)], k); e = [(.5 + .5 * np.cos(q), .5 + .5 * np.sin(q)) for q in np.arange(k) / k * 2 * np.pi]; g.panel('dial', .034, .034, flat_src(.029, .029), dial, 1.1); g.mesh(v, [tuple(range(k))], w1(v), e, 'dial', mirror=False)
        cr = unit(np.cross(D_, n)); put(g, lathe(p + n * .0038 + cr * R, cr, n, [(.0022, -.001), (.0026, .0004), (.0026, .0026), (.0014, .0032)], 8, cap1=True), GOLD, 'farmL')
        for s in (1, -1): q = p + n * .0028; a = S(np.float64(.5 + s * .085), np.float64(.5)) + n * .0006; v, f_, _ = ribbon(resample([q + unit(a - q) * (R - .003), a], 3), np.tile(n, (3, 1)), .0165, .0034); put(g, (v, f_), GOLD, 'farmL')
    return f
def keys(g, b):
    T = tree(b, part_mesh(g.cid, 'cloth')); z = .945; y = -.012; h = T.ray_cast((-.6, y, z), (1, 0, 0)); p = A_(h[0]); n = A_(h[1]); n = unit(n * [1, 1, 0] + [-.4, 0, 0]); low = max((A_(T.ray_cast((-.6, y, z - q), (1, 0, 0))[0]) - p) @ n for q in (.03, .06, .09, .12)); p = p + n * (.010 + max(low, 0)); t_ = unit(np.cross(UP, n)); W = 'hips'; rs = np.random.default_rng(5)
    a = np.arange(18) / 18 * 2 * np.pi; cl = p + np.cos(a)[:, None] * t_ * .0085 + np.sin(a)[:, None] * UP * .021 + UP * .0; put(g, tube(cl, .0021, 6, n, True), STEEL, W); put(g, lathe(p + t_ * .0085 + UP * .004, UP, n, [(.0030, -.006), (.0033, -.005), (.0033, .005), (.0030, .006)], 8, True, True), GOLD, W)
    R = .0265; c = p - UP * (.021 + R - .003) + n * .001; put(g, tube(c + R * (np.cos(a)[:, None] * unit(t_ + n * .25) + np.sin(a)[:, None] * UP), .0019, 6, n, True), STEEL, W); put(g, tube(c + n * .0022 + (R + .0004) * (np.cos(a[:15])[:, None] * unit(t_ + n * .25) + np.sin(a[:15])[:, None] * UP), .0014, 5, n), STEEL, W)
    mats = [STEEL, GOLD, STEEL, ('#cf8a55', .40, .55), STEEL, GOLD, STEEL, ('#a4a9ad', .40, .60), GOLD]
    for i, m in enumerate(mats):
        f = (i - 4) / 4; an = -np.pi / 2 + f * .95; q = c + R * (np.cos(an) * unit(t_ + n * .25) + np.sin(an) * UP) + n * (.0030 * (i % 3) - .001); d = unit(-UP + t_ * f * .55 + n * .05 * (i % 2)); nn = unit(n + t_ * (rs.random() - .5) * .9); sd = np.cross(nn, d); L = .030 + .012 * rs.random(); r = .0098 + .002 * (i % 2); hub = q + d * (r - .0035)
        put(g, lathe(hub, nn, d, [(.0034, -.0011), (.0034, .0011), (r, .0011), (r + .0003, 0), (r, -.0011), (.0034, -.0011)], 10), m, W); v, f_, _ = ribbon(resample([hub + d * (r - .001), hub + d * (r + L)], 3), np.tile(nn, (3, 1)), .0066, .0020); put(g, (v, f_), m, W)
        for j in range(3): e = hub + d * (r + L - .004 - j * .006) + sd * .0042; v, f_, _ = ribbon(np.array([e - d * .0014, e + d * .0014]), np.tile(nn, (2, 1)), .0026 + .001 * (j % 2), .0018); put(g, (v, f_), m, W)
    e = c + R * (np.cos(-2.35) * t_ + np.sin(-2.35) * UP) + n * .007; q = resample([e + UP * .004, e - UP * .020 - t_ * .006, e - UP * .058 - t_ * .012], 6); v, f_, _ = ribbon(q, np.tile(n, (6, 1)), np.array([.008, .016, .019, .020, .020, .016]), .0034); put(g, (v, f_), ('#6b1a16', .5, 0), W)
ACC = dict(scale=[hairpin, hoops, pencil], wrench=[goggles], lucky=[chain(.67), glasses, watch(-.040)], drum=[headband('#b3262b', '#5c1518')], landlord=[chain(.69, .0018, .0084, lambda n: 'shirt' in n.lower()), watch(-.025, .0042), keys])
