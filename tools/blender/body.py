# Fits the CC0 base body to the game skeleton (bind pose), then shapes it per fighter.
import bpy, os, sys, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from util import *; from skeleton import *
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); SRC = os.path.join(ROOT, 'blender_src')
SC = {'m': 1.05, 'f': 1.07}; YS = .025; HAND = 1.12; HEAD = 1.13
JB = {'m': dict(sh=(.163, .004, 1.348), el=(.294, 0, 1.090), wr=(.376, -.063, .882), hp=(.092, -.012, .878), kn=(.139, .010, .448), an=(.172, .050, .078), to=(.222, -.045, .020)),
      'f': dict(sh=(.140, .010, 1.325), el=(.237, .026, 1.064), wr=(.343, -.025, .865), hp=(.094, -.004, .872), kn=(.109, .004, .453), an=(.120, .036, .086), to=(.150, -.060, .024))}
RING = {'thb': (9, 80, 81, 82), 'idx': (9, 76, 77, 78), 'mid': (9, 72, 73, 74), 'rng': (9, 68, 69, 70), 'lit': (9, 64, 65, 66)}
_c = {}
def base(t):
    if t not in _c: _c[t] = dict(np.load(os.path.join(SRC, f'base_{t}.npz')))
    return _c[t]
def setverts(t='m'):
    d = base(t); fi = np.repeat(np.arange(len(d['lo_l'])), d['lo_l']); return {i: np.unique(d['lo_f'][d['lo_s'][fi] == i]) for i in np.unique(d['lo_s'])}
def neighbours():
    d = base('m'); st = np.r_[0, np.cumsum(d['lo_l'])[:-1]]; F = d['lo_f']; nx = np.arange(len(F)) + 1; en = np.cumsum(d['lo_l']) - 1; nx[en] = st
    e = np.unique(np.sort(np.stack([F, F[nx]], 1), 1), axis=0); return e
def smooth(x, e, it=10, lam=.5, mask=None):
    n = len(x); x = np.asarray(x, float).copy(); deg = np.bincount(e.ravel(), minlength=n).astype(float)
    for _ in range(it):
        a = np.zeros_like(x); np.add.at(a, e[:, 0], x[e[:, 1]]); np.add.at(a, e[:, 1], x[e[:, 0]]); d = (a.T / deg).T - x
        x += lam * (d if mask is None else (d.T * mask).T)
    return x
def base_joints(t):
    """joints in the untouched base mesh"""
    d = base(t); v = d['lo_v'].astype(float); sv = setverts(t); j = JB[t]; k = SC[t]; R = rest(); J = {}
    for b in ('hips', 'spine', 'chest', 'neck', 'head'): J[b] = R[b] / k - [0, YS, 0]
    for s, g in (('L', 1), ('R', -1)):
        m = lambda p: np.array([g * p[0], p[1], p[2]])
        J.update({'clav' + s: R['clav' + s] / k - [0, YS, 0], 'uarm' + s: m(j['sh']), 'farm' + s: m(j['el']), 'hand' + s: m(j['wr']), 'thigh' + s: m(j['hp']), 'shin' + s: m(j['kn']), 'foot' + s: m(j['an']), 'toe' + s: m(j['to'])})
        for f, r in RING.items():
            for i in range(3): J[f'{f}{i+1}{s}'] = m(v[np.intersect1d(sv[r[i]], sv[r[i + 1]])].mean(0))
    return J
