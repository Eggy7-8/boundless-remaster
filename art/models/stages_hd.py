"""The battle stages: extracted/hd/meshes/clearing.glb, street.glb ... (notes/HD.md; the old ones: convert/clearing.py, convert/stages.py).
  bash convert/blend.sh art/models/stages_hd.py [names] [--see]      (--see: also a picture from the battle's camera, pictures/draft/bs_NAME_b.png)
Free ground: round the two (SPOTS), the two pairs (x -5 to 6.5, y -1 to 8.5) and the trainer (3.1, 10.9)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stage_parts import *
ALL = {}
def stage(f): ALL[f.__name__] = f; return f
def plants(s, many=(3, 4, 3)):
    """The wood's own kinds: near, middle, far trees, bushes, ferns, tufts."""
    s.near = [tree(f'near{i}', i + 1, (6.6, 7.2, 6.1)[i], (2.2, 2.3, 2.35)[i], (1.6, 1.9, 1.35)[i], (5, 6, 5)[i]) for i in range(many[0])]; s.mid = [tree(f'mid{i}', i + 11, (6.4, 7.0, 6.0, 5.4)[i], (2.2, 2.2, 2.4, 2.0)[i], (1.4, 1.6, 1.2, 1.1)[i], (5, 6, 5, 4)[i], 1) for i in range(many[1])]; s.far = [tree(f'far{i}', i + 21, (6.2, 6.8, 5.6)[i], (2.3, 2.2, 2.5)[i], .7, (4, 5, 4)[i], 0) for i in range(many[2])]
    s.bush = [bush(f'bush{i}', i + 1) for i in range(3)]; s.fern = [fern(f'fern{i}', i + 5, (.62, .75, .5)[i]) for i in range(3)]; s.tuft = [fern(f'tuft{i}', i + 9, (.17, .13, .21)[i], (8, 9, 7)[i], 'grass_ramp', .5, .045, .11) for i in range(3)]
def ring(s, high=lambda x, y: 0, kinds=None, n=46, size=(.8, 1.5)):
    """Grass round the bare earth the two stand on."""
    for (x, y), R in SPOTS:
        for i in range(n): a = 2*math.pi*(i + s.r.random())/n; q = R*s.r.uniform(.98, 1.13); s.add(s.r.choice(kinds or s.tuft), (x + math.cos(a)*q, y + .2 + math.sin(a)*q*.94, -.01), s.r.uniform(0, 360), s.r.uniform(*size)*(1 if y < 3 else .85))
def tufts(s, high, n, x0=-15, x1=15, y0=-4.5, y1=16, kinds=None, size=(.7, 1.5), drift=.05, ok=lambda x, y: True, tint=(1, 1, 1)):
    k = 0
    for _ in range(n*4):
        x, y = s.r.uniform(x0, x1), y0 + (y1 - y0)*s.r.random()**1.25
        if wave(x, y, .30, 2) + s.r.uniform(-.25, .25) > drift and free(x, y, .1) and ok(x, y): s.add(s.r.choice(kinds or s.tuft), (x, y, high(x, y) - .012), s.r.uniform(0, 360), s.r.uniform(*size), tint=tint); k += 1
        if k >= n: break
def turf(s, high, ink=None, lift=.56, hue=(.92, 1, .66)):
    """Painted meadow: broad calm patches, light in the middle, darker below the trees."""
    def colour(x, y):
        a = wave(x, y, .16) + .5*wave(x, y, .37, 1); b = wave(x, y, .09, 4); k = lift*(.70 + .36*smooth(-.45, .45, a)); c = (k*(1 + .12*b)*hue[0], k*hue[1], k*(.96 - .12*b)*hue[2]); q = shade_of(s.feet, x, y); c = (c[0]*q*(.75 + .25*q), c[1]*q, c[2]*(q*.8 + .2*q*q + .05*(1 - q))); far = smooth(34, 95, y); c = mix(c, (.66*lift, .88*lift, .92*lift), far*.55); return ink(x, y, c) if ink else c
    return colour

@stage
def clearing():
    """A glade on the way: the wood close at both sides, in the middle a path that leads out to meadows, a cliff and the hills."""
    s = Stage('clearing', 3); plants(s); r = s.r; way = [(3.4 + 2.4*math.sin(t*3.0) - 7*t*t, 14.5 + 50*t) for t in np.linspace(0, 1, 60)]
    at = lambda y: way[min(59, max(0, round((y - 14.5)/50*59)))][0]
    def high(x, y):
        out = smooth(12, 30, math.hypot(x*.8, y - 4)); h = out*(.35*wave(x, y, .11) + .25) + 1.3*smooth(26, 60, y) - .25*smooth(3.5, 0, abs(x - at(y)))*out; h += smooth(58, 90, y)*(6.0 + 4.2*wave(x, 0, .035, 2) + 1.6*wave(x, y, .09, 3)); return h + smooth(16, 44, abs(x))*1.6 + 3.6*smooth(0, 1.2, plateau(x, y))
    def plateau(x, y): return min(y - edge(x), (x - 9)*.8, 40)      # ground above the cliff
    def edge(x): return 44 + 2.6*math.sin(x*.16) + 1.4*wave(x, 0, .3)
    gap = lambda x, y: -7.5 < x - (at(y) - 3.4)*.7 < 9.5 - .05*y
    nearby = [(-10.6, 7.5), (-9.8, 12.6), (-13.6, 10.4), (-8.8, 17.2), (-14.2, 4.0), (11.8, 7.2), (12.2, 12.4), (10.2, 16.8), (15.4, 9.6), (15.2, 3.4)]
    wood(s, s.near, nearby, high, size=(.95, 1.12)); wood(s, s.mid, rows(r, 21, 32, -33, 33, 4.4, gap) + rows(r, 5, 18, -34, -16.5, 4.6) + rows(r, 5, 18, 17.5, 34, 4.6), high); wood(s, s.mid[:2], [(-9.5, -9), (-15, -3.5), (-20, -9), (13.5, -9)], high)
    far = lambda x, y: mix((.92, .95, 1), (.62, .80, 1), smooth(35, 92, y)); wood(s, s.far, [p for p in rows(r, 35, 56, -62, 62, 5.0, lambda x, y: abs(x - at(y) - 2) < 13 - .10*y or 0 < plateau(x, y) < 1.8 or (x > 8 and -6 < plateau(x, y) <= 0))] + rows(r, 60, 92, -84, 84, 6.4, lambda x, y: wave(x, y, .06, 6) < -.12), high, far, (.85, 1.2))
    crag(s, [(x, edge(x)) for x in np.arange(9.5, 63, 2.)], lambda x, y: high(x, y - 2.4), lambda x, y: high(x, y + 1.6) + .05, step=.6, deep=1.2, turf='grass__9ccc70')
    colour = turf(s, high); s.sheet('grass', spread((-17, 17), (-110, 110), .55), spread((-7, 20), (-13, 99), .55), high, colour)
    side = s.ribbon('dirt_path', way, lambda t: 2.5 + .5*math.sin(t*9), high, lambda x, y: tuple(1.12*q*colour(x, y)[1] for q in (1, .92, .74)), up=.03)
    for L in side:
        for (a, o), (b, _) in list(zip(L, L[1:]))[:34]: terrain.lip(s, a - U*.02, b - U*.02, o, .05, .05, .08, 'grass__8cb45c', False)
    rocks = [rock(f'rock{i}', i + 1, moss='grass__9ccc70' if i != 1 else None) for i in range(3)]
    for x, y, k in ((-7.6, 13.4, .62), (-8.7, 12.6, .36), (7.7, 12.9, .5), (8.6, 14.1, .85), (-11.8, 5.4, .55), (12.9, 5.0, .7), (6.9, 17.6, .42), (-4.9, 19.5, .5)): s.add(r.choice(rocks), (x, y, high(x, y) - .08), r.uniform(0, 360), k); s.feet.append((x, y, k*1.6))
    for i in range(64):
        a = math.pi*(i + r.random())/64; x, y = .6 + math.cos(a)*r.uniform(8.9, 11.2), 3.5 + math.sin(a)*r.uniform(11.4, 14)
        if gap(x, y + 1) and abs(x - 1) < 6.5: continue
        if r.random() < .45: s.add(r.choice(s.bush), (x, y + .5, high(x, y) - .06), r.uniform(0, 360), r.uniform(.62, 1.05))
        for _ in range(3): p = (x + r.uniform(-1.3, 1.3), y - r.uniform(.2, 1.2)); s.add(r.choice(s.fern), (*p, high(*p) - .02), r.uniform(0, 360), r.uniform(.7, 1.2))
    tufts(s, high, 430, ok=lambda x, y: abs(x - at(y)) > 1.5 or y < 13); ring(s)
    F = [read(f'{REAL}/hd_flowers_{k}.glb') for k in 'abd']
    for cx, cy, n in ((-6.3, 9.6, 9), (7.4, 8.0, 8), (-7.6, 3.4, 7), (8.8, 2.2, 7), (-3.4, 16.5, 8)):
        f = r.choice(F)
        for _ in range(n): x, y = cx + r.gauss(0, .6), cy + r.gauss(0, .45); s.add(f, (x, y, high(x, y) - .01), r.uniform(0, 360), r.uniform(.8, 1.2))
    s.sky(); s.save()

def paved(s, mat, x, y, tone=(1, 1, 1), light=.56, z=0, feet=True):
    """Stone ground with broad worn patches; darker where something stands."""
    s.sheet(mat, x, y, lambda a, b: z, lambda a, b: tuple(light*q*(.90 + .16*wave(a, b, .21) + .08*wave(a, b, .6, 3))*(shade_of(s.feet, a, b) if feet else 1) for q in tone))
def hills(s, high, y0=60, y1=94, step=6.2, seed=0): wood(s, s.far, rows(s.r, y0, y1, -90, 90, step, lambda x, y: wave(x, y, .06, 6 + seed) < -.08), high, lambda x, y: mix((.92, .95, 1), (.62, .80, 1), smooth(35, 92, y)), (.85, 1.2))
def stands(s, name, keep, L):
    """A finished model at places (x, y, yaw, size); feet darken the ground."""
    p = model(name, keep); half = max(np.abs(np.concatenate([x[0] for x in p.values()])[:, :2]).max(), .3)
    for x, y, yaw, k, *z in L: s.add(p, (x, y, z[0] if z else 0), yaw, k); s.feet.append((x, y, half*k*1.35))
DOORS = dict(o52_305=('o52_260', 1, 0, 1.25), o52_304=('o52_320', 0, 0, 1.25), o53_308=('o53_259', 1, 0, 1.19), o53_309=('o53_259', 1, 0, 1.0), o54_313=('o54_259', 2, -.06, 1.19), o54_314=('o54_259', 1, 0, 1.19), o54_316=('o54_259', 1, 0, 1.19))      # their leaves are models of their own: which, and where the hinge is (scenes.json)
def homes(s, name, keep, L):
    stands(s, name, keep, L); d, x, z, y = DOORS[name]
    for a, b, yaw, k, *u in L: t = math.radians(yaw); s.add(model(d, min(1, keep*1.5)), (a + (x*math.cos(t) + y*math.sin(t))*k, b + (x*math.sin(t) - y*math.cos(t))*k, (u[0] if u else 0) + z*k), yaw, k)
def shadow_trees(s): wood(s, s.mid[:2], [(-11, -9), (-17, -3.5), (12.5, -9)], lambda x, y: 0)

@stage
def street():
    s = Stage('street', 13); plants(s, (2, 4, 3)); r = s.r; m = s.m; Z = .16; high = lambda x, y: Z + (smooth(52, 88, y)*(6.5 + 4*wave(x, 0, .035, 2)) if y > 13 else 0)
    for n, k, L in (('o52_305', .38, [(-13.2, 19.0, 8, 1.25)]), ('o53_308', .5, [(-6.6, 20.2, 4, 1.25)]), ('o52_306', .32, [(-20.6, 20.0, 10, 1.25)]), ('o53_311', .7, [(9.4, 20, -6, 1.3)]), ('o52_304', .4, [(16.6, 19.6, -8, 1.25)]), ('o53_309', .45, [(24, 21, -10, 1.25)])): (homes if n in DOORS else stands)(s, n, k, [(*q, Z) for q in L])
    for n, k, L in (('o52_306', .10, [(-18, 31, 0, 1.3), (6.5, 34, 0, 1.3)]), ('o53_308', .16, [(18, 31, 0, 1.3), (-30, 27, 8, 1.3)]), ('o52_305', .10, [(31, 27, -8, 1.3), (-8.5, 33.5, 0, 1.3)])): (homes if n in DOORS else stands)(s, n, k, [(*q, Z) for q in L])
    m.box((-60, 12.5, 0), (60, 12.86, Z + .02), 'plaster__9a9ca0', .03); s.flush(floor=0)
    for a, b in ((-34, -4.6), (5.6, 34)):
        m = s.m; m.rail((a, 14.9, Z), (b, 14.9, Z), .92, 'metal_painted__2f7f8c', gap=.24)
    s.flush(floor=0, ao=0); stands(s, 'hd_lamp', 1, [(-9.6, 13.9, 0, 1.15, Z), (8.4, 13.9, 0, 1.15, Z), (-22, 13.9, 0, 1.15, Z), (21, 13.9, 0, 1.15, Z)]); stands(s, 'hd_bench_wood', 1, [(-12.6, 14.0, 180, 1.2, Z), (12.2, 14.0, 180, 1.2, Z)]); stands(s, 'hd_post', 1, [(5.9, 13.7, 0, 1.1, Z)])
    wood(s, s.near, [(1.4, 24.5), (-14.8, 9.2), (15.4, 8.6)], high, size=(.85, .95)); wood(s, s.mid, [(-2.6, 23.4), (4.9, 26), (-10.6, 26), (12.8, 26.5), (0, 30), (-24, 26), (25.5, 28)], high); wood(s, s.far, rows(r, 38, 54, -60, 60, 5.4), high, .9); hills(s, high); shadow_trees(s)
    for x in np.arange(-33, 34, 1.5):
        if not -4.4 < x < 5.2: s.add(r.choice(s.bush), (x, 15.7, Z - .05), r.uniform(0, 360), r.uniform(.6, .78))
    paved(s, 'town_paving_b', spread((-17, 17), (-60, 60), .8), list(np.arange(-13, 12.6, .75)), (.92, .96, 1.04)); s.feet.append((0, 12.6, .1)); paved(s, 'town_paving', spread((-17, 17), (-60, 60), .8), [12.8, 13.3, 13.9, 14.6, 15.1], (.98, .98, 1), z=Z); s.sheet('grass', spread((-20, 20), (-110, 110), 1), spread((15, 34), (15, 99), 1), high, turf(s, high))
    for y in (-3.4, 11.9): s.m.box((-60, y - .22, -.05), (60, y + .22, .012), 'plaster__b8b4a8', 0)
    s.flush(ao=0); tufts(s, high, 120, -16, 16, 15.2, 17.5, drift=-1); s.sky(); s.save()

