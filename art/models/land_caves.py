"""Rules for caves (d0*), the mine (d29*) and the sewers (17*).
Rock: all faces of one rock are one skin, cut fine, pushed into big rounded boulders in layers; every boulder has its own shade, lighter above, earthy at the foot, dark in the joints, black towards the outside.
Shared with land_halls.py: steps (real steps over a slope), solid (bevelled bodies in one calm surface), round_ (pipes)."""
import re
from terrain import *
from land_relief import *
import room_parts as rp

def srgb(c): return '%02x%02x%02x' % tuple(int(round(255*max(0, min(1, x*12.92 if x <= .0031308 else 1.055*x**(1/2.4) - .055)))) for x in c)
def mean(slot, box=None):
    """The old picture's mean colour, linear."""
    a = pixels(slot); a = a[box[1]:box[3], box[0]:box[2]] if box else a; a = a.reshape(-1, 4); o = a[a[:, 3] > 110][:, :3]/255; return np.where(o <= .04045, o/12.92, ((o + .055)/1.055)**2.4).mean(0) if len(o) else np.zeros(3)
def own(land, i, c): land.m.bent[i] = (None, (float(c[0]), float(c[1]), (float(c[2]) - .034)/.96))
def stone(m, at, r, mat, seed, flat=.7, turn=0):
    """A loose stone, a little sunk into the ground."""
    m.ball((0, 0, 0), r, mat, (1, .8, flat), n=2, rough=.35, seed=seed, M=Matrix.Translation(V(at) + V((0, 0, r*flat*.45))) @ Matrix.Rotation(turn, 4, 'Z'))

# ---- rock
GREEN = dict(top='8a9680', body='5c6a5e', foot='80684e', deep=1.0, big=1.0)      # caves: grey-green, earthy foot
EARTH = dict(top='85746a', body='5e524c', foot='835a3c', deep=.8, big=1.35)       # the mine: brown rock
def rock_(look, part='body'):
    """part: body, foot (the old picture shows earth below), ledge (earth on top of a step). What the old corners' colours leave in the dark stays dark."""
    def rule(land, slot, F):
        land.__dict__.setdefault('rocks', {}).setdefault(id(look), (look, []))[1].extend((f, part) for f in F)
        if boulders not in land.late: land.late.append(boulders)
    return rule
def boulders(land):
    tex = 'rock_grey'; base_ = plain(tex); all_ = sum(f.area for _, G in land.rocks.values() for f, _ in G); size = max(.24, min(.60, math.sqrt(all_*3.7/90000)))      # one piece of land may have 150000 triangles
    for look, G in land.rocks.values():
        bm = bmesh.new(); foot = bm.verts.layers.float.new('foot'); ledge = bm.verts.layers.float.new('ledge'); lit = bm.verts.layers.float.new('lit'); full = np.percentile([max(c[:3]) for f, _ in G for c in f.c], 85) or 1; night = np.array(linear('0b0d10')); C = {k: np.array(linear(look[k])) for k in ('top', 'body', 'foot')}
        for f, part in G:
            for t in range(1, len(f.p) - 1):
                P = (f.p[0], f.p[t], f.p[t+1])
                if (P[1] - P[0]).cross(P[2] - P[0]).length < 1e-5: continue
                vs = [bm.verts.new(p) for p in P]; bm.faces.new(vs)
                for v, i in zip(vs, (0, t, t+1)): v[foot] = part == 'foot'; v[ledge] = part == 'ledge'; v[lit] = min(1, max(f.c[i][:3])/full)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.02)
        for _ in range(9):
            long = [e for e in bm.edges if e.calc_length() > size*1.45]
            if not long: break
            bmesh.ops.subdivide_edges(bm, edges=long, cuts=1, use_grid_fill=True)
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        bm.normal_update(); far = {v: 0 for v in bm.verts if v.is_boundary}; ring = list(far)
        for k in range(1, 3):
            nxt = []
            for v in ring:
                for e in v.link_edges:
                    w = e.other_vert(v)
                    if w not in far: far[w] = k; nxt.append(w)
            ring = nxt
        soft = {}      # broad normals: the boulders swell away from the wall as a whole, not from each old facet
        for v in bm.verts: soft[v] = sum((e.other_vert(v).normal for e in v.link_edges), v.normal*1.0).normalized()
        new = {}; g = look['big']
        for v in bm.verts:
            p = v.co; q = V((p.x/g*.72, p.y/g*.72, p.z/g*1.05 + .3*noise.noise(p*.45))) + V((11, 5, 2)); d, at = noise.voronoi(q); lump = min(1, (d[1] - d[0])*1.55); lump = math.sqrt(lump*(2 - lump)); own_ = noise.cell(at[0]*7.3 + V((.5, .5, .5))); fine = noise.noise(p*2.7); layer = noise.noise(V((p.x*.2, p.y*.2, p.z*1.7)))
            t = min(1, far.get(v, 3)/2); n = soft[v]; n = V((n.x, n.y, n.z*.45)); move = n*look['deep']*((.40*lump + .12*layer + .05*fine - .20)*t*(1 - .75*v[ledge]))
            up = max(0, min(1, (v.normal.z*.75 + .35*lump + .18*fine))); c = C['body'] + (C['top'] - C['body'])*(up*lump)**1.3; k = min(1, v[foot]*1.0*(.75 + .5*fine)); c = c + (C['foot'] - c)*min(1, max(0, k)*.8 + v[ledge]*.95)
            c = c*(1 + .20*own_)*(1 - .62*(1 - lump)**1.35*(.35 + .65*t)*(1 - .7*max(0, v.normal.z)**2)); c = night + (c - night)*v[lit]**.7; new[v] = (move, c)
        for v, (d, c) in new.items(): v.co += d
        cols = [new[v][1] for v in bm.verts]; at0 = len(land.m.bm.verts); many = len(land.m.bm.faces); land.m.add(bm, tex); land.m.bm.faces.ensure_lookup_table()
        for f in land.m.bm.faces[many:]:
            for l in f.loops: l[land.m.uv].uv *= .6
        for i, c in enumerate(cols): own(land, at0 + i, np.clip(c/base_, 0, 1))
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
        if .25 < f.n.z < .985: d = V((-f.n.x, -f.n.y, 0)).normalized(); D.setdefault((round(d.x, 1), round(d.y, 1)), (d, []))[1].append(f)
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
    """The way out: pale sky in the mouth, a lighter patch on the ground before it."""
    land.faces([f for f in F if f.n.z < .6], 'flat__b4c0c2'); land.faces([f for f in F if f.n.z >= .6], tinted('dirt_path', '9a8c78'))
