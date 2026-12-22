"""Paints the pictures of an arena (signs, posters, labels, stains, markings on the ground) into one sheet. Runs with the system Python (Pillow), called by kit.finish().
python atlas.py arts.json <folder> -> art.png, paint.png, regions.json      python atlas.py --tile <tiles/name> out.bin -> one texture set for the game
A picture is a function fn(w, h, **k) -> PIL image (RGB or RGBA) of exactly w x h pixels, here or in <arena>_art.py (`from atlas import *`)."""
import sys, os, json, math, struct, io, importlib, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageEnhance
HERE = os.path.dirname(os.path.abspath(__file__)); FONTS = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'assets', 'fonts')); sys.path.insert(0, HERE); sys.modules.setdefault('atlas', sys.modules[__name__])
_f = {}
def font(px, kind='display', weight=700):
    """display: the game's sign lettering; text: Noto Sans TC"""
    k = (max(4, int(px)), kind, weight)
    if k not in _f:
        f = ImageFont.truetype(os.path.join(FONTS, 'WDXLLubrifontTC-Regular.ttf' if kind == 'display' else 'NotoSansTC-VF.ttf'), k[0])
        if kind != 'display': f.set_variation_by_axes([weight])
        _f[k] = f
    return _f[k]
def rgb(c, a=None):
    if isinstance(c, str): h = c.lstrip('#'); c = tuple(int(h[i:i + 2], 16) for i in range(0, len(h), 2))
    return tuple(c) if a is None else (*c[:3], int(a * 255 if a <= 1 else a))
def noise(w, h, cell, seed=0, oct=4, wrap=False):
    """smooth noise 0..1, cell: size of the largest spots in pixels"""
    r = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); amp = 1; tot = 0
    for _ in range(oct):
        n, m = max(1, round(h / cell)), max(1, round(w / cell)); g = r.random((n + 1, m + 1), np.float32)
        if wrap: g[-1] = g[0]; g[:, -1] = g[:, 0]
        y, x = np.linspace(0, n, h, endpoint=False), np.linspace(0, m, w, endpoint=False); j, i = y.astype(int), x.astype(int); fy, fx = y - j, x - i; fy, fx = (fy * fy * (3 - 2 * fy))[:, None], (fx * fx * (3 - 2 * fx))[None]; a = g[j][:, i] * (1 - fx) + g[j][:, i + 1] * fx; b = g[j + 1][:, i] * (1 - fx) + g[j + 1][:, i + 1] * fx; out += amp * (a * (1 - fy) + b * fy); tot += amp; amp *= .5; cell /= 2
        if cell < 1.5: break
    return out / tot
def step(a, lo, hi): t = np.clip((a - lo) / (hi - lo), 0, 1); return t * t * (3 - 2 * t)
def fill(w, h, bg):
    """one colour or 'top>bottom'"""
    if isinstance(bg, str) and '>' in bg: a, b = (np.array(rgb(c), np.float32) for c in bg.split('>')); t = np.linspace(0, 1, h)[:, None, None]; return Image.fromarray(np.broadcast_to(a * (1 - t) + b * t, (h, w, 3)).round().astype(np.uint8), 'RGB')
    return Image.new('RGB', (w, h), rgb(bg)[:3])
def grime(im, k=.4, seed=1, streaks=True):
    """dirt: spots, edges and rain streaks; darkens the colour, keeps alpha"""
    if not k: return im
    w, h = im.size; a = np.asarray(im.convert('RGBA'), np.float32); d = step(noise(w, h, max(8, min(w, h) / 2.2), seed), .45, .95) * .45 + step(noise(w, h, max(4, min(w, h) / 9), seed + 1), .55, 1) * .35
    x, y = np.minimum(np.arange(w), np.arange(w)[::-1]), np.minimum(np.arange(h), np.arange(h)[::-1]); e = np.minimum(x[None] / max(2, w * .06), y[:, None] / max(2, h * .08)); d += (1 - np.clip(e, 0, 1)) ** 2 * .35
    if streaks: s = noise(w, 4, max(3, w / 40), seed + 2, 3)[:1]; d += step(s, .58, .9) * np.linspace(.1, .8, h)[:, None] * .6
    m = 1 - np.clip(d * k, 0, .85)[..., None]; a[..., :3] = a[..., :3] * m + np.array([46, 38, 30]) * (1 - m) * .55; return Image.fromarray(a.round().clip(0, 255).astype(np.uint8), 'RGBA')
