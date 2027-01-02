"""Rules for Reversal Mountain: Black 2's wet dark caves (in65_*, map662-675, 742) and White 2's with lava (in81_*, map719-741).
Dark volcanic rock, warm brown where light falls; lava is a dull orange under a dark crust: nothing glares. the walls are made like the cliffs outside (terrain.py)."""
from terrain import *
from land_relief import *
from land_caves import steps, mouth, hole, pebbles, srgb, mean, look_, rock_, top_, floor_, crags_, spire, rubble, sunk_, gather, groups as groups_
WET = look_('8a5c48', '43302a', 'ab8c76', ember='4a1606')      # Black 2's: warm volcanic rock
FIRE = look_('84503e', '402a26', 'a68470', ember='5a1c08'); EMBER = look_('94503a', '46281f', 'a68470', ember='5a1c08')      # White 2's, redder beside the lava
WALL = tinted('cave_wall', '8a5c48'); STEP, NOSE = tinted('cave_floor', '8c6c5a'), tinted('cave_floor', 'c6a388'); FLOOR = 'ab8c76'
def shaded(mat, least=.06, up=0):
    """The old faces in a new surface, as dark as their old corners were."""
    def rule(land, slot, F):
        full = np.percentile([max(c[:3]) for f in F for c in f.c], 90) or 1; bm = bmesh.new(); cols = []
        for f in F:
            vs = [bm.verts.new(p + V((0, 0, up))) for p in f.p]; bm.faces.new(vs); cols += [max(least, min(1, max(c[:3])/full)) for c in f.c]
        at = len(land.m.bm.verts); land.m.add(bm, mat, smooth=False); land.m.bent.update((at + i, (None, (c, c, c))) for i, c in enumerate(cols))
    return rule
def cave(land, slot, F):
    """A way out: night in the opening, the floor before it goes on as floor."""
    hole('0c0b0d')(land, slot, [f for f in F if f.n.z < .6]); gather(land, 'floor', WET, sunk_([f for f in F if f.n.z >= .6]), FLOOR)
def out(land, slot, F): land.faces([f for f in F if f.n.z < .6], 'flat__b4c0c2'); gather(land, 'floor', WET, sunk_([f for f in F if f.n.z >= .6]), FLOOR)
def water(c): return lambda land, slot, F: land.faces([f for f in F if f.n.z > .5], 'water__' + c)
def grown(look):
    """Dripstones: those that stand on the ground become hewn spires; those that hung from a roof nobody sees are left out."""
    def rule(land, slot, F):
        G = [f for s, L in land.S.items() if re.search('yuka|gake|magu00|miz', s) for f in L if f.n.z > .6]
        for g, lo, hi in groups(F, .02):
            c = (lo + hi)/2; z = max((f.middle.z + (-(f.n.x*(c.x - f.middle.x) + f.n.y*(c.y - f.middle.y))/f.n.z) for f in G if inside(f, c.x, c.y)), default=lo.z)
            if lo.z < z + .7 and hi.z > z + .25: spire(land, look, lo, V((hi.x, hi.y, min(hi.z, z + 3))), min(z, lo.z + .5))
    return rule
def lava(land, slot, F): land.faces(F, 'lamp__4a1706')
def crust(land, slot, F):
    """Dark plates that swim on the lava, a few great ones and smaller ones in the gaps between them, which glow."""
    r = land.r; F = [f for f in F if f.n.z > .5]; done = []; big = sum(f.area for f in F); pick = lambda: r.choices(F, [f.area for f in F])[0]
    for R0, R1, many in ((1.35, 1.9, .5), (.75, 1.2, 2.5), (.38, .62, 7), (.16, .30, 9)):
        for _ in range(int(big*many)):
            f = pick(); a, b = sorted((r.random(), r.random())); k = r.randrange(1, len(f.p) - 1); q = f.p[0]*a + f.p[k]*(b - a) + f.p[k+1]*(1 - b); R = r.uniform(R0, R1)
            if any(math.hypot(q.x - x, q.y - y) < (R + S)*.97 for x, y, S in done) or not all(any(inside(g, q.x + u*R*.8, q.y + v*R*.8) for g in F) for u, v in ((1, 0), (-1, 0), (0, 1), (0, -1))): continue
            done.append((q.x, q.y, R)); n = r.randint(6, 9); a0 = r.uniform(0, 6); z = q.z; land.m.prism([(q.x + math.cos(t)*R*w, q.y + math.sin(t)*R*w) for t, w in ((a0 + 2*math.pi*(i + r.uniform(-.25, .25))/n, r.uniform(.84, 1.08)) for i in range(n))], z - .03, z + r.uniform(.02, .05), tinted('cave_top', r.choice(('3c302c', '463630', '32292a', '2b2325'))), min(.03, R*.1), axis='z')
