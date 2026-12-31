"""What the battle stages (stages_hd.py) are put together from. A Stage collects finished parts as plain arrays and writes one .glb; everything else is made with kit.Model.
Axes as in kit: x east, y NORTH (away from the battle's camera), z up. The camera stands at (0, -6.4, 2.3), looks north, 6 degrees down, 35 degrees high (BattleScreen.cpp EYE, LOW, NARROW)."""
import os, struct, sys, tempfile; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit, foliage, trees_more, terrain
from kit import *
import numpy as np
REAL = kit.OUT; TMP = tempfile.mkdtemp(prefix='stage_'); kit.OUT = TMP      # parts are saved like any model (corner shade, soft normals), read back and joined
for n in ('leaf_ramp', 'grass_ramp', 'kusa_ramp'): kit.SETS.setdefault(n, dict(metres=1, rough=.87))
SPOTS = [((-1.65, 0), 1.75), ((1.2, 7.6), 1.55)]; EYE = V((0, -6.4, 2.3))
U = V((0, 0, 1)); num = noise.noise
def smooth(a, b, x): t = min(1, max(0, (x - a)/(b - a))); return t*t*(3 - 2*t)
def wave(x, y, s=1, k=0): return num(V((x*s, y*s, 3.7 + k*5.3)))
def mix(a, b, t): return tuple(p + (q - p)*t for p, q in zip(a, b))
def free(x, y, more=0): return all(math.hypot(x - p[0], y - p[1]) > r + more for p, r in SPOTS)

def read(path):
    """A .glb as {slot: (places, normals, uv, colours, corners)}, in Blender's axes."""
    d = open(path, 'rb').read(); n = struct.unpack_from('<I', d, 12)[0]; j = json.loads(d[20:20 + n]); b = d[28 + n:]; R = {}
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; t = {5126: '<f4', 5125: '<u4', 5123: '<u2', 5121: 'u1'}[a['componentType']]; c = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4)[a['type']]; x = np.frombuffer(b, t, a['count']*c, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, c); return x.astype(float)/np.iinfo(x.dtype).max if a.get('normalized') else x
    for p in (p for m in j['meshes'] for p in m['primitives']):
        A = p['attributes']; P, N = (np.asarray(acc(A[k]), float)[:, [0, 2, 1]]*(1, -1, 1) for k in ('POSITION', 'NORMAL')); C = np.ones((len(P), 4)); c = acc(A['COLOR_0']) if 'COLOR_0' in A else C; C[:, :c.shape[1]] = c; q = acc(A['TEXCOORD_0']) if 'TEXCOORD_0' in A else np.zeros((len(P), 2)); R[j['materials'][p['material']]['name']] = (P, N, np.array(q, float), C, acc(p['indices']).astype(int).ravel())
    return R
def part(m, **k): m.save(**k); return read(f'{TMP}/{m.name}.glb')
def count(p): return sum(len(x[4]) for x in p.values())//3
def model(name, keep=1):
    """A finished model of the new world, with only a part of its triangles when it stands far away."""
    f = f'{REAL}/{name}.glb'
    if keep < 1:
        bpy.ops.import_scene.gltf(filepath=f); obs = [o for o in bpy.context.selected_objects if o.type == 'MESH']
        for o in obs: w = o.modifiers.new('d', 'DECIMATE'); w.ratio = keep
        f = f'{TMP}/{name}_{keep}.glb'; bpy.ops.export_scene.gltf(filepath=f, use_selection=True, export_apply=True, export_yup=True, export_image_format='NONE', export_vertex_color='ACTIVE')
        for o in obs: bpy.data.objects.remove(o)
    return read(f)

