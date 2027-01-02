"""Rules for caves (d0*), the mine (d29*) and the sewers (17*).
Rock: all faces of one rock are one skin, cut fine, pushed into big rounded boulders in layers; every boulder has its own shade, lighter above, earthy at the foot, dark in the joints, black towards the outside.
Shared with land_halls.py: steps (real steps over a slope), solid (bevelled bodies in one calm surface), round_ (pipes)."""
import re
from terrain import *
from land_relief import *
import room_parts as rp
from mathutils.bvhtree import BVHTree

def srgb(c): return '%02x%02x%02x' % tuple(int(round(255*max(0, min(1, x*12.92 if x <= .0031308 else 1.055*x**(1/2.4) - .055)))) for x in c)
def mean(slot, box=None):
    """The old picture's mean colour, linear."""
    a = pixels(slot); a = a[box[1]:box[3], box[0]:box[2]] if box else a; a = a.reshape(-1, 4); o = a[a[:, 3] > 110][:, :3]/255; return np.where(o <= .04045, o/12.92, ((o + .055)/1.055)**2.4).mean(0) if len(o) else np.zeros(3)
def own(land, i, c): land.m.bent[i] = (None, (float(c[0]), float(c[1]), (float(c[2]) - .034)/.96))
def stone(m, at, r, mat, seed, flat=.7, turn=0):
    """A loose stone, a little sunk into the ground."""
    m.ball((0, 0, 0), r, mat, (1, .8, flat), n=2, rough=.35, seed=seed, M=Matrix.Translation(V(at) + V((0, 0, r*flat*.45))) @ Matrix.Rotation(turn, 4, 'Z'))

# ---- rock: three things that differ at once. FLOOR light and calm, WALL of big hewn blocks with a lit rim, TOP dark and quiet, fading into the night
def look_(wall, top, floor, night='0b0a0c', ember=None): return dict(wall=wall, top=top, floor=floor, night=night, ember=ember)
GREEN = look_('748272', '39423e', 'a39c86', '0b0d10')      # caves: grey-green
EARTH = look_('86664e', '40332b', 'a5886c', '0b0d10')       # the mine: brown rock
ROCKY = r'd0gake_00[12]b?|d6gake_\w+|in65_gake01_\w+|in81_gake2?_\w+|d29cliff(ue)?'      # slots whose steep faces are walls
def gather(land, kind, look, F, *more):
    land.__dict__.setdefault('cave', []).append((kind, look, F, *more))
    if cave not in land.late: land.late.append(cave)
def rock_(look, part='body'):
    """Any rock of a cave: its steps become blocks, its wide flat tops the dark above."""
    return lambda land, slot, F: gather(land, 'rock', look, F)
def top_(look): return lambda land, slot, F: gather(land, 'top', look, F)
def floor_(look, colour=None): return lambda land, slot, F: gather(land, 'floor', look, F, colour or look['floor'])
def halves(f):
    """A face two metres high is two steps."""
    z0, z1 = min(p.z for p in f.p), max(p.z for p in f.p)
    if z1 - z0 < 1.6 or not .15 < f.n.z < .74: return [f]
    out = []; c = (z0 + z1)/2
    for s in (-1, 1):
        P = []
        for a, b in zip(f.p, f.p[1:] + f.p[:1]):
            if (a.z - c)*s >= 0: P.append(a)
            if (a.z - c)*(b.z - c) < 0: P.append(a.lerp(b, (c - a.z)/(b.z - a.z)))
        if len(P) > 2: out.append(Face(P, [(0, 0)]*len(P), [f.c[0]]*len(P)))
    return out
def risers(F):
    """The feet of the rock's steps (each about a metre high): [start, end, way out, height of the foot], joined where they go on in one line."""
    L = {}
    for f in [g for f in F for g in halves(f)]:
        if not .15 < f.n.z < .74: continue
        z0, z1 = min(p.z for p in f.p), max(p.z for p in f.p); n = V((f.n.x, f.n.y, 0)).normalized(); t = V((-n.y, n.x, 0)); low = [p for p in f.p if p.z < z0 + .06]
        if z1 - z0 < .4: continue
        q = [p.dot(t) for p in (low if len(low) > 1 else f.p)]
        if max(q) - min(q) > .15: L.setdefault((round(math.atan2(n.y, n.x), 1), round(z0*4)), []).append([min(q), max(q), low[0].dot(n), n, t, z0])
    R = []
    for G in L.values():
        G.sort(key=lambda g: (round(g[2]*5), g[0])); run = None
        for g in G:
            if run and abs(run[2] - g[2]) < .12 and g[0] < run[1] + .1: run[1] = max(run[1], g[1])
            else:
                if run: R.append(run)
                run = g
        R.append(run)
    return [(t*a + n*o + V((0, 0, z)), t*b + n*o + V((0, 0, z)), n, z) for a, b, o, n, t, z in R]
def corners(R):
    """Where two rows of blocks meet round an outer corner: (place, way out of the one, way out of the other, height)."""
    for i, (a, b, n, z) in enumerate(R):
        for c, d, m, y in R[:i]:
            if abs(z - y) > .15 or not -.3 < n.dot(m) < .95: continue
            for p, q in ((a, d), (b, c)):
                if math.dist(p.xy, q.xy) < .55 and (c + d - 2*p).dot(n) < 0 and (a + b - 2*q).dot(m) < 0: yield (p + q)/2, n, m, z; break
def around_(land):
    """The risers of this piece and of those beside it, so that shade goes on over the seams."""
    S = json.load(open(ROOT + '/extracted/game/scenes.json', encoding='utf8'))['scenes']; R = {}
    for z in S.values():
        for me in z['models']:
            if me['mesh'] != land.name: continue
            for m in z['models']:
                d = [m['at'][i] - me['at'][i] for i in range(3)]; f = f"{ROOT}/extracted/meshes/{m['mesh']}.glb"
                if m['mesh'] == land.name or not m['mesh'].startswith('map') or max(map(abs, d)) > 40 or m['yaw'] or not os.path.exists(f): continue
                R[m['mesh']] = (V((d[0], -d[2], d[1])), f)
    return [(a + d, b + d, n, z + d.z) for d, f in R.values() for a, b, n, z in risers([x for s, F in read(f).items() if re.fullmatch(ROCKY, key(s)) for x in F])]
def ways(land):
    """The tiles of this piece that one walks on: {(x, y): heights}, in its own metres."""
    S = json.load(open(ROOT + '/extracted/game/scenes.json', encoding='utf8'))['scenes']; W = {}
    for z in S.values():
        for m in z['models']:
            if m['mesh'] != land.name or m['yaw']: continue
            ax, ay, az = m['at']
            for b in z['models']:      # the brown boulders need their place too
                if b['mesh'] in ('i50_39', 'i50_40'):
                    k = 1 if b['mesh'] == 'i50_39' else .5
                    for x in {math.floor(b['at'][0] - ax + q) for q in (.01 - k, k - .01)}:
                        for y in {math.floor(az - b['at'][2] + q) for q in (.01 - k, .49)}: W.setdefault((x, y), set()).add(b['at'][1] - ay)
            for j in range(max(0, int(az) - 24), min(z['h'], int(az) + 24)):
                for i in range(max(0, int(ax) - 24), min(z['w'], int(ax) + 24)):
                    if z['blocked'][j][i] not in '#~' and z['height'][j][i] is not None: W.setdefault((math.floor(i - ax + .01), math.floor(az - j - 1 + .01)), set()).add(z['height'][j][i] - ay)
    return W
