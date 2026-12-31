"""Rules for rooms (map pieces of places with outside=false): walls get thickness and a coping, floors real tiles and boards, stairs steps, windows frames.
Three kinds of rule: whole rooms that are one of a kind (center), kinds of things by their name (kabe = wall, yuka = floor, mat = carpet ...), and furniture (rooms_*.py's parts)."""
import re
from mathutils.geometry import tessellate_polygon
from terrain import groups, key
from land_relief import relief, reliefs, fields, unlab
from room_parts import *

def once(build):
    """A room built as one from what its materials show: the first of its materials builds it, the others have nothing left to do."""
    def rule(land, slot, F):
        if build not in land.__dict__.setdefault('built', set()): land.built.add(build); build(land)
    return rule

# ---- the Pokemon Center (map827)
def center(land):
    m = land.m; f = lambda c: 'flat__' + c; red, red2, navy, navy2 = f('c9432e'), f('d9543a'), f('3a4560'), f('4d5c7c'); white, lilac, grey, dark, yellow = f('ededf2'), f('dedfea'), f('9a9ba8'), f('4a4c58'), f('eccb62'); blue, blue2 = f('2b86bc'), f('3d9acb')
    wood = [f('e39c58'), f('e8a662'), f('dc9450'), f('e6a05c')]; run, edge, brown = f('e89a58'), f('f2bd72'), f('b87850'); tile = [f('dcdce0'), f('ccd0c8'), f('c0b8b0')]; lo = -.12
    # floors: parquet, two lounges with a border, the runner from the door to the counter, the round floor behind it
    circle = arc(-8.5, 7.7, 2.62, 0, 360, 48)[:-1]
    pave(m, [rect(-15.25, 2.9, -1.75, 5.02), rect(-12, .8, -5, 2.9), rect(-12.75, 5.02, -4.25, 8.05), rect(-11.05, 8.05, -5.95, 9.95)], lo - .03, herring(.25, 4, wood)); m.box((-15.3, -3, -.34), (-1.7, 16, -.18), f('8a5c3c'), 0)
    for s in (1, -1):
        X = lambda P: [(-8.5 + s*(x + 8.5), y) for x, y in P]; round3 = lambda x, y, r: X(rounded([(-15.25, -3), (x, -3), (x, y), (-15.25, y)], [0, 0, r, 0], 10))
        slab(m, round3(-9.95, 3, 1.75), -.2, lo + .000, brown, .012); slab(m, round3(-10.52, 2.5, 1.25), -.2, lo + .012, edge, .01); slab(m, round3(-10.62, 2.4, 1.18), -.2, lo + .018, run, .008); pave(m, [round3(-11.5, 1.94, .6)], lo + .036, squares(.71, tile, 45, pick=lambda i, j: (0 if j % 2 else 2) if i % 2 else (1 if j % 2 else 0)), .012)
        sweep(m, round3(-11.44, 2.0, .66)[1:-1], [(-.05, lo), (.05, lo), (.05, lo + .045), (-.05, lo + .045)], f('caa27a'), False, .01)
    mat = [(-10, 4.35), (-10, -3.35)] + arc(-8.5, -3.05, 1.5, 200, 340, 12) + [(-7, -3.35), (-7, 4.35)]; slab(m, mat, -.2, lo + .02, edge, .012); slab(m, grow(mat, -.13), -.2, lo + .032, run, .008); slab(m, grow(mat, -.27), -.2, lo + .036, edge, .004); slab(m, grow(mat, -.31), -.2, lo + .040, run, .004)
    disc(m, -8.5, 1.5, 1.24, lo + .046, run); ball_sign(m, -8.5, 1.5, 1.2, lo + .052, f('f7d089'), f('cf8250'), f('f0ad68'))
    slab(m, circle, -.2, lo - .005, edge, .01); slab(m, grow(circle, -.22), -.2, lo + .005, run, .008)
    # outer walls: panel, windows, red band, windows, red coping; ends closed by posts, a red sill along the open side
    W = [(-15.25, -3), (-15.25, 15), (-14, 16.25), (-3, 16.25), (-1.75, 15), (-1.75, -3)]
    sweep(m, W, [(.11, -.5), (.36, -.5), (.36, 5.6), (.11, 5.6)], navy); sweep(m, W, [(-.05, -.3), (.2, -.3), (.2, .02), (-.03, .02)], dark, soft=.02); sweep(m, W, [(0, 0), (.2, 0), (.2, .74), (0, .74)], lilac); sweep(m, W, [(-.03, .30), (.1, .30), (.1, .38), (-.03, .38)], white, soft=.015); sweep(m, W, [(-.07, .70), (.2, .70), (.2, .80), (-.07, .80)], navy2, soft=.025)
    sweep(m, W, [(-.02, 2.75), (.2, 2.75), (.2, 3.89), (-.02, 3.89)], red, soft=.02); sweep(m, W, [(-.07, 2.70), (.2, 2.70), (.2, 2.86), (-.07, 2.86)], red2, soft=.04); sweep(m, W, [(-.07, 3.78), (.2, 3.78), (.2, 3.92), (-.07, 3.92)], red2, soft=.04)
    for a, b in zip(W, W[1:]):
        n = max(1, round(math.dist(a, b)/1.57)); panes(m, a, b, .80, 2.70, n, navy, bars=(1.16,)); panes(m, a, b, 3.92, 5.28, n, navy)
    coping(m, W, 5.52, red, -.10, .46, .50, .10); sweep(m, W, [(-.13, 5.24), (.1, 5.24), (.1, 5.36), (-.13, 5.36)], red2, soft=.04)
    for x in (-15.43, -1.57): m.box((x - .30, -3.34, -.75), (x + .30, -2.98, 5.86), red, .09, segments=3); m.box((x - .35, -3.39, -.75), (x + .35, -2.95, -.05), red2, .06, segments=3); m.box((x - .34, -3.38, 5.10), (x + .34, -2.95, 5.36), red2, .06)
    for a, b in ((-15.2, -10.14), (-6.86, -1.8)): m.box((a, -3.30, -.75), (b, -2.99, -.045), red, .055, segments=3); m.box((a, -3.34, -.75), (b, -3.02, -.48), f('b23f2e'), .04)
    slab(m, [(-10.12, -3.0)] + [(x, y - .02) for x, y in arc(-8.5, -3.05, 1.62, 185, 355, 14)] + [(-6.88, -3.0)], -.75, lo + .002, red, .04)
    # the wall behind the counter, with the round bay
    bay = [(-12.5, 8), (-11, 8), (-11, 9), (-10.25, 9)] + arc(-8.5, 8.13, 1.95, 153.5, 26.5, 14) + [(-6.75, 9), (-6, 9), (-6, 8), (-4.5, 8)]
    sweep(m, bay, [(0, -.3), (.1, -.3), (.1, 2.72), (0, 2.72)], lilac); sweep(m, bay, [(-.05, -.3), (.05, -.3), (.05, .04), (-.05, .04)], dark, soft=.02); sweep(m, bay, [(-.045, .10), (.05, .10), (.05, .50), (-.045, .50)], white, soft=.03); sweep(m, bay, [(-.025, .55), (.05, .55), (.05, .61), (-.025, .61)], grey, soft=.012); sweep(m, bay, [(-.03, 1.72), (.05, 1.72), (.05, 1.92), (-.03, 1.92)], yellow, soft=.015); sweep(m, bay, [(-.03, 2.30), (.05, 2.30), (.05, 2.48), (-.03, 2.48)], white, soft=.02); sweep(m, bay, [(-.05, 2.62), (.1, 2.62), (.1, 2.70), (-.05, 2.70)], grey, soft=.02)
    # upper floor: parquet, tiles, the three ways to the lifts with their arrows
    slab(m, [(-15.25, 8), (-11, 8), (-11, 9), (-10.4, 9), (-9.4, 10.2), (-7.6, 10.2), (-6.6, 9), (-6, 9), (-6, 8), (-1.75, 8), (-1.75, 16.2), (-15.25, 16.2)], 2.60, 2.735, f('8a5c3c'), 0); up = 2.75
    pave(m, [rect(-15.25, 8.0, -11, 11.4), rect(-6, 8.0, -1.75, 11.4), rect(-11, 9.0, -6, 11.4)], up, herring(.25, 4, wood)); pave(m, [rect(-14.2, 11.4, -2.9, 16.25)], up + .004, squares(.71, tile, 45, pick=lambda i, j: (0 if j % 2 else 2) if i % 2 else (1 if j % 2 else 0)))
    for x in (-11.5, -8.5, -5.5):
        ball_sign(m, x, 10.62, .46, up + .006, f('f7d089'), f('cf8250'), f('f0ad68')); m.box((x - .75, 11.02, up - .05), (x + .75, 14.6, up + .03), f('9ea0ac'), .012); 
        for s in (-1, 1): m.box((x + s*.70 - .05, 11.0, up), (x + s*.70 + .05, 14.6, up + .055), f('d8d8e2'), .012)
        for i in range(4): y = 11.35 + i*.62; m.prism([(x - .5, y - .1), (x, y + .22), (x + .5, y - .1), (x + .5, y + .13), (x, y + .45), (x - .5, y + .13)], up + .02, up + .042, f('e6dfe2'), .006, axis='z')
    P = lambda path, w, e=0: (sweep(m, path, [(-w, 2.72), (w, 2.72), (w, 2.92), (-w, 2.92)], dark, soft=.015), sweep(m, path, [(-w + .02, 2.9), (w - .02, 2.9), (w - .02, 3.60), (-w + .02, 3.60)], lilac, soft=.03), sweep(m, path, [(-w - .008, 3.12), (w + .008, 3.12), (w + .008, 3.24), (-w - .008, 3.24)], white, soft=.02), sweep(m, path, [(-w - .05, 3.54), (w + .05, 3.54), (w + .05, 3.90), (-w - .05, 3.90)], red2, soft=.11, segments=4, ends=.10))
    for s in (1, -1):
        X = lambda x: -8.5 + s*(x + 8.5); P([(X(-12.36), 11.30), (X(-15.0), 11.30)], .23); P([(X(-10.60), 11.30), (X(-9.40), 11.30)], .23); m.box((X(-15.12), 11.1, 2.72), (X(-14.16), 15.9, 3.62), lilac, .03); cushion(m, (X(-15.2), 11.02, 3.56), (X(-14.1), 16.1, 3.90), red2, .11); m.box((X(-14.2), 11.5, 2.75), (X(-14.12), 16.1, 2.92), dark, .012)
    # stairs with their closed railings, and the parapet of the upper floor: glass on a navy foot, navy handrail
    for a, b in ((-14.94, -12.75), (-4.25, -2.0)): stairs(m, a, b, 5, 8, -.25, 2.75, 8, f('c9d4de'), f('6c7c88'), f('55646e')); m.prism([(5.05, -.25), (8, -.25), (8, 2.6)], a, b, f('6c7c88'), 0, axis='x')
    for x in (-15.065, -12.625, -4.375, -1.875):
        m.prism([(5.0, -.3), (8.2, -.3), (8.2, 3.3), (7.96, 3.3), (5.0, .34)], x - .075, x + .075, f('c4d0dc'), .02, axis='x')
        m.prism([(4.86, .28), (7.98, 3.29), (8.26, 3.29), (8.26, 3.50), (7.90, 3.50), (4.86, .50)], x - .14, x + .14, navy2, .035, axis='x'); m.box((x - .15, 4.74, -.3), (x + .15, 5.03, .52), navy, .04)
        m.prism([(5.0, -.3), (5.0, -.02), (8.2, 3.06), (8.2, 2.8), (5.3, -.12), (5.3, -.3)], x - .10, x + .10, navy, .015, axis='x')
    R = [(-12.62, 8.08), (-11.12, 8.08), (-11.12, 9.06), (-5.88, 9.06), (-5.88, 8.08), (-4.38, 8.08)]; sweep(m, R, [(-.11, 2.70), (.11, 2.70), (.11, 2.92), (-.11, 2.92)], navy, soft=.02); sweep(m, R, [(-.035, 2.9), (.035, 2.9), (.035, 3.3), (-.035, 3.3)], f('bcd4e2')); sweep(m, R, [(-.14, 3.29), (.14, 3.29), (.14, 3.50), (-.14, 3.50)], navy2, soft=.045)
    for x, y in R + [(-9.4, 9.06), (-7.6, 9.06)]: m.box((x - .07, y - .07, 2.8), (x + .07, y + .07, 3.4), navy, .015)
    # the healing counter
    c = arc(-8.5, 7.72, 3, 0, -180, 40); g = lambda *p: [(r - 3, z) for r, z in p]
    sweep(m, c, g((2.72, -.3), (3.95, -.3), (3.92, -.06), (2.72, -.06)), dark, soft=.02); sweep(m, c, g((2.75, -.1), (3.87, -.1), (3.72, .20), (2.75, .20)), white, soft=.03); sweep(m, c, g((2.75, .17), (3.66, .17), (3.66, .42), (2.75, .42)), f('6a6c78'), soft=.01); sweep(m, c, g((3.5, .25), (3.685, .25), (3.685, .32), (3.5, .32)), yellow, soft=.01); sweep(m, c, g((2.58, .36), (3.78, .36), (3.78, .58), (2.58, .58)), red, soft=.07, segments=4); sweep(m, c, g((2.74, .56), (3.60, .56), (3.60, .592), (2.74, .592)), red2, soft=.012)
    for a in (-38, -122):      # a bell and a stand with leaflets on it
        x, y = -8.5 + 3.2*math.cos(math.radians(a)), 7.72 + 3.2*math.sin(math.radians(a)); M = Matrix.Translation((x, y, .59)) @ Matrix.Rotation(math.radians(a + 90), 4, 'Z')
        if a == -38: m.lathe([(.10, 0), (.10, .025), (.085, .03), (.08, .07), (.05, .10), (.0, .115)], (0, 0, 0), f('e0c060'), 16, M=M); m.ball((0, 0, .125), .018, f('8a6a30'), n=2, M=M)
        else:
            for i in range(3): m.box((-.16 + i*.11, -.02 + i*.004, .02), (-.07 + i*.11, .02, .20), f(('e8e4d8', '9cc4dc', 'e8b8a0')[i]), .006, M=M)
            m.box((-.19, -.06, 0), (.19, .05, .05), grey, .012, M=M)
    # the shop's corner: queue mat, counter, till, stand, the blue ring above with the ball
    m.box((-6.94, -2.97, -.2), (-5.95, .39, -.045), brown, .015); m.box((-6.86, -2.89, -.1), (-6.03, .31, -.036), f('c98a5c'), .004)
    for y in (-2.72, -.32): m.box((-6.78, y, -.1), (-6.10, y + .56, -.026), edge, .006); m.box((-6.68, y + .08, -.1), (-6.20, y + .48, -.018), blue, .006)
    for y in (-1.95, -1.55, -1.15, -.75): m.box((-6.78, y, -.1), (-6.10, y + .22, -.026), edge, .006)
    L = [(-5.41, -2.92), (-5.41, -.44)] + arc(-3.85, -.44, 1.56, 180, 90, 14) + [(-1.86, 1.12)]
    sweep(m, L, [(-.55, -.2), (.55, -.2), (.55, .06), (-.55, .06)], grey, soft=.02, ends=.03); sweep(m, L, [(-.38, 0), (.38, 0), (.30, .33), (-.30, .33)], white, soft=.02); sweep(m, L, [(-.50, .27), (.50, .27), (.50, .57), (-.50, .57)], blue, soft=.08, ends=.10, segments=4); sweep(m, L, [(-.34, .55), (.34, .55), (.34, .582), (-.34, .582)], blue2, soft=.012, ends=.08)
    m.box((-6.0, .92, -.16), (-5.02, 1.98, .0), white, .03); m.prism([(-5.86, 0), (-5.16, 0), (-5.30, .42), (-5.72, .42)], 1.12, 1.80, white, .03); cushion(m, (-6.1, .82, .40), (-4.98, 2.08, .69), blue, .09); m.box((-5.92, 1.0, .67), (-5.16, 1.9, .702), blue2, .012)
    M = Matrix.Translation((-5.40, -1.50, .58)) @ Matrix.Rotation(math.radians(-90), 4, 'Z'); cream, cream2 = f('eee2bc'), f('d2c294')      # the till: drawer, sloping keys, display towards the customer
    m.box((-.37, -.31, 0), (.37, .31, .11), f('4a6a84'), .02, M=M); m.prism([(-.29, .11), (.31, .11), (.31, .40), (.10, .40), (-.29, .22)], -.34, .34, cream, .02, axis='x', M=M); k = Matrix.Rotation(math.atan2(.18, .39), 4, 'X')
    for i in range(4):
        for j in range(4): m.box((-.26 + i*.10, -.25 + j*.085, 0), (-.19 + i*.10, -.195 + j*.085, .03), blue if i == 3 else f('b8b094'), .008, M=M @ Matrix.Translation((0, 0, .235)) @ k)
    m.cyl((-.0, .22, .38), (0, .22, .56), .035, cream2, 10, M=M); m.box((-.21, .14, .52), (.21, .30, .76), cream, .025, M=M); m.box((-.16, .295, .57), (.16, .306, .71), f('3a5a6a'), .004, M=M); m.box((.18, .02, .39), (.30, .18, .45), f('f4f2ea'), .01, M=M)
    C = [(-1.72, -2.68)] + arc(-1.95, -1.55, 1.05, 270, 180, 10, 1.14) + arc(-1.95, .55, 1.05, 180, 90, 10, 1.14) + [(-1.72, 1.69)]; C = C[::-1]
    for z0, z1, c, o in ((2.96, 3.15, yellow, 0), (3.13, 3.34, white, .012), (3.33, 3.75, blue, .03)): sweep(m, C, [(-.22 - o, z0), (.22 + o, z0), (.22 + o, z1), (-.22 - o, z1)], c, soft=.02 if o < .03 else .07, segments=3)
    m.box((-3.43, -1.05, 2.92), (-2.75, .11, 3.92), f('e4e4ea'), .06, segments=3); m.box((-3.45, -.95, 3.02), (-3.40, .01, 3.82), blue2, .015); T = Matrix.Translation((-3.45, -.47, 3.42)) @ Matrix.Rotation(math.radians(-90), 4, 'Z') @ Matrix.Rotation(math.radians(90), 4, 'X'); ball_sign(m, 0, 0, .33, .006, f('f4f6fa'), blue, blue, M=T)
    for y in (-.85, -.6, -.35, -.1): m.box((-3.40, y - .03, 3.905), (-2.78, y + .03, 3.935), f('b4b6c0'), .008)