TIP = {'thb': 83, 'idx': 79, 'mid': 75, 'rng': 71, 'lit': 67}
def heat_weights():
    """bone-heat weights on the male base (vertex order is shared with the female one), cached"""
    p = os.path.join(SRC, 'weights.npy')
    if os.path.exists(p): return np.load(p)
    J = base_joints('m'); d = base('m'); v = d['lo_v']; sv = setverts('m'); o = mesh_obj('hw', v * 10, d['lo_f'], d['lo_l'])
    ar = bpy.data.armatures.new('a'); ao = bpy.data.objects.new('a', ar); bpy.context.scene.collection.objects.link(ao); bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='EDIT')
    tail = {'hips': J['spine'], 'spine': J['chest'], 'chest': J['neck'], 'neck': J['head'], 'head': J['head'] + [0, -.02, .17]}
    for s in 'LR':
        tail.update({'clav' + s: J['uarm' + s], 'uarm' + s: J['farm' + s], 'farm' + s: J['hand' + s], 'hand' + s: J['mid1' + s], 'thigh' + s: J['shin' + s], 'shin' + s: J['foot' + s], 'foot' + s: J['toe' + s], 'toe' + s: J['toe' + s] + (J['toe' + s] - J['foot' + s]) * .5})
        for f in FING:
            tip = v[sv[TIP[f]]].mean(0).astype(float); tip[0] = abs(tip[0]) * (1 if s == 'L' else -1); tail.update({f'{f}1{s}': J[f'{f}2{s}'], f'{f}2{s}': J[f'{f}3{s}'], f'{f}3{s}': tip})
    names = [b for b in BONES if b[:4] not in ('fin1', 'fin2')]
    for b in names: e = ar.edit_bones.new(b); e.head = J[b] * 10; e.tail = np.asarray(tail[b]) * 10
    for b in names:
        if b in PARENT: ar.edit_bones[b].parent = ar.edit_bones[PARENT[b]]
    bpy.ops.object.mode_set(mode='OBJECT'); o.select_set(True); ao.select_set(True); bpy.context.view_layer.objects.active = ao; bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    W = np.zeros((len(v), len(BONES)))
    for x in o.data.vertices:
        for g in x.groups: W[x.index, BI[o.vertex_groups[g.group].name]] = g.weight
    e = neighbours(); bad = W.sum(1) < 1e-4; print('HEAT unassigned', bad.sum())
    for _ in range(200):
        if not bad.any(): break
        a = np.zeros_like(W); np.add.at(a, e[:, 0], W[e[:, 1]]); np.add.at(a, e[:, 1], W[e[:, 0]]); f = bad & (a.sum(1) > 0); W[f] = a[f]; bad &= ~f
    # clean-up: the skull (with ears, eyelids and mouth bag) is rigid; fingers never pull on a neighbouring finger
    hd = np.concatenate([sv[i] for i in (2, 3, 4, 5, 7, 8, 22)]); W[hd] = 0; W[hd, BI['head']] = 1
    z = v[:, 2]; up = np.zeros(len(v), bool); up[sv[17]] = True; hw = np.clip((z - 1.43 - .25 * np.clip(v[:, 1] + .03, 0, 1)) / .06, 0, 1); f = up & (hw > 0); H = np.zeros(len(BONES)); H[BI['head']] = 1; W[f] = W[f] * (1 - hw[f, None]) + H * hw[f, None]
    W /= W.sum(1, keepdims=True)
    for s, off in (('L', 0), ('R', 1)):
        for f, r in RING.items():
            ids = [i for i in ({'L': r[1:], 'R': tuple({80: 84, 81: 85, 82: 86, 76: 88, 77: 89, 78: 90, 72: 92, 73: 93, 74: 94, 68: 96, 69: 97, 70: 98, 64: 100, 65: 101, 66: 102}[q] for q in r[1:])}[s])]; ids.append(ids[-1] + 1)
            vv = np.unique(np.concatenate([sv[i] for i in ids])); ok = [BI['hand' + s]] + [BI[f'{f}{i}{s}'] for i in (1, 2, 3)]; k = np.zeros(len(BONES), bool); k[ok] = True; W[np.ix_(vv, ~k)] = 0
    W = smooth(W, e, 3, .4); W[W < .01] = 0; q = np.sort(W, 1)[:, -4][:, None]; W[W < q] = 0; W /= W.sum(1, keepdims=True)
    np.save(p, W); bpy.data.objects.remove(o); bpy.data.objects.remove(ao); return W
