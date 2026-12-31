"""Castelia City: piers with their ships, the Gym, fountain, lamps, screen, doors (o46, o95, o4). bash convert/blend.sh art/models/houses_46.py [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from house_parts import *
import houses_52 as town
from houses_54 import harbour_ferry
from houses_55 import foam_ring
def paint(c): return 'metal_painted__' + c
def render(c): return 'plaster__' + c

# ---- shapes on any four corners
def on(q, u, v, o=0):
    """A place on a wall given by its corners (lower left, lower right, upper right, upper left, seen from outside); o: out of it."""
    a, b, c, d = map(V, q); return a.lerp(b, u).lerp(d.lerp(c, u), v) + (b - a).cross(d - a).normalized()*o
def panel(m, q, u0, u1, v0, v1, mat, out=.04, deep=.03, bevel=.012, **k): hull(m, [on(q, u, v, o) for u in (u0, u1) for v in (v0, v1) for o in (-deep, out)], mat, bevel, segments=1, **k)
def panes(m, q, n, v0, v1, frame, glass, u0=0, u1=1, gap=.16, out=.05):
    """A row of n windows with a frame that stands out and the glass behind it."""
    w = (u1 - u0)/n; h = (v1 - v0)*.09
    for i in range(n): m.quad([on(q, u0 + (i + a)*w, v, .012) for a, v in ((gap/2, v0), (1 - gap/2, v0), (1 - gap/2, v1), (gap/2, v1))], glass)
    for v in (v0, v1): panel(m, q, u0, u1, v - h, v + h, frame, out)
    for i in range(n + 1): u = u0 + i*w; panel(m, q, max(u0, u - gap*w/2), min(u1, u + gap*w/2), v0, v1, frame, out)
def rounded3(P, q=.42, k=3):
    """A closed line in space with its corners cut round; always the same number of points, so that two of them can be joined."""
    P = [V(p) for p in P]; R = []
    for i, p in enumerate(P):
        a, b = P[i-1], P[(i+1) % len(P)]; s = min((a - p).length, (b - p).length, 3)*q; a, b = p + (a - p).normalized()*s, p + (b - p).normalized()*s
        R += [a*(1-t)**2 + p*2*t*(1-t) + b*t*t for t in (j/k for j in range(k + 1))]
    return R
def ring_of(half, z, q=.42, k=3):
    """half: the right side (x > 0) from the stern to the bow; z: one height or one for every point. A point with x = 0 is the bow."""
    Z = z if isinstance(z, (list, tuple)) else [z]*len(half); H = [(x, y, h) for (x, y), h in zip(half, Z)]; return rounded3(H + [(-x, y, h) for x, y, h in H[::-1] if x > 1e-6], q, k)
def lid(m, R, mat, **k):
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new(p) for p in R]); f.normal_update()
    if f.normal.z < 0: bmesh.ops.reverse_faces(bm, faces=[f])
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); m.add(bm, mat, **k)
def rim(m, R, r, mat, n=8): m.tube([*R, R[0]], r, mat, n)
def inset(R, d, z=None):
    """A ring moved inwards by d."""
    n = len(R); out = []
    for i, p in enumerate(R): t = (R[(i+1) % n] - R[i-1]); t.z = 0; t.normalize(); q = p - V((t.y, -t.x, 0))*d; out.append(q if z is None else V((q.x, q.y, z)))
    return out
class Turned(Model):
    """Made with the bow to the north, then turned as a whole."""
    turn = 0
    def save(s, **k): s.bm.transform(Matrix.Rotation(math.radians(s.turn), 4, 'Z')); s.bm.normal_update(); return super().save(**k)

# ---- small boats
def yacht(turn, body, deep, light, trim, shade, glass='window__c8cde8'):
    def make(n):
        m = Turned(n); m.turn = turn; body_, deep_, light_, trim_, shade_ = map(paint, (body, deep, light, trim, shade)); steel = paint('8a93a2')
        A = [(1.75, -6.77), (2.48, -5.99), (2.48, .5), (2.30, 1.7), (1.72, 3.1), (.95, 4.0), (0, 4.4)]; B = [(1.75, -6.77), (2.48, -5.99), (2.48, .7), (2.36, 1.75), (1.67, 4.4), (.62, 6.1), (0, 6.5)]
        lo, mid, up = ring_of(A, -.9), ring_of([((a[0]*2 + b[0])/3, (a[1]*2 + b[1])/3) for a, b in zip(A, B)], [-.42]*3 + [-.30, -.18, -.12, -.1]), ring_of(B, [-.02]*3 + [.78, .80, .82, .82])
        water = ring_of(A, -.68); skin(m, [lo, water], deep_, True); skin(m, [water, mid], body_, True); skin(m, [mid, up], body_ if light == trim else light_, True); belt = [p.lerp(q, .45) for p, q in zip(mid, up)]; rim(m, belt, .055, trim_, 6)
        rim(m, up, .13, trim_, 10); lid(m, inset(up, .10), body_); inner = [p + V((0, 0, .03)) for p in inset(up, .42)]; rim(m, inner, .035, deep_, 6)
        for i in range(5): m.box((-.42, -5.85 + i*.36, .0), (.42, -5.53 + i*.36, .045), paint('8d929c') if i in (1, 2, 3) else deep_, .012)
        # the cabin: leaning walls, windows between two bands, a white roof edge
        K = [(1.52, -3.75), (1.52, 1.5), (0, 3.75)]; T = [(1.32, -3.40), (1.32, 1.12), (0, 2.90)]; a, b = ring_of(K, -.05, .12), ring_of(T, 1.80, .12); skin(m, [a, b], body_, True)
        def side(H, L, z0, z1): c = [(x, y, z0) for x, y in H] + [(-H[1][0], H[1][1], z0), (-H[0][0], H[0][1], z0)]; d = [(x, y, z1) for x, y in L] + [(-L[1][0], L[1][1], z1), (-L[0][0], L[0][1], z1)]; return [(c[i], c[(i+1) % 5], d[(i+1) % 5], d[i]) for i in range(5)]
        S = side(K, T, -.05, 1.80)
        for i, (n_, u0, u1) in enumerate(((5, .06, .95), (3, .06, .86), (3, .14, .94), (5, .05, .94))): panes(m, S[i], n_, .56, .84, shade_, glass, u0, u1)
        for i in (0, 3):
            for u in (.15, .55): panel(m, S[i], u, u + .28, .10, .36, deep_, .025)
        panel(m, S[4], .10, .90, .04, .82, steel, .05); panel(m, S[4], .16, .48, .10, .76, paint('6a7280'), .07); panel(m, S[4], .52, .84, .10, .76, paint('6a7280'), .07)
        for u in (.45, .55): panel(m, S[4], u - .012, u + .012, .34, .52, paint('d8dde4'), .12)
        t = ring_of([(1.42, -3.48), (1.42, 1.16), (0, 3.05)], 1.86, .12); rim(m, t, .13, trim_, 8); lid(m, [p + V((0, 0, .06)) for p in t], trim_); lid(m, ring_of([(.95, -2.95), (.95, -1.2)], 1.99, .1), body_)
        rim(m, ring_of([(.95, -2.95), (.95, -1.2)], 1.96, .1), .06, trim_, 6)
        # the bridge above
        K = [(.96, -1.03), (.96, .95), (0, 1.95)]; T = [(.80, -.95), (.80, .45), (0, 1.25)]; skin(m, [ring_of(K, 1.9, .12), ring_of(T, 2.80, .12)], body_, True); S = side(K, T, 1.9, 2.80)
        for i, k in ((0, 2), (1, 2), (2, 2), (3, 2)): panes(m, S[i], k, .32, .86, shade_, glass, .08, .92)
        panel(m, S[4], .2, .8, .1, .85, steel, .04); t = ring_of([(.88, -1.0), (.88, .47), (0, 1.36)], 2.86, .12); rim(m, t, .10, trim_, 8); lid(m, [p + V((0, 0, .05)) for p in t], trim_)
        m.tube([(0, -.30, 2.85), (0, -.75, 3.35), (0, -1.5, 4.0)], [.17, .13, .09], shade_, 8); m.box((-.97, -1.76, 3.96), (.97, -1.26, 4.16), trim_, .07); m.box((-.80, -1.68, 4.14), (.80, -1.36, 4.19), shade_, .015); m.ball((0, .1, 2.98), .13, 'lamp__fff0c0', (1, 1, .7), n=2)
        # railing at the bow, cleats, fenders
        P = [p for p in inset(up, .14) if p.y > 2.2]
        for p in P[::3]: m.cyl(p, p + V((0, 0, .42)), .022, trim_ if light != body else steel, 6, 0)
        m.tube([p + V((0, 0, .42)) for p in P], .026, trim_ if light != body else steel, 6)
        for s in (-1, 1):
            for y in (-6.0, -4.4, -.2): m.box((s*2.18 - .10, y - .05, .02), (s*2.18 + .10, y + .05, .14), steel, .02)
            for y in (-5.0, -2.9, -.8): m.cyl((s*2.60, y, -.62), (s*2.60, y, -.20), .10, paint('3a3e48'), 10, .04)
        foam_ring(m, [(x, y) for x, y in A] + [(-x, y) for x, y in A[-2::-1]], -.93, .8); m.save(floor=-.94)
    return make

# ---- the great liner
def liner(n):
    m = Model(n); white, grey, dark, steel, red, orange, orange2, teal = map(paint, ('dde0e4', 'a8adb4', '3e434d', '7e858f', 'b0453c', 'ee9a3c', 'd8842c', '5a96a2')); deck = 'planks__f0a850'; deck2 = 'planks__d68f3c'; glass = 'window__c8c8ec'
    A = [(2.70, -25.12), (5.09, -23.21), (6.25, -20), (6.25, 8), (5.44, 11.34), (3.37, 14.25), (.69, 17.22), (0, 17.5)]; B = [(2.74, -25.25), (5.03, -23.16), (6.05, -20), (6.05, 8), (5.44, 11.29), (3.56, 14.6), (.69, 18.06), (0, 18.4)]
    h = lambda t: [V(p).lerp(V(q), t) for p, q in zip(ring_of(A, 0.0), ring_of(B, 2.0))]
    skin(m, [h(0), h(.30)], red, True); skin(m, [h(.30), h(.36), h(1)], white, True); skin(m, [h(.985), [p + V((0, 0, .22)) for p in h(.985)]], white, True)
    for t, r, c in ((.32, .07, grey), (.62, .05, grey)): rim(m, h(t), r, c, 6)
    top = [p + V((0, 0, .22)) for p in h(1)]; rim(m, inset(top, .06), .11, white, 8); D = inset(h(1), .12, 1.99); lid(m, D, deck); rim(m, inset(D, .95), .06, white, 6)
    for i, p in enumerate(h(.5)):      # portholes along the hull
        q = h(.5)[(i + 1) % len(D)]; L = (q - p).length; k = int(L/1.2)
        for j in range(k): c = p.lerp(q, (j + .5)/k); o = V(((q - p).y, -(q - p).x, 0)).normalized(); m.cyl(c, c + o*.05, .16, steel, 10, .01); m.cyl(c, c + o*.06, .11, 'window__9fb4d8', 10, 0)
    # fore and after deck: teal hatches in white frames, bollards, hatch covers
    for y0, y1, w in ((-23.9, -22.6, 1.1), (-22.4, -21.2, 1.5), (11.0, 12.5, 1.5), (12.75, 14.2, 1.25), (14.45, 15.9, .8)): m.box((-w - .14, y0 - .1, 1.96), (w + .14, y1 + .1, 2.10), white, .04); m.box((-w, y0, 2.08), (w, y1, 2.18), teal, .04); m.box((-.05, y0, 2.16), (.05, y1, 2.21), white, .015)
    for s in (-1, 1):
        for x, y in ((3.3, 11.4), (2.5, 13.2), (3.4, -21.8), (2.6, -23.2)): m.box((s*x - .24, y - .24, 1.96), (s*x + .24, y + .24, 2.22), grey, .05); m.box((s*x - .16, y - .16, 2.2), (s*x + .16, y + .16, 2.27), white, .03)
        for y in (-23.6, -21, 12.4, 15.2): x = 4.0 if y in (-23.6,) else 4.9 if y < 0 else 4.35 if y < 13 else 2.6; m.lathe([(.13, 0), (.13, .22), (.19, .25), (.19, .33), (0, .35)], (s*x, y, 2.0), steel, 10)
    for y in (-25.35, 17.6): m.lathe([(.20, 0), (.20, .10), (.09, .18), (.07, 1.5), (0, 1.55)], (0, y, 2.0), white, 10); m.ball((0, y, 3.56), .10, 'lamp__fff0c0', n=2)
    # two storeys that lean in: dark bands with panes, white ledges
    K = [(2.32, -20.5), (4.21, -18.57), (5, -16), (5, 7.7), (4.6, 8.75), (1.33, 10.4)]; T = [(1.91, -19.55), (3.42, -17.94), (4, -16), (4, 4), (3.73, 4.75), (1.1, 5.95)]
    lev = lambda t, z=None: [V(a).lerp(V(b), t) for a, b in zip(ring_of(K, 1.95), ring_of(T, 5.0))]
    skin(m, [lev(0), lev(.47)], grey, True); skin(m, [lev(.47), lev(1)], white, True)
    for a, b in ((.17, .40), (.60, .86)): skin(m, [[p + V((0, 0, 0)) for p in inset(lev(a), -.03)], inset(lev(b), -.03)], dark, True)
    for t, r in ((.12, .07), (.46, .15), (.55, .08), (.95, .15)): rim(m, lev(t), r, white, 8)
    for a, b, step in ((.19, .38, 1.0), (.62, .84, .86)):
        P, Q = inset(lev(a), -.055), inset(lev(b), -.055); N = len(P)
        for i in range(N):
            j = (i+1) % N; L = (P[j] - P[i]).length; k = max(1, round(L/step)); q = (P[i], P[j], Q[j], Q[i])
            if L < .35: continue
            for c in range(k):
                if L > 8 and (c % 6 == 5 or (step == 1.0 and c % 4 > 1)): panel(m, q, (c + .1)/k, (c + .9)/k, .02, .98, steel, .03); continue
                u0, u1 = (c + .12)/k, (c + .88)/k; m.quad([on(q, *w, .006) for w in ((u0, .08), (u1, .08), (u1, .92), (u0, .92))], glass); panel(m, q, u1 - .01, u1 + .02 if k > 1 else u1 + .05, 0, 1, white, .04)
    # the sun deck
    R = lev(1, 5); lid(m, inset(R, .02, 5.06), deck); rim(m, inset(R, .55, 5.07), .055, white, 6); rim(m, inset(R, 1.05, 5.07), .05, orange2, 6)
    for y0, y1 in ((-18.2, -16.6), (-12.9, -8.9), (-4.95, -4.05), (-2.4, -.7), (2.7, 4.5)): m.box((-1.05, y0, 5.0), (1.05, y1, 5.13), white, .04); m.box((-.92, y0 + .13, 5.1), (.92, y1 - .13, 5.18), teal, .03)
    m.box((-1.3, -16.2, 5.0), (1.3, -13.3, 5.2), grey, .05); m.box((-.95, -15.85, 5.16), (.95, -13.65, 5.23), steel, .04)      # the pool under its cover
    for i in range(4): m.box((-.93, -15.75 + i*.53, 5.21), (.93, -15.33 + i*.53, 5.26), dark if i % 2 else steel, .015)
    for s in (-1, 1):
        for y in (-9.8, -6, -2, 1.6): m.box((s*1.75 - .22, y - .22, 5.04), (s*1.75 + .22, y + .22, 5.26), grey, .05); m.box((s*1.75 - .15, y - .15, 5.24), (s*1.75 + .15, y + .15, 5.31), white, .03)
        for y in range(-13, 4, 2): m.box((s*2.62 - .17, y - .5, 5.05), (s*2.62 + .17, y + .3, 5.2), 'planks__f6d8a0', .03); m.prism([(y + .28, 5.12), (y + .36, 5.12), (y + .62, 5.5), (y + .54, 5.52)], s*2.62 - .17, s*2.62 + .17, 'planks__f6d8a0', .02, axis='x')
        m.prism([(-16, 5.0), (-13.38, 5.0), (-14.47, 6.2), (-16, 6.2)], s*3.29 - .46, s*3.29 + .46, white, .08, axis='x'); m.box((s*3.29 - .30, -16.03, 5.2), (s*3.29 + .30, -15.95, 5.95), 'glass__6f7f9a', .02)
        for a, b in (((s*3.72, -12.9), (s*3.72, -4.6)), ((s*3.72, -4.6), (s*3.72, 3.8))): m.rail((*a, 5.05), (*b, 5.05), .55, white, post=.055, gap=1.05, bar=.022, top=.05, posts=2.1, low=.25)
    for y in (-6.95, 1.05):      # funnels: white, a dark cap with a grating
        m.box((-1.75, y - 1.75, 5.0), (1.75, y + 1.75, 5.17), grey, .06); m.lathe([(1.42, .15), (1.42, .30), (1.20, .42), (1.17, .95), (1.24, .99), (1.24, 1.12), (1.14, 1.16), (1.11, 1.42), (1.24, 1.46), (1.26, 1.98), (1.18, 2.08), (1.0, 2.08), (.98, 1.86), (0, 1.86)], (0, y, 5), white, 28)
        m.lathe([(1.255, 1.47), (1.29, 1.52), (1.29, 1.94), (1.20, 2.10), (.98, 2.10), (.97, 1.88), (0, 1.88)], (0, y, 5), dark, 28)
        for i in range(-3, 4): w = math.sqrt(1 - (i*.27)**2)*.99; m.box((-w, y + i*.27 - .035, 6.93), (w, y + i*.27 + .035, 7.02), steel, .01, segments=1); m.box((i*.27 - .035, y - w, 6.90), (i*.27 + .035, y + w, 6.98), steel, .01, segments=1)
    for y in (-11.2, 4.75): m.lathe([(.26, 0), (.26, .12), (.15, .24), (.12, 2.2), (.18, 2.24), (.18, 2.34), (0, 2.38)], (0, y, 5), white, 12)
    truss(m, [(0, -3.2, 5.0), (0, -3.2, 8.5)], .72, white, up=(0, 1, 0), bay=.72, r=.06); m.box((-.5, -3.72, 8.42), (.5, -2.72, 8.60), grey, .04); m.cyl((0, -3.2, 8.5), (0, -3.2, 10.85), .13, white, 10, .03, r2=.08); m.cyl((-2.66, -3.2, 9.64), (2.66, -3.2, 9.64), .085, white, 8, .02); m.ball((0, -3.2, 10.86), .13, 'lamp__ff8a70', n=2)
    for s in (-1, 1): m.tube([(s*2.6, -3.2, 9.64), (0, -3.2, 10.7)], .02, steel, 5); m.ball((s*2.66, -3.2, 9.64), .12, grey, n=2)
    foam_ring(m, A + [(-x, y) for x, y in A[-2::-1]], .05, 1.15); m.save(floor=-.6)

# ---- the Gym: coloured panes in slanting dark lattice, green lids like leaves
PANES = ['window__ccd894', 'window__b4c890', 'window__a2c4aa', 'window__e2c070', 'window__a0c4e0', 'window__cce4c8', 'window__58ccc8', 'window__e4f46c']
def lattice(m, x0, x1, z0, z1, y, M=None, col=1.40, row=1.55, seed=1, bar='2b3a2c', back='metal_painted__25302a'):
    """Columns of panes between bars that lean this way and that. Faces south at y, as house_parts' walls."""
    r = random.Random(seed); n = max(1, round((x1 - x0)/col)); w = (x1 - x0)/n; bar = paint(bar); k = dict(M=M); m.quad([(x0, y + .09, z0), (x1, y + .09, z0), (x1, y + .09, z1), (x0, y + .09, z1)], back, **k); rows = max(1, round((z1 - z0)/row)); h = (z1 - z0)/rows
    for i in range(n):
        a, b = x0 + i*w, x0 + (i+1)*w; s = .20*h*(1 if i % 2 else -1); first = i % 2*.5; Z = [z0] + [z0 + (j + .5*first + (.5 if first == 0 else 0))*h for j in range(rows)] + [z1]
        for j, (p, q) in enumerate(zip(Z, Z[1:])):
            sp, sq = (0 if j == 0 else s*(1 if j % 2 else -1)), (0 if q == z1 else s*(-1 if j % 2 else 1))
            if q - p < .25: continue
            c = r.choices(PANES, (6, 6, 5, 2, 4, 5, 1, 1))[0]; g = .03; m.quad([(a + g, y + .05, p - sp), (b - g, y + .05, p + sp), (b - g, y + .05, q + sq), (a + g, y + .05, q - sq)], c, **k)
            if q < z1: m.prism([(a, q - sq - .065), (b, q + sq - .065), (b, q + sq + .065), (a, q - sq + .065)], y - .015, y + .08, bar, .016, segments=1, **k)
    for i in range(n + 1): x = min(max(x0 + i*w, x0 + .07), x1 - .07); m.box((x - .075, y - .05, z0), (x + .075, y + .09, z1), bar, .02, segments=1, **k)
    for z in (z0, z1 - .14): m.box((x0, y - .06, z), (x1, y + .08, z + .14), bar, .02, segments=1, **k)
