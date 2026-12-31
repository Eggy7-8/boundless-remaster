"""Trees and plants: hd_tree_*, hd_grass_*, hd_flowers_*. They stand on z = 0 round (0, 0); terrain.py says where they grow."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

def leaf(bm, uv, at, out, side, length, width, droop, tone, bent, middle, lay):
    """One round leaf, 3 dimensional: folded along its middle, its tip hanging down. tone 0 (teal) .. 1 (mint) picks the colour from leaf_ramp."""
    up = out.cross(side).normalized(); rows = [(0, .42, 0), (.38, 1, .10), (.72, .95, .34), (1, .52, .78)]; V3 = []
    for t, w, d in rows:
        c = at + out*length*t*(1 - .25*d*droop) - V((0, 0, 1))*length*d*droop + up*.03
        V3.append([bm.verts.new(c - side*width*w/2 - up*width*.13*w), bm.verts.new(c + up*width*.10*w), bm.verts.new(c + side*width*w/2 - up*width*.13*w)])
    tip = bm.verts.new(at + out*length*1.03*(1 - .25*droop) - V((0, 0, 1))*length*.93*droop)
    F = [bm.faces.new((V3[j][i], V3[j][i+1], V3[j+1][i+1], V3[j+1][i])) for j in range(3) for i in (0, 1)] + [bm.faces.new((V3[3][0], V3[3][1], tip)), bm.faces.new((V3[3][1], V3[3][2], tip))]
    row = {v: j/3 for j, r in enumerate(V3) for v in r}; row[tip] = 1
    for f in F:
        for l in f.loops: l[uv].uv = (min(.985, max(.015, tone + .10*row[l.vert] - .04)), lay)
    for v in row: n = (v.co - middle); n.z *= .75; q = .50 + .50*row[v]; bent[v] = ((n.normalized()*.72 + up*.42).normalized(), (q, q + .02*(1 - row[v]), q + .06*(1 - row[v])))

def tree(name, tiers=5, height=2.95, radius=1.0, trunk=.55, seed=1, per=21):
    m = Model(name); r = random.Random(seed); bark = 'bark__c9a878'
    m.lathe([(.23, 0), (.17, .10), (.135, .3), (.125, trunk), (.10, trunk + .5)], (0, 0, 0), bark, 10)
    for i in range(6):      # a star of roots
        a = i*math.pi/3 + r.uniform(-.2, .2); d = V((math.cos(a), math.sin(a), 0)); L = r.uniform(.34, .46); m.tube([d*.08 + V((0, 0, .24)), d*.19 + V((0, 0, .10)), d*L*.8 + V((0, 0, .03)), d*L + V((0, 0, -.03))], [.085, .075, .05, .02], bark, 7)
    crown = height - trunk; middle = V((0, 0, trunk + crown*.42)); bm = bmesh.new(); uv = bm.loops.layers.uv.new('u'); bent = {}
    widths = {5: [.86, 1.0, .98, .87, .66], 4: [.82, 1, .86, .56], 3: [.9, 1, .66], 6: [.72, .92, 1, .92, .74, .46]}[tiers]
    core = []
    for k in range(tiers):
        z0 = trunk + crown*(k + .12)/(tiers + .15); R = radius*widths[k]; H = crown/tiers; core.append((R*.66, z0 + H*.30)); core.append((R*.50, z0 + H*.92)); tone = k/(tiers - 1)
        for q, (dz, dr, n, ln) in enumerate(((1.0, .40, .6, 1), (.86, .68, .8, 1), (.62, .88, .95, 1), (.36, 1.0, .9, 1.1))):      # three rows of leaves on each tier, the lowest longest
            n = max(6, round(per*widths[k]*n)); off = r.random()*6.28
            for i in range(n):
                a = off + (i + r.uniform(-.22, .22))*2*math.pi/n; out = V((math.cos(a), math.sin(a), 0)); side = V((-math.sin(a), math.cos(a), 0)); w = 2*math.pi*R*dr/n*r.uniform(1.15, 1.4)
                L = min(.5, R*.46)*ln*r.uniform(.9, 1.12); start = out*(R*dr - L*.62) + V((0, 0, z0 + H*dz + r.uniform(-.03, .03)))
                leaf(bm, uv, start, (out + V((0, 0, .18 - .12*q))).normalized(), side, L, w, r.uniform(.5, .8), tone*.66 + .10 + (.10, .03, .06, .17)[q] + r.uniform(-.035, .035), bent, middle, r.random())
    top = trunk + crown*.93
    for i in range(16):       # the light cap
        a = i*2*math.pi/8 + (.3 if i < 8 else .7); k = 1 if i < 8 else .62; out = V((math.cos(a), math.sin(a), .22)).normalized(); leaf(bm, uv, V((0, 0, top + (-.02 if i < 8 else .02))), out, V((-math.sin(a), math.cos(a), 0)), radius*.42*k, radius*.36*k, .55, .93 + r.uniform(-.03, .03), bent, middle, r.random())
    base = len(m.bm.verts); order = list(bm.verts); normals = [bent[v] for v in order]; m.add(bm, 'leaf_ramp', uv='keep', sway=lambda p: min(1, max(0, (p.z - trunk*.8)/height)))
    for i, n in enumerate(normals): m.bent[base + i] = n
    m.lathe([(core[0][0]*.55, core[0][1] - .12)] + core + [(radius*.30, top - .10), (radius*.10, top + .02)], (0, 0, 0), 'flat__0d4440', 12, shade=.25)
    return m.save(floor=0, reach=.8)

def blade(bm, uv, at, a, height, width, lean, tone, bent, rows=3):
    """A broad blade of grass that bends outward."""
    out = V((math.cos(a), math.sin(a), 0)); side = V((-math.sin(a), math.cos(a), 0)); R = []
    for j in range(rows + 1):
        t = j/rows; c = at + out*lean*t*t + V((0, 0, height*t*(1 - .18*t*lean/max(height, .01)))); w = width*(1 - t**1.7)*(.75 + .5*t)/2
        R.append([bm.verts.new(c - side*w), bm.verts.new(c + side*w)] if j < rows else [bm.verts.new(c)])
    F = [bm.faces.new((R[j][0], R[j][1], R[j+1][1], R[j+1][0])) for j in range(rows - 1)] + [bm.faces.new((R[-2][0], R[-2][1], R[-1][0]))]; row = {v: j/rows for j, r in enumerate(R) for v in r}
    for f in F:
        for l in f.loops: l[uv].uv = (min(.985, max(.015, tone + .22*row[l.vert])), .5)
    for v in row: q = .62 + .38*row[v]; bent[v] = ((out*.35 + V((0, 0, 1))).normalized(), (q, q, q + .03*(1 - row[v])))
def finish(m, bm, bent, mat, high, floor=0):
    base = len(m.bm.verts); N = [bent[v] for v in bm.verts]; m.add(bm, mat, uv='keep', sway=lambda p: min(1, max(0, p.z/high)))
    for i, n in enumerate(N): m.bent[base + i] = n
def tuft(name, seed, n, height, width, spread, ramp, tone=.35):
    m = Model(name); r = random.Random(seed); bm = bmesh.new(); uv = bm.loops.layers.uv.new('u'); bent = {}
    for i in range(n): a = i*2.4 + r.uniform(-.4, .4); d = spread*math.sqrt((i + .5)/n); h = height*r.uniform(.65, 1.05); blade(bm, uv, V((math.cos(a)*d*.55, math.sin(a)*d*.55, 0)), a, h, width*r.uniform(.8, 1.2), h*r.uniform(.25, .75)*(.4 + d/spread), tone + r.uniform(-.12, .12), bent)
    finish(m, bm, bent, ramp, height); return m
def flower(name, seed, colours, n=6):
    """Leaves close to the ground and round flowers of five petals on stalks."""
    m = tuft(name, seed, 9, .17, .06, .13, 'grass_ramp', .2); r = random.Random(seed + 50)
    for i in range(n):
        a = i*2.4 + seed; d = .13*math.sqrt((i + .4)/n); h = r.uniform(.17, .27); p = V((math.cos(a)*d, math.sin(a)*d, h)); m.tube([V((p.x*.6, p.y*.6, 0)), p], .006, 'flat__4f9a48', 4, sway=lambda q: q.z/.4); c = colours[i % len(colours)]; bm = bmesh.new(); up = V((p.x*2, p.y*2 - .25, 1)).normalized(); s1 = up.orthogonal().normalized(); s2 = up.cross(s1)
        for k in range(5):
            t = k*2*math.pi/5 + a; o = s1*math.cos(t) + s2*math.sin(t); w = s1*-math.sin(t) + s2*math.cos(t); q = r.uniform(.044, .054); v = [bm.verts.new(p + x) for x in (up*.004, o*q*.6 - w*q*.42 + up*.012, o*q*1.15 - w*q*.25 + up*.006, o*q*1.15 + w*q*.25 + up*.006, o*q*.6 + w*q*.42 + up*.012)]; bm.faces.new(v)
        m.add(bm, 'flat__' + c, sway=lambda q: q.z/.4); m.ball(p + up*.012, .017, 'flat__f8d860', n=1, sway=lambda q: q.z/.4)
    return m
if __name__ == '__main__':
    clear(); want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    TREES = {f'hd_tree_{"abc"[i]}': dict(seed=i + 1, height=(2.95, 2.8, 3.1)[i], radius=(1.0, 1.03, .98)[i]) for i in range(3)}
    for n, k in TREES.items(): tree(n, **k)
    for i in range(3): tuft(f'hd_tuft_{"abc"[i]}', i + 7, (7, 9, 6)[i], (.15, .12, .18)[i], .042, .10, 'grass_ramp', .5).save(ao=0)
    for i in range(2): tuft(f'hd_kusa_{"ab"[i]}', i + 20, 15, .52, .105, .30, 'kusa_ramp', .3).save(ao=0)
    for i, c in enumerate((['f7a0b8', 'ffffff'], ['ffffff', 'fbe08a'], ['e8486a', 'f7b8c8'], ['c880d8', 'f8f0ff'])): flower(f'hd_flowers_{"abcd"[i]}', i + 3, c).save(ao=0)