def shore(land, slot, F):
    """The lava's edge: cooled dark rock, a thin glow only where it meets the lava."""
    shaded(tinted('cave_top', '3a2b27'), .5)(land, slot, F); L = [f for s, G in land.S.items() if re.search('magu0[01]', s) for f in G if f.n.z > .5]; bm = bmesh.new()
    for f in F:
        for a, b in zip(f.p, f.p[1:] + f.p[:1]):
            n = round((b - a).length/.5) or 1; d = (b - a).normalized(); o = V((d.y, -d.x, 0)).normalized()
            for i in range(n):
                p, q = a.lerp(b, i/n), a.lerp(b, (i + 1)/n); c = (p + q)/2 + o*.06
                if any(inside(g, c.x, c.y) for g in F) or not any(inside(g, c.x, c.y) for g in L): continue
                bm.faces.new([bm.verts.new(v + V((0, 0, .008))) for v in (p - o*.07, p, q, q - o*.07)])
    bm.normal_update(); bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.normal.z < 0]); land.m.add(bm, 'lamp__5a2009', smooth=False)
def flight(land, slot, F):
    """The long way down between two cheeks of rock; what the old corners left black stays night."""
    full = max(max(c[:3]) for f in F for c in f.c) or 1; black = [f for f in F if f.n.z > .97 and sum(max(c[:3]) for c in f.c)/len(f.c) < full*.25]; land.faces(black, 'flat__0b0a0c'); F = [f for f in F if f not in black]
    wide = lambda f: max(q := [p.x*-f.n.y + p.y*f.n.x for p in f.p]) - min(q)
    S = [f for f in F if .25 < f.n.z < .97 and wide(f) > 1.2*math.hypot(f.n.x, f.n.y) and max(abs(f.n.x), abs(f.n.y)) > .95*math.hypot(f.n.x, f.n.y)]; steps(STEP, NOSE)(land, slot, S)
    shaded(WALL, .35)(land, slot, [f for f in F if f not in S])
def well(land, slot, F):
    """Stairs that go down into the dark, stones round the three closed sides."""
    m, r = land.m, land.r; S = [f for f in F if .25 < f.n.z < .97]; steps(STEP, NOSE)(land, slot, S); land.faces([f for f in F if abs(f.n.z) < .2], 'flat__141012')
    P = [p for f in F for p in f.p]; x0, x1, y0, y1 = (g(p[i] for p in P) for i in (0, 1) for g in (min, max)); z = max(p.z for p in P); d = S[0].n
    for a, b, out in (((x0, y0), (x1, y0), (0, -1)), ((x1, y0), (x1, y1), (1, 0)), ((x1, y1), (x0, y1), (0, 1)), ((x0, y1), (x0, y0), (-1, 0))):
        if out[0]*d.x + out[1]*d.y < -.3: continue      # the side one comes from
        n = round(math.dist(a, b)/.42)
        for i in range(n + 1): t = i/n; m.ball((a[0] + (b[0] - a[0])*t + r.uniform(-.05, .05), a[1] + (b[1] - a[1])*t + r.uniform(-.05, .05), z + .02), r.uniform(.19, .28), tinted('cave_wall', r.choice(('7a5444', '6a483a', '86604e'))), (1, 1, .75), n=2, rough=.28, seed=r.randrange(99), smooth=False)
def glow(land, slot, F): relief(land, slot, F, mat='flat__ffffff', flat=True, up=.012, thick=.02, merge=18)
def rails_of_light(land, slot, F): land.faces(F, 'beam__8a8494')
RULES = [
    (r'in65_(gake01_\w+|gakeher2|mizuga[12])', rock_(WET)), (r'in81_(gake_[abcd]|mizuga[12])', rock_(FIRE)), (r'in81_(gake2_[ad]|gake_[eg])', rock_(EMBER)),
    (r'in65_iwa01', crags_(WET)), (r'in81_iwa01', crags_(FIRE)), (r'in65_gakeheri', top_(WET)), (r'in81_heri[23]?', top_(FIRE)),
    (r'in(65|81)_yuka01', floor_(WET)), (r'in(65|81)_yuka02', floor_(WET, '9a7e6a')), (r'in65_drock01', grown(WET)), (r'in(65_drock02|81_drock2)', drop),
    (r'in81_drock1', lambda l, s, F: [rubble(l, FIRE, ((lo.x + hi.x)/2, (lo.y + hi.y)/2, lo.z), max(hi.x - lo.x, .5)*.5, 1, 1.1) for g, lo, hi in groups(F)]),
    (r'in65_ana01b?', mouth(WET)), (r'in81_ana01b?', mouth(FIRE)), (r'in(65|81)_ana02', cave), (r'in(65|81)_ana02b', out), (r'in65_ana03', drop), (r'in65_dan01', shaded(tinted('cave_wall', '7a5a4a'), .3)), (r'in65_gakeishi', drop), (r'in65_syou', drop),
    (r'in(65|81)_kaidan(01)?', steps(STEP, NOSE)), (r'in65_yuka_op1', drop), (r'in65_yuka_op2', pebbles),
    (r'in(65|81)_stair', flight), (r'in(65|81)_stair02', well), (r'in65_miz3', water('2f6f92')), (r'in65_miz09', water('3f7c98')), (r'in65_light1', rails_of_light), (r'in65_(miz8|mizugiwa|suiteki[12]|hokori01)', drop),
    (r'in81_magu00', lava), (r'in81_magu01', crust), (r'in81_magu03', shore), (r'in81_(magu04|yuka0[34])', glow), (r'in81_(magu0[256]|mizugiwa|hinoko)', drop)]