def block(m, plan, z0, z1, seed, col, row, skip=()):
    """Lattice all round a plan (anticlockwise)."""
    for i, (p, q) in enumerate(zip(plan, plan[1:] + plan[:1])):
        if i in skip: continue
        M, L = edge_of(p, q); lattice(m, 0, L, z0, z1, 0, M, col if L > 2 else L, row, seed + i)
def leaf_lid(m, plan, z, high, over=.0, hole=None):
    """A soft lid: a dark hanging edge, a green shoulder, a bright crown."""
    P = soft(plan, .5, 4, True); lift = lambda d, h: [V((*p, z + h*high)) for p in closer(P, d - over)]; rows = [lift(d, h) for d, h in ((.30, -.02), (.05, 0), (0, .10), (0, .38), (.10, .56), (.34, .74), (.80, .90), (1.30, .98))]
    skin(m, rows[:4], paint('456650'), True); skin(m, rows[3:6], paint('6d9148'), True); skin(m, rows[5:], paint('98bc4c'), True); lid(m, rows[-1], paint('b2d05c')); lid(m, rows[0][::-1], paint('2e4438'))
def closer(P, d):
    """A plan drawn in by d on every side (by scale: round corners never fold)."""
    X, Y = zip(*P); a, b, c, e = (min(X) + max(X))/2, (max(X) - min(X))/2, (min(Y) + max(Y))/2, (max(Y) - min(Y))/2; return [(a + (x - a)*(1 - d/b), c + (y - c)*(1 - d/e)) for x, y in P]
