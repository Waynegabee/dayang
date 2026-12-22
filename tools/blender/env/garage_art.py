"""Pictures of the garage: ground, street at night, windows, papers on the walls. All names and numbers are invented."""
from atlas import *
import decals as D
def rnd(s): return np.random.default_rng(s)
def over(im, pic, x, y): im.alpha_composite(pic.convert('RGBA'), (int(x), int(y))) if x >= 0 and y >= 0 else im.alpha_composite(pic.convert('RGBA').crop((max(0, -int(x)), max(0, -int(y)), pic.width, pic.height)), (max(0, int(x)), max(0, int(y))))
def to8(a): return Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8))
def glowdot(a, x, y, r, c, k=1.0):
    """soft light added to a float picture"""
    h, w = a.shape[:2]; R = int(r * 4) + 2; x0, x1, y0, y1 = max(0, int(x) - R), min(w, int(x) + R), max(0, int(y) - R), min(h, int(y) + R)
    if x0 >= x1 or y0 >= y1: return
    q = np.hypot(*np.meshgrid(np.arange(x0, x1) - x, np.arange(y0, y1) - y)) / r; a[y0:y1, x0:x1] += ((np.exp(-q * q * 2.2) + .18 / (1 + q * q * 3) * np.clip(1 - q / 4, 0, 1)) * k)[..., None] * np.array(rgb(c), np.float32)

def stripe(w, h, seed=1, a=.9, color='#c9b57a', wear=.6):
    """worn painted line, any length (decals.paint_line takes minutes for long thin ones)"""
    n, f = noise(w, h, max(w, h) / 7, seed, 5), noise(w, h, max(3, min(w, h) / 2), seed + 1, 3); y, x = np.mgrid[0:h, 0:w]; e = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) / 2.5 + .4; im = Image.new('RGBA', (w, h), rgb(color, 0)); im.putalpha(to8(255 * a * np.clip(e, 0, 1) * step(n * .55 + f * .6, wear * .62, wear * .62 + .26))); return im
# ---------- ground, 17 x 17 m, seen from above, crowd side at the bottom
def ground(w, h, m=17):
    p = w / m; X = lambda x: (x + m / 2) * p; Y = lambda y: (m / 2 - y) * p; im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); g = rnd(7)
    n, f = noise(w, h, p * 3.2, 5, 5), noise(w, h, p * .5, 9, 4); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); wx, wy = xx / p - m / 2, m / 2 - yy / p
    dark = .16 + .42 * step(n, .46, .74) + .16 * step(f, .5, .8) + .25 * np.exp(-((wy - 2.6) / 1.3) ** 2) * step(n, .35, .7) # oil trodden in for forty years
    dark = np.where(wy > 3.5, np.maximum(dark, .55), dark); a = np.zeros((h, w, 4), np.float32); a[..., :3] = (25, 22, 20); a[..., 3] = np.clip(dark, 0, .72) * 255; over(im, to8(a), 0, 0)
    def paint(q, x, y, rot=0): q = q.rotate(rot, expand=True, resample=Image.BICUBIC) if rot else q; over(im, q, X(x) - q.width / 2, Y(y) - q.height / 2)
    s = lambda v: max(4, round(v * p))
    for i, x in enumerate((-4.15, -1.4, 1.4, 4.15)): paint(stripe(s(3.5), s(.09), seed=20 + i, a=.62, color='#c9b57a', wear=.72), x, 1.5, 90)
    paint(stripe(s(8.3), s(.09), seed=31, a=.6, color='#c9b57a', wear=.75), 0, -.27)
    for i, x in enumerate((-2.78, 0, 2.78)): paint(lettering(s(.5), s(.6), str(i + 1), '#c9b57a', .55, 5 + i, wear=.8), x, .25)
    paint(lettering(s(3.6), s(1.6), '通達', '#76604e', .5, 12, wear=.95), 0, -1.35)
    for i, (x, y, r, z) in enumerate([(-2.6, 1.6, 0, 1.7), (.6, 2.1, 70, 1.3), (2.9, 1.2, 130, 1.8), (-.9, -.7, 200, 1.0), (3.3, -1.6, 20, 1.2), (-3.4, -1.9, 260, 1.5), (1.5, .4, 310, .8), (-1.7, 2.9, 40, 1.2), (.4, -2.9, 90, 1.1)]): paint(D.oil_spot(s(z), s(z), seed=40 + i, a=.92), x, y, r)
    for i, (x, y, r, l) in enumerate([(-.5, 2.2, 82, 2.6), (.75, 1.6, 96, 3.2), (-2.6, .2, 70, 2.4), (2.6, -.6, 108, 2.8), (1.0, -2.0, 15, 2.2)]): paint(D.tyre_marks(s(l), s(.42), seed=60 + i, a=.5, n=1 if i != 1 else 2), x, y, r)
    for i, (x, y, r, l) in enumerate([(-3.0, -.9, 12, 2.6), (1.9, 2.6, -35, 2.2), (3.4, -2.6, 60, 2)]): paint(D.floor_crack(s(l), s(l * .5), seed=70 + i, a=.8, filler='#3a3835'), x, y, r)
    c = Image.new('RGBA', (s(1.1), s(.6)), (0, 0, 0, 0)); d = ImageDraw.Draw(c); ch = (222, 218, 204, 105); d.line([(s(.1), s(.35)), (s(.55), s(.3)), (s(.5), s(.18)), (s(.72), s(.32)), (s(.52), s(.45)), (s(.55), s(.34))], fill=ch, width=max(2, s(.018))); paint(c.filter(ImageFilter.GaussianBlur(.7)), -1.95, 1.05, 14)
    paint(lettering(s(1.2), s(.32), '三月換油', '#dedaca', .5, 3, wear=.3), 2.2, 1.95, -9)
    paint(stain(s(2.4), s(1.3), '#0d0b0a', .6, 8), 0, 2.9); paint(D.drain(s(1.1), s(.3), seed=3), 0, 2.95)
    return im

