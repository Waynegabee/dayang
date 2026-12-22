"""Arena `fish`: auction hall of a fishing harbour in northern Taiwan, two in the morning. West side open to the quay (boats with squid lamps), north the cold room and the depth of the hall, east tanks, offices and the loading bays."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import props_street as P, props_vehicle as V; V.kit_cache = lambda: {k: v for k, v in S['cache'].items() if not isinstance(v, list)} # props_street keeps lists in the same cache
begin('fish', fog='#0c1c21', fd=.02, amb=('#1d3036', .28), hemi=['#8fb6b4', '#141d1e', .5], key=['#e8f4ee', 92, [1.0, 6.4, 1.7]], fills=[['#58d6c4', 48, [-9.6, 4.4, -1.2]], ['#ff9a48', 38, [7.8, 3.6, -5.0]]], rim=['#a8f0e2', 1.0], wet=.66, env=.32)
R = np.random.default_rng(7); EX, EY, BAY, W = 7.6, 4.2, 4.6, 9.4 # column lines x = +-7.6, y = 4.2 + n * 4.6; east wall x = 9.4
COLD, SODIUM, SQUID, GREEN, TEAL = '#d3e8ff', '#ff9d3f', '#e4f2ff', '#7dffb4', '#7feede'; PALETTE['steel']['metal'] = .4
at = lambda i, x, y, z=0: tuple(Matrix.Translation((*S['segs'][i]['at'][:2], 0)) @ Matrix.Rotation(rad(S['segs'][i]['at'][2]), 4, 'Z') @ Vector((x, y, z))) # place in the axes of a ring edge
foot = lambda o, h=.5, k=.6: shade(o, lambda p: k + (1 - k) * np.clip(p[:, 2] / h, 0, 1)) # splashed foot
def far(objs, k=.4): return tag(objs, cast=0, lm=k)

# ---------- hall: columns, trusses, roof, walls
def column(no, h=4.6):
    """square column on a tiled plinth, with yellow-black bands and a number"""
    L = [foot(box(.66, .66, .9, m='whitetile:#cfd8d2', bevel=.015)), box(.7, .7, .05, (0, 0, .9), 'concrete:#a9ada8', .012), box(.46, .46, h - .95, (0, 0, .95), 'castwall:#aab2b2', .025, 2)]; f = lambda a, r=.2325: (math.sin(rad(a)) * r, -math.cos(rad(a)) * r)
    return L + [plane(.42, .7, (*f(a), 1.15), printed(), a, art=art('stripes', .42, .7, 130)) for a in (0, 90, 180, 270)] + [move(P.stencil(no, .4, .3, (0, 0, 2.05), fg='#1f4f6a', a=.95, seed=3), (*f(a), 0), a) for a in (0, 90, -90)]
def truss(w=8.4, z0=4.55, ze=4.95, zr=7.2, n=5):
    G, Q = 'painted:#6f8f8a', 'rust:#c9b8a8'; top = lambda x: zr - (zr - ze) * x / w; L = [P.bar((-w, 0, z0), (w, 0, z0), .12, .1, G), P.bar((0, 0, z0), (0, 0, zr), .08, .08, G)] + [P.bar((s * w, 0, ze), (0, 0, zr), .12, .1, G) for s in (-1, 1)]
    for s in (-1, 1):
        for i in range(n): a, b = w * i / n, w * (i + 1) / n; L += [P.bar((s * b, 0, z0), (s * b, 0, top(b)), .07, .06, G), P.bar((s * a, 0, top(a)), (s * b, 0, z0), .06, .05, Q if (i + (s > 0)) % 3 == 0 else G), box(.26, .13, .2, (s * b, 0, z0 - .06), Q if i % 2 else G, 0)]
    return far(join(L, 'truss'))
def roof(s, w=8.9, zr=7.36, ze=4.98):
    """one side: corrugated sheets seen from below, some milky ones with a little night light in them, purlins"""
    u = Vector((-s * w, 0, zr - ze)); L = u.length; u.normalize(); n = Vector((-s * (zr - ze), 0, -w)).normalized(); X = Matrix.Identity(4)
    for c, v in enumerate(((-n).cross(u), -n, u)): X.col[c][:3] = v
    def lay(o, y, up=0, off=0): X.translation = Vector((s * w, y, ze)) + u * up + n * off; o.matrix_world = X; return o
    far(lay(sheet(34, L, m='zinc:#7d908e', pitch=.34, amp=.035, kind='trap'), 9), .16); far([lay(plane(1.1, L * .5, m='glow:#5f8f98:0.07'), y, L * .25, .06) for y in (1.8, 10.8, 15.6)]); far([P.bar((s * w * q, -8, zr - (zr - ze) * q - .1), (s * w * q, 26, zr - (zr - ze) * q - .1), .07, .1, 'painted:#5f7a76') for q in (.18, .42, .66, .9)], .2)
def wall(w, h, at_, rot, m): return far(box(w, .2, h, at_, m, bevel=.01, rot=rot))
T0 = truss(); move(T0, (0, EY, 0)); [dup(T0, (0, BAY * k, 0)) for k in (-2, 1, 2, 3, 4)]; [roof(s) for s in (-1, 1)]
for k in range(-2, 5): [move(column(f'{n}{k + 3}'), (s * EX, EY + BAY * k, 0)) for s, n in ((-1, '西'), (1, '東'))]
for x, y, n in ((-3.4, 13.4, '中1'), (3.4, 13.4, '中2'), (-3.4, 18, '中3'), (3.4, 18, '中4')): move(column(n), (x, y, 0))
plane(17.8, 14, (0, 20, .004), 'concrete:#8f9a98', lie=True, nx=6, ny=5) # floor beyond the kit's ground
wall(18, 7.4, (0, 25, 0), 0, 'castwall:#98a2a4'); wall(18, 7.2, (0, -8.6, 0), 180, 'castwall:#98a2a4')
H0 = 2.7; BAYS = [(5.0, 8.6), (10.2, 13.8), (15.4, 19)]; c = [-8.6, *np.ravel(BAYS), 25]
for a, b in zip(c[::2], c[1::2]): move([box(b - a, .24, H0, (0, .12, 0), 'castwall:#a5adaf', .015)], (W, (a + b) / 2, 0), -90)
far(move([box(33.6, .24, 2.6, (0, .12, H0), 'mosaic:#aeb6b8', .015), box(33.6, .1, .14, (0, -.03, H0), 'painted:#3f6f73', .01), box(33.6, .16, .06, (0, -.05, 3.98), 'concrete:#a9ada8', .01)], (W, 8.2, 0), -90), .5)
for i, y in enumerate(np.arange(-5, 21, 1.72)): # office windows on the upper floor
    tone, k = [('', 0), ('cold', 1.5), ('', 0), ('warm', 1.3), ('cold', 1.2), ('', 0), ('', 0), ('warm', 1.1)][1 if i == 11 else (i * 5 + 1) % 8]; a = dict(m=printed(1.7), art=art('lit_room', 1.36, .82, 150, seed=i % 4, tone=tone)) if tone else dict(m='smoked:#0e1a1f')
    g = plane(1.36, .82, (0, -.012, .05), **a); tone and tint(g, '#ffffff', k / 1.7); move([box(1.46, .06, .92, (0, .02, 0), 'painted:#7f9490', .008), g] + [box(.035, .05, .84, (x, -.02, .04), 'painted:#b9c4be', .004) for x in (-.68, -.23, .23, .68)], (W, y, 3.02), -90)
def bay(y, k):
    """loading bay: steel jambs with bands, bumpers, rolled-up door, number"""
    L = [box(.16, .1, H0, (s * 1.8, -.06, 0), 'painted:#8f9a98', .01) for s in (-1, 1)] + [plane(.17, 1.5, (s * 1.8, -.112, .1), printed(), art=art('stripes', .17, 1.5, 130, n=9)) for s in (-1, 1)] + [box(3.6, .3, .34, (0, .16, H0 - .34), 'zinc:#8fa09c', .02)]
    return move(L + sign(f'{k}號裝卸口', 1.6, .3, (0, -.09, H0 + .01), depth=.05, bg='#1f5a6a', fg='#e9ecdf'), (W, y, 0), -90)
for k, (a, b) in enumerate(BAYS): bay((a + b) / 2, k + 1)
move([place(cyl(.37, .07, 28, m='painted:#2f4a4c'), (0, 0, 0), (90, 0, 0)), P.round_pic('clock', .335, (0, -.072, 0), m=printed(1.0), n=28)], (W - .02, 9.33, 3.46), -90)

far(move([sheet(5.6, 3.5, (0, -.06, .05), 'painted:#5f7f80', kind='trap', pitch=.28, amp=.022), box(5.9, .12, .2, (0, -.08, 3.55), 'painted:#4f6f74', .01), box(5.7, .1, .12, (0, -.07, 0), 'painted:#4f6f74', .01), box(.09, .1, 3.5, (-2.82, -.07, .05), 'painted:#4f6f74', .01), box(.09, .1, 3.5, (2.82, -.07, .05), 'painted:#4f6f74', .01), box(.07, .09, 3.5, (0, -.08, .05), 'painted:#4f6f74', .01)] + [P.stencil('非工作人員請勿進入', 3.6, .42, (0, -.12, 2.1), fg='#d9d3bd', a=.75, wear=.35), P.pic('blackboard', 1.5, 1.1, (4.6, -.05, 1.1), m=printed(), title='今日潮汐', lines=(('滿潮', '03:12'), ('乾潮', '09:26'), ('風力', '5 級'))), box(1.6, .04, 1.2, (4.6, -.02, 1.05), 'wood:#a8967f', .008)] + move(V.exit_lamp('安全門', 1.7, .5)[0], (0, -.1, 3.0)), (0, -8.5, 0), 180), .5) # south end: closed gate, notice board, escape lamp

# ---------- 1 N wall: the cold room
def coldroom():
    C, K = 'painted:#8a949a', 'steel:#a3abb1'; h = 3.0; X = -1.13; D = .36; L = [box(b - a - .008, .1, h, ((a + b) / 2, .13, 0), C, .008) for a, b in ((-1.6, -1.52), (-.74, -.5), (1.22, 1.6))] + [box(.77, .1, h - 2.16, (X, .13, 2.16), C, .008), box(1.71, .1, h - 2.3, (D, .13, 2.3), C, .008)]
    L += [box(.1, .94, h, (s * 1.55, .66 + .95 * i, 0), C, .01) for s in (-1, 1) for i in range(3)] + [box(3.24, 3.0, .1, (0, 1.6, h), C, .02), box(3.3, .07, .16, (0, .07, h - .02), 'painted:#4f6f74', .01)]
    # doorway with a strip curtain, cold blue dark behind it
    L += [box(.06, .16, 2.16, (X + s * .4, .1, 0), K, .008) for s in (-1, 1)] + [box(.86, .16, .07, (X, .1, 2.12), K, .008), plane(.8, 2.14, (X, .62, 0), 'glow:#3f6f80:0.55')] + [plane(.5, 2.14, (X + s * .38, .38, 0), 'painted:#6f8488', -s * 90) for s in (-1, 1)]; K_ = art('strips', .8, 2.1, 260); t = np.linspace(-.5, .5, 5)
    for i in range(6): # every strip hangs a little differently; one is caught behind its neighbour
        x = X + (i - 2.5) * .128; b = (0, .012, -.01, .02, -.05, .008)[i]; o = mesh('strip', [(x + u * .15 + b * (1 - z / 2.1) ** 2, .075 + .014 * (i % 2) - .02 * math.cos(u * 3), z) for z in (2.12, 1.4, .7, .03) for u in t], [[q * 5 + j + 5, q * 5 + j + 6, q * 5 + j + 1, q * 5 + j] for q in range(3) for j in range(4)], [((i + (c % 5) / 4) / 6, 1 - (c // 5) / 3) for q in range(3) for j in range(4) for c in (q * 5 + j + 5, q * 5 + j + 6, q * 5 + j + 1, q * 5 + j)], printed(), True); o.data['art'] = K_; L.append(o)
    # sliding door: a thick slab on a rail
    L += [box(1.66, .11, 2.22, (D, .035, .05), 'plastic:#7f898f', .03, 3), box(1.5, .012, .74, (D, -.026, .1), K, .004), box(1.6, .02, .05, (D, -.018, 2.2), K, .004)] + [box(.05, .016, 2.2, (D + s * .8, -.022, .06), 'rubber', .006) for s in (-1, 1)] + [box(.2, .05, .16, (D + s * .56, -.03, 2.22), K, .01) for s in (-1, 1)] + [place(cyl(.075, .04, 16, m='steel'), (D + s * .56, -.02, 2.42), (90, 0, 0)) for s in (-1, 1)]
    L += [box(3.0, .05, .09, (.1, .04, 2.38), K, .008), box(3.04, .16, .1, (.1, .03, 2.52), 'painted:#5f7a7c', .012), box(.07, .03, .46, (-.28, -.035, .94), K, .01), tube([(-.28, -.05, .98), (-.28, -.13, 1.0), (-.28, -.13, 1.34), (-.28, -.05, 1.36)], .019, 8, 'chrome', round_=.04), box(.12, .02, .1, (-.28, -.035, 1.44), 'plastic:#8f2f26', .01), box(.36, .012, 1.0, (1.41, .078, .02), K, .004), box(.22, .012, 1.0, (-.62, .078, .02), K, .004), box(3.2, .03, .1, (0, .07, 0), 'concrete:#7d8584', .01)]
    # instruments, signs
    J = move(P.junction_box(.24, .34, .11, '#8f9a98', 3), (1.42, .08, 1.36)); L += J + [box(.62, .06, .2, (D, .02, 2.66), 'plastic:#23282a', .01), P.pic('digits', .54, .15, (D, -.012, 2.685), m=printed(1.7), ppm=300, s='-25°C'), plane(.24, .3, (1.42, .076, 1.8), printed(), art=art('warn', .24, .3, 420, text='低溫危險', sub='關門前確認無人'))] + sign('一號冷凍庫', 1.2, .25, (-.86, .02, 2.67), depth=.05, bg='#aebcba', fg='#1f4a68', wear=.6)
    L += [decal('frost', 1.86, .34, (D, -.024, 2.0), side='top', seed=2), decal('frost', 1.72, .4, (D, -.031, .06), side='bottom', seed=4, a=.7), decal('frost', .2, 2.2, (1.2, .07, .1), side='left', seed=5, a=.8), decal('frost', .92, .34, (X, .06, 2.2), side='bottom', seed=7, a=.8), decal('rust_streak', .2, .7, (-.1, .015, 1.8), seed=4, a=.6), decal('rust_streak', .24, .8, (1.5, .075, 2.0), seed=9, a=.7), decal('water_stain', 1.5, .9, (.4, -.0215, 1.0), seed=5, a=.4), P.stencil('隨手關門', .86, .2, (.5, -.0205, 1.72), fg='#1f4a68', a=.5, wear=.45), decal('mist', 1.0, .7, (X, -.32, 0), lie=True, seed=3, a=.5), decal('mist', 1.9, .55, (D, -.3, 0), lie=True, seed=6, a=.3)]
    c, _ = V.cage_lamp(COLD, 7, '#7c868a'); L += move(c, (X, .02, 2.44))
    A = move(P.ac_unit('#8f9a96', 2, False, 1.0, .7, .36), (.8, .5, 3.12)); return L + A + dup(A, (-1.2, .15, 0))
edge(1, coldroom())

# ---------- 0 and 6: crates and styrofoam boxes that fly apart
CR = ['#1f5a86', '#23658a', '#8f2f26', '#2f7a78', '#b9beb8']
def crate(c, fish=None, s=0): return [join(P.crate(CR[c]) + (move(P.fish_tray(fish, s, .55, .35, 'plastic:' + CR[c]), (0, 0, .125)) if fish is not None else []), 'crate')]
def foam(s, fill=None): return [join(P.foam_box(open=bool(fill), fill=fill, seed=s), 'foam')]
def pile(i, x, y, what):
    """things on top of each other. what: numbers = styrofoam box with that seed, 'i' = open with ice, c01 = crates of colours 0 and 1 stuck together, f1..f3 = crate with ice and fish"""
    z = 0
    for q in what:
        if q[0] == 'c': o = [q_ for k, c in enumerate(q[1:]) for q_ in move(crate(int(c)), (R.uniform(-.012, .012), R.uniform(-.012, .012), .2 * k), R.normal())]; o, h = [join(o, 'crates')], .2 * (len(q) - 1)
        elif q[0] == 'f': o, h = crate(int(q[2]), int(q[1]), len(what)), .24
        else: o, h = foam(int(q[1:] or 1) if q[0] == 'i' else int(q), 'ice' if q[0] == 'i' else None), .302
        edge(i, o, x + R.uniform(-.02, .02), y + R.uniform(-.02, .02), z, R.normal() * 3.2, 'piece'); z += h
pile(0, -1.0, .27, ['c01', 'f10']); pile(0, -.38, .25, ['3', 'i2']); pile(0, .25, .28, ['c230', 'f20']); pile(0, -.98, .7, ['1', '4', '2']); pile(0, -.36, .72, ['c4', '5', '0', '3']); pile(0, .27, .7, ['2', '1', '5'])
edge(0, P.hand_truck('#8f3a2a'), .92, .5, role='piece'); [edge(0, foam(s), .92 + R.uniform(-.02, .02), .27, .03 + .302 * k, R.normal() * 2, 'piece') for k, s in enumerate((4, 0, 2))]
pile(6, 1.35, .27, ['2', '5', 'i1']); pile(6, .74, .26, ['c302', 'f32']); pile(6, .12, .27, ['0', 'f10']); pile(6, 1.33, .7, ['4', '1', '3', '0']); pile(6, .7, .7, ['c1', '2', '5']); pile(6, .1, .7, ['3', '4', '1'])
edge(6, P.scale_floor(True, '#3f7f8a', 1), -.62, .36, role='piece'); edge(6, foam(5, 'ice'), -.62, .3, .14, 4, 'piece')
for k, c in enumerate(('#2f7a5a', '#9a3a2c', '#2f7a5a')): edge(6, P.basket(c, .21, .13), -1.3, .3, .045 * k, 20 * k, 'piece')
edge(6, P.barrel('#1f5488', False), -1.32, .74, role='piece')
for i, w in ((0, 2.6), (6, 3.5)): edge(i, [box(w, .72, .26, (0, 1.99, 0), 'concrete:#7f8886', .015), box(w, .05, .05, (0, 1.63, .225), 'painted:#c9a23a', .008)]) # low ledge under the back row

# ---------- 2: auction stand with price board and desk
def stand():
    A, B = 'wood:#b9a78f', 'painted:#4f7a78'; L = []; w = 3.36
    for y0, y1, z in ((.82, 1.5, .3), (1.5, 2.28, .6)):
        n = 5; L += [box(w - .02 * (i % 2), (y1 - y0) / n - .008, .035, (.01 * (i % 2), y0 + (i + .5) * (y1 - y0) / n, z - .035), f'wood:{P.hexk("#c4b299", R.uniform(.7, 1))}', .005) for i in range(n)] + [box(w, .02, .1, (0, y0 + .025, z - .14), B, .004)] + [box(.05, .05, z - .035, (x, y0 + .05, 0), B, .004) for x in np.linspace(-w / 2 + .05, w / 2 - .05, 5)] + [box(w, .02, z - .1, (0, y1 - .02, 0), 'wood:#6f6456', 0)]
    return L
edge(2, stand())
def board():
    w, h = 3.2, 1.08; rows = [('白帶魚', '320', '元/公斤'), ('透　抽', '480', '元/公斤'), ('黑　鮪', '1150', '元/公斤'), ('馬頭魚', '650', '元/公斤')]; L = [box(w + .12, .14, h + .12, (0, .08, -.06), 'painted:#3a5558', .015), plane(w, h, (0, .004, 0), printed(1.7), art=art('led', w, h, 300, title='今日拍賣　第三場', rows=rows, dot=4))] + [box(.1, .1, 3.6, (s * w * .4, .2, -2.5), 'painted:#5f7f7c', .01) for s in (-1, 1)] + [box(w + .3, .4, .05, (0, .02, h + .07), 'zinc:#8fa09c', .01)]
    return L
move(board(), (3.62, 6.75, 2.52), -6)
def desk():
    """auctioneer's stand: platform with a rail, desk, megaphone, microphone, lamp"""
    B = 'painted:#5f7f7c'; L = [box(1.3, 1.1, .06, (0, 0, 1.2), 'wood:#a8967f', .008), box(1.26, .5, .85, (0, -.2, 1.26), 'plywood:#8fa39f', .015), box(1.36, .58, .04, (0, -.2, 2.11), 'wood:#b9a78f', .01)] + [box(.08, .08, 1.2, (x, y, 0), B, .008) for x in (-.58, .58) for y in (-.48, .48)] + [P.bar((-.58, -.48, .1), (.58, -.48, 1.1), .05, .03, B), P.bar((-.6, .5, 1.2), (-.6, .5, 2.2), .04, .04, B), P.bar((.6, .5, 1.2), (.6, .5, 2.2), .04, .04, B)]
    L += sign('拍賣主任', .9, .26, (0, -.46, 1.62), depth=.02, bg='#8f2f26', fg='#ecd9a0'); M = [lathe([(.02, -.16), (.035, -.15), (.035, 0), (.05, .02), (.07, .1), (.14, .2), (.15, .2), (.075, .09), (0, .06)], 18, (0, 0, 0), 'satin:#d5d9d6'), lathe([(.139, .199), (.151, .199), (.151, .207), (.139, .207), (.139, .199)], 18, (0, 0, 0), 'plastic:#b8402c'), box(.03, .03, .12, (0, -.09, -.12), 'dark', .006)]
    [setattr(o, 'matrix_world', Matrix.Translation((-.28, -.24, 2.3)) @ Matrix.Rotation(rad(90), 4, 'X') @ o.matrix_world) for o in M]; return L + M + [tube([(.2, -.2, 2.15), (.2, -.2, 2.4), (.16, -.3, 2.52)], .007, 5, 'dark', round_=.08), place(cyl(.02, .07, 10, m='dark'), (.16, -.29, 2.51), (70, 0, 0)), box(.26, .34, .05, (.4, -.2, 2.15), 'plywood:#c9b48a', .004, rot=12)]
