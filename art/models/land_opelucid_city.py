"""Rules for Opelucid City's land: Black 2 (map74-77, 356-359 frozen), White 2 (map200-203, 352-355 frozen) the route beside it (map71-73, 402-404 frozen), and the Gym's shaft (map867, map953, map953_1-5).
The ground keeps every height and every picture's place; the frozen city is the same ground under frost, with sheets of ice over it."""
from terrain import *
from land_relief import beam, copies, fence, lines, patches, reliefs, rows, steps, tinted
S_ = lambda c: 'metal_painted__' + c; up = V((0, 0, 1)); LINE = 'lamp__2aa4b0'
def sheet(mat, side, down=.27, out=.06):
    """The lying ice as whole plates with a thickness: the top stays where it was, the side goes down to the street, a little outward."""
    def rule(land, slot, F):
        bm = bmesh.new(); u = bm.loops.layers.uv.new('u')
        for f in F:
            if f.n.z < .5: continue
            try: bm.faces.new([bm.verts.new(p) for p in f.p])
            except ValueError: pass
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.01); bm.normal_update(); way = {}; E = []
        for e in [e for e in bm.edges if e.is_boundary]:
            l = e.link_loops[0]; a, b = l.vert, l.link_loop_next.vert; n = (b.co - a.co).cross(up).normalized(); E.append((a, b)); way.setdefault(a, []).append(n); way.setdefault(b, []).append(n)
        foot = {v: v.co + sum(N, V((0, 0, 0))).normalized()*out - up*down for v, N in way.items()}
        for a, b in E:
            if any(abs(a.co[i]) > 15.97 and abs(a.co[i] - b.co[i]) < .01 for i in (0, 1)): continue      # goes on in the next piece of land
            land.m.quad([tuple(p) for p in (foot[a], foot[b], b.co, a.co)], side, smooth=False); beam(land.m, a.co - up*.012, b.co - up*.012, .035, 'flat__e4f4fc', .030, 0)
        for f in bm.faces:
            for l in f.loops: l[u].uv = (l.vert.co.x/4, l.vert.co.y/4)
        land.m.add(bm, mat, uv='keep', smooth=False)
    return rule
def frozen_forest(land, slot, F):
    """The city's own firs; under ice their pictures have other names."""
    if not hasattr(land, 'crowns'): land.crowns = {(round(p.x), round(p.y)): 'hd_fir_' for s, G in land.S.items() if re.fullmatch(r'(c8k_)?ki02bx', key(s)) for f, i, j, p in cells(G)}
    forest(land, slot, F)
def light_fence(tint=None, ice=False):
    """Black 2's fence: a low steel wall, flat posts, a broad rail; the two lines of light come from their own slot."""
    A, B, C = (S_('5c7c94'), S_('8fb0bc'), S_('40586c')) if not ice else (S_('8cb0c8'), S_('dceef6'), S_('6c90ac'))
    def rule(land, slot, F):
        m = land.m; seen = set()
        for a, b, h in lines(F, .5):
            h = min(h, 2.38); L = (b - a).length; n = max(1, round(L)); d = (b - a)/L; T = lambda p: Matrix.Translation(p) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, 'Z')
            m.box((0, -.09, -.1), (L, .09, .52), C, .02, M=T(a)); m.box((-.01, -.12, .50), (L + .01, .12, .60), B, .02, M=T(a)); m.box((-.02, -.11, h - .30), (L + .02, .11, h - .02), A, .025, M=T(a)); m.box((-.02, -.13, h - .05), (L + .02, .13, h + .04), B, .02, M=T(a))
            for i in range(n + 1):
                p = a.lerp(b, i/n); k = (round(p.x*3), round(p.y*3))
                if k in seen: continue
                seen.add(k); m.box((-.10, -.10, .55), (.10, .10, h - .25), A, .02, M=T(p)); m.box((-.13, -.14, -.1), (.13, .14, .30), B, .02, M=T(p))
            for z in (1.12, 1.62): m.box((0, -.028, z - .035), (L, .028, z + .035), LINE if not ice else 'flat__8cc8dc', 0, M=T(a))
    return rule
