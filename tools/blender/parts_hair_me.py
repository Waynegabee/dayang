# Hair of the custom fighter 新來的 → blender_src/parts/me/hair_<item>.blend + hair_<item>_scalp.npy, brows_<m|f>.blend
# blender -b --factory-startup -P tools/blender/parts_hair_me.py -- --items bob,pony
# Built on CAST['me_m'] with the tools of parts_hair.py. Strands are neutral grey: the game multiplies them by hair colour / tint0.
# tint0 .60 with roots at .40 and tips at .76 means .65 to 1.25 times the chosen colour: black keeps lit tips, near-white keeps grey roots.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parts_hair import *; from hair_tex import CAPUV
ROOT_, TIP_, T0 = '#a9a9a9', '#e2e2e2', [.6, .6, .6]; OUT = f'{SRC}/parts/me'; up3 = np.array([0, 0, 1.])

def style(b, seed, **k):
    s = Style('me_m', b, ROOT_, TIP_, seed); h = dict(front=.066, recess=.069, temple=.052, side=-.020, nape=-.026); h.update(k); E = s.h.ear; L = [q for q in s.h.line_std(**h) if q[0] < 90]
    s.h.hairline(L + [(90, E['z1'] + .008), (101, E['z1'] + .006), (108, E['zc'] + .016), (113, E['zc'] - .004), (118, E['z0'] + .004), (126, E['z0'] - .008), (145, E['z0'] + min(-.014, h['nape'] * .7)), (180, E['z0'] + h['nape'])], jag=.0018); return s # about 1 cm round the ear
def scalp(s, f):
    """density per body vertex: f(p, distance to the hairline, |azimuth|) on the skull, 0 elsewhere"""
    H = s.h; v = H.v; o = np.zeros(len(v)); r = np.random.default_rng(4).normal(0, .0014, len(v)); ear = (set(H.S[4]) | set(H.S[5])) - set(H.S[17]); sk = set(H.S[17]) | set(H.S[1]) | set(H.S[22])
    for i in sk - ear:
        if v[i][2] > H.b['J']['neck'][2] and np.linalg.norm(v[i] - H.C) < .22: o[i] = f(v[i], H.inside(v[i]) + r[i], abs(H.az(v[i])))
    s.den = np.clip(o, 0, 1); return s
def full(s, k=.95, o=0.):
    """dark scalp under long hair; at the sides and nape only where strands really cover it, or it reads as a stain behind the ear"""
    V = np.concatenate([np.asarray(q).reshape(-1, 3) for q in s.k.V]); near = lambda p: float(np.linalg.norm(V - p, axis=1).min())
    return scalp(s, lambda p, d, a: k * float(ss(-.004, .006, d) if a < 60 else ss(.001 + o, .009 + o, d) * ss(.0075, .0035, near(p))))
def save(s, item, extra=()):
    o = s.k.build('hair', s.b) if s.k.count else None; keep = [q for q in (o, *extra) if q]
    if o: o['tint'] = 'hair'; o['tint0'] = T0
    os.makedirs(OUT, exist_ok=True)
    for x in list(bpy.data.objects):
        if x not in keep: bpy.data.objects.remove(x)
    np.save(f'{OUT}/hair_{item}_scalp.npy', s.den.astype(np.float32)); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/hair_{item}.blend', compress=True)
    print('SAVED', item, sum(len(x.data.vertices) for x in keep)); return o
def sidehair(s, top, gap=.0078, L=.017, w=.0135, h=.0034, lo=.001, F=None, k=.95):
    """short hair on the sides and at the nape, below top(azimuth)"""
    H, rng = s.h, s.rng; F = F or (lambda q, m: np.array([0, .30, -1.]))
    for p, n, d in H.scatter(gap, rng):
        a = abs(H.az(p))
        if d < lo or a < 52 or p[2] > top(a) or s.burn(p): continue
        P, N = s.flow(p, F, L * rng.uniform(.7, 1.3) * float(ss(-.004, .016, d)) + .006, lambda t: .0007 + h * t, n=4); s.k.add(P, N, w * rng.uniform(.85, 1.15), 'IBE'[rng.integers(3)] if d > .006 else 'E', s.tint(k=k * rng.uniform(.94, 1.05), var=.05), cols=2, ao=(.84, 1))
def edge_hairs(s, F, az=(0, 64), step=2, L=(.018, .032), h=.0045, w=(.0065, .0095)):
    """single hairs that start on the hairline"""
    H, rng = s.h, s.rng
    for i in range(0, 360, step):
        if az[0] <= abs(H.az(H.hl[i])) <= az[1]: P, N = s.flow(H.hl[i] + [0, 0, rng.uniform(-.0015, .0025)], F, rng.uniform(*L), lambda t: .0005 + h * t, n=4); s.k.add(P, N, rng.uniform(*w), 'DEJ'[rng.integers(3)], s.tint(k=.97), cols=2)

def arc(s, F, a0=84, a1=152, rows=2, step=.0040, L=.022, h=.0022, w=.0105, k=.93, o0=.0005):
    """closes the edge above and behind the ear: the hairline runs almost straight down there, so roots are spaced by length, not by angle"""
    H, rng = s.h, s.rng
    for g in (-1, 1):
        q = H.hl[[(g * a + 180) % 360 for a in range(a0, a1)]]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        for r in range(rows):
            for x in np.arange(step * .5 * r, l[-1], step):
                p = np.array([np.interp(x, l, q[:, c]) for c in range(3)]); e = np.array([np.interp(min(x + .003, l[-1]), l, q[:, c]) - np.interp(max(x - .003, 0), l, q[:, c]) for c in range(3)]); m = H.near(p)[1]; i = unit(np.cross(m, e)); i = i if H.inside(p + i * .006) > H.inside(p - i * .006) else -i
                p = H.near(p + i * (o0 + .0065 * r + rng.uniform(-.001, .0015)))[0]; P, N = s.flow(p, F, L * (1 + .3 * r) * rng.uniform(.8, 1.2), lambda t: .0007 + h * (1 + .4 * r) * t, n=4, ear=.0010); s.k.add(P, N, w * rng.uniform(.85, 1.15) * np.array([.45, 1, .9, .5]), 'EDE'[rng.integers(3)] if r == 0 else 'IDC'[rng.integers(3)], s.tint(k=k, var=.05), cols=2, ao=(.85, 1))
