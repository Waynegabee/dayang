"""Toolkit for the arenas (see README.md). Blender axes: x right, y away from the camera, z up, metres; game (x, y, z) = Blender (x, z, -y).
A scene script builds objects with the helpers below (or plain bpy) and ends with finish(): signs are painted, light is baked, everything is packed into <out>/<arena>.bin."""
import bpy, bmesh, sys, os, re, ast, json, math, zlib, struct, subprocess, tempfile, time, numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..')); WORK = os.path.join(ROOT, 'blender_src', 'env'); TILES = os.path.join(WORK, 'tiles')
sys.path[:0] = [HERE, os.path.dirname(HERE)]
from export import planes, zig, zig8, walk, predictors, residual
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
WATT = 4 * math.pi # Blender point light power for one candela of the game's lights (measured)
S = {}; rad = math.radians
def arg(k, d=None): return ARGS[ARGS.index(k) + 1] if k in ARGS else d
def lin(c):
    if isinstance(c, str): h = c.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]; return [((x + .055) / 1.055) ** 2.4 if x > .04045 else x / 12.92 for x in c]
    return list(c)[:3]
def arenas():
    s = open(os.path.join(ROOT, 'src', 'world', 'segs.js'), encoding='utf8').read(); out = {}
    for m in re.finditer(r"(\w+): make\('([^']*)', '([^']*)', ([\d.]+), ([\d.]+), '\w+', (\[\[.*?\]\])\)", s):
        hx, hz = float(m[4]), float(m[5]); segs = []
        for q in ast.literal_eval(m[6]): side, at, w, kind = q[:4]; segs.append(dict(side=side, w=w, type=kind, prop=q[4] if len(q) > 4 else None, at={'N': (at, hz, 0), 'S': (at, -hz, 180), 'E': (hx, -at, -90), 'W': (-hx, -at, 90)}[side]))
        out[m[1]] = dict(name=m[2], hx=hx, hz=hz, segs=segs)
    return out

def begin(arena, **look):
    """empty file, ring table, look of the arena (fog, fd, hemi, key, fills, rim, wet, env, tint, amb: same meaning as LOOK in src/world/arena.js; amb = (colour, strength) of the light from everywhere in the bake)"""
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; S.clear(); S.update(id=arena, mats={}, arts=[], lights=[], look=look, shafts=[], floor={}, cache={}, t=time.time(), **arenas().get(arena, arenas()['garage'])); sc.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    sc.cycles.device = 'GPU'; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; c, k = look.get('amb', ('#20242a', .3)); bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (*lin(c), 1); bg.inputs[1].default_value = k; mat('body', tint='#22211e', rough=.7); return S

# ---------- materials
def mat(name, tile=None, tint='#ffffff', scale=1.0, rough=1.0, metal=0.0, bump=1.0, art=False, glow=0, alpha=False, glass=0, two=False, fog=True, env=1.0, flick=0, paint=0):
    """tile: texture set blender_src/env/tiles/<tile>_{color,normal,orm}.png, one repeat = scale metres (uvs are in metres), tinted. Without tile a plain colour (rough 0..1). art: uvs point into the painted sheet. glow: unlit, colour times glow. alpha: cut-out by the sheet's alpha (posters, stains, leaves). glass: opacity of a clear pane, not baked. two: seen from both sides. metal: how much the tile's metal mask counts (without tile: the value itself). flick: 0..1, how much a glowing part flickers. paint: 0..1, colour differences over large areas (0.35 for old walls)"""
    m = bpy.data.materials.new(name); m.use_nodes = True; T = m.node_tree; N = T.nodes; N.clear(); L = T.links.new; out = N.new('ShaderNodeOutputMaterial'); S['mats'][name] = dict(tile=tile, tint=[round(x, 4) for x in lin(tint)], scale=scale, rough=rough, metal=metal, bump=bump, art=int(bool(art)), glow=glow, alpha=int(bool(alpha)), glass=glass, two=int(bool(two or alpha)), fog=int(bool(fog)), env=env, flick=flick, paint=paint)
    col = N.new('ShaderNodeMix'); col.data_type = 'RGBA'; col.blend_type = 'MULTIPLY'; col.inputs[0].default_value = 1; col.inputs[6].default_value = (*lin(tint), 1); vc = N.new('ShaderNodeAttribute'); vc.attribute_name = 'Col'; sw = N.new('ShaderNodeMix'); sw.data_type = 'RGBA'; sw.blend_type = 'MULTIPLY'; sw.inputs[0].default_value = 1; sw.inputs[7].default_value = (1, 1, 1, 1); L(col.outputs[2], sw.inputs[6]); L(vc.outputs[0], sw.inputs[7])
    def img(path, srgb):
        t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True); t.image.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; return t
    base = sw.outputs[2]; al = None; u = N.new('ShaderNodeUVMap'); u.uv_map = 'uv'
    if art: t = N.new('ShaderNodeTexImage'); t.name = 'art'; L(u.outputs[0], t.inputs[0]); L(t.outputs[0], col.inputs[7]); al = t.outputs[1]
    elif tile:
        p = os.path.join(TILES, tile); mp = N.new('ShaderNodeMapping'); mp.inputs[3].default_value = (1 / scale,) * 3; L(u.outputs[0], mp.inputs[0])
        if os.path.exists(p + '_color.png'): t = img(p + '_color.png', True); L(mp.outputs[0], t.inputs[0]); L(t.outputs[0], col.inputs[7])
        else: print('NO TILE YET', tile); col.inputs[7].default_value = (.5, .5, .5, 1)
    else: col.inputs[7].default_value = (1, 1, 1, 1)
    if glow: e = N.new('ShaderNodeEmission'); e.name = 'glow'; e.inputs[1].default_value = glow; L(base, e.inputs[0]); sh = e.outputs[0]
    else:
        b = N.new('ShaderNodeBsdfPrincipled'); L(base, b.inputs['Base Color']); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough if not tile else min(1, rough * .7); sh = b.outputs[0]
        if tile and os.path.exists(os.path.join(TILES, tile + '_normal.png')):
            q = os.path.join(TILES, tile); o = img(q + '_orm.png', False); L(mp.outputs[0], o.inputs[0]); s = N.new('ShaderNodeSeparateColor'); L(o.outputs[0], s.inputs[0]); r = N.new('ShaderNodeMath'); r.operation = 'MULTIPLY'; r.inputs[1].default_value = rough; L(s.outputs[1], r.inputs[0]); L(r.outputs[0], b.inputs['Roughness'])
            n = img(q + '_normal.png', False); L(mp.outputs[0], n.inputs[0]); nm = N.new('ShaderNodeNormalMap'); nm.uv_map = 'uv'; nm.inputs[0].default_value = bump; L(n.outputs[0], nm.inputs[1]); L(nm.outputs[0], b.inputs['Normal'])
            if metal: q = N.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; q.inputs[1].default_value = metal; L(s.outputs[2], q.inputs[0]); L(q.outputs[0], b.inputs['Metallic'])
        if glass: b.inputs['Alpha'].default_value = glass
        if alpha and al: L(al, b.inputs['Alpha'])
    L(sh, out.inputs[0]); m['mat'] = name; return name

# Shared surfaces, made on first use. A helper's m may carry a colour: 'plastic:#c23a2c' is the surface 'plastic' multiplied with that colour (stored per vertex, so many colours still are one draw call)
PALETTE = dict(asphalt=dict(tile='asphalt', scale=2.5), concrete=dict(tile='concrete', scale=3, paint=.3), castwall=dict(tile='castwall', scale=3.6, paint=.35), plaster=dict(tile='plaster', scale=3, paint=.35), mosaic=dict(tile='mosaic', scale=.96, paint=.3), whitetile=dict(tile='whitetile', scale=1.2, paint=.2), brick=dict(tile='brick', scale=1.6, paint=.3), wood=dict(tile='wood', scale=1.6), plywood=dict(tile='plywood', scale=1.2), cardboard=dict(tile='cardboard', scale=.8), foam=dict(tile='foam', scale=.5), plastic=dict(tile='plastic', scale=.5), rubber=dict(tile='rubber', scale=.5), tarp=dict(tile='tarp', scale=1, two=True), zinc=dict(tile='zinc', scale=1.5, metal=1), painted=dict(tile='painted', scale=1.5, metal=1), rust=dict(tile='rust', scale=1, metal=1), steel=dict(tile='steel', scale=.8, metal=1),
    gloss=dict(rough=.22), matte=dict(rough=.85), satin=dict(rough=.5), chrome=dict(rough=.12, metal=1, tint='#d5d9dc'), brass=dict(rough=.3, metal=1, tint='#c9a35a'), dark=dict(rough=.6, tint='#17181a'), glass=dict(glass=.14, rough=.06, tint='#dcebee'), smoked=dict(rough=.08, tint='#0d1012'))