move(desk(), (5.5, 6.4, 0), -22)

# ---------- 3 E crowd on pallets, 4 E tanks, 5 W crowd on the loading ramp
PA = [P.pallet(1.06, .74, s) for s in (1, 2)]; ph = size(PA[0])[1][2]
for x in (-1.07, 0, 1.07):
    for z in (0, 1): edge(3, dup(PA[z]), x + R.uniform(-.02, .02), 1.17, ph * z, R.normal()); edge(3, dup(PA[1 - z]), x + R.uniform(-.02, .02), 1.93, .3 + ph * z, R.normal())
[bpy.data.objects.remove(o) for o in P.everything(PA)]; edge(3, [box(3.2, .72, .3, (0, 1.93, 0), 'painted:#3f5f66', .01), box(3.18, .74, .3 - 2 * ph, (0, 1.17, 2 * ph), 'plywood:#a89a86', .004), box(3.18, .74, .3 - 2 * ph, (0, 1.93, .3 + 2 * ph), 'plywood:#9a8c78', .004)])
def ramp(): return [foot(box(3.5, y1 - y0, z, (0, (y0 + y1) / 2, 0), 'concrete:#98a3a1', .015), .3, .5) for y0, y1, z in ((.8, 1.52, .3), (1.52, 2.3, .6))] + [box(3.5, .06, .06, (0, y0 + .02, z - .055), 'painted:#c9a23a', .008) for y0, z in ((.8, .3), (1.52, .6))]
edge(5, ramp())
for k, x in enumerate((-1.27, 0, 1.27)): edge(4, tag(P.tank_unit(1.24, .66, k + 2, '#d5e2dc'), lm=1.3), x, .06)
def tankside():
    """behind and above the tanks: air pipe with valves, light box, second row of dark tubs"""
    L = P.pipe_run(((-1.9, .84, 0), (-1.9, .84, 1.62), (1.9, .84, 1.62), (1.9, .84, .2)), .028, 'plastic:#8fa8a4', .9, False)
    for x in (-1.5, -.25, 1.0): L += [tube([(x, .84, 1.62), (x, .7, 1.66), (x, .5, 1.5), (x, .46, 1.3)], .012, 6, 'plastic:#5f8f8a', round_=.08), place(cyl(.04, .014, 10, m='plastic:#8f2f26'), (x + .14, .84, 1.67)), cyl(.01, .05, 6, (x + .14, .84, 1.63), 'brass', 0)]
    return L + sign('活魚區', 1.7, .5, (.1, 1.0, 2.05), depth=.14, glow=1.0, bg='#d5ece4', fg='#0f5a66', lamp=.7, wear=.35) + [box(.06, .06, 2.1, (.1 + s * .7, 1.08, 0), 'painted:#5f7f7c', .006) for s in (-1, 1)]