@stage
def ranch():
    s = Stage('ranch', 19); plants(s, (2, 4, 3)); r = s.r; high = lambda x, y: smooth(12, 34, y)*(.5*wave(x, y, .09) + .5) + smooth(40, 92, y)*(6.5 + 4.5*wave(x, y, .035, 2)); w, post = 'planks__9a7448', 'planks__7a5836'
    def fence(a, b):
        a, b = V((*a, 0)), V((*b, 0)); n = max(1, round((b - a).length/2.3)); m = s.m; d = (b - a).normalized(); side = V((-d.y, d.x, 0))*.10
        for i in range(n + 1):
            p = a.lerp(b, i/n); z = high(p.x, p.y); k = r.uniform(-.04, .06); m.box((p.x - .10, p.y - .10, z - .3), (p.x + .10, p.y + .10, z + 1.14 + k), post, .03); m.box((p.x - .125, p.y - .125, z + 1.12 + k), (p.x + .125, p.y + .125, z + 1.18 + k), post, .02)
            if i < n:
                q = a.lerp(b, (i + 1)/n); z2 = high(q.x, q.y)
                for h in (.42, .86): m.cyl(p - side + U*(z + h + r.uniform(-.03, .03)), q - side + U*(z2 + h + r.uniform(-.03, .03)), .065, w, 7, .01)
    for a, b in (((-40, 14.2), (-5, 14.2)), ((6.5, 14.2), (40, 14.2)), ((-11.5, -4), (-15.5, 14.2)), ((13, 1.5), (16.5, 14.2)), ((-5, 14.2), (-9, 30)), ((6.5, 14.2), (12, 30))): fence(a, b)
    s.flush(floor=0, ao=0); at = lambda L: [(x, y, a, k, high(x, y) + z) for x, y, a, k, z in L]; stands(s, 'o53_312', .5, at([(-19.5, 26, 16, 1.35, -.1)])); stands(s, 'o53_134', .6, at([(-12.2, 19.5, 28, 1.2, -.2)])); stands(s, 'hd_hay', 1, at([(-8.4, 16.8, 18, 1.15, -.03), (-6.4, 17.4, 80, 1.1, -.03), (10.6, 17.6, 140, 1.2, -.03), (12.8, 18.4, 30, 1.1, -.03), (9.0, 22, 60, 1.2, -.03), (4.5, 27, 0, 1.2, -.03), (-3, 31, 20, 1.2, -.03)])); stands(s, 'hd_cart', 1, at([(9.2, 15.6, 200, 1.25, 0)]))
    wood(s, s.near, [(-14.6, 9.0), (17.8, 9.4)], high, size=(.9, 1)); wood(s, s.mid, [(-29, 22), (-33, 27), (-26, 33), (20, 22), (25.5, 25), (31, 23), (17, 33), (-13, 36), (-34, 17), (34, 17), (-22, 38), (22, 38), (28, 33)], high); wood(s, s.far, [p for p in rows(r, 44, 60, -64, 64, 6.4) if wave(*p, .08, 3) > -.05], high, .9); hills(s, high, 64, 94, 7); shadow_trees(s)
    row = [fern('crop', 3, .55, 9, 'kusa_ramp', .45, .09, .2)]
    for y in np.arange(20, 34, 1.5):
        for x in np.arange(-1.5 - y*.12, 3.5 + y*.12, .75): s.add(row[0], (x + r.uniform(-.1, .1), y, high(x, y) - .02), r.uniform(0, 360), r.uniform(.8, 1.1))
    def ink(x, y, c): k = .55*smooth(19, 19.6, y)*smooth(34.6, 34, y)*smooth(0, .5, 3.9 + y*.12 - x)*smooth(0, .5, x + 1.9 + y*.12)*(.6 + .4*math.cos((y - 20)*2*math.pi/1.5 + math.pi)); return mix(c, (.40, .22, .12), k)
    s.sheet('grass', spread((-17, 17), (-110, 110), .55), spread((-7, 34), (-13, 99), .5), high, turf(s, high, ink, .60)); tufts(s, high, 560, y1=15, drift=.0); ring(s)
    for x in np.arange(-34, 36, .42):
        if not -4.6 < x < 6.2: s.add(r.choice(s.tuft + s.fern[2:]), (x, 14.0 + r.uniform(-.25, .25), high(x, 14) - .01), r.uniform(0, 360), r.uniform(.9, 1.5))
    F = [read(f'{REAL}/hd_flowers_{k}.glb') for k in 'abc']
    for cx, cy in ((-9.8, 11.5), (-7.2, 12.8), (-9.2, 6.5), (8.2, 12.6), (11, 12.2), (9.6, 3)):
        f = r.choice(F)
        for _ in range(9): x, y = cx + r.gauss(0, .6), cy + r.gauss(0, .4); s.add(f, (x, y, high(x, y) - .01), r.uniform(0, 360), r.uniform(.9, 1.3))
    s.sky(); s.save()

@stage
def gym():
    """The sand court behind Aspertia's school."""
    s = Stage('gym', 29); plants(s, (3, 4, 3)); r = s.r; W, B = 13.5, 17; high = lambda x, y: smooth(20, 40, y)*.6 + smooth(52, 90, y)*(7 + 4*wave(x, 0, .035, 2)) if y > B else 0
    stands(s, 'o52_307', .34, [(-8.5, 24.5, 6, 1.5)]); homes(s, 'o52_304', .3, [(10.5, 25, -8, 1.4)]); stands(s, 'hd_bench_wood', 1, [(-11.7, 12.5, 90, 1.35), (-11.7, 7, 90, 1.35), (11.7, 12.5, -90, 1.35), (11.7, 7, -90, 1.35)]); stands(s, 'hd_lamp', 1, [(-12.4, 15.8, 0, 1.2), (12.4, 15.8, 0, 1.2)])
    m = s.m; k = 'metal_painted__d8dcdc'
    for a, b in (((-W, B), (W, B)), ((-W, -4), (-W, B)), ((W, B), (W, -4))): m.rail((*a, .12), (*b, .12), .95, k, gap=.32); d = V((b[0] - a[0], b[1] - a[1], 0)); m.box((min(a[0], b[0]) - .16, min(a[1], b[1]) - .16, -.1), (max(a[0], b[0]) + .16, max(a[1], b[1]) + .16, .14), 'plaster__b0aca0', .03)
    s.flush(floor=0, ao=0); chalk = 'plaster__f4f0e2'; ln = lambda p, c=False: strip(s, chalk, p, .12, .016, .66, c); x0, x1, y0, y1 = -6.4, 6.4, -3.0, 11.4; mid = (y0 + y1)/2; ln([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], True); circle = lambda R: [(math.cos(a)*R, mid + math.sin(a)*R) for a in (2*math.pi*i/48 for i in range(48))]; ln(circle(1.8), True); ln(circle(.55), True); ln([(x0, mid), (-1.8, mid)]); ln([(1.8, mid), (x1, mid)]); ln([(-1.8, mid), (-.55, mid)]); ln([(.55, mid), (1.8, mid)])
    for x in np.arange(-30, 31, 1.35): s.add(r.choice(s.bush), (x, B + 1.1 + r.uniform(-.2, .2), -.06), r.uniform(0, 360), r.uniform(.72, .95))
    wood(s, s.near, [(-17.2, 13), (-17, 6.5), (17.2, 12.5), (17.4, 6), (1.5, 24), (-2.6, 21.6), (5, 21.8)], high, size=(.88, 1)); wood(s, s.mid, rows(r, 28, 36, -36, 36, 4.8) + [(-22, 18), (22, 18), (-24, 11), (24, 11), (17.5, 20.5), (-17, 21)], high); wood(s, s.far, rows(r, 41, 54, -60, 60, 5.6), high, .9); hills(s, high); shadow_trees(s)
    def sand(x, y): k = .56*(.88 + .22*smooth(-.4, .5, wave(x, y, .2) + .4*wave(x, y, .55, 2)))*shade_of(s.feet, x, y); return (k, k*.90, k*.72)
    s.sheet('sand', list(np.linspace(-W, W, 55)), list(np.linspace(-13, B, 60)), lambda x, y: 0, sand); s.sheet('grass', spread((-20, 20), (-110, 110), 1), spread((B, 40), (B, 99), 1), high, turf(s, high))
    for a, b in ((-60, -W), (W, 60)): s.sheet('grass', list(np.linspace(a, b, 40)), list(np.linspace(-13, B, 30)), lambda x, y: 0, turf(s, high))
    pebble = rock('pebble', 4, 'plaster__c0a878', 2, lumps=1)
    for _ in range(90):
        x, y = r.uniform(-13, 13), r.uniform(-4.5, 16)
        if free(x, y, .1): s.add(pebble, (x, y, -.01), r.uniform(0, 360), r.uniform(.025, .07), light=.75)
    s.sky(); s.save()

def cavern(s, mat, wall, tone, deep_tone, W=21, B=19, H=12, open_=0):
    """Rock all round: floor, sides, back (with a gap open_ wide in the middle), roof."""
    def floor(x, y): e = max(abs(x)/W, (y - 4)/(B - 4)); return .10*wave(x, y, .5) * smooth(.55, .8, e) + smooth(.72, 1.15, e)*(1.3 + .8*wave(x, y, .3, 3))*(1 if abs(x) > open_ or y < B - 6 else .15)
    def ink(x, y): q = .92 + .30*wave(x, y, .18) + .12*wave(x, y, .5, 2); m = smooth(12, 44, y); g = max(.38, 1 - (math.hypot(x/24, (y - 5)/26))**1.8*.6)*shade_of(s.feet, x, y); return mix(tuple(t*q*g for t in tone), deep_tone, m*.8)
    s.sheet(mat, spread((-14, 14), (-34, 34), .5), spread((-5, 17), (-14, 50), .5), floor, ink); low = lambda x, y: floor(x, y) - .6
    k = lambda x, y, z, c: tuple(t*c*(1 - .5*smooth(4, H, z)) for t in wall)
    for a in (-1, 1): line = [(a*(W + 3), -14), (a*(W + 1), -4), (a*W, 5), (a*(W - 2), 12), (a*(W - 6), B - 1), (a*max(open_, .01), B + 1)]; crag(s, line if a < 0 else line[::-1], low, lambda x, y: H + .5, 'rock_grey', .75, 2.4, 2.6, .10, 1, k, seed=3 + a)
    roof(s, 'rock_grey', list(np.arange(-32, 33, 1.6)), list(np.arange(-14, 52, 1.6)), lambda x, y: H - 1.4*smooth(6, 24, abs(x)) + 1.6*wave(x, y, .16) + .9*wave(x, y, .45, 2), lambda x, y: tuple(t*.42*(1 + .5*wave(x, y, .4, 2)) for t in wall)); return floor
