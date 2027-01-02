"""Undella Town, Route 13 and their rooms: palms (hd_palm_*), the villas of o16, the town's own houses (o17), the ruined hut (o58_459).
  convert/blend.sh art/models/undella.py [names]      without names: everything, and the copies of things made elsewhere (SAME)"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drift_parts import *
import terrain      # before land_relief, which needs it
from land_relief import tinted
import json, struct
SAME = {**{f'i46_{k}': v for k, v in {11: 'i0_11', 12: 'i3_12', 14: 'i0_14', 15: 'i0_15', 16: 'i0_16', 18: 'i0_18', 19: 'i0_19', 20: 'i0_20', 25: 'i0_25', 35: 'i67_35', 77: 'i66_77', 94: 'i0_94'}.items()},
        **{f'i86_{k}': v for k, v in {2: 'i0_2', 11: 'i0_11', 14: 'i0_14', 15: 'i0_15', 17: 'i0_17', 18: 'i0_18', 19: 'i0_19', 20: 'i0_20', 25: 'i0_25', 33: 'i0_33', 94: 'i0_94'}.items()},
        **{f'o16_{k}': v for k, v in {0: 'o52_0', 1: 'o52_1', 69: 'o52_69', 93: 'o52_93', 151: 'o9_151', 152: 'o52_152', 154: 'o9_154', 155: 'o55_155', 156: 'o52_156', 259: 'o9_259'}.items()},
        **{f'{s}_{k}': v for s in ('o16', 'o57', 'o58') for k, v in {21: 'o9_21', 54: 'o53_54', 55: 'o53_55', 258: 'o9_258'}.items()}, 'o58_260': 'o52_260'}
def palm(seed, height, bend):
    """A ringed trunk that leans a little, a crown of hanging fronds in two rounds, coconuts under it."""
    def make(n):
        m = Model(n); r = random.Random(seed); at = lambda t: V((bend*t*t, .04*sin(t*3), height*t)); K = 9
        for i in range(K): a, b = at(i/K), at((i + 1)/K + .02); R = .17 - .075*i/K + (.05 if not i else 0); m.cyl(a, b, R*.88, 'bark__f0dcb4' if i % 2 else 'bark__d2b88e', 8, 0, r2=R, smooth=False)
        top = at(1); bm = bmesh.new(); uv = bm.loops.layers.uv.new('u'); N = {}
        for k, (many, L, rise, drop_) in enumerate(((7, 1.18, .22, .95), (6, .98, .46, .62))):
            for i in range(many):
                a = 2*pi*(i + .5*k)/many + r.uniform(-.16, .16); o = V((cos(a), sin(a), 0)); s = V((-o.y, o.x, 0)); l = L*r.uniform(.9, 1.1); d = drop_*r.uniform(.85, 1.15); rows = []
                for j in range(6):
                    t = j/5; c = top + o*l*t*(1 - .16*t*t) + V((0, 0, rise*sin(pi*min(1, t*1.25))*.8 - d*t**2.3)); w = .30; f = .8 + .3*t; rows.append([bm.verts.new(c + s*q*w - V((0, 0, .11 if q else 0))) for q in (-1, 0, 1)])
                    for q, v in zip((-1, 0, 1), rows[-1]): N[v] = ((o*.35 + s*q*.35 + V((0, 0, .8))).normalized(), (f*(.86 + .14*k), f*(.9 + .1*k), f*.92))
                for j in range(5):
                    for q in (0, 1):
                        g = bm.faces.new((rows[j][q], rows[j][q+1], rows[j+1][q+1], rows[j+1][q]))
                        for c, (x, y) in zip(g.loops, ((q, j), (q + 1, j), (q + 1, j + 1), (q, j + 1))): c[uv].uv = (x/2, y/5)
        base = len(m.bm.verts); L_ = [N[v] for v in bm.verts]; m.add(bm, 'palm_px', uv='keep', sway=lambda p: min(1, max(0, (p - top).length/1.2)))
        for i, v in enumerate(L_): m.bent[base + i] = v
        for i in range(4): a = i*1.7 + seed; m.ball(top + V((.13*cos(a), .13*sin(a), -.10)), .085, 'planks__7a5a34', n=1, smooth=False)
        m.save(floor=0)
    return make
# ---- what the houses share
S_ = soft
def side(k, X0, X1, Y0, Y1): return dict(S=(None, X0, X1, Y0), N=(N, -X1, -X0, -Y1), E=(E, Y0, Y1, -X1), W=(W, -Y1, -Y0, X0))[k]      # a wall's matrix, its ends, where its outside is
def shell(m, X0, X1, Y0, Y1, z0, z1, mat, windows=(), holes=(), win={}, plinth=None, foot=.22):
    """Four walls. windows: (side, place along the wall, foot, width, height); places on E and W run north, as on the plan."""
    for k in 'SNEW':
        M, a, b, y = side(k, X0, X1, Y0, Y1); W_ = [(x if k in 'SE' else -x, z, w, h) for s, x, z, w, h in windows if s == k]; plain(m, lambda: wall(m, a, b, z0, z1, y, mat, [hole(*q) for q in W_] + [h for s, h in holes if s == k], M))
        for q in W_: window(m, *q, y, M=M, **win)
        if plinth:
            for u, v in _gaps(a, b, [h for s, h in holes if s == k and h[1] <= z0 + .01]): m.box((u - .03, y - .035, z0), (v + .03, y + .03, z0 + foot), plinth, .012, M=M)
def _gaps(a, b, H):
    for h in sorted(H): yield a, h[0]; a = h[2]
    yield a, b
def coping(m, X0, X1, Y0, Y1, z, high, rim, down, light, line=None, out=.05):
    """The parapet: a light band with a lit edge that steps out over the wall, flat on top, and its dark inner side down to the roof's floor."""
    R = rect(X0, Y0, X1, Y1); sweep(m, R, [(0, -high), (out, -high + .03), (out, -.03), (out - .03, 0), (-rim + .02, 0), (-rim, -.02), (-rim, -down - .02)], light, z=z, smooth=False)
    if line: sweep(m, R, [(0, -high - .13), (.022, -high - .12), (.022, -high + .01), (0, -high + .01)], line, z=z, smooth=False)
