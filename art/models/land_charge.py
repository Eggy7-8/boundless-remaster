"""Rules for Chargestone Cave (d6*, its plain yuka_00*; zones 195-197): cut dark blue boulders in courses, one calm floor that the crystals light, pools of light drawn in pixels.
charge.py makes what stands in it (the big crystals, the floating stone)."""
from terrain import *
from land_relief import *
import room_parts as rp
STONE = ('20406e', '284a7c', '1b3660', '30568a'); BACK = '0e2040'; TOP = '263f6e'; FLOOR = '5c7594'; GLOW = '3c9cf0'; GEM = 'crystal'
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
def surface(land, F, tex, colour, glow=True, step=.5, grain=0):
    """Faces in one colour; the light of the crystals and the dark of the old corners are in the corners' colours."""
    bm = bmesh.new(); k = bm.verts.layers.float.new('k')
    for f in F:
        vs = [bm.verts.new(p) for p in f.p]; bm.faces.new(vs)
        for v, c in zip(vs, f.c): v[k] = min(1, max(c[:3])/255) if max(c[:3]) > 1 else 1 if min(max(q[:3]) for q in f.c) == max(max(q[:3]) for q in f.c) and max(c[:3]) > 0 else 0
    near = lambda e: any(math.dist(e.verts[0].co.lerp(e.verts[1].co, .5)[:2], s[:2]) < s[3] + e.calc_length()/2 for s in suns(land))
    for _ in range(7 if glow else 0):
        long = [e for e in bm.edges if e.calc_length() > step*1.5 and near(e)]
        if not long: break
        bmesh.ops.subdivide_edges(bm, edges=long, cuts=1, use_grid_fill=True); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    a, b = wide(colour), wide(GLOW); most = np.maximum(a, a*.35 + b*.65); mat = tinted(tex, srgb(most)); most = np.maximum(wide(mat.partition('__')[2])*plain(tex), 1e-4); cols = []
    for v in bm.verts: g = shine(land, v.co) if glow else 0; c = (a*(1 - .65*g) + b*.65*g)*v[k]; cols.append(np.clip(c/most, 0, 1))
    at = len(land.m.bm.verts); land.m.add(bm, mat, smooth=False)
    for i, c in enumerate(cols): land.m.bent[at + i] = (None, (float(c[0]), float(c[1]), (float(c[2]) - .034)/.96))
def srgb(c): return '%02x%02x%02x' % tuple(int(round(255*max(0, min(1, x*12.92 if x <= .0031308 else 1.055*x**(1/2.4) - .055)))) for x in c)
def sunk(F): return [Face([V((p.x, p.y, p.z - (.13 if abs(p.z % 1 - .125) < .02 else 0))) for p in f.p], f.uv, f.c) for f in F]      # patches that lay a hand above the ground go into it
def floor(land, slot, F):
    big = [f for f in F if f.area > .6]; small = []      # crumbs of floor in the corners of the terraces belong to the rock
    for f in F:
        if f.area < .6 and not any(abs(g.p[0].z - f.p[0].z) < .05 and inside(g, *((a + b)/2 + ((a + b)/2 - f.middle).normalized()*.12).xy) for g in big for a, b in zip(f.p, f.p[1:] + f.p[:1])): small.append(f)
    surface(land, sunk([f for f in F if f not in small]), 'charge_floor', FLOOR); surface(land, small, 'plaster', BACK, False)
def flight(land, slot, F):
    """The steep stairs up the rock (3 m up over 3 m): fifteen cut steps between two low cheeks."""
    step, cheek = tinted('plaster', '6a88b4'), tinted('plaster', '3c5682')
    for g, lo, hi in groups(F, .05):
        P = [p for f in g for p in f.p]; a = min(P, key=lambda p: p.z).x; b = max(P, key=lambda p: p.z).x; d = 1 if b > a else -1; n = round((hi.z - lo.z)/.2); run = abs(b - a)/n
        for k in range(n): x = a + d*run*k; z = lo.z + .2*k; land.m.box((min(x, x + d*(run + .5)), lo.y + .16, z - .4), (max(x, x + d*(run + .5)), hi.y - .16, z + .14), step, .025)
        for y in (lo.y, hi.y - .2): land.m.prism([(a - d*.1, lo.z - .3), (a - d*.1, lo.z + .25), (b, hi.z + .22), (b + d*.5, hi.z + .22), (b + d*.5, hi.z - .8)][::d], y, y + .2, cheek, .03)