def bamboo(m, x, y, z0, z1, r=.21):
    """Corner pipes: green and grey joints in turn."""
    n = max(1, round((z1 - z0)/2.4)); h = (z1 - z0)/n
    for i in range(n): z = z0 + i*h; c, d = (paint('86ac4c'), paint('4e7a4a')) if i % 2 == 0 else (paint('8c9098'), paint('5c6068')); m.lathe([(r, .06), (r, h - .06)], (x, y, z), c, 12); m.lathe([(r*.9, 0), (r*1.22, .03), (r*1.22, .13), (r, .17)], (x, y, z), d, 12); m.lathe([(r, h - .15), (r*1.16, h - .11), (r*1.16, h - .01), (r*.9, h)], (x, y, z), d, 12)
def gym(n):
    m = Model(n); stone, stone2, stone3 = render('8f9094'), render('74767c'), render('5e6068'); gold = paint('d8b04c')
    base = [(-1.94, -8.85), (-1.55, -9.34), (6.05, -9.34), (6.94, -8.85), (6.94, 8.97), (6.05, 9.46), (-1.55, 9.46), (-1.94, 8.97), (-1.94, 2.75), (-3.88, 1.7), (-3.88, -1.7), (-1.94, -2.7)]
    sweep(m, base, soft([(0, .12), (0, .40), (-.05, .46), (-.42, .46)], .03, 1), stone); sweep(m, base, soft([(-.40, .40), (-.40, .54), (-.80, .54)], .02, 1), stone2); plate(m, [(p.x, p.y) for p in inset([V((*q, 0)) for q in base], .78)], .535, stone3)
    for x in (-1.45, -2.05, -2.65, -3.25): m.box((x - .24, -1.15, .47), (x + .24, 1.15, .552), stone, .015)
    # the low storey: a middle and two wings
    front = [(-1.48, 4.95), (-1.48, -4.95)]
    M, L = edge_of(*front)
    for a, b, s in ((0, 3.75, 3), (L - 3.75, L, 4)): lattice(m, a, b, .52, 3.75, 0, M, 1.25, 1.35, s)
    m.box((3.72, -.05, 3.05), (L - 3.72, .10, 3.75), paint('2b3a2c'), .03, M=M)
    block(m, [(-1.06, -8.29), (5.56, -8.29), (6.36, -7.95), (6.36, 7.95), (5.56, 8.29), (-1.06, 8.29), (-1.36, 7.95), (-1.36, 6.05), (-1.48, 4.95), (-1.48, -4.95), (-1.36, -6.05), (-1.36, -7.95)], .52, 3.75, 11, 1.25, 1.35, skip=(8,))
    low = [(-1.68, -8.81), (-.66, -9.3), (6.04, -9.3), (6.93, -8.81), (6.93, 8.94), (6.04, 9.43), (-.66, 9.43), (-1.68, 8.94)]; leaf_lid(m, low, 3.42, .98)
    for y in (-8.42, 8.62): bamboo(m, -1.16, y, .5, 3.6, .17)
    # the tower
    T = [(-.05, -5.45), (6.05, -5.45), (6.94, -5.06), (6.94, 5.06), (6.05, 5.45), (-.05, 5.45), (-.94, 5.06), (-.94, -5.06)]; block(m, T, 4.1, 23.5, 31, 1.45, 1.50)
    leaf_lid(m, [(-.04, -5.42), (6.04, -5.42), (6.93, -5.04), (6.93, 5.04), (6.04, 5.42), (-.04, 5.42), (-.93, 5.04), (-.93, -5.04)], 23.39, 1.11, .14)
    for x, y in ((-.62, -5.42), (-.62, 5.42)): bamboo(m, x, y, 4.3, 23.4, .23)
    # porch: a leaf on two leaning wooden legs, the dark way in
    P = [p for p in soft([(-4.18, -1.31), (-2.54, -1.8), (-1.46, -1.8), (-.9, -1.4), (-.9, 1.4), (-1.46, 1.8), (-2.54, 1.8), (-4.18, 1.31)], .55, 4, True)]; lift = lambda d, z: [V((*p, z)) for p in closer(P, d)]; R = [lift(d, z) for d, z in ((.3, 3.77), (.03, 3.78), (0, 3.86), (0, 4.16), (.10, 4.30), (.35, 4.44), (.75, 4.53))]
    skin(m, R[:4], paint('456650'), True); skin(m, R[3:6], paint('6d9148'), True); skin(m, R[5:], paint('98bc4c'), True); lid(m, R[-1], paint('a8c858')); lid(m, R[0], paint('2e4438'))
    for y, s in ((-1.10, -1), (1.16, 1)):
        hull(m, [(x, y + s*o, z) for x, z in ((-3.0, .5), (-1.5, .5), (-3.35, 3.85), (-1.5, 3.85)) for o in (-.17, .17)], 'planks__9a6428', .04); hull(m, [(x, y + s*o, z) for x, z in ((-3.12, .47), (-2.86, .47), (-3.20, 1.0), (-2.9, 1.0)) for o in (-.22, .22)], paint('5a3c22'), .03)
    M = W; dark_inside(m, -.95, .93, .56, 3.1, -1.46, .2, M=W); m.box((-1.0, -1.62, 3.0), (1.0, -1.40, 3.2), paint('9a6428'), .03, M=W)
    for s in (-1, 1): m.box((s*.96 - .06, -1.62, .55), (s*.96 + .06, -1.42, 3.05), paint('5a3c22'), .02, M=W)
    # the emblem over it, leaning back: half a ball, a ring, a steel arrow
    T = join(W, put(.12, -2.50, 5.45, Matrix.Rotation(math.radians(-21), 4, 'X'))); black, silver, red = paint('2c2e36'), paint('c4c8d0'), paint('d23a30')
    disc(m, (-.52, .14, .36), 1.10, .24, black, 36, T); ring(m, (-.52, -.08, .36), .42, 1.0, .14, red, 24, T, 8, 172); disc(m, (-.52, -.08, .36), .30, .16, silver, 20, T); arrow = [(-1.52, .10), (-.96, .12), (-.76, -.06), (-.40, -.10), (-.08, .10), (.10, .34), (1.66, 1.42), (.62, -.10), (.18, -.36), (.02, -1.52), (-.42, -.52), (-1.12, -.38)]
    m.prism([(x*1.05, z*1.05) for x, z in grow_(arrow, .07)], -.02, .16, black, .02, M=T); m.prism(arrow, -.16, .0, silver, .05, M=T); m.cyl(T @ V((-.3, .2, -.2)), (-1.9, .2, 4.4), .10, black, 10); m.cyl(T @ V((.3, .2, -.4)), (-1.9, -.4, 4.4), .10, black, 10)
    for y in (-4.0, 5.5):      # golden balls on green stones, each with a plate
        c = (-2.5, y); m.lathe([(.76, .15), (.76, .32), (.66, .40), (.44, 1.72), (.54, 1.78), (.54, 1.96), (.36, 2.02)], (*c, 0), paint('4c6f58'), 4, start=45, bevel=.03); m.ball((*c, 2.62), .66, gold, n=4); m.lathe([(.672, -.09), (.70, -.05), (.70, .05), (.672, .09)], (*c, 2.62), paint('8c6c2c'), 28); disc(m, (y*-1, -3.11, 2.62), .17, .08, paint('f2dc94'), 18, W)
        q = [(-3.02, y + .28, 1.0), (-3.02, y - .28, 1.0), (-2.94, y - .28, 1.42), (-2.94, y + .28, 1.42)]; panel(m, q, 0, 1, 0, 1, paint('f0c860'), .05, .2); [panel(m, q, a, b, v, v + .12, paint('b0843c'), .065, .0) for a, b, v in ((.18, .48, .58), (.56, .84, .58), (.18, .84, .26))]
    m.save(floor=.12)
