"""One spectator as a cloud of coloured surface points: every visible part of a dressed fighter, sampled about every 1.4 mm. Used by hull.py and paint.py (system Python: numpy, scipy, numba, Pillow)."""
import json, os, struct, io, numpy as np, numba as nb
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '../../..')); SRC = os.path.join(ROOT, 'blender_src/crowd'); STEP = .0014
PEOPLE = json.load(open(os.path.join(HERE, 'people.json'), encoding='utf8'))
SKIN, CLOTH, HAIR, GEAR, LID = range(5)
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
hexc = lambda h: lin(np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255)

_packs = {}
def _open(name):
    if name not in _packs: b = open(os.path.join(ROOT, 'assets/chars', name + '.bin'), 'rb').read(); n = struct.unpack('<I', b[:4])[0]; _packs[name] = (json.loads(b[4:4 + n]), b, 4 + n)
    return _packs[name]
_tex = {}
def texture(t):
    """color (linear rgb + mask or alpha), normal, orm as float32 arrays"""
    if t not in _tex:
        H, b, o = next(p for p in (_open('me'), _open('shared')) if t in p[0]['tex']); out = {}
        for c, (a, n) in H['tex'][t].items():
            im = Image.open(io.BytesIO(b[o + a:o + a + n])); im = np.asarray(im.convert('RGBA' if im.mode == 'RGBA' else 'RGB'), np.float32) / 255
            if c == 'color':
                if im.shape[2] == 3: im = np.dstack([im, np.ones(im.shape[:2], np.float32)])
                if t in ('top_tee', 'top_hoodie'): im = plain(im)
                im = np.dstack([lin(im[..., :3]), im[..., 3]])
            out[c] = np.ascontiguousarray(im, np.float32)
        _tex[t] = out
    return _tex[t]
def plain(im):
    """takes the player's name off a shirt: the patch without tint in the middle of the front panel gets the cloth around it"""
    from scipy import ndimage as ndi
    l, n = ndi.label(im[..., 3] < .5); im = im.copy()
    for s in ndi.find_objects(l):
        h, w = s[0].stop - s[0].start, s[1].stop - s[1].start; cy, cx = (s[0].start + s[0].stop) / 2 / im.shape[0], (s[1].start + s[1].stop) / 2 / im.shape[1]
        if 20 < w < 140 and 20 < h < 90 and .3 < cy < .65 and .4 < cx < .7: a = (slice(s[0].start - 6, s[0].stop + 6), slice(s[1].start - 6, s[1].stop + 6)); im[a] = im[s[0].start - 6 - h - 12:s[0].stop + 6 - h - 12, a[1]]
    return im

@nb.njit(cache=True)
def count(P, I, step):
    n = 0
    for a, b, c in I:
        m = 0.
        for u, v in ((a, b), (b, c), (c, a)): m = max(m, np.sqrt(((P[u] - P[v]) ** 2).sum()))
        n += max(1, int(np.ceil(m / step * .8))) ** 2
    return n
@nb.njit(cache=True)
def spray(P, I, step, T, B):
    k = 0
    for t in range(len(I)):
        a, b, c = I[t]; m = 0.
        for u, v in ((a, b), (b, c), (c, a)): m = max(m, np.sqrt(((P[u] - P[v]) ** 2).sum()))
        n = max(1, int(np.ceil(m / step * .8)))
        for i in range(n):
            for j in range(n - i):
                for s in range(2 if j < n - i - 1 else 1): u = (i + (1 + s) / 3) / n; v = (j + (1 + s) / 3) / n; T[k] = t; B[k, 0] = 1 - u - v; B[k, 1] = u; B[k, 2] = v; k += 1
    return k
def pick(im, uv):
    h, w = im.shape[:2]; return im[np.clip((uv[:, 1] % 1 * h).astype(int), 0, h - 1), np.clip((uv[:, 0] % 1 * w).astype(int), 0, w - 1)]
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)

def warp(P, H):
    """another face from the same head: wider or narrower, longer or shorter, nose, jaw (four numbers in people.json, about -1..1 for the last two)"""
    w, l, nose, jaw = H['face']; e = np.array(H['eye']); P = P.copy(); up = np.clip((P[:, 1] - (e[1] - .15)) / .05, 0, 1) * (np.abs(P[:, 0]) < .16); y = P[:, 1] - e[1]
    P[:, 0] *= 1 + up * (w + .10 * jaw * np.exp(-((y + .075) / .035) ** 2)); P[:, 1] += up * l * y
    d = np.exp(-(P[:, 0] / .016) ** 2 - ((y + .036) / .024) ** 2) * (P[:, 2] > e[2] - .005); P[:, 2] += d * nose * .006; return P

