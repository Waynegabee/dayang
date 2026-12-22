"""Vehicles, workshop things and lamps for the arenas. Every function works without arguments and returns objects built round the origin, front to -y, standing on z = 0 (lamps marked "hangs" hang from z = 0).
Vehicles: scooter (nose to -y), car and truck (along x, nose to -x, side to the viewer). Workshop: tyre, tyre_stack, wheel, oil_drum, jerrycan, oil_can, bottle, carton, battery, funnel, rag, toolcart, toolbox, workbench, pegboard, shelf_unit, floor_jack, compressor, lift_table, engine_block, exhaust_pipes, hose_reel, extinguisher, cone, wheel_stop, barrier. Lamps return (objects, [points for light()])."""
from kit import *
from mathutils.bvhtree import BVHTree
cube = box; TAU = 2 * math.pi; INK = 'plastic:#1c1d1f'

# ---------- curved surfaces: S(u, v) -> points; grid() samples it, skin() makes the mesh, patch() lays lamps, windows and lids on it
def rnd(seed): return np.random.default_rng(int(seed) + 11)
def A(*q): return np.array(q, float)
def vec(*q): return np.stack(np.broadcast_arrays(*[np.asarray(k, float) for k in q]), -1)
def ease(xs, ys):
    """smooth curve through points: f(x), constant beyond the ends"""
    xs, ys = np.array(xs, float), np.array(ys, float); d = np.gradient(ys, xs)
    def f(x):
        x = np.clip(np.asarray(x, float), xs[0], xs[-1]); i = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2); h = xs[i + 1] - xs[i]; t = (x - xs[i]) / h
        return (1 + 2 * t) * (1 - t) ** 2 * ys[i] + t * (1 - t) ** 2 * h * d[i] + t * t * (3 - 2 * t) * ys[i + 1] + t * t * (t - 1) * h * d[i + 1]
    return f
def lerps(xs, ys): return lambda x: np.interp(x, xs, ys)
def oval(t, p=2.0): """point of a rounded square: p 2 circle, 4 soft box""" ; c, s = np.cos(t), np.sin(t); return np.sign(c) * np.abs(c) ** (2 / p), np.sign(s) * np.abs(s) ** (2 / p)
def grid(S, us, vs): u, v = np.meshgrid(us, vs); return np.asarray(S(u, v), float)
def bmof(P, ring=False, keep=None, caps=''):
    P = np.asarray(P, float); r, c = P.shape[:2]; n = c if ring else c - 1; bm = bmesh.new(); V = [bm.verts.new(q) for q in P.reshape(-1, 3)]
    for i in range(r - 1):
        for j in range(n):
            if keep is None or keep[i][j]: bm.faces.new([V[i * c + j], V[i * c + (j + 1) % c], V[(i + 1) * c + (j + 1) % c], V[(i + 1) * c + j]])
    if 'a' in caps: bm.faces.new(V[:c][::-1])
    if 'b' in caps: bm.faces.new(V[-c:])
    return bm
def close(bm, m, ref=None, sharp=42, thick=0, sub=0, name='skin'):
    """bmesh -> object with outward normals (away from ref, default the middle), soft edges below `sharp` degrees; thick: wall thickness inwards; sub: levels of subdivision"""
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=2e-5); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update()
    q = Vector(ref) if ref is not None else sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
    if sum(f.calc_area() * f.normal.dot((f.calc_center_median() - q).normalized()) for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    d = bpy.data.meshes.new(name); bm.to_mesh(d); bm.free(); o = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(o)
    if sub: w = o.modifiers.new('s', 'SUBSURF'); w.levels = w.render_levels = sub
    if thick: w = o.modifiers.new('t', 'SOLIDIFY'); w.thickness = thick; w.offset = -1
    if sub or thick: n = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = n; bpy.data.meshes.remove(d); d = n
    dress(o, m); boxuv(o); d.shade_smooth(); d.set_sharp_from_angle(angle=rad(sharp)); return o
def skin(P, m, ring=False, ref=None, keep=None, caps='', sharp=42, thick=0, sub=0, name='skin'): return close(bmof(P, ring, keep, caps), m, ref, sharp, thick, sub, name)
def normals(S, u, v, ref, e=1e-3):
    n = np.cross(S(u + e, v) - S(u - e, v), S(u, v + e) - S(u, v - e)); n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12); return n if (n * (S(u, v) - np.array(ref))).sum() > 0 else -n
def patch(S, quad, ref, m='gloss', n=(4, 2), off=.006, edge=.07, k=0, sink=.004):
    """lamp, window or lid lying on a surface with a bevelled rim. quad: (u, v) of lower left, lower right, upper right, upper left corner; ref: a point inside the body; off: how far it stands out; k: 0 square .. 1 round; edge: width of the bevel as a share"""
    L = lambda q: (np.r_[-1, np.linspace(-1 + edge, 1 - edge, q), 1], np.r_[-sink, np.full(q, off), -sink]); (a, oa), (b, ob) = L(n[0]), L(n[1]); a, b = np.meshgrid(a, b); O = np.minimum(*np.meshgrid(oa, ob)); a, b = a * np.sqrt(1 - k * b * b / 2), b * np.sqrt(1 - k * a * a / 2); a, b = (a + 1) / 2, (b + 1) / 2; Q = np.array(quad, float); u, v = [(1 - b) * ((1 - a) * Q[0, i] + a * Q[1, i]) + b * ((1 - a) * Q[3, i] + a * Q[2, i]) for i in (0, 1)]
    return skin(S(u, v) + normals(S, u, v, ref) * O[..., None], m, ref=ref, sharp=50, name='patch')
def seam(S, uv, ref, on=None, w=.005, m='dark', off=.0016, step=.03):
    """panel gap: a thin dark line on a surface through (u, v) points; on: the mesh it has to lie on"""
    q = np.array(uv, float); p = S(q[:, 0], q[:, 1]); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; k = np.unique(np.r_[l, np.linspace(0, l[-1], max(2, round(l[-1] / step)))]); u, v = np.interp(k, l, q[:, 0]), np.interp(k, l, q[:, 1]); p = S(u, v); n = normals(S, u, v, ref)
    if on: t = BVHTree.FromPolygons([x.co for x in on.data.vertices], [x.vertices[:] for x in on.data.polygons]); h = [t.find_nearest(Vector(x)) for x in p]; p = np.array([x[0] for x in h])
    t = np.gradient(p, axis=0); s = np.cross(t, n); s /= np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1e-9); p = p + n * off; return skin(np.stack([p - s * w / 2, p + s * w / 2]), m, ref=ref, name='seam')
def ball(at, r, m, n=12, k=8, p=2.0, rot=0): """egg with three radii; p > 2 boxier""" ; r = r if hasattr(r, '__len__') else (r, r, r); a, b = np.meshgrid(np.arange(n) * TAU / n, np.linspace(-math.pi / 2, math.pi / 2, k + 1)); (c, s), (q, z) = oval(a, p), oval(b, p); return place(skin(vec(r[0] * c * q, r[1] * s * q, r[2] * z), m, True, ref=(0, 0, 0), name='ball'), at, rot)
def blob(C, a, b, m, p=2.0, n=14, U=(1, 0, 0), W=(0, 0, 1), caps='ab', **k):
    """body along a line of centres C with rounded cross-sections of half widths a (along U) and b (along W)"""
    C = np.asarray(C, float); N = len(C); t = np.arange(n) * TAU / n; c, s = oval(t, p); a, b = np.broadcast_to(a, (N,)), np.broadcast_to(b, (N,)); return skin(C[:, None] + (a[:, None] * c)[..., None] * np.array(U, float) + (b[:, None] * s)[..., None] * np.array(W, float), m, True, caps=caps, **k)
def side(poly, x, t, m, bevel=.006, back=False):
    """outline of (y, z) points as a plate from x back to x - t, rounded at the front edge (back: at both)"""
    P = np.array(poly, float); d = np.roll(P, -1, 0) - np.roll(P, 1, 0); n = np.stack([d[:, 1], -d[:, 0]], 1) / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); n *= np.sign(((P - P.mean(0)) * n).sum()); f = np.sign(t); t = abs(t); L = [(x, bevel), (x - f * bevel, 0), (x - f * (t - bevel * back), 0)] + ([(x - f * t, bevel)] if back else [])
    return skin([[(q, *k) for k in P - n * i] for q, i in L], m, True, caps='ab', sharp=50, name='side')
def belt(a, ra, b, rb, n=9):
    """outline round two circles, as (y, z) points"""
    a, b = np.array(a, float), np.array(b, float); d = b - a; f = math.atan2(d[1], d[0]); g = math.acos(np.clip((ra - rb) / np.hypot(*d), -1, 1)); A = np.linspace(f + g, f + TAU - g, n); B = np.linspace(f - g, f + g, n); return [*(a + ra * np.stack([np.cos(A), np.sin(A)], 1)), *(b + rb * np.stack([np.cos(B), np.sin(B)], 1))]
def pipe(path, r=.01, n=6, m='body', round_=0, **k):
    """kit.tube with lighter bends"""
    P = [A(*q) for q in path]
    if round_:
        Q = [P[0]]
        for a, b, c in zip(P, P[1:], P[2:]): u, w = a - b, c - b; j = min(round_, np.linalg.norm(u) * .45, np.linalg.norm(w) * .45); u, w = b + u / np.linalg.norm(u) * j, b + w / np.linalg.norm(w) * j; Q += [u, (u + 2 * b + w) / 4, w]
        P = Q + [P[-1]]
    return tube(P, r, n, m, **k)
def bent(o, M): o.matrix_world = M @ o.matrix_world; return o
def ground(o, z=0): """sets an object down on height z""" ; M = np.array(o.matrix_world); return bent(o, Matrix.Translation((0, 0, z - min(float(M[2, :3] @ np.array(v.co) + M[2, 3]) for v in o.data.vertices))))
def turned(objs, at, axis, a):
    """turns a group about an axis through a point"""
    M = Matrix.Translation(at) @ Matrix.Rotation(rad(a), 4, Vector(axis)) @ Matrix.Translation(-Vector(at)); [bent(o, M) for o in everything(objs)]; return objs
def flipx(objs):
    """mirror image of a group in x"""
    r = []; X = Matrix.Diagonal((-1, 1, 1, 1))
    for o in everything(objs): c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); c.data.transform(X @ o.matrix_world); c.data.flip_normals(); c.matrix_world = Matrix(); r.append(c)
    return r
def one(objs, name=None, dirt=None, **k):
    """joins a group into one object at the origin; dirt: fn(points) -> factors, multiplied with the colours that are there"""
    if '--parts' in ARGS: import collections; c = collections.Counter(); [c.update({o.name.split('.')[0]: tris(o)}) for o in everything(objs)]; print('PARTS', name, len(everything(objs)), c)
    L = everything(objs); kept = set(kit_cache().values())
    for q in L: q.data = q.data.copy() if q.data in kept else q.data # boxes share a cached mesh, joining must not change it
    o = join(L, name) if len(L) > 1 else L[0]; o.name = name or o.name; o.data = o.data.copy() if o.data.users > 1 else o.data; o.data.transform(o.matrix_world); o.matrix_world = Matrix()
    if dirt: soil(o, dirt)
    return tag(o, **k) if k else o
def kit_cache(): import kit; return {k: v for k, v in kit.S['cache'].items() if not isinstance(v, list)}  # props_street keeps lists in the same place
def soil(o, fn):
    d = o.data; 'Col' in d.color_attributes or tint(o, [1, 1, 1]); co = np.empty(len(d.vertices) * 3); d.vertices.foreach_get('co', co); a = d.color_attributes['Col']; q = np.empty(len(d.vertices) * 4, np.float32); a.data.foreach_get('color', q); q = q.reshape(-1, 4); q[:, :3] *= np.clip(fn(co.reshape(-1, 3)), 0, 1).astype(np.float32); a.data.foreach_set('color', q.reshape(-1)); return o
def dirty(k=.5, h=.45, col=(.42, .35, .27), seed=0, spots=0):
    """dirt for one(): strongest on the ground, gone at height h, uneven; spots: patches everywhere"""
    s = np.random.default_rng(seed).random(6) * 6
    def f(p): n = .5 + .25 * np.sin(p[:, 0] * 9 + s[0]) * np.sin(p[:, 1] * 11 + s[1]) + .25 * np.sin(p[:, 0] * 23 + p[:, 2] * 17 + s[2]) * np.sin(p[:, 1] * 19 + s[3]); w = np.clip(k * np.clip(1 - p[:, 2] / h, 0, 1) ** 1.3 * (.55 + .9 * n) + spots * np.clip(n - .45, 0, 1) * 1.6, 0, .92)[:, None]; return 1 - w + w * np.array(col)
    return f

# ---------- wheels, axis along x, centre in the origin
def rubber(R, w, q, n=24, open_=False, m='rubber:#3a3a3b'):
    """tyre: R outer radius, w width, q rim radius; two grooves and notched shoulders; open_: with the inside (for loose tyres)"""
    g = .03 * R; pr = [(q, -.36, 0), (q + (R - q) * .45, -.5, 0), (R - .1 * R, -.46, .5), (R - .012 * R, -.36, 1), (R, -.19, 0), (R - g, -.145, 0), (R, -.1, 0)]; pr += [(r, -x, k) for r, x, k in pr[::-1]]
    if open_: pr += [(q + .004, .3, 0), (R - .16 * R, .4, 0), (R - .08 * R, 0, 0), (R - .16 * R, -.4, 0), (q + .004, -.3, 0)]
    a = np.arange(n) * TAU / n; P = np.array([[(x * w, (r - k * g * (j % 3 == 0)) * math.cos(t), (r - k * g * (j % 3 == 0)) * math.sin(t)) for j, t in enumerate(a)] for r, x, k in pr]); P = np.concatenate([P, P[:1]]) if open_ else P; return skin(P, m, True, sharp=30, name='tyre', ref=None if not open_ else (0, 0, 0))
def ringx(prof, n, m, **k): """turned part about the x axis: (radius, x) points""" ; a = np.arange(n) * TAU / n; return skin([[(x, r * math.cos(t), r * math.sin(t)) for t in a] for r, x in prof], m, True, **k)
def castwheel(R, w, q, m='satin:#8d9196', spokes=5, disc=0, n=24):
    """scooter wheel with cast spokes; disc: side (-1, 1) of the brake disc, 0 none"""
    h = w * .37; o = [rubber(R, w, q, n), ringx([(q + .003, -h), (q - .016, -h * .8), (q - .016, h * .8), (q + .003, h)], n, m, ref=None, sharp=30), ringx([(0, -h * .95), (.024, -h * .95), (.036, -h * .5), (.036, h * .5), (.024, h * .95), (0, h * .95)], 10, m)]; flipn(o[1])
    for i in range(spokes):
        for s in (-.17, .17): a = i * TAU / spokes; b = a + s; o.append(blob([(0, .03 * math.cos(a + s * 2), .03 * math.sin(a + s * 2)), (0, (q - .012) * math.cos(b), (q - .012) * math.sin(b))], [h * .5, h * .6], [.009, .011], m, 3, 5, (1, 0, 0), (0, -math.sin(a), math.cos(a)), caps=''))
    if disc: o += [ringx([(.07, disc * h * .98), (.07, disc * h * 1.06), (.098, disc * h * 1.06), (.098, disc * h * .98), (.07, disc * h * .98)], 18, 'steel', ref=None)]
    return o
def flipn(o): o.data.flip_normals(); o.data.shade_smooth(); return o

