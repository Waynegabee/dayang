"""Pictures of the arena night 夜市尾巷 (all names invented)."""
from atlas import *
import decals as D
def _put(im, p, cx, cy, turn=0):
    if turn: p = p.rotate(turn, Image.BICUBIC, True)
    im.alpha_composite(p, (max(0, round(cx - p.width / 2)), max(0, round(cy - p.height / 2))))
def ground(w, h, seed=0):
    """16 x 16 m seen from above, crowd side at the bottom: patches, drain, worn 慢, grease in front of the stall"""
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); q = w / 16; P = lambda x, y: ((x + 8) * q, (8 - y) * q); px = lambda a: max(4, round(a * q))
    def lay(fn, ww, hh, x, y, turn=0, **k): _put(im, getattr(D, fn)(px(ww), px(hh), **k), *P(x, y), turn)
    lay('patch', 3.2, 1.5, -2.9, .9, 4, seed=4, a=.6); lay('patch', 1.5, 4.6, 3.3, -1.2, -3, seed=9, a=.55); lay('patch', 5.4, .7, 1.2, -4.6, 2, seed=12, a=.6); lay('patch', 1.2, 1.1, -5.9, -2.2, 8, seed=15, a=.6)
    big = lettering(px(1.3), px(1.9), '慢', '#a5a297', .62, 5, wear=.45, kind='text'); k = np.asarray(big).astype(np.float32); W, H = big.size; g = np.random.default_rng(3).random((H, W)); k[..., 3] *= (1 - .85 * step(noise(W, H, W / 3, 31, 5) + .22 * noise(W, H, 5, 32, 2), .5, .74)) * (.5 + .5 * step(g + noise(W, H, 6, 33, 2), .55, 1.05)); _put(im, Image.fromarray(k.clip(0, 255).astype(np.uint8)), *P(.1, -.35), 1.5)
    for y, a, s in ((-3.05, .5, 3), (2.7, .32, 6)): [lay('paint_line', .66, .13, x, y, 0, seed=s + i % 4, a=a, wear=.8) for i, x in enumerate(np.arange(-5, 5.1, .65))]
    for i, x in enumerate(np.arange(-7.3, 7.6, 1.02)): lay('drain', .96, .3, x, 3.17, 0, seed=i % 5 + 1)
    lay('manhole', .74, .74, 1.95, -1.75, 20, seed=2); lay('manhole', .5, .5, -3.7, -2.35, 5, seed=5)
    for i, (x, y, s, a) in enumerate(((-.9, 2.5, 1.5, .8), (.35, 2.65, 1.7, .75), (-.2, 2.05, 1.1, .5), (4.0, 2.4, 1.2, .5), (-3.4, 2.5, 1.4, .5))): lay('oil_spot', s, s * .8, x, y, i * 40, seed=i + 2, a=a, shine=.12)
    for i, (x, y, s) in enumerate(((-2.2, -1.9, 1.7), (2.6, 1.6, 1.9), (-4.3, 1.5, 1.6), (4.6, -2.9, 1.8), (.7, 1.2, 1.3))): lay('puddle_edge', s, s * .7, x, y, i * 33, seed=i + 1, a=.55)
    for i, (x, y, l, t) in enumerate(((-1.4, .4, 3.4, 24), (3.9, .9, 2.8, -61), (-4.4, -.9, 2.6, 80), (1.1, -3.3, 3.2, -8))): lay('floor_crack', l, l * .4, x, y, t, seed=i + 3, a=.7, filler='#1a1a1a' if i % 2 else None)
    [lay('gum_spots', 1.7, 1.3, x, y, 0, seed=int(9 + x * 3 + y * 7) % 23, n=11, a=.6) for x in np.arange(-4, 4.1, 1.7) for y in np.arange(-2.4, 2.9, 1.4)]; lay('tyre_marks', 4.2, .9, -2.6, -.6, -14, seed=4, a=.35)
    return im