def burnfill(s, gap=.0072, k=.92):
    """dense short hair in front of the ear, so the sideburn joins the side"""
    H, rng = s.h, s.rng
    for p, _, d in H.scatter(gap, rng):
        if s.burn(p) and d > .0008 and p[2] > H.ez - .020: P, N = s.flow(p, lambda q, m: np.array([0, .30, -1.]), .015 * rng.uniform(.85, 1.15), lambda t: .0008 + .0018 * t, n=4, ear=.0010); s.k.add(P, N, .0125 * rng.uniform(.85, 1.1) * np.array([.7, 1, .9, .5]), 'IED'[rng.integers(3)], s.tint(k=k, var=.05), cols=2, ao=(.9, 1))
down = lambda p, n: np.array([0, .38, -1.])

# ---- short styles
def buzz(b):
    """no strands at all: the skin material draws the stubble from the density"""
    s = style(b, 21, side=-.016, nape=-.022); H = s.h; scalp(s, lambda p, d, a: lerp(.70, .93, float(ss(H.ez - .03, H.ez + .05, p[2]))) * float(ss(-.003, .006, d))); save(s, 'buzz')

def fade(b):
    """side part on the left, brushed up and over at the front, sides faded to the skin"""
    s = style(b, 22, front=.069, recess=.071, temple=.054, side=-.012, nape=-.012); H, rng, k = s.h, s.rng, s.k; px = .040
    ridge = lambda a: np.interp(abs(a), [0, 40, 58, 90, 130, 180], [H.ez + .050, H.ez + .056, H.ez + .070, H.ez + .074, H.ez + .068, H.ez + .056])
    s.cap(h=.0016, inset=lambda a: np.interp(a, [0, 40, 58, 90, 130, 180], [.007, .012, .050, .062, .092, .098]), col=s.root * .8, rows=8, segs=54, zmin=lambda a: ridge(a) + .006)
    def D(p, n):
        fr = ss(-.03, -.085, p[1]); bk = ss(.02, .075, p[1]); r = np.array([-1 + .50 * fr, .15 + .75 * fr, .75 * fr]) * (1 - bk) + np.array([-.35 * np.sign(p[0] + .01), .45, -1]) * bk
        if p[0] > px - .002: r = np.array([.35, .9, -.10 + .3 * fr]) * (1 - bk) + r * bk
        return unit(r - n * (r @ n))
    G = [(p, rng.normal(0, .13), rng.uniform(.75, 1.25)) for p, _, d in H.scatter(.020, rng) if p[2] > H.ez + .04]; Gp = np.array([g[0] for g in G])
    def lay(p, L, w, lift, tl, kk, n, cols=2):
        g = G[int(np.argmin(((Gp - p) ** 2).sum(1)))]; a = g[1] + rng.normal(0, .07); e = float(ss(-.002, .020, p[2] - ridge(H.az(p)))); fr = float(ss(-.035, -.095, p[1])); left = p[0] > px; lf = lift * g[2] * lerp(.25, 1, e) * lerp(1, 1.75, fr) * (.45 if left else 1)
        F = lambda q, m: (lambda f: f * math.cos(a) + np.cross(m, f) * math.sin(a))(D(q, m)); Hh = lambda t: .0010 + lf * float(ss(-.05, .55, t)) * (1 - .45 * float(ss(.6, 1, t))) * float(ss(-.012, .016, s.q[2] - ridge(H.az(s.q)))) ; Ln = L * lerp(.45, 1, e) * (.75 if left else 1) * rng.uniform(.85, 1.15); P, N = s.flow(p, F, Ln, Hh, n=n)
        low = [i for i in range(n) if P[i][2] < ridge(H.az(P[i])) - .004]
        if low: P, N = s.flow(p, F, Ln * max(.35, low[0] / n), Hh, n=n) # stays on top of the fade
        k.add(P, N, w * rng.uniform(.85, 1.2) * np.interp(np.linspace(0, 1, n), [0, .25, .7, 1], [.7, 1, .95, .6]), tl[rng.integers(len(tl))], s.tint(k=kk, var=.06), cols=cols, bow=.2, round=.35, flip=rng.random() < .5, ao=(.55, .85, 1, 1.03), twist=rng.normal(0, 8))
    for gap, L, w, lift, tl, kk, n, c in ((.0165, .042, .027, .0070, 'AB', .88, 4, 2), (.0122, .050, .0155, .0125, 'BCD', .98, 5, 2), (.0150, .054, .0095, .0160, 'DCE', 1.05, 6, 2)):
        for p, _, d in H.scatter(gap, rng):
            if d > .003 and p[2] > ridge(H.az(p)) and not (46 < abs(H.az(p)) < 66 and d < .012): lay(p, L, w, lift, tl, kk, n, c)
    for i in range(-44, 45, 4): lay(H.hl[(i + 180) % 360] + [0, .002, .001], .050, .0145, .0125, 'CDB', 1., 6) # the front row stands up from the hairline
    edge_hairs(s, lambda p, n: D(p, n) + [0, 0, .5], az=(0, 44), step=4, h=.006)
    for a in range(-180, 180, 5): # the long top lies down over the fade
        if abs(a) < 50: continue
        for r in range(2):
            t = math.radians(a + rng.uniform(-1.5, 1.5)); z = ridge(a) + rng.uniform(-.003, .006) - .006 * r; h = H.T.ray_cast(Vector((0, H.C[1], z)), Vector((math.sin(t), -math.cos(t), 0)), .2)
            if h[0]: P, N = s.flow(np.array(h[0]), lambda q, m: np.array([0, .3, -1.]), rng.uniform(.010, .016), lambda u: .0007 + (.0022 - .0013 * r) * u, n=3); k.add(P, N, rng.uniform(.011, .015), 'EDE'[rng.integers(3)] if r == 0 else 'LE'[rng.integers(2)], s.tint(k=.88, var=.04), cols=2, ao=(.85, 1))
    def den(p, d, a): lo = H.hz(a) + (.002 if a > 60 else -.03); f = float(np.clip((p[2] - lo) / max(ridge(a) - lo, .01), 0, 1)); return (1.0 * f ** .45 if a > 50 else .95) * float(ss(-.003, .008, d))
    scalp(s, den); save(s, 'fade')