# ---------- street
def street_far(w, h):
    """the lane opposite, running away downhill: blurred lamps, signs, a red traffic light and their reflections on the wet road. Horizon at .36 of the height"""
    g = rnd(4); t = np.linspace(0, 1, h)[:, None, None]; hz = h * .64; vx = w * .53; a = (np.array([7, 13, 26], np.float32) * (1 - t) + np.array([66, 86, 112], np.float32) * t ** 1.5) * np.ones((1, w, 1), np.float32); im = to8(a); d = ImageDraw.Draw(im)
    dots = []
    for side in (-1, 1):
        x = 1.0
        for i in range(9): # houses in perspective, near to far
            x1 = x * .74; hh = g.uniform(.55, 1.05); X0, X1 = vx + side * x * w * .56, vx + side * x1 * w * .56; T = lambda q: hz - hh * q * h * .95; B = lambda q: hz + q * h * .32; k = 1 - i / 9; c = tuple(int(v) for v in np.array([15, 22, 34]) * (.6 + .4 * k) + np.array([48, 64, 86]) * (1 - k) ** 1.5); d.polygon([(X0, T(x)), (X1, T(x1)), (X1, B(x1)), (X0, B(x))], fill=c)
            for r in range(5):
                for q in (.25, .7):
                    if g.random() < .2: z = x + (x1 - x) * q; X = vx + side * z * w * .56; y = hz - (.22 + r * .16) * z * h * .95; s = z * h * .035; (y - s > T(z)) and d.rectangle((X - s * .5, y - s, X + s * .5, y + s), fill=[(150, 112, 62), (112, 126, 130), (140, 90, 50)][int(g.integers(3))])
            if g.random() < .6: z = x1 * 1.08; X = vx + side * (z - .06) * w * .56; y = hz - .3 * z * h; s = z * h * .1; d.rectangle((X - s * .3, y - s, X + s * .3, y + s), fill=[(120, 34, 28), (34, 84, 92), (130, 96, 40), (120, 120, 112)][int(g.integers(4))])
            x = x1
    road = np.asarray(im, np.float32).copy(); yy = np.arange(h)[:, None]; k = (yy > hz)[..., None]; xx = np.arange(w)[None]; on = (np.abs(xx - vx) < (yy - hz) / (h * .32) * w * .56 * 1.0)[..., None]; far = np.exp(-(yy - hz) / (h * .09))[..., None]; road = np.where(k & on, np.array([17, 25, 38], np.float32) + far * np.array([44, 56, 72]) + noise(w, h, 9, 6, 2)[..., None] * 9, road); a = road
    for i in range(6): # lamps on the left side, small to large
        z = .085 * 1.62 ** i; x, y = vx - z * w * .42, hz - z * h * .85; dots.append((x, y, max(1.6, z * 17), '#cfe0ff' if i % 2 else '#ffd9a0', .95))
    dots += [(vx + w * .075, hz - h * .10, 4.6, '#ff2a18', 1.5), (vx - w * .02, hz - h * .012, 2.4, '#ff3a20', .9), (vx + w * .012, hz - h * .012, 2.4, '#ff3a20', .9), (vx - w * .15, hz - h * .03, 3, '#ffb060', .7), (vx + w * .2, hz - h * .05, 4, '#7fd0e0', .5)]
    for x, y, r, c, q in dots: # light, and its long mirror image on the wet road
        glowdot(a, x, y, r, c, q); y1 = 2 * hz - y; L = min(h - 1, y1 + r * 20)
        for s in np.arange(hz + 2, L, max(1.5, r * .5)): f = math.exp(-abs(s - y1) / (r * 7 + 6)) * .34 * q; glowdot(a, x + g.normal(0, r * .35), s, r * .8, c, f)
    im = to8(a).filter(ImageFilter.GaussianBlur(h / 330)); return im
