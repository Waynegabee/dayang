# Wardrobe gear of the custom fighter: seven items on me_m that share one texture set → blender_src/parts/me/<item>.blend + gear_me_{color,normal,orm}.png
# blender -b --factory-startup -P tools/blender/parts_gear_me.py [-- --quick]
# Always builds all seven, because they share the atlas. Run it again when the head of me_m changes: glasses, goggles and headband fit themselves to it.
import os, sys, argparse; sys.path.insert(0, os.path.dirname(__file__))
from gear_mats import *; from cast import CAST; import gear_shoes as SH, gear_designs as D, gear_hands as H, gear_acc as C
from gear_acc import put, skull, around, hd, eyes, tree, push, setverts, GOLD, STEEL, smooth_open
from gear_hands import D_, N_, Z_, Hand, sleeve, band, keyed, hc, knuckles, FING, BI
TEX = 'gear_me'; UP = np.array([0, 0, 1.])
class Wardrobe(Gear):
    def item(s, name, f, b, **prop):
        n = len(s.geo); f(s, b); s.items = getattr(s, 'items', []) + [(name, s.geo[n:], prop)]
    def save(s, preview=False):
        s.layout(); s.paint(); col, nor, rg, mt, cav, tn = s.L; ao = s.ao(groups=[g for _, g, _ in s.items]) if not preview else np.ones((s.size, s.size), np.float32); ao = np.clip(blur(ao, 1), 0, 1); d = f'{SRC}/parts/me'; os.makedirs(d, exist_ok=True)
        dk = .62 + .38 * ao; col = np.clip(col * (dk ** .8 * (.55 + .45 * cav))[..., None], 0, 1); png(f'{d}/{TEX}_color.png', np.concatenate([col, np.clip(tn, 0, 1)[..., None]], -1)); png(f'{d}/{TEX}_normal.png', nor * .5 + .5)
        png(f'{d}/{TEX}_orm.png', np.concatenate([np.clip((ao * np.minimum(cav, 1))[..., None], 0, 1), np.clip(rg, .04, 1)[..., None], np.clip(mt, 0, 1)[..., None]], -1))
        for name, geo, prop in s.items:
            for o in list(bpy.data.objects): bpy.data.objects.remove(o)
            for o, W in s.build(geo=geo):
                W = np.where(W < .004, 0, W); q = np.sort(W, 1)[:, -4][:, None]; W = np.where(W < q, 0, W); W /= W.sum(1, keepdims=True); X.give_weights(o, W); c = o['c']; del o['c']; o.name = name + (str(c) if c else ''); o['kind'] = 'gear'; o['tex'] = TEX; o['texsize'] = s.size
                for k, v in prop.items(): o[k] = v
                if c == 0: o['nocover'] = 1
                if c == 1: o['poke'] = .026; o['near'] = .16
                if c == 2: o['near'] = .02; o['poke'] = .013
                print('GEAR', name, o.name, 'verts', len(o.data.vertices), 'faces', len(o.data.polygons))
            for im in list(bpy.data.images): bpy.data.images.remove(im)
            bpy.ops.wm.save_as_mainfile(filepath=f'{d}/{name}.blend', compress=True); q = f'{d}/{name}.blend1'; os.path.exists(q) and os.remove(q)
# ---------------------------------------------------------------- sneaker: canvas low-top with a suede mudguard and a tinted saddle
def flat_pos(t, S):
    """F and z as the coarse mesh interpolates them: panel edges drawn along these stay straight where faces are large"""
    u, v = A_(S.grid[0]), A_(S.grid[1]); G = S.up(*np.meshgrid(u, v)); i = np.clip(np.searchsorted(u, t.U) - 1, 0, len(u) - 2); j = np.clip(np.searchsorted(v, t.V) - 1, 0, len(v) - 2); a = np.clip((t.U - u[i]) / (u[i + 1] - u[i]), 0, 1); c = np.clip((t.V - v[j]) / (v[j + 1] - v[j]), 0, 1)
    P = lambda k: (G[j, i, k] * (1 - a) + G[j, i + 1, k] * a) * (1 - c) + (G[j + 1, i, k] * (1 - a) + G[j + 1, i + 1, k] * a) * c; return -P(1), P(2)
