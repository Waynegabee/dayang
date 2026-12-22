# Packs the custom fighter: every wardrobe item once, plus ten body shapes the game moves them to → <out>/me.bin
# blender -b --factory-startup -P tools/blender/me_pack.py -- [--out assets/chars] [--items hair_fade,top_tee]
import os, sys, argparse, glob, json, zlib, io, hashlib; sys.path.insert(0, os.path.dirname(__file__))
from body import *; from cast import CAST, ME; import export as X
from skeleton import EXTRA, CORE, PARENT
from mathutils.kdtree import KDTree; from mathutils.bvhtree import BVHTree; import bmesh
a = argparse.ArgumentParser(); a.add_argument('--out', default=ROOT + '/assets/chars'); a.add_argument('--items', default=''); A = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
ITEMS = ['hair_' + k for k in 'buzz fade spike slick mohawk bob pony bun cap towel'.split()] + ['brows_m', 'brows_f'] + ['top_' + k for k in 'tank tank_f tee hoodie aloha jacket tarp bra'.split()] + ['bottom_' + k for k in 'jeans cargo camo shorts boxing'.split()] + ['hands_wraps', 'hands_gloves'] + ['acc_' + k for k in 'chain glasses goggles headband neckTowel'.split()] + ['shoes_sneaker']
ON_F = {'brows_f', 'top_bra', 'top_tank_f'}; P = f'{SRC}/parts'
if A.items: ITEMS = [k for k in ITEMS if k in A.items.split(',')]
reset(); os.makedirs(A.out, exist_ok=True); data = []; at = 0; H = dict(id='me', v=2, unit=X.UNIT, bones=EXTRA, parent=[BI[PARENT[b]] for b in EXTRA], sex={}, items={}, tex={}); sizes = {}
def store(b, tag):
    global at
    data.append(b); r = [at, len(b)]; at += len(b); sizes[tag] = sizes.get(tag, 0) + len(b); return r
# --- bodies: base positions of me_m, then the displacement to each of the ten in 1/20 mm
B = {s: [build(dict(CAST['me_' + s], body=p)) for p in ME[s]] for s in 'mf'}; V0 = B['m'][1]['v']; g = X.g; du = 5e-5; enc = lambda v, u: X.planes(X.zig(np.round(g(v) / u)).T).tobytes()
H['body'] = dict(n=len(V0), du=du, geo=store(zlib.compress(enc(V0, X.UNIT) + b''.join(enc(B[s][i]['v'] - V0, du) for s in 'mf' for i in range(5)), 9), 'bodies'))
for s in 'mf':
    R = [{b: [round(float(q), 5) for q in (p[0], p[2], -p[1])] for b, p in b_['J'].items()} for b_ in B[s]]; e = B[s][1]['eye']['L'].mean(0)
    H['sex'][s] = dict(rest=[[r[b] for b in CORE] for r in R], xrest=[[r[b] for b in EXTRA] for r in R], eye=[round(float(q), 4) for q in (e[0], e[2], -e[1])])
bodies = {s: mesh_obj('base_' + s, B[s][1]['v'], base(s)['lo_f'], base(s)['lo_l']) for s in 'mf'}
def load(f):
    with bpy.data.libraries.load(f) as (s, t): t.objects = list(s.objects)
    o = [o for o in t.objects if o and o.type == 'MESH' and 'kind' in o.keys()]; [bpy.context.scene.collection.objects.link(q) for q in o]; return o
jobs = {}
def textures(objs, dirs, pre=''):
    for o in objs:
        k = o.get('tex')
        if not k or (k in X.SHARED and not os.path.exists(f'{dirs[0]}/{k}_color.png')): continue # shared.bin has it
        o['tex'] = pre + k
        for c in X.Q:
            f = f'{dirs[0]}/{k}_{c}.png'
            if os.path.exists(f): j = jobs.setdefault((pre + k, c), dict(src=f, a=False, size=0)); j['a'] |= c == 'color' and bool(o.get('alpha') or o.get('tint')); j['size'] = max(j['size'], int(o.get('texsize', 1024)))
