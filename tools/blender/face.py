# Per-fighter faces: soft symmetric handles on the low mesh, called from body.build(). Every weight is computed once on the
# un-shaped male head in bind pose (the female base has the same vertex order), so one handle means the same thing on every fighter.
# The skull above the hairline and behind the ears never moves, so hair and headgear fit whatever happens here.
import numpy as np
EYE = np.array([.0390, -.1153, 1.6637]); ER = .0147 # apex of the cornea; the white of the eye has .862 of that radius
# name: (centre, radius, displacement for +1) in mm on the left half; x is mirrored. Centres are relative to nothing: canonical bind coordinates × 1000.
H = {
 'bridge': ((0, -138, 1666), (11, 12, 13), (0, -1, 0)),        # + higher bridge
 'bridgeTop': ((0, -141, 1684), (16, 12, 10), (0, -1, 0)),
 'dorsum': ((0, -153, 1645), (9, 14, 11), (0, -1, 0)),         # hump or hollow half way down
 'bridgeW': ((11, -131, 1652), (7, 10, 15), (1, 0, 0)),
 'tipY': ((0, -163, 1622), (15, 16, 13), (0, -1, 0)),          # + projects
 'tipZ': ((0, -163, 1622), (15, 17, 13), (0, 0, 1)),           # + turned up
 'tipFat': ((8, -158, 1621), (8, 9, 8), (1, -.35, 0)),
 'alar': ((22, -143, 1616), (10, 12, 9), (1, .1, 0)),
 'alarZ': ((20, -143, 1614), (10, 12, 9), (0, 0, 1)),
 'canthus': ((19, -123, 1661), (7, 9, 9), (0, -1, 0)),         # fills the hollow beside the bridge
 'epi': ((26.5, -121, 1663), (5, 6, 4.5), (-.55, -.7, -.75)),   # inner fold over the corner of the eye
 'tilt': ((54, -114, 1662), (10, 12, 8), (0, 0, 1)),           # outer corner up
 'long': ((55, -113, 1662), (9, 12, 8), (1, .3, 0)),           # outer corner outwards
 'open': ((41, -124, 1669.5), (12.5, 13, 5), (0, 0, 1)),           # upper lid
 'openLow': ((41, -122, 1655.5), (12.5, 13, 4.5), (0, 0, -1)),
 'hood': ((44, -127, 1679), (19, 14, 6.5), (0, -1, -.45)),     # fold above the lid: full and low
 'bag': ((40, -125, 1645), (15, 10, 6), (0, -1, 0)),           # below the eye: + bags, - hollow
 'browY': ((30, -139, 1688), (25, 14, 9), (0, -1, 0)),
 'browZ': ((34, -136, 1688), (27, 18, 11), (0, 0, 1)),
 'browIn': ((13, -140, 1686), (12, 14, 9), (0, 0, 1)),
 'browOut': ((57, -122, 1688), (16, 18, 11), (0, 0, 1)),
 'temple': ((86, -70, 1690), (16, 38, 24), (1, 0, 0)),
 'cheekX': ((78, -78, 1636), (22, 36, 17), (1, 0, 0)),
 'cheekY': ((55, -117, 1636), (21, 22, 14), (.25, -1, .1)),
 'apple': ((40, -126, 1628), (15, 16, 14), (.1, -1, .15)),
 'hollow': ((62, -96, 1590), (18, 28, 18), (-.8, .75, 0)),       # + gaunt, - full
 'fat': ((62, -92, 1578), (24, 34, 24), (1, -.55, -.1)),
 'jowl': ((58, -70, 1545), (20, 30, 15), (.9, -.2, -.55)),
 'jawW': ((70, -20, 1558), (24, 40, 26), (1, 0, 0)),
 'jawZ': ((66, -20, 1548), (26, 34, 20), (0, 0, -1)),
 'jawEdge': ((50, -85, 1537), (22, 30, 11), (.8, -.3, -.6)),
 'chinY': ((0, -142, 1540), (24, 22, 17), (0, -1, 0)),
 'chinZ': ((0, -132, 1530), (30, 34, 17), (0, 0, -1)),
 'chinW': ((20, -130, 1537), (13, 20, 14), (1, 0, 0)),
 'under': ((0, -88, 1519), (42, 34, 18), (0, -.2, -1)),        # double chin
 'philtrum': ((0, -150, 1597), (12, 12, 7), (0, -1, 0)),
 'upLip': ((0, -152, 1588), (22, 12, 5.5), (0, -1, .55)),
 'upLipZ': ((0, -153, 1591), (22, 12, 5), (0, 0, 1)),
 'cupid': ((5, -153, 1592), (5, 9, 4), (0, -.4, 1)),
 'loLip': ((0, -151, 1571), (18, 12, 5.5), (0, -1, -.6)),
 'mouthW': ((31, -132, 1578), (12, 14, 11), (1, .25, 0)),
 'corner': ((30, -133, 1578), (11, 12, 7), (0, 0, 1)),
 'fold': ((37, -132, 1601), (9, 12, 15), (0, 1, 0)),           # nasolabial valley
 'muzzle': ((0, -145, 1582), (36, 24, 20), (0, -1, 0)),
 'foreY': ((0, -128, 1722), (50, 40, 18), (0, -1, 0)),
}
SCALES = {'lipS': ((0, -146, 1579), (34, 26, 15)), 'noseS': ((0, -143, 1632), (24, 26, 30)), 'noseW': ((0, -143, 1622), (28, 24, 17))}
# the CC0 scans are rather european: lower and wider bridge, flatter inner corners, fuller lid fold, cheekbones forward
ASIAN = dict(bridge=-2.4, bridgeTop=-.8, bridgeW=.8, dorsum=-.9, tipY=-1.6, tipFat=.6, alar=.7, canthus=1.7, epi=1.1, hood=1.3, tilt=.9, browY=-1.2, cheekX=1.0, cheekY=1.7, muzzle=.6, eyeS=1.10)
def ss(a, b, t): q = np.clip((t - a) / (b - a), 0, 1); return q * q * (3 - 2 * q)
_w = {}
def canonical():
    if 'c' not in _w: import body as B; W = B.heat_weights(); M, J = B.conform('m', 0.0); _w['c'] = B.apply(B.base('m')['lo_v'].astype(float), W, M); _w['sv'] = B.setverts(); _w['W'] = W; _w['e'] = B.neighbours()
    return _w['c'] * 1000, _w['sv'], _w['W']
