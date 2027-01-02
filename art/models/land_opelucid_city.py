"""Rules for Opelucid City's land: Black 2 (map74-77, 356-359 frozen), White 2 (map200-203, 352-355 frozen) and the route beside it (map71-73, 402-404 frozen).
The ground keeps every height and every picture's place; the frozen city is the same ground under frost, with sheets of ice over it."""
from terrain import *
from land_relief import beam, copies, fence, lines, patches, rows, steps, tinted
from room_parts import area, grow, slab
S_ = lambda c: 'metal_painted__' + c; up = V((0, 0, 1)); LINE = 'lamp__2aa4b0'
def solid(mat, down=.10, bevel=.03, side=None):
    """Lying faces joined to whole plates with a thickness: their top stays where it was."""
    def rule(land, slot, F):
        bm = bmesh.new(); u = bm.loops.layers.uv.new('u')
        for f in F:
            if f.n.z < .5: continue
            try: g = bm.faces.new([bm.verts.new(p) for p in f.p])
            except ValueError: continue
            for l in g.loops: l[u].uv = (l.vert.co.x/2, l.vert.co.y/2)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.01); bm.normal_update()
        for e in [e for e in bm.edges if e.is_boundary]:      # the plate's side, a little outward at its foot
            a, b = e.verts[0].co, e.verts[1].co; f = e.link_faces[0]; c = f.calc_center_median(); n = (b - a).cross(up).normalized(); n = n if n.dot(a - c) > 0 else -n; q = [a, b, b + n*bevel - up*down, a + n*bevel - up*down]
            if (q[1] - q[0]).cross(q[2] - q[0]).dot(n) < 0: q = q[::-1]
            land.m.quad([tuple(p) for p in q], side or mat, smooth=False)
        land.m.add(bm, mat, uv='keep', smooth=False)
    return rule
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
def banks(land, slot, F):
    """Where frost was painted thick: low crusts of ice, thinner at the border."""
    for f in F:
        if f.n.z < .5 or f.area < .3: continue
        P = [p.xy for p in f.p]; z = f.middle.z
        if max(p.z for p in f.p) - min(p.z for p in f.p) > .05: land.faces([f], 'op_ice__e8f4fc', up=.004); continue
        try: slab(land.m, grow([tuple(p) for p in P], -.05), z - .02, z + .03, 'op_ice__e8f4fc', .02)
        except (ValueError, ZeroDivisionError): pass
pair = lambda n, t, **k: [(f'c8_{n}', ground(t, own=True, **k)), (f'c8k_{n}', ground(t + '_ice', own=True, **k))]
RULES = [r for n, t in (('michi01b', 'op_plate'), ('michi02b', 'op_road'), ('michi03b', 'op_kerb'), ('michi01w', 'op_slab'), ('michi02w', 'op_cobble'), ('michi03w', 'op_coping'), (r'gake\w+', 'op_wall')) for r in pair(n, t)] + [
    (r'c8k?_michi01b_s|z8l[bw]_yuka', drop), (r'c8k?_dan01w', steps('op_slab')), (r'c8k_(michi|michinj)', ground('dirt_path__d4e4f0')), (r'c8k_yuka2', solid('op_ice', .14, .05, 'op_gem__c8e4f8')), (r'c8k_bigice03', banks),
    (r'c8_fence_b', light_fence()), (r'c8k_fence_b', light_fence(ice=True)), (r'c8k?_fence_b2', drop), (r'c8kb?_fence', fence(tinted('metal_painted', '84949c'), tinted('metal_painted', 'b8c8cc'), every=1.0, post=.11, rails=((.97, .10), (.06, .10)), fill='lattice', gap=.34, bar=.035)),
    (r'c8k_grass01ax', meadow), (r'c8k_ki02c', forest), (r'c8k_ki02[abd]x', drop), (r'c8k_plant01', rows(('hd_flowerbush_a', 'hd_flowerbush_a', 'hd_bush_a'))), (r'c8k_saku_01', copies('hd_barrier', side=False)),
    (r'r11_hibi01', patches('plaster__5c5a5c', up=.006)), (r'r11_kuzu01', patches('plaster__8c8a88', up=.02))]
