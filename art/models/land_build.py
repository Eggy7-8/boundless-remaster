"""Buildings on the land: walls made as a mason would, not as a printed plate.
A wall's old picture only says WHERE things are (openings, bands, posts) and which colours they have; the form is ours:
windows set back behind a bevelled frame with sill and bars, bands as mouldings, posts as pilasters, a cornice with parapet on every open top edge, a roof with machines behind it.
  walls(panes=[(x0, y0, x1, y1)...], wall=..., frame=..., blocks=(x0, y0, x1, y1), crown=True)   a rule for land_*.py; numbers are pixels of the old picture, y from ABOVE
  glazing    the rule for the old glass sheets that lie behind the walls (each window has its own pane now)"""
from terrain import *
from land_relief import *
RULES = []; READ = {}; FAR = {'map1052'}      # FAR: a skyline seen from over the water, made simpler

class Heap:
    """Collects many small parts of one material; handed to the model once."""
    far = False
    def __init__(s): s.k = {}
    def put(s, mat, P, F, calm=False): v, f = s.k.setdefault((mat, calm), ([], [])); n = len(v); v.extend(P); f.extend([[i + n for i in q] for q in F])
    def give(s, m):
        for (mat, calm), (P, F) in s.k.items():
            bm = bmesh.new(); B = [bm.verts.new(p) for p in P]
            for q in F:
                try: bm.faces.new([B[i] for i in q])
                except ValueError: pass
            base = len(m.bm.verts); m.add(bm, mat)
            if calm: m.bent.update((base + i, (None, (1, 1, 1))) for i in range(len(P)))      # big plain faces: the shade in their few corners would lie over all of them
        s.k = {}
def heap(land):
    if not hasattr(land, 'heap'): land.heap = Heap(); land.heap.far = land.name in FAR; land.tops = []; land.wall = []; land.flat = []; land.late.append(crowns); land.late.append(lambda l: l.heap.give(l.m))
    return land.heap
class Plane:
    """A wall's own axes: across (s, to the right seen from outside), up (z), out (h)."""
    def __init__(s, n, d): s.n = n; s.t = V((-n.y, n.x, 0)).normalized() if abs(n.z) < .92 else V((1, 0, 0)); s.w = n.cross(s.t); s.d = d
    def __call__(s, a, z, h=0): return s.t*a + s.w*z + s.n*(s.d + h)
def ring(H, pl, r, prof, mat, fill=None):
    """A mitred frame round the rectangle r = (s0, z0, s1, z1): prof = [(inwards, out), ...]; fill: the material that closes its inner edge."""
    P = [pl(x, z, h) for i, h in prof for x, z in ((r[0]+i, r[1]+i), (r[2]-i, r[1]+i), (r[2]-i, r[3]-i), (r[0]+i, r[3]-i))]; n = len(prof)
    H.put(mat, P, [(4*k + a, 4*k + (a+1) % 4, 4*k + 4 + (a+1) % 4, 4*k + 4 + a) for k in range(n - 1) for a in range(4)])
    if fill: H.put(fill, P[-4:], [(0, 1, 2, 3)], fill != mat)
def pad(H, pl, r, h, mat, soft=.025, base=0):
    """A raised plate with soft edges."""
    if H.far: return ring(H, pl, r, [(0, base), (0, h)], mat, mat)
    e = min(soft, (r[2]-r[0])*.4, (r[3]-r[1])*.4, max(.004, (h - base)*.8)); ring(H, pl, r, [(0, base), (0, h - e), (e*.35, h - e*.3), (e, h)], mat, mat)
def window(H, pl, out, glass, frame, light, bars=None, deep=.10, stand=.045, sill=True, pane='window__dfe6fa'):
    """out: the frame's outer rectangle, glass: the opening."""
    s0, z0, s1, z1 = glass; w, h = s1 - s0, z1 - z0; e = .014; a = max(.05, min(s0 - out[0], out[2] - s1, .22)); o = (s0 - a, z0 - max(.05, min(.2, z0 - out[1])), s1 + a, z1 + max(.05, min(.2, out[3] - z1)))
    if H.far: a = min(a, .12); return ring(H, pl, (s0 - a, z0 - a, s1 + a, z1 + a), [(0, 0), (0, stand), (a, stand), (a, -deep)], frame, pane)
    k = min(s0 - o[0], z0 - o[1], o[2] - s1, o[3] - z1); P = [(0, 0), (0, stand - e), (e, stand), (k - e, stand), (k, stand - e), (k, -deep)]; r = (s0 - k, z0 - k, s1 + k, z1 + k); ring(H, pl, r, P, frame, pane)
    nx, ny = bars or (2 if w > 1.0 else 1, 2 if h > 1.15 else 1); t = .022
    for i in range(1, nx): x = s0 + w*i/nx; pad(H, pl, (x - t, z0, x + t, z1), -deep + .035, frame, .01, -deep)
    for j in range(1, ny): z = z0 + h*j/ny; pad(H, pl, (s0, z - t, s1, z + t), -deep + .035, frame, .01, -deep)
    if sill: pad(H, pl, (r[0] - .05, r[1] - .07, r[2] + .05, r[1] + .015), stand + .075, light, .02)

def pic(slot):
    """pixels(), and 'slot^' is the picture turned over its diagonal (some walls carry it lying)."""
    return pixels(slot[:-1]).transpose(1, 0, 2) if slot.endswith('^') else pixels(slot)