def near(runs, p, high=9):
    """How far p is from the nearest foot of a wall, seen from above."""
    d = 99
    for a, b, n, z in runs:
        if abs(z - p.z) > high: continue
        e = b - a; t = max(0, min(1, ((p.x - a.x)*e.x + (p.y - a.y)*e.y)/max(1e-6, e.x*e.x + e.y*e.y))); d = min(d, math.hypot(a.x + e.x*t - p.x, a.y + e.y*t - p.y))
    return d
def smooth_(a, b, x): x = max(0, min(1, (x - a)/(b - a))); return x*x*(3 - 2*x)
def paint(land, bm, tex, colour, tone, line=None, room=1.35, up=None):
    """Flat faces, each corner with its own shade: tone(place, normal) is how bright (1 = the colour itself). line: faces that are a drawn light edge; up: a calmer surface for what lies."""
    bm.normal_update()
    for lying in ((False, True) if up else (None,)):
        F = [f for f in bm.faces if lying is None or (f.normal.z > .7 and not (line and f[line])) == lying]
        if not F: continue
        new = bmesh.new(); cols = [tone(v.co, f.normal)/room*(1.25 if line and f[line] else 1)*np.ones(3) for f in F for v in f.verts]; lit = [bool(line and f[line]) for f in F]
        for f in F: new.faces.new([new.verts.new(v.co) for v in f.verts])
        at, many = len(land.m.bm.verts), len(land.m.bm.faces); land.m.add(new, tinted(up if lying else tex, srgb(np.array(linear(colour))*room)), smooth=False); land.m.bm.faces.ensure_lookup_table()
        for i, c in enumerate(cols): own(land, at + i, np.clip(c, 0, 1))
        for i, on in enumerate(lit): land.m.bm.faces[many + i][land.m.line] = on
    bm.free()
def sheet(F, step):
    """Faces as one skin, cut fine enough for shade."""
    bm = bmesh.new()
    for f in F:
        try: bm.faces.new([bm.verts.new(p) for p in f.p])
        except ValueError: pass
    for _ in range(8):
        long = [e for e in bm.edges if e.calc_length() > step*1.5]
        if not long: break
        bmesh.ops.subdivide_edges(bm, edges=long, cuts=1, use_grid_fill=True); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return bm
def body(P, rim=.05):
    """A closed stone: the hull of its points, its upper edges cut once (the lit rim)."""
    bm = bmesh.new(); [bm.verts.new(p) for p in P]; r = bmesh.ops.convex_hull(bm, input=bm.verts[:]); bmesh.ops.delete(bm, geom=list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert) and g.is_valid}), context='VERTS')
    bmesh.ops.dissolve_limit(bm, angle_limit=.09, verts=bm.verts, edges=bm.edges); line = bm.faces.layers.int.new('line'); bm.normal_update()
    if rim:
        up = [e for e in bm.edges if len(e.link_faces) == 2 and max(f.normal.z for f in e.link_faces) > .72 and min(f.normal.z for f in e.link_faces) < .62]
        if up:
            r = bmesh.ops.bevel(bm, geom=up, offset=rim, offset_type='OFFSET', segments=1, profile=.5, affect='EDGES', clamp_overlap=True)
            for f in r['faces']: f[line] = 1
    return bm, line
def rubble(land, look, p, r, tone=.9, flat=.75):
    """One closed stone that stands on the ground."""
    q = land.r; turn = q.uniform(0, 6.3); P = []
    for k, (h, w) in enumerate(((-.15, .92), (.45, 1), (1, .55))):
        for i in range(6): a = turn + k*.3 + 2*math.pi*(i + q.uniform(-.2, .2))/6; P.append((p[0] + math.cos(a)*r*w*q.uniform(.85, 1.1), p[1] + math.sin(a)*r*w*q.uniform(.75, 1), p[2] + h*r*flat*q.uniform(.9, 1.1)))
    bm, line = body(P, r*.09 if r > .08 else 0); paint(land, bm, 'cave_wall', look['wall'], lambda c, n: tone*(.62 + .38*smooth_(0, r*.7, c.z - p[2]))*(1.14 if n.z > .7 else .96), line)
def spire(land, look, lo, hi, z):
    """A stone that grew out of the floor: three hewn storeys, leaning a little."""
    q = land.r; c = (lo + hi)/2; r = max(.16, min(.9, max(hi.x - lo.x, hi.y - lo.y)/2)); h = hi.z - z; off = V((q.uniform(-.2, .2), q.uniform(-.1, .2), 0))*r
    for a, b, w0, w1 in ((-.05, .34, 1, .72), (.28, .68, .66, .44), (.6, 1, .42, .10)):
        P = [V((c.x + math.cos(t)*r*w, c.y + math.sin(t)*r*w, z + h*k)) + off*k*2 for k, w in ((a, w0), (b, w1)) for t in ((i + q.uniform(-.2, .2))*2*math.pi/6 + a for i in range(6))]; bm, line = body(P, .03); paint(land, bm, 'cave_wall', look['wall'], lambda p, n: (.58 + .46*smooth_(0, h*.8, p.z - z))*(1.1 if n.z > .7 else 1), line)
