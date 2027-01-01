"""Mistralton Gym's wind (zone 108) out of the code that drives it: which tiles are open to the blast, where the wind meters and the two crates stand, and the models of fan, meter and crate. Run after aspertia.py (it empties materials.json), before the import.

    python -X utf8 convert/wind.py ROM"""
import json, math, struct, sys
from pathlib import Path
from nds import Rom, overlays
from nitro import Model, Textures, glb

OUT = Path(__file__).parent.parent/'extracted'; CODE, FILES, UNIT = 94, 'a/1/2/2', 16
TILES, CRATES, METERS = 0x21F05A4, 0x21F02B4, 0x21F0368       # 51 rows of 23 numbers; 2 and 17 places

def centre(points):     # of the smallest ring around a wheel's blades: where it turns
    best = lambda f, a, b: a if b - a < 1e-4 else best(f, *((a, b - (b - a)/3) if f(a + (b - a)/3) < f(b - (b - a)/3) else (a + (b - a)/3, b)))
    xs = [p[0] for p in points]; x = (min(xs) + max(xs))/2; return x, best(lambda y: max(math.hypot(p[0] - x, p[1] - y) for p in points), min(p[1] for p in points), max(p[1] for p in points))

def main(path):
    rom = Rom(path); code = list(overlays(rom))[CODE]; ram = struct.unpack_from('<I', rom.d, struct.unpack_from('<I', rom.d, 0x50)[0] + 32*CODE + 4)[0]; N = rom.narc(FILES)
    read = lambda at, n: struct.unpack_from('<%dI' % n, code, at - ram); places = lambda at, n: [list(read(at + 12*i, 3)[::2]) for i in range(n)]
    rows = [''.join('.1234'[v] for v in read(TILES + 92*z, 23)) for z in range(51)]; meters, crates = places(METERS, 17), places(CRATES, 2)
    assert rows[8] == '..........131..........' and rows[42] == '.111111111222111111111.' and crates == [[11, 26], [11, 36]] and meters[0] == [10, 8] and meters[-1] == [13, 42]
    mats = json.loads((OUT/'materials.json').read_text('utf8'))
    def save(name, file, parts, at=(0, 0, 0)):
        m = Model(N[file]); T = Textures(N[file]); out = {}
        for i in parts:
            k, bill, tris = m.parts[i]; M = m.materials[k]; im = T.image(M['tex'], M['pal']).convert('RGBA'); kind = 'cutout' if 0 in im.getchannel('A').tobytes() else 'opaque'
            key = 'wind%d_%s_%d%s' % (file, M['tex'], M['wrap'], kind[0]); im.save(OUT/'textures'/(key + '.png'))
            mats[key] = dict(kind=kind, sides=M['cull'], alpha=1, wrap=[('clamp', 'mirror' if M['wrap'] >> 2 + i & 1 else 'wrap')[M['wrap'] >> i & 1] for i in (0, 1)], glow=0.0, billboard=bill, size=im.size)
            out.setdefault(key, []).extend([tuple((tuple(a - b*UNIT for a, b in zip(v[0], at)), *v[1:]) for v in t) for t in tris])
        glb(OUT/'meshes'/(name + '.glb'), sorted(out.items()), UNIT); return name
    spots = lambda file, part: [[c/UNIT for c in v[0]] for t in Model(N[file]).parts[part][2] for v in t]
    hubs = []
    for part in (5, 3, 4): P = spots(0, part); x, y = centre(P); hubs.append([round(v, 3) for v in (x, (min(p[2] for p in P) + max(p[2] for p in P))/2, y)])      # east, south, up, as the game wants it
    x, z, y = hubs[1]; bits = []
    for i, part in enumerate((2, 3, 5, 6, 7)):
        P = spots(4, part); at = [round(sum(p[a] for p in P)/len(P), 3) for a in range(3)]; bits.append(dict(mesh=save('wind4_bit%d' % i, 4, [part], at), at=[at[0], at[2], at[1]]))
    table = dict(tiles=rows, meters=meters, crates=crates, fan=save('wind0', 0, (0, 1, 2)), blade=save('wind0_blade', 0, [3], (x, y, z)), hubs=hubs, meter=save('wind2', 2, [0]), wheel=save('wind2_wheel', 2, [2], (.5, 0, .5)), crate=save('wind4', 4, [0]), bits=bits)
    assert abs(hubs[1][0] - 11.5) < .05 and len({round(h[2], 1) for h in hubs}) == 1
    (OUT/'game/wind.json').write_text(json.dumps(table), 'utf8'); (OUT/'materials.json').write_text(json.dumps(mats), 'utf8'); print('wind:', len(meters), 'meters,', len(crates), 'crates, hubs', hubs)

if __name__ == '__main__': main(sys.argv[1])
