"""Single built things that were reliefs of an old picture before: PWT's arch, Driftveil's tunnel, toll and bridge, Virbank's cranes and walkways, fire escapes, Castelia's gate and harbour things.
Places are measured from the old faces; lengths in metres."""
from terrain import *
from land_relief import *
from land_build import *
M_ = lambda c: 'metal_painted__' + c
def bounds(F): return V(min(p[i] for f in F for p in f.p) for i in range(3)), V(max(p[i] for f in F for p in f.p) for i in range(3))
def curve(P, n=6):
    """A soft line through the points."""
    P = [V(p) for p in P]; Q = [P[0]*2 - P[1]] + P + [P[-1]*2 - P[-2]]
    return [((b*2) + (c - a)*t + (a*2 - b*5 + c*4 - d)*t*t + (b*3 - a - c*3 + d)*t**3)*.5 for a, b, c, d in zip(Q, Q[1:], Q[2:], Q[3:]) for t in [i/n for i in range(n)]] + [P[-1]]
def bar(m, a, b, r, mat, n=6): m.cyl(a, b, r, mat, n, 0)

# ---- the PWT
def arch(land, slot, F):
    """The orange lattice bow; it leans back a little like the old one."""
    m = land.m; lo, hi = bounds(F); cx = (lo.x + hi.x)/2; o, d, w = M_('f0982c'), M_('c87814'), M_('ffb850'); z = lo.z - 2.98
    up = [(-2.23, 3.67), (-1.77, 3.99), (-1.17, 4.28), (-.57, 4.42), (0, 4.49), (.57, 4.42), (1.17, 4.28), (1.77, 3.99), (2.23, 3.67)]; dn = [(-1.94, 2.98), (-1.5, 3.28), (-1.01, 3.51), (-.49, 3.64), (0, 3.68), (.49, 3.64), (1.01, 3.51), (1.5, 3.28), (1.94, 2.98)]
    y0, y1 = lo.y + .14, hi.y - .06; at = lambda p, y: V((cx + p[0], y, p[1] + z))
    for y in (y0, y1):
        for L, r in ((up, .085), (dn, .075)): m.tube(curve([at(p, y) for p in L], 4), r, o, 10)
        for i in range(8):
            a, b = (up[i], dn[i+1]) if i < 4 else (dn[i], up[i+1]); m.tube([at(a, y), at(b, y)], .038, w, 8)
        for i in range(9): m.tube([at(up[i], y), at(dn[i], y)], .045, d, 8)
    for i in range(9):
        for L in (up, dn): bar(m, at(L[i], y0), at(L[i], y1), .04, d, 8); m.ball(at(L[i], y0 - .03), .075 if L is up else .065, w, n=2)
        if i < 8: bar(m, at(up[i], y0), at(up[i+1], y1), .028, o)
def arch_post(land, slot, F):
    m = land.m
    for g, lo, hi in groups([f for f in F if f.middle.z < 2.2], .1):
        c = V(((lo.x + hi.x)/2, (lo.y + hi.y)/2, lo.z)); b, l, k = M_('5a66c0'), M_('8290e0'), M_('2c2e38')
        m.lathe([(.36, 0), (.36, .10), (.32, .14), (.30, .95), (.34, .98), (.34, 1.12), (.30, 1.15), (.30, 2.08), (.34, 2.12), (.34, 2.18)], c, b, 24); m.lathe([(.35, 2.14), (.35, 2.33)], c, 'window__ff6a20', 24); m.lathe([(.35, 2.33), (.37, 2.34), (.37, 2.40), (.34, 2.42)], c, k, 24); m.lathe([(.34, 2.42), (.35, 2.45), (.33, 2.54), (.22, 2.60), (0, 2.60)], c, k, 24)
        for i in range(8): a = math.radians(45*i + 22.5); o = V((math.cos(a), math.sin(a), 0)); m.tube([c + o*.305 + V((0, 0, z)) for z in (.18, .92)], .022, l, 6); m.tube([c + o*.305 + V((0, 0, z)) for z in (1.18, 2.06)], .022, l, 6)
        m.ball(c + V((0, 0, 2.72)), .24, M_('d8343c'), n=3)
