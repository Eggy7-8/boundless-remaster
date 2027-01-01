"""What differs between Black 2 and White 2: reads the ROMs (read only) and the decompilation, writes beside itself.

    python versions.py BOUNDLESS_ROM PLAIN_BLACK2_ROM POKEBW2      (a checkout of github.com/fuddlesworth/pokebw2)

scripts.md: every use of the script commands 0xE0 (which version is this) and 0x49 (a message by version), and what each version does there.
white2_wild.json: how to turn Boundless's Black 2 wild tables into White 2 ones. Numbers and our own words only."""
import collections, json, struct, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; sys.path.insert(0, str(ROOT / 'convert'))
from nds import Rom, text
import gen5_data as g
BW2 = Path(sys.argv[3]); load = lambda p: json.loads(Path(p).read_text('utf8'))
OURS = load(ROOT / 'convert' / 'commands.json'); THEIRS = load(BW2 / 'tools/script/field_commands.json')
MINE = set(map(int, load(ROOT / 'extracted/game/scenes.json')['scenes'])); SIZE = dict(B=1, H=2, I=4, A=2, V=2)
LETTER = dict(u8='B', u16='H', u32='I', any='A', var='V')
theirs = lambda t: {int(k): (v['handler'].split('_')[-1], ''.join(LETTER[a] for a in v['args'])) for k, v in t.items()}
BASE = {**theirs(THEIRS['commands']), **{int(k): tuple(v) for k, v in OURS['commands'].items() if int(k) < 1000}}
BASE.update({363: ('CoinsA', ''), 364: ('CoinsB', 'HH'), 365: ('CoinsC', ''), 367: ('CoinsD', ''), 369: ('CoinsE', 'V'), 389: ('BoundlessA', 'A')})     # Boundless's own, sizes worked out from what follows them; the names are ours
PLUGINS = [theirs(p['commands']) for p in THEIRS['plugins'].values()]; PLUGINS[7][1011] = ('AvenueStartTalk', 'AAAVVVVV')     # the decompilation gives this one no arguments; only so do the scripts read on
BLACK2, WHITE2, VERSION, SAY = 23, 22, 0xE0, 0x49
U16 = lambda d, p: struct.unpack_from('<H', d, p)[0]
U32 = lambda d, p: struct.unpack_from('<I', d, p)[0]

class Script:
    """A script file, read from every entry along every jump."""
    def __init__(s, d, zones=()):
        s.d = d; s.starts = []; p = 0
        while p + 4 <= len(d) and U16(d, p) != 0xFD13: s.starts.append(p + 4 + U32(d, p) & 0xFFFFFFFF); p += 4
        s.ok = p + 2 <= len(d) and U16(d, p) == 0xFD13 and all(x < len(d) for x in s.starts)
        if not s.ok: return
        # commands from 1000 up mean something else in each place: the place's own, else the reading that gets furthest with the fewest faults
        own = [p for p, q in zip(PLUGINS, THEIRS['plugins'].values()) if set(zones) & set(q['zones'])] or [{}] + PLUGINS; best = None
        for s.own in own:
            s.code = {}; s.bad = []; s.reach = [s.follow(x) for x in s.starts]; good = len(s.code) - 100*len(s.bad)
            if best is None or good > best[0]: best = good, s.own, s.code, s.bad, s.reach
            if not s.bad and all(c[0] < 1000 for c in s.code.values()): break
        _, s.own, s.code, s.bad, s.reach = best
    def follow(s, start):
        todo = [start]; seen = set()
        while todo:
            p = todo.pop()
            while p not in seen:
                if p not in s.code:
                    op = U16(s.d, p) if p + 2 <= len(s.d) else -1; c = s.own.get(op) if op >= 1000 else BASE.get(op)
                    q = p + 2 + sum(SIZE[x] for x in c[1]) if c else 0
                    if not c or q > len(s.d): s.bad.append((p, op)); break
                    s.code[p] = op, c[0], c[1], struct.unpack_from('<' + c[1].replace('A', 'H').replace('V', 'H'), s.d, p + 2), q
                seen.add(p); op, _, _, a, q = s.code[p]
                if op in (4, 0x1E, 0x1F, 0x20): todo.append(q + a[-1] & 0xFFFFFFFF)
                if op in (2, 5, 0x1D, 0x1E): break
                p = q
        return seen

def compare(how, a, b):
    if how == 6: return 1 if a == 1 or b == 1 else None if None in (a, b) else int(bool(a or b))
    if how == 7: return 0 if a == 0 or b == 0 else None if None in (a, b) else int(bool(a and b))
    return None if None in (a, b) else int((a < b, a == b, a > b, a <= b, a >= b, a != b)[how])

