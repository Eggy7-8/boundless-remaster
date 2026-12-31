"""Nimbasa's Gym: the roller coaster's rails, cart and switches, and what lights up along Elesa's runway (Source/Remaster/Nimbasa.cpp puts and moves them).  bash convert/blend.sh art/models/gym_nimbasa.py [names]
The crowd (runway3, runway4) is made of the ROM's own figures and stays as it is."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from terrain import *
from land_relief import *
from land_gyms import *
from house_parts import sweep, soft, put, join, hull, skin, ring, disc
IRON, STEEL = 'metal_painted__262b3a', 'metal_painted__5a6480'
def bytes_of(slot, f): a = pixels(slot); h, w = a.shape[:2]; u, v = [sum(q[i] for q in f.uv)/len(f.uv) for i in (0, 1)]; return a, a[int(v % 1*h) % h, int(u % 1*w) % w]

def round_(bm):
    """Bends and hills: long edges between surfaces that look different ways get a middle that lies on the curve through both (twice)."""
    for _ in range(2):
        bm.normal_update(); at = {}
        for e in bm.edges:
            a, b = e.verts
            if a.normal.angle(b.normal, 0) > .06: d = b.co - a.co; at[tuple(round(x, 4) for x in (a.co + b.co)/2)] = (e, (a.co + b.co)/2 + (a.normal*(-d.dot(a.normal)) + b.normal*d.dot(b.normal))*.125)
        if not at: return
        bmesh.ops.subdivide_edges(bm, edges=[e for e, _ in at.values()], cuts=1, use_grid_fill=True)
        for v in bm.verts:
            k = tuple(round(x, 4) for x in v.co)
            if k in at: v.co = at[k][1]
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
def loops(bm):
    """The borders, each as a ring of (place, up, inward)."""
    left = {e for e in bm.edges if len(e.link_faces) == 1}; R = []
    while left:
        e = left.pop(); l = e.link_loops[0]; a, b = l.vert, l.link_loop_next.vert; L = [a]
        while b is not L[0]:
            L.append(b); n = next((q for q in b.link_edges if q in left and q.link_loops[0].vert is b), None)
            if n is None: break
            left.discard(n); b = n.other_vert(b)
        out = []
        for i, v in enumerate(L):
            p, q = L[i-1].co, L[(i+1) % len(L)].co; d0, d1 = (v.co - p).normalized(), (q - v.co).normalized(); up = v.normal; s0, s1 = up.cross(d0), up.cross(d1); s = (s0 + s1); k = s.length_squared; out.append((v.co.copy(), up.copy(), s*(2/k) if k > .5 else s0))
        R.append(out)
    return R

def rail(n):
    land = Land(n); m = land.m; S = read(f'{ROOT}/extracted/meshes/{n}.glb'); way = next(s for s in S if 'rail_0' in s.split('_c4g_')[1] and bytes_of(s, S[s][0])[1][3] > 110); F = S[way]
    # the track: one body under all its pieces, a steel rail along every border, glowing dashes where the cart goes
    bm = bmesh.new()
    for f in F:
        try: bm.faces.new([bm.verts.new(p) for p in f.p])
        except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.03); bmesh.ops.dissolve_degenerate(bm, dist=.01, edges=bm.edges)
    # borders that run past a corner of the next piece are cut there, or they would count as open
    for v in list(bm.verts):
        for e in [e for e in bm.edges if len(e.link_faces) == 1 and v not in e.verts]:
            a, b = e.verts; d = b.co - a.co; t = (v.co - a.co).dot(d)/max(1e-9, d.length_squared)
            if .001 < t < .999 and (a.co + d*t - v.co).length < .02: bmesh.utils.edge_split(e, a, t); break
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.03); bmesh.ops.dissolve_limit(bm, angle_limit=.02, verts=bm.verts, edges=bm.edges); round_(bm); bm.normal_update(); B = loops(bm); T = [[p.co.copy() for p in f.verts] for f in bm.faces]; N = [[p.normal.copy() for p in f.verts] for f in bm.faces]; bm.free()
    tree = BVHTree.FromPolygons([p for P in T for p in P], [range(sum(map(len, T[:i])), sum(map(len, T[:i])) + len(T[i])) for i in range(len(T))])
    body = bmesh.new(); top = lambda p, u, s, h: p + s*.05 - u*h
    for P, U in zip(T, N): body.faces.new([body.verts.new(p - u*.05) for p, u in zip(P, U)]); body.faces.new([body.verts.new(p - u*.42) for p, u in zip(P, U)][::-1])
    m.add(body, IRON)
    for L in B:
        for prof, mat in (([(-.0, -.42), (-.0, -.02), (.02, .0), (.17, .0), (.19, -.02), (.19, -.06)], IRON), ([(-.03, -.31), (-.03, -.23), (.02, -.23), (.02, -.31)], STEEL)): skin(m, [[p + s*x + u*z for x, z in prof] for p, u, s in L + L[:1]], mat)
        c = [p + s*.095 + u*.035 for p, u, s in L]; m.tube(c + c[:2], .045, STEEL, 6)
        c = [p + s*.215 - u*.035 for p, u, s in L]; m.tube(c + c[:2], .014, 'lamp__' + EDGE[n[12]], 4)
    a, _ = bytes_of(way, F[0]); glow = max(((int(x[0]), int(x[1]), int(x[2])) for x in a.reshape(-1, 4) if x[3] > 110), key=lambda c: max(c)*3 + sum(c) - 2*min(c)); glow = 'lamp__%02x%02x%02x' % tuple(int(x*.86) for x in glow); mid = .75 if a[a.shape[0]//2, a.shape[1]*3//4][3] > 110 and a[a.shape[0]//2, a.shape[1]//4][3] <= 110 else .25; seen = []
    for f in F:
        us, vs = [q[0] for q in f.uv], [q[1] for q in f.uv]
        if max(vs) - min(vs) < .2: continue
        for i in range(math.floor(min(us)) - 1, math.ceil(max(us)) + 1):
            for j in range(math.floor(min(vs)*8), math.ceil(max(vs)*8) + 1):
                if j % 8 or not f.holds(i + mid, j/8): continue
                p = f.at(i + mid, j/8); d = f.at(i + mid, j/8 + .25) - p; l = max(.26, min(d.length, .42))
                if d.length < .02 or any((p - q).length < .5 for q in seen): continue
                seen.append(p); hit = tree.ray_cast(p + f.n, -f.n, 2); p = hit[0] or p; d -= (hit[1] or f.n)*d.dot(hit[1] or f.n); s = f.n.cross(d.normalized()); Q = [p + f.n*.0 + d.normalized()*(l*x) + s*(.105*y) for x, y in ((-1, -.6), (-.85, -1), (.85, -1), (1, -.6), (1, .6), (.85, 1), (-.85, 1), (-1, .6))]; R = [q - f.n*.05 for q in Q]
                b = bmesh.new(); t, w = [b.verts.new(q) for q in Q], [b.verts.new(q) for q in R]; b.faces.new(t); [b.faces.new((w[k-1], w[k], t[k], t[k-1])) for k in range(8)]; b.normal_update(); (bmesh.ops.reverse_faces(b, faces=b.faces) if t[0].link_faces[0].normal.dot(f.n) < 0 else None); m.add(b, glow, .012, segments=1)
    # glass tunnels with their collars
    G = [f for s in S if s.endswith('arch1_3g') for f in S[s]]; runs = {}
    for g, lo, hi in groups(G, .02): runs.setdefault(round((lo.x + hi.x)/2, 1), []).append((lo.y, hi.y))
    rings = [p for s in S if s.endswith('arch1_3o') for f in S[s] for p in f.p]
    for x, L in runs.items():
        y0, y1 = min(l[0] for l in L), max(l[1] for l in L); C = 40; pt = lambda r, i, y: (x + r*math.cos(2*math.pi*i/C), y, .8 + r*math.sin(2*math.pi*i/C)); ys = [y0 + (y1 - y0)*k/max(1, round((y1 - y0)/1.2)) for k in range(max(1, round((y1 - y0)/1.2)) + 1)]
        for r, flip in ((1.45, False), (1.41, True)): b = bmesh.new(); V_ = [[b.verts.new(pt(r, i, y)) for i in range(C)] for y in ys]; [b.faces.new((P[i], P[(i+1) % C], Q[(i+1) % C], Q[i])[::-1 if flip else 1]) for P, Q in zip(V_, V_[1:]) for i in range(C)]; b.normal_update(); m.add(b, 'clear__4aa8ff', sway=lambda p: .55 + .45*max(0, math.sin(4*math.atan2(p.z - .8, p.x - x) + .8)))
        for deg, w, col in ((62, .10, 'e8f6ff'), (112, .045, '2ad4ff'), (128, .045, '2ad4ff'), (24, .045, '2ad4ff'), (158, .07, 'e8f6ff'), (-20, .05, '2a7cff'), (200, .05, '2a7cff')):
            t = math.radians(deg); c = V((x + 1.46*math.cos(t), 0, .8 + 1.46*math.sin(t))); M = Matrix.Translation((c.x, 0, c.z)) @ Matrix.Rotation(-t + math.pi/2, 4, 'Y'); m.box((-w, y0, -.012), (w, y1, .02), 'lamp__' + col, .008, M=M, segments=1)
        Y = sorted(p.y for p in rings if abs(p.x - x) < .8 and p.z > 2.40); K = []
        for y in Y:
            if K and y - K[-1][-1] < .7: K[-1].append(y)
            else: K.append([y])
        for k in K:
            y = (min(k) + max(k))/2; M = Matrix.Translation((x, y, .8)) @ Matrix.Rotation(-math.pi/2, 4, 'X')
            prof = lambda P: [(r, z) for r, z in P + P[:1]]
            for P, mat in (([(1.46, -.21), (1.66, -.19), (1.72, -.12), (1.72, .12), (1.66, .19), (1.46, .21)], 'metal_painted__eee6b4'), ([(1.40, -.24), (1.52, -.24), (1.52, .24), (1.40, .24)], 'lamp__1fc8a4')): b = bmesh.new(); V_ = [[b.verts.new((r*math.cos(2*math.pi*i/C), r*math.sin(2*math.pi*i/C), z)) for i in range(C)] for r, z in P]; [b.faces.new((A[i], A[(i+1) % C], D[(i+1) % C], D[i])) for A, D in zip(V_, V_[1:] + V_[:1]) for i in range(C)]; m.add(b, mat, .02 if mat[0] == 'm' else 0, M=M)
    # the pink hill of light under the third
    for s in S:
        if 'moun' not in s: continue
        lo, hi = min(p.z for f in S[s] for p in f.p), max(p.z for f in S[s] for p in f.p)
        for k, mat in ((0, 'clear__e040e8'), (.03, 'beam__ff70ff')):
            b = bmesh.new(); [b.faces.new([b.verts.new(p + V((0, 0, k))) for p in f.p]) for f in S[s]]; bmesh.ops.remove_doubles(b, verts=b.verts, dist=.02); bmesh.ops.subdivide_edges(b, edges=b.edges, cuts=5, use_grid_fill=True); m.add(b, mat, sway=lambda p: max(0, (p.z - lo)/(hi - lo))**1.3)
    m.save(ao=0, floor=-99)
EDGE = {'0': '9a2a78', '1': '1c5ac8', '2': '1c8c5c', '3': '7a40c8'}

def cart(n):      # it looks west
    m = Model(n); white = 'metal_painted__f4f6fb'; lilac = 'metal_painted__9c9ac2'; X = [(-1.94, .10, .30, .50, .52), (-1.84, .30, .20, .46, .64), (-1.60, .52, .10, .46, .73), (-1.25, .69, .04, .46, .74), (-.8, .81, .01, .46, .68), (-.2, .89, .0, .46, .62), (.4, .90, .0, .46, .60), (.9, .85, .01, .46, .60), (1.25, .72, .04, .46, .61), (1.46, .54, .10, .46, .62), (1.57, .28, .20, .46, .60)]
    def row(x, w, z0, zb, z1):      # half a cross-section from the keel up to the shoulder, both sides
        L = [(0, z0), (w*.55, z0 + .01), (w*.84, z0 + (zb - z0)*.45), (w, zb - .03), (w, zb + .04), (w*.93, z1 - .02), (w*.80, z1 + .03), (w*.5, z1 + .05), (0, z1 + .06)]; return L
    rows = [row(*q) for q in X]; parts = [(0, 3, lilac), (3, 5, 'metal_painted__c8cce4'), (5, 8, white)]
    for a, b, mat in parts:
        for s in (1, -1): R = [[(q[0], s*y, z) for y, z in r[a:b + 1]] for q, r in zip(X, rows)]; skin(m, R if s < 0 else [r[::-1] for r in R], mat)
    for x, r in ((X[0], rows[0]), (X[-1], rows[-1])): m.ball((x[0] + (.05 if x[0] < 0 else -.05), 0, (r[0][1] + r[-1][1])/2), .13, white, scale=(.8, .8 + x[1]*2.2, 1), n=2)
    # belt: a soft bumper, a line of light under it
    for z, r, k, mat in ((.47, .035, 1.0, 'metal_painted__6a6c94'), (.17, .022, .80, 'lamp__18a0d0')): P = [(q[0], q[1]*k, z) for q in X] + [(q[0], -q[1]*k, z) for q in X[::-1]]; m.tube(P + P[:2], r, mat, 8)
    # the canopy: glass over the seats, a bow over its middle, a frame at its foot
    C = [(-1.38, .16, .74), (-1.22, .40, .88), (-.9, .58, 1.06), (-.5, .68, 1.26), (-.1, .73, 1.40), (.35, .74, 1.47), (.8, .70, 1.47), (1.12, .60, 1.30), (1.32, .46, 1.02), (1.42, .28, .74)]; base = lambda x: .66 + max(0, -x - .4)*.09
    sec = lambda x, w, z, o=0: [((x), (w + o)*math.cos(math.pi*i/14)*(1 - .16*math.sin(math.pi*i/14)), base(x) - .03 + (z + o - base(x) + .03)*math.sin(math.pi*i/14)**.8) for i in range(15)]
    skin(m, [sec(*c)[::-1] for c in C], 'glass__1f66dc')
    for x0, x1 in ((-.02, .34),): R = [(x, .735, 1.41 + (x + .1)*.13) for x in (x0, x0 + .02, x1 - .02, x1)]; skin(m, [sec(x, w, z, o)[::-1] for (x, w, z), o in zip(R, (-.02, .035, .035, -.02))], 'metal_painted__d4d6e6')
    P = [(x, w*.99, base(x) - .005) for x, w, _ in C] + [(x, -w*.99, base(x) - .005) for x, w, _ in C[::-1]]; m.tube(P + P[:2], .035, 'metal_painted__8a8cb4', 8)
    for s in (-1, 1): m.ball((-1.70, s*.30, .62), .085, 'lamp__fff2c0', scale=(1, 1, .8), n=3); m.ball((1.50, s*.24, .50), .06, 'lamp__ff4a50', scale=(.7, 1, .8), n=2)
    # the bogie on the rails
    for s in (-1, 1):
        m.box((-1.35, s*.40 - .07, -.20), (1.0, s*.40 + .07, -.06), IRON, .03)
        for x in (-1.1, -.6, .3, .8): m.cyl((x, s*.40 - .09, -.24), (x, s*.40 + .09, -.24), .10, STEEL, 14, .02)
        for x in (-.85, .55): m.box((x - .12, s*.40 - .05, -.10), (x + .12, s*.40 + .05, .10), IRON, .02)
    m.box((-1.2, -.30, -.17), (.9, .30, -.05), IRON, .03); m.save(floor=-.34)

def switch(n):      # a floor plate with eight corners: which way its rail lies shows in the lamp's colour
    m = Model(n); S = read(f'{ROOT}/extracted/meshes/{n}.glb'); way = next(s for s in S if 'switch02' in s); a = pixels(way); cols = []
    for f in S[way]: u, v = sum(q[0] for q in f.uv)/len(f.uv), sum(q[1] for q in f.uv)/len(f.uv); cols.append((f.area, f.middle.xy.length, a[int(v % 1*16) % 16, int(u % 1*16) % 16][:3]))
    c = min(cols, key=lambda q: q[1])[2]; col = '%02x%02x%02x' % tuple(int(x*.85) for x in c); o8 = lambda r: [(.01 + r*x, .01 + r*y) for x, y in ((-1, -.62), (-.62, -1), (.62, -1), (1, -.62), (1, .62), (.62, 1), (-.62, 1), (-1, .62))]
    m.prism(o8(1.0), .0, .15, 'metal_painted__0e5468', .035, axis='z'); m.prism(o8(.90), .10, .168, 'lamp__16b4bc', .012, axis='z'); m.prism(o8(.80), .10, .178, 'metal_painted__14607a', .02, axis='z'); m.prism(o8(.66), .10, .19, 'metal_painted__a878ee', .025, axis='z')
    m.prism(o8(.56), .10, .197, 'metal_painted__ece4ff', .015, axis='z'); m.prism(o8(.48), .10, .20, 'metal_painted__9a68e4', .01, axis='z'); hull(m, [(.01 + x*r, .01 + y*r, z) for r, z in ((.42, .12), (.42, .20), (.34, .235)) for x in (-1, 1) for y in (-1, 1)], 'lamp__' + col, .04)
    for x in (-.78, .78):
        for y in (-.78, .78): m.lathe([(.05, .13), (.05, .165), (.03, .18), (0, .183)], (.01 + x*.98, .01 + y*.98, 0), 'metal_painted__c8d4e8', 10)
    m.save(floor=0)

# ---- the runway
def beam_(n):      # a spot's cone of light and its pool on the floor
    m = Model(n); S = read(f'{ROOT}/extracted/meshes/{n}.glb'); P = [p for F in S.values() for f in F for p in f.p]; tip = max(P, key=lambda p: p.z); low = min(p.z for p in P); foot = [p for p in P if p.z < low + .25]; c = sum(foot, V((0, 0, 0)))/len(foot); c = V(((min(p.x for p in foot) + max(p.x for p in foot))/2, (min(p.y for p in foot) + max(p.y for p in foot))/2, low + .02)); rx, ry = max(abs(p.x - c.x) for p in foot), max(abs(p.y - c.y) for p in foot); N_ = 40
    e = lambda k, i: V((c.x + rx*k*math.cos(2*math.pi*i/N_), c.y + ry*k*math.sin(2*math.pi*i/N_), c.z))
    for k, much in ((1, 1), (.72, 1), (.42, .8)):
        L = [[tip.lerp(e(k, i), t) for i in range(N_)] for t in (.015, .25, .5, .75, 1)]; skin(m, L, 'beam__fff08a', True, sway=lambda p: much*(.35 + .65*(p.z - low)/(tip.z - low)))
    for k in (1.0, .6): b = bmesh.new(); mid = b.verts.new(c); R = [b.verts.new(e(k, i)) for i in range(N_)]; [b.faces.new((mid, R[i], R[(i+1) % N_])) for i in range(N_)]; m.add(b, 'beam__fff6b8', sway=lambda p: 1)
    m.save(ao=0)
def lamps_(n):      # the floor's lights along the runway
    m = Model(n); S = read(f'{ROOT}/extracted/meshes/{n}.glb')
    for g, lo, hi in groups([f for F in S.values() for f in F], .01):
        c = (lo + hi)/2; r = min(hi.x - lo.x, hi.y - lo.y)/2; at = (c.x, c.y, lo.z); m.box((c.x - r, c.y - r, lo.z - .05), (c.x + r, c.y + r, lo.z + .012), 'metal_painted__20262e', .02); m.lathe([(r*.82, 0), (r*.82, .03), (r*.70, .035), (r*.68, .02)], at, 'metal_painted__5c6a78', 20); m.lathe([(r*.69, .015), (r*.5, .05), (0, .07)], at, 'lamp__48b4f0', 20)
        b = bmesh.new(); R = [b.verts.new((c.x + r*2.0*math.cos(2*math.pi*i/24), c.y + r*2.0*math.sin(2*math.pi*i/24), lo.z + .03)) for i in range(24)]; q = b.verts.new((c.x, c.y, lo.z + .03)); [b.faces.new((q, R[i], R[(i+1) % 24])) for i in range(24)]; m.add(b, 'beam__60c8ff', sway=lambda p: max(0, 1 - (p.xy - c.xy).length/(r*2)))
    m.save(ao=0)
def lights(rule):      # light thrown on floor and people, laser lines, screens: the old picture's shapes, clean and glowing
    def make(n):
        land = Land(n); land.S = S = read(f'{ROOT}/extracted/meshes/{n}.glb')
        for slot, F in S.items(): rule(land, slot, F)
        land.m.save(ao=0, floor=-99)
    return make
def rhythm(land, slot, F):
    base = len(land.m.bm.verts); land.faces(F, 'lamp__a8a8a8', up=.004); lit_like(land, base, F, .95, 1); base = len(land.m.bm.verts); land.faces(F, 'beam__ffffff', up=.05); lit_like(land, base, F, .9, 1)
def laser(land, slot, F):
    """Each old sheet a thin round line of light in a soft sleeve; what is not long stays a flame."""
    for g, lo, hi in groups(F, .001):
        f = max(g, key=lambda f: f.area); P = [p for q in g for p in q.p]; a, b = max(((p, q) for p in P for q in P), key=lambda k: (k[0] - k[1]).length); L = (b - a).length; w = sum(q.area for q in g)/max(L, 1e-6)
        if L > 6: land.m.cyl(a, b, .02, 'lamp__38e060', 8, 0); land.m.cyl(a, b, .05, 'beam__50ff70', 10, 0, sway=lambda p: 1)
        else: old(.9, 1, .62, mat='lamp__ffffff', flat=True, up=.01, soft=True)(land, slot, g)
def patches(land, slot, F):
    """Light thrown about by the mirror ball or a pattern lamp: the old picture, traced, a hair over what it falls on."""
    base = len(land.m.bm.verts); relief(land, slot, F, mat='lamp__b4b4b4', flat=True, up=.02, soft=True, merge=6); lit_like(land, base, F, .9, 1)
def mirrors(land, slot, F):
    """The mirror ball's picture is a grid of single dots: each becomes a small slanted tile of light."""
    a = pixels(slot); h, w = a.shape[:2]; bm = bmesh.new(); base = len(land.m.bm.verts); K = []
    for f in F:
        if max(f.c[0][:3]) < 100: continue      # grey ones only darken
        us, vs = [q[0]*w for q in f.uv], [q[1]*h for q in f.uv]; sg = sum(us[i-1]*vs[i] - us[i]*vs[i-1] for i in range(len(us)))
        if abs(sg) < 1e-6: continue
        poly = list(zip(us, vs))[::1 if sg > 0 else -1]
        for x in range(math.floor(min(us)), math.ceil(max(us))):
            for y in range(math.floor(min(vs)), math.ceil(max(vs))):
                if a[y % h, x % w][3] < 110: continue
                q = clip([(x + .08, y - .04), (x + 1.04, y + .06), (x + .94, y + 1.04), (x - .04, y + .94)], poly)
                if len(q) < 3: continue
                P = [f.at(u/w, v/h) + f.n*.03 for u, v in q]
                try: bm.faces.new([bm.verts.new(p) for p in (P if sg > 0 else P[::-1])])
                except ValueError: pass
    land.m.add(bm, 'lamp__b4b4b4', smooth=False); lit_like(land, base, F, .9, 1)
MAKERS = {f'coaster_rail{i}{s}': rail for i in range(4) for s in 'ab'} | {f'coaster_switch{i}{s}': switch for i in range(4) for s in 'ab'} | dict(coaster_cart=cart, runway7=beam_, runway8=beam_, runway9=beam_, runway10=beam_, runway22=lamps_, runway24=lamps_, runway26=lamps_, runway20=lights(rhythm), runway28=lights(patches), runway30=lights(mirrors), runway32=lights(laser), runway18=lights(neon(flat=True, up=.01, soft=True, merge=3, tol=.45)), runway12=lights(neon(flat=True, up=.01, soft=True, merge=3, tol=.45)))
if __name__ == '__main__':
    import traceback
    for n in sys.argv[sys.argv.index('--') + 1:] or MAKERS:
        try: clear(); MAKERS[n](n)
        except Exception: traceback.print_exc()
