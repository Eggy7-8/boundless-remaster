"""Driftveil City, the way to the PWT and Route 6. bash convert/blend.sh art/models/houses_8.py [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from houses_6 import *
import houses_9
import rooms_50
from drift_parts import fit

class Fittings(Model):
    # At map scale a single chamfer is enough for glazing bars and shelf edges.
    def add(self,bm,mat,bevel=0,**kw):
        if 0<bevel<=.036: kw['segments']=1
        return super().add(bm,mat,bevel,**kw)

GREEN, GREEN_D, GOLD, GOLD_D = pane('3fc494'), pane('2f9a74'), metal('e0c22c'), metal('a8861c')

# ---- the green-glass houses
def hotel(n):      # rose stone, two navy belts, a green glass floor and a glazed vault; o8_327 has the door
    m = Model(n); c = .5; door = n.endswith('327'); X0, X1, Y0, Y1 = -1.91, 2.91, -1.16, 1.88; rose = [stucco('b89c90'), stucco('c4aa9e')]; joint = stucco('97796f'); pale = stucco('d2bcb2'); navy_, nav2 = metal('39445c'), metal('262e44'); frame = metal('1c5a44')
    lights = [(x, .86, .40, 1.10) for x in ((-1.38, 2.38) if door else (-1.38, -.12, 1.12, 2.38))]; H = [hole(*w) for w in lights] + ([(-.35, 0, 1.35, 1.9)] if door else [])
    wall(m, X0, X1, .19, 2.2, Y0, joint, H); blocks(m, X0, X1, .46, 2.12, Y0, rose, H, (.62, .28), .035, .016, seed=2)
    for x, z, w, h in lights: window(m, x, z, w, h, Y0, pale, frame, GREEN, bars=(1, 2), edge=.08, head=True)
    for M, a, b, f in ((E, Y0, Y1, -X1), (W, -Y1, -Y0, X0), (N, -X1, -X0, -Y1)):
        L = [((a + b)/2 + s*(b - a)*.25, 1.02, (b - a)*.40, .90) for s in (-1, 1)]; O = [hole(*w) for w in L]; wall(m, a, b, .19, 2.2, f, joint, O, M); blocks(m, a, b, .46, 2.12, f, rose, O, (.62, .28), .035, .016, seed=3, M=M)
        for w in L: window(m, *w, f, GOLD, frame, GREEN, M=M, bars=(2, 1), edge=.07, out=.055)
        m.box((a + .2, f - .05, .42), (b - .2, f + .02, .86), navy_, .02, M=M)
    foot = [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]
    line = [(1.36, Y0), (X1, Y0), (X1, Y1), (X0, Y1), (X0, Y0), (-.36, Y0)] if door else foot; sweep(m, line, soft([(.075, .17), (.075, .36), (.03, .44), (-.02, .44)], .02, 2), GOLD_D, closed=not door)
    if door:
        for s in (-1, 1):
            x = c + s*1.14; m.box((x - .30, -1.56, .17), (x + .30, -1.06, .42), pale, .035); m.lathe([(.25, .40), (.21, .48), (.21, 1.86), (.26, 1.96), (.26, 2.14)], (x, -1.30, 0), rose[1], 18)
            for z in (.86, 1.34, 1.80): m.lathe([(.215, z), (.235, z + .02), (.235, z + .06), (.215, z + .08)], (x, -1.30, 0), joint, 18)
            m.box((x - .055, -1.56, .46), (x + .055, -1.42, 2.0), GOLD, .02)
        m.box((-.38, -1.50, 1.82), (1.38, -1.1, 2.18), rose[1], .035); m.box((-.36, -1.53, 1.80), (1.36, -1.2, 1.90), GOLD, .025); dark_inside(m, -.36, 1.36, .25, 1.84, Y0 - .02, -.2); m.box((-.36, -1.45, .15), (1.36, Y0, .26), pale, .025)
    else:
        for x in (-.75, 1.75): m.box((x - .075, Y0 - .10, .44), (x + .075, Y0, 2.14), GOLD, .02)
    # belts, the glass floor
    P = rect(X0, Y0, X1, Y1); q = soft(P, .05, 2, True); belt = lambda z, o, k=1.0: sweep(m, q, soft([(-.03, z), (o*.7, z), (o, z + .08*k), (o, z + .27*k), (o*.55, z + .38*k), (-.05, z + .38*k)], .035, 2), navy_)
    sweep(m, q, soft([(-.02, 2.08), (.10, 2.08), (.10, 2.17), (-.02, 2.17)], .02, 1), GOLD); belt(2.16, .13); sweep(m, q, [(-.14, 2.5), (-.14, 3.95)], frame)
    for i, (a, b) in enumerate(zip(P, P[1:] + P[:1])): band(m, a, b, 2.56, 1.34, 8 if i % 2 == 0 else 5, frame, GREEN, .075, .07); T, L = edge_of(a, b); k = 8 if i % 2 == 0 else 5; [m.box((.09 + j*(L - .02)/k, -.045, 3.30), ((j + 1)*L/k - .09, .03, 3.42), pane('86e8c4'), .01, M=T) for j in range(k)]
    belt(3.84, .14, 1.2); sweep(m, q, soft([(-.02, 4.26), (.07, 4.28), (.07, 4.46), (.0, 4.50), (-.16, 4.50), (-.18, 4.40)], .025, 2), pale); plate(m, rect(X0 + .1, Y0 + .1, X1 - .1, Y1 - .1), 4.42, nav2)
    # the vault: panes between hoops, gold ends and ridge, a fan at both ends
    r, h, z = 2.18, 1.14, 4.42; f = lambda t, d=0: (c + (r + d)*cos(pi*t), z + (h + d)*sin(pi*t)); y0, y1 = -1.06, 1.76; K = 10
    for i in range(K):
        for j in range(4):
            ya, yb = y0 + (y1 - y0)*j/4, y0 + (y1 - y0)*(j + 1)/4; A, B = f(i/K + .006), f((i + 1)/K - .006); m.quad([(A[0], yb - .03, A[1]), (A[0], ya + .03, A[1]), (B[0], ya + .03, B[1]), (B[0], yb - .03, B[1])][::-1], GREEN if i in (2, 3, 6, 7) else GREEN_D if i in (0, 9) else pane('62d8ae'))
    for j in range(5): y = y0 + (y1 - y0)*j/4; m.tube([(*[f(t/20, .0)[0]], y, f(t/20, .0)[1]) for t in range(21)], .045 if 0 < j < 4 else .03, frame if 0 < j < 4 else GOLD, 6)
    for i in range(1, K): X = f(i/K); m.cyl((X[0], y0, X[1]), (X[0], y1, X[1]), .022, frame, 5, 0)
    arc_ = lambda d: [f(t/22, d) for t in range(23)]
    m.prism(arc_(-.08), y0+.02, y1-.02, GREEN_D, .012)
    for y in (y0, y1): m.prism(arc_(.07) + arc_(-.13)[::-1], y - .07, y + .07, GOLD, .03)
    m.box((c - .10, y0 - .05, z + h - .02), (c + .10, y1 + .05, z + h + .09), GOLD, .03)
    for y, s in ((y0, 1), (y1, -1)):
        m.prism(arc_(-.12), y + s*.01, y + s*.04, GREEN_D, 0); m.prism([(c + 1.62*cos(pi*t/16), z + .84*sin(pi*t/16)) for t in range(17)], y - s*.02, y + s*.02, pane('62d8ae'), .01); m.prism([(c + .95*cos(pi*t/16), z + .46*sin(pi*t/16)) for t in range(17)], y - s*.05, y + s*.01, navy_, .02)
        for i in range(1, 6): t = pi*i/6; m.cyl((c + .9*cos(t), y - s*.03, z + .44*sin(t)), (c + 2.05*cos(t), y - s*.03, z + 1.02*sin(t)), .028, frame, 6, 0)
    if not door: fit(m,(-1.94,-1.38,.19),(2.94,1.94,5.54))
    m.save(floor=.2)

def grand(n):      # the hall with two wings that curve, a drum between them, a glazed porch
    m = Fittings(n); c = .5; ivory_ = stucco('ece0b4'); wallc = stucco('d8ca98'); shade_ = stucco('a89a68'); white = stucco('f6f2e0'); och, och2 = stucco('d8a41c'), stucco('ba8410'); frame = metal('174e3c')
    wing = lambda s: [(c + s*x, y) for x, y in [(1.40, 2.75), (1.40, -1.14), (1.98, -1.24), (2.46, -.96), (2.74, -.42), (2.88, .3), (2.88, 2.75)]]
    for s in (-1, 1):
        P = wing(s) if s > 0 else wing(s)[::-1]; q = soft(P, [.02, .03, .3, .3, .3, .3, .03], 2, True) if s > 0 else soft(P, [.03, .3, .3, .3, .3, .03, .02], 2, True)
        sweep(m, q, [(0, .2), (0, 4.8)], wallc); 
        for z, z2, o, col in ((.17, .32, .13, och2), (.32, .74, .09, och), (.74, .82, .12, och2), (.82, 1.24, .09, och), (1.24, 1.34, .11, och2), (1.98, 2.08, .05, ivory_), (4.36, 4.48, .06, shade_), (4.48, 4.66, .10, ivory_), (4.66, 4.96, .13, white)): sweep(m, q, soft([(-.02, z), (o, z), (o, z2), (-.02, z2)], .02, 1), col)
        sweep(m, q, soft([(.12, 4.9), (.13, 5.0), (-.15, 5.0), (-.17, 4.9), (-.17, 4.7)], .02, 1), white); plate(m, q, 4.74, shade_); xa, xb = sorted((c + s*1.62, c + s*2.62)); boards(m, xa, xb, -.72, 2.55, -4.76, [stucco('cfc08c'), stucco('ddd0a0')], high=.17, M=FLAT)
        # panes on the outside: along the straight side and round the curve
        E_ = [(q[i], q[(i + 1) % len(q)]) for i in range(len(q))]; run = [(a, b) for a, b in E_ if min(abs(a[0] - c), abs(b[0] - c)) > 1.98 and max(a[1], b[1]) <= 2.76 and not (a[1] > 2.7 and b[1] > 2.7)]
        if s < 0: run = run
        pts = [run[0][0]] + [b for a, b in run]; D = [0]
        for a, b in zip(pts, pts[1:]): D.append(D[-1] + math.dist(a, b))
        def at(d):
            for i in range(len(pts) - 1):
                if d <= D[i + 1] + 1e-6: t = (d - D[i])/max(1e-6, D[i + 1] - D[i]); return (pts[i][0] + (pts[i + 1][0] - pts[i][0])*t, pts[i][1] + (pts[i + 1][1] - pts[i][1])*t)
            return pts[-1]
        L = D[-1]; k = 8; lo, hi = .10, L - .10
        for i in range(k):
            a, b = at(lo + (hi - lo)*i/k), at(lo + (hi - lo)*(i + 1)/k); T, w = edge_of(a, b); m.box((-.02, -.05, 2.12), (w + .02, .06, 4.36), frame, .015, M=T)
            for z in (2.22, 3.28): m.box((.05, -.085, z), (w - .05, .0, z + .96), GREEN, .025, M=T); m.box((.12, -.10, z + .60), (w - .12, .0, z + .78), pane('8becc8'), .012, M=T)
        # inner side, looking at the court
        M = W if s > 0 else E; f = (c + 1.40) if s > 0 else -(c - 1.40)
        for i in range(3):
            y = -.28 + i*.72; u = -y if s > 0 else y; m.box((u - .33, f - .05, 2.12), (u + .33, f + .02, 4.36), frame, .015, M=M)
            for z in (2.22, 3.28): m.box((u - .27, f - .08, z), (u + .27, f, z + .96), GREEN, .02, M=M)
    # the drum
    D_ = lambda r: ellipse(c, 1.75, r, r*.95, 20, pi/20); lid(m, D_(1.36), .2, 5.1, wallc, .02)
    for z, z2, o, col in ((1.60, 1.80, .05, ivory_), (2.78, 2.90, .05, ivory_), (3.52, 3.66, .05, ivory_), (4.32, 4.44, .06, white), (4.92, 5.06, .06, shade_), (5.06, 5.34, .12, white)): lid(m, D_(1.36 + o), z, z2 - z, col, .025)
    for i, (a, b) in enumerate(zip(D_(1.37), D_(1.37)[1:] + D_(1.37)[:1])):
        T, L = edge_of(a, b)
        for z, h in ((1.86, .88), (2.94, .56), (3.70, .60)): m.box((-.01, -.03, z), (L + .01, .02, z + h), frame, .008, M=T, segments=1); m.box((.03, -.055, z + .05), (L - .03, 0, z + h - .05), GREEN if i % 2 else pane('54d2a4'), .015, M=T, segments=1)
    for r, z, col in ((1.30, 5.32, white), (1.05, 5.36, och), (.92, 5.39, shade_), (.74, 5.42, och), (.62, 5.45, white)): m.lathe([(r, z - .1), (r, z), (r - .06, z + .03), (0, z + .03)], (c, 1.75, 0), col, 32)
    # porch: gilded arch, a green glass barrel over it, two posts with diamonds
    ark = lambda r, h, z=1.84, k=16: [(c + r*cos(pi*i/k), z + h*sin(pi*i/k)) for i in range(k + 1)]
    for i in range(10):
        for j in range(3):
            ya, yb = -1.10 + j*.57, -1.10 + (j + 1)*.57; g = lambda t: (c + 1.20*cos(pi*t), 1.98 + .74*sin(pi*t)); A, B = g(i/10 + .008), g((i + 1)/10 - .008); m.quad([(A[0], yb - .02, A[1]), (A[0], ya + .02, A[1]), (B[0], ya + .02, B[1]), (B[0], yb - .02, B[1])][::-1], GREEN if (i + j) % 2 else pane('62d8ae'))
    for j in range(4): m.tube([(x, -1.10 + j*.57, z) for x, z in ark(1.19, .74, 1.98)], .035, frame, 6)
    m.prism(ark(1.16,.68,1.98),-1.12,.60,GREEN_D,.012)
    m.box((c - .07, -1.2, 2.68), (c + .07, .62, 2.78), och, .025); m.prism(ark(1.28, .84, 1.96) + ark(1.08, .66, 1.96)[::-1], -1.36, -1.10, och, .04); m.prism(ark(1.10, .68, 1.96) + ark(.66, .26, 1.96)[::-1], -1.30, -1.12, ivory_, .03); m.prism(ark(.70, .32, 1.94) + ark(.58, .20, 1.94)[::-1], -1.36, -1.14, och2, .02); m.box((c - 1.28, -1.36, 1.84), (c - .56, -1.1, 1.98), och, .025); m.box((c + .56, -1.36, 1.84), (c + 1.28, -1.1, 1.98), och, .025)
    for s in (-1, 1):
        x = c + s*1.10; m.box((x - .27, -1.36, .18), (x + .27, -1.0, 1.86), ivory_, .04)
        for i in range(3): z = .28 + i*.50; m.box((x - .22, -1.40, z), (x + .22, -1.3, z + .45), white, .03); m.prism([(x, z + .06), (x + .14, z + .225), (x, z + .39), (x - .14, z + .225)], -1.425, -1.37, GREEN, .015)
        m.box((min(x, c + s*1.45), -1.12, .2), (max(x, c + s*1.45), .8, 2.0), wallc, .02)
    dark_inside(m, -.36, 1.36, .24, 1.9, -1.2, .5); m.box((-.30, -1.95, .16), (1.30, -1.0, .235), och, .015); m.box((-.24, -1.89, .2), (1.24, -1.0, .25), metal('b85a98'), .01)
    for x, y, r in ((c, -1.55, .17), (c - .5, -1.7, .08), (c + .5, -1.7, .08), (c - .5, -1.4, .08), (c + .5, -1.4, .08)): m.prism([(x, y - r), (x + r, y), (x, y + r), (x - r, y)], .245, .26, GOLD, .004, axis='z')
    m.save(floor=.2)
def hotel_door(n):
    m = Model(n)
    for s in (-1, 1):
        a, b = (-.86, -.02) if s < 0 else (.02, .86); m.box((a + .06, -.02, .34), (b - .06, .02, 1.72), GREEN, .008); m.box((a + .10, -.032, 1.18), (b - .10, .032, 1.38), pane('86e8c4'), .01)
        for u, v in (((a, .25), (a + .09, 1.80)), ((b - .09, .25), (b, 1.80)), ((a, .25), (b, .44)), ((a, 1.68), (b, 1.80)), ((a, .82), (b, .89))): m.box((u[0], -.045, u[1]), (v[0], .045, v[1]), GOLD, .014)
        for y in (-.075, .075): m.box((s*.13 - .02, y - .015, .92), (s*.13 + .02, y + .015, 1.28), metal('f2e48a'), .008)
    m.save(floor=.2, ao=.7)

# ---- cottages with orange tiles
PEACH, CREAM_, PINK = stucco('e6bd90'), stucco('f4deae'), stucco('f29aa4'); TILES = [stucco('e8702c'), stucco('d86424'), stucco('f07c34')]; RIDGE = stucco('c85420'); OAK = 'planks__8a5a34'
def peach_wall(m, a, b, f, H=(), M=None):
    plain(m, lambda: wall(m, a, b, .2, 2.62, f, PEACH, H, M))
    for u, v in ([(a - .03, H[-1][0] - .02), (H[-1][2] + .02, b + .03)] if H and H[-1][1] == 0 else [(a - .03, b + .03)]): m.box((u, f - .05, .17), (v, f + .02, .76), PINK, .03, M=M); m.box((u, f - .07, .74), (v, f + .02, .82), stucco('c89a78'), .02, M=M)
    m.box((a - .02, f - .05, 2.24), (b + .02, f + .02, 2.38), CREAM_, .025, M=M)
def stub(m, x, y, z0, z1, w=.36):      # the little chimneys
    m.box((x - w/2, y - w/2, z0), (x + w/2, y + w/2, z1), CREAM_, .035); m.box((x - w/2 - .05, y - w/2 - .05, z1 - .02), (x + w/2 + .05, y + w/2 + .05, z1 + .08), TILES[0], .03); m.box((x - w/2 + .08, y - w/2 + .08, z1 + .06), (x + w/2 - .08, y + w/2 - .08, z1 + .10), 'flat__2a2430', .01)
def door_stones(m, f):
    for s in (-1, 1):
        for i in range(5): m.box((s*.67 - .11 - .02*(i % 2), f - .07 - .012*(i % 2), .2 + i*.385), (s*.67 + .11 + .02*(i % 2), f + .1, .57 + i*.385), CREAM_, .025)
    m.box((-.82, f - .10, 2.08), (.82, f + .1, 2.26), CREAM_, .03); dark_inside(m, -.57, .57, .27, 2.10, f, f + .85); m.box((-.62, f - .2, .15), (.62, f + .1, .28), stucco('b8b0a8'), .025)
def long_cottage(n):
    m = Model(n); X, Y0, Y1 = 2.20, -1.22, 1.46; mid = .12; ez, rz = 2.52, 3.42; front = [(s*1.52, 1.12, .72, .82) for s in (-1, 1)]; H = [hole(*w) for w in front] + [(-.57, 0, .57, 2.1)]; peach_wall(m, -X, X, Y0, H)
    for w in front:
        window(m, *w, Y0, OAK, 'planks__a8703c', bars=(2, 2), edge=.08, out=.05); x = w[0]; m.box((x - .47, Y0 - .24, .92), (x + .47, Y0 + .02, 1.02), OAK, .02); m.box((x - .44, Y0 - .23, .99), (x + .44, Y0 - .05, 1.11), 'planks__b07a44', .02); r = random.Random(4)
        leaves(m, [((x - .38 + i*.045, Y0 - .15 + r.uniform(-.05, .05), 1.12), (cos(i*2.4), sin(i*2.4), .6), r.uniform(.6, .95)) for i in range(18)], .11, .09, .5, high=1.5); [m.ball((x - .34 + i*.136, Y0 - .16 + .05*(i % 2), 1.21), .045, 'flat__' + ('f27a92' if i % 2 else 'fff0d0'), (1, 1, .7), n=1) for i in range(6)]
    for M, a, b, f in ((E, Y0, Y1, -X), (W, -Y1, -Y0, -X)):
        q = (mid + .42) if M is E else -(mid + .42); O = [hole(q, 1.10, .74, .84)]; peach_wall(m, a, b, f, O, M); window(m, q, 1.10, .74, .84, f, OAK, 'planks__a8703c', M=M, bars=(2, 2), edge=.08, out=.05); u = mid if M is E else -mid
        m.prism([(a, 2.6), (b, 2.6), (u, rz - .06)], f, f + .1, PEACH, 0, M=M); m.box((u - .2, f - .05, 2.62), (u + .2, f + .02, 2.98), CREAM_, .025, M=M); [m.box((u - .15, f - .065, 2.68 + i*.09), (u + .15, f, 2.72 + i*.09), stucco('b08a68'), .008, M=M) for i in range(3)]
    peach_wall(m, -X, X, -Y1, (), N); door_stones(m, Y0)
    X_ = X + .14; ya, yb = Y0 - .30, Y1 + .30; zz = ez - .06
    for a, b, c, d, s in (((-X_, ya, zz), (X_, ya, zz), (X_, mid, rz), (-X_, mid, rz), 1), ((X_, yb, zz), (-X_, yb, zz), (-X_, mid, rz), (X_, mid, rz), 2)): tiles(m, a, b, c, d, TILES, (.30, .27), .05, seed=s)
    m.prism([(ya, zz - .02), (ya, zz - .12), (mid, rz - .14), (yb, zz - .12), (yb, zz - .02), (mid, rz - .01)], -X_ + .03, X_ - .03, stucco('7a4430'), .015, axis='x')
    for s in (-1, 1):
        x = s*(X_ - .03)
        for y in (ya, yb): m.prism([(y, zz + .06), (y, zz - .15), (mid, rz - .12), (mid, rz + .07)], x - .045, x + .045, stucco('a84a24'), .02, axis='x')
    gutter(m, (-X_, ya - .06, zz - .01), (X_, ya - .06, zz - .01), stucco('8a4c34'), .055); cap(m, (-X_ - .02, mid, rz + .07), (X_ + .02, mid, rz + .07), RIDGE, .10, .30)
    for s in (-1, 1): stub(m, s*1.69, -.78, 2.85, 3.46); stub(m, s*1.69, 1.0, 2.85, 3.46)
    fit(m,(-2.31,-1.5,.25),(2.31,1.75,3.56))
    m.save(floor=.2)
def round_cottage(n):
    m = Model(n); Y0, Y1 = -1.32, 1.28; P = [(-.80, Y0), (.80, Y0), (1.34, -.72), (1.34, .72), (.80, Y1), (-.80, Y1), (-1.34, .72), (-1.34, -.72)]
    for i, (a, b) in enumerate(zip(P, P[1:] + P[:1])):
        T, L = edge_of(a, b)
        if i == 0: wall(m, 0, L, .2, 2.62, 0, PEACH, [(L/2 - .57, 0, L/2 + .57, 2.1)], T); m.box((0, -.05, 2.28), (L, .02, 2.40), CREAM_, .02, M=T); continue
        O = [hole(L/2, 1.20, .42, .62)] if i in (2, 6) else []; peach_wall(m, 0, L, 0, O, T)
        if O: window(m, L/2, 1.20, .42, .62, 0, OAK, 'planks__a8703c', M=T, bars=(1, 2), edge=.07, out=.05)
        elif i in (1, 7, 3, 5): m.box((L/2 - .16, -.04, 1.46), (L/2 + .16, .02, 1.72), CREAM_, .02, M=T); [m.box((L/2 - .12, -.055, 1.51 + j*.07), (L/2 + .12, 0, 1.54 + j*.07), stucco('b08a68'), .006, M=T) for j in range(3)]
    door_stones(m, Y0)
    r0, r1 = 1.41, .32; R = lambda r, z: [(r*K8*cos(pi/8 + pi*i/4 - pi/2 - pi/8 + pi/8), r*K8*sin(pi/8 + pi*i/4 - pi/2 - pi/8 + pi/8), z) for i in range(8)]
    def R(r, z): return [(r*K8*cos(pi*(i - .5)/4 - pi/2), r*K8*sin(pi*(i - .5)/4 - pi/2), z) for i in range(8)]
    lo, hi = R(r0, 2.60), R(r1, 3.90); m.prism([p[:2] for p in R(r0 - .02, 0)], 2.44, 2.56, stucco('7a4430'), .02, axis='z'); skin(m, [R(r0 - .03, 2.54), R(r1, 3.86)], stucco('7a4430'), True)
    for i in range(8): j = (i + 1) % 8; tiles(m, lo[i], lo[j], hi[j], hi[i], TILES, (.30, .27), .05, seed=i); cap(m, V(lo[i]) + V((0, 0, .05)), V(hi[i]) + V((0, 0, .05)), RIDGE, .065, .24)
    for i in range(8): T, L = edge_of(lo[i][:2], lo[(i + 1) % 8][:2]); m.box((-.02, -.03, 2.45), (L + .02, .05, 2.61), stucco('a84a24'), .02, M=T)
    m.lathe([(.36, 3.84), (.36, 3.94), (.29, 3.98), (.29, 4.20), (.36, 4.24), (.36, 4.34), (.22, 4.36), (.20, 4.22), (0, 4.22)], (0, 0, 0), CREAM_, 16); m.lathe([(.38, 4.22), (.40, 4.30), (.36, 4.38), (.20, 4.38)], (0, 0, 0), TILES[0], 16)
    for s in (-1, 1): stub(m, s*.80, -.80, 2.95, 3.50, .30)
    fit(m,(-1.45,-1.45,.25),(1.45,1.45,4.32))
    m.save(floor=.2)

# ---- the chapel
def chapel(n):
    m = Model(n); brick_ = [stucco('b06c4c'), stucco('a26044'), stucco('bc7a5a')]; joint = stucco('8a5240'); st = stucco('dcdce6'); st2 = stucco('b4b2ac'); slate = [stucco('60606e'), stucco('6c6c7c'), stucco('56566a')]; ridge = stucco('8c8c9c'); blue_ = pane('3c6cf4')
    wx, y0, y1 = 2.78, -1.74, 1.74; wall_ = lambda a, b, f, H=(), M=None, z1=2.1: (wall(m, a, b, .2, z1, f, joint, H, M), blocks(m, a, b, .52, z1 - .02, f, brick_, H, (.34, .15), .028, .014, seed=3, M=M))
    for s in (-1, 1):
        a, b = sorted((s*1.44, s*wx)); w = (s*2.12, 1.12, .40, .46); wall_(a, b, y0, [hole(*w)]); window(m, *w, y0, st, st2, blue_, bars=(1, 2), edge=.09, out=.06)
    for M, a, b, f in ((E, y0, y1, -wx), (W, -y1, -y0, -wx)):
        L = [(-.80, 1.0, .40, .56), (.80, 1.0, .40, .56)]; O = [hole(*w) for w in L]; wall_(a, b, f, O, M); m.prism([(a, 2.08), (b, 2.08), (0, 3.02)], f, f + .1, joint, 0, M=M); blocks(m, a, b, 2.08, 3.0, f, brick_, size=(.34, .15), depth=.028, gap=.014, M=M, shape=lambda x, z: abs(x) < (3.0 - z)*1.74/.92)
        for w in L: window(m, *w, f, st, st2, blue_, M=M, bars=(1, 2), edge=.09, out=.06)
        m.box((-.12, f - .07, .4), (.12, f + .02, 2.9), st, .03, M=M)
    wall_(-wx, wx, -y1, (), N); sweep(m, [(1.5, y0), (wx, y0), (wx, y1), (-wx, y1), (-wx, y0), (-1.5, y0)], soft([(.20, .17), (.20, .34), (.10, .44), (.06, .52), (-.02, .52)], .025, 2), st2, closed=False)
    for x in (-wx, wx):
        for y in (y0, y1): m.box((x - .11, y - .10, .4), (x + .11, y + .10, 2.12), st, .03)
    # slate roof of the nave, stone gables
    ex, ez, rz = wx + .04, 2.06, 3.10
    for s in (-1, 1):
        a = [(-ex, -1.98, ez), (ex, -1.98, ez), (ex, 0, rz), (-ex, 0, rz)] if s < 0 else [(ex, 1.92, ez), (-ex, 1.92, ez), (-ex, 0, rz), (ex, 0, rz)]; tiles(m, *a, slate, (.28, .24), .04, seed=4 + s)
        m.box((-ex, s*1.92 - .10, 1.96), (ex, s*1.92 + .10, 2.12), st, .03)
    m.prism([(-1.96, ez - .02), (1.92, ez - .02), (0, rz - .02)], -ex, ex, slate[2], .0, axis='x')
    for x in (-ex, ex):
        for s in (-1, 1): m.prism([(s*2.02, ez - .04), (s*2.02, ez + .16), (0, rz + .20), (0, rz - .02)], x - .10, x + .10, st, .03, axis='x')
        hull(m, [(x + i*r, j*r, z) for i in (-1, 1) for j in (-1, 1) for r, z in ((.15, 3.22), (.17, 3.34), (.10, 3.50), (.03, 3.62))], st, .02)
    cap(m, (-ex, 0, rz + .10), (ex, 0, rz + .10), st, .12, .34)
    # the porch block between two piers, a round arch, a coffered door niche
    start = len(m.bm.verts)
    fy = -2.46; m.box((-1.42, -2.36, .3), (1.42, -.35, 3.12), joint, .02)
    for M, a, b, f in ((E, -2.3, -1.8, -1.42), (W, 1.8, 2.3, -1.42)): blocks(m, a, b, .5, 2.9, f, brick_, size=(.34, .15), depth=.03, gap=.014, M=M)
    doorway(m, -.86, .86, .25, 1.96, -4, -1.05)
    for s in (-1, 1):
        x = s*1.24; m.box((x - .32, -2.90, .17), (x + .32, -1.9, .42), st2, .035); m.box((x - .24, -2.80, .40), (x + .24, -2.0, 2.92), st, .05); m.box((x - .15, -2.83, .62), (x + .15, -2.7, 2.5), st2, .03); m.box((x - .32, -2.90, 2.80), (x + .32, -1.98, 3.32), st, .045); m.box((x - .20, -2.93, 2.90), (x + .20, -2.8, 3.22), st2, .025); m.box((x - .10, -2.96, 2.98), (x + .10, -2.85, 3.14), st, .02)
    A = lambda r, z=1.80: [(r*cos(pi*i/18), z + r*.86*sin(pi*i/18)) for i in range(19)]
    m.prism(A(1.02) + A(.80)[::-1], -2.66, -2.30, st, .035); m.prism(A(.82), -2.52, -2.34, brick_[1], 0); m.box((-.07, -2.60, 1.86), (.07, -2.42, 2.52), st, .02)
    for i in (1, 2, 4, 5): t = pi*i/6; m.cyl((0, -2.53, 1.84), (.8*cos(t), -2.53, 1.84 + .69*sin(t)), .03, st2, 6, 0)
    m.box((-1.0, -2.64, 1.78), (1.0, -2.30, 1.94), st, .03)
    for s in (-1, 1): m.box((s*.93 - .10, -2.62, .3), (s*.93 + .10, -2.2, 1.82), st, .03)
    dark_inside(m, -.85, .85, .30, 1.90, -2.5, -1.1); m.box((-1.0, -2.95, .15), (1.0, -2.2, .30), st2, .03); m.box((-1.0, -2.78, 2.98), (1.0, -2.3, 3.24), st, .035)
    for s in (-1, 1): m.box((s*.42 - .03, -1.16, .3), (s*.42 + .03, -1.10, 1.9), 'flat__3a2c2a', .01)
    m.bm.verts.ensure_lookup_table()
    for v in m.bm.verts[start:]:
        v.co.y -= .24*max(0,min(1,(-v.co.y-1.8)/.9))
    # skirt roof round the tower, the tower, its dome
    B, T_ = rect(-1.44, -2.62, 1.44, -.22), rect(-1.02, -2.32, 1.02, -.60); b_, t_ = [(*p, 3.24) for p in B], [(*p, 3.68) for p in T_]
    for i in range(4): j = (i + 1) % 4; m.quad([b_[i], b_[j], t_[j], t_[i]], slate[2]); tiles(m, b_[i], b_[j], t_[j], t_[i], slate, (.26, .22), .035, seed=i); cap(m, b_[i], t_[i], ridge, .05, .2)
    sweep(m, soft(rect(-1.04, -2.34, 1.04, -.58), .05, 2, True), soft([(-.02, 3.56), (.08, 3.56), (.08, 3.74), (-.04, 3.78)], .02, 1), st)
    O = [(x, y) for x, y in ((-.62, -2.36), (.62, -2.36), (.96, -2.02), (.96, -1.02), (.62, -.68), (-.62, -.68), (-.96, -1.02), (-.96, -2.02))]; sweep(m, O, [(0, 3.5), (0, 4.62)], joint)
    for i, (a, b) in enumerate(zip(O, O[1:] + O[:1])):
        T, L = edge_of(a, b); w = [(L/2, 4.00, .26, .32)] if i % 2 == 0 else []; blocks(m, 0, L, 3.76, 4.58, 0, brick_, [hole(*q) for q in w], size=(.30, .14), depth=.028, gap=.014, M=T, seed=i)
        for q in w: m.box((q[0] - .21, -.07, q[1] - .08), (q[0] + .21, .02, q[1] + q[3] + .08), st, .025, M=T); m.box((q[0] - .12, -.085, q[1]), (q[0] + .12, .0, q[1] + q[3]), blue_ if i else st2, .015, M=T)
        m.box((-.09, -.06, 3.70), (.09, .05, 4.62), st, .025, M=T)
    sweep(m, soft(O, .03, 1, True), soft([(-.02, 4.52), (.10, 4.54), (.12, 4.62), (.12, 4.70), (-.02, 4.76)], .02, 2), st)
    cx, cy = 0, -1.52; rows = [([(cx + (x - cx)*k, cy + (y - cy)*k) for x, y in O], z) for k, z in ((1.08, 4.70), (.98, 4.98), (.76, 5.18), (.36, 5.28))]
    for (p, z), (q, zz) in zip(rows, rows[1:]):
        for i in range(8): j = (i + 1) % 8; m.quad([(*p[i], z), (*p[j], z), (*q[j], zz), (*q[i], zz)], slate[2]); tiles(m, (*p[i], z), (*p[j], z), (*q[j], zz), (*q[i], zz), slate, (.24, .20), .03, seed=i)
    for i in range(8): m.tube([(*p[i], z + .03) for p, z in rows], .04, ridge, 6)
    m.box((-.34, -1.86, 5.24), (.34, -1.18, 5.33), st, .025); hull(m, [(i*r, cy + j*r, z) for i in (-1, 1) for j in (-1, 1) for r, z in ((.20, 5.30), (.21, 5.44), (.12, 5.62), (.03, 5.78))], st, .02)
    fit(m,(-3.01,-3.20,.25),(3.01,1.82,5.49))
    m.save(floor=.2)

# ---- the gym of the Quake: blue glass towers in a brown castle
BR, BR2, OR, OR2, YL = metal('a0682c'), metal('7c4c1c'), metal('e09a1e'), metal('f6cc5c'), metal('ffe48a'); SKY = [pane('84bce8'), pane('a8d6f8')]
def star_ring(m, x, y, z, r, turn=0):
    T = put(x, y, z, Matrix.Rotation(radians(turn), 4, 'Z')); ring(m, (0, .05, 0), r*.80, r, .10, OR, 24, T); star(m, 0, 0, 0, r*.80, YL, M=T)
def castle(n):
    m = Fittings(n)
    def glassed(P, z0, z1, rows, frame=BR, w=.06):
        for i, (a, b) in enumerate(zip(P, P[1:])):
            T, L = edge_of(a, b); k = max(1, round(L/.42)); m.box((0, -.01, z0), (L, .08, z1), BR2, 0, M=T)
            for u in range(k):
                for v in range(rows): m.box((u*L/k + w/2, -.05, z0 + v*(z1 - z0)/rows + w/2), ((u + 1)*L/k - w/2, .02, z0 + (v + 1)*(z1 - z0)/rows - w/2), SKY[(u + v) % 2], .02, M=T, segments=1)
            m.box((-.08, -.10, z0 - .02), (.08, .06, z1 + .02), frame, .03, M=T); m.box((L - .08, -.10, z0 - .02), (L + .08, .06, z1 + .02), frame, .03, M=T)
            for h in (z0, z1): m.box((0, -.08, h - .05), (L, .04, h + .05), frame, .02, M=T)
    def turret(P, c, z0, roof, k_lamps, wide=1.0):
        """Crown with teeth and lamps, then a glazed spire with a star."""
        q = soft(P, .04, 1, True); sweep(m, q, soft([(-.05, z0), (.08, z0), (.16, z0 + .12), (.16, z0 + .30), (-.1, z0 + .34)], .03, 2), BR2); sweep(m, q, soft([(.04, z0 + .30), (.10, z0 + .32), (.10, z0 + .62), (.02, z0 + .70), (-.2, z0 + .74)], .03, 2), BR)
        for a, b in zip(P, P[1:] + P[:1]):
            T, L = edge_of(a, b); k = max(2, round(L/.36))
            for i in range(k): x = (i + .5)*L/k; m.box((x - .09, -.23, z0 + .02), (x + .09, .0, z0 + .30), BR, .03, M=T, segments=1); m.ball(T @ V((x, -.115, z0 + .50)), .055, light('fffbe6'), n=1)
        z = z0 + .70; ring_ = [[(c[0] + (p[0] - c[0])*k, c[1] + (p[1] - c[1])*k) for p in P] for k in (.92, .74, .50, .22)]; hh = [z, z + roof*.40, z + roof*.74, z + roof]
        for (A, za), (B, zb) in zip(zip(ring_, hh), zip(ring_[1:], hh[1:])):
            for i in range(len(P)):
                j = (i + 1) % len(P); a, b, d, e = V((*A[i], za)), V((*A[j], za)), V((*B[j], zb)), V((*B[i], zb)); m.quad([a, b, d, e], BR2); nn = (b - a).cross(e - a).normalized()*.03; g = lambda u, v: a.lerp(b, u).lerp(e.lerp(d, u), v) + nn; kk = 2 if (b - a).length > .5 else 1
                for u in range(kk): m.quad([g((u + .07)/kk, .06), g((u + .93)/kk, .06), g((u + .93)/kk, .94), g((u + .07)/kk, .94)], SKY[(i + u) % 2])
        for i in range(len(P)): m.tube([(*R_[i], h) for R_, h in zip(ring_, hh)], .045, OR, 6)
        for R_, h in zip(ring_[1:3], hh[1:3]): m.tube([(*p, h) for p in R_ + R_[:1]], .032, OR, 6)
        m.lathe([(.32*wide, 0), (.30*wide, .10), (.16, .44), (.10, .52)], (*c, z + roof - .04), BR, 8, start=22.5); return z + roof + .46
    # centre tower over the door
    C = [(-1.22, -.56), (-1.22, -1.72), (-.72, -2.22), (.72, -2.22), (1.22, -1.72), (1.22, -.56)]; core = C; lid(m, core, .12, 4.1, BR, .03); doorway(m, -.96, .96, .1, 2.14, -3, -.62)
    glassed([C[1], C[2]], 2.3, 3.95, 3); glassed([C[2], C[3]], 2.3, 3.95, 3); glassed([C[3], C[4]], 2.3, 3.95, 3); glassed([C[4], C[5]], 2.3, 3.95, 3); glassed([C[0], C[1]], 2.3, 3.95, 3)
    for i in (1, 2, 3, 4): x, y = C[i]; m.box((x - .13, y - .13, .12), (x + .13, y + .13, 4.1), BR, .04); [m.ball((x*1.0, y - .15, z), .05, light('fffbe6'), n=1) for z in (2.7, 3.15, 3.6)]
    sweep(m, C[1:5], soft([(.05, 2.10), (.14, 2.12), (.14, 2.26), (.05, 2.32)], .02, 1), OR, closed=False)
    crown = [(-1.16, -.62), (-1.16, -1.70), (-.68, -2.18), (.68, -2.18), (1.16, -1.70), (1.16, -.62)]; top = turret(crown, (0, -1.32), 3.98, 1.42, 6); star_ring(m, 0, -.95, 7.02, .46); m.cyl((0, -1.2, 6.3), (0, -.95, 6.62), .09, BR, 8)
    # the door's frame and the emblem: a ball and a bolt on a dark diamond
    for s in (-1, 1): m.box((s*.98 - .13, -2.34, .12), (s*.98 + .13, -1.9, 2.2), BR, .04); m.box((s*.98 - .07, -2.38, .5), (s*.98 + .07, -2.28, 1.9), OR, .02)
    m.box((-1.12, -2.36, 2.08), (1.12, -1.9, 2.32), OR, .04); dark_inside(m, -.95, .95, .25, 2.13, -2.2, -.65); m.box((-1.05, -2.5, .1), (1.05, -1.9, .24), metal('8a2430'), .02)
    T = put(.05, -2.42, 3.02); m.prism([(0, -.68), (.68, 0), (0, .68), (-.68, 0)], -.04, .12, metal('5a3414'), .04, M=T); m.prism([(0, -.58), (.58, 0), (0, .58), (-.58, 0)], -.07, .0, metal('7a4a1e'), .02, M=T)
    ring(m, (-.10, -.06, .08), .20, .38, .08, metal('ec4a4a'), 18, T, 50, 190); disc(m, (-.10, -.06, .08), .13, .09, metal('f4f4f4'), 14, T); m.prism([(.52, .46), (.10, .08), (-.32, -.16), (.06, -.20), (.10, -.52), (.26, -.10)], -.20, -.10, metal('ffe84a'), .015, M=T)
    # wings of glass behind golden lattices
    for s in (-1, 1):
        a, b = (1.24, 2.98) if s > 0 else (-2.98, -1.24); f = -1.30; m.box((a, f, .12), (b, -.1, 2.60), BR2, .02); glassed([(a, f), (b, f)], .55, 2.5, 4); m.box((a, f - .14, .12), (b, f + .02, .50), OR, .04); m.box((a, f - .17, .44), (b, f + .02, .56), BR, .03); m.box((a, f - .14, 2.46), (b, f + .3, 2.68), BR, .04); m.box((a, f - .16, 2.64), (b, f + .32, 3.10), OR, .05); m.box((a, f - .18, 3.02), (b, f + .36, 3.16), BR, .035)
        x0, x1, z0, z1 = a + .10, b - .10, .60, 2.44; w, h = x1 - x0, z1 - z0
        for q in range(-2, 3):
            for d in (1, -1):
                P = []; k = q*w/2      # lines across a square of w x h, cut at its edge
                for t in (0, 1): P.append((t*w, t*h if d > 0 else (1 - t)*h))
                p0, p1 = (P[0][0] + k, P[0][1]), (P[1][0] + k, P[1][1]); cut = [t for t in (0, 1, (0 - p0[0])/(p1[0] - p0[0]), (w - p0[0])/(p1[0] - p0[0])) if 0 <= t <= 1 and -.001 <= p0[0] + (p1[0] - p0[0])*t <= w + .001]
                if len(cut) < 2 or max(cut) - min(cut) < .05: continue
                A, B = [(x0 + p0[0] + (p1[0] - p0[0])*t, f - .16, z0 + p0[1] + (p1[1] - p0[1])*t) for t in (min(cut), max(cut))]; m.cyl(A, B, .045, OR, 6, 0)
    # corner towers
    for s in (-1, 1):
        c = (s*3.88, .32); P = [(c[0] + x, c[1] + y) for x, y in ((-.52, -.96), (.52, -.96), (.98, -.50), (.98, .66), (-.98, .66), (-.98, -.50))]; lid(m, P, .12, 3.5, BR, .03); glassed(P[:4], .6, 3.12, 5); glassed([P[5], P[0]], .6, 3.12, 5)
        sweep(m, soft(P, .04, 1, True), soft([(.14, .12), (.14, .34), (.08, .50), (.0, .54)], .03, 2), OR); [m.ball((c[0] + x, c[1] + y - .1, z), .05, light('fffbe6'), n=1) for x, y in ((-.52, -.96), (.52, -.96)) for z in (1.5, 2.0, 2.5)]
        R8 = [(c[0] + .94*cos(pi*(i + .5)/4), c[1] - .0 + .84*sin(pi*(i + .5)/4)) for i in range(8)]; turret(R8, c, 3.12, 1.20, 5); star_ring(m, c[0], c[1] + .12, 5.82, .44)
        # flood lights: a post with a golden ball, a plate, its beam
        x, y = s*3.0, -1.68; hull(m, [(x + i*a, y + j*b, z) for i in (-1, 1) for j in (-1, 1) for a, b, z in ((.36, .50, .12), (.26, .26, .85), (.20, .16, 1.20))], metal('3a7494'), .05); m.box((x - .20, y - .50, .62), (x + .20, y - .36, .92), YL, .02, M=None); [m.box((x - .13, y - .515, .70 + j*.08), (x + .13, y - .48, .73 + j*.08), BR, .004) for j in range(2)]
        m.lathe([(.16, 1.18), (.12, 1.30), (.20, 1.38)], (x, y, 0), OR, 12); m.ball((x, y, 1.74), .40, OR, n=3); m.lathe([(.405, -.03), (.42, 0), (.405, .03)], (x, y, 1.74), YL, 24); disc(m, (x, y - .36, 1.74), .15, .07, YL, 16); disc(m, (x, y - .42, 1.74), .09, .03, light('fff6d8'), 14)
        for a, b, r0, r1 in (((s*3.0, -1.36, 2.1), (s*3.02, -1.20, 6.5), .14, .23), ((s*2.0, 2.2, .15), (s*2.46, 2.25, 11.8), .16, .33)):
            rows = [[tuple(V(a).lerp(V(b), t) + V(((r0 + (r1 - r0)*t)*cos(2*pi*i/12), (r0 + (r1 - r0)*t)*sin(2*pi*i/12), 0))) for i in range(12)] for t in (0, .33, .66, 1)]; skin(m, rows, 'beam__cfe8f4', True, sway=lambda v, a=a, b=b: .30*max(0, 1 - (v.z - a[2])/(b[2] - a[2])))
        m.lathe([(.26, .12), (.26, .3), (.18, .36), (0, .36)], (s*2.0, 2.2, 0), BR2, 12)
    # the walls of the open hall behind
    Q = [(-2.96, .46), (-2.96, 2.36), (2.96, 2.36), (2.96, .46)]
    for a, b in zip(Q, Q[1:]):
        for z0, z1, w, col in ((.12, 2.86, .13, BR2), (2.62, 2.78, .20, OR), (2.80, 3.10, .24, BR)): a_, b_ = V((*a, 0)), V((*b, 0)); T, L = edge_of(a, b); m.box((-w, -w, z0), (L + w, w, z1), col, .035, M=T)
    glassed([(2.76,2.51),(.94,2.51),(-.94,2.51),(-2.76,2.51)],.7,2.33,3)
    for x in (-2.85,-.94,.94,2.85):
        m.box((x-.09,2.46,.12),(x+.09,2.75,2.7),BR,.026)
        m.box((x-.14,2.45,.08),(x+.14,2.81,.39),OR,.024)
    plate(m, rect(-2.8, -.6, 2.8, 2.25), 2.36, metal('5a3a18'))
    for j in range(7):
        y=.36+.27*j
        m.box((-2.81,y,2.37),(2.81,y+.25,2.44),BR if j%2 else BR2,.012)
    m.save(floor=.12)
def castle_door(n):
    m = Model(n); R_, D_ = metal('c03a3c'), metal('7a2024')
    P = [(-.97, -1.78), (-.55, -2.06), (0, -2.14), (.55, -2.06), (.97, -1.78)]
    for i, (a, b) in enumerate(zip(P, P[1:])):
        T, L = edge_of(a, b); m.box((.03, -.03, .24), (L - .03, .03, 2.06), R_, .012, M=T)
        for u, v in (((.02, .16), (L - .02, .34)), ((.02, 2.0), (L - .02, 2.13)), ((.02, .16), (.10, 2.13)), ((L - .10, .16), (L - .02, 2.13))): m.box((u[0], -.05, u[1]), (v[0], .05, v[1]), OR, .014, M=T)
        up = (i in (1, 2)); z = 1.14 if up else .86; m.box((.05, -.055, z), (L - .05, .055, z + .12), YL, .014, M=T); m.box((.14, -.045, 1.38), (L - .14, .045, 1.90), D_, .02, M=T); m.box((.14, -.045, .42), (L - .14, .045, z - .08), D_, .02, M=T)
    for s in (-1, 1): m.cyl((s*.10, -2.20, .98), (s*.10, -2.20, 1.46), .028, YL, 8); [m.cyl((s*.10, -2.20, z), (s*.10, -2.10, z), .018, YL, 6, 0) for z in (1.02, 1.42)]
    m.save(floor=.14, ao=.7)

# ---- the market hall
def market(n):
    m = Fittings(n); post, st, dark = map(metal, 'aeb0bc 7e808a 50535e'.split()); roof_ = [metal('b4b6c4'), metal('a2a5b4')]; seam = metal('d4d6e2'); wood_ = ['planks__947b63', 'planks__a88e72']; box_ = stucco('b8bac0'); rust = metal('a85220')
    for x in (-3.845, 3.845):
        for y in (-3.845, -1.155, 1.155, 3.845): m.box((x - .22, y - .22, .2), (x + .22, y + .22, .42), st, .03); m.box((x - .155, y - .155, .4), (x + .155, y + .155, 3.05), post, .035); m.box((x - .20, y - .20, 2.78), (x + .20, y + .20, 2.98), st, .025)
    m.box((-3.72, -3.9, .16), (3.72, 3.9, .255), stucco('706452'), .02); blocks(m, -3.68, 3.68, -3.86, 3.86, -.25, [stucco('7b735a'), stucco('6b6350')], size=(.74, .74), depth=.02, gap=.03, M=FLAT, bond=0)
    # roof: five slopes under seams, gables with boards
    S = [(-4.25, 3.36), (-2.9, 4.24), (-1.5, 4.55), (0, 4.75), (1.5, 4.55), (2.9, 4.24), (4.25, 3.36)]; ya, yb = -4.37, 4.37; d_ = -.20
    m.prism(S + [(x, z + d_) for x, z in S[::-1]], ya + .04, yb - .04, dark, .02)
    for i, (a, b) in enumerate(zip(S, S[1:])):
        L = math.dist(a, b); T = put(a[0], 0, a[1], Matrix.Rotation(-math.atan2(b[1] - a[1], b[0] - a[0]), 4, 'Y'))
        for j in range(4):
            y0, y1 = ya + (yb - ya)*j/4, ya + (yb - ya)*(j + 1)/4; k = 2
            for u in range(k):      # plates with cut corners, as the old roof's six-sided fields
                x0, x1 = .05 + u*(L - .06)/k, .02 + (u + 1)*(L - .06)/k; q = .16; P = [(x0 + q, y0 + .10), (x1 - q, y0 + .10), (x1, y0 + .10 + q), (x1, y1 - .10 - q), (x1 - q, y1 - .10), (x0 + q, y1 - .10), (x0, y1 - .10 - q), (x0, y0 + .10 + q)]; m.prism(P, .0, .045, roof_[(i + j + u) % 2], .018, axis='z', M=T)
    for j in range(5): y = ya + (yb - ya)*j/4; y = min(max(y, ya + .07), yb - .07); m.tube([(x, y, z + .05) for x, z in S], .075 if j % 4 else .09, seam, 8)
    for x, z in S[1:-1]: m.cyl((x, ya + .1, z + .05), (x, yb - .1, z + .05), .045, seam, 8, 0)
    for s in (-1, 1): m.box((s*4.17 - .10, ya, 3.0), (s*4.17 + .10, yb, 3.42), st, .04); gutter(m, (s*4.30, -s*yb, 3.34), (s*4.30, s*yb, 3.34), st, .07)
    for M in (None, N):
        G = [(-4.2, 3.02), (4.2, 3.02)] + [(x, z - .08) for x, z in S[::-1]]; m.prism(G, ya + .05, ya + .16, dark, 0, M=M)
        for i in range(11):
            x = -3.75 + i*.75; z = next(a[1] + (b[1] - a[1])*(x - a[0])/(b[0] - a[0]) for a, b in zip(S, S[1:]) if a[0] <= x <= b[0]); m.box((x - .13, ya - .01, 3.05), (x + .13, ya + .12, z - .16), st, .025, M=M)
        m.box((-4.2, ya - .04, 2.96), (4.2, ya + .16, 3.12), st, .03, M=M)
        for a, b in zip(S, S[1:]): hull(m, [(p[0], y, p[1] + o) for p in (a, b) for y in (ya - .06, ya + .10) for o in (-.24, .10)], post, .03, M=M)
    # stalls: a grey counter, trays of fruit, boards with prices, an awning rail
    r = random.Random(5); fruit = (('c8602c', 'a84a24', 'd87a34'), ('c8b83c', 'b09a34', 'dcd060'), ('c04438', '9c2c2c', 'd86050'), ('6c9c3c', '4c7c34', '98b848'))
    for ix, x in enumerate((-2.315, 2.0)):
        for iy, (y0, y1) in enumerate(((-3.77, -1.64), (1.64, 3.71))):
            x0, x1 = x - 1.32, x + 1.32; m.box((x0, y0, .24), (x1, y1, .98), box_, .04); m.box((x0 - .04, y0 - .04, .22), (x1 + .04, y1 + .04, .36), st, .03); m.box((x0 - .03, y0 - .05, .96), (x1 + .03, y1 + .05, 1.12), wood_[0], .03)
            for i in range(4): m.box((x0 + .06 + i*.65, y0 - .025, .44), (x0 + .63 + i*.65, y0 + .02, .88), stucco('d2d4d8'), .02)
            m.box((x + .30, y0 - .07, .64), (x + .62, y0, .92), metal('d0a030'), .02); text_lines(m, x + .34, x + .58, .68, .88, y0 - .07, metal('7a5a10'))
            for i in range(4):
                for j in range(2):
                    u0, v0 = x0 + .06 + i*.645, y0 + .06 + j*(y1 - y0 - .1)/2; u1, v1 = u0 + .60, v0 + (y1 - y0 - .2)/2; k = fruit[(i + j*2 + ix + iy) % 4]
                    for a, b in (((u0, v0), (u1, v0 + .04)), ((u0, v1 - .04), (u1, v1)), ((u0, v0), (u0 + .04, v1)), ((u1 - .04, v0), (u1, v1))): m.box((*a, 1.10), (*b, 1.24), wood_[1], .01, segments=1)
                    m.quad([(u0, v0, 1.14), (u1, v0, 1.14), (u1, v1, 1.14), (u0, v1, 1.14)], 'planks__6b4a34')
                    for p in range(2):
                        for q in range(3): m.ball((u0 + .16 + p*.25 + r.uniform(-.02, .02), v0 + .15 + q*(v1 - v0 - .30)/2 + r.uniform(-.02, .02), 1.21 + r.uniform(0, .03)), .118, 'flat__' + r.choice(k), n=1)
            for dx in (-.72, .72): m.cyl((x + dx, (y0 + y1)/2, 1.0), (x + dx, (y0 + y1)/2, 2.82), .045, st, 8)
            for dx in (-.42, .42): T = put(x + dx, (y0 + y1)/2 - .03, 1.96); m.box((-.36, -.05, -.34), (.36, .05, .34), wood_[0], .025, M=T); m.box((-.30, -.065, -.28), (.30, .065, .28), metal('2c4238'), .015, M=T); text_lines(m, -.24, .24, -.22, .22, -.065, metal('d8dcc8'), M=T); text_lines(m, -.24, .24, -.22, .22, -.065, metal('d8dcc8'), M=join(T, N))
            f = -4.30 if y0 < 0 else 4.30; m.box((x - 1.02, f - .06, 2.70), (x + 1.02, f + .06, 3.02), rust, .03); m.box((x - .96, f - .085, 2.78), (x + .96, f + .085, 2.94), metal('cc7034'), .02)
            hull(m, [(x + i*.98, f + (0 if o else -math.copysign(.62, f)), z) for i in (-1, 1) for o, z in ((1, 2.74), (0, 2.96), (1, 2.68), (0, 2.90))], rust, .015)
            for dx in (-.5, .5): m.lathe([(.05, .50), (.09, .44), (.20, .26), (.18, .26), (.05, .40)], (x + dx, (y0 + y1)/2 - .4, 2.38), dark, 12); m.ball((x + dx, (y0 + y1)/2 - .4, 2.66), .08, light('ffeab0'), n=2); m.cyl((x + dx, (y0 + y1)/2 - .4, 2.86), (x + dx, (y0 + y1)/2 - .4, 4.3), .012, dark, 5, 0)
    for s in (-1, 1):
        for y, w in ((-2.5, 2.3), (0, 2.0), (2.5, 2.3)):
            if s > 0: m.box((3.98, y - w/2, 2.68), (4.12, y + w/2, 3.02), rust, .03); m.box((4.08, y - w/2 + .06, 2.76), (4.145, y + w/2 - .06, 2.94), metal('cc7034'), .02)
    fit(m,(-4.25,-4.37,.25),(4.25,4.37,4.75))
    m.save(floor=.24)

# ---- the way to the tournament: a blue ribbed roof on grey walls
def pass_(n):
    m = Model(n); g0, g1, g2 = map(metal, 'a6a8ae 888b92 6c6f78'.split()); white = metal('e4e6ea'); blue_, deep_ = metal('1c22c0'), metal('0c1080'); och = metal('b87a14'); y0, y1 = -2.72, 3.96; red_, navy_ = light('ff5a1c'), metal('1c2468')
    for s in (-1, 1):
        S = [(2.49, .22), (2.49, 1.38), (2.17, 2.62), (2.13, 3.0), (1.72, 3.0), (1.44, 2.62), (1.75, 1.38), (1.75, .22)]; m.prism([(s*x, z) for x, z in S], y0, y1 - .70, g1, .04); m.prism([(s*x, z) for x, z in [(2.49, .22), (2.49, 1.38), (1.75, 1.38), (1.75, .22)]], y1 - .75, y1, g1, .04)
        m.prism([(s*x, z) for x, z in [(2.56, .20), (2.56, .60), (1.69, .60), (1.69, .20)]], y0 - .04, y1 + .04, g2, .035); m.prism([(s*x, z) for x, z in [(2.56, .84), (2.56, 1.0), (1.69, 1.0), (1.69, .84)]], y0 - .03, y1 + .03, g0, .03)
        for sx, f in ((1, 2.49), (-1, 1.75)):
            k = 11
            for i in range(k): a = y0 + .06 + (y1 - y0 - .12)*i/k; b = a + (y1 - y0 - .12)/k - .05; x = sorted((s*(f + sx*.045), s*(f - sx*.03))); m.box((x[0], a, .63), (x[1], b, .81), red_ if i % 3 == 0 else navy_, .02)
        # window fields in the leaning walls, with bars of light that go from yellow to green
        for i in range(3):
            a, b = y0 + .42 + i*1.95, y0 + 1.86 + i*1.95
            hull(m, [(s*(2.49 - .32*(z - 1.38)/1.24 + o), y, z) for z in (1.52, 2.50) for y in (a, b) for o in (.055, -.05)], g2, .02); q = 5
            for j in range(q): z = 1.62 + j*.17; x = 2.49 - .32*(z - 1.38)/1.24; hull(m, [(s*(x - .0*o + o), y, z + h - (o*0)) for y in (a + .12, b - .12) for o, h in ((.085, .0), (.085, .09), (-.02, .0), (-.02, .09))], light(('8cff9c', 'a8ff8c', 'ccff84', 'ecff84', 'ffe06c')[j]) , .012)
            for y in (a - .22, b + .10): hull(m, [(s*(x + o), yy, z) for x, z in ((2.49, 1.02), (2.49, 1.38), (2.17, 2.62), (2.13, 2.98)) for yy in (y, y + .12) for o in (.08, -.05)], g0, .025)
        m.box((*sorted((s*1.66, s*2.20))[:1], y0 - .03, 2.92), (sorted((s*1.66, s*2.20))[1], y1 - .68, 3.08), g0, .035)
        for a, b in ((-2.70, -1.66), (-1.22, .47), (.91, 2.59)): x = s*1.88; m.tube([(x, y, z) for y, z in soft([(a + .07, 3.04), (a + .07, 3.42), (b - .07, 3.42), (b - .07, 3.04)], .16, 4)], .115, och, 10); [m.lathe([(.18, 3.05), (.18, 3.12), (.12, 3.16)], (x, y, 0), g2, 12) for y in (a + .07, b - .07)]
        hull(m, [(s*x, y, z) for x, z in ((1.75, .24), (2.49, .24), (2.49, 1.0), (1.75, 1.0)) for y in (y1 - .05,)] + [(s*x, 5.45, .25) for x in (1.75, 2.45)], g1, .03); m.quad([(s*1.86, y1 + .1, .985), (s*2.38, y1 + .1, .985), (s*2.36, 5.38, .285), (s*1.84, 5.38, .285)][::s], light('9cf0dc'))
        # lit lines on the inside
        x = s*1.66
        for z, col in ((1.12, 'f7ff94'), (1.26, 'adff94')): m.box((min(x, s*1.76), y0 + .1, z), (max(x, s*1.76), y1 - .85, z + .07), light(col), .015)
    ark = lambda d: [((1.75 + d)*cos(pi*i/16), 3.0 + (.75 + d)*sin(pi*i/16)) for i in range(17)]
    m.prism(ark(0) + ark(-.10)[::-1], y0, 2.88, blue_, .01)
    for i in range(16):
        for j in range(5): a, b = y0 + (2.88 - y0)*j/5 + .16, y0 + (2.88 - y0)*(j + 1)/5 - .16; p, q = ark(.0)[i], ark(.0)[i + 1]; T = put(p[0], 0, p[1], Matrix.Rotation(-math.atan2(q[1] - p[1], q[0] - p[0]), 4, 'Y')); L = math.dist(p, q); m.box((.012, a, -.03), (L - .012, b, .03), blue_ if (i + j) % 2 else deep_, .012, M=T, segments=1)
    for j in range(6): y = y0 + (2.88 - y0)*j/5; y = min(max(y, y0 + .1), 2.78); m.prism(ark(.09) + ark(-.16)[::-1], y - .10, y + .10, g0, .035)
    m.prism(ark(.02), 2.86, 2.98, g1, .02)
    # the green sign of the tournament over the far mouth
    T = put(0, 3.05, 3.42, Matrix.Rotation(radians(-10), 4, 'X') @ Matrix.Rotation(pi, 4, 'Z')); H = lambda r: [(r*cos(pi*i/3), r*.80*sin(pi*i/3)) for i in range(6)]; m.prism(H(.55), -.18, .06, metal('5a9a28'), .035, M=T); m.prism(H(.46), -.22, -.10, light('9cf05c'), .02, M=T); emblem(m, (0, -.22, 0), .27, .06, metal('f4fce8'), metal('426b21'), T, 20)
    plate(m, rect(-1.76, y0, 1.76, y1), .262, metal('8e939c')); [m.box((-1.62, y0 + .1 + i*.95, .24), (1.62, y0 + .96 + i*.95, .285), metal('a2a8b0' if i % 2 else '969ca6'), .015) for i in range(7)]
    m.save(floor=.2)

# ---- the house of the seasons (Route 6)
def lab(n):
    m = Model(n); g, lite, dark = map(metal, '7c7e88 b6b8c0 4c525e'.split()); teal = metal('4c626e'); blue1_, blue2_, deep_ = metal('2a5cd8'), metal('4c84f0'), metal('0c2c90'); brown = stucco('6c4a40')
    # base in two halves beside the way in
    for s in (-1, 1):
        P = [(s*x, y) for x, y in ((.86, 1.94), (.86, -2.19), (2.66, -2.19), (3.10, -1.75), (3.10, 1.94))]; P = P if s > 0 else P[::-1]; lid(m, P, .17, .22, brown, .03); lid(m, [(x*.985, y) for x, y in P], .37, .20, blue1_, .04); lid(m, [(s*.98 + (x - s*.98)*.90, y*.93 - .02) for x, y in P], .55, .035, lite, .012)
    # ground floor: teal panels, machines, corner posts
    G = [(-2.30, -1.09), (-1.36, -1.80), (-.62, -2.08), (.62, -2.08), (1.36, -1.80), (2.30, -1.09)]
    for s in (-1, 1):
        a, b = sorted((s*1.62, s*2.86)); m.box((a, -.98, .5), (b, 1.70, 3.55), teal, .03)
        for y in (-.98, 1.66): m.box((s*2.86 - .14, y - .10, .5), (s*2.86 + .14, y + .12, 3.5), lite, .04)
        M = E if s > 0 else W; f = -2.86
        for u in (.0, .92): q = u if s > 0 else -u; m.box((q - .40, f - .05, .72), (q + .40, f + .02, 1.98), dark, .025, M=M); window(m, q, .98, .56, .78, f - .03, lite, dark, M=M, bars=(2, 2), edge=.07, out=.05, deep=.02)
        # the bent pipe with its box, on the side
        x = s*3.02; m.box((x - .33, .58, .18), (x + .33, 1.54, .98), g, .05); m.box((x - .22, .70, .96), (x + .22, 1.42, 1.24), dark, .03); m.tube([(s*u, 1.04, z) for u, z in soft([(3.17, 1.1), (3.17, 2.54), (2.6, 2.54)], .34, 5)], .20, lite, 12)
        for z in (1.40, 1.68, 1.96, 2.24): m.lathe([(.205, z), (.245, z + .03), (.245, z + .10), (.205, z + .13)], (s*3.17, 1.04, 0), g, 14)
    sweep(m, G, [(0, .5), (0, 3.9)], teal, closed=False); m.box((-1.7, -1.0, .5), (1.7, 1.70, 3.6), dark, .02); doorway(m, -.56, .56, .28, 2.0, -3, -1.32)
    for i, (a, b) in enumerate(zip(G, G[1:])):
        T, L = edge_of(a, b)
        if i == 2: continue
        m.box((.08, -.06, .66), (L - .08, .02, 1.98), dark, .025, M=T); k = 2 if L > 1 else 1
        for j in range(k):
            x0, x1 = .14 + j*(L - .28)/k + .03, .14 + (j + 1)*(L - .28)/k - .03; m.box((x0, -.10, .74), (x1, .0, 1.26), g, .02, M=T); [m.box((x0 + .05, -.125, .82 + q*.10), (x1 - .05, -.05, .86 + q*.10), dark, .006, M=T) for q in range(4)]; m.box((x0, -.10, 1.34), (x1, .0, 1.88), lite if j else teal, .02, M=T); m.box((x0 + .07, -.12, 1.44), (x1 - .07, .0, 1.70), pane('90b8cc'), .012, M=T); m.box((x0 + .08, -.12, 1.76), (x0 + .16, -.05, 1.82), light('ff8a3a' if j else '7cff9c'), .01, M=T)
        m.box((-.07, -.09, .55), (.07, .04, 2.1), lite, .03, M=T)
    # the blue belt that swings out over the door
    B = [(-3.0, 1.88), (-3.0, -1.72), (-1.25, -1.90), (-.7, -2.30), (0, -2.41), (.7, -2.30), (1.25, -1.90), (3.0, -1.72), (3.0, 1.88)]; q = soft(B, [.02, .30, .5, .3, .3, .3, .5, .30, .02], 5, True); lid(m, q, 2.04, .70, deep_, .03); sweep(m, q, soft([(-.02, 2.02), (.05, 2.06), (.07, 2.22), (.07, 2.34), (.02, 2.42)], .03, 2), deep_); sweep(m, q, soft([(.0, 2.36), (.06, 2.40), (.06, 2.68), (-.06, 2.80), (-.42, 2.86), (-.6, 2.86)], .05, 2), blue1_); sweep(m, q, soft([(.04, 2.46), (.09, 2.46), (.09, 2.56), (.04, 2.56)], .015, 1), blue2_)
    # upper floor: five windows in a bow, the blue half-round roof above them
    for i, (a, b) in enumerate(zip(G, G[1:])):
        T, L = edge_of(a, b); m.box((.03, -.12, 2.84), (L - .03, .04, 3.78), g, .04, M=T); w = min(.62, L*.52); m.box((L/2 - w/2 - .10, -.17, 2.98), (L/2 + w/2 + .10, -.06, 3.60), lite, .03, M=T); m.box((L/2 - w/2, -.185, 3.06), (L/2 + w/2, -.10, 3.52), pane('b8c4ec'), .02, M=T); m.box((L/2 - w/2 - .13, -.21, 2.92), (L/2 + w/2 + .13, -.08, 2.99), lite, .02, M=T); m.box((-.05, -.10, 2.8), (.05, .05, 3.8), dark, .02, M=T)
    U = G + [(2.30, -.9), (-2.30, -.9)]; sweep(m, G, soft([(.04, 3.70), (.16, 3.72), (.16, 3.86), (.06, 3.92), (-.12, 3.92)], .025, 2), lite, closed=False); plate(m, U, 3.86, blue1_)
    # the main roof: a blue slope with raised ribs in a grey frame, a second field behind
    f = lambda y: 3.69 + (y + 1.06)*(4.31 - 3.69)/1.37 if y < .31 else 4.31 + (y - .31)*(4.62 - 4.31)/1.44
    m.prism([(-1.06, 3.0), (1.75, 3.0), (1.75, 4.60), (.31, 4.29), (-1.06, 3.67)], -2.93, 2.93, g, .035, axis='x'); m.prism([(-1.08, 3.2), (-1.08, 3.72), (.31, 4.35), (1.78, 4.66), (1.78, 4.50), (.31, 4.18), (-.90, 3.62), (-.90, 3.2)], -3.0, -2.72, lite, .04, axis='x'); m.prism([(-1.08, 3.2), (-1.08, 3.72), (.31, 4.35), (1.78, 4.66), (1.78, 4.50), (.31, 4.18), (-.90, 3.62), (-.90, 3.2)], 2.72, 3.0, lite, .04, axis='x')
    for ya, yb, k in ((-.86, .16, 7), (.50, 1.60, 5)):
        T, L = put(0, ya, f(ya) + .0, Matrix.Rotation(math.atan2(f(yb) - f(ya), yb - ya), 4, 'X')), math.hypot(yb - ya, f(yb) - f(ya)); m.box((-2.55, 0, -.02), (2.55, L, .04), deep_, .015, M=T)
        for i in range(k): m.box((-2.42, .06 + i*(L - .08)/k, .02), (2.42, .02 + (i + .86)*(L - .08)/k, .085), blue2_ if i % 2 else blue1_, .022, M=T)
    for y in (.33,): m.box((-2.95, y - .14, f(y) - .05), (2.95, y + .14, f(y) + .06), lite, .03)
    m.box((-2.95, 1.62, 4.40), (2.95, 1.80, 4.70), lite, .035); m.box((-2.95, -1.12, 3.52), (2.95, -.92, 3.76), lite, .035)
    # Paired air intakes and a clerestory over the rear maintenance walk.
    for x in (-2,-1,0,1,2):
        m.box((x-.44,1.72,3.12),(x+.44,1.85,4.09),lite,.024)
        m.box((x-.36,1.84,3.21),(x+.36,1.87,3.99),pane('7cb9ee'),.012)
        m.box((x-.47,1.76,3.08),(x+.47,1.93,3.17),dark,.02)
    for x in (-1.87,1.87):
        m.box((x-.53,1.66,.73),(x+.53,1.79,1.76),dark,.022)
        for j in range(7):
            z=.82+.125*j
            m.box((x-.45,1.78,z),(x+.45,1.86,z+.073),lite,.008)
    # the arch of the way in
    for s in (-1, 1): m.box((*[min(s*.62, s*1.30)], -2.58, .17), (max(s*.62, s*1.30), -1.9, 1.76), teal, .05); m.box((min(s*.74, s*1.18), -2.62, .42), (max(s*.74, s*1.18), -2.5, 1.62), g, .03); m.box((min(s*.86, s*1.06), -2.645, .56), (max(s*.86, s*1.06), -2.56, 1.48), pane('a8d0e0'), .02)
    m.prism([(-1.34, 1.70), (-1.34, 1.90), (-.72, 2.42), (.72, 2.42), (1.34, 1.90), (1.34, 1.70), (.60, 1.70), (.60, 1.86), (.40, 2.04), (-.40, 2.04), (-.60, 1.86), (-.60, 1.70)], -2.66, -1.86, lite, .05); m.prism([(-.46, 2.06), (.46, 2.06), (.38, 2.32), (-.38, 2.32)], -2.70, -2.6, blue1_, .02)
    dark_inside(m, -.62, .62, .32, 2.04, -2.40, -1.34); m.box((-.86, -2.7, .15), (.86, -2.2, .31), g, .025)
    fit(m,(-3.38,-2.56,.19),(3.38,1.94,4.62))
    m.save(floor=.2)
def lab_door(n):
    m = Model(n); a, b, f = -1.06, .06, metal('0a5c86'); m.box((a + .05, -.02, .48), (b - .05, .02, 1.94), pane('38b0e4'), .006)
    for u, v in (((a, .375), (a + .10, 2.0)), ((b - .10, .375), (b, 2.0)), ((a, .375), (b, .56)), ((a, 1.88), (b, 2.0)), ((-.54, .5), (-.46, 1.95)), ((a, 1.12), (b, 1.20))): m.box((u[0], -.05, u[1]), (v[0], .05, v[1]), f, .014)
    for x in (-.62, -.38): [m.box((x - .018, y - .012, 1.26), (x + .018, y + .012, 1.56), metal('dfe6ea'), .008) for y in (-.07, .07)]
    m.box((-.98, -.03, 1.62), (-.60, .03, 1.76), pane('a4e2fa'), .01); m.box((-.40, -.03, 1.62), (-.02, .03, 1.76), pane('a4e2fa'), .01); m.bm.transform(put(0,-.125,0)); m.save(floor=.3, ao=.7)

# ---- the moon of Driftveil: a tower of green lamps on a bed of flowers
def moon(n):
    m = Model(n); st = stucco('b2b2b4'); coal, ash = metal('3a3436'), metal('6a6266'); gold1, gold2, gold3 = metal('c8a040'), metal('e8cc6c'), metal('94762c'); jade = [light('3ce08a'), light('9cf4c4')]
    O = lambda r: ellipse(0, 0, r, r, 8, pi/8); sweep(m, soft(O(2.40), .05, 2, True), soft([(-.24, .12), (0, .12), (.02, .30), (.06, .34), (.06, .56), (.0, .62), (-.24, .62), (-.27, .5)], .025, 2), st); lid(m, O(2.2), .3, .24, stucco('4a3a2c'), .01)
    r = random.Random(7); S = []
    for i in range(300): a, q = i*2.39996, 1.10 + 1.08*sqrt_(i/300); S.append(((q*cos(a), q*sin(a), .56 + r.uniform(0, .07)), (cos(a*3), sin(a*3), .55), r.uniform(.45, .9)))
    leaves(m, S, .24, .20, .5, high=1.1)
    for i in range(54):
        a, q = i*2.39996 + .3, 1.32 + .80*sqrt_(i/54); x, y = q*cos(a), q*sin(a); col = ('f8f4ec', 'f0a03c', 'e88c8c')[i % 3]
        for k in range(5): b = 2*pi*k/5 + i; m.ball((x + .062*cos(b), y + .062*sin(b), .74), .056, 'flat__' + col, (1, 1, .5), n=1)
        m.ball((x, y, .765), .036, 'flat__f0cc30', n=1)
    def belt(r0, z, h, bulbs, col=gold1):      # a gold hoop set with lamps
        m.lathe([(r0 - .10, z), (r0, z + .02), (r0 + .06, z + h*.5), (r0, z + h - .02), (r0 - .12, z + h)], (0, 0, 0), col, 8, .02, start=22.5)
        for i in range(bulbs): a = 2*pi*i/bulbs; k = cos(pi/8)/cos((a + pi/8) % (pi/4) - pi/8); q = (r0 + .05)*k; m.ball((q*cos(a), q*sin(a), z + h*.5), h*.30, light(('fff4d0', 'ff9c8c', 'a4f49c')[i % 3]), n=1)
    def lamps(r0, r1, z0, z1):      # eight lit fields between dark bars
        P, Q = O(r0), O(r1); m.prism(O(min(r0, r1) - .10), z0, z1, metal('14603c'), 0, axis='z')
        for i in range(8):
            j = (i + 1) % 8; a, b, c_, d = V((*P[i], z0)), V((*P[j], z0)), V((*Q[j], z1)), V((*Q[i], z1)); g = lambda u, v, o: a.lerp(b, u).lerp(d.lerp(c_, u), v) + V((a.x + b.x, a.y + b.y, 0)).normalized()*o
            hull(m, [g(u, v, o) for u in (.06, .94) for v in (.06, .94) for o in (.02, -.06)], jade[0], .02); hull(m, [g(u, v, o) for u in (.2, .8) for v in (.24, .76) for o in (.045, -.02)], jade[1], .015); m.cyl(a, d, .05, metal('1c8048'), 8, 0)
    m.lathe([(1.36, .5), (1.36, .84), (1.28, .88)], (0, 0, 0), coal, 8, .02, start=22.5); belt(1.32, .84, .32, 24); lamps(1.18, 1.06, 1.16, 1.78); m.lathe([(1.14, 1.76), (1.14, 1.84), (.92, 2.06), (.62, 2.10)], (0, 0, 0), ash, 8, .02, start=22.5)
    for i in range(4): a = pi/4 + i*pi/2; m.box((-.13, -.11, 0), (.13, .11, 1.05), coal, .03, M=put(.52*cos(a), .52*sin(a), 2.04, around(degrees_(a)))); [m.box((-.16, -.14, z), (.16, .14, z + .06), ash, .015, M=put(.52*cos(a), .52*sin(a), 2.04, around(degrees_(a)))) for z in (.12, .84)]
    m.lathe([(.17, 2.0), (.17, 3.1)], (0, 0, 0), light('c8d8e4'), 12); m.lathe([(.86, 2.50), (.95, 2.53), (.95, 2.72), (.86, 2.75), (.70, 2.75), (.68, 2.50), (.86, 2.50)], (0, 0, 0), coal, 24)
    m.lathe([(.60, 3.02), (.80, 3.06)], (0, 0, 0), coal, 8, start=22.5); belt(.80, 3.04, .22, 18); lamps(.64, .60, 3.26, 3.86); m.lathe([(.66, 3.84), (.70, 3.88), (.70, 3.96), (.4, 4.04), (.24, 4.14), (.20, 4.24)], (0, 0, 0), gold1, 8, .015, start=22.5); m.lathe([(.44, 3.98), (.44, 4.04)], (0, 0, 0), light('ffe7a5'), 16)
    # the golden crescent: a hollow sickle, open to the upper right
    k = 26; rows = []; mid = []; c = (-.05, 5.26)
    for i in range(k + 1):
        t = i/k; a = radians(62 + t*290); w = sin(pi*min(1, max(0, t)))**.72; R0 = 1.06; ri = R0 - .50*w - .02; hw = .44*w + .02; y = -.20 - .15*cos(a); co, si = cos(a), sin(a); P = lambda rr, yy: (c[0] + rr*co, y + yy, c[1] + rr*si); rows.append([P(R0, -hw), P(R0 + .05*w, 0), P(R0, hw), P((R0 + ri)/2 + .02, hw*.96), P(ri, hw*.42), P(ri + .02, 0), P(ri, -hw*.42), P((R0 + ri)/2 + .02, -hw*.96)]); mid.append((P(R0 + .02, -hw), P(R0 + .02, hw)))
    skin(m, [q[::-1] for q in rows], gold2, True)
    for q in (0, 1): m.tube([p[q] for p in mid], .032, gold3, 6)
    m.tube([rows[i][1] for i in range(2, k - 1)], .035, gold1, 6)
    m.lathe([(.22, 4.18), (.30, 4.24), (.18, 4.34)], (-.05, -.24, 0), gold1, 12)
    T = put(-.42, -.18, 6.16, Matrix.Rotation(radians(-18), 4, 'Y')); m.box((-.30, -.13, .30), (.18, .13, .52), gold1, .04, M=T); [m.cyl((x, 0, -.06), (x*1.1, 0, .34), .028, gold3, 8, M=T) for x in (-.18, -.06, .06)]
    for s in (-1, 1):
        x = s*1.71; m.box((x - .17, -.17, .4), (x + .17, .17, 1.24), coal, .04); m.box((x - .20, -.20, .40), (x + .20, .20, .62), ash, .03); T = put(x, 0, 1.24, Matrix.Rotation(radians(-s*22), 4, 'Y')); m.lathe([(.12, 0), (.20, .16), (.18, .16), (.10, .05)], (0, 0, 0), ash, 14, M=T); m.lathe([(.16, .13), (0, .15)], (0, 0, 0), light('fff0c0'), 14, M=T)
        a, b = V((x, 0, 1.38)), V((s*1.07, 0, 3.25)); cone = [[tuple(a.lerp(b, t) + V(((.13 + .23*t)*cos(2*pi*i/12), (.13 + .23*t)*sin(2*pi*i/12), 0))) for i in range(12)] for t in (0, .35, .7, 1)]; skin(m, cone, 'beam__ffe7a5', True, sway=lambda v: .42*max(0, 1 - (v.z - 1.38)/1.87))
    up = [[((.42 + .62*t)*cos(2*pi*i/20), (.42 + .62*t)*sin(2*pi*i/20), 4.04 + .54*t) for i in range(20)] for t in (0, .5, 1)]; skin(m, up, 'beam__ffe7a5', True, sway=lambda v: .30*max(0, 1 - (v.z - 4.04)/.54)); m.save(floor=.12)
def sqrt_(v): return math.sqrt(v)
def degrees_(v): return math.degrees(v)
def light(c): return 'lamp__' + c
def band(m, p, q, z, h, count, frame, fill, bar=.055, depth=.095):
    from drift_parts import band as f; f(m, p, q, z, h, count, frame, fill, bar, depth)

# ---- the liner that comes into Castelia's harbour
def liner(n):
    m = Fittings(n); white, g1, g2, dark = map(metal, 'eceeef c2c6ca 8c9298 4a4e56'.split()); red_ = metal('8c2a2a'); deck = ['planks__e2a450', 'planks__d29444']; pool_ = metal('5ca0ac'); H = [(-19.85, 0), (-16.15, -6), (14, -6), (24.36, 0), (14, 6), (-16.15, 6)]
    q = soft(H, [1.2, 1.4, 4, .5, 4, 1.4], 5, True); sweep(m, q, soft([(-.5, .06), (-.22, .15), (-.10, .62), (-.04, 1.1)], .2, 2), red_); sweep(m, q, soft([(-.06, .60), (.02, .60), (.02, .74), (-.06, .74)], .02, 1), white); sweep(m, q, soft([(-.06, .72), (.0, 1.3), (.05, 1.95), (.05, 2.30), (-.10, 2.34), (-.12, 2.0)], .05, 2), white); sweep(m, q, soft([(.02, 1.18), (.075, 1.20), (.075, 1.36), (.03, 1.38)], .02, 1), g2)
    inside = [(p[0]*.985, p[1]*.965) for p in q]; plate(m, inside, 2.02, 'planks__c48a40'); 
    for a, b in ((-15.6, -13.6), (13.4, 19.5)): boards(m, -4.6 if a < 0 else -3.2, 4.6 if a < 0 else 3.2, a, b, -2.03, deck, high=.4, out=.02, M=join(W, FLAT), length=3)
    for s in (-1, 1): boards(m, -13.8, 13.6, *sorted((s*5.05, s*5.72)), -2.03, deck, high=.33, out=.02, M=FLAT, length=3)
    for i, (a, b) in enumerate(zip(q, q[1:] + q[:1])):
        L = math.dist(a, b)
        if L > .4: a_, b_ = [(p[0]*.99, p[1]*.98, 2.3) for p in (a, b)]; m.cyl((*a_[:2], 2.92), (*b_[:2], 2.92), .035, white, 6, 0); m.cyl((*a_[:2], 2.62), (*b_[:2], 2.62), .02, white, 5, 0); k = max(1, round(L/1.2)); [m.cyl(V(a_).lerp(V(b_), j/k), V(a_).lerp(V(b_), j/k) + V((0, 0, .66)), .03, white, 6, 0) for j in range(k)]
    # portholes
    for s in (-1, 1):
        for i in range(24): x = -14.5 + i*1.2; M = None if s < 0 else N; disc(m, (x if s < 0 else -x, -6.02, 1.58), .17, .05, g1, 14, M); disc(m, (x if s < 0 else -x, -6.06, 1.58), .115, .03, pane('9ec4e0'), 12, M)
    # the two decks of cabins: rows of windows under white bands
    def deck_(P, z, h, inset, k):
        P2 = [(x*(1 - inset/14), y*(1 - inset/6)) for x, y in P]; qa, qb = soft(P, .5, 3, True), soft(P2, .5, 3, True); skin(m, [[(*p, z) for p in qa], [(*p, z + h) for p in qb]], g1, True)
        for a, b, u, v in zip(P, P[1:] + P[:1], P2, P2[1:] + P2[:1]):
            L = math.dist(a, b); c_ = max(2, round(L/k)); A, B, U, W_ = V((*a, z)), V((*b, z)), V((*u, z + h)), V((*v, z + h)); g = lambda s_, t, o: A.lerp(B, s_).lerp(U.lerp(W_, s_), t) + V((b[1] - a[1], a[0] - b[0], 0)).normalized()*o; hull(m, [g(s_, t, o) for s_ in (.03, .97) for t in (.20, .80) for o in (.03, -.1)], dark, .03)
            for i in range(c_):
                s0, s1 = .04 + .92*i/c_ + .012, .04 + .92*(i + 1)/c_ - .012; hull(m, [g(s_, t, o) for s_ in (s0, s1) for t in (.27, .73) for o in (.07, -.05)], pane('dfe6f8') if (i*7) % 5 else pane('b4c4e8'), .03, segments=1)
        for r_, zz in ((qa, z), (qb, z + h)): sweep(m, r_, soft([(-.1, zz - .14), (.14, zz - .12), (.18, zz), (.14, zz + .12), (-.1, zz + .14)], .04, 2), white)
        return qb
    A = [(-14.2, 0), (-13.3, -2.6), (-10, -4.9), (10, -4.9), (13.2, -2.4), (16.3, 0), (13.2, 2.4), (10, 4.9), (-13.3 + 3.3, 4.9), (-13.3, 2.6)]; A = [(-14.2, -1.2), (-10, -4.9), (10, -4.9), (15.9, -.9), (15.9, .9), (10, 4.9), (-10, 4.9), (-14.2, 1.2)]; deck_(A, 2.0, 1.45, .32, 1.25); B = [(x*.955, y*.93) for x, y in A]; plate(m, B, 3.52, white); C = [(x*.93, y*.90) for x, y in A]; top = deck_(C, 3.5, 1.5, .5, 1.25)
    plate(m, top, 5.02, 'planks__d8983f'); boards(m, -11.6, 10.6, -3.1, 3.1, -5.03, deck, high=.42, out=.02, M=FLAT, length=3.2); D = [(x*.98, y*.97) for x, y in top]
    for a, b in zip(D, D[1:] + D[:1]):
        L = math.dist(a, b); m.cyl((*a, 5.72), (*b, 5.72), .035, white, 6, 0); m.cyl((*a, 5.42), (*b, 5.42), .02, white, 5, 0); k = max(1, round(L/1.2)); [m.cyl((a[0] + (b[0] - a[0])*j/k, a[1] + (b[1] - a[1])*j/k, 5.0), (a[0] + (b[0] - a[0])*j/k, a[1] + (b[1] - a[1])*j/k, 5.74), .03, white, 6, 0) for j in range(k)]
    # pools, hatches, benches, funnels, boats, the mast
    for x, z, w, d in ((-8.6, 5.05, 1.0, 1.15), (-4.9, 5.05, 1.0, .8), (4.55, 5.05, .75, .8), (18.2, 2.06, 1.9, 1.05), (-16.2, 2.06, .8, 1.7)): m.box((x - w - .22, -d - .22, z - .05), (x + w + .22, d + .22, z + .14), white, .06); m.box((x - w, -d, z), (x + w, d, z + .16), pool_ if x != -8.6 else dark, .02); m.quad([(x - w + .08, -d + .08, z + .175), (x + w - .08, -d + .08, z + .175), (x + w - .08, d - .08, z + .175), (x - w + .08, d - .08, z + .175)], 'water' if x != -8.6 else dark)
    for x in (-1, 7):
        m.box((x - 1.35, -1.35, 5.0), (x + 1.35, 1.35, 5.32), g1, .06); hull(m, [(x + i*a, j*b, z) for i in (-1, 1) for j in (-1, 1) for a, b, z in ((1.05, 1.05, 5.3), (.92, .95, 6.45))], white, .12); hull(m, [(x + i*a, j*b, z) for i in (-1, 1) for j in (-1, 1) for a, b, z in ((1.02, 1.04, 6.40), (1.0, 1.02, 6.95))], dark, .06); hull(m, [(x + i*a, j*b, z) for i in (-1, 1) for j in (-1, 1) for a, b, z in ((1.03, 1.05, 6.02), (1.01, 1.03, 6.26))], metal('d88a2c'), .03)
        for i in (-1, 1):
            for j in (-1, 1): m.lathe([(.30, 6.9), (.30, 7.1), (.24, 7.12), (.22, 6.98), (0, 6.98)], (x + i*.42, j*.42, 0), g2, 14)
    for s in (-1, 1):
        hull(m, [(x, s*3.42 + w, z) for x, w, z in [(-7.4, 0, 5.75), (-10.0, 0, 5.75)] + [(x, w, z) for x in (-7.8, -9.7) for w, z in ((-.42, 5.78), (.42, 5.78), (-.22, 5.32), (.22, 5.32))]], white, .06); hull(m, [(x, s*3.42 + w, z) for x in (-7.9, -9.6) for w, z in ((-.40, 5.80), (.40, 5.80), (0, 6.12))], metal('e08a2a'), .06)
        for x in (-8.0, -9.5): m.tube([(x, s*2.95, 5.0), (x, s*2.95, 6.0), (x, s*3.15, 6.28), (x, s*3.42, 6.25)], .06, g1, 8); m.cyl((x, s*3.42, 6.25), (x, s*3.42, 6.0), .02, dark, 5, 0)
        for x in (-6.4, -2.9, 1.0, 5.6, 9.2): m.box((x - .55, s*2.55 - .18, 5.03), (x + .55, s*2.55 + .18, 5.30), g1, .04); m.box((x - .5, s*2.55 - .14, 5.28), (x + .5, s*2.55 + .14, 5.35), 'planks__f0d8a8', .02)
    truss(m, [(2.78, 0, 5.0), (2.78, 0, 8.5)], .72, white, (1, 0, 0), .7, .06); m.lathe([(.55, 5.0), (.55, 5.2), (.4, 5.26)], (2.78, 0, 0), g1, 14); m.box((2.35, -.42, 8.45), (3.2, .42, 8.62), g1, .04); m.cyl((2.78, 0, 8.6), (2.78, 0, 10.8), .10, white, 10, .02, r2=.05); m.cyl((2.78, -2.6, 9.74), (2.78, 2.6, 9.74), .05, white, 8, .01); [m.cyl((2.78, s*2.55, 9.74), (2.78, 0, 10.6), .016, g2, 5, 0) for s in (-1, 1)]; m.ball((2.78, 0, 10.8), .10, light('ff5a4a'), n=2); m.box((2.6, -.75, 7.6), (2.72, .75, 7.8), white, .03)
    for y in (-3.6, 3.6): m.lathe([(.14, 0), (.14, .24), (.2, .28), (.2, .36), (0, .4)], (14.6, y*.8, 2.03), dark, 10); m.lathe([(.14, 0), (.14, .24), (.2, .28), (.2, .36), (0, .4)], (-14.8, y, 2.03), dark, 10)
    # bow wave and wake: ribbons of foam at the old water's height
    from houses_55 import foam_ring
    foam_ring(m, H, .075, .55)
    for s in (-1, 1):
        for k0, wd, col in ((0, .34, 'plaster__e8f8ff'), (.9, .20, 'plaster__bfe4f6'), (1.9, .14, 'plaster__9cd0ee')):
            rows = []
            for i in range(41): t = i/40; x = -14.5 - 21.48*t; y = s*(5.9 - k0 + 2.0*t**.8 + .16*sin(i*.9 + k0*3)); w = wd*(1 - t)**.7*(.7 + .5*abs(sin(i*.7))) + .015; rows.append([(x, y - w, .07), (x, y + w, .07)])
            skin(m, rows if s < 0 else rows, col); skin(m, [r_[::-1] for r_ in rows], col)
    fit(m,(-35.98,-8,.06),(25,8,10.87))
    m.save(floor=.06)


MAKERS = dict(o8_0=houses_9.center, o8_93=town.center_door, o8_102=bridge, o8_134=truck, o8_151=town.board_sign('green'), o8_152=town.board_sign('glass'), o8_153=town.stone_sign, o8_154=town.board_sign('wood'), o8_21=rooms_50.build, o8_258=rooms_50.build, o8_54=rooms_50.build, o8_55=rooms_50.build, o8_259=houses_9.blue_door,
    o8_257=castle_door, o8_264=lab_door, o8_327=hotel, o8_328=hotel, o8_329=grand, o8_401=hotel_door, o8_427=pass_, o8_439=lab, o8_44=long_cottage, o8_45=chapel, o8_46=round_cottage, o8_48=moon, o8_51=castle, o8_52=market, ship=liner)
if __name__ == '__main__': main(MAKERS)