def arch_foot(land, slot, F):
    """The yellow shoes in which the bow ends."""
    for g, lo, hi in groups(F, .1):
        s = 1 if (lo.x + hi.x)/2 > sum(sum(p.x for p in f.p)/len(f.p) for f in F)/len(F) else -1; c = (lo + hi)/2; x = lambda a: c.x + s*a
        land.m.prism([(x(-.26), lo.z - .02), (x(-.02), lo.z - .14), (x(.30), hi.z - .06), (x(.04), hi.z + .10)], lo.y - .03, hi.y + .03, M_('f4d824'), .035)
def arch_sign(land, slot, F):
    """A green plate with a pale arrow to each side."""
    m = land.m; lo, hi = bounds(F); c = (lo + hi)/2; w, h = (hi.x - lo.x)/2, (hi.z - lo.z)/2; P = lambda k, y: [(c.x + w*k*a, c.z + h*k*b) for a, b in ((1, 0), (.5, 1), (-.5, 1), (-1, 0), (-.5, -1), (.5, -1))]
    m.prism(P(1.06, 0), lo.y - .02, hi.y + .04, M_('4c8424'), .03); m.prism(P(.94, 0), lo.y - .045, lo.y, M_('6cac34'), .012)
    for s in (1, -1): m.prism([(c.x + s*w*a, c.z + h*b) for a, b in ((.82, 0), (.42, .72), (.16, .72), (.46, .14), (.06, .14), (.06, -.14), (.46, -.14), (.16, -.72), (.42, -.72))][::s], lo.y - .085, lo.y - .03, M_('b8f478'), .012)