def sky(w, h, seed=2):
    """night sky all round, lit from below by the city, low clouds"""
    y = np.linspace(1, 0, h)[:, None]; n = noise(w, h, w / 7, seed, 6, True); m = noise(w, h, w / 20, seed + 1, 5, True); g = np.exp(-y / .2)[..., None]; c = np.array([26, 20, 44], np.float32) * (1 - .45 * y[..., None]) + np.array([92, 44, 58], np.float32) * g; k = step(n * .7 + m * .3, .42, .75)[..., None]; c = c * (.86 + .1 * k) + np.array([46, 26, 40], np.float32) * k * (.25 + g)
    return Image.fromarray((c + np.random.default_rng(1).random((h, w, 1)) * 2).clip(0, 255).astype(np.uint8))
def _star(d, x, y, r, c, n=5, k=.45, a=-90): d.polygon([(x + math.cos(math.radians(a + i * 180 / n)) * r * (1 if i % 2 == 0 else k), y + math.sin(math.radians(a + i * 180 / n)) * r * (1 if i % 2 == 0 else k)) for i in range(2 * n)], fill=rgb(c))
def _bear(d, x, y, r, c, face='#2a2020', ear=1):
    for s in (-1, 1):
        if ear == 1: d.ellipse((x + s * r * .72 - r * .36, y - r * 1.02, x + s * r * .72 + r * .36, y - r * .3), fill=rgb(c))
        else: d.ellipse((x + s * r * .45 - r * .22, y - r * 1.9, x + s * r * .45 + r * .22, y - r * .4), fill=rgb(c))
    d.ellipse((x - r, y - r * .88, x + r, y + r * .88), fill=rgb(c)); [d.ellipse((x + s * r * .4 - r * .1, y - r * .2, x + s * r * .4 + r * .1, y + r * .02), fill=rgb(face)) for s in (-1, 1)]; d.ellipse((x - r * .3, y + r * .02, x + r * .3, y + r * .5), fill=rgb('#f3e9da')); d.ellipse((x - r * .1, y + r * .08, x + r * .1, y + r * .24), fill=rgb(face)); [d.ellipse((x + s * r * .68 - r * .15, y + r * .1, x + s * r * .68 + r * .15, y + r * .32), fill=rgb('#e88a8a')) for s in (-1, 1)]
def claw_front(w, h, bg='#1f8f88', fg='#f2e6b8', text='夾', seed=0):
    """lower front of a claw machine: rays, stars, a mascot, lettering"""
    im = fill(w * 2, h * 2, bg); W, H = im.size; d = ImageDraw.Draw(im); r = np.random.default_rng(seed); dark = tuple(int(v * .72) for v in rgb(bg)); cx, cy = W * .3, H * .5
    for i in range(12): a = i / 12 * 6.2832; d.polygon([(cx, cy), (cx + math.cos(a) * W, cy + math.sin(a) * W), (cx + math.cos(a + .26) * W, cy + math.sin(a + .26) * W)], fill=dark)
    for _ in range(9): _star(d, r.uniform(0, W), r.uniform(0, H), H * r.uniform(.03, .08), fg)
    _bear(d, cx, H * .56, H * .27, ('#e8c79a', '#f0e6e8', '#d8a86a')[seed % 3], ear=1 + seed % 2); write(im, text, (W * .02, H * .02, W * .6, H * .24), fg, stroke='#2a1a1e', sw=.09); return grime(im.resize((w, h), Image.LANCZOS), .55, seed + 3)
def claw_back(w, h, bg='#bfe6de', seed=0):
    """printed back wall inside the case: clouds, stars"""
    im = fill(w, h, bg); d = ImageDraw.Draw(im); r = np.random.default_rng(seed + 4); lite = tuple(min(255, int(v * 1.16)) for v in rgb(bg)); [d.ellipse((x - s, y - s * .6, x + s, y + s * .6), fill=lite) for x, y, s in zip(r.uniform(0, w, 14), r.uniform(0, h, 14), r.uniform(w * .05, w * .14, 14))]; [_star(d, r.uniform(0, w), r.uniform(0, h), w * .03, '#f0c040') for _ in range(10)]; return im
