"""通達車業: scooter repair shop on the ground floor of an old house, long after closing time. The front wall steps back on both sides of the roll-up door, so the door ends a short arcade (y 3.4 .. 6.3); behind it the wet street and a lane.
blender -b --factory-startup -P garage.py -- --out blender_src/env/garage_a [--draft|--nobake]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import props_vehicle as V, props_street as P
from props_street import stencil
V.kit_cache = lambda: {k: d for k, d in S['cache'].items() if isinstance(d, bpy.types.Mesh)} # props_street keeps lists in the same place
WARM, YEL, ORG, BLUE = '#ffc983', '#ffdf9e', '#ff8a38', '#86b4ff'
begin('garage', fog='#0f0e12', fd=.026, hemi=['#c9a482', '#171413', .42], key=['#ffdcae', 100, [-1.2, 6, 1.8]], fills=[['#ff7a34', 24, [6, 2.8, -2]], ['#4f90d8', 24, [-6, 3, 1.5]]], rim=['#ffb070', 1.0], wet=.27, env=.3, amb=('#1a2436', .16), lintel=2.9)
W, N, H = 7.0, 6.0, 4.7; g = np.random.default_rng(5); X0 = 1.93 # side walls, back wall, ceiling, half width of the door block

mat('lit', art=True, glow=1.5, fog=False) # pictures that shine: street, windows, light boxes
LIT = lambda fn, w, h, at, rot=0, ppm=110, lie=False, **k: plane(w, h, at, 'lit', rot, art=art(fn, w, h, ppm, **k), lie=lie)

# ---------- helpers
def wob(p, s=0): return .5 + .25 * np.sin(p[:, 0] * 1.9 + p[:, 2] * 1.3 + s) + .25 * np.sin(p[:, 0] * .7 - p[:, 2] * 2.9 + s * 2.3)
def grimy(top=H, low=.5, z0=0, s=0):
    """dirt of a wall: dark at the foot and at hand height, sooty under the ceiling, uneven"""
    def f(p): z = p[:, 2] + z0; n = wob(p, s); k = 1 - low * np.exp(-z / .3) - .30 * np.exp(-((z - 1.1) / .5) ** 2) * n - .5 * np.clip((z - top + 1.5) / 1.5, 0, 1) ** 1.5 - .18 * n; return np.clip(k, .1, 1)[:, None] * np.array([1, .97, .93]) ** (1 + 2 * n[:, None])
    return f
def wall(w, at, rot, up='plaster:#b5b09c', low='plaster:#4f7369', h=H, split=1.26, s=0, cast=None):
    """inner wall facing -y before turning: painted base, line, older paint above; seen only from inside"""
    r = []
    for m, a, b in ((low, 0, split), (up, split, h)):
        if b > a: o = shade(plane(w, b - a, (0, 0, a), m, nx=max(2, round(w * 2)), ny=max(2, round((b - a) * 3))), grimy(h, z0=a, s=s)); r.append(o)
    if split > 0: r.append(box(w, .012, .035, (0, .0, split - .018), 'painted:#6d2f26', 0))
    move(r, at, rot); return tag(r, cast=cast) if cast is not None else r
def pc(objs): return tag(join(objs), role='piece')
def ring(r=.27, w=.11, seed=0):
    """tyre for hanging rows: few faces, standing, axle along y"""
    k = r * .62; o = lathe([(k, -w * .3), (k + .02, -w * .46), (r * .86, -w * .5), (r * .97, -w * .38), (r, 0), (r * .97, w * .38), (r * .86, w * .5), (k + .02, w * .46), (k, w * .3), (r * .9, 0), (k, -w * .3)], 22, m='rubber:#77777a'); return place(o, (0, 0, 0), (90, 0, seed))
def lamp(kind, at, color, I, prop, rot=0, off=0, **k):
    """a lamp fixture moved to its place with its light at the lit spot"""
    L, pts = prop; move(L, at, rot); M = Matrix.Translation(at) @ Matrix.Rotation(rad(rot), 4, 'Z')
    for p in pts: light(kind, tuple(M @ Vector((p[0], p[1], p[2] - off))), color, I, **k)
    return L
def ibeam(l, at, rot=0, h=.2, m='painted:#4c4238'): return move([box(l, .12, .014, (0, 0, 0), m, 0), box(l, .12, .014, (0, 0, h - .014), m, 0), box(l, .012, h, (0, 0, 0), m, 0)], at, rot)
def paper(fn, w, h, at, rot=0, ppm=260, tilt=0, frame=None, **k):
    """sheet or framed picture on a wall"""
    o = [plane(w, h, (0, -.012 if frame else -.006, 0), printed(), art=art(fn, w, h, ppm, **k))]
    if frame: o += [box(w + .05, .02, h + .05, (0, 0, -.025), frame, .004)]
    if tilt: [place(q, q.matrix_world.translation, (0, tilt, 0)) for q in o]
    return move(o, at, rot)

# ---------- house
bay = W - 1.77
wall(W - X0, (-(X0 + W) / 2, N, 0), 0, s=1); wall(bay, ((1.77 + W) / 2, N, 0), 0, s=4)
wall(14.5, (-W, N - 7.25, 0), 90, s=2); wall(14.5, (W, N - 7.25, 0), -90, 'brick:#c0a898', 'plaster:#5b7d72', s=3); wall(14, (0, -8.5, 0), 180, s=6, cast=0)
for s, x, xi in ((-1, X0, X0 - .02), (1, 1.77, 1.63)): # door block: piers, returns to the back wall, seen from the bays and from the arcade
    box(.24, .3, H, (s * 1.86, 3.58, 0), 'castwall:#8d8a80', .012)
    box(abs(x - xi) + .1, .24, 2.9, (s * (x + xi) / 2, 6.2, 0), 'castwall:#7d7c78', .01)
    wall(N - 3.7, (s * x, (N + 3.7) / 2, 0), s * 90, s=5 + s); wall(N - 3.4, (s * xi, (N + 3.7) / 2, 0), -s * 90, 'mosaic:#9fb0ae', 'mosaic:#9fb0ae', h=2.9, split=0, s=8)
shade(plane(3.5, H - 2.95, (0, 3.5, 2.95), 'plaster:#a89a80', nx=6, ny=5), grimy(z0=2.95, s=9)); box(3.54, 2.9, .12, (-.14, 5.0, 2.9), 'castwall:#6a6a68', 0) # wall over the door, ceiling of the arcade
c = sheet(14.4, 15, (0, 0, 0), 'zinc:#7d766c', .25, .03, 'trap'); place(c, (0, -1.4 - 7.4, H + .05), (90, 0, 0)); c['cast'] = 0; c['lm'] = .4; c.data.flip_normals() if (c.matrix_world.to_3x3() @ c.data.polygons[0].normal).z > 0 else None
tag([ibeam(14, (0, y, H - .42), 0, .24) for y in (-4.4, -1.6, 1.2, 4.0)] + [ibeam(14.4, (x, -1.3, H - .18), 90, .16) for x in (-3.6, 0, 3.6)], cast=0, lm=.5)
for x in (-W + .09, W - .09): [box(.18, .26, H, (x, y, 0), 'castwall:#8d8a80', .01) for y in (3.72, -4.0)]

# ---------- door to the street (edge 1)
sh = P.shutter(3.2, 2.6, '#7f988c', '打烊', 3, .47); tag(sh['panel'], cast=0); edge(1, sh['panel']); edge(1, sh['frame'])
edge(1, tag([stencil('通達車業', .92, .2, (0, .034, .16), fg='#d8cfb4', a=.8, wear=.4), stencil('電話 三八〇四二七', .8, .085, (0, .034, .07), fg='#d8cfb4', a=.7, wear=.4, kind='text')], role='panel', cast=0))
edge(1, [stencil('機車　補胎　換油　電瓶', 2.7, .24, (0, -.056, 2.64), fg='#d8b56a', a=.75, wear=.45)])
edge(1, move(P.junction_box(.26, .36, .12, '#8a938c', 2), (1.87, .03, 1.25))); edge(1, move(V.extinguisher(True, 2), (-1.87, .03, .95)))
mat('paving', tile='whitetile', scale=2.4, tint='#434847', rough=.75)
plane(3.54, 2.9, (-.14, 5.0, .006), 'paving', lie=True); box(3.7, .14, .05, (-.1, 6.42, -.02), 'castwall:#7d7c78', .01)
move(P.meter_box(3, 2), (1.63, 5.45, 1.15), -90)
board = [box(.95, .13, 1.15, (0, -.065, 0), 'painted:#5f7a74', .008), box(.9, .01, 1.09, (0, -.131, .03), 'plywood:#a58d6c', 0)]
for fn, w, h, x, z, k in (('poster', .36, .5, -.2, .52, dict(title='出租', lines=['機車位', '月租七百'], seed=6, bg='#b9b096')), ('prices', .34, .45, .22, .58, {}), ('certificate', .3, .21, .18, .2, dict(title='停水通知', seed=4)), ('certificate', .26, .19, -.2, .18, dict(title='里民大會', seed=6))): board += paper(fn, w, h, (x, -.138, z), 0, 220, **k)
move(board, (1.63, 4.55, .98), -90)
paper('poster', .5, .72, (-X0 + .02, 4.6, 1.15), 90, 220, title='頂讓', lines=['老崙二街', '有意者敲門'], bg='#a39b84', wear=.8); paper('poster', .34, .48, (-X0 + .02, 5.25, 1.36), 90, 260, title='尋貓', lines=['橘色 很兇', '四二七巷'], bg='#8f9486', fg='#2a4a6a', wear=.8, seed=8)
lamp('point', (.2, 5.0, 2.9), '#c4dcff', 2.6, ([cyl(.13, .05, 16, (0, 0, -.05), 'painted:#8a938c'), cyl(.10, .03, 16, (0, 0, -.08), 'glow:#cfe0ff:6', 0)], [(0, 0, -.16)]), size=.1)

# ---------- street
LIT('road', 18, 6, (0, 9.45, .012), ppm=90, lie=True); LIT('road', 3.8, 6, (0, 15.4, .008), ppm=90, lie=True, lane=True)
LIT('street_far', 8.4, 5.6, (0, 20.5, -.75), ppm=150)
for s in (-1, 1): LIT('lane_side', 8, 4.6, (s * 1.62, 16.4, 0), -s * 90, seed=3 + s)
def shop(x, w, text, bg, fg, col, seed):
    q = P.shutter(w - .5, 2.45, col, '', seed, .4); L = q['panel'] + q['frame']; [o.pop('role', None) if 'role' in o else None for o in L]; move(L, (x, 12.3, .12)); r = [box(.34, .6, 3.4, (x - w / 2, 12.35, 0), 'mosaic:#5f6d74', .01), plane(w, 3.2, (x, 12.6, 2.4), 'mosaic:#66747c'), box(w, .9, .12, (x, 12.0, 0), 'castwall:#6d7074', .01)] + sign(text, w - .3, .62, (x, 12.16, 2.98), bg=bg, fg=fg, ppm=70, wear=.5); return tag(L + r, lm=.6)
shop(-3.25, 3.0, '順興五金行', '#2a4d62', '#c9c4b0', '#7f8f98', 1); shop(-6.3, 3.0, '阿滿麵店', '#6a2a24', '#d8c9a0', '#8a8478', 2); shop(3.25, 3.0, '永晴輪胎行', '#5b4a22', '#d8d2be', '#6f8890', 4); shop(6.3, 3.0, '美美洗衣', '#2f5a55', '#d2d0c0', '#8a8f94', 5)
vm = [box(.98, .7, 1.86, (0, .36, 0), 'painted:#8fa3ac', .02), LIT('machine', .9, 1.7, (0, -.002, .1), ppm=180)]; move(vm, (2.95, 11.62, .12))
move([cyl(.045, 2.5, 10, m='painted:#5f6a6c'), box(.3, .16, .56, (0, -.1, 1.74), 'dark', .02), LIT('walkman', .24, .5, (0, -.182, 1.77), ppm=260)], (1.38, 11.45, .1)) # signal for people on foot
light('area', (2.95, 11.4, 1.2), '#a9dcec', 9, (.8, 1.4), (2.75, 8, .6))
L, pt = V.street_lamp(5.6, 1.2, '#cfe0ff', 6, '通達 0427'); move(L, (-1.95, 11.35, 0), 0); light('spot', (-1.95, 10.2, 5.3), '#a9c8ff', 170, .2, (-1.6, 9.2, 0), 130, .8)
move(dup(L), (8.6, 0, 0)); light('spot', (6.65, 10.2, 5.3), '#a9c8ff', 110, .2, (5.4, 11, 0), 130, .8)
for c, x, y, r, k in (('#3d5a68', -1.12, 5.35, 176, {}), ('#8a8f92', 2.3, 10.75, 12, dict(variant=1)), ('#7a2f2a', -3.1, 10.7, -8, dict(cover='#6d7a84'))): move(V.scooter(c, seed=int(abs(x) * 10), plate='通-%04d' % (731 + 88 * int(x + 4)), **k), (x, y, .02), r)
light('area', (0, 7.4, 2.5), BLUE, 34, (3, .8), (0, 1.2, 0)); light('point', (0, 7.2, 2.2), BLUE, 5, .3)

# ---------- edge 0: tool cart, cartons, batteries, oil, a wheel
E0 = [tag(o, role='piece') for o in move(V.toolcart('#a8342a', 3), (.62, .32, 0), -6)]
for x, y, z, w, h, t, a, s in ((-.72, .42, 0, .56, .36, '老崙機油', 4, 1), (-.70, .43, .362, .54, .34, '化油器', -5, 2), (-.76, .42, .704, .5, .3, '輪胎內胎', 8, 3), (-.18, .46, 0, .42, .3, '空氣濾芯', -8, 4), (-.17, .47, .302, .4, .26, '煞車皮', 5, 5)): E0.append(pc(move(P.carton(w, .4, h, t, s), (x, y, z), a)))
for i, (x, y, z, a) in enumerate(((-.27, .42, .564, 12), (-.05, .5, .564, -8), (-.66, .4, 1.006, 20))): E0.append(pc(move(V.battery(['#22262b', '#2c4a66', '#22262b'][i]), (x, y, z), a)))
for c, big, x, y, z in (('#c8452f', True, -.86, .44, 1.006), ('#d8b23a', False, -.31, .10, 0), ('#d8b23a', False, -.19, .13, 0), ('#2f5f8a', True, -.02, .10, 0), ('#24262a', False, -.52, .46, 1.006)): E0.append(pc(move(V.oil_can('機油', c, big, 2), (x, y, z), g.uniform(-15, 15))))
E0.append(pc(move(V.wheel('steel'), (-1.0, .1, 0), 14)))
E0.append(pc(move(V.jerrycan('#5a6236', 2), (1.12, .3, 0), 10)))
edge(0, E0)

# ---------- edge 3: tyres, wheels, a drum
T = []
for x, n, r, w, y, s in ((-1.3, 5, .31, .19, .42, 1), (-.62, 7, .27, .12, .40, 2), (.72, 4, .315, .2, .46, 3), (1.34, 6, .265, .12, .42, 4)): T += [tag(o, role='piece') for o in move(V.tyre_stack(n, s, r, w), (x, y, 0))]
T.append(pc(move(V.oil_drum('#2f5876', '機油', 4), (.06, .46, 0), 8))); T.append(pc(move(V.oil_can('齒輪油', '#c8452f', True, 1), (-.04, .42, .885), 20))); T.append(pc(move(V.funnel('#d8a32c'), (.2, .5, .885))))
for k, x, a in (('cover', .36, 10), ('scooter', -.28, -16), ('scooter', 1.05, 8)):
    q = V.wheel(k); [setattr(o, 'matrix_world', Matrix.Translation((x, .10, 0)) @ Matrix.Rotation(rad(a), 4, 'Z') @ Matrix.Rotation(rad(-9), 4, 'X') @ o.matrix_world) for o in q]; T.append(pc(q))
edge(3, T)

# ---------- edge 5: scooter in pieces on the lift behind a steel guard, tool cabinet
def cutwheel(o, y, z, r):
    """takes the front wheel off a finished scooter"""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if math.hypot(v.co.y - y, v.co.z - z) < r and abs(v.co.x) < .075], context='VERTS'); bm.to_mesh(o.data); bm.free()
G = 'painted:#b98a2c'; B = 'painted:#33566c'; zd = .9; lf = move(V.lift_table(zd, '#33566c', 2.1, .62), (-.33, .54, 0), 90); sc = V.scooter('#4f9088', 1, seed=2, m='painted', plate='通-0427'); cutwheel(sc[0], -.64, .215, .222); lf += move(sc, (-.36, .54, zd + .005), 90)
fr = [box(.09, .09, 1.96, (x, .10, 0), G, .008) for x in (-1.65, .64)] + [box(2.2, .06, .07, (-.505, .10, z), G, .006) for z in (.88, 1.89)] + [box(2.2, .03, .8, (-.505, .11, .07), B, .006), box(2.3, .1, .07, (-.505, .11, 0), G, .005)] + [box(.008, .008, .95, (x, .085, .94), 'zinc', 0) for x in np.arange(-1.56, .58, .085)] + [box(2.2, .008, .008, (-.505, .077, z), 'zinc', 0) for z in np.arange(1.03, 1.88, .12)]
fr += [plane(2.14, .11, (-.505, .0915, .72), printed(), art=art('hazard', 2.14, .11, 220)), stencil('載重 300 公斤', .9, .15, (-1.0, .093, .4), fg='#d9d2b8', a=.8), *sign('維修中', .52, .24, (-1.15, .066, 1.42), 0, .012, bg='#d8c48c', fg='#a8302a', ppm=300, sub='請勿發動'), *move(V.rag('#8a4038', .3, 3, .2, .06), (.12, .07, 1.96)), *move(V.rag('#4a6674', .27, 5, .17, .06), (-.62, .07, 1.96))]
K = 'painted:#74332a'; cx = 1.19; cab = [box(.92, .5, 1.82, (cx, .32, .08), K, .012), box(.86, .44, .08, (cx, .33, 0), 'dark', 0)] + [box(.425, .02, .82, (cx + s * .22, .062, 1.05), K, .006) for s in (-1, 1)] + [box(.02, .03, .12, (cx + s * .035, .045, 1.4), 'chrome', .004) for s in (-1, 1)] + [box(.26, .006, .012, (cx + s * .22, .05, 1.72 + i * .028), 'dark', 0) for s in (-1, 1) for i in range(4)]
for i, (z, h) in enumerate(((.12, .24), (.37, .2), (.58, .16), (.75, .13), (.89, .13))): cab += [box(.86, .02, h - .012, (cx, .062, z), K, .005), box(.7, .02, .018, (cx, .046, z + h - .045), 'chrome', .004)]
cab += [decal('tags', .4, .62, (cx - .22, .05, 1.08), ppm=300, seed=2), *move(V.toolbox('#33566c'), (cx - .15, .34, 1.90), 10), *move(P.carton(.36, .3, .22, '墊片', 6), (cx + .24, .36, 1.90), -8)]
stick = [o for o in cab if 'decal' in o]; edge(5, [shade(join([o for o in fr + cab if o not in stick], 'guard'), lambda p: np.clip(1 - .5 * np.exp(-p[:, 2] / .22) - .25 * wob(p * 3, 2), .1, 1)), *stick, *lf])

# ---------- what the back rows stand on
def stand(i, w, rows, kind, x=0):
    L = []
    for y0, y1, z in rows:
        if kind == 'wood': L += [box(w, y1 - y0, .045, (x, (y0 + y1) / 2, z - .045), 'plywood:#8d7a5e', .004), box(w - .04, .03, z - .05, (x, y0 + .03, 0), 'wood:#6d5a45', .003)] + [box(.09, .06, z - .05, (x + q, y0 + .0, 0), 'wood:#7d6a50', .004) for q in np.linspace(-w / 2 + .1, w / 2 - .1, 4)]
        else: L += [box(w, y1 - y0, .03, (x, (y0 + y1) / 2, z - .03), 'steel:#7d8488', .003), box(w, .05, .06, (x, y0 + .025, z - .062), 'painted:#b98a2c', .003), box(w - .06, .02, max(.02, z - .1), (x, y0 + .08, .02), 'painted:#33403f', 0)] + [box(.05, .05, z - .04, (x + q, y0 + .03, 0), 'painted:#33403f', .003) for q in np.linspace(-w / 2 + .05, w / 2 - .05, 4)]
    return edge(i, tag(L, role='static'))
for i, k in ((2, 'steel'), (4, 'wood'), (6, 'steel')): stand(i, S['segs'][i]['w'] - .02, ((.82, 1.5, .3), (1.5, 2.22, .6)), k)
stand(0, 2.3, ((1.6, 2.34, .3),), 'wood'); stand(3, 3.36, ((1.6, 2.3, .3),), 'steel')

# ---------- left bay and west wall
move([box(2.56, .14, .68, (0, .07, -.02), 'painted:#8a6a3a', .006), LIT('sign', 2.5, .64, (0, -.002, 0), ppm=260, text='通達車業', bg='#b89f6c', fg='#8f2413', border='#a0601a', lamp=.7, wear=.6)], (-4.4, N - .16, 2.56))
light('area', (-4.4, N - .3, 2.8), '#ffdf9e', 3, (2.4, .5), (-4.4, 3.5, 1.4))
def shelf(w, at, rot, d=.26, m='wood:#8d7355'): return move([box(w, d, .03, (0, -d / 2, 0), m, .004)] + [box(.02, d - .03, .02, (x, -d / 2, -.02), 'painted:#4a4e50', 0) for x in np.linspace(-w / 2 + .15, w / 2 - .15, 4)] + [box(.02, .012, .22, (x, -.006, -.22), 'painted:#4a4e50', 0) for x in np.linspace(-w / 2 + .15, w / 2 - .15, 4)], at, rot)
shelf(3.6, (-4.7, N, 2.14), 0); x = -6.4
while x < -3.05:
    k = g.random(); c = str(g.choice(['#c8452f', '#2f5f8a', '#d8b23a', '#3b7a52', '#24262a']))
    if k < .5: move(V.oil_can(str(g.choice(['機油', '齒輪油', '煞車油'])), c, True, 1), (x, N - .13, 2.17), g.uniform(-12, 12)); x += .2
    elif k < .75: move(V.bottle(c, 'tin', '黃油', 1), (x, N - .13, 2.17)); x += .2
    else: move(V.carton(.26, .2, .16, '軸承', None, 1), (x + .04, N - .13, 2.17), g.uniform(-6, 6)); x += .32
move(V.pegboard(2.0, 1.0, 4), (-3.5, N, 1.05)); move(V.shelf_unit(1.2, 2.0, 'parts', 3, levels=4), (-W + .23, 4.86, 0), 90); move(V.compressor('#b8452f'), (-5.25, 5.35, 0), 8)
lamp('spot', (-5.45, 4.55, 4.2), WARM, 26, V.pendant(1.42, .24, '#2f5d4c', '#ffcf8c', 8), size=.1, angle=150, blend=.7, off=.02)
light('point', (-5.45, 4.55, 2.6), WARM, 3, .12)
move(V.workbench(1.8, 2), (-W + .36, 1.55, 0), 90); move(V.pegboard(1.9, 1.0, 7, '#9a8a6a'), (-W, 1.5, 1.2), 90)
def window(y, w, z=2.62, h=.95, seed=1):
    L = [LIT('frosted', w, h, (0, -.004, 0), ppm=130, seed=seed), box(w + .16, .12, .07, (0, -.03, -.07), 'castwall:#8d8a80', .005), box(w + .1, .08, .05, (0, -.01, h), 'painted:#3f5a54', .003)] + [box(.045, .07, h, (q, -.01, 0), 'painted:#3f5a54', .003) for q in (-w / 2, w / 2)] + [box(.028, .05, h, (w * (i / 4 - .5), -.01, 0), 'painted:#3f5a54', .002) for i in (1, 2, 3)] + [box(w, .05, .028, (0, -.01, h / 2 - .014), 'painted:#3f5a54', .002)]
    return move(L, (-W, y, z), 90)
for i, y in enumerate((2.35, -.15, -2.65)): window(y, 2.05, seed=11 + i); light('area', (-W + .25, y, 3.05), BLUE, 16, (1.9, .8), (-2, y, 0))
lamp('point', (-4.62, 1.25, 4.2), '#ffa95c', 9, V.work_lamp(2.12, '#d8761f', '#ffcf8c', 8, 2), size=.06)
paper('prices', .8, 1.05, (-W, -1.35, 1.52), 90, 200, frame='wood:#7a5f40'); paper('certificate', .42, .3, (-W, -.45, 2.1), 90, frame='painted:#8a6a3a', seed=1); paper('certificate', .42, .3, (-W, -.45, 1.7), 90, frame='painted:#8a6a3a', title='檢驗合格', seed=2); paper('calendar', .42, .62, (-W, -2.35, 1.75), 90)
move(V.exhaust_fan(.42, 260, '#6f7a7a')[0], (-6.42, N, 2.56), 0)
move(P.wall_fan('#7f9a8c', .24, 300, 14), (-W, 3.42, 2.2), 90)

# ---------- right bay with the mezzanine
MZ = 2.74; my = 4.5; tag(ibeam(bay, ((X0 + W) / 2, my, MZ - .16), 0, .16, 'painted:#6d4a2c'), cast=1); mz = [box(bay, N - my, .03, ((X0 + W) / 2, (N + my) / 2, MZ), 'steel:#6d6f70', 0)] + [ibeam(N - my, (x, (N + my) / 2, MZ - .13), 90, .12, 'painted:#4c4238') for x in (3.3, 4.6, 5.9)] + [box(bay, .02, .1, ((X0 + W) / 2, my - .06, MZ), 'painted:#b98a2c', .003)]
mz += [box(.04, .04, 1.0, (x, my, MZ), 'painted:#b98a2c', .004) for x in (2.2, 3.3, 4.4, 5.55, 6.9)] + [box(b - a, .035, .035, ((a + b) / 2, my, MZ + z), 'painted:#b98a2c', .004) for a, b in ((2.2, 4.4), (5.55, 6.9)) for z in (.5, .97)]
mz += [box(.09, .09, MZ - .16, (4.52, my, 0), 'painted:#6d4a2c', .006)]
def stair(x, y0, y1, w=.62, n=11):
    L = math.hypot(y1 - y0, MZ); t = math.degrees(math.atan2(MZ, y1 - y0)); r = []
    for s in (-1, 1): q = box(.02, L, .16, (0, 0, 0), 'painted:#6d4a2c', .003, base=False); place(q, (x + s * w / 2, (y0 + y1) / 2, MZ / 2), (t, 0, 0)); r += [q, tube([(x + s * w / 2, y0 - .02, .0), (x + s * w / 2, y0 - .12, .95), (x + s * w / 2, y1 - .14, MZ + .92), (x + s * w / 2, y1, MZ + .97)], .018, 7, 'painted:#b98a2c', round_=.15), tube([(x + s * w / 2, (y0 + y1) / 2, MZ / 2), (x + s * w / 2, (y0 + y1) / 2 - .3, MZ / 2 + .62)], .014, 6, 'painted:#b98a2c')]
    for i in range(1, n): k = i / n; r.append(box(w, .2, .025, (x, y0 + (y1 - y0) * k, MZ * k), 'steel:#8a8c8c', .003))
    return r
mz += stair(4.98, 3.42, my)
def pile(L): return [move(P.carton(w, .4, h, t, s), at, a) for w, h, t, s, at, a in L]
pile([(.6, .42, '排氣管', 1, (2.75, 5.0, MZ + .03), 4), (.5, .36, '後照鏡', 2, (3.4, 4.95, MZ + .03), -6), (.46, .3, '坐墊', 3, (3.38, 4.97, MZ + .39), 5), (.6, .4, '擋泥板', 4, (6.1, 4.95, MZ + .03), 3), (.52, .36, '老崙機油', 5, (6.05, 5.0, MZ + .43), -7), (.5, .4, '車燈', 6, (6.65, 5.0, MZ + .03), 9), (.55, .4, '鏈條', 7, (2.8, 5.03, MZ + .45), -5)])
sign('永晴輪胎', 1.7, .5, (4.35, my + .1, MZ + .05), 0, .06, bg='#2a5a74', fg='#e2d9bd', wear=.8)
lamp('point', (4.0, N, MZ + .62), WARM, 5, V.cage_lamp('#ffcf8c', 8), size=.08)
for i in range(4): o = move(V.tyre(.29, .14, i), (5.45 + .03 * i, 5.3, MZ + .03 + .14 * i))
lamp('spot', (3.5, 5.0, MZ - .13), WARM, 16, V.pendant(.24, .17, '#8a3a2a', '#ffcf8c', 8), size=.1, angle=160, blend=.8, off=.02)
lamp('spot', (5.9, 4.95, MZ - .13), WARM, 26, V.pendant(.3, .19, '#2f5d4c', '#ffcf8c', 8), size=.1, angle=160, blend=.8, off=.02)
move(V.shelf_unit(1.2, 1.9, 'oil', 5, levels=4, tyres=False), (W - .23, 4.9, 0), -90); move(V.engine_block('#7d8286'), (5.75, 5.45, 0), 200)
paper('calendar', .4, .58, (3.0, N, 1.95), 0, day='21', seed=4)
shelf(3.5, (5.05, N, 2.08), 0, .24); x = 3.45
while x < 6.6: c = g.choice(['#e8e2d2', '#d8b23a', '#2f5f8a', '#b8322a', '#8f7a5c']); n = 1 + int(g.integers(3)); [move(V.carton(.24, .2, .1, str(g.choice(['火星塞', '皮帶', '燈泡'])), str(c), 1), (x, N - .12, 2.11 + .101 * i), g.uniform(-4, 4)) for i in range(n)]; x += g.choice([.26, .26, .34])

# ---------- east wall: tyres in rows, exhausts, clock, altar
for j, z in enumerate((2.16, 2.80)):
    tube([(W - .1, .75, z + .20), (W - .1, 3.6, z + .20)], .018, 6, 'steel')
    for i in range(6): place(ring(.27 + .012 * (i % 3), .115), (W - .12, 1.0 + i * .47 + .06 * j, z - .06), (90, 0, 90 + g.uniform(-9, 9)))
move(V.exhaust_pipes(5, 3), (W, -1.05, 2.6), -90); move(V.hose_reel(), (W, -2.5, 1.75), -90)
a = [box(.62, .3, .035, (0, -.15, 0), 'wood:#6a2f22', .005), box(.56, .02, .46, (0, -.012, .035), 'wood:#7a2a20', .004), plane(.5, .42, (0, -.024, .05), printed(), art=art('altar_paper', .5, .42, 300)), lathe([(0, 0), (.05, 0), (.062, .05), (.055, .085), (.045, .085), (.04, .06), (0, .06)], 16, (0, -.17, .035), 'brass')] + [tube([(x, -.17 + y, .09), (x * 1.4, -.17 + y * 1.4, .24)], .0025, 4, 'matte:#8a4a34') for x, y in ((0, 0), (.012, .008), (-.012, .006))] + [cyl(.03, .10, 10, (s * .2, -.17, .035), 'gloss:#b8261c', .006) for s in (-1, 1)] + [lathe([(0, 0), (.018, .012), (.02, .03), (.008, .06), (0, .075)], 10, (s * .2, -.17, .137), 'glow:#ff2a14:9') for s in (-1, 1)]
move(a, (W, .18, 2.32), -90); light('point', (W - .3, .18, 2.56), '#ff2c16', 2.2, .08)
c = [cyl(.17, .04, 28, (0, 0, 0), 'painted:#8a3a2a', .008), plane(.31, .31, (0, 0, 0), printed(), art=art('clock', .31, .31, 520))]; place(c[0], (0, 0, 0), (90, 0, 0)); place(c[1], (0, -.041, -.155)); move(c, (W, -2.0, 2.55), -90)
lamp('point', (W, 3.45, 1.98), ORG, 7, V.cage_lamp('#ff9a48', 6), -90, size=.08)
for x, y, I, a in ((W - .6, 2.1, 30, 90), (W - .6, -3.4, 18, 90)): lamp('area', (x, y, 3.42), YEL, I, V.batten(1.5, YEL, 5, 2), a, size=(.1, 1.3), to=(W - .1, y, 1.2)); [tube([(x, y + q, 3.42), (x, y + q, H - .1)], .004, 4, 'steel', caps=False) for q in (-.5, .5)]
# front corners, out of the way of the camera
move(P.door_metal('#4f6a62', 3, False), (W, -4.9, 0), -90); lamp('point', (W, -4.9, 2.2), '#5fe0a0', .8, V.exit_lamp('安全門', 1.5), -90)
for x, y, c, s in ((6.55, -3.75, '#7a3a2c', 1), (6.6, -5.9, '#2f5876', 2)): move(V.oil_drum(c, '廢油' if s == 1 else '機油', s), (x, y, 0), -80)
move(P.door_wood('#d8c8ac', 2), (-W, -4.7, 0), 90); sign('廁所', .4, .2, (-W + .02, -4.7, 2.16), 90, .015, bg='#e2d9bd', fg='#2a5a74', ppm=300)
move(P.hand_truck('#3f6a72'), (-6.5, -3.75, 0), 60); lamp('area', (-W + .6, -4.4, 3.42), YEL, 9, V.batten(1.2, YEL, 5, 1), 90, size=(.1, 1.1))
for x, y in ((-2.7, 1.2), (2.7, 1.2), (0, -1.6)): lamp('area', (x, y, H - .42), YEL, 9, V.batten(1.5, YEL, 5, 2, x > 1), size=(1.3, .1))
# cables and pipes
for y in (.8, .86, 4.2): tag(tube([(-W + .1, y, H - .5), (W - .1, y, H - .5)], .02, 6, 'zinc'), cast=0)
tag(P.cable_bundle((-X0 - .1, 5.9, 3.9), (-W + .1, 5.9, 3.5), 4, 2, sag=.2), cast=0)

# dirt that tells of water, screws and hands
DIRT = (
    ('rust_streak', .3, 1.0, (-W, 3.1, 1.62), 90, {}), ('rust_streak', .26, .8, (-W, .75, 1.82), 90, dict(seed=3)), ('water_stain', 1.8, 1.1, (-5.6, N, 3.2), 0, dict(open=True)),
    ('water_stain', 1.5, 1.0, (-W, 4.4, 2.9), 90, dict(seed=4, open=True)), ('wall_crack', 1.0, 1.2, (-2.75, N, 2.1), 0, dict(seed=2)), ('peel', .9, .7, (-W, -3.0, .75), 90, dict(seed=5)),
    ('peel', .8, .6, (3.1, N, 1.0), 0, dict(seed=2)), ('peel', .7, .8, (5.2, N, .5), 0, dict(seed=6)), ('water_stain', 1.4, .8, (-.7, 3.5, 3.2), 0, dict(seed=7)),
    ('rust_streak', .3, .7, (1.2, 3.5, 3.0), 0, dict(seed=8)), ('soot', .5, .9, (W, .18, 2.8), -90, dict(a=.6)), ('tape_marks', .8, .7, (W, -2.9, 1.5), -90, dict(seed=3)),
    ('tape_marks', .5, .5, (1.63, 5.8, 1.3), -90, dict(seed=4)), ('rust_streak', .22, .6, (-1.86, 3.43, 2.3), 0, dict(seed=9, head=False, a=.5)), ('rust_streak', .2, .7, (1.86, 3.43, .55), 0, dict(seed=10, head=False, a=.5)))
for fn, w, h, at, a, k in DIRT: decal(fn, w, h, at, a, 110, **{'seed': 1, **k})
edge(5, [decal('stain', 1.9, .7, (-.5, .094, .08), ppm=110, color='#17120d', a=.55, seed=4, kind='scuff')])
for x, y, w, h, i in ((-.5, 4.6, 2.2, 1.5, 3), (.9, 5.5, 1.4, 1.2, 5)): decal('stain', w, h, (x, y, .012), ppm=70, lie=True, color='#0f0e0c', a=.6, seed=i)
cable((-W + .1, N - .05, 3.55), (-1.95, N - .05, 3.85), .12, .008)
move(P.pipe_run([(-1.4, -.04, 3.5), (1.55, -.04, 3.5), (1.55, -.04, 2.3)], .016), (-5.4, N, 0))

# plain surfaces share one material: its own colour goes into the vertices
def thrift(d, to=dict(matte='satin', dark='satin', body='satin', smoked='gloss', brass='chrome')):
    L = [q.name for q in d.materials]
    if not any(q in to for q in L): return
    c = d.color_attributes.get('Col') or d.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); n = len(d.vertices); q = np.ones(n * 4, np.float32); len(c.data) and c.data.foreach_get('color', q); q = q.reshape(-1, 4)
    if not q.any(): q[:] = 1
    for i, m in enumerate(L):
        if m in to: use(to[m]); v = np.unique([k for f in d.polygons if f.material_index == i for k in f.vertices]).astype(int); q[v, :3] *= np.array(S['mats'][m]['tint']) / np.array(S['mats'][to[m]]['tint']); d.materials[i] = bpy.data.materials[to[m]]
    c.data.foreach_set('color', q.clip(0, 1).reshape(-1))
for d in {o.data for o in bpy.context.scene.objects if o.type == 'MESH'}: thrift(d)
# few draw calls: everything that stands throws a shadow, what hangs high or shines does not
for o in bpy.context.scene.objects:
    if o.type == 'MESH' and o.get('role', 'static') in ('static', 'spin') and 'decal' not in o: m = [S['mats'][q.name] for q in o.data.materials]; o['cast'] = int(all(not q['glow'] for q in m) and o.get('cast', 1) and size([o])[0][2] < 3.3)
floor('concrete', 3.0, '#b9bcc0', paint='ground', size=17, ppm=120, rough=.95)
finish()