def hexa(c): c = np.clip(np.asarray(c), 0, 1); c = np.where(c <= .0031308, c*12.92, 1.055*c**(1/2.4) - .055); return '%02x%02x%02x' % tuple(int(round(x*255)) for x in c)
def paint(L, tex='plaster'): return tinted(tex, hexa(unlab(L)))
def look_at(slot, box, panes=(), flat=False):
    """What is on the picture in this box (x0, y0, x1, y1; y from above): the wall's colour, bands, posts, openings."""
    k = (slot, box, tuple(panes), flat)
    if k in READ: return READ[k]
    full = pic(slot)[::-1]; H0, W0 = full.shape[:2]; a = full[box[1]:box[3], box[0]:box[2]]; h, w = a.shape[:2]; L = lab(a[..., :3]); hole = a[..., 3] < 111
    wide = np.pad(full[..., 3] < 111, ((0, H0), (0, W0)), mode='wrap'); boxes = []; done = np.zeros_like(wide)      # openings may lie across the picture's border
    for y in range(2*H0):
        for x in range(2*W0):
            if wide[y, x] and not done[y, x]:
                todo = [(y, x)]; done[y, x] = True; B = [x, y, x + 1, y + 1]; n = 0
                while todo:
                    q, p = todo.pop(); n += 1; B = [min(B[0], p), min(B[1], q), max(B[2], p + 1), max(B[3], q + 1)]
                    for r, s in ((q-1, p), (q+1, p), (q, p-1), (q, p+1)):
                        if 0 <= r < 2*H0 and 0 <= s < 2*W0 and wide[r, s] and not done[r, s]: done[r, s] = True; todo.append((r, s))
                if n >= 6 and (B[0] > 0 or not wide[y:B[3], -1].any()) and not ((B[2] == 2*W0 or B[3] == 2*H0) or (B[0] == 0 and full[B[1] % H0, -1, 3] < 111) or (B[1] == 0 and full[-1, B[0] % W0, 3] < 111)): boxes.append((B[0] % W0, B[1] % H0, B[0] % W0 + B[2] - B[0], B[1] % H0 + B[3] - B[1]))
    boxes = sorted(set(boxes) | set(panes)); T = np.tile(lab(full[..., :3]), (3, 3, 1)); busy = np.zeros((H0, W0), bool); wins = []
    free = ~hole
    for q in panes: free[max(0, q[1] - box[1]):max(0, q[3] - box[1]), max(0, q[0] - box[0]):max(0, q[2] - box[0])] = False
    if not free.any(): free = ~hole
    if free.any(): V_ = np.unique(np.round(L[free]/3).astype(int), axis=0, return_inverse=True, return_counts=True); base = np.median(L[free][V_[1].reshape(-1) == V_[2].argmax()], 0)
    else: base = np.array([60., 0, 0])
    for x0, y0, x1, y1 in boxes:      # the frame: how far round the opening the colour is not the wall's
        g = [x0, y0, x1, y1]; ring_ = []
        for step in range(4):
            grew = False
            for side in range(4):
                gx0, gy0, gx1, gy1 = (v + o for v, o in zip(g, (W0, H0, W0, H0))); R = (T[gy0:gy1, gx0-1], T[gy0-1, gx0:gx1], T[gy0:gy1, gx1], T[gy1, gx0:gx1])[side]
                al = np.tile(full[..., 3], (3, 3)); Q = (al[gy0:gy1, gx0-1], al[gy0-1, gx0:gx1], al[gy0:gy1, gx1], al[gy1, gx0:gx1])[side]
                if (np.linalg.norm(R - base, axis=-1) > 7).mean() > .7 and (Q > 110).all() and np.linalg.norm(R - np.median(R, 0), axis=-1).max() < 14: g[side] += (-1, -1, 1, 1)[side]; ring_.append(R); grew = True
            if not grew: break
        c = [np.median(r, 0) for r in ring_]; frame = max(c, key=lambda q: q[0]) if c else base - np.array([12, 0, 0]); wins.append(((x0, y0, x1, y1), tuple(g), frame))
        for y in range(g[1], g[3]):
            for x in range(g[0], g[2]): busy[y % H0, x % W0] = True
    clear_ = ~busy[box[1]:box[3], box[0]:box[2]] & ~hole
    def lines_(axis):
        n = h if axis == 0 else w; R = []
        for i in range(n):
            q, m = (L[i], clear_[i]) if axis == 0 else (L[:, i], clear_[:, i])
            if not m.any(): R.append((None, 0)); continue
            q = q[m]; c = np.median(q, 0); R.append((c, (np.linalg.norm(q - c, axis=-1) < 6).mean()))
        return R
    def runs(R, need):
        out = []
        for i, (c, s) in enumerate(R):
            if c is None or s < need or np.linalg.norm(c - base) < 2.6: continue
            if out and out[-1][1] == i and np.linalg.norm(out[-1][2] - c) < 2.6: out[-1][1] = i + 1
            else: out.append([i, i + 1, c])
        return out
    rows, cols = lines_(0), lines_(1); good = lambda R: np.mean([s for c, s in R if c is not None] or [0]); rs, cs = runs(rows, .72), runs(cols, .72)
    if flat: rs = cs = []
    if good(cols) > good(rows) + .06: rs = [r for r in rs if rows[r[0]][1] > .93]
    else: cs = [c for c in cs if cols[c[0]][1] > .93] if h > 1 else []
    if w <= 1: cs = []
    if h <= 1: rs = []
    READ[k] = r = dict(base=base, rows=[(a + box[1], b + box[1], c) for a, b, c in rs], cols=[(a + box[0], b + box[0], c) for a, b, c in cs], wins=wins); return r

class Rect:
    """A piece of wall: its plane, extent, and how the picture lies on it: s = su*u + s_, z = sv*v + z_ (su or sv 0: the picture does not change that way)."""
    def __init__(s, pl, r, su, s_, sv, z_, u, v): s.pl, s.r, s.su, s.s_, s.sv, s.z_, s.u, s.v = pl, r, su, s_, sv, z_, u, v; s.turned = False; s.poly = None
