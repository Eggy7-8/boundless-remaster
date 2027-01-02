"""Rules for the Celestial Tower: its round floors (338-341, in42_*, tomb02) and its roof in the clouds (342, o23_*). The bell itself is o22_290 in celestial.py."""
from terrain import *
from land_relief import *
import house_parts as hp, room_parts as rp
from land_charge import srgb
GREY = '9a9cb0'; BLUE = ('6a84b0', '4c6490', '98aed0', '3a4c74')
def light(f): return sum(max(c[:3]) for c in f.c)/len(f.c)/255
def inked(land, F, mat, k=(1, 1), glow=1.0):
    """The same faces in a drawn surface; the picture's own place, and the dark the old corners had."""
    bm = bmesh.new(); u = bm.loops.layers.uv.new('u'); cols = []
    for f in F:
        vs = [bm.verts.new(p) for p in f.p]; g = bm.faces.new(vs); cols += [min(1, max(c[:3])/255*glow) for c in f.c]
        for l, q in zip(g.loops, f.uv): l[u].uv = (q[0]*k[0], q[1]*k[1])
    at = len(land.m.bm.verts); land.m.add(bm, mat, uv='keep', smooth=False); land.m.bent.update((at + i, (None, (c, c, c))) for i, c in enumerate(cols))
def laid(mat, k=(1, 1), glow=1.0): return lambda land, slot, F: inked(land, F, mat, k, glow)
def arcade(land, slot, F):
    """Niches of brick under arches, pillars with rings between them. Only what stands across from the camera gets its depth; the near side is not seen."""
    m = land.m; inked(land, F, tinted('brick', '5e6074'), (2, 2)); seen = set()
    for f, i, j, p in cells(F):
        L = light(f)
        if f.n.y > .05 or p.z > 13 or L < .08: continue
        o = f.at(i, j); U, W = f.at(i + 1, j) - o, f.at(i, j + 1) - o; w, h = U.length, W.length; T = Matrix((U/w, -f.n, W/h)).transposed().to_4x4(); T.translation = o; s = lambda c, k=1: tinted('plaster', rp.tone(c, max(.12, L*k))); R = w*.36; top = h*.94 - .1; mid = top - R - .06
        arch = [(0, mid), (w/2 - R, mid)] + [(w/2 - R*math.cos(t), mid + R*math.sin(t)) for t in (math.pi*q/12 for q in range(1, 12))] + [(w/2 + R, mid), (w, mid), (w, h - .3), (0, h - .3)]
        m.prism(arch, -.20, .02, s('a2a4b8'), .025, M=T); inner = [(w/2 - (R + .16)*math.cos(t), mid + (R + .16)*math.sin(t)) for t in (math.pi*q/12 for q in range(13))]; ring = [(w/2 - R*math.cos(t), mid + R*math.sin(t)) for t in (math.pi*q/12 for q in range(13))]
        for a in range(12): m.prism([ring[a], ring[a+1], inner[a+1], inner[a]], -.27, -.15, s(('bcbecf', 'aeb0c4')[a % 2]), .018, M=T)
        m.box((0, -.30, h - .32), (w, .02, h - .16), s('b4b6c8'), .03, M=T); m.box((0, -.22, h - .16), (w, .02, h), s('8688a0'), .02, M=T); m.box((w/2 - R, -.20, 0), (w/2 + R, .02, .16), s('b4b6c8'), .025, M=T)
        for x in (0, w):
            k = tuple(round(c*4) for c in T @ V((x, 0, 0)))
            if k in seen: continue
            seen.add(k); e = w/2 - R; C = T @ Matrix.Translation((x, -.02, 0))
            m.lathe([(e*1.05, 0), (e*1.05, .22), (e*.95, .26), (e*.86, .30), (e*.86, mid*.34), (e*.97, mid*.34 + .03), (e*.97, mid*.34 + .10), (e*.88, mid*.34 + .13), (e*.97, mid*.34 + .16), (e*.97, mid*.34 + .23), (e*.86, mid*.34 + .26), (e*.84, mid - .16), (e*1.02, mid - .06), (e*1.02, mid + .05)], (0, 0, 0), s('a8aabd'), 10, M=C, smooth=False)