# ---------- scooter
def scooter(color='#b8372b', variant=0, box=False, seed=1, plate=None, cover=False, m='gloss'):
    """125 cc step-through scooter on its centre stand, nose to -y. variant 0 modern, 1 older and boxy, 2 delivery machine; box: insulated delivery box on the carrier (always with 2); cover: rain cover pulled over seat and handlebar"""
    g = rnd(seed * 7 + variant); old = variant == 1; B = f'{m}:{color}'; K = 'plastic:#232427'; al = 'satin:#9a9ea2'; o = []; f = []; R, W, q = (.215, .1, .125) if old else (.23, .115, .15); ax = (0, -.64, R); rx = (0, .62, R + .012); ref = (0, -.38, .65)
    # front shield: outer skin S(u -1..1 across, v height), inner panel behind it
    zs = [.33, .42, .52, .62, .72, .80, .87, .92]; hw = ease(zs, [.13, .165, .19, .2, .2, .19, .165, .13] if not old else [.17, .185, .195, .2, .2, .195, .185, .17]); yf = ease(zs, [-.36, -.405, -.46, -.52, -.565, -.56, -.52, -.465] if not old else [-.39, -.42, -.445, -.465, -.475, -.475, -.46, -.43]); yb = ease(zs, [-.29, -.305, -.32, -.335, -.35, -.363, -.375, -.385]); e = 2.6 if old else 1.55
    def S(u, v): a = u * math.pi / 2; c, s = np.sin(a), np.cos(a); return vec(hw(v) * np.sign(c) * np.abs(c) ** (2 / max(2, e)), yb(v) - .012 - (yb(v) - .012 - yf(v)) * np.abs(s) ** (2 / e), v)
    def I(u, v): return vec(hw(v) * u, yb(v) + .012 * (1 - np.abs(u) ** 6) - .02 * np.exp(-(u / .35) ** 2) * (v > 0), v)
    vs = np.linspace(.285, .92, 9); us = np.linspace(-1, 1, 15); sk = skin(grid(S, us, vs), B, ref=ref); G = grid(I, np.linspace(-.985, .985, 7), vs[::2] if len(vs) % 2 else vs); o += [sk, skin(np.concatenate([grid(S, [-1], vs[::2]), G, grid(S, [1], vs[::2])], 1), K, ref=ref)]; rim = [S(np.array(k), v) for k, vv in ((-1., vs), (1., vs[::-1])) for v in vv]; o.append(pipe(rim[:9] + [np.array(I(u, .92)) for u in (-.6, 0, .6)] + rim[9:], .009, 5, K if not old else 'chrome', caps=False)); top = grid(S, us, [.92])[0]; o.append(skin(np.stack([top, vec(top[:, 0], np.full(15, yb(.92)), np.full(15, .925))]), K, ref=(0, -.4, .8)))
    if old:
        o += [patch(S, [(-.42, .5), (.42, .5), (.36, .62), (-.36, .62)], ref, K, (6, 3), .005), patch(S, [(-.16, .72), (.16, .72), (.16, .765), (-.16, .765)], ref, 'chrome', (4, 2), .004, .2)] + [patch(S, [(s * .72, .74), (s * .5, .74), (s * .5, .81), (s * .72, .81)], ref, 'gloss:#d9761a', (4, 3), .014, .15) for s in (-1, 1)]
    else: # two slanted lamps, indicators above, dark mouth and a keel below
        for s in (-1, 1): o += [patch(S, [(s * .07, .60), (s * .56, .69), (s * .60, .775), (s * .10, .70)], ref, 'smoked', (7, 3), .003, .06), patch(S, [(s * .12, .622), (s * .40, .675), (s * .42, .735), (s * .14, .69)], ref, 'gloss:#a4adb0', (5, 3), .008, .12, .5), patch(S, [(s * .43, .69), (s * .54, .71), (s * .565, .76), (s * .44, .735)], ref, 'gloss:#e08a2a', (3, 3), .008, .12), seam(S, [(s * .10, .56), (s * .4, .62), (s * .72, .7), (s * .9, .80)], ref, sk), seam(S, [(s * .12, .78), (s * .45, .82), (s * .75, .85)], ref, sk)]
        o += [patch(S, [(-.16, .40), (.16, .40), (.24, .53), (-.24, .53)], ref, K, (6, 4), .004), patch(S, [(-.1, .80), (.1, .80), (.16, .885), (-.16, .885)], ref, K, (4, 3), .005)]
    o += [cube(.13, .012, .10, (0, -.318, .58), K, .005, rot=(-9, 0, 0)), pipe([(0, -.33, .76), (0, -.29, .75), (0, -.285, .775)], .006, 5, 'chrome'), cyl(.014, .012, 10, (.09, -.35, .82), 'chrome', rot=(-90, 0, 0))]
    # floor with side skirts and a ribbed mat
    fw = .165; Y = np.linspace(-.36, .16, 5); w = ease([-.36, -.25, 0, .16], [.12, fw, fw, .14]); o += [blob(vec(0 * Y, Y, .255 + .0 * Y), w(Y), .042, B, 5, 12, W=(0, 0, 1)), cube(.29, .30, .012, (0, -.12, .295), 'rubber:#3c3c3d', .004)] + [cube(.02, .28, .006, (x, -.12, .306), 'rubber:#3c3c3d', .002) for x in np.linspace(-.115, .115, 5)]
    o.append(blob(vec(0, np.linspace(-.3, .3, 4), [.2, .19, .2, .24]), [.09, .11, .11, .1], [.03, .035, .04, .05], K, 3, 10))
    # rear body D(t round, v along)
    ys = [.07, .1, .16, .26, .38, .52, .66, .78, .86, .885]; a_ = ease(ys, [.05, .098, .13, .155, .172, .176, .155, .115, .07, .03] if not old else [.09, .13, .15, .165, .175, .175, .17, .15, .12, .08]); zt = ease(ys, [.6, .66, .69, .705, .715, .73, .755, .78, .785, .76]) if not old else ease(ys, [.62, .67, .69, .70, .705, .71, .72, .73, .725, .70]); zb = ease(ys, [.36, .30, .29, .32, .40, .475, .55, .62, .67, .71]) if not old else ease(ys, [.36, .30, .29, .31, .38, .45, .49, .52, .55, .60]); p = 3.4 if old else 2.5; sh = lambda v: .22 * np.clip(1 - (v - .07) / .3, 0, 1); r2 = (0, .45, .58)
    def D(t, v): c, s = oval(t, p); h = (zt(v) - zb(v)) / 2; k = np.clip((v - .12) / .2, 0, 1) * (.03 if old else .075); return vec(a_(v) * c * (1 - .1 * np.maximum(-s, 0) + k * np.exp(-np.abs(s - .12 - .25 * v) / .16)), v + sh(v) * h * s, (zt(v) + zb(v)) / 2 + h * s)
    tt = np.array([-90, -62, -40, -22, -8, 4, 13, 22, 30, 38, 50, 90]); tt = np.radians(np.r_[tt, 180 - tt[-2:0:-1]]); bd = skin(grid(D, tt, [.07, .085, .12, .19, .28, .38, .48, .58, .68, .77, .84, .87, .885]), B, True, ref=r2, caps='ab'); o.append(bd)
    for s in (0, 1):
        M = lambda t: math.pi - t if s else t
        o += [patch(D, [(M(-.98), .17), (M(-1.0), .60), (M(-.16), .66), (M(-.32), .20)][::1 if not s else 1], r2, K, (7, 3), .004, .05), seam(D, [(M(.5), .17), (M(.12), .185), (M(-.1), .19)], r2, bd), seam(D, [(M(.95), .56), (M(.5), .60), (M(.22), .66), (M(.2), .83)], r2, bd), seam(D, [(M(-.16), .66), (M(-.1), .84)], r2, bd)]
        o += [patch(D, [(M(-.55), v), (M(-.55), v + .012), (M(-.3), v + .025), (M(-.3), v + .013)], r2, 'dark', (2, 2), .0065) for v in ((.26, .29, .32) if not old else ())]
    o += [patch(D, [(math.pi * .5 - .25, .125), (math.pi * .5 + .25, .125), (math.pi * .5 + .25, .16), (math.pi * .5 - .25, .16)], r2, K, (3, 2), .003)]
    # seat in two steps, piping round its lower edge
    sy = [.075, .11, .2, .32, .42, .48, .56, .66, .76, .81]; sw = ease(sy, [.05, .098, .13, .148, .15, .15, .15, .143, .125, .085]); s0 = ease(sy, [.68, .67, .675, .685, .695, .705, .72, .74, .765, .775]); s1 = ease(sy, [.72, .765, .785, .78, .785, .81, .842, .855, .855, .83]) if not old else ease(sy, [.715, .75, .77, .775, .78, .79, .80, .80, .80, .785])
    def T(t, v): c, s = oval(t, 2.7); h = (s1(v) - s0(v)) / 2; return vec(sw(v) * c, v, (s1(v) + s0(v)) / 2 + h * s)
    st = 'matte:#2a2a2c' if not old else 'matte:#3a2c25'; o.append(skin(grid(T, np.arange(12) * TAU / 12, [.075, .09, .13, .21, .32, .42, .48, .54, .64, .74, .79, .81]), st, True, caps='ab')); o += [seam(T, [(t, v) for v in [.47] for t in np.linspace(.1, math.pi - .1, 9)], (0, .4, .7), o[-1], .006, 'matte:#6a6a6c', .002)]
    # tail: lamp, indicators, grab rail with carrier, mudguard, plate
    zl = .725 if not old else .655; o += [ball((0, .872, zl), (.085, .034, .034), 'gloss:#a5120e', 10, 5, 3)] + [ball((s * .105, .84, zl), (.036, .034, .026), 'gloss:#dd7d1e', 7, 5, 2.6) for s in (-1, 1)] + [ball((0, .865, zl + .036), (.1, .03, .012), K, 8, 4, 3)]
    gz = .80 if not old else .775; o += [pipe([(-.135, .55, gz - .04), (-.14, .66, gz), (-.125, .92, gz + .035), (.125, .92, gz + .035), (.14, .66, gz), (.135, .55, gz - .04)], .012, 6, al, round_=.06)] + [pipe([(x, .74, gz + .012), (x, .92, gz + .035)], .006, 5, al, caps=False) for x in (-.05, .05)] + [pipe([(-.13, .8, gz + .02), (.13, .8, gz + .02)], .006, 5, al, caps=False)]
    my = [.74, .82, .875, .91, .935]; mz = [.60, .585, .50, .40, .31]; o.append(skin([[(x, y + .012 * (x / .07) ** 2 * -1, z) for x in np.linspace(-h, h, 3)] for y, z, h in zip(my, mz, (.07, .075, .08, .085, .08))], K, ref=(0, .62, .3), thick=.005)); tx = plate or f"{'永發旺興福順'[ord(g.choice(list('ABCDEFGHJKLMNPQRSTUVWXYZ'), 3)[0]) % 6]}-{g.integers(1000, 9999)}"  # never the pattern of a real number
    o += [cube(.26, .006, .145, (0, .921, .405), 'satin:#b9bcbf', .002, rot=(-14, 0, 180)), ball((0, .935, .345), (.022, .008, .022), 'gloss:#a5120e', 10, 4)]
    # rear wheel, engine and drive case, shock, exhaust
    o += [place(x, rx) if i else place(x, rx) for i, x in enumerate(castwheel(R, W, q, al, 5))]; hug = np.linspace(rad(35), rad(165), 8); o.append(skin([[(x, .62 - (R + .022 - abs(x) * .2) * math.cos(t), R + (R + .022 - abs(x) * .2) * math.sin(t)) for x in (-.062, 0, .062)] for t in hug], K, ref=rx, thick=.004))
    cs = belt((.23, .30), .088, (.62, R + .012), .078); o += [side(cs, .145, .075, 'satin:#74777b', .012), side(belt((.235, .30), .06, (.60, R + .02), .05), .152, .012, K, .005), cyl(.03, .012, 12, (.15, .23, .30), al, rot=(0, 90, 0)), blob([(.105, .3, .385), (.105, .42, .395), (.105, .56, .385)], [.045, .055, .045], [.045, .05, .04], K, 4, 8)] + [cyl(.007, .006, 5, (.144, y, z), 'steel', 0, rot=(0, 90, 0)) for y, z in [(.16, .345), (.17, .245), (.4, .365), (.42, .2)]]
    o += [blob(vec([-.12, -.06, .02, .08], .24, .285), [.075, .095, .1, .08], [.08, .1, .1, .08], 'satin:#6b6e72', 3.2, 8, (0, 1, 0)), ringx([(0, -.135), (.05, -.135), (.075, -.128), (.082, -.11), (.082, -.08)], 14, K), blob([(-.01, .02, .245), (-.01, .1, .27), (-.01, .17, .285)], .055, .05, 'satin:#5d6064', 4, 6)]; bent(o[-2], Matrix.Translation((0, .25, .3)))
    o += [pipe([(.13, .28, .30), (.17, .26, .30), (.175, .36, .245), (.2, .37, .243)], .008, 5, 'steel', round_=.02), cube(.05, .022, .012, (.205, .372, .238), 'rubber', .004)]
    for s in ((1,) if not old else (1, -1)): pr = [(.012, 0), (.012, .03)] + [((.029 if i % 2 else .021), .03 + i * .0165) for i in range(13)] + [(.013, .245), (.013, .30)]; o.append(lathe(pr, 7, (s * .098, .60, .28), 'satin:#a33026' if not old else 'chrome', (14, 0, 0)))
    mx = -.155; o += [pipe([(-.05, .16, .22), (-.09, .12, .17), (mx, .2, .15), (mx, .34, .21), (mx, .42, .245)], .015, 6, 'rust:#b59a86' if old else 'steel', round_=.05), lathe([(0, 0), (.028, .002), (.048, .03), (.056, .09), (.056, .36), (.048, .397), (.018, .402), (.016, .43), (.011, .43), (.011, .405), (0, .405)], 12, (mx, .40, .238), 'satin:#3b3d40' if not old else 'chrome', (-80, 0, 0))]
    a = np.linspace(rad(118), rad(242), 6); o.append(skin([[(mx + .066 * math.cos(t), .5 + v, .256 + v * .176 + .066 * math.sin(t)) for t in a] for v in np.linspace(-.03, .2, 4)], 'chrome' if not old else 'satin:#aeb1b4', ref=(mx, .58, .27), thick=.003)); o += [patch(lambda u, v: vec(mx + .066 * np.cos(u), .5 + v, .256 + v * .176 + .066 * np.sin(u)), [(math.pi - .5, k), (math.pi + .5, k), (math.pi + .5, k + .016), (math.pi - .5, k + .016)], (mx, .58, .27), 'dark', (3, 2), .001, .1, 0, 0) for k in (.0, .045, .09, .135)]
    # stands
    for s in (-1, 1): o += [pipe([(s * .06, .30, .19), (s * .09, .37, .06), (s * .13, .385, .012), (s * .15, .41, .012)], .011, 6, 'satin:#2b2c2e', round_=.02)]
    o += [pipe([(-.1, .372, .055), (.1, .372, .055)], .009, 5, 'satin:#2b2c2e', caps=False), pipe([(.13, .12, .2), (.15, .26, .13)], .008, 5, 'satin:#2b2c2e')]
    # steered part: wheel, fender, fork, bar
    f += [place(x, ax) for x in castwheel(R, W, q, al, 5, -1)]; up = np.array([0, .44, .898]); aw = np.array(ax)
    for s in (-1, 1): x = np.array([s * (W / 2 + .022), 0, 0]); f += [pipe([aw + x + up * -.03, aw + x + up * .17], .019, 7, al), pipe([aw + x + up * .15, aw + x + up * .42], .0145, 7, 'chrome', caps=False), cyl(.014, .02, 6, aw + x * 1.02 + A(-.01, 0, 0), 'steel', .002, rot=(0, 90, 0)), ball(aw + x * 1.2 + A(0, -.03, .03), (.006, .012, .018), 'gloss:#d9761a', 6, 4)]
    f += [blob([aw + A(-W / 2 - .02, .075, .045), aw + A(-W / 2 - .02, .098, .1)], .017, .024, 'satin:#8a2a22', 3, 8), pipe([aw + A(-W / 2 - .02, .09, .1), aw + A(-W / 2 - .03, .12, .2), aw + A(-.05, .19, .36)], .005, 4, 'rubber', caps=False)]
    n = 10; th = np.linspace(rad(22), rad(172), n); fw = ease([0, .12, .3, .6, 1], [.018, .05, .072, .076, .066]); rr = ease([0, .15, .5, .8, 1], [.02, .034, .042, .034, .022]); u = np.linspace(-1, 1, 7); k = np.linspace(0, 1, n); F = [[(x * fw(i), -(R + rr(i) - .05 * abs(x) ** 2.6) * math.cos(t), (R + rr(i) - .05 * abs(x) ** 2.6 * (1 if i > .1 else .5)) * math.sin(t)) for x in u] for t, i in zip(th, k)]; f.append(place(skin(F, B, ref=(0, 0, 0), thick=.005), ax)); f += [pipe([aw + A(s * .072, .0, .16), aw + A(s * .072, .1, .19)], .012, 5, B) for s in (-1, 1)]
    hy, hz = -.4, .965; X = np.array([-.2, -.19, -.14, -.07, 0, .07, .14, .19, .2]); ax_ = np.abs(X); hc = vec(X, hy + .1 * ax_, hz - .0 * ax_)
    if old: f += [blob(hc, [.03, .042, .064, .078, .082, .078, .064, .042, .03], [.02, .034, .052, .062, .064, .062, .052, .034, .02], B, 3.4, 12, (0, 1, 0)), blob([(0, hy - .06, hz - .005), (0, hy - .088, hz - .005), (0, hy - .1, hz - .005)], [.088, .086, .07], [.05, .048, .036], 'chrome', 4, 16), blob([(0, hy - .088, hz - .005), (0, hy - .104, hz - .005), (0, hy - .108, hz - .005)], [.078, .072, .05], [.041, .037, .02], 'gloss:#cfd3cf', 4, 16)]
    else: f += [blob(hc, [.026, .036, .056, .081, .092, .081, .056, .036, .026], [.018, .026, .035, .046, .05, .046, .035, .026, .018], B, 2.2, 12, (0, 1, 0)), blob([(0, hy - .05, hz + .03), (0, hy - .075, hz + .075), (0, hy - .07, hz + .105)], [.085, .075, .04], [.014, .008, .003], 'smoked', 2.6, 12, W=(0, 1, .3))]
    f += [blob([(0, hy + .015, hz + .03), (0, hy + .03, hz + .058), (0, hy + .034, hz + .064)], [.092, .085, .07], [.055, .046, .034], K, 3.4, 14, W=(0, 1, -.35)), blob([(0, hy + .034, hz + .0635), (0, hy + .036, hz + .0665)], [.068, .066], [.033, .031], 'smoked', 3.4, 12, W=(0, 1, -.35)), blob([(0, -.42, .86), (0, -.41, .95)], .05, .045, K, 2, 10, W=(0, 1, 0))]
    for s in (-1, 1):
        P = [A(s * .17, hy + .02, hz), A(s * .24, hy + .035, hz + .003), A(s * .345, hy + .06, hz)]; f += [pipe(P[1:], .0165, 7, 'rubber:#39393a'), ball(P[2], (.012, .019, .019), al, 7, 3), blob([A(s * .185, hy + .022, hz), A(s * .222, hy + .032, hz + .002)], .026, .026, K, 3, 7, (0, 1, 0)), blob([A(s * .2, hy - .012, hz + .02), A(s * .235, hy + .002, hz + .02)], .02, .012, K, 4, 6, (0, 1, 0)), pipe([A(s * .215, hy - .01, hz + .004), A(s * .25, hy - .022, hz - .002), A(s * .35, hy + .006, hz - .008)], (.007), 5, al, round_=.02)]
        c = A(s * .275, hy + .0, hz + .105); f += [pipe([A(s * .2, hy - .005, hz + .02), A(s * .215, hy - .015, hz + .06), c + A(-s * .02, -.012, -.012)], .0065, 5, K if not old else 'chrome', round_=.03)]
        r = (.055, .05) if old else (.062, .036); n0 = A(-s * .12, 1, .02); f += [turned([blob([c + A(0, -.022, 0), c + A(0, -.014, 0), c + A(0, .008, 0)], [r[0] * .55, r[0] * .92, r[0]], [r[1] * .55, r[1] * .9, r[1]], K if not old else 'chrome', 2 if old else 3, 12, caps='ab'), blob([c + A(0, .0075, 0), c + A(0, .0095, 0)], [r[0] * .88, r[0] * .86], [r[1] * .86, r[1] * .84], 'chrome', 2 if old else 3, 12)], c, (0, 0, 1), s * 14)]
    turned(f, (0, -.47, .6), (0, .44, .898), float(g.uniform(8, 17) * g.choice([-1, 1])) if seed else 0)
    if cover:
        f = everything([o, f]); low = [size(q)[0][2] < .5 for q in f]; [bpy.data.objects.remove(q) for q, l in zip(f, low) if not l]; o = [q for q, l in zip(f, low) if l]; f = []
        o.append(rain_cover(cover if isinstance(cover, str) else '#8d979c', seed))
    r = [one(o + f, 'scooter', dirty(.75 if old else .45, .5, seed=seed, spots=.35 if old else .05), mode='vert')]
    if cover: box = False; variant = 0
    r.append(plane(.25, .136, (0, .925, .41), printed(), (-14, 0, 180), art('plate', .25, .136, 520, text=tx)))
    if box or variant == 2: r.append(delivery_box(at=(0, .70, gz + .03), seed=seed))
    return r
def rain_cover(color, seed=1):
    """silver sheet over a parked scooter, held by its own weight"""
    g = rnd(seed); f = g.random(8) * 6; top = ease([-.72, -.62, -.52, -.42, -.32, -.18, 0, .2, .45, .7, .86, .95], [.66, .8, .95, 1.03, 1.0, .9, .85, .85, .885, .90, .86, .72]); w = ease([-.72, -.6, -.45, -.36, -.2, 0, .3, .6, .85, .95], [.1, .19, .31, .32, .25, .21, .215, .215, .2, .13]); hem = .36
    def S(u, y): # u -1 .. 1 from hem to hem
        a = np.abs(u); k = np.clip((a - .42) / .58, 0, 1); q = np.clip(a / .42, 0, 1); z = top(y) - .035 * q ** 3 - (top(y) - .035 - hem - .03 * np.sin(y * 9 + f[0] + (u > 0) * 2)) * k; bar = np.exp(-((y + .4) / .1) ** 2 - ((a * w(y) / .42 - .27) / .07) ** 2) * .09 * (k == 0); fold = k ** .7 * (np.sin(y * 21 + f[1] + u * 2) * .016 + np.sin(y * 37 + f[2] - u * 3) * .009) + np.sin(y * 14 + u * 9 + f[3]) * .004; r = w(y) * q ** .9 * (1 - .12 * k) + .05 * k * np.exp(-((y + .1) / .25) ** 2) + fold * (a > .3); return vec(np.sign(u) * r, y + .02 * k * np.sin(u * 8 + y * 12), z + bar + (k == 0) * .008 * np.sin(y * 26 + u * 7 + f[4]))
    P = grid(S, np.r_[-np.linspace(1, .42, 6), -.36, -.26, -.13, 0, .13, .26, .36, np.linspace(.42, 1, 6)], np.linspace(-.72, .95, 34))
    return skin(np.concatenate([[P[0] * A(1, 1, 0) + A(0, -.02, hem)], P, [P[-1] * A(1, 1, 0) + A(0, .02, hem)]]), f'tarp:{color}', ref=(0, .1, .5), sharp=60)
def delivery_box(w=.44, d=.42, h=.42, color='#c9551f', at=(0, 0, 0), seed=1):
    """insulated bag box of a delivery rider"""
    k = f'tarp:{color}'; o = [skin([[(x, y, z) for x, y in zip(*[q * a for q, a in zip(oval(np.arange(12) * TAU / 12 + .01, 9), (w / 2 * s, d / 2 * s))])] for z, s in ((0, .97), (.012, 1), (h * .5, 1.012), (h - .02, 1), (h, .97), (h + .006, .5))], k, True, caps='ab', sharp=50)]
    o += [skin([[(x, y, z) for x, y in zip(*[q * a for q, a in zip(oval(np.arange(12) * TAU / 12 + .01, 9), (w / 2 * s, d / 2 * s))])] for z, s in ((h * .8, 1.012), (h * .8, 1.03), (h * .83, 1.03), (h * .83, 1.012))], 'plastic:#1c1d1f', True, sharp=30)] + [cube(w * .9, .004, .03, (0, s * d / 2 * 1.015, h * .3), 'tarp:#dfe3e0', .001) for s in (-1, 1)] + [cube(.004, d * .9, .03, (s * w / 2 * 1.015, 0, h * .3), 'tarp:#dfe3e0', .001) for s in (-1, 1)] + [pipe([(-.07, 0, h), (-.06, 0, h + .035), (.06, 0, h + .035), (.07, 0, h)], .009, 5, 'rubber', round_=.03)]
    return place(one(o, 'delivery_box'), at)