def paved(m, x0, y0, x1, y1, z, mat, size=.45): m.quad([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], mat, [(x/size/2, y/size/2) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])      # slabs of this size, drawn as the town's tiles
def holed(m, outer, inner, z, mat):
    """A floor with an opening."""
    bm = bmesh.new()
    for P in (outer, inner): v = [bm.verts.new((*p, z)) for p in P]; [bm.edges.new((v[i-1], v[i])) for i in range(len(v))]
    bmesh.ops.triangle_fill(bm, use_beauty=True, edges=bm.edges[:]); bm.normal_update(); bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.normal.z < 0]); m.add(bm, mat)
def parasol(m, top, R, cloth, edge, pole, foot, M=None, n=8, high=.36, tip=None):
    """Panels in two tones, each with a hem; foot: where the pole stands."""
    T = join(put(*top), M) if M else put(*top); at = lambda i, r, z: (r*cos(2*pi*(i + .5)/n), r*sin(2*pi*(i + .5)/n), z)
    for i in range(n):
        c = cloth[i % 2]; a, b = at(i, R, -high), at(i + 1, R, -high); p, q = at(i, R*.5, -high*.32), at(i + 1, R*.5, -high*.32); m.quad([p, a, b, q], c, M=T); m.quad([(0, 0, 0), p, q], c, M=T); m.quad([a, at(i, R*1.0, -high - .09), at(i + 1, R*1.0, -high - .09), b], edge, M=T); m.quad([q, b, a, p], cloth[1], M=put(0, 0, -.012) @ T, shade=.45); m.quad([q, p, (0, 0, 0)], cloth[1], M=put(0, 0, -.012) @ T, shade=.45)
    m.cyl(foot, V(top) + V((0, 0, -.02)), .035, pole, 8, .006); m.ball(V(top) + V((0, 0, .03)), .05, tip or pole, n=1)
def lounger(m, M, cloth, frame, L=1.15, w=.5, mattress=None):
    """A deck chair along +y, its head raised at the far end."""
    k = dict(M=M); z = .34; y1 = L*.52; lean = Matrix.Translation((0, y1, z)) @ Matrix.Rotation(radians(42), 4, 'X')
    for s in (-1, 1):
        x = s*w/2; m.box((x - .025, 0, z - .03), (x + .025, y1, z + .03), frame, .008, **k); m.box((x - .025, 0, -.03), (x + .025, L*.54, .03), frame, .008, M=join(M, lean)); m.tube([(x, .06, z), (x*1.05, .0, .02)], .02, frame, 5, **k); m.tube([(x, y1, z), (x*1.05, y1 + .22, .02)], .02, frame, 5, **k)
    if mattress: m.box((-w/2 + .02, .0, z + .01), (w/2 - .02, y1 + .01, z + .11), mattress[0], .025, **k); m.box((-w/2 + .02, .0, .01), (w/2 - .02, L*.54, .11), mattress[1], .025, M=join(M, lean)); return
    n = 6
    for i in range(n): a, b = y1*i/n + .012, y1*(i + 1)/n - .012; m.box((-w/2 + .02, a, z + .005), (w/2 - .02, b, z + .035), cloth, .006, **k); m.box((-w/2 + .02, a*1.03, .005), (w/2 - .02, b*1.03, .035), cloth, .006, M=join(M, lean))
def flat_leaves(m, *a, **k):
    """Leaves without normals of their own: those would round every box of the model (kit.save)."""
    i = len(m.bm.verts); leaves(m, *a, **k)
    for v in range(i, len(m.bm.verts)):
        if v in m.bent: m.bent[v] = (None, m.bent[v][1])
def trough(m, x0, x1, y0, y1, z0, z1, pot, sprouts=2, seed=1):
    """A stone trough with earth and young plants."""
    hull(m, [(x + s*(.03 if z < z1 else 0), y + t*(.03 if z < z1 else 0), z) for x, s in ((x0, 1), (x1, -1)) for y, t in ((y0, 1), (y1, -1)) for z in (z0, z1)], pot, .015); m.box((x0 + .05, y0 + .05, z1 - .02), (x1 - .05, y1 - .05, z1 + .008), 'dirt_path__6a4c40', 0); r = random.Random(seed); X = x1 - x0 > y1 - y0
    for i in range(sprouts):
        t = (i + .5)/sprouts; c = V((x0 + (x1 - x0)*(t if X else .5), y0 + (y1 - y0)*(.5 if X else t), z1)); h = r.uniform(.42, .56); m.tube([c, c + V((.03, 0, h*.6)), c + V((0, .02, h))], .016, 'planks__4c7a38', 5); flat_leaves(m, [(c + V((0, 0, h*q)), (cos(a), sin(a), .45), .35 + .5*q) for q, a in ((.3, .4), (.34, 3.4), (.58, 2.1), (.62, 5.1), (.85, .9), (.88, 3.9), (1, 2.6))], .24, .17, .35, seed + i)
# ---- Lacunosa's and the beach's villas: pale blue walls, dark blue frames
AQUA, AQUA_L, AQUA_D, NAVY_, NAVY_L, PALE = tinted('plaster', '93c0c6'), tinted('plaster', 'b2d8d8'), tinted('plaster', '5c8a94'), metal('1a4f78'), metal('2a74a8'), tinted('villa_tile', 'aac8c8')
BLUEWIN = dict(casing=AQUA_D, sash=NAVY_, bars=(2, 2), edge=.07, thin=.032, frame=.06)
def hood(m, x0, x1, y0, y1, z0, z1, mat=None): m.box((x0, y0, z0), (x1, y1, z1), mat or AQUA_L, .03); m.box((x0 + .03, y0 + .03, z0 - .045), (x1 - .03, y1, z0 + .01), AQUA_D, .01)
def blue_portal(m, x, w, y0, y1, yb, z0, z, zt, post=.25):
    for s in (-1, 1): a = x + s*w/2; m.box((min(a, a + s*post), y0, z0), (max(a, a + s*post), y1, z + .02), NAVY_, .03); m.box((min(a, a + s*post) - .02, y0 - .025, z0), (max(a, a + s*post) + .02, y1, z0 + .2), NAVY_L, .02)
    m.box((x - w/2 - post - .03, y0 - .04, z), (x + w/2 + post + .03, y1, zt), NAVY_, .03); m.box((x - w/2 - post - .05, y0 - .06, zt - .1), (x + w/2 + post + .05, y1, zt + .02), NAVY_L, .025); dark_inside(m, x - w/2, x + w/2, z0 + .03, z, y0 + .05, yb)