class Stage:
    def __init__(s, name, seed=3): clear(); s.name = name; s.r = random.Random(seed); s.S = {}; s.m = Model(name + '_own'); s.kinds = {}; s.feet = []
    def add(s, part, at=(0, 0, 0), yaw=0, size=1, high=None, light=1, tint=(1, 1, 1)):
        a = math.radians(yaw); R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]); k = np.array((size, size, high or size)); T = np.array((*(light*t for t in tint), 1))
        for n, (P, N, q, C, I) in part.items(): m = N/k @ R.T; s.S.setdefault(n, []).append((P*k @ R.T + np.array(tuple(at)), m/np.maximum(1e-9, np.linalg.norm(m, axis=1, keepdims=True)), q, C*T, I))
    def put(s, mesh, p, yaw=0, size=1, high=None):      # so that terrain.lip() can plant its tufts here
        if mesh not in s.kinds: s.kinds[mesh] = read(f'{REAL}/{mesh}.glb')
        s.add(s.kinds[mesh], p, yaw, size, high)
    def sheet(s, mat, xs, ys, high, ink, own=None):
        """Ground: a net over xs, ys; high(x, y) its height, ink(x, y) its colour (times the picture's)."""
        w = kit.SETS.get(mat.split('__')[0], {}).get('metres', 2); X, Y = np.meshgrid(xs, ys); n = X.shape; P = np.array([(x, y, high(x, y)) for x, y in zip(X.ravel(), Y.ravel())], float); Z = P[:, 2].reshape(n); gy, gx = np.gradient(Z, np.asarray(ys, float), np.asarray(xs, float)); N = np.dstack([-gx, -gy, np.ones(n)]).reshape(-1, 3); N /= np.linalg.norm(N, axis=1, keepdims=True)
        C = np.array([(*ink(x, y), 0 if mat.split('__')[0] != 'x' else 1) for x, y in P[:, :2]], float); i = np.arange(n[0]*n[1]).reshape(n); a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel(); I = np.stack([a, b, c, a, c, d], 1).ravel(); q = P[:, :2]/w*(1, -1); s.S.setdefault('HD_' + mat, []).append((P, N, q, C, I))
    def ribbon(s, mat, line, wide, high, ink=lambda x, y: (1, 1, 1), across=5, up=.012):
        """A path along points (x, y), wide(t) broad, lying on the ground."""
        L = [V((*p, 0)) for p in line]; w = kit.SETS.get(mat.split('__')[0], {}).get('metres', 2); P, C = [], []; edge = ([], [])
        for i, p in enumerate(L):
            d = (L[min(i+1, len(L)-1)] - L[max(i-1, 0)]).normalized(); e = V((d.y, -d.x, 0)); h = wide(i/(len(L)-1))/2
            for k in range(across + 1): q = p + e*h*(2*k/across - 1); q.z = high(q.x, q.y) + up; P.append(q); C.append((*ink(q.x, q.y), 0))
            for side, k in ((0, 0), (1, across)): edge[side].append((P[-across - 1 + k].copy(), e*(1 if side == 0 else -1)))
        P = np.array(P); n = across + 1; a = np.array([i*n + k for i in range(len(L)-1) for k in range(across)]); I = np.stack([a, a+1, a+n+1, a, a+n+1, a+n], 1).ravel(); s.S.setdefault('HD_' + mat, []).append((P, np.tile((0., 0, 1), (len(P), 1)), P[:, :2]/w*(1, -1), np.array(C, float), I)); return edge
    def flush(s, **k):
        """What was built into s.m so far becomes part of the stage, shaded by itself."""
        if s.m.bm.faces: s.add(part(s.m, **k))
        s.m = Model(s.name + '_own')
    def sky(s): wide, h = 160, 50; q = 2*wide/(h*3.2); s.S['clearing_sky'] = [(np.array([(-wide, 100, -4), (wide, 100, -4), (wide, 100, h - 4), (-wide, 100, h - 4)], float), np.tile((0., -1, 0), (4, 1)), np.array([(0, 1), (q, 1), (q, 0), (0, 0)], float), np.array([(.72, .72, .72, 1)]*4), np.array([0, 1, 2, 0, 2, 3]))]
    def save(s, most=300000):
        s.flush(floor=0); J = dict(asset=dict(version='2.0', generator='stages_hd.py'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name=s.name)], meshes=[dict(name=s.name, primitives=[])], materials=[], accessors=[], bufferViews=[], buffers=[]); B = bytearray(); total = 0
        def acc(x, kind, comp, **k):
            J['bufferViews'].append(dict(buffer=0, byteOffset=len(B), byteLength=x.nbytes)); J['accessors'].append(dict(bufferView=len(J['bufferViews']) - 1, componentType=comp, count=len(x), type=kind, **k)); B.extend(x.tobytes()); B.extend(b'\0'*(-len(B) % 4)); return len(J['accessors']) - 1
        for n, L in s.S.items():
            at = np.cumsum([0] + [len(x[0]) for x in L]); P, N, q, C = (np.concatenate([x[i] for x in L]) for i in range(4)); I = np.concatenate([x[4] + a for x, a in zip(L, at)]); P, N = (x[:, [0, 2, 1]]*(1, 1, -1) for x in (P, N)); P = P.astype('<f4'); total += len(I)//3; J['materials'].append(dict(name=n, doubleSided=True))
            J['meshes'][0]['primitives'].append(dict(attributes=dict(POSITION=acc(P, 'VEC3', 5126, min=P.min(0).tolist(), max=P.max(0).tolist()), NORMAL=acc(N.astype('<f4'), 'VEC3', 5126), TEXCOORD_0=acc(q.astype('<f4'), 'VEC2', 5126), COLOR_0=acc((np.clip(C, 0, 1)*65535).round().astype('<u2'), 'VEC4', 5123, normalized=True)), indices=acc(I.astype('<u4').reshape(-1, 1), 'SCALAR', 5125), material=len(J['materials']) - 1))
        J['buffers'] = [dict(byteLength=len(B))]; t = json.dumps(J).encode(); t += b' '*(-len(t) % 4); open(f'{REAL}/{s.name}.glb', 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(B)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(B), 0x004E4942) + B)
        print(f'STAGE {s.name}: {total} triangles, {len(s.S)} materials: ' + ' '.join(f'{n}={sum(len(x[4]) for x in L)//3}' for n, L in s.S.items()), flush=True); assert total <= most, 'too many triangles'

