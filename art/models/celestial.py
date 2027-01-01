"""The Celestial Tower from outside (o9_121) and its bell (o22_290, hangs from its own top: the game swings it there).   convert/blend.sh art/models/celestial.py [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from house_parts import *
import terrain      # before its rules
from land_relief import tinted
MINT = ('86c4b2', '95d0be', '7ab8a8', '8ccab8'); LIGHT = 'bdeedd'; N_ = 20
def tower(n):
    """Three drums that grow narrower; each ends in a slanting ledge, the first climbs to the east, the second to the west."""
    m = Model(n); r = random.Random(7); st = lambda c: tinted('tower_block', c); pl = lambda c: tinted('plaster', c)
    def band(z0, z1, rad, mat, out=0, cut=None, above=None, bevel=.02):
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=N_, radius1=rad(z0) + out, radius2=rad(z1) + out, depth=z1 - z0); bm.transform(Matrix.Translation((0, 0, (z0 + z1)/2)) @ Matrix.Rotation(math.pi/N_, 4, 'Z'))
        for pl_, keep in ((cut, True), (above, False)):      # a plane z = a + b*x
            if pl_:
                nrm = V((-pl_[1], 0, 1)).normalized(); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, pl_[0]), plane_no=nrm, clear_outer=keep, clear_inner=not keep); e = [e for e in bm.edges if e.is_boundary]
                if e: bmesh.ops.holes_fill(bm, edges=e)
        if bm.faces: m.add(bm, mat, bevel=bevel)
        else: bm.free()
    drums = ((.25, 4.7, lambda z: 3.07 - .150*(z - .25), (3.90, .25)), (3.2, 7.3, lambda z: 2.87 - .154*z, (6.43, -.30)), (5.7, 8.35, lambda z: 2.62 - .157*z, None))
    for k, (z0, z1, rad, cut) in enumerate(drums):
        z = z0; i = 0
        while z < z1 - .05:
            thin = i % 4 == 3; h = min(.13 if thin else r.uniform(.30, .44), z1 - z); e = z + h
            if k == 0 and z < 2.34:      # the door's storey is open to the south
                base = e < 1.05; a = pl(LIGHT) if thin and not base else st('6a68a6' if base else r.choice(MINT)); o = (.05 if thin else 0) + (.05 if base else 0); m.lathe([(rad(z) + o - .3, 0), (rad(z) + o, 0), (rad(e) + o, h), (rad(e) + o - .3, h)], (0, 0, z), a, 22, start=-90 + 15, turn_by=330, smooth=False)
            else: band(z, e, rad, pl(LIGHT) if thin else st(r.choice(MINT)), .05 if thin else 0, cut)
            z = e; i += 1
        if cut: band(z0, z1 + .4, lambda z: rad(z) + .13, pl(LIGHT), 0, cut=(cut[0] + .07, cut[1]), above=(cut[0] - .10, cut[1]), bevel=.025); band(z0, z1 + .4, lambda z: rad(z) + .06, pl('5e9e90'), 0, cut=(cut[0] - .10, cut[1]), above=(cut[0] - .20, cut[1]), bevel=0)
    R = drums[2][2]; band(8.35, 8.5, lambda z: R(z) + .08, pl(LIGHT), bevel=.03); band(8.5, 8.52, lambda z: R(z) - .08, st('8ccab8'), bevel=0)
    for rad, z, h, many, turn in ((drums[0][2], 2.62, .58, 12, 0), (drums[1][2], 5.0, .58, 12, 0), (drums[2][2], 7.35, .56, 10, 0)):
        for i in range(many):
            a = 360*i/many + turn; T = Matrix.Rotation(math.radians(a), 4, 'Z') @ Matrix.Translation((0, -rad(z + h/2)*math.cos(math.pi/N_), z + h/2)) @ Matrix.Rotation(-.15, 4, 'X')
            for s in (-1, 1): m.box((s*.10 if s > 0 else -.19, -.08, -h/2), (.19 if s > 0 else -.10, .06, h/2), pl(LIGHT), .015, M=T)
            m.box((-.23, -.11, h/2 - .09), (.23, .06, h/2 + .02), pl(LIGHT), .015, M=T); m.box((-.23, -.11, -h/2 - .05), (.23, .06, -h/2 + .04), pl(LIGHT), .015, M=T); m.box((-.11, -.02, -h/2), (.11, .05, h/2), 'flat__16262a', 0, M=T)
    for s in (-1, 1): m.prism([(s*.63, .25), (s*.84, .25), (s*.76, 2.30), (s*.56, 2.12)], -3.10, -1.9, pl(LIGHT), .03)
    m.prism([(-.57, 2.12), (.57, 2.12), (.78, 2.32), (-.78, 2.32)], -3.06, -1.9, pl(LIGHT), .03); m.box((-.92, -3.05, 2.30), (.92, -2.4, 2.46), pl('a6dccb'), .03)
    m.box((-.66, -3.14, .16), (.66, -1.9, .255), 'planks__8a6a3c', .015); m.box((-.7, -1.95, .25), (.7, -1.85, 2.3), 'flat__0c1214', 0); m.box((-.62, -2.5, .255), (.62, -1.95, .36), 'planks__6a4e2c', .015)
    m.save(floor=.25)
def bell(n):
    """Green bronze with golden plates, a loop that holds the beam; y -.76 is the beam's line."""
    m = Model(n); c = (0, -.76, 0); b = lambda h: tinted('metal_painted', h); D = b('6c8a78')
    m.lathe([(.50, 2.02), (.63, 2.0), (.63, 2.10), (.56, 2.16)], c, b('52705f'), 24, smooth=False); m.lathe([(.56, 2.16), (.48, 2.30), (.42, 2.50), (.39, 2.80), (.36, 2.94)], c, D, 24, smooth=False); m.lathe([(.38, 2.94), (.38, 3.0), (.28, 3.06), (.12, 3.10), (0, 3.10)], c, b('86a692'), 24, smooth=False); m.lathe([(.44, 2.46), (.455, 2.47), (.45, 2.52), (.43, 2.53)], c, b('86a692'), 24, smooth=False)
    m.lathe([(0, 2.08), (.48, 2.08)], c, 'flat__18221e', 24); m.ball((0, -.76, 2.02), .10, b('3e5248'), n=1, smooth=False)
    m.tube([(0, -.76 + .15*math.cos(t), 3.24 + .17*math.sin(t)) for t in (2*math.pi*i/12 for i in range(13))], .045, b('52705f'), 6, smooth=False)      # round the beam
    for i, z in enumerate((2.26, 2.48, 2.70)):
        w = (.20, .19, .18)[i]; y = -.76 - (.52, .435, .405)[i]; T = Matrix.Translation((0, y, z)) @ Matrix.Rotation((-.55, -.16, -.10)[i], 4, 'X'); m.box((-w, -.035, 0), (w, .05, .19), b('b0842c'), .015, M=T); m.box((-w + .035, -.05, .03), (w - .035, .0, .16), b('f2d460'), .012, M=T)
    m.save(ao=.7)
MAKERS = dict(o9_121=tower, o22_290=bell)
if __name__ == '__main__': main(MAKERS)