def villa_small(m):      # o16_113
    shell(m, -2, 2, -1.88, 2, .31, 3.1, AQUA, [('S', 1, 1.02, .98, 1.2), *((k, y, 1.02, .98, 1.2) for k in 'EW' for y in (-.9, .95))], [('S', (-1.5, .31, -.5, 2.25))], BLUEWIN, AQUA_D); coping(m, -2, 2, -1.88, 2, 3.5, .42, .38, .38, AQUA_L, AQUA_D, 0.03); paved(m, -1.64, -1.52, 1.64, 1.64, 3.12, PALE)
    hood(m, .38, 1.62, -2.12, -1.84, 2.38, 2.62); blue_portal(m, -1, 1, -2.03, -1.85, -.9, .31, 2.25, 2.72); w = wood('9a5e2c'); d = wood('7c4a22')
    m.box((-1.28, -.28, 3.55), (-.72, .28, 3.64), w, .03); [m.cyl((-1 + s*.2, t*.2, 3.56), (-1 + s*.26, t*.26, 3.13), .035, d, 6, 0) for s in (-1, 1) for t in (-1, 1)]
    for a, b, X in (((-.42, .8), (.92, 1.32), 1), ((.96, -.95), (1.48, .36), 0)):
        m.box((*a, 3.5), (*b, 3.64), w, .02); [m.box((x - .05, y - .05, 3.13), (x + .05, y + .05, 3.52), d, .01) for x in (a[0] + .1, b[0] - .1) for y in (a[1] + .1, b[1] - .1)]
    trough(m, -.5, .98, 1.0, 1.5, 3.64, 4.06, stone('b8bcc0'), 2, 3); trough(m, 1.0, 1.52, -.84, .39, 3.64, 4.06, stone('b8bcc0'), 2, 5)
def villa_tiny(m):      # o16_126
    shell(m, -1.5, 1.5, -1.5, 1.5, .25, 2.6, AQUA, [*(('S', x, .8, .74, .96) for x in (-.62, .62)), *((k, y, .8, .74, .96) for k in 'EW' for y in (-.62, .62))], (), BLUEWIN, AQUA_D); coping(m, -1.5, 1.5, -1.5, 1.5, 3, .40, .38, .38, AQUA_L, AQUA_D, .03); paved(m, -1.14, -1.14, 1.14, 1.14, 2.62, PALE, .4)
    for s in (-1, 1): hood(m, s*.62 - .5, s*.62 + .5, -1.75, -1.46, 1.88, 2.12)
    lounger(m, put(-.38, .0, 2.63, Matrix.Rotation(radians(38), 4, 'Z')), stone('d2d4d8'), metal('8a8c94'), 1.15, .46)
def villa_big(m):      # o16_114
    up = [('S', x, 3.62, .92, 1.2) for x in (-1.5, 0, 1.5)] + [(k, y, 3.62, .92, 1.2) for k in 'EW' for y in (-.9, 1.1)] + [('W', y, 1.1, .92, 1.2) for y in (-.9, 1.1)]
    shell(m, -3, 3, -2, 2.25, .25, 5.5, AQUA, up, [('S', (-.62, .25, .62, 2.25))], BLUEWIN, AQUA_D, .26); coping(m, -3, 3, -2, 2.25, 6, .5, .5, .38, AQUA_L, AQUA_D, .03); sweep(m, rect(-3, -2, 3, 2.25), [(0, 2.9), (.035, 2.92), (.035, 3.06), (0, 3.08)], AQUA_D, smooth=False)
    m.box((-2.38, -2.88, 3.05), (2.38, -1.98, 3.3), AQUA_L, .03); m.box((-2.34, -2.84, 2.98), (2.34, -1.98, 3.06), AQUA_D, .01); m.box((-2.28, -2.78, 3.29), (2.28, -2.0, 3.34), AQUA, .01); blue_portal(m, 0, 1.24, -3.02, -1.97, -1.9, .25, 2.25, 2.72, .6)
    # the pool on the roof, the way down, a parasol
    P = S_([(-1.22, 1.06), (-.92, .6), (-.1, .22), (1.14, -.72), (1.55, -.5), (1.66, 1.02), (1.42, 1.26), (-.95, 1.38)], .22, 4, True); g = lambda o: [(.45 + (x - .45)*(1 + o/1.3), .42 + (y - .42)*(1 + o/.95)) for x, y in P]
    holed(m, rect(-2.52, -1.52, 2.52, 1.77), P, 5.62, PALE); sweep(m, P, [(.0, -.37), (.0, .07), (.12, .07), (.13, 0)], stone('d2d6d2'), z=5.62); plate(m, P, 5.26, tinted('villa_tile', '2a74c0')); plate(m, P, 5.47, 'clear__58c8e8', sway=lambda p: .55)
    for a, b in (((-2.0, -1.12), (-.95, -1.0)), ((-2.0, -.36), (-.95, -.24)), ((-2.0, -1.0), (-1.88, -.36)), ((-1.07, -1.0), (-.95, -.36))): m.box((*a, 5.6), (*b, 5.75), AQUA_D, .015)
    m.box((-1.9, -1.02, 5.61), (-1.04, -.34, 5.628), 'flat__1c2830', 0); [m.box((-1.24 - i*.15, -1.0, 5.62), (-1.07 - i*.15, -.36, 5.70 - i*.018), AQUA_L if i < 2 else AQUA_D, .006) for i in range(4)]
    m.box((-1.88, 1.03, 5.62), (-1.5, 1.42, 5.8), stone('c4ccca'), .03); parasol(m, (-2.02, 1.35, 7.3), .68, (stone('bcd2cc'), stone('aac4c0')), AQUA_L, metal('203c8c'), (-1.68, 1.22, 5.78), Matrix.Rotation(radians(-14), 4, 'Y'), tip=NAVY_)
    # balcony
    m.box((2.98, -1.5, 3.06), (3.88, 2.5, 3.32), AQUA_L, .03); m.box((2.98, -1.46, 2.98), (3.84, 2.46, 3.07), AQUA_D, .01); r = metal('2c3468'); pts = [(3.0, -1.25), (3.8, -1.25), (3.8, 2.25), (3.0, 2.25)]
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b); k = max(1, round(L/.7)); m.box((min(a[0], b[0]) - .04, min(a[1], b[1]) - .04, 4.28), (max(a[0], b[0]) + .04, max(a[1], b[1]) + .04, 4.37), r, .015); m.box((min(a[0], b[0]) - .025, min(a[1], b[1]) - .025, 3.5), (max(a[0], b[0]) + .025, max(a[1], b[1]) + .025, 3.56), r, .008)
        for i in range(k + 1): x, y = a[0] + (b[0] - a[0])*i/k, a[1] + (b[1] - a[1])*i/k; m.box((x - .035, y - .035, 3.32), (x + .035, y + .035, 4.3), r, .01)
        for i in range(k*4): t = (i + .5)/(k*4); x, y = a[0] + (b[0] - a[0])*t, a[1] + (b[1] - a[1])*t; m.cyl((x, y, 3.55), (x, y, 4.3), .014, r, 5, 0)
    trough(m, 3.14, 3.58, .78, 1.94, 3.33, 3.72, stone('b8bcc0'), 2, 7)
