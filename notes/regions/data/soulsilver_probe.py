"""What a SoulSilver (or HeartGold) ROM holds, read with this project's own convert/nds.py and convert/nitro.py. Reads only, writes nothing.

    python -X utf8 -B soulsilver_probe.py ROM [zones]      with "zones": a line for every zone as well

Layouts: github.com/pret/pokeheartgold (map_header.h, map_events_internal.h, map_matrix.c, wild_encounter.h, msgdata.c, asm/macros/script.inc)
and, for the map pieces, projectpokemon.org topic 41695. It stops (assert) where the ROM does not fit them."""
import collections, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'convert'))
from nds import Rom, blz
from nitro import Model, Textures

# How many bytes follow each of the 853 script commands, in base 36; five of them have more, by their first argument
SIZE = (
    '00042555528225558442204555405522222422244444112210000006310320626620666012224020220242221220006000222240046634446400501222224666644224464c4664'
    '4221242100026400100002042024242480a222602221122011133333333161112333342646622023200488220022822024a2622220544002242202220020042204224222202200'
    '0200422020422202002002091111020001020230000110002124536a44664002200253442422244520044014222202424444482224426622446511146624404068226442267222'
    '5222604644024448816222a0024000144045201242421222000342643422024222664226aa11128032220400223422002a62222233642440422562423202224322244448762206'
    '424a204420003063202025202001202000202200002c222220221042263140264644266620266624a006686448343762022234406a484440222226424242822222500402462420'
    '0011100234228843022220131202204862030026660620002002200000002002240404220123163143046400222204100422040202010014022424522222222242411333613331'
    '2')
MORE = {400: {2: 2}, 401: {2: 2}, 402: {2: 2}, 465: {0: 4, 1: 4, 2: 4, 3: 4, 4: 2, 5: 2, 7: 2}, 489: {1: 2, 2: 2, 3: 2, 5: 4, 6: 4}}
JUMPS = {22, 23, 24, 25, 26, 28, 29}; ENDS = {2, 22, 27}      # a jump's last four bytes say how far
ZONES = 540
U16 = lambda d, p: struct.unpack_from('<H', d, p)[0]
U32 = lambda d, p: struct.unpack_from('<I', d, p)[0]

def headers(rom):
    """The 540 zone headers of 24 bytes, in the program itself; found by the first one's numbers."""
    at, _, _, size = struct.unpack_from('<4I', rom.d, 0x20); code = blz(rom.d[at:at + size]); p = code.find(struct.pack('<BB5H', 255, 0, 15, 0, 139, 399, 3))
    assert p >= 0, 'zone headers not found'
    return [dict(zip(('wild', 'area', 'people', 'matrix', 'script', 'start', 'text', 'day', 'night', 'events', 'place', 'bits'), struct.unpack_from('<BB9HI', code, p + i*24))) for i in range(ZONES)]

def script(d):
    """(number of scripts, Counter of commands, places that could not be read)"""
    starts = []; p = 0
    while p + 4 <= len(d) and U16(d, p) != 0xFD13: starts.append(p + 4 + U32(d, p) & 0xFFFFFFFF); p += 4
    todo = list(starts); seen = set(); used = collections.Counter(); bad = 0
    while todo:
        p = todo.pop()
        while p not in seen:
            if p + 2 > len(d) or U16(d, p) >= len(SIZE): bad += 1; break
            op = U16(d, p); q = p + 2 + int(SIZE[op], 36)
            if op in MORE: q += MORE[op].get(d[p + 2], 0)
            if q > len(d): bad += 1; break
            seen.add(p); used[op] += 1
            if op in JUMPS: todo.append(q + U32(d, q - 4) & 0xFFFFFFFF)
            if op in ENDS: break
            p = q
    return len(starts), used, bad

def events(d):
    """How many signs, people, doors and triggers; the file must end exactly after them."""
    p = 0; n = []
    for size in (20, 32, 12, 16): n.append(U32(d, p)); p += 4 + n[-1]*size
    assert p == len(d), (p, len(d)); return n

def matrix(d, zone):
    """[(map piece, its zone)]"""
    w, h, own, high, name = d[:5]; n = w*h; p = 5 + name; who = struct.unpack_from('<%dH' % n, d, p) if own else [zone]*n; p += 2*n*(own > 0) + n*(high > 0)
    assert p + 2*n == len(d); return [(m, z) for m, z in zip(struct.unpack_from('<%dH' % n, d, p), who) if m != 0xFFFF]

def land(d):
    """A map piece of 32 x 32 tiles -> (free tiles, blocked tiles, props, model)"""
    tiles, props, model, _ = struct.unpack_from('<4I', d); assert tiles == 2048 and U16(d, 16) == 0x1234
    p = 20 + U16(d, 18); blocked = sum(d[p + i*2 + 1] >> 7 for i in range(1024)); q = p + tiles
    return 1024 - blocked, blocked, [U32(d, q + i) for i in range(0, props, 48)], d[q + props:q + props + model]

