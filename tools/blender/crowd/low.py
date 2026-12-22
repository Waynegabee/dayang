"""blender -b --factory-startup -P low.py -- <ids>: thins the hull of every person to a few thousand triangles and lays the surface out flat: front and back of head, trunk, arms and legs, hands and shoes
-> blender_src/crowd/<id>_low.npz"""
import bpy, sys, os, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.abspath(os.path.join(HERE, '../../../blender_src/crowd')); TRIS = 3500
def adjacency(F):
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1); o = np.lexsort((E[:, 1], E[:, 0])); E, f = E[o], np.tile(np.arange(len(F)), 3)[o]; s = np.where((E[1:] == E[:-1]).all(1))[0]; return np.c_[f[s], f[s + 1]], E[s]
def regions(V, F, N, B, rest):
    """0/1 head front/back, 2/3 trunk, 4-7 arms, 8-11 hands, 12-15 legs, 16-19 shoes"""
    C = V[F].mean(1); n = N[F].sum(1); left = C[:, 0] > 0; body = B[F]; pick = lambda bones: np.isin(body, bones).sum(1) >= 2; r = np.full(len(F), 2); fr = n[:, 2] < 0
    arm = [6, 7, 12, 13] + list(range(55, 61)); hand = [8, 9, 10, 14, 15, 16] + list(range(25, 55)); leg = [17, 18, 21, 22] + list(range(61, 67)); foot = [19, 20, 23, 24]; r += fr
    a = pick(arm); r[a] = (4 + 2 * ~left + fr)[a]; l = pick(leg) & (C[:, 1] < rest[17][1] - .02); r[l] = (12 + 2 * ~left + fr)[l]; h = pick([4]) | (pick([3]) & (C[:, 1] > rest[3][1] + .05)); r[h] = fr[h]
    up = n[:, 0] * np.where(left, 1, -1) + n[:, 1] < 0; h = pick(hand); r[h] = (8 + 2 * ~left + up)[h]; f = pick(foot); r[f] = (16 + 2 * ~left + (n[:, 1] < -.5 * np.linalg.norm(n, axis=1)))[f]; return r
def tidy(r, adj, m):
    nb = [[] for _ in range(m)]; [(nb[a].append(b), nb[b].append(a)) for a, b in adj]
    for _ in range(6): r = np.array([max(set(q := [r[i], r[i]] + [r[j] for j in nb[i]]), key=q.count) for i in range(m)])
    for _ in range(4): # small patches go to the neighbour they share most edges with
        seen = np.full(m, -1); k = 0
        for i in range(m):
            if seen[i] >= 0: continue
            st, g = [i], []; seen[i] = k
            while st:
                a = st.pop(); g.append(a)
                for b in nb[a]:
                    if seen[b] < 0 and r[b] == r[i]: seen[b] = k; st.append(b)
            k += 1
            if len(g) < 25: q = [r[b] for a in g for b in nb[a] if r[b] != r[i]]; r[g] = max(set(q), key=q.count) if q else r[i]
    return r