def fit(d, s, box, kind='display', weight=700, vert=False, gap=0):
    """largest font that fits the text into box (x0, y0, x1, y1)"""
    w, h = box[2] - box[0], box[3] - box[1]
    if vert: return font(min(w * .98, h / len(s) * .98), kind, weight)
    px = h * 1.02; b = d.textbbox((0, 0), s, font=font(px, kind, weight)); return font(px * min(1, w / max(1, b[2] - b[0])), kind, weight)
def write(im, s, box, fg='#ffffff', kind='display', weight=700, vert=False, align='c', stroke=None, sw=.05, shadow=None):
    """lettering inside box (x0, y0, x1, y1), as large as it fits; stroke: colour of an outline sw times the letter size; shadow: colour"""
    d = ImageDraw.Draw(im); box = [float(b) for b in box]; f = fit(d, s, box, kind, weight, vert); q = dict(stroke_width=round(f.size * sw), stroke_fill=rgb(stroke)) if stroke else {}; cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2; o = f.size * .05
    def put(x, y, t, a):
        if shadow: d.text((x + o, y + o), t, font=f, fill=rgb(shadow), anchor=a, **({**q, 'stroke_fill': rgb(shadow)} if q else {}))
        d.text((x, y), t, font=f, fill=rgb(fg), anchor=a, **q)
    if vert:
        n = (box[3] - box[1]) / len(s)
        for i, c in enumerate(s): put(cx, box[1] + (i + .5) * n, c, 'mm')
    else: put(box[0] if align == 'l' else box[2] if align == 'r' else cx, cy, s, {'l': 'lm', 'r': 'rm', 'c': 'mm'}[align])
    return im
def sign(w, h, text='', bg='#f0ead8', fg='#b8322a', vert=False, border=None, sub=None, subfg=None, top=None, wear=.25, font='display', stroke=None, shadow=None, band=None, seed=None, lamp=0):
    """shop sign. sub / top: small line under / over (vertical signs: at the lower / upper end); band: colour of a strip behind the small line; lamp: 0..1, tubes shining through a light box"""
    seed = seed if seed is not None else sum(map(ord, text)) % 997; im = fill(w, h, bg); d = ImageDraw.Draw(im); s = min(w, h); p = s * .08; x0, y0, x1, y1 = p, p, w - p, h - p
    for t, at in ((sub, 'b'), (top, 't')):
        if not t: continue
        q = min(h * .26, w * .2) if not vert else w * .3; b = (0, h - q, w, h) if at == 'b' else (0, 0, w, q)
        if band: d.rectangle(b, fill=rgb(band))
        write(im, t, (p * 1.2, b[1] + q * .14, w - p * 1.2, b[3] - q * .14), subfg or (bg.split('>')[0] if band else fg), 'text', 700)
        if at == 'b': y1 = b[1] - p * .3
        else: y0 = b[3] + p * .3
    if border: d.rounded_rectangle((s * .035, s * .035, w - s * .035, h - s * .035), s * .06, outline=rgb(border), width=max(2, round(s * .022)))
    if text: write(im, text, (x0, y0, x1, y1), fg, font, 700, vert, stroke=stroke, shadow=shadow)
    if lamp: # brighter over the tubes, darker to the edges
        a = np.asarray(im, np.float32); n = max(1, round((w if vert else h) / (s * .5))); t = (np.arange(w if vert else h) + .5) / (w if vert else h); g = .78 + .3 * np.abs(np.sin(t * np.pi * n)); g = 1 - lamp + lamp * g; g = g[None, :, None] if vert else g[:, None, None]; x, y = np.linspace(-1, 1, w), np.linspace(-1, 1, h)[:, None]; g = g * (1 - lamp * .22 * np.maximum(np.abs(x) ** 6, np.abs(y) ** 6))[..., None]; im = Image.fromarray((a * g).clip(0, 255).astype(np.uint8), 'RGB')
    return grime(im, wear, seed)
def poster(w, h, title='', lines=(), bg='#efe6cf', fg='#b8322a', ink='#2a2622', wear=.5, torn=.5, seed=3, pic=None):
    """paper with a headline and small lines, corners torn; pic: name of a painter for the picture between them"""
    im = fill(w, h, bg); y = h * .06; q = h * (.2 if pic or lines else .8); write(im, title, (w * .07, y, w * .93, y + q), fg); y += q + h * .03
    if pic: g = painter(pic)(round(w * .86), round(h * .4)); im.paste(g.convert('RGB'), (round(w * .07), round(y)), g.convert('RGBA').split()[3]); y += h * .43
    if lines:
        q = (h * .94 - y) / len(lines)
        for i, t in enumerate(lines): write(im, t, (w * .08, y + i * q + q * .12, w * .92, y + (i + 1) * q - q * .12), ink, 'text', 600)
    im = grime(im, wear, seed); a = np.asarray(im).copy(); e = noise(w, h, max(6, min(w, h) / 5), seed + 5, 5); x, y = np.minimum(np.arange(w), np.arange(w)[::-1])[None] / w, np.minimum(np.arange(h), np.arange(h)[::-1])[:, None] / h; a[..., 3] = np.where((x + .02) * (y + .02) * 60 * (1 - torn * .5) + (1 - torn * 1.1) * .4 > e * torn * .9, 255, 0); return Image.fromarray(a)
