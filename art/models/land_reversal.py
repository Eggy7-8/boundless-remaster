"""Rules for Reversal Mountain: Black 2's wet dark caves (in65_*, map662-675, 742) and White 2's with lava (in81_*, map719-741).
Dark volcanic rock, warm brown where light falls; lava is a dull orange under a dark crust: nothing glares. the walls are made like the cliffs outside (terrain.py)."""
from terrain import *
from land_relief import *
from land_caves import steps, mouth, hole, daylight, patch, pebbles, srgb, mean
WALL, HOT, EMBER = (tinted('cliff_sand', c) for c in ('94705f', '80604f', '8c5440'))
FLOOR, EDGE = '94806f', '78675c'
def shaded(mat, least=.06, up=0):
    """The old faces in a new surface, as dark as their old corners were."""
    def rule(land, slot, F):
        full = np.percentile([max(c[:3]) for f in F for c in f.c], 90) or 1; bm = bmesh.new(); cols = []
        for f in F:
            vs = [bm.verts.new(p + V((0, 0, up))) for p in f.p]; bm.faces.new(vs); cols += [max(least, min(1, max(c[:3])/full)) for c in f.c]
        at = len(land.m.bm.verts); land.m.add(bm, mat, smooth=False); land.m.bent.update((at + i, (None, (c, c, c))) for i, c in enumerate(cols))
    return rule
def earth(c):
    def rule(land, slot, F):
        land.faces(F, tinted('dirt_path', c))
        if abyss not in land.late: land.late.append(abyss)
    return rule
BIG = tuple(f'map{n}' for n in (*range(668, 674), *range(723, 729)))      # six pieces side by side
def abyss(land):
    """Night under the whole piece: where stones leave a gap, nobody looks into the sky."""
    z = min(v.co.z for v in land.m.bm.verts) - .2; R = 16 if land.name in BIG else 30; land.m.quad([(-R, -R, z), (R, -R, z), (R, R, z), (-R, R, z)], 'flat__0b0a0c')
def cave(land, slot, F):
    """A way out: night in the opening, the floor before it goes on as floor."""
    hole('0c0b0d')(land, slot, [f for f in F if f.n.z < .6]); shaded(tinted('dirt_path', FLOOR), .45)(land, slot, [f for f in F if f.n.z >= .6])
def water(c): return lambda land, slot, F: land.faces([f for f in F if f.n.z > .5], 'water__' + c)
def icicles(land, g, lo, hi):
    """Stones that hang from a ledge, three to five beside each other."""
    a, b = (V((lo.x, lo.y, hi.z)), V((hi.x, hi.y, hi.z))); n = max(2, round((b - a).length/.32)); r = land.r
    for i in range(n): p = a.lerp(b, (i + .5)/n); h = (hi.z - lo.z)*r.uniform(.45, .95); land.m.lathe([(0, -h), (.05, -h*.55), (.13, 0), (0, .05)], p, tinted('rock_grey', r.choice(('6a5c54', '7a6a60'))), 6, smooth=False)
def single(rule, gap=.12):
    def r(land, slot, F):
        for g, lo, hi in groups(F, gap): rule(land, g, lo, hi)
    return r
def foot(land, slot, F):
    """Stones at the foot of a wall, lying where the old picture stood."""
    from land_caves import stone
    for a, b, h in bases(F, .2):
        n = max(1, round((b - a).length/.5))
        for i in range(n): p = a.lerp(b, (i + land.r.uniform(.2, .8))/n); s = land.r.uniform(.09, .2); stone(land.m, p - V((0, 0, .03)), s, tinted('rock_grey', land.r.choice(('6a5c54', '584c46', '7a6a60'))), land.r.randint(1, 90), .7, land.r.uniform(0, 6))
def lava(land, slot, F): land.faces(F, 'lamp__8c3212')
def crust(land, slot, F):
    """Dark plates that swim on the lava; the gaps between them glow."""
    for f in F:
        if f.n.z < .5: continue
        x0, x1, y0, y1 = (g(p[i] for p in f.p) for i in (0, 1) for g in (min, max)); z = f.middle.z; S = 2.0
        for i in range(math.floor(x0/S) - 1, math.ceil(x1/S)):
            for j in range(math.floor(y0/S/.9), math.ceil(y1/S/.9)):
                r = random.Random(i*7919 + j*104729); x, y = (i + .5 + r.uniform(-.2, .2) + .5*(j % 2))*S, (j + .5 + r.uniform(-.14, .14))*S*.9
                if r.random() < .07 or not x0 <= x < x1 or not y0 <= y < y1 or not inside(f, x, y): continue
                n = r.randint(7, 10); a0 = r.uniform(0, 6); R = S*r.uniform(.44, .60); land.m.prism([(x + math.cos(a0 + 2*math.pi*k/n)*R*r.uniform(.78, 1.08), y + math.sin(a0 + 2*math.pi*k/n)*R*r.uniform(.78, 1.08)) for k in range(n)], z - .03, z + r.uniform(.02, .05), tinted('rock_grey', r.choice(('3c302c', '463630', '32292a'))), .03, axis='z')