def sneaker(g, b):
    W, R, SU = '#e6e0d0', '#f4f0e6', '#d3c9b4'; vs = [.49, .585, .68, .775, .875]; us = .060; ST = '#b8ae98'
    def paint(t, S):
        m = canvas(t, W, .0019); bend(m, t, 1.1); v = t.V / S.vr; line = S.solez + SH.spring(t.F); FL, ZL = flat_pos(t, S)
        h = .004 + .021 * ss(.055, .135, t.F) + .010 * ss(.150, .185, t.F); mud = np.where(t.F > .04, line + h - t.z, -.01); mud = np.maximum(mud, t.F - .176); m.seam(mud, 1, .0012, ST, along=t.F * 1.3 + t.x); m.over(suede(t, SU), ss(-.0004, .0004, t.dist(mud)))
        heel = -.026 - FL - .30 * (ZL - .05); m.seam(heel, 1, .0011, ST, along=t.z); m.over(suede(t, SU), ss(-.0004, .0004, t.dist(heel)))
        sad = np.minimum(FL - (.026 - .10 * (ZL - .04)), .072 + .42 * (ZL - .04) - FL); m.seam(sad, 1, .0012, '#f1ecdf', along=t.z + t.x * .7); m.over(leather(t, NEUTRAL, .5, .7).tint(), ss(-.0004, .0004, t.dist(sad)))
        q = t.dist(sad); m.mix(ss(.0011, .0007, np.abs(q - .0068)), '#f1ecdf', .0003)
        e = D.eyestay(t, S, .050); m.seam(e, 1, .0011, ST, along=v * .2); m.over(leather(t, '#e9e3d5', .55, .6), ss(-.0004, .0004, t.dist(e)))
        tab = np.minimum(.011 - np.where(t.U < .5, t.U, 1 - t.U) * .25, t.z - .046); tab = np.where(v > .5, tab, -1.); m.seam(tab, 1, .0010, '#f1ecdf', along=t.z); m.over(leather(t, NEUTRAL, .5, .7).tint(), ss(-.0004, .0004, t.dist(tab)))
        m.over(canvas(t, W), D.slot_mask(t, S)); D.eyelets(m, t, S, '#c9c6bd', .6, .0027); m.over(suede(t, NEUTRAL).tint(), ss(0, .004, t.V - S.vr * 1.004)); m.dirt(.34, .055); m.scuff('#a79f8f', .45); return m.out()
    def label(t):
        m = canvas(t, W); k = np.minimum(.30 - np.abs(t.U - .5), (.085 - np.abs(t.V - .36)) * 2.); m.over(leather(t, NEUTRAL, .5, .6).tint(), ss(-.01, .01, k)); m.mix(ss(.012, .0, np.abs(k - .05)), '#f1ecdf', .0002); e = np.minimum(t.U, 1 - t.U) * .036; m.mix(stitch(e, t.vm, .0035) * .9, ST, .0004); m.h += .0011 * ss(0, .006, e); return m.out()
    def ribs(m, t): F = t.F; m.h += .0007 * np.cos(t.V * 6 * 2 * np.pi) * ss(.135, .150, F) * ss(.95, .8, t.V) * ss(.05, .2, t.V); m.mix(ss(.035, .02, np.abs(t.V - .80)) * ss(.150, .135, F), '#d8d1c0', -.0006)
    D.sneaker(g, b, False, 7.3, D.with_eyes(vs, us, paint), label, '#f3eee2', D.sidewall(R, [], .62, .34, ribs), D.tread('#e6dfce', 'dots', .4), vs, us, slot=.45, roll=.0045, dip=.013, solez=.023, tongue_h=.016, lacew=.0064)
from gear_designs import bend
# ---------------------------------------------------------------- open-finger training gloves: one padded bar over the knuckles, mesh back, long strap
CUT = np.array([1.22, .66, .66, .66, .66])
def tips_only(h, fld):
    """only what hangs together with a fingertip is cut off; single vertices of the webs stay in the glove"""
    f = np.clip(fld, -.3, .3); n = np.zeros(len(f)); np.add.at(n, h.e.ravel(), 1)
    for _ in range(2): a = np.zeros(len(f)); np.add.at(a, h.e[:, 0], f[h.e[:, 1]]); np.add.at(a, h.e[:, 1], f[h.e[:, 0]]); f = np.where(h.fi == 0, .5 * f + .5 * a / n, f)
    fld = f; keep = np.zeros(len(fld), bool)
    for i in range(5): m = h.fi == i; keep[np.flatnonzero(m)[h.fs[m].argmax()]] = True
    e = h.e[(fld[h.e] > 0).all(1)]
    for _ in range(60): k = keep[e].any(1); keep[e[k].ravel()] = True
    print('WEB', int(((fld > 0) & ~keep).sum())); return np.where((fld > 0) & ~keep, -.05, fld)