# ---------- cars
def cap(N, S_, W, E, us, vs):
    """surface between four border lines (N, S_ across: same number of points; W, E along) with shares us, vs"""
    u, v = np.array(us)[None, :, None], np.array(vs)[:, None, None]; return (1 - v) * N[None] + v * S_[None] + (1 - u) * W[:, None] + u * E[:, None] - (1 - u) * (1 - v) * N[0] - u * (1 - v) * N[-1] - (1 - u) * v * S_[0] - u * v * S_[-1]
def over(o):
    """(x, y) -> point on top of an object"""
    t = BVHTree.FromPolygons([x.co for x in o.data.vertices], [x.vertices[:] for x in o.data.polygons]); f = lambda x, y: (lambda h: h[0][2] if h[0] else 0.)(t.ray_cast(Vector((x, y, 5)), Vector((0, 0, -1)))); return lambda x, y: vec(x, y, np.vectorize(f, otypes=[float])(x, y))
def roadwheel(R=.305, w=.185, q=.185, cap_=True, n=28, spokes=7):
    """car wheel, outside to +x, with a plastic cover or the bare steel disc"""
    h = w * .4; o = [rubber(R, w, q, n), flipn(ringx([(q + .002, h), (q - .012, h * .9), (q - .02, h * .3), (q - .02, -h)], n, 'satin:#85888b', sharp=30)), ringx([(q - .012, h * .5), (q * .62, h * .62), (q * .5, h * .95), (.03, h * .95), (0, h * .95)], 16, 'satin:#4a4c4f', ref=(-1, 0, 0))]
    if cap_:
        m = spokes * 6; a = np.arange(m) * TAU / m; rr = np.array([1.0, .93, .84, .60, .44, .2, 0]) * (q + .004); hx = np.array([.86, 1.02, 1.0, 1.1, 1.18, 1.2, 1.22]) * h; k = np.where(np.cos(a * spokes) < -.2, 1., 0.); P = np.array([[(x - .016 * j * (1 if i in (2, 3) else 0), r * math.cos(t), r * math.sin(t)) for t, j in zip(a, k)] for i, (r, x) in enumerate(zip(rr, hx))]); c = skin(P, 'satin:#b4b8bb', True, ref=(-1, 0, 0), sharp=25)
        co = np.array([v.co[:] for v in c.data.vertices]); d = np.hypot(co[:, 1], co[:, 2]) / q; g = (np.cos(np.arctan2(co[:, 2], co[:, 1]) * spokes) < -.2) & (d > .55) & (d < .9); soil(c, lambda p: np.where(g[:, None], .12, 1.)); o.append(c)
    else: o += [cyl(.008, .012, 4, (h * .93, .055 * math.cos(i * TAU / 5), .055 * math.sin(i * TAU / 5)), 'steel', 0, rot=(0, 90, 0)) for i in range(5)] + [skin([[(h * .66, r * math.cos(i * TAU / 8 + t), r * math.sin(i * TAU / 8 + t)) for t in (-.14, .14)] for r in (q * .68, q * .84)], 'dark', ref=(-1, 0, 0)) for i in range(8)]
    return o
