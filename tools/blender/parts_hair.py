# Hair, beards, brows and the head towel → blender_src/parts/<id>/hair.blend
# blender -b --factory-startup -P tools/blender/parts_hair.py -- --ids ice,basil
# Hair = strand cards (atlas from hair_tex.py) laid along flow lines over a thin scalp cap. Every position comes from the mesh of build(CAST[id]):
# eyes, ears, jaw and lip contours are measured, so the script can be re-run after the faces change.
import os, sys, argparse, math, json; sys.path.insert(0, os.path.dirname(__file__))
from body import *; from cast import CAST; import export as X
from hair_tex import TILES
from mathutils.bvhtree import BVHTree
import face as FC
lerp = lambda a, b, t: a + (b - a) * t
ss = lambda a, b, t: (lambda q: q * q * (3 - 2 * q))(np.clip((np.asarray(t, float) - a) / (b - a), 0, 1))
def unit(a): a = np.asarray(a, float); return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)
def lin(h): c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]); return np.where(c < .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
UVT = {k: (a / 512, 1 - d / 512, c / 512, 1 - b / 512) for k, (a, b, c, d) in TILES.items()} # u0, v0 (tip), u1, v1 (root)

class Head:
    """the bare head: surface queries plus measured landmarks"""
    def __init__(s, b):
        d = base(b['t']); s.b = b; v = s.v = b['v']; fi = np.repeat(np.arange(len(d['lo_l'])), d['lo_l']); st = np.r_[0, np.cumsum(d['lo_l'])[:-1]]; S = setverts(b['t']); z0 = b['J']['neck'][2] - .06
        P = [d['lo_f'][a:a + n].tolist() for a, n in zip(st, d['lo_l'])]; fs = d['lo_s']; zc = np.array([v[p][:, 2].mean() for p in P])
        nrm = np.zeros_like(v); 
        for p in P: a = v[p]; nrm[p] += np.cross(a[2] - a[0], a[3 % len(p)] - a[1])
        s.n = unit(nrm); vl = [tuple(q) for q in v]
        s.sk = [p for p, f, z in zip(P, fs, zc) if f in (1, 2, 3, 17, 22) and z > z0]; s.all = [p for p, f, z in zip(P, fs, zc) if f in (1, 2, 3, 4, 5, 17, 22) and z > z0]
        s.Tm = BVHTree.FromPolygons(vl, [p for p, z in zip(P, zc) if z > z0]); s.T = BVHTree.FromPolygons(vl, s.sk); s.Te = BVHTree.FromPolygons(vl, s.all); s.jawv = S[22]
        s.eye = {k: b['eye'][k].mean(0) for k in 'LR'}; s.ez = s.eye['L'][2]; s.ex = s.eye['L'][0]
        e = v[S[4]] if v[S[4]][:, 0].mean() > 0 else v[S[5]]; s.ear = dict(y0=e[:, 1].min(), y1=e[:, 1].max(), z0=e[:, 2].min(), z1=e[:, 2].max(), x=np.median(e[:, 0]), yc=e[:, 1].mean(), zc=e[:, 2].mean())
        sk = v[S[17]]; s.top = sk[:, 2].max(); s.back = sk[sk[:, 2] > s.ez][:, 1].max(); s.C = np.array([0, s.ear['yc'] - .002, s.ez + .030])
        s.chin = v[S[22]][np.argmin(v[S[22]][:, 2])]; s.S = S
        # mouth: the contour where the lips meet the inner mouth bag
        up = np.intersect1d(S[17], S[7]); lo = np.intersect1d(S[22], S[8]); s.mouth = v[up] if len(up) else v[S[7]]; s.mz = np.median(s.mouth[:, 2]); s.mx = np.abs(s.mouth[:, 0]).max(); s.mlo = v[lo] if len(lo) else s.mouth
        s.nose = sk[np.argmin(np.where(np.abs(sk[:, 0]) < .02, sk[:, 1], 9))]
    def cn(s, p):
        """point on this fighter's skin for a position (mm) on the canonical un-shaped head: follows whatever face.py does"""
        k = FC.canonical()[0]; p = np.asarray(p, float); d = np.linalg.norm(k - p, axis=1); i = np.argsort(d)[:5]; w = 1 / (d[i] + .5) ** 2; q = p / 1000 + ((s.v[i] - k[i] / 1000) * w[:, None]).sum(0) / w.sum(); return s.near(q)[:2]
    def line(s, pts, n):
        """n evenly spread skin points (p, normal) along a canonical polyline"""
        a = np.array(pts, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))]; r = [s.cn([np.interp(q * t[-1], t, a[:, j]) for j in range(3)]) for q in np.linspace(0, 1, n)]; return np.array([x[0] for x in r]), np.array([x[1] for x in r])
    def near(s, p, T=None):
        q, n, i, d = (T or s.T).find_nearest(Vector(p)); f = s.sk[i] if T is None else s.all[i]; a = s.v[f]; w = 1 / (np.linalg.norm(a - np.array(q), axis=1) + 1e-5) ** 2; m = unit((s.n[f] * w[:, None]).sum(0)); m = m if m @ np.array(n) > 0 else np.array(n); return np.array(q), m, d if (np.asarray(p) - np.array(q)) @ np.array(n) >= 0 else -d
    def outer(s, p, n): return s.Tm.ray_cast(Vector(np.asarray(p) + n * .0012), Vector(n), .035)[0] is None # False inside the mouth, nostrils and ears
    def ray(s, d, C=None):
        """surface point seen from the skull centre in direction d"""
        C = s.C if C is None else C; d = unit(d); h = s.T.ray_cast(Vector(C + d * .4), Vector(-d), .4); p = np.array(h[0]) if h[0] else C + d * .09; return s.near(p)[:2]
    def front(s, x, z): h = s.T.ray_cast(Vector((x, -.5, z)), Vector((0, 1, 0)), .6); return (np.array(h[0]), s.near(h[0])[1]) if h[0] else (None, None)
    def lift(s, p, h, T=None):
        """push p out until it is h above the skin"""
        q, n, d = s.near(p, T); return p if d >= h else q + n * h
    def az(s, p): return np.degrees(np.arctan2(np.asarray(p)[..., 0], -(np.asarray(p)[..., 1] - s.C[1])))
    def hairline(s, pts, jag=.0025, seed=1):
        """pts: [(azimuth 0 = front … 180 = nape, height)] for one side → callable z(azimuth) and a dense line on the skin"""
        a, z = np.array(pts, float).T; r = np.random.default_rng(seed).uniform(0, 6.28, 6)
        s.hz = lambda q: np.interp(np.abs(q), a, z) + jag * (np.sin(np.radians(q) * 9 + r[0]) + .6 * np.sin(np.radians(q) * 17 + r[1]) + .5 * np.sin(np.radians(q) * 31 + r[2])) * (np.abs(q) < 60)
        L = []
        for q in np.linspace(-180, 180, 361)[:-1]: t = np.radians(q); d = np.array([np.sin(t), -np.cos(t), 0]); h = s.T.ray_cast(Vector(np.array([0, s.C[1], s.hz(q)]) + d * .3), Vector(-d), .3) if abs(q) < 100 else s.T.ray_cast(Vector((0, s.C[1] + .02, s.hz(q))), Vector(d), .2); L.append(np.array(h[0]) if h[0] else np.array([0, s.C[1], s.hz(q)]) + d * .08)
        s.hl = np.array(L); s.hn = np.array([s.near(p)[1] for p in L]); return s
    def inside(s, p):
        """signed distance to the hairline, positive on the scalp"""
        p = np.asarray(p); d = np.linalg.norm(s.hl - p, axis=1).min(); return d if p[2] > s.hz(s.az(p)) else -d
    def line_std(s, front=.066, recess=.066, temple=.050, side=.004, ear=.007, nape=-.012):
        """a natural hairline from landmarks; heights are offsets from the eyes, sideburn from the eyes, nape from the ear lobe"""
        E = s.ear; f = s.az([E['x'], E['y0'] - .004, 0]); z = s.ez; return [(0, z + front), (18, z + front + .001), (36, z + recess), (48, z + temple), (f - 13, z + temple * .55), (f - 9, z + side), (f - 1, z + side), (f + 3, E['z1'] + ear * .4), (90, E['z1'] + ear), (108, E['z1'] + ear * .2), (118, E['zc'] + .006), (127, E['z0'] + .004), (145, E['z0'] + nape * .5), (180, E['z0'] + nape)]
    def scatter(s, gap, rng, jit=.35):
        """evenly spread points on the whole skull: (p, n, signed distance to the hairline)"""
        n = int(4 * np.pi * .1 ** 2 / gap ** 2); i = np.arange(n) + .5; z = 1 - 2 * i / n; a = i * 2.399963; o = []
        for k in range(n):
            r = math.sqrt(1 - z[k] ** 2); d = np.array([r * math.cos(a[k]), r * math.sin(a[k]), z[k]]) + rng.normal(0, jit * gap / .1, 3)
            if d[2] < -.75: continue
            p, m = s.ray(d); o.append((p, m, s.inside(p)))
        return o

