from kit import *
def a(): return [box(.5, .4, .3, m='plastic:#c23a2c', bevel=.02, seg=2), cyl(.1, .5, 24, (0, 0, .3), 'chrome'), tube([(-.2, -.3, 0), (-.2, -.3, .6), (.3, -.3, .6)], .02, 8, 'painted:#3a6f9c', round_=.12)]
def b(): return [sheet(1, 1, (0, 0, 0), 'zinc', kind='trap', pitch=.2, amp=.02), sheet(1, 1, (1.1, 0, 0), 'painted:#5c8a6a', kind='slat', pitch=.1), sheet(1, 1, (2.2, 0, 0), 'zinc')]
def c(): return [letters('打烊', .4, .05, (0, 0, .2), 'satin:#e2ab2f'), extrude([(-.4, 0), (.4, 0), (.3, .15), (-.3, .15)], .3, m='wood', bevel=.01), lathe([(0, .3), (.1, .3), (.12, .34), (.05, .5), (.03, .7), (0, .7)], 24, (.6, 0, 0), 'gloss:#2a6b5c')]
def d(): return [sign('冰', .5, .5, (0, 0, .3), glow=1.5, both=True), join([box(.2, .2, .2, m='rubber'), box(.2, .2, .2, (.3, 0, 0), 'plastic:#e2ab2f')]), decal('poster', .3, .4, (.6, 0, .2), title='徵人')]