edge(4, tankside())

# ---------- corners and depth of the hall
for k, (x, y, r) in enumerate(((5.35, 4.15, 28), (6.05, 4.75, 24), (6.6, 5.5, 30))): # tunas with their lot numbers
    G = move(P.pallet(1.5, .62, k + 4), (0, 0, 0)) + move(P.fish(0), (0, 0, ph + .02), 180, 1.62) + [plane(.2, .15, (.3, -.02, .52), printed(), art=art('ticket', .2, .15, 420, no=str(27 + k), kg=f'{143 + 21 * k} 公斤'))]; G[-1].matrix_world = Matrix.Translation((.25, -.06, ph + .2)) @ Matrix.Rotation(rad(-50), 4, 'X') @ Matrix.Translation((-.0, 0, 0)); move(G, (x, y, 0), r)
def load(seed, n=4):
    """pallet with styrofoam boxes, tied with film or not"""
    r = np.random.default_rng(seed); return P.pallet(1.2, 1.2, seed % 3) + [q for z in range(n) for x in (-.29, .29) for y in (-.4, 0, .4) if not (z == n - 1 and r.random() < .35) for q in move(P.foam_box(seed=int(r.integers(6))), (x + r.uniform(-.015, .015), y, ph + .302 * z), r.normal() * 2)]