class Cards:
    def __init__(s): s.V, s.N, s.U, s.C, s.F, s.R, s.n, s.count, s.face = [], [], [], [], [], [], 0, 0, False
    def add(s, P, up, w, tile, col, v=(0, 1), bow=.22, round=.5, cols=3, twist=0, flip=False, ao=(1, 1), uc=(0, 1)):
        """P (k,3) centre line root→tip, up (k,3) outward direction, w width (scalar or k), col (k,3) or (root, tip) colours"""
        P = np.asarray(P, float); k = len(P); up = np.broadcast_to(unit(up), P.shape); T = unit(np.gradient(P, axis=0)); S = unit(np.cross(T, up)); U = unit(np.cross(S, T)); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = t / max(t[-1], 1e-9)
        if np.any(twist): a = np.radians(np.asarray(twist) * (t if np.ndim(twist) == 0 else 1))[:, None]; S, U = S * np.cos(a) + U * np.sin(a), U * np.cos(a) - S * np.sin(a)
        w = np.broadcast_to(np.asarray(w, float), (k,)); X_ = np.array([-1, 1.] if cols == 2 else [-1, 0, 1.]); u0, v0, u1, v1 = UVT[tile]; m = 2.5 / 512; u0 += m; u1 -= m
        if flip: u0, u1 = u1, u0
        u0, u1 = lerp(u0, u1, uc[0]), lerp(u0, u1, uc[1]); col = np.asarray(col); C = np.array([np.interp(t, np.linspace(0, 1, len(col)), col[:, q]) for q in range(3)]).T; A = np.interp(t, np.linspace(0, 1, len(ao)), ao)
        for x in X_:
            s.V.append(P + S * (x * w / 2)[:, None] + U * ((1 - x * x) * bow * w / 2)[:, None] * (cols == 3)); s.N.append(unit(U * 0 + up + S * x * round)); s.U.append(np.c_[np.full(k, lerp(u0, u1, (x + 1) / 2)), v1 + (v0 - v1) * lerp(v[0], v[1], t)]); s.C.append(C * A[:, None])
        m = len(X_); s.R.append(np.repeat(P[:1] if s.face else P[:1] * np.nan, m * k, 0))
        for j in range(m - 1):
            for i in range(k - 1): a = s.n + j * k + i; s.F.append((a, a + k, a + k + 1, a + 1))
        s.n += m * k; s.count += 1
    def grid(s, V, N, U, C, wrap=False, mask=None):
        """V (r,c,3) quad grid"""
        r, c = V.shape[:2]; i0 = s.n; s.R.append(np.asarray(V, float).reshape(-1, 3) * (1 if s.face else np.nan))
        for a, l in ((V, s.V), (N, s.N), (U, s.U), (C, s.C)): l.append(np.asarray(a, float).reshape(r * c, -1))
        for i in range(r - 1):
            for j in range(c - (not wrap)):
                q = (j + 1) % c
                if mask is None or mask[i, j]: s.F.append((i0 + i * c + j, i0 + (i + 1) * c + j, i0 + (i + 1) * c + q, i0 + i * c + q))
        s.n += r * c
    def build(s, name, b, neck=True):
        V, N, U, C = (np.concatenate(a) for a in (s.V, s.N, s.U, s.C)); F = np.array(s.F); o = mesh_obj(name, V, F, uv=U[F.reshape(-1)], col=np.clip(C, 0.0008, 1)); o.data.normals_split_custom_set_from_vertices([tuple(q) for q in unit(N)])
        o['kind'] = 'hair'; o['tex'] = 'strands'; o['texsize'] = 512; o['alpha'] = 1; o['rough'] = .5; o.data.materials.append(material(name, (.05, .05, .05)))
        # weights: hair close to the neck moves with the skin below it; buns and everything on the skull stay with the head
        H = Head(b); R_ = np.concatenate(s.R); Q = np.where(np.isnan(R_), V, R_); W = np.zeros((len(V), len(BONES))); h, nk = BI['head'], BI['neck']; W[:, h] = 1
        for i in np.where(Q[:, 2] < b['J']['head'][2] + .03)[0]:
            q, n, d = H.near(Q[i]); e = np.linalg.norm(H.v - q, axis=1); k = np.argsort(e)[:4]; w = b['W'][k][:, [h, nk]].sum(0) if 0 else np.average(b['W'][k], axis=0, weights=1 / (e[k] + 1e-4)); a = float(np.clip(1 - w[h], 0, 1)) * (1 - float(ss(.010, .020, d))); W[i, h], W[i, nk] = 1 - a, a
        X.give_weights(o, W); s.morph(o, V, b); print('HAIR', name, 'cards', s.count, 'verts', len(V), 'tris', 2 * len(F)); return o

    def morph(s, o, V, b):
        """facial hair rides on the skin's morphs (needs a finished skin part)"""
        f = f"{SRC}/parts/{b['id']}/skin.blend"; R = np.concatenate(s.R); j = np.where(~np.isnan(R[:, 0]))[0]
        if not len(j) or not os.path.exists(f): return
        from mathutils.kdtree import KDTree
        with bpy.data.libraries.load(f) as (a, t): t.objects = list(a.objects)
        for q in t.objects:
            if not q or q.type != 'MESH' or q.get('kind') != 'skin' or not q.data.shape_keys: continue
            K = q.data.shape_keys.key_blocks; g = lambda k: (lambda a: (k.data.foreach_get('co', a), a.reshape(-1, 3))[1])(np.empty(len(k.data) * 3, np.float32)); B = g(K[0]); i = np.where(B[:, 2] > b['J']['neck'][2])[0]; t = KDTree(len(i)); [t.insert(B[a], int(a)) for a in i]; t.balance(); o.shape_key_add(name='Basis')
            u, inv = np.unique(R[j].round(5), axis=0, return_inverse=True); nn = [t.find_n(p, 4) for p in u]
            for k in K[1:]:
                D = g(k) - B; d = np.array([np.average(D[[a[1] for a in q_]], axis=0, weights=[1 / (a[2] + 1e-4) for a in q_]) for q_ in nn])[inv.reshape(-1)]
                if np.abs(d).max() < 3e-4: continue
                x = V.copy(); x[j] += d; o.shape_key_add(name=k.name).data.foreach_set('co', x.astype(np.float32).reshape(-1)); print('MORPH', k.name, np.abs(d).max().round(4))
            break

class Style:
    """shared building blocks for one fighter"""
    def __init__(s, cid, b, root, tip, seed=0):
        s.id, s.b, s.h, s.k, s.rng = cid, b, Head(b), Cards(), np.random.default_rng(100 + seed); s.info = {}; s.root, s.tip = lin(root), lin(tip)
    def tint(s, var=.11, k=1., root=None, tip=None, hue=.015):
        j = max(.35, 1 + s.rng.normal(0, var)) * k * (1 + s.rng.normal(0, hue, 3)); return (s.root if root is None else root) * j, (s.tip if tip is None else tip) * j
    def flow(s, p, F, L, H, n=8, sub=3, ear=.0014):
        """walk over the scalp from p along the field F(p, n) for length L; H(t) = height above the skin → points, outward normals"""
        q, m, _ = s.h.near(p); P, N = [], []; k = (n - 1) * sub; D = None
        for i in range(k + 1):
            t = i / k
            s.q = q # H may look at the current scalp point
            if i % sub == 0: x = q + m * H(t); x = s.h.lift(x, ear, s.h.Te) if abs(s.h.az(q)) > 60 and abs(s.h.az(q)) < 130 and q[2] < s.h.ear['z1'] + .02 else x; P.append(x); N.append(m)
            d = np.asarray(F(q, m), float); d = unit(d - m * (d @ m)); D = d if D is None else unit(D * .4 + d * .6); q, m, _ = s.h.near(q + D * L / k)
        return np.array(P), np.array(N)
    def cap(s, inset=.004, h=.0016, col=None, rows=9, segs=72, vr=(.12, .5), zmin=None):
        """opaque strand-textured under-layer, tucked just inside the hairline"""
        H = s.h; cd = unit([0, .25, 1]); V = np.zeros((rows, segs, 3)); N = V.copy(); U = np.zeros((rows, segs, 2)); C = V.copy(); c = s.root * .55 if col is None else col; u0, v0, u1, v1 = UVT['A']; ix = np.linspace(0, len(H.hl), segs, endpoint=False).astype(int)
        for j, i in enumerate(ix):
            d0 = unit(H.hl[i] - H.C); a = math.acos(np.clip(d0 @ cd, -1, 1)); t0 = (inset(abs(H.az(H.hl[i]))) if callable(inset) else inset) / .1 / a
            if zmin: t0 = next((t for t in np.linspace(t0, .9, 80) if (lambda q: q[2] > zmin(H.az(q)))(H.ray((math.sin((1 - t) * a) * d0 + math.sin(t * a) * cd) / math.sin(a))[0])), t0)
            for r in range(rows): t = t0 + (1 - t0) * (r / (rows - 1)) * .995; d = (math.sin((1 - t) * a) * d0 + math.sin(t * a) * cd) / math.sin(a); p, n = H.ray(d); V[r, j] = p + n * (h if r else .0004); N[r, j] = n; f = j * 6 / segs % 1; f = 1 - abs(2 * f - 1); U[r, j] = lerp(u0, u1, .06 + .88 * f), lerp(v1, v0, lerp(*vr, r / rows)); C[r, j] = c
        s.k.grid(V, N, U, C, wrap=True); return s
    def rim(s, wide=.012, out=.002, h=.0009, col=None, rows=3, segs=108, rep=5, vr=((0, .86), (.4, .34), (1, .02)), az=None, cg=None):
        """clipped hair fading into the skin along the hairline; wide may depend on the azimuth"""
        H = s.h; cd = unit([0, .2, 1]); ix = np.linspace(0, len(H.hl), segs, endpoint=False).astype(int); V = np.zeros((rows, segs, 3)); N = V.copy(); U = np.zeros((rows, segs, 2)); C = V.copy(); c = s.root if col is None else col; u0, v0, u1, v1 = UVT['K']
        if len(vr) > 2: rows = 10 if callable(wide) else 3; fr = np.linspace(0, 1, rows); vv = np.interp(fr, *np.array(vr).T)
        else: fr = np.linspace(0, 1, rows); vv = lerp(vr[0], vr[1], fr)
        V = np.zeros((rows, segs, 3)); N = V.copy(); U = np.zeros((rows, segs, 2)); C = V.copy()
        for j, i in enumerate(ix):
            p0 = H.hl[i]; q = abs(H.az(p0)); w = wide(q) if callable(wide) else wide; o_ = out(q) if callable(out) else out; d0 = unit(p0 - H.C); a = math.acos(np.clip(d0 @ cd, -1, 1))
            for r in range(rows): f = fr[r]; t = lerp(-o_, w, f) / .1 / a; d = (math.sin((1 - t) * a) * d0 + math.sin(t * a) * cd) / math.sin(a); p, n = H.ray(d); V[r, j] = p + n * lerp(.0003, h, min(1, f * 2)); N[r, j] = n; g = j * rep * 2 / segs % 2; g = min(g, 2 - g); U[r, j] = lerp(u0, u1, .03 + .94 * g), lerp(v1, v0, vv[r]); C[r, j] = c * (cg(f) if cg else 1)
        m = None if az is None else np.array([[az(abs(H.az(H.hl[i]))) for i in ix]] * rows); s.k.grid(V, N, U, C, wrap=True, mask=m); return s
    def burn(s, p): a = abs(s.h.az(p)); return a < 92 and a > 50 and p[2] < s.h.ear['z1'] + .010 and p[1] > s.h.ear['y0'] - .035
    def burns(s, L=.017, gap=.0062, h=.0016, k=.9, tiles='LLI', base=.0005):
        """sideburns and the short hair in front of the ear: down and back"""
        H, rng = s.h, s.rng; E = H.ear; F = lambda p, n: np.array([0, .45, -1.])
        for i in range(int(2 * .05 * .06 / gap ** 2)):
            g = 1 if i % 2 else -1; h0 = H.T.ray_cast(Vector((g * .2, rng.uniform(E['y0'] - .035, E['y0'] + .012), rng.uniform(H.ez - .042, E['z1'] + .018))), Vector((-g, 0, 0)), .2)
            if not h0[0]: continue
            p = np.array(h0[0]); d = H.inside(p)
            low = float(ss(H.ez - .032, H.ez + .012, p[2]))
            if low < .95 and p[1] > E['y0'] - .004: continue
            if low < .5 and (d < .0055 or rng.random() < .35): continue
            if d > .003: P, N = s.flow(p, F, L * lerp(.55, 1, low) * rng.uniform(.8, 1.2) * (1 if p[2] > H.ez + .012 else .6), lambda t: lerp(.0005, base, float(ss(.003, .009, d))) + h * t, n=4, ear=.0008); s.k.add(P, N, rng.uniform(.010, .013) * lerp(.4, 1, low), ('E' if low < .55 else tiles[rng.integers(3)]) if d > (.009 if tiles == 'LLI' else .0045) else 'L', s.tint(k=k, var=.05), cols=2, ao=(1, 1))
        return s
    def ear_edge(s, F, k=.9, rows=2, tl='IDC'):
        """two staggered rows of short hair that close the edge above and behind the ear, where the long cards start higher up"""
        H, rng = s.h, s.rng
        for r, (up, L) in enumerate(((.001, .026), (.008, .034), (.015, .050), (.023, .055))[:rows]):
            for i in range(r * 2 % 4, 360, 4):
                q = abs(H.az(H.hl[i]))
                if not 70 < q < 168: continue
                P, N = s.flow(H.hl[i] + [0, 0, up + rng.uniform(0, .003) - (.0035 if tl == 'AAB' else 0)], F, L * rng.uniform(.85, 1.15), lambda t: .0009 + (.0012 + .0018 * r) * t + (.0026 * min(1, t * 4) if r > 1 else 0), n=4); s.k.add(P, N, rng.uniform(.012, .016) * np.array([.95 if tl == 'AAB' else .45, 1, 1, .7]), tl[rng.integers(3)] if r or tl != 'IDC' else 'IDE'[rng.integers(3)], s.tint(k=k), cols=2, ao=(.8, .95, 1, 1))
        return s
    def hang(s, p, d, L, n=9, g=1.0, h=.004, wave=.004, sway=(0, 0, 0), hug=0):
        """free lock: leaves p in direction d, falls under gravity, never closer than h to the skin"""
        q = np.asarray(p, float).copy(); d = unit(d); P, N = [], []; ph = s.rng.random() * 6.28; k = (n - 1) * 2
        for i in range(k + 1):
            t = i / k; m = s.h.near(q, s.h.Te)
            if i: q = s.h.lift(q, h * min(1, t * 4), s.h.Te)
            if hug and m[2] > hug: q = q - m[1] * (m[2] - hug) * .5
            if i % 2 == 0: P.append(q.copy()); N.append(m[1])
            d = unit(d + (np.array([0, 0, -1.]) * g + np.asarray(sway)) * 5 / k); q = q + d * L / k + m[1] * wave / k * 6.28 * math.cos(ph + t * 6.28)
        P = np.array(P)
        for _ in range(2): P[1:-1] = P[1:-1] * .5 + (P[:-2] + P[2:]) * .25
        return P, np.array(N)
    def done(s, extra=()):
        o = [s.k.build('hair', s.b)] + [x for x in extra if x]; d = f'{SRC}/parts/{s.id}'; os.makedirs(d, exist_ok=True)
        for x in list(bpy.data.objects):
            if x not in o: bpy.data.objects.remove(x)
        json.dump(s.info, open(f'{d}/hair_info.json', 'w')); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=f'{d}/hair.blend', compress=True)

