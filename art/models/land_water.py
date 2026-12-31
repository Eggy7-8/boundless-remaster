"""Foam, spray and falling water (see terrain.py). White lines are flat__e8f4f8, the thin edge round them clear__e8f4f8 (see-through; its strength is the vertex colour's alpha)."""
from terrain import *
from land_relief import *
FOAM, THIN = 'flat__e8f4f8', 'clear__e8f4f8'
def strip(land, P, W, mat, side=None, up=None):
    """A soft band along the points P, W wide at each; side: across it."""
    bm = bmesh.new(); L = []; n = len(P)
    for i, (p, w) in enumerate(zip(P, W)):
        d = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized(); s = side or d.cross(up or V((0, 0, 1))).normalized(); L.append([bm.verts.new(p + s*w/2*k) for k in (-1, 1)])
    for a, b in zip(L, L[1:]): bm.faces.new((a[0], a[1], b[1], b[0]))
    bm.normal_update()
    want = up or V((0, 0, 1))
    if bm.faces and sum((f.normal.dot(want) for f in bm.faces)) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    base = len(land.m.bm.verts); k = len(bm.verts); land.m.add(bm, mat, sway=(lambda p: 1) if mat == THIN else None); land.m.bent.update((base + i, (None, (1, 1, 1))) for i in range(k))
def dashes(land, a, b, across, wide=.07, long=1.7, gap=.35, wave=.03, up=.025):
    """White lines that wander from a to b, tapering at their ends, each with a thin one beside it."""
    L = (b - a).length; d = (b - a)/max(L, 1e-6); r = land.r; t = -r.random()*long; Z = V((0, 0, up))
    while t < L:
        e = t + long*r.uniform(.6, 1.35); p, q = max(0, t), min(L, e)
        if q - p > .12:
            n = max(3, round((q - p)/.16)); K = [p + (q - p)*i/n for i in range(n + 1)]; at = lambda x, o: a + d*x + across*(o + wave*math.sin(x*1.5 + a.x + a.y) + wave*.4*math.sin(x*3.4 + 1.3)) + Z; fat = lambda x: .12 + .88*min(1, (x - p)/.3, (q - x)/.3)*(1 + .25*math.sin(x*7))
            strip(land, [at(x, 0) for x in K], [wide*fat(x) for x in K], FOAM); strip(land, [at(x, wide*1.0) - Z*.3 for x in K], [wide*2.3*fat(x) for x in K], THIN)
        t = e + gap*r.uniform(.5, 1.6)
def shoreline(v=.5, wide=.07, second=None):
    """v: how high in the old picture the line lies (1 = its upper side, at the bank)."""
    def rule(land, slot, F):
        for f in F:
            if len(f.p) < 3: continue
            U = [(q[0], q[1]) for q in f.uv]; vs = [q[1] for q in U]; base = math.floor(min(vs) + .01)
            for k, w in ((v, wide),) + (((second, wide*.6),) if second is not None else ()):
                y = base + k; X = [a[0] + (b[0] - a[0])*(y - a[1])/(b[1] - a[1]) for a, b in zip(U[-1:] + U[:-1], U) if (a[1] - y)*(b[1] - y) < 0]
                if len(X) < 2: continue
                a, b = f.at(min(X), y), f.at(max(X), y); up = f.at(min(X), y + .1) - a; dashes(land, a, b, -up.normalized() if up.length else V((0, 1, 0)), w)
    return rule
def bend(land, slot, F):
    """Where the stream turns: short streaks that lie side by side."""
    for f, i, j, p in cells(F):
        for u, v0, v1 in ((.14, .26, .74), (.42, .12, .62), (.60, .36, .86), (.86, .34, .84)):
            a, b = f.at(i + u, j + v0), f.at(i + u, j + v1); K = [k/6 for k in range(7)]; Z = V((0, 0, .025)); P = [a.lerp(b, k) + (f.at(i + u + .03*math.sin(5*k + u*9), j) - f.at(i + u, j)) + Z for k in K]; w = land.r.uniform(.8, 1.2)
            strip(land, P, [.10*w*max(.08, math.sin(math.pi*k)) for k in K], FOAM); strip(land, [q - Z*.3 for q in P], [.26*w*max(.08, math.sin(math.pi*k)) for k in K], THIN)
