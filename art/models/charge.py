"""What stands in Chargestone Cave: the big electric crystal (i11_110) and the floating stone (stone).   convert/blend.sh art/models/charge.py [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import terrain      # land_charge.py needs it first
from land_charge import shard, hull, GEM, tinted
def crystal(n):
    """A cluster of six-sided crystals out of a ring of dark blocks, 3 wide, 2.4 high."""
    m = Model(n); r = random.Random(4); big, dim = bmesh.new(), bmesh.new()
    for x, y, R, h, lean, way in ((0, .10, .60, 2.28, .03, 0), (-.62, -.10, .38, 1.55, .26, 180), (.64, -.04, .42, 1.72, .24, 0), (.14, -.62, .34, 1.15, .30, 270), (-.42, .62, .36, 1.45, .24, 120), (.50, .66, .30, 1.20, .30, 50), (-.34, -.74, .22, .74, .46, 240), (.72, -.62, .22, .70, .44, 320), (-1.02, .22, .22, .78, .46, 175), (1.06, .26, .20, .72, .44, 10)):
        T = Matrix.Translation((x, y, .12)) @ Matrix.Rotation(math.radians(way), 4, 'Z') @ Matrix.Rotation(lean, 4, 'Y'); shard(big if R > .3 else dim, T, R, h, turn=r.random(), tip=.30)
    m.add(big, GEM, bevel=.03); m.add(dim, GEM + '__b8dcff', bevel=.02)
    for i in range(15):
        a = 2*math.pi*i/15 + r.uniform(-.08, .08); R = r.uniform(1.12, 1.26); w = r.uniform(.24, .34); bm = bmesh.new(); k = [(x*w*r.uniform(.8, 1.1), y*w*r.uniform(.8, 1.1), z) for x, y, z in [(-1, -.8, 0), (1, -.8, 0), (1, .8, 0), (-1, .8, 0), (-.7, -.5, 1), (.6, -.6, .9), (.6, .5, 1), (-.6, .6, .85)]]
        hull(bm, [Matrix.Translation((R*math.cos(a), R*math.sin(a), .16)) @ Matrix.Rotation(a, 4, 'Z') @ V((x, y, z*w*1.35)) for x, y, z in k]); m.add(bm, tinted('plaster', r.choice(('22406c', '2c4e7e', '1c345c'))), bevel=.022)
    m.save(floor=.2)
def stone(n):
    """It hovers: a dark blue crystal pointed at both ends with a few stones that cling to it, and its dark place on the floor .3 below."""
    m = Model(n); r = random.Random(9); N = 7; ring = lambda R, z, t=0, w=.07: [(R*(1 + r.uniform(-w, w))*math.cos(a + t), R*(1 + r.uniform(-w, w))*math.sin(a + t), z + r.uniform(-.05, .05)) for a in (2*math.pi*i/N for i in range(N))]
    waist = ring(.47, .98, .2); bm = bmesh.new(); hull(bm, waist + ring(.40, 1.30, .3) + [(.05, .02, 1.78)]); m.add(bm, GEM + '__c4e4ff', bevel=.03)
    bm = bmesh.new(); hull(bm, waist + ring(.27, .58, .1) + [(-.02, .02, .30)]); m.add(bm, GEM + '__5a78b8', bevel=.025)
    for a, z, s, lean in ((-2.1, .86, .30, .2), (-.9, .74, .22, .5), (.5, .90, .27, .1), (2.2, .80, .27, .3)):
        T = Matrix.Translation((.38*math.cos(a), .38*math.sin(a), z)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(lean, 4, 'Y'); bm = bmesh.new(); hull(bm, [T @ V((x*s*.55, y*s*r.uniform(.8, 1.1), q*s*r.uniform(.8, 1.1))) for x, y, q in ((-.6, -.9, -.6), (-.6, .9, -.7), (-.6, .8, .8), (-.6, -.7, .9), (.5, -.5, -.3), (.5, .5, -.4), (.6, .4, .5), (.6, -.4, .5))]); m.add(bm, tinted('plaster', '7f93b4'), bevel=.02)
    n = len(m.bm.verts); m.lathe([(.40, .012), (0, .012)], (0, 0, 0), 'flat__1c2c46', 20, sway=lambda p: 1); m.bent.update((i, (None, (1, 1, 1))) for i in range(n, len(m.bm.verts))); m.save(ao=.6, floor=0)
ALL = dict(i11_110=crystal, stone=stone)
if __name__ == '__main__':
    for n in sys.argv[sys.argv.index('--') + 1:] or ALL: clear(); ALL[n](n)