def slick(s, front=.016, crown=.012, back=.006, gap=.0215, nape=.02, loose=.15, var=.055, lite=False):
    """combed straight back with volume: long clumps over long clumps, all following one flow; lite: about half the vertices, for the custom fighter"""
    H, rng = s.h, s.rng; E = H.ear
    def F(p, n):
        w = ss(.01, .075, p[1]); lat = np.sign(p[0]) * ss(.0, .06, abs(p[0])); return unit(np.array([0, 1, 0]) * (1 - w) + np.array([-.10 * lat, .25, -1]) * w + np.array([0, 0, -.35]) * ss(.045, .075, abs(p[0])) * (1 - w) * .8)
    def vol(p): # height of the hairdo above this scalp point
        f = ss(H.back, -.09, p[1]); top = ss(H.ez + .035, H.top - .02, p[2]); return lerp(back, lerp(crown, front, ss(.0, .7, f)), top)
    s.cap(h=.0025, inset=.006, rows=8 if lite else 13, segs=54 if lite else 72, col=s.root * (.55 if s.root[1] < .1 else 1.02)).rim(wide=.009, out=.002, az=lambda a: a > 60, segs=72 if lite else 108).burns(tiles='IDI', h=.0024, L=.020, base=.0021 if s.root[1] > .1 and not lite else .0005, gap=.0076 if lite else .0062)
    def lay(p, d, hk, w, ln, tl, k, cols=3, n=7):
        edge = ss(0, .012, d); L = ln * rng.uniform(.85, 1.15); crest = float(ss(H.ez + .055, H.ez + .080, p[2])); vz = (lerp(hk, max(hk, .93), crest) if hk > .5 else hk) * rng.uniform(lerp(.88, .97, crest), lerp(1.12, 1.03, crest)) * (1 if p[1] < -.055 else .3 + .7 * float(ss(.004, .035, d)))
        def Hh(t): r = ss(0, .34, t); return .0010 + vol(s.q) * vz * (r if edge < .9 else 0.06 + .94 * r) * (1 - .35 * ss(.7, 1, t))
        if p[1] > .035: L = max(L, min(.20, (p[2] - H.hl[0][2] + .012) * 1.08)); n = n + (L > .14) * 2
        P, N = s.flow(p, F, L, Hh, n=n); zl = H.hl[0][2] - nape
        if P[-1][2] < zl: P, N = s.flow(p, F, L * max(.3, np.argmax(P[:, 2] < zl) / n), Hh, n=n)
        if hk == 1 and rng.random() < loose: q = np.linspace(0, 1, n) ** 3; P += N * (rng.uniform(.002, .006) * q)[:, None]
        x = w * lerp(1, .80, crest if hk > .5 else 0) * rng.uniform(.85, 1.15) * min(1, .25 + np.linalg.norm(np.diff(P, axis=0), axis=1).sum() / .07) * np.interp(np.linspace(0, 1, n), [0, .15, .4, .8, 1], [.55, .9, 1, .95, .65]); s.k.add(P, N, x, tl[rng.integers(len(tl))], s.tint(k=k, var=var), v=(.0 if edge > .5 else .06, 1), bow=lerp(.2, .12, crest), round=.3, flip=rng.random() < .5, ao=(.9 if edge < .9 else .7, .92, 1, 1, .92), twist=rng.normal(0, lerp(6, 3, crest)), cols=cols)
    s.ear_edge(F, k=.98, rows=2 if lite else 4); pts = H.scatter(gap, rng)
    for hk, w, ln, tl, k, keep, co, n in ((.40, .030, .13, 'AAB', .93, 1, 2, 7), (.75, .024, .155, 'AB', .97, .85, 3, 8), (1.0, .017, .17, 'BCD', 1.02, .8, 2, 8)) if not lite else ((.40, .036, .13, 'AAB', .93, 1, 2, 6), (.75, .030, .155, 'AB', .97, .85, 3, 7), (1.0, .020, .17, 'BCD', 1.02, .8, 2, 7)):
        for p, _, d in pts:
            if d > .004 and rng.random() < keep and not s.burn(p) and not (hk == 1 and abs(p[0]) > .045 and p[2] < H.ez + .06 and d > .03) and not (abs(H.az(p)) > 80 and d < (.018 if hk > .5 and 100 < abs(H.az(p)) < 160 else .014 if hk < .5 else .010)): lay(p + rng.normal(0, .005, 3), d, hk, w, ln, tl, k, co, n)
    for p, _, d in H.scatter(.0165 if lite else .0125, rng): # the side above and in front of the ear, where the long cards run thin
        if d > .005 and 48 < abs(H.az(p)) < 104 and H.ez - .004 < p[2] < H.ez + .066: lay(p, max(d, .02), .62, .013, .075, 'BDC', 1., 2, 5)
    for p, _, d in pts[::7 if lite else 4]: # loose single hairs over everything
        if d > .01 and not s.burn(p) and p[2] > H.ez + .035: P, N = s.flow(p + rng.normal(0, .006, 3), F, rng.uniform(.07, .12), lambda t: vol(s.q) * (.75 + .25 * min(1, t * 3)) + .0010 + .0010 * math.sin(t * 6), n=6); s.k.add(P, N, .017, 'EF'[rng.integers(2)], s.tint(k=1.08, var=var), cols=2, round=.2, v=(0, 1))
    # the front row: clumps that start exactly on the hairline
    for i in range(180 - 64, 180 + 65, 3 if lite else 2):
        P, N = s.flow(H.hl[i] + [0, 0, rng.uniform(-.0015, .0025)], F, rng.uniform(.018, .032), lambda t: .0005 + .0045 * t, n=4); s.k.add(P, N, rng.uniform(.0065, .0095), 'DEJ'[rng.integers(3)], s.tint(k=.97), cols=2)
    for i in (*range(0, 360, 5), *[a + g * j for a, g in ((180, 1), (180, -1)) for j in range(23, 58, 5)]):
        q = abs(H.az(H.hl[i]))
        if q < 62: lay(H.hl[i] + H.hn[i] * -.0005 + [0, .003, .002], 0, rng.uniform(.93, 1.02), .0145, .13, 'BCD', .98, 3, 7)
        if q > 162: lay(H.hl[i] + [0, 0, .006 + .012 * rng.random()], .02, 1.1, .022, .034, 'BCB', .95, 2, 5)
        if q < 62 or q > 88: P, N = s.flow(H.hl[i] + rng.normal(0, .001, 3), F, rng.uniform(.022, .038), lambda t: .0006 + (.004 if q < 55 else .0015) * t, n=4); s.k.add(P, N, rng.uniform(.008, .012), 'EDJ'[rng.integers(3)], s.tint(k=.9), cols=2)

def tuft(s, p, axis, up, L, w, n, tiles, k=1., bend=(0, 0, 0), base=.006, spread=.35, seg=5, shape=(.8, 1, .9, .6), conv=.75, v=(0, 1), vol=None, ao=(.45, .85, 1, 1)):
    """a clump: n cards from slightly different roots that meet at the tip"""
    rng = s.rng; a = unit(axis); x = unit(np.cross(a, up)); y = np.cross(x, a); tip = p + a * L + np.asarray(bend) * L; t = np.linspace(0, 1, seg)[:, None]; c0, c1 = s.tint(k=k)
    for i in range(n):
        f = i / n * 6.283 + rng.uniform(-.4, .4); o = x * math.cos(f) + y * math.sin(f); r = p + o * base * rng.uniform(.5, 1.1); l = rng.uniform(.82, 1.06); e = p + (tip - p) * l + o * base * (1 - conv) + rng.normal(0, .0015, 3); m = p + a * L * .5 * l + o * base * (1 + spread) * .9
        P = (1 - t) ** 2 * r + 2 * t * (1 - t) * m + t * t * e; U = o if vol is None else unit(o * .55 + vol); s.k.add(P, np.broadcast_to(U, P.shape), w * rng.uniform(.85, 1.15) * np.interp(t[:, 0], np.linspace(0, 1, len(shape)), shape), tiles[rng.integers(len(tiles))], (c0 * rng.uniform(.9, 1.1), c1 * rng.uniform(.9, 1.1)), v=v, bow=.3, round=.45, cols=3, flip=rng.random() < .5, ao=ao)