def cave(land):
    """Builds all rock, tops and floors of the piece together: the shade of each depends on the others."""
    r = land.r; rocks = [(l, f) for k, l, F, *_ in land.cave if k == 'rock' for f in F]; beside = around_(land); all_ = risers([f for _, f in rocks]) + beside
    G = [f for _, _, F, *_ in land.cave for f in F]; P = []; I = []
    for f in G: I.append(range(len(P), len(P) + len(f.p))); P += f.p
    solid_ = BVHTree.FromPolygons(P, [list(i) for i in I])
    def high(x, y): h = solid_.ray_cast(V((x, y, 60)), V((0, 0, -1))); return h[0].z if h[0] else -99
    way = ways(land)
    def free(q, edge=.10):
        x, y = math.floor(q.x), math.floor(q.y); return not (edge < q.x - x < 1 - edge and edge < q.y - y < 1 - edge and any(abs(h - q.z) < 1.9 for h in way.get((x, y), ()))) 
    pools = [f for s, L in land.S.items() if re.search('miz[0-9_]|_miz$|_miz_|magu0[01]', s) for f in L if f.n.z > .5]; wet = lambda q: next((f.middle.z for f in pools if abs(f.middle.z - q.z) < 1.3 and inside(f, q.x, q.y)), None)
    def stands(bm):
        """Does the stone reach over the ground one walks on?"""
        t = BVHTree.FromBMesh(bm); X, Y = ([v.co[i] for v in bm.verts] for i in (0, 1))
        for x in range(math.floor(min(X)), math.floor(max(X)) + 1):
            for y in range(math.floor(min(Y)), math.floor(max(Y)) + 1):
                for h in way.get((x, y), ()):
                    for u, v in ((.5, .5), (.2, .5), (.8, .5), (.5, .2), (.5, .8)):
                        q = t.ray_cast(V((x + u, y + v, h + 1.9)), V((0, 0, -1)), 1.63)
                        if q[0]: return True
        return False
    def stone_(P, core, rim):
        for _ in range(4):
            bm, line = body(P, rim)
            if not stands(bm): built.append(BVHTree.FromBMesh(bm)); return bm, line
            bm.free(); P = [core + V(((q - core).x*.8, (q - core).y*.8, (q - core).z)) for q in P]
        return None, None
    built = []
    for look in {id(l): l for l, _ in rocks}.values():
        lit = look.get('lit') or (lambda land, p: 1)
        F = [f for l, f in rocks if l is look]; ground_ = min((z for *_, z in all_), default=-99) - .3; lying = [f for f in F if f.n.z > .97]; wide = [f for g, lo, hi in groups(lying, .02) if sum(f.area for f in g) > 6 and lo.z > ground_ + .7 for f in g] if lying else []
        if wide: land.cave.append(('top', look, wide))
        skin = [f for f in F if f not in wide]
        if skin: paint(land, sheet(skin, 2.5), 'cave_wall', look['wall'], lambda p, n: (.46 + .22*max(0, n.z))*lit(land, p))      # behind the blocks; shows in the cracks and where the rock is small
        feet = risers(F); R_ = []
        for a, b, n, z in feet:
            g = (a + b)/2 + n*.5; g = high(g.x, g.y); drop_ = z - g if .1 < z - g < .6 else 0; z -= drop_; a, b = (q + n*drop_*1.1 - V((0, 0, drop_)) for q in (a, b)); R_.append((a, b, n, z))      # the painted foot below the riser
            t = (b - a).normalized(); L = (b - a).length; x = 0 if L > .35 else L; away = n.y > .35      # away: looks north, so nothing may rise before the player
            while x < L - .05:
                w = min(L - x, r.uniform(1.1, 2.9)); w = L - x if L - x - w < .7 else w; c = a + t*(x + w/2); deep = 1.35
                poor = lambda q: high(*(c + t*w*q - n*deep).xy) < z + .6 or wet(c + t*w*q - n*deep) is not None
                while deep > .35 and poor(0): deep -= .2
                slim = .42 if poor(-.42) or poor(.42) else 1; pool_ = next((h for q in (-.35, 0, .35) for d in (.3, .7, 1.1, 1.5) for h in [wet(c + t*w*q - n*d)] if h is not None), None)
                back = high(*(c - n*1.55).xy); roof = .70 if back < z + 1.3 else .84; tall = 1 + (r.uniform(.75, 1.15) if back > z + 1.3 and not away and w > .9 and r.random() < .30 else r.uniform(.03, .10) if back > z + 1.3 or away else r.uniform(.05, .42)); tall = max(.3, min(tall, pool_ - z + .1)) if pool_ is not None else tall; tone = r.uniform(.88, 1.1); e = r.uniform(.05, .13); m = r.uniform(-.22, .22); P = []
                for k, out in ((-.12, .05), (.16, .07), (.66*tall, -.05), (tall, -.20 - .10*r.random())):      # foot, plinth, shoulder, rim
                    for s, d in ((-.5, -e), (-.5 + .20, 0), (m, .03 + r.uniform(0, .05)), (.5 - .20, 0), (.5, -e)): P.append(c + t*(s*w) + n*(out + d) + V((0, 0, k - (0 if k < .5 else r.uniform(0, .07)))))
                P += [c + t*(s*w) - n*deep + V((0, 0, k)) for s in (-.5*slim, .5*slim) for k in (-.12, tall + .04)]; core = c - n*min(deep, .75)
                if not free(core + V((0, 0, .5))): x += w; continue      # one walks there
                for q in P:
                    if not free(q):      # straight across the wall first, then along it, so that a block keeps its square form
                        N_, T_ = n*(-1 if (q - core).dot(n) > 0 else 1), t*(-1 if (q - core).dot(t) > 0 else 1)
                        q += next((v for v in [N_*(.06*i) for i in range(1, 15)] + [T_*(.06*i) for i in range(1, 9)] + [N_*(.12*i) + T_*(.12*j) for i in range(1, 7) for j in range(1, 5)] if free(q + v)), V((0, 0, 0)))
                    for _ in range(12):
                        if free(q): break
                        q.x += (core.x - q.x)*.15; q.y += (core.y - q.y)*.15
                bm, line = stone_(P, core, .055)
                if not bm: x += w; continue
                here = lit(land, c + n*.1 + V((0, 0, .4)))
                paint(land, bm, 'cave_wall', look['wall'], lambda p, N: here*tone*(roof if N.z > .7 else (.50 + .52*smooth_(-.05, .85*tall, p.z - z))*(1 + .10*N.x)), line, up='cave_top'); x += w
                if look['ember'] and not away and x < L - .3 and r.random() < .14: land.m.add(strip_(a + t*x + n*.035, t, r, r.uniform(.5, .8)), 'lamp__' + look['ember'], smooth=False)
                for _ in range(r.choice((0, 0, 0, 0, 3) if len(feet) > 220 else (0, 0, 3, 5))):      # scree: small flat bits that lie out from the foot
                    s = r.uniform(.035, .075); q = c + t*w*r.uniform(-.5, .5) + n*(.12 + .5*r.random()**2); g = high(q.x, q.y); abs(g - z) < .4 and rubble(land, look, (q.x, q.y, g), s, here*.95, .5)
                if r.random() < .5:
                    for _ in range(r.choice((1, 1, 2, 3))): s = r.uniform(.08, .2); q = c + t*w*r.uniform(-.45, .45) + n*r.uniform(.04, .16); g = high(*(q + n*.1).xy); free(V((q.x, q.y, z)), .2) and rubble(land, look, (q.x, q.y, g if abs(g - z) < .4 else z), s)
        for p, n, m_, z in corners(R_):      # a post of its own closes the corner between two rows
            o = (n + m_).normalized(); e = r.uniform(.90, .99); P = [p + q*k + V((0, 0, h)) for h, s in ((-.12, .10), (.62*e, .0), (e, -.20)) for q, k in ((n, s), (m_, s), (o, s + .04), (n, -.75), (m_, -.75), (o, -.9))]; core = p - o*.45
            for q in P:
                for _ in range(12):
                    if free(q): break
                    q.x += (core.x - q.x)*.15; q.y += (core.y - q.y)*.15
            bm, line = stone_(P, core, .05); here = lit(land, p + V((0, 0, .4)))
            if bm: paint(land, bm, 'cave_wall', look['wall'], lambda q, N: here*(.78 if N.z > .7 else .50 + .50*smooth_(-.05, .85, q.z - z)), line, up='cave_top')
        for g, lo, hi in groups([f for f in lying if f not in wide], .02):      # flat bits of rock that no block covers get a low cap of their own
            for i in range(math.floor(lo.x + .01), math.ceil(hi.x - .01)):
                for j in range(math.floor(lo.y + .01), math.ceil(hi.y - .01)):
                    Q = [V((i + u, j + v, lo.z)) for u in (.15, .5, .85) for v in (.15, .5, .85)]; Q = [q for q in Q if any(inside(f, q.x, q.y) for f in g)]; bare = [q for q in Q if not any(t_.ray_cast(q + V((0, 0, 3)), V((0, 0, -1)), 3.0)[0] for t_ in built)]
                    if len(bare) < 3 or (i, j) in way and any(abs(h - lo.z) < .5 for h in way[i, j]): continue
                    x0, x1, y0, y1 = min(q.x for q in bare) - .15, max(q.x for q in bare) + .15, min(q.y for q in bare) - .15, max(q.y for q in bare) + .15; h = r.uniform(.12, .26); k = .09; bm, line = stone_([V((x, y, lo.z - .1)) for x in (x0, x1) for y in (y0, y1)] + [V((x + (k if x == x0 else -k), y + (k if y == y0 else -k), lo.z + h + r.uniform(-.03, .03))) for x in (x0, x1) for y in (y0, y1)], V(((x0 + x1)/2, (y0 + y1)/2, lo.z)), .045); here = lit(land, V((x0, y0, lo.z)))
                    if bm: paint(land, bm, 'cave_wall', look['wall'], lambda q, N: here*(.74 if N.z > .7 else .62), line, up='cave_top')
    m = land.m; lo, hi = ([g(p[i] for f in G for p in f.p) for i in range(3)] for g in (min, max)); k = 16 if beside else 99; lo, hi = ([v + (0 if beside else e) for v in q] for q, e in ((lo, -8), (hi, 8))); lo[2] += 0 if beside else 8      # night under the whole piece: no gap shows the sky
    m.quad([(max(lo[0], -k), max(lo[1], -k), lo[2] - .3), (min(hi[0], k), max(lo[1], -k), lo[2] - .3), (min(hi[0], k), min(hi[1], k), lo[2] - .3), (max(lo[0], -k), min(hi[1], k), lo[2] - .3)], 'flat__0b0a0c')
    for kind, look, F, *more in land.cave:
        if kind == 'top': paint(land, sheet([f for f in F], 1.5), 'cave_top', look['top'], lambda p, n: max(.02, 1 - smooth_(.6, 6.5, near(all_, p)))**1.4*look.get('lit', lambda *_: 1)(land, p))
        if kind == 'floor' and callable(more[0]): more[0](land, F, all_)
        elif kind == 'floor': paint(land, sheet(F, .9), 'cave_floor', more[0], lambda p, n: trod(land, all_, p))