def stairs(tread, side='7c7e92', rise=.2):
    """A slope cut into flat steps at every .2 m of height, with a light nose drawn by the cut edge."""
    def rule(land, slot, F):
        flat = [f for f in F if not .25 < f.n.z < .985]; inked(land, flat, tinted('tower_block', side), (1, 1))
        mean = sum(light(f) for f in F)/len(F)
        for f in F:
            if f in flat: continue
            L = max(.12, mean); c = tinted(tread[0], rp.tone(tread[1], round(L*8)/8 or .12))
            for k in range(math.floor(min(p.z for p in f.p)/rise - .01), math.ceil(max(p.z for p in f.p)/rise)):
                Q = list(f.p)
                for z, q in ((k*rise, 1), ((k + 1)*rise, -1)):
                    R = []
                    for a, b in zip(Q, Q[1:] + Q[:1]):
                        u, v = (a.z - z)*q, (b.z - z)*q
                        if u >= 0: R.append(a)
                        if u*v < 0: R.append(a.lerp(b, u/(u - v)))
                    Q = R
                Q = [p for i, p in enumerate(Q) if (p - Q[i-1]).length > .005]
                if len(Q) > 2: land.m.prism([(p.x, p.y) for p in Q], k*rise - .12, k*rise + .12, c, .0, axis='z')
    return rule
def turning(land, slot, F):
    """The tower's winding stairs: one picture is one step of the old slope, here two boards of half the height, each with a pale stone nose."""
    flat = [f for f in F if not .25 < f.n.z < .985]; inked(land, flat, tinted('tower_block', '7c7e92'), (1, 1)); tone = {}; slope = [f for f in F if f not in flat]; whole = []; K = lambda p: tuple(round(c*50) for c in p); by = {}
    for f in slope:
        if len(f.p) == 3:
            for i in range(3):
                if abs(f.uv[i][0] - f.uv[i-1][0]) > .9 and abs(f.uv[i][1] - f.uv[i-1][1]) > .9: by.setdefault(frozenset((K(f.p[i]), K(f.p[i-1]))), []).append((f, (i + 1) % 3))
    for pair in by.values():      # the two triangles of one step: its edges must run straight from rail to rail
        if len(pair) != 2: continue
        (f, i), (g, j) = pair; a, b, c, d = f.p[i], f.p[(i+1) % 3], g.p[j], f.p[(i+2) % 3]; u = f.uv[i][0]
        if abs(f.uv[(i+1) % 3][0] - u) > .5: b, d = d, b      # a-b runs down the stairs, a-d from rail to rail
        whole += [f, g]; A, B = (a, d), (b, c)
        if A[0].z < B[0].z: A, B = B, A
        L = max(.12, round(light(f)*8)/8); run = (A[1] - A[0]).length; side = B[0] - A[0]
        for k in (0, 1):
            e = [[A[q].lerp(B[q], t) for q in (0, 1)] for t in (k/2, k/2 + .40, k/2 + .5)]; z = A[0].z + (B[0].z - A[0].z)*(k/2 + .25)
            for (p, q), (r_, t), mat, c_, up in ((e[0], e[2], 'planks', 'a8906c', 0), (e[1], e[2], 'plaster', 'b4b0ba', .03)):
                P = [p, q, t, r_]
                if (q - p).cross(t - p).z < 0: P = [q, p, r_, t]
                bm = bmesh.new(); l_ = bm.loops.layers.uv.new('u'); T = [bm.verts.new((p.x, p.y, z + up)) for p in P]; D = [bm.verts.new((p.x, p.y, z + (-.03 if any(p is w for w in e[0]) else -.28 if any(p is w for w in e[2]) else -.23))) for p in P]; h = (P[3] - P[0]).length/2
                for vs, U in [(T, ((0, h), (run/2, h), (run/2, 0), (0, 0)))] + [((T[i-1], D[i-1], D[i], T[i]), ((0, .16), (0, 0), (run/2, 0), (run/2, .16))) for i in range(4)]:
                    for l, q_ in zip(bm.faces.new(vs).loops, U): l[l_].uv = q_
                land.m.add(bm, tinted(mat, rp.tone(c_, L)), uv='keep', smooth=False)
    for f in slope:
        if f in whole: continue
        vs = [q[1] for q in f.uv]; a = f.at(0, 0) - f.at(1, 0); run = a.length; down = 1 if f.at(0, 1).z > f.at(0, 0).z else -1
        for k in range(math.floor(min(vs)*2 + .01), math.ceil(max(vs)*2 - .01)):
            z = f.at(.5, (k + .5)/2).z; L = tone.setdefault((round(z, 1), k % 2), max(.12, round(light(f)*8)/8)); edge = k if down > 0 else k + 1
            for lo, hi, mat, c, up in ((k, k + 1, 'planks', 'a8906c', 0), (edge, edge + .2*down, 'plaster', 'b4b0ba', .03)):
                lo, hi = sorted((lo/2, hi/2)); Q = list(f.uv)
                for w, q in ((lo, 1), (hi, -1)):
                    R = []
                    for a, b in zip(Q, Q[1:] + Q[:1]):
                        u, v = (a[1] - w)*q, (b[1] - w)*q
                        if u >= 0: R.append(a)
                        if u*v < 0: t = u/(u - v); R.append((a[0] + (b[0] - a[0])*t, a[1] + (b[1] - a[1])*t))
                    Q = R
                Q = [q for i, q in enumerate(Q) if math.dist(q, Q[i-1]) > .002]
                if len(Q) < 3: continue
                bm = bmesh.new(); l_ = bm.loops.layers.uv.new('u'); P = [f.at(*q) for q in Q]; T = [bm.verts.new((p.x, p.y, z + up)) for p in P]; B = [bm.verts.new((p.x, p.y, z - .32)) for p in P]; g = bm.faces.new(T)
                for l, q in zip(g.loops, Q): l[l_].uv = (q[0]*run/2, q[1]*.6)
                for i in range(len(Q)):
                    if abs(Q[i][1] - Q[i-1][1]) > .004 and .01 < (Q[i][0] + Q[i-1][0])/2 < .99: continue      # the cut between two triangles of one step
                    g = bm.faces.new((T[i-1], B[i-1], B[i], T[i]))
                    for l, q in zip(g.loops, ((Q[i-1][0]*run/2, 0), (Q[i-1][0]*run/2, .16), (Q[i][0]*run/2, .16), (Q[i][0]*run/2, 0))): l[l_].uv = q
                land.m.add(bm, tinted(mat, rp.tone(c, L)), uv='keep', smooth=False)
