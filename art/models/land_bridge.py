"""Rules for Village Bridge (map188-193): the stone bridge with its wooden rails and the two tall masts from which they hang, the cobbled banks below it, the courts beside it; the room under the bridge (map1041)."""
from terrain import *
from land_relief import *
from land_build import solids
from land_undella import halve
from land_rooms import once
from room_parts import sweep, coping, slab, pave, rect, clip
BED, DARKBED = tinted('plaster', '7c745c'), tinted('plaster', '3a3228')
BEAM, BEAM2, SLIM = (tinted('planks', c) for c in ('43301f', '5c432a', '33261a'))
def flights(mat, nose_, rise=.17):
    """Steps cut out of a sloping face whatever its outline; each tread lies at the slope's height in its own middle, so that feet neither sink nor float."""
    def rule(land, slot, F):
        land.faces(F, mat, up=-rise*.55); bm = bmesh.new()
        for f in F:
            lo, hi = min(p.z for p in f.p), max(p.z for p in f.p); flat = V((f.n.x, f.n.y, 0))
            if flat.length < .05 or hi - lo < .05: land.faces([f], mat); continue
            n = max(1, round((hi - lo)/rise)); h = (hi - lo)/n; out = flat.normalized()
            for i in range(n):
                P = halve(halve([(p.z, 0, p) for p in f.p], 1, 0, lo + i*h), -1, 0, -(lo + (i + 1)*h))
                if len(P) < 3: continue
                z = lo + (i + .5)*h; nose = out*.03; g = [V((p.x, p.y, z)) for _, _, p in P]; low = [k for k, q in enumerate(P) if abs(q[0] - lo - i*h) < 1e-4]
                if len(low) > 1: a, b = P[low[0]][2], P[low[-1]][2]; lip_ = [V((p.x, p.y, 0)) + nose for p in (a, b)]; e = (b - a).normalized(); T = Matrix.Translation(a) @ Matrix.Rotation(math.atan2(e.y, e.x), 4, 'Z'); L = (b - a).length; s = 1 if (T.to_3x3() @ V((0, 1, 0))).dot(out) > 0 else -1; land.m.box((0, min(0, s*.022), z - a.z - .05), (L, max(0, s*.022), z - a.z), nose_, .012, M=T); land.m.quad([V((a.x, a.y, z - h)), V((b.x, b.y, z - h)), V((b.x, b.y, z - .04)), V((a.x, a.y, z - .04))][::s], mat, shade=.25)
                bm.faces.new([bm.verts.new(p) for p in g])
        if bm.faces:
            bm.normal_update(); bmesh.ops.reverse_faces(bm, faces=[g for g in bm.faces if g.normal.z < 0]); base = len(land.m.bm.verts); k = len(bm.verts); land.m.add(bm, mat, smooth=False); land.m.bent.update((base + i, (None, (1, 1, 1))) for i in range(k))
        else: bm.free()
    return rule
def skirt(land, F, mat, deep=.12):
    """Closes the slits beside a surface: its outer borders go on into the wall or ground behind it."""
    near = lambda p: tuple(round(c, 2) for c in p); E = {}
    for f in F:
        for a, b in zip(f.p, f.p[1:] + f.p[:1]): E.setdefault(frozenset((near(a), near(b))), []).append((a, b, f.n))
    for L in E.values():
        if len(L) == 1 and (L[0][1] - L[0][0]).length > .02:
            a, b, n = L[0]; q = [a - n*.004, b - n*.004, b - n*deep, a - n*deep]
            for P in (q, q[::-1]): land.m.quad(P, mat, shade=.2)
def closed(rule, mat):
    def r(land, slot, F): rule(land, slot, F); skirt(land, F, mat)
    return r
def merged(L):
    """Pieces (a, b) of one straight line put together: a panel is cut into triangles, each of which sees only its part."""
    done = False
    while not done:
        done = True; R = []
        for a, b in L:
            d = (b - a).normalized()
            for r in R:
                e = (r[1] - r[0]).normalized(); n = (r[1] - r[0]).length; off = a - r[0]
                if abs(d.dot(e)) < .985 or (off - e*off.dot(e)).length > .10: continue
                s0, s1 = sorted((off.dot(e), (b - r[0]).dot(e)))
                if s0 > n + .08 or s1 < -.08: continue
                p = r[0]; r[0], r[1] = p + e*min(0, s0), p + e*max(n, s1); done = False; break
            else: R.append([a, b])
        L = R
    return L