def trod(land, all_, p):
    """The ground's shade: dark at the foot of a wall, lightest where one walks, far from it, with slow drifts that never repeat (they go on over the seams)."""
    if not hasattr(land, 'at'): S = json.load(open(ROOT + '/extracted/game/scenes.json', encoding='utf8'))['scenes']; a = next((m['at'] for z in S.values() for m in z['models'] if m['mesh'] == land.name), (0, 0, 0)); land.at = V((a[0], -a[2], 0))
    d = near(all_, p, .7); q = p + land.at; drift = noise.noise(V((q.x*.21, q.y*.21, 3))) + .5*noise.noise(V((q.x*.5, q.y*.5, 8))); return .60 + .38*smooth_(0, 1.5, d) + .07*smooth_(1.2, 2.6, d + drift*.9) + .035*drift
def strip_(p, t, r, h):
    """A thin crooked line upward: fire deep in a crack."""
    bm = bmesh.new(); rows = [(bm.verts.new(p + t*(x - w) + V((0, 0, z))), bm.verts.new(p + t*(x + w) + V((0, 0, z)))) for z, w, x in ((.04, .022, 0), (h*.35, .042, r.uniform(-.04, .04)), (h*.7, .030, r.uniform(-.04, .04)), (h, .005, 0))]
    for a, b in zip(rows, rows[1:]): bm.faces.new((a[0], a[1], b[1], b[0]))
    return bm
def crags_(look):
    """Big rocks at the cave's rim that were torn sheets: closed, dark, three hewn columns each, standing on the rock."""
    def rule(land, slot, F):
        r = land.r
        for g, lo, hi in groups(F, .05):
            w, d = hi.x - lo.x, hi.y - lo.y; n = max(1, min(4, round(max(w, d)/1.6)))
            for i in range(n):
                k = (i + .5)/n; c = V((lo.x + w*(k if w > d else .5), lo.y + d*(.5 if w > d else k), lo.z - .3)); R = max(.5, min(1.3, max(w, d)/n*.62)); h = min(hi.z - lo.z, 2.2)*r.uniform(.4, 1) + .3; turn = r.uniform(0, 6); P = [c + V((math.cos(a)*R*q*r.uniform(.85, 1.1), math.sin(a)*R*q*r.uniform(.8, 1), h*z)) for z, q in ((0, 1), (.72, .9), (1, .66)) for a in (2*math.pi*(j + r.uniform(-.22, .22))/5 + turn for j in range(5))]; P = [q_ + V((0, 0, r.uniform(-.16, .1)*h)) for q_ in P]; bm, line = body(P, .05); paint(land, bm, 'cave_wall', look['wall'], lambda p, N: .30 + .26*smooth_(0, h, p.z - c.z), line)
    return rule
def dark(c='0b0d10', up=0):
    """The darkness around: one quiet surface."""
    return lambda land, slot, F: land.faces(F, 'flat__' + c, up=up)
def fade(mat, tone_=1.0, step=.5, night='0b0d10'):
    """A surface whose old picture runs from one colour to another (foot of a wall into the dark): the run is kept, in the corners' colours."""
    def rule(land, slot, F):
        a = pixels(slot); h, w = a.shape[:2]; lin = np.where(a[..., :3] <= 10, a[..., :3]/255/12.92, ((a[..., :3]/255 + .055)/1.055)**2.4); k = 4; small = lin[:h//k*k, :w//k*k].reshape(h//k, k, w//k, k, 3).mean((1, 3)); H, W = small.shape[:2]; paint = plain(mat); N = np.array(linear(night))
        for f in F:
            n = f.n; L = max((f.p[i] - f.p[i-1]).length for i in range(len(f.p))); bm = bmesh.new(); u = bm.loops.layers.uv.new('u'); vs = [bm.verts.new(p) for p in f.p]; bm.faces.new(vs)
            for _ in range(7):
                long = [e for e in bm.edges if e.calc_length() > step*1.5]
                if not long: break
                bmesh.ops.subdivide_edges(bm, edges=long, cuts=1, use_grid_fill=True); bmesh.ops.triangulate(bm, faces=[g for g in bm.faces if len(g.verts) > 4])
            o = f.at(0, 0); U, Q = f.at(1, 0) - o, f.at(0, 1) - o; G = np.array([[U.dot(U), U.dot(Q)], [U.dot(Q), Q.dot(Q)]])
            if abs(np.linalg.det(G)) < 1e-9: bm.free(); land.faces([f], mat); continue
            I = np.linalg.inv(G); cols = []
            for v in bm.verts:
                d = v.co - o; s, t = I @ np.array([d.dot(U), d.dot(Q)]); x, y = s % 1*W - .5, t % 1*H - .5; x0, y0 = math.floor(x), math.floor(y); fx, fy = x - x0, y - y0; c = sum(small[(y0+j) % H, (x0+i) % W]*(fx if i else 1 - fx)*(fy if j else 1 - fy) for i in (0, 1) for j in (0, 1)); cols.append(np.clip(np.maximum(c*tone_, N)/paint, 0, 1))
            at0 = len(land.m.bm.verts); land.m.add(bm, mat)
            for i, c in enumerate(cols): own(land, at0 + i, c)
    return rule

# ---- bodies
def solid(mat, bevel=.02, own_=True, thick=0):
    """The old faces as closed bodies with rounded edges, in one calm surface; own_: tinted with the picture's mean colour."""
    def rule(land, slot, F):
        c = tinted(mat, srgb(mean(slot))) if own_ and '__' not in mat else mat; bm = bmesh.new()
        for f in F:
            try: bm.faces.new([bm.verts.new(p) for p in f.p])
            except ValueError: pass
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.004); bmesh.ops.dissolve_limit(bm, angle_limit=.02, verts=bm.verts, edges=bm.edges)
        if thick: bm.normal_update(); bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=thick)
        land.m.add(bm, c, bevel=bevel)
    return rule