def item(name, objs, s, extra):
    blob = io.BytesIO(); src = []; it = dict(on=s, parts=[X.part(o, blob, src) for o in objs]); extra(blob, it, src); raw = blob.getvalue(); it['raw'] = len(raw); it['geo'] = store(zlib.compress(raw, 9), 'geo ' + name.split('_')[0]); H['items'][name] = it
    print('ITEM', name, 'verts', sum(p['nv'] for p in it['parts']), 'KB', it['geo'][1] // 1024)
def under(blob, s, cov, rows):
    """skin that this item hides, and how deep the margin next to its openings has to be sunk to stay under it in the fighting poses (tenths of a millimetre)"""
    me = bodies[s].data; b = B[s][1]; hid = X.covered(me, cov, b['W']); r = X.rings(hid, np.array([e.vertices[:] for e in me.edges]), rows); m = np.where((r > 0) & (r <= rows))[0]; need = np.zeros(len(hid)); need[m] = X.comes_out(np.array(b['v'])[m], np.array([v.normal for v in me.vertices])[m], b['W'][m], b['J'], cov)
    need[hid & ((r == 0) | (r > rows))] = 1 # deeper than this item's own margin: always left out, also when another item asks for a wider one
    return put(blob, np.packbits(hid, bitorder='little')), put(blob, np.clip(np.ceil(need * 1e4), 0, 255).astype(np.uint8))
def sleeves(o, J, reach=.17):
    """short, wide sleeves: their far side lies nearer to the trunk than to the arm and had a quarter of its weight from there, so an arm drawn back came out through the sleeve. From the hem upwards the cloth now follows the arm alone. The shape in the guard, in which the garment was made, stays"""
    m = o.data; W = X.weights(o); P = np.array(verts(o), float); w = np.unique(np.round(P, 5), axis=0, return_inverse=True)[1].reshape(-1); n = w.max() + 1; Q = np.zeros((n, 3)); Q[w] = P; m.calc_loop_triangles(); T = w[np.array([t.vertices[:] for t in m.loop_triangles])]
    E, c = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0, return_counts=True); l = np.linalg.norm(Q[E[:, 0]] - Q[E[:, 1]], axis=1); W1 = W.copy()
    for s in 'LR':
        a, f = BI['uarm' + s], BI['farm' + s]; t = W[:, a] + W[:, f]; tq = np.zeros(n); tq[w] = t; b = np.unique(E[c == 1]); b = b[(tq[b] > .55) & (np.abs(Q[b, 0]) > .25)]; d = np.full(n, 9.); d[b] = 0
        for _ in range(60): np.minimum.at(d, E[:, 1], d[E[:, 0]] + l); np.minimum.at(d, E[:, 0], d[E[:, 1]] + l)
        k = 1 - np.clip((d[w] - .02) / (reach - .02), 0, 1); k = k * k * (3 - 2 * k); A_ = np.zeros_like(W); A_[:, a] = np.where(t > 1e-6, W[:, a] / np.maximum(t, 1e-6), 1); A_[:, f] = 1 - A_[:, a]; W1 = W1 * (1 - k[:, None]) + A_ * k[:, None]
        print('SLEEVE', o.name, s, 'hem', len(b), 'changed', int((k > .01).sum()), 'arm share at the hem %.2f -> 1' % t[np.isin(w, b)].min())
    M = X.fk(J, json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/poses.json'))['guard']); mat = lambda W, P: np.einsum('nb,bij->nij', X.spread_twist(W, P, J), M); A_ = mat(W, P); G = np.einsum('nij,nj->ni', A_[:, :, :3], P) + A_[:, :, 3]; P1 = P
    for _ in range(3): A_ = mat(W1, P1); P1 = np.linalg.solve(A_[:, :, :3], (G - A_[:, :, 3])[..., None])[..., 0]
    print('SLEEVE', o.name, 'moved in the bind pose up to %.0f mm' % (np.linalg.norm(P1 - P, axis=1).max() * 1000)); m.vertices.foreach_set('co', P1.astype(np.float32).reshape(-1)); o.vertex_groups.clear(); X.give_weights(o, W1); m.update()
def single(o, s, low):
    """a hem or waistband folded inside: next to the body the inner layer is never seen, and on another body shape it came through the outer one. Above the height low it is left out, with the edge between the two layers"""
    m = o.data; tree = lambda m: BVHTree.FromPolygons([v.co[:] for v in m.vertices], [p.vertices[:] for p in m.polygons]); T, S = tree(bodies[s].data), tree(m); bad = []
    for p in m.polygons:
        if p.center.z < low or p.normal.dot(T.find_nearest(p.center)[1]) > -.3: continue
        q = S.ray_cast(p.center - p.normal * 1e-4, -p.normal, .009)[2]
        if q is not None and m.polygons[q].normal.dot(p.normal) < -.5: bad.append(p.index)
    b = bmesh.new(); b.from_mesh(m); b.faces.ensure_lookup_table(); f = {q for i in bad for v in b.faces[i].verts for q in v.link_faces}
    bmesh.ops.delete(b, geom=list(f), context='FACES'); b.to_mesh(m); b.free(); m.update(); print('SINGLE', o.name, 'left out', len(f), 'of', len(f) + len(m.polygons), 'faces')
def welded(m):
    """(mesh vertex → welded vertex, positions, edges, steps from the open edge, rings of the visible edge). Edges are turned in: steps 0 and 1 are the inside of the turning, 2 is the edge one sees"""
    P = np.array([v.co[:] for v in m.vertices]); w = np.unique(np.round(P, 5), axis=0, return_inverse=True)[1].reshape(-1); Q = np.zeros((w.max() + 1, 3)); Q[w] = P; m.calc_loop_triangles(); T = w[np.array([t.vertices[:] for t in m.loop_triangles])]
    E, c = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0, return_counts=True); E, c = E[E[:, 0] != E[:, 1]], c[E[:, 0] != E[:, 1]]; r = np.full(len(Q), 99); r[np.unique(E[c == 1])] = 0
    for _ in range(3): np.minimum.at(r, E[:, 1], r[E[:, 0]] + 1); np.minimum.at(r, E[:, 0], r[E[:, 1]] + 1)
    nb = {}; seen = set(); rings = []; to = {}
    for a, b in E[c == 1].tolist(): nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
    for a, b in np.concatenate([E, E[:, ::-1]]).tolist():
        if r[a] < 2 and r[b] == r[a] + 1: to.setdefault(a, []).append((np.linalg.norm(Q[a] - Q[b]), b))
    up = lambda a: min(to[a])[1]
    for a in nb:
        if a in seen: continue
        q = [a]; seen.add(a)
        while n := [b for b in nb[q[-1]] if b not in seen]: q.append(n[0]); seen.add(n[0])
        rings.append(np.array([up(up(a)) for a in q])) # one to one with the open edge
    return w, Q, E, r, rings