# ---- Driftveil: the tunnel under the sea, its toll, the bridge
def tunnel(land, slot, F):
    m = land.m; lo, hi = bounds(F); X, Y, Z = lo.x + 16, (lo.y + hi.y)/2 + 8.375, lo.z + 1; T = lambda x, y, z=0: (x + X, y + Y, z + Z); y, k, g, l, t = M_('f0dc1c'), M_('1c1c20'), M_('4c5058'), M_('6c727c'), M_('3494ac'); box = lambda a, b, c, e=.04: m.box(T(*a), T(*b), c, e)
    for a, b in ((-10.75, -10), (-6, -5.25)):
        box((-14.02, a, .1), (-13.5, b, 4.12), y); m.prism([(T(-16, 0)[0], T(0, 0, .1)[2]), (T(-14, 0)[0], T(0, 0, .1)[2]), (T(-14, 0)[0], T(0, 0, 1.12)[2]), (T(-15.5, 0)[0], T(0, 0, 1.12)[2])], T(0, a)[1], T(0, b)[1], y, .05)
    box((-14.02, -10.75, 3.72), (-13.5, -5.25, 4.14), y); n = 6
    for i in range(n):      # warning stripes on the sides, the front and the top
        z = .35 + i*.62
        for q, h in ((-10.75, -.012), (-5.25, .012)): m.prism([(T(-14.0, 0)[0], T(0, 0, z)[2]), (T(-13.52, 0)[0], T(0, 0, z + .22)[2]), (T(-13.52, 0)[0], T(0, 0, z + .52)[2]), (T(-14.0, 0)[0], T(0, 0, z + .30)[2])], *sorted((T(0, q)[1], T(0, q + h)[1])), k, 0)
        for q in (-10.72, -5.97): m.prism([(T(0, q)[1], T(0, 0, z + 1.0)[2]), (T(0, q + .69)[1], T(0, 0, z + 1.3)[2]), (T(0, q + .69)[1], T(0, 0, z + 1.6)[2]), (T(0, q)[1], T(0, 0, z + 1.3)[2])], T(-14.035, 0)[0], T(-14, 0)[0], k, 0, axis='x') if z + 1.6 < 3.7 else None
    for i in range(7): q = -10.6 + i*.78; m.prism([(T(-14.0, 0)[0], T(0, q)[1]), (T(-13.52, 0)[0], T(0, q + .22)[1]), (T(-13.52, 0)[0], T(0, q + .56)[1]), (T(-14.0, 0)[0], T(0, q + .34)[1])], T(0, 0, 4.13)[2], T(0, 0, 4.155)[2], k, 0, axis='z')
    S = [(-13.5, .1), (-13.5, 4.02), (-12, 4.12), (-9.68, 3), (-8.5, 1.12), (-8.5, .1)]; P = lambda L: [(T(x, 0)[0], T(0, 0, z)[2]) for x, z in L]
    for a, b, s in ((-10.75, -10.35, -1), (-5.65, -5.25, 1)):      # the shell's two sides with their sunk fields
        m.prism(P(S), T(0, a)[1], T(0, b)[1], g, .06); e = a if s < 0 else b
        for L in ([(-13.3, 2.95), (-13.3, 3.72), (-12.15, 3.72), (-10.0, 2.72), (-9.45, 1.85), (-10.05, 1.85), (-10.55, 2.25), (-12.15, 2.95)], [(-12.85, .55), (-12.85, 2.6), (-12.2, 2.6), (-10.75, 1.95), (-9.6, .95), (-9.6, .55)]): m.prism(P(L), *sorted((T(0, e - s*.05)[1], T(0, e + s*.05)[1])), l, .045)
        m.prism(P([(-13.4, .16), (-12.6, 1.2), (-12.6, 3.7), (-12.1, 3.8), (-9.8, 2.7), (-8.8, 1.0), (-8.8, .16), (-8.8, -1), (-9.2, -1)]), *sorted((T(0, (b if s < 0 else a))[1], T(0, (b if s < 0 else a) - s*.02)[1])), 'flat__101114', 0)
    for (a, c), (b, d) in zip(S[1:5], S[2:5]):      # the roof between them, with ribs
        n = V((c - d, 0, b - a)).normalized()*(-1 if b < a else 1); n = n if n.z > 0 else -n; A, B = V(T(a, 0, c)), V(T(b, 0, d))
        Q = [A, B, B - n*.22, A - n*.22]; m.prism([(p.x, p.z) for p in Q], T(0, -10.6)[1], T(0, -5.4)[1], g, .04)
        for q in (-10.45, -8.9, -7.35, -5.8): R = [A.lerp(B, .06), A.lerp(B, .94)]; m.prism([(p.x, p.z) for p in (R[0], R[1], R[1] + n*.07, R[0] + n*.07)], T(0, q)[1], T(0, q + .25)[1], l, .025)
        for f in (.06, .94): p = A.lerp(B, f); m.box(p + V((-.08, T(0, -10.5)[1], -.02)), p + V((.08, T(0, -5.5)[1], .08)), l, .025)
    m.quad([T(-8.75, -10.4, -1), T(-8.75, -5.6, -1), T(-8.75, -5.6, 1.1), T(-8.75, -10.4, 1.1)][::-1], 'flat__08090c'); box((-8.7, -10.6, .1), (-8.5, -5.4, 1.12), g)
    m.prism([(T(-15.19, 0)[0], T(0, 0, .1)[2]), (T(-7.94, 0)[0], T(0, 0, .1)[2]), (T(-7.94, 0)[0], T(0, 0, .75)[2]), (T(-14.69, 0)[0], T(0, 0, .75)[2])], T(0, -11.5)[1], T(0, -11)[1], t, .06); box((-8.44, -11.02, .1), (-7.94, -5.25, .75), t, .06)
def toll(land, slot, F):
    for g, lo, hi in groups(F, .1):
        c = (lo + hi)/2
        if hi.z - lo.z > 2: land.put('hd_toll_post', (c.x, c.y, lo.z), 0)
        else: far = [f for f in g if f.middle.z > 1.2 + lo.z - .12 and abs(f.n.z) > .9 and f.area > .4]; e = far[0].middle.y if far else c.y; up = e > c.y; land.put('hd_toll_bar', (c.x, lo.y + .7 if up else hi.y - .53, lo.z), 0 if up else 180)
def balusters(land, slot, F):
    """The bridge's parapet: framed white plates one beside the other."""
    m = land.m
    for f, i, j, p in cells(F):
        a, b = f.at(i + 3/16, j), f.at(i + 13/16, j + 1); lo, hi = V(map(min, a, b)), V(map(max, a, b)); X = hi.x - lo.x > hi.y - lo.y; t = V((0, .09, 0)) if X else V((.09, 0, 0)); d = V((.14, 0, 0)) if X else V((0, .14, 0)); h = hi.z - lo.z
        m.box(lo - t, hi + t, M_('5c6068'), .02); m.box(lo + d - t*1.25 + V((0, 0, h*.18)), hi - d + t*1.25 - V((0, 0, h*.34)), 'plaster__f0f0ec', .02)
