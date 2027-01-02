"""Rules for Chargestone Cave (d6*, its plain yuka_00*; zones 195-197): the hewn rock of land_caves.py in blue, one calm floor that the crystals light, pools of light drawn in pixels.
charge.py makes what stands in it (the big crystals, the floating stone)."""
from terrain import *
from land_relief import *
import room_parts as rp
STONE = ('20406e', '284a7c', '1b3660', '30568a'); BACK = '0e2040'; TOP = '1c2f56'; FLOOR = '7890ae'; GLOW = '3c9cf0'; GEM = 'crystal'
def wide(h): return np.array(linear(h))
def suns(land):
    """Where light comes from, as (x, y, z, how far, how strong): the big crystals beside or on this piece, and the pools in the floor."""
    if not hasattr(land, 'suns'):
        land.suns = []; S = json.load(open(ROOT + '/extracted/game/scenes.json', encoding='utf8'))['scenes']
        for z in ('195', '196', '197'):
            for m in (me for me in S.get(z, {}).get('models', []) if me['mesh'] == land.name):
                for c in S[z]['models']:
                    if c['mesh'] == 'i11_110': x, y, w = (a - b for a, b in zip(c['at'], m['at'])); land.suns.append((x, -w, y, 4.2, .85))
        for s, F in land.S.items():
            k = {'d6yuka_002': .30, 'd6yuka_003': .55}.get(key(s))
            if k: land.suns += [(f.middle.x, f.middle.y, f.middle.z, 2.3, k) for f in F]
    return land.suns
def shine(land, p):
    g = 0
    for x, y, z, far, k in suns(land):
        d = math.dist((x, y), p[:2])
        if d < far and abs(p[2] - z) < 2.5: g = max(g, k*(1 - d/far)**1.5)
    return g
def surface(land, F, tex, colour, glow=True, step=.5, shade=None):
    """Faces in one colour; the light of the crystals and the dark of the old corners are in the corners' colours."""
    bm = bmesh.new(); k = bm.verts.layers.float.new('k')
    for f in F:
        vs = [bm.verts.new(p) for p in f.p]; bm.faces.new(vs)
        for v, c in zip(vs, f.c): v[k] = min(1, max(c[:3])/255) if max(c[:3]) > 1 else 1 if min(max(q[:3]) for q in f.c) == max(max(q[:3]) for q in f.c) and max(c[:3]) > 0 else 0
    near = lambda e: any(math.dist(e.verts[0].co.lerp(e.verts[1].co, .5)[:2], s[:2]) < s[3] + e.calc_length()/2 for s in suns(land))
    for _ in range(7 if glow else 0):
        long = [e for e in bm.edges if e.calc_length() > (step*1.5 if near(e) else 1.5 if shade else 99)]
        if not long: break
        bmesh.ops.subdivide_edges(bm, edges=long, cuts=1, use_grid_fill=True); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    a, b = wide(colour), wide(GLOW); most = np.maximum(a, a*.35 + b*.65); mat = tinted(tex, srgb(most)); most = np.maximum(wide(mat.partition('__')[2])*plain(tex), 1e-4); cols = []
    for v in bm.verts: g = shine(land, v.co) if glow else 0; c = (a*(1 - .65*g) + b*.65*g)*v[k]*(shade(v.co) if shade else 1); cols.append(np.clip(c/most, 0, 1))
    at = len(land.m.bm.verts); land.m.add(bm, mat, smooth=False)
    for i, c in enumerate(cols): land.m.bent[at + i] = (None, (float(c[0]), float(c[1]), (float(c[2]) - .034)/.96))