def round_(mat, grow=1, collar=None):
    """Pipes: the corners of their old prisms become a true round."""
    def rule(land, slot, F):
        bm = bmesh.new()
        for f in F:
            try: bm.faces.new([bm.verts.new(p) for p in f.p])
            except ValueError: pass
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.01); bm.normal_update(); long = [e for e in bm.edges if len(e.link_faces) == 2 and .3 < e.calc_face_angle(0) < 1.2]
        if long: bmesh.ops.bevel(bm, geom=long, offset=.06, offset_type='OFFSET', segments=2, profile=.5, affect='EDGES', clamp_overlap=True)
        land.m.add(bm, tinted(mat, srgb(mean(slot))) if '__' not in mat else mat)
    return rule
def slopes(F):
    """Slanting faces that belong together: (faces, direction upward (flat), corners' ranges along and across, heights)."""
    D = {}
    for f in F:
        if .25 < f.n.z < .985 and max(q := [p.x*-f.n.y + p.y*f.n.x for p in f.p]) - min(q) > .3*math.hypot(f.n.x, f.n.y): d = V((-f.n.x, -f.n.y, 0)).normalized(); D.setdefault((round(d.x, 1), round(d.y, 1)), (d, []))[1].append(f)
    for d, G in D.values():
        for g, lo, hi in groups(G, .06):
            s = V((-d.y, d.x, 0)); P = [p for f in g for p in f.p]; a, b = [p.dot(d) for p in P], [p.dot(s) for p in P]; yield g, d, s, min(a), max(a), min(b), max(b), lo.z, hi.z
def steps(mat, nose=None, rise=.17, side=None, over=.03, thick=.0):
    """Slopes that were painted as stairs become stairs; everything else of the picture a solid body. The walking height stays within half a step."""
    def rule(land, slot, F):
        c = mat if '__' in mat or mat.startswith('flat') else tinted(mat, srgb(mean(slot))); done = []
        for g, d, s, a0, a1, b0, b1, z0, z1 in slopes(F):
            if z1 - z0 < .12: continue
            n = max(1, round((z1 - z0)/rise)); w = (a1 - a0)/n; done += g; M = Matrix(((s.x, d.x, 0, 0), (s.y, d.y, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))); turn = M.determinant() < 0; X = (b0, b1); m = land.m
            if turn: M = Matrix(((-s.x, d.x, 0, 0), (-s.y, d.y, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))); X = (-b1, -b0)
            for i in range(n):
                z = z0 + (z1 - z0)*(i + .5)/n + .02; m.box((X[0], a0 + i*w - over, min(z0, z - rise*1.6) - .05), (X[1], a0 + (i + 1)*w + .06, z), c, .022, M=M)
                if nose: m.box((X[0] + .01, a0 + i*w - over - .012, z - .055), (X[1] - .01, a0 + i*w + .075, z + .010), nose, .014, M=M)
        rest = [f for f in F if f not in done and f.area > .01]
        if rest: solid(mat if mat in SETS else c, .015, mat in SETS)(land, slot, rest)
    return rule
def anew(rule, gap=.12):
    """rule(land, faces, low, high) for each thing that stands by itself."""
    def r(land, slot, F):
        for g, lo, hi in groups(F, gap): rule(land, g, lo, hi)
    return r

# ---- caves
def hole(c):
    """What is seen through a cave's mouth."""
    def rule(land, slot, F): land.faces(F, 'flat__' + c)
    return rule
def daylight(land, slot, F):
    """The way out: pale sky in the mouth."""
    land.faces([f for f in F if f.n.z < .6], 'flat__b4c0c2'); sill(land, F)
def sill(land, F):
    """The ground in a mouth goes on as the floor before it."""
    L = [x for x in land.cave if x[0] == 'floor'] if hasattr(land, 'cave') else []; look = L[0] if L else ('floor', GREEN if 'd29' not in str(list(land.S)) else EARTH, None, None); gather(land, 'floor', look[1], sunk_([f for f in F if f.n.z >= .6]), look[3] or look[1]['floor'])
def sunk_(F):
    """The picture lay a hand above the floor: now it ends just under it, so that no edge shows."""
    low = lambda z: round(z - .115) - .01 if abs(z - .115 - round(z - .115)) < .07 else z - .115
    return [Face([V((p.x, p.y, low(p.z))) for p in f.p], f.uv, f.c) for f in F]
def wall_(land, slot, F):
    """The mine's walls; its flat tops are the darkness above."""
    top = [f for f in F if f.n.z > .97 and max(max(c[:3]) for c in f.c) < .12]; gather(land, 'top', EARTH, top); gather(land, 'rock', EARTH, [f for f in F if f not in top])
def mouth(look=None):
    """The mouth's frame: two hewn pillars and a lintel of closed stones."""
    def rule(land, slot, F):
        k_ = look or GREEN; r = land.r
        for g, lo, hi in groups(F, .3):
            n = sum((f.n*f.area for f in g), V()); n.z = 0; n = n.normalized() if n.length > .01 else V((0, -1, 0)); n = V((round(n.x), round(n.y), 0)).normalized() if max(abs(n.x), abs(n.y)) > .8 else n; s = V((-n.y, n.x, 0)); P = [p for f in g for p in f.p]; b = [p.dot(s) for p in P]; mid, w = (min(b) + max(b))/2, (max(b) - min(b))/2; a = [p.dot(n) for p in P]; f0 = max(a) - .55; h = hi.z - lo.z; o = s*mid + n*f0 + V((0, 0, lo.z))
            bm, line = body([o + s*x + n*y + V((0, 0, z)) for x in (-w*.95, w*.95) for y, z in ((.05, h*.95), (.05, h*1.12), (-2.1, h*.95), (-2.0, h*1.18))], .05); paint(land, bm, 'cave_wall', k_['wall'], lambda p, N: .66, line, up='cave_top')      # the rock over the way out
            for x0, x1, z0, z1 in ((-w, -w*.66, -.1, h*.55), (-w*.96, -w*.62, h*.5, h*.9), (w*.66, w, -.1, h*.6), (w*.62, w*.94, h*.55, h*.9), (-w*.92, w*.06, h*.84, h*1.16), (w*.0, w*.9, h*.84, h*1.10)):
                e = r.uniform(.05, .1); q = [o + s*(x + (e if k else 0)*(1 if x == x0 else -1)) + n*y + V((0, 0, z + r.uniform(-.04, .04))) for x in (x0, x1) for z in (z0, z1) for k, y in ((1, .30 + r.uniform(-.06, .06)), (0, .12), (0, -.45))]; bm, line = body(q, .05); tone = r.uniform(.95, 1.12); paint(land, bm, 'cave_wall', k_['wall'], lambda p, N: tone*(.92 if N.z > .7 else .58 + .5*smooth_(0, h, p.z - lo.z)), line)
    return rule
