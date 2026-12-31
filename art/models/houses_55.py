"""The World Tournament's harbour: stadium, gate, fountain, ferry, the frigate, vending machine. bash convert/blend.sh art/models/houses_55.py [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from house_parts import *
import houses_52 as aspertia
GREY, MID, DARK, BLACK, BLUE, GOLD = 'metal_painted__b0b2b6', 'metal_painted__85878c', 'metal_painted__54565c', 'metal_painted__33353b', 'metal_painted__1c2cb4', 'metal_painted__c8931c'

def stadium(n):
    m = Model(n); c = .5; cy = 6.1; W_ = lambda i, R, z, k=10: V((c + R*math.cos(2*math.pi*(i + .5)/k), cy + R*math.sin(2*math.pi*(i + .5)/k), z))
    # the round hall behind: leaning piers, dark fields with light strips, a ribbed dome
    for i in range(10):
        a, b = W_(i, 5.0, .3), W_(i + 1, 5.0, .3); d, e = W_(i, 4.55, 4.3), W_(i + 1, 4.55, 4.3); q = (a + b)/2
        hull(m, [W_(i, R, z) + V((math.cos(t + s*1.5708), math.sin(t + s*1.5708), 0))*.24 for t in (2*math.pi*(i + .5)/10,) for s in (-1, 1) for R, z in ((5.14, .3), (4.7, .3), (4.68, 4.4), (4.3, 4.4))], GREY, .06)
        if q.y < 3.2: continue
        m.quad([a, b, e, d], DARK); u = (b - a).normalized(); up = ((d + e)/2 - q).normalized(); out = u.cross(up); L = (b - a).length; T = Matrix.Translation(a) @ Matrix((u, -out, up)).transposed().to_4x4()
        for k in range(2):
            x0 = .34 + k*(L - .68)/2 + .06; x1 = x0 + (L - .68)/2 - .12; m.box((x0, -.06, .15), (x1, .02, 1.18), 'metal_painted__1f6a2a', .03, M=T); m.box((x0 + .08, -.09, .25), ((x0 + x1)/2 - .03, -.03, 1.08), 'metal_painted__2c8a38', .02, M=T); m.box(((x0 + x1)/2 + .03, -.09, .25), (x1 - .08, -.03, 1.08), 'metal_painted__2c8a38', .02, M=T)
            m.box((x0, -.06, 1.35), (x1, .02, 3.75), MID, .04, M=T); m.box((x0 + .05, -.09, 2.05), (x1 - .05, -.03, 2.22), 'lamp__a8f0a0', .02, M=T); m.box((x0 + .05, -.09, 2.60), (x1 - .05, -.03, 2.80), 'lamp__f6ec9a', .02, M=T)
    P = [tuple(W_(i, 4.62, 0).xy) for i in range(10)]; sweep(m, soft(P, .08, 2, True), soft([(-.2, 4.22), (.12, 4.22), (.16, 4.34), (.16, 4.50), (.0, 4.62), (-.42, 4.66)], .03, 2), GREY)
    P2 = [tuple(W_(i, 4.25, 0).xy) for i in range(10)]; dome(m, P2, (c, cy), 4.56, 1.0, BLUE, 7)
    for i in range(10):       # ribs: four broad ones, the others thin
        t = 2*math.pi*(i + .5)/10; pts = [(c + 4.20*math.cos(math.pi/2*k/7)*math.cos(t), cy + 4.20*math.cos(math.pi/2*k/7)*math.sin(t), 4.58 + 1.0*math.sin(math.pi/2*k/7)) for k in range(6)]; m.tube(pts, .035, 'metal_painted__3c4cd0', 6)
    for t in (0, 90, 180, 270):
        T = put(c, cy, 0, Matrix.Rotation(math.radians(t), 4, 'Z')); R = [(4.22*math.cos(math.pi/2*k/8), 4.56 + 1.0*math.sin(math.pi/2*k/8)) for k in range(7)]
        for (x0, z0), (x1, z1) in zip(R, R[1:]): hull(m, [(x, y, z + o) for x, z in ((x0 + .01, z0), (x1 - .01, z1)) for y in (-.20, .20) for o in (-.08, .10)], GREY, .03, M=T, segments=1)
    m.lathe([(1.55, 5.34), (1.55, 5.52), (1.45, 5.60), (1.12, 5.64), (1.04, 5.58), (1.04, 5.46)], (c, cy, 0), GREY, 20); m.lathe([(1.05, 5.50), (.8, 5.60), (.4, 5.68), (.22, 5.69), (.20, 5.74), (0, 5.76)], (c, cy, 0), BLUE, 20)
    # the front building
    X0, X1 = -3.7, 4.7; hull(m, [(x, y, z) for x, y, z in ((X0 - .55, -1.95, .3), (X1 + .55, -1.95, .3), (X0, -1.30, 4.42), (X1, -1.30, 4.42), (X0, 2.9, 4.42), (X1, 2.9, 4.42), (X0 - .55, 2.9, .3), (X1 + .55, 2.9, .3))], DARK, .05); lean = lambda z: -1.95 + (z - .3)*.1578
    if True:
        for s in (-1, 1):
            for x0, x1 in ((c + s*1.75, c + s*2.35), (c + s*3.92, c + s*4.35)): hull(m, [(x, lean(z) - o, z) for x in (x0, x1) for z in (.3, 4.44) for o in (0, .14)], GREY, .04)
            for z in (.40, .62, .84): x0, x1 = c + s*2.35, c + s*3.92; m.box((x0, lean(z) - .12, z), (x1, lean(z) + .05, z + .16), GOLD, .035)
            # banner on two golden bars, with the ball as a sign
            col, lite = ('metal_painted__c21f1f', 'metal_painted__f07a78') if s < 0 else ('metal_painted__1766c4', 'metal_painted__7ab8f4'); bx = c + s*3.12; T = put(bx, lean(1.42) - .10, 1.42, Matrix.Rotation(-math.atan(.1578), 4, 'X')); m.box((-.55, -.03, .05), (.55, .02, 2.38), col, .02, M=T); m.box((-.42, -.045, .18), (.42, .0, 2.25), col, .02, M=T)
            for z in (0, 2.36): m.box((-.70, -.11, z), (.70, .06, z + .13), GOLD, .04, M=T)
            for a_ in (6, 186): ring(m, (0, -.04, 1.72), .26, .35, .03, lite, 16, T, a_, 168)
            ring(m, (0, -.04, 1.72), .09, .15, .03, lite, 14, T); m.box((-.36, -.065, 1.69), (-.14, -.04, 1.75), lite, .008, M=T); m.box((.14, -.065, 1.69), (.36, -.04, 1.75), lite, .008, M=T)
            m.box((bx - .16, -2.62, .27), (bx + .16, -2.32, .44), BLACK, .03); m.cyl((bx, -2.46, .42), (bx, -2.36, .62), .11, BLACK, 12, .02); m.cyl((bx, -2.37, .60), (bx, -2.36, .625), .085, 'lamp__fff4c8', 12, .004)
    for s in (-1, 1):      # sides: piers, gold rails, dark fields
        x = c + s*4.75; M = E if s > 0 else W
        for y in (-1.6, 2.6): hull(m, [(c + s*(4.80 - (z - .3)*.13 + o), y + q, z) for z in (.3, 4.4) for o in (0, .14) for q in (-.24, .24)], GREY, .04)
    sweep(m, soft(rect(X0 - .05, -1.32, X1 + .05, 2.9), .1, 2, True), soft([(-.05, 4.22), (.12, 4.22), (.14, 4.44), (.04, 4.54), (-.22, 4.54)], .03, 2), GREY); plate(m, rect(X0, -1.25, X1, 2.9), 4.46, DARK)
    for s in (-1, 1):
        for y0, y1 in ((-1.02, .22), (.34, 1.58), (1.70, 2.75)): x0, x1 = sorted((c + s*1.95, c + s*3.95)); m.box((x0, y0, 4.44), (x1, y1, 4.56), BLUE, .05)
        m.box((c + s*1.95 - .02, -1.1, 4.44), (c + s*1.95 + .02, 2.8, 4.6), GREY, .015)
    # its vault, with a round nose
    R = 1.42; arc = [(R*math.cos(math.pi*i/16), .98*math.sin(math.pi*i/16)) for i in range(17)]; skin(m, [[(c + x, y, 4.50 + z) for x, z in arc] for y in (-.70, -.6, .6, 1.8, 2.5, 2.6)], BLUE); skin(m, [[(c + x*k, y, 4.50 + z*k) for x, z in arc] for k, y in ((.02, -1.62), (.35, -1.58), (.65, -1.42), (.86, -1.14), (.97, -.86), (1, -.70))], BLUE)
    for y in (-.70, .45, 1.6, 2.6): A = [(c + x*1.045, 4.50 + z*1.05) for x, z in arc]; m.prism(A + [(c + x*.96, 4.50 + z*.96) for x, z in arc[::-1]], y - .10, y + .10, GREY, .025)
    m.box((c - .14, -.70, 5.42), (c + .14, 2.6, 5.56), GREY, .04)
    # the screens
    def screen(M, w):
        m.box((-w, -.16, 0), (w, .22, 2.02), BLACK, .06, M=M); m.box((-w + .10, -.19, .10), (w - .10, -.10, 1.72), DARK, .03, M=M); m.box((-w + .18, -.205, .18), (w - .18, -.12, 1.64), 'lamp__58c8ea', .02, M=M); ring(m, (0, -.205, .91), .42, .50, .012, 'lamp__36a4cc', 24, M); ring(m, (0, -.205, .91), .16, .23, .012, 'lamp__36a4cc', 18, M)
        for i in range(12): a = math.pi*i/6; m.box((-.05, -.217, .50), (.05, -.20, .60), 'lamp__36a4cc', .004, M=join(M, put(0, 0, .91), Matrix.Rotation(a, 4, 'Y'))) if i not in (3, 9) else None
        for i in range(4): x = (i - 1.5)*w*.44; m.cyl(M @ V((x, -.02, 1.98)), M @ V((x, -.24, 1.84)), .10, BLACK, 12, .02, r2=.13); m.cyl(M @ V((x, -.23, 1.846)), M @ V((x, -.25, 1.834)), .105, 'lamp__fffbe0', 12, .004)
    screen(put(c, -2.44, 2.68, Matrix.Rotation(math.radians(-3), 4, 'X')), 1.48)
    for s in (-1, 1): screen(join(put(c + s*5.62, .80, 2.66), E if s > 0 else W, Matrix.Rotation(math.radians(-6), 4, 'X')), 1.40); m.box((c + s*4.6, .1, 3.0), (c + s*5.55, 1.5, 3.3), BLACK, .04)
    # entrance: a deep porch under the front screen, lit along its edges
    for s in (-1, 1):
        hull(m, [(c + s*x, y, z) for x, y, z in ((1.12, -2.55, .3), (1.52, -2.55, .3), (.98, -2.30, 2.74), (1.52, -2.30, 2.74), (1.12, -1.2, .3), (1.52, -1.2, .3), (.98, -1.2, 2.74), (1.52, -1.2, 2.74))], DARK, .05); hull(m, [(c + s*(x + o), y, z) for x, y, z in ((1.12, -2.58, .34), (.99, -2.335, 2.6)) for o in (.05, .15) for y in (y, y + .06)], 'lamp__ffb488', .012); hull(m, [(c + s*(x + o), y, z) for x, y, z in ((1.12, -2.58, .34), (.99, -2.335, 2.6)) for o in (.21, .26) for y in (y, y + .06)], 'lamp__fff0a0', .01)
    m.box((c - 1.52, -2.40, 2.55), (c + 1.52, -1.2, 2.78), DARK, .04); m.quad([(c - 1.1, -2.03, .335), (c + 1.1, -2.03, .335), (c + 1.0, -2.0, 2.56), (c - 1.0, -2.0, 2.56)], 'flat__14151c'); base = [(c - 1.55, -2.1), (c - 1.45, -2.65), (c - 1.1, -2.88), (c + 1.1, -2.88), (c + 1.45, -2.65), (c + 1.55, -2.1)]; m.prism(base, .22, .335, MID, .02, axis='z'); m.prism([(c + (x - c)*.90, y*.985) for x, y in base], .30, .345, 'lamp__ffb488', .006, axis='z'); m.prism([(c + (x - c)*.84, -2.1 + (y + 2.1)*.86) for x, y in base], .30, .355, BLACK, .006, axis='z')
    # girders that climb the front and run back over the roof
    for s in (-1, 1):
        for x0, x1 in ((2.12, 1.80), (4.62, 4.10)): truss(m, [(c + s*x0, -2.42, .3), (c + s*(x0 + x1)/2, -1.98, 2.5), (c + s*x1, -1.62, 4.62), (c + s*x1, -1.30, 4.86), (c + s*x1, 2.9, 4.86)], .38, BLACK, up=(0, -.8, .6), bay=.55, r=.042)
        for y in (-1.55, 2.95): truss(m, [(c + s*5.85, y, .3), (c + s*4.95, y*.96, 4.6), (c + s*4.2, y*.96, 4.86)], .38, BLACK, up=(s*.8, 0, .6), bay=.55, r=.042)
        for z, y in ((1.95, -2.36), (3.2, -2.12)): x = c + s*2.35; m.box((x - .13, y - .10, z - .13), (x + .13, y + .14, z + .13), BLACK, .03); m.cyl((x, y - .09, z), (x, y - .125, z), .10, 'lamp__fffbe0', 14, .008)
    m.save(floor=.3)

def tunnel(n):      # the way in: navy foot walls, light strips, a brown vault with orange ribs and blocks
    m = Model(n); A_, B_ = -2.75, 4.0; navy = 'metal_painted__20247c'; orange = 'metal_painted__ee9420'; pale = 'plaster__d9dade'; mid = (A_ + B_)/2
    m.box((-1.80, A_, .05), (1.80, B_, .16), pale, .01); blocks(m, -1.74, 1.74, A_, B_, -.155, [pale], (), (.87, .84), .012, .03, .012, M=FLAT, bond=0, vary=.04)
    for s in (-1, 1):
        x = lambda q: s*q; m.box((s*1.76, A_, .10), (s*2.46, B_, 1.02), navy, .05); M = E if s > 0 else W; a, b = (A_, B_) if s > 0 else (-B_, -A_)
        m.box((a + .02, -2.50, .24), (b - .02, -2.44, .36), 'metal_painted__343aa4', .02, M=M); m.box((a + .02, -2.50, .82), (b - .02, -2.44, .94), 'metal_painted__343aa4', .02, M=M); m.box((a + .04, -2.485, .60), (b - .04, -2.44, .73), 'lamp__f2541c', .02, M=M)
        m.box((s*1.70, A_, .98), (s*2.52, B_, 1.36), GREY, .06); hull(m, [(s*q, y, z) for y0, y1 in ((A_, B_),) for q, y, z in ((2.36, y0, 1.32), (1.80, y0, 1.32), (2.36, y1, 1.32), (1.80, y1, 1.32), (2.04, y0, 2.66), (1.56, y0, 2.66), (2.04, 3.28, 2.66), (1.56, 3.28, 2.66))], DARK, .03)
        for i in range(7):
            y = A_ + .16 + i*.99
            if y > 3.5: continue
            hull(m, [(s*(q + o), y + t, z) for q, z in ((2.36, 1.32), (2.04, 2.66)) for o in (-.05, .12) for t in (-.15, .15)], GREY, .035)
            if y + .8 < 3.3:
                for z, col in ((1.62, MID), (1.92, 'lamp__f6f0a0'), (2.20, 'lamp__ffc79a'), (2.42, MID)): q = 2.36 - (z - 1.32)*.239; hull(m, [(s*(q + o - k*.028), y + t, z + k*.13) for k in (0, 1) for o in (-.03, .05) for t in (.22, .78)], col, .015)
        m.box((s*1.50, A_, 2.62), (s*2.16, 3.30, 2.99), GREY, .06)
        for i in range(3): y = A_ + .08 + i*2.0; m.box((s*1.74, y, 2.96), (s*2.0, y + 1.72, 3.40), orange, .07); m.box((s*1.96, y + .16, 3.02), (s*2.04, y + 1.56, 3.30), 'metal_painted__ffc070', .03)
        hull(m, [(s*q, 4.0 + t, z) for q, z in ((2.48, .16), (1.78, .16), (2.48, 1.3), (1.78, 1.3)) for t in (-.02, .06)], GREY, .03); m.box((s*1.80, 4.02, .3), (s*1.88, 4.10, 1.2), 'lamp__a4f0a0', .015)
    R = 1.78; arc = [(R*math.cos(math.pi*i/18), 2.97 + .74*math.sin(math.pi*i/18)) for i in range(19)]; ys = [A_ + .02 + (3.2 - A_)*i/12 for i in range(13)]; skin(m, [[(x, y, z) for x, z in arc] for y in ys], 'metal_painted__a86a08'); skin(m, [[(x*.95, y, z - .06) for x, z in arc] for y in ys[::-1]], pale)
    for i in range(7): y = A_ + .08 + i*.975; m.prism([(x*1.03, z + .05) for x, z in arc] + [(x*.95, z - .06) for x, z in arc[::-1]], y - .07, y + .07, orange, .02)
    m.box((-1.62, 3.0, 2.62), (1.62, 3.3, 2.99), GREY, .05); m.prism([(x*.96, z - .03) for x, z in arc], 3.02, 3.20, DARK, .02); m.prism([(x*.62, 2.97 + (z - 2.97)*.66) for x, z in arc], 3.1, 3.25, 'metal_painted__3c3e44', .03)
    # green arrow sign over the mouth, ramp with light strips
    T = put(0, 3.30, 3.44, join(Matrix.Rotation(math.pi, 4, 'Z'), Matrix.Rotation(math.radians(-12), 4, 'X'))); O = [(-.56, 0), (-.34, -.36), (.34, -.36), (.56, 0), (.34, .36), (-.34, .36)]; m.prism(O, -.05, .06, 'metal_painted__5a9428', .03, M=T); m.prism([(x*.84, z*.82) for x, z in O], -.085, 0, 'metal_painted__92dc50', .02, M=T); ring(m, (0, -.08, 0), .10, .17, .03, 'metal_painted__4a7c20', 16, T); m.box((-.34, -.10, -.03), (-.16, -.07, .03), 'metal_painted__4a7c20', .006, M=T); m.box((.16, -.10, -.03), (.34, -.07, .03), 'metal_painted__4a7c20', .006, M=T)
    m.prism([(-2.42, 4.0), (2.42, 4.0), (1.76, 5.46), (-1.76, 5.46)], .02, .14, GREY, .02, axis='z')
    for y0, y1, w0, w1, col, h in ((4.12, 4.24, 1.78, 1.78, 'lamp__fff0a0', .165), (4.34, 4.62, 1.86, 1.74, DARK, .150), (4.70, 4.92, 1.84, 1.74, 'lamp__ffb49a', .160)): m.prism([(-w0, y0), (w0, y0), (w1, y1), (-w1, y1)], .10, h, col, .008, axis='z')
    m.save(floor=.12)

def fountain(n):      # a blue basin with a crown of golden points, the ball in falling water
    m = Model(n); navy = 'metal_painted__14208c'; lite = 'lamp__2c58e0'; stone = 'metal_painted__c2c4c8'; dark = 'metal_painted__7e8086'; k = 32
    m.lathe([(2.50, .15), (2.52, .30), (2.48, .36), (2.48, .92), (2.53, .98), (2.53, 1.02), (2.2, 1.02)], (0, 0, 0), navy, k); m.lathe([(2.54, .98), (2.58, 1.04), (2.56, 1.18), (2.48, 1.24), (2.30, 1.22), (2.24, 1.14), (2.24, .98)], (0, 0, 0), GOLD, k); skin(m, [[(2.235*math.cos(2*math.pi*i/k), 2.235*math.sin(2*math.pi*i/k), z) for i in range(k)] for z in (1.13, .95)], 'metal_painted__7a5ab0', True)
    for i in range(10):
        t = 2*math.pi*(i + .5)/10; T = Matrix.Rotation(t, 4, 'Z'); hull(m, [(2.30, -.36, 1.16), (2.30, .36, 1.16), (2.56, -.34, 1.16), (2.56, .34, 1.16), (2.66, 0, 1.16), (2.42, -.02, 2.30), (2.42, .02, 2.30)], GOLD, .025, M=T, segments=1); hull(m, [(2.66, -.10, .84), (2.66, .10, .84), (2.70, -.07, 1.2), (2.70, .07, 1.2), (2.46, -.012, 2.26), (2.46, .012, 2.26), (2.5, 0, .84), (2.40, 0, 2.2)], 'metal_painted__f2c040', .015, M=T, segments=1); m.box((2.44, -.34, .46), (2.515, .34, .74), lite, .03, M=T); m.box((2.44, -.18, .38), (2.51, .18, .46), lite, .015, M=T)
    m.lathe([(2.25, .985), (1.2, .99), (0, .995)], (0, 0, 0), 'water', k); m.lathe([(1.06, .7), (1.06, 1.10), (.98, 1.18), (.70, 1.22), (.58, 1.36), (.40, 1.42)], (0, 0, 0), dark, 24)
    # the ball: two shells, a dark belt, a button to the south
    B = V((0, 0, 2.40)); R = 1.04; m.lathe([(0, -R)] + [(R*math.cos(a), R*math.sin(a)) for a in [math.radians(q) for q in (-75, -60, -45, -30, -15, -5)]] + [(R*.95, -.06)], tuple(B), stone, 32); m.lathe([(R*.95, .06)] + [(R*math.cos(a), R*math.sin(a)) for a in [math.radians(q) for q in (5, 15, 30, 45, 60, 75)]] + [(0, R)], tuple(B), stone, 32); m.lathe([(R*.955, -.08), (R*.955, .08)], tuple(B), BLACK, 32)
    for y, M in ((-R, None), (-R, N)): disc(m, (0, y + .10, 2.40), .30, .11, BLACK, 24, M); disc(m, (0, y + .0, 2.40), .20, .07, stone, 20, M)
    # water: sheets that fall from the crown at the top, with gaps between them
    m.lathe([(.10, 3.4), (.10, 3.98), (.34, 4.04), (.34, 4.10), (.20, 4.14), (0, 4.16)], (0, 0, 0), dark, 16); prof = [(.30, 4.10), (.70, 4.12), (1.04, 4.0), (1.30, 3.70), (1.50, 3.20), (1.66, 2.55), (1.78, 1.85), (1.88, 1.0)]
    for i in range(12):
        t = 2*math.pi*i/12 + .13; w = [.10, .17, .19, .19, .17, .15, .14, .18]; rows = [[(r*math.cos(t + a), r*math.sin(t + a), z - abs(a)*.12) for a in (-q, -q*.5, 0, q*.5, q)] for (r, z), q in zip(prof, w)]; skin(m, rows, 'glass__6fdfe6'); skin(m, [[(x*.985, y*.985, z) for x, y, z in r[::-1]] for r in rows], 'glass__6fdfe6')
    foam = 'plaster__dff4f8'
    for i in range(36): t = 2*math.pi*i/36 + (i % 3)*.05; q = 1.88 + .12*((i*7) % 5)/5; m.ball((q*math.cos(t), q*math.sin(t), 1.0), .075 + .03*((i*3) % 4)/4, foam, (1, 1, .55), 1)
    m.save(floor=.25)

def vending(n):
    m = Model(n); blue = 'metal_painted__5f9fd0'; edge = 'metal_painted__86b8ea'; deep = 'metal_painted__47789f'; dark = BLACK; cans = ['metal_painted__f0a878', 'metal_painted__5fc79a', 'metal_painted__5a8fe6', 'metal_painted__f4f6f8', 'metal_painted__e8605a']
    for x in (-.62, .62): m.box((x - .07, .06, .15), (x + .07, .44, .26), dark, .015)
    plain(m, lambda: m.box((-.75, .03, .22), (.75, .50, 2.46), blue, .05)); m.box((-.75, .0, 2.32), (.75, .50, 2.52), edge, .05); m.box((-.75, -.01, .22), (-.66, .2, 2.4), edge, .03); m.box((.66, -.01, .22), (.75, .2, 2.4), edge, .03)
    for x0, x1, z0, z1, k in ((-.56, .56, 1.64, 2.26, 7), (-.56, .22, .92, 1.50, 5)):
        sweep_ = [((x0, z0), (x1, z0 + .06)), ((x0, z1 - .06), (x1, z1)), ((x0, z0), (x0 + .06, z1)), ((x1 - .06, z0), (x1, z1))]
        for a, b in sweep_: m.box((a[0], -.03, a[1]), (b[0], .06, b[1]), deep, .015)
        m.box((x0 + .05, .022, z0 + .05), (x1 - .05, .034, z1 - .05), 'lamp__a4dcf4', 0); m.box((x0 + .05, -.02, z0 + .13), (x1 - .05, .03, z0 + .16), edge, .006)
        for i in range(k): x = x0 + .13 + i*(x1 - x0 - .26)/(k - 1); m.lathe([(.040, 0), (.046, .015), (.046, .19), (.036, .22), (0, .22)], (x, -.005, z0 + .16), cans[i % 5], 10); m.box((x - .035, -.03, z0 + .075), (x + .035, .0, z0 + .11), 'lamp__fff4b8', .006)
    m.box((.32, -.02, 1.10), (.60, .05, 1.46), deep, .02); m.box((.36, -.035, 1.32), (.56, .0, 1.42), 'lamp__a8f0c0', .008); m.box((.42, -.04, 1.16), (.50, .0, 1.26), dark, .008); m.box((.42, -.03, .60), (.60, .05, .80), dark, .02); m.box((-.50, -.02, .46), (.24, .05, .74), deep, .025); m.box((-.44, -.035, .51), (.18, .02, .69), dark, .015); m.save(floor=.19)

def ship_plan(P, n=2): return soft(P, .35, n, True)
def shrink(P, c, k): return [(c[0] + (x - c[0])*(1 - k/max(.01, abs(c[2]))), c[1] + (y - c[1])*(1 - k/max(.01, abs(c[3])))) for x, y in P]
def foam_ring(m, P, z, grow=.45):
    """White water round a hull: a wavy ribbon."""
    P = soft(P, 1.0, 6, True); Q = []
    for a, b in zip(P, P[1:] + P[:1]): L = math.dist(a, b); k = max(1, round(L/.35)); Q += [(a[0] + (b[0] - a[0])*i/k, a[1] + (b[1] - a[1])*i/k) for i in range(k)]
    r = random.Random(1); cx, cy = sum(p[0] for p in Q)/len(Q), sum(p[1] for p in Q)/len(Q)
    for g, w, col in ((grow*.35, .16, 'water_foam__e8f8ff'), (grow, .08, 'water_foam__cfeefc')):
        rows = []; n = len(Q)
        for i, p in enumerate(Q): d = V((Q[(i+1) % n][0] - Q[i-1][0], Q[(i+1) % n][1] - Q[i-1][1], 0)).normalized(); o = V((d.y, -d.x, 0)); s = g + .09*math.sin(i*.9) + r.uniform(-.03, .03); t = w*(.75 + .5*abs(math.sin(i*.55))); rows.append([tuple(V((*p, z)) + o*(s + t)), tuple(V((*p, z)) + o*s)])
        skin(m, rows + rows[:1], col.replace('water_foam', 'plaster'))

def ferry(n):
    m = Model(n); green = 'metal_painted__5cb87c'; gd = 'metal_painted__3f9160'; white = 'metal_painted__eef3f3'; grey = 'metal_painted__b4bfc2'; tan = 'planks__dcc48c'; tan2 = 'planks__c4a262'; orange = 'metal_painted__ff9a10'; steel = 'metal_painted__7c8688'
    H = [(-1.95, -6.70), (1.95, -6.70), (2.42, -6.1), (2.42, 3.4), (1.55, 5.1), (.0, 6.5), (-1.55, 5.1), (-2.42, 3.4), (-2.42, -6.1)]; P = soft(H, [.25, .25, .25, 1.2, .6, .3, .6, 1.2, .25], 4, True); C = (0, 0, 2.42, 6.6)
    sweep(m, P, soft([(-.42, -1.25), (-.10, -.80), (0, -.45), (.02, -.40)], [0, .1, .05, 0], 2), green); sweep(m, P, soft([(-.02, -.42), (.07, -.42), (.07, -.26), (-.02, -.26)], .02, 1), gd); sweep(m, P, soft([(0, -.28), (.03, -.10), (.05, .02), (-.10, .04), (-.12, -.10)], .02, 1), white); plain(m, lambda: plate(m, P, -.06, tan)); sweep(m, shrink(P, C, .30), [(0, -.06), (0, -.035), (-.06, -.035)], tan2)
    for i in range(8):
        for s in (-1, 1): y = -5.4 + i*1.15; m.cyl((s*2.48, y, -.50), (s*2.48, y, -.12), .07, BLACK, 8, .02)
    # lower cabin
    K = [(-1.9, -4.8), (1.9, -4.8), (1.9, 2.6), (1.3, 3.9), (-1.3, 3.9), (-1.9, 2.6)]; PK = soft(K, .15, 3, True); sweep(m, PK, [(.0, -.1), (.0, 1.3)], green); sweep(m, PK, soft([(.05, -.1), (.05, .42), (.0, .47)], .02, 1), grey); sweep(m, PK, soft([(-.1, 1.18), (.12, 1.18), (.14, 1.26), (.14, 1.40), (.06, 1.44), (-.14, 1.44), (-.14, 1.32)], .02, 2), white); plain(m, lambda: plate(m, PK, 1.32, gd))
    def panes(p, q, z0, z1, n_, a=0, b=None):
        M, L = edge_of(p, q); b = L if b is None else b; w = (b - a)/n_
        for i in range(n_): window(m, a + (i + .5)*w, z0, w*.68, z1 - z0, 0, white, steel, M=M, bars=(1, 1), edge=.045, sill=False, deep=-.035, out=.055, frame=.03)
    panes(K[1], K[2], .56, 1.06, 6, .5, 6.9); panes(K[5], K[0], .56, 1.06, 6, .5, 6.9); panes(K[2], K[3], .56, 1.06, 2); panes(K[4], K[5], .56, 1.06, 2); panes(K[3], K[4], .56, 1.06, 4)
    m.box((-.78, -4.86, -.05), (.78, -4.76, 1.10), steel, .02)
    for s in (-1, 1): m.box((s*.03, -4.90, .0), (s*.70, -4.82, 1.04), grey, .02); m.box((s*.13, -4.92, .50), (s*.60, -4.88, .94), 'glass__9fc4d8', .01); m.box((s*1.30 - .42, -6.05, -.06), (s*1.30 + .42, -5.35, .20), white, .04); m.box((s*1.30 - .44, -6.07, .18), (s*1.30 + .44, -5.33, .38), orange, .04); m.box((s*1.30 - .38, -6.0, .36), (s*1.30 + .38, -5.4, .46), white, .03)
    # the open upper deck: planks, seats' white marks, a rail
    m.box((-1.05, -4.0, 1.30), (1.05, .8, 1.36), tan2, .02); m.box((-.92, -3.88, 1.34), (.92, .7, 1.385), tan, .015)
    for y in (-2.95, -1.55, -.15):
        for s in (-1, 1): m.box((s*.5 - .20, y - .50, 1.37), (s*.5 + .20, y + .50, 1.42), tan2, .015); m.box((s*.5 - .07, y - .40, 1.40), (s*.5 + .07, y + .40, 1.52), white, .03)
    for a, b in (((-1.86, -4.74), (1.86, -4.74)), ((1.86, -4.74), (1.86, .7)), ((-1.86, .7), (-1.86, -4.74))): m.rail((*a, 1.42), (*b, 1.42), .42, white, post=.05, gap=.9, bar=.02, top=.045, posts=1.3, low=.2)
    # bridge
    U = [(-1.62, .85), (1.62, .85), (1.62, 2.6), (1.12, 3.72), (-1.12, 3.72), (-1.62, 2.6)]; PU = soft(U, .12, 3, True); sweep(m, PU, [(0, 1.3), (0, 2.4)], green); sweep(m, PU, soft([(.05, 1.3), (.05, 1.64), (0, 1.68)], .02, 1), white); sweep(m, PU, soft([(-.1, 2.34), (.12, 2.34), (.14, 2.42), (.10, 2.54), (-.12, 2.56)], .02, 2), white); plain(m, lambda: plate(m, PU, 2.52, tan)); m.box((-1.0, 1.5, 2.50), (1.0, 2.9, 2.58), tan2, .02); m.box((-.88, 1.62, 2.55), (.88, 2.78, 2.60), tan, .015); m.box((-.25, 2.2, 2.56), (.25, 2.7, 2.74), grey, .04)
    for s in (-1, 1): m.box((s*.66 - .06, 1.75, 2.58), (s*.66 + .06, 2.6, 2.68), white, .02)
    panes(U[1], U[2], 1.76, 2.24, 2); panes(U[5], U[0], 1.76, 2.24, 2); panes(U[2], U[3], 1.74, 2.26, 2); panes(U[4], U[5], 1.74, 2.26, 2); panes(U[3], U[4], 1.74, 2.26, 4); m.box((-.72, .78, 1.38), (.72, .9, 2.22), steel, .02); m.box((-.60, .75, 1.44), (-.03, .80, 2.14), 'glass__9fc4d8', .01); m.box((.03, .75, 1.44), (.60, .80, 2.14), 'glass__9fc4d8', .01)
    for s in (-1, 1): m.lathe([(.28, 1.3), (.28, 1.62), (.21, 1.70), (.20, 3.10), (.225, 3.12), (.225, 3.18), (.20, 3.20)], (s*1.60, .52, 0), grey, 18); m.lathe([(.205, 3.18), (.205, 3.62)], (s*1.60, .52, 0), orange, 18); m.lathe([(.20, 3.60), (.225, 3.62), (.225, 3.70), (.20, 3.72), (.20, 4.2), (.235, 4.22), (.235, 4.40), (.19, 4.42), (.17, 4.38), (.17, 4.2), (0, 4.2)], (s*1.60, .52, 0), grey, 18)
    # bow: hatch, bollards, rail
    m.prism([(-.80, 4.15), (.80, 4.15), (.0, 5.7)], -.08, .22, steel, .05, axis='z'); m.prism([(-.95, 4.05), (.95, 4.05), (0, 5.95)], -.08, .04, tan2, .02, axis='z')
    for x, y in ((-1.2, 4.4), (1.2, 4.4), (-1.9, -6.2), (1.9, -6.2)): m.lathe([(.09, 0), (.09, .16), (.13, .18), (.13, .23), (0, .25)], (x, y, -.06), steel, 10)
    foam_ring(m, H, -.93); m.save(floor=-.94)

def frigate(n):
    m = Model(n); cx = .6; steel = 'metal_painted__55575d'; dark = 'metal_painted__36383e'; pale = 'metal_painted__c6c8cc'; white = 'plaster__f0f0f2'; cyan = 'metal_painted__1fbcf0'; teal = 'metal_painted__44809a'; deck = 'planks__d0a468'; mid = 'metal_painted__8b8d93'
    H = [(-1.5, -17.7), (0, -18.3), (1.5, -17.7), (2.75, -15.8), (3.2, -12.5), (3.2, -1.0), (2.6, 1.5), (0, 4.6), (-2.6, 1.5), (-3.2, -1.0), (-3.2, -12.5), (-2.75, -15.8)]; P = soft([(cx + x, y) for x, y in H], [.8, .8, .8, 1.5, 1.5, 2, 1.8, .25, 1.8, 2, 1.5, 1.5], 4, True)
    sweep(m, P, soft([(-1.0, -1.9), (-.25, -1.2), (-.02, -.5), (0, .55)], [0, .2, .3, 0], 3), steel); sweep(m, P, soft([(-.03, -.90), (.09, -.90), (.09, -.60), (-.02, -.60)], .03, 2), cyan); sweep(m, P, soft([(0, .50), (.10, .50), (.10, .66), (0, .66)], .02, 1), pale); sweep(m, P, [(0, .6), (0, 1.0)], dark); sweep(m, P, soft([(0, .94), (.12, .94), (.12, 1.12), (-.12, 1.12), (-.12, .85)], .02, 2), pale); plain(m, lambda: plate(m, P, .88, deck))
    # portholes and ribs on the hull's sides
    for s in (-1, 1):
        M = E if s > 0 else W; f = -(cx + 3.2) if s > 0 else (cx - 3.2)
        for i in range(8): y = -11.2 + i*1.05; q = y*s; ring(m, (q, f - .0, .05), .19, .27, .06, pale, 18, M); disc(m, (q, f - .0, .05), .20, .02, 'window', 16, M)
    for i in range(34):
        a, b = P[(i*len(P)//34) % len(P)], P[(i*len(P)//34 + 1) % len(P)]
        if a[1] < -12.3: M, L = edge_of(a, b); m.box((-.06, -.07, -.45), (.06, .03, .48), dark, .02, M=M)
    m.prism([(3.2, -.2), (4.4, -.3), (4.7, .4), (4.3, 1.0), (3.2, 1.1)], cx - .28, cx + .28, pale, .10, axis='x')
    # raised after deck with its bulwark, a round domed cabin
    A = [(cx + x, y) for x, y in [(-1.35, -17.4), (0, -17.95), (1.35, -17.4), (2.5, -15.6), (2.9, -12.6), (2.9, -11.4), (-2.9, -11.4), (-2.9, -12.6), (-2.5, -15.6)]]; PA = soft(A, [.7, .7, .7, 1.2, 1, .1, .1, 1, 1.2], 4, True); sweep(m, PA, [(.0, .8), (.06, 1.6)], mid); sweep(m, PA, soft([(.02, 1.50), (.18, 1.52), (.18, 1.70), (.05, 1.76), (.05, 2.30), (.14, 2.32), (.14, 2.44), (-.10, 2.44), (-.10, 1.72)], .025, 2), pale); plate(m, PA, 1.74, deck)
    for i in range(len(PA)):
        a, b = V((*PA[i], 0)), V((*PA[(i+1) % len(PA)], 0)); L = (b - a).length
        for j in range(max(1, round(L/.7))): p = a.lerp(b, (j + .5)/max(1, round(L/.7))); d = (b - a).normalized(); o = V((d.y, -d.x, 0)); M, _ = edge_of(tuple(a.xy), tuple(b.xy)); q = (p - a).length; m.box((q - .16, -.075, 1.90), (q + .16, -.03, 2.18), dark, .015, M=M)
    o = [(cx + 1.35*math.cos(math.pi*(i + .5)/4), -13.6 + 1.35*math.sin(math.pi*(i + .5)/4)) for i in range(8)]; sweep(m, soft(o, .06, 2, True), soft([(.35, 1.72), (.35, 1.92), (.12, 1.98), (0, 2.0), (0, 3.2)], .03, 1), pale); sweep(m, soft(o, .06, 2, True), soft([(-.05, 3.02), (.14, 3.02), (.16, 3.14), (.10, 3.24), (-.2, 3.26)], .02, 2), mid)
    for i in range(8): M, L = edge_of(o[i], o[(i+1) % 8]); m.box((L*.14, -.05, 2.12), (L*.86, .02, 2.94), steel, .03, M=M); m.box((L*.24, -.075, 2.32), (L*.76, 0, 2.74), 'window', .02, M=M); m.box((-.07, -.09, 1.95), (.07, .04, 3.05), teal, .03, M=M)
    dome(m, soft(o, .06, 2, True), (cx, -13.6), 3.24, .80, teal, 6, 1.0)
    for i in range(8): t = math.pi*(i + .5)/4; m.tube([(cx + 1.36*math.cos(math.pi/2*k/6)*math.cos(t), -13.6 + 1.36*math.cos(math.pi/2*k/6)*math.sin(t), 3.25 + .82*math.sin(math.pi/2*k/6)) for k in range(6)], .045, pale, 6)
    m.lathe([(.32, 0), (.32, .10), (.16, .16), (.10, .30), (0, .34)], (cx, -13.6, 4.0), pale, 14)
    # fore deck
    B = [(cx + x, y) for x, y in [(-2.75, -2.2), (2.75, -2.2), (2.75, -.9), (2.2, 1.3), (0, 4.0), (-2.2, 1.3), (-2.75, -.9)]]; PB = soft(B, [.1, .1, 1.2, 1.2, .3, 1.2, 1.2], 4, True); sweep(m, PB, soft([(.10, .85), (.10, 1.5), (.24, 1.54), (.24, 1.72), (.10, 1.78), (-.10, 1.78), (-.10, 1.5)], .025, 2), pale); sweep(m, PB, soft([(.10, 1.12), (.15, 1.12), (.15, 1.36), (.10, 1.36)], .01, 1), dark); plate(m, PB, 1.56, deck); m.box((cx - .7, -1.4, 1.5), (cx + .7, -.3, 1.72), steel, .05); m.box((cx - .5, -1.2, 1.68), (cx + .5, -.5, 1.80), mid, .04)
    for x in (-1.7, 1.7): m.lathe([(.12, 0), (.12, .2), (.17, .23), (.17, .30), (0, .33)], (cx + x, .8, 1.56), steel, 12)
    # stairs between the decks, hatches, crates, a round platform for the mast
    for y0, z1, k, s in ((-11.4, 1.74, 5, 1), (-2.2, 1.56, 4, -1)):
        for x in (-1.7, 1.7):
            for i in range(k): d = (k - i)*.20; ya, yb = sorted((y0, y0 + s*d)); m.box((cx + x - .55, ya, .84), (cx + x + .55, yb, .88 + (i + 1)*(z1 - .88)/(k + .0)), mid if i % 2 else pale, .015)
    for y in (-10.0, -4.4): m.box((cx - .75, y - .55, .86), (cx + .75, y + .55, 1.06), steel, .05); m.box((cx - .58, y - .38, 1.02), (cx + .58, y + .38, 1.14), pale, .04); m.box((cx - .40, y - .24, 1.10), (cx + .40, y + .24, 1.17), dark, .02)
    for s in (-1, 1):
        for y in (-9.8, -8.4, -5.0, -3.6): m.box((cx + s*2.45 - .28, y - .42, .86), (cx + s*2.45 + .28, y + .42, 1.24), steel, .05); m.box((cx + s*2.45 - .20, y - .32, 1.20), (cx + s*2.45 + .20, y + .32, 1.30), mid, .03)
    my = -6.75; m.lathe([(1.55, .86), (1.55, 1.0), (1.42, 1.08), (.95, 1.10), (.82, 1.2), (.82, 1.55), (.90, 1.60), (.90, 1.78), (.62, 1.86), (.55, 2.4), (.42, 2.55), (.36, 3.2)], (cx, my, 0), mid, 24); m.lathe([(1.34, 1.075), (1.30, 1.11), (1.06, 1.11), (1.02, 1.09)], (cx, my, 0), dark, 24)
    for i in range(8): t = math.pi*i/4; m.box((.80, -.12, 1.24), (.88, .12, 1.52), dark, .02, M=put(cx, my, 0, Matrix.Rotation(t, 4, 'Z')))
    m.lathe([(.34, 3.0), (.28, 4.0), (.33, 4.05), (.33, 4.25), (.27, 4.3), (.22, 9.0), (.26, 9.05), (.26, 9.2), (.21, 9.25), (.16, 15.0), (.36, 15.05), (.36, 15.3), (.26, 15.36), (.26, 15.55), (.12, 15.62), (0, 15.64)], (cx, my, 0), steel, 14); m.lathe([(.30, 4.4), (.31, 5.2)], (cx, my, 0), teal, 14)
    # the great sail: three bellying fields between four yards, two battens
    Y = [(3.62, -4.05, 5.15), (8.05, -5.0, 4.55), (12.15, -5.9, 3.75), (14.85, -6.42, 3.25)]
    def sail(rows, mat=white, thick=.03):
        skin(m, rows, mat); skin(m, [r[::-1] for r in rows], mat)
    for (z0, y0, w0), (z1, y1, w1) in zip(Y, Y[1:]):
        rows = []
        for j in range(7): v = j/6; rows.append([(cx + (w0 + (w1 - w0)*v)*(u/8*2 - 1)*(1 - .05*math.sin(math.pi*v)), y0 + (y1 - y0)*v + .55*math.sin(math.pi*v)*math.cos((u/8 - .5)*2.2) + .02, z0 + .12 + (z1 - z0 - .24)*v) for u in range(9)])
        plain(m, lambda: sail(rows))
        for u in (2, 6): m.tube([V(r[u]) + V((0, q, 0)) for r in rows for q in (0,)], .045, mid, 6)
        for u in (0, 8): m.tube([V(r[u]) for r in rows], .03, pale, 5)
    for z, y, w in Y: m.cyl((cx - w - .15, y, z), (cx + w + .15, y, z), .09, steel, 10, .02); m.cyl((cx, my, z), (cx, y, z), .07, steel, 8, .01); [m.cyl((cx + s*(w + .02), y, z), (cx + s*(w + .16), y, z), .125, pale, 10, .02) for s in (-1, 1)]
    # bowsprit with two jibs, the small sail astern
    tip = V((cx, 8.95, 1.72)); m.cyl((cx, 3.0, .55), tip, .16, steel, 10, .03, r2=.07); top = V((cx, my, 15.0))
    def jib(a, b, c_, belly):
        a, b, c_ = V(a), V(b), V(c_); rows = []
        for j in range(6): v = j/6; p, q = a.lerp(c_, v), b.lerp(c_, v); rows.append([tuple(p.lerp(q, u/5) + V((belly*math.sin(math.pi*u/5)*math.sin(math.pi*min(1, v + .15)), 0, 0))) for u in range(6)])
        rows.append([tuple(c_)]*6); bm_rows = rows[:-1] + [[tuple(V(rows[-2][u]).lerp(c_, .97)) for u in range(6)]]; plain(m, lambda: sail(bm_rows)); m.tube([a, c_], .03, pale, 5); m.tube([b, c_], .03, pale, 5)
    jib((cx, .2, 3.6), (cx, 8.6, 1.95), (cx, 2.7, 6.9), .45); jib((cx, 1.6, 2.9), (cx, 5.9, 1.05), (cx, 1.2, 5.2), .35)
    m.cyl((cx, -16.7, 1.7), (cx, -18.6, 8.2), .10, steel, 10, .02, r2=.06); m.cyl((cx, -16.9, 3.2), (cx, -20.2, 3.55), .06, steel, 8, .01); jib((cx, -17.2, 3.35), (cx, -20.1, 3.65), (cx, -18.55, 8.1), .30)
    for a, b in ((top, tip), (top, V((cx, 2.6, 6.9))), (top, V((cx, -18.55, 8.2))), (top, V((cx, -16.4, 2.4))), (V((cx, my, 12.1)), V((cx, 1.2, 5.2))), (V((cx, my, 9.1)), V((cx + 3.1, -8.4, 1.1))), (V((cx, my, 9.1)), V((cx - 3.1, -8.4, 1.1)))): m.cyl(a, b, .028, pale, 5, 0)
    # gangway
    T = put(cx - 3.15, -6.8, .92, Matrix.Rotation(math.radians(-14), 4, 'Y')); m.box((-2.72, -.48, -.10), (.1, .48, .0), mid, .03, M=T)
    for i in range(11): m.box((-2.62 + i*.245, -.44, -.01), (-2.52 + i*.245, .44, .04), dark, .01, M=T)
    for s in (-1, 1): m.rail((-2.6, s*.45, 0), (.0, s*.45, 0), .5, pale, post=.05, gap=.9, bar=.02, top=.045, posts=.9, low=.22, M=T)
    foam_ring(m, [(cx + x, y) for x, y in H], -1.19, .7); m.save(floor=-1.2)

A = aspertia
MAKERS = dict(o55_330=stadium, o55_427=tunnel, o55_404=fountain, o55_318=ferry, o55_423=frigate, o55_155=vending, o55_153=A.stone_sign, o55_156=A.bin_)
if __name__ == '__main__': main(MAKERS)
