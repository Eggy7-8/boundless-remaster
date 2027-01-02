"""Rules for Lentimas Town and the foot of Reversal Mountain (out57_*, pieces 246, 256, 297, 298) and the town's clay homes inside (m_h06_*, map979).
Red soil with a darker trodden way, dark warm rock, a cracked old airstrip, bare bushes (hd_dry_* in lentimas_town.py). Undella's pieces take the same rock (land_undella.py)."""
from terrain import *
from land_relief import *
from land_rooms import once
from room_parts import pave, boards, squares, sweep, coping, rect
from land_caves import stone
SOIL, TROD = tinted('dirt_path', 'c27a5a'), tinted('dirt_path', 'a66045'); FACE, TOP = tinted('cliff_rock', '96523a'), tinted('cliff_top', '8e4f38'); STRIP = tinted('dirt_path', '8a7e70'); CRACK = tinted('dirt_path', '6c6257')
ROCKS = ('8a5240', '985a42', '7a4636')
def tops(land, slot, F):
    """The rock seen from above: lying parts stay whole (nothing walks there, no boulders to cut), the rest belongs to the cliff."""
    lying = [f for f in F if f.n.z > .97]; land.faces(lying, TOP); rock(FACE)(land, slot, [f for f in F if f not in lying])
def border(land, slot, F):
    """The trodden way ends in the light soil: a line in pixel steps that wanders; the picture's upper half is the dark one."""
    bms = {TROD: bmesh.new(), SOIL: bmesh.new()}; S = 8
    for f in F:
        us, vs = [q[0] for q in f.uv], [q[1] for q in f.uv]
        for i in range(math.floor(min(us)*S + .01), math.ceil(max(us)*S - .01)):
            for j in range(math.floor(min(vs) + .01), math.ceil(max(vs) - .01)):
                p = f.at((i + .5)/S, j + .5); h = j + round((.5 + .22*noise.noise(V((p.x*1.9, p.y*1.9, 3))))*S)/S
                for lo, hi, mat in ((j, h, SOIL), (h, j + 1, TROD)):
                    P = clip([(i/S, lo), ((i + 1)/S, lo), ((i + 1)/S, hi), (i/S, hi)], f.uv if sum(f.uv[k-1][0]*f.uv[k][1] - f.uv[k][0]*f.uv[k-1][1] for k in range(len(f.uv))) > 0 else f.uv[::-1])
                    if len(P) > 2:
                        Q = [f.at(*q) for q in P]; n = (Q[1] - Q[0]).cross(Q[2] - Q[0]); bm = bms[mat]; bm.faces.new([bm.verts.new(q) for q in (Q if n.z > 0 else Q[::-1])])
    for mat, bm in bms.items():
        k = len(bm.verts); base = len(land.m.bm.verts)
        if k: land.m.add(bm, mat, smooth=False); land.m.bent.update((base + i, (None, (1, 1, 1))) for i in range(k))
        else: bm.free()
def loose(land, slot, F):
    """The handful of stones painted on the soil, each one set by hand: a big one, a middling one, crumbs."""
    for f, i, j, p in cells(F):
        r = land.r
        for u, v, s in ((.56, .76, .17), (.22, .32, .12), (.56, .20, .10), (.84, .14, .09), (.10, .86, .09), (.86, .56, .07)):
            q = f.at(i + u, j + v); s *= r.uniform(.85, 1.15); stone(land.m, (q.x, q.y, min(c.z for c in f.p) - .19 - s*.1), s, tinted('rock_grey', r.choice(ROCKS)), r.randint(1, 90), .72, r.uniform(0, 6))
def dry(land, slot, F):
    """A bare bush for every old shadow on the ground."""
    for f, i, j, p in cells(F): land.put('hd_dry_' + land.r.choice('abc'), (p.x + land.r.uniform(-.14, .14), p.y + land.r.uniform(-.14, .14), p.z - .2), land.r.uniform(0, 360), land.r.uniform(.88, 1.08), land.r.uniform(.84, 1.12))
