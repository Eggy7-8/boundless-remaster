"""What Castelia City has of its own: streets that bend (the ROM's rails), the Gym's three floors and its cocoons, the badges' pictures and the ship of the crossing. Used by aspertia.py."""
import math, struct
from nds import overlays
from nitro import Model, Textures

FX = lambda v: v/4096/16
# zone -> the ROM's rail file, chains of its lines in the order they are walked, the way they go on the screen (4 left, 3 down), and the tile of a chain's first step
RAILS = {28: (11, [([1, 2, 3, 5, 4], 4, (123, 9))], None),
         30: (12, [([11, 0, 13, 1], 3, (4, 18)), ([2, 14, 3], 3, (12, 21)), ([4, 15, 5], 3, (20, 21)), ([12, 6, 16, 7], 3, (29, 18))], None),
         66: (2, [([1, 3, 2, 0], 3, (6, 2)), ([5, 4, 6], 4, (19, 34))], None),      # Gear Station. shortcut: a closed ring, cut open in the north; when its trains are made
         36: (1, [([1, 0], 3, (16, 0))], 13.3)}      # the last: how far the camera is turned there, where it does not follow the way

CROWD = (52, 53)      # who fills the avenues

class Rails:
    """cells: tile -> (x, z, how the camera is turned there, height, free, line, front, side as the scripts count it)."""
    def __init__(s, rom, zone):
        file, chains, turned = RAILS[zone]; N = rom.narc('a/0/7/8'); d = N[file]; o = struct.unpack_from('<6I', d, 4); s.at = {}; s.cells = {}
        points = [tuple(FX(v) for v in struct.unpack_from('<3i', d, p + 48)) for p in range(o[1], o[2], 112)]
        lines = [struct.unpack_from('<6I', d, p) for p in range(o[2], o[3], 72)]; cameras = [struct.unpack_from('<I2H7i', d, p) for p in range(o[3], o[4], 36)]
        shapes = [struct.unpack_from('<I3i', d, p) for p in range(o[4], o[5], 36)]; tiles = []; d = N[file + 25]; p = 4
        for _ in lines: w, h = struct.unpack_from('<HH', d, p); tiles.append((w, h, struct.unpack_from('<%dI' % (w*h), d, p + 4))); p += 4 + w*h*4
        for chain, way, (x0, z0) in chains:
            step = 0
            for l in chain:
                a, b, key, shape, camera, _ = lines[l]; assert key == way; a, b = points[a], points[b]; w, h, kinds = tiles[l]; kind, *c = shapes[shape]; c = [FX(v) for v in c]
                for f in range(h):
                    t = f/h
                    if kind:       # round a middle
                        (r0, a0), (r1, a1) = ((math.hypot(q[0] - c[0], q[2] - c[2]), math.atan2(q[2] - c[2], q[0] - c[0])) for q in (a, b)); a1 = a0 + (a1 - a0 + math.pi) % (2*math.pi) - math.pi
                        r, g = r0 + (r1 - r0)*t, a0 + (a1 - a0)*t; x, z = c[0] + r*math.cos(g), c[2] + r*math.sin(g); s1 = math.copysign(1, a1 - a0); dx, dz = -math.sin(g)*s1, math.cos(g)*s1
                    else: n = math.hypot(b[0] - a[0], b[2] - a[2]); dx, dz = (b[0] - a[0])/n, (b[2] - a[2])/n; x, z = a[0] + (b[0] - a[0])*t, a[2] + (b[2] - a[2])*t
                    if turned is not None: yaw = turned
                    elif cameras[camera][0] in (5, 6): k = struct.unpack_from('<3i', N[file], o[3] + camera*36 + 12); yaw = math.degrees(math.atan2(FX(k[0]) - x, z - FX(k[2])))       # seen from outside the ring, towards its middle
                    elif way == 4: yaw = math.degrees(math.atan2(-dz, -dx))
                    else: yaw = math.degrees(math.atan2(-dx, dz))
                    for i in range(w):
                        side = i - w//2; tile = (x0 - step, z0 - side) if way == 4 else (x0 - side, z0 + step)
                        s.at[l, f, side] = tile; free = not kinds[f*w + i] >> 16 & 1
                        if tile not in s.cells or free: s.cells[tile] = (round(x - dz*side, 3), round(z + dx*side, 3), round(yaw, 2), round(a[1] + (b[1] - a[1])*t, 3), free, l, f, i)
                    step += 1
        s.way = way
    def tile(s, line, front, side): return s.at[line, front, (side ^ 0x8000) - 0x8000]
    def box(s, line, front, side, along, across):
        """x, z, width and depth of a door or trigger."""
        q = [s.tile(line, f, side + k & 0xFFFF) for f in (front, front + along - 1) for k in (0, across - 1)]; x, z = min(v[0] for v in q), min(v[1] for v in q)
        return x, z, max(v[0] for v in q) - x + 1, max(v[1] for v in q) - z + 1

def glows(tris, known):
    """The lamps of the painted light: one over each patch of it that hangs together."""
    heaps = []; out = known
    for t in tris:
        own = {tuple(round(c) for c in v[0]) for v in t}; mine = [h for h in heaps if h & own]; heaps = [h for h in heaps if not h & own] + [own.union(*mine)]
    box = [[(min(v[i] for v in h)/16, max(v[i] for v in h)/16) for i in range(3)] for h in heaps]
    for x, y, z in box:
        at = [round(sum(x)/2, 2), round(y[1] if y[1] > 1 else y[1] + 2.7, 2), round(sum(z)/2, 2)]
        if all(math.dist(at[::2], o[::2]) > 2 for o in out): out.append(at)

