"""Shared parts of rooms: paved floors, things pushed along a line (walls, copings, counters, skirting), glass walls, stairs, and small furniture.
Everything takes a kit.Model first. Lines run so that the room is on their right (west wall going north, back wall going east): 'out' is then away from the room."""
from kit import *

# ---- flat shapes
def area(P): return sum(P[i-1][0]*P[i][1] - P[i][0]*P[i-1][1] for i in range(len(P)))/2
def clip(P, C):
    """What of P lies in the convex shape C (counter-clockwise)."""
    for i in range(len(C)):
        a, b = C[i-1], C[i]; R = []; side = lambda p: (b[0]-a[0])*(p[1]-a[1]) - (b[1]-a[1])*(p[0]-a[0])
        for j in range(len(P)):
            p, q = P[j-1], P[j]; s, t = side(p), side(q)
            if (s >= 0) != (t >= 0): k = s/(s - t); R.append((p[0] + (q[0]-p[0])*k, p[1] + (q[1]-p[1])*k))
            if t >= 0: R.append(q)
        P = R
        if len(P) < 3: return []
    out = [p for i, p in enumerate(P) if math.dist(p, P[i-1]) > 1e-4]; return out if len(out) > 2 else []
def grow(P, d):
    """A closed shape (counter-clockwise) with its border moved outward by d (inward: d < 0)."""
    n = len(P); R = []
    for i in range(n):
        a, b, c = V(P[i-1]).to_2d(), V(P[i]).to_2d(), V(P[(i+1) % n]).to_2d(); e, f = (b - a).normalized(), (c - b).normalized(); m = V((e.y, -e.x)) + V((f.y, -f.x)); k = max(.3, 1 + e.dot(f)); q = b + m*(d/k); R.append((q.x, q.y))
    return R
def arc(cx, cy, r, a0, a1, n=12, ry=None): return [(cx + r*math.cos(math.radians(a0 + (a1-a0)*i/n)), cy + (ry or r)*math.sin(math.radians(a0 + (a1-a0)*i/n))) for i in range(n + 1)]
def rounded(P, r, n=3, closed=True):
    """Corners of a line or shape made round. r: one number, or one for every corner."""
    R = []; N = len(P)
    for i, p in enumerate(P):
        q = r[i] if isinstance(r, (list, tuple)) else r
        if not q or (not closed and i in (0, N-1)): R.append(tuple(p)); continue
        p, a, b = V(p).to_2d(), V(P[i-1]).to_2d(), V(P[(i+1) % N]).to_2d(); e, f = a - p, b - p; q = min(q, e.length*.49, f.length*.49); s, t = p + e.normalized()*q, p + f.normalized()*q
        for k in range(n + 1): u = k/n; w = s*(1-u)**2 + p*2*u*(1-u) + t*u*u; R.append((w.x, w.y))
    return R
def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

def union(pieces):
    """The outlines (counter-clockwise; holes clockwise) of shapes that lie side by side."""
    K = lambda p: (round(p[0], 3), round(p[1], 3)); L = []
    for P in pieces: q = [K(p) for p in (P if area(P) > 0 else P[::-1])]; L += [(q[i-1], q[i]) for i in range(len(q)) if q[i] != q[i-1]]
    pts = {p for e in L for p in e}; E = {}
    for a, b in L:
        d = (b[0]-a[0], b[1]-a[1]); n = math.hypot(*d); lo = (min(a[0], b[0]) - .003, min(a[1], b[1]) - .003); hi = (max(a[0], b[0]) + .003, max(a[1], b[1]) + .003)
        on = sorted((((p[0]-a[0])*d[0] + (p[1]-a[1])*d[1])/n, p) for p in pts if lo[0] <= p[0] <= hi[0] and lo[1] <= p[1] <= hi[1] and abs((p[0]-a[0])*d[1] - (p[1]-a[1])*d[0])/n < .003); on = [p for t, p in on if .002 < t < n - .002]
        for p, q in zip([a] + on, on + [b]): E[p, q] = E.get((p, q), 0) + 1
    E = [e for e, c in E.items() if (e[1], e[0]) not in E]; go = {}
    for a, b in E: go.setdefault(a, []).append(b)
    R = []
    while go:
        s = min(go); P = [s]
        while True:
            c = go.get(P[-1])
            if not c: break
            q = c[0] if len(c) == 1 or len(P) < 2 else max(c, key=lambda q: math.atan2((P[-1][0]-P[-2][0])*(q[1]-P[-1][1]) - (P[-1][1]-P[-2][1])*(q[0]-P[-1][0]), (P[-1][0]-P[-2][0])*(q[0]-P[-1][0]) + (P[-1][1]-P[-2][1])*(q[1]-P[-1][1]))); c.remove(q)
            if not c: del go[P[-1]]
            if q == s: break
            P.append(q)
        P = [p for i, p in enumerate(P) if abs((p[0]-P[i-1][0])*(P[(i+1) % len(P)][1]-p[1]) - (p[1]-P[i-1][1])*(P[(i+1) % len(P)][0]-p[0])) > 1e-4]
        if len(P) > 2 and abs(area(P)) > 1e-3: R.append(P)
    return R
# ---- floors
def squares(size, mats, turn=0, seed=1, pick=None):
    """Square tiles; mats: names taken in turn (pick(i, j) -> which)."""
    def cells(x0, y0, x1, y1):
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); R = math.hypot(x1-x0, y1-y0)/2 + size; mx, my = (x0+x1)/2, (y0+y1)/2; u, w = mx*c + my*s, -mx*s + my*c
        for i in range(math.floor((u-R)/size), math.ceil((u+R)/size)):
            for j in range(math.floor((w-R)/size), math.ceil((w+R)/size)):
                yield [((a*c - b*s)*size, (a*s + b*c)*size) for a, b in ((i, j), (i+1, j), (i+1, j+1), (i, j+1))], mats[(pick(i, j) if pick else i + j) % len(mats)]
    return cells
def herring(w, n, mats, seed=1):
    def cells(x0, y0, x1, y1):
        for i in range(math.floor(x0/w) - n, math.ceil(x1/w) + n):
            for j in range(math.floor(y0/w) - n, math.ceil(y1/w) + n):
                t = (i - j) % (2*n); m = mats[int(random.Random(i*7919 + j*104729 + seed).random()*len(mats))]
                if t == 0: yield rect(i*w, j*w, (i+n)*w, (j+1)*w), m
                if t == 2*n-1: yield rect(i*w, j*w, (i+1)*w, (j+n)*w), m
    return cells
def boards(w, l, mats, across=False, seed=1):
    """Floor boards, along x (across: along y)."""
    def cells(x0, y0, x1, y1):
        if across: x0, y0, x1, y1 = y0, x0, y1, x1
        for j in range(math.floor(y0/w), math.ceil(y1/w)):
            r = random.Random(j*31 + seed); x = math.floor(x0/l)*l - r.random()*l
            while x < x1:
                q = rect(x, j*w, x+l, (j+1)*w); yield [(b, a) for a, b in q][::-1] if across else q, mats[int(random.Random(round(x*97) + j*13 + seed).random()*len(mats))]; x += l
    return cells
def basket(size, n, mats, seed=1):
    """Squares of n short boards, lying across and along in turn."""
    def cells(x0, y0, x1, y1):
        for i in range(math.floor(x0/size), math.ceil(x1/size)):
            for j in range(math.floor(y0/size), math.ceil(y1/size)):
                for k in range(n):
                    a, b = k/n, (k+1)/n; q = [(0, a), (1, a), (1, b), (0, b)] if (i + j) % 2 else [(a, 0), (b, 0), (b, 1), (a, 1)]
                    yield [((i + u)*size, (j + v)*size) for u, v in q], mats[int(random.Random(i*71 + j*911 + k*17 + seed).random()*len(mats))]
    return cells
def pave(m, regions, z, cells, gap=.016, low=.022, wear=.05):
    """Tiles with a small chamfer all over the regions (shapes on the floor, counter-clockwise). Every tile is a part, so the joints are real."""
    bms = {}; r = random.Random(5); regions = [p if area(p) > 0 else p[::-1] for p in regions]
    boxes = [(min(p[0] for p in P), min(p[1] for p in P), max(p[0] for p in P), max(p[1] for p in P)) for P in regions]; X0, Y0, X1, Y1 = min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)
    for C, mat in cells(X0, Y0, X1, Y1):
        cx0, cx1, cy0, cy1 = min(p[0] for p in C), max(p[0] for p in C), min(p[1] for p in C), max(p[1] for p in C); got = [clip(P, C) for P, b in zip(regions, boxes) if b[0] < cx1 and b[2] > cx0 and b[1] < cy1 and b[3] > cy0]; got = [g for g in got if g and area(g) > 2e-4]
        if not got: continue
        if sum(map(area, got)) > area(C)*.995: got = [C]
        elif len(got) > 1: u = union(got); got = u if u and all(area(p) > 0 for p in u) and sum(map(area, u)) > sum(map(area, got))*.99 else got
        k = (mat, int(r.random()*3)*wear/2); bm = bms.setdefault(k, bmesh.new())
        for P in got:
            top = grow(P, -gap) if len(got) == 1 and area(P) > gap*6 else P
            if area(top) < area(P)*.3: top = P
            t = [bm.verts.new((*p, z)) for p in top]; bm.faces.new(t)
            if top is not P:
                o = [bm.verts.new((*p, z - low)) for p in P]
                for i in range(len(P)): bm.faces.new((o[i-1], o[i], t[i], t[i-1]))
    for (mat, shade), bm in bms.items(): m.add(bm, mat, shade=shade, smooth=False)
