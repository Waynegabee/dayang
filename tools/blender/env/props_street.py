"""Street, facade, market and food props for all arenas. Every function works without arguments and returns a list of objects round the origin, front to -y, standing on z = 0 (exceptions say so).
Wall things have their back at y = 0. Things that hang (awning, eaves, cage) have their LOWEST edge at z = 0, so the height given to move() is the clear height.
Joined objects are one piece each, printed text included (weld), so each may be tagged role='piece'. Copies of the same call share their mesh: colour them by argument, not by shade()/tint() afterwards.
Pictures come from atlas.py and props_street_art.py: <arena>_art.py needs `from props_street_art import *`."""
import kit, functools; from kit import *
TAU = 2 * math.pi; V3 = lambda *a: np.array(a, float); rng = np.random.default_rng

# ---------- tools
def weld(objs, name='prop'):
    """one object out of many, origin and axes of the world; keeps normals, colours and pictures (kit.join mixes up pictures and plain faces)"""
    L = everything(objs); mats = []; co, vi, lt, mi, uv, nr, cl, pc = ([] for _ in range(8)); nv = 0
    for o in L:
        d = o.data; a = arrays(d); X = np.array(o.matrix_world); B = X[:3, :3]; n = len(a['lt']); idx = np.arange(len(a['vi']))
        if np.linalg.det(B) < 0: st = np.r_[0, np.cumsum(a['lt'])[:-1]]; idx = np.concatenate([np.arange(s, s + k)[::-1] for s, k in zip(st, a['lt'])])
        ids = []
        for m in d.materials: m in mats or mats.append(m); ids.append(mats.index(m))
        p = np.zeros(n, np.int32); at = d.attributes.get('pic')
        if at: at.data.foreach_get('value', p)
        elif 'art' in d: p[:] = d['art'] + 1
        q = a['n'][idx] @ np.linalg.inv(B); co.append(a['co'] @ B.T + X[:3, 3]); vi.append(a['vi'][idx] + nv); lt.append(a['lt']); mi.append(np.array(ids)[a['mi']]); uv.append(a['uv'][idx]); nr.append(q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)); cl.append(np.ones((len(a['co']), 3)) if a['col'] is None else a['col']); pc.append(p); nv += len(a['co'])
    for o in L: bpy.data.objects.remove(o)
    C = np.concatenate; d = bpy.data.meshes.new(name); lt = C(lt); vi = C(vi).astype(np.int32); d.vertices.add(nv); d.vertices.foreach_set('co', C(co).astype(np.float32).reshape(-1)); d.loops.add(len(vi)); d.loops.foreach_set('vertex_index', vi); d.polygons.add(len(lt)); d.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(lt)[:-1]].astype(np.int32)); d.polygons.foreach_set('material_index', C(mi).astype(np.int32))
    for m in mats: d.materials.append(m)
    d.update(calc_edges=True); d.polygons.foreach_set('use_smooth', np.ones(len(lt), bool)); d.uv_layers.new(name='uv').data.foreach_set('uv', C(uv).astype(np.float32).reshape(-1)); q = np.ones((nv, 4), np.float32); q[:, :3] = C(cl); d.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', q.reshape(-1)); pc = C(pc)
    if pc.any(): d.attributes.new('pic', 'INT', 'FACE').data.foreach_set('value', pc)
    d.normals_split_custom_set(C(nr).astype(np.float32)); o = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(o); return o
def split(L, name='prop', fn=None):
    """like weld, but shining and glass parts become objects of their own: the bake leaves out every object that has such a face. fn: applied to the lit part"""
    G = [[], [], []]; M = lambda o: [kit.S['mats'][m.name] for m in o.data.materials]
    for o in everything(L): q = M(o); G[2 if any(m['glass'] for m in q) else 1 if any(m['glow'] for m in q) else 0].append(o)
    r = [weld(g, name + s) if g else None for g, s in zip(G, ('', '_glow', '_glass'))]; fn and r[0] and fn(r[0]); return [o for o in r if o]
_atlas = kit.atlas
def atlas2(tmp):
    """kit.atlas knows one picture per mesh; this adds the welded ones, whose faces say which picture they show"""
    _atlas(tmp); D = {o.data for o in bpy.context.scene.objects if o.type == 'MESH' and 'pic' in o.data.attributes}
    if not D: return
    R = np.array(json.load(open(os.path.join(tmp, 'regions.json')))['regions'])
    for d in D:
        p = np.empty(len(d.polygons), np.int32); d.attributes['pic'].data.foreach_get('value', p); n = np.empty(len(p), np.int32); d.polygons.foreach_get('loop_total', n); p = np.repeat(p, n); l = d.uv_layers['uv'].data; uv = np.empty(len(l) * 2, np.float32); l.foreach_get('uv', uv); uv = uv.reshape(-1, 2); k = p > 0; x, y, w, h = R[p[k] - 1].T; uv[k] = np.stack([x + uv[k, 0] * w, 1 - y - h + uv[k, 1] * h], 1); l.foreach_set('uv', uv.reshape(-1)); d.attributes.remove(d.attributes['pic'])
kit.atlas = atlas2
def shared(fn):
    """equal calls share their meshes"""
    @functools.wraps(fn)
    def g(*a, **k):
        C = kit.S['cache']; key = (fn.__name__, repr(a), repr(sorted(k.items())))
        if key not in C:
            r = everything(fn(*a, **k)); C[key] = [(o.data, o.matrix_world.copy(), {q: o[q] for q in o.keys()}, o.name) for o in r]
            for o in r: o.data.use_fake_user = True
            return r
        r = []
        for d, X, p, n in C[key]:
            o = bpy.data.objects.new(n, d); bpy.context.scene.collection.objects.link(o); o.matrix_world = X; r.append(o)
            for q, v in p.items(): o[q] = v
        return r
    return g
def hexk(c, k=1, to='#000000'):
    """colour c mixed with `to` (k = share of c)"""
    a, b = ([int(q.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)] for q in (c, to)); return '#%02x%02x%02x' % tuple(round(max(0, min(255, x * k + y * (1 - k)))) for x, y in zip(a, b))
def crisp(o, angle=38): o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=rad(angle)); return o
def turn(prof, n=16, at=(0, 0, 0), m='body', rot=0, angle=38, arc=360): return crisp(lathe(prof, n, at, m, rot, False, arc=arc), angle)
def wob(p, s=0, f=6): """smooth noise -1..1 at points"""; p = np.asarray(p, float); a = s * 1.7; return (np.sin(p[:, 0] * f + a + np.sin(p[:, 1] * f * .8 + a * 2) * 1.3) + np.sin(p[:, 1] * f * 1.3 + a * 3 + np.sin(p[:, 2] * f * 1.1) * 1.2) + np.sin(p[:, 2] * f * 1.2 + a * 5 + p[:, 0] * f * .7)) / 3
def own(o): o.data = o.data.copy() if o.data.users > 1 or o.data in [v for v in kit.S['cache'].values() if not isinstance(v, list)] else o.data; return o
def points(o): d = o.data; q = np.empty(len(d.vertices) * 3); d.vertices.foreach_get('co', q); return q.reshape(-1, 3)
def bend(o, fn): """moves the points of an object: fn(n x 3) -> n x 3"""; own(o); o.data.vertices.foreach_set('co', fn(points(o)).astype(np.float32).reshape(-1)); o.data.update(); return o
def back(o, t=.0015):
    """second side of an open surface: a copy t behind it that faces the other way"""
    c = dup(o)[0]; c.data = c.data.copy(); d = c.data; n = np.empty(len(d.vertices) * 3); d.vertices.foreach_get('normal', n); d.vertices.foreach_set('co', (points(c) - n.reshape(-1, 3) * t).astype(np.float32).reshape(-1)); d.flip_normals(); d.update(); return c
def dye(o, fn):
    """multiplies vertex colours: fn(points) -> n x 3 linear factors"""
    own(o); d = o.data; q = np.ones(len(d.vertices) * 4, np.float32); a = d.color_attributes.get('Col')
    if a: a.data.foreach_get('color', q)
    else: a = d.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    q = q.reshape(-1, 4); q[:, :3] = np.clip(q[:, :3] * fn(points(o)), 0, 1); a.data.foreach_set('color', q.reshape(-1)); return o
def dirt(o, k=.55, h=.18, seed=0, c='#5b4a38', all_=.12):
    """dirt rising from the ground (k strongest at z = 0, gone at about 2 h) and a little everywhere"""
    c = V3(*lin(c)) * 1.2
    def f(p): z = np.maximum(p[:, 2], 0); w = wob(p, seed, 9); a = np.clip(k * np.exp(-(z / h) ** 1.4) * (1 + .5 * w) + all_ * (.5 + .5 * w), 0, .9)[:, None]; return 1 - a + a * c
    return dye(o, f)
def surf(P, m='body', cu=False, cv=False, uv=None, angle=60, name='surf'):
    """surface through a grid of points P[u, v]; the outside is where du x dv points"""
    P = np.asarray(P, float); nu, nv = P.shape[:2]; A = np.concatenate([P, P[:1]]) if cu else P; A = np.concatenate([A, A[:, :1]], 1) if cv else A; mu, mv = A.shape[:2]
    if uv is None: U = np.r_[0, np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=2).max(1))]; W = np.r_[0, np.cumsum(np.linalg.norm(np.diff(A, axis=1), axis=2).max(0))]
    else: U, W = np.linspace(uv[0], uv[2], mu), np.linspace(uv[1], uv[3], mv)
    f = []; t = []
    for i in range(mu - 1):
        for j in range(mv - 1): q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; f.append([(a % nu) * nv + b % nv for a, b in q]); t += [(U[a], W[b]) for a, b in q]
    o = mesh(name, P.reshape(-1, 3), f, t, m); return crisp(o, angle)
def loft(rings, m='body', cap0=True, cap1=True, angle=38, name='loft'):
    """skin over closed outlines of equal length, each running counter-clockwise seen from where the outlines lead to"""
    P = np.stack([np.asarray(r, float) for r in rings], 1); n, k = P.shape[:2]; o = surf(P, m, True, angle=angle, name=name)
    if cap0 or cap1:
        L = [o]
        for on, r, turned in ((cap0, rings[0], True), (cap1, rings[-1], False)):
            if on: L.append(mesh('cap', r, [list(range(n))[::-1] if turned else list(range(n))], None, m))
        o = weld(L, name); fuse(o); crisp(o, angle)
    return o
def fuse(o, d=1e-5): own(o); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=d); bm.to_mesh(o.data); bm.free(); 'custom_normal' in o.data.attributes and o.data.attributes.remove(o.data.attributes['custom_normal']); return o
def rrect(w, d, r=.02, z=0, s=2):
    """outline of a rounded rectangle, counter-clockwise seen from above"""
    r = min(r, w * .49, d * .49); return np.array([(x + r * math.cos(rad(a0 + 90 * i / s)), y + r * math.sin(rad(a0 + 90 * i / s)), z) for x, y, a0 in ((w / 2 - r, d / 2 - r, 0), (r - w / 2, d / 2 - r, 90), (r - w / 2, r - d / 2, 180), (w / 2 - r, r - d / 2, 270)) for i in range(s + 1)])
def tub(w, d, h, t=.02, r=.03, taper=0, m='plastic', s=2, floor_=None, lip=0, angle=38):
    """open box with rounded corners and real walls; taper: how much narrower the bottom is; lip: rim standing out"""
    f = t if floor_ is None else floor_; b = min(.006, t / 2); q = lambda x, z, g: rrect(w - taper * (1 - z / h) - 2 * g, d - taper * (1 - z / h) - 2 * g, max(r - g, .004), z, s); R = [q(0, 0, b), q(0, b, 0)]
    if lip: R += [q(0, h - .03, 0), q(0, h - .03 + .001, -lip), q(0, h - b, -lip), q(0, h, -lip + b)]
    else: R += [q(0, h - b, 0), q(0, h, b)]
    return loft(R + [q(0, h, t - b * .6), q(0, h - b, t), q(0, f, t)], m, angle=angle)
def solidgrid(Po, Pi, mask, m='plastic', closed=False, angle=38):
    """wall with openings: outer and inner grid of points [u, v], mask[u, v] = cells that are solid. The outside is where du x dv points"""
    nu, nv = Po.shape[:2]; N = nu * nv; cu = mask.shape[0]; id_ = lambda i, j, s: (i % nu) * nv + j + s * N; f = []; on = lambda i, j: (0 <= j < mask.shape[1]) and (closed or 0 <= i < cu) and mask[i % cu, j]
    for i in range(cu):
        for j in range(mask.shape[1]):
            if not mask[i, j]: continue
            a, b, c, d = (i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1); f += [[id_(*q, 0) for q in (a, b, c, d)], [id_(*q, 1) for q in (d, c, b, a)]]
            for (p, q), (x, y) in (((a, b), (i, j - 1)), ((b, c), (i + 1, j)), ((c, d), (i, j + 1)), ((d, a), (i - 1, j))):
                if not on(x, y): f.append([id_(*q, 0), id_(*p, 0), id_(*p, 1), id_(*q, 1)])
    o = mesh('grid', np.concatenate([Po.reshape(-1, 3), Pi.reshape(-1, 3)]), f, None, m); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bm.to_mesh(o.data); bm.free(); return crisp(o, angle)
def lay(P, m, idx, uv=(0, 0, 1, 1)): """picture idx (from art()) on a grid of points [u, v]"""; o = surf(P, m, uv=uv); o.data['art'] = idx; return o
def ink(): 'decal' in kit.S['mats'] or mat('decal', art=True, alpha=True, rough=.8); return 'decal'
def stencil(s, w, h, at=(0, 0, 0), rot=0, fg='#b8322a', a=.85, wear=.25, ppm=280, lie=False, off=.002, vert=False, kind='display', seed=1):
    """printed lettering, may be welded to what it is printed on"""
    return move(plane(w, h, (0, 0, off) if lie else (0, -off, 0), ink(), art=art('lettering', w, h, ppm, text=s, fg=fg, a=a, wear=wear, vert=vert, kind=kind, seed=seed), lie=lie), at, rot)
def pic(fn, w, h, at=(0, 0, 0), rot=0, m=None, ppm=170, lie=False, off=.002, **k): return move(plane(w, h, (0, 0, off) if lie else (0, -off, 0), m or ink(), art=art(fn, w, h, ppm, **k), lie=lie), at, rot)
def bar(a, b, w=.02, t=None, m='body', bevel=0):
    """straight bar with rectangular section between two points"""
    a, b = Vector(a), Vector(b); v = b - a; o = box(w, t or w, v.length, m=m, bevel=bevel); o.matrix_world = Matrix.Translation(a) @ v.to_track_quat('Z', 'Y').to_matrix().to_4x4(); return o
def arcpts(r, a0, a1, n, c=(0, 0), ax='xz', y=0): t = np.radians(np.linspace(a0, a1, n)); q = np.stack([c[0] + r * np.cos(t), c[1] + r * np.sin(t)], 1); return [((u, y, v) if ax == 'xz' else (y, u, v) if ax == 'yz' else (u, v, y)) for u, v in q]
def round_pic(fn, r, at=(0, 0, 0), m=None, ppm=400, n=16, **k):
    """round picture facing -y, at = centre"""
    t = np.arange(n) * TAU / n; o = mesh('round', [(r * math.cos(a), 0, r * math.sin(a)) for a in t], [list(range(n))], [(.5 + .5 * math.cos(a), .5 + .5 * math.sin(a)) for a in t], m or printed()); o.data['art'] = art(fn, 2 * r, 2 * r, ppm, **k); return place(o, at)
def upright(o): """wood grain along the height"""; own(o); l = o.data.uv_layers['uv'].data; q = np.empty(len(l) * 2, np.float32); l.foreach_get('uv', q); l.foreach_set('uv', q.reshape(-1, 2)[:, ::-1].reshape(-1).copy()); return o
def bolt(at, r=.008, rot=(90, 0, 0), m='zinc'): return place(turn([(r, 0), (r, r * .6), (r * .6, r * .9), (0, r * .9)], 6, m=m), at, rot)
def chip(o, seed=0, n=1, size=.07, corners=None):
    """breaks corners off a box-like object (foam)"""
    r = rng(seed); own(o); q = points(o); lo, hi = q.min(0), q.max(0); bm = bmesh.new(); bm.from_mesh(o.data)
    for i in range(n):
        c = np.where(np.array(corners[i] if corners else r.integers(0, 2, 3)), hi, lo); s = np.sign((lo + hi) / 2 - c); k = size * (.6 + r.random() * .8)
        for j in range(3):
            v = s * (.5 + r.random(3)); v /= np.linalg.norm(v); g = bm.verts[:] + bm.edges[:] + bm.faces[:]; e = bmesh.ops.bisect_plane(bm, geom=g, plane_co=Vector(c + s * k * r.random(3) * [.8, .8, .8] * (.5 + .3 * j)), plane_no=Vector(-v), clear_outer=True)['geom_cut']; e = [x for x in e if isinstance(x, bmesh.types.BMEdge) and x.is_valid]
            if e: bmesh.ops.holes_fill(bm, edges=e)
    bm.to_mesh(o.data); bm.free(); boxuv(o); return crisp(o, 25)

# ---------- 1 seats and tables
@shared
def stool(color='#bb4238'):
    """round plastic stool, 0.31 m wide at the feet, 0.45 m high"""
    m = 'plastic:' + color; L = [turn([(.018, .436), (.126, .432), (.1315, .398), (.139, .396), (.1375, .437), (.1325, .447), (.123, .4495), (.112, .4455), (.02, .444), (.018, .436)], 16, m=m)]; v = []; f = []
    for i in range(8):
        a = i * TAU / 8; n = len(v); v += [(math.cos(a + s * w) * r, math.sin(a + s * w) * r, .4462) for r, s, w in ((.045, -1, .2), (.098, -1, .24), (.098, 1, .24), (.045, 1, .2))]; f.append([n, n + 1, n + 2, n + 3])
    L.append(mesh('holes', v, f, None, 'plastic:' + hexk(color, .22))); Z = [0, .2, .33, .385, .404]; rows = []; R = lambda z: .1575 - z * .048
    for z, ha in zip(Z, (15, 19, 24, 33, 45)): s = [(-1, 0), (-.46, 0), (-.3, .0065), (.3, .0065), (.46, 0), (1, 0), (.93, -.02), (-.93, -.02)]; rows.append(np.array([((R(z) + q) * math.cos(rad(ha) * u), (R(z) + q) * math.sin(rad(ha) * u), z) for u, q in s]))
    leg = loft(rows, m, True, False, 30); L += [leg] + [dup(leg, rot=90 * i)[0] for i in range(1, 4)]; move(L[2:], rot=45)
    L.append(turn([(.139, .155), (.146, .155), (.1455, .175), (.139, .175), (.139, .155)], 12, m=m)); return [dirt(weld(L, 'stool'), .3, .12)]