# ---- plants, nearer and further
def leaf_few(bm, uv, at, out, side, length, width, droop, tone, bent, middle, lay):
    """foliage.leaf with four triangles."""
    up = out.cross(side).normalized(); mid = at + out*length*.55 - U*length*.22*droop; v = [bm.verts.new(p) for p in (at, mid - side*width*.5 - up*width*.08, mid + up*width*.10, mid + side*width*.5 - up*width*.08, at + out*length*(1 - .2*droop) - U*length*.9*droop)]; row = dict(zip(v, (0, .55, .5, .55, 1)))
    for a, b, c in ((0, 3, 2), (0, 2, 1), (4, 2, 3), (4, 1, 2)):
        f = bm.faces.new((v[a], v[b], v[c]))
        for l in f.loops: l[uv].uv = (min(.985, max(.015, tone + .10*row[l.vert] - .04)), lay)
    for x in v: n = x.co - middle; n.z *= .75; q = .50 + .50*row[x]; bent[x] = ((n.normalized()*.72 + up*.42).normalized(), (q, q + .02*(1 - row[x]), q + .06*(1 - row[x])))
def leaves(m, bm, bent, sway, mat='leaf_ramp'):
    base = len(m.bm.verts); N = [bent[v] for v in bm.verts]; m.add(bm, mat, uv='keep', sway=sway)
    for i, n in enumerate(N): m.bent[base + i] = n
