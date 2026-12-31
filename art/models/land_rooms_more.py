"""The rooms' things that were plates by measure and looked poor so: columns, plants, flowers, fruit, stools, curtains, trumpets, crockery.
And for everything in a room that is still made by measure: without the faces the old game painted black (shadows and the outside of the rooms)."""
from land_rooms import *
from land_relief import pixels, relief, plain
import colorsys, land_halls, land_caves, land_gyms, numpy as np
B = lambda F: (V(min(p[i] for f in F for p in f.p) for i in range(3)), V(max(p[i] for f in F for p in f.p) for i in range(3)))
def plates_(**k):
    """By measure, the black faces left out."""
    def rule(land, slot, F):
        F = [f for f in F if max(max(c[:3]) for c in f.c) > 8]      # painted black; a black piano is not
        if F: relief(land, slot, F, **k) if k else relief_(land, slot, F)
    return rule
def tint_(c): return '%02x%02x%02x' % tuple(int(max(0, min(255, v))) for v in c)
def fruit_(c): h, s, v = colorsys.rgb_to_hsv(*[x/255 for x in c[:3]]); return s > .5 and v > .27
def heap(step=.2, r=.105):
    """Fruit in crates and baskets: the picture shows where they lie and in which colour; the crate stays a plate."""
    def rule(land, slot, F):
        plates_()(land, slot, F); a = pixels(slot); H, W = a.shape[:2]; rnd = land.r
        for f in F:
            if f.n.z < .3: continue
            o = f.at(0, 0); U, Q = f.at(1, 0) - o, f.at(0, 1) - o
            if U.length < .05 or Q.length < .05: continue
            du, dv = step/U.length, step*.88/Q.length; u0, u1 = min(q[0] for q in f.uv), max(q[0] for q in f.uv); v0, v1 = min(q[1] for q in f.uv), max(q[1] for q in f.uv); j = 0; v = v0 + dv*.5
            while v < v1:
                u = u0 + du*(.5 if j % 2 else .95)
                while u < u1:
                    c = a[int(v % 1*H) % H, int(u % 1*W) % W]
                    if f.holds(u, v) and c[3] > 110 and fruit_(c):
                        n = np.array([a[(int(v % 1*H) + y) % H, (int(u % 1*W) + x) % W] for x in (-3, 0, 3) for y in (-3, 0, 3)]); n = n[[fruit_(q) for q in n]][:, :3].astype(float); c = n[n.sum(1) >= np.median(n.sum(1))].mean(0)*rnd.uniform(.92, 1.08); p = f.at(u, v); land.m.ball((p.x + rnd.uniform(-.02, .02), p.y + rnd.uniform(-.02, .02), p.z + r*rnd.uniform(.2, .55)), r*rnd.uniform(.92, 1.08), 'flat__' + tint_(c), (1, 1, .94), n=1, rough=.04, seed=j)
                    u += du
                v += dv; j += 1
    return rule
