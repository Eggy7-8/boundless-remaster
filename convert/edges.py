"""Land beyond the end of the map, wherever the wide picture reaches past it: the piece at the edge goes on as in a mirror. Run after aspertia.py: python -X utf8 convert/edges.py
Writes extracted/game/edges.json (read by ARemasterGame::Build), trims extracted/meshes/map620.glb, draws pictures/edges_<zone>.png (what stays open is red)."""
import json, re, struct
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
from nitro import glb
ROOT = Path(__file__).resolve().parent.parent; FINE = 2      # cells to a tile
VALLEY = [445, 444, 446, 439, 437]; SEEN = 17, 9, 27, 17      # tiles seen, and a little more: north, south, and to each side at the far and at the near end, at 21:9; see Look in RemasterGame.cpp
HARBOUR = 28      # Castelia's

def triangles(mesh, kept={}):
    if mesh in kept: return kept[mesh]
    data = (ROOT / 'extracted/meshes' / (mesh + '.glb')).read_bytes(); n = struct.unpack_from('<I', data, 12)[0]; G = json.loads(data[20:20 + n]); body = data[28 + n:]; found = []
    def read(i):
        a = G['accessors'][i]; v = G['bufferViews'][a['bufferView']]; kind = {5126: '<f4', 5125: '<u4', 5123: '<u2', 5121: 'u1'}[a['componentType']]; wide = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        size = np.dtype(kind).itemsize*wide; step = v.get('byteStride', size); at = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        return np.stack([np.frombuffer(body, kind, wide, at + k*step) for k in range(a['count'])]) if step != size else np.frombuffer(body, kind, wide*a['count'], at).reshape(-1, wide)
    for m in G['meshes']:
        for p in m['primitives']:
            P = read(p['attributes']['POSITION']); I = read(p['indices']).reshape(-1, 3) if 'indices' in p else np.arange(len(P)).reshape(-1, 3); found.append(P[I].astype(float))
    kept[mesh] = np.concatenate(found) if found else np.zeros((0, 3, 3)); return kept[mesh]

def quarters(mesh):      # a big piece is cut into several models: map108, map108_1, ...
    return [mesh] + sorted(p.stem for p in (ROOT / 'extracted/meshes').glob(mesh + '_*.glb') if p.stem[len(mesh) + 1:].isdigit())

def mask(mesh, kept={}):      # which half tiles a piece of map covers, 48 tiles each way from its middle
    if mesh not in kept:
        n = 96*FINE; land = np.zeros((n, n), bool); tri = np.concatenate([triangles(m) for m in (quarters(mesh[:-1]) if mesh[-1] == '*' else [mesh])])      # *: with all its quarters
        for x, z in zip((tri[:, :, 0] + 48)*FINE - .5, (tri[:, :, 2] + 48)*FINE - .5):
            lx, hx, lz, hz = max(0, int(np.ceil(x.min()))), min(n - 1, int(x.max())), max(0, int(np.ceil(z.min()))), min(n - 1, int(z.max()))
            if lx > hx or lz > hz: continue
            gx, gz = np.meshgrid(np.arange(lx, hx + 1), np.arange(lz, hz + 1)); e = [(x[(i + 1) % 3] - x[i])*(gz - z[i]) - (z[(i + 1) % 3] - z[i])*(gx - x[i]) for i in range(3)]
            land[lz:hz + 1, lx:hx + 1] |= (np.minimum.reduce(e) >= -1e-6) | (np.maximum.reduce(e) <= 1e-6)
        kept[mesh] = land
    return kept[mesh]

def trim():      # the ranch's forest goes on 6 tiles past its map's side, which would hang over Route 20's gorge: only where there is no other land (its first 4 tiles) may it stay
    path = ROOT / 'extracted/meshes/map620.glb'; data = path.read_bytes(); n = struct.unpack_from('<I', data, 12)[0]; G = json.loads(data[20:20 + n]); body = data[28 + n:]; parts = []
    def read(i): a = G['accessors'][i]; k, w = {5126: '<f4', 5125: '<u4', 5121: 'u1'}[a['componentType']], {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]; return np.frombuffer(body, k, w*a['count'], G['bufferViews'][a['bufferView']]['byteOffset']).reshape(-1, w).tolist()
    def cut(shape, axis, at, way):      # the part of a polygon on one side of a line
        out = []
        for u, v in zip(shape, shape[1:] + shape[:1]):
            du, dv = (u[axis] - at)*way, (v[axis] - at)*way
            if du >= 0: out.append(u)
            if du*dv < 0: out.append([x + (y - x)*du/(du - dv) for x, y in zip(u, v)])
        return out
    for q in G['meshes'][0]['primitives']:
        P, U, C = (read(q['attributes'][k]) for k in ('POSITION', 'TEXCOORD_0', 'COLOR_0')); I = [i for i, in read(q['indices'])]; tris = []
        for k in range(0, len(I), 3):
            t = [P[i] + U[i] + C[i][:3] for i in I[k:k + 3]]; xs = [v[0] for v in t]
            if max(xs) - min(xs) < 3: shapes = [t] if sum(xs) < 48 or sum(v[2] for v in t) < -36 else []      # a tree stays whole or goes
            else: east = cut(t, 0, 16, 1); shapes = [cut(t, 0, 16, -1), cut(east, 2, -12, -1) if east else []]
            for w in shapes: tris += [[(tuple(v[:3]), tuple(v[3:5]), tuple(int(c) for c in v[5:]), None) for v in (w[0], w[j], w[j + 1])] for j in range(1, len(w) - 1)]
        parts.append((G['materials'][q['material']]['name'], tris))
    glb(path, parts, 1); mask.__defaults__[0].clear(); triangles.__defaults__[0].clear()