# ---- the beach's things
CLOTH = (stone('d8d6ce'), stone('c6c6c2'))
def deck_chair(m):      # o16_291
    lounger(m, put(-.27, -.44, .07, Matrix.Rotation(radians(14), 4, 'Z')), stone('d2d4d8'), metal('8a8c94'), 1.2, .5); m.box((.16, .1, .02), (.56, .5, .13), stone('c8c8c4'), .03); parasol(m, (.14, .41, 2.06), .88, CLOTH, metal('b04848'), metal('4a4c54'), (.36, .3, .12), Matrix.Rotation(radians(-9), 4, 'Y'), tip=metal('b82c34'))
def stool(m):      # o16_25
    w, d = wood('b47848'), wood('7c5030')
    for x in (-.21, .21): m.box((x - .03, -.42, .19), (x + .03, -.36, .56), d, .01); m.box((x - .03, .05, .19), (x + .03, .11, 1.0), d, .01)
    m.box((-.25, -.44, .54), (.25, .12, .62), w, .02); m.box((-.24, .05, .70), (.24, .11, .98), w, .015); m.box((-.14, .03, .76), (.14, .06, .92), d, .008)
def hut(m):      # o58_459: left to rot
    log = [wood(c) for c in ('86694a', '785c40', '6a523a', '927656')]; dark = wood('4e3c2c'); red = [metal('9c5228'), metal('8a4622'), metal('a85e30')]; c = -1; z0 = .38
    H = {'S': [hole(-1.95, 1.3, .62, .8), (-1.12, z0, .12, 2.25)], 'E': [hole(1.75, 1.3, .7, .8)], 'W': [hole(-1.75, 1.3, .7, .8)], 'N': []}
    for k in 'SNEW':
        M, a, b, y = side(k, -2.69, .69, .31, 3.0); wall(m, a, b, z0, 2.78, y, dark, H[k], M); boards(m, a, b, z0, 2.78, y, log, H[k], .24, .05, M, seed=ord(k), length=1.3, under=.03)
        for q in H[k]:
            if q[1] > 1: window(m, (q[0] + q[2])/2, q[1], q[2] - q[0], q[3] - q[1], y, dark, dark, 'flat__20242c' if k == 'W' else 'window__8890a8', M, (1, 2), .08, sill=False); m.box((q[0] - .12, y - .11, q[1] + .30), (q[2] + .10, y - .06, q[1] + .46), log[3], .01, M=join(M, put((q[0] + q[2])/2, 0, q[1] + .38, Matrix.Rotation(radians(13), 4, 'Y')), put(-(q[0] + q[2])/2, 0, -q[1] - .38)))
    for x in (-2.72, .72):
        for y in (.30, 3.12): m.box((x - .17, y - .17, z0), (x + .17, y + .17, 2.8), dark, .03, turn=True); [m.box((x - .19, y - .19, z0 + .1 + i*.48), (x + .19, y + .19, z0 + .38 + i*.48), log[i % 3], .03) for i in range(5)]
    dark_inside(m, -1.12, .12, z0 + .01, 2.25, .2, 1.25)
    for x in (-1.14, .14): m.box((x - .11, .1, z0), (x + .11, .36, 2.22), log[0], .025, turn=True)
    hull(m, [(x, y, z) for x in (-1.38, .38) for y, z in ((-.06, 2.2), (-.06, 2.38), (.32, 2.44), (.32, 2.6))], dark, .015); tiles(m, (-1.4, -.09, 2.39), (.4, -.09, 2.39), (.4, .31, 2.6), (-1.4, .31, 2.6), red, (.24, .22), seed=3)
    gable = lambda z: (c - (4.42 - z)*1.17, c + (4.42 - z)*1.17)
    for M, y in ((None, .31), (N, -3.0)): q = c if M is None else -c; m.prism([(q - 1.85, 2.75), (q + 1.85, 2.75), (q, 4.36)], y, y + .06, dark, .01, M=M); boards(m, q - 1.9, q + 1.9, 2.78, 4.3, y, log, (), .22, .045, M, seed=5, length=1.2, shape=lambda z, q=q: (q - (4.36 - z)*1.15, q + (4.36 - z)*1.15))
    # the roof: old boards, a hole in them, and what is left of the red shingles
    r = random.Random(6); eave = lambda s: V((c + s*2.06, 0, 2.84)); ridge = V((c, 0, 4.48)); m.prism([(c - 1.7, 2.80), (c + 1.7, 2.80), (c, 4.2)], .34, 2.96, 'flat__15161a', 0)
    for s in (-1, 1):
        d = ridge - eave(s); n = 9; up = V((-d.z*-s, 0, d.x*-s*-1)).normalized(); up = V((s*d.z, 0, abs(d.x))).normalized(); gone = ((.3, 1.3, 5, 8), ) if s > 0 else ((.5, 1.1, 6, 8),)
        for i in range(n):
            a, b = eave(s) + d*(i/n + .006), eave(s) + d*((i + 1)/n - .006); Y = [0, 3.5]
            for g0, g1, i0, i1 in gone:
                if i0 <= i < i1: Y = [0, g0 + r.uniform(-.14, .14), g1 + r.uniform(-.16, .2), 3.5]
            for y0, y1 in zip(Y[::2], Y[1::2]): t = r.uniform(.045, .06); hull(m, [V((p.x, y, p.z)) + up*q for p in (a, b) for y in (y0, y1) for q in (-.03, t)], r.choice(log), .01)
        patch = lambda y0, y1, u0, u1, k: tiles(m, *[V((p.x, y, p.z)) + up*.06 for p, y in (((eave(s) + d*u0), y0), ((eave(s) + d*u0), y1), ((eave(s) + d*u1), y1), ((eave(s) + d*u1), y0))][::1 if s > 0 else -1] if s > 0 else [V((p.x, y, p.z)) + up*.06 for p, y in (((eave(s) + d*u0), y1), ((eave(s) + d*u0), y0), ((eave(s) + d*u1), y0), ((eave(s) + d*u1), y1))], red, (.28, .25), seed=k)
        patch(1.75, 3.5, 0, .98, 4); patch(1.45, 1.76, .55, .98, 5)
        if s < 0: patch(1.0, 1.76, 0, .6, 6)
        for y in (0, 3.44): q = -.14; hull(m, [V((p.x, y + t, p.z)) + up*w_ for p in (eave(s), ridge) for t in (-.02, .07) for w_ in (q, .07)], dark, .015)
    for i in range(7):
        if i not in (1, 2): m.box((c - .13, i*.5 + .01, 4.47), (c + .13, i*.5 + .49, 4.56), red[i % 3], .03)
