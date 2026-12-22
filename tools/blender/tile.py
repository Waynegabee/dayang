import sys; from PIL import Image
out, cols, *fs = sys.argv[1:]; cols = int(cols); I = [Image.open(f).convert('RGB') for f in fs]; w, h = I[0].size
o = Image.new('RGB', (cols * w, -(-len(I) // cols) * h))
for i, m in enumerate(I): o.paste(m.resize((w, h)), ((i % cols) * w, (i // cols) * h))
if o.width > 2400: o = o.resize((2400, o.height * 2400 // o.width))
o.save(out, quality=88)