def use(m):
    """name of a material, 'name:#colour' or 'glow:#colour:strength' -> (material, colour or None)"""
    n, *c = m.split(':')
    if n == 'glow' and c: n = f'glow_{c[0][1:]}_{c[1] if len(c) > 1 else 3}'; n in S['mats'] or mat(n, tint=c[0], glow=float(c[1]) if len(c) > 1 else 3); return n, None
    if n not in S['mats']: mat(n, **PALETTE[n])
    return n, c[0] if c else None
def own(o):
    """gives an object a mesh of its own before it is changed: equal boxes and copies share theirs"""
    if o.data.users > 1: o.data = o.data.copy()
    return o
def dress(o, m):
    n, c = use(m); o.data.materials.append(bpy.data.materials[n]); return tint(o, c) if c else o
def tint(o, c, k=1):
    """multiplies the vertex colours of an object with a colour"""
    d = own(o).data; n = len(d.vertices); a = d.color_attributes.get('Col'); q = np.ones(n * 4, np.float32)
    if a: a.data.foreach_get('color', q)
    else: a = d.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    q = q.reshape(-1, 4); q[:, :3] *= np.array(lin(c)) * k; a.data.foreach_set('color', q.reshape(-1)); return o

# ---------- shapes. Every helper returns an object with uv layer 'uv' in metres
def finish_mesh(o, smooth=False):
    if smooth: o.data.shade_smooth()
    return o
def mesh(name, v, f, uv=None, m='body', smooth=False):
    """v: points; f: faces as index lists; uv: per corner, in metres (left out: projected from the sides)"""
    d = bpy.data.meshes.new(name); d.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(map(int, q)) for q in f]); d.update(); o = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(o); dress(o, m)
    if uv is not None: d.uv_layers.new(name='uv').data.foreach_set('uv', np.asarray(uv, np.float32).reshape(-1))
    else: boxuv(o)
    return finish_mesh(o, smooth)
def from_bm(name, bm, m='body', smooth=False):
    d = bpy.data.meshes.new(name); bm.to_mesh(d); bm.free(); o = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(o); dress(o, m); boxuv(o); return finish_mesh(o, smooth)
def boxuv(o, off=(0, 0)):
    """uvs in metres, seen from the side each face looks to"""
    d = own(o).data; nl = len(d.loops); vi = np.empty(nl, int); d.loops.foreach_get('vertex_index', vi); co = np.empty(len(d.vertices) * 3); d.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[vi]; n = np.empty(len(d.polygons) * 3); d.polygons.foreach_get('normal', n); n = n.reshape(-1, 3); lt = np.empty(len(d.polygons), int); d.polygons.foreach_get('loop_total', lt); n = np.repeat(n, lt, 0); a = np.abs(n).argmax(1); s = np.sign(n[np.arange(nl), a]); s[s == 0] = 1
    uv = np.where((a == 2)[:, None], co[:, :2] * np.stack([np.ones(nl), s], 1), np.where((a == 0)[:, None], np.stack([co[:, 1] * s, co[:, 2]], 1), np.stack([-co[:, 0] * s, co[:, 2]], 1))) + np.asarray(off)
    l = d.uv_layers.get('uv') or d.uv_layers.new(name='uv'); l.data.foreach_set('uv', uv.astype(np.float32).reshape(-1)); return o
def smooth_edges(o, angle=None):
    """round edges shade round, flat faces stay flat (for bevelled shapes). angle: edges sharper than this many degrees stay hard (for shapes without bevels, about 35)"""
    d = own(o).data; d.shade_smooth(); angle and d.set_sharp_from_angle(angle=rad(angle)); w = o.modifiers.new('w', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 80; n = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = n; d.users or bpy.data.meshes.remove(d); return o
def place(o, at=(0, 0, 0), rot=(0, 0, 0)):
    """rot in degrees; one number turns about the vertical"""
    if not hasattr(rot, '__len__'): rot = (0, 0, rot)
    o.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(rad(rot[2]), 4, 'Z') @ Matrix.Rotation(rad(rot[1]), 4, 'Y') @ Matrix.Rotation(rad(rot[0]), 4, 'X'); return o
def box(w, d, h, at=(0, 0, 0), m='body', bevel=.006, seg=1, rot=0, base=True, name='box'):
    """w along x, d along y, h up; at = middle of the underside (base=False: the centre). Equal boxes share one mesh"""
    k = ('box', round(w, 4), round(d, 4), round(h, 4), bevel, seg, m, base); me = S['cache'].get(k)
    if me is None:
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts)
        if base: bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
        b = min(bevel, min(w, d, h) * .45)
        if b > 0: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, segments=seg, profile=.5, affect='EDGES', clamp_overlap=True)
        o = from_bm(name, bm, m); o = smooth_edges(o) if b > 0 else o; S['cache'][k] = o.data; o.data.use_fake_user = True; return place(o, at, rot)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return place(o, at, rot)
def lathe(prof, n=24, at=(0, 0, 0), m='body', rot=0, smooth=True, name='lathe', arc=360):
    """prof: (radius, height) from bottom to top. Neighbouring points closer than 2 mm keep an edge sharp"""
    p = np.array(prof, float); full = arc == 360; c = n if full else n + 1; a = np.radians(np.arange(c) * arc / n); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; R = p[:, 0].max(); v = np.concatenate([np.stack([r * np.cos(a), r * np.sin(a), np.full(c, z)], 1) for r, z in p]); f = []; uv = []
    for i in range(len(p) - 1):
        for j in range(n):
            k = (j + 1) % c; q = [i * c + j, i * c + k, (i + 1) * c + k, (i + 1) * c + j]; t = [(j * arc / 360 / n * 6.2832 * R, s[i]), ((j + 1) * arc / 360 / n * 6.2832 * R, s[i]), ((j + 1) * arc / 360 / n * 6.2832 * R, s[i + 1]), (j * arc / 360 / n * 6.2832 * R, s[i + 1])]
            if p[i, 0] < 1e-6: q, t = [q[0], q[2], q[3]], [t[0], t[2], t[3]]
            elif p[i + 1, 0] < 1e-6: q, t = q[:3], t[:3]
            f.append(q); uv += t
    o = mesh(name, v, f, uv, m, smooth); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bm.to_mesh(o.data); bm.free()
    if smooth: o = smooth_edges(o)
    return place(o, at, rot)
def cyl(r, h, n=20, at=(0, 0, 0), m='body', bevel=.004, r2=None, rot=0, name='cyl'):
    r2 = r if r2 is None else r2; b = min(bevel, r * .4, h * .4); return lathe([(0, 0), (r - b, 0), (r, b), (r2, h - b), (r2 - b, h), (0, h)] if b else [(0, 0), (r, 0), (r2, h), (0, h)], n, at, m, rot, name=name)
def tube(path, r=.01, n=6, m='body', closed=False, caps=True, round_=0, name='tube'):
    """pipe, wire or bar along points; round_: radius of the bends"""
    P = [np.array(q, float) for q in path]
    if round_:
        Q = [P[0]]
        for a, b, c in zip(P, P[1:], P[2:]):
            u, w = a - b, c - b; k = min(round_, np.linalg.norm(u) * .45, np.linalg.norm(w) * .45); u, w = b + u / np.linalg.norm(u) * k, b + w / np.linalg.norm(w) * k; Q += [(1 - t) ** 2 * u + 2 * t * (1 - t) * b + t * t * w for t in np.linspace(0, 1, 5)]
        P = Q + [P[-1]]
    P = np.array(P); N = len(P); T = np.gradient(P, axis=0) if not closed else np.roll(P, -1, 0) - np.roll(P, 1, 0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9); u = np.cross(T[0], (0, 0, 1) if abs(T[0][2]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u); v = []; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    rr = np.broadcast_to(np.asarray(r, float), (N,))
    for i in range(N):
        u = u - T[i] * (u @ T[i]); u /= np.linalg.norm(u); w = np.cross(T[i], u); a = np.arange(n) * 2 * np.pi / n; v.append(P[i] + rr[i] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w))
    f = []; uv = []; R = 6.2832 * rr.max()
    for i in range(N if closed else N - 1):
        k = (i + 1) % N; l1 = L[i + 1] if i + 1 < N else L[i] + np.linalg.norm(P[0] - P[-1])
        for j in range(n): q = (j + 1) % n; f.append([i * n + j, i * n + q, k * n + q, k * n + j]); uv += [(j / n * R, L[i]), ((j + 1) / n * R, L[i]), ((j + 1) / n * R, l1), (j / n * R, l1)]
    if caps and not closed: f += [list(range(n))[::-1], list(range((N - 1) * n, N * n))]; uv += [(math.cos(j) * R / 6, math.sin(j) * R / 6) for j in range(n)] * 2
    return finish_mesh(mesh(name, np.concatenate(v), f, uv, m), True)