def rects(F, least=.012):
    """The faces as upright rectangles, put together as far as the picture goes on; and the faces that are none."""
    R, odd = [], []
    for f in [g for f in F for g in halves(f)]:
        n = f.n; pl = Plane(n, f.p[0].dot(n)); S = np.array([(p.dot(pl.t), p.dot(pl.w)) for p in f.p]); U = np.array(f.uv, float); ru, rv = np.ptp(U[:, 0]), np.ptp(U[:, 1]); s0, z0 = S.min(0); s1, z1 = S.max(0)
        if ru < least and rv < least: A = None; su = sv = 0; s_, z_ = 0, 0
        else:
            su = sv = s_ = z_ = 0
            if ru >= least and (s1 - s0) > .02:
                M = np.c_[U[:, 0], np.ones(len(U))]; q, res = np.linalg.lstsq(M, S[:, 0], rcond=None)[:2]; e = np.abs(M @ q - S[:, 0]).max(); su, s_ = (float(q[0]), float(q[1])) if e < .06*max(1, s1 - s0) else (0, 0)
            if rv >= least and (z1 - z0) > .02:
                M = np.c_[U[:, 1], np.ones(len(U))]; q, res = np.linalg.lstsq(M, S[:, 1], rcond=None)[:2]; e = np.abs(M @ q - S[:, 1]).max(); sv, z_ = (float(q[0]), float(q[1])) if e < .06*max(1, z1 - z0) else (0, 0)
        turn = False
        if ru >= least and rv >= least and not su and not sv:      # lying on its side?
            M = np.c_[U[:, ::-1], np.ones(len(U))]; k1, k2 = (np.linalg.lstsq(np.c_[M[:, i], M[:, 2]], S[:, i], rcond=None)[0] for i in (0, 1))
            if np.abs(M[:, 0]*k1[0] + k1[1] - S[:, 0]).max() < .06*max(1, s1 - s0) and np.abs(M[:, 1]*k2[0] + k2[1] - S[:, 1]).max() < .06*max(1, z1 - z0): turn = True; su, s_, sv, z_ = map(float, (*k1, *k2)); U = U[:, ::-1]
        r = Rect(pl, [float(s0), float(z0), float(s1), float(z1)], su, s_, sv, z_, (U[:, 0].min(), U[:, 0].max()), (U[:, 1].min(), U[:, 1].max())); r.turned = turn; r.area = f.area; r.f = [f]; R.append(r)
    def same(a, b):
        if a.turned != b.turned or a.pl.n.dot(b.pl.n) < .9995 or abs(a.pl.d - b.pl.d) > .02 or abs(a.su - b.su) > .02*abs(a.su) + 1e-3 or abs(a.sv - b.sv) > .02*abs(a.sv) + 1e-3: return False
        ok = lambda x, y, k: abs(k) < 1e-6 or abs(((x - y)/k + .5) % 1 - .5) < .03
        if not (ok(a.s_, b.s_, a.su) and ok(a.z_, b.z_, a.sv)): return False
        return (a.su or abs(a.u[0] % 1 - b.u[0] % 1) < .05) and (a.sv or abs(a.v[0] % 1 - b.v[0] % 1) < .05)
    done = False
    while not done:
        done = True; N = []
        for a in R:
            for b in N:
                if not same(a, b): continue
                p, q = a.r, b.r; x = [min(p[0], q[0]), min(p[1], q[1]), max(p[2], q[2]), max(p[3], q[3])]; whole = (x[2]-x[0])*(x[3]-x[1])
                if p[0] < q[2] + .02 and q[0] < p[2] + .02 and p[1] < q[3] + .02 and q[1] < p[3] + .02 and a.area + b.area > whole*.985: b.r = x; b.area += a.area; b.f += a.f; b.u = (min(a.u[0], b.u[0]), max(a.u[1], b.u[1])); b.v = (min(a.v[0], b.v[0]), max(a.v[1], b.v[1])); done = False; break
            else: N.append(a)
        R = N
    for r in R[:]:
        if r.area < .97*(r.r[2]-r.r[0])*(r.r[3]-r.r[1]): R.remove(r); odd.append(r)
    return R, odd
def cut(iv, holes):
    """Intervals without the holes."""
    for a, b in holes: iv = [q for x, y in iv for q in ((x, min(y, a)), (max(x, b), y)) if q[1] - q[0] > .015]
    return iv