# ---- what the old pictures say
def srgb(x): return round(255*(12.92*x if x <= .0031308 else 1.055*x**(1/2.4) - .055))
def light(F): W = sum(f.area for f in F) or 1; q = 1/255 if max(max(c[:3]) for f in F for c in f.c) > 1.5 else 1; return [q*sum(sum(c[i] for c in f.c)/len(f.c)*f.area for f in F)/W for i in range(3)]      # some old files keep colours as bytes
def hexa(c, by=(1, 1, 1)): return '%02x%02x%02x' % tuple(max(0, min(255, srgb(max(0, min(1, float(a)*b))))) for a, b in zip(c, by))
def colours(slot, F, merge=9, box=None):
    """The picture's main colours as RRGGBB, the most frequent first, in the light the old faces have (their vertex colours)."""
    a, C = fields(slot, merge, 2, .15, box); L = light(F); n = {k: int((a == k).sum()) for k in C}; return [hexa(unlab(C[k]), L) for k in sorted(C, key=lambda k: -n[k])]
def lit(slot, F):
    """Without the black masks that hid the outside of the rooms."""
    a, C = fields(slot, 4, 1, 0); h, w = a.shape; R = []
    for f in F:
        u, v = sum(q[0] for q in f.uv)/len(f.uv), sum(q[1] for q in f.uv)/len(f.uv); k = a[int(v % 1*h) % h, int(u % 1*w) % w]
        if k < 0 or max(float(x)*y for x, y in zip(unlab(C[k]), light([f]))) > .012: R.append(f)
    return R

