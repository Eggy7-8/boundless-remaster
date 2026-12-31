"""Castelia avenue lamp arms and glazed doors."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from house_parts import *
import houses_52 as town
from houses_46 import paint, GREEN, GREEN2

def glazed_doors(n):      # two dark leaves with cream and mint panes
    m = Model(n); w, k = 'planks__4a2a1c', 'planks__2e1a14'; z0, z1 = .51, 3.01
    m.box((-.05, -.10, z0), (.05, .10, z1), k, .015)
    for s in (-1, 1):
        a, b = sorted((s*.03, s*1.5)); Z = ((.24, .56, 'window__a8d4d0'), (.68, 1.16, 'window__ecead0'), (1.32, 1.66, 'window__9cdcbc'), (1.78, 2.36, 'window__f0eebc'))
        for u, v in ((a, a + .26), (b - .26, b)): m.box((u, -.075, z0), (v, .075, z1), w, .018, turn=True)
        E = [0, *(q for p in Z for q in p[:2]), 2.5]
        for u, v in zip(E[::2], E[1::2]): m.box((a + .24, -.07, z0 + u), (b - .24, .07, z0 + v), w, .016)
        for p, q, c in Z:
            m.box((a + .25, -.018, z0 + p), (b - .25, .018, z0 + q), c, 0)
            for y in (-1, 1):
                for u, v in (((a + .25, p), (a + .30, q)), ((b - .30, p), (b - .25, q)), ((a + .25, p), (b - .25, p + .045)), ((a + .25, q - .045), (b - .25, q))): m.box((u[0], y*.02, z0 + u[1]), (v[0], y*.05, z0 + v[1]), k, .008, segments=1)
        for y in (-1, 1): m.tube([(s*.17, y*.07, 1.45), (s*.17, y*.13, 1.47), (s*.17, y*.13, 2.0), (s*.17, y*.07, 2.02)], .022, paint('c89a44'), 8)
    m.save(ao=.7)
def street_lamps(n):      # tall posts with a long arm over the road
    m = Model(n); g, l = paint(GREEN), paint(GREEN2)
    for x, y, z, hx, hy in ((23.62, -45.62, .49, 23.17, -42.60), (-1.745, -39.98, .49, .30, -37.70), (-10.195, -28.99, .49, -7.35, -27.85), (-12.14, -6.93, .49, -9.65, -5.16), (46.03, -7.02, .43, 42.98, -6.75)):
        d = V((hx - x, hy - y, 0)); L = d.length; T = put(x, y, z, Matrix.Rotation(math.atan2(d.y, d.x), 4, 'Z')); k = dict(M=T)
        m.box((-.45, -.45, 0), (.45, .45, .085), g, .025, **k)
        m.lathe([(.52, 0), (.52, .10), (.38, .16), (.34, .20), (.29, 1.42), (.33, 1.46), (.31, 1.56), (.17, 1.70), (.14, 1.8), (.10, 4.2), (.13, 4.24), (.13, 4.32), (0, 4.36)], (0, 0, 0), g, 4, start=45, bevel=.02, **k)
        for a in range(4): m.box((-.11, -.232, .42), (.11, -.20, 1.2), l, .012, M=join(T, around(90*a)))
        m.tube([(0, 0, 3.4), (.35, 0, 3.85), (.9, 0, 4.0), (L - .9, 0, 4.08)], [.05, .055, .055, .05], g, 8, **k); m.tube([(0, 0, 4.1), (L - 1.0, 0, 4.1)], .05, g, 8, **k)
        hull(m, [(q, s*w, h) for q, w, h in ((L - 1.05, .12, 4.02), (L - 1.05, .12, 4.18), (L - .75, .40, 4.00), (L - .75, .36, 4.24), (L + .02, .30, 3.98), (L + .02, .24, 4.18)) for s in (-1, 1)], g, .05, **k); m.box((L - .72, -.28, 3.94), (L - .06, .28, 4.02), 'window__fff2c4', .03, **k)
    m.save(floor=.45)

MAKERS = dict(o4_194=street_lamps, o4_234=glazed_doors, o4_93=town.center_door)
if __name__ == '__main__': main(MAKERS)
