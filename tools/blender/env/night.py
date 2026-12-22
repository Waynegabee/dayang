"""夜市尾巷: the dead end of a night market, two in the morning. North: shop, stall in front of a fire lane, claw machines; east: the alley bends away to the market's arch; west: an old arcade; south: house fronts nobody sees."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import props_street as P, props_vehicle as V
V.kit_cache = lambda: {k: v for k, v in S['cache'].items() if not isinstance(v, list)} # props_street keeps lists in the same cache
WARM, COLD, MAG, TEAL = '#ffb765', '#d8ecff', '#ff3a62', '#2fd0be'
begin('night', fog='#191020', fd=.021, hemi=['#c08f98', '#15121c', .42], key=['#ffe2bc', 95, [.8, 6.2, 2]], fills=[['#ff3b5c', 24, [-6, 3, -2]], ['#29b3a6', 15, [3.4, 2.5, -3.2]]], rim=['#ffa27c', 1.0], wet=.5, env=.3, amb=('#54487c', 1.1), lintel=2.6)
R = np.random.default_rng(7); rnd = lambda a, b: float(R.uniform(a, b)); pick = lambda *l: l[int(R.integers(len(l)))]
floor('asphalt', 2.5, '#aeb3c2', 'ground', 16)

# ---------- building houses: a wall runs from a to b (left to right for somebody looking at it)
def wall(a, b, z0, z1, m, holes=(), grid=.9, dirt=.5, foot=True, seed=0, lm=1):
    """front with openings (s0, s1, z0, z1) in metres along the wall and height; dirt rises from the ground and runs down under the top"""
    l = math.hypot(b[0] - a[0], b[1] - a[1]); cut = lambda lo, hi, e: sorted({round(v, 4) for v in [*np.linspace(lo, hi, max(2, round((hi - lo) / grid) + 1)), *[x for x in e if lo < x < hi]]}); X, Z = cut(0, l, [x for h in holes for x in h[:2]]), cut(z0, z1, [z for h in holes for z in h[2:]]); f = []; uv = []; n = len(X)
    for j in range(len(Z) - 1):
        for i in range(n - 1):
            x, z = (X[i] + X[i + 1]) / 2, (Z[j] + Z[j + 1]) / 2
            if any(h[0] < x < h[1] and h[2] < z < h[3] for h in holes): continue
            q = [j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i]; f.append(q); uv += [(X[k % n], Z[k // n]) for k in q]
    o = mesh('wall', [(x, 0, z) for z in Z for x in X], f, uv, m); t = P.wob; shade(o, lambda p: np.clip(1 - dirt * ((np.exp(-(p[:, 2] - z0) / .45) * .7 if foot else 0) + .28 * (.5 + .5 * t(p, seed, 1.1)) + np.exp(-(z1 - p[:, 2]) / .5) * .35), .1, 1)); o['lm'] = lm; return move(o, (*a, 0), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))
def on(a, b):
    """puts things on such a wall: s along it, z up, out in front of it"""
    l = math.hypot(b[0] - a[0], b[1] - a[1]); d = ((b[0] - a[0]) / l, (b[1] - a[1]) / l); g = math.degrees(math.atan2(d[1], d[0]))
    def put(objs, s, z=0, out=0, rot=0): return move(objs, (a[0] + d[0] * s + d[1] * out, a[1] + d[1] * s - d[0] * out, z), g + rot)
    put.l = l; put.at = lambda s, z, out=0: (a[0] + d[0] * s + d[1] * out, a[1] + d[1] * s - d[0] * out, z); return put
def lamp(p, c, I, **k): return light('point', p, c, I, k.pop('size', .06), **k)
def keep(o): d = o.data; d.transform(o.matrix_world); d.use_fake_user = True; bpy.data.objects.remove(o); return d
def fresh(d): """object at the origin that shares a finished mesh"""; o = bpy.data.objects.new(d.name, d); bpy.context.scene.collection.objects.link(o); return [o]
_w = {}
def pane(w, h, kind, seed=0):
    """plain window for the upper floors, frame and bars painted; kind: dark, warm, cold, tv"""
    k = (w, h, kind, seed)
    if k not in _w: _w[k] = keep(join([box(w + .1, .1, .07, (0, -.05, -.06), 'castwall:#9a958c', 0), box(w + .1, .08, .05, (0, -.04, h), 'castwall:#8a857c', 0), plane(w, h, (0, -.012, 0), printed(0 if kind == 'dark' else 1.1), art=art('farwin', w, h, 90, seed=seed, tone=kind))], 'pane'))
    return fresh(_w[k])
def pipe(put, s, z0, z1, r=.05, c='#8f938d', out=.09):
    """rain pipe with sockets"""
    put([join([tube([(0, -out, z0), (0, -out, z1)], r, 7, 'painted:' + c)] + [tube([(0, -out, z), (0, -out, z + .09)], r * 1.22, 7, 'painted:' + c) for z in np.arange(z0 + .5, z1, 3.1)] + [box(.03, out, .03, (0, -out / 2, z), 'painted:' + c, 0) for z in np.arange(z0 + .8, z1, 3.1)], 'pipe')], s)
def canopy(put, s, w, z, c, d=1.1):
    """sheet roof over a row of shop doors, light version for the distance"""
    a = sheet(w, d, (0, 0, 0), 'painted:' + c, .22, .014, 'trap'); a.matrix_world = Matrix.Translation((0, -d, z)) @ Matrix.Rotation(rad(-76), 4, 'X'); b = dup(a)[0]; b.matrix_world = Matrix.Translation((0, 0, -.004)) @ a.matrix_world @ Matrix.Rotation(rad(180), 4, 'Z'); put([join([a, b] + [P.bar((x, 0, z - .2), (x, -d + .05, z - .02), .03, .03, 'painted:#4a514e') for x in np.linspace(-w / 2 + .1, w / 2 - .1, max(2, round(w / 2.2)))], 'canopy')], s)
def closed(put, s, w, h, c, text='', seed=0, z=0):
    """closed roller door, light version for the distance"""
    L = [sheet(w, h, (0, -.03, z), 'painted:' + c, .1, .012, 'slat'), box(w + .2, .28, .36, (0, -.14, z + h), 'painted:' + P.hexk(c, .75), .01)] + [box(.08, .09, h, (q * (w / 2 + .04), -.045, z), 'zinc', 0) for q in (-1, 1)]; shade(L[0], lambda p: 1 - .5 * np.exp(-p[:, 2] / .35)); put([join(L, 'closed')], s); text and put(tag(decal('lettering', .8 * len(text), .8, text=text, fg='#b8463a' if seed % 2 else '#e6dcc4', a=.9, wear=.12, ppm=130, seed=seed), lm=2.5), s, z + 1.0, .075)
def storeys(a, b, z0, n, m, seed=0, near=1, lit=.35, H=3.1, lm=.6, skip=(), first=()):
    """upper floors: near = how many get real cages, grilles and air conditioners, the rest plain windows; first: what shines in the windows of the lowest one"""
    global R; R = np.random.default_rng(seed); put = on(a, b); wall(a, b, z0, z0 + n * H, m, seed=seed, foot=False, grid=1.2, lm=lm, dirt=.6); k = max(1, round(put.l / 2.05)); s = put.l / k
    for j in range(n):
        z = z0 + j * H; put(box(put.l + .02, .16, .16, (put.l / 2, -.07, z - .06), 'castwall:#8f8b84', .01), 0)
        for i in range(k):
            if (j, i) in skip: continue
            x = (i + .5) * s; kind = pick('warm', 'warm', 'cold', 'tv') if R.random() < lit else 'dark'; q = R.random(); kind = first[i] if j == 0 and i < len(first) else kind
            if j < near:
                w = pick(1.2, 1.35); put(P.window_grille(w, 1.2, 0 if kind == 'dark' else 1.1, pick('#3f6f5a', '#7d3b34', '#8b8f8a', '#4a5f78'), int(R.integers(4)), int(R.integers(5)), 'warm' if kind == 'dark' else kind), x, z + 1.0)
                if q < .42: put(P.window_cage(w + .35, 1.5, .5, pick('#9aa09c', '#a89c88', '#7f8f8a'), int(R.integers(3))), x, z + .85)
                elif q < .75: put(P.eaves_sheet(w + .4, .6, pick('#5f8a7a', '#8a5a4a', ''), seed=int(R.integers(3))), x, z + 2.26)
                if R.random() < .45: at = x + s * .5 * pick(-1, 1) * .98; .5 < at < put.l - .5 and put(P.ac_unit(seed=int(R.integers(3))), at, z + .25) and put(decal('rust_streak', .4, 1.3, seed=int(R.integers(6)), a=.7), at, max(z0, z - 1.0))
            else: put(pane(1.3, 1.25, kind, int(R.integers(4))), x, z + 1.0)
    for x in (.18, put.l - .2): pipe(put, x, z0, z0 + n * H, .05, pick('#8f938d', '#7d7468'))
    return put
def slab(a, b, d, z, h=.12, m='castwall:#8d8a84', bevel=.01):
    """ceiling or ledge along a wall, d deep behind its front"""
    q = on(a, b); return q(box(q.l, d, h, (q.l / 2, d / 2, 0), m, bevel), 0, z)

# ---------- north, left: the shop
def rack(w=1.15, h=2.0, d=.42, n=4, seed=0):
    r = np.random.default_rng(seed); L = [box(.035, .035, h, (x, y, 0), 'painted:#6f7f86', .002) for x in (-w / 2, w / 2) for y in (.03, d)]; Z = np.linspace(.12, h - .1, n); L += [box(w, d, .025, (0, d / 2 + .02, z), 'painted:#7f8c90', .003) for z in Z]; G = []
    for i, z in enumerate(Z[:-1]):
        x = -w / 2 + .06; z += .025
        while x < w / 2 - .2:
            q = r.random(); y = d / 2
            if q < .4: b = r.uniform(.22, .34); c = P.carton(b, .3, r.uniform(.2, .38), pick('胡椒鹽', '地瓜粉', '竹籤', '紙袋', '辣椒粉'), int(r.integers(5))); G += move(c, (x + b / 2, y, z), r.uniform(-5, 5)); x += b + .03
            elif q < .72: c = P.bottles(4, int(r.integers(3)), ('soy', 'chili', 'oil')); lo, hi = size(c); G += move(c, (x - lo[0], y, z)); x += hi[0] - lo[0] + .03
            else: b = .2; c = [cyl(.09, r.uniform(.18, .26), 14, m='gloss:' + pick('#b8322a', '#d0a12e', '#2f6a58', '#c9c2ae')), move(plane(.13, .1, (0, -.0915, .06), printed(), art=art('label', .13, .1, 420, text=pick('胡椒鹽', '五香粉', '梅粉'))), (0, 0, 0))]; G += move(c, (x + .1, y - .05, z)); x += b
    return [join(L, 'rack'), join(G, 'goods')]
def sack(seed=0, text='地瓜粉', c='#cfc8b4'):
    z = np.linspace(0, 1, 7); r = [np.array([(math.copysign(abs(math.cos(t)) ** .55, math.cos(t)) * .25 * (.82 + .3 * math.sin(math.pi * min(1, k * .9 + .08)) ** .6), math.copysign(abs(math.sin(t)) ** .55, math.sin(t)) * .15 * (.7 + .5 * math.sin(math.pi * min(1, k * .95 + .04)) ** .7) * (.25 if k == 1 else 1), k * .62) for t in np.arange(16) / 16 * 6.2832]) for k in z]; o = P.loft(r, 'tarp:' + c, angle=60); P.bend(o, lambda p: p + .012 * P.wob(p, seed, 9)[:, None]); return [o, *move([decal('lettering', .3, .12, text=text, fg='#8d2f26', a=.8, wear=.3, ppm=240)], (0, -.196, .3))]
def freezer(w=1.25, d=.66, h=.86):
    L = [box(w, d, h - .1, (0, d / 2, .06), 'gloss:#c9cdca', .03, 2), box(w + .02, d + .03, .08, (0, d / 2, h - .04), 'gloss:#d5d8d4', .025, 2), box(w - .1, .01, .14, (0, -.004, .1), 'dark', .002), box(.2, .03, .03, (0, -.03, h - .05), 'satin:#6a7074', .006)] + [box(w - .2, .006, .012, (0, -.01, .12 + i * .025), 'satin:#4a4f52', 0) for i in range(4)]; o = join(L, 'freezer'); o['mode'] = 'map'; return [o, decal('lettering', .7, .2, (0, -.001, .42), text='冷凍庫', fg='#2a5a8c', a=.8, wear=.4), decal('stain', w, .4, (0, -.002, .06), kind='fade', a=.5)]
def shop():
    s = P.shutter(3.02, 2.6, '#7f928c', '收攤', 3, .42); s['panel'] += [tag(decal('lettering', 1.9, .2, (0, .046, .2), text='車庫出入口　請勿停車', fg='#d8cfae', a=.8, wear=.5, ppm=260, kind='text'), role='panel')]; edge(0, s['panel']); edge(0, s['frame']); x0, x1, y0, y1, h = -4.75, -1.68, 3.5, 6.1, 2.72; W = 'plaster:#a9b6ae'
    wall((x0, y1), (x1, y1), 0, h, W, seed=1, lm=1.3); wall((x0, y0), (x0, y1), 0, h, W, seed=2, lm=1.2); wall((x1, y1), (x1, y0), 0, h, W, seed=3, lm=1.2); box(x1 - x0, y1 - y0, .06, ((x0 + x1) / 2, (y0 + y1) / 2, h), 'plywood:#b9b4a8', 0)
    b = on((x0, y1), (x1, y1)); b(rack(1.15, 2.05, seed=2), .68, 0, .5); b(rack(1.1, 1.9, seed=5), 1.88, 0, .48); b(P.menu_board((('地瓜粉', 12), ('胡椒鹽', 8), ('紙袋', 30), ('竹籤', 20)), '叫貨', .42, .6, bg='#d9d2bd'), 2.72, 1.35)
    l = on((x0, y0), (x0, y1)); l(P.gas_cylinder(hose=True), .55, 0, .22); l(P.gas_cylinder('#9a8f6a'), .93, 0, .22, 40); l(P.wall_fan(), .8, 1.55); r = on((x1, y1), (x1, y0)); r(freezer(), .95, 0, .7); r(P.carton_stack(4, 2), .85, .86, .34); r([decal('poster', .4, .56, title='缺工', lines=('炸台助手', '晚上六點', '供宵夜'), seed=6)], 1.9, 1.4)
    for i, (x, y, t) in enumerate(((-3.02, 5.2, 8), (-3.66, 5.22, -14), (-3.34, 4.86, 24))): move(sack(i, ('地瓜粉', '太白粉', '酥炸粉')[i], ('#cfc8b4', '#b9b7ae', '#c9b98f')[i]), (x, y, 0 if i < 2 else 0), t)
    move(P.stool('#a83a30'), (-2.75, 4.5, 0)); move(P.basket('#4a8f64'), (-2.75, 4.5, .45)); move(P.bucket('#3a6ba8'), (-4.2, 4.95, 0)); q, p = V.batten(1.2, '#e2f2ff', 6, 1); move(q, (-3.3, 4.2, 2.06)); [tube([(-3.3 + v, 4.2, 2.05), (-3.3 + v, 4.2, h)], .006, 4, 'dark') for v in (-.4, .4)]; light('area', (-3.3, 4.2, 1.93), COLD, 7, (1.1, .12)); lamp((-3.3, 4.2, 2.3), COLD, 2.6, size=.2)

# ---------- north, middle: the stall in front of the fire lane
def cart(w, d=.72, h=.84, side=0):
    """half of the stainless cart, front at y = 0"""
    L = [box(w, d, h - .16, (0, d / 2, .13), 'steel:#b9bcbe', .008), box(w - .08, .012, .5, (0, -.004, .2), 'steel:#d5d6d6', .005), box(.14, .02, .025, (0, -.02, .6), 'chrome', .006), box(w + .01, .02, .05, (0, -.004, h - .1), 'painted:#8f2f26', .004)] + [box(.05, .05, .13, (x, y, 0), 'dark', 0) for x in (-w / 2 + .06, w / 2 - .06) for y in (.08, d - .08)]
    return L
def stall():
    N = []; pc = lambda L, name='p', **k: N.append(tag(join(L, name), role='piece', **k)) or N[-1]
    for s in (-1, 1): c = cart(1.02); move(c, (s * .52, .1, 0)); w = [cyl(.16, .05, 20, m='rubber', rot=(90, 0, 0)), cyl(.09, .056, 14, m='chrome', rot=(90, 0, 0))]; move(w, (s * .98, .1, .16)); o = pc(c + w, 'cart'); shade(o, lambda p: 1 - .55 * np.exp(-(p[:, 2]) / .18))
    for x, t in ((-.52, 0), (.52, 1)): pc([plane(.9, .46, (x, .078, .22), printed(), art=art('banner', .9, .46, 300, n=t))] + [box(.92, .008, .48, (x, .088, .21), 'steel', 0)], 'banner')
    pc([box(2.16, .8, .04, (0, .48, .84), 'steel:#c6c8c8', .008, 2)], 'counter'); pc([box(2.3, .24, .03, (0, .06, .74), 'steel:#aeb0b0', .006)] + [P.bar((x, .02, .74), (x, .12, .56), .02, .02, 'steel') for x in (-.9, 0, .9)], 'shelf')
    # glass case
    g = [box(1.12, .4, .03, (0, .2, 0), 'steel', .004), box(1.12, .4, .03, (0, .2, .44), 'steel:#b9bcbe', .004)] + [box(.022, .022, .42, (x, y, .03), 'steel', 0) for x in (-.55, .55) for y in (.012, .388)] + [box(1.08, .36, .012, (0, .2, .24), 'steel', 0)]; pc(move([plane(1.08, .4, (0, .004, .04), 'glass'), plane(.38, .4, (-.556, .2, .04), 'glass', -90), plane(.38, .4, (.556, .2, .04), 'glass', 90)], (-.46, .12, .88)), 'panes') # glass stays apart: the bake hides whole objects with glass
    for i in range(4):
        for z in (.03, .252): k = (i + (z > .1) * 2) % 4; g += [box(.25, .3, .03, (-.4 + i * .267, .2, z), 'steel', .004), plane(.23, .28, (-.4 + i * .267, .2, z + .034), printed(), art=art('fried', .23, .28, 300, kind=k, seed=i), lie=True)]
    pc(move(g, (-.46, .12, .88)), 'case')
    # fryer
    f = [box(.72, .52, .2, (0, .26, 0), 'steel:#a9a9a6', .012), box(.6, .4, .012, (0, .27, .19), 'dark', 0), plane(.58, .38, (0, .27, .204), 'gloss:#3a2410', lie=True), box(.72, .03, .2, (0, .5, .2), 'steel:#8f8f8c', .005)] + [cyl(.022, .03, 10, (x, -.012, .1), 'dark', rot=(90, 0, 0)) for x in (-.2, 0, .2)]; pc(move(f, (.62, .16, .88)), 'fryer')
    for x, c in ((.48, 20), (.78, -12)): b = [P.turn([(.06, 0), (.11, .02), (.13, .13), (.127, .13), (.105, .024), (0, .006)], 14, m='steel:#8a7f70'), tube([(0, -.12, .12), (0, -.24, .17), (0, -.36, .19)], .009, 6, 'steel')]; pc(move(b, (x, .42, 1.09), c), 'frybasket')
    pc(move(P.sauce_set(1), (-.75, .02, .772)), 'sauce'); pc(move(P.skewers(9, 1), (.1, .4, .885), 12), 'skewers'); pc(move(P.basket('#a8342c', .17, .1), (.12, .68, .88)), 'basket'); pc(move(P.tongs(), (.2, .1, .775), 20), 'tongs')
    for i, (x, y, z, t) in enumerate(((.92, .06, .775, 5), (.45, .05, .775, -8))): pc(move([join([box(.15, .08, .02 + .004 * (k % 3), (rnd(-.006, .006), 0, k * .024), 'cardboard:#e8c79a', .003, rot=rnd(-4, 4)) for k in range(6)] + [plane(.13, .14, (0, -.043, .0), printed(), art=art('bag', .13, .14, 420))])], (x, y, z), t), 'bags')
    pc(move([box(.2, .13, .24, m='cardboard:#e0bd8c', bevel=.01), plane(.18, .22, (0, -.067, .01), printed(), art=art('bag', .18, .22, 420, seed=1))], (1.0, .3, .88), -14), 'bag')
    pc(move(P.menu_board(w=.5, h=.62), (-1.2, .1, 1.18)) + [box(.03, .03, 1.2, (-1.2, .13, 0), 'zinc', .002)], 'menu'); pc(P.gas_cylinder('#8d9a8a', hose=True), 'gas'); move(N[-1], (.35, .95 - .1, 0))
    pc(move(P.crate('#a87f2a', 'veg'), (-.55, .98, 0), 5), 'crate'); pc(move(P.foam_box('四季豆', open=True, fill='scallion', seed=2), (-.55, .98, .3), -6), 'foam'); pc(move(P.stool('#3a62a0'), (1.05, .95, 0), 20), 'stool'); pc(move(P.broom(8), (-1.18, .85, 0)), 'broom')
    # roof: poles, tarp, sign, bulbs
    for x in (-1.24, 1.24):
        for y in (.06, 1.02): pc([tube([(x, y, 0), (x, y, 2.62 if y < .5 else 2.95)], .019, 8, 'zinc'), box(.09, .09, .012, (x, y, 0), 'zinc', 0)], 'pole')
    t = P.awning(2.58, 1.02, ('#8f2a24', '#cfc9b8', '#27508c'), .36, .1, 2); pc([t[1]], 'roofframe'); move(N[-1], (0, 1.06, 2.42)); a = t[0]; c = np.empty(len(a.data.polygons) * 3); a.data.polygons.foreach_get('center', c); c = c.reshape(-1, 3)[:, 0]
    for i in range(4): # the tarp tears into four sheets
        o = a.copy(); o.data = a.data.copy(); bpy.context.scene.collection.objects.link(o); bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); lo, hi = -1.3 + i * .65, -.65 + i * .65; bmesh.ops.delete(bm, geom=[q for q, x in zip(bm.faces, c) if not lo <= x < hi], context='FACES'); bm.to_mesh(o.data); bm.free(); pc([o], 'tarp'); move(o, (0, 1.06, 2.42))
    bpy.data.objects.remove(a); pc(sign('塔 塔 鹽 酥 雞', 2.3, .46, (0, -.03, 2.17), depth=.12, glow=1.35, ppm=420, bg='#e8a92a', fg='#a51f18', border='#a51f18', lamp=.55, wear=.12, frame='satin:#5a2620') + [box(.02, .02, .3, (x, .04, 2.5), 'zinc', 0) for x in (-.9, .9)], 'sign')
    for i, (a, b) in enumerate((((-1.24, .1, 2.2), (0, .12, 2.16)), ((0, .12, 2.16), (1.24, .1, 2.2)))): q, p = P.bulbs(a, b, 4, .06, '#ffd08a', 9, i); pc(q, 'bulbs'); X = S['segs'][1]['at']; [lamp((X[0] + v[0], X[1] + v[1], v[2] - .02), WARM, 1.15) for v in p[::2]]
    return edge(1, N)
def lane():
    """fire lane between the houses, 2.4 m wide, raised by one step"""
    a, b, y1 = -1.5, .95, 21; l = on((a, 3.5), (a, y1)); r = on((b, y1), (b, 4.35)); wall((a, 3.5), (a, y1), 0, 15, 'plaster:#8a8f88', seed=11, lm=.8, dirt=.75); wall((b, y1), (b, 3.8), 0, 15, 'mosaic:#9a8f7c', seed=12, lm=.8, dirt=.75); wall((a, y1), (b, y1), 0, 12, 'castwall:#8f8b84', seed=13, lm=.5)
    g = box(b - a, 15.95, .3, ((a + b) / 2, 5.05 + 7.975, 0), 'concrete:#8f918f', .02); decal('drain', 2.2, .3, (-.27, 5.35, .3), lie=True)
    for i, (y, z) in enumerate(((2.2, 2.5), (4.6, 3.3))): l(P.ac_unit(seed=i % 3), y, z); l(decal('rust_streak', .5, 1.6, seed=i + 2), y + .2, z - 1.5)
    for i, (s, z) in enumerate(((13.6, 2.6),)): r(P.ac_unit(seed=(i + 1) % 3), s, z)
    pipe(l, 1.35, 0, 14, .055, '#7d7468'); pipe(r, 14.9, 0, 14); l(P.pipe_run(((0, -.05, .05), (0, -.05, 1.9), (3, -.05, 1.9), (3, -.05, 2.9), (8, -.05, 2.9))), .5); r(P.meter_box(4, 2), 13.4, .75); r(P.door_metal('#4a5f58', 2), 10.4, .3); l(P.door_metal('#6d3a2c', 1), 6.2, .3)
    l(P.window_grille(1.1, 1.0, 0, '#8b8f8a', 3), 3.7, 1.6); r(P.window_grille(1.2, 1.0, 1.0, '#4a5f78', 1, 2, 'tv'), 12.1, 3.6); l(P.window_grille(1.2, 1.1, 1.0, '#7d3b34', 0, 1, 'warm'), 9.0, 3.4)
    for s, c in ((2.9, '#9a8f6a'), (5.0, '#7f8f8a')): r(P.eaves_sheet(1.3, .55, '#6a7f78'), 12.1 - s, 2.6)
    for q, z, k in ((l, 2.35, 5.2), (r, 2.5, 9.2)): c = V.cage_lamp('#ffb45a', 7); q(c[0], k, z); lamp(q.at(k, z, .35), '#ff9a48', 6)
    e = on((a, y1), (b, y1)); c = V.cage_lamp('#ffb45a', 7); e(c[0], 1.2, 2.75); lamp(e.at(1.2, 2.7, .5), '#ff9a48', 16); e(P.door_wood(seed=2), .6, .3)
    for y, z, s in ((6.6, 4.3, 1), (9.8, 5.2, 4)): move(P.clothesline(2.2, .02, s, False, 5), (-.27, y, z), 4)
    for i, (y, z) in enumerate(((5.6, 3.6), (8.3, 3.9), (12, 4.4))): P.cable_bundle((a, y, z), (b, y + 1.2, z + .3), 4, i, sag=.35)
    for o, x, y, t in ((P.trash_can('#3f6a50', 2), .55, 7.6, -90), (P.carton_stack(4, 3), -1.15, 8.6, 90), (P.potted_plant(1, 2), .65, 9.3, 0), (P.bucket('#3a6ba8'), -1.2, 7.3, 0), (P.mop(6), -1.38, 7.7, 90)): move(o, (x, y, .3), t)

# ---------- north, right: claw machines
def ball(r, at, m, n=9, k=6, sq=1.0): n, k = max(4, n - 1), max(3, k - 1); t = np.linspace(0, math.pi, k + 1); return lathe([(max(0, r * math.sin(a)), r * (1 - math.cos(a)) * sq) for a in t], n, at, m)
_d = {}
def doll(kind, c):
    """small plush toy, about 0.2 m: 0 bear, 1 rabbit, 2 chick, 3 striped ball, 4 whale"""
    if (kind, c) in _d: return fresh(_d[kind, c])
    m = 'matte:' + c; w, k = 'matte:#e9e0cf', 'gloss:#141214'
    if kind in (0, 1):
        L = [ball(.07, (0, 0, 0), m, 9, 5), ball(.062, (0, -.005, .11), m, 9, 6), ball(.026, (0, -.055, .15), w, 7, 4)] + [ball(.027, (s * .06, -.05, .0), m, 7, 4) for s in (-1, 1)] + [ball(.022, (s * .072, -.02, .07), m, 7, 4) for s in (-1, 1)] + [ball(.008, (s * .025, -.058, .182), k, 5, 3) for s in (-1, 1)] + [ball(.008, (0, -.082, .172), k, 5, 3)]
        L += [ball(.023, (s * .048, 0, .205), m, 7, 4) for s in (-1, 1)] if kind == 0 else [ball(.018, (s * .026, 0, .215), m, 7, 5, 2.6) for s in (-1, 1)]
    elif kind == 2: L = [ball(.085, (0, 0, 0), m, 10, 7), ball(.02, (0, -.09, .09), 'matte:#d97a2a', 6, 4, .6)] + [ball(.01, (s * .035, -.078, .11), k, 5, 3) for s in (-1, 1)] + [ball(.03, (s * .085, 0, .05), m, 6, 4, .8) for s in (-1, 1)]
    elif kind == 3: o = ball(.075, (0, 0, 0), 'gloss', 12, 8); shade(o, lambda p: np.where((np.floor((np.arctan2(p[:, 1], p[:, 0]) / 6.2832 + .5) * 6 + .01) % 2 == 0)[:, None], np.array(lin(c)), np.array(lin('#e9e0cf')))); L = [o]
    else: L = [ball(.09, (0, 0, 0), m, 10, 6, .8), ball(.07, (0, -.03, .0), w, 9, 5, .6)] + [ball(.012, (s * .06, -.065, .07), k, 5, 3) for s in (-1, 1)] + [ball(.035, (s * .04, .1, .06), m, 6, 4, .4) for s in (-1, 1)]
    _d[kind, c] = keep(join(L, 'doll')); return fresh(_d[kind, c])
def claw(c, text, glow, front, seed=0, price='十元一局', back='#a9d6cf', sick=False):
    """claw machine 1.22 x 0.85 x 2.02 m: cabinet, console, glass case, heap of toys, claw, head board"""
    r = np.random.default_rng(seed); w, d, y0 = 1.2, .78, .1; g = 'gloss:' + c; A = printed(); m = [box(w - .06, d - .06, .06, (0, y0 + d / 2 + .02, 0), 'dark', 0), box(w, d, .7, (0, y0 + d / 2, .05), g, .025, 2), plane(w - .08, .56, (0, y0 - .002, .1), A, art=art('claw_front', w - .08, .56, 330, bg=c, text=front, seed=seed))]
    m += [box(.36, .025, .27, (.33, y0 - .01, .12), 'satin:#1c1e20', .008), box(.29, .012, .2, (.33, y0 - .025, .15), 'smoked', .004), box(.29, .02, .02, (.33, y0 - .03, .345), 'chrome', .004)] # prize door
    m += [box(.2, .03, .3, (.06, y0 - .012, .32), 'steel', .006), box(.012, .01, .05, (.1, y0 - .03, .5), 'dark', 0), box(.05, .02, .07, (.02, y0 - .03, .35), 'dark', .003), cyl(.014, .012, 10, (.02, y0 - .028, .52), 'brass', rot=(90, 0, 0)), plane(.1, .05, (.06, y0 - .0285, .44), printed(1.6), art=art('digits', .1, .05, 420, s='10', fg='#ff5a3a'))] # coin panel
    m += [P.loft([np.array([(x, y, z) for y, z in ((.0, .75), (y0 + .02, .72), (y0 + .1, .72), (y0 + .1, .84), (y0 + .02, .84), (.005, .79))]) for x in (-w / 2, w / 2)], 'satin:#c9c3b2', angle=20), cyl(.035, .012, 14, (-.34, .055, .812), 'dark'), tube([(-.34, .055, .815), (-.345, .045, .88)], .008, 6, 'chrome'), ball(.024, (-.346, .043, .872), 'gloss:#a8241c', 10, 6), cyl(.04, .012, 16, (-.05, .055, .812), 'chrome'), cyl(.03, .022, 16, (-.05, .055, .815), 'glow:#ff5a3a:2')]
    z0, z1 = .84, 1.68; m += [box(.05, .05, z1 - z0, (x, y, z0), g, .008) for x in (-w / 2 + .025, w / 2 - .025) for y in (y0 + .025, y0 + d - .025)] + [box(w, d, .03, (0, y0 + d / 2, z0 - .03), g, .004), plane(w - .1, z1 - z0, (0, y0 + d - .02, z0), A, art=art('claw_back', w - .1, z1 - z0, 130, bg=back, seed=seed))] + [box(.014, .014, z1 - z0 - .06, (x, y0 + .06, z0 + .03), f'glow:{glow}:3', 0) for x in (-w / 2 + .058, w / 2 - .058)]
    G = [plane(w - .1, z1 - z0, (0, y0 + .012, z0), 'glass'), plane(d - .1, z1 - z0, (-w / 2 + .012, y0 + d / 2, z0), 'glass', -90), plane(d - .1, z1 - z0, (w / 2 - .012, y0 + d / 2, z0), 'glass', 90)]
    m.append(box(.36, .3, .02, (w / 2 - .23, y0 + .2, z0), 'dark', 0)); m.append(box(.7, .3, .1, (-.2, y0 + .56, z0), 'satin:#8a8478', 0))
    m += [box(w + .03, d + .03, .3, (0, y0 + d / 2, z1), g, .025, 2), plane(w - .06, .25, (0, y0 - .017, z1 + .025), printed(1.3), art=art('claw_head', w - .06, .25, 420, text=text, bg=c)), box(w - .2, .5, .02, (0, y0 + .36, z1 - .02), f'glow:{glow}:3' if not sick else 'dark', 0)]
    x, y = rnd(-.25, .05), y0 + .42; m += [box(w - .12, .03, .03, (0, y, z1 - .07), 'chrome', 0), box(.12, .1, .06, (x, y, z1 - .1), 'steel', .005), cyl(.006, .2, 6, (x, y, z1 - .3), 'dark', 0), cyl(.04, .08, 12, (x, y, z1 - .38), 'chrome')] + [tube([(x + math.cos(t) * .03, y + math.sin(t) * .03, z1 - .37), (x + math.cos(t) * .1, y + math.sin(t) * .1, z1 - .43), (x + math.cos(t) * .09, y + math.sin(t) * .09, z1 - .52), (x + math.cos(t) * .03, y + math.sin(t) * .03, z1 - .56)], .008, 5, 'chrome') for t in (.5, 2.6, 4.7)]
    T = []; C = ('#c98a4a', '#d8b8c0', '#e0c04a', '#5a9fb8', '#b84a44', '#8fb89a', '#d9d2c4', '#8a78b0')
    full = {} # what lies where: upper toys need one below
    for j, zz in enumerate((.0, .115, .24)):
        for k, yy in enumerate((.6, .42, .24, .12)):
            for n, xx in enumerate(np.arange(-.5, .5, .165)):
                low = .1 if k == 0 else 0
                if (xx > .1 and yy < .4) or (j == 2 and k) or r.random() < (.08, .3, .3)[j] or (j and full.get((k, n), 0) < j): continue
                full[k, n] = j + 1; T.append(move(doll(int(r.integers(5)), C[int(r.integers(8))]), (xx + r.uniform(-.025, .025), y0 + yy + r.uniform(-.02, .02), z0 + low + zz + r.uniform(-.012, .008)), r.uniform(-60, 60)))
    body = join(m, 'claw'); shade(body, lambda p: 1 - .45 * np.exp(-p[:, 2] / .12)); body['lm'] = 1.6; return [body, join(G, 'clawglass'), *everything(T), plane(.13, .15, (-.5, y0 - .004, .55), printed(), art=art('rules', .13, .15, 420, n=seed))]
def claws():
    X = S['segs'][2]['at']; y0 = 3.8
    for i, (c, t, g, f, p, b) in enumerate((('#1a7d78', '再夾一次', '#46e0cf', '手氣正旺', '十元一局', '#7fbdb4'), ('#c98f1c', '十元一局', '#ffd873', '抓抓樂', '十元一局', '#d9c48a'), ('#b83a68', '保證夾取', '#ff8fc0', '夾到為止', '十元一局', '#d9a0b4'))):
        x = -1.25 + i * 1.255; edge(2, move(claw(c, t, g, f, i, p, b), (x, .02, 0), (1.2, -.6, .5)[i])); q = X[0] + x; light('area', (q, X[1] + .5, 1.62), g, (.9, 1.5, 1.5)[i], (.9, .4)); light('area', (q, X[1] + .02, 1.8), g, (4, 4, 5)[i], (1.0, .2), (q, 0, .6))
    a, b = (.95, 4.4), (6.2, 4.4); w = on(a, b); wall(a, b, 0, 3.0, 'whitetile:#a8aca6', seed=21, lm=.9); slab((.95, y0), (6.2, y0), .62, 2.98, .14); wall((.95, y0 + .6), (.95, y0), 2.98, 3.2, 'mosaic:#9a8f7c')
    u = on((.95, y0), (6.2, y0)); u(sign('夾好夾滿', 2.1, .5, depth=.14, glow=1.2, ppm=300, bg='#123f44', fg='#7ff0dc', border='#7ff0dc', lamp=.4, wear=.15), 2.75, 2.42, .16); u([box(.03, .03, .2, (x, 0, 2.9), 'zinc', 0) for x in (1.9, 3.6)], 0, 0, .09)
    for s in (1.0, 4.5): q, p = V.batten(1.2, '#bff5ea', 5, 1); u(q, s, 2.98, -.3); light('area', u.at(s, 2.84, -.3), '#6fe6d6', 3.2, (1.1, .1))
    w(decal('poster', .5, .7, title='出租', lines=('雅房一間', '近夜市', '水電另計'), seed=9), 4.42, 1.35); w(P.junction_box(seed=1), 4.75, 1.3); w(P.pipe_run(((0, -.04, .1), (0, -.04, 2.9)), .022), 4.95); storeys((.95, y0), (6.2, y0), 3.1, 4, 'plaster:#a89a7c', 5, near=1, lit=.4, first=('dark', 'warm', 'cold'))

# ---------- east: the alley runs on
U = (math.cos(rad(18)), math.sin(rad(18)))
def far(s, o=0): """point s metres down the alley, o metres to its left"""; return 6.6 + U[0] * s - U[1] * o, .2 + U[1] * s + U[0] * o
def tarpstall(w, colors, seed, x, y, t, lit=True):
    """packed-up stall under its roof, the cart covered with a tarp"""
    r = np.random.default_rng(seed); a = P.awning(w, 1.5, colors, .35, .25, seed % 3, 2.05); L = move(a, (0, .75, 2.05)); W = w - .7; n = 9; k = np.linspace(-1, 1, n); q = [np.array([(W / 2 * (1 + .05 * math.sin(i * 2.1 + seed) * (1 - z)) * sx, .45 * (1 + .1 * math.sin(i * 1.7) * (1 - z)) * sy, z * .95 + .05 * math.sin(i * 1.3 + seed) * z) for i, (sx, sy) in enumerate([(v, -1) for v in k] + [(1, v) for v in k[2:-2:2]] + [(-v, 1) for v in k] + [(-1, -v) for v in k[2:-2:2]])]) for z in (.06, .4, .85, 1.0)]; c = P.loft(q, 'tarp:' + pick('#3a5f94', '#7f4a3a', '#5f7a5a'), angle=50); L.append(c); L += [tube([p for p in q[1][:]], .008, 4, 'rubber', True)]
    if lit: b, p = P.bulbs((-w / 2, -.7, 2.0), (w / 2, -.7, 2.0), 4, .08, '#ffd08a', 9, seed); L += b
    move(L, (x, y, 0), t); return L
def alley():
    global R; plane(34, 44, (30, 4, -.004), 'asphalt:#a9abb4', lie=True, nx=9, ny=11)
    N = [far(s, 4.2) for s in (1.0, 8.4, 15.5, 23.5, 34)]; Q = [far(s, -4.4) for s in (34, 22, 12.5, 2.2)]; M = (('castwall:#8d8a86', 5), ('plaster:#7f9a88', 4), ('mosaic:#b09a80', 5), ('plaster:#a08a7a', 4))
    for i, (a, b) in enumerate(zip(N, N[1:])):
        m, n = M[i]; wall(a, b, 0, 3.2, m, seed=30 + i, lm=.7, grid=1.2); storeys(a, b, 3.2, n, m, 40 + i, near=0, lit=.45, lm=.4); w = on(a, b); closed(w, 2.2, 2.6, 2.4, ('#5f7f78', '#8a6a5c', '#5a6f8a', '#7f7f78')[i], ('公休', '打烊', '', '')[i], 5 + i); i < 3 and closed(w, 5.4, 2.6, 2.4, ('#8a7a5a', '#56707f', '#7f5a56')[i], '', 9 + i)
        i < 2 and w(P.ac_unit(seed=i), 2.0, 3.5); canopy(w, w.l / 2, w.l - .8, 2.9, ('#5f8a7a', '#8a5a4a', '#7f8488', '#4a6a8a')[i])
    for i, (a, b) in enumerate(zip(Q, Q[1:])): m, n = M[3 - i]; wall(a, b, 0, 3.2, m, seed=60 + i, lm=.5, grid=1.4); storeys(a, b, 3.2, n, m, 70 + i, near=0, lit=.4, lm=.3); w = on(a, b); closed(w, w.l / 2, 2.8, 2.4, '#6f7f7a', '', 3 + i); canopy(w, w.l / 2, w.l - 1, 2.9, '#7a5a4a')
    a, b = Q[-1], (Q[-1][0], -8.2); wall(a, b, 0, 15, 'mosaic:#a08f7a', seed=77, lm=.5); w = on(a, b); w(P.window_grille(1.3, 1.2, 1.1, '#3f6f5a', 0, 1, 'warm'), 2.2, 4.2); w(P.ac_unit(seed=1), .9, 3.6); w(pane(1.3, 1.25, 'dark', 1), 1.0, 4.2); w(pane(1.3, 1.25, 'cold', 2), 3.4, 7.4); w(pane(1.3, 1.25, 'dark', 3), 1.4, 7.4); closed(w, 2.6, 2.4, 2.3, '#5f6f7a', '', 8); w(V.floodlight('#d8fff4', 9, 35)[0], .7, 4.6); light('spot', w.at(.7, 4.5, .35), '#b4f0e4', 46, .1, (5.2, -1.6, 0), 120, .8); pipe(w, .2, 0, 15); w(decal('rust_streak', .5, 1.8, seed=4), 1.0, 1.9); w(sign('洗衣', .6, 1.3, depth=.14, glow=1.2, vert=True, bg='#d9e4e0', fg='#1f5f8a', lamp=.4), 4.0, 2.7, .1)
    R = np.random.default_rng(3); C = [('#8f2a24', '#cfc9b8'), ('#27508c', '#cfc9b8'), ('#8f2a24', '#cfc9b8', '#27508c'), ('#3f7a58', '#cfc9b8'), ('#a8752a', '#cfc9b8')]
    for i, (s, o) in enumerate(((4.4, 2.9), (8.2, 3.0), (12.0, 2.9), (16.2, 3.0), (20.5, 2.9), (7.0, -3.1), (11.4, -3.0), (16.0, -3.1), (20.4, -3.0))): x, y = far(s, o); tarpstall(2.8, C[i % 5], i, x, y, 18 + (0 if o > 0 else 180), i % 2 == 0); i % 2 == 0 and lamp((*far(s, o - (.9 if o > 0 else -.9)), 1.9), WARM, 5)
    for i, (s, z) in enumerate(((2.2, 4.4), (6.5, 4.6), (11, 4.5), (15.5, 4.6), (20, 4.7))): p, q = far(s, 4.1), far(s + 1.4, -4.3); P_, L_ = P.bulbs((*p, z), (*q, z + .1), 11, .6, '#ffc873', 9, i); lamp((*far(s + .7, 1.6), z - .7), WARM, 7); lamp((*far(s + .7, -1.8), z - .7), WARM, 7)
    for i, (s, z, t, c, f, g, o) in enumerate(((1.6, 3.7, '小春理髮', '#c8d6d0', '#1f5f7a', 1.2, 0), (5.2, 4.3, '順行五金', '#c9a13a', '#7c1d14', 1.2, 0), (9.5, 3.8, '阿滿麵線', '#a8281f', '#ffe9b8', 1.3, 0), (13.2, 4.4, '星夜旅社', '#3a2a6a', '#f0b8e8', 1.3, 0), (18, 4.0, '永福當舖', '#d9d0b8', '#a8281f', 1.2, 0), (22, 4.4, '豆花', '#1f7f76', '#f6efd9', 1.3, 0))):
        x, y = far(s, 4.15); h = len(t) * .55; L = P.sign_bracket(.7, h - .3, 'painted:#4a514e') + move(sign(t, .62, h, depth=.16, glow=g, both=True, vert=True, ppm=200, bg=c, fg=f, lamp=.45, wear=.2), (.08, -.5, -.15), 90); move(L, (x, y, z), 18); lamp((*far(s - .5, 3.4), z + h / 2), c, 2.5)
    # the arch
    x, y = far(26, 0); L = [tube([(q * 3.7, .1, 0), (q * 3.7, .1, 4.5)], .13, 10, 'painted:#8f2a24') for q in (-1, 1)]; t = np.linspace(-1, 1, 15); arc = lambda h, o=0: np.array([(q * 4.1, o, h + .8 * (1 - q * q)) for q in t]); g = np.stack([arc(4.0), arc(5.6)], 1)
    L += [P.lay(g, printed(1.5), art('archsign', 8.2, 1.9, 120)), P.back(rear := P.surf(g.copy(), 'painted:#6f2420'), .06), rear] + [tube(arc(h, -.03), .05, 6, 'glow:#ffc040:4') for h in (4.0, 5.6)] + [ball(.09, tuple(p + np.array([0, -.1, -.09])), 'glow:#ffe0a0:6', 6, 4) for h in (3.9, 5.75) for p in arc(h)[::2]]
    move(L, (x, y, 0), 18 - 90 + 0); lamp((*far(24.5, 0), 4.6), '#ff9a50', 40, size=.6); lamp((*far(29, 0), 4), '#ffb060', 40, size=.6); a, b = far(35, 6), far(35, -6); wall(a, b, 0, 16, 'plaster:#8a7a78', seed=90, lm=.3); storeys(a, b, 3.2, 4, 'plaster:#8a7a78', 91, near=0, lit=.6, lm=.3); w = on(a, b); [closed(w, q, 2.8, 2.4, c) for q, c in ((2.2, '#6f7f7a'), (9.6, '#8a6a5c'))]; w(sign('月尾豆漿', 2.8, .8, depth=.15, glow=1.4, ppm=90, bg='#d9d4b8', fg='#a8281f', lamp=.4), 6, 2.6, .1); w(plane(2.6, 2.3, (0, -.04, .1), printed(1.1), art=art('farwin', 2.6, 2.3, 50, seed=4, tone='warm')), 6); lamp(w.at(6, 2.3, 1.2), '#ffd9a0', 14)
    move(P.utility_pole(9, True, 1, '月尾 0317'), (5.35, 3.95, 0), 12)
    L = [tube([(0, 0, 5.6), (0, -.5, 5.95), (0, -1.5, 6.05)], .03, 8, 'zinc', round_=.3), box(.2, .56, .1, (0, -1.7, 5.99), 'satin:#7f8684', .02), plane(.15, .46, (0, -1.7, 5.985), 'glow:#ffca86:12', rot=180, lie=True), box(.12, .12, .3, (0, -.05, 5.45), 'zinc', .01)]; L[2].matrix_world = Matrix.Translation((0, -1.7, 5.985)) @ Matrix.Rotation(rad(180), 4, 'X'); move(join(L, 'streetlamp'), (5.35, 3.95, 0), 48); light('spot', (6.6, 2.8, 5.9), '#ffb868', 95, .12, (6.4, 2.4, 0), 165, .5)
def deck(w, d, h, seed=0):
    """low stage: plywood on steel frames, one board per metre"""
    r = np.random.default_rng(seed); n = round(w / 1.13); b = w / n; L = [box(b - .012, d, .022, (-w / 2 + (i + .5) * b, d / 2, h - .022), 'plywood:' + pick('#a89a84', '#93887a', '#b5a78e'), .003) for i in range(n)] + [box(w, .04, .05, (0, y, h - .074), 'painted:#4a5a66', .003) for y in (.03, d - .03)] + [box(.045, .045, h - .07, (x, y, 0), 'painted:#4a5a66', 0) for x in np.linspace(-w / 2 + .05, w / 2 - .05, n + 1) for y in (.05, d - .05)] + [P.bar((-w / 2 + i * b + .06, .05, .05), (-w / 2 + (i + 1) * b - .06, .05, h - .09), .02, .02, 'painted:#4a5a66') for i in range(0, n, 2)]; return [join(L, 'deck'), box(w - .1, d - .15, .005, (0, d / 2 + .05, .002), 'dark', 0)]
def east():
    e = lambda i, o, x=0, y=0, z=0, t=0: edge(i, o, x, y, z, t)
    for i, w, y, h in ((3, 3.4, .8, .3), (3, 3.4, 1.52, .6), (4, 3.4, 1.62, .3)): [tag(o, seg=-1, role='static') for o in e(i, deck(w, .7, h, i), 0, y)]
    N = []; pc = lambda L, *at: N.append(move(tag(join(L), role='piece'), at[:3], at[3] if len(at) > 3 else 0))
    for i, (x, y, n, c) in enumerate(((-1.38, .28, 6, '#9c332a'), (-1.0, .34, 3, '#9c332a'), (-1.22, .7, 5, '#2f5a94'), (1.42, .3, 4, '#9c332a'))):
        L = P.stool_stack(n, c, i); [pc(L[k:k + 2], x, y, 0) for k in range(0, len(L), 2)]
    t = P.folding_table('round', .92, .92, .74, '#b9b09a'); pc(t, -.38, .5, 0, 10); f = P.folding_table('round', .92, .92, .74, '#a39c8a'); 
    M = Matrix.Translation((.45, .52, .47)) @ Matrix.Rotation(rad(-80), 4, 'X') @ Matrix.Translation((0, 0, -.72))
    for o in f: o.matrix_world = M @ o.matrix_world
    pc(f, 0, 0, 0); pc(P.stool('#9c332a'), -.38, .5, .745, 0); pc(P.stool('#2f5a94'), -.15, .12, 0, 25)
    for i, (x, y, z, c, k) in enumerate(((.98, .3, 0, '#8a6a24', 'beer'), (.99, .32, .3, '#8a6a24', 'beer'), (.96, .3, .6, '#8a6a24', 'beer'), (.98, .68, 0, '#3f6a50', 'veg'), (.97, .67, .3, '#27508c', 'veg'))): pc(P.crate(c, k, i % 2 == 0), x, y, z, rnd(-6, 6))
    pc(P.bucket('#3a6ba8', water=True), .32, .14, 0); pc(P.bottles(3, 1, ('beer',)), -.55, .5, .745); pc(P.trash_bag(seed=2), .05, .72, 0); e(4, N)

# ---------- west: the arcade
def west():
    global R; x0, xb = -7.15, -10.3; a, b = (x0, -8.2), (x0, 3.5); f = on(a, b)
    for x, w, h in ((-5.95, 1.38, .3), ((-6.3 + xb) / 2, -6.3 - xb, .6)): box(w, 11.7, h, (x, -2.35, 0), 'concrete:#a39f98', .02, 2); box(.05, 11.7, .02, (x + w / 2 - .03, -2.35, h - .009), 'whitetile:#8d5a4a', .004) # steps with tiled noses
    for y in (3.2, -.15, -3.5, -6.9): p = box(.46, .46, 3.1, (x0 - .24, y, .6), 'mosaic:#8f6f62', .012); box(.5, .5, .5, (x0 - .24, y, .6), 'whitetile:#7f8a88', .012); shade(p, lambda q: .55 + .45 * np.clip(q[:, 2] / .8, 0, 1))
    slab(a, b, 3.2, 3.55, .16, 'plaster:#a8a49a'); f(box(11.7, .3, .55, (5.85, .15, 0), 'mosaic:#8f6f62', .012), 0, 3.1); wall((xb, -8.2), (xb, 3.5), .6, 3.6, 'plaster:#93a096', seed=51, lm=.8); wall((xb, 3.5), (x0 + .02, 3.5), 0, 3.6, 'whitetile:#a8a69c', seed=52, lm=.7); wall((x0, -8.2), (xb, -8.2), .6, 3.6, 'plaster:#93a096', seed=53, lm=.4)
    storeys(a, b, 3.65, 4, 'mosaic:#a58878', 9, near=1, lit=.4, first=('dark', 'cold', 'warm', 'dark', 'tv', 'dark')); w = on((xb, -8.2), (xb, 3.5)); g = lambda y: y + 8.2
    closed(w, g(-1.7), 2.8, 2.35, '#5a7068', '公休', 4, .6); closed(w, g(-5.4), 2.8, 2.35, '#7a5a4a', '', 5, .6)
    w(P.door_metal('#7a3428', 1), g(.55), .6); w(P.door_metal('#3f5a54', 3), g(2.9), .6); w(P.meter_box(4, 1), g(1.7), 1.2); w([join([o for i in range(6) for o in [box(.24, .12, .3, ((i % 3) * .26, -.06, (i // 3) * .33), 'painted:' + ('#7a2f26', '#7f8a86', '#3d6b58')[i % 3], .006), plane(.22, .28, ((i % 3) * .26, -.122, (i // 3) * .33 + .01), printed(), art=art('mailbox', .22, .28, 220, no=str(12 + i), seed=i))]], 'mail')], g(1.25) - .1, 2.2)
    move(V.scooter('#7a8a86', 1, seed=2), (-8.6, 1.9, .6), 118)
    q, p = V.batten(1.2, '#ffd9d0', 5, 1); move(q, (-8.7, -.6, 3.55), 90); light('area', (-8.7, -.6, 3.4), '#ffd2c0', 15, (.1, 1.1)); lamp((-8.7, -.6, 3.05), '#ffd2c0', 7, size=.4); lamp((-8.7, -4.6, 3.05), '#ffd2c0', 7, size=.4); q, p = V.batten(1.2, '#ffd9d0', 5, 1); move(q, (-8.7, -4.6, 3.55), 90); light('area', (-8.7, -4.6, 3.4), '#ffd2c0', 12, (.1, 1.1))
    # signs along the beam, lantern, neon
    f(sign('紅月卡拉OK', 3.0, .62, depth=.18, glow=1.5, ppm=300, bg='#b01c46', fg='#ffe6d0', border='#ff9ab0', lamp=.5, wear=.12), g(-1.8), 2.98, .2); f(sign('阿珠檳榔', 1.5, .5, depth=.14, glow=1.2, ppm=300, bg='#1c6a4a', fg='#f4e8a8', lamp=.5), g(1.5), 3.05, .16); light('area', (x0 + .5, -1.8, 3.2), MAG, 48, (2.6, .5), (0, .5, .4)); light('area', (x0 + .5, 1.6, 3.2), MAG, 6, (1, .4), (0, 2, 1))
    for y in (.1, 3.0): f(move(P.lantern(r=.21, lit=1.5), (0, 0, 0)), g(y), 2.48, .28); f(box(.012, .3, .012, (0, -.14, 0), 'dark', 0), g(y), 2.48 + .64, 0); lamp((x0 + .3, y, 2.8), '#ff4a2a', 1.6)
    v = move(sign('夜鶯旅社', .7, 2.5, depth=.2, glow=1.5, both=True, vert=True, ppm=220, bg='#5a1238', fg='#ffb0c8', border='#ff6a9a', lamp=.4), (0, -.5, 0), 90); move(v + P.sign_bracket(.75, 2.2), (-5.75, 3.5, 2.62)); lamp((-5.2, 2.6, 3.9), MAG, 14, size=.4)
def north_left():
    wall((-7.2, 3.5), (-1.5, 3.5), 0, 3.25, 'mosaic:#8f9f98', holes=((2.45, 5.55, 0, 2.62),), seed=61); put = storeys((-7.2, 3.5), (-1.5, 3.5), 3.25, 4, 'mosaic:#8f9f98', 14, near=1, lit=.3, skip=((0, 0),), first=('dark', 'tv', 'warm')); w = on((-7.2, 3.5), (-1.5, 3.5))
    w(sign('老塔雜貨', 2.7, .5, depth=.12, glow=0, ppm=260, bg='#c9bd98', fg='#2f5a4a', wear=.8), 4.0, 2.99, .26); w([box(.03, .26, .03, (x, -.13, 3.4), 'zinc', 0) for x in (2.9, 5.1)], 0); w(P.ac_unit(seed=2), .62, 2.15); w(decal('rust_streak', .4, 1.4, seed=3), .7, .85); w(P.pipe_run(((0, -.04, .1), (0, -.04, 3.2)), .024), 2.2)
def south():
    a, b = (10.4, -8.2), (-7.2, -8.2); wall(a, b, 0, 3.2, 'plaster:#8a8478', seed=81, lm=.3, grid=1.5); storeys(a, b, 3.2, 4, 'plaster:#8a8478', 82, near=0, lit=.4, lm=.3); w = on(a, b); closed(w, 4, 3, 2.4, '#6f7f7a'); closed(w, 9, 3, 2.4, '#8a6a5c', '公休', 6); lamp((0, -7.2, 3.4), WARM, 10); w(V.cage_lamp('#ffb45a', 7)[0], 9.5, 3.0)
def haze(): """light hanging in the damp air under the two lamps"""; shaft((.8, -2, 6.3), 2.6, 6.2, '#ffd9b0', .035); shaft((6.6, 2.8, 5.95), 2.6, 5.8, '#ffb868', .06)
def above():
    """sky, roofs, wires over the alley, the lamp that lights the ring"""
    if 'sky' not in S['mats']: mat('sky', art=True, glow=1.0, fog=False)
    n = 40; r = 66; t = np.radians(np.arange(n + 1) * 360 / n); Z = np.linspace(-6, 60, 5); v = [(r * math.cos(q), r * math.sin(q), z) for z in Z for q in t]; f = [[j * (n + 1) + i + 1, j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1] for j in range(4) for i in range(n)]; o = mesh('sky', v, f, [((k % (n + 1)) / n, (k // (n + 1)) / 4) for q in f for k in q], 'sky'); o.data['art'] = art('sky', 1024 / 100, 512 / 100, 100); o['cast'] = 0
    for i, (x, y, z) in enumerate(((3.0, 6.5, 15.6), (9.5, 9.5, 18.8), (-4, 6, 15.7), (17, 11.5, 15.8))): move([join([cyl(.56, 1.4, 14, (0, 0, .7), 'zinc', .08), cyl(.3, .14, 10, (0, 0, 2.1), 'zinc')] + [box(.06, .06, .75, (a, b, 0), 'painted:#5a6a66', 0) for a in (-.4, .4) for b in (-.4, .4)], 'tower')], (x, y, z), i * 40, 1.3)
    for i, (a, b, s) in enumerate((((-7.1, 1.5, 6.3), (6.2, 3.7, 6.0), .5), ((-7.1, -1.5, 5.6), (5.4, 3.9, 7.4), .7), ((-1.6, 3.4, 5.2), (8.6, -5, 6.4), .6), ((5.35, 3.95, 7.6), (*far(9, 4), 7.2), .5), ((5.35, 3.95, 8.0), (*far(12, -4.2), 7.6), .8))): P.cable_bundle(a, b, 4, i, .009, .1, s)
    L, p = V.pendant(.5, .26, '#3f5d52', '#ffe2bc', 12); move(L, (.8, -2, 6.85)); tag(L, cast=0); c = cable((-7.1, -2.4, 7.3), (8.7, -4.6, 7.4), .5, .012, 14, 'dark'); c['cast'] = 0
def unify():
    """fewer draw calls: every lamp colour and strength becomes one shining surface, rare surfaces their nearest relative; the difference moves into the vertex colours. Only what throws a visible shadow of the key light casts"""
    G, A = 12, 1.6; mat('lamp', glow=G); mat('art_lit', art=True, glow=A); same = dict(brass=('chrome', '#b98f52'), dark=('satin', '#17181a'), body=('satin', '#22211e'), smoked=('gloss', '#0d1012'), matte=('satin', None), foam=('plastic', None), cloth=('tarp', None), plywood=('wood', None), rust=('painted', '#6f4028'), rubber=('satin', '#232324')); B = bpy.data.materials
    for d in {o.data for o in bpy.context.scene.objects if o.type == 'MESH'}:
        mi = np.empty(len(d.polygons), np.int32); d.polygons.foreach_get('material_index', mi); q = None
        for i, m in enumerate(list(d.materials)):
            n = m.name; f = None
            if n.startswith('glow_'): _, c, k = n.split('_'); f, to = np.array(lin(c)) * float(k) / G, 'lamp'
            elif n.startswith('art_') and n != 'art_lit': f, to = np.full(3, float(n[4:]) / A), 'art_lit'
            elif n in same: to, c = same[n]; use(to); f = np.array(lin(c or '#ffffff'))
            else: continue
            d.materials[i] = B[to]
            if q is None: a = d.color_attributes.get('Col'); q = np.ones(len(d.vertices) * 4, np.float32); a and a.data.foreach_get('color', q); a = a or d.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); q = q.reshape(-1, 4)
            v = np.unique([k for p, s in zip(d.polygons, mi) if s == i for k in p.vertices]).astype(int); q[v, :3] *= f
        if q is not None: a.data.foreach_set('color', q.reshape(-1))
    for o in bpy.context.scene.objects:
        if o.type != 'MESH' or o.get('role', 'static') in ('piece', 'panel'): continue
        if 'seg' in o and o.get('role') == 'prop': o['cast'] = 0 if o.get('decal') else 1; continue
        c = np.array(o.matrix_world) @ np.r_[np.array(o.bound_box).mean(0), 1]; n = {m.name for m in o.data.materials}; o['cast'] = int(o.get('cast', 1) and abs(c[0]) < 10 and abs(c[1]) < 9 and c[2] < 9 and n <= {'mosaic', 'plaster', 'painted', 'castwall', 'wood', 'concrete', 'satin'} and n != {'satin'})
T = [0]
for f in (shop, north_left, stall, lane, claws, alley, east, west, south, above, haze): f(); T.append(tris(list(bpy.context.scene.objects))); print(f"{f.__name__}: {T[-1] - T[-2]} triangles, {time.time() - S['t']:.0f} s", flush=True)
unify()
if '--stat' in ARGS:
    import collections; C = collections.Counter(); K = collections.Counter()
    for o in bpy.context.scene.objects:
        if o.type == 'MESH': n = o.name.split('.')[0]; C[n] += tris([o]); K[n] += 1
    print([(n, c, K[n]) for n, c in C.most_common(32)]); raise SystemExit
finish()