def car(color='#8d9aa3', plate='永-8888', variant=0, seed=1, m=None, lit=0):
    """four-door sedan of the 1990s along x, nose to -x, side to the viewer. variant 1: older, dented, dusty, one wheel cover gone. lit > 0: head and tail lamps shine with that strength"""
    old = variant == 1; m = m or ('painted' if old else 'gloss'); B = f'{m}:{color}'; K = 'plastic:#26272a'; g = rnd(seed + variant * 5); L, Wd, p = 2.14, .845, 6.5; xw, Ra, zw = 1.30, .35, .305; sill = .19; inside = (0, 0, .6); o = []
    zt = ease([-2.14, -1.95, -1.7, -1.3, -.8, 0, .9, 1.5, 1.95, 2.14], [.735, .79, .835, .875, .905, .92, .935, .955, .95, .925]); dW = ease([0, .1, .3, .52, .60, .8, .92, 1], [.05, .022, .004, 0, .004, .022, .045, .085]); dF = ease([0, .15, .45, .62, .85, .94, 1], [.11, .035, 0, .02, .045, .07, .13]); dR = ease([0, .15, .45, .62, .85, .95, 1], [.10, .03, 0, .015, .025, .04, .085])
    def ring(kind, q, sx, sy, z, z1): # one point of the outline: 'n' nose or tail at width share q, 's' side at x = q
        k = np.clip((z - sill) / (z1 - sill), 0, 1); l = L - (dF(k) if sx < 0 else dR(k)); w = Wd - dW(k)
        if kind == 'n': return (sx * l * (1 - q ** p) ** (1 / p), sy * w * q, z)
        return (q, sy * w * (1 - min(1, abs(q / l)) ** p) ** (1 / p), z)
    nose = [0, .3, .56, .74, .85]; arch = lambda c: [c - Ra - .012] + [c - Ra * math.cos(t) for t in np.linspace(0, math.pi, 9)] + [c + Ra + .012]
    xs = [-1.86, *arch(-xw), -.8, -.5, -.1, .34, .7, *arch(xw), 1.86]; cols = [('n', q, -1) for q in nose] + [('s', x, -1 if x < 0 else 1) for x in xs] + [('n', q, 1) for q in nose[::-1]]; rows = [0, .07, .2, .36, .5, .6, .635, .78, .9, .97, 1]
    dents = [(g.uniform(-.8, .85), -1 if i % 2 else 1, g.uniform(.62, .8), g.uniform(.12, .2), g.uniform(.018, .032)) for i in range(5)] if old else []
    def column(kind, q, sx, sy):
        x = q if kind == 's' else sx * L; z1 = float(zt(x if kind == 's' else sx * L * (1 - q ** p) ** (1 / p))); d = min(abs(x - xw), abs(x + xw)) if kind == 's' else 9; inarch = d <= Ra + 1e-6; z0 = zw + math.sqrt(max(0, Ra * Ra - d * d)) if inarch else sill; r = []
        for i, v in enumerate(rows):
            z = z0 + (z1 - z0) * v; P = np.array(ring(kind, q, sx, sy, z, z1)); P[1] += sy * (.014 * (1 - v / .2) if inarch and v < .2 else 0)
            for a, s, h, rr, dd in dents:
                if s == sy or kind == 'n': P[1] -= s * dd * math.exp(-((P[0] - a) ** 2 + ((z - h) * 1.6) ** 2) / rr ** 2)
            r.append(P)
        e = r[0].copy(); e[1] -= sy * .07; e[0] -= (0 if kind == 's' else sx * .06); return [e] + r
    H = [np.array([column(k, q, sx, sy) for k, q, sx in cols]) for sy in (-1, 1)]; loop = np.concatenate([H[0], H[1][::-1][1:-1]]); body = skin(loop.transpose(1, 0, 2), B, True, ref=inside, sharp=38)
    # top: hood, trunk lid; the part under the cabin is left out
    n = len(nose); a, b = H[0][:, -1], H[1][:, -1]; N = np.concatenate([a[:n][::-1], b[1:n]]); S_ = np.concatenate([a[-n:], b[-n:-1][::-1]]); W, E = a[n - 1:len(a) - n + 1], b[n - 1:len(b) - n + 1]; us = (N[:, 1] - N[0, 1]) / (N[-1, 1] - N[0, 1]); vs = (W[:, 0] - W[0, 0]) / (W[-1, 0] - W[0, 0]); T = cap(N, S_, W, E, us, vs); free = (np.sin(np.pi * us)[None] > .01) & (np.sin(np.pi * vs)[:, None] > .01); r = np.linalg.norm(T[..., 1:2], axis=-1) / .76; T[..., 2] += (1 - np.clip(r, 0, 1) ** 2.6) * np.interp(T[..., 0], [-2.0, -1.86, -1.65, -1.3, -1.0, .8, 1.6, 1.9, 2.05], [0, .003, .016, .042, .055, .05, .035, .016, 0]) * free
    for a_, s, h, rr, dd in dents[:2]: T[..., 2] -= dd * .7 * np.exp(-((T[..., 0] + 1.35 - .3 * s) ** 2 + (T[..., 1] - .25 * s) ** 2) / rr ** 2) * free
    cx = (T[:-1, :-1, 0] + T[1:, 1:, 0]) / 2; cy = np.abs(T[:-1, :-1, 1] + T[1:, 1:, 1]) / 2; top = skin(T, B, ref=inside, keep=~((cx > -.62) & (cx < 1.1) & (cy < .62)), sharp=38); up = over(top); sh = one([body, top], 'shell'); sh.data.shade_smooth(); bm = bmesh.new(); bm.from_mesh(sh.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(sh.data); bm.free(); sh.data.set_sharp_from_angle(angle=rad(40)); o.append(sh)
    # flank and end surfaces for lids, lamps and lines: F(angle round the car, z)
    def F(a, z):
        c, s = np.cos(a), np.sin(a); x = np.sign(c) * L * np.abs(c) ** (2 / p); z1 = zt(x); k = np.clip((z - sill) / (z1 - sill), 0, 1); l = L - np.where(c < 0, dF(k), dR(k)); w = Wd - dW(k); return vec(np.sign(c) * l * np.abs(c) ** (2 / p), np.sign(s) * w * np.abs(s) ** (2 / p), z)
    def Y(s): return lambda x, z: (lambda k: vec(x, s * (Wd - dW(k)) * (1 - np.clip(np.abs(x) / (L - .03), 0, 1) ** p) ** (1 / p), z))(np.clip((z - sill) / (zt(x) - sill), 0, 1))
    front = lambda y: math.pi - math.copysign(math.asin((abs(y) / Wd) ** (p / 2)), y); rear = lambda y: math.copysign(math.asin((abs(y) / Wd) ** (p / 2)), y); fl = lambda x, s: math.copysign(math.acos(math.copysign(abs(x / L) ** (p / 2), x)), s) % TAU
    bc = B if not old else 'plastic:#3b3d40'; o += [patch(F, [(fl(-1.69, 1), .235), (fl(-1.69, -1), .235), (fl(-1.69, -1), .50), (fl(-1.69, 1), .50)], inside, bc, (22, 3), .03, .02), patch(F, [(fl(1.69, -1) - TAU, .245), (fl(1.69, 1), .245), (fl(1.69, 1), .53), (fl(1.69, -1) - TAU, .53)], inside, bc, (22, 3), .03, .02), patch(F, [(fl(-1.72, 1), .40), (fl(-1.72, -1), .40), (fl(-1.72, -1), .445), (fl(-1.72, 1), .445)], inside, K, (22, 1), .042, .02), patch(F, [(fl(1.72, -1) - TAU, .42), (fl(1.72, 1), .42), (fl(1.72, 1), .465), (fl(1.72, -1) - TAU, .465)], inside, K, (22, 1), .042, .02), patch(F, [(front(.42), .26), (front(-.42), .26), (front(-.42), .335), (front(.42), .335)], inside, 'dark', (8, 1), .033, .03)]
    hl = f'glow:#fff0d0:{lit}' if lit else 'gloss:#a4adb0'; tl = f'glow:#ff2a18:{lit * .5}' if lit else 'gloss:#8d100d'
    o += [patch(F, [(front(.36), .565), (front(-.36), .565), (front(-.36), .665), (front(.36), .665)], inside, 'dark', (6, 2), .003, .03)] + [patch(F, [(front(.34), z), (front(-.34), z), (front(-.34), z + .012), (front(.34), z + .012)], inside, 'chrome' if not old else 'satin:#6d7073', (6, 1), .012, .03) for z in (.575, .597, .619, .641)] + [patch(F, [(front(.375), .555), (front(-.375), .555), (front(-.375), .567), (front(.375), .567)], inside, 'chrome', (6, 1), .013, .03), patch(F, [(front(.375), .662), (front(-.375), .662), (front(-.375), .676), (front(.375), .676)], inside, 'chrome', (6, 1), .013, .03)]
    for s in (-1, 1):
        q = lambda l, *z: [(l[0], z[0]), (l[1], z[1]), (l[2], z[2]), (l[3], z[3])]; o += [patch(F, q([front(s * .385), front(s * .72), front(s * .72), front(s * .385)], .55, .55, .675, .672), inside, 'smoked', (6, 2), .004, .04), patch(F, q([front(s * .40), front(s * .705), front(s * .705), front(s * .40)], .563, .563, .665, .662), inside, hl, (6, 2), .010, .08), patch(F, q([front(s * .73), fl(-1.80, s), fl(-1.78, s), front(s * .73)], .553, .56, .68, .675), inside, 'gloss:#dd8425', (6, 2), .009, .06)]
        rr = lambda y: rear(y); e = (fl(1.86, s) if s > 0 else fl(1.86, s) - TAU); o += [patch(F, q([rr(s * .44), e, e, rr(s * .44)], .65, .65, .80, .80), inside, tl, (12, 2), .010, .04), patch(F, q([rr(s * .46), rr(s * .60), rr(s * .60), rr(s * .46)], .665, .665, .715, .715), inside, 'gloss:#d8d8d0', (4, 2), .017, .08), patch(F, q([rr(s * .62), rr(s * .79), rr(s * .79), rr(s * .62)], .735, .735, .785, .785), inside, 'gloss:#c9701f', (8, 2), .017, .06)]
        f = Y(s); li = lambda *q: seam(f, q, inside, sh, .007); o += [li((-.62, .90), (-.66, .7), (-.66, .32), (-.62, .235), (.30, .235)), li((.34, .92), (.34, .27), (.31, .235)), li((.38, .235), (.80, .235), (.92, .33), (.99, .56), (1.08, .72), (1.10, .93)), li((.34, .27), (.38, .235)), li((-.62, .235), (-.655, .30))]
        o += [patch(f, [(-.925, .485), (.915, .485), (.935, .535), (-.945, .535)][::1], inside, K, (8, 1), .012, .02)] + [patch(f, [(x - .085, .765), (x + .085, .765), (x + .085, .80), (x - .085, .80)], inside, K if old else B, (3, 1), .020, .12) for x in (.2, .93)] + [patch(f, [(x - .1, .745), (x + .1, .745), (x + .1, .815), (x - .1, .815)], inside, 'dark', (3, 1), .0015, .1) for x in (.2, .93)]
        if s > 0: o += [patch(f, [(1.40, .74), (1.56, .74), (1.56, .87), (1.40, .87)], inside, B, (2, 2), .003, .05, .3)]
        # mirror
        mc = 'plastic:#2b2c2f' if old else B; o += [blob([(-.60, s * .75, .955), (-.585, s * .82, .965)], [.05, .035], .025, K, 3, 6, (1, 0, 0)), blob([(-.66, s * .905, .985), (-.64, s * .905, .985), (-.575, s * .905, .985)], [.055, .085, .09], [.04, .058, .062], mc, 3.4, 12, (0, 1, 0)), blob([(-.5745, s * .905, .985), (-.572, s * .905, .985)], .08, .053, 'chrome', 3.4, 12, (0, 1, 0))]
        # wheels in dark housings
        for x in (-xw, xw):
            bare = old and s < 0 and x > 0; v = np.linspace(-.02, math.pi + .02, 13); o.append(flipn(skin([[(x + (Ra + .012) * math.cos(t), s * y, zw + (Ra + .012) * math.sin(t)) for t in v] for y in (.795, .52)], 'dark', ref=(x, 0, zw)))); o.append(skin([[(x + (Ra + .012) * math.cos(t) * k, s * .525, zw + (Ra + .012) * math.sin(t) * k) for t in v] for k in (1, .02)], 'dark', ref=(x, 0, zw)))
            o += [place(k, (x, s * .738, zw), (0, 0, s * 90)) for k in [one(roadwheel(cap_=not bare), 'wheel')]]
    o += [cube(3.7, 1.36, .05, (0, 0, .175), 'dark', .02), cube(1.8, 1.60, .02, (0, 0, .185), 'dark', 0), lathe([(.022, 0), (.026, 0), (.026, .16), (0, .16)], 8, (2.16, .45, .215), 'steel', (0, -90, 0))]
    # hood and trunk lines
    tl_ = lambda *q: seam(up, q, (0, 0, 0), None, .008, off=.0045, step=.05); o += [tl_((-1.90, k * .60), (-1.8, k * .635), (-1.2, k * .66), (-.80, k * .665)) for k in (-1, 1)] + [tl_((1.42, k * .665), (1.7, k * .66), (1.93, k * .62)) for k in (-1, 1)] + [seam(F, [(front(y), z) for y, z in ((-.66, .755), (-.62, .705), (-.3, .70), (.3, .70), (.62, .705), (.66, .755))], inside, sh, .007), seam(F, [(rear(y), z) for y, z in ((-.62, .93), (-.42, .86), (.42, .86), (.62, .93))], inside, sh, .007)]
    o += [seam(F, [(rear(y), z) for y, z in ((-.40, .86), (-.42, .62), (-.38, .565), (.38, .565), (.42, .62), (.40, .86))], inside, sh, .007)]
    # cabin: columns run round, G(column, height share)
    base = [(-.86, 0), (-.845, .28), (-.80, .52), (-.755, .675), (-.70, .725), (-.62, .74), (-.2, .748), (.31, .75), (.385, .75), (.75, .745), (1.06, .732), (1.25, .712), (1.37, .66), (1.42, .5), (1.445, .27), (1.455, 0)]; roof = [(-.14, 0), (-.132, .24), (-.115, .42), (-.09, .525), (-.05, .565), (.0, .58), (.14, .59), (.31, .594), (.385, .594), (.62, .588), (.84, .578), (.93, .56), (.985, .52), (1.01, .41), (1.02, .22), (1.025, 0)]
    nb = len(base); ba = np.array([(x, -y) for x, y in base] + [(x, y) for x, y in base[-2:0:-1]]); ro = np.array([(x, -y) for x, y in roof] + [(x, y) for x, y in roof[-2:0:-1]]); ncol = len(ba); ct = (.35, 0, .9)
    def G(c, v, d=0.):
        c = np.asarray(c, float) % ncol; i = np.floor(c).astype(int) % ncol; j = (i + 1) % ncol; t = (c - np.floor(c))[..., None]; P, Q = ba[i] * (1 - t) + ba[j] * t, ro[i] * (1 - t) + ro[j] * t; v = np.asarray(v, float)[..., None]; w = np.clip(v, 0, 1); q = P * (1 - w) + Q * w; n = (P - A(.3, 0)) / np.linalg.norm(P - A(.3, 0), axis=-1, keepdims=True); q = q + n * (.028 * np.sin(w * math.pi) - d); z = .885 + .485 * v; return np.concatenate([q, z], -1)
    rows = [0, .12, .4, .68, .89, .98]; gr = grid(G, np.arange(ncol), rows); rail = gr[-1]; mid = A(.42, 0, 0); r1 = rail * A(.965, .955, 1) + A(.015, 0, .020); r2 = rail * A(.90, .86, 1) + A(.04, 0, .034)
    win = np.zeros((len(rows) - 1, ncol), bool); wc = {0, 1, 2, 5, 6, 8, 9, 13, 14}; wc |= {ncol - 1 - k for k in wc}
    for k in wc: win[1:4, k] = True
    half = lambda R: (np.concatenate([R[-4:], R[:5]]), R[4:12], R[11:20][::-1], R[19:len(R) - 3][::-1]) # front, near side, rear, far side
    def lid(R, m_, up_, flip=False): f, w, b, e = half(R); u = (f[:, 1] - f[0, 1]) / (f[-1, 1] - f[0, 1]); P = cap(f, b, e, w, u, (w[:, 0] - w[0, 0]) / (w[-1, 0] - w[0, 0])); k = 1 - np.clip(np.abs(P[..., 1]) / .5, 0, 1) ** 2; s = np.sin(np.pi * (P[..., 0] - P[..., 0].min()) / np.ptp(P[..., 0])); P[..., 2] += up_ * k * np.clip(s * 1.6, 0, 1); q = skin(P, m_, ref=(.4, 0, 0)); return flipn(q) if flip else q
    c1 = skin(np.concatenate([gr, [r1, r2]]), B, True, ref=ct, keep=np.concatenate([~win, np.ones((2, ncol), bool)])); cb = one([c1, lid(r2, B, .018)], 'cabin'); bm = bmesh.new(); bm.from_mesh(cb.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(cb.data); bm.free(); cb.data.shade_smooth(); cb.data.set_sharp_from_angle(angle=rad(50)); o.append(cb)
    lin_ = grid(lambda c, v: G(c, 0 * v, .03) * A(1, 1, 0) + vec(0 * v, 0 * v, .6 + v), np.arange(ncol), [0, .285]); o.append(flipn(skin(lin_, 'matte:#4b4740', True, ref=ct)))
    inn = grid(lambda c, v: G(c, v, .03), np.arange(ncol), rows); o += [flipn(skin(inn, 'matte:#3a3836', True, ref=ct, keep=~win)), lid(inn[-1] - A(0, 0, .0), 'matte:#57534c', .02, True)]
    for a_, b_ in ((0, 3), (5, 7), (8, 10), (13, 15)): # black rubber round the panes
        for sg in ((a_, b_), ((ncol - b_) % ncol, (ncol - a_) % ncol or ncol)):
            if a_ in (0, 13): sg = (-3, 3) if a_ == 0 else (13, 17); 
            lp = [(c, v) for c, v in [*[(x, .12) for x in np.arange(sg[0], sg[1] + .1)], *[(sg[1], v) for v in (.4, .68, .89)], *[(x, .89) for x in np.arange(sg[1] - 1, sg[0] - .1, -1)], *[(sg[0], v) for v in (.68, .4, .12)]]]; o.append(seam(G, lp, ct, cb, .022, 'dark', .002, 1)); lp = np.array(lp); o.append(flipn(skin([G(lp[:, 0], lp[:, 1]), G(lp[:, 0], lp[:, 1], .032)], 'matte:#1b1b1c', ref=G(lp[:, 0], lp[:, 1], .016).mean(0)))) 
            if a_ in (0, 13): break
    # seats, dash, wheel
    st = 'matte:#4a463f' if old else 'matte:#3b3d42'; o += [cube(2.2, 1.36, .02, (.3, 0, .62), 'matte:#1d1d1e', 0), blob([(-.52, -.66, .86), (-.52, .66, .86)], [.17, .17], [.075, .075], 'matte:#242528', 3, 8, (1, 0, 0)), place(skin([[(.16 * math.cos(t) * k, .16 * math.sin(t) * k, z) for t in np.arange(12) * TAU / 12] for k, z in ((1.06, 0), (1, .012), (.94, 0), (1, -.012), (1.06, 0))], 'dark', True), (-.27, -.34, .93), (0, -65, 0))]
    for y in (-.34, .34): o += [blob([(.0, y, .70), (.42, y, .66)], [.24, .24], [.08, .07], st, 3.4, 8, (0, 1, 0)), blob([(.36, y, .68), (.44, y, .92), (.50, y, 1.13)], [.24, .23, .17], [.07, .06, .045], st, 3.4, 8, (0, 1, 0), (1, 0, 0)), blob([(.49, y, 1.15), (.515, y, 1.27)], [.12, .11], [.045, .04], st, 3, 8, (0, 1, 0), (1, 0, 0))]
    o += [blob([(.94, -.62, .70), (.94, .62, .70)], [.22, .22], [.1, .1], st, 3.4, 8), blob([(1.08, 0, .74), (1.16, 0, 1.04)], [.62, .58], [.08, .06], st, 4, 8, (0, 1, 0), (1, 0, 0))]
    for y0, y1_ in ((-.52, .02), (.02, .50)): o += [pipe([(-.875, y0, .965), (-.80, y0 + .06, .985), (-.79, y1_, .99)], .007, 4, 'dark')]
    r = [one(o, 'car', dirty(.8 if old else .5, .62, seed=seed, spots=.3 if old else .03), mode='vert')]
    gl = skin(np.concatenate([gr]) + 0, 'glass', True, ref=ct, keep=win); gl.name = 'panes'; r.append(gl)
    r += [plane(.36, .16, (-L - .046, 0, .335), printed(), -90, art('plate', .36, .16, 420, text=plate)), plane(.36, .16, (L + .014, 0, .60), printed(), 90, art('plate', .36, .16, 420, text=plate))]; r.append(one([cube(.012, .38, .175, (-L - .038, 0, .328), 'dark', .003), cube(.016, .40, .185, (L + .004, 0, .588), 'dark', .003)], 'plateholder')); return r

def truck(color='#dfe3e2', plate='發-5168', seed=1, m='painted', load=False):
    """small cab-over pickup with a drop-side bed, along x, nose to -x. load: a tarp-covered load"""
    B = f'{m}:{color}'; K = 'plastic:#26272a'; o = []; xc, L, Wd, p, xw, Ra, zw, sill = -1.53, .70, .80, 5.0, -1.44, .345, .29, .33; ref = (xc, 0, 1.0); fz = 1.70
    zs = np.array([0, .10, .3, .5, .56, .8, .97, 1.0]); up = np.array([1.045, 1.09, 1.3, 1.5, 1.60, 1.68]); inset = ease([.33, .42, .6, .75, .95, 1.0, 1.05, 1.4, 1.68], [.03, .006, 0, .004, .012, .02, .03, .055, .10]); lean = lambda x, z: np.clip((z - 1.0) / .68, 0, 1) ** 1.1 * .26 * np.clip((-.85 - x) / 1.38, 0, 1) ** 1.5 + np.clip((.62 - z) / .3, 0, 1) * .03 * (x < -2)
    nose = [0, .35, .66, .845]; back = [.80, .62, .3, 0]; cols = [('n', q) for q in nose] + [('s', x) for x in [-2.085, -2.01, *[xw - Ra - .012], *[xw - Ra * math.cos(t) for t in np.linspace(0, math.pi, 9)], xw + Ra + .012, -1.0, -.955]] + [('b', q) for q in back]
    def pt(kind, q, z):
        i = float(inset(z)); l, w = L - i * .5, Wd - i
        if kind == 's': return A(q + float(lean(q, z)), w * (1 - min(1, abs((q - xc) / l)) ** p) ** (1 / p), z)
        x = xc + (-1 if kind == 'n' else 1) * l * (1 - q ** p) ** (1 / p); return A(x + float(lean(x, z)), w * q, z)
    def column(kind, q):
        d = abs(q - xw) if kind == 's' else 9; ina = d <= Ra + 1e-6; z0 = zw + math.sqrt(max(0, Ra * Ra - d * d)) if ina else sill; r = [pt(kind, q, z0 + (1.0 - z0) * v) + A(0, .012 * (1 - v / .15) if ina and v < .15 else 0, 0) for v in zs] + [pt(kind, q, z) for z in up]; e = r[0] - A(0, .07 if kind == 's' else 0, 0) + A(.05 if kind == 'n' else 0, 0, 0); return [e] + r
    half = np.array([column(*c) for c in cols]); mir = A(1, -1, 1); loop = np.concatenate([half * mir, half[::-1][1:-1]]).transpose(1, 0, 2); nc = loop.shape[1]; H = len(cols); win = np.zeros((loop.shape[0] - 1, nc), bool); far = lambda k: (nc - 1 - k) % nc
    w0 = len(zs) + 1; wc = [0, 1, 2] + list(range(5, H - 6)) + [H - 3, H - 2]
    for k in wc: win[w0:w0 + 3, k] = win[w0:w0 + 3, far(k)] = True
    r1 = loop[-1] * A(1, .955, 1) + A(0, 0, .035); r2 = loop[-1] * A(1, .87, 1) + A(0, 0, .055); 
    for q in (r1, r2): q[:, 0] = xc + .06 + (q[:, 0] - xc - .06) * (.95 if q is r1 else .86)
    wall = skin(np.concatenate([loop, [r1, r2]]), B, True, ref=ref, keep=np.concatenate([~win, np.ones((2, nc), bool)])); n = len(nose)
    f = np.concatenate([r2[-n + 1:], r2[:n]])[::-1]; f = f[np.argsort(f[:, 1])]; b_ = r2[H - 4:H + 3]; b_ = b_[np.argsort(b_[:, 1])]; w_ = r2[n - 1:H - 3]; e_ = w_ * mir; roof = cap(f, b_, w_, e_, (f[:, 1] - f[0, 1]) / np.ptp(f[:, 1]), (w_[:, 0] - w_[0, 0]) / np.ptp(w_[:, 0])); roof[..., 2] += .025 * (1 - np.clip(np.abs(roof[..., 1]) / .7, 0, 1) ** 2) * np.clip(1.6 * np.sin(np.pi * (roof[..., 0] - roof[..., 0].min()) / np.ptp(roof[..., 0])), 0, 1) * (np.arange(7) % 6 > 0)
    cb = one([wall, skin(roof, B, ref=(xc, 0, 0))], 'cab'); bm = bmesh.new(); bm.from_mesh(cb.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(cb.data); bm.free(); cb.data.shade_smooth(); cb.data.set_sharp_from_angle(angle=rad(40)); o.append(cb)
    mid = A(xc, 0, 0); inn = mid + (loop - mid) * A(.955, .95, 1); inn[1, :, 2] = .62; o += [flipn(skin(inn[[1, *range(w0, len(inn))]], 'matte:#4a4d4c', True, ref=ref, keep=np.concatenate([~win[:1], ~win[w0:]]))), flipn(skin(roof * A(1, .97, 1) - A(0, 0, .05), 'matte:#6b6a64', ref=(xc, 0, 0))), cube(1.24, 1.42, .02, (xc, 0, .62), 'matte:#1d1d1e', 0)]
    # frames round the panes
    def G(c, v): c = np.asarray(c, float) % nc; i = np.floor(c).astype(int) % nc; j = (i + 1) % nc; t = (c - np.floor(c))[..., None]; v = np.asarray(v, float); k = np.clip(np.floor(v).astype(int), 0, len(loop) - 2); u = (v - k)[..., None]; return (loop[k, i] * (1 - t) + loop[k, j] * t) * (1 - u) + (loop[k + 1, i] * (1 - t) + loop[k + 1, j] * t) * u
    a0, a1 = 5, H - 6
    for c0, c1 in ((-3, 3), (a0, a1), (nc - a1, nc - a0), (H - 3, H + 1)):
        lp = [(x, w0) for x in np.arange(c0, c1 + .1)] + [(c1, v) for v in (w0 + 1, w0 + 2)] + [(x, w0 + 3) for x in np.arange(c1, c0 - .1, -1)] + [(c0, v) for v in (w0 + 2, w0 + 1, w0)]; o.append(seam(G, lp, ref, cb, .028, 'dark', .003, 1)); q = np.array(lp); a = G(q[:, 0], q[:, 1]); o.append(flipn(skin([a, mid + (a - mid) * A(.955, .95, 1)], 'matte:#1b1b1c', ref=a.mean(0))))
    def F(a, z):
        c, s = np.cos(a), np.sin(a); i = inset(z); x = xc + np.sign(c) * (L - i * .5) * np.abs(c) ** (2 / p); return vec(x + lean(x, z), np.sign(s) * (Wd - i) * np.abs(s) ** (2 / p), z)
    fr = lambda y: math.pi - math.copysign(math.asin((abs(y) / Wd) ** (p / 2)), y); fl = lambda x, s: math.copysign(math.acos(math.copysign(abs((x - xc) / L) ** (p / 2), x - xc)), s) % TAU; band = lambda y, z0, z1, *k, **kw: patch(F, [(fr(y), z0), (fr(-y), z0), (fr(-y), z1), (fr(y), z1)], ref, *k, **kw)
    o += [band(.785, .335, .50, 'plastic:#3a3c3f', (12, 2), .035, .03), band(.40, .37, .42, 'dark', (6, 1), .037, .04), band(.42, .72, .80, 'dark', (8, 1), .004, .03), band(.40, .735, .75, B, (8, 1), .010, .02), band(.40, .77, .785, B, (8, 1), .010, .02)]
    for s in (-1, 1):
        o += [patch(F, [(fr(s * .45), .60), (fr(s * .73), .60), (fr(s * .73), .79), (fr(s * .45), .79)], ref, K, (4, 2), .006, .05), patch(F, [(fr(s * .475), .62), (fr(s * .70), .62), (fr(s * .70), .77), (fr(s * .475), .77)], ref, 'gloss:#a4adb0', (4, 2), .013, .1, .5), patch(F, [(fr(s * .745), .62), (fl(-2.09, s), .62), (fl(-2.09, s), .78), (fr(s * .745), .78)], ref, 'gloss:#dd8425', (4, 2), .008, .08)]
        Y = lambda x, z: vec(x + lean(np.asarray(x, float), z), s * (Wd - inset(z)) * (1 - np.clip(np.abs((np.asarray(x, float) - xc) / L), 0, .999) ** p) ** (1 / p), z); o += [seam(Y, q, ref, cb, .008) for q in ([(-2.06, 1.0), (-2.06, .72), (-1.95, .66), (-1.84, .56)], [(-.965, 1.6), (-.965, .36)], [(-1.06, .36), (-.965, .36)])] + [patch(Y, [(-1.16, .84), (-1.03, .84), (-1.03, .875), (-1.16, .875)], ref, K, (3, 1), .018, .12), patch(Y, [(-2.0, .905), (-1.0, .905), (-1.0, .93), (-2.0, .93)], ref, K, (8, 1), .008, .02)]
        o += [pipe([(-2.05, s * .75, 1.02), (-2.10, s * .90, 1.06), (-2.08, s * .92, 1.42), (-1.95, s * .72, 1.5)], .010, 5, 'dark', round_=.05), blob([(-2.13, s * .925, 1.25), (-2.10, s * .925, 1.25), (-2.055, s * .925, 1.25)], [.06, .085, .088], [.10, .135, .14], K, 4, 12, (0, 1, 0)), blob([(-2.054, s * .925, 1.25), (-2.051, s * .925, 1.25)], .078, .13, 'chrome', 4, 12, (0, 1, 0))]
        v = np.linspace(-.02, math.pi + .02, 9); o += [flipn(skin([[(xw + (Ra + .012) * math.cos(t), s * y, zw + (Ra + .012) * math.sin(t)) for t in v] for y in (.76, .48)], 'dark', ref=(xw, 0, zw))), skin([[(xw + (Ra + .012) * math.cos(t) * k, s * .485, zw + (Ra + .012) * math.sin(t) * k) for t in v] for k in (1, .02)], 'dark', ref=(xw, 0, zw))]
        o += [place(one(roadwheel(.29, .16, .165, False, 20), 'wheel'), (x, s * .69, zw), (0, 0, s * 90)) for x in (xw, 1.18)]
        o += [blob([(-1.55, s * .36, .72), (-1.12, s * .36, .72)], [.27, .27], [.10, .09], 'matte:#2c2d30', 4, 8, (0, 1, 0)), blob([(-1.13, s * .36, .78), (-.98, s * .36, 1.32)], [.25, .20], [.05, .04], 'matte:#2c2d30', 4, 8, (0, 1, 0), (1, 0, 0))]
    o += [blob([(-1.98, -.70, .92), (-1.98, .70, .92)], [.13, .13], [.10, .10], 'matte:#26272a', 3, 8), place(skin([[(.18 * math.cos(t) * k, .18 * math.sin(t) * k, z) for t in np.arange(12) * TAU / 12] for k, z in ((1.06, 0), (1, .012), (.94, 0), (1, -.012), (1.06, 0))], 'dark', True), (-1.74, -.34, 1.04), (0, -35, 0))] + [pipe([(-2.19 + .03, y, 1.055), (-2.15, y + .06, 1.075), (-2.13, y + .5, 1.09)], .007, 4, 'dark') for y in (-.55, -.02)]
    # chassis
    o += [cube(3.0, .07, .13, (.70, s * .36, .44), 'dark', 0) for s in (-1, 1)] + [cube(.07, .75, .09, (x, 0, .46), 'dark', 0) for x in (-.6, .3, 1.7, 2.12)] + [cyl(.045, 1.2, 10, (1.18, .6, .29), 'dark', rot=(90, 0, 0)), ball((1.18, 0, .29), (.13, .12, .13), 'dark', 8, 5), cube(.5, .26, .24, (.05, .50, .34), 'satin:#4c4f52', .03, 2), cube(.34, .2, .2, (.1, -.5, .40), 'plastic:#232427', .015), pipe([(-.6, .2, .4), (.6, .22, .38), (.9, .3, .36), (2.0, .3, .36)], .025, 7, 'rust:#a08878')] + [skin([[(x, s * y, z) for x, z in ((.80, .50), (.98, .36), (1.18, .32), (1.38, .36), (1.56, .50))] for y in (.42, .48)], 'dark', ref=(1.18, 0, .9), thick=.02) for s in (-1, 1)]
    o += [cube(w, 1.5, .02, (x, 0, .35), 'dark', 0) for x, w in ((-2.0, .36), (-1.03, .10))]
    # bed: boards, posts, three sides with ribs and latches
    x0, x1, h, z0 = -.78, 2.24, .34, .64; o += [cube(x1 - x0, 1.60, .05, ((x0 + x1) / 2, 0, z0 - .05), B, .008), cube(x1 - x0 - .06, 1.52, .012, ((x0 + x1) / 2, 0, z0), 'wood:#8a7a66', .002)] + [cube(.06, 1.5, .06, (x, 0, z0 - .11), 'dark', 0) for x in (-.5, .3, 1.0, 1.7)]
    prof = [(0, 0), (.03, 0), (.03, .05), (.018, .065), (.018, .13), (.03, .145), (.03, .20), (.018, .215), (.018, .28), (.034, .295), (.034, h), (0, h)]
    def board(l): return skin([[(x, -y, z) for y, z in prof] for x in (-l / 2, l / 2)], B, ref=(0, -.015, h / 2), sharp=25, caps='ab', ring=True)
    for s in (-1, 1): e = board(x1 - x0 - .10); o += [place(e, ((x0 + x1) / 2 + .0, s * .79, z0), 0 if s < 0 else 180)] + [cube(.05, .06, h + .06, (x, s * .80, z0 - .04), B, 0) for x in (x0 + .02, x1 - .02)] + [cube(.03, .02, .10, (x, s * .828, z0 + h - .13), 'steel', 0) for x in (x0 + .10, x1 - .10)] + [cube(.07, .03, .05, (x, s * .81, z0 - .035), 'dark', 0) for x in (-.4, .73, 1.85)] + [pipe([(x, s * .83, .56), (x, s * .83, .535), (x + .06, s * .83, .535), (x + .06, s * .83, .56)], .006, 4, 'steel') for x in (-.1, 1.5)] + [skin([[(1.18 + .37 * math.cos(t), s * y, .29 + .34 * math.sin(t) * 1) for t in np.linspace(.35, math.pi - .35, 7)] for y in (.60, .78)], K, ref=(1.18, 0, 0), thick=.006), cube(.012, .20, .26, (1.60, s * .69, .20), 'rubber', 0)]
    e = board(1.50); o.append(place(e, (x1 - .01, 0, z0), 90)); o += [cube(.05, 1.56, .06, (x0 + .02, 0, z0 + h + .30), B, .008), cube(.03, 1.52, h, (x0 + .015, 0, z0), B, .006)] + [cube(.04, .04, .36, (x0 + .02, y, z0 + h - .02), B, 0) for y in (-.74, -.25, .25, .74)]
    o += [cube(.04, 1.3, .10, (2.16, 0, .40), 'dark', 0)] + [q for s in (-1, 1) for q in (cube(.05, .26, .10, (2.19, s * .62, .46), 'dark', 0), cube(.012, .11, .08, (2.217, s * .555, .47), 'gloss:#9c130f', 0), cube(.012, .06, .08, (2.217, s * .645, .47), 'gloss:#d9771f', 0), cube(.012, .05, .08, (2.217, s * .705, .47), 'gloss:#d8d8d0', 0))]
    r = [one(o, 'truck', dirty(.6, .8, seed=seed, spots=.12), mode='vert')]; gl = skin(loop, 'glass', True, ref=ref, keep=win); gl.name = 'panes'; r.append(gl)
    r += [plane(.34, .15, (-2.272, 0, .43), printed(), -90, art('plate', .34, .15, 420, text=plate)), plane(.34, .15, (2.215, 0, .435), printed(), 90, art('plate', .34, .15, 420, text=plate)), one([cube(.012, .36, .165, (-2.264, 0, .423), 'dark', .003), cube(.03, .36, .165, (2.198, 0, .427), 'dark', .003)], 'plateholder')]
    if load:
        g = rnd(seed); f = g.random(6) * 6; T = lambda x, y: vec(x, y, z0 + h + .02 + (.34 + .07 * np.sin(x * 2.3 + f[0]) + .05 * np.sin(x * 5 + y * 4 + f[1])) * np.clip(1 - np.abs(y / .80) ** 5, 0, 1) * np.clip(1 - np.abs((x - .73) / 1.5) ** 8, 0, 1) + .012 * np.sin(x * 19 + y * 11 + f[2])); r.append(tag(skin(grid(T, np.linspace(-.77, 2.23, 26), np.linspace(-.82, .82, 13)), 'tarp:#3f6f9a', ref=(.7, 0, 0), sharp=70), mode='vert')); r.append(one([pipe([T(x, y) + A(0, 0, .012) for y in np.linspace(-.82, .82, 9)], .007, 4, 'rubber:#c9b27a', caps=False) for x in (-.2, .6, 1.4)], 'rope'))
    return r


# ---------- tyres, cans, cartons
def tyre(r=.29, w=.13, seed=1):
    """loose tyre lying flat"""
    return [place(one(rubber(r, w, r * .64, 30, True), 'tyre', mode='vert'), (0, 0, w / 2), (0, 90, rnd(seed).uniform(0, 360)))]
def tyre_stack(n=4, seed=1, r=.29, w=.13):
    """n loose tyres, each one object"""
    g = rnd(seed); t = tyre(r, w, seed); z = 0; o = []
    for i in range(n): k = g.uniform(.94, 1.03); o += move(dup(t) if i else t, (g.normal(0, .012), g.normal(0, .012), z), g.uniform(0, 360), k); z += w * k * .985
    return o
def wheel(kind='scooter', color='satin:#8d9196'):
    """standing wheel, face to -y; kind: scooter, cover (car with plastic cover), steel (bare car wheel)"""
    o, r = (castwheel(.23, .115, .15, color, 5, -1), .232) if kind == 'scooter' else (roadwheel(cap_=kind == 'cover'), .305)
    if kind != 'scooter': o += [flipn(ringx([(.173, .037), (.115, .046), (.03, .06), (0, .06)], 16, 'satin:#4a4c4f', ref=(-1, 0, 0)))]
    return [tag(place(one(o, 'wheel'), (0, 0, r), -90), mode='vert')]
def wrap(r, h, z, pic, arc=120, at=(0, 0), n=7, m=None, turn=0):
    """picture round a can, middle to -y"""
    a = np.linspace(-arc / 2, arc / 2, n) + turn; r = r / math.cos(rad(arc / (n - 1) / 2)) + .0006; P = [[(r * math.sin(rad(t)) + at[0], -r * math.cos(rad(t)) + at[1], z + k * h) for t in a] for k in (0, 1)]; o = skin(P, m or printed(), ref=(*at, z + h / 2)); d = o.data; l = d.uv_layers['uv'].data; co = [v.co for v in d.vertices]
    for q in d.loops: v = co[q.vertex_index]; l[q.index].uv = ((math.degrees(math.atan2(v.x - at[0], -(v.y - at[1]))) - turn + arc / 2) / arc, (v.z - z) / h)
    d['art'] = pic; return o
def pictures(L):
    """joins faces that show the same picture"""
    D = {}; [D.setdefault(o.data['art'], []).append(o) for o in everything(L)]; r = []
    for k, v in D.items(): o = join(v, 'label'); o.data['art'] = k; r.append(o)
    return r
BRAND = {'機油': ('#f0e6c8', '#8f1f1a', '#c23a2c'), '煞車油': ('#e6ebee', '#1d3f7a', '#2c5aa0'), '齒輪油': ('#e9e4d2', '#24231f', '#e2a92f'), '火星塞': ('#f2efe6', '#b8322a', '#22211e'), '墊片': ('#d9c9a4', '#3a2a1a', '#7a5836'), '空氣濾芯': ('#eef0ea', '#1f5c45', '#2f7d5c'), '皮帶': ('#ece3c4', '#1c1d1f', '#c9762a'), '煞車皮': ('#e8e2d6', '#7a1f1c', '#22211e'), '清潔劑': ('#e3eef0', '#17505e', '#2f8f9a'), '燈泡': ('#f3e6b0', '#24231f', '#d8a72c'), '軸承': ('#dfe4e6', '#22303c', '#5b7486')}
def labelpic(text, w, h, seed=1):
    b, f, c = BRAND.get(text, ('#e9e4d2', '#24231f', '#b8322a')); return art('label', w, h, 700 if w < .2 else 420, text=text, bg=b, fg=f, band=c, seed=seed % 3)
def oil_can(label='機油', color='#c8452f', big=False, seed=1, m='plastic'):
    """plastic oil bottle, 1 litre, or 4 litres with a grip (big): [body, label]"""
    w, d, h = (.19, .11, .27) if big else (.105, .062, .20); g = rnd(seed); c = f'{m}:{color}'; z = np.array([0, .02, .74, .84, .92]) * h; k = np.array([.92, 1, 1, .82, .34]); x = np.array([0, 0, 0, .02, .16]) * w; o = [blob(vec(x, 0, z), k * w / 2, np.minimum(k * 1.1, 1) * d / 2, c, 4.5, 12, W=(0, 1, 0)), cyl(w * .13 if not big else w * .1, h * .10, 8, (x[-1], 0, h * .91), 'plastic:#1d1e20' if g.random() < .5 else 'plastic:#e2b23a', .002)]
    if big: o.append(pipe([(-w * .1, 0, h * .85), (-w * .30, 0, h * .93), (-w * .44, 0, h * .84), (-w * .45, 0, h * .66)], .012, 6, c, round_=.03))
    p = plane(w * .78, h * .46, (0, -d / 2 - .0012, h * .16), printed(), art=labelpic(label, w * .78, h * .46, seed)); return [one(o, 'oil_can'), p]
def bottle(color='#3f6d6a', kind='spray', label='清潔劑', seed=1):
    """kind: spray (can with cap), jar (screws in a glass), tin (paint tin)"""
    if kind == 'spray': o = [lathe([(0, 0), (.030, 0), (.0325, .003), (.0325, .15), (.028, .162), (.016, .168)], 14, m=f'satin:{color}'), cyl(.022, .042, 12, (0, 0, .164), 'plastic:#1d1e20' if seed % 2 else 'plastic:#c23a2c', .004)]; return [one(o, 'spray'), wrap(.0332, .095, .03, labelpic(label, .10, .095, seed), 170)]
    if kind == 'jar': return [one([lathe([(0, 0), (.036, 0), (.04, .006), (.04, .06), (.032, .078), (.032, .086)], 12, m='rust:#a08a78'), cyl(.036, .018, 12, (0, 0, .084), 'painted:#c9a23a', .003)], 'jar')]
    return [one([lathe([(0, 0), (.078, 0), (.082, .004), (.080, .008), (.080, .165), (.084, .172), (.078, .176), (.074, .168), (0, .166)], 18, m='zinc'), pipe([(-.082, 0, .13), (-.09, -.02, .08), (-.05, -.075, .05), (.05, -.075, .05), (.09, -.02, .08), (.082, 0, .13)], .002, 3, 'steel', caps=False)], 'tin'), wrap(.0812, .12, .025, labelpic(label, .2, .12, seed), 140, n=8)]
def carton(w=.18, d=.14, h=.12, label='火星塞', color=None, seed=1):
    """parts box with a printed front; color: painted card instead of brown"""
    g = rnd(seed); c = f'matte:{color}' if color else 'cardboard'; o = [cube(w, d, h, m=c, bevel=.002), cube(w * .99, .03, .0012, (0, 0, h), 'satin:#c7ab7a', 0)]; return [one(o, 'carton'), plane(w * .8, h * .62, (0, -d / 2 - .0012, h * .2), printed(), art=labelpic(label, round(w * .8, 2), round(h * .62, 2), seed))]
def oil_drum(color='#2f5f8a', label='機油', seed=1):
    """200 litre drum with rolled ribs and bungs"""
    r = .288; pr = [(0, .012), (r - .022, .012), (r - .02, 0), (r, .002), (r + .004, .014), (r, .026), (r - .003, .29), (r + .009, .30), (r + .009, .315), (r - .003, .325), (r - .003, .56), (r + .009, .57), (r + .009, .585), (r - .003, .595), (r, .855), (r + .004, .867), (r, .88), (r - .012, .88), (r - .016, .866), (0, .866)]; o = [lathe(pr, 28, m=f'painted:{color}'), cyl(.034, .014, 8, (.17, -.08, .866), 'zinc', .004), cyl(.02, .012, 8, (-.18, .06, .866), 'zinc', .003)]
    r_ = [one(o, 'oil_drum', dirty(.65, .5, (.40, .28, .19), seed, .15), mode='vert')]; label and r_.append(wrap(r, .20, .345, labelpic(label, .42, .20, seed), 84, n=9)); return move(r_, rot=rnd(seed).uniform(-25, 25))
def jerrycan(color='#4f6236', seed=1):
    """20 litre steel can with pressed cross and three grips"""
    W, D, Hh = .345, .165, .43; t = np.arange(20) * TAU / 20; c = f'painted:{color}'; ys = np.array([-1, -.82, -.5, .5, .82, 1]) * D / 2; k = [.93, 1, 1, 1, 1, .93]; o = [skin([[(W / 2 * f * a, y, Hh / 2 + .0 + (Hh / 2) * f * b) for a, b in zip(*oval(t, 5))] for y, f in zip(ys, k)], c, True, caps='ab', sharp=50)]
    for s in (-1, 1): o += [blob([(-.12, s * D / 2, .09), (.12, s * D / 2, .33)], [.016, .016], .006, c, 2.4, 6, (.7, 0, -.7), (0, 1, 0)), blob([(.12, s * D / 2, .09), (-.12, s * D / 2, .33)], [.016, .016], .006, c, 2.4, 6, (.7, 0, .7), (0, 1, 0))]
    o += [pipe([(-.10, y, Hh - .01), (-.095, y, Hh + .035), (.06, y, Hh + .035), (.065, y, Hh - .01)], .0085, 6, c, round_=.03) for y in (-.045, 0, .045)] + [cyl(.028, .04, 10, (.125, 0, Hh - .015), c, .004, rot=(0, 18, 0)), cube(.05, .06, .014, (.14, 0, Hh + .022), 'steel', .004, rot=(0, 18, 0))]; return [one(o, 'jerrycan', dirty(.45, .3, seed=seed, spots=.12), mode='vert')]
def battery(color='#22262b', label='電池'):
    """motorcycle battery"""
    o = [cube(.15, .087, .105, m='plastic:#e4e4de', bevel=.004), cube(.152, .089, .03, (0, 0, .100), f'plastic:{color}', .004)] + [cube(.016, .014, .012, (s * .055, -.028, .129), 'brass', .002) for s in (-1, 1)] + [cyl(.007, .004, 8, (x, .02, .130), 'plastic:#b8322a', .001) for x in np.linspace(-.05, .05, 6)]; return [one(o, 'battery'), plane(.11, .055, (0, -.0450, .02), printed(), art=labelpic(label, .11, .055))]
def funnel(color='#c23a2c', r=.09):
    o = [lathe([(.010, 0), (.013, .07), (r * .95, .15), (r, .152), (r, .175), (r + .004, .178)], 18, m=f'plastic:{color}')]; i = skin([[(k * math.cos(t), k * math.sin(t), z) for t in np.arange(18) * TAU / 18] for k, z in ((.008, .002), (.011, .07), (r * .93, .152), (r - .002, .176), (r + .004, .178))], f'plastic:{color}', True, ref=(0, 0, .2)); return [one([*o, flipn(i) if i.data.polygons[0].normal.dot(i.data.polygons[0].center * Vector((1, 1, 0))) > 0 else i], 'funnel')]
def rag(color='#8a4038', size_=.26, seed=1, hang=0, deep=.09):
    """crumpled cloth lying flat; hang: thrown over a rail whose top front edge is the origin and which is `deep` thick, in front it hangs down by that length"""
    f = rnd(seed).random(8) * 6; n = 12
    if hang:
        r = .011; back = hang * .72; way = np.r_[np.linspace(-hang, 0, 7), np.linspace(0, deep, 4)[1:], deep + np.linspace(0, back, 6)[1:]]; u = np.linspace(-1, 1, 17); P, C = [], []
        for s in way:
            t = (-s / hang if s < 0 else max(0, s - deep) / back); g = .55 * np.sin(u * 8.5 + f[0] + 1.6 * (s > 0)) + .45 * np.sin(u * 14 + f[1] + t * 2); X = u * size_ / 2 * (.74 + .24 * t ** .7) + .02 * t * math.sin(f[2]); o = r + .013 * t ** .6 * (1 + g); up = r + .006 * (1 + g); y, z = (-o, np.zeros(17)) if s <= 0 else ((np.full(17, s), up) if s < deep else (deep + o, np.zeros(17)))
            z = z + (.4 * up if s in (0, deep) else 0) - (t * (hang if s < 0 else back)) * (1 + .13 * np.sin(u * 2.3 + f[3]) + .06 * np.sin(u * 6 + f[4])); P.append(np.stack([X, y * np.ones(17), z], 1)); C.append((1 - (.36 - .3 * g) * (.35 + .65 * t)) * (1 - .5 * np.exp(-((u - .3 * math.sin(f[5])) / .3) ** 2 - ((t - .62) / .22) ** 2)))
        o = skin(np.array(P), f'matte:{color}', ref=(0, deep / 2, -.03), sharp=75); C = np.array(C).reshape(-1); (len(o.data.vertices) == len(C)) and shade(o, lambda p: C); return [one(o, 'rag')]
    def S(u, v): e = .5 + .5 * np.cos(np.pi * np.maximum(np.abs(u), np.abs(v))); x, y = u * size_ / 2 * (1 + .1 * np.sin(v * 4 + f[0])), v * size_ / 2 * (1 + .12 * np.sin(u * 4 + f[1])); z = .006 + (.020 + .018 * np.sin(u * 5 + f[2]) * np.sin(v * 6 + f[3]) + .014 * np.sin(u * 11 + v * 7 + f[4])) * (.35 + .65 * e); return vec(x, y, z)
    return [one(skin(grid(S, np.linspace(-1, 1, n), np.linspace(-1, 1, n)), f'matte:{color}', ref=(0, .3, -.5), sharp=70), 'rag')]

# ---------- hand tools: flat, facing -y, hanging down from the origin
def slab(poly, t=.006, m='chrome', at=(0, 0, 0), rot=(0, 0, 0)): """thin plate from an outline of (x, z) points""" ; return place(extrude(poly, t, (0, 0, 0), m), at, rot)
def disc(r, r0, z, t=.007, m='chrome', n=12):
    a = np.arange(n) * TAU / n; return skin([[(k * math.cos(q), y, z + k * math.sin(q)) for q in a] for k, y in ((r0, t), (r0, 0), (r, 0), (r, t))], m, True, ref=(0, t * 9, z), sharp=30)
def jaw(r, z, up=1, t=.007, m='chrome'):
    a = [rad(k) for k in np.linspace(125, 415, 11)]; P = [(r * math.cos(k), r * math.sin(k)) for k in a]; P += [(.42 * r, .1 * r), (.25 * r, -.25 * r), (-.25 * r, -.25 * r), (-.42 * r, .1 * r)]; c, s = math.cos(.26), math.sin(.26); return slab([(x * c - y * s, z + up * (x * s + y * c)) for x, y in (P if up > 0 else P[::-1])], t, m)
def tool(kind='spanner', l=.2, color='#b8322a', m='chrome'):
    """spanner (open and ring end), ring (two rings), open (two jaws), driver, pliers, hammer, saw, socketbar, tin snips as 'snips', brush, tape"""
    r = l * .085 + .003; o = []
    if kind in ('spanner', 'ring', 'open'): o = [jaw(r * 1.25, -r * 1.2, 1, .007, m) if kind != 'ring' else disc(r * 1.15, r * .65, -r * 1.2, .009, m), disc(r * 1.1, r * .62, -l + r, .009, m) if kind != 'open' else jaw(r * 1.1, -l + r, -1, .007, m), slab([(-r * .42, -l + r * 1.9), (r * .42, -l + r * 1.9), (r * .5, -r * 2.2), (-r * .5, -r * 2.2)], .005, m, (0, .001, 0))]
    elif kind == 'driver': h = min(.11, l * .45); o = [lathe([(0, 0), (.009, .001), (.0135, .012), (.0145, h * .6), (.009, h * .85), (.010, h - .002), (0, h)], 8, (0, 0, 0), f'gloss:{color}', (180, 0, 0)), cyl(.0032, l - h, 6, (0, 0, -l), m, 0)]
    elif kind == 'pliers': o = [slab([(-.012, -.075), (.012, -.075), (.015, -.045), (.007, 0), (-.007, 0), (-.015, -.045)], .010, 'steel'), cyl(.007, .013, 8, (0, .0115, -.058), 'steel', .002, rot=(90, 0, 0))] + [blob([(s * .007, .005, -.07), (s * .021, .005, -.105), (s * .023, .005, -.15), (s * .017, .005, -l)], [.006, .0075, .007, .005], [.005, .006, .006, .005], f'plastic:{color}', 2.6, 6, (1, 0, 0), (0, 1, 0)) for s in (-1, 1)]
    elif kind == 'hammer': o = [blob([(-.055, 0, -.02), (-.03, 0, -.018), (.02, 0, -.018), (.035, 0, -.018), (.052, 0, -.018)], [.004, .012, .012, .016, .016], [.013, .012, .012, .016, .016], 'steel:#8d9094', 4, 8, (0, 1, 0)), blob([(0, 0, 0), (0, 0, -.12), (0, 0, -l * .8), (0, 0, -l)], [.009, .009, .013, .012], [.007, .007, .010, .009], 'wood:#c9a06a', 2.5, 8, (1, 0, 0), (0, 1, 0))]
    elif kind == 'saw': o = [pipe([(-l / 2 + .04, 0, -.10), (-l / 2 + .04, 0, -.01), (l / 2, 0, -.01), (l / 2, 0, -.10)], .006, 6, 'painted:#3a6f9c', round_=.02), cube(l - .04, .0015, .014, (.02, 0, -.105), 'steel', 0), slab([(-l / 2 - .06, -.13), (-l / 2 - .02, -.14), (-l / 2 + .04, -.11), (-l / 2 + .04, -.02), (-l / 2 + .01, -.03), (-l / 2 - .01, -.09)], .02, f'plastic:{color}', (0, -.010, 0))]
    elif kind == 'socketbar': n = max(4, round(l / .042)); o = [cube(l, .012, .014, (0, .006, -.014), 'painted:#8a8f92', .002)] + [cyl(.009 + .0085 * i / n, .03 + .012 * i / n, 8, (-l / 2 + (i + .6) * l / n, -.018, -.010 - .03 - .012 * i / n), m, .002) for i in range(n)]
    elif kind == 'snips': o = [slab([(0, 0), (.012, -.02), (.014, -.075), (-.006, -.08), (-.003, -.03)], .005, 'steel')] + [pipe([(s * .004, .003, -.07), (s * .03, .003, -.11), (s * .026, .003, -.17), (s * .008, .003, -.19)], .0045, 5, f'plastic:{color}', round_=.03) for s in (-1, 1)]
    elif kind == 'brush': o = [cube(.05, .016, .05, (0, 0, -l), 'matte:#caa765', .002), cube(.056, .02, .035, (0, 0, -l + .05), 'steel', .002), blob([(0, 0, -l + .08), (0, 0, -l + .12), (0, 0, 0)], [.02, .010, .011], [.007, .007, .008], f'gloss:{color}', 3, 8, (1, 0, 0), (0, 1, 0))]
    elif kind == 'tape': o = [disc(.055, .038, -.055, .024, f'gloss:{color}', 16)]
    return one(o, kind)
def ghost(o, m='matte:#e9e5d8'):
    """painted silhouette of a tool"""
    n = o.copy(); n.data = o.data.copy(); bpy.context.scene.collection.objects.link(n); n.data.materials.clear(); [n.data.color_attributes.remove(a) for a in list(n.data.color_attributes)]; n.data.transform(Matrix.Diagonal((1.14, .02, 1.05, 1))); n.data.polygons.foreach_set('material_index', [0] * len(n.data.polygons)); bm = bmesh.new(); bm.from_mesh(n.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.y > -.5], context='FACES'); bm.to_mesh(n.data); bm.free(); return dress(n, m)
def pegboard(w=2.0, h=1.1, seed=1, color='#c9a56a'):
    """perforated board with tools and the painted outlines of missing ones; back at y = 0, lower edge z = 0. [board, tools, outlines]"""
    g = rnd(seed); B = f'painted:{color}'; bd = [cube(w, .012, h, (0, -.026, 0), B, .002), *[cube(w, .02, .03, (0, -.010, z), 'wood:#7a5f40', .002) for z in (.02, h - .05)], *[cyl(.007, .004, 6, (x, -.032, z), 'steel', .001, rot=(90, 0, 0)) for x in (-w / 2 + .03, w / 2 - .03) for z in (.03, h / 2, h - .03)]]; Yb = -.0322; used = []; L = []; Gh = []; y = h - .05; k = 0
    lines = [[('spanner', .12 + .014 * i) for i in range(11)] + [('hammer', .30), ('hammer', .27), ('saw', .30)], [('socketbar', .34), ('pliers', .19), ('pliers', .17), ('snips', .2), ('driver', .24), ('driver', .22), ('driver', .20), ('driver', .18), ('driver', .16), ('tape', .1), ('tape', .1), ('brush', .2)], [('ring', .2 + .013 * i) for i in range(6)] + [('open', .14 + .013 * i) for i in range(7)] + [('funnel', .2), ('driver', .28), ('pliers', .22)], [('socketbar', .4), ('spanner', .22), ('spanner', .24), ('tape', .1), ('hammer', .25), ('saw', .28), ('brush', .22), ('snips', .2)]]; cols = ['#b8322a', '#2c5aa0', '#e2a92f', '#2f7d5c', '#22211e']
    wide = lambda n, l: {'saw': l + .12, 'socketbar': l + .04, 'hammer': .125, 'tape': .125, 'funnel': .19, 'pliers': .075, 'snips': .08, 'brush': .075, 'driver': .05}.get(n, l * .24 + .025)
    for q in lines:
        x = -w / 2 + .06; deep = 0
        if y < .26: break
        for i, (n, l) in enumerate(q * 3):
            if i >= len(q) and x > w / 2 - .12: break
            b = wide(n, l)
            if x + b > w / 2 - .04: continue
            c = x + b / 2; col = cols[int(g.integers(5))]; t = funnel(col)[0] if n == 'funnel' else tool(n, l, col, 'chrome' if g.random() < .7 else 'steel'); gone = g.random() < .16 and n not in ('socketbar', 'funnel')
            if n == 'funnel': place(t, (c, -.13, y - .19))
            else:
                s = ghost(t); place(s, (c, Yb - .0008, y)); Gh.append(s) if gone or g.random() < .35 else bpy.data.objects.remove(s)
                if gone: bpy.data.objects.remove(t); t = None
                else: place(t, (c + g.normal(0, .001), -.052 if n in ('driver', 'hammer', 'saw') else -.046, y), (0, g.normal(0, 1.6), 0))
            if t: L.append(t)
            L.append(pipe([(c, -.028, y - .004), (c, -.058, y - .006), (c, -.06, y + .008)], .0022, 3, 'steel')); used.append((x, y - l - .01, x + b, y)); x += b; deep = max(deep, l if n not in ('tape', 'funnel') else .15 if n == 'tape' else .2)
        y -= deep + .055
    H = [(a, b) for a in np.arange(-w / 2 + .05, w / 2 - .03, .06) for b in np.arange(.05, h - .03, .06)]; r = .005; bd.append(mesh('holes', [(a + i * r, Yb - .0004, b + j * r) for a, b in H for i, j in ((0, -1), (1, 0), (0, 1), (-1, 0))], [[4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3] for i in range(len(H))], m='dark')); return [one(bd, 'board'), one(L, 'tools')] + ([one(Gh, 'outlines')] if Gh else [])

# ---------- workshop furniture
def castor(x, y, r=.05, m='steel'): return [place(cyl(r, .028, 12, m='rubber', bevel=.004), (x - .014, y, r), (0, 90, 0)), cube(.05, .06, .012, (x, y, r * 2 + .008), m, 0), *[cube(.003, .04, r + .02, (x + s * .019, y, r - .006), m, 0) for s in (-1, 1)]]
def toolcart(color='#b5352a', seed=1, drawers=5):
    """roller cabinet 0.75 x 0.46 x 0.95 m: [body, each drawer (with its handle), each tool on the mat]; every entry is one object that may fly off alone"""
    g = rnd(seed); W, D, z0, z1 = .70, .44, .13, .90; B = f'painted:{color}'; dk = f'painted:{color}'; y0 = -D / 2; o = [q for x in (-.29, .29) for y in (-.17, .17) for q in castor(x, y)]; o += [cube(W, D, .035, (0, 0, .118), B, .006), cube(.02, D, z1 - .15, (-W / 2 + .01, 0, .15), B, .004), cube(.02, D, z1 - .15, (W / 2 - .01, 0, .15), B, .004), cube(W, .015, z1 - .15, (0, D / 2 - .008, .15), B, .003), cube(W - .04, D - .04, .01, (0, 0, z1 - .05), 'dark', 0), cube(W + .01, D + .01, .02, (0, 0, z1 - .03), B, .005)]
    for s in (-1, 1): o += [cube(W + .02, .014, .05, (0, s * (D / 2 + .002), z1 - .03), B, .005), cube(.014, D + .02, .05, (s * (W / 2 + .004), 0, z1 - .03), B, .005), cube(.03, .03, .07, (s * (W / 2 + .002), -D / 2 - .001, z1 - .04), 'rubber', .008), cube(.03, .03, .07, (s * (W / 2 + .002), D / 2 + .001, z1 - .04), 'rubber', .008)]
    o += [cube(W - .03, D - .03, .006, (0, 0, z1 - .012), 'rubber:#4a4b4d', .002), pipe([(W / 2 + .01, -.14, z1 - .09), (W / 2 + .055, -.14, z1 - .08), (W / 2 + .055, .14, z1 - .08), (W / 2 + .01, .14, z1 - .09)], .011, 7, 'chrome', round_=.03), cube(W - .06, D - .05, .01, (0, 0, .155), 'dark', 0)]
    r = [one(o, 'cart', dirty(.5, .5, seed=seed, spots=.08))]; hs = np.array([1, 1, 1, 1.45, 1.9, 2.2][:drawers]); hs = hs / hs.sum() * (z1 - .055 - .165); z = z1 - .055
    for i, h in enumerate(hs):
        z -= h; w = W - .05; pull = g.choice([0, 0, 0, .05, .11]) if i else 0; y = y0 - pull; d = [cube(w, .018, h - .010, (0, y + .006, z + .005), dk, .005), cube(w - .05, .022, .012, (0, y - .008, z + h - .028), 'chrome', .004), cube(w - .05, .010, .016, (0, y - .015, z + h - .022), 'chrome', .003), cube(w - .02, D - .06, .006, (0, y + D / 2 - .02, z + .012), 'dark', 0)] + [cube(.006, D - .06, h * .55, (s * (w / 2 - .012), y + D / 2 - .02, z + .012), 'zinc', 0) for s in (-1, 1)] + [cube(w - .02, .006, h * .55, (0, y + D - .055, z + .012), 'zinc', 0)]
        if pull: d += [cyl(.010 + .008 * g.random(), .1 + .1 * g.random(), 6, (x, y + .05, z + h * .5), 'chrome', .002, rot=(90, 0, g.uniform(-40, 40))) for x in np.linspace(-.25, .25, 6)]; [bent(q, Matrix.Translation((0, .05, 0))) for q in d[-6:]]
        r.append(one(d, 'drawer', dirty(.35, .4, seed=seed + i, spots=.05)))
    zt = z1 - .005; lay = lambda t, x, y, a, dz=0: (t.data.transform(Matrix.Translation((x, y, zt + dz)) @ Matrix.Rotation(rad(a), 4, 'Z') @ Matrix.Rotation(rad(-90), 4, 'X') @ Matrix.Translation((0, -.007, .1)) @ t.matrix_world), setattr(t, 'matrix_world', Matrix()), t)[2]
    r += [lay(tool('spanner', .20), -.26, .02, 8), lay(tool('spanner', .23), -.20, .01, 4), lay(tool('ring', .24), -.13, .02, -6), lay(tool('driver', .22, '#e2a92f'), -.04, .06, 38, .014), lay(tool('pliers', .19, '#2c5aa0'), .06, .02, -25), lay(tool('hammer', .30), .20, .03, 72, .014)]; r.append(one(move(rag('#8a4038', .2, seed), (.24, .10, zt), 20), 'rag')); c = oil_can('機油', '#c8452f', seed=seed); r.append(place(c[0], (-.27, .14, zt), 12)); r.append(one([cyl(q, z, 10, (x, y, -.028), 'chrome', .003) for q, x, y, z in ((.016, 0, 0, .045), (.013, .04, .01, .04), (.011, .072, -.004, .036))], 'sockets')); r[-1].data.transform(Matrix.Translation((.05, -.13, zt + .028))); bpy.data.objects.remove(c[1]); return r
def toolbox(color='#b8322a', seed=1):
    """sheet metal tool box with a folding grip, 0.42 m"""
    P = [(-.09, 0), (.09, 0), (.092, .11), (.05, .165), (-.05, .165), (-.092, .11)]; c = f'painted:{color}'; o = [place(extrude([(x, z) for x, z in P], .42, (0, 0, 0), c, .006), (.21, 0, 0), 90), cube(.424, .188, .006, (0, 0, .106), 'dark', 0), cube(.10, .10, .012, (0, 0, .163), c, .004), pipe([(-.09, 0, .165), (-.09, 0, .205), (.09, 0, .205), (.09, 0, .165)], .009, 7, 'chrome', round_=.02)] + [cube(.035, .008, .05, (x, -.094, .085), 'chrome', .003) for x in (-.13, .13)]; return [one(o, 'toolbox', dirty(.35, .15, seed=seed, spots=.15))]
def vise(color='#33567a'):
    """bench vise, jaws to -y, screw handle in front"""
    c = f'painted:{color}'; o = [cyl(.075, .022, 14, m=c, bevel=.005), lathe([(.06, .02), (.045, .04), (.045, .07), (.05, .10)], 12, m=c), blob([(0, .10, .10), (0, .05, .105), (0, -.02, .10)], [.045, .055, .05], [.035, .04, .035], c, 4, 10), cube(.15, .045, .07, (0, .005, .105), c, .008, 2), cube(.15, .04, .07, (0, -.075, .105), c, .008, 2), cube(.05, .20, .045, (0, -.10, .065), c, .006), cube(.145, .008, .022, (0, -.0205, .152), 'steel', .001), cube(.145, .008, .022, (0, -.052, .152), 'steel', .001), cyl(.013, .10, 8, (0, -.18, .088), 'steel', .002, rot=(-90, 0, 0)), pipe([(-.09, -.262, .058), (.09, -.262, .118)], .006, 6, 'steel'), cyl(.022, .03, 10, (0, -.275, .088), 'steel', .004, rot=(-90, 0, 0))]
    o += [ball((s * .092, -.262, .088 + s * .031), .010, 'steel', 6, 4) for s in (-1, 1)]; bent(o[8], Matrix.Translation((0, -.09, 0))); return [one(o, 'vise', dirty(.0, .2, spots=.2))]
def workbench(w=1.8, seed=1, d=.65, h=.86, clutter=True):
    """steel frame, thick worn top, vise on the left, clutter: [frame, top, vise, clutter ...]"""
    g = rnd(seed); F = 'painted:#54685f'; o = [cube(.05, .05, h - .06, (sx * (w / 2 - .06), sy * (d / 2 - .06), 0), F, .005) for sx in (-1, 1) for sy in (-1, 1)] + [cube(w - .12, .04, .06, (0, sy * (d / 2 - .06), h - .12), F, .005) for sy in (-1, 1)] + [cube(.04, d - .12, .05, (sx * (w / 2 - .06), 0, z), F, .005) for sx in (-1, 1) for z in (h - .11, .18)] + [cube(w - .12, .04, .04, (0, sy * (d / 2 - .06), .18), F, .005) for sy in (-1, 1)] + [cube(w - .14, d - .10, .02, (0, 0, .22), 'plywood:#a58d6c', .003), cube(.42, .02, .13, (w * .24, -d / 2 + .055, h - .19), F, .005), cube(.40, .40, .12, (w * .24, -.05, h - .185), 'dark', 0), pipe([(w * .24 - .06, -d / 2 + .045, h - .13), (w * .24 - .055, -d / 2 + .02, h - .13), (w * .24 + .055, -d / 2 + .02, h - .13), (w * .24 + .06, -d / 2 + .045, h - .13)], .006, 5, 'chrome')]
    n = 3; top = [cube(w, d / n - .003, .055, (0, (i - 1) * d / n, h - .055), 'wood:' + ['#a98a62', '#9b7c56', '#b0926b'][i], .006, 2) for i in range(n)]; r = [one(o, 'bench', dirty(.45, .5, seed=seed, spots=.12)), one(top, 'benchtop', lambda p: 1 - np.clip(.55 * np.exp(-((p[:, 0] - .1) / .3) ** 2) + .25 * np.sin(p[:, 0] * 7) ** 2, 0, 1)[:, None] * A(.35, .42, .5)), *move(vise(), (-w / 2 + .22, -d / 2 + .17, h))]
    if clutter:
        L = [*move(oil_can('機油', '#c8452f', True, seed), (w * .12, .18, h), 12), *move(oil_can('齒輪油', '#24262a', seed=seed + 1), (w * .22, .2, h), -8), *move(bottle('#2c5aa0', 'spray', '清潔劑', seed), (w * .29, .19, h), 20), *move(bottle(kind='jar'), (w * .35, .16, h)), *move(bottle(kind='jar'), (w * .40, .21, h)), *move(carton(.2, .15, .1, '軸承', None, seed), (-.12, .19, h), 6), *move(carton(.16, .12, .08, '火星塞', '#e8e2d2', seed), (-.11, .2, h + .101), -9), *move(rag('#7c4038', .24, seed, .1), (.0, -d / 2 + .10, h), 4), *move(funnel(), (-.32, .2, h)), *move(battery(), (-.35, .06, .24), 14), *move(oil_can('機油', '#d8b23a', True, seed + 2), (.0, .05, .24), 25), *move(carton(.34, .28, .22, '墊片', None, seed), (w * .27, .02, .24), -6), *move(toolbox('#2f5f8a'), (w * .30, -.12, h), 8)]
        for i, (k, l, x, y, a) in enumerate([('spanner', .2, -.35, -.10, 30), ('ring', .22, -.22, -.12, 75), ('hammer', .28, .06, -.02, 100), ('driver', .2, .28, .06, 60)]): t = tool(k, l); t.data.transform(Matrix.Translation((x, y, h + .014 * (k in ('hammer', 'driver')))) @ Matrix.Rotation(rad(a), 4, 'Z') @ Matrix.Rotation(rad(-90), 4, 'X') @ Matrix.Translation((0, -.007, .1)) @ t.matrix_world); t.matrix_world = Matrix(); L.append(t)
        lab = [q for q in L if 'art' in q.data]; r += [one([q for q in L if q not in lab], 'clutter'), *pictures(lab)]
    return r
def shelf_unit(w=1.2, h=2.0, kind='oil', seed=1, d=.42, levels=5, tyres=True):
    """steel shelf, front to -y, full of goods; kind: oil (bottles, cans) or parts (cartons, filters, belts). [frame, goods of each level ..., labels ...]"""
    g = rnd(seed); F = 'painted:#8c9794'; o = []
    for sx in (-1, 1):
        for sy in (-1, 1): o += [cube(.036, .003, h, (sx * (w / 2 - .018), sy * (d / 2 - .0015), 0), F, 0), cube(.003, .036, h, (sx * (w / 2 - .0015), sy * (d / 2 - .018), 0), F, 0)]
        o.append(pipe([(sx * (w / 2 - .003), -d / 2 + .02, h * .45), (sx * (w / 2 - .003), d / 2 - .02, h * .95)], .005, 4, F))
    zs = np.linspace(.12, h - (.02 if not tyres else .30), levels); r = []; labs = []
    for z in zs: o += [cube(w - .008, d - .008, .006, (0, 0, z - .006), F, 0), cube(w - .008, .004, .034, (0, -d / 2 + .003, z - .034), F, .001), cube(w - .008, .004, .034, (0, d / 2 - .003, z - .034), F, .001)]
    oc = ['#c8452f', '#2f5f8a', '#d8b23a', '#24262a', '#3b7a52', '#d6d2c4']; oil = ['機油', '齒輪油', '煞車油', '清潔劑']; part = ['火星塞', '墊片', '空氣濾芯', '皮帶', '煞車皮', '燈泡', '軸承']
    for i, z in enumerate(zs):
        room = (zs[i + 1] - z if i + 1 < len(zs) else .5) - .05; L = []; x = -w / 2 + .045
        if i == len(zs) - 1 and tyres:
            while x < w / 2 - .2: q = g.choice([.23, .25]); k = one(rubber(q, .11, q * .64, 20, True), 'tyre'); place(k, (x + .06, 0, z + .24), (g.uniform(0, 360), g.normal(0, 3), g.normal(0, 3))); L.append(ground(k, z)); x += .125
            r.append(one(L, 'goods', mode='vert')); continue
        while x < w / 2 - .12:
            if g.random() < .05: x += g.uniform(.03, .10); continue
            u = g.random(); y = -d / 2 + .10 + g.uniform(-.02, .03); a = g.normal(0, 5); s = int(g.integers(3)); q = []
            if kind == 'oil':
                if u < .42: # a row of the same bottle
                    n = min(int(g.integers(2, 5)), int((w / 2 - .06 - x) / .112)); c, t = g.choice(oc), g.choice(oil[:3]); p = oil_can(t, c, False, s)
                    for k in range(max(1, n)): q += [move(dup(p), (x + .054 + k * .112, y + g.normal(0, .005), z), g.normal(0, 4))]; (g.random() < .7 and room > .2) and q.append(move(dup(p), (x + .054 + k * .112, y + .09, z), g.normal(0, 5)))
                    [bpy.data.objects.remove(b) for b in p]; b = max(1, n) * .112
                elif u < .72 and room > .28: q = move(oil_can(g.choice(oil), g.choice(oc), True, s), (x + .10, y + .02, z), a); b = .205
                elif u < .84: q = move(bottle(g.choice(oc), 'spray', '清潔劑', s), (x + .035, y - .03, z), a * 3) + move(bottle(g.choice(oc), 'spray', '清潔劑', s), (x + .10, y - .02, z), a * 5); b = .14
                else: q = move(bottle(kind='tin', label=g.choice(oil), seed=s), (x + .088, y + .01, z), a * 2); b = .185
            else:
                if u < .72: # cartons on top of each other
                    bw, bd, bh = g.choice([.14, .18, .24]), g.uniform(.12, .22), g.choice([.06, .08, .11]); t = g.choice(part); c = g.choice([None, None, '#e8e2d2', '#d8b23a', '#2f5f8a', '#b8322a']); zz = 0
                    while zz + bh < room * g.uniform(.6, 1.0) and zz < .34: q += move(carton(bw, bd, bh, t, c, s), (x + bw / 2 + g.normal(0, .004), -d / 2 + .03 + bd / 2 + g.uniform(0, .02), z + zz), g.normal(0, 2.5)); zz += bh + .001
                    b = bw + .012
                elif u < .86: # oil filters
                    c = g.choice(['#d9731f', '#e8e6de', '#2c5aa0']); q = [lathe([(0, 0), (.03, 0), (.036, .005), (.037, .075), (.034, .082), (.034, .088), (0, .088)], 14, (x + .042 + k * .08, y - .03 + j * .085, z), f'gloss:{c}') for k in range(2) for j in range(2)]; b = .165
                else: # belts lying in loops
                    q = [skin([[((.075 + e) * math.cos(t) * 1.1, (.075 + e) * math.sin(t) * .9, v) for t in np.arange(16) * TAU / 16] for e, v in ((0, 0), (.007, 0), (.007, .016), (0, .016), (0, 0))], 'rubber', True, sharp=30) for k in range(int(g.integers(2, 6)))]; [place(e, (x + .09 + g.normal(0, .004), y + .01, z + .017 * k), g.uniform(-20, 20)) for k, e in enumerate(q)]; b = .185
            if x + b > w / 2 - .03: [bpy.data.objects.remove(k) for k in everything(q)]; x += .05; continue
            L += everything(q); x += b + .006
        lab = [q for q in L if 'art' in q.data]; labs += lab; r.append(one([q for q in L if q not in lab], 'goods'))
    return [one(o, 'shelf', dirty(.5, .5, seed=seed, spots=.12)), *r, *pictures(labs)]

def floor_jack(color='#b8322a'):
    """trolley jack, saddle to -y, pump bar leaning up behind"""
    c = f'painted:{color}'; o = []
    for s in (-1, 1): o += [side([(-.27, .035), (-.27, .085), (-.18, .10), (.05, .15), (.24, .15), (.27, .12), (.27, .04), (.10, .035)], s * .105, s * .012, c, .003, True), place(cyl(.035, .03, 12, m='steel', bevel=.004), (s * .125 - .015, -.24, .035), (0, 90, 0)), place(cyl(.032, .022, 12, m='rubber', bevel=.004), (s * .135 - .011, .23, .032), (0, 90, 0))]
    o += [cube(.18, .06, .05, (0, .20, .08), c, .006), blob([(0, .14, .10), (0, -.02, .14), (0, -.21, .20)], [.06, .05, .045], [.03, .03, .022], c, 4, 8), cyl(.03, .02, 10, (0, -.215, .215), 'steel', .003), cyl(.048, .018, 12, (0, -.215, .235), 'rubber', .005), cyl(.035, .16, 10, (0, .02, .10), 'steel', .004, rot=(-82, 0, 0)), pipe([(0, .22, .12), (0, .30, .28), (0, .52, .84)], .013, 7, 'chrome'), pipe([(0, .46, .69), (0, .525, .855)], .018, 7, 'rubber'), blob([(0, .19, .10), (0, .24, .17)], [.03, .024], [.03, .024], c, 3, 8)]; return [one(o, 'floor_jack', dirty(.35, .25, spots=.12))]
def compressor(color='#c8452f'):
    """air compressor: tank along x on wheels, motor, finned pump, belt guard, gauge, hose"""
    c = f'painted:{color}'; r = .165; z = .30; o = [lathe([(0, 0), (.05, .004), (.11, .025), (.15, .06), (r, .11), (r, .71), (.15, .76), (.11, .795), (.05, .816), (0, .82)], 20, (-.41, 0, z), c, (0, 90, 0))] + [ringx([(r + .001, x - .006), (r + .003, x), (r + .001, x + .006)], 20, 'dark', ref=(0, 0, 0)) for x in ()]
    for s in (-1, 1): o += [place(cyl(.085, .045, 16, m='rubber', bevel=.012), (.22, s * .20 - .0225, .085), (-90, 0, 0)), place(cyl(.045, .05, 12, m='satin:#b9bcbf', bevel=.004), (.22, s * .20 - .025, .085), (-90, 0, 0)), cube(.05, .03, .15, (.22, s * .14, .05), c, .004), cube(.05, .03, .17, (-.24, s * .10, .012), c, .004), cube(.05, .05, .012, (-.24, s * .10, 0), 'rubber', .003)]
    o += [cube(.56, .20, .012, (0, 0, z + r - .006), c, .003), pipe([(.36, -.13, z + .06), (.52, -.13, z + .14), (.52, .13, z + .14), (.36, .13, z + .06)], .012, 6, c, round_=.04), lathe([(0, 0), (.06, .0), (.078, .015), (.078, .17), (.066, .19), (.066, .215), (0, .22)], 14, (.03, .02, z + r + .085), 'satin:#4a4e52', (0, 90, 0)), cube(.12, .10, .03, (.13, .02, z + r + .004), 'satin:#4a4e52', .004), cube(.07, .05, .05, (.13, .02, z + r + .155), 'plastic:#1d1e20', .006)]
    px = -.16; o += [cube(.13, .13, .09, (px, .02, z + r + .006), 'satin:#5d6266', .012, 2)] + [cube(.105 + .02 * (i % 2 == 0), .105 + .02 * (i % 2 == 0), .011, (px, .02, z + r + .096 + i * .011), 'satin:#7b8084', .001 if i % 2 == 0 else 0) for i in range(9)] + [cube(.12, .12, .035, (px, .02, z + r + .195), 'satin:#5d6266', .006), cyl(.035, .05, 12, (px - .09, .02, z + r + .21), 'plastic:#1d1e20', .006, rot=(0, -90, 0)), pipe([(px + .05, .02, z + r + .22), (px + .11, .02, z + r + .22), (px + .11, -.09, z + r + .12), (px + .11, -.10, z + r - .04)], .008, 6, 'brass', round_=.03)]
    o += [side([(.0, .0)] and belt((-.10, z + r + .09), .10, (.10, z + r + .085), .07), 0, .045, 'painted:#2a2c2e', .008)]; place(o[-1], (-.02, -.085, 0), 180); o += [cyl(.026, .016, 12, (-.02, -.03, z + r + .03), 'satin:#c9ccce', .003), cyl(.028, .02, 14, (.0, -.155, z + .10), 'satin:#d9dcdc', .003, rot=(75, 0, 0)), cube(.05, .04, .05, (-.05, -.15, z + .10), 'plastic:#1d1e20', .006)]
    a = np.linspace(0, TAU * 2.6, 40); o.append(tube([(.0 + (.11 + .004 * t) * math.cos(t) + .22, -.02 + (.09 + .004 * t) * math.sin(t) + .0, z + r + .03 + .0) for t in ()] or [(.44 + .012 * math.sin(t * .7), .13 * math.cos(t), z + .05 + .12 * math.sin(t)) for t in a], .0065, 4, 'plastic:#d8772a', caps=False)); return [one(o, 'compressor', dirty(.45, .4, spots=.1))]
def lift_table(height=.25, color='#2f5f8a', length=2.1, w=.7):
    """low hydraulic motorcycle lift, long side along y, wheel clamp at the -y end, ramp behind; height of the deck: .18 to .9"""
    c = f'painted:{color}'; L = length; z = max(.18, height); o = [cube(w, L, .012, (0, 0, z - .012), 'steel:#a6adb0', .003)] + [cube(.03, L, .06, (s * (w / 2 - .015), 0, z - .062), c, .004) for s in (-1, 1)] + [cube(w, .03, .06, (0, s * (L / 2 - .015), z - .062), c, .004) for s in (-1, 1)] + [cube(.022, L - .3, .010, (s * (w / 2 - .012), .1, z), 'painted:#e2b23a', .002) for s in (-1, 1)]
    rows, cols = 22, 6; o.append(mesh('tread', [(-w / 2 + .09 + (w - .18) * i / (cols - 1) + a * .022, -L / 2 + .45 + (L - .6) * j / (rows - 1) + b * .009, z + .0016) for j in range(rows) for i in range(cols) for a, b in (((-1, -1), (1, 1), (.8, 1.6), (-1.2, -.4)) if (i + j) % 2 else ((-1, 1), (-.8, 1.6), (1.2, -.4), (1, -1)))], [[4 * k + q for q in (0, 1, 2, 3)] for k in range(rows * cols)], m='steel:#7d8588'))
    if o[-1].data.polygons[0].normal.z < 0 or o[-1].data.polygons[1].normal.z < 0:
        bm = bmesh.new(); bm.from_mesh(o[-1].data); bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.normal.z < 0]); bm.to_mesh(o[-1].data); bm.free()
    o += [cube(.05, L - .12, .05, (s * (w / 2 - .10), 0, 0), c, .004) for s in (-1, 1)] + [cube(w - .16, .05, .05, (0, s * (L / 2 - .09), 0), c, .004) for s in (-1, 1)]; ln = 1.35; dz = z - .062 - .05 - .02; dy = math.sqrt(max(.1, ln ** 2 - dz ** 2)) / 2
    for s in (-1, 1):
        x = s * (w / 2 - .10); o += [tube([(x - s * .014, -dy, .066), (x - s * .014, dy, z - .07)], .016, 4, c), tube([(x + s * .014, dy, .066), (x + s * .014, -dy, z - .07)], .016, 4, c), cyl(.018, .06, 8, (x - .03, 0, .06 + dz / 2), 'steel', .002, rot=(0, 90, 0))]
    o += [tube([(0, dy * .8, .07), (0, -.1, .07 + dz * .6)], .028, 8, 'painted:#22262b'), tube([(0, -.05, .07 + dz * .55), (0, -dy * .5, .07 + dz * .8)], .014, 8, 'chrome'), cyl(.02, w - .22, 8, (-(w - .22) / 2, -dy * .5, .07 + dz * .8), 'steel', .002, rot=(0, 90, 0)), pipe([(w / 2 - .02, L * .2, .05), (w / 2 + .10, L * .2, .06), (w / 2 + .10, L * .2 - .16, .06)], .012, 6, 'steel', round_=.03), cube(.08, .10, .02, (w / 2 + .10, L * .2 - .2, .055), 'rubber', .005)]
    ang = math.degrees(math.asin(min(.9, z / .62))); o += [cube(w - .06, .60, .010, (0, L / 2 + .30 * math.cos(rad(ang)), z / 2 - .004), 'steel:#8f979b', .003, rot=(-ang, 0, 0), base=False)] + [cyl(.012, w - .04, 8, (-(w - .04) / 2, L / 2 + .004, z - .012), 'steel', .002, rot=(0, 90, 0))]
    y = -L / 2 + .22; o += [cube(.03, .34, .16, (s * .085, y, z), c, .005) for s in (-1, 1)] + [cube(.22, .03, .22, (0, y - .17, z), c, .005), pipe([(.10, y, z + .11), (.24, y, z + .11)], .010, 6, 'steel'), pipe([(.24, y - .05, z + .11), (.24, y + .05, z + .11)], .007, 5, 'steel')]
    return [one(o, 'lift', dirty(.4, .3, spots=.1))]
