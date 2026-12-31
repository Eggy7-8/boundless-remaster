"""Team Plasma's frigate: the great turning light behind the bridge."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rooms_7 import *

OUT = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))      # a lathe's axis turned to the south
def turbine(m):
    black, iron, edge = ('metal_painted__' + c for c in ('23222c', '3a3844', '565262')); T = Matrix.Translation((-.5, 0, 1.5)) @ OUT      # height h of a profile is y = -h
    hoop(m, [(5.30, -2.23), (5.80, -2.23), (5.80, -1.46), (5.74, -1.40), (5.44, -1.40), (5.30, -1.50), (5.30, -2.23)], (0, 0, 0), black, 48, M=T); hoop(m, [(5.80, -1.92), (5.86, -1.88), (5.86, -1.78), (5.80, -1.74)], (0, 0, 0), edge, 48, M=T)
    N = 20
    for i in range(N):      # claws that reach forward, their inner sides glow
        M = T @ Matrix.Rotation(2*math.pi*i/N, 4, 'Z'); m.prism([(5.32, -1.50), (5.78, -1.50), (5.40, -.46), (5.16, -.40), (5.08, -.52)], -.52, .52, black, .04, axis='y', M=M); m.box((5.09, -.43, -.56), (5.17, .43, -.385), 'lamp__e08a3a', .02, M=M); m.prism([(5.27, -1.42), (5.33, -1.42), (5.12, -.60), (5.06, -.60)], -.40, .40, 'lamp__a4541c', .01, axis='y', M=M); m.box((5.60, -.12, -1.40), (5.74, .12, -1.18), edge, .02, M=M)
    # the saucer: dark plates, a red glow round its throat
    hoop(m, [(1.72, -1.98), (1.72, -1.72), (1.80, -1.62), (2.05, -1.60)], (0, 0, 0), iron, 48, M=T); hoop(m, [(2.05, -1.86), (2.40, -1.86), (2.40, -1.63), (2.05, -1.62)], (0, 0, 0), 'lamp__7c1c1c', 48, M=T); hoop(m, [(2.40, -1.86), (2.95, -1.86), (2.95, -1.65), (2.40, -1.63)], (0, 0, 0), 'lamp__a82c26', 48, M=T); hoop(m, [(2.95, -1.86), (3.35, -1.86), (3.35, -1.67), (2.95, -1.65)], (0, 0, 0), 'lamp__641618', 48, M=T); hoop(m, [(3.35, -1.65), (3.42, -1.61), (4.95, -1.72), (5.15, -1.80), (5.15, -2.05), (1.72, -1.99)], (0, 0, 0), black, 48, M=T)
    for i in range(N): M = T @ Matrix.Rotation(2*math.pi*(i + .5)/N, 4, 'Z'); m.box((3.46, -.045, -1.70), (5.05, .045, -1.60), iron, .02, M=M, segments=1); m.box((3.55, .14, -1.71), (4.85, .52, -1.645), iron, .03, M=M, segments=1)
    for r in (2.05, 2.95, 3.38): hoop(m, [(r - .04, -1.66), (r - .03, -1.575), (r + .03, -1.575), (r + .04, -1.66)], (0, 0, 0), iron, 48, M=T)
    # the spiked boss in front, on four arms
    S = Matrix.Translation((-.5, 0, 3.0)) @ OUT
    for i in range(14): M = S @ Matrix.Rotation(2*math.pi*i/14, 4, 'Z'); L = 1.80 if i % 2 == 0 else 1.32; m.prism([(.55, -.24), (.55, .24), (L, 0)], -.16, -.02, iron if i % 2 else black, .03, axis='z', M=M)
    m.lathe([(.98, -.34), (.98, -.14), (.86, -.04), (.55, .0), (0, .02)], (0, 0, 0), black, 28, M=S); m.lathe([(.44, -.04), (.44, .02), (.30, .05), (0, .06)], (0, 0, 0), 'lamp__a82c26', 24, M=S)
    for a in (35, 145, 215, 325): t = math.radians(a); m.tube([(-.5 + .7*math.cos(t), .2, 3.0 + .7*math.sin(t)), (-.5 + 1.9*math.cos(t), 1.1, 2.4 + 1.4*math.sin(t)), (-.5 + 2.2*math.cos(t), 1.68, 1.5 + 2.2*math.sin(t))], .11, iron, 8)
THINGS = catalog(83, {87: turbine})
if __name__ == '__main__': make(THINGS)