def lucky(b):
    s = Style('lucky', b, '#0d0a09', '#2a2220', 1); s.h.hairline(s.h.line_std(front=.064, recess=.071, temple=.054, side=-.022, nape=-.026), jag=.002)
    slick(s, front=.020, crown=.014, back=.0048); stache(s, L=.0085, h=.0009, thin=True); brows(s); s.done()
def landlord(b):
    s = Style('landlord', b, '#b4b5b8', '#d8dadd', 2); s.h.hairline(s.h.line_std(front=.066, recess=.076, temple=.058, side=-.022, nape=-.018), jag=.002)
    slick(s, front=.015, crown=.011, back=.0055, nape=.012, var=.028, gap=.0240); H = s.h; zl = H.hl[0][2] + .002
    for V in s.k.V: # nape hair ends inside the jacket collar
        m = (np.abs(H.az(V)) > 115) & (V[:, 2] < zl); V[m, 2] = zl - .013 * np.tanh((zl - V[m, 2]) / .016)
    s.root, s.tip = lin('#939497'), lin('#d3d5d8'); beard(s, 'goatee'); stache(s, L=.016, h=.0024); brows(s); s.done()

def bun(s, c, a, R, flat=.8, bands=3, wind=.62, n=34, col=None, k=1., w=.017, up=(0, 0, 1), stray=6):
    """hair wound into a knot around axis a: an opaque core plus overlapping bands that rise from the rim to the middle"""
    rng = s.rng; a = unit(a); x = unit(np.cross(up, a)); y = np.cross(a, x); root, tip = (s.root, s.tip) if col is None else col
    def pt(th, ph, r=1.):
        rr = R * r * (1 + .055 * np.cos(bands * th - 2.6 * ph)); d = np.cos(ph)[..., None] * (np.cos(th)[..., None] * x + np.sin(th)[..., None] * y); q = c + d * rr[..., None] + a * (np.sin(ph) * rr * flat - .20 * R * np.clip((ph - .9) / .67, 0, 1) ** 2)[..., None]; return q, unit(d + a * (np.sin(ph) / flat)[..., None])
    th, ph = np.meshgrid(np.linspace(0, 6.283, 20, endpoint=False), np.linspace(-1.1, 1.5, 9)); V, N = pt(th, ph, .93); u0, v0, u1, v1 = UVT['A']; f = np.abs(((th / 6.283 * 4) % 2) - 1); U = np.dstack([lerp(u0, u1, .06 + .88 * f), lerp(v1, v0, .12 + .06 * (ph + 1.1) + .0 * th)]); s.k.grid(V, N, U, np.broadcast_to(lerp(root, tip, .4) * .45, V.shape), wrap=True)
    for i in range(n):
        t = np.linspace(0, 1, 9); t0 = i / n * 6.283 * 3.0 + rng.uniform(-.2, .2); p0 = lerp(-.75, .55, (i % 5) / 4) + rng.uniform(-.1, .1); th = t0 + t * rng.uniform(2.4, 3.2) * wind * 1.5; ph = np.minimum(p0 + (1.45 - p0) * t ** 1.25, 1.42); V, N = pt(th, ph, 1.0 + rng.uniform(-.02, .05)); q = max(.6, 1 + rng.normal(0, .12)) * k
        s.k.add(V, N, w * rng.uniform(.8, 1.2) * np.interp(t, [0, .2, .7, 1], [.6, 1, .9, .45]), 'ABC'[rng.integers(3)], (lerp(root, tip, .25) * q, tip * q), v=(0, .95), bow=.28, round=.5, flip=rng.random() < .5, ao=(.55, 1, 1, .6))
    for i in range(stray):
        t = np.linspace(0, 1, 6); th = rng.uniform(0, 6.28) + t * rng.uniform(.8, 1.6); ph = rng.uniform(-.2, .9) + t * rng.uniform(-.5, .5); V, N = pt(th, ph, 1.05); V = V + N * (rng.uniform(.004, .012) * t[:, None] ** 2); s.k.add(V, N, .012, 'F', (tip * k, tip * k * 1.1), cols=2)

def gather(s, F, stop, w0, w1, H, tiles, starts, k=1., n=9, Lmax=.34, mix=(None, None), var=.1, fine=0, r0=.6):
    """long cards that run from the given roots along F until stop(p); widths shrink towards the knot"""
    rng = s.rng
    for p, d in starts:
        q, m, _ = s.h.near(p); Q, N, D = [q], [m], None
        for i in range(int(Lmax / .006)):
            if stop(q): break
            e = np.asarray(F(q, m), float); e = unit(e - m * (e @ m)); D = e if D is None else unit(D * .5 + e * .5); q, m, _ = s.h.near(q + D * .006); Q.append(q); N.append(m)
        if len(Q) < 4: continue
        j = np.linspace(0, len(Q) - 1, n); Q, N = (np.array([np.interp(j, np.arange(len(Q)), np.array(a)[:, c]) for c in range(3)]).T for a in (Q, N)); N = unit(N); t = np.linspace(0, 1, n); r = rng.uniform(.8, 1.2); P = Q + N * (np.array([H(x, u) for x, u in zip(Q, t)]) * r)[:, None] + N * .0008
        for i in range(n):
            if 62 < abs(s.h.az(P[i])) < 128 and P[i][2] < s.h.ear['z1'] + .012: P[i] = s.h.lift(P[i], .0022, s.h.Te)
        c = s.tint(k=k, var=var, root=mix[0], tip=mix[1]); g = np.interp(t, [0, .12, .5, 1], [w0 * r0, w0, lerp(w0, w1, .35), w1]) * rng.uniform(.85, 1.15)
        s.k.add(P, N, g, tiles[rng.integers(len(tiles))], c, v=(.09, .66 if not fine else 1), bow=.24, round=.5, flip=rng.random() < .5, ao=(.85, .95, 1, 1, .7), cols=3 if not fine else 2)

def scale(b):
    s = Style('scale', b, '#0b0807', '#2c211d', 3); H, rng, k = s.h, s.rng, s.k; E = H.ear; H.hairline(H.line_std(front=.062, recess=.064, temple=.050, side=-.014, nape=-.040), jag=.0018)
    A, An = H.ray(np.array([0, 1, 0]) + unit([0, 0, 1]) * ((E['zc'] - .004 - H.C[2]) / .1)); Ax = unit(An + [0, 0, .12]); R = .042; B = A + Ax * .022
    def F(p, n): w = ss(-.03, .06, p[1]); lat = ss(.02, .07, abs(p[0])); return np.array([0, 1, -.22 * lat]) * (1 - w) + unit(A - p) * w * 1.4
    stop = lambda p: np.linalg.norm(p - A) < R * .72
    vol = lambda p, t: (.0022 + .0075 * ss(H.ez + .05, H.top, p[2]) * ss(0, .25, t)) * (1 - .3 * ss(.8, 1, t))
    s.cap(h=.0020, inset=.006, segs=64).rim(wide=.009, out=.0015, segs=96); s.burns(L=.02, h=.0012)
    s.ear_edge(F); row = [(H.hl[i] - H.hn[i] * .0003 + [0, 0, .001], 0) for i in range(0, 360, 6) if not (66 < abs(H.az(H.hl[i])) < 84)]
    inner = [(p, d) for p, _, d in H.scatter(.030, rng) if d > .012 and not s.burn(p) and np.linalg.norm(p - A) > .06]
    gather(s, F, stop, .024, .013, lambda p, t: vol(p, t) * .55, 'AAB', [(p + [0, 0, .003], .01) for p, d in row[::1]], k=.7); gather(s, F, stop, .025, .012, lambda p, t: vol(p, t) * .85, 'AAB', inner, k=.9); gather(s, F, stop, .017, .009, lambda p, t: vol(p, t) * .95, 'BA', [(p + rng.normal(0, .008, 3), d) for p, d in inner if p[2] > H.ez + .05], k=1.); gather(s, F, stop, .013, .007, vol, 'BCAB', [(H.hl[i] + [0, 0, .001], 0) for i in range(2, 360, 5) if not (64 < abs(H.az(H.hl[i])) < 86)], k=1.05, var=.16)
    for i in range(0, 360, 4): # baby hair
        q = abs(H.az(H.hl[i]))
        if 62 < q < 86: continue
        P, N = s.flow(H.hl[i] - H.hn[i] * .0003 + rng.normal(0, .001, 3), F, rng.uniform(.02, .04), lambda t: .0005 + .0022 * t, n=5); k.add(P, N, rng.uniform(.007, .011), 'EDE'[rng.integers(3)], s.tint(k=.95), cols=2)
    bun(s, B, Ax, R, flat=.78, n=36, stray=9)
    for g in (-1, 1): # loose strands at the temples, thin ones at the nape
        for j, (z, L, w) in enumerate(((.040, .125, .010), (.034, .10, .008), (.046, .09, .007))[:3 if g > 0 else 2]):
            q = H.ray([g * math.sin(math.radians(56 + 5 * j)), -math.cos(math.radians(56 + 5 * j)), (z - .03) / .1])[0]; P, N = s.hang(q, [g * .5, -.35, .25], L, n=10, h=.005 + .001 * j, wave=.0045, sway=(0, -.10 + .12 * j, 0), g=1.0, hug=.012); k.add(P, N, w * np.array([.25, .5, .75, .8, .8, .75, .7, .6, .5, .35]), 'DEF'[j], s.tint(k=1.1), bow=.35, twist=rng.normal(0, 25))
    for a in (150, 168, -160, -146, 176): i = int(a) % 360 - 0; p = H.hl[(i + 180) % 360]; P, N = s.hang(p, [0, .5, -.4], rng.uniform(.022, .036), n=6, h=.003, wave=.004); k.add(P, N, .008, 'FE'[rng.integers(2)], s.tint(k=1.), cols=2)
    brows(s); s.info = dict(bun=B.round(4).tolist(), bun_axis=Ax.round(4).tolist(), bun_radius=R); s.done()

