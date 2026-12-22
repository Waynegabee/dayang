# Draws the shared strand atlas ('strands') and the towel texture set ('towel') with plain numpy.
# and the baseball cap of the custom fighter (blender_src/parts/me/hair_cap_*.png; only that: hair_tex.py cap).
# python tools/blender/hair_tex.py   → blender_src/parts/shared/{strands,towel}_{color,normal,orm}.png
# Atlas, 512 px, roots at the top (v = 1). TILES gives x0, y0, x1, y1 in pixels.
import os, numpy as np
TILES = dict(A=(0, 0, 104, 344), B=(104, 0, 208, 344), C=(208, 0, 288, 344), D=(288, 0, 360, 344), E=(360, 0, 440, 344), F=(440, 0, 512, 344),
             G=(0, 348, 88, 512), H=(88, 348, 176, 512), I=(176, 348, 256, 512), J=(256, 348, 320, 512), K=(320, 348, 432, 512), L=(432, 348, 512, 512))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'blender_src', 'parts', 'shared')

def strands():
    from PIL import Image
    SS = 4; N = 512 * SS; rng = np.random.default_rng(11)
    col = np.zeros((N, N)); alp = np.zeros((N, N)); nx = np.zeros((N, N)); ny = np.zeros((N, N)); ao = np.ones((N, N)); ro = np.full((N, N), .5)
    def draw(tile, X, W, t0, t1, tone, depth, rgh, clump=0., root=.03):
        """one strand: X(t) centre in tile units 0..1, W width in px at 512, from t0 to t1 down the tile"""
        x0, y0, x1, y1 = [q * SS for q in TILES[tile]]; m = 3 * SS; w0, h0 = x1 - x0 - 2 * m, y1 - y0 - 2 * SS
        r0, r1 = int(t0 * h0), int(min(t1, 1) * h0); 
        if r1 - r0 < 4: return
        r = np.arange(r0, r1); t = r / h0; c = X(t) * w0; q = (t - t0) / (t1 - t0); taper = np.clip((1 - q) / .35, 0, 1) ** .7 * np.clip(q / root, .05, 1) ** .8; hw = np.maximum(W * SS / 2 * taper, .55 * SS * (q < .97))
        k = int(np.ceil(W * SS / 2)) + 2; off = np.arange(-k, k + 1); ci = np.floor(c).astype(int); xs = ci[:, None] + off[None]; d = (xs + .5 - c[:, None]) / np.maximum(hw[:, None], .3)
        a = np.clip((1 - np.abs(d)) * hw[:, None] + .5, 0, 1); ok = (xs >= 0) & (xs < w0) & (a > 0); yy = (r[:, None] + y0 + SS) * np.ones_like(xs); yy, xx, a, d = yy[ok], xs[ok] + x0 + m, a[ok], np.clip(d[ok], -1, 1)
        tt = ((yy - y0) / h0); prof = np.sqrt(np.clip(1 - d * d, 0, 1)); g = tone * (.62 + .38 * prof)
        mx = (xx - x0) / (x1 - x0) * 2 - 1; vals = ((col, g), (nx, d * .78 + clump * mx * .35), (ny, np.zeros_like(d)), (ao, depth * (.75 + .25 * prof)), (ro, np.full_like(d, rgh)))
        for A, v in vals: A[yy, xx] = A[yy, xx] * (1 - a) + v * a
        alp[yy, xx] = np.maximum(alp[yy, xx], a)
    def wave(amp, f, ph, amp2=0, f2=0, ph2=0): return lambda t: amp * np.sin(t * f + ph) + amp2 * np.sin(t * f2 + ph2)
    def clump(tile, n, W, spread, tips, start=(0, .05), amp=.02, freq=(2, 6), layers=3, curl=0, edge=0., sub=0, hold=.35):
        """spread(t) = width of the clump down the tile; tips = range of strand end positions"""
        sc = np.sort(rng.uniform(-.8, .8, sub)) if sub else None; sc = np.linspace(-.72, .72, sub) + rng.normal(0, .08, sub) if sub else None; sl = rng.uniform(.62, 1, sub) if sub else None
        if sub: sl[rng.integers(sub)] = 1
        for L in range(layers):
            f = L / max(layers - 1, 1); dep = .64 + .36 * f if layers > 2 else .88 + .12 * f; m = int(n * (1.3 - .3 * f))
            for i in rng.permutation(m):
                u = ((i + rng.random()) / m) * 2 - 1; ph = rng.random(4) * 6.283; wv = wave(amp * rng.uniform(.4, 1.2), rng.uniform(*freq), ph[0], curl * rng.uniform(.6, 1.2), rng.uniform(16, 30), ph[1]); o0 = wv(0)
                e = rng.uniform(*tips) - edge * abs(u) ** 1.5 * rng.uniform(.5, 1); s0 = rng.uniform(*start); k = rng.normal(0, .05)
                if sub: # strands gather into a few locks, each with its own tip
                    g = np.argmin(np.abs(sc - u + rng.normal(0, .10, sub))); e = sl[g] * rng.uniform(tips[0], 1); q = lambda t, u=u, g=g: u + (sc[g] - u) * np.clip((t - hold * .3) / (sl[g] - hold * .3), 0, 1) ** 1.2 * .90
                    X = lambda t, q=q, wv=wv, o0=o0, k=k: np.clip(.5 + .47 * (q(t) + k * t) * spread(t) + (wv(t) - o0) * np.minimum(1, t * 3), 0, 1.)
                else: X = lambda t, u=u, wv=wv, o0=o0, k=k: np.clip(.5 + .47 * (u + k * t) * spread(t) + (wv(t) - o0) * np.minimum(1, t * 3), .0, 1.)
                draw(tile, X, W * rng.uniform(.75, 1.25), s0, max(e, s0 + .15), dep * rng.uniform(.68, 1.0), .35 + .65 * f, np.clip(.5 + rng.normal(0, .16), .1, .9), .8, root=.14)
    pt = lambda p, e=.08: (lambda t: np.maximum((1 - t ** p), 0) * (1 - e) + e)
    clump('A', 48, 2.8, lambda t: 1 - .10 * t, (.55, 1.0), (0, .24), amp=.022, edge=.12)
    clump('B', 40, 2.6, lambda t: 1 - .12 * t ** 2, (.55, 1.0), (0, .24), amp=.03, sub=5, hold=.9)
    clump('C', 30, 2.5, lambda t: 1 - .55 * t ** 1.5, (.55, 1.0), (0, .22), amp=.03, sub=3, hold=.7)
    clump('D', 22, 2.4, lambda t: 1 - .62 * t ** 1.2, (.5, 1.0), (0, .24), amp=.05, sub=3, hold=.3)
    clump('E', 9, 2.3, lambda t: 1 - .35 * t, (.55, 1.0), (0, .12), amp=.07, layers=2)
    clump('F', 5, 2.0, lambda t: .8 - .3 * t, (.6, 1.0), (0, .1), amp=.11, layers=1)
    clump('G', 26, 2.4, pt(2.2, .2), (.55, 1.0), (0, .22), amp=.05, curl=.035, edge=.2)
    clump('H', 18, 2.3, pt(1.6, .3), (.5, 1.0), (0, .24), amp=.07, curl=.05, edge=.15)
    clump('I', 25, 2.3, lambda t: 1 - .45 * t ** 1.5, (.5, 1.0), (0, .22), amp=.03, sub=4, hold=.7)
    clump('J', 8, 2.1, pt(1.3, .3), (.55, 1.0), (0, .2), amp=.05, layers=2)
    for i in range(900): # K: clipped hair, dense at the top, single hairs at the bottom
        t = rng.random() ** 1.15; 
        if rng.random() > 1.02 - t ** 1.6: continue
        x = rng.random(); l = rng.uniform(.05, .11) * (1.15 - .4 * t); s = rng.normal(0, .12); draw('K', lambda q, x=x, s=s, t=t: x + s * (q - t), rng.uniform(1.5, 2.3), t, t + l, rng.uniform(.6, 1), .8, np.clip(.55 + rng.normal(0, .1), .1, .9))
    for i in range(46): # L: a loose patch of single short hairs, thinning out on every side
        r, a = rng.random() ** .62, rng.random() * 6.283; x, t = .5 + .44 * r * np.cos(a), .42 + .40 * r * np.sin(a); l = rng.uniform(.11, .24); s = rng.normal(0, .22); t = max(t - l * .3, 0); draw('L', lambda q, x=x, s=s, t=t: x + s * (q - t), rng.uniform(1.4, 2.1), t, t + l, rng.uniform(.55, 1), .85, np.clip(.55 + rng.normal(0, .1), .1, .9))
    x0, y0, x1, y1 = [q * SS for q in TILES['K']]; yy = np.linspace(0, 1, y1 - y0)[:, None]; bg = np.clip(1 - yy / .30, 0, 1); a = alp[y0:y1, x0:x1]; col[y0:y1, x0:x1] = np.where(a > .01, col[y0:y1, x0:x1], .45); alp[y0:y1, x0:x1] = np.maximum(a, bg)
    ds = lambda A: A.reshape(512, SS, 512, SS).mean((1, 3)); a = ds(alp); w = np.maximum(a, 1e-6)
    P = {k: ds(v * alp) / w for k, v in dict(c=col, x=nx, o=ao, r=ro).items()}
    def fill(A, a): # colour bleeds under the transparent pixels, so mips never show a halo
        lv = [(A * a, a)]
        while lv[-1][0].shape[0] > 1: p, q = lv[-1]; s = p.shape[0] // 2; lv.append((p.reshape(s, 2, s, 2).mean((1, 3)), q.reshape(s, 2, s, 2).mean((1, 3))))
        o = lv[-1][0] / np.maximum(lv[-1][1], 1e-6)
        for p, q in lv[-2::-1]: o = np.repeat(np.repeat(o, 2, 0), 2, 1); k = np.clip(q * 4, 0, 1); o = o * (1 - k) + k * p / np.maximum(q, 1e-6)
        return o
    m = a > .5; P = {k: fill(v, np.where(a > .25, a, 0)) for k, v in P.items()}
    c = np.clip(P['c'], 0, 1); c = c / np.percentile(c[m], 97) * .97; srgb = np.clip(c, 0, 1) ** (1 / 2.2); im = np.dstack([srgb] * 3 + [a]); os.makedirs(OUT, exist_ok=True); sv = lambda n, A: Image.fromarray((np.clip(A, 0, 1) * 255).round().astype(np.uint8)).save(os.path.join(OUT, n))
    sv('strands_color.png', im); x = np.clip(P['x'], -.85, .85); z = np.sqrt(1 - x * x); sv('strands_normal.png', np.dstack([x * .5 + .5, np.full_like(x, .5), z * .5 + .5])); sv('strands_orm.png', np.dstack([P['o'], P['r'], np.zeros_like(x)]))

