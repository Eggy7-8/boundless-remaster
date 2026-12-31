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
def turf(s, high, ink=None, lift=1.0):
    """Painted meadow: broad calm patches, light in the middle, darker below the trees."""
    def colour(x, y):
        a = wave(x, y, .16) + .5*wave(x, y, .37, 1); b = wave(x, y, .09, 4); k = lift*(.86 + .20*smooth(-.5, .6, a)); c = (k*(1 + .10*b), k, k*(.96 - .10*b)); q = shade_of(s.feet, x, y); c = (c[0]*q*(.75 + .25*q), c[1]*q, c[2]*(q*.8 + .2*q*q + .05*(1 - q))); far = smooth(34, 95, y); c = mix(c, (.62*lift, .80*lift, .98*lift), far*.55); return ink(x, y, c) if ink else c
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
    cliff(s, [(x, edge(x)) for x in np.arange(9, 63, 3.)][:: 1], lambda x, y: high(x, y - 2.2), lambda x, y: high(x, y + 1.6))
    colour = turf(s, high); s.sheet('grass', spread((-17, 17), (-110, 110), .55), spread((-7, 20), (-13, 99), .55), high, colour)
    side = s.ribbon('dirt_path', way, lambda t: 2.5 + .5*math.sin(t*9), high, lambda x, y: (.92*colour(x, y)[1],)*3, up=.03)
    for L in side:
        for (a, o), (b, _) in list(zip(L, L[1:]))[:34]: terrain.lip(s, a - U*.02, b - U*.02, o, .05, .05, .08, 'grass', False)
    rocks = [rock(f'rock{i}', i + 1, moss='grass__c8e8b0' if i != 1 else None) for i in range(3)]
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

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; see = '--see' in a; only = '--only-see' in a
    for n in [x for x in a if x[0] != '-'] or list(ALL):
        if not only: ALL[n]()
        if see or only: look_from(n, f'{ROOT}/pictures/draft/bs_{n}_b.png')