def rail_panels(land, slot, F):
    """The rails' drawn panels: a post and the lower bar of every picture, as real beams, exactly where the old panel has them."""
    posts, bars = [], []
    for f in F:
        if abs(f.n.z) > .9: continue
        us, vs = [u for u, _ in f.uv], [v for _, v in f.uv]
        for i in range(math.floor(min(us)), math.ceil(max(us))):
            for j in range(math.floor(min(vs)), math.ceil(max(vs))):
                for out, at in ((posts, lambda t: (i + .28, j + .28 + t*.018)), (bars, lambda t: (i + t*.025, j + .26))):
                    T = [t for t in range(41) if f.holds(*at(t))]
                    if len(T) > 2: out.append([f.at(*at(T[0])), f.at(*at(T[-1]))])
    posts, bars = merged(posts), merged(bars)
    for q in posts if land.name in ('map189', 'map192') else ():      # the stays beside the mast (its middle at x -1): on to the rail, the mast or the deck they point at
        for k in (0, 1):
            p = q[k]; d = (p - q[1-k]).normalized(); hit = []
            for a, b in bars:
                e = b - a; det = d.x*-e.z + e.x*d.z
                if abs(det) < 1e-4: continue
                r = a - p; t, u = (r.x*-e.z + e.x*r.z)/det, (d.x*r.z - d.z*r.x)/det
                if -.02 < u < 1.02 and t > -.15: hit.append(t)
            for x in (-1.5, -.5):
                if d.x and (x - p.x)/d.x > -.15: hit.append((x - p.x)/d.x)
            if d.z < -.05: hit.append((6.06 - p.z)/d.z)
            t = min(hit, default=9)
            if .05 < t < 2.2: q[k] = p + d*t
    for L, c, t, h in ((posts, BEAM2, .10, .07), (bars, BEAM, .10, .16)):
        for a, b in L:
            if (b - a).length > .12: d = (b - a).normalized()*.03; beam(land.m, a - d, b + d, t, c, h)
def timber(land, slot, F):
    """The handrails, masts and stays: the old bodies with cut edges, in dark wood; their iron caps stay pale."""
    def pick(c, x, y, f): r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4)); return tinted('metal_painted', 'c4ccd2') if min(r, g, b) > 130 else BEAM2 if r > 70 else BEAM
    solids(tex='planks', pick=pick, bevel=.03)(land, slot, F)
def bank(land, slot, F):
    """Where the cobbles end at the water: ochre earth below a row of stones set on the edge."""
    land.faces(F, tinted('cliff_rock', 'a87c2e'))
    for a, b, out in edges(F):
        L = (b - a).length; n = max(1, round(L/.36)); d = (b - a).normalized()
        for i in range(n):
            p = a.lerp(b, (i + land.r.uniform(.35, .65))/n) + V((out.x, out.y, 0))*.08; r = land.r.uniform(.20, .26); land.m.ball((p.x, p.y, p.z - .04), r, 'plaster__' + land.r.choice(('a8aab4', '9a9ca8', 'b6b8c0')), scale=(1, 1, .5), n=1, rough=.2, seed=land.r.randrange(99), smooth=False)
def loose(land, slot, F):
    """Single cobbles that run out into the grass."""
    for f, i, j, p in cells(F):
        for u, v in ((.12, .78), (.45, .85), (.82, .8), (.25, .45), (.6, .28)):
            if land.r.random() < .9: q = f.at(i + u + land.r.uniform(-.06, .06), j + v); land.m.ball((q.x, q.y, q.z - .11), land.r.uniform(.10, .17), 'plaster__' + land.r.choice(('a8aab4', '9a9ca8', 'b6b8c0')), scale=(1, 1, .6), n=1, rough=.2, seed=land.r.randrange(99), smooth=False)