def srgb(c): return '%02x%02x%02x' % tuple(int(round(255*max(0, min(1, x*12.92 if x <= .0031308 else 1.055*x**(1/2.4) - .055)))) for x in c)
def sunk(F): return [Face([V((p.x, p.y, p.z - (.13 if abs(p.z % 1 - .125) < .02 else 0))) for p in f.p], f.uv, f.c) for f in F]      # patches that lay a hand above the ground go into it
def reached(land):
    """The floor one can get to, or sees beside the way: {(x, y, height)} in the piece's own tiles. The rest lies outside the cave or shut in by rock."""
    if hasattr(land, 'reach'): return land.reach
    S = json.load(open(ROOT + '/extracted/game/scenes.json', encoding='utf8'))['scenes']; land.reach = set()
    for z in ('195', '196', '197'):
        q = S[z]; M = [m for m in q['models'] if m['mesh'].startswith('map')]; here = [m['at'] for m in M if m['mesh'] == land.name]
        if not here: continue
        T = set()
        for m in M:
            L = read(f"{ROOT}/extracted/meshes/{m['mesh']}.glb"); A = [f for F in L.values() for f in F]; n = 0; I = []
            for f in A: I.append(list(range(n, n + len(f.p)))); n += len(f.p)
            tree = C.BVHTree.FromPolygons([p for f in A for p in f.p], I)
            T |= {(x + round(m['at'][0]), y - round(m['at'][2]), round(h + m['at'][1])) for s, F in L.items() if re.fullmatch('d6yuka_00[123]', key(s)) for f in F for x, y, h in tiles(f) if not tree.ray_cast(V((x + .5, y + .5, h + .3)), V((0, 0, 1)))[0]}      # the old floor goes on under the rock: what is covered leads nowhere
        walk = {(x, y) for y, r in enumerate(q['blocked']) for x, c in enumerate(r) if c != '#' and q['height'][y][x] is not None}; way = [(d['x'] + i, d['z'] + j) for d in q['doors'] for i in range(-1, d['w'] + 1) for j in range(-1, d['h'] + 1)] + [(p['x'], p['z']) for p in q['people']]; way = [t for t in way if t in walk]; got = set(way)      # a room without a door or anybody in it is a scrap outside the cave
        while way:
            x, y = way.pop()
            for t in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if t in walk and t not in got: got.add(t); way.append(t)
        go = [(x, -y - 1, round(q['height'][y][x])) for x, y in got]; seen = set(go)
        while go:
            x, y, h = go.pop()
            for t in ((x + 1, y, h), (x - 1, y, h), (x, y + 1, h), (x, y - 1, h)):
                if t in T and t not in seen: seen.add(t); go.append(t)
        for a in here: land.reach |= {(x - round(a[0]), y + round(a[2]), h - round(a[1])) for x, y, h in seen}
    return land.reach
def tiles(f):
    X, Y = ([p[i] for p in f.p] for i in (0, 1)); return [(x, y, f.middle.z) for x in range(math.floor(min(X) + .01), math.ceil(max(X) - .01)) for y in range(math.floor(min(Y) + .01), math.ceil(max(Y) - .01)) if inside(f, x + .5, y + .5)] or [(math.floor(f.middle.x), math.floor(f.middle.y), f.middle.z)]
def floor(land, slot, F):
    far = [f for f in F if not any((x, y, round(h)) in reached(land) for x, y, h in tiles(f))]; C.gather(land, 'top', BLUE, sunk(far)); F = [f for f in F if f not in far]
    big = [f for f in F if f.area > .6]; small = []      # crumbs of floor in the corners of the terraces belong to the rock
    for f in F:
        if f.area < .6 and not any(abs(g.p[0].z - f.p[0].z) < .05 and inside(g, *((a + b)/2 + ((a + b)/2 - f.middle).normalized()*.12).xy) for g in big for a, b in zip(f.p, f.p[1:] + f.p[:1])): small.append(f)
    C.gather(land, 'floor', BLUE, sunk([f for f in F if f not in small]), ground); surface(land, small, 'plaster', BACK, False)
