"""Opelucid Gym's dragon heads (zone 121) out of the code that drives them (overlay 99) and its files a/1/6/0: the rides, where the rider and the carried trainers are in every picture, the floors that the tile grid lacks, and the five dragons as skins on moving bones. Run after aspertia.py (it empties materials.json) and before overpass.py, which takes the floors from here, and the import.

    python -X utf8 convert/dragons.py ROM"""
import json, math, struct, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import nitro
from nds import Rom, overlays
from nitro import Model, Textures, U16, U32, block, table

OUT = Path(__file__).parent.parent/'extracted'; ZONE, CODE, FILES, UNIT = 121, 99, 'a/1/6/0', 16
PLACES, FLOORS, PATHS, LIT, CUTS, RIDES = 0x21EFC34, 0x21EFCC0, 0x21EFBFC, 0x21EFD20, 0x21EFE7C, 0x21EFFFC
MODELS = {14: 15, 0: 4, 1: 5, 2: 6, 3: 7}      # the hero's dragon, the other one's four parts, and the file that moves each. 16-20 and 8-13 are its pictures' own: smoke, roar, arrows
SMOKE = ('dra_kemuri', 'dra_sakebi')           # shortcut: left out, the game puffs its own dust; when the ROM's clouds are wanted, files 8, 11, 16 and 17 say when they show
ARROWS = {'yaji_up': 0, 'yaji_down': 1, 'yaji_left': 2, 'yaji_right': 3}      # in the order of V4000-4003
STAIR = [(46, 0), (39, 4), (33, 6), (31, 6)]   # rail file 4: from the hall up to the first head, one tile wide, x 15

def code(rom): return list(overlays(rom))[CODE], struct.unpack_from('<I', rom.d, struct.unpack_from('<I', rom.d, 0x50)[0] + 32*CODE + 4)[0]

def floors(rom):
    """[x, z, tile, height] of the floors of levels 2 and 3, as the overlay lays them, and of the stair."""
    d, ram = code(rom); out = {}
    for i in range(12):
        x, z, w, h, high = struct.unpack_from('<4BI', d, FLOORS - ram + i*8); out.update({(x + a, z + b): high/65536 for a in range(w) for b in range(h)})
    points = [(z*65536 + 32768, y*65536) for z, y in STAIR]; f = rom.narc('a/0/7/8')[4]; a, b = struct.unpack_from('<2I', f, 8); own = {struct.unpack_from('<3i', f, p + 48) for p in range(a, b, 112)}
    assert all((15*65536 + 32768, y, z) in own for z, y in points[:3]), 'the stair is not where it was'
    for (z0, y0), (z1, y1) in zip(STAIR, STAIR[1:]): out.update({(15, z): round(y0 + (y1 - y0)*(z0 - z)/(z0 - z1), 3) for z in range(z0 - 1, z1 - 1, -1)})
    return [[x, z, '.', y] for (x, z), y in sorted(out.items())]

def skin(d, move):
    """-> sections, corners [bone, place, normal, uv], colours, triangles, and every bone's matrix in every picture."""
    from opening import joints, pose
    mats = {}; frames, nodes = joints(move); real = nitro.apply; nitro.apply = lambda m, v: (tuple(v), m)      # a corner keeps its own place and the bone it hangs on
    try: models = [Model(d, pose(d, nodes, f)) for f in range(frames)]
    finally: nitro.apply = real
    few = models[::37]; bones = {}; rows = []; sections = []; corners = []; ink = []; order = []; T = Textures(d)
    for k, (mat, _, tris) in enumerate(models[0].parts):
        M = models[0].materials[mat]
        if M['tex'].startswith(SMOKE): continue
        arrow = ARROWS.get(M['name'], -1); paints = []
        for tex in (['in31_dansa.2', 'in31_dansa.1'] if arrow >= 0 else [M['tex']]):       # dark, lit
            im = T.image(tex, tex + '_pl' if arrow >= 0 else M['pal']).convert('RGBA'); kind = 'cutout' if 0 in im.getchannel('A').tobytes() else 'opaque'; key = 'dragon_%s_%d%s' % (''.join(c if c.isalnum() else '_' for c in tex), M['wrap'], kind[0]); paints.append(key)
            im.save(OUT/'textures'/(key + '.png')); mats[key] = dict(kind=kind, sides=M['cull'], alpha=1, wrap=[('clamp', 'mirror' if M['wrap'] >> 2 + i & 1 else 'wrap')[M['wrap'] >> i & 1] for i in (0, 1)], glow=1.0 if arrow >= 0 and tex[-1] == '1' else 0.0, billboard=False, size=im.size)
        seen = {}; first = len(corners); start = len(order)
        for t, tri in enumerate(tris):
            N = nitro.normal([(real(v[0][1], v[0][0]),) for v in tri])
            for c, (at, uv, colour, _) in enumerate(tri):
                key = tuple(tuple(round(x, 4) for x in m.parts[k][2][t][c][0][1]) for m in few)
                if key not in bones: bones[key] = len(rows); rows.append((k, t, c))
                R = at[1]; n = [sum(R[r*4 + a]*N[r] for r in range(3)) for a in range(3)]; long = math.hypot(*n) or 1      # back into the bone's own directions
                v = (bones[key], *at[0], *(round(x/long, 4) for x in n), *uv)
                if (v, colour) not in seen: seen[v, colour] = len(corners); corners.append(v); ink.append((*colour, 255))
                order.append(seen[v, colour] - first)
        if order[start:]: sections.append(dict(paint=paints, arrow=arrow, first=first, count=len(seen), tri=start, tris=len(order) - start))
    return sections, corners, ink, order, [[m.parts[k][2][t][c][0][1] for k, t, c in rows] for m in models], mats

