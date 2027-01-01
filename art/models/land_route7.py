"""Rules for Route 7 (pieces 60-62): the raised walkways of timber and the very tall grass under them."""
from terrain import *
from land_relief import *
import room_parts as rp
WOOD = ('d9a25c', 'cf9650', 'e0ac68'); DARK = '9a6a3a'
def walkway(land, slot, F):
    """Beams half a metre wide on posts; the old height is the top. Slopes get cleats, feet stand in the grass."""
    m, r = land.m, land.r; Z = V((0, 0, 1)); top = [f for f in F if f.n.z > .98]; w = lambda k=1: tinted('planks', rp.tone(r.choice(WOOD), k))
    for f in top:
        lo, hi = V(min(p[i] for p in f.p) for i in range(3)), V(max(p[i] for p in f.p) for i in range(3)); X = hi.x - lo.x >= hi.y - lo.y; L = max(hi.x - lo.x, hi.y - lo.y); z = hi.z
        if L < .8: m.box((lo.x - .05, lo.y - .05, -.05), (hi.x + .05, hi.y + .05, z - .22), tinted('planks', DARK), .03); m.box((lo.x - .09, lo.y - .09, z - .24), (hi.x + .09, hi.y + .09, z + .005), w(1.05), .03); continue
        at = lambda a, b, c: V((lo.x + a, lo.y + b, c)) if X else V((lo.x + b, lo.y + a, c)); n = max(1, round(L/2.1))
        for s, e in ((0, .245), (.255, .5)):      # two timbers side by side, cut to length
            for i in range(n): m.box(at(i*L/n + .008, s, z - .16), at((i + 1)*L/n - .008, e, z - r.uniform(0, .008)), w(), .018, turn=not X)
        for i in range(n + 1):
            a = min(L - .09, max(.09, i*L/n)); m.box(at(a - .09, -.07, z - .27), at(a + .09, .57, z - .15), tinted('planks', DARK), .02, turn=X)
            if 0 < i < n: m.box(at(a - .08, .17, -.05), at(a + .08, .33, z - .2), tinted('planks', DARK), .02)
    for f in (f for f in F if .3 < f.n.z < .9):
        d = V((-f.n.x, -f.n.y, 0)).normalized(); s = V((-d.y, d.x, 0)); P = f.p; a0, a1 = min(p.dot(d) for p in P), max(p.dot(d) for p in P); b0, b1 = min(p.dot(s) for p in P), max(p.dot(s) for p in P); z0, z1 = min(p.z for p in P), max(p.z for p in P); pt = lambda a, b, z: d*a + s*b + Z*z; k = (z1 - z0)/(a1 - a0)
        for b in (b0 + .125, b1 - .125): beam(m, pt(a0, b, z0 - .07), pt(a1, b, z1 - .07), .235, w(), .15, .018)
        for i in range(1, 7): a = a0 + (a1 - a0)*i/7; c = pt(a, (b0 + b1)/2, z0 + (a - a0)*k); beam(m, c - s*(b1 - b0)*.46, c + s*(b1 - b0)*.46, .07, tinted('planks', DARK), .05, .01)
        for b in (b0 + .04, b1 - .04): a = a0 + (a1 - a0)*.62; m.box(pt(a, b, -.05) - V((.06, .06, 0)), pt(a, b, z0 + (a - a0)*k - .12) + V((.06, .06, 0)), tinted('planks', DARK), .015); beam(m, pt(a1 - .03, b, z0 + .05), pt(a, b, z0 + (a - a0)*k - .2), .07, tinted('planks', DARK), .07, .01)
def jungle(kind, size):
    """Grass as high as a child: four bunches a tile, as high as the old block; the ground below it."""
    def rule(land, slot, F):
        land.faces([Face([V((p.x, p.y, p.z - 1.004)) for p in f.p], f.uv, f.c) for f in F], 'grass__9ab890'); r = land.r; done = set()
        for f in F:
            x0, x1, y0, y1 = (g(p[i] for p in f.p) for i in (0, 1) for g in (min, max)); z = f.p[0].z - 1
            for i in range(math.floor(x0*2), math.ceil(x1*2)):
                for j in range(math.floor(y0*2), math.ceil(y1*2)):
                    x, y = i/2 + .25, j/2 + .25
                    if (i, j) in done or not inside(f, x, y): continue
                    done.add((i, j)); s = size*r.uniform(.9, 1.1); land.put(kind + r.choice('ab'), (x + r.uniform(-.1, .1), y + r.uniform(-.1, .1), z - .08), r.uniform(0, 360), s, s*r.uniform(1.15, 1.45))
    return rule
RULES = [(r'gura_hasi01', walkway), (r'nagakusa01a', jungle('hd_kusa_', 1.08)), (r'nagakusa02a', jungle('hd_kusa_dark_', 1.0)), (r'nagakusa0[12]b', drop)]