def basil(b):
    s = Style('basil', b, '#0e0908', '#2b1e19', 4); H, rng, k = s.h, s.rng, s.k; E = H.ear; green = (lin('#28612a'), lin('#7cc25a')); H.hairline(H.line_std(front=.060, recess=.062, temple=.048, side=-.014, nape=-.040), jag=.0018); R = .036; An = {}
    for g in (-1, 1): p, n = H.ray([g * .66, .10, .74]); An[g] = (p, unit(n + [g * .10, 0, .10]))
    sd = lambda p: 1 if p[0] > 0 else -1
    def F(p, n): g = sd(p); a = An[g][0] - p; w = ss(.16, .05, np.linalg.norm(a)); back = ss(.02, .08, p[1]); return unit(a) * (.5 + w) + np.array([g * .25 * (1 - back), .55 * (1 - back), .25 * back]) * (1 - w)
    stop = lambda p: np.linalg.norm(p - An[sd(p)][0]) < R * .70
    vol = lambda p, t: .0028 + .0065 * ss(H.ez + .04, H.top, p[2]) * math.sin(math.pi * min(1, t * .9 + .08))
    s.cap(h=.0024, inset=.005, segs=72, rows=20).rim(wide=.009, out=.0015, segs=96); s.burns(L=.018, h=.0012); hr = [i for i in range(360) if not (64 < abs(H.az(H.hl[i])) < 86)]; mix = (s.root, lerp(s.tip, green[0], .35))
    part = [np.array(H.ray([g * .035, -math.cos(a), math.sin(a)])[0]) for a in np.linspace(.62, 3.25, 26) for g in (-1, 1)] # both sides of the centre parting
    s.ear_edge(lambda p, n: np.array([0, .15, 1.]), k=.75, tl='AAB'); gather(s, F, stop, .025, .012, lambda p, t: vol(p, t) * .55, 'AAB', [(H.hl[i] + [0, 0, .003], .01) for i in hr[::6]] + [(p, .01) for p in part[::2]], k=.7, mix=mix)
    gather(s, F, stop, .018, .009, lambda p, t: vol(p, t) * .9, 'ABC', [(H.hl[i] + [0, 0, .001], 0) for i in hr[3::7]] + [(p, .0) for p in part[1::2]] + [(p, d) for p, _, d in H.scatter(.032, rng) if d > .015 and not s.burn(p) and abs(p[0]) > .012], k=1.0, mix=mix, var=.16)
    for i in hr[::5]: P, N = s.flow(H.hl[i] - H.hn[i] * .0003, F, rng.uniform(.02, .035), lambda t: .0005 + .002 * t, n=5); k.add(P, N, rng.uniform(.007, .011), 'ED'[rng.integers(2)], s.tint(k=.95), cols=2)
    for g in (-1, 1): # close the edge right above the ear: cards laid on the surface itself, solid from the first millimetre
        for q in range(82, 112, 2):
            t = math.radians(q * g); z0 = H.hz(q * g); P, N = [], []
            for dz in (-.0015, .006, .014, .022):
                h = H.T.ray_cast(Vector((0, H.C[1], z0 + dz)), Vector((math.sin(t), -math.cos(t), 0)), .2)
                if h[0]: c = np.array(h[0]); m = unit(c - [0, H.C[1], z0 + dz]); P.append(c + m * (.0020 + .05 * max(dz, 0))); N.append(m)
            if len(P) == 4: k.add(np.array(P), np.array(N), .0085 * np.array([.8, 1, 1, .9]), 'A', s.tint(k=.7, var=.05), v=(.10, .8), cols=2)
    for g in (-1, 1): p, n = An[g]; bun(s, p + n * .025, n, R, flat=.86, n=32, col=green, wind=.62 * g, up=(0, 1, 0), stray=7)
    tipc = lambda t0=.55: np.array([lerp(lerp(s.root, s.tip, q), lerp(green[0], green[1], ss(t0, 1, q)), ss(t0 - .15, t0 + .2, q)) for q in np.linspace(0, 1, 9)]) * max(.7, 1 + rng.normal(0, .12))
    FR = [(x, x * rng.uniform(1.05, 1.35), rng.uniform(.80, 1.0), rng.uniform(.008, .013), 'CDEDCE'[i % 6]) for i, x in enumerate(np.r_[np.linspace(-.043, .043, 15), np.linspace(-.032, .032, 6)] + rng.normal(0, .002, 21))]
    for j, (x0, x1, L, w, tl) in enumerate(FR): # wispy fringe that stops at the brows
        zs = H.ez + .080 - .010 * min(1, abs(x0) / .05) + rng.uniform(-.004, .010); ze = lerp(H.ez + .052, H.ez + .017 - .10 * max(0, abs(x0) - .02), L); P, N = [], []
        for t in np.linspace(0, 1, 8): u = t ** 1.05; q, n = H.front(lerp(x0, x1, u ** 1.5), lerp(zs, ze, u)); P.append(q + n * (.0030 + .0070 * math.sin(min(1, t * 1.05) * math.pi) ** .8 + .003 * t + .0012 * (j % 4))); N.append(n)
        k.add(P, N, w * np.interp(np.linspace(0, 1, 8), [0, .25, .8, 1], [.5, 1, .8, .5]), tl, tipc(.36), bow=.3, round=.5, flip=rng.random() < .5, ao=(.8, 1, 1, 1))
    for g in (-1, 1): # longer pieces that sweep from the fringe to the temples
        for j in range(5): a = math.radians(rng.uniform(33, 47)); q = H.ray([g * math.sin(a), -math.cos(a), rng.uniform(.42, .56)])[0]; P, N = s.hang(q, [g * 1.1, -.35, -.35], rng.uniform(.085, .125), n=9, h=.003 + .001 * j, wave=.002, sway=(g * .30, .30, 0), g=1.1, hug=.007); k.add(P, N, rng.uniform(.009, .012) * np.array([.5, .8, 1, 1, 1, .95, .85, .7, .5]), 'DCEDC'[j], tipc(.45), bow=.3, twist=rng.normal(0, 12), flip=rng.random() < .5)
    for g in (-1, 1): # side locks in front of the ears
        for j in range(7):
            a = math.radians(rng.uniform(57, 68)); q = H.ray([g * math.sin(a), -math.cos(a), rng.uniform(.25, .42)])[0]; P, N = s.hang(q, [g * .5, -.25, -.2], rng.uniform(.13, .18), n=9, h=.003 + .0012 * j, wave=.0035, sway=(0, rng.uniform(-.10, .06), 0), g=1.5, hug=.010); k.add(P, N, rng.uniform(.010, .017) * np.array([.45, .8, 1, 1, 1, .95, .85, .7, .5]), 'CDCBCDE'[j], tipc(.5), bow=.32, twist=rng.normal(0, 18), flip=rng.random() < .5)
    brows(s); s.info = {f'bun{"L" if g > 0 else "R"}': (An[g][0] + An[g][1] * .025).round(4).tolist() for g in (1, -1)}; s.done()

def ice(b):
    s = Style('ice', b, '#a48d5e', '#f3e4bc', 5); H, rng, k = s.h, s.rng, s.k; H.hairline(H.line_std(front=.062, recess=.063, temple=.052, side=-.018, nape=-.010), jag=.0018)
    ridge = lambda a: np.interp(abs(a), [0, 40, 60, 90, 130, 180], [H.ez + .055, H.ez + .056, H.ez + .070, H.ez + .076, H.ez + .070, H.ez + .062]) # where the fade ends and the long top begins; below it the painted scalp does the work
    s.cap(h=.0018, inset=lambda a: np.interp(a, [0, 40, 58, 90, 130, 180], [.008, .012, .056, .066, .096, .101]), col=lin('#a48d5e') * .85, vr=(.1, .5), rows=10, zmin=lambda a: ridge(a) + .007)
    W0 = np.array([.008, .058, 0]) # whorl at the crown: everything combs forward from it
    def D(p, n): f = np.array([.10, -1, 0]) * (1 - ss(.035, .075, p[1])) + unit(p - [W0[0], W0[1], H.top - .012]) * .6; return unit(f - n * (f @ n))
    G = [(p, rng.normal(0, .17), rng.uniform(.65, 1.4)) for p, _, d in H.scatter(.021, rng) if p[2] > H.ez + .04]; Gp = np.array([g[0] for g in G]) # neighbouring hairs share direction and lift: locks without outlines
    def lay(p, L, w, lift, tl, kk, n=5, jit=.10, var=.035):
        g = G[int(np.argmin(((Gp - p) ** 2).sum(1)))]; a = g[1] + rng.normal(0, jit); e = float(ss(-.004, .022, p[2] - ridge(H.az(p)))); lf = lift * g[2] * lerp(.35, 1, e) * rng.uniform(.8, 1.2)
        F = lambda q, m: (lambda f: f * math.cos(a) + np.cross(m, f) * math.sin(a))(D(q, m)) + np.array([0, 0, -.55]) * (1 - e)
        P, N = s.flow(p, F, L * lerp(.72, 1, e) * rng.uniform(.8, 1.2), lambda t: .0010 + lf * (t ** .85) * (1.15 - .35 * t), n=n); k.add(P, N, w * rng.uniform(.85, 1.2) * np.interp(np.linspace(0, 1, n), [0, .3, .75, 1], [.7, 1, .9, .65]), tl[rng.integers(len(tl))], s.tint(k=kk, var=var), cols=2, round=.35, flip=rng.random() < .5, ao=(.62, .86, 1, 1.02), twist=rng.normal(0, 10))
    for gap, L, w, lift, tl, kk, n in ((.0140, .028, .024, .004, 'AB', .90, 4), (.0092, .029, .0115, .0075, 'BDI', .97, 4), (.0082, .031, .0078, .0115, 'DEDI', 1.03, 5)):
        for p, _, d in H.scatter(gap, rng):
            if d > .003 and p[2] > ridge(H.az(p)) - .002: lay(p, L, w, lift, tl, kk, n)
    for a in range(-180, 180, 3): # soft lower edge of the top: thin short hairs that lie down over the fade
        if abs(a) < 48: continue
        for r in range(2):
            t = math.radians(a + rng.uniform(-1.5, 1.5)); z = ridge(a) + rng.uniform(-.004, .006) - .005 * r; h = H.T.ray_cast(Vector((0, H.C[1], z)), Vector((math.sin(t), -math.cos(t), 0)), .2)
            if h[0]: P, N = s.flow(np.array(h[0]), lambda q, m: np.array([0, -.45, -1.]), rng.uniform(.011, .018), lambda u: .0008 + (.0024 - .0014 * r) * u, n=3); k.add(P, N, rng.uniform(.007, .010), 'EDE'[rng.integers(3)] if r == 0 else 'LE'[rng.integers(2)], s.tint(k=.86, var=.04), cols=2, ao=(.85, 1))
    for i in range(-50, 51, 2): # front edge: fine uneven ends falling on the forehead
        p = H.hl[(i + 180) % 360] + [0, .006, rng.uniform(.004, .016)]; a = rng.normal(.06, .16); P, N = s.flow(p, lambda q, m: np.array([a, -.5, -1.]), rng.uniform(.018, .030), lambda t: .0025 + .0065 * math.sin(math.pi * min(1, .15 + .75 * t)), n=5); k.add(P, N, rng.uniform(.0065, .0095) * np.array([.7, 1, 1, .85, .6]), 'DEID'[rng.integers(4)], s.tint(k=rng.uniform(.96, 1.05), var=.03), cols=2, round=.35, flip=rng.random() < .5, ao=(.72, .92, 1, 1.02))
    brows(s); s.done()

