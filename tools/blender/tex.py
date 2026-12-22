# python tex.py out.avif in.png maxSize quality   (AVIF 4:4:4: half the error of WebP on normal maps at a smaller size; *_a.avif keeps alpha)
import sys; from PIL import Image
o, i, s, q = sys.argv[1:]; m = Image.open(i).convert('RGBA' if o.endswith('_a.avif') else 'RGB'); s = int(s)
if max(m.size) > s: m = m.resize((m.width * s // max(m.size), m.height * s // max(m.size)), Image.LANCZOS)
m.save(o, quality=int(q), speed=5, subsampling='4:4:4')