def engine_block(color='#74787c', stand=True):
    """scooter engine with drive case, cylinder, fan and carburettor on a small steel stand"""
    c = f'satin:{color}'; z = .42 if stand else .21; o = [blob(vec([-.10, -.06, .02, .08], 0, 0), [.08, .11, .115, .09], [.085, .115, .12, .09], c, 3.2, 14, (0, 1, 0)), side(belt((-.02, 0), .10, (.40, -.03), .085), .155, .075, 'satin:#8b8f93', .012), side(belt((-.01, 0), .072, (.38, -.02), .058), .160, .01, 'satin:#5f6367', .003)] + [cyl(.006, .006, 6, (.154, y, q), 'steel', .001, rot=(0, 90, 0)) for y, q in ((-.10, .05), (-.10, -.05), (.06, .095), (.2, .075), (.33, .05), (.06, -.10), (.2, -.10), (.33, -.105), (.46, .02))]
    o += [cube(.10 + .025 * (i % 2 == 0), .012 if i % 2 == 0 else .010, .125 if i % 2 == 0 else .10, (0, -.11 - i * .011, .0), 'satin:#9a9ea1', .001 if i % 2 == 0 else 0, base=False) for i in range(9)] + [cube(.12, .07, .13, (0, -.245, 0), c, .014, 2, base=False), cube(.10, .03, .11, (0, -.29, 0), 'satin:#4a4d50', .010, 2, base=False), cyl(.010, .04, 6, (.055, -.24, .01), 'plastic:#f0efe8', .002, rot=(0, 60, 0))]
    o += [ringx([(0, -.155), (.03, -.155), (.035, -.145), (.075, -.150), (.092, -.14), (.095, -.10)], 18, 'plastic:#232427')] + [place(cube(.004, .012, .05, (0, 0, .034), 'dark', 0), (-.151, 0, 0), (a, 0, 0)) for a in range(0, 360, 45)] + [blob([(0, -.02, .10), (0, .01, .16), (0, .05, .19)], [.026, .03, .03], [.026, .03, .03], 'satin:#a5a29a', 3, 8), cyl(.03, .05, 10, (.0, .08, .19), 'satin:#a5a29a', .004, rot=(90, 0, 0)), cyl(.022, .05, 10, (0, .055, .2), 'brass', .004), pipe([(0, -.25, -.06), (0, -.26, -.14), (-.06, -.18, -.19), (-.08, .05, -.19)], .016, 7, 'rust:#b09a88', round_=.05), lathe([(0, 0), (.05, 0), (.055, .006), (.055, .012), (.022, .02), (.022, .05), (.010, .052), (.010, .10), (0, .10)], 14, (.12, .40, -.03), 'steel', (0, -90, 0))]
    for q in o: bent(q, Matrix.Translation((0, -.05, z)))
    if stand: F = 'painted:#c9a23a'; o += [cube(.035, .035, z - .10, (sx * .15, sy, 0), F, .003) for sx in (-1, 1) for sy in (-.22, .28)] + [cube(.335, .035, .035, (0, sy, z - .135), F, .003) for sy in (-.22, .28)] + [cube(.035, .5, .035, (sx * .15, .03, k), F, .003) for sx in (-1, 1) for k in (z - .135, .06)] + [cube(.03, .05, .06, (sx * .07, .03, z - .12), 'rubber', .004) for sx in (-1, 1)] + [cube(.30, .03, .03, (0, .03, z - .14), F, .003)]
    return [one(o, 'engine', dirty(.4, .5, (.2, .17, .14), spots=.3))]