def wrench(b):
    s = Style('wrench', b, '#0a0807', '#2b2321', 6); H, rng, k = s.h, s.rng, s.k; E = H.ear; H.hairline(H.line_std(front=.066, recess=.068, temple=.052, side=-.024, nape=-.030), jag=.002)
    def D(p, n): f = np.array([0, .3, -.1]) + unit(p - [0, .03, H.top + .02]) * np.array([.6, .8, .6]) * (1 - ss(-.02, -.07, p[1])) + np.array([p[0] * 6, .5, .6]) * ss(-.02, -.07, p[1]); return unit(f - n * (f @ n))
    s.cap(h=.0022).rim(wide=.012, out=.0015).burns(L=.016)
    pts = [(p, n, d) for p, n, d in H.scatter(.0165, rng) if d > .004 and not s.burn(p)]
    for p, n, d in pts: P, N = s.flow(p, D, .034, lambda t: .001 + .0045 * t, n=4); k.add(P, N, .026, 'AB'[rng.integers(2)], s.tint(k=.7), cols=2, ao=(.6, 1))
    for p, n, d in H.scatter(.0178, rng):
        if d < .003 or s.burn(p): continue
        if p[2] < H.ez + (.080 if abs(H.az(p)) > 35 else .062): # sides and back: short hair combed roughly back and down
            a = rng.normal(0, .38); G = lambda q, m: (lambda e: e * math.cos(a) + np.cross(m, e) * math.sin(a))(D(q, m)); P, N = s.flow(p, G, rng.uniform(.026, .040), lambda t: .0015 + .0065 * t ** 1.3 * (1 + rng.uniform(0, .0)), n=5); k.add(P, N, rng.uniform(.013, .019) * np.array([.7, 1, 1, .85, .6]), 'IBDC'[rng.integers(4)], s.tint(k=1.), cols=3, bow=.25, round=.3, flip=rng.random() < .5, ao=(.75, .95, 1, 1.1)); continue
        f = ss(H.ez + .050, H.ez + .092, p[2]); fr = ss(-.05, -.105, p[1]); L = lerp(.022, .041, f) * rng.uniform(.75, 1.22); a = rng.normal(0, .28, 3); ax = unit(n * lerp(.24, 1.0, f) + D(p, n) * lerp(1.0, .28, f) * (1 - .9 * fr) + np.array([0, 0, 1]) * .35 * f + np.array([0, -.10, .35]) * fr + a)
        tuft(s, p, ax, n if abs(ax @ n) < .9 else [0, 1, .1], L, lerp(.011, .0135, f), 3 if f < .4 else 5, 'CDEDC' if f > .4 else 'BDB', bend=D(p, n) * rng.uniform(.05, .28) + rng.normal(0, .05, 3), base=lerp(.004, .0085, f), spread=.25, conv=.9, vol=n * .5, k=rng.uniform(.9, 1.12), shape=(.9, 1, .85, .5), ao=(.5, .85, 1, 1.1), seg=4)
    for i in range(-58, 59, 4): p, n = H.hl[(i + 180) % 360], H.hn[(i + 180) % 360]; a = rng.normal(0, .25); P, N = s.flow(p + [0, .001, .001], lambda q, m: D(q, m) + [a, 0, .2], rng.uniform(.024, .036), lambda t: .0006 + .010 * t ** 1.5, n=5); k.add(P, N, rng.uniform(.011, .015) * np.array([.8, 1, 1, .85, .6]), 'IDC'[rng.integers(3)], s.tint(k=1.), v=(.04, 1), cols=2, ao=(.8, 1, 1, 1.1))
    for V in k.V: # hair lies flat where the goggle strap runs round the head
        for j in range(len(V)):
            z = V[j][2] - H.ez; a = abs(H.az(V[j])); w = float(ss(.022, .031, z) * (1 - ss(.070, .078, z)) * ss(32, 42, a))
            if w > .01: q, n, e = H.near(V[j]); V[j] = lerp(V[j], q + n * min(e, .0011 + .02 * e), w)
    brows(s); s.done()

def band_z(b, H):
    """top edge of drum's headband (front, back) and its height, read from the gear part when it exists"""
    f = f"{SRC}/parts/drum/gear.blend"; o = (H.ez + .079, H.ez + .062, .042)
    if not os.path.exists(f): return o
    with bpy.data.libraries.load(f) as (a, t): t.objects = [n for n in a.objects if n == 'gear']
    if not t.objects or t.objects[0] is None: return o
    v = np.array([q.co[:] for q in t.objects[0].data.vertices]); v = v[(v[:, 2] > H.ez + .012) & (v[:, 2] < H.top)]; a = np.abs(H.az(v)); F, B = v[a < 12], v[a > 165]; bpy.data.objects.remove(t.objects[0])
    return (F[:, 2].max(), B[:, 2].max(), F[:, 2].max() - F[:, 2].min()) if len(F) > 8 and len(B) > 8 and .02 < F[:, 2].max() - F[:, 2].min() < .07 else o

def drum(b):
    s = Style('drum', b, '#0c0908', '#2c221e', 7); H, rng, k = s.h, s.rng, s.k; E = H.ear; H.hairline(H.line_std(front=.066, recess=.07, temple=.05, side=-.012, nape=-.006), jag=0); M = []
    C0 = np.array([0, H.C[1] + .01, H.ez + .01])
    zf, zb, bh = band_z(b, H); top = lambda p: lerp(zf, zb, float(np.clip((p[1] - H.C[1]) / .19 + .5, 0, 1))) + .0015; bot = lambda p: top(p) - bh - .003; print('BAND', zf - H.ez, zb - H.ez, bh)
    a0 = next(a for a in np.linspace(.2, 1.5, 200) if (lambda q: q[2] > top(q) + .003)(H.ray([0, -math.cos(a), math.sin(a)], C0)[0])); a1 = math.radians(196); wd = lambda t: .026 * np.interp(t, [0, .12, .75, 1], [.55, 1, .95, .45])
    hh = lambda t: np.interp(t, [0, .08, .3, .6, .85, 1], [.034, .054, .070, .066, .048, .026])
    n = 40; mid = [H.ray([0, -math.cos(a), math.sin(a)], C0) for a in np.linspace(a0, a1, n)]
    V = np.zeros((n, 7, 3)); N = V.copy(); U = np.zeros((n, 7, 2)); u0, v0, u1, v1 = UVT['A'] # base strip
    for i, (p, m) in enumerate(mid):
        for j, x in enumerate(np.linspace(-1, 1, 7)): q, nn, _ = H.near(p + [x * wd(i / (n - 1)) * 1.05, 0, 0]); V[i, j] = q + nn * (.0004 if abs(x) == 1 else .003); V[i, j] = q + nn * (.0006 if bot(q) - .004 < q[2] < top(q) + .004 else .0004 if abs(x) == 1 else .003); N[i, j] = nn; U[i, j] = lerp(u0, u1, .1 + .8 * j / 6), lerp(v1, v0, .15 + .3 * abs((i / 8) % 2 - 1))
    k.grid(V, N, U, np.broadcast_to(s.root * .5, V.shape))
    T = [unit(mid[min(i + 1, n - 1)][0] - mid[max(i - 1, 0)][0]) for i in range(n)]
    for i, (p, m) in enumerate(mid):
        t = i / (n - 1)
        if bot(p) - .001 < p[2] < top(p) + .001: continue # under the headband
        side = 1 if p[2] > top(p) else -1; pin = float(ss(.030, .0, p[2] - top(p) if side > 0 else bot(p) - p[2])) # the band pushes the hair away from itself
        for x in (-1, -.55, 0, .55, 1):
            for r in range(2 if abs(x) < 1 else 1):
                if r and i % 2: continue
                q, nn, _ = H.near(p + [x * wd(t) + rng.normal(0, .0015), 0, 0] + T[i] * rng.uniform(-.003, .003)); L = hh(t) * lerp(1, .62, abs(x) ** 1.5) * rng.uniform(.86, 1.12); ax = unit(m + np.array([x * .30 + rng.normal(0, .05), 0, 0]) + T[i] * (lerp(.10, .38, t) * (1 - pin) + rng.normal(0, .10)) + np.array([0, 0, side * .42 * pin])); g = np.sign(x) if x else rng.choice([-1, 1]); u = np.linspace(0, 1, 6)[:, None]; P = q + ax * L * u + T[i] * L * .18 * u ** 2 + np.array([-x * .16 * L, 0, 0]) * u ** 2
                for q_ in P: q_[2] = max(q_[2], top(q_) + .001 + .02 * np.linalg.norm(q_ - q)) if side > 0 else min(q_[2], bot(q_) - .001 - .02 * np.linalg.norm(q_ - q))
                up = unit(np.array([g, 0, 0]) + rng.normal(0, .22, 3)) if r == 0 else unit(T[i] * (1 if t > .5 else -1) * -1 + np.array([g * .35, 0, 0])) if t > .6 or t < .4 else unit(T[i] * rng.choice([-1, 1]) + np.array([g * .5, 0, 0])); vol = unit(np.array([g * .8, 0, 0]) + m * .6); k.add(P, up, rng.uniform(.015, .021) * np.interp(u[:, 0], [0, .4, .8, 1], [.8, 1.05, .95, .7]), 'BACB'[rng.integers(4)], s.tint(k=rng.uniform(.85, 1.1), var=.14), bow=.25, round=.4, flip=rng.random() < .5, ao=(.35, .75, 1, 1.1), cols=3 if r == 0 else 2)
                m_ = 3 if r == 0 else 2
                for c in range(m_): k.N[-1 - c] = unit(k.N[-1 - c] * .35 + vol)
    s.root, s.tip = lin('#281d17'), lin('#5a463a'); beard(s, 'full'); stache(s, L=.021, h=.0045, full=True); brows(s); s.done()

def mask_full(x, y, z):
    """beard density on the canonical head (mm, x ≥ 0): cheek line from the sideburn to the corner of the mouth, down under the jaw"""
    top = np.interp(y, [-140, -128, -112, -90, -60, -34, -20], [1562, 1592, 1598, 1599, 1609, 1640, 1652]); top = np.where((x < 35) & (y < -112), 1563 - 4 * (x < 7) * 0, top); under = np.interp(y, [-120, -80, -40], [1508, 1505, 1532]); return np.minimum(np.minimum((top - z) / 7, (z - under) / 7), np.minimum((-18 - y) / 8, (y + 300)))
