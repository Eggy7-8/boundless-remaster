"""Which walls of the cities are made how (the tools: land_build.py). Numbers are pixels of the old picture, y from above."""
from terrain import *
from land_relief import *
from land_build import *
def paved(land, slot, F):
    """Kerbs and paving: the redrawn texture, on bodies with rounded edges where they stand up."""
    t = painted(slot)
    if not t: return anything(land, slot, F)
    land.faces(F, t, True)
def atlas(land, slot, F):
    """c3_test: a sheet of plain colours. Boards are planters round the hedges, black is their earth, the rest small built things; tall faces are bare walls."""
    big = [f for f in F if f.area > 12 and abs(f.n.z) < .3]; H = heap(land)
    for f in big:
        c = texel(slot, f)[0]; c = beside(land, slot, f) if not c or magenta(c) else c; H.put(tinted('plaster', c), f.p, [range(len(f.p))], True); land.wall.append(f.p); z = max(p.z for p in f.p); T = sorted((p for p in f.p if p.z > z - .05), key=lambda p: p.dot(Plane(f.n, 0).t))
        if len(T) > 1: land.tops.append((T[0], T[-1], f.n, tinted('plaster', c), tinted('plaster', c), z - min(p.z for p in f.p)))
    def pick(c, x, y, f):
        if y >= 27.5: return 'planks__a87848'
        if y < 3 and x < 4 and f.n.z > .75: return 'flat__4a3a2e'
        return tinted('metal_painted', c)
    solid(land, slot, [f for f in F if f not in big], .025, pick)
TEXT = [('rect', 7, 7, 9, 9, .028, '8a8a8c'), ('rect', 11, 7, 18, 9, .028, '8a8a8c'), ('rect', 7, 11, 13, 13, .028, '8a8a8c'), ('rect', 14, 11, 18, 13, .028, '8a8a8c'), ('rect', 19, 11, 23, 13, .028, '8a8a8c'), ('rect', 7, 15, 10, 17, .028, '8a8a8c'), ('rect', 11, 15, 13, 17, .028, '8a8a8c'), ('rect', 14, 15, 25, 17, .028, '8a8a8c')]
BALL = lambda x, y, r: [('disc', x, y, r + 1.6, .02, '86708e'), ('poly', arc(x, y, r, 180, 360), .035, 'fc5a40'), ('poly', arc(x, y, r, 0, 180), .035, 'fffcd8'), ('rect', x - r, y - .9, x + r, y + .9, .042, '86708e'), ('disc', x, y, 3, .046, '86708e'), ('disc', x, y, 1.7, .056, 'fffcd8')]
LOGO = BALL(16, 51, 10.4) + [('disc', 13, 14, 11.6, .02, '86708e'), ('poly', arc(13, 14, 10, 160, 330), .035, 'fc5a40'), ('poly', [(28, 3), (18, 32), (16, 24), (7, 21), (15, 15)], .045, 'fffcd8'), ('disc', 13, 14, 2.4, .055, 'f4c0b8')]
COIN = [('rect', 1, 5, 31, 28, .02, '78c4e0'), ('disc', 14, 16, 10.6, .035, 'd89a30'), ('disc', 14, 16, 8.8, .055, 'fcc048'), ('poly', [(6.4, 18), (16, 8.6), (18.6, 9.4), (7.6, 20.4)], .062, 'fce4a0'), ('poly', [(10, 22.6), (21, 11.6), (22, 14), (12.6, 23.6)], .062, 'fce4a0'), ('poly', star(25, 9, 5), .05, 'ffffff'), ('poly', star(3.6, 24.4, 3.2), .05, 'ffffff'), ('poly', star(26.6, 22.6, 2.6), .05, 'ffffff')] + [('rect', 1, y, 31, y + 7, .03, a) for y, a in ((34, 'b0b0b0'), (44, 'f8c0d8'), (54, 'b0b0b0'))] + [('rect', 2.2, y + 1.2, 29.8, y + 5.8, .045, a) for y, a in ((34, 'd8d8d8'), (44, 'f8d8ea'), (54, 'd8d8d8'))]
def lantern(c, d): return [('rect', 1, 1, 5, 3, .03, d), ('rect', 11, 1, 15, 3, .03, d), ('rect', 6, 2, 10, 4, .04, d), ('rect', 2, 5, 14, 6, .035, d), ('rect', 2, 14, 14, 15, .035, d), ('rect', 1, 6, 2, 14, .035, d), ('rect', 14, 6, 15, 14, .035, d)]
MUG = lantern('401000', 'c03c00') + [('rect', 5, 8.4, 10, 13, .06, 'd06000'), ('poly', arc(10.2, 10.6, 2, -80, 80) + arc(10.2, 10.6, 1.1, 80, -80), .045, 'd06000'), ('rect', 4.6, 7.4, 10.4, 8.8, .075, 'f4d8a0')]
DICE = lantern('101018', 'c89c30') + [('rect', 6, 8, 11, 13, .04, '8c8c94'), ('rect', 5, 7, 10, 12, .07, 'f8f0e8'), ('disc', 7.5, 9.5, .9, .078, '101018')]
def tubs(land, slot, F):
    """c3_minato1, a sheet for the harbour: flower tubs, red and white bollards, the rest small wooden things."""
    tub, red, rest = [], [], []
    for f in F: c, x, y = texel(slot, f); (red if y >= 26.5 and x > 15.5 else tub if x < 16.5 else rest).append(f)
    for g, lo, hi in groups(tub, .06):
        if hi.z - lo.z > .4: land.put('hd_tub', ((lo.x + hi.x)/2, (lo.y + hi.y)/2, lo.z), land.r.uniform(0, 360), max(hi.x - lo.x, hi.y - lo.y)/1.1)
    for g, lo, hi in groups(red, .06): land.put('hd_bollard', ((lo.x + hi.x)/2, (lo.y + hi.y)/2, lo.z), 0, max(.7, min(1.6, max(hi.x - lo.x, hi.y - lo.y)/.8)), max(.5, (hi.z - lo.z)/.8))
    if rest: solid(land, slot, rest, .015)