def grotto(name, seed, mats, tones, mouth, way, hang=40):
    """A closed cave of hewn blocks: the hall, a mouth (x, half as wide, high) in its back wall, behind it a passage along way (x, y) to where light falls in.
    tones: floor, rock, far, light, as they are mixed into the pictures. Returns the stage, the ground's height, the roof's, and the rock's ink."""
    s = Stage(name, seed); r = s.r; floor_, rock_, far_, light_ = tones; mx, mw, mh = mouth; ex, ey = way[-1]; mid = lambda y: float(np.interp(y, [p[1] for p in way], [p[0] for p in way]))
    def H(x, y): return 8.0 - 1.3*smooth(5, 15, y) - 1.5*smooth(15, 20, y) - .9*smooth(5, 13, abs(x))*smooth(24, 18, y) - .3*smooth(21, 30, y)      # the roof comes down towards the back
    def rise(x, y): return max(smooth(8.4, 13, abs(x))*smooth(22, 17, y), smooth(mw - .3, mw + 1.2, abs(x - mid(y)))*smooth(17.5, 20.5, y))
    def high(x, y): e = rise(x, y); return .8*e + .16*wave(x, y, .5)*smooth(.02, .4, e) + .05*wave(x, y, .7, 2)*smooth(8, 12, math.hypot(x*.8, y - 4))
    def glow(x, y, z): return math.exp(-((x - ex)/3.2)**2 - ((y - ey)/8)**2 - (max(0, z)/4.5)**2)
    def ink(x, y, z):
        d = smooth(10, 27, y); k = (1 - .40*smooth(2.6, 7, z))*(.58 + .42*smooth(-.1, 1.3, z))*(1 - .40*smooth(8, 15, abs(x))*smooth(13, 4, y)); g = glow(x, y, z); return tuple(min(1, q*k*(1 - .35*d) + .8*g*l) for q, l in zip(mix(rock_, far_, d), light_))
    def ground(x, y):
        q = .93 + .22*wave(x, y, .17) + .08*wave(x, y, .45, 2); g = max(.30, 1 - math.hypot((x - .6)/17, (y - 4)/19)**2*.62)*shade_of(s.feet, x, y); d = smooth(13, 36, y); return tuple(min(1, a*q*g*(1 - .2*d) + .9*glow(x, y, 0)*l) for a, l in zip(mix(floor_, far_, d*.75), light_))
    west = [(-14.5, -6), (-13.8, 3), (-13, 10), (-11.3, 16), (-7.6, 19.6), (mx - mw - 1.2, 20.6)]; east = [(mx + mw + 1.5, 20.7), (max(10.4, mx + mw + 2.3), 18.6), (12, 14.6), (13.4, 8), (14, 2), (14.5, -6)]; left = [(x - mw - 1.3, y) for x, y in way]; right = [(x + mw + 1.3, y) for x, y in way][::-1]
    dark = lambda x, y, z: tuple(.20*q for q in ink(x, y, z))
    def behind(L, k): at, far = along(L); return [tuple((p - o*k)[:2]) for p, d, o in (at(far*i/24) for i in range(25))]
    w, e, l_, r_ = (behind(L, 1.0) for L in (west, east, left, right)); curtain(s, 'cave_wall', [(0, -22), (-15, -18), *w, *l_, (ex, ey + 5), *r_, *e, (15, -18), (0, -22)], -1.5, 13, dark)
    roof(s, 'cave_top', list(np.arange(-26, 30, 1.5)), list(np.arange(-26, 56, 1.5)), lambda x, y: H(x, y) + 1.0, lambda x, y: tuple(.30*q for q in ink(x, y, 7)))
    lean = lambda z: .8*smooth(2.6, 6.5, z) + .35*smooth(1.2, 0, z); top = lambda x, y: H(x, y) + .2
    for L in (west, east): rocks_up(s, L, lambda x, y: 0, top, mats, (2.1, 3.7), (1.7, 3.5), lean=lean)
    for L in (left, right): rocks_up(s, L, lambda x, y: 0, top, mats, (1.8, 3.0), (1.4, 2.6), lean=lambda z: 1.1*smooth(1.8, 5, z), rough=.55)
    u = mx - mw - 1.4
    while u < mx + mw + 1.4: q = r.uniform(1.6, 2.4); chunk(s.m, r, (u + q/2, 20.3 + r.uniform(-.25, .25), mh + 1.0 + .5*abs(u + q/2 - mx)/-mw + r.uniform(-.1, .2)), (q*1.35, 2.4, 2.1), r.choice(mats), r.uniform(-10, 10), r.uniform(-8, 8), (u + q/2 - mx)/mw*9); u += q      # the lintel
    for a, b, k in ((mx, 20.2, 1), (ex, ey + .6, .95)):      # its corners: an arch, no door
        for q in (-1, 1): chunk(s.m, r, (a + q*mw*.98*k, b, mh*k - .25), (2.3, 2.2, 1.7), r.choice(mats), r.uniform(-8, 8), 0, q*r.uniform(36, 46), cuts=6)
    for y in np.arange(4, ey + 3, 2.1):      # the roof, block beside block
        A, B = (-14, 14) if y < 20 else (mid(y) - mw - 1.5, mid(y) + mw + 1.5); x = A + r.random()
        while x < B: q = r.uniform(2.0, 3.4); chunk(s.m, r, (x + q/2, y + r.uniform(-.5, .5), H(x + q/2, y) + .75 + r.uniform(-.25, .35)), (q*1.3, 3.0, r.uniform(1.3, 2.0)), r.choice(mats), r.uniform(-25, 25), r.uniform(-9, 9), r.uniform(-9, 9), cuts=7); x += q
    for _ in range(hang):      # dripstone in groups, never over the two
        x, y = r.uniform(-11, 11), r.uniform(12.5, 19.5)
        if wave(x, y, .33, 7) > -.05:
            for k in range(r.choice((1, 2, 3))): a = (x + r.uniform(-.7, .7)*k, y + r.uniform(-.5, .5)*k); h = r.uniform(.5, 1.5)*(1 if k else 1.25); drip(s.m, r, (*a, H(*a) + .1), h + .25, .13 + .13*h, r.choice(mats), True)
    return s, high, H, ink, ground
def boulders(s, L, high, mats, edge=.035):
    """Fallen blocks at places (x, y, size)."""
    for x, y, k in L: chunk(s.m, s.r, (x, y, high(x, y) + k*.26), (k*s.r.uniform(1.0, 1.35), k*s.r.uniform(.85, 1.1), k*s.r.uniform(.72, .95)), s.r.choice(mats), s.r.uniform(0, 360), s.r.uniform(-12, 12), s.r.uniform(-12, 12), edge=min(edge, k*.06)); s.feet.append((x, y, k*1.15))
def grit(s, high, mats, n, x1=13, y1=17, big=.13, light=1):
    """Chips on the ground: few, in groups, none where the two stand."""
    kinds = []
    for i in range(5): m = Model(f'chip{i}'); chunk(m, s.r, (0, 0, .28), (1.3, 1, .7), mats[i % len(mats)], edge=.07, cuts=5); kinds.append(part(m, floor=0))
    for _ in range(n):
        x, y = s.r.uniform(-x1, x1), s.r.uniform(-4, y1)
        for _ in range(s.r.choice((1, 1, 2, 3))):
            if free(x, y, .2): s.add(s.r.choice(kinds), (x, y, high(x, y) - .01), s.r.uniform(0, 360), s.r.uniform(.03, big)*s.r.uniform(.5, 1), light=light)
            x += s.r.uniform(-.5, .5); y += s.r.uniform(-.4, .4)
def dusk_end(s, x, y, c, wide=2.6, tall=3.0):
    """Where the passage ends: soft light, brightest low in the middle, nothing one could look into."""
    n = 14; X, Z = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, n)); P = np.column_stack([x + X.ravel()*wide*1.4, np.full(n*n, y), Z.ravel()*tall*1.5 - .2]); k = np.clip(1.0 - .95*np.hypot(X*1.15, (Z - .22)*1.35).ravel()**1.1, .10, 1); i = np.arange(n*n).reshape(n, n); a, b, c_, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel(); s.S.setdefault('HD_lamp__' + c, []).append((P, np.tile((0., -1, 0), (n*n, 1)), np.zeros((n*n, 2)), np.column_stack([k, k, k, np.zeros(n*n)]), np.stack([a, b, c_, a, c_, d], 1).ravel()))
def closed(s): bad = shut(s); assert not bad, f'{s.name}: {len(bad)} looks meet nothing, such as {bad[:3]}'

@stage
def cave():
    """A hall of big grey-violet blocks; at the back a passage into blue dusk, where light falls in."""
    mats = ['cave_wall', 'cave_wall__e6e2e4', 'cave_wall__d2d4de', 'cave_wall__f4ead8']; s, high, H, ink, ground = grotto('cave', 53, mats, ((.66, .60, .58), (.60, .62, .76), (.09, .25, .44), (.34, .56, .68)), (6.4, 2.3, 3.7), [(6.4, 20), (7.3, 25), (8.9, 31), (10.6, 37), (12.0, 42)]); r = s.r
    boulders(s, [(-9.6, 13.6, 1.5), (-8.2, 12.9, .7), (-11, 8.6, 1.2), (-10.3, 7.7, .5), (9.9, 13.2, 1.3), (11.4, 9.6, 1.6), (10.5, 8.6, .6), (-11.6, 2.6, 1.5), (11.9, 3.0, 1.3), (-4.6, 18.3, .9), (-5.6, 17.6, .5), (2.9, 18.6, .8), (9.3, 21.5, .6), (5.6, 27, .7), (10.4, 30.5, .8)], high, mats)
    for x, y, h, k in ((-7.0, 16.4, 2.3, .62), (-7.9, 15.5, 1.1, .42), (-10.9, 11.6, 1.8, .58), (-1.9, 18.6, 1.5, .45), (-1.1, 18.1, .7, .28), (10.9, 11.9, 2.1, .60), (11.7, 11.2, .9, .36), (3.3, 17.6, .8, .30), (-12.1, 5.6, 1.5, .55), (12.6, 5.6, 1.6, .5), (6.0, 24, .9, .3), (9.9, 27, 1.3, .36)): drip(s.m, r, (x, y, high(x, y) - .12), h, k, r.choice(mats)); s.feet.append((x, y, k*2.4))
    drip(s.m, r, (-4.4, 18.9, -.1), 3.0, .70, mats[1], tip=.34); drip(s.m, r, (-4.4, 18.9, H(-4.4, 18.9) + .2), 3.0, .62, mats[1], True, tip=.40); s.feet.append((-4.4, 18.9, 1.5))      # grown together: a pillar
    s.flush(ink, floor=0, reach=1.1)
    for i, (x, y, k) in enumerate(((-7.0, 13.9, .66), (8.7, 12.5, .58), (9.6, 24.5, .7))):
        m = Model(f'gem{i}'); q = random.Random(i + 2)
        for j in range(5): a = q.uniform(0, 6.28); w = q.uniform(.15, .5) if j else .06; h = q.uniform(.5, 1)*(1.45 if not j else 1); R = .13*h**.5; m.lathe([(R*.8, -.15), (R, .06), (R*.9, h*.72), (0, h)], (0, 0, 0), ('lamp__3f9fae', 'lamp__4a86b8', 'lamp__3f9fae')[i], 6, smooth=False, M=Matrix.Translation((math.cos(a)*.2*min(j, 1), math.sin(a)*.2*min(j, 1), 0)) @ Matrix.Rotation(w, 4, V((-math.sin(a), math.cos(a), 0))))
        p = part(m, floor=0); [x_[3].__setitem__((slice(None), slice(0, 3)), x_[3][:, :3]*(.35 + .65*np.clip(x_[1] @ np.array((-.5, -.4, .77)), 0, 1))[:, None]) for x_ in p.values()]; s.add(p, (x, y, high(x, y) - .02), i*70, k)
    grit(s, high, mats, 46, light=.62); s.sheet('cave_floor', spread((-14, 14), (-26, 30), .5), spread((-5, 22), (-24, 50), .5), high, ground); dusk_end(s, 12.3, 44.5, '86b2c6'); closed(s); s.save()

@stage
def cave_red():
    """Inside Reversal Mountain: warm dark rock, a few splits in the ground with embers deep in them."""
    mats = ['cave_wall', 'cave_wall__ecd8cc', 'cave_wall__d8c8c6', 'cave_wall__f6dcc0']; s, high, H, ink, ground = grotto('cave_red', 88, mats, ((.50, .315, .235), (.60, .35, .27), (.20, .085, .10), (.50, .20, .09)), (4.9, 2.9, 3.4), [(4.9, 20), (5.4, 25), (6.9, 31), (9.0, 36), (10.6, 41)], 30); r = s.r
    boulders(s, [(-9.9, 12.2, 1.9), (-8.3, 12.9, .8), (-8.9, 11.0, .5), (-11.6, 6.4, 1.3), (10.6, 12.6, 1.8), (9.2, 13.4, .7), (11.9, 7.2, 1.4), (-11.9, 1.6, 1.3), (12.1, 1.4, 1.6), (-3.2, 18.4, 1.3), (-1.9, 18.0, .6), (1.3, 18.9, .7), (-6.8, 16.6, 1.0), (7.9, 22.5, .8), (3.6, 26, .7), (8.9, 30, .9)], high, mats)
    for x, y, h, k in ((-7.9, 15.0, 1.5, .62), (-5.0, 18.4, 2.0, .6), (10.9, 10.4, 1.3, .5), (8.6, 17.0, 1.7, .5), (-12.2, 9.2, 1.7, .6), (12.6, 4.4, 1.2, .5)): drip(s.m, r, (x, y, high(x, y) - .12), h, k, r.choice(mats), tip=.14); s.feet.append((x, y, k*2.4))
    s.flush(ink, floor=0, reach=1.1); cracks = [([(-9.4, 9.6), (-8.0, 10.3), (-6.9, 10.1), (-5.6, 11.4), (-4.4, 11.6)], .13), ([(-6.9, 10.1), (-6.5, 9.0), (-5.9, 8.5)], .07), ([(7.2, 9.9), (8.3, 10.5), (9.0, 11.8), (10.2, 12.0)], .11), ([(-2.6, 15.6), (-1.2, 14.9), (.4, 15.6), (1.5, 15.2)], .10), ([(7.4, 3.6), (8.6, 4.3), (9.6, 4.2), (10.9, 5.3)], .10), ([(-9.9, 3.0), (-8.9, 2.6), (-8.2, 3.1)], .07), ([(5.3, 21.5), (4.6, 24), (5.9, 26.5), (6.1, 29)], .16)]
    def warm(x, y):      # the ground beside a split takes a little of its colour
        c = ground(x, y); d = min(math.hypot(x - a, y - b) for L, _ in lines for a, b in L); g = .10*math.exp(-(d/.55)**2); return (min(1, c[0] + g), c[1] + g*.30, c[2] + g*.08)
    lines = [([tuple(V(a).lerp(V(b), i/4)) for a, b in zip(L, L[1:]) for i in range(5)], w) for L, w in cracks]
    for L, w in cracks: crack(s, L, high, 'lamp__74290c', 1.5*w)
    grit(s, high, [f'{q.partition("__")[0]}__c09a84' for q in mats], 52, light=.62); s.sheet('cave_floor', spread((-14, 14), (-26, 30), .4), spread((-5, 22), (-24, 50), .4), high, warm); slide(s, 'cave_floor', .37, .55); dusk_end(s, 10.8, 43.5, '9a4a30', 2.8, 2.8); closed(s); s.save()