def label(w, h, text='', bg='#d8d2c0', fg='#2a2622', band='#b8322a', seed=1, wear=.3):
    """can or carton label"""
    im = fill(w, h, bg); d = ImageDraw.Draw(im); d.rectangle((0, h * .1, w, h * .3), fill=rgb(band)); d.rectangle((0, h * .84, w, h * .9), fill=rgb(band)); write(im, text, (w * .08, h * .36, w * .92, h * .78), fg, 'text', 800); return grime(im, wear, seed, False)
def plate(w, h, text='永-8888', bg='#e9e8e2', fg='#1c1e22'):
    """number plate (invented numbers only)"""
    im = fill(w, h, bg); ImageDraw.Draw(im).rounded_rectangle((h * .06, h * .06, w - h * .06, h - h * .06), h * .1, outline=rgb(fg), width=max(1, round(h * .04))); return grime(write(im, text, (w * .08, h * .14, w * .92, h * .86), fg, 'text', 700), .3, 2)
def stain(w, h, color='#1c1712', a=.7, seed=1, kind='blob'):
    """blob: spill or grease; ring: dried edge; drip: running down from the top; speck: splashes; scuff: rubbed streaks; crack: cracks; fade: soft dirt, strongest at the lower edge"""
    x, y = np.linspace(-1, 1, w)[None], np.linspace(-1, 1, h)[:, None]; r = np.sqrt(x * x + y * y); s = min(w, h); n, m = noise(w, h, s / 2.5, seed, 5), noise(w, h, max(2, s / 14), seed + 1, 3); edge = step(1 - np.maximum(np.abs(x), np.abs(y)), 0, .12)
    if kind == 'blob': v = step(1 - r + (n - .5) * 1.1, .12, .5) * (.65 + .5 * m)
    elif kind == 'ring': q = 1 - r + (n - .5) * .8; v = step(q, .15, .25) * .25 + np.exp(-((q - .22) / .06) ** 2) * .8
    elif kind == 'drip': c = noise(w, 4, max(3, w / 14), seed + 2, 3)[:1]; t = (y + 1) / 2; v = step(c, .42, .8) * (1 - step(t / (.25 + c * 1.1), .55, 1)) * (.55 + .6 * m)
    elif kind == 'speck': v = step(noise(w, h, max(3, s / 18), seed + 3, 2), .7, .78) * step(1 - r, 0, .6)
    elif kind == 'scuff': v = step(noise(w, h * 8, max(4, w / 3), seed + 4, 5)[::8][:h] * .6 + noise(w, h, max(2, s / 40), seed, 2) * .4, .5, .75) * step(1 - r, 0, .7)
    elif kind == 'crack':
        im = Image.new('L', (w * 2, h * 2)); d = ImageDraw.Draw(im); g = np.random.default_rng(seed); todo = [(w * (.3 + g.random() * 1.4), h * (.3 + g.random() * 1.4), g.random() * 6.28, 1.0)]
        while todo and len(todo) < 40:
            px, py, an, k = todo.pop(0)
            for _ in range(int(40 * k + 10)): nx, ny = px + math.cos(an) * s * .04, py + math.sin(an) * s * .04; d.line((px, py, nx, ny), fill=int(255 * min(1, k + .2)), width=max(1, round(s * .008 * k + 1))); px, py = nx, ny; an += (g.random() - .5) * .8; (g.random() < .05 and k > .3) and todo.append((px, py, an + g.choice([-1, 1]) * (.6 + g.random() * .6), k * .6))
        v = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255 * step(1 - r, 0, .3)
    else: v = step((y + 1) / 2 + (n - .5) * .7, .25, 1.05) * (.7 + .4 * m) * step(1 - np.abs(x), 0, .3)
    out = np.zeros((h, w, 4), np.uint8); out[..., :3] = rgb(color)[:3]; out[..., 3] = (np.clip(v * a * (edge if kind != 'drip' else step(1 - np.abs(x), 0, .1)), 0, 1) * 255).astype(np.uint8); return Image.fromarray(out)