def gloves(g, b):
    h = Hand(b, 4); J, H0 = b['J'], h.H; K, G = '#26282b', '#81868c'; kn = A_([(lambda q: (q @ D_, q @ Z_))(J[f + '1L'] - H0) for f in FING[1:]]); o = np.argsort(kn[:, 1]); kz, kd = kn[o, 1], kn[o, 0]; gap = (kz[1:] + kz[:-1]) / 2; ends = (kz[0] - .0105, kz[-1] + .0105)
    fld = np.where(h.fi >= 0, h.fs - CUT[np.maximum(h.fi, 0)], -1.); fld = np.where(np.abs(fld) < 1e-4, 1e-4, fld); fld = tips_only(h, fld)
    def bar(d, z, pn): # height profile of the padding, 0..1
        q = d - np.interp(z, kz, kd); e = np.minimum(np.minimum(q + .027, .0065 - q), np.minimum(z - ends[0], ends[1] - z) * 1.2); return ss(0, .0055, e) * ss(.05, -.35, pn), e
    d, z = (h.v - H0) @ D_, (h.v - H0) @ Z_; k, _ = bar(d, z, h.pn); h.v = h.v + h.n * (.0016 + .0005 * (h.fs < 0) + .0042 * k + .0018 * ((h.fi == 0) & (h.fs > -.5)))[:, None]; h.cut(fld)
    def paint(t):
        m = leather(t, K, .52, .9, 1.); d, z, n = hc(t, H0); back = ss(.12, -.2, t.pn); palm = ss(.05, .3, t.pn); q = d - np.interp(z, kz, kd); k, e = bar(d, z, t.pn)
        hx = np.cos(d / .0036 * 2 * np.pi) * np.cos(z / .0036 * 2 * np.pi); mz = back * (d > -.005) * (e < 0) * (q < -.02) * (np.abs(z - (ends[0] + ends[1]) / 2) < .034); m.mix(mz, '#1c1e21', 0, .85); m.mix(mz * ss(.35, .6, hx), '#0b0c0d', -.0006, .95) # breathable mesh
        m.over(suede(t, '#34373b'), palm * .95); dd = t.dist(t.pn - .02); s_ = np.exp(-(dd / .0009) ** 2); m.h -= .0008 * s_; m.mul(1 - .35 * s_); m.mix(stitch(np.abs(dd), d + z * .3, .0021, .0040, .0006) * .7, G, .0004)
        de = t.dist(e); kk = ss(-.0004, .0006, de) * back; m.over(leather(t, '#2d3034', .42, .8), kk); m.mul(1 - .4 * back * np.exp(-((de + .0006) / .0009) ** 2)); m.mix(back * stitch(de, d + z, .0022, .004, .0006) * .8, G, .0003)
        for c in gap: x = t.dist(z - c); m.h -= .0020 * np.exp(-(x / .0016) ** 2) * kk; m.mul(1 - .45 * kk * np.exp(-(x / .0013) ** 2))
        x = t.dist(q + .0110); m.h -= .0011 * np.exp(-(x / .0012) ** 2) * kk; m.mul(1 - .3 * kk * np.exp(-(x / .0011) ** 2))
        pad = 1 - np.sqrt(((d - .036) / .032) ** 2 + ((z + .020) / .018) ** 2); pe = t.dist(pad); m.h += .0014 * ss(-.0005, .0006, pe) * palm; m.mix(stitch(pe, d + z, .002, .004, .0006) * palm, G, .0003)
        hem = np.where(t.fi >= -.5, (CUT[np.clip(t.fi, 0, 4).astype(int)] - t.fs) * .036, 1.); w = ss(.0034, .0029, hem); m.mix(w, '#4a4e54', .0006, .8); m.mix(stitch(hem, z + n + d, .0045, .0036, .0006), G, .0003)
        m.mix(ss(.5, .78, fbm(t.P, 44, 3)) * .22, '#55575a', None, .75); m.scuff('#6d7074', .6); return m.out()
    h.emit(g, paint, cover=2, k=.85); T, wf = sleeve(b, -.074, .024, 7)
    off = keyed((0, .0016), (.08, .0034), (.92, .0038), (.97, .0030), (1, -.0005)); pos = keyed((0, .012), (.08, .010), (.92, -.054), (.97, -.0555), (1, -.053))
    def cp(t): d, z, n = hc(t, H0); m = canvas(t, '#1f2124', .0018); m.h += .0005 * np.cos(d / .0042 * 2 * np.pi); m.mix(ss(.93, .95, t.V), '#4a4e54', .0004); m.mix(.3 * fbm(t.P, 40, 3), '#55575a'); return m.out()
    g.surface('cuff', band(T, H0, off, pos), np.linspace(0, 1, 21), [0, .08, .5, .92, .97, 1], wf, cp, (.19, .07), closed=True, flip=True, cover=2, k=.6)
    ps = keyed((0, -.0035), (1, -.0455)); so = keyed((0, .0036), (.05, .0062), (.95, .0062), (1, .0036)); B = band(T, H0, so, ps); a0, a1 = .42, 1.55
    def sf(u, v): P = B(a0 + u * (a1 - a0), v); c = H0 + D_ * ps(v)[..., None]; q = P - c; return P + unit(q - D_ * (q @ D_)[..., None]) * (.0018 * ss(.80, .90, u))[..., None]
    def sp(t):
        x = t.U * .215; y = t.V * .042; m = leather(t, '#2b2d31', .50, .8); e = np.minimum(np.minimum(y, .042 - y), .215 - x); m.mix(stitch(e, t.um + t.vm, .0028, .004, .0006), G, .0004)
        for c in (.0135, .0285): m.mix(ss(.0011, .0008, np.abs(y - c)) * ss(.198, .196, x), G, .0003)
        m.mix(ss(.199, .1995, x) * ss(.0045, .005, y) * ss(.0375, .037, y), '#5d6268', .0006, .8); m.mix(ss(.5, .78, fbm(t.P, 44, 3)) * .2, '#55575a'); return m.scuff('#6d7074', .5).out()
    g.surface('strap', sf, np.linspace(0, 1, 25), [0, .05, .5, .95, 1], wf, sp, (.215, .046), flip=True, cover=0, k=.8)