def build_wall(land, slot, r, panes=(), sheets=None, wall=None, frame=None, tex='plaster', bars=None, deep=.10, sill=True, most=.10, glass='window__dfe6fa', crown=True, blocks=None, pads=(), plain=False, top=True, bare=False):
    H = heap(land); pl = r.pl; s0, z0, s1, z1 = r.r; turn = r.turned; mu, mv = flips(slot); slot += '^' if turn else ''; mu, mv = (mv, mu) if turn else (mu, mv); PH, PW = pic(slot).shape[:2]; lie = lambda q: (PW - q[3], PH - q[2], PW - q[1], PH - q[0]) if turn else q; panes = [lie(q) for q in panes]; blocks = blocks and lie(blocks); sheets = None if turn else sheets; px, py = abs(r.su)/PW, abs(r.sv)/PH
    if px > .45: r.su = 0
    if py > .45: r.sv = 0
    def span(lo, hi, n, mirror, live):      # which pixels these faces show
        if hi - lo >= .98: return 0, n
        if not live: m = (lo + hi)/2 % (2 if mirror else 1); m = 2 - m if m > 1 else m; i = min(n - 1, int(m*n)); return i, i + 1
        a, b = lo - math.floor(lo + 1e-4), hi - math.floor(lo + 1e-4)
        if mirror and math.floor(lo + 1e-4) % 2: a, b = max(0, 1 - b), 1 - a
        return (0, n) if b > 1.02 else (max(0, int(round(a*n))), max(int(round(a*n)) + 1, min(n, int(round(b*n)))))
    x0, x1 = span(*r.u, PW, mu, r.su); q0, q1 = span(*r.v, PH, mv, r.sv); box = (x0, PH - q1, x1, PH - q0)
    if sheets and r.su:
        for a, b in zip(sheets, sheets[1:]):
            if a <= (x0 + x1)/2 < b: box = (a, box[1], b, box[3])
    if land.name in FAR: most, sill, bars = .06, False, (1, 1)
    look_ = look_at(slot, box, panes, bool(blocks) or plain); base = look_['base']; c = wall or paint(base, tex); light = paint(np.array([min(94, base[0]*1.04 + 6), base[1], base[2]]), tex)
    def place(px0, px1, n, k, off, mirror, lo, hi):
        """Where the pixels px0..px1 fall between lo and hi."""
        if not k: return
        i0, i1 = sorted(((lo - off)/k, (hi - off)/k))
        for i in range(math.floor(i0) - 1, math.ceil(i1) + 2):
            a, b = px0/n, px1/n
            if mirror and i % 2: a, b = 1 - b, 1 - a
            p, q = sorted((off + k*(i + a), off + k*(i + b)))
            if q > lo + .01 and p < hi - .01: yield p, q
    up = lambda y0, y1: (PH - y1, PH - y0)
    W = []
    for g, o, col in look_['wins'] if not bare else ():
        for a, b in place(g[0], g[2], PW, r.su, r.s_, mu, s0, s1):
            for e, f in place(*up(g[1], g[3]), PH, r.sv, r.z_, mv, z0, z1):
                m = .06; A, B, E, F_ = max(a, s0 + m), min(b, s1 - m), max(e, z0 + m), min(f, z1 - m)
                if B - A < .45*(b - a) or F_ - E < .45*(f - e) or B - A < .08 or F_ - E < .08: continue
                l, r_ = (g[0] - o[0])*px, (o[2] - g[2])*px; dn, tp = (o[3] - g[3])*py, (g[1] - o[1])*py; W.append(((A, E, B, F_), (max(s0, A - l), max(z0, E - dn), min(s1, B + r_), min(z1, F_ + tp)), col))
    poly = r.poly      # a wall that is no rectangle: everything is cut to its outline
    def across(z):
        S = [a[0] + (b[0] - a[0])*((z - a[1])/(b[1] - a[1])) for a, b in zip(poly[-1:] + poly[:-1], poly) if abs(a[1] - b[1]) > 1e-6 and min(a[1], b[1]) - 1e-6 <= z <= max(a[1], b[1]) + 1e-6]; return (min(S), max(S)) if S else (0, 0)
    def width(e, f): (a, b), (c_, d) = across(e + 1e-4), across(f - 1e-4); return max(a, c_), min(b, d)
    if poly: W = [g for g in W if width(g[1][1], g[1][3])[0] < g[1][0] and width(g[1][1], g[1][3])[1] > g[1][2]]
    # the wall's plane, open where the glass is
    zs = sorted({z0, z1} | {v for g, _, _ in W for v in (g[1], g[3])}); zs = [z for i, z in enumerate(zs) if i == 0 or z - zs[i-1] > 1e-4]
    for a, b in zip(zs, zs[1:]) if not bare else ():
        m = (a + b)/2
        for p, q in cut([(s0, s1)], [(g[0], g[2]) for g, _, _ in W if g[1] < m < g[3]]):
            Q = [(p, a), (q, a), (q, b), (p, b)]; Q = clip(Q, poly) if poly else Q
            if len(Q) > 2: H.put(c, [pl(*v) for v in Q], [range(len(Q))], True)
    for g, o, col in W:
        fc = frame or paint(col, 'metal_painted'); w_ = g[2] - g[0]; window(H, pl, o, g, fc, light, bars, deep, sill=sill and g[3] - g[1] > .3, pane=glass)
    near = [(o[0] - .09, o[1] - .09, o[2] + .09, o[3] + .05) for _, o, _ in W]; out = lambda q: max(.010, min(most, .035 + .0028*(q[0] - base[0]))) if q[0] > base[0] else max(.010, .028 + .0004*(q[0] - base[0]))
    small = lambda a, b: b - a < .02
    if H.far: look_ = {**look_, 'cols': [], 'rows': [q for q in look_['rows'] if (q[1] - q[0])*py > .3]}
    if bare: look_ = {**look_, 'cols': [], 'rows': []}
    for y0, y1, q in look_['rows']:
        for e, f in place(*up(y0, y1), PH, r.sv, r.z_, mv, z0, z1):
            e, f = max(e, z0), min(f, z1); h = out(q)
            if small(e, f): continue
            if poly and width(e, f)[1] - width(e, f)[0] < .05: continue
            for p, t in cut([width(e, f) if poly else (s0, s1)], [(n[0], n[2]) for n in near if n[1] < f and n[3] > e]): p, t = p - (h if p == s0 else 0), t + (h if t == s1 else 0); pad(H, pl, (p, e, t, f), h, paint(q, tex))
    for x0_, x1_, q in look_['cols'] if not poly else ():
        for p, t in place(x0_, x1_, PW, r.su, r.s_, mu, s0, s1):
            p, t = max(p, s0), min(t, s1); h = out(q) + .006
            if small(p, t): continue
            for e, f in cut([(z0, z1)], [(n[1], n[3]) for n in near if n[0] < t and n[2] > p]): pad(H, pl, (p, e, t, f), h, paint(q, tex))
    for a, b_, c_, d, h, col in pads:      # what the rule itself puts on the wall, in pixels: (x0, y0, x1, y1, how far out, colour or material)
        q0_ = lie((a, b_, c_, d))
        if q0_[2] <= box[0] and r.u[1] - r.u[0] < .98 or q0_[0] >= box[2] and r.u[1] - r.u[0] < .98: continue
        mat = col if '__' in col else tinted(tex, col)
        for p, t in place(q0_[0], q0_[2], PW, r.su, r.s_, mu, s0, s1) if r.su else [(s0, s1)]:
            for e, f in place(*up(q0_[1], q0_[3]), PH, r.sv, r.z_, mv, z0, z1) if r.sv else [(z0, z1)]:
                e, f = max(e, z0), min(f, z1); l, r_ = width(e, f) if poly else (s0, s1); p_, t_ = max(p, l), min(t, r_)
                if t_ - p_ < .03 or f - e < .03: continue
                for p_, t_ in cut([(p_, t_)], [(n[0], n[2]) for n in near if n[1] < f and n[3] > e]): pad(H, pl, (p_, e, t_, f), h, mat)
    if blocks and not poly:      # slabs with joints between them
        for p, t in place(blocks[0], blocks[2], PW, r.su, r.s_, mu, s0, s1):
            for e, f in place(*up(blocks[1], blocks[3]), PH, r.sv, r.z_, mv, z0, z1):
                p_, t_, e, f = max(p, s0), min(t, s1), max(e, z0), min(f, z1)
                if t_ - p_ > .06 and f - e > .06: pad(H, pl, (p_, e, t_, f), .045, paint(base, tex), .03)
    if not (look_['rows'] or look_['cols'] or W or blocks or pads or bare): storeys(H, pl, s0, z0, s1, z1, light, across if poly else None)
    t0, t1 = across(z1 - 1e-4) if poly else (s0, s1)
    if crown and abs(pl.n.z) < .2 and t1 - t0 > .8: land.tops.append((pl(t0, z1), pl(t1, z1), pl.n, c, light, z1 - z0) + (() if top else ('open',)))
    if not bare: land.wall.append([pl(*q) for q in poly] if poly else [pl(s0, z0), pl(s1, z0), pl(s1, z1), pl(s0, z1)])