def stream(mat):
    """Water; where it falls it gets streaks that run down."""
    def rule(land, slot, F):
        land.faces(F, mat)
        for f in F:
            if f.n.z > .8 or f.area < .15: continue
            n = f.n; t = V((-n.y, n.x, 0)).normalized(); w = n.cross(t); S = [p.dot(t) for p in f.p]; a, b = min(S), max(S); d = f.p[0].dot(n); m = max(1, round((b - a)/.2))
            for i in range(m):
                s = a + (b - a)*(i + land.r.uniform(.2, .8))/m; Q = [(p.dot(t), p.dot(w)) for p in f.p]; H = [q[1] + (e[1] - q[1])*(s - q[0])/(e[0] - q[0]) for q, e in zip(Q[-1:] + Q[:-1], Q) if (q[0] - s)*(e[0] - s) < 0]
                if len(H) < 2: continue
                lo, hi = min(H), max(H); K = [lo + (hi - lo)*k/6 for k in range(7)]; thin = i % 2; W = land.r.uniform(.05, .10) if not thin else land.r.uniform(.14, .24)
                strip(land, [t*(s + .02*math.sin(z*3 + i)) + w*z + n*(d + (.03 if not thin else .02)) for z in K], [W]*7, THIN if thin else FOAM, side=t, up=n)
    return rule
def foot(land, slot, F):
    """The white water under a fall."""
    for g, lo, hi in groups(F, .05):
        n = max(4, round((hi.x - lo.x)*(hi.y - lo.y)*7))
        for i in range(n):
            f = g[land.r.randrange(len(g))]; q = [land.r.random() for _ in f.p]; p = sum((a*b for a, b in zip(f.p, q)), V((0, 0, 0)))/sum(q); s = land.r.uniform(.10, .26); land.m.ball(p, s, (FOAM, THIN)[i % 3 == 2], scale=(1, 1, .45), n=2, rough=.3, seed=i, sway=lambda p: 1)
def spray(land, slot, F):
    """A fountain: thin jets in bows from the top of the water to a white ring, with drops."""
    m = land.m; T = [(lo, hi) for s, G in land.S.items() if re.fullmatch(r'c\d+_foun_03', key(s)) for _, lo, hi in groups(G, .05)]
    for g, lo, hi in groups(F, .05):
        c = (lo + hi)/2; R = max(hi.x - lo.x, hi.y - lo.y)/2; top = max([h.z for l, h in T if ((l + h)/2 - c).xy.length < .8] or [lo.z + 1.8]); z0 = lo.z + .06; n = max(12, round(R*13))
        for i in range(n):
            a = 2*math.pi*(i + land.r.uniform(-.15, .15))/n; o = V((math.cos(a), math.sin(a), 0)); H = (top - z0); q = R*land.r.uniform(.74, .92); up = land.r.uniform(.25, .5); p = lambda t: V((c.x, c.y, z0)) + o*(.10 + (q - .10)*t) + V((0, 0, H*(1 - t*t) + up*4*t*(1 - t)))
            m.tube([p(k/9) for k in range(10)], [.016 + .022*k/9 for k in range(10)], THIN, 5, sway=lambda p: 1); m.tube([p(k/7*.96 + .02) for k in range(8)], [.008 + .005*k/7 for k in range(8)], FOAM, 4)
            for k in (.55, .8, .97): e = p(k + land.r.uniform(-.04, .03)); m.ball(e + V((land.r.uniform(-.08, .08), land.r.uniform(-.08, .08), land.r.uniform(0, .1))), land.r.uniform(.025, .05), FOAM, n=1)
        k = max(16, round(R*14))
        for i in range(k): a = 2*math.pi*i/k; q = R*land.r.uniform(.84, .98); m.ball((c.x + q*math.cos(a), c.y + q*math.sin(a), z0 - .03), land.r.uniform(.09, .17), (FOAM, THIN)[i % 2], scale=(1, 1, .5), n=2 if i % 2 else 1, sway=lambda p: 1)
RULES = [
    (r'kawa_fuchi_1', shoreline(.45, .075, .12)), (r'c13_kawa04', shoreline(.84, .06, .72)), (r'kawa_nose_1', bend), (r'taki_sakai_\w+', drop), (r'taki_shibu_\w+', foot),
    (r'kawa01[ab]', stream('water__22837d')), (r'c\d+_foun_02', spray)]
