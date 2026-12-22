# Pulls the CC0 realistic male/female bodies (Blender Studio "Human Base Meshes", Dan Ulrich) out of the bundle
# as plain arrays: low (level 0 on the sculpted surface), high (multires level L), UVs, faces, face sets.
# blender -b --factory-startup -P tools/blender/extract_base.py -- <human_base_meshes_bundle.blend> <out dir>
import bpy, sys, os, numpy as np
src, out = sys.argv[sys.argv.index('--') + 1:][:2]
LV = 3
names = ['GEO-body_male_realistic', 'GEO-body_female_realistic']
want = names + [n + e for n in names for e in ('.eye.L', '.eye.R')]
with bpy.data.libraries.load(src) as (a, b): b.objects = [n for n in a.objects if n in want]
for o in bpy.data.objects:
    if o.name in want and o.name not in bpy.context.scene.collection.objects: bpy.context.scene.collection.objects.link(o)
def grab(o):
    dg = bpy.context.evaluated_depsgraph_get(); m = o.evaluated_get(dg).to_mesh(); n = len(m.vertices)
    co = np.empty(n * 3, np.float32); m.vertices.foreach_get('co', co); fv = np.empty(len(m.loops), np.int32); m.loops.foreach_get('vertex_index', fv)
    ls = np.empty(len(m.polygons), np.int32); m.polygons.foreach_get('loop_total', ls)
    uv = np.empty(len(m.loops) * 2, np.float32); m.uv_layers.active.data.foreach_get('uv', uv)
    fs = m.attributes.get('.sculpt_face_set'); f = np.zeros(len(m.polygons), np.int32)
    if fs: fs.data.foreach_get('value', f)
    return co.reshape(-1, 3), fv, ls, uv.reshape(-1, 2), f
for n, tag in zip(names, 'mf'):
    o = bpy.data.objects[n]; md = next(m for m in o.modifiers if m.type == 'MULTIRES'); d = {}
    md.levels = LV; hi = grab(o); md.levels = 0; lo = grab(o)
    off = np.array(o.location)
    d.update(hi_v=hi[0], hi_f=hi[1], hi_l=hi[2], hi_uv=hi[3], hi_s=hi[4], lo_v=hi[0][:len(lo[0])], lo_f=lo[1], lo_l=lo[2], lo_uv=lo[3], lo_s=lo[4], lo_flat=lo[0])
    print('BASE', tag, 'lo', lo[0].shape, 'hi', hi[0].shape, 'quads', set(lo[2]), 'rot', tuple(o.rotation_euler), 'scale', tuple(o.scale), 'drift', np.abs(hi[0][:len(lo[0])] - lo[0]).max())
    for s in 'LR':
        e = bpy.data.objects[n + '.eye.' + s]; g = grab(e); M = np.array(e.matrix_world); v = g[0] @ M[:3, :3].T + M[:3, 3] - off
        d.update({f'eye{s}_v': v, f'eye{s}_f': g[1], f'eye{s}_l': g[2], f'eye{s}_uv': g[3]}); print('EYE', tag, s, v.mean(0), v.min(0), v.max(0))
    np.savez_compressed(os.path.join(out, f'base_{tag}.npz'), **d)
