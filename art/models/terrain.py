"""Makes the new land out of an old map piece: reads extracted/meshes/mapNNN.glb, and for every material there is a rule (RULES below) that says what is made in its place.
  convert/blend.sh art/models/terrain.py map279 map280       (outputs extracted/hd/meshes/mapNNN.glb and extracted/hd/places/mapNNN.json: what stands on it, drawn as copies)
Rules live in this file and in land_*.py beside it (each has RULES = [(pattern, function)], asked before those here).
A rule gets (land, slot, faces); faces: list of Face. It adds parts to land.m (a kit.Model), or land.put(...). What has no rule is kept as it was and named in the output."""
import glob, importlib, json, os, re, struct, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import numpy as np
PLACES = ROOT + '/extracted/hd/places'

class Face:
    """A flat piece: corners p (x east, y north, z up), its picture's coordinates uv (v up, one unit = one picture), colours c."""
    def __init__(s, p, uv, c): s.p, s.uv, s.c = p, uv, c; n = V((0, 0, 0)); [n.__iadd__((p[i] - p[0]).cross(p[i+1] - p[0])) for i in range(1, len(p) - 1)]; s.n = n.normalized(); s.area = n.length/2
    @property
    def middle(s): return sum(s.p, V((0, 0, 0)))/len(s.p)
    def at(s, u, v):
        """The place in space of a point of the picture."""
        if not hasattr(s, 'base'): q = s.uv; s.base = max(((0, i, j) for i in range(1, len(q) - 1) for j in range(i + 1, len(q))), key=lambda k: abs((q[k[1]][0]-q[0][0])*(q[k[2]][1]-q[0][1]) - (q[k[2]][0]-q[0][0])*(q[k[1]][1]-q[0][1])))      # three corners that are not in one line
        (a, b, c), (d, e, f) = [s.uv[i] for i in s.base], [s.p[i] for i in s.base]; m = (b[0]-a[0])*(c[1]-a[1]) - (c[0]-a[0])*(b[1]-a[1]); x = ((u-a[0])*(c[1]-a[1]) - (c[0]-a[0])*(v-a[1]))/(m or 1e-9); y = ((b[0]-a[0])*(v-a[1]) - (u-a[0])*(b[1]-a[1]))/(m or 1e-9); return d + (e - d)*x + (f - d)*y
    def holds(s, u, v):
        r = 0; q = s.uv
        for i in range(len(q)): a, b = q[i], q[(i+1) % len(q)]; k = (b[0]-a[0])*(v-a[1]) - (b[1]-a[1])*(u-a[0]); r |= 1 if k > 1e-5 else 2 if k < -1e-5 else 0
        return r != 3
def key(slot): return re.sub(r'_\d+[a-z]$', '', re.sub(r'^[a-z]\d+_', '', slot))

def read(path):
    """{slot: [Face, ...]}; triangles that belong together are put together again where it is easy (quads)."""
    d = open(path, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20+n]); b = d[28+n:]; R = {}
    def acc(i): a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; t = {5126: '<f4', 5125: '<u4', 5123: '<u2', 5121: 'u1'}[a['componentType']]; c = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4)[a['type']]; return np.frombuffer(b, t, a['count']*c, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, c).tolist()
    for me in j['meshes']:
        for p in me['primitives']:
            A = p['attributes']; P = [V((x, -z, y)) for x, y, z in acc(A['POSITION'])]; U = [(u, 1 - v) for u, v in (acc(A['TEXCOORD_0']) if 'TEXCOORD_0' in A else [(0, 0)]*len(P))]; C = acc(A['COLOR_0']) if 'COLOR_0' in A else [(1, 1, 1, 1)]*len(P); I = [i[0] for i in acc(p['indices'])]
            T = [I[i:i+3] for i in range(0, len(I), 3)]; F = []; i = 0
            while i < len(T):
                t = T[i]; f = Face([P[k] for k in t], [U[k] for k in t], [C[k] for k in t]); i += 1
                if f.area < 1e-6: continue
                if i < len(T):      # the next one completes it to a quad?
                    g = T[i]; both = [k for k in t if k in g]; other = [k for k in g if k not in t]
                    if len(both) == 2 and len(other) == 1:
                        h = Face([P[k] for k in g], [U[k] for k in g], [C[k] for k in g]); a = [k for k in t if k not in both][0]; q = t.index(a); r = [a, t[(q+1) % 3], other[0], t[(q+2) % 3]]
                        if h.area > 1e-6 and h.n.dot(f.n) > .9999:
                            big = max(1e-9, abs((U[t[1]][0]-U[t[0]][0])*(U[t[2]][1]-U[t[0]][1]) - (U[t[2]][0]-U[t[0]][0])*(U[t[1]][1]-U[t[0]][1])))
                            if big > 1e-7 and (f.at(*U[other[0]]) - P[other[0]]).length < .02: F.append(Face([P[k] for k in r], [U[k] for k in r], [C[k] for k in r])); i += 1; continue
                F.append(f)
            R.setdefault(j['materials'][p['material']]['name'], []).extend(F)
    return R

