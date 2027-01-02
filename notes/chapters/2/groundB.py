"""Read-only: tiles of part B that change or are not ordinary. Its output is in groundB.txt.

    python -X utf8 notes/chapters/2/groundB.py ROM     Opelucid thawed and frozen (both versions), what Route 9 and 11 lose, the rails of Village Bridge, ways round the scenes"""
import struct, sys
sys.dont_write_bytecode = True; HERE = __file__.replace('\\', '/').rsplit('/', 1)[0]; sys.path[:0] = [HERE, HERE + '/../1', HERE + '/../../../convert']
import aspertia, groundA
g = groundA.g; tiles = lambda f: aspertia.tiles_of(aspertia.sections(bytes(g.land[f]))[1])[2]
CITY = {'Black 2': ((74, 76, 75, 77), (356, 358, 357, 359)), 'White 2': ((200, 202, 201, 203), (352, 353, 354, 355))}   # NW NE SW SE, thawed and frozen

def grid(four): return {(x + k%2*32, z + k//2*32): tiles(f)[z*32 + x] for k, f in enumerate(four) for z in range(32) for x in range(32)}
def show(t, u, w, h):
    """. free, # solid, X solid only when frozen, o free only when frozen, - one lower"""
    for z in range(h): print('%3d ' % z + ''.join('#' if a[0] == b[0] == '#' else 'X' if b[0] == '#' else 'o' if a[0] == '#' else '-' if a[2 if len(a) > 2 else 1] < -.5 else a[0] for a, b in ((t[x, z], u[x, z]) for x in range(w))))

def main():
    for v, (a, b) in CITY.items():
        a, b = grid(a), grid(b); d = [p for p in a if (a[p][0] == '#') != (b[p][0] == '#')]
        print(v, 'Opelucid: pieces', CITY[v], len(d), 'tiles change'); show(a, b, 64, 64)
    for name, a, b in (('Route 9 west', 70, 401), ('Route 9 east', 71, 402), ('Route 11 west', 72, 403), ('Route 11 east', 73, 404)):
        a, b = tiles(a), tiles(b); print(name, [(i % 32, i//32, a[i][0] + b[i][0]) for i in range(1024) if (a[i][0] == '#') != (b[i][0] == '#')])
    N = g.rom.narc('a/0/7/8'); d = bytes(N[18]); o = struct.unpack_from('<6I', d, 4); t = bytes(N[18 + 25]); p = 4
    spot = lambda i: tuple(round(v/65536, 1) for v in struct.unpack_from('<3i', d, o[1] + i*112 + 48))
    print('Village Bridge, rail 18: line, from, to (tiles x, height, z), side -n to n: # solid')
    for i in range((o[3] - o[2])//72):
        l = struct.unpack_from('<6I', d, o[2] + i*72); w, h = struct.unpack_from('<HH', t, p); k = struct.unpack_from('<%dI' % (w*h), t, p + 4); p += 4 + w*h*4
        print('line', i, spot(l[0]), spot(l[1]), '%d wide %d long' % (w, h), ' '.join('%d:%s' % (s - w//2, ''.join('#' if k[q*w + s] >> 16 & 1 else '.' for q in range(h))) for s in range(w)))
    def way(name, zones, start, end, shut, water=False):
        t = {}
        for z in zones: t.update(groundA.ground(z)[0])
        solid = {(v[14], v[15]) for z in zones for v in groundA.stuff(z)[0] if v[5] in (10000, 10004)}
        for label, block in (('open', set()), ('scene tiles shut', set(shut))): print(name, 'surf' if water else 'foot', label + ':', bool(groundA.reach(t, start, solid | block, water) & set(end)))
    west = [(x, z) for x in (583, 584) for z in range(173, 177)]
    for w in (False, True):
        way('Lacunosa home to Route 12 west', [406, 368], (652, 170), west, [(649, 185), (649, 186), (649, 187)], w)   # 185 is Hugh himself
        way('Route 13 to Route 12 west', [406, 368, 370], (670, 172), west, [(667, 171), (667, 172), *((x, 183) for x in range(668, 672))], w)
        way('Opelucid gate 133 to the Gym', [120], (443, 175), [(405, 145)], [(440, z) for z in range(173, 178)], w)
        way('Village Bridge below, west to east', [255], (4, 31), [(x, 31) for x in range(88, 93)], [], w)

if __name__ == '__main__': main()
