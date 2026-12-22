"""Shared texture sets of the arenas: python tools/blender/env/tiles.py [name ...] -> blender_src/env/tiles/<name>_{color,normal,orm}.png, 1024 px, seamless. System Python with numpy, scipy, Pillow.
Every surface is a function that works at 2048 px and calls out(): colour 0..255 (sRGB), height in millimetres, roughness, bare metal. All noise is made in the frequency domain or on a torus, so nothing has a seam. Lowest frequencies are kept weak: large tone differences come from `paint` in kit.py, a blotch in here would show as a pattern.
color: no light in it, only dirt and depth. normal: OpenGL (green up). orm: R occlusion, G roughness, B bare metal."""
import sys, os, time, numpy as np, scipy.fft as F
from scipy.special import ndtr
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates, distance_transform_edt
from PIL import Image, ImageDraw
OUT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'blender_src', 'env', 'tiles')); N = 2048; T = 2 * np.pi; f4 = np.float32
FX, FY = (np.fft.rfftfreq(N) * N).astype(f4)[None], (np.fft.fftfreq(N) * N).astype(f4)[:, None]; X, Y = np.arange(N, dtype=f4)[None] + .5, np.arange(N, dtype=f4)[:, None] + .5
rng = np.random.default_rng

# ---------- fields, all N x N and seamless
def step(a, lo, hi): t = np.clip((a - lo) / (hi - lo), 0, 1); return t * t * (3 - 2 * t)
def Z(seed, lo, hi=700, s=1.0, ax=1, ay=1):
    """noise with mean 0 and deviation 1, spots between N / lo and N / hi pixels; s: 1 equally strong at all sizes, 1.6 smooth, .5 grainy; ax, ay: stretched that many times along x, y"""
    f = np.hypot(FX * ax, FY * ay) + 1e-6; a = irfft(F.rfft2(rng(seed).standard_normal((N, N), f4), workers=4) * (f ** -s * (1 - np.exp(-(f / lo) ** 4)) * np.exp(-(f / hi) ** 2))); a -= a.mean(); return a / a.std()
def irfft(a): return F.irfft2(a, (N, N), workers=4).astype(f4)
def U(*a, **k): """the same, spread evenly over 0..1"""; return ndtr(Z(*a, **k)).astype(f4)
def G(a, sx, sy=None): """blur"""; sy = sx if sy is None else sy; return irfft(F.rfft2(a.astype(f4), workers=4) * np.exp(-2 * np.pi ** 2 * ((FX * sx / N) ** 2 + (FY * sy / N) ** 2)))
def run(m, L, w=2):
    """what the mask m sheds, running down L pixels"""
    d = np.arange(N, dtype=f4)[:, None]; x = np.minimum(X - .5, N - X + .5); s = w * (1 + d / L * .7); k = np.exp(-d / L) * np.exp(-(x / s) ** 2) / s; return irfft(F.rfft2(m.astype(f4), workers=4) * F.rfft2(k.astype(f4), workers=4))
def drips(seed, n, L, w=2.5, where=1):
    """thin runs that start at n places and fade downwards, long and short ones -> 0..1"""
    r = rng(seed); m = np.zeros((3, N, N), f4); np.add.at(m, (r.integers(0, 3, n), r.integers(0, N, n), r.integers(0, N, n)), (r.random(n) ** 4 + .04).astype(f4)); m = m * where; a = run(m[0], L * .3, w * 2.2) * 1.6 + run(m[1], L, w) * 1.3 + run(m[2], L * .6, w * 5) * 2.2; a = warp(a, Z(seed + 1, 6, 60, 1.4, 1, 1) * 2.4, 0); return np.clip(a / np.percentile(a, 99.7), 0, 1) ** .85 * np.clip(.15 + 1.15 * U(seed + 2, 16, 500, .75, 1, 7), 0, 1)
def dirt(seed, lo, amount=.5, grain=.6):
    """soft deposit: thicker in some places, grainy, without an outline -> 0..1"""
    m = np.clip((Z(seed, lo, 500, 1.02) - 1.3 + amount * 2.6) / 3.2, 0, 1) ** 1.25; return m * (1 - grain + grain * 1.5 * U(seed + 77, 40, 900, .45))
def warp(a, dx, dy): return map_coordinates(a, np.broadcast_arrays(Y - .5 + dy, X - .5 + dx), order=1, mode='grid-wrap').astype(f4)
def vor(seed, n, jit=.9, dx=0, dy=0, ax=1, even=0):
    """about n cells: distance to the middle, distance to the border (px), number, random value of the cell. ax > 1: longer along x; even: rounds that make the cells rounder"""
    r = rng(seed); my = max(2, round((n * ax) ** .5)); mx = max(2, round(n / my)); j, i = np.divmod(np.arange(mx * my), mx); kx = my / mx; P = np.stack([((i + .5 + jit * (r.random(mx * my) - .5)) / mx * N) / kx, (j + .5 + jit * (r.random(mx * my) - .5)) / my * N], 1); B = np.array([N / kx, N]); P %= B
    for _ in range(even): y, x = np.mgrid[0:N:4, 0:N:4]; g = np.stack([x.ravel() / kx, y.ravel()], 1).astype(float); k = cKDTree(P, boxsize=B).query(g, 1, workers=6)[1]; v = g - P[k]; v -= B * np.round(v / B); c = np.maximum(np.bincount(k, minlength=len(P)), 1)[:, None]; P = (P + np.stack([np.bincount(k, v[:, a], len(P)) for a in (0, 1)], 1) / c) % B % B
    q = np.stack(np.broadcast_arrays(((X + dx) / kx) % B[0], (Y + dy) % N), -1).reshape(-1, 2).astype(np.float64) % B; d, k = cKDTree(P, boxsize=B).query(q, 2, workers=6); h = lambda v: v - B * np.round(v / B); a, b = h(P[k[:, 0]] - q), h(P[k[:, 1]] - q); c = b - a; e = ((a + b) / 2 * c).sum(1) / np.maximum(np.hypot(*c.T), 1e-6)
    s = lambda v: v.reshape(N, N); return s(d[:, 0]).astype(f4), s(e).astype(f4), s(k[:, 0]), r.random(mx * my).astype(f4)
