"""Relief: makes real, thick shapes out of what an old picture shows (panels, frames, windows, boards, patches on the ground).
The picture is only measured: its few main colours, and where one colour's field ends. The borders become clean lines, every field a plate with its own depth, openings are cut through.
  relief(land, slot, faces, depth=.05, mat='plaster', solid=0, soft=False, merge=9, up=0, calm=.35)
solid > 0: the faces are thin sheets (lattice, leaf, board) and get this thickness with a back. soft: round borders (patches of earth), else straight ones."""
from terrain import *
from mathutils.geometry import tessellate_polygon
RULES = []; KNOWN = {}

def pixels(slot):
    im = bpy.data.images.load(f'{ROOT}/extracted/textures/{slot}.png', check_existing=True); w, h = im.size; a = np.empty(w*h*4, 'f4'); im.pixels.foreach_get(a); return (a.reshape(h, w, 4)*255).round().astype(int)
def lab(c):
    c = np.asarray(c, float)/255; c = np.where(c <= .04045, c/12.92, ((c + .055)/1.055)**2.4); x = c @ np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]])/np.array([.9505, 1, 1.089]); f = np.where(x > .008856, np.cbrt(x), 7.787*x + 16/116); return np.stack([116*f[..., 1] - 16, 500*(f[..., 0] - f[..., 1]), 200*(f[..., 1] - f[..., 2])], -1)
def main_colour(slot):
    """The picture's own colour as RRGGBB (its opaque part)."""
    a = pixels(slot).reshape(-1, 4); o = a[a[:, 3] > 128]; c = np.median(o if len(o) else a, 0); return '%02x%02x%02x' % tuple(int(x) for x in c[:3])
def fields(slot, merge=9, least=3, calm=.35, box=None):
    """The picture as (number of a colour for each pixel, -1 = open; the colours): alike colours made one, crumbs taken by their neighbours. box: only this part of the picture (x0, y0, x1, y1)."""
    a = pixels(slot); a = a[box[1]:box[3], box[0]:box[2]] if box else a; h, w = a.shape[:2]; flat = a.reshape(-1, 4); shut = flat[:, 3] > 110; cols, inv, n = np.unique(flat[:, :3]//4*4 + 2, axis=0, return_inverse=True, return_counts=True); inv = inv.reshape(-1)
    n = np.bincount(inv[shut], minlength=len(cols)).astype(float); L = lab(cols); at = np.arange(len(cols)); alive = [i for i in range(len(cols)) if n[i]]; L = L.copy()
    if len(alive) > 160:      # too many to compare one by one: the rarest go to the nearest frequent one
        alive.sort(key=lambda i: -n[i]); keep_, rest = alive[:160], alive[160:]
        for i in rest: j = min(keep_, key=lambda k: ((L[k] - L[i])**2).sum()); at[at == i] = j; n[j] += n[i]
        alive = keep_
    while len(alive) > 1:
        P = L[alive]; D = np.sqrt(((P[:, None] - P[None])**2).sum(-1)); D[np.diag_indices(len(alive))] = 1e9; i, j = np.unravel_index(D.argmin(), D.shape)
        if D[i, j] > merge: break
        i, j = alive[i], alive[j]; i, j = (i, j) if n[i] >= n[j] else (j, i); L[i] = (L[i]*n[i] + L[j]*n[j])/(n[i] + n[j]); n[i] += n[j]; at[at == j] = i; alive.remove(j)
    lab_ = np.where(shut, at[inv], -1).reshape(h, w)
    for _ in range(3):
        comp, size = parts(lab_); small = size[comp] < least
        if not small.any(): break
        for y, x in zip(*np.nonzero(small)):
            near = [lab_[q, p] for q, p in ((y-1, x), (y+1, x), (y, x-1), (y, x+1)) if 0 <= q < h and 0 <= p < w and not small[q, p]]
            if near: lab_[y, x] = max(set(near), key=near.count)
    use = [i for i in np.unique(lab_) if i >= 0]; order = {i: k for k, i in enumerate(use)}; C = {order[i]: L[i] for i in use}; out = np.vectorize(lambda v: order.get(v, -1))(lab_) if use else lab_
    if C:
        cnt = [(out == k).sum() for k in range(len(C))]; main = C[int(np.argmax(cnt))]      # the painted light of the old picture is taken back a little
        for k in C: c = C[k].copy(); near = np.hypot(*(c[1:] - main[1:])) < 14; L0 = c[0]; c[0] = L0 + (main[0] - L0)*(calm if near else calm*.3); c[1:] *= min(1.5, c[0]/max(L0, 5)); C[k] = c      # colour grows with the light, or red turns pink
    return out, C
def parts(a):
    h, w = a.shape; comp = -np.ones((h, w), int); size = []
    for y in range(h):
        for x in range(w):
            if comp[y, x] >= 0: continue
            k = len(size); comp[y, x] = k; todo = [(y, x)]; n = 0
            while todo:
                q, p = todo.pop(); n += 1
                for r, s in ((q-1, p), (q+1, p), (q, p-1), (q, p+1)):
                    if 0 <= r < h and 0 <= s < w and comp[r, s] < 0 and a[r, s] == a[y, x]: comp[r, s] = k; todo.append((r, s))
            size.append(n)
    return comp, np.array(size)
def unlab(c):
    y = (c[0] + 16)/116; f = np.array([y + c[1]/500, y, y - c[2]/200]); x = np.where(f > .2069, f**3, (f - 16/116)/7.787)*np.array([.9505, 1, 1.089]); return np.clip(x @ np.linalg.inv(np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]])), 0, 1)