def pebbles(land, slot, F):
    """The flat stones painted on the floor."""
    c = srgb(mean(slot))
    for f, i, j, p in cells(F):
        s = (f.at(i + 1, j) - f.at(i, j)).length; r = land.r
        stone(land.m, (p.x, p.y, p.z - .13), s*.30, tinted('rock_grey', rp.tone(c, 1.05)), r.randint(1, 90), .42, r.uniform(0, 6)); stone(land.m, (p.x + s*r.uniform(-.4, .4), p.y - s*.34, p.z - .13), s*.13, tinted('rock_grey', c), r.randint(1, 90), .6, r.uniform(0, 6))
def patch(up=.0, k=.93):
    """A darker, trodden place: a low rounded sheet that hardly rises."""
    def rule(land, slot, F):
        c = srgb(mean(slot))
        for f, i, j, p in cells(F):
            s = (f.at(i + 1, j) - f.at(i, j)).length; r = land.r; ph = r.uniform(0, 6); P = [(p.x + math.cos(t)*s*.36*(1 + .16*math.sin(3*t + ph) + .08*math.sin(5*t)), p.y + math.sin(t)*s*.30*(1 + .14*math.cos(2*t + ph))) for t in (2*math.pi*q/28 for q in range(28))]; z = min(q.z for q in f.p) - .12
            rp.slab(land.m, P, z - .05, z + .018, tinted('dirt_path', rp.tone(c, k)), .015); rp.slab(land.m, rp.grow(P, -s*.07), z - .05, z + .028, tinted('dirt_path', rp.tone(c, k*1.06)), .01)
    return rule
def moss(land, slot, F):
    for f, i, j, p in cells(F):
        for k in range(9): a = land.r.uniform(0, 6.3); d = land.r.uniform(0, .36); land.m.ball((p.x + math.cos(a)*d, p.y + math.sin(a)*d, p.z + .05), land.r.uniform(.10, .2), 'flat__' + land.r.choice(('4c9058', '5aa064', '3f7f50')), (1, 1, .45), n=2, rough=.2, seed=k)
def sprout(land, slot, F):
    for f, i, j, p in cells(F): land.put('hd_tuft_' + land.r.choice('abc'), (p.x, p.y, p.z - .13), land.r.uniform(0, 360), 1.5)
def pool(land, slot, F): land.faces(F, 'water')

# ---- the mine
def rails(kind):
    """Sleepers and two rails with a head, along the track the old picture shows. straight, broken: 2 wide, 4 long; bend: a quarter round its lower right corner; fork: bend and straight."""
    IRON, SHINE = 'metal_painted__6c665f', 'metal_painted__a59c90'; WOOD = ('planks__6a4c34', 'planks__745439', 'planks__5e4430')
    def rule(land, slot, F):
        m, r = land.m, land.r
        for f, i, j, p in ([(f, 0, 0, 0) for f in F] if kind in ('straight', 'broken') else cells(F)):      # straight track runs as far as its strip, not in whole pictures
            o = f.at(i, j); U, W = f.at(i + 1, j) - o, f.at(i, j + 1) - o; o = o - V((0, 0, .115)); up = V((0, 0, 1)); w = U.length
            if kind in ('straight', 'broken'):      # some strips' pictures lie askew
                snap = lambda d: V((d.x, 0, 0)) if abs(d.x) > abs(d.y) else V((0, d.y, 0)); a = [q[0] for q in f.uv]; b = [q[1] for q in f.uv]; U, W = snap(U), snap(W); c = sum((V((min(p.x for p in f.p), min(p.y for p in f.p), 0)), V((max(p.x for p in f.p), max(p.y for p in f.p), 0))), V())/2; o = V((c.x, c.y, o.z)) - U*(min(a) + max(a))/2 - W*(min(b) + max(b))/2; w = U.length
            def line(pts, tie=.5, gone=0):
                """pts: the track's middle, evenly spaced points with the direction across."""
                L = 0; last = -9
                for (a, sa), (b, sb) in zip(pts, pts[1:]):
                    for s in (-1, 1):
                        if gone and r.random() < gone*.6: continue
                        a2, b2 = a + sa*s*w*.27, b + sb*s*w*.27; e = (b2 - a2); T = Matrix.Translation(a2) @ Matrix.Rotation(math.atan2(e.y, e.x), 4, 'Z'); m.box((-.012, -.035, .05), (e.length + .012, .035, .085), IRON, .008, M=T); m.box((-.012, -.018, .085), (e.length + .012, .018, .125), IRON, 0, M=T); m.box((-.012, -.034, .12), (e.length + .012, .034, .165), SHINE, .012, M=T)
                n = max(1, round(sum((q[0] - p_[0]).length for p_, q in zip(pts, pts[1:]))/tie)); N = len(pts) - 1
                for k in range(n):
                    if gone and r.random() < gone: continue
                    t = (k + .5)/n*N; q = min(N - 1, int(t)); a, sa = pts[q]; b, sb = pts[q+1]; c = a.lerp(b, t - q); s = (sa + sb).normalized(); T = Matrix.Translation(c) @ Matrix.Rotation(math.atan2(s.y, s.x) + r.uniform(-.03, .03)*(4 if gone else 1), 4, 'Z'); m.box((-w*.42, -.10, -.03), (w*.42, .10, .062), r.choice(WOOD), .02, M=T)
            su, sw = U.normalized(), W.normalized()
            if kind in ('straight', 'broken', 'fork'):
                if kind == 'fork': line([(o + U*.5 + W*t, su) for t in (0, .5, 1)], .5)
                else:
                    v = [q[1] for q in f.uv]; u0 = math.floor(min(q[0] for q in f.uv) + .05); v0, v1 = min(v), max(v); n = max(2, round((v1 - v0)*W.length))
                    for k in range(max(1, math.floor(max(q[0] for q in f.uv) - u0 + .2))): line([(o + U*(u0 + k + .5) + W*(v0 + (v1 - v0)*t/n), su) for t in range(n + 1)], .5, .38 if kind == 'broken' else 0)
            if kind in ('bend', 'fork'):      # from the lower edge's middle to the right edge's middle, round the lower right corner
                c = o + U; R = .5; line([(c - U*(R*math.cos(t)) + W*(R*math.sin(t)), (-su*math.cos(t) + sw*math.sin(t)).normalized()) for t in (math.pi/2*q/8 for q in range(9))], .5)
    return rule