def grow_(P, d):
    from room_parts import grow, area
    return grow(P if area(P) > 0 else P[::-1], d)

# ---- small things
GREEN, GREEN2, INK = '1f5a56', '2f7a72', '16302f'
def lamp_square(n):
    m = Model(n); g, l, k = paint(GREEN), paint(GREEN2), paint(INK); y = -.02
    m.box((-.375, -.395, .15), (.375, .355, .27), g, .03); m.lathe([(.36, .26), (.31, .34), (.24, 1.34), (.30, 1.37), (.30, 1.45), (.18, 1.53), (.15, 1.6), (.10, 3.05), (.14, 3.09), (.14, 3.13), (.10, 3.18)], (0, y, 0), g, 4, start=45, bevel=.015)
    for a in range(4): m.box((-.10, -.232, .50), (.10, -.18, 1.2), l, .012, M=put(0, y, 0, around(90*a)))
    lantern4(m, 0, 0, 3.15, 1.0); m.save()
def lantern4(m, x, y, z, s, leg=.62):
    """Four panes of warm glass under a pointed roof."""
    g, l = paint(GREEN), paint(GREEN2); T = put(x, y, z, Matrix.Scale(s, 4)); b = dict(M=T); m.lathe([(.28, 0), (.40, .03), (.40, .09), (.30, .13)], (0, 0, 0), g, 4, start=45, bevel=.012, **b); m.lathe([(.285, .10), (.37, leg)], (0, 0, 0), 'window__fff0a8', 4, start=45, smooth=False, **b)
    for a in range(4): t = math.radians(45 + 90*a); m.cyl((math.cos(t)*.29, math.sin(t)*.29, .08), (math.cos(t)*.385, math.sin(t)*.385, leg + .02), .024, g, 6, 0, **b); m.cyl((0, -.215, .11), (0, -.275, leg), .012, g, 6, 0, M=join(T, around(90*a)))
    m.lathe([(.37, leg - .02), (.52, leg + .07), (.52, leg + .12), (.30, leg + .19), (.24, leg + .21), (.05, leg + .34), (0, leg + .35)], (0, 0, 0), g, 4, start=45, bevel=.012, **b); m.lathe([(.265, leg + .185), (.275, leg + .215), (.20, leg + .25)], (0, 0, 0), l, 4, start=45, **b); m.ball((0, 0, leg + .35), .045, l, n=2, **b)