def stool_stack(n=5, color='#bb4238', seed=0):
    """n stools in each other, one object each"""
    r = rng(seed); L = []; x = y = 0
    for i in range(n): L += move(stool(color), (x, y, i * .068), 90 * int(r.integers(4)) + r.normal() * 4); x += r.normal() * .003; y += r.normal() * .003
    return L
@shared
def folding_table(shape='rect', w=1.2, d=.6, h=.74, color='#d9cfb4'):
    """market table with steel edge and crossed folding legs; shape 'round': w = diameter"""
    L = []
    if shape == 'round': r = w / 2; d = w; L += [turn([(0, h - .03), (r - .02, h - .03), (r - .003, h - .031), (r, h - .027), (r, h - .003), (r - .003, h), (r - .014, h), (r - .015, h - .0015)], 32, m='steel'), turn([(r - .0145, h - .0015), (0, h - .0015)], 32, m='satin:' + color)]; w *= .74; d *= .74
    else: L += [loft([rrect(w - 2 * g, d - 2 * g, .02 - g, z) for g, z in ((.004, h - .032), (0, h - .028), (0, h - .003), (.003, h), (.014, h), (.0145, h - .0015))], 'steel', cap1=False), mesh('top', rrect(w - .029, d - .029, .006, h - .0015), [list(range(12))], None, 'satin:' + color)]
    for s, k in ((1, 1), (-1, .92)):
        x = (w / 2 - .09) * k; a, b = -s * (d / 2 - .05), s * (d / 2 - .07); q = lambda k: (b + (a - b) * k, h - .036 + (.05 - h) * k); L.append(tube([(-x, b, h - .036), (-x, *q(.12)), (-x, *q(.5)), (-x, a, .014), (x, a, .014), (x, *q(.5)), (x, *q(.12)), (x, b, h - .036)], .0125, 6, 'zinc', round_=.06)); L.append(tube([(-x, b, h - .045), (x, b, h - .045)], .011, 6, 'zinc')); L += [box(.04, .034, .03, (i * (x - .08), a, 0), 'rubber:#1a1a1a', .004) for i in (-1, 1)]
    for i in (-1, 1): L.append(place(cyl(.011, .05, 8, m='chrome', bevel=0), (i * (w / 2 - .09) * .96 - .025, 0, h * .49), (0, 90, 0)))
    return [dirt(weld(L, 'table'), .35, .15)]
@shared
def plastic_chair(color='#bb4238'):
    """moulded plastic chair with slotted back"""
    m = 'plastic:' + color; W = .2; path = [(-.2, .405, 1), (-.21, .43, 1.02), (-.17, .444, 1.04), (0, .436, 1.02), (.14, .43, .98), (.185, .45, .95), (.2, .5, .94), (.225, .62, .93), (.245, .73, .9), (.252, .79, .84), (.25, .81, .72)]; us = np.linspace(-1, 1, 12); P = np.array([[(u * W * k, y + (.03 * u * u * (z > .46)) * -1, z + (.012 * u * u if z < .46 else 0)) for y, z, k in path] for u in us]); d = np.gradient(P, axis=1); d /= np.linalg.norm(d, axis=2, keepdims=True); n = np.cross(np.broadcast_to(V3(1, 0, 0), d.shape), d); mask = np.ones((11, 10), bool); mask[[2, 4, 6, 8], 6:8] = False; mask[[3, 5, 7], 2:4] = False
    L = [solidgrid(P, P - n * .009, mask, m)]
    for x, y, bx, by in ((-.18, -.18, -.215, -.215), (.18, -.18, .215, -.215), (-.175, .165, -.21, .235), (.175, .165, .21, .235)):
        sx, sy = np.sign(x), np.sign(y); q = lambda cx, cy, k, z: np.array([(cx + a * k, cy + b * k, z) for a, b in ([(0, 0), (-sx * 1, 0), (-sx * 1, -sy * .25), (-sx * .25, -sy * .25), (-sx * .25, -sy * 1), (0, -sy * 1)])])
        rows = [q(bx, by, .038, 0), q((bx + x) / 2, (by + y) / 2, .045, .22), q(x, y, .075, .432)]; rows = rows if sx * sy > 0 else [r[::-1] for r in rows]; L.append(loft(rows, m, True, False, 30))
    for y in (-.175, .16): L.append(box(.35, .012, .05, (0, y, .385), m, .002))
    for x in (-.178, .178): L.append(box(.012, .33, .05, (x, -.005, .385), m, .002))
    return [dirt(weld(L, 'chair'), .3, .15)]

# ---------- 2 containers
@shared
def crate(color='#2a6b9c', kind='fish', full=True):
    """stackable plastic crate: fish 0.6 x 0.4 x 0.2 (solid, ribs and drain slots), veg 0.56 x 0.38 x 0.3 (open lattice), beer 0.42 x 0.33 x 0.3 (full: twelve bottles)"""
    m = 'plastic:' + color; L = []; dk = 'plastic:' + hexk(color, .3)
    if kind == 'fish':
        w, d, h = .6, .4, .2; L.append(tub(w, d, h, .012, .03, .03, m, lip=.012))
        for s in (-1, 1):
            L += [box(.007, .012, h - .045, (x, s * (d / 2 - .009), .012), m, 0) for x in np.linspace(-.24, .24, 9)] + [box(.012, .007, h - .045, (s * (w / 2 - .009), y, .012), m, 0) for y in (-.14, .14)] + [box(w - .06, .013, .008, (0, s * (d / 2 - .008), h * .42), m, 0)]
            L += [plane(.035, .012, (x, -(d / 2 - .0052), h * .62), dk) for x in np.linspace(-.21, .21, 8)] if s < 0 else move([plane(.035, .012, (x, -(d / 2 - .0052), h * .62), dk) for x in np.linspace(-.21, .21, 8)], rot=180); L.append(place(plane(.11, .026, (0, 0, 0), dk), (s * (w / 2 - .001), 0, h - .068), s * 90)); L.append(tube([(s * (w / 2 - .003), y, z) for y, z in ((-.062, h - .072), (.062, h - .072), (.062, h - .036), (-.062, h - .036))], .005, 4, m, True))
    else:
        w, d, h, nx = (.56, .38, .3, 10) if kind == 'veg' else (.42, .33, .29, 7); ny = round(nx * d / w); z1 = h - (.034 if kind == 'veg' else .1); lv = (.035, .125, .21) if kind == 'veg' else (.03, .1)
        def side(l, y, k):
            v = []; f = []; x0 = [(i + .5) / k * (l - .03) - (l - .03) / 2 for i in range(k)]; t = .009; a = (l - .03) / k * .27
            def strip(p, q): n = len(v); v.extend([*p, *q]); f.extend([[n, n + 1, n + 2, n + 3], [n + 7, n + 6, n + 5, n + 4], [n + 1, n + 5, n + 6, n + 2], [n + 4, n, n + 3, n + 7]])
            for x in x0: strip([(x - a, -y, 0), (x + a, -y, 0), (x + a, -y, z1), (x - a, -y, z1)], [(x - a, -y + t, 0), (x + a, -y + t, 0), (x + a, -y + t, z1), (x - a, -y + t, z1)])
            for z in lv: n = len(v); g = -y + .002; v.extend([(-l / 2, g, z), (l / 2, g, z), (l / 2, g, z + .02), (-l / 2, g, z + .02), (-l / 2, g + .006, z), (l / 2, g + .006, z), (l / 2, g + .006, z + .02), (-l / 2, g + .006, z + .02)]); f.extend([[n, n + 1, n + 2, n + 3], [n + 7, n + 6, n + 5, n + 4], [n + 3, n + 2, n + 6, n + 7], [n + 4, n + 5, n + 1, n]])
            return [crisp(mesh('side', v, f, None, m))]
        for a, l, y, k in ((0, w, d / 2, nx), (180, w, d / 2, nx), (90, d, w / 2, ny), (-90, d, w / 2, ny)): L += move(side(l, y, k), rot=a)
        L += [box(w - .02, d - .02, .008, (0, 0, .004), m, 0), loft([rrect(w + g, d + g, .02, z, 1) for g, z in ((-.018, z1), (.0, z1), (.0, h - .024), (.02, h - .023), (.02, h - .003), (.014, h), (-.018, h), (-.018, z1))], m, False, False)]
        L += [box(.024, .024, z1, (sx * (w / 2 - .011), sy * (d / 2 - .011), 0), m, 0) for sx in (-1, 1) for sy in (-1, 1)]
        if kind == 'beer':
            for s in (-1, 1): L += [move(plane(.11, .034, (0, -.0008, h - .078), dk), (s * w / 2, 0, 0), s * 90), move(stencil('永豐冰廠', .26, .062, (0, 0, h - .092), fg='#f1e6cf', a=.95, wear=.2), (0, s * d / 2, 0), 0 if s < 0 else 180)]
            if full: L += [turn([(.036, .1), (.036, .15), (.0155, .205), (.0145, .245)], 7, (x, y, .012), 'gloss:#1f4d2b', 9 * x, 80) for x in np.linspace(-.145, .145, 4) for y in (-.098, 0, .098)] + [turn([(.0172, .238), (.0165, .262), (0, .264)], 7, (x, y, .012), 'satin:#d9b24a') for x in np.linspace(-.145, .145, 4) for y in (-.098, 0, .098)]
    return [dirt(weld(L, 'crate'), .45, .12)]
KIND = dict(beer=('#1f4d2b', [(0, 0), (.034, 0), (.036, .004), (.036, .15), (.03, .175), (.0155, .205), (.0135, .25), (.0145, .252), (.0145, .262), (.013, .264)], '#e9e2cc', '#c9a13a'), soy=('#24130c', [(0, 0), (.03, 0), (.032, .004), (.032, .14), (.024, .165), (.012, .185), (.012, .205)], '#c9382c', '#c9382c'), chili=('#b3261a', [(0, 0), (.026, 0), (.028, .004), (.028, .11), (.02, .125), (.018, .13)], '#efe3c0', '#2f7a3f'), oil=('#c98f2a', [(0, 0), (.038, 0), (.04, .005), (.04, .17), (.03, .2), (.016, .215), (.016, .225)], '#f0ead8', '#c9382c'), wine=('#3a1a10', [(0, 0), (.032, 0), (.034, .004), (.034, .17), (.026, .2), (.014, .22), (.0125, .275), (.0135, .29)], '#b8322a', '#d9b24a'))
@shared
def bottle(kind='beer', short=False):
    """beer, soy, chili, oil, wine; short: without the hidden lower part (standing in a crate)"""
    c, p, lab, cap = KIND[kind]; p = p[3:] if short else p; p = ([(p[0][0], .1)] + p) if short else p; t = p[-1]; z = [q[1] for q in KIND[kind][1]]; n = 8 if short else 10; L = [turn(p, n, m='gloss:' + c, angle=70), turn([(t[0] + .0025, t[1] - .012), (t[0] + .003, t[1]), (t[0], t[1] + .006), (0, t[1] + .007)], n, m='satin:' + cap)]
    if not short: r = max(q[0] for q in p) + .0006; L.append(turn([(r, z[3] * .3), (r, z[3] * .86)], n, m='satin:' + lab, angle=70)); L.append(turn([(r + .0004, z[3] * .5), (r + .0004, z[3] * .66)], n, m='satin:' + cap, angle=70))
    return [weld(L, 'bottle')]
