"""Dirt, cracks and marks for kit.decal(): decal('rust_streak', .3, 1.2, at, seed=4). Every function is fn(w, h, seed=.., a=strength, ..) -> RGBA picture of exactly w x h px that fades out before its edges; it looks alike at 60 and at 1200 px.
Walls (top of the picture = up): rust_streak water_stain moss soot peel wall_crack tape_marks missing_tiles. Ground: floor_crack oil_spot tyre_marks gum_spots paint_line drain manhole patch footprints_wet puddle_edge. The colour of an area covered by several layers is worked out in `Lay`."""
from atlas import *
R = np.random.default_rng
def XY(w, h): """places 0..1, y down; and in units of the shorter side"""; s = min(w, h); x, y = (np.arange(w, dtype=np.float32) + .5)[None], (np.arange(h, dtype=np.float32) + .5)[:, None]; return x / w, y / h, x / s, y / s
def nz(w, h, k, seed, oct=5): """noise -1..1 with a deviation of about .35; k: size of the largest spots as a part of the shorter side"""; return np.clip((noise(w, h, max(2.2, min(w, h) * k), seed, oct) - .5) * 3, -1, 1)
def rim(w, h, m=.08): """1 inside, 0 at the edges"""; x, y, _, _ = XY(w, h); return step(np.minimum(x, 1 - x), 0, m * min(1, h / w)) * step(np.minimum(y, 1 - y), 0, m * min(1, w / h))
def soft(m, r): return np.asarray(Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(max(.01, r))), np.float32) / 255
class Lay:
    """layers of colour over nothing"""
    def __init__(s, w, h): s.c = np.zeros((h, w, 3), np.float32); s.a = np.zeros((h, w), np.float32); s.w, s.h = w, h
    def put(s, col, m):
        m = np.clip(np.broadcast_to(m, s.a.shape), 0, 1); c = np.asarray(rgb(col)[:3] if isinstance(col, str) else col, np.float32); a = m + s.a * (1 - m); k = (m / np.maximum(a, 1e-5))[..., None]; s.c = s.c * (1 - k) + c * k; s.a = a; return s
    def pic(s, a=1, m=1):
        al = np.clip(s.a * a * m, 0, 1); c = s.c
        if (al < .01).any() and (al > .01).any(): b = Image.fromarray(np.dstack([c * al[..., None], al * 255]).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)); b = np.asarray(b, np.float32); k = b[..., 3:] / 255; c = np.where((al < .02)[..., None], np.where(k > .004, b[..., :3] / np.maximum(k, .004), c[al > .01].mean(0)), c) # colour goes on under the clear part, no dark fringe
        return Image.fromarray(np.dstack([c.clip(0, 255), al * 255]).round().astype(np.uint8), 'RGBA')