def claw_head(w, h, text='', bg='#1f8f88', fg='#fff3d0', seed=0):
    """lit head board with a chain of small lamps round it"""
    im = sign(w, h, '', bg, fg, wear=.1, lamp=.5).convert('RGB'); d = ImageDraw.Draw(im); b = h * .1
    for i in range(int(w / b / 1.6)): x = (i + .5) * w / int(w / b / 1.6); [d.ellipse((x - b * .32, y - b * .32, x + b * .32, y + b * .32), fill=(255, 240, 190)) for y in (b * .7, h - b * .7)]
    return write(im, text, (w * .07, h * .17, w * .93, h * .83), fg, stroke='#3a1420', sw=.07)
def banner(w, h, n=0):
    """printed cloth on the front of the cart"""
    im = fill(w, h, ('#8f2018', '#d8a22c')[n]); d = ImageDraw.Draw(im); d.rectangle((h * .04, h * .04, w - h * .04, h * .96), outline=rgb(('#e8b840', '#8f2018')[n]), width=max(2, h // 40))
    if n == 0: write(im, '現 炸 現 賣', (w * .08, h * .12, w * .92, h * .62), '#f2c14a', stroke='#4a0f0a', sw=.05); write(im, '起鍋灑九層塔　辣度可選', (w * .1, h * .68, w * .9, h * .86), '#f3e4c0', 'text', 700)
    else: [write(im, t, (w * (.06 + .31 * (i % 3)), h * (.12 + .4 * (i // 3)), w * (.32 + .31 * (i % 3)), h * (.48 + .4 * (i // 3))), '#8f2018') for i, t in enumerate(('雞排', '甜不辣', '魷魚', '四季豆', '米血', '百頁'))]
    return grime(im, .9, n + 5)
def rules(w, h, n=0):
    """sticker with the rules"""
    im = fill(w, h, '#efe9d6'); t = (('保夾金額', '290 元'), ('機台故障', '請洽台主'), ('請勿搖晃', '錄影中'))[n % 3]; ImageDraw.Draw(im).rectangle((0, 0, w, h * .3), fill=rgb('#a8281f')); write(im, t[0], (w * .06, h * .03, w * .94, h * .27), '#fff4d8', 'text', 800); write(im, t[1], (w * .06, h * .38, w * .94, h * .9), '#a8281f', 'text', 800); return grime(im, .4, n)
def bag(w, h, seed=0):
    """printed paper bag"""
    im = fill(w, h, '#c9a26a'); d = ImageDraw.Draw(im); d.rectangle((w * .08, h * .3, w * .92, h * .34), fill=rgb('#a8281f')); write(im, '鹽酥雞', (w * .1, h * .4, w * .9, h * .7), '#a8281f'); write(im, '趁熱吃', (w * .28, h * .74, w * .72, h * .86), '#7a2a1c', 'text', 700); return grime(im, .5, seed, False)
def fried(w, h, seed=0, kind=0):
    """what is left in a tray of the glass case"""
    r = np.random.default_rng(seed + kind * 9); im = fill(w, h, '#5f5e5a'); d = ImageDraw.Draw(im); C = (('#b8762e', '#8f5520', '#c98d44'), ('#6d7f3a', '#54682c', '#8a9850'), ('#d2b98a', '#b89c68', '#e0cda6'), ('#7a3b34', '#5e2a28', '#94554a'))[kind % 4]
    for _ in range(160): x, y, s = r.uniform(0, w), r.uniform(h * .1, h), min(w, h) * r.uniform(.05, .12); c = rgb(C[r.integers(3)]); p = [(x + math.cos(a) * s * r.uniform(.7, 1.2), y + math.sin(a) * s * r.uniform(.6, 1)) for a in np.linspace(0, 6.28, 8)[:-1]]; d.polygon([(u + s * .15, v + s * .3) for u, v in p], fill=tuple(int(q * .45) for q in c)); d.polygon(p, fill=c); d.ellipse((x - s * .4, y - s * .5, x + s * .2, y - s * .1), fill=tuple(min(255, int(q * 1.18)) for q in c))
    return im.filter(ImageFilter.GaussianBlur(max(.4, w / 300)))
def farwin(w, h, seed=0, tone='dark'):
    """window with frame, bars and what is behind it"""
    import props_street_art as Q; r = np.random.default_rng(seed); im = Q.lit_room(w, h, seed, tone).convert('RGB') if tone != 'dark' else fill(w, h, ('#0f1218>#1c2028', '#15131a>#241f24', '#0c1016>#161c22')[seed % 3]); d = ImageDraw.Draw(im); lit = tone != 'dark'; fr = (52, 50, 48) if lit else (88, 90, 90); g = (30, 28, 28) if lit else (52, 56, 54); b = max(2, w // 26)
    if not lit: d.polygon([(w * .05, 0), (w * .3, 0), (w * .12, h), (0, h)], fill=(30, 34, 42)); r.random() < .5 and d.rectangle((w * .5, 0, w, h * r.uniform(.3, 1)), fill=(40, 38, 40))
    [d.rectangle((x - b / 2, 0, x + b / 2, h), fill=fr) for x in (b / 2, w / 2, w - b / 2)]; [d.rectangle((0, y - b / 2, w, y + b / 2), fill=fr) for y in (b / 2, h - b / 2)]; n = 7; [d.line((w * i / n, 0, w * i / n, h), fill=g, width=max(1, w // 60)) for i in range(1, n)]; [d.line((0, h * y, w, h * y), fill=g, width=max(1, w // 60)) for y in ((.12, .5, .88) if seed % 2 else (.33, .66))]
    if seed % 3 == 0: [d.ellipse((w * (i + .1) / 4, h * .36, w * (i + .9) / 4, h * .64), outline=g, width=max(1, w // 60)) for i in range(4)]
    return im
def archsign(w, h):
    """board of the market's arch"""
    im = fill(w, h, '#c02a1c>#8a1a14'); d = ImageDraw.Draw(im); [d.rounded_rectangle((q, q, w - q, h - q), h * .1, outline=c, width=max(2, h // 40)) for q, c in ((h * .05, rgb('#ffc040')), (h * .1, rgb('#f0e0b0')))]; [_star(d, x, h * .5, h * .16, '#ffd060') for x in (w * .06, w * .94)]; [write(im, c, (w * (.13 + i * .19), h * .12, w * (.13 + i * .19) + w * .17, h * .88), '#fff0c0', stroke='#5a0f0c', sw=.05) for i, c in enumerate('月尾夜市')]; return im
def mailbox(w, h, no='12', seed=0):
    im = fill(w, h, ('#8d2f26', '#7f8a86', '#3d6b58')[seed % 3]); d = ImageDraw.Draw(im); d.rectangle((w * .15, h * .16, w * .85, h * .24), fill=(12, 12, 12)); write(im, no, (w * .3, h * .36, w * .7, h * .6), '#efe6cf', 'text', 800); d.rectangle((w * .44, h * .74, w * .56, h * .82), fill=(170, 160, 120)); return grime(im, .6, seed)

# pictures that did not change since the last run come from the temp folder: painting all of them takes minutes
import atlas as _A, hashlib, inspect, tempfile, time
_paint = _A.painter
def _cached(name):
    fn = _paint(name)
    def g(w, h, **k):
        src = inspect.getsource(fn) if fn.__module__ != 'night_art' else inspect.getsource(sys.modules['night_art']).split('# pictures that did not')[0]
        p = os.path.join(tempfile.gettempdir(), 'dayang_art'); os.makedirs(p, exist_ok=True); p = os.path.join(p, hashlib.md5(repr((name, w, h, sorted(k.items()), src)).encode()).hexdigest() + '.png')
        if os.path.exists(p): return Image.open(p).convert('RGBA')
        t = time.time(); im = fn(w, h, **k); im.save(p, compress_level=1); t = time.time() - t; t > 5 and print('slow picture', name, w, h, f'{t:.0f} s'); return im
    return g
_A.painter = _cached
