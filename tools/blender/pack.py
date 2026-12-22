# Collects the finished parts of one or more fighters and writes <out>/<id>.bin
# blender -b --factory-startup -P tools/blender/pack.py -- --ids tuna,scale [--parts skin,cloth,hair,gear] [--out assets/chars]
# parts live in blender_src/parts/<id>/<part>.blend (every mesh with a 'kind' property is packed) next to their textures <tex>_{color,normal,orm}.png
import os, sys, argparse, glob; sys.path.insert(0, os.path.dirname(__file__))
from body import *; from cast import CAST; import export as X
a = argparse.ArgumentParser(); a.add_argument('--ids', required=True); a.add_argument('--parts', default='skin,cloth,hair,gear'); a.add_argument('--out', default=ROOT + '/assets/chars'); A = a.parse_args(sys.argv[sys.argv.index('--') + 1:])
Q = X.Q
def bare(b):
    d = base(b['t']); o = mesh_obj('body', b['v'], d['lo_f'], d['lo_l'], d['lo_uv'] % 1); o['kind'] = 'skin'; o['rough'] = .55; o['color'] = [.42, .2, .11]; X.give_weights(o, b['W']); return [o]
LIFT = {('scale', 'cloth'): .03, ('lucky', 'cloth'): .015} # outer garments that are drawn as if this much (metres) nearer to the camera, so that the trousers do not show through the apron
def hide_covered(skin, covers, J, rows):
    """drop skin that sits under clothing; a margin next to every opening stays, sunk a little, and deeper where it would come through the cloth in a fighting pose"""
    me = skin.data; W = X.weights(skin); hid = X.covered(me, covers, W); ed = np.array([e.vertices[:] for e in me.edges])
    if not hid.any(): return
    r = X.rings(hid, ed, rows); m = np.where((r > 0) & (r <= rows))[0]; co = np.array([v.co for v in me.vertices]); no = np.array([v.normal for v in me.vertices]); need = np.zeros(len(r)); need[m] = X.comes_out(co[m], no[m], W[m], J, covers)
    bad = (need > X.DEEP) & ((r > X.NEAR) | (co[:, 2] < X.WAIST)); co[m] -= no[m] * np.minimum(np.maximum(X.SINK[r[m]], need[m]), X.DEEP)[:, None]; me.vertices.foreach_set('co', co.ravel())
    import bmesh; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); drop = []
    for f in bm.faces:
        v = [q.index for q in f.verts]
        if r[v].min() > 0 and (r[v].max() > rows or bad[v].any()): drop.append(f)
    bmesh.ops.delete(bm, geom=drop, context='FACES'); bm.to_mesh(me); bm.free(); print('HIDE', skin.name, 'hidden', int(hid.sum()), 'of', len(hid), 'margin', len(m), 'deeper', int((need[m] > X.SINK[r[m]]).sum()), 'left out', int(bad.sum()))
for cid in A.ids.split(','):
    reset(); b = build(CAST[cid]); objs = []; d = f'{SRC}/parts/{cid}'; os.makedirs(A.out, exist_ok=True)
    for p in A.parts.split(','):
        f = f'{d}/{p}.blend'
        if not os.path.exists(f): continue
        with bpy.data.libraries.load(f) as (s, t): t.objects = list(s.objects)
        for o in t.objects:
            if o and o.type == 'MESH' and 'kind' in o.keys(): bpy.context.scene.collection.objects.link(o); o['part'] = p; objs.append(o)
    if not any(o['kind'] == 'skin' for o in objs): objs = bare(b) + objs
    cov = [o for o in objs if o['kind'] in ('cloth', 'gear') and not o.get('nocover')]
    for o in objs:
        if (cid, o.name) in LIFT: o['lift'] = LIFT[cid, o.name]
    for o in objs:
        if o['kind'] == 'skin' and not o.data.shape_keys: hide_covered(o, cov, b['J'], X.WIDE if cid == 'lucky' else X.ROWS)
    tex = {}; tmp = f'{A.out}/tmp_{cid}'; os.makedirs(tmp, exist_ok=True); jobs = []; shared = set()
    for k in sorted({o['tex'] for o in objs if 'tex' in o.keys()}):
        alpha = any(o.get('alpha') or o.get('tint') for o in objs if o.get('tex') == k); size = max([int(o.get('texsize', 2048)) for o in objs if o.get('tex') == k]); s = {c: f'{d}/{k}_{c}.png' for c in Q}
        if not os.path.exists(s['color']) and os.path.exists(f'{SRC}/parts/shared/{k}_color.png'): shared.add(k); continue
        tex[k] = {c: X.convert(f'{tmp}/{k}_{c}', f, size, alpha, jobs) for c, f in s.items() if os.path.exists(f)}
    for j in jobs: assert j.wait() == 0
    X.shared_bin(A.out); e = b['eye']['L'].mean(0); X.pack(cid, objs, b['J'], tex, f'{A.out}/{cid}.bin', dict(eye=[round(float(q), 4) for q in (e[0], e[2], -e[1])]))
    for f in glob.glob(tmp + '/*.avif'): os.remove(f)
    os.rmdir(tmp)