def solid(mesh, axis, way):      # how far the ground of a piece goes that way, from its middle: the last line that is nearly whole
    own = mask(mesh)[32*FINE:64*FINE] if axis else mask(mesh)[:, 32*FINE:64*FINE]; line = own.mean(1 - axis if not axis else 0); full = np.flatnonzero((line > .5) & (line > .95*line.max()))      # a lone place's ground may be shorter than its square
    return ((full.max() + 1 if way > 0 else full.min())/FINE - 48) if len(full) else None

def put(shape, mesh, x, z, fx, fz):      # its cover on the whole field; x, z: its middle, from the field's corner
    m = mask(mesh)[::fz, ::fx]; out = np.zeros(shape, bool); a, b = int(round((z - 48)*FINE)), int(round((x - 48)*FINE)); n = m.shape[0]
    t, l = max(0, -a), max(0, -b); h, w = min(n, shape[0] - a), min(n, shape[1] - b)
    if h > t and w > l: out[a + t:a + h, b + l:b + w] = m[t:h, l:w]
    return out

def field(zone, S):      # the pieces of map as they stand, and what is seen from where one can walk
    s = S[str(zone)]; pad = 64; shape = (s['h'] + 2*pad)*FINE, (s['w'] + 2*pad)*FINE; origin = lambda q: (96, 572) if q['zone'] == 445 else (q['x0'], q['z0'])
    parts = {}; land = np.zeros(shape, bool); seen = np.zeros(shape, bool)
    for q in [S[str(z)] for z in VALLEY] if zone in VALLEY else [s]:
        dx, dz = origin(q)[0] - origin(s)[0], origin(q)[1] - origin(s)[1]
        for m in q['models']:
            if m['mesh'].startswith('map') and not (zone in VALLEY and m['mesh'].endswith('_far')):
                k = m['mesh'], m['at'][0] + dx, m['at'][2] + dz, -1 if m.get('mirror') else 1, 1
                if k not in parts: parts[k] = m['at'][1]; land |= put(shape, k[0], k[1] + pad, k[2] + pad, *k[3:])
    walk = {(x, z) for z, row in enumerate(s['blocked']) for x, t in enumerate(row) if t != '#'}; north, south, far, near = SEEN
    turned = {(b[0], b[1]): b[2:5] for b in s.get('bend', [])}; bent = [turned[w] for w in walk if w in turned]; walk = {w for w in walk if w not in turned}      # where a street bends, a tile stands elsewhere and the camera is turned
    for d in np.arange(-north, south, 1/FINE):
        half = near + (far - near)*(-d + south)/(north + south); e = np.arange(-half, half, 1/FINE)
        for x, z, yaw in bent: c, n = np.cos(np.radians(yaw)), np.sin(np.radians(yaw)); a, b = ((z + d*c + e*n + pad)*FINE).astype(int), ((x - d*n + e*c + pad)*FINE).astype(int); on = (a >= 0) & (b >= 0) & (a < shape[0]) & (b < shape[1]); seen[a[on], b[on]] = True
    for d in np.arange(-north, south, 1/FINE):
        half = near + (far - near)*(-d + south)/(north + south); row = np.zeros(shape, int)
        for x, z in walk: row[int((z + .5 + d + pad)*FINE), int((x + .5 - half + pad)*FINE)] = 1
        run = int(2*half*FINE); total = np.cumsum(np.pad(row, ((0, 0), (run, 0))), 1); seen |= total[:, run:] - total[:, :-run] > 0
    return parts, land, seen, walk | {(int(x), int(z)) for x, z, _ in bent}, pad