def spike(b):
    """hedgehog: even, gelled spikes that fan out from the crown, short tidy sides"""
    s = style(b, 23, side=-.018, nape=-.020); H, rng, k = s.h, s.rng, s.k; C0 = np.array([0, H.C[1] + .004, H.ez + .010])
    s.cap(h=.0020, inset=.008, rows=8, segs=54).rim(wide=.010, out=.0015, segs=66).burns(L=.014, gap=.0074); top = lambda a: H.ez + np.interp(a, [0, 40, 60, 100, 140, 180], [.05, .06, .066, .062, .056, .050])
    s.ear_edge(lambda p, n: np.array([0, .35, -1.]), rows=1, k=.9); arc(s, down, step=.0056, w=.0135); sidehair(s, lambda a: top(a) + .014, gap=.0142, L=.021, w=.0225, h=.005)
    for p, n, d in H.scatter(.0184, rng):
        if d < .003 or p[2] < top(abs(H.az(p))) - .004: continue
        f = float(ss(-.004, .030, p[2] - top(abs(H.az(p))))); fr = float(ss(-.05, -.10, p[1])); ax = unit(unit(p - C0) + up3 * .30 + np.array([0, -.15, .30]) * fr + rng.normal(0, .085, 3)); L = lerp(.024, .046, f) * rng.uniform(.86, 1.14)
        P0 = unit(np.cross(ax, [0, 1, .1])); r = lerp(.0055, .0095, f); tip = p + ax * L
        for j in range(4 if f > .4 else 3):
            t = np.linspace(0, 1, 4)[:, None]; g = j / (4 if f > .4 else 3) * 6.283 + rng.uniform(-.4, .4); o = P0 * math.cos(g) + np.cross(ax, P0) * math.sin(g); q = p + o * r + n * .0005; m = p + ax * L * .5 + o * r * .95; P = (1 - t) ** 2 * q + 2 * t * (1 - t) * m + t * t * (tip + o * .0008 + rng.normal(0, .001, 3)); vv = unit(o * .6 + n * .5)
            k.add(P, np.broadcast_to(vv, P.shape), lerp(.012, .0165, f) * rng.uniform(.9, 1.1) * np.array([1, .95, .65, .30]), 'CDC'[rng.integers(3)], s.tint(k=rng.uniform(.95, 1.08), var=.08), v=(.02, .86), bow=.32, round=.45, cols=2, flip=rng.random() < .5, ao=(.42, .82, 1, 1.12))
    edge_hairs(s, lambda p, n: np.array([p[0] * 5, .5, 1.]), az=(0, 58), step=4, h=.010, L=(.016, .026))
    full(s); save(s, 'spike')

def slick_(b):
    s = style(b, 24, front=.066, recess=.074, temple=.056, side=-.022, nape=-.026); slick(s, front=.018, crown=.013, back=.0050, gap=.0304, lite=True); burnfill(s); arc(s, down, L=.028, step=.0056, w=.0135); full(s); save(s, 'slick')