def covered(seed, w=1.7, d=1.3, h=1.5, c='#35608f'):
    """stack under a blue sheet, tied with a rope"""
    r = np.random.default_rng(seed); n, k = 28, 9; a = np.arange(n) * 2 * np.pi / n; sq = lambda t: np.sign(t) * np.abs(t) ** .45; Q = []
    for z, s in ((0, 1.1), (.12, 1.06), (.4, 1.0), (.7, 1.0), (.95, .99), (1, .95), (1.03, .8), (1.02, .4), (1.03, .02)): g = 1 + .03 * np.sin(a * 9 + r.uniform(0, 6)) * (1.2 - z); Q.append(np.stack([sq(np.cos(a)) * w / 2 * s * g, sq(np.sin(a)) * d / 2 * s * g, np.maximum(0, z * h + .02 * np.sin(a * 5 + seed) * (z > .1))], 1))
    return [P.loft(Q, 'tarp:' + c, False, True, 60)] + [tube([Vector(p) * 1.012 + Vector((0, 0, .02)) for p in Q[2]], .009, 4, 'plastic:#c9b48a', True)]
for L, Q in ((load(1), (((-4.9, 18.2, 0), 4), ((9.0, 10.0, 0), 90), ((-5.6, 7.6, 0), 6))), (load(2, 3), (((6.3, 9.6, 0), 80), ((8.6, 3.2, 0), 10), ((-3.9, 8.7, 0), -8)))): [dup(L, *q) for q in Q[:-1]]; move(L, *Q[-1])
for q in (((-6.4, 9.6, 0), 12, 5), ((1.6, 10.2, 0), -6, 2), ((6.2, 15, 0), 10, 3)): move(covered(q[2]), q[0], q[1])
tb = [P.tub(1.2, 1.0, .74, .05, .1, .06, 'plastic:#3a6f8a'), P.tub(1.2, 1.0, .74, .05, .1, .06, 'plastic:#7f8f90')] # insulated fish tubs
for k, (x, y, z, t) in enumerate(((-8.1, 6.6, 0, 6), (-8.1, 6.6, .7, 2), (-8.15, 10.8, 0, -4), (-8.15, 10.8, .7, 3), (-8.0, -1.9, 0, 88), (8.5, -1.2, 0, 90), (8.5, -1.2, .7, 86), (8.45, -5.6, 0, 92))): dup(tb[k % 2], (x, y, z), t)
[bpy.data.objects.remove(o) for o in tb]
BA = {'誠信交易　公平秤重': (-5.75, EY + 2 * BAY, 3.72, 2.9), '嚴禁煙火': (4.9, EY + BAY, 3.72, 1.9), '近海漁獲區': (0, EY + 2 * BAY, 3.8, 2.6)}
for k, (t, (x, y, z, w)) in enumerate(BA.items()): L = [plane(w, .62, (0, 0, 0), printed(), art=art('banner', w, .62, 120, text=t, bg=['#9a2a20', '#b8962f', '#1f5a6a'][k], fg=['#ecd27a', '#5a1a14', '#e4ebe0'][k], seed=k)), plane(w, .62, (0, .01, 0), 'tarp:#7f3a30', 180), P.bar((-w / 2 - .1, .005, .62), (w / 2 + .1, .005, .62), .03, .03, 'zinc')] + [tube([(s * w * .45, .005, .63), (s * w * .45, .005, 4.6 - z)], .006, 4, 'dark') for s in (-1, 1)]; move(far(L, .6), (x, y - .1, z))
for x, y, s in ((-7.37, EY, '#2f7a5a'), (7.37, EY, '#8f5a2f')): move(P.hose_coil(s, .22, 5, True, 2), (x, y - .1, .95), 90 if x < 0 else -90)
for x, y in ((-7.6, EY + BAY), (7.6, EY + BAY), (-7.6, EY)): move(P.junction_box(.34, .46, .16, '#8f9a94', 2), (x + (.24 if x < 0 else -.24), y, 1.95), 90 if x < 0 else -90)
for p_, c, r_ in (([(-7.3, 4.6), (-6.7, 5.2), (-5.7, 4.6), (-5.2, 5.3), (-5.5, 6.0), (-6.4, 5.9)], '#3f7f5a', .016), ([(7.2, 4.0), (6.9, 3.5), (6.8, 2.9), (7.1, 1.4), (6.9, .2), (7.2, -1.0)], '#9a7a3a', .014), ([(4.75, 6.9), (4.9, 5.4), (4.95, 4.5), (4.72, 3.75), (3.2, 3.6), (1.6, 3.66), (1.35, 3.62)], '#26292b', .011)): P.fuse(tube([(x, y, r_) for x, y in p_], r_, 6, 'plastic:' + c, round_=.5)) # hoses and a cable
move(V.extinguisher(), (7.36, EY + .02, 1.0), -90); move(P.broom(8), (7.2, EY - .3, 0), -90)

