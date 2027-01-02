"""The Strange House's furniture (it moves between the visits: every piece has its own name, origin and axis), and the homes' things that stand in its rooms and in Opelucid's (i65_*, i32_*).
  convert/blend.sh art/models/strange.py [names]      The floor is at z = -0.12."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rooms_0 import *
W_ = lambda c: 'wood__' + c
C_ = lambda c: 'carpet__' + c
G = -.12
def settee(m, seed, sag):
    """Back at -x, seat to +x: brown cloth with woven stripes, a pale seat that has gone flat, one cushion torn."""
    r = random.Random(seed); wood, cloth = W_('4a3026'), C_('4a3c36'); stripes = [C_(c) for c in ('b4aca0', '6e5a4c', '8a8074')]
    for x in (-.34, .36):
        for y in (-1.10, 1.10): m.box((x - .05, y - .05, G), (x + .05, y + .05, .20), W_('2e1e1a'), .015)
    m.box((-.40, -1.24, .10), (.44 + sag, 1.24, .34), wood, .03); m.prism([(-.43, .30), (-.20, .30), (-.20, .74), (-.27, .83), (-.40, .83), (-.45, .76)], -1.24, 1.24, cloth, .02, axis='y')
    for i in range(7):      # stripes of the weave go over the back
        y = -1.06 + i*.353
        for k, (o, w) in enumerate(((0, .05), (.085, .025), (-.085, .025))): m.prism([(-.19, .52), (-.19, .745), (-.262, .842), (-.408, .842), (-.462, .765), (-.462, .5)], y + o - w/2, y + o + w/2, stripes[k and 1], 0, axis='y')
    for s in (-1, 1):
        a, b = sorted((s*.98, s*1.30)); m.box((-.22, a, .28), (.44 + sag, b, .66), cloth, .035)
        for x in (-.10, .12, .34): m.box((x - .03, a - .006, .30), (x + .03, b + .006, .667), stripes[0], 0); m.box((x + .045, a - .006, .30), (x + .065, b + .006, .667), stripes[1], 0)
    e = [(-.20, -.98), (.42, -.98), (.50 + sag, -.55), (.50 + sag, .55), (.42, .98), (-.20, .98)]; m.prism(e, .30, .50, C_('a8a092'), .03, axis='z')
    for y in (-.33, .33): m.box((-.19, y - .012, .49), (.49 + sag, y + .012, .504), C_('6e665c'), 0)
    y = r.choice((-.62, .0, .62)); m.prism([(.02, y - .16), (.20, y - .10), (.30, y + .12), (.10, y + .18), (-.06, y + .06)], .49, .507, C_('5c4a3e'), 0, axis='z'); m.ball((.13, y + .02, .50), .10, C_('c8c0ac'), (1, .8, .45), n=1, rough=.3, seed=seed, smooth=False)      # the stuffing comes out
def tub(m, high, seed):
    """An eight-sided wooden tub with dry earth; what stood in it is dead."""
    r = random.Random(seed); S = lambda R, t=0: [(R*math.cos(math.radians(22.5 + 45*i + t)), R*math.sin(math.radians(22.5 + 45*i + t))) for i in range(8)]; a, b, d = W_('8a5636'), W_('9c663e'), W_('5a3626')
    for i in range(8):
        for z0, z1, q0, q1, c in ((G, .14, .50, .62, d), (.13, .38, .60, .84, a), (.37, .60, .82, .88, b), (.60, .82, .88, .90, a)):
            p, q = [[(k*math.cos(math.radians(t)), k*math.sin(math.radians(t)), z) for t in (22.5 + 45*i, 67.5 + 45*i)] for k, z in ((q0, z0), (q1, z1))]; m.quad([p[0], p[1], q[1], q[0]], c, smooth=False)
    for R, z, h in ((.875, .36, .05), (.915, .60, .045)):
        o, n = S(R + .035), S(R - .03); [m.prism([o[i-1], o[i], n[i], n[i-1]], z, z + h, d, .008, axis='z') for i in range(8)]
    o, n = S(.96), S(.72); [m.prism([o[i-1], o[i], n[i], n[i-1]], .80, .97, b if i % 2 else W_('a87048'), .02, axis='z') for i in range(8)]
    for i in range(8): t = math.radians(45*i); M = Matrix.Rotation(t, 4, 'Z'); m.box((.80, -.07, .44), (.865, .07, .56), d, .012, M=M)      # one dark block in every side
    m.prism(S(.74), .6, .86, 'flat__3c2a26', 0, axis='z')
    for i in range(9): t = r.uniform(0, 6.28); q = r.uniform(.15, .58); m.ball((q*math.cos(t), q*math.sin(t), .86), r.uniform(.05, .11), 'flat__' + r.choice(('4a342c', '5a4034', '332420')), (1, 1, .6), n=1, rough=.2, seed=i, smooth=False)
    def stem(p, d, l, w, k):
        q = p + d*l*.55; e = q + (d + V((r.uniform(-.45, .45), r.uniform(-.45, .45), r.uniform(-.1, .2)))).normalized()*l*.45; c = W_(('4c3c3a', '5c4a46')[k % 2]); m.tube([p, q, e], [w, w*.75, w*.3], c, 5, smooth=False)
        if k: [stem(p + d*l*f, (d*.5 + V((math.cos(t), math.sin(t), r.uniform(.1, .7)))).normalized(), l*r.uniform(.28, .42), w*.55, k - 1) for f, t in ((.38, r.uniform(0, 6.3)), (.6, r.uniform(0, 6.3)))]
    for i, (x, y, h) in enumerate(((-.12, .05, 1), (.20, -.06, .72), (-.30, -.14, .5), (.04, .24, .6), (.30, .22, .4))): stem(V((x, y, .84)), V((r.uniform(-.16, .16), r.uniform(-.16, .16), 1)).normalized(), (high - .86)*h, .042, 2 if i < 2 else 1)
    for i in range(5): t = r.uniform(0, 6.28); q = r.uniform(.25, .6); m.prism([(-.10, 0), (0, -.045), (.11, .01), (0, .05)], .88, .895, 'flat__7a6044', 0, axis='z', M=place(q*math.cos(t), q*math.sin(t), 0, r.uniform(0, 360)))      # the last leaves
def lantern(m, seed):
    """A standing lamp that burns although nobody lit it: eight panes of oiled paper between iron ribs."""
    ring = lambda q, z, t=0: [(q*math.cos(math.radians(45*i + t)), q*math.sin(math.radians(45*i + t)), z) for i in range(8)]; iron, wood = 'flat__2a1e1e', W_('50301f'); r = random.Random(seed)
    for (q0, z0), (q1, z1), c in (((.41, G), (.41, G + .07), wood), ((.41, G + .07), (.31, .06), W_('643e28')), ((.31, .06), (.12, .12), wood)):
        A, B = ring(q0, z0), ring(q1, z1); [m.quad([A[i-1], A[i], B[i], B[i-1]], c, smooth=False) for i in range(8)]
    for z, q in ((.12, .10), (.62, .075), (1.14, .07)): m.cyl((0, 0, z), (0, 0, z + .09), q, W_('7a5030'), 8, .012)
    m.cyl((0, 0, .1), (0, 0, 1.50), .048, wood, 8, 0); P = ((.38, 1.43), (.25, 1.91), (.13, 2.03)); torn = r.randrange(5, 8)
    for k, ((q0, z0), (q1, z1)) in enumerate(zip(P, P[1:])):
        A, B = ring(q0, z0), ring(q1, z1)
        for i in range(8):
            if k == 0:
                at = lambda u, v: V(A[i-1]).lerp(V(A[i]), u).lerp(V(B[i-1]).lerp(V(B[i]), u), v); m.quad([A[i-1], A[i], B[i], B[i-1]], 'lamp__c8803c' if i != torn else 'lamp__6e3c22', smooth=False); n = V((math.cos(math.radians(45*i - 22.5)), math.sin(math.radians(45*i - 22.5)), .2))*.006
                if i != torn: m.quad([at(u, v) + n for u, v in ((.16, .14), (.84, .14), (.80, .82), (.20, .82))], 'lamp__f0c070', smooth=False)
            else: m.quad([A[i-1], A[i], B[i], B[i-1]], 'lamp__a8602c', smooth=False)
            m.cyl(A[i], B[i], .016, iron, 4, 0)
    for q, z in P: R = ring(q + .008, z); [m.cyl(R[i-1], R[i], .022, iron, 4, 0) for i in range(8)]
    m.prism([p[:2] for p in ring(.15, 0)], 2.02, 2.07, iron, .01, axis='z'); m.ball((0, 0, 2.09), .035, iron, n=1, smooth=False); m.prism([p[:2] for p in ring(.36, 0)], 1.44, 1.45, 'lamp__f0c070', 0, axis='z')
TEAL, TEAL2, TEAL3, LEG = C_('3e6c7a'), C_('4c7e8a'), C_('284852'), 'metal_painted__70747a'
def seat(m, M, legs, seed):
    """The library's chair in its own axes (back at -x, floor at z 0); legs: which of the four it still has."""
    k = dict(M=M); m.box((-.24, -.31, .40), (.33, .31, .47), TEAL3, .02, **k); m.box((-.22, -.29, .455), (.32, .29, .59), TEAL, .035, **k); m.prism([(-.22, .46), (-.10, .46), (-.19, 1.03), (-.33, 1.03)], -.31, .31, TEAL2, .03, axis='y', **k); m.box((-.16, -.008, .585), (.30, .008, .594), TEAL3, 0, **k)
    for x in (-.07, .21):
        for y in (-.24, .24): m.cyl((x, y, .59), (x, y, .60), .022, TEAL3, 6, 0, **k)
    r = random.Random(seed); m.prism([(r.uniform(.05, .18) + .10*math.cos(t)*r.uniform(.6, 1.3), -.12 + .11*math.sin(t)*r.uniform(.6, 1.3)) for t in (2*math.pi*i/8 for i in range(8))], .58, .596, TEAL3, 0, axis='z', **k)      # a stain
    for i, (x, y) in enumerate(((.24, -.25), (-.14, -.25), (.24, .25), (-.14, .25))):
        if i in legs: m.cyl((x, y, .43), (x + (.09 if x > 0 else -.09), y*1.25, .0), .036, LEG, 6, 0, **k)