def cells(faces):
    """Every whole picture on the faces: (face, column, row, its middle), each place once."""
    seen = set()
    for f in faces:
        if abs(sum(f.uv[i-1][0]*f.uv[i][1] - f.uv[i][0]*f.uv[i-1][1] for i in range(len(f.uv)))) < 1e-4: continue
        us, vs = [u for u, _ in f.uv], [v for _, v in f.uv]
        for i in range(math.floor(min(us) + .01), math.ceil(max(us) - .01)):
            for j in range(math.floor(min(vs) + .01), math.ceil(max(vs) - .01)):
                if f.holds(i + .5, j + .5):
                    p = f.at(i + .5, j + .5); k = tuple(round(c, 1) for c in p)
                    if k not in seen: seen.add(k); yield f, i, j, p
def bases(faces, least=.3):
    """Fences: the lines they stand on, as (a, b, height); panels that follow each other in one line are joined, posts and thin ends left out."""
    L = []
    for f in faces:
        if abs(f.n.z) > .5: continue
        d = V((-f.n.y, f.n.x, 0)).normalized()
        if d.x < -.01 or (abs(d.x) <= .01 and d.y < 0): d = -d
        P = sorted(f.p, key=lambda p: p.dot(d)); w = P[-1].dot(d) - P[0].dot(d)
        if w < least: continue
        a = min((p for p in P if p.dot(d) - P[0].dot(d) < .02), key=lambda p: p.z); b = min((p for p in P if P[-1].dot(d) - p.dot(d) < .02), key=lambda p: p.z); h = max(p.z for p in P if p.dot(d) - P[0].dot(d) < .02) - a.z
        if h > .15: L.append([a.copy(), b.copy(), h])
    done = False
    while not done:
        done = True; R = []
        for a, b, h in L:
            d = (b - a).normalized()
            for r in R:
                e = (r[1] - r[0]).normalized()
                if d.dot(e) < .995: continue
                off = a - r[0]; side = off - e*off.dot(e)
                if side.length > .14: continue      # front and back of the same fence are one
                s0, s1, n = off.dot(e), (b - r[0]).dot(e), (r[1] - r[0]).length
                if s0 > n + .12 or s1 < -.12: continue
                p, q = r[0], r[0] + e*n; r[0], r[1] = p + e*min(0, s0), p + e*max(n, s1); r[2] = max(h, r[2]); done = False; break
            else: R.append([a, b, h])
        L = R
    return L
def groups(faces, gap=.12):
    """Faces that stand together, as (faces, low corner, high corner)."""
    B = [([f], V(min(p[i] for p in f.p) for i in range(3)), V(max(p[i] for p in f.p) for i in range(3))) for f in faces]; done = False
    while not done:
        done = True; R = []
        for g in B:
            for r in R:
                if all(g[1][i] <= r[2][i] + gap and r[1][i] <= g[2][i] + gap for i in range(3)):
                    r[0].extend(g[0]); r[1][:] = [min(a, b) for a, b in zip(r[1], g[1])]; r[2][:] = [max(a, b) for a, b in zip(r[2], g[2])]; done = False; break
            else: R.append(g)
        B = R
    return B