# ---- floors
def flat(F): return [f for f in F if f.n.z > .7]
def shapes(F):
    """The faces seen from above, by height: [(z, [shape, ...])]"""
    R = {}
    for f in F: R.setdefault(round(f.middle.z/.04), []).append(f)
    return [(sum(f.middle.z for f in G)/len(G), [[(p.x, p.y) for p in f.p] for f in G]) for G in R.values()]
def masks(land):
    """The black lids that hid the outside of the rooms, as shapes seen from above: the floor stops there."""
    if 'lids' not in land.__dict__:
        land.lids = []
        for slot, F in land.S.items():
            G = [f for f in F if f.n.z > .7]
            if G and re.search('kabe|wall|_ka|hashira|_sch_x|black|kuro|in24_in|in01_mado|_h02_05', slot): L = lit(slot, G); land.lids += [(f.middle.z, [(p.x, p.y) for p in f.p]) for f in G if f not in L and f.area > .1]
        W = [(f.middle.to_2d(), f.n.to_2d()) for slot, F in land.S.items() if re.search('kabe|wall|_ka|_h02_04', slot) for f in lit(slot, [f for f in F if abs(f.n.z) < .3 and f.area > .2])]; ccw = [(z, q if area(q) > 0 else q[::-1]) for z, q in land.lids]; land.lids = []; front = min((p[1] for _, q in ccw for p in q), default=0) + .5
        W = [(w, m) for w, m in W if not any(clip(rect(w.x + m.x*.5 - .01, w.y + m.y*.5 - .01, w.x + m.x*.5 + .01, w.y + m.y*.5 + .01), r) for h, r in ccw if h > 1.2)]      # only walls that a room lies before
        for z, q in ccw:      # edges along a wall move back under it, so that no slit is left
            n = q
            for i in range(len(q)):
                a, b = V(q[i-1]), V(q[i])
                if (b - a).length < .01: continue
                d = (b - a).normalized(); o = V((d.y, -d.x))
                if n and not (o.y < -.9 and a.y < front) and any(abs((w - a).dot(o)) < .4 and abs(m.dot(d)) < .4 and -.1 < (w - a).dot(d) < (b - a).length + .1 for w, m in W): a, b = a - d*99 - o*.36, b + d*99 - o*.36; n = clip(n, [tuple(a), tuple(b), tuple(b - o*199), tuple(a - o*199)])
            if n and area(n) > .3: land.lids.append((z, n))
        X = [w.x for w, m in W if abs(m.x) > .9]
        if ccw and X: land.lids += [(9, rect(-40, -40, min(X) - .3, front + 3)), (9, rect(max(X) + .3, -40, 40, front + 3))]      # the floor's front corners beside the walls
        if land.name == 'map1013': land.lids += [(9, rect(-40, -10, -15.9, 40)), (9, rect(-1.1, -10, 40, 40))]
        if land.name == 'map861': land.lids += [(9, rect(-30, -10, -15.8, 30)), (9, rect(-30, 15.5, 30, 30)), (9, rect(2.8, -10, 30, 4.8)), (9, rect(2.8, 8.2, 30, 30))]
    return land.lids
def without(P, Q):
    """What of P lies outside the convex shape Q."""
    if area(P) < 0: P = P[::-1]
    if not clip(P, Q): return [P]
    R = []
    for i in range(len(Q)):
        a, b = V(Q[i-1]), V(Q[i]); d = (b - a).normalized()*99; o = V((d.y, -d.x)); q = clip(P, [tuple(b + d), tuple(a - d), tuple(a - d + o), tuple(b + d + o)])
        if q and area(q) > 1e-3: R.append(q)
        P = clip(P, [tuple(a - d), tuple(b + d), tuple(b + d - o), tuple(a - d - o)])
        if not P: break
    return R
def convex(P):
    """P in convex pieces: cutting a bent shape leaves wedges."""
    if area(P) < 0: P = P[::-1]
    if all((p[0]-P[i-1][0])*(P[(i+1) % len(P)][1]-p[1]) - (p[1]-P[i-1][1])*(P[(i+1) % len(P)][0]-p[0]) >= -1e-4 for i, p in enumerate(P)): return [P]
    T = tessellate_polygon([[V((*p, 0)) for p in P]]); return [[P[i] for i in t] for t in T]