def drum(land, slot, F):
    for g, lo, hi in groups(F, .1):
        c = V(((lo.x + hi.x)/2, (lo.y + hi.y)/2, 0)); z = 0; B = 'metal_painted__2c4c8c'; m = land.m
        m.lathe([(.44, .06), (.46, .09), (.46, .44), (.48, .47), (.48, .51), (.46, .54), (.46, .90), (.48, .93), (.48, .97), (.46, 1.0), (.46, 1.30), (.49, 1.33), (.49, 1.38), (.42, 1.38), (.42, 1.22), (0, 1.22)], c, B, 16, smooth=False); m.lathe([(.415, 1.20), (.415, 1.245), (0, 1.245)], c, 'flat__2a2624', 16)
        for x, y, r, k in ((-.14, .1, .15, '8a6a30'), (.14, .12, .13, '6a3034'), (.02, -.14, .16, '5c6460'), (.2, -.12, .09, '8c7c7c')): m.ball((c.x + x, c.y + y, 1.26), r, 'rock_grey__' + k, scale=(1, 1, .6), n=1, smooth=False)
        for a, h in ((200, .74), (262, .30), (300, 1.12)): x, y = math.cos(math.radians(a)), math.sin(math.radians(a)); T = Matrix.Translation(c + V((x*.462, y*.462, h))) @ Matrix.Rotation(math.radians(a + 90), 4, 'Z'); m.box((-.09, -.006, -.07), (.09, .006, .07), 'flat__8a5424', 0, M=T)
WIRE = fence('metal_painted__c4d2d4', 'metal_painted__e8f2f2', every=2.0, post=.11, rails=((.98, .07), (.14, .07), (.03, .05)), fill='lattice', gap=.34, bar=.02, round_=True)
def court(land, slot, F):
    """The wire fence, and the court's white lines, which lie."""
    land.faces([f for f in F if f.n.z > .8], 'flat__ccd6d4', up=-.105); WIRE(land, slot, [f for f in F if abs(f.n.z) < .5])
def net(land, slot, F):
    f_ = fence('metal_painted__d8ecd0', 'flat__f0f8ec', every=7.0, post=.10, rails=((.97, .08), (.06, .03)), fill='lattice', gap=.26, bar=.016, round_=True); f_(land, slot, F)
