"""Rules for Mistralton City: the runway (map56-59), Skyla's Gym (map863, map903), the cargo office (map864), the brick-floored homes (map848).
The Gym: bright green studded floors behind louvred walls are shelter; over the open grating the wind blows south, which pale arrows and the wind socks show."""
from terrain import *
from land_rooms import *
from land_relief import tinted, kerb, relief, anything
from house_parts import put, join, skin, FLAT
import terrain
RULES = []; CITY = ('map56', 'map57', 'map58', 'map59')
def only(places, rule):
    """rule in these pieces of land; elsewhere whatever the others say of this material."""
    def r(land, slot, F):
        if land.name in places: return rule(land, slot, F)
        next((q for p, q in terrain.RULES if q is not r and re.fullmatch(p, key(slot), re.I)), anything)(land, slot, F)
    return r
metal = lambda c: 'metal_painted__' + c

# ---- the runway
ASPHALT = 'asphalt'
def paint(land, slot, F): land.faces(F, tinted('plaster', 'c4c6c4'), up=-.11)      # the old stripes float 12 cm over the ground
def skid(land, slot, F):
    """Tyre marks: two long ones, and short slanting ones, each of some thin streaks."""
    for g, lo, hi in groups(F, .02):
        P = [p for f in g for p in f.p]; c = (lo + hi)/2; d = V(((hi - lo).x, (hi - lo).y)); a = max(P, key=lambda p: (p - c).xy.length); d = (a - c).xy.normalized(); s = V((-d.y, d.x)); L = max((p - c).xy.dot(d) for p in P); W = max(abs((p - c).xy.dot(s)) for p in P)
        if hi.y - lo.y > 20: d, s, L, W = V((0, 1)), V((-1, 0)), (hi.y - lo.y)/2, .5
        for k, t, q in ((-.34, .92, .07), (-.1, .74, .05), (.12, .96, .08), (.36, .66, .05)):
            o = c.xy + s*k*min(W, .6); land.m.quad([(*(o + d*x*L*t + s*y*q), lo.z - .114) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 'asphalt__c2c4c9')
def soil(land, slot, F): land.faces(F, tinted('dirt_path', '7a5c40'))
RULES += [(r'michi02b', only(CITY, ground(ASPHALT))), (r'michi02a', only(CITY, kerb(ASPHALT, 'plaster__a4a5a2', .16, .03))), (r'10_strip0[12]', only(CITY, paint)), (r'10_dirt(_2)?', only(CITY, skid)), (r'10_soil', only(CITY, soil))]

# ---- the Gym
GYM = dict(map863=(16, 16), map903=(16, 48)); GREEN, LIP = metal('58a450'), metal('8ed070'); DARK, MID, PALE = metal('4c5058'), metal('7c818a'), metal('b2b7bf')
def at(land, X, Z, h=0): ox, oz = GYM[land.name]; return V((X - ox, oz - Z, h))
def bodies(land, F, down, mat, bevel=.03, up=0):
    """Lying faces joined to whole plates with a thickness."""
    bm = bmesh.new()
    for f in F:
        try: bm.faces.new([bm.verts.new(p + V((0, 0, up))) for p in (f.p if f.n.z > 0 else f.p[::-1])])
        except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.01); bmesh.ops.dissolve_limit(bm, angle_limit=.03, verts=bm.verts, edges=bm.edges); bm.normal_update(); top = bm.faces[:]
    r = bmesh.ops.extrude_face_region(bm, geom=top, use_keep_orig=True); bmesh.ops.translate(bm, vec=(0, 0, -down), verts=[v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.reverse_faces(bm, faces=[f for f in r['geom'] if isinstance(f, bmesh.types.BMFace) and abs(f.normal.z) > .5]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); land.m.add(bm, mat, bevel)
def grating(land, slot, F):
    """The steel grating one looks through: crossed bars, finer ones between them."""
    for f in F:
        P = [p.xy for p in f.p]; z = f.middle.z; bm = bmesh.new()
        for d in (V((1, 1)).normalized(), V((1, -1)).normalized()):
            s = V((-d.y, d.x)); q = [p.dot(s) for p in P]; step = .7071/2
            for i in range(math.ceil(min(q)/step), math.floor(max(q)/step) + 1):
                T = []
                for a, b in zip(P, P[1:] + P[:1]):
                    u, v = a.dot(s) - i*step, b.dot(s) - i*step
                    if u*v < 0 or (u == 0) != (v == 0): T.append((a + (b - a)*(u/(u - v))).dot(d))
                if len(T) < 2 or max(T) - min(T) < .02: continue
                w, h = (.040, 0) if i % 2 == 0 else (.014, -.02); a, b = (s*i*step + d*t for t in (min(T), max(T))); L = lambda o, k: [bm.verts.new((*(p + s*o*e), z + k)) for p, e in ((a, -1), (b, -1), (b, 1), (a, 1))]; A = L(w, h); B = L(w, h - .05)
                bm.faces.new(A); bm.faces.new((B[0], B[1], A[1], A[0])); bm.faces.new((B[2], B[3], A[3], A[2]))
        if bm.faces: bm.normal_update(); land.m.add(bm, metal('888e98'), smooth=False)
        else: bm.free()
def edge_bar(land, slot, F): bodies(land, [f for f in F if abs(f.n.z) > .9], .09, metal('dca050'), .025, up=.03)
def studs(mat, low, n, size, square):
    """A floor of steel with raised studs."""
    def rule(land, slot, F):
        land.faces(F, mat)
        for f in F:
            if f.n.z < .5: continue
            us, vs = [u for u, _ in f.uv], [v for _, v in f.uv]; T = f.n.to_track_quat('Z', 'Y').to_matrix().to_4x4()
            for i in range(math.floor(min(us)*n), math.ceil(max(us)*n)):
                for j in range(math.floor(min(vs)*n), math.ceil(max(vs)*n)):
                    u, v = (i + .5)/n, (j + .5)/n
                    if not f.holds(u, v): continue
                    M = Matrix.Translation(f.at(u, v)) @ T
                    if square: land.m.box((-size, -size, -.01), (size, size, .025), low, .012, M=M)
                    else: land.m.lathe([(size, 0), (size*.8, .025), (0, .025)], (0, 0, 0), low, 8, M=M, smooth=False)
    return rule
def rims(c, lip_):
    """The sides of a green floor: dark steel, and a bright lip all along its upper edge, the sign for shelter."""
    def rule(land, slot, F):
        S = [f for f in F if abs(f.n.z) < .5]; land.faces(S, c); bodies(land, [f for f in F if f.n.z > .5], .05, lip_, .015, up=.02)
        for f in S:
            for a, b in zip(f.p, f.p[1:] + f.p[:1]):
                if (b - a).xy.length > .1 and min(a.z, b.z) >= f.middle.z: d = (b - a).normalized(); land.m.cyl(a + f.n*.01, b + f.n*.01, .045, lip_, 6, 0)
    return rule
def frame_(land, slot, F):
    """The shelter's walls: thick, dark, with a pale coping."""
    T = [f for f in F if f.n.z > .9 and f.middle.z > .5]; rest = [f for f in F if f not in T and not (abs(f.n.z) < .3 and f.middle.z > -1.05)]
    if T: bodies(land, T, 2.2, DARK, 0, up=-.05); bodies(land, T, .07, metal('50545c'), .02, up=.01)
    if rest: land.faces(rest, DARK)
def louvres(land, slot, F):
    """Steel sheets in waves on the walls, a post at each end."""
    for f in F:
        if abs(f.n.z) > .3: land.faces([f], MID); continue
        d = V((-f.n.y, f.n.x, 0)).normalized(); q = [p.dot(d) for p in f.p]; w = max(q) - min(q); z0, z1 = min(p.z for p in f.p), max(p.z for p in f.p)
        if w < .15 or z1 - z0 < .2: land.faces([f], MID); continue
        a = f.middle + d*(min(q) - f.middle.dot(d)); M = Matrix.Translation((a.x, a.y, z0)) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, 'Z'); H = z1 - z0; n = max(2, round(H/.28)); h = H/n
        base = len(land.m.bm.verts); land.m.box((0, -.012, 0), (w, .02, H), MID, 0, M=M)
        for i in range(n): z = i*h; land.m.prism([(0, z + .02), (-.055, z + .05), (-.055, z + h*.5), (0, z + h - .02)], .03, w - .03, metal('d2d6dc') if i % 2 else metal('bcc1c9'), .008, axis='x', M=M)
        k = max(1, round(w/1.4))
        for i in range(k + 1): x = min(max(w*i/k, .05), w - .05); land.m.box((x - .05, -.085, 0), (x + .05, 0, H), MID, .012, M=M)
        land.m.bent.update((i, (None, (1, 1, 1))) for i in range(base, len(land.m.bm.verts)))      # pale against the dark frame: no shade of its own between the waves
def bird(m, w, M, arc_, wing, eye, deep=.05):
    """The Gym's sign: a wing, a bow over it, an eye. w: how wide; laid on a wall that looks south at the place of M."""
    k = w/52; p = lambda u, v: ((u - 30)*k, (30 - v)*k); A = lambda r, a, b: [p(20.8 + r*math.cos(math.radians(a + (b - a)*i/12)), 22.7 - r*math.sin(math.radians(a + (b - a)*i/12))) for i in range(13)]
    m.prism([p(*q) for q in ((56, 7), (37, 22), (31.5, 29), (26, 33.5), (20, 34), (15, 31), (9, 34), (17.5, 38.4), (23, 41), (28.2, 54.4), (35.2, 38.4))], -deep, 0, wing, deep*.25, M=M); m.prism(A(16.6, 200, 42) + A(10.8, 42, 200), -deep, 0, arc_, deep*.2, M=M); m.prism([p(20.8 + 5.4*math.cos(t), 22.7 + 5.4*math.sin(t)) for t in (math.pi*i/8 for i in range(16))], -deep*1.3, 0, eye, deep*.25, M=M)
def drawn(m, make, T, colours=()):
    """Another model's parts, moved, grown and in other colours."""
    V0, F0 = len(m.bm.verts), len(m.bm.faces); make(m); m.bm.verts.ensure_lookup_table(); m.bm.faces.ensure_lookup_table(); s = T.to_scale().x; C = {m.mat(a): m.mat(b) for a, b in colours}
    for v in m.bm.verts[V0:]: v.co = T @ v.co
    for f in m.bm.faces[F0:]:
        f.material_index = C.get(f.material_index, f.material_index)
        for l in f.loops: l[m.uv].uv *= s
def hall(land):
    """What is the Gym's alone: Skyla's olive planes below, the wind socks, the arrows, the sign on her floor; the statues, the nose on its red stand."""
    import houses_9; m = land.m; north = land.name == 'map863'; olive = [(metal('d0d2d4'), metal('8f9a38')), (metal('256b97'), metal('9a3c30')), ('glass__273749', 'flat__222a30'), (houses_9.silver, metal('a8ae58')), (houses_9.steel, metal('555a2c'))]
    for X, Z in ((16.28, .65), (6.6, 12.68)) if north else ((15.49, 26.89),):      # the same jet as on the runway, as long as the old one, its nose to the north
        drawn(m, lambda q: houses_9.plane(q, False), Matrix.Translation(at(land, X, Z + 4*2.12, -11.85)) @ Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Scale(2.12, 4), olive)
    for X, Z in ((.75, 5.7), (22.3, 5.7), (.6, 20.6), (22.4, 20.6)) if north else ((.5, 35.3), (22.4, 35.3)):
        p = at(land, X, Z, -.3); m.cyl(p, p + V((0, 0, 1.95)), .05, PALE, 8, .01); m.box(p + V((-.16, -.16, 0)), p + V((.16, .16, .12)), DARK, .02); T = Matrix.Translation(p + V((0, -.08, 1.82))) @ Matrix.Rotation(math.radians(98), 4, 'X')      # streams to the south, a little down
        for i in range(5): r = lambda t: .21 - .022*t; m.lathe([(r(i), .30*i), (r(i + 1), .30*(i + 1))], (0, 0, 0), 'carpet__' + ('ee8434', 'f0ede2')[i % 2], 10, M=T, smooth=False); m.lathe([(r(i + 1) - .02, .30*(i + 1)), (r(i) - .02, .30*i)], (0, 0, 0), 'carpet__a85c28', 10, M=T, smooth=False)
        m.lathe([(.20, -.03), (.23, -.03), (.23, .03), (.20, .03)], (0, 0, 0), PALE, 10, M=T)
    J = json.load(open(ROOT + '/extracted/game/wind.json')); S = json.load(open(ROOT + '/extracted/game/scenes.json', encoding='utf8'))['scenes']['108']; open_ = lambda x, z: z < 51 and J['tiles'][z][x] == '.' and S['blocked'][z][x] != '#'; got = []
    for z in range(8 if north else 32, 32 if north else 42):
        for x in range(1, 22):
            if all(open_(x, z + i) for i in range(2)) and all(abs(x - a) + abs(z - b) > 4 for a, b in got):
                got.append((x, z)); c = at(land, x + .5, z + .9, 0)
                for k in (0, .36): m.prism([(c.x - .30, c.y + .30 - k), (c.x, c.y + .08 - k), (c.x + .30, c.y + .30 - k), (c.x + .30, c.y + .14 - k), (c.x, c.y - .10 - k), (c.x - .30, c.y + .14 - k)], .005, .028, metal('a9d3dc'), .008, axis='z')
    if north: return bird(m, 3.1, Matrix.Translation(at(land, 11.63, 3.95, -.985)) @ FLAT, metal('3a3436'), metal('d8dade'), metal('b9bcc2'), .035)
    for X in (9.4, 13.6):      # the statues: a jet engine on its foot, the sign on top
        p = at(land, X, 45.03, .0); m.lathe([(.44, 0), (.44, .18), (.40, .24)], p, DARK, 16, smooth=False); m.lathe([(.38, .22), (.38, .58)], p, metal('d4d8de'), 16, smooth=False); m.lathe([(.395, .58), (.395, .72)], p, metal('3c9c8a'), 16, smooth=False); m.lathe([(.38, .72), (.38, 1.18), (.28, 1.42)], p, metal('c3c8d0'), 16, smooth=False); m.lathe([(.26, 1.36), (.20, 1.62), (.05, 1.92), (0, 1.92)], p, MID, 12, smooth=False)
        m.cyl(p + V((0, 0, 1.8)), p + V((0, 0, 2.1)), .04, DARK, 8, 0); bird(m, 1.05, Matrix.Translation(p + V((0, .05, 2.45))), metal('c42a2a'), metal('e0e2e6'), MID, .10)
    p = at(land, 3.15, 46.07, .98); T = Matrix.Translation(p) @ Matrix.Rotation(math.radians(90), 4, 'Y'); O = metal('a2ad42')
    m.lathe([(0, 0), (1.25, 0), (1.45, .06), (1.45, .09), (1.45, 1.5), (1.44, 2.3), (1.34, 3.0), (1.08, 3.7), (.72, 4.25), (.42, 4.55)], (0, 0, 0), O, 20, M=T, smooth=False); m.lathe([(.42, 4.53), (.30, 4.72), (.10, 4.86), (0, 4.86)], (0, 0, 0), metal('c8402e'), 14, M=T, smooth=False)
    for X in (1.5, 2.3): m.lathe([(1.462, X - .02), (1.462, X + .02)], (0, 0, 0), metal('7d8830'), 20, M=T)
    for k in range(4): a = 180 - 52 + k*26 + 2; m.lathe([(1.335, 3.08), (1.11, 3.68)], (0, 0, 0), 'glass__2a3a48', 4, start=a, turn_by=22, M=T)
    for Z in (44.25, 47.9):
        q = lambda X0, X1, h0, h1, e=.07: m.box(at(land, X0, Z + e, h0), at(land, X1, Z - e, h1), metal('b02a28'), .02); high = 1.9 if Z < 46 else 1.7
        for X in (2.75, 4.05, 5.35, 6.65): q(X - .08, X + .08, -.88, high if X in (2.75, 6.65) else high - .1)
        for h in (-.5, .35, high - .15): q(2.67, 6.85, h, h + .15, .09)
def dark_wall(land, slot, F):
    """The hangar's own walls with their ribs; the black lid in front stays black."""
    L = [f for f in F if max(max(c[:3]) for c in f.c) < 8]; land.faces(L, 'flat__030406'); W = [f for f in F if f not in L]; land.faces(W, tinted('metal_painted', '474b54')); ox, oz = GYM[land.name]
    for Z in range(0, 32, 2) if oz == 16 else range(32, 50, 2):
        for s in (-1, 1): X = 11.5 + s*15.35; m = land.m; m.box(at(land, X - .2, Z + .22, -11), at(land, X + .2, Z - .22, 6), metal('5b606a'), .05)
def dark_floor(land, slot, F):
    """The hall's floor far below, its lamps in two rows."""
    land.faces(F, tinted('metal_painted', '23262c')); ox, oz = GYM[land.name]
    for Z in [z for z in range(1, 54, 4) if (z < 32) == (oz == 16)]:
        for X in (-1.6, 24.6): c = at(land, X, Z, -11.19); m = land.m; m.box(c + V((-.62, -.62, 0)), c + V((.62, .62, .08)), metal('6a5230'), .03); m.box(c + V((-.42, -.42, .06)), c + V((.42, .42, .13)), 'lamp__e8a43c', .03); m.box(c + V((-.18, -.18, .12)), c + V((.18, .18, .15)), 'lamp__ffe9a8', .01)
def girder(land, slot, F): bodies(land, [f for f in F if abs(f.n.z) > .9], .22, metal('5c616b'), .03)
def entry(land, slot, F):
    """Steel plates with orange chevrons that point into the Gym."""
    land.faces(F, MID); m = land.m
    if land.name == 'map903':
        for Z in (45.9, 47.1, 48.3):
            for s in (-1, 1): a, b, c, d = at(land, 11.5, Z, .02), at(land, 11.5 + s*2.3, Z + 1.0, .02), at(land, 11.5 + s*2.3, Z + 1.4, .02), at(land, 11.5, Z + .4, .02); m.quad([a, d, c, b] if s > 0 else [a, b, c, d], metal('d88a2c'))
        for s in (-1, 1): m.box(at(land, 11.5 + s*2.5 - .08, 49, -.06), at(land, 11.5 + s*2.5 + .08, 45.4, .05), metal('dca050'), .02)
def cabin(land, slot, F): anything(land, slot, [f for f in F if max(max(c[:3]) for c in f.c) > 8])
none = lambda l, s, F: once(hall)(l, s, F)
RULES += [(r'gym06_ami', grating), (r'gym06_amiside', edge_bar), (r'gym06_asiba2', studs(GREEN, metal('74bc62'), 1, .17, False)), (r'gym06_asiba', rims(DARK, LIP)), (r'gym06_kabe2', frame_), (r'gym06_kabe', louvres), (r'gym06_yuka', studs(metal('b23434'), metal('cc4c48'), 2, .15, True)),
    (r'gym06_(p0[1-4]|mark|emb|emb_jet)', lambda l, s, F: (none(l, s, F), anything(l, s, [f for f in F if f.middle.z > 0 and abs(f.middle.x + .0) > 11]) if 'p03' in s else None)), (r'gym06_s_kabe', dark_wall), (r'gym06_s_yuka', dark_floor), (r'gym06_sasae2?', girder), (r'gym06_iriguti', entry), (r'gym06_room[12]', cabin)]

# ---- the cargo office and the homes
def counter(land, slot, F):
    """The teal worktop: one thick padded plate."""
    bodies(land, [f for f in F if f.n.z > .9], .22, 'flat__2f86a4', .05); land.faces([f for f in F if abs(f.n.z) < .5], 'flat__256f8a')
def front(land, slot, F): land.faces([f for f in F if abs(f.n.z) < .5], 'metal_painted__dcdde8'); bodies(land, [f for f in F if f.n.z > .9], .05, 'metal_painted__b8bac6', .01)
def big_table(land, slot, F):
    P = [p for f in F for p in f.p]; x0, x1, y0, y1, z = min(p.x for p in P), max(p.x for p in P), min(p.y for p in P), max(p.y for p in P), max(p.z for p in P); m = land.m
    slab(m, rounded(rect(x0, y0, x1, y1), .35, 4), z - .10, z, 'flat__c0c4cc', .025); slab(m, rounded(rect(x0 + .12, y0 + .12, x1 - .12, y1 - .12), .3, 4), z - .16, z - .09, 'metal_painted__70747e', .01)
    for x in (x0 + .45, x1 - .45):
        for y in (y0 + .45, y1 - .45): m.cyl((x, y, -.1), (x, y, z - .1), .07, 'metal_painted__565a64', 10, 0)
def belt(land, slot, F):
    """The conveyor: dark rollers between two pale rails."""
    for g, lo, hi in groups(F, .05):
        m = land.m; X = hi.x - lo.x >= hi.y - lo.y; L = hi.x - lo.x if X else hi.y - lo.y; n = max(2, round(L/.22)); z = hi.z
        if L < .5: anything(land, slot, g); continue
        m.box(lo, (hi.x, hi.y, z - .10), 'metal_painted__9aa4b8', .02)
        for i in range(n): t = (i + .5)*L/n; a, b = ((lo.x + t, lo.y + .1, z - .08), (lo.x + t, hi.y - .1, z - .08)) if X else ((lo.x + .1, lo.y + t, z - .08), (hi.x - .1, lo.y + t, z - .08)); m.cyl(a, b, .085, 'metal_painted__3a3d44' if i % 2 else 'metal_painted__4c5058', 8, 0)
        for s in (0, 1): a, b = ((lo.x, lo.y if s == 0 else hi.y - .12, z - .14), (hi.x, lo.y + .12 if s == 0 else hi.y, z + .03)) if X else ((lo.x if s == 0 else hi.x - .12, lo.y, z - .14), (lo.x + .12 if s == 0 else hi.x, hi.y, z + .03)); m.box(a, b, 'metal_painted__c2c8da', .025)
RULES += [(r'in36_kabe01', lambda l, s, F: wall()(l, s, [f for f in F if abs(f.n.z) < .3 and abs(f.at(0, 1).z - f.at(0, 0).z) > .3])), (r'in36_yuka01', up(floor('diamonds', 1, 2))), (r'in36_yuka0[23]', up(floor('squares', 1, 2))), (r'in36_count03', counter), (r'in36_count01', front), (r'in36_table01', big_table), (r'in36_mat01', up(rug(0, 1, .14, .03))), (r'in36_belt01', belt),
    (r'm_h03_01', up(floor('bricks', 2, 3))), (r'm_h03_0[24]', also(wall(), lambda f: abs(f.n.z) <= .3)), (r'm_h03_10', up(floor('squares', 1, 2))), (r'm_h03_0[56]', seen_only)]