def cart(land, g, lo, hi):
    """A mine cart: tub with slanting sides and an iron rim, chassis, four wheels, a heap of ore."""
    x, y = (lo.x + hi.x)/2, (lo.y + hi.y)/2; turn = 0 if hi.x - lo.x > hi.y - lo.y else 90; L, W = max(hi.x - lo.x, hi.y - lo.y), min(hi.x - lo.x, hi.y - lo.y); H = hi.z - lo.z; m = rp.On(land.m, rp.place(x, y, lo.z - .02, turn)); body, rim, iron = 'planks__7c6a34', 'metal_painted__8c8478', 'metal_painted__4c4844'; l, w = L/2, W/2
    for s in (-1, 1):
        m.prism([(-l*.78, .36), (l*.78, .36), (l*.98, H - .06), (-l*.98, H - .06)], s*w*.70 - .035, s*w*.70 + .035, body, .015); m.box((-l*.80, s*w*.50 - .05, .22), (l*.80, s*w*.50 + .05, .36), iron, .015)
        for q in (-.55, 0, .55): m.box((l*q - .04, s*(w*.70 + .05) - .02, .36), (l*q + .04, s*(w*.70 + .05) + .02, H - .05), iron, .01)
        for q in (-.5, .5): m.cyl((l*q, s*w*.56 - .05, .17), (l*q, s*w*.56 + .05, .17), .17, iron, 20, .015); m.cyl((l*q, s*w*.56 + s*.05, .17), (l*q, s*w*.56 + s*.08, .17), .07, rim, 14, .01)
        m.box((-l, s*w*.72 - .06, H - .09), (l, s*w*.72 + .06, H), rim, .02)
    for s in (-1, 1): m.prism([(-w*.70, .36), (w*.70, .36), (w*.70, H - .06), (-w*.70, H - .06)], s*l*.88 - .035, s*l*.88 + .035, body, .015, axis='x'); m.box((s*l*.95 - .06, -w*.76, H - .09), (s*l*.95 + .06, w*.76, H), rim, .02); m.box((s*l*1.02 - .08, -.09, .24), (s*l*1.02 + .08, .09, .34), iron, .02)
    m.box((-l*.80, -w*.66, .34), (l*.80, w*.66, .42), iron, 0)
    for k in range(16): a = land.r.uniform(-.72, .72), land.r.uniform(-.5, .5); m.ball((l*a[0], w*a[1], H - .16 + .10*(1 - abs(a[0]))), land.r.uniform(.12, .2), tinted('rock_grey', land.r.choice(('6a5648', '7c6654', '584a42'))), (1, 1, .85), n=2, rough=.3, seed=k)

# ---- the sewers
def wall_top(c): return lambda land, slot, F: land.faces(F, 'flat__' + c)
def concrete(c='a2a69c'):
    """Walls of cast panels: the painted panels, a plinth below and a rounded coping; the black lids over the masonry are its dark top."""
    def rule(land, slot, F):
        L = light_(F); top = [f for f in F if f.n.z > .7]; side = [f for f in F if f.n.z <= .7]
        if side: land.faces(side, painted(slot) or tinted('plaster', srgb(mean(slot))), True)
        if top: land.faces(top, 'flat__23272a')
        for f in side:
            if abs(f.n.z) > .2: continue
            z0, z1 = min(p.z for p in f.p), max(p.z for p in f.p)
            if z1 - z0 < .8: continue
            d = V((-f.n.y, f.n.x, 0)).normalized(); s = [p.dot(d) for p in f.p]; b = f.p[0] - d*f.p[0].dot(d); a, e = b + d*min(s), b + d*max(s)
            if (e - a).length < .1: continue
            M = Matrix.Translation((a.x, a.y, 0)) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, 'Z'); n = (e - a).length; land.m.box((-.05, -.07, z1 - .10), (n + .05, .22, z1 + .045), tinted('plaster', rp.tone(c, .92)), .035, M=M)
            if z0 > -.3: land.m.box((-.02, -.05, z0 - .02), (n + .02, .05, z0 + .20), tinted('plaster', rp.tone(c, .70)), .03, M=M)
    return rule
def light_(F): W = sum(f.area for f in F) or 1; return sum(sum(max(c[:3]) for c in f.c)/len(f.c)*f.area for f in F)/W
def water_(c='water'): return lambda land, slot, F: land.faces([f for f in F if f.n.z > .5], c)
def tube_light(land, g, lo, hi):
    """A caged lamp: base, warm tube, wire."""
    big = max(range(3), key=lambda i: hi[i] - lo[i]); m = land.m; m.box(lo - V((.02,)*3), hi + V((.02,)*3) if big == 2 else V((hi.x + .02, hi.y + .02, hi.z)), 'metal_painted__5c6460', .02); f = max((f for f in g if abs(f.n.z) < .3), key=lambda f: f.area, default=g[0]); n = f.n; s = V((-n.y, n.x, 0)); c = f.middle; P = [p.dot(s) for p in f.p]; w = max(.05, (max(P) - min(P))/2 - .05); h = (hi.z - lo.z)/2 - .06
    m.cyl(c + n*.05 - s*w, c + n*.05 + s*w, max(.05, h*.55), 'flat__f0ead2', 14, .03)
    for q in (-.6, -.2, .2, .6): m.tube([c + s*w*q + n*(.02 + .09*math.sin(t)) + V((0, 0, h*math.cos(t))) for t in (math.pi*k/6 for k in range(7))], .010, 'metal_painted__4a504c', 6)
def outlet(land, g, lo, hi):
    """A round grating in the wall."""
    f = max(g, key=lambda f: f.area); n, c = f.n, f.middle; s = V((-n.y, n.x, 0)); R = (hi.z - lo.z)/2*.92; m = land.m; ring = [c + s*R*math.cos(t) + V((0, 0, R*math.sin(t))) + n*.04 for t in (2*math.pi*k/28 for k in range(29))]; m.tube(ring, R*.13, 'metal_painted__4c5648', 10); m.cyl(c + n*.005, c + n*.02, R, 'flat__14181a', 28, 0)
    for k in (-.6, -.2, .2, .6): q = math.sqrt(1 - k*k)*R; m.cyl(c + s*k*R + n*.05 - V((0, 0, q)), c + s*k*R + n*.05 + V((0, 0, q)), R*.055, 'metal_painted__5c6654', 8, 0)
def drain(land, g, lo, hi):
    """A pipe's end that sticks out of the wall, with a dark run below."""
    f = max(g, key=lambda f: f.area); n = f.n; s = V((-n.y, n.x, 0)); w = max(p.dot(s) for p in f.p) - min(p.dot(s) for p in f.p); c = V((f.middle.x, f.middle.y, hi.z - w*.36)); R = w*.34; m = land.m; m.lathe([(R*.72, 0), (R*.72, .02), (R*.74, .26), (R*1.0, .26), (R*1.02, .12), (R*1.25, .10), (R*1.25, 0)], (0, 0, 0), 'metal_painted__525a52', 24, M=Matrix.Translation(c) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4()); m.cyl(c + n*.01, c + n*.03, R*.8, 'flat__101416', 20, 0)