def mohawk(b):
    """a tall fan from the hairline to the nape between clipped sides"""
    s = style(b, 25, front=.066, recess=.070, temple=.052, side=-.012, nape=-.016); H, rng, k = s.h, s.rng, s.k; C0 = np.array([0, H.C[1] + .01, H.ez + .01])
    a0 = next(a for a in np.linspace(.2, 1.5, 200) if H.inside(H.ray([0, -math.cos(a), math.sin(a)], C0)[0]) > .004); a1 = math.radians(202); wd = lambda t: .021 * np.interp(t, [0, .12, .75, 1], [.6, 1, .95, .45]); hh = lambda t: np.interp(t, [0, .10, .32, .6, .85, 1], [.040, .064, .083, .076, .050, .022]); n = 46
    mid = [H.ray([0, -math.cos(a), math.sin(a)], C0) for a in np.linspace(a0, a1, n)]; V = np.zeros((n, 5, 3)); N = V.copy(); U = np.zeros((n, 5, 2)); u0, v0, u1, v1 = UVT['A']
    for i, (p, m) in enumerate(mid):
        for j, x in enumerate(np.linspace(-1, 1, 5)): q, nn, _ = H.near(p + [x * wd(i / (n - 1)), 0, 0]); V[i, j] = q + nn * (.0004 if abs(x) == 1 else .003); N[i, j] = nn; U[i, j] = lerp(u0, u1, .1 + .2 * j), lerp(v1, v0, .15 + .3 * abs((i / 8) % 2 - 1))
    k.grid(V, N, U, np.broadcast_to(s.root * .55, V.shape)); T = [unit(mid[min(i + 1, n - 1)][0] - mid[max(i - 1, 0)][0]) for i in range(n)]
    for i, (p, m) in enumerate(mid):
        t = i / (n - 1)
        for x in (-1, -.5, 0, .5, 1):
            for r in range(2 if abs(x) < 1 else 1):
                if r and i % 2: continue
                q, nn, _ = H.near(p + [x * wd(t) + rng.normal(0, .0015), 0, 0] + T[i] * rng.uniform(-.003, .003)); L = hh(t) * lerp(1, .55, abs(x) ** 1.5) * rng.uniform(.88, 1.10); ax = unit(m + np.array([x * .20 + rng.normal(0, .035), 0, 0]) + T[i] * (np.interp(t, [0, .14, .4, 1], [.42, .02, .02, .30]) + rng.normal(0, .07))); g = np.sign(x) if x else rng.choice([-1, 1]); u = np.linspace(0, 1, 5)[:, None]; P = q + ax * L * u + T[i] * L * .14 * u ** 2 + np.array([-x * .22 * L, 0, 0]) * u ** 2
                up = unit(np.array([g, 0, 0]) + rng.normal(0, .18, 3)) if r == 0 else unit(T[i] * (-1 if t < .5 else 1) + np.array([g * .45, 0, 0])); vol = unit(np.array([g * .8, 0, 0]) + m * .6); c = 3 if r == 0 and abs(x) < 1 else 2
                k.add(P, up, rng.uniform(.0155, .021) * np.interp(u[:, 0], [0, .4, .8, 1], [.85, 1.05, .85, .5]), 'BACB'[rng.integers(4)], s.tint(k=rng.uniform(.9, 1.08), var=.09), bow=.25, round=.4, flip=rng.random() < .5, ao=(.38, .78, 1, 1.12), cols=c)
                for e in range(c): k.N[-1 - e] = unit(k.N[-1 - e] * .35 + vol)
    scalp(s, lambda p, d, a: float(ss(-.003, .006, d)) * max(.66, .97 * float(ss(.030, .016, abs(p[0]))) * (p[2] > H.ez or p[1] > 0))); save(s, 'mohawk')

# ---- long styles
def soft(o, H, z1, z0, neck=.45, chest=0., pred=None):
    """long ends follow the neck and the chest a little: weight grows from 0 at height z1 to its full share at z0"""
    v = verts(o); G = {b: o.vertex_groups.get(b) or o.vertex_groups.new(name=b) for b in ('head', 'neck', 'chest')}
    for i, p in enumerate(v):
        if pred is not None and not pred(p): continue
        t = float(ss(z1, z0, p[2]))
        if t > .001: a, c = neck * t, chest * t; [G[k].add([i], w, 'REPLACE') for k, w in (('head', 1 - a - c), ('neck', a), ('chest', c)) if w > 0 or k == 'head']

