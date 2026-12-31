"""The warp: a blue well in the floor, three rings of light over it."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rooms_7 import *

def warp(m):
    c = (.0, .02, 0); x, y = .01, .03; pale, grey, dim = F('d4d8e0'), F('a8acb4'), F('80868f')
    m.lathe([(.86, .0), (.86, .19), (.82, .235), (.74, .245), (.70, .22), (.66, .22)], (x, y, 0), grey, 40); m.lathe([(.67, .21), (.64, .255), (.57, .255), (.54, .20)], (x, y, 0), pale, 40)
    for i in range(12): m.box((.735, -.05, .225), (.80, .05, .262), dim, .012, M=place(x, y, 0, i*30))
    for r, z, k in ((.55, .195, '3f7cd8'), (.42, .205, '5a94f0'), (.27, .215, '7cb0ff'), (.12, .225, 'b4d0ff')): m.lathe([(r, z - .02), (r*.97, z), (0, z)], (x, y, 0), 'lamp__' + k, 36)
    for i, z in enumerate((.30, .77, 1.265, 1.765)):      # the rings: hollow bands, thinner towards the top
        s = 1 - .02*i; m.lathe([(.60*s, z - .035), (.72*s, z - .048), (.765*s, z - .02), (.765*s, z + .02), (.72*s, z + .045), (.56*s, z + .03), (.50*s, z + .01), (.60*s, z - .035)], (x, y, 0), 'lamp__1f8cf4', 40); m.lathe([(.768*s, z - .008), (.776*s, z), (.768*s, z + .008)], (x, y, 0), 'lamp__9cd8ff', 40)
    for i in range(10): a = i*2.4; r = .25 + .04*(i % 4); m.ball((x + r*math.cos(a), y + r*math.sin(a), .42 + i*.135), .022 + .008*(i % 3), 'lamp__b8e0ff', n=1)
THINGS = catalog(49, {107: warp})
if __name__ == '__main__': make(THINGS)