class Person:
    def __init__(s, pid):
        s.H = H = {**json.load(open(os.path.join(SRC, pid + '.json'))), **next(p for p in PEOPLE if p['id'] == pid)}; raw = open(os.path.join(SRC, pid + '.bin'), 'rb').read(); A = lambda r, t, k: None if r is None else np.frombuffer(raw, t, r[1], r[0]).reshape(-1, k)
        s.parts = []
        for p in H['parts']:
            q = dict(p, P=warp(A(p['pos'], '<f4', 3).astype(np.float64), H), N=A(p['nor'], '<f4', 3).astype(np.float64), UV=A(p['uv'], '<f4', 2), I=A(p['idx'], '<u4', 3).astype(np.int64), SI=A(p['si'], '<u2', 4), SW=A(p['sw'], 'u1', 4), C=A(p.get('col'), '<f4', 3), SC=A(p.get('sc'), '<f4', 1))
            q['cls'] = {'skin': SKIN, 'eye': SKIN, 'hair': HAIR, 'cloth': CLOTH}.get(p['kind'], GEAR); s.parts.append(q)
    def body(s): return np.concatenate([q['P'] for q in s.parts if q['kind'] == 'skin']) # also what the clothes cover: only used to fill the inside
    def cloud(s):
        """dict of arrays: p position, n normal with the wrinkles of the normal map, g smooth normal, c linear colour, a how much of the shirt colour applies, ao, k class, q part"""
        out = {k: [] for k in 'pngcakqo'}
        for qi, q in enumerate(s.parts):
            P, I = q['P'], q['I']; m = count(P, I, STEP); T = np.empty(m, np.int64); B = np.empty((m, 3)); m = spray(P, I, STEP, T, B); T, B = T[:m], B[:m]; V = I[T]; mix = lambda a: (a[V] * B[..., None]).sum(1)
            p, g, uv = mix(P), unit(mix(q['N'])), mix(q['UV'].astype(np.float64)); n = g.copy(); a = np.zeros(m); ao = np.ones(m); c = np.ones((m, 3)); keep = np.ones(m, bool)
            if q['tex']:
                t = texture(q['tex']); col = pick(t['color'], uv); c = col[:, :3].astype(np.float64)
                mul = np.array(q['mul']) if q['mul'] else np.ones(3)
                if q['alpha']: keep = col[:, 3] > .38; c = c * mul
                elif q['tint'] == 'top' and q['cls'] == CLOTH and q['name'] != 'cap': a = col[:, 3].astype(np.float64)
                else:
                    if q['name'] == 'cap': mul = hexc(s.H['cap']) / .6
                    if q['tex'] == 'gear_me' and q['tint']: mul = hexc(s.H['shoes']) / .6
                    c = c * (1 + (mul - 1) * col[:, 3:4]) if q['mask'] or q['tint'] else c
                # tangent frame of every triangle, from its texture coordinates
                e1, e2 = P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]; u1, u2 = q['UV'][I[:, 1]] - q['UV'][I[:, 0]], q['UV'][I[:, 2]] - q['UV'][I[:, 0]]; det = u1[:, 0] * u2[:, 1] - u2[:, 0] * u1[:, 1]; det = np.where(np.abs(det) < 1e-12, 1e-12, det)[:, None]
                tu, tv = (e1 * u2[:, 1:] - e2 * u1[:, 1:]) / det, (e2 * u1[:, :1] - e1 * u2[:, :1]) / det
                if 'normal' in t and q['cls'] != HAIR: x = pick(t['normal'], uv)[:, :3] * 2 - 1; n = unit(unit(tu[T]) * x[:, :1] - unit(tv[T]) * x[:, 1:2] + g * x[:, 2:]) # the maps have green up, v runs down
                if 'orm' in t: ao = pick(t['orm'], uv)[:, 0].astype(np.float64)
            elif q['color']: c = c * np.array(q['color'])
            if q['C'] is not None: c = c * mix(q['C'].astype(np.float64)) if q['kind'] != 'eye' else eye(uv, np.array(q['color'])) * mix(q['C'].astype(np.float64))
            if q['SC'] is not None and q['scalp']: w = mix(q['SC'].astype(np.float64)) * .9; c = c * (1 - w) + np.array(q['scalp']) * w
            if q['kind'] == 'skin' and s.H.get('under'): u = (np.abs(p[:, 0]) < .23) & (p[:, 1] > .85) & (p[:, 1] < s.H['rest'][2][1] + .155 - .35 * np.abs(p[:, 0])) & (p[:, 1] < 1.5); c = np.where(u[:, None], hexc(s.H['under']) * (.93 + .07 * np.sin(p[:, :1] * 900)), c) # an undershirt below an open shirt
            if q['name'].startswith('top_bra') and s.H.get('under'): c = np.repeat(hexc(s.H['under'])[None], m, 0); a = np.zeros(m)
            for k, v in dict(p=p, n=n, g=g, c=c, a=a, k=np.full(m, q['cls']), q=np.full(m, qi), o=ao).items(): out[k].append(v[keep])
        return {k: np.concatenate(v) for k, v in out.items()}
def eye(uv, iris):
    r = np.linalg.norm((uv - .5) * 3.84, axis=1); c = np.where(r[:, None] < .215, .004, np.where(r[:, None] < .56, iris * 1.3, np.array([.50, .46, .43]))); return c
