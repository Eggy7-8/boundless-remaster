"""Rules for the homes of Opelucid City (in33*): map869 and its copy map1045 (ground floor), map910 (upper floor). Dark steel rooms; a duct with a blue line of light runs round them."""
from land_rooms import once
from room_parts import *
S_ = lambda c: 'metal_painted__' + c
f_ = lambda c: 'flat__' + c
WALL, SEAM, SKIRT, DUCT, DUCT2, DUCT3, CAP = S_('4a4e5e'), f_('343846'), S_('383c4a'), S_('646a7c'), S_('3c404e'), S_('2e313e'), S_('2a2d3a')
LINE = 'lamp__28b0f4'; GLOW = [f_(c) for c in ('2684c4', '2a70a6', '30608a', '385472', '424f64')]      # from the light outwards, in steps
TILE = [f_('666b7c'), f_('6e7384')]; FRAME, INNER, BED = f_('5a5f70'), f_('626778'), f_('3a3e4c')

def blot(m, P, z, mat):
    P = P if area(P) > 0 else P[::-1]; bm = bmesh.new(); bm.faces.new([bm.verts.new((*p, z)) for p in P]); m.add(bm, mat, smooth=False)
def floor(m, regions, z):
    """Steel plates of 1 m; every second one has a square frame pressed into it."""
    for P in regions: slab(m, P, z - .08, z - .03, BED, 0)
    pave(m, regions, z, squares(1, TILE), .014, .018, .03)
    for P in regions:
        x0, y0, x1, y1 = min(p[0] for p in P), min(p[1] for p in P), max(p[0] for p in P), max(p[1] for p in P)
        for i in range(math.floor(x0), math.ceil(x1)):
            for j in range(math.floor(y0), math.ceil(y1)):
                if (i + j) % 2 == 0:
                    for d, c, h in ((.19, FRAME, .002), (.28, INNER, .004)):
                        a, b, e, g = max(i + d, x0), max(j + d, y0), min(i + 1 - d, x1), min(j + 1 - d, y1)
                        if e - a > .1 and g - b > .1: blot(m, rect(a, b, e, g), z + h, c)
def ramp(m, P, height):
    """Rubber matting in a chequer, down or up a slope. P: convex, counter-clockwise; height(x, y)."""
    x0, y0, x1, y1 = min(p[0] for p in P), min(p[1] for p in P), max(p[0] for p in P), max(p[1] for p in P); w = .25
    for c, k in ((f_('465450'), 0), (f_('3a4446'), 1)):
        bm = bmesh.new()
        for i in range(math.floor(x0/w), math.ceil(x1/w)):
            for j in range(math.floor(y0/w), math.ceil(y1/w)):
                q = clip(rect(i*w, j*w, (i + 1)*w, (j + 1)*w), P) if (i + j) % 2 == k else []
                if len(q) > 2 and area(q) > 1e-5: bm.faces.new([bm.verts.new((x, y, height(x, y))) for x, y in q])
        m.add(bm, c, smooth=False)