def bridge(land, slot, F): solid(land, slot, F, .05, tex='plaster'); sheet(land, slot, F, [('rect', 15.4, 1, 30.8, 14, .03, 'a4a4a6'), ('rect', 15.4, 16, 30.8, 30, .03, '8c8c90'), ('rect', 17, 18, 29, 28, .055, 'e4e4e0')], base=False, tex='plaster')

# ---- Virbank
def crane_tracks(land, slot, F):
    for g, lo, hi in groups([f for f in F if f.middle.z < 1.3 and max(f.p[i].z for i in range(len(f.p))) < 1.3], .1): c = (lo + hi)/2; land.put('hd_crane_tracks', (c.x, c.y, lo.z), 90 if hi.y - lo.y > hi.x - lo.x else 0)
    rope = [f for f in F if f.middle.z > 1.3 or min(p.z for p in f.p) < 0]; tight = max(rope, key=lambda f: max((p - q).length for p in f.p for q in f.p) if min(p.z for p in f.p) > 2 else 0); a, b = max(((p, q) for p in tight.p for q in tight.p if p.z < q.z), key=lambda k: (k[0] - k[1]).length)      # the stay from the frame to the tip shows where the arm points
    u = V((b.x - a.x, b.y - a.y, 0)).normalized(); O = a + u*1.417; land.put('hd_crane', (O.x, O.y, .12), -math.degrees(math.atan2(u.y, u.x))); tip = O + u*8.62 + V((-u.y, u.x, 0))*0
    low = min((p for f in rope for p in f.p), key=lambda p: p.z)
    if low.z < 0: land.m.tube([b - V((0, 0, .5)), low], .05, 'flat__3a2c20', 8)
    else:
        L = [q for f in rope if f is not tight and f.middle.z < 6 and not (f.p and min((p - a).length for p in f.p) < .05) for q in f.p]; K = {}
        for q in L: K.setdefault(round((q - O).dot(u)*1.2), []).append(q)
        P = sorted((sum(q, V((0, 0, 0)))/len(q) for q in K.values()), key=lambda p: (p - O).dot(u)); land.m.tube(curve(P, 4), .05, 'flat__3a2c20', 8)
def barrels(land, slot, F):
    """The arm and the cab are in hd_crane; what stands apart are two drums."""
    for g, lo, hi in groups(F, .05):
        if max(hi.x - lo.x, hi.y - lo.y) < 1: land.put('hd_drum', ((lo.x + hi.x)/2, (lo.y + hi.y)/2, lo.z), land.r.uniform(0, 360))
STUD = [('rect', 4*i + 1, y, 4*i + 3, y + 2, .035, 'c0c0b8') for i in range(8) for y in (21, 25)]
def walkway(land, slot, F):
    """The complex's steel walkways: studded plates in a pale frame; the pipe on them stays round."""
    P = [f for f in F if texel(slot, f)[2] < 15]; F = [f for f in F if f not in P]
    if P: reliefs(mat='metal_painted__ffffff', depth=.05, merge=7)(land, slot, P)
    sheet(land, slot, F, [('rect', 0, 19.5, 32, 28.5, .015, '94948c')] + STUD + [('rect', 0, 36, 13, 44.4, .015, '94948c')] + [('rect', 2 + 4*i, y, 4 + 4*i, y + 2, .035, 'c0c0b8') for i in range(3) for y in (37.4, 41)] + [('poly', [(18.6, 37.4), (22.4, 40), (18.6, 42.6)], .03, '7c7c74'), ('rect', 4, 55, 27.4, 64, .015, '94948c')] + [('rect', x, y, x + 2, y + 2, .035, 'c0c0b8') for x in (6, 23) for y in (56, 60)])