def simple(P, tol):
    """A line with only the corners it needs."""
    if len(P) < 3: return P
    a, b = np.array(P[0], float), np.array(P[-1], float); Q = np.array(P, float); d = b - a; n = np.hypot(*d); far = np.abs(d[0]*(Q[:, 1] - a[1]) - d[1]*(Q[:, 0] - a[0]))/n if n > 1e-9 else np.hypot(*(Q - a).T); i = int(far.argmax())
    return [P[0], P[-1]] if far[i] <= tol else simple(P[:i+1], tol)[:-1] + simple(P[i:], tol)
def lattice(P, tol):
    """Straight sides of two pixels and more are meant (windows, panels); only single steps are a slope or a curve."""
    Q = [P[0]] + [b for a, b, c in zip(P, P[1:], P[2:]) if (b[0] - a[0])*(c[1] - b[1]) != (b[1] - a[1])*(c[0] - b[0])] + [P[-1]]
    return Q if len(Q) < 3 or min(abs(b[0] - a[0]) + abs(b[1] - a[1]) for a, b in zip(Q, Q[1:])) >= 2 else simple(P, tol)
def soften(P, shut):
    for _ in range(2):
        n = len(P); R = [] if shut else [P[0]]
        for i in range(n if shut else n - 1): a, b = P[i], P[(i+1) % n]; R += [(a[0]*.75 + b[0]*.25, a[1]*.75 + b[1]*.25), (a[0]*.25 + b[0]*.75, a[1]*.25 + b[1]*.75)]
        P = R if shut else R + [P[-1]]
    return P