def flight(land, slot, F):
    """The long way down between two cheeks of rock; what the old corners left black stays night."""
    full = max(max(c[:3]) for f in F for c in f.c) or 1; black = [f for f in F if f.n.z > .97 and sum(max(c[:3]) for c in f.c)/len(f.c) < full*.25]; land.faces(black, 'flat__0b0a0c'); F = [f for f in F if f not in black]
    wide = lambda f: max(q := [p.x*-f.n.y + p.y*f.n.x for p in f.p]) - min(q)
    S = [f for f in F if .25 < f.n.z < .97 and wide(f) > 1.2*math.hypot(f.n.x, f.n.y) and max(abs(f.n.x), abs(f.n.y)) > .95*math.hypot(f.n.x, f.n.y)]; steps(tinted('plaster', '6e625a'), tinted('plaster', '8c7e72'))(land, slot, S)
    shaded(WALL, .35)(land, slot, [f for f in F if f not in S])
def well(land, slot, F):
    """Stairs that go down into the dark, stones round the three closed sides."""
    m, r = land.m, land.r; S = [f for f in F if .25 < f.n.z < .97]; steps(tinted('plaster', '6e625a'), tinted('plaster', '8c7e72'))(land, slot, S); land.faces([f for f in F if abs(f.n.z) < .2], 'flat__141012')
    P = [p for f in F for p in f.p]; x0, x1, y0, y1 = (g(p[i] for p in P) for i in (0, 1) for g in (min, max)); z = max(p.z for p in P); d = S[0].n
    for a, b, out in (((x0, y0), (x1, y0), (0, -1)), ((x1, y0), (x1, y1), (1, 0)), ((x1, y1), (x0, y1), (0, 1)), ((x0, y1), (x0, y0), (-1, 0))):
        if out[0]*d.x + out[1]*d.y < -.3: continue      # the side one comes from
        n = round(math.dist(a, b)/.42)
        for i in range(n + 1): t = i/n; m.ball((a[0] + (b[0] - a[0])*t + r.uniform(-.05, .05), a[1] + (b[1] - a[1])*t + r.uniform(-.05, .05), z + .02), r.uniform(.19, .28), tinted('rock_grey', r.choice(('6a5950', '5a4b44', '75655b'))), (1, 1, .75), n=2, rough=.28, seed=r.randrange(99), smooth=False)
def glow(land, slot, F): relief(land, slot, F, mat='flat__ffffff', flat=True, up=.012, thick=.02, merge=18)
def rails_of_light(land, slot, F): land.faces(F, 'beam__8a8494')
RULES = [
    (r'in65_(gake01_[abcdi]|gakeher2|mizuga[12])', rock(WALL, .9)), (r'in65_iwa01', rock(WALL, .9)), (r'in65_gakeheri', ground(WALL)), (r'in81_heri[23]?', ground(HOT)),
    (r'in81_(gake_[abcd]|iwa01)', rock(HOT, .9)), (r'in81_(gake2_[ad]|gake_[eg]|mizuga[12])', rock(EMBER, .9)),
    (r'in(65|81)_yuka01', earth(FLOOR)), (r'in(65|81)_yuka02', earth(EDGE)), (r'in65_drock01', shaded(tinted('rock_grey', '8a7668'), .45)), (r'in(65_drock02|81_drock2)', patches()),
    (r'in81_drock1', single(lambda land, g, lo, hi: land.m.ball(((lo.x + hi.x)/2, (lo.y + hi.y)/2, lo.z + (hi.z - lo.z)*.35), max(hi.x - lo.x, .5)*.46, tinted('rock_grey', '54443c'), scale=(1, .9, 1.05), n=2, rough=.3, seed=round(lo.x*5), smooth=False))),
    (r'in(65|81)_ana01b?', mouth('665850')), (r'in(65|81)_ana02', cave), (r'in(65|81)_ana02b', daylight), (r'in65_ana03', drop), (r'in65_dan01', shaded(tinted('rock_grey', '75706a'), .3)), (r'in65_gakeishi', foot), (r'in65_syou', single(icicles)),
    (r'in(65|81)_kaidan(01)?', steps(tinted('plaster', '6e625a'), tinted('plaster', '8c7e72'))), (r'in65_yuka_op1', patch()), (r'in65_yuka_op2', pebbles),
    (r'in(65|81)_stair', flight), (r'in(65|81)_stair02', well), (r'in65_miz3', water('2f6f92')), (r'in65_miz09', water('3f7c98')), (r'in65_light1', rails_of_light), (r'in65_(miz8|mizugiwa|suiteki[12]|hokori01)', drop),
    (r'in81_magu00', lava), (r'in81_magu01', crust), (r'in81_magu03', shaded('lamp__a04418', .5)), (r'in81_(magu04|yuka0[34])', glow), (r'in81_(magu0[256]|mizugiwa|hinoko)', drop)]
