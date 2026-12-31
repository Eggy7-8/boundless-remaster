"""The warp: a blue well in the floor, four rings of light over it."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rooms_7 import *

def warp(m):
    x, y = 0, 0; pale, grey, dim = F('d4d8e0'), F('a8acb4'), F('80868f')
    m.lathe([(1., .098), (.996,.129), (.952,.162), (.86, .19), (.82, .235), (.74, .245), (.70, .22), (.66, .179)], (x, y, 0), grey, 40); hoop(m, [(.61,.16), (.67, .21), (.64, .255), (.57, .255), (.54, .178)], (x, y, 0), pale, 40)
    for i in range(12): m.box((.735, -.05, .225), (.80, .05, .262), dim, .012, M=place(x, y, 0, i*30))
    for r, z, k in ((.55, .195, '3f7cd8'), (.42, .205, '5a94f0'), (.27, .215, '7cb0ff'), (.12, .225, 'b4d0ff')): m.lathe([(r, z - .02), (r*.97, z), (0, z)], (x, y, 0), 'lamp__' + k, 36)
    for i, z in enumerate((.30, .77, 1.265, 1.765)):      # the rings: hollow bands, thinner towards the top
        r=.752-i*.038
        hoop(m,[(r-.022,z-.026),(r+.009,z-.009),(r+.009,z+.009),(r-.036,z+.026),(r-.058,z+.002)],(x,y,0),'lamp__2797ef',32)
        hoop(m,[(r+.007,z-.009),(r+.018,z),(r+.007,z+.009)],(x,y,0),'lamp__a0e6ff',32)
    for i in range(10): a = i*2.4; r = .25 + .04*(i % 4); m.ball((x + r*math.cos(a), y + r*math.sin(a), .42 + i*.135), .022 + .008*(i % 3), 'lamp__b8e0ff', n=1)
THINGS = catalog(49, {107: warp})
if __name__ == '__main__': make(THINGS)
