"""Parts all houses share (houses_52.py, houses_53.py, houses_55.py). Walls are made facing south (outside at y, x to the right) and moved by M: E, W, N = the other sides:
an east wall at x = 2.8 is y = -2.8 with M=E and runs along x = north; a west wall at x = -1.8 is y = -1.8 with M=W and runs along x = -north; a north wall at y = 2.6 is y = -2.6 with M=N and runs along x = -east."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
E, W, N = around(90), around(-90), around(180); FLAT = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))      # FLAT: a wall laid down, its outside up: (x, y, z) -> (x, z, -y)
OUT_S = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))      # a lathe's axis turned to the south: height -> out of the wall, y -> up
def put(x, y, z=0, M=None): T = Matrix.Translation((x, y, z)); return T @ M if M else T
def join(*M):
    r = Matrix()
    for m in M: r = r @ m if m else r
    return r

def soft(P, r=.04, n=2, closed=False):
    """A line with its corners rounded (points of 2 numbers)."""
    P = [V((*p, 0)) for p in P]; out = []; L = len(P)
    for i, p in enumerate(P):
        if not closed and i in (0, L - 1): out.append(tuple(p.xy)); continue
        a, b = P[i-1] - p, P[(i+1) % L] - p; q = r[i] if isinstance(r, (list, tuple)) else r; q = min(q, a.length*.45, b.length*.45)
        if q < .002 or a.angle(b) > 3.08: out.append(tuple(p.xy)); continue
        a, b = p + a.normalized()*q, p + b.normalized()*q
        for k in range(n + 1): t = k/n; out.append(tuple((a*(1-t)**2 + p*2*t*(1-t) + b*t*t).xy))
    return out
def sweep(m, path, profile, mat, closed=True, z=0, M=None, caps=True, **k):
    """A profile [(out, up)] along a line on the plan. The plan runs anticlockwise seen from above (the outside on its right); the profile runs up on the outside, then inwards."""
    P = [V((p[0], p[1], 0)) for p in path]; L = len(P); bm = bmesh.new(); R = []
    for i, p in enumerate(P):
        a = (p - P[i-1]).normalized() if closed or i else None; b = (P[(i+1) % L] - p).normalized() if closed or i < L - 1 else None; a, b = a or b, b or a
        o = V((a.y, -a.x, 0)) + V((b.y, -b.x, 0)); o = o/max(o.length_squared/2, .3); R.append([bm.verts.new((p.x + o.x*u, p.y + o.y*u, z + w)) for u, w in profile])
    for i in range(L if closed else L - 1):
        A, B = R[i], R[(i+1) % L]
        for j in range(len(profile) - 1):
            if (A[j].co - A[j+1].co).length + (B[j].co - B[j+1].co).length > 1e-5: bm.faces.new((A[j], B[j], B[j+1], A[j+1]))
    if not closed and caps and len(profile) > 2: bm.faces.new(R[0]); bm.faces.new(R[-1][::-1])
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges); return m.add(bm, mat, M=M, **k)
def plate(m, path, z, mat, M=None, **k):
    """A flat floor or lid, seen from above."""
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new((*p[:2], z)) for p in path]); f.normal_update()
    if f.normal.z < 0: bmesh.ops.reverse_faces(bm, faces=[f])
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); return m.add(bm, mat, M=M, **k)
def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def disc(m, at, r, depth, mat, n=24, M=None, soft_by=.02, **k):
    """A round plate on a wall facing south; at = (x, y of the wall, z)."""
    s = min(soft_by, depth*.45, r*.3); return m.lathe([(r, 0), (r, depth - s), (r - s*.3, depth - s*.3), (r - s, depth), (0, depth)], (0, 0, 0), mat, n, M=join(M, put(*at), OUT_S), **k)
def ring(m, at, r0, r1, depth, mat, n=24, M=None, start=0, turn_by=360, **k):
    s = min(depth, r1 - r0)*.25; return m.lathe([(r1, 0), (r1, depth - s), (r1 - s, depth), (r0 + s, depth), (r0, depth - s), (r0, 0)], (0, 0, 0), mat, n, start=start, turn_by=turn_by, M=join(M, put(*at), OUT_S), **k)
def emblem(m, at, r, depth, light, dark, M=None, n=28):
    """The Poke Ball sign, as shapes: a round plate, two half shells, a ring and a button."""
    disc(m, at, r, depth*.45, dark, n, M); x, y, z = at
    for s in (6, 186): ring(m, (x, y - depth*.4, z), r*.40, r*.93, depth*.6, light, n//2, M, s, 168)
    disc(m, (x, y - depth*.4, z), r*.25, depth*.75, light, 16, M)

# ---- walls
def _uneven(m, per, vary, r, make):
    """Every part of so many points (a stone, a tile) gets its own small shade."""
    a = len(m.bm.verts); make(); m.bm.verts.ensure_lookup_table()
    for i in range(a, len(m.bm.verts), per):
        d = r.random()*vary
        for v in m.bm.verts[i:i + per]: v[m.dark] = d
def _free(a, b, z0, z1, holes, gap=0):
    """What of a..b is left between the heights z0 and z1 beside the holes (x0, z0, x1, z1)."""
    left = [(a, b)]
    for h in holes:
        if h[1] >= z1 - .004 or h[3] <= z0 + .004: continue
        left = [q for u, v in left for q in ((u, min(v, h[0] - gap)), (max(u, h[2] + gap), v)) if q[1] - q[0] > .02]
    return left
def around_holes(holes, by): return [h if len(h) > 4 else (h[0] - by, h[1] - by, h[2] + by, h[3] + by) for h in holes]      # stones end where the casing begins: a corner hidden under it would shade the whole stone
def quoin_holes(x0, x1, z0, z1, first, high=.29, long=.42, short=.26):
    """The places quoins() takes on a wall from x0 to x1 (a fifth number: exact, not widened). first: True for the walls that run along x."""
    n = round((z1 - z0)/high); h = (z1 - z0)/n; L = lambda j: (long if (j % 2 == 1) == first else short) - .004; return [q for j in range(n) for q in ((x0 - 1, z0 + j*h, x0 + L(j), z0 + (j+1)*h, 0), (x1 - L(j), z0 + j*h, x1 + 1, z0 + (j+1)*h, 0))]
def plain(m, make):
    """What make() adds takes no shade from its corners: for large faces whose corners are hidden under other parts."""
    a = len(m.bm.verts); make(); m.bm.verts.ensure_lookup_table()
    for i in range(a, len(m.bm.verts)): m.bent[i] = (None, (1, 1, 1))
def wall(m, x0, x1, z0, z1, y, mat, holes=(), M=None, **k):
    """The plain face of a wall with openings."""
    Z = sorted({z0, z1, *(z for h in holes for z in (h[1], h[3]) if z0 < z < z1)}); bm = bmesh.new()
    for a, b in zip(Z, Z[1:]):
        for u, v in _free(x0, x1, a, b, holes): bm.faces.new([bm.verts.new(p) for p in ((u, y, a), (v, y, a), (v, y, b), (u, y, b))])
    return m.add(bm, mat, M=M, **k)
def blocks(m, x0, x1, z0, z1, y, mats, holes=(), size=(.44, .24), depth=.035, gap=.014, edge=.018, seed=1, M=None, bond=.5, odd=.0, shape=None, skip=0, vary=.09, under=.075):
    """Stones or bricks in courses, each one a part that stands out of the wall by depth. mats: some colours, mixed. shape(x, z): False where the wall is not. odd: how uneven they are."""
    holes = around_holes(holes, under); r = random.Random(seed); rows = max(1, round((z1 - z0)/size[1])); B = {}; h = (z1 - z0)/rows
    for j in range(rows):
        a, b = z0 + j*h, z0 + (j+1)*h; n = max(1, round((x1 - x0)/size[0])); w = (x1 - x0)/n; X = [x0 + w*(i + (bond if j % 2 else 0)) for i in range(0 if j % 2 else 1, n)]; X = [x0] + [x + r.uniform(-.12, .12)*w*(odd > 0) for x in X if x0 + .03 < x < x1 - .03] + [x1]
        for u, v in zip(X, X[1:]):
            c = r.choice(mats); skipped = r.random() < skip
            for u0, v0 in _free(u, v, a, b, holes):
                if v0 - u0 < .05 or skipped or (shape and not (shape(u0, b) and shape(v0, b) and shape(u0, a) and shape(v0, a))): continue
                g = gap/2; d = depth*(1 + r.uniform(-.35, .35)); e = min(edge, (v0 - u0)*.3, h*.3); q = lambda: r.uniform(-1, 1)*odd*h; bm = B.setdefault(c, bmesh.new())
                p = [(u0 + g, a + g), (v0 - g, a + g), (v0 - g, b - g), (u0 + g, b - g)]; t = [(u0 + g + e, a + g + e), (v0 - g - e, a + g + e), (v0 - g - e, b - g - e), (u0 + g + e, b - g - e)]
                A = [bm.verts.new((s, y + .004, w_)) for s, w_ in p]; D = [bm.verts.new((s + q()*.5, y - d, w_ + q()*.5)) for s, w_ in t]
                bm.faces.new(D)
                for i in range(4): k = (i+1) % 4; bm.faces.new((A[i], A[k], D[k], D[i]))
    for c, bm in B.items(): _uneven(m, 8, vary, r, lambda: m.add(bm, c, M=M))
    return m
def boards(m, x0, x1, z0, z1, y, mats, holes=(), high=.2, out=.035, M=None, seed=1, length=99, shape=None, turn=False, vary=.10, under=.07):
    """Lapped boards: each stands out at its lower edge. shape(z) -> (x0, x1): for gables. mats: the colours, mixed."""
    holes = around_holes(holes, under); r = random.Random(seed); n = max(1, round((z1 - z0)/high)); h = (z1 - z0)/n; B = {}
    for j in range(n):
        a, b = z0 + j*h, z0 + (j+1)*h; lo, hi = shape(b) if shape else (x0, x1); lo, hi = max(lo, x0), min(hi, x1); L = [lo]
        while hi - L[-1] > length*1.4: L.append(L[-1] + length*r.uniform(.7, 1.1))
        L.append(hi)
        for u, v in zip(L, L[1:]):
            c = r.choice(mats)
            for u0, v0 in _free(u, v, a, b, holes):
                bm = B.setdefault(c, bmesh.new()); g = .004; e = min(.012, h*.12); S = [(y + .01, a), (y - out*.8, a), (y - out, a + e), (y - out*.96, a + e*2.2), (y - .006, b - .001), (y + .01, b)]; A = [bm.verts.new((u0 + g, *p)) for p in S]; C = [bm.verts.new((v0 - g, *p)) for p in S]
                for i in range(5): bm.faces.new((A[i], A[i+1], C[i+1], C[i]))
                bm.faces.new(A); bm.faces.new(C[::-1])
    for c, bm in B.items(): bmesh.ops.recalc_face_normals(bm, faces=bm.faces); _uneven(m, 12, vary, r, lambda: m.add(bm, c, M=M, turn=turn))
    return m
def quoins(m, x, y, z0, z1, mats, sx=1, sy=1, high=.29, long=.42, short=.26, out=.05, seed=1):
    """Corner stones: x, y the wall's corner; the house lies towards sx, sy (+1 or -1 on the plan)."""
    r = random.Random(seed); n = round((z1 - z0)/high); h = (z1 - z0)/n
    for j in range(n):
        a, b = (long, short) if j % 2 else (short, long); o = out + r.uniform(-.006, .008); m.box((x - sx*o, y - sy*o, z0 + j*h + .006), (x + sx*a, y + sy*b, z0 + (j+1)*h - .006), mats[j % len(mats)], .022, segments=1)