def cable(a, b, sag=.3, r=.008, n=12, m='body', k=4):
    """wire hanging between two points"""
    a, b = np.array(a, float), np.array(b, float); t = np.linspace(0, 1, n)[:, None]; p = a + (b - a) * t; p[:, 2] -= (4 * t * (1 - t) * sag)[:, 0]; return tube(p, r, k, m, caps=False, name='cable')
def sheet(w, h, at=(0, 0, 0), m='body', pitch=.076, amp=.009, kind='wave', rot=0, name='sheet', rows=1):
    """profiled metal facing -y, ribs upright; kind: wave, trap (trapezoid roof sheet), slat (ribs lying, for shutters)"""
    ln = h if kind == 'slat' else w; k = max(1, round(ln / pitch)); one = {'wave': [(x / 6, math.sin(x / 6 * 6.2832)) for x in range(6)], 'trap': [(0, -1), (.3, -1), (.42, 1), (.88, 1)], 'slat': [(0, -1), (.08, .2), (.3, 1), (.7, 1), (.92, .2)]}[kind]; p = np.array([((i + a) * ln / k, b * amp) for i in range(k) for a, b in one] + [(ln, one[0][1] * amp)]); n = len(p); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; v = []; uv = []; f = []; other = w if kind == 'slat' else h
    for j in range(rows + 1):
        y = other * j / rows; v += [((y - w / 2, -d, q) if kind == 'slat' else (q - w / 2, -d, y)) for q, d in p]
    for j in range(rows):
        for i in range(n - 1): a, b = j * n + i, (j + 1) * n + i; q = [a, b, b + 1, a + 1] if kind == 'slat' else [a, a + 1, b + 1, b]; f.append(q); uv += [((other * (x // n) / rows, s[x % n]) if kind == 'slat' else (s[x % n], other * (x // n) / rows)) for x in q]
    return place(finish_mesh(mesh(name, v, f, uv, m), True), at, rot)
def plane(w, h, at=(0, 0, 0), m='body', rot=0, art=None, nx=1, ny=1, lie=False, name='plane'):
    """upright, facing -y, at = middle of the lower edge (lie=True: flat on the ground, facing up, at = centre). art: picture from art() or sign(), with a material made with art=True"""
    v = [((i / nx - .5) * w, (j / ny - .5) * h, 0) if lie else ((i / nx - .5) * w, 0, j / ny * h) for j in range(ny + 1) for i in range(nx + 1)]; f = [[j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i] for j in range(ny) for i in range(nx)]; k = (1, 1) if art is not None else (w, h); uv = [((q % (nx + 1)) / nx * k[0], (q // (nx + 1)) / ny * k[1]) for t in f for q in t]; o = mesh(name, v, f, uv, m)
    if art is not None: o.data['art'] = art
    return place(o, at, rot)
def extrude(poly, depth, at=(0, 0, 0), m='body', bevel=0, rot=0, name='extrude'):
    """outline of (x, z) points, drawn as seen from the front, pushed back along +y"""
    bm = bmesh.new(); vs = [bm.verts.new((x, 0, z)) for x, z in poly]; fa = bm.faces.new(vs); fa.normal_update()
    if fa.normal.y > 0: fa.normal_flip()
    r = bmesh.ops.extrude_face_region(bm, geom=[fa]); bmesh.ops.translate(bm, vec=(0, depth, 0), verts=[e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, profile=.5, affect='EDGES', clamp_overlap=True)
    o = from_bm(name, bm, m); return place(smooth_edges(o) if bevel else o, at, rot)

def letters(text, h, depth=.03, at=(0, 0, 0), m='satin', rot=0, bevel=.002, gap=1.0):
    """solid lettering in the game's sign font, h: height of a character, facing -y, at = middle of the lower edge"""
    c = bpy.data.curves.new('t', 'FONT'); c.body = text; c.font = bpy.data.fonts.load(os.path.join(ROOT, 'assets', 'fonts', 'WDXLLubrifontTC-Regular.ttf'), check_existing=True); c.size = h; c.extrude = depth / 2; c.bevel_depth = bevel; c.bevel_resolution = 0; c.resolution_u = 3; c.align_x = 'CENTER'; c.space_character = gap; o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); d = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); d.materials.clear()
    for l in list(d.uv_layers): d.uv_layers.remove(l)
    q = np.empty(len(d.vertices) * 3); d.vertices.foreach_get('co', q); q = q.reshape(-1, 3); q = np.stack([q[:, 0], depth / 2 - q[:, 2], q[:, 1] - q[:, 1].min()], 1); d.vertices.foreach_set('co', q.astype(np.float32).reshape(-1)); d.update(); o = bpy.data.objects.new('letters', d); bpy.context.scene.collection.objects.link(o); dress(o, m); boxuv(o); return place(o, at, rot)
def size(objs):
    """(low corner, high corner) of a group in world space"""
    bpy.context.view_layer.update(); q = np.array([o.matrix_world @ Vector(c) for o in everything(objs) if o.type == 'MESH' for c in o.bound_box]); return q.min(0), q.max(0)
def tris(objs):
    n = 0
    for o in everything(objs):
        if o.type == 'MESH': o.data.calc_loop_triangles(); n += len(o.data.loop_triangles)
    return n

# ---------- arranging
def everything(objs): return [o for q in (objs if isinstance(objs, (list, tuple)) else [objs]) for o in (everything(q) if isinstance(q, (list, tuple)) else [q])]
def move(objs, at=(0, 0, 0), rot=0, scale=1):
    """moves a finished group; it was built round the origin, facing -y"""
    M = Matrix.Translation(at) @ Matrix.Rotation(rad(rot), 4, 'Z') @ Matrix.Scale(scale, 4)
    for o in everything(objs): o.matrix_world = M @ o.matrix_world
    return objs
def dup(objs, at=(0, 0, 0), rot=0, scale=1):
    """copies that share their meshes (small in the file), then moved"""
    r = []
    for o in everything(objs): c = o.copy(); bpy.context.scene.collection.objects.link(c); r.append(c)
    return move(r, at, rot, scale)
def join(objs, name=None):
    """one object out of many; keeps normals, colours and pictures; place and axes are those of the first one"""
    L = everything(objs); X0 = np.linalg.inv(np.array(L[0].matrix_world)); mats = []; co, vi, lt, mi, uv, nr, cl, pc = ([] for _ in range(8)); nv = 0
    for o in L:
        if o.modifiers: bpy.context.view_layer.update(); o.data = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear()
        if 'uv' not in o.data.uv_layers: boxuv(o)
        d = o.data; a = arrays(d); X = X0 @ np.array(o.matrix_world); B = X[:3, :3]; n = len(a['lt']); idx = np.arange(len(a['vi'])); ids = []
        if np.linalg.det(B) < 0: st = np.r_[0, np.cumsum(a['lt'])[:-1]]; idx = np.concatenate([np.arange(q, q + k)[::-1] for q, k in zip(st, a['lt'])])
        for m in d.materials: m in mats or mats.append(m); ids.append(mats.index(m))
        p = np.zeros(n, np.int32); at = d.attributes.get('pic')
        if at: at.data.foreach_get('value', p)
        elif 'art' in d: p[:] = d['art'] + 1
        q = a['n'][idx] @ np.linalg.inv(B); co.append(a['co'] @ B.T + X[:3, 3]); vi.append(a['vi'][idx] + nv); lt.append(a['lt']); mi.append(np.array(ids)[a['mi']]); uv.append(a['uv'][idx]); nr.append(q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)); cl.append(np.ones((len(a['co']), 3)) if a['col'] is None else a['col']); pc.append(p); nv += len(a['co'])
    C = np.concatenate; d = bpy.data.meshes.new(name or L[0].name); lt = C(lt); vi = C(vi).astype(np.int32); d.vertices.add(nv); d.vertices.foreach_set('co', C(co).astype(np.float32).reshape(-1)); d.loops.add(len(vi)); d.loops.foreach_set('vertex_index', vi); d.polygons.add(len(lt)); d.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(lt)[:-1]].astype(np.int32)); d.polygons.foreach_set('material_index', C(mi).astype(np.int32))
    for m in mats: d.materials.append(m)
    d.update(calc_edges=True); d.polygons.foreach_set('use_smooth', np.ones(len(lt), bool)); d.uv_layers.new(name='uv').data.foreach_set('uv', C(uv).astype(np.float32).reshape(-1)); q = np.ones((nv, 4), np.float32); q[:, :3] = C(cl); d.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', q.reshape(-1)); pc = C(pc)
    if pc.any(): d.attributes.new('pic', 'INT', 'FACE').data.foreach_set('value', pc)
    d.normals_split_custom_set(C(nr).astype(np.float32)); L[0].data = d; L[0].name = name or L[0].name
    for o in L[1:]: bpy.data.objects.remove(o)
    return L[0]
def tag(objs, **k):
    """role: prop (belongs to a ring edge, shakes when somebody is thrown at it), piece (flies off when the edge breaks), panel (shutter curtain, modelled shut with its lower edge at z = 0; what rises above look["lintel"] is not drawn), spin (turns about its own front-back axis, rpm: speed); seg: number of the ring edge; cast: 0 throws no shadow of the key light; lm: how fine its light is stored (1 normal, .3 far away, 2 close up); mode: 'map' or 'vert' forces the way its light is stored; soft: 1 evens out light stored per vertex (thin cloth)"""
    for o in everything(objs):
        for a, b in k.items(): o[a] = b
    return objs
def edge(i, objs, x=0, y=0, z=0, rot=0, role='prop'):
    """moves a group to ring edge i (front at y = 0 on the ring line, depth away from the ring) and ties it to that edge"""
    ex, ey, a = S['segs'][i]['at']; M = Matrix.Translation((ex, ey, 0)) @ Matrix.Rotation(rad(a), 4, 'Z') @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(rad(rot), 4, 'Z')
    for o in everything(objs):
        o.matrix_world = M @ o.matrix_world; o['seg'] = i
        if 'role' not in o: o['role'] = role
    return objs
def shade(o, fn):
    """darkens or colours a surface from point to point: fn(points n x 3 in object space) -> n x 3 (or n) linear factors 0..1, multiplied with the colour it already has (dirt towards the ground, faded tops). Works per vertex, so a large flat face needs some subdivision"""
    d = own(o).data; n = len(d.vertices); co = np.empty(n * 3); d.vertices.foreach_get('co', co); f = np.asarray(fn(co.reshape(-1, 3)), float); f = np.repeat(f[:, None], 3, 1) if f.ndim == 1 else f; a = d.color_attributes.get('Col'); q = np.ones(n * 4, np.float32)
    if a: a.data.foreach_get('color', q)
    else: a = d.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    q = q.reshape(-1, 4); q[:, :3] *= np.clip(f, 0, 1); a.data.foreach_set('color', q.reshape(-1)); return o

# ---------- pictures: signs, posters, labels, stains
def art(fn, w, h, ppm=220, **k):
    """one picture of w x h metres, painted later by <arena>_art.py or atlas.py: fn(w_px, h_px, **k) -> PIL image. Equal calls share one"""
    s = dict(fn=fn, w=max(4, round(w * ppm)), h=max(4, round(h * ppm)), k=k)
    if s in S['arts']: return S['arts'].index(s)
    S['arts'].append(s); return len(S['arts']) - 1
def printed(glow=0, rough=.5):
    """material for faces that show a picture"""
    n = f'art_{glow}' if glow else 'art'; n in S['mats'] or mat(n, art=True, glow=glow, rough=rough); return n
def sign(text, w, h, at=(0, 0, 0), rot=0, depth=.08, glow=0, frame='body', ppm=220, rough=.5, both=False, **k):
    """board or light box facing -y, at = middle of the lower edge. k goes to atlas.sign: bg, fg, vert, border, sub, wear, font ('display' or 'text')"""
    n = printed(glow, rough)
    a = art('sign', w, h, ppm, text=text, **k); r = [box(w, depth, h, (0, depth / 2, 0), frame, .004), plane(w - .012, h - .012, (0, -.0015, .006), n, art=a)]
    if both: r.append(plane(w - .012, h - .012, (0, depth + .0015, .006), n, 180, art=a))
    return move(r, at, rot)
def decal(fn, w, h, at=(0, 0, 0), rot=0, ppm=160, lie=False, off=.003, **k):
    """stain, poster or lettering lying on a wall (facing -y) or on the ground (lie=True), cut out by its alpha"""
    if 'decal' not in S['mats']: mat('decal', art=True, alpha=True, rough=.8)
    o = plane(w, h, (0, 0, off) if lie else (0, -off, 0), 'decal', art=art(fn, w, h, ppm, **k), lie=lie); o['decal'] = 1; o['cast'] = 0; return move(o, at, rot)

# ---------- light
def light(kind, at, color, I, size=.15, to=None, angle=100, blend=.6, key=False):
    """I: candela, as in the game (1 at 1 m = 1 on the wall). kind: point, area (size or (w, h), shines towards `to`, default straight down), spot. Only for the bake; the fighters are lit by key, fills and hemi of the look"""
    d = bpy.data.lights.new(kind, kind.upper()); d.color = lin(color); o = bpy.data.objects.new('L' + kind, d); bpy.context.scene.collection.objects.link(o); d.energy = I * WATT * (.25 if kind == 'area' else 1)
    if kind == 'area':
        if hasattr(size, '__len__'): d.shape = 'RECTANGLE'; d.size, d.size_y = size
        else: d.size = size
    else: d.shadow_soft_size = size
    if kind == 'spot': d.spot_size = rad(angle); d.spot_blend = blend
    v = Vector(to if to is not None else (at[0], at[1], at[2] - 1)) - Vector(at); o.matrix_world = Matrix.Translation(at) @ v.to_track_quat('-Z', 'Y').to_matrix().to_4x4(); o['key'] = int(key); S['lights'].append(o); return o
def shaft(at, r=2, h=4.4, color='#ffffff', a=.07): """visible cone of light under a lamp"""; S['shafts'].append([at[0], at[2], -at[1], r, h, color, a])
def floor(tile='concrete', scale=3.0, tint='#ffffff', paint=None, size=16.0, ppm=128, rough=1.0, **k):
    """the ground. tile: texture set; paint: function in <arena>_art.py for markings, patches and stains over size x size metres round the centre (rgb + alpha = how much it covers); it is drawn as seen from above with the crowd side at the bottom"""
    S['floor'] = dict(tile=tile, scale=scale, tint=[round(x, 4) for x in lin(tint)], rough=rough, size=size, paint=paint, ppm=ppm, k=k)

# ---------- packing
def atlas(tmp):
    """paints all pictures with the system Python and points the uvs at them"""
    js = os.path.join(tmp, 'arts.json'); fl = S['floor']; json.dump(dict(arena=S['id'], arts=S['arts'], floor=dict(fn=fl['paint'], px=round(fl['size'] * fl['ppm']), k=fl['k']) if fl.get('paint') else None), open(js, 'w', encoding='utf8'), ensure_ascii=False)
    r = subprocess.run(['python', os.path.join(HERE, 'atlas.py'), js, tmp], capture_output=True, text=True, encoding='utf8', env={**os.environ, 'PYTHONUTF8': '1'}); print(r.stdout.strip()[-1500:])
    if r.returncode: print(r.stderr[-3000:]); raise SystemExit('atlas failed')
    R = json.load(open(os.path.join(tmp, 'regions.json')))
    if S['arts']:
        im = bpy.data.images.load(os.path.join(tmp, 'art.png'))
        for m in bpy.data.materials:
            if m.use_nodes and 'art' in m.node_tree.nodes: m.node_tree.nodes['art'].image = im
        G = np.array(R['regions'], float)
        for d in {o.data for o in bpy.context.scene.objects if o.type == 'MESH' and ('art' in o.data or 'pic' in o.data.attributes)}:
            l = d.uv_layers['uv'].data; uv = np.empty(len(l) * 2, np.float32); l.foreach_get('uv', uv); uv = uv.reshape(-1, 2); t = d.attributes.get('pic') # joined objects: every face knows its picture
            if t: p = np.empty(len(d.polygons), np.int32); t.data.foreach_get('value', p); n = np.empty(len(p), np.int32); d.polygons.foreach_get('loop_total', n); p = np.repeat(p, n); d.attributes.remove(t)
            else: p = np.full(len(l), d['art'] + 1)
            if 'art' in d: del d['art']
            k = p > 0; x, y, w, h = G[p[k] - 1].T; uv[k] = np.stack([x + uv[k, 0] * w, 1 - y - h + uv[k, 1] * h], 1); d.uv_layers['uv'].data.foreach_set('uv', uv.reshape(-1))
    if fl.get('paint'): # the painted ground also colours the bounced light
        N = bpy.data.materials['ground'].node_tree; t = N.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(tmp, 'paint.png')); mp = N.nodes.new('ShaderNodeMapping'); mp.inputs[1].default_value = (.5, .5, 0); mp.inputs[3].default_value = (1 / fl['size'],) * 3; g = N.nodes.new('ShaderNodeTexCoord'); N.links.new(g.outputs['Object'], mp.inputs[0]); N.links.new(mp.outputs[0], t.inputs[0]); t.extension = 'CLIP'; b = next(n for n in N.nodes if n.type == 'BSDF_PRINCIPLED'); mx = N.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; src = b.inputs['Base Color'].links[0].from_socket; N.links.new(src, mx.inputs[6]); N.links.new(t.outputs[0], mx.inputs[7]); N.links.new(t.outputs[1], mx.inputs[0]); N.links.new(mx.outputs[2], b.inputs['Base Color'])
def arrays(d):
    nl, nv, np_ = len(d.loops), len(d.vertices), len(d.polygons); g = lambda c, a, n, t: (lambda q: (c.foreach_get(a, q), q)[1])(np.empty(n, t)); r = dict(vi=g(d.loops, 'vertex_index', nl, np.int32), co=g(d.vertices, 'co', nv * 3, np.float32).reshape(-1, 3), n=g(d.corner_normals, 'vector', nl * 3, np.float32).reshape(-1, 3), lt=g(d.polygons, 'loop_total', np_, np.int32), mi=g(d.polygons, 'material_index', np_, np.int32), uv=g(d.uv_layers['uv'].data, 'uv', nl * 2, np.float32).reshape(-1, 2)); d.calc_loop_triangles(); nt = len(d.loop_triangles); r['tri'] = g(d.loop_triangles, 'loops', nt * 3, np.int32).reshape(-1, 3); r['tp'] = g(d.loop_triangles, 'polygon_index', nt, np.int32); r['area'] = float(g(d.polygons, 'area', np_, np.float32).sum()); c = d.color_attributes.get('Col'); r['col'] = g(c.data, 'color', nv * 4, np.float32).reshape(-1, 4)[:, :3] if c else None; return r
def unwrap(d):
    """second uv set for the light: own room for every face, islands side by side"""
    o = bpy.data.objects.new('u', d); bpy.context.scene.collection.objects.link(o); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; l = d.uv_layers.get('lm') or d.uv_layers.new(name='lm'); d.uv_layers.active = l
    if len(d.polygons) == 1: # a single face lies straight
        q = np.empty(len(d.loops) * 2, np.float32); d.uv_layers['uv'].data.foreach_get('uv', q); q = q.reshape(-1, 2); e = np.array([v.co[:] for v in d.vertices]); k = np.ptp(q, 0); q = (q - q.min(0)) / np.maximum(k, 1e-9); s = np.sort(np.ptp(e, 0))[::-1]; w = np.linalg.norm(e[d.loops[1].vertex_index] - e[d.loops[0].vertex_index]); h = np.linalg.norm(e[d.loops[-1].vertex_index] - e[d.loops[0].vertex_index]); q *= np.array([w, h]) / max(w, h); l.data.foreach_set('uv', q.astype(np.float32).reshape(-1))
    else: bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=rad(60), island_margin=.012, area_weight=0, correct_aspect=False, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
    bpy.data.objects.remove(o); q = np.empty(len(d.loops) * 2, np.float32); d.uv_layers['lm'].data.foreach_get('uv', q); q = q.reshape(-1, 2); d.uv_layers.active = d.uv_layers['uv']; return q - q.min(0)
def shelves(R, px):
    """R: n x 2 sizes in pixels -> positions, or None when they do not fit"""
    o = np.argsort(-R[:, 1]); P = np.zeros_like(R); x = y = row = 0
    for i in o:
        w, h = R[i]
        if x + w > px: x = 0; y += row; row = 0
        if w > px or y + h > px: return None
        P[i] = x, y; x += w; row = max(row, h)
    return P
def finish():
    """command line: --out <folder> [--draft: coarse light, fast] [--nobake: even light, fastest] [--shot "x,y,z x,y,z fov file.png" ...: Blender renders from game coordinates, no file] [--blend file.blend]"""
    sc = bpy.context.scene; tmp = tempfile.mkdtemp(); draft = '--draft' in ARGS; F = S['floor'] or floor() or S['floor']; mat('ground', tile=F['tile'], scale=F['scale'], tint='#%02x%02x%02x' % tuple(round(255 * (1.055 * c ** (1 / 2.4) - .055 if c > .0031308 else c * 12.92)) for c in F['tint']), rough=F['rough'])
    ground = plane(26, 26, m='ground', lie=True, name='ground'); ground['lm'] = 1; ground['mode'] = 'map'; ground['role'] = 'ground'; atlas(tmp); bpy.context.view_layer.update()
    if '--blend' in ARGS: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(arg('--blend')))
    L = S['look']; k = L.get('key', ['#ffffff', 90, [1, 6.4, 1.6]]); x, y, z = k[2]; key = light('spot', (x, -z, y), k[0], k[1] * .62 * 2, .12, (0, .2, 0), math.degrees(.92 * 2), .55, True)
    if '--shot' in ARGS: return shots(tmp)
    objs = [o for o in sc.objects if o.type == 'MESH' and len(o.data.polygons)]; dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        if o.modifiers: o.data = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear()
        if 'uv' not in o.data.uv_layers: boxuv(o)
    A = {d: arrays(d) for d in {o.data for o in objs}}; info = lambda o: [S['mats'][m.name] for m in o.data.materials]; I = []
    for o in objs:
        a = A[o.data]; q = info(o); sc_ = o.matrix_world.to_scale(); s2 = abs(sc_[0] * sc_[1] * sc_[2]) ** (2 / 3); area = a['area'] * s2; c = np.array(o.matrix_world) @ np.r_[(a['co'].min(0) + a['co'].max(0)) / 2, 1]; far = math.hypot(c[0], c[1])
        it = dict(o=o, a=a, area=area, role=o.get('role', 'static'), seg=o.get('seg', -1), cast=int(o.get('cast', 1 if c[2] < 4 and far < 9.5 else 0)), lit=not all(m['glow'] or m['glass'] for m in q), decal=bool(o.get('decal'))); it['mode'] = o.get('mode') or ('map' if it['decal'] or area / len(a['co']) > .0016 else 'vert'); it['w'] = o.get('lm', 1) * min(1, max(.3, 7.5 / max(far, 1e-3))) if it['role'] != 'ground' else .55; I.append(it)
    M = [i for i in I if i['lit'] and i['mode'] == 'map']; V = [i for i in I if i['lit'] and i['mode'] == 'vert']; px = 1024 if draft else 2048; uvs = {}
    for i in M:
        d = i['o'].data
        if d not in uvs: uvs[d] = unwrap(d)
        u = uvs[d]; t = i['a']['tri']; e1, e2 = u[t[:, 1]] - u[t[:, 0]], u[t[:, 2]] - u[t[:, 0]]; cov = max(1e-6, float(np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]).sum() / 2)); i['side'] = math.sqrt(i['area'] / cov) * i['w']; i['ext'] = u.max(0)
    lo, hi, pos = 1.0, 160.0, None
    for _ in range(18): # finest light that fits the sheet
        D = (lo + hi) / 2; R = np.array([np.ceil(np.maximum(i['ext'] * i['side'] * D, 1)) + 4 for i in M]); P = shelves(R, px)
        if P is None: hi = D
        else: lo = D; pos = (D, R, P)
    D, R, P = pos
    for i, r, p in zip(M, R, P): i['rect'] = [(p[0] + 2) / px, (p[1] + 2) / px, i['side'] * D / px, i['side'] * D / px]
    print(f"{S['id']}: {len(objs)} objects, {len(A)} meshes, light sheet {px} px at {D:.0f} px/m for {len(M)}, per vertex for {len(V)}")
    if '--nobake' in ARGS: E = np.full((8, 8, 3), .9, np.float32); [i.update(vl=np.full((len(i['a']['vi']), 3), .9, np.float32)) for i in V]
    else: E = bake(M, V, uvs, px, 48 if draft else 1200)
    write(I, A, uvs, E, tmp, draft)
