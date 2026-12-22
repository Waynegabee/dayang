# Packs game objects into assets/chars/<id>.bin (deflated geometry + webp textures).
# A game object is a mesh in bind pose (Blender axes, metres) with vertex groups named after bones, UV layer 'UV',
# optional shape keys (morphs) and custom properties: kind (skin|eye|cloth|gear|hair), tex (texture set name) plus any of rough, metal, bump, alpha, color.
import bpy, json, zlib, os, io, subprocess, numpy as np
from util import verts
from skeleton import *
UNIT = 1e-4 # positions are stored in tenths of a millimetre
KEYS = ('kind', 'tex', 'rough', 'metal', 'bump', 'alpha', 'color', 'sheen', 'env', 'tint', 'tint0', 'lift')
def g(a): return np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1)
def planes(z): z = np.ascontiguousarray(z).astype(np.uint16); return np.frombuffer((z & 255).astype(np.uint8).tobytes() + (z >> 8).astype(np.uint8).tobytes(), np.uint8) # all low bytes, then all high bytes: deflates well
def zig(d): d = np.asarray(d).astype(np.int16).astype(np.int32); return ((d << 1) ^ (d >> 15)) & 0xffff
def zig8(d): d = np.asarray(d).astype(np.int8).astype(np.int32); return (((d << 1) ^ (d >> 7)) & 255).astype(np.uint8)
def walk(T):
    """triangle order that spreads over shared edges, so neighbours are stored together"""
    E = {}; T = T.tolist(); done = bytearray(len(T)); out = []
    for t, (x, y, z) in enumerate(T):
        for p, q in ((x, y), (y, z), (z, x)): E.setdefault((p, q) if p < q else (q, p), []).append(t)
    for s in range(len(T)):
        if done[s]: continue
        st = [s]; done[s] = 1; i = 0
        while i < len(st):
            x, y, z = T[st[i]]; i += 1
            for p, q in ((x, y), (y, z), (z, x)):
                for o in E[(p, q) if p < q else (q, p)]:
                    if not done[o]: done[o] = 1; st.append(o)
        out += st
    return out
def predictors(T, nv):
    """for each vertex the already stored ones it is guessed from: (a, c, opposite) across a shared edge, one neighbour, or none; baked.js repeats this"""
    E = {}; pl = [None] * nv; seen = 0
    for x, y, z in T.tolist():
        for a, c, e in ((y, z, x), (z, x, y), (x, y, z)):
            if e >= seen: k = E.get((a, c) if a < c else (c, a)) if a < seen and c < seen else None; pl[e] = (a, c, k) if k is not None else (a,) if a < seen else (c,) if c < seen else ()
        for a, c, e in ((y, z, x), (z, x, y), (x, y, z)): E[(a, c) if a < c else (c, a)] = e
        seen = max(seen, x + 1, y + 1, z + 1)
    return pl
def residual(A, pl, mean=False):
    A = A.astype(np.int64); R = A.copy(); i3 = np.array([i for i, k in enumerate(pl) if len(k) == 3], int); i1 = np.array([i for i, k in enumerate(pl) if len(k) == 1], int); i0 = np.array([i for i, k in enumerate(pl) if not k and i], int)
    if len(i3): k = np.array([pl[i] for i in i3]); R[i3] -= (A[k[:, 0]] + A[k[:, 1]]) // 2 if mean else A[k[:, 0]] + A[k[:, 1]] - A[k[:, 2]]
    if len(i1): R[i1] -= A[[pl[i][0] for i in i1]]
    if len(i0): R[i0] -= A[i0 - 1]
    return R