# ---- the town's own houses: cream walls, olive shade, one blue band
CREAM, CREAM_L, OLIVE, ROYAL, FLOOR = stone('c8c890'), stone('d4d4a4'), stone('8c8a6a'), metal('2450b0'), tinted('villa_tile', '8aa898')
CREAMWIN = dict(casing=OLIVE, sash=stone('a8a684'), bars=(2, 2), edge=.07, thin=.03, frame=.05); DECK, DECK_D = wood('8a5a38'), wood('5c3a26')
def sunken(m, x0, x1, y0, y1, z, by, mat=FLOOR, size=.5): paved(m, x0 + by, y0 + by, x1 - by, y1 - by, z, mat, size)
def house_step(m):      # o17_119
    shell(m, -2.0, 2.2, -1.72, 2.5, .25, 2.9, CREAM, [('S', -1.28, .94, .7, .8), ('S', 1.18, .94, .7, .8), *(('E', y, .94, .8, .9) for y in (-.6, 1.2)), *(('W', y, .94, .8, .9) for y in (-.6, 1.2))], [('S', (-.56, .25, .56, 2.19))], CREAMWIN, stone('6a5444'), .26); shell(m, .3, 2.25, -1.74, 2.5, 2.85, 3.9, CREAM, [('S', x, 2.88, .36, .36) for x in (.98, 1.66)], (), CREAMWIN)
    dark_inside(m, -.56, .56, .27, 2.19, -1.7, -.8); [m.box((min(x, x + s*.13), -1.8, .25), (max(x, x + s*.13), -1.5, 2.3), OLIVE, .02) for x, s in ((-.56, -1), (.56, 1))]
    m.box((-2.05, -1.94, 2.26), (2.27, -1.7, 2.72), CREAM_L, .03); m.box((-2.02, -1.9, 2.18), (2.24, -1.7, 2.27), OLIVE, .01); m.box((-2.25, -1.9, .25), (-1.9, -1.6, 2.95), CREAM, .03)
    coping(m, -2.05, .24, -1.72, 2.5, 3.22, .42, .38, .25, CREAM_L, OLIVE, .2); sunken(m, -2.05, .24, -1.72, 2.5, 2.975, .35); coping(m, .22, 2.28, -1.8, 2.55, 4.16, .36, .36, .25, CREAM_L, OLIVE, .1); sunken(m, .22, 2.28, -1.8, 2.55, 3.915, .33)
def deep_gate(m):      # o17_335, the way into the Marine Tube
    B, D, L, T = metal('1f54c8'), metal('173a94'), metal('3f7ce0'), metal('1a8cac')
    for s in (-1, 1):
        X = lambda v, s=s: .5 + s*v      # the mirror is at x .5
        hull(m, [(X(v), y, z) for v, y in ((2.25, -.81), (1.06, -1.38), (1.06, .7), (2.25, 3.88)) for z in (.25,)] + [(X(v), y, .66) for v, y in ((2.25, -.72), (1.06, -1.02), (1.06, .7), (2.25, 3.88))], D, .03)
        hull(m, [(X(1.06), -1.12, .6), (X(1.06), -.30, 2.26), (X(1.38), -.30, 2.26), (X(1.85), -1.0, .6), (X(1.06), .5, .6), (X(1.06), .5, 2.26), (X(1.85), .5, .6), (X(1.5), .5, 2.26)], B, .03)
        hull(m, [(X(v), y, z) for v in (1.5, 1.88) for y, z in ((-.45, .6), (.0, 2.26), (.5, 3.35), (1.05, 3.95), (1.7, 3.9), (3.3, 2.1), (3.9, 1.95), (3.9, .6))], T, .05); hull(m, [(X(v), y, z) for v in (1.44, 1.94) for y, z in ((.42, 3.3), (1.02, 4.0), (1.74, 3.95), (1.5, 3.75), (1.06, 3.72), (.62, 3.2))], metal('38b4cc'), .03)
    hull(m, [(x, y, z) for x in (-.9, 1.9) for y, z in ((.02, 2.2), (.52, 2.84), (1.0, 3.1), (1.74, 3.08), (3.3, 1.94), (3.62, 1.9), (3.62, .6), (.9, .6), (.9, 2.2))], B, .03)
    hull(m, [(x, y, z) for x in (-.9, 1.9) for y, z in ((-.42, 2.14), (-.3, 2.3), (.06, 2.3), (.06, 2.14))], L, .025); e = V((0, .5, .58)).normalized(); up = V((0, -e.z, e.y))
    for i in range(3): x = -.38 + i*.88; o = V((x, .02, 2.25)) + up*.02; hull(m, [o + V((dx, 0, 0)) + e*t + up*q for dx, t in ((-.38, .14), (-.28, .06), (.28, .06), (.38, .14), (.38, .58), (.28, .66), (-.28, .66), (-.38, .58)) for q in (-.02, .05)], metal('142c6c'), .01); hull(m, [o + V((dx*.84, 0, 0)) + e*(.36 + (t - .36)*.76) + up*q for dx, t in ((-.38, .14), (-.28, .06), (.28, .06), (.38, .14), (.38, .58), (.28, .66), (-.28, .66), (-.38, .58)) for q in (.03, .07)], pane('1c7c88'), .008)
    dark_inside(m, -.56, 1.56, .37, 2.16, -.9, .75); m.box((-.56, -1.38, .25), (1.56, -.6, .36), D, .02)
    for x in (-3, 4):
        for y in (-.25, 2.75): m.box((x - .24, y - .24, .2), (x + .24, y + .24, .72), B, .04); m.box((x - .19, y - .19, .7), (x + .19, y + .19, 1.06), light('a8dcf0'), .01); hull(m, [(x + a, y + b, 1.05) for a in (-.24, .24) for b in (-.24, .24)] + [(x, y, 1.2)], D, .01)
