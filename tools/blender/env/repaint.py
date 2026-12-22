"""Put new painted pictures (signs, posters, backdrops, ground paint) and the colours given in begin() into a pack whose light is already baked, for changes that touch only these and no object.

python tools/blender/env/repaint.py <pack built with --nobake> <baked pack to change>"""
import sys, json, struct, zlib


def read(p):
    b = open(p, 'rb').read(); n = struct.unpack('<I', b[:4])[0]; H = json.loads(zlib.decompress(b[4:4 + n])); o = (4 + n + 3) // 4 * 4
    return H, {k: b[o + a:o + a + l] for k, (a, l) in H['files'].items()}


new, old = read(sys.argv[1]), read(sys.argv[2])
for k in ('mats', 'meshes', 'items', 'rects', 'floor', 'tiles'):
    a, b = (json.dumps(x[0].get(k)) for x in (new, old))
    assert a == b, f'{k} differ: more than a picture has changed, bake again'
H, F = old; done = [k for k in ('art', 'paint') if new[1].get(k) != F.get(k)]
for k in done: F[k] = new[1][k]
H['pavg'] = new[0]['pavg']; H['look'] = new[0]['look']; H['id'] = zlib.crc32(b''.join(F.values())) if isinstance(H['id'], int) else H['id']; body = b''; H['files'] = {}
for k, v in F.items(): body += b'\0' * (-len(body) % 4); H['files'][k] = [len(body), len(v)]; body += v
h = zlib.compress(json.dumps(H, separators=(',', ':'), ensure_ascii=False).encode(), 9); open(sys.argv[2], 'wb').write(struct.pack('<I', len(h)) + h + b'\0' * (-(4 + len(h)) % 4) + body); print('new pictures:', done or 'none', len(body) >> 10, 'KB')