# ---- the alley
def fire_escape(land, slot, F):
    m = land.m; d, i_, w = M_('4c5468'), M_('343a48'), M_('a08464')
    for g, lo, hi in groups(F, .1):
        X, Y = lo.x, lo.y; B = lambda a, b, c, e=0: m.box((X + a[0], Y + a[1], lo.z + a[2]), (X + b[0], Y + b[1], lo.z + b[2]), c, e)
        for k in range(1, 6):
            z = 2*k
            for a, b in (((0, 0), (1.44, .07)), ((0, 3.69), (1.44, 3.76)), ((1.37, 0), (1.44, 3.76)), ((0, 0), (.07, 3.76)), ((.27, 1.26), (1.37, 1.31)), ((.27, 3.21), (1.37, 3.26))): B((*a, z - .07), (*b, z + .03), d, .01)
            for j in range(29):      # the grating, open where the stair comes up
                y = .12 + j*.125
                if 1.28 < y < 3.22: B((.05, y, z - .02), (.31, y + .035, z + .01), i_)
                else: B((.05, y, z - .02), (1.38, y + .035, z + .01), i_)
            for a, b in (((0, 0), (1.44, .07)), ((0, 3.69), (1.44, 3.76)), ((1.37, 0), (1.44, 3.76))): B((*a, z + .56), (*b, z + .63), w, .012); B((*a, z + .10), (*b, z + .13), i_)
            for j in range(1, 21): B((1.39, j*.178, z + .12), (1.42, j*.178 + .025, z + .57), i_)
            for j in range(1, 8):
                for y in (.02, 3.71): B((j*.178, y, z + .12), (j*.178 + .025, y + .03, z + .57), i_)
            for x, y in ((0, 0), (1.37, 0), (0, 3.69), (1.37, 3.69)): B((x, y, z - .07), (x + .07, y + .07, z + .60), d)
            for y in (.03, 3.73): bar(m, V((X + .02, Y + y, lo.z + z - .75)), V((X + 1.3, Y + y, lo.z + z - .06)), .028, d)
            for x in (.42, 1.17): m.prism([(Y + 1.32, lo.z + z - 2), (Y + 1.5, lo.z + z - 2), (Y + 3.18, lo.z + z), (Y + 3.0, lo.z + z)], X + x, X + x + .04, d, 0, axis='x')
            for j in range(9): f = (j + .5)/9; B((.44, 1.33 + 1.7*f, z - 2 + 2*f - .02), (1.19, 1.53 + 1.7*f, z - 2 + 2*f + .015), i_)
            for x in (.42, 1.21): bar(m, V((X + x, Y + 1.4, lo.z + z - 1.4)), V((X + x, Y + 3.0, lo.z + z + .5)), .018, w)

# ---- Castelia
def gate_shell(land, slot, F):
    """The way down to the street's gate: pale metal sides, a green roof with a sunk middle, light from inside."""
    m = land.m; lo, hi = bounds(F); X, Y, Z = (lo.x + hi.x)/2, lo.y + 2, lo.z - .12; s_, g, g2, w = M_('a4c0cc'), M_('5cd454'), M_('48b044'), M_('d0e4ec'); side = [(3.75, .12, -2), (3.75, 1.69, -1.62), (3.26, 2.66, -1.38), (2.69, 2.66, -1.38), (3.19, 1.69, -1.62), (3.19, .12, -2)]
    def loft(P, mat, bevel):      # P: (x, z, y in front); all go back to the wall
        bm = bmesh.new(); a = [bm.verts.new((X + x, Y + y, Z + z)) for x, z, y in P]; b = [bm.verts.new((X + x, Y + 4, Z + z)) for x, z, _ in P]; n = len(P); bm.faces.new(a); bm.faces.new(b[::-1]); [bm.faces.new((a[i], b[i], b[(i+1) % n], a[(i+1) % n])) for i in range(n)]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); m.add(bm, mat, bevel)
    for s in (1, -1):
        loft([(s*x, z, y) for x, z, y in side], s_, .05)
        for a, b, c, e in ((-.9, 1.1, .45, 1.45), (1.5, 3.5, .45, 1.45)): m.box((X + s*3.75 - .02, Y + a, Z + c), (X + s*3.75 + .02, Y + b, Z + e), w, .015); m.box((X + s*3.75 - .035, Y + a + .12, Z + c + .12), (X + s*3.75 + .035, Y + b - .12, Z + e - .12), 'window__c8e4f0', .01)
        m.box((X + s*3.47 - .13, Y - 2.0, Z + .75), (X + s*3.47 + .13, Y - 1.72, Z + 1.35), w, .03); m.tube([V((X + s*3.12, Y - 1.95 + .24*t, Z + .2 + 1.4*t)) for t in (0, .5, 1)], .03, 'window__e8f8ff', 8)
    loft([(x, z, -1.40) for x, z in ((-3.32, 2.60), (-2.8, 3.0), (-2.25, 3.0), (-2.25, 2.78), (2.25, 2.78), (2.25, 3.0), (2.8, 3.0), (3.32, 2.60))], g, .05); m.box((X - 2.3, Y - 1.42, Z + 2.62), (X + 2.3, Y - .75, Z + 3.0), g, .05)
    for i in range(6): y = Y + .1 + i*.68; m.box((X - 2.2, y, Z + 2.77), (X + 2.2, y + .08, Z + 2.82), g2, .015)
    m.box((X - 2.75, Y - 1.36, Z + 2.26), (X + 2.75, Y - 1.1, Z + 2.62), s_, .04); m.box((X - 2.5, Y - 1.39, Z + 2.35), (X + 2.5, Y - 1.3, Z + 2.53), 'window__f4fcff', .02)