def storeys(H, pl, s0, z0, s1, z1, mat, across=None):
    """A bare tall wall: a band at every storey and corner posts, so that it reads as a building's back."""
    if z1 - z0 < 4 or s1 - s0 < 2: return
    n = max(1, round((z1 - z0)/3.1))
    for i in range(1, n):
        z = z0 + (z1 - z0)*i/n; a, b = across(z) if across else (s0, s1); pad(H, pl, (a - .05, z - .10, b + .05, z + .10), .05, mat, .02)
    if not across:
        for a in (s0, s1 - .34): pad(H, pl, (a, z0, a + .34, z1), .035, mat, .02)
def walls(roof=None, **k):
    def rule(land, slot, F):
        H = heap(land); up = [f for f in F if f.n.z > .75]; R, odd = rects([f for f in F if abs(f.n.z) <= .75])
        for r in R:
            if r.r[2] - r.r[0] > .02 and r.r[3] - r.r[1] > .02: build_wall(land, slot, r, **k)
        for r in odd:
            for f in r.f:
                q = [(p.dot(r.pl.t), p.dot(r.pl.w)) for p in f.p]; q = q if sum(q[i-1][0]*q[i][1] - q[i][0]*q[i-1][1] for i in range(len(q))) > 0 else q[::-1]; o = Rect(r.pl, [min(a for a, _ in q), min(b for _, b in q), max(a for a, _ in q), max(b for _, b in q)], r.su, r.s_, r.sv, r.z_, r.u, r.v); o.turned = r.turned; o.poly = q
                if o.r[2] - o.r[0] > .02 and o.r[3] - o.r[1] > .02: build_wall(land, slot, o, **k)
        if up and callable(roof): roof(land, slot, up)
        elif up: roofs(land, slot, up, roof)
    return rule
def roofs(land, slot, F, mat=None):
    """What looks up on a building: a calm roof skin; narrow strips are the tops of walls."""
    c = mat or tinted('plaster', main_colour(slot)); land.faces(F, c); land.flat += [f.p for f in F]
def flat_roof(mat=None): return lambda land, slot, F: (heap(land), roofs(land, slot, F, mat))

def sweep(H, P, prof, mat, closed=False):
    """A moulding along the line P (all at one height): prof = [(out, up), ...], mitred at the corners; out is to the right of the way."""
    n = len(P); L = []
    for i in range(n):
        d0 = (P[i] - P[i-1]) if i or closed else P[1] - P[0]; d1 = (P[(i+1) % n] - P[i]) if i < n - 1 or closed else d0; d0, d1 = (V((d.x, d.y, 0)).normalized() for d in (d0, d1)); a, b = V((d0.y, -d0.x, 0)), V((d1.y, -d1.x, 0)); m = a + b
        m = a if m.length < .2 else m.normalized()/max(.45, m.normalized().dot(a)); L += [P[i] + m*o + V((0, 0, z)) for o, z in prof]
    k = len(prof); F = [(i*k + j, ((i+1) % n)*k + j, ((i+1) % n)*k + j + 1, i*k + j + 1) for i in range(n if closed else n - 1) for j in range(k - 1)]
    if not closed: F += [tuple(range(k))[::-1], tuple((n - 1)*k + j for j in range(k))]
    H.put(mat, L, F)