def strokes(L):
    """polylines [(points, width, value)] drawn round the edges -> 0..1"""
    im = Image.new('L', (N, N)); d = ImageDraw.Draw(im)
    for p, w, v in L:
        p = np.asarray(p, float); lo, hi = p.min(0) - w, p.max(0) + w
        for ox in range(-int(hi[0] // N), -int(lo[0] // N) + 1):
            for oy in range(-int(hi[1] // N), -int(lo[1] // N) + 1): d.line([(x + ox * N, y + oy * N) for x, y in p], fill=int(255 * min(1, v)), width=max(1, round(w)), joint='curve' if w > 3 else None)
    return np.asarray(im, f4) / 255
def cracks(seed, n, length, w=2, turn=.5, branch=.03, ang=None, at=None):
    """wandering cracks with branches, getting thinner to the end"""
    r = rng(seed); L = []; todo = [((r.random(2) if at is None else np.array(at[i % len(at)])) * N, r.random() * T if ang is None else ang + r.normal() * .3, length * r.uniform(.5, 1.3), w) for i in range(n)]
    while todo:
        p, a, l, k = todo.pop(); b = a; m = max(3, int(l / 9)); q = [p]
        for i in range(m):
            b += r.normal() * turn - (b - a) * .3; p = p + np.array([np.cos(b), np.sin(b)]) * 9; q.append(p)
            if r.random() < branch and l > 60: todo.append((p, a + r.choice([-1, 1]) * r.uniform(.5, 1.2), l * r.uniform(.2, .5), k * .6))
            if len(q) > 4 or i == m - 1: t = 1 - i / m; L.append((q, max(1, k * t ** .6), min(1, .35 + k * t * .4))); q = [p]
    return strokes(L)
def scratches(seed, n, lo, hi, w=1, ang=None, spread=.4, bend=.3, v=(.2, 1)):
    r = rng(seed); L = []
    for _ in range(n):
        p = r.random(2) * N; a = r.random() * T if ang is None else ang + r.normal() * spread; l = lo * (hi / lo) ** r.random(); b = r.normal() * bend; q = [p]
        for i in range(8): a += b / 8; q.append(q[-1] + np.array([np.cos(a), np.sin(a)]) * l / 8)
        k = r.uniform(*v) ** 1.5; L += [(q[2:7], w * r.uniform(.7, 1.6), k), (q, w * .7, k * .5)]
    return strokes(sorted(L, key=lambda s: s[2]))
def dots(seed, n, lo, hi, v=(1, 1), p=2.5, where=None):
    """round spots, small ones more often; where: field 0..1, how likely a spot is there -> 0..1"""
    r = rng(seed); im = Image.new('L', (N, N)); d = ImageDraw.Draw(im)
    for _ in range(n):
        x, y = r.random(2) * N
        if where is not None and r.random() > where[int(y), int(x)]: continue
        s = lo + (hi - lo) * r.random() ** p; e = r.uniform(.7, 1.3); c = int(255 * r.uniform(*v))
        for ox in (-N, 0, N):
            for oy in (-N, 0, N):
                if -s * 2 < x + ox < N + s * 2 and -s * 2 < y + oy < N + s * 2: d.ellipse((x + ox - s * e, y + oy - s / e, x + ox + s * e, y + oy + s / e), fill=c)
    return np.asarray(im, f4) / 255
def grid(nx, ny, gap, rnd=3, off=0, dx=0, dy=0):
    """tiles or bricks in rows (off: shift of every second row): distance to the edge inside (px, < 0 in the joint), place in the tile -1..1, number"""
    w, h = N / nx, N / ny; y = Y + dy; j = np.floor(y / h).astype(int); x = X + dx + (j % 2) * off * w; i = np.floor(x / w).astype(int); u, v = x - (i + .5) * w, y - (j + .5) * h; a, b = np.abs(u) - (w - gap) / 2 + rnd, np.abs(v) - (h - gap) / 2 + rnd
    return (rnd - np.hypot(np.maximum(a, 0), np.maximum(b, 0)) - np.minimum(np.maximum(a, b), 0)).astype(f4), (u / w * 2).astype(f4), (v / h * 2).astype(f4), (j % ny) * nx + i % nx
def dist(m):
    """pixels to the nearest point outside the mask"""
    p = 256; return distance_transform_edt(np.pad(m, p, 'wrap'))[p:-p, p:-p].astype(f4)

# ---------- colour
def hexa(c): return np.array([int(c.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)], f4) if isinstance(c, str) else np.asarray(c, f4)
def ramp(t, *c): c = np.array([hexa(k) for k in c]); s = np.linspace(0, 1, len(c)); return np.stack([np.interp(t, s, c[:, i]) for i in range(3)], -1).astype(f4)
def mix(a, c, m): return a + (hexa(c) - a) * np.clip(m, 0, 1)[..., None]
def mul(a, k): return a * (k[..., None] if np.ndim(k) == 2 else k)
def out(name, size, col, h, rough, metal=0, k=1.0, ao=1.0, occ=None):
    """writes the set. size: metres of one repeat; h: millimetres; k: exaggeration of the relief; ao: strength of the occlusion in the hollows"""
    half = lambda a: np.broadcast_to(a, (N, N) + np.shape(a)[2:]).reshape(N // 2, 2, N // 2, 2, -1).mean((1, 3)).squeeze(); px = size * 1000 / (N // 2); H = half(h); gx, gy = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / (2 * px) * k, (np.roll(H, -1, 0) - np.roll(H, 1, 0)) / (2 * px) * k; n = np.stack([-gx, gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    o = sum(np.clip(half(G(h, s * 2)) - H, 0, None) / (s * px) * q for s, q in ((2, 1.1), (6, 1.4), (18, 1.6))) * ao; o = np.exp(-o); o = o * half(occ) if occ is not None else o
    save = lambda s, a: Image.fromarray(np.clip(a + rng(5).uniform(-.5, .5, a.shape[:2])[..., None], 0, 255).round().astype(np.uint8)).save(os.path.join(OUT, f'{name}_{s}.png'))
    c = half(col); save('color', c); save('normal', n * 127.5 + 127.5); save('orm', np.stack([o, half(np.clip(rough, .04, 1)), half(np.clip(metal, 0, 1))], -1) * 255); print(f'{name}: colour {c.mean((0, 1)).round()}, slope {np.hypot(gx, gy).mean():.2f}, rough {np.mean(rough):.2f}', flush=True)

# ---------- surfaces
def asphalt():
    d, e, i, r = vor(1, 56000, 1, even=1); q = rng(2).random(len(r)); worn = step(warp(Z(3, 3, 60, 1.1), Z(4, 5) * 14, Z(5, 5) * 14), -1.3, 1.5); hole = q[i] < .015 + .05 * step(Z(6, 6, 60), .3, 2); stone = step(e, .2, 1.8) * (1 - hole); fine = Z(7, 90, 900, .4)
    show = stone * (.42 + .5 * worn) * step(r[i], .05, .55); col = mix(ramp(np.clip(.5 + .17 * Z(8, 4, 200, .9), 0, 1), '#3b3b3a', '#474746', '#545352'), '#5f5d59', dirt(16, 3, .5) * .4); col += (ramp(r[i] ** 1.6, '#4b4a48', '#6b6965', '#85837e', '#989690') - col) * show[..., None]; col = mul(col, 1 + .06 * fine)
    col = mix(col, '#1f1e1d', hole * .75); dust = step(Z(9, 4, 90, 1), .5, 2.2) * (1 - show * .6); col = mix(col, '#7d7a73', dust * .2); oil = dirt(10, 5, .3, .3); col = mul(col, 1 - .34 * oil)
    c = cracks(11, 7, 420, 3.2, .55, .05); near = G(c, 9); col = mix(col, '#191817', c * .85); col = mul(col, 1 - near * .5); bits = dots(12, 260, 1.5, 4, (.4, 1)); col = mix(col, '#b5b0a4', bits * .4)
    h = np.sqrt(np.clip(e / 4.5, 0, 1)) * (.9 + .8 * r[i]) * (1 - hole) * (.55 + .45 * worn) - hole * 1.6 - c * 3 + Z(13, 3, 30, 1.3) * .8 + bits * .8; out('asphalt', 2.5, col, h, .9 - .16 * show * worn - .22 * oil + .05 * fine + .06 * dust, k=.75, ao=.8)
def arcs(seed, n, R, band, length, fine):
    """strokes of a trowel: fans of fine curved lines -> value of the lines, how much they cover"""
    r = rng(seed); a = np.zeros((N, N), f4); c = np.zeros((N, N), f4)
    for _ in range(n):
        p = r.random(2) * N; R0 = R * r.uniform(.7, 1.6); t = r.random() * T; ln = length * r.uniform(.6, 1.3); b = band * r.uniform(.6, 1.2); s = int(max(ln, b) * .75); y, x = np.mgrid[-s:s, -s:s].astype(f4); cx, cy = np.cos(t) * R0, np.sin(t) * R0; q = np.hypot(x - cx, y - cy) - R0; w = np.arctan2(-(x * -np.sin(t) + y * np.cos(t)), R0 - (x * np.cos(t) + y * np.sin(t))) * R0; g = np.convolve(r.standard_normal(int(b * 2) + 40), np.hanning(fine + 2), 'same'); g /= g.std(); m = step(1 - np.abs(q) / (b / 2), 0, .25) * step(1 - np.abs(w) / (ln / 2), 0, .5); v = np.interp(q, np.arange(len(g)) - len(g) / 2, g); ix = np.ix_((np.arange(-s, s) + int(p[1])) % N, (np.arange(-s, s) + int(p[0])) % N); a[ix] = a[ix] * (1 - m) + (v * .7 + r.normal() * .9) * m; c[ix] = np.maximum(c[ix], m)
    return a, c
def concrete():
    wx, wy = Z(1, 8, 60, 1.3) * 9, Z(2, 8, 60, 1.3) * 9; cloud = Z(3, 3, 200, 1.15); t, m = arcs(4, 260, 900, 230, 760, 5); fine = Z(5, 60, 800, .6); col = ramp(np.clip(.5 + .09 * cloud + .08 * t + .045 * fine, 0, 1), '#605e5a', '#7b7874', '#8e8b86', '#a19e98', '#afaca6')
    burn = dirt(6, 4, .55, .3); col = mix(col, '#66635e', burn * .4); d, e, i, r = vor(7, 1500, .95, Z(8, 20, 200, 1) * 7, Z(9, 20, 200, 1) * 7); craze = (1 - step(e, .4, 1.6)) * step(Z(10, 3, 30, 1), .5, 1.4); col = mix(col, '#4e4a44', craze * .5)
    q = warp(Z(11, 5, 50, 1.3), fine * 1.5, fine * 1.5); st = step(q, 1.2, 1.5); rim = np.exp(-((q - 1.28) / .07) ** 2); col = mix(col, '#5a5247', st * .16 + rim * .16); col = mix(col, '#575249', dirt(20, 3, .6) * .28); pin = dots(12, 1500, 1, 4.5, (.6, 1), 3); col = mix(col, '#45413b', pin * .8); sc = scratches(13, 240, 60, 500, 1.2, bend=.5); col = mix(col, '#b9b4aa', sc * .35); rub = G(scratches(14, 26, 150, 500, 7, bend=.9, v=(.3, .9)), 2); col = mix(col, '#3b3935', rub * .4 * U(15, 40, 400, .5)); c = cracks(16, 3, 520, 3, .5, .04); col = mix(col, '#37342f', c * .8); sp = dots(17, 90, 1.5, 6, (.5, 1), 3); col = mix(col, '#c9c5bb', sp * .6)
    h = Z(18, 3, 40, 1.4) * .9 + t * .09 + fine * .05 - pin * 1.6 - craze * .25 - c * 2.2 - sc * .12 + sp * .2; out('concrete', 3, col, h, .72 - .24 * burn - .05 * t - .07 * cloud + .05 * fine + .1 * craze - .12 * st + .1 * sc, k=1.5)
def castwall():
    px = 3600 / N; e, u, v, i = grid(2, 4, 4 / px, 1, dx=Z(1, 3, 40, 1.4) * .8, dy=Z(2, 3, 40, 1.4) * .8); r = rng(3).random((8, 4)).astype(f4); fine = Z(4, 60, 800, .5); cloud = Z(7, 3, 200, 1.2); grain = Z(8, 60, 900, .7, 14, 1)
    col = ramp(np.clip(.62 + .13 * cloud + (r[i, 0] - .5) * .2 + .05 * grain + .045 * fine, 0, 1), '#aaa69e', '#c6c2ba', '#dbd8d1', '#e8e6e0'); joint = 1 - step(e, -1.2, 2.2); near = np.exp(-np.clip(e, 0, None) / 9) * step(Z(9, 6, 90, .9), -.6, 1.2); bleed = np.exp(-np.clip(e, 0, None) / 34) * step(Z(10, 5, 60, 1), .1, 1.6); col = mix(col, '#8b867c', near * .55 + bleed * .35)
    hx, hy = np.abs(np.abs(u) * 900 - np.where(np.abs(u) < .333, 0, 600)) / px, np.abs(np.abs(v) * 450 - 225) / px; o = np.hypot(hx, hy); hole = 1 - step(o, 12.5 / px, 15.5 / px); ring = np.exp(-((o - 17 / px) / 2.6) ** 2); src = hole * (r[i, 1] > .3); s1 = run(src, 260, 4); s1 = s1 / s1.max() * U(11, 40, 500, .7, 1, 14); wash = drips(12, 2600, 300, 3, np.where(np.abs(e) < 6, 1, .02)) + .6 * dirt(13, 4, .5)
    col = mix(col, '#8f8878', s1 * .5); col = mix(col, '#a29d92', wash * .5); bug = np.maximum(dots(14, 2600, 1.2, 5, (.6, 1), 3.5, step(-v, -.9, .9) * U(15, 5, 40, 1)), 0); hon = step(Z(16, 5, 60, 1), 1.0, 1.8) * np.exp(-np.clip(e, 0, None) / 40); _, he, hi, hr = vor(17, 26000, .95); pit = hon * step(hr[hi], .35, .6); col = mix(col, ramp(hr[hi], '#7d786e', '#b3aea3'), hon * .6); col = mix(col, '#5f5b53', bug * .75); col = mix(col, '#6c675e', joint * .8); col = mix(col, '#4a4640', hole * (.55 + .4 * step(np.hypot(hx, hy - 3), 12 / px, 2 / px))); col = mix(col, '#efede8', ring * .3)
    patch = step(Z(18, 4, 24, 1.5), 1.45, 1.6); col = mix(col, '#c9c6be', patch * .5); c = cracks(19, 3, 420, 2, .5, .03); col = mix(col, '#6e6960', c * .7)
    h = (r[i, 2] - .5) * 2.4 + Z(20, 3, 30, 1.4) * .8 + grain * .06 + fine * .05 - joint * 3 + near * .5 - hole * 9 - bug * 1.8 - pit * 2.2 + patch * .3 - c * 1.2; out('castwall', 3.6, col, h, .74 + .08 * cloud - (r[i, 3] - .5) * .2 + .05 * fine + .12 * hon - .06 * wash, k=1.3)
def flakes(seed, n, amount, field, wob=5):
    """paint that has come off: whole splinters between cracks where the field is high -> mask, distance inwards (px)"""
    d, e, i, r = vor(seed, n, .95, Z(seed + 1, 30, 300, 1) * wob, Z(seed + 2, 30, 300, 1) * wob); c = np.bincount(i.ravel(), field.ravel(), len(r)) / np.maximum(np.bincount(i.ravel(), minlength=len(r)), 1); m = (c + (r - .5) * .7)[i] > amount; return m, dist(m), np.where(m, 0, 1 - step(e, .3, 1.5)) * step(field, amount - 1.1, amount)
def plaster():
    fine = Z(1, 70, 700, .5); wx, wy = Z(2, 8, 60, 1.3) * 9, Z(3, 8, 60, 1.3) * 9; cloud = Z(4, 3, 200, 1.2); col = ramp(np.clip(.66 + .13 * cloud + .035 * fine, 0, 1), '#bdb8ae', '#d6d2c9', '#e4e1da', '#edebe5')
    q = warp(Z(5, 4, 60, 1.4), wx + fine, wy + fine) - .25 * U(24, 5, 60, 1); tide = np.exp(-np.clip(q - 1.25, 0, None) / .1) * step(q, 1.2, 1.27); col = mix(col, '#c9bb9e', step(q, 1.2, 1.9) * .16 + tide * .3); wash = drips(6, 700, 240, 3); col = mix(col, '#a09a8e', wash * .42); col = mix(col, '#a9a294', dirt(7, 4, .6) * .45)
    f = Z(8, 4, 70, 1.2); m, di, net = flakes(9, 6500, 2.25, f); m2 = (di > 7) & (Z(12, 14, 160, .8) > -.2); _, e, i, r = vor(13, 26, .9, Z(14, 6, 300, 1.1) * 46, Z(15, 6, 300, 1.1) * 46); hair = (1 - step(e, .4, 1.7)) * step(Z(16, 4, 40, 1), -.1, .9) ; c = np.maximum(cracks(17, 9, 460, 2.2, .5, .05), hair * .8); halo = G(c, 5); col = mix(col, '#a29b8e', halo * .5); col = mix(col, '#6f685d', np.maximum(c, net * .6) * .8)
    edge = m & (di < 2); cem = ramp(np.clip(.5 + .2 * Z(18, 30, 700, .6), 0, 1), '#7d786f', '#928d83', '#a5a095'); col = np.where(m[..., None], mix(ramp(U(19, 40, 500, .6), '#aba598', '#c2bcae'), '#8f8a80', .3 * step(di, 4, 10)), col); col = np.where(m2[..., None], cem, col); col = mix(col, '#77726a', edge * .4); lift = np.exp(-dist(~m) / 5) * ~m; sp = dots(20, 420, 1, 4, (.3, 1), 3); col = mix(col, '#857e71', sp * .5)
    h = Z(21, 3, 26, 1.4) * 1.3 + fine * .09 + Z(22, 120, 420, .3) * .07 * ~m - step(di, 0, 3) * .7 - step(dist(m2), 0, 4) * 1.1 + lift * .5 - c * .9 - net * .4 + m2 * Z(23, 60, 700, .5) * .18; out('plaster', 3, col, h, np.where(m2, .92, .62 + .07 * cloud + .04 * fine + .1 * wash) + .1 * step(q, .9, 1.3), k=1.5)
def tilework(name, size, n, gap, col, tone, joints, broken, tilt, seed, rgh=.16, dirtk=1.0):
    """glazed tiles: every one lies a little differently, glaze runs round at the edges, joints take the dirt"""
    px = size * 1000 / N; j = Z(seed, 8, 200, 1) * .5; r = rng(seed + 1).random((n * n, 8)).astype(f4); e, u, v, i = grid(n, n, gap / px, 2.2 / px, dx=j, dy=np.roll(j, 99, 0)); fine = Z(seed + 2, 60, 800, .5); body = step(e, -.6, 1.6); g = Z(seed + 3, 3, 60, 1.1)
    c = ramp(np.clip(r[i, 0] * tone + (1 - tone) * .55 + .035 * fine + .05 * g, 0, 1), *col); odd = r[i, 1] < .035; c = np.where(odd[..., None], c * hexa(np.array([.985, .972, .945])), c); cz = Z(seed + 4, 12, 160, 1.1); chip = (e < 5 + 7 * (cz - 1.3)) & (r[i, 2] < broken * 3) & (e > -1) & (cz > 1.3); cc = step(G(chip.astype(f4), 1.2), .4, .6)
    gone = (r[i, 3] < broken * .02) * (name == 'mosaic') * body; grime = np.exp(-np.clip(e, 0, None) / (3.4 / px)) * U(seed + 5, 5, 120, .9); s = U(seed + 6, 9, 300, .8, 1, 14); rain = drips(seed + 6, 900, 330, 3.5) + .35 * s * step(Z(seed + 7, 3, 24, 1), -1, 1.4); c = mix(c, joints[1], np.clip(grime * .75 * dirtk + rain * .3 * dirtk, 0, .85)); film = dirt(seed + 8, 4, .6); c = mix(c, joints[1], film * .3 * dirtk)
    craz = 0
    if name == 'whitetile': _, ce, _, _ = vor(seed + 9, 4200, .95); craz = (1 - step(ce, .3, 1.3)) * (r[i, 4] < .2) * body; c = mix(c, '#8f8a78', craz * .3)
    c = mix(c, '#c4b6a0' if name == 'mosaic' else '#cbb99b', cc * .85); jc = ramp(np.clip(.5 + .22 * Z(seed + 10, 5, 400, .8), 0, 1), *joints); c = c * body[..., None] + jc * (1 - body)[..., None]; c = mix(c, ramp(np.clip(.5 + .2 * Z(seed + 11, 30, 600, .7), 0, 1), '#777167', '#9b958a'), gone); sc = scratches(seed + 12, 60, 40, 220, 1); c = mix(c, '#8d887c', sc * .2 * body)
    dome = (np.clip(e, 0, 5 / px) / (5 / px)); dome = np.sqrt(np.clip(dome * (2 - dome), 0, 1)); w = size * 1000 / n; h = dome * 1.7 * (1 - gone) + body * (1 - gone) * ((r[i, 5] - .5) * u + (r[i, 6] - .5) * v) * w * tilt + body * (r[i, 7] - .5) * .5 + body * Z(seed + 13, 14, 60, 1.6) * .05 * (1 - gone) + (1 - body) * fine * .1 + gone * (fine * .2 - .5) - cc * .8 - craz * .03; dull = np.clip(grime * .5 + rain * .22 + film * .2 + sc * .3, 0, .6)
    out(name, size, c, h, np.where(body > .5, np.where(gone > .5, .92, rgh + dull + .03 * fine + cc * .5 + (r[i, 4] - .5) * .06), .9), k=1.0, ao=.7)
def mosaic(): tilework('mosaic', .96, 20, 4.6, ('#d3cdc0', '#ded9ce', '#e8e4db', '#f0ede6'), .85, ('#4e4a43', '#6e695f', '#8b8577'), .12, .012, 40, .17, .8)
def whitetile(): tilework('whitetile', 1.2, 12, 3.4, ('#dfded6', '#e9e8e2', '#f0efea'), .7, ('#57503f', '#7d7461', '#a79f8d'), .09, .006, 80, .1, .8)
def brick():
    px = 1600 / N; nx, ny = 8, 24; r = rng(1).random((nx * ny, 8)).astype(f4); rough = Z(2, 14, 260, .9); e, u, v, i = grid(nx, ny, 11 / px, 4 / px, .5, Z(3, 10, 200, 1) * 1.6, Z(4, 10, 200, 1) * 1.6); e = e - 1.2 - np.clip(rough - .9, 0, None) * 5 * (r[i, 6] < .5); body = step(e, -1.2, 1.4); fine = Z(5, 60, 900, .5)
    t = r[i, 0] * .75 + .125 + .09 * Z(6, 8, 300, .8) + .04 * fine; col = ramp(np.clip(t, 0, 1), '#58362e', '#6f4338', '#855142', '#94604c', '#a3735c'); burnt = (r[i, 1] < .1) * step(Z(7, 8, 60, 1) + u, -1.4, .8); col = mix(col, '#4a3732', burnt * .6); pale = (r[i, 2] < .1); col = mix(col, '#b98a68', pale * .4); band = step(np.sin(v * 3 + r[i, 3] * 9 + rough * .4), .5, 1) * (r[i, 3] > .6); col = mix(col, '#6b3a30', band * .35)
    pit = dots(8, 5200, 1, 5, (.5, 1), 3.5) * body; col = mix(col, '#48271f', pit * .6); mort = ramp(np.clip(.5 + .16 * Z(9, 6, 600, .7), 0, 1), '#68625a', '#8a847a', '#a69f93'); smear = np.exp(-np.clip(e, 0, None) / 6) * step(Z(10, 10, 150, .9), .1, 1.5); col = mix(col, '#a39a8c', smear * .55); col = col * body[..., None] + mort * (1 - body)[..., None]; eff = step(Z(11, 4, 200, .8), 1.0, 2.6); col = mix(col, '#c9bfb2', eff * .4); soot = np.clip(.6 * drips(12, 800, 300, 4) + dirt(13, 3, .62), 0, 1); col = mul(col, 1 - .36 * soot)
    c = cracks(14, 2, 420, 2.4, .6, .02); col = mix(col, '#2b221e', c * .7); h = step(e, -2, 9) * 6 + (r[i, 4] - .5) * 2.4 * body + body * ((r[i, 5] - .5) * u + (r[i, 7] - .5) * v) * 1.4 + rough * .22 + fine * .14 - pit * 1.5 - c * 2; out('brick', 1.6, col, h, .86 + .05 * fine - .08 * burnt * body + .05 * (1 - body), k=.8, ao=.6)
def grainwood(seed, y, x0, knots, dens):
    """year rings cut lengthwise: y across the board (px), knots push the rings aside -> value of the ring 0..1, dark of the knots"""
    t = y / dens; k = np.zeros((N, N), f4)
    for kx, ky, s in knots: dx = (X - kx + N / 2) % N - N / 2; dy = (Y - ky + N / 2) % N - N / 2; q = np.hypot(dx / 2.4, dy); t = t + np.sign(dy) * s / dens * 1.6 * np.exp(-q / (s * 2.2)); k = np.maximum(k, 1 - step(np.hypot(dx / 1.25, dy), s * .55, s)) if s > 0 else k
    return t, k
def wood():
    px = 1600 / N; ny = 8; ph = N / ny; j = np.floor(Y / ph).astype(int) + np.zeros((1, N), int); r = rng(1).random((ny * 2, 10)).astype(f4); cut = (r[:ny, 0] * N); x = (X - cut[j]) % N; two = (r[:ny, 1] * .4 + .3)[j] * N; b = j * 2 + (x > two); two = np.full_like(two, 9 * N); b = j * 2; ex = np.minimum(np.minimum(x, N - x), np.abs(x - two)); ey = np.minimum(Y % ph, ph - Y % ph); e = np.minimum(ex, ey) + Z(2, 12, 200, 1, 3, 1) * .7
    q = rng(3); kn = [(q.random() * N, (n % ny + q.uniform(.22, .78)) * ph, q.uniform(9, 19)) for n in range(13)]; slow = Z(4, 14, 90, 1.5, 9, 1); t, knot = grainwood(5, (Y % ph) * (.7 + r[b, 2] * .8) + slow * 15 + r[b, 3] * 900, 0, kn, 21); w = t - np.floor(t); ring = step(w, .25, .93) * (1 - step(w, .93, 1)); fib = Z(6, 90, 1000, .45, 26, 1); pore = step(Z(7, 160, 1000, .3, 20, 1), 1.3, 2.6)
    col = ramp(np.clip(r[b, 4] * .5 + .3 + .06 * slow + .05 * fib, 0, 1), '#6a5138', '#8a6b48', '#a48259', '#b8986e'); col = mix(col, '#5e4129', ring * .42 * (.5 + r[b, 5])); col = mix(col, '#4a3421', pore * .5); col = mix(col, '#3b2616', knot * .8); grey = step(Z(8, 4, 90, 1, 4, 1) + (r[b, 6] - .5) * 2, -.2, 1.8); col = mix(col, '#8a8378', grey * .5); wear = np.exp(-np.clip(e, 0, None) / 10) * U(9, 12, 200, .8, 4, 1); col = mix(col, '#44372a', wear * .7); st = dirt(10, 4, .55, .4); col = mix(col, '#43352a', st * .55)
    nail = np.zeros((N, N), f4); rs = nail.copy()
    for y in (.24, .76): a = np.hypot(ex - 24, Y % ph - y * ph); nail = np.maximum(nail, 1 - step(a, 4, 5.4)); rs = np.maximum(rs, np.exp(-a / 9))
    col = mix(col, '#2f2218', rs * .6); col = mix(col, '#57504a', nail * .9); gap = 1 - step(e, 1.6, 4.4); spl = strokes([([(c0 + d * l * n / 6, y0 + q.normal() * 3) for n in range(7)], 2.2, .9) for c0, d, l, y0 in [((cut[n % ny] + 0) % N, q.choice([-1, 1]), q.uniform(50, 190), (n % ny + q.uniform(.15, .85)) * ph) for n in range(16)]]); sc = scratches(11, 160, 40, 260, 1.3); col = mix(col, '#c0a785', sc * .28); col = mix(col, '#1d1610', np.maximum(gap, spl * .85) * .92)
    h = step(e, 0, 7) * 4 + (r[b, 7] - .5) * 2.2 + (np.abs(Y % ph / ph - .5) ** 2) * (r[b, 8] - .5) * 12 - ring * .22 + fib * .07 - pore * .2 + knot * .4 - spl * 2 + nail * .5 - sc * .2; out('wood', 1.6, col, h, .74 - .1 * ring + .1 * grey + .04 * fib + .06 * wear - .25 * nail, k=1.0, ao=.7)
def plywood():
    c = Z(1, 5, 40, 1.9, 7, 1); f = c * 2.4 + Z(2, 30, 300, 1.2, 10, 1) * .1; w = f - np.floor(f); ring = step(w, .1, .85) * (1 - step(w, .85, 1)); fib = Z(3, 90, 1000, .45, 24, 1); pore = step(Z(4, 170, 1000, .3, 16, 1), 1.2, 2.6); col = ramp(np.clip(.5 + .1 * Z(5, 3, 60, 1.1, 3, 1) + .055 * fib, 0, 1), '#a07e57', '#b5946c', '#c5a981', '#d4bc98'); col = mix(col, '#94673c', ring * .36); col = mix(col, '#80582f', pore * .4)
    r = rng(6); pl = np.zeros((N, N), f4); pe = pl.copy()
    for x, y in ((.2, .3), (.71, .62), (.46, .9)): dx = (X - x * N + N / 2) % N - N / 2; dy = (Y - y * N + N / 2) % N - N / 2; d = 21 * (1 - (dx / 84) ** 2) - np.abs(dy); pl = np.maximum(pl, step(d, -1, 1)); pe = np.maximum(pe, np.exp(-(d / 1.6) ** 2) * (np.abs(dx) < 88))
    col = pl[..., None] * ramp(np.clip(.5 + .12 * fib, 0, 1), '#b48b5b', '#cfae80') + (1 - pl)[..., None] * col; col = mix(col, '#6b4a2b', pe * .7); q = rng(7); kn = np.zeros((N, N), f4)
    for _ in range(5): dx = (X - q.random() * N + N / 2) % N - N / 2; dy = (Y - q.random() * N + N / 2) % N - N / 2; kn = np.maximum(kn, 1 - step(np.hypot(dx / 1.3, dy) + 3 * Z(8, 12, 80, 1), 7, 15))
    col = mix(col, '#5f3d22', kn * .75); g = Z(9, 5, 80, 1); g = warp(g, fib * 3, fib * 3); st = step(g, 1.3, 2.4); rim = np.exp(-((g - 1.4) / .05) ** 2); col = mix(col, '#7e6040', st * .25 + rim * .16 + dirt(16, 4, .5) * .3); grey = step(Z(10, 3, 60, 1), 0, 2); col = mix(col, '#a39884', grey * .32); sc = scratches(11, 220, 50, 420, 1.4); col = mix(col, '#e0c9a3', sc * .35); dk = scratches(12, 50, 60, 300, 2, bend=.6); col = mix(col, '#5a452f', dk * .4); spl = scratches(13, 36, 50, 260, 3, 0, .03, .02); col = mix(col, '#6d4b2c', spl * .7); sp = dots(14, 160, 1.5, 6, (.3, 1), 3); col = mix(col, '#d8d3c6', sp * .55)
    h = -ring * .12 + fib * .05 - pore * .14 - pe * .35 - spl * .5 - sc * .12 + sp * .15 + Z(15, 3, 20, 1.5) * .5 + kn * .1; out('plywood', 1.2, col, h, .7 + .06 * fib - .06 * ring + .1 * grey - .08 * pl + .05 * sc, k=1.4)
def cardboard():
    fl = np.cos(X / N * T * 104 + Z(1, 3, 30, 1.4) * .35); fib = Z(2, 70, 1000, .4, 3, 1); cl = Z(3, 3, 120, 1); col = ramp(np.clip(.52 + .09 * cl + .05 * fib + .035 * fl, 0, 1), '#8c6f50', '#a48660', '#b39670', '#c4a985'); sp = strokes([((p := rng(n + 50).random(2) * N, p + rng(n + 90).normal(size=2) * 9), 1.4, .8) for n in range(900)]); col = mix(col, '#6f5030', sp * .35); lt = strokes([((p := rng(n + 5000).random(2) * N, p + rng(n + 9000).normal(size=2) * 8), 1.4, .8) for n in range(700)]); col = mix(col, '#dcc09a', lt * .35)
    cr = scratches(4, 9, 500, 1300, 5, bend=.35, v=(.5, 1)); cr = np.maximum(cr, scratches(5, 7, 200, 500, 4, 0, .1, .1, (.4, 1))); soft = G(cr, 7); soft /= soft.max(); col = mix(col, '#d3b38a', G(cr, 1.5) * .45); col = mix(col, '#80603c', soft * .25); g = warp(Z(6, 4, 60, 1.2), fib * 2, fib * 2); wet = step(g, 1.4, 1.8); rim = np.exp(-((g - 1.5) / .05) ** 2); col = mix(col, '#7a5835', wet * .22 + rim * .2); sc = scratches(7, 160, 40, 300, 1.6); col = mix(col, '#d9bf98', sc * .35); di = dirt(8, 4, .55); col = mix(col, '#6b5439', di * .5); tear = step(Z(9, 7, 160, .8), 2.35, 2.45); col = mix(col, ramp(.5 + .5 * fl, '#94704a', '#cfae83'), tear * .8)
    h = fl * (.07 + .22 * tear) + fib * .03 - soft * .9 - cr * .3 - tear * .4 + Z(10, 3, 24, 1.4) * .5; out('cardboard', .8, col, h, .84 + .04 * fib - .08 * wet + .05 * sc, k=1.3)
def foam():
    d, e, i, r = vor(1, 11500, 1, even=2); big = Z(2, 3, 80, 1); t = np.sqrt(np.clip(e / 8, 0, 1)); col = ramp(np.clip(.55 + (r[i] - .5) * .4 + .08 * big, 0, 1), '#d9d9d4', '#e6e6e2', '#efefec', '#f5f5f2'); line = 1 - step(e, .3, 2.6); di = dirt(3, 4, .6); col = mix(col, '#aaa89f', line * (.38 + .4 * di)); col = mix(col, '#aea797', di * .45)
    fd = Z(4, 6, 60, 1.1); m = (np.bincount(i.ravel(), fd.ravel(), len(r)) / np.maximum(np.bincount(i.ravel(), minlength=len(r)), 1) + (r - .5) * .8)[i] > 2.0; dent = step(Z(5, 5, 24, 1.7), 1.3, 2.4); sc = scratches(6, 60, 60, 460, 4, bend=.4, v=(.3, 1)); scb = sc * step(r[i], .2, .5); col = mix(col, '#c9c6bc', m * .5 + scb * .5); col = mix(col, '#8f8a7d', m * line * .5); gr = scratches(7, 40, 60, 300, 2.4); col = mix(col, '#6f6a60', gr * .35); sp = dots(8, 240, 1.5, 7, (.3, 1), 3); col = mix(col, '#8c8371', sp * .4)
    h = t * (.35 + .5 * m) - m * 1.8 * (.4 + r[i]) - dent * 2.2 - scb * .8 + (r[i] - .5) * .22 + Z(9, 3, 20, 1.5) * .3; out('foam', .5, col, h, .62 + (r[i] - .5) * .24 + .2 * di + .2 * m + .1 * line, k=.8)
def plastic():
    big = Z(1, 3, 60, 1.1); fine = Z(2, 180, 900, .2); col = ramp(np.clip(.7 + .1 * big + .02 * fine, 0, 1), '#c4c3be', '#dddcd8', '#e9e8e5', '#f0efec'); s = scratches(3, 420, 60, 700, 1.1, bend=.5, v=(.1, 1)); s2 = scratches(44, 60, 120, 900, 2.4, bend=.5, v=(.2, 1)); sw = Z(5, 60, 700, .5, 14, 1); a = step(Z(6, 4, 40, 1), .5, 1.6); b = step(Z(7, 4, 40, 1), .6, 1.7); sw2 = Z(8, 60, 700, .5, 1, 14); scuff = np.clip(step(sw, .4, 2) * a + step(sw2, .4, 2) * b, 0, 1)
    col = mix(col, '#a19e95', s * .5); col = mix(col, '#7a766c', s2 * .6); col = mix(col, '#b9b6ae', scuff * .5); di = dirt(9, 4, .55); col = mix(col, '#a29a8a', di * .3); sp = dots(10, 300, 1.2, 6, (.3, 1), 3.5); col = mix(col, '#7d766a', sp * .45); run_ = drips(11, 160, 300, 5); col = mix(col, '#aea797', run_ * .28)
    h = fine * .018 + Z(12, 3, 9, 1.9) * .22 - s * .08 - s2 * .2 - scuff * .02 + sp * .04; out('plastic', .5, col, h, .36 + .05 * big + .3 * scuff + .22 * di + .22 * s + .15 * run_ + .02 * fine, k=1.0)
def rubber():
    big = Z(1, 3, 90, 1); fine = Z(2, 90, 1000, .3); col = ramp(np.clip(.4 + .12 * big + .05 * fine, 0, 1), '#1a1a1a', '#262626', '#323231', '#403f3d'); dust = dirt(3, 4, .75); col = mix(col, '#77716a', dust * .42); _, e, i, r = vor(4, 2600, .95, Z(5, 20, 200, 1) * 7, Z(6, 20, 200, 1) * 7, 2.2); ck = (1 - step(e, .3, 2)) * step(Z(7, 4, 60, 1), .1, 1.4); col = mix(col, '#0f0f0f', ck * .7); s = scratches(8, 260, 40, 420, 1.5, v=(.1, 1)); col = mix(col, '#6b6864', s * .5); sc = scratches(9, 26, 80, 300, 9, bend=.5, v=(.2, .8)); sc = G(sc, 2) * U(10, 60, 600, .4); col = mix(col, '#5e5a55', sc * .7); sp = dots(11, 200, 1.5, 6, (.3, 1), 3); col = mix(col, '#8a8275', sp * .45)
    h = fine * .05 + Z(12, 4, 30, 1.4) * .22 - ck * .4 - s * .12 - sc * .15 + sp * .12; out('rubber', .5, col, h, .7 + .05 * fine + .16 * dust - .1 * step(big, .2, 1.8) + .08 * s, k=1.0)
def tarp():
    n = 200; x, y = (X + Z(1, 3, 20, 1.6) * 3) / N * n, (Y + Z(2, 3, 20, 1.6) * 3) / N * n; i, j = np.floor(x).astype(int), np.floor(y).astype(int); u, v = x - i - .5, y - j - .5; up = (i + j) % 2 == 0; r1, r2 = rng(3).random(n).astype(f4), rng(4).random(n).astype(f4); w = np.where(up, np.cos(u * np.pi * .86) ** .5 * (.55 + .45 * np.cos(v * np.pi)), np.cos(v * np.pi * .86) ** .5 * (.55 + .45 * np.cos(u * np.pi))).astype(f4); tone = np.where(up, r1[i % n], r2[j % n])
    fold = np.zeros((N, N), f4)
    for k, p in enumerate((.26, .77)): fold += np.exp(-((X - p * N + Z(5 + k, 2, 12, 1.4) * 4) / 5) ** 2) * (1 if k else -1) + np.exp(-((Y - (p + .1) * N + Z(8 + k, 2, 12, 1.4) * 4) / 5) ** 2) * (-1 if k else 1)
    a, b = Z(11, 2, 11, 1.8), Z(12, 3, 14, 1.8); rid = np.exp(-np.abs(a) / .12) * step(b, -.5, 1.2) + .8 * np.exp(-np.abs(b) / .1) * step(a, 0, 1.5); big = Z(13, 3, 60, 1.1); col = ramp(np.clip(.62 + (tone - .5) * .16 + .09 * big, 0, 1), '#cac9c4', '#dfdeda', '#e9e8e5', '#f1f0ee'); col = mul(col, .7 + .3 * step(w, 0, .75)); af = np.abs(fold); di = dirt(14, 4, .65); col = mix(col, '#a39d90', di * .5 + G(af, 6) * .25 + rid * .1); col = mix(col, '#f7f6f3', G(np.clip(rid - .75, 0, None), 1) * 1.1 * U(15, 40, 300, .5)); col = mix(col, '#8f897c', af * .3); col = mix(col, '#a69e8d', drips(16, 260, 260, 4) * .4); sp = dots(17, 200, 1.5, 6, (.3, 1), 3); col = mix(col, '#857d6e', sp * .5)
    h = w * .42 + fold * 1.7 + G(rid, 6) * 2.2 + a * 2 + b * 1.5; out('tarp', 1, col, h, .44 + .22 * di - .05 * w + .06 * big + .08 * rid, k=.8, ao=.6)
def zinc():
    d, e, i, r = vor(3, 3000, 1.0, Z(1, 40, 300, .8) * 3.5, Z(2, 40, 300, .8) * 3.5); q = rng(4).random((len(r), 4)).astype(f4); a = q[i, 0] * np.pi; f = Z(5, 90, 700, .3); ph = (X * np.cos(a) + Y * np.sin(a)) / 3.4; fe = np.sin(ph + np.abs(-X * np.sin(a) + Y * np.cos(a)) % 40 * .12) * step(e, 0, 7); big = Z(6, 3, 60, 1.1); t = .52 + (q[i, 1] - .5) * .7 + .06 * fe + .08 * big + .02 * f; col = ramp(np.clip(t, 0, 1), '#8d9498', '#a3aaad', '#b8bec0', '#cdd2d3'); col = mix(col, '#8b9194', (1 - step(e, .2, 1.4)) * .3)
    g = Z(7, 4, 300, .8); wr = dirt(7, 5, .4); col = mix(col, '#cfd0ca', wr * .65); st = drips(8, 420, 320, 3); col = mix(col, '#7b7a72', st * .45); sc = scratches(10, 200, 50, 520, 1.1, v=(.1, 1)); col = mix(col, '#d5dadb', sc * .4); dk = scratches(11, 50, 80, 400, 2); col = mix(col, '#6f7476', dk * .35); rs = dots(12, 90, 1.5, 6, (.5, 1), 2.5, U(13, 4, 30, 1)); hl = G(rs, 5); rr = run(rs, 120, 3); rr = np.clip(rr / rr.max() * 1.4, 0, 1); col = mix(col, '#8c6a4c', np.clip(hl * 1.6 + rr * .55, 0, .7)); col = mix(col, '#70402a', rs * .85); di = dirt(14, 3, .55); col = mix(col, '#78756b', di * .4)
    metal = 1 - np.clip(wr * .25 + st * .12 + di * .12 + rs + hl * 1.2 + rr * .3, 0, 1); metal *= .55 # weathered zinc is dull: without this it would show no baked light
    h = (q[i, 2] - .5) * .05 + fe * .006 + Z(15, 3, 12, 1.7) * .6 + wr * .05 * f - sc * .05 + step(e, 0, 5) * .03; out('zinc', 1.5, col, h, .42 + (q[i, 3] - .5) * .12 + .02 * fe + .2 * wr + .14 * st + .14 * di + .12 * sc + .4 * hl, metal, k=1.6)
def rusty(seed, fine): return ramp(np.clip(.48 + .16 * Z(seed, 7, 500, .8) + .06 * fine, 0, 1), '#35221b', '#543226', '#70432c', '#8a5536', '#a26f48')
def painted():
    big = Z(1, 3, 60, 1.1); fine = Z(2, 60, 900, .4); col = ramp(np.clip(.68 + .11 * big + .025 * fine, 0, 1), '#c6c4bd', '#dcdad4', '#e8e6e1', '#efeeea'); fa = step(Z(3, 3, 40, 1), .3, 2); col = mix(col, '#e9e7e0', fa * .4); st = drips(4, 420, 300, 3); col = mix(col, '#a29b8d', st * .42); dt = dirt(6, 4, .55); col = mix(col, '#9d9585', dt * .5)
    fld = Z(7, 6, 120, .85); m = fld + .12 * Z(8, 60, 400, .5) > 2.5; sm = dots(9, 300, 1.2, 5, (1, 1), 4, step(fld, .9, 2.6)) > .5; m = m | sm; di, do = dist(m), dist(~m); sc = scratches(10, 170, 50, 480, 1.2, v=(.1, 1)); deep = scratches(11, 26, 90, 420, 2.6, v=(.6, 1)); rs = rusty(12, fine); hl = np.exp(-do / 5) * ~m; rr = run(m * U(13, 30, 200, .3), 150, 3); rr = step(rr / np.percentile(rr, 99.7), .12, 1.1) * U(14, 40, 500, .7, 1, 14)
    col = mix(col, '#a5714a', np.clip(hl * .42 + rr * .55, 0, .75)); col = mix(col, '#b0aca2', sc * .5); col = mix(col, '#8d8a84', deep * .8); col = np.where(m[..., None], rs, col); prim = m & (di < 2.6); col = mix(col, '#8b8479', prim * .55); bare = m & (di > 3) & (Z(15, 30, 300, .8) > 1.0); col = mix(col, '#a7a6a2', bare * .8)
    h = Z(16, 3, 18, 1.6) * .9 + Z(17, 90, 300, .4) * .02 * ~m - step(di, 0, 3) * .55 + m * fine * .1 + np.exp(-do / 3.5) * ~m * .22 - sc * .05 - deep * .2; metal = np.clip(bare * 1. + deep * .75 * ~m, 0, 1); out('painted', 1.5, col, h, np.where(m, np.where(bare, .42, .88), .36 + .05 * big + .16 * fa + .25 * st + .25 * dt + .2 * sc + .3 * hl + .2 * rr), metal, k=1.5)
def rust():
    fine = Z(1, 50, 900, .5); wx, wy = Z(2, 12, 90, 1.1) * 5, Z(3, 12, 90, 1.1) * 5; t = warp(Z(4, 4, 260, .95), wx, wy); col = ramp(np.clip(.5 + .15 * t + .12 * Z(16, 3, 40, 1.2) + .035 * fine, 0, 1), '#2d211d', '#443028', '#5b4032', '#74503b', '#8e6850'); g = warp(Z(5, 5, 200, .9), wx, wy); org = step(g, .5, 1.8); col = mix(col, '#a06a42', org * .45); m, di, net = flakes(6, 5200, 1.05, Z(9, 5, 80, 1), 8); col = mix(col, '#3f2620', m * .5); edge = m & (di < 3); col = mix(col, '#1f1411', edge * .6); col = mix(col, '#241713', net * .5); pit = dots(10, 3000, 1.6, 6, (.5, 1), 3); col = mix(col, '#2a1914', pit * .6)
    col = mix(col, '#8e5230', drips(11, 300, 260, 4) * .45); ylw = step(Z(12, 9, 500, .7), 1.4, 2.8); col = mix(col, '#b58653', ylw * .4); sc = scratches(13, 90, 40, 260, 1.6, v=(.2, 1)); bare = np.clip(step(Z(14, 5, 200, .9), 1.75, 2.2) * .85 + sc * .5, 0, 1); col = mix(col, '#77716c', bare * .75)
    h = t * .16 + fine * .1 + g * .12 - step(di, 0, 3) * .9 - net * .3 - pit * 1.0 + org * fine * .15 + Z(15, 3, 20, 1.5) * .8; out('rust', 1, col, h, .88 + .05 * fine - .36 * bare - .06 * m, bare, k=.9, ao=.8)
def steel():
    a, b = Z(1, 90, 1000, .35, 60, 1), Z(2, 24, 300, .8, 40, 1); big = Z(3, 3, 50, 1.1); col = ramp(np.clip(.6 + .1 * a + .06 * b + .07 * big, 0, 1), '#a2a5a7', '#b6b9bb', '#c6c9ca', '#d5d7d8'); sc = scratches(4, 260, 60, 700, 1, v=(.1, 1)); s2 = scratches(5, 700, 60, 500, 1, 0, .06, .05, (.1, .9)); g = warp(Z(6, 4, 120, 1), a * 2, a * 2); sm = dirt(6, 4, .65, .3); q = Z(7, 5, 60, 1.2); rim = dirt(7, 4, .5); col = mix(col, '#e3e5e5', sc * .35 + s2 * .2); col = mix(col, '#a19e97', sm * .25); col = mix(col, '#8d8a82', rim * .3); run_ = drips(8, 220, 300, 3); col = mix(col, '#8f897b', run_ * .35); sp = dots(10, 170, 1.5, 6, (.3, 1), 3); col = mix(col, '#6d675b', sp * .5); dent = step(Z(11, 4, 12, 1.9), 1.6, 3.4)
    h = a * .012 + b * .01 - sc * .035 - s2 * .02 - dent * .35 + Z(12, 2, 7, 1.9) * .3 + sp * .04; out('steel', .8, col, h, .27 + .04 * a + .035 * b + .2 * sm + .22 * rim + .2 * run_ + .1 * sc + .25 * sp, .8 * (1 - np.clip(rim * .1 + run_ * .15 + sp * .7 + sm * .05, 0, 1)), k=1.4)
ALL = 'asphalt concrete castwall plaster mosaic whitetile brick wood plywood cardboard foam plastic rubber tarp zinc painted rust steel'.split()
def one(n): globals()[n]()
if __name__ == '__main__':
    from multiprocessing import Pool
    t = time.time(); os.makedirs(OUT, exist_ok=True); L = sys.argv[1:] or ALL
    if len(L) == 1: one(L[0])
    else:
        with Pool(min(6, len(L))) as p: p.map(one, L, 1)
    print(f'{len(L)} sets, {time.time() - t:.0f} s')