def lamp_banners(n):
    m = Model(n); g, l = paint(GREEN), paint(GREEN2); x, y = -.04, .01; T = put(x, y, 0)
    m.lathe([(.50, -.89), (.50, -.74), (.42, -.68), (.15, -.64), (.15, -.62), (.32, -.12), (.31, -.04), (.13, .25), (.09, 1.93), (.15, 1.97), (.15, 2.1), (.08, 2.2), (.07, 2.5)], (x, y, 0), g, 4, start=50, bevel=.015); m.lathe([(.335, -.15), (.36, -.12), (.36, -.06), (.335, -.03)], (x, y, 0), l, 4, start=50); lantern4(m, x, y, 2.50, .74, .60)
    m.box((-1.20, -.06, 1.89), (1.12, .08, 2.0), g, .025); m.box((-.24, -.12, 1.86), (.16, .12, 2.06), l, .03)
    for s in (-1, 1):
        m.ball((-.04 + s*1.17, .01, 1.945), .075, l, n=2); P = [V((x + s*(.05 + .55*math.cos(t)), .01, 1.98 + .47*math.sin(t))) for t in [math.pi/2*i/7 for i in range(8)]]; m.tube(P, [.055]*7 + [.045], g, 8); q = P[3]; m.tube([q, q + V((s*.10, 0, .08)), q + V((s*.22, 0, .11))], [.045, .035, .012], g, 6)
        # the cloth hangs in soft folds, blue below, the city's skyline on it
        c = x + s*.64 - .0; w = .455
        def cloth(u, z, o=0): f = .035*math.sin(u*5.2 + 1 + s)*(1.95 - z)**.8 + .02*math.sin((z - .4)*4.2); return (c + u*w*(1 - .05*math.sin((1.9 - z)*2.1)), -.0 + f - o, z)
        for mat, z0, z1, o in (('plaster__e4e6ea', .90, 1.90, .0), ('plaster__3f55bc', .43, .90, .0)):
            for side in (-1, 1):
                rows = [[cloth(-1 + 2*i/10, z0 + (z1 - z0)*j/8 + (.06*math.cos(2.6*(-1 + 2*i/10)) if (j == 8 and z1 < 1) or (j == 0 and z0 > .8) else 0), o + side*.013) for i in range(11)] for j in range(9)]
                if side < 0: rows = rows[::-1]
                skin(m, rows, mat)
        for i, h in enumerate((.16, .30, .22, .40, .27, .15)): u = -.55 + i*.22; m.prism([(c + (u - .09)*w, 1.10), (c + (u + .09)*w, 1.10), (c + (u + .09)*w, 1.10 + h), (c + (u - .09)*w, 1.10 + h)], cloth(u, 1.2)[1] - .034, cloth(u, 1.2)[1] - .008, 'plaster__8f949e', .006, segments=1)
        m.cyl(cloth(-1.06, .43), cloth(1.06, .43), .026, g, 8, .006)
    m.save(floor=-.89)