def towel():
    """tileable terry cloth: loops in rows, a woven border band along the bottom fifth"""
    from PIL import Image
    N = 512; rng = np.random.default_rng(5); y, x = np.mgrid[0:N, 0:N] / N; h = np.zeros((N, N)); n = 78
    gx, gy = np.meshgrid(np.arange(n), np.arange(n)); cx = (gx + .5 * (gy % 2) + rng.normal(0, .22, gx.shape)) / n; cy = (gy + rng.normal(0, .22, gx.shape)) / n; am = rng.uniform(.55, 1, gx.shape); r = np.arange(-7, 8)
    for i in range(n):
        for j in range(n):
            px, py = int(cx[i, j] * N), int(cy[i, j] * N); X, Y = np.meshgrid(r, r); b = am[i, j] * np.clip(1 - (X * X * 1.3 + Y * Y) / 19, 0, 1) ** .6; iy, ix = (py + Y) % N, (px + X) % N; h[iy, ix] = np.maximum(h[iy, ix], b)
    def noise(f): 
        k = np.fft.fftfreq(N) * N; K = np.hypot(*np.meshgrid(k, k)); q = np.fft.ifft2(np.fft.fft2(rng.normal(size=(N, N))) * np.exp(-(K / f) ** 2)).real; return q / q.std()
    big = noise(5); mid = noise(24); band = ((y > .80) & (y < .97)).astype(float); weave = (.5 + .5 * np.sin(x * N * .9)) * .35 + .4 + .12 * np.sin(y * N * 1.1); st = ((np.abs(y - .84) < .010) | (np.abs(y - .93) < .010)).astype(float)
    h = h * (1 - band) + weave * band; h = (h + np.roll(h, 1, 0) + np.roll(h, 1, 1)) / 3
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)); dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)); s = 1.1; nn = np.dstack([-dx * s, dy * s, np.ones_like(h)]); nn /= np.linalg.norm(nn, axis=2, keepdims=True)
    base = np.array([.90, .885, .84]); c = base * (.80 + .20 * h + .018 * big + .012 * mid)[..., None]; c = c * (1 - .55 * st[..., None]) + np.array([.16, .34, .50]) * .55 * st[..., None]
    sv = lambda n, A: Image.fromarray((np.clip(A, 0, 1) * 255).round().astype(np.uint8)).save(os.path.join(OUT, n)); sv('towel_color.png', c); sv('towel_normal.png', nn * .5 + .5); sv('towel_orm.png', np.dstack([.62 + .38 * h, .93 - .05 * h, np.zeros_like(h)]))