def parapet(land, slot, F):
    """The stairs' railing: rails and turned bars in place of the painted tracery."""
    seen = []; m = land.m
    for f in F:
        if abs(f.n.z) > .5: inked(land, [f], tinted('plaster', GREY)); continue
        us, vs = [q[0] for q in f.uv], [q[1] for q in f.uv]
        if max(us) - min(us) < .02 or max(vs) - min(vs) < .02: inked(land, [f], tinted('plaster', GREY)); continue
        L = max(.12, round(light(f)*8)/8); s = lambda c: tinted('plaster', rp.tone(c, L)); g = lambda u, v: f.at(u, v); u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs); a, b, c, d = g(u0, v0), g(u1, v0), g(u1, v1), g(u0, v1); mid = (a + b + c + d)/4
        if (d - a).length > 2.2 or (d - a).length < .3: inked(land, [f], tinted('tower_block', '7c7e92')); continue
        if any((mid - q).length < .22 for q in seen): continue
        seen.append(mid); beam(m, d, c, .16, s('c0c2d2'), .12, .02); beam(m, a.lerp(d, .08), b.lerp(c, .08), .14, s('8e90a6'), .12, .02); n = max(1, round((b - a).length/.26))
        for i in range(n): t = (i + .5)/n; p, q = a.lerp(b, t), d.lerp(c, t); m.cyl(p, q, .032, s('a6a8bc'), 6, 0); e = p.lerp(q, .5); m.cyl(e - V((0, 0, .07)), e + V((0, 0, .07)), .062, s('b6b8ca'), 6, 0)
        m.cyl(a, d + V((0, 0, .10)), .07, s('9496ac'), 8, .01)