# ---------- yard behind the loading bays
wall(30, 4, (17.5, 10, 0), -90, 'castwall:#8f8c84'); plane(8, 30, (13.5, 10, .012), 'concrete:#5f6266', lie=True, nx=3, ny=8); TR = V.truck('#5f86a0', '漁-2715', 3, load=True); dup(TR, (12.2, 12.4, 0), 178); move(TR, (11.7, 7.0, 0), 184)
o, p = V.street_lamp(4.6, 1.2, SODIUM, 12, '漁港 07'); move(o, (15.6, 9.6, 0), -90); light('point', (14.4, 9.6, 4.4), SODIUM, 95, .15)

# ---------- harbour: quay, water, boats, far shore
QX = -9.2; far(box(.42, 34, .3, (QX, 8, 0), 'concrete:#8f9896', .03, 2), .6); [plane(.8, .3, (QX + .213, y, 0), printed(), 90, art=art('stripes', .8, .3, 110, n=1.5, seed=3)) for y in np.arange(-7.6, 24, 1.6)]
bol = [lathe([(.17, 0), (.17, .03), (.11, .05), (.1, .26), (.17, .33), (.18, .39), (.12, .43), (0, .44)], 16, (0, 0, 0), 'painted:#8a7a3a')]; move(bol, (QX, 1.2, .3)); [dup(bol, (0, y, 0)) for y in (4.6, 9.2, 13.8)]
for y in (-.6, 2.6, 7.4, 9.0, 12.2): place(V.tyre(.31, .16, int(y * 5) % 7)[0], (QX + .24, y, .34), (0, 82, R.uniform(-6, 6)))
LA = [] # lamps of the boats for the streaks on the water
def boat(at_, L=11, rot=90, hull='#d5dad4', band='#1f5a86', lamp=SQUID, name='新漁興168號', k=1, n=13, I=0):
    """squid boat: sheer hull with a coloured band, wheelhouse, masts, two wires full of lamps. Bow to -x"""
    N = 15; T = np.linspace(0, 1, N); half = lambda t: 1.45 * np.minimum(1, (1 - np.maximum(0, (.42 - t) / .42) ** 2.2)) * (1 - .12 * np.maximum(0, t - .7) / .3) + .03; sheer = lambda t: .95 + 1.0 * np.maximum(0, .5 - t) ** 1.7 * 2.2 + .12 * np.maximum(0, t - .6); q = [(.72, -.3, '#5f1f1a'), (.9, .12, hull), (.95, .5, hull), (1.0, .72, band), (1.03, .92, band), (1.03, 1, hull)]; O = []
    for s in (-1, 1):
        for (a, z0, c), (b, z1, c1) in zip(q, q[1:]):
            v = [((t - .5) * L - (.55 * max(0, .3 - t) * w * 1.0), s * half(t) * k_, sheer(t) * w) for k_, w in ((a, z0), (b, z1)) for t in T]; f = [[i, i + 1, N + i + 1, N + i] if s < 0 else [i + 1, i, N + i, N + i + 1] for i in range(N - 1)]; O.append(mesh('hull', v, f, None, 'painted:' + c1, True))
    O += [mesh('deck', [((t - .5) * L - .1 * max(0, .3 - t), s * half(t), sheer(t) - .16) for s in (-1, 1) for t in T], [[i, i + 1, N + i + 1, N + i] for i in range(N - 1)], None, 'wood:#8f9a90')] + [tube([((t - .5) * L - .55 * max(0, .3 - t), s * half(t) * 1.04, sheer(t) + .01) for t in T], .04, 6, 'painted:#8f9a94') for s in (-1, 1)] + [box(.08, 2.5, .95, (L / 2, 0, 0), 'painted:' + hull, .02)]
    z = 1.0; O += [box(2.6, 1.9, 1.5, (L * .22, 0, z), 'plastic:#c9d0cc', .05, 2), box(2.0, 1.6, .95, (L * .2, 0, z + 1.5), 'plastic:#c9d0cc', .05, 2), box(2.4, 1.95, .08, (L * .2, 0, z + 2.45), 'painted:#5f8f8a', .02), box(2.75, 2.05, .07, (L * .22, 0, z + 1.46), 'painted:#5f8f8a', .02)]
    for s in (-1, 1): O += [box(.62, .05, .52, (L * .2 + x, s * .8, z + 1.81), 'rubber:#4a5254', .01) for x in (-.62, 0, .62)] + [plane(.5, .4, (L * .2 + x, s * .832, z + 1.87), 'glow:#ffcf8a:0.9' if x > -.5 and k == 1 else 'smoked', 0 if s < 0 else 180) for x in (-.62, 0, .62)] + [box(.5, .05, .5, (L * .22 + x, s * .95, z + .7), 'rubber:#4a5254', .01) for x in (-.8, .1, .9)] + [plane(.38, .38, (L * .22 + x, s * .982, z + .76), 'smoked', 0 if s < 0 else 180) for x in (-.8, .1, .9)]
    O += [box(.05, .5, .5, (L * .2 - 1.0, y, z + 1.82), 'rubber:#4a5254', .01) for y in (-.52, 0, .52)] + [plane(.4, .4, (L * .2 - 1.032, y, z + 1.87), 'smoked', -90) for y in (-.52, 0, .52)] + [cyl(.05, 4.4, 8, (x, 0, .9), 'painted:#c9ccc4', r2=.035) for x in (-L * .36, L * .2 + .7)] + [P.bar((-L * .36, -1.0, 3.5), (-L * .36, 1.0, 3.5), .05, .05, 'painted:#c9ccc4'), cyl(.12, .5, 10, (L * .2 + .3, .5, z + 2.5), 'painted:#c9ccc4'), box(1.1, .09, .12, (L * .2 - .3, 0, z + 2.9), 'painted:#d5dad4', .02), cyl(.03, .4, 6, (L * .2 - .3, 0, z + 2.5), 'steel')]
    O += [move(P.stencil(name, 1.9, .34, (0, 0, 0), fg='#1c2a34', a=.95, wear=.2), (-L * .2, s * 1.47, .5), 0 if s < 0 else 180) for s in (-1, 1)] + [place(P.turn([(0, -.17), (.12, -.12), (.17, 0), (.12, .12), (0, .17)], 10, m='plastic:#b8512c'), (x, s * 1.56, .6)) for x in (-1.6, .6, 2.6) for s in (-1, 1)]
    B = [] # the lamps
    for s in (-1, 1):
        a, b = (-L * .36, s * .95, 3.5), (L * .2 - .95, s * .95, 3.42); O.append(P.bar(a, b, .05, .05, 'painted:#8f9a94'))
        for t in np.linspace(.03, .97, n): p = [a[i] + (b[i] - a[i]) * t for i in range(3)]; O.append(cyl(.05, .1, 6, (p[0], p[1], p[2] - .13), 'dark', 0)); B.append(P.turn([(0, -.3), (.07, -.26), (.095, -.19), (.06, -.12), (0, -.12)], 6, (p[0], p[1], p[2] - .0), f'glow:{lamp}:9', angle=90))
    o, b = far(join(O, 'boat'), 1), tag(join(B, 'lamps'), cast=0); move([o, b], at_, rot)
    if I: [light('area', (at_[0] + 1.1, at_[1] + (t - .42) * L * .55, 3.3), lamp, I / 2, (3, .5), (0, at_[1] + (t - .42) * 6, .6)) for t in (.15, .7)]
    if I: light('point', (at_[0], at_[1] - L * .06, 2.9), lamp, 9, .4); light('point', (at_[0], at_[1] - L * .36, 3.3), lamp, 7, .4)
    LA.append((at_, L, lamp)); return [o, b]
