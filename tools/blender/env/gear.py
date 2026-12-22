"""What fighters pick up and hit with: plastic stool, bamboo broom, wok. Packed like a small arena without a place: blender -b --factory-startup -P gear.py -- --out assets/env
look.py --module gear --names the_stool,the_broom,the_wok shows them. Every weapon stands on its grip: origin where the fist closes, z along the weapon away from the hand, -y its face (opening of the wok). src/world/env.js lights them like the fighters; the light baked here (even, from everywhere) only darkens hollows."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from props_street import stool, turn, weld, dirt, hexk, rng, TAU
def the_stool():
    o = stool('#c8392c')[0]; o.data.transform(Matrix.Rotation(rad(45), 4, 'Z')); o.data.transform(Matrix.Translation((0, .148, -.1))); return o # held by one leg, seat away from the hand, the rest of it on the side of the fingers
def the_broom():
    r = rng(4); L = []; R = .0115; z0, z1 = -.24, .68; node = [-.24, -.05, .16, .38, .62]
    prof = [(0, z0), (R * .9, z0), (R, z0 + .004)]
    for a, b in zip(node[1:], node[2:] + [9]): prof += [(R, a - .007), (R * 1.24, a - .002), (R * 1.24, a + .002), (R * .98, a + .007)]
    pole = turn(prof + [(R, z1), (0, z1)], 9, m='wood:#d9bd7c', angle=50); shade(pole, lambda p: np.where(np.abs(p[:, 2, None] - np.array(node[1:])).min(1) < .004, .42, 1) * (.86 + .14 * np.clip((p[:, 2] + .24) / .5, 0, 1))); L.append(pole)
    for i in range(96): # twigs: tied close together, then spreading into a flat fan
        a = i * 2.39996; q = ((i + .5) / 96) ** .62; u, v = q * math.cos(a), q * math.sin(a); ln = .5 + .1 * r.random() - .1 * abs(u); k = r.normal(size=3) * .012
        P = [(u * .02, v * .018, .5), (u * .034, v * .026, .64), (u * .11 + k[0], v * .05 + k[1], .64 + ln * .5), (u * .215 + k[0] * 2.4, v * .075 + k[1] * 2, .64 + ln)]; c = hexk(['#c2a264', '#b18c50', '#93713c', '#d2b57c'][int(r.integers(4))], r.uniform(.8, 1)); L.append(tube(P, .0021, 3, 'wood:' + c))
        for t in r.uniform(.25, .9, 3): # side sprigs
            p = np.array(P[2]) * (1 - t) + np.array(P[3]) * t; d = np.array((u * .5 + r.normal() * .5, v * .4 + r.normal() * .35, 1.6)); L.append(tube([tuple(p), tuple(p + d / np.linalg.norm(d) * r.uniform(.07, .13))], .0014, 3, 'wood:' + c, caps=False))
    L.append(turn([(0, .5), (.021, .5), (.026, .56), (.029, .63), (.024, .7), (0, .78)], 12, m='wood:#6b4c26')) # so that nobody looks through the tie
    for z, w in ((.525, .0225), (.575, .0265), (.628, .031)): L += [turn([(w, z - .008), (w + .0035, z - .006), (w + .0035, z + .006), (w, z + .008)], 14, m='plastic:#b8322a')]
    o = weld(L, 'broom'); q = o.data; n = len(q.vertices); co = np.empty(n * 3, np.float32); q.vertices.foreach_get('co', co); co = co.reshape(-1, 3); f = np.clip((co[:, 2] - .64) / .3, 0, 1); co[:, 1] *= 1 - .35 * f; q.vertices.foreach_set('co', co.reshape(-1)); return o
def the_wok():
    R, D, y = .185, .082, .372; n = 44; P = [(R * math.sin(t) / math.sin(1.12), D * (1 - (1 - math.cos(t)) / (1 - math.cos(1.12)))) for t in np.linspace(0, 1.12, 11)] # inside, from the middle to the rim, as depth below the rim
    inn = [(max(r, 0), -d) for r, d in P]; out = [(r * 1.012 + (.0016 if r else 0), -d - .0022) for r, d in P[::-1]]; rim = [(R + .002, .0006), (R + .0052, .0004), (R + .0066, -.0022), (R + .005, -.0046)]
    pan = turn((inn + rim + out[1:])[::-1], n, m='steel:#8f9297', angle=50)
    def worn(p):
        r = np.hypot(p[:, 0], p[:, 1]) / R; inside = p[:, 2] > np.interp(r * R, [q[0] for q in P], [-q[1] for q in P]) - .001; t = np.arctan2(p[:, 1], p[:, 0]); k = .3 + .06 * np.sin(9 * t + 5 * r) + .05 * np.sin(23 * r); k += inside * (.06 + (.42 + .1 * np.sin(7 * t + 9 * r)) * np.exp(-((r - .1) / .42) ** 2)) + .6 * np.exp(-((r - 1.01) / .025) ** 2); return np.clip(k, 0, 1)
    shade(pan, worn); L = [pan]
    L += [place(cyl(.0034, .004, 8, m='steel:#8a8d90', bevel=.001), (s * .013, -R + .013, -.012), (-62, 0, 0)) for s in (-1, 1)]
    ear = tube([(-.032, R - .006, -.006), (-.036, R + .02, .004), (-.02, R + .036, .01), (.02, R + .036, .01), (.036, R + .02, .004), (.032, R - .006, -.006)], .0045, 7, 'steel:#4c4f52', round_=.012); L.append(ear)
    h = [turn([(0, .06), (.0185, .06), (.0165, .1), (.0125, .18), (.0145, .2), (0, .2)], 12, m='steel:#5a5d60'), turn([(0, -.085), (.0125, -.085), (.0165, -.08), (.0172, -.04), (.0148, .02), (.0172, .066), (0, .066)], 14, m='wood:#8a5a30'), turn([(.004, -.0885), (.0075, -.0885), (.0075, -.0845), (.004, -.0845)], 8, m='steel:#9a9da0')]
    pan = weld(L, 'pan'); pan.data.transform(Matrix.Translation((0, -.012, y)) @ Matrix.Rotation(rad(90), 4, 'X')) # opening to -y, bottom to +y; the handle meets it at the rim
    return weld([pan] + h, 'wok')
if __name__ == '__main__':
    begin('gear', amb=('#ffffff', 1), key=['#ffffff', 0, [1, 6, 1]])
    for i, fn in enumerate((the_stool, the_broom, the_wok)): o = fn(); o.location = (i * 3, 0, 3); tag(o, role='prop', seg=i, mode='vert')
    finish()