def tree(name, seed=1, height=6.6, radius=2.2, trunk=1.5, tiers=5, near=2, bend=.15, warm=0):
    """Black 2's bell of hanging leaves, big enough to stand beside a Pokemon. near: 2 every leaf, 1 fewer, 0 for the far hills."""
    m = Model(name); r = random.Random(seed); bark = 'bark__b8946e'; put = foliage.leaf if near == 2 else leaf_few; per = (11, 18, 26)[near]; lean = V((r.uniform(-bend, bend), r.uniform(-bend, bend), 0)); bow = lambda z: lean*(z/trunk)**2 if z < trunk else lean*(2*z/trunk - 1)
    if near:
        q = .085*height; m.tube([bow(z) + U*(z - .1) for z in (0, trunk*.12, trunk*.35, trunk*.7, trunk, trunk + 1.2)], [q*.80, q*.62, q*.50, q*.45, q*.47, q*.30], bark, 12 if near == 2 else 7)
        for i in range(7 if near == 2 else 4):
            a = i*2*math.pi/(7 if near == 2 else 4) + r.uniform(-.25, .25); d = V((math.cos(a), math.sin(a), 0)); w = V((-d.y, d.x, 0))*r.uniform(-.16, .16); L = r.uniform(1.5, 2.3)*q*1.15; m.tube([d*q*.30 + U*q*1.5, d*q*.62 + U*q*.72, d*L*.62 + w + U*q*.26, d*L + w*2.2 - U*.06], [q*.34, q*.30, q*.20, q*.06], bark, 8 if near == 2 else 5)
        if near == 2:
            for i in range(4): a = i*1.571 + r.random(); d = V((math.cos(a), math.sin(a), 0)); m.tube([bow(trunk*.8) + U*trunk*.8, bow(trunk) + d*.45 + U*(trunk + .35), bow(trunk) + d*radius*.6 + U*(trunk + .8)], [q*.28, q*.20, q*.08], bark, 6)
    crown = height - trunk; W = {4: [.86, 1, .84, .52], 5: [.86, 1.0, .95, .78, .50], 6: [.80, .96, 1, .90, .70, .42]}[tiers]; mid = bow(trunk + crown*.4) + U*(trunk + crown*.40); bm = bmesh.new(); uv = bm.loops.layers.uv.new('u'); bent = {}; core = []
    for k in range(tiers):
        z0 = trunk + crown*(k + .10)/(tiers + .1); R = radius*W[k]*r.uniform(.95, 1.05); H = crown/tiers; tone = k/(tiers - 1); c = bow(z0) + V((r.uniform(-.1, .1), r.uniform(-.1, .1), 0))*radius*.5; core.append((R*.70, z0 + H*.26, c)); near and core.append((R*.55, z0 + H*.92, c))
        rows = [(1.02, .42, .6, 1), (.86, .70, .8, 1), (.62, .90, .95, 1), (.34, 1.02, 1, 1.12)]
        for q, (dz, dr, n, ln) in enumerate(rows if near else rows[1::2]):
            q = q if near else 1 + 2*q; n = max(6, round(per*W[k]*n)); off = r.random()*6.28; lump = r.random()*6.28
            for i in range(n):
                a = off + (i + r.uniform(-.25, .25))*2*math.pi/n; out = V((math.cos(a), math.sin(a), 0)); side = V((-out.y, out.x, 0)); puff = 1 + .07*math.sin(3*a + lump) + .04*math.sin(5*a + lump*2); w = 2*math.pi*R*dr/n*r.uniform(1.2, 1.5); L = min(R*.46, radius*(.34 if near == 2 else .40))*ln*r.uniform(.88, 1.14)
                put(bm, uv, c + out*(R*dr*puff - L*.62) + U*(z0 + H*dz + r.uniform(-.05, .05)*H), (out + U*(.18 - .12*q)).normalized(), side, L, w, r.uniform(.5, .8), tone*.62 + .10 + warm + (.12, .04, .06, .18)[q] + r.uniform(-.04, .04), bent, mid, r.random())
    top = trunk + crown*.94; c = bow(top); n = 9 if near == 2 else 6
    for i in range(n*2 if near else n):
        a = i*2*math.pi/n + (.3 if i < n else .7); k = 1 if i < n else .6; out = V((math.cos(a), math.sin(a), .22)).normalized(); put(bm, uv, c + U*(top + (-.03 if i < n else .03)), out, V((-math.sin(a), math.cos(a), 0)), radius*.36*k, radius*.36*k, .55, min(.95, .88 + warm + r.uniform(-.04, .04)), bent, mid, r.random())
    leaves(m, bm, bent, lambda p: min(1, max(0, (p.z - trunk*.9)/height))); sides = (6, 7, 10)[near]; rings = [(core[0][0]*.4, core[0][1] - .1, core[0][2])] + core + [(radius*.18, top, c)]; b = bmesh.new(); Q = [[b.verts.new(q + U*z + V((math.cos(t), math.sin(t), 0))*R) for t in (2*math.pi*i/sides for i in range(sides))] for R, z, q in rings]
    for x, y in zip(Q, Q[1:]): [b.faces.new((x[i], x[(i+1) % sides], y[(i+1) % sides], y[i])) for i in range(sides)]
    b.faces.new(Q[0][::-1]); b.faces.new(Q[-1]); m.add(b, 'flat__0d4440', shade=.25); return part(m, floor=0, reach=.8, ao=1 if near == 2 else 0)