def seen(land, z, P):
    if masks(land): P = [q for p in P for q in convex(p)]
    for h, Q in masks(land):
        if h > z + .02 and area(Q) > .01: P = [r for p in P for r in without(p, Q)]
    return P
def hidden(land, f):
    """A wall outside the room, under a lid: what stands before it is hidden too."""
    p = f.middle + f.n*.5; return any(h > p.z + .3 and clip(rect(p.x - .01, p.y - .01, p.x + .01, p.y + .01), Q) for h, Q in masks(land))
def scale(F): f = max(F, key=lambda f: f.area); return (f.at(1, 0) - f.at(0, 0)).length, (f.at(0, 1) - f.at(0, 0)).length
def under(land, z, P, c):
    """The bed the tiles lie in, and a note where the floor is (for the sill along the open side)."""
    bm = bmesh.new(); [bm.faces.new([bm.verts.new((*p, z - .035)) for p in (q if area(q) > 0 else q[::-1])]) for q in P]; land.m.add(bm, F_(c)); land.__dict__.setdefault('floors', []).append((z, P))
    if room_end not in land.late: land.late.append(room_end)
F_ = lambda c: 'flat__' + c
def floor(kind, n=2, few=3, tones=(1, 1.05, .95), **k):
    """Tiles or boards in the old picture's colours. kind: squares, diamonds, boards, long, basket, herring, bricks, stones; n: how many of them one old picture shows across."""
    def rule(land, slot, F):
        F = flat(lit(slot, F)); F_ = lambda c: ('marble__' if k.get('marble') else 'wood__' if kind not in ('squares', 'diamonds', 'turned', 'bricks', 'stones') and woody(c) else 'flat__') + c
        if not F: return
        W, H = scale(F); C = colours(slot, F, box=k.get('box'))[:few]; C = [tone(c, k.get('dim', 1)) for c in C]; s = W/n; mats = [F_(tone(c, t)) for c in C for t in (tones if len(C) < 3 else (1,))]; two = [F_(c) for c in (C + [tone(C[0], .93)])[:max(2, len(C))]]
        cells = dict(squares=lambda: squares(s, two), diamonds=lambda: squares(s*.7071, two, 45, pick=lambda i, j: (0 if j % 2 else 1) if i % 2 else (len(two) - 1 if j % 2 else 0)), boards=lambda: boards(s, k.get('l', 2.2), mats, k.get('across', False)), basket=lambda: basket(s, k.get('m', 3), mats), herring=lambda: herring(s, k.get('m', 4), mats), turned=lambda: squares(s, two, 45, pick=lambda i, j: (0, 1, 0, 2, 0, 1, 3 % len(two), 0, 2)[(i % 3)*3 + j % 3] if len(two) > 2 else i + j), bricks=lambda: boards(s, s*2.1, mats), stones=lambda: boards(s, s*1.5, mats))[kind]()
        for z, P in shapes(F):
            P = seen(land, z, P)
            if P: under(land, z, P, tone(C[0], .5)); pave(land.m, P, z, cells, k.get('gap', .014), k.get('low', .018))
    return rule
def rug(outer=1, inner=0, wide=.16, high=.035, line=None, medal=False, round_=0, floor_=True):
    """A carpet with thickness: border, a thin line, field; medal: a quiet lozenge in its middle. outer, inner, line: which of the picture's colours (or RRGGBB)."""
    def rule(land, slot, F):
        F_ = lambda c: 'carpet__' + c; F = flat(F); C = colours(slot, F); c = lambda i: i if isinstance(i, str) else C[min(i, len(C)-1)]
        for z, P in shapes(F):
            if floor_: under(land, z, P, tone(C[0], .5))
            for U in union(P):
                if area(U) < 0: continue
                U = rounded(U, round_, 5) if round_ else U; m = land.m; slab(m, U, z - .03, z + high, F_(c(outer)), .016); slab(m, grow(U, -wide), z, z + high + .006, F_(c(inner) if line is None else c(line)), .005)
                if line is not None: slab(m, grow(U, -wide - .05), z, z + high + .011, F_(c(inner)), .005)
                x0, x1, y0, y1 = min(p[0] for p in U), max(p[0] for p in U), min(p[1] for p in U), max(p[1] for p in U)
                if medal:
                    x, y, a, b = (x0+x1)/2, (y0+y1)/2, (x1-x0)/2 - wide - .1, (y1-y0)/2 - wide - .1
                    for k, q in ((.86, outer), (.72, inner), (.40, outer)): slab(m, [(x - a*k, y), (x, y - b*k), (x + a*k, y), (x, y + b*k)], z, z + high + .017 + (.86 - k)*.02, F_(c(q)), .004)
    return rule
def strip(high=.02, c=0):
    """A flat border of wood or stone in the floor."""
    def rule(land, slot, F):
        F = flat(F); C = colours(slot, F)
        for z, P in shapes(F):
            under(land, z, P, tone(C[0], .5))
            for U in union(P):
                if area(U) > 0: slab(land.m, U, z - .03, z + high, F_(tone(C[c], .9)), .014)
    return rule

# ---- walls
def wall(stripes=True, bare=False):
    """Collects the upright faces; room_end makes thick walls of them, with the picture's bands as skirting, rails and cornice."""
    def rule(land, slot, F):
        for f in lit(slot, F):
            if abs(f.n.z) > .3 or hidden(land, f): continue
            d = V((-f.n.y, f.n.x, 0)).normalized(); s = [p.dot(d) for p in f.p]; base = f.p[0] - d*f.p[0].dot(d); a, b = base + d*min(s), base + d*max(s)
            if b.dot(d) - a.dot(d) < .02: continue
            o = f.at(0, 0); U, W = f.at(1, 0) - o, f.at(0, 1) - o; land.__dict__.setdefault('walls', []).append(dict(a=a.to_2d(), b=b.to_2d(), d=d.to_2d(), z0=min(p.z for p in f.p), z1=max(p.z for p in f.p), slot=slot, f=f, area=f.area, o=o, U=U, W=W, stripes=stripes, bare=bare))
        if room_end not in land.late: land.late.append(room_end)
    return rule
def joined(S):
    """Pieces of the same wall put together."""
    done = False
    while not done:
        done = True; R = []
        for s in S:
            for r in R:
                if r['slot'] == s['slot'] and r['d'].dot(s['d']) > .999 and abs((s['a'] - r['a']).cross(r['d'])) < .03 and abs(r['z0'] - s['z0']) < .06 and abs(r['z1'] - s['z1']) < .06:
                    t0, t1, n = (s['a'] - r['a']).dot(r['d']), (s['b'] - r['a']).dot(r['d']), (r['b'] - r['a']).dot(r['d'])
                    if t0 > n + .06 or t1 < -.06: continue
                    p = r['a'].copy(); r['a'], r['b'] = p + r['d']*min(0, t0), p + r['d']*max(n, t1); r['z0'], r['z1'] = min(r['z0'], s['z0']), max(r['z1'], s['z1'])
                    if s['area'] > r['area']: r.update({k: s[k] for k in ('f', 'area', 'o', 'U', 'W')})
                    done = False; break
            else: R.append(dict(s))
        S = R
    return S