def quarters(parts, unit, side=64):
    """A model much wider than a piece of the map, in pieces of half that: Unreal's light goes round small things, but not round one so big."""
    P = [v[0] for tris in parts.values() for t in tris for v in t]
    if not P or max(max(p[i] for p in P) - min(p[i] for p in P) for i in (0, 2)) < side*unit: return [parts]
    out = {}
    for k, tris in parts.items():
        for t in tris: out.setdefault(tuple(int(sum(v[0][i] for v in t)/3 // (side*unit/2)) for i in (0, 2)), {}).setdefault(k, []).append(t)
    return [out[c] for c in sorted(out)]

# ---- Burgh's Gym: floors above one another, laid side by side as tiles ----
GYM, FLOOR, ROOM = 29, 10, 40      # tiles from one floor to the next: up, and side by side
def floors(model, grounds, props):
    """tile -> (kind, height) of all floors, and where each stands. The third floor's tiles are not in the map: they are read off its model."""
    grid = {}; cells = {}
    for k, g in enumerate(grounds):
        for (x, z), t in g.items(): grid[x + k*ROOM, z] = t
    top = set()
    for _, _, tris in Model(model).parts:
        for t in tris:
            P = [v[0] for v in t]
            if any(abs(p[1]/16 - 2*FLOOR) > .2 for p in P): continue
            for x in range(32):
                for z in range(32):
                    c = (x - 15.5)*16, (z - 15.5)*16; e = [(P[(i + 1) % 3][0] - P[i][0])*(c[1] - P[i][2]) - (P[(i + 1) % 3][2] - P[i][2])*(c[0] - P[i][0]) for i in range(3)]
                    if min(e) >= -1e-3 or max(e) <= 1e-3: top.add((x, z))
    for x, y, z in props:       # a cocoon takes 3 by 4 tiles
        if y == 2*FLOOR: top -= {(math.floor(x) + a, math.floor(z - .5) + b) for a in (-1, 0, 1) for b in (-2, -1, 0, 1)}
    grid.update({(x + 2*ROOM, z): ('.' if (x, z) in top else '#', 2*FLOOR) for x in range(32) for z in range(32)})
    cells.update({(x + k*ROOM, z): (x + .5, z + .5, 0) for k in range(3) for x in range(32) for z in range(32)}); return grid, cells

def cocoons(rom):
    """The Gym's own table of threads: from where, walking which way in, to where, walking which way out. A zone: the script that lands there, over in Burgh's room."""
    o = next(d for d in overlays(rom) if d.find(bytes([0, 16, 0, 16, 0, 11, 16, 10, 11, 0, 16, 2, 16, 10, 11])) > 0); p = o.find(bytes([0, 16, 0, 16, 0, 11, 16, 10, 11, 0, 16, 2])); out = []
    grid = lambda x, y, z: (x + y//FLOOR*ROOM, z)
    for i in range(8):
        v = o[p + i*18:p + i*18 + 18]; assert v[0] == v[9] == i, 'the table of cocoons'
        a, b = grid(*v[3:6]), grid(*v[6:9])
        if v[2]: out.append(dict(x=a[0], z=a[1], way=v[1] & 15, zone=488, land=4 if i == 4 else 5)); continue
        out += [dict(x=a[0], z=a[1], way=v[1] & 15, to=b, out=v[1] >> 4), dict(x=b[0], z=b[1], way=v[10] & 15, to=a, out=v[10] >> 4)]
    return out

def cameras(rom):
    """zone's number of a camera -> how far down it looks, how many tiles away it is."""
    d = rom.narc('a/0/5/9')[0]; return [(round(struct.unpack_from('<H', d, p + 4)[0]*360/65536, 1), struct.unpack_from('<I', d, p)[0]/16) for p in range(0, len(d), 44)]

def alone(im, shine):
    """A badge off its dark ground, which reaches it from the edge; its white shine becomes what one sees through."""
    W, H = im.size; p = im.load(); back = p[0, 0]
    if shine:
        for y in range(H):
            for x in range(W): p[x, y] = (255, 255, 255, max(0, min(255, (p[x, y][0] - back[0])*255//(255 - back[0]))))
        return im
    todo = [(x, y) for x in range(W) for y in (0, H - 1)] + [(x, y) for y in range(H) for x in (0, W - 1)]
    while todo:
        x, y = todo.pop()
        if 0 <= x < W and 0 <= y < H and p[x, y] == back: p[x, y] = (0, 0, 0, 0); todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    return im

def badges(rom, out):
    """ui/badges.png: a row for each badge, as its case shows it: dark, itself, glowing, white; and the case's two halves."""
    from PIL import Image
    N = rom.narc('a/1/1/6'); sheet = Image.new('RGBA', (256, 1024))
    for i, f in enumerate((17, 29, 33, 37, 41, 45, 49, 53)):
        T = Textures(N[f])
        for k in range(4):
            name = next(n for n in T.tex if n.lower() == 'badge_%02d.%d' % (i + 1, k + 1)); im = T.image(name, name + '_pl'); assert im.size == (64, 128), (name, im.size); sheet.paste(alone(im, k == 3), (k*64, i*128))
    sheet.save(out / 'badges.png')
    for name, tex in (('case', 'case_back'), ('lid', 'case_front16')): T.image(tex, tex + '_pl').save(out / ('badge_%s.png' % name))
