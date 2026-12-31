"""Things of the homes (i67_*) and the school (i4_*): convert/blend.sh art/models/rooms_67.py [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rooms_66 import *

def bench(m):
    """The long low board of pale wood."""
    w = 'd8a45c'; m.box((-.33, -1.33, 0), (.33, 1.33, .12), F('4a4c58'), .012); m.box((-.35, -1.35, .10), (.35, 1.35, .60), F('5e606c'), .015)
    for y in (-1.31, 0, 1.31): m.box((-.375, y - .06, .02), (.375, y + .06, .62), F(w), .015)
    m.box((-.385, -1.385, .58), (.385, 1.385, .655), F(tone(w, .85)), .018)
    for i in range(5): x = -.375 + i*.15; m.box((x + .004, -1.38, .62), (x + .146, 1.38, .695), F(tone(w, (1.10, 1.18, 1.06, 1.16, 1.12)[i])), .012)
def side_desk(m):
    m.box((-.46, -.46, .02), (.46, .46, .06), F('5c5e6a'), .01); m.box((-.40, .20, .10), (.40, .38, .62), F('4a4c58'), .01)
    for x in (-1, 1):
        for y in (-1, 1): m.box((x*.41 - .05, y*.41 - .05, .02), (x*.41 + .05, y*.41 + .05, .62), F('8c8f9a'), .012)
    m.box((-.48, -.48, .56), (.48, .48, .68), F('a4a7b2'), .02); m.box((-.50, -.50, .66), (.50, .50, .75), F('b89868'), .025); m.box((-.42, -.42, .742), (.42, .42, .758), F('caac7c'), .006)
def sun(m):
    """The classroom's windows with the sky behind them, set close before the wall (the frames are part of map853)."""
    for x, s in ((-15.25, 90), (2.25, -90)):
        for y in (-.5, 3.5, 7.56):
            M = place(x, y, 0, s); L = 1.62; k = dict(M=M)
            m.box((-L/2 + .02, -.022, 1.30), (L/2 - .02, -.010, 2.56), 'glass', 0, **k)
            for u, v in ((-.60, .22), (-.28, .10), (.18, .22)): m.quad([(u, -.026, 1.34), (u + v, -.026, 1.34), (u + v + .35, -.026, 2.52), (u + .35, -.026, 2.52)], 'window', **k)
E67 = dict(i67_2=SAME['tv'], i67_3=stairs_up, i67_4=SAME['down'], i67_5=table_8, i67_8=SAME['chair'], i67_11=SAME['shelf'], i67_12=lambda m: cupboard(On(m, back(.5)), 1.72, .5, 2.0, '3c7c64', 2, 3, 4, 4, ('9cd0d0', 'c4e0e0', 'e0d8b8')), i67_14=lambda m: drawers(On(m, back(.5)), .74, .5, 2.0, 'd8b070', '9c4458', 3, 1), i67_15=SAME['books'], i67_17=SAME['sink'], i67_18=SAME['fridge'],
           i67_19=SAME['plant'], i67_20=SAME['bin'], i67_25=SAME['window'], i67_33=bench, i67_35=lambda m: bouquet(On(m, place(0, 0, .15))), i67_74=side_desk, i67_77=SAME['picture'], i67_95=stool_cushion, i4_19=SAME['plant'], i4_149=sun)
if __name__ == '__main__': make(E67)
