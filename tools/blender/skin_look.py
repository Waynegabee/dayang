# Painted look of each fighter's skin (used by skin_tex.py). Points are (x, z) in mm on the un-shaped head, see face.py; colours are sRGB.
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skeleton import BONES, BI
ids = lambda *p: [BI[b] for b in BONES if b.endswith('L') and b.startswith(p)]
HAND = ids('hand', 'thb', 'idx', 'mid', 'rng', 'lit'); ARM = ids('uarm', 'farm'); CLAV = ids('clav'); NIPPLE = (103, -118, 1252)
def tones(): import cast; return {k: c['tone'] for k, c in cast.CAST.items()}
# lines: (points, width mm, depth mm[, side])
FORE = [([(-34, 1719), (-12, 1716), (12, 1716), (34, 1719)], 1.3), ([(-38, 1731), (-12, 1728), (12, 1728), (38, 1731)], 1.3), ([(-30, 1708), (-10, 1705), (10, 1705), (30, 1708)], 1.2)]
def forehead(d): return [(p, w, d * k, 1) for (p, w), k in zip(FORE, (1, .8, .6))]
def crow(d): return [([(58, 1664), (65, 1668), (72, 1674)], .8, d), ([(59, 1661), (67, 1661), (75, 1662)], .8, d), ([(57, 1657), (64, 1653), (71, 1650)], .8, d * .8)]
def nasolabial(d, w=1.7): return [([(24, 1619), (29.5, 1609), (34.5, 1596), (37, 1583), (37, 1576)], w * 1.35, d * 1.2)]
def frown(d): return [([(8, 1680), (6.5, 1688), (7, 1698)], 1.7, d)]
def bags(d): return [([(22, 1654), (32, 1645), (44, 1643), (54, 1650)], 1.2, d)]
def marion(d): return [([(33, 1575), (36, 1566), (36, 1555)], 1.3, d)]
BLACK = '#1b1412'
LOOK = {
 'tuna': dict(cut=.20, tone='#bb835f', sun=.55, flush=1.15, sallow=.5, oil=.9, pores=1.5, tired=.5, moles=5, age=45, lip='#8f5547', lip_k=.55, liner=.55, liner_k=.45, low_k=.2,
   brow=dict(p=[(9, 1684), (28, 1690), (48, 1691), (64, 1683)], w=[4.6, 5.4, 4.6, 1.8], c=BLACK, n=430, len=8, k=.95, hw=.27, fill=.62), stubble=dict(k=1.05), scalp=dict(k=.85), nipple=1,
   lines=forehead(.45) + crow(.5) + nasolabial(.62, 2.0) + bags(.4) + frown(.35), tattoo='sea', grease_body=None),
 'scale': dict(tone='#cb946b', flush=.9, sallow=.4, oil=.35, pores=.7, tired=.3, moles=1, mole=(27, 1566), age=41, lip='#8e4034', lip_k=.80, lip_r=.50, liner=1.0, liner_k=.88, wing=5.5, low_k=.42, shadow=(.80, .64, .58), shadow_k=.7,
   brow=dict(p=[(11, 1685), (28, 1688.5), (47, 1694), (66, 1687)], w=[3.3, 4.2, 3.3, 1.0], c='#2c201a', n=380, len=6.4, k=.78, hw=.22, fill=.5, lean=.62), scalp=dict(k=.95, soft=4),
   lines=crow(.16) + nasolabial(.26, 2.2)),
 'wrench': dict(cut=.34, tone='#c08c67', sun=.3, flush=1.0, sallow=.6, oil=.8, pores=1.15, tired=.45, moles=3, age=28, lip='#99614f', lip_k=.5, liner=.6, liner_k=.55, low_k=.25,
   brow=dict(p=[(11, 1682), (28, 1688), (47, 1693), (64, 1686)], w=[3.8, 4.3, 3.5, 1.2], c='#1a1311', n=370, len=7, k=.95, hw=.25, fill=.6, gap=(42.5, 47.5)), stubble=dict(k=.8), scalp=dict(k=.95),
   scar=[[(41, 1712), (43.5, 1700), (46, 1687), (48, 1677)], [(51, 1649), (54, 1636), (55, 1622), (53, 1609)]], lines=nasolabial(.22) + frown(.16), tattoo='gears',
   grease=[((-50, -112, 1624), (21, 30, 12), .66), ((-24, -134, 1716), (24, 26, 9), .5), ((40, -100, 1546), (20, 30, 11), .5)], grease_body=[('farmL', (30, -30, -60), (34, 40, 60), .55), ('handL', (0, -10, -30), (30, 40, 40), .6), ('uarmL', (0, -50, 0), (26, 40, 40), .4)]),
 'ice': dict(cut=.42, tone='#d3a17e', flush=.55, sallow=.25, oil=.45, pores=.75, tired=.5, moles=2, age=24, iris=(.13, .20, .25), lip='#b37468', lip_k=.6, liner=.65, liner_k=.6, low_k=.28,
   brow=dict(p=[(11, 1686), (30, 1689), (48, 1690), (65, 1686)], w=[3.2, 3.7, 3.2, 1.1], c='#4d3c2a', n=350, len=6.5, k=.85, hw=.24, fill=.55), stubble=dict(k=.12), scalp=dict(c='#6d5a40', k=.50, soft=6, grain=.9), nipple=1, lines=()),
 'basil': dict(tone='#dba780', flush=1.45, sallow=.1, oil=.3, pores=.45, tired=.12, moles=0, mole=(-44, 1630), freckles=.45, age=21, lip='#c4554d', lip_k=.80, lip_r=.38, liner=.95, liner_k=.88, wing=3.6, low_k=.34, shadow=(.95, .72, .62), shadow_k=.6,
   brow=dict(p=[(12, 1688.5), (30, 1690.5), (46, 1692), (62, 1688)], w=[3.4, 4.3, 3.6, 1.3], c='#4b362b', n=380, len=6.4, k=.74, hw=.23, fill=.46, lean=.6), scalp=dict(k=.95, soft=4), lines=()),
 'lucky': dict(tone='#c18a62', flush=1.2, sallow=.7, oil=1.2, pores=1.1, tired=.55, moles=2, mole=(34, 1561), age=38, lip='#a05f52', lip_k=.6, liner=.6, liner_k=.5, low_k=.25,
   brow=dict(p=[(12, 1683), (29, 1690), (47, 1696), (63, 1690)], w=[3.0, 3.4, 2.6, .8], c='#17110f', n=310, len=6, k=.9, hw=.24, fill=.6), stubble=dict(k=.32), scalp=dict(k=.95, recess=6), nipple=1,
   lines=crow(.32) + nasolabial(.45, 2.0) + bags(.32) + forehead(.18)),
 'drum': dict(cut=.40, tone='#ab7551', sun=.4, flush=.95, sallow=.4, oil=1.0, pores=1.3, tired=.4, moles=2, age=35, lip='#85503f', lip_k=.5, liner=.65, liner_k=.55, low_k=.25,
   brow=dict(p=[(8, 1682), (27, 1687), (47, 1691), (64, 1684)], w=[4.6, 5.4, 4.4, 1.5], c='#130e0c', n=440, len=7.5, k=1, hw=.28, fill=.66), stubble=dict(k=1.25), scalp=dict(k=.62, soft=4, grain=.9), nipple=1,
   lines=forehead(.28) + nasolabial(.36) + frown(.42) + crow(.2), tattoo='storm'),
 'landlord': dict(tone='#cb9a78', flush=.8, sallow=.8, oil=.4, pores=1.0, tired=.8, moles=4, age=56, lip='#96645a', lip_k=.5, liner=.5, liner_k=.42, low_k=.2, iris=(.075, .045, .03),
   brow=dict(p=[(10, 1684), (29, 1690), (48, 1696), (66, 1688)], w=[3.4, 4.0, 3.0, 1.0], c='#77716b', n=360, len=7.5, k=.85, hw=.25, fill=.5), stubble=dict(k=.28, c='#6e6a66'), scalp=dict(c='#8d8a87', k=.55, recess=9), nipple=1,
   lines=forehead(.55) + crow(.55) + nasolabial(.95, 1.9) + bags(.5) + frown(.45) + marion(.35)),
 # the custom fighter: tinted by the game (alpha of the colour textures), clean scalp, brows only as shading under the brow cards; 'plain' = smooth skin without sculpted detail
 'me_m': dict(cut=.12, mask=1, spots=0, flush=.8, sallow=.3, oil=.4, pores=.8, tired=.3, moles=0, age=25, lip='#b0675a', lip_k=.55, liner=.6, liner_k=.5, low_k=.2,
   brow=dict(p=[(11, 1687), (29, 1689.5), (47, 1690.5), (65, 1686)], w=[4.0, 4.9, 4.3, 1.5], c='#1d1613', n=300, len=6.8, k=.6, hw=.24, fill=.40, lean=.7), stubble=dict(k=.10), scalp=dict(k=0),
   plain=[((0, -70, 905), (120, 130, 95))], lines=()),
 'me_f': dict(cut=.05, mask=1, spots=0, flush=1.0, sallow=.2, oil=.25, pores=.5, tired=.18, moles=0, age=25, lip='#b8655a', lip_k=.60, lip_r=.48, liner=.65, liner_k=.55, wing=0, low_k=.2, shadow=(.92, .83, .80), shadow_k=.4,
   brow=dict(p=[(12, 1687), (29, 1689.5), (46, 1692.5), (63, 1687.5)], w=[3.0, 3.9, 3.2, 1.0], c='#241a16', n=300, len=6.2, k=.55, hw=.22, fill=.36, lean=.62), scalp=dict(k=0),
   plain=[((95, -110, 1250), (95, 90, 90)), ((0, -70, 905), (120, 130, 95))], lines=()),
}
# ---- tattoos: t = mm along the arm from the shoulder joint, an = angle round it (0 = outside), r = radius → alpha, colour
INK = np.array([.045, .065, .075])
def scales(t, an, h, n, F, seed=0):
    """overlapping scales with the tips towards the hand → distance to own edge, position inside (0 root … 1 tip), sideways, random"""
    a = an / (2 * np.pi) * n; best = np.full(len(t), 9.); v = np.zeros(len(t)); s = np.zeros(len(t)); rnd = np.zeros(len(t)); done = np.zeros(len(t), bool); k0 = np.floor(t / h).astype(int)
    for d in (-2, -1, 0):
        k = k0 + d; u = a + .5 * (k % 2); c = np.floor(u); q = (u - c - .5) * 2; e = k * h + h * (.95 + 1.05 * np.sqrt(np.clip(1 - np.abs(q) ** 2.2, 0, 1))); m = ~done & (t < e); best[m] = np.minimum(e - t, 9)[m]; best[m] = np.minimum(best[m], ((1 - np.abs(q[m])) * h * .8) + (t[m] < k[m] * h + h * .95) * 0); v[m] = ((t - k * h) / (2 * h))[m]; s[m] = q[m]; i = (c % n + k * 57 + seed * 131).astype(int); rnd[m] = (((i * 7919 + 13) * 104729 % 10007) / 10007.)[m]; done |= m
    return best, np.clip(v, 0, 1), s, rnd