def part(o, blob, src_ids=None):
    """src_ids: list that receives, per packed vertex, the index of its Blender vertex"""
    m = o.data; m.calc_loop_triangles(); nl = len(m.loops); vi = np.empty(nl, np.int32); m.loops.foreach_get('vertex_index', vi)
    n = np.empty(nl * 3, np.float32); m.corner_normals.foreach_get('vector', n); n = g(n.reshape(-1, 3)); uv = np.zeros(nl * 2, np.float32)
    if m.uv_layers: m.uv_layers.active.data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2); qn = np.clip(np.round(n * 127), -127, 127).astype(np.int8); qu = np.clip(np.round(uv * 65535), 0, 65535).astype(np.uint16)
    key = np.concatenate([vi[:, None], qu.astype(np.int32), qn.astype(np.int32)], 1); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1)
    t = np.empty(len(m.loop_triangles) * 3, np.int32); m.loop_triangles.foreach_get('loops', t); ix = inv[t]
    order = np.full(len(first), -1); u, f = np.unique(ix, return_index=True); order[u[np.argsort(f)]] = np.arange(len(u)); keep = u[np.argsort(f)]; ix = order[ix]; src = first[keep]; nv = len(src); T = ix.reshape(-1, 3); assert nv < 65536, o.name
    fl = T[walk(T)].reshape(-1); u, f = np.unique(fl, return_index=True); order = np.empty(nv, np.int64); order[u[np.argsort(f)]] = np.arange(nv); ix = order[fl]; src = src[u[np.argsort(f)]]; V = vi[src]; pl = predictors(ix.reshape(-1, 3), nv)
    if src_ids is not None: src_ids.append(V)
    P = g(verts(o))[V]; lo = np.floor(P.min(0) / UNIT) * UNIT; qp = np.round((P - lo) / UNIT).astype(np.int64); assert qp.max() < 65536; hw = np.r_[-1, np.maximum.accumulate(ix)[:-1]] + 1 - ix
    N = n[src]; N = N / np.maximum(np.abs(N).sum(1, keepdims=True), 1e-9); O = N[:, :2]; O = np.where(N[:, 2:] < 0, (1 - np.abs(O[:, ::-1])) * np.where(O >= 0, 1, -1), O) # octahedral normals
    names = [x.name for x in o.vertex_groups]; W = np.zeros((len(m.vertices), 4)); B = np.zeros((len(m.vertices), 4), np.uint8)
    for x in m.vertices:
        gs = sorted(((q.weight, BI[names[q.group]]) for q in x.groups if q.weight > 1e-4 and names[q.group] in BI), reverse=True)[:4]; t0 = sum(q[0] for q in gs) or 1
        if not gs: gs = [(1, 2)]
        for k, (w, b) in enumerate(gs): W[x.index, k] = w / t0; B[x.index, k] = b
    w8 = np.round(W * 255).astype(int); w8[:, 0] += 255 - w8.sum(1)
    def put(a): a = np.ascontiguousarray(a); off = blob.tell(); blob.write(a.tobytes()); blob.write(b'\0' * (-blob.tell() % 4)); return off
    d = {k: (list(o[k]) if hasattr(o[k], '__len__') and not isinstance(o[k], str) else o[k]) for k in KEYS if k in o.keys()}
    col = m.color_attributes.get('Col'); h = dict(name=o.name, nv=nv, ni=len(ix), lo=lo.round(6).tolist(), i=put(planes(hw)), p=put(planes(zig(residual(qp, pl)).T)), n=put(zig8(residual(np.round(O * 127), pl, True)).T), uv=put(planes(zig(residual(np.round(np.c_[uv[src][:, 0], 1 - uv[src][:, 1]].clip(0, 1) * 16384), pl)).T)), b=put(B[V].T), w=put(w8[V].astype(np.uint8).T), m=d)
    if col: c = np.empty(len(m.vertices) * 4, np.float32); col.data.foreach_get('color', c); h['c'] = put(np.clip(np.round(c.reshape(-1, 4)[V][:, :3] ** (1 / 2.2) * 255), 0, 255).astype(np.uint8).T)
    if m.shape_keys:
        ks = m.shape_keys.key_blocks; b0 = np.array([k.co for k in ks[0].data]); n0 = np.array(ks[0].normals_vertex_get()).reshape(-1, 3); h['morphs'] = []
        for k in ks[1:]:
            c = np.array([q.co for q in k.data]); dp = g(c - b0)[V]; dn = g(np.array(k.normals_vertex_get()).reshape(-1, 3) - n0)[V]; a = np.where((np.abs(dp).max(1) > 2e-5) | (np.abs(dn).max(1) > .01))[0]; s = float(np.abs(dp).max()) or 1
            h['morphs'].append(dict(name=k.name, n=len(a), s=s, i=put(planes(np.diff(a, prepend=0))), p=put(planes(zig(np.round(dp[a] / s * 4095)).T)), d=put(zig8(np.clip(np.round(dn[a] * 63), -127, 127)).T)))
    return h