def tank(o, bra=None):
    """clean edges on the tank top. With bra: the woman's version, made from the man's. It is moved to her body as the game would do it, and its armholes are closed up to the edges of the sports top, which then is not drawn below it: two layers that close came through each other at every edge"""
    m = o.data; w, Q0, E, r, R = welded(m); out = np.where(r >= 2)[0]; n = len(out); at = np.full(len(Q0), -1); at[out] = np.arange(n); e = at[E]; e = e[(e >= 0).all(1)]; R = [at[q] for q in R]; Q = Q0[out].copy(); deg = np.maximum(np.bincount(e.reshape(-1), minlength=n), 1)[:, None] # the outer layer alone
    def mean(D): s = np.zeros_like(D); np.add.at(s, e[:, 0], D[e[:, 1]]); np.add.at(s, e[:, 1], D[e[:, 0]]); return s / deg
    if bra:
        F1 = np.array(B['f'][1]['v']); t = KDTree(len(V0)); [t.insert(p, i) for i, p in enumerate(V0)]; t.balance(); D = np.zeros_like(Q)
        for i, q in enumerate(Q): f = t.find_n(q, 6); k = np.array([1 / (d + .004) ** 2 for _, _, d in f]); D[i] = (k[:, None] * (F1 - V0)[[j for _, j, _ in f]]).sum(0) / k.sum()
        for _ in range(8): D = .5 * D + .5 * mean(D)
        Q = Q + D; wb, Qb, _, rb, Rb = welded(bra.data)
    G = Q.copy(); fix = np.zeros(n, bool); print('TANK edges', [(len(q), len(set(q.tolist()))) for q in R])
    for q in R:
        c = Q[q].mean(0)
        if c[2] < 1.1: continue # the hem
        fix[q] = True; p = Q[q].copy()
        if bra and abs(c[0]) > .1: # armhole: seen from the side, no further from its centre than the edge of the sports top
            b = Qb[min(Rb, key=lambda k: np.linalg.norm(Qb[k].mean(0) - c))]; c = b.mean(0)
            def run(p): # from the shoulder on, first towards the back: order, and how far along the edge each vertex lies (0–1)
                k = np.roll(np.arange(len(p)), -p[:, 2].argmax()); k = k if p[k[len(k) // 4], 1] > p[k[-(len(k) // 4)], 1] else np.roll(k[::-1], 1); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p[np.r_[k, k[:1]]], axis=0), axis=1))]; return k, d / d[-1]
            (ka, ta), (kb, tb) = run(p), run(b); f = np.empty_like(p); f[ka] = np.stack([np.interp(ta[:-1], tb, b[np.r_[kb, kb[:1]], k]) for k in range(3)], 1)
            k = np.hypot(*(p - c)[:, 1:].T) > np.hypot(*(f - c)[:, 1:].T); p[k] = f[k]; print('TANK armhole', 'LR'[int(c[0] < 0)], 'closed by', np.round(np.percentile(np.linalg.norm(p - Q[q], axis=1), [10, 50, 90, 100]) * 1000), 'mm')
        for _ in range(8 if bra else 4): p = .5 * p + .25 * (np.roll(p, 1, 0) + np.roll(p, -1, 0))
        G[q] = p
    near = np.where(fix, 0, 9.); l = np.linalg.norm(Q[e[:, 0]] - Q[e[:, 1]], axis=1); D = G - Q
    for _ in range(40): np.minimum.at(near, e[:, 1], near[e[:, 0]] + l); np.minimum.at(near, e[:, 0], near[e[:, 1]] + l)
    for _ in range(300): D = np.where((fix | (near > (.10 if bra else .04)))[:, None], D, mean(D))
    Q = Q + D
    if bra: # and outside of what it covers; the arms do not count
        arm = X.weights(bodies['f'])[:, [BI[b + s] for b in ('uarm', 'farm') for s in 'LR']].sum(1) > .5; me = bodies['f'].data; S = [BVHTree.FromPolygons([v.co[:] for v in me.vertices], [p.vertices[:] for p in me.polygons if not arm[list(p.vertices)].any()]), BVHTree.FromPolygons([v.co[:] for v in bra.data.vertices], [p.vertices[:] for p in bra.data.polygons if rb[wb[list(p.vertices)]].min() > 1])]
        for k in range(7):
            u = np.zeros((n, 1)); N = np.zeros((n, 3))
            for i, q in enumerate(Q):
                for t in S:
                    c, nn, _, d = t.find_nearest(q, .04)
                    if c is not None: N[i] += np.array(nn) / (d + .002); u[i] = max(u[i], .0035 - float((q - np.array(c)) @ np.array(nn)))
            print('TANK under what it covers by up to %.1f mm (%d of %d), at' % (u.max() * 1000, (u > .001).sum(), n), Q[u.argmax()].round(2))
            if k == 6: break
            for _ in range(3): u = np.maximum(u, .8 * mean(u))
            for _ in range(3): u = .5 * u + .5 * mean(u); N = .5 * N + .5 * mean(N)
            Q = Q + u * N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
            for q in R:
                if Q[q, 2].mean() > 1.1:
                    for _ in range(2): Q[q] = .5 * Q[q] + .25 * (np.roll(Q[q], 1, 0) + np.roll(Q[q], -1, 0))
    D = Q - Q0[out]; t = KDTree(n); [t.insert(p, i) for i, p in enumerate(Q0[out])]; t.balance(); Q1 = Q0.copy(); Q1[out] = Q # the turning follows the cloth above it
    for i in np.where(r < 2)[0]: f = t.find_n(Q0[i], 3); k = np.array([1 / (d + .001) ** 2 for _, _, d in f]); Q1[i] += (k[:, None] * D[[j for _, j, _ in f]]).sum(0) / k.sum()
    print('TANK', o.name, 'edges moved: max %.0f mm' % (np.linalg.norm((G - Q0[out])[fix] - (0 if not bra else 0), axis=1).max() * 1000)); m.vertices.foreach_set('co', Q1[w].astype(np.float32).reshape(-1)); m.update()
def put(blob, a): a = np.ascontiguousarray(a); off = blob.tell(); blob.write(a.tobytes()); blob.write(b'\0' * (-blob.tell() % 4)); return off
# --- skins: each packed vertex remembers which base body vertex it is (65535: none, such as lashes and teeth)
for s in 'mf':
    f = f'{P}/me_{s}/skin.blend'
    if not os.path.exists(f): print('MISSING', f); continue
    objs = load(f); textures(objs, [f'{P}/me_{s}'], s + '_'); t = KDTree(len(V0)); [t.insert(p, i) for i, p in enumerate(B[s][1]['v'])]; t.balance()
    def ids(blob, it, src):
        for o, h, V in zip(objs, it['parts'], src):
            if o['kind'] == 'skin': v = verts(o); r = [t.find(v[i])[1:] for i in V]; i = np.array([k if d < 1e-4 else 65535 for k, d in r], np.uint16); h['bi'] = put(blob, X.planes(i)); print('SKIN', s, h['name'], 'on body', int((i < 65535).sum()), 'of', len(i))
    item('skin_' + s, objs, s, ids)
for k in ITEMS:
    f = f"{P}/me/{'top_tank' if k == 'top_tank_f' else k}.blend"
    if not os.path.exists(f): print('MISSING', k); continue
    objs = load(f); s = 'f' if k in ON_F else 'm'; textures(objs, [f'{P}/me']); cov = [o for o in objs if o['kind'] in ('cloth', 'gear') and not o.get('nocover')]
    if k in ('top_bra', 'bottom_boxing'): [single(o, s, 0 if k == 'top_bra' else .93) for o in objs if o['kind'] == 'cloth']
    if k[:8] == 'top_tank': [tank(o, next(q for q in load(f'{P}/me/top_bra.blend') if q['kind'] == 'cloth') if k == 'top_tank_f' else None) for o in objs if o['kind'] == 'cloth']
    if k in ('top_tee', 'top_aloha'): [sleeves(o, B[s][1]['J']) for o in objs if o['kind'] == 'cloth']
    def more(blob, it, src):
        if k == 'top_aloha': it['wide'] = 1 # open in front
        if cov and k.split('_')[0] in ('top', 'bottom', 'hands', 'shoes'): it['hide'], it['sink'] = under(blob, s, cov, X.WIDE if 'wide' in it else X.ROWS)
        sc = f'{P}/me/{k}_scalp.npy'
        if os.path.exists(sc): d = np.load(sc); assert len(d) == len(V0), sc; it['scalp'] = put(blob, np.clip(np.round(d * 255), 0, 255).astype(np.uint8))
    item(k, objs, s, more)
# --- textures; identical files are stored once
tmp = f'{A.out}/tmp_me'; os.makedirs(tmp, exist_ok=True); run = []; seen = {}
for (k, c), j in jobs.items():
    j['key'] = c + hashlib.md5(open(j['src'], 'rb').read()).hexdigest() + f"{j['a']}{j['size']}"
    if j['key'] not in seen: seen[j['key']] = X.convert(f'{tmp}/{len(seen)}_{c}', j['src'], j['size'], j['a'], run)
for r in run: assert r.wait() == 0
X.shared_bin(A.out)
done = {}
for (k, c), j in jobs.items():
    if j['key'] not in done: done[j['key']] = store(open(seen[j['key']], 'rb').read(), 'tex ' + k.split('_')[0])
    H['tex'].setdefault(k, {})[c] = done[j['key']]
for f in glob.glob(tmp + '/*.avif'): os.remove(f)
os.rmdir(tmp); j = json.dumps(H, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
with open(f'{A.out}/me.bin', 'wb') as f: f.write(len(j).to_bytes(4, 'little')); f.write(j); [f.write(b) for b in data]
print('PACK me items', len(H['items']), 'total KB', at // 1024, 'header KB', len(j) // 1024, {k: v // 1024 for k, v in sorted(sizes.items(), key=lambda q: -q[1])})