def fine(bm, step=.7):
    """Cuts wide faces into pieces, so that shade in one corner stays in that corner."""
    for i in (0, 1):
        lo, hi = min(v.co[i] for v in bm.verts), max(v.co[i] for v in bm.verts); n = math.ceil((hi - lo)/step); no = V((i == 0, i == 1, 0))
        for k in range(1, n): c = V((0, 0, 0)); c[i] = lo + (hi - lo)*k/n; bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=c, plane_no=no)
def slab(m, P, z0, z1, mat, bevel=.02, **k):
    """A flat shape with thickness: rugs, inlays, table tops."""
    P = P if area(P) > 0 else P[::-1]; bm = bmesh.new(); b = [(*p, z1 - bevel) for p in P]; t = [(*p, z1) for p in (grow(P, -bevel) if bevel else P)]; A, B, C = [[bm.verts.new(p) for p in q] for q in ([(*p, z0) for p in P], b, t)]; n = len(P)
    for i in range(n):
        bm.faces.new((A[i-1], A[i], B[i], B[i-1]))
        if bevel: bm.faces.new((B[i-1], B[i], C[i], C[i-1]))
    bm.faces.new(C if bevel else B)
    if not bevel: bmesh.ops.delete(bm, geom=C, context='VERTS')
    fine(bm); return m.add(bm, mat, **k)
def border(m, P, w, z0, z1, mat, closed=True, soft=.012):
    """A band of width w inside the edge of a shape."""
    return sweep(m, P if area(P) > 0 else P[::-1], [(0, z0), (w, z0), (w, z1), (0, z1)], mat, closed, soft)

# ---- along a line
def sweep(m, path, profile, mat, closed=False, soft=0, ends=0, M=None, shade=0, segments=2, before=None, after=None):
    """profile: closed shape of (out, height), pushed along the path with mitred corners. mat: a name, or one for every edge of the profile (edge i goes from point i to i+1).
    soft: radius of the profile's corners; ends: how far the ends are rounded off; before, after: where the line would go on (only for the mitre)."""
    mats = [mat]*len(profile) if isinstance(mat, str) else list(mat); Q = [tuple(p) for p in profile]
    if area(Q) < 0: Q = Q[::-1]; mats = mats[-2::-1] + mats[-1:]
    N = []; K = []      # long edges are cut, so that the shade of a corner stays in the corner
    for i, p in enumerate(Q):
        q = Q[(i+1) % len(Q)]; h = abs(q[1] - p[1]); T = [0] + ([min(.3/h, .3), 1 - min(.3/h, .3)] if h > .9 else []); N += [(p[0] + (q[0]-p[0])*t, p[1] + (q[1]-p[1])*t) for t in T]; K += [mats[i]]*len(T)
    Q, mats = N, K
    if soft:
        N = []; K = []
        for i, p in enumerate(Q):
            c = rounded([Q[i-1], p, Q[(i+1) % len(Q)]], soft, segments, False)[1:-1]; N += c; K += [mats[i]]*len(c)      # the corner takes the edge that follows
        Q, mats = N, K
    P = [V(p[:2]).to_2d() for p in ([before] if before else []) + list(path) + ([after] if after else [])]; P = [p for i, p in enumerate(P) if i == 0 or (p - P[i-1]).length > 1e-5]; R = P[:1]
    for i in range(1, len(P)):
        a, b = P[i-1], P[i]; h = (b - a).length
        if h > 1.4 and not (before and i == 1) and not (after and i == len(P) - 1): R += [a.lerp(b, t) for t in [.35/h] + [k/round(h/1.2) for k in range(1, round(h/1.2))] + [1 - .35/h] if .3/h <= t <= 1 - .3/h]
        R.append(b)
    P = R; n = len(P); rings = []
    if closed and (P[0] - P[-1]).length < 1e-5: P.pop(); n -= 1
    for i, p in enumerate(P):
        a = (p - P[i-1]).normalized() if i or closed else None; b = (P[(i+1) % n] - p).normalized() if i < n-1 or closed else None; a = a or b; b = b or a; l0, l1 = V((-a.y, a.x)), V((-b.y, b.x)); o = (l0 + l1)/max(.25, 1 + l0.dot(l1)); rings.append([(p + o*q[0], q[1]) for q in Q])
    rings = rings[1 if before else 0:-1 if after else None]
    if ends and not closed:
        cx, cz = [(min(q[k] for q in Q) + max(q[k] for q in Q))/2 for k in (0, 1)]; w, h = [max(1e-3, max(q[k] for q in Q) - min(q[k] for q in Q)) for k in (0, 1)]
        for at, d in ((0, (P[0] - P[1]).normalized()), (-1, (P[-1] - P[-2]).normalized())):
            l = V((-d.y, d.x))*(-1 if at == 0 else 1); extra = []
            for t in (.45, .8, 1): k = 1 - math.sqrt(1 - t*t)*1 if t < 1 else 1; f = 1 - 2*ends*k/w, 1 - 2*ends*k/h; extra.append([(P[at] + l*(cx + (q[0]-cx)*f[0]) + d*ends*t, cz + (q[1]-cz)*f[1]) for q in Q])
            if min(1 - 2*ends/w, 1 - 2*ends/h) > .02: rings = extra[::-1] + rings if at == 0 else rings + extra
    for mt in dict.fromkeys(mats):
        bm = bmesh.new(); W = [[bm.verts.new((c.x, c.y, z)) for c, z in r] for r in rings]; N = len(rings)
        for i in range(N if closed else N - 1):
            r, s = W[i], W[(i+1) % N]
            for k in range(len(Q)):
                if mats[k] == mt: q = (r[k], r[(k+1) % len(Q)], s[(k+1) % len(Q)], s[k]); bm.faces.new(q)
        if not closed and mt == max(set(mats), key=mats.count):
            if not before: bm.faces.new(W[0][::-1])
            if not after: bm.faces.new(W[-1])
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); m.add(bm, mt, M=M, shade=shade)
def along(a, b, z=0):
    """Puts wall things (made on the south side of a wall at y = 0, x from 0 to the length) onto the wall from a to b."""
    a, b = V(a).to_2d(), V(b).to_2d(); d = b - a; return Matrix.Translation((a.x, a.y, z)) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, 'Z'), d.length
def coping(m, path, z, mat, w0=-.05, w1=.32, h=.16, soft=.05, closed=False, ends=0): sweep(m, path, [(w0, z - h*.35), (w1, z - h*.35), (w1, z + h*.65), (w0, z + h*.65)], mat, closed, soft, ends)
def panes(m, a, b, z0, z1, n, frame, glass='glass', shine='window', fw=.10, deep=.07, bars=()):
    """A row of n windows as one wall: mullions, rails, glass set back with two calm bands of sky in it. bars: heights of thin cross bars."""
    M, L = along(a, b); w = L/n; k = dict(M=M, bevel=.014)
    m.box((0, 0, z0), (L, deep + .03, z0 + fw), frame, **k); m.box((0, 0, z1 - fw), (L, deep + .03, z1), frame, **k)
    for i in range(n + 1): x = min(max(i*w, fw/2), L - fw/2); m.box((x - fw/2, -.012, z0), (x + fw/2, deep + .03, z1), frame, **k)
    m.box((0, deep, z0 + .02), (L, deep + .02, z1 - .02), glass, M=M, bevel=0)
    for c in bars: m.box((0, .02, c - .025), (L, deep + .02, c + .025), frame, M=M, bevel=.008)
    if shine:
        h = z1 - z0 - 2*fw; s = h*.55
        for i in range(n):
            for u, v in ((.10, .26), (.62, .11)):
                x0, x1 = i*w + fw/2, (i+1)*w - fw/2; W = x1 - x0; p = x0 + u*W*.75; q = v*W; zz = z0 + fw; P = clip([(p - s*.2, zz), (p - s*.2 + q, zz), (p + s*.8 + q, zz + h), (p + s*.8, zz + h)], rect(x0, zz, x1, zz + h))
                if P: m.quad([(x, deep - .004, z) for x, z in P], shine, M=M)
def stairs(m, x0, x1, y0, y1, z0, z1, n, tread, riser, nose):
    """Steps that rise to the north."""
    r, t = (z1 - z0)/n, (y1 - y0)/n
    for i in range(n):
        y, z = y0 + i*t, z0 + (i+1)*r; m.box((x0, y + .03, z0 - .05 if i == 0 else z - r - .05), (x1, y + .08, z - .04), riser, .004); m.box((x0, y, z - .055), (x1, y + t + .04, z), tread, .016); m.box((x0 + .05, y - .008, z - .034), (x1 - .05, y + .055, z + .008), nose, .008)
def disc(m, x, y, r, z, mat, a0=0, a1=360, n=36, thick=.012, inner=0, M=None):
    """A flat round inlay (or a part of one, or a ring)."""
    P = arc(x, y, r, a0, a1, max(4, round(n*(a1-a0)/360))); full = a1 - a0 >= 360
    if full: P.pop()
    if inner:
        Q = arc(x, y, inner, a0, a1, max(4, round(n*(a1-a0)/360))); bm = bmesh.new(); A = [bm.verts.new((*p, z)) for p in (P + P[:1] if full else P)]; B = [bm.verts.new((*p, z)) for p in Q]
        for i in range(len(Q) - 1): bm.faces.new((A[i], A[i+1], B[i+1], B[i]))
        return m.add(bm, mat, M=M)
    return m.prism(P, z - thick, z, mat, 0, axis='z', M=M)
def ball_sign(m, x, y, r, z, ring, up, down, M=None):
    """The Poke Ball as an inlay on the floor (or by M on a wall): ring, upper and lower half, belt, button."""
    disc(m, x, y, r, z, ring, M=M); g = r*.115; a = math.degrees(math.asin(g/(r*.88)))
    for c, s in ((up, 0), (down, 180)): m.prism(arc(x, y, r*.88, s + a, s + 180 - a, 20), z, z + .006, c, 0, axis='z', M=M)
    disc(m, x, y, r*.30, z + .011, ring, M=M); disc(m, x, y, r*.17, z + .018, down, M=M)

