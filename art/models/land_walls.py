"""Which walls of the cities are made how (the tools: land_build.py, Castelia: land_c3.py). Numbers are pixels of the old picture, y from above."""
from terrain import *
from land_relief import *
from land_build import *
from land_c3 import *
def pipes(land, slot, F):
    """Virbank's pipes: round, with flanges, and a square plate where they go into a wall."""
    m = land.m; c, d = 'metal_painted__a8ae8c', 'metal_painted__7c8064'; body = []
    for f in F:
        t, x, y = texel(slot, f)
        if y < 16 and x < 16:
            for r in rects([f])[0]:
                s0, z0, s1, z1 = r.r; H = heap(land)
                if min(s1 - s0, z1 - z0) < .2: continue
                pad(H, r.pl, r.r, .07, tinted('plaster', 'a8a8b4'))
                for a, b in ((.1, .1), (.9, .1), (.9, .9), (.1, .9)): m.ball(r.pl(s0 + (s1 - s0)*a, z0 + (z1 - z0)*b, .07), .045, d, n=2)
        elif y >= 16: body.append(f)
    S = {}
    for f in body:      # the sides of one straight run
        e = max(((q - p) for p, q in zip(f.p, f.p[1:] + f.p[:1])), key=lambda v: v.length).normalized(); e = -e if (e.x, e.y, e.z) < (0, 0, 0) and max(map(abs, e)) == abs(min(e, key=lambda v: v)) else e
        for k in S:
            if abs(k[0].dot(e)) > .995 and any((p - q).length < 1.2 for g in S[k] for p in g.p for q in f.p) and any((p - q).length < .02 for g in S[k] for p in g.p for q in f.p): S[k].append(f); break
        else: S[(e.freeze(), len(S))] = [f]
    ends = []
    for (e, _), G in S.items():
        if len(G) < 2: continue
        A = np.array([(*f.n, -1) for f in G]); A[:, 3] = 1; b = np.array([f.p[0].dot(f.n) for f in G]); A = np.vstack([A, [*e, 0]]); b = np.append(b, 0); q = np.linalg.lstsq(A, b, rcond=None)[0]; c0, R = V(q[:3]), float(q[3])      # the axis: from every side equally far
        if not .1 < R < 2: P = [p for f in G for p in f.p]; c0 = sum(P, V((0, 0, 0)))/len(P); c0 -= e*c0.dot(e); R = .7
        T = [p.dot(e) for f in G for p in f.p]; a, z = c0 + e*min(T), c0 + e*max(T); R *= 1.04; L = (z - a).length; k = max(2, round(L/.3)); m.tube([a.lerp(z, i/k) for i in range(k + 1)], R, c, 24);      # many rings: the shade at a flange would run along the whole pipe
        n = max(1, round(L/2.4)); ends += [(a, R), (z, R)]
        for i in range(n + 1):
            o = min(max(L*i/n, .12), L - .12); m.cyl(a + e*(o - .09), a + e*(o + .09), R*1.14, d, 24, .025)
            if L > 1:
                s = e.orthogonal().normalized(); w = e.cross(s)
                for k in range(8): m.ball(a + e*(o + .09) + (s*math.cos(k*.785) + w*math.sin(k*.785))*R*1.07, .028, c, n=1)
    for i, (p, r) in enumerate(ends):
        if any((p - q).length < r*1.5 for j, (q, _) in enumerate(ends) if j != i): m.ball(p, r, c, n=3)
def vans(land, slot, F):
    for g, lo, hi in groups(F, .05):
        W = {}
        for f in g:
            if abs(f.n.z) < .3: k = round(math.degrees(math.atan2(f.n.y, f.n.x)) % 90/3); W[k] = W.get(k, 0) + f.area
        a = math.radians(max(W, key=W.get)*3); X, Y = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0)); P = [p for f in g for p in f.p]; ex = [(min(p.dot(k) for p in P), max(p.dot(k) for p in P)) for k in (X, Y)]
        if ex[0][1] - ex[0][0] > ex[1][1] - ex[1][0]: X, Y, ex = Y, -X, [ex[1], (-ex[0][1], -ex[0][0])]      # Y: along the van
        c = X*sum(ex[0])/2 + Y*sum(ex[1])/2; lamps_ = [f for f in g if abs(f.n.dot(Y)) > .6 and 4 < texel(slot, f)[1] < 12 and 20 < texel(slot, f)[2] < 27]; front = sum((f.n.dot(Y)*f.area for f in lamps_), 0); D = Y if front > 0 else -Y      # the lamps are in front
        land.put('hd_van', (c.x, c.y, lo.z), -math.degrees(math.atan2(D.y, D.x)) - 90, (ex[1][1] - ex[1][0])/3.55)
def glass_roof(land, slot, F):
    H = heap(land)
    for r in rects(F)[0]:
        k = .07; pl, q = r.pl, r.r; ring(H, pl, q, [(0, -.03), (0, .03), (k, .03), (k, 0)], 'metal_painted__e4ecf4', 'window__cfe4f4'); n = max(1, round((q[2] - q[0])/.8))
        for i in range(1, n): x = q[0] + (q[2] - q[0])*i/n; pad(H, pl, (x - .025, q[1], x + .025, q[3]), .03, 'metal_painted__e4ecf4', .008)