def bob(b):
    """chin-length, one clean hem, parted on the left, a light fringe swept to the right"""
    s = style(b, 26, front=.064, recess=.066, temple=.052, side=-.014, nape=-.034); H, rng, k = s.h, s.rng, s.k; E = H.ear; hem = H.chin[2] + .006; px = .026
    s.cap(h=.0022, inset=.006, rows=8, segs=54, col=s.root * .8)
    def part(u): a = lerp(.70, 2.05, u); return H.ray([px / .1 * lerp(1, .55, u), -math.cos(a), math.sin(a)])[0] # u 0 = hairline, 1 = crown
    def lock(ah, u, clear, hz, w, tl, kk, n=8, cols=3, v=(.06, .64), lift=0., tuck=1.):
        """from the parting over the skull to azimuth ah, then straight down to the hem"""
        r = part(u); d0 = unit(r - H.C); t = math.radians(ah); zl = lerp(.12, .02, float(ss(60, 130, abs(ah)))); d1 = unit([math.sin(t), -math.cos(t), zl]); w0 = math.acos(np.clip(d0 @ d1, -1, 1)); P, N = [], []
        for q in np.linspace(0, 1, 15): p, m = H.ray((math.sin((1 - q) * w0) * d0 + math.sin(q * w0) * d1) / math.sin(w0)); P.append(p + m * (.0022 + (clear * .8 + lift * math.sin(math.pi * min(1, q * .9 + .06))) * float(ss(0, .30, q)))); N.append(m)
        p = P[-1]; o = unit([math.sin(t), -math.cos(t) , 0]); z0 = p[2]; ear = float(ss(62, 80, abs(ah)) * ss(118, 100, abs(ah)))
        for q in np.linspace(0, 1, 10)[1:]:
            z = lerp(z0, hz, q); x = p + o * (.006 * math.sin(math.pi * min(1, q * 1.2)) + .007 * ear * math.sin(math.pi * q) - tuck * (.006 * q + lerp(.012, .024, float(ss(100, 165, abs(ah)))) * float(ss(.35, 1, q)))) + np.array([0, -.010 * q * float(ss(85, 55, abs(ah))), 0]); x[2] = z; x = H.lift(x, clear * .8 + .002, H.Te) if z > H.chin[2] - .02 else x; P.append(x); N.append(o)
        P, N = np.array(P), np.array(N)
        for _ in range(2): P[1:-1] = P[1:-1] * .5 + (P[:-2] + P[2:]) * .25
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; T = unit(np.diff(P, axis=0)); tn = np.arccos(np.clip((T[1:] * T[:-1]).sum(1), -1, 1)); G = L / L[-1] + 1.1 * np.r_[0, 0, np.cumsum(tn)] / max(tn.sum(), .1); g = np.interp(np.linspace(0, G[-1], n), G, L); P, N = (np.array([np.interp(g, L, A[:, c]) for c in range(3)]).T for A in (P, N)); k.add(P, unit(N), w * np.interp(g / L[-1], [0, .2, .5, .9, 1], [.35, .8, 1, 1, .92]) * rng.uniform(.92, 1.08), tl[rng.integers(len(tl))], s.tint(k=kk, var=.05), v=v, bow=.18, round=.4, cols=cols, flip=rng.random() < .5, ao=(.8, 1, 1, .98, .92), twist=rng.normal(0, 5))
    um = lambda a: float(np.clip(np.interp(abs(a), [46, 80, 120, 180], [.06, .45, .85, 1]) + rng.normal(0, .07), 0, 1))
    A = lambda st, off=0, a0=48: [g * a for g in (-1, 1) for a in np.arange(a0 + off, 180, st)]
    for a in A(8.5): lock(a, um(a), .0030, hem + .006, .034, 'A', .74, n=8, cols=2, v=(.10, .58), tuck=1.3)
    for a in A(5.6, 1): lock(a + rng.normal(0, 1.5), um(a), .0052 + rng.uniform(0, .0012), hem + rng.uniform(-.001, .003), rng.uniform(.021, .030), 'AB', .95, n=14, lift=.004)
    for a in A(4.6, 3): lock(a + rng.normal(0, 2.5), um(a), .0075 + rng.uniform(0, .0015), hem + rng.uniform(-.003, .003), rng.uniform(.012, .019), 'BCA', 1.03, n=14, cols=2, v=(.04, .70), lift=.0055)
    for g in (-1, 1): # soft inner edge beside the face
        for j in range(5): lock(g * (44 + 2.2 * j), .02 + .04 * j, .0045 + .001 * (j % 3), hem + rng.uniform(.000, .010), .012, 'DC', 1.03, n=10, cols=2, v=(.03, .84), lift=.003, tuck=.7)
    def sweep(u0, x1, xm, ze, w, tl, kk, off, v=(.03, .9), n=9): # from the parting over the front of the scalp, across the forehead into the side
        r = part(u0); d0 = unit(r - H.C); m0 = H.front(xm, H.ez + .070)[0]; d1 = unit(m0 - H.C); w0 = math.acos(np.clip(d0 @ d1, -1, 1)); P, N = [], []
        for q in np.linspace(0, 1, 5)[:-1]: p, m = H.ray((math.sin((1 - q) * w0) * d0 + math.sin(q * w0) * d1) / math.sin(w0)); P.append(p + m * (.002 + off * float(ss(0, .6, q)))); N.append(m)
        for q in np.linspace(0, 1, 6): x, m = H.front(lerp(xm, x1, q ** 1.15), lerp(H.ez + .070, ze, q)); P.append(x + m * (off * (1 - .55 * q) + .0016)); N.append(m)
        P, N = np.array(P), np.array(N); P[1:-1] = P[1:-1] * .5 + (P[:-2] + P[2:]) * .25; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; g = np.linspace(0, L[-1], n); P, N = (np.array([np.interp(g, L, A[:, c]) for c in range(3)]).T for A in (P, N))
        k.add(P, unit(N), w * np.interp(np.linspace(0, 1, n), [0, .2, .7, 1], [.6, 1, .9, .5]), tl, s.tint(k=kk, var=.05), v=v, bow=.2, round=.45, cols=2, flip=rng.random() < .5, ao=(.8, 1, 1, 1))
    for m, w, kk, off in ((11, .024, .90, .0045), (17, .015, 1.0, .0066), (9, .009, 1.05, .0082)):
        for j in range(m): u = (j + rng.uniform(.1, .9)) / m; sweep(.03 + .40 * u, lerp(.004, -.074, u ** .85), lerp(px - .004, -.050, u), H.ez + lerp(.036, .012, u) + rng.uniform(-.005, .004), w * rng.uniform(.9, 1.1), 'BCD'[rng.integers(3)] if w < .02 else 'B', kk, off + rng.uniform(0, .0008))
    for j in range(9): u = (j + .5) / 9; sweep(.02 + .22 * u, lerp(.054, .076, u), lerp(px + .006, .056, u), H.ez + lerp(.050, .020, u), .014 * rng.uniform(.9, 1.1), 'BCD'[j % 3], .98, .0045 + .0006 * (j % 3))
    full(s); o = save_soft(s, 'bob', lambda o: soft(o, H, H.ez - .03, hem, neck=.42))
def save_soft(s, item, f, extra=()):
    B = s.k.build
    def build2(*a, **k): o = B(*a, **k); f(o); return o
    s.k.build = build2; return save(s, item, extra)

def tight(s, A, R, dens=1., k=1., volume=1.):
    """everything combed tightly to the point A (hair tie): the base of the ponytail and the bun"""
    H, rng = s.h, s.rng; stop = lambda p: np.linalg.norm(p - A) < R; F = lambda p, n: (lambda a: unit(a) + np.array([0, .35, .15]) * ss(.07, .13, np.linalg.norm(a)) * ss(.02, -.04, p[1]))(A - p)
    vol = lambda p, t: (.0020 + .0065 * volume * ss(H.ez + .05, H.top, p[2]) * ss(0, .25, t)) * (1 - .3 * ss(.8, 1, t))
    s.cap(h=.0019, inset=.006, segs=54, rows=8).rim(wide=.009, out=.0015, segs=72); s.burns(L=.018, h=.0012, gap=.0076); s.ear_edge(F, rows=1, k=.95); arc(s, F, a0=66, L=.034, h=.0016, k=.97, o0=-.0045)
    hr = [i for i in range(360) if not (66 < abs(H.az(H.hl[i])) < 84)]; inner = [(p, d) for p, _, d in H.scatter(.038, rng) if d > .012 and not s.burn(p) and np.linalg.norm(p - A) > R + .022]
    gather(s, F, stop, .029, .012, lambda p, t: vol(p, t) * .55, 'AAB', [(H.hl[i] - H.hn[i] * .0003 + [0, 0, .004], .01) for i in hr[::9]], k=.78, n=8, var=.06); gather(s, F, stop, .026, .011, lambda p, t: vol(p, t) * .85, 'AAB', inner, k=.92, n=7, var=.05, r0=.10)
    gather(s, F, stop, .0155, .007, vol, 'BCAB', [(H.hl[i] + [0, 0, .001], 0) for i in hr[4::7]], k=1.03, n=8, var=.07)
    for i in range(0, 360, 5):
        if not 62 < abs(H.az(H.hl[i])) < 86: P, N = s.flow(H.hl[i] - H.hn[i] * .0003 + rng.normal(0, .001, 3), F, rng.uniform(.02, .036), lambda t: .0005 + .0022 * t, n=4); s.k.add(P, N, rng.uniform(.007, .011), 'EDE'[rng.integers(3)], s.tint(k=.97), cols=2)
    return F