def bandwave(t, an, t0, n, R, F):
    """three concentric arcs per wave, a cuff round the arm"""
    u = an / (2 * np.pi) * n; q = (u - np.floor(u) - .5) * 2; d = np.hypot(q * R, t - t0 - R * .75); return d
def sea(t, an, r, La, K, F):
    ss, fbm = F['ss'], F['noise']; d, v, s, rn = scales(t + 155, an, 15.5, 13, F); big = fbm(np.stack([t / 62, np.cos(an) * 1.6, np.sin(an) * 1.6], 1), 2, 5); red = ss(.55, .62, big + (rn - .5) * .10); teal = np.array([.055, .27, .31]); crim = np.array([.46, .115, .085]); base = teal + (crim - teal) * red[:, None]
    line = ss(1.7, .7, d); ray = .5 + .5 * np.cos(s * 9); tip = ss(.45, 1, v); al = .86 - .52 * tip - .12 * ray * (1 - tip) + (rn - .5) * .16; glow = ss(3.6, 2.2, d) * (1 - line); al = al * (1 - glow * .65); c = base * (.75 + .5 * tip)[:, None]; al = np.maximum(al, line * .97); c = c * (1 - line[:, None]) + INK * line[:, None]
    top = np.full(len(t), -200.); bot = La - 78; m = ss(top - 1, top + 1, t) * ss(bot + 1, bot - 1, t); al *= m
    w = bandwave(t, an, bot + 2, 7, 21, F); inb = ss(bot - .5, bot + .5, t) * ss(bot + 36, bot + 35, t); arcs = np.clip(ss(1.5, .7, np.abs(w - 20)) + ss(1.4, .6, np.abs(w - 14.5)) + ss(1.3, .6, np.abs(w - 9.5)) + ss(4.6, 3.8, w), 0, 1) * (w < 21.5); wash = np.clip(.62 - .02 * w, .15, .6); al = np.maximum(al, inb * np.maximum(arcs * .95, wash)); wc = np.where(arcs[:, None] > .4, INK, teal * 1.25); c = np.where((inb > .5)[:, None], wc, c)
    for b in (top, bot, bot + 36.5): l = ss(1.9, 1.1, np.abs(t - b)); al = np.maximum(al, l * .97); c = c * (1 - l[:, None]) + INK * l[:, None]
    return al, c