def parlour(land, slot, F):
    """The ice cream shop: striped awning with a scalloped edge, pink panelled front."""
    H = heap(land); wall_ = []; edge = []
    for f in F:
        c, x, y = texel(slot, f); us = [q[0] for q in f.uv]
        if y > 15.5: wall_.append(f)
        elif abs(f.n.z) < .35: edge.append(f)
        elif max(us) - min(us) > .3 and len(f.p) == 4:      # the cloth: strips of two colours, a little round
            u0, u1 = min(us), max(us); n = max(1, round((u1 - u0)*2)); i = min(range(4), key=lambda i: abs(f.uv[i][0] - u0) + abs(f.uv[(i+1) % 4][0] - u1)); a, b, d, e = (f.p[(i + k) % 4] for k in range(4)); k = 5
            for j in range(n):
                P = [p.lerp(q, (j + t/k)/n) + f.n*(.03 + .05*math.sin(math.pi*t/k)) for p, q in ((a, b), (e, d)) for t in range(k + 1)]; H.put('plaster__' + ('58b4e4', 'e8f6fa')[j % 2], P, [(t, t + 1, k + 2 + t, k + 1 + t) for t in range(k)])
        else: wall_.append(f)
    if edge: relief(land, slot, edge, solid=.05, soft=True, mat='plaster__ffffff', merge=14)
    up = [f for f in wall_ if f.n.z > .5]; solid(land, slot, up, .02, lambda c, x, y, f: tinted('plaster', c)); walls(crown=False, tex='plaster', most=.06)(land, slot, [f for f in wall_ if f not in up])