@stage
def volcano():
    """Dry land at the foot of Reversal Mountain: red soil, low ledges, cliffs in layers on both sides, the mountain behind."""
    s = Stage('volcano', 31); r = s.r; rock_ = ['cave_wall__b0694e', 'cave_wall__a25c44', 'cave_wall__be7c5c', 'cave_wall__92503e']; ash = ['cave_wall__8c8684', 'cave_wall__7c7676', 'cave_wall__9c948e']
    Lx = lambda y: float(np.interp(y, [4, 9, 14, 21, 32, 50], [-30, -19, -11.6, -9.6, -12.5, -26])); Rx = lambda y: float(np.interp(y, [2, 8, 13, 19, 30, 48], [30, 19.5, 13.2, 11.0, 14.5, 30])); way = [(-2.6 + 2.0*math.sin(t*3.2) + 3.4*t, 15 + 44*t) for t in np.linspace(0, 1, 50)]; at = lambda y: way[min(49, max(0, round((y - 15)/44*49)))][0]
    def ledge(x, y): return min(y - 15.2 - 1.2*math.sin(x*.35 + 1), x + 9.5, 2.6 - x - .2*(y - 15))      # a low step in the plain
    def mountain(x, y):
        """An old cone with a broken rim, worn into steps."""
        d = math.hypot(x - 17, (y - 88)*1.35); a = math.atan2(y - 88, x - 17); h = 26*max(0, 1 - d/62)**1.5*(1 + .09*math.sin(a*7 + 1) + .07*math.sin(a*13)) + .9*wave(x, y, .10, 5); rim = 17.4 + 1.6*wave(x, 0, .22, 6) + 2.2*math.exp(-((x - 11)/2.6)**2) - 2.6*math.exp(-((x - 19.5)/3.2)**2) + 1.0*math.exp(-((x - 27)/3)**2); h = min(h, rim); far = 8.5*max(0, 1 - math.hypot(x + 46, (y - 90)*1.3)/38)**.8 + 5.5*max(0, 1 - math.hypot(x - 84, (y - 90)*1.3)/34)**.8; h = max(h, far); q = 2.7; k = h/q + .22*wave(x, y, .07, 9); f = k - math.floor(k); return q*(math.floor(k) + .22*f + .78*smooth(.58, .84, f))*smooth(44, 58, y)
    def high(x, y):
        h = .10*wave(x, y, .30)*smooth(6, 11, math.hypot(x*.8, y - 4)) + .5*smooth(20, 44, y) + .50*smooth(0, .25, ledge(x, y)); return h + 4.3*smooth(1.0, 2.0, Lx(y) - x) + 3.2*smooth(1.0, 2.0, x - Rx(y))
    def strata(edge, sign, layers, y0, y1):
        """A cliff in layers, each set back from the one below, its slabs longer than high."""
        z = -.25
        for i, h in enumerate(layers):
            L = [(edge(y) + sign*(.15 + .55*i), y) for y in np.arange(y0, y1, 1.0)]; L = L if sign < 0 else L[::-1]; p_, far = along(L); u = -r.random()*2
            while u < far: w = r.uniform(2.0, 4.6); p, d, o = p_(u + w/2); q = p + o*r.uniform(-.18, .30); chunk(s.m, r, (q.x, q.y, z + h/2 + (.5 if q.y > 30 else 0)), (w*1.18, 2.6, h*1.20), rock_[(i + r.choice((0, 0, 1))) % 4], math.degrees(math.atan2(d.y, d.x)) + r.uniform(-7, 7), r.uniform(-3, 3), r.uniform(-2, 2), cuts=7, edge=.05, low=.72, high=.92); u += w
            z += h
    strata(Lx, -1, (1.5, .8, 1.3, .95), 5, 42); strata(Rx, 1, (1.1, 1.3, .9), 3, 40)
    x = -9.3
    while x < 2.2: w = r.uniform(1.0, 2.2); y = 15.1 + 1.2*math.sin((x + w/2)*.35 + 1); chunk(s.m, r, (x + w/2, y + .35, .22), (w*1.2, 1.0, .68), r.choice(rock_[:3]), math.degrees(math.atan(.42*math.cos((x + w/2)*.35 + 1))) + r.uniform(-6, 6), cuts=6, edge=.035, low=.74, high=.94); x += w
    boulders(s, [(-8.9, 11.9, 1.5), (-7.6, 12.6, .6), (-10.6, 8.4, .9), (10.4, 11.2, 1.3), (9.3, 11.9, .55), (11.9, 6.8, 1.0), (4.2, 18.4, .9), (5.1, 17.9, .45), (-5.2, 20.5, .8), (7.6, 24, 1.2), (-10.9, 2.2, .7), (11.4, 1.6, .8)], high, ash); boulders(s, [(-9.9, 12.9, 1.1), (11.3, 12.4, 1.0), (-7.9, 9.3, .35), (8.6, 8.9, .4), (-6, 27, 1.1), (8.8, 29, 1.4)], high, rock_)
    boulders(s, [(-10.5, -9.5, 5.5), (-15.5, -6, 6), (12.5, -9, 5)], lambda x, y: 0, rock_)      # behind the camera: their shadows lie in front
    haze = lambda y: smooth(26, 95, y)*.62; air = (.50, .45, .52); s.flush(lambda x, y, z: mix((1, 1, 1), air, haze(y)*.8), floor=0, reach=1.0)
    def soil(x, y):
        k = .92 + .24*wave(x, y, .15) + .10*wave(x, y, .42, 2); c = mix((.66, .50, .78), (.53, .40, .66), smooth(-.25, .35, wave(x, y, .10, 4))); q = shade_of(s.feet, x, y); return mix(tuple(a*k*q for a in c), air, haze(y))
    s.sheet('dirt_path', spread((-20, 20), (-110, 110), .42), spread((-7, 24), (-14, 60), .42), high, soil)
    s.ribbon('dirt_path', way, lambda t: 2.3 + .5*math.sin(t*11), high, lambda x, y: tuple(.78*q for q in soil(x, y)), up=.03)
    def face(x, y): h = mountain(x, y); k = (.80, 1.08, .92, 1.16, .84)[int(h/2.7 + 9) % 5] + .10*wave(x, y, .12, 8); return mix(tuple(k*q for q in (.66, .29, .18)), air, haze(y))
    s.sheet('cave_top', list(np.arange(-112, 113, 1.5)), list(np.arange(44, 99.5, 1.0)), lambda x, y: mountain(x, y) - .2 + .6*smooth(44, 47, y), face); hewn(s, 'cave_top')
    grit(s, high, [rock_[0], ash[0], rock_[2]], 60, y1=20, big=.15); s.tuft = [fern(f'tuft{i}', i + 9, (.24, .17, .32)[i], (9, 8, 10)[i], 'leaf_flat__c8a860', .34, .035, .13) for i in range(3)]; straw = (1, .96, .86)
    for x, y, n in ((-8.3, 10.9, 7), (-10.2, 7.3, 6), (8.3, 10.6, 6), (10.9, 9.4, 7), (-6.3, 14.4, 5), (3.6, 17.4, 6), (-7.2, 3.2, 5), (8.0, 3.6, 5), (-6.6, 5.4, 3), (6.2, 13.6, 4), (-9, .2, 4), (10, -.4, 4), (0, 16.9, 4), (-2.8, 20, 5)):
        for _ in range(n): p = (x + r.gauss(0, .42), y + r.gauss(0, .30)); free(*p) and s.add(r.choice(s.tuft), (*p, high(*p) - .015), r.uniform(0, 360), r.uniform(.7, 1.5), tint=straw)
    for (x, y), R in SPOTS:
        for i in range(9): a = r.uniform(0, 6.28); s.add(r.choice(s.tuft), (x + math.cos(a)*R*1.08, y + math.sin(a)*R*1.05, -.01), r.uniform(0, 360), r.uniform(.5, .9), tint=straw)
    dry = [read(f'{REAL}/hd_dry_{k}.glb') for k in 'abc']
    for x, y, k in ((-9.4, 10.3, 1.9), (-8.5, 9.9, .9), (-6.9, 13.9, 1.1), (9.9, 9.6, 1.7), (-11.9, 5.0, 1.5), (12.9, 4.0, 1.9), (12.1, 4.6, .9), (-3.7, 17.3, 1.2), (6.2, 21, 1.5), (-7.4, 24, 1.4)): s.add(r.choice(dry), (x, y, high(x, y) - .02), r.uniform(0, 360), k)
    s.sky(); s.save()

@stage
def water():
    s = Stage('water', 97); plants(s, (2, 4, 3)); r = s.r
    def land(x, y): n = .9*wave(x, y, .16) + .4*wave(x, y, .5, 2); a = -(x + 12.2 + .10*y) + n*1.6; b = min(x - 14.6 + .05*y, (y - 9)*.6) + n*1.6; return max(a, b) if y < 34 else -3
    high = lambda x, y: -.9 + smooth(-3, 1.4, land(x, y))*1.02 + smooth(1.5, 8, land(x, y))*1.4
    ss = lambda x, y: (lambda k: (k, k*.90, k*.72))(.56*(.62 + .38*smooth(-.10, .16, high(x, y)))*shade_of(s.feet, x, y)); green = lambda x, y: high(x, y) - (0 if land(x, y) > 3.2 + .8*wave(x, y, .7) else .5) + .03
    wood(s, s.near, [(-17.6, 12.5), (-19.5, 7.0), (21.5, 17)], high, size=(.85, 1)); wood(s, s.mid, [(-21, 17.5), (-24.5, 12), (-26, 20), (-22, 25), (25.5, 20), (24, 25), (29, 16), (30, 24), (-30, 16), (-29, 28)], high)
    s.sheet('sand', list(np.arange(-46, -7, .7)), list(np.arange(-13, 34, .8)), high, ss); s.sheet('sand', list(np.arange(11, 46, .7)), list(np.arange(5, 34, .8)), high, ss); T = turf(s, high); s.sheet('grass', list(np.arange(-46, -10, .7)), list(np.arange(-13, 34, .8)), green, T); s.sheet('grass', list(np.arange(14, 46, .7)), list(np.arange(5, 34, .8)), green, T); s.sheet('water__2f74b0', spread((-20, 20), (-130, 130), 4), spread((-13, 40), (-13, 99), 4), lambda x, y: 0, lambda x, y: mix((.86, .95, .98), (1, 1, 1), smooth(10, 80, y)))
    for i, (cx, cy, w, h) in enumerate(((-52, 70, 17, 7.5), (-30, 80, 13, 5), (32, 76, 15, 6.5), (58, 68, 17, 8), (-14, 88, 9, 3), (12, 90, 7, 2.4))):
        top = lambda x, y: -1 + (h + 1)*max(0, 1 - ((x - cx)/w)**2 - ((y - cy)/(w*.55))**2)**.55*(1 + .35*wave(x, y, .16, i)); g = lambda x, y: tuple(.56*q for q in mix((.80, .80, .72), mix((.64, .86, .58), (.60, .84, .88), .55), smooth(.6, 1.6, top(x, y)))); s.sheet('grass', list(np.linspace(cx - w, cx + w, 26)), list(np.linspace(cy - w*.55, cy + w*.55, 14)), top, g); crag(s, [(cx + math.cos(a)*w*.93, cy + math.sin(a)*w*.51) for a in np.linspace(math.pi, 2*math.pi, 22)], lambda x, y: -.6, lambda x, y: top(cx + (x - cx)*.80, cy + (y - cy)*.80), 'rock_grey__b8c4d0', 1, 1.2, 2.4, .2, .72, seed=20 + i)
        wood(s, s.far, [p for p in rows(r, cy - w*.4, cy + w*.3, cx - w*.8, cx + w*.8, 4.4) if top(*p) > 1.2], top, (.66, .84, 1), (.55, .8))
    stones = [rock(f'stone{i}', i + 1, 'rock_grey', lumps=4) for i in range(3)]; foam = 'plaster__d4ecf4'
    for x, y, k in ((-9.4, 13.2, 1.35), (-7.0, 15.2, .8), (-12.0, 7.0, 1.2), (11.4, 15.6, 1.5), (14.2, 17.4, 1.1), (8.6, 19, .85), (-10.8, 2.6, .7), (12.8, 8.6, .8), (-5.2, 22, .9)):
        s.add(r.choice(stones), (x, y, -.12*k), r.uniform(0, 360), k, k*1.25)
        for q in (1.38, 1.62): strip(s, foam, [(x + math.cos(a)*k*q*(1 + .10*math.sin(3*a + x)), y + math.sin(a)*k*q*.86*(1 + .10*math.sin(2*a + y))) for a in (2*math.pi*i/26 for i in range(26))], .075 if q < 1.5 else .04, .012, .62, True)
    for a, sx in ((-1, -12.2), (1, 14.6)):
        for off, w in ((-.5, .16), (-1.25, .09), (-2.1, .05)):
            line = []
            for y in np.arange(-6 if a < 0 else 10, 32, .7): line.append((next((x for x in (np.arange(-20, -6, .1)[::-1] if a < 0 else np.arange(9, 24, .1)) if land(x, y) > off), sx), y))
            line = [(sum(p[0] for p in line[max(0, i-1):i+2])/len(line[max(0, i-1):i+2]), q[1]) for i, q in enumerate(line)]; strip(s, foam, line, w, .010, .66)
    for x, y in ((-14.6, 10.8), (-16.4, 15.4), (-15, 5), (18.6, 14.8), (20, 20), (-17.6, 3)):
        for _ in range(4): p = (x + r.gauss(0, .6), y + r.gauss(0, .5)); s.add(r.choice(s.fern), (*p, high(*p) - .02), r.uniform(0, 360), r.uniform(.9, 1.4))
    s.sky(); s.save()