# ---- furniture: made in its own place (x across, front towards -y, foot at z = 0) and stood up by On(m, place(x, y, z, turn))
class On:
    """A Model that stands somewhere else: everything made with it is moved by M."""
    def __init__(s, m, M): s.m, s.M = m, M
    def __getattr__(s, name):
        f = getattr(s.m, name)
        def call(*a, **k): q = k.pop('M', None); return f(*a, M=s.M if q is None else s.M @ q, **k)
        return call
def place(x, y, z=0, turn=0, size=(1, 1, 1)): return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Diagonal((*size, 1))
def cushion(m, a, b, mat, soft=.07, **k):
    """A padded block."""
    return m.box(a, b, mat, soft, segments=3, **k)
def books(m, x0, x1, y0, y1, z, h, colors, seed=1, M=None, fill=.85):
    """A row of books on a shelf, their backs towards -y."""
    r = random.Random(seed); x = x0
    while x < x0 + (x1 - x0)*fill:
        w = r.uniform(.035, .075); t = h*r.uniform(.72, .96); c = r.choice(colors)
        if x + w > x1: break
        m.box((x, y0 + r.uniform(0, .03), z), (x + w - .004, y1, z + t), c, .006, M=M); m.box((x + .003, y0 - .004 + .0, z + t*.70), (x + w - .007, y0 + .04, z + t*.78), 'flat__e8e0cc', 0, M=M); x += w
