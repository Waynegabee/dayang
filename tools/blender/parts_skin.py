# Head, body, eyes and mouth of the fighters → blender_src/parts/<id>/skin.blend and textures (skin_tex.py paints them).
# blender -b --factory-startup -P tools/blender/parts_skin.py -- --ids tuna,scale [--notex] [--level 3]
import os, sys, argparse, subprocess, time; sys.path.insert(0, os.path.dirname(__file__))
from body import *; from cast import CAST; import face as FC, export as X
mm = 1000.0; ss = FC.ss
# ---------------------------------------------------------------- layout: one head atlas (whole face, no seam in front), one body atlas (left and right share it)
def islands(uv, F, l, st, sel):
    par = list(range(len(sel)))
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    own = {}
    for q, i in enumerate(sel):
        for c in range(l[i]):
            key = (int(F[st[i] + c]), round(float(uv[st[i] + c, 0]), 5), round(float(uv[st[i] + c, 1]), 5))
            if key in own: par[find(q)] = find(own[key])
            else: own[key] = q
    return np.array([find(q) for q in range(len(sel))])
def fill(uvs, n, S):
    """coarse occupancy of an island (list of polygons in pixels)"""
    m = np.zeros(n, bool)
    for p in uvs:
        lo = np.maximum(np.floor(p.min(0)).astype(int) - 1, 0); hi = np.minimum(np.ceil(p.max(0)).astype(int) + 1, [n[1], n[0]]); m[lo[1]:hi[1], lo[0]:hi[0]] = True
    return m
def packer(isl, N=256, pad=1, fixed=None):
    """isl: list of polygon lists (uv scaled to metres × density) → scale and placement (rotation, offset) for all, biggest scale that fits"""
    order = sorted(range(len(isl)), key=lambda i: -np.ptp(np.concatenate(isl[i]), 0).prod())
    def attempt(s):
        occ = np.zeros((N, N), bool); out = {}
        if fixed is not None: occ |= fixed
        for i in order:
            best = None
            for rot in range(4):
                a = rot * np.pi / 2; R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]).round(); P = [p @ R.T * s * N for p in isl[i]]; lo = np.concatenate(P).min(0); P = [p - lo + pad for p in P]; hi = np.concatenate(P).max(0); w, h = np.ceil(hi).astype(int) + pad + 1
                if w > N or h > N: continue
                m = fill(P, (h, w), 1); c = np.fft.irfft2(np.fft.rfft2(occ.astype(float), (N * 2, N * 2)) * np.conj(np.fft.rfft2(m.astype(float), (N * 2, N * 2))), (N * 2, N * 2))[:N - h + 1, :N - w + 1] < .5
                if not c.any(): continue
                y, x = np.where(c); j = np.argmin(np.maximum(y + h, x + w) * 1000 + y + x); q = max(y[j] + h, x[j] + w)
                if best is None or q < best[0]: best = (q, y[j], x[j], m, R, lo)
            if best is None: return None
            _, y, x, m, R, lo = best; occ[y:y + m.shape[0], x:x + m.shape[1]] |= m; out[i] = (R, (np.array([x, y]) + pad - lo) / N)
        return out
    a, b, r = 0, None, None; s = .05
    for _ in range(14):
        t = attempt(s)
        if t: a, r = s, (s, t); s = s * 1.5 if b is None else (a + b) / 2
        else: b = s; s = (a + b) / 2
    return r
