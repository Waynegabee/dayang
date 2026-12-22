"""Pictures of single props: blender -b --factory-startup -P look.py -- --module props_street --names stool,table [--args "{'color': '#c23a2c'}"] --out sheet.png [--yaw 30] [--pitch 12] [--w 1600 --h 700]
Each name is a function without needed arguments that returns objects built round the origin, front to -y, standing on z = 0. Prints size and triangles of each."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit, importlib, tempfile; from kit import *
begin('garage', amb=('#aab2bd', .55)); M = importlib.import_module(arg('--module')); x = 0; row = []
for n in arg('--names').split(','):
    r = getattr(M, n)(**(eval(arg('--args', '{}')))); a, b = size(r); print(f'{n}: {b[0] - a[0]:.2f} x {b[1] - a[1]:.2f} x {b[2] - a[2]:.2f} m, {tris(r)} triangles, {len(everything(r))} objects'); move(r, (x - a[0], 0, 0)); x += b[0] - a[0] + .25; row.append((a, b))
floor('concrete', 3, '#b9b9b6'); mat('ground', 'concrete', '#c9c9c4', 3); plane(60, 60, m='ground', lie=True); h = max(b[2] for a, b in row); w = x - .25; d = max(b[1] - a[1] for a, b in row); y = rad(float(arg('--yaw', 28))); p = rad(float(arg('--pitch', 14))); W, H = int(arg('--w', 1600)), int(arg('--h', 700))
light('area', (w / 2 - 2.6, -3.4, h + 2.6), '#fff1de', 60, 1.6, (w / 2, 0, h * .4)); light('area', (w / 2 + 3.4, -1.2, h + 1.2), '#bcd4ff', 22, 1.2, (w / 2, 0, h * .5)); light('area', (w / 2, 3.2, h + 2), '#ffffff', 26, 1.4, (w / 2, 0, h * .5))
tmp = tempfile.mkdtemp(); kit.atlas(tmp); f = 26; ww = abs(w * math.cos(y)) + d * abs(math.sin(y)) + .3; D = max(ww / 2 / math.tan(rad(f / 2)) / (W / H), (h * 1.12 + d * math.sin(p)) / 2 / math.tan(rad(f / 2))) + d / 2; c = (w / 2, 0, h * .48); camera((c[0] + math.sin(y) * math.cos(p) * D, c[1] - math.cos(y) * math.cos(p) * D, c[2] + math.sin(p) * D), c, f); render(os.path.abspath(arg('--out')), W, H, 96, False); print('PICTURE', arg('--out'))