def top(land, slot, F): surface(land, sunk(F), 'charge_floor', TOP)

# ---- rock: every course of the wall is a row of cut blocks before a dark back
def hull(bm, P):
    vs = [bm.verts.new(p) for p in P]; r = bmesh.ops.convex_hull(bm, input=vs); bmesh.ops.delete(bm, geom=list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)}), context='VERTS')
def block(bm, T, w, h, d, r):
    """A cut stone on a slope: a broad back, a smaller front that leans; T: x along, y up the slope, z out."""
    k = [(-.5, -.5), (.5, -.5), (.54, .12), (.24, .5), (-.28, .52), (-.53, .08)]; lean = r.uniform(-.10, .10); back, front = [], []
    for x, y in k: x, y = x + r.uniform(-.05, .05), y + r.uniform(-.04, .04); back.append(T @ V((x*w, y*h, -.10))); front.append(T @ V(((x*.60 + lean)*w, (y*.58 + .07)*h, d*(1 + .25*(x*lean*8)))))
    hull(bm, back + front)
def shard(bm, T, r, h, n=6, tip=.35, turn=0):
    """A crystal: a six-sided stem with a point; T's z is the way it grows."""
    P = [T @ V((r*math.cos(a), r*math.sin(a), 0)) for a in (turn + 2*math.pi*i/n for i in range(n))] + [T @ V((r*1.06*math.cos(a), r*1.06*math.sin(a), h*(1 - tip))) for a in (turn + 2*math.pi*i/n for i in range(n))] + [T @ V((r*.18, 0, h))]; hull(bm, P)
def frame(f):
    n = f.n; t = V((-n.y, n.x, 0)).normalized(); return t, n.cross(t), n
def rock(gems=False, hang=False):
    def rule(land, slot, F):
        H = land.__dict__.setdefault('blocks', {}); r = land.r; surface(land, F, 'plaster', BACK, glow=False); side = [f for f in F if f.n.z < .78 and f.area > .05]; seen = land.__dict__.setdefault('seen', []); G = land.__dict__.setdefault('gems', [])
        if rocks not in land.late: land.late.append(rocks)
        for f in side:
            t, up, n = frame(f); s = [p.dot(t) for p in f.p]; v = [p.dot(up) for p in f.p]; o = f.p[0] - t*s[0] - up*v[0]; rows_ = max(1, round((max(v) - min(v))/1.15)); h = (max(v) - min(v))/rows_; dark = max(max(c[:3]) for c in f.c)/255
            low = [q for q, y in zip(s, v) if y < min(v) + .1]; high = [q for q, y in zip(s, v) if y > max(v) - .1]; a, b = min(low), max(low); A, B = min(high), max(high)
            if gems and b - a > .9:
                for g, i, j, p in cells([f]):
                    for u in (.34, .73) if r.random() < .4 else (.34,):
                        if f.holds(i + u, j + .5): G.append((f.at(i + u, j + .30), t, up, n, .19 if u < .5 else .12))
            for q in range(rows_):
                y = (q + .5)/rows_; x0, x1 = a + (A - a)*y, b + (B - b)*y; L = x1 - x0; m = max(1, round(L/.92))
                W = [r.uniform(.72, 1.30) for _ in range(m)]; W = [w*L/sum(W) for w in W]
                for i in range(m):
                    x = x0 + sum(W[:i]) + W[i]/2; p = o + t*x + up*(min(v) + y*(max(v) - min(v)) + .02)
                    if any((p - e).length < .46 for e in seen): continue
                    seen.append(p); w = min(1.25, max(.62, W[i]*1.08)); T = Matrix((t, up, n)).transposed().to_4x4(); T.translation = p; T = T @ Matrix.Rotation(r.uniform(-.09, .09), 4, 'Z')
                    k = (round(dark, 1), q if hang else 0, r.choice(STONE)); block(H.setdefault(k, bmesh.new()), T, w, h*r.uniform(.90, 1.20), r.uniform(.10, .28), r)
        meet = {}      # where many faces meet in one point a knoll ends: it gets a head stone
        for f in F:
            for p in f.p: k = tuple(round(c, 1) for c in p); meet.setdefault(k, set()).add((round(f.n.x, 1), round(f.n.y, 1)))
        for (x, y, z), N in meet.items():
            if len(N) < 6 or hang: continue
            bm = H.setdefault((1.0, 0, STONE[3]), bmesh.new()); T = Matrix.Translation((x, y, z)) @ Matrix.Rotation(r.uniform(0, 6), 4, 'Z'); w = r.uniform(.42, .52)
            hull(bm, [T @ V((a*w*r.uniform(.85, 1.1), b*w*r.uniform(.85, 1.1), q)) for k, q in ((1.25, -.3), (1.0, .06), (.55, .26)) for a, b in ((k, .2*k), (.5*k, k), (-.5*k, .9*k), (-k, -.1*k), (-.4*k, -k), (.6*k, -.8*k))])
    return rule