def plates(slot, merge=9, tol=.72, soft=False, least=3, calm=.35, box=None):
    """[(colour (linear), lightness against the main colour, [outer loop, holes...] in 0..1, [(p, q, lightness of the neighbour or None for an opening), ...])]"""
    k = (slot, merge, tol, soft, least, calm, box)
    if k in KNOWN: return KNOWN[k]
    a, C = fields(slot, merge, least, calm, box); h, w = a.shape; comp, size = parts(a); lin = {i: unlab(c) for i, c in C.items()}; main = max(C, key=lambda i: (a == i).sum()) if C else 0
    val = lambda y, x: comp[y, x] if 0 <= y < h and 0 <= x < w else -9
    def meets(p):      # a corner where the border may not be moved: three fields meet, or the picture ends
        x, y = p; s = {val(y-1, x-1), val(y-1, x), val(y, x-1), val(y, x)}; return len(s) > 2 or p in ((0, 0), (w, 0), (0, h), (w, h))
    out = []
    for c in range(len(size)):
        ys, xs = np.nonzero(comp == c); kind = a[ys[0], xs[0]]
        if kind < 0: continue
        E = {}
        for y, x in zip(ys, xs):
            for (p, q, o) in (((x, y), (x+1, y), (y-1, x)), ((x+1, y), (x+1, y+1), (y, x+1)), ((x+1, y+1), (x, y+1), (y+1, x)), ((x, y+1), (x, y), (y, x-1))):
                if val(*o) != c: E.setdefault(p, []).append((q, val(*o)))
        loops = []; rim = []
        while E:
            p = min(E); L = [p]; O = []; d = None
            while True:
                opts = E[p]; i = 0
                if len(opts) > 1 and d: i = max(range(len(opts)), key=lambda i: d[0]*(opts[i][0][1] - p[1]) - d[1]*(opts[i][0][0] - p[0]))      # keep the field on the left at crossings
                q, o = opts.pop(i); d = (q[0] - p[0], q[1] - p[1])
                if not opts: del E[p]
                O.append(o); p = q
                if p == L[0]: break
                L.append(p)
            n = len(L); cut = [i for i in range(n) if meets(L[i]) or O[i-1] != O[i]]
            if not cut: i = min(range(n), key=lambda i: L[i]); L = L[i:] + L[:i]; O = O[i:] + O[:i]; j = max(range(n), key=lambda j: ((L[j][0]-L[0][0])**2 + (L[j][1]-L[0][1])**2, L[j])); cut = [0, j]
            R = []
            for s, e in zip(cut, cut[1:] + [cut[0] + n]):
                A = [L[i % n] for i in range(s, e + 1)]; flip = A[0] > A[-1]; A = A[::-1] if flip else A; A = lattice(A, tol)
                if soft and O[s] != -9: A = soften(A, False)
                A = A[::-1] if flip else A; o = O[s]; oc = None if o >= 0 and a[tuple(np.argwhere(comp == o)[0])] < 0 else -9 if o == -9 else a[tuple(np.argwhere(comp == o)[0])]
                for p0, p1 in zip(A, A[1:]): rim.append(((p0[0]/w, p0[1]/h), (p1[0]/w, p1[1]/h), oc))
                R += A[:-1]
            if len(R) > 2: loops.append([(x/w, y/h) for x, y in R])
        if not loops: continue
        area = lambda P: sum(P[i-1][0]*P[i][1] - P[i][0]*P[i-1][1] for i in range(len(P)))/2
        loops.sort(key=lambda P: -abs(area(P))); T = tessellate_polygon([[V((x, y, 0)) for x, y in P] for P in loops]); F = [p for P in loops for p in P]; tri = [[F[i] for i in t] for t in T]; tri = [t if area(t) > 0 else t[::-1] for t in tri if abs(area(t)) > 1e-9]
        rel = lambda i: float(C[i][0] - C[main][0]); out.append((lin[kind], rel(kind), tri, [(p, q, o if o in (None, -9) else rel(o)) for p, q, o in rim]))
    KNOWN[k] = out; return out
def flips(slot): m = re.search(r'_(\d+)[a-z]$', slot); n = int(m[1]) if m else 3; return bool(n & 4), bool(n & 8)      # does every second picture lie mirrored (across, up)? The number in the name says so
def turned(A, x, y):
    """The plates of a mirrored picture."""
    if not (x or y): return A
    g = lambda p: (1 - p[0] if x else p[0], 1 - p[1] if y else p[1]); odd = bool(x) != bool(y); return [(c, r, [[g(p) for p in (t[::-1] if odd else t)] for t in tri], [(g(q), g(p), o) if odd else (g(p), g(q), o) for p, q, o in rim]) for c, r, tri, rim in A]
def clip(P, poly):
    """P cut to the convex shape poly (turning left)."""
    for i in range(len(poly)):
        a, b = poly[i-1], poly[i]; R = []; side = [(b[0]-a[0])*(p[1]-a[1]) - (b[1]-a[1])*(p[0]-a[0]) for p in P]
        for j in range(len(P)):
            p, q, s, t = P[j-1], P[j], side[j-1], side[j]
            if (s < -1e-9) != (t < -1e-9): k = s/(s - t); R.append((p[0] + (q[0]-p[0])*k, p[1] + (q[1]-p[1])*k))
            if t >= -1e-9: R.append(q)
        P = R
        if len(P) < 2: return []
    return P
