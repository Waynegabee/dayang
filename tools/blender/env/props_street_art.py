"""Pictures of props_street.py. Every <arena>_art.py that uses those props needs `from props_street_art import *`."""
from atlas import *
_a = lambda im: np.asarray(im.convert('RGB'), np.float32)
def _im(a): return Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8))
def lit_room(w, h, seed=0, tone='warm'):
    """what one sees of a lit room through a window: lamp, wall, cupboard, curtains with folds. tone: warm, cold (tube light), tv"""
    r = np.random.default_rng(seed + 5); top, low, cloth = {'warm': ('#ffd694', '#a8682e', '#e8a860'), 'cold': ('#dff0e2', '#6f8f86', '#b9d0c4'), 'tv': ('#5f86b8', '#1c2a44', '#38527c')}[tone]; im = fill(w, h, f'{top}>{low}').convert('RGB'); d = ImageDraw.Draw(im); q = lambda c, k: tuple(int(v * k) for v in rgb(c)[:3]); y0 = h * .9
    x = w * r.uniform(.3, .55); d.rectangle((x, h * r.uniform(.3, .45), x + w * .26, h), fill=q(low, .62)); d.line((x + w * .13, h * .45, x + w * .13, h), fill=q(low, .4), width=max(1, w // 120)); d.rectangle((x + w * .3, h * .22, x + w * .42, h * .42), fill=q(low, .8), outline=q(low, .45), width=max(1, w // 90)); d.rectangle((x + w * .02, h * .3 - h * .06, x + w * .12, h * .42), fill=q(cloth, .55))
    im = im.filter(ImageFilter.GaussianBlur(max(1, w / 110))); a = _a(im); X, Y = np.meshgrid(np.linspace(0, 1, w), np.linspace(0, 1, h)); lx = r.uniform(.35, .65); a *= (.62 + 1.0 * np.exp(-(((X - lx) / .33) ** 2 + ((Y - .12) / .38) ** 2)))[..., None]
    open_ = r.uniform(.12, .5) if r.random() < .75 else .02; side = r.random(); l, m = (.5 - open_ / 2, .5 + open_ / 2) if side < .5 else (.04, .04 + open_ * 1.3); edge = .012 * np.sin(Y * 5 + seed); on = (X < l + edge) | (X > m - edge); f = noise(w, 2, max(3, w / 16), seed, 2)[:1]; fold = .55 + .75 * f + .12 * np.sin(X * 95 + f * 9); c = np.array(rgb(cloth)[:3], np.float32) * (.5 + .55 * np.exp(-((X - lx) / .5) ** 2) * (1.05 - .55 * Y))[..., None] * fold[..., None]
    if seed % 3 == 1: s = (np.sin(X * 60 + np.sin(Y * 40) * .7) * np.sin(Y * 46 + seed) > .72)[..., None]; c = c * (1 - .35 * s)
    a = np.where(on[..., None], c, a); a *= (1 - .35 * np.exp(-np.minimum(np.abs(X - l), np.abs(X - m)) * 60) * ~on)[..., None]; return _im(a)
def meter(w, h, seed=0):
    """dial of an electricity meter, round"""
    im = fill(w, h, '#d9d8cf').convert('RGB'); d = ImageDraw.Draw(im); r = np.random.default_rng(seed); d.rectangle((w * .2, h * .22, w * .8, h * .4), fill=(24, 24, 26)); write(im, f'{int(r.integers(1000, 99999)):05d}', (w * .22, h * .23, w * .78, h * .39), '#f2f0e6', 'text', 700); d.rectangle((w * .18, h * .56, w * .82, h * .62), fill=(40, 40, 42)); d.rectangle((w * .4, h * .565, w * .52, h * .615), fill=(190, 40, 30)); write(im, 'kWh', (w * .35, h * .43, w * .65, h * .53), '#2a2622', 'text'); write(im, '單相三線 110V', (w * .24, h * .66, w * .76, h * .75), '#2a2622', 'text', 500); return grime(im, .3, seed, False)
def ac_label(w, h):
    im = fill(w, h, '#e7e8e3').convert('RGB'); d = ImageDraw.Draw(im); write(im, '北川冷氣', (w * .08, h * .08, w * .92, h * .42), '#22507e'); [d.rectangle((w * .08, h * y, w * (.5 + .4 * ((i * 7) % 5) / 5), h * (y + .035)), fill=(120, 122, 120)) for i, y in enumerate((.5, .58, .66, .74, .82, .9))]; return grime(im, .3, 3, False)
def garment_tee(w, h, text='', bg='#d9d6cc', fg='#b8322a'):
    im = fill(w, h, bg).convert('RGB'); text and write(im, text, (w * .3, h * .3, w * .7, h * .5), fg); return im
def fish_skin(w, h, kind=0, top=(), bot=(), xs=()):
    """side view of a fish, head left; the body between the curves top and bot (0..1 of the height), everything outside is fin"""
    r = np.random.default_rng(kind); X, Y = np.meshgrid(np.linspace(0, 1, w), np.linspace(1, 0, h)); t, b = np.interp(X, xs, top), np.interp(X, xs, bot); v = np.clip((Y - b) / np.maximum(t - b, .02), 0, 1); C = lambda *c: np.array([rgb(q)[:3] for q in c], np.float32); n = noise(w, h, h / 5, kind, 4)[..., None]
    back, side, belly, fin = [C('#1d2c40', '#6d7f8c', '#dfe3e2', '#2b3540'), C('#c4503c', '#e59a84', '#f4e2d8', '#d8624a'), C('#2a5560', '#9db7b4', '#eef0ea', '#6f7f78'), C('#b98a80', '#e2cbc2', '#efe4de', '#c79a90')][kind]
    s = step(v, *((.4, .58) if kind == 0 else (.5, .72)))[..., None]; q = step(v, .05, .5)[..., None]; a = belly * (1 - q) + side * q; a = a * (1 - s) + back * s; a *= .84 + .3 * n
    if kind == 2: st = (np.sin(X * 70 + 2.2 * np.sin(Y * 34)) > .1) * step(v, .55, .66); a = a * (1 - .62 * st[..., None])
    if kind == 1: sc = np.sin(X * w * .42 + (np.round(Y * h * .2) % 2) * 3.1) * np.sin(Y * h * .63); a *= (1 - .1 * step(sc, .1, .9))[..., None]; a = np.where((noise(w, h, 7, 3, 1) > .8)[..., None] & (v[..., None] > .4), a * .5 + np.array([110, 160, 210]) * .5, a)
    if kind == 3: a = np.where((noise(w, h, 5, 9, 1) > .74)[..., None], a * [.72, .52, .5], a)
    ray = .72 + .3 * (np.sin((Y * 1.2 + X * .8) * h * .5) > 0); f = fin * ray[..., None]; body = ((Y < t + .012) & (Y > b - .012))[..., None]; a = np.where(body, a, f); im = _im(a); d = ImageDraw.Draw(im)
    if kind < 3:
        gx = [.25, .27, .24][kind]; mid = (np.interp(gx, xs, top) + np.interp(gx, xs, bot)) / 2; hh = (np.interp(gx, xs, top) - np.interp(gx, xs, bot)); d.arc((w * (gx - .11), h * (1 - mid - hh * .42), w * gx, h * (1 - mid + hh * .4)), -80, 80, fill=tuple(int(c * .55) for c in side), width=max(2, w // 110)); ex, ey = w * [.1, .13, .1][kind], h * (1 - np.interp(.1, xs, bot) - (np.interp(.1, xs, top) - np.interp(.1, xs, bot)) * .6); e = h * [.05, .055, .07][kind]; d.ellipse((ex - e, ey - e, ex + e, ey + e), fill=(214, 208, 180)); d.ellipse((ex - e * .6, ey - e * .6, ex + e * .6, ey + e * .6), fill=(12, 14, 18)); d.line((0, h * (1 - np.interp(0, xs, bot) - .03), w * .045, h * (1 - np.interp(.045, xs, bot) - .03)), fill=tuple(int(c * .4) for c in side), width=max(2, h // 60))
    else: e = h * .06; d.ellipse((w * .3 - e, h * .5 - e, w * .3 + e, h * .5 + e), fill=(20, 22, 28))
    return im
def leaf(w, h, kind='oval', seed=0):
    """one leaf or twig on a transparent ground, stalk at the lower edge: oval, heart, blade, stripe, twig, bloom, frond, herb"""
    r = np.random.default_rng(seed + 40); S_ = 2; W, H = w * S_, h * S_; m = Image.new('L', (W, H)); d = ImageDraw.Draw(m); col = Image.new('RGB', (W, H), {'bloom': (120, 60, 70), 'stripe': (96, 124, 62)}.get(kind, (62, 104, 48))); c = ImageDraw.Draw(col); G = lambda: (int(r.integers(48, 92)), int(r.integers(98, 140)), int(r.integers(38, 66)))
    def one(x, y, a, L, B, g, heart=0, rib=True):
        """leaf with base x, y, direction a, length L, half width B"""
        u, v = (math.sin(a), -math.cos(a)), (math.cos(a), math.sin(a)); t = np.linspace(0, 1, 13); f = np.sin(np.pi * t ** (.62 if not heart else .45)) ** .85 * B; ln = lambda s: [(x + u[0] * (q * L - heart * L * .16 * (1 - q) ** 3 * (k > B * .15)) + v[0] * k * s, y + u[1] * (q * L - heart * L * .16 * (1 - q) ** 3 * (k > B * .15)) + v[1] * k * s) for q, k in zip(t, f)]; p = ln(1) + ln(-1)[::-1]; d.polygon(p, fill=255); c.polygon(p, fill=g); h1 = ln(1) + [(x + u[0] * L, y + u[1] * L), (x, y)]; c.polygon(h1, fill=tuple(int(q * .84) for q in g)); lt = tuple(min(255, int(q * 1.4 + 14)) for q in g)
        if rib:
            c.line((x, y, x + u[0] * L, y + u[1] * L), fill=lt, width=max(1, round(L * .018)))
            for q in np.linspace(.15, .8, 6):
                for s in (-1, 1): k = math.sin(math.pi * q ** .62) * B * .85; c.line((x + u[0] * q * L, y + u[1] * q * L, x + u[0] * (q + .14) * L + v[0] * k * s, y + u[1] * (q + .14) * L + v[1] * k * s), fill=lt, width=max(1, round(L * .008)))
    if kind == 'oval': one(W / 2, H * .99, 0, H * .97, W * .46, (66, 118, 52))
    elif kind == 'heart': one(W / 2, H * .84, 0, H * .82, W * .47, (74, 132, 56), 1)
    elif kind == 'blade': d.polygon([(W * .2, H), (W * .12, H * .5), (W * .5, 0), (W * .88, H * .5), (W * .8, H)], fill=255); g = np.linspace(0, 1, H)[:, None, None]; col = _im(np.broadcast_to(np.array([66, 128, 52]) * (1 - g ** 3) + np.array([214, 224, 190]) * g ** 3, (H, W, 3)) * (.85 + .3 * (np.linspace(-1, 1, W)[None, :, None] > 0) * .5))
    elif kind == 'stripe': d.polygon([(W * .28, H), (W * .06, H * .55), (W * .16, H * .2), (W * .5, 0), (W * .84, H * .2), (W * .94, H * .55), (W * .72, H)], fill=255); X = np.abs(np.linspace(-1, 1, W))[None]; n = noise(W, H, H / 14, seed, 3); a = np.where((n > .5)[..., None], np.array([52, 92, 50.]), np.array([112, 146, 96.])); col = _im(np.where((X > .66)[..., None], np.array([206, 196, 104.]), a))
    elif kind == 'frond':
        for i in range(15): q = i / 15; [one(W / 2, H * (.96 - q * .8), s * (1.25 - q * .8), W * .5 * (1 - .55 * q), W * .055, G(), rib=False) for s in (-1, 1)]
        d.line((W / 2, H, W / 2, H * .06), fill=255, width=max(2, W // 60)); c.line((W / 2, H, W / 2, H * .06), fill=(120, 140, 70), width=max(2, W // 60))
    else:
        n = {'twig': 26, 'bloom': 85, 'herb': 26}[kind]; d.line((W / 2, H, W * .5, H * .15), fill=255, width=max(2, W // 45)); c.line((W / 2, H, W * .5, H * .15), fill=(92, 80, 52), width=max(2, W // 45))
        for i in range(n):
            q = i / n; x, y = W * (.5 + r.uniform(-.24, .24) * (1.1 - q * .7) * (1.45 if kind == 'bloom' else 1)), H * (.9 - q * (.68 if kind != 'bloom' else .8) + r.uniform(-.04, .04)); a = math.atan2(x - W / 2, H * .3) * 1.8 + r.uniform(-.7, .7); d.line((W / 2, y + H * .08, x, y), fill=255, width=max(2, W // 70)); g = G()
            if kind == 'bloom' and r.random() < .45 + .5 * q: g = tuple(int(v * r.uniform(.8, 1.08)) for v in (232, 58, 138))
            one(x, y, a, H * (r.uniform(.15, .22) if kind != 'bloom' else r.uniform(.07, .11)), W * {'herb': .045, 'bloom': .04}.get(kind, .065), g, rib=kind == 'twig')
    a = _a(col) * (.8 + .4 * noise(W, H, H / 6, seed, 3)[..., None]); o = _im(a).resize((w, h), Image.LANCZOS).convert('RGBA'); o.putalpha(m.resize((w, h), Image.LANCZOS)); return o
def tank_back(w, h, seed=0):
    """light in a tank full of water: bright above, blue-green, bubbles"""
    im = fill(w, h, '#9ff0dc>#0f5a68').convert('RGB'); r = np.random.default_rng(seed); n = noise(w, h, h / 3, seed, 4); X, Y = np.meshgrid(np.linspace(0, 1, w), np.linspace(0, 1, h)); a = _a(im) * (.75 + .5 * n)[..., None]; c = np.abs(np.sin(X * 26 + 3 * n + np.sin(Y * 9) * 1.2)) ** 6 * (1 - Y) * .35; a += c[..., None] * [190, 240, 220]; a *= (1 - .5 * step(Y, .86, .97) * (.6 + .6 * noise(w, h, h / 14, seed + 1, 2)))[..., None]; im = _im(a); d = ImageDraw.Draw(im)
    for _ in range(90): x = w * (.82 + r.normal() * .03); y = h * r.random(); q = r.uniform(.6, 1) * h * .012; d.ellipse((x - q, y - q, x + q, y + q), outline=(214, 252, 240), width=max(1, round(q * .4)))
    return im
def dial(w, h, top=100):
    """round face of a spring scale"""
    im = fill(w, h, '#eeece2').convert('RGB'); d = ImageDraw.Draw(im); c, R = (w / 2, h / 2), min(w, h) * .46
    for i in range(100): a = i / 100 * TAU_; k = .82 if i % 10 == 0 else .88 if i % 5 == 0 else .92; d.line((c[0] + math.sin(a) * R, c[1] - math.cos(a) * R, c[0] + math.sin(a) * R * k, c[1] - math.cos(a) * R * k), fill=(30, 30, 32), width=max(1, w // (90 if i % 10 == 0 else 200)))
    for i in range(10): a = i / 10 * TAU_; x, y = c[0] + math.sin(a) * R * .68, c[1] - math.cos(a) * R * .68; q = R * .14; write(im, str(i * top // 10), (x - q, y - q * .8, x + q, y + q * .8), '#1c1c1e', 'text', 700)
    write(im, '公斤', (c[0] - R * .2, c[1] + R * .2, c[0] + R * .2, c[1] + R * .4), '#b8322a', 'text', 700); d.line((c[0] - R * .05, c[1] + R * .2, c[0] + R * .1, c[1] - R * .8), fill=(190, 40, 30), width=max(2, w // 60)); d.ellipse((c[0] - R * .07, c[1] - R * .07, c[0] + R * .07, c[1] + R * .07), fill=(30, 30, 32)); return grime(im, .35, 4, False)
TAU_ = 2 * math.pi
def digits(w, h, s='12.35', fg='#ff4a2a', bg='#140808'): im = fill(w, h, bg).convert('RGB'); return write(im, s, (w * .08, h * .12, w * .92, h * .88), fg, 'text', 800)
def menu(w, h, title='今日菜單', items=(), bg='#23382f', fg='#f0e8d0', accent='#e8b23a'):
    """price list: items = [[name, price], ...]"""
    im = fill(w, h, bg).convert('RGB'); d = ImageDraw.Draw(im); write(im, title, (w * .08, h * .03, w * .92, h * .15), accent); d.line((w * .08, h * .165, w * .92, h * .165), fill=rgb(accent), width=max(2, h // 160)); n = max(1, len(items)); q = h * .8 / n
    for i, (a, b) in enumerate(items): y = h * .185 + i * q; write(im, a, (w * .08, y + q * .14, w * .66, y + q * .86), fg, 'text', 700, align='l'); write(im, str(b), (w * .7, y + q * .14, w * .92, y + q * .86), accent, 'text', 800, align='r'); d.line((w * .08, y + q, w * .92, y + q), fill=tuple(int(v * .5 + u * .5) for v, u in zip(rgb(bg), rgb(fg))), width=1)
    return grime(im, .3, 6)
def newsprint(w, h, seed=0):
    im = fill(w, h, '#d9d4c4').convert('RGB'); d = ImageDraw.Draw(im); r = np.random.default_rng(seed); write(im, ['夜市改建案延宕', '颱風外圍環流接近', '老市場最後一夜'][seed % 3], (w * .06, h * .05, w * .94, h * .2), '#1e1c1a'); d.rectangle((w * .06, h * .25, w * .5, h * .55), fill=(120, 116, 108)); d.rectangle((w * .1, h * .4, w * .46, h * .55), fill=(74, 72, 68))
    for x0, x1, y0 in ((.55, .94, .25), (.06, .32, .6), (.37, .63, .6), (.68, .94, .6)):
        for y in np.arange(y0, .95, .022): d.line((w * x0, h * y, w * (x1 - r.uniform(0, .05)), h * y), fill=(118, 114, 106), width=max(1, h // 130))
    return grime(im, .4, seed, False)