TEETH = (.60, .012, .385, .10); TONGUE = (.60, .125, .08, .08); LASH = (.70, .13, .02, .02) # u, v, w, h in the head atlas
def layout():
    """per low face corner: atlas uv (body shifted by +2 in u), per face: head flag; cached"""
    p = os.path.join(SRC, 'skin_uv.npz')
    if os.path.exists(p): z = np.load(p); return z['uv'], z['head']
    k, sv, W = FC.canonical(); d = base('m'); l = d['lo_l']; st = np.r_[0, np.cumsum(l)[:-1]]; F = d['lo_f']; uv = d['lo_uv'].astype(float); fi = np.repeat(np.arange(len(l)), l); cen = np.stack([np.bincount(fi, uv[:, i]) / l for i in (0, 1)], 1); tile = np.floor(cen); row = tile[:, 1] % 2
    head = ((tile[:, 0] == 0) | (tile[:, 0] == 1)) & (row == 0); hd = np.where(head)[0]; out = np.zeros_like(uv); cor = lambda i: np.arange(st[i], st[i] + l[i])
    # --- head: stretch-free unwrap, cut along the back of the skull, then the face is enlarged
    lab = islands(uv, F, l, st, hd); fl = np.concatenate([F[cor(i)] for i in hd]); used = np.unique(fl); mp = np.zeros(len(k), int); mp[used] = np.arange(len(used)); o = mesh_obj('h', k[used] / 100, mp[fl], l[hd]); me = o.data; bpy.context.view_layer.objects.active = o; o.select_set(True)
    import bmesh; bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); cnt = {a: (lab == a).sum() for a in np.unique(lab)}
    for e in bm.edges:
        if len(e.link_faces) == 2:
            a, b = [lab[f.index] for f in e.link_faces]
            if a != b:
                x = max(abs(q.co.x) for q in e.verts); y = np.mean([q.co.y for q in e.verts]); z = np.mean([q.co.z for q in e.verts]); big = cnt[a] > 1000 and cnt[b] > 1000
                e.seam = bool(not (x < .02 and cnt[a] == cnt[b]) or (big and ((y > -.25 and z > 16) or y > 0)))
    bm.to_mesh(me); bm.free(); me.uv_layers.new(name='UV'); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.unwrap(method='MINIMUM_STRETCH', iterations=80, fill_holes=True, margin=.01); bpy.ops.object.mode_set(mode='OBJECT')
    u = np.empty(len(fl) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', u); u = u.reshape(-1, 2).astype(float); bpy.data.objects.remove(o)
    lf = np.repeat(np.arange(len(hd)), l[hd]); L2 = islands(u, fl, l[hd], np.r_[0, np.cumsum(l[hd])[:-1]], np.arange(len(hd))); big = max(np.unique(L2), key=lambda a: (L2 == a).sum()); main = L2[lf] == big
    q = u[main]; vid = fl[main]; at = lambda c: q[np.argmin(((k[vid] - c) ** 2).sum(1))]; nose = at([0, -165, 1622]); fore = at([0, -138, 1700]); lft = at([80, -60, 1640]); ax = (fore - nose) / np.linalg.norm(fore - nose); sx = np.array([ax[1], -ax[0]]); sx = sx * np.sign((lft - nose) @ sx) # image up = forehead; +u = fighter's left
    q = np.stack([(q - nose) @ sx, (q - nose) @ ax], 1); w = np.abs(q[:, 0]).max(); t = q[:, 0] / w; b = 1.25; X1 = np.sign(t) * (1 + b) * np.abs(t) / (1 + b * np.abs(t)); up, dn = q[:, 1].max(), -q[:, 1].min(); y = q[:, 1]; b2 = .75; f = lambda t, L: L * (1 + b2) * t / (1 + b2 * t) ; Y1 = np.where(y > 0, f(np.clip(y / up, 0, 1), up), -f(np.clip(-y / dn, 0, 1), dn)); Y1 = Y1 / w; print('head chart', w, up, dn, Y1.min(), Y1.max())
    H = .845; sc = np.array([.496, min(.496 * 1.0, H / np.ptp(Y1))]); m2 = np.stack([.5 + X1 * sc[0], .997 - (Y1.max() - Y1) * sc[1]], 1); hu = np.zeros_like(u); hu[main] = m2; N = 256; hst = np.r_[0, np.cumsum(l[hd])[:-1]]; polys = lambda i, U: U[hst[i]:hst[i] + l[hd[i]]]
    occ = fill([polys(i, hu) * N for i in np.where(L2 == big)[0]], (N, N), 1)
    for r in (TEETH, TONGUE, LASH): occ[int(r[1] * N) - 1:int((r[1] + r[3]) * N) + 2, int(r[0] * N) - 1:int((r[0] + r[2]) * N) + 2] = True
    def density(polU, polP):
        ar = lambda P: .5 * np.linalg.norm(np.cross(P[2 % len(P)] - P[0], P[-1] - P[1])); return np.sqrt(sum(ar(np.c_[p, np.zeros(len(p))]) for p in polU) / sum(ar(p) for p in polP)) # uv per unit
    ids = [a for a in np.unique(L2) if a != big]; I = []
    for a in ids: fs = np.where(L2 == a)[0]; pu = [polys(i, u) for i in fs]; pp = [k[polys(i, fl)] for i in fs]; ear = np.isin(d['lo_s'][hd[fs]], (4, 5)).any(); sock = np.isin(d['lo_s'][hd[fs]], (2, 3)).any(); g = (1.0 if ear else .8 if sock else .35) / density(pu, pp); I.append([x * g / 100 for x in pu])
    s, pl = packer(I, N, 1, occ); print('head small islands scale', s)
    for n, a in enumerate(ids):
        R, off = pl[n]
        for x, i in zip(I[n], np.where(L2 == a)[0]): hu[hst[i]:hst[i] + l[hd[i]]] = x @ R.T * s + off
    out[np.concatenate([cor(i) for i in hd])] = hu
    # --- body: the artist's islands, both halves on the same texels, repacked by importance
    bd = np.where(~head)[0]; half = [i for i in bd if tile[i, 1] < 2]; lab = islands(uv, F, l, st, half); half = np.array(half); I = []; ids = np.unique(lab); key = {}
    for a in ids:
        fs = half[lab == a]; S = np.unique(d['lo_s'][fs]); tx = tile[fs[0], 0]; pu = [uv[cor(i)] for i in fs]; pp = [k[F[cor(i)]] for i in fs]; g = {0: 1.0, 1: 1.0, 2: 1.15, 3: 1.15, 4: .28, 5: .45, 6: .45, 7: .55, 8: .55}[int(tx)] / density(pu, pp); print('body island', a, len(fs), tx, S[:4]); I.append([x * g / 100 for x in pu])
    s, pl = packer(I, N, 1); print('body scale', s, 'px per mm at 1024:', s * 1024 / 100)
    lut = {}
    for n, a in enumerate(ids):
        for x, i in zip(I[n], half[lab == a]): R, off = pl[n]; c = x @ R.T * s + off; out[cor(i)] = c; lut[tuple(np.round(cen[i], 4))] = i
    miss = 0; hc = cen[half]
    for i in bd:
        if tile[i, 1] >= 2: # mirrored partner: same place two rows down
            j = half[np.argmin(((hc - (cen[i] - [0, 2])) ** 2).sum(1))]; cj = cor(j); e = ((uv[cor(i)][:, None] - [0, 2] - uv[cj][None]) ** 2).sum(2); miss = max(miss, e.min(1).max()); out[cor(i)] = out[cj[e.argmin(1)]]
    print('mirror mismatch', miss ** .5); out[np.concatenate([cor(i) for i in bd]), 0] += 2; np.savez(p, uv=out.astype(np.float32), head=head); return out, head
def corners(t):
    """the female base starts a quarter of its faces at another corner: male corner index for every corner of base t"""
    a, b = base('m')['lo_f'], base(t)['lo_f']; l = base('m')['lo_l']; fi = np.repeat(np.arange(len(l)), l).astype(np.int64); n = 1 << 20; ka, kb = fi * n + a, fi * n + b; o = np.argsort(ka); return o[np.searchsorted(ka[o], kb)]
# ---------------------------------------------------------------- morphs
def jaw_weight():
    """0 upper face, 1 lower jaw, smooth across the cheeks; cached"""
    p = os.path.join(SRC, 'skin_jaw.npy')
    if os.path.exists(p): return np.load(p)
    k, sv, W = FC.canonical(); e = neighbours(); n = len(k); w = np.zeros(n); one = np.zeros(n, bool); zero = np.zeros(n, bool); z, y = k[:, 2], k[:, 1]; low = np.zeros(n, bool); low[sv[8]] = True; lowj = np.zeros(n, bool); lowj[sv[22]] = True; up = np.zeros(n, bool); up[sv[7]] = True
    one |= lowj & (z < 1578 - np.clip(-60 - y, -40, 0) * .0) & (np.abs(k[:, 0]) < 27) & (y < -80); one |= lowj & (z < 1560 + np.clip(y + 95, 0, 60) * -.25); one |= low & (y < -70) & (np.abs(k[:, 0]) < 26)
    zero |= z > 1622; zero |= up & (np.abs(k[:, 0]) < 27) & (y < -60) & ~low; zero |= z < 1492; zero |= (y > -8); zero |= np.isin(np.arange(n), np.concatenate([sv[4], sv[5]])); s17 = np.zeros(n, bool); s17[sv[17]] = True; zero |= s17 & (z > 1583) & (np.abs(k[:, 0]) < 27) & (y < -110); zero &= ~one; w[one] = 1
    deg = np.bincount(e.ravel(), minlength=n).astype(float); free = ~(one | zero)
    for _ in range(700): a = np.bincount(e[:, 0], w[e[:, 1]], n) + np.bincount(e[:, 1], w[e[:, 0]], n); w[free] = (a / deg)[free]
    w = smooth(w, e, 2, .5, (np.abs(k[:, 0]) > 22) * 1.0); np.save(p, w); return w
def lid_curves(P, C, g):
    """elevation of the two lid edges over x, in eye space"""
    k, sv, W = FC.canonical(); e = neighbours(); s = 2 if g > 0 else 3; R0 = np.intersect1d(sv[s], sv[17]); nb = lambda S: np.setdiff1d(np.unique(e[np.isin(e, S).any(1)]), S); R1 = np.intersect1d(nb(R0), sv[17]); R2 = np.setdiff1d(np.intersect1d(nb(R1), sv[17]), R0); R3 = np.setdiff1d(np.intersect1d(nb(R2), sv[17]), R1)
    def split(R):
        q = P[R] - C; x = q[:, 0] * g; el = np.arctan2(q[:, 2], -q[:, 1]); i0, i1 = np.argmin(x), np.argmax(x); lin = np.interp(x, [x[i0], x[i1]], [q[i0, 2], q[i1, 2]]); u = q[:, 2] >= lin - 1e-9; d = ~u; d[[i0, i1]] = True; u[[i0, i1]] = True; o = lambda m: R[m][np.argsort(x[m])]; return o(u), o(d)
    return R0, split(R1), split(R2), split(R3)
def lid_space(v, C, R, g, ring):
    k, _, _ = FC.canonical(); R0, u1, d1, *_ = ring; q = v - C; x = q[:, 0] * g; f = lambda i: ((v[i, 0] - C[0]) * g, v[i, 2] - C[2]); U = np.interp(x, *f(u1)); D = np.interp(x, *f(d1)); dist = np.linalg.norm(q, axis=1); near = (k[:, 1] < -88) & (dist < R * 1.95) & (np.sign(k[:, 0]) == g); return q, x, q[:, 2], U, D, np.maximum(U - D, 0), near, (U + D) / 2, 1 - ss(R * 1.02, R * 1.2, np.abs(x)), dist
def roll(q, z, t, push):
    """slide points up or down by t over the eyeball: depth follows the sphere they sit on"""
    rho = q[:, 1] ** 2 + q[:, 2] ** 2; s = lambda z: np.sqrt(np.maximum(rho - z * z, 0)); d = np.zeros_like(q); m = np.abs(t) > 1e-6; dy = -(s(z + t) - s(z)) * (q[:, 1] < 0); d[m, 1] = dy[m]; d[m, 2] = t[m]; k = (push - 1) * np.clip(np.abs(t) / .006, 0, 1); return d + (q + d) * k[:, None]
def morphs(b):
    v = b['v']; k, sv, W = FC.canonical(); hw = W[:, BI['head']]; sg = np.sign(k[:, 0]); G = FC.weight; w = jaw_weight(); o = {}
    # jaw: turns about the joint in front of the ears, chin slides back a little
    ax = FC.at(v, (68, -22, 1592)); a = np.radians(15) * w; r = v - [0, ax[1], ax[2]]; c, s = np.cos(a), np.sin(a); d = np.zeros_like(v); d[:, 1] = r[:, 1] * c - r[:, 2] * s - r[:, 1]; d[:, 2] = r[:, 1] * s + r[:, 2] * c - r[:, 2]; d[:, 1] += .003 * w
    up = (1 - w); m = G((0, -150, 1592), (24, 16, 10)); d[:, 2] += .0022 * m * up; m = G((31, -132, 1578), (10, 14, 10)); d[:, 0] -= sg * .003 * m; d[:, 1] -= .001 * m; m = G((62, -92, 1588), (18, 28, 22)); d[:, 0] -= sg * .0025 * m; o['jaw'] = d * hw[:, None]
    # blink: every point of the upper lid turns about the eyeball onto the lower edge
    d = np.zeros_like(v); ring = {}
    for S, g in (('L', 1), ('R', -1)):
        C, R = b['ball'][S]; R0, (u1, d1), (u2, d2), (u3, d3) = lid_curves(v, C, g); ring[S] = (R0, u1, d1, u2, d2, u3, d3); q, x, z, U, D, gap, near, mid, edge, dist = lid_space(v, C, R, g, ring[S]); inner = np.zeros(len(v), bool); inner[sv[2 if g > 0 else 3]] = True; upm = near & (z > mid); f = R / .0147
        fall = 1 - ss(.0008 * f, .0112 * f, z - U); fall = np.where(inner, 1 - ss(.004 * f, .013 * f, z - U), fall); t = -gap * .95 * fall * upm + gap * .05 * (1 - ss(0, .006, D - z)) * (near & (z <= mid)); d += roll(q, z, t * edge, 1.05)
        m = G((44, -127, 1682), (20, 14, 9), g) * upm * ~inner * ss(.006, .012, z - U); d[:, 2] -= .0010 * m
    free = 1 - np.isin(np.arange(len(v)), np.concatenate([ring[S][i] for S in 'LR' for i in range(1, 7)] + [sv[2], sv[3]])); o['blink'] = smooth(d, neighbours(), 3, .5, free * (np.abs(d).sum(1) > 0))
    # strain: brows pressed down and together, squint, wings of the nose up, lips drawn off clenched teeth
    d = np.zeros_like(v)
    def mv(c, r, x, y, z, mask=1): m = G(c, r) * mask / mm; d[:, 0] += m * x * sg; d[:, 1] += m * y; d[:, 2] += m * z
    ey = np.zeros(len(v), bool); ey[np.concatenate([sv[2], sv[3]])] = True
    mv((15, -141, 1688), (13, 13, 11), -2.6, -1.6, -3.2, ~ey); mv((40, -134, 1690), (24, 16, 10), -.8, -.6, -2.2, ~ey); mv((22, -146, 1622), (12, 14, 10), 1.6, .4, 2.2); mv((14, -138, 1650), (9, 12, 10), 0, -1, 1.2); mv((42, -124, 1634), (18, 16, 11), .4, -2.0, 2.4, ~ey)
    lip = np.exp(-(np.abs(k[:, 0]) / 27) ** 4) * (k[:, 1] < -70); u = lip * (1 - w) * np.exp(-((k[:, 2] - 1583) / 13.) ** 2); d[:, 2] += .0030 * u; d[:, 1] += .0010 * u; l = lip * w * np.exp(-((k[:, 2] - 1572) / 12.) ** 2); d[:, 2] -= .0030 * l; d[:, 1] += .0008 * l
    mv((32, -132, 1578), (12, 16, 13), 3.4, 2.2, .4); mv((45, -122, 1600), (12, 16, 18), 1.6, -.8, .8); mv((40, -110, 1545), (18, 24, 14), .8, 0, -.6)
    for S, g in (('L', 1), ('R', -1)): # squint by turning the lids, so they stay on the ball
        C, R = b['ball'][S]; q, x, z, U, D, gap, near, mid, edge, dist = lid_space(v, C, R, g, ring[S]); d += roll(q, z, np.where(z > mid, -.20 * gap * (1 - ss(.001, .011, z - U)), .17 * gap * (1 - ss(.001, .009, D - z))) * near * edge, 1.0)
    o['strain'] = d * (hw * (1 - ss(1722, 1750, k[:, 2])))[:, None]
    return o, ring, w
# ---------------------------------------------------------------- mouth, lashes, eyes
def affine(b, ids): k, _, _ = FC.canonical(); A = np.c_[k[ids], np.ones(len(ids))]; M, *_ = np.linalg.lstsq(A, b['v'][ids], rcond=None); return lambda p: np.c_[p, np.ones(len(p))] @ M
def grid(nu, nv, wrap=False): i = np.arange((nu - 1) * (nv - 1)); r = i // (nu - 1); c = i % (nu - 1); a = r * nu + c; return np.stack([a, a + 1, a + nu + 1, a + nu], 1)
def rect(r, uv): return np.stack([r[0] + uv[:, 0] * r[2], r[1] + uv[:, 1] * r[3]], 1)
def mouth(b, mo, jw):
    """teeth and tongue in canonical space carried into this mouth → verts, quads, uv, morphs"""
    k, sv, W = FC.canonical(); v = b['v']; T = affine(b, np.union1d(sv[7], sv[8])); ax = FC.at(v, (68, -22, 1592)); Vs, Fs, Us, js = [], [], [], []
    def add(p, f, uv, j): n = sum(len(q) for q in Vs); Vs.append(T(p)); Fs.append(f + n); Us.append(uv); js.append(np.full(len(p), j, float))
    nu = 41; t = np.linspace(-1, 1, nu); prof = [(-1.2, 0), (0, .04), (.9, .45), (.9, .75), (-.4, 1.0)]
    for upper in (1, 0):
        w, dep, y0, edge, root = (24.5, 27, -137.6, 1576.6, 1590) if upper else (22.5, 25, -135.2, 1577.4, 1565.5); P, U = [], []
        for out, h in prof:
            x = w * np.sin(t * 1.35) / np.sin(1.35); y = y0 + dep * (np.abs(t) ** 2.2); nrm = np.stack([np.gradient(y), -np.gradient(x)], 1); nrm /= np.linalg.norm(nrm, axis=1)[:, None]; nrm *= -np.sign(nrm[nu // 2, 1]) ; scal = .5 * np.abs(np.sin(t * np.pi * 5)) ** .5 if h < .1 else 1; e = edge + (root - edge) * h + (1 if upper else -1) * (1 - scal) * (.45 if h < .1 else 0) + (np.abs(t) ** 2) * (1.6 if upper else 1.0)
            P.append(np.stack([x + nrm[:, 0] * out, y + nrm[:, 1] * out, np.broadcast_to(e, x.shape)], 1)); U.append(np.stack([(t + 1) / 2, np.full(nu, (h * .46 + .02) if not upper else .52 + h * .46)], 1))
        f = grid(nu, len(prof)); add(np.concatenate(P), fix_winding(np.concatenate(P), f, np.array([0, -108, 1577.])), rect(TEETH, np.concatenate(U)), 0 if upper else 1)
    a, c = np.meshgrid(np.linspace(-1, 1, 9), np.linspace(0, 1, 7)); x = a * 17 * np.sqrt(np.clip(1 - (1 - c) ** 3, 0, 1)); y = -128 + c * 50; z = 1571 + 3.5 * np.sin(c * 2.6) - 5 * a * a - 1.2 * np.exp(-(a / .15) ** 2); q = np.stack([x, y, z], 2).reshape(-1, 3); add(q, fix_winding(q, grid(9, 7), np.array([0, -100, 1500.])), rect(TONGUE, np.stack([(a + 1) / 2, c], 2).reshape(-1, 2)), .92)
    V = np.concatenate(Vs); j = np.concatenate(js); a = np.radians(15) * j; r = V - [0, ax[1], ax[2]]; d = np.zeros_like(V); d[:, 1] = r[:, 1] * np.cos(a) - r[:, 2] * np.sin(a) - r[:, 1] + .003 * j; d[:, 2] = r[:, 1] * np.sin(a) + r[:, 2] * np.cos(a) - r[:, 2]; z = np.zeros_like(V); return V, np.concatenate(Fs), np.concatenate(Us), dict(jaw=d, blink=z, strain=z)
def fix_winding(V, F, out):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); c = V[F].mean(1) - out; return np.where(((n * c).sum(1) > 0)[:, None], F, F[:, ::-1])
def lashes(b, mo, ring, look):
    """thin curved blades along the lid edges"""
    v = b['v']; Vs, Fs, D = [], [], {n: [] for n in mo}; rng = np.random.default_rng(5)
    for S, g in (('L', 1), ('R', -1)):
        C, R = b['ball'][S]; _, u1, d1, u2, d2, u3, d3 = ring[S]
        for edge, n, L, up in ((u3, look.get('lash_n', 26), look.get('lash', 5.0), 1), (d2, look.get('lash_low', 0), look.get('lash', 5) * .30, -1)):
            if not n: continue
            p = v[edge]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; s /= s[-1]; at = lambda a, t: np.stack([np.interp(t, s, a[:, i]) for i in range(3)], 1); t = np.linspace(.08 if up > 0 else .25, .985, n) + rng.uniform(-.3, .3, n) / n; q = at(p, t); nr = q - C; nr /= np.linalg.norm(nr, axis=1)[:, None]; side = np.array([g, 0, 0]) * ((t - .42) * 1.5)[:, None]; fan = nr * [1, 1, .6] + side + [0, 0, -.02 * up]; fan /= np.linalg.norm(fan, axis=1)[:, None]; le = L / mm * (.55 + .55 * np.sin(np.clip(t, 0, 1) ** 1.3 * 2.5)) * rng.uniform(.8, 1.1, n); tan = np.cross(fan, [0, 0, 1.]); tan /= np.linalg.norm(tan, axis=1)[:, None]; hw = (look.get('lash_w', .24) / mm if up > 0 else .00013)
            a = q - fan * .0004; m = q + fan * (le * .55)[:, None] + np.array([0, 0, -up])[None] * (le * .06)[:, None]; e = q + fan * (le * .92)[:, None] + np.array([0, 0, up])[None] * (le * .42)[:, None]; V = np.stack([a - tan * hw, a + tan * hw, m + tan * hw * .75, m - tan * hw * .75, e], 1).reshape(-1, 3); o = sum(len(x) for x in Vs); i = np.arange(n)[:, None] * 5 + o; f = np.concatenate([i + [0, 1, 2, 3], ]); f3 = i + [3, 2, 4, 4]; Vs += [V, V]; b_ = n * 5; Fs += [f, f3, f[:, ::-1] + b_, np.stack([f3[:, 2], f3[:, 1], f3[:, 0], f3[:, 0]], 1) + b_] # own vertices for the back: a mesh drops doubled faces
            for name, d in [x for x in mo.items() for _ in (0, 1)]: dd = at(d[edge], t); D[name].append(np.repeat(dd, 5, 0) + (np.tile(np.array([0, 0, 0, 0, 1.])[:, None] * [0, 0, -.0022 * (up > 0)], (n, 1)) if name == 'blink' else 0))
    return np.concatenate(Vs), np.concatenate(Fs), {n: np.concatenate(x) for n, x in D.items()}
def eyes(b, ring, look):
    v = b['v']; Vs, Fs, Us, Cs = [], [], [], []; seg = 32; th = np.radians([0, 6, 12, 18, 24, 28, 32, 36, 41, 48, 57, 68, 80, 93, 106])
    for S, g in (('L', 1), ('R', -1)):
        C, R = b['ball'][S]; Rs = R * .862; _, u1, d1, *_ = ring[S]; ph = np.arange(seg) / seg * 2 * np.pi; tl = np.radians(33); P = [[0, -(R), 0]]; U = [[.5, .5]]
        for t in th[1:]:
            r = Rs * (1 + .16 * np.clip(1 - (t / tl) ** 2, 0, 1) ** 1.15); P += list(np.stack([r * np.sin(t) * np.cos(ph), np.full(seg, -r * np.cos(t)), r * np.sin(t) * np.sin(ph)], 1)); q = t / np.radians(110) * .5; q *= .95 / look.get('iris_s', 1.04); U += list(np.stack([.5 + q * np.cos(ph), .5 + q * np.sin(ph)], 1))
        P = np.array(P); xo = P[:, 0] * g / Rs; P[:, 0] *= 1 + np.where(xo > 0, .20, .10) * ss(.45, 1, np.abs(xo)); a = np.radians(2.2) * g; Rz = np.array([[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1]]); P = P @ Rz.T; e = np.arctan2(P[:, 2], -P[:, 1]); x = P[:, 0] * g; f = lambda i: ((v[i, 0] - C[0]) * g, np.arctan2(v[i, 2] - C[2], -(v[i, 1] - C[1]))); up = np.interp(x, *f(u1)); lo = np.interp(x, *f(d1)); front = P[:, 1] < 0; sh = .34 + .66 * ss(-.02, .34, up - e); sh *= .72 + .28 * ss(-.02, .14, e - lo); sh *= .6 + .4 * ss(0, .3, up - lo); sh = np.where(front, sh, .2); Cs.append(np.stack([sh, sh ** 1.12, sh ** 1.18], 1))
        n = sum(len(q) for q in Vs); j = np.arange(seg); k1 = (j + 1) % seg; T = [np.stack([np.zeros(seg, int), 1 + k1, 1 + j, 1 + j], 1)]
        for r in range(len(th) - 2): o = 1 + r * seg; T.append(np.stack([o + j, o + k1, o + seg + k1, o + seg + j], 1))
        F = np.concatenate(T); V = P + C; Fs.append(fix_winding(V, F, C) + n); Vs.append(V); Us.append(np.array(U))
    return np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Us), np.concatenate(Cs)
def polys(F): # quads where the last corner repeats are triangles
    l = np.where((F[:, 2] == F[:, 3]) | (F[:, 0] == F[:, 1]), 3, 4); out = []
    for f, n in zip(F, l): out += list(dict.fromkeys(f.tolist())) if n == 3 else f.tolist()
    return np.array(out), l
# ---------------------------------------------------------------- build
def free_normals(o, N): a = o.data.attributes.new('custom_normal', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', N.astype(np.float32).reshape(-1)); o.data.update()
def make(cid, tex=True, level=3):
    t0 = time.time(); s = reset(); spec = CAST[cid]; look = spec.get('skin', {}); uv, head = layout(); b = build(spec); uv = uv[corners(b['t'])]; d = base(b['t']); W = b['W']; F, l = d['lo_f'], d['lo_l']; st = np.r_[0, np.cumsum(l)[:-1]]; fi = np.repeat(np.arange(len(l)), l); out = f'{SRC}/parts/{cid}'; os.makedirs(out, exist_ok=True)
    # detailed surface; the low mesh is put exactly on it
    bpy.ops.object.select_all(action='DESELECT'); n = 'base_' + b['t']
    with bpy.data.libraries.load(os.path.join(SRC, 'base.blend')) as (_, q): q.objects = [n]
    bo = bpy.data.objects[n]; s.collection.objects.link(bo); assert len(bo.data.loops) == len(F)
    while bo.data.uv_layers: bo.data.uv_layers.remove(bo.data.uv_layers[0])
    bo.data.uv_layers.new(name='UV').data.foreach_set('uv', uv.astype(np.float32).reshape(-1)); next(m for m in bo.modifiers if m.type == 'MULTIRES').uv_smooth = 'NONE'
    hi, v = sculpted(b['t'], b['v'], level); v = np.array(b['v'], float) if cid[:3] == 'me_' else v.astype(float); b['v'] = v; # me: the game matches these vertices with build()['v']
    mo, ring, jw = morphs(b)
    lowo = mesh_obj('low', v, F, l, uv); N = np.empty(len(v) * 3, np.float32); lowo.data.vertices.foreach_get('normal', N); N = N.reshape(-1, 3).astype(float); lowo.hide_render = True
    # head
    hf = np.where(head)[0]; hc = head[fi]; ids = np.unique(F[hc]); mp = np.zeros(len(v), int); mp[ids] = np.arange(len(ids)); V = [v[ids]]; Fl = [mp[F[hc]]]; Ll = [l[hf]]; U = [uv[hc]]; Nn = [N[ids]]; Wt = [W[ids]]; D = {n: [x[ids]] for n, x in mo.items()}; Hd = np.zeros(len(BONES)); Hd[BI['head']] = 1; cnt = len(ids)
    mv, mf, mu, md = mouth(b, mo, jw); lv_, lf, ld = lashes(b, mo, ring, look)
    for (pv, pf, pu, pd) in ((mv, mf, mu, md), (lv_, lf, np.tile([LASH[0] + LASH[2] / 2, LASH[1] + LASH[3] / 2], (len(lv_), 1)), ld)):
        f, ln = polys(pf); tmp = mesh_obj('t', pv, f, ln); nn = np.empty(len(pv) * 3, np.float32); tmp.data.vertices.foreach_get('normal', nn); nn = nn.reshape(-1, 3); bpy.data.objects.remove(tmp)
        if pv is lv_: nn = np.tile([0, -.5, .86], (len(pv), 1))
        V.append(pv); Fl.append(f + cnt); Ll.append(ln); U.append(pu[f]); Nn.append(nn); Wt.append(np.tile(Hd, (len(pv), 1))); [D[n].append(pd[n]) for n in D]; cnt += len(pv)
    V = np.concatenate(V); ho = mesh_obj('head', V, np.concatenate(Fl), np.concatenate(Ll), np.concatenate(U)); free_normals(ho, np.concatenate(Nn)); X.give_weights(ho, np.concatenate(Wt)); ho['kind'] = 'skin'; ho['tex'] = 'head'; ho['texsize'] = 1024; ho['bump'] = 'skin'; ho.shape_key_add(name='Basis')
    for n, x in D.items(): kb = ho.shape_key_add(name=n); kb.value = 0; kb.data.foreach_set('co', (V + np.concatenate(x)).astype(np.float32).reshape(-1))
    # body
    bc = ~hc; ids2 = np.unique(F[bc]); mp2 = np.zeros(len(v), int); mp2[ids2] = np.arange(len(ids2)); bu = uv[bc].copy(); bu[:, 0] -= 2; bod = mesh_obj('body', v[ids2], mp2[F[bc]], l[~head], bu); free_normals(bod, N[ids2]); X.give_weights(bod, W[ids2]); bod['kind'] = 'skin'; bod['tex'] = 'body'; bod['texsize'] = 1024; bod['bump'] = 'skin'
    ev, ef, eu, ec = eyes(b, ring, look); f, ln = polys(ef); eo = mesh_obj('eyes', ev, f, ln, eu[f], ec); X.give_weights(eo, np.tile(Hd, (len(ev), 1))); eo['kind'] = 'eye'; eo['color'] = list(look.get('iris', (.09, .042, .02))); eo['rough'] = .12
    if cid[:3] == 'me_':
        for o in (ho, bod): o['tint'] = 'skin'; o['tint0'] = [(q / 12.92 if q <= .04045 else ((q + .055) / 1.055) ** 2.4) for q in (int(spec['tone'][i:i + 2], 16) / 255 for i in (1, 3, 5))]
    if tex:
        hm = hi.data; nv = len(hm.vertices); P = verts(hi).copy(); HN = np.empty(nv * 3, np.float32); hm.vertices.foreach_get('normal', HN); hf_ = np.empty(len(hm.loops), np.int32); hm.loops.foreach_get('vertex_index', hf_); hu = np.empty(len(hm.loops) * 2, np.float32); hm.uv_layers[0].data.foreach_get('uv', hu)
        hi.data.materials.clear(); hi.data.materials.append(material('ao')); a = hm.color_attributes.new('AO', 'FLOAT_COLOR', 'POINT'); hm.color_attributes.active_color = a
        for q in (ho, bod, lowo): q.hide_render = True
        wd = bpy.data.worlds.new('w'); s.world = wd; wd.light_settings.distance = .10; s.cycles.samples = 48; s.render.bake.target = 'VERTEX_COLORS'; bpy.ops.object.select_all(action='DESELECT'); hi.hide_render = False; hi.select_set(True); bpy.context.view_layer.objects.active = hi; bpy.ops.object.bake(type='AO', target='VERTEX_COLORS'); ao = np.empty(nv * 4, np.float32); hm.color_attributes['AO'].data.foreach_get('color', ao); ao = ao.reshape(-1, 4)[:, 0]
        lt = lowo.data; lt.calc_loop_triangles(); tr = np.empty(len(lt.loop_triangles) * 3, np.int32); lt.loop_triangles.foreach_get('loops', tr); J = {q: list(map(float, x)) for q, x in b['J'].items()}
        os.makedirs(f'{SRC}/tmp', exist_ok=True); np.savez(f'{SRC}/tmp/skin_{cid}.npz', P=P, N=HN.reshape(-1, 3), F=hf_, uv=hu.reshape(-1, 2), ao=ao, lv=v, lN=N, lf=F, luv=uv, tri=tr.reshape(-1, 3), can=FC.canonical()[0], jn=list(J), jp=np.array(list(J.values())), lidU=FC.canonical()[0][ring['L'][3]], lidD=FC.canonical()[0][ring['L'][4]], head=head[fi][tr.reshape(-1, 3)[:, 0]], W=W.astype(np.float32), ls=d['lo_s'][fi][tr.reshape(-1, 3)[:, 0]])
    for o in list(bpy.data.objects):
        if o not in (ho, bod, eo): bpy.data.objects.remove(o)
        else: o.data.materials.clear(); o.hide_render = False
    for x in ho.data.shape_keys.key_blocks: x.value = 0
    bpy.data.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=f'{out}/skin.blend', compress=True); print('SKIN', cid, 'head', len(V), 'body', len(ids2), 'eyes', len(ev), 'time', round(time.time() - t0, 1))
if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('--ids', required=True); a.add_argument('--notex', action='store_true'); a.add_argument('--geo', action='store_true', help='leave the arrays for skin_tex.py but do not run it'); a.add_argument('--level', type=int, default=3); A = a.parse_args(sys.argv[sys.argv.index('--') + 1:]); jobs = []
    for cid in A.ids.split(','): make(cid, not A.notex, A.level); jobs.append(cid)
    if not A.notex and not A.geo: subprocess.run(['python', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'skin_tex.py'), ','.join(jobs)], check=False)
