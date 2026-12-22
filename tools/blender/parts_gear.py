# Shoes, gloves, hand wraps and accessories → blender_src/parts/<id>/gear.blend + gear_{color,normal,orm}.png
# blender -b --factory-startup -P tools/blender/parts_gear.py -- --ids tuna,scale [--quick]
import os, sys, argparse, time; sys.path.insert(0, os.path.dirname(__file__))
from gearkit import *; from cast import CAST; import gear_shoes as SH
a = argparse.ArgumentParser(); a.add_argument('--ids', required=True); a.add_argument('--only', default='shoes,hands,acc'); a.add_argument('--quick', action='store_true'); A = a.parse_args(sys.argv[sys.argv.index('--') + 1:])
for cid in A.ids.split(','):
    t0 = time.time(); s = reset(); b = build(CAST[cid]); g = Gear(cid, ssaa=1 if A.quick else 2)
    if 'shoes' in A.only: import gear_designs as D; D.SHOES[cid](g, b)
    if 'hands' in A.only: import gear_hands as H; H.HANDS[cid](g, b) if cid in H.HANDS else None
    if 'acc' in A.only: import gear_acc as C; [f(g, b) for f in C.ACC.get(cid, [])]
    g.save(preview=A.quick); print('TIME', cid, round(time.time() - t0, 1))