def pony(b):
    s = style(b, 27, front=.064, recess=.066, temple=.051, side=-.014, nape=-.036); H, rng, k = s.h, s.rng, s.k; A, An = H.ray(np.array([0, .74, .68])); R = .020; tight(s, A, R)
    ax = unit(An + [0, .25, .25]); c0 = A + ax * .004; K = np.array([c0, c0 + ax * .045 + up3 * .012, c0 + np.array([.004, .098, -.022]), c0 + np.array([.014, .108, -.100]), c0 + np.array([.004, .088, -.175]), c0 + np.array([-.010, .098, -.245])]) # the tail rises, falls and swings out again at the end
    def cur(t): # Catmull-Rom through K
        x = min(t, .9999) * (len(K) - 1); i = int(x); f = x - i; p = [K[max(0, min(len(K) - 1, i + j))] for j in (-1, 0, 1, 2)]; return .5 * (2 * p[1] + (p[2] - p[0]) * f + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * f * f + (3 * p[1] - p[0] - 3 * p[2] + p[3]) * f ** 3)
    n = 10; tt = np.linspace(0, 1, 60); Q = np.array([cur(t) for t in tt]); T = unit(np.gradient(Q, axis=0)); X_ = np.array([1., 0, 0]); X = np.array([unit(X_ - t * (X_ @ t)) for t in T]); Y = np.cross(T, X); rad = lambda t: np.interp(t, [0, .08, .3, .6, .85, 1], [.0085, .012, .024, .025, .017, .006])
    for ly, (m, kr, w, tl, kk) in enumerate(((9, .45, .034, 'A', .74), (15, .82, .026, 'AB', .95), (15, 1.0, .017, 'BCD', 1.05), (7, 1.1, .011, 'DE', 1.08))):
        for i in range(m):
            f0 = i / m * 6.283 + rng.uniform(-.2, .2); tw = rng.normal(.5, .25); t1 = rng.uniform(.84, 1.0) if ly else rng.uniform(.72, .85); u = np.linspace(0, t1, n); P, N = [], []
            for t in u: j = t * 59; c, x, y = (np.array([np.interp(j, np.arange(60), Z[:, q]) for q in range(3)]) for Z in (Q, X, Y)); f = f0 + tw * t; o = x * math.cos(f) * 1.08 + y * math.sin(f) * .86; P.append(c + o * rad(t) * kr); N.append(o)
            k.add(np.array(P), np.array(N), w * np.interp(u / t1, [0, .12, .4, .75, 1], [.45, .7, 1, .9, .5]) * rng.uniform(.9, 1.1), tl[rng.integers(len(tl))], s.tint(k=kk, var=.06), v=(.03, .97 if ly else .7), bow=.25, round=.5, cols=3 if ly < 2 else 2, flip=rng.random() < .5, ao=(.7, .95, 1, 1, 1))
    r = .0135 # the tie: a strand of the same hair wound round the base
    for j in range(3): a = np.linspace(0, 6.9, 13) + j * 2.1; x, y = unit(np.cross(ax, [0, 0, 1.])), None; y = np.cross(ax, x); c = c0 + ax * (.002 + .0055 * j); P = c + (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y) * r + ax * (a[:, None] / 6.9 - .5) * .004; k.add(P, np.cos(a)[:, None] * x + np.sin(a)[:, None] * y, .0085, 'A', s.tint(k=.8, var=.03), v=(.1, .8), cols=3, bow=.5)
    for g, a, L in ((1, 54, .075), (-1, 56, .085), (1, 60, .055)): q = H.hl[(g * (a + 12) + 180) % 360] + [0, .006, .004]; P, N = s.hang(q, [g * .4, -.3, .1], L, n=7, h=.004, wave=.004, hug=.010); k.add(P, N, .008 * np.array([.3, .6, .8, .8, .75, .6, .35]), 'DEF'[rng.integers(3)], s.tint(k=1.05), cols=2, twist=rng.normal(0, 20))
    full(s, o=.002); tail = lambda p: p[1] > H.back + .006
    save_soft(s, 'pony', lambda o: soft(o, H, H.ez + .02, H.ez - .19, neck=.35, chest=.25, pred=tail))

def bun_(b):
    """top knot, high at the back"""
    s = style(b, 28, front=.065, recess=.067, temple=.051, side=-.016, nape=-.032); H, rng = s.h, s.rng; A, An = H.ray(np.array([0, .52, .86])); R = .036; tight(s, A, R * .66, volume=1.15); bun(s, A + An * .021, unit(An + [0, .10, .05]), R, flat=.84, n=30, stray=5)
    for a in (158, 172, -164): p = H.hl[a % 360 - 180]; P, N = s.hang(p, [0, .4, -.5], rng.uniform(.018, .028), n=5, h=.0025, wave=.003); s.k.add(P, N, .007, 'FE'[rng.integers(2)], s.tint(k=1.), cols=2)
    full(s, o=.002); save(s, 'bun')