# ---------------------------------------------------------------- square sunglasses
FR = ('#1a1b1e', .30, 0.); LENS = ('#0d1417', .06, .30)
def ring_loft(rings, closed_prof=False):
    """rings: list of (n,3) loops → quads"""
    n = len(rings[0]); m = len(rings); f = [(i * n + q, i * n + (q + 1) % n, ((i + 1) % m) * n + (q + 1) % n, ((i + 1) % m) * n + q) for i in range(m if closed_prof else m - 1) for q in range(n)]; return np.concatenate(rings), f
def shape2(w, h, n, p=4.2, flare=0., notch=0.):
    """rounded rectangle (half sizes), evenly spaced, with outward normals"""
    a = np.arange(400) / 400 * 2 * np.pi; c, s_ = np.cos(a), np.sin(a); r = (np.abs(c) ** p + np.abs(s_) ** p) ** (-1 / p); q = np.stack([w * r * c, h * r * s_], 1); q[:, 0] *= 1 + flare * q[:, 1] / h; q[:, 1] += notch * np.exp(-(q[:, 0] / .017) ** 2) * (q[:, 1] < 0); q = resample(q, n, True); t = unit(np.roll(q, -1, 0) - np.roll(q, 1, 0)); return q, np.stack([t[:, 1], -t[:, 0]], 1)