def proxy(name, L, uvs):
    """one mesh with world-space copies of many objects"""
    mats = []; co, vi, lt, mi, uv, lm, nr, cl = ([] for _ in range(8)); nv = 0
    for i in L:
        a, o = i['a'], i['o']; X = np.array(o.matrix_world); B = X[:3, :3]; flip = np.linalg.det(B) < 0; idx = np.arange(len(a['vi'])); st = np.r_[0, np.cumsum(a['lt'])[:-1]]
        if flip: idx = np.concatenate([np.arange(s, s + n)[::-1] for s, n in zip(st, a['lt'])])
        i['idx'] = idx; co.append(a['co'] @ B.T + X[:3, 3]); vi.append(a['vi'][idx] + nv); lt.append(a['lt']); ids = []
        for m in o.data.materials:
            if m not in mats: mats.append(m)
            ids.append(mats.index(m))
        mi.append(np.array(ids)[a['mi']]); uv.append(a['uv'][idx]); n = a['n'][idx] @ np.linalg.inv(B); nr.append(n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)); lm.append(uvs[o.data][idx] * i['rect'][2:] + i['rect'][:2] if 'rect' in i else np.zeros((len(idx), 2))); cl.append(np.ones((len(a['co']), 3)) if a['col'] is None else a['col']); nv += len(a['co'])
    cat = np.concatenate; d = bpy.data.meshes.new(name); lt = cat(lt); vi = cat(vi); d.vertices.add(nv); d.vertices.foreach_set('co', cat(co).astype(np.float32).reshape(-1)); d.loops.add(len(vi)); d.loops.foreach_set('vertex_index', vi.astype(np.int32)); d.polygons.add(len(lt)); d.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(lt)[:-1]].astype(np.int32)); d.polygons.foreach_set('material_index', cat(mi).astype(np.int32))
    for m in mats: d.materials.append(m)
    d.update(calc_edges=True); d.polygons.foreach_set('use_smooth', np.ones(len(lt), bool)); d.normals_split_custom_set(cat(nr).astype(np.float32)); d.uv_layers.new(name='uv').data.foreach_set('uv', cat(uv).astype(np.float32).reshape(-1)); d.uv_layers.new(name='lm').data.foreach_set('uv', cat(lm).astype(np.float32).reshape(-1)); c = d.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); q = np.ones((nv, 4), np.float32); q[:, :3] = cat(cl); c.data.foreach_set('color', q.reshape(-1)); c = d.color_attributes.new('lit', 'FLOAT_COLOR', 'CORNER'); d.color_attributes.active_color = c
    o = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(o); return o