def exhaust_pipes(n=4, seed=1):
    """scooter exhausts on a rail; hangs: rail at z = 0, back at y = 0, about 0.8 m down"""
    g = rnd(seed); w = .24 * n; o = [cube(w, .02, .04, (0, -.010, -.02), 'painted:#6d7679', .003)]
    for i in range(n):
        x = (i - (n - 1) / 2) * .24; k = g.uniform(.9, 1.08); m = ['chrome', 'satin:#35373a', 'rust:#c9b3a2', 'satin:#a9adb0'][int(g.integers(4))]; e = [lathe([(0, 0), (.02, .001), (.03, .012), (.05, .04), (.056, .07), (.056, .33), (.05, .36), (.026, .39), (.016, .42)], 14, (0, 0, -.50), m), cyl(.012, .05, 8, (.02, 0, -.545), 'dark', .001), pipe([(0, 0, -.09), (0, 0, -.03), (.06, 0, .035), (.10, -.03, -.02), (.10, -.06, -.10)], .0145, 7, m if m != 'chrome' else 'steel', round_=.05), disc(.034, .015, 0, .008, 'steel', 8), cube(.012, .05, .10, (.056, 0, -.30), 'steel', .003), skin([[(.060 * math.sin(t), -.060 * math.cos(t), z) for t in np.linspace(-.9, .9, 5)] for z in (-.44, -.22)], 'steel' if m != 'chrome' else 'satin:#2b2c2e', ref=(0, 0, -.33), thick=.002)]; e[3] = place(e[3], (.10, -.064, -.105)); place(e[3], (.10, -.066, -.105), (0, 0, 0)); M = Matrix.Translation((x, -.085, -.045)) @ Matrix.Rotation(rad(g.normal(0, 2.5)), 4, 'Y') @ Matrix.Rotation(rad(g.uniform(-25, 25)), 4, 'Z') @ Matrix.Scale(k, 4); o += [bent(q, M) for q in e]; o.append(pipe([(x + .03, -.01, -.005), (x + .03, -.12, -.012), (x + .03, -.125, .012)], .005, 5, 'steel'))
    return [one(o, 'exhausts', None)]