MEAN = {}
def plain(mat):
    """A surface's own mean colour (linear): the field's colour is divided by it, so that the two together give the old colour."""
    tex, _, tint = mat.partition('__'); f = f'{TEX}/{tex}.png'
    if tex not in MEAN:
        if tex in SETS and os.path.exists(f): im = bpy.data.images.load(f, check_existing=True); a = np.empty(im.size[0]*im.size[1]*4, 'f4'); im.pixels.foreach_get(a); a = a.reshape(-1, 4)[::97, :3]; MEAN[tex] = np.maximum(.05, np.where(a <= .04045, a/12.92, ((a + .055)/1.055)**2.4).mean(0))
        else: MEAN[tex] = np.ones(3)
    return MEAN[tex]
def halves(f):
    """Four corners that are hollow in the picture are two triangles."""
    q = f.uv; n = len(q)
    if n < 4: return [f]
    t = [(q[(i+1) % n][0] - q[i][0])*(q[(i+2) % n][1] - q[(i+1) % n][1]) - (q[(i+1) % n][1] - q[i][1])*(q[(i+2) % n][0] - q[(i+1) % n][0]) for i in range(n)]
    return [f] if min(t) >= -1e-7 or max(t) <= 1e-7 else [Face([f.p[i] for i in k], [f.uv[i] for i in k], [f.c[i] for i in k]) for k in ((0, 1, 3), (1, 2, 3))]
def relief(land, slot, faces, depth=.05, mat='plaster__ffffff', solid=0, soft=False, merge=9, up=0, calm=.35, tol=.72, least=3, thick=.12, box=None, flat=False):
    verts, polys, cols, uvs = [], [], [], []; size = SETS.get(mat.split('__')[0], {}).get('metres', 2)
    A = plates(slot, merge, tol, soft, least, calm, box); lo = min([r for _, r, _, _ in A] or [0]); hi = max([r for _, r, _, _ in A] or [0]); span = max(25, hi - lo); level = lambda r: 0 if flat else (r - hi)/span*depth
    paint = plain(mat); mu, mv = flips(slot)
    def put(P, c, uv): i = len(verts); verts.extend(P); polys.append(range(i, i + len(P))); cols.extend([np.clip(np.asarray(c)/paint, 0, 1)]*len(P)); uvs.extend(uv)
    for f in [g for f in faces for g in halves(f)]:
        sg = sum(f.uv[i-1][0]*f.uv[i][1] - f.uv[i][0]*f.uv[i-1][1] for i in range(len(f.uv)))/2; n = f.n; t = V((1, 0, 0)) if abs(n.z) > .92 else V((-n.y, n.x, 0)).normalized(); w = V((0, 1, 0)) if abs(n.z) > .92 else n.cross(t); world = lambda P: [(p.dot(t)/size, p.dot(w)/size) for p in P]
        if abs(sg) < 1e-6:      # one colour only
            a = pixels(slot); u, v = f.uv[0]; c = a[int((v % 1)*a.shape[0]) % a.shape[0], int((u % 1)*a.shape[1]) % a.shape[1]]; P = [p + n*up for p in f.p]; put(P, unlab(lab(c[:3])) if c[3] > 110 else (0, 0, 0), world(P)); continue
        poly = list(f.uv) if sg > 0 else list(f.uv)[::-1]; us, vs = [u for u, _ in poly], [v for _, v in poly]; u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs); o = f.at(0, 0); U, W = f.at(1, 0) - o, f.at(0, 1) - o; turn = sg < 0
        lo3, hi3 = [min(p[i] for p in f.p) - .02 for i in range(3)], [max(p[i] for p in f.p) + .02 for i in range(3)]
        def at(p, h): q = o + U*p[0] + W*p[1]; return V(min(hi3[i], max(lo3[i], q[i])) for i in range(3)) + n*(h + up)      # slivers of the picture may not run away
        for i in range(math.floor(min(us) + .004), math.ceil(max(us) - .004)):
            for j in range(math.floor(min(vs) + .004), math.ceil(max(vs) - .004)):
                full = all(f.holds(i + x, j + y) for x, y in ((.002, .002), (.998, .002), (.002, .998), (.998, .998)))
                for c, r, tri, rim in turned(A, mu and i % 2, mv and j % 2):
                    h = level(r); dark = np.asarray(c)*(1 if flat else 1 + .22*(r - hi)/span)
                    for T in tri:
                        q = [(x + i, y + j) for x, y in T]
                        if not full and (max(x for x, _ in q) <= u0 or min(x for x, _ in q) >= u1 or max(y for _, y in q) <= v0 or min(y for _, y in q) >= v1): continue
                        q = q if full else clip(q, poly)
                        if len(q) < 3: continue
                        P = [at(p, h) for p in q]; P = P[::-1] if turn else P; put(P, dark, world(P))
                        if solid: P = [at(p, h - solid) for p in q]; P = P if turn else P[::-1]; put(P, dark*.8, world(P))
                    for p, q, r1 in rim:
                        g = h - (solid or thick) if r1 is None else None if r1 == -9 else level(r1)
                        if g is None or g > h - 1e-4: continue
                        e = [(p[0] + i, p[1] + j), (q[0] + i, q[1] + j)]
                        if not full:
                            m = [(x + (e[1][0] - e[0][0])*0, y) for x, y in e]; s0, s1 = 0, 1
                            for k in range(len(poly)):
                                a, b = poly[k-1], poly[k]; d0, d1 = [(b[0]-a[0])*(z[1]-a[1]) - (b[1]-a[1])*(z[0]-a[0]) for z in m]
                                if d0 < 0 and d1 < 0: s0, s1 = 1, 0; break
                                if d0 < 0: s0 = max(s0, d0/(d0 - d1))
                                elif d1 < 0: s1 = min(s1, d0/(d0 - d1))
                            if s1 - s0 < 1e-4: continue
                            e = [(m[0][0] + (m[1][0]-m[0][0])*s, m[0][1] + (m[1][1]-m[0][1])*s) for s in (s0, s1)]
                        P = [at(e[0], g), at(e[1], g), at(e[1], h), at(e[0], h)]; P = P[::-1] if turn else P; L = (P[1] - P[0]).length/size; put(P, dark*.78, [(0, 0), (L, 0), (L, .05), (0, .05)])
    if not polys: return
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('u'); B = [bm.verts.new(p) for p in verts]
    for q in polys:
        try: g = bm.faces.new([B[i] for i in q])
        except ValueError: continue
        for l, i in zip(g.loops, q): l[uv].uv = uvs[i]
    base = len(land.m.bm.verts); land.m.add(bm, mat, uv='keep', smooth=False)
    for i, c in enumerate(cols): land.m.bent[base + i] = (None, (float(c[0]), float(c[1]), (float(c[2]) - .034)/.96))      # save() lifts blue by .04 for the shade; a colour of its own takes that back, or red turns crimson