def lit(land, slot, F):
    """Small lamps let into the quay's slope."""
    H = heap(land)
    for r in rects(F)[0]:
        if not r.su or not r.sv: continue
        for i in range(math.floor(r.u[0] + .01), math.ceil(r.u[1] - .01)):
            x0, x1 = sorted((r.su*(i + .27) + r.s_, r.su*(i + .73) + r.s_)); v = math.floor(r.v[0] + .01); y0, y1 = sorted((r.sv*(v + .40) + r.z_, r.sv*(v + .82) + r.z_)); w = (x1 - x0)*.22
            if x0 < r.r[0] - .05 or x1 > r.r[2] + .05: continue
            ring(H, r.pl, (x0, y0, x1, y1), [(0, 0), (.01, .07), (w, .07), (w, .02)], 'metal_painted__5c6c9c', 'window__ffe8b0')
BRICKS = lambda y, k: [(2, y, 14, y + 5, .03, k), (0, y + 9, 6, y + 14, .03, k), (9, y + 9, 22, y + 14, .03, k), (25, y + 9, 32, y + 14, .03, k), (2, y + 17, 14, y + 22, .03, k), (18, y + 17, 30, y + 22, .03, k)]
METAL = dict(tex='metal_painted', crown=False)
AWNING = [q for i in range(4) for x, k in ((8*i, 'f0f0f4'), (8*i + 4, '2c64c0')) for q in (('rect', x, 0, x + 4, 4.6, .03, k), ('poly', arc(x + 2, 4.6, 2, 0, 180, 8), .03, k))]
COUNTER = AWNING + [('rect', 0, 8, 32, 12, .02, '103c98'), ('rect', 2, 9, 30, 11, .035, '2458c4'), ('rect', 1, 13, 6, 18, .035, 'dcdcdc'), ('rect', 8, 13.5, 32, 18, .035, '7c9c28'), ('rect', 0, 19, 32, 22.5, .05, 'e0e0e0')] + [('rect', 4*i + .4, 23.8, 4*i + 3, 27.6, .04, 'f0f0f0') for i in range(8)] + [('rect', 0, 28.6, 32, 32, .045, 'd0d0d0')]
SHELF = [('rect', 0, 0, 32, 3, .05, 'ececec'), ('rect', 0, 10, 32, 12.6, .04, 'd8a860')] + [('rect', 4*i + 1, 5, 4*i + 3.4, 9, .04, 'e4b870') for i in range(8)] + [('rect', 1, 14, 22, 21, .04, 'e85038'), ('rect', 24.4, 13.6, 31, 21, .04, 'f8f8f8'), ('rect', 1, 23, 4, 30, .04, 'f0f0f0'), ('rect', 6, 22.4, 19, 24, .04, 'e8e8e8'), ('rect', 6, 25.6, 19, 30, .04, 'e4e4e4')]
STONE = [(0, 0, 15, 6, .05, '8a8662'), (17, 0, 32, 6, .05, '8a8662'), (10, 9, 23, 26, .05, '7e7a5c'), (0, 9, 6, 26, .06, '8c8860'), (26, 9, 32, 26, .06, '8c8860'), (0, 28, 32, 32, .08, '78745a')]
RULES = [
    (r'h_mado|c3_window', glazing),
    # Virbank
    (r'c13_kabe01', walls(plain=True, crown=False, wall=tinted('plaster', '9a9aa4'), roof=tinted('plaster', 'cacadc'), pads=[(0, 0, 64, 10, .12, 'cacadc'), (0, 10, 9, 64, .10, 'a8a8b8'), (9, 11, 64, 19, .03, '8a8a96'), (9, 49, 64, 64, .07, 'aaaabc')])),
    (r'c13_kabe02', walls(plain=True, crown=False, wall=tinted('plaster', '9898a0'), pads=[(0, 0, 32, 3, .10, 'b4b4c4'), (0, 15, 32, 19, .05, '7c7c84'), (0, 53, 32, 60, .06, '9090a0'), (0, 64, 32, 67, .10, 'b8b8c8'), (0, 80, 32, 84, .05, '8c8c96'), (0, 118, 32, 128, .06, 'aaaaba')] + BRICKS(29, '6e6670') + BRICKS(94, '908684'))),
    (r'c13_dodai01', walls(crown=False, pads=[(3, 4, 29, 6.4, .012, '5c5c68'), (15, 28, 17, 64, .05, '5c5c68')])),
    (r'c13_kawa02', walls(crown=False, pads=[(1, 7, 7, 18, .04, '34706c'), (9, 7, 15, 18, .04, '34706c')])),
    (r'c13_suimon01', walls(plain=True, wall='metal_painted__a85c28', pads=[(0, 0, 32, 9, .12, 'metal_painted__d07c38'), (0, 9, 8, 64, .10, 'metal_painted__c8743a'), (18, 11, 21, 64, .07, 'metal_painted__c8743a'), (8, 31, 32, 35, .08, 'metal_painted__d88844')], **METAL)),
    (r'c13_suimon02', walls(crown=False)), (r'c13_paipu01', pipes), (r'c13_saku02', solids(bevel=.015)), (r'c13_shita01', ground(tinted('town_paving', '929189'))), (r'c13michi2a', kerb('michi02b__a0a0a0')),
    # Nimbasa
    (r'out(07|36)_gake02', walls(crown=False, pads=[(6, 3, 10, 9, .05, '8cb0ec')])), (r'out(07|36)_gake0[13]', walls(crown=False)), (r'out(7|36)gak0?2_2', lit), (r'c\d+_foun_04', solids(bevel=.02)),
    # Driftveil and the PWT
    (r'out56_gake01', walls(plain=True, crown=False, wall=tinted('plaster', '84829a'), pads=[(0, 0, 16, 5, .10, '6c9cb0'), (.5, 6, 15.5, 12.4, .05, 'a8a6ba'), (.5, 13, 15.5, 27, .06, '9c9ab0')])),
    (r'out56_tent01', glass_roof), (r'out56_tent02', sheets(COUNTER)), (r'out56_tent03', sheets(SHELF)),
    # the frigate
    (r'out70_kabe03', walls(plain=True, wall='metal_painted__d8b45c', frame='metal_painted__c8c8cc', pads=[(0, 0, 16, 5, .06, 'b8b8bc'), (0, 5, 16, 6.2, .03, '9c7830'), (1.5, 7, 3, 19, .03, 'b08c40'), (13, 7, 14.5, 19, .03, 'b08c40'), (0, 20, 16, 23, .10, 'dcdce0')] + [(4*i + .5, 23, 4*i + 3, 32, .03, '6c6c70') for i in range(4)], **METAL)),
    (r'out70_(kabe0[268]|mast0[16]|yuka04|yuka11)', walls(roof=reliefs(mat='metal_painted__ffffff', depth=.05), **METAL)),
    (r'out70_(kabe0[457]|mast0[2-578]|obj0[134])', reliefs(mat='metal_painted__ffffff', depth=.09, solid=0, merge=5)),
    # the alley
    (r'out69_b01a', walls(panes=[(9, 5, 23, 26)], plain=True, wall='brick__b05434', bars=(1, 2), glass='window__a89878', frame='metal_painted__8c4c34')),
    (r'out69_b01b', walls(panes=[(9, 5, 23, 26)], plain=True, crown=False, wall=tinted('plaster', '9c8c70'), bars=(1, 2), glass='window__a89878', frame='plaster__847464', pads=[(0, 0, 32, 3, .06, 'aa9a7c')])),
    (r'out69_b02a', walls(plain=True, wall='brick__8c4a28', frame='plaster__7e7a5c', glass='window__b8c4cc', pads=[(8, 24, 24, 27, .10, '8a8662'), (9, 5, 23, 8, .09, '8a8662'), (13.5, 4, 18.5, 9, .13, '9a9670')])),
    (r'out69_b02b', walls(plain=True, wall='brick__7c4426', frame='plaster__6c6a50', glass='window__b8c4cc', pads=[(2, 27, 32, 32, .06, '40526c')])),
    (r'out69_b02c', walls(plain=True, crown=False, wall=tinted('plaster', '6a664e'), pads=STONE)),
    (r'out69_b03a', walls(plain=True, wall='brick__7a4020', frame='brick__5c3018', glass='window__b8c4cc', pads=[(0, 0, 6, 10, .10, '8a8662'), (0, 12, 6, 20, .13, '8a8662'), (0, 22, 6, 32, .10, '8a8662'), (26, 0, 32, 10, .10, '8a8662'), (26, 12, 32, 20, .13, '8a8662'), (26, 22, 32, 32, .10, '8a8662')])),
    (r'out69_car1', vans), (r'out69_shita1', ground(tinted('town_paving', 'c4c4c4'))),
    (r'kanbanlogo', sheets(LOGO, base='bca4cc')),
    (r'sign02a', sheets([('rect', 5, 5, 27, 19, .02, 'c4c4c4')] + TEXT)),
    (r'sign03a', sheets([('rect', 1, 3, 31, 20, .015, 'b8b8b8'), ('rect', 3, 5, 29, 18, .022, 'd8d8d8')] + TEXT)),
    (r'sign02b', solids(bevel=.03)),
    (r'm_whouse01_01', ground(tinted('brick', '9b5a3f'))),
    (r'm_whouse01_10', ground(tinted('brick', '606058'))),
    (r'pc_kabe0[12]', solids(bevel=.04)),
    (r'buill02_005', flat_roof(tinted('plaster', 'c6c6c6'))),
    (r'buill02_002', walls(panes=[(1, 26, 7, 30)], sill=False)),
    (r'buill2_004', walls(panes=[(11, 12, 21, 22)])),
    (r'building1', walls()),
    (r'building2', walls(sheets=(0, 64, 192, 318, 446, 512))),
    (r'building3', walls(sheets=(0, 64, 128, 190, 224, 320, 384, 512))),
    (r'building4', walls(sheets=(0, 64, 128, 192, 224, 256)))]