def two(c, d, t): """colour between two"""; t = np.clip(t, 0, 1)[..., None]; return np.array(rgb(c)[:3], np.float32) * (1 - t) + np.array(rgb(d)[:3], np.float32) * t
def draw(w, h, fn, k=3):
    """fn(d, s) draws white on black with s px per unit of the shorter side, smoothed"""
    k = min(k, max(1, 3600 // max(w, h))); im = Image.new('L', (w * k, h * k)); fn(ImageDraw.Draw(im), min(w, h) * k); return np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255
def path(r, p, an, n, l, turn, pull=.3):
    q = [np.array(p, float)]; a = an
    for _ in range(n): a += r.normal() * turn - (a - an) * pull; q.append(q[-1] + np.array([math.cos(a), math.sin(a)]) * l)
    return q
def crackmap(w, h, seed, n, wid, branch, ang=None):
    """branching cracks through the picture; wid: greatest width as a part of the shorter side"""
    r = R(seed); W, H = w / min(w, h), h / min(w, h); L = max(W, H)
    def go(d, s):
        todo = []
        for i in range(n):
            if ang is None: c = np.array([W * r.uniform(.42, .58), H * r.uniform(.42, .58)]); t = r.random() * 6.28 + i * 6.28 / n; todo.append((c, t, L * r.uniform(.35, .55), wid))
            else: t = math.radians(ang) + r.normal() * .12; c = np.array([W / 2, H * r.uniform(.4, .6)]) - np.array([math.cos(t), math.sin(t)]) * L * .5; todo.append((c, t, L * 1.0, wid))
        while todo:
            p, a, l, k = todo.pop(); m = max(4, int(l / .014)); q = path(r, p, a, m, l / m, .6, .2)
            for i in range(m):
                f = (1 - i / m) if ang is None or k < wid else min(1, (m - i) / m * 3, i / m * 5 + .1); ww = k * (.35 + .9 * f * r.uniform(.6, 1.2)); d.line([tuple(q[i] * s), tuple(q[i + 1] * s)], fill=int(255 * min(1, .35 + f)), width=max(1, round(ww * s)))
                if r.random() < branch * .65 and l > .15: todo.append((q[i], a + r.choice([-1, 1]) * r.uniform(.5, 1.2), l * r.uniform(.15, .45), k * .55))
    return draw(w, h, go)
def rundown(w, h, seed, n, top=.06, spread=.8, wid=.05):
    """water running down from the top: n thin runs of different length -> 0..1"""
    r = R(seed); x, y, X, Y = XY(w, h); v = np.zeros((h, w), np.float32); wob = nz(w, h, .5, seed + 9, 3) * .03
    for i in range(n): c = .5 + r.normal() * .5 * spread * .45; l = r.uniform(.25, .95) ** 1.2; b = wid * r.uniform(.4, 1.5) * (.7 + y * .8); t = (y - top) / l; v += np.exp(-((x + wob * y - c) / b) ** 2) * step(y, top * .4, top * 1.3) * np.clip(1 - t, 0, 1) ** .8 * r.uniform(.4, 1)
    return np.clip(v, 0, 1.3)

# ---------- walls
def rust_streak(w, h, seed=1, a=.85, color='#663a22', n=12, head=True):
    """rust running down from a bolt, bracket or pipe at the middle of the upper edge. head: the rusty spot itself"""
    x, y, X, Y = XY(w, h); v = rundown(w, h, seed, n, .07, .5, .045); g = nz(w, h, .3, seed + 1); f = nz(w, h, .05, seed + 2, 3); L = Lay(w, h); L.put('#a8764a', v * .62 * (.8 + .5 * g)); L.put(color, step(v + g * .25, .3, 1.2) * .75 * (.75 + .4 * f))
    if head: r = np.hypot((x - .5) * w, (y - .07) * h) / (min(w, h * .4) * .17); L.put('#7d4a2a', step(1.5 - r + g * .5, 0, .9) * .7); L.put('#432618', step(.85 - r + f * .5, 0, .5) * .9)
    return L.pic(a, rim(w, h, .05) if head else step(np.minimum(x, 1 - x), 0, .08) * step(1 - y, 0, .06))
def water_stain(w, h, seed=1, a=.6, color='#8a7a58', rings=4, open=False):
    """damp that came through and dried several times: tide marks inside one another. open: the stain goes on over the upper edge (under a ceiling or a sill), otherwise it fades there"""
    x, y, X, Y = XY(w, h); g = nz(w, h, .5, seed, 6); f = nz(w, h, .06, seed + 1, 3); q = 1.05 - np.sqrt(((x - .5) * 2.1) ** 2 + (np.clip(y - .25, 0, 1) * 1.45) ** 2) + g * .3; L = Lay(w, h); L.put(color, step(q, .1, .5) * .25 * (1 + .4 * f)); r = R(seed)
    for i in range(rings): c = .1 + i * r.uniform(.1, .17); u = q + nz(w, h, .3, seed + 3 + i) * .06 - c; L.put(two(color, '#5d4a2c', .5 + .4 * f), np.where(u > 0, np.exp(-u / .045), np.exp(-(u / .008) ** 2)) * r.uniform(.4, .8) * (.75 + .5 * g))
    L.put('#d9d5c8', step(nz(w, h, .12, seed + 8), .45, .9) * step(q, .2, .4) * .35); v = rundown(w, h, seed + 5, 6, .3, .9, .03); L.put(color, v * .3 * step(q, .0, .3)); return L.pic(a * 1.25, step(np.minimum(x, 1 - x), 0, .1) * step(1 - y, 0, .1) * (step(y, 0, .02) if open else step(y + g * .12, .06, .42)))
def moss(w, h, seed=1, a=.85, color='#2f3822', up=.75):
    """green-black growth from the foot of the wall, up: how high; turn it by 180 degrees for a leak at the top"""
    x, y, X, Y = XY(w, h); g = nz(w, h, .45, seed, 6); m = nz(w, h, .1, seed + 1, 4); f = nz(w, h, .022, seed + 2, 2); t = (y - (1 - up)) / up; q = t + g * .38 + m * .18 - (np.abs(x - .5) * 2) ** 4 * .7; L = Lay(w, h); L.put('#4d5138', step(q, .15, .9) * .5); L.put('#22251b', step(q + f * .15, .3, .95) * .85 * (.7 + .4 * m)); L.put(two(color, '#4d5a32', .4 + .7 * f), step(q + m * .35 + f * .2, .6, 1.1) * .8); L.put('#66703f', step(f + m * .6, .7, 1.2) * step(q, .55, .8) * .4)
    return L.pic(a, step(np.minimum(x, 1 - x), 0, .1) * step(y, 0, .1))
def soot(w, h, seed=1, a=.85, color='#15120f'):
    """smoke above a stove, a burner or a lamp: dark at the foot, fanning out upwards"""
    x, y, X, Y = XY(w, h); g = nz(w, h, .5, seed, 6); f = nz(w, h, .06, seed + 1, 3); t = 1 - y; b = .15 + t * .27; q = np.exp(-(((x - .5) + g * .09 * t) / b) ** 2 * 1.4) * np.clip(1.08 - t * 1.05 + g * .28 * t, 0, 1) ** 1.1 * step(y, 1.0, .88); L = Lay(w, h); L.put('#4a3a28', step(q, .02, .5) * .45); L.put(color, np.clip(q + f * .05 * q, 0, 1) ** 1.5 * .95); return L.pic(a, rim(w, h, .1))
def peel(w, h, seed=1, a=1, color='#8d877b', under='#c9c1ae', size=.55):
    """paint that came off in flakes down to the cement; under: older paint that shows at the edge; thin shadow under the upper edge, light on the lifted one"""
    x, y, X, Y = XY(w, h); g = nz(w, h, .5, seed, 5); m = nz(w, h, .13, seed + 1, 3); r = R(seed); n = 150; P = r.random((n, 2)) * [w, h]; best = np.full((h, w), 1e9, np.float32); idx = np.zeros((h, w), int); jx, jy = nz(w, h, .1, seed + 6, 4) * min(w, h) * .018, nz(w, h, .1, seed + 7, 4) * min(w, h) * .018
    for i, (px, py) in enumerate(P): d = np.hypot((np.arange(w)[None] + jx - px), (np.arange(h)[:, None] + jy - py)); k = d < best; best = np.where(k, d, best); idx = np.where(k, i, idx)
    c = 1 - np.hypot(P[:, 0] / w * 2 - 1, P[:, 1] / h * 2 - 1) + g[P[:, 1].astype(int), P[:, 0].astype(int)] * .55 + r.normal(size=n) * .08; c[np.minimum(np.minimum(P[:, 0], w - P[:, 0]) / w, np.minimum(P[:, 1], h - P[:, 1]) / h) < .1] = -9; q = soft((c[idx] > 1 - size * 1.25).astype(np.float32), max(.5, min(w, h) * .006)); q = q * (step(np.minimum(x, 1 - x), .0, .03) * step(np.minimum(y, 1 - y), .0, .03)); q = step(q + m * .12, .42, .58); s = max(1, round(min(w, h) * .005)); inn = step(soft(q, s * 3) + m * .3 + g * .25, .62, .74) * q; L = Lay(w, h); f = nz(w, h, .03, seed + 4, 3)
    out = np.clip(np.roll(q, -s, 0) - q, 0, 1); L.put('#f2efe6', out * .35); L.put('#2a2620', soft(np.roll(q, s, 0), s * .6) * (1 - q) * .2); L.put(under, q * .96); L.put(two(color, '#a59f92', .5 + .7 * f + .5 * g), inn); L.put('#5f594f', inn * step(f + m * .3, .2, 1) * .4); sh = np.clip(q - np.roll(q, s, 0), 0, 1) + .5 * np.clip(q - np.roll(q, s, 1), 0, 1); L.put('#2b261f', np.clip(sh, 0, 1) * .6); L.put('#4e483e', np.clip(inn - np.roll(inn, s, 0), 0, 1) * .5); return L.pic(a)
def wall_crack(w, h, seed=1, a=.9, color='#2e2a24', angle=None, wide=.008):
    """crack in plaster with dirt round it. angle: direction in degrees through the whole picture (90 = downwards); left out: a star from the middle"""
    c = crackmap(w, h, seed, 3 if angle is None else 1, wide, .06, angle); s = min(w, h); L = Lay(w, h); L.put('#6f675a', soft(c, s * .03) * 1.1); L.put('#e9e5da', np.roll(c, max(1, round(s * .005)), 0) * .35); L.put(color, c); return L.pic(a, rim(w, h, .06))
def tape_marks(w, h, seed=1, a=.9, n=5):
    """what is left of posters: strips of brown and clear tape, torn paper corners, glue"""
    r = R(seed); L = Lay(w, h); s = min(w, h); x, y, X, Y = XY(w, h); W, H = w / s, h / s; f = nz(w, h, .04, seed, 3); g = nz(w, h, .3, seed + 1)
    for i in range(n):
        cx, cy = r.uniform(.18, .82) * W, r.uniform(.18, .82) * H; t = r.choice([0, 1.57, .1, -.12, .8]) + r.normal() * .06; l, b = r.uniform(.14, .3), r.uniform(.035, .055); u, v = (X - cx) * math.cos(t) + (Y - cy) * math.sin(t), -(X - cx) * math.sin(t) + (Y - cy) * math.cos(t); kind = i % 3
        if kind == 1: e = nz(w, h, .09, seed + 20 + i, 4); m = step(l * .62 - np.maximum(np.abs(u), np.abs(v) * 1.2) + e * .09, 0, .012); L.put('#000000', np.roll(m, max(1, round(s * .006)), 0) * .2); L.put(two('#d8d0bb', '#b5a98d', .5 + .5 * g + .3 * f), m * .92); L.put('#9a8b6a', m * step(np.abs(np.sin(v * 160)), .9, .2) * step(np.abs(u), l * .5, l * .3) * .0)
        else: end = nz(w, h, .03, seed + 30 + i, 3) * .012; m = step(l + end - np.abs(u), 0, .006) * step(b - np.abs(v), 0, .004); L.put('#96713f' if kind == 0 else '#cfc7a8', m * (.72 if kind == 0 else .42) * (.85 + .25 * f)); L.put('#efe6c8', m * step(np.sin(u * 90 + g * 6), .75, 1) * .25); L.put('#4a3a22', m * step(np.abs(v), b * .8, b) * .3)
    return L.pic(a)
def missing_tiles(w, h, seed=1, a=1, tile=.048, wm=None, color='#8b857a'):
    """bed of mortar where tiles have fallen off. tile: size of a tile in metres, wm: width of the decal in metres (then the holes fit the grid; put the decal on the joints)"""
    n = max(2, round((wm or tile * 6) / tile)); q = w / n; m = max(1, round(h / q)); r = R(seed); g = np.hypot(np.linspace(-1, 1, n)[None], np.linspace(-1, 1, m)[:, None]) < .75 + r.normal(size=(m, n)) * .35; x, y = np.arange(w), np.arange(h); i, j = np.minimum((x / q).astype(int), n - 1), np.minimum((y / (h / m)).astype(int), m - 1); k = g[j][:, i].astype(np.float32); s = max(1, round(q * .06)); f = nz(w, h, .05, seed + 1, 4); u, v = (x % q)[None] / q, (y % (h / m))[:, None] / (h / m); L = Lay(w, h); L.put(two(color, '#a8a296', .5 + .6 * f), k); L.put('#5b564d', k * step(np.abs(np.sin(v * 3.14 * 5 + f)), .5, .1) * .3); L.put('#4f4a41', k * (1 - step(np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)), .02, .09)) * .5); L.put('#1f1c18', (np.clip(k - np.roll(k, s, 0), 0, 1) + .5 * np.clip(k - np.roll(k, s, 1), 0, 1)) * .65); return L.pic(a)