def fountain(n):
    m = Model(n); stone, light, low = render('a9aaad'), render('c2c3c4'), render('77787f'); k = 36
    m.lathe([(3.55, .0), (3.55, .22), (3.50, .28), (3.10, .29), (3.05, .24), (3.05, .14)], (0, 0, 0), stone, k); plate(m, [(3.1*math.cos(2*math.pi*i/k), 3.1*math.sin(2*math.pi*i/k)) for i in range(k)], .18, low)
    for i in range(18): t = 2*math.pi*(i + .5)/18; m.box((3.07, -.012, .27), (3.56, .012, .30), low, .004, M=Matrix.Rotation(t, 4, 'Z'), segments=1)
    m.lathe([(1.75, .17), (2.12, .22), (2.20, .34), (2.34, .46), (2.60, .82), (2.86, 1.22), (2.98, 1.30)], (0, 0, 0), stone, k); m.lathe([(2.94, 1.28), (3.05, 1.34), (3.06, 1.52), (2.98, 1.60), (2.60, 1.60), (2.52, 1.54), (2.50, .9)], (0, 0, 0), light, k)
    for i in range(12): m.prism([(2.27, .42), (2.95, 1.26), (2.99, 1.26), (2.90, 1.05), (2.34, .30)], -.05, .05, light, .015, M=Matrix.Rotation(2*math.pi*(i + .5)/12, 4, 'Z'), segments=1)
    m.lathe([(2.54, 1.33), (1.6, 1.335), (0, 1.34)], (0, 0, 0), 'water', k); m.lathe([(.95, .9), (.95, 1.42), (.88, 1.50), (.66, 1.56), (.62, 1.74), (.38, 1.82), (.34, 2.0), (.46, 2.22), (.76, 2.34), (.80, 2.52), (.70, 2.58), (.55, 2.50), (0, 2.46)], (0, 0, 0), light, 24); m.lathe([(.62, 2.52), (0, 2.53)], (0, 0, 0), 'water', 20)
    # the bell of water: a clear sheet, brighter ropes on it, foam where it falls
    bell = [(.05, 2.5), (.12, 3.0), (.32, 3.42), (.56, 3.60), (.82, 3.64), (1.14, 3.46), (1.42, 2.96), (1.62, 2.28), (1.74, 1.72), (1.80, 1.36)]; m.lathe(bell, (0, 0, 0), 'clear__7fdcf6', 32, sway=lambda p: .55)
    for i in range(16):
        t = 2*math.pi*i/16 + .07*math.sin(i*2.3); w = (.03, .05, .06, .075, .06)[i % 5]; rows = [[((r + .02)*math.cos(t + a + .05*math.sin(z*3 + i)), (r + .02)*math.sin(t + a + .05*math.sin(z*3 + i)), z + .015) for a in (-w, 0, w)] for r, z in bell[3:]]; skin(m, rows[::-1], 'glass__c4f2ff' if i % 2 else 'glass__86dcf4')
    r = random.Random(4)
    for i in range(44): t = 2*math.pi*i/44; q = 1.84 + r.uniform(-.07, .16); m.ball((q*math.cos(t), q*math.sin(t), 1.35), r.uniform(.13, .22), render('d4f0fa'), (1, 1, .5), 1)
    for i in range(14): t = 2*math.pi*i/14 + .2; m.ball((.70*math.cos(t), .70*math.sin(t), 3.66), .07, render('e0f6fc'), (1, 1, .6), 1)
    m.save(floor=.1)