def graves(land, slot, F):
    m = land.m; T_ = lambda c: tinted('plaster', c)
    def face(M, w, h):      # ring, cross and two lines: the old picture's sign, raised
        k = min(w, h)*.24; hp.ring(m, (0, -.02, h*.64), k*.72, k, .035, T_(BLUE[3]), 18, M); m.box((-k*.5, -.03, h*.64 - k*.13), (k*.5, .01, h*.64 + k*.13), T_(BLUE[3]), .006, M=M); m.box((-k*.13, -.032, h*.64 - k*.5), (k*.13, .01, h*.64 + k*.5), T_(BLUE[3]), .006, M=M)
        for z in (.30, .18): m.box((-w*.27, -.03, h*z - .02), (w*.27, .01, h*z + .025), T_(BLUE[3]), .006, M=M)
    for g, lo, hi in groups(F, .02):
        x, y, z = (lo.x + hi.x)/2, (lo.y + hi.y)/2, lo.z; W, D, H = hi.x - lo.x, hi.y - lo.y, hi.z - lo.z
        if H > 1.15:
            n = max(1, round(W/1.5))
            for i in range(n):
                c = lo.x + W*(i + .5)/n; w = W/n*.94; B = Matrix.Translation((c, lo.y, z)); m.box((-w/2 - .02, -.03, -.06), (w/2 + .02, D, .16), T_(BLUE[1]), .03, M=B)
                P = [(-w/2 + .05, .14), (w/2 - .05, .14), (w/2 - .05, H - .30), (w/2 - .24, H), (-w/2 + .24, H), (-w/2 + .05, H - .30)]; m.prism(P, .10, D - .04, T_(BLUE[0]), .045, M=B); m.prism([(a*.80, .30 + (b - .14)*.84) for a, b in P], .05, .14, T_(BLUE[2]), .02, M=B); face(B @ Matrix.Translation((0, .05, .30)), w*.74, (H - .14)*.84)
        else:
            n = max(1, round(W/1.75)); m.box((lo.x, lo.y, z - .06), (hi.x, hi.y, z + H*.42), T_(BLUE[1]), .04); m.box((lo.x + .07, lo.y + .07, z + H*.42), (hi.x - .07, hi.y - .07, z + H*.50), T_(BLUE[0]), .02)
            for i in range(n):
                c = lo.x + W*(i + .5)/n; w = min(1.30, W/n*.78); S = Matrix.Translation((c, lo.y + .16, z + H*.56)) @ Matrix.Rotation(-math.pi/2 + .10, 4, 'X'); h = D - .34; m.prism([(-w/2, 0), (w/2, 0), (w/2, h - .2), (w/2 - .16, h), (-w/2 + .16, h), (-w/2, h - .2)], 0, .24, T_(BLUE[0]), .035, M=S); m.prism([(-w*.40, h*.08), (w*.40, h*.08), (w*.40, h*.80), (w*.28, h*.92), (-w*.28, h*.92), (-w*.40, h*.80)], -.03, .05, T_(BLUE[2]), .015, M=S); face(S @ Matrix.Translation((0, -.03, h*.06)), w*.8, h*.86)
def doorway(land, slot, F): inked(land, F, 'lamp__9fb0c4', glow=1)
# ---- the roof
SEA, STEP = -18.25, .25
def cloud(land, px, py):
    """One flat cloud, round heads over a flat foot, its edge in pixel steps: shade, body and light a little above each other."""
    r, m = land.r, land.m; R = r.uniform(2.2, 4.6); j = r.choice((0, 0, 1, 1, 2)); z = SEA + .5 + j*.8 + r.uniform(0, .3)
    E = [(px + t*R*1.5, py + h*R, R*w, R*w*.62) for t, h, w in [(-.75, 0, .62), (.75, -.02, .58), (r.uniform(-.25, .1), .22, .85), (r.uniform(.25, .5), .15, .6)]]; low = py - R*.22
    for grow, dx, dy, up, c in zip((0, 0, -.28*R), (0, 0, -STEP), (-2*STEP, 0, STEP), (0, .06, .12), (('93add1', 'a3bada', 'b0c5e0'), ('9fb6d7', 'b2c6e1', 'c1d2e8'), ('aac0dd', 'bfd0e7', 'cedbed'))[j]):
        bm = bmesh.new()
        for i in range(math.floor((low - 1)/STEP), math.ceil((py + R)/STEP)):
            y = i*STEP; X = [(x - h, x + h) for x, yy, rx, ry in E for q in [1 - ((y + STEP/2 - yy)/(ry + grow))**2] if q > 0 for h in [(rx + grow)*math.sqrt(q)]]
            if not X or y + STEP/2 < low - grow: continue
            x0, x1 = (round(t/STEP)*STEP + dx for t in (min(x[0] for x in X), max(x[1] for x in X))); y += dy; bm.faces.new([bm.verts.new(q) for q in ((x0, y, z + up), (x1, y, z + up), (x1, y + STEP, z + up), (x0, y + STEP, z + up))])
        m.add(bm, 'flat__' + c, smooth=False)