boat((-11.6, 6.4, 0), 11, 92, I=150); boat((-11.9, 18.4, 0), 11.5, 88, '#8fa8a4', '#8f2f26', SQUID, '海順盈36號', n=13, I=90); boat((-19.5, 11.5, 0), 12, 100, '#c9cec8', '#2f7a5a', GREEN, '金滿洋9號', 0); boat((-12, -5.5, 0), 10, 90, '#b9c4be', '#2f5a7a', SQUID, '福海漁2號', 0, 2)
for a_, b_ in (((QX, 1.2, .62), (-10.4, -.2, 1.1)), ((QX, 4.6, .62), (-10.3, 3.4, 1.0)), ((QX, 9.2, .62), (-10.4, 11.2, 1.2)), ((QX, 13.8, .62), (-10.6, 14.6, 1.1))): far(cable(a_, b_, .28, .022, 10, 'plastic:#b8ab8c', 5)) # mooring ropes
X0, X1, Y0, Y1 = -36, QX - .2, -24, 50; lamps = [((Y1 - (a[1] + (t - .42) * l * .5)) / (Y1 - Y0), (a[0] - X0) / (X1 - X0), c, .5) for a, l, c in LA[:3] for t in np.linspace(0, .85, 6)] + [(R.random(), .0, ['#ffb054', '#ffcf8c', '#9ff0d8'][i % 3], .28) for i in range(34)]
mat('waterlight', art=True, glow=1); plane(X1 - X0, Y1 - Y0, ((X0 + X1) / 2, (Y0 + Y1) / 2, .02), 'waterlight', art=art('water', X1 - X0, Y1 - Y0, 26, lamps=lamps), lie=True)
mat('shore', art=True, glow=1, fog=False); s = art('shore', 74, 13, 22); plane(74, 13, (X0, 13, 0), 'shore', 90, art=s); plane(48, 13, (-32, 49, 0), 'shore', 0, art=s)