def wall_(land, slot, F):
    """The mine's walls; its flat tops are the darkness above."""
    top = [f for f in F if f.n.z > .97 and max(max(c[:3]) for c in f.c) < .12]; land.faces(top, 'flat__0b0d10'); rock_(EARTH)(land, slot, [f for f in F if f not in top])
def mouth(tint='7a7264'):
    """The mouth's frame: a ring of boulders."""
    def rule(land, slot, F):
        for g, lo, hi in groups(F, .3):
            n = sum((f.n*f.area for f in g), V()); n.z = 0; n = n.normalized() if n.length > .01 else V((0, -1, 0)); s = V((-n.y, n.x, 0)); P = [p for f in g for p in f.p]; b = [p.dot(s) for p in P]; mid, w = (min(b) + max(b))/2, (max(b) - min(b))/2; a = [p.dot(n) for p in P]; f0 = (min(a) + max(a))/2; h = hi.z - lo.z; r = land.r
            for i in range(11):
                t = math.pi*(i/10); q = s*(mid + math.cos(t)*(w*.80)) + n*(f0 + r.uniform(-.05, .12)); z = lo.z + .12 + (h*.86)*min(1, math.sin(t)*1.12); land.m.ball((0, 0, 0), r.uniform(.30, .40)*min(1.15, w*.8), tinted('rock_grey', rp.tone(tint, r.uniform(.85, 1.12))), (1, .95, .9), n=2, rough=.28, seed=i + int(lo.x*3), M=Matrix.Translation((q.x, q.y, z)) @ Matrix.Rotation(r.uniform(0, 6), 4, 'Z'))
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
    (r'd0gake_001b?|d0iwa_01|d0yuka_002', lambda l, s, F: rock_(G, 'foot' if key(s) == 'd0gake_001' else 'body')(l, s, F)), (r'd0gake_002', rock_(G, 'foot')), (r'd0gake_002b|d0mizu_gake', rock_(G)), (r'd0gake_heri', dark()), (r'd0gake_kai', dark('0b0d10')),
    (r'd0yuka_001', ground('d0yuka_001', True)), (r'd0yuka_op1', patch()), (r'd0yuka_op2', pebbles), (r'd0koke01', moss), (r'd0kusa01', sprout), (r'd0sizuku|d0_miz2|d0_mizgiwa', drop), (r'd0_miz', pool),
    (r'd0kaidan_01', steps('planks', 'planks__94805c')), (r'd0dan_001', steps('dirt_path')), (r'd0ana_001b?', mouth()), (r'd0ana_002', hole('0e1014')), (r'd0ana_002b', daylight),
    # the mine
    (r'd29cliff', wall_), (r'd29cliffue', rock_(E_, 'ledge')), (r'd29gake_002', rock_(E_, 'foot')), (r'd29gake_kai', dark()), (r'd29bedrock', ground(tinted('dirt_path', '7a563c'))), (r'd29ana2', hole('14100e')), (r'd29anab2?', daylight),
    (r'd29sen', rails('straight')), (r'd29sen_k', rails('broken')), (r'd29sen_m', rails('bend')), (r'd29sen_m2', rails('fork')), (r'd29torok', anew(cart, .3)), (r'd29wood1', solid('planks', .03)), (r'd29wood2|d29cave02|d29satirs3', solid('planks', .025)), (r'd29satirs', steps('planks', 'planks__b89860')),
    # the sewers
    (r'17kabe00', concrete()), (r'17kabe03', concrete('8a5a48')), (r'17kabe0[12]', fade('plaster__ffffff', 1.5)), (r'17miti01', fade('17miti00', 1.0)), (r'17suiro(01)?', fade('plaster__ffffff', 1.3)), (r'17simi0[0-3]|17sizuku0[01]|17hokori', drop),
    (r'17water01', lambda l, s, F: water_('water')(l, s, F) if s.endswith('g') else None), (r'17water02', drop), (r'17suimen0[01]', water_()), (r'17light', anew(tube_light)), (r'17hole', anew(outlet)), (r'17dakuto', anew(vent)), (r'17dakuto2', anew(drain)), (r'17balb', anew(valve, .02)),
    (r'17machine[23]?', machine), (r'17palp1?', round_('metal_painted')), (r'17coad', solid('metal_painted', .02)), (r'17wood', solid('planks', .02)), (r'17saku', hand_rail()), (r'17kaidan00', steps('plaster', 'plaster__b8bcae'))]