def bake(M, V, uvs, px, spp):
    """light from the scene's own lamps and signs, plus what the key light bounces around (its direct part is live in the game) -> irradiance"""
    sc = bpy.context.scene; sc.cycles.samples = spp; sc.cycles.use_adaptive_sampling = False; sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 5; sc.cycles.sample_clamp_indirect = 6; sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False; sc.render.bake.use_clear = False
    im = bpy.data.images.new('lm', px, px, alpha=False, float_buffer=True); im.colorspace_settings.name = 'Non-Color'
    for m in bpy.data.materials:
        if m.use_nodes: n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = im; m.node_tree.nodes.active = n
    lit = {id(i['o']) for i in M + V}; G = {}
    for i in M + V: G.setdefault(('decal' if i['decal'] else i['mode'], i['cast']), []).append(i)
    P = [(k, L, proxy('p_%s%d' % k, L, uvs)) for k, L in G.items()]; glows = [m.node_tree.nodes['glow'] for m in bpy.data.materials if m.use_nodes and 'glow' in m.node_tree.nodes]
    for o in sc.objects:
        if id(o) in lit or (o.type == 'MESH' and any(S['mats'][m.name]['glass'] for m in o.data.materials if m and m.name in S['mats'])): o.hide_render = True
    for k, L, o in P:
        if k[0] == 'decal': o.visible_diffuse = o.visible_glossy = o.visible_shadow = o.visible_transmission = False
    E = np.zeros((px, px, 3), np.float32); bg = sc.world.node_tree.nodes['Background'].inputs[1]; b0 = bg.default_value; g0 = [n.inputs[1].default_value for n in glows]
    for i in V: i['vl'] = np.zeros((len(i['a']['vi']), 3), np.float32)
    for turn, passes in ((0, {'DIRECT', 'INDIRECT'}), (1, {'INDIRECT'})): # own lamps, then the bounce of the key light
        for l in S['lights']: l.hide_render = bool(l['key']) != bool(turn)
        for n, v in zip(glows, g0): n.inputs[1].default_value = 0 if turn else v
        bg.default_value = 0 if turn else b0
        for k, L, o in P:
            if k[0] != 'decal': o.visible_shadow = not (turn and not k[1])
        im.pixels.foreach_set(np.zeros(px * px * 4, np.float32))
        for k, L, o in P:
            bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
            if k[0] == 'vert':
                bpy.ops.object.bake(type='DIFFUSE', pass_filter=passes, target='VERTEX_COLORS'); q = np.empty(len(o.data.loops) * 4, np.float32); o.data.color_attributes['lit'].data.foreach_get('color', q); q = q.reshape(-1, 4)[:, :3]; at = 0
                for i in L: n = len(i['idx']); t = np.empty((n, 3), np.float32); t[i['idx']] = q[at:at + n]; i['vl'] += t; at += n
            else: bpy.ops.object.bake(type='DIFFUSE', pass_filter=passes, target='IMAGE_TEXTURES', margin=3, margin_type='EXTEND', uv_layer='lm', use_clear=False)
        q = np.empty(px * px * 4, np.float32); im.pixels.foreach_get(q); E += q.reshape(px, px, 4)[:, :, :3]; print(f'  baked {("own lamps", "key bounce")[turn]} {time.time() - S["t"]:.0f} s')
    for i in V: i['vl'] *= math.pi
    unbury(M + V, V); [soften(i) for i in V if i['o'].get('soft')]; probe_scene(P, glows, g0, bg, b0); return calm(E * math.pi)