# ---- headwear
def capmesh(s):
    """six-panel baseball cap: structured front, curved brim, rear opening with strap, button"""
    H = s.h; V, F, U = [], [], []; n0 = 0
    def grid(P, T, flip=False, mask=None):
        nonlocal n0
        r, c = P.shape[:2]; i = np.arange(r * c).reshape(r, c) + n0; q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1); q = q[..., ::-1] if flip else q; q = q.reshape(-1, 4) if mask is None else q[mask]; V.append(P.reshape(-1, 3)); U.append(T.reshape(-1, 2)); F.append(q); n0 += r * c
    uv = lambda r, a, b: np.array([lerp(r[0] + 2, r[2] - 2, a) / 512, 1 - lerp(r[1] + 2, r[3] - 2, b) / 512])
    top = np.array([0, H.C[1] + .004, H.top + .016]); base_ = lambda a: H.ez + np.interp(abs(a), [0, 40, 75, 100, 140, 180], [.046, .044, .036, .030, .018, .012])
    arch = lambda a: base_(a) + .040 * math.sqrt(max(0, 1 - ((180 - abs(a)) / 24) ** 2)) if abs(a) > 156 else base_(a)
    def skull(a, z): t = math.radians(a); d = np.array([math.sin(t), -math.cos(t), 0]); h = H.T.ray_cast(Vector(np.array([0, H.C[1], z]) + d * .3), Vector(-d), .3); return np.array(h[0]) if h[0] else np.array([0, H.C[1], z]) + d * .09
    def wall(a, z0, f): # f 0 = lower edge, 1 = button: an ellipse-like profile that stays clear of the hair
        t = math.radians(a); p = skull(a, z0); d = np.array([math.sin(t), -math.cos(t), 0]); r0 = (p - top) @ d + .0075; fr = float(ss(75, 20, abs(a))); e = lerp(2.15, 2.75, fr); th = f * math.pi / 2; c, q = math.cos(th) ** (2 / e), math.sin(th) ** (2 / e); return np.array([top[0], top[1], z0]) + d * r0 * c + np.array([0, 0, top[2] - z0]) * q
    rows = 10; fs = np.linspace(0, 1, rows)
    for pn in range(6): # panels: the two front ones share one chart
        if pn == 1: continue
        a0, a1, r, cols = (-60, 60, CAPUV['front'], 21) if pn == 0 else (60 * (pn - 1), 60 * pn, CAPUV['side'], 10); aa = np.linspace(a0, a1, cols); P = np.zeros((rows, cols, 3)); T = np.zeros((rows, cols, 2))
        for j, a in enumerate(aa):
            q = (a + 180) % 360 - 180 if a != 180 else 180; g = j / (cols - 1); sm = min(abs(((a % 60) + 30) % 60 - 30) / 4., 1) # shallow crease along each seam
            for i, f in enumerate(fs): p = wall(q, arch(q), f); P[i, j] = p - (p - (top - [0, 0, .06])) * .011 * (1 - sm) * float(ss(0, .15, f)); T[i, j] = uv(r, .5 + (g - .5) * lerp(1, .10, f ** 1.6), 1 - f * .98)
        grid(P, T, flip=True)
    # inside: sweatband strip folded in at the lower edge
    aa = np.r_[np.arange(-180, -60, 60 / 9), np.arange(-60, 60, 6), np.arange(60, 180.1, 60 / 9)]; m_ = len(aa); P = np.zeros((2, m_, 3)); T = np.zeros((2, m_, 2)); c = lambda p: unit((p - top) * [1, 1, 0])
    for j, a in enumerate(aa): p = wall(a, arch(a), 0); P[0, j] = p - c(p) * .0008 + [0, 0, .0010]; P[1, j] = wall(a, arch(a), .12) - c(p) * .0035; T[0, j] = (j / m_ * 3 % 1, 1 - 466 / 512); T[1, j] = (j / m_ * 3 % 1, 1 - 451 / 512)
    grid(P, T)
    aa = np.linspace(152, 208, 11); P = np.zeros((4, 11, 3)); T = np.zeros((4, 11, 2)) # strap across the opening, two-sided
    for j, a in enumerate(aa):
        q = (a + 180) % 360 - 180; p = wall(q, base_(q), 0); d = c(p)
        for i, (z, o) in enumerate(((0, .0012), (.013, .0012), (.013, -.0010), (0, -.0010))): P[i, j] = p + d * o + [0, 0, z]; T[i, j] = (.1 + .8 * j / 10, 1 - (508 - (18 if i in (1, 2) else 0)) / 512)
    grid(P, T)
    nb, nr = 25, 8; sheet = [] # brim: shared outline, bent down at both sides
    for i, f in enumerate(np.linspace(0, 1, nr)):
        for j, x in enumerate(np.linspace(-1, 1, nb)):
            a = x * 58; p = wall(a, base_(a), 0); L = .070 * (1 - abs(x) ** 2.6) ** .62 + .0005; q = p + np.array([x * .012, -1, 0]) * L * f; q[2] += -.0012 - .016 * (f * L / .07) - .019 * x * x * f ** .7 * (L / .07) ** .3; q += [0, .0012, .0026] if i == 0 else [0, 0, 0]; sheet.append(q)
    S_ = np.array(sheet).reshape(nr, nb, 3); gu = np.linspace(0, 1, nb); gv = np.linspace(0, 1, nr)
    grid(S_, np.array([[uv(CAPUV['top'], u, v) for u in gu] for v in gv])); B_ = S_.copy(); B_[:, :, 2] -= .0032; grid(B_, np.array([[uv(CAPUV['under'], u, v) for u in gu] for v in gv]), flip=True); R_ = np.stack([S_[-1], B_[-1]]); grid(R_, np.array([[uv(CAPUV['top'], u, v) for u in gu] for v in (1, .97)]))
    th, ph = np.linspace(0, 6.283, 11), np.linspace(0, 1.57, 4); P = np.array([[top + np.array([math.cos(t) * .0085 * math.cos(p), math.sin(t) * .0085 * math.cos(p), .0055 * math.sin(p) - .001]) for t in th] for p in ph]); grid(P, np.array([[uv(CAPUV['side'], .5 + .05 * math.cos(t) * math.cos(p), .3 + .05 * math.sin(t) * math.cos(p)) for t in th] for p in ph]))
    V, F, U = np.concatenate(V), np.concatenate(F), np.concatenate(U); o = mesh_obj('cap', V, F, uv=U[F.reshape(-1)]); import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5); bm.to_mesh(o.data); bm.free(); o.data.shade_smooth(); v = verts(o); rng = np.random.default_rng(1)
    t = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get()); nn = np.array([q.vector[:] for q in o.data.vertex_normals]); D = unit(rng.normal(size=(40, 3))); a = np.array([np.mean([t.ray_cast(Vector(p + n * .001), Vector(d if d @ n > 0 else -d), .05)[0] is None for d in D]) for p, n in zip(v, nn)]); c4 = np.ones((len(v), 4), np.float32); c4[:, :3] = (.55 + .45 * a)[:, None]; o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', c4.reshape(-1))
    for q, x in dict(kind='cloth', tex='hair_cap', texsize=512, rough=.86, nocover=1, tint='top', tint0=T0).items(): o[q] = x
    W = np.zeros((len(v), len(BONES))); W[:, BI['head']] = 1; X_give(o, W); print('CAP verts', len(v)); return o, base_, arch