# ---- windows
def window(m, x, z, w, h, y, casing, sash, glass='window', M=None, bars=(1, 2), edge=.085, deep=.09, out=.05, sill=True, head=False, arch=0, thin=.024, frame=.05, shutters=None, ajar=14, louvre=None):
    """x: the middle, z: the foot of the opening. Casing on the wall, reveal, sash set back by deep, glass behind it. The wall needs a hole of w x h (hole()). arch: how much the top is round."""
    k = dict(M=M); x0, x1, z0, z1 = x - w/2, x + w/2, z, z + h; b = .014
    def top(o):      # the upper edge of the opening, widened by o, from right to left
        if not arch: return [(x1 + o, z1 + o), (x0 - o, z1 + o)]
        n = 10; return [(x + (w/2 + o)*math.cos(math.pi*i/n), z1 - arch + (arch + o)*math.sin(math.pi*i/n)) for i in range(n + 1)]
    def frame_of(o, i, ya, yb, mat, foot=0, skip=0):      # a flat frame between two outlines
        A = [(x0 - o, z0 - foot), (x1 + o, z0 - foot)] + top(o); C = [(x0 + i, z0 + (i if not foot else 0)), (x1 - i, z0 + (i if not foot else 0))] + top(-i); bm = bmesh.new(); n = len(A); R = [[bm.verts.new((p[0], yy, p[1])) for p in L] for L, yy in ((A, yb), (A, ya + b), ([(a[0] + (c[0]-a[0])*min(1, b/max(.01, abs(c[0]-a[0]) + abs(c[1]-a[1]))), a[1] + (c[1]-a[1])*min(1, b/max(.01, abs(c[0]-a[0]) + abs(c[1]-a[1])))) for a, c in zip(A, C)], ya), ([(c[0] + (a[0]-c[0])*min(.4, b/max(.01, abs(c[0]-a[0]) + abs(c[1]-a[1]))), c[1] + (a[1]-c[1])*min(.4, b/max(.01, abs(c[0]-a[0]) + abs(c[1]-a[1])))) for a, c in zip(A, C)], ya), (C, ya + b), (C, yb))]
        for P, Q in zip(R[skip:], R[skip + 1:]):
            for t in range(n): u = (t+1) % n; bm.faces.new((P[t], P[u], Q[u], Q[t]))
        m.add(bm, mat, **k)
    frame_of(edge, 0, y - out, y + deep, casing); frame_of(0, frame, y + deep*.45, y + deep + .03, sash, skip=1)
    gy = y + deep + .012; P = [(x0, z0), (x1, z0)] + top(0); m.quad([(p[0], gy, p[1]) for p in P], glass, M=M)
    gx0, gx1, gz0, gz1 = x0 + frame, x1 - frame, z0 + frame, z1 - frame
    for i in range(1, bars[0]): c = gx0 + (gx1 - gx0)*i/bars[0]; m.box((c - thin, y + deep*.55, gz0 - .01), (c + thin, gy + .01, gz1 + .01), sash, .006, segments=1, **k)
    for q in (bars[1] if isinstance(bars[1], (list, tuple)) else [i/bars[1] for i in range(1, bars[1])]): c = gz0 + (gz1 - gz0)*q; m.box((gx0 - .01, y + deep*.5, c - thin), (gx1 + .01, gy + .01, c + thin), sash, .006, segments=1, **k)
    if sill: m.box((x0 - edge - .04, y - out - .06, z0 - edge*.7 - .05), (x1 + edge + .04, y + .02, z0 - edge*.7 + .015), casing, .016, **k)
    if head: m.box((x0 - edge - .03, y - out - .035, z1 + edge - .01), (x1 + edge + .03, y + .02, z1 + edge + .06), casing, .016, **k)
    if shutters:
        sw = w*.5
        for s in (-1, 1):
            H = join(M, put(x + s*(w/2 + edge + .01), y - out*.5, 0), Matrix.Rotation(math.radians(-s*ajar), 4, 'Z')); shutter(m, 0 if s > 0 else -sw, sw, z0 - edge*.6, z1 + edge*.6, shutters, louvre, H)