def hose_reel(color='#c8452f', seed=1):
    """air hose on a wall reel; back at y = 0, lower edge z = 0, the end hangs down in front"""
    c = f'painted:{color}'; r = .19; z = .30; o = [cube(.14, .012, .34, (0, -.006, z - .17), c, .003), cube(.05, .16, .03, (0, -.08, z - .015), c, .004)]; ax = []
    ax += [lathe([(.03, 0), (r, .0), (r + .006, .004), (r, .009), (.03, .009), (.03, 0)], 22, (0, -.04, z), c, (90, 0, 0)), skin([[(k * math.cos(t), y, z + k * math.sin(t)) for t in np.arange(24) * TAU / 24] for k, y in ((r + .004, -.153), (r + .006, -.158), (r - .002, -.164), (r - .034, -.164), (r - .036, -.156), (r - .034, -.153), (r + .004, -.153))], c, True, sharp=40), cyl(.055, .012, 14, (0, -.153, z), c, .003, rot=(90, 0, 0))] + [place(cube(.030, .010, r - .05, (0, 0, .035), c, .003), (0, -.158, z), (0, a, 0)) for a in range(20, 380, 72)]
    o += ax + [cyl(.04, .03, 12, (0, -.155, z), 'steel', .004, rot=(90, 0, 0))] + [skin([[(k * math.cos(t), y, z + k * math.sin(t)) for t in np.arange(20) * TAU / 20] for k, y in [(q, yy) for i in range(5) for q, yy in ((r - .028, -.052 - i * .02), (r - .018, -.062 - i * .02))] + [(r - .028, -.152)]], 'plastic:#d8772a', True, ref=(0, -.1, z), sharp=60)]
    o += [pipe([(r - .02, -.10, z + .02), (r - .012, -.11, z - .12), (r - .03, -.13, .05), (r - .08, -.13, .0), (r - .12, -.12, .06)], .010, 6, 'plastic:#d8772a', round_=.05), pipe([(r - .12, -.12, .06), (r - .132, -.117, .085)], .014, 6, 'brass')]; return [one(o, 'hose_reel', dirty(.2, .3, spots=.1))]
def extinguisher(bracket=True, seed=1):
    """dry powder extinguisher 0.5 m; standing, bracket: with a wall plate behind it (back at y = 0)"""
    y = -.09 if bracket else 0; c = 'gloss:#b3201a'; o = [lathe([(0, .004), (.066, .004), (.07, 0), (.074, .006), (.074, .36), (.068, .395), (.045, .42), (.022, .43), (.022, .445), (0, .445)], 18, (0, y, 0), c), cyl(.02, .035, 10, (0, y, .44), 'brass', .003), cube(.022, .10, .010, (0, y - .035, .478), 'steel', .002, rot=(-6, 0, 0)), cube(.020, .09, .008, (0, y - .03, .497), 'steel', .002, rot=(12, 0, 0)), cyl(.014, .010, 10, (.022, y, .457), 'satin:#d9dcdc', .002, rot=(0, 90, 0)), pipe([(-.02, y, .458), (-.07, y - .01, .46), (-.092, y - .02, .36), (-.088, y - .03, .16)], .008, 6, 'rubber', round_=.05), pipe([(-.088, y - .03, .17), (-.086, y - .032, .09)], (.010), 7, 'dark')]
    if bracket: o += [cube(.06, .006, .30, (0, -.003, .12), 'steel', .002), ringx([(.0755, -.01), (.0775, 0), (.0755, .01)], 18, 'steel', ref=(0, 0, 0))]; o[-1].matrix_world = Matrix.Translation((0, y, .30)) @ Matrix.Rotation(rad(90), 4, 'Y')
    p = wrap(.0745, .15, .13, art('label', .16, .15, 600, text='滅火器', bg='#efe9da', fg='#b3201a', band='#b3201a', seed=1), 125, (0, y)); return [one(o, 'extinguisher'), p]
def cone(color='#e2571e', h=.7, seed=1):
    """traffic cone with two white sleeves"""
    k = h / .7; w = .37 * k; p = [(.150, .035), (.142, .045), (.134, .075)]; sl = lambda z: .134 - (z - .075) * (.134 - .028) / .60; z = [.075, .25, .36, .44, .53, .675]; o = [lathe([(.15, .03), (.142, .042), (sl(.075), .075), (sl(.25), .25)], 18, m=f'plastic:{color}'), lathe([(sl(.36), .36), (sl(.44), .44)], 18, m=f'plastic:{color}'), lathe([(sl(.53), .53), (.030, .675), (.026, .69), (.018, .70), (.016, .66)], 18, m=f'plastic:{color}')] + [lathe([(sl(a) + .0005, a), (sl(b) + .0005, b)], 18, m='satin:#e6e6df') for a, b in ((.25, .36), (.44, .53))]
    P = [skin([[(x, y, q) for x, y in zip(*[a * v / 2 for a in oval(np.arange(20) * TAU / 20, 7)])] for v, q in ((.37, 0), (.37, .02), (.355, .032), (.20, .034))], f'plastic:{color}', True, caps='ab', sharp=50)]; e = one(o + P, 'cone', dirty(.6, .35, seed=seed, spots=.2)); e.data.transform(Matrix.Scale(k, 4)); return [e]