def soften(i, n=8):
    """evens out the light of a thing stored per vertex (tag soft): thin cloth with many small faces (1) would show the grain of the bake as coloured spots; on smooth paint (2) only the colour of the light is evened out"""
    a, d = i['a'], i['o'].data; nv = len(d.vertices); c = np.bincount(a['vi'], minlength=nv).clip(1)[:, None]; L = np.stack([np.bincount(a['vi'], i['vl'][:, k], nv) for k in range(3)], 1) / c; e = np.empty(len(d.edges) * 2, np.int32); d.edges.foreach_get('vertices', e); e = np.concatenate([e.reshape(-1, 2), e.reshape(-1, 2)[:, ::-1]]); g = np.bincount(e[:, 0], minlength=nv).clip(1)[:, None]
    for _ in range(n): L = .4 * L + .6 * np.stack([np.bincount(e[:, 0], L[e[:, 1], k], nv) for k in range(3)], 1) / g
    m = L.mean(1, keepdims=True); C = L.copy() # the eye forgives uneven brightness, not spots of pink and green: the colour comes from much further around
    for _ in range(60): C = .3 * C + .7 * np.stack([np.bincount(e[:, 0], C[e[:, 1], k], nv) for k in range(3)], 1) / g
    C = 1 + (C / np.maximum(C.mean(1, keepdims=True), 1e-6) - 1) * .75; own = i['vl'].mean(1, keepdims=True) if i['o'].get('soft') == 2 else m[a['vi']]; i['vl'] = (own * C[a['vi']]).astype(np.float32)
