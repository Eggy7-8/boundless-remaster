"""Rules for the cities: Castelia, Nimbasa, Driftveil, the Plasma Frigate, the PWT."""
from terrain import *
from land_relief import *
def mooring(land, slot, F):
    """Two red bollards with a chain that hangs between them."""
    m = land.m
    for g, lo, hi in groups(F, .3):
        X = hi.x - lo.x > hi.y - lo.y; c = (lo + hi)/2; r = min(hi.x - lo.x, hi.y - lo.y)/2; A, B = (V((lo.x + r, c.y, lo.z)), V((hi.x - r, c.y, lo.z))) if X else (V((c.x, lo.y + r, lo.z)), V((c.x, hi.y - r, lo.z))); H = hi.z - lo.z; R = min(r, .4)
        for p in (A, B): m.lathe([(R, 0), (R, .08), (R*.72, .14), (R*.62, .3), (R*.6, H - .4), (R*.95, H - .28), (R, H - .14), (R*.7, H - .03), (0, H)], p, 'metal_painted__a83434', 14)
        if (B - A).length > .6:
            n = 11
            for i in range(n): p = lambda t: A.lerp(B, .1 + .8*t) + V((0, 0, H*.62 - .34*math.sin(math.pi*t))); m.tube([p(i/n), p((i + .5)/n), p((i + 1.15)/n)], .035, 'metal_painted__8c8c90', 6)
def slab(mat): return lambda land, slot, F: land.faces(F, painted(slot) or mat, bool(painted(slot)))
def lime(land, slot, F):
    """Castelia's street trees: one where a trunk comes out of the earth."""
    P = [p for f in F for p in f.p]; feet = []
    for g, lo, hi in groups(F, .05):
        for p in (q for f in g for q in f.p):
            if p.z < lo.z + .25:
                k = next((k for k in feet if (k[0]/k[1] - p).xy.length < 1.6), None)
                if k: k[0] += p; k[1] += 1
                else: feet.append([V(p), 1])
    for s, n in feet: land.put('hd_tree_lime_' + land.r.choice('ab'), s/n - V((0, 0, .02)), land.r.uniform(0, 360), land.r.uniform(.94, 1.06))
def lamps(mesh):
    """A lamp for each post; a group that is wider than one (an arch of two) is kept in its measures."""
    def rule(land, slot, F):
        for g, lo, hi in groups(F, .3):
            if max(hi.x - lo.x, hi.y - lo.y) > 3.6: relief(land, slot, g, mat='metal_painted__ffffff'); continue
            if hi.z - lo.z > 1.5: copies(mesh, 9)(land, slot, g)
    return rule
def lamp_glass(land, slot, F):
    """The glass belongs to the copied lamp; only the arches have their own."""
    L = [lo + (hi - lo)/2 for s, G in land.S.items() if re.fullmatch('out(7|36)gai01', key(s)) for g, lo, hi in groups(G, .3) if max(hi.x - lo.x, hi.y - lo.y) > 3.6]; land.faces([f for f in F if any((f.middle - c).xy.length < 2.2 for c in L)], 'window__ffd898')
STEEL = 'metal_painted__ffffff'
RULES = [
    (r'out(07|36)_yuka02', reliefs(depth=.014, merge=8, calm=.12, thick=.03, least=9)), (r'd23_yuka3', ground(tinted('dirt_path', 'dee1a8'))),
    (r'h_mado|c3_window|pc_win1|out70_mado', ground('window')), (r'c3_sky2', drop), (r'black', ground('flat__0c0c10')), (r'c3_yuka|c3bay_yuka1(_2)?|out69_mchi2', slab('michi02b__d8d8e0')), (r'c3_tree3', lime), (r'c3_green', rows(('hd_bush_a', 'hd_bush_b'))),
    (r'c3_ramp', copies('hd_lamp_city', .3, side=True, foot=True, least=2)), (r'out(7|36)gai01', lamps('hd_lamp_fair')), (r'out(7|36)gai02', lamp_glass), (r'out56_gai01', copies('hd_lamp_quay', .3, least=2)), (r'r04_b_lamp01', copies('hd_lamp_red', .3, least=2)), (r'r04_b_lamp02|out09_hikari', drop), (r'out09_ight', copies('hd_lamp_globe', .3, side=True, foot=True, least=2)), (r'slamp03', copies('hd_lamp_road', .3, side=True, foot=True, least=2)),
    (r'out(7|36)hata0[12]|out56_hata_1', reliefs(solid=.035, mat='plaster__ffffff', tol=.8, soft=True, calm=.1)), (r'bench', copies('hd_bench_city', .01, side=True, long=1.2)), (r'out56_bench', copies('hd_bench_blue', side=True)), (r'jihan_01', copies('hd_vending', turn=0)), (r'out_dust01', copies('hd_bin')), (r'c3_g_dust', copies('hd_skip', .05)), (r'c3_g_dust2', copies('hd_dustbin', .05)),
    (r'out9_plant02', copies('hd_pot')), (r'out9_plant01', drop), (r'out56_poal01', mooring), (r'out56_poal02', drop), (r'out56_saku01', copies('hd_quay_rail')), (r'out09_ight02|out07_yuka03|out(7|36)mic0?1_2', each('hd_dish')), (r'10_light2?', reliefs(depth=.03, mat='window__ffffff')),
    (r'fence_01', fence(tinted('metal_painted', '9c8074'), tinted('metal_painted', 'c0a498'), every=1.0, post=.11, rails=((.97, .10), (.06, .10)), fill='lattice', gap=.34, bar=.035)), (r'out(07|36)saku', fence('metal_painted__b0601c', 'metal_painted__e88428', every=1.0, post=.20, rails=((.97, .17), (.09, .16)), fill='bars', gap=.33, bar=.09)),
    (r'out09_tesuri', fence('metal_painted__4a7480', 'metal_painted__7ca0ac', every=2.0, post=.15, rails=((.97, .13), (.08, .12)), fill='bars', gap=.25, bar=.08)), (r'c3_baysaku', fence('metal_painted__a8b4c8', 'metal_painted__e4eaf0', every=1.5, post=.14, rails=((.95, .12), (.5, .08)))), (r'r04_b_ka02', fence('metal_painted__a0a4a4', 'metal_painted__d0d0d0', every=1.0, post=.13, rails=((.97, .11), (.15, .07)), fill='cross', bar=.07)),
    (r'out(07|36)_kaidan', steps(tinted('plaster', '789db0'))), (r'out56_step|out69_kaidan|out70_dan[12]|d23_kaidan1', steps()), (r'c3_sanbashi2?|out56_dekki\d', lambda l, s, F: l.faces(F, painted(s) or tinted('planks', '8d673b'), bool(painted(s)))),
    (r'out7hashi01', reliefs(mat=tinted('planks', '8a5010')))]