def gate_floor(land, slot, F):
    """The bright inside, the tiles in front and the low step round them."""
    m = land.m; lo, hi = bounds([f for f in F if min(p.z for p in f.p) > 0]); X, Y, Z = (lo.x + hi.x)/2, lo.y + 3.62, lo.z - .12; white = 'flat__f4f8fc'; Q = lambda P, c: m.quad([(X + x, Y + y, Z + z) for x, y, z in P], c)
    deep = [f for f in F if min(p.z for p in f.p) < 0]; land.faces(deep, white)
    Q([(-3.19, 1.2, .12), (3.19, 1.2, .12), (3.19, 1.2, 2.66), (-3.19, 1.2, 2.66)], white); Q([(-2.69, -1.3, 2.6), (-2.69, 1.2, 2.6), (2.69, 1.2, 2.6), (2.69, -1.3, 2.6)], 'window__f4fcff')
    for i in range(5): x = X - 2.6 + i*1.3; m.box((x - .05, Y + .95, Z + .12), (x + .05, Y + 1.1, Z + 2.4), M_('c4d8e0'), .015)
    m.box((X - 3.1, Y + .95, Z + 2.2), (X + 3.1, Y + 1.12, Z + 2.34), M_('c4d8e0'), .015); m.box((X - 3.1, Y + .95, Z + .12), (X + 3.1, Y + 1.12, Z + .24), M_('c4d8e0'), .015)
    Q([(-3.19, -.51, .125), (3.19, -.51, .125), (3.19, 1.2, .125), (-3.19, 1.2, .125)], tinted('town_paving', 'e8e4e0'))
    for i in range(6):
        for j in range(2): x, y = X - 3.17 + i*1.058, Y - 2 + j*.75; m.box((x + .012, y + .012, Z + .06), (x + 1.046, y + .738, Z + .135), 'plaster__f0ccb0' if (i + j) % 2 else 'plaster__e4b898', .015)
    for k, (c, h) in enumerate((('b0c4d0', .145), ('c4dce8', .16), ('aabec8', .175), ('cce4f0', .19))): f = 1 - k*.17; m.prism([(X + 3.75*(1 - k*.06), Y - 2 + .001*k), (X - 3.75*(1 - k*.06), Y - 2 + .001*k), (X - 3*(1 - k*.075), Y - 2 - 1.62*f), (X + 3*(1 - k*.075), Y - 2 - 1.62*f)], Z + .02, Z + h - .045, 'plaster__' + c, .014, axis='z')