def storm(t, an, r, La, K, F):
    ss, fbm = F['ss'], F['noise']; d, v, s, rn = scales(t + 148, an, 18.5, 11, F, 3); warp = fbm(np.stack([t / 30, np.cos(an) * 2, np.sin(an) * 2], 1), 2, 9); swirl = np.sin(an * 2 + t / 44 + warp * 3.0); flame = ss(.42, .52, swirl) ; edge = ss(.16, .06, np.abs(swirl - .47)); teal = np.array([.03, .165, .20]); crim = np.array([.50, .095, .065])
    line = ss(2.1, .9, d); tip = ss(.4, 1, v); al = .92 - .42 * tip; c = np.tile(teal, (len(t), 1)) * (.8 + .7 * tip)[:, None]; rim = ss(4.4, 3.0, d) * (1 - line); al = al * (1 - rim * .5); hot = rn > .86; c = np.where(hot[:, None], crim * .9, c); al = np.maximum(al, line); c = c * (1 - line[:, None]) + INK * .8 * line[:, None]
    lick = .5 + .5 * np.sin(swirl * 16 + warp * 4); fc = crim * (.75 + .45 * lick)[:, None] + np.array([.10, .10, .02]) * (lick ** 3)[:, None]; al = al * (1 - flame) + flame * (.55 + .35 * lick); c = c * (1 - flame[:, None]) + fc * flame[:, None]; al = np.maximum(al, edge * .97); c = c * (1 - edge[:, None]) + INK * .8 * edge[:, None]
    top = np.full(len(t), -200.); bot = La - 62 + 9 * np.abs(np.sin(an * 4)); m = ss(top - 1, top + 1, t) * ss(bot + 1, bot - 1, t); al *= m
    for b in (top, bot): l = ss(2.6, 1.7, np.abs(t - b)); al = np.maximum(al, l * .97); c = c * (1 - l[:, None]) + INK * l[:, None]
    return al, c