def lettering(w, h, text='', fg='#e2ded0', a=.7, seed=1, vert=False, wear=.5, kind='display'):
    """paint on a wall or on the ground, worn"""
    im = Image.new('RGBA', (w, h), rgb(fg, 0)); m = Image.new('L', (w, h)); write(m.convert('RGB'), text, (0, 0, w, h)); t = Image.new('RGB', (w, h)); write(t, text, (w * .02, h * .02, w * .98, h * .98), '#ffffff', kind, 700, vert); k = np.asarray(t.convert('L'), np.float32) / 255 * (1 - wear * step(noise(w, h, max(4, min(w, h) / 6), seed, 5), .42, .72)) * a; im.putalpha(Image.fromarray((k * 255).astype(np.uint8))); return im
MOD = None
def painter(name):
    if hasattr(MOD, name): return getattr(MOD, name)
    if name in globals(): return globals()[name]
    for m in ('decals', 'props_street_art', 'props_vehicle_art'): # the shared pictures need no import in <arena>_art.py
        if os.path.exists(os.path.join(HERE, m + '.py')) and hasattr(importlib.import_module(m), name): return getattr(importlib.import_module(m), name)
    raise SystemExit(f'no picture function {name}')
def tile(src, out):
    """colour and normal 1024 px, orm (occlusion, roughness, metal) 512 px"""
    from PIL import features; blobs = []
    for c, size, q in (('color', 1024, 62), ('normal', 1024, 58), ('orm', 512, 58)):
        im = Image.open(f'{src}_{c}.png').convert('RGB'); im = im.resize((size, size), Image.LANCZOS) if im.size != (size, size) else im; b = io.BytesIO(); im.save(b, 'AVIF', quality=q, speed=5, subsampling='4:4:4'); blobs.append(b.getvalue())
    open(out, 'wb').write(struct.pack('<3I', *map(len, blobs)) + b''.join(blobs)); print(f'tile {os.path.basename(src)}: {sum(map(len, blobs)) / 1024:.0f} KB')
def main(js, out):
    global MOD; J = json.load(open(js, encoding='utf8')); mod = J['arena'] + '_art'
    if os.path.exists(os.path.join(HERE, mod + '.py')): MOD = importlib.import_module(mod)
    R = {}
    if J['arts']:
        ims = []
        for a in J['arts']:
            im = painter(a['fn'])(a['w'], a['h'], **a['k']).convert('RGBA'); assert im.size == (a['w'], a['h']), (a, im.size); ims.append(im)
        P = 4; order = sorted(range(len(ims)), key=lambda i: (-ims[i].height, -ims[i].width)); area = sum((i.width + 2 * P) * (i.height + 2 * P) for i in ims)
        for W, H in ((512, 512), (1024, 512), (1024, 1024), (2048, 1024), (2048, 2048), (4096, 2048), (4096, 4096)):
            if W * H < area: continue
            x = y = row = 0; pos = {}
            for i in order:
                w, h = ims[i].width + 2 * P, ims[i].height + 2 * P
                if x + w > W: x = 0; y += row; row = 0
                if w > W or y + h > H: pos = None; break
                pos[i] = (x + P, y + P); x += w; row = max(row, h)
            if pos: break
        else: raise SystemExit(f'pictures need {area / 1e6:.1f} million pixels, more than one sheet of 4096 x 4096: use a smaller ppm')
        A = np.zeros((H, W, 4), np.uint8)
        for i, (x, y) in pos.items(): A[y - P:y + ims[i].height + P, x - P:x + ims[i].width + P] = np.pad(np.asarray(ims[i]), ((P, P), (P, P), (0, 0)), 'edge')
        Image.fromarray(A).save(os.path.join(out, 'art.png'), compress_level=1); R['regions'] = [[pos[i][0] / W, pos[i][1] / H, ims[i].width / W, ims[i].height / H] for i in range(len(ims))]; print(f'{len(ims)} pictures on {W} x {H}')
    f = J.get('floor')
    if f: im = painter(f['fn'])(f['px'], f['px'], **f['k']).convert('RGBA'); assert im.size == (f['px'],) * 2; im.save(os.path.join(out, 'paint.png'), compress_level=1)
    json.dump(R, open(os.path.join(out, 'regions.json'), 'w'))
if __name__ == '__main__': tile(*sys.argv[2:]) if sys.argv[1] == '--tile' else main(*sys.argv[1:])
