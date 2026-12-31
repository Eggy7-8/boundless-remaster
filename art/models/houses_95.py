"""Castelia alley doors and street lamp."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from house_parts import *
from houses_46 import paint, lamp_square

def four_door(sign, wood, panel_, metal):
    def make(n): m = Model(n); a, b = (-1.19, .19) if sign < 0 else (-.19, 1.19); two_by_two(m, a, b, 0, 2.38, wood, panel_, metal, sign < 0); m.save(ao=.7)
    return make
def two_by_two(m, a, b, z0, z1, wood, panel_, metal, left, y=.065, t=.09):
    """A leaf with four sunk panels and a long pull."""
    s = .17; c = (a + b)/2; mid = z0 + (z1 - z0)*.45; Z = ((z0 + .24, mid - .07), (mid + .07, z1 - .30))
    m.box((a + .02, y - .05, z0 + .02), (b - .02, y + .05, z1 - .02), panel_, 0)
    for u, v in ((a, a + s*1.35), (c - .07, c + .07), (b - s*1.35, b)): m.box((u, y - t, z0), (v, y + t, z1), wood, .018, turn=True)
    for u, v in ((z0, Z[0][0]), (Z[0][1], Z[1][0]), (Z[1][1], z1)): m.box((a + s, y - t*.96, u), (b - s, y + t*.96, v), wood, .018, turn=True)
    for u, v in ((a + s*1.35, c - .07), (c + .07, b - s*1.35)):
        for p, q in Z:
            for d in (-1, 1): m.box((u + .05, y + d*.02, p + .05), (v - .05, y + d*.078, q - .05), wood, .022, turn=True)
    x = a + .13 if left else b - .13
    for d in (-1, 1): m.box((x - .05, y + d*t*.9, mid - .22), (x + .05, y + d*(t + .02), mid + .24), paint('6a4a20'), .01); m.tube([(x, y + d*t, mid - .15), (x, y + d*(t + .06), mid - .13), (x, y + d*(t + .06), mid + .15), (x, y + d*t, mid + .17)], .024, metal, 8)

MAKERS = dict(o95_195=lamp_square, o95_262=four_door(-1, 'planks__a45426', 'planks__7a3c1a', paint('eaa02c')), o95_451=four_door(1, 'planks__484856', 'planks__343040', paint('eaa02c')))
if __name__ == '__main__': main(MAKERS)