def wheel_stop(w=1.6, seed=1):
    """kerb for parked cars, black rubber with yellow stripes"""
    n = 8; pr = [(-.07, 0), (-.07, .03), (-.045, .09), (-.03, .10), (.03, .10), (.045, .09), (.07, .03), (.07, 0)]; o = [skin([[(-w / 2 + (i + k) * w / n, y, z) for y, z in pr] for k in (0, 1)], 'rubber:#4a4a4b' if i % 2 else 'painted:#dba92f', True, caps='a' if i == 0 else 'b' if i == n - 1 else '', sharp=50) for i in range(n)] + [cyl(.016, .006, 8, (s * w * .35, 0, .098), 'steel', .002) for s in (-1, 1)]; return [one(o, 'wheel_stop', dirty(.5, .1, seed=seed, spots=.35))]
def barrier(kind='board', w=1.8, seed=1):
    """kind: board (striped planks on A-frames) or tube (steel crowd barrier)"""
    if kind == 'tube':
        m = 'zinc'; o = [pipe([(-w / 2, 0, .16), (-w / 2, 0, 1.05), (w / 2, 0, 1.05), (w / 2, 0, .16), (-w / 2, 0, .16)], .019, 8, m, round_=.10)] + [pipe([(x, 0, .16), (x, 0, 1.05)], .008, 6, m, caps=False) for x in np.linspace(-w / 2, w / 2, 14)[1:-1]] + [pipe([(s * (w / 2 - .2), -.26, .012), (s * (w / 2 - .2), 0, .10), (s * (w / 2 - .2), 0, .17), (s * (w / 2 - .2), 0, .10), (s * (w / 2 - .2), .26, .012)], .013, 6, m) for s in (-1, 1)]; return [one(o, 'barrier', dirty(.4, .5, seed=seed, spots=.1))]
    o = []; t = .03
    for z in (.45, .78):
        h = .19; n = 12; q = w / n; o.append(cube(w, t, h, (0, 0, z), 'painted:#e6e2d4', .004))
        for i in range(-1, n + 1, 2):
            for y in (-t / 2 - .0008, t / 2 + .0008):
                P = [(-w / 2 + i * q, 0), (-w / 2 + (i + 1) * q, 0), (-w / 2 + (i + 1) * q + h, h), (-w / 2 + i * q + h, h)]; P = clip(P, -w / 2 + .004, w / 2 - .004); 
                if len(P) > 2: o.append(mesh('stripe', [(x, y, z + v) for x, v in (P if y < 0 else P[::-1])], [list(range(len(P)))], m='painted:#c8321f'))
    for s in (-1, 1): x = s * (w / 2 - .22); o += [tube([(x, k * .30, .006), (x, k * .02, 1.03)], .019, 4, 'painted:#d9a92f') for k in (-1, 1)] + [tube([(x, -.20, .32), (x, .20, .32)], .010, 5, 'steel'), cyl(.012, .07, 6, (x - .035, 0, 1.01), 'steel', .002, rot=(0, 90, 0))]
    return [one(o, 'barrier', dirty(.5, .5, seed=seed, spots=.12))]
def clip(P, a, b):
    """cuts a polygon at x = a and x = b"""
    for s, k in ((1, a), (-1, b)):
        Q = []
        for p, q in zip(P, P[1:] + P[:1]):
            d, e = s * (p[0] - k), s * (q[0] - k)
            if d >= 0: Q.append(p)
            if d * e < 0: t = d / (d - e); Q.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
        P = Q
        if not P: break
    return P

# ---------- lamps: (objects, [points for light()]); shining parts throw no shadow
def shining(o): return tag(o, cast=0)
def batten(w=1.2, color='#eaf4ff', strength=6, tubes=2, dead=False):
    """fluorescent fitting, hangs from z = 0; dead: one tube is off"""
    B = 'satin:#dfe2df'; o = [extrude([(-.03, 0), (-.055, -.045), (.055, -.045), (.03, 0)][::-1], w - .02, (0, 0, 0), B, .003)]; place(o[0], ((w - .02) / 2, 0, 0), 90); ys = (-.035, .035)[:tubes] if tubes > 1 else (0,); r = []
    for s in (-1, 1): o += [cube(.018, .035, .05, (s * (w / 2 - .012), y, -.092), 'plastic:#e9e9e2', .004) for y in ys]
    for i, y in enumerate(ys): g = tube([(-w / 2 + .055, y, -.075), (w / 2 - .055, y, -.075)], .013, 8, f'glow:{color}:{strength}' if not (dead and i) else 'gloss:#cfd2cc'); r.append(shining(g)); o += [cyl(.0135, .035, 8, (s * (w / 2 - .037) - .0175, y, -.075), 'satin:#b9bcbf', .001, rot=(0, 90, 0)) for s in (-1, 1)]
    o += [cyl(.006, .012, 6, (s * w * .3, 0, -.056), 'steel', .001) for s in (-1, 1)]; return [one(o, 'batten'), *r], [(0, 0, -.10)]
def pendant(drop=.9, r=.19, color='#2f5d4c', glow='#ffd9a0', strength=12):
    """enamel workshop shade on a cable, hangs from z = 0"""
    z = -drop; pr = [(r, 0), (r + .004, .004), (r - .004, .012), (r * .82, .055), (r * .50, .10), (r * .28, .125), (.034, .135), (.030, .19), (.012, .20), (0, .20)]; o = [lathe(pr, 22, (0, 0, z), f'gloss:{color}'), flipn(lathe([(r - .001, .001), (r * .80, .052), (r * .48, .096), (.03, .125), (0, .126)], 22, (0, 0, z), 'gloss:#eeeade')), tube([(0, 0, z + .19), (0, 0, -.02)], .005, 5, 'rubber', caps=False), cyl(.045, .03, 12, (0, 0, -.03), 'plastic:#dedbd0', .006)]; b = ball((0, 0, z + .042), (.032, .032, .042), f'glow:{glow}:{strength}', 10, 8); return [one(o, 'pendant'), shining(b)], [(0, 0, z - .02)]
def cage_lamp(glow='#ffdca8', strength=9, color='#6c7476'):
    """oval bulkhead lamp with a wire cage; wall: back at y = 0, centre z = 0"""
    t = np.arange(18) * TAU / 18; el = lambda a, b, y: [(a * math.cos(q), y, b * math.sin(q)) for q in t]; o = [skin([el(.075, .115, 0), el(.078, .118, -.01), el(.074, .114, -.035), el(.060, .100, -.04)], f'painted:{color}', True, ref=(0, .1, 0), sharp=50), cube(.03, .03, .05, (0, -.018, .112), f'painted:{color}', .004), pipe([(0, -.018, .16), (0, -.018, .30)], .009, 6, 'zinc')]; g = skin([el(.058, .098, -.036), el(.056, .095, -.06), el(.042, .078, -.085), el(.02, .04, -.096), el(0, 0, -.098)], f'glow:{glow}:{strength}', True, ref=(0, 0, 0))
    o += [pipe([(x * .072, -.034, z) if False else p for p in P], .0032, 4, 'steel') for P in [[(-.07, -.036, z * 1), (-.055, -.085, z), (0, -.108, z), (.055, -.085, z), (.07, -.036, z)] for z in (-.05, 0, .05)] + [[(0, -.036, -.11), (0, -.082, -.09), (0, -.111, 0), (0, -.082, .09), (0, -.036, .11)]] for x in (0,) for z in (0,)] + [skin([el(.064, .104, -.040), el(.066, .106, -.046), el(.060, .100, -.048)], 'steel', True, ref=(0, .1, 0))]; return [one(o, 'cage_lamp'), shining(g)], [(0, -.16, 0)]
def floodlight(color='#fff3dc', strength=10, tilt=28, w=.30):
    """flat LED floodlight on a bracket, shining to -y and down by tilt degrees; wall: back at y = 0, centre z = 0"""
    h = w * .72; o = [cube(w, .05, h, (0, 0, -h / 2), 'satin:#2b2d30', .008, 2), cube(w + .012, .012, h + .012, (0, -.026, -h / 2 - .006), 'satin:#3a3d40', .003)] + [cube(.006, .03, h * .8, (x, .034, -h * .4), 'satin:#2b2d30', 0) for x in np.linspace(-w * .4, w * .4, 9)]; g = plane(w - .035, h - .035, (0, -.0335, -h / 2 + .0175), f'glow:{color}:{strength}'); c = (0, -.13, 0); r = [one(o, 'floodlight'), shining(g)]
    for q in r: q.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(rad(tilt), 4, 'X') @ q.matrix_world
    b = one([cube(.10, .008, .10, (0, -.004, -.05), 'steel', .002), pipe([(-w / 2 - .012, -.13, 0), (-w / 2 - .012, -.02, 0), (w / 2 + .012, -.02, 0), (w / 2 + .012, -.13, 0)], .008, 5, 'steel', round_=.02), *[cyl(.013, .02, 8, (s * (w / 2 + .012) - .01, -.13, 0), 'steel', .003, rot=(0, 90, 0)) for s in (-1, 1)], pipe([(0, -.095, .03), (0, -.05, .08), (.02, -.01, .14)], .005, 4, 'rubber')], 'bracket'); d = A(0, -math.cos(rad(tilt)), -math.sin(rad(tilt))); return [r[0], b, r[1]], [tuple(A(*c) + d * .08)]
def street_lamp(h=6.0, arm=1.3, glow='#ffe0a8', strength=10, number='通達 0427'):
    """galvanised mast, arm reaching to -y, flat head shining down"""
    o = [lathe([(.17, 0), (.17, .02), (.10, .022), (.085, .05), (.085, .9), (.082, .92), (.076, .93), (.045, h - .4), (.044, h - .02), (.02, h), (0, h)], 14, m='zinc'), cube(.09, .012, .34, (0, -.086, .45), 'zinc', .004), pipe([(0, 0, h - .5), (0, -.10, h - .12), (0, -arm * .5, h + .10), (0, -arm, h + .16)], .028, 8, 'zinc', round_=.3)] + [cyl(.014, .03, 6, (.125 * math.cos(a), .125 * math.sin(a), .018), 'steel', .003) for a in (.8, 2.36, 3.93, 5.5)] + [ringx([(.048, -.02), (.056, -.02), (.056, .02), (.048, .02)], 12, 'steel', ref=(0, 0, 0))]; o[-1].matrix_world = Matrix.Translation((0, -.0, h - .5)) @ Matrix.Rotation(rad(90), 4, 'Y')
    o.append(blob([(0, -arm + .10, h + .155), (0, -arm + .04, h + .165), (0, -arm - .20, h + .19), (0, -arm - .44, h + .19), (0, -arm - .50, h + .185)], [.04, .075, .12, .105, .06], [.035, .05, .06, .045, .02], 'satin:#a3a9ac', 3, 12)); g = skin(grid(lambda u, v: vec(u * (.095 - .02 * v * v), -arm - .22 + .19 * v, h + .146 + .004 * v - .018 * (1 - u * u) * (1 - v * v)), np.linspace(-1, 1, 5), np.linspace(-1, 1, 5)), f'glow:{glow}:{strength}', ref=(0, -arm - .2, h + .4)); o.append(cube(.135, .006, .206, (0, -.076, 1.547), 'steel', 0)); r = [one(o, 'street_lamp', dirty(.45, 1.2, spots=.05), lm=.7), shining(g)]; r.append(plane(.13, .20, (0, -.0798, 1.55), printed(), art=art('sign', .13, .20, 420, text='路燈', sub=number, bg='#e2b23a', fg='#22211e'))); return r, [(0, -arm - .22, h + .02)]
def exit_lamp(text='安全門', glow=1.6, w=.36, both=False):
    """green escape sign; wall: back at y = 0, lower edge z = 0"""
    return [cube(w + .02, .05, .15, (0, -.025, 0), 'plastic:#dfe1da', .006), plane(w, .125, (0, -.0512, .0125), printed(glow), art=art('sign', w, .125, 420, text=text, bg='#0f7a48', fg='#f2fff6', wear=.1, font='text'))] + ([plane(w, .125, (0, .0012, .0125), printed(glow), 180, art=art('sign', w, .125, 420, text=text, bg='#0f7a48', fg='#f2fff6', wear=.1, font='text'))] if both else []), [(0, -.12, .07)]
def work_lamp(drop=1.0, color='#e2821f', glow='#fff0d0', strength=12, seed=1):
    """caged inspection lamp on its hook, hangs from z = 0 with a sagging cable"""
    z = -drop; K = f'rubber:{color}' if False else f'plastic:{color}'; o = [pipe([(.0, 0, 0), (0, 0, z + .36)], .0045, 5, 'rubber', caps=False), pipe([(0, 0, z + .40), (.018, 0, z + .37), (0, 0, z + .345), (0, 0, z + .32)], .004, 5, 'steel', round_=.012), lathe([(0, .19), (.012, .19), (.019, .20), (.019, .30), (.014, .325), (0, .325)], 10, (0, 0, z), K), lathe([(.03, .165), (.036, .175), (.024, .19), (0, .192)], 12, (0, 0, z), 'dark')] + [pipe([(.030 * c, .030 * s_, z + .17), (.044 * c, .044 * s_, z + .11), (.036 * c, .036 * s_, z + .02), (0, 0, z)], .0025, 4, 'steel') for c, s_ in [(math.cos(a), math.sin(a)) for a in np.arange(6) * TAU / 6]] + [tube([(.045 * math.cos(a), .045 * math.sin(a), z + q) for a in np.arange(12) * TAU / 12], .0025, 4, 'steel', closed=True) for q in (.07, .115)]
    o.append(flipn(skin([[(q * math.sin(a), q * math.cos(a), z + v) for a in np.linspace(-1.2, 1.2, 7)] for q, v in ((.030, .165), (.047, .11), (.040, .025))], 'chrome', ref=(0, 0, z + .1)))); o.append(skin([[(q * math.sin(a), q * math.cos(a), z + v) for a in np.linspace(-1.2, 1.2, 7)] for q, v in ((.031, .165), (.048, .11), (.041, .025))], K, ref=(0, 0, z + .1))); return [one(o, 'work_lamp'), shining(ball((0, 0, z + .11), (.024, .024, .042), f'glow:{glow}:{strength}', 8, 6))], [(0, -.07, z + .09)]
def ceiling_fan(drop=.45, r=.65, blades=3, rpm=110, color='#d9d6c8', lamp=False):
    """hangs from z = 0; the blades turn"""
    z = -drop; o = [lathe([(0, 0), (.06, 0), (.055, -.03), (.02, -.05), (.012, -.05)][::-1], 12, m=f'gloss:{color}'), tube([(0, 0, -.04), (0, 0, z + .08)], .011, 7, f'gloss:{color}', caps=False), lathe([(0, z - .075), (.07, z - .07), (.10, z - .045), (.107, z - .012)], 18, m=f'gloss:{color}'), lathe([(.107, z + .010), (.10, z + .05), (.06, z + .08), (0, z + .085)], 18, m=f'gloss:{color}')]; b = [lathe([(.107, -.018), (.112, -.015), (.112, .012), (.107, .015)], 18, m='satin:#b9a46a')]
    for i in range(blades): a = i * 360 / blades; q = np.linspace(.12, r, 6); e = [skin([[(x, y * wd, y * wd * .20 + .002 + (x - .1) * -.02) for y in (-1, -.5, 0, .5, 1)] for x, wd in zip(q, (.045, .062, .068, .070, .070, .055))], f'gloss:{color}', ref=(.4, 0, -1), thick=.004), cube(.12, .03, .005, (.15, 0, .003), 'satin:#b9a46a', .001)]; b += [place(k, (0, 0, 0), a) for k in e]
    b = one(b, 'fan_blades'); b.data.transform(Matrix.Rotation(rad(-90), 4, 'X')); b.matrix_world = Matrix.Translation((0, 0, z)) @ Matrix.Rotation(rad(90), 4, 'X'); tag(b, role='spin', rpm=rpm); r_ = [one(o, 'fan_motor'), b]
    if lamp: r_.append(shining(ball((0, 0, z - .10), (.075, .075, .05), 'glow:#ffe6bd:7', 12, 6)))
    return r_, [(0, 0, z - .2)]
def exhaust_fan(d=.6, rpm=420, color='#7d878a', blades=5, back=True, inset=False):
    """wall fan, lower edge z = 0, stands 0.24 m out from the wall (back at y = 0); inset: front frame at y = 0 and the body behind it, for a wall with a hole; the blades turn. back: dark behind the blades (False: one looks through)"""
    s, z = d + .12, d / 2 + .06; F = f'painted:{color}'; n = 28; t = np.arange(n) * TAU / n; R = d / 2; sq = [(max(-1, min(1, 1.45 * math.cos(q))) * s / 2, max(-1, min(1, 1.45 * math.sin(q))) * s / 2) for q in t]; C = lambda k, y: [(k * math.cos(q), y, z + k * math.sin(q)) for q in t]
    o = [skin([[(x, .03, z + v) for x, v in sq], [(x, 0, z + v) for x, v in sq], C(R + .012, 0), C(R, .008), C(R, .20)], F, True, ref=(0, .1, z + 40), sharp=40)]; bm = bmesh.new(); bm.from_mesh(o[0].data); bm.normal_update(); fr = [f for f in bm.faces if abs(f.normal.y) > .9][0]; bad = fr.normal.y > 0; bm.free(); bad and flipn(o[0]); o[0].data.set_sharp_from_angle(angle=rad(40)); o += [skin([C(R + .012, .02), C(R + .012, .20), C(R, .20)], F, True, ref=(0, .1, z))] + [cyl(.007, .006, 6, (a * (s / 2 - .03), 0, z + b * (s / 2 - .03)), 'steel', .001, rot=(90, 0, 0)) for a in (-1, 1) for b in (-1, 1)]
    o += [tube(C(k * R, -.018 - .012 * (1 - k)), .0028, 4, 'steel', closed=True) for k in (.28, .46, .64, .82)] + [tube([(math.cos(a) * R * .12, -.03, z + math.sin(a) * R * .12), (math.cos(a) * R * .98, -.014, z + math.sin(a) * R * .98), (math.cos(a) * (R + .01), .0, z + math.sin(a) * (R + .01))], .0035, 4, 'steel', caps=False) for a in np.arange(8) * TAU / 8 + .2] + [cyl(R * .16, .006, 14, (0, -.028, z), F, .002, rot=(90, 0, 0)), cyl(.07, .12, 14, (0, .24, z), 'satin:#4a4e52', .01, rot=(90, 0, 0))] + [cube(s - .06, .02, .03, (0, .19, z + k), 'steel', .002) for k in (-.05, .03)]
    back and o.append(skin([[(R * k * math.cos(q), .195, z + R * k * math.sin(q)) for q in t] for k in (1, .02)], 'dark', True, ref=(0, 9, z)))
    b = [cyl(.045, .05, 12, (0, .025, 0), 'satin:#3a3d40', .008, rot=(90, 0, 0))]
    for i in range(blades): e = skin([[(x * 1, y * wd * .55, y * wd + .0) for y in (-1, -.33, .33, 1)] for x, wd in ((.03, .03), (R * .5, .075 * d / .6), (R * .8, .10 * d / .6), (R * .95, .085 * d / .6))], 'zinc', ref=(.1, 9, 0), thick=.003); b.append(place(e, (0, 0, 0), (0, i * 360 / blades, 0)))
    b = one(b, 'fan_blades'); b.matrix_world = Matrix.Translation((0, .09, z)); tag(b, role='spin', rpm=rpm); r_ = [one(o, 'exhaust_fan', dirty(.0, 1, (.2, .17, .14), spots=.4)), b]; return r_ if inset else move(r_, (0, -.24, 0)), [(0, .3 if inset else -.3, z)]