def lights(land, slot, F):
    """The Gym's columns: dark steel, a round lamp in a ring in every field."""
    land.faces(F, 'metal_painted__3c424e'); N = lambda r: [(r*math.cos(math.pi*(i + .5)/4), r*math.sin(math.pi*(i + .5)/4)) for i in range(8)]
    for f, i, j, p in cells(F):
        flat = abs(f.n.z) > .5; k = .42 if flat else 1; t = V((1, 0, 0)) if flat else V((-f.n.y, f.n.x, 0)).normalized(); M = Matrix((t, f.n.cross(t), f.n)).transposed().to_4x4(); M.translation = p
        land.m.prism(N(.62*k), -.02, .012 if flat else .10, 'metal_painted__5c6678', 0 if flat else .02, axis='z', M=M); land.m.prism(N(.44*k), .01 if flat else .09, .02 if flat else .13, 'lamp__a8c8f0', 0, axis='z', M=M)
def balustrade(land, slot, F):
    """The band round the shaft: a dark hollow behind squat pillars between two ledges."""
    land.faces(F, 'flat__14161e')
    for f in F:
        t = V((-f.n.y, f.n.x, 0)).normalized(); z0, z1 = min(p.z for p in f.p), max(p.z for p in f.p); q = [p.dot(t) for p in f.p]; a, b = min(q), max(q); L = b - a; h = z1 - z0; o = f.middle; o = o + t*((a + b)/2 - o.dot(t)); o.z = z0
        M = Matrix((t, up.cross(t), up)).transposed().to_4x4(); M.translation = o; k = 1 if (up.cross(t)).dot(f.n) > 0 else -1; out = lambda x0, x1, d, y0, y1, c, e=.03: land.m.box((x0, min(0, k*d), y0), (x1, max(0, k*d), y1), c, e, M=M)
        out(-L/2, L/2, .34, 0, h*.10, S_('3c4250')); out(-L/2, L/2, .42, h*.09, h*.26, S_('6a6e7c')); out(-L/2, L/2, .40, h*.80, h*.92, S_('6a6e7c')); out(-L/2, L/2, .30, h*.90, h, S_('3c4250')); n = max(1, round(L/1.05))
        for i in range(n): x = L*((i + .5)/n - .5); out(x - .17, x + .17, .28, h*.24, h*.82, S_('565a68'), .05); out(x - .23, x + .23, .33, h*.24, h*.32, S_('6a6e7c'), .02); out(x - .23, x + .23, .33, h*.74, h*.81, S_('6a6e7c'), .02)
pair = lambda n, t, **k: [(f'c8_{n}', ground(t, own=True, **k)), (f'c8k_{n}', ground(t + '_ice', own=True, **k))]
RULES = [r for n, t in (('michi01b', 'op_plate'), ('michi02b', 'op_road'), ('michi03b', 'op_kerb'), ('michi01w', 'op_slab'), ('michi02w', 'op_cobble'), ('michi03w', 'op_coping'), (r'gake\w+', 'op_wall')) for r in pair(n, t)] + [
    (r'c8k?_michi01b_s|z8l[bw]_yuka', drop), (r'c8k?_dan01w', steps('plaster__b4c0ca')), (r'c8k_(michi|michinj)', ground('dirt_path__d4e4f0')), (r'c8k_yuka2', sheet('op_ice', 'op_gem__c8e4f8')), (r'c8k_bigice03', drop),      # the sheet's old sides
   
    (r'c8_fence_b', light_fence()), (r'c8k_fence_b', light_fence(ice=True)), (r'c8k?_fence_b2', drop), (r'c8kb?_fence', fence(tinted('metal_painted', '84949c'), tinted('metal_painted', 'b8c8cc'), every=1.0, post=.11, rails=((.97, .10), (.06, .10)), fill='lattice', gap=.34, bar=.035)),
    (r'c8k_grass01ax', meadow), (r'(c8k_)?ki02c', lambda l, s, F: (frozen_forest if any('c8k_' in k for k in l.S) else forest)(l, s, F)), (r'c8k_ki02[abd]x', drop), (r'c8k_plant01', rows(('hd_bush_a',))), (r'c8k_saku_01', copies('hd_barrier', side=False)),
    (r'r11_hibi01', patches('plaster__5c5a5c', up=.006)), (r'r11_kuzu01', patches('plaster__8c8a88', up=.02)),
    (r'(t312_)?sw_gym08_01', ground('op_gym', own=True)), (r'(t312_)?sw_gym08_02', ground('op_gym__8ca888', own=True)), (r'(t312_)?sw_gym08_03', ground('op_gym__7c90b4', own=True)),
    (r'(t312_)?sw_gym08_01c', lights), (r'(t312_)?sw_gym08_04', balustrade), (r'(t312_)?sw_gym08_zou', reliefs(solid=.18))]