Q = {'color': 60, 'normal': 56, 'orm': 55} # AVIF quality
def convert(name, src, size, alpha, jobs):
    """start one texture conversion; name without extension, ends in the channel → path of the result"""
    c = name.rsplit('_', 1)[1]; w = name + ('_a' if alpha and c == 'color' else '') + '.avif'; jobs.append(subprocess.Popen(['python', os.path.join(os.path.dirname(__file__), 'tex.py'), w, src, str(size // (2 if c == 'orm' else 1)), str(Q[c])])); return w
SHARED = dict(strands=(512, True), towel=(512, False)) # texture sets used by several fighters live once in shared.bin
def shared_bin(out):
    from body import SRC
    d = SRC + '/parts/shared'; o = out + '/shared.bin'; src = {k: {c: f'{d}/{k}_{c}.png' for c in Q} for k in SHARED}; f = [q for s in src.values() for q in s.values()]
    if os.path.exists(o) and os.path.getmtime(o) > max(os.path.getmtime(q) for q in f + [os.path.abspath(__file__)]): return
    t = f'{out}/tmp_shared{os.getpid()}'; os.makedirs(t); jobs = []; tex = {k: {c: convert(f'{t}/{k}_{c}', q, SHARED[k][0], SHARED[k][1], jobs) for c, q in s.items()} for k, s in src.items()}
    for j in jobs: assert j.wait() == 0
    H = dict(id='shared', v=2, tex={}); data = []; off = 0
    for k, s in tex.items():
        H['tex'][k] = {}
        for c, p in s.items(): b = open(p, 'rb').read(); H['tex'][k][c] = [off, len(b)]; data.append(b); off += len(b); os.remove(p)
    j = json.dumps(H, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
    with open(t + '/s', 'wb') as f: f.write(len(j).to_bytes(4, 'little')); f.write(j); [f.write(b) for b in data]
    try: os.replace(t + '/s', o)
    except PermissionError: # something is reading the old one, which is fine as long as nothing changed
        if open(o, 'rb').read() != open(t + '/s', 'rb').read(): raise
        os.remove(t + '/s')
    os.rmdir(t); print('PACK shared total KB', off // 1024)
def pack(cid, objs, joints, tex, out, extra=None):
    """tex: {set: {color|normal|orm: path to webp}}"""
    blob = io.BytesIO(); parts = [part(o, blob) for o in objs]; geo = zlib.compress(blob.getvalue(), 9)
    R = {b: [round(float(q), 5) for q in (p[0], p[2], -p[1])] for b, p in joints.items()}
    H = dict(id=cid, v=2, unit=UNIT, geo=[0, len(geo)], raw=len(blob.getvalue()), parts=parts, bones=EXTRA, parent=[BI[PARENT[b]] for b in EXTRA], rest=[R[b] for b in CORE], xrest=[R[b] for b in EXTRA], tex={}, **(extra or {})); data = [geo]; off = len(geo)
    for k, s in tex.items():
        H['tex'][k] = {}
        for c, p in s.items(): b = open(p, 'rb').read(); H['tex'][k][c] = [off, len(b)]; data.append(b); off += len(b)
    j = json.dumps(H, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
    with open(out, 'wb') as f: f.write(len(j).to_bytes(4, 'little')); f.write(j); [f.write(b) for b in data]
    print('PACK', cid, 'verts', sum(p['nv'] for p in parts), 'tris', sum(p['ni'] for p in parts) // 3, 'geo KB', len(geo) // 1024, 'total KB', off // 1024)
def pieces(on, ed):
    """number of the connected piece every vertex with on belongs to"""
    lab = np.arange(len(on)); e = ed[on[ed].all(1)]
    while len(e):
        m = lab[e].min(1); l2 = lab.copy(); np.minimum.at(l2, e[:, 0], m); np.minimum.at(l2, e[:, 1], m); l2 = l2[l2]
        if (l2 == lab).all(): break
        lab = l2
    return lab
PARTS = np.array([1 if b[:-1] in ('uarm', 'farm', 'hand') or b in EXTRA or b[:3] == 'fin' else 2 if b[:-1] in ('thigh', 'shin', 'foot', 'toe') else 0 for b in BONES]) # trunk, arms, legs
def covered(me, covers, W):
    """which vertices of the skin mesh (weights W) lie under the given cloth and gear objects"""
    from mathutils.bvhtree import BVHTree; part = lambda W: np.stack([W[:, PARTS == k].sum(1) for k in range(3)], 1); own = part(W)
    G = {}; n = len(me.vertices); hid = np.zeros(n, bool); ed = np.array([e.vertices[:] for e in me.edges]); trees = []
    for c in covers: V, F, C = G.setdefault((c.get('near', .075), c.get('poke', .004)), ([], [], [])); k = len(V); V += [v.co.copy() for v in c.data.vertices]; F += [[i + k for i in p.vertices] for p in c.data.polygons]; w = part(weights(c)); C += [w[list(p.vertices)].mean(0) for p in c.data.polygons]
    for (near, poke), (V, F, C) in G.items(): # near: how far away a cover still counts; poke: how deep skin may stick out of it
        if F:
            t = BVHTree.FromPolygons(V, F); trees.append(t); h = np.zeros(n, bool); C = np.array(C + [[0, 0, 0]])
            for p in {.004, (.004 + poke) / 2, poke}: f = [t.ray_cast(v.co - v.normal * p, v.normal, near + p - .004)[2] for v in me.vertices]; h |= np.minimum(own, C[[-1 if i is None else i for i in f]]).sum(1) > .3 # only what moves along with the skin: the side of a tank top does not cover the arm next to it
            if poke > .004: h |= np.bincount(pieces(~h, ed), minlength=n)[pieces(~h, ed)] <= 12 # a few exposed vertices enclosed by covered ones (between the toes) count as covered
            hid |= h
    # an open patch in the middle of a wide garment (the elbow or the armpit in a jacket) is covered too: it touches no border of the mesh and has cloth in front of it, only further away
    use = np.zeros(len(me.loops), int); me.loops.foreach_get('edge_index', use); rim = np.zeros(n, bool); rim[ed[np.bincount(use, minlength=len(ed)) == 1]] = True; lab = pieces(~hid, ed)
    co = np.array([v.co for v in me.vertices]); no = np.array([v.normal for v in me.vertices])
    for k in np.unique(lab[~hid]):
        q = np.where((lab == k) & ~hid)[0]
        if len(q) > 90 or rim[q].any(): continue
        sleeve = abs(co[q, 0].mean()) > .2 and np.linalg.norm(no[q].mean(0)) > .5 # a patch on one side of an arm; a bare thumb faces every way
        if sleeve or np.mean([any(t.ray_cast(me.vertices[i].co, me.vertices[i].normal, .35)[0] is not None for t in trees) for i in q.tolist()]) > .6: hid[q] = True
    return hid
ROWS = 4; WIDE = 8; SINK = np.array([0, .004, .007, .010] + [.012] * 6); DEEP = .014; NEAR = 3; WAIST = 1.12 # margin of skin that stays under clothing next to an opening: rows of vertices (WIDE: under an open shirt, which swings away from the body), how deep each is sunk, the most it may be sunk, and how many rows are never left out above the waist (a gap there would show at once; further down the skin would come through the trousers in a crouch)
MOVES = 'guard cross round power block knee upper axe held duck sweep stomp getup hitgut dash lieup'.split()
def rings(hid, ed, rows=ROWS):
    """0 = open skin, 1 … rows = steps under the clothing, 9 = deeper"""
    r = np.where(hid, 9, 0)
    for k in range(1, rows + 1): t = np.zeros(len(r), bool); t[ed[r[ed[:, 0]] < k, 1]] = True; t[ed[r[ed[:, 1]] < k, 0]] = True; r[t & (r == 9)] = k
    return r
def weights(o):
    W = np.zeros((len(o.data.vertices), len(BONES))); n = [BI.get(x.name, -1) for x in o.vertex_groups]
    for v in o.data.vertices:
        for q in v.groups:
            if n[q.group] >= 0: W[v.index, n[q.group]] = q.weight
    return W / np.maximum(W.sum(1, keepdims=True), 1e-9)
def fk(J, p):
    """skin matrices (bones and twist bones × 3 × 4) of a stored fighting pose"""
    from mathutils import Quaternion; G = {}; out = np.zeros((len(BONES), 3, 4))
    for b in BONES:
        x, y, z, w = p['q'].get(b, (0, 0, 0, 1)); r = np.array(Quaternion((w, x, -z, y)).normalized().to_matrix())
        if b == 'hips': h = p['hip']; R, t = r, np.array([h[0], -h[2], h[1]])
        else: R, t = G[PARENT[b]]; R, t = R @ r, R @ (np.array(J[b]) - np.array(J[PARENT[b]])) + t
        G[b] = R, t; out[BI[b], :, :3] = R; out[BI[b], :, 3] = t - R @ np.array(J[b])
    return np.concatenate([out, twist_bones(out, J)])
def comes_out(P, N, W, J, covers):
    """how deep points of the skin have to be sunk to stay under the cloth in the fighting poses (0: they never come through)"""
    from mathutils.bvhtree import BVHTree; from mathutils import Vector
    poses = json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/poses.json')); V, F, Q, k, need = [], [], [], 0, np.zeros(len(P))
    for c in covers: V.append([v.co[:] for v in c.data.vertices]); Q.append(weights(c)); F += [[i + k for i in p.vertices] for p in c.data.polygons]; k += len(V[-1])
    V = np.concatenate(V); Q = spread_twist(np.concatenate(Q), V, J); W = spread_twist(W, P, J); move = lambda A, P: np.einsum('nij,nj->ni', A[:, :, :3], P) + A[:, :, 3]
    for p in MOVES:
        M = fk(J, poses[p]); A = np.einsum('nb,bij->nij', W, M); n = np.einsum('nij,nj->ni', A[:, :, :3], N); n /= np.linalg.norm(n, axis=1, keepdims=True); t = BVHTree.FromPolygons(move(np.einsum('nb,bij->nij', Q, M), V).tolist(), F)
        for i, (x, d) in enumerate(zip((move(A, P) + n * .003).tolist(), n.tolist())): # from 3 mm above the skin: no cloth further out, but cloth just below → it shows
            if t.ray_cast(x, d, .06)[0] is None:
                h = t.ray_cast(x, [-q for q in d], .035)
                if h[0] is not None and h[1].dot(Vector(d)) > .2: need[i] = max(need[i], h[3])
    return need
def give_weights(o, W):
    for b in BONES:
        w = W[:, BI[b]]; ids = np.where(w > 1e-4)[0]
        if len(ids):
            q = o.vertex_groups.new(name=b)
            for i in ids: q.add([int(i)], float(w[i]), 'REPLACE')