def unbury(A, V):
    """points of vertex-lit things that sit inside or behind something else (ends of pipes, feet, undersides) are black and would darken the whole edge: they take the light of their free neighbours"""
    from mathutils.bvhtree import BVHTree
    co, tr, own_ = [], [], []; at = 0; W = {}
    for n, i in enumerate(A):
        if i['decal']: continue
        a, X = i['a'], np.array(i['o'].matrix_world); w = a['co'] @ X[:3, :3].T + X[:3, 3]; W[id(i)] = n, w, X; co.append(w); tr.append(a['vi'][a['tri']] + at); own_.append(np.full(len(a['tri']), n)); at += len(w)
    if not co: return
    T = BVHTree.FromPolygons(np.concatenate(co).tolist(), np.concatenate(tr).tolist(), all_triangles=True); own_ = np.concatenate(own_); fixed = 0
    for i in V:
        a, d = i['a'], i['o'].data; n, w, X = W[id(i)]; nv = len(w); c = np.bincount(a['vi'], minlength=nv).clip(1); L = np.stack([np.bincount(a['vi'], i['vl'][:, k], nv) for k in range(3)], 1) / c[:, None]; l = L.max(1); N = np.stack([np.bincount(a['vi'], a['n'][:, k], nv) for k in range(3)], 1) @ np.linalg.inv(X[:3, :3]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        e = np.empty(len(d.edges) * 2, np.int32); d.edges.foreach_get('vertices', e); e = e.reshape(-1, 2); q = l[e]; e = np.where((q[:, :1] < q[:, 1:]), e, e[:, ::-1]); q = np.sort(q, 1); ln = np.linalg.norm(w[e[:, 0]] - w[e[:, 1]], axis=1); e = e[(q[:, 0] < .35 * q[:, 1]) & (q[:, 1] > .03) & (ln > .012)]; bad = set()
        for dark, free in e:
            if dark in bad: continue
            p, z = w[free] + N[free] * .003, w[dark] + N[dark] * .003; v = z - p; k = float(np.linalg.norm(v)); h = T.ray_cast(p.tolist(), (v / k).tolist(), k - .002)
            if h[2] is not None and own_[h[2]] != n: bad.add(int(dark))
        if not bad: continue
        fixed += len(bad); hid = np.zeros(nv, bool); hid[list(bad)] = True; g = np.empty(len(d.edges) * 2, np.int32); d.edges.foreach_get('vertices', g); g = np.concatenate([g.reshape(-1, 2), g.reshape(-1, 2)[:, ::-1]]); todo = hid.copy()
        for _ in range(8):
            u = g[todo[g[:, 0]] & ~todo[g[:, 1]]]
            if not len(u): break
            m = np.bincount(u[:, 0], minlength=nv); f = m > 0; L[f] = np.stack([np.bincount(u[:, 0], L[u[:, 1], k], nv) for k in range(3)], 1)[f] / m[f, None]; todo &= ~f
        s = hid[a['vi']]; i['vl'][s] = L[a['vi'][s]]
    print(f'  {fixed} hidden points relit, {time.time() - S["t"]:.0f} s')
def calm(E):
    """takes single bright dots and the grain out of the light sheet (Blender's denoiser as a compositor pass)"""
    px = len(E); l = E.max(2); n = np.sort(np.stack([np.roll(l, (y, x), (0, 1)) for y in (-1, 0, 1) for x in (-1, 0, 1)]), 0)[4]; k = l > 1.7 * n + .03; E = np.where(k[..., None], E * (n / np.maximum(l, 1e-6))[..., None], E); sc = bpy.data.scenes.new('calm'); im = bpy.data.images.new('grain', px, px, alpha=False, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; q = np.ones((px, px, 4), np.float32); q[..., :3] = E; im.pixels.foreach_set(q.reshape(-1)); im.update()
    p = os.path.join(tempfile.mkdtemp(), 'grain.exr'); im.filepath_raw = p; im.file_format = 'OPEN_EXR'; im.save(); im = bpy.data.images.load(p); im.colorspace_settings.name = 'Non-Color'; g = bpy.data.node_groups.new('calm', 'CompositorNodeTree'); g.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); a, b, c = g.nodes.new('CompositorNodeImage'), g.nodes.new('CompositorNodeDenoise'), g.nodes.new('NodeGroupOutput'); a.image = im; g.links.new(a.outputs[0], b.inputs[0]); g.links.new(b.outputs[0], c.inputs[0]); sc.compositing_node_group = g
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x = sc.render.resolution_y = px; sc.render.resolution_percentage = 100; sc.view_settings.view_transform = 'Raw'; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'; sc.render.filepath = p.replace('grain', 'calm'); cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; bpy.ops.render.render(write_still=True, scene=sc.name)
    r = bpy.data.images.load(sc.render.filepath); r.colorspace_settings.name = 'Non-Color'; q = np.empty(px * px * 4, np.float32); r.pixels.foreach_get(q); D = np.maximum(q.reshape(px, px, 4)[..., :3], 0); bpy.data.scenes.remove(sc); print(f'  grain: {k.mean() * 100:.2f} % dots, mean light {E.mean():.3f} -> {D.mean():.3f}, {time.time() - S["t"]:.0f} s'); return D if .8 < D.mean() / max(E.mean(), 1e-9) < 1.25 else E
def probe_scene(P, glows, g0, bg, b0):
    """everything on again for the picture of the surroundings"""
    for l in S['lights']: l.hide_render = False
    for n, v in zip(glows, g0): n.inputs[1].default_value = v
    bg.default_value = b0
    for k, L, o in P: o.visible_shadow = k[0] != 'decal' and bool(k[1])
def render(path, w, h, spp, exr=True):
    sc = bpy.context.scene; r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; sc.cycles.samples = spp; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'Standard' if exr else 'AgX'; r.image_settings.file_format = 'OPEN_EXR' if exr else 'PNG'
    if exr: r.image_settings.color_depth = '32'
    r.filepath = path; bpy.ops.render.render(write_still=True)
def camera(eye, at=None, fov=36):
    for d in bpy.data.meshes: 'Col' in d.color_attributes or d.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.ones(len(d.vertices) * 4, np.float32)) # plain ones count as white
    c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); bpy.context.scene.collection.objects.link(o); bpy.context.scene.camera = o; c.sensor_fit = 'VERTICAL'; c.angle = rad(fov); o.location = eye
    if at is not None: o.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    return o
def shots(tmp):
    f = lambda s: (lambda p: (p[0], -p[2], p[1]))([float(q) for q in s.split(',')])
    for i, a in enumerate(ARGS):
        if a == '--shot': e, t, v, p = ARGS[i + 1].split(' ', 3); camera(f(e), f(t), float(v)); render(os.path.abspath(p), 1280, 720, 96, False); print('SHOT', p)
def sheetpng(path, a):
    """8-bit picture written without PIL"""
    a = np.clip(np.round(a), 0, 255).astype(np.uint8); h, w, c = a.shape; raw = np.c_[np.zeros((h, 1), np.uint8), a.reshape(h, -1)].tobytes(); k = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d)); open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + k(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, {3: 2, 4: 6}[c], 0, 0, 0)) + k(b'IDAT', zlib.compress(raw, 3)) + k(b'IEND', b''))
def coded(E, path, top=None):
    """light values above 1 as the square root of their share of the brightest"""
    top = float(top or max(.5, np.percentile(E.max(2), 99.9))); q = np.sqrt(np.clip(E / top, 0, 1)) * 255; sheetpng(path, q + np.random.default_rng(1).uniform(-.5, .5, q.shape[:2])[..., None]); return top
