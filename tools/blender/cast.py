# One entry per fighter. Body numbers are multipliers on the fitted base body; colours follow src/game/roster.js.
CAST = {
 'tuna':     dict(sex='m', tone='#b97a50', body=dict(shoulder=.012, arm=1.24, fore=1.24, leg=1.16, calf=1.12, neck=1.30, chest=(1.22, 1.24), waist=(1.36, 1.38), hip=(1.20, 1.16), belly=.75, muscle=.55, hand=1.12, trap=.8)),
 'scale':    dict(sex='f', tone='#c99268', body=dict(shoulder=-.012, arm=1.16, fore=1.12, leg=1.12, calf=1.10, neck=1.10, chest=(1.12, 1.10), waist=(1.24, 1.20), hip=(1.12, 1.10), belly=.18, muscle=.8, hand=1.02)),
 'wrench':   dict(sex='m', tone='#bd8458', body=dict(shoulder=0, arm=1.08, fore=1.10, leg=1.03, calf=1.02, neck=1.08, chest=(1.05, 1.04), waist=(1.0, 1.0), hip=(1.0, 1.0), belly=0, muscle=1.35, trap=.3)),
 'ice':      dict(sex='m', tone='#d3a27c', body=dict(shoulder=.004, arm=1.10, fore=1.06, leg=1.02, calf=1.04, neck=1.10, chest=(1.07, 1.03), waist=(.94, .96), hip=(.97, .98), belly=0, muscle=1.7, trap=.45)),
 'basil':    dict(sex='f', tone='#d9a57c', body=dict(shoulder=-.026, arm=.98, fore=.98, leg=1.03, calf=1.05, neck=.98, chest=(.97, .95), waist=(.98, .98), hip=(1.0, 1.0), belly=0, muscle=1.25, hand=.97)),
 'lucky':    dict(sex='m', tone='#c48b5e', body=dict(shoulder=-.004, arm=1.05, fore=1.04, leg=1.03, calf=1.0, neck=1.08, chest=(1.05, 1.08), waist=(1.17, 1.20), hip=(1.06, 1.06), belly=.42, muscle=.55)),
 'drum':     dict(sex='m', tone='#a9693f', body=dict(shoulder=.012, arm=1.24, fore=1.20, leg=1.10, calf=1.08, neck=1.26, chest=(1.17, 1.14), waist=(1.10, 1.08), hip=(1.05, 1.04), belly=.05, muscle=1.6, hand=1.06, trap=1)),
 'landlord': dict(sex='m', tone='#cf9c78', body=dict(shoulder=.010, arm=1.10, fore=1.08, leg=1.04, calf=1.0, neck=1.12, chest=(1.12, 1.10), waist=(1.10, 1.10), hip=(1.04, 1.04), belly=.12, muscle=.8, hand=1.04, trap=.4)),
}
# The custom fighter: CUSTOM.build order in src/game/roster.js (slim, fit, big, heavy, small). Every item is made once on me_m (build 1); me_pack.py / baked.js move it to the other nine bodies.
ME = {
 'm': [dict(shoulder=-.012, arm=.87, fore=.90, leg=.87, calf=.90, neck=.92, chest=(.91, .90), waist=(.85, .88), hip=(.89, .91), muscle=1.25),
       dict(shoulder=.002, arm=1.10, fore=1.08, leg=1.04, calf=1.03, neck=1.10, chest=(1.07, 1.05), waist=(1.0, 1.0), hip=(1.0, 1.0), muscle=1.4, trap=.35),
       dict(shoulder=.026, arm=1.42, fore=1.28, leg=1.25, calf=1.17, neck=1.36, chest=(1.28, 1.20), waist=(1.17, 1.14), hip=(1.11, 1.09), belly=.05, muscle=1.4, trap=1.1, hand=1.06),
       dict(shoulder=.022, arm=1.50, fore=1.30, leg=1.40, calf=1.26, neck=1.46, chest=(1.36, 1.32), waist=(1.74, 1.50), hip=(1.46, 1.28), belly=1.35, muscle=.4, trap=.6, hand=1.07),
       dict(shoulder=-.016, arm=.96, fore=.97, leg=.96, calf=.98, neck=.98, chest=(.95, .94), waist=(.94, .94), hip=(.95, .96), muscle=1.1)],
 'f': [dict(shoulder=-.034, arm=.86, fore=.90, leg=.88, calf=.92, neck=.92, chest=(.91, .92), waist=(.87, .90), hip=(.90, .92), muscle=1.1),
       dict(shoulder=-.018, arm=1.04, fore=1.02, leg=1.05, calf=1.05, neck=1.0, chest=(1.02, 1.0), waist=(1.0, 1.0), hip=(1.02, 1.02), muscle=1.25),
       dict(shoulder=.006, arm=1.34, fore=1.23, leg=1.26, calf=1.17, neck=1.20, chest=(1.21, 1.13), waist=(1.18, 1.13), hip=(1.15, 1.12), muscle=1.3, trap=.5, hand=1.04),
       dict(shoulder=.002, arm=1.48, fore=1.30, leg=1.40, calf=1.28, neck=1.32, chest=(1.33, 1.26), waist=(1.74, 1.46), hip=(1.43, 1.28), belly=1.05, muscle=.5, hand=1.05),
       dict(shoulder=-.034, arm=.94, fore=.95, leg=.97, calf=1.0, neck=.95, chest=(.93, .92), waist=(.94, .94), hip=(.96, .96), muscle=1.1)],
}
for k in 'mf': CAST['me_' + k] = dict(sex=k, tone='#d09a70', body=ME[k][1])
# Faces: handles of face.py in millimetres on top of its shared adaptation; eyeS, lipS, noseS, noseW are factors.
FACE = {
 'tuna':     dict(wide=.055, cheekX=4, cheekY=1.0, fat=6.5, jowl=5.5, jawW=5, under=7, chinW=5, alar=2.2, noseW=(1.02, 1, 1), tipFat=2.2, tipY=-1.5, bridge=-1.4, bridgeW=1.6, browY=3.2, browZ=-2.4, browIn=-1, hood=3.0, open=-3.2, openLow=-1.3, tilt=.8, bag=1.8, eyeS=1.0, mouthW=-2, muzzle=-1.2, upLip=-.6, loLip=-.6, lipS=(1.0, 1.0, .82), fold=1.0),
 'scale':    dict(cheekX=2.6, cheekY=2.6, hollow=1.8, browOut=2.0, browZ=1.0, browY=-.8, tilt=2.0, long=1.4, eyeS=1.15, seal=2.0, open=-4.2, openLow=-1.0, jawW=-2.2, chinY=.6, chinW=-2, lipS=(.96, 1.04, 1.02), noseW=(.87, 1, 1), tipFat=-.8, alar=-.8, bridge=1.0, hood=-.2),
 'wrench':   dict(hollow=4.0, cheekX=2.0, cheekY=1.2, jawW=2.2, jawEdge=1.8, chinY=2.2, chinW=1, chinZ=1.5, dorsum=1.6, browY=1.4, browZ=-1.2, eyeS=1.09, open=-3.3, openLow=-1.2, tilt=1.2, noseW=(.94, 1, 1), mouthW=-1, muzzle=-.6, upLip=-.4, loLip=-.3, lipS=(1.0, 1.0, .86), asym=[('corner', 1, 2.4), ('mouthW', 1, 1.4), ('browZ', -1, 1.8), ('open', 1, -.5)]),
 'ice':      dict(mix=.30, hollow=3.2, cheekX=2.0, cheekY=2.0, jawW=.6, jawEdge=1.2, chinY=1.2, chinW=-1.5, bridge=1.5, noseW=(.86, 1, 1), tipFat=-.6, browZ=-1.0, browY=.4, eyeS=1.14, open=-3.7, openLow=-1.4, tilt=1.6, long=1.4, lipS=(.94, 1.04, .98), hood=.6),
 'basil':    dict(len=-4.5, jawW=-8.5, jawEdge=-2.2, chinW=-4.5, chinZ=-1, chinY=.4, hollow=1.8, apple=1.8, cheekX=-.8, eyeS=1.24, seal=2.1, open=-3.5, openLow=-0.9, tilt=1.8, long=.6, noseS=(.84, .92, .90), noseW=(.86, 1, 1), tipFat=-.8, alar=-.8, tipZ=2.0, bridge=-.2, lipS=(.92, 1.10, 1.10), corner=1.4, cupid=.4, browZ=1.4, browY=-1.5, hood=-.4),
 'lucky':    dict(wide=.015, fat=4.8, apple=2.6, jowl=2, jawW=.5, under=3, chinY=-1.4, chinW=0, tipY=5.0, dorsum=4.0, bridge=2.4, tipZ=-1.6, tipFat=1.2, alar=1.6, eyeS=1.02, open=-3.4, openLow=-1.5, tilt=2.4, long=1.8, hood=1.6, corner=2.4, mouthW=.5, lipS=(1.0, 1, .84), browOut=1.8, bag=1.0, fold=.8),
 'drum':     dict(wide=.03, cheekX=4.5, cheekY=1.6, jawW=6.5, jawZ=2, jawEdge=2.5, chinW=5, chinY=2, browY=4.2, browZ=-3.2, browIn=-1, noseW=(1.01, 1, 1), alar=1.6, tipFat=1.6, bridgeW=1.6, eyeS=1.04, open=-3.2, openLow=-1.3, hood=1.6, tilt=1.0, mouthW=-1.5, muzzle=-1.2, upLip=-.7, loLip=-.6, lipS=(1.0, 1.0, .82), under=2),
 'landlord': dict(len=5.5, wide=-.02, hollow=5.0, cheekX=2.2, cheekY=1.8, chinZ=2, chinY=2.2, chinW=0, bridge=2.8, dorsum=2.8, tipY=2.5, tipZ=-2.4, noseW=(.90, 1, 1), browY=2.6, browZ=-1.2, browOut=1.8, eyeS=1.04, open=-3.6, openLow=-1.4, hood=2.2, tilt=1.0, bag=1.8, mouthW=-1, lipS=(1.0, .94, .74), corner=-1.0, fold=3.0, jawEdge=1.6, jowl=.8),
 'me_m':     dict(mix=.10, len=-2.0, wide=-.022, hollow=1.6, cheekX=.4, cheekY=1.2, apple=.6, jawW=1.6, jawEdge=2.8, chinY=2.6, chinZ=1.4, chinW=1.8, bridge=1.8, dorsum=.4, noseW=(.86, 1, 1), tipFat=-.4, tipZ=1.0, browY=1.4, browZ=-1.6, browIn=-.4, eyeS=1.16, open=-2.7, openLow=-.9, tilt=.4, long=1.4, corner=1.7, mouthW=-1.2, lipS=(.95, 1.0, .90), hood=.1),
 'me_f':     dict(len=-3.4, wide=-.015, jawW=-6.5, jawEdge=-1.4, chinW=-2.6, chinY=1.8, chinZ=.8, hollow=.2, apple=1.8, cheekX=-.4, cheekY=.4, eyeS=1.21, seal=2.0, open=-3.5, openLow=-.9, tilt=.9, long=1.2, noseS=(.90, .95, .94), noseW=(.88, 1, 1), tipFat=-.6, alar=-.5, tipZ=1.2, bridge=.8, lipS=(.93, 1.0, .88), corner=1.8, hood=.8, browZ=-.4, browY=-1.0),
}
for k, f in FACE.items(): CAST[k]['face'] = f
# What parts_skin.py needs to know (iris in linear RGB, lashes in mm); painted looks live in skin_look.py.
SKIN = {
 'tuna': dict(lash=3.6, lash_n=18, iris=(.050, .024, .012)), 'scale': dict(lash=7.4, lash_n=36, lash_low=24, lash_w=.34, iris_s=1.08, iris=(.060, .028, .014)), 'wrench': dict(lash=4.6, lash_n=24, iris=(.075, .036, .016)), 'ice': dict(lash=5.0, lash_n=26, iris=(.15, .20, .235)),
 'basil': dict(lash=8.6, lash_n=42, lash_low=26, lash_w=.36, iris_s=1.13, iris=(.105, .050, .021)), 'lucky': dict(lash=4.0, lash_n=22, iris=(.055, .026, .013)), 'drum': dict(lash=4.6, lash_n=24, iris=(.045, .021, .011)), 'landlord': dict(lash=3.6, lash_n=18, iris=(.060, .036, .022)),
 'me_m': dict(lash=4.8, lash_n=26, iris_s=1.07, iris=(.070, .034, .015)), 'me_f': dict(lash=6.2, lash_n=32, lash_low=16, lash_w=.27, iris_s=1.08, iris=(.060, .028, .013)),
}
for k, f in SKIN.items(): CAST[k]['skin'] = f