DOTS = '.....###.....|....#####....|...###.##....|...##.####...|...##.####...|...##.#.##...|...##.#.##...|...##.####...|...##..###...|....##..##...|....#####....|...#######...'.split('|')      # the figure of the old screen, dark cells among bright ones
def screen(n):
    m = Model(n); black, steel, grey = paint('23262e'), paint('80868f'), paint('b4b9c0'); x0, x1, z0, z1 = -4.42, 3.92, 5.01, 12.12
    m.box((x0, .10, z0), (x1, .54, z1), black, .06, M=W); m.box((x0 + .5, .5, z0 + .6), (x1 - .5, .76, z1 - .6), paint('3a3f4a'), .05, M=W)
    for a, b in (((x0, z0), (x1, z0 + .68)), ((x0, z1 - .56), (x1, z1)), ((x0, z0 + .6), (x0 + .62, z1 - .5)), ((x1 - .38, z0 + .6), (x1, z1 - .5))): m.box((a[0], -.02, a[1]), (b[0], .2, b[1]), black, .05, M=W)
    a, b, c, d = -3.79, 3.54, 5.70, 11.55; f = .26
    for p, q in (((a, c), (b, c + f)), ((a, d - f), (b, d)), ((a, c), (a + f, d)), ((b - f, c), (b, d))): m.box((p[0], -.06, p[1]), (q[0], .16, q[1]), grey, .05, M=W)
    a, b, c, d = a + f, b - f, c + f, d - f; m.box((a - .02, .06, c - .02), (b + .02, .14, d + .02), 'lamp__18cce6', 0, M=W); w, h = (b - a)/13, (d - c)/12
    for j, L in enumerate(DOTS):
        for i, q in enumerate(L): m.box((a + (i + .14)*w, .02, d - (j + .86)*h), (a + (i + .86)*w, .09, d - (j + .14)*h), 'lamp__0a8ab8' if q == '#' else 'lamp__48e0f8', .02, M=W, segments=1)
    for i in range(12): y = x0 + .6 + i*(x1 - x0 - 1.2)/11; m.box((y - .12, -.05, z1 - .42), (y + .12, .0, z1 - .18), steel, .02, M=W, segments=1)
    for y in (x0 + 1.6, x1 - 1.6): m.box((y - .16, .42, z0 + .2), (y + .16, .78, z1 - .2), steel, .04, M=W)
    m.save(ao=.7, floor=0)
def clouds(n):      # thin wisps high over the piers, seen from above
    m = Model(n); r = random.Random(9); BEDS = [(-17, 14, 2.6), (-4, 10, 3.6), (9, 15, 2.4), (18, 7, 3.4), (-14, -2, 3.4), (2, -3, 2.6), (14, -8, 3.6), (-17, -15, 2.6), (-3, -17, 3.6)]
    for x, y, size in BEDS:
        for i in range(9): u = r.uniform(-1, 1); q = size*r.uniform(.22, .42)*(1 - .5*abs(u)); m.ball((x + u*size, y + r.uniform(-.22, .22)*size, 8.8 + r.uniform(-.1, .1)), q, 'clear__f4f8ff', (1.35, .62, .16), n=3, sway=lambda p: .16)
    m.save(ao=0, floor=0)
def four_door(sign, wood, panel_, metal):
    def make(n): m = Model(n); a, b = (-1.19, .19) if sign < 0 else (-.19, 1.19); two_by_two(m, a, b, 0, 2.38, wood, panel_, metal, sign < 0); m.save(ao=.7)
    return make
