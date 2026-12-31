"""Floccesy Town and what lies round it: two houses, bell tower, garages, truck, farm, signs. bash convert/blend.sh art/models/houses_53.py [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from house_parts import *
import houses_52 as aspertia

def steps_wall(m, x, half, y0, y1, z0, mat, cope, copem=None, cap_h=.16, door=None):
    """A gable that goes up in steps: half = [(half width, height), ...] from the lowest, widest step."""
    P = [(x - half[0][0], z0), *([(x - door[0], z0), (x - door[0], door[1]), (x + door[0], door[1]), (x + door[0], z0)] if door else []), (x + half[0][0], z0)]
    for i, (w, h) in enumerate(half): P += [(x + w, h - .08)] + ([(x + half[i+1][0], h - .08)] if i + 1 < len(half) else [])
    P += [(2*x - a, b) for a, b in P[:(5 if door else 1):-1]]; plain(m, lambda: m.prism(P, y0, y1, mat, .02))
    for i, (w, h) in enumerate(half):
        for a, b in ([(x - w, x - half[i+1][0]), (x + half[i+1][0], x + w)] if i + 1 < len(half) else [(x - w, x + w)]):
            lo, hi = (a - .05, b + .0) if b <= x else (a, b + .05); lo = a - .05 if i + 1 == len(half) else lo
            m.box((lo, y0 - .05, h - cap_h), (hi, y1 + .05, h - .07), cope, .02); m.box((lo - (.03 if lo < x else 0), y0 - .09, h - .085), (hi + (.03 if hi > x else 0), y1 + .09, h + .02), cope, .028)

def yellow_house(n):
    m = Model(n); c = .5; X0, X1 = -1.50, 2.50; cream = 'plaster__efdb92'; pale = 'plaster__f3e9c0'; spots = ['plaster__dcc078', 'plaster__cfae68']; foot = 'plaster__928758'; brick = ['brick__cba266', 'brick__c09658']; joint = 'plaster__9c7a4c'; roof = ['plaster__dc4f16']*5 + ['plaster__f58a2c', 'plaster__b83a10']; slab = 'plaster__8f3414'; frame = 'plaster__8e7d4a'; H = [(2.10, 3.36), (1.24, 4.0), (.50, 4.55)]
    steps_wall(m, c, H, -1.28, -1.06, .2, cream, pale, door=(.57, 2.12)); steps_wall(m, c, H, 2.20, 2.42, .2, cream, pale)
    front = [(-.32, 0, 1.32, 2.42, 0), (-.20, 2.30, 1.20, 3.50, 0)]
    for a, b, z0, z1, k in ((-1.52, -.36, .62, 2.6, 1), (1.36, 2.52, .62, 2.6, 2)): blocks(m, a, b, z0, z1, -1.275, spots, front, (.27, .115), .022, .012, .012, seed=k + 3, skip=.80)
    m.box((c - 2.12, -1.34, .15), (c - .72, -1.0, .54), foot, .03); m.box((c + .72, -1.34, .15), (c + 2.12, -1.0, .54), foot, .03); m.box((c - 2.12, 2.1, .15), (c + 2.12, 2.48, .54), foot, .03)
    # the arched window in the gable, set into a deep frame
    window(m, c, 2.60, .92, .72, -1.345, frame, pale, bars=(2, 1), edge=.12, arch=.24, out=.06, deep=.035); 
    # door
    for s in (-1, 1): m.box((c + s*.56, -1.46, .15), (c + s*.80, -1.0, 2.14), pale, .035); m.box((c + s*.53, -1.49, .15), (c + s*.83, -1.0, .40), pale, .025)
    m.box((c - .84, -1.48, 2.10), (c + .84, -1.0, 2.32), pale, .035); m.box((c - .90, -1.53, 2.29), (c + .90, -1.0, 2.39), pale, .025); m.prism([(c - .10, 2.10), (c + .10, 2.10), (c + .14, 2.36), (c - .14, 2.36)], -1.54, -1.3, pale, .02)
    m.box((c - .58, -1.50, .12), (c + .58, -.9, .36), foot, .03); dark_inside(m, c - .57, c + .57, .365, 2.12, -1.27, -.55); lantern(m, c - .70, -1.47, 1.82, 'metal_painted__4a4636', s=.95); lantern(m, c + .70, -1.47, 1.82, 'metal_painted__4a4636', s=.95)
    # sides
    for M, a, b, f, s in ((E, -1.1, 2.24, -X1, 1), (W, -2.24, 1.1, X0, -1)):
        S = [(s*q, .86, .58, .84) for q in (-.28, 1.32)]; O = [hole(*w) for w in S]; wall(m, a, b, .2, 2.4, f, joint, O, M); blocks(m, a, b, .56, 2.2, f, brick, O, (.30, .136), .028, .014, .012, seed=6 + s, M=M); m.box((a, f - .06, .15), (b, f + .02, .54), foot, .025, M=M); m.box((a, f - .07, 2.14), (b, f + .02, 2.26), 'planks__8a6a40', .02, M=M)
        for w in S: window(m, *w, f, 'plaster__e6d694', pale, M=M, bars=(2, 2), edge=.10, thin=.022)
    for s in (-1, 1):
        slope(m, s, c + s*2.14, 2.34, c, 4.08, -1.08, 2.22, roof, slab, slab, (.36, .33), seed=2 + s, verge=False, high=.06); g = [(c + s*2.18, -1.04, 2.33), (c + s*2.18, 2.18, 2.33)]; gutter(m, *(g if s > 0 else g[::-1]), 'metal_painted__9a6a48', .055)
    cap(m, (c, -1.06, 4.12), (c, 2.2, 4.12), 'plaster__dc4f16', .10, .30)
    m.box((1.02, 1.12, 2.9), (1.78, 1.88, 4.18), 'plaster__e2d58c', .03); m.box((.98, 1.08, 4.0), (1.82, 1.92, 4.10), frame, .02); sweep(m, soft(rect(1.02, 1.12, 1.78, 1.88), .03, 1, True), soft([(0, -.28), (.07, -.28), (.07, .0), (-.14, .0), (-.14, -.16)], .02, 2), pale, z=4.38); plate(m, rect(1.15, 1.25, 1.65, 1.75), 4.23, 'flat__1c1e26'); m.save(floor=.25)

def old_shop(n):      # dark stepped side walls, a patched roof that sags, a carved board
    m = Model(n); c = .5; stone = 'plaster__5f5747'; dots = ['plaster__4a4c38', 'plaster__7a5646']; grey = 'plaster__63646a'; brick = ['brick__a5803f', 'brick__94703a']; joint = 'plaster__6a5028'; roof = ['plaster__b64d22']*4 + ['plaster__d98038', 'plaster__9a3614', 'plaster__6c3416']; slab = 'planks__5a2c16'; wood = 'planks__b08848'; dark = 'plaster__5c4018'; WY = -.76
    S = [(1.74, 2.95), (1.08, 3.63), (.48, 4.32)]      # half widths round y = .43
    for M, s in ((E, 1), (W, -1)):
        x = s*.43; y = -2.95 if s > 0 else -1.95; q = Model('part'); steps_wall(q, x, S, y, y + .25, .2, stone, 'plaster__4c463b', cap_h=.13); q.bm.verts.ensure_lookup_table(); take(m, q, M)
        blocks(m, x - 1.72, x + 1.72, .62, 4.15, y + .004, dots, [(x - .22, 2.6, x + .22, 3.4)], (.30, .15), .02, .014, .012, seed=4 + s, M=M, skip=.82, shape=lambda u, z, x=x: abs(u - x) < (1.66 if z < 2.75 else 1.0 if z < 3.45 else .40))
        for k in (-.2, .2): m.box((x + k - .06, y - .012, 2.72), (x + k + .06, y + .02, 3.24), 'flat__1a1c20', 0, M=M); m.box((x + k - .09, y - .04, 2.66), (x + k + .09, y + .01, 2.73), 'plaster__6d6454', .012, M=M)
        m.box((x - 1.80, y - .05, .15), (x + 1.80, y + .30, .56), grey, .035, M=M)
    # front
    ws = [(-1.02, .86, .42, .88), (2.02, .86, .42, .88)]; O = [hole(*w) for w in ws] + [(-.10, 0, 1.10, 2.06)]; wall(m, -1.72, 2.72, .2, 2.3, WY, joint, O); blocks(m, -1.70, 2.70, .56, 2.12, WY, brick, O + [(-.36, 0, 1.36, 2.4, 0)], (.30, .13), .03, .014, .012, seed=3); m.box((-1.72, WY - .07, .15), (-.3, WY + .02, .56), grey, .03); m.box((1.3, WY - .07, .15), (2.72, WY + .02, .56), grey, .03)
    for w in ws: window(m, *w, WY, 'plaster__55575e', 'plaster__8a8a88', bars=(1, 2), edge=.10, out=.06, thin=.02)
    for x in (-.18, 1.18): m.box((x - .13, -1.14, .15), (x + .13, WY + .02, 2.06), 'planks__5c5c64', .03, turn=True); m.box((x - .16, -1.17, .15), (x + .16, WY, .5), grey, .025)
    m.box((-.32, -1.13, 1.98), (1.32, WY, 2.12), 'planks__5c5c64', .025); m.box((-.07, -1.18, .12), (1.07, -.5, .36), grey, .03); dark_inside(m, -.08, 1.08, .365, 2.05, -.8, .1); wall(m, -2.72, 1.72, .2, 2.2, -2.02, joint, M=N)
    # strings of ball lamps beside the door
    for x in (-.52, 1.52):
        m.tube([(x, WY - .02, 2.02), (x, WY - .16, 2.0), (x, WY - .16, .62)], .010, 'metal_painted__3a3c44', 5)
        for z in (1.76, 1.27, .80):
            for half_, col in ((0, 'metal_painted__d8262a'), (180, 'metal_painted__f2f2f4')):
                T = put(x, WY - .17, z, join(Matrix.Rotation(math.radians(-90 + half_), 4, 'Y'))); m.lathe([(.155, .012), (.150, .045), (.125, .09), (.08, .13), (.03, .15), (0, .153)], (0, 0, 0), col, 14, M=T)
            m.cyl((x - .016, WY - .17, z), (x + .016, WY - .17, z), .148, 'metal_painted__3a3c44', 16, .004); disc(m, (x, WY - .305, z), .045, .03, 'metal_painted__f2f2f4', 12)
    # roof: two slopes, each of two pieces, because the ridge hangs through
    xs = [(-1.70, 3.90), (.5, 3.70), (2.70, 3.90)]; ry = .43
    for (xa, za), (xb, zb), k in ((xs[0], xs[1], 1), (xs[1], xs[2], 2)):
        for y0, z0, flip in ((-1.17, 2.12, 0), (2.03, 2.12, 1)):
            A = [V((xa, y0, z0)), V((xb, y0, z0)), V((xb, ry, zb)), V((xa, ry, za))]; A = [A[1], A[0], A[3], A[2]] if flip else A; m.quad([p - V((0, 0, .02)) for p in A], slab); tiles(m, *A, roof, (.30, .30), .05, seed=k + 5*flip, vary=.2)
        cap(m, (xa, ry, za + .03), (xb, ry, zb + .03), 'plaster__a8441c', .095, .30)
    m.box((-1.72, -1.16, 1.98), (2.72, -1.08, 2.12), slab, .015); m.box((-1.70, -1.15, 2.03), (2.70, 0, 2.07), slab, 0)
    # the board, hung a little askew on two props
    T = put(.51, -1.06, 2.90, Matrix.Rotation(math.radians(-3), 4, 'X') @ Matrix.Rotation(math.radians(.6), 4, 'Y')); 
    for i in range(4): m.box((-1.28, -.045, .06 + i*.255), (1.28, .05, .30 + i*.255), wood, .014, M=T)
    for a, b in (((-1.34, 0), (1.34, .09)), ((-1.34, 1.01), (1.34, 1.10)), ((-1.34, 0), (-1.25, 1.10)), ((1.25, 0), (1.34, 1.10))): m.box((a[0], -.085, a[1]), (b[0], .07, b[1]), 'planks__94703a', .02, M=T)
    for s in (4, 184): ring(m, (0, -.045, .55), .17, .39, .035, dark, 18, T, s, 172)
    disc(m, (0, -.045, .55), .10, .04, dark, 16, T)
    for x, a in ((-.40, 14), (1.42, -10)): m.box((-.07, -.05, 0), (.07, .05, .62), wood, .015, M=put(x, -.93, 2.42, Matrix.Rotation(math.radians(a), 4, 'Y')), turn=True)
    m.save(floor=.25)
def take(m, part, M=None):
    """Puts all of another model into m."""
    for k, name in enumerate(part.mats):
        bm = bmesh.new(); new = {}
        for f in part.bm.faces:
            if f.material_index != k: continue
            for v in f.verts:
                if v not in new: new[v] = bm.verts.new(v.co)
            bm.faces.new([new[v] for v in f.verts])
        m.add(bm, name, M=M)
    part.bm.free()

def bell_tower(n):
    m = Model(n); r = random.Random(7); cream = 'plaster__ead9c8'; white = 'plaster__f3ebe4'; mauve = 'plaster__c4aea6'; purple = ['plaster__7a6cd2', 'plaster__8c7ee2']; deep = 'plaster__54489c'; iron = 'metal_painted__5a5c64'; hole_ = 'flat__23252e'; cy = -.34
    # the bed: brick border, stone edge, grass
    B = rect(-4.08, -3.53, 4.08, 3.48); m.box((-4.02, -3.47, .15), (4.02, 3.42, .62), 'plaster__6b4a3c', .01)
    for M, a, b, f in ((None, -4.05, 4.05, -3.50), (E, -3.5, 3.45, -4.05), (W, -3.45, 3.5, -4.05)): blocks(m, a, b, .22, .62, f, ['brick__b27a5e', 'brick__a06a52'], (), (.42, .2), .035, .02, .014, seed=2, M=M)
    sweep(m, soft(B, .06, 2, True), soft([(-.06, .58), (.05, .58), (.05, .74), (-.20, .74), (-.20, .66)], .025, 2), 'plaster__a89a90'); G = soft(rect(-3.86, -3.32, 3.86, 3.28), .35, 4, True)
    sweep(m, G, soft([(0, .60), (-.02, .85), (-.22, 1.06), (-.6, 1.12), (-1.2, 1.13)], [0, .05, .1, .1, 0], 2), 'grass'); plate(m, rect(-2.72, -2.2, 2.72, 2.15), 1.128, 'grass')
    # foot of round stones
    x, y0, y1 = 1.70, cy - 1.36, cy + 1.36; plain(m, lambda: m.box((-x, y0, 1.0), (x, y1, 5.0), cream, .03))
    for M, a, b, f in ((None, -x, x, y0), (E, y0, y1, -x), (W, -y1, -y0, -x)): blocks(m, a - .06, b + .06, 1.1, 2.34, f - .05, ['plaster__b9a49c', 'plaster__c9b6ae'], (), (.62, .31), .06, .03, .05, seed=5, M=M, odd=.05)
    m.box((-x - .06, y0 - .06, 1.0), (x + .06, y1 + .06, 2.33), 'plaster__8f7d78', .02); sweep(m, rect(-x, y0, x, y1), soft([(-.02, 2.32), (.13, 2.32), (.13, 2.42), (.05, 2.50), (-.02, 2.50)], .02, 2), white)
    # the shaft: corner strips, a sunk field on each side, the round hatch, two small windows
    for sx in (-1, 1):
        for y in (y0, y1): m.box((sx*x - .16, y - .16*(y < 0) - .02, 2.45), (sx*x + .16, y + .16*(y > 0) + .02, 4.98), white, .03); m.box((sx*x - .19, y - .19, 2.45), (sx*x + .19, y + .19, 2.62), white, .025)
    for M, f, w in ((None, y0, x), (E, -x, None), (W, -x, None)):
        a, b = (-x, x) if w else (y0, y1) if M is E else (-y1, -y0)
        for u, v, z0, z1 in ((a + .28, a + .36, 2.62, 4.86), (b - .36, b - .28, 2.62, 4.86), (a + .28, b - .28, 4.78, 4.86), (a + .28, b - .28, 2.56, 2.64)): m.box((u, f - .05, z0), (v, f + .01, z1), white, .015, M=M)
        for s in (-1, 1): q = (a + b)/2 + s*((b - a)/2 - .92); m.box((q - .22, f - .05, 2.86), (q + .22, f + .01, 3.34), white, .02, M=M); m.box((q - .15, f - .055, 2.95), (q + .15, f, 3.27), hole_, 0, M=M); m.box((q - .26, f - .10, 2.80), (q + .26, f, 2.88), mauve, .015, M=M)
    disc(m, (0, y0, 4.12), .64, .06, iron, 32); ring(m, (0, y0 - .02, 4.12), .58, .74, .14, 'metal_painted__43454d', 32)
    for z, w in ((-.30, .32), (0, .46), (.30, .32)):
        for s in ((-1, 1) if z else (0,)): m.box((s*.20 - (w/2 if not s else .15), y0 - .12, 4.12 + z - .07), (s*.20 + (w/2 if not s else .15), y0 - .05, 4.12 + z + .07), 'metal_painted__3b3d45', .02)
    sweep(m, soft(rect(-x, y0, x, y1), .02, 1, True), soft([(-.02, -.30), (.06, -.30), (.06, -.18), (.16, -.12), (.16, .02), (-.05, .06), (-.5, .06)], .025, 2), white, z=5.20); sweep(m, rect(-x, y0, x, y1), [(.02, -.40), (.07, -.40), (.07, -.30), (.02, -.30)], mauve, z=5.20); plate(m, rect(-1.3, cy - 1.0, 1.3, cy + 1.0), 5.262, mauve)
    # belfry: four piers, an arch on every side, the bell
    bx, by = 1.40, 1.16
    for sx in (-1, 1):
        for sy in (-1, 1): X, Y = sorted((sx*bx, sx*(bx - .34))), sorted((cy + sy*by, cy + sy*(by - .30))); m.box((X[0], Y[0], 5.24), (X[1], Y[1], 6.9), cream, .03); m.box((X[0] - .05, Y[0] - .05, 5.24), (X[1] + .05, Y[1] + .05, 5.40), 'metal_painted__6c6e76', .02)
    for M, half, f in ((None, bx, cy - by), (N, bx, -(cy + by)), (E, by, -bx), (W, by, -bx)):
        o = 0 if M in (None, N) else cy if M is E else -cy; i = half - .34; k = 12; bm = bmesh.new(); L = [(o - i*math.cos(math.pi*t/k), 5.95 + .72*math.sin(math.pi*t/k)) for t in range(k + 1)]; rows = [[bm.verts.new((p[0], yy, zz)) for p, zz in ((p, p[1] if low else 6.92) for p in L)] for yy, low in ((f + .26, 1), (f, 1), (f, 0))]
        for A, C in zip(rows, rows[1:]):
            for j in range(k): bm.faces.new((A[j], A[j+1], C[j+1], C[j]))
        m.add(bm, cream, M=M)
        for (a, b), (p, q) in zip(zip(L, L[1:]), zip([(o + (u - o)*1.09, 5.95 + (w - 5.95)*1.11) for u, w in L], [(o + (u - o)*1.09, 5.95 + (w - 5.95)*1.11) for u, w in L][1:])): hull(m, [(u, yy, w) for u, w in (a, b, p, q) for yy in (f - .04, f + .02)], white, 0, M=M)
    m.box((-1.15, cy - .06, 6.70), (1.15, cy + .06, 6.84), 'planks__6b4a30', .02); m.lathe([(.0, 5.62), (.10, 5.60), (.90, 5.60), (.97, 5.56), (1.0, 5.60), (.96, 5.68), (.80, 5.84), (.68, 6.10), (.60, 6.34), (.46, 6.54), (.20, 6.64), (.10, 6.72)], (0, cy, 0), iron, 28); m.lathe([(.815, 5.80), (.835, 5.83), (.80, 5.88)], (0, cy, 0), 'metal_painted__7c7e86', 28); m.ball((0, cy, 5.50), .13, 'metal_painted__43454d', n=2)
    # roof
    ex, ey, ez, top = 1.64, 1.40, 7.02, 8.12; m.box((-ex, cy - ey, 6.84), (ex, cy + ey, 6.98), deep, .03); P = [V((-ex - .06, cy - ey - .06, ez)), V((ex + .06, cy - ey - .06, ez)), V((ex + .06, cy + ey + .06, ez)), V((-ex - .06, cy + ey + .06, ez))]; T = V((0, cy, top)); sweep(m, rect(-ex, cy - ey, ex, cy + ey), soft([(-.02, 6.92), (.07, 6.92), (.07, 7.03), (-.1, 7.06)], .02, 2), deep)
    for i in range(4): a, b = P[i], P[(i+1) % 4]; m.quad([a, b, T], deep); tiles(m, a, b, T, T, purple, (.36, .30), .055, seed=i)
    for p in P: cap(m, p + V((0, 0, .06)), T + V((0, 0, .06)), deep, .08, .27)
    m.lathe([(.14, 0), (.11, .06), (.05, .10), (.09, .18), (.05, .26), (0, .34)], (0, cy, top + .04), deep, 10)
    # ivy on the foot
    S = []
    for M, w, f in ((None, x, y0 - .10), (E, 1.36, -x - .10), (W, 1.36, -x - .10)):
        M = M or Matrix(); o = 0 if M == Matrix() else cy if M is E else -cy
        for k in range(5):
            u = o + (-w + .15 + (2*w - .3)*k/4) + r.uniform(-.1, .1); h = r.uniform(.8, 1.7) if k in (0, 4) else r.uniform(.4, 1.1); L = [M @ V((u + .10*math.sin(t*5 + k), f - .02, 1.1 + h*t)) for t in [i/8 for i in range(9)]]; m.tube(L, .018, 'flat__4a7a30', 5)
            for i in range(int(h*14)): t = r.random(); p = M @ V((u + .10*math.sin(t*5 + k) + r.uniform(-.11, .11), f - .03, 1.15 + h*t)); S.append((p, M.to_3x3() @ V((r.uniform(-.5, .5), -1, .2)), .25 + .5*t))
    leaves(m, S, .15, .15, .5, seed=3, high=99)
    # lavender in rows, leaning a little as the old ones did
    from foliage import blade, finish
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('u'); bent = {}; spikes = bmesh.new(); uv2 = spikes.loops.layers.uv.new('u')
    for j, y in enumerate((-2.95, -2.55, -2.15, -1.15, -.4, .4, 1.15, 1.85, 2.45, 2.95)):
        for i in range(10):
            px = -3.4 + i*.755 + (.3 if j % 2 else 0) + r.uniform(-.07, .07); py = y + r.uniform(-.07, .07)
            if px > 3.55 or (abs(px) < 2.15 and -2.1 < py < 1.5): continue
            for k in range(4): blade(bm, uv, V((px, py, 1.08)), k*1.57 + r.random(), r.uniform(.32, .48), .07, .16, r.uniform(.12, .35), bent, 2)
            for k in range(3):
                a = k*2.1 + r.random(); q = V((px + math.cos(a)*.06, py + math.sin(a)*.06, 1.1)); d = V((.20 + math.cos(a)*.16, math.sin(a)*.16 - .04, 1)).normalized(); h = r.uniform(.42, .60); s1 = d.orthogonal().normalized(); s2 = d.cross(s1); rows = []
                for t, rad in ((0, .012), (.08, .085), (.22, .105), (.30, .078), (.42, .095), (.56, .06), (.74, .0)):
                    p = q + d*(h + t*.85); rows.append([spikes.verts.new(p + (s1*math.cos(w) + s2*math.sin(w))*rad*(1.18 if (z % 2) else .86)) for z, w in ((z, 2*math.pi*z/6 + t*4) for z in range(6))] if rad else [spikes.verts.new(p)])
                for A, C in zip(rows, rows[1:]):
                    for z in range(6): spikes.faces.new((A[z], A[(z+1) % 6], C[(z+1) % 6], C[z]) if len(C) > 1 else (A[z], A[(z+1) % 6], C[0]))
                m.tube([q, q + d*h], .010, 'flat__4f8a4c', 4)
    finish(m, bm, bent, 'grass_ramp', 99); m.add(spikes, 'plaster__b07af4', smooth=True); m.save(floor=.25)

def van(m, body, light, glass, M=None, trim='metal_painted__53555c', lamp='glass__d6ecff'):
    """A small truck, looking south; the cab in front, an open bed behind."""
    dark = 'metal_painted__3c3e46'; tyre = 'plaster__3a3c42'; k = dict(M=M)
    hull(m, [(s*x, y, z) for s in (-1, 1) for x, y, z in ((1.30, -1.12, .48), (1.12, -1.40, .48), (1.30, .08, .48), (1.31, -1.10, 1.02), (1.12, -1.40, 1.02), (1.31, .08, 1.02), (1.22, -1.05, 1.62), (1.08, -1.20, 1.60), (1.22, .08, 1.62), (1.28, -1.10, 1.35), (1.10, -1.36, 1.35))], body, .05, segments=2, **k)
    hull(m, [(s*x, y, z) for s in (-1, 1) for x, y, z in ((1.20, -1.06, 1.60), (1.20, .08, 1.60), (.97, -.58, 2.20), (.97, .08, 2.20))], body, .06, segments=2, **k); m.box((-.86, -.50, 2.17), (.86, .02, 2.25), light, .035, **k)
    # windscreen and side panes, a little sunk behind a rubber edge
    d = V((0, .48, .60)).normalized(); nrm = V((0, -.60, .48)).normalized()
    for w0, w1, a, b, o, c, bev in ((1.04, .86, .06, .70, .018, dark, .012), (.97, .80, .115, .645, .030, glass, .006)): hull(m, [V((s*w, -1.06, 1.60)) + d*t + nrm*e for s in (-1, 1) for w, t in ((w0, a), (w1, b)) for e in (o, -.02)], c, bev, segments=1, **k)
    for s in (-1, 1):
        for g, o, c in ((0, .012, dark), (.045, .022, glass)):
            q = [(-.88 + g*1.5, 1.68 + g), (-.10 - g, 1.68 + g), (-.10 - g, 2.12 - g), (-.50 + g*.6, 2.12 - g)]; hull(m, [(s*(1.20 - (z - 1.60)*.383 + e), y, z) for y, z in q for e in (o, -.03)], c, .005, segments=1, **k)
        m.box((s*1.28, -.36, 1.38), (s*1.325, -.14, 1.45), trim, .012, **k)
        m.tube([(s*1.22, -.98, 1.70), (s*1.40, -1.06, 1.74)], .018, dark, 6, **k); m.box((s*1.38, -1.10, 1.62), (s*1.50, -1.03, 1.90), dark, .02, **k)
        # lamps
        m.box((s*.66 - .02*s, -1.425, 1.06), (s*1.12, -1.34, 1.40), trim, .025, **k); m.box((s*.70, -1.445, 1.10), (s*1.08, -1.36, 1.36), lamp, .025, **k); m.box((s*.78, -1.445, .82), (s*1.03, -1.38, .93), 'metal_painted__f09a22', .015, **k)
        # wheels
        for y in (-.70, 1.10):
            m.cyl((s*1.10, y, .55), (s*1.36, y, .55), .33, tyre, 20, .05, **k); m.cyl((s*1.33, y, .55), (s*1.385, y, .55), .19, 'metal_painted__c9ced6', 14, .02, **k); m.cyl((s*1.37, y, .55), (s*1.40, y, .55), .07, trim, 10, .01, **k)
            A = [(s*1.33, y + .43*math.cos(t), .55 + .43*math.sin(t)) for t in [math.pi*i/8 for i in range(9)]]; m.tube(A, .035, trim, 6, **k)
    m.box((-1.14, -1.425, .80), (1.14, -1.36, 1.02), dark, .02, **k); m.box((-1.24, -1.44, .42), (1.24, -1.24, .60), trim, .04, **k); m.box((-1.24, -1.435, .60), (1.24, -1.30, .78), light, .03, **k); m.box((-.20, -1.47, .52), (.20, -1.40, .72), 'metal_painted__f09a22', .012, **k); m.box((-.60, -1.418, 1.10), (.60, -1.36, 1.38), light, .02, **k)
    # chassis and bed
    m.box((-1.0, -1.2, .38), (1.0, 1.42, .60), trim, .03, **k); m.box((-1.30, .14, .86), (1.30, 1.48, .98), body, .02, **k)
    for a, b in (((-1.34, .14), (-1.24, 1.49)), ((1.24, .14), (1.34, 1.49)), ((-1.34, 1.39), (1.34, 1.49)), ((-1.34, .12), (1.34, .20))): m.box((*a, .62 if a[1] < 1 and abs(b[0] - a[0]) < .2 else .80), (*b, 1.25), body, .025, **k)
    for i in range(7): m.box((-1.16 + i*.336, .22, .97), (-.86 + i*.336 - .02, 1.38, 1.005), light, .01, **k)
    for s in (-1, 1):
        for y in (.45, .98): m.box((s*1.335, y - .03, .82), (s*1.36, y + .03, 1.22), light, .01, **k)
        m.box((s*1.0, .16, 1.62), (s*1.10, .20, 1.25), trim, .01, **k)
def truck(n): m = Model(n); van(m, 'metal_painted__ded5b2', 'metal_painted__f4ecc8', 'glass__6f88b4'); m.save(floor=.25)

def garage(open_):
    def make(n):
        m = Model(n); beige = ['planks__cdbd97', 'planks__c2b18b']; dark = 'planks__988a6e'; grey = 'metal_painted__9b9da2'; pale = 'metal_painted__b4b6ba'; low = 'plaster__77797e'; red = 'metal_painted__cf4822'; deep = 'metal_painted__b03c20'; Y0, Y1 = -1.25, 2.46; X = 2.02; top = lambda x: 3.88 - abs(x)*.37
        door = [(-1.20, 0, 1.20, 2.42)]; wall(m, -X, X, .2, 3.0, Y0, dark, door); wall(m, -1.6, 1.6, 3.0, 3.18, Y0, dark); boards(m, -X + .13, X - .13, .60, 3.66, Y0, beige, [(-1.30, 0, 1.30, 2.56, 0)], .18, .035, seed=2, shape=lambda z: (-(3.66 - z)/.37, (3.66 - z)/.37))
        for M, a, b, f in ((E, Y0, Y1, -X), (W, -Y1, -Y0, -X)): wall(m, a, b, .2, 3.05, f, dark, M=M); boards(m, a + .12, b - .12, .60, 3.0, f, beige, (), .18, .035, seed=5, M=M); mid = (a + b)/2; m.box((mid - .10, f - .07, .5), (mid + .10, f + .02, 3.02), dark, .02, M=M, turn=True); m.box((a, f - .06, .15), (b, f + .02, .56), low, .03, M=M)
        wall(m, -X, X, .2, 3.1, -Y1, dark, M=N)
        for x in (-X, X):
            for y in (Y0, Y1): m.box((x - .11, y - .10, .5), (x + .11, y + .10, 3.10), dark, .025, turn=True); m.box((x - .15, y - .14, .15), (x + .15, y + .14, .60), low, .03)
        for s in (-1, 1): m.box((s*1.28, Y0 - .08, .15), (s*2.0, Y0 + .02, .56), low, .03)
        # door frame, its box for the shutter
        for s in (-1, 1): m.box((s*1.08, Y0 - .18, .15), (s*1.27, Y0 + .25, 2.34), pale, .025); m.box((s*1.06, Y0 - .21, .15), (s*1.30, Y0 + .25, .36), grey, .02)
        m.box((-1.32, Y0 - .28, 2.24), (1.32, Y0 + .25, 2.52), pale, .05); m.box((-1.36, Y0 - .31, 2.48), (1.36, Y0, 2.56), grey, .02)
        if not open_:
            for i in range(9): z = .26 + i*.226; m.box((-1.09, Y0 - .02, z), (1.09, Y0 + .06, z + .215), grey, .028, segments=2)
            m.box((-1.09, Y0 - .06, .20), (1.09, Y0 + .06, .30), 'metal_painted__6f7177', .02)
            for x in (-.42, .42): m.box((x - .13, Y0 - .05, .56), (x + .13, Y0 - .01, .66), 'metal_painted__55575d', .015)
        else:
            for i in range(2): m.box((-1.09, Y0 + .02, 2.10 + i*.1), (1.09, Y0 + .08, 2.19 + i*.1), grey, .02)
            dark_inside(m, -1.16, 1.16, .30, 2.42, Y0 + .1, 1.95, 'plaster__6f7076', 'plaster__4a4640'); m.box((-1.0, Y0 - .14, .14), (1.0, Y0 + .2, .31), low, .02); van(m, 'metal_painted__35688c', 'metal_painted__4f97c8', 'glass__34466e', put(0, -.10, .02, Matrix.Diagonal((.70, .72, .80, 1))), lamp='glass__a8b8ff')
        lantern(m, 0, Y0 - .02, 2.98, 'metal_painted__55575d', s=1.1)
        # tin roof with standing seams
        for s in (-1, 1):
            a, b = (s*2.26, top(2.26)), (0, top(0)); m.prism([(a[0], a[1]), (a[0], a[1] - .06), (b[0], b[1] - .06), b], -1.50, 2.62, red, .015); m.prism([(a[0], a[1] - .05), (a[0], a[1] - .22), (b[0], b[1] - .22), (b[0], b[1] - .05)], -1.47, -1.40, dark, .015); m.prism([(a[0], a[1] - .05), (a[0], a[1] - .22), (b[0], b[1] - .22), (b[0], b[1] - .05)], 2.52, 2.59, dark, .015)
            for i in range(17): y = -1.46 + i*.2525; m.cyl((a[0]*1.005, y, a[1] + .012), (b[0] + s*.05, y, b[1] - .005), .045 if i % 2 == 0 else .024, deep if i % 2 == 0 else red, 8, .01)
            m.box((s*2.10, -1.44, top(2.2) - .20), (s*2.24, 2.56, top(2.2) - .08), dark, .015); g = [(s*2.31, -1.48, top(2.26) - .02), (s*2.31, 2.6, top(2.26) - .02)]; gutter(m, *(g if s > 0 else g[::-1]), grey, .055)
        m.prism(soft([(-.24, top(.24) + .0), (.24, top(.24) + .0), (.24, top(.24) + .06), (0, top(0) + .09), (-.24, top(.24) + .06)], .02, 1, True), -1.54, 2.66, deep, .015); m.save(floor=.25)
    return make

def farm(n):      # a long barn with a red board roof, a round tower, a shed
    m = Model(n); ochre = 'plaster__f0cd84'; patch = 'plaster__caa866'; beam = 'planks__7e5e36'; plank = ['planks__93743f', 'planks__84683a']; pale = 'planks__b0915a'; red = ['planks__f2573c', 'planks__e64a30']; deep = 'planks__b52a1e'; stones = ['plaster__f3d79c', 'plaster__e4c184']; hole_ = 'flat__2b2622'
    X0, X1, Y0, Y1 = -4.62, .72, -.72, 3.12; mid = (Y0 + Y1)/2
    w = (-2.52, .62, 1.05, .74); plain(m, lambda: wall(m, X0, X1, .2, 2.0, Y0, ochre, [hole(*w)])); r = random.Random(5)
    for i in range(16):
        x, z = r.uniform(X0 + .3, X1 - .3), r.uniform(.68, 1.5)
        if abs(x - w[0]) < .85: continue
        k = r.randint(5, 7); q = [(x + r.uniform(.10, .30)*math.cos(2*math.pi*j/k), z + r.uniform(.05, .13)*math.sin(2*math.pi*j/k)) for j in range(k)]; m.prism(q, Y0 - .014, Y0 + .01, patch, .006)
    for M, a, b, f in ((E, Y0, Y1, -X1), (W, -Y1, -Y0, X0)): boards(m, a, b, .5, 3.0, f, plank, (), .3, .035, M=M, seed=3, shape=lambda z, a=a, b=b: (a, b) if z < 2.0 else ((a + b)/2 - (3.25 - z)*1.55, (a + b)/2 + (3.25 - z)*1.55)); wall(m, a, b, .2, 2.1, f, 'planks__5c4526', M=M); wall(m, a + .5, b - .5, 2.1, 2.7, f, 'planks__5c4526', M=M)
    wall(m, -X1, -X0, .2, 2.0, -Y1, ochre, M=N)
    # west gable: a big two-leaved door
    for s in (-1, 1): m.box((-mid + s*.04, X0 - .07, .56), (-mid + s*.72, X0, 1.96), pale, .02, M=W, turn=True); m.box((-mid + s*.10, X0 - .10, 1.18), (-mid + s*.66, X0 - .05, 1.30), beam, .012, M=W)
    for x in (X0, -1.86, X1): m.box((x - .13, Y0 - .10, .5), (x + .13, Y0 + .06, 2.0), beam, .025, turn=True)
    m.box((X0 - .1, Y0 - .08, 1.72), (X1 + .1, Y0 + .02, 1.92), pale, .02)
    for x in (X0 + .13, -1.99, -1.73, X1 - .13): s = 1 if x in (X0 + .13, -1.73) else -1; m.prism([(x, 1.40), (x, 1.72), (x + s*.32, 1.72)], Y0 - .06, Y0 + .0, beam, .012)
    # barred opening
    x0, z0, x1, z1 = hole(*w); m.quad([(x0, Y0 + .16, z0), (x1, Y0 + .16, z0), (x1, Y0 + .16, z1), (x0, Y0 + .16, z1)], hole_)
    for a, b in (((x0 - .16, z0 - .12), (x1 + .16, z0)), ((x0 - .16, z1), (x1 + .16, z1 + .12)), ((x0 - .10, z0), (x0, z1)), ((x1, z0), (x1 + .10, z1))): m.box((a[0], Y0 - .09, a[1]), (b[0], Y0 + .16, b[1]), beam, .02)
    for i in range(1, 5): x = x0 + (x1 - x0)*i/5; m.box((x - .035, Y0 - .04, z0), (x + .035, Y0 + .03, z1), beam, .012, turn=True)
    # a floor of planks round it
    m.box((X0 - .22, Y0 - .28, .15), (X1 + .22, Y1 + .28, .44), 'planks__8a6a3c', .03); m.box((X0 - .24, Y0 - .30, .42), (X1 + .24, Y1 + .30, .54), pale, .025)
    # the roof: steep below, flat above, broad lapped boards
    Q = [(-1.0, 1.86), (-.52, 2.80), (mid, 3.26)]
    for M, off in ((None, 0), (N, 2*mid)):
        for (ya, za), (yb, zb), k in ((Q[0], Q[1], 4), (Q[1], Q[2], 5)):
            T, L = incline(0, ya, za, yb, zb); T = T if M is None else put(-1.95*2 + .0, 2*mid, 0, N) @ T; boards(m, -4.86, .96, 0, L, 0, red, (), L/k, .05, seed=k, M=T, length=2.6)
    P = [(-1.0, 1.84), (-.52, 2.76), (mid, 3.22), (2*mid + .52, 2.76), (2*mid + 1.0, 1.84)]
    for x in (-4.84, .94): m.prism(P + [(b, z - .17) for b, z in P[::-1]], x - .04, x + .04, deep, .012, axis='x')
    m.prism([(b, z - .01) for b, z in P] + [(b, z - .05) for b, z in P[::-1]], -4.80, .90, 'planks__7a2418', 0, axis='x'); m.box((-4.88, mid - .13, 3.20), (.98, mid + .13, 3.32), deep, .03)
    chx, chy = -3.55, 1.27; m.box((chx - .33, chy - .33, 2.9), (chx + .33, chy + .33, 3.74), 'plaster__f0cd84', .03); sweep(m, soft(rect(chx - .33, chy - .33, chx + .33, chy + .33), .03, 1, True), soft([(-.0, -.32), (.08, -.32), (.08, 0), (-.16, 0), (-.16, -.16)], .025, 2), stones[0], z=3.96); m.box((chx - .37, chy - .37, 3.56), (chx + .37, chy + .37, 3.64), patch, .015); plate(m, rect(chx - .18, chy - .18, chx + .18, chy + .18), 3.82, hole_)
    # the tower
    tx, ty, R = 2.55, .25, 1.33; plain(m, lambda: m.lathe([(R + .02, .2), (R + .02, 1.1), (R, 1.12), (R - .02, 3.9)], (tx, ty, 0), ochre, 32))
    for z0, h, w_, d in ((.18, .30, .62, .11), (.49, .30, .62, .10), (.80, .28, .62, .09)):
        for i in range(14):
            a = 2*math.pi*(i + (.5 if z0 == .49 else 0))/14; 
            if math.sin(a) > .75: continue
            hull(m, [(tx + q*math.cos(a + t), ty + q*math.sin(a + t), z) for t in (-.21, .0, .21) for q in (R - .05, R + d) for z in (z0 + .01, z0 + h)], stones[i % 2], .035)
    for i in range(34):
        a = r.uniform(math.pi*.95, 2.15*math.pi); z = 1.32 + r.randint(0, 12)*.185; da = .10
        if abs(a - 1.5*math.pi) < .36 and z > 1.9: continue
        hull(m, [(tx + q*math.cos(a + t), ty + q*math.sin(a + t), zz) for t in (-da, 0, da) for q in (R - .06, R + .025) for zz in (z, z + .16)], patch, .015, segments=1)
    prof = [(1.30, 3.62), (1.50, 3.76)]; z, q = 3.78, 1.52
    for i in range(5): prof += [(q, z), (q + .012, z + .05), (q - .075, z + .31)]; z += .31; q -= .125
    prof += [(q, z), (q + .012, z + .05), (.50, z + .24), (.50, z + .25), (.50, z + .29), (.0, z + .43)]; m.lathe(prof, (tx, ty, 0), red[0], 28); m.lathe([(1.50, 3.70), (1.55, 3.70), (1.555, 3.78), (1.50, 3.80)], (tx, ty, 0), deep, 28); m.lathe([(.10, 0), (.07, .06), (.10, .12), (0, .2)], (tx, ty, z + .40), deep, 10)
    # dormer and ladder
    f = -1.34; m.box((tx - .46, f, 3.72), (tx + .46, -.3, 4.32), ochre, .02); m.prism([(tx - .46, 4.28), (tx + .46, 4.28), (tx, 4.62)], f, -.3, ochre, .01); window(m, tx, 3.98, .42, .40, f - .02, 'planks__8a6a3c', beam, 'glass__3b3a40', bars=(2, 2), edge=.055, out=.03, deep=.01); m.box((tx - .5, f - .05, 3.66), (tx + .5, f + .1, 3.76), pale, .02)
    for s in (-1, 1): slope_ = [(tx + s*.62, 4.30), (tx + s*.62, 4.22), (tx, 4.66), (tx, 4.76)]; m.prism(slope_, -1.46, -.35, red[0], .02); m.prism([(tx + s*.60, 4.24), (tx + s*.60, 4.14), (tx, 4.56), (tx, 4.68)], -1.42, -1.35, deep, .012)
    for s in (-1, 1): m.box((tx + s*.27 - .035, ty - R - .13, 1.95), (tx + s*.27 + .035, ty - R - .06, 3.72), beam, .014, turn=True)
    for i in range(8): z = 2.10 + i*.21; m.cyl((tx - .27, ty - R - .095, z), (tx + .27, ty - R - .095, z), .026, beam, 8, .006)
    # the shed on the east side
    sx0, sx1, sy0, sy1 = 3.55, 4.72, -.30, .80
    for M, a, b, g, hi in ((None, sx0, sx1, sy0, 3.2), (E, sy0, sy1, -sx1, 3.1), (N, -sx1, -sx0, -sy1, 3.2)):
        k = max(3, round((b - a)/.24))
        for i in range(k): u = a + (b - a)*i/k; m.box((u + .008, g - .035, .3), (u + (b - a)/k - .008, g + .05, hi + (.18 if M is None and u < 4.1 else 0)), plank[i % 2], .014, M=M, turn=True)
        m.box((a, g - .06, .15), (b, g + .03, .52), beam, .02, M=M); m.box((a, g - .06, 2.72), (b, g, 2.84), beam, .015, M=M)
    T = join(put(0, .26, 0, E), *incline(0, -5.02, 3.22, -3.60, 4.02)[:1]); boards(m, -.78, .78, 0, 1.63, 0, red, (), .30, .05, seed=2, M=T)
    for y in (-.52, 1.04): m.prism([(3.60, 4.0), (5.02, 3.20), (5.02, 3.06), (3.60, 3.86)], y - .035, y + .035, deep, .012)
    m.prism([(3.60, 3.98), (5.0, 3.19), (5.0, 3.15), (3.60, 3.94)], -.5, 1.02, 'planks__7a2418', 0); m.save(floor=.25)

def blue_door(n):
    m = Model(n); door_leaf(m, -1.05, .05, .39, 2.04, 'planks__3f74c0', 'planks__3565ac', 'metal_painted__f4dc6a', ((0, 1),), stile=.10)
    for s in (-1, 1):
        for i in range(4): x = -.93 + i*.217; m.box((x, s*.02, .52), (x + .208, s*.055, 1.92), 'planks__3f74c0', .012, turn=True)
    m.save(floor=.3, ao=.7)

A = aspertia; brown = ('rock_grey__c08a62', 'rock_grey__f0a070'); sea = ('rock_grey__8f948c', 'rock_grey__d8e4da')
MAKERS = dict(o53_308=yellow_house, o53_309=old_shop, o53_310=bell_tower, o53_311=garage(False), o53_400=garage(True), o53_312=farm, o53_134=truck, o53_259=blue_door, o53_0=A.center, o53_1=A.gate, o53_93=A.center_door, o53_69=A.hedge, o53_153=A.stone_sign, o53_156=A.bin_, o53_151=A.board_sign('green'), o53_152=A.board_sign('glass'), o53_154=A.board_sign('wood'),
    o53_258=A.rock(1.0, 1.0, .66, 0, *brown, seed=2), o53_21=A.rock(2.0, 1.5, 1.66, -.25, *brown, seed=3), o53_55=A.rock(1.0, 1.0, .66, 0, *sea, seed=5), o53_54=A.rock(2.0, 1.5, 1.66, -.25, *sea, seed=6))
if __name__ == '__main__': main(MAKERS)