class Land:
    def __init__(s, name): s.name = name; s.m = Model(name); s.places = {}; s.r = random.Random(name); s.cliffs = {}; s.lips = []; s.grass = []; s.late = []
    def put(s, mesh, p, yaw=0, size=1, high=None): s.places.setdefault(mesh, []).append([round(p[0], 3), round(p[2], 3), round(-p[1], 3), round(yaw % 360, 1), round(size, 3), round(high or size, 3)])
    def faces(s, faces, mat, own=False, up=0, uv=None):
        """The same faces with a new surface. own: keep the picture's own place (for patterns), else it lies on the world in metres."""
        bm = bmesh.new(); u = bm.loops.layers.uv.new('u')
        for f in faces:
            g = bm.faces.new([bm.verts.new(p + V((0, 0, up))) for p in f.p])
            q = f.uv; flat = own and not uv and abs(sum(q[i-1][0]*q[i][1] - q[i][0]*q[i-1][1] for i in range(len(q)))) < .012*f.area; t = V((1, 0, 0)) if abs(f.n.z) > .92 else V((-f.n.y, f.n.x, 0)).normalized(); w = V((0, 1, 0)) if abs(f.n.z) > .92 else f.n.cross(t)      # one stripe of the old picture drawn out over a face would smear: the texture lies in metres there
            for l, q, p in zip(g.loops, f.uv, f.p): l[u].uv = (p.dot(t)/2, p.dot(w)/2) if flat else uv(q) if uv else q
        if not own and not uv:      # ground: joined and laid from above, so gentle slopes have no hard borders
            size = SETS.get(mat.split('__')[0], {}).get('metres', 2); bm.normal_update()
            for g in bm.faces:
                n = g.normal; t = V((1, 0, 0)) if abs(n.z) > .6 else V((-n.y, n.x, 0)).normalized(); w = V((0, 1, 0)) if abs(n.z) > .6 else n.cross(t)
                for l in g.loops: l[u].uv = (l.vert.co.dot(t)/size, l.vert.co.dot(w)/size)
            bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if v.link_faces[0].normal.z > .6], dist=.004)
        base = len(s.m.bm.verts); n = len(bm.verts); s.m.add(bm, mat, uv='keep'); s.m.bent.update((base + i, (None, (1, 1, 1))) for i in range(n))      # big faces: shade in their few corners would spread over all of them