def ground(land, F, walls): surface(land, F, 'charge_floor', FLOOR, shade=lambda p: min(1, C.trod(land, walls, p)))
def flight(land, slot, F):
    """The steep stairs up the rock (3 m up over 3 m): fifteen cut steps between two low cheeks."""
    step, cheek = tinted('plaster', '6a88b4'), tinted('plaster', '3c5682')
    for g, lo, hi in groups(F, .05):
        P = [p for f in g for p in f.p]; a = min(P, key=lambda p: p.z).x; b = max(P, key=lambda p: p.z).x; d = 1 if b > a else -1; n = round((hi.z - lo.z)/.2); run = abs(b - a)/n
        for k in range(n): x = a + d*run*k; z = lo.z + .2*k; land.m.box((min(x, x + d*(run + .5)), lo.y + .16, z - .4), (max(x, x + d*(run + .5)), hi.y - .16, z + .14), step, .025)
        for y in (lo.y, hi.y - .2): land.m.prism([(a - d*.1, lo.z - .3), (a - d*.1, lo.z + .25), (b, hi.z + .22), (b + d*.5, hi.z + .22), (b + d*.5, hi.z - .8)][::d], y, y + .2, cheek, .03)
def top(land, slot, F): land.__dict__.setdefault('rocky', []).extend(F); C.gather(land, 'top', BLUE, sunk(F))

# ---- crystals and cut stones
def hull(bm, P):
    vs = [bm.verts.new(p) for p in P]; r = bmesh.ops.convex_hull(bm, input=vs); bmesh.ops.delete(bm, geom=list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)}), context='VERTS')
def shard(bm, T, r, h, n=6, tip=.35, turn=0):
    """A crystal: a six-sided stem with a point; T's z is the way it grows."""
    P = [T @ V((r*math.cos(a), r*math.sin(a), 0)) for a in (turn + 2*math.pi*i/n for i in range(n))] + [T @ V((r*1.06*math.cos(a), r*1.06*math.sin(a), h*(1 - tip))) for a in (turn + 2*math.pi*i/n for i in range(n))] + [T @ V((r*.18, 0, h))]; hull(bm, P)
def rocks(land):
    """The small crystals at the feet of the walls."""
    bm = bmesh.new(); r = land.r
    for p, t, up, n, size in land.gems:
        for k in range(3): T = Matrix((t, n, up)).transposed().to_4x4(); T = Matrix.Translation(p - up*.24 + t*(k - 1)*size*1.15 + n*.17) @ T @ Matrix.Rotation(-.10 + r.uniform(-.08, .08), 4, 'X') @ Matrix.Rotation((k - 1)*.30, 4, 'Y'); shard(bm, T, size*(.78 if k == 1 else .5), (.72 if k == 1 else .46)*(size/.21)**.6, turn=r.random())
    if bm.faces: land.m.add(bm, GEM, bevel=.012)
    else: bm.free()
def knolls(land, slot, F):
    """Small crystals that grow on the dark tops."""
    top(land, slot, F); bm = bmesh.new(); r = land.r
    for f, i, j, p in cells(F):
        for u, v, s in ((.38, .62, 1.0), (.75, .74, .5), (.22, .20, .6), (.68, .32, .62)):
            q = f.at(i + u, j + v) - V((0, 0, .14))
            for k in range(3): a = r.uniform(0, 6.28); shard(bm, Matrix.Translation(q + V((math.cos(a), math.sin(a), 0))*.10*s*k) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(.18*k*1.4, 4, 'Y'), .10*s, (.52 - .13*k)*s, turn=a)
    land.m.add(bm, GEM, bevel=.01)