QUIET = {0, 1, 2, 4, 5, *range(6, 27), 0x1D, 0x1E, 0x1F, 0x20, VERSION}      # no effect anyone sees
def run(s, site, version, wide=True, most=30000):
    """Everything that can happen after the version is asked at `site` and the answer is `version`: {(where, command, arguments)}. What is not known goes both ways."""
    done = set(); out = set(); todo = [(site, (), (), frozenset(), None, True)]
    while todo:
        state = todo.pop()
        if state in done: continue
        done.add(state); p, back, stack, know, xy, first = state
        if len(done) > most: return None
        if p not in s.code: continue
        op, _, form, a, q = s.code[p]; v = dict(know); stack = list(stack); val = lambda x: v.get(x) if 0x4000 <= x < 0x9000 else x
        pop = lambda: stack.pop() if stack else None; ways = [(q, back)]
        def put(x, n):
            v.pop(x, None)
            if n is not None: v[x] = n & 0xFFFF
        if op not in QUIET: out.add((p, op, tuple((val(x) if val(x) is not None else 'var 0x%X' % x) if f == 'A' else x for f, x in zip(form, a))))
        if op == VERSION: put(a[0], version if first else None)
        elif op in (2, 0x1D): ways = []
        elif op == 4: ways = [(q + a[0] & 0xFFFFFFFF, (back + (q,))[-8:])]
        elif op == 5: ways = [(back[-1], back[:-1])] if back else []
        elif op in (8, 9): stack.append(val(a[0]) if op == 9 else a[0])
        elif op == 0xA: put(a[0], pop())
        elif op == 0xB: pop()
        elif op in (0xC, 0xD, 0xE, 0xF): b, c = pop(), pop(); stack.append(None if None in (b, c) else [c + b, c - b, c*b, c//b if b else 0][op - 0xC])
        elif op == 0x10: stack.append(None)
        elif op == 0x11: b = pop(); stack.append(compare(a[0], pop(), b))
        elif op == 0x19: xy = v.get(a[0]), a[1]
        elif op == 0x1A: xy = v.get(a[0]), v.get(a[1])
        elif op == 0x1E: ways = [(q + a[0] & 0xFFFFFFFF, back)]
        elif op in (0x1F, 0x20):
            to = q + a[1] & 0xFFFFFFFF; yes = None
            if op == 0x1F and a[0] == 0xFF: t = pop(); yes = None if t is None else t != 1
            elif xy and a[0] < 6: t = compare(a[0], *xy); yes = None if t is None else bool(t)
            jump = (to, (back + (q,))[-8:] if op == 0x20 else back); ways = [jump] if yes else [(q, back)] if yes is False else [jump, (q, back)]
        elif op in (0x26, 0x27, 0x2B): b, c = v.get(a[0]), val(a[1]); put(a[0], None if None in (b, c) else [b + c, b - c, 0, 0, 0, b*c][op - 0x26])
        elif op in (0x28, 0x29, 0x2A): n = a[1] if op == 0x28 else v.get(a[1]) if op == 0x29 else val(a[1]); put(a[0], n if wide or n == version else None)
        else:
            for f, x in zip(form, a):
                if f == 'V': put(x, None)
            if op in (0x1B, 0x1C): [v.pop(x, None) for x in range(0x8000, 0x8020)]       # a shared script uses these for itself
        for to, b in ways: todo.append((to, b, tuple(stack[-12:]), frozenset(v.items()), xy, False))
    return out

def differ(s, site):
    for wide in (True, False):
        b, w = run(s, site, BLACK2, wide), run(s, site, WHITE2, wide)
        if b is not None and w is not None: return sorted(b - w, key=str), sorted(w - b, key=str)
    raise AssertionError('too many ways on from %X' % site)

class Game:
    def __init__(s, path):
        s.rom = r = Rom(path); z = r.narc('a/0/1/2')[0]; s.zones = [struct.unpack_from('<24H', z, i*48) for i in range(len(z)//48)]; s.files = r.narc('a/0/5/6'); s.people = r.narc('a/1/2/6')
        s.names = [''.join(chr(c) for c in v if c < 0xF000) for v in text(r.narc('a/0/0/2')[109])]; s.by = collections.defaultdict(list); s.shared = {f: (a, b) for a, b, f, _ in OURS['shared']}
        for i, H in enumerate(s.zones): s.by[H[3]].append(i)
        starts = {H[4] for H in s.zones}; s.scripts = {}; s.odd = []
        for i, d in enumerate(s.files):
            if i in starts and i not in s.by and i not in s.shared: continue        # a zone's list of scripts that start by themselves
            k = Script(d, s.by.get(i, ())); (s.scripts.__setitem__(i, k) if k.ok else s.odd.append(i))
    def place(s, z): i = s.zones[z][13] & 0x3FF; return s.names[i] if i < len(s.names) else '?'
    def hidden(s, files_zones, flag):
        """People who are away while `flag` is set."""
        out = set()
        for z in files_zones:
            e = s.people[s.zones[z][11]]
            if len(e) < 8: continue
            p = 8 + e[4]*20
            for i in range(e[5]):
                v = struct.unpack_from('<18H', e, p + i*36)
                if v[4] == flag: out.add((v[0], v[1]))
        return sorted(out)
    def uses(s):
        for f, k in s.scripts.items():
            for p, c in sorted(k.code.items()):
                if c[0] in (VERSION, SAY): yield f, k, p, c[0], c[3]

def tell(G, k, zones, things):
    out = []; names = {**BASE, **k.own}
    for p, op, a in things:
        n = names.get(op, ('?',))[0]; more = ''
        if op in (0x23, 0x24) and (who := G.hidden(zones, a[0])): more = ' (%s %s)' % ('hides' if op == 0x23 else 'shows', ', '.join('person %d with look %d' % w for w in who))
        out.append('%s(%s)%s' % (n, ', '.join(map(str, a)), more))
    return out

def scripts(G, plain):
    old = collections.Counter((f, op, a) for f, _, _, op, a in plain.uses()); rows = []
    for f, k, p, op, a in G.uses():
        zones = G.by.get(f, []); first = G.shared.get(f, (1, 0))[0]
        row = dict(file=f, at=p, op=op, zones=zones, shared=f in G.shared, mine=bool(MINE & set(zones)), places=sorted({G.place(z) for z in zones}), numbers=[i + first for i, r in enumerate(k.reach) if p in r], old=old[f, op, a] > 0)
        if op == SAY: row.update(black=['message %d of text file %d, said by %s' % (a[2], a[0], a[3])], white=['message %d of text file %d, said by %s' % (a[1], a[0], a[3])], same=a[1] == a[2])
        else: b, w = differ(k, p); row.update(black=tell(G, k, zones, b), white=tell(G, k, zones, w), same=not b and not w)
        rows.append(row)
    return rows

def swaps(G):
    """The pieces of map and whole rooms that are others in White 2 (a/0/1/0), as (sort, Black 2's, White 2's, zones)."""
    d = G.rom.narc('a/0/1/0')[0]; m = G.rom.narc('a/0/0/9')[0]; _, w, h = struct.unpack_from('<IHH', m); cells = struct.unpack_from('<%dI' % (w*h), m, 8); owner = struct.unpack_from('<%dI' % (w*h), m, 8 + 4*w*h); out = []
    for p in range(0, len(d) - 15, 16):
        where, kind, when, *v = struct.unpack_from('<HBB5H', d, p)      # when: 1 the version, 2 the version and then White 2's season
        if when not in (1, 2) or kind == 0 and where: continue      # the second big map has the same pieces again
        zones = sorted({owner[i] for i, c in enumerate(cells) if c == v[0]} if kind == 0 else {i for i, H in enumerate(G.zones) if H[2] == v[0]})
        out.append(('piece' if kind == 0 else 'room', v[0], sorted(set(v[1:2] if when == 1 else v[1:5])), zones))
    return out

# Black 2's -> White 2's. In the plain games' wild lists wherever they have the first; from swarms and scripts only by family (the last three)
PLAIN = {546: 548, 547: 549, 574: 577, 575: 578, 576: 579, 325: 322, 326: 323, 629: 627, 427: 300, 428: 301, 240: 239, 367: 368, 214: 127, 616: 588, 588: 616, 539: 538, 538: 539}
FAMILY = {630: 628, 467: 466, 126: 125, 617: 589, 589: 617}
TABLES = {105: {568: 572}}        # by table: what the general map does not say
FORMS = {550: {0: 1, 1: 0}}      # Basculin's stripes change colour in every slot of the plain games
ONLY_WHITE2, ONLY_BLACK2 = [*range(49, 55), 105], [*range(55, 61), 104]      # Reversal Mountain's two caves and the two Routes 4: zones the other version has no way into

def turn(t, kind, form):
    """One slot of table t, as White 2 has it. Once, never twice: some rules go both ways."""
    new = TABLES.get(t, {}).get(kind, PLAIN.get(kind, FAMILY.get(kind, kind)))
    return (new, FORMS.get(kind, {}).get(form, form)) if new == kind else (new, 0)

def wild(G, plain):
    names = [l.split('=')[0].strip()[len('ENCOUNTERS_'):].lower() for l in (BW2 / 'generated/encounters.txt').read_text('utf8').splitlines() if l and l[0] != '#']; kinds = [l.split('=')[0].strip() for l in (BW2 / 'generated/species.txt').read_text('utf8').splitlines() if l and l[0] != '#']
    pk = load(ROOT / 'extracted/data/pokemon.json'); tables = lambda X: [g.parse_encounters(d) for d in X.rom.narc('a/1/2/7')]; ours, old = tables(G), tables(plain)
    assert ours == load(ROOT / 'extracted/data/encounters.json') and len(names) == len(old) == 135 and kinds.index('SPECIES_COTTONEE') == 546
    slots = lambda T, t: [(season, group, i, x['species'], x['form']) for season, s in T[t].items() for group, v in s['groups'].items() for i, x in enumerate(v['slots']) if x['species']]
    white = []; same = []; bad = collections.Counter()
    for t, name in enumerate(names):
        doc = load(BW2 / 'res/field/encounters' / (name + '.json')); real = []
        for season, group, i, kind, form in slots(old, t):
            v = doc[season][group]; b, w = ((v[k][i] if isinstance(v, dict) else v[i]) for k in ('black2', 'white2')); get = lambda e: (kinds.index(e[0]), e[3] if len(e) > 3 else 0)
            assert get(b) == (kind, form), (name, season, group, i); real.append(get(w))
            if turn(t, kind, form) != get(w): bad[t, pk[kind]['name'], pk[get(w)[0]]['name']] += 1
        white.append(real)
        if [x for x in slots(ours, t)] == [x for x in slots(old, t)]:
            same.append(t); assert [turn(t, k, f) for _, _, _, k, f in slots(ours, t)] == real, ('a table Boundless left alone must become plain White 2\'s', t)
    # checks
    rules = {**PLAIN, **FAMILY}; assert len(rules) == len(PLAIN) + len(FAMILY) and len(set(rules.values())) == len(rules); named = lambda i: 0 < i < len(pk) and pk[i] and pk[i]['name']
    assert all(named(a) and named(b) and a != b and (b not in rules or rules[b] == a) for a, b in rules.items())
    grows = lambda i: {e['species'] for e in pk[i]['evolves']}
    for a, b in rules.items():
        for c in grows(a): assert rules.get(c) in grows(b), ('a family is split', named(a), named(c))
    black, now = collections.Counter(), collections.Counter(); used = collections.defaultdict(lambda: [0, set()]); stripes = 0; here = {G.zones[z][10] & 0x1FFF for z in MINE}; changed = [0, 0]
    for t in range(len(ours)):
        for season, group, i, kind, form in slots(ours, t):
            new = turn(t, kind, form); hit = new != (kind, form); changed[0] += hit; changed[1] += hit and t in here; assert not hit or kind in FORMS or form == 0
            if t not in ONLY_WHITE2: black[kind] += 1
            if t not in ONLY_BLACK2: now[new[0]] += 1
            if hit and new[0] != kind: used[kind, new[0]][0] += 1; used[kind, new[0]][1].add(t)
            stripes += hit and new[0] == kind
    everyone = {x[3] for t in range(len(ours)) for x in slots(ours, t)}; assert everyone <= set(black) | set(now), 'someone is in neither version'
    zones = collections.defaultdict(list)
    for z, H in enumerate(G.zones): zones[H[10] & 0x1FFF].append(z)
    numbers = lambda s: sorted(s); text_ = lambda d: {str(k): v for k, v in d.items()}
    return dict(about="Boundless's Black 2 wild tables -> White 2's. Look at 'tables' for the table first, then 'map'; apply once to every slot at the same moment (some go both ways); levels, chances and rates stay; a replaced kind takes form 0; then 'forms' (kind -> form -> form). Table numbers are those of extracted/data/encounters.json.",
        map=text_(rules), tables={str(t): text_(v) for t, v in TABLES.items()}, forms={str(k): text_(v) for k, v in FORMS.items()}, from_plain_lists=sorted(PLAIN), by_family_only=sorted(FAMILY),
        tables_only_in_white2=ONLY_WHITE2, tables_only_in_black2=ONLY_BLACK2, tables_left_as_in_plain_black2=same,
        slots=[dict(black2=a, white2=b, names=[named(a), named(b)], slots=used[a, b][0], tables={str(t): zones[t] for t in sorted(used[a, b][1])}, in_remaster=sorted(used[a, b][1] & here)) for a, b in [*rules.items(), *((a, b) for v in TABLES.values() for a, b in v.items())]],
        slots_form_only=stripes, slots_changed=changed[0], slots_changed_in_remaster=changed[1], only_in_black2=numbers(set(black) - set(now)), only_in_white2=numbers(set(now) - set(black)),
        swarms={'311': 312, '313': 314, '185': 122, '168': 166}, swarms_about='Plain game code, for swarms only; not applied to the tables. The third to fourth swarm also move: Route 3 is 314 in White 2.'), bad, pk

if __name__ == '__main__':
    G, plain = Game(sys.argv[1]), Game(sys.argv[2])
    for X in (G, plain): print(len(X.scripts), 'script files', sum(len(k.code) for k in X.scripts.values()), 'commands; not read to the end:', {f: sorted(set(k.bad)) for f, k in X.scripts.items() if k.bad})
    assert not any(k.bad for X in (G, plain) for k in X.scripts.values())
    asked = sum(op == SAY for *_, op, _ in plain.uses()); theirs_ = sum(p.read_text('utf8').count('ActorMessageVersioned') for p in (BW2 / 'res/field/scripts').glob('*.s')); assert asked == theirs_, (asked, theirs_)     # every 0x49 the decompilation has
    for f, k in G.scripts.items():      # none in bytes that no jump reaches
        seen = set().union(*(range(p, c[4]) for p, c in k.code.items())) if k.code else set()
        for p in range(len(k.d) - 3):
            if p not in seen and U16(k.d, p) == VERSION and U16(k.d, p + 2) in range(0x8000, 0x8040): print('  0xE0 in bytes not reached: file', f, hex(p))
    rows = scripts(G, plain); own = lambda G, r: ', '.join(str(G.zones[z][5]) for z in r['zones'][:3])
    out = ['# Every use of 0xE0 and 0x49 in Boundless Black 2', '', 'Made by versions.py. Numbers only. "own text" is the zone\'s own text file. Script numbers are as people, signs and triggers give them. Positions are in the script file.', 'A file marked * is a zone the remaster has. "Changed" means Boundless\'s use has other numbers than plain Black 2\'s.', '']
    for head, some in (('Zones the remaster has', [r for r in rows if r['mine']]), ('Shared scripts', [r for r in rows if r['shared']]), ('Other zones', [r for r in rows if not r['mine'] and not r['shared']])):
        out += ['## %s (%d)' % (head, len(some)), '']; last = None
        for r in some:
            if r['file'] != last: last = r['file']; out += ['', '### %s, zone %s, script file %d%s%s' % ('/'.join(r['places']) or 'shared', ', '.join(map(str, r['zones'])) or '-', r['file'], '*' if r['mine'] else '', ', own text %s' % own(G, r) if r['zones'] else ''), '']
            say = lambda l: '; '.join(l).replace('text file 1024', 'own text') or 'nothing of its own'
            out += ['- **%s** at 0x%X, script %s%s' % ('0x%X' % r['op'], r['at'], ', '.join(map(str, r['numbers'])), '' if r['old'] else ' (changed)')] + (['  - asks, but nothing differs'] if r['same'] else ['  - Black 2: ' + say(r['black']), '  - White 2: ' + say(r['white'])])
        out.append('')
    (HERE / 'scripts.md').write_text('\n'.join(out), 'utf8')
    data, bad, pk = wild(G, plain); (HERE / 'white2_wild.json').write_text(json.dumps(data, ensure_ascii=False, indent=1), 'utf8'); back = load(HERE / 'white2_wild.json'); assert back == data
    print(len(rows), 'uses;', sum(r['op'] == VERSION for r in rows), 'of 0xE0;', sum(r['same'] for r in rows), 'without effect; in the remaster', sum(r['mine'] for r in rows), 'of them without effect', sum(r['mine'] and r['same'] for r in rows), 'in zones', sorted({z for r in rows if r['mine'] for z in r['zones']}))
    for r in data['slots']: print('  ', r['names'], r['slots'], list(r['tables']), 'remaster', r['in_remaster'])
    print({k: data[k] for k in ('slots_form_only', 'slots_changed', 'slots_changed_in_remaster')}, 'left as plain', len(data['tables_left_as_in_plain_black2'])); N = lambda l: [pk[i]['name'] for i in l]
    print('only Black 2', len(data['only_in_black2']), N(data['only_in_black2']), 'only White 2', len(data['only_in_white2']), N(data['only_in_white2'])); print('where the map is not plain White 2', dict(bad))
    for w in swaps(G): print('  ', *w, [G.place(z) for z in w[3]][:3], 'remaster' if MINE & set(w[3]) else '')