def frame(u, v): u = u / np.linalg.norm(u); w = np.cross(u, v); w /= np.linalg.norm(w); return np.stack([u, np.cross(w, u), w], 1)
def rot_between(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); c = np.cross(a, b); k = a @ b; K = np.array([[0, -c[2], c[1]], [c[2], 0, -c[0]], [-c[1], c[0], 0]]); return np.eye(3) + K + K @ K / (1 + k)
def conform(t, shoulder=0.0, head=HEAD, hand=HAND):
    """-> (matrices per bone mapping base mesh → bind pose, joints in bind pose)"""
    A = base_joints(t); B = rest(shoulder); k = SC[t]; M = {}
    def put(b, L, a=None, c=None): M[b] = (L, (B[b] if c is None else c) - L @ (A[b] if a is None else a))
    I = np.eye(3)
    for b in ('hips', 'spine', 'chest', 'neck', 'clavL', 'clavR'): put(b, I * k)
    put('head', I * k * head)
    for s, g in (('L', 1), ('R', -1)):
        for b, n in (('uarm', 'farm'), ('farm', 'hand'), ('thigh', 'shin'), ('shin', 'foot')):
            a = A[n + s] - A[b + s]; c = B[n + s] - B[b + s]; u = a / np.linalg.norm(a); st = np.linalg.norm(c) / np.linalg.norm(a)
            put(b + s, rot_between(a, c) @ (k * I + (st - k) * np.outer(u, u)))
        kn = np.mean([A[f'{f}1{s}'] for f in FING[1:]], 0); Fa = frame(kn - A['hand' + s], A['idx1' + s] - A['lit1' + s]); D = np.array([g * Q, 0, -Q]); Fb = frame(D, np.array([0, -1., 0])); L = Fb @ Fa.T * k * hand; put('hand' + s, L)
        for f in FING:
            for i in (1, 2, 3): b = f'{f}{i}{s}'; B[b] = L @ A[b] + M['hand' + s][1]; M[b] = M['hand' + s]
        fd = A['toe' + s] - A['foot' + s]; fd[2] = 0; R = rot_between(fd, np.array([0, -1., 0])); put('foot' + s, R * k); M['toe' + s] = M['foot' + s]; 
    for b in B:
        if b not in M: M[b] = M[PARENT[b]]
    return M, B
def apply(v, W, M):
    o = np.zeros_like(v, dtype=float)
    for i, b in enumerate(BONES):
        w = W[:, i]; n = w > 0
        if n.any(): L, T = M[b]; o[n] += w[n, None] * (v[n] @ L.T + T)
    return o