def shades(g, b):
    E = eyes(b); T = tree(b); v = b['v']; w, hh = .0262, .0186; e = E['L']; fc = lambda x, z: (lambda h: A_(h[0])[1] if h[0] is not None else 9.)(T.ray_cast((x, -.4, z), (0, 1, 0)))
    q, nn = shape2(w, hh, 28, 4.0, .07); c = e + [.0030, 0, -.0025]; n = unit(np.array([.17, -1, .07])); ax = unit(np.cross(UP, n)); ax = ax if ax[0] > 0 else -ax; ay = np.cross(ax, n); ay = ay if ay[2] > 0 else -ay
    P = lambda p, dep: c + ax * p[:, :1] + ay * p[:, 1:] + n * (A_(dep) - 1.6 * p[:, 0] ** 2 - .6 * p[:, 1] ** 2)[:, None] # slightly curved front
    c[1] = 0; s0 = P(np.concatenate([q * k for k in (1.08, .8, .5)]), 0.); c[1] = min(min(fc(x, z) - y for x, y, z in s0 if x > .016) - .0045, e[1] - .0215)
    prof = [(-.0014, -.0016), (.0026, -.0020), (.0032, .0), (.0026, .0018), (-.0014, .0016)]; V, F = ring_loft([P(q + nn * o, np.full(28, dp)) for o, dp in prof], True); cen = V.mean(0); fn = np.cross(V[F[56][2]] - V[F[56][0]], V[F[56][3]] - V[F[56][1]]); F = F if fn @ (V[F[56][0]] - cen) > 0 else [f[::-1] for f in F]; put(g, (V, F), FR, 'head', mirror=True)
    for sg, d0 in ((1, .0004), (-1, -.0006)): # lens, seen from both sides
        L, f = ring_loft([P(q * k, np.full(28, d0)) for k in (.965, .55)]); f += [tuple(28 + i for i in range(28))]; u = np.cross(L[f[0][2]] - L[f[0][0]], L[f[0][3]] - L[f[0][1]]) @ n; good = u * sg > 0; f2 = f[:-1] if good else [x[::-1] for x in f[:-1]]; cap = f[-1]; cu = np.cross(L[cap[1]] - L[cap[0]], L[cap[9]] - L[cap[0]]) @ n; f2 = f2 + [cap if cu * sg > 0 else cap[::-1]]; put(g, (L, f2), LENS, 'head', mirror=True)
    i = P(A_([[-w - .0008, .0052]]), 0.)[0]; m_ = np.array([0, min(i[1] - .0010, fc(0, i[2] + .001) - .0040), i[2] + .0016]); br = np.vstack([[i, lerp(i, m_, .55) + [0, -.0006, .0010], m_]]); br = np.vstack([br, br[-2::-1] * [-1, 1, 1]]); br = smooth_open(resample(br, 9), 1); bv, bf, _ = ribbon(br, np.tile([0, -1., .1], (9, 1)), np.interp(np.abs(np.linspace(-1, 1, 9)), [0, 1], [.0052, .0080]), .0036); put(g, (bv, bf), FR, 'head')
    pd = P(A_([[-w - .0004, -.0050]]), -.001)[0]; pt = np.array([pd[0] * .74, 0, pd[2] - .002]); pt[1] = max(fc(pt[0], pt[2]) - .0012, pd[1]); put(g, tube(resample([pd, pt], 3), [.0022, .0026, .0020], 6), FR, 'head', mirror=True)
    sv = setverts(); ear = v[sv[4]]; top = ear[ear[:, 2] > ear[:, 2].max() - .010]; root = np.array([top[:, 0].min() + .0025, top[:, 1].mean(), top[:, 2].max() - .004]); h0 = P(A_([[w + .0020, .0092]]), -.0004)[0]; pts = resample([h0, h0 + [.0030, .007, 0], lerp(h0, root, .45) + [.0045, 0, .001], root], 13); pts = smooth_open(pts, 2)
    for i in range(3, 13): pts[i] = A_(push(T, pts[i], .0030))
    HT = tree(b, drop=set(np.concatenate([sv[4], sv[5]]).tolist())); tip = []
    for dy, dz in ((.007, -.001), (.012, -.006), (.0145, -.013), (.0155, -.021), (.0155, -.029)): x, n_, _, _ = HT.find_nearest(tuple(root + [0, dy, dz])); tip.append(A_(x) + A_(n_) * .0020)
    pts = smooth_open(resample(np.vstack([pts, tip]), 20), 2); tv, tf, _ = ribbon(pts, np.tile([1., 0, 0], (20, 1)), np.interp(np.arange(20), [0, 3, 12, 19], [.0098, .0086, .0056, .0044]), .0028); put(g, (tv, tf), FR, 'head', mirror=True)
    r = P(A_([[w - .0004, .0128]]), .0019)[0]; put(g, lathe(r, n, UP, [(.0013, -.0004), (.0012, .0004), (.0004, .0006)], 6, cap1=True), STEEL, 'head', mirror=True)