def mask_goatee(x, y, z):
    top = np.where(x < 24, 1562 - .0 * x, np.interp(x, [24, 27, 31, 37, 42], [1562, 1580, 1596, 1594, 1560])); side = np.interp(z, [1508, 1530, 1550, 1575, 1595], [24, 33, 36, 41, 42]); inn = np.where(z > 1562, x - 31.5, 9); return np.minimum(np.minimum((top - z) / 4, (z - 1511) / 5), np.minimum(np.minimum((side - x) / 4, inn / 2.5), (-70 - y) / 8))
def beard(s, kind):
    H, rng, k = s.h, s.rng, s.k; K = FC.canonical()[0]; full = kind == 'full'; mask = mask_full if full else mask_goatee; k.face = True; m = mask(np.abs(K[:, 0]), K[:, 1], K[:, 2]); hd = (K[:, 2] < 1665) & ~((np.abs(K[:, 0]) < 36) & (K[:, 1] > -100) & (K[:, 2] > 1548))
    fs = [p for p in H.sk if all(hd[i] for i in p) and max(m[i] for i in p) > 0 and H.outer(H.v[p].mean(0), unit(H.n[p].mean(0)))]; shell = [] if not full else [p for p in fs if all(m[i] > (2.6 if full else 1.05) for i in p)]; ids = sorted({i for p in shell for i in p}); mp = {q: i for i, q in enumerate(ids)}; v = H.v[ids]; nn = H.n[ids]; f = np.clip(m[ids], 0, 1.5) / 1.5; u0, v0, u1, v1 = UVT['A'] # opaque under-layer: the skin's own faces, lifted
    if shell:
        i0 = k.n; k.V.append(v + nn * (.0006 + (.0030 if full else .0012) * f)[:, None]); k.N.append(nn); w = np.abs(((np.abs(K[ids, 0]) + np.abs(K[ids, 1]) * .5) / 14) % 2 - 1); k.U.append(np.c_[lerp(u0, u1, .06 + .88 * w), lerp(v1, v0, .12 + .35 * np.abs((K[ids, 2] / 40) % 2 - 1))]); k.C.append(np.broadcast_to(s.root * .5, v.shape)); k.R.append(v); k.n += len(ids)
        for p in shell: q = [mp[i] + i0 for i in p]; k.F.append(tuple(q if len(q) == 4 else q + q[-1:]))
    pts = [] # roots: dart throwing on the canonical faces inside the mask
    A = [(p, np.linalg.norm(np.cross(K[p[2]] - K[p[0]], K[p[3 % len(p)]] - K[p[1]])) / 2) for p in fs if max(m[i] for i in p) > 0]; ar = np.array([a for _, a in A]); gap = 5.6 if full else 3.3; got = np.zeros((0, 3))
    for i in rng.choice(len(A), 11000 if full else 9000, p=ar / ar.sum()):
        p = A[i][0]; a, c = rng.random(2); w = np.array([(1 - a) * (1 - c), a * (1 - c), a * c, (1 - a) * c][:len(p)]); w = w / w.sum(); q = w @ K[p]; d = mask(abs(q[0]), q[1], q[2])
        if d <= rng.random() * .35 or (len(got) and np.min(((got - q) ** 2).sum(1)) < (gap * (.62 if d < 1 else .8 if full and abs(q[0]) < 26 else 1)) ** 2): continue
        got = np.vstack([got, q]); pts.append((w @ H.v[p], unit(w @ H.n[p]), d, q))
    print('BEARD roots', len(pts), 'shell', len(shell)); cz = 1530
    for p, n, d, q in pts:
        f = float(ss(0, 2.2, d)); front = float(ss(50, 8, abs(q[0])) * ss(-85, -125, q[1])); low = float(ss(1572, 1525, q[2])); dn = np.array([.10 * np.sign(q[0]) * min(1, abs(q[0]) / 20), -.10 + .32 * ss(-60, -20, q[1]), -1.]); dn = dn - n * (dn @ n) * .75
        if full: L = lerp(.009, .024, f) * lerp(.85, 1.55, front * low) * rng.uniform(.8, 1.2); lift = lerp(.10, .62, f * lerp(.5, 1, low))
        else: L = lerp(.008, .015, f) * lerp(.85, 1.35, low * float(ss(22, 4, abs(q[0])))) * rng.uniform(.85, 1.15); lift = lerp(.06, .34, f)
        if q[2] < 1520: dn = dn + [0, -.35, 0] # under the chin the hair turns forward and down
        if not full and q[2] > 1566: dn = dn + [.30 * np.sign(q[0]), 0, 0] # beside the mouth: away from the lips
        a = rng.normal(0, .22 if full else .12); t = unit(dn); t = unit(t + np.cross(n, t) * a); u = np.linspace(0, 1, 4)[:, None]; P = p + n * .0002 + (t + n * lift) * L * u - n * lift * .55 * L * u ** 2 + np.array([0, 0, -.12 * L]) * u ** 2; vol = unit(n + [0, -.25 * front, -.1])
        w = (lerp(.0060, .0145, ss(.2, .6, f)) if full else lerp(.0038, .0078, f)) if f > .12 else (.010 if full else .0055)
        w = w * rng.uniform(.85, 1.2); L = max(L, .014 if full else .010); tl = ('GGH' if f > .45 else 'IIE') if full and f > .12 else 'L' if full else 'IIG' if f > .5 else 'JIE' if f > .15 else 'JE'; k.add(P, np.broadcast_to(vol, P.shape), w * np.interp(u[:, 0], [0, .3, .8, 1], [.55, 1, .9, .6]), tl[rng.integers(len(tl))], s.tint(k=lerp(.9, 1.04, f), var=.07 if full else .04), bow=.3, round=.5, flip=rng.random() < .5, cols=3 if f > .8 and full else 2, twist=rng.normal(0, 14), ao=(.6, .9, 1.05))
    k.face = False
def stache(s, L=.012, h=.0016, thin=False, full=False):
    """moustache: two rows from the philtrum outwards, tips turned down past the corners of the mouth"""
    H, rng, k = s.h, s.rng, s.k; k.face = True; rows = [(1594.5, 1.)] if thin else [(1595, 1.), (1599.5, .9)] if not full else [(1595, .9), (1599, 1.), (1603, .95)]
    for g in (-1, 1):
        for z, kk in rows:
            n = 24 if thin else 15 if full else 22
            for i in range(n):
                t = i / (n - 1); x = lerp(2.0, 27.5 if thin else 33, t); y = np.interp(x, [0, 12, 24, 33], [-151, -150, -144, -136]); zz = z + (np.interp(t, [0, .3, 1], [0, 1.0, -5.0]) if not thin else np.interp(t, [0, .3, 1], [-.5, .6, -4.5])) + rng.normal(0, .18 if thin else .35); p, n_ = H.cn([g * x, y, zz]); dn = lerp(1.25, .85, t) if not thin else lerp(.75, .5, t); d = np.array([g * 1.0, .28 * t, -dn]) if not full else np.array([g * .8, .2 * t, -dn]); l = L * rng.uniform(.8, 1.15) * lerp(.72, 1.15, t)
                if not H.outer(p, n_) or np.linalg.norm(p - H.cn([g * x, y, 1595 + min(0, zz - 1595)])[0]) > .014: continue
                P, N = s.flow(p, lambda q, m: d, l, lambda u: .0004 + h * math.sin(math.pi * min(1, .15 + u * .75)) * lerp(.8, 1.1, 1 - t), n=5)
                if not all(H.outer(*H.near(x_)[:2]) for x_ in P[1:]): continue
                k.add(P, N, (.0030 * lerp(1.1, .75, t) if thin else .0078 if full else .0050) * rng.uniform(.9, 1.15), ('JJI' if thin else 'IGJI' if full else 'JIEI')[rng.integers(3 if thin else 4)], s.tint(k=kk, var=.05), bow=.35, round=.55, flip=rng.random() < .5, ao=(.75, 1, 1.05), cols=2)
    k.face = False
def brows(s, k=1., root=None, tip=None):
    """fine hairs over the painted brow: same curve, thickness and colour as skin_look.py"""
    import skin_look; H, rng = s.h, s.rng; B = skin_look.LOOK[s.id]['brow']; pts, wd = np.array(B['p'], float), np.array(B['w'], float); t = np.linspace(0, len(pts) - 1, len(pts)); s.k.face = True; c = lin(B['c']); n = 15 if s.b['t'] == 'f' else 18
    for g in (-1, 1):
        for i in range(n * 2):
            u = (i % n + rng.uniform(-.3, .3)) / (n - 1) * .93; u = min(max(u, 0), .95); q = u * (len(pts) - 1); x, z = np.interp(q, t, pts[:, 0]), np.interp(q, t, pts[:, 1]); w = np.interp(q, t, wd)
            if g > 0 and 'gap' in B and B['gap'][0] - 5 < x < B['gap'][1]: continue
            z += (-.45 if i < n else .0) * w * float(lerp(.5, 1, ss(0, .25, u))) + .2; x += 1.6 * (1 - u) ** 6; y = np.interp(x, [8, 13, 34, 57, 66], [-141, -140, -137, -123, -114]); p, m = H.cn([g * x, y, z]); e = pts[min(int(q) + 1, len(pts) - 1)] - pts[min(int(q), len(pts) - 2)]; a = e[1] / e[0]; d = np.array([g * 1., .02 * x * u, a + lerp(1.5, .10, min(1, u * 1.6)) * (1 if i < n else .55) - .25 * (u > .6)])
            P, N = s.flow(p, lambda q_, w_: d, (B['len'] + 1.0) / 1000 * float(lerp(.6, 1, ss(0, .25, u))) * rng.uniform(.85, 1.15), lambda q_: .0002 + (.0006 + .00012 * w) * q_, n=3); s.k.add(P, N, (.0016 + .00065 * w) * float(lerp(.45, 1, ss(0, .28, u))) * rng.uniform(.85, 1.15), 'J', s.tint(k=k, root=c * 1.2, tip=c * 2.1), cols=2, flip=rng.random() < .5)
    s.k.face = False

