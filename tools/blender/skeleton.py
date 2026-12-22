# Game skeleton in Blender axes (x, -z_game, y_game) plus the extra finger bones the Blender-built fighters use.
import numpy as np
Q = 2 ** -.5; UA, FA, K1, K2 = .28, .26, .085, .038
def g2b(p): return np.array([p[0], -p[2], p[1]], float)
CORE = ['hips', 'spine', 'chest', 'neck', 'head'] + [b + s for s in 'LR' for b in ('clav', 'uarm', 'farm', 'hand', 'fin1', 'fin2')] + [b + s for s in 'LR' for b in ('thigh', 'shin', 'foot', 'toe')]
FING = ['thb', 'idx', 'mid', 'rng', 'lit']
EXTRA = [f'{f}{i}{s}' for s in 'LR' for f in FING for i in (1, 2, 3)]
BONES = CORE + EXTRA; BI = {b: i for i, b in enumerate(BONES)}
PARENT = {'spine': 'hips', 'chest': 'spine', 'neck': 'chest', 'head': 'neck'}
for s in 'LR':
    PARENT.update({'clav' + s: 'chest', 'uarm' + s: 'clav' + s, 'farm' + s: 'uarm' + s, 'hand' + s: 'farm' + s, 'fin1' + s: 'hand' + s, 'fin2' + s: 'fin1' + s, 'thigh' + s: 'hips', 'shin' + s: 'thigh' + s, 'foot' + s: 'shin' + s, 'toe' + s: 'foot' + s})
    for f in FING: PARENT.update({f'{f}1{s}': 'hand' + s, f'{f}2{s}': f'{f}1{s}', f'{f}3{s}': f'{f}2{s}'})
def rest(shoulder=0.0):
    """joint positions of the game skeleton; shoulder = lateral shift of the arms (narrower frames use a negative value)"""
    J = {'hips': (0, .96, 0), 'spine': (0, 1.08, 0), 'chest': (0, 1.24, -.01), 'neck': (0, 1.47, -.02), 'head': (0, 1.565, 0)}
    for s, g in (('L', 1), ('R', -1)):
        al = lambda t: (g * (.19 + shoulder + Q * t), 1.42 - Q * t, -.015)
        J.update({'clav' + s: (g * .04, 1.42, 0), 'uarm' + s: al(0), 'farm' + s: al(UA), 'hand' + s: al(UA + FA), 'fin1' + s: al(UA + FA + K1), 'fin2' + s: al(UA + FA + K1 + K2), 'thigh' + s: (g * .095, .93, 0), 'shin' + s: (g * .122, .5, .005), 'foot' + s: (g * .145, .085, -.01), 'toe' + s: (g * .145, .03, .11)})
    return {k: g2b(v) for k, v in J.items()}

# --- twist of upper arms and thighs, the same as src/engine/twist.js
LIMBS = [('uarmL', 'farmL'), ('uarmR', 'farmR'), ('thighL', 'shinL'), ('thighR', 'shinR')]; TURNS = 3
def spread_twist(W, P, J):
    """weights (n × bones) of points P in the bind pose → n × (bones + 12): what hangs on an upper arm or thigh is handed out along its length, from bones without the twist to the limb itself"""
    W = W.copy(); X = np.zeros((len(W), len(LIMBS) * TURNS)); i = np.arange(len(W))
    for k, (a, b) in enumerate(LIMBS):
        p = np.asarray(J[a], float); d = np.asarray(J[b], float) - p; t = TURNS * np.clip(((P - p) @ d / (d @ d) - .08) / .84, 0, 1); r = np.minimum(TURNS - 1, np.floor(t)).astype(int); w = W[:, BI[a]].copy(); W[:, BI[a]] = 0
        X[i, k * TURNS + r] += w * (1 + r - t); l = r + 1 == TURNS; W[i[l], BI[a]] += (w * (t - r))[l]; X[i[~l], k * TURNS + r[~l] + 1] += (w * (t - r))[~l]
    return np.concatenate([W, X], 1)
def twist_bones(M, J):
    """skin matrices of all bones (bones × 3 × 4) → the 12 more that go with spread_twist()"""
    out = []
    for a, b in LIMBS:
        R0 = M[BI[PARENT[a]], :, :3]; R = M[BI[a], :, :3]; o = np.asarray(J[a], float); at = R @ o + M[BI[a], :, 3]; x = np.asarray(J[b], float) - o; x /= np.linalg.norm(x); L = R0.T @ R # rotation of the limb against its parent
        q = np.array([L[2, 1] - L[1, 2], L[0, 2] - L[2, 0], L[1, 0] - L[0, 1], 1 + np.trace(L)]) # quaternion (not normalised; good unless it is a turn of exactly 180 degrees)
        if q @ q < 1e-6: e, v = np.linalg.eigh(L + L.T); q = np.append(v[:, 2], 0.)
        t = 2 * np.arctan2(q[:3] @ x, q[3]); t -= 2 * np.pi * np.round(t / (2 * np.pi)); K = np.array([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]])
        for k in range(TURNS): u = t * (k / TURNS - 1); Q = R @ (np.eye(3) + np.sin(u) * K + (1 - np.cos(u)) * K @ K); out.append(np.concatenate([Q, (at - Q @ o)[:, None]], 1))
    return np.stack(out)