def colours_of(slot, L):
    """The blossoms' colours in the quarter of the picture these faces show, green left out."""
    a = pixels(slot); H, W = a.shape[:2]; u, v = [np.mean([q[i] for f in L for q in f.uv]) % 1 for i in (0, 1)]; i, j = int(u*2), int(v*2); b = a[j*H//2:(j + 1)*H//2, i*W//2:(i + 1)*W//2].reshape(-1, 4); D = {}
    for c in b[b[:, 3] > 110][:, :3]:
        h, s, w = colorsys.rgb_to_hsv(*(c/255))
        if w > .6 and not (.2 < h < .45 and s > .25): D.setdefault((round(h*8) % 8, s > .3), []).append(c)
    return [tint_(np.mean(l, 0)) for l in sorted(D.values(), key=len, reverse=True)[:3]] or ['f0c040', 'e8604c', 'f4ece4']
def posy(m, at, R, colors, n=13, seed=1, H=None):
    """A low dome of leaves with open blossoms."""
    H = H or R*.75; r = random.Random(seed); m.ball(at, R*.93, F('3f8a44'), (1, 1, H/R), n=2, rough=.16, seed=seed)
    for i in range(n):
        t = (i + .5)/n; a = i*2.39996; q = math.sqrt(t)*.92; p = V((math.cos(a)*q*R, math.sin(a)*q*R, H*math.sqrt(max(0, 1 - q*q)) + .02)); d = V((p.x, p.y, p.z*1.4 + .05)).normalized(); k = R*r.uniform(.22, .28); c = colors[i % len(colors)]; M = Matrix.Translation(V(at) + p) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        for b in range(5): w = 2*math.pi*b/5; m.lathe([(k*.52, .012), (k*.30, .035), (0, .03)], (math.cos(w)*k*.55, math.sin(w)*k*.55, 0), F(c), 6, M=M)
        m.lathe([(k*.26, .035), (k*.16, .065), (0, .07)], (0, 0, 0), F('f2d468' if c[:2] != 'f2' else 'd88a40'), 7, M=M)
def fans(land, slot, F):
    """Flower dishes: six flat faces round one middle each."""
    D = {}
    for f in F:
        if f.n.z > .6:
            for p in f.p: D.setdefault((round(p.x, 1), round(p.y, 1), round(p.z, 1)), []).append((f, p))
    done = []; show = [f for f in F if max(q[0] for q in f.uv) - min(q[0] for q in f.uv) > .2 and max(q[1] for q in f.uv) - min(q[1] for q in f.uv) > .2]      # the pictures with the blossoms stand over the dishes
    for k, L in sorted(D.items(), key=lambda q: -len(q[1])):
        if len(L) < 5 or any(f in done for f, _ in L): continue
        p = L[0][1]; done += [f for f, _ in L]; R = np.mean([(q - p).length for f, _ in L for q in f.p if (q - p).length > .05]); posy(land.m, (p.x, p.y, p.z), min(.52, R*1.02), colours_of(slot, [min(show, key=lambda f: (f.middle - p).length)]), 14, len(done))
def vase(pot, colors, turn=0, foot=None, size=1.45): return stand(lambda m, w, d, h: bouquet(On(m, Matrix.Scale(size*h/.95, 4)), pot, colors, .95), turn, .1, foot)
def column(land, slot, F):
    """The theatre's columns: base, fluted shaft, two teal rings, capital."""
    for g, lo, hi in groups(F, .05):
        r = (hi.x - lo.x)/2; x, y, z0, h = (lo.x + hi.x)/2, lo.y + r, lo.z, hi.z - lo.z; m = land.m; c, d, t = ('marble__' + q for q in ('f0e2d0', 'd8bfa4', '2a9c98')); k = r*.68; at = (x, y, z0)
        m.lathe([(r*.98, 0), (r*.98, .16), (r*.90, .22), (r*.84, .24), (r*.90, .34), (r*.80, .44), (k, .48)], at, c, 32); m.lathe([(k + .03, h*.115), (k + .05, h*.125), (k + .05, h*.15), (k + .03, h*.16)], at, t, 32); m.lathe([(k*.93 + .03, h*.84), (k*.93 + .05, h*.85), (k*.93 + .05, h*.875), (k*.93 + .03, h*.885)], at, t, 32)
        bm = bmesh.new(); N = 64; rings = []
        for i in range(7):
            s = i/6; q = k*(1 - .07*s); rings.append([bm.verts.new((x + math.cos(2*math.pi*j/N)*(q - (.030 if j % 4 == 2 else .016 if j % 2 else 0)), y + math.sin(2*math.pi*j/N)*(q - (.030 if j % 4 == 2 else .016 if j % 2 else 0)), z0 + .40 + (h*.90 - .40)*s)) for j in range(N)])
        for a, b in zip(rings, rings[1:]):
            for j in range(N): bm.faces.new((a[j-1], a[j], b[j], b[j-1]))
        m.add(bm, c); m.lathe([(k*.93, h*.89), (k*.93 + .05, h*.905), (k*.95, h*.92), (r*.92, h*.965), (r, h*.97), (r, h - .01), (r*.97, h), (0, h)], at, c, 32); m.lathe([(r*.86, h), (r*.86, h + .004), (0, h + .004)], at, d, 32)
def pouf(m, w, d, h, wood='6a3a22', cloth='e8922c'): R = w/2; m.lathe([(R*.80, 0), (R*.86, .03), (R*.84, h*.52), (0, h*.52)], (0, 0, 0), F(wood), 28); m.lathe([(R*.90, h*.50), (R, h*.60), (R, h*.82), (R*.90, h*.97), (R*.4, h), (.03, h*.96), (0, h*.96)], (0, 0, 0), 'carpet__' + cloth, 28)
def curtain(land, slot, F):
    """A window's curtain that hangs in folds from a rail, tied back in its middle."""
    lo, hi = B(F); m = land.m; x = hi.x if hi.x - lo.x < hi.y - lo.y else None; y0, y1, z0, z1 = lo.y, hi.y, lo.z + .03, hi.z; n = max(2, round((y1 - y0)/1.5)); m.cyl((lo.x + .12, y0, z1 + .02), (lo.x + .12, y1, z1 + .02), .035, 'metal_painted__c8a04c', 12, .01)
    for i in range(n):
        a, b = y0 + (y1 - y0)*i/n, y0 + (y1 - y0)*(i + 1)/n; bm = bmesh.new(); rows = []; N = 36; mid = a + (b - a)*(.18 if i < n/2 else .82)
        for k in range(15):
            s = k/14; pull = math.exp(-((s - .38)/.20)**2)*.62 if n > 1 else 0; pull = max(pull, .40*(s < .38)); rows.append([bm.verts.new((lo.x + .12 + .055*math.sin(j/N*2*math.pi*6)*(1 - pull*.55) + .02, (a + (b - a)*j/N)*(1 - pull) + mid*pull, z0 + (z1 - z0)*s)) for j in range(N + 1)])
        for p, q in zip(rows, rows[1:]):
            for j in range(N): bm.faces.new((p[j], p[j+1], q[j+1], q[j]))
        back = bm.copy(); bmesh.ops.reverse_faces(back, faces=back.faces)
        for v in back.verts: v.co.x -= .012
        m.add(bm, 'carpet__f2e2b0'); m.add(back, 'carpet__d8c48c'); m.ball((lo.x + .13, mid, z0 + (z1 - z0)*.38), .09, 'metal_painted__c8a04c', (1, 2.2, .6), n=2, rough=0)
def horn(m, w, d, h):
    """A child's trumpet that lies on the floor."""
    g = 'metal_painted__dcb23e'; T = Matrix.Translation((-w*.42, 0, h*.30)) @ Matrix.Rotation(math.radians(90), 4, 'Y'); m.lathe([(.24, 0), (.225, .02), (.13, .12), (.075, .24), (.045, .40), (.032, w*.84), (.045, w*.86), (.045, w*.90), (0, w*.90)], (0, 0, 0), g, 24, M=T); m.lathe([(.215, .012), (.11, .13), (0, .20)], (0, 0, 0), 'metal_painted__7a4a1e', 24, M=T); m.tube([(math.cos(a)*.17 + .06, .05, h*.30 + math.sin(a)*.09) for a in (2*math.pi*k/20 for k in range(21))], .022, g, 8)
    for i, c in enumerate(('c8403c', '4c9a4c', '3c78c0')): m.cyl((-.04 + i*.09, 0, h*.30), (-.04 + i*.09, 0, h*.30 + .15), .022, g, 10, 0); m.cyl((-.04 + i*.09, 0, h*.30 + .15), (-.04 + i*.09, 0, h*.30 + .18), .034, F(c), 12, .006)
def flower_box(land, slot, F):
    for g, lo, hi in groups(F, .02):
        m = land.m; m.box(lo, (hi.x, hi.y, hi.z - .02), 'brick__c08a5c', .02); m.box((lo.x + .05, lo.y + .05, hi.z - .04), (hi.x - .05, hi.y - .05, hi.z), F_('4a3426'), 0)
        for i in range(3): posy(m, ((lo.x + hi.x)/2, lo.y + (hi.y - lo.y)*(i + .5)/3, hi.z - .03), .20, ['f08cac', 'e8607c', 'f4b4c8'], 9, i + 3, .2)
def crockery(land, slot, F):
    """Plates on edge, bowls and cups on the bar's shelves."""
    for f in F:
        P = f.p; x0, x1, y, z = min(p.x for p in P), max(p.x for p in P), max(p.y for p in P) - .12, min(p.z for p in P) + .02; m = land.m; n = round((x1 - x0)/.82)
        for i in range(n):
            x = x0 + (x1 - x0)*(i + .5)/n - .24
            for k in range(3): m.lathe([(.07, 0), (.17, .035), (.165, .045), (.06, .015), (0, .015)], (x, y - .05, z + k*.045), F_(('e8dcd8', 'c88a88', 'f0e8e4')[k]), 20)
            for k, c in ((.27, 'c88a88'), (.50, 'e8dcd8')): m.lathe([(.045, 0), (.05, .02), (.10, .10), (.105, .16), (.095, .16), (.08, .07), (0, .04)], (x + k, y - .05, z), F_(c), 18)
def hedge(land, slot, F):
    """A clipped low hedge along the ridge of the old slanted faces."""
    r = land.r; done = []
    for f in F:
        T = [p for p, q in zip(f.p, f.uv) if q[1] > .9]; o = max(p.z for p in f.p) - min(p.z for p in f.p)
        if len(T) != 2 or any((T[0] - x).length + (T[1] - y).length < .2 or (T[0] - y).length + (T[1] - x).length < .2 for x, y in done): continue
        done.append(T); a, b = T; d = (b - a).normalized(); a, b = a - d*.3, b + d*.3; n = max(2, round((b - a).length/.21)); s = V((-d.y, d.x, 0))
        for i in range(n):
            for k in (-1, 1): p = a.lerp(b, (i + .5)/n) + s*k*.16; land.m.ball((p.x + r.uniform(-.04, .04), p.y + r.uniform(-.04, .04), p.z - .16 + r.uniform(-.03, .03)), r.uniform(.21, .26), F_(r.choice(('4fa84c', '5cb858', '45984a', '6cc464'))), (1, 1, .95), n=2, rough=.28, seed=i*2 + k)
def stage(land, slot, F):
    """The stage's frame; over the stage itself lies the ceiling, as the room's walls have their tops."""
    plates_()(land, slot, F); land.m.box((-2.80, 5.05, 2.86), (-1.05, 12.6, 3.0), 'wood__6e4028', .02); land.m.box((-2.80, 5.05, -.1), (-1.05, 5.17, 2.9), 'wood__6e4028', .02)
def statue(land, slot, F):
    """Cut stone and crystal: whole faces without cracks, in the picture's mean colour and the old corners' colours."""
    c = land_caves.mean(slot)
    for f in F:
        bm = bmesh.new(); bm.faces.new([bm.verts.new(p) for p in f.p]); i0 = len(land.m.bm.verts); land.m.add(bm, 'rock_grey' if 'zou' in slot else 'marble', smooth=False); b = plain('rock_grey' if 'zou' in slot else 'marble')
        for i, q in enumerate(f.c): land_caves.own(land, i0 + i, np.clip(c*np.array(tuple(land_gyms.corner(q)))/b, 0, 1))
def stairs_(land, slot, F):
    if land.name != 'map929': next(r for p, r in land_halls.RULES if re.fullmatch(p, 'step'))(land, slot, F)      # there it led away into the dark outside the office
palm = stand(lambda m, w, d, h: plant(m, high=h), gap=.1)
RULES = [
    (r'in24_in', lambda l, s, F: seen_only(l, s, [f for f in F if f.n.z < .5])),     (r'in24_hashira', column), (r'in(24_plant|61_plant01)', palm), (r'in24_bara', vase('7a4a34', ('d84450', '5c80d0', 'e88cb0', 'f0c04c'))), (r'in61_kabin', vase('c8ccd0', ('c43434', 'd84c44', 'a82830'))), (r'kabin', vase('dfe2e4', ('f0a04c', 'f4c85c', 'e8844c'))), (r'm_fh01_07f', vase('b8643c', ('e868a4', '4c8ce0', 'a45cd8', 'f09858'))), (r'in71hana1', vase('48a868', ('e04848', 'f4f0e8', 'f0c84c'))),
    (r'in41_fruits0\d', heap()), (r'in41_kago02', fans), (r'in61_chair', stand(pouf, gap=.05)), (r'hh_dust01', stand(lambda m, w, d, h: bin_(m, 'c86454'), foot=-.12)), (r'in61_bar03', crockery), (r'in01_rappa2?', stand(horn, gap=.05)), (r'in01_plant', flower_box),
    (r'in48_hkabe6', curtain), (r'in48_hkabe7', gone), (r'in48_bed04', plates_(soft=True, merge=12, solid=.05)), (r'in48_hyuka5', up(rug('b04c50', 'dcb878', .5, .03, 'f0d8a0', True))), (r'in71ueki01', hedge), (r'in01_waku', stage), (r'in04_wlab10|in25hasira1|in46_ph0[2-5]', relief_), (r'in71_zou01|in71eme1', statue), (r'in71_tvm1', plates_(merge=13, least=5)), (r'in71dai01', plates_(merge=13, least=6)), (r'step', stairs_),
    (r'art02a|atelier_table|b06_kabe5|b06_kabe7|b06_sora1|b06_yuka5|chip_ent|gate_ct|gate_e1_h5|gate_e2_h5|gate_ets01|hh_dust01|idr_win01|in01_butai|in01_genkan|in01_hako|in01_isu|in01_matto3|in01_onpu4|in01_piano|in01_pianoc|in01_plant|in01_rappa|in01_rappa2|in01_tana|in01_wakka|in01_waku|in01th_01_2|in01th_05|in01th_09|in04_fl|in04_kusa|in04_kusa2|in04_light2|in04_panel|in04_paper|in04_plant|in04_pomp|in04_pomp_2|in04_ramp|in04_screen|in04_sike|in04_snow|in04_table|in04_tsuti|in04_wlab10|in04_wlab11|in04_yuka02|in04_yuka05|in20desk_01|in24_bara|in24_carpet03|in24_carten|in24_chair|in24_e|in24_hashira|in24_kabehasi|in24_kabekaza|in24_kaidan|in24_logo|in24_maku|in24_mirror|in24_plant|in24_tesuri|in24_tile|in24_tukue|in25_isu02|in25hasira1|in25himo_01|in25himo_02|in25yuka_02|in25yuka_03|in25yuka_04|in40_kabe03|in40_kaidan01|in40_table|in40_tana01|in40_yuka02|in40_yuka03|in40_yuka04|in40_yuka3|in41_box01|in41_desk01|in41_fruits01|in41_fruits02|in41_fruits03|in41_fruits05|in41_kago|in41_kago02|in41_prise|in41_shelf01|in41_yuka3|in46_ph02|in46_ph03|in46_ph04|in46_ph05|in48_bed02|in48_bed03|in48_bed04|in48_hart1|in48_hart2|in48_hcount1|in48_hdesk1|in48_hkabe5|in48_hkabe6|in48_hkabe7|in48_hlight1|in48_hlight2|in48_hobj1|in48_hobj2|in48_hobj3|in48_hobj4|in48_hobj5|in48_hsofa1|in48_hsofa2|in48_hyuka5|in48_hyuka6|in48_wat01|in57_book01|in57_book02|in57_book03|in57_book04|in57_book05|in57_book06|in57_book07|in57_gf01|in57_gf02|in57_mado01|in57_mado02|in57_step01|in57_table01|in57_tana01|in61_bar01|in61_bar02|in61_bar03|in61_bar06|in61_chair|in61_desk|in61_kabin|in61_plant01|in69_ben01|in69_clock01|in69_cou01|in69_kibako01|in69_map01|in69_photo01|in69_poster01|in69_ship01|in69_ukiwa02|in69_ukiwa03|in71_g_a1|in71_g_ent|in71_g_nuno|in71_tv01|in71_tv02|in71_tvm1|in71_zou01|in71dai01|in71dsk01|in71eme1|in71hana1|in71hashira1|in71hata01|in71hata02|in71isu01|in71light01|in71light02|in71light1|in71mk01|in71saku01|in71saku02|in71snt|in71stop1|in71ten01|in71tou01|in71tou02|in71ueki01|kabin|m_a01_baket|m_a01_fuda|m_a01_hako|m_a01_kakej|m_a01_nuno|m_a01_table|m_a01_tana|m_a01_za|m_fh01_07f|m_h01_06|m_h01_07|map1012_flat18', plates_())]
