"""Rules for the Gyms: Virbank (in20), Castelia (c03_gym), Nimbasa (c4g), Driftveil's mine (in27).
Their pictures are grey or white and get their colour from the corners of the faces, so here relief() is followed by lit_like(): the old corner colours come back, softly.
Neon glows (HD_lamp), veils and light cones are see-through (HD_clear, HD_beam; how much is the vertex colour's alpha)."""
from terrain import *
from land_relief import *

def corner(c): c = [float(x) for x in c[:3]]; return V(c)/255 if max(c) > 1.001 else V(c)
def black(f): return max(max(corner(c)) for c in f.c) < .02
def lit_like(land, base, F, dim=.75, alpha=None):
    """What was made since vertex number base takes the colours of the old faces F. dim: how much of their darkness (1 = all). alpha: how solid it is (see-through materials), or a function of the place."""
    T, C, P = [], [], []
    for f in F:
        for i in range(1, len(f.p) - 1): T.append((len(P), len(P) + 1, len(P) + 2)); P += [f.p[0], f.p[i], f.p[i+1]]; C.append([corner(f.c[k]) for k in (0, i, i+1)])
    tree = BVHTree.FromPolygons(P, T); m = land.m; m.bm.verts.ensure_lookup_table()
    for i in range(base, len(m.bm.verts)):
        v = m.bm.verts[i]; q, _, t, _ = tree.find_nearest(v.co)
        if alpha is not None: v[m.sway] = alpha(v.co) if callable(alpha) else alpha
        if t is None: continue
        a, b, c = [P[k] for k in T[t]]; u, w, q = b - a, c - a, q - a; uu, ww, uw = u.dot(u), w.dot(w), u.dot(w); d = uu*ww - uw*uw
        if d < 1e-12: continue
        s = (ww*q.dot(u) - uw*q.dot(w))/d; r = (uu*q.dot(w) - uw*q.dot(u))/d; k = C[t][0]*max(0, 1 - s - r) + C[t][1]*max(0, s) + C[t][2]*max(0, r); top = max(k); k = k*(top**(dim - 1)) if top > 1e-4 else V((0, 0, 0))
        n, own = m.bent.get(i, (None, (1, 1, 1))); m.bent[i] = (n, (own[0]*k.x, own[1]*k.y, ((own[2]*.96 + .034)*k.z - .034)/.96))
LID = 'flat__030406'
def measure(land, slot, F, depth=.05, merge=6, **k):
    """land_relief's way for what has no rule, but it stands out of the old face instead of sinking in: no gaps at a wall's foot, and finer."""
    if painted(slot): return land.faces(F, painted(slot), True)
    share = (pixels(slot)[..., 3] > 110).mean(); lying = sum(f.area for f in F if abs(f.n.z) > .8)/max(1e-9, sum(f.area for f in F))
    if share < .06: return
    if lying > .7: relief(land, slot, F, **(dict(depth=.014, merge=min(merge, 4), calm=.12, thick=.03, up=.014, soft=share < .8) | k))
    else:
        wide = [f for f in F if f.area > .3*max((p - q).length for p in f.p for q in f.p)]      # threads and bars need none
        if wide and share > .95 and not k.get('flat'): land.faces(wide, LID)      # behind the plates: no sky between a wall and its lid
        relief(land, slot, F, **(dict(depth=depth, merge=merge, up=depth, solid=.06 if share < .62 else 0) | k))
def old(dim=.75, alpha=None, bright=1, lids=True, **k):
    """relief in the old corners' colours; the black lids over the outside stay black."""
    def go(land, slot, F):
        L = [f for f in F if black(f)]; F = [f for f in F if not black(f)]
        if L and lids: land.faces(L, LID)
        if not F: return
        base = len(land.m.bm.verts); measure(land, slot, F, **k); lit_like(land, base, F, dim, alpha)
        for i in range(base, len(land.m.bm.verts)) if bright != 1 else (): n, c = land.m.bent.get(i, (None, (1, 1, 1))); land.m.bent[i] = (n, (c[0]*bright, c[1]*bright, ((c[2]*.96 + .034)*bright - .034)/.96))
    return go
neon = lambda **k: old(.9, 1, .62, **(dict(mat='lamp__ffffff', depth=.03, merge=5) | k))      # it glows and is lit as well: darker, or it burns out to white
veil = lambda much=.8, mat='clear__ffffff', **k: old(.9, much, lids=False, **(dict(mat=mat, flat=True, up=.01, soft=True, merge=14) | k))

