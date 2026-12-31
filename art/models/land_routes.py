"""Rules for routes, coasts, rivers and the desert (see terrain.py)."""
from terrain import *
from land_relief import *
ROCK = 'cliff_rock'; SAND = tinted('sand', 'cfaa66')
def asphalt(land, slot, F): land.faces(F, painted(slot) or 'michi02b', bool(painted(slot)))
def lawn(colour, tufts=False):
    def rule(land, slot, F):
        land.faces(F, tinted('grass', colour))
        if tufts: land.grass += [f for f in F if f.n.z > .75]
    return rule
def cave(land, slot, F):
    """The mouth of a cave: stones round a hole that is dark."""
    a = pixels(slot); h, w = a.shape[:2]; hole, stone = [], []
    for f in F: u, v = sum(q[0] for q in f.uv)/len(f.uv), sum(q[1] for q in f.uv)/len(f.uv); c = a[int((v % 1)*h) % h, int((u % 1)*w) % w]; (hole if max(c[:3]) - min(c[:3]) < 24 else stone).append(f)
    land.faces([f for f in hole if abs(f.n.z) < .9], 'flat__14181c'); land.faces([f for f in stone if abs(f.n.z) < .9], ROCK)
    for g, lo, hi in groups(stone, .05):
        for f in g:
            n = max(1, round(f.area*4))
            for i in range(n):
                p = f.p[0].lerp(f.p[len(f.p)//2], (i + .5)/n) if len(f.p) > 3 else f.middle; land.m.ball(p, land.r.uniform(.24, .36), ROCK, scale=(1, 1, .8), n=2, rough=.35, seed=land.r.randrange(99))
def gateway(land, slot, F):
    """The ranch's gate: two trunks with rings of rope and a beam that hangs through."""
    m = land.m; w, d, r = 'bark__e8c098', 'planks__8a6238', 'planks__d07840'
    for g, lo, hi in groups(F, .3):
        y = (lo.y + hi.y)/2; X = (lo.x + .72, hi.x - .72); H = hi.z - lo.z
        for x in X:
            m.cyl((x, y, lo.z), (x, y, hi.z), .32, w, 14, .05); m.cyl((x, y, hi.z - .02), (x, y, hi.z + .03), .27, 'planks__f0c8a0', 14, .02)
            for z in (.32, H - .38, H - .72): m.cyl((x, y, lo.z + z), (x, y, lo.z + z + .16), .35, r, 14, .03)
        m.tube([V((lo.x + (hi.x - lo.x)*t, y - .1, hi.z - .62 - .28*math.sin(math.pi*t))) for t in [i/12 for i in range(13)]], .15, d, 9)
def bed(land, slot, F):
    """Earth ridges of a vegetable garden."""
    land.faces(F, tinted('dirt_path', 'cba463'))
    for f, i, j, p in cells(F):
        a, b = f.at(i + .10, j + .5), f.at(i + .90, j + .5); d = b - a; m = (a + b)/2; land.m.ball(m - V((0, 0, .02)), 1, tinted('dirt_path', 'd8b472'), scale=(d.length/2 if abs(d.x) > abs(d.y) else .28, .28 if abs(d.x) > abs(d.y) else d.length/2, .13), n=3, rough=.12, seed=i*7 + j)
def border(mat, high=.13):
    """A narrow lying strip as a beam."""
    def rule(land, slot, F):
        for f in F:
            lo, hi = V(min(p[i] for p in f.p) for i in range(3)), V(max(p[i] for p in f.p) for i in range(3)); land.m.box((lo.x, lo.y, lo.z - .05), (hi.x, hi.y, hi.z + high), mat, .025, turn=hi.y - lo.y > hi.x - lo.x)
    return rule
def far_woods(land, slot, F):
    for a, b, h in bases(F):
        n = max(1, round((b - a).length/1.7))
        for i in range(n): p = a.lerp(b, (i + .5)/n); s = max(.6, h/3.2)*land.r.uniform(.9, 1.15); land.put('hd_tree_' + land.r.choice('abc'), (p.x, p.y + land.r.uniform(-.5, .5), p.z - .1), land.r.uniform(0, 360), s)
def stones(land, slot, F):
    for g, lo, hi in groups(F, .05): c = (lo + hi)/2; land.m.ball((c.x, c.y, lo.z + (hi.z - lo.z)*.25), max(hi.x - lo.x, hi.y - lo.y)/2, 'rock_grey__f4f4f0', scale=(1, .92, .85), n=3, rough=.34, seed=round(c.x*3)); land.m.ball((hi.x - .1, lo.y + .1, lo.z + .04), .20, 'rock_grey__f4f4f0', scale=(1, 1, .75), n=2, rough=.3, seed=5)
RULES = [
    (r'michi02b', asphalt), (r'mizu_sita2', lambda l, s, F: None if any(re.fullmatch('ike01', key(k)) for k in l.S) else water(l, s, F)), (r'michi02a', kerb('michi02b')), (r'gake_michi', lambda l, s, F: l.faces(F, painted(s) or tinted('dirt_path', 'cfb272'), bool(painted(s)))),
    (r'sabaku01', ground(tinted('sand', 'f9da84'))), (r'sabaku_e01', ground(tinted('sand', 'f4bd84'))), (r'sabaku_el', ground(tinted('sand', 'f7cb84'))), (r'yamasaba01', rock(tinted('sand', 'f0cf80'), .45)),
    (r'ga_s01a|iwa01', rock(SAND, .8)), (r'ga_s1_0|yamaga_s01', rock(ROCK)), (r'ga_s_futa', rock(tinted('gake_michi', '9c7f58'), 1.3)), (r'gake_futa', rock(tinted('gake_michi', 'b48b46'), 1.3)), (r'54ochigake|d36hibi1', rock(ROCK, .8)), (r'C12_isi01', stones), (r'C12_isi0[23]', tufts), (r'kemono01', tufts), (r'd36chip1', drop),
    (r'michi_hage\d*|michi_hibi|michi_isi|54jimen2|54battle|out65_zimen3', patches()), (r'54jimen3', patches(tinted('grass', 'b8e88c'))), (r'mizutama01', patches('plaster__ffffff')),
    (r'sea_gake01', rock(ROCK)), (r'sea_gake02|shore01', surf), (r'sea_mizu1|out70_sea1', ground('water__0a81b3')), (r'kawa_soko|kawa01[ab]|taki_\w+', ground('water__22837d')), (r'c13_kawa01', ground('water__0a666e')), (r'ike01|c\d+_foun_0[13]', ground('water__45aef6')), (r'kawa_fuchi_1|kawa_nose_1|kawasoko_isi|c13_kawa0[34]|c\d+_foun_02', drop),
    (r'10_dirt\w*|54ochiba01c|54rabender|out66_ki0kg|mori01s|c13_yogore1|C12_saien05|out66_hikari|out66_komo\d?|c5_mrkt4', drop), (r'doukutu01', cave), (r'saku01a', fence('metal_painted__d4e4e6', 'metal_painted__f4fafa', every=1.0, post=.10, rails=((.96, .08), (.45, .05)), round_=True)),
    (r'kaidan01a', steps(tinted('plaster', 'bfa79c'))), (r'hashi01a', boards(tinted('planks', 'd8b87c'), tinted('planks', '7c6238'))), (r'54saku2?|r04_b_ka03', fence(tinted('planks', 'a07048'), tinted('planks', 'c09064'), every=2.0, post=.17, rails=((.82, .10), (.42, .10)), round_=True, over=.12)),
    (r'54gate', gateway), (r'54cart', copies('hd_cart', side=False)), (r'54roll', copies('hd_hay', tall=.98)), (r'54wara', drop), (r'54lav', each('hd_lavender')), (r'54hana', each('hd_cabbage')), (r'54kadan02|out65_pl_4', rows('hd_bush_olive')), (r'54kadan01', lawn('6da72c')), (r'54isu', copies('hd_bench_wood', side=True)),
    (r'54miti2?', asphalt), (r'nagaisu', copies('hd_bench', side=True)), (r'yamagrs01|michi03b', lawn('a9ea80', True)), (r'out0?[37]6?(kusa01)', lawn('6fa552', True)), (r'out0?[37]6?michi0?[13]', lawn('9cb052')), (r'siba01', lawn('6ca024')),
    (r'plant01', rows(('hd_flowerbush_a', 'hd_flowerbush_a', 'hd_bush_a'))), (r'saku_001', copies('hd_barrier', side=False)), (r'C12_saien01', border(tinted('planks', '996f46'))), (r'C12_saien0[23]', bed), (r'C12_saien04', each('hd_veg', .10)),
    (r'C12_mori_hasi|C12_yama002', far_woods), (r'C12_yama00[134]', reliefs(depth=1.6, soft=True, merge=11, calm=.1, thick=.5)),
    (r'out66_ki01', lambda l, s, F: (l.faces(F, 'flat__0a2418', up=-2.2), forest_roof(l, F))), (r'out66_ki02|out66_ha1|out66_ha2|out66_eda1', drop), (r'out66_kusa[123]', lambda l, s, F: edge_grass(l, F))]
def forest_roof(land, F):
    for f in F:
        a, b = V(min(p[i] for p in f.p) for i in range(3)), V(max(p[i] for p in f.p) for i in range(3)); nx, ny = max(1, round((b.x - a.x)/1.8)), max(1, round((b.y - a.y)/1.6))
        for i in range(nx):
            for j in range(ny):
                x, y = a.x + (b.x - a.x)*(i + .25 + .5*(j % 2))/nx, a.y + (b.y - a.y)*(j + .5)/ny
                if all(any(inside(g, x + dx, y + dy) for g in F) for dx, dy in ((0, 0), (.8, 0), (-.8, 0), (0, .8), (0, -.8))): land.put('hd_tree_' + land.r.choice('abc'), (x, y, f.middle.z - 2.4), land.r.uniform(0, 360), land.r.uniform(1.0, 1.15))
def edge_grass(land, F):
    for a, b, h in bases(F, .2):
        n = max(1, round((b - a).length/.4))
        for i in range(n): p = a.lerp(b, (i + land.r.random())/n); land.put('hd_kusa_' + land.r.choice('ab'), p - V((0, 0, .05)), land.r.uniform(0, 360), land.r.uniform(.8, 1.2))