def main(path):
    rom = Rom(path); d, ram = code(rom); N = rom.narc(FILES); read = lambda at, f: struct.unpack_from('<' + f, d, at - ram)
    lanes = []
    for i, file in enumerate(read(PATHS, '6I')):       # file 21 the rider, 22-26 whom the other dragon carries: scale, turn (none), place
        off = read(PLACES + 12*(i > 0), '3i'); f = N[file]; lanes.append([[round((struct.unpack_from('<f', f, 8 + 36*n + 24 + 4*a)[0] + off[a]/4096)/UNIT, 3) for a in (0, 2, 1)] for n in range(1100)])
    lit = [[read(LIT + (level*6 + side*2 + gate)*4, 'I')[0] for gate in (0, 1)] for level in range(4) for side in range(3)]
    which = {0: '', 1: 'NSWE', 2: 'SWE', 3: 'NS', 4: 'WE', 5: 'W', 6: 'E', 7: 'S', 8: 'N'}; rides = []; who = {}
    for stand in range(12):
        row = []
        for way, letter in enumerate('NSWE'):
            cut, _, c1, p1, c2, p2, one, two, hit = read(RIDES + stand*96 + way*24, '6H3I')
            if letter not in which[lit[stand][1]]: row.append(None); continue
            _, a, b = read(CUTS + 12*cut, 'B3x2I'); row.append([a, b, hit])
            for c, p, on in ((c1, p1, one), (c2, p2, two)):
                if on: lane, a2, b2 = read(CUTS + 12*c, 'B3x2I'); assert who.setdefault(p, lane) == lane
        rides.append(row)
    ends = {2: 0, 5: 199, 3: 259, 4: 359, 8: 599, 6: 659, 7: 759, 11: 979}      # the picture in which the dragon rests at a stand: level*3 + 0 left, 1 right, 2 middle
    stands = [dict(frame=f, at=[math.floor(v) for v in lanes[0][f][:2]], high=round(lanes[0][f][2])) if (f := ends.get(s)) is not None else None for s in range(12)]
    assert who == {2: 1, 3: 2, 5: 3, 4: 4, 6: 5} and stands[2]['at'] == [15, 28] and stands[11] == dict(frame=979, at=[15, 21], high=57) and rides[2][0] == [0, 179, 0] and rides[11][1][:2] == [980, 1099]
    for s in range(12):
        for r in filter(None, rides[s]): assert math.dist(lanes[0][r[0]], lanes[0][stands[s]['frame']]) < .3 and any(t and math.dist(lanes[0][r[1]], lanes[0][t['frame']]) < .05 for t in stands), (s, r)
    from castelia import cameras
    mats = json.loads((OUT/'materials.json').read_text('utf8')); skins = []; raw = b''
    with ProcessPoolExecutor(3) as pool: done = list(pool.map(skin, [bytes(N[f]) for f in MODELS], [bytes(N[f]) for f in MODELS.values()]))
    for file, (sections, corners, ink, order, moves, own) in zip(MODELS, done):
        mats.update(own); assert len(moves) >= 1100
        x, y, z = (v/4096 for v in read(PLACES + 12*(file != 14), '3i')); skins.append(dict(sections=sections, corners=len(corners), order=len(order), bones=len(moves[0]), at=[x/UNIT, z/UNIT, y/UNIT], start=len(raw)))
        raw += b''.join(struct.pack('<9f', *v) for v in corners) + b''.join(struct.pack('<4B', *v) for v in ink) + struct.pack('<%dI' % len(order), *order) + b''.join(struct.pack('<12f', *m) for f in moves[:1100] for m in f)
    eyes = cameras(rom); data = dict(frames=1100, stands=stands, rides=rides, people={str(k): v for k, v in who.items()}, lanes=lanes, skins=skins, camera=dict(usual=eyes[32], last=eyes[42]))
    (OUT/'game/dragons.bin').write_bytes(raw); (OUT/'game/dragons.json').write_text(json.dumps(data, separators=(',', ':')), 'utf8'); (OUT/'materials.json').write_text(json.dumps(mats, indent=1), 'utf8')
    over = OUT/'game/over.json'; all_ = json.loads(over.read_text('utf8')); all_[str(ZONE)] = floors(rom); over.write_text(json.dumps(all_, separators=(',', ':')), 'utf8')
    print('dragons:', len(raw) >> 20, 'MB,', [(s['corners'], s['bones']) for s in skins], 'corners and bones,', len(all_[str(ZONE)]), 'tiles,', sorted(k for k in mats if k.startswith('dragon_')), data['camera'], 'lit', lit)

if __name__ == '__main__': main(sys.argv[1])