def bands(s):
    """[(z0, z1, RRGGBB)] from below to above, as the old picture shows them, and the field's stripes [(along0, along1, RRGGBB)]."""
    if s['bare']: return [(s['z0'], s['z1'], colours(s['slot'], [s['f']])[0])], []
    a, C = fields(s['slot'], 7, 2, .1); h, w = a.shape; L = light([s['f']]); up = s['W'].z; n = max(1, round((s['z1'] - s['z0'])/abs(up)*h)) if abs(up) > 1e-6 else 1; rows = []
    for i in range(n):
        z = s['z0'] + (i + .5)*(s['z1'] - s['z0'])/n; v = (z - s['o'].z)/up if abs(up) > 1e-6 else 0; q = [k for k in a[int(math.floor(v*h)) % h] if k >= 0]; k = max(set(q), key=q.count) if q else 0
        if rows and rows[-1][2] == k: rows[-1][1] = i + 1
        else: rows.append([i, i + 1, k])
    dz = (s['z1'] - s['z0'])/n
    while len(rows) > 1:      # thin ones go to the neighbour that is more alike
        i = min(range(len(rows)), key=lambda i: rows[i][1] - rows[i][0])
        if (rows[i][1] - rows[i][0])*dz > .055 and len(rows) <= 7: break
        near = [j for j in (i-1, i+1) if 0 <= j < len(rows)]; j = min(near, key=lambda j: sum((C[rows[j][2]] - C[rows[i][2]])**2)); lo, hi = sorted((i, j)); keep = rows[j][2]; rows[lo:hi+1] = [[rows[lo][0], rows[hi][1], keep]]; k = 1
        while k < len(rows):
            if rows[k][2] == rows[k-1][2]: rows[k-1][1] = rows[k][1]; del rows[k]
            else: k += 1
    B = [(s['z0'] + p*dz, s['z0'] + q*dz, hexa(unlab(C[k]), L)) for p, q, k in rows]; stripes = []; f = max(rows, key=lambda r: r[1] - r[0]); U = s['U'].to_2d().dot(s['d'])
    if s['stripes'] and abs(U) > .05 and abs(up) > 1e-6 and (f[1] - f[0])*dz > .5:
        a, C = fields(s['slot'], 2.5, 1, 0); q = a[int(math.floor((s['z0'] + (f[0] + f[1])/2*dz - s['o'].z)/up*h)) % h]; q = [k for k in q if k >= 0]; f = (f[0], f[1], max(set(q), key=q.count) if q else -1)
        v = (s['z0'] + (f[0] + f[1])/2*dz - s['o'].z)/up; row = a[int(math.floor(v*h)) % h]; off = (s['a'] - s['o'].to_2d()).dot(s['d']); n = (s['b'] - s['a']).dot(s['d']); x = 0; step = abs(U)/w
        while x < n:
            u = (x + step/2 + off)/U; k = row[int(math.floor(u*w)) % w]
            if k >= 0 and k != f[2]:
                if stripes and abs(stripes[-1][1] - x) < 1e-6 and stripes[-1][3] == k: stripes[-1][1] = min(n, x + step)
                else: stripes.append([x, min(n, x + step), hexa(unlab(C[k]), L), k])
            x += step
        if len({q[3] for q in stripes}) > 2 or len(stripes) > n*6: stripes = []
    return B, stripes
def room_end(land):
    """After all rules: the walls, their coping, and the sill along the open sides of the floor."""
    m = land.m; S = joined(land.__dict__.get('walls', [])); S = [s for s in S if (s['b'] - s['a']).length > .05]; land.wall_count = len(S)
    if S:
        for s in S: s['bands'], s['lines'] = bands(s); s['top'] = not any(r is not s and abs(r['z0'] - s['z1']) < .1 and r['z1'] > s['z1'] + .1 and r['d'].dot(s['d']) > .99 and abs((s['a'] - r['a']).cross(r['d'])) < .15 and min((r['b'] - s['a']).dot(s['d']), (s['b'] - s['a']).length) - max((r['a'] - s['a']).dot(s['d']), 0) > .1 for r in S)
        T = {}
        for s in S:
            if s['top']: c = s['bands'][-1][2]; T[c] = T.get(c, 0) + (s['b'] - s['a']).length
        cap = tone(max(T, key=T.get), .74); land.cap = cap; caps = []
        for s in S:
            d = s['d']; out = V((-d.y, d.x)); th = .25; n = (s['b'] - s['a']).length
            for r in S:      # another room's wall right behind this one: the two share what is between them
                if r['d'].dot(d) < -.99 and min(r['z1'], s['z1']) - max(r['z0'], s['z0']) > .3:
                    g = (r['a'] - s['a']).dot(out); t0, t1 = sorted(((r['a'] - s['a']).dot(d), (r['b'] - s['a']).dot(d))); t0, t1 = max(0, t0), min(n, t1)
                    if .02 < g < 1.3 and t1 - t0 > .1:
                        th = min(th, g/2)
                        if s['top'] and r['top'] and g > .3 and (d.x > .5 or abs(d.x) <= .5 and d.y > 0): caps.append((s['a'] + d*(t0 + .01) + out*.1, s['a'] + d*(t1 - .01) + out*.1, g - .2, s['z1']))
            s['th'] = th
            near = lambda p, end: next((r for r in sorted(S, key=lambda r: abs(r['z1'] - s['z1']) + abs(r['z0'] - s['z0'])) if r is not s and (r[end] - p).length < .13 and min(r['z1'], s['z1']) - max(r['z0'], s['z0']) > .1 and r['d'].dot(d) > -.95), None)
            p, q = near(s['a'], 'b'), near(s['b'], 'a'); k = dict(before=tuple(p['a']) if p else None, after=tuple(q['b']) if q else None); L = [tuple(s['a']), tuple(s['b'])]; B = s['bands']; f = max(range(len(B)), key=lambda i: B[i][1] - B[i][0])
            sweep(m, L, [(.03, s['z0']), (th, s['z0']), (th, s['z1']), (.03, s['z1'])], F_(tone(B[f][2], .7)), **k)
            for i, (z0, z1, c) in enumerate(B):
                if s['bare']: continue
                o = 0 if i == f else .05 if i in (0, len(B) - 1) and len(B) > 2 else .028 if z1 - z0 < .3 else .014; sweep(m, L, [(-o, z0), (min(.05, th), z0), (min(.05, th), z1), (-o, z1)], F_(c), soft=min(.02, o*.6), **k)
            M, _ = along(*L); z0, z1 = B[f][0], B[f][1]
            h = min(.3, (z1 - z0)*.3)
            for x0, x1, c, _ in s['lines']:
                for a, b in ((z0, z0 + h), (z0 + h, z1 - h), (z1 - h, z1)): m.quad([(x0, -.004, a), (x1, -.004, a), (x1, -.004, b), (x0, -.004, b)], F_(c), M=M)
            if s['top']:
                coping(m, L, s['z1'], F_(cap), -.075, th + .06, .17, .045, False) if not (p or q) else sweep(m, L, [(-.075, s['z1'] - .06), (th + .06, s['z1'] - .06), (th + .06, s['z1'] + .11), (-.075, s['z1'] + .11)], F_(cap), soft=.045, **k)
                for free, e, w in ((not p, s['a'], -1), (not q, s['b'], 1)):      # an open end gets a pier
                    if free and s['z1'] - s['z0'] > 1: M2 = Matrix.Translation((e.x, e.y, 0)) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, 'Z'); x0, x1 = sorted((-w*.02, w*.12)); m.box((x0, -.075, s['z0'] - .45), (x1, th + .06, s['z1'] + .11), F_(cap), .04, M=M2)
        for a, b, w, z in caps: sweep(m, [tuple(a), tuple(b)], [(-.18, z + .02), (w + .18, z + .02), (w + .18, z + .135), (-.18, z + .135)], F_(cap), soft=.04)
    cap = land.__dict__.get('cap', '4a5262'); Z = []
    for z, P in sorted(land.__dict__.get('floors', []), key=lambda g: g[0]):      # floors less than a step apart are one: no sill between a carpet and its room
        if Z and z - Z[-1][-1][0] < .2: Z[-1].append((z, P))
        else: Z.append([(z, P)])
    for G in Z:
        z = max(g[0] for g in G); near = [q for g in G for q in g[1]]; inside = lambda p: any(clip(rect(p.x - .01, p.y - .01, p.x + .01, p.y + .01), q if area(q) > 0 else q[::-1]) for q in near)
        for U in union([p for g in G for p in g[1]]):
            if area(U) < 0: continue      # a hole: stairs
            for i in range(len(U)):
                a, b = V(U[i-1]), V(U[i]); n = (b - a).length; k = max(1, round(n/.25)); free = []
                if n < .01: continue
                for j in range(k):
                    p = a.lerp(b, (j + .5)/k); shut = any(-.1 <= (p - s['a']).dot(s['d']) <= (s['b'] - s['a']).length + .1 and abs((p - s['a']).cross(s['d'])) < .35 and s['z0'] < z + 1 and s['z1'] > z + .2 for s in S) or any(inside(p + V(((b - a).y, -(b - a).x))/n*k) for k in (.05, .12, .25))
                    if not shut:
                        if free and free[-1][1] == j: free[-1][1] = j + 1
                        else: free.append([j, j + 1])
                for p, q in free:
                    if (q - p)*n/k > .3: sweep(m, [tuple(a.lerp(b, p/k)), tuple(a.lerp(b, q/k))], [(-.24, z - .55), (.02, z - .55), (.02, z + .012), (-.24, z + .012)], F_(cap), soft=.03)