def bottles(n=6, seed=0, kinds=('beer', 'beer', 'soy', 'chili', 'wine')):
    """a loose group of standing bottles, one object each"""
    r = rng(seed); L = []; c = max(1, round(math.sqrt(n * 1.6)))
    for i in range(n): L += move(bottle(kinds[int(r.integers(len(kinds)))]), ((i % c - (c - 1) / 2) * .1 + r.uniform(-.012, .012), (i // c) * .1 + r.uniform(-.012, .012), 0), r.uniform(0, 360))
    return L
@shared
def can(color='#b8322a', kind='drink'):
    """drink can or food tin ('tin')"""
    r, h = (.033, .12) if kind == 'drink' else (.05, .11); m = 'satin:' + color; return [weld([turn([(0, .003), (r * .8, 0), (r, .008)] if kind == 'drink' else [(0, .001), (r, 0)], 12, m='chrome'), turn([(r, .008 if kind == 'drink' else 0), (r, h - .012)], 12, m=m, angle=70), turn([(r + .0004, h * .3), (r + .0004, h * .62)], 12, m='satin:#efe6cf', angle=70), turn([(r, h - .012), (r * .82, h), (r * .78, h - .003), (0, h - .003)], 12, m='chrome')], 'can')]
def cans(n=6, seed=0, kind='drink'):
    r = rng(seed); L = []; C = ['#b8322a', '#2c5aa0', '#d9a62e', '#3f7a4a', '#d8d4c8']
    for i in range(n): L += move(can(C[int(r.integers(5))], kind), ((i % 4 - 1.5) * .085 + r.uniform(-.008, .008), i // 4 * .085 + r.uniform(-.008, .008), 0), r.uniform(0, 360))
    return L
def heap(w, d, h, seed=0, n=12, m='gloss:#dfeaf0', rough=.02, z=0, edge=.3, flat=True):
    """rounded pile with a rough surface: ice, soil"""
    r = rng(seed); nx, ny = n, max(4, round(n * d / w)); x, y = np.meshgrid(np.linspace(-1, 1, nx + 1), np.linspace(-1, 1, ny + 1), indexing='ij'); e = np.minimum(1, (1 - np.maximum(np.abs(x), np.abs(y))) / edge); e = e * (2 - e); inner = (np.abs(x) < 1) & (np.abs(y) < 1); P = np.stack([x * w / 2 + r.uniform(-.3, .3, x.shape) * w / nx * inner, y * d / 2 + r.uniform(-.3, .3, x.shape) * d / ny * inner, z + h * e * (.75 + .25 * wob(np.stack([x.ravel(), y.ravel(), x.ravel() * 0], 1), seed, 3).reshape(x.shape)) + r.uniform(-rough, rough, x.shape) * inner], 2); return surf(P, m, angle=5 if flat else 60)
@shared
def foam_box(text='', open=False, fill=None, seed=0, w=.56, d=.38, h=.3, color='#2b6b8f'):
    """styrofoam box with lid, tape, print; seed: which corners are broken and which text (text = own text); fill (opens it): 'ice', 'scallion'"""
    r = rng(seed + 11); s = text or ['順發魚行', '活鮮直送', '小心輕放', '永豐冰廠', '產地直送', '保冷專用'][seed % 6]; m = 'foam:#f1f1ec'; L = []; hb = h - .045; open = bool(open or fill)
    b = tub(w, d, hb if not open else h - .03, .032, .022, .02, m, floor_=.03) if open else loft([rrect(w - .02 - g, d - .02 - g, .02, z) for g, z in ((.012, 0), (0, .006), (-.02, hb))], m, cap1=False); k = int(r.integers(0, 3)) if not open else 1
    if k: b = chip(b, seed, k, .05, [(int(r.integers(2)), int(r.integers(2)), int(open or 0)) for _ in range(k)])
    L.append(b)
    if not open:
        l = loft([rrect(w + .008 - 2 * g, d + .008 - 2 * g, .022, z) for g, z in ((.003, hb), (0, hb + .004), (0, h - .006), (.006, h))], m); l = chip(l, seed + 5, 1, .05, [(int(r.integers(2)), int(r.integers(2)), 1)]) if r.random() < .6 else l; L.append(l); y = d / 2 + .0052; x = r.uniform(-.04, .04); t = 'gloss:#c7a672'
        L.append(place(surf(np.array([[(u, q, z) for q, z in ((-y, h * .52), (-y, h - .006), (-y + .006, h + .0012), (y - .006, h + .0012), (y, h - .006), (y, h * .52))] for u in (-.024, .024)]), t, angle=30), (x, 0, 0)))
    f = lambda q: stencil(s, w * .62, .11, (0, -q, h * .28), fg=color, seed=seed); q = d / 2 - .0055; L.append(f(q)); L.append(move([f(q)], rot=180)[0]); L.append(move([stencil('生鮮', .16, .1, (0, -(w / 2 - .0055), h * .28), fg=color, seed=seed)], rot=90)[0])
    if fill == 'ice': L.append(heap(w - .055, d - .055, .07, seed, 11, z=h - .09, rough=.012, edge=.5))
    if fill == 'scallion': L.append(heap(w - .055, d - .055, .03, seed, 6, 'matte:#3a2a1c', .006, h - .08, flat=False)); L += scallions(w - .12, d - .12, 26, seed, h - .065)
    return [dirt(weld(L, 'foam_box'), .32, .1, seed, all_=.1)]
@shared
def carton(w=.45, d=.34, h=.3, text='', seed=0, open=False):
    """cardboard box with tape, print and seams; open: flaps up"""
    s = text or ['免洗餐具', '紙杯', '冷凍雞塊', '衛生紙', '胡椒鹽', '竹籤'][seed % 6]; r = rng(seed); m = 'cardboard:#fff6ea'; L = []; y = d / 2; bulge = lambda p: p + np.stack([np.sign(p[:, 0]) * .004 * np.cos(p[:, 1] / d * 3), np.sign(p[:, 1]) * .005 * np.cos(p[:, 0] / w * 3), 0 * p[:, 2]], 1)
    if open:
        L.append(tub(w, d, h, .005, .004, 0, m, 1))
        for l, q, a, k in ((w, y, 0, 1), (w, y, 180, .8), (d, w / 2, 90, 1), (d, w / 2, -90, .7)): t = rad(r.uniform(20, 75)); L += move([place(box(l - .006, .004, .15 * k, m=m, bevel=0), (0, -q, h - .002), (math.degrees(t), 0, 0))], rot=a)
    else: L += [bend(box(w, d, h, m=m, bevel=.004), bulge), plane(w - .01, .003, (0, 0, h + .0006), 'cardboard:#6a6058', lie=True), surf(np.array([[(q, u, z) for q, z in ((w / 2 + .001, h - .08), (w / 2 + .001, h), (w / 2, h + .0014), (-w / 2, h + .0014), (-w / 2 - .001, h), (-w / 2 - .001, h - .08))] for u in (-.025, .025)]), 'gloss:#b98d55', angle=30)]
    c = ['#7a2f22', '#2f4a6a', '#3b3126', '#7a2f22'][seed % 4]; f = lambda: [stencil(s, w * .7, h * .3, (0, -y - .004, h * .42), fg=c, seed=seed, wear=.2), stencil('易碎 請勿重壓', w * .5, h * .11, (0, -y - .004, h * .16), fg=c, kind='text', wear=.2)]; L += f() + move(f(), rot=180); L.append(move([stencil(s, d * .6, h * .22, (0, -w / 2 - .003, h * .4), fg=c, seed=seed, wear=.2)], rot=90)[0]); L.append(move([stencil(s, d * .6, h * .22, (0, -w / 2 - .003, h * .4), fg=c, seed=seed, wear=.2)], rot=-90)[0])
    return [dirt(weld(L, 'carton'), .3, .08, seed)]
def carton_stack(n=5, seed=0):
    """n cartons of three sizes on two piles, one object each"""
    r = rng(seed); L = []; H = [0, 0]; Z = [(.45, .34, .3), (.5, .36, .24), (.4, .32, .34)]
    for i in range(n): k = 0 if H[0] <= H[1] + .1 else 1; w, d, h = Z[int(r.integers(3))]; L += move(carton(w, d, h, seed=int(r.integers(6)), open=i == n - 1 and r.random() < .5), ((k - .5) * .53 + r.uniform(-.02, .02), r.uniform(-.02, .03), H[k]), r.normal() * 5); H[k] += h + .001
    return L
@shared
def basket(color='#3f8a5a', r=.19, h=.12):
    """round plastic colander"""
    m = 'plastic:' + color; n = 18; dk = 'plastic:' + hexk(color, .25); b = r * .74; v = []; f = []; L = [turn([(0, .003), (b, 0), (b + .006, h * .16)], n, m=m, angle=50), turn([(b, h * .16), (b - .005, .005), (0, .006)], n, m=m, angle=50), turn([(r * .885, h * .5), (r * .9, h * .5), (r * .915, h * .6), (r * .9, h * .6), (r * .885, h * .5)], n, m=m), turn([(r - .008, h - .02), (r - .001, h - .02), (r + .012, h - .006), (r + .012, h + .003), (r - .004, h + .004), (r - .008, h - .02)], n, m=m)]
    for i in range(26):
        t = i * TAU / 26; e = .07; q = lambda s, a, z, g: v.append((math.cos(t + s * e) * (a - g), math.sin(t + s * e) * (a - g), z)); N = len(v)
        for g in (0, .004): q(-1, b + .003, h * .12, g); q(1, b + .003, h * .12, g); q(1, r - .001, h - .012, g); q(-1, r - .001, h - .012, g)
        f += [[N, N + 1, N + 2, N + 3], [N + 7, N + 6, N + 5, N + 4], [N + 1, N + 5, N + 6, N + 2], [N + 4, N, N + 3, N + 7]]
    for q, k in ((.045, 6), (.095, 12)):
        for i in range(k): t = i * TAU / k; N = len(v); v += [(math.cos(t + s) * (q + e), math.sin(t + s) * (q + e), .0072) for e, s in ((-.014, -.1), (.014, -.1), (.014, .1), (-.014, .1))]
    o = mesh('ribs', v[:208], f, None, m); w = v[208:]; return [weld(L + [o, mesh('holes', w, [[i, i + 1, i + 2, i + 3] for i in range(0, len(w), 4)], None, dk)], 'basket')]
@shared
def bucket(color='#2f6fb0', r=.15, h=.28, water=False):
    m = 'plastic:' + color; b = r * .74; L = [turn([(0, .008), (b - .008, .008), (b - .004, 0), (b + .001, .002), (r - .012, h - .06), (r - .003, h - .056), (r - .008, h - .044), (r - .003, h - .014), (r + .009, h - .012), (r + .008, h), (r - .002, h), (r - .012, h - .04), (r - .018, h - .06), (b - .006, .014), (0, .014)], 16, m=m)]
    for s in (-1, 1): L.append(box(.03, .016, .035, (s * (r + .004), 0, h - .04), m, 0))
    t = np.linspace(0, math.pi, 9); L.append(tube([(math.cos(q) * (r + .01), -math.sin(q) * (r + .035), h - .022 + math.sin(q) * .012) for q in t], .003, 4, 'zinc'))
    if water: L.append(turn([(r - .02, h * .7), (0, h * .7)], 20, m='smoked:#39505a'))
    return [dirt(weld(L, 'bucket'), .35, .08)]
@shared
def barrel(color='#1f5fae', lid=True):
    """blue plastic drum 0.58 x 0.92 m"""
    R = .29; m = 'plastic:' + color; p = [(0, .02), (.24, .02), (.262, 0), (.278, .012), (R - .006, .05)]
    for z in (.27, .6): p += [(R, z - .03), (R - .013, z - .01), (R - .013, z + .01), (R, z + .03)]
    p += [(R - .003, .82), (R - .028, .852), (R - .024, .87), (R - .003, .876), (R - .003, .905), (R - .012, .92), (R - .03, .92), (R - .04, .895), (0, .89)] if lid else [(R - .004, .86), (R + .004, .87), (R + .004, .9), (R - .004, .905), (R - .02, .9), (R - .026, .03), (0, .03)]; L = [turn(p, 20, m=m, angle=50)]
    if lid: L += [cyl(.034, .014, 10, (.16, 0, .886), 'plastic:#e8e4d8', .003), cyl(.022, .012, 8, (-.17, .03, .886), 'plastic:#e8e4d8', .003)]
    else: L.append(turn([(R - .024, .7), (0, .7)], 24, m='smoked:#2a3b3f'))
    a = np.radians(np.linspace(-122, -58, 7)); L.append(lay(np.array([[((R + .0035) * math.cos(t), (R + .0035) * math.sin(t), z) for z in (.36, .51)] for t in a]), ink(), art('lettering', .32, .15, 280, text='清洗用水', fg='#e8e4d8', a=.8, wear=.5, seed=3))); return [dirt(weld(L, 'barrel'), .5, .2)]
@shared
def gas_cylinder(color='#8f9c8c', text='和興瓦斯', hose=False):
    """household gas bottle 20 kg: 0.32 x 0.74 m, foot ring, weld seam, guard with openings, brass valve"""
    R = .158; m = 'painted:' + color; dome = lambda z0, s, k: [(R * math.cos(rad(a)), z0 + s * .1 * math.sin(rad(a))) for a in k]; L = [turn(dome(.135, -1, (60, 35, 12)) + [(R, .15), (R, .343), (R + .004, .347), (R + .004, .356), (R, .36), (R, .5)] + dome(.51, 1, (18, 42, 66, 90)), 20, m=m, angle=50), turn([(.122, .075), (.122, 0), (.132, 0), (.128, .1)], 16, m=m)]
    n = 18; a = np.arange(n) * TAU / n + .13; zs = [.585, .605, .675, .7]; g = lambda r: np.array([[(r * math.cos(t), r * math.sin(t), z) for z in zs] for t in a]); M = np.ones((n, 3), bool); M[[2, 3, 4, 7, 8, 9, 14, 15], 1] = False; M[[12, 13], 1:] = False; L.append(solidgrid(g(.104), g(.099), M, m, True, 40)); L.append(tube([(.1015 * math.cos(t), .1015 * math.sin(t), .702) for t in np.linspace(a[14] - .01, a[12] + TAU + .01, 17)], .006, 4, m))
    L += [turn([(.028, .6), (.028, .618), (.018, .622), (.018, .655), (.012, .66), (0, .66)], 10, m='brass'), place(cyl(.012, .05, 8, m='brass', bevel=.002), (0, -.012, .64), (90, 0, 0)), cyl(.006, .02, 6, (0, 0, .655), 'brass', 0), turn([(0, .672), (.032, .672), (.032, .686), (0, .688)], 8, m='plastic:#b8281e')]
    t = np.radians(np.linspace(-140, -40, 9)); L += [lay(np.array([[((R + .002) * math.cos(q), (R + .002) * math.sin(q), z) for z in (.385, .495)] for q in t]), ink(), art('lettering', .26, .11, 330, text=text, fg='#c0281e', a=.9, wear=.35, seed=2)), lay(np.array([[((R + .002) * math.cos(q), (R + .002) * math.sin(q), z) for z in (.24, .3)] for q in t[1:-1]]), ink(), art('lettering', .2, .06, 330, text='20公斤 0800-000-119', fg='#e9e6da', a=.85, wear=.4, kind='text', seed=4))]
    if hose: L += [place(turn([(0, 0), (.03, 0), (.036, .006), (.036, .016), (.024, .022), (0, .024)], 12, m='satin:#b9bcb8'), (0, -.075, .628)), tube([(0, -.05, .64), (0, -.13, .64), (.03, -.2, .6), (.1, -.24, .4), (.16, -.2, .15), (.2, -.1, .012), (.3, .1, .012)], .008, 5, 'rubber:#c9602a', round_=.08)]
    return [dirt(weld(L, 'gas'), .5, .16, c='#6b4a30')]
@shared
def trash_bag(color='#15171a', seed=0, scale=1.0):
    """full knotted bag, about 0.5 m wide"""
    r = rng(seed + 3); n, k = 24, 11; a = np.arange(n) * TAU / n; ph = r.uniform(0, TAU, 6); amp = r.uniform(.6, 1.2, 6); t = np.linspace(0, 1, k); H = r.uniform(.36, .44); W = r.uniform(.23, .27); prof = np.interp(t, [0, .06, .2, .42, .62, .78, .88, .94, 1], [.0, .72, .97, 1.0, .84, .5, .22, .1, .085]); z = np.interp(t, [0, .06, .2, .42, .62, .78, .88, .94, 1], [0, 0, .12, .4, .66, .83, .91, .95, 1]) * H; P = np.zeros((n, k, 3))
    for j in range(k): lump = .07 * amp[0] * np.sin(2 * a + ph[0] + t[j] * 2) + .05 * amp[1] * np.sin(3 * a + ph[1] - t[j] * 4) + .035 * np.sin(5 * a + ph[2] + t[j] * 6); fold = (.05 + .3 * max(0, t[j] - .35)) * np.abs(np.sin(6 * a + ph[3] + 1.1 * np.sin(2 * a + ph[4]) + t[j] * 1.5)); q = W * prof[j] * (1 + lump - fold); P[:, j] = np.stack([q * np.cos(a) + .03 * t[j] * amp[4], q * np.sin(a) * .92, np.full(n, z[j]) + (.012 * np.sin(3 * a + ph[5]) * t[j] * (1 - t[j]) * 4)], 1)
    g = np.stack([np.sin(t[None] * 40 + a[:, None] * 3 + ph[1]), np.cos(t[None] * 33 + a[:, None] * 7), np.sin(a[:, None] * 11 + t[None] * 25)], 2) * .011 + r.normal(0, .006, P.shape); P[:, 2:-2] += g[:, 2:-2]; P[:, 1] += g[:, 1] * [1, 1, 0]; m = 'gloss:' + color; L = [surf(P, m, True, angle=40)]; top = P[:, -1].mean(0); L.append(turn([(.018, -.012), (.03, -.004), (.03, .01), (.016, .018)], 8, tuple(top), m, angle=80))
    k = 14; b = np.arange(k) * TAU / k; E = lambda e: np.stack([np.stack([(R + e) * (1 + w * np.cos(b * 7)) * np.cos(b) + dx, (R + e) * (1 + w * np.cos(b * 7)) * np.sin(b) * .8 + dy, z + w * .05 * np.sin(b * 3 + ph[0])], 1) for R, z, w, dx, dy in ((.016, .012, .1, 0, 0), (.03, .045, .35, .008, 0), (.05, .085, .45, .02, .01), (.072, .108, .4, .034, .018))], 1) + top; t = surf(E(0), m, True, angle=26); L += [t, back(t)]
    o = weld(L, 'bag'); return [bend(o, lambda p: p * scale)] if scale != 1 else [o]
@shared
def trash_can(color='#446f54', seed=0):
    """wheeled bin, 0.5 x 0.55 x 0.95 m"""
    m = 'plastic:' + color; q = lambda w, d, y, z, r=.04: rrect(w, d, r, z) + V3(0, y, 0); L = [loft([q(.38, .4, 0, .03), q(.39, .41, 0, .04), q(.43, .46, -.01, .5), q(.465, .5, -.02, .84), q(.5, .54, -.02, .845), q(.5, .54, -.02, .875)], m, cap1=False), loft([q(.505, .56, -.02, .872), q(.51, .565, -.02, .88), q(.5, .55, -.02, .91), q(.36, .4, -.01, .94), q(.34, .38, -.01, .942)], m)]
    for s in (-1, 1): L += [place(turn([(0, 0), (.03, 0), (.032, .008), (.085, .004), (.095, .01), (.095, .034), (.085, .04), (0, .04)], 16, m='rubber:#2a2a2a'), (s * .205 + (.02 if s > 0 else .02), .19, .096), (0, 90, 0)) if s > 0 else place(turn([(0, 0), (.03, 0), (.032, .008), (.085, .004), (.095, .01), (.095, .034), (.085, .04), (0, .04)], 16, m='rubber:#2a2a2a'), (-.225, .19, .096), (0, 90, 0)), box(.03, .06, .03, (s * .17, .27, .86), m, .006)]
    L += [tube([(-.2, .29, .875), (.2, .29, .875)], .014, 8, m), place(cyl(.01, .44, 8, m='zinc', bevel=0), (-.22, .19, .096), (0, 90, 0)), stencil('請做好分類', .3, .09, (0, -.255, .56), fg='#eae6d8', seed=seed)]; [L.append(box(.012, .02, .4, (x, -.216, .22), m, .003)) for x in (-.12, .12)]
    bend(L[-3], lambda p: p + V3(0, .02, 0) * ((.62 - p[:, 2:]) / .1)); return [dirt(weld(L, 'bin'), .5, .2, seed)]
@shared
def pallet(w=1.1, d=.9, seed=0):
    r = rng(seed); L = []; c = lambda: 'wood:' + hexk('#e8dfd0', r.uniform(.72, 1))
    for i in range(7): o = box(w, .095, .018, (r.uniform(-.006, .006), (i - 3) * (d - .1) / 6, .112), c(), .003); L.append(o)
    for i in range(3): L += [box(.095, d - .01, .018, ((i - 1) * (w / 2 - .055), 0, .094), c(), 0), box(.095, d - .02, .016, ((i - 1) * (w / 2 - .055), 0, 0), c(), .003)] + [box(.09, .1, .078, ((i - 1) * (w / 2 - .055), (j - 1) * (d / 2 - .06), .016), c(), .003) for j in range(3)]
    return [dirt(weld(L, 'pallet'), .4, .1, seed)]
@shared
def hand_truck(color='#2f6b9a'):
    """two-wheeled sack truck, leaning back a little"""
    m = 'painted:' + color; L = []; W = .19
    L.append(tube([(-W, 0, .06), (-W, 0, .85), (-W, .05, 1.06), (-W, .15, 1.16), (W, .15, 1.16), (W, .05, 1.06), (W, 0, .85), (W, 0, .06)], .014, 6, m, round_=.07)); [L.append(tube([(-W, 0, z), (W, 0, z)], .01, 5, m)) for z in (.2, .42, .64, .86)]; L += [tube([(x, .004, .1), (x, .004, .86)], .008, 5, m) for x in (-.065, .065)]; L += [box(.44, .24, .006, (0, -.11, .02), m, .002), box(.44, .006, .08, (0, .008, .02), m, .002)]
    for s in (-1, 1): L += [place(turn([(0, 0), (.05, 0), (.07, .012), (.076, .003), (.1, .002), (.112, .014), (.112, .036), (.1, .048), (.076, .047), (.07, .038), (.05, .05), (0, .05)], 14, m='rubber:#1d1d1e', angle=40), (s * .245 - .025, .13, .112), (0, 90, 0)), place(turn([(.056, .049), (.05, .056), (0, .058)], 10, m='zinc'), (s * .245 - .025 * s, .13, .112), (0, 90 * s, 0)), tube([(s * W, 0, .3), (s * W, .13, .112), (s * W, 0, .07)], .009, 6, m), tube([(s * W, .125, 1.16), (s * W, .15, 1.16)], .018, 8, 'rubber:#1d1d1e')]
    L.append(place(cyl(.008, .5, 8, m='zinc', bevel=0), (-.25, .13, .112), (0, 90, 0))); o = weld(L, 'truck'); return [dirt(o, .4, .2)]
@shared
def water_jug(color='#6fb0d8'):
    """20 litre drinking water bottle"""
    p = [(0, .012), (.112, 0), (.132, .012), (.134, .1), (.127, .115), (.134, .13), (.134, .21), (.127, .225), (.134, .24), (.134, .32), (.122, .355), (.09, .39), (.03, .42), (.03, .457)]; return [weld([turn(p, 16, m='gloss:' + color, angle=50), turn([(.033, .45), (.034, .482), (0, .486)], 10, m='plastic:#e9ecee'), turn([(.1347, .15), (.1347, .2)], 16, m='satin:#f0f0ea', angle=60), turn([(.135, .165), (.135, .185)], 16, m='satin:#2f6fb0', angle=60)], 'jug')]

# ---------- 3 facade. Back at y = 0
def shutter(w=3.2, h=2.6, color='#8fa69b', text='打烊', seed=0, house=.45):
    """roller shutter for an opening w x h: {'panel': [...], 'frame': [...]}. The curtain is shut, lower edge at z = 0, tagged role='panel'; rails and housing (h - 0.05 .. h - 0.05 + house) stand in front of it. Front of the rails at y = 0, the opening goes back in +y"""
    r = rng(seed); m = 'painted:' + color; pitch = .092; k = round((h - .06) / pitch); pr = [(0, .012), (.17, -.003), (.7, -.004), (.92, .012)]; zz = np.array([(.06 + (i + a) * (h - .06) / k, y + .055) for i in range(k) for a, y in pr] + [(h, .067)]); P = lambda xs, off=0: np.array([[(x, y - off, z) for z, y in zz] for x in xs]); W = w - .02; dent = lambda p: p + np.stack([p[:, 0] * 0, sum(.022 * np.exp(-((p[:, 0] - a) / .28) ** 2 - ((p[:, 2] - b) / .2) ** 2) for a, b in zip(r.uniform(-w * .4, w * .4, 3), r.uniform(.3, 1.4, 3))), p[:, 0] * 0], 1)
    cur = bend(surf(P(np.linspace(-W / 2, W / 2, 7)), m, angle=50), dent); dirt(cur, .5, .3, seed, all_=.22); L = [cur]
    if text: # painted over the slats
        tw = min(w * .7, .84 * len(text)); th = tw / len(text) * 1.02; a, b = h * .5 - th / 2, h * .5 + th / 2; sel = np.where((zz[:, 0] >= a) & (zz[:, 0] <= b))[0]; G = points(cur).reshape(7, -1, 3)[:, sel]; gx = G[:, 0, 0]; tx = np.r_[-tw / 2, gx[np.abs(gx) < tw / 2 - .01], tw / 2]; q = np.stack([np.stack([np.interp(tx, gx, G[:, i, k]) for k in range(3)], 1) for i in range(len(sel))], 1) - V3(0, .005, 0); o = surf(q, ink(), uv=(0, 0, 1, 1), angle=50); uv = o.data.uv_layers['uv'].data; z = (points(o)[:, 2] - zz[sel[0], 0]) / (zz[sel[-1], 0] - zz[sel[0], 0]); e = points(o)[:, 0] / tw + .5; [setattr(uv[l.index], 'uv', (e[l.vertex_index], z[l.vertex_index])) for l in o.data.loops]; o.data['art'] = art('lettering', tw, th, 170, text=text, fg='#b8463a' if hexk(color)[1] > '5' else '#e6dcc4', a=.95, wear=.3, seed=seed); L.append(o)
    L += [dirt(weld([extrude([(-W / 2, 0), (W / 2, 0), (W / 2, .066), (-W / 2, .066)], .032, (0, .034, 0), 'zinc', .004), box(W, .05, .012, (0, .045, 0), 'zinc', .003), box(W, .036, .018, (0, .05, -.002), 'rubber:#1a1a1a', .003)] + [tube([(x - .07, .034, .036), (x - .07, .006, .036), (x + .07, .006, .036), (x + .07, .034, .036)], .007, 6, 'chrome', round_=.012) for x in (-w * .28, w * .28)] + [box(.07, .014, .05, (0, .022, .012), 'steel', .003), place(cyl(.012, .008, 8, m='brass', bevel=0), (0, .023, .037), (90, 0, 0))], 'bar'), .35, .1)]; tag(L, role='panel'); F = []
    for s in (-1, 1): F.append(move(extrude([(-.055, 0), (.055, 0), (.055, h + .02), (-.055, h + .02)], .016, (0, 0, 0), 'zinc', .003), (s * (w / 2 + .025), 0, 0))); F += [box(.016, .11, h, (s * (w / 2 + .072), .002, 0), 'zinc', .002), box(.05, .02, h, (s * (w / 2 + .045), .085, 0), 'zinc', 0)] + [bolt((s * (w / 2 + .05), 0, z), .009) for z in np.linspace(.2, h - .3, 4)]
    z = h - .05; b = loft([np.array([(x, y, q) for y, q in ((-.05, z), (.36, z), (.36, z + house), (.04, z + house), (-.05, z + house - .1))]) for x in (-w / 2 - .1, w / 2 + .1)], 'painted:' + hexk(color, .72), angle=20); F += [b, box(w + .2, .012, .03, (0, -.052, z), 'zinc', .002), box(w + .2, .4, .012, (0, .155, z - .002), 'dark', 0)] + [box(.02, .012, house - .1, (x, -.053, z), 'painted:' + hexk(color, .62), .002) for x in np.linspace(-w / 2 - .09, w / 2 + .09, 4)] + [bolt((x, -.058, z + .015), .008) for x in np.linspace(-w / 2, w / 2, 7)]
    return dict(panel=L, frame=[dirt(weld(F, 'shutter_frame'), .5, .25, seed)])
def _lines(L, r, m): return [tube(p, r, 4, m, c) for p, c in L]
def grille(w, h, variant=0, m='painted:#3f6f5a', y=0):
    """the iron pattern alone, middle of the lower edge at the origin"""
    L = []; a, b = w / 2, h; v = lambda x, z0=.017, z1=h - .017: L.append(([(x, y, z0), (x, y, z1)], False)); hz = lambda z, x0=-a + .017, x1=a - .017: L.append(([(x0, y, z), (x1, y, z)], False)) # ends outside the frame: a point inside it would be baked black
    if variant == 0:
        n = max(2, round(w / .3)); k = max(2, round(h / .36)); cw, ch = w / n, h / k
        for i in range(n):
            for j in range(k): x, z = -a + (i + .5) * cw, (j + .5) * ch; L.append(([(x, y, z - ch / 2), (x + cw / 2, y, z), (x, y, z + ch / 2), (x - cw / 2, y, z)], True)); L.append(([(x, y - .001, z - ch * .22), (x + cw * .22, y, z), (x, y, z + ch * .22), (x - cw * .22, y, z)], True))
        for i in range(1, n): v(-a + i * cw)
    elif variant == 1:
        n = max(3, round(w / .2)); k = max(1, round(h / .6))
        for i in range(n): x = -a + (i + .5) * w / n; L.append(([(x + math.sin(t * TAU * k) * w / n * .42, y, .017 + t * (h - .034)) for t in np.linspace(0, 1, 8 * k + 1)], False))
        for i in range(1, n): v(-a + i * w / n)
        hz(h * .33); hz(h * .67)
    elif variant == 2:
        R = min(w, h) * .3; c = h / 2; L.append(([(R * math.cos(t), y, c + R * math.sin(t)) for t in np.arange(16) * TAU / 16], True)); L.append(([(R * .2 * math.cos(t), y, c + R * .2 * math.sin(t)) for t in np.arange(8) * TAU / 8], True))
        for i in range(6): t = rad(60 * i + 30); u, q = V3(math.cos(t), math.sin(t)), V3(-math.sin(t), math.cos(t)); L.append(([(p[0], y, c + p[1]) for p in (u * R * s + q * R * k for s, k in ((.2, 0), (.42, .17), (.68, .21), (.9, .1), (.98, 0), (.9, -.1), (.68, -.21), (.42, -.17)))], True))
        for s in (-1, 1): hz(c, R * s, a * s); L.append(([(0, y, c + s * R), (0, y, c + s * h / 2)], False)); v(s * R); [L.append(([(s * a + math.cos(t) * R * .62 * -s, y, (h if e > 0 else 0) - e * math.sin(t) * R * .62) for t in np.linspace(0, math.pi / 2, 6)], False)) for e in (-1, 1)]
        [v(x) for x in np.arange(R + .13, a - .04, .13)]; [v(-x) for x in np.arange(R + .13, a - .04, .13)]
    else:
        n = max(3, round(w / .11)); [v(-a + i * w / n) for i in range(1, n)]; hz(h * .3); hz(h * .7)
    return _lines(L, .0072, m) + [box(w + .03, .008, .03, (0, y, z), m, 0) for z in (-.015, h - .015)] + [box(.03, .008, h, (x, y, 0), m, 0) for x in (-a, a)]
@shared
def window_grille(w=1.2, h=1.2, lit=0, color='#3f6f5a', variant=0, seed=0, tone='warm'):
    """sliding aluminium window with an old iron grille; variant 0 diamonds, 1 waves, 2 flower, 3 bars; lit: warm, cold or tv room behind. Middle of the lower edge at the origin, sticks out 0.17"""
    al = 'satin:#a4aaa8'; L = [box(w + .06, .07, .04, (0, -.035, h - .02), al, .004), box(w + .1, .1, .03, (0, -.05, -.025), al, .004)] + [box(.04, .07, h, (s * (w / 2 + .01), -.035, 0), al, .004) for s in (-1, 1)]; o = .5 + (seed % 3) * .04
    if lit: L.append(plane(w, h, (0, -.012, 0), printed(1.15), art=art('lit_room', w, h, 130, seed=seed, tone=tone)))
    else: L.append(plane(w, h, (0, -.006, 0), 'smoked:#39454a') if seed % 2 else pic('lit_room', w, h, (0, -.006, 0), m=printed(), ppm=60, seed=seed, tone='tv'))
    for x0, x1, y in ((-w / 2, -w / 2 + w * o + .03, -.03), (-w / 2 + w * o - .01, w / 2, -.05)): c = (x0 + x1) / 2; W = x1 - x0; L += [box(W, .018, .035, (c, y, 0), al, 0), box(W, .018, .035, (c, y, h - .05), al, 0), box(.032, .018, h - .03, (x0 + .016, y, .01), al, 0), box(.032, .018, h - .03, (x1 - .016, y, .01), al, 0), plane(W - .06, h - .08, (c, y - .001, .035), 'glass')]
    m = 'painted:' + color; g = grille(w + .1, h + .06, variant, m, -.15); move(g, (0, 0, -.03)); L += g + [box(.012, .15, .02, (x, -.075, z), m, 0) for x in (-w / 2 - .05, w / 2 + .05) for z in (.04, h - .06)]; return split(L, 'window', lambda o: dye(o, lambda p: 1 - (.35 * np.clip(wob(p, seed, 14), 0, 1) * np.exp(-np.maximum(p[:, 2], 0) / .3))[:, None] * V3(.7, .9, 1) * (p[:, 1:2] < -.02)))
@shared
def window_cage(w=1.8, h=1.4, d=.5, color='#c9ccc6', seed=0, stuff=True):
    """protruding cage of steel bars with a sheet roof; pots and boxes inside. Lowest edge at z = 0, put it in front of a window"""
    r = rng(seed); m = 'painted:' + color; L = []; a = w / 2; hr = h - .06; bars = []
    for z in (.0, h * .42, hr): bars.append([(-a, -.01, z + .012), (-a, -d, z + .012), (a, -d, z + .012), (a, -.01, z + .012)])
    L += [tube(p, .013, 4, m) for p in bars] + [tube([(x, -d, .012), (x, -d, hr)], .007, 4, m, caps=False) for x in np.linspace(-a, a, round(w / .12) + 1)] + [tube([(s * a, -y, .012), (s * a, -y, hr)], .007, 4, m, caps=False) for s in (-1, 1) for y in (.02, .17, .33)] + [box(w, .035, .008, (0, -y, .016), m, 0) for y in np.linspace(.05, d - .03, 6)] + [tube([(s * a * .96, -d, .0), (s * a * .96, -.005, -.28)], .01, 4, m) for s in (-1, 1)]
    rf = sheet(w + .16, d + .14, (0, 0, 0), 'zinc', .15, .012, 'trap'); L += [rf]; rf.matrix_world = Matrix.Translation((0, -d - .1, hr + .03)) @ Matrix.Rotation(rad(-80), 4, 'X'); b = dup(rf)[0]; own(b); b.data.flip_normals(); b.matrix_world = Matrix.Translation((0, 0, -.003)) @ b.matrix_world; L.append(b)
    if stuff:
        x = -a + .2
        while x < a - .15:
            k = int(r.integers(5)); y = -d / 2 - .02
            if k < 3: L += move(potted_plant(int(r.integers(4)), int(r.integers(6)), small=True), (x, y, .026), r.uniform(0, 360)); x += .3
            elif k == 3: L += move(bucket(['#2f6fb0', '#b8463a'][int(r.integers(2))], .12, .2), (x, y, .026), r.uniform(0, 360)); x += .32
            else: L += move(foam_box(seed=int(r.integers(6)), w=.4, d=.3, h=.22), (x + .05, y, .026)); x += .46
    return [weld(L, 'cage')]
@shared
def door_metal(color='#6d3a2c', seed=0, couplet=True, w=.95, h=2.08):
    """steel house door in a stainless frame: raised panels, louvres, two locks, paper with a wish. Sticks out 0.1"""
    m = 'painted:' + color; f = -.05; L = [box(.06, .1, h, (s * (w / 2 + .03), -.05, 0), 'steel', .005) for s in (-1, 1)] + [box(w + .12, .1, .06, (0, -.05, h), 'steel', .005), box(w + .12, .12, .02, (0, -.06, 0), 'steel', .004), box(w - .01, .04, h - .025, (0, f + .02, .022), m, .003)]; y = f - .0001
    def panel(x, z, pw, ph): L.append(loft([rrect(pw - g, ph - g, .012, 0, 1)[:, [0, 2, 1]] * [1, 1, 1] + V3(x, y - o, z + ph / 2) for g, o in ((0, 0), (.02, .012), (.05, .012), (.075, .004), (.12, .012))][::1], m, False, True, 30))
    for x in (-w * .23, w * .23): panel(x, 1.28, w * .39, .66); panel(x, .14, w * .39, .44)
    panel(0, .66, w * .84, .16); L += [box(w * .8, .012, .014, (0, y - .008, .87 + i * .042), m, 0, name='louvre') for i in range(7)] + [plane(w * .8, .3, (0, y - .0015, .86), 'dark')]; L = [o if o.name.split('.')[0] != 'louvre' else place(o, o.location, (35, 0, 0)) for o in L]; x = w * .41
    L += [box(.05, .012, .22, (x, f - .006, 1.0), 'steel', .004), tube([(x, f - .01, 1.15), (x, f - .055, 1.15), (x - .12, f - .055, 1.145)], .009, 6, 'steel', round_=.02), place(cyl(.013, .008, 8, m='brass', bevel=0), (x, f - .011, 1.05), (90, 0, 0)), place(cyl(.022, .01, 10, m='steel', bevel=.002), (x, f, 1.33), (90, 0, 0)), place(cyl(.012, .006, 8, m='brass', bevel=0), (0, f, 1.61), (90, 0, 0))]
    if couplet: L.append(pic('poster', .22, .22, (0, f - .016, 1.68), title='平安', bg='#c42a20', fg='#e8c25a', torn=.35, wear=.4, ppm=260)); bend(L[-1], lambda p: (p - [0, 0, .11]) @ np.array([[.707, 0, .707], [0, 1, 0], [-.707, 0, .707]]) + [0, 0, .11])
    return [dirt(weld(L, 'door'), .5, .2, seed)]
@shared
def door_wood(color='#fff0dc', seed=0, w=.86, h=2.02):
    """old wooden door with a pane of patterned glass"""
    m = 'wood:' + color; f = -.045; L = [upright(box(.07, .1, h, (s * (w / 2 + .035), -.05, 0), m, .006)) for s in (-1, 1)] + [box(w + .14, .1, .07, (0, -.05, h), m, .006)] + [upright(box(.11, .04, h - .02, (s * (w / 2 - .06), f + .02, .015), m, .004)) for s in (-1, 1)] + [box(w - .22, .04, k, (0, f + .02, z), m, .004) for z, k in ((.015, .2), (.86, .12), (h - .125, .12))]
    L += [box(w - .2, .018, .67, (0, f + .025, .2), 'plywood:' + hexk(color, .85), 0), loft([rrect(w - .3 - g, .57 - g, .01, 0, 1)[:, [0, 2, 1]] + V3(0, f + .016 - o, .535) for g, o in ((0, 0), (.05, .012))], 'plywood:' + hexk(color, .9), False, True, 30), plane(w - .22, h - 1.1, (0, f + .02, .98), printed(), art=art('lit_room', w - .22, h - 1.1, 60, seed=seed + 1, tone='tv')), box(.018, .03, h - 1.1, (0, f + .02, .98), m, 0), box(w - .22, .03, .018, (0, f + .02, 1.42), m, 0), plane(w - .22, h - 1.1, (0, f + .012, .98), 'glass'), place(turn([(0, 0), (.026, 0), (.026, .006), (.012, .01), (.012, .035), (.027, .045), (.027, .062), (.015, .07), (0, .07)], 10, m='brass'), (w / 2 - .06, f, .98), (90, 0, 0))]
    return split(L, 'door', lambda o: dirt(o, .55, .3, seed))
@shared
def ac_unit(color='#dcdcd2', seed=0, bracket=True, w=.8, h=.56, d=.29):
    """outdoor unit on wall brackets with insulated pipes and a drain hose; bracket=False: on feet, for floors. Back at y = 0; brackets reach down to z = 0"""
    m = 'painted:' + color; b = .14 if bracket else .03; y0 = -.09 - d; L = [loft([rrect(w - 2 * g, d - 2 * g, .025, z) + V3(0, -.09 - d / 2, 0) for g, z in ((.008, b), (0, b + .008), (0, b + h - .04), (-.006, b + h - .038), (-.006, b + h - .006), (.004, b + h))], m)]; cx, cz, R = -.13, b + h * .47, .215; F = lambda r, y, n=20: [(cx + r * math.cos(t), y, cz + r * math.sin(t)) for t in np.arange(n) * TAU / n]
    L += [place(turn([(R, 0), (R + .014, 0), (R + .012, .012), (R, .012), (R - .004, .001), (0, .0012)], 20, m=m), (cx, y0, cz), (90, 0, 0)), place(turn([(R - .006, .0014), (0, .0018)], 20, m='dark'), (cx, y0, cz), (90, 0, 0))]
    for i in range(4): t = rad(90 * i + 20); u, q = V3(math.cos(t), 0, math.sin(t)), V3(-math.sin(t), 0, math.cos(t)); c = V3(cx, y0 - .004, cz); L.append(mesh('blade', [c + u * .04 - q * .02, c + u * .19 - q * .075, c + u * .2 + q * .05 + V3(0, -.007, 0), c + u * .05 + q * .03 + V3(0, -.004, 0)], [[0, 1, 2, 3]], None, 'plastic:#4a4f50'))
    L += [tube(F(r, y0 - .016, 14 if r < .12 else 18), .0028, 3, 'painted:#c9c9c0', True) for r in (.05, .095, .14, .185)] + [tube([(cx + .045 * math.cos(t), y0 - .018, cz + .045 * math.sin(t)), (cx + R * math.cos(t), y0 - .012, cz + R * math.sin(t))], .003, 3, 'painted:#c9c9c0', caps=False) for t in np.arange(8) * TAU / 8] + [place(turn([(.034, 0), (.03, .006), (0, .008)], 10, m=m), (cx, y0 - .016, cz), (90, 0, 0))]
    L += [plane(.2, .012, (w / 2 - .13, y0 - .0008, b + .1 + i * .03), 'dark') for i in range(4)] + [pic('ac_label', .15, .11, (w / 2 - .13, y0, b + h - .2), ppm=300, m=printed())] + [move(plane(.17, .012, (0, 0, b + .12 + i * .035), 'dark'), (w / 2 + .001, -.09 - d / 2 + .02, 0), 90) for i in range(8)]
    L += [box(.05, .1, .12, (w / 2 + .02, -.09 - d * .35, b + .06), m, .008)] + ([] if not bracket else [tube([(w / 2 - .1, -.24, b + .01), (w / 2 - .1, -.24, b - .06), (w / 2 + .06, -.05, b - .1), (w / 2 + .06, -.02, 0)], .009, 5, 'plastic:#c9cdc8', round_=.06)]) + [tube([(w / 2 + .03, -.2, b + .13), (w / 2 + .1, -.2, b + .1), (w / 2 + .11, -.03, b + .16), (w / 2 + .11, -.03, b + h + .3)], .024, 7, 'matte:#d9d5c4', round_=.07)] + [box(.05, .012, .016, (w / 2 + .11, -.006, z), 'zinc', 0) for z in (b + .3, b + h + .1)]
    if bracket:
        for x in (-w * .32, w * .32): L += [box(.04, d + .12, .006, (x, -(d + .12) / 2, b - .018), 'zinc', 0), box(.006, d + .12, .034, (x - .017, -(d + .12) / 2, b - .05), 'zinc', 0), box(.04, .006, b + .02, (x, -.003, 0), 'zinc', 0), tube([(x, -d - .06, b - .03), (x, -.01, .015)], .008, 4, 'zinc'), box(.05, .05, .014, (x, -.14, b - .013), 'rubber:#1a1a1a', 0), box(.05, .05, .014, (x, -d - .04, b - .013), 'rubber:#1a1a1a', 0)]
    else: L += [box(.05, d + .04, .03, (x, -.09 - d / 2, 0), 'rubber:#2a2a2a', .003) for x in (-w * .32, w * .32)]
    o = weld(L, 'ac'); rust = V3(*lin('#8a5a34')); return [dye(o, lambda p: 1 - (np.clip(.45 * np.exp(-np.abs(p[:, 2] - b) / .05) * (.5 + wob(p, seed, 13)) + .12 * wob(p, seed + 1, 7), 0, .7))[:, None] * (1 - rust))]
def awning(w=3.0, d=1.2, colors=('#b8463a', '#eee6d2'), rise=.4, stripe=.2, seed=0, legs=0):
    """striped tarp on a pipe frame: lowest edge of the scallops at z = 0, front pipe at 0.2, wall line at 0.2 + rise. legs: height of two front posts below the awning (for stalls)"""
    r = rng(seed); n = round(w / stripe); sw = w / n; L = []; bays = max(2, round(w / 1.1)); nv = 5
    def z(x, t): b = (x / w + .5) * bays; return .2 + rise * t - (.05 * np.sin(np.pi * (b % 1)) * np.sin(np.pi * min(t * .9 + .08, 1))) + .014
    for i in range(n):
        xs = [-w / 2 + (i + k / 2) * sw for k in range(3)]; c = colors[i % len(colors)]; m = 'tarp:' + c; P = np.array([[(x, -d + t * d, z(x, t)) for t in np.linspace(0, 1, nv)] for x in xs]); L.append(surf(P, m)); q = np.linspace(0, 1, 7); f = lambda u: .19 * (.62 + .38 * math.sin(math.pi * u)); P = np.array([[(xs[0] + u * sw, -d - .012 - .012 * k * math.sin(u * 3 + i), z(xs[0] + u * sw, 0) - k * f(u) - (0 if k else -.001)) for k in (1, .5, 0)] for u in q]); L.append(surf(P, m))
    t = dirt(weld(L, 'awning'), 0, 1, seed, all_=.3); a = w / 2 - .02; zw = .2 + rise; p = 'zinc'; F = [tube([(-a, -.02, zw), (-a, -d, .2), (a, -d, .2), (a, -.02, zw)], .014, 6, p), tube([(-a, -.02, zw), (a, -.02, zw)], .014, 6, p)] + [tube([(x, -.02, zw), (x, -d, .2)], .011, 5, p) for x in np.linspace(-a, a, bays + 1)[1:-1]] + [box(.07, .02, .1, (x, -.01, zw - .05), p, .003) for x in np.linspace(-a, a, bays + 1)] + [tube([(s * a, -d * .7, .2 + rise * .3), (s * a, -.012, .1)], .011, 5, p) for s in (-1, 1)]
    if legs: F += [tube([(s * a, -d, .2), (s * a, -d, -legs)], .018, 8, p) for s in (-1, 1)] + [box(.09, .09, .01, (s * a, -d, -legs), p, 0) for s in (-1, 1)]
    return [t, weld(F, 'awning_frame')]
def eaves_sheet(w=2.4, d=.9, color='', kind='zinc', rise=.22, seed=0):
    """corrugated canopy on brackets: front edge at z = 0.08, wall line at 0.08 + rise. kind: 'zinc' (bare or coloured) or 'plastic' (greenish or yellowed sheet)"""
    m = ('zinc' + (':' + color if color else '')) if kind == 'zinc' else 'plastic:' + (color or '#7f9f86'); s = math.hypot(d, rise); L = []
    for k in (0, 1): o = sheet(w, s, (0, 0, 0), m, .076 if kind != 'zinc' else .19, .009, 'wave' if kind != 'zinc' else 'trap', rows=2); own(o); k and o.data.flip_normals(); o.matrix_world = Matrix.Translation((0, -d, .1 - k * .0025)) @ Matrix.Rotation(-math.atan2(d, rise), 4, 'X'); L.append(o)
    t = dirt(weld(L, 'eaves'), 0, 1, seed, c='#6a3f22', all_=.5); F = []; n = max(2, round(w / 1.1) + 1)
    for x in np.linspace(-w / 2 + .12, w / 2 - .12, n): F += [bar((x, 0, .08 + rise - .025), (x, -d + .04, .075), .03, .03, 'painted:#6f7a74'), bar((x, -.01, -.12 + .12), (x, -d * .62, .08 + rise * .33 - .02), .022, .022, 'painted:#6f7a74'), box(.05, .01, .36, (x, -.005, 0), 'painted:#6f7a74', 0)]
    return [t, weld(F + [box(w - .1, .03, .03, (0, -y, .066 + rise * (1 - y / d) - .012), 'painted:#6f7a74', 0) for y in (.12, d - .1)], 'eaves_frame')]
@shared
def downpipe(h=3.0, r=.045, color='#a9ada6', shoe=True, seed=0):
    """grey rain pipe with sockets and clamps, axis 0.03 + r in front of the wall"""
    y = -.03 - r; m = 'plastic:' + color; p = [(0, y - .11, .035), (0, y - .02, .11), (0, y, .2), (0, y, h)] if shoe else [(0, y, 0), (0, y, h)]; L = [tube(p, r, 10, m, round_=.05)] + [turn([(r, z), (r + .008, z), (r + .008, z + .07), (r, z + .07)], 10, (0, y, 0), m) for z in np.arange(.9, h - .1, 1.4)]
    for z in np.arange(.55, h, 1.1): L += [turn([(r, z), (r + .004, z), (r + .004, z + .022), (r, z + .022)], 10, (0, y, 0), 'zinc'), box(r * 2 + .05, .006, .022, (0, -.003, z), 'zinc', 0), box(.02, .034, .022, (0, -.017, z), 'zinc', 0)]
    return [dirt(weld(L, 'downpipe'), .5, .3, seed)]
def pipe_run(points=((-.8, -.04, .4), (.2, -.04, .4), (.2, -.04, 1.8), (.9, -.04, 1.8)), r=.018, m='zinc', clamps=.7, wall=True):
    """pipe along points with elbows and clamps to the wall behind (y = 0)"""
    P = [V3(*p) for p in points]; Q = [P[0]]
    for a, b in zip(P, P[1:]): k = np.linalg.norm(b - a); u = (b - a) / k; n = max(1, round(k / .5)); s = 0 if a is P[0] else r * 6; e = k - (0 if b is P[-1] else r * 6); Q += [a + u * (s + (e - s) * i / n) for i in range(0 if s else 1, n + (e < k))] + [b]
    L = [tube(Q, r, 7, m, round_=r * 3)] # points outside the sleeves: covered ones are baked black
    for a, b, c in zip(P, P[1:], P[2:]):
        for q in (a, c): u = (q - b) / np.linalg.norm(q - b); L.append(tube([b + u * r * 3, b + u * r * 5], r * 1.22, 7, m))
    for a, b in zip(P, P[1:]):
        k = np.linalg.norm(b - a); u = (b - a) / k
        for i in range(int(k / clamps) + (k > .3)):
            q = a + u * k * (i + .5) / (int(k / clamps) + 1); L.append(tube([q - u * .008, q + u * .008], r * 1.15, 7, 'zinc')); up = abs(u[2]) > .5; wall and L.append(box(r * 5 if up else .016, abs(q[1]), .016 if up else r * 5, (q[0], q[1] / 2, q[2] - (.008 if up else r * 2.5)), 'zinc', 0))
    return [weld(L, 'pipes')]
@shared
def meter_box(n=3, seed=0):
    """n electricity meters on a board with conduits; lower end of the conduits at z = 0, meters at 0.5"""
    r = rng(seed); W = n * .25 + .06; L = [box(W, .03, .5, (0, -.015, .42), 'painted:#8d958f', .004), box(W + .04, .16, .012, (0, -.08, .93), 'zinc', .002)]
    for i in range(n):
        x = (i - (n - 1) / 2) * .25; L += [box(.17, .045, .27, (x, -.05, .5), 'satin:#2a2c2d', .008), box(.15, .05, .07, (x, -.055, .505), 'satin:#1d1e1f', .006), place(turn([(.083, 0), (.078, .02), (.0775, .05), (.066, .066), (0, .069)], 14, m='glass'), (x, -.0725, .67), (90, 0, 0)), place(turn([(.085, 0), (.085, .016), (.079, .017), (.079, .004)], 14, m='chrome'), (x, -.0725, .67), (90, 0, 0)), round_pic('meter', .076, (x, -.0965, .67), seed=seed * 7 + i), place(cyl(.076, .023, 14, m='satin:#c9c8bf', bevel=0), (x, -.0725, .67), (90, 0, 0))]
        for dx in (-.045, .045): L.append(tube([(x + dx, -.05, .51), (x + dx, -.05, 0)] if dx < 0 or i % 2 else [(x + dx, -.05, .51), (x + dx, -.05, .3), (x + dx + .1, -.05, .2), (x + dx + .1, -.05, 0)], .013, 6, 'plastic:#b9bdb6', round_=.05))
        L.append(cable((x + .06, -.09, .5), (x + .09, -.04, .44), .06, .003, 6, 'satin:#b8322a', 3))
    L += [tube([(-W / 2 + .05, -.04, .92), (-W / 2 + .05, -.04, 1.4)], .02, 7, 'plastic:#b9bdb6')]; return split(L, 'meters', lambda o: dirt(o, 0, 1, seed, all_=.35))
@shared
def junction_box(w=.3, h=.4, d=.14, color='#9aa39c', seed=0, warn=True):
    """steel switch box with door, lock, conduits below and a warning label; lower end at z = 0"""
    m = 'painted:' + color; z = .16; L = [box(w, d, h, (0, -d / 2, z), m, .008), box(w + .03, d + .04, .012, (0, -d / 2 - .01, z + h), m, .003), box(w - .03, .012, h - .03, (0, -d - .005, z + .015), m, .004), box(.02, .018, .05, (w / 2 - .035, -d - .018, z + h * .45), 'chrome', .004)] + [place(cyl(.007, .06, 6, m='zinc', bevel=0), (-w / 2 + .004, -d - .006, z + q), 0) for q in (h * .15, h * .7)] + [tube([(x, -d * .55, z + .005), (x, -d * .55, 0)], .014, 7, 'plastic:#b9bdb6') for x in (-w * .25, 0, w * .22)]
    if warn: L.append(pic('sign', w * .5, w * .36, (-.02, -d - .011, z + h * .5), m=printed(), text='有電危險', bg='#e2b52e', fg='#1c1a16', wear=.4, ppm=330))
    return [dirt(weld(L, 'jbox'), .4, .1, seed, all_=.3)]
def cable_bundle(a=(-2, 0, 3), b=(2, 0, 3.2), n=5, seed=0, r=.008, spread=.08, sag=.25):
    """several black cables with different sag, tied together here and there"""
    q = rng(seed); L = []; a, b = V3(*a), V3(*b); C = ['#121314', '#1b1d1f', '#2a2622', '#151719', '#3a3f42']; S_ = []
    for i in range(n): s = sag * q.uniform(.6, 1.5); u, v = a + q.normal(0, spread, 3) * [0, .5, 1], b + q.normal(0, spread, 3) * [0, .5, 1]; k = r * q.uniform(.6, 1.6); L.append(cable(u, v, s, k, 12, 'rubber:' + C[i % 5])); S_.append((u, v, s))
    if n > 2: u, v, s = S_[0]; t = np.linspace(0, 1, 40)[:, None]; p = u + (v - u) * t; p[:, 2] -= (4 * t * (1 - t) * s)[:, 0]; w = t[:, 0] * TAU * 9; p += np.stack([0 * w, np.cos(w) * r * 2.4, np.sin(w) * r * 2.4], 1); L.append(tube(p, r * .5, 3, 'rubber:#1b1d1f', caps=False))
    return [weld(L, 'cables')]
@shared
def utility_pole(h=9.0, transformer=True, seed=0, number='永安0317'):
    """concrete pole with yellow and black band, step bolts, crossarms, insulators, transformer, number plate"""
    R = lambda z: .175 - .0085 * z; c = 'concrete:#d2cec4'; L = [turn([(R(h * q), h * q) for q in (0, .06, .17, .33, .55, .78, 1)] + [(R(h), h - .001), (R(h) - .02, h + .01), (0, h + .012)], 16, m=c, angle=50)]; v = []; f = []; g = [[], []]; k = 8; z0, z1 = .45, 1.65; n = 32
    for i in range(n * k): # slanted stripes
        a, b = i % n, i // n; q = lambda a, b: ((R(z0 + b * (z1 - z0) / k) + .008) * math.cos(a * TAU / n), (R(z0 + b * (z1 - z0) / k) + .008) * math.sin(a * TAU / n), z0 + b * (z1 - z0) / k)
        if a % 2 == 0: a1 = a; sl = lambda a, b: q(a + b, b); N = len(v); v += [sl(a1, b), sl(a1 + 2, b), sl(a1 + 2, b + 1), sl(a1, b + 1)]; g[(a1 // 4) % 2].append([N, N + 1, N + 2, N + 3])
    for s, col in zip(g, ('#e2ae22', '#1c1c1c')): L.append(crisp(mesh('band', v, s, None, 'painted:' + col), 60))
    for i, z in enumerate(np.arange(2.3, h - 1.2, .42)): s = 1 if i % 2 else -1; L.append(tube([(s * (R(z) - .01), 0, z), (s * (R(z) + .15), 0, z), (s * (R(z) + .15), 0, z + .025)], .009, 4, 'zinc'))
    w = lambda x, z, y=-.02: [turn([(.012, 0), (.012, .05), (.045, .055), (.05, .085), (.03, .095), (.045, .1), (.045, .125), (.025, .15), (0, .152)], 8, (x, y, z), 'gloss:#d9d6cc', angle=50)]
    for z, l in ((h - .35, 2.0), (h - 1.0, 1.6)): L += [box(l, .08, .08, (0, -R(z) - .04, z), 'zinc', .006), bar((-.5, -R(z) - .04, z), (0, -R(z) - .01, z - .4), .035, .008, 'zinc'), bar((.5, -R(z) - .04, z), (0, -R(z) - .01, z - .4), .035, .008, 'zinc'), turn([(R(z) + .002, z - .02), (R(z) + .008, z - .02), (R(z) + .008, z + .08), (R(z) + .002, z + .08)], 12, m='zinc')] + sum([w(x * l / 2, z + .08, -R(z) - .04) for x in (-.92, -.5, .5, .92)], [])
    if transformer:
        for s in (-1, 1): z = h - 2.5; L += [turn([(0, z), (.2, z), (.215, z + .02), (.215, z + .72), (.225, z + .73), (.225, z + .76), (.17, z + .82), (0, z + .84)], 14, (s * .44, 0, 0), 'painted:#8f9a94', angle=50), box(.2, .06, .5, (s * .2, 0, z + .1), 'zinc', 0)] + [turn([(.03, 0), (.045, .03), (.03, .06), (.045, .09), (.02, .13), (0, .13)], 7, (s * .44 + x, -.06, z + .82), 'gloss:#7a4a35', angle=50) for x in (-.09, .09)] + [box(.012, .09, .5, (s * .44 + math.sin(t) * .24, -math.cos(t) * .24, z + .12), 'painted:#8f9a94', 0, rot=math.degrees(t)) for t in (-.7, 0, .7)] + [cable((s * .44 + .09 * s, -.06, z + .95), (s * .8, -R(h) - .04, h - .85), -.05, .008, 7, 'rubber:#161718')]
        L.append(box(1.2, .07, .07, (0, 0, h - 2.58), 'zinc', 0))
    a = np.radians(np.linspace(-125, -55, 6)); q = lambda z: [((R(z) + .006) * math.cos(t), (R(z) + .006) * math.sin(t), z) for t in a]; L.append(lay(np.array([q(1.8), q(2.2)]).transpose(1, 0, 2), printed(), art('sign', .19, .4, 260, text=number, vert=True, bg='#e8e6dc', fg='#23416b', wear=.5))); L += [tube([(.02, R(1) + .02, 0), (.02, R(1) + .02, 3), (.02, R(h - 2) + .02, h - 2)], .022, 6, 'plastic:#8f948e')]; return [dirt(weld(L, 'pole'), .45, .5, seed, all_=.2)]
@shared
def _bulb(color, k): return [weld([turn([(.0, -.088), (.016, -.083), (.028, -.065), (.028, -.05), (.013, -.02)], 8, m=f'glow:{color}:{k}', angle=80), turn([(.0145, -.03), (.0145, .008), (.006, .016), (0, .016)], 7, m='dark')], 'bulb')]
def bulbs(a=(-2, 0, 3), b=(2, 0, 3), n=9, sag=.35, color='#ffdf9e', k=10, seed=0):
    """string of naked bulbs -> (objects, positions of the bulbs): put light('point', p, color, 5) at some of them"""
    r = rng(seed); a, b = V3(*a), V3(*b); L = [cable(a, b, sag, .006, 16, 'rubber:#17181a')]; P = []
    for t in (np.arange(n) + .5) / n: p = a + (b - a) * t; p[2] -= 4 * t * (1 - t) * sag + .016; L += move(_bulb(color, k), tuple(p), r.uniform(0, 360)); P.append((p[0], p[1], p[2] - .06))
    return L, P
@shared
def lantern(color='#d8321f', r=.2, lit=1.5):
    """round paper lantern: tassel ends at z = 0, hook at z = 1.62 r + 0.3; lit=0: dark"""
    h = r * 1.62; z0 = .2; n = 9; p = [(.42 * r, 0)]
    for i in range(n): t = (i + .5) / n; q = lambda t: r * (.42 + .58 * math.sin(math.pi * t) ** .62); p += [(q(t) * 1.012, t * h), (q((i + 1) / n) * .985, (i + 1) / n * h)]
    m = f'glow:#ffffff:{lit}' if lit else 'matte'; o = turn(p, 18, (0, 0, z0), m, angle=70); dye(o, lambda q: V3(*lin(color)) * (.55 + .75 * np.exp(-((q[:, 2:] / h - .45) / .33) ** 2)) + V3(.25, .1, .02) * np.exp(-((q[:, 2:] / h - .42) / .2) ** 2)); L = [o] + [turn([(0, z), (.44 * r, z), (.44 * r, z + .025), (0, z + .025)], 14, m='satin:#c99a3a') for z in (z0 - .02, z0 + h - .005)] + [tube([(0, 0, z0 + h + .02), (0, 0, z0 + h + .1)], .003, 4, 'dark'), turn([(.016, 0), (.012, .11), (.02, .125), (.016, .145), (0, .15), ], 8, (0, 0, .0), 'satin:' + hexk(color, .9), angle=50), tube([(0, 0, .14), (0, 0, z0)], .003, 4, 'satin:' + color)]; return split(L, 'lantern')
@shared
def sign_bracket(w=.9, h=.6, m='painted:#4a514e'):
    """steel frame that carries a sign standing out from the wall (sign between y = -0.08 and -0.08 - w); two arms at z = 0 and z = h"""
    L = [box(.09, .012, .2, (0, -.006, z - .1), m, .002) for z in (.02, h)] + [bolt((x, -.012, z + q), .009) for x in (-.028, .028) for z in (.02, h) for q in (-.07, .07)] + [bar((0, 0, z), (0, -w - .1, z), .035, .035, m) for z in (0, h)] + [bar((0, -w - .085, 0), (0, -w - .085, h), .03, .03, m), bar((0, -.02, h + .28), (0, -w * .8, h + .015), .018, .018, m), box(.06, .01, .08, (0, -.005, h + .25), m, 0)] + [tube([(0, -y, h - .02), (0, -y, h - .06)], .006, 4, 'zinc') for y in (.2, w - .05)]; return [weld(L, 'bracket')]
@shared
def balcony(w=2.6, d=.9, seed=0, rail='bars', tile='#cdbfa2', stuff=True):
    """balcony of an old apartment house: slab at z = 0..0.12, tiled parapet, iron rail ('bars' or 'wall'), washing pole and pots"""
    r = rng(seed); L = [box(w, d, .12, (0, -d / 2, 0), 'castwall:#a9a59b', .008), box(w + .04, .05, .03, (0, -d + .02, -.02), 'castwall:#8f8b82', 0)]; m = 'mosaic:' + tile; hp = .5 if rail == 'bars' else 1.0
    L += [box(w, .1, hp, (0, -d + .05, .12), m, .006), box(.1, d - .1, hp, (-w / 2 + .05, -d / 2 + .05, .12), m, .006), box(.1, d - .1, hp, (w / 2 - .05, -d / 2 + .05, .12), m, .006), box(w + .03, .13, .03, (0, -d + .05, .12 + hp), 'castwall:#b9b5aa', .005)] + [box(.13, d - .1, .03, (s * (w / 2 - .05), -d / 2 + .05, .12 + hp), 'castwall:#b9b5aa', .005) for s in (-1, 1)]
    if rail == 'bars': p = 'painted:#5f7f74'; z = .15 + hp; L += [tube([(-w / 2 + .05, -.02, 1.12), (-w / 2 + .05, -d + .05, 1.12), (w / 2 - .05, -d + .05, 1.12), (w / 2 - .05, -.02, 1.12)], .02, 6, p, round_=.03)] + [tube([(x, -d + .05, z), (x, -d + .05, 1.12)], .008, 4, p, caps=False) for x in np.linspace(-w / 2 + .1, w / 2 - .1, round(w / .13))] + [tube([(s * (w / 2 - .05), -y, z), (s * (w / 2 - .05), -y, 1.12)], .008, 4, p, caps=False) for s in (-1, 1) for y in np.arange(.12, d - .1, .16)]
    if stuff: L += move(potted_plant(int(r.integers(4)), seed, small=True), (-w * .3, -d + .05, .15 + hp)) + move(potted_plant(int(r.integers(4)), seed + 1, small=True), (w * .32, -d * .5, .12)) + [move(ac_unit(seed=seed, bracket=False), (w * .12, -.02, .12))[0]]
    return [weld(L, 'balcony')]

# ---------- 4 market and food
def need(n, **k): n in kit.S['mats'] or mat(n, **k); return n
wet = lambda glow=0: printed(glow) if glow else need('wetskin', art=True, rough=.24)
FISH = [dict(L=.95, H=.34, T=.2, xs=[0, .04, .12, .25, .4, .55, .7, .8, .86, .9, 1], top=[.5, .58, .68, .77, .8, .76, .67, .59, .545, .54, .54], bot=[.49, .4, .3, .21, .18, .22, .32, .41, .455, .46, .46], fins=[[(.88, .5), (1, .98), (.96, .5), (1, .02)], [(.42, .78), (.46, .98), (.52, .77)], [(.52, .22), (.58, .02), (.62, .26)], [(.56, .74), (.57, .92), (.63, .71)]]),
    dict(L=.4, H=.2, T=.066, xs=[0, .04, .12, .25, .4, .55, .7, .8, .86, .9, 1], top=[.42, .56, .74, .86, .88, .82, .69, .6, .56, .56, .56], bot=[.38, .28, .18, .12, .12, .18, .3, .4, .44, .44, .44], fins=[[(.88, .5), (1, .95), (.94, .5), (1, .05)], [(.24, .84), (.32, 1), (.5, .97), (.72, .84), (.74, .66)], [(.55, .18), (.62, .03), (.72, .14), (.74, .33)]]),
    dict(L=.38, H=.1, T=.052, xs=[0, .04, .12, .25, .4, .55, .7, .8, .86, .9, 1], top=[.52, .62, .74, .84, .86, .82, .72, .62, .56, .55, .55], bot=[.48, .36, .26, .17, .14, .18, .29, .39, .44, .45, .45], fins=[[(.88, .5), (1, .97), (.95, .5), (1, .03)], [(.3, .84), (.34, 1), (.42, .85)], [(.62, .78), (.64, .92), (.72, .71)], [(.62, .24), (.66, .06), (.72, .3)]]),
    dict(L=.42, H=.17, T=.06, xs=[0, .06, .14, .22, .3, .36, .42, .6, .8, .93, 1], top=[.5, .54, .57, .59, .61, .6, .7, .71, .66, .57, .5], bot=[.5, .46, .43, .41, .39, .4, .3, .29, .34, .43, .5], fins=[[(.72, .68), (.84, .98), (.99, .52), (.84, .02), (.72, .32)]])]
@shared
def fish(kind=0, lie=True, glow=0, n=9):
    """whole fish, head to -x: 0 tuna 0.95 m, 1 red bream 0.4 m, 2 mackerel 0.38 m, 3 squid 0.42 m. lie: on its side on the ground, otherwise swimming round the origin"""
    q = FISH[kind]; L, H, T = q['L'], q['H'], q['T']; m = wet(glow); k = art('fish_skin', L, H, 330 if L < .6 else 220, kind=kind, top=q['top'], bot=q['bot'], xs=q['xs']); R = []
    for i, (x, a, b) in enumerate(zip(q['xs'], q['top'], q['bot'])): c = np.arange(n) * TAU / n; hh = max(.012, (a - b) / 2) * H; t = T / 2 * (hh * 2 / H / max(np.array(q['top']) - q['bot'])) ** (.8 if x < .8 else 1.4) * (1 if 0 < i < len(q['xs']) - 1 else .35); R.append(np.stack([np.full(n, (x - .5) * L), -np.cos(c) * t, ((a + b) / 2 - .5) * H + np.sin(c) * hh * (1 if i else .5)], 1))
    o = loft([r[::-1] for r in R], m, True, True, 70); V = []; F = []
    for p in q['fins']:
        for s in (1, -1): N = len(V); V += [((x - .5) * L, -s * .0012, (z - .5) * H) for x, z in p]; f = list(range(N, N + len(p))); F.append(f if s < 0 else f[::-1])
    fn = mesh('fins', V, F, None, m); fn.data.update(); bm = bmesh.new(); bm.from_mesh(fn.data); [f.normal_flip() for f in bm.faces if f.normal.y * f.calc_center_median().y < 0]; bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(fn.data); bm.free(); O = [o, fn]
    if kind < 3: z = (.36 - .5) * H; O += [mesh('pec', [(-.23 * L, s * T * .47, z), (-.08 * L, s * T * .62, z - H * .02), (-.1 * L, s * T * .52, z - H * .13)], [[0, 2, 1] if s < 0 else [0, 1, 2]], None, m) for s in (-1, 1)]
    else: O += [tube([(-.48 * L + .04 * L * (i % 2), (i - 3.5) * T * .06, 0), (-.56 * L, (i - 3.5) * T * .14, H * .06 * math.sin(i * 2)), (-(.66 + .1 * (i % 3)) * L, (i - 3.5) * T * .2, H * .16 * math.sin(i * 1.7))], np.array([.007, .005, .002]), 3, m, caps=False) for i in range(8)]
    for p in O: e = points(p); uv = p.data.uv_layers['uv'].data; [setattr(uv[l.index], 'uv', (np.clip(e[l.vertex_index][0] / L + .5, .01, .99), np.clip(e[l.vertex_index][2] / H + .5, .01, .99))) for l in p.data.loops]; p.data['art'] = k
    o = weld(O, 'fish')
    if lie: bend(o, lambda p: np.stack([p[:, 0], p[:, 2], np.maximum(-p[:, 1] + T * .4, .001) + .012 * (p[:, 0] / L) ** 2], 1)); fuse(o); crisp(o, 70)
    return [o]
def ice_heap(w=1.2, d=.6, h=.12, seed=0):
    """crushed ice"""
    r = rng(seed); L = [dye(heap(w, d, h, seed, max(8, round(w / .05)), rough=.017), lambda p: np.random.default_rng(seed).uniform(.45, 1, (len(p), 1)) ** .7 * V3(.96, 1, 1.0))]; L += [place(box(k, k * .8, k * .7, m='gloss:#e8f2f6', bevel=0), (r.uniform(-w / 2, w / 2), -d / 2 - r.uniform(0, .05), 0), r.uniform(0, 90)) for k in r.uniform(.014, .03, 6)]; return [weld(L, 'ice')]
@shared
def fish_tray(kind=1, seed=0, w=.6, d=.4, tray='steel'):
    """tray with ice and fish; tray: 'steel' or 'plastic:#2a6b9c'"""
    r = rng(seed); L = [tub(w, d, .06, .006, .03, .03, tray, lip=0), heap(w - .06, d - .06, .045, seed, 9, z=.03, rough=.01, edge=.35)]; q = FISH[kind]; n = max(1, int((w - .06) / (q['H'] * .72))) if q['L'] < .5 else 1
    for i in range(n): f = fish(kind, n=9 if q['L'] > .5 else 7); bend(f[0], lambda p: p * [min(1, (d + .1) / q['L']), min(1, (d + .1) / q['L']) ** .5, 1]) if q['L'] < .5 else 0; L += move(f, ((i - (n - 1) / 2) * q['H'] * .74, r.uniform(-.015, .015), .08 + .01 * (i % 2)), -90 + r.normal() * 6) if q['L'] < .5 else move(f, (0, 0, .06), 180 + r.normal() * 3, w * .98 / q['L'])
    return [weld(L, 'fish_tray')]
def tank_unit(w=1.2, d=.62, seed=0, tile='#ffffff'):
    """live fish tank on a tiled base, 1.5 m high, front of the base at y = 0 going back to d: glass, water, hose, bubbles, fish, tube light in the hood. Add light('area', ..., '#9ff0dc', ~3) in front for its glow on the floor"""
    r = rng(seed); y0, y1, z0, z1, a = .03, d - .03, .7, 1.26, w / 2 - .03; L = [box(w, d, .66, (0, d / 2, 0), 'whitetile:' + tile, .012), box(w + .02, d + .02, .04, (0, d / 2, .66), 'steel', .006), box(.2, .012, .1, (w * .3, -.002, .06), 'dark', .003)] + [box(.022, .022, .6, (s * a, y, .7), 'steel', .003) for s in (-1, 1) for y in (y0, y1)] + [box(w - .04, .024, .024, (0, y, 1.29), 'steel', .003) for y in (y0, y1)] + [box(.024, d - .06, .024, (s * a, d / 2, 1.29), 'steel', .003) for s in (-1, 1)]
    L += [plane(2 * a, z1 - z0, (0, y1 - .02, z0), printed(1.0), art=art('tank_back', 2 * a, z1 - z0, 200, seed=seed)), mesh('bed', [(-a, y0, z0 + .012), (a, y0, z0 + .012), (a, y1, z0 + .012), (-a, y1, z0 + .012)], [[0, 1, 2, 3]], None, 'glow:#1a5f66:0.45')]
    L.append(move(plane(2 * a, 1.29 - z0, (0, 0, z0), 'painted:#3f5a60'), (0, y1 - .012, 0), 180))
    hood = loft([rrect(w * .9 - g, .16 - g, .02, z) + V3(0, d * .62, 0) for g, z in ((0, 1.36), (0, 1.4), (.03, 1.44))], 'painted:#3a4a4c', cap0=False); L += [hood, tube([(-w * .4, d * .62, 1.375), (w * .4, d * .62, 1.375)], .013, 6, 'glow:#d8fff0:5'), plane(w * .9, .16, (0, d * .62, 1.3995), 'painted:#8a9a9a')]; own(L[-1]); L[-1].matrix_world = Matrix.Translation((0, d * .62, 1.392)) @ Matrix.Rotation(rad(90), 4, 'X') @ Matrix.Translation((0, 0, -.08)); L += [box(.02, .03, .1, (s * w * .4, d * .62, 1.29), 'steel', 0) for s in (-1, 1)]
    L += [tube([(w * .34, y1 + .02, .2), (w * .34, y1 + .02, 1.36), (w * .34, y1 - .1, 1.38), (w * .34, y1 - .1, z0 + .05)], .011, 6, 'plastic:#4f8f8a', round_=.05), tube([(-w * .4, y0 - .012, 1.31), (-w * .4, -.02, 1.2), (-w * .385, -.022, .5), (-w * .34, -.022, .014), (0, -.024, .014)], .014, 6, 'plastic:#7fa8a0', round_=.08)]
    for i in range(3 + round(w)): k = [1, 1, 2][int(r.integers(3))]; L += move(fish(k, False, .8), (r.uniform(-.3, .3) * w, r.uniform(.2, d - .2), z0 + .13 + .36 * ((i * .37 + .1) % 1)), r.choice([0, 180]) + r.normal() * 14, .95)
    b = [place(turn([(0, -k), (k * .8, -k * .5), (k * .8, k * .5), (0, k)], 5, m='glow:#c8fff0:1.2', angle=90), (w * .34 + r.normal() * .014, y1 - .1 + r.normal() * .014, z)) for z, k in zip(np.linspace(z0 + .08, z1 - .02, 14), r.uniform(.003, .007, 14))]
    G = need('water', glass=.3, rough=.03, tint='#5fd8cc', two=True); wx = np.linspace(-a, a, 13); wy = np.linspace(y0, y1 - .02, 5); s = surf(np.array([[(x, y, z1 + .003 * math.sin(x * 31 + y * 17) + .003 * math.sin(x * 13 - y * 40)) for y in wy] for x in wx]), G, angle=90)
    g = [plane(2 * a, 1.29 - z0, (0, y0 - .004, z0), 'glass')] + [move(plane(d - .07, 1.29 - z0, (0, 0, z0), 'glass'), (t * (a + .004), d / 2, 0), t * 90) for t in (-1, 1)]; return split(L + b + g + [s], 'tank', lambda o: dirt(o, .4, .12, seed, all_=.1))
@shared
def scale_floor(dial=True, color='#3f7f8a', seed=0):
    """platform scale 0.5 x 0.7 m with a column at the back: round dial or digital display"""
    m = 'painted:' + color; L = [box(.5, .6, .035, (0, -.03, .1), 'steel', .006), box(.46, .56, .075, (0, -.03, .025), m, .01), box(.1, .09, .95, (0, .31, .02), m, .012), box(.3, .14, .05, (0, .3, .02), m, .008)] + [cyl(.03, .026, 8, (x, y, 0), 'rubber:#1c1c1c', 0) for x in (-.19, .19) for y in (-.26, .2)]
    if dial: L += [place(turn([(0, 0), (.17, 0), (.185, .015), (.185, .085), (.178, .1), (.165, .1), (.162, .088)], 24, m=m), (0, .36, 1.12), (90, 0, 0)), round_pic('dial', .164, (0, .2715, 1.12), n=24), place(turn([(.1625, .0905), (0, .0905)], 24, m='glass'), (0, .36, 1.12), (90, 0, 0))]
    else: L += [loft([rrect(.3 - g, .16 - g, .015, z)[:, [0, 1, 2]] for g, z in ((.006, 0), (0, .006), (0, .1), (.01, .106))], 'plastic:#d8d8d0')]; L[-1].matrix_world = Matrix.Translation((0, .31, 1.03)) @ Matrix.Rotation(rad(60), 4, 'X'); L += [pic('digits', .2, .07, (0, -.035, 0), m=printed(1.6), ppm=320, s='12.35')]; L[-1].matrix_world = Matrix.Translation((0, .31, 1.03)) @ Matrix.Rotation(rad(60), 4, 'X') @ Matrix.Translation((0, .01, .1075)) @ Matrix.Rotation(rad(-90), 4, 'X') @ Matrix.Translation((0, 0, -.035))
    return split(L, 'scale', lambda o: dirt(o, .5, .1, seed))
@shared
def tongs(l=.32): return [weld([tube([(-l / 2, s * .004, .01), (-l * .2, s * .024, .01), (l * .25, s * .03, .01), (l / 2, s * .016, .01)], .0045, 5, 'steel') for s in (-1, 1)] + [place(box(.05, .003, .022, m='steel', bevel=0), (l / 2 - .01, s * .017, 0), s * -12) for s in (-1, 1)], 'tongs')]
@shared
def ladle(l=.34): return [weld([turn([(0, .0), (.03, .006), (.046, .024), (.05, .04), (.047, .04), (.043, .026), (.028, .009), (0, .004)], 14, (-l / 2 + .05, 0, 0), 'steel', angle=70), tube([(-l / 2 + .098, 0, .038), (-l / 2 + .14, 0, .06), (l / 2 - .02, 0, .03), (l / 2, 0, .022)], .005, 5, 'steel')], 'ladle')]
@shared
def cleaver(): """Chinese cleaver lying flat"""; e = 'steel'; return [weld([loft([np.array([(x, y, z) for x, y in p]) for p, z in (([(.0, -.05), (.19, -.052), (.2, .035), (.0, .045)], 0), ([(.0, -.05), (.19, -.052), (.2, .035), (.0, .045)], .001), ([(.0, -.035), (.19, -.037), (.199, .035), (.0, .045)], .003))], e, angle=15), place(turn([(0, 0), (.013, 0), (.0135, .02), (.011, .06), (.015, .1), (.012, .11), (0, .11)], 8, m='wood:#d9a878'), (0, .02, .0135), (0, -90, 0)), place(cyl(.0145, .012, 8, m='brass', bevel=0), (0, .02, .0135), (0, -90, 0))], 'cleaver')]
@shared
def chopping_block(r=.2, h=.1, knife=True):
    """round of tree trunk with a cleaver on it"""
    t = np.arange(20) * TAU / 20; w = 1 + .025 * np.sin(3 * t + 1) + .012 * np.sin(7 * t); R = lambda k, z, dz=0: np.stack([np.cos(t) * r * w * k, np.sin(t) * r * w * k, z - dz * np.ones(20)], 1); o = loft([R(.97, 0), R(1, .01), R(1.01, h * .6), R(1, h - .01), R(.96, h), R(.6, h, .004), R(.3, h, .009)], 'wood:#f0d2a6', angle=50); dye(o, lambda p: np.where((p[:, 2:] < h - .012), .5, 1) * np.where(np.hypot(p[:, 0], p[:, 1])[:, None] < r * .7, .82, 1) * V3(1, .97, .92)); return [weld([o] + (move(cleaver(), (-.06, -.02, h + .001), 24) if knife else []), 'block')]
@shared
def sauce_set(seed=0):
    """tray with soy, chili and vinegar, chopstick jar, tissue box"""
    r = rng(seed); L = [tub(.36, .2, .025, .005, .03, .01, 'steel')] + move(bottle('soy'), (-.13, .03, .006)) + move(bottle('chili'), (-.05, .045, .006), 40) + move(bottle('oil'), (-.09, -.045, .006), 0, .72) + [turn([(0, 0), (.036, 0), (.04, .12), (.036, .12), (.033, .01), (0, .01)], 12, (.04, .035, .006), 'plastic:#d9d4c4')]
    L += [tube([(.04 + a * .4, .035 + b * .4, .02), (.04 + a, .035 + b, .235 + c)], .003, 4, 'plastic:#c0281e' if i % 2 else 'wood') for i, (a, b, c) in enumerate(zip(r.uniform(-.028, .028, 9), r.uniform(-.028, .028, 9), r.uniform(-.01, .01, 9)))] + [box(.11, .08, .07, (.115, -.035, .006), 'plastic:#e4e0d2', .008), loft([np.array([(.115 + x, -.035 + y, z) for x, y in ((-.02 * k, -.004), (.02 * k, -.004), (.02 * k, .004), (-.02 * k, .004))]) for k, z in ((1, .07), (1.6, .105))], 'matte:#f2f0ea')]; return [weld(L, 'sauce_set')]
@shared
def skewers(n=9, seed=0):
    """steel tray with meat and vegetable skewers"""
    r = rng(seed); L = [tub(.46, .3, .025, .005, .02, .01, 'steel')]; C = ['#8a3f26', '#a8552e', '#c9803a', '#5f7f3a', '#d9c7a0', '#7a2f22']
    for i in range(n):
        x = (i - (n - 1) / 2) * .043; y = r.normal() * .006; z = .016; L.append(tube([(x, y - .19, z + .006), (x, y + .11, z)], .0016, 3, 'wood')); k = int(r.integers(6)); two = int(r.integers(6)) if r.random() < .5 else k
        for j in range(5): c = C[two if j % 2 else k]; L.append(place(box(.028 + r.uniform(-.003, .004), .026, .02, m='gloss:' + c, bevel=0), (x, y - .05 + j * .034, z - .009), r.uniform(-14, 14)))
    return [weld(L, 'skewers')]
def menu_board(items=(('鹽酥雞', 70), ('甜不辣', 40), ('炸銀絲卷', 30), ('四季豆', 45), ('魷魚', 90), ('米血糕', 30)), title='今日菜單', w=.6, h=.85, stand=False, bg='#23382f', glow=0):
    """price board for the wall (back at y = 0); stand=True: leaning on two legs on the ground"""
    z = .28 if stand else 0; k = art('menu', w - .05, h - .05, 300, title=title, items=[list(i) for i in items], bg=bg); L = [box(w - .02, .018, h - .02, (0, -.01, z + .01), 'plywood', 0), plane(w - .05, h - .05, (0, -.021, z + .025), printed(glow), art=k)] + [box(w, .03, .028, (0, -.016, q), 'wood', .004) for q in (z, z + h - .028)] + [box(.028, .03, h - .05, (s * (w / 2 - .014), -.016, z + .026), 'wood', .004) for s in (-1, 1)]
    if stand: L += [bar((s * (w / 2 - .03), .0, z + h - .1), (s * (w / 2 - .03), .0, 0), .03, .025, 'wood') for s in (-1, 1)] + [bar((s * (w / 2 - .05), .015, z + h - .12), (s * (w / 2 - .05), .42, 0), .028, .02, 'wood') for s in (-1, 1)] + [bar((-w / 2 + .05, .2, .54), (w / 2 - .05, .2, .54), .02, .015, 'wood')]
    return split(L, 'menu')

# ---------- 5 green and clutter
def leafmat(): return need('leafcut', art=True, alpha=True, rough=.55)
def leaf(kind, base, az, tilt, l, w, droop=.4, seed=0, tint_=1.0, fold=.18, nv=3):
    """one leaf: from base outwards to azimuth az (degrees), tilt degrees above the ground, hanging down towards its tip"""
    u, s = V3(math.cos(rad(az)), math.sin(rad(az)), 0), V3(-math.sin(rad(az)), math.cos(rad(az)), 0); P = np.zeros((3, nv + 1, 3)); p = V3(*base); a = rad(tilt); W = np.zeros((nv + 1, 3)); W[0] = p; N = []
    for i in range(nv + 1):
        t = u * math.cos(a) + V3(0, 0, math.sin(a)); N.append(np.cross(s, t) * -1); W[i] = p; p = p + t * l / nv; a -= droop / nv * 1.6
    for i in range(3): P[i] = W + s * (i - 1) * -w / 2 + np.array(N) * (abs(i - 1) * w * fold)
    o = lay(P, leafmat(), art('leaf', .22 * min(1, w / l * 1.6) if kind in ('blade', 'stripe') else .22, .22 if kind not in ('blade', 'stripe') else .5, 560 if kind in ('twig', 'bloom', 'herb', 'frond') else 420, kind=kind, seed=seed)); return tint(o, [tint_ * q for q in (1, 1, .95)]) if tint_ != 1 else o
def scallions(w, d, n=26, seed=0, z=0, h=.26):
    r = rng(seed); L = []
    for i in range(n): x, y = r.uniform(-w / 2, w / 2), r.uniform(-d / 2, d / 2); a = r.uniform(0, 360); L += [leaf('blade', (x, y, z), a + 140 * k, r.uniform(68, 86), h * r.uniform(.7, 1.15), .016, r.uniform(.1, .9), 0, r.uniform(.75, 1.05), .3, 3) for k in range(2)]
    return L
def pot(r=.14, h=.24, style=0, soil=True):
    """style 0 terracotta, 1 glazed, 2 black nursery pot, 3 old paint bucket"""
    m = ['plaster:#b5603c', 'gloss:#2f5560', 'plastic:#26282a', 'satin:#d8d6cc'][style]; b = r * [.7, .78, .72, .96][style]; L = [turn([(0, 0), (b, 0), (r * .93, h * .8), (r * 1.02, h * .81), (r * 1.04, h * .985), (r * 1.01, h), (r * .92, h), (r * .88, h * .86)], 14, m=m)]
    if soil: L.append(turn([(r * .89, h * .87), (r * .5, h * .9), (0, h * .92)], 10, m='matte:#33261b', angle=80))
    if style == 0: L.append(turn([(0, .0), (r * .98, .0), (r * 1.06, .028), (r * 1.0, .028), (r * .94, .008), (0, .008)], 14, m=m))
    return L
@shared
def potted_plant(kind=0, seed=0, small=False):
    """0 snake plant, 1 giant taro, 2 money tree, 3 bougainvillea bush; pot style by seed. small: for sills and cages, about 0.45 m high"""
    r = rng(seed * 7 + kind); st = [0, 0, 1, 2, 3][int(r.integers(5))]; h = r.uniform(.2, .26); R = r.uniform(.12, .15); z = h * .9; L = dirt(weld(pot(R, h, st), 'pot'), .4, .08, seed); G = []; tn = lambda: r.uniform(.72, 1.08)
    if kind == 0:
        for i in range(11): a = i * 137.5; q = R * .55 * math.sqrt((i + .5) / 11); G.append(leaf('stripe', (q * math.cos(rad(a)), q * math.sin(rad(a)), z), a, 88 - 20 * q / R + r.normal() * 3, r.uniform(.28, .56), .055, .12, i % 2, tn(), .16, 3))
    elif kind == 1:
        for i in range(8): a = i * 137.5 + r.normal() * 8; t = 78 - i * 5; l = r.uniform(.26, .46); e = V3(math.cos(rad(a)) * math.cos(rad(t)) * l, math.sin(rad(a)) * math.cos(rad(t)) * l, z + math.sin(rad(t)) * l); G += [tube([(0, 0, z - .01), tuple(e * [.45, .45, 1] + [0, 0, -.25 * (e[2] - z)]), tuple(e)], .005, 3, 'satin:#5f8a3f', caps=False), leaf('heart', tuple(e - V3(math.cos(rad(a)), math.sin(rad(a)), 0) * .03), a, 12 - i * 3, r.uniform(.2, .3), r.uniform(.17, .24), .9, 0, tn(), .12, 3)]
    elif kind == 2:
        H = r.uniform(.34, .5); G += [tube([(math.cos(k * 2.1 + t * 7) * .016, math.sin(k * 2.1 + t * 7) * .016, z - .02 + t * H) for t in np.linspace(0, 1, 9)], np.linspace(.02, .012, 9), 5, 'wood:#c9b08a', caps=False) for k in range(3)]
        for i in range(7): a = i * 137.5; t = 72 - i * 9; l = r.uniform(.1, .2); e = V3(math.cos(rad(a)) * math.cos(rad(t)) * l, math.sin(rad(a)) * math.cos(rad(t)) * l, z + H - .03 + math.sin(rad(t)) * l); G.append(tube([(0, 0, z + H - .04), tuple(e)], .004, 3, 'satin:#6f8f4a', caps=False)); c = tn(); G += [leaf('oval', tuple(e), a + k * 62, 14 - abs(k) * 6, r.uniform(.13, .19), .062, .8, 0, c, .14, 2) for k in range(-2, 3)]
    else:
        G.append(tube([(0, 0, z - .02), (.01, 0, z + .1), (-.01, .01, z + .24)], np.array([.012, .01, .006]), 5, 'wood:#a8906a'))
        for i in range(22): a = i * 137.5; t = 82 - i * 4.4; G.append(leaf('bloom' if i % 4 else 'twig', (0, 0, z + .04 + .2 * ((i * .37) % 1)), a, t, r.uniform(.26, .42), r.uniform(.24, .32), .8, i % 2, tn(), .08, 2))
    o = weld([L] + G, 'plant'); return [bend(o, lambda p: p * .72)] if small else [o]
@shared
def planter_foam(seed=0, crop=''):
    """styrofoam box planted as on every roof: scallion, herb, or taro leaves"""
    r = rng(seed); crop = crop or ['scallion', 'herb', 'mix'][seed % 3]; w, d, h = .56, .38, .26; b = foam_box(open=True, seed=seed, h=h + .03); L = b + [heap(w - .06, d - .06, .025, seed, 7, 'matte:#33261b', .006, h - .055, flat=False)]; z = h - .045
    if crop != 'herb': L += scallions((w - .14) * (1 if crop == 'scallion' else .45), d - .14, 30 if crop == 'scallion' else 14, seed, z) if crop == 'scallion' else move(scallions(.18, d - .14, 14, seed, z), (-.13, 0, 0))
    if crop != 'scallion': L += [leaf('herb', (r.uniform(-.2, .2) if crop == 'herb' else r.uniform(.02, .2), r.uniform(-.11, .11), z), i * 137.5, r.uniform(48, 86), r.uniform(.15, .25), r.uniform(.13, .19), .5, i % 3, r.uniform(.75, 1.1), .1, 2) for i in range(24 if crop == 'herb' else 13)]
    return [weld(L, 'planter')]
@shared
def broom(lean=0, color='#b8322a'):
    """straw broom standing on its bristles, 1.25 m; lean: degrees backwards (against a wall)"""
    L = [tube([(0, 0, .34), (0, 0, 1.25)], .012, 7, 'wood:#f0d8a8'), turn([(.012, .3), (.024, .3), (.026, .34), (.022, .38), (.012, .4)], 8, m='plastic:' + color)]; n = 16; P = np.array([[((.02 + .11 * t) * math.cos(a) * (1 + .1 * (i % 2)), (.014 + .03 * t) * math.sin(a) * (1 + .25 * (i % 2)), .32 - .32 * t + .006 * (i % 3) * (t > .9)) for t in (1, .55, .15, 0)] for i, a in enumerate(np.arange(n) * TAU / n)]); o = surf(P, 'wood:#dccfa6', True, angle=20); L += [o, mesh('ends', P[:, 0], [list(range(n))[::-1]], None, 'wood:#7a5a30'), turn([(.034, .272), (.034, .284)], 8, m='plastic:' + color)]; o = bend(L[-1], lambda p: p * [1.2, .7, 1]); g = [weld(L, 'broom')]; lean and g[0].data.transform(Matrix.Rotation(rad(-lean), 4, 'X')); return g
@shared
def mop(lean=0):
    r = rng(1); L = [tube([(0, 0, .22), (0, 0, 1.3)], .012, 7, 'painted:#5f8fb0'), turn([(0, .17), (.045, .17), (.05, .2), (.03, .26), (.012, .27)], 10, m='plastic:#d8d4c6')]
    for i in range(26): a = i * TAU / 26; k = r.uniform(.8, 1.25); L.append(tube([(.035 * math.cos(a), .035 * math.sin(a), .19), (.075 * k * math.cos(a), .075 * k * math.sin(a), .1), (.12 * k * math.cos(a + .2), .12 * k * math.sin(a + .2), .012)], .009, 3, 'matte:' + hexk('#c9c2ae', r.uniform(.6, 1)), caps=False))
    g = [weld(L, 'mop')]; lean and g[0].data.transform(Matrix.Rotation(rad(-lean), 4, 'X')); return g
@shared
def hose_coil(color='#3f8a5a', r=.2, turns=5, wall=False, seed=0):
    """garden hose lying in rings, end on the ground; wall=True: hanging on a hook, hook at z = 0.5"""
    q = rng(seed); n = 14; P = []
    for i in range(turns * n + 1): a = i * TAU / n; k = i // n; R = r + .02 * math.sin(k * 2.1) + .012 * math.sin(a * 2 + k); P.append((R * math.cos(a), R * math.sin(a) * .95, .013 + .0215 * (i / n) * (.62 if k else .3)))
    if wall: P = [(x, -.03 - z * .8, .5 - r + y - .1 * max(0, -y / r) * .5) for x, y, z in P]; L = [tube(P, .012, 5, 'plastic:' + color), tube([(0, 0, .5), (0, -.13, .5), (0, -.14, .53)], .008, 5, 'zinc'), tube([P[0], (P[0][0] + .02, -.035, .12), (P[0][0] + .05, -.05, 0)], .012, 5, 'plastic:' + color)]
    else: e = P[0]; L = [tube(P[::-1] + [(r + .01, -.1, .013), (r + .12, -.3, .013), (r + .32, -.32, .013)], .012, 5, 'plastic:' + color), tube([(r + .32, -.32, .013), (r + .38, -.315, .013)], .016, 6, 'brass')]
    return [weld(L, 'hose')]
@shared
def umbrella(open=True, colors=('#b8463a', '#efe6d0'), R=1.1, h=2.25, base=True, seed=0):
    """market umbrella with 8 panels and a weight at the foot; open=False: folded and tied"""
    L = [tube([(0, 0, .05), (0, 0, h)], .019, 8, 'zinc')]; n = 8
    if open:
        for i in range(n):
            a0, a1 = i * TAU / n, (i + 1) * TAU / n; m = 'tarp:' + colors[i % len(colors)]; P = np.zeros((5, 5, 3)); V = np.zeros((5, 2, 3))
            for u in range(5):
                t = u / 4; a = a0 + (a1 - a0) * t; c = math.cos(math.pi / n) / math.cos(a - (a0 + a1) / 2)
                for v in range(5): q = v / 4; s = math.sin(math.pi * t); rr = R * (1 - q) * c + .02 * q; P[u, v] = rr * math.cos(a), rr * math.sin(a), h - .02 - (1 - q) ** 1.35 * .42 - .035 * s * (1 - q) * (.4 + q)
                b = P[u, 0]; V[u] = [b + V3(0, 0, -.11 - .03 * s), b]
            L += [surf(P, m), surf(V, m)]; L.append(tube([(0, 0, h - .05), (R * .5 * math.cos(a0), R * .5 * math.sin(a0), h - .2), (R * math.cos(a0), R * math.sin(a0), h - .45)], .006, 4, 'zinc', caps=False)); L.append(tube([(.02 * math.cos(a0), .02 * math.sin(a0), h - .75), (R * .5 * math.cos(a0), R * .5 * math.sin(a0), h - .2)], .005, 4, 'zinc', caps=False))
        L += [cyl(.032, .06, 8, (0, 0, h - .78), 'plastic:#2a2a2a', 0), turn([(.03, h - .03), (.03, h), (.012, h + .03), (0, h + .035)], 8, m='plastic:#2a2a2a')]
    else:
        k = 32; Z = [(.02, h), (.045, h - .12), (.07, h - .4), (.062, h - .62), (.095, h - .95), (.12, h - 1.2)]
        for i in range(n):
            c = colors[i % len(colors)]; P = np.array([[(rr * (1 + (.3 if j % 2 else -.18) * min(1, z_ / 4)) * math.cos((i + j / 4) * TAU / n + z_ * .09), rr * (1 + (.3 if j % 2 else -.18) * min(1, z_ / 4)) * math.sin((i + j / 4) * TAU / n + z_ * .09), z + (.03 * (j % 2) if z_ == 5 else 0)) for z_, (rr, z) in enumerate(Z)][::-1] for j in range(5)]); L.append(surf(P, 'tarp:' + c, angle=30))
        L.append(turn([(.073, h - .64), (.075, h - .6)], 10, m='tarp:#d8c89a'))
    if base: L += [turn([(0, 0), (.2, 0), (.21, .02), (.19, .11), (.17, .125), (.03, .13), (.028, .3), (.02, .3)], 16, m='concrete:#b9b4a8'), place(cyl(.008, .06, 6, m='zinc', bevel=0), (.02, 0, .25), (0, 90, 0))]
    return [dirt(weld(L, 'umbrella'), .4, .15, seed)]
@shared
def newspaper_pile(n=9, seed=0):
    """tied pile of newspapers"""
    r = rng(seed); L = []; z = 0
    for i in range(n): t = r.uniform(.012, .03); c = r.uniform(.72, .95); L.append(box(.39 + r.uniform(-.01, .01), .28 + r.uniform(-.01, .01), t - .0015, (r.uniform(-.008, .008), r.uniform(-.008, .008), z), 'matte:' + hexk('#dcd6c4', c), 0, rot=r.normal() * 1.6)); z += t
    L.append(pic('newsprint', .385, .275, (0, 0, z), m=printed(), ppm=330, lie=True, seed=seed)); L += [tube([(0, -.147, .002), (0, -.147, z + .003), (0, .147, z + .003), (0, .147, .002)], .0025, 4, 'plastic:#b8463a'), tube([(-.203, .01, .002), (-.203, .01, z + .004), (.203, .01, z + .004), (.203, .01, .002)], .0025, 4, 'plastic:#b8463a'), turn([(.0, 0), (.012, .002), (0, .01)], 5, (0, .01, z + .002), 'plastic:#b8463a')]; return [weld(L, 'papers')]
@shared
def water_tower(seed=0, r=.56, name='永順水塔'):
    """stainless roof tank with a domed lid on an angle iron stand, ladder, inlet and outlet pipes; 1.3 m wide, 2.2 m high"""
    z0 = .55; H = 1.25; p = [(0, z0), (r - .02, z0), (r, z0 + .02)]
    for i in range(6): z = z0 + .1 + i * (H - .2) / 5; p += [(r, z - .03), (r + .014, z - .012), (r + .014, z + .012), (r, z + .03)]
    p += [(r, z0 + H - .02), (r + .012, z0 + H - .01), (r + .012, z0 + H + .012), (r - .02, z0 + H + .03), (r * .72, z0 + H + .12), (r * .4, z0 + H + .17), (r * .36, z0 + H + .175)]; q = z0 + H + .175; L = [turn(p, 28, m='steel', angle=45), turn([(r * .36, q - .01), (r * .4, q - .005), (r * .4, q + .03), (r * .36, q + .045), (0, q + .06)], 16, m='steel'), tube([(-.06, 0, q + .05), (-.06, 0, q + .085), (.06, 0, q + .085), (.06, 0, q + .05)], .007, 5, 'steel', round_=.015)]; g = 'painted:#6d7a78'; e = r * .74
    for x in (-e, e):
        for y in (-e, e): L += [box(.055, .007, z0 - .055, (x, y - np.sign(y) * .0, .01), g, 0), box(.007, .055, z0 - .055, (x + np.sign(x) * .024, y - np.sign(y) * .024, .01), g, 0), box(.13, .13, .012, (x, y, 0), g, 0), bolt((x + .04, y + .04, .012), .01, (0, 0, 0)), bolt((x - .04, y - .04, .012), .01, (0, 0, 0))]
    for s in (-1, 1): L += [box(2 * e + .1, .05, .055, (0, s * e, z0 - .055), g, .003), box(.05, 2 * e + .1, .055, (s * e, 0, z0 - .055), g, .003), bar((-e, s * e, .08), (e, s * e, z0 - .08), .035, .007, g), bar((s * e, -e, .08), (s * e, e, z0 - .08), .007, .035, g)]
    L += [box(2 * e, .05, .04, (0, y, z0 - .042), g, 0) for y in (-.14, .14)]; y = -r - .075; L += [tube([(x, y, 0), (x, y, z0 + H + .05), (x, y + .12, z0 + H + .12), (x, -r * .72, z0 + H + .11)], .013, 6, 'steel', round_=.05) for x in (.1, .4)] + [tube([(.1, y, z), (.4, y, z)], .01, 5, 'steel') for z in np.arange(.25, z0 + H, .27)] + [tube([(x, y, z), (x, -math.sqrt(r * r - x * x) + .004, z)], .009, 4, 'steel') for x in (.1, .4) for z in (.8, 1.55)]
    b = 'plastic:#b4b9b4'; L += [tube([(-r - .09, -.1, 0), (-r - .09, -.1, z0 + H - .12), (-r + .03, -.07, z0 + H - .12)], .02, 7, b, round_=.06), tube([(-.25, -.3, z0 + .02), (-.25, -.3, .3), (-.25, -r - .16, .3), (-.25, -r - .16, 0)], .024, 7, b, round_=.05), box(.05, .05, .07, (-.25, -r * .85, .265), 'brass', .01), place(turn([(.0, 0), (.035, .002), (.035, .014), (0, .016)], 8, m='plastic:#b8281e'), (-.25, -r * .85, .35)), tube([(r - .02, .2, z0 + H - .06), (r + .1, .22, z0 + H - .06), (r + .1, .22, z0 + H - .3)], .016, 6, b, round_=.04)]
    a = np.radians(np.linspace(-134, -98, 7)); L.append(lay(np.array([[((r + .016) * math.cos(t), (r + .016) * math.sin(t), z) for z in (z0 + .42, z0 + .95)] for t in a]), ink(), art('lettering', .3, .53 * .98, 200, text=name, vert=True, fg='#1f4f8f', a=.85, wear=.4))); return [dirt(weld(L, 'water_tower'), .45, .3, seed, all_=.12)]
@shared
def antenna(h=2.2, seed=0):
    """old roof aerial on a mast with stays"""
    L = [tube([(0, 0, 0), (0, 0, h)], .016, 7, 'zinc'), box(.16, .16, .012, (0, 0, 0), 'zinc', 0), tube([(-.62, 0, h - .1), (.62, 0, h - .1)], .011, 5, 'zinc')] + [tube([(x, -l, h - .088), (x, l, h - .088)], .0055, 4, 'zinc') for x, l in zip(np.linspace(-.6, .6, 9), np.linspace(.46, .2, 9))] + [tube([(-.3, -.36, h - .1), (-.3, .36, h - .1), (-.27, .36, h - .1), (-.27, -.36, h - .1)], .006, 4, 'zinc', True), box(.05, .05, .04, (-.28, 0, h - .13), 'plastic:#2a2a2a', 0), cable((-.28, 0, h - .13), (.012, -.02, h - .7), .1, .004, 8, 'rubber:#17181a'), tube([(.02, -.012, h - .7), (.02, -.012, 0)], .004, 4, 'rubber:#17181a')] + [tube([(0, 0, h * .62), (.7 * math.cos(a), .7 * math.sin(a), 0)], .002, 3, 'zinc', caps=False) for a in (.5, 2.6, 4.7)]; o = weld(L, 'antenna'); return [bend(o, lambda p: p + np.stack([.012 * np.maximum(p[:, 2] - .5, 0) ** 2, 0 * p[:, 0], 0 * p[:, 0]], 1))]
@shared
def satellite_dish(r=.36, seed=0):
    """small dish on a foot, 0.95 m high, looking up to the front"""
    n = 20; t = np.linspace(0, 1, 5); f = lambda q, k: [(r * u, .42 * r * u * u + k) for u in q]; d = turn(f(t, 0) + [(r, .42 * r + .006)] + f(t, .006)[::-1], n, m='painted:#cfd2cc', angle=50); M = Matrix.Translation((0, -.05, .62)) @ Matrix.Rotation(rad(52), 4, 'X'); d.matrix_world = M; q = lambda *p: tuple(M @ Vector(p)); L = [d, tube([(0, 0, 0), (0, 0, .58), (0, -.03, .62)], .022, 8, 'zinc'), box(.26, .26, .012, (0, 0, 0), 'zinc', 0), box(.09, .06, .12, (0, -.012, .56), 'zinc', .004), tube([q(0, -r, .42 * r), q(0, -r * .75, r * .95), q(0, -.05, r * 1.1)], .009, 5, 'zinc'), tube([q(0, -.06, r * 1.1), q(0, .0, r * .98)], .028, 8, 'plastic:#e0e0da'), cable(q(0, -.05, r * 1.1), (.0, -.03, .3), .1, .004, 8, 'rubber:#17181a')] + [bolt((x, y, .012), .01, (0, 0, 0)) for x in (-.1, .1) for y in (-.1, .1)]; return [dirt(weld(L, 'dish'), .3, .2, seed, all_=.35)]
def cloth(): return need('cloth', rough=.95, two=True)
@shared
def garment(kind='tee', color='#d9d6cc', seed=0):
    """washing on a hanger, hook at the origin, hanging down: tee, shirt, trousers, towel, vest. Bodies, sleeves and legs are flat tubes with falling folds; the folds are also darkened in the vertex colour, the light is stored per vertex"""
    r = rng(seed); m = cloth() + ':' + color; q = r.uniform(0, 6, 9); L = []; sm = lambda t, K: np.interp(t, np.linspace(0, 1, len(K)), K)
    def shell(K, n, rows, amp, neck=0, dip=(.05, .012), hem=.007, slope=0, knee=0):
        """K: stations from the top down, each (middle x, middle z, direction of the width (x, z), half width, half depth, folds 0..1); neck: half width of the opening at the top"""
        K = np.array(K, float); T = np.linspace(1, 0, rows); a = -np.arange(n) * TAU / n + .01; a = a[::-1]; c, s = np.cos(a), np.sin(a); P, C = [], []
        for t in T:
            x, z, ux, uz, w, d, k = (sm(t, K[:, i]) for i in range(7)); l = math.hypot(ux, uz); X = w * np.sign(c) * np.abs(c) ** .75; f = .55 * np.sin(X * 47 + q[0] + z * 2.5 + (s > 0) * 2.3) + .45 * np.sin(X * 27 + q[1] - z * 4 + (s > 0) * 1.1); e = np.abs(s) ** .5; Y = np.sign(s) * e * (d + amp * k * f) + .5 * d * math.sin(z * 5 + q[2]) * k
            if knee: g = math.exp(-((z + knee) / .11) ** 2) * .5; f = f * (1 - g) + g * np.sin(z * 95 + X * 14); Y = Y + np.sign(s) * e * .005 * g * f
            top = np.clip(1 - t * 2.6, 0, 1); dz = -slope * np.abs(X) * top
            if neck: o = np.clip(1 - np.abs(X) / neck, 0, 1) ** .6 * np.clip(1 - t * 7, 0, 1); dz = dz - o * np.where(s < 0, *dip); Y = Y + np.sign(s) * o * .022
            dz = dz + hem * np.sin(X * 19 + q[3] + (s > 0) * 2) * np.clip(t * 6 - 5, 0, 1); P.append(np.stack([x + X * ux / l, Y, z + X * uz / l + dz], 1)); C.append(1 - (.42 - .34 * f) * np.clip(k * 1.1, 0, 1) * e - .1 * (e < .4))
        P = np.array(P).transpose(1, 0, 2); C = np.array(C).T.reshape(-1); o = surf(P, m, cu=True, angle=75); shade(o, lambda p: C if len(p) == len(C) else np.ones(len(p))); L.append(o); return P
    if kind != 'towel': L += [tube([(0, 0, 0), (.012, 0, .02), (.024, 0, 0), (0, 0, -.03), (0, 0, -.055), (-.18, 0, -.108), (.18, 0, -.108), (0, 0, -.055)], .0025, 4, 'plastic:#5f8fc0', caps=False)]
    if kind in ('tee', 'shirt', 'vest'):
        v = kind == 'vest'; g = [(0, -.056, 1, 0, w, d, k) for w, d, k in (((.112, .007, 0), (.125, .02, .2), (.172, .034, .55), (.176, .04, .85), (.186, .044, 1)) if v else ((.197, .007, 0), (.205, .026, .25), (.2, .037, .6), (.205, .042, .9), (.216, .046, 1)))]
        g = [(a, z, *b) for (a, _, *b), z in zip(g, (-.056, -.2, -.35, -.5, -.67 if kind != 'shirt' else -.74))]; P = shell(g, 30, 9, .015, .085 if v else .072, (.1, .05) if v else (.052, .014), slope=.3)
        if kind != 'vest':
            for e in (-1, 1):
                j = [(e * .19, -.192, 0, 1, .07, .016, .1), (e * .222, -.262, .62, .78, .078, .024, .5), (e * .244, -.345, .9, .42, .082, .027, .8)] if kind == 'tee' else [(e * .19, -.192, 0, 1, .07, .016, .1), (e * .235, -.33, .95, .3, .072, .026, .6), (e * .256, -.5, 1, .05, .062, .024, .9), (e * .25, -.66, 1, -.04, .052, .021, .9), (e * .244, -.735, 1, -.04, .043, .014, .3)]
                if e < 0: j = [(a, b, c, -d, *f) for a, b, c, d, *f in j]; j[0] = (j[0][0], j[0][1], 0, -1, *j[0][4:])
                shell(j, 16, 5 if kind == 'tee' else 9, .008, hem=.004)
        if kind == 'shirt':
            i = int(np.argmin(np.abs(P[:, 0, 0]) + 9 * (P[:, 0, 1] > 0))); L += [ball(.0055, tuple(P[i, k] + (0, -.004, 0)), 'plastic:#efece2', 6) for k in range(1, 9)] if 'ball' in globals() else [tube([tuple(P[i, k] + (0, -.004, 0)) for k in range(1, 9)], .0028, 4, 'plastic:#e8e4da', caps=False)]
    elif kind == 'trousers':
        shell([(0, -.108, 1, 0, .172, .016, .1), (0, -.2, 1, 0, .18, .034, .35), (0, -.3, 1, 0, .184, .042, .5), (0, -.375, 1, 0, .184, .04, .6)], 28, 5, .008)
        for e in (-1, 1): shell([(e * .092, -.35, 1, 0, .09, .036, .5), (e * .096, -.5, 1, 0, .086, .034, .7), (e * .099, -.72, 1, 0, .08, .031, .7), (e * .103, -1.0, 1, 0, .082, .03, .9)], 16, 10, .008, knee=.66)
    else:
        for e, l, k in ((-1, .54, 9), (1, .42, 7)):
            u = np.linspace(-1, 1, 19)[::-e]; P, C = [], []
            for t in np.linspace(1, 0, k): f = .6 * np.sin(u * 7.2 + q[4] + e) + .4 * np.sin(u * 12.5 + q[5] + t * 1.5); h = min(1, t * 1.6); P.append(np.stack([u * .175 * (.93 + .07 * t), e * (.015 + .012 * h) + e * .013 * h * f, np.full(19, .014 - l * t) + .006 * np.sin(u * 5 + q[6]) * (t > .95) - .012 * (t == 0)], 1)); C.append((1 - (.4 - .32 * f) * h) * (.62 if .8 < t < .93 else 1))
            C = np.array(C).T.reshape(-1); o = surf(np.array(P).transpose(1, 0, 2), m, angle=75); shade(o, lambda p: C if len(p) == len(C) else np.ones(len(p))); L.append(o)
        L.append(surf(np.array([[(x, y, .002 + .013 * math.cos(y / .016 * 1.5)) for y in np.linspace(-.016, .016, 5)] for x in np.linspace(-.163, .163, 7)]), m, angle=80))
    return tag([weld(L, 'garment')], mode='vert', soft=1)
def clothesline(w=2.4, h=1.75, seed=0, poles=True, n=6):
    """bamboo pole or line with washing between two stands; poles=False: line only, its height at z = h. Garments are objects of their own"""
    r = rng(seed); L = [tube([(-w / 2 - .1, 0, h), (w / 2 + .1, 0, h)], .014, 7, 'painted:#b9c0ba')]
    if poles: L += [x for s in (-1, 1) for x in (tube([(s * w / 2, -.28, 0), (s * w / 2, 0, h - .015), (s * w / 2, .28, 0)], .013, 6, 'zinc', round_=.05), tube([(s * w / 2, -.17, h * .4), (s * w / 2, .17, h * .4)], .01, 6, 'zinc'), box(.05, .05, .03, (s * w / 2, -.28, 0), 'rubber:#1c1c1c', 0), box(.05, .05, .03, (s * w / 2, .28, 0), 'rubber:#1c1c1c', 0))]
    G = []; K = ['tee', 'towel', 'trousers', 'shirt', 'vest', 'tee', 'towel']; C = ['#d9d6cc', '#4a6f8f', '#3a3f4a', '#c9b48a', '#e6e2d6', '#8c4a42', '#7fa08a', '#c98a9a']; o = int(r.integers(7))
    for i in range(n): k = K[(i + o) % 7]; G += move(garment(k, C[int(r.integers(8))], int(r.integers(4))), ((i + .5) / n * w - w / 2, 0, h - (.004 if k != 'towel' else -.012)), r.normal() * 14 if k != 'towel' else r.normal() * 3)
    return [weld(L, 'clothes_stand')] + G
def wall_fan(color='#7f9a8c', r=.24, rpm=420, tilt=12, seed=0):
    """wall fan 0.5 m wide, middle at z = 0.36; the blades are an object of their own with role='spin'"""
    m = 'painted:' + color; c = V3(0, -.34, .36); W = 'painted:#c4c8c0'; F = lambda q, y, n=18: [(q * math.cos(t), y, q * math.sin(t)) for t in np.arange(n) * TAU / n]
    B = [mesh('b', [(math.cos(t) * a - math.sin(t) * b, y, math.sin(t) * a + math.cos(t) * b) for a, b, y in ((.03, -.03, .0), (r * .6, -.09, -.018), (r * .9, -.05, -.016), (r * .88, .055, .012), (r * .5, .06, .014), (.03, .02, .008))], [[0, 1, 5], [1, 4, 5], [1, 2, 3], [1, 3, 4]], None, 'plastic:#6fa3b0') for t in np.arange(3) * TAU / 3]; B += [mesh('b2', [v.co[:] for v in b.data.vertices], [list(p.vertices)[::-1] for p in b.data.polygons], None, 'plastic:#6fa3b0') for b in B]; [bend(b, lambda p: p + [0, .0015, 0]) for b in B[3:]]; B.append(place(turn([(0, 0), (.036, 0), (.036, .02), (.028, .032), (0, .036)], 10, m='plastic:#4f7f8c'), (0, .012, 0), (90, 0, 0))); b = weld(B, 'fan_blades')
    G = [tube(F(q, y), .0028, 3, W, True) for q, y in ((r * .3, -.062), (r * .62, -.056), (r * .9, -.036), (r * .62, .05), (r * .9, .034))] + [tube(F(r, 0, 22), .006, 4, W, True)] + [tube([(math.cos(t) * r * .2, -.063, math.sin(t) * r * .2), (math.cos(t) * r * .7, -.054, math.sin(t) * r * .7), (math.cos(t) * r, 0, math.sin(t) * r), (math.cos(t) * r * .7, .048, math.sin(t) * r * .7), (math.cos(t) * r * .25, .056, math.sin(t) * r * .25)], .0022, 3, W, caps=False) for t in np.arange(16) * TAU / 16] + [place(turn([(0, 0), (.05, 0), (.052, .004), (0, .012)], 12, m='satin:#b8322a'), (0, -.06, 0), (90, 0, 0)), place(turn([(0, 0), (.055, .004), (.065, .02), (.062, .11), (.045, .13), (0, .135)], 14, m=m), (0, .185, 0), (90, 0, 0))]
    M = Matrix.Translation(tuple(c)) @ Matrix.Rotation(rad(tilt), 4, 'X')
    for o in G + [b]: o.matrix_world = M @ o.matrix_world
    G += [box(.13, .02, .2, (0, -.01, .2), m, .006), tube([(0, -.02, .3), (0, -.1, .3), (0, -.2, .33)], .018, 7, m, round_=.03), box(.07, .05, .09, (0, -.19, .29), m, .008), cable((.0, -.02, .22), (.012, -.012, 0), -.0, .004, 4, 'rubber:#1a1b1c'), tube([(.05, -.17, .3), (.05, -.17, .02)], .0015, 3, 'matte:#d8d4c6', caps=False), turn([(0, 0), (.007, .004), (.006, .02), (0, .024)], 6, (.05, -.17, .0), 'plastic:#b8322a')]
    b['role'] = 'spin'; b['rpm'] = rpm; return [weld(G, 'wall_fan'), b]
