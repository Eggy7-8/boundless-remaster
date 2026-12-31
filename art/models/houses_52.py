"""Aspertia City: houses, Pokemon Center, Gym, gate, signs and small things. bash convert/blend.sh art/models/houses_52.py [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from house_parts import *

def town_house(n):      # tan stone, green coping, balcony over the door
    m = Model(n); X0, X1, Y0, Y1 = -1.84, 2.84, -1.35, 2.62; c = .5; stone = ['plaster__ecd3a0', 'plaster__f2dfb0']; joint = 'plaster__b8946a'; corner = ['plaster__b9843a', 'plaster__c8a566']; wood = 'planks__8a5a2c'; ochre = 'plaster__b87f38'; cream = 'plaster__d8d0b8'; green = 'metal_painted__2f9c74'; grey = 'plaster__9c9e92'; dark = 'plaster__6c6d66'
    front = [(-.93, .98, .52, 1.26), (1.93, .98, .52, 1.26), (-.93, 3.2, .52, 1.26), (1.93, 3.2, .52, 1.26), (c, 3.06, .62, 1.42)]; H = [hole(*w) for w in front] + [(-.12, 0, 1.12, 2.62)]
    wall(m, X0, X1, .2, 4.9, Y0, joint, H); blocks(m, X0, X1, .5, 4.78, Y0, stone, H + quoin_holes(X0, X1, .5, 4.78, True, .305), (.50, .305), seed=3)
    side = [(q, z, .42, 1.06) for z in (1.1, 3.3) for q in (-.17, .75, 1.67)]
    for M, a, b, f, s in ((E, Y0, Y1, -X1, 1), (W, -Y1, -Y0, X0, -1)):
        S = [(s*q, z, w, h) for q, z, w, h in side]; O = [hole(*w) for w in S]; wall(m, a, b, .2, 4.9, f, joint, O, M); blocks(m, a, b, .5, 4.78, f, stone, O + quoin_holes(a, b, .5, 4.78, False, .305), (.50, .305), seed=5 + s, M=M)
        for q, z, w, h in S: window(m, q, z, w, h, f, ochre, cream, M=M, edge=.07, bars=(1, 2), out=.055)
    wall(m, -X1, -X0, .2, 4.9, -Y1, joint, M=N)
    for x, y, sx, sy in ((X0, Y0, 1, 1), (X1, Y0, -1, 1), (X0, Y1, 1, -1), (X1, Y1, -1, -1)): quoins(m, x, y, .5, 4.78, corner, sx, sy, .305, out=.065)
    # plinth, a band between the floors
    foot = soft([(.075, .15), (.075, .52), (.03, .6), (-.02, .6)], .02, 1)
    sweep(m, [(-.32, Y0), (X0, Y0), (X0, Y1), (X1, Y1), (X1, Y0), (1.32, Y0)][::-1], foot, dark, closed=False)
    # windows of the front: wooden casing, small balustrades below the upper ones
    for x, z, w, h in front[:4]: window(m, x, z, w, h, Y0, ochre, cream, bars=(1, 2), edge=.095, head=True, sill=z < 2, out=.07)
    window(m, *front[4], Y0, ochre, cream, bars=(2, [.3]), edge=.095, head=True, sill=False, out=.07)
    for x in (-.93, 1.93):
        m.box((x - .43, Y0 - .25, 2.86), (x + .43, Y0, 2.95), wood, .02); balustrade(m, (x - .37, Y0 - .19), (x + .37, Y0 - .19), 2.95, 3.17, wood, .105, .07, knob=False, r=.026, top=.035)
        for s in (-.37, .37): m.box((x + s - .03, Y0 - .19, 3.13), (x + s + .03, Y0, 3.165), wood, .01); corbel(m, x + s*.8, Y0, 2.87, .08, .2, .2, wood)
    # the middle: two pilasters, the balcony, the grey door frame
    for x in (-.30, 1.30): m.box((x - .10, Y0 - .13, .2), (x + .10, Y0 + .02, 4.62), wood, .025, turn=True); m.box((x - .13, Y0 - .17, 4.5), (x + .13, Y0, 4.6), wood, .02); corbel(m, x, Y0 - .10, 4.90, .16, .42, .34, wood)
    m.prism(soft([(-.36, Y0), (-.36, -1.93), (-.24, -2.05), (1.24, -2.05), (1.36, -1.93), (1.36, Y0)], .05), 2.80, 2.98, wood, .035, axis='z'); m.prism([(-.28, Y0), (-.28, -1.9), (-.2, -1.97), (1.2, -1.97), (1.28, -1.9), (1.28, Y0)], 2.70, 2.81, wood, .03, axis='z')
    plate(m, rect(-.3, -1.98, 1.3, Y0), 2.984, wood)
    balustrade(m, (-.24, -1.93), (1.24, -1.93), 2.98, 3.56, green, .165, .11, r=.044, top=.065)
    for x, s in ((-.24, 0), (1.24, 1)): balustrade(m, (x, Y0 - .02), (x, -1.93), 2.98, 3.56, green, .165, .11, (False, False), r=.044, top=.065)
    for x in (-.2, 1.2): m.box((x - .13, -1.62, .2), (x + .13, -1.05, 2.46), grey, .03); m.box((x - .16, -1.66, .2), (x + .16, -1.05, .44), grey, .025); m.box((x - .155, -1.655, 2.16), (x + .155, -1.05, 2.24), grey, .02)
    m.box((-.36, -1.64, 2.42), (1.36, -1.05, 2.72), grey, .03); m.box((-.07, -1.60, 2.10), (1.07, -1.05, 2.44), grey, .02); m.prism([(c - .11, 2.16), (c + .11, 2.16), (c + .16, 2.62), (c - .16, 2.62)], -1.69, -1.5, grey, .025)
    m.box((-.07, -1.72, .15), (1.07, -1.0, .36), dark, .03); dark_inside(m, -.08, 1.08, .36, 2.12, -1.1, -.35)
    for x in (-.2, 1.2): lantern(m, x, -1.655, 1.92, 'metal_painted__3c4a48')
    # the roof: slabs, and the round green coping that follows the bay
    plan = soft([(X0, Y0 - .12), (-.42, Y0 - .12), (-.06, -1.80), (1.06, -1.80), (1.42, Y0 - .12), (X1, Y0 - .12), (X1, Y1), (X0, Y1)], [.05, .10, .10, .10, .10, .05, .05, .05], 3, True)
    sweep(m, plan, soft([(-.06, -.12), (.035, -.12), (.035, -.055), (.075, -.02), (.075, .035), (.13, .06), (.15, .10), (.15, .19), (.12, .28), (.05, .34), (-.06, .365), (-.24, .365), (-.31, .33), (-.33, .27), (-.33, -.04)], .022, 2), green, z=4.88)
    sweep(m, plan, [(.0, -.20), (.028, -.20), (.028, -.115), (-.05, -.115)], cream, z=4.88)
    plate(m, rect(X0 + .1, Y0 - .1, X1 - .1, Y1 - .1), 4.875, dark); plate(m, [(-.3, Y0), (0, -1.62), (1, -1.62), (1.3, Y0)], 4.876, dark)
    slab = ['plaster__a6a79c']; x0, y0, w, d = X0 + .36, Y0 + .24, (X1 - X0 - .72)/4, (Y1 - Y0 - .60)/4
    for i in range(4):
        for j in range(4):
            a, b = x0 + i*w, y0 + j*d
            if (i + j) % 2: blocks(m, a, a + w, b, b + d, -4.876, slab, size=(9, d/4), depth=.03, gap=.02, edge=.012, seed=i*5 + j, M=FLAT)
            else: blocks(m, a, a + w, b, b + d, -4.876, slab, size=(w/4, 9), depth=.03, gap=.02, edge=.012, seed=i*5 + j, M=FLAT, bond=0)
    # the air conditioner
    ax, ay, az = 1.42, 1.16, 4.90; body = 'metal_painted__8d8f84'; black = 'metal_painted__34362f'
    for x in (-.42, .42):
        for y in (-.42, .42): m.box((ax + x - .06, ay + y - .06, az - .02), (ax + x + .06, ay + y + .06, az + .07), black, .01)
    m.box((ax - .54, ay - .55, az + .06), (ax + .54, ay + .55, az + .56), body, .045); sweep(m, [(ax + .56*math.cos(t)*.8, ay + .56*math.sin(t)*.8) for t in [2*math.pi*i/28 for i in range(28)]], soft([(0, 0), (0, .05), (-.02, .07), (-.06, .07), (-.075, .05), (-.075, .0)], .01, 1), body, z=az + .555)
    m.lathe([(.375, 0), (0, .0)], (ax, ay, az + .562), black, 28)
    for i in range(5): a = 2*math.pi*i/5; m.quad([(ax + q*math.cos(a + t), ay + q*math.sin(a + t), az + z) for q, t, z in ((.06, 0, .575), (.35, -.1, .572), (.35, .55, .592), (.06, .9, .592))], body)
    m.lathe([(.07, 0), (.07, .04), (0, .05)], (ax, ay, az + .57), body, 12)
    for i in (-2, -1, 0, 1, 2): h = math.sqrt(.37**2 - (i*.13)**2); m.cyl((ax - h, ay + i*.13, az + .61), (ax + h, ay + i*.13, az + .61), .014, body, 6, 0)
    for s in (-.27, .27):
        m.box((ax + s - .22, ay - .556, az + .13), (ax + s + .22, ay - .54, az + .47), black, .004)
        for i in range(5): z = az + .16 + i*.064; m.quad([(ax + s - .215, ay - .585, z), (ax + s + .215, ay - .585, z), (ax + s + .215, ay - .552, z + .042), (ax + s - .215, ay - .552, z + .042)], body)
    m.tube([(ax + .5, ay + .3, az + .3), (ax + .68, ay + .3, az + .3), (ax + .72, ay + .3, az + .24), (ax + .72, ay + .3, az - .02)], .035, black, 8); m.save(floor=.25)

def timber_house(n):      # brown boards, blue hipped roof, blue shutters, a balcony along the front
    m = Model(n); X0, X1, Y0, Y1 = -1.52, 2.52, -1.5, 2.40; board = ['planks__a06a50', 'planks__94604a']; back = 'planks__6b4433'; post = 'planks__85543c'; blue = 'metal_painted__4d6596'; navy = 'metal_painted__33466e'; tile = 'plaster__5a75a2'; orange = 'plaster__bd6a47'; frame = 'plaster__776a63'; stone = 'plaster__857d80'; rail = 'plaster__a0978a'
    low = [(-.38, 1.10, .62, .88), (1.36, 1.10, .62, .88)]; up = [(-.32, 2.56, .58, 1.12), (1.32, 2.56, .58, 1.12)]; H = [hole(*w) for w in low + up]
    wall(m, X0, X1, .2, 4.1, Y0, back, H); boards(m, X0 + .115, X1 - .115, .62, 4.0, Y0, board, H, .205, .045, seed=2, length=1.5)
    side = [(q, z, .56, h) for q in (-.38, 1.32) for z, h in ((1.12, .86), (2.72, .98))]
    for M, a, b, f, s in ((E, Y0, Y1, -X1, 1), (W, -Y1, -Y0, X0, -1)):
        S = [(s*q, z, w, h) for q, z, w, h in side]; O = [hole(*w) for w in S]; wall(m, a, b, .2, 4.1, f, back, O, M); boards(m, a + .105, b - .105, .62, 4.0, f, board, O, .205, .045, seed=4 + s, length=1.5, M=M); m.box((a, f - .06, 2.26), (b, f, 2.40), post, .02, M=M)
        for q, z, w, h in S: window(m, q, z, w, h, f, frame, orange, M=M, bars=(2, [.66]), edge=.09, head=True, out=.065)
    wall(m, -X1, -X0, .2, 4.1, -Y1, back, M=N)
    for x in (X0, X1):
        for y in (Y0, Y1): m.box((x - .11, y - .10, .2), (x + .11, y + .10, 3.98), post, .028, turn=True); m.box((x - .14, y - .13, 3.72), (x + .14, y + .13, 3.84), post, .02); m.box((x - .14, y - .13, .55), (x + .14, y + .13, .70), post, .02)
    # stone foot
    sweep(m, rect(X0, Y0, X1, Y1), soft([(.06, .15), (.06, .50), (.10, .52), (.10, .58), (.05, .62), (-.02, .62)], .012, 1), stone); 
    for M, a, b, f in ((None, X0, X1, Y0), (E, Y0, Y1, -X1), (W, -Y1, -Y0, X0)): blocks(m, a - .05, b + .05, .2, .50, f - .062, [stone], size=(.40, .15), depth=.022, seed=3, M=M)
    for w in low: window(m, *w, Y0, frame, orange, bars=(2, [.66]), edge=.09, out=.065, shutters=blue, louvre=navy, head=True)
    for w in up: window(m, *w, Y0, frame, orange, bars=(2, [.70]), edge=.08, out=.065, shutters=blue, louvre=navy, ajar=5, sill=False, head=True)
    # balcony on brackets, with its own little blue edge as the old one had
    m.box((-1.30, -1.92, 2.28), (2.30, Y0 + .02, 2.38), back, .02); m.box((-1.34, -1.96, 2.37), (2.34, Y0 + .02, 2.445), post, .02)
    for i in range(9): x = -1.12 + i*.405; m.box((x - .05, -1.94, 2.20), (x + .05, Y0, 2.30), post, .015)
    for x in (-1.12, .5, 2.12):
        m.box((x - .05, Y0 - .10, 1.72), (x + .05, Y0 + .01, 2.24), post, .015); m.prism([(Y0 - .02, 1.80), (Y0 - .10, 1.80), (-1.86, 2.17), (-1.86, 2.24), (-1.76, 2.24)], x - .04, x + .04, post, .012, axis='x')
    balustrade(m, (-1.25, -1.86), (.5, -1.86), 2.445, 3.06, rail, .175, .10, r=.043, knob=False); balustrade(m, (.5, -1.86), (2.25, -1.86), 2.445, 3.06, rail, .175, .10, (False, True), r=.043, knob=False)
    for x in (-1.25, 2.25): balustrade(m, (x, Y0), (x, -1.86), 2.445, 3.06, rail, .175, .10, (False, False), r=.043)
    lantern(m, .49, Y0 - .10, 2.06, navy, s=1.15)
    # roof: a boxed eaves with rafters' ends, gutter, tiles, round caps
    ex0, ex1, ey0, ey1, ez, rz, ry = X0 - .13, X1 + .13, -1.65, 2.60, 4.16, 5.28, .47; rx0, rx1 = -.55, 1.55; eaves = rect(ex0, ey0, ex1, ey1)
    m.prism(eaves, 3.96, 4.02, 'planks__6b4433', .015, axis='z'); sweep(m, soft(eaves, .03, 2, True), soft([(-.06, -.15), (.0, -.15), (.0, -.05), (.03, -.03), (.03, .03), (-.03, .07), (-.12, .07)], .012, 1), navy, z=4.12)
    p = [V((ex0, ey0, ez)), V((ex1, ey0, ez)), V((ex1, ey1, ez)), V((ex0, ey1, ez))]; a, b = V((rx0, ry, rz)), V((rx1, ry, rz))
    for k, (q0, q1, q2, q3) in enumerate(((p[0], p[1], b, a), (p[1], p[2], b, b), (p[2], p[3], a, b), (p[3], p[0], a, a))): m.quad([q for i, q in enumerate((q0, q1, q2, q3)) if i < 3 or q3 != q2], navy); tiles(m, q0, q1, q2, q3, tile, (.34, .30), .05, seed=k)
    for q, e in ((p[0], a), (p[1], b), (p[2], b), (p[3], a)): cap(m, q + V((0, 0, .05)), e + V((0, 0, .06)), blue, .075, .27)
    cap(m, a + V((-.06, 0, .06)), b + V((.06, 0, .06)), blue, .09, .26)
    for e in (a, b): m.ball(e + V((0, 0, .07)), .12, blue, n=2); m.lathe([(.05, 0), (.03, .05), (.055, .10), (.03, .16), (0, .22)], tuple(e + V((0, 0, .14))), blue, 8)
    gutter(m, (ex0 - .02, ey0 - .06, 4.12), (ex1 + .02, ey0 - .06, 4.12), blue, .062); m.tube([(ex1 - .10, ey0 - .06, 4.07), (ex1 - .10, ey0 - .06, 3.98), (X1 + .02, Y0 - .15, 3.82), (X1 + .02, Y0 - .15, .42), (X1 + .02, Y0 - .24, .34)], .036, blue, 8)
    for z in (.95, 2.0, 3.3): m.box((X1 - .035, Y0 - .19, z), (X1 + .075, Y0 - .09, z + .05), navy, .008)
    m.save(floor=.25)

RED, RED_D, NAVY, WHITE = 'metal_painted__dd3d1a', 'metal_painted__a92210', 'metal_painted__27366a', 'metal_painted__eceaf4'; PANE, PANE_L = 'window__3f96d2', 'window__a4d3ea'; DARK = 'metal_painted__40424a'
def bays(m, p, q, z0, rows, n, pillar=.05, out=.045, a=0, b=None):
    """Panes between dark posts along a wall from p to q; rows: (from, to, material) above z0."""
    M, L = edge_of(p, q); b = L if b is None else b; w = (b - a)/n; top = z0 + max(r[1] for r in rows) + pillar
    for i in range(n + 1): x = a + i*w; m.box((x - pillar*.6, -out, z0), (x + pillar*.6, .01, top), NAVY, .014, M=M, segments=1)
    for u, v, mat in rows:
        m.box((a, -out*.8, z0 + v), (b, .01, z0 + v + pillar), NAVY, .012, M=M, segments=1)
        for i in range(n): m.box((a + i*w + pillar*.6 + .012, -.024, z0 + u + .012), (a + (i+1)*w - pillar*.6 - .012, .01, z0 + v - .012), mat, .02, M=M, segments=1)
def center(n):
    m = Model(n); low = [(-2, -1.2), (2, -1.2), (2.5, -.75), (2.5, -.25), (3.22, .28), (3.22, 1.25), (2.5, 1.75), (2.5, 2.25), (-2.5, 2.25), (-2.5, 1.75), (-3.22, 1.25), (-3.22, .28), (-2.5, -.25), (-2.5, -.75)]; up = [(-2, -1.2), (2, -1.2), (2.5, -.75), (2.5, 2.25), (-2.5, 2.25), (-2.5, -.75)]
    # ground floor
    line = [(1.02, -1.2)] + low[1:] + [low[0], (-1.02, -1.2)]; sweep(m, line, [(0, .15), (0, 1.9)], NAVY, closed=False, caps=False); sweep(m, line, soft([(.055, .15), (.055, .46), (.02, .52), (-.02, .52)], .02, 2), DARK, closed=False)
    R = [(.03, .24, PANE_L), (.30, .82, PANE), (.88, 1.12, PANE_L)]
    for i in range(len(low)):
        if low[i][1] > 2 and low[(i+1) % len(low)][1] > 2: continue
        p, q = low[i], low[(i+1) % len(low)]; L = math.dist(p, q)
        if i == 0: bays(m, p, q, .56, R, 2, a=0, b=.92); bays(m, p, q, .56, R, 2, a=L - .92, b=L)
        else: bays(m, p, q, .56, R, max(1, round(L/.55)))
    # three bands and the red roof over them
    lr = soft(low, .10, 3, True); z = 1.78
    for h, o, c in ((.11, .06, 'metal_painted__f2cf45'), (.13, .075, WHITE), (.11, .06, 'metal_painted__3f6bd0')): sweep(m, lr, soft([(-.02, 0), (o, 0), (o, h), (-.02, h)], .03, 2), c, z=z); z += h
    sweep(m, lr, soft([(-.02, 2.13), (.10, 2.13), (.115, 2.42), (.02, 2.68), (-.22, 2.78), (-.6, 2.79)], [0, .06, .14, .12, .1, 0], 3), RED)
    for s in (1, -1): hull(m, [(s*x, y, z) for x, y, z in ((2.3, -.2, 2.72), (2.3, 1.7, 2.72), (3.1, .32, 2.70), (3.1, 1.22, 2.70), (2.3, .12, 3.10), (2.3, 1.42, 3.10), (2.62, .22, 3.08), (2.62, 1.32, 3.08))], RED, .07, segments=3)
    # upper floor
    sweep(m, up, [(0, 2.7), (0, 4.0)], NAVY); R = [(.03, 1.02, PANE)]
    for i in range(len(up)):
        p, q = up[i], up[(i+1) % len(up)]; L = math.dist(p, q)
        if p[1] > 2 and q[1] > 2: continue
        if i == 0: bays(m, p, q, 2.82, R, 3, a=0, b=1.32); bays(m, p, q, 2.82, R, 3, a=L - 1.32, b=L)
        else: bays(m, p, q, 2.82, R, max(1, round(L/.5)))
    ur = soft(up, .05, 2, True); sweep(m, ur, soft([(0, 3.24), (.062, 3.24), (.062, 3.38), (0, 3.38)], .015, 1), 'metal_painted__bfe2f6'); sweep(m, ur, soft([(-.02, 3.93), (.09, 3.93), (.09, 4.02), (-.02, 4.02)], .02, 2), WHITE)
    m.box((-.66, -1.235, 2.84), (.66, -1.19, 3.92), 'metal_painted__2f6fb4', .03); emblem(m, (0, -1.235, 3.44), .53, .10, 'metal_painted__e9f6ff', 'metal_painted__58b0e0')
    # the big roof with its two dark straps and the vault on top
    P = soft(up, .16, 4, True); prof = soft([(0, 4.01), (.10, 4.01), (.12, 4.10), (-.42, 4.42), (-.9, 4.44)], [0, .03, .06, .22, 0], 4); skin(m, [[(x*(1 + o/2.5), .525 + (y - .525)*(1 + o/1.725), z) for x, y in P] for o, z in prof], RED, True)
    plate(m, rect(-1.75, -.45, 1.75, 1.5), 4.435, RED)
    for x in (-1.36, 1.36): m.prism(soft([(-1.32, 3.99), (-1.345, 4.09), (-.80, 4.47), (1.84, 4.47), (2.395, 4.09), (2.37, 3.99)], [0, .06, .2, .2, .06, 0], 3), x - .13, x + .13, RED_D, .025, axis='x')
    arch = lambda a, z0, h, k=14: [(a*math.cos(math.pi*i/k), z0 + h*math.sin(math.pi*i/k)**.86) for i in range(k + 1)]
    skin(m, [[(x, y, z) for x, z in arch(.96, 4.40, .74)] for y in (-.42, -.30, -.12, 1.7, 1.86, 1.98)], RED); A, B = arch(1.03, 4.40, .81), arch(.72, 4.44, .52)[::-1]; m.prism(A + B, -.54, -.36, RED_D, .03); m.prism(A + arch(.90, 4.40, .68)[::-1], 1.90, 2.06, RED_D, .03); m.prism(arch(.75, 4.42, .55), -.44, -.41, 'flat__23252e', 0)
    for i in range(4): z = 4.52 + i*.115; w = .72*math.sqrt(max(0, 1 - ((z - 4.42)/.56)**2)); m.quad([(-w, -.50, z), (w, -.50, z), (w, -.44, z + .07), (-w, -.44, z + .07)], DARK)
    # the entrance: white pillars and arch, a round red canopy with the same three bands
    ring_ = lambda a, h, k=20: [(a*math.cos(math.pi*i/k), 1.82 + h*math.sin(math.pi*i/k)) for i in range(k + 1)]
    m.prism(ring_(1.40, 1.05) + ring_(1.13, .80)[::-1], -1.52, -1.15, WHITE, .05, segments=3); m.prism(ring_(1.14, .81), -1.36, -1.18, RED_D, 0)
    for s in (-1, 1): m.box((s*.84, -1.50, .15), (s*1.12, -1.10, 1.9), 'metal_painted__cfcbe2', .045); m.box((s*.82, -1.53, .15), (s*1.15, -1.10, .34), WHITE, .03)
    half = [(-1.08, -1.40)] + [(-1.08*math.cos(math.pi*i/20), -1.42 - .58*math.sin(math.pi*i/20)**.9) for i in range(1, 20)] + [(1.08, -1.40)]; z = 1.80
    for h, c in ((.10, 'metal_painted__f2cf45'), (.11, WHITE), (.10, 'metal_painted__3f6bd0')): sweep(m, half, soft([(-.05, 0), (0, 0), (.012, h/2), (0, h), (-.05, h)], .02, 2), c, z=z); z += h
    plate(m, half, 1.81, DARK); dome(m, half, (0, -1.42), 2.10, .46, RED, 6, 1.0)
    base = [(-1.10, -1.2)] + [(-1.10*math.cos(math.pi*i/20), -1.38 - .68*math.sin(math.pi*i/20)**.9) for i in range(1, 20)] + [(1.10, -1.2)]; sweep(m, base, soft([(-.12, .12), (0, .12), (0, .215), (-.12, .215)], .03, 2), WHITE); plate(m, base, .20, DARK); dark_inside(m, -.86, .86, .205, 1.82, -1.45, -.3, 'flat__2c2e38')
    m.save(floor=.2)
def center_door(n):      # a round glass door, its middle at (0, -.86)
    m = Model(n); P = [(-.82*math.cos(math.pi*(i/24)), -.27 - .56*math.sin(math.pi*(i/24))**.95) for i in range(25)]; blue = 'metal_painted__2b6cb0'
    for a, b, c, o in ((.20, .32, NAVY, .02), (1.70, 1.84, NAVY, .02), (1.62, 1.70, 'metal_painted__bfe2f6', .012), (.98, 1.12, 'metal_painted__bfe2f6', .012)): sweep(m, P, soft([(-.03, a), (o, a), (o, b), (-.03, b)], .012, 1), c, closed=False)
    sweep(m, P, [(-.005, .3), (-.005, 1.65)], PANE, closed=False); sweep(m, P[::-1], [(.02, .3), (.02, 1.65)], PANE, closed=False)
    for i in (0, 4, 8, 16, 20, 24):
        a, b = P[max(0, i-1)], P[min(24, i+1)]; M = put(*P[i], 0, Matrix.Rotation(math.atan2(b[1] - a[1], b[0] - a[0]), 4, 'Z')); m.box((-.035, -.026, .24), (.035, .03, 1.76), blue, .01, M=M, segments=1)
    emblem(m, (0, -.80, 1.06), .33, .10, 'metal_painted__f2faff', 'metal_painted__58b0e0'); m.save(floor=.18, ao=.6)
def leaf_door(n):
    m = Model(n); door_leaf(m, -1.05, .05, .39, 2.08, 'planks__d99a56', 'planks__c98a48', 'metal_painted__f0d060', ((0, 1),), stile=.17); m.save(floor=.3, ao=.7)
def cottage_door(n):
    m = Model(n); door_leaf(m, -1.05, .05, .39, 2.0, 'planks__9a5a3c', 'planks__8a4c34', 'metal_painted__c8ccc4', ((0, .48), (.5, 1)), glass=(0, 1), stile=.15); m.save(floor=.3, ao=.7)

def gym(n):
    m = Model(n); c = .5; X0, X1, Y0, Y1 = -2.70, 3.70, -.70, 2.65; cream = ['planks__f1eec2', 'planks__e2dfb0']; beam = 'planks__6b4a30'; post = 'planks__8f6a4c'; trim = 'plaster__dcd3b2'; tile = 'plaster__e2551c'; slab = 'planks__8f3d1c'; grey = 'plaster__938c86'; pale = 'plaster__dedcab'; olive = 'plaster__b9b98c'; iron = 'metal_painted__c3c6cc'; back = 'planks__b9b58a'; frame = 'plaster__7f7974'
    zl, zr = 2.80, 3.92; roof = lambda x: zl + (zr - zl)*(1 - (abs(x - c) - .85)/2.65)      # height of the wide roof
    wide = lambda z: (X0, X1) if z < 2.62 else (c - .85 - 2.65*(1 - (z + .20 - zl)/(zr - zl)), c + .85 + 2.65*(1 - (z + .20 - zl)/(zr - zl)))
    # stone base
    m.box((X0 - .04, Y0 - .02, .15), (X1 + .04, Y1, .96), 'plaster__6f6a68', .02)
    for M, a, b, f in ((None, X0 - .04, X1 + .04, Y0 - .02), (E, Y0, Y1, -X1 - .04), (W, -Y1, -Y0, X0 - .04)): blocks(m, a, b, .2, .92, f, [grey], (), (.5, .18), .04, seed=4, M=M)
    sweep(m, rect(X0 - .04, Y0 - .02, X1 + .04, Y1), soft([(-.02, .90), (.07, .90), (.07, .99), (-.05, .99)], .015, 1), trim)
    # the hall's walls: boards between beams
    wx = [(-1.72, 1.32, .72, .74), (2.72, 1.32, .72, .74)]; ax = [(-1.72, 2.20, .72, .36), (2.72, 2.20, .72, .36)]; H = [hole(*w) for w in wx + ax] + [(-.36, 0, 1.36, 2.8)]
    wall(m, X0, X1, .9, 2.66, Y0, back, H); wall(m, -1.2, 2.2, 2.66, 3.55, Y0, back); boards(m, X0 + .115, X1 - .115, 1.0, 3.62, Y0, cream, H, .165, .035, seed=1, shape=wide)
    for w in wx: window(m, *w, Y0, frame, trim, bars=(2, 2), edge=.08, head=False)
    for w in ax: window(m, *w, Y0, frame, trim, bars=(2, 1), edge=.08, arch=.30, sill=False)
    side = [(q, 1.45, .72, .52) for q in (.16, 1.40)]
    for M, a, b, f, s in ((E, Y0, Y1, -X1, 1), (W, -Y1, -Y0, X0, -1)):
        S = [(s*q, z, w, h) for q, z, w, h in side]; O = [hole(*w) for w in S]; wall(m, a, b, .9, 2.75, f, back, O, M); boards(m, a + .105, b - .105, 1.0, 2.52, f, cream, O, .165, .035, seed=5, M=M); m.box((a, f - .06, 2.44), (b, f + .02, 2.64), beam, .02, M=M)
        for w in S: window(m, *w, f, frame, trim, M=M, bars=(2, 2), edge=.08)
    m.quad([(X1, Y1, .9), (X0, Y1, .9), (X0, Y1, 2.7), (X1, Y1, 2.7)], back)
    for x in (X0, X1):
        for y in (Y0, Y1): m.box((x - .11, y - .10, .97), (x + .11, y + .10, 2.72), beam, .025, turn=True)
    for s in (-1, 1): m.prism([(c + s*3.2, 2.52), (c + s*3.2, 2.68), (c + s*1.2, 3.10), (c + s*1.2, 2.94)], Y0 - .07, Y0 + .01, beam, .015)
    # the wide roof, two slopes that lean on the tower
    for s in (-1, 1): slope(m, s, c + s*3.5, zl, c + s*.85, zr, -1.0, 2.86, tile, slab, trim, (.33, .30), seed=3 + s, high=.20)
    # the tower
    tx0, tx1 = c - .98, c + .98; wall(m, tx0, tx1, 3.2, 5.0, -.80, back); boards(m, tx0 + .1, tx1 - .1, 3.92, 5.5, -.80, cream, (), .165, .03, seed=8, shape=lambda z: (tx0, tx1) if z < 4.72 else (c - 1.22*(5.62 - z), c + 1.22*(5.62 - z)))
    for M, a, b, f in ((E, -.80, Y1, -tx1), (W, -Y1, .80, tx0)): wall(m, a, b, 3.2, 4.9, f, back, M=M); boards(m, a + .105, b - .105, 3.9, 4.74, f, cream, (), .165, .03, M=M); m.box((a, f - .05, 4.58), (b, f + .02, 4.74), beam, .02, M=M)
    for x in (tx0, tx1):
        for y in (-.80, Y1): m.box((x - .10, y - .09, 3.3), (x + .10, y + .09, 4.76), beam, .025, turn=True)
    m.box((tx0 - .02, -.93, 3.78), (tx1 + .02, -.78, 3.98), beam, .025)
    for s in (-1, 1): slope(m, s, c + s*1.27, 4.72, c, 5.62, -1.04, 2.86, tile, slab, trim, (.32, .29), seed=6 + s, high=.20)
    cap(m, (c, -1.10, 5.66), (c, 2.90, 5.66), tile, .10, .32)
    # its badge: the League's ring with the ball on blue, and wings
    y = -.87; ring(m, (c, y, 4.50), .33, .45, .13, WHITE, 32); disc(m, (c, y, 4.50), .345, .05, 'metal_painted__1f63c8', 32); ring(m, (c, y - .05, 4.50), .15, .22, .035, iron, 24); disc(m, (c, y - .05, 4.50), .085, .045, iron, 16); m.box((c - .34, y - .075, 4.482), (c - .14, y - .04, 4.518), iron, .006); m.box((c + .14, y - .075, 4.482), (c + .34, y - .04, 4.518), iron, .006)
    for s in (-1, 1):
        for i, (a, L) in enumerate(((24, .56), (12, .46), (0, .34))): d = V((s*math.cos(math.radians(a)), 0, math.sin(math.radians(a)))); u = V((-d.z*s, 0, d.x*s)); o = V((c + s*.40, y - .02, 4.50 - i*.085)); hull(m, [o + d*0 + u*.05 + V((0, w, 0)) for w in (0, -.05)] + [o - u*.045 + V((0, w, 0)) for w in (0, -.05)] + [o + d*L + u*.055 + V((0, w, 0)) for w in (0, -.04)] + [o + d*(L*.86) - u*.04 + V((0, w, 0)) for w in (0, -.04)], iron, .010)
    # the porch
    py = -1.62
    for s in (-1, 1): m.box((c + s*.99 - .13, py, .97), (c + s*.99 + .13, py + .26, 2.80), beam, .03, turn=True); m.box((c + s*.99 - .16, py - .03, .97), (c + s*.99 + .16, py + .29, 1.12), post, .025); m.box((c + s*.99 - .16, py - .03, 2.62), (c + s*.99 + .16, py + .29, 2.74), post, .025); m.box((c + s*.99 - .11, py + .2, .97), (c + s*.99 + .11, Y0 + .02, 2.80), post, .02, turn=True); m.prism([(c + s*.86, 2.42), (c + s*.86, 2.74), (c + s*.60, 2.74)], py + .05, py + .18, post, .015)
    m.box((c - 1.16, py - .02, 2.70), (c + 1.16, py + .26, 2.92), beam, .03); wall(m, c - 1.0, c + 1.0, 2.9, 3.05, py + .10, back); boards(m, c - 1.05, c + 1.05, 2.92, 3.62, py + .10, cream, (), .14, .03, seed=3, shape=lambda z: (c - 1.25*(3.68 - z), c + 1.25*(3.68 - z))); m.box((c - .05, py - .01, 2.9), (c + .05, py + .12, 3.6), beam, .015, turn=True)
    for s in (-1, 1): slope(m, s, c + s*1.27, 2.98, c, 3.78, -1.78, -.70, tile, slab, trim, (.30, .28), seed=9 + s, high=.18, back=False)
    cap(m, (c, -1.84, 3.82), (c, -.74, 3.82), tile, .09, .30); lantern(m, c - .99, py - .03, 2.36, 'metal_painted__4a4038'); lantern(m, c + .99, py - .03, 2.36, 'metal_painted__4a4038')
    m.quad([(c - .87, -1.4, 2.75), (c - .87, -.6, 2.75), (c + .87, -.6, 2.75), (c + .87, -1.4, 2.75)], beam); dark_inside(m, -.37, 1.37, 1.0, 2.8, -.72, .2)
    m.box((-.40, -.80, 1.0), (-.30, -.64, 2.72), beam, .02, turn=True); m.box((1.30, -.80, 1.0), (1.40, -.64, 2.72), beam, .02, turn=True)
    # terrace, its low walls and the steps
    m.box((-2.0, -1.95, .15), (3.0, Y0, .97), pale, .03); m.box((-2.04, -1.99, .15), (3.04, Y0, .32), olive, .03); m.box((-2.05, -2.0, .90), (3.05, Y0, 1.0), trim, .025); plate(m, rect(-1.98, -1.92, 2.98, Y0), 1.002, trim)
    for s in (-1, 1):
        a, b = c + s*2.52, c + s*3.46
        for p, q in (((a, -1.90), (b, -1.90)), ((b, -1.90), (b, Y0 - .1))): balustrade(m, p, q, .24, .72, pale, .19, .15, (p[0] == a, True), knob=False, r=.05, top=.08, rail=trim)
        m.box((min(a, b) - .05, -1.9, .15), (max(a, b) + .05, Y0, .26), grey, .02)
    ks = [(c - .87, c - .62), (c + .62, c + .87)]
    for a, b in ks: m.prism([(-2.62, .15), (-2.62, .42), (-1.86, 1.12), (-1.60, 1.12), (-1.60, .15)], a, b, trim, .04, axis='x')
    for i in range(5): m.box((c - .63, -2.50 + i*.14, .15), (c + .63, -1.6, .15 + (i + 1)*.17), olive, .01); m.box((c - .62, -2.53 + i*.14, .15 + (i + 1)*.17 - .045), (c + .62, -2.34 + i*.14, .158 + (i + 1)*.17), trim, .014)
    # flags
    for s in (-1, 1):
        x = 3.28 if s > 0 else -2.55; m.cyl((x, -1.45, .2), (x, -1.45, 2.40), .038, iron, 10); m.ball((x, -1.45, 2.44), .06, 'metal_painted__c9c97a', n=2); m.lathe([(.13, 0), (.13, .08), (.06, .14)], (x, -1.45, .24), iron, 12); m.cyl((x, -1.45, 2.24), (x + .78, -1.45, 2.24), .016, iron, 6)
        for grow, col, off in ((0, 'plaster__eec04a', 0), (.075, 'plaster__cf1f1c', .008)):
            bm = bmesh.new(); G = []
            for i in range(9): u = i/8*.74; q = grow + (.74 - 2*grow)*i/8; G.append([(x + .05 + q, -1.45 - .055*math.sin(q*8), 2.22 - grow - t*(.68 - 2*grow) - .02*math.sin(q*6)) for t in (0, 1)])
            for side_ in (-1, 1):
                K = [[bm.verts.new((p[0], p[1] + side_*(.010 + off), p[2])) for p in g] for g in G]
                for A, B in zip(K, K[1:]): bm.faces.new((A[0], A[1], B[1], B[0]) if side_ < 0 else (B[0], B[1], A[1], A[0]))
            m.add(bm, col)
    # the two trophies
    for x in (-1.5, 2.5):
        yy = -2.46; m.box((x - .40, yy - .36, .15), (x + .40, yy + .36, .30), grey, .03); hull(m, [(x + s*w, yy + t*d, z) for s in (-1, 1) for t in (-1, 1) for w, d, z in ((.34, .30, .28), (.24, .21, 1.08))], 'plaster__a3a6ac', .03); m.box((x - .28, yy - .25, 1.06), (x + .28, yy + .25, 1.16), grey, .025)
        T = put(x, yy - .262, .84, Matrix.Rotation(math.radians(-6.5), 4, 'X')); m.box((-.24, -.03, -.13), (.24, .02, .13), WHITE, .015, M=T); text_lines(m, -.18, .18, -.07, .07, -.03, 'metal_painted__7c8088', ((0, .2, .3, .5, .6, .8, .9, 1.0),), M=T)
        m.lathe([(.17, 0), (.17, .05), (.08, .11), (.07, .16), (.13, .24), (.20, .32)], (x, yy, 1.16), olive, 16); b = (x, yy, 1.78); m.ball(b, .37, 'metal_painted__c2c294', n=3); m.lathe([(.376, -.035), (.388, -.02), (.388, .02), (.376, .035)], b, olive, 28); disc(m, (x, yy - .33, 1.78), .13, .06, olive, 20); disc(m, (x, yy - .385, 1.78), .085, .03, 'metal_painted__f1f0d0', 16)
    m.save(floor=.2)

def gate(n):      # the passage between two places: grey walls that lean in, a green lid, an orange floor
    m = Model(n); wallc = 'plaster__8b9aa3'; dark = 'plaster__6f7f8a'; light = 'plaster__9db0bc'; green = 'metal_painted__57cf57'; deep = 'metal_painted__3c9b41'; pale = 'plaster__e4e2e4'; step = 'plaster__a7c0cb'
    S = [(2.50, .12), (2.50, 1.42), (2.0, 2.50)]; Y = lambda z: 3.98 - (z - .12)*.265      # the wall's section, and how far it reaches at a height
    inner = [(1.96, .12), (1.96, 1.40), (1.48, 2.42)]
    for s in (-1, 1):
        bm = bmesh.new(); A = [[bm.verts.new((s*x, t*Y(z), z)) for x, z in S + inner[::-1]] for t in (-1, 1)]; k = len(A[0])
        for i in range(k): j = (i+1) % k; bm.faces.new((A[0][i], A[0][j], A[1][j], A[1][i]))
        bm.faces.new(A[0]); bm.faces.new(A[1][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); m.add(bm, wallc, .05)
        M = E if s > 0 else W; m.box((-3.70, -2.56, .95), (3.70, -2.48, 1.30), pale, .025, M=M); m.box((-3.93, -2.56, .10), (3.93, -2.47, .42), dark, .03, M=M)
        blocks(m, -3.55, 3.55, .46, .92, -2.50, [light, wallc], (), (.42, .115), .022, .012, .01, seed=2, M=M, skip=.45); T = join(M, put(0, -2.50, 1.42), Matrix.Rotation(-math.atan2(.5, 1.08), 4, 'X')); L = math.hypot(.5, 1.08); blocks(m, -3.3, 3.3, .05, L - .16, 0, [light, wallc], (), (.42, .14), .022, .012, .01, seed=6, M=T, skip=.45)
        for t in (-1, 1):      # the frames of both mouths, lamps
            P = [(s*x, z) for x, z in S]; Q = [(s*x, z) for x, z in inner]
            for (a, b), (c_, d) in zip(zip(P, P[1:]), zip(Q, Q[1:])): hull(m, [(p[0], t*(Y(p[1]) + e), p[1]) for p in (a, b, c_, d) for e in (.06, -.16)], dark, .03)
            m.box((s*2.40 - .12, t*3.86 - .12, .92), (s*2.40 + .13, t*3.86 + .12, 1.34), pale, .03)
            hull(m, [(s*(x + o), t*(Y(z) + e), z) for x, z in ((1.96, .12), (1.96, 1.40)) for o in (0, -.05) for e in (.02, -.2)], light, .012)
        m.box((s*1.95 - .02, -3.5, .5), (s*1.95 + .02, 3.5, 1.3), 'glass__9fd0ee', .01); 
        for i in range(8): y = -3.5 + i; m.box((s*1.92 - .035, y - .04, .12), (s*1.92 + .035, y + .04, 1.42), light, .012)
    # the lid
    P = [rect(-2.10, -3.47, 2.10, 3.47), rect(-2.02, -3.40, 2.02, 3.40), rect(-1.62, -3.12, 1.62, 3.12)]; R = lambda p, r: soft(p, r, 3, True); q = R(P[0], .10); bm = bmesh.new(); rings = [[bm.verts.new((*p, z)) for p in R(a, r)] for a, r, z in ((P[0], .10, 2.44), (P[0], .10, 2.52), (P[1], .10, 2.58), (rect(-1.66, -3.15, 1.66, 3.15), .10, 2.85), (rect(-1.56, -3.05, 1.56, 3.05), .10, 2.90), (rect(-1.06, -2.50, 1.06, 2.50), .10, 2.90), (rect(-1.0, -2.44, 1.0, 2.44), .10, 2.87), (rect(-.96, -2.40, .96, 2.40), .10, 2.66))]
    for A, B in zip(rings, rings[1:]):
        for i in range(len(A)): j = (i+1) % len(A); bm.faces.new((A[i], A[j], B[j], B[i]))
    m.add(bm, green); plate(m, rect(-1, -2.45, 1, 2.45), 2.665, deep); m.box((-.74, -2.15, 2.62), (.74, 2.15, 2.715), green, .035)
    for s in (-1, 1): m.prism([(-.42, s*1.95), (.42, s*1.95), (0, s*1.35)], 2.70, 2.738, deep, .01, axis='z')
    plate(m, rect(-2.0, -3.4, 2.0, 3.4), 2.45, light); m.box((-1.9, -3.42, 2.34), (1.9, 3.42, 2.46), light, .03)
    for t in (-1, 1): m.box((-1.45, t*3.36 - .07, 2.16), (1.45, t*3.36 + .07, 2.44), 'metal_painted__7fb9ea', .03); m.box((-1.2, t*3.42 - .05, 2.24), (1.2, t*3.42 + .05, 2.37), 'lamp__dff2ff', .02)
    for y in (-1.8, 0, 1.8): m.box((-1.0, y - .10, 2.28), (1.0, y + .10, 2.36), 'lamp__dff2ff', .02)
    # floor: orange tiles, then the steps' ramp at both ends
    m.box((-1.98, -3.99, .02), (1.98, 3.99, .115), 'plaster__cf9a78', .01); blocks(m, -1.94, 1.94, -3.95, 3.95, -.112, ['plaster__f1bf9b', 'plaster__eab38c'], (), (.97, .79), .014, .03, .012, seed=3, M=FLAT, bond=0, vary=.05)
    for t in (-1, 1):
        out = [(-2.12, 3.98), (2.12, 3.98), (1.62, 5.22), (-1.62, 5.22)]; m.prism([(x, t*y) for x, y in out], .02, .118, 'plaster__86a2ae', .012, axis='z')
        for i in range(5): y = 4.08 + i*.20; w = 2.12 - (y - 3.98)*.403 - .16; m.box((-w, t*(y + .02), .09), (w, t*(y + .17), .134), step, .01)
    m.save(floor=.1)

def cottage(n):      # blue boards, sea-green roof, a porch with crossed logs
    m = Model(n); blue = ['planks__a8c2e4', 'planks__92c0cf']; back = 'planks__4c8db0'; white = 'plaster__e6e7e8'; grey = 'plaster__77787c'; tile = 'plaster__25aab0'; slab = 'planks__14757c'; log = 'planks__9c6436'; wood = 'planks__a8713e'; black = 'metal_painted__4a4c50'
    top = lambda x: 3.42 - (-.55 - x)*.70 if x < -.55 else 3.42 - (x + .55)*.3105
    span = lambda x0, x1: (lambda z: (max(x0, -.55 - (3.26 - z)/.70), min(x1, -.55 + (3.26 - z)/.3105)))
    X0, X1, XM, YF, YR, YB = -1.62, 2.60, .34, -1.34, -.22, 2.75
    H = [(-1.10, 0, .10, 2.10)]
    wall(m, X0, XM, .2, 2.5, YF, back, H); wall(m, -.9, XM, 2.5, 3.0, YF, back); boards(m, X0 + .09, XM - .08, .44, 3.24, YF, blue, [(-1.26, 0, .28, 2.46, 0)], .19, .035, seed=2, shape=span(X0 + .09, XM - .08))
    w = (1.34, .78, 1.10, 1.02); wall(m, XM, X1, .2, 2.4, YR, back, [hole(*w)]); wall(m, XM, 1.6, 2.4, 2.75, YR, back); boards(m, XM + .02, X1 - .1, .5, 2.98, YR, blue, [hole(*w)], .19, .035, seed=3, shape=span(XM, X1 - .1)); window(m, *w, YR, white, white, bars=(2, 1), edge=.10, thin=.05, out=.05, head=True)
    wall(m, YF, YR, .2, 3.0, -XM, back, M=E); boards(m, YF + .1, YR, .44, 2.92, -XM, blue, (), .19, .035, seed=4, M=E)
    w = (1.30, .82, .86, .86); wall(m, YR, YB, .2, 2.32, -X1, back, [hole(*w)], E); boards(m, YR + .11, YB - .11, .44, 2.28, -X1, blue, [hole(*w)], .19, .035, seed=5, M=E); window(m, *w, -X1, white, white, M=E, bars=(2, 2), edge=.10, thin=.035)
    w = (-.75, .82, .86, .86); wall(m, -YB, -YF, .2, 2.5, X0, back, [hole(*w)], W); boards(m, -YB + .11, -YF - .11, .44, 2.42, X0, blue, [hole(*w)], .19, .035, seed=6, M=W); window(m, *w, X0, white, white, M=W, bars=(2, 2), edge=.10, thin=.035)
    wall(m, -X1, -X0, .2, 2.35, -YB, back, M=N)
    for x, y, z in ((X0, YF, 2.55), (XM - .03, YF, 2.98), (X1, YR, 2.36), (X0, YB, 2.55), (X1, YB, 2.36)): m.box((x - .10, y - .09, .2), (x + .10, y + .10, z), white, .025); m.box((x - .125, y - .115, .15), (x + .125, y + .125, .46), grey, .025)
    sweep(m, [(XM + .02, YR), (X1, YR), (X1, YB), (X0, YB), (X0, YF), (-1.2, YF)], soft([(.05, .15), (.05, .40), (.0, .44), (-.02, .44)], .015, 1), 'plaster__5b7488', closed=False)
    # door frame with a little cornice
    for x in (-1.15, .16): m.box((x - .075, YF - .10, .2), (x + .075, YF + .22, 2.10), white, .022); m.box((x - .10, YF - .125, .2), (x + .10, YF + .1, .42), white, .02)
    m.box((-1.26, YF - .10, 2.04), (.27, YF + .22, 2.18), white, .02); m.box((-1.20, YF - .07, 2.16), (.21, YF + .02, 2.42), 'plaster__cdd0d4', .012); m.box((-1.30, YF - .17, 2.42), (.31, YF + .02, 2.50), white, .02); m.box((-1.26, YF - .13, 2.50), (.27, YF + .02, 2.56), white, .02)
    for i in range(7): x = -1.10 + i*.202; m.box((x - .05, YF - .13, 2.32), (x + .05, YF - .05, 2.425), white, .012)
    m.box((-1.08, YF - .24, .15), (.09, YF + .5, .37), grey, .03); dark_inside(m, -1.09, .10, .37, 2.06, YF + .25, 0.6); lantern(m, .16, YF - .10, 1.72, black, s=.9)
    # roof: the ridge runs north, the east side starts further back over the porch
    zr = 3.42
    slope(m, -1, -2.10, top(-2.10), -.55, zr, -1.72, 3.10, tile, slab, white, (.32, .29), seed=1, high=.19)
    slope(m, 1, .68, top(.68), -.55, zr, -1.72, -.40, tile, slab, white, (.32, .29), seed=2, high=.19, back=False); slope(m, 1, 2.98, top(2.98), -.55, zr, -.42, 3.10, tile, slab, white, (.32, .29), seed=3, high=.19)
    m.box((.60, -1.70, top(.64) - .19), (.69, -.40, top(.64) - .03), white, .012); cap(m, (-.55, -1.80, zr + .04), (-.55, 3.16, zr + .04), tile, .10, .31)
    gutter(m, (3.02, -.44, top(3.0) - .02), (3.02, 3.08, top(3.0) - .02), white, .06); gutter(m, (-2.14, 3.08, top(-2.12) - .02), (-2.14, -1.72, top(-2.12) - .02), white, .06)
    # skylight
    sx = 1.52; T = put(sx, 1.36, top(sx) + .03, Matrix.Rotation(math.atan(.3105), 4, 'Y')); fr = rect(-.74, -.72, .74, .72); m.box((-.86, -.84, -.02), (.86, .84, .035), slab, .015, M=T)
    sweep(m, soft(fr, .03, 1, True), soft([(.0, -.04), (.0, .13), (-.03, .15), (-.13, .15), (-.13, .06)], .015, 1), 'planks__b57a46', M=T); sweep(m, rect(-.61, -.59, .61, .59), soft([(.0, .0), (.0, .125), (-.09, .125), (-.09, .04)], .012, 1), white, M=T); m.quad([T @ V(p) for p in ((-.54, -.52, .08), (.54, -.52, .08), (.54, .52, .08), (-.54, .52, .08))], 'window'); m.box((-.018, -.53, .07), (.018, .53, .115), white, .006, M=T); 
    chimney(m, -1.02, 1.92, 2.75, 4.52, .72, ['brick__b56a4e', 'brick__a35a42'], 'plaster__a3a4a6', d=.72, back='plaster__8f7a6c')
    m.prism([(-1.50, 2.80), (-1.50, 2.90), (-.60, 3.53), (-.60, 3.40)], 1.46, 2.38, 'metal_painted__a5a7aa', .02)
    # the porch
    m.box((XM + .02, YF - .06, .15), (2.58, YR, .44), 'planks__7f5330', .03)
    for i in range(7): x = XM + .06 + i*.318; m.box((x, YF - .09, .42), (x + .306, YR, .50 + (i % 3)*.004), wood, .014, turn=True)
    P = [(.44, YF - .01), (1.47, YF - .01), (2.50, YF - .01), (2.50, YR - .14)]
    for x, y in P: m.cyl((x, y, .48), (x, y, 1.60), .062, log, 10, .02)
    for a, b in ((P[0], P[1]), (P[1], P[2]), (P[2], P[3])):
        a, b = V((*a, 0)), V((*b, 0)); u = V((0, 0, 1)); q = (b - a).normalized()*.08; o = V((q.y, -q.x, 0))*.25
        m.cyl(a - q + u*1.52, b + q + u*1.52, .058, log, 10, .02); m.cyl(a + u*.68, b + u*.68, .045, log, 8, .01); c = (a + b)/2
        for s, t in ((0, .5), (.5, 1)):
            p, r_ = a.lerp(b, s) + q*.6, a.lerp(b, t) - q*.6; m.cyl(p + u*.70 + o, r_ + u*1.48 + o, .036, log, 8, 0); m.cyl(p + u*1.48 - o, r_ + u*.70 - o, .036, log, 8, 0)
    m.save(floor=.25)

# ---- small things
def board_sign(style):
    def make(n):
        m = Model(n); y = .125
        post, body, field, ink = dict(glass=('metal_painted__c9e0e0', 'metal_painted__b9d4d4', 'metal_painted__9fb9bb', 'metal_painted__7d999b'), green=('metal_painted__c4c6c8', 'metal_painted__5c8a68', 'plaster__f2f2ee', 'plaster__b9bcba'), wood=('planks__c9a77c', 'planks__e2c39a', 'plaster__f8ead0', 'plaster__d3b088'))[style]
        for s in (-1, 1): m.cyl((s*.76, y, .14), (s*.76, y, 1.95), .052, post, 12, .012); m.lathe([(.062, 0), (.066, .03), (.045, .065), (0, .08)], (s*.76, y, 1.93), post, 12); m.lathe([(.085, 0), (.085, .05), (.058, .09)], (s*.76, y, .16), post, 12)
        m.box((-.71, y - .035, .90), (.71, y + .035, 1.92), body, .03); fr = .075
        for a, b in (((-.72, .88), (.72, .88 + fr)), ((-.72, 1.94 - fr), (.72, 1.94)), ((-.72, .88), (-.72 + fr, 1.94)), ((.72 - fr, .88), (.72, 1.94))): m.box((a[0], y - .065, a[1]), (b[0], y + .06, b[1]), body if style != 'glass' else post, .018)
        if style == 'green':
            m.box((-.50, y - .052, 1.12), (.20, y, 1.74), field, .015); text_lines(m, -.42, .12, 1.18, 1.68, y - .052, ink); m.box((.30, y - .052, 1.12), (.54, y, 1.40), field, .012); m.box((.30, y - .052, 1.48), (.54, y, 1.74), 'plaster__a9c4a4', .012)
        else: m.box((-.50, y - .052, 1.06), (.50, y, 1.76), field, .02); text_lines(m, -.40, .40, 1.14, 1.68, y - .052, ink)
        if style != 'wood': m.box((-.70, y - .04, .70), (.70, y + .04, .76), post, .015)
        m.save(floor=.19)
    return make
def stone_sign(n):      # a low stone with a sloping face
    m = Model(n); st = 'plaster__b4b5b6'; pale = 'plaster__dcddde'; m.box((-.52, -.28, .12), (.52, .58, .27), 'plaster__8f9094', .03); m.prism([(-.22, .25), (.53, .25), (.53, 1.11), (.38, 1.11), (-.22, .58)], -.47, .47, st, .035, axis='x'); L = math.hypot(.60, .53); T = put(0, -.22, .58, Matrix.Rotation(-math.atan2(.60, .53), 4, 'X'))
    m.box((-.40, -.022, .06), (.40, .02, L - .06), 'plaster__9d9ea2', .02, M=T); m.box((-.35, -.036, .11), (.35, .0, L - .11), pale, .015, M=T); text_lines(m, -.28, .28, .16, L - .16, -.036, 'plaster__9d9ea2', M=T); m.save(floor=.19)
def bin_(n):      # a wire basket
    m = Model(n); c = (0, .125); iron = 'metal_painted__7e8086'; dark = 'metal_painted__3a3c44'; R = lambda z: .355 + (z - .06)*.125; at = lambda a, z, o=0: V((c[0] + (R(z) + o)*math.cos(a), c[1] + (R(z) + o)*math.sin(a), z))
    m.lathe([(.335, .02), (.41, .68), (.41, .72), (.39, .72), (.325, .10), (0, .10)], (c[0], c[1], .06), dark, 20)
    for k in range(10):
        for s in (-1, 1): m.tube([at(2*math.pi*k/10 + s*t*.95, .10 + t*.62, .006) for t in [i/6 for i in range(7)]], .013, iron, 5)
    m.lathe([(.35, .0), (.385, .0), (.385, .05), (.36, .06)], (c[0], c[1], .04), iron, 20); m.lathe([(.40, .70), (.445, .70), (.462, .73), (.462, .79), (.445, .82), (.41, .82), (.395, .79), (.395, .70)], (c[0], c[1], .06), iron, 24); m.save(floor=.06)
def rock(w, d, h, y0, tint, light, z0=.12, seed=1, foam=False):
    """Round stones heaped to a point, as the old ones were drawn."""
    def make(n):
        m = Model(n); r = random.Random(seed); cy = y0; H = h - z0
        def stone(x, y, z, a, b, c, col, k):
            bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1); q = random.Random(k); cuts = [V((q.gauss(0, 1), q.gauss(0, 1), q.gauss(0, 1))).normalized() for _ in range(11)]
            for v in bm.verts:
                p = v.co.copy()
                for t in cuts: over = p.dot(t) - .80; p -= t*max(0, over)*.88
                v.co = V((x + p.x*a, y + p.y*b, max(z0 - .06, z + p.z*c)))
            m.add(bm, col)
        stone(0, cy + d*.04, z0 + H*.42, w*.31, d*.31, H*.60, light, seed); ring_ = 7
        for i in range(ring_): a = 2*math.pi*i/ring_ + .3; q = r.uniform(.85, 1.12); stone(math.cos(a)*w*.31, cy + math.sin(a)*d*.31, z0 + H*.17*q, w*.19*q, d*.19*q, H*.33*q, tint, seed*10 + i)
        for i in range(4): a = 2*math.pi*i/4 + 1.0; stone(math.cos(a)*w*.21, cy + math.sin(a)*d*.21, z0 + H*.47, w*.15, d*.15, H*.24, tint if i % 2 else light, seed*20 + i)
        m.save(floor=z0)
    return make
def hedge(n):
    m = Model(n); r = random.Random(4); wood = 'planks__8a5630'
    for a, b in (((-.49, -.99), (-.42, .99)), ((.42, -.99), (.49, .99)), ((-.45, -.99), (.45, -.92)), ((-.45, .92), (.45, .99))):
        for i in range(2): m.box((*a, .24 + i*.19), (*b, .42 + i*.19), wood, .015)
    for x in (-.45, .45):
        for y in (-.95, .95): m.box((x - .05, y - .05, .2), (x + .05, y + .05, .64), 'planks__6c4224', .015)
    m.quad([(-.43, -.93, .58), (.43, -.93, .58), (.43, .93, .58), (-.43, .93, .58)], 'plaster__5a4030'); hull(m, [(s*x, t*y, z) for s in (-1, 1) for t in (-1, 1) for x, y, z in ((.33, .84, .58), (.28, .80, 1.08), (.14, .72, 1.22))], 'flat__0d4440', .05, shade=.25); S = []
    for k, (z, o, tone) in enumerate(((.80, .47, .12), (.94, .46, .30), (1.08, .42, .46), (1.20, .34, .62), (1.30, .22, .80))):
        L = 2*(2*o + 1.9); c = round(L/.17)
        for i in range(c):
            t = i/c*4 + k*.03; w, l = o, .5 + o
            if t < 1: p, u = (-w + 2*w*t, -l), (0, -1)
            elif t < 2: p, u = (w, -l + 2*l*(t - 1)), (1, 0)
            elif t < 3: p, u = (w - 2*w*(t - 2), l), (0, 1)
            else: p, u = (-w, l - 2*l*(t - 3)), (-1, 0)
            S.append(((p[0] - u[0]*.17, p[1] - u[1]*.17, z + r.uniform(-.02, .02)), (u[0] + r.uniform(-.25, .25), u[1] + r.uniform(-.25, .25), .12), tone))
    for i in range(12): S.append(((r.uniform(-.08, .08), -.72 + i*.13, 1.34), (math.cos(i*2.4), math.sin(i*2.4), .35), .95))
    leaves(m, S, .24, .22, .62, high=1.6); m.save(floor=.25)

MAKERS = dict(o52_305=town_house, o52_306=timber_house, o52_0=center, o52_307=gym, o52_1=gate, o52_93=center_door, o52_260=leaf_door, o52_320=cottage_door, o52_304=cottage, o52_152=board_sign('glass'), o52_153=stone_sign, o52_156=bin_, o52_258=rock(1.0, 1.0, .66, 0, 'rock_grey__c08a62', 'rock_grey__f0a070', seed=2), o52_69=hedge)
if __name__ == '__main__': main(MAKERS)