# ---- furniture that belongs to the map piece
def stand(build, turn=0, gap=.12, foot=None):
    """One thing for every group of faces that stand together: build(m, width, depth, height) in the group's box, its front turned by turn degrees."""
    def rule(land, slot, F):
        for g, lo, hi in groups(F, gap):
            w, d = hi.x - lo.x, hi.y - lo.y; w, d = (d, w) if turn % 180 else (w, d); z = (lo.z if foot is None else foot); build(On(land.m, place((lo.x + hi.x)/2, (lo.y + hi.y)/2, z, turn)), w, d, hi.z - z)
    return rule
def gone(land, slot, F): """Made together with something else."""
D0 = -.11      # the homes' floor
HOME = [      # the player's home (map973), the upper room of the neighbour (map974)
    (r'in67kabe01|in67hasira01|in67_kabe_01', wall()), (r'in67yuka02', floor('basket', 2, 3, m=3)), (r'in67yuka01', floor('diamonds', 2, 2)), (r'in67yuka03', floor('stones', 4, 3)), (r'in67yuka05_', floor('squares', 2, 2)), (r'in67yuka06_', floor('bricks', 4, 2)), (r'in67san03|in67san', strip()), (r'in67rag01_', rug(1, 0, .22, line=2)), (r'in67mat01', rug(1, 0, .12, .05, floor_=False)),
    (r'din67_danro', stand(lambda m, w, d, h: fireplace(m, w, d, h), foot=D0)), (r'in67saku02|in67saku', gone), (r'in67_che01', stand(lambda m, w, d, h: drawers(m, w, d, h, 'c8cad2', 'd4a490', 2, 2, 'ececf0', 'e8eaf0'), foot=D0)), (r'in67_che02', stand(lambda m, w, d, h: lowboard(m, w, d, h, 'b88a48', 'cc9e58'), 90, foot=D0)),
    (r'in67_che03', stand(lambda m, w, d, h: lowboard(m, w, d, h, '9c7848', 'b08c5c'), foot=D0)), (r'in67_che04', stand(lambda m, w, d, h: lowboard(m, w, d, h, 'a8abb6', 'd8dae0'), foot=D0)), (r'in67_hlight2', stand(lambda m, w, d, h: floor_lamp(m, H=h), foot=D0)), (r'in67_nawa', stand(lambda m, w, d, h: peas(m), foot=.52)), (r'in67_omi01', stand(lambda m, w, d, h: wheel(m), 45, foot=1.02)), (r'in67_omi02', gone),
    (r'in67_omi03', stand(lambda m, w, d, h: daruma(m), 40, foot=1.0)), (r'in67_shelf02', stand(lambda m, w, d, h: drawers(m, w, d, h, 'd4d6de', 'dccb80', 3, 1, 'f4f4f6'), 90, foot=D0)), (r'in67_sofa', stand(lambda m, w, d, h: sofa(m, w, d, h, '8c6440', '6a9cd8'), 180, foot=D0)), (r'in67zabuton', stand(lambda m, w, d, h: round_cushion(m), foot=-.12)),
    (r'pc_bed01', stand(lambda m, w, d, h: bed(m, w, d, 'cfd2da', 'e8ac64', 'f0e0a8'), 90, foot=D0)), (r'pc_desk01', stand(lambda m, w, d, h: desk(m, w, d, h, 'e0e3ec', '9ea2b0', '98a4d8'), -90, foot=D0)), (r'pc_desk01_pc', stand(lambda m, w, d, h: computer(m), -90, foot=.62)), (r'pc_desk', stand(lambda m, w, d, h: small_table(m, w, d, h), foot=D0)),
    (r'desk_book01', stand(lambda m, w, d, h: books(m, -w/2, w/2, -d/2, d/2, 0, h, [F('2c84b8'), F('3c94c4')], 2, fill=1), -90, foot=.62)), (r'desk_book02', stand(lambda m, w, d, h: books(m, -w/2, w/2, -d/2, d/2, 0, h, [F('d08038')], 2, fill=1), -90, foot=.62)), (r'map973_flat29', gone),
    (r'in67_yuka_01', floor('boards', 4, 3, across=True, l=1.9)), (r'in67_yuka_02', floor('boards', 2, 2, l=3)), (r'in67_yuka_03', floor('squares', 1, 2)), (r'in67_yuka_07', strip()), (r'in67_yuka_04', rug('b85a64', 'a84c5c', .30, .03, 'd8b8b4', floor_=False)),
    (r'in67_bed', stand(lambda m, w, d, h: bed(m, w, d, '4a4a58', '7c64ac', 'a890cc'), foot=D0)), (r'in67_bramp', stand(lambda m, w, d, h: lamp(On(m, place(0, .05)), H=.92), foot=.56)), (r'in67_chest_l', stand(lambda m, w, d, h: drawers(m, w, d, h, '6a4034', '3c8058', 2, 2, 'd8b04c', '7c4c3c'), foot=D0)), (r'in67_desk', stand(lambda m, w, d, h: desk(m, w, d, h, '444652', '383a46', '4c4e5c'), foot=D0)),
    (r'in67_isu', stand(lambda m, w, d, h: office_chair(m), 150, foot=D0)), (r'in67_kabin', stand(lambda m, w, d, h: bouquet(m), foot=.93)), (r'in67_map', stand(lambda m, w, d, h: wall_map(m, w, h))), (r'in67_pc', stand(lambda m, w, d, h: computer(m), foot=.55)), (r'in67_pot', stand(lambda m, w, d, h: tea(On(m, place(-.22, .1))), foot=.88)), (r'in67_shelf01', stand(lambda m, w, d, h: cupboard(m, w, d, h, '8a6240'), foot=D0)),
    (r'in67_stoubu|in05_stoubu', stand(lambda m, w, d, h: stove(m), foot=D0)), (r'in67_syashin', stand(lambda m, w, d, h: picture(On(m, place(0, .05, -.13, 0, (.62, .8, .68)))), -12, foot=.56)), (r'in67_table01', lambda l, s, F: [table_round(On(l.m, place((a.x+b.x)/2, (a.y+b.y)/2, D0)), H=b.z - D0) for g, a, b in groups(F) if b.x - a.x > 1])]
NEIGHBOUR = [      # the neighbours' houses (map1049, map978)
    (r'm_b08_kabe|m_b07_kabe2?', wall()), (r'chip_kabe2', gone), (r'm_b08_yuka', floor('boards', 8, 3, l=2.4)), (r'm_b08_yuka2', floor('squares', 4, 2)), (r'm_b07_yuka', floor('basket', 4, 3, m=2)), (r'm_b08_genkan', floor('stones', 6, 3)),
    (r'm_b08_mat2', rug('d8b868', 'ecd9a0', .20, .03, 'c8a458', True)), (r'm_b08_mat3', rug('a84448', 'cc6464', .14, .05, 'd88880', floor_=False)), (r'm_b08_mat', rug('94404c', 'a84e62', .22, .03, 'c07078', True)), (r'm_b07_mat', rug('3c8464', '58a884', .20, .03, '7cc4a0', round_=.25))]
def frames(land, slot, F):
    """The classroom's windows: brown frames with four panes, in front of i4_149's glass."""
    m = land.m; c = '7c4e2c'
    for f in F:
        n = f.n; lo, hi = min(p.y for p in f.p), max(p.y for p in f.p); z0, z1 = min(p.z for p in f.p), max(p.z for p in f.p); W = hi - lo; M = place(f.middle.x, (lo + hi)/2, 0, 90 if n.x > 0 else -90); k = dict(M=M, bevel=.014)
        frame(m, (-W/2 + .10, z0 + .10), (W/2 - .10, z1 - .10), -.0, .10, F_(c), .075, M=M); m.box((-.045, -.065, z0 + .08), (.045, 0, z1 - .08), F_(c), **k); m.box((-W/2 + .08, -.060, (z0+z1)/2 - .04), (W/2 - .08, 0, (z0+z1)/2 + .04), F_(c), **k); m.box((-W/2 - .06, -.16, z0 - .05), (W/2 + .06, .02, z0 + .02), F_(tone(c, 1.2)), .018, M=M)