def shutter(m, x, w, z0, z1, mat, inner, M=None, panels=3):
    """A shutter leaf: a frame, and slats in every field."""
    st = .045; m.box((x, -.04, z0), (x + st, 0, z1), mat, .009, M=M, segments=1); m.box((x + w - st, -.04, z0), (x + w, 0, z1), mat, .009, M=M, segments=1); H = (z1 - z0 - st)/panels
    for i in range(panels + 1): m.box((x + st - .005, -.036, z0 + i*H), (x + w - st + .005, -.002, z0 + i*H + st), mat, .007, M=M, segments=1)
    m.box((x + st, -.014, z0 + st), (x + w - st, -.004, z1 - st), inner or mat, 0, M=M)
    for i in range(panels):
        n = max(2, round((H - st)/.075))
        for j in range(n): c = z0 + i*H + st + (j + .5)*(H - st)/n; m.quad([(x + st, -.032, c - .026), (x + w - st, -.032, c - .026), (x + w - st, -.012, c + .022), (x + st, -.012, c + .022)], inner or mat, M=M)
def hole(x, z, w, h): return (x - w/2, z, x + w/2, z + h)

# ---- roofs
def tiles(m, a, b, c, d, mat, tile=(.30, .28), thick=.045, seed=1, vary=.17):
    """kit's tiles, each with a shade of its own; mat may be a list: the tiles' colours, mixed (repeat one to have more of it)."""
    mats = mat if isinstance(mat, (list, tuple)) else [mat]; r = random.Random(seed); base = len(m.bm.verts); _uneven(m, 9, vary, r, lambda: m.tiles(a, b, c, d, mats[0], tile, thick, seed))
    if len(mats) > 1:
        for i in range(base, len(m.bm.verts), 9):
            k = m.mat(r.choice(mats))
            for f in {f for v in m.bm.verts[i:i + 9] for f in v.link_faces}: f.material_index = k