def run(pid):
    bpy.ops.wm.read_factory_settings(use_empty=True); d = np.load(f'{SRC}/{pid}_hull.npz'); H = json.load(open(f'{SRC}/{pid}.json')); V, F = d['V'], d['F']; me = bpy.data.meshes.new(pid); me.from_pydata(V.tolist(), [], F.tolist()); o = bpy.data.objects.new(pid, me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
    e = H['eye']; face = np.exp(-(((V - [0, e[1] - .045, e[2]]) / [.075, .10, .07]) ** 2).sum(1) ** 2); hand = np.clip((np.abs(V[:, 0]) - H['rest'][8][0] - .03) / .03, 0, 1) # the face keeps most, then the hands, then the rest of the head
    g = o.vertex_groups.new(name='thin'); w = np.round(1 - .93 * np.clip(face + .85 * hand + .25 * (V[:, 1] > e[1] - .13), 0, 1), 2)
    for v in np.unique(w): g.add(np.where(w == v)[0].tolist(), float(v), 'REPLACE')
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = TRIS / len(F); m.vertex_group = 'thin'; m.vertex_group_factor = 1; bpy.ops.object.modifier_apply(modifier='d')
    me = o.data; n = len(me.vertices); V = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', T); T = T.reshape(-1, 3)
    # what each vertex hangs on: nearest vertex of the dressed person that is not hair
    from mathutils.kdtree import KDTree
    raw = open(f'{SRC}/{pid}.bin', 'rb').read(); A = lambda r, t, k: np.frombuffer(raw, t, r[1], r[0]).reshape(-1, k); P, B = [], []
    for q in H['parts']:
        if q['kind'] in ('hair', 'eye'): continue
        u = np.unique(A(q['idx'], '<u4', 1)); si, sw = A(q['si'], '<u2', 4)[u], A(q['sw'], 'u1', 4)[u]; P.append(A(q['pos'], '<f4', 3)[u]); B.append(si[np.arange(len(u)), sw.argmax(1)])
    P, B = np.concatenate(P), np.concatenate(B); kd = KDTree(len(P)); [kd.insert(p, i) for i, p in enumerate(P)]; kd.balance(); b = np.array([B[kd.find(v)[1]] for v in V]); hair = V[:, 1] > H['eye'][1] + .02; b[hair] = 4
    N = np.empty(n * 3, np.float32); me.vertices.foreach_get('normal', N); N = N.reshape(-1, 3); adj, E = adjacency(T)
    M = N.copy() # smoothed, so that folds do not break up the layout
    for _ in range(5):
        S = M.copy()
        for k in range(3): np.add.at(S, T[:, k], M[T[:, (k + 1) % 3]] + M[T[:, (k + 2) % 3]])
        M = S / np.maximum(np.linalg.norm(S, axis=1, keepdims=True), 1e-9)
    r = tidy(regions(V, T, M, b, H['rest']), adj, len(T)); me2 = bpy.data.meshes.new('u'); me2.from_pydata(V.tolist(), [], T.tolist()); o.data = me2; me2.uv_layers.new(name='uv')
    cut = {tuple(sorted(map(int, e))) for (a, c), e in zip(adj, E) if r[a] != r[c]}
    for e in me2.edges: e.use_seam = tuple(sorted(e.vertices)) in cut
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); best = None; Q = V[T]; area = np.linalg.norm(np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]), axis=1)
    for how in (dict(method='MINIMUM_STRETCH', iterations=60), dict(method='ANGLE_BASED'), dict(method='CONFORMAL')): # every island takes the way that stretches it least
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.unwrap(fill_holes=True, margin=0, **how); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT'); u = np.empty(len(T) * 6, np.float32); me2.uv_layers[0].data.foreach_get('uv', u); u = u.reshape(-1, 3, 2).copy()
        a, c = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]; x = a[:, 0] * c[:, 1] - a[:, 1] * c[:, 0]; e = np.array([np.average(np.abs(np.log(np.maximum(np.abs(x[r == i]), 1e-9) / area[r == i] / (np.abs(x[r == i]).sum() / area[r == i].sum()))) + 3 * (np.sign(x[r == i]) != np.sign(np.median(x[r == i]))), weights=area[r == i]) if (r == i).any() else 0 for i in range(20)])
        if best is None: best, uv = e, u
        else:
            for i in np.where(e < best)[0]: uv[r == i] = u[r == i] + [2 + i, 0]; best[i] = e[i] # moved aside: packing follows
    k = np.array([2.0, 1.15] + [1] * 2 + [.9] * 4 + [1.1] * 4 + [.85] * 4 + [.9, .5] * 2)[r]; uv *= k[:, None, None]; me2.uv_layers[0].data.foreach_set('uv', uv.reshape(-1).astype(np.float32)); me2.update()
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=.006, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT'); me2.uv_layers[0].data.foreach_get('uv', q := np.empty(len(T) * 6, np.float32)); uv = q.reshape(-1, 3, 2)
    # how much of the surroundings each point sees
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices(); [setattr(x, 'use', True) for x in pr.devices]; sc.cycles.device = 'GPU'; sc.cycles.samples = 96; sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.light_settings.distance = .5
    im = bpy.data.images.new('ao', 640, 640, float_buffer=True); mt = bpy.data.materials.new('m'); mt.use_nodes = True; nd = mt.node_tree.nodes.new('ShaderNodeTexImage'); nd.image = im; mt.node_tree.nodes.active = nd; me2.materials.append(mt); me2.polygons.foreach_set('use_smooth', [True] * len(T)); bpy.ops.object.bake(type='AO', margin=6); ao = np.empty(640 * 640 * 4, np.float32); im.pixels.foreach_get(ao); ao = ao.reshape(640, 640, 4)[::-1, :, 0]
    a = uv[:, 1] - uv[:, 0]; c = uv[:, 2] - uv[:, 0]; fill = np.abs(a[:, 0] * c[:, 1] - a[:, 1] * c[:, 0]).sum() / 2; np.savez(f'{SRC}/{pid}_low.npz', V=V, T=T, uv=uv, r=r, ao=(ao * 255).round().clip(0, 255).astype(np.uint8)); print('LOW', pid, 'stretch', best.max().round(2),  len(T), 'tris', n, 'verts, uv fill', round(float(fill), 2), 'islands', len(set(r)), 'range', uv.min((0, 1)).round(3), uv.max((0, 1)).round(3), flush=True)
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
for p in a or [p['id'] for p in json.load(open(os.path.join(HERE, 'people.json'), encoding='utf8'))]: run(p)