def behind(land, T, a, b, c, light, h_=None):
    """A house's back: storeys with plain windows, a drain pipe and coolers. Left out where a wall stands already."""
    H = land.heap; L = (b - a).length
    if L < .3: return
    t = (b - a).normalized(); n = V((t.y, -t.x, 0)); z1 = min(a.z, b.z); near = [p.z for w in land.wall for p in w if min((p - a).xy.length, (p - b).xy.length) < .6]; z0 = z1 - h_ if h_ else min(near or [z1 - 3])      # h_: a wall alone is as high behind as in front (a gate may stand under it)
    if any(T.find_nearest(a.lerp(b, u) + V((0, 0, (z0 - z1)*v)), .2)[0] is not None for u, v in ((.5, .3), (.5, .7))) and L > 1: return
    pl = Plane(n, a.dot(n)); s0, s1 = sorted((a.dot(pl.t), b.dot(pl.t))); W = []; m = max(1, round((z1 - z0)/3.1)); h = (z1 - z0)/m; k = int((s1 - s0 - .8)/2.1); r = land.r
    for j in range(m):
        for i in range(k):
            if h < 2.2 or (i*7 + j*3) % 11 == 5: continue
            x = s0 + (s1 - s0)*(i + .5)/k; z = z0 + h*j + 1.0; W.append((x - .42, z, x + .42, min(z + 1.15, z0 + h*(j + 1) - .5)))
    zs = sorted({z0, z1} | {v for g in W for v in (g[1], g[3])})
    for e, f in zip(zs, zs[1:]):
        for p, q in cut([(s0, s1)], [(g[0], g[2]) for g in W if g[1] < (e + f)/2 < g[3]]): H.put(c, [pl(p, e), pl(q, e), pl(q, f), pl(p, f)], [(0, 1, 2, 3)], True)
    for i, g in enumerate(W):
        window(H, pl, (g[0] - .08, g[1] - .08, g[2] + .08, g[3] + .08), g, light, light, (1, 2), .10, .03)
        if i % 9 == 4 and g[1] - z0 > 3: pad(H, pl, (g[0] + .05, g[1] - .62, g[2] - .05, g[1] - .12), .34, 'metal_painted__c8ccd0', .03); pad(H, pl, (g[0] + .14, g[1] - .54, g[0] + .52, g[1] - .20), .35, 'metal_painted__5c646e', .01)
    if L > 2: storeys(H, pl, s0, z0, s1, z1, light)
    if L > 3: x = s1 - .55; land.m.tube([pl(x, z0, .10), pl(x, z1 - .3, .10)], .065, 'metal_painted__84888e', 8); [pad(H, pl, (x - .11, z0 + h*(j + .5) - .04, x + .11, z0 + h*(j + .5) + .04), .12, 'metal_painted__6c7076', .01) for j in range(m)]