def two_by_two(m, a, b, z0, z1, wood, panel_, metal, left, y=.065, t=.09):
    """A leaf with four sunk panels and a long pull."""
    s = .17; c = (a + b)/2; mid = z0 + (z1 - z0)*.45; Z = ((z0 + .24, mid - .07), (mid + .07, z1 - .30))
    m.box((a + .02, y - .05, z0 + .02), (b - .02, y + .05, z1 - .02), panel_, 0)
    for u, v in ((a, a + s*1.35), (c - .07, c + .07), (b - s*1.35, b)): m.box((u, y - t, z0), (v, y + t, z1), wood, .018, turn=True)
    for u, v in ((z0, Z[0][0]), (Z[0][1], Z[1][0]), (Z[1][1], z1)): m.box((a + s, y - t*.96, u), (b - s, y + t*.96, v), wood, .018, turn=True)
    for u, v in ((a + s*1.35, c - .07), (c + .07, b - s*1.35)):
        for p, q in Z:
            for d in (-1, 1): m.box((u + .05, y + d*.02, p + .05), (v - .05, y + d*.078, q - .05), wood, .022, turn=True)
    x = a + .13 if left else b - .13
    for d in (-1, 1): m.box((x - .05, y + d*t*.9, mid - .22), (x + .05, y + d*(t + .02), mid + .24), paint('6a4a20'), .01); m.tube([(x, y + d*t, mid - .15), (x, y + d*(t + .06), mid - .13), (x, y + d*(t + .06), mid + .15), (x, y + d*t, mid + .17)], .024, metal, 8)
def glazed_doors(n):      # two dark leaves with cream and mint panes
    m = Model(n); w, k = 'planks__4a2a1c', 'planks__2e1a14'; z0, z1 = .51, 3.01
    m.box((-.05, -.10, z0), (.05, .10, z1), k, .015)
    for s in (-1, 1):
        a, b = sorted((s*.03, s*1.5)); Z = ((.24, .56, 'window__a8d4d0'), (.68, 1.16, 'window__ecead0'), (1.32, 1.66, 'window__9cdcbc'), (1.78, 2.36, 'window__f0eebc'))
        for u, v in ((a, a + .26), (b - .26, b)): m.box((u, -.075, z0), (v, .075, z1), w, .018, turn=True)
        E = [0, *(q for p in Z for q in p[:2]), 2.5]
        for u, v in zip(E[::2], E[1::2]): m.box((a + .24, -.07, z0 + u), (b - .24, .07, z0 + v), w, .016)
        for p, q, c in Z:
            m.box((a + .25, -.018, z0 + p), (b - .25, .018, z0 + q), c, 0)
            for y in (-1, 1):
                for u, v in (((a + .25, p), (a + .30, q)), ((b - .30, p), (b - .25, q)), ((a + .25, p), (b - .25, p + .045)), ((a + .25, q - .045), (b - .25, q))): m.box((u[0], y*.02, z0 + u[1]), (v[0], y*.05, z0 + v[1]), k, .008, segments=1)
        for y in (-1, 1): m.tube([(s*.17, y*.07, 1.45), (s*.17, y*.13, 1.47), (s*.17, y*.13, 2.0), (s*.17, y*.07, 2.02)], .022, paint('c89a44'), 8)
    m.save(ao=.7)
def street_lamps(n):      # tall posts with a long arm over the road
    m = Model(n); g, l = paint(GREEN), paint(GREEN2)
    for x, y, z, hx, hy in ((23.62, -45.62, .49, 23.17, -42.60), (-1.745, -39.98, .49, .30, -37.70), (-10.195, -28.99, .49, -7.35, -27.85), (-12.14, -6.93, .49, -9.65, -5.16), (46.03, -7.02, .43, 42.98, -6.75)):
        d = V((hx - x, hy - y, 0)); L = d.length; T = put(x, y, z, Matrix.Rotation(math.atan2(d.y, d.x), 4, 'Z')); k = dict(M=T)
        m.lathe([(.52, 0), (.52, .10), (.38, .16), (.34, .20), (.29, 1.42), (.33, 1.46), (.31, 1.56), (.17, 1.70), (.14, 1.8), (.10, 4.2), (.13, 4.24), (.13, 4.32), (0, 4.36)], (0, 0, 0), g, 4, start=45, bevel=.02, **k)
        for a in range(4): m.box((-.11, -.232, .42), (.11, -.20, 1.2), l, .012, M=join(T, around(90*a)))
        m.tube([(0, 0, 3.4), (.35, 0, 3.85), (.9, 0, 4.0), (L - .9, 0, 4.08)], [.05, .055, .055, .05], g, 8, **k); m.tube([(0, 0, 4.1), (L - 1.0, 0, 4.1)], .05, g, 8, **k)
        hull(m, [(q, s*w, h) for q, w, h in ((L - 1.05, .12, 4.02), (L - 1.05, .12, 4.18), (L - .75, .40, 4.00), (L - .75, .36, 4.24), (L + .02, .30, 3.98), (L + .02, .24, 4.18)) for s in (-1, 1)], g, .05, **k); m.box((L - .72, -.28, 3.94), (L - .06, .28, 4.02), 'window__fff2c4', .03, **k)
    m.save(floor=.45)

MAKERS = dict(o46_156=town.bin_, o46_195=lamp_square, o46_196=lamp_banners, o46_197=fountain, o46_204=gym, o46_205=liner,
    o46_206=yacht(-90, 'c84a50', '8f3038', 'c2ccd8', 'dfe7ee', '9aa6b4'), o46_207=yacht(180, '464850', '26282f', '3a3c44', '5c5f68', '33353c', 'window__9aa0b8'), o46_208=yacht(0, '2a66c8', '1d4690', 'b9aea6', 'ece2da', 'a89f98'), o46_209=yacht(-29.5, 'c8942a', '80601c', 'b4c0ce', 'dfe7ee', '94a0b0'),
    o46_292=clouds, o46_293=screen, o46_318=harbour_ferry, o95_195=lamp_square, o95_262=four_door(-1, 'planks__a45426', 'planks__7a3c1a', paint('eaa02c')), o95_451=four_door(1, 'planks__484856', 'planks__343040', paint('eaa02c')),
    o4_194=street_lamps, o4_234=glazed_doors, o4_93=town.center_door)
if __name__ == '__main__': main(MAKERS)