@stage
def desert():
    s = Stage('desert', 113); r = s.r; plants(s, (0, 0, 0)); ridge = lambda q: 1 - abs(((q/ (2*math.pi)) % 1)*2 - 1)
    def high(x, y): a = smooth(15, 26, y); b = smooth(28, 50, y); side = smooth(13, 28, abs(x)); return a*(1.3 + 1.2*math.sin(x*.13 + .5 + .06*y) + .8*wave(x, y, .09)) + b*(1.6 + 2.6*math.sin(x*.075 + 2 + y*.03) + 1.2*wave(x, y, .06, 3)) + side*(.9 + .9*wave(x, y, .13, 5)) + .035*math.sin((y + .35*x + 1.2*wave(x, y, .2))*2.6)*smooth(9, 14, math.hypot(x, y - 4))
    def ink(x, y): k = .54*(.84 + .26*smooth(-.4, .5, wave(x, y, .13) + .4*wave(x, y, .4, 2)))*shade_of(s.feet, x, y); m = smooth(30, 95, y); return mix((k*1.0, k*.86, k*.64), (.50, .44, .40), m*.6)
    stands(s, 'o5_37', 1, [(-10.6, 14.2, 22, 1.15, -.45), (11.4, 15.8, -18, 1.2, -.55)]); stands(s, 'o5_36', 1, [(-4.4, 15.6, 22, 1.5, -.05), (4.6, 16.4, -15, 1.4, -.05), (8.4, 13.4, 40, 1.3, -.04)]); m = s.m; st, sd = 'plaster__cfa768', 'plaster__b48c52'
    def pillar(x, y, h, broken=True, tilt=0):
        M = Matrix.Translation((x, y, high(x, y) - .3)) @ Matrix.Rotation(tilt, 4, 'Y'); m.box((-.62, -.62, 0), (.62, .62, .5), sd, .06, M=M); m.lathe([(.50, .5), (.50, .62), (.40, .72)] + [(.40 - .012*i, .72 + (h - .72)*i/6) for i in range(1, 7)], (0, 0, 0), st, 14, M=M)
        if not broken: m.box((-.58, -.58, h), (.58, .58, h + .34), sd, .05, M=M)
        else: m.ball((.05, 0, h), .37, st, (1, 1, .5), 2, .5, int(x*3), M=M)
    for p in ((-13.6, 12.2, 3.6, False), (-15.2, 16.8, 2.4), (14.2, 12.4, 2.9, True, .10), (16, 17.4, 4.0, False), (-17.8, 8.6, 1.7, True, -.14), (9.2, 21, 3.3), (-8.4, 22, 3.8, False)): pillar(*p); s.feet.append((p[0], p[1], 1.6))
    m.cyl((-9.8, 11.2, .22), (-7.2, 12.0, .25), .36, st, 14, .04); s.feet.append((-8.5, 11.6, 1.5)); s.flush(floor=0)
    def mesa(cx, cy, w, h, i):
        ring_ = [(cx + math.cos(a)*w*(1 + .16*math.sin(3*a + i)), cy + math.sin(a)*w*.6) for a in np.linspace(math.pi*.95, math.pi*2.05, 26)]; crag(s, ring_, lambda x, y: high(x, y) - 1, lambda x, y: high(cx, cy) + h, 'cliff_rock__f0c890', 1, 1.8, 3, .14, .62, lambda x, y, z, c: tuple(c*q for q in mix((1, .86, .74), (.86, .84, .88), smooth(35, 90, y))), seed=30 + i); s.sheet('sand', list(np.linspace(cx - w*.9, cx + w*.9, 14)), list(np.linspace(cy - w*.5, cy + w*.5, 9)), lambda x, y: high(cx, cy) + h - .15 - (40 if ((x - cx)/w)**2 + ((y - cy)/(w*.6))**2 > .46 else 0), ink)
    for i, a in enumerate(((-46, 70, 13, 8.5), (-25, 86, 10, 6), (30, 78, 12, 7.5), (56, 70, 14, 10), (8, 92, 8, 4.5), (-33, 40, 7, 4.6), (36, 42, 8, 5.4))): mesa(*a, i)
    s.sheet('sand', spread((-20, 20), (-110, 110), .42), spread((-7, 30), (-13, 99), .42), high, ink); stones = [rock(f'stone{i}', i + 1, 'rock_grey__e8b878') for i in range(3)]
    for x, y, k in ((-7.4, 10.6, .3), (7.6, 9.4, .34), (-9.6, 5.2, .4), (10.6, 4.4, .5), (-12.4, 9, .8), (13.2, 8.4, .7), (5.6, 14.6, .3), (-5.8, 18, .6)): s.add(r.choice(stones), (x, y, high(x, y) - .05), r.uniform(0, 360), k)
    for _ in range(70):
        x, y = r.uniform(-13, 13), r.uniform(-4, 15)
        if free(x, y, .1): s.add(stones[1], (x, y, high(x, y) - .012), r.uniform(0, 360), r.uniform(.02, .06))
    dry = fern('dry', 4, .5, 11, 'grass_ramp', .3, .035, .22)
    for x, y in ((-11.2, 11), (-5.6, 14.6), (8.2, 12.6), (12, 15), (-9, 7.2), (9.8, 6.6), (-6.4, 2.4), (6.9, 1.6)):
        for _ in range(4): p = (x + r.gauss(0, .4), y + r.gauss(0, .3)); s.add(dry, (*p, high(*p) - .02), r.uniform(0, 360), r.uniform(.7, 1.3), tint=(1, .80, .52))
    s.sky(); s.save()