def bush(name, seed, near=1, tone=.24):
    """1.7 wide, 1.1 high: heaps of the trees' own leaves."""
    m = Model(name); r = random.Random(seed); bm = bmesh.new(); uv = bm.loops.layers.uv.new('u'); bent = {}; keep = trees_more.leaf; trees_more.leaf = foliage.leaf if near > 1 else leaf_few
    for p, s in ((V((0, 0, .50)), .62), (V((-.52, .06, .34)), .44), (V((.55, -.05, .32)), .42), (V((.10, -.36, .26)), .36)): trees_more.crown(bm, uv, bent, p, s*r.uniform(.92, 1.08), r, tone, .8 if near else .4, .85); m.ball(p - U*.05, s*.66, 'flat__0d4038', n=2 if near else 1, shade=.25)
    trees_more.leaf = keep; leaves(m, bm, bent, lambda p: min(1, max(0, p.z/1.2))*.6); return part(m, floor=0, ao=0)
def fern(name, seed, height=.62, n=13, mat='kusa_ramp', tone=.22, wide=.10, spread=.34):
    m = Model(name); r = random.Random(seed); bm = bmesh.new(); uv = bm.loops.layers.uv.new('u'); bent = {}
    for i in range(n): a = i*2.4 + r.uniform(-.4, .4); d = spread*math.sqrt((i + .5)/n); h = height*r.uniform(.6, 1.05); foliage.blade(bm, uv, V((math.cos(a)*d*.4, math.sin(a)*d*.4, 0)), a, h, wide*r.uniform(.8, 1.2), h*r.uniform(.35, .95)*(.4 + d/spread), tone + r.uniform(-.12, .14), bent, 3)
    leaves(m, bm, bent, lambda p: min(1, max(0, p.z/height)), mat); return part(m, ao=0)
def rock(name, seed, mat='rock_grey', n=3, moss=None, flat=.72, lumps=3):
    """Round stones grown together, 2 wide; moss: a cushion of turf on top."""
    m = Model(name); r = random.Random(seed)
    for i in range(lumps):
        s = (1, .62, .5, .4)[i]; p = V((0, 0, .28)) if not i else V((r.choice((-1, 1))*r.uniform(.62, .9), r.uniform(-.6, .2), .12)); sc = (r.uniform(.95, 1.2), r.uniform(.8, 1), flat*r.uniform(.9, 1.15)); m.ball(p, s, mat, scale=sc, n=n if not i else n - 1, rough=.34, seed=seed*3 + i)
        if moss and i < 2: m.ball(p + U*s*sc[2]*.36, s*.80, moss, scale=(sc[0], sc[1], sc[2]*.80), n=n - 1, rough=.30, seed=seed*3 + i)
    return part(m, floor=0, reach=.8)
def wood(s, kinds, spots, high, light=lambda x, y: 1, size=(.88, 1.12), foot=.05):
    """Trees at spots, each on the ground; their feet are remembered for the ground's shade."""
    for x, y in spots:
        k = s.r.uniform(*size); q = light(x, y); s.add(s.r.choice(kinds), (x, y, high(x, y) - foot), s.r.uniform(0, 360), k, k*s.r.uniform(.92, 1.1), q if isinstance(q, (int, float)) else 1, (1, 1, 1) if isinstance(q, (int, float)) else q); s.feet.append((x, y, 2.3*k))
def rows(r, y0, y1, x0, x1, step, skip=lambda x, y: False):
    """Uneven rows, no pattern: (x, y)."""
    y = y0; L = []
    while y <= y1:
        x = x0 + r.random()*step
        while x < x1:
            p = (x + r.uniform(-.2, .2)*step, y + r.uniform(-.35, .35)*step)
            if abs(p[0]) < .85*(p[1] + 6.4) + 7 and not skip(*p): L.append(p)      # what no camera sees is not there
            x += step*r.uniform(.78, 1.25)
        y += step*.86
    return L