# ---------- lamps of the hall
def hang(kind, x, y, z, I=0, c=COLD, rot=0, **k):
    """lamp under a truss line: fixture on two rods or a cable, light below"""
    o, p = V.batten(1.25, c, 6, **k) if kind == 'tube' else V.pendant(4.5 - z, .3, k.pop('color', '#3f6f68'), c, 12 if I else .02); o += [tube([(s * .45, 0, 0), (s * .45, 0, 4.55 - z)], .006, 4, 'dark') for s in (-1, 1)] if kind == 'tube' else []; far(move(o, (x, y, z if kind == 'tube' else 4.5), rot), .8)
    if I: light('area' if kind == 'tube' else 'spot', (x, y, (z - .12) if kind == 'tube' else z - .03), c, I, **(dict(size=(1.2, .1)) if kind == 'tube' else dict(size=.06, angle=130, blend=.7)))
hang('bell', -3.5, 5.0, 3.15, 26); hang('tube', 3.6, 6.0, 3.85, 16); hang('tube', -2.6, 2.4, 3.7, 7); hang('bell', 6.4, 5.4, 3.2, 26, '#ffd9a4')
hang('bell', -5.6, 9.4, 3.3, 40); hang('bell', 0, 9.6, 3.3, 0); hang('bell', 5.4, 10.6, 3.3, 34)
for x, y, I in ((-5.4, 14.4, 40), (0, 14.6, 40), (5.4, 14.6, 0), (-5.4, 19, 0), (0, 19.2, 40), (5.4, 19.2, 40), (0, 23, 34), (-5.4, 22.6, 34)): hang('bell', x, y, 3.4, I)
hang('tube', 8.3, 1.2, 3.0, 16, rot=90); hang('tube', 8.3, -3.6, 3.0, 0, rot=90, dead=True); hang('tube', -5.9, 1.6, 3.7, 8, rot=90)
o, p = V.floodlight(SODIUM, 9, 40); move(o, (W - .1, 6.8, H0 + .62), -90); light('point', (W - .5, 6.8, H0 + .3), SODIUM, .7, .05); light('spot', (W - .4, 6.8, H0 + .45), SODIUM, 60, .1, (6.5, 6.2, 0), 120)
for x in (-1.27, 0, 1.27): light('area', at(4, x, -.12, .95), TEAL, 3.2, (1.0, .45), at(4, x, -3, .3)); light('area', at(4, x, .4, 1.5), TEAL, 1.6, (1, .3), at(4, x, .6, 3))
light('point', at(1, -1.13, -.2, 2.4), COLD, 1.6, .06); hang('tube', -4.6, -7.6, 3.6, 12); hang('bell', 4.4, -7.2, 3.4, 22, '#ffd9a4')