def avif(src, dst, size, q): subprocess.run(['python', os.path.join(HERE, '..', 'tex.py'), dst, src, str(size), str(q)], check=True); return open(dst, 'rb').read()
def write(I, A, uvs, E, tmp, draft):
    out = arg('--out', os.path.join(WORK, 'pack')); os.makedirs(out, exist_ok=True); import io; blob = io.BytesIO(); files = {}
    def put(a): a = np.ascontiguousarray(a); o = blob.tell(); blob.write(a.tobytes()); blob.write(b'\0' * (-blob.tell() % 4)); return o
    enc = lambda q: planes(zig(np.diff(q.astype(np.int64), axis=0, prepend=np.zeros((1, q.shape[1]), np.int64))).T)
    names = list(S['mats']); used = set(); meshes = []; packed = {}; items = []; xf = []; lights = []; vmax = max([.5] + [float(np.percentile(i['vl'], 99.9)) for i in I if 'vl' in i])
    def part(d, a, slot, lm):
        sel = a['mi'][a['tp']] == slot; tri = a['tri'][sel].reshape(-1); lp = np.unique(tri); uv = a['uv']; u0 = uv[lp].min(0); ue = np.maximum(np.ptp(uv[lp], 0), 1e-6); q = np.round((uv - u0) / ue * 65535); q[:, 1] = 65535 - q[:, 1]; key = [a['vi'], *q.astype(np.int64).clip(0, 65535).T, *np.round(a['n'] * 127).astype(np.int64).T]
        if lm is not None: l2 = np.round(lm / np.maximum(lm.max(0), 1e-9) * 65535).astype(np.int64); l2[:, 1] = 65535 - l2[:, 1]; key += [*l2.T]
        K = np.stack(key, 1)[tri]; _, first, inv = np.unique(K, axis=0, return_index=True, return_inverse=True); ix = inv.reshape(-1); src = tri[first]
        def renum(ix, src): u, f = np.unique(ix, return_index=True); o = np.empty(len(src), np.int64); r = u[np.argsort(f)]; o[r] = np.arange(len(r)); return o[ix], src[r]
        ix, src = renum(ix, src); T = ix.reshape(-1, 3); T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]; assert len(src) < 65536, f'{d.name}: too many vertices for one mesh, split it'; ix, src = renum(T[walk(T)].reshape(-1), src); nv = len(src); pl = predictors(ix.reshape(-1, 3), nv); P = a['co'][a['vi'][src]]; P = np.stack([P[:, 0], P[:, 2], -P[:, 1]], 1); lo = P.min(0); un = max(1e-4, float(np.ptp(P, 0).max()) / 65000); qp = np.round((P - lo) / un).astype(np.int64); hw = np.r_[-1, np.maximum.accumulate(ix)[:-1]] + 1 - ix; N = a['n'][src]; N = np.stack([N[:, 0], N[:, 2], -N[:, 1]], 1); N = N / np.maximum(np.abs(N).sum(1, keepdims=True), 1e-9); O = N[:, :2]; O = np.where(N[:, 2:] < 0, (1 - np.abs(O[:, ::-1])) * np.where(O >= 0, 1, -1), O)
        h = dict(nv=nv, ni=len(ix), lo=[round(float(x), 5) for x in lo], u=un, i=put(planes(hw)), p=put(planes(zig(residual(qp, pl)).T)), n=put(zig8(residual(np.round(O * 127), pl, True)).T), uv=put(planes(zig(residual(q[src], pl)).T)), t=[round(float(x), 6) for x in (u0[0], -u0[1] - ue[1], ue[0], ue[1])])
        if lm is not None: h['l'] = put(enc(l2[src]))
        if a['col'] is not None: h['c'] = put(np.clip(np.round(a['col'][a['vi'][src]].clip(0, 1) ** (1 / 2.2) * 255), 0, 255).astype(np.uint8).T)
        meshes.append(h); return len(meshes) - 1, src
    tris = 0; order = {}
    for i in I:
        if i['role'] == 'ground': ground = i['rect'] if 'rect' in i else None; ge = i['ext']; continue
        o, a = i['o'], i['a']; X = np.array(o.matrix_world); C = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float); R = C @ X[:3, :3] @ C.T; t = C @ X[:3, 3]; tie = order.setdefault(o.name, len(order)) if i['role'] in ('piece', 'panel', 'spin') else -1
        for slot, m in enumerate(o.data.materials):
            if not (a['mi'] == slot).any(): continue
            mode = 'none' if not i['lit'] or S['mats'][m.name]['glow'] or S['mats'][m.name]['glass'] else i['mode']; k = (o.data, slot, mode == 'map')
            if k not in packed: packed[k] = part(o.data, a, slot, uvs[o.data] if mode == 'map' else None)
            me, src = packed[k]; used.add(m.name); it = [me, names.index(m.name), ('static', 'prop', 'piece', 'panel', 'spin').index(i['role']), i['seg'], i['cast'], tie, len(xf)]; xf.append(np.r_[R.T.reshape(-1), t]); tris += meshes[me]['ni'] // 3
            if mode == 'map': e = uvs[o.data].max(0); r = i['rect']; w, h = e[0] * r[2], e[1] * r[3]; it += [1, len(lights)]; lights.append([r[0], 1 - r[1] - h, w, h])
            elif mode == 'vert': # every thing has its own brightest value: on the scale of the lamps, dim colours would be rounded to pink and green
                q = i['vl'][src]; k = int(min(255, max(1, math.ceil(255 * math.sqrt(max(float(np.percentile(q, 99.9)), 1e-5) / vmax))))); it += [2, put(zig8(np.diff(np.round(np.sqrt(np.clip(q / (vmax * (k / 255) ** 2), 0, 1)) * 255).astype(int), axis=0, prepend=0)).T), o.get('rpm', 60), k]
            else: it += [0, 0]
            items.append(it + ([o.get('rpm', 60)] if i['role'] == 'spin' and mode != 'vert' else []))
    fx = put(np.array(xf, np.float32)); fl = put(np.array(lights or [[0, 0, 0, 0]], np.float32)); top = coded(E[::-1], os.path.join(tmp, 'light.png')); F = S['floor']
    files['light'] = avif(os.path.join(tmp, 'light.png'), os.path.join(tmp, 'light.avif'), 4096, 72)
    if S['arts']: files['art'] = avif(os.path.join(tmp, 'art.png'), os.path.join(tmp, 'art_a.avif'), 4096, 62)
    if F.get('paint'): files['paint'] = avif(os.path.join(tmp, 'paint.png'), os.path.join(tmp, 'paint_a.avif'), 2048, 58)
    ptop, pavg = 1, .3
    if '--nobake' not in ARGS:
        c = camera((0, 0, 1.3)); c.data.type = 'PANO'; c.data.panorama_type = 'EQUIRECTANGULAR'; c.rotation_euler = (rad(90), 0, rad(-90)); render(os.path.join(tmp, 'probe.exr'), 512, 256, 64 if draft else 512); im = bpy.data.images.load(os.path.join(tmp, 'probe.exr')); q = np.empty(512 * 256 * 4, np.float32); im.pixels.foreach_get(q); q = np.clip(q.reshape(256, 512, 4)[:, :, :3], 0, 24); w = np.sin((np.arange(256) + .5) / 256 * math.pi)[:, None]; pavg = float((q @ [.3, .59, .11] * w).sum() / w.sum() / 512); ptop = coded(q[::-1], os.path.join(tmp, 'probe.png'), 24); files['probe'] = avif(os.path.join(tmp, 'probe.png'), os.path.join(tmp, 'probe.avif'), 512, 80)
    raw = zlib.compress(blob.getvalue(), 9); at = 0; tex = {}; body = b''
    for k, b in [('geo', raw), *files.items()]: tex[k] = [len(body), len(b)]; body += b + b'\0' * (-len(b) % 4)
    H = dict(v=1, id=S['id'], look=S['look'], mats=[dict(S['mats'][n], name=n) for n in names], meshes=meshes, items=items, xf=[fx, len(xf)], rects=[fl, len(lights)], top=top, vtop=vmax, ptop=ptop, pavg=pavg, files=tex, shafts=S['shafts'], floor=dict(tile=F['tile'], scale=F['scale'], tint=F['tint'], rough=F['rough'], size=F['size'], light=[ground[0], 1 - ground[1] - ge[1] * ground[3], ge[0] * ground[2], ge[1] * ground[3]]), tiles=sorted({S['mats'][n]['tile'] for n in used if S['mats'][n]['tile']} | {F['tile']}))
    h = zlib.compress(json.dumps(H, separators=(',', ':'), ensure_ascii=False, default=float).encode(), 9); p = os.path.join(out, S['id'] + '.bin'); open(p, 'wb').write(struct.pack('<I', len(h)) + h + b'\0' * (-len(h) % 4) + body)
    calls, loose = (len({(i[1], i[2] if i[2] else 0, i[3] if i[2] else -1, i[4], i[7], i[5] if i[2] != 2 or apart else 0) for i in items}) for apart in (0, 1)); print(f"PACK {p}: {os.path.getsize(p) / 1024:.0f} KB (geometry {len(raw) / 1024:.0f}, header {len(h) / 1024:.0f}, " + ', '.join(f'{k} {len(b) / 1024:.0f}' for k, b in files.items()) + f"), {tris} triangles, about {calls} draw calls ({loose} once everything is smashed), tiles {H['tiles']}, {time.time() - S['t']:.0f} s")
    for t in H['tiles']: pack_tile(t, out)
def pack_tile(name, out):
    p = os.path.join(TILES, name); d = os.path.join(out, f't_{name}.bin')
    if not os.path.exists(p + '_color.png'): return
    if os.path.exists(d) and os.path.getmtime(d) > max(os.path.getmtime(p + f'_{c}.png') for c in ('color', 'normal', 'orm')): return
    from subprocess import run; run(['python', os.path.join(HERE, 'atlas.py'), '--tile', p, d], check=True)
