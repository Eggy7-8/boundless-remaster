"""Read-only: for Black/White's places in a Black 2 ROM, which zones are emptied, how many props are placed and how many of those (and of the map pieces) the
remaster has remade (extracted/hd/meshes); and whether the leftover rooms (N's Castle, Victory Road ...) still find all their textures. Numbers only.

    python -X utf8 probe_slice.py ROM"""
import sys
import probe, probe_old
from probe import *
from nitro import Model, Textures
g = Game(sys.argv[1]); hd = {p.stem for p in (ROOT / 'extracted/hd/meshes').iterdir()}; n = len(g.zones)//48
area = lambda z: struct.unpack_from('<HH4B', g.areas, g.zone(z)[1]*10)
def props(p):
    d = g.land[p]; k = U16(d, 2); at = struct.unpack_from('<%dI' % (k + 1), d, 4); e = d[at[k-1]:at[k]]
    return [struct.unpack_from('>H', e, 18 + i*16)[0] for i in range(U32(e, 0))]
empty = lambda z: g.zone(z)[2] == 44 and not any(g.counts(z)[i] for i in (0, 1, 3))
mine = lambda name: any(s == name or s.startswith(name + '_') for s in hd)
if __name__ == '__main__':
    print('place | zones | emptied in Black 2 | distinct rooms and map pieces | remade | distinct props placed | remade | commands')
    for name, zs in PLACES.items():
        zs = list(zs); live = [z for z in zs if not empty(z)]; ps = {p for z in live for p in g.pieces(z)}; things = set()
        for z in live:
            a = area(z); things |= {('o' if a[4] == 1 else 'i') + '%d_%d' % (a[0], i) for p in g.pieces(z) for i in props(p)}
        com = sum(len(commands(g.scripts[g.zone(z)[3]])[1]) for z in live)
        print(name, len(zs), len(zs) - len(live), len(ps), sum(mine('map%d' % p) for p in ps), len(things), sum(mine(t) for t in things), com, sep=' | ')
    names = [probe_old.name(d) for d in g.land]; named = {g.zone(z)[2] for z in range(n)}; pools = []
    for s in g.sets: pools.append(set(Textures(s).tex))
    print('gyms', *[x for x in names if 'gym' in x]); print('matrix 0: cells used', len(probe_old.cells(g.matrix[0])[0]), 'size', struct.unpack_from('<2H', g.matrix[0], 4), '(Black/White: 29x27, 229)')
    good = collections.Counter(); bad = []
    for m in set(range(len(g.matrix))) - named:
        for p in set(probe_old.cells(g.matrix[m])[0]):
            M = Model(g.land[p][U32(g.land[p], 4):]); need = {x['tex'] for x in M.materials if x['tex']}; best = max(range(len(pools)), key=lambda i: len(need & pools[i])); k = re.match(r'(m_dun\d\d|m_ncastle|m_[a-z]+|[a-z]+)', names[p])[0]
            good[k, len(need - pools[best]) == 0] += 1
    print('leftover rooms: kind, all textures in one set: pieces', *sorted(good.items()), sep='\n  ')