def vent(land, g, lo, hi):
    f = max(g, key=lambda f: f.area); n = f.n; s = V((-n.y, n.x, 0)); P = [p.dot(s) for p in f.p]; w, h = max(P) - min(P), hi.z - lo.z; m = rp.On(land.m, Matrix.Translation(f.middle) @ Matrix.Rotation(math.atan2(s.y, s.x), 4, 'Z')); rp.frame(m, (-w/2 + .06, -h/2 + .06), (w/2 - .06, h/2 - .06), 0, .06, 'metal_painted__7c827c', .07); m.box((-w/2 + .08, -.01, -h/2 + .08), (w/2 - .08, 0, h/2 - .08), 'flat__14181a', 0)
    for k in range(5): z = -h/2 + .13 + k*(h - .26)/4; m.box((-w/2 + .09, -.055, z - .012), (w/2 - .09, -.012, z + .035), 'metal_painted__666c66', .008)
def valve(land, g, lo, hi):
    """A red hand wheel on its spindle."""
    f = max(g, key=lambda f: f.area); n, c = f.n, f.middle; s = n.cross(V((0, 0, 1))).normalized(); u = s.cross(n); R = (hi.z - lo.z)/2*.86; m = land.m; m.tube([c + n*.05 + s*R*math.cos(t) + u*R*math.sin(t) for t in (2*math.pi*k/28 for k in range(29))], R*.11, 'metal_painted__b0483e', 10); m.cyl(c - n*.25, c + n*.08, R*.13, 'metal_painted__6a6e6c', 12, .01); m.cyl(c + n*.02, c + n*.10, R*.24, 'metal_painted__9c4038', 16, .02)
    for k in range(4): t = math.pi/4 + k*math.pi/2; m.cyl(c + n*.05, c + n*.05 + (s*math.cos(t) + u*math.sin(t))*R, R*.07, 'metal_painted__b0483e', 8, 0)
def machine(land, slot, F):
    """Steel cabinets: a rounded body, a door frame, a small dark window and slots on every large side."""
    c = srgb(mean(slot)); solid('metal_painted', .03)(land, slot, F)
    for f in F:
        if abs(f.n.z) > .2 or f.area < .35: continue
        n = f.n; s = V((-n.y, n.x, 0)); P = [p.dot(s) for p in f.p]; w, h = max(P) - min(P), max(p.z for p in f.p) - min(p.z for p in f.p)
        if min(w, h) < .5: continue
        m = rp.On(land.m, Matrix.Translation(f.middle) @ Matrix.Rotation(math.atan2(s.y, s.x), 4, 'Z')); k = max(1, round(w/1.1)); e = w/k
        for i in range(k):
            a, b = -w/2 + i*e + .07, -w/2 + (i + 1)*e - .07; m.box((a, -.025, -h/2 + .10), (b, .01, h/2 - .08), 'metal_painted__' + rp.tone(c, 1.12), .018); m.box((a + .10, -.045, h*.16), (b - .10, 0, h*.36), 'metal_painted__' + rp.tone(c, .8), .015); m.box((a + .13, -.052, h*.19), (b - .13, 0, h*.33), 'flat__24302e', .008); m.box((b - .10, -.06, -h*.08), (b - .07, 0, h*.08), 'metal_painted__4c5250', .008)
            for q in range(4): m.box((a + .12, -.034, -h*.38 + q*.06), (b - .16, 0, -h*.38 + q*.06 + .025), 'flat__2c3032', .004)
def hand_rail(c='b0a048', high=None):
    """Pipes on posts with a kerb."""
    def rule(land, slot, F):
        m = land.m
        for a, b, h in lines([f for f in F if abs(f.n.z) < .3]) or []:
            n = max(1, round((b - a).length/1.5)); up = V((0, 0, 1)); col = 'metal_painted__' + c
            for i in range(n + 1): p = a.lerp(b, i/n); m.cyl(p, p + up*(h - .03), .038, col, 10, 0); m.cyl(p, p + up*.05, .075, 'metal_painted__' + rp.tone(c, .75), 12, .01)
            for z in (h - .04, h*.52): m.cyl(a + up*z, b + up*z, .040 if z > h*.8 else .028, col, 10, .01)
    return rule

G, E_ = GREEN, EARTH
RULES = [
    # caves
    (r'd0gake_00[12]b?|d0mizu_gake|d0yuka_002', rock_(G)), (r'd0iwa_01', crags_(G)), (r'd0gake_heri', top_(G)), (r'd0gake_kai', dark('0b0d10')),
    (r'd0yuka_001', floor_(G)), (r'd0yuka_op1', drop), (r'd0yuka_op2', pebbles), (r'd0koke01', moss), (r'd0kusa01', sprout), (r'd0sizuku|d0_miz2|d0_mizgiwa', drop), (r'd0_miz', pool),
    (r'd0kaidan_01', steps('planks', 'planks__94805c')), (r'd0dan_001', steps('dirt_path')), (r'd0ana_001b?', mouth()), (r'd0ana_002', hole('0e1014')), (r'd0ana_002b', daylight),
    # the mine
    (r'd29cliff', wall_), (r'd29cliffue|d29gake_002', rock_(E_)), (r'd29gake_kai', dark()), (r'd29bedrock', floor_(E_)), (r'd29ana2', hole('14100e')), (r'd29anab2?', daylight),
    (r'd29sen', rails('straight')), (r'd29sen_k', rails('broken')), (r'd29sen_m', rails('bend')), (r'd29sen_m2', rails('fork')), (r'd29torok', anew(cart, .3)), (r'd29wood1', solid('planks', .03)), (r'd29wood2|d29cave02|d29satirs3', solid('planks', .025)), (r'd29satirs', steps('planks', 'planks__b89860')),
    # the sewers
    (r'17kabe00', concrete()), (r'17kabe03', concrete('8a5a48')), (r'17kabe0[12]', fade('plaster__ffffff', 1.5)), (r'17miti01', fade('17miti00', 1.0)), (r'17suiro(01)?', fade('plaster__ffffff', 1.3)), (r'17simi0[0-3]|17sizuku0[01]|17hokori', drop),
    (r'17water01', lambda l, s, F: water_('water__2c4a54')(l, s, F) if s.endswith('g') else None), (r'17water02', drop), (r'17suimen0[01]', water_('water__2c4a54')), (r'17light', anew(tube_light)), (r'17hole', anew(outlet)), (r'17dakuto', anew(vent)), (r'17dakuto2', anew(drain)), (r'17balb', anew(valve, .02)),
    (r'17machine[23]?', machine), (r'17palp1?', round_('metal_painted')), (r'17coad', solid('metal_painted', .02)), (r'17wood', solid('planks', .02)), (r'17saku', hand_rail()), (r'17kaidan00', steps('plaster', 'plaster__b8bcae'))]
