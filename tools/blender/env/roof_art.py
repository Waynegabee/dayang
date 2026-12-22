"""Pictures of roof.py: sky, city, billboard, taken-down signs, markings on the parking deck."""
from atlas import *
from props_street_art import *
from props_street_art import _a, _im
import decals as D
R = np.random.default_rng
def blur(im, r): return im.filter(ImageFilter.GaussianBlur(r))
def tri(a, b, t): t = np.clip(t, 0, 1)[..., None]; return np.array(rgb(a)[:3], np.float32) * (1 - t) + np.array(rgb(b)[:3], np.float32) * t

# ---------- far away
def sky(w, h, seed=3):
    """low rain clouds all the way round (left edge meets right edge); y: zenith at the top, horizon at 0.86, street lamps shine on them from below"""
    v = np.linspace(0, 1, h)[:, None]; e = np.clip((.86 - v) / .86, 0, 1); u = np.linspace(0, 2 * np.pi, w, endpoint=False)[None] # e: height above the horizon; u: turns clockwise from the back of the arena
    z = np.clip(v * 1.25, 0, 1) ** 1.6; q = lambda s, c, o: noise(w, h * 2, c, s, o, True)[(z[:, 0] * (h * 2 - 1)).astype(int)] # flatter towards the horizon
    n, m, f = q(seed, h * .7, 7), q(seed + 1, h * .3, 6), q(seed + 2, h * .1, 5); c = n * .62 + m * .28 + f * .14; body = step(c, .4, .66); belly = step(c, .47, .62) * (1 - .75 * step(c, .6, .74)) # thin parts glow, thick ones stay dark
    town = .5 + .5 * np.cos(u + .6) ; town = .72 + .4 * town ** 2 + .4 * np.exp(-((u - 1.5) / .5) ** 2); lo = np.exp(-e / .22); hi = np.exp(-e / .6)
    k = np.clip(lo * town * (.35 + .75 * belly + .3 * m), 0, 1)[..., None]; a = tri('#0b1320', '#26364c', body * .55 + belly * .6) + (belly * hi)[..., None] * np.array([12, 30, 46]); a = a * (1 - .72 * k) + k * np.array([170, 104, 52]); g = (np.exp(-e / .07) * (.6 + .4 * town))[..., None]; a = a * (1 - .35 * g) + g * np.array([66, 46, 28]); return _im(a * np.where(v > .86, np.clip(1 - (v - .86) * 14, .16, 1), 1)[..., None])