def rail(m, a, b, z, high, mat, cross=True, step=1.5):
    """Posts, a broad top rail, and crossed slats between."""
    L = math.dist(a, b); n = max(1, round(L/step)); at = lambda t, z_: (a[0] + (b[0] - a[0])*t, a[1] + (b[1] - a[1])*t, z_); w = .075; m.box((min(a[0], b[0]) - w, min(a[1], b[1]) - w, z + high - .1), (max(a[0], b[0]) + w, max(a[1], b[1]) + w, z + high), DECK, .02); m.tube([at(0, z + .12), at(1, z + .12)], .03, mat, 5)
    for i in range(n + 1): x, y, _ = at(i/n, 0); m.box((x - .06, y - .06, z), (x + .06, y + .06, z + high - .05), mat, .012)
    for i in range(n*(3 if cross else 5)):
        k = n*(3 if cross else 5); t, u = i/k, (i + 1)/k
        if cross: m.tube([at(t, z + .14), at(u, z + high - .1)], .02, mat, 4); m.tube([at(u, z + .14), at(t, z + high - .1)], .02, mat, 4)
        else: m.cyl(at((t + u)/2, z), at((t + u)/2, z + high - .08), .04, mat, 6, 0)
def planked(m, x0, x1, y0, y1, z, step=.3):
    r = random.Random(4); y = y0
    while y < y1 - .02: b = min(y1, y + step); c = x0 + (x1 - x0)*r.uniform(.3, .7); m.box((x0, y, z - .1), (c - .005, b - .012, z), r.choice((DECK, wood('7e5234'))), .006); m.box((c + .005, y, z - .1), (x1, b - .012, z), r.choice((DECK, wood('94643e'))), .006); y = b
def house_deck(m):      # o17_456
    tall = lambda x0, w, z, h: ('S', x0, z, w, h); G = dict(CREAMWIN, casing=CREAM_L, bars=(1, 1), glass='window__a8d0dc')
    shell(m, -1.7, 2.7, .7, 5.1, .31, 2.5, CREAM, [tall(-1.08, .46, .8, 1.15), tall(2.08, .46, .8, 1.15), *(('E', y, .8, 1.1, 1.2) for y in (1.8, 3.9)), ('W', 2.2, .9, 1.4, 1.2)], [('S', (-.06, .31, 1.06, 2.0))], G, ROYAL, .3)
    for x, s in ((-.06, -1), (1.06, 1)): m.box((min(x, x + s*.42), .58, .31), (max(x, x + s*.42), .9, 2.1), OLIVE, .03)
    m.box((-.5, .56, 2.0), (1.5, .9, 2.14), OLIVE, .03); dark_inside(m, -.06, 1.06, .33, 2.0, .72, 1.8)
    m.box((-1.88, .5, 2.46), (2.88, 5.25, 3.06), CREAM_L, .04); m.box((-1.84, .54, 2.38), (2.84, 5.2, 2.47), OLIVE, .01)
    shell(m, -1.4, 2.4, 1.05, 4.7, 3.06, 4.5, CREAM, [('S', .5, 3.34, 2.6, .98), ('E', 2.9, 3.34, 2.6, .98), ('W', 2.9, 3.34, 2.6, .98)], (), dict(G, bars=(4, 1)), ROYAL, .12)
    for x in (-1.3, 2.3): m.box((x - .2, .9, 3.06), (x + .2, 1.25, 4.5), OLIVE, .03); m.box((x - .22, .88, 3.06), (x + .22, 1.27, 3.2), ROYAL, .015)
    m.box((-1.7, .68, 4.38), (2.7, 5.06, 4.52), ROYAL, .015); coping(m, -1.72, 2.72, .66, 5.08, 5.19, .68, .36, .25, CREAM_L, None, .03); paved(m, -1.4, .98, 2.4, 4.76, 4.945, FLOOR, .5)
    m.box((-2.88, 3.75, .56), (-1.72, 4.75, 1.9), CREAM, .03); m.box((-3.0, 3.62, 1.9), (-1.72, 4.88, 2.38), CREAM_L, .04)
    planked(m, -6.75, -1.75, .62, 5.12, .56); m.box((-6.72, .65, .19), (-1.75, 5.09, .46), DECK_D, .01); [m.box((-6, .36 + i*.13, .19), (-5, .66, .31 + i*.12), DECK, .012) for i in range(2)]
    rail(m, (-4.82, .88), (-1.94, .88), .56, .94, DECK_D); rail(m, (-6.5, .88), (-6.1, .88), .56, .94, DECK_D); rail(m, (-6.5, .88), (-6.5, 4.88), .56, .94, DECK_D); rail(m, (-6.5, 4.88), (-1.94, 4.88), .56, .94, DECK_D)
    for x, a in ((-3.5, 15), (-2.5, 30)): lounger(m, put(x, 1.05, .57, Matrix.Rotation(radians(a), 4, 'Z')), stone('ccc8bc'), metal('8c8a88'), 1.1, .5)
    m.cyl((-5.75, 4.12, .56), (-5.75, 4.12, 1.14), .33, DECK, 10, .01, r2=.43); m.cyl((-5.75, 4.12, .98), (-5.75, 4.12, 1.08), .435, metal('50483c'), 10, 0); r = random.Random(2)
    flat_leaves(m, [(V((-5.75, 4.12, 1.18)) + .16*V((cos(a)*cos(e), sin(a)*cos(e), sin(e))), (cos(a)*cos(e), sin(a)*cos(e), .25 + sin(e)), r.uniform(.6, 1)) for a, e in ((r.uniform(0, 6.28), r.uniform(0, 1.5)) for _ in range(90))], .5, .24, .3, 2)