def mouth(land, slot, F):
    """A cave's mouth: dark inside, a ring of single boulders round it."""
    a = pixels(slot); h, w = a.shape[:2]; r = land.r; hole = []
    for f in F:
        u, v = sum(q[0] for q in f.uv)/len(f.uv), sum(q[1] for q in f.uv)/len(f.uv); c = a[int((v % 1)*h) % h, int((u % 1)*w) % w]
        if c[3] > 110 and max(c[:3]) - min(c[:3]) < 24: hole.append(f); continue
        n = max(2, round(f.area*4))
        for i in range(n):
            if abs(f.n.z) > .9: continue
            p = f.p[0].lerp(f.p[len(f.p)//2], (i + .5)/n); land.m.ball(p, r.uniform(.24, .36), tinted('rock_grey', r.choice(ROCKS)), scale=(1, 1, .82), n=2, rough=.3, seed=r.randrange(99), smooth=False)
    land.faces(hole, 'flat__17110f')
def slabs(land, slot, F):
    """Flagstones, worn and with gaps, as the old picture lays them."""
    relief(land, slot, F, mat='dirt_path__ffffff', flat=True, up=.022, thick=.05, merge=14, least=6)
def cracks(land, slot, F):
    """A few hair cracks in the old runway, a shade darker than it; they stay where the old picture has cracks."""
    r = land.r; inside = lambda q: any(min(p.x for p in f.p) < q.x < max(p.x for p in f.p) and min(p.y for p in f.p) < q.y < max(p.y for p in f.p) for f in F)
    def run(q, way, n, wide):
        for k in range(n):
            way += r.uniform(-.6, .6); e = q + V((math.cos(way), math.sin(way), 0))*r.uniform(.14, .26)
            if not inside(e): return
            side = V((-math.sin(way), math.cos(way), 0)); a, b = wide*(1 - k/n), wide*(1 - (k + 1)/n) + .002
            land.m.quad([q - side*a, e - side*b, e + side*b, q + side*a], CRACK, smooth=False)
            if k == n//3: run(e, way + r.choice((-1, 1))*.9, n//2, wide*.6)
            q = e
    for f, i, j, p in cells(F):
        if r.random() < .16: run(V((p.x, p.y, p.z + .006)), r.uniform(0, 6.28), r.randint(6, 10), .016)
def screen(land, slot, F):
    """The airfield's fence of fired clay: posts, a coping, a foot, diagonal bars."""
    fence(tinted('plaster', '8a4c3c'), tinted('plaster', 'a8604c'), every=1.0, post=.11, rails=((.95, .09), (.08, .10)), fill='lattice', gap=.34, bar=.045, over=.02)(land, slot, F)
def woven(land, slot, F):
    """Carpets on the floor and on the walls: thick cloth, its pattern as the old picture has it, a hem round it."""
    relief(land, slot, F, mat='carpet__ffffff', flat=True, up=.035, thick=.04, merge=7, calm=.1)
    for f in F:
        lo, hi = (V(g(p[i] for p in f.p) for i in range(3)) for g in (min, max))
        if abs(f.n.z) < .5: n = f.n*.03; land.m.box(lo - V((.0, .0, .03)), hi + n + V((0, 0, .03)), 'carpet__5a3a2c', .01); land.m.cyl(V((lo.x, lo.y, hi.z + .03)) + f.n*.04, V((hi.x, hi.y, hi.z + .03)) + f.n*.04, .035, 'planks__8a5c30', 8, .005)
def counter(land, slot, F):
    """The cook's bench: pale panels below, a thick orange top with a wooden edge."""
    lo, hi = (V(g(p[i] for f in F for p in f.p) for i in range(3)) for g in (min, max)); m = land.m; m.box((lo.x + .07, lo.y + .07, -.12), (hi.x - .07, hi.y - .07, hi.z - .12), 'plaster__d8c8a8', .015); m.box((lo.x + .04, lo.y + .04, -.12), (hi.x - .04, hi.y - .04, .0), 'planks__8a6a48', .015)
    m.box((lo.x, lo.y, hi.z - .15), (hi.x, hi.y, hi.z - .06), 'planks__9a6430', .02); m.box((lo.x - .02, lo.y - .02, hi.z - .07), (hi.x + .02, hi.y + .02, hi.z), 'flat__d68a4c', .02)
    for i in range(3):
        y0, y1 = (lo.y + .12 + (hi.y - lo.y - .24)*(i + e)/3 for e in (.04, .96))
        for x in (lo.x + .07, hi.x - .07): m.box((x - .02, y0, .06), (x + .02, y1, hi.z - .2), 'plaster__ece0c4', .012)
def home(land):
    """The one room of the clay homes: boards, a brick sill at the door, thick clay walls with a round foot, a carved beam under the top."""
    m = land.m; clay, foot, edge = 'plaster__dca06c', 'plaster__b8683c', 'planks__8a5c30'; W = [(-15, 7), (-15, 14.1), (-14.5, 14.62), (-4.5, 14.62), (-4, 14.1), (-4, 7)]; z = -.12
    pave(m, [[(-15.05, 7), (-3.95, 7), (-3.95, 14.1), (-4.5, 14.66), (-14.5, 14.66), (-15.05, 14.1)]], z, boards(.34, 2.6, ['wood__' + c for c in ('b8853e', 'b07c38', 'c08e48', 'aa7634')])); m.box((-15.1, 6.95, -.4), (-3.9, 14.7, -.16), 'flat__5a3c20', 0)
    pave(m, [rect(-11, 6, -8, 7)], z, squares(.5, ['plaster__c07a50', 'plaster__b46e46', 'plaster__c88a5c'])); m.box((-11.1, 5.94, -.5), (-7.9, 7, -.16), 'flat__6a3c24', 0)
    for lo, hi, out, mat in ((-.3, 4.2, 0, clay), (-.14, .16, -.05, foot), (2.98, 3.46, -.13, edge), (3.10, 3.34, -.16, 'planks__a87440')): sweep(m, W, [(out, lo), (.34, lo), (.34, hi), (out, hi)], mat, soft=0 if not out else .02)
    coping(m, W, 4.2, foot, -.05, .40, .16, .03)
    for x in (-13, -11, -8, -6): m.box((x - .12, 14.2, 2.66), (x + .12, 14.66, 2.9), edge, .025, turn=True)
    for a, b in ((-15.3, -11.08), (-7.92, -3.7)): m.box((a, 6.84, -.5), (b, 7.02, -.02), foot, .03)
    for x in (-11.08, -7.92): m.box((x - .08, 5.94, -.5), (x + .08, 7.0, -.02), edge, .02)
RULES = [(r'm_h06_(kabe|yuka2?)', once(home)), (r'm_h06_(mat|tap2?)', woven), (r'm_h06_counter', counter),
    (r'out57_yuka01', ground(SOIL)), (r'out57_yuka02', ground(TROD)), (r'out57_yuka02b', border), (r'out57_yuka03', slabs), (r'out57_ishi1', loose), (r'out57_kusa02', drop), (r'out57_kusa03', dry),
    (r'out57_futa', tops), (r'out57_gake\w+', rock(FACE)), (r'out57_doukutu', mouth), (r'out57_kaidan', steps(tinted('planks', 'a8987c'))),
    (r'out57_michi0', ground(STRIP)), (r'out57_michi2', kerb(STRIP, 'plaster__9c9088', .14, .03)), (r'out57_michi3', cracks), (r'out57fence', screen), (r'out57saku', fence(tinted('planks', '6e5a34'), tinted('planks', '84703f'), every=1.0, post=.13, rails=((.72, .12),), round_=True, over=.0))]