# ---------- fewer draw calls: colours into the vertices, one surface for all lamps, shadows only where they are seen
def tidy():
    TO = dict(body=('matte', '#22211e'), dark=('matte', '#17181a'), brass=('satin', '#b9995a'), chrome=('satin', '#c5c9cc'), smoked=('gloss', '#0d1012'), cardboard=('plywood', '#c9b090')); tint_ = {k: np.array(lin(c)) for k, (_, c) in TO.items()}; mat('lamps', glow=12); names = {k: v[0] for k, v in TO.items()}
    for n in list(S['mats']):
        if n.startswith('glow_'): names[n] = 'lamps'; tint_[n] = np.array(S['mats'][n]['tint']) * S['mats'][n]['glow'] / 12
    P_ = {'art_0.8': 'art_1.0', 'art_1.1': 'art_1.0', 'art_1.2': 'art_1.0', 'art_1.6': 'art_1.7'}; [printed(float(v[4:])) for v in P_.values()]; done = set()
    for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
        d = o.data; o['cast'] = o.get('cast', 1)
        if o.get('role') is None and not (math.hypot(*o.matrix_world.translation[:2]) < 9 and o.matrix_world.translation.z < 3 and {m.name for m in d.materials} <= {'wood', 'wetskin', 'foam', 'decal', 'castwall', 'whitetile', 'plastic'}): o['cast'] = 0
        if o.get('decal'): o['cast'] = 0
        if d in done: continue
        done.add(d)
        for i, m in enumerate(d.materials):
            n = P_.get(m.name) or names.get(m.name)
            if not n: continue
            if n not in S['mats']: use(n)
            if m.name in names: # colour goes to the points of these faces
                v = np.unique(np.concatenate([np.array(f.vertices) for f in d.polygons if f.material_index == i] or [np.zeros(0, int)])).astype(int); had = d.color_attributes.keys(); c = d.color_attributes.get('Col') or d.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); q = np.ones(len(d.vertices) * 4, np.float32); fresh = 'Col' not in had; fresh or c.data.foreach_get('color', q)
                q = q.reshape(-1, 4); q[v, :3] *= tint_[m.name]; c.data.foreach_set('color', q.reshape(-1))
            d.materials[i] = bpy.data.materials[n]
tidy(); floor('concrete', 3, '#b6bcc2', paint='ground'); finish()
