"""Iron door and a broken corner of the old brick wall."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rooms_7 import *
from house_parts import blocks

def iron_door(m):
    a, b, d = (f'metal_painted__{c}' for c in ('8a8c8c', '6c6e70', '44464a'))
    for s in (-1, 1):
        m.box((s*1.36, .17, 0), (s*1.5, .5, 1.88), d, .02); m.box((s*.035, .20, .02), (s*1.37, .36, 1.80), b, .02)
        for u, v in (((.05, .04), (.20, 1.78)), ((1.20, .04), (1.35, 1.78)), ((.20, .04), (1.20, .20)), ((.20, 1.62), (1.20, 1.78)), ((.20, .86), (1.20, .98))): m.box((s*u[0], .165, u[1]), (s*v[0], .24, v[1]), a, .018)
        for x in (.12, .45, .78, 1.12, 1.28):
            for z in (.12, 1.70): m.ball((s*x, .165, z), .026, d, (1, .6, 1), n=2)
        for z in (.34, 1.38): m.cyl((s*1.35, .165, z - .10), (s*1.35, .165, z + .10), .04, d, 10)      # hinges
        # the lever: a round boss, a bent arm that points down and out
        m.cyl((s*.24, .20, .94), (s*.24, .10, .94), .145, d, 20, .02); m.cyl((s*.24, .12, .94), (s*.24, -.05, .94), .075, b, 16, .02); m.tube([(s*.24, -.01, .94), (s*.36, -.02, .86), (s*.68, -.02, .63)], [.055, .045, .04], d, 10); m.ball((s*.69, -.02, .62), .058, b, n=2)
    m.box((-.04, .155, .02), (.04, .25, 1.80), d, .015); m.box((-1.5, .17, 1.76), (1.5, .5, 1.88), d, .02)
def broken_wall(m):      # plaster over bricks; its top falls from the west to the east
    top = [(-1.0, 5.0), (-.77, 4.75), (-.62, 4.68), (-.40, 4.30), (-.06, 4.0), (.10, 3.72), (.41, 3.5), (.60, 3.12), (.88, 3.0)]; low = 2.0; edge = lambda x: next(a[1] + (b[1] - a[1])*(x - a[0])/(b[0] - a[0]) for a, b in zip(top, top[1:]) if x <= b[0] + 1e-6)
    m.prism([(-1.0, 0), (.88, 0), *top[::-1]], -.44, .5, 'plaster__4c342c', .03); brick = ['brick__5e443a', 'brick__8a6450', 'brick__74483c', 'brick__4c362e']
    blocks(m, -1.0, .88, .16, low - .06, -.43, brick, size=(.40, .20), depth=.055, gap=.03, edge=.018, odd=.06, seed=4)
    m.box((-1.0, -.5, 0), (.88, -.40, .15), 'plaster__332824', .02); m.box((-1.0, -.5, low - .06), (.88, -.40, low + .05), 'plaster__2e2422', .02)
    skin_ = [(-1.0, low + .05), (.88, low + .05), (.88, 2.80), (.62, 2.88), (.42, 3.26), (.12, 3.42), (-.06, 3.70), (-.38, 3.98), (-.60, 4.36), (-.80, 4.44), (-1.0, 4.70)]; m.prism(skin_, -.49, -.40, 'plaster__d8bc8c', .03); m.prism([(-1.0, low + .05), (.88, low + .05), (.88, low + .34), (.3, low + .26), (-.4, low + .36), (-1.0, low + .28)], -.497, -.42, 'plaster__ae9264', .012)
    r = random.Random(3)      # bare bricks along the broken edge, back and front
    for i in range(9): x = -.90 + i*.205; z = edge(x); m.box((x - .10, -.42 + r.uniform(0, .05), z - .14), (x + .10, .02, z + .02), r.choice(brick), .022); m.box((x - .09 , .06, z - .12), (x + .11, .47, z + .035), r.choice(brick), .022)
    for x, z, w in ((-.7, 3.4, .22), (.35, 2.62, .18)): m.prism(rounded([(x - w, z), (x, z - .10), (x + w, z + .02), (x + w*.5, z + .17), (x - w*.6, z + .15)], .04, 2), -.494, -.42, 'plaster__4c342c', .006); m.box((x - w*.55, -.505, z + .0), (x + w*.42, -.42, z + .09), brick[1], .015)
THINGS = catalog(19, {164: iron_door, 165: broken_wall})
if __name__ == '__main__': make(THINGS)