def house_pool(m):      # o17_457
    G = dict(CREAMWIN, casing=OLIVE, sash=stone('a8b89c'), glass='window__a8d0dc', edge=.05, sill=False)
    shell(m, -4.5, -.5, .5, 5, .12, 2.9, CREAM, [('S', -2.3, .52, 3.2, 1.96), ('E', 2.75, .52, 3.9, 1.96), ('W', 2.75, .9, 2.6, 1.1)], (), dict(G, bars=(3, 1)), ROYAL, .22); coping(m, -4.5, -.5, .5, 5, 3.25, .55, .38, .25, CREAM_L, OLIVE, .02); paved(m, -4.16, .84, -.84, 4.66, 3.005, FLOOR, .5); m.box((-4.6, .5, 2.02), (-4.45, 5, 2.14), OLIVE, .01)
    for k, (a, b, hi, mat) in enumerate(((3.0, 3.3, 0, CREAM), (3.3, 3.45, .03, ROYAL), (3.45, 3.72, 0, CREAM), (3.72, 3.95, -.1, 'flat__2c3830'))): m.box((-3.5 - hi, 2.25 - hi, a), (-1.5 + hi, 4.25 + hi, b), mat, .01)
    for x in (-3.4, -1.6):
        for y in (2.35, 4.15): m.box((x - .1, y - .1, 3.7), (x + .1, y + .1, 3.97), OLIVE, .01)
    coping(m, -3.6, -1.4, 2.14, 4.36, 4.31, .36, .3, .25, CREAM_L, None, .02); paved(m, -3.32, 2.42, -1.68, 4.08, 4.065, 'window__a8d0dc')
    # the pool: a rim of stones, blue tiles below the water
    I = [(-8.25, 1.0), (-6.75, 1.0), (-6.25, 1.5), (-6.25, 3.5), (-6.77, 3.5), (-7.25, 4.0), (-7.25, 4.5), (-8.75, 4.5), (-9.25, 4.0), (-9.25, 2.0), (-8.73, 2.0), (-8.25, 1.5)]; O = [(-8.75, .5), (-6.38, .5), (-5.75, 1.12), (-5.75, 4.0), (-6.76, 4.0), (-6.76, 5.0), (-9.12, 5.0), (-9.75, 4.38), (-9.75, 1.5), (-8.75, 1.5)]
    holed(m, O, I, .25, tinted('villa_tile', 'd0ccae')); sweep(m, O, [(0, -.25), (0, 0)], OLIVE, z=.25, smooth=False); sweep(m, I, [(0, 0), (0, .75)], tinted('villa_tile', '7cb0b4'), z=-.5, smooth=False); sweep(m, I, [(.15, 0), (.14, .05), (.02, .05), (0, 0)], CREAM_L, z=.25, smooth=False); plate(m, I, -.5, tinted('villa_tile', '5c9cac')); plate(m, I, -.1, 'clear__6cc8d8', sway=lambda p: .55)
    for x, y in ((-6.3, 4.5), (-9.3, 1.0)):
        m.box((x - .42, y - .42, .05), (x + .42, y + .42, .5), CREAM_L, .04); m.box((x - .34, y - .34, .49), (x + .34, y + .34, .515), 'dirt_path__6a4c40', 0); m.cyl((x, y, .5), (x, y, 1.08), .13, 'bark__d2b88e', 8, 0, r2=.09, smooth=False)
        flat_leaves(m, [(V((x, y, 1.06)), (cos(a), sin(a), .75 if i % 2 else .3), 1) for i, a in enumerate(2*pi*k/12 for k in range(12))], .72, .2, .8, 3)
    m.box((-5.72, .5, .12), (-4.5, 5, .24), DECK_D, .01); planked(m, -5.72, -4.5, .5, 5, .32)
    m.box((-.5, .5, -.2), (1.75, 5, .42), CREAM, .03); m.box((1.0, .5, -1), (1.75, 4.25, .3), CREAM, .03); paved(m, -.5, .54, 1.71, 4.96, .425, tinted('villa_tile', 'b0aa8c'), .5)
    for a, b in (((-.45, .75), (1.47, .75)), ((1.47, .75), (1.47, 4.75)), ((-.45, 4.75), (1.47, 4.75))): rail(m, a, b, .42, .77, DECK_D, False, 2)
    m.box((.8, 3.7, .42), (1.16, 4.06, .56), ROYAL, .02); parasol(m, (1.05, 3.9, 2.56), .95, (stone('ccc8b0'), stone('bcb8a0')), OLIVE, DECK_D, (.98, 3.88, .5))