def chains(land, slot, F):
    """The pier's orange and white posts with blue ropes that hang between them."""
    m = land.m; P = []; rope = []
    for f in F:
        c, x, y = texel(slot, f)
        if x >= 3.2: rope.append(f)
        else:
            q = f.middle; k = next((k for k in P if (k[0]/k[1] - q).xy.length < .3), None)
            if k: k[0] += q; k[1] += 1; k[2] = min(k[2], min(p.z for p in f.p))
            else: P.append([V(q), 1, min(p.z for p in f.p)])
    P = [V((s.x/n, s.y/n, z)) for s, n, z in P]
    for p in P: m.lathe([(.13, 0), (.13, .05), (.07, .08)], p, M_('5c6c80'), 16); m.lathe([(.065, .06), (.065, .46)], p, M_('ececec'), 16); m.lathe([(.072, .46), (.072, .88), (.05, .94), (0, .95)], p, M_('e8582c'), 16)
    done = set()
    for f in rope:
        k = sorted(range(len(P)), key=lambda i: min((V((q.x, q.y, 0)) - V((P[i].x, P[i].y, 0))).length for q in f.p))[:2]
        if len(k) < 2 or tuple(sorted(k)) in done or (P[k[0]] - P[k[1]]).length > 2.6: continue
        done.add(tuple(sorted(k))); a, b = P[k[0]], P[k[1]]; m.tube([a.lerp(b, t/8) + V((0, 0, .66 - .20*math.sin(math.pi*t/8))) for t in range(9)], .035, M_('3c5cb0'), 8)
def stops(land, slot, F):
    """Kerbs that stop a wheel, yellow with dark bands round them."""
    m = land.m
    for g, lo, hi in groups(F, .05):
        X = hi.x - lo.x > hi.y - lo.y; L = max(hi.x - lo.x, hi.y - lo.y); W = min(hi.x - lo.x, hi.y - lo.y); h = hi.z - lo.z; c = (lo + hi)/2; T = Matrix.Translation((c.x, c.y, lo.z)) @ Matrix.Rotation(0 if X else math.pi/2, 4, 'Z'); prof = lambda e: [(-W/2 - e, 0), (W/2 + e, 0), (W/2 - .06 + e, h + e), (-W/2 + .06 - e, h + e)]
        m.prism(prof(0), -L/2, L/2, M_('ecc850'), .03, axis='x', M=T); n = max(1, round(L/1.0))
        for i in range(n):
            bm = bmesh.new(); a = -L/2 + L*(i + .28)/n; w = L/n*.42; R = [[bm.verts.new((x + (.10 if z > .01 else 0) + (y + W/2)*.35, y, z)) for y, z in prof(.006)] for x in (a, a + w)]; [bm.faces.new((R[0][j], R[1][j], R[1][(j+1) % 4], R[0][(j+1) % 4])) for j in range(4)]; bm.faces.new(R[0][::-1]); bm.faces.new(R[1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); m.add(bm, M_('4c4638'), M=T)
def manhole(land, slot, F):
    for g, lo, hi in groups(F, .05):
        c = V(((lo.x + hi.x)/2, (lo.y + hi.y)/2, hi.z)); s = (hi.x - lo.x)/2; m = land.m; m.lathe([(.98*s, -.02), (.98*s, .012), (.90*s, .02)], c, 'plaster__9c9c90', 40); m.lathe([(.90*s, .01), (.88*s, .032), (.76*s, .032), (.74*s, .012)], c, M_('ccccbc'), 40); m.lathe([(.75*s, .014), (0, .014)], c, M_('4c4c46'), 40); m.lathe([(.12*s, .014), (.11*s, .03), (0, .03)], c, M_('ccccbc'), 16)
        for i in range(-3, 4):
            q = i*.2*s; w = math.sqrt(max(0, (.73*s)**2 - q*q))
            for a in (45, -45): m.box((-w, q - .022*s, .008), (w, q + .022*s, .026), M_('6c6458'), .004, M=Matrix.Translation(c) @ Matrix.Rotation(math.radians(a), 4, 'Z'))
RULES = [
    (r'out56_gate01', arch), (r'out56_gate02', arch_post), (r'out56_gate03', arch_foot), (r'out56_gate04', arch_sign), (r'out56_gate06', drop), (r'out9_ana', tunnel), (r'out9_cp1', toll), (r'out9_hashi2', balusters), (r'out9_hashi1', bridge),
    (r'c13_crane1', crane_tracks), (r'c13_crane2', barrels), (r'd23_ps01', walkway), (r'out69_kai01', fire_escape), (r'out69_mchi1', kerb('michi02b__b0b0b0')),
    (r'gate_1', gate_shell), (r'gate_4', gate_floor), (r'c3_baypole', chains), (r'c3_bayblock3', stops), (r'c3_manhole', manhole)]