def hue(F): c = sum((corner(q) for f in F for q in f.c), V((0, 0, 0))); return c/max(max(c), 1e-6)
def hexa(c): return '%02x%02x%02x' % tuple(int(round(max(0, min(1, x*12.92 if x <= .0031308 else 1.055*x**(1/2.4) - .055))*255)) for x in c)
def bulbs(land, slot, F):
    """The stage's lights: each a housing with a rim, a glowing lens and a halo."""
    m = land.m
    for g, lo, hi in groups(F, .02):
        for f in ([f for f in g if len(f.p) == 4] or g):
            c = f.middle; n = f.n; r = min((f.p[1] - f.p[0]).length, (f.p[2] - f.p[1]).length)*.26; h = hue([f]); T = Matrix.Translation(c) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4(); k = hexa(h)
            for prof, mat in (([(r*.7, -r*1.1), (r*.95, -r*.9), (r*1.1, -.02), (r*1.1, .05), (r*.92, .05), (r*.88, .0)], 'metal_painted__3a3d46'), ([(r*.9, .01), (r*.6, .06), (0, .08)], 'lamp__' + k)): m.lathe(prof, (0, 0, 0), mat, 18, M=T)
            z = V((0, 0, .10)); star = [V((math.cos(t)*q, math.sin(t)*q, .10)) for i in range(48) for t, q in ((2*math.pi*i/48, r*(1.9 if i % 4 == 0 else 1.45 if i % 2 == 0 else 1.2)),)]
            for a, b in zip(star, star[1:] + star[:1]):
                bm = bmesh.new(); bm.faces.new([bm.verts.new(p) for p in (z, a, b)]); m.add(bm, 'beam__' + k, M=T, sway=lambda p: 1 if p.xy.length < r*.1 else 0)

# ---- the mine
def crag(land, slot, F):
    """Rocks; where the old corners are coloured they are crystals: six-sided, pointed, leaning out of a foot of stones."""
    m = land.m
    for g, lo, hi in groups([f for f in F if not black(f)], .04):
        size = hi - lo; mid = (lo + hi)/2; P = {}
        for f in g:
            for p, c in zip(f.p, f.c): P.setdefault(tuple(round(x, 2) for x in p), []).append(corner(c))
        top = max(P, key=lambda p: p[2]); c = sum(P[top], V((0, 0, 0)))/len(P[top]); green = c.y > c.x*1.25; r = random.Random(round(mid.x*7 + mid.y*13)); R = min(size.x, size.y)/2
        if R < .12: continue
        stone = tinted('rock_grey', '7d7064' if not green else '6e7470')
        if not green:
            bm = bmesh.new(); v = [bm.verts.new(p) for p in P]; q = bmesh.ops.convex_hull(bm, input=v) if len(v) > 3 else None
            if not q or not bm.faces: bm.free(); continue
            bmesh.ops.delete(bm, geom=list({e for e in q['geom_interior'] + q['geom_unused'] if isinstance(e, bmesh.types.BMVert)}), context='VERTS'); bmesh.ops.triangulate(bm, faces=bm.faces)
            for _ in range(4): bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > .28], cuts=1, use_grid_fill=True); bmesh.ops.triangulate(bm, faces=bm.faces)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update(); move = {v: v.normal*(.22*min(1, R)*(noise.voronoi(V((v.co.x*1.5, v.co.y*1.5, v.co.z*.8)) + mid)[0][0] - .34)) for v in bm.verts}
            for v, d in move.items(): v.co += d
            m.add(bm, stone)
            for i in range(4): t = r.uniform(0, 6.28); q = r.uniform(.12, .24); m.ball((mid.x + math.cos(t)*size.x*.46, mid.y + math.sin(t)*size.y*.46, lo.z + q*.4), q, stone, scale=(1, 1, .7), n=2, rough=.25, seed=r.randrange(999))
            continue
        peaks = []
        for p in sorted(P, key=lambda p: -p[2]):
            if p[2] > lo.z + size.z*.55 and all((V(p) - V(q)).xy.length > .34 for q in peaks): peaks.append(p)
        peaks = peaks[:6]; more = [(mid.x + math.cos(t)*size.x*.34, mid.y + math.sin(t)*size.y*.34, lo.z + size.z*r.uniform(.36, .55)) for t in (r.uniform(0, 6.28) for _ in range(4))]
        for i, p in enumerate(peaks + more):
            p = V(p); a = V((mid.x + (p.x - mid.x)*.55, mid.y + (p.y - mid.y)*.55, lo.z - .05)); d = p - a; L = d.length; w = min(.24, max(.08, L*.19)); T = Matrix.Translation(a) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(r.uniform(0, 1), 4, 'Z')
            m.lathe([(w*.72, 0), (w, L*.60), (w*.04, L*1.04), (0, L*1.04)], (0, 0, 0), ('glass__2fbf83', 'glass__49d79a', 'glass__25a878')[i % 3], 6, M=T, smooth=False)
        for i in range(9): t = 2*math.pi*i/9 + r.uniform(-.2, .2); q = max(.14, R*.34)*r.uniform(.8, 1.2); m.ball((mid.x + math.cos(t)*size.x*.38, mid.y + math.sin(t)*size.y*.38, lo.z + q*.35), q, stone, scale=(1, 1, .8), n=3, rough=.22, seed=r.randrange(999))
