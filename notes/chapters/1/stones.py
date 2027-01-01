"""Read-only: Chargestone Cave's floating stones (zones 195-197) as overlay 107 of the ROM has them, and where each push sends them.

    python -X utf8 notes/chapters/1/stones.py ROM"""
import struct, sys
sys.dont_write_bytecode = True
from thumb import load
from reader import Reader
from nds import Rom
MAGNET = 50      # the low half of a tile: a solid electric crystal
WAYS = {'N': (0, -1), 'S': (0, 1), 'W': (-1, 0), 'E': (1, 0)}

def table(ram, d, at):
    out = {}
    for i in range(3):
        zone, n, p = struct.unpack_from('<3I', d, at - ram + i*12); out[zone] = [struct.unpack_from('<3i', d, p - ram + k*12) for k in range(n)]
    return out

def tiles(g, zone):
    m = g.matrix[g.zone(zone)[2]]; has, w, h = struct.unpack_from('<IHH', m); cells = struct.unpack_from('<%dI' % (w*h), m, 8); out = {}
    for i, c in enumerate(cells):
        if c == 0xFFFFFFFF: continue
        d = g.land[c]; q = bytes(d[struct.unpack_from('<I', d, 8)[0]:]); W, H = struct.unpack_from('<HH', q)
        for t in range(W*H): out[i % w*32 + t % W, i//w*32 + t//W] = struct.unpack_from('<I', q, 8 + t*8)[0]
    return out

def push(kinds, others, at, way):
    """(how far, why it stops). It only goes if a crystal is at the end of its way: then it flies there and sticks for good."""
    x, z = at; dx, dz = WAYS[way]
    for n in range(32):
        x += dx; z += dz; k = kinds.get((x, z), 1 << 16)
        if k & 0xFFFF == MAGNET: return n, 'crystal'
        if k >> 16 & 1: return 0, 'wall'
        if (x, z) in others: return 0, 'stone'
    return 0, 'far'

def main(rom):
    g = Reader(rom).g; ram, d = load(Rom(rom))[107]; stones, sparks = table(ram, d, 0x21ef358), table(ram, d, 0x21ef3a0); works = 0
    assert [len(v) for v in stones.values()] == [12, 5, 3] and [len(v) for v in sparks.values()] == [14, 11, 11]
    for zone in stones:
        kinds = tiles(g, zone); places = [(x, z) for x, _, z in stones[zone]] if all((x, z) in kinds and not kinds[x, z] >> 16 & 1 for x, _, z in stones[zone]) else [(x, z) for x, z, _ in stones[zone]]
        print('zone', zone)
        for raw, at in zip(stones[zone], places):
            assert not kinds[at] >> 16 & 1, (zone, at)      # it floats over a tile one could stand on
            others = set(places) - {at}; goes = {w: push(kinds, others, at, w) for w in WAYS}; works += any(n for n, _ in goes.values())
            print('  stone', raw, hex(kinds[at]), '  '.join('%s %d %s' % (w, *v) for w, v in goes.items()))
        print('  sparks', [(p, hex(kinds.get((p[0], p[2]), -1)), hex(kinds.get((p[0], p[1]), -1))) for p in sparks[zone]])
    assert works > 10
if __name__ == '__main__': main(sys.argv[1])