def walls(m, path, low, z, bases):
    """low: where the walls begin, z: the floor the heights count from; bases: (piece of the path, its floor)."""
    strip = lambda p, z0, z1, out, c: sweep(m, p, [(-out, z0), (.02, z0), (.02, z1), (-out, z1)], c)
    sweep(m, path, [(0, low), (.30, low), (.30, z + 6), (0, z + 6)], WALL); strip(path, z + 1.10, z + 1.18, .012, SEAM); strip(path, z + 5.2, z + 5.28, .012, SEAM); coping(m, path, z + 6, CAP, -.06, .36, .2, .03)
    for p, h in bases: strip(p, h - .05, h + .30, .06, SKIRT); strip(p, h + .29, h + .36, .085, DUCT)
    for a, b in zip(path, path[1:]):      # plates: a joint every two metres
        M, L = along(a, b); n = max(1, round(L/2))
        for i in range(1, n):
            x = L*i/n; m.box((x - .025, -.012, z + .36), (x + .025, .01, z + 3.2), SEAM, 0, M=M); m.box((x - .025, -.012, z + 4.0), (x + .025, .01, z + 5.8), SEAM, 0, M=M)
    for i, c in enumerate(GLOW): strip(path, z + 3.25 - (i + 1)*.14, z + 3.25 - i*.14, .016, c); strip(path, z + 4.0 + i*.09, z + 4.0 + (i + 1)*.09, .016, c)
    sweep(m, path, [(.02, z + 3.25), (.02, z + 4.0), (-.26, z + 4.0), (-.38, z + 3.88), (-.38, z + 3.62), (-.30, z + 3.56), (-.30, z + 3.44), (-.36, z + 3.38), (-.36, z + 3.25)], [DUCT3, DUCT2, DUCT, DUCT, DUCT2, LINE, DUCT2, DUCT2, DUCT3]); strip(path, z + 4.0, z + 4.05, .10, LINE)
def sill(m, path, z): sweep(m, path, [(-.3, z - .6), (0, z - .6), (0, z + .012), (-.3, z + .012)], CAP)
def pawn(m, x, y, z):
    """The guard of light: a dark foot with eight glowing windows and a ball of light; its shine on the floor in steps."""
    for i, (r, c) in enumerate(((.68, '4c6080'), (.58, '3a6898'), (.48, '2a7cc0'))): disc(m, x, y, r, z + .006 + i*.004, f_(c), n=16, thick=.004)
    o = On(m, place(x, y, z, 22.5)); d, d2 = S_('2c3244'), S_('424a60'); o.lathe([(.40, 0), (.40, .07), (.34, .12)], (0, 0, 0), d2, 8, smooth=False); o.lathe([(.335, .10), (.38, .34), (.20, .66)], (0, 0, 0), LINE, 8, smooth=False); o.lathe([(.25, .64), (.27, .70), (.19, .78), (.14, .92), (.20, .95), (0, .97)], (0, 0, 0), d2, 8, smooth=False)
    for i in range(8):
        t = math.radians(45*i); p = [(q*math.cos(t), q*math.sin(t), h) for q, h in ((.34, .09), (.385, .34), (.205, .67))]; o.tube(p, .032, d, 4, smooth=False); s = math.radians(45*i + 45); o.tube([(.385*math.cos(t), .385*math.sin(t), .34), (.385*math.cos(s), .385*math.sin(s), .34)], .026, d, 4, smooth=False)
    m.ball((x, y, z + 1.20), .29, LINE, n=2, smooth=False); m.lathe([(.30, 0), (.345, .03), (.30, .06)], (x, y, z + 1.17), d, 16)