def pit_wall(land, slot, F):
    L = [f for f in F if black(f)]; rock(tinted('rock_grey', '6a5a4c'), 1.25)(land, slot, [f for f in F if not black(f)]); land.faces(L, LID)
def pipe(land, slot, F):
    """A pipe on the ground with a collar at every joint."""
    m = land.m; E = []
    for f in F:
        if f.n.z < .5: continue
        q = f.p if len(f.p) == 4 else None
        if not q: continue
        e = [(q[(i+1) % 4] - q[i]).length for i in range(4)]; i = 0 if e[0] + e[2] < e[1] + e[3] else 1; E.append(((q[i] + q[(i+1) % 4])/2, (q[(i+2) % 4] + q[(i+3) % 4])/2, (e[i] + e[i+2])/4))
    if not E: return old()(land, slot, F)
    for a, b, r in E:
        r = max(.12, min(r, .3)); z = V((0, 0, -r*.4)); a, b = a + z, b + z; m.cyl(a, b, r, 'metal_painted__8e939c', 14, .01); n = max(1, round((b - a).length/1.0))
        for i in range(n + 1): p = a.lerp(b, i/n); d = (b - a).normalized()*.05; m.cyl(p - d, p + d, r*1.18, 'metal_painted__b4bac4', 14, .015)

# ---- Burgh's threads
def strands(land, slot, F):
    """A veil of silk: thin threads over the old sheet along its picture's longer way, in its own colour, and the veil itself, hardly there."""
    m = land.m; G = [f for f in F if not black(f)]; base = len(m.bm.verts); land.faces(G, 'clear__ffffff'); lit_like(land, base, G, .9, .6)
    for f in F:
        if len(f.p) != 4 or black(f): continue
        a, b, c, d = f.p; h = hexa(V(round(x*5)/5 for x in hue([f])))
        if (b - a).length + (d - c).length < (c - b).length + (a - d).length: a, b, c, d = b, c, d, a
        n = min(8, max(2, round((d - a).length/.24)))
        for i in range(n):
            t = (i + .5)/n; p, q = a.lerp(d, t), b.lerp(c, t); w = (d - a).normalized()*.014
            if (q - p).length > .1:
                for u in (w, w.cross((q - p).normalized())): o = f.n*.015; m.quad([p + o - u, q + o - u, q + o + u, p + o + u], 'flat__' + h); m.quad([p + o + u, q + o + u, q + o - u, p + o - u], 'flat__' + h)
PAINT = {'07': 'f00878', '09': '10a8f0', '10': '98ec08', '11': 'fcf000'}
def pots(land, slot, F):
    """Paint pots: tin with a rolled rim, a handle, paint up to the brim that has run down on one side."""
    m = land.m; c = 'flat__' + PAINT[key(slot)[-2:]]
    for g, lo, hi in groups(F, .01):
        if hi.z - lo.z < .2: old(.9)(land, slot, g); continue
        R = min(hi.x - lo.x, hi.y - lo.y)/2; H = hi.z - lo.z; at = ((lo.x + hi.x)/2, (lo.y + hi.y)/2, lo.z); tin = 'metal_painted__b8bcc4'
        m.lathe([(R*.80, 0), (R*.84, .02), (R*.84, H*.90), (R*.92, H*.93), (R*.92, H*.99), (R*.80, H), (R*.76, H*.92)], at, tin, 24); m.lathe([(R*.79, H*.90), (R*.4, H*.935), (0, H*.94)], at, c, 24)
        for i in range(24):
            t = 2*math.pi*i/24; drop = H*(.12 + .22*max(0, math.sin(t*3 + at[0])) + .10*math.sin(t*5)); T = Matrix.Translation(at) @ Matrix.Rotation(t, 4, 'Z'); m.box((R*.80, -R*.13, H*.94 - max(.03, drop)), (R*.96, R*.13, H*1.015), c, .02, M=T)