ALL = (0, 1, 2, 3)
def chairs(L):
    def build(m):
        for i, (x, y, z, turn, legs) in enumerate(L): seat(m, Matrix.Translation((x, y, z)) @ (Matrix(turn).to_4x4() if isinstance(turn, tuple) else Matrix.Rotation(math.radians(turn), 4, 'Z')), legs, i)
    return build
LYING, LEAN_A, LEAN_B = (((0.52, 0.596, -0.612), (-0.677, 0.724, 0.129), (0.52, 0.347, 0.78)),
                         ((0.866, 0.483, -0.13), (-0.5, 0.837, -0.224), (0.0, 0.259, 0.966)),
                         ((0.5, -0.837, 0.224), (0.866, 0.483, -0.13), (0.0, 0.259, 0.966)))
CHAIRS = {186: [(-2.55, 7.516, G, -135, ALL), (-3.478, 5.527, G, 30, ALL), (-3.504, 6.584, G, 0, ALL), (4.509, 2.517, G, 60, ALL), (4.531, 5.494, G, -90, ALL), (9.916, 7.423, .029, LYING, (0, 3)), (-2.529, 2.503, G, -105, ALL), (-9.526, 8.499, G, -30, ALL), (2.511, 7.463, G, -30, ALL), (-4.502, 4.504, G, -75, ALL)],
          187: [(-3.516, 8.54, G, 60, ALL), (-2.504, 6.634, G, -30, ALL), (-3.592, 6.584, G, 180, ALL), (-4.482, 2.794, -.116, LEAN_A, (1, 2, 3)), (3.438, 2.559, -.116, LEAN_B, (1, 2, 3)), (9.409, 2.623, G, -15, ALL), (9.457, 5.461, G, -165, ALL), (-10.505, 5.526, G, -150, ALL), (-4.493, 5.494, G, 0, ALL), (-2.583, 3.45, G, -165, ALL)]}