def reliefs(**k): return lambda land, slot, F: relief(land, slot, F, **k)

# ---- what several land_*.py use
def tinted(tex, colour):
    """The texture with a tint that brings its mean to this colour (RRGGBB)."""
    q = np.clip(np.array(linear(colour))/plain(tex), 0, 1); q = np.where(q <= .0031308, q*12.92, 1.055*q**(1/2.4) - .055); return tex + '__%02x%02x%02x' % tuple(int(round(x*255)) for x in q)
def like(slot, tex):
    """Areas share a slot's name but not always its colour (mint paving here, beige there): is the texture this picture's own?"""
    a = pixels(slot).reshape(-1, 4); o = a[a[:, 3] > 128]; c = plain(tex); c = np.where(c <= .0031308, c*12.92, 1.055*c**(1/2.4) - .055)*255; return len(o) > 0 and np.linalg.norm(lab(o[:, :3].mean(0)) - lab(c)) < 13
def painted(slot):
    """The name of the redrawn texture of this very slot, if there is one."""
    k = key(slot).lower(); full = re.sub(r'^[a-z]\d+_', '', slot).lower(); return next((n for n in (full, k) if n in SETS and like(slot, n)), None)
def anything(land, slot, F):
    """Without a rule: the redrawn texture, else plates by measure. Lying things stay flat enough to walk on."""
    a = pixels(slot)[..., 3]; share = (a > 110).mean(); area = sum(f.area for f in F); lying = sum(f.area for f in F if abs(f.n.z) > .8)/max(area, 1e-9)
    if share < .06: return
    if painted(slot): return land.faces(F, painted(slot), True)
    if lying > .7: relief(land, slot, F, depth=.014, merge=4, calm=.12, thick=.03, up=.004 if share < .97 else 0, soft=share < .8)
    else: relief(land, slot, F, solid=.06 if share < .62 else 0)