# ---------- ground
def floor_crack(w, h, seed=1, a=.9, color='#1d1b19', filler='#8f8c84', wide=.014, angle=0):
    """long crack along u, half of it filled with a band of mortar or tar that has cracked again"""
    c = crackmap(w, h, seed, 1, wide, .07, angle); s = min(w, h); g = nz(w, h, .5, seed + 1); f = nz(w, h, .04, seed + 2, 3); x, y, X, Y = XY(w, h); L = Lay(w, h)
    if filler: b = step(soft(np.asarray(Image.fromarray((c * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(2 * max(1, min(24, round(s * .018))) + 1)), np.float32) / 255, s * .02) + f * .12, .4, .6) * step(x + g * .1, .3, .36); L.put('#3a3733', soft(b, s * .012) * .5); L.put(two(filler, '#a9a59b' if filler != '#1a1a1a' else '#2b2b2b', .4 + .5 * f), b * .9); c = c * (1 - b * .55)
    L.put('#4a4640', soft(c, s * .025) * .8); L.put(color, c); return L.pic(a, rim(w, h, .05))
def oil_spot(w, h, seed=1, a=.9, color='#0e0d0d', shine=.35, drops=16):
    """engine oil: a dark middle that soaked in, a lighter hem, drops round it; shine: strength of the rainbow film"""
    r = R(seed); x, y, X, Y = XY(w, h); W, H = w / min(w, h), h / min(w, h); g = nz(w, h, .4, seed, 5); f = nz(w, h, .05, seed + 1, 3); q = np.full((h, w), -1., np.float32)
    for i in range(drops + 3): big = i < 3; an, rr = r.random() * 6.28, (r.uniform(0, .13) if big else r.uniform(.24, .44)); cx, cy = W / 2 + math.cos(an) * rr * W, H / 2 + math.sin(an) * rr * H; z = r.uniform(.14, .26) if big else .008 + .035 * r.random() ** 2; q = np.maximum(q, 1 - np.hypot(X - cx, Y - cy) / z + g * (.75 if big else .2))
    L = Lay(w, h); L.put('#3a332a', step(q, -.35, .2) * .4); L.put(color, step(q + f * .15, 0, .45) * .82)
    if shine: t = (q + g * .4) * 7; L.put(np.stack([np.sin(t + p) * .5 + .5 for p in (0, 2.1, 4.2)], -1) * np.array([70, 66, 92]) + 34, step(q, .12, .5) * step(nz(w, h, .3, seed + 5), 0, .7) * shine * step(np.hypot(X - W / 2, Y - H / 2), .3, .2))
    return L.pic(a, rim(w, h, .05))
def tyre_marks(w, h, seed=1, a=.95, color='#0f0e0e', n=2, tread=True):
    """black tyre marks along u, worn away in places"""
    r = R(seed); x, y, X, Y = XY(w, h); W = w / min(w, h); H = h / min(w, h); g = nz(w, h, .5, seed); f = nz(w, h, .035, seed + 1, 3); gr = np.asarray(Image.fromarray(((nz(max(2, w // 12), h, .02, seed + 2, 3) + 1) * 127).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 127 - 1; L = Lay(w, h)
    for i in range(n):
        c = (i + .5) / n * .72 + .14 + r.normal() * .02; b = min(.16, .3 / n) * r.uniform(.8, 1.1); bow = (x - .5) ** 2 * r.uniform(-.12, .12) * 2; v = (y - c - bow) / b; m = step(1 - np.abs(v), 0, .12) * (.55 + .45 * step(np.abs(v), .3, .85)); m = m * step(x, r.uniform(.0, .06), r.uniform(.15, .4)) * step(1 - x, r.uniform(0, .05), r.uniform(.1, .35))
        if tread: m = m * (1 - .75 * step(np.abs(np.abs(v) - .33), .07, .03)) * (1 - .35 * step(np.sin((X / b / H + np.abs(v) * .8) * 7), .55, .9))
        L.put(color, m * np.clip(.72 + .35 * g + .3 * f + .3 * gr, 0, 1))
    return L.pic(a, rim(w, h, .03))
def gum_spots(w, h, seed=1, a=.85, n=22, color='#26241f'):
    """trodden chewing gum: flat dark spots, a few still pale"""
    r = R(seed); x, y, X, Y = XY(w, h); W, H = w / min(w, h), h / min(w, h); L = Lay(w, h); g = nz(w, h, .12, seed)
    for i in range(n): z = r.uniform(.009, .021); cx, cy = r.uniform(.06, .94) * W, r.uniform(.06, .94) * H; e = r.uniform(.8, 1.25); q = 1 - np.hypot((X - cx) * e, (Y - cy) / e) / z + g * .4; m = step(q, 0, .35); L.put('#100f0d', step(q, -.4, .2) * .3); L.put('#a39b90' if r.random() < .15 else two(color, '#3d3a34', .5 + g), m * r.uniform(.6, .95))
    return L.pic(a)
def paint_line(w, h, seed=1, a=.9, color='#cfcbbd', wear=.62, along=True):
    """road or floor marking over the whole picture (a stripe), worn off by wheels and feet, with small cracks. along: grain along u"""
    x, y, X, Y = XY(w, h); s = min(w, h); g = nz(w, h, 1.4, seed, 6); m = nz(w, h, .3, seed + 1, 4); f = nz(w, h, .06, seed + 2, 3); e = np.minimum(np.minimum(X, w / s - X), np.minimum(Y, h / s - Y)); k = np.clip(noise(w, h, max(2.2, s * .5), seed + 5, 6) * 1.4 - .2, 0, 1); q = .62 - wear * .95 + k * .75 + f * .3 + m * .12 + g * .12 - np.exp(-e / .05) * wear * .3; c = crackmap(w, h, seed + 4, 2, .01, .1); L = Lay(w, h); L.put(two(color, '#6c675c', .16 + .22 * m + .14 * f), step(q, .12, .3) * (1 - c * .8)); L.put('#3a362f', step(q, .1, .3) * step(nz(w, h, .8, seed + 6), .1, .9) * .3); return L.pic(a, step(e + f * .012, .012, .04))
def iron(w, h, holes, seed, tilt=None):
    """cast iron seen from above: holes 0..1 are deep, tilt: raised pattern 0..1"""
    s = min(w, h); g = nz(w, h, .4, seed); f = nz(w, h, .03, seed + 1, 3); t = tilt if tilt is not None else 1 - holes; k = max(1, round(s * .006)); c = two('#3b3835', '#5a534b', .5 + .4 * g + .3 * f); c = c + (two('#6f6a62', '#8a8379', .5 + f) - c) * (step(soft(t, s * .004), .5, 1) * .55)[..., None]; c = c + (np.array(rgb('#6b4128'), np.float32) - c) * (step(g + f * .5, .25, 1) * .55 * (1 - .5 * t))[..., None]; lo = np.clip(t - np.roll(t, k, 0), 0, 1); sh = np.clip(np.roll(t, k, 0) - t, 0, 1); c = c * (1 + .3 * lo - .45 * sh)[..., None]; return c * (1 - holes * .93)[..., None]
def drain(w, h, seed=1, a=1, bars=None, frame=.07):
    """cast-iron grate in its frame, slots across u"""
    s = min(w, h); W, H = w / s, h / s; n = bars or max(3, round(W / .15)); f = nz(w, h, .05, seed, 3)
    slot = draw(w, h, lambda d, q: [d.rounded_rectangle(((frame + (i + .22) * (W - 2 * frame) / n) * q, (frame * 1.7 + j * (H - frame * 2.6) / k) * q, (frame + (i + .78) * (W - 2 * frame) / n) * q, (frame * 1.7 + (j + 1) * (H - frame * 2.6) / k - frame * .8) * q), .03 * q, fill=255) for k in [max(1, round(H / .6))] for j in range(k) for i in range(n)]); x, y, X, Y = XY(w, h); e = np.minimum(np.minimum(X, W - X), np.minimum(Y, H - Y)); gap = np.exp(-((e - frame * .55) / .008) ** 2); c = iron(w, h, np.clip(slot + gap * .85, 0, 1), seed); dirt = step(nz(w, h, .25, seed + 3), .1, .8) * (1 - slot); L = Lay(w, h); L.put(c, step(e + f * .004, .004, .012)); L.put('#3b3226', dirt * .4 * step(e, .01, .03)); L.put('#8d8064', slot * step(nz(w, h, .16, seed + 7, 3), .55, .75) * .35); return L.pic(a)
def manhole(w, h, seed=1, a=1, rings=3):
    """round cover with an invented pattern (rings of studs round a star), dirt in the joint"""
    s = min(w, h); W, H = w / s, h / s; f = nz(w, h, .05, seed, 3); x, y, X, Y = XY(w, h); r = np.hypot(X - W / 2, Y - H / 2); an = np.arctan2(Y - H / 2, X - W / 2)
    def go(d, q):
        c = np.array([W / 2, H / 2])
        for i in range(rings):
            R0 = .37 - i * .075; n = 28 - i * 6
            for j in range(n): t = (j + i % 2 * .5) / n * 6.2832; p = c + np.array([math.cos(t), math.sin(t)]) * R0; u = np.array([math.cos(t), math.sin(t)]) * .024; v = np.array([-u[1], u[0]]) * (.75 if i % 2 else 1.1); d.polygon([tuple((p + u * z[0] + v * z[1]) * q) for z in ((-1, -1), (1, -1), (1, 1), (-1, 1))], fill=255)
        for j in range(6): t = j / 6 * 6.2832; d.polygon([tuple((c + np.array([math.cos(t + b), math.sin(t + b)]) * l) * q) for l, b in ((.02, 0), (.085, -.3), (.15, 0), (.085, .3))], fill=255)
    pat = draw(w, h, go); pat = np.maximum(pat, step(.012 - np.abs(r - .425), 0, .005)); keys = sum(step(.02 - np.hypot(X - W / 2 - o * .32 * 1.06, (Y - H / 2) * .8), 0, .006) for o in (-1, 1)); gap = step(.007 - np.abs(r - .452), 0, .004); c = iron(w, h, np.clip(gap + keys * .9, 0, 1), seed, pat); L = Lay(w, h); L.put('#1b1916', step(.499 - r + f * .006, 0, .02) * .75); L.put(c, step(.488 - r + f * .002, 0, .006)); g = step(nz(w, h, .3, seed + 3), .05, .8); L.put('#4b4132', g * (1 - pat) * step(.485 - r, 0, .01) * .45); return L.pic(a)
def patch(w, h, seed=1, a=.95, color='#2e2e2f', tar='#121212', grain='#63615d'):
    """repaired rectangle in asphalt (or concrete: color='#9a978f', tar='#5d5a53', grain='#b5b1a7'), not quite straight, tar run over the edge"""
    s = min(w, h); W, H = w / s, h / s; x, y, X, Y = XY(w, h); g = nz(w, h, .5, seed, 5); m = nz(w, h, .1, seed + 1, 4); f = np.random.default_rng(seed + 2).random((h, w)).astype(np.float32); f = np.clip((soft(f, max(.6, s * .0022)) - .5) / max(.04, soft(f, max(.6, s * .0022)).std()) * .16 + .5, 0, 1); r = R(seed); k = r.normal(size=4) * .012; e = np.minimum(np.minimum(X + k[0] * Y, W - X + k[1] * Y), np.minimum(Y + k[2] * X, H - Y + k[3] * X)) - .055 + g * .008 + m * .009 + nz(w, h, .03, seed + 6, 3) * .004; L = Lay(w, h); inn = step(e, -.004, .008); L.put(two(color, '#4c4a47' if sum(rgb(color)[:3]) < 250 else '#7f7b72', .3 + .45 * g + .25 * m), inn * .95); L.put(grain, inn * step(f, .6, .8) * .5); L.put('#0b0b0b' if sum(rgb(color)[:3]) < 250 else '#6a665d', inn * step(f, .36, .22) * .5); b = .016 + .016 * nz(w, h, .16, seed + 5, 5); L.put(tar, step(b - np.abs(e - .002), 0, .012) * (.88 + .1 * m)); L.put('#6d6a64', step(.004 - np.abs(e - .006 + m * .004), 0, .004) * .25); c = crackmap(w, h, seed + 3, 2, .009, .06); L.put('#0d0d0d', c * inn * .7); return L.pic(a)
def footprints_wet(w, h, seed=1, a=.75, color='#0c0d0f', n=5):
    """wet shoe prints walking along u, drying up"""
    r = R(seed); W, H = w / min(w, h), h / min(w, h); x, y, X, Y = XY(w, h); g = nz(w, h, .2, seed); f = nz(w, h, .035, seed + 1, 3); L = Lay(w, h); l = min(.42, W / n * .62) # length of a shoe
    for i in range(n):
        cx = (i + .5) / n * (W - l * 1.2) + l * .6; cy = H / 2 + (.13 if i % 2 else -.13) * min(1, l / .3) + r.normal() * .012; t = (.12 if i % 2 else -.12) + r.normal() * .05; u, v = ((X - cx) * math.cos(t) + (Y - cy) * math.sin(t)) / l, (-(X - cx) * math.sin(t) + (Y - cy) * math.cos(t)) / l * (1 if i % 2 else -1); half = .125 + .055 * np.exp(-((u - .22) / .2) ** 2) - .03 * np.exp(-((u + .12) / .12) ** 2); q = np.minimum(half - np.abs(v - .02 * np.sin(u * 5)), .5 - np.abs(u) - np.abs(v) ** 2 * 1.3); m = step(q, 0, .02); bars = 1 - .7 * step(np.abs(((u * 13) % 1) - .5), .32, .42) * step(q, .02, .035); arch = 1 - .85 * step(.075 - np.abs(u + .14), 0, .03); k = 1 - .6 * i / n; L.put(color, m * bars * arch * k * np.clip(.8 + .5 * g + .3 * f, 0, 1)); L.put(color, step(q + g * .05, -.05, .05) * .22 * k)
    return L.pic(a, rim(w, h, .02))
def puddle_edge(w, h, seed=1, a=.75, color='#5a5144', wet=.35):
    """what a puddle leaves: a dirt ring with a lighter hem and older rings inside; wet: how dark the middle still is"""
    x, y, X, Y = XY(w, h); g = nz(w, h, .55, seed, 5); m = nz(w, h, .12, seed + 1, 4); f = nz(w, h, .03, seed + 2, 3); q = 1 - np.hypot(x * 2 - 1, y * 2 - 1) + g * .32 + m * .05 - .12; L = Lay(w, h); L.put('#17150f', step(q, .02, .3) * wet)
    for c, b, k in ((.05, .05, 1), (.2, .035, .5), (.36, .03, .35)): u = q - c + m * .02; L.put(two(color, '#2f2a22', .5 + .5 * m), np.where(u > 0, np.exp(-u / b), np.exp(-(u / .012) ** 2)) * k * np.clip(.75 + .4 * f + .3 * m, 0, 1)); L.put('#a39a88', np.exp(-((u + .02) / .012) ** 2) * k * .25)
    L.put(color, step(f + m * .5, .6, 1) * step(q, .05, .2) * .5); return L.pic(a, rim(w, h, .06))
ALL = 'rust_streak water_stain moss soot peel wall_crack tape_marks missing_tiles floor_crack oil_spot tyre_marks gum_spots paint_line drain manhole patch footprints_wet puddle_edge'.split()
