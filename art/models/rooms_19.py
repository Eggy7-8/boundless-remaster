"""Iron door and the wall beside the stairs."""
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
def stair_wall(m):
    """The wall beside the stairs: brick, a dark strip and plaster, smooth, everything falling with the steps (one metre a tile)."""
    fall = 2/1.88; S = Matrix(((1, 0, 0, 0), (0, 1, 0, 0), (-fall, 0, 1, .88*fall), (0, 0, 0, 1))); up = lambda z0, z1: [(-1.0, z0), (.88, z0), (.88, z1), (-1.0, z1)]
    m.prism([(-1.0, 0), (.88, 0), (.88, 3.0), (-1.0, 5.0)], -.40, .5, 'plaster__4c342c', .0)
    m.prism(up(.12, .92), -.47, -.39, 'plaster__4c342c', 0, M=S); blocks(m, -1.0, .88, .14, .90, -.465, ['brick__5e443a', 'brick__8a6450', 'brick__74483c', 'brick__664a3e'], size=(.42, .19), depth=.025, gap=.02, edge=.012, seed=4, M=S)
    m.prism(up(.0, .14), -.5, -.39, 'plaster__332824', .015, M=S); m.prism(up(.90, 1.02), -.5, -.39, 'plaster__2e2422', .015, M=S); m.prism(up(1.02, 2.93), -.485, -.39, 'plaster__d8bc8c', 0, M=S); m.prism(up(2.90, 3.0), -.495, .5, 'plaster__332824', .012, M=S)
THINGS = catalog(19, {164: iron_door, 165: stair_wall})
if __name__ == '__main__': make(THINGS)