def ruin(land):
    """The room under the bridge (map1041): walls of the bridge's own stones, a chipped tile floor from which the earth shows, an arch towards the bank."""
    m = land.m; r = random.Random(41); ROCKS = 'bridge_slate__c4bcb0'; EARTH = tinted('dirt_path', '6a5f50'); CAP = 'flat__1c1a18'; ARCH = [tinted('plaster', c) for c in ('6c6450', '7a7058', '5e5646')]
    W1 = [(-13.25, 2), (-13.25, 10.5), (-12.25, 10.5), (-12.25, 11.5), (-11.25, 11.5), (-11.25, 12.5), (-10.25, 12.5), (-10.25, 13.5), (-.5, 13.5), (-.5, 12.5), (.5, 12.5), (.5, 7.8)]; W2 = [(.5, 5.2), (.5, 2)]
    for W in (W1, W2): sweep(m, W, [(0, -.3), (.35, -.3), (.35, 6), (0, 6)], ROCKS); coping(m, W, 6, CAP, -.06, .5, .2); sweep(m, W, [(-.07, -.05), (.02, -.05), (.02, .30), (-.07, .24)], tinted('plaster', '4c4538'))
    top = [(6.5 + 1.3*math.cos(a), 1.22 + 1.28*math.sin(a)) for a in (math.pi*i/12 for i in range(13))]; m.prism([(5.2, 6), (5.2, 1.22)] + top[::-1][1:-1] + [(7.8, 1.22), (7.8, 6)], .5, .85, ROCKS, 0, axis='x')      # over the arch
    for y0, y1 in ((5.2, 5.24), (7.76, 7.8)): m.box((.5, y0, -.05), (.85, y1, 1.3), ROCKS, 0)
    for i in range(9): a, b = math.pi*i/9 + .03, math.pi*(i + 1)/9 - .03; P = [(6.5 + q*math.cos(t), 1.22 + q*math.sin(t)) for q, t in ((1.24, a), (1.58, a), (1.58, b), (1.24, b))]; m.prism(P, .26, .6, ARCH[i % 3], .025, axis='x')
    for y0, y1 in ((4.92, 5.26), (7.74, 8.08)):
        for k in range(3): m.box((.26, y0, k*.41), (.6, y1, k*.41 + .39), ARCH[(k + (y0 > 6)) % 3], .025)
    m.box((.84, 4.9, -.3), (1.9, 8.1, -.02), EARTH, 0); m.box((1.9, 4.8, -.3), (2, 8.2, 3), 'flat__14120f', 0)
    mud = [(-12.6, 9.0, 1.1), (-12.5, 7.2, 1.5), (-12.2, 5.2, 1.7), (-12.0, 3.2, 1.9), (-9.6, 2.6, 1.5), (-11.6, 11.0, .9), (-10.4, 12.2, 1.0), (-8.4, 2.3, .9)]; gone_ = lambda x, y: any(math.hypot(x - a, (y - b)*1.1) < q*.72 for a, b, q in mud)
    F = [rect(-13.25, 2, .5, 10.5), rect(-12.25, 10.5, .5, 11.5), rect(-11.25, 11.5, .5, 12.5), rect(-10.25, 12.5, -.5, 13.5), rect(.5, 5.24, .86, 7.76)]; tones = [tinted('plaster', c) for c in ('8e8876', '847e6c', '989280')]; cell = [(rect(i + .75, j + .5, i + 1.75, j + 1.5), r.choice(tones)) for i in range(-14, 1) for j in range(1, 13)]
    for P in F: slab(m, P, -.3, -.03, EARTH, 0)
    pave(m, F, 0, lambda *a: [(C, c) for C, c in cell if not gone_(sum(p[0] for p in C)/len(C), sum(p[1] for p in C)/len(C))], .03, .03, .2)
    for a, b, q in mud:      # the earth runs over the next tiles
        P = [(a + q*w*math.cos(t), b + q*w*.9*math.sin(t)) for t, w in ((2*math.pi*i/14, r.uniform(.82, 1.12)) for i in range(14))]; P = clip(P, rect(-13.25, 2, .5, 13.5)); x1 = -11.3 if b > 11.6 else -12.3 if b > 10.5 else -13.25; P = clip(P, rect(x1 if b < 11.6 else -10.25, 2, .5, 13.5)); slab(m, P, -.02, .012, EARTH, .006)
    for a, b, n in ((-12.1, 8.2, 9), (-12.4, 6.7, 2), (-7.9, 3.8, 10)):
        for i in range(n): q = r.uniform(.06, .17); m.ball((a + r.gauss(0, .24), b + r.gauss(0, .24), q*.4), q, tinted('plaster', r.choice(('8c8680', '7a746c', 'a09a92'))), scale=(1, 1, .7), n=1, rough=.25, seed=i, smooth=False)
    for i in range(16): x, y = r.uniform(-12.8, .2), r.uniform(2.4, 10); d = r.uniform(0, 3.1); w = r.uniform(.15, .4); m.quad([(x - w*math.cos(d) - .012*math.sin(d), y - w*math.sin(d) + .012*math.cos(d), .004), (x - w*math.cos(d) + .012*math.sin(d), y - w*math.sin(d) - .012*math.cos(d), .004), (x + w*math.cos(d), y + w*math.sin(d), .004)], 'flat__5c564a')
    sweep(m, [(-13.6, 2), (.85, 2)][::-1], [(0, -.6), (.3, -.6), (.3, .012), (0, .012)], CAP)
RULES = [
    (r'in86_\w+', once(ruin)),
    (r'h04_yuka4', closed(lambda l, s, F: l.faces(F, 'bridge_pave', True), BED)), (r'h04_kabe4', closed(ground('bridge_slate'), DARKBED)), (r'h04_fuch2', closed(reliefs(depth=.03, merge=7, thick=.04), BED)), (r'h04_fuch3', closed(reliefs(depth=.07, merge=7, thick=.05), DARKBED)), (r'h04_stair', flights(tinted('plaster', '9c9274'), tinted('plaster', 'd2c9a6'))),
    (r'lab02_tesu', rail_panels), (r'lab02_tesu2', timber), (r'grass_ishi', ground('bridge_cobble')), (r'gake_ishi', bank), (r'gake_ishi2', loose), (r'h04_drum', drum), (r'h04_drum3', drop),
    (r'out16_fence01', court), (r'out16_goal01', solids(bevel=.015)), (r'out16_ami01', net), (r'out16_ami02', solids(bevel=.015))]
