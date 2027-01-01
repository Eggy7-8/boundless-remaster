"""Read-only: what of Black/White's Unova the Black 2 ROM still holds. Prints numbers only, writes nothing.

    python -X utf8 probe.py ROM [other Black 2 ROM]

Black/White's sizes (427 zones, 649 map pieces, 282 areas and texture sets, 255 matrices) are from github.com/Project-Holon/aletheia,
docs/ASSETS.md and zonedata.c. With a Black or White ROM it prints that ROM's own counts, to check them."""
import collections, json, re, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT / 'convert'))
sys.dont_write_bytecode = True
from nds import Rom
ZONES, PIECES, AREAS, SETS, MATRICES = 427, 649, 282, 282, 255
C = json.loads((ROOT / 'convert/commands.json').read_text('utf8'))['commands']; SIZE = dict(B=1, H=2, I=4, A=2, V=2)
U16 = lambda d, p: struct.unpack_from('<H', d, p)[0]; U32 = lambda d, p: struct.unpack_from('<I', d, p)[0]

def commands(d):
    """Every command of a script file, by following it as aspertia.follow does: [(number, operands)], and whether all of it could be read."""
    todo = []; p = 0; seen = set(); out = []; whole = True; starts = 0
    while p + 4 <= len(d) and U16(d, p) != 0xFD13: todo.append(p + 4 + U32(d, p) & 0xFFFFFFFF); p += 4; starts += 1
    while todo:
        p = todo.pop()
        while p not in seen and p + 2 <= len(d):
            seen.add(p); op = U16(d, p)
            if str(op) not in C: whole = False; break
            q = p + 2 + sum(SIZE[c] for c in C[str(op)][1])
            if q > len(d): whole = False; break
            out.append((op, d[p + 2:q]))
            if op in (0x04, 0x1E, 0x1F, 0x20): todo.append(q + U32(d, q - 4) & 0xFFFFFFFF)
            if op in (0x02, 0x05, 0x1D, 0x1E): break
            p = q
    return starts, out, whole

class Game:
    def __init__(s, path):
        rom = Rom(path); s.code = rom.d[12:16].decode(); s.bw = s.code[:3] in ('IRA', 'IRB'); n = rom.narc; s.rom = rom
        s.zones = n('a/0/1/2')[0]; s.land = n('a/0/0/8'); s.matrix = n('a/0/0/9'); s.sets = n('a/0/1/4'); s.areas = rom.file('a/0/1/3')
        s.scripts = n('a/0/5/7' if s.bw else 'a/0/5/6'); s.events = n('a/1/2/5' if s.bw else 'a/1/2/6'); s.story = n('a/0/0/3')
        s.wild = n('a/1/2/6' if s.bw else 'a/1/2/7')
    def zone(s, i): return struct.unpack_from('<24H', s.zones, i*48)
    def pieces(s, i):
        m = s.matrix[s.zone(i)[2]]; has, w, h = struct.unpack_from('<IHH', m); cells = struct.unpack_from('<%dI' % (w*h), m, 8)
        owner = struct.unpack_from('<%dI' % (w*h), m, 8 + 4*w*h) if has else [i]*(w*h)
        return [c for c, o in zip(cells, owner) if o == i and c != 0xFFFFFFFF]
    def counts(s, i):
        e = s.events[s.zone(i)[11]]; return tuple(e[4:8]) if len(e) >= 8 else (0, 0, 0, 0)

# Black/White's places, by their zone numbers (the same in Black 2: generated/zones.txt of pokebw2)
PLACES = {'Nuvema Town': range(389, 397), 'Route 1': [317, 318], 'Accumula Town': range(397, 406), 'Route 2': [319, 320], 'Striaton City': range(6, 16), 'Dreamyard': [152, 153],
    'Route 3, Wellspring Cave': range(321, 327), 'Nacrene City': range(16, 28), 'Pinwheel Forest': [154, 155, 156], 'Skyarrow Bridge': range(249, 253), 'Castelia City': range(28, 62),
    'Liberty Garden': range(235, 238), 'Route 4, Desert Resort': [*range(157, 160), *range(326, 329)], 'Relic Castle': range(160, 191), 'Nimbasa City': range(62, 96), 'Route 16, Lostlorn': range(383, 387),
    'Route 5, drawbridge': [253, 329, 330], 'Driftveil City': range(96, 107), 'Cold Storage area (in Black 2 PWT)': range(191, 194), 'Route 6, Mistralton Cave': range(331, 337), 'Chargestone Cave': range(194, 198), 'Mistralton City': range(107, 113),
    'Route 7, Celestial Tower': range(337, 345), 'Twist Mountain': range(198, 205), 'Icirrus City': range(113, 120), 'Dragonspiral Tower': range(205, 214), 'Route 8, Moor': range(345, 348), 'Route 9, tubeline, mall': [254, *range(348, 352)],
    'Opelucid City': range(120, 136), 'Route 10': range(355, 365), 'Victory Road': range(214, 229), 'Pokemon League': range(136, 147), "N's Castle": range(264, 279), 'Entralink': range(279, 289), 'East (routes 11-15, Lacunosa, Undella ...)': [*range(365, 383), *range(406, 418), *range(240, 249), *range(230, 235), *range(255, 264)]}