def tuna(b):
    s = Style('tuna', b, '#0c0a09', '#2a2320', 8); H, rng, k = s.h, s.rng, s.k; E = H.ear; H.hairline(H.line_std(front=.062, recess=.064, temple=.050, side=-.024, nape=-.030), jag=.001)
    edge = lambda a: np.interp(abs(a), [0, 30, 60, 90, 120, 150, 180], [H.ez + .040, H.ez + .040, H.ez + .034, E['z1'] + .010, E['z1'] - .004, E['zc'] + .010, E['zc'] + .004]) # lower edge of the towel
    s.rim(wide=lambda a: np.interp(a, [0, 60, 90, 180], [.02, .035, .03, .06]), out=.001, h=.0014, rows=5, vr=(1, .02), az=lambda a: a > 50)
    s.burns(L=.013, h=.0014, gap=.0058)
    for p, n, d in H.scatter(.0064, rng):
        a = H.az(p)
        if d < .001 or abs(a) < 84 or p[2] > edge(a) + .010 or s.burn(p): continue
        P, N = s.flow(p, lambda q, m: np.array([0, .1, -1]), .018 * rng.uniform(.6, 1.35) * ss(-.004, .02, d) + .007, lambda t: .0007 + .003 * t, n=4); k.add(P, N, .0125, 'IBI'[rng.integers(3)], s.tint(k=rng.uniform(.8, 1.05)), cols=2, ao=(.7, 1))
    brows(s); t = towel(s, edge); s.done([t])

def towel(s, edge, res=(34, 132, 150, 18), TK=38.):
    """cotton towel: cloth pulled over the crown, its long side rolled and twisted into a rope round the head, the end tucked in at the left temple"""
    H, rng = s.h, np.random.default_rng(3); VV, FF, UU = [], [], []; n0 = 0
    def add(V, U, wrap):
        nonlocal n0
        r, c = V.shape[:2]; i = np.arange(r * c).reshape(r, c) + n0; j = np.roll(i, -1, 1) if wrap else i[:, 1:]; i = i if wrap else i[:, :-1]; F = np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4); ua = U.reshape(-1, 2); q = ua[F - n0].copy()
        if wrap: per = wrap; k = np.zeros_like(F); k = q[..., 0]; w = (k.max(1) - k.min(1)) > per * .5; k[w] = np.where(k[w] < per * .5, k[w] + per, k[w]); q[..., 0] = k
        VV.append(V.reshape(-1, 3)); FF.append(F); UU.append(q); n0 += r * c
    ph = rng.uniform(0, 6.28, 12) # TK: azimuth of the tuck; res: crown rows and columns, rope length and section
    def skull(a, z): t = math.radians(a); d = np.array([math.sin(t), -math.cos(t), 0]); h = H.T.ray_cast(Vector(np.array([0, H.C[1], z]) + d * .3), Vector(-d), .3); p = np.array(h[0]); return p, H.near(p)[1]
    # crown: folds fan out from the tuck and from the knot side, deep near the roll, flattening on top
    nr, na = res[:2]; V = np.zeros((nr, na, 3)); U = np.zeros((nr, na, 2)); cd = unit([0, .12, 1])
    for j in range(na):
        a = j / na * 360 - 180; p, m = skull(a, edge(a) + .012); d0 = unit(p - H.C); th = math.acos(np.clip(d0 @ cd, -1, 1))
        for r in range(nr):
            t = r / (nr - 1) * .998; d = (math.sin((1 - t) * th) * d0 + math.sin(t * th) * cd) / math.sin(th); q, m = H.ray(d); g = q - np.array([.075, -.055, H.ez + .05]); lx, ly, lz = g * 1000; w = math.atan2(ly * .9 + 20, lz * 1.0 + 30 - lx * .5); dist = np.linalg.norm(g)
            def ridge(x, sharp=1.7): return (1 - abs(math.sin(x))) ** sharp
            def wrap(x): x = x - math.floor(x); return float(ss(0, .80, x) * (1 - ss(.84, 1, x))) # one layer of cloth lying over the next
            w2 = w * 2.9 + .30 * math.sin(dist * 18 + ph[0]) + .12 * math.sin(dist * 47 + ph[1]); fade = float(ss(.010, .045, dist)); f = .0090 * wrap(w2) * fade + .0036 * ridge(w * 10.5 + 1.1 * math.sin(dist * 31 + ph[2]) + ph[3], 1.5) * (.35 + .65 * math.sin(dist * 26 + w * 3 + ph[4]) ** 2) * fade
            f += .0045 * ridge(a * math.pi / 180 * 12 + math.sin(t * 7 + ph[5]) * 1.2, 1.4) * (1 - ss(.03, .42, t)) + .0018 * math.sin(q[0] * 70 + ph[6]) * math.sin(q[1] * 60 + ph[7])
            V[r, j] = q + m * (.0055 + f + .007 * math.sin(math.pi * min(1, t * 1.5 + .1)) * (1 - ss(.6, 1, t))); U[r, j] = np.array([math.sin(math.radians(a)), math.cos(math.radians(a))]) * (1 - t) * th * .64 + 3
    for _ in range(1): V[:, :] = V * .6 + (np.roll(V, 1, 1) + np.roll(V, -1, 1)) * .2
    tri = lambda x: 1 - np.abs(np.mod(x, 2) - 1); U[..., 0] = tri(U[..., 0]); U[..., 1] = .23 + .76 * tri(U[..., 1] / .76); add(V, U, 0); add(V[:, [-1, 0]], U[:, [-1, 0]], 0)
    # the rope: a lobed section that turns as it runs round the head, thick at the front, overlapping itself at the tuck
    ns, nc = res[2:]; S = np.linspace(0, 1, ns); tot = 392.; V = np.zeros((ns, nc + 1, 3)); U = np.zeros((ns, nc + 1, 2)); C = []; X_ = []; Y_ = []
    for x in S:
        a = TK - 8 + x * tot; a_ = (a + 180) % 360 - 180; p, m = skull(a_, edge(a_) + .014); over = ss(1 - 34 / tot, 1 - 8 / tot, x); under = 1 - ss(0, 30 / tot, x); C.append(p + m * (.0085 + .0125 * over - .003 * under) + np.array([0, 0, .006 * over - .001 * under])); X_.append(m)
    C = np.array(C); C[1:-1] = (C[:-2] + C[2:]) * .25 + C[1:-1] * .5; T = unit(np.gradient(C, axis=0))
    for i, x in enumerate(S):
        m = unit(X_[i] - T[i] * (X_[i] @ T[i])); up = np.cross(T[i], m); up = up if up[2] > 0 else -up; tw = x * 6.283 * 1.9 + .5 * math.sin(x * 19 + ph[8]); r = .0148 * (1 + .10 * math.sin(x * 23 + ph[9]) + .07 * math.sin(x * 41 + ph[10])) * lerp(.08, 1, ss(-.012, .05, x)) * lerp(.05, 1, 1 - ss(.955, 1, x))
        for j in range(nc + 1):
            b = j / nc * 6.283; lob = b * 3 - tw * 3; rr = r * (1 - .40 * abs(math.sin(lob / 2)) ** 4 + .05 * math.sin(b * 7 - tw * 9 + ph[11]) + .035 * math.sin(b * 11 - tw * 13)); rr -= r * .20 * (1 - ss(0, .5, abs(math.sin(lob / 2 + math.pi / 2)) )) * 0
            V[i, j] = C[i] + m * math.cos(b) * rr * .86 + up * math.sin(b) * rr * 1.18; U[i, j] = (tri(x * 3.9), tri(.02 + abs((((b - tw) / 6.283 + .1) % 1) * 2 - 1) * .40))
    add(V, U, 0)
    # the tucked end: a fan of cloth pulled up behind the rope
    i = int(np.argmin(np.abs(S * tot - 22))); c0 = C[i] + [0, 0, .001]; m = X_[i]; side = unit(np.cross([0, 0, 1], m)); nu, nv = 22, 13; V = np.zeros((nv, 2 * nu, 3)); U = np.zeros((nv, 2 * nu, 2))
    for r in range(nv):
        t = r / (nv - 1)
        for j in range(nu):
            x = j / (nu - 1) * 2 - 1; w = lerp(.010, .024, t ** .8); fold = (.0052 * math.sin(x * 7.5 + .8 * t + 1) + .0024 * math.sin(x * 14 + 2)) * lerp(1.1, .8, t); L = .040 * (1 - .25 * x * x + .22 * x); q = c0 + side * (x * w + .014 * t) + np.array([0, 0, 1.]) * L * t + m * .004; g, gn, _ = H.near(q); q = g + gn * (.0245 + fold + .003 * t); th = .0022 * (1 - .75 * (r == nv - 1)) * (1 - .6 * (abs(x) == 1))
            for sg, jj in ((1, j), (-1, 2 * nu - 1 - j)): V[r, jj] = q + gn * th * sg; U[r, jj] = (.5 + x * .16, .015 + (1 - t) * .24)
    add(np.concatenate([V, V[:, :1]], 1), np.concatenate([U, U[:, :1]], 1), 0)
    cn_ = np.concatenate([np.concatenate([np.full(len(VV[0]) + len(VV[1]), 0), np.full(len(VV[2]), 1), np.full(len(VV[3]), 2)])]); Cc = np.array(C); tc = V.reshape(-1, 3).mean(0)
    V, F, UV = np.concatenate(VV), np.concatenate(FF), np.concatenate(UU).reshape(-1, 2); o = mesh_obj('towel', V, F, uv=UV); import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    def orient(f): # True when the face looks inwards
        i = [q.index for q in f.verts]; k = cn_[i[0]]; c = np.array(f.calc_center_median()); r0, t0 = len(VV[0]) + len(VV[1]), len(VV[0]) + len(VV[1]) + len(VV[2])
        r = c - H.C if k == 0 else c - Cc[(i[0] - r0) // (nc + 1)] if k == 1 else H.near(c)[1] * (1 if np.mean([(q - t0) % (2 * nu + 1) for q in i]) < nu else -1); return np.array(f.normal) @ r < 0
    [f.normal_flip() for f in bm.faces if f.calc_center_median().z > 0 and orient(f)]; bm.to_mesh(o.data); bm.free(); o.data.shade_smooth()
    # ambient occlusion in the vertex colours keeps the folds readable at a distance
    v = verts(o); t = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get()); nn = np.array([q.vector[:] for q in o.data.vertex_normals]); D = unit(rng.normal(size=(40, 3))); ao = np.array([np.mean([(t.ray_cast(Vector(p + n * .0008), Vector(d if d @ n > 0 else -d), .035)[0] is None) for d in D]) for p, n in zip(v, nn)]); c = np.ones((len(v), 4), np.float32); c[:, :3] = (.42 + .58 * ao)[:, None] ** np.array([.95, 1.0, 1.08]); a = o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', c.reshape(-1))
    o['kind'] = 'cloth'; o['tex'] = 'towel'; o['texsize'] = 512; o['nocover'] = 1; W = np.zeros((len(v), len(BONES))); W[:, BI['head']] = 1; X.give_weights(o, W); print('TOWEL verts', len(v)); return o

if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('--ids', default=','.join(CAST)); A = a.parse_args(sys.argv[sys.argv.index('--') + 1:])
    for i in A.ids.split(','): reset(); b = build(CAST[i]); b['id'] = i; globals()[i](b)