def clouds(land, slot, F):
    """The sea of clouds far below: a calm blue sheet, on it flat clouds in three layers, paler the higher they lie."""
    r = land.r; inked(land, [Face([V((p.x, p.y, SEA)) for p in f.p], f.uv, [(255,)*3]*len(f.c)) for f in F if f.n.z > .1], 'flat__86a0c6')
    for f in F:
        if f.n.z < .4: continue
        for k in range(int(f.area/48 + r.random())): a, b, c = f.p[0], *r.choice([(f.p[i], f.p[i+1]) for i in range(1, len(f.p) - 1)]); u, v = sorted((r.random(), r.random())); p = a*u + b*(v - u) + c*(1 - v); cloud(land, p.x, p.y)
def beyond(land):
    """The same sea past the old sheet's edge, so that no picture shows where it ends."""
    land.m.quad([(-130, -60, SEA - .05), (130, -60, SEA - .05), (130, 160, SEA - .05), (-130, 160, SEA - .05)], 'flat__86a0c6')
    for i in range(190):
        x, y = land.r.uniform(-100, 100), land.r.uniform(-40, 125)
        if abs(x) > 38 or not -16 < y < 54: cloud(land, x, y)
def frame(land):
    """The bell's frame: two white posts that lean in, blue panels, a dark green beam. It stands where o22_290 stands in zone 342."""
    m = land.m; T = Matrix.Translation((.5, 6.5, 7)); pale, blue, dark = (tinted('plaster', c) for c in ('e4e6ea', '5a9ade', '4e6a5a'))
    for s in (-1, 1):
        S = T @ Matrix.Diagonal((s, 1, 1, 1)); m.box((1.02, -1.18, .0), (2.0, -.34, .18), pale, .03, M=S); m.box((1.10, -1.10, .18), (1.92, -.42, .36), tinted('plaster', 'c8ccd4'), .03, M=S)
        m.prism([(1.20, .36), (1.84, .36), (1.52, 1.6), (1.36, 3.0), (1.06, 3.0), (1.10, 1.6)], -1.02, -.50, pale, .04, M=S); m.prism([(1.34, .55), (1.66, .55), (1.42, 1.6), (1.28, 2.72), (1.16, 2.72), (1.22, 1.6)], -1.05, -.47, blue, .015, M=S)
        for z in (.85, 1.35, 1.85, 2.3): m.box((1.24, -1.08, z - .03), (1.60 - (z - .8)*.16, -.44, z + .03), tinted('plaster', '8cc4f4'), .01, M=S)
        m.box((.98, -1.06, 2.98), (1.44, -.46, 3.14), tinted('plaster', 'c8ccd4'), .025, M=S); m.prism([(.44, 3.44), (.74, 3.30), (1.12, 3.14), (1.12, 3.06), (.44, 3.06)], -.84, -.68, dark, .02, M=S)
    m.box((-1.04, -.86, 3.16), (1.04, -.66, 3.36), dark, .03, M=T); m.prism([(-.62, 3.34), (.62, 3.34), (.48, 3.60), (-.48, 3.60)], -.84, -.68, dark, .025, M=T)
def paving(land, slot, F):
    inked(land, F, tinted('tower_zigzag', '7888c0'), (.5, .5), 1.2)
    if land.name == 'map521_8' and frame not in land.late: land.late += [frame, beyond]
wood = ('planks', 'a8906c')
RULES = [(r'in42_fl01', laid(tinted('tower_cobble', 'a8acc4'), (.5, .5))), (r'in42_fl02', laid(tinted('tower_cobble', '70748e'), (.5, .25))), (r'in42_light_[ab]', drop), (r'in42_win01', doorway), (r'in42_wl01', arcade), (r'in42_slop01', turning), (r'in42_slop02', parapet),
    (r'd17_slope_a', laid(tinted('tower_block', '80829a'))), (r'tomb02', graves), (r'o23_cloud_a', clouds), (r'o23_kumo_a', drop), (r'o23_hole', lambda l, s, F: None if s.endswith('g') else l.faces(F, 'flat__0c0e14')),
    (r'o23_yuka_a', laid(tinted('tower_cobble', 'c2c6d6'), (.5, .5), 1.2)), (r'o23_yuka_a_', laid(tinted('tower_cobble', '9a9eb0'), (.5, .5), 1.2)), (r'o23_yuka_b', paving), (r'o23_wall_a', laid(tinted('tower_block', 'd0d2de'), glow=1.2)), (r'o23_wall_b', reliefs(depth=.08)), (r'o23_wall_c', laid(tinted('tower_block', 'b4c2d0'), (1, 1), 1.2)),
    (r'o23_slope_a', stairs(('plaster', 'eceef4'), 'b4b6c0')), (r'o23_slop_b', stairs(wood))]
