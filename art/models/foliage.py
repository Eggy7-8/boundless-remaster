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

def skirt(bm, uv, at, r0, z0, r1, z1, turns, start, r, bent, tone, n=22, v0=1., v1=0.):
    """One storey of leaves (leafskirt): a cone that hangs over the one below, its border waved in and out. tone: a colour over the picture."""
    wave = [r.uniform(-1, 1) for _ in range(n)]; wave = [(wave[i-1] + 2*wave[i] + wave[(i+1) % n])/4 for i in range(n)]; rows = []
    for k, t in enumerate((0, .45, .8, 1)):
        R = r0 + (r1 - r0)*(t**.78); z = z0 + (z1 - z0)*(t**1.7); rows.append([bm.verts.new(at + V((math.cos(a)*q, math.sin(a)*q, z - .07*t*wave[i % n]))) for i in range(n + 1) for a, q in ((start + i*2*math.pi/n, R*(1 + .17*t*wave[i % n])),)])
        for i, v in enumerate(rows[-1]): o = (v.co - at); o.z = 0; f = .55 + .45*t; bent[v] = ((o.normalized()*(.45 + .35*t) + V((0, 0, .85 - .35*t))).normalized(), (tone[0]*f, tone[1]*f, tone[2]*f))
    for k in range(3):
        for i in range(n):
            f = bm.faces.new((rows[k][i], rows[k+1][i], rows[k+1][i+1], rows[k][i+1])); T = (0, .45, .8, 1)
            for l, (a, b) in zip(f.loops, ((i, k), (i, k+1), (i+1, k+1), (i+1, k))): l[uv].uv = (a/n*turns + start, v0 + (v1 - v0)*T[b])
def tree(name, height=3.1, radius=1.05, trunk=.75, seed=1, storeys=4, lean=.06, shape=(1, .93, .76, .52)):
    """A broad crown of leaf storeys over dark gaps, on a trunk one can see. No two grow alike: every storey is pushed and turned."""
    m = Model(name); r = random.Random(seed); bark = 'bark__a88a6c'; off = V((r.uniform(-lean, lean), r.uniform(-lean, lean), 0))
    m.lathe([(.27, 0), (.18, .12), (.15, .35), (.14, trunk + .5)], (0, 0, 0), bark, 7, smooth=False)
    for i in range(5): a = i*2*math.pi/5 + r.uniform(-.3, .3); d = V((math.cos(a), math.sin(a), 0)); L = r.uniform(.34, .5); m.tube([d*.10 + V((0, 0, .2)), d*L*.7 + V((0, 0, .06)), d*L + V((0, 0, -.04))], [.085, .06, .02], bark, 5, smooth=False)
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('u'); bent = {}; crown = height - trunk
    for k in range(storeys):
        t = k/(storeys - 1); R = radius*shape[k]*r.uniform(.94, 1.06); at = off*(1 + 2*t) + V((r.uniform(-.07, .07), r.uniform(-.07, .07), 0))*(1 if k < storeys - 1 else .5); low = trunk + crown*(.84*k/storeys); up = min(height, low + crown*(.31 if k < storeys - 1 else .30)); c = (.74 + .26*t, .80 + .20*t, .88)
        skirt(bm, uv, at, R*.34 if k < storeys - 1 else .02, up, R, low, max(1, round(2*math.pi*R/3)), r.random()*6.28, r, bent, c)
    base = len(m.bm.verts); N = [bent[v] for v in bm.verts]; m.add(bm, 'leafskirt', uv='keep', sway=lambda p: min(1, max(0, (p.z - trunk*.8)/height)))
    for i, n in enumerate(N): m.bent[base + i] = n
    m.lathe([(radius*.45, trunk + .25), (radius*.66, trunk + crown*.25), (radius*.34, trunk + crown*.55), (.02, trunk + crown*.66)], off, 'flat__0c3338', 9, shade=.2, smooth=False)      # the dark inside
    return m.save(floor=0, reach=.8)
def card(m, tex, w, h, turns, spread=0, seed=1, back=.10, cols=2):
    """Pictures of a plant that stand crosswise, each bent a little backwards."""
    r = random.Random(seed); bm = bmesh.new(); uv = bm.loops.layers.uv.new('u'); bent = {}
    for a in turns:
        d = V((math.cos(a), math.sin(a), 0)); n = V((-d.y, d.x, 0)); o = n*r.uniform(-spread, spread) + d*r.uniform(-spread, spread)*.5; q = [[bm.verts.new(o + d*w*(i/cols - .5) + n*(back*t*t + .10*w*math.cos((i/cols - .5)*3.1)) + V((0, 0, h*t))) for i in range(cols + 1)] for t in (0, .5, 1)]; flip = r.random() < .5
        for j in range(2):
            for i in range(cols):
                f = bm.faces.new((q[j][i], q[j][i+1], q[j+1][i+1], q[j+1][i]))
                for l, (x, y) in zip(f.loops, ((i, j), (i+1, j), (i+1, j+1), (i, j+1))): l[uv].uv = (1 - x/cols if flip else x/cols, y/2)
        for j, L in enumerate(q):
            for v in L: bent[v] = (V((0, 0, 1)), (.72 + .14*j,)*3)
    finish(m, bm, bent, tex, h); return m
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
    clear()
    for i, k in enumerate((dict(height=3.15, radius=1.06), dict(height=2.75, radius=1.14, trunk=.62, storeys=3, shape=(1, .86, .58)), dict(height=3.45, radius=1.0, trunk=.85))): tree(f'hd_tree_{"abc"[i]}', seed=i + 11, **k)
    for i in range(3): card(Model(f'hd_tuft_{"abc"[i]}'), 'tuft_px', .44, .28, (.2 + i, 1.9 + i), .05, i + 7, .05).save(ao=0)
    for i in range(2): card(Model(f'hd_kusa_{"ab"[i]}'), ('kusa_px', 'kusa_px2')[i], 1.0, .75, (-.15, .9, 2.1), .12, i + 20).save(ao=0)
    for i in range(2): card(Model(f'hd_kusa_dark_{"ab"[i]}'), ('kusa_dark', 'kusa_dark2')[i], 1.05, 1.0, (-.15, .9, 2.1), .12, i + 30).save(ao=0)
    for i in range(4): card(Model(f'hd_flowers_{"abcd"[i]}'), 'bloom_' + 'abcd'[i], .62, .62, (.1 + i*.3, 1.5 + i*.3), .03, i + 3, .05).save(ao=0)