def knob(m, x, y, z, mat='flat__c8ccd2', w=.12, M=None): m.tube([(x - w/2, y, z), (x - w/2, y - .03, z), (x + w/2, y - .03, z), (x + w/2, y, z)], .010, mat, 6, M=M)
def drawer(m, x0, x1, y, z0, z1, mat, M=None, pull='flat__c8ccd2'): m.box((x0, y - .022, z0), (x1, y + .02, z1), mat, .012, M=M); knob(m, (x0+x1)/2, y - .02, (z0+z1)/2 + .01, pull, min(.16, (x1-x0)*.35), M)
def leaf(m, root, tip, w, mat, droop=.25, fold=.25, sway=None):
    """One long leaf that bends down, with a fold in its middle."""
    a, b = V(root), V(tip); d = b - a; L = d.length; side = d.cross(V((0, 0, 1))).normalized(); bm = bmesh.new(); rows = []; n = 5
    for i in range(n + 1):
        t = i/n; p = a + d*t + V((0, 0, math.sin(t*math.pi*.75)*L*droop - t*t*L*droop)); q = w*(math.sin(math.pi*min(1, t*.86 + .13))**.8) if i < n else .002
        rows.append([bm.verts.new(p - side*q + V((0, 0, -q*fold))), bm.verts.new(p + V((0, 0, q*fold))), bm.verts.new(p + side*q + V((0, 0, -q*fold)))])
    for r, s in zip(rows, rows[1:]): bm.faces.new((r[0], r[1], s[1], s[0])); bm.faces.new((r[1], r[2], s[2], s[1]))
    bm.normal_update()
    if sum(f.normal.z for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    back = bm.copy(); bmesh.ops.reverse_faces(back, faces=back.faces)
    for v in back.verts: v.co.z -= .003
    m.add(bm, mat, sway=sway); m.add(back, mat, shade=.25, sway=sway)
def plant(m, pot='flat__d8b878', x=0, y=0, z=0, high=1.94, seed=1, M=None):
    """The room palm: pot with a rim, short trunk, three rounds of leaves that hang over."""
    k = dict(M=Matrix.Translation((x, y, z))); m.lathe([(.17, 0), (.21, .02), (.27, .34), (.31, .36), (.31, .44), (.25, .44), (.24, .38), (0, .38)], (x, y, z), pot, 20); m.lathe([(.24, .39), (.12, .41), (0, .42)], (x, y, z), 'flat__4a3426', 16)
    r = random.Random(seed); top = high - .62; m.tube([(x, y, z + .38), (x + .02, y, z + .38 + (top-.38)*.5), (x - .01, y, z + top)], [.06, .045, .05], 'flat__7a5638', 8)
    for ring, (n, reach, up, tone) in enumerate(((9, .50, -.16, '2c7a44'), (8, .46, .10, '3c9a50'), (6, .34, .34, '62b85c'))):
        for i in range(n):
            a = 2*math.pi*(i + ring*.5)/n + r.uniform(-.15, .15); q = reach*r.uniform(.9, 1.05); leaf(m, (x + math.cos(a)*.03, y + math.sin(a)*.03, z + top + ring*.06), (x + math.cos(a)*q, y + math.sin(a)*q, z + top + up + r.uniform(-.04, .04)), .115, 'flat__' + tone, .42)

def woody(c):
    """Is this colour (RRGGBB) wood? Browns of furniture and boards, not the bright orange of cloth and lamps."""
    r, g, b = (int(c[i:i+2], 16) for i in (0, 2, 4)); return r > g > b and .30 < r/255 < .90 and (r - b)/r > .42 and 14 < 60*(g - b)/(r - b) < 39
assert woody('9a6434') and not woody('e8874c') and not woody('8c909a')
F = lambda c: ('wood__' if woody(c) else 'flat__') + c
def tone(c, k):
    """A colour (RRGGBB) made lighter (k > 1) or darker; darks lean to blue."""
    v = [int(c[i:i+2], 16) for i in (0, 2, 4)]; w = [q*k for q in v] if k > 1 else [v[0]*k, v[1]*k, v[2]*k*(1 + .10*(1-k))]
    if k > 1: w = [(q + p + (255-p)*(k-1))/2 for q, p in zip(w, v)]
    return '%02x%02x%02x' % tuple(max(0, min(255, round(q))) for q in w)
def carcass(m, W, D, H, c, foot=.10, top=.05, back=True, z=0):
    """An open case: sides, floor, top with an edge, back, plinth. The front is at y = -D/2."""
    w, d = W/2, D/2; t = .05
    m.box((-w + .02, -d + .03, z), (w - .02, d, z + foot), F(tone(c, .6)), .012); m.box((-w, -d + .015, z + foot - .02), (-w + t, d, z + H - .02), F(c), .015); m.box((w - t, -d + .015, z + foot - .02), (w, d, z + H - .02), F(c), .015); m.box((-w, -d + .015, z + foot - .02), (w, d, z + foot + .04), F(c), .015)
    if back: m.box((-w + .02, d - .04, z + foot), (w - .02, d - .005, z + H - .02), F(tone(c, .72)), .004)
    m.box((-w - .025, -d - .015, z + H - top), (w + .025, d, z + H), F(tone(c, 1.12)), .018)
def cupboard(m, W, D, H, c, glass=3, rows=2, low=2, seed=1, inside=('88b0c0', '7a9c58', 'c8d0d4')):
    """Glass doors with things behind them above, drawers below."""
    carcass(m, W, D, H, c); y = -D/2; z1 = H*.40; w = (W - .10)/glass; m.box((-W/2 + .05, y + .03, z1 - .02), (W/2 - .05, D/2 - .04, z1 + .03), F(c), .01); r = random.Random(seed)
    for i in range(low): x0 = -W/2 + .06 + i*(W - .12)/low; x1 = x0 + (W - .12)/low; drawer(m, x0 + .012, x1 - .012, y + .02, .14, z1*.60, F(tone(c, .92)), pull=F('d8b04c')); drawer(m, x0 + .012, x1 - .012, y + .02, z1*.60 + .025, z1 - .03, F(tone(c, 1.06)), pull=F('d8b04c'))
    for k in range(rows):
        z = z1 + .03 + k*(H - z1 - .1)/rows; h = (H - z1 - .1)/rows
        if k: m.box((-W/2 + .05, y + .06, z - .03), (W/2 - .05, D/2 - .04, z), F(tone(c, .85)), .006)
        x = -W/2 + .12
        while x < W/2 - .14:
            if r.random() < .5: m.lathe([(.05, 0), (.07, .02), (.075, h*.45), (.07, h*.45), (.06, .03), (0, .02)], (x, y + D*.55, z), F(r.choice(inside)), 12)
            else: m.lathe([(.04, 0), (.055, .015), (.05, h*.5), (.02, h*.62), (.02, h*.72), (0, h*.73)], (x, y + D*.55, z), F(r.choice(inside)), 12)
            x += .17
    for i in range(glass):
        x0 = -W/2 + .05 + i*w; k = dict(bevel=.008); a, b = z1 + .035, H - .07
        for p, q in (((x0 + .004, a), (x0 + .05, b)), ((x0 + w - .05, a), (x0 + w - .004, b)), ((x0 + .05, a), (x0 + w - .05, a + .045)), ((x0 + .05, b - .045), (x0 + w - .05, b))): m.box((p[0], y - .005, p[1]), (q[0], y + .03, q[1]), F(tone(c, 1.06)), **k)
        m.quad([(x0 + .06, y + .012, a + .05), (x0 + .09, y + .012, a + .05), (x0 + .16, y + .012, b - .05), (x0 + .13, y + .012, b - .05)], F('a4bcc4')); m.ball((x0 + (w - .028 if i % 2 == 0 else .028), y - .015, (a + b)/2), .016, F('d8b04c'), n=2)
def bookcase(m, W, D, H, c, rows=2, seed=1, colors=('4a90b8', '3c7898', 'b85c3c', 'c8b078', '5c8c50', '8c5c98')):
    carcass(m, W, D, H, c); y = -D/2; h = (H - .22)/rows
    for k in range(rows):
        z = .14 + k*h
        if k: m.box((-W/2 + .04, y + .03, z - .035), (W/2 - .04, D/2 - .03, z), F(c), .01)
        books(m, -W/2 + .07, W/2 - .07, y + .09, D/2 - .06, z, h - .10, [F(q) for q in colors], seed + k)
def drawers(m, W, D, H, c, front, n=3, across=1, pull='f0dc98', top=None):
    carcass(m, W, D, H, c, back=False); m.box((-W/2 + .03, -D/2 + .04, .1), (W/2 - .03, D/2 - .01, H - .05), F(tone(c, .7)), .004); h = (H - .20)/n; w = (W - .10)/across
    if top: m.box((-W/2 - .03, -D/2 - .02, H - .045), (W/2 + .03, D/2, H + .005), F(top), .016)
    for i in range(across):
        for k in range(n): x0 = -W/2 + .05 + i*w; z = .135 + k*h; m.box((x0 + .012, -D/2 - .01, z + .01), (x0 + w - .012, -D/2 + .05, z + h - .01), F(front), .016); m.box((x0 + .05, -D/2 - .018, z + .05), (x0 + w - .05, -D/2, z + h - .05), F(tone(front, 1.12)), .01); knob(m, x0 + w/2, -D/2 - .015, z + h*.52, F(pull), min(.18, w*.3))
def lowboard(m, W, D, H, c, top, doors=2):
    """A low board with drawers and open fields in turn."""
    w = W/2; d = D/2; m.box((-w + .03, -d + .05, 0), (w - .03, d, .07), F(tone(c, .55)), .01); m.box((-w, -d + .02, .05), (w, d, H - .04), F(tone(c, .62)), .015); m.box((-w - .02, -d - .01, H - .06), (w + .02, d, H), F(top), .02)
    n = doors*2; q = W/n
    for i in range(n):
        x = -w + i*q
        if i % 2 == 0: drawer(m, x + .03, x + q - .02, -d + .02, .09, H - .09, F(c), pull=F(tone(c, .5)))
        else: m.box((x + .02, -d + .012, .08), (x + q - .02, -d + .03, H - .08), F('3a2f30'), .006); m.box((x + .06, -d - .0, .10), (x + q - .10, -d + .05, .10 + (H-.18)*.45), F('8c9098'), .012)
def tv(m):
    c = F('30323e'); m.box((-1.0, -.08, .02), (1.0, .50, .13), c, .03); m.box((-.72, -.10, .10), (.72, .48, .30), F('d4d7de'), .035); m.box((-.60, -.115, .15), (.60, -.08, .22), F('5a5e6c'), .01); m.box((-.12, -.125, .165), (.12, -.10, .205), F('30323e'), .006)
    for s in (-1, 1): m.box((s*.86 - .13, -.05, .10), (s*.86 + .13, .40, .46), c, .03); m.cyl((s*.86, -.045, .28), (s*.86, -.075, .28), .085, F('6a6e7c'), 18, .01)
    m.box((-.20, .10, .26), (.20, .40, .50), c, .03); m.box((-1.24, .02, .46), (1.24, .22, 1.48), c, .045); m.box((-.85, .18, .56), (.85, .44, 1.38), c, .06); m.box((-1.10, .004, .60), (1.10, .05, 1.36), F('3f9fc8'), .012); m.box((-1.05, -.001, 1.06), (1.05, .03, 1.31), F('62b8d8'), .006); m.prism([(-1.05, .65), (-.2, .65), (.5, .90), (-1.05, .84)], -.003, .02, F('4c9c78'), .004); m.prism([(1.05, .65), (-.3, .65), (.35, .80), (1.05, .98)], -.005, .02, F('3f8a68'), .004); m.box((-1.22, .01, 1.45), (1.22, .23, 1.50), F('d4d7de'), .018); m.ball((1.14, .01, .53), .018, F('78d08c'), n=2)
def bed(m, W, L, wood, cloth, pillow, head=.95, foot=.55, sheet=None):
    """Head at +y, foot towards -y."""
    w, l = W/2, L/2; m.box((-w, l - .10, 0), (w, l, head), F(wood), .035); m.box((-w - .02, l - .13, head - .06), (w + .02, l + .02, head), F(tone(wood, 1.12)), .025); m.box((-w, -l, 0), (w, -l + .09, foot), F(wood), .035); m.box((-w - .02, -l - .02, foot - .05), (w + .02, -l + .11, foot), F(tone(wood, 1.12)), .02)
    for s in (-1, 1): m.box((s*(w - .05) - .035, -l + .05, .10), (s*(w - .05) + .035, l - .05, .34), F(tone(wood, .85)), .015)
    cushion(m, (-w + .06, -l + .08, .22), (w - .06, l - .10, .47), F(sheet or 'ece8dc'), .07); cushion(m, (-w + .02, -l + .06, .30), (w - .02, l - L*.34, .56), F(cloth), .09); cushion(m, (-w + .01, l - L*.42, .33), (w - .01, l - L*.29, .60), F(tone(cloth, 1.25)), .06); cushion(m, (-w*.66, l - L*.26, .44), (w*.66, l - .12, .63), F(pillow), .08)
def sofa(m, W, D, H, wood, cloth):
    w, d = W/2, D/2
    for s in (-1, 1): m.box((s*(w - .08) - .10, -d, 0), (s*(w - .08) + .10, d, H), F(wood), .035); m.box((s*(w - .08) - .12, -d - .02, H - .06), (s*(w - .08) + .12, d + .02, H + .02), F(tone(wood, 1.15)), .025)
    m.box((-w + .1, -d + .06, .06), (w - .1, d - .05, .22), F(tone(wood, .8)), .02); n = 2; q = (W - .36)/n
    cushion(m, (-w + .17, d - .30, .15), (w - .17, d - .01, H + .10), F(tone(cloth, .88)), .09)
    for i in range(n): x = -w + .18 + i*q; cushion(m, (x + .008, -d + .02, .18), (x + q - .008, d - .24, .44), F(cloth), .07); cushion(m, (x + .02, d - .36, .36), (x + q - .02, d - .16, H + .08), F(tone(cloth, 1.12)), .07)
def chair(m, c, high=.90, soft=True, metal='8c909a'):
    """A shell on four splayed legs."""
    for x in (-1, 1):
        for y in (-1, 1): m.cyl((x*.20, y*.17 - .05, .42), (x*.31, y*.27 - .05, .02), .025, F(metal), 8, .004); m.ball((x*.31, y*.27 - .05, .025), .032, F('4a4c58'), n=2)
    m.box((-.24, -.26, .37), (.24, .16, .42), F(metal), .015); cushion(m, (-.32, -.36, .40), (.32, .24, .49), F(c), .04); cushion(m, (-.26, -.31, .465), (.26, .16, .515), F(tone(c, 1.14)), .025); m.prism(rounded([(-.31, .50), (.31, .50), (.31, high), (-.31, high)], [.03, .03, .14, .14], 4), .19, .27, F(c), .03); m.prism(rounded([(-.23, .56), (.23, .56), (.23, high - .07), (-.23, high - .07)], [.03, .03, .10, .10], 4), .175, .20, F(tone(c, 1.14)), .012); m.box((-.05, .20, .38), (.05, .26, .56), F(metal), .012)
def sink(m, door='d87a34', top='d6d8dc', bowl=(-.28, .62), hob=(.62, -.12), L=((-.75, .25), (.25, .25), (.25, -.5), (1.0, -.5), (1.0, 1.0), (-.75, 1.0))):
    """The corner kitchen: an L of cupboards with a steel top; sink and hob on it."""
    L = list(L); s = F('a4a8b2'); slab(m, grow(L, -.07), .0, .12, F('4a4c58'), .01); slab(m, grow(L, -.03), .11, .80, F(tone(door, .70)), .012); slab(m, L, .78, .90, F(top), .025)
    for a, b in zip(L, L[1:] + L[:1]):      # doors on every side that shows
        M, n = along(a, b); k = max(1, round(n/.5)); w = (n - .08)/k
        for i in range(k): x = .04 + i*w; T = M; m.box((x + .012, .005, .17), (x + w - .012, .05, .74), F(door), .016, M=T); m.box((x + .06, -.004, .23), (x + w - .06, .02, .68), F(tone(door, 1.12)), .01, M=T); m.box((x + (w - .10 if i % 2 == 0 else .07), -.02, .48), (x + (w - .07 if i % 2 == 0 else .10), .01, .62), F('6a6470'), .006, M=T)
    x, y = bowl; m.box((x - .33, y - .22, .885), (x + .33, y + .22, .912), s, .012); m.box((x - .27, y - .16, .88), (x + .27, y + .16, .917), F('6c707c'), .01); m.lathe([(.03, 0), (.0, .004)], (x, y, .917), F('3a3c48'), 10); m.tube([(x + .06, y + .20, .90), (x + .06, y + .20, 1.12), (x + .06, y + .16, 1.17), (x + .06, y + .04, 1.17), (x + .06, y + .02, 1.12)], .022, F('c8ccd4'), 8)
    for q, c in ((-.05, 'c86050'), (.17, '5080b8')): m.lathe([(.03, 0), (.028, .05), (0, .055)], (x + q, y + .20, .90), F(c), 10)
    x, y = hob; m.box((x - .24, y - .24, .89), (x + .24, y + .24, .92), F('565a68'), .012); m.lathe([(.15, 0), (.15, .02), (.12, .02), (.12, .005), (.05, .005), (.05, .025), (0, .025)], (x, y, .918), F('30323c'), 20)
    for a in (45, 135): c, d = .20*math.cos(math.radians(a)), .20*math.sin(math.radians(a)); m.cyl((x - c, y - d, .955), (x + c, y + d, .955), .014, F('22242c'), 6)
def fridge(m):
    c = F('dfe3e8'); w = .44; m.box((-w, .02, .05), (w, .50, 1.86), F('c2c7d0'), .035); m.box((-w + .03, .03, 0), (w - .03, .47, .08), F('4a4c58'), .01)
    for a, b in ((.10, .60), (.63, .88), (.91, 1.84)): m.box((-w, -.03, a), (w, .06, b), c, .03)
    for z in (.54, .82): m.tube([(-.20, -.02, z), (-.20, -.06, z), (.20, -.06, z), (.20, -.02, z)], .014, F('8c909a'), 8)
    m.tube([(-.36, -.02, 1.02), (-.36, -.07, 1.02), (-.36, -.07, 1.38), (-.36, -.02, 1.38)], .016, F('8c909a'), 8); m.box((.08, -.038, 1.50), (.24, -.028, 1.66), F('f0d878'), .004); m.box((-.12, -.038, 1.42), (.02, -.028, 1.60), F('88b8d0'), .004); m.ball((.16, -.04, 1.655), .016, F('c9432e'), n=2)
def bin_(m, c='b8402f'):
    m.lathe([(.22, 0), (.25, .02), (.31, .40), (.345, .42), (.345, .50), (.30, .50), (.29, .44), (.22, .06), (0, .05)], (0, 0, .01), F(c), 24); m.lathe([(.283, .20), (.295, .21), (.305, .27), (.297, .28)], (0, 0, .01), F(tone(c, 1.15)), 24); m.ball((.04, -.03, .30), .13, F('e4e2da'), rough=.25, seed=3, n=2); m.ball((-.09, .06, .29), .11, F('d4dce4'), rough=.25, seed=5, n=2)
def wall_window(m, frame='5a4636'):
    """The homes' double window: wooden frame, two wings, sill."""
    c = frame; k = dict(bevel=.018)
    for a, b in (((-.88, .84), (.88, .95)), ((-.88, 1.98), (.88, 2.12)), ((-.88, .9), (-.76, 2.05)), ((.76, .9), (.88, 2.05))): m.box((a[0], -.14, a[1]), (b[0], 0, b[1]), F(c), **k)
    m.box((-.95, -.20, .80), (.95, 0, .87), F(tone(c, 1.15)), .02); m.box((-.93, -.16, 2.08), (.93, 0, 2.14), F(tone(c, 1.15)), .02); m.box((-.78, -.035, .92), (.78, -.02, 2.0), 'glass', 0)
    for s in (-1, 1):
        x0, x1 = (-.76, .0) if s < 0 else (0, .76)
        for a, b in (((x0, .95), (x0 + .055, 1.98)), ((x1 - .055, .95), (x1, 1.98)), ((x0, .95), (x1, 1.01)), ((x0, 1.92), (x1, 1.98))): m.box((a[0], -.09, a[1]), (b[0], -.03, b[1]), F(tone(c, 1.35)), .012)
        for u, v in ((.10, .20), (.42, .09)): p = x0 + .055 + u*.65; P = clip([(p, 1.01), (p + v, 1.01), (p + v + .30, 1.92), (p + .30, 1.92)], rect(x0 + .055, 1.01, x1 - .055, 1.92)); m.quad([(x, -.042, z) for x, z in P], 'window')
    m.box((-.035, -.115, 1.42), (.035, -.08, 1.54), F('d8b04c'), .01)
def picture(m, frame='8c6236'):
    m.box((-.50, -.10, .19), (.50, 0, 1.0), F(frame), .035); m.box((-.43, -.115, .26), (.43, -.08, .93), F(tone(frame, 1.25)), .02); m.box((-.37, -.12, .32), (.37, -.10, .87), F('f0ece0'), .006); m.box((-.30, -.125, .38), (.30, -.11, .81), F('8cc8e0'), .003); m.prism([(-.30, .38), (.30, .38), (.30, .55), (.10, .60), (-.12, .52), (-.30, .56)], -.129, -.11, F('6cae58'), .003); m.prism([(-.30, .38), (.30, .38), (.30, .46), (-.05, .47), (-.30, .43)], -.133, -.11, F('4c9450'), .003); m.prism(arc(.06, .69, .09, 0, 360, 14)[:-1], -.130, -.11, F('f2f4f2'), .003); m.prism(arc(.15, .67, .07, 0, 360, 14)[:-1], -.131, -.11, F('f2f4f2'), .003)
def stairs_down(m, rail='b05a34', step='d2b07c'):
    """The well of the stairs that go down towards the east; a low closed railing round it on three sides (x -1..0.75, y -1.06..1.06)."""
    m.box((-1.0, -.78, -1.32), (.46, .78, -1.22), F('3a3038'), 0); w = F(tone(rail, .62))
    for y in (-.80, .80): m.box((-1.0, y - .03, -1.3), (.5, y + .03, 0), w, 0)
    m.box((.44, -.8, -1.3), (.50, .8, 0), w, 0)
    for i in range(6): x = -1.0 + i*.24; z = -.13 - i*.19; m.box((x, -.77, z - .30), (x + .28, .77, z), F(step), .012); m.box((x + .19, -.77, z - .045), (x + .262, .77, z + .010), F(tone(step, .72)), .008)
    P = [(-1.0, .905), (.595, .905), (.595, -.905), (-1.0, -.905)]
    sweep(m, P, [(-.12, -.14), (.12, -.14), (.12, .10), (-.12, .10)], F(rail), soft=.02); sweep(m, P, [(-.155, .07), (.155, .07), (.155, .16), (-.155, .16)], F(tone(rail, 1.18)), soft=.03)
    for y in (-.905, .905): m.box((-1.06, y - .16, -.14), (-.82, y + .16, .22), F(tone(rail, 1.08)), .035)
def stairs_up(m, rail='b05a34', step='d8b888', side='dcc090'):
    """Stairs that rise towards the west (x 1..-1, 1.56 high) between two closed railings."""
    n = 8
    for i in range(n): x = 1.0 - (i+1)*.1875; z = .06 + (i+1)*.1875; m.box((x - .03, -.64, 0 if i == 0 else z - .30), (x + .1875, .64, z), F(step), .012); m.box((x + .125, -.64, z - .045), (x + .20, .64, z + .010), F(tone(step, .72)), .008)
    m.box((-.98, -.64, 1.30), (-.48, .64, 1.56), F(step), .012); m.box((-1.0, -.64, .0), (-.94, .64, 1.80), F(tone(rail, .6)), .01)
    for s in (-1, 1):
        a, b = sorted((s*.62, s*.86)); m.prism([(-1.0, 0), (.90, 0), (-.50, 1.40), (-1.0, 1.40)], a + .03, b - .03, F(side), .012); m.prism([(.80, 0), (1.0, 0), (1.0, .20), (-.46, 1.68), (-1.0, 1.68), (-1.0, 1.34), (-.54, 1.34)], a, b, F(rail), .025); c = (a + b)/2; m.prism([(1.03, .19), (1.03, .30), (-.46, 1.80), (-1.0, 1.80), (-1.0, 1.68), (-.50, 1.68)], c - .15, c + .15, F(tone(rail, 1.18)), .03)
        for i in range(3): x = -.86 + i*.42; h = 1.16 if i < 1 else 1.14 - (x + .5)*1.0; y = a + .015 if s < 0 else b - .015; m.box((x, y - .02, .12), (x + .32, y + .02, max(.22, h - .28)), F(tone(side, .9)), .012)
def stool_cushion(m, c='2c9cb8'): slab(m, rounded(rect(-.46, -.42, .46, .42), .14, 5), .0, .10, F(c), .045); slab(m, rounded(rect(-.36, -.32, .36, .32), .12, 5), .08, .125, F(tone(c, 1.18)), .03); m.lathe([(.045, 0), (.03, .018), (0, .02)], (0, 0, .122), F(tone(c, .75)), 12)
def desk(m, W, D, H, top, body, drawer_=None, pull='e4e4e8'):
    """Table top, two blocks of drawers, room for the knees between."""
    w, d = W/2, D/2; m.box((-w, -d, H - .06), (w, d, H), F(top), .02); b = min(.42, W*.3); m.box((-w + b, d - .05, H*.35), (w - b, d - .02, H - .05), F(tone(body, .7)), .006)
    for s in (-1, 1):
        x0, x1 = (-w + .03, -w + b) if s < 0 else (w - b, w - .03); m.box((x0, -d + .05, .0), (x1, d - .02, H - .05), F(body), .015); n = 2; h = (H - .16)/n
        for k in range(n): z = .06 + k*h; m.box((x0 + .02, -d + .03, z), (x1 - .02, -d + .06, z + h - .025), F(drawer_ or tone(body, 1.15)), .01); knob(m, (x0 + x1)/2, -d + .03, z + h*.5, F(pull), .12)
def computer(m, screen='2f9a9a', case='c8cad0'):
    """A desk computer: monitor, keyboard, mouse; stands on z = 0, looks towards -y."""
    c = F(case); m.box((-.14, .06, 0), (.14, .26, .03), F(tone(case, .8)), .01); m.cyl((0, .17, .02), (0, .17, .16), .04, F(tone(case, .7)), 10); m.box((-.34, .10, .12), (.34, .20, .60), c, .025); m.box((-.24, .17, .20), (.24, .30, .52), F(tone(case, .85)), .04); m.box((-.29, .085, .17), (.29, .12, .55), F('2c3a48'), .008); m.box((-.27, .080, .19), (.27, .10, .53), F(screen), .004)
    for i, w in enumerate((.38, .28, .34, .20)): m.box((-.22, .074, .45 - i*.07), (-.22 + w, .09, .478 - i*.07), F(tone(screen, 1.55)), .002)
    m.box((-.28, -.20, 0), (.20, -.03, .025), F(tone(case, 1.2)), .008); 
    for i in range(3): m.box((-.26, -.185 + i*.05, .02), (.18, -.150 + i*.05, .032), F(tone(case, .72)), .004)
    m.ball((.29, -.11, .012), .035, F(tone(case, 1.2)), (1, 1.4, .6), n=2)
def floor_lamp(m, shade='f2e2b0', wood='a87a44', H=1.66):
    m.lathe([(.22, 0), (.24, .03), (.20, .07), (.06, .10)], (0, 0, 0), F(wood), 20); m.lathe([(.035, .08), (.028, .5), (.045, .54), (.028, .58), (.028, H - .40)], (0, 0, 0), F(wood), 12); m.lathe([(.36, H - .42), (.37, H - .41), (.20, H - .02), (.18, H), (0, H + .005)], (0, 0, 0), F(shade), 24); m.lathe([(.372, H - .43), (.385, H - .42), (.375, H - .37), (.362, H - .365)], (0, 0, 0), F(tone(shade, .78)), 24); m.ball((0, 0, H - .30), .10, F('fff4d0'), n=2)
def lamp(m, shade='e08a48', foot='8a8c98', H=.80):
    m.lathe([(.16, 0), (.17, .02), (.13, .10), (.05, .16), (.035, H - .40), (0, H - .39)], (0, 0, 0), F(foot), 18); m.lathe([(.30, H - .40), (.31, H - .39), (.24, H - .12), (.10, H - .01), (0, H)], (0, 0, 0), F(shade), 22); m.lathe([(.305, H - .41), (.32, H - .40), (.31, H - .35), (.298, H - .345)], (0, 0, 0), F(tone(shade, 1.2)), 22)
def stove(m):
    """The old iron stove: feet, belly with a little door, chimney cap."""
    c = F('54444a'); c2 = F('6e5a5e'); e = F('c8a878')
    for a in range(4): x, y = .34*math.cos(math.radians(45 + 90*a)), .34*math.sin(math.radians(45 + 90*a)); m.cyl((x, y, .22), (x*1.2, y*1.2, 0), .045, c, 8)
    m.lathe([(.40, .18), (.50, .22), (.50, .30), (.42, .34), (.44, .60), (.40, .92), (.46, .95), (.46, 1.02), (.34, 1.06), (.27, 1.32), (.32, 1.35), (.32, 1.42), (.22, 1.46), (.20, 1.66), (.27, 1.70), (.27, 1.78), (0, 1.90)], (0, 0, 0), c, 8, start=22.5, smooth=False); m.lathe([(.465, .955), (.475, .985), (.465, 1.015)], (0, 0, 0), e, 8, start=22.5); m.lathe([(.325, 1.36), (.332, 1.385), (.325, 1.41)], (0, 0, 0), e, 8, start=22.5)
    m.box((-.17, -.47, .42), (.17, -.38, .76), c2, .03); m.box((-.11, -.485, .52), (.11, -.45, .66), F('e08a48'), .01)
    for i in range(3): m.box((-.12, -.50, .535 + i*.045), (.12, -.47, .555 + i*.045), c, .005)
    m.tube([(.13, -.47, .70), (.13, -.51, .70), (.13, -.51, .62)], .012, e, 6)
def bouquet(m, pot='c8ccd4', colors=('e8874c', 'eca070', 'e8c452', 'e06a4c'), H=.95, seed=2):
    m.lathe([(.10, 0), (.12, .02), (.16, .22), (.13, .32), (.16, .37), (.14, .37), (0, .34)], (0, 0, 0), F(pot), 20); r = random.Random(seed)
    for i in range(12): a = i*2.4; q = .30; leaf(m, (0, 0, .34), (math.cos(a)*q, math.sin(a)*q*.8, .42 + r.random()*.22), .05, F(('4c9a4c', '62ae50')[i % 2]), .15)
    for i in range(19):
        t = i/18; a = i*2.39996; q = math.sqrt(t)*.34; x, y, z = math.cos(a)*q, math.sin(a)*q*.75, H - .10 - t*t*.30; c = F(colors[i % len(colors)]); R = .085 + .015*r.random(); T = Matrix.Translation((x, y, z)) @ Matrix.Rotation(q*1.7, 4, V((-math.sin(a), math.cos(a), 0)))
        for k in range(5): b = 2*math.pi*k/5; m.ball((math.cos(b)*R*.62, math.sin(b)*R*.62, 0), R*.58, c, (1, 1, .55), n=1, M=T)
        m.ball((0, 0, .025), R*.36, F('f0d060' if i % 4 else 'b8643c'), (1, 1, .7), n=1, M=T); m.tube([(x, y, z), (x*.5, y*.5, .5), (0, 0, .33)], .008, F('4c8a44'), 5)
def table_8(m, wood='cc8a48', cloth='d8ecec'):
    """The eight-sided table with its laid cloth."""
    P = [(-1.25, -.78), (-.78, -1.25), (.78, -1.25), (1.25, -.78), (1.25, .78), (.78, 1.25), (-.78, 1.25), (-1.25, .78)]
    for x in (-1, 1):
        for y in (-1, 1): m.box((x*.80 - .10, y*.80 - .10, .0), (x*.80 + .10, y*.80 + .10, .66), F(tone(wood, .6)), .03)
    slab(m, grow(P, -.12), .56, .70, F(tone(wood, .75)), .01); slab(m, P, .68, .85, F(wood), .045); slab(m, grow(P, -.17), .84, .866, F(tone(cloth, .90)), .01); slab(m, grow(P, -.23), .85, .874, F(cloth), .008); slab(m, grow(P, -.42), .86, .879, F(tone(cloth, .92)), .004); slab(m, grow(P, -.46), .86, .884, F(cloth), .004)
def table_round(m, R=1.28, H=.88, wood='d8954e', cloth='d8685c'):
    for a in range(4): x, y = R*.55*math.cos(math.radians(45 + 90*a)), R*.55*math.sin(math.radians(45 + 90*a)); m.cyl((x, y, .7), (x*1.12, y*1.12, 0), .09, F(tone(wood, .6)), 10, .02)
    m.lathe([(R - .10, H - .22), (R - .02, H - .16), (R, H - .12), (R, H - .04), (R - .05, H), (0, H)], (0, 0, 0), F(wood), 40)
    for r, c, z in ((R*.76, tone(cloth, .85), .008), (R*.71, tone(cloth, 1.2), .014), (R*.56, cloth, .019), (R*.30, tone(cloth, 1.15), .024)): m.lathe([(r, 0), (r - .012, .006), (0, .006)], (0, 0, H + z - .006), F(c), 40)
def tea(m, c='e4e6ea'):
    """Pot and two cups."""
    k = F(c); g = F(tone(c, .8)); m.lathe([(.12, 0), (.15, .03), (.17, .14), (.13, .28), (.10, .32), (.13, .34), (.05, .40), (0, .41)], (0, .1, 0), k, 20); m.ball((0, .1, .43), .035, g, n=2); m.tube([(.15, .1, .12), (.26, .1, .18), (.31, .1, .32)], [.045, .032, .022], k, 8); m.tube([(-.14, .1, .28), (-.28, .1, .28), (-.29, .1, .12), (-.15, .1, .08)], .02, k, 8)
    for x, y in ((.12, -.35), (.55, -.12)): m.lathe([(.14, 0), (.15, .012), (.06, .016)], (x, y, 0), g, 18); m.lathe([(.05, .014), (.09, .05), (.10, .14), (.088, .14), (.07, .05), (0, .04)], (x, y, 0), k, 18); m.tube([(x - .09, y, .12), (x - .15, y, .11), (x - .14, y, .05), (x - .07, y, .045)], .012, k, 6)
def frame(m, a, b, y, w, c, deep=.05, M=None):
    """A frame around the field a..b (x, z) on the wall at y."""
    for p, q in (((a[0] - w, a[1] - w), (a[0], b[1] + w)), ((b[0], a[1] - w), (b[0] + w, b[1] + w)), ((a[0], a[1] - w), (b[0], a[1])), ((a[0], b[1]), (b[0], b[1] + w))): m.box((p[0], y - deep, p[1]), (q[0], y + .02, q[1]), c, .014, M=M)
def fireplace(m, W, D, H, brick='9c6450', stone='dcdce2'):
    """White mantel, iron grate, brick chimney; tools at its left."""
    w, d = W/2, D/2; S = F(stone); S2 = F(tone(stone, .86)); b = ['flat__' + q for q in (brick, tone(brick, 1.12), tone(brick, .86), 'b08a58')]; dark = F('38343c')
    m.box((-w, -d, 0), (w, d, .16), S, .03); f = -d + .30
    for s in (-1, 1): m.box((s*(w - .28) - .22, f, .12), (s*(w - .28) + .22, d, 1.12), S, .03); m.box((s*(w - .28) - .15, f - .025, .24), (s*(w - .28) + .15, f + .02, .98), S2, .015); m.box((s*(w - .28) - .26, f - .04, .12), (s*(w - .28) + .26, f + .1, .24), S, .02)
    m.box((-w + .1, f, .92), (w - .1, d, 1.20), S, .02); m.box((-w - .02, f - .14, 1.18), (w + .02, d, 1.34), S, .04); m.box((-w + .04, f - .07, 1.12), (w - .04, d, 1.20), S2, .02); m.box((-w + .5, d - .10, .1), (w - .5, d, .95), dark, 0)
    x0, x1 = -w + .5, w - .5      # the bricks around the fire
    for i in range(6):
        z = .16 + i*.13; m.box((x0, f + .03, z + .006), (x0 + .13, d - .1, z + .124), b[i % 3], .012); m.box((x1 - .13, f + .03, z + .006), (x1, d - .1, z + .124), b[(i+1) % 3], .012)
    for i in range(9): q = (x1 - x0)/9; m.box((x0 + i*q + .006, f + .03, .82), (x0 + (i+1)*q - .006, f + .2, .94), b[i*2 % 3], .012)
    for x in range(3): m.cyl((-.34 + x*.30, f + .42, .30), (-.10 + x*.26, f + .50, .33), .07, F('7a5438'), 10, .01)
    for i in range(5): x = -.52 + i*.26; m.tube([(x - .11, f + .20, .20), (x - .11, f + .20, .56), (x, f + .20, .64), (x + .11, f + .20, .56), (x + .11, f + .20, .20)], .018, dark, 6)
    for z in (.26, .48): m.cyl((-.64, f + .20, z), (.64, f + .20, z), .016, dark, 6, 0)
    m.box((-.56, d - .72, 1.32), (.56, d, 1.46), F('6a6c76'), .025); r = random.Random(4); y0 = d - .62; rows = 11      # chimney
    m.box((-.40, y0 + .03, 1.4), (.40, d, H), 'flat__' + tone(brick, .6), 0)
    for i in range(rows):
        z = 1.46 + i*(H - 1.46)/rows; h = (H - 1.46)/rows - .014
        for k in range(3): q = .86/3; o = (i % 2)*q/2; a, c = max(-.43, -.43 + k*q - o), min(.43, -.43 + (k+1)*q - o); m.box((a + .006, y0, z), (c - .006, y0 + .2, z + h), r.choice(b), .012)
        if i % 2: m.box((.43 - q/2 + .006, y0, z), (.43, y0 + .2, z + h), r.choice(b), .012)
        for s in (-1, 1): m.box((s*.34 - .09, y0 + .21, z), (s*.34 + .09, d, z + h), r.choice(b), .012)
    m.box((-.47, y0 - .04, H - .06), (.47, d, H + .06), F('6a6c76'), .025)
    x = -w + .10; y = -d - .06; m.lathe([(.17, 0), (.17, .03), (.04, .05)], (x, y, .0), dark, 16); m.cyl((x, y, 0), (x, y, 1.15), .016, dark, 6); m.ball((x, y, 1.18), .035, F('c8a050'), n=2); m.cyl((x - .13, y, 1.05), (x + .13, y, 1.05), .012, dark, 6)
    for s in (-1, 1): m.cyl((x + s*.11, y - .02, 1.03), (x + s*.11, y - .02, .40), .012, F('5a5a66'), 6); m.box((x + s*.11 - .055, y - .035, .18), (x + s*.11 + .055, y - .005, .42), F('5a5a66'), .012)
def small_table(m, W, D, H, top='e6e8ec', wood='9a6440'):
    w, d = W/2, D/2
    for x in (-1, 1):
        for y in (-1, 1): m.box((x*(w - .07) - .045, y*(d - .07) - .045, 0), (x*(w - .07) + .045, y*(d - .07) + .045, H - .05), F(wood), .015)
    m.box((-w + .06, -d + .04, H - .20), (w - .06, d - .04, H - .06), F(tone(wood, 1.1)), .012); m.box((-w, -d, H - .07), (w, d, H), F(top), .025); m.box((-w + .06, -d + .06, H - .01), (w - .06, d - .06, H + .006), F(tone(top, 1.12)), .005)
def round_cushion(m, c='5a8cd8', R=.48): m.lathe([(R*.9, 0), (R, .03), (R, .08), (R*.9, .125), (R*.3, .135), (.03, .118), (0, .115)], (0, 0, 0), F(c), 28); m.lathe([(R*.99, .046), (R*1.02, .056), (R*.99, .066)], (0, 0, 0), F(tone(c, 1.3)), 28); m.ball((0, 0, .12), .035, F(tone(c, .75)), (1, 1, .5), n=2)
def peas(m):
    """The green toy: four balls on two links."""
    P = [(-.32, -.16), (-.06, .16), (.02, -.20), (.30, .10)]; g = F('6cc83c')
    for a, b in ((0, 1), (1, 2), (2, 3)): m.cyl((*P[a], .13), (*P[b], .13), .055, F('b4c840'), 10)
    for x, y in P: m.ball((x, y, .15), .155, g, n=3)
def wheel(m, R=.44):
    """A keepsake of Nimbasa's big wheel, in its plane x-z, foot at z = 0."""
    t = F('6c98a4'); c = (0, 0, R + .14); m.box((-.36, -.14, 0), (.36, .14, .07), F('3c80b0'), .02)
    for s in (-1, 1): m.tube([(-.24, s*.08, .05), (0, s*.05, c[2]), (.24, s*.08, .05)], .018, F('4c7484'), 8)
    m.cyl((0, -.09, c[2]), (0, .09, c[2]), .05, F('d8d8de'), 14)
    for y in (-.035, .035): m.tube([(math.cos(a)*R*.80, y, c[2] + math.sin(a)*R*.80) for a in (2*math.pi*i/28 for i in range(29))], .012, t, 6)
    for i in range(8):
        a = 2*math.pi*(i + .5)/8; x, z = math.cos(a), math.sin(a); m.cyl((0, 0, c[2]), (x*R, 0, c[2] + z*R), .013, t, 6); T = Matrix.Translation((x*R, 0, c[2] + z*R - .03)); m.lathe([(0, -.075), (.055, -.07), (.075, -.02), (.075, .0)], (0, 0, 0), F('c05840'), 12, M=T); m.lathe([(.072, .0), (.072, .04)], (0, 0, 0), F('5a88b0'), 12, M=T); m.lathe([(.08, .04), (.06, .085), (0, .10)], (0, 0, 0), F('ececf0'), 12, M=T)
def daruma(m, R=.30):
    """The round red Darumaka doll."""
    m.ball((0, 0, R*.94), R, F('b83c34'), (1.04, 1, .96), n=4); o = F('f0a850')
    for s in (-1, 1):
        m.ball((s*.13, -R*.80, R*1.22), .085, F('4a2c30'), (1, .45, 1.1), n=3); m.ball((s*.13, -R*.87, R*1.24), .070, F('f4f4f4'), (1, .45, 1.1), n=3); m.ball((s*.12, -R*.985, R*1.24), .020, F('30303a'), (1, .6, 1), n=2)
        leaf(m, (s*.10, -.08, R*1.80), (s*.22, -.04, R*2.35), .05, F('f0c050'), 0); m.ball((s*.13, -R*.84, R*.50), .035, o, (1.4, .5, 1), n=2)
    m.ball((0, -R*.90, R*.90), .10, o, (1.3, .42, .75), n=3); m.ball((0, -R*.74, R*.28), .032, o, (1.4, .5, 1), n=2)
def office_chair(m, c='8870b8'):
    for i in range(5): a = math.radians(72*i + 18); m.tube([(0, 0, .14), (math.cos(a)*.34, math.sin(a)*.34, .07)], [.035, .022], F('5c5e6a'), 6); m.ball((math.cos(a)*.34, math.sin(a)*.34, .035), .035, F('34363e'), n=2)
    m.cyl((0, 0, .1), (0, 0, .42), .04, F('9a9ca8'), 10); cushion(m, (-.31, -.32, .40), (.31, .28, .52), F(c), .055); m.tube([(0, .20, .42), (0, .36, .46), (0, .36, .66)], .03, F('5c5e6a'), 8); m.prism(rounded([(-.29, .56), (.29, .56), (.29, .98), (-.29, .98)], .12, 4), .27, .36, F(c), .035); m.prism(rounded([(-.21, .62), (.21, .62), (.21, .92), (-.21, .92)], .09, 4), .255, .29, F(tone(c, 1.14)), .012)
def wall_map(m, W, H, deep=.06):
    """A framed map: land, rivers, towns as calm patches."""
    r = random.Random(7); m.box((-W/2, -deep, 0), (W/2, 0, H), F('34444c'), .025); a, b = W/2 - .10, H - .10; m.box((-a, -deep - .008, .10), (a, -.01, b), F('4c98ac'), .004)
    def patch(x, z, rx, rz, c, y, k=11):
        P = [(x + math.cos(t)*rx*(1 + .22*math.sin(3*t + x*9)), z + math.sin(t)*rz*(1 + .20*math.cos(2*t + z*7))) for t in (2*math.pi*i/(k*2) for i in range(k*2))]; P = clip(P, rect(-a, .10, a, b))
        if P: m.prism(P, -deep - y, -deep, F(c), .003)
    for x, z, rx, rz in ((-.72, .5, .36, .62), (-.12, .22, .30, .24), (0, .75, .30, .28), (.60, .62, .34, .66), (-.35, .95, .3, .2), (.3, .18, .2, .16)): patch(x*W/2.6, .1 + z*(b - .1)/1.0*.98, rx*W/2.6, rz*H/2, '4e8458', .022)
    for x, z, rx, rz in ((-.80, .72, .14, .22), (.04, .72, .13, .12), (.62, .82, .14, .22), (-.12, .28, .13, .09)): patch(x*W/2.6, .1 + z*(b - .1), rx*W/2.6, rz*H/2, 'c0b48c', .032)
    for x, z in ((-.62, .45), (.10, .50), (.55, .42), (-.2, .85)): m.box((x*W/2.6 - .06, -deep - .045, .1 + z*(b-.1)), (x*W/2.6 + .06, -deep, .1 + z*(b-.1) + .09), F('7090a8'), .008)
def lockers(m, W, D, H, n=4, c='b4bac4'):
    w = W/n; m.box((-W/2 + .02, -D/2 + .05, 0), (W/2 - .02, D/2, .10), F('5a5e6a'), .01); m.box((-W/2, -D/2 + .05, .08), (W/2, D/2, H - .02), F(tone(c, .82)), .02); m.box((-W/2 - .02, -D/2, H - .05), (W/2 + .02, D/2, H + .02), F(tone(c, 1.12)), .02)
    for i in range(n):
        x = -W/2 + i*w; m.box((x + .02, -D/2 - .005, .13), (x + w - .02, -D/2 + .06, H - .07), F(c), .022); m.box((x + w*.30, -D/2 - .02, H - .24), (x + w*.70, -D/2, H - .15), F('eceef0'), .008)
        for k in range(3): m.box((x + w*.28, -D/2 - .014, H - .40 - k*.06), (x + w*.72, -D/2, H - .375 - k*.06), F('6c7280'), .005)
        m.box((x + w*.14, -D/2 - .035, H*.44), (x + w*.23, -D/2, H*.56), F('5a5e6a'), .012)
def school_desk(m, W, D, H):
    """The pupils' desk, an L whose arm comes forward at the right, and its chair."""
    w, d = W/2, D/2; h = .66; L = [(w - W*.42, -d + .06), (w, -d + .06), (w, d), (-w, d), (-w, d - .66), (w - W*.42, d - .66)]
    slab(m, grow(L, -.03), h - .15, h - .05, F('44606e'), .012); slab(m, L, h - .06, h, F('6c8ea0'), .022); slab(m, grow(L, -.11), h - .02, h + .010, F('e2e4cc'), .006)
    for x, y in ((-w + .14, d - .52), (-w + .14, d - .14), (w - .14, d - .14), (w - .14, -d + .20), (w - W*.42 + .12, -d + .20)): m.cyl((x, y, 0), (x, y, h - .12), .035, F('a4a8b0'), 10, .006); m.cyl((x, y, 0), (x, y, .04), .055, F('5a5e6a'), 10, .01)
    c = On(m, place(-w + .42, -d + .38, 0, 180, (.92, .92, .92))); chair(c, '587e90', .92, metal='8c909a')
    m.box((-w + .40, d - .46, h + .008), (-w + .72, d - .22, h + .022), F('f2f0e6'), .004); m.cyl((-w + .80, d - .44, h + .02), (-w + .86, d - .20, h + .02), .010, F('d8a040'), 6, 0)
def teacher_desk(m, W, D, H):
    w, d = W/2, D/2; m.box((-w + .06, -d + .06, 0), (w - .06, d - .04, H - .14), F('d8b494'), .02); m.box((-w, -d, H - .16), (w, d, H), F('74482c'), .035); m.box((-w + .08, -d + .08, H - .02), (w - .08, d - .08, H + .008), F('8c5a38'), .006)
    n = 4; q = (W - .2)/n
    for i in range(n): m.box((-w + .1 + i*q + .02, -d + .045, .08), (-w + .1 + (i+1)*q - .02, -d + .09, H - .22), F('e4c4a4'), .014)
    m.box((-w + .9, -.22, H + .005), (-w + 1.25, .22, H + .02), F('f2f0e8'), .004, M=Matrix.Rotation(-.14, 4, 'Z'))
    for i in range(3): m.box((-w + .97, -.12 + i*.1, H + .02), (-w + 1.18, -.095 + i*.1, H + .024), F('8c909a'), 0, M=Matrix.Rotation(-.14, 4, 'Z'))
def board(m, W, H, deep=.12, face='1f5a4c'):
    """The blackboard: frame, chalk ledge; three balls that beat each other in turn, and a few quiet lines."""
    fr = F('a2a5b0'); m.box((-W/2 + .1, -.05, .1), (W/2 - .1, 0, H - .1), F(face), 0)
    frame(m, (-W/2 + .16, .16), (W/2 - .16, H - .16), 0, .16, fr, deep); m.box((-W/2 + .1, -deep - .08, .06), (W/2 - .1, -deep + .02, .12), F(tone('a2a5b0', 1.15)), .02)
    def line(x, z, l, c): m.box((x, -.058, z), (x + l, -.048, z + .05), F(c), .003)
    x0 = -W/2; P = [(x0 + 1.32, H*.76, 'd0483c'), (x0 + .90, H*.36, '3c6cc8'), (x0 + 1.74, H*.36, '5cb850')]
    for i, (x, z, c) in enumerate(P):
        m.ball((x, -.06, z), .13, F(c), (1, .45, 1), n=3); a, b = V((x, 0, z)), V((P[(i+2) % 3 if i else 2][0], 0, P[(i+2) % 3 if i else 2][1])); d = (b - a).normalized(); s = V((-d.z, 0, d.x)); p, q = a + d*.24, b - d*.24
        m.prism([((p + s*.035).x, (p + s*.035).z), ((p - s*.035).x, (p - s*.035).z), ((q - d*.14 - s*.035).x, (q - d*.14 - s*.035).z), ((q - d*.14 - s*.09).x, (q - d*.14 - s*.09).z), (q.x, q.z), ((q - d*.14 + s*.09).x, (q - d*.14 + s*.09).z), ((q - d*.14 + s*.035).x, (q - d*.14 + s*.035).z)], -.066, -.048, F('e0a0b4'), .004)
    for x, z, l, c in ((2.6, .72, .9, 'd890a8'), (3.8, .66, 1.1, '78b8a4'), (4.7, .50, .9, '78b8a4'), (5.8, .74, 1.3, 'd8c878'), (6.6, .44, 1.2, 'd890a8'), (2.8, .42, 1.4, '78b8a4')):
        if x + l < W - .3: line(x0 + x, H*z, l, c); line(x0 + x, H*z - .10, l*.7, c)
    m.box((W/2 - 2.1, -deep - .07, .12), (W/2 - 1.8, -deep + .0, .19), F('e09a40'), .015); m.box((W/2 - 1.6, -deep - .05, .12), (W/2 - 1.45, -deep - .02, .145), F('f2f2ee'), .006)
def clock(m, R=.44):
    m.cyl((0, 0, 0), (0, -.10, 0), R, F('8c909a'), 32, .02); m.cyl((0, -.08, 0), (0, -.112, 0), R*.88, F('f2f2ee'), 32, .004)
    for i in range(12): a = 2*math.pi*i/12; k = .10 if i % 3 == 0 else .05; m.box((-.014, -.12, R*.80 - k), (.014, -.108, R*.80), F('4a4e5a'), .003, M=Matrix.Rotation(a, 4, 'Y'))
    m.box((-.02, -.13, -.05), (.02, -.115, R*.48), F('3a3e4a'), .005, M=Matrix.Rotation(math.radians(-52), 4, 'Y')); m.box((-.013, -.135, -.06), (.013, -.12, R*.68), F('3a3e4a'), .004, M=Matrix.Rotation(math.radians(60), 4, 'Y')); m.cyl((0, -.11, 0), (0, -.145, 0), .03, F('c04c40'), 12, .005)
def speaker(m, W, H, D=.36):
    m.box((-W/2, -D, 0), (W/2, 0, H), F('d4ccc6'), .04); m.box((-W/2 + .07, -D - .012, .07), (W/2 - .07, -D + .02, H - .07), F('c0b8b2'), .015)
    for r, c, y in ((.24, '9a9698', .03), (.19, '6c6a72', .036), (.07, '9a9698', .06)): m.cyl((0, -D, H/2), (0, -D - y, H/2), r, F(c), 24, .008)
def trophy(m, H=2.78):
    """A pedestal with a plate; on it the school's shell emblem with its two points."""
    m.box((-.46, -.36, 0), (.46, .36, .10), F('b8bac4'), .02); m.box((-.40, -.30, .08), (.40, .30, 1.12), F('e4e4e8'), .025); m.box((-.47, -.37, 1.08), (.47, .37, 1.22), F('c4c6ce'), .03); m.box((-.26, -.325, .42), (.26, -.29, .92), F('f6f6f4'), .01)
    for i in range(4): m.box((-.18, -.332, .80 - i*.09), (.18 - .06*(i % 2), -.32, .83 - i*.09), F('9a9ca8'), .003)
    c = F('6c3c38'); c2 = F('84504a'); z = 1.98; m.prism([(-.10, 1.20), (.12, 1.20), (.34, 1.75), (-.22, 1.75)], -.10, .10, c, .03); m.prism([(.10, 2.42), (.38, 2.10), (.80, 2.62)], -.09, .09, c, .025); m.cyl((0, -.13, z), (0, .13, z), .46, c, 32, .04); m.cyl((0, -.17, z), (0, -.10, z), .34, c2, 32, .02); m.cyl((0, -.19, z), (0, -.15, z), .22, c, 28, .015); m.cyl((0, -.22, z), (0, -.17, z), .12, c2, 24, .015)
def poster(m, W, H, field, draw):
    m.box((-W/2, -.035, 0), (W/2, 0, H), F('f0eee8'), .008); m.box((-W/2 + .05, -.042, .05), (W/2 - .05, -.03, H - .05), F(field), .003); draw(m)
def door_leaf(m, W, H, c='b84c4c', side=1):
    m.box((-W/2, -.09, 0), (W/2, 0, H), F(c), .018); m.box((-W/2 + .14, -.108, H*.55), (W/2 - .14, -.08, H - .16), F(tone(c, 1.14)), .012); m.box((-W/2 + .14, -.108, .14), (W/2 - .14, -.08, H*.42), F(tone(c, 1.14)), .012); m.box((side*(W/2 - .12) - .035, -.15, H*.44), (side*(W/2 - .12) + .035, -.08, H*.60), F('d4d6dc'), .014)
def make(things):
    """Builds {name: function(Model)}, all or those named on the command line."""
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for n, build in things.items():
        if not a or n in a: clear(); m = Model(n); build(m); m.save()