def sun_beds(m):      # o17_458
    m.box((-1.75, -.75, .02), (1.75, 2, .1), stone('a89c70'), .02); paved(m, -1.6, -.6, 1.6, 1.85, .105, tinted('villa_tile', 'bcb894'), .25)
    for x in (-.875, .875):
        T = put(x, -.36, .13); m.box((x - .35, -.38, .42), (x + .35, 1.0, .56), DECK_D, .02); [m.box((x + s*.3 - .05, y - .05, .1), (x + s*.3 + .05, y + .05, .45), DECK_D, .01) for s in (-1, 1) for y in (-.28, .9)]; c, d = stone('b8a460'), stone('ccc0a0')
        m.box((x - .3, -.28, .56), (x + .3, .36, .72), c, .04); hull(m, [(x + s*.3, y, z) for s in (-1, 1) for y, z in ((.34, .56), (.34, .74), (.78, 1.0), (.9, .86), (.72, .56))], d, .04); m.box((x - .22, .5, .9), (x + .22, .72, 1.02), stone('d4d0c0'), .03, M=join(put(x, .6, .93), Matrix.Rotation(radians(30), 4, 'X'), put(-x, -.6, -.96)))
    m.box((-.25, .62, .1), (.25, 1.38, .52), DECK_D, .02); m.box((-.28, .6, .5), (.28, 1.4, .57), DECK, .02); parasol(m, (0, 1, 2.2), 1.06, (stone('ccc8b0'), stone('bcb8a0')), stone('a89c70'), DECK_D, (0, 1, .55), high=.5)
def loader(m):      # o17_68
    Y, D, K, G = metal('d49a20'), metal('a87414'), metal('383a40'), pane('5c7488')
    hull(m, [(x, y, z) for y in (-.93, .93) for x, z in ((-2.0, .7), (-2.3, 1.1), (-2.1, 1.7), (.3, 1.7), (1.3, 1.45), (1.4, .8))], K, .03); m.box((-1.5, -1, 1.1), (.25, 1, 2.0), Y, .04); m.prism([(.2, 1.1), (1.38, 1.0), (1.28, 1.52), (.2, 2.0)], -1, 1, Y, .04)
    m.prism([(-2.5, .9), (-1.45, .9), (-1.45, 2.0), (-2.04, 2.0)], -.95, .95, D, .03)
    for s in (-1, 1): m.prism([(-2.5, 1.55), (-1.45, 1.66), (-1.45, 2.02), (-2.06, 2.02)], min(s*.95, s*1.5), max(s*.95, s*1.5), Y, .04)
    # cab
    m.prism([(-1.42, 1.98), (.18, 1.98), (-.28, 3.05), (-1.42, 3.05)], -.88, .88, G, .01); m.prism([(-1.56, 3.0), (-.2, 3.0), (-.3, 3.16), (-1.52, 3.16)], -1.0, 1.0, Y, .04)
    for y in (-.94, .94):
        for a, b in (((-1.44, 1.95), (-1.44, 3.05)), ((.2, 1.95), (-.27, 3.05)), ((-.62, 1.95), (-.62, 3.05))): m.tube([(a[0], y, a[1]), (b[0], y, b[1])], .06, Y if a[0] != -.62 else D, 4)
        m.box((-1.3, y - .07, 1.25), (-.55, y + .07, 1.85), D, .015); m.box((-.45, y - .07, 1.25), (.12, y + .07, 1.85), D, .015)
    for i in range(5): q = .36 + i*.19; z = 2.0 - (q - .2)*.445; m.box((q, -.62, z - .03), (q + .1, .62, z + .035), K, .008)
    m.cyl((.62, .74, 1.7), (.62, .74, 2.35), .05, K, 8, .008)
    for s in (-1, 1):
        for x in (-1.5, .44):
            for a, b, R, mat in ((1.06, 1.76, .78, K), (1.02, 1.8, .66, K), (1.70, 1.815, .42, metal('8c9098')), (1.74, 1.84, .18, metal('5c6068'))): m.cyl((x, s*a, .84), (x, s*b, .84), R, mat, 14, .03)
            for i in range(14): a = 2*pi*i/14; m.box((-.07, -.34, .74), (.07, .34, .82), metal('2c2e34'), .012, M=join(put(x, s*1.41, .84), Matrix.Rotation(a, 4, 'Y')))
        m.tube([(.3, s*.8, 1.9), (1.0, s*.8, 1.75), (1.5, s*.8, 1.05)], .1, Y, 6)
    m.tube([(.6, 0, 1.72), (1.1, 0, 2.05), (1.42, 0, 1.8)], .12, Y, 6)
    # bucket, open to the east
    m.prism([(1.31, 1.7), (1.75, 2.25), (1.84, 2.2), (1.52, 1.62), (1.72, .74), (2.48, .44), (2.5, .3), (1.62, .56)], -1.7, 1.7, Y, .02)
    for y in (-1.72, 1.72): m.prism([(1.31, 1.7), (1.75, 2.25), (2.5, .32), (1.62, .56)], y - .04, y + .04, D, .01)
    for i in range(7): y = -1.5 + i*.5; m.box((2.4, y - .09, .28), (2.62, y + .09, .38), metal('8c9098'), .015)
def one(f):
    def make(n): m = Model(n); f(m); m.save(floor=0)
    return make
MAKERS = dict(hd_palm_a=palm(1, 2.25, .22), hd_palm_b=palm(4, 2.45, -.16), hd_palm_c=palm(8, 2.1, .10))
MAKERS |= {n: one(f) for n, f in dict(o16_113=villa_small, o16_114=villa_big, o16_126=villa_tiny, o16_291=deck_chair, o16_25=stool, o58_459=hut, o17_119=house_step, o17_335=deep_gate, o17_456=house_deck, o17_457=house_pool, o17_458=sun_beds, o17_68=loader).items()}
def same():
    for new, old in SAME.items():      # the finished file under the other set's name; its name also stands in the file's first part
        d = open(f'{OUT}/{old}.glb', 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20+n])
        for e in j['nodes'] + j['meshes']: e['name'] = e['name'].replace(old, new)
        t = json.dumps(j, separators=(',', ':')).encode(); t += b' '*(-len(t) % 4); rest = d[20+n:]; open(f'{OUT}/{new}.glb', 'wb').write(struct.pack('<4sII', b'glTF', 2, 20 + len(t) + len(rest)) + struct.pack('<I4s', len(t), b'JSON') + t + rest)
if __name__ == '__main__':
    if '--' not in sys.argv or not sys.argv[sys.argv.index('--') + 1:]: same(); print(len(SAME), 'copies')
    main(MAKERS)