def pool(spots, tones):
    """Light in the floor, drawn in pixels: three steps, a broken border."""
    def rule(land, slot, F):
        D = 32
        for f in F:
            below(land, 'floor', BLUE, [Face([V((p.x, p.y, p.z - .125)) for p in f.p], f.uv, f.c)], ground)
        for f, i, j, _ in cells(F):
            z = f.p[0].z - .125 + .010; Q = [f.at(i + u, j + v) for u in (0, 1) for v in (0, 1)]; x0, x1, y0, y1 = min(q.x for q in Q), max(q.x for q in Q), min(q.y for q in Q), max(q.y for q in Q); nx, ny = round((x1 - x0)*D), round((y1 - y0)*D); seed = land.r.uniform(0, 50); H = [bmesh.new() for _ in tones]
            C = [f.at(i + u, j + v) for u, v, _ in spots]
            for b in range(ny):
                run = None
                for a in range(nx + 1):
                    x, y = x0 + (a + .5)/D, y0 + (b + .5)/D; g = max((s*(1 - math.dist((x, y), c[:2])/(s*.62)) for c, (_, _, s) in zip(C, spots)), default=0) + .34*noise.noise(V((x*2.2, y*2.2, seed))) + .12*noise.noise(V((x*7, y*7, seed))) + .05*((a ^ b) & 1) if a < nx else -1
                    k = -1 if g < .10 else min(len(tones) - 1, int((g - .10)/.24))
                    if run and run[0] == k: continue
                    if run and run[0] >= 0: X0, X1, Y0, Y1 = x0 + run[1]/D, x0 + a/D, y0 + b/D, y0 + (b + 1)/D; B = H[run[0]]; B.faces.new([B.verts.new(q) for q in ((X0, Y0, z), (X1, Y0, z), (X1, Y1, z), (X0, Y1, z))])
                    run = (k, a)
            for B, t in zip(H, tones):
                at = len(land.m.bm.verts); n = len(B.verts); land.m.add(B, 'lamp__' + t); land.m.bent.update((at + q, (None, (1, 1, 1))) for q in range(n))
    return rule
def ledge(land, slot, F):
    """A step to jump down: pale stones on its edge, a dark face below."""
    up = [f for f in F if f.n.z > .62]; surface(land, [f for f in F if f not in up], 'plaster', '1e3c58', False); surface(land, up, 'tower_block', '6f88b0', False)
def span(land, slot, F):
    """The stone bridge: slabs between two kerbs."""
    for g, lo, hi in groups([f for f in F if f.n.z > .7], .02):
        n = max(1, round(hi.x - lo.x)); r = land.r; m = land.m; z = hi.z
        m.box((lo.x, lo.y + .05, z - .5), (hi.x, hi.y - .05, z - .07), tinted('plaster', '39485c'), .03)
        for i in range(n): a, b = lo.x + (hi.x - lo.x)*i/n, lo.x + (hi.x - lo.x)*(i + 1)/n; m.box((a + .02, lo.y + .30, z - .10), (b - .02, hi.y - .30, z), tinted('plaster', rp.tone('8b99a0', r.uniform(.90, 1.06))), .03)
        for y in (lo.y, hi.y - .28):
            for i in range(n//2 + 1): a, b = lo.x + i*2, min(hi.x, lo.x + i*2 + 2); b > a + .1 and m.box((a + .01, y, z - .5), (b - .01, y + .28, z + .10), tinted('plaster', rp.tone('66789a', r.uniform(.92, 1.06))), .035)
def pit(land, slot, F):
    """The way down: a hole three metres square with steps, blocks round the sides that are shut. F: the old slope, its upper end is where one comes in."""
    m, r = land.m, land.r; P = [p for f in F for p in f.p]; z = max(p.z for p in P); mid = lambda Q: V((min(q[i] for q in Q) + max(q[i] for q in Q))/2 for i in range(3)); a = mid([p for p in P if p.z > z - .1]); d = mid([p for p in P if p.z < z - 2.5]) - a; d = V((round(d.x/3), round(d.y/3), 0)); s = V((-d.y, d.x, 0)); M = Matrix((s, d, (0, 0, 1))).transposed().to_4x4(); M.translation = V((a.x, a.y, z))
    for x0, y0, x1, y1 in ((-1.5, 0, -1.0, 3), (1.0, 0, 1.5, 3), (-1.0, 2.5, 1.0, 3)): surface(land, [Face([M @ V(q) for q in ((x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0))], [(0, 0), (1, 0), (1, 1), (0, 1)], [(255,)*3]*4)], 'charge_floor', FLOOR)
    for i in range(9): m.box((-1.0, i*.28, -.28*i - .5), (1.0, i*.28 + .33, -.28*(i + .5) + .03), tinted('plaster', rp.tone('4c6a94', max(.10, 1 - i*.12))), .02, M=M)
    for x in (-1, 1):
        for k in range(4): m.box((x*1.0, 0, -.6*(k + 1)), (x*1.25, 2.5, -.6*k - .01), 'flat__' + ('18294a', '101c36', '0a1224', '060a16')[k], 0, M=M)
    m.box((-1.1, 2.48, -3), (1.1, 2.7, -.01), 'flat__070b18', 0, M=M); B = [bmesh.new() for _ in STONE]
    for x, y, w, t in [(e*1.14, .32 + i*.60, .62, 90) for e in (-1, 1) for i in range(4)] + [(-.95 + i*.63, 2.66, .66, 0) for i in range(4)]:
        T = M @ Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(t) + r.uniform(-.12, .12), 4, 'Z'); h = r.uniform(.20, .36) + (.12 if t == 0 else 0); hull(r.choice(B), [T @ V((a*w*.5*k, b*.24*k, q)) for k, q in ((1, -.05), (.94, h*.6), (.62, h)) for a, b in ((-1, -1), (1, -1), (1.04, .9), (-.96, 1))])
    for b, c in zip(B, STONE): m.add(b, tinted('plaster', rp.tone(c, 1.15)), bevel=.022) if b.faces else b.free()