def dark_steps(m): stairs_down(m, '6a3c28', 'a8875a'); m.box((-2, -.75, -1.25), (-.992, .75, -1.19), F('3a2c2a'), .02)
low = lambda fn, x, y0, y1, z: bound(fn, (-x, y0, G), (x, y1, z))      # the homes' things, brought down to the floor
SAME = {3: bound(lambda m: stairs_up(m, '6a3c28', 'b0905e', '8a7350'), (-1, -.875, G), (1, .875, 1.812)), 4: bound(dark_steps, (-2, -1.062, -1.25), (.75, 1.062, .12)), 5: low(table_8, 1.25, -1.25, 1.25, .875), 11: low(vitrine, .875, 0, .5, 2), 12: low(jade_case, .875, 0, .5, 2), 126: low(COMMON[126], .875, 0, .5, 1.875), 33: bound(oak_table, (-.375, -1.375, G), (.375, 1.375, .688)), 77: ART}
THINGS = catalog(65, SAME) | catalog(32, {18: low(fridge, .438, 0, .5, 1.875), 19: bound(PALM, (None, None, G), (None, None, 1.94)), 20: bound(BIN, (None, None, G), (None, None, .55)), 35: bound(FLOWERS, (-.48, -.30, .14), (.44, .23, 1.11))})
THINGS |= {f'i65_{k}': (lambda m, a=a: settee(m, *a)) for k, a in {167: (1, .06), 180: (2, 0), 181: (3, .06)}.items()} | {f'i65_{k}': (lambda m, a=a: tub(m, *a)) for k, a in {168: (1.80, 1), 182: (1.58, 2), 183: (1.67, 5), 184: (1.80, 8)}.items()} | {f'i65_{k}': (lambda m, s=k: lantern(m, s)) for k in (169, 185)} | {f'i65_{k}': chairs(L) for k, L in CHAIRS.items()}
if __name__ == '__main__': make(THINGS)
