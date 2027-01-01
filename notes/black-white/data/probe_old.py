"""Read-only: are Black/White's own pieces, rooms and matrices, that Black 2 no longer names, still in its ROM? Prints numbers and short internal model names only.

    python -X utf8 probe_old.py ROM"""
import collections, struct, sys
import probe
from probe import Game, PLACES, U16, U32, ZONES, PIECES, AREAS, MATRICES
from nitro import block, table

def cells(m):
    if len(m) < 8: return [], []
    has, w, h = struct.unpack_from('<IHH', m); n = w*h; c = list(struct.unpack_from('<%dI' % n, m, 8)); return [v for v in c if v != 0xFFFFFFFF], list(struct.unpack_from('<%dI' % n, m, 8 + 4*n)) if has else []
def name(d):
    try: a = U32(d, 4); m = d[a:]; b = block(m, b'MDL0'); return table(m, b + 8)[0][0]
    except Exception: return '?'
if __name__ == '__main__':
    g = Game(sys.argv[1]); n = len(g.zones)//48
    total = lambda arc, k: sum((len(d) + 3)//4*4 for d in arc[:k])
    print('bytes in the first 649 pieces', total(g.land, PIECES), '(Black: whole file 18199420)  first 282 sets', total(g.sets, 282), '(11946732)  first 255 matrices', total(g.matrix, MATRICES), '(18620)')
    print('smallest pieces among the first 649:', sorted(len(d) for d in g.land[:PIECES])[:8], ' kinds', collections.Counter(bytes(d[:2]) for d in g.land[:PIECES]), ' (Black: WB 572, GC 47)')
    named = {p for z in range(n) for p in g.pieces(z)}; old = {p for m in g.matrix[:MATRICES] for p in cells(m)[0]}
    lost = [p for p in range(PIECES) if p not in named]
    print('old pieces no zone names:', len(lost), ' of them in an old matrix:', sum(p in old for p in lost), ' pieces >=649 in old matrices:', sum(p >= PIECES for p in old))
    print('old matrices no zone names:', len(set(range(MATRICES)) - {g.zone(z)[2] for z in range(n)}))
    dup = collections.Counter(hash(bytes(d)) for d in g.land); print('pieces that are exact copies of another:', sum(v for v in dup.values() if v > 1))
    print('names of lost pieces:', *['%d:%s' % (p, name(g.land[p])) for p in lost])
    shared = collections.Counter(g.zone(z)[2] for z in range(n)); print('matrices shared by most zones', shared.most_common(6))
    stub = lambda z: shared[g.zone(z)[2]] > 5 and g.zone(z)[2] != 0
    for k, zs in PLACES.items():
        zs = [z for z in zs]; print(k, '| emptied (a shared stand-in matrix):', sum(map(stub, zs)), '| zone: matrix area pieces', *['%d:%d/%d/%s' % (z, g.zone(z)[2], g.zone(z)[1], ','.join(map(str, sorted(set(g.pieces(z))))[:6]) if False else '+'.join(map(str, sorted(set(g.pieces(z)))[:9]))) for z in zs])