def panes(w, h, nx, ny, seed=1, wall='#2c333d', lit=.3, fill_=(.62, .5), kind='flat', warm=.7, foot=.5, k=2):
    """front of a building in the rain at night with nx x ny windows. kind: flat (tiled apartment house: sills, cages, air conditioners, balconies), office (bands of glass, whole floors lit), tower (narrow panes, dark ribs)"""
    r = R(seed); W, H = w * k, h * k; Y = np.linspace(0, 1, H)[:, None]; g = noise(W, H, H / 2, seed, 4); s = noise(W, 4, max(3, W / 30), seed + 3, 3)[:1]; a = np.array(rgb(wall)[:3], np.float32)[None, None] * ((.72 + .45 * g) * (1 - .3 * step(s, .55, .85)))[..., None]; im = _im(a); d = ImageDraw.Draw(im); cw, ch = W / nx, H / ny; bw, bh = cw * fill_[0], ch * fill_[1]
    dk = lambda q: tuple(int(v * q) for v in rgb(wall)[:3]); glow = Image.new('RGB', (W, H)); gd = ImageDraw.Draw(glow); kinds = r.choice(3, nx, p=(.55, .25, .2)) if kind == 'flat' else [0] * nx; floor_on = r.random(ny) < lit * 1.1; P = [('#ffd08a', '#c07a34'), ('#ffb867', '#9a5524'), ('#f4e3b8', '#a08a58')]; Q = [('#d5ece6', '#6f9a94'), ('#bcd6ee', '#5a7ba0'), ('#e4f0dc', '#8ba384')]
    for j in range(ny):
        y = j * ch; d.rectangle((0, y, W, y + max(1, ch * .05)), fill=dk(1.35 if kind == 'flat' else .6)); d.rectangle((0, y + ch * .05, W, y + ch * .1), fill=dk(.6))
        for i in range(nx):
            x = i * cw + (cw - bw) / 2; y0 = y + (ch - bh) * .5; on = r.random() < (lit if kind != 'office' else (.85 if floor_on[j] else .06)); box = (x, y0, x + bw, y0 + bh)
            if kinds[i] == 1: box = (i * cw + cw * .08, y0 - ch * .06, i * cw + cw * .92, y0 + bh + ch * .12)
            d.rectangle([box[0] - k, box[1] - k, box[2] + k, box[3] + k], fill=dk(.45)); X0, Y0, X1, Y1 = box
            if on:
                c1, c2 = (P if r.random() < warm else Q)[r.integers(3)]; q = r.uniform(.45, 1.0) ** 1.3 * (.8 if kinds[i] == 1 else 1); n = max(2, int(Y1 - Y0))
                for t in range(n): f = t / n; c = tuple(int((p * (1 - f) + o * f) * q) for p, o in zip(rgb(c1)[:3], rgb(c2)[:3])); d.line((X0, Y0 + t, X1, Y0 + t), fill=c)
                gd.rectangle(box, fill=tuple(int(v * q * .5) for v in rgb(c1)[:3]))
                if r.random() < .6: z = r.uniform(.15, .45) * (X1 - X0); e = r.random() < .5; d.rectangle((X0, Y0, X0 + z, Y1) if e else (X1 - z, Y0, X1, Y1), fill=tuple(int(v * q * .5) for v in rgb(c2)[:3]))
            else: b = r.uniform(.5, 1.5); d.rectangle(box, fill=tuple(int(v * b) for v in (14, 19, 27))); d.polygon([(X0, Y0), (X0 + (X1 - X0) * .5, Y0), (X0, Y1)], fill=tuple(int(v * b) for v in (22, 29, 40)))
            if on and kinds[i] == 1: # deep room behind the balcony: ceiling lamp, cupboard, curtain folds
                for t in np.linspace(X0, X1, 9)[1:-1]: r.random() < .55 and d.line((t, Y0, t, Y1), fill=tuple(int(v * q * r.uniform(.45, .8)) for v in rgb(c2)[:3]), width=int(r.integers(1, 5)))
                d.rectangle((X0 + (X1 - X0) * .55, Y0 + (Y1 - Y0) * .35, X0 + (X1 - X0) * .8, Y1), fill=tuple(int(v * q * .4) for v in rgb(c2)[:3]))
            for t in ((.25, .5, .75) if kinds[i] == 1 else (.5,) if kind != 'tower' else ()): d.line((X0 + (X1 - X0) * t, Y0, X0 + (X1 - X0) * t, Y1), fill=dk(.45), width=k)
            if kind == 'flat':
                if kinds[i] == 1: d.rectangle((X0 - k, Y1 - (Y1 - Y0) * .32, X1 + k, Y1 + k), fill=dk(1.15)); d.line((X0 - k, Y1 - (Y1 - Y0) * .34, X1 + k, Y1 - (Y1 - Y0) * .34), fill=dk(1.9), width=k)
                elif kinds[i] == 2: # cage of bars
                    for t in np.linspace(X0, X1, 7): d.line((t, Y0, t, Y1 + k), fill=dk(.7), width=1)
                    d.rectangle((X0 - k, Y1, X1 + k, Y1 + k * 2), fill=dk(1.4))
                if r.random() < .4: q = cw * .2; d.rectangle((X1 - q, Y1 + k * 2, X1 + q * .2, Y1 + k * 2 + q * .8), fill=(96, 102, 104)); d.rectangle((X1 - q * .85, Y1 + k * 2 + q * .15, X1 - q * .3, Y1 + k * 2 + q * .65), fill=(42, 46, 50))
        if kind == 'tower' and j % 8 == 7: d.rectangle((0, y, W, y + ch), fill=dk(.7))
    if kind == 'tower': [d.rectangle((W * x - cw * .12, 0, W * x + cw * .12, H), fill=dk(1.25)) for x in np.linspace(0, 1, max(3, nx // 3 + 1))]
    a = _a(im) + _a(blur(glow, cw * .5)) * .5; a = a * (.8 + .25 * Y[..., None]) + (step(Y, .35, 1.1) * foot)[..., None] * np.array([54, 30, 13]) * (.6 + .6 * g)[..., None]; return _im(a).resize((w, h), Image.LANCZOS)

# ---------- billboard
def billboard(w, h):
    """收滿滿開發: a smile over the whole board"""
    k = 2; W, H = w * k, h * k; im = fill(W, H, '#1d4f49>#14332f').convert('RGB'); d = ImageDraw.Draw(im)
    for i in range(-8, 40): d.polygon([(W * .8, H * .42)] + [(W * .8 + W * 1.4 * math.cos(a), H * .42 + W * 1.4 * math.sin(a)) for a in (i * .1745, i * .1745 + .087)], fill=(38, 92, 80))
    cx, cy, s = W * .815, H * .43, H * .335; d.ellipse((cx - s, cy - s, cx + s, cy + s), fill=rgb('#dcb44c'), outline=rgb('#7a4a10'), width=round(s * .05))
    for e in (-1, 1): d.arc((cx + e * s * .42 - s * .2, cy - s * .42, cx + e * s * .42 + s * .2, cy + s * .02), 185, 355, fill=rgb('#3a2208'), width=round(s * .1))
    d.chord((cx - s * .68, cy - s * .5, cx + s * .68, cy + s * .72), 8, 172, fill=rgb('#5c1712')); d.chord((cx - s * .62, cy - s * .38, cx + s * .62, cy + s * .52), 11, 169, fill=rgb('#f8f4e6'))
    for t in np.linspace(-.42, .42, 6): d.line((cx + s * t, cy + s * .1, cx + s * t, cy + s * .5), fill=rgb('#b9ad8c'), width=round(s * .02))
    d.polygon([(cx + s * .1, cy + s * .17), (cx + s * .25, cy + s * .17), (cx + s * .25, cy + s * .46), (cx + s * .1, cy + s * .49)], fill=rgb('#d99a1c'))
    write(im, '收滿滿開發', (W * .035, H * .08, W * .64, H * .56), '#ffe9a8', stroke='#0a2c27', sw=.05); write(im, '笑一個，明天就搬！', (W * .04, H * .57, W * .63, H * .75), '#ffffff', 'text', 800); d.rectangle((0, H * .81, W, H), fill=rgb('#9c3226')); write(im, '老崙市場改建案・即將動工', (W * .03, H * .83, W * .6, H * .98), '#fff3d4', 'text', 800, align='l'); write(im, '笑納專線 滿滿滿滿', (W * .66, H * .845, W * .98, H * .97), '#ffd95e', 'text', 700, align='r')
    x, y = np.arange(W)[None], np.arange(H)[:, None]; a = _a(im); a *= (1 - .3 * ((x % round(W / 6) < 3) | (y % round(H / 3) < 3)))[..., None]; return grime(_im(a).resize((w, h), Image.LANCZOS), .45, 5)

# ---------- signs
def arrow(w, h, bg='#1e5fa0', fg='#f3f1e6', flip=False, text=''):
    im = fill(w, h, bg).convert('RGB'); d = ImageDraw.Draw(im); s = h; x0, x1 = h * .16, w - h * .16; q = (x1 - x0) if not text else h * .95; p = [(x0, .5), (x0 + h * .34, .16), (x0 + h * .34, .36), (x0 + q, .36), (x0 + q, .64), (x0 + h * .34, .64), (x0 + h * .34, .84)]; d.rounded_rectangle((h * .04, h * .04, w - h * .04, h - h * .04), h * .08, outline=rgb(fg), width=max(2, round(h * .03))); P = [(x, y * h) for x, y in p]
    d.polygon([(w - x, y) for x, y in P] if flip else P, fill=rgb(fg)); text and write(im, text, (h * .2 if flip else x0 + q + h * .15, h * .16, w - x0 - q - h * .15 if flip else w - h * .2, h * .84), fg, 'text', 800); return grime(im, .6, w % 97)
def notice(w, h):
    """the end of the lease, pasted on the door and under the wiper"""
    im = fill(w, h, '#efe9d8').convert('RGB'); d = ImageDraw.Draw(im); d.rectangle((w * .04, h * .03, w * .96, h * .97), outline=rgb('#b8322a'), width=max(1, w // 60)); write(im, '公告', (w * .2, h * .06, w * .8, h * .24), '#b8322a')
    for i, t in enumerate(('本塔租約今日到期', '車輛請於午夜前移離', '逾時視同廢棄物', '收滿滿開發　敬啟')): write(im, t, (w * .1, h * (.29 + i * .13), w * .9, h * (.39 + i * .13)), '#2a2622', 'text', 700, align='l' if i < 3 else 'r')
    d.ellipse((w * .6, h * .78, w * .84, h * .78 + w * .24), outline=(190, 50, 40), width=max(1, w // 50)); return grime(im, .5, 8)
def slip(w, h):
    im = fill(w, h, '#f4e9a0').convert('RGB'); write(im, '停車單', (w * .06, h * .06, w * .94, h * .34), '#b8322a'); d = ImageDraw.Draw(im); [d.line((w * .1, h * y, w * (.9 - .2 * (i % 2)), h * y), fill=(90, 84, 70), width=max(1, h // 40)) for i, y in enumerate((.46, .57, .68))]; write(im, '月租滿', (w * .3, h * .74, w * .94, h * .94), '#2a2622', 'text', 800); return grime(im, .4, 4)
def runs(w, h, seed=1, a=.7, color='#14171a'):
    """rain running down a parapet from under its coping: long dark tongues"""
    x = noise(w, 4, max(4, w / 9), seed, 5)[:1]; y = np.linspace(0, 1, h)[:, None]; f = noise(w, h, h / 5, seed + 1, 4); v = step(x, .3, .75) * (1 - step(y / (.3 + 1.1 * x), .5, 1.15)) * (.55 + .6 * f); e = step(np.minimum(np.arange(w), np.arange(w)[::-1])[None] / w, 0, .06); o = np.zeros((h, w, 4), np.uint8); o[..., :3] = rgb(color); o[..., 3] = np.clip(v * e * a * 255, 0, 255); return Image.fromarray(o)

def worn(w, h, seed=1, a=.85, color='#c9c9c0', wear=.6):
    """stripe of road paint, rubbed off in patches (decals.paint_line takes minutes for long thin ones)"""
    n = noise(w, h, max(8, h * 6), seed, 6); f = noise(w, h, 5, seed + 1, 2); e = step(np.minimum(np.arange(h), np.arange(h)[::-1])[:, None] + f * 2, 0, 2.5); o = np.zeros((h, w, 4), np.uint8); o[..., :3] = tri(color, '#8d8d86', n)[..., :]; o[..., 3] = np.clip((1 - step(n * .7 + f * .3, 1 - wear, 1.16 - wear)) * e * a * 255, 0, 255); return Image.fromarray(o)

def road(w, h, text, color='#bdb18c', seed=1, a=.72, wear=.45):
    """large lettering on the deck, worn through to the concrete where the wheels go"""
    t = Image.new('RGB', (w, h)); write(t, text, (w * .02, h * .02, w * .98, h * .98)); t = _a(t)[..., 0] / 255; n = noise(w, h, w / 3, seed, 6) * .5 + noise(w, h, w / 14, seed + 1, 5) * .3 + noise(w, h, 5, seed + 2, 2) * .2; k = 1 - step(n, 1 - wear - .03, 1 - wear + .03) * .9; o = np.zeros((h, w, 4), np.uint8); o[..., :3] = tri(color, '#7d7a6c', noise(w, h, w / 5, seed + 5, 4)); o[..., 3] = np.clip(t * k * a * (.75 + .5 * n) * 255, 0, 255); return Image.fromarray(o)

# ---------- the deck: 20 x 20 m, y down is towards the crowd side
def deck(w, h, size=20.0):
    m = w / size; im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); r = R(5); at = lambda x, y: (round((x + size / 2) * m), round((y + size / 2) * m))
    def put(p, x, y, rot=0): p = p.rotate(rot, Image.BICUBIC, True) if rot else p; c = at(x, y); q = Image.new('RGBA', (w, h), (0, 0, 0, 0)); q.paste(p, (c[0] - p.width // 2, c[1] - p.height // 2)); im.alpha_composite(q)
    def px(v): return max(4, round(v * m))
    n = noise(w, h, w / 7, 2, 6); f = noise(w, h, w / 50, 3, 4); a = np.zeros((h, w, 4), np.uint8); a[..., :3] = (30, 33, 38); a[..., 3] = step(n * .75 + f * .25, .5, .78) * 105; im.alpha_composite(Image.fromarray(a)) # old damp, tyre dirt
    a[..., :3] = (150, 152, 150); a[..., 3] = step(noise(w, h, w / 9, 12, 6) * .7 + f * .3, .6, .8) * 46; im.alpha_composite(Image.fromarray(a)) # lime
    J = Image.new('L', (w, h)); T = Image.new('L', (w, h)); d, t = ImageDraw.Draw(J), ImageDraw.Draw(T) # expansion joints, some sealed with tar
    for k, c in enumerate((-7.6, -3.9, -.35, 3.4, 7.2)):
        for v in (0, 1):
            c2 = c + (.9 if v else 0); q = np.linspace(-10, 10, 120); wob = np.cumsum(r.normal(0, .006, 120)); P = [at(c2, z) if v else at(z, c2) for z in q]; d.line(P, fill=255, width=max(2, round(.018 * m)))
            if (k + v) % 2: t.line([at(c2 + o, z) if v else at(z, c2 + o) for z, o in zip(q, wob)], fill=235, width=round(.075 * m)); [t.ellipse([*at(*( (c2 + o - .06, z - .05) if v else (z - .05, c2 + o - .06))), *at(*((c2 + o + .06, z + .06) if v else (z + .06, c2 + o + .06)))], fill=235) for z, o in zip(q[::5], wob[::5]) if r.random() < .5]
    for c, M in (('#1b1d20', J), ('#101215', T)): q = Image.new('RGBA', (w, h), rgb(c, 0)); q.putalpha(blur(M, 1)); im.alpha_composite(q)
    put(D.patch(px(1.7), px(1.25), 3, .8, '#54575a', '#121315', '#6c6f70'), 3.3, 1.5, 4); put(D.patch(px(1.1), px(1.5), 8, .75, '#4c5054', '#121315', '#666a6c'), -5.6, -2.2)
    line = lambda l, s, w_=.11: worn(px(l), px(w_), s)
    for i, x in enumerate((-8.75, -6.25, -3.75, -1.25, 1.25, 3.75, 6.25)): put(line(4.7, i + 1), x, -3.7, 90); put(line(4.6, i + 20), x, 5.1, 90)
    put(line(9, 50), -5.0, -6.05); put(line(9, 51), 3.8, -6.05)
    for i, x in enumerate((-7.5, -5, -2.5, 0, 2.5, 5)): put(lettering(px(.95), px(.52), str(61 + i), '#cfcfc6', .74, i + 2, wear=.75), x, -1.62); put(lettering(px(.95), px(.52), str(72 + i), '#cfcfc6', .7, i + 9, wear=.75), x, 3.1)
    put(road(px(1.3), px(1.6), '月', seed=9, wear=.37), -.95, .7); put(road(px(1.3), px(1.6), '租', seed=16, wear=.4), 0.95, .7)
    for x, y, l, g, s in ((-3.1, .1, 4.6, 8, 1), (2.2, -1.2, 5.2, -14, 5), (.6, 2.7, 6, 3, 9), (5.6, .5, 4, 70, 4)): put(D.tyre_marks(px(l), px(1.5), s, .7), x, y, g)
    for x, y, s in ((-2.3, -2.4, 1), (3.0, -2.9, 2), (4.1, .2, 3), (-4.2, 2.0, 6)): put(D.oil_spot(px(1.0), px(1.0), s, .75), x, y)
    for x, y, s, g in ((-1.9, 1.9, 2, 20), (3.9, -.6, 5, 100), (-4.6, -.4, 7, 60)): put(D.floor_crack(px(2.4), px(1.6), s, .8), x, y, g)
    for x, y, g in ((-3.95, 1.15, 0), (4.45, -3.05, 90), (-8.8, -5.2, 0)): put(D.drain(px(.62), px(.3), 2), x, y, g)
    put(D.gum_spots(px(6), px(4), 3, .6, 40), .4, .3); return im