def weight(c, r, side=0):
    k, _, _ = canonical(); x = np.abs(k[:, 0]) if not side else k[:, 0] * side; d = ((x - c[0]) / r[0]) ** 2 + ((k[:, 1] - c[1]) / r[1]) ** 2 + ((k[:, 2] - c[2]) / r[2]) ** 2; return np.exp(-d)
def at(v, p): k, _, _ = canonical(); return v[np.argmin(((k - np.asarray(p)) ** 2).sum(1))]
def face_mask():
    k, sv, W = canonical(); import body as B
    m = W[:, B.BI['head']] * (1 - ss(1722, 1752, k[:, 2])) * (1 - ss(-22, 26, k[:, 1])); n = W[:, B.BI['neck']] * (1 - ss(-40, 10, k[:, 1])) * ss(1440, 1500, k[:, 2]); return np.clip(m + n * .9, 0, 1)
def apply_face(v, eye, F, other=None):
    """v: shaped body (n,3) in metres, eye: {L,R: eyeball verts}, F: numbers for this fighter, other: same body with the head of the other sex (for blending) → v, eye, info"""
    k, sv, W = canonical(); v = v.copy(); m = face_mask(); P = dict(ASIAN); a = F.get('asian', 1); P = {q: (x if q == 'eyeS' else x * a) for q, x in P.items()}
    for q, x in F.items(): P[q] = x if q in ('eyeS', 'asian', 'mix', 'asym') or q in SCALES or q[:3] == 'eye' else P.get(q, 0) + x
    if other is not None and F.get('mix'):
        f = F['mix'] * m; f = f[:, None]; v = v * (1 - f) + other[0] * f; eye = {s: eye[s] * (1 - F['mix']) + other[1][s] * F['mix'] for s in eye}
    sg = np.sign(k[:, 0]); d = np.zeros_like(v)
    for n, (c, r, u) in H.items():
        if P.get(n): w = weight(c, r) * P[n] / 1000; d[:, 0] += w * u[0] * sg; d[:, 1] += w * u[1]; d[:, 2] += w * u[2]
    for n, s, x in F.get('asym', ()): c, r, u = H[n]; w = weight(c, r, s) * x / 1000; d[:, 0] += w * u[0] * s; d[:, 1] += w * u[1]; d[:, 2] += w * u[2]
    for n, (c, r) in SCALES.items():
        if n in P: q = np.asarray(P[n], float) - 1; q = q if q.ndim else np.full(3, q); w = weight(c, np.array(r) * 1.15); w = np.minimum(1, w * 1.35); d += (v - at(v, c)) * [1, 1, 1] * w[:, None] * q
    lp = weight((0, -146, 1579), (30, 26, 6.5)) * .0011 * F.get('seal', 1); up = np.zeros(len(v)); up[sv[7]] = -1; up[np.union1d(sv[8], sv[22])] = 1; up[(up == 0) & (k[:, 2] > 1579)] = -1; d[:, 2] += lp * up # lips meet
    # length and width of the face below the eyes
    if P.get('len'): d[:, 2] -= P['len'] / 1000 * ss(1650, 1545, k[:, 2])
    if P.get('wide'): d[:, 0] += v[:, 0] * P['wide'] * (1 - .6 * ss(1690, 1725, k[:, 2]))
    d *= m[:, None]
    for i in (4, 5): j = sv[i]; b = np.intersect1d(j, sv[17]); d[j] = d[b].mean(0) # ears stay rigid
    info = {}; lid0 = {}
    for s, g in (('L', 1), ('R', -1)):
        c = eye[s].mean(0); r = np.linalg.norm(eye[s] - c, axis=1).max(); sc = P['eyeS']; sh = np.array([g * P.get('eyeX', 0), -P.get('eyeY', 0), P.get('eyeZ', 0)]) / 1000
        q = np.linalg.norm((k - np.array([g * EYE[0], EYE[1], EYE[2]]) * 1000) * [1, 1, 1.12], axis=1) / (ER * 1000); w = (1 - ss(1.2, 2.7, q)) * (k[:, 1] < -70); lid0[s] = (w, c, r, np.linalg.norm(v - c, axis=1) / r)
        d += (w * m)[:, None] * ((v - c) * (sc - 1) + sh); eye[s] = c + sh + (eye[s] - c) * sc; info[s] = (c + sh, r * sc)
    lids = np.zeros(len(v)); [np.maximum(lids, 1 - ss(1.15, 1.6, lid0[s][3]), out=lids) for s in 'LR']; import body as B; d = B.smooth(d, _w['e'], 4, .5, m * (1 - lids) * (1 - np.isin(np.arange(len(v)), np.concatenate([sv[i] for i in (4, 5, 7, 8)])))); n = v + d
    for s in 'LR': # lids keep their distance from the ball whatever moved them
        w, c, r, q0 = lid0[s]; j = np.where((q0 < 1.25) & (k[:, 1] < -90))[0]; C, R = info[s]; x = n[j] - C; l = np.linalg.norm(x, axis=1); f = 1 - ss(1.0, 1.25, q0[j]); n[j] = C + x * (1 + f * (np.maximum(q0[j], .860) * R / l - 1))[:, None]
    return n, eye, info
