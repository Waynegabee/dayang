"""Pictures of the fish auction hall: painted ground, far shore, harbour water, price board, clock, banners, frost."""
from atlas import *
from decals import nz, soft, drain, floor_crack
F = np.float32
def _rgba(c, a): o = np.zeros((*a.shape, 4), np.uint8); o[..., :3] = np.clip(np.broadcast_to(np.asarray(c, F), (*a.shape, 3)), 0, 255); o[..., 3] = np.clip(a, 0, 1) * 255; return Image.fromarray(o)
def stripes(w, h, a='#d8a526', b='#1b1c1d', n=4, seed=1, flip=False):
    """yellow and black bands, chipped"""
    x, y = np.meshgrid(np.arange(w), np.arange(h)); k = ((x if not flip else -x) + y) / (h / n * 1.0) % 1 < .5; c = np.where(k[..., None], np.array(rgb(a)[:3], F), np.array(rgb(b)[:3], F)); m = step(noise(w, h, h / 5, seed, 5), .62, .7)[..., None]; c = c * (1 - m) + np.array([126, 122, 112], F) * m; return grime(Image.fromarray(c.astype(np.uint8)), .6, seed)
def ground(w, h, m=16.0):
    """auction hall floor seen from above, crowd side at the bottom: worn yellow field with lots, drains, joints, wet dirt, fish scales"""
    s = w / m; P = lambda x, y: ((x + m / 2) * s, (m / 2 - y) * s); im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); wear = step(noise(w, h, s * .5, 5, 6), .40, .62); fine = step(noise(w, h, s * .07, 9, 3), .30, .62)
    def layer(fn, c, a, k=.8): # paint, rubbed off where people walk
        l = Image.new('L', (w, h)); fn(ImageDraw.Draw(l)); q = np.asarray(l, F) / 255 * a * (1 - k * wear) * (1 - .45 * fine); im.alpha_composite(_rgba(rgb(c)[:3], q))
    n = noise(w, h, s * 2.6, 3, 5); im.alpha_composite(_rgba([26, 31, 31], step(n, .47, .75) * .5)); n = noise(w, h, s * .9, 13, 5); im.alpha_composite(_rgba([150, 154, 148], step(n, .6, .85) * .22))
    def joints(d):
        for v in np.arange(-8, 8.1, 3.2): a, b = P(v + .5, 8), P(v + .5, -8); d.line((*a, *b), fill=255, width=round(s * .014)); a, b = P(-8, v - .4), P(8, v - .4); d.line((*a, *b), fill=255, width=round(s * .014))
    layer(joints, '#141717', .8, .2); L = round(s * .10)
    def field(d):
        d.rectangle((*P(-4.05, 2.95), *P(4.05, -2.95)), outline=255, width=L)
        for x in (-2.7, -1.35, 0, 1.35, 2.7): d.rectangle((*P(x - .03, 2.95), *P(x + .03, 1.85)), fill=255); d.rectangle((*P(x - .03, -2.2), *P(x + .03, -2.95)), fill=255)
        d.rectangle((*P(-4.05, 1.9), *P(4.05, 1.84)), fill=255)
    layer(field, '#d6a92c', .82)
    def words(d):
        f = font(s * 1.05); d.text(P(0, -.95), '拍 賣 區', font=f, fill=255, anchor='mm'); g = font(s * .34)
        for i, x in enumerate((-3.38, -2.03, -.68, .68, 2.03, 3.38)): d.text(P(x, 2.32), str(i + 1), font=g, fill=255, anchor='mm')
    layer(words, '#d6a92c', .6, .75)
    def lane(d):
        for y in np.arange(-7.6, 7.8, .5): d.rectangle((*P(-7.05, y + .25), *P(-6.95, y)), fill=255); d.rectangle((*P(6.95, y + .25), *P(7.05, y)), fill=255)
    layer(lane, '#c9c6b8', .6)
    for x0, y0, lx, ly in ((-4.6, 3.34, 9.2, .2), (-4.52, -7.9, .2, 11.2)): # drain channels with gratings
        q = drain(round(lx * s), round(ly * s), 3, 1, max(20, round(max(lx, ly) / .07)), .012) if lx > ly else drain(round(ly * s), round(lx * s), 4, 1, round(ly / .07), .012).rotate(90, expand=True); a = P(x0, y0 + ly); im.alpha_composite(q.convert('RGBA'), (round(a[0]), round(a[1]))) if a[1] >= 0 else None
    r = np.random.default_rng(4); d = ImageDraw.Draw(im)
    for cx, cy, sp, k in ((-3.4, 3.0, .9, 420), (-4.2, -1.6, .9, 420), (3.8, 2.9, .7, 160), (0, 0, 3.2, 160)): # scales and ice crumbs
        for _ in range(k): x, y = P(cx + r.normal() * sp, cy + r.normal() * sp * .55); e = r.uniform(.004, .013) * s; c = r.integers(150, 225); d.ellipse((x - e, y - e, x + e, y + e), fill=(int(c * .93), int(c), int(c), int(r.integers(70, 190))))
    for i, (x, y, z) in enumerate(((-2.4, .6, 2.2), (2.6, -.9, 2.6), (.6, 1.5, 1.8), (6, 4.6, 2.4), (-6.2, 5, 2.4))): q = floor_crack(round(z * s), round(z * s), 11 + i, .8, filler='#565a59'); im.alpha_composite(q.convert('RGBA'), tuple(max(0, round(v - z * s / 2)) for v in P(x, y)))
    for x0, y0, x1, y1 in ((-7, 5.4, 6, 3.9), (-3, -6, 5.6, 5.2), (-6, .8, 1, 6)): # wheels of the hand carts
        t = np.linspace(0, 1, 60)
        for o in (0, .42): d2 = Image.new('L', (w, h)); ImageDraw.Draw(d2).line([P(x0 + (x1 - x0) * a + .5 * math.sin(a * 3) + o * .7, y0 + (y1 - y0) * a + o * .7) for a in t], fill=255, width=round(s * .045)); im.alpha_composite(_rgba([14, 16, 16], np.asarray(d2, F) / 255 * .38 * (1 - wear * .8)))
    return im