def daylight(land, slot, F): land.faces([f for f in F if f.n.z < .6], 'flat__c4d4e0'); surface(land, [f for f in F if f.n.z >= .6], 'charge_floor', '9db4cc')
import land_caves as C
below = C.gather
def lit(land, p):
    """How bright the rock is: the old corners' shade (dark in the deep), lighter near a big crystal."""
    if not hasattr(land, 'rocky'): return 0      # nothing but a scrap of floor far outside
    if not hasattr(land, 'old'): F = land.rocky; land.old = (C.BVHTree.FromPolygons([q for f in F for q in f.p], [list(range(sum(len(g.p) for g in F[:i]), sum(len(g.p) for g in F[:i]) + len(f.p))) for i, f in enumerate(F)]),)
    i = land.old[0].find_nearest(p)[2]; f = land.rocky[i]; W = [1/((q - p).length + .05)**2 for q in f.p]; return sum(w*max(c[:3]) for w, c in zip(W, f.c))/sum(W)/255*(1 + .35*shine(land, p))
BLUE = dict(C.look_('3a5c94', '1c2f56', FLOOR, '060a16'), lit=lit)
def hewn(gems=False):
    """The same big hewn rock as in the other caves; small crystals grow out of its foot."""
    def rule(land, slot, F):
        C.gather(land, 'rock', BLUE, F); land.__dict__.setdefault('rocky', []).extend(F); r = land.r; G = land.__dict__.setdefault('gems', [])
        if rocks not in land.late: land.late.append(rocks)
        for a, b, n, z in C.risers(F) if gems else ():
            t = (b - a).normalized(); L = (b - a).length; x = r.uniform(.5, 1.4)
            while x < L - .4: G.append((a + t*x + n*-.08 + V((0, 0, .18)), t, V((0, 0, 1)), n, r.choice((.24, .19, .15)))); x += r.choice((1.1, 2.3, 3.4))*r.uniform(.8, 1.2)
    return rule
RULES = [(r'd6gake_001|d6gake_02_2', hewn(True)), (r'd6gake_00[234578]|d6gake_03(_2)?|d6gake_06', hewn()), (r'd6yuka_001', floor), (r'yuka_001', top), (r'yuka_002', knolls),
    (r'd6yuka_002', pool(((.34, .62, .85), (.62, .74, .6), (.42, .34, .6), (.80, .36, .45)), ('3568ac', '3a74c0'))), (r'd6yuka_003', pool(((.28, .72, .72), (.72, .72, .42), (.28, .26, .45), (.64, .20, .5)), ('2f7cb4', '2a92d4', '48b8f4'))),
    (r'd6dansa_001', ledge), (r'd6_hashi[12]', span), (r'd6kaidan_001', C.steps(tinted('plaster', '4c6a94'), tinted('plaster', '7c98bc'))), (r'd6_dan3', flight),
    (r'd6ana_003', C.mouth(BLUE)), (r'd6ana_004', daylight), (r'd6_udan1', drop), (r'd6_udan2', pit)]
