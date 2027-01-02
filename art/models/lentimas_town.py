"""Lentimas Town: clay houses with beams through their walls (o56_332, o56_333), the Strange House (o56_334) and its door (o56_454), bare bushes (hd_dry_*).
  convert/blend.sh art/models/lentimas_town.py [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from house_parts import *
import terrain      # before its rules
from land_relief import tinted
pl = lambda c: tinted('plaster', c); wd = lambda c: tinted('planks', c)
CLAY, CLAY2, LID, FOOT = pl('b0593c'), pl('a04e34'), pl('c87a5c'), pl('8a432e'); BEAM, BEAM2 = wd('5c3a20'), wd('7a5230'); BLUE, BLUE2 = pl('1f86bc'), pl('3fa4d4')
def chamfer(x0, y0, x1, y1, c): return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]
def patch(m, x, z, w, h, y, mat, seed=1, M=None):
    """A place where the clay was mended or came off: a flat piece with a stepped border."""
    r = random.Random(seed); S = .0625*2; n = max(3, round(w/S)); T = [(round(h*(.5 + .5*math.sin(math.pi*(i + .5)/n))*r.uniform(.7, 1)/S)*S/2) for i in range(n)]
    for i, t in enumerate(T):
        if t > 0: m.box((x - w/2 + i*w/n, y - .012, z - t), (x - w/2 + (i + 1)*w/n, y + .01, z + t), mat, 0, M=M)
def adobe(m, box, c, wins=(), door=None, seed=1, clay=CLAY, lid=LID, foot=FOOT, low=.0):
    """A body of clay: eight-sided plan, leaning inwards a little at the top, a parapet round a sunk roof."""
    x0, y0, x1, y1, z0, z1 = box; P = chamfer(x0, y0, x1, y1, c); Q = chamfer(x0, y0, x1, y1, c)
    holes = [hole(*w) for w in wins] + ([door] if door else [])
    for i, (p, q) in enumerate(zip(P, P[1:] + P[:1])):
        M, L = edge_of(p, q); plain(m, lambda: wall(m, 0, L, z0, z1 - .16, 0, clay, [(a - p[0], b, e - p[0], d) for a, b, e, d in holes] if i == 0 else (), M))
    sweep(m, P, [(0, z1 - .16), (-.10, z1), (-.34, z1), (-.40, z1 - .12)], lid, bevel=.03); plate(m, grow_(P, -.38), z1 - .11, lid)
    # the foot, darker where the rain splashes
    F = [P[1]] + P[2:] + [P[0]]
    for a, b in ((P[i], P[(i + 1) % 8]) for i in range(1, 8)): M, L = edge_of(a, b); m.box((-.02, -.05, z0), (L + .02, .04, z0 + .30), foot, .02, M=M)
    xs = [P[0][0]] + ([door[0] - .1, door[2] + .1] if door else []) + [P[1][0]]
    for a, b in zip(xs[::2], xs[1::2]):
        if b - a > .05: m.box((a - .02, y0 - .05, z0), (b + .02, y0 + .04, z0 + .30), foot, .02)
def grow_(P, d):
    cx, cy = sum(p[0] for p in P)/len(P), sum(p[1] for p in P)/len(P); return [(x - math.copysign(-d, x - cx), y - math.copysign(-d, y - cy)) for x, y in P]
def vigas(m, xs, z, y, seed=1, s=.24):
    """Beams that come out of the wall, no two as long."""
    r = random.Random(seed)
    for x in xs:
        o = r.uniform(.46, .66); m.box((x - s/2, y - o, z), (x + s/2, y + .1, z + s), BEAM, .025, turn=True); m.box((x - s/2 + .035, y - o - .012, z + .035), (x + s/2 - .035, y - o + .02, z + s - .035), wd('a07444'), .008); m.box((x - s/2 - .05, y - .03, z - .05), (x + s/2 + .05, y + .05, z + s + .05), CLAY2, .02)
def blue_window(m, x, z, w, h, y):
    m.box((x - w/2 - .12, y - .07, z - .13), (x + w/2 + .12, y + .02, z), BLUE2, .02); m.box((x - w/2 - .10, y - .05, z + h), (x + w/2 + .10, y + .02, z + h + .12), BLUE, .02)
    for s in (-1, 1): a = x + s*(w/2 + .05); m.box((a - .06, y - .05, z - .01), (a + .06, y + .02, z + h + .01), BLUE, .02)
    window(m, x, z, w, h, y, BLUE, BLUE2, bars=(2, 2), edge=.03, out=.01, sill=False, thin=.05, frame=.07)
def pipe(m, x, y, z0, z1, w=.56):
    """The chimney: four boards round a dark flue, two iron bands."""
    h = w/2
    for s in (-1, 1): m.box((x + s*h - .05, y - h, z0), (x + s*h + .05, y + h, z1), BEAM2, .02, turn=True); m.box((x - h, y + s*h - .05, z0), (x + h, y + s*h + .05, z1), BEAM2, .02, turn=True)
    m.box((x - h + .04, y - h + .04, z0), (x + h - .04, y + h - .04, z1 - .16), 'flat__120d0b', 0)
    for z in (z0 + .22, z1 - .16): m.box((x - h - .07, y - h - .07, z), (x + h + .07, y + h + .07, z + .07), BEAM, .012) if z < z1 - .3 else [m.box((x - h - .07 if k != 1 else x + h + .04, y - h - .07 if k != 3 else y + h + .04, z), (x + h + .07 if k != 0 else x - h - .04, y + h + .07 if k != 2 else y - h - .04, z + .07), BEAM, .012) for k in range(4)]
def barrel(m, a, axis, R=.5, L=.97):
    """Lying or standing: staves that bulge, three hoops."""
    M = Matrix.Translation(a) @ (Matrix() if axis == 'z' else Matrix.Rotation(math.pi/2, 4, 'Y' if axis == 'x' else 'X')); f = lambda t: R*(.80 + .20*math.sin(math.pi*t)); n = 12
    for i in range(n): m.lathe([(f(t) , L*t) for t in (0, .25, .5, .75, 1)], (0, 0, 0), wd(('8a5c36', '7c5230', '966640')[i % 3]), 1, start=360*i/n, turn_by=360/n, M=M, smooth=False)
    for t in (.10, .32, .68, .90): m.lathe([(f(t - .035) + .005, L*(t - .035)), (f(t) + .022, L*(t - .03)), (f(t) + .022, L*(t + .03)), (f(t + .035) + .005, L*(t + .035))], (0, 0, 0), 'metal_painted__4c3c34', 12, M=M, smooth=False)
    for t in (.03, .97): m.lathe([(f(t), L*t), (0, L*t)] if t > .5 else [(0, L*t), (f(t), L*t)], (0, 0, 0), wd('6a4528'), 12, M=M, smooth=False)
def crate(m, x0, y0, z0, x1, y1, z1, turn=0):
    """A box of boards: lid of three, a frame round every side, nails drawn by the wood itself."""
    M = around(turn, (x0 + x1)/2, (y0 + y1)/2); a, b, c = wd('8a5636'), wd('a8704a'), wd('6a3e26'); m.box((x0 + .03, y0 + .03, z0), (x1 - .03, y1 - .03, z1 - .05), a, 0, M=M); d = (y1 - y0)/3
    for i in range(3): m.box((x0, y0 + i*d + .008, z1 - .07), (x1, y0 + (i + 1)*d - .008, z1), b, .015, M=M)
    for z in (z0, z1 - .20):
        for y in (y0, y1 - .05): m.box((x0, y, z), (x1, y + .05, z + .12), c, .012, M=M)
        for x in (x0, x1 - .05): m.box((x, y0, z), (x + .05, y1, z + .12), c, .012, M=M, turn=True)
    for x in (x0, x1 - .1, (x0 + x1)/2 - .05): m.box((x, y0 - .01, z0), (x + .1, y0 + .04, z1 - .07), c, .012, M=M)
def house(n):
    """One storey, a clay porch in front of the door, a blue window, a lean-to with barrels on the west side."""
    m = Model(n); W = (2.06, 1.24, 1.0, .98); D = (-.09, .5, 1.10, 2.25)
    adobe(m, (-1, -.25, 3, 3.75, .38, 3.62), .38, [W], D); blue_window(m, *W, -.25); vigas(m, (-.5, .43, .93, 1.43, 1.93, 2.43), 3.12, -.25, 3)
    # porch
    P = [(-.38, .38), (-.38, 2.34), (-.16, 2.56), (1.16, 2.56), (1.38, 2.34), (1.38, .38), (1.10, .38), (1.10, 2.06), (.94, 2.25), (.07, 2.25), (-.09, 2.06), (-.09, .38)]; plain(m, lambda: m.prism(P, -1.12, -.2, CLAY, .03)); m.box((-.30, -1.09, 2.50), (1.30, -.24, 2.60), LID, .03)
    for a, b in ((-.42, -.09), (1.10, 1.42)): m.box((a, -1.16, .38), (b, -.3, .66), FOOT, .02)
    m.box((-.09, -1.12, .38), (1.10, -.2, .5), wd('6a4a2c'), .015); dark_inside(m, -.09, 1.10, .5, 2.25, -.35, .35, floor='flat__3a2a22', dark='flat__17100d')
    for x, z, w, h, s in ((-.66, 2.2, .44, .44, 1), (2.72, .95, .30, .36, 2), (1.55, 2.72, .5, .2, 4)): patch(m, x, z, w, h, -.25, CLAY2, s)
    patch(m, 1.9, 1.4, 1.1, .7, 0, CLAY2, 7, edge_of((3, .13), (3, 3.37))[0]); patch(m, .8, 2.5, .8, .5, 0, CLAY2, 8, edge_of((-1, 3.37), (-1, .13))[0])
    # chimney on the east wall, on a bracket
    m.prism([(2.98, 2.62), (3.1, 2.62), (3.74, 3.02), (2.98, 3.02)], 1.56, 2.2, BEAM, .02); pipe(m, 3.40, 1.88, 3.0, 3.98, .62)
    # the lean-to: five boards on two beams and posts
    at = lambda t, y, z=0: V((-1.06 - 2.44*t, y, 3.31 - .83*t + z)); r = random.Random(5); N_ = 5
    for i in range(N_):
        y0, y1 = .02 + i*.672, .02 + (i + 1)*.672 - .03; t1 = 1 - r.uniform(0, .05); M = Matrix.Translation(at(0, 0)) @ Matrix.Rotation(-math.atan2(-.83, -2.44) + math.pi, 4, 'Y'); L = 2.577*t1
        m.box((-L, y0, -.03), (0, y1, .05), wd(('7c5434', '8a603c', '6e4a2c')[i % 3]), .018, M=Matrix.Translation(at(0, 0)) @ Matrix.Rotation(-math.atan2(.83, 2.44), 4, 'Y'))
    for y in (.16, 3.20):
        m.box((-L, y - .07, -.17), (0, y + .07, -.03), BEAM, .015, M=Matrix.Translation(at(0, 0)) @ Matrix.Rotation(-math.atan2(.83, 2.44), 4, 'Y')); m.box((-3.20, y - .09, .38), (-3.02, y + .09, 2.50), BEAM, .025); m.box((-3.26, y - .14, .38), (-2.96, y + .14, .52), FOOT, .02)
    barrel(m, (-2.08, 2.69, .39), 'z'); barrel(m, (-2.55, .92, .39), 'z'); barrel(m, (-1.78, 1.56, .39), 'z')
    m.save(floor=.38)
def store(n):
    """The same clay without a door: a blue window, crates before it, a chimney on the roof."""
    m = Model(n); W = (.50, 1.50, 1.0, .98)
    adobe(m, (-1, .69, 3, 3.81, .38, 3.62), .38, [W]); blue_window(m, *W, .69); vigas(m, (-.56, -.06, 1.18, 1.68, 2.18), 3.12, .69, 8); pipe(m, -.30, 3.0, 3.42, 4.73, .54); m.box((-.68, 2.62, 3.44), (.08, 3.38, 3.60), CLAY2, .03)
    for x, z, w, h, s in ((2.45, 2.2, .5, .5, 1), (-.62, 2.3, .36, .6, 5)): patch(m, x, z, w, h, .69, CLAY2, s)
    patch(m, 1.5, 1.6, 1.0, .8, 0, CLAY2, 7, edge_of((3, 1.07), (3, 3.43))[0]); patch(m, 1.3, 2.2, .8, .5, 0, CLAY2, 8, edge_of((-1, 3.43), (-1, 1.07))[0])
    crate(m, -.56, -.29, .40, .43, .42, 1.18); crate(m, .70, -.22, .40, 1.58, .46, 1.14, -10); crate(m, 1.90, -.29, .40, 2.84, .42, 1.14, 3); crate(m, 1.36, -.20, 1.14, 2.30, .50, 1.87, 5); m.save(floor=.38)
OCHRE, OCHRE2, PALE, LOW = pl('b8643c'), pl('a25432'), pl('c8804e'), pl('8a4630')
def strange(n):
    """The Strange House: three clay towers grown together, broken panes, beams, a dark arch for the door."""
    m = Model(n); k = dict(clay=OCHRE, lid=PALE, foot=LOW); D = (-.5, .25, 1.5, 2.12); W = ((.5, 3.40, .72, 1.44), (-.97, 3.42, .82, .70), (1.97, 3.42, .82, .70))
    H = [hole(*w) for w in W]; Y = -.5
    P = chamfer(-2, Y, 3, 2.25, .5)
    for i, (p, q) in enumerate(zip(P, P[1:] + P[:1])): M, L = edge_of(p, q); plain(m, lambda: wall(m, 0, L, .25, 5.3, 0, OCHRE, [(a - p[0], b, c - p[0], d) for a, b, c, d in H + [D]] if i == 0 else (), M))
    for x0, x1, z in ((-2, -.5, 5.5), (1.5, 3, 5.5), (-.62, 1.62, 6.0)):      # the heads of the three towers
        y0 = Y - (.06 if z == 6 else 0); Q = chamfer(x0, y0, x1, 2.25, .22); sweep(m, Q, [(0, 5.2 if z < 6 else 5.05), (0, z - .22), (-.18, z), (-.40, z), (-.40, z - .2)], OCHRE, bevel=.03); plate(m, grow_(Q, -.17), z - .06, PALE); sweep(m, Q, [(.012, z - .24), (-.17, z + .012), (-.36, z + .012), (-.36, z - .05)], PALE, bevel=.02)
    for a, b in ((P[i], P[(i + 1) % 8]) for i in range(1, 8)): M, L = edge_of(a, b); m.box((-.02, -.05, .25), (L + .02, .04, .62), LOW, .025, M=M)
    # the porch and its arch
    A = [(-.81, .25), (-.81, 2.72), (-.60, 2.88), (1.60, 2.88), (1.81, 2.72), (1.81, .25), (1.5, .25), (1.5, 1.80), (1.25, 2.12), (-.25, 2.12), (-.5, 1.80), (-.5, .25)]; plain(m, lambda: m.prism(A, -1.0, -.45, OCHRE, .03)); m.box((-.72, -.97, 2.83), (1.72, -.5, 2.92), PALE, .03)
    for a, b in ((-.86, -.5), (1.5, 1.86)): m.box((a, -1.05, .25), (b, -.5, .58), LOW, .025)
    for a, b in ((-1.53, -.84), (1.84, 2.53)): m.box((a, Y - .05, .25), (b, Y + .04, .62), LOW, .025)
    m.box((-.5, -1.0, .2), (1.5, .5, .27), wd('5a3a22'), .01); m.box((-.5, .45, .25), (1.5, .5, 2.12), 'flat__120c0a', 0); m.box((-.56, -.5, .25), (-.5, .5, 2.12), 'flat__1c1310', 0); m.box((1.5, -.5, .25), (1.56, .5, 2.12), 'flat__1c1310', 0); m.box((-.5, -.5, 2.12), (1.5, .5, 2.18), 'flat__17100d', 0)
    m.box((-.36, -1.05, 2.06), (1.36, -.95, 2.24), BEAM, .025)
    for j, (x, z, w, h) in enumerate(W):      # casing, old sashes; one pane is out, one is boarded
        for s in (-1, 1): m.box((x + s*(w/2 + .05) - .06, Y - .05, z - .06), (x + s*(w/2 + .05) + .06, Y + .03, z + h + .06), BEAM, .018)
        m.box((x - w/2 - .16, Y - .07, z - .13), (x + w/2 + .16, Y + .03, z), BEAM2, .02); m.box((x - w/2 - .12, Y - .06, z + h), (x + w/2 + .12, Y + .03, z + h + .12), BEAM, .02); m.box((x - w/2, Y + .12, z), (x + w/2, Y + .14, z + h), 'flat__1a1a20', 0); m.box((x - .03, Y + .0, z), (x + .03, Y + .07, z + h), BEAM2, .01)
        rows = 4 if h > 1 else 2
        for a in range(1, rows): m.box((x - w/2, Y + .01, z + h*a/rows - .018), (x + w/2, Y + .06, z + h*a/rows + .018), BEAM2, .006)
        for s in (0, 1):
            for a in range(rows):
                if (s*5 + a*3 + j*2) % 7 in (1, 4): continue
                x0 = x - w/2 + s*w/2; z0 = z + h*a/rows; G = [(x0, z0), (x0 + w/2, z0), (x0 + w/2, z0 + h/rows), (x0, z0 + h/rows)]
                if (s + a + j) % 3 == 1: G = [(x0, z0), (x0 + w/2, z0), (x0 + w/2, z0 + h/rows*.45), (x0 + w*.3, z0 + h/rows*.3), (x0 + w*.18, z0 + h/rows*.8), (x0, z0 + h/rows*.6)]
                m.prism(G, Y + .035, Y + .045, 'glass__6c7480', 0)
    x, z, w, h = W[2]; m.box((x - w*.62, Y - .09, z + .26), (x + w*.62, Y - .05, z + .42), wd('8a603c'), .012, M=Matrix.Translation((x, 0, z + .34)) @ Matrix.Rotation(.16, 4, 'Y') @ Matrix.Translation((-x, 0, -z - .34)))
    vigas(m, (-1.25, -.38, 1.25), 4.96, Y, 4); vigas(m, (-.45, 1.38, 2.25), 3.0, Y, 6); vigas(m, (.44,), 3.0, Y, 9)
    for x, z, w, h, s in ((-1.5, 2.3, .5, .4, 1), (2.2, 4.75, .36, .34, 2), (2.25, 1.6, .5, .7, 3), (-1.25, 1.1, .6, .3, 4), (-1.1, 2.75, .3, .2, 6)): patch(m, x, z, w, h, Y, OCHRE2, s)
    for x, z in ((-1.55, 2.32), (2.28, 4.74)): patch(m, x, z, .24, .2, Y - .006, pl('6a3a24'), 9)
    patch(m, .8, 3.6, .9, .8, 0, OCHRE2, 7, edge_of((3, 0), (3, 1.75))[0]); patch(m, .9, 2.0, .9, .7, 0, OCHRE2, 8, edge_of((-2, 1.75), (-2, 0))[0]); m.save(floor=.25)
def strange_door(n):
    """Its two old leaves (one model: they open together), y 0 the hinge line."""
    m = Model(n); a, b, c = wd('5e4322'), wd('7c6236'), wd('3e2a14')
    for s in (-1, 1):
        x0, x1 = (-1.0, -.012) if s < 0 else (.012, 1.0); m.box((x0, -.045, .25), (x1, .06, 2.25), c, .012, turn=True); w = (x1 - x0)/3
        for i in range(3): X = x0 + i*w; m.box((X + .012, -.075, .30), (X + w - .012, .09, 2.20), a, .014, turn=True); m.box((X + .07, -.095, 1.05), (X + w - .07, .11, 1.90), b if (i + (s > 0)) % 2 else wd('6e552c'), .018, turn=True)
        for z in (.48, 2.02): m.box((x0, -.10, z), (x1, .12, z + .12), wd('8e7a44') if z < 1 else a, .015)
        for y in (-.13, .13): m.cyl((s*.13, y, .95), (s*.13, y, 1.35), .025, 'metal_painted__3a3230', 6, 0)
        for z in (.97, 1.30): m.cyl((s*.13, -.13, z), (s*.13, .13, z), .022, 'metal_painted__3a3230', 6, 0)
    m.save(floor=.25)
def bush(seed, high):
    """Bare wood: three stems that fork three times, darker below."""
    def make(n):
        m = Model(n); r = random.Random(seed); C = ('bark__5c4632', 'bark__7c6448', 'bark__a08a66')
        def grow(p, d, L, R, k):
            q = p + d*L; m.tube([p, p.lerp(q, .5) + V((r.uniform(-.04, .04), r.uniform(-.04, .04), 0))*L, q], [R, R*.82, R*.62], C[min(2, k)], 4 if k else 5, smooth=False)
            if k == 3: return
            for i in range(3 if k == 0 else 2):
                a = r.uniform(0, 6.28) if k else 2.1*i + r.uniform(-.3, .3); e = (d + V((math.cos(a), math.sin(a), .22))*r.uniform(.55, .85)).normalized(); e.z = max(e.z, .30); grow(q, e.normalized(), L*r.uniform(.62, .80), R*.60, k + 1)
        for i in range(3): a = 2.1*i + r.uniform(-.3, .3); grow(V((math.cos(a)*.07, math.sin(a)*.07, -.05)), V((math.cos(a)*.42, math.sin(a)*.42, 1)).normalized(), high*.34, .065, 0)
        m.lathe([(.26, -.04), (.20, .05), (.0, .10)], (0, 0, 0), tinted('dirt_path', '96563e'), 7, smooth=False); m.save(ao=.6)
    return make
MAKERS = dict(o56_332=house, o56_333=store, o56_334=strange, o56_454=strange_door, hd_dry_a=bush(2, 1.75), hd_dry_b=bush(5, 1.6), hd_dry_c=bush(11, 1.9))
if __name__ == '__main__': main(MAKERS)