CAPUV = dict(front=(4, 4, 328, 256), side=(336, 4, 508, 256), top=(4, 264, 252, 440), under=(260, 264, 508, 440), strip=(0, 448, 512, 512))
ME = os.path.join(OUT, '..', 'me')
def cap_tex():
    """512: front panels, side panel, brim top, brim underside, strip for band and strap. Alpha = how much of the tint applies"""
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    SS_ = 4; N = 512; M = N * SS_; rng = np.random.default_rng(9); y, x = np.mgrid[0:N, 0:N].astype(float); h = np.zeros((N, N)); col = np.full((N, N, 3), .60); mask = np.ones((N, N)); ro = np.full((N, N), .86); ao = np.ones((N, N))
    def noise(f, q=0): k = np.fft.fftfreq(N) * N; K = np.hypot(*np.meshgrid(k, k)); z = np.fft.ifft2(np.fft.fft2(rng.normal(size=(N, N))) * np.exp(-(K / f) ** 2)).real; return z / z.std()
    twill = .5 + .5 * np.sin((x + y) * 1.9); h += twill * .22; big, mid = noise(5), noise(26); col *= (1 + .035 * big + .025 * mid + .05 * (twill - .5))[..., None]
    img = Image.new('L', (M, M), 0); d = ImageDraw.Draw(img); st = Image.new('L', (M, M), 0); ds = ImageDraw.Draw(st); lt = Image.new('L', (M, M), 0); dl = ImageDraw.Draw(lt)
    def seam(p): d.line([(a * SS_, b * SS_) for a, b in p], fill=255, width=2 * SS_)
    def stitch(p, dash=4.2, gap=2.6, w=1.3): # dashes along a polyline
        p = np.array(p, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; g = lambda t: tuple(np.array([np.interp(t, L, p[:, 0]), np.interp(t, L, p[:, 1])]) * SS_); t = 0
        while t < L[-1]: ds.line([g(t), g(min(t + dash, L[-1]))], fill=255, width=int(w * SS_)); t += dash + gap
    FR, SD, BT, BU, ST = CAPUV['front'], CAPUV['side'], CAPUV['top'], CAPUV['under'], CAPUV['strip']
    cx = (FR[0] + FR[2]) / 2; seam([(cx, FR[1]), (cx, FR[3])]); [stitch([(cx + g * 5, FR[1]), (cx + g * 5, FR[3])]) for g in (-1, 1)]
    for r in (FR, SD): # side seams of a panel, a line of stitches above the lower edge
        for xx, g in ((r[0], 1), (r[2], -1)): seam([(xx, r[1]), (xx, r[3])]); stitch([(xx + g * 6, r[1]), (xx + g * 6, r[3])])
        stitch([(r[0], r[3] - 8), (r[2], r[3] - 8)])
    for q in (cx - 78, cx + 78, (SD[0] + SD[2]) / 2): yy = FR[1] + 108; dl.ellipse([(q - 4.5) * SS_, (yy - 4.5) * SS_, (q + 4.5) * SS_, (yy + 4.5) * SS_], fill=255); d.ellipse([(q - 2) * SS_, (yy - 2) * SS_, (q + 2) * SS_, (yy + 2) * SS_], fill=255) # eyelets
    for i in range(6): yy = BT[1] + 10 + i * (BT[3] - BT[1] - 14) / 6; stitch([(BT[0], yy), (BT[2], yy)], w=1.1); stitch([(BU[0], yy), (BU[2], yy)], w=1.1)
    f = ImageFont.truetype('C:/Windows/Fonts/msjhbd.ttc', 44 * SS_); em = Image.new('L', (M, M), 0); de = ImageDraw.Draw(em); bb = de.textbbox((0, 0), '十七', font=f); de.text((cx * SS_ - (bb[0] + bb[2]) / 2, (FR[1] + 168) * SS_ - (bb[1] + bb[3]) / 2), '十七', font=f, fill=255, stroke_width=int(1.2 * SS_), stroke_fill=255)
    dn = lambda im: np.asarray(im.resize((N, N), Image.LANCZOS)).astype(float) / 255; sm, sti, ey, emb = dn(img), dn(st), dn(lt), dn(em); em = em.transform((M, M), Image.AFFINE, (1.18, 0, cx * SS_ * -.18, 0, 1, 0), Image.BICUBIC); emb = dn(em); hem = dn(em.filter(ImageFilter.GaussianBlur(1.6 * SS_)))
    blur = lambda A, r: np.asarray(Image.fromarray((np.clip(A, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(float) / 255
    h = h - sm * 1.1 + (sti * .55) + ey * .8 + hem * 1.6 * (emb > .02); thr = .5 + .5 * np.sin(x * 1.35 + y * .5 + 4 * np.sin(y * .05)); h = h * (1 - emb) + (hem * 1.7 + thr * .35) * emb
    col *= (1 - .42 * sm - .22 * blur(sm, 3) + .16 * sti - .10 * ey)[..., None]; ao *= 1 - .45 * sm - .25 * np.clip(blur(emb, 3) - emb, 0, 1)
    R_ = lambda r: (slice(int(r[1]), int(r[3])), slice(int(r[0]), int(r[2]))); wear = np.zeros((N, N)) # wear: edges and seams rubbed lighter, a sweat line above the band
    for r in (FR, SD): b_ = np.clip((y - (r[3] - 22)) / 22, 0, 1) * (x >= r[0]) * (x < r[2]) * (y < r[3]) * (y >= r[1]); wear += b_ * (.5 + .35 * mid); col[R_(r)] *= (1 - .10 * np.clip(1.4 - np.abs(y - (r[3] - 26)) / 10 + .35 * big, 0, 1) * .8)[R_(r)][..., None]
    e = np.clip((y - (BT[3] - 12)) / 12, 0, 1) * (y < BT[3]) * (x < BT[2]) * (y >= BT[1]); wear += e * (.75 + .3 * mid); col *= (1 + .22 * np.clip(wear, 0, 1) * (.6 + .4 * twill))[..., None]
    lin_ = lambda q: np.array([(lambda c: c / 12.92 if c < .04045 else ((c + .055) / 1.055) ** 2.4)(int(q[i:i + 2], 16) / 255) for i in (1, 3, 5)]); cream = lin_('#efe6d0'); col = col * (1 - emb[..., None]) + cream * (.80 + .25 * thr)[..., None] * emb[..., None]; mask = mask * (1 - emb)
    u = R_(BU); col[u] = (lin_('#cfc4a6') * (.93 + .05 * big + .04 * mid + .10 * (twill - .5) - .22 * 0)[..., None] * (1 - .20 * sti)[..., None])[u]; mask[u] = 0
    band = (slice(int(ST[1]), int(ST[1] + 22)), slice(0, N)); col[band] = (lin_('#3a3732') * (1 + .10 * mid)[..., None])[band]; mask[band] = 0 # sweatband; the rest of the strip is the strap in cap cloth
    gx, gy = np.roll(h, -1, 1) - np.roll(h, 1, 1), np.roll(h, -1, 0) - np.roll(h, 1, 0); nn = np.dstack([-gx * .55, gy * .55, np.ones_like(h)]); nn /= np.linalg.norm(nn, axis=2, keepdims=True); sv = lambda n, A, m=None: Image.fromarray((np.clip(A, 0, 1) * 255).round().astype(np.uint8), m).save(os.path.join(ME, f'hair_cap_{n}.png'))
    os.makedirs(ME, exist_ok=True); c = np.clip(col, 0, 1); sr = np.where(c < .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055); sv('color', np.dstack([sr, mask]), 'RGBA'); sv('normal', nn * .5 + .5); sv('orm', np.dstack([ao, ro - .10 * emb, np.zeros_like(ao)]))

if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['cap']: cap_tex(); sys.exit()
    strands(); towel(); cap_tex(); print('textures →', os.path.normpath(OUT))