# ---------------------------------------------------------------- riding goggles: one wide lens, pushed up on the forehead
def visor(g, b):
    z = eyes(b)['L'][2] + .060; T, c, ax = skull(b, z, .014, np.linspace(-.034, .034, 7), 48, .0068); per = np.linalg.norm(np.diff(T(np.linspace(0, 1, 200), np.zeros(200)), axis=0), axis=1).sum(); hw = .0145
    S = around(T, c, ax, keyed((0, -.0012), (.06, .0014), (.94, .0014), (1, -.0012)), keyed((0, -hw), (1, hw)))
    def sp(t): m = canvas(t, '#2b2d31', .0026); y = (t.V - .5) * 2 * hw; m.mix(ss(.0052, .0047, np.abs(y)), '#d9d2c0', .0002); m.mix(ss(.0021, .0017, np.abs(y)), '#c8402f', .0002); m.h += .0004 * np.cos(t.um / .0032 * 2 * np.pi); return m.scuff('#6a655c', .4).out()
    g.surface('vstrap', S, np.linspace(0, 1, 37), [0, .06, .5, .94, 1], hd, sp, (.5, .031), closed=True, mirror=False, cover=0, k=.55)
    q, nn = shape2(.069, .0232, 44, 3.4, 0., .0065)
    def P(p, d): u = .5 + p[:, 0] / per; X_ = T(u, p[:, 1]); r = X_ - (c + ax * p[:, 1:]); r = unit(r - ax * (r @ ax)[:, None]); return X_ + r * A_(d)[:, None]
    prof = [(-.0010, -.0062), (.0014, .0010), (.0030, .0060), (.0022, .0098), (-.0010, .0112), (-.0042, .0104), (-.0052, .0084)]; V, F = ring_loft([P(q + nn * o, np.full(44, d + .0030 * (1 - (q[:, 0] / .075) ** 2))) for o, d in prof]); f0 = F[3 * 44]; u = np.cross(V[f0[2]] - V[f0[0]], V[f0[3]] - V[f0[1]]) @ (V[f0[0]] - c); fl = u < 0; F = [f[::-1] for f in F] if fl else F
    n1 = 2 * 44; put(g, (V, F[:44]), ('#3a3733', .95, 0), 'head'); put(g, (V, F[44:]), ('#222427', .45, 0), 'head')
    L, f = ring_loft([P(q * k + nn * o, np.full(44, .0086 + a) + .0030 * (1 - (q[:, 0] / .075) ** 2)) for k, o, a in ((1, -.0050, 0), (.86, -.004, .0012), (.55, -.002, .0022), (.18, 0, .0026))]); f += [tuple(3 * 44 + i for i in range(44))]; f0 = f[0]; u = np.cross(L[f0[2]] - L[f0[0]], L[f0[3]] - L[f0[1]]) @ (L[f0[0]] - c); f = [x[::-1] for x in f[:-1]] + [f[-1]] if u < 0 else f; cp_ = f[-1]; u = np.cross(L[cp_[11]] - L[cp_[0]], L[cp_[22]] - L[cp_[0]]) @ (L[cp_[0]] - c); f[-1] = cp_ if u > 0 else cp_[::-1]; put(g, (L, f), ('#2f8f98', .08, .55), 'head')
    for s in (1, -1): # outriggers clamp the strap to the frame
        x = np.linspace(.064, .083, 4) * s; p = P(np.stack([x, x * 0], 1), [.0088, .0066, .0045, .0030]); r = unit(p - c); v_, f_, _ = ribbon(p, r, [.026, .028, .032, .034], .0034); put(g, (v_, f_), ('#222427', .45, 0), 'head')
if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('--quick', action='store_true'); A = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []); reset(); b = build(CAST['me_m']); g = Wardrobe('me', ssaa=1 if A.quick else 2)
    g.item('shoes_sneaker', sneaker, b, tint='top', tint0=[.6, .6, .6]); g.item('hands_wraps', H.wraps('#e6dfcc', '#bdb49c', '#8a7a62', lift=.0012, thick=.0016, nth=17, low=-.025), b); g.item('hands_gloves', gloves, b); g.item('acc_chain', C.chain(.63, .0017, .0084), b)
    g.item('acc_glasses', shades, b); g.item('acc_goggles', visor, b); g.item('acc_headband', C.headband('#c8402f', '#6e1f16', 0., .0080), b); g.save(A.quick)