def shape(v, W, J, p):
    """bulk, muscle, belly… on the bind-pose body (per fighter numbers in cast.py)"""
    e = neighbours(); w = lambda *b: sum(W[:, BI[x]] for x in b); v = v.copy(); x, y, z = v.T
    body = 1 - w('head') ; hands = sum(W[:, BI[b]] for b in BONES if b[:3] in FING or b[:4] == 'hand'); feet = w('footL', 'footR', 'toeL', 'toeR')
    g = p.get('muscle', 1); m = np.clip(body - hands - feet - .6 * w('neck'), 0, 1); sm = smooth(v, e, 14, .5); v = v + (v - sm) * ((g - 1) * .75 * m)[:, None]
    for s in 'LR':
        for a, b, k in (('uarm', 'farm', p.get('arm', 1)), ('farm', 'hand', p.get('fore', 1)), ('thigh', 'shin', p.get('leg', 1)), ('shin', 'foot', p.get('calf', 1))):
            A, B = J[a + s], J[b + s]; u = (B - A) / np.linalg.norm(B - A); r = v - A; r = r - np.outer(r @ u, u); f = W[:, BI[a + s]] * (k - 1); v = v + r * f[:, None]
        k = p.get('hand', 1); f = (sum(W[:, BI[b]] for b in BONES if (b[:3] in FING or b[:4] == 'hand') and b[-1] == s)) * (k - 1); v = v + (v - J['hand' + s]) * f[:, None]
    # torso: elliptical widening with height
    ss = lambda a, b, t: (lambda q: q * q * (3 - 2 * q))(np.clip((t - a) / (b - a), 0, 1)); z = v[:, 2]; T = w('hips', 'spine', 'chest', 'clavL', 'clavR'); Lg = w('thighL', 'thighR')
    hipw = 1 - ss(.98, 1.08, z); chw = ss(1.12, 1.27, z); wa = np.clip(1 - hipw - chw, 0, 1); top = 1 - ss(1.36, 1.47, z) * .85; K = lambda i: ((p['hip'][i] - 1) * hipw + (p['waist'][i] - 1) * wa + (p['chest'][i] - 1) * chw) * top
    f = T + .55 * Lg * ss(.72, .95, z); v[:, 0] += v[:, 0] * K(0) * f; cy = .012; v[:, 1] += (v[:, 1] - cy) * K(1) * f
    for s, g in (('L', 1), ('R', -1)): d = (p['chest'][0] - 1) * .12 * top.mean(); # arms follow through the shoulder parameter
    be = p.get('belly', 0)
    if be: x, y, z = v.T; f = np.exp(-((z - 1.045) / .125) ** 2) * np.exp(-(x / .165) ** 2) * ss(.03, -.07, y) * T; v[:, 1] -= .135 * be * f; v[:, 2] -= .03 * be * f; v = v + (smooth(v, e, 12, .5) - v) * (T * min(1, be * 1.2))[:, None] * .8
    nk = p.get('neck', 1); N = w('neck') + .25 * w('chest') * ss(1.42, 1.5, v[:, 2]); c = J['neck'] + (J['head'] - J['neck']) * ((v[:, 2] - J['neck'][2]) / (J['head'][2] - J['neck'][2]))[:, None]; r = v - c; r[:, 2] = 0; v = v + r * (N * (nk - 1))[:, None]
    tr = p.get('trap', 0)
    if tr: x, y, z = v.T; f = np.exp(-((np.abs(x) - .085) / .05) ** 2) * np.exp(-((z - 1.47) / .05) ** 2) * np.exp(-((y - .03) / .06) ** 2) * (1 - w('head')); v[:, 2] += .028 * tr * f
    return v
def build(spec):
    """-> dict with the shaped low body in bind pose, its weights and joints"""
    t = spec['sex']; p = spec['body']; W = heat_weights(); M, J = conform(t, p.get('shoulder', 0), spec.get('head', HEAD)); v = apply(base(t)['lo_v'].astype(float), W, M); v = shape(v, W, J, p)
    for s in 'LR': # finger joints follow the scaled hand
        k = p.get('hand', 1)
        for f in FING:
            for i in (1, 2, 3): b = f'{f}{i}{s}'; J[b] = J['hand' + s] + (J[b] - J['hand' + s]) * k
    ball = lambda t, M: {s: base(t)[f'eye{s}_v'].astype(float) @ M['head'][0].T + M['head'][1] for s in 'LR'}; e = ball(t, M); info = None
    if spec.get('face'): # face.py: per-fighter face; the skull above the hairline and behind the ears stays put
        import face as FC; F = spec['face']; other = None
        if F.get('mix'): u = 'f' if t == 'm' else 'm'; M2, J2 = conform(u, p.get('shoulder', 0), spec.get('head', HEAD)); other = (shape(apply(base(u)['lo_v'].astype(float), W, M2), W, J2, p), ball(u, M2))
        v, e, info = FC.apply_face(v, e, F, other)
    return dict(v=v, W=W, J=J, M=M, eye=e, t=t, ball=info)
def sculpted(t, low, level=3):
    """evaluate the scan detail (multires) on top of deformed low coordinates → object at the given level, plus on-surface low coordinates"""
    n = 'base_' + t
    if n not in bpy.data.objects:
        with bpy.data.libraries.load(os.path.join(SRC, 'base.blend')) as (a, b): b.objects = [n]
        bpy.context.scene.collection.objects.link(bpy.data.objects[n])
    o = bpy.data.objects[n]; o.hide_render = True; set_verts(o, low); md = next(m for m in o.modifiers if m.type == 'MULTIRES'); md.levels = md.render_levels = level
    bpy.context.view_layer.update(); m = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); h = bpy.data.objects.new('hi', m); bpy.context.scene.collection.objects.link(h); m.shade_smooth(); return h, verts(m)[:len(low)]