def shade_of(feet, x, y):
    q = 1
    for a, b, w in feet:
        d = (x - a)**2 + (y - b)**2
        if d < w*w: q = min(q, .58 + .42*smooth(.1, 1, math.sqrt(d)/w))
    return q
def spread(near, far, step, more=1.22):
    """Lines of a net: fine from near[0] to near[1], wider and wider up to far[0] and far[1]."""
    a, b = near; L = list(np.arange(a, b + step/2, step)); q = step
    while L[-1] < far[1]: q *= more; L.append(min(L[-1] + q, far[1]))
    q = step
    while L[0] > far[0]: q *= more; L.insert(0, max(L[0] - q, far[0]))
    return L
def cliff(s, line, foot, high, mat='cliff_rock', turf='grass', deep=1.5, seed=1):
    """A rock face along points (x, y) (solid to the left, walking along it), with a lip of turf; foot(x, y) its lower edge."""
    land = terrain.Land(f'cliff{seed}'); F = []; T = []
    for (ax, ay), (bx, by) in zip(line, line[1:]):
        n = max(1, round(math.hypot(bx - ax, by - ay)/2)); d = V((bx - ax, by - ay, 0)).normalized(); o = V((d.y, -d.x, 0))
        for i in range(n):
            a, b = (V((ax + (bx - ax)*t, ay + (by - ay)*t, 0)) for t in (i/n, (i + 1)/n)); za, zb = foot(a.x, a.y) - .4, foot(b.x, b.y) - .4; ta, tb = high(a.x, a.y), high(b.x, b.y); F.append(terrain.Face([a + U*za, b + U*zb, b + U*tb, a + U*ta], [(0, 0), (1, 0), (1, 1), (0, 1)], [(1,)*4]*4)); T.append((a + U*ta, b + U*tb, o))
    land.cliffs[mat] = (mat, F, deep); terrain.cliffs(land)
    if turf:
        for a, b, o in T: terrain.lip(land, a, b, o, .42, .10, .20, turf, False)
    s.add(part(land.m, ao=0))

# ---- a picture from the battle's camera
def look_from(name, out, eye=(0, -6.4, 2.3), down=6, yaw=0, w=1376, h=576, sun=3.4):
    clear(); bpy.ops.import_scene.gltf(filepath=f'{REAL}/{name}.glb'); sc = bpy.context.scene
    for m in bpy.data.materials:
        n = m.name.split('.')[0]
        if n.startswith('HD_'): kit.look(m); continue
        m.use_nodes = True; t = m.node_tree; t.nodes.clear(); e = t.nodes.new('ShaderNodeEmission'); o = t.nodes.new('ShaderNodeOutputMaterial'); i = t.nodes.new('ShaderNodeTexImage'); f = f'{ROOT}/art/world/sky/{n}.png'; i.image = bpy.data.images.load(f if os.path.exists(f) else f'{ROOT}/extracted/textures/{n}.png'); t.links.new(i.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], o.inputs[0])
    c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera = c; c.location = eye; c.rotation_euler = (math.radians(90 - down), 0, math.radians(-yaw)); c.data.sensor_fit = 'VERTICAL'; c.data.angle_y = math.radians(35); c.data.clip_end = 400
    l = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); sc.collection.objects.link(l); l.data.energy = sun; l.data.color = (1, .95, .87); l.data.angle = .02; l.rotation_euler = V((.62, .45, -.643)).to_track_quat('-Z', 'Y').to_euler(); W = bpy.data.worlds.new('w'); sc.world = W; W.use_nodes = True; W.node_tree.nodes['Background'].inputs[0].default_value = (.45, .62, .88, 1); W.node_tree.nodes['Background'].inputs[1].default_value = .75
    for (x, y), high in ((SPOTS[0][0], 2.3), (SPOTS[1][0], 2.6)): b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=3, radius=1); me = bpy.data.meshes.new('p'); b.to_mesh(me); o = bpy.data.objects.new('p', me); o.scale = (.45, .3, high/2); o.location = (x, y, high/2); sc.collection.objects.link(o)      # where the two stand
    sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 16; sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x = w; sc.render.resolution_y = h; sc.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)