def shore(w, h, seed=1):
    """other side of the harbour at night: haze over the town, hills, houses, lamps; the lower edge is the water line"""
    r = np.random.default_rng(seed); y = np.linspace(1, 0, h)[:, None]; k = y[..., None]; a = np.array([15, 31, 38], F) * (1 - k) + np.array([9, 20, 26], F) * k + np.array([44, 52, 44], F) * np.exp(-(k / .3) ** 2); a = a + (noise(w, h, h * .7, seed, 5)[..., None] - .45) * 26 * np.exp(-((k - .45) / .4) ** 2)
    for t, c, s in ((.50, [13, 25, 30], 3), (.30, [7, 15, 19], 7)): e = t * (.4 + .8 * noise(w, 2, w / 5, seed + s, 5)[:1] ** 1.3); a = np.where((y < e)[..., None], np.array(c, F) + 9 * np.exp(-k / .08), a)
    im = Image.fromarray(np.broadcast_to(a, (h, w, 3)).clip(0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); g = Image.new('RGB', (w, h)); dg = ImageDraw.Draw(g); lamps = []
    for _ in range(w // 22): # houses with a few windows
        bx, bw, bh = int(r.integers(0, w)), int(r.integers(12, 44)), int(h * r.uniform(.04, .15)); d.rectangle((bx, h - bh, bx + bw, h), fill=(9, 17, 21))
        for _ in range(int(r.integers(0, 7))): px, py = bx + int(r.integers(1, bw)), h - int(r.integers(3, bh)); d.rectangle((px, py, px + 2, py + 1), fill=[(230, 186, 110), (170, 205, 200), (190, 130, 70)][int(r.integers(3))])
    for _ in range(w // 7): # lamps, some climbing the hill
        px = int(r.integers(0, w)); py = int(h * (1 - (.02 + r.random() ** 3 * .26))); c = [(255, 170, 74), (255, 206, 140), (205, 236, 240), (110, 235, 190)][int(r.choice(4, p=[.5, .25, .17, .08]))]; lamps.append((px + r.random(), py + r.random(), r.uniform(.55, 1.0), c)); dg.ellipse((px - 9, py - 9, px + 9, py + 9), fill=tuple(v // 4 for v in c))
    o = np.asarray(ImageChops.add(im, g.filter(ImageFilter.GaussianBlur(7))), F).copy(); q = np.arange(-4, 5)
    for px, py, z, c in lamps: # soft round points: one picture point is about three on the screen, hard ones look like tiles
        x0, y0 = int(px), int(py); X, Y = np.meshgrid(q + x0, q + y0); m = (X >= 0) & (X < w) & (Y >= 0) & (Y < h); o[Y[m], X[m]] += np.exp(-((X - px) ** 2 + (Y - py) ** 2) / (2 * z * z))[m][:, None] * np.array(c, F)
    return Image.fromarray(o.clip(0, 255).astype(np.uint8))
def water(w, h, lamps=(), seed=2):
    """harbour water from above: black, ripples, streaks of light running from the far side (left) to the quay (right). lamps: (place 0..1 from the top, start 0..1, colour, strength)"""
    x, y = np.linspace(0, 1, w)[None], np.linspace(0, 1, h)[:, None]; rp = noise(w, h, 9, seed, 3) * .6 + np.repeat(noise(w, h * 1, 26, seed + 3, 3), 1, 0) * .4; rp = np.asarray(Image.fromarray((rp * 255).astype(np.uint8)).resize((max(2, w // 3), h)).resize((w, h), Image.BICUBIC), F) / 255; a = np.array([4, 10, 12], F) + step(rp, .5, .8)[..., None] * np.array([8, 17, 19], F)
    for py, s, c, k in lamps: q = np.exp(-((y - py + (rp - .5) * .012) / .010) ** 2) + .45 * np.exp(-((y - py) / .03) ** 2); q = q * step(x, s - .02, s + .03) * (1 - .55 * (x - s) / max(.05, 1 - s)) * step(rp, .36, .62) * k; a += q[..., None] * np.array(rgb(c)[:3], F)
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))
def led(w, h, title='', rows=(), dot=5):
    """price board of small lamps: name, price, arrow"""
    W, H = w // dot, h // dot; im = Image.new('RGB', (W, H)); d = ImageDraw.Draw(im); n = len(rows) + 1; q = H / n; put = lambda t, x, i, c, an: d.text((W * x, (i + .52) * q), t, font=font(q * .86, 'text', 700), fill=rgb(c), anchor=an); put(title, .5, 0, '#ffb43a', 'mm')
    for i, (t, p, u) in enumerate(rows): put(t, .03, i + 1, '#7dffb0', 'lm'); put(p, .77, i + 1, '#ff5a3c', 'rm'); put(u, .97, i + 1, '#ffb43a', 'rm')
    a = np.asarray(im.resize((W * dot, H * dot), Image.NEAREST), F); a = np.pad(a, ((0, h - H * dot), (0, w - W * dot), (0, 0))); x, y = (np.arange(w) % dot - dot / 2 + .5)[None], (np.arange(h) % dot - dot / 2 + .5)[:, None]; m = np.exp(-((np.sqrt(x * x + y * y) / (dot * .42)) ** 3))[..., None]; return Image.fromarray((np.array([5, 7, 8], F) + a * (.25 + .85 * m)).clip(0, 255).astype(np.uint8))
def clock(w, h, hh=2, mm=4):
    im = Image.new('RGB', (w, h), rgb('#e9e8dc')); d = ImageDraw.Draw(im); c = w / 2
    for i in range(60): a = i * math.pi / 30; k = .8 if i % 5 else .74; d.line((c + math.sin(a) * c * k, c - math.cos(a) * c * k, c + math.sin(a) * c * .86, c - math.cos(a) * c * .86), fill=(30, 30, 30), width=max(1, w // (150 if i % 5 else 50)))
    for i in range(1, 13): a = i * math.pi / 6; d.text((c + math.sin(a) * c * .6, c - math.cos(a) * c * .6), str(i), font=font(w * .12, 'text', 700), fill=(25, 25, 25), anchor='mm')
    for a, k, b in ((hh * math.pi / 6 + mm * math.pi / 360, .4, 24), (mm * math.pi / 30, .66, 38)): d.line((c, c, c + math.sin(a) * c * k, c - math.cos(a) * c * k), fill=(15, 15, 15), width=max(2, w // b))
    return grime(im, .3, 2, False)
def banner(w, h, text='', bg='#a8281e', fg='#f0d67a', vert=False, seed=1):
    """cloth banner with folds"""
    im = fill(w, h, bg).convert('RGB'); write(im, text, (w * .05, h * .1, w * .95, h * .9) if not vert else (w * .14, h * .04, w * .86, h * .96), fg, vert=vert); a = np.asarray(im, F); k = noise(w, 3, max(4, (w if not vert else h) / 16), seed, 3)[1:2] if not vert else noise(w, h, w, seed, 3); return grime(Image.fromarray((a * (.72 + .5 * k)[..., None]).clip(0, 255).astype(np.uint8)), .45, seed)
def frost(w, h, seed=1, side='all', a=.9):
    """rime: dense and grainy along the edge, thinning out in small branches (side: all, top, bottom, left)"""
    x, y = np.linspace(0, 1, w)[None], np.linspace(0, 1, h)[:, None]; s = min(w, h); e = np.minimum(np.minimum(x, 1 - x) * w, np.minimum(y, 1 - y) * h) / s if side == 'all' else {'top': y, 'bottom': 1 - y, 'left': x}[side] * np.ones((h, w), np.float32); n = noise(w, h, s * .34, seed, 4); b = noise(w, h, s * .09, seed + 3, 3); f = noise(w, h, 3, seed + 1, 2); v = np.clip(1.02 - e * 3.1 + (n - .5) * 1.1 + (b - .5) * .9, 0, 1) ** 1.5 * (.3 + 1.0 * f); fade = 1 if side == 'all' else step(np.minimum(y, 1 - y), 0, .06) if side == 'left' else step(np.minimum(x, 1 - x), 0, .06); return _rgba([206, 222, 228], np.clip(v, 0, 1) * a * fade * step(e, 0, .02))
def mist(w, h, seed=1, a=.5):
    """cold air sinking out of a gap, lying on the ground"""
    x, y = np.linspace(-1, 1, w)[None], np.linspace(0, 1, h)[:, None]; n = noise(w, h, h * .6, seed, 5); v = step(y, .15, 1) * (1 - step(np.abs(x), .55, 1)) * step(n, .25, .8) * (1 - step(y, .9, 1) * .6); return _rgba([196, 214, 220], v * a)
def blackboard(w, h, lines=(), title=''):
    """green slate with chalk"""
    im = fill(w, h, '#1f3a34').convert('RGB'); n = len(lines) + 1; write(im, title, (w * .1, h * .03, w * .9, h / n), '#e9d98a')
    for i, (t, p) in enumerate(lines): y = h * (i + 1) / n; b = h / n; write(im, t, (w * .06, y + b * .12, w * .56, y + b * .9), '#e6e8e0', align='l'); write(im, p, (w * .58, y + b * .12, w * .94, y + b * .9), '#f0b8a8', align='r')
    a = np.asarray(im, F); a += (noise(w, h, h / 3, 3, 5)[..., None] - .4) * 34; return grime(Image.fromarray(a.clip(0, 255).astype(np.uint8)), .35, 4, False)
def warn(w, h, text='', sub=''):
    """yellow warning sign with a triangle"""
    im = fill(w, h, '#d9a92a').convert('RGB'); d = ImageDraw.Draw(im); b = w * .3; cx = w / 2; t = h * .06; d.polygon([(cx, t), (cx - b, t + b * 1.7), (cx + b, t + b * 1.7)], fill=(20, 20, 20)); d.polygon([(cx, t + b * .28), (cx - b * .76, t + b * 1.56), (cx + b * .76, t + b * 1.56)], fill=(217, 169, 42)); d.rectangle((cx - b * .07, t + b * .7, cx + b * .07, t + b * 1.16), fill=(20, 20, 20)); d.ellipse((cx - b * .09, t + b * 1.26, cx + b * .09, t + b * 1.44), fill=(20, 20, 20)); write(im, text, (w * .06, t + b * 1.85, w * .94, h * .8), '#161616'); write(im, sub, (w * .08, h * .82, w * .92, h * .94), '#161616', 'text', 700); return grime(im, .4, 6)
def ticket(w, h, no='1', kg=''):
    im = fill(w, h, '#ece9dc').convert('RGB'); write(im, no, (w * .1, h * .06, w * .9, h * .66), '#b8281e', 'text', 800); write(im, kg, (w * .1, h * .7, w * .9, h * .94), '#1c2a4a', 'text', 700); return grime(im, .3, 2, False)
def strips(w, h, n=6, seed=1):
    """curtain of thick clear plastic strips, overlapping: milky film, a line of light along every cut edge, the cold room behind them blurred and a little displaced from strip to strip, dirt where hands and carts push"""
    r = np.random.default_rng(seed); x, y = np.linspace(0, n, w, endpoint=False)[None], np.linspace(0, 1, h)[:, None]; u = x % 1; i = np.floor(x).astype(int); k = r.uniform(.82, 1.12, n)[i]; X = x / n + r.uniform(-.02, .02, n)[i]; Y = y + r.uniform(-.012, .012, n)[i]; box = lambda x0, x1, y0, y1, s=.02: step(X, x0 - s, x0 + s) * (1 - step(X, x1 - s, x1 + s)) * step(Y, y0 - s, y0 + s) * (1 - step(Y, y1 - s, y1 + s))
    room = .16 + .8 * np.exp(-((Y - .1) / .17) ** 2) + .22 * np.exp(-((Y - .8) / .3) ** 2); a = np.array([38, 54, 62], F) + np.array([92, 124, 136], F) * room[..., None]
    for x0, x1, y0, y1, c in ((.08, .36, .30, .42, 1), (.40, .62, .33, .42, .8), (.66, .93, .27, .42, 1), (.1, .42, .53, .66, .9), (.5, .8, .5, .66, .75), (.16, .5, .76, .9, .7), (.56, .9, .74, .9, .85)): q = box(x0, x1, y0, y1)[..., None]; a = a * (1 - .55 * q) + np.array([104, 122, 126], F) * q * .55 * c
    for y0 in (.43, .67, .91): a *= 1 - .5 * np.exp(-((Y - y0) / .008) ** 2)[..., None]
    lap = step(u, .82, .84); a = a * (.74 - .16 * lap)[..., None] + np.array([92, 105, 110], F) * (k * (.26 + .16 * lap))[..., None]; cut = np.exp(-((u - .985) / .014) ** 2) * .9 + np.exp(-((u - .83) / .012) ** 2) * .5; g = np.exp(-((u - r.uniform(.2, .6, n)[i]) / .05) ** 2) * step(noise(w, h, h / 4, seed + 2, 3), .45, .75) * .3
    a += np.array([92, 108, 112], F) * (cut * (.5 + .5 * k) + g)[..., None]; m = step(y + (noise(w, h, w / 3, seed, 5) - .5) * .5, .6, 1.05)[..., None]; a = a * (1 - .45 * m) + np.array([58, 54, 46], F) * m * .4; s = np.exp(-((y - .5) / .1) ** 2)[..., None] * noise(w, h, w / 5, seed + 4, 4)[..., None] * .22; return Image.fromarray((a * (1 - s) + 60 * s).clip(0, 255).astype(np.uint8))