def patches(mat='dirt_path__ffffff', up=.008, **k): return lambda land, slot, F: relief(land, slot, F, mat=mat, soft=True, flat=True, up=up, thick=.02, merge=12, **k)
def lines(F, wide=.75):
    """bases(), and the two sides of a thick fence are one line in its middle."""
    L = [[V(a), V(b), h] for a, b, h in bases(F)]; R = []
    for a, b, h in sorted(L, key=lambda l: -(l[1] - l[0]).length):
        d = (b - a).normalized()
        for r in R:
            e = (r[1] - r[0]).normalized(); off = a - r[0]; side = off - e*off.dot(e); s0, s1, n = off.dot(e), (b - r[0]).dot(e), (r[1] - r[0]).length
            if abs(d.dot(e)) > .99 and side.length < wide and min(max(s0, s1), n) - max(min(s0, s1), 0) > -.05:
                if not r[3]: m = side/2; m.z = 0; r[0] += m; r[1] += m; r[3] = True
                break
        else: R.append([a, b, h, False])
    return [(a, b, h) for a, b, h, _ in R if (b - a).length > .35]
def fence(mat, light=None, high=None, every=2.0, post=.12, rails=((1, .06),), fill=None, gap=.16, bar=.03, round_=False, wide=.75, foot=False, over=.06):
    """Posts, rails at parts of the height (part, thickness), and in between: 'bars', 'cross' (one X in each field), 'lattice' or nothing."""
    light = light or mat
    def rule(land, slot, F):
        m = land.m; up = V((0, 0, 1)); seen = set()
        for a, b, h in lines(F, wide):
            h = min(h, high) if high else h; L = (b - a).length; n = max(1, round(L/every)); d = (b - a)/L; yaw = math.atan2(d.y, d.x)
            stick = lambda p, q, t, c: m.cyl(p, q, t/2, c, 8, t*.12) if round_ else beam(m, p, q, t, c)
            for i in range(n + 1):
                p = a.lerp(b, i/n); k = (round(p.x*3), round(p.y*3), round(p.z))
                if k in seen: continue
                seen.add(k); T = Matrix.Translation(p) @ Matrix.Rotation(yaw, 4, 'Z')
                if round_: m.cyl(p, p + up*(h + over), post/2, mat, 9, post*.12)
                else: m.box((-post/2, -post/2, 0), (post/2, post/2, h + over), mat, .016, M=T); m.box((-post*.62, -post*.62, h + over - .02), (post*.62, post*.62, h + over + .025), light, .012, M=T)
                if foot: m.box((-post*.75, -post*.75, 0), (post*.75, post*.75, .09), light, .015, M=T)
            for z, t in rails: stick(a + up*h*z, b + up*h*z, t, light if z > .9 else mat)
            z0, z1 = min(z for z, _ in rails)*h if len(rails) > 1 else .03, max(z for z, _ in rails)*h
            if fill == 'bars':
                k = max(1, round(L/gap))
                for i in range(1, k): p = a.lerp(b, i/k); m.cyl(p + up*z0, p + up*z1, bar/2, mat, 6, 0)
            for i in range(n if fill in ('cross', 'lattice') else 0):
                p, q = a.lerp(b, i/n), a.lerp(b, (i + 1)/n); w = (q - p).length
                if fill == 'cross': beam(m, p + up*z0, q + up*z1, bar, light); beam(m, p + up*z1, q + up*z0, bar, light); continue
                H = z1 - z0; k = max(2, round((w + H)/gap))
                for j in range(1, k):
                    s = j*(w + H)/k; x0, y0, x1, y1 = max(0, s - H), min(s, H), min(s, w), max(0, s - w)
                    m.cyl(p + d*x0 + up*(z0 + y0), p + d*x1 + up*(z0 + y1), bar/2, light, 4, 0); m.cyl(p + d*(w - x0) + up*(z0 + y0), p + d*(w - x1) + up*(z0 + y1), bar/2, light, 4, 0)
    return rule
def beam(m, a, b, t, mat, high=None, bevel=.01):
    """A square bar from a to b."""
    a, b = V(a), V(b); d = b - a; L = d.length; T = Matrix.Translation(a) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, 'Z') @ Matrix.Rotation(-math.atan2(d.z, d.xy.length), 4, 'Y'); h = high or t; m.box((0, -t/2, -h/2), (L, t/2, h/2), mat, bevel, M=T)