def ground(parts, shape, pad):      # the cells of the map itself, 32 tiles square, without the trees that hang over its rim: a piece on them would lie over paths and houses
    out = np.zeros(shape, bool)
    for mesh, x, z, *_ in parts: a, b, r = int((z + pad)*FINE), int((x + pad)*FINE), 13*FINE; out[max(0, a - r):a + r, max(0, b - r):b + r] = True
    return out

def fill(zone, S):
    parts, land, seen, walk, pad = field(zone, S); real = ground(parts, land.shape, pad) & land; path = np.zeros(land.shape, bool); before = int((seen & ~land).sum()/FINE**2); added = []; whole = lambda m: re.fullmatch(r'map\d+', m)
    for x, z in walk: path[int((z - 1 + pad)*FINE):int((z + 2 + pad)*FINE), int((x - 1 + pad)*FINE):int((x + 2 + pad)*FINE)] = True      # no foreign tree on a path or beside it
    path &= land
    level = S[str(zone)].get('pitch') is None and 'bend' not in S[str(zone)]; pool = [(k[0] + '*', *k[1:], h, 1) for k, h in parts.items() if whole(k[0])]; tried = {}
    def reflections(p):
        mesh, x, z, fx, fz, high, deep = p
        for axis, way in ((0, -1), (0, 1), (1, -1), (1, 1)):
            if not level and (axis, way) == (0, 1): continue      # houses to the south would stand before the camera
            f = (fz, fx)[axis]; edge = solid(mesh, axis, way*f)
            yield (mesh, x + 32*way*axis, z + 32*way*(1 - axis), fx, fz, high, deep + 1)      # or the same again, a piece further
            if edge is not None: yield (mesh, x, z + 2*edge*f, fx, -fz, high, deep + 1) if not axis else (mesh, x + 2*edge*f, z, -fx, fz, high, deep + 1)
    while len(added) < 40:
        holes = seen & ~land; best = 0, None
        if holes.sum() < 2*FINE**2: break
        for p in pool:
            for r in reflections(p):
                if r not in tried: tried[r] = put(land.shape, r[0], r[1] + pad, r[2] + pad, r[3], r[4])
                won = (holes & tried[r]).sum(); score = won - .2*(land & seen & tried[r]).sum() - 2*(real & tried[r]).sum() - 10*(path & tried[r]).sum()
                if won >= 2*FINE**2 and score > best[0]: best = score, r      # better a hole than land over the map's own
        if not best[1]: break
        r = best[1]; land |= tried[r]; added.append(r); pool.append(r) if r[6] < 4 else None
    holes = seen & ~land; pic = np.zeros((*land.shape, 3), np.uint8); pic[land] = (40, 110, 60); pic[land & seen] = (90, 180, 110); pic[holes] = (230, 40, 40)
    for x, z in walk: pic[(z + pad)*FINE:(z + pad + 1)*FINE, (x + pad)*FINE:(x + pad + 1)*FINE] = (240, 230, 150)
    Image.fromarray(pic).save(ROOT / 'pictures' / f'edges_{zone}.png'); print(zone, 'open tiles in view:', before, '->', int(holes.sum()/FINE**2), 'with', len(added), 'pieces', flush=True)
    return zone, [dict(mesh=q, at=[x, round(h - .05*(deep - 1), 2), z], yaw=0, flip=[fx, fz]) for m, x, z, fx, fz, h, deep in added for q in quarters(m[:-1])]

if __name__ == '__main__':
    trim()
    S = json.loads((ROOT / 'extracted/game/scenes.json').read_text('utf8'))['scenes']; to = ROOT / 'extracted/game/edges.json'
    zones = [int(k) for k, s in S.items() if s['outside'] and k not in ('427', str(HARBOUR))]      # Aspertia's land goes on by hand, in aspertia.py
    with ProcessPoolExecutor(6) as pool: done = dict(pool.map(fill, zones, [S]*len(zones)))
    valley = {}      # its zones stand on one stage: all their pieces go to one of them, from its own corner
    for z in VALLEY:
        dx, dz = (96, 572) if z == 445 else (S[str(z)]['x0'], S[str(z)]['z0'])
        for m in done.pop(z): m['at'] = [m['at'][0] + dx - S['437']['x0'], m['at'][1], m['at'][2] + dz - S['437']['z0']]; valley[m['mesh'], *m['at'][::2], *m['flip']] = m
    done[HARBOUR] = [dict(mesh='map1054_24', at=[48 + 128*i, -.05, 48 + 96*k], yaw=0, flip=[4, 4]) for i in range(-5, 1) for k in range(-2, 5)]      # there the camera looks as far as the horizon: a plain piece of its sea, four times as large, all around
    done[437] = list(valley.values()); to.write_text(json.dumps({str(k): v for k, v in done.items() if v}))
