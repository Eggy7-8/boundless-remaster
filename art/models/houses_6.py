"""Nimbasa City: the mansion, the two sports halls, the musical theatre, the office house. bash convert/blend.sh art/models/houses_6.py [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from houses_35 import *
import houses_9
K8 = 1/cos(pi/8)
def tilt(x, y, z, lean=0, turn=0, roll=0): return put(x, y, z, Matrix.Rotation(radians(turn), 4, 'Z') @ Matrix.Rotation(radians(lean), 4, 'X') @ Matrix.Rotation(radians(roll), 4, 'Y'))      # lean < 0: the face that looks south turns up
def oct_(cx, cy, w, d): return ellipse(cx, cy, w*K8, d*K8, 8, pi/8)
def ribs(m, rings, r, mat, step=1):
    """Round bars up a dome: rings = plans with their heights [(P, z)]."""
    for i in range(0, len(rings[0][0]), step): m.tube([(*P[i], z) for P, z in rings], r, mat, 6)
def hoops(m, P, z, r, mat): m.tube([(*p, z) for p in P + P[:1]], r, mat, 6)
def shell(m, rings, mats):
    for a, b, c in zip(rings, rings[1:], mats): skin(m, [[(*p, z) for p in P] for P, z in (a, b)], c, True)

def mansion(n):
    m = Model(n); c = .5; X0, X1, Y0, Y1 = -4.5, 5.5, -2, 4.5
    cream, sand, brown, pale, taupe = map(stucco, 'e4d2aa cdb88c 6f6048 d2caca 8f8480'.split()); green, deep, bright = map(metal, '0b5a40 06402f 178a5c'.split()); dark = metal('333a50'); gold = metal('d6a63a'); red = metal('a82a2a'); glow = pane('ffd07a')
    low = [(x, 1.05, .78, 2.45) for x in (-3.8, -2.56, 3.56, 4.80)]; up = [(-3.55, 4.72, .92, 1.95), (4.55, 4.72, .92, 1.95)]; mid = (c, 4.12, 2.0, 2.85); H = [hole(*w) for w in low + up + [mid]] + [(-.44, 0, 1.44, 3.81)]
    wall(m, X0, X1, .25, 7.1, Y0, sand, H); blocks(m, X0 + .1, X1 - .1, .95, 3.95, Y0, [cream, stucco('ddc99c')], H, (.62, .37), .03, .016, seed=2); blocks(m, X0 + .1, X1 - .1, 4.05, 7.0, Y0, [cream, stucco('ddc99c')], H, (.62, .37), .03, .016, seed=3)
    for x, z, w, h in low + up: window(m, x, z, w, h, Y0, taupe, gold, glow, bars=(2, [.36, .70]), edge=.09, arch=w/2, head=False, out=.06)
    window(m, *mid, Y0, taupe, gold, glow, bars=(4, [.30, .62]), edge=.10, arch=.95, out=.06, thin=.03)
    # sides and back: brown fields between piers of pale stone
    for M, a, b, f in ((E, Y0, Y1, -X1), (W, -Y1, -Y0, X0), (N, -X1, -X0, -Y1)):
        wall(m, a, b, .25, 7.1, f, brown, M=M)
        for z, t in ((.25, .75), (3.55, 4.05), (6.75, 7.1)): m.box((a, f - .10, z), (b, f + .02, t), cream, .025, M=M)
        k = 3 if M is N else 2
        for i in range(k):
            q, w = a + (b - a)*(i + .5)/k, (b - a)/k - .5
            for z, t in ((1.0, 3.3), (4.3, 6.5)): m.box((q - w/2, f - .06, z), (q + w/2, f + .02, t), sand, .03, M=M); m.box((q - w/2 + .16, f - .09, z + .16), (q + w/2 - .16, f + .02, t - .16), cream, .03, M=M)
    sweep(m, [(1.75, Y0), (X1, Y0), (X1, Y1), (X0, Y1), (X0, Y0), (-.75, Y0)], soft([(.10, .19), (.10, .78), (.05, .86), (-.02, .86)], .02, 2), taupe, closed=False)
    # half-round towers on the sides, each with a gold lamp
    for s in (-1, 1):
        for y in (-1, 3.25):
            x = c + s*5.02; P = oct_(x + s*.02, y, .60, .72)
            for z, h, o in ((.19, .5, .10), (.69, .14, .05), (3.52, .34, .07), (6.82, .2, .06)): lid(m, [(x + (p - x)*(1 + o), y + (q - y)*(1 + o)) for p, q in P], z, h, pale, .035)
            lid(m, P, .6, 6.5, cream, .04)
            for i in range(8):
                T, L = edge_of(P[i], P[(i + 1) % 8])
                for z, t in ((.98, 3.4), (4.0, 6.7)): m.box((.12, -.045, z), (L - .12, .02, t), pale, .02, M=T)
            m.box((min(X0 - .94, X0) if s < 0 else X1, y - 1.02, 7.02), (X0 if s < 0 else X1 + .94, y + 1.02, 7.24), pale, .04)
        a, b = (X0 - .94, X0 + .1) if s < 0 else (X1 - .1, X1 + .94); m.box((a, Y0 - .02, 7.22), (b, Y1, 7.62), pale, .06); m.box((a - .05, Y0 - .07, 7.52), (b + .05, Y1 + .05, 7.70), cream, .04)
        for y in (-1, 3.5):
            x = c + s*5.5; m.lathe([(.33, 7.68), (.33, 7.80), (.25, 7.86)], (x, y, 0), gold, 8); m.lathe([(.25, 7.84), (.29, 8.50)], (x, y, 0), lamp('ffc24a'), 8); m.lathe([(.36, 8.46), (.36, 8.56), (.20, 8.72), (.07, 8.80), (.05, 8.88), (0, 8.9)], (x, y, 0), gold, 8)
            for i in range(8): t = pi*(i + .0)/4; bar(m, (x + .27*cos(t), y + .27*sin(t), 7.84), (x + .31*cos(t), y + .31*sin(t), 8.5), .022, gold)
    # green copper roof: a round gutter, seams, the vault with its fan window
    P = rect(X0, Y0, X1, Y1); sweep(m, P, soft([(0, 6.98), (.10, 7.0), (.16, 7.12), (.06, 7.24), (.10, 7.34), (.10, 7.72), (.16, 7.78), (.10, 7.90), (-.05, 7.93)], .03, 2), deep)
    A = rect(X0 + .02, Y0 + .02, X1 - .02, Y1 - .02); B = rect(-3.21, -.96, 4.21, 3.46); f = lambda t: (sin(t*pi/2), 1 - cos(t*pi/2))
    rows = [[(*V((*p, 0)).lerp(V((*q, 0)), f(1)[1]*k + 0).xy, 7.90 + .72*sin(k*pi/2)) for p, q in zip(A, B)] for k in (0, .25, .5, .75, 1)]; skin(m, rows, green, True); plate(m, B, 8.61, bright)
    for (p, q), (u, v) in zip(zip(A, A[1:] + A[:1]), zip(B, B[1:] + B[:1])):
        k = round(math.dist(p, q)/.62)
        for i in range(k + 1):
            a, b = V((*p, 0)).lerp(V((*q, 0)), i/k), V((*u, 0)).lerp(V((*v, 0)), i/k); m.tube([(*a.lerp(b, t).xy, 7.92 + .72*sin(t*pi/2)) for t in (0, .25, .5, .75, 1)], .045, bright if i % k else deep, 6)
    rim(m, B, 8.55, .13, deep, .06, .12)
    for x in (-2.3, 3.3): m.box((x - .62, -.5, 8.58), (x + .62, 3.0, 8.68), green, .04)
    ark = lambda r, h: [(c + r*cos(pi*i/16), 8.58 + h*sin(pi*i/16)) for i in range(17)]
    m.prism(ark(1.72, .98), -.70, 3.25, green, .03)
    for i in range(7): y = -.55 + i*.6; m.prism(ark(1.80, 1.07) + ark(1.62, .9)[::-1], y - .05, y + .05, bright, .02)
    m.prism(ark(1.90, 1.16) + ark(1.42, .74)[::-1], -.86, -.66, gold, .035); m.prism(ark(1.44, .76), -.74, -.70, pane('dfe6f4'), 0)
    for i in range(1, 6): t = pi*i/6; bar(m, (c + .3*cos(t), -.77, 8.6 + .16*sin(t)), (c + 1.5*cos(t), -.77, 8.6 + .78*sin(t)), .032, gold)
    m.prism(ark(.42, .26), -.82, -.72, gold, .02); m.box((c - 1.9, -.86, 8.54), (c + 1.9, -.66, 8.66), gold, .02)
    # the hood over the middle window, on two pillars, and small hoods
    hood = lambda x, w, y0, y1, z, h, t: m.prism([(x + w*cos(pi*i/14), z + h*sin(pi*i/14)) for i in range(15)] + [(x + (w - t)*cos(pi*i/14), z + (h - t)*sin(pi*i/14)) for i in range(14, -1, -1)], y0, y1, green, .05)
    hood(c, 1.66, -2.74, -1.9, 6.3, 1.52, .42); hood(c, 1.76, -2.86, -2.62, 6.3, 1.62, .16); m.box((c - .16, -2.92, 7.62), (c + .16, -2.5, 8.0), bright, .05)
    for x in (-3.55, 4.55): hood(x, .74, -2.32, -1.95, 6.22, .72, .17); hood(x, .80, -2.36, -2.26, 6.22, .78, .10); [m.box((x + s*.66 - .13, -2.30, 6.08), (x + s*.66 + .13, -1.98, 6.26), deep, .03) for s in (-1, 1)]
    for s in (-1, 1): x = c + s*1.36; m.box((x - .30, -2.62, 4.1), (x + .30, -2.0, 4.42), pale, .035); m.box((x - .24, -2.56, 4.4), (x + .24, -2.0, 6.1), pale, .05); m.box((x - .31, -2.68, 6.06), (x + .31, -2.0, 6.32), pale, .035); m.box((x - .12, -2.60, 4.6), (x + .12, -2.5, 5.92), taupe, .02)
    # red banners with the League's ring
    for x in (-1.94, 2.94):
        m.cyl((x - .68, -2.25, 7.02), (x + .68, -2.25, 7.02), .045, gold, 8); T = tilt(x, -2.25, 7.0, 8)
        for w, h0, y, col in ((.60, 2.16, 0, gold), (.52, 2.06, -.018, red)): m.prism([(-w, -h0), (0, -h0 + .42), (w, -h0), (w, 0), (-w, 0)], y - .03, y, col, .008, M=T)
        for a in (8, 188): ring(m, (0, -.05, -.92), .20, .40, .03, gold, 14, T, a, 164)
        disc(m, (0, -.05, -.92), .12, .035, gold, 14, T)
    # balcony: slab, railing, iron posts down to the ground
    D = [(-4.38, -2.0), (-4.38, -2.34), (-2.0, -2.34), (-1.32, -2.9), (-1.06, -3.72), (.5, -4.12), (2.06, -3.72), (2.32, -2.9), (3.0, -2.34), (5.38, -2.34), (5.38, -2.0)]
    m.prism(D, 3.94, 4.14, dark, .035, axis='z'); sweep(m, D, soft([(-.1, 0), (.06, 0), (.06, .12), (-.1, .12)], .02, 1), metal('4c5672'), closed=False, z=3.86)
    for p, q in zip(D[1:-1], D[2:-1]): m.rail((*p, 4.12), (*q, 4.12), .92, dark, post=.09, gap=.24, bar=.04, top=.10, posts=1.3, low=.14)
    for x in (-4.43, -3.18, -1.93, 2.95, 4.20, 5.45):
        top = 5.35 if x in (-4.43, 5.45) else 3.98; y = -2.26; m.lathe([(.17, .2), (.17, .5), (.10, .6), (.085, top - .2), (.13, top - .1), (.13, top)], (x, y, 0), dark, 10)
        if top > 5: m.ball((x, y, 5.44), .12, dark, n=2)
    # steps, pillars, the door
    for i in range(4): m.box((-1.5, -5.0 + i*.34, .15), (2.5, -2.0, .19 + .81*(i + 1)/4), taupe, .03); m.box((-1.46, -5.03 + i*.34, .19 + .81*(i + 1)/4 - .06), (2.46, -4.72 + i*.34, .20 + .81*(i + 1)/4), pale, .02)
    for s in (-1, 1): x = c + s*2.0; m.prism([(-5.0, .15), (-5.0, .42), (-3.9, 1.2), (-2.0, 1.2), (-2.0, .15)], x - .14, x + .14, pale, .04, axis='x')
    m.box((-.45, -3.9, .98), (1.45, -1.9, 1.03), red, .015)
    for s in (-1, 1): m.box((c + s*.89 - .04, -3.9, 1.01), (c + s*.89 + .04, -1.95, 1.045), gold, .01)
    for s in (-1, 1):
        x = c + s*1.56; m.box((x - .36, -4.02, .95), (x + .36, -3.36, 1.24), pale, .04); m.lathe([(.32, 1.22), (.32, 1.34), (.25, 1.42), (.235, 3.4), (.31, 3.52), (.31, 3.66)], (x, -3.68, 0), pale, 16)
        for i in range(8): t = pi*i/4; bar(m, (x + .245*cos(t), -3.68 + .245*sin(t), 1.48), (x + .235*cos(t), -3.68 + .235*sin(t), 3.36), .035, stucco('ece6e4'))
        m.box((x - .37, -4.04, 3.62), (x + .37, -3.34, 3.95), pale, .04); m.box((x - .27, -3.92, 4.1), (x + .27, -3.42, 5.28), pale, .04); m.box((x - .33, -3.98, 5.22), (x + .33, -3.36, 5.36), taupe, .03); m.lathe([(.33, 5.34), (.29, 5.44), (.12, 5.70), (.05, 5.80), (.07, 5.86), (0, 5.95)], (x, -3.68, 0), green, 8)
    dark_inside(m, -.44, 1.44, 1.0, 3.81, -2.02, -.5)
    for x in (-.56, 1.56): m.box((x - .13, -2.16, .98), (x + .13, -1.9, 3.8), pale, .03)
    m.box((-.72, -2.2, 3.74), (1.72, -1.9, 3.96), pale, .03)
    m.save(floor=.2)

def arena(n):
    m = Model(n); c, d = .5, .25; navy, blue2, cobalt, pale, silver, slate = map(metal, '04305a 0a5596 1c74bc c4ced6 dfe6ea 8a97a4'.split()); sky = [glass_('9cc2d6'), glass_('8ab4cc')]
    at = lambda k: oct_(c, d, 6.82*k, 6.49*k)
    # blue foot, slatted walls between posts, a drum that leans out
    lid(m, oct_(c, d, 7.5, 7.14), .7, .55, navy, .05); lid(m, oct_(c, d, 7.40, 7.04), 1.2, .42, blue2, .06); rim(m, oct_(c, d, 7.40, 7.04), 1.5, .14, cobalt, .05, .3)
    P = at(1); sweep(m, P, [(0, 1.5), (0, 4.4)], slate)
    for i, (a, b) in enumerate(zip(P, P[1:] + P[:1])):
        T, L = edge_of(a, b)
        for j in range(7):
            z = 1.72 + j*.35
            for q in range(4): m.box((.12 + q*(L - .24)/4 + .03, -.09, z), (.12 + (q + 1)*(L - .24)/4 - .03, .02, z + .28), pane('c9cdea') if j in (2, 5) else pale if j % 2 else silver, .035, M=T, segments=1)
        m.box((-.14, -.17, 1.6), (.14, .1, 4.3), slate, .04, M=T)
    Q = oct_(c, d, 6.90, 6.56); R = oct_(c, d, 7.24, 7.08); rim(m, Q, 4.12, .20, silver, .08, .3); rim(m, R, 5.86, .20, silver, .05, .3); lid(m, at(1.0), 4.2, .08, navy)
    for a, b, u, v in zip(Q, Q[1:] + Q[:1], R, R[1:] + R[:1]):
        a, b, u, v = V((*a, 4.3)), V((*b, 4.3)), V((*u, 5.9)), V((*v, 5.9)); k = 11
        m.quad([a.lerp(b, .0), b, v, u], navy); m.quad([u, v, b, a], navy)
        for j in range(k + 1): m.cyl(a.lerp(b, j/k), u.lerp(v, j/k), .15 if j % k == 0 else .085, silver, 8, 0)
        for t in (.42,): m.cyl(a.lerp(u, t), b.lerp(v, t), .06, pale, 8, 0)
    P1 = oct_(c, d, 6.80, 6.60); sweep(m, P1, [(.0, 5.2), (.36, 6.05)], slate, caps=False)
    # the dome: three rings of panes, ribs, an eye
    ring_ = [(oct_(c, d, 6.72*k, 6.40*k), z) for k, z in ((1, 5.25), (.86, 5.80), (.68, 6.42), (.50, 6.92), (.30, 7.40), (.13, 7.70))]; shell(m, ring_, [sky[0], sky[1], sky[0], sky[1], glass_('b8d8e4')])
    ribs(m, ring_, .10, silver); [hoops(m, p, z, .075, silver) for p, z in ring_[1:]]
    for i in range(8):
        for k0, k1 in ((0, 3),): m.tube([tuple((V((*p[i], z)) + V((*p[(i + 1) % 8], z)))/2) for p, z in ring_[k0:k1 + 1]], .05, pale, 6)
    m.lathe([(.98, 7.62), (.98, 7.80), (.72, 7.92), (0, 7.98)], (c, d, 0), silver, 8, start=22.5)
    # glazing that leans over the door
    a0, a1 = V((-1.75, -6.62, 4.12)), V((2.75, -6.62, 4.12)); b0, b1 = V((-1.75, -7.14, 6.02)), V((2.75, -7.14, 6.02)); T = put(.5, -6.60, 4.12, Matrix.Rotation(math.atan2(.50, 1.9), 4, 'X')); L = math.hypot(.5, 1.9)
    m.box((-2.26, -.10, -.06), (2.26, .24, L + .06), silver, .05, M=T)
    for i in range(4): x = -2.08 + i*1.04; m.box((x + .05, -.14, .12), (x + .99, -.04, L - .12), pane('8fc4d6'), .03, M=T); m.box((x + .12, -.155, L*.62), (x + .92, -.10, L - .2), pane('d4f0f6'), .02, M=T)
    # the door in its blue frame
    doorway(m, -.85, 1.85, .5, 3.10, -9, -4.6)
    y = -7.23
    for s in (-1, 1): m.box((.5 + s*1.36 - .02*s, y, .7), (.5 + s*1.90, -5.6, 3.9), blue2, .07); m.box((.5 + s*1.33, y - .08, .7), (.5 + s*1.98, -6.2, 1.55), navy, .05); m.box((.5 + s*1.56, y - .05, 1.62), (.5 + s*1.72, y + .1, 3.0), lamp('58d8ff'), .03)
    m.box((-1.40, y, 3.08), (2.40, -5.4, 4.1), blue2, .08); m.box((-1.46, y - .1, 3.92), (2.46, -5.4, 4.2), cobalt, .05); m.box((-.70, y - .05, 3.30), (1.70, y + .1, 3.72), navy, .04)
    for i in range(3): m.box((-.52 + i*.72, y - .09, 3.42), (.08 + i*.72, y, 3.60), lamp('9fe8ff'), .02)
    dark_inside(m, -.85, 1.85, .87, 3.10, y + .1, -4.6)
    # six bent neon tubes beside it
    for s in (-1, 1):
        for i in range(3):
            A = V((.5 + s*(4.21 + .953*i), -7.27, .70)); B = V((.5 + s*(8.11 + .953*i), -.56, .70)); h = ((0, 0), (.05, .8), (.16, 1.65), (.32, 2.4), (.44, 2.62), (.56, 2.62), (.68, 2.4), (.84, 1.65), (.95, .8), (1, 0)); q = [A.lerp(B, t) + V((0, 0, z)) for t, z in h]
            fine_ = [q[0]]
            for a, b in zip(q, q[1:]): fine_ += [a.lerp(b, .5), b]
            m.tube(fine_, .11, navy, 8)
            m.tube([p + (V((-s*.03, -.05, .02))) for p in fine_[1:12]], .118, lamp('2f3cff'), 8); m.tube([p + V((-s*.03, -.06, .025)) for p in fine_[4:8]], .13, lamp('38e8ff'), 8)
            for p in (A, B): m.box((p.x - .24, p.y - .24, .60), (p.x + .24, p.y + .24, .80), blue2, .04)
    m.save(floor=.7)
def glass_(c): return 'glass__' + c

def court(n):
    m = Model(n); F = lambda r, k=1: ellipse(0, 0, r*k, r*.975*k, 16, pi/16); blue1, deep_, cobalt = map(metal, '1a7ab4 0a4a78 58b4e0'.split()); yellow = metal('e6cc1c'); dome_ = metal('1532b0'); mid_ = metal('0e2488'); crimson = metal('c41060'); wine = metal('7a0a40'); wallc = [metal('b8d4e4'), metal('a4c6da')]; seam = metal('6f93aa')
    # wall: 16 swelling shells between seams, two bands at the foot
    for z, h, r, c in ((.25, .42, 6.98, wallc[1]), (.66, .10, 6.92, seam), (.74, .40, 6.90, wallc[0])): lid(m, F(r), z, h, c, .05)
    prof = [(6.72, 1.12), (6.76, 1.6), (6.55, 2.2), (6.1, 2.8), (5.62, 3.18)]; skin(m, [[(*p, z) for p in F(r - .06)] for r, z in prof], seam, True)
    for i in range(16):
        if i in (11, 12) and False: continue
        for j in (0, .5):
            rows = []
            for r, z in prof: P = F(r); a, b = V((*P[i], z)), V((*P[(i + 1) % 16], z)); rows.append([a.lerp(b, j + .025), a.lerp(b, j + .25) + V((a.x + b.x, a.y + b.y, 0)).normalized()*.05, a.lerp(b, j + .475)])
            skin(m, [list(r) for r in rows][::1], wallc[(i + int(j*2)) % 2])
    rim(m, F(5.62), 3.14, .20, metal('dff0f8'), .10, .3)
    # the dome in rings of colour, neon between them
    r_ = [(5.52, 3.24), (4.9, 3.62), (4.2, 3.98), (3.4, 4.32), (2.66, 4.56)]; shell(m, [(F(r), z) for r, z in r_], [dome_, mid_, dome_, mid_]); plate(m, F(2.66), 4.56, yellow)
    for r, z in ((5.1, 3.53), (3.62, 4.26)): m.tube([(*p, z) for p in ellipse(0, 0, r, r*.975, 64) + [(r, 0)]], .085, lamp('30e6f0'), 8)
    m.lathe([(2.66, 4.50), (2.66, 4.68), (2.1, 4.95)], (0, 0, 0), yellow, 48); m.lathe([(2.1, 4.93), (2.02, 5.01), (1.86, 5.02), (1.80, 4.98)], (0, 0, 0), metal('8f8410'), 48); m.lathe([(1.82, 4.98), (1.3, 5.14)], (0, 0, 0), yellow, 48); m.lathe([(1.32, 5.1), (1.30, 5.18), (1.18, 5.2)], (0, 0, 0), metal('8f8410'), 48); m.lathe([(1.2, 5.17), (.7, 5.30), (0, 5.35)], (0, 0, 0), blue1, 48); m.lathe([(.55, 5.31), (.35, 5.37), (0, 5.39)], (0, 0, 0), cobalt, 32)
    # two wings: a lattice between two bent rails
    for s in (-1, 1):
        k = 14; out, inn = [], []
        for i in range(k + 1):
            t = pi*i/k; y = -6.05*cos(t); q = sin(t)**.8 if 0 < i < k else 0; out.append(V((s*(1.62 + 3.75*q), y, 1.85 + 4.55*q))); inn.append(V((s*(1.95 + 1.95*q), y*.985, 2.35 + 2.35*q)))
        n_ = V((-s*.62, 0, .78))*.0
        m.tube(out, .27, blue1, 10); m.tube([p + V((s*.10, 0, .13)) for p in out], .16, cobalt, 8); m.tube(inn, .15, blue1, 8)
        for i in range(2, k - 1): m.cyl(out[i], inn[i], .11, cobalt, 8, 0)
        skin(m, [[a.lerp(b, .5) for a, b in zip(out, inn)], inn], deep_); skin(m, [inn, [a.lerp(b, .5) for a, b in zip(out, inn)]], deep_); skin(m, [out, [a.lerp(b, .5) for a, b in zip(out, inn)]], deep_); skin(m, [[a.lerp(b, .5) for a, b in zip(out, inn)], out], deep_)
        for p in (out[0], out[-1]): m.ball(p, .33, blue1, n=2)
    # door
    doorway(m, -1.2, 1.2, .2, 2.45, -9, -4.3); y = -6.98
    for s in (-1, 1): m.box((s*1.18, y, .2), (s*1.58, -5.4, 2.5), crimson, .06); m.box((s*1.14, y - .05, .2), (s*1.63, -5.6, .55), wine, .04)
    m.box((-1.66, y - .08, 2.42), (1.66, -5.1, 3.04), crimson, .08); m.box((-1.5, y - .13, 2.58), (1.5, y + .1, 2.84), wine, .03)
    for i in range(5): m.box((-1.32 + i*.55, y - .17, 2.65), (-.88 + i*.55, y, 2.77), lamp('ffd2ea'), .02)
    dark_inside(m, -1.2, 1.2, .29, 2.45, y + .1, -4.3)
    m.save(floor=.22)

def spline(P, k=6):
    P = [V(p) for p in P]; Q = [2*P[0] - P[1]] + P + [2*P[-1] - P[-2]]; out = []
    for a, b, c, d in zip(Q, Q[1:], Q[2:], Q[3:]): out += [.5*((2*b) + (c - a)*t + (2*a - 5*b + 4*c - d)*t*t + (3*b - a - 3*c + d)*t**3) for t in [i/k for i in range(k)]]
    return out + [P[-1]]
WORD = [[(8, 92), (14, 101), (28, 103), (46, 90), (55, 70), (52, 54)], [(26, 48), (36, 22), (52, 16), (68, 26), (84, 48)], [(84, 48), (106, 30), (132, 12)], [(132, 12), (118, 50), (92, 102)], [(114, 66), (106, 92), (113, 102), (127, 92), (136, 68)], [(136, 68), (132, 98)], [(164, 68), (150, 70), (148, 80), (156, 90), (152, 101), (140, 102)], [(168, 74), (161, 96), (168, 101)], [(194, 72), (182, 78), (178, 94), (184, 102), (197, 95)], [(218, 74), (205, 78), (200, 94), (207, 101), (216, 88)], [(220, 72), (215, 99)], [(250, 50), (232, 94), (238, 103)]]
def theatre(n):
    m = Model(n); D = lambda r: ellipse(0, 0, r, r, 28, pi/28); coal, soot, ash = map(metal, '2b2d33 1c1e26 565a62'.split()); g0, g1, g2 = map(metal, '00543e 009468 1fd49a'.split()); hot, wine = metal('d80a5c'), metal('7e0434'); neon = [lamp(c) for c in '8a3cff 6a7cff 4ec8ff 5cffd0 7cf060 d8f23c ffc63a ff8a3a'.split()]
    # dark drum with fields, green cornice, green roof
    lid(m, D(7.42), .3, 2.5, coal, .04); rim(m, D(7.42), .3, .3, soot, .10, .2)
    for i, (a, b) in enumerate(zip(D(7.42), D(7.42)[1:] + D(7.42)[:1])):
        T, L = edge_of(a, b)
        if abs(a[0] + b[0])/2 < 2.2 and a[1] < 0: continue
        m.box((.14, -.07, .78), (L - .14, .02, 1.62), ash if i % 2 else soot, .03, M=T); m.box((.14, -.07, 1.74), (L - .14, .02, 2.56), soot if i % 2 else ash, .03, M=T); m.box((L/2 - .16, -.10, 1.10), (L/2 + .16, .0, 1.30), soot, .02, M=T); m.box((-.05, -.10, .6), (.05, .04, 2.75), soot, .02, M=T)
    sweep(m, D(7.42), soft([(-.2, 2.62), (.10, 2.62), (.24, 2.86), (.24, 3.14), (.10, 3.40), (-.1, 3.46)], [0, .06, .14, .14, .08, 0], 3), g0); sweep(m, D(7.42), soft([(.18, 2.92), (.31, 2.92), (.31, 3.08), (.18, 3.08)], .05, 2), g2); sweep(m, D(7.3), soft([(-.2, 3.4), (.05, 3.42), (.05, 3.74), (-.3, 3.86)], .06, 2), g1)
    shell(m, [(D(r), z) for r, z in ((7.1, 3.8), (6.2, 4.3), (4.9, 4.95), (3.2, 5.4))], [g0, metal('00664a'), g0]); ribs(m, [(D(r), z) for r, z in ((7.1, 3.8), (6.2, 4.3), (4.9, 4.95), (3.4, 5.35))], .085, g1, 2)
    doorway(m, -1.36, 1.36, .25, 2.72, -9, -5.4)
    # entrance: a green bent pipe over a dark porch
    pipe = [V((x, -7.62, z)) for x, z in soft([(-1.58, .3), (-1.58, 2.86), (1.58, 2.86), (1.58, .3)], .62, 6)]; m.tube(pipe, .31, g0, 14); m.tube([p + V((0, -.13, 0)) + V((-p.x*.03, 0, 0)) for p in pipe], .235, g1, 12); m.tube([p + V((0, -.29, .02)) for p in pipe], .10, g2, 8)
    for s in (-1, 1): m.lathe([(.42, .28), (.42, .5), (.34, .56)], (s*1.58, -7.62, 0), g0, 14); m.box((s*1.35, -7.4, .3), (s*1.9, -5.7, 2.9), coal, .03)
    m.box((-1.7, -7.45, 2.6), (1.7, -5.8, 2.95), coal, .04); dark_inside(m, -1.36, 1.36, .5, 2.72, -7.5, -5.4); m.box((-1.36, -7.9, .28), (1.36, -7.2, .5), ash, .03)
    # eight sound meters, tall beside the door
    for s in (-1, 1):
        for i, h in enumerate((3.2, 2.7, 2.2, 1.7)):
            x, y = s*(2.5 + i), -7.75 + .5*i; m.lathe([(.44, .3), (.44, .62), (.34, .78), (0, .78)], (x, y, 0), coal, 8, .02, start=22.5); k = round((h - .78)/.36)
            for j in range(k): z = .82 + j*(h - .8)/k; m.box((x - .235, y - .235, z), (x + .235, y + .235, z + (h - .8)/k - .06), [lamp('66e84c'), lamp('58d8a8'), lamp('8a48f0'), lamp('c438d8'), lamp('8a48f0'), lamp('4cb0ff'), lamp('58dcff')][min(6, j*7//k)], .05)
            m.box((x - .16, y - .16, .7), (x + .16, y + .16, h - .1), soot, .02); m.box((x - .26, y - .26, h - .08), (x + .26, y + .26, h), soot, .03)
    # the light ring round the roof, on struts
    tube_ = [V((7.62*sin(t), -7.62*cos(t), 5.15 - .92*cos(t + .35))) for t in [2*pi*i/64 for i in range(65)]]
    for i in range(0, 64, 4): m.tube(tube_[i:i + 5], .235, neon[abs((i//4 + 3) % 16 - 8) % 8], 10); p = tube_[i]; bar(m, p, (p.x*.93, p.y*.93, 3.75), .05, ash)
    for i in range(0, 64, 4): p = tube_[i]; q = (tube_[i + 1] - p).normalized()*.09; m.cyl(p - q, p + q, .275, coal, 12, .02)
    # domes: the great light blue one with rings, the small one
    def globe(c, r, col, bands, lo=-55):
        prof = [(r*cos(radians(a)), r*sin(radians(a))) for a in range(lo, 90, 8)] + [(0, r)]; m.lathe(prof, c, col, 40)
        for a, w, b in bands: m.lathe([(r*cos(radians(a - w)) - .02, r*sin(radians(a - w))), (r*1.02*cos(radians(a - w*.6)), r*1.02*sin(radians(a - w*.6))), (r*1.02*cos(radians(a + w*.6)), r*1.02*sin(radians(a + w*.6))), (r*cos(radians(a + w)) - .02, r*sin(radians(a + w)))], c, b, 40)
    globe((.25, 0, 7.88), 3.74, metal('0a94ea'), [(-4, 2.6, lamp('5afcff')), (7, 2.0, metal('0b50d8')), (15, 2.6, lamp('5afcff')), (30, 2, metal('2aa8f0')), (44, 2, metal('2ab4f0')), (58, 2.4, metal('34c4ee')), (76, 7, metal('48dcee'))])
    globe((-4.94, -1.95, 6.12), 2.48, metal('0c3ce0'), [(10, 3, metal('2a64f4')), (34, 2.5, metal('2a64f4')), (58, 3, metal('3f86f8'))])
    # the red tower that leans to the west
    a, b = V((-5.40, 3.37, 3.7)), V((-7.75, 3.37, 11.9)); d = (b - a).normalized(); T = lambda t: Matrix.Translation(a.lerp(b, t)) @ Matrix.Rotation(-math.atan2(-d.x, d.z), 4, 'Y')
    for t0, t1, w in ((0, .48, 1.75), (.48, .80, 1.05), (.80, 1.0, .5)): truss(m, [a.lerp(b, t0), a.lerp(b, t1)], w, hot, (0, 1, 0), .8, .10 if w > .6 else .07)
    for t, w, h in ((.52, 1.05, .9), (.80, .66, .5)):
        M = T(t); m.box((-w, -w, -h/2), (w, w, h/2), wine, .06, M=M); m.box((-w - .12, -w - .12, -h/2 - .1), (w + .12, w + .12, -h/2 + .08), hot, .05, M=M); m.box((-w - .12, -w - .12, h/2 - .08), (w + .12, w + .12, h/2 + .1), hot, .05, M=M)
        for G in (None, E, N, W): [m.box((-w + .1 + i*(2*w - .2)/4 + .04, -w - .05, -h/2 + .16), (-w + .1 + (i + 1)*(2*w - .2)/4 - .04, -w + .05, h/2 - .16), hot, .03, M=join(M, G)) for i in range(4)]
    m.cyl(b, b.lerp(b + d, 1.35), .16, hot, 10, .02, r2=.03); m.ball(b + d*1.35, .10, lamp('ff6a8a'), n=2)
    # loudspeaker, a box that looks up to the south-east
    n_ = V((.55, -.55, .63)).normalized(); M = Matrix.Translation(V((4.95, -.95, 7.75))) @ n_.to_track_quat('Z', 'Y').to_matrix().to_4x4(); tan, tan2, sea, sea2 = metal('b4aa9a'), metal('ece2d0'), metal('00607c'), metal('00a4d0')
    m.box((-1.45, -1.45, -2.2), (1.45, 1.45, 1.05), tan, .10, M=M); [m.box((-1.52, -1.52, z), (1.52, 1.52, z + .22), tan2, .05, M=M) for z in (-1.7, -.6, .5)]
    m.lathe([(1.3, 1.0), (1.3, 1.95), (1.18, 2.05), (1.0, 2.05), (.92, 1.86)], (0, 0, 0), tan2, 6, .03, M=M); m.lathe([(1.02, 1.86), (.72, 1.72), (.70, 1.70)], (0, 0, 0), sea, 24, M=M); m.lathe([(.78, 1.74), (.62, 1.82), (.44, 1.64)], (0, 0, 0), lamp('38cdf6'), 24, M=M); m.lathe([(.46, 1.65), (.3, 1.8), (0, 1.88)], (0, 0, 0), sea, 20, M=M)
    # the red arcade cabinet, on its back
    M = tilt(4.75, -3.65, 7.35, -28, 32, 24)
    S = [(-.95, -1.75), (-.95, -.35), (-1.35, -.25), (-1.35, .05), (-.55, .35), (-.35, 1.35), (-.75, 1.45), (-.75, 1.9), (.85, 1.9), (.85, -1.75)]
    for s in (-1, 1): m.prism(S, s*1.02 - .09, s*1.02 + .09, hot, .05, axis='x', M=M)
    m.prism([(y*.93 + .02, z*.96) for y, z in S], -.95, .95, wine, .03, axis='x', M=M); m.quad([(-.75, -.47, .45), (.75, -.47, .45), (.75, -.33, 1.28), (-.75, -.33, 1.28)], ink, M=M)
    m.box((-.70, -.60, .48), (.70, -.40, 1.24), pane('6a86a0'), .03, M=M @ tilt(0, 0, 0, -8)); m.box((-.85, -.80, 1.48), (.85, -.70, 1.84), lamp('ffd24a'), .03, M=M)
    for x, col in ((-.5, 'ffcf3a'), (.1, 'ffcf3a'), (.5, 'ffa02a')): m.cyl((x, -1.0, .12), (x, -1.02, .34), .11, lamp(col), 12, .02, M=M)
    for x in (-.45, .45): m.box((x - .24, -1.0, -1.15), (x + .24, -.92, -.75), lamp('ffb83a'), .03, M=M)
    # stars
    orange, green_ = lamp('ff9a1e'), lamp('8cf01c'); edge_ = metal('ff5a00')
    for T_, r in ((tilt(-3.55, -5.25, 6.0, -24, 0, 14), 2.15), (tilt(-1.0, -4.35, 7.55, -24, 0, -20), 1.95)): star(m, 0, .16, 0, r, edge_, M=T_ @ Matrix.Diagonal((1, 2.4, 1, 1))); star(m, 0, -.10, 0, r*.86, orange, M=T_)
    T_ = tilt(2.2, -7.05, 5.75, -30, 0, 10); star(m, 0, .06, 0, .92, metal('4c9a08'), M=T_ @ Matrix.Diagonal((1, 1.6, 1, 1))); star(m, 0, -.08, 0, .74, green_, M=T_)
    def spark(x, y, z, r):
        P = [(q*sin(i*pi/8), q*cos(i*pi/8)) for i in range(16) for q in (r*(1 if i % 8 == 0 else .84 if i % 4 == 0 else .30 if i % 2 == 0 else .24),)]; T_ = tilt(x, y, z, -34); m.prism(P, -.07, .07, lamp('fff0a0'), .02, M=T_, segments=1); m.prism([(a*1.10, b*1.10) for a, b in P], .06, .20, metal('d8b440'), .02, M=T_, segments=1); m.cyl((x, y + .2, z - .1), (x*.96, y*.90 + .1, z - 1.0), .05, ash, 6)
    for s in (-1, 1): spark(s*5.6, -5.95, 4.82, 1.02); spark(s*3.62, -7.55, 4.86, 1.02)
    spark(3.75, -6.55, 7.35, 1.95)
    # the sign: a violet disc, the ball with a note's flag, an arc of stars
    T_ = tilt(-.12, -6.55, 5.95, -30); disc(m, (0, .12, 0), 2.62, .24, metal('6e1474'), 40, T_); ring(m, (0, 0, 0), 2.36, 2.70, .22, lamp('e63cf0'), 40, T_); disc(m, (0, -.10, 0), 2.36, .05, metal('9a1ca0'), 40, T_)
    B = join(T_, put(.42, -.14, -.22)); disc(m, (0, 0, 0), 1.34, .10, wine, 32, B)
    for a in (-6, 174): ring(m, (0, -.09, 0), .50, 1.26, .12, lamp('ff2a86'), 18, B, a, 172)
    disc(m, (0, -.09, 0), .34, .14, lamp('ff6ab0'), 6, B); m.prism([(1.02, .2), (1.26, .2), (1.62, 2.0), (.62, 1.36), (.66, 1.12), (1.22, 1.40)], -.24, -.02, lamp('ff2a86'), .03, M=B)
    for i, r in enumerate((.34, .38, .44, .54, .66)): t = radians(212 - i*30); star(m, 1.86*cos(t), -.22, 1.86*sin(t), r, lamp('ffe63a'), M=T_)
    def at(px, py, o):
        x = -3.2 + px/255*5.4; k = 1 - ((x + .5)/2.78)**2; u = (104 - py)/255*5.4*1.0; return V((x, -8.05 - 1.0*k + .5*u - o*.8, 3.95 + .80*k + .87*u - o*.0))
    for w in WORD:
        q = spline([(*p, 0) for p in w], 6); L = len(q)
        for r, o, col in ((.155, -.06, metal('3a0474')), (.085, .11, lamp('a24cff'))): m.tube([at(p.x, p.y, o) for p in q], [r*(1.25 if w is WORD[0] else 1)*(.6 + .4*min(1, min(i, L - 1 - i)/3)) for i in range(L)], col, 8)
    p = at(174, 54, .12); star(m, 0, 0, 0, .30, lamp('a24cff'), M=tilt(*p, -30))
    for px in (30, 120, 220): p = at(px, 100, -.1); bar(m, p, (p.x, -7.35, 3.2), .05, coal)
    m.save(floor=.3)

MAKERS = dict(o6_0=houses_9.center, o6_93=town.center_door, o6_108=mansion, o6_109=arena, o6_110=court, o6_111=theatre, o6_147=gate, o6_151=town.board_sign('green'), o6_152=town.board_sign('glass'), o6_153=town.stone_sign, o6_24=fountain, o6_261=grey_door, o6_440=concourse, o6_94=office)
if __name__ == '__main__': main(MAKERS)