def slope(m, side, xe, ze, xc, zc, y0, y1, mat, slab, barge, tile=(.30, .28), seed=1, verge=True, high=.17, thick=.05, back=True):
    """One side of a roof whose ridge runs north: from the eaves (xe, ze) to the ridge (xc, zc); side -1 looks west, 1 east. slab: the board below, barge: the boards along its front and back edge."""
    A = [(xe, y1, ze), (xe, y0, ze), (xc, y0, zc), (xc, y1, zc)] if side < 0 else [(xe, y0, ze), (xe, y1, ze), (xc, y1, zc), (xc, y0, zc)]; tiles(m, *A, mat, tile, thick, seed)
    m.prism([(xe, ze), (xe + side*.0, ze - .07), (xc, zc - .07), (xc, zc)], y0 + .02, y1 - .02, slab, .008)
    for y, s in ((y0, 1), (y1, -1)) if back else ((y0, 1),):
        m.prism([(xe + side*.02, ze - .0), (xe + side*.02, ze - high), (xc, zc - high - .02), (xc, zc + .0)], y - s*.02, y + s*.05, barge, .012)
        if verge: cap(m, (xe, y + s*.03, ze + thick*.8), (xc, y + s*.03, zc + thick*.8), verge if isinstance(verge, str) else mat if isinstance(mat, str) else mat[0], .055, .3)