def road(w, h, lane=False):
    """wet street between the shop and the houses opposite, x -9 .. 9, y 6.45 .. 12.45; lane=True: the piece that runs on into the lane, y 12.4 .. 18.4, only as wide as asked for. Both are cut out of one big picture so that nothing breaks off between them. Light on it is drawn as long streaks from the lamp towards somebody standing in the shop"""
    p = h / 6; W, H = round(18 * p), round(12 * p); y, x = np.mgrid[0:H, 0:W].astype(np.float32); X, Y = x / p - 9, 18.45 - y / p; n = noise(W, H, p * 1.6, 3, 6); f = .5 + .22 * (noise(W, H, 4, 8, 2) - .5) + .35 * (noise(W, H, p * .6, 9, 4) - .5); rip = noise(W, H // 5, p * .5, 12, 4); rip = np.repeat(rip, 5, 0); rip = np.pad(rip, ((0, H - len(rip)), (0, 0)), mode='edge'); wet = step(n, .40, .62)
    b = 1 / (1 + ((X + 3.2) / 2.3) ** 2 + ((Y - 10.77) / 3) ** 2); a = np.array([22, 27, 36], np.float32) * (.65 + .7 * f[..., None]) * (1 - .35 * wet[..., None]); a += b[..., None] * np.array([62, 80, 106]) * (.45 + .5 * f[..., None] + .55 * wet[..., None])
    for xl, yl, wd, c, k, run in ((-1.95, 10.15, .17, (150, 180, 225), .75, 9), (2.95, 11.6, .34, (120, 190, 215), .5, 5), (1.38, 11.45, .1, (255, 60, 34), .75, 3.2), (-1.02, 20.5, .16, (190, 208, 240), .62, 5), (-.535, 20.5, .12, (255, 210, 150), .55, 4.5), (-.2, 20.5, .08, (200, 214, 240), .3, 3), (.88, 20.5, .12, (255, 60, 36), .6, 4)):
        q = (Y + 5.5) / (yl + 5.5); s = np.exp(-((X - xl * q + (rip - .5) * .22) / (wd * (.35 + .65 * q))) ** 2) * np.exp(-np.maximum(yl - Y, 0) / run) * step(yl - Y, -.02, .12); a += (s * k * (.35 + .65 * wet) * (.55 + .8 * rip))[..., None] * np.array(c)
    a = a * .66 + a.mean(2, keepdims=True) * .14; e = (step(Y, 12.6, 18.4) * .92)[..., None]; a = a * (1 - e * .75) + e * np.array([21, 30, 45], np.float32) * (.86 + .3 * f[..., None]); im = to8(a).convert('RGBA'); at = lambda u, v: ((u + 9) * p, (18.45 - v) * p)
    over(im, stripe(W, round(.12 * p), seed=5, a=.5, color='#8f98a4', wear=.6), *at(-9, 7.35))
    for u, v, l, d in ((-9, 11.4, 7.1, .1), (1.9, 11.4, 7.1, .1), (-1.5, 13.0, 1.45, .26)): over(im, stripe(round(l * p), round(d * p), seed=int(16 + u), a=.4, color='#8f98a4', wear=.7), *at(u, v)) # edge of the street, and where the lane has to stop
    o = round((18.45 - (18.4 if lane else 12.45)) * p); im = im.convert('RGB').filter(ImageFilter.GaussianBlur(1)); return im.crop(((W - w) // 2, o, (W - w) // 2 + w, o + h))
def lane_side(w, h, seed=1):
    """row of closed shops in the lane, seen at a flat angle: dark, two or three windows lit"""
    g = rnd(seed); im = fill(w, h, '#0c1420>#141d2a'); d = ImageDraw.Draw(im); x = 0
    while x < w:
        b = int(g.uniform(.3, .5) * h); c = g.uniform(.7, 1.3); d.rectangle((x, 0, x + b - 3, h), fill=tuple(int(v * c) for v in (18, 25, 36))); d.rectangle((x + b * .1, h * .52, x + b * .9, h * .97), fill=tuple(int(v * c) for v in (26, 36, 46)))
        for i in range(12): d.line((x + b * .1, h * (.54 + i * .036), x + b * .9, h * (.54 + i * .036)), fill=(14, 20, 28), width=2)
        d.rectangle((x + b * .08, h * .40, x + b * .92, h * .5), fill=[(52, 24, 24), (22, 46, 54), (56, 46, 26)][int(g.integers(3))])
        for k in (.18, .58): d.rectangle((x + b * k, h * .12, x + b * (k + .26), h * .32), fill=(150, 112, 66) if g.random() < .3 else (24, 34, 48))
        x += b
    return im.filter(ImageFilter.GaussianBlur(1.2))
def walkman(w, h):
    """signal for people on foot: the standing red man, seconds under him"""
    im = fill(w, h, '#0c0a0a'); d = ImageDraw.Draw(im); c = w / 2; f = rgb('#e8301c'); d.ellipse((c - w * .11, h * .06, c + w * .11, h * .06 + w * .22), fill=f); d.rounded_rectangle((c - w * .17, h * .18, c + w * .17, h * .36), 4, fill=f); d.rectangle((c - w * .11, h * .3, c - w * .02, h * .54), fill=f); d.rectangle((c + w * .02, h * .3, c + w * .11, h * .54), fill=f); write(im, '27', (w * .18, h * .62, w * .82, h * .94), '#d8761f', 'text', 800); return im
def machine(w, h):
    """front of a drinks machine"""
    im = fill(w, h, '#cfe3ea>#b9d2dc'); d = ImageDraw.Draw(im); g = rnd(2); d.rectangle((w * .06, h * .1, w * .94, h * .58), fill=rgb('#eef7fa')); cols = ['#b8322a', '#2f7d5c', '#2c5aa0', '#d8a32c', '#e8e2d2', '#6a4a3a', '#d9731f']
    for r in range(3):
        for i in range(8): x = w * (.09 + i * .105); y = h * (.13 + r * .15); d.rounded_rectangle((x, y, x + w * .07, y + h * .1), 3, fill=rgb(cols[int(g.integers(7))])); d.rectangle((x, y + h * .115, x + w * .07, y + h * .128), fill=rgb('#c8452f' if g.random() < .3 else '#3f6d6a'))
    write(im, '冰涼一夏', (w * .08, h * .015, w * .92, h * .09), '#1f5c84'); d.rectangle((w * .06, h * .62, w * .6, h * .78), fill=rgb('#2c6f94')); write(im, '永晴飲料', (w * .1, h * .65, w * .56, h * .75), '#f4efe0'); d.rectangle((w * .68, h * .62, w * .92, h * .78), fill=rgb('#7f8f96')); d.rectangle((w * .1, h * .83, w * .9, h * .95), fill=rgb('#1a2226')); return ImageEnhance.Brightness(ImageEnhance.Color(im).enhance(.75)).enhance(.5)

# ---------- windows and papers
def frosted(w, h, seed=1, n=4):
    """steel window with wired frosted glass, night light behind it, a branch and the bars outside as soft shadows"""
    g = rnd(seed); y, x = np.mgrid[0:h, 0:w].astype(np.float32); cx, cy = w * (.25 + .5 * g.random()), h * .75; b = np.exp(-(((x - cx) / (w * .42)) ** 2 + ((y - cy) / (h * .75)) ** 2)); a = np.array([18, 38, 72], np.float32) + b[..., None] * np.array([62, 104, 138]); im = to8(a); sh = Image.new('L', (w, h)); d = ImageDraw.Draw(sh)
    for i in range(1, 9): d.rectangle((w * i / 9 - 3, 0, w * i / 9 + 3, h), fill=120)
    def twig(px, py, an, l, k):
        if k < .18: return
        for _ in range(5): nx, ny = px + math.cos(an) * l, py + math.sin(an) * l; d.line((px, py, nx, ny), fill=170, width=max(2, int(h * .03 * k))); px, py = nx, ny; an += g.normal(0, .25); (g.random() < .75) and d.ellipse((px - h * .05, py - h * .025, px + h * .05, py + h * .025), fill=150)
        twig(px, py, an - .5, l * .75, k * .6); twig(px, py, an + .4, l * .8, k * .65)
    twig(w * g.random() * .4, h, -1.1, h * .09, 1); sh = np.asarray(sh.filter(ImageFilter.GaussianBlur(h * .022)), np.float32)[..., None] / 255; a = np.asarray(im, np.float32) * (1 - .6 * sh)
    f = noise(w, h, 7, seed, 2); a *= (.82 + .36 * f)[..., None]; im = to8(a); d = ImageDraw.Draw(im, 'RGBA')
    for i in range(0, w + h, 9): d.line((i, 0, i - h, h), fill=(10, 20, 34, 46)); d.line((i - h, 0, i, h), fill=(10, 20, 34, 46))
    for i in range(n): # panes: dirt in the corners, one replaced by a newer pane, one by card
        x0, x1 = w * i / n, w * (i + 1) / n
        for j in range(2):
            r = g.random(); y0, y1 = h * j / 2, h * (j + 1) / 2
            if r < .06: d.rectangle((x0, y0, x1, y1), fill=(74, 58, 40, 235)); d.line((x0, y0, x1, y1), fill=(120, 100, 70, 200), width=5)
            elif r < .4: d.rectangle((x0, y0, x1, y1), fill=(12, 26, 40, 70))
            elif r > .85: d.rectangle((x0, y0, x1, y1), fill=(120, 170, 190, 38))
    return grime(im, .55, seed).convert('RGB')
def hazard(w, h, wear=.5, seed=2):
    im = Image.new('RGB', (w, h), rgb('#c99a2a')); d = ImageDraw.Draw(im); s = h
    for x in range(-h, w + h, 2 * s): d.polygon([(x, h), (x + s, h), (x + s + h, 0), (x + h, 0)], fill=rgb('#1c1b1a'))
    return grime(im, wear, seed, False)
def clock(w, h):
    im = fill(w, h, '#e6dfca'); d = ImageDraw.Draw(im); c = w / 2; d.ellipse((2, 2, w - 2, h - 2), outline=rgb('#3a3630'), width=2)
    for i in range(60): a = i * math.pi / 30; r = .90 if i % 5 else .84; d.line((c + math.sin(a) * c * r, c - math.cos(a) * c * r, c + math.sin(a) * c * .95, c - math.cos(a) * c * .95), fill=rgb('#2a2622'), width=2 if i % 5 else 4)
    for i in range(1, 13): a = i * math.pi / 6; f = font(w * .13, 'text', 700); d.text((c + math.sin(a) * c * .70, c - math.cos(a) * c * .70), str(i), font=f, fill=rgb('#2a2622'), anchor='mm')
    for a, l, b in ((2.22 / 12, .46, 9), (13 / 60, .68, 6)): a *= 2 * math.pi; d.line((c - math.sin(a) * c * .1, c + math.cos(a) * c * .1, c + math.sin(a) * c * l, c - math.cos(a) * c * l), fill=rgb('#1c1a18'), width=round(b * w / 200))
    write(im, '通達', (w * .4, h * .6, w * .6, h * .68), '#b8322a'); d.ellipse((c - 5, c - 5, c + 5, c + 5), fill=rgb('#b8322a')); return grime(im, .5, 3, False)
def calendar(w, h, day='14', seed=1):
    """tear-off calendar of a parts dealer"""
    im = fill(w, h, '#e9e2cf'); d = ImageDraw.Draw(im); d.rectangle((0, 0, w, h * .2), fill=rgb('#a8302a')); write(im, '永晴輪胎行', (w * .06, h * .025, w * .94, h * .125), '#f6e6c0'); write(im, '電話 三八〇四二七', (w * .16, h * .13, w * .84, h * .185), '#f6e6c0', 'text', 600); write(im, day, (w * .16, h * .25, w * .84, h * .66), '#a8302a', 'text', 800); write(im, '三月　星期六', (w * .2, h * .68, w * .8, h * .76), '#2a2622', 'text', 600); write(im, '宜　修車　會友', (w * .1, h * .79, w * .9, h * .86), '#2a2622', 'text', 600); write(im, '忌　賒帳　動怒', (w * .1, h * .88, w * .9, h * .95), '#a8302a', 'text', 600); return grime(im, .5, seed)
def prices(w, h):
    im = fill(w, h, '#e8dfc6'); d = ImageDraw.Draw(im); d.rectangle((0, 0, w, h * .16), fill=rgb('#23508a')); write(im, '工資價目表', (w * .1, h * .02, w * .9, h * .145), '#f4eed8')
    for i, (t, q) in enumerate((('換機油', 250), ('補胎', 150), ('換外胎', 900), ('煞車皮', 400), ('換電瓶', 850), ('皮帶普利', 1200), ('洗化油器', 600), ('全車大修', '面議'))): y = h * (.185 + i * .098); write(im, t, (w * .07, y, w * .58, y + h * .082), '#2a2622', 'text', 700, align='l'); write(im, str(q), (w * .6, y, w * .93, y + h * .082), '#a8302a', 'text', 800, align='r'); d.line((w * .06, y + h * .093, w * .94, y + h * .093), fill=rgb('#b9ae92'), width=2)
    return grime(im, .6, 5)
def certificate(w, h, title='技術士證', seed=1):
    im = fill(w, h, '#e4dcc2'); d = ImageDraw.Draw(im); d.rectangle((w * .05, h * .06, w * .95, h * .94), outline=rgb('#a8803a'), width=max(2, w // 60)); write(im, title, (w * .2, h * .12, w * .8, h * .32), '#7c2a22', 'text', 800)
    for i in range(4): d.line((w * .15, h * (.42 + i * .1), w * (.85 - .15 * (i == 3)), h * (.42 + i * .1)), fill=rgb('#8d846e'), width=max(1, h // 90))
    d.rectangle((w * .68, h * .68, w * .82, h * .87), outline=rgb('#b8322a'), width=max(2, w // 70)); return grime(im, .4, seed)
def altar_paper(w, h):
    """red paper behind the incense: wishes in gold, no god is shown"""
    im = fill(w, h, '#a3231a>#7d1610'); write(im, '出入平安', (w * .3, h * .06, w * .7, h * .94), '#e8b84a', vert=True); write(im, '生意興隆', (w * .06, h * .16, w * .24, h * .84), '#e8b84a', vert=True); write(im, '車馬順行', (w * .76, h * .16, w * .94, h * .84), '#e8b84a', vert=True); return im
def tags(w, h, seed=1):
    """stickers on a tool cabinet"""
    g = rnd(seed); im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); T = [('老崙機油', '#c8452f', '#f6ecd2'), ('永晴', '#e2b23a', '#7c1d14'), ('快', '#e8e2d2', '#b8322a'), ('耐操', '#23508a', '#f4eed8'), ('大順電池', '#e8e2d2', '#1f6a4a'), ('不借工具', '#f0e6cc', '#a8302a'), ('428', '#1c1b1a', '#e2b23a')]
    for i, (t, b, f) in enumerate(T): q = Image.new('RGBA', (round(w * (.1 + .075 * len(t))), round(h * .2)), rgb(b, 255)); write(q, t, (q.width * .08, q.height * .1, q.width * .92, q.height * .9), f); q = grime(q, .6, seed + i).rotate(g.uniform(-12, 12), expand=True); over(im, q, min(w - q.width, g.uniform(.02, .5) * w), (i + .1) / 7.4 * (h - q.height * .5))
    return im