def steps(mat=None, rise=.17, side=None):
    """Sloping faces with painted steps become steps; what stands or lies stays."""
    def rule(land, slot, F):
        wide = lambda f: max(q) - min(q) if (q := [p.x*-f.n.y + p.y*f.n.x for p in f.p]) else 0
        S = [f for f in F if .25 < f.n.z < .97 and wide(f) > .3*math.hypot(f.n.x, f.n.y)]; rest = [f for f in F if f not in S]; c = mat or tinted('plaster', main_colour(slot))
        for g, lo, hi in groups(S, .02):
            kinds = {}
            for f in g: kinds.setdefault((round(f.n.x, 1), round(f.n.y, 1), round(f.n.dot(f.p[0]) + .013, 1)), []).append(f)
            for q in kinds.values():
                d = V((q[0].n.x, q[0].n.y, 0)).normalized(); w = V((-d.y, d.x, 0)); P = [p for f in q for p in f.p]; s0, s1 = min(p.dot(d) for p in P), max(p.dot(d) for p in P); w0, w1 = min(p.dot(w) for p in P), max(p.dot(w) for p in P); z0, z1 = min(p.z for p in P), max(p.z for p in P); n = max(1, round((z1 - z0)/rise)); run = (s1 - s0)/n; h = (z1 - z0)/n
                T = Matrix(((d.x, w.x, 0, 0), (d.y, w.y, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
                for i in range(n): x1 = s1 - i*run; land.m.box((x1 - run - .03, w0, z0 + i*h - .25), (x1, w1, z0 + (i + 1)*h - h*.35), c, .02, M=T); land.m.box((x1 - run - .02, w0 + .01, z0 + (i + 1)*h - h*.38), (x1 + .025, w1 - .01, z0 + (i + 1)*h - h*.3 + .03), c, .014, M=T, shade=-.06)
        if rest: relief(land, slot, rest)
    return rule
def boards(mat, edge=None, wide=.26, thick=.07):
    """A deck of single boards over each lying field, boards across its longer side, a beam along both ends."""
    def rule(land, slot, F):
        top = [f for f in F if f.n.z > .7]
        for g, lo, hi in groups(top, .02):
            X = hi.x - lo.x >= hi.y - lo.y; L = hi.x - lo.x if X else hi.y - lo.y; n = max(1, round(L/wide)); z = hi.z; r = land.r
            for i in range(n):
                p, q = L*i/n + .008, L*(i + 1)/n - .008; e = r.uniform(0, .008); a, b = ((lo.x + p, lo.y - .04, z - thick), (lo.x + q, hi.y + .04, z - e)) if X else ((lo.x - .04, lo.y + p, z - thick), (hi.x + .04, lo.y + q, z - e)); land.m.box(a, b, mat, .012, turn=X, shade=r.uniform(0, .13))
            for y in ((lo.y + .10, hi.y - .22) if X else (lo.x + .10, hi.x - .22)):
                a, b = ((lo.x, y, z - .32), (hi.x, y + .12, z - thick)) if X else ((y, lo.y, z - .32), (y + .12, hi.y, z - thick)); land.m.box(a, b, edge or mat, .015)
            if edge:
                for y in ((lo.y - .02, hi.y - .12) if X else (lo.x - .02, hi.x - .12)): a, b = ((lo.x, y, z), (hi.x, y + .14, z + .10)) if X else ((y, lo.y, z), (y + .14, hi.y, z + .10)); land.m.box(a, b, edge, .02)
    return rule
def copies(mesh, gap=.12, side=False, tall=None, turn=0, foot=False, least=0, long=0):
    """One copy of a thing for every group of old faces. side: its back or arm is where the upper half leans to; else long things turn with their length. tall: the copy's own height (then it is scaled)."""
    def rule(land, slot, F):
        for g, lo, hi in groups(F, gap):
            if hi.z - lo.z < least or max(hi.x - lo.x, hi.y - lo.y) < long: continue
            c = (lo + hi)/2; low = [f for f in g if f.middle.z < lo.z + (hi.z - lo.z)*.3] or g; top = [f for f in g if f.middle.z > lo.z + (hi.z - lo.z)*.72] or g; mid = lambda G: sum((f.middle*f.area for f in G), V((0, 0, 0)))/sum(f.area for f in G); a, b = mid(low), mid(top)
            if side:
                d = b - (a if foot else c); d.z = 0; long_x = hi.x - lo.x > hi.y - lo.y
                if not foot: d = V((0, math.copysign(1, d.y), 0)) if long_x else V((math.copysign(1, d.x), 0, 0))
                yaw = -(math.degrees(math.atan2(d.y, d.x)) - 90)
            else: yaw = 90 if hi.y - lo.y > hi.x - lo.x + .1 else 0
            p = a if foot else c; land.put(mesh if isinstance(mesh, str) else land.r.choice(mesh), (p.x, p.y, lo.z), yaw + turn, (hi.z - lo.z)/tall if tall else 1)
    return rule
def rows(mesh, step=.5, size=1.0, tall=.62):
    """A hedge: bushes in every half metre of its top, as high as the old one."""
    def rule(land, slot, F):
        seen = set()
        for g, lo, hi in groups(F, .1):
            top = [f for f in g if f.n.z > .5]; P = []
            for f in top:
                a, b = V(min(p[i] for p in f.p) for i in range(3)), V(max(p[i] for p in f.p) for i in range(3)); nx, ny = max(1, round((b.x - a.x)/step)), max(1, round((b.y - a.y)/step))
                for i in range(nx):
                    for j in range(ny):
                        x, y = a.x + (b.x - a.x)*(i + .5)/nx, a.y + (b.y - a.y)*(j + .5)/ny
                        if inside(f, x, y): P.append((x, y))
            if not top: P = [tuple(a.lerp(b, (i + .5)/n).xy) for a, b, h in lines(g) for n in [max(1, round((b - a).length/step))] for i in range(n)]
            for x, y in P:
                k = (round(x/step*1.25), round(y/step*1.25), round(lo.z*2))
                if k in seen: continue
                seen.add(k); s = min(1.7, max(.7, (hi.z - lo.z)/tall))*size; land.put(mesh if isinstance(mesh, str) else land.r.choice(mesh), (x + land.r.uniform(-.04, .04), y + land.r.uniform(-.04, .04), lo.z), land.r.uniform(0, 360), s*land.r.uniform(.94, 1.08))
    return rule
def inside(f, x, y):
    r = 0
    for i in range(len(f.p)): a, b = f.p[i-1], f.p[i]; k = (b.x - a.x)*(y - a.y) - (b.y - a.y)*(x - a.x); r |= 1 if k > 1e-6 else 2 if k < -1e-6 else 0
    return r != 3
def each(mesh, up=0, size=(.92, 1.1)):
    """One copy in the middle of every picture on the faces."""
    def rule(land, slot, F):
        for f, i, j, p in cells(F): land.put(mesh if isinstance(mesh, str) else land.r.choice(mesh), (p.x, p.y, (min(c.z for c in f.p) if abs(f.n.z) < .9 else p.z) + up), land.r.uniform(0, 360), land.r.uniform(*size))
    return rule
def kerb(ground_, stone='plaster__c8c4b8', wide=.17, high=.045):
    """A road's border: the road's surface, and a stone edge along the picture's upper side."""
    def rule(land, slot, F):
        land.faces(F, ground_, False)
        for a, b, out in edges(F):
            if abs(out.z) > .5 or (b - a).length < .05: continue
            d = (b - a).normalized(); n = max(1, round((b - a).length)); yaw = math.atan2(d.y, d.x)
            for i in range(n): p, q = a.lerp(b, i/n) + d*.008, a.lerp(b, (i + 1)/n) - d*.008; beam(land.m, p + out*wide/2 + V((0, 0, high/2 - .02)), q + out*wide/2 + V((0, 0, high/2 - .02)), wide, stone, high + .04, .015)
    return rule
def wet(land):
    """The colour of the water this piece has."""
    K = {key(s) for s in land.S}; return next((c for k, c in (('kawa_soko', 'water__22837d'), ('ike01', 'water__45aef6'), ('c13_kawa01', 'water__0a666e')) if k in K), 'water__0a81b3')
def surf(land, slot, F):
    """The water's edge: water with a white line that wanders along the shore."""
    land.faces(F, wet(land))
    for a, b, out in edges(F):
        o = V((out.x, out.y, 0))
        if o.length > .05: lip(land, a + o.normalized()*.05, b + o.normalized()*.05, o.normalized(), .015, .03, .07, 'flat__e8f4f8', False)
