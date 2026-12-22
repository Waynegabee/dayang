"""python paint.py [ids]: colours, wrinkles and bone weights for the thinned people, taken from the full ones; then packs everything into assets/chars/crowd.bin (loaded by src/world/crowd.js)
python paint.py --pack: only packs"""
import sys, os, io, json, zlib, struct, numpy as np, numba as nb, time
from scipy.spatial import cKDTree
from scipy import ndimage as ndi
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from cloud import *
S, SS = 640, 2; W = S * SS; COLS = 4; UNIT = 1e-4
@nb.njit(cache=True)
def raster(uv, W, out, bary):
    for t in range(len(uv)):
        x, y = uv[t, :, 0] * W - .5, uv[t, :, 1] * W - .5; d = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])
        if abs(d) < 1e-9: continue
        for j in range(max(0, int(np.floor(y.min()))), min(W - 1, int(np.ceil(y.max()))) + 1):
            for i in range(max(0, int(np.floor(x.min()))), min(W - 1, int(np.ceil(x.max()))) + 1):
                b = ((i - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (j - y[0])) / d; c = ((x[1] - x[0]) * (j - y[0]) - (i - x[0]) * (y[1] - y[0])) / d
                if b > -.02 and c > -.02 and b + c < 1.02: out[j, i] = t; bary[j, i, 0] = 1 - b - c; bary[j, i, 1] = b; bary[j, i, 2] = c
def text(s, w, h):
    im = Image.new('L', (w, h)); f = ImageFont.truetype(os.path.join(ROOT, 'assets/fonts/WDXLLubrifontTC-Regular.ttf'), int(h * .86)); d = ImageDraw.Draw(im); b = d.textbbox((0, 0), s, font=f); d.text(((w - b[2] + b[0]) / 2 - b[0], (h - b[3] + b[1]) / 2 - b[1]), s, 255, font=f); return np.asarray(im, np.float64) / 255
def run(pid):
    t0 = time.time(); s = Person(pid); H = s.H; c = s.cloud(); hull, low = np.load(f'{SRC}/{pid}_hull.npz'), np.load(f'{SRC}/{pid}_low.npz'); kh = cKDTree(hull['V']); d, _ = kh.query(c['p'], workers=-1); near = d < .0065; c = {k: v[near] for k, v in c.items()}; kc = cKDTree(c['p'])
    V, T, uv = low['V'].astype(np.float64), low['T'], low['uv'].astype(np.float64); uv = np.dstack([uv[..., 0], 1 - uv[..., 1]]); hn = hull['N'].astype(np.float64); d, i = kh.query(V, k=24, workers=-1); N = unit((hn[i] * np.exp(-(d / .012) ** 2)[..., None]).sum(1))
    id = np.full((W, W), -1, np.int32); B = np.zeros((W, W, 3)); raster(uv, W, id, B); on = id >= 0; t, b = id[on], B[on]; mix = lambda a: (a[T[t]] * b[..., None]).sum(1); p, n = mix(V), unit(mix(N))
    # the texel moves to the real surface first (the thinned one cuts corners), then takes the points around it that face its way
    d, i = kh.query(p, k=6, workers=-1); w = np.exp(-(d / .006) ** 2) * np.clip((hn[i] * n[:, None]).sum(2), .02, 1) + 1e-9; w /= w.sum(1, keepdims=True); q = (hull['V'][i] * w[..., None]).sum(1); m = unit((hn[i] * w[..., None]).sum(1))
    d, i = kc.query(q, k=14, workers=-1); w = np.exp(-(d / .0017) ** 2) * np.clip((c['g'][i] * m[:, None]).sum(2) + .1, .001, 1) + 1e-12; w /= w.sum(1, keepdims=True); get = lambda a: (a[i] * w[..., None]).sum(1) if a.ndim > 1 else (a[i] * w).sum(1)
    col, a, ao, wn = get(c['c']), get(c['a']), get(c['o']), unit(get(c['n'])); far = np.clip((d[:, 0] - .006) / .012, 0, 1); col *= (1 - .6 * far)[:, None] # inside of sleeves
    e = np.array(H['eye']); face = np.exp(-((p[:, 0] / .072) ** 4)) * (n[:, 2] > -.1) * (p[:, 1] > e[1] - .2); yy = p[:, 1] - e[1]; skin = get((c['k'] == SKIN).astype(float))
    if H.get('beard'): z = np.exp(-(((yy + .063) / .007) ** 2 + (p[:, 0] / .028) ** 4)) + 1 / (1 + np.exp((yy + .087 - 6 * p[:, 0] ** 2 * 4) / .004)) * (yy > -.16); g = np.clip(z, 0, 1) * face * skin * H['beard'] * (.8 + .2 * np.sin(p[:, 0] * 2100) * np.sin(p[:, 1] * 1700)); col = col * (1 - g[:, None]) + (hexc(H['hair']) * .5 + .012) * g[:, None]
    if H.get('print'):
        w0, h0 = .17 if len(H['print']) > 1 else .13, .12; y0 = H['rest'][2][1] - .015; u, v = (p[:, 0] + w0 / 2) / w0, (y0 + h0 / 2 - p[:, 1]) / h0; g = text(H['print'], 512, int(512 * h0 / w0)); r = (u > 0) & (u < 1) & (v > 0) & (v < 1) & (n[:, 2] > .15) & (a > .5); k = np.zeros(len(p)); k[r] = g[(v[r] * g.shape[0]).astype(int), (u[r] * g.shape[1]).astype(int)]; k *= .92; col = col * (1 - k[:, None]) + np.array([.02, .018, .016]) * k[:, None]; a = a * (1 - k)
    big = low['ao'].astype(np.float64) / 255; big = ndi.zoom(np.where(big > .02, big, 1), SS, order=1)[on]; col = col * ((.30 + .70 * ao) * (.28 + .72 * big))[:, None]
    # wrinkles relative to the smooth normal, in the frame three.js derives from the texture coordinates
    X, u2 = V[T], uv; e1, e2, d1, d2 = (X[:, 1] - X[:, 0])[t], (X[:, 2] - X[:, 0])[t], (u2[:, 1] - u2[:, 0])[t], (u2[:, 2] - u2[:, 0])[t]; p2, p1 = np.cross(e2, n), np.cross(n, e1); Tn, Bn = p2 * d1[:, :1] + p1 * d2[:, :1], p2 * d1[:, 1:] + p1 * d2[:, 1:]; k = 1 / np.sqrt(np.maximum(np.maximum((Tn ** 2).sum(1), (Bn ** 2).sum(1)), 1e-18))[:, None]; Tn *= k; Bn *= k
    tt, bb, tb, mt, mb = (Tn ** 2).sum(1), (Bn ** 2).sum(1), (Tn * Bn).sum(1), (wn * Tn).sum(1), (wn * Bn).sum(1); dt = np.maximum(tt * bb - tb ** 2, .05); nm = np.c_[(mt * bb - mb * tb) / dt, (mb * tt - mt * tb) / dt, np.maximum((wn * n).sum(1), .25)]; nm[:, :2] = np.clip(nm[:, :2], -1.2, 1.2); nm = unit(nm)
    C, M = np.zeros((W, W, 4)), np.zeros((W, W, 3)); C[on] = np.c_[col, a]; M[on] = nm; _, ix = ndi.distance_transform_edt(~on, return_indices=True); C, M = C[ix[0], ix[1]], M[ix[0], ix[1]]; pool = lambda a: a.reshape(S, SS, S, SS, -1).mean((1, 3)); C, M = pool(C), pool(M)
    img = np.dstack([srgb(C[..., :3]), C[..., 3:]]); nrm = M / np.maximum(np.linalg.norm(M, axis=2, keepdims=True), 1e-6) * .5 + .5
    # bones: from the vertices of the full person around it
    P, I4, W4 = [], [], []
    for q in s.parts:
        if q['kind'] == 'eye': continue
        x = np.unique(q['I']); P.append(q['P'][x]); I4.append(q['SI'][x]); W4.append(q['SW'][x])
    P, I4, W4 = np.concatenate(P), np.concatenate(I4), np.concatenate(W4) / 255; ok = kh.query(P, workers=-1)[0] < .008; P, I4, W4 = P[ok], I4[ok], W4[ok]; d, i = cKDTree(P).query(V, k=6); w = 1 / (d + .003) ** 2; A = np.zeros((len(V), 80))
    for a6 in range(6):
        for a4 in range(4): np.add.at(A, (np.arange(len(V)), I4[i[:, a6], a4]), w[:, a6] * W4[i[:, a6], a4])
    o = np.argsort(-A, axis=1)[:, :4]; sw = np.take_along_axis(A, o, 1); sw /= sw.sum(1, keepdims=True); w8 = np.round(sw * 255).astype(int); w8[:, 0] += 255 - w8.sum(1)
    np.savez(f'{SRC}/{pid}_paint.npz', img=(img * 255).round().clip(0, 255).astype(np.uint8), nrm=(nrm * 255).round().clip(0, 255).astype(np.uint8), V=V, T=T, uv=uv, N=N, si=o.astype(np.uint8), sw=w8.astype(np.uint8)); print(pid, f'{time.time() - t0:.1f}s', flush=True)
def pack():
    at, blob, out = 0, [], []; rows = (len(PEOPLE) + COLS - 1) // COLS; C, M = np.zeros((rows * S, COLS * S, 4), np.uint8), np.zeros((rows * S, COLS * S, 3), np.uint8)
    def put(a):
        nonlocal at; b = np.ascontiguousarray(a).tobytes(); b += b'\0' * (-len(b) % 4); r = at; blob.append(b); at += len(b); return r
    planes = lambda a: np.concatenate([(a & 255).astype(np.uint8).ravel(), (a >> 8 & 255).astype(np.uint8).ravel()]); step = lambda a: np.diff(a, axis=0, prepend=0).T # columns of differences
    zz = lambda a: (lambda d: np.where(d < 0, -2 * d - 1, 2 * d))((a + 32768) % 65536 - 32768)
    for k, q in enumerate(PEOPLE):
        d = np.load(f'{SRC}/{q["id"]}_paint.npz'); H = json.load(open(f'{SRC}/{q["id"]}.json')); y, x = k // COLS, k % COLS; C[y * S:y * S + S, x * S:x * S + S] = d['img']; M[y * S:y * S + S, x * S:x * S + S] = d['nrm']
        V, T, uv = d['V'], d['T'], d['uv']; U = np.stack([(uv[..., 0] + x) / COLS, (uv[..., 1] + y) / rows], 2); u16 = np.round(U * 65535).astype(np.int64); mc = lambda v: sum(((v >> i & 1) << 3 * i) for i in range(10)); g = ((V[T].mean(1) - V.min(0)) / 2 * 1023).astype(np.int64); T, u16 = (z := np.argsort(mc(g[:, 0]) | mc(g[:, 1]) << 1 | mc(g[:, 2]) << 2)) is not None and T[z], u16[z]
        key = np.c_[T.reshape(-1), u16.reshape(-1, 2)]; _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1); order = np.argsort(first); rank = np.empty(len(order), int); rank[order] = np.arange(len(order)); ix = rank[inv]; f = first[order]; v = key[f, 0]; hw = np.r_[-1, np.maximum.accumulate(ix)[:-1]] + 1 - ix
        p = np.round(V[v] / UNIT).astype(np.int64); part = np.zeros(len(v), np.uint8); part[np.isin(d['si'][v][:, 0], [4, *range(8, 11), *range(14, 17), *range(25, 55)])] = 1; n = np.clip(np.round(d['N'][v] * 127), -127, 127).astype(np.int64)
        out.append(dict(id=q['id'], sex=q['sex'], build=q['build'], calm=q['calm'], wild=q['wild'], nv=len(v), ni=len(ix), i=put(planes(hw)), p=put(planes(zz(step(p)))), uv=put(planes(zz(step(key[f, 1:])))), n=put((step(n) & 255).astype(np.uint8)), b=put(d['si'][v].T), w=put(d['sw'][v].T), f=put(part), rest=np.round(H['rest'], 5).tolist(), xrest=np.round(H['xrest'], 5).tolist(), eye=H['eye'])); print(q['id'], len(v), 'vertices', len(ix) // 3, 'triangles')
    def avif(a, size, q): f = io.BytesIO(); im = Image.fromarray(a); (im.resize(size, Image.LANCZOS) if size != im.size else im).save(f, 'AVIF', quality=q, speed=3); return f.getvalue()
    geo = zlib.compress(b''.join(blob), 9); w, h = C.shape[1], C.shape[0]; col, nrm = avif(C, (w, h), 62), avif(M, (w // 2, h // 2), 62); Image.fromarray(C[..., :3]).save(SRC + '/atlas.png'); Image.fromarray(M).save(SRC + '/atlas_n.png'); H = json.load(open(f'{SRC}/{PEOPLE[0]["id"]}.json')); body = geo + col + nrm
    head = json.dumps(dict(id='crowd', v=1, unit=UNIT, bones=H['bones'], parent=H['parent'], people=out, geo=[0, len(geo)], tex=dict(crowd=dict(color=[len(geo), len(col)], normal=[len(geo) + len(col), len(nrm)]))), separators=(',', ':')).encode(); head += b' ' * (-len(head) % 4)
    dst = os.path.join(ROOT, 'assets/chars/crowd.bin'); open(dst, 'wb').write(struct.pack('<I', len(head)) + head + body); print(f'crowd.bin {os.path.getsize(dst) / 1024:.0f} KB: geometry {len(geo) / 1024:.0f}, colour {len(col) / 1024:.0f}, normal {len(nrm) / 1024:.0f}')
if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    if '--pack' not in sys.argv:
        ids = sys.argv[1:] or [p['id'] for p in PEOPLE]
        if len(ids) == 1: run(ids[0])
        else:
            with ProcessPoolExecutor(4) as ex: list(ex.map(run, ids))
    if len(sys.argv) < 3: pack()