def chairs(land, slot, F):
    """The office's chairs, and in the same picture the reddish spots of light on the carpet."""
    spot = lambda f: f.n.z > .9 and hue([f]).x > .9 and hue([f]).y < .35; L = [f for f in F if spot(f)]; m = land.m; old(.85)(land, slot, [f for f in F if not spot(f)])
    for g, lo, hi in groups(L, .02):
        c = (lo + hi)/2; m.lathe([(.60, -.19), (.60, -.135), (.57, -.13), (0, -.13)], c, 'flat__9c2c52', 32); m.lathe([(.44, -.13), (.43, -.122), (0, -.122)], c, 'flat__b23c64', 32)
METAL = dict(mat='metal_painted__ffffff')
RULES = [
    # Nimbasa: the stage and the coaster's hall
    (r'c4g_yuka0[13]', lambda l, s, F: (old(1, merge=3, **METAL) if 't304' in s else neon())(l, s, F)), (r'c4g_yuka02', lambda l, s, F: (old(1, merge=3, **METAL) if 't304' in s else neon(merge=7))(l, s, F)), (r'c4g_stage1|c4g_kaidan1', neon(depth=.03, merge=2, calm=.05)), (r'c4g_stage1[bc]|c4g_kabe0[12]', old(1, **METAL)), (r'c4g_light02', bulbs), (r'c4g_tenten', neon(flat=True)),
    (r'c4g_gata', old(.75, **METAL)), (r'c4g_tou01', old(1, solid=.14, depth=.04, **METAL)), (r'c4g_saku01', old(1, solid=.08, depth=.03, **METAL)), (r'c4g_\w+', old()),
    # Driftveil
    (r'in27gake[12]', pit_wall), (r'in27iwa[12]', crag), (r'in27pip1', pipe), (r'in27lift_a1', neon(depth=.02)), (r'in27_cs_tv\d', neon(flat=True, up=.01)), (r'in27_csl01', veil(.5, 'beam__ffffff')), (r'in27_cs01b?|in27cs_gm', old(.8, merge=2.5, calm=.05, **METAL)), (r'in27_(rft|cs)\w+|in27(dori1|of0[12]|vc_b1|turu1)|in27_saku01', old(.95, merge=4, **METAL)), (r'in27_sou04', old(.8, soft=True)), (r'in27y_isu01', chairs), (r'in27yuka002', old(.85, merge=9, least=14, tol=1.0)), (r'in27_\w+|in27\w+', old(.85)),
    # Castelia
    (r'c03_gym2_(07|09|10|11)', pots), (r'c03_gym0[49]|c03_gym2_05', veil(.75)), (r'c03_gym(08|15|2_02)', strands), (r'c03_gym(13|17|18)', neon(flat=True, up=.02, merge=12, least=14, tol=1.0)), (r'c03_gym2_01', old(.9, soft=True, flat=True, up=0, merge=12, least=24, calm=.6)), (r'c03_gym02', old(.9, merge=2.5, least=30, tol=1.2, calm=.05, depth=.03)), (r'c03_gym06', old(.9, least=16, tol=1.2)), (r'c03_gym(07|10)', old(.9, merge=5, least=16, tol=1.2, calm=.3, depth=.03)), (r'c03_gym(05|12|16)', old(.9, depth=.03, merge=8)), (r'c03_\w+', old(.9)),
    # Virbank
    (r'in20_light0[3469]', neon(merge=4)), (r'in20_(light0[58]|ber_l)', veil(.6, 'beam__ffffff')), (r'in20_(dust\w*|water01)', veil(.5)), (r'in20_(light0[12]|saku0[12]|table|kabe04b?|drum\w*|mike01|dj0[12])', old(.85, merge=5, **METAL)), (r'in20_\w+|map856_flat17', old(.85))]