def kinds(d):
    """Every species in a wild table of 196 bytes."""
    assert len(d) == 196; one = lambda p, n: struct.unpack_from('<%dH' % n, d, p); rows = [U16(d, p + 2) for p in range(0x64, 0xBC, 4)]
    return {v for v in (*one(20, 36), *one(0x5C, 4), *rows, *one(0xBC, 4)) if v}

if __name__ == '__main__':
    rom = Rom(sys.argv[1]); game = rom.d[:10]; assert game in (b'POKEMON SS', b'POKEMON HG'), 'not HeartGold or SoulSilver'
    N = {k: rom.narc(v) for k, v in dict(script='a/0/1/2', text='a/0/2/7', event='a/0/3/2', matrix='a/0/4/1', land='a/0/6/5', wild='a/1/3/6' if game == b'POKEMON SS' else 'a/0/3/7', out='a/0/4/0', room='a/1/4/8', sets='a/0/4/4', people='a/0/8/1', team='a/0/5/6').items()}
    H = headers(rom); assert all(h['script'] < len(N['script']) and h['events'] < len(N['event']) and h['text'] < len(N['text']) and h['matrix'] < len(N['matrix']) for h in H)
    S = [script(d) for d in N['script']]; heads = {h['start'] for h in H}; code = [i for i in range(len(S)) if i not in heads]; L = [land(d) for d in N['land']]; M = [matrix(d, None) for d in N['matrix']]
    total = collections.Counter(); wild = [set(), set()]; pieces = [set(), set()]; files = [set(), set()]; zones = [0, 0]; counts = [[0]*4, [0]*4]
    for z, h in enumerate(H):
        r = h['bits'] & 1; ev = events(N['event'][h['events']]); mine = {m for m, own in M[h['matrix']] if own in (None, z)}; zones[r] += 1; pieces[r] |= mine; files[r].add(h['script']); counts[r] = [a + b for a, b in zip(counts[r], ev)]
        if h['wild'] != 255: wild[r] |= kinds(N['wild'][h['wild']])
        if 'zones' in sys.argv[2:]: print(f"{z:3} {('Johto', 'Kanto')[r]} kind {h['bits'] >> 8 & 15} matrix {h['matrix']:3} pieces {len(mine):2} script file {h['script']:3}: {S[h['script']][0]:3} scripts, {sum(S[h['script']][1].values()):4} commands; signs, people, doors, triggers {ev}; wild {h['wild']}")
    for r, name in enumerate(('Johto', 'Kanto')): print(f"{name}: {zones[r]} zones, {len(pieces[r])} map pieces, {len(files[r])} script files, {sum(S[f][0] for f in files[r])} scripts, {sum(sum(S[f][1].values()) for f in files[r])} commands; signs, people, doors, triggers {counts[r]}; {len(wild[r])} species wild")
    for i in code: total += S[i][1]
    n = sum(total.values()); common = total.most_common()
    print(f"all scripts: {len(code)} files, {sum(S[i][0] for i in code)} scripts, {n} commands of {len(total)} kinds; {sum(S[i][2] for i in code)} places not readable, in files {[i for i in code if S[i][2]]}")
    print('the commonest 20, 50, 100, 200 kinds are', ', '.join('%.1f%%' % (100*sum(c for _, c in common[:k])/n) for k in (20, 50, 100, 200)), 'of all commands')
    print('texts:', len(N['text']), 'banks,', sum(U16(d, 0) for d in N['text']), 'messages; teams:', len(N['team']))
    bad = collections.Counter(); tris = []
    for what, models in (('map piece', [l[3] for l in L]), ('prop outside', N['out']), ('prop inside', N['room'])):
        for d in models:
            try: m = Model(d); tris.append((what, sum(len(t) for _, _, t in m.parts)))
            except Exception as e: bad[what, type(e).__name__, str(e)[:50]] += 1
        t = [n for w, n in tris if w == what]; print(f'{what}: {len(t)} of {len(models)} models read by nitro.py, {sum(t)} triangles')
    sheets = [Textures(d) for d in N['people'] if d[:4] == b'BTX0']; pictures = [t.image(n, next(iter(t.pal))) for t in sheets for n in t.tex]
    print('people:', len(N['people']), 'files,', len(sheets), 'of them sprites,', len(pictures), 'pictures read by nitro.py, sizes', collections.Counter(p.size for p in pictures).most_common(4)); print('texture sets of maps:', sum(bool(Textures(d).tex) for d in N['sets']), 'of', len(N['sets']))
    print('tiles:', sum(l[0] for l in L), 'free,', sum(l[1] for l in L), 'blocked; props placed:', sum(len(l[2]) for l in L)); print('not readable:', dict(bad) or 'nothing')
