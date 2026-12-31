"""Other trees: hd_fir_* (ki02, the pointed kind), hd_oak_* (54ki02, broad), hd_tree_lime_* (c3_tree3, Castelia's), hd_bush_* (hedges are rows of them), hd_flowerbush_*.
  convert/blend.sh art/models/trees_more.py [names]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from foliage import leaf, tree
def hexes(*h): return [V(linear(c)) for c in h]
def ramp(C, t): t = min(.999, max(0, t))*(len(C) - 1); i = int(t); return C[i].lerp(C[i+1], t - i)
def put(m, bm, bent, colours, high, foot=0, mat='leaf_flat__ffffff', low=.62):
    """Leaves whose colour comes from their own tone (kept in the picture's u) instead of a texture."""
    uv = bm.loops.layers.uv.active; tone = {v: v.link_loops[0][uv].uv.x for v in bm.verts}; base = len(m.bm.verts); L = [(bent[v][0], ramp(colours, tone[v])*(low + (1 - low)*bent[v][1][0])) for v in bm.verts]
    m.add(bm, mat, uv='keep', sway=lambda p: min(1, max(0, (p.z - foot)/high)))
    for i, (n, c) in enumerate(L): m.bent[base + i] = (n, (c[0], c[1], (c[2] - .034)/.96))      # see land_relief.py: save() lifts blue
FIR = hexes('0c5054', '0f7058', '18925c', '38b264', '62cf80'); LIME = hexes('74b010', 'a0d414', 'c0ea20', 'd8f840', 'ecff80'); BUSH = hexes('14664a', '249250', '3fb45a', '74d674'); OLIVE = hexes('34600f', '4f8a16', '6cab20', '94cc3c')
def fir(name, seed, height=3.2, radius=1.0, tiers=7):
    m = Model(name); r = random.Random(seed); bark = 'bark__a98a62'; m.lathe([(.20, 0), (.14, .12), (.11, .4), (.09, 1.0), (.03, height*.9)], (0, 0, 0), bark, 9)
    for i in range(5): a = i*1.257 + r.uniform(-.2, .2); d = V((math.cos(a), math.sin(a), 0)); m.tube([d*.06 + V((0, 0, .2)), d*.18 + V((0, 0, .08)), d*.34 + V((0, 0, -.03))], [.07, .05, .02], bark, 6)
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('u'); bent = {}; foot = .62; mid = V((0, 0, height*.45))
    for k in range(tiers):
        t = k/(tiers - 1); z = foot + (height - foot)*(k + .55)/tiers*.98; R = radius*(1 - t)**.8*.98 + .10; n = max(6, round(17*(1 - t*.62)))
        for row, (dz, dr, tone) in enumerate(((.0, 1, .02), (.16, .74, .16), (.28, .46, .26))):
            for i in range(n):
                a = (i + .5*row + r.uniform(-.2, .2))*2*math.pi/n + k; out = V((math.cos(a), math.sin(a), 0)); side = V((-out.y, out.x, 0)); L = R*dr*r.uniform(.86, 1.12); leaf(bm, uv, V((0, 0, z + dz*(1 - t*.5))) + out*L*.28, (out + V((0, 0, .04))).normalized(), side, L*.78, 2*math.pi*R*dr/n*r.uniform(.9, 1.15), r.uniform(.5, .66), .12 + t*.5 + tone + r.uniform(-.04, .04), bent, mid, r.random())
    for i in range(6): a = i*1.047; out = V((math.cos(a)*.35, math.sin(a)*.35, 1)).normalized(); leaf(bm, uv, V((0, 0, height*.88)), out, V((-math.sin(a), math.cos(a), 0)), height*.12, .10, .1, .95, bent, mid, .5)
    put(m, bm, bent, FIR, height, .5); m.lathe([(radius*.42, foot + .05), (radius*.46, foot + .25), (radius*.2, height*.62), (.03, height*.9)], (0, 0, 0), 'flat__0a3436', 10, shade=.2); return m.save(floor=0, reach=.8)
def crown(bm, uv, bent, at, R, r, tone, per=1.0, flat=.8):
    """A round head of leaves, dark below and light above."""
    n = round(62*per)
    for i in range(n):
        z = 1 - 2*(i + .5)/n; a = i*2.39996 + r.uniform(-.2, .2); q = math.sqrt(1 - z*z); d = V((math.cos(a)*q, math.sin(a)*q, z*flat)); side = V((-math.sin(a), math.cos(a), 0)); out = (V((d.x, d.y, 0)) + V((0, 0, .35 + z*.4))).normalized(); leaf(bm, uv, at + d*R*.72, out, side, R*.52, R*.44*r.uniform(.9, 1.15), .75 - z*.2, tone + .36*(z + 1)/2 + r.uniform(-.05, .05), bent, at, r.random())
def lime(name, seed, height=4.7, wide=2.05):
    m = Model(name); r = random.Random(seed); bark = 'bark__7a5a5a'; H = [V((-.75, .1, height*.70)), V((.78, -.1, height*.62)), V((.02, .35, height*.80)), V((.15, -.55, height*.66)), V((-.25, .75, height*.60))]; S = [.95, .82, .92, .78, .74]
    m.tube([V((0, 0, -.05)), V((.03, 0, .35)), V((-.05, 0, .9)), V((.02, 0, 1.5))], [.24, .17, .14, .13], bark, 10)
    for i in range(5): a = i*1.257 + .3; d = V((math.cos(a), math.sin(a), 0)); m.tube([d*.08 + V((0, 0, .22)), d*.2 + V((0, 0, .07)), d*.4 + V((0, 0, -.04))], [.08, .06, .02], bark, 6)
    for h in H: p = V((.02, 0, 1.45)); m.tube([p, p.lerp(h, .5) + V((0, 0, -.1)), h], [.12, .08, .04], bark, 7)
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('u'); bent = {}
    for h, s in zip(H, S): crown(bm, uv, bent, h, s*wide/2, r, .28 + .12*(h.z/height - .6)*5); m.ball(h, s*wide/2*.62, 'flat__3c6a12', scale=(1, 1, .8), n=2, shade=.25)
    put(m, bm, bent, LIME, height, 1.2, low=.85); return m.save(floor=0, reach=.8)
def bush(name, seed, colours, flowers=None, core='0c3a28'):
    """0.7 wide and 0.62 high; rows of them make a hedge."""
    m = Model(name); r = random.Random(seed); bm = bmesh.new(); uv = bm.loops.layers.uv.new('u'); bent = {}
    for p, s in ((V((0, 0, .30)), .36), (V((-.14, .06, .36)), .24), (V((.15, -.05, .35)), .24)): crown(bm, uv, bent, p, s, r, .30, .5 if s < .3 else .8, .85)
    put(m, bm, bent, colours, .7); m.ball((0, 0, .27), .25, 'flat__' + core, scale=(1, 1, .95), n=2, shade=.2)
    for i in range(7 if flowers else 0):
        a = i*2.4 + seed; q = .30*math.sqrt((i + .5)/7); c = V((math.cos(a)*q, math.sin(a)*q, .67 - q*q*1.3)); up = V((c.x, c.y - .15, .5)).normalized(); s1 = up.orthogonal().normalized(); s2 = up.cross(s1)
        for k in range(5): t = k*1.257 + a; o = s1*math.cos(t) + s2*math.sin(t); m.ball(c + o*.042, .034, 'flat__' + flowers[i % len(flowers)], scale=(1, 1, .6), n=1)
        m.ball(c + up*.022, .022, 'flat__f8d860', n=1)
    return m.save(floor=0)
ALL = {'hd_fir_a': lambda n: fir(n, 1), 'hd_fir_b': lambda n: fir(n, 2, 3.0, 1.04, 6), 'hd_fir_c': lambda n: fir(n, 3, 3.4, .96, 7), 'hd_oak_a': lambda n: tree(n, tiers=4, height=3.9, radius=1.62, trunk=.85, seed=11, per=26), 'hd_oak_b': lambda n: tree(n, tiers=4, height=3.7, radius=1.7, trunk=.8, seed=12, per=26),
    'hd_tree_lime_a': lambda n: lime(n, 1), 'hd_tree_lime_b': lambda n: lime(n, 5, 4.5, 2.15), 'hd_bush_a': lambda n: bush(n, 1, BUSH), 'hd_bush_b': lambda n: bush(n, 2, BUSH), 'hd_bush_olive': lambda n: bush(n, 3, OLIVE, core='1a300a'), 'hd_flowerbush_a': lambda n: bush(n, 4, BUSH, ['f8c8e0', 'ffffff']), 'hd_flowerbush_b': lambda n: bush(n, 5, BUSH, ['e8485a', 'f8c048'])}
if __name__ == '__main__':
    want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for n, f in ALL.items():
        if not want or n in want: clear(); f(n)