GEARS = [(2, .15, 46, 16, 5), (74, 1.25, 30, 12, 4), (78, -.95, 33, 13, 0), (134, .12, 40, 15, 6), (188, 1.5, 21, 9, 0), (182, -1.2, 25, 10, 3), (246, .3, 34, 13, 5), (300, -1.1, 24, 10, 4), (306, 1.35, 27, 11, 3), (362, .1, 31, 12, 6), (412, 1.7, 18, 8, 0), (408, -1.4, 20, 9, 0), (150, 2.9, 30, 12, 4), (52, 2.8, 26, 10, 3), (268, 2.8, 27, 11, 5), (350, 2.9, 22, 9, 0)]
def gears(t, an, r, La, K, F):
    ss, fbm = F['ss'], F['noise']; al = np.zeros(len(t)); c = np.tile(INK, (len(t), 1)); rs = 26 + 26 * ss(420, 0, t); o = np.array([.60, .24, .07]); al = np.maximum(al, .30 * ss(.35, .6, fbm(np.stack([t / 20, np.cos(an) * 3, np.sin(an) * 3], 1), 2, 3)) * ss(-50, -20, t) * ss(440, 400, t))
    for i, (t0, a0, R, n, sp) in enumerate(GEARS):
        dy = ((an - a0 + np.pi) % (2 * np.pi) - np.pi) * rs; dx = t - t0; p = np.hypot(dx, dy); f = np.arctan2(dy, dx) + i; to = np.clip(np.sin(f * n) * 2.2, -1, 1) * .5 + .5; ed = R * (.86 + .14 * to) - p; body = ss(-.6, .4, ed); ln = ss(1.9, 1.0, np.abs(ed - .6)); ring = ss(1.5, .8, np.abs(p - R * .70)); hub = ss(1.6, .9, np.abs(p - R * .24)); core = ss(R * .13 + .5, R * .13 - .5, p); sh = .72 - .34 * ss(-.8, .8, np.sin(f - .9)) + .06 * np.sin((dx + dy) * 1.5); hole = np.zeros(len(t))
        if sp: q = np.abs((f * sp / (2 * np.pi)) % 1 - .5) * 2 * np.pi / sp * p; w = ss(R * .30, R * .34, p) * ss(R * .64, R * .60, p) * ss(R * .07, R * .11, q); hole = w; ln = np.maximum(ln, ss(1.6, .8, np.abs(q - R * .09)) * (p > R * .3) * (p < R * .64))
        a = np.clip(np.maximum(sh * (1 - hole * .85), np.maximum.reduce([ln, ring, hub, core]) * .96), 0, 1) * body; hot = i in (3, 8, 11); cc = np.where(((p < R * .24) & (p > R * .13) | (hot & (p > R * .72) & (ln < .4)))[:, None], o, INK); halo = ss(-3.6, -2.2, ed) * (1 - body); al = al * (1 - np.maximum(body, halo)) + a; c = c * (1 - body[:, None]) + cc * body[:, None]
    return np.clip(al, 0, 1) * ss(-62, -58, t), c
TATTOO = dict(sea=sea, storm=storm, gears=gears)
