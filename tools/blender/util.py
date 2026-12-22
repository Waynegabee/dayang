# Shared helpers for the character build scripts (run inside Blender).
import bpy, numpy as np, math
from mathutils import Vector, Matrix

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene; s.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA'):
        try: p.compute_device_type = t; p.get_devices(); break
        except Exception: pass
    for d in p.devices: d.use = d.type != 'CPU'
    s.cycles.device = 'GPU'; return s

def mesh_obj(name, v, f, l=None, uv=None, col=None, smooth=True, coll=None):
    """v (n,3), f flat corner list + l corner counts, or f as (m,k) array; uv per corner"""
    v = np.asarray(v, np.float32); f = np.asarray(f, np.int32)
    if l is None: l = np.full(len(f), f.shape[1], np.int32); f = f.reshape(-1)
    m = bpy.data.meshes.new(name); m.vertices.add(len(v)); m.vertices.foreach_set('co', v.reshape(-1))
    m.loops.add(len(f)); m.loops.foreach_set('vertex_index', f); m.polygons.add(len(l))
    m.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(l)[:-1]].astype(np.int32))
    m.update(calc_edges=True); m.validate()
    if uv is not None: m.uv_layers.new(name='UV').data.foreach_set('uv', np.asarray(uv, np.float32).reshape(-1))
    if col is not None:
        a = m.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); c = np.ones((len(v), 4), np.float32); c[:, :3] = col; a.data.foreach_set('color', c.reshape(-1))
    m.shade_smooth() if smooth else m.shade_flat()
    o = bpy.data.objects.new(name, m); (coll or bpy.context.scene.collection).objects.link(o); return o

def verts(o):
    m = o.data if hasattr(o, 'data') else o; a = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', a); return a.reshape(-1, 3)
def set_verts(o, v): o.data.vertices.foreach_set('co', np.asarray(v, np.float32).reshape(-1)); o.data.update()

def material(name, color=(.8, .8, .8), rough=.6, metal=0, vcol=False, sss=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (.012, .004, .002)
    if vcol: n = m.node_tree.nodes.new('ShaderNodeVertexColor'); n.layer_name = 'Col'; m.node_tree.links.new(n.outputs['Color'], b.inputs['Base Color'])
    return m

def studio(s, w=700, h=900, samples=32):
    s.render.resolution_x, s.render.resolution_y = w, h; s.cycles.samples = samples; s.cycles.use_denoising = True
    s.view_settings.view_transform = 'AgX'; s.render.image_settings.file_format = 'JPEG'; s.render.image_settings.quality = 88
    wd = bpy.data.worlds.new('w'); s.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.10, .12, .13, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 1
    for n, loc, e, sz, c in (('key', (2.2, -3, 3.2), 260, 1.4, (1, .93, .84)), ('fill', (-3, -2.4, 1.4), 70, 2.5, (.8, .9, 1)), ('rim', (-1.4, 3, 2.8), 260, 1.2, (.85, .93, 1))):
        L = bpy.data.lights.new(n, 'AREA'); L.energy = e; L.size = sz; L.color = c; o = bpy.data.objects.new(n, L); o.location = loc
        o.rotation_euler = (Vector((0, 0, 1.1)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); s.collection.objects.link(o)

def shoot(s, path, eye, at, lens=70):
    c = s.camera
    if not c: c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(c); s.camera = c
    c.data.lens = lens; c.data.clip_start = .01; c.location = eye; c.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    s.render.filepath = path; bpy.ops.render.render(write_still=True)