@stage
def harbour():
    s = Stage('harbour', 61); plants(s, (0, 3, 3)); r = s.r; E = 13.8
    for n, k, Q in (('o54_41', .7, [(-13.4, 10.8, 78, 1.45), (-14.6, 11.4, 84, 1.45, 2.6)]), ('o54_42', .7, [(-17.4, 7.4, 70, 1.45), (13.8, 11.4, -76, 1.45), (17.4, 9.0, -60, 1.45)]), ('hd_quay_rail', 1, [(x, E - .55, 0, 1.3) for x in (-9.6, -6.2, 6.6, 10)]), ('hd_lamp_quay', 1, [(-8, E - 1.6, 0, 1.15), (8.4, E - 1.6, 0, 1.15), (-21, E - 1.6, 0, 1.15), (21.5, E - 1.6, 0, 1.15)]), ('hd_barrier', 1, [(-10.9, 8.2, 60, 1.4), (11.2, 7.6, -50, 1.4)])): stands(s, n, k, Q)
    Y = -.8
    for n, k, Q in (('o54_398', .6, [(-24, 40, 0, 1.9), (26, 42, 15, 2.0)]), ('o54_397', .5, [(-15.5, 38.5, 0, 1.5), (17.5, 39.5, 90, 1.45)]), ('o54_313', .3, [(-32, 43, 12, 1.8), (6, 46, 0, 1.6)]), ('o54_314', .4, [(33.5, 44, -10, 1.8), (-6, 45, 0, 1.6)]), ('o54_316', .3, [(-41, 47, 14, 1.8), (43, 48, -14, 1.8)])): (homes if n in DOORS else stands)(s, n, k, [(*q, Y) for q in Q])
    m = s.m
    def crane(x, y, yaw, c, k=1.0):
        M = Matrix.Translation((x, y, Y)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Scale(k, 4); g = 'metal_painted__5a6470'; q = dict(M=M)
        for a in (-2.2, 2.2):
            for b in (-1.6, 1.6): m.box((a - .22, b - .22, 0), (a + .22, b + .22, 7.2), c, .04, **q); m.box((a - .4, b - .5, 0), (a + .4, b + .5, .45), g, .05, **q)
            m.box((a - .15, -1.6, 3.2), (a + .15, 1.6, 3.5), c, .03, **q); m.cyl((a, -1.6, .5), (a, 1.6, 3.2), .09, c, 6, **q); m.cyl((a, -1.6, 3.5), (a, 1.6, 7), .09, c, 6, **q)
        m.box((-2.6, -2, 7.1), (2.6, 2, 7.6), c, .05, **q); m.box((-.9, -1.1, 7.6), (1.3, 1.1, 9.2), 'metal_painted__d8dcdc', .06, **q); m.box((-1.0, -.8, 8.3), (-.88, .8, 9.0), 'glass', .01, **q)
        for b in (-.7, .7): m.cyl((-9.5, b, 8.0), (6, b, 8.0), .14, c, 6, **q); m.cyl((-9.5, b, 9.1), (3, b, 9.6), .10, c, 6, **q); [m.cyl((-9.5 + i*1.55, b, 8.0 if i % 2 else 9.1 + .04*i), (-7.95 + i*1.55, b, 9.1 + .04*i if i % 2 else 8.0), .06, c, 5, 0, **q) for i in range(8)]
        m.box((4.4, -1, 7.2), (6.2, 1, 8.2), g, .06, **q); m.cyl((-7.6, 0, 8), (-7.6, 0, 3.4), .035, g, 5, 0, **q); m.box((-7.95, -.3, 3), (-7.25, .3, 3.5), 'metal_painted__e8b030', .04, **q); m.cyl((.2, 0, 9.2), (.2, 0, 11.4), .12, c, 6, **q); m.cyl((.2, 0, 11.3), (-9, 0, 9.2), .03, g, 5, 0, **q); m.cyl((.2, 0, 11.3), (5.6, 0, 8.2), .03, g, 5, 0, **q)
    crane(-9.5, 36, -18, 'metal_painted__c4543c', 1.15); crane(11, 37.5, 200, 'metal_painted__3f74a8', 1.2); s.flush(ao=0)
    m = s.m; m.box((-70, E - .5, -.6), (70, E + .15, .14), 'plaster__a4a6a8', .05); m.box((-70, E - .15, -3), (70, E + .05, -.4), 'stone_wall__c0ccd8', .02); m.box((-90, 33, -3), (90, 60, Y), 'plaster__a4a6a8', .05)
    for x in np.arange(-34, 35, 4.0): m.cyl((x, E + .22, -1.4), (x, E + .22, -.15), .30, 'flat__26282c', 10, .06)
    for a, b in ((-40, -23), (23, 40)): m.rail((a, E - .1, .12), (b, E - .1, .12), .95, 'metal_painted__7c8c9c', gap=.4)
    b0 = 'metal_painted__385878'      # a barge at the far quay
    m.prism([(-6, -1.7), (5.2, -1.7), (7.4, .6), (-6.4, .6)], 28, 31.6, b0, .1); m.box((-6.4, 27.8, .55), (7.3, 31.8, .75), 'metal_painted__c8ccd0', .05); m.box((-5.6, 28.6, .7), (-3, 31, 2.6), 'metal_painted__e4e4dc', .08); m.box((-5.3, 28.56, 1.7), (-3.3, 28.62, 2.2), 'glass', 0)
    for i, c in enumerate(('b85a44', '4a7a9a', '9a9a58')): m.box((-2 + i*2.5, 28.8, .7), (.2 + i*2.5, 30.8, 2.1), 'metal_painted__' + c, .05)
    s.flush(ao=0); high = lambda x, y: Y - 1 + smooth(52, 90, y)*(9 + 4*wave(x, 0, .04, 2)); wood(s, s.far, rows(r, 64, 92, -86, 86, 6), high, (.62, .76, .92), (.85, 1.2)); s.sheet('grass', list(np.arange(-110, 111, 5)), list(np.arange(52, 99, 3)), high, turf(s, high))
    paved(s, 'plaster__c4c8cc', spread((-17, 17), (-70, 70), .8), list(np.arange(-13, E - .3, .7)), (.94, .98, 1.04), .62); s.sheet('water__2c5f88', list(np.arange(-90, 91, 6)), list(np.arange(E, 35, 3)), lambda x, y: -2, lambda x, y: (.9, .95, 1))
    for x in np.arange(-32, 33, 4): s.m.box((x - .02, -13, -.02), (x + .02, E - .5, .006), 'flat__5c6066', 0)
    for y in np.arange(-11, E - 1, 4): s.m.box((-60, y - .02, -.02), (60, y + .02, .006), 'flat__5c6066', 0)
    s.m.box((-60, 11.7, -.02), (60, 11.95, .010), 'plaster__b89838', 0); s.flush(ao=0); s.sky(); s.save()

@stage
def club():
    """Roxie's cellar: stage, drums, amplifiers, brick."""
    s = Stage('club', 71); r = s.r; m = s.m; br, pl, dk = 'brick__9c78ae', 'planks__94769e', 'metal_painted__2c2834'; Y0, Y1, Z = 13.4, 18.4, .95
    m.box((-26, 18.5, 0), (26, 19, 9), br, 0); [m.box((a*17.5 - .25, -13, 0), (a*17.5 + .25, 18.5, 9), br, 0) for a in (-1, 1)]; m.box((-26, -13, 0), (26, -12.6, 9), br, 0)
    for x in (-15.2, -10.2, 10.2, 15.2): m.box((x - .55, 17.5, 0), (x + .55, 18.6, 9), br, .05); m.box((x - .7, 17.35, 0), (x + .7, 18.6, .5), 'stone_wall__a094b4', .05); m.box((x - .7, 17.35, 7.2), (x + .7, 18.6, 7.6), 'stone_wall__a094b4', .05)
    m.box((-8.6, Y0, 0), (8.6, Y1 + .2, Z - .08), dk, .04); m.box((-8.75, Y0 - .15, Z - .1), (8.75, Y1 + .2, Z), pl, .03); m.box((-8.6, Y0 - .06, .2), (8.6, Y0, .32), 'lamp__a050c8', .01)
    for i in range(12): m.box((-8.2 + i*1.4, Y0 - .05, .42), (-7.2 + i*1.4, Y0 + .02, .74), 'metal_painted__443c50', .02)
    for x in (-7.4, 7.4): [m.box((x - .7, Y0 - 1.2 + i*.38, 0), (x + .7, Y0 - .1, .24*(i + 1)), pl, .03) for i in range(3)]
    def amp(x, y, z, w=1.5, h=1.15):
        m.box((x - w/2, y - .4, z), (x + w/2, y + .4, z + h), 'metal_painted__585064', .05); m.box((x - w/2 + .08, y - .43, z + .08), (x + w/2 - .08, y - .38, z + h - .3), 'flat__4c4654', .02); m.box((x - w/2 + .08, y - .43, z + h - .25), (x + w/2 - .08, y - .38, z + h - .07), 'metal_painted__9c8450', .015)
        for q in (-w*.23, w*.23): m.lathe([(.29, 0), (.31, .03), (.24, .05), (.08, .0), (0, .02)], (0, 0, 0), 'flat__6c6478', 18, M=Matrix.Translation((x + q, y - .43, z + .44)) @ Matrix.Rotation(math.pi/2, 4, 'X'))
        for i in range(5): m.cyl((x - .4 + i*.2, y - .42, z + h - .16), (x - .4 + i*.2, y - .47, z + h - .16), .03, 'metal_painted__e0d8c8', 8, 0)
    for a in (-1, 1): [amp(a*6.9, 17, Z + i*1.17, 1.8) for i in range(3)]; [amp(a*4.8, 17.2, Z + i*1.17) for i in range(2)]; amp(a*10.2, 15.2, 0, 2.0, 1.5); amp(a*10.2, 15.2, 1.52, 2.0, 1.5)
    red, chrome, skin = 'metal_painted__8c4cb0', 'metal_painted__d8d8e0', 'plaster__e8e0d4'; m.box((-2.2, 15.6, Z), (2.2, 18.2, Z + .3), dk, .04); D = Z + .3
    m.cyl((0, 16.1, D + .62), (0, 16.9, D + .62), .60, red, 26, .02); m.cyl((0, 16.06, D + .62), (0, 16.1, D + .62), .56, skin, 26, .01); m.lathe([(.14, 0), (.30, .01), (.34, .02)], (0, 0, 0), red, 20, M=Matrix.Translation((0, 16.05, D + .62)) @ Matrix.Rotation(math.pi/2, 4, 'X'))
    for x, y, z, R, h in ((-.42, 16.5, 1.32, .30, .3), (.42, 16.5, 1.32, .32, .32), (-1.15, 16.6, .62, .36, .22), (1.2, 16.7, .30, .44, .62)): m.lathe([(R, 0), (R, h), (R*.95, h + .02), (0, h + .02)], (x, y, D + z), red, 20); m.lathe([(R + .02, h - .05), (R + .02, h + .03), (R*.9, h + .035)], (x, y, D + z), chrome, 20); m.cyl((x, y, D), (x, y, D + z), .03, chrome, 8, 0)
    for x, y, z, R in ((-1.6, 16.4, 1.9, .48), (1.65, 16.5, 2.0, .52), (-1.95, 17, 1.35, .36)): m.cyl((x, y, D), (x, y, D + z), .025, chrome, 8, 0); m.lathe([(0, .05), (.1, .04), (R, 0), (R, -.012), (0, .02)], (0, 0, 0), 'metal_painted__d8b048', 22, M=Matrix.Translation((x, y, D + z)) @ Matrix.Rotation(.2, 4, 'X'))
    for x in (-2.6, .1, 2.8): m.lathe([(.26, 0), (.26, .03), (.03, .06), (.025, 1.5)], (x, 14.2, Z), dk, 12); m.cyl((x, 14.2, Z + 1.45), (x, 13.95, Z + 1.62), .02, chrome, 8, 0); m.ball((x, 13.9, Z + 1.65), .075, 'metal_painted__a8a8b4', n=2)
    c = 'plaster__7c3c94'; m.box((-3.4, 18.32, 3.3), (3.4, 18.46, 7.1), c, .03); m.box((-3.55, 18.3, 7.0), (3.55, 18.5, 7.2), 'planks__4c3a54', .03); ko = 'plaster__b088d0'      # the banner with the round poison Pokemon's outline, as in the Gym
    M = Matrix.Translation((0, 18.31, 5.2)) @ Matrix.Rotation(math.pi/2, 4, 'X'); m.lathe([(1.25, 0), (1.25, .03), (0, .03)], (0, 0, 0), ko, 30, M=M); [m.lathe([(.26, 0), (.26, .04), (0, .04)], (math.cos(a)*1.3, math.sin(a)*1.3, 0), ko, 14, M=M) for a in (2*math.pi*i/8 for i in range(8))]; [m.lathe([(.20, .03), (.20, .06), (0, .06)], (x, .3, 0), c, 14, M=M) for x in (-.45, .45)]; m.prism([(-.6, 4.75), (.6, 4.75), (.38, 4.45), (-.38, 4.45)], 18.24, 18.3, c, .01)
    for a in (-1, 1): m.box((a*5.9 - .8, 18.34, 3.9), (a*5.9 + .8, 18.46, 6.9), 'plaster__3f4c84', .03); m.prism([(a*5.9 - .1, 6.5), (a*5.9 + .42, 6.5), (a*5.9 + .08, 5.6), (a*5.9 + .40, 5.6), (a*5.9 - .3, 4.2), (a*5.9 - .06, 5.2), (a*5.9 - .4, 5.2)], 18.28, 18.35, 'plaster__d8c050', .015)
    for y, z in ((13.6, 7.3), (9.5, 8.0)):
        for q, h in ((-.2, 0), (.2, 0), (0, .36)): m.cyl((-17, y + q, z + h), (17, y + q, z + h), .045, 'metal_painted__9c98a8', 7, 0)
        for i in range(48): x = -17 + i*.72; m.cyl((x, y - .2 if i % 2 else y + .2, z), (x + .36, y, z + .36), .022, 'metal_painted__9c98a8', 5, 0)
        for i, col in enumerate(('f070c0', '70a0ff', 'ffd070', '80f0d0', 'c080ff', 'ff8060')): x = -8 + i*3.2; m.lathe([(.12, 0), (.16, .06), (.21, .34), (.18, .36)], (0, 0, 0), dk, 14, M=Matrix.Translation((x, y - .1, z - .12)) @ Matrix.Rotation(math.radians(150), 4, 'X')); m.lathe([(.18, .33), (0, .34)], (0, 0, 0), 'lamp__' + col, 14, M=Matrix.Translation((x, y - .1, z - .12)) @ Matrix.Rotation(math.radians(150), 4, 'X'))
    for x, y in ((-13.2, 13.5), (13.4, 13.2), (-14.4, 8), (14.6, 7.2)): m.lathe([(.32, 0), (.32, .04), (.05, .08), (.05, 1.0), (.55, 1.03), (.58, 1.07), (.55, 1.11), (0, 1.11)], (x, y, 0), 'metal_painted__5c4a68', 18); [m.lathe([(.05, 0), (.06, .16), (.05, .17)], (x + q, y + .1, 1.11), 'glass', 8) for q in (-.2, .15)]
    for x, y in ((-12.2, 12.9), (12.3, 12.6), (-13.2, 7.2), (13.4, 8.2)): m.lathe([(.22, 0), (.05, .06), (.05, .66), (.24, .7), (.26, .76), (.2, .8), (0, .8)], (x, y, 0), 'metal_painted__a04070', 16)
    s.flush(floor=0, reach=.7); s.feet += [(-10.2, 15, 2), (10.2, 15, 2), *((x, 13, 1.4) for x in range(-8, 9)), (-13, 13.2, 1.2), (13.2, 13, 1.2)]
    s.sheet('planks__b498b4', list(np.linspace(-20, 20, 60)), list(np.linspace(-13, 18.5, 50)), lambda x, y: 0, lambda x, y: tuple(q*.62*(.9 + .2*wave(x, y, .3))*shade_of(s.feet, x, y) for q in (.96, .90, 1.1))); roof(s, 'plaster__3c3444', [-26, 0, 26], [-13, 3, 19], lambda x, y: 9, lambda x, y: (.5, .5, .5)); s.save()

@stage
def room():
    s = Stage('room', 83); m = s.m; B, W, H = 16.5, 20, 6.2; pap, wd, dk = 'plaster__d8ccb0', 'planks__a07850', 'planks__805a3a'
    def side(M, L):
        m.box((-L, 0, 0), (L, .3, H + 1), pap, 0, M=M); m.box((-L, -.06, 0), (L, .02, 1.5), wd, 0, M=M); m.box((-L, -.12, 1.46), (L, .02, 1.62), dk, .02, M=M); m.box((-L, -.12, 0), (L, .02, .26), dk, .025, M=M); m.box((-L, -.22, H - .3), (L, .02, H), dk, .04, M=M)
        for i in range(int(L*2/1.1)): x = -L + .55 + i*1.1; m.box((x - .42, -.085, .38), (x + .42, -.05, 1.34), 'planks__b08a60', .02, M=M)
    side(Matrix.Translation((0, B, 0)), W); side(Matrix.Translation((-W, 2, 0)) @ Matrix.Rotation(math.pi/2, 4, 'Z'), 15); side(Matrix.Translation((W, 2, 0)) @ Matrix.Rotation(-math.pi/2, 4, 'Z'), 15); side(Matrix.Translation((0, -13, 0)) @ Matrix.Rotation(math.pi, 4, 'Z'), W)
    for x in (-16, -8.4, 8.4, 16): m.box((x - .28, B - .34, 0), (x + .28, B, H), dk, .05); m.box((x - .38, B - .44, 0), (x + .38, B, .4), dk, .04); m.box((x - .38, B - .44, H - .65), (x + .38, B, H - .28), dk, .04)
    for x in (-12.2, 0, 12.2):
        w, h = 3.0, 2.7; m.box((x - w/2 - .16, B - .13, 2.0 - .16), (x + w/2 + .16, B + .01, 2 + h + .16), dk, .03); m.box((x - w/2, B - .15, 2), (x + w/2, B - .12, 2 + h), 'lamp__a8d4ec', 0); [m.box((x + q - .04, B - .19, 2), (x + q + .04, B - .11, 2 + h), dk, .015) for q in (-w/6, w/6)]; m.box((x - w/2, B - .19, 3.7), (x + w/2, B - .11, 3.78), dk, .015); m.box((x - w/2 - .3, B - .34, 1.74), (x + w/2 + .3, B - .05, 1.86), dk, .025); m.cyl((x - w/2 - .6, B - .28, 2 + h + .3), (x + w/2 + .6, B - .28, 2 + h + .3), .05, 'metal_painted__c8a850', 10)
        for a in (-1, 1):      # curtains, in folds
            b = bmesh.new(); n = 22; Q = [[b.verts.new((x + a*(w/2 + .55 - t/n*(.95 - .25*abs(z - .35))), B - .26 - .07*math.sin(t*1.5), 1.5 + z*(h + .82))) for t in range(n + 1)] for z in (0, .2, .35, .6, 1)]
            [b.faces.new((p[i], p[i+1], q[i+1], q[i]) if a < 0 else (p[i+1], p[i], q[i], q[i+1])) for p, q in zip(Q, Q[1:]) for i in range(n)]; b.normal_update(); [f.normal_flip() for f in list(b.faces) if f.normal.y > .0]; m.add(b, 'plaster__5c86a8')
    s.flush(floor=0, reach=.7); [stands(s, n, 1, L) for n, L in (('i67_11', [(-11.4, 15.5, 0, 1.45), (-14.0, 15.5, 0, 1.45)]), ('i67_12', [(11.2, 15.5, 0, 1.45), (13.9, 15.5, 0, 1.45)]), ('i67_19', [(-6.9, 15.2, 15, 1.45), (6.9, 15.2, -20, 1.45), (-18.4, 14.8, 0, 1.6), (18.4, 14.8, 0, 1.6)]), ('i67_33', [(-17.6, 8, 0, 1.6), (17.6, 8, 0, 1.6)]), ('i67_5', [(-15.6, 11.6, 0, 1.2), (15.6, 11.6, 0, 1.2)]))]
    s.feet += [(x, 16.6, 1.6) for x in range(-20, 21)]; s.sheet('planks__b88c60', list(np.linspace(-W, W, 60)), list(np.linspace(-13, B, 46)), lambda x, y: 0, lambda x, y: (.80*(.92 + .16*wave(x, y, .25))*shade_of(s.feet, x, y),)*3); mid = 3.8; m = s.m      # a big calm carpet that holds both
    for a, z, c in ((0, .010, '7c5a4c'), (.35, .014, 'd0b890'), (.6, .018, 'a87c64')): m.prism([(x*(8.6 - a), mid + y*(7.0 - a)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], -.02, z, 'plaster__' + c, .004, axis='z')
    s.flush(ao=0); roof(s, 'plaster__e8dcc4', [-20, 0, 20], [-13, 2, B], lambda x, y: H, lambda x, y: (.72, .70, .66)); m = s.m
    for y in np.arange(-10, 17, 3.6): m.box((-W, y - .18, H - .34), (W, y + .18, H + .02), dk, .04)
    s.flush(ao=0); s.save()

@stage
def fairground():
    s = Stage('fairground', 127); plants(s, (1, 3, 3)); r = s.r; high = lambda x, y: 0
    stands(s, 'o35_129', .55, [(-15, 44, 14, 1.35)]); stands(s, 'o35_130', .5, [(14, 40, -10, 1.3)]); stands(s, 'o35_425', .6, [(30, 33, -22, 1.4)]); stands(s, 'o35_149', .5, [(-33, 32, 18, 1.4)]); stands(s, 'o35_147', .7, [(1.5, 33, 0, 1.5)]); stands(s, 'o35_131', .6, [(-12, 14.6, 0, 1.0), (12.4, 14.6, 0, 1.0), (-19, 18.5, 0, 1), (19.5, 18.5, 0, 1)]); stands(s, 'hd_lamp_fair', 1, [(-8.6, 15.0, 0, 1.0), (8.8, 15.0, 0, 1.0), (-15.6, 21.5, 0, 1), (15.8, 21.5, 0, 1)]); stands(s, 'hd_bench_blue', 1, [(-14.6, 10, 80, 1.3), (14.8, 9.6, -80, 1.3)])
    m = s.m
    def block(x, y, w, d, h, c, seed):      # a house of the town behind the park: corner posts, floors, windows set in rows
        q = random.Random(seed); W = 'plaster__' + c; dark = 'plaster__6c7484'; m.box((x - w/2, y - d/2, 0), (x + w/2, y + d/2, h), W, .08); n, k = max(2, round(w/1.7)), max(2, round(h/1.9)); m.box((x - w/2 - .15, y - d/2 - .15, h - .1), (x + w/2 + .15, y + d/2 + .15, h + .45), dark, .06); m.box((x - w/4, y - d/4, h), (x + w/6, y + d/4, h + 1.3), dark, .06); g = w/n
        for i in range(k): z = .8 + (h - 1)*i/k; m.box((x - w/2 - .07, y - d/2 - .07, z - .32), (x + w/2 + .07, y - d/2, z - .16), dark, .02); [m.box((x - w/2 + g*(j + .18), y - d/2 - .02, z), (x - w/2 + g*(j + .82), y - d/2 + .05, z + (h - 1)/k*.62), 'window', 0) for j in range(n)]
    for i, a in enumerate(((-52, 58, 9, 8, 15), (-41, 62, 8, 8, 21), (-30, 60, 10, 8, 12), (-4, 64, 8, 8, 17), (6, 66, 9, 8, 12), (18, 62, 8, 8, 19), (30, 58, 10, 8, 13), (42, 62, 9, 8, 22), (54, 58, 9, 8, 14), (-64, 66, 10, 8, 18), (66, 66, 10, 8, 19))): block(*a, ('a8b4c8', 'c4b8a8', '94a8b8', 'b4a8b8')[i % 4], i)
    s.flush(ao=0); m = s.m
    for a, b in ((-34, -5.2), (5.6, 34)): m.rail((a, 23.4, 0), (b, 23.4, 0), 1.0, 'metal_painted__5870a0', gap=.35)
    s.flush(ao=0); [s.add(r.choice(s.bush), (x, 24.6, -.05), r.uniform(0, 360), r.uniform(.8, 1)) for x in np.arange(-34, 35, 1.7) if not -4.6 < x < 5]; wood(s, s.mid, [(-22, 27), (-8, 28), (8.4, 28), (22, 27), (-27, 24), (27, 25), (-37, 26), (37, 27), (-3, 40), (6, 46), (-25, 50), (24, 50)], high, size=(.75, .95)); wood(s, s.far, rows(r, 50, 55, -56, 56, 5), high, .85); shadow_trees(s)
    paved(s, 'town_paving', spread((-17, 17), (-70, 70), .8), list(np.arange(-13, 24.4, .75)), (.90, .92, 1.06)); s.sheet('grass', list(np.arange(-90, 91, 4)), list(np.arange(24, 98, 3)), high, turf(s, high)); mid = 3.8
    for R, w, c in ((8.4, .34, 'b87c7c'), (7.7, .12, 'd8c8a0'), (3.2, .16, 'd8c8a0')): strip(s, 'plaster__' + c, [(math.cos(a)*R + .2, mid + math.sin(a)*R*.95) for a in (2*math.pi*i/72 for i in range(72))], w, .012, .6, True)
    s.sky(); s.save()

@stage
def lostlorn():
    """The old wood: high dark trees all round, moss, fallen leaves, shafts of light."""
    s = Stage('lostlorn', 137); plants(s, (3, 4, 2)); r = s.r; high = lambda x, y: smooth(9, 16, math.hypot(x, y - 4))*(.35*wave(x, y, .2) + .22) + smooth(30, 46, y)*2.5
    dim = lambda x, y: mix((.72, .80, .72), (.36, .50, .52), smooth(12, 38, y)); near = [(-9.2, 11.4), (-7.0, 16.2), (-11.6, 6.4), (-13.4, 14.4), (9.8, 10.8), (8.2, 16.4), (12.2, 5.6), (14, 13.6), (2.0, 19.4), (-2.6, 21)]; wood(s, s.near, near, high, dim, (1.05, 1.28)); wood(s, s.mid, rows(r, 23, 37, -34, 34, 4.8) + rows(r, 4, 20, -30, -16.5, 5) + rows(r, 4, 20, 17, 30, 5), high, dim, (1.05, 1.35)); wood(s, s.far, rows(r, 41, 46, -44, 44, 5.2), high, (.30, .44, .48), (1.3, 1.6)); shadow_trees(s)
    m = s.m
    for x, y, k in ((-6.6, 12.4, 1), (7.2, 12.0, 1.15), (-9.2, 3.4, 1.2)):      # stumps
        z = high(x, y); m.lathe([(.62*k, -.1), (.50*k, .12*k), (.42*k, .4*k), (.42*k, .72*k)], (x, y, z), 'bark__a88868', 14); m.lathe([(.42*k, .72*k), (.36*k, .74*k), (0, .73*k)], (x, y, z), 'planks__d0b088', 14); [m.tube([V((x, y, z)) + V((math.cos(a), math.sin(a), 0))*q*k + U*h*k for q, h in ((.35, .3), (.6, .1), (.95, -.06))], [.16*k, .12*k, .04*k], 'bark__a88868', 7) for a in (i*1.05 + x for i in range(6))]; s.feet.append((x, y, 1.4*k))
    m.cyl((9.4, 8.2, .32), (12.8, 9.8, .42), .36, 'bark__a88868', 12, .04); s.feet.append((11, 9, 1.9)); s.flush(floor=0); rocks = [rock(f'rock{i}', i + 1, moss='grass__6c9a4c') for i in range(3)]
    for x, y, k in ((-8.4, 9.4, .6), (6.0, 14.4, .7), (-5.2, 14.8, .45), (10.4, 13.6, .9), (-12, 9.6, .8), (8.6, 4.2, .4)): s.add(r.choice(rocks), (x, y, high(x, y) - .06), r.uniform(0, 360), k, light=.8); s.feet.append((x, y, k*1.6))
    cap = Model('cap'); cap.lathe([(.035, 0), (.03, .16), (.04, .2)], (0, 0, 0), 'plaster__d8ccb0', 8); cap.lathe([(.05, .17), (.15, .18), (.13, .25), (.07, .30), (0, .31)], (0, 0, 0), 'plaster__b0563c', 12); cap = part(cap, floor=0)
    for x, y in ((-6.0, 11.6), (7.6, 11.0), (-8.6, 4.4), (9.8, 7.4), (5.4, 13.8)): [s.add(cap, (x + r.gauss(0, .3), y + r.gauss(0, .25), high(x, y) - .02), 0, r.uniform(.7, 1.6)) for _ in range(5)]
    for i in range(80):
        a = math.pi*(i + r.random())/80; x, y = .6 + math.cos(a)*r.uniform(8.0, 10.6), 3.5 + math.sin(a)*r.uniform(9.6, 13.4)
        if r.random() < .4: s.add(r.choice(s.bush), (x, y + .6, high(x, y) - .06), r.uniform(0, 360), r.uniform(.6, 1), light=.68)
        [s.add(r.choice(s.fern), (x + r.uniform(-1.2, 1.2), y - r.uniform(.2, 1.4), high(x, y) - .04), r.uniform(0, 360), r.uniform(.8, 1.4), light=.72) for _ in range(3)]
    s.sheet('grass', spread((-17, 17), (-70, 70), .5), spread((-7, 20), (-13, 98), .5), high, turf(s, high, lift=.40, hue=(.92, .92, .62))); b = []
    for i, c in enumerate(('8a6a34', '9c5c30', '6c7434', 'a8843c')):
        q = Model(f'leaf{i}'); x = bmesh.new(); v = [x.verts.new(p) for p in ((-.10, 0, .012), (0, -.05, .03), (.12, 0, .010), (0, .05, .028))]; x.faces.new(v); q.add(x, 'flat__' + c); b.append(part(q, ao=0))
    for _ in range(1500):
        x, y = r.uniform(-12, 12), r.uniform(-4.6, 14)
        if wave(x, y, .35, 7) + r.uniform(-.3, .3) > .0: s.add(r.choice(b), (x, y, high(x, y) + .004), r.uniform(0, 360), r.uniform(.6, 1.2), light=.7)
    tufts(s, high, 330, tint=(.62, .70, .60)); ring(s)
    for x, y, w in ((-6.0, 13.5, 1.7), (-.4, 17.5, 2.0), (6.2, 14.6, 1.7)): s.S.setdefault('stage_lostlorn_beam', []).append((np.array([(x - w, y, .1), (x + w, y, .1), (x + w - 2.6, y + 3.5, 13.5), (x - w - 2.6, y + 3.5, 13.5)]), np.tile((0., -1, 0), (4, 1)), np.array([(0, 1), (1, 1), (1, 0), (0, 0)], float), np.array([(.78, .82, .68, 1)]*4), np.array([0, 1, 2, 0, 2, 3])))      # the old one's own slot: see-through
    s.sky(); s.save()

@stage
def bridge():
    """Driftveil's drawbridge: a deck of steel high over the bay."""
    s = Stage('bridge', 149); plants(s, (0, 0, 3)); r = s.r; m = s.m; red, dk, grey = 'metal_painted__a8483c', 'metal_painted__5c6470', 'metal_painted__98a4b0'; E = 14.4
    for y in (E, -11):
        m.box((-80, y - .55, -.9), (80, y + .45, -.12), red, .04); m.box((-80, y - .45, -.1), (80, y + .35, .30), 'plaster__a8acb0', .05)
    m.rail((-52, E, .3), (52, E, .3), 1.0, grey, gap=.5, posts=4)
    for i in range(-6, 6):      # the truss behind the railing, open enough to see the bay
        x = i*9.6 + 4.8; h = 7.4; y = E + 1.0; m.box((x - .24, y - .24, -1.4), (x + .24, y + .24, h), red, .05); m.box((x - .42, y - .42, .2), (x + .42, y + .42, .9), dk, .05); m.box((x - .5, y - .4, h - .4), (x + .5, y + .4, h + .35), dk, .05)
        for a in (0, 1): m.cyl((x + a*9.6, y, .6), (x + 4.8, y, h - .15), .13, red, 8, .02)
        [m.cyl((x - .27, y - .27, z), (x - .27, y - .33, z), .05, dk, 6, 0) for z in (1.4, 2.4, 3.4, 4.4, 5.4)]
    y = E + 1.0; m.box((-60, y - .26, 7.2), (60, y + .26, 7.7), red, .05); m.box((-60, y - .3, -.2), (60, y + .3, .35), red, .05)
    for x in (-27, 27):      # towers of the lift
        for a in (-1.8, 1.8): m.box((x + a - .5, y + 1, -12), (x + a + .5, y + 2.4, 17), 'plaster__b0b4b8', .08)
        for z in (3, 8, 13, 16.4): m.box((x - 2.2, y + 1.1, z), (x + 2.2, y + 2.3, z + .8), red, .06)
        m.box((x - 3, y + .6, 17), (x + 3, y + 2.8, 18), dk, .08); [m.lathe([(1.0, -.1), (1.05, 0), (1.0, .1), (0, .1)], (0, 0, 0), grey, 20, M=Matrix.Translation((x + a, y + .9, 18.4)) @ Matrix.Rotation(math.pi/2, 4, 'X')) for a in (-1.6, 1.6)]
    s.flush(ao=0); stands(s, 'hd_lamp_road', 1, [(-19, E - .2, 180, 1.6, .28), (-9.2, E - .2, 180, 1.6, .28), (9.8, E - .2, 180, 1.6, .28), (19.4, E - .2, 180, 1.6, .28)])
    paved(s, 'plaster__747c88', spread((-17, 17), (-70, 70), .8), list(np.arange(-13, E, .7)), (.96, 1, 1.06), .72, feet=False); m = s.m
    for y0 in (-2.9, 11.2): m.box((-70, y0 - .09, -.03), (70, y0 + .09, .010), 'plaster__c8c4b8', 0)
    for x in np.arange(-48, 49, 6): m.box((x - 1.5, 3.7, -.03), (x + 1.5, 3.9, .010), 'plaster__c0a050', 0)
    for x in np.arange(-48, 49, 12): m.box((x - .16, -13, -.03), (x + .16, E, .014), dk, 0); [m.box((x - .10 + (i % 2)*.12, -4 + i*.5, .0), (x - .02 + (i % 2)*.12, -3.6 + i*.5, .02), grey, 0) for i in range(36)]
    s.flush(ao=0); s.sheet('water__2a5c86', list(np.arange(-130, 131, 6)), list(np.arange(14, 99, 5)), lambda x, y: -3.9, lambda x, y: mix((.85, .92, 1), (1, 1, 1), smooth(20, 90, y))); high = lambda x, y: -4.4 + .75*smooth(50, 66, y + 3*wave(x, y, .09, 5))*smooth(-3, 8, abs(x + 6) - 30 + .35*(96 - y) + 7*wave(x, y, .05, 4))*(5 + smooth(10, 46, abs(x))*8 + 4*wave(x, y, .05, 2)); s.sheet('grass', list(np.arange(-112, 113, 4)), list(np.arange(50, 99, 3)), high, turf(s, high)); wood(s, s.far, [p for p in rows(r, 54, 94, -100, 100, 6.2) if high(*p) > -1.9], high, lambda x, y: mix((.85, .92, 1), (.60, .78, .98), smooth(50, 95, y)), (.9, 1.2)); s.sky(); s.save()

@stage
def mine():
    """Under Driftveil: a gallery in brown rock, timbered, with rails, a cart and lanterns."""
    s = Stage('mine', 151); r = s.r; w, dk, iron = 'planks__a07c50', 'planks__7a5a38', 'metal_painted__6c6460'; m = s.m
    for i in range(46): x = -26 + i*1.15; m.box((x - .13, 11.4, -.06), (x + .13, 13.7, .07), dk, .02, M=Matrix.Translation((0, r.uniform(-.06, .06), 0)))
    for y in (11.85, 13.25): m.box((-27, y - .07, .06), (27, y + .07, .09), iron, .01); m.box((-27, y - .035, .08), (27, y + .035, .20), 'metal_painted__948c88', .015)
    x, y, k = -8.2, 12.55, 1.25      # the cart
    b = bmesh.new(); lo = [b.verts.new((x + a*.78*k, y + c*.50*k, .52)) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; hi = [b.verts.new((x + a*1.08*k, y + c*.72*k, 1.62)) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; b.faces.new(lo[::-1]); b.faces.new(hi); [b.faces.new((lo[i], lo[(i+1) % 4], hi[(i+1) % 4], hi[i])) for i in range(4)]; m.add(b, 'metal_painted__7c6c64', .05)
    m.box((x - 1.14*k, y - .78*k, 1.52), (x + 1.14*k, y + .78*k, 1.66), iron, .03); [m.ball((x + r.uniform(-.8, .8), y + r.uniform(-.45, .45), 1.62), r.uniform(.24, .4), 'rock_grey__d0a070', n=2, rough=.35, seed=i) for i in range(11)]
    for a in (-.62, .62): [m.cyl((x + a*k, y + c*.62 - .05, .36), (x + a*k, y + c*.62 + .05, .36), .24, iron, 14, .02) for c in (-1, 1)]; [m.box((x + a*k - .05, y - .72*k, .5), (x + a*k + .05, y - .52*k, 1.55), iron, .015)]
    def frame(y, W, H, z=0):
        for a in (-1, 1): m.box((a*W - .27, y - .27, -.2), (a*W + .27, y + .27, H), w, .05, turn=True); m.box((a*W - .36, y - .36, -.1), (a*W + .36, y + .36, .35), dk, .05); m.cyl((a*W, y, H - 1.5), (a*(W - 1.5), y, H + .1), .15, w, 8, .03); m.box((a*W - .31, y - .31, H*.55), (a*W + .31, y + .31, H*.55 + .16), iron, .02)
        m.box((-W - .8, y - .3, H), (W + .8, y + .3, H + .55), w, .06)
    frame(14.6, 9.4, 6.2); frame(20.5, 7.4, 5.6); frame(27, 6.4, 5.2)
    for a in (-1, 1): m.box((a*16.6 - .27, 11.2, -.2), (a*16.6 + .27, 11.75, 7), w, .05, turn=True); m.box((a*13 - 4.4, 14.35, 6.1), (a*13 + 4.4, 14.9, 6.55), w, .05)
    for x, y, z in ((-9.4, 14.1, 3.5), (9.4, 14.1, 3.5), (-7.4, 20.0, 3.3), (7.4, 20.0, 3.3), (0, 26.6, 4.4)): m.cyl((x, y + .3, z + .5), (x, y - .25, z + .5), .035, iron, 8); m.cyl((x, y - .22, z + .5), (x, y - .22, z + .22), .015, iron, 5, 0); m.lathe([(.16, -.32), (.18, -.27), (.13, -.25)], (x, y - .22, z), iron, 10); m.lathe([(.13, -.25), (.15, -.05), (.12, .08)], (x, y - .22, z), 'lamp__ffb850', 10); m.lathe([(.18, .06), (.14, .14), (.04, .22)], (x, y - .22, z), iron, 10)
    for x, y, a in ((11.4, 12.6, 0), (12.7, 12.9, 20), (12.0, 12.8, 8)): z = .0 if a != 8 else .92; m.box((x - .48, y - .48, z), (x + .48, y + .48, z + .9), w, .03, M=around(a, x, y)); [m.box((x - .52, y - .52, z + q), (x + .52, y + .52, z + q + .10), dk, .02, M=around(a, x, y)) for q in (.04, .76)]
    m.lathe([(.40, 0), (.47, .3), (.48, .6), (.42, .98), (0, .96)], (-11.6, 12.4, 0), w, 16); [m.lathe([(.47, z), (.495, z + .02), (.49, z + .09)], (-11.6, 12.4, 0), iron, 16) for z in (.22, .66)]; s.flush(floor=0)
    s.feet += [(-9.4, 14.6, 1.4), (9.4, 14.6, 1.4), (-8.2, 12.5, 1.9), (12, 12.7, 1.6), (-11.6, 12.4, 1), *((x, 12.5, .5) for x in np.arange(-24, 25, .8))]; stones = [rock(f'stone{i}', i + 1, 'rock_grey__c89a70') for i in range(3)]; down = [spike(f'down{i}', i + 5, (1.0, 1.6, 2.2)[i], (.5, .6, .8)[i], 'rock_grey__b08860', True) for i in range(3)]
    for x, y, k in ((-13.4, 14.6, 1.1), (13.8, 15.2, 1.2), (-15, 7, 1.1), (15.4, 6, 1.2), (-12.8, 9.2, .6), (12.2, 9, .55), (-9.0, 4.2, .3), (9.6, 3.4, .35), (-5.6, 17.6, .5), (5.4, 18.4, .5)): s.add(r.choice(stones), (x, y, -.06), r.uniform(0, 360), k); s.feet.append((x, y, k*1.7))
    for _ in range(40): x, y = r.uniform(-17, 17), r.uniform(6, 24); s.add(r.choice(down), (x, y, 11.4 - 1.4*smooth(6, 24, abs(x))), r.uniform(0, 360), r.uniform(.8, 1.4), light=.55)
    cavern(s, 'rock_grey__c8a078', (.82, .60, .42), (.86, .84, .82), (.16, .11, .08), open_=6.5)
    for a in (-1, 1): line = [(a*6.5, 19.5), (a*6.8, 26), (a*6, 34)]; crag(s, line if a > 0 else line[::-1], lambda x, y: -.4, lambda x, y: 13, 'rock_grey', .9, 1.8, 2.4, .05, 1, lambda x, y, z, c: tuple(c*q for q in mix((.58, .42, .30), (.18, .13, .10), smooth(20, 32, y))), seed=12 + a)
    crag(s, [(-9, 34), (9, 34)], lambda x, y: -.4, lambda x, y: 13, 'rock_grey', 1.2, 2, 3, 0, 1, lambda x, y, z, c: (.10*c, .07*c, .05*c), seed=5); ore = Model('ore'); [ore.ball((math.cos(i*2.1)*.12*i, math.sin(i*2.1)*.12*i, .05*i), .10 - .012*i, 'metal_painted__d8a848', n=2, rough=.5, seed=i) for i in range(4)]; ore = part(ore, ao=0)
    for x, y, z in ((-13, 16.6, 2.2), (13.4, 16.4, 3.0), (-16.6, 12.6, 1.6), (17, 11.4, 2.4), (-9.8, 17.4, 4.4)): s.add(ore, (x, y - .5, z), r.uniform(0, 360), 1.4)
    pebble = rock('pebble', 4, 'rock_grey__c89a70', 1, lumps=1)
    for _ in range(120):
        x, y = r.uniform(-14, 14), r.uniform(-4, 17)
        if free(x, y, .2): s.add(pebble, (x, y, -.01), r.uniform(0, 360), r.uniform(.03, .13), light=.8)
    s.save()

@stage
def marsh():
    """The moor of Icirrus: pools between low banks, reeds, stakes, a boardwalk."""
    s = Stage('marsh', 157); plants(s, (2, 4, 3)); r = s.r
    P = [(-9.4, 3.2, 3.6, 2.4), (10.0, 5.4, 3.9, 2.7), (-13.6, 10, 4.6, 2.8), (12.5, 0, 3, 1.8)]
    def pool(x, y): n = .22*wave(x, y, .45); back = 1 - ((y - 16.6)/(3.9 + .9*wave(x, 0, .12)))**2; return max([back] + [1 - ((x - a)/c)**2 - ((y - b)/d)**2 for a, b, c, d in P]) + n
    high = lambda x, y: .05 + .10*wave(x, y, .3)*smooth(0, -.6, pool(x, y))*smooth(6.5, 9, math.hypot(x, y - 4)) - .55*smooth(-.12, .30, pool(x, y)) + smooth(20, 34, y)*(.5 + .3*wave(x, y, .1)) + smooth(48, 92, y)*(5.5 + 4*wave(x, y, .035, 2)); flat = lambda x, y: high(x, y) - .05*smooth(8, 5, math.hypot(x, y - 4))
    dim = lambda x, y: mix((.80, .84, .78), (.52, .68, .74), smooth(20, 80, y)); wood(s, s.near, [(-16.6, 6.2), (16.4, 8.8)], high, dim, (.9, 1)); wood(s, s.mid, rows(r, 23, 33, -34, 34, 5.4, lambda x, y: -5 < x < 6), high, dim); wood(s, s.far, rows(r, 37, 54, -58, 58, 5.8), high, dim); hills(s, high); shadow_trees(s)
    m = s.m; w, d = 'planks__94846c', 'planks__6c5e4a'
    for i in range(34): x = -23 + i*.62; q = V((x, 15.2 + 1.3*math.sin(x*.16), 0)); m.box((x - .27, q.y - .85, .30), (x + .27, q.y + .85, .38), w, .02, turn=True, M=around(r.uniform(-3, 3) + 9*math.cos(x*.16), x, q.y))
    for i in range(9):
        x = -22.6 + i*2.5; y = 15.2 + 1.3*math.sin(x*.16)
        for a in (-.8, .8): m.cyl((x, y + a, -.8), (x, y + a, .95 if a > 0 else .42), .10, d, 8, .03)
    [m.cyl((-22.6 + i*2.5, 16.0 + 1.3*math.sin((-22.6 + i*2.5)*.16), .85), (-20.1 + i*2.5, 16.0 + 1.3*math.sin((-20.1 + i*2.5)*.16), .85), .05, w, 7) for i in range(8)]
    for x, y, h, t in ((8.2, 13.2, 1.3, .08), (9.6, 14.8, 1.1, -.1), (11.6, 13.6, 1.45, .05), (-12.4, 8.2, 1.2, -.08), (-7.6, 4.6, .8, .1), (12.2, 6.2, 1.0, -.05), (6.6, 15.4, .9, .12)): m.cyl((x, y, -.7), (x + t, y + t*.5, h), .15, d, 9, .04); m.lathe([(.17, 0), (.18, .08), (.17, .16)], (x + t*.6, y + t*.3, h*.62), w, 9)
    s.flush(floor=0, ao=0); reed = [fern(f'reed{i}', i + 30, (1.25, 1.5)[i], 15, 'kusa_ramp', .15, .055, .30) for i in range(2)]; tail = Model('tail'); [tail.cyl((a*.16, b*.13, 0), (a*.22, b*.2, h), .014, 'flat__7c9050', 5, 0) or tail.cyl((a*.22, b*.2, h - .06), (a*.23, b*.21, h + .24), .045, 'flat__7a5232', 8, .02) for a, b, h in ((-1, .3, 1.35), (.8, -.6, 1.55), (.2, 1, 1.15))]; tail = part(tail, ao=0); pad = Model('pad'); pad.lathe([(.30, .0), (.31, .02), (0, .015)], (0, 0, 0), 'flat__5a8c48', 14, start=20, turn_by=320); pad = part(pad, ao=0); n = 0
    for _ in range(6000):
        x, y = r.uniform(-24, 24), r.uniform(-1, 21.5); q = pool(x, y)
        if -.20 < q < .10 and wave(x, y, .5, 8) > -.08 and not (abs(x - 1.6) < 3.6 and y > 11) and free(x, y, .6): s.add(r.choice(reed), (x, y, high(x, y) - .05), r.uniform(0, 360), r.uniform(.65, 1.05), light=.8); n += 1; r.random() < .3 and s.add(tail, (x, y, high(x, y) - .05), r.uniform(0, 360), r.uniform(.8, 1.1))
        elif q > .45 and r.random() < .05: s.add(pad, (x, y, -.115), r.uniform(0, 360), r.uniform(.7, 1.4), light=.8)
        if n > 230: break
    def mud(x, y, c): q = pool(x, y); return mix(c, (.26, .19, .10), .85*smooth(-.45, -.05, q))
    s.sheet('grass', spread((-20, 20), (-110, 110), .45), spread((-7, 23), (-13, 99), .45), flat, turf(s, high, mud, .44, (.96, .92, .58))); s.sheet('water__3c5c58', list(np.arange(-40, 41, 4)), list(np.arange(-5, 23, 4)), lambda x, y: -.13, lambda x, y: (.85, .9, .9)); tufts(s, flat, 420, tint=(.80, .80, .56), ok=lambda x, y: pool(x, y) < -.3); ring(s); s.sky(); s.save()

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; see = '--see' in a; only = '--only-see' in a
    bad = []
    for n in [x for x in a if x[0] != '-'] or list(ALL):
        try:
            if not only: ALL[n]()
            if see or only: look_from(n, f'{ROOT}/pictures/draft/bs_{n}_b.png', stand='stand_' + n if os.path.exists(f'{ROOT}/art/world/stands/stand_{n}.png') else None)
        except Exception: import traceback; traceback.print_exc(); bad.append(n)      # one with a fault does not stop the others
    if bad: print('FAILED', *bad, flush=True); sys.exit(1)