def ground(land):
    m = land.m; W = [(-11, 2), (-11, 12.5), (-4, 12.5), (-4, 8.5), (-1, 8.5), (-1, 2)]
    walls(m, W, -.1, 0, (([(-11, 2), (-11, 12.5), (-9, 12.5)], 0), ([(-8, 12.5), (-4, 12.5), (-4, 10)], .5), ([(-4, 9), (-4, 8.5), (-1, 8.5), (-1, 2)], 0)))
    floor(m, [rect(-11, 2, -1, 8), rect(-4, 8, -1, 8.5), rect(-11, 8, -4, 9), rect(-11, 9, -9, 12.5), rect(-8, 1, -5, 2)], 0); floor(m, [rect(-8, 10, -4, 12.5)], .5)
    for a in (rect(-9.05, 8.95, -4, 9.01), rect(-9.05, 9, -8.99, 12.5)): slab(m, a, -.2, -.004, BED, 0)      # nothing shows through the joint at the ramp's foot
    for a in (rect(-8.01, 9.99, -4, 10.05), rect(-8.01, 10, -7.95, 12.5)): slab(m, a, .3, .494, BED, 0)
    ramp(m, [(-9, 9), (-4, 9), (-4, 10), (-8, 10)], lambda x, y: .5*(y - 9)); ramp(m, [(-9, 9), (-8, 10), (-8, 12.5), (-9, 12.5)], lambda x, y: .5*(x + 9))
    stairs_up(On(m, place(-5, 11.5, .5, 180, (1, .88, 1.68))), '565c6e', '8a90a2', '444958')
    for x in (-9.5, -3.5): [pawn(m, x, y, 0) for y in (3.5, 6.5)]
    c = lambda q: 'carpet__' + q; slab(m, rect(-7.94, 1.06, -5.06, 2.38), .0, .05, c('43265f'), .015); slab(m, rect(-7.84, 1.16, -5.16, 2.28), .03, .062, c('6a3c98'), .01)
    for x in (-7.4, -6.5, -5.6):
        for r, q, h in ((.40, '7c4cae', .066), (.25, '9a68cc', .070)): blot(m, [(x - r, 1.72), (x, 1.72 - r*1.1), (x + r, 1.72), (x, 1.72 + r*1.1)], h, c(q))
    for p in ([(-11.3, 2), (-8, 2)], [(-8, 2), (-8, 1)], [(-8, 1), (-5, 1)], [(-5, 1), (-5, 2)], [(-5, 2), (-.7, 2)]): sill(m, p, 0)

def console(m, W, D, H):
    """The cupboard of instruments: in every column a screen, a drawer with a light, a flap."""
    b, c, d = S_('5a6072'), S_('727889'), S_('343846'); m.box((-W/2, -D/2 + .04, 0), (W/2, D/2, H - .04), b, .025); m.box((-W/2 - .03, -D/2, H - .08), (W/2 + .03, D/2, H), c, .025); n = 4; w = (W - .12)/n; y = -D/2
    for i in range(n):
        a, e = -W/2 + .06 + i*w + .03, -W/2 + .06 + (i + 1)*w - .03; m.box((a, y + .01, .98), (e, y + .06, 1.88), d, .012); m.box((a + .05, y, 1.05), (e - .05, y + .04, 1.81), 'lamp__1c86c8', .004); m.box((a + .09, y - .006, 1.35 + .1*(i % 2)), (e - .09, y + .03, 1.70), 'lamp__58d0f8', .003)
        m.box((a, y + .01, .64), (e, y + .06, .92), c, .012); m.box(((a + e)/2 - .08, y, .76), ((a + e)/2 + .08, y + .04, .82), f_('e6f0f8'), .006); m.box((a, y + .01, .10), (e, y + .06, .58), c, .012); m.box(((a + e)/2 - .07, y, .26), ((a + e)/2 + .07, y + .04, .40), d, .006)
