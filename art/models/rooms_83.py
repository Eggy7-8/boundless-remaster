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
    # the saucer: black, a red glow that dies away towards both edges, as in the old picture
    G = [(1.72, '100306'), (2.02, '340c0e'), (2.24, '641618'), (2.46, '8e2220'), (2.70, 'a82c26'), (2.96, '8e2220'), (3.22, '641618'), (3.52, '420f12'), (3.86, '24080c'), (4.22, '120508'), (4.60, '')]
    for (r, c), (q, _) in zip(G, G[1:]): z = lambda r: -1.60 - .10*(r - 1.72)/3.4; hoop(m, [(r, -1.90), (q, -1.90), (q, z(q)), (r, z(r))], (0, 0, 0), 'lamp__' + c, 48, M=T)
    hoop(m, [(4.60, -1.90), (5.08, -1.90), (5.08, -1.70), (4.60, -1.685)], (0, 0, 0), black, 48, M=T)
    # the spiked boss in front: one black star
    S = Matrix.Translation((-.5, 0, 3.0)) @ OUT
    for i in range(14): M = S @ Matrix.Rotation(2*math.pi*i/14, 4, 'Z'); L = 1.80 if i % 2 == 0 else 1.32; m.prism([(.55, -.24), (.55, .24), (L, 0)], -.16, -.02, black, .03, axis='z', M=M)
    m.lathe([(.98, -.34), (.98, -.14), (.86, -.04), (.55, .0), (0, .02)], (0, 0, 0), black, 28, M=S)
THINGS = catalog(83, {87: turbine})
if __name__ == '__main__': make(THINGS)