MACHINES = ('hd_roof_fan', 'hd_roof_box', 'hd_roof_pipe', 'hd_roof_tank', 'hd_roof_house')
def crowns(land):
    """A cornice with parapet on every top edge above which no wall goes on; behind it a roof with machines, where the old one had none."""
    H = land.heap; Z = V((0, 0, 1)); P, Q = [], []
    for w in land.wall: n = len(P); P += w; Q.append(range(n, n + len(w)))
    if not Q: return
    T = BVHTree.FromPolygons(P, Q); E = []
    for a, b, n, c, light, h, *o in land.tops:
        m = max(1, round((b - a).length/1.0)); free = [T.find_nearest(a.lerp(b, (i + .5)/m) + Z*.16, .12)[0] is None for i in range(m)]; i = 0
        while i < m:
            if not free[i]: i += 1; continue
            j = i
            while j < m and free[j]: j += 1
            if j - i > .55*m or j - i > 5: E.append([a.lerp(b, i/m), a.lerp(b, j/m), c, light, h, o])
            i = j
    seen = []; U = []
    for e in E:      # two layers of the same wall have one cornice
        if any((e[0] - s[0]).length < .2 and (e[1] - s[1]).length < .2 for s in U): continue
        U.append(e)
    chains = []
    while U:
        a, b, c, light, h, o = U.pop(0); K = [a, b]; more = True; Q = [(a, b)]; meet = lambda p, q: (p - q).xy.length < .22 and abs(p.z - q.z) < .8
        while more:
            more = False
            for e in U:
                if meet(e[0], K[-1]): K.append(e[1]); Q.append(e[:2]); U.remove(e); more = True; break
                if meet(e[1], K[0]): K.insert(0, e[0]); Q.append(e[:2]); U.remove(e); more = True; break
        top = max(p.z for p in K); K = [V((p.x, p.y, top)) for p in K]      # walls of one house that end at slightly different heights get one cornice; the lower ones are built up to it
        for p, q in Q:
            if top - min(p.z, q.z) > .03: H.put(c, [p, q, V((q.x, q.y, top)), V((p.x, p.y, top))], [(0, 1, 2, 3)], True)
        closed = len(K) > 3 and (K[0] - K[-1]).length < .22; K = K[:-1] if closed else K
        S = [K[0]]      # no corners in a straight line
        for p, q in zip(K[1:], K[2:]):
            if (p - S[-1]).normalized().dot((q - p).normalized()) < .999: S.append(p)
        S.append(K[-1]); chains.append((S, closed, c, light, h, o))
    flat = [f for f in land.flat]; r = land.r
    for K, closed, c, light, h, o_ in chains:
        s = .55 if h < 2.4 else 1; lift = .20*s; prof = [(o*s, z*s) for o, z in ((0, -.34), (.05, -.32), (.06, -.20), (.13, -.13), (.15, -.10), (.15, .15), (.13, .19), (.10, .20), (-.24, .20), (-.27, .19), (-.28, .16), (-.28, -.5))]
        L = sum((q - p).length for p, q in zip(K, K[1:]))
        if L < 1.0: continue
        G = list(K); tall = K[0].z - min([p.z for w in land.wall for p in w if min((p - q).xy.length for q in K) < .6] or [K[0].z]); back = not (closed or o_ or H.far or L < 3 or (h if len(K) == 2 else tall) < 2)
        if not closed and len(K) > 2:      # the missing corner: where the first and the last wall's directions meet
            a, b = (K[1] - K[0]).xy, (K[-1] - K[-2]).xy; w = (K[-1] - K[0]).xy; d = b.x*a.y - b.y*a.x; k = (w.x*a.y - w.y*a.x)/d if abs(d) > .5*a.length*b.length else None      # K[0] + b*k = K[-1] + a*q
            if len(K) == 3 or k is not None and k*b.length > .4 and k*b.length < 40: G.append(K[0] + K[2] - K[1] if len(K) == 3 else V((K[0].x + b.x*k, K[0].y + b.y*k, K[0].z)))
        elif back: n_ = V(((K[1] - K[0]).y, -(K[1] - K[0]).x, 0)).normalized(); G += [K[1] - n_*.5, K[0] - n_*.5]      # a wall alone gets some thickness
        if back and abs(sum(G[i-1].x*G[i].y - G[i].x*G[i-1].y for i in range(len(G))))/2 > .5:
            sweep(H, G, prof, light, True); B = G[len(K) - 1:] + G[:1]
            for a, b in zip(B, B[1:]): behind(land, T, a, b, c, light, h if len(K) == 2 else None)
        else: sweep(H, K, prof, light, closed)
        if len(G) < 4 or o_: continue      # o_: a yard's wall, no roof behind it
        area = abs(sum(G[i-1].x*G[i].y - G[i].x*G[i-1].y for i in range(len(G))))/2; mid = sum(G, V((0, 0, 0)))/len(G); z = min(p.z for p in G)
        if area < 3: continue
        over = [f for f in flat if min(p.z for p in f) > z - 3 and min(p.x for p in f) - .1 <= mid.x <= max(p.x for p in f) + .1 and min(p.y for p in f) - .1 <= mid.y <= max(p.y for p in f) + .1]
        if over: z = max(p.z for p in over[0])
        else:
            z -= .42*s; q = [V((p.x, p.y, z)) for p in G]; up = sum((q[i-1].x*q[i].y - q[i].x*q[i-1].y) for i in range(len(q))) > 0; land.m.quad(q if up else q[::-1], tinted('plaster', '8c8c90'))
        n = min(4, int(area/9)); put = []; x0, x1, y0, y1 = min(p.x for p in G), max(p.x for p in G), min(p.y for p in G), max(p.y for p in G)
        ins = lambda x, y: sum(((a.y > y) != (b.y > y)) and x < (b.x - a.x)*(y - a.y)/((b.y - a.y) or 1e-9) + a.x for a, b in zip(G[-1:] + G[:-1], G)) % 2 == 1
        for _ in range(60):
            if len(put) >= n: break
            x, y = r.uniform(x0, x1), r.uniform(y0, y1)
            if all(ins(x + a, y + b) for a in (-1.15, 1.15) for b in (-1.15, 1.15)) and all((V((x, y)) - V(p)).length > 2.3 for p in put): put.append((x, y)); land.put(MACHINES[(len(put) + r.randrange(3)) % 5], (x, y, z), r.choice((0, 90, 180, 270)), r.uniform(.85, 1.05))
def glazing(land, slot, F):
    """Old glass behind an old wall with holes goes (the windows have panes of their own); what stands free stays glass."""
    heap(land); land.late.insert(0, lambda l: panes_left(l, F))
def panes_left(land, F):
    P, Q = [], []
    for w in land.wall: n = len(P); P += w; Q.append(range(n, n + len(w)))
    if not Q: return land.faces(F, 'window')
    T = BVHTree.FromPolygons(P, Q); keep_ = []
    for f in F:
        S = [f.middle.lerp(p, .8) for p in f.p] + [f.middle]
        if sum(T.find_nearest(p, .75)[0] is not None for p in S) < len(S)*.5: keep_.append(f)
    if keep_: land.faces(keep_, 'window')

def texel(slot, f):
    """The mean colour (RRGGBB) of what a face shows, and its middle in pixels (y from above)."""
    a = pixels(slot); h, w = a.shape[:2]; mu, mv = flips(slot); u0, u1, v0, v1 = min(q[0] for q in f.uv), max(q[0] for q in f.uv), min(q[1] for q in f.uv), max(q[1] for q in f.uv); C, X, Y = [], [], []
    for i in range(6):
        for j in range(6):
            u, v = u0 + (u1 - u0)*(i + .5)/6, v0 + (v1 - v0)*(j + .5)/6
            if len(f.uv) == 4 or f.holds(u, v) or u1 - u0 < 1e-4 or v1 - v0 < 1e-4:
                fold = lambda x, m: (lambda t: 2 - t if t > 1 else t)(x % 2) if m else x % 1
                x, y = min(w - 1, int(fold(u, mu)*w)), min(h - 1, int(fold(v, mv)*h)); X.append(x); Y.append(h - 1 - y)
                if a[y, x, 3] > 110: C.append(a[y, x, :3])
    m = np.median(C, 0) if C else None; return (None if m is None else '%02x%02x%02x' % tuple(int(q) for q in m)), sum(X)/max(1, len(X)), sum(Y)/max(1, len(Y))