def school_wall3(land, slot, F):
    """The hall's white wall; the same picture also frames the blackboard, which is made here."""
    wall()(land, slot, [f for f in F if not (8.5 < f.middle.y < 8.95)]); board(On(land.m, place(-7.235, 9.0, .75)), 8.47, 1.81, .20)
def school_wood(land, slot, F):
    for g, lo, hi in groups(F):
        if hi.z < 1: teacher_desk(On(land.m, place((lo.x+hi.x)/2, (lo.y+hi.y)/2, -.05)), hi.x - lo.x, hi.y - lo.y, .74)
        elif lo.z > 1.5: land.m.box((lo.x - .1, 14.36, 1.94), (hi.x + .1, 14.76, 2.24), F_('6c4426'), .03)
def school_sign(m, w, d, h):
    m.box((-w/2, -d/2, 0), (w/2, d/2, h), F('c4c8cc'), .03)
    for s in (-1, 1): m.box((s*w/4 - w/4 + .05, -d/2 - .012, .06), (s*w/4 + w/4 - .05, -d/2 + .02, h - .06), F('4cb878'), .008); m.prism([(s*w/4 - .16, h/2 - .035), (s*w/4 + .02, h/2 - .035), (s*w/4 + .02, h/2 - .10), (s*w/4 + .18, h/2), (s*w/4 + .02, h/2 + .10), (s*w/4 + .02, h/2 + .035), (s*w/4 - .16, h/2 + .035)], -d/2 - .022, -d/2 - .005, F('eef6ee'), .003)
def emblem(m):
    m.cyl((-.10, -.04, .60), (-.10, -.062, .60), .36, F('d8d8dc'), 28, .004); m.cyl((-.10, -.05, .60), (-.10, -.074, .60), .29, F('4a5ca0'), 28, .004); m.cyl((-.10, -.06, .60), (-.10, -.084, .60), .18, F('d8d8dc'), 24, .004); m.cyl((-.10, -.07, .60), (-.10, -.094, .60), .09, F('4a5ca0'), 20, .004); m.prism([(.06, .92), (.24, .66), (.54, 1.14)], -.066, -.04, F('d8d8dc'), .004); m.prism([(-.20, .28), (.06, .26), (-.02, .10)], -.066, -.04, F('d8d8dc'), .004)
    for i in range(2): m.box((-.50, -.05, 1.28 - i*.09), (.05 - i*.12, -.04, 1.32 - i*.09), F('f4e0b8'), .002)
def shoe(m):
    m.prism([(-.48, .22), (.30, .22), (.30, .44), (-.02, .48), (-.22, .74), (-.30, .60), (-.48, .44)], -.055, -.04, F('f4f8fa'), .003); m.prism([(-.43, .26), (.26, .26), (.26, .41), (-.05, .44), (-.22, .66), (-.28, .56), (-.43, .41)], -.066, -.04, F('4478c8'), .003)
    for i in range(3): m.box((-.40, -.05, 1.08 - i*.11), (.36 - .14*(i % 2), -.04, 1.13 - i*.11), F('f4f8fa'), .002)
def ball_poster(m):
    ball_sign(m, 0, 0, .40, 0, F('f0f2f4'), F('78b0dc'), F('78b0dc'), M=Matrix.Translation((0, -.045, .82)) @ Matrix.Rotation(math.radians(90), 4, 'X')); m.box((-.56, -.06, .10), (.56, -.03, .32), F('74828e'), .006)
    for i in range(2): m.box((-.42, -.066, .235 - i*.07), (.42 - i*.2, -.055, .265 - i*.07), F('b4c0c8'), .002)
def ball_mat(land, slot, F):
    rug('2c7c44', '3c9a54', .16, .04, 'd8b45c', floor_=False)(land, slot, F); P = [p for f in F for p in f.p]; ball_sign(land.m, sum(p.x for p in P)/len(P), sum(p.y for p in P)/len(P), .40, P[0].z + .054, F_('d4e0ec'), F_('4878c0'), F_('4878c0'))
def desks(land, slot, F):
    x0, x1, y0, y1 = min(p.x for f in F for p in f.p), max(p.x for f in F for p in f.p), min(p.y for f in F for p in f.p), max(p.y for f in F for p in f.p); w, d = 1.88, 1.57
    for i in range(4):
        for j in range(2): school_desk(On(land.m, place(x0 + w/2 + i*(x1 - x0 - w)/3, (y0 + d/2) if j == 0 else (y1 - d/2), -.05)), w, d, .7)
def school_shelf(land, slot, F):
    """The dark way out behind the doors."""
    land.m.box((-7.3, 14.72, -.05), (-5.7, 14.76, 1.94), F_('262a36'), 0)
SCHOOL = [      # the Trainers' School (map853)
    (r'in05_m_h02_04|in05_sch_ka[12]', wall()), (r'in05_sch_ka3', school_wall3), (r'in05_yuka1', floor('squares', 1, 2)), (r'in05_yuka2', floor('boards', 4, 2, l=2.4)), (r'in05_yuka3', floor('turned', 3, 4)), (r'in05_genkan', floor('stones', 6, 2)), (r'in05_mat1', ball_mat), (r'in05_mat2', rug('3c8c48', '54a45c', .12, .05, floor_=False)),
    (r'in05_sch_x', lambda l, s, F: strip(.03)(l, s, [f for f in lit(s, F) if f.middle.z < .5])), (r'in05_sch_mado', frames), (r'in05_sch_b2|in05_shelf02', gone), (r'in05_shelf01', school_shelf), (r'in05_sch02', desks), (r'in05_sch_t', school_wood), (r'in05_sch_zou', once(lambda l: [trophy(On(l.m, place(x, 14.05, -.05))) for x in (-8.5, -4.47)])), (r'in05_shelf03', stand(school_sign)),
    (r'in05_locker', lambda l, s, F: stand(lockers, foot=-.05)(l, s, [f for f in F if f.middle.y < 0])), (r'in05_speaker', once(lambda l: (clock(On(l.m, place(-12.27, 9.0, 2.27))), speaker(On(l.m, place(-13.75, 9.0, 2.0)), 1.0, .66)))), (r'in05_book1', lambda l, s, F: [stand(lambda m, w, d, h: bookcase(m, w, d, h, '9a6434', 2, 3, ('3c8c6c', 'c8484c', '4470b8', 'd8b040')), 0 if g[0].middle.y > 13.6 else 90, foot=-.05)(l, s, g) for g, a, b in groups(F)]),
    (r'in05_book2', stand(lambda m, w, d, h: books(m, -w/2, w/2, -d/2, d/2, 0, h, [F('5c9a48')], 2, fill=1), foot=.70)), (r'in05_book3', stand(lambda m, w, d, h: books(m, -w/2, w/2, -d/2, d/2, 0, h, [F('8458a0')], 3, fill=1), foot=.70)), (r'in05_door', lambda l, s, F: [door_leaf(On(l.m, place((a.x+b.x)/2, 14.62, -.05)), b.x - a.x, 2.0, side=1 if a.x < -7 else -1) for g, a, b in groups(F)]),
    (r'in05_poster1', stand(lambda m, w, d, h: poster(m, w, h, 'e09c40', emblem))), (r'in05_poster2', stand(lambda m, w, d, h: poster(m, w, h, 'a4d8e0', shoe))), (r'in05_poster3', stand(lambda m, w, d, h: poster(m, w, h, 'd4d6da', ball_poster)))]
# ---- the other rooms, by kind (names from the old pictures; what they show was looked at one by one)
def also(rule, mine):
    """rule for the faces it is made for (walls: upright, floors: lying); what else the picture is used for is made by measure."""
    def both(land, slot, F):
        A = [f for f in F if mine(f)]; B = [f for f in lit(slot, F) if not mine(f)]
        if A: rule(land, slot, A)
        if B: relief_(land, slot, B)
    return both
