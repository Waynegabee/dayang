"""停車塔頂樓: open top deck of an old parking tower, night, rain, the last day of the lease. See README.md.
Layers from the ring outwards: cars, roof garden and old signs; parapet, stair hut, tanks and lamp posts; roofs across the street and the billboard (true size); blocks at a third and towers at a sixth of their size (pictures on boxes); sky."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import props_street as P, props_vehicle as V
LAMP, WARM, STREET, RED = '#dbe8ff', '#ffc27a', '#ffa062', '#ff2414'
begin('roof', fog='#272d39', fd=.017, hemi=['#8fa6c4', '#12151b', .55], key=['#dfe9ff', 90, [2, 6.8, 2.2]], fills=[['#9cc0ff', 22, [-6.4, 3.4, -1.6]], ['#ffab60', 20, [6.2, 2.6, -3.6]]], rim=['#bcd4ff', 1.15], wet=.65, env=.34, rain=1, amb=('#3a4c6c', .5))
V.kit_cache = lambda: {k: d for k, d in S['cache'].items() if isinstance(d, bpy.types.Mesh)} # props_street keeps lists in the same place
r = np.random.default_rng(7); sin, cos = math.sin, math.cos
CAST = 'castwall:#8f949a'

def one(objs, name=None, **k): return tag(join(objs, name), **k)
def lit(got, at, rot, color, I, size=.12, scale=1, **k):
    """places a lamp (objects, points) and puts its light in front of it"""
    o, pts = got; move(o, at, rot, scale); M = Matrix.Translation(at) @ Matrix.Rotation(rad(rot), 4, 'Z') @ Matrix.Scale(scale, 4)
    for p in pts: light('point', tuple(M @ Vector(p)), color, I, size, **k)
    return o
def lean(o, x, y, deg, yaw=0, roll=0, z=0):
    """a board leaning backwards: lower edge at depth y, its lowest corner at height z"""
    M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rad(yaw), 4, 'Z') @ Matrix.Rotation(rad(-deg), 4, 'X') @ Matrix.Rotation(rad(roll), 4, 'Y')
    for q in everything(o): q.matrix_world = M @ q.matrix_world
    return move(o, (0, 0, z - min((q.matrix_world @ v.co).z for q in everything(o) for v in q.data.vertices)))
def facing(x, y): return math.degrees(math.atan2(-x, y)) # turn that makes a front (-y) look at the ring

# ---------- parapets
def parapet(a, b, h=.9, seed=0, rail=True, dirt=True):
    """cast wall with coping and pipe rail from a to b; the deck is on its -y side when b lies to the right of a"""
    a, b = Vector(a), Vector(b); L = (b - a).length; rot = math.degrees(math.atan2(b.y - a.y, b.x - a.x)); n = max(1, round(L / .6)); w = plane(L, h, (0, 0, 0), CAST, nx=n, ny=3); shade(w, lambda p: np.stack([.5 + .5 * np.clip(p[:, 2] / .5, 0, 1)] * 3, 1) * (1, 1, .98)); back = place(plane(L, h + 5, m=CAST), (0, .2, -5), 180)
    o = [w, back, box(L + .02, .32, .09, (0, .1, h), 'concrete:#a9adb2', .015)] + [box(.12, .1, .02, (x, .1, h + .09), 'zinc', 0) for x in np.arange(-L / 2 + .3, L / 2, 1.5) if rail]
    if rail: o += [tube([(x, .1, h + .1), (x, .1, h + .42)], .02, 6, 'zinc') for x in np.arange(-L / 2 + .3, L / 2, 1.5)] + [tube([(-L / 2, .1, h + z), (L / 2, .1, h + z)], .022, 6, 'zinc', caps=False) for z in (.27, .43)]
    if dirt:
        for i, x in enumerate(np.arange(-L / 2 + .9, L / 2 - .6, 1.8)): o.append(decal('runs', 1.7, h - .02, (x + r.uniform(-.2, .2), -.001, .01), seed=1 + (i + seed) % 3, a=.75)); (i + seed) % 2 or o.append(decal('moss', 1.5, .5, (x + .5, -.003, 0), seed=1 + (i + seed) % 2, a=.7))
    return move(o, tuple((a + b) / 2) + (0,), rot)
X0, X1, YN, YS = -9.6, 10.2, 6.4, -9.2
parapet((X0, YN), (4.4, YN), seed=0); parapet((8.8, YN), (X1, YN), seed=1); parapet((X0, YS), (X0, YN), seed=2); parapet((X1, YN), (X1, YS), seed=4); parapet((X1, YS), (X0, YS), seed=6, dirt=False)
for x, y, z in ((X0, YN, 0), (X1, YN, 0), (X0, YS, 0), (X1, YS, 0)): box(.42, .42, 1.12, (x, y, 0), CAST, .02)

# ---------- 0: car, side to the ring. 3: older car, seen from its front corner
c = V.car('#621c1c', '收-0731', 0, 3); s = plane(.12, .2, m=printed(rough=.6), art=art('slip', .12, .2, 500)); s.matrix_world = Matrix.Translation((-.66, -.30, 1.018)) @ Matrix.Rotation(rad(-90), 4, 'Z') @ Matrix.Rotation(rad(-56), 4, 'X') @ Matrix.Rotation(rad(8), 4, 'Y'); edge(0, tag([*c, s], lm=1.6, soft=2), x=-.28, y=1.0)
c = V.car('#a9b2b0', '永-4419', 1, 8); n = plane(.42, .56, m=printed(rough=.6), art=art('notice', .42, .56, 420)); n.matrix_world = Matrix.Translation((-.62, -.05, 1.045)) @ Matrix.Rotation(rad(-90), 4, 'Z') @ Matrix.Rotation(rad(-56), 4, 'X') @ Matrix.Rotation(rad(-5), 4, 'Y'); move([*c, n], rot=180); edge(3, tag([*c, n], lm=1.6, soft=2), x=-.42, y=1.05, rot=-5)
move(V.wheel_stop(1.6, 2), (-5.95, 4.6, 0), 90); move(V.wheel_stop(1.6, 5), (6.0, 5.3, 0), 3)

# ---------- what rows 2 and 3 of the people stand on
def stand(i, w, kind):
    """kerb 0.3 high for row 2, on it pallets, crates or planks up to 0.6 for row 3"""
    k = box(w, 1.5, .3 if kind != 1 else .27, (0, 1.53, 0), 'concrete:#8f9499', .025); o = [k]
    if kind == 1: o += [box(w / 2 - .02, .72, .03, (x, 1.14, .27), 'plywood:#8a8478', .004, rot=r.uniform(-.6, .6)) for x in (-w / 4, w / 4)]
    n = round(w / 1.1)
    for j in range(n):
        x = (j + .5) * w / n - w / 2; q = P.pallet(w / n - .04, .74, i + j); a, b = size(q); h = b[2] - a[2]; o += [*move(q, (x, 1.88, .3), r.uniform(-2, 2)), *move(dup(q), (0, 0, h), 0)]; o.append(box(w / n - .06, .72, max(.012, .3 - 2 * h), (x, 1.88, .3 + 2 * h), 'plywood:#77726a', .003, rot=r.uniform(-1, 1)))
    return edge(i, one(o, 'stand'), role='static')
stand(1, 3.2, 0); stand(4, 3.6, 1); stand(5, 3.6, 0)

# ---------- 2: roof garden (pieces)
def cabbage(at, k=1, seed=0):
    g = np.random.default_rng(seed); o = [lathe([(0, 0), (.07, .01), (.1, .07), (.075, .14), (0, .165)], 10, m='matte:#a3b47a')]
    for i in range(11):
        a = i * 137.5; ln = .13 + .012 * i; el = rad(68 - i * 4.6); v = [((t * ln * cos(el * (1 - .25 * t))) + .03, s * ln * .62 * sin(math.pi * min(1, .25 + .62 * t)), t * ln * sin(el) + .03 * abs(s) + .012 * sin(9 * s + i) * t) for t in (0, .35, .7, 1) for s in (-1, -.4, .4, 1)]; f = [(j * 4 + q, j * 4 + q + 1, j * 4 + q + 5, j * 4 + q + 4) for j in range(3) for q in range(3)]; f += [t[::-1] for t in f]; o.append(place(mesh('leaf', v, f, m='satin:#%02x%02x%02x' % tuple(int(c * g.uniform(.75, 1.1)) for c in (92 + 3 * (11 - i), 124 + 2 * (11 - i), 66 + 2 * (11 - i))), smooth=True), rot=a))
    return move(join(o, 'cabbage'), at, g.uniform(0, 360), k)
def cabbagebox(seed): b = P.foam_box(open=True, seed=seed, h=.27); return join([*b, box(.5, .32, .04, (0, 0, .19), 'matte:#2b2119', .01), *[cabbage((x, y, .215), g, seed * 7 + i) for i, (x, y, g) in enumerate(((-.16, .03, 1), (.02, -.05, .85), (.18, .04, 1.05)))]], 'cabbages')
def can():
    """galvanised watering can"""
    return join([lathe([(0, 0), (.11, 0), (.115, .01), (.1, .2), (.09, .23), (.082, .23), (.09, .2), (0, .19)], 16, m='zinc:#a8c4c0'), tube([(.1, 0, .05), (.2, 0, .14), (.3, 0, .27)], .016, 7, 'zinc:#a8c4c0'), place(lathe([(.016, 0), (.045, .05), (.045, .055), (0, .06)], 10, m='zinc:#a8c4c0'), (.295, 0, .265), (0, 50, 0)), tube([(.06, 0, .22), (.03, 0, .33), (-.08, 0, .32), (-.13, 0, .2), (-.105, 0, .06)], .009, 6, 'zinc:#a8c4c0', round_=.06)], 'can')
def bricks(n, seed):
    g = np.random.default_rng(seed); return join([box(.21, .1, .058, ((i % 2) * .115 * (l % 2 == 0) + g.uniform(-.008, .008), (i % 2) * .115 * (l % 2) + g.uniform(-.006, .006), l * .06), 'brick:#c9b2a4', .004, rot=90 * (l % 2 == 0) + g.uniform(-4, 4)) for l in range(n) for i in range(2)], 'bricks')
def trellis(w=1.5, h=1.75, seed=1):
    """bamboo canes tied to a frame, runner beans climbing up: vines wind round the canes, the leaves sit on them in threes, some pods"""
    g = np.random.default_rng(seed); B = 'wood:#b9a06a'; X = np.linspace(-w / 2, w / 2, 6); E = [(x, x + g.uniform(-.05, .05), g.uniform(-.02, .02), h + g.uniform(-.12, .15)) for x in X]
    o = [tube([(a, 0, 0), (b, c, d)], .011, 6, B) for a, b, c, d in E] + [tube([(-w / 2 - .08, -.015, z), (w / 2 + .08, -.015, z + g.uniform(-.03, .03))], .009, 6, B) for z in (.5, 1.0, 1.5) if z < h]; v, f, C = [], [], []
    def leaf(c, a, k, tone): # c: root, a: direction it hangs to in the xz plane, folded along the middle, pointed
        d = np.array([sin(a), -.45 + g.uniform(-.25, .25), -cos(a) * .8]); d /= np.linalg.norm(d); s = np.cross(d, (0, -1, 0)); s /= np.linalg.norm(s); n = np.cross(s, d); j = len(v); up = n * k * .16 * (1 if n[1] < 0 else -1); v.extend([c, c + d * k * .38 + s * k * .46 + up, c + d * k * .5, c + d * k * .38 - s * k * .46 + up, c + d * k * 1.08 - up * .8]); q = [(j, j + 2, j + 1), (j, j + 3, j + 2), (j + 1, j + 2, j + 4), (j + 2, j + 3, j + 4)]; f.extend(q + [t[::-1] for t in q]); C.extend([tone * .6, tone, tone * .72, tone, tone * 1.1])
    for a, b, c, d in E:
        if g.random() < .12: continue
        t = np.linspace(0, g.uniform(.72, 1), 26); ph = g.uniform(0, 6); px, py = a + (b - a) * t + .02 * np.cos(t * 21 + ph), c * t + .02 * np.sin(t * 21 + ph); V = np.stack([px, py, d * t], 1); o.append(tube([tuple(p) for p in V], .004, 3, 'satin:#5f7440', caps=False))
        for i in range(2, 26):
            for _ in range(int(g.integers(1, 3))):
                s = g.choice((-1, 1)); m = V[i] + (s * g.uniform(.02, .075), -g.uniform(.01, .05), g.uniform(-.02, .03)); k = g.uniform(.055, .085) * (1.15 - .45 * t[i]); T = g.uniform(.45, .95)
                for e in (-1.05, 0, 1.05): leaf(m, e + s * .35 + g.normal() * .15, k * (1 if e == 0 else .86), T)
            if g.random() < .16: p = V[i] + (g.uniform(-.05, .05), -.035, -.02); o.append(tube([tuple(p), tuple(p + (.006, -.004, -.06)), tuple(p + (.018, 0, -.12))], .005, 4, 'satin:#7f9a4a'))
    q = mesh('leaves', v, f, m='satin:#64844a'); C = np.array(C); shade(q, lambda p: np.clip(C, 0, 1) if len(p) == len(C) else np.ones(len(p))); return join([*o, q], 'trellis')
def bench(w=2.5): return join([box(w, .3, .035, (0, 0, .3), 'wood:#8d8272', .006)] + [bricks(5, i) if i < 0 else box(.2, .22, .3, (x, 0, 0), 'brick:#b8a094', .006) for i, x in enumerate((-w * .42, 0, w * .42))], 'bench')
G = [bench(), *[one(P.planter_foam(i, c)) for i, c in enumerate(('scallion', 'scallion', 'herb'))], cabbagebox(2), cabbagebox(5), one(P.potted_plant(0, 2)), one(P.potted_plant(1, 4)), one(P.potted_plant(3, 1)), trellis(1.25, 1.8, 1), trellis(1.2, 1.65, 5), can(), bricks(4, 1), bricks(2, 3), one(P.bucket('#7a3340', water=True)), one(P.planter_foam(7, 'mix'))]
for o, (x, y, z, a) in zip(G, ((0, .52, 0, 0), (-.95, .5, .335, 3), (-.32, .53, .335, -4), (.95, .54, .335, 2), (-.98, .2, 0, -3), (.33, .19, 0, 5), (1.27, .2, 0, 0), (1.18, .86, 0, 40), (-1.2, .9, 0, 0), (-.6, .86, 0, 0), (.62, .86, 0, 0), (-.34, .16, 0, 200), (.86, .16, 0, 10), (1.02, .1, 0, 70), (-1.42, .22, 0, 0), (.32, .52, .335, 178))): move(o, (x, y, z), a)
edge(2, tag(G, role='piece', lm=1.5), y=.07)

# ---------- 6: taken-down signs (pieces)
FR = 'painted:#5a6064'
def board(text, w, h, **k): return join(sign(text, w, h, depth=.09, frame=FR, ppm=300, wear=.75, **k), 'board')
def pic(fn, w, h, ppm=300, **k): return join([box(w, .06, h, (0, .03, 0), FR, .006), plane(w - .015, h - .015, (0, -.002, .0075), printed(), art=art(fn, w, h, ppm, **k))], 'board')
def trestle(w=1.5, h=1.0): return join([tube([(x, y * .28, 0), (x, 0, h)], .018, 6, 'painted:#b07a2a') for x in (-w / 2, w / 2) for y in (-1, 1)] + [tube([(-w / 2 - .08, 0, h), (w / 2 + .08, 0, h)], .024, 8, 'painted:#b07a2a')] + [tube([(x, -.17, .4), (x, .17, .4)], .012, 6, 'painted:#b07a2a') for x in (-w / 2, w / 2)], 'trestle')
def tubes(n=7):
    g = np.random.default_rng(3); return join([lean(cyl(.014, 1.2, 8, m='satin:#d9ddd8', bevel=.003), g.uniform(-.12, .12), .02 + .03 * (i % 3), 16 + g.uniform(-2, 2), roll=g.uniform(-7, 7)) for i in range(n)], 'tubes')
moon = board('月租', .82, 1.95, vert=True, bg='#efe9d6', fg='#b8261e', border='#b8261e', sub='每月三千')
full = board('滿', 1.02, 1.02, bg='#a5231c', fg='#fff0d2', border='#fff0d2')
arr = pic('arrow', 1.5, .46, bg='#1f5a94', text='入口'); arr2 = pic('arrow', .95, .3, bg='#2c6b46', flip=True, text='出口'); park = board('停車', .62, 1.55, vert=True, bg='#1f5a94', fg='#f3f1e6', border='#f3f1e6'); high = pic('sign', 1.7, .3, text='限高 2.1 公尺', bg='#d9ae2c', fg='#1d1b18', wear=.8)
bar = one(V.barrier('board', 1.3, 4)); pp = letters('P', .95, .13, m='painted:#d8d4c6', bevel=.006); frame = join([tube([(-.4, 0, 0), (-.4, 0, 1.7), (.4, 0, 1.7), (.4, 0, 0)], .02, 6, 'rust', round_=.04), tube([(-.4, 0, .85), (.4, 0, .85)], .016, 6, 'rust')], 'frame')
T1, T2 = trestle(1.5, 1.05), trestle(1.3, 1.05); move(T1, (-.85, .62, 0)); move(T2, (.85, .6, 0)); lean(frame, .9, .36, 13, roll=2); lean(moon, -1.28, .18, 17, 3); lean(park, 1.36, .2, 16, -4); lean(full, -.32, .14, 21, -3, 0); lean(high, .1, .34, 14, 0, -14); lean(arr, .3, .56, 4, -2, 1.5, 1.075); lean(arr2, 1.12, .04, 27, -4)
TB = tubes(); move(TB, (.98, .3, 0)); lean(pp, .5, .12, 14, 5, -3); move(bar, (.95, 1.02, 0), 3); co = one(V.cone(seed=2)); move(co, (-1.68, .2, 0)); co2 = one(V.cone(seed=5)); lean(co2, 1.7, .5, 0)
edge(6, tag([moon, full, arr, arr2, park, high, bar, pp, frame, T1, T2, TB, co, co2], role='piece', lm=1.6))

# ---------- stair and lift hut with its lamp, the warm corner of the deck
HX, HW, HD, HH = 6.6, 4.4, 4.2, 3.15
def hut():
    W = 'plaster:#9aa6a2'; o = []
    for w, x, y, a in ((HW, 0, 0, 0), (HD, -HW / 2, HD / 2, -90), (HD, HW / 2, HD / 2, 90)):
        q = plane(w, HH, (0, 0, 0), W, nx=8, ny=8); shade(q, lambda p: (.55 + .45 * np.clip(p[:, 2] / .7, 0, 1)) * (1 - .3 * np.clip((p[:, 2] - 2.4) / .75, 0, 1))); low = plane(w, 1.18, (0, -.004, 0), 'plaster:#4f7a72', nx=6, ny=4); shade(low, lambda p: .5 + .5 * np.clip(p[:, 2] / .6, 0, 1)); o += move([q, low, *[decal('runs', w / 2, 1.1, (q, -.004, HH - 1.12), seed=2 + i, a=.42) for i, q in enumerate((-w / 4, w / 4))], decal('moss', w * .4, .4, (-.6, -.008, 0), seed=1, a=.7)], (x, y, 0), a)
    o += [box(HW + .5, HD + .5, .16, (0, HD / 2, HH), 'concrete:#8f9499', .02), box(HW + .1, .1, .34, (0, .0, HH + .16), CAST, .01)] + [box(.1, HD, .34, (x, HD / 2, HH + .16), CAST, .01) for x in (-HW / 2, HW / 2)]
    o += move(P.door_metal('#5d6d70', 3, False, 1.0, 2.1), (-1.05, 0, .06)); o.append(box(1.5, .5, .06, (-1.05, -.25, 0), 'concrete:#a0a4a8', .012)); o += move(P.eaves_sheet(1.6, .7, '#6f8f8a', 'zinc', .16, 2), (-1.05, -.02, 2.5)); o += move(P.window_grille(1.0, .8, 1, '#4d5f5c', 3, 2, 'warm'), (.55, 0, 1.35)); o += move(P.junction_box(.42, .55, .16, '#8d968f', 2), (1.45, 0, .95)); o += move(P.meter_box(2, 3), (1.45, 0, 1.75)); o += move(P.downpipe(HH, seed=3), (HW / 2 - .15, 0, 0)); o += P.pipe_run([(-1.95, -.04, .1), (-1.95, -.04, 2.75), (.3, -.04, 2.75), (.3, -.04, 3.0)], .018)
    o += move(V.extinguisher(True, 2), (-.18, 0, .55)); o.append(place(plane(.5, .66, m=printed(rough=.7), art=art('notice', .42, .56, 420)), (-1.05, -.112, 1.1), 0)); o += [decal('rust_streak', .3, .9, (1.3, -.005, .1), seed=4), decal('wall_crack', .9, .9, (-1.8, -.006, 1.7), seed=3)]; return o
move(hut(), (HX, YN, 0)); lit(V.cage_lamp(WARM, 12), (HX - 1.75, YN, 2.32), 0, WARM, 15, .06); lit(V.exit_lamp(glow=2.2, w=.5), (HX - 1.05, YN - .75, 2.63), 0, '#3fe08a', .9, .06); light('area', (HX + .55, YN - .22, 1.75), WARM, 3.5, .8, (HX + .55, YN - 2, 1.0))
T = P.water_tower(2, .62); move(T, (HX + 1.1, YN + 1.3, HH + .16)); move(P.antenna(2.2, 1), (HX - 1.5, YN + 1.0, HH + .16), 20); move(P.satellite_dish(seed=2), (HX - .5, YN + .5, HH + .16), 30)
lit(V.floodlight(LAMP, 5, 38, .36), (HX + 1.6, YN - .05, HH + .36), -20, LAMP, 13, .1)

# ---------- lamp posts, tanks, things along the parapets
for x, y, a in ((-7.1, 6.05, 34), (-9.25, -1.6, 90), (9.85, .2, -90)): lit(V.street_lamp(3.45, .75, LAMP, 14, '頂樓 %02d' % (abs(x) * 3)), (x, y, 0), a, LAMP, 85, .14); shaft((x + sin(rad(a)) * .97, y - cos(rad(a)) * .97, 3.5), 1.9, 3.5, LAMP, .15)
for x, y, a in ((-8.75, 4.9, 60), (-8.75, 3.25, 95)): move(dup(T), (x - HX - 1.1, y - YN - 1.3, -HH - .16), 0)
tube([(-8.0, 5.6, .12), (-8.0, 2.4, .12), (-9.4, 2.4, .12)], .035, 8, 'zinc', round_=.1); tube([(-7.85, 6.2, .1), (-7.85, 2.2, .1), (-9.4, 2.2, .1)], .025, 8, 'plastic:#8a8f92', round_=.1); [box(.3, .12, .08, (-7.92, y, 0), 'concrete', .01) for y in (5.4, 4.2, 3.0)]
move(P.clothesline(2.4, 1.85, 4, True, 6), (8.55, 2.7, 0), -80); move(P.satellite_dish(seed=5), (-9.0, 1.6, 0), 70); move(P.barrel(lid=True), (9.6, 4.7, 0)); move(P.barrel('#2f6f5a', False), (9.55, 5.4, 0), 40); move(P.stool_stack(4, '#8f3a34'), (8.9, 5.6, 0), 10); move(P.ac_unit(seed=2, bracket=False), (-9.2, .1, 0), 90); move(P.ac_unit(seed=5, bracket=False), (-9.2, -.95, 0), 90)

# ---------- roofs across the street, true size
def shack(w, d, h, color, seed=0, glow=0):
    """tin hut on a roof: walls and a sloping roof of ribbed sheet, a window"""
    g = np.random.default_rng(seed); M = f'painted:{color}'; o = [sheet(w, h, (0, 0, 0), M, .22, .016, 'trap'), sheet(d, h + .25, (-w / 2, d / 2, 0), M, .22, .016, 'trap', -90), sheet(d, h + .25, (w / 2, d / 2, 0), M, .22, .016, 'trap', 90)]; q = sheet(w + .5, d + .7, m='zinc:#8d979c', pitch=.25, amp=.02, kind='trap'); o += [place(q, (0, -.4, h + .02), (-84, 0, 0)), box(w + .5, .05, .12, (0, -.42, h - .06), 'zinc:#7a8488', .01)]
    for x in np.linspace(-w * .3, w * .3, max(1, int(w / 2.4))): o += move(P.window_grille(1.1, .9, glow if g.random() < .6 else 0, '#5a6a68', int(g.integers(4)), int(g.integers(9)), ('warm', 'warm', 'cold', 'tv')[g.integers(4)]), (x, -.02, h * .38))
    return o
def near(x, y, w, d, top, wall='mosaic:#9aa0a0', a=None, front=0, seed=0):
    """building across the street: walls, roof with parapet; front: rows of windows below the roof edge"""
    g = np.random.default_rng(seed + 40); o = [box(w, d, top + 7, (0, d / 2, -7), wall, .02), *[box(*q, 'concrete:#7c838a', .02) for q in ((w + .1, .18, .75, (0, .05, top)), (.18, d, .75, (-w / 2 + .09, d / 2, top)), (.18, d, .75, (w / 2 - .09, d / 2, top)))]]
    for j in range(front):
        for i, u in enumerate(np.arange(-w / 2 + 1.5, w / 2 - .8, 2.3)):
            z = top - 2.35 - 3.1 * j
            if z < -1.5: continue
            o += move(P.window_grille(1.4, 1.25, float(g.random() < .42), '#4a5a58', int(g.integers(4)), int(g.integers(12)), ('warm', 'warm', 'cold', 'tv')[g.integers(4)]), (u, 0, z)); q = g.random()
            if q < .4: o += move(P.ac_unit(seed=int(g.integers(4))), (u + 1.05, 0, z - .1))
            elif q < .6 and z > 0: o += move(P.window_cage(1.6, 1.4, .45, '#8a9290', int(g.integers(5))), (u, -.02, z - .1))
            elif q < .8: o.append(box(1.7, .5, .05, (u, -.25, z + 1.4), 'zinc:#7f8a8a', .005))
        o.append(box(w + .04, .12, .1, (0, -.03, top - 2.9 - 3.1 * j), 'concrete:#8d9296', .01))
    if front: o += [*move(P.downpipe(4.5, .05, '#7d8684', False, seed), (w / 2 - .4, 0, top - 4.5)), *[decal('runs', w / 3, 1.6, (x, -.003, top - 1.62), seed=1 + i, a=.6, ppm=70) for i, x in enumerate((-w / 3, 0, w / 3))]]
    o = tag(o, lm=.8); return move(o, (x, y, 0), facing(x, y) if a is None else a)
near(1.5, 17, 13, 8, .3, 'mosaic:#6f767a', 0, seed=1); move(shack(5.6, 3.2, 2.0, '#5f7f7a', 3, 0), (-1.2, 19, .3)); move(dup(T), (5.0 - HX - 1.1, 19.5 - YN - 1.3, -HH + .14)); move(P.antenna(2.6, 3), (3.4, 18.5, .3)); move(P.antenna(2.2, 6), (6.4, 20, .3), 50)
near(13.5, 17, 9, 9, 1.4, 'mosaic:#9d9a90', -30, 1, 2); move(shack(5, 3, 2.3, '#8a5a48', 5, 1), (12.8, 18.4, 1.4), -30); move(dup(T), (17.2 - HX - 1.1, 19.4 - YN - 1.3, -HH + 1.24))
near(19, 5.5, 13, 8, 4.4, 'mosaic:#a3a19a', -84, 2, 3); near(19.5, -8, 11, 8, 2.6, 'plaster:#8f9a94', -100, 2, 4); move(dup(T), (21 - HX - 1.1, 7 - YN - 1.3, 4.4 - HH - .16)); move(dup(T), (21 - HX - 1.1, 3 - YN - 1.3, 4.4 - HH - .16))
near(-10, 19.5, 13, 8, -.6, 'mosaic:#8d9499', 25, seed=5)
near(-18, 4, 12, 8, .6, 'mosaic:#96958e', 82, 1, 6); move(shack(6.4, 3.4, 2.2, '#4f6f86', 8, 1), (-19.4, 5.6, .6), 82); move(shack(3.2, 3, 2.5, '#7d7a6a', 9, 1), (-19.8, .2, .6), 80); move(dup(T), (-19.4 - HX - 1.1, 9 - YN - 1.3, -HH + .44)); near(-19, -10, 12, 8, 3.2, 'mosaic:#98968e', 108, 2, 7)
near(-18, 14, 7, 8, 2.8, 'plaster:#7f8d8a', 55, 2, 9); near(1, -20, 22, 8, 1.5, 'mosaic:#8a9094', 180, 1, 10)

inn = sign('好睏旅社', .74, 2.55, vert=True, glow=1.15, depth=.2, frame='painted:#4a514e', bg='#8d1f2c', fg='#ffe6c0', border='#ffcf8a', lamp=.7, both=True, ppm=150); move(inn, (14.75, 5.0, 1.68), -62); [tube([(14.7, 5.1, z), (15.5, 5.2, z)], .03, 5, 'painted:#4a514e') for z in (2.0, 3.9)]; light('point', (14.5, 6.0, 2.6), '#ff5a48', 2.6, .5); light('point', (14.3, 4.0, 2.6), '#ff5a48', 2.6, .5)
for a, b, sg in (((4.5, 7, 3.45), (-3.8, 17.6, 2.7), .35), ((4.5, 7.3, 3.4), (-3.9, 18.2, 2.6), .5), ((-7.1, 6.05, 3.3), (-15.2, 11.5, 3.3), .3), ((8.9, 7.4, 3.5), (15.6, 9.5, 4.2), .4), ((-9.25, -1.6, 3.3), (-15.5, 3, 2.9), .3)): cable(a, b, sg, .011, 16, 'rubber:#3a3d40')

# ---------- billboard on the roof across the street, lit from below
BW, BH, BZ = 7.6, 3.3, 1.55; ST = 'painted:#6b757c'; bb = [box(BW + .16, .16, BH + .16, (0, .09, BZ - .08), ST, .01), tag(plane(BW, BH, (0, 0, BZ), printed(rough=.45), art=art('billboard', BW, BH, 135), nx=4, ny=2), lm=2.5)]
for x in np.linspace(-BW / 2 + .4, BW / 2 - .4, 5): bb += [tube([(x, .3, -.6), (x, .3, BZ + BH)], .06, 6, ST), tube([(x, 2.2, -.6), (x, .3, BZ + BH * .8)], .045, 6, ST), tube([(x, 1.35, .75), (x, .3, .75)], .035, 5, ST)]
for a, b in zip(np.linspace(-BW / 2 + .4, BW / 2 - .4, 5), np.linspace(-BW / 2 + .4, BW / 2 - .4, 5)[1:]): bb += [tube([(a, .3, -.5), (b, .3, BZ - .1)], .03, 5, ST), tube([(b, .3, -.5), (a, .3, BZ - .1)], .03, 5, ST)]
bb += [box(BW + .3, .55, .05, (0, -.55, BZ - .5), 'zinc:#8a949a', .005), tube([(-BW / 2, -.8, BZ + .15), (BW / 2, -.8, BZ + .15)], .02, 5, ST)] + [tube([(x, -.8, BZ - .5), (x, -.8, BZ + .15)], .016, 5, ST) for x in np.linspace(-BW / 2, BW / 2, 7)] + [tube([(x, .1, BZ - .1), (x, -.8, BZ - .48)], .02, 5, ST) for x in np.linspace(-BW / 2 + .4, BW / 2 - .4, 5)]
A = (-8.7, 18.9); TH = 40; M = Matrix.Translation((*A, 0)) @ Matrix.Rotation(rad(TH), 4, 'Z')
for x in (-2.7, -.9, .9, 2.7): bb += [box(.34, .2, .14, (x, -.95, BZ - .28), 'dark', .01), place(plane(.3, .16, m='glow:#fff0cf:9'), (x, -.93, BZ - .135), (-90, 0, 0))]; light('spot', tuple(M @ Vector((x, -1.05, BZ - .05))), '#ffeccb', 9.5, .1, tuple(M @ Vector((x, .3, BZ + 1.9))), 135, .8)
move(bb, (*A, 0), TH)

# ---------- the city: blocks at 1:3, towers at 1:6, pictures on boxes
CITY = mat('city', art=True, glow=1.15); SKY = mat('sky', art=True, glow=1.35, fog=False); DARK = 'matte:#39424e'
def cube_pic(az, dist, w, h, d, z0, front, side, turn=0, top=True):
    x, y = dist * sin(rad(az)), dist * cos(rad(az)); o = [plane(w, h, (0, 0, z0), CITY, art=front), place(plane(d, h, m=CITY, art=side), (-w / 2, d / 2, z0), -90), place(plane(d, h, m=CITY, art=side), (w / 2, d / 2, z0), 90)]
    if top: o += [box(w, d, .1, (0, d / 2, z0 + h - .02), DARK, 0), box(w * .3, d * .4, h * .06 + .3, (w * r.uniform(-.25, .25), d * .5, z0 + h), DARK, 0)]
    return move(o, (x, y, 0), facing(x, y) + turn), z0 + h
B = [art('panes', w, h, 34, nx=nx, ny=ny, seed=s, wall=c, lit=l, warm=wm, kind=k) for w, h, nx, ny, s, c, l, wm, k in ((10, 11, 11, 9, 1, '#39414a', .3, .75, 'flat'), (9, 9, 9, 7, 2, '#453f3b', .34, .8, 'flat'), (12, 8, 13, 7, 3, '#333c46', .26, .6, 'flat'), (8, 12, 8, 10, 4, '#2e3947', .3, .15, 'office'), (7, 11, 7, 9, 5, '#47443f', .36, .8, 'flat'))]
F = [art('panes', w, h, 30, nx=nx, ny=ny, seed=s, wall=c, lit=l, warm=wm, kind=k, fill_=(.6, .55), foot=.8) for w, h, nx, ny, s, c, l, wm, k in ((5, 15, 14, 42, 11, '#27313f', .24, .8, 'tower'), (6, 13, 18, 34, 12, '#2a333f', .2, .3, 'office'), (4, 17, 10, 46, 13, '#2c3440', .3, .75, 'tower'), (7, 10, 20, 26, 14, '#2b323c', .28, .7, 'tower'), (5, 12, 13, 32, 15, '#232d3b', .16, .4, 'tower'))]
dim = art('panes', 10, 9, 34, nx=11, ny=7, seed=9, wall='#2b333d', lit=.12, warm=.8, kind='flat') # behind the fighters
for i, (az, dist, w, top, p, sd, tn) in enumerate(((-118, 38, 10, 5, 1, 0, 8), (-99, 41, 11, 5.6, 0, 2, -14), (-82, 38, 9, 3.6, 4, 1, 10), (-70, 43, 11, 5.0, 2, 4, -6), (-57, 40, 7, 6.6, 3, 1, 18), (-44, 44, 9, 3.8, 0, 4, 6), (-32, 40, 7, 5.6, 4, 0, -12), (-21, 45, 9, 4.2, 1, 0, 10), (21, 43, 8, 5.2, 4, 2, -14), (33, 40, 9, 4.0, 0, 1, 8), (46, 42, 7, 7.2, 3, 4, -10), (58, 40, 10, 4.2, 2, 0, 12), (71, 43, 8, 6.4, 1, 4, -8), (84, 40, 10, 5.2, 0, 2, 9), (102, 40, 12, 6.0, 2, 1, -6), (122, 38, 9, 5.5, 4, 0, 5), (150, 40, 12, 5, 0, 1, 0), (178, 42, 12, 4, 2, 0, 0), (-150, 40, 12, 5.5, 1, 4, 0))):
    hh = S['arts'][B[p]]['h'] / 34; cube_pic(az, dist, w, hh, 6, top - hh, B[p], B[sd], tn)
for az, dist, w, top, tn in ((-9.5, 40, 11, 3.4, -8), (2, 46, 12, 4.6, 4), (12, 40, 10, 3.0, 10)): cube_pic(az, dist, w, 9, 6, top - 9, dim, dim, tn)
towers = ((-112, 62, 6, 9, 1), (-101, 58, 5, 13, 0), (-90, 64, 5, 10, 4), (-77, 60, 4, 15.5, 2), (-71, 66, 7, 9, 3), (-61, 60, 6, 12, 1), (-49, 64, 5, 14.5, 0), (-45, 58, 4, 9.5, 4), (-36, 64, 7, 10, 3), (-26, 60, 5, 12.5, 4), (-15, 66, 6, 9.6, 1), (-6, 62, 5, 7.8, 3), (3, 67, 4, 11.8, 2), (9, 62, 6, 7.4, 1), (17, 65, 5, 11.2, 0), (25, 60, 6, 9.4, 3), (36, 63, 5, 15.8, 0), (41, 58, 6, 10, 1), (52, 64, 4, 12, 2), (63, 60, 7, 9.4, 3), (68, 65, 5, 14, 4), (79, 60, 6, 11, 1), (91, 64, 5, 13, 0), (104, 60, 6, 9, 3), (135, 62, 6, 11, 1), (165, 62, 7, 10, 3), (-165, 62, 5, 13, 0), (-135, 62, 6, 9, 4))
for i, (az, dist, w, top, p) in enumerate(towers):
    hh = S['arts'][F[p]]['h'] / 30; cube_pic(az, dist, w, hh, w * .8, top - hh, F[p], F[(p + 2) % 5], r.uniform(-25, 25)); x, y = (dist + 2) * sin(rad(az)), (dist + 2) * cos(rad(az))
    if top > 11: tube([(x, y, top), (x, y, top + 1.6)], .05, 4, DARK); lathe([(0, -.11), (.11, 0), (0, .11)], 8, (x, y, top + 1.65), f'glow:{RED}:9')
for i, az in enumerate(np.arange(-180, 180, 8)): # low roofs behind everything, close the gaps between the blocks
    q = plane(9.8, 10, m=CITY, art=F[3 if i % 3 else 1]); place(q, (68.5 * sin(rad(az)), 68.5 * cos(rad(az)), -8.6 + r.uniform(-.6, 1.7)), facing(sin(rad(az)), cos(rad(az))))
def crane(az, dist, h, jib, turn):
    """tower crane of the building site, lamps at its ends"""
    o = []; q = .22
    for x in (-q, q): o += [tube([(x, y, -2), (x, y, h)], .04, 4, DARK) for y in (-q, q)]
    o.append(tube([(q * (-1) ** i, -q, -2 + i * .5) for i in range(int((h + 2) * 2))], .025, 4, DARK)); o.append(box(.7, .7, .6, (0, 0, h), DARK, 0)); A_ = (0, 0, h + 2.1)
    for z, y in ((.55, -.15), (.55, .15), (.95, 0)): o.append(tube([(-jib * .3, y, h + z), (jib, y, h + z)], .035, 4, DARK))
    o += [tube([(-jib * .3 + i * .5, 0, h + (.55 if i % 2 else .95)) for i in range(int(jib * 2.6))], .025, 4, DARK), tube([(0, 0, h + .5), A_], .06, 4, DARK), tube([A_, (jib * .62, 0, h + .95)], .02, 3, DARK), tube([A_, (-jib * .28, 0, h + .6)], .02, 3, DARK), box(1.1, .5, .6, (-jib * .25, 0, h - .05), DARK, 0), tube([(jib * .7, 0, h + .5), (jib * .7, 0, h - 2.4)], .015, 3, DARK)] + [lathe([(0, -.1), (.1, 0), (0, .1)], 8, p, f'glow:{RED}:9') for p in ((jib, 0, h + .7), (0, 0, h + 2.2), (-jib * .3, 0, h + .7))]
    return move(o, (dist * sin(rad(az)), dist * cos(rad(az)), 0), turn)
crane(12.5, 56, 7.2, 11, 172); crane(-64, 58, 8.6, 10, 40)
def dome():
    q = [(70, -9), (70, 0), (69, 8), (66, 17), (60, 28), (49, 41), (33, 52), (15, 59), (.01, 61)]; n = 48; e = [math.atan2(z, rr) / (math.pi / 2) for rr, z in q]; vv = [.14 + .86 * max(0, x) ** .62 if z >= 0 else .03 for x, (rr, z) in zip(e, q)]; v = [(rr * sin(2 * math.pi * i / n), rr * cos(2 * math.pi * i / n), z) for rr, z in q for i in range(n)]; f, uv = [], []
    for j in range(len(q) - 1):
        for i in range(n): k = (i + 1) % n; f.append((j * n + i, j * n + k, (j + 1) * n + k, (j + 1) * n + i)); uv += [(i / n, vv[j]), ((i + 1) / n, vv[j]), ((i + 1) / n, vv[j + 1]), (i / n, vv[j + 1])]
    o = mesh('sky', v, f, uv, SKY, True); o.data['art'] = art('sky', 60, 15, 44); return o
dome()

# ---------- light of the streets below, red beacon near by
for x, y, I in ((-2, 11.5, 70), (9, 13, 70), (-13.5, 11, 60), (-13.8, 1, 65), (-14, -8, 50), (14.5, 3, 65), (15, -7, 55), (0, -14, 50)): light('point', (x, y, -3.2), STREET, I, .5)
floor('concrete', 3, '#9aa2ac', 'deck', 20, 102, rough=.9)
finish()
