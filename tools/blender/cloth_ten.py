# The ten bodies of the custom fighter, for fitting and checking wardrobe items without Blender: repeats what src/engine/wardrobe.js does.
# python tools/blender/cloth_ten.py [items…]: how far bottoms stick out of tops and skin out of garments, per body and pose.
import sys
from cloth import *
_t = np.load(f'{TMP}/me_m/ten.npz'); V = _t['v'].astype(float); J = [{b: q[i] for i, b in enumerate(BONES)} for q in _t['J']]; NAME = [s + str(i) for s in 'mf' for i in range(5)]
BW = {}; BT = {}
for s in 'mf': d = np.load(f'{TMP}/me_{s}/body.npz'); BW[s] = d['W']; BT[s] = d['T']
def disp(P, i, on='m', k=6, soft=.004):
    """displacement of points made on body 1 of sex `on` when they go to body i (0–9)"""
    B = V[1 if on == 'm' else 6]; d, j = cKDTree(B).query(P, k=k); w = 1 / (d + soft) ** 2; w /= w.sum(1, keepdims=True); return ((V[i] - B)[j] * w[..., None]).sum(1)
def even(T, D, it=0):
    if it: L = laplace(len(D), edges_of(T))
    for _ in range(it): D = .5 * D + .5 * (L @ D)
    return D
def strain(P, T, D): E = edges_of(T); a = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1); b = np.linalg.norm((P + D)[E[:, 0]] - (P + D)[E[:, 1]], axis=1); return E, np.where(a > .005, b / np.maximum(a, .003), 1)
def out_of(q, W, i, pose, T, P2, W2, bd=None, near=.12):
    """distance by which posed points q (weights W) stick out of the posed surface (P2, T, W2) on body i; negative = under it"""
    M = fk(J[i], pose, 1.); a = skin(q, W, M); b = skin(P2, W2, M); n = vnormals(b, T); d, k = cKDTree(b).query(a, k=4); s = np.einsum('nkj,nkj->nk', a[:, None] - b[k], n[k]); w = (d < .05) & (True if bd is None else ~bd[k]) & (np.linalg.norm(P2[k] - q[:, None], axis=2) < near); ww = w / (d + .002) ** 2; return np.where(w.any(1), (s * ww).sum(1) / np.maximum(ww.sum(1), 1e-9), -1.)
class Other:
    """body i with the layers below already moved onto it, for posefit"""
    def __init__(s, i, layers): s.J = J[i]; s.v = V[i]; q = 'm' if i < 5 else 'f'; s.W = BW[q]; s.T = BT[q]; s.layers = layers
class Moved:
    def __init__(s, l, i): s.P1 = l.P1 + even(l.M1.T, disp(l.P1, i, getattr(l, 'on', 'm')), 8); s.W1 = l.W1; s.M1 = l.M1; s.edge = getattr(l, 'edge', None)
def ten_fit(M, y, W, under=(), th=.004, on='m', bodies=None, poses=('guard', 'cross', 'round', 'power'), rounds=1, even_out=3):
    """room for all ten bodies: wherever the garment, moved to one of them, would let skin or the layers below through, it is made wider"""
    y0 = y.copy(); r = []; L = laplace(len(y), edges_of(M.T)); x, z = M.P0[:, 0], M.P0[:, 2]; k = (1 - np.exp(-(x / .06) ** 2) * ss(.93, .89, z))[:, None] # not between the legs, where both sides push
    for _ in range(rounds):
        for i in (range(10) if on == 'm' else range(5, 10)) if bodies is None else bodies:
            d = even(M.T, disp(y, i, on), 8); y1 = posefit(M, y + d, W, Other(i, [Moved(l, i) for l in under if getattr(l, 'on', 'm') == 'm' or i > 4]), np.full(len(y), th), 1, .03, poses, True); r.append(f'{NAME[i]} {int((np.linalg.norm(y1 - y - d, axis=1) > .002).sum())}'); D = (y1 - d - y0) * k; y = y0 + D * np.minimum(1, .022 / np.maximum(np.linalg.norm(D, axis=1, keepdims=True), 1e-9))
    D = y - y0
    for _ in range(even_out): D = .5 * D + .5 * (L @ D)
    y = y0 + D; print('  ten_fit', ' '.join(r), f'mean {np.linalg.norm(y - y0, axis=1).mean() * 1000:.1f} max {np.linalg.norm(y - y0, axis=1).max() * 1000:.0f} mm'); return y
if __name__ == '__main__':
    it = int(os.environ.get('EVEN', 0)); G = {}; import pickle
    for n in sys.argv[1:]: on = 'f' if n == 'top_bra' else 'm'; d = np.load(f'{TMP}/me_{on}/{n}/low.npz'); G[n] = dict(P=d['P'], T=d['T'], W=d['W'], D=[even(d['T'], disp(d['P'], i, on), it) for i in range(10)])
    for n, g in G.items():
        r = []
        for i in range(10): E, s = strain(g['P'], g['T'], g['D'][i]); r.append(f'{NAME[i]} {int((s > 1.6).sum())}/{int((s < .5).sum())}')
        print(n, 'edges stretched >1.6 / squeezed <.5:', ' '.join(r))
    def outer(n): # large layers without the turned-in hems
        q = pickle.load(open(f'{TMP}/me_m/{n}/under.pkl', 'rb')); o = 0; P, W, T, B = [], [], [], []
        for p, w, t, b in q: P.append(p); W.append(w); T.append(t + o); B.append(b + o); o += len(p)
        P, W, T = map(np.concatenate, (P, W, T)); bd = np.zeros(o, bool); bd[np.concatenate(B)] = True; return dict(P=P, W=W, T=T, bd=bd, D=[even(T, disp(P, i), it) for i in range(10)])
    G = {n: outer(n) for n in G if n != 'top_bra'}
    for t in [n for n in G if n[:3] == 'top']:
        for u in [n for n in G if n[:3] == 'bot']:
            r = []
            for i in range(10):
                c = []
                for pose in ('guard', 'cross', 'round', 'power'): a, b = G[u], G[t]; k = (a['P'][:, 2] > b['P'][:, 2].min() + .025); q = out_of((a['P'] + a['D'][i])[k], a['W'][k], i, pose, b['T'], b['P'] + b['D'][i], b['W'], b['bd']); c.append(f'{int((q > .001).sum())}')
                r.append(NAME[i] + ' ' + '/'.join(c))
            print(f'{u} through {t} (guard/cross/round/power verts):', '  '.join(r))