def lip(land, a, b, out, hang, thick=.10, wave=.10, mat='grass', tufts=True):
    """The turf's rounded edge from a to b: comes forward (out) and hangs down a little, wavy, with real thickness."""
    a, b = V(a), V(b); L = (b - a).length; n = max(1, round(L/.12)); bm = bmesh.new(); rows = []; z = V((0, 0, 1))
    for i in range(n + 1):
        p = a.lerp(b, i/n); w = .5 + .9*noise.noise(V((p.x*2.3, p.y*2.3, p.z*1.1 + 5))) + .55*noise.noise(V((p.x*6.1, p.y*6.1, 9))); w = max(0, w); h = hang*(.55 + wave*8*w); o = .07 + wave*w
        rows.append([bm.verts.new(q) for q in (p - out*.10 + z*.012, p + out*(o*.55) + z*(thick*.30), p + out*o - z*(thick*.05), p + out*(o*1.12) - z*h*.55, p + out*(o*.86) - z*h, p + out*.0 - z*h*.6)])
    for r, q in zip(rows, rows[1:]):
        for k in range(5): bm.faces.new((r[k], r[k+1], q[k+1], q[k]))
    if bm.faces:
        bm.normal_update()
        if sum(f.normal.z for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    land.m.add(bm, mat)
    for i in range(round(L*2.2) if tufts else 0):
        p = a.lerp(b, land.r.random()) + out*.06; land.put('hd_tuft_' + land.r.choice('abc'), p - V((0, 0, .02)), land.r.uniform(0, 360), land.r.uniform(.55, .95))

# ---- the rules
def ground(mat, own=False, **k): return lambda land, slot, F: land.faces(F, mat, own, **k)
def meadow(land, slot, F):
    land.faces(F, 'grass'); land.grass += [f for f in F if f.n.z > .75]
def drop(land, slot, F): pass
def forest(land, slot, F):
    """Roots of a tree; its crown's slot says which kind it is."""
    if not hasattr(land, 'crowns'):
        land.crowns = {}
        for k, kind in ((r'ki02bx', 'hd_fir_'), (r'54ki02bx', 'hd_oak_')):
            for s, G in land.S.items():
                if re.fullmatch(k, key(s)):
                    for f, i, j, p in cells(G): land.crowns[round(p.x), round(p.y)] = kind
    for f, i, j, p in cells(F):
        near = [land.crowns[q] for q in ((round(p.x) + a, round(p.y) + b) for a in (0, -1, 1) for b in (0, -1, 1)) if q in land.crowns]; kind = 'hd_oak_' if key(slot).startswith('54') else near[0] if near else 'hd_tree_'
        land.put(kind + land.r.choice('ab' if kind == 'hd_oak_' else 'abc'), p + V((land.r.uniform(-.2, .2), land.r.uniform(-.14, .2), -.19)), land.r.uniform(0, 360), land.r.uniform(.90, 1.14), land.r.uniform(.86, 1.16))
def rock(mat='cliff_rock', deep=1.0):
    def rule(land, slot, F): land.cliffs.setdefault(mat, (mat, [], deep))[1].extend(F)
    return rule
cliff = rock()
def cliff_top(land, slot, F):
    cliff(land, slot, F)
    for f in F: land.lips.append(f)
def flowers(kind, many=3, up=0):
    def rule(land, slot, F):
        for f, i, j, p in cells(F):
            for k in range(many): q = f.at(i + land.r.uniform(.2, .8), j + land.r.uniform(.2, .8)); land.put(kind + land.r.choice('ab'), q - V((0, 0, up)), land.r.uniform(0, 360), land.r.uniform(.8, 1.15))
    return rule
def tall_grass(land, slot, F):
    shade = [f for s, G in land.S.items() if re.fullmatch('kusa_ec1s', key(s)) for f in G]; spots = {(math.floor(f.middle.x), math.floor(f.middle.y)) for f in shade}      # the tiles of the dark kind have pictures of their own
    for f, i, j, p in cells(F):
        kind = 'hd_kusa_dark_' if (math.floor(p.x), math.floor(p.y)) in spots else 'hd_kusa_'
        s = min((f.at(i + 1, j) - f.at(i, j)).length, 1)
        for k in range(4): q = f.at(i + .25 + .5*(k % 2) + land.r.uniform(-.09, .09), j + .25 + .5*(k//2) + land.r.uniform(-.09, .09)); land.put(kind + land.r.choice('ab'), q - V((0, 0, .12)), land.r.uniform(0, 360), s*land.r.uniform(.92, 1.12))
def tufts(land, slot, F):
    for f, i, j, p in cells(F):
        for k in range(3): q = f.at(i + land.r.uniform(.2, .8), j + .1); land.put('hd_tuft_' + land.r.choice('abc'), V((q.x, q.y + land.r.uniform(-.2, .2), min(c.z for c in f.p) - .19)), land.r.uniform(0, 360), land.r.uniform(.9, 1.4))
def water(land, slot, F): land.faces(F, 'water')
def path_edge(land, slot, F):
    """Grass over a path's border: the picture's upper half is grass."""
    land.faces(F, 'dirt_path')
    for a, b, out in edges(F): lip(land, a, b, out, .03, .07, .14)
def edges(F, side=1):
    """The borders of the pictures' upper (side=1) edge, joined: (a, b, the way down the picture)."""
    for f in F:
        n = len(f.p)
        for i in range(n):
            (u0, v0), (u1, v1) = f.uv[i], f.uv[(i+1) % n]
            if abs(v0 - v1) < .01 and abs(v0 - max(v for _, v in f.uv)) < .01 and abs(u0 - u1) > .01:
                a, b = f.p[i], f.p[(i+1) % n]; d = f.middle - (a + b)/2; along = (b - a).normalized(); d -= along*d.dot(along); yield a, b, d.normalized()
def lamp(land, slot, F):
    for g, lo, hi in groups(F): land.put('hd_lamp', ((lo.x + hi.x)/2, (lo.y + hi.y)/2, lo.z))
def planter(land, slot, F):
    """A wooden box with a foot, full of earth; the flowers come with kadan02."""
    for g, lo, hi in groups(F):
        m = land.m; w = 'planks__8a6f4c'; h = hi.z; x0, x1, y0, y1, z = lo.x, hi.x, lo.y, hi.y, lo.z; t = .07
        m.box((x0+.03, y0+.03, z+.06), (x1-.03, y0+t, h-.03), w, .012); m.box((x0+.03, y1-t, z+.06), (x1-.03, y1-.03, h-.03), w, .012); m.box((x0+.03, y0+t, z+.06), (x0+t, y1-t, h-.03), w, .012); m.box((x1-t, y0+t, z+.06), (x1-.03, y1-t, h-.03), w, .012)
        for a in ((x0, x1, y0, y0+t+.02), (x0, x1, y1-t-.02, y1), (x0, x0+t+.02, y0+t, y1-t), (x1-t-.02, x1, y0+t, y1-t)): m.box((a[0], a[2], h-.06), (a[1], a[3], h), 'planks__b0946a', .015)
        for x in (x0, x1 - .1):
            for y in (y0, y1 - .1): m.box((x, y, z), (x + .1, y + .1, h - .02), 'planks__6b5238', .015)
        m.box((x0+t, y0+t, h-.14), (x1-t, y1-t, h-.09), 'flat__5a4030', 0)
def planted(land, slot, F):
    for g, lo, hi in groups(F, .3):
        A = max(.2, (hi.x-lo.x))*max(.2, (hi.y-lo.y)); n = max(4, round(A*16))
        for k in range(n): land.put('hd_flowers_' + land.r.choice('abcd'), (land.r.uniform(lo.x+.16, hi.x-.16), land.r.uniform(lo.y+.16, hi.y-.16), lo.z - .10), land.r.uniform(0, 360), land.r.uniform(.75, 1.0))
def ornate(land, slot, F):
    """Aspertia's teal railing: posts, two rails, bars, and a ring in the middle of each panel."""
    m = land.m; c = 'metal_painted__2f7f8c'; light = 'metal_painted__4aa0ac'; up = V((0, 0, 1)); posts = set()
    for a, b, h in bases(F):
        L = (b - a).length; h = min(h, 1.0); n = max(1, round(L/1.0)); d = (b - a)/L; side = V((-d.y, d.x, 0))
        for i in range(n + 1):
            p = a.lerp(b, i/n); k = (round(p.x*4), round(p.y*4), round(p.z))
            if k in posts: continue
            posts.add(k); m.box(p + V((-.055, -.055, 0)), p + V((.055, .055, h + .03)), c, .014); m.box(p + V((-.075, -.075, 0)), p + V((.075, .075, .09)), c, .015); m.box(p + V((-.075, -.075, h + .02)), p + V((.075, .075, h + .06)), light, .012); m.ball(p + up*(h + .10), .05, light, n=2)
        for z, r in ((h, .036), (h*.80, .018), (.13, .022)): m.cyl(a + up*z, b + up*z, r, light if z == h else c, 8, .006)
        for i in range(n):
            p0, p1 = a.lerp(b, i/n), a.lerp(b, (i+1)/n); mid = (p0 + p1)/2; R = .15; zc = h*.47
            ring = [mid + d*math.cos(t)*R + up*(zc + math.sin(t)*R) for t in (2*math.pi*k/16 for k in range(17))]; m.tube(ring, .016, light, 6)
            for t in (.18, .30, .70, .82): p = p0.lerp(p1, t); m.cyl(p + up*.13, p + up*h*.8, .012, c, 6, 0)
            m.cyl(mid + up*.13, mid + up*(zc - R), .012, c, 6, 0); m.cyl(mid + up*(zc + R), mid + up*h*.8, .012, c, 6, 0)
            for s in (-1, 1): m.cyl(mid + d*s*R + up*zc, mid + d*s*.30*L/n*.98 + up*zc, .012, c, 6, 0)
def railing(mat, h=None, **k):
    def rule(land, slot, F):
        for a, b, z in bases(F): land.m.rail(a, b, min(h or z, 1.1), mat, **k)
    return rule
def pickets(land, slot, F):
    m = land.m
    for a, b, h in bases(F):
        L = (b - a).length; d = (b - a)/L; yaw = math.atan2(d.y, d.x); n = max(1, round(L/.19)); T = Matrix.Translation(a) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(-math.atan2(b.z - a.z, (b - a).xy.length), 4, 'Y'); w = L/n; k = dict(M=T)
        for z in (.18, h*.62): m.box((0, .015, z - .03), (L, .045, z + .03), 'planks__d8d8d2', .01, **k)
        for i in range(n): x = (i + .5)*w; q = w*.40; m.prism([(x-q, .02), (x+q, .02), (x+q, h - .08), (x+q*.5, h - .01), (x, h + .01), (x-q*.5, h - .01), (x-q, h - .08)], -.02, .02, 'planks__f4f4ee', .01, **k)
RULES = [
    (r'grass01ax|siba01|d2grass01ax', meadow), (r'michi01b', ground('dirt_path')), (r'michi01a', path_edge),
    (r'ki02c|54ki02c|C12_ki02', forest), (r'ki0[23][abd]x|54ki02[abd].*|C12_ki01', drop), (r'kisetu_yuki', drop), (r'ue_grass0[01]', tufts),
    (r'gake1_1', cliff_top), (r'gake1_\w+|gake01a2?|yamagake01|c12_gake01|dansa01a|gake_futa', cliff), (r'hana01_1', flowers('hd_flowers_', 3)), (r'kisetu_hana', flowers('hd_flowers_', 4)),
    (r'kusa_ec3s?', tall_grass), (r'kusa_ec[12]s?', drop), (r'ike01|sea_mizu1|kawa_soko', water), (r'C12_ight', lamp), (r'C12_l_hikari', drop), (r'C12_kadan01', planter), (r'C12_kadan02|c12_flower', planted),
    (r'c12_tesuri', ornate), (r'c12_tesuri02', railing('metal_painted__c4c8cc')), (r'C12_saku01', pickets)]
sys.modules['terrain'] = sys.modules[__name__]      # land_*.py say 'from terrain import *'
for f in sorted(glob.glob(os.path.dirname(os.path.abspath(__file__)) + '/land_*.py')): RULES = importlib.import_module(os.path.basename(f)[:-3]).RULES + RULES

def cliffs(land):
    """All rock faces of one material as one: cut fine, pushed into round boulders in layers, dark in the joints; the borders stay where they were."""
    for mat, F, deep in land.cliffs.values():
        bm = bmesh.new()
        for f in F:
            try: bm.faces.new([bm.verts.new(p) for p in f.p])
            except ValueError: pass
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.02); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); size = .17 if len(F) < 400 else .21 if len(F) < 1200 else .27
        for _ in range(8):
            long = [e for e in bm.edges if e.calc_length() > size*1.5]
            if not long: break
            bmesh.ops.subdivide_edges(bm, edges=long, cuts=1, use_grid_fill=True)
        u = bm.loops.layers.uv.new('u'); bm.normal_update(); size = SETS.get(mat.split('__')[0], {}).get('metres', 2)*2      # the drawn stones lie on the wall as it was, before it is pushed about, turned by eighths only, so that they stay whole
        for f in bm.faces:
            n = f.normal; flat = abs(n.z) > .72; a = round(math.atan2(n.y, n.x)/(math.pi/4))*math.pi/4; t = V((1, 0, 0)) if flat else V((-math.sin(a), math.cos(a), 0)); up = V((0, 1, 0)) if flat else V((0, 0, 1))
            for l in f.loops: l[u].uv = (l.vert.co.dot(t)/size, l.vert.co.dot(up)/size)
        bmesh.ops.triangulate(bm, faces=bm.faces); bm.normal_update()
        far = {v: 0 for v in bm.verts if v.is_boundary}; ring = list(far)      # how far from the border, in steps
        for k in range(1, 3):
            nxt = []
            for v in ring:
                for e in v.link_edges:
                    w = e.other_vert(v)
                    if w not in far: far[w] = k; nxt.append(w)
            ring = nxt
        move, dark = {}, {}
        for v in bm.verts:
            p = v.co; q = V((p.x*.8, p.y*.8, p.z*1.35 + .35*noise.noise(p*.5))); d, _ = noise.voronoi(q + V((3, 7, 1))); lump = min(1, (d[1] - d[0])*1.7); lump = math.sqrt(lump*(2 - lump)); layer = noise.noise(V((p.x*.25, p.y*.25, p.z*2.1))); fine = noise.noise(p*3.1)
            t = min(1, far.get(v, 3)/2); n = V((v.normal.x, v.normal.y, v.normal.z*.35)); calm = .25 if v.normal.z > .9 else 1; move[v] = n*deep*calm*((.20*lump + .12*layer - .10)*t); dark[v] = .30*(1 - lump)**1.5*t*calm
        for v, d in move.items(): v.co += d
        order = [dark[v] for v in bm.verts]; base = len(land.m.bm.verts); land.m.add(bm, mat, uv='keep'); land.m.bm.verts.ensure_lookup_table()
        for i, x in enumerate(order): land.m.bm.verts[base + i][land.m.dark] = x
    for a, b, out in edges(land.lips):
        o = V((out.x, out.y, 0))
        if o.length < .05: f = next(f for f in land.lips if a in f.p); o = V((f.n.x, f.n.y, 0))
        if o.length > .01: lip(land, a, b, o.normalized(), .20, .10, .12)
def scatter(land, many=1.3):
    """Short tufts over the meadows, thicker in drifts."""
    for f in land.grass:
        for i in range(1, len(f.p) - 1):
            a, b, c = f.p[0], f.p[i], f.p[i+1]; area = (b - a).cross(c - a).length/2; n = area*many; n = int(n) + (land.r.random() < n % 1)
            for _ in range(n):
                x, y = land.r.random(), land.r.random(); x, y = (1 - x, 1 - y) if x + y > 1 else (x, y); p = a + (b - a)*x + (c - a)*y
                if noise.noise(V((p.x*.35, p.y*.35, 2))) + land.r.random()*.6 > .12: land.put('hd_tuft_' + land.r.choice('abc'), p - V((0, 0, .015)), land.r.uniform(0, 360), land.r.uniform(.5, .95))

def build(name):
    land = Land(name); S = land.S = read(f'{ROOT}/extracted/meshes/{name}.glb'); kept = []
    for slot, F in S.items():
        rule = next((r for p, r in RULES if re.fullmatch(p, key(slot), re.I)), None)
        if rule: rule(land, slot, F)
        else: keep(land, slot, F); kept.append(slot)
    cliffs(land); scatter(land); [f(land) for f in land.late]
    if not land.m.bm.faces: land.m.box((0, 0, -40), (.01, .01, -39.99), 'flat__808080', 0)      # only the old sky was in it; the place keeps its file
    ob = land.m.save(ao=1 if len(land.m.bm.verts) < 2e5 else 0, floor=-99); os.makedirs(PLACES, exist_ok=True); json.dump(land.places, open(f'{PLACES}/{name}.json', 'w')); open(f'{PLACES}/{name}.bin', 'wb').write(b''.join(struct.pack('<32si', k.encode(), len(L)) + np.array(L, '<f4').tobytes() for k, L in land.places.items())); print(f'LAND {name}: {sum(map(len, land.places.values()))} things on it; without a rule of their own (made by measure): {" ".join(sorted({key(k) for k in kept})) or "none"}', flush=True); return ob
def keep(land, slot, F):
    """No rule of its own: made by measure (land_relief.py)."""
    sys.modules['land_relief'].anything(land, slot, F)
if __name__ == '__main__':
    import traceback; bad = []
    for n in sys.argv[sys.argv.index('--') + 1:]:      # one piece with a fault does not stop the others
        try: clear(); build(n)
        except Exception: traceback.print_exc(); bad.append(n)
    if bad: print('FAILED', *bad, flush=True); sys.exit(1)