def magenta(c): r, g, b = (int(c[i:i+2], 16) for i in (0, 2, 4)); return r > 150 and b > 150 and g < 110
def beside(land, slot, f):
    """The colour of the nearest wall that has another picture: for places the old game left in magenta."""
    best = min(((g.middle - f.middle).length, s) for s, G in land.S.items() if s != slot and key(s) not in ('h_mado', 'black') for g in G); return main_colour(best[1])
def solid(land, slot, F, bevel=.02, pick=None, tex='metal_painted'):
    """Small built things: the old faces welded to bodies, edges rounded, each face in the colour its picture shows there. pick(colour, x, y, face) may give a material or None (leave out)."""
    bm = bmesh.new(); lay = bm.faces.layers.int.new('c'); M = []; seen = {}
    for f in F:
        c, x, y = texel(slot, f)
        if c is None: continue
        if magenta(c): c = beside(land, slot, f)
        q = lab([int(c[i:i+2], 16) for i in (0, 2, 4)]); c = next((d for d, e in seen.items() if np.linalg.norm(e - q) < 6), c); seen.setdefault(c, q); mat = pick(c, x, y, f) if pick else tinted(tex, c)
        if mat is None: continue
        if mat not in M: M.append(mat)
        try: g = bm.faces.new([bm.verts.new(p) for p in f.p]); g[lay] = M.index(mat)
        except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.004); bm.normal_update()
    e = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(28) and e.calc_length() > bevel]
    if e and bevel: bmesh.ops.bevel(bm, geom=e, offset=bevel, offset_type='OFFSET', segments=2, profile=.6, affect='EDGES', clamp_overlap=True)
    for i, mat in enumerate(M):
        part = bmesh.new(); at = {}
        for g in bm.faces:
            if g[lay] != i: continue
            try: part.faces.new([at.setdefault(v, None) or at.__setitem__(v, part.verts.new(v.co)) or at[v] for v in g.verts])
            except ValueError: pass
        land.m.add(part, mat)
    bm.free()
def solids(**k): return lambda land, slot, F: solid(land, slot, F, **k)

def sheet(land, slot, F, ART, base=None, tex='metal_painted', thick=.05):
    """A sign made of shapes. ART: ('rect', x0, y0, x1, y1, out, colour), ('disc', x, y, r, out, colour), ('poly', [(x, y)...], out, colour) in pixels of the old picture (y from above); what lies on a face is made on it.
    Each face gets its ground plate in base (or its own colour)."""
    H = heap(land); h, w = pixels(slot).shape[:2]; R, odd = rects(F)
    for r in R + odd:
        s0, z0, s1, z1 = r.r; pl = r.pl; live = r.su and r.sv
        c = base or texel(slot, r.f[0])[0]
        if c is None: continue
        if base is False and (r in odd or min(s1 - s0, z1 - z0) < .03): continue
        if r in odd or min(s1 - s0, z1 - z0) < .03:
            for f in r.f: H.put(tinted(tex, c), f.p, [range(len(f.p))])
            continue
        if base is not False: pad(H, pl, (s0, z0, s1, z1), .012, tinted(tex, c), .01)
        if not live: continue
        ru, rv = (r.v, r.u) if r.turned else (r.u, r.v)
        for A in ART:
            P = [(A[1], A[2]), (A[3], A[2]), (A[3], A[4]), (A[1], A[4])] if A[0] == 'rect' else [(A[1] + A[3]*math.cos(t), A[2] + A[3]*math.sin(t)) for t in (2*math.pi*i/28 for i in range(28))] if A[0] == 'disc' else A[1]; mx, my = (sum(p[i] for p in P)/len(P) for i in (0, 1)); out, col = A[-2], tinted(tex, A[-1])
            for du in range(math.floor(ru[0] + .02), max(math.floor(ru[0] + .02) + 1, math.ceil(ru[1] - .02))):
                for dv in range(math.floor(rv[0] + .02), max(math.floor(rv[0] + .02) + 1, math.ceil(rv[1] - .02))):
                    if not (ru[0] - .02 <= mx/w + du <= ru[1] + .02 and rv[0] - .02 <= 1 - my/h + dv <= rv[1] + .02): continue
                    Q = [((1 - y/h + dv, x/w + du) if r.turned else (x/w + du, 1 - y/h + dv)) for x, y in P]; Q = [(r.su*a + r.s_, r.sv*b + r.z_) for a, b in Q]
                    if A[0] == 'rect':
                        q = (max(s0, min(a for a, _ in Q)), max(z0, min(b for _, b in Q)), min(s1, max(a for a, _ in Q)), min(z1, max(b for _, b in Q)))
                        if q[2] - q[0] > .01 and q[3] - q[1] > .01: pad(H, pl, q, out, col, .008, .004)
                        continue
                    if sum(Q[i-1][0]*Q[i][1] - Q[i][0]*Q[i-1][1] for i in range(len(Q))) < 0: Q = Q[::-1]
                    n = len(Q); H.put(col, [pl(a, b, .004) for a, b in Q] + [pl(a, b, out) for a, b in Q], [range(n, 2*n)] + [(i, (i+1) % n, n + (i+1) % n, n + i) for i in range(n)])
def sheets(ART, **k): return lambda land, slot, F: sheet(land, slot, F, ART, **k)
def star(x, y, r, n=4, q=.28, a=0): return [(x + (r if i % 2 == 0 else r*q)*math.sin(math.pi*i/n + a), y - (r if i % 2 == 0 else r*q)*math.cos(math.pi*i/n + a)) for i in range(2*n)]
def arc(x, y, r, a, b, n=14): return [(x + r*math.cos(math.radians(a + (b - a)*i/n)), y + r*math.sin(math.radians(a + (b - a)*i/n))) for i in range(n + 1)]
