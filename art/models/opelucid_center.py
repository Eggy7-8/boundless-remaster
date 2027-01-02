"""The Pokemon Center in frozen Opelucid City (o66_* in Black 2, o67_* in White 2) and its glass door: Aspertia's own (houses_52.py) with snow and ice laid on. The entrance stays free. And the blocks of ice on Routes 9 and 11 (o66_441, o66_448).
  convert/blend.sh art/models/opelucid_center.py"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import houses_52 as H
from opelucid import *
Plain_ = H.Model
LOW = [(-2, -1.2), (2, -1.2), (2.5, -.75), (2.5, -.25), (3.22, .28), (3.22, 1.25), (2.5, 1.75), (2.5, 2.25), (-2.5, 2.25), (-2.5, 1.75), (-3.22, 1.25), (-3.22, .28), (-2.5, -.25), (-2.5, -.75)]; UP = [(-2, -1.2), (2, -1.2), (2.5, -.75), (2.5, 2.25), (-2.5, 2.25), (-2.5, -.75)]
def house(m):
    for s in (-1, 1):      # the crust at the foot, left and right of the entrance
        P = [(s*x, y) for x, y in ((1.34, -1.1), (1.38, -1.62), (1.95, -1.58), (2.45, -1.42), (2.92, -1.0), (2.96, -.5), (3.52, .0), (3.66, .7), (3.50, 1.5), (2.95, 1.95), (2.8, 2.5), (1.34, 2.5))]; P = P if s > 0 else P[::-1]
        slab(m, P, .0, .14, FROST, .03); slab(m, grow(P, -.16), .0, .27, SNOW, .05)
        beam(m, (s*1.36, -.44, 4.49), (s*1.36, 1.5, 4.49), .30, SNOW, .10, .03)
        hull(m, [(s*x, y, z) for x, y, z in ((2.45, .0, 3.06), (2.45, 1.54, 3.06), (2.72, .14, 3.04), (2.72, 1.40, 3.04), (2.45, .1, 3.17), (2.45, 1.44, 3.17), (2.64, .2, 3.15), (2.64, 1.34, 3.15))], SNOW, .03)
    belt(m, LOW, 2.74, 2.84, -.02, SNOW, .04); icicles(m, grow(LOW[1:] + LOW[:1], .09), 2.16, 41, long=.34); icicles(m, grow(UP, .09), 3.95, 42, long=.42)
    slab(m, rct(-1.95, -.55, 1.95, 1.75), 4.40, 4.50, SNOW, .04)
    A, B = [[(a*math.cos(math.radians(t)), 4.40 + h*math.sin(math.radians(t))**.86) for t in range(48, 133, 12)] for a, h in ((1.06, .90), (1.00, .78))]; m.prism(A + B[::-1], -.57, 2.08, SNOW, .02)      # on the vault
    hull(m, [(r*math.cos(math.radians(a)), -1.47 + r*.46*math.sin(math.radians(a)), z) for r, z in ((.66, 2.46), (.58, 2.58), (.28, 2.63)) for a in range(0, 360, 30)], SNOW, .02)      # on the canopy
    cluster(m, (-2.75, -1.0, .1), (-.5, -.5, 1.7), .32, 43, 4); cluster(m, (2.85, -.75, .1), (.5, -.35, 1.3), .28, 44, 4); cluster(m, (1.9, .6, 4.4), (.7, -.2, 1.3), .30, 45, 3)
def door(m):
    for a, b in ((-.60, -.34), (.34, .60)):      # frost grown up from the sill, on both sides of the emblem
        P = [(x/20, -.285 - .56*math.sqrt(max(0, 1 - (x/20/.82)**2))**.95) for x in range(round(a*20), round(b*20) + 1)]
        for i, (p, q) in enumerate(zip(P, P[1:])): h = (.62, .78, .66, .50, .58)[i % 5]; m.quad([(*p, .33), (*q, .33), (*q, h), (*p, h)], ICE[1], smooth=False)
def block(tips, r=()):
    """A block of ice on the routes: its tall points where the old ones were, small ones all round the foot, a crust under it."""
    def build(m):
        frost(m, [(1.05*math.cos(a), .42 + 1.0*math.sin(a)) for a in (2*math.pi*i/10 for i in range(10))], .46, .30)
        for a, b, q, cut in tips: crystal(m, a, b, q, cut=cut, turn=a[0]*3 + .2)
    return build
SMALL = [((-.55, -.05, .1), (-1.0, -.35, 1.25), .26, .34), ((.05, -.35, .1), (.15, -.62, .98), .24, .36), ((-.62, .75, .1), (-1.05, 1.05, 1.15), .24, .34), ((.62, .85, .1), (1.05, 1.25, 1.05), .23, .36)]
BLOCKS = {'o66_441': block([((0, .42, .1), (.12, 1.35, 2.52), .62, .42), ((.55, .0, .1), (.95, -.25, 1.45), .30, .34)] + SMALL), 'o66_448': block([((.15, .50, .1), (.83, 1.40, 3.12), .50, .34), ((-.28, .45, .1), (-.30, 1.35, 2.51), .44, .36), ((.62, .0, .1), (.92, -.30, 1.20), .26, .34)] + SMALL)}
def iced(build, ice, name):
    class Iced(Plain_):
        def save(s, *a, **k): ice(s); return Plain_.save(s, *a, **k)
    clear(); H.Model = Iced; build(name); H.Model = Plain_
if __name__ == '__main__':
    for b in (66, 67): iced(H.center, house, f'o{b}_428'); iced(H.center_door, door, f'o{b}_93')
    make(BLOCKS)
