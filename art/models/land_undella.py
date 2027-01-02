"""Rules for Undella Town, its bay and Route 13: beaches and the shallow sea before them, the white terraces, palms, the red rocks towards the mountain."""
from terrain import *
from land_relief import *
from land_water import ways, level, ribbon
from land_mistralton import only
from land_routes import lawn
import terrain
DRY, WET = 'beach', 'beach__d8c4b0'; STONE = 'plaster__d6d2c8'
SEA = ((.84, 1.01, 'water__5fa8b4'), (.66, .84, 'water__3c9ab2'), (.42, .66, 'water__1f8db3'), (-.01, .42, 'water__0a81b3'))
def halve(P, a, b, c):
    """The part of P = [(u, v, place)] where a*u + b*v >= c."""
    R = []
    for p, q in zip(P[-1:] + P[:-1], P):
        s, t = a*p[0] + b*p[1] - c, a*q[0] + b*q[1] - c
        if s*t < 0: k = s/(s - t); R.append((p[0] + (q[0] - p[0])*k, p[1] + (q[1] - p[1])*k, p[2].lerp(q[2], k)))
        if t >= 0: R.append(q)
    return R
def bands(land, F, B, step=.25, wave=.045):
    """Faces cut along their picture's height v into bands (from, to, material) whose borders wander."""
    bms = {m: bmesh.new() for _, _, m in B}
    for f in F:
        U, W = [q[0] for q in f.uv], [q[1] for q in f.uv]; base = math.floor(min(W) + .01); way = lambda u, v: v if v < 0 or v > 1 else v + (lambda p: wave*math.sin(p.x*1.7 + p.y*1.1) + wave*.6*math.sin(p.x*3.9 - p.y*2.7))(f.at(u, base + v)); n = math.floor(min(U)/step)
        while n*step < max(U) - 1e-4:
            u0, u1 = n*step, (n + 1)*step; n += 1; C = halve(halve([(*q, p) for q, p in zip(f.uv, f.p)], 1, 0, u0), -1, 0, -u1)
            for lo, hi, mat in B:
                P = C
                for v, s in ((lo, 1), (hi, -1)):
                    if len(P) > 2: a, b = way(u0, v) + base, way(u1, v) + base; k = (b - a)/step; P = halve(P, -k*s, s, s*(a - k*u0))      # above the lower line, below the upper one
                if len(P) > 2: bm = bms[mat]; bm.faces.new([bm.verts.new(p[2]) for p in P])
    for mat, bm in bms.items():
        bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges); bm.normal_update(); down = [g for g in bm.faces if g.normal.z < 0]; bmesh.ops.reverse_faces(bm, faces=down); base = len(land.m.bm.verts); k = len(bm.verts)
        if k: land.m.add(bm, mat); land.m.bent.update((base + i, (None, (1, 1, 1))) for i in range(k))
def shallows(land, slot, F):
    """The sea over the sand: lighter towards the beach in steps, a white line where it ends and two thin ones farther out."""
    bands(land, F, SEA)
    L = list(ways(list(level(F, .885))))
    for i, P in enumerate(L):      # on the narrow sandbar two shores run side by side: thin lines there, or their foam hides the sand
        O = [(q, j if k == i else -99) for k, Q in enumerate(L) for j, q in enumerate(Q)][::3]; run, was = [], None
        for n, p in enumerate(P + [None]):
            now = None if p is None else any((p - q).length < .75 and abs(n - j) > 15 for q, j in O)
            if now != was and len(run) > 1: ribbon(land, run, .05 if was else .13, 3.0, .15, .05, .035, off=-.09 if was else 0)
            if now != was: run = run[-1:]
            run.append(p); was = now
    for v, wide, long, gap in ((.76, .055, 2.0, .9), (.58, .035, 1.4, 1.8)):
        for P in ways(list(level(F, v))): ribbon(land, P, wide, long, gap, .05, .035)
def slope(land, slot, F):
    """The outermost strip of the shallows hung above the open sea and threw a shadow line on it: its outer edge comes down to the water."""
    sea = max([p.z for s, G in land.S.items() if 'sea_mizu1' in s for f in G for p in f.p] or [-5.69]) + .004
    for f in F:
        low = min(v for _, v in f.uv)
        for p, (_, v) in zip(f.p, f.uv):
            if v < low + .1 and p.z < sea + .5: p.z = sea
    land.faces(F, SEA[3][2])
def beach(land, slot, F): bands(land, F, ((.45, 1.01, DRY), (-.01, .45, WET)), wave=.09)
def palms(land, slot, F):
    for f, i, j, p in cells(F): land.put('hd_palm_' + land.r.choice('abc'), p - V((0, 0, .10)), land.r.uniform(0, 360), land.r.uniform(.94, 1.08), land.r.uniform(.92, 1.14))
def slabs(mat, ku, kv): return lambda land, slot, F: land.faces(F, mat, True, uv=lambda q: (q[0]*ku, q[1]*kv))
RED = ('map88', 'map394', 'map395')
RULES = [
    (r'sea_zanami', shallows), (r'sea_zanami2', slope), (r'sea_simi_1', beach), (r'sea_jimen', ground(DRY)), (r'sea_asase02', ground(SEA[1][2])),
    (r'out18_tile01', slabs('villa_slab', .5, .5)), (r'out18_tile03', slabs('villa_tile', .5, .5)), (r'out18_tile06', slabs('villa_tile', 1, .5)), (r'out18_(tile0[2457]|gake0[12])', reliefs(depth=.014, merge=4, calm=.12, thick=.03, mat=STONE)), (r'out18_dan01', steps(tinted('plaster', 'bcb6aa'))),
    (r'out09g_saka', ground(tinted('dirt_path', 'cfb272'))), (r'18_michi_hibi', patches()), (r'michi03a', lawn('a0e078', True)),
    (r'ki04c', palms), (r'ki04[abd]x', drop), (r'out57_gake\w+', only(RED, rock(tinted('cliff_rock', '96523a'))))]

# ---- the villa's room on Route 13 (map849): walls with a coping, the lids over the outside dark as before (they keep the light out), calm stone
from land_rooms import wall, lit, relief_, floor
RULES = [(r'tg_h_kabe', lambda l, s, F: (relief_(l, s, lit(s, F)), wall(bare=True)(l, s, [f for f in F if max(p.z for p in f.p) > 3.5]))), (r'tg_h04', floor('stones', 2, 2, dim=.72)), (r'tg_h0[1-3]', lambda l, s, F: (relief_(l, s, lit(s, F)), l.faces([f for f in F if f not in lit(s, F)], 'flat__16181c')))] + RULES