def rocks(land):
    for (dark, q, c), bm in land.blocks.items(): land.m.add(bm, tinted('plaster', rp.tone(c, max(.12, dark*(1 - .55*q)))), bevel=.022)
    bm = bmesh.new(); r = land.r
    for p, t, up, n, size in land.gems:
        for k in range(3): T = Matrix((t, n, up)).transposed().to_4x4(); T = Matrix.Translation(p - up*.24 + t*(k - 1)*size*1.15 + n*.17) @ T @ Matrix.Rotation(-.28 + r.uniform(-.1, .1), 4, 'X') @ Matrix.Rotation((k - 1)*.30, 4, 'Y'); shard(bm, T, size*(.78 if k == 1 else .5), (.72 if k == 1 else .46)*(size/.21)**.6, turn=r.random())
    if bm.faces: land.m.add(bm, GEM, bevel=.012)
    else: bm.free()
def knolls(land, slot, F):
    """Small crystals that grow on the dark tops."""
    surface(land, sunk(F), 'charge_floor', TOP); bm = bmesh.new(); r = land.r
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
            f0 = [V((p.x, p.y, p.z - .125)) for p in f.p]; surface(land, [Face(f0, f.uv, f.c)], 'charge_floor', FLOOR)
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
def gate(land, slot, F):
    """The mouth of the cave: an arch of blocks."""
    r = land.r
    for g, lo, hi in groups(F, .3):
        c = (lo + hi)/2; w, h = (hi.x - lo.x)/2, hi.z - lo.z; B = [bmesh.new() for _ in STONE]
        for i in range(11):
            t = math.pi*i/10; T = Matrix.Translation((c.x + math.cos(t)*w*.86, c.y + r.uniform(-.06, .06), lo.z + .15 + h*.84*min(1, math.sin(t)*1.1))) @ Matrix.Rotation(-t + r.uniform(-.1, .1), 4, 'Y'); hull(r.choice(B), [T @ V((a*.34*k*r.uniform(.9, 1.1), b, q*.38*k)) for k, b in ((1, .3), (1, -.15), (.6, -.36)) for a, q in ((-1, -1), (1, -.95), (1, .95), (-1, 1))])
        for b, k in zip(B, STONE): land.m.add(b, tinted('plaster', rp.tone(k, 1.2)), bevel=.022) if b.faces else b.free()
def daylight(land, slot, F): land.faces([f for f in F if f.n.z < .6], 'flat__c4d4e0'); surface(land, [f for f in F if f.n.z >= .6], 'charge_floor', '9db4cc')
import land_caves as C
RULES = [(r'd6gake_001|d6gake_02_2', rock(True)), (r'd6gake_00[23458]|d6gake_03(_2)?', rock()), (r'd6gake_06|d6gake_007', rock(hang=True)), (r'd6yuka_001', floor), (r'yuka_001', top), (r'yuka_002', knolls),
    (r'd6yuka_002', pool(((.34, .62, .85), (.62, .74, .6), (.42, .34, .6), (.80, .36, .45)), ('3568ac', '3a74c0'))), (r'd6yuka_003', pool(((.28, .72, .72), (.72, .72, .42), (.28, .26, .45), (.64, .20, .5)), ('2f7cb4', '2a92d4', '48b8f4'))),
    (r'd6dansa_001', ledge), (r'd6_hashi[12]', span), (r'd6kaidan_001', C.steps(tinted('plaster', '4c6a94'), tinted('plaster', '7c98bc'))), (r'd6_dan3', flight),
    (r'd6ana_003', gate), (r'd6ana_004', daylight), (r'd6_udan1', drop), (r'd6_udan2', pit)]