def dome(m, path, centre, z0, high, mat, n=5, power=1.0, top=.0, **k):
    """A round lid over a plan."""
    c = V((*centre, 0)); bm = bmesh.new(); R = []
    for j in range(n + 1): t = math.pi/2*j/n; q = max(top, math.cos(t)**power) if j < n or top else 0; R.append([bm.verts.new(c.lerp(V((*p, 0)), q) + V((0, 0, z0 + high*math.sin(t)))) for p in path] if q else [bm.verts.new(c + V((0, 0, z0 + high)))])
    for P, Q in zip(R, R[1:]):
        for i in range(len(P)): j = (i+1) % len(P); bm.faces.new((P[i], P[j], Q[j], Q[i]) if len(Q) > 1 else (P[i], P[j], Q[0]))
    if top: bm.faces.new(R[-1])
    return m.add(bm, mat, **k)
def skin(m, rings, mat, closed=False, **k):
    """A surface through rows of points (all of the same number); closed: every row is a ring."""
    bm = bmesh.new(); R = [[bm.verts.new(p) for p in q] for q in rings]; n = len(R[0])
    for P, Q in zip(R, R[1:]):
        for i in range(n if closed else n - 1): j = (i+1) % n; bm.faces.new((P[i], P[j], Q[j], Q[i]))
    return m.add(bm, mat, **k)
def hull(m, points, mat, bevel=.03, M=None, **k):
    """The solid round some points."""
    bm = bmesh.new(); v = [bm.verts.new(p) for p in points]; q = bmesh.ops.convex_hull(bm, input=v); bmesh.ops.delete(bm, geom=list({g for g in q['geom_interior'] + q['geom_unused'] if isinstance(g, bmesh.types.BMVert)}), context='VERTS'); bmesh.ops.dissolve_limit(bm, angle_limit=.02, verts=bm.verts, edges=bm.edges); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return m.add(bm, mat, bevel, M=M, **k)
