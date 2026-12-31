"""The Battle Subway's eight trains, their noses in the gates."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rooms_7 import *

P = lambda c: 'metal_painted__' + c
X = lambda u: (u - 32)*.0517
Y = lambda v: 1.71 - v*.0519
dark, coal, amber = P('2c2e3c'), P('3c3e4c'), 'lamp__ffdc3c'
def plate(m, pts, mat, y, deep=.06, bevel=.012): m.prism([(X(u), Y(v)) for u, v in pts], y - deep, y + .10, mat, bevel, segments=1)
def box(m, u0, v0, u1, v1, mat, y, deep=.06, bevel=.014): m.box((X(u0), y - deep, Y(v1)), (X(u1), y + .10, Y(v0)), mat, bevel, segments=1)
def pane(m, u0, v0, u1, v1, y, rubber=dark):
    """Glass set back in a rubber frame, two calm bands of light on it."""
    f = 1.1
    for a in ((u0 - f, v0 - f, u0, v1 + f), (u1, v0 - f, u1 + f, v1 + f), (u0, v0 - f, u1, v0), (u0, v1, u1, v1 + f)): box(m, *a, rubber, y, .075)
    m.quad([(X(u0), y - .035, Y(v1)), (X(u1), y - .035, Y(v1)), (X(u1), y - .035, Y(v0)), (X(u0), y - .035, Y(v0))], 'glass__5a6484')
    h = v1 - v0
    for a, w in ((.18, .20), (.52, .08)):
        W = u1 - u0; Q = clip([(X(u0 + W*a), Y(v1)), (X(u0 + W*(a + w)), Y(v1)), (X(u0 + W*(a + w) + h*.45), Y(v0)), (X(u0 + W*a + h*.45), Y(v0))], rect(X(u0), Y(v1), X(u1), Y(v0)))
        if Q: m.quad([(x, y - .038, z) for x, z in Q], 'glass__8792b4')
def lamps(m, spots, y):
    for u0, v0, u1, v1 in spots: box(m, u0 - .9, v0 - .9, u1 + .9, v1 + .9, dark, y, .075); box(m, u0, v0, u1, v1, amber, y, .10)
def face(m, kind, c, body, y=0):
    """The nose: every line has its own."""
    k = P(c); low = P(tone(body, .86))
    if kind == 'three':
        box(m, 4, 1, 60, 7, dark, y); box(m, 27, 2.5, 37, 5.5, coal, y, .075)
        for a in ((4.5, 10, 20, 35), (25.5, 10, 38.5, 30), (44, 10, 59.5, 35)): pane(m, *a, y)
        box(m, 14, 39, 50, 46, k, y, .08); box(m, 3, 39, 14, 46, dark, y, .07); box(m, 50, 39, 61, 46, dark, y, .07); lamps(m, [(4.8, 41, 7.4, 44.5), (9.6, 41, 12.2, 44.5), (51.8, 41, 54.4, 44.5), (56.6, 41, 59.2, 44.5)], y)
    if kind == 'visor':
        plate(m, rounded([(3, 37), (61, 37), (61, 3), (3, 3)], 2, 3), dark, y, .05); box(m, 10, 6, 54, 8, coal, y, .06); pane(m, 6, 12, 35, 32, y - .01); pane(m, 41, 12, 58, 32, y - .01)
        plate(m, [(17, 45.5), (47, 45.5), (56, 37.5), (8, 37.5)], k, y, .09); plate(m, [(4, 45.5), (18, 45.5), (13, 38), (4, 38)], dark, y, .07); plate(m, [(46, 45.5), (60, 45.5), (60, 38), (51, 38)], dark, y, .07); lamps(m, [(5.4, 40.6, 12, 43.6), (52, 40.6, 58.6, 43.6)], y - .02)
    if kind == 'single':
        box(m, 5, 1, 41, 7, dark, y); box(m, 43, 1, 59, 7, dark, y); pane(m, 5.5, 12, 58.5, 32, y); box(m, 4, 34.5, 60, 37, k, y, .09); box(m, 14.5, 42, 49, 45, k, y, .08); box(m, 27, 39, 37, 41, coal, y, .09)
        for s in (4, 50): box(m, s, 39, s + 11, 46, P('9ca2a8'), y, .08)
        lamps(m, [(6, 41, 12.6, 44.4), (52, 41, 58.6, 44.4)], y - .02)
    if kind == 'split':
        box(m, 4, 1, 32, 7, dark, y); box(m, 35, 1, 60, 7, dark, y); box(m, 41, 2.6, 51, 5.4, coal, y, .075); pane(m, 4.5, 12, 20, 34, y); pane(m, 26, 12, 59.5, 27.5, y); box(m, 22, 31, 61, 37, k, y, .09); box(m, 3, 39, 61, 46, dark, y); lamps(m, [(5.5, 41, 14.5, 44), (48.5, 41, 58, 44)], y)
    if kind == 'swoop':
        plate(m, rounded([(4, 36), (23, 36), (24, 29), (60, 29), (60, 3), (4, 3)], [1, 1, 0, 1, 2, 2], 2), dark, y, .05); pane(m, 7, 12, 19.5, 32, y - .01); pane(m, 27, 12, 57, 26, y - .01); box(m, 41, 5.5, 54, 9, coal, y, .06)
        plate(m, [(17, 44), (46, 44), (51, 39.5), (61, 39.5), (61, 33.5), (47, 33.5), (43, 39.5), (13, 39.5)], k, y, .09); plate(m, [(4, 46), (18, 46), (13, 40), (4, 40)], dark, y, .07); plate(m, [(46, 46), (60, 46), (60, 40), (51, 40)], dark, y, .07); lamps(m, [(6, 41.8, 12.6, 44.6), (51.6, 41.8, 58.4, 44.6)], y - .02)
    if kind == 'express':
        box(m, 24, 1, 40, 7, dark, y); box(m, 4, 7.2, 60, 8.6, k, y, .08); plate(m, [(17, 33), (47, 33), (60, 28), (60, 9), (4, 9), (4, 28)], dark, y, .05); pane(m, 6, 12.5, 23.5, 20.5, y - .01); pane(m, 27, 12.5, 37.5, 20.5, y - .01); pane(m, 41, 12.5, 58, 20.5, y - .01); lamps(m, [(8, 25, 19, 27.4), (45, 25, 56, 27.4)], y - .01)
        plate(m, [(19, 41), (46, 41), (60, 34), (60, 30), (47, 33.5), (17, 33.5), (4, 30), (4, 34)], k, y, .09); box(m, 51, 41.6, 57.6, 44.6, coal, y, .07)
    # coupler, bumper bar, apron
    box(m, 0, 49, 64, 53, dark, y, .12); box(m, 25, 47.6, 39, 55, coal, y, .24, .03); m.cyl((0, y - .22, Y(51.4)), (0, y - .36, Y(51.4)), .13, steel, 12, .02); plate(m, [(9, 63.8), (55, 63.8), (62, 54), (2, 54)], low, y, .07, .02); plate(m, [(19, 63.9), (45, 63.9), (41, 59), (23, 59)], dark, y, .085)
def train(m, T, kind, c, white):
    body = 'e2e8ea' if white else 'a4aaac'; b, d, e = P(body), P(tone(body, .72)), P(tone(body, 1.12)); a = On(m, T); L = 9.0; w = 1.70
    R = [(-1.655, -1.0), (1.655, -1.0), (1.70, -.6), (w, 1.15), (1.62, 1.62), (1.38, 1.86), (.9, 1.95), (-.9, 1.95), (-1.38, 1.86), (-1.62, 1.62), (-w, 1.15), (-1.70, -.6)]
    a.prism(R, .06, L, b, .03); a.prism([(x*.965, z*.985 if z > 0 else z*.97) for x, z in R], .0, .3, b, .05)
    a.prism([(X(1), Y(64)), (X(63), Y(64)), (X(63.4), Y(30)), (X(60), Y(.5)), (X(4), Y(.5)), (X(.6), Y(30))], -.02, .5, b, .05); face(a, kind, c, body)
    for y in (2.1, 6.9): a.box((-1.25, y - .9, -1.62), (1.25, y + .9, -1.0), dark, .05)      # bogies
    for s in (-1, 1):
        S = Matrix.Diagonal((s, 1, 1, 1)); q = On(a, S); k = dict(bevel=.012, segments=1); q.box((w - .06, .35, .38), (w + .025, L - .02, 1.11), P(c), **k); q.box((w - .06, .35, .33), (w + .035, L - .02, .385), e, **k); q.box((w - .06, .35, 1.105), (w + .035, L - .02, 1.16), e, **k); q.box((w - .06, .3, -.98), (w + .03, L - .02, -.80), d, **k)
        q.box((w - .05, .42, -.80), (w + .04, .50, 1.55), d, **k); q.box((w - .05, 1.22, -.80), (w + .04, 1.30, 1.55), d, **k); q.box((w - .03, .55, .10), (w + .045, 1.17, 1.42), dark, **k); q.box((w - .03, .62, .17), (w + .052, 1.10, 1.35), 'glass__6a7494', .006); q.box((w - .03, .60, -.35), (w + .06, .66, -.02), steel, .01)
        for y in (2.55, 5.55, 8.1):      # sliding doors between the panels
            for j in (0, 1): q.box((w - .05, y + j*.46 - .45, -.78), (w + .035, y + j*.46 - .015, .30), e if white else P('b4babc'), **k)
        for y in (1.55, 3.55, 6.55): q.box((w - .05, y, -.55), (w + .03, y + (.42 if y < 2 else 1.4), .16), P(tone(body, .92)), .02, segments=1)
        q.tube([(w - .22, .1, 1.70), (w - .22, L, 1.70)], .035, d, 6)
    a.box((-.82, 2.1, 1.92), (.82, 4.7, 2.27), P('6c7476'), .05); a.box((-.72, 2.22, 2.24), (.72, 4.58, 2.33), P('8a9294'), .03)
    for i in range(3): a.box((-.52, 2.55 + i*.68, 2.30), (.52, 2.95 + i*.68, 2.345), P('565e62'), .01, segments=1)
    for i in range(5): a.box((-.88, 5.4 + i*.62, 1.93), (.88, 5.55 + i*.62, 1.975), d, .01, segments=1)
def trains(m):
    lengths = iter((7.378, 8.10, 8.249, 8.36, 8.844, 8.509, 8.992, 8.955))
    for (x0, y0), (x1, y1), kind, c, white in (((9.37, -14.68), (11.98, -12.64), 'three', '0f8050', 0), ((16.26, -6.23), (17.15, -3.04), 'visor', '14c884', 1), ((15.74, 7.65), (16.9, 4.55), 'single', 'c42c14', 0), ((8.17, 15.33), (10.93, 13.51), 'visor', 'f47c98', 1), ((-16.86, -4.38), (-15.73, -7.49), 'split', 'e8941c', 0), ((-17.14, 3.04), (-16.26, 6.23), 'swoop', 'f4c01c', 1), ((-11.07, -13.46), (-8.33, -15.31), 'express', '58bce8', 1), ((-11.97, 12.63), (-9.36, 14.67), 'three', '84481c', 0)):
        f = V(((x0 + x1)/2, (y0 + y1)/2)); t = V((x1 - x0, y1 - y0)); n = V((-t.y, t.x)).normalized()
        if n.dot(f) > 0: n = -n      # the nose looks to the middle
        # The body lengths differ. Keep each coupling on its original radial line.
        T = place(f.x, f.y, 0, math.degrees(math.atan2(n.y, n.x)) + 90)
        train(m, T @ place(0, .31, size=(1, (next(lengths)-.31)/9, 1)), kind, c, white)
THINGS = catalog(48, {145: trains})
if __name__ == '__main__': make(THINGS)