def X_give(o, W): X.give_weights(o, W)

def cap_(b):
    s = style(b, 29, side=-.020, nape=-.024); o, base_, arch = capmesh(s); H = s.h; top = lambda a: arch(a) + (.010 if a < 150 else .026)
    s.rim(wide=.010, out=.0015, segs=66, az=lambda a: a > 60); burnfill(s); s.ear_edge(down, rows=1, k=.95); arc(s, down); sidehair(s, top, gap=.0088, L=.020, w=.0165, h=.0036); edge_hairs(s, down, az=(150, 180), step=3, L=(.012, .018), h=.003); full(s); save(s, 'cap', [o])
def towel_(b):
    s = style(b, 30, side=-.022, nape=-.024); H, E = s.h, s.h.ear; edge = lambda a: np.interp(abs(a), [0, 30, 60, 90, 120, 150, 180], [H.ez + .042, H.ez + .042, H.ez + .036, E['z1'] + .011, E['z1'] - .002, E['zc'] + .014, E['zc'] + .008])
    s.rim(wide=.010, out=.0015, segs=66, az=lambda a: a > 60); burnfill(s); s.ear_edge(down, rows=1, k=.95); arc(s, down); sidehair(s, lambda a: edge(a) + .010, gap=.0092, L=.020, w=.0165, h=.0034); edge_hairs(s, down, az=(150, 180), step=3, L=(.012, .018), h=.003); t = towel(s, edge, res=(24, 96, 100, 12), TK=-40.); full(s); save(s, 'towel', [t])

def brows_(sex):
    """fixed colour: single tapered hairs over the painted brow (same curve, skin_look.py), with the skin's morphs"""
    import skin_look; cid = 'me_' + sex; b = build(CAST[cid]); b['id'] = cid; s = Style(cid, b, '#1a1412', '#2a211d', 31); H, rng = s.h, s.rng; B = skin_look.LOOK[cid]['brow']; pts, wd = np.array(B['p'], float), np.array(B['w'], float); t = np.arange(len(pts)); f = sex == 'f'; s.k.face = True; n = 105 if f else 135
    for g in (-1, 1):
        for i in range(n):
            u = (i + rng.random()) / n; q = u * (len(pts) - 1); x, z = np.interp(q, t, pts[:, 0]), np.interp(q, t, pts[:, 1]); w = np.interp(q, t, wd); o = rng.uniform(-.46, .42) * float(ss(-.12, .16, u)); e = pts[min(int(q) + 1, len(pts) - 1)] - pts[min(int(q), len(pts) - 2)]; a = e[1] / e[0]
            rise = lerp(1.7, .18, min(1, u * 1.9)) if o < .1 else lerp(.9, -.22, min(1, u * 1.9)); y = np.interp(x, [8, 13, 34, 57, 66], [-141, -140, -137, -123, -114]); p, m = H.cn([g * x, y, z + o * w]); d = np.array([g * 1., .02 * x * u, a + rise + rng.normal(0, .10)])
            L = B['len'] / 1000 * float(lerp(.50, 1, ss(0, .28, u)) * lerp(1, .70, ss(.75, 1, u))) * rng.uniform(.75, 1.1); P, N = s.flow(p, lambda q_, w_: d, L, lambda q_: .00015 + .0007 * math.sin(math.pi * min(1, .1 + .75 * q_)), n=4)
            s.k.add(P, N, (.00052 if f else .00064) * rng.uniform(.8, 1.2) * np.array([.8, 1, .62, .06]), 'A', s.tint(k=1., var=.10), v=(.18, .34), uc=(.40, .60), cols=2, round=.2)
    o = s.k.build('brows', b); os.makedirs(OUT, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/brows_{sex}.blend', compress=True); print('SAVED brows', sex, len(o.data.vertices))

ITEMS = dict(buzz=buzz, fade=fade, spike=spike, slick=slick_, mohawk=mohawk, bob=bob, pony=pony, bun=bun_, cap=cap_, towel=towel_)
if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('--items', default=','.join([*ITEMS, 'brows_m', 'brows_f'])); A = a.parse_args(sys.argv[sys.argv.index('--') + 1:])
    for i in A.items.split(','):
        reset()
        if i in ('brows_m', 'brows_f'): brows_(i[-1]); continue
        b = build(CAST['me_m']); b['id'] = 'me_m'; ITEMS[i](b)
