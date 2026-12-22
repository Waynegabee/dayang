# Blender side of the garment build: bodies out, preview renders, occlusion bake, final .blend. Called by parts_cloth.py.
import os, sys, json; sys.path.insert(0, os.path.dirname(__file__))
from body import *; from cast import CAST; import export as X
TMP = SRC + '/cloth'; a = sys.argv[sys.argv.index('--') + 1:]; mode = a[0]
def tris(f, l):
    st = np.r_[0, np.cumsum(l)[:-1]]; o = []
    for k in np.unique(l):
        s = st[l == k]
        for i in range(1, k - 1): o.append(np.c_[f[s], f[s + i], f[s + i + 1]])
    return np.concatenate(o)
if mode == 'bodies':
    reset()
    for c in a[1].split(','): b = build(CAST[c]); d = base(b['t']); os.makedirs(f'{TMP}/{c}', exist_ok=True); np.savez(f'{TMP}/{c}/body.npz', v=b['v'], T=tris(d['lo_f'], d['lo_l']), W=b['W'], J=np.array([b['J'][k] for k in BONES]))
if mode == 'shoes': # points of the finished shoes and laces → shoe.npy, so that trouser legs clear them
    for c in a[1].split(','):
        f = f'{SRC}/parts/{c}/gear.blend' if c != 'me_m' else f'{SRC}/parts/me/shoes_sneaker.blend'
        if not os.path.exists(f): continue
        bpy.ops.wm.open_mainfile(filepath=f); P = np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in bpy.data.objects if o.type == 'MESH']); np.save(f'{TMP}/{c}/shoe.npy', P[P[:, 2] < .30].astype(np.float32))
if mode == 'me': # the ten bodies of the custom fighter → me_m/ten.npz, for parts_cloth_me.py check
    from cast import ME
    reset(); B = [build(dict(CAST['me_' + s], body=p)) for s in 'mf' for p in ME[s]]; np.savez(f'{TMP}/me_m/ten.npz', v=np.stack([b['v'] for b in B]).astype(np.float32), J=np.array([[b['J'][k] for k in BONES] for b in B]))
if mode == 'view': # view job.json: {meshes:[{npz,color,rough}], views:[[path,eye,at,lens]], size:[w,h]}
    j = json.load(open(a[1])); s = reset(); studio(s, *j['size'], j.get('samples', 24))
    for i, m in enumerate(j['meshes']):
        d = np.load(m['npz']); o = mesh_obj(f'm{i}', d['P'], d['T'], uv=d['uv'] if 'uv' in d and m.get('tex') else None); mt = material(f'm{i}', m['color'], m.get('rough', .8)); o.data.materials.append(mt)
        if m.get('tex'):
            nt = mt.node_tree; bs = nt.nodes['Principled BSDF']; t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(m['tex'] + '_color.png'); nt.links.new(t.outputs[0], bs.inputs['Base Color']); t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(m['tex'] + '_normal.png'); t.image.colorspace_settings.name = 'Non-Color'; q = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs[0], q.inputs[1]); nt.links.new(q.outputs[0], bs.inputs['Normal'])
    for p, e, at, lens in j['views']: shoot(s, p, e, at, lens)
if mode == 'bake': # occlusion of the dense cloth, body included → ao0.png (fixed parts) and ao1.png (hanging parts, which do not darken what they hang over)
    c = a[1]; s = reset(); D = np.load(f'{TMP}/{c}/dense.npz'); B = np.load(f"{TMP}/{c.split('/')[0]}/body.npz"); mt = material('m'); S = 1024; mesh_obj('b', D['bv'] if 'bv' in D else B['v'], B['T']); w = bpy.data.worlds.new('w'); s.world = w; w.light_settings.distance = .16; s.cycles.samples = 96; s.render.bake.margin = 6; t = mt.node_tree.nodes.new('ShaderNodeTexImage'); mt.node_tree.nodes.active = t
    for g in (0, 1):
        k = D['loose'] == bool(g)
        if not k.any(): continue
        o = mesh_obj('d', D['P'], D['T'][k], uv=D['uv'][k]); o.data.materials.append(mt); im = bpy.data.images.new('ao', S, S); im.colorspace_settings.name = 'Non-Color'; t.image = im; bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.bake(type='AO'); im.filepath_raw = f'{TMP}/{c}/ao{g}.png'; im.file_format = 'PNG'; im.save()
if mode == 'write':
    c = a[1]; bpy.ops.wm.read_factory_settings(use_empty=True); D = np.load(f'{TMP}/{c}/low.npz')
    for name, f, near in (('cloth', ~D['F'], .14), ('cloth_legs', D['F'], .28)): # legs apart, so that pack.py may look further for the cloth in front of the skin
        if not f.any(): continue
        u, i = np.unique(D['T'][f], return_inverse=True); o = mesh_obj(name, D['P'][u], i.reshape(-1, 3), uv=D['uv'][f]); m = o.data; assert len(m.polygons) == f.sum(), 'triangles lost'; m.normals_split_custom_set_from_vertices(D['N'][u].tolist()); X.give_weights(o, D['W'][u]); o['kind'] = 'cloth'; o['tex'] = 'cloth'; o['near'] = near; o['poke'] = .012
    os.makedirs(f'{SRC}/parts/{c}', exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=f'{SRC}/parts/{c}/cloth.blend', compress=True)
if mode == 'item': # one wardrobe item: work folder, item name, texture set, tint slot ('' = fixed colours), texture size
    c, name, tex, tint, size = a[1:6]; bpy.ops.wm.read_factory_settings(use_empty=True); D = np.load(f'{TMP}/{c}/low.npz')
    for n, f, near in (('cloth', np.ones(len(D['F']), bool), .28 if D['F'].any() else .14),): # in one piece: the game evens out the move to another body per part, and a cut at the hips would open
        if not f.any(): continue
        u, i = np.unique(D['T'][f], return_inverse=True); o = mesh_obj(f'{name}_{n}', D['P'][u], i.reshape(-1, 3), uv=D['uv'][f]); m = o.data; assert len(m.polygons) == f.sum(), 'triangles lost'; m.normals_split_custom_set_from_vertices(D['N'][u].tolist()); X.give_weights(o, D['W'][u]); o['kind'] = 'cloth'; o['tex'] = tex; o['texsize'] = int(size); o['near'] = near; o['poke'] = .012
        if tint: o['tint'] = tint; o['tint0'] = [.6, .6, .6]
    os.makedirs(f'{SRC}/parts/me', exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=f'{SRC}/parts/me/{name}.blend', compress=True)