def upper(land):
    m = land.m; z = -.12; lo = -.75; W = [(-11.12, 2), (-11.12, 8.5), (-8, 8.5), (-8, 12.5), (-.88, 12.5), (-.88, 2)]
    walls(m, W, -.9, z, (([(-11.12, 2), (-11.12, 8.5), (-8, 8.5), (-8, 9)], z), ([(-8, 10), (-8, 12.5), (-4, 12.5)], lo), ([(-3, 12.5), (-.88, 12.5), (-.88, 2)], z)))
    floor(m, [rect(-11.12, 2, -.88, 8), rect(-11.12, 8, -8, 8.5), rect(-8, 8, -.88, 9), rect(-3, 9, -.88, 12.5)], z); floor(m, [rect(-8, 10, -4, 10.4), rect(-6.02, 10.4, -4, 12.5)], lo)
    for a in (rect(-8, 8.95, -3, 9.005), rect(-3.005, 9, -2.95, 12.5)): slab(m, a, z - .2, z - .006, BED, 0)
    for a in (rect(-8, 9.99, -4, 10.05), rect(-4.05, 10, -3.99, 12.5), rect(-8, 10.35, -7.72, 12.5), rect(-8, 12.40, -5.9, 12.5), rect(-8, 10.35, -6, 10.5)): slab(m, a, lo - .2, lo - .006, BED, 0)      # and round the well
    h = lambda d: z + (lo - z)*d; ramp(m, [(-8, 9), (-3, 9), (-4, 10), (-8, 10)], lambda x, y: h(y - 9)); ramp(m, [(-3, 9), (-3, 12.5), (-4, 12.5), (-4, 10)], lambda x, y: h(-3 - x))
    o = On(m, place(-7, 11.44, lo, 180)); stairs_down(o, '6a7086', 'a4aabc'); sweep(o, [(-.84, .905), (.595, .905), (.595, -.905), (-.84, -.905)], [(-.035, .15), (.035, .15), (.035, .172), (-.035, .172)], LINE)      # the way out lies in the shade: a line of light on its railing
    for i in (0, 2, 4): x = -1.0 + i*.24; o.box((x + .20, -.70, -.13 - i*.19), (x + .24, .70, -.116 - i*.19), LINE, 0)
    sink(On(m, place(0, 0, z, 0, (1, 1, 1.2))), '4a6090', 'b8bcc8', (-10.5, 7.0), (-8.78, 7.95), [(-10.94, 6.5), (-10.05, 6.5), (-10.05, 7.45), (-8.25, 7.45), (-8.25, 8.44), (-10.94, 8.44)])
    for y, c in ((8.05, 'd04870'), (7.85, '3a9a50')): m.box((-9.38, y - .04, .95), (-9.30, y + .04, .985), 'lamp__' + c, .006)
    # the low table of light
    for x in (-7.6, -5.4): [m.box((x - .14, y - .14, z), (x + .14, y + .14, .46), f_('40327c'), .02) for y in (4.4, 5.6)]
    m.box((-7.96, 4.04, .40), (-5.04, 5.96, .58), 'lamp__5038c8', .02); m.box((-8, 4, .55), (-5, 6, .69), f_('2c303e'), .03); m.box((-7.86, 4.14, .68), (-5.14, 5.86, .696), f_('3c4152'), .004)
    for a in (-7.0, -6.55): m.prism([(a, 5.84), (a + .25 if a > -6.9 else a + .40, 5.84), (a + 1.35 if a > -6.9 else a + 1.5, 4.16), (a + 1.1, 4.16)], .694, .699, f_('4a5064'), 0, axis='z')
    for x in (-7.5, -5.5):
        for y in (4.45, 5.55): [disc(m, x, y, r, .700 + i*.005, c, n=12, thick=.004) for i, (r, c) in enumerate(((.24, f_('2c5080')), (.18, f_('2878bc')), (.11, LINE)))]
    for x, y in ((-6.5, 3.4), (-6.5, 6.6), (-2.5, 6.5)): stool_cushion(On(m, place(x, y, z, 0, (1, 1, 1.7))), 'b6bac8')
    desk(On(m, place(-1.38, 5.56, z, -90)), 2.63, .75, .81, 'c4c8d4', '7a8092', '9298aa'); computer(On(m, place(-1.38, 6.3, .69, -90)), '24a8a8', 'c0c4d0')
    bookcase(On(m, place(-1.32, 7.5, z, -90)), .78, .72, 2.0, '7c8294', 2, 4, ('e09838', '6058a8', 'c8c458', '80a838', '4a90b8')); console(On(m, place(-1.26, 9.0, z, -90)), 1.76, .66, 2.12)
    bed(On(m, place(-1.94, 3.5, z, -90)), 1.36, 1.84, '7c8294', '5c3a80', 'd4d8e6', .92, .62)
    sill(m, [(-11.42, 2), (-.58, 2)], z)
RULES = [(r'in33\w+', once(lambda land: (upper if land.name == 'map910' else ground)(land)))]