def truss(m, points, w, mat, up=(0, 0, 1), bay=.5, r=.028):
    """A lattice girder along points: four bars, and crossed struts on its sides. up: roughly where its top looks."""
    P = [V(p) for p in points]; Q = [P[0]]
    for a, b in zip(P, P[1:]): k = max(1, round((b - a).length/bay)); Q += [a.lerp(b, i/k) for i in range(1, k + 1)]
    rows = []
    for i, p in enumerate(Q): d = (Q[min(i + 1, len(Q) - 1)] - Q[max(i - 1, 0)]).normalized(); s = d.cross(V(up)).normalized()*w/2; u = s.cross(d).normalized()*w/2; rows.append([p + s*a + u*b for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for j in range(4): m.tube([q[j] for q in rows], r, mat, 5)
    for i, (A, B) in enumerate(zip(rows, rows[1:])):
        for j in range(4): k = (j + 1) % 4; m.cyl(A[j] if i % 2 else A[k], B[k] if i % 2 else B[j], r*.62, mat, 4, 0)
def edge_of(p, q):
    """Where a wall from p to q (plan, anticlockwise) stands: x along it from p, its outside at y = 0."""
    p, q = V((*p, 0)), V((*q, 0)); return Matrix.Translation(p) @ Matrix.Rotation(math.atan2(q.y - p.y, q.x - p.x), 4, 'Z'), (q - p).length
def cap(m, a, b, mat, r=.085, step=.3, lift=0, n=8):
    """A row of round tiles along a ridge or hip."""
    a, b = V(a), V(b); L = (b - a).length; k = max(1, round(L/step)); d = (b - a)/k
    for i in range(k): p = a + d*i + V((0, 0, lift)); m.cyl(p - d*.04, p + d*1.10 - V((0, 0, .016)), r*1.06, mat, n, .012, r2=r*.86, segments=1)
def gutter(m, a, b, mat, r=.06, pipe=None):
    """An open half pipe along the eaves from a to b, with brackets; pipe: how far down a downpipe runs at the end b."""
    a, b = V(a), V(b); d = (b - a).normalized(); o = V((d.y, -d.x, 0)); L = (b - a).length; bm = bmesh.new(); S = [(math.cos(t)*r, math.sin(t)*r) for t in [math.pi*(1 + i/7) for i in range(8)]]; S = S + [(x*.80, z*.80) for x, z in S[::-1]]; R = [[bm.verts.new(p + o*x + V((0, 0, z))) for x, z in S] for p in (a, b)]
    for i in range(len(S)): j = (i+1) % len(S); bm.faces.new((R[0][i], R[0][j], R[1][j], R[1][i]))
    bm.faces.new(R[0]); bm.faces.new(R[1][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); m.add(bm, mat)
    if pipe: p = b - d*.12 + V((0, 0, -r)); q = p - o*.10; m.tube([p, p - V((0, 0, .06)), q - V((0, 0, .16)), q - V((0, 0, pipe - .08)), q + o*.07 - V((0, 0, pipe))], .034, mat, 8)
def chimney(m, x, y, z0, z1, w, mats, stone, d=None, pot=None, seed=1, back=None):
    """Bricks, a stone collar that steps out, a dark flue."""
    d = d or w; h = (z1 - z0)
    if back: m.box((x - w/2 + .012, y - d/2 + .012, z0), (x + w/2 - .012, y + d/2 - .012, z1 - .20), back, .01)
    for M, a, b, f in ((None, x - w/2, x + w/2, y - d/2), (E, y - d/2, y + d/2, -(x + w/2)), (W, -(y + d/2), -(y - d/2), x - w/2), (N, -(x + w/2), -(x - w/2), -(y + d/2))): blocks(m, a, b, z0, z1 - .26, f + .012, mats, size=(.2, .1), depth=.022, gap=.012, edge=.01, seed=seed, M=M)
    sweep(m, soft(rect(x - w/2, y - d/2, x + w/2, y + d/2), .02, 1, True), soft([(-.02, -.27), (.07, -.27), (.07, -.17), (.035, -.13), (.035, -.03), (.0, .0), (-.13, .0), (-.13, -.14)], .014, 1), stone, z=z1); plate(m, rect(x - w/2 + .11, y - d/2 + .11, x + w/2 - .11, y + d/2 - .11), z1 - .12, 'flat__1c1e26')
    if pot: m.lathe([(.10, -.12), (.10, .16), (.13, .18), (.13, .23), (.08, .23), (.08, .1)], (x, y, z1), pot, 12)

def incline(x, y, z, y1, z1):
    """Lays a wall (outside at y = 0, foot at z = 0) on a slope that looks south: from the eaves (y, z) up to (y1, z1). Returns the matrix and the slope's length."""
    return put(x, y, z, Matrix.Rotation(-math.atan2(y1 - y, z1 - z), 4, 'X')), math.hypot(y1 - y, z1 - z)
# ---- plants
def leaves(m, spots, length, width, droop=.6, seed=1, ramp='leaf_ramp', high=2.0):
    """Round hanging leaves, the trees' own. spots: (place, outward, tone 0..1)."""
    from foliage import leaf, finish
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('u'); bent = {}; r = random.Random(seed)
    for at, out, tone in spots:
        at, out = V(at), V(out).normalized(); side = V((-out.y, out.x, 0)); side = side.normalized() if side.length > .05 else V((1, 0, 0)); k = r.uniform(.85, 1.15); leaf(bm, uv, at, out, side, length*k, width*k, droop*r.uniform(.8, 1.2), min(.97, max(.03, tone + r.uniform(-.05, .05))), bent, at - out*.4 - V((0, 0, .2)), r.random())
    finish(m, bm, bent, ramp, high)

# ---- fittings
def baluster(m, x, y, z0, z1, mat, r=.034, n=8, M=None):
    h = z1 - z0; m.lathe([(r*.95, 0), (r*.95, h*.08), (r*.55, h*.13), (r*1.1, h*.32), (r*.95, h*.45), (r*.5, h*.66), (r*.5, h*.84), (r*.95, h*.90), (r*.95, h)], (x, y, z0), mat, n, M=M)
def balustrade(m, a, b, z0, z1, mat, gap=.15, post=.1, ends=(True, True), knob=True, r=.034, top=.05, rail=None):
    """Turned balusters between a foot and a hand rail, from a to b (plan)."""
    a, b = V((*a, 0)), V((*b, 0)); L = (b - a).length; T = Matrix.Translation(a) @ (b - a).to_track_quat('X', 'Z').to_matrix().to_4x4(); n = max(2, round((L - post)/gap)); rail = rail or mat
    m.box((0, -.05, z0), (L, .05, z0 + .05), mat, .012, M=T); m.box((0, -.062, z1 - top), (L, .062, z1), rail, .018, M=T)
    for i in range(n): baluster(m, post/2 + (L - post)*(i + .5)/n, 0, z0 + .045, z1 - top + .005, mat, r, M=T)
    for i, x in enumerate((0, L)):
        if ends[i]:
            m.box((x - post/2, -post/2, z0 - .005), (x + post/2, post/2, z1 + .035), mat, .014, M=T); m.box((x - post*.66, -post*.66, z1 + .03), (x + post*.66, post*.66, z1 + .065), rail, .012, M=T)
            if knob: m.ball(T @ V((x, 0, z1 + .10)), post*.45, rail, n=2)
def corbel(m, x, y, z, w, out, high, mat, M=None):
    """A bracket under a balcony or cornice: S-shaped. y the wall, z its upper side."""
    P = [(y, z), (y - out, z), (y - out, z - high*.22)] + [(y - out*(1 - t)**1.6*.92, z - high*(.22 + .70*t)) for t in (.15, .35, .55, .8)] + [(y - .0, z - high)]; m.prism(P, x - w/2, x + w/2, mat, .012, axis='x', M=M, segments=1)
def lantern(m, x, y, z, mat, M=None, s=1.0):
    """A wall lamp: a bent arm, a hood, a lit glass."""
    m.box((x - .045*s, y - .02, z - .11*s), (x + .045*s, y, z + .11*s), mat, .01, M=M); m.tube([(x, y, z + .02*s), (x, y - .09*s, z + .10*s), (x, y - .17*s, z + .08*s), (x, y - .19*s, z)], .013*s, mat, 6, M=M); c = (x, y - .19*s, z - .17*s)
    m.lathe([(.045, 0), (.072, .13)], tuple(c), 'lamp__ffe3a4', 8, M=join(M)) if s == 1 else m.lathe([(.045*s, 0), (.072*s, .13*s)], tuple(c), 'lamp__ffe3a4', 8, M=M)
    m.lathe([(.02*s, -.03*s), (.055*s, -.02*s), (.055*s, .004*s), (.03*s, .008*s)], tuple(c), mat, 8, M=M); m.lathe([(.05*s, .125*s), (.10*s, .125*s), (.092*s, .15*s), (.03*s, .20*s), (.012*s, .24*s)], tuple(c), mat, 8, M=M)
def door_leaf(m, x0, x1, z0, z1, mat, panel, metal, panels=((0, 1),), glass=None, thick=.06, knob_left=True, stile=.13, y=0):
    """A door leaf round y = 0: stiles and rails, sunk fields (or panes), a handle on both sides."""
    t = thick; H = z1 - z0; F = [(z0 + stile + (H - 2*stile)*a + .02*(a > 0), z0 + stile + (H - 2*stile)*b - .02*(b < 1)) for a, b in panels]; k = dict(bevel=.014)
    m.box((x0, y - t, z0), (x0 + stile, y + t, z1), mat, turn=True, **k); m.box((x1 - stile, y - t, z0), (x1, y + t, z1), mat, turn=True, **k); Z = [z0, *(q for f in F for q in f), z1]
    for a, b in zip(Z[::2], Z[1::2]): m.box((x0 + stile - .004, y - t*.96, a), (x1 - stile + .004, y + t*.96, b), mat, **k)
    for i, (a, b) in enumerate(F):
        pane = glass and i in glass
        if pane: m.box((x0 + stile, y - t*.25, a), (x1 - stile, y + t*.25, b), 'window', 0)
        else:
            m.box((x0 + stile, y - t*.35, a), (x1 - stile, y + t*.35, b), panel, 0, turn=True)
            for s in (-1, 1): m.box((x0 + stile + .05, y + s*t*.2, a + .05), (x1 - stile - .05, y + s*t*.72, b - .05), panel, .02, turn=True)
    kx = x0 + stile*.5 if knob_left else x1 - stile*.5; kz = z0 + H*.46
    for s in (-1, 1): m.box((kx - .028, y + s*t*.9, kz - .10), (kx + .028, y + s*(t + .014), kz + .10), metal, .008); m.cyl((kx, y + s*t, kz), (kx, y + s*(t + .045), kz), .012, metal, 8, .002); m.ball((kx, y + s*(t + .06), kz), .03, metal, n=2)
def dark_inside(m, x0, x1, z0, z1, y0, y1, floor='flat__3a3a42', dark='flat__14151c', M=None):
    """Behind an open door: a dark niche, a floor that catches a little light."""
    m.quad([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], floor, M=M); m.quad([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], dark, M=M); m.quad([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], dark, M=M); m.quad([(x1, y1, z0), (x1, y0, z0), (x1, y0, z1), (x1, y1, z1)], dark, M=M); m.quad([(x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1)], dark, M=M)
def text_lines(m, x0, x1, z0, z1, y, mat, lines=((.12, .30), (.0, .30, .38, .62, .7, .92), (.0, .16, .24, .92)), M=None, out=.008):
    """Quiet lines where a sign has writing: pairs of (from, to) along each line."""
    n = len(lines); h = (z1 - z0)/n
    for i, L in enumerate(lines):
        for a, b in zip(L[::2], L[1::2]): z = z1 - (i + .5)*h; m.box((x0 + (x1 - x0)*a, y - out, z - h*.2), (x0 + (x1 - x0)*b, y + .004, z + h*.2), mat, .003, M=M, segments=1)
def main(makers):
    """Makes every model, or only those named after --."""
    want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for n, f in makers.items():
        if not want or n in want: clear(); f(n)