def skyline(land, slot, F):
    """The far city: rows of pale towers with steps, roofs and window strips where a painted board stood."""
    H = heap(land); H.far = True; r = land.r; R, odd = rects(F)
    for q in R + odd:
        s0, z0, s1, z1 = q.r; pl = q.pl
        if s1 - s0 < 3: continue
        for row, (tall, col, back) in enumerate(((1.0, 'b4bcc8', -4.5), (.78, 'a2aab8', -2.4), (.56, '949cac', -.6))):
            s = s0
            while s < s1 - .8:
                w = min(s1 - s, r.uniform(2.2, 4.6)); h = (z1 - z0)*tall*r.uniform(.62, 1.0); m = tinted('plaster', col); t = z0 + h; a = s + .12; b = s + w - .12; P = Plane(pl.n, pl.d + back)
                for k in range(r.choice((1, 1, 2, 3))):
                    e = t + (0 if k == 0 else r.uniform(.8, 2)); lo = z0 if k == 0 else t; t = e if k else t
                    for A, B, C, D in (((a, 0), (b, 0), 0, 0), ((b, 0), (b, -2), 0, 0), ((a, -2), (a, 0), 0, 0)): H.put(m, [P(A[0], lo, A[1]), P(B[0], lo, B[1]), P(B[0], t, B[1]), P(A[0], t, A[1])], [(0, 1, 2, 3)], True)
                    H.put(tinted('plaster', '8c94a4'), [P(a, t, 0), P(b, t, 0), P(b, t, -2), P(a, t, -2)], [(0, 1, 2, 3)], True); pad(H, P, (a - .06, t - .16, b + .06, t), .07, tinted('plaster', 'c8ced8'))
                    if k == 0:
                        n = max(2, round((b - a)/.8)); v = max(1, int((t - lo)/1.5))
                        for i in range(n):
                            for j in range(v):
                                if r.random() < .9: x = a + (i + .5)*(b - a)/n; z = lo + (j + .4)*(t - lo)/v; pad(H, P, (x - .2, z, x + .2, z + .7), .02, 'window__c8d6ec')
                    a += (b - a)*.2; b -= (b - a)*.2
                s += w
RULES = [
    (r'c3_minato1', tubs), (r'c3_ice', parlour), (r'c3_billboard', skyline), (r'c3_atriel2', walls(crown=False)), (r'c3_atriel|gate_4x', solids(bevel=.05)), (r'kanbanlogo', sheets(LOGO, base='bca4cc')), (r'c3_mmmm01', sheets(COIN)), (r'c3_bar_kanban', sheets(MUG, base='401000')), (r'c3_gc_kanban', sheets(DICE, base='14141c')),
    (r'sign02a', sheets([('rect', 5, 5, 27, 19, .02, 'c4c4c4')] + TEXT)), (r'sign03a', sheets([('rect', 1, 3, 31, 20, .015, 'b8b8b8'), ('rect', 3, 5, 29, 18, .022, 'd8d8d8')] + TEXT)), (r'sign02b', solids(bevel=.03)),
    (r'c3_plant1', solids(bevel=.03, tex='plaster')), (r'c3_plant2', solids(bevel=.05, tex='plaster')), (r'c3_ice2|kanban|art01a|cafe', reliefs(depth=.04, soft=True, solid=.04, mat='plaster__ffffff', calm=.1)), (r'c3_gate_2|tg01c|white|cashier01', solids(bevel=.012)),
    (r'm_whouse01_01', ground(tinted('brick', '9b5a3f'))), (r'm_whouse01_10', ground(tinted('brick', '606058'))), (r'pc_kabe0[12]', solids(bevel=.04)),
    (r'c3_test', atlas), (r'c3_center1', reliefs(tol=1.7, merge=7, depth=.02, thick=.03)), (r'c3_line|c3_road2?|c3_road1|c3bay_yuka3|c3_bayroad|c3_bayblock2', paved),
    (r'h_mado|c3_window|pc_win1x', glazing),
    (r'c3_buil01_a|c3_buil01_b|c3_buil0[34]_a|c3_buil0m?|c3_buil3|c3test_buil3|c3_buil4|c3test_block|c3_buil06_a|c3test_block[346]_b|c3test_buil8|c3_buil5|buill2_003|buill_black2?', walls()),
    (r'c3_buil07_a', walls(blocks=(0, 0, 14.4, 14.4), wall=tinted('plaster', 'b9b096'))), (r'buill02_005', flat_roof(tinted('plaster', 'c6c6c6'))),
    (r'c3_buil05_a', walls(panes=[(7, 13, 16, 32)], sill=False)), (r'c3_buil05_b', walls(sill=False)),
    (r'buill02_002', walls(panes=[(1, 26, 7, 30)], sill=False)), (r'buill2_004', walls(panes=[(11, 12, 21, 22)])),
    (r'c3_buil2', walls(sheets=(0, 32, 64, 128, 192, 256))), (r'building1', walls()), (r'building2', walls(sheets=(0, 64, 192, 318, 446, 512))), (r'building3', walls(sheets=(0, 64, 128, 190, 224, 320, 384, 512))), (r'building4', walls(sheets=(0, 64, 128, 192, 224, 256)))]