def report(g, other=None):
    n = len(g.zones)//48; print(g.code, n, 'zones', len(g.land), 'map pieces', len(g.sets), 'texture sets', len(g.areas)//10, 'areas', len(g.matrix), 'matrices', len(g.scripts), 'script files', len(g.story), 'story texts', len(g.wild), 'encounter tables')
    old = range(min(ZONES, n)); H = [g.zone(i) for i in range(n)]
    print('first 427 zones: with an area from Black/White (<282):', sum(H[i][1] < AREAS for i in old), ' matrix <255:', sum(H[i][2] < MATRICES for i in old))
    print('later zones with both:', sum(H[i][1] < AREAS and H[i][2] < MATRICES for i in range(ZONES, n)))
    used = {i: set(g.pieces(i)) for i in range(n)}; print('pieces <649 named by any zone:', len({p for v in used.values() for p in v if p < PIECES}), 'of', PIECES)
    try: remade = set(json.loads((ROOT / 'extracted/game/scenes.json').read_text('utf8'))['scenes'])
    except FileNotFoundError: remade = set()
    print('\nplace | zones | in the remaster | with pieces | map pieces | of them <649 | zones whose area and matrix are old | scripts in their files | commands | people')
    tot = collections.Counter()
    for name, zs in PLACES.items():
        zs = [z for z in zs if z < n]; ps = {p for z in zs for p in used[z]}; files = {H[z][3] for z in zs if H[z][3] < len(g.scripts)}; read = [commands(g.scripts[f]) for f in files]
        row = [len(zs), sum(str(z) in remade for z in zs), sum(bool(used[z]) for z in zs), len(ps), sum(p < PIECES for p in ps), sum(H[z][1] < AREAS and H[z][2] < MATRICES for z in zs), sum(r[0] for r in read), sum(len(r[1]) for r in read), sum(g.counts(z)[1] for z in zs)]
        print(name, *row, sep=' | '); tot.update(dict(enumerate(row)))
    print('all', *[tot[k] for k in range(9)], sep=' | ')
    mine = [int(z) for z in remade if int(z) < n]; files = {H[z][3] for z in mine}; read = [commands(g.scripts[f]) for f in files]
    print('\nin the remaster:', len(mine), 'zones,', sum(z < ZONES for z in mine), 'of them old;', len({p for z in mine for p in used[z]}), 'pieces;', sum(r[0] for r in read), 'scripts', sum(len(r[1]) for r in read), 'commands', len({o for r in read for o, _ in r[1]}), 'kinds')
    for label, rs in (('zones 0-426', old), ('zones 427 on', range(ZONES, n)), ('all', range(n))):
        files = {H[z][3] for z in rs if H[z][3] < len(g.scripts)}; read = [commands(g.scripts[f]) for f in files]
        print(label, 'script files', len(files), 'scripts', sum(r[0] for r in read), 'commands', sum(len(r[1]) for r in read), 'kinds', len({o for r in read for o, _ in r[1]}), 'files not read to the end', sum(not r[2] for r in read))
    if other:
        for label, a, b in (('map pieces', g.land, other.land), ('texture sets', g.sets, other.sets), ('matrices', g.matrix, other.matrix), ('events', g.events, other.events), ('scripts', g.scripts, other.scripts), ('encounters', g.wild, other.wild)):
            k = {'map pieces': PIECES, 'texture sets': SETS, 'matrices': MATRICES}.get(label); m = min(len(a), len(b)); d = [i for i in range(m) if bytes(a[i]) != bytes(b[i])]
            print('differs from', other.code, label, len(d), 'of', m, *(('| among the first', k, sum(i < k for i in d)) if k else ()))
        for name, zs in PLACES.items():
            ps = {p for z in zs for p in used[z]}; print('  pieces changed:', name, sum(bytes(g.land[p]) != bytes(other.land[p]) for p in ps if p < len(other.land)), 'of', len(ps))

if __name__ == '__main__':
    games = [Game(p) for p in sys.argv[1:]]; assert games, __doc__
    assert all(len(g.zones) % 48 == 0 and len(g.areas) % 10 == 0 for g in games)
    report(games[0], games[1] if len(games) > 1 else None)
