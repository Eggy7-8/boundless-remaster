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
def ways(S):
    """Pieces (a, b, across) put together to lines, each soft in its corners; across is to the left of the way."""
    S = [(a, b) if (V((0, 0, 1)).cross(b - a)).dot(c) > 0 else (b, a) for a, b, c in S if (b - a).length > .02]; R = []
    while S:
        L = list(S.pop(0)); more = True
        while more:
            more = False
            for e in S:
                if (e[0] - L[-1]).length < .45: L += [e[1]] if (e[0] - L[-1]).length < .05 else list(e); S.remove(e); more = True; break
                if (e[1] - L[0]).length < .45: L[:0] = [e[0]] if (e[1] - L[0]).length < .05 else list(e); S.remove(e); more = True; break
        ring_ = len(L) > 3 and (L[0] - L[-1]).length < .45
        if ring_: L = L[:-1]
        P = []
        for a, b in zip(L, L[1:] + (L[:1] if ring_ else [])): n = max(1, round((b - a).length/.12)); P += [a.lerp(b, k/n) for k in range(n)]
        if not ring_: P.append(L[-1])
        for _ in range(24): P = [p if not ring_ and i in (0, len(P) - 1) else P[i-1]*.25 + p*.5 + P[(i+1) % len(P)]*.25 for i, p in enumerate(P)]
        R.append(P + P[:1] if ring_ else P)
    return R
def ribbon(land, P, wide=.07, long=2.2, gap=.35, wave=.035, up=.025, off=0):
    """White lines along the soft line P, thin at their ends, with a paler broad one beside; off: how far to the left."""
    A = [0]; r = land.r; Z = V((0, 0, 1))
    for a, b in zip(P, P[1:]): A.append(A[-1] + (b - a).length)
    L = A[-1]; t = -r.random()*long
    if L < .8: return      # crumbs at a corner
    def at(x):
        i = max(0, min(len(P) - 2, next((i for i in range(len(A) - 1) if A[i+1] >= x), len(P) - 2))); f = (x - A[i])/max(1e-6, A[i+1] - A[i]); d = (P[i+1] - P[i]).normalized(); e = (P[min(i+2, len(P)-1)] - P[min(i+1, len(P)-2)]).normalized(); n = Z.cross(d.lerp(e, f)); return P[i].lerp(P[i+1], f), n.normalized() if n.length > 1e-6 else V((1, 0, 0))
    a0 = P[0].x + P[0].y
    while t < L:
        e = t + long*r.uniform(.6, 1.35); p, q = max(0, t), min(L, e)
        if q - p > .3:
            n = max(6, round((q - p)/.12)); K = [p + (q - p)*i/n for i in range(n + 1)]; fat = lambda x: math.sin(math.pi*min(.5, (x - p)/.9, (q - x)/.9))*(1 + .18*math.sin(x*2.1)) + .04; C = [(at(x), off + wave*math.sin(x*1.3 + a0) + wave*.4*math.sin(x*2.9 + 1.3), fat(x)) for x in K]
            strip(land, [b + m*o + Z*up for (b, m), o, w in C], [wide*w for _, o, w in C], FOAM); strip(land, [b + m*(o + wide*.9) + Z*up*.6 for (b, m), o, w in C], [wide*2.2*w for _, o, w in C], THIN)
        t = e + gap*r.uniform(.5, 1.6)
def level(F, v):
    """Where a height v of the old picture lies on the faces: (from, to, towards the bank)."""
    for f in F:
        U = f.uv; y = math.floor(min(q[1] for q in U) + .01) + v; X = [a[0] + (b[0] - a[0])*(y - a[1])/(b[1] - a[1]) for a, b in zip(U[-1:] + U[:-1], U) if (a[1] - y)*(b[1] - y) < 0]
        if len(X) > 1 and max(X) - min(X) > .02: a, b = f.at(min(X), y), f.at(max(X), y); yield a, b, f.at(min(X), y + .1) - a
def shoreline(v=.5, wide=.07, second=None):
    """v: how high in the old picture the line lies (1 = its upper side, at the bank)."""
    def rule(land, slot, F):
        for k, w in ((v, wide),) + (((second, wide*.55),) if second is not None else ()):
            for P in ways(list(level(F, k))): ribbon(land, P, w)
    return rule
def shore(land, slot, F):
    """The sea's edge: water with a soft white line along the shore, a thinner one before it."""
    def near(p, a, b): d = (b - a).xy; t = max(0, min(1, (p - a).xy.dot(d)/max(d.length_squared, 1e-9))); return ((p - a).xy - d*t).length
    land.faces(F, wet(land)); E = [e for e in edges(F) if e[2].xy.length > .05]; flat = [e for e in E if abs(e[2].z) < .3]
    S = [(a, b, V((-o.x, -o.y, 0))) for a, b, o in E if abs(o.z) < .3 or not any(near((a + b)/2, *e[:2]) < .6 for e in flat)]      # where a slope runs into the flat edge only that one gets lines
    for P in ways(S): ribbon(land, P, .11, 3.2, .22, .05, .03, -.10); ribbon(land, P, .045, 1.8, .9, .06, .03, -.34)
def hull(land, slot, F):
    """Water round the moored ship; it also hides the pier's planks that lie under it."""
    land.faces(F, wet(land)); shoreline(.62, .11, .36)(land, slot, F)
def bend(land, slot, F):
    """Open water of a stream: few thin streaks that lie along it; the nearest bank shows its way."""
    B = [(a, b) for s, G in land.S.items() if key(s) == 'kawa_fuchi_1' for a, b, _ in level(G, .5) if (b - a).length > .8]
    for g, lo, hi in groups(F, .3):
        c = (lo + hi)/2; X = Y = 0
        for a, b in B:      # the way of all banks around, near ones count more; doubled angles, since a bank has no sense
            w = (b - a).length/(1 + ((a + b)/2 - c).length_squared); t = 2*math.atan2(b.y - a.y, b.x - a.x); X += w*math.cos(t); Y += w*math.sin(t)
        d = V((math.cos(math.atan2(Y, X)/2), math.sin(math.atan2(Y, X)/2), 0)); n = V((-d.y, d.x, 0)); C = [p for _, _, _, p in cells(g)]
        for p in C[::2]:
            q = p + d*land.r.uniform(-.3, .3) + n*land.r.uniform(-.25, .25); l = land.r.uniform(1.0, 1.9); K = [i/14 for i in range(15)]; k = land.r.uniform(-.10, .10); P = [q + d*l*(t - .5) + n*k*math.sin(2*math.pi*t) + V((0, 0, .025)) for t in K]; w = [max(.04, math.sin(math.pi*t)) for t in K]; strip(land, P, [.032*x for x in w], FOAM); strip(land, [p_ - V((0, 0, .008)) for p_ in P], [.10*x for x in w], THIN)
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
    (r'sea_gake02|shore01', shore),
    (r'kawa_fuchi_1', shoreline(.45, .075, .12)), (r'c13_kawa04', shoreline(.84, .06, .72)), (r'azito_wa', hull), (r'kawa_nose_1', bend), (r'taki_sakai_\w+', drop), (r'taki_shibu_\w+', foot),
    (r'kawa01[ab]', stream('water__22837d')), (r'c\d+_foun_02', spray)]