def relief_(land, slot, F): sys.modules['land_relief'].anything(land, slot, F)
def seen_only(land, slot, F):
    """By measure, without the black lids over the outside."""
    F = [f for f in lit(slot, F) if not hidden(land, f)]
    if F: relief_(land, slot, F)
def market(land, slot, F):
    """The market's bright outside (one big white fading sheet) becomes a calm wall behind the posts, open at the side way."""
    for L in ([(-15.7, -3), (-15.7, 15.4), (2.7, 15.4), (2.7, 8.1)], [(2.7, 4.9), (2.7, -3)]):
        sweep(land.m, L, [(0, -.2), (.2, -.2), (.2, 3.3), (0, 3.3)], F_('cfd2c8')); sweep(land.m, L, [(-.05, -.12), (.1, -.12), (.1, .35), (-.05, .35)], F_('8a6248'), soft=.02); coping(land.m, L, 3.3, F_('5e4336'), -.08, .28, .17, .045, False)
    relief_(land, slot, [f for f in F if f.middle.x > -11 and f.middle.x < -9 and abs(f.n.x) > .9])
def coped(land, slot, F): seen_only(land, slot, F); wall(bare=True)(land, slot, F)      # a picture of many parts: by measure, but with thickness and coping
def black(land, slot, F):
    """In a room: nothing (the lids over the outside); elsewhere what land_city.py makes of it."""
    if any(re.fullmatch(p, key(k), re.I) for k in land.S if key(k) != 'black' for p, _ in HOME + NEIGHBOUR + SCHOOL + OTHERS): return
    import land_city; next(r for p, r in land_city.RULES if re.fullmatch(p, 'black'))(land, slot, F)
up = lambda rule: also(rule, lambda f: f.n.z > .7)
OTHERS = [
    (r'atelier_kabe1|b02_kabe|b06_kabe[289]|gate_kabe0[123]|in01_kabe[12]|in04_kabe0[12]|in24_kabe2?|in24_kabe_0[23]|in25kabe_0[12]|in27y_kabe01|in40_kabe0[12]|in41_kabe01|in48_hkabe[12348]|in57_kabe01|in61_(kabe0[12]|bar05)|in69_kabe0[12]|in71_g_kabe|in71kabe0(1|1b|2)|m_a01_kabe|m_h05_kabe|m_h01_02|m_h02_04', also(wall(), lambda f: abs(f.n.z) <= .3)),
    (r'black|map875_flat25', black), (r'b01_kabe3|b06_kabe[13]|gate_kabe01h5', coped), (r'in01th_01', up(floor('squares', 1, 2, dim=.8))), (r'b01_kabe2|in01_mado|m_h02_05|in24_in|in71nuno0[123]|in71kaidan01', seen_only), (r'white_gra', market), (r'gate_soto|gate_ten01', gone), (r'in25_light|gate_light|in04_light|in24_light', gone),
    (r'atelier_yuka1|b01_yuka|chip_yuka|in04_yuka01|in24_yuka2|in27y_yuka01|in40_yuka0[15]|in41_yuka1|in46_ph01|in48_hyuka[14]', up(floor('squares', 1, 2))),
    (r'b06_yuka[1-4]|gate_yuka01(h5)?|in01_yuka|in24_yuka|in40_yuka2|in57_yuka0[12]|in61_yuka01|in69_yuka02|in71_g_yuka|in71yuka01', up(floor('squares', 2, 2, marble=True))),
    (r'in25yuka_01', up(floor('diamonds', 1, 2, dim=.8, marble=True))), (r'in48_hyuka3', up(floor('diamonds', 2, 2, marble=True))), (r'b01_yuka2|in69_yuka01', up(floor('basket', 4, 3, m=2))), (r'atelier_yuka2|b02_yuka', up(floor('boards', 2, 2))), (r'm_h02_01', up(floor('boards', 4, 2))),
    (r'm_a01_yuka|m_h05_yuka', up(floor('boards', 8, 3, l=2.4, box=(0, 0, 64, 40)))), (r'in04_yuka04', up(floor('bricks', 4, 2))), (r'in41_yuka2', up(floor('stones', 4, 2))),
    (r'm_h05_mat', up(rug(0, 1, .2, .03, 2, True))), (r'in27y_mat01', up(rug(0, 0, .22, .03, 'c89a2c'))), (r'in24_carpet|b01_mat1?|b02_mat1|gate_mat_h3|in01_matto4|in04_matto|in20_mat|in41_mat01|in48_hyuka2|in48_hmat[1-4]|in57_mat01', up(rug(1, 0)))]
def till(land, slot, F):
    """The till's picture is used outdoors as well (map225): only the Center itself is built as one."""
    (once(center) if any('in02_' in k for k in land.S) else relief_)(land, slot, F)
def bench(m, w, d, h):
    """The trailer's seat: wooden plinth, seat and back in soft light blue cushions."""
    m.box((-w/2, -d/2 + .06, 0), (w/2, d/2, .24), 'wood__6a4630', .015); n = 3; e = w/n; c, k = 'carpet__8accec', 'carpet__74b8dc'
    for i in range(n): a = -w/2 + i*e + .012; b = a + e - .024; cushion(m, (a, -d/2, .22), (b, d/2 - .26, .52), c, .07); cushion(m, (a, d/2 - .28, .42), (b, d/2, 1.06), k if i % 2 else c, .08)
def trailer(land, slot, F):
    """Two benches that look at each other, the table between them."""
    m = land.m; bench(On(m, place(-13.52, 13.72, 0)), 2.66, .98, 1); bench(On(m, place(-13.52, 11.48, 0, 180)), 2.66, .98, 1)
def table_(land, slot, F):
    P = [p for f in F for p in f.p]; x0, x1, y0, y1, z = min(p.x for p in P), max(p.x for p in P), min(p.y for p in P), max(p.y for p in P), max(p.z for p in P); x, y = (x0 + x1)/2, (y0 + y1)/2; m = land.m
    slab(m, rounded(rect(x0, y0, x1, y1), .28, 6), z - .07, z, 'wood__c69a6c', .02); m.cyl((x, y, 0), (x, y, z - .05), .07, 'metal_painted__9a9ea2', 14, 0); m.cyl((x, y, 0), (x, y, .05), .26, 'metal_painted__8a8e92', 20, .015)
def wall_boards(land, slot, F):
    """The trailer's hanging cupboards: a dark wooden case with a door in each field and a brass pull."""
    for f in F:
        if abs(f.n.z) > .3 or f.middle.z < 1: continue
        n = f.n; s = V((-n.y, n.x, 0)); q = [p.dot(s) for p in f.p]; w = max(q) - min(q); z0, z1 = min(p.z for p in f.p), max(p.z for p in f.p); o = On(land.m, Matrix.Translation((f.middle.x, f.middle.y, z0)) @ Matrix.Rotation(math.atan2(s.y, s.x), 4, 'Z')); h = z1 - z0; k = max(1, round(w/.8)); e = w/k; o.box((-w/2, 0, 0), (w/2, .30, h), 'wood__5a3c2c', .02)
        for i in range(k): a = -w/2 + i*e + .03; b = a + e - .06; o.box((a, -.03, .05), (b, .02, h - .05), 'wood__7a5238', .015); o.box((a + .10, -.042, .15), (b - .10, 0, h - .15), 'wood__68442e', .012); o.box((b - .075, -.065, h*.42), (b - .045, -.02, h*.58), 'metal_painted__c8a850', .006)
def shell(land, slot, F):
    import land_caves; land_caves.solid('plaster__d6d6d2', .03)(land, slot, F)
def tread(land, slot, F):
    import land_caves; land_caves.steps('metal_painted', 'metal_painted__c4c6c8')(land, slot, F)
RULES = [(r'in01th_02', shell), (r'in01th_08', tread), (r'in01th_04', once(lambda l: trailer(l, 0, 0))), (r'in01th_07', table_), (r'in01th_03', wall_boards), (r'in48_glow2?|in71_g_glow|in71_g_w1', gone), (r'in02_\w+', once(center)), (r'cashier01', till)] + HOME + NEIGHBOUR + SCHOOL + OTHERS
