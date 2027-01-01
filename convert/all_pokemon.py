"""Read-only: which Pokemon Unova offers in Black 2 and in White 2, and what is missing (notes/PLAN.md, M0 step 7).

    python convert/all_pokemon.py [--strict] [ROM]        (--strict: exit code 1 when something is missing)

Today: the converted zones and the ways of evolving Evolve.cpp has. ROM: everything found in Boundless, with every way of evolving."""
import collections, json, re, struct, sys, textwrap
from pathlib import Path
sys.dont_write_bytecode = True; sys.stdout.reconfigure(encoding='utf8'); ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / 'notes/black-white/data'))
from probe import C, SIZE, Game
from nds import pages, text
load = lambda p: json.loads((ROOT / p).read_text('utf8')); told = lambda p: (ROOT / p).read_text('utf8')
BLACK2, WHITE2, DITTO, UNKNOWN_GROUP, ANY = 23, 22, 132, 15, 0
# Boundless's own commands, sizes from notes/black-white/versions/versions.py; without them some files cannot be read on
C.update({'363': ['', ''], '364': ['', 'HH'], '365': ['', ''], '367': ['', ''], '369': ['', 'V'], '389': ['', 'A']})
GIFT = {372: (0, None, 'fight'), 663: (0, 2, 'fight'), 268: (1, 2, 'gift'), 270: (1, 2, 'gift'), 271: (1, 2, 'egg'), 290: (1, 2, 'gift'), 291: (1, 2, 'gift'), 746: (1, None, 'gift')}     # command: where its species and form are, and the way; starters and fossils are gifts
TRADE, CALLS = 436, (27, 28, 33)

def grow(have, evolves, babies, ways=None):
    """Everything that comes of these by evolving (only in `ways`, if given) and breeding."""
    have = set(have)
    while True:
        new = {to for i in have for how, _, to in evolves(i) if ways is None or how in ways} | {b for i in have for b in babies(i, have)}
        if new <= have: return have
        have |= new

def check():      # 1 grows into 2, and by trade (5) into 3; 2 and 3 have the child 1; 4 breeds only beside 9
    evolves = lambda i: {1: [(4, 16, 2)], 2: [(5, 0, 3)]}.get(i, []); babies = lambda i, have: {1} if i in (2, 3) else {5} if i == 4 and 9 in have else set()
    assert grow({2}, evolves, babies) == {1, 2, 3} and grow({1}, evolves, babies, {4}) == {1, 2} and grow({3}, evolves, babies, {4}) == {1, 2, 3}
    assert grow({4}, evolves, babies) == {4} and grow({4, 9}, evolves, babies) == {4, 5, 9} and grow((), evolves, babies) == set()
check()

args = [a for a in sys.argv[1:] if a != '--strict']; g = Game(args[0] if args else re.search(r'^R="(.+)"', told('convert/all.sh'), re.M)[1])
B, eggs, scenes, story, turns, versions, legends = load('extracted/battle/battle.json'), load('extracted/game/eggs.json'), load('extracted/game/scenes.json')['scenes'], load('extracted/game/story.json'), load('convert/white2_wild.json')['map'], load('notes/black-white/versions/white2_wild.json'), load('convert/legends.json')
mons = B['pokemon']; name = [p['name'] if p else '' for p in mons]; real = set(load('extracted/game/dex.json')['national']); kinds = {int(i): v for i, v in eggs['kinds'].items()}; legends = {int(i): v for i, v in legends.items()}
assert all(name[i] == v['name'] for i, v in legends.items()) and set(legends) < real, 'legends.json has other numbers than the game'
base = lambda i: kinds[i][0]; index = lambda s, f: eggs['forms'][str(s)] + f - 1 if f and str(s) in eggs['forms'] else s
places = [' '.join(' '.join(pages(v)).split()) for v in text(g.rom.narc('a/0/0/2')[109])]; place = lambda z: '%s %d' % (places[g.zones[z*48 + 26]], z)
made = told('Source/Remaster/Evolve.cpp').split('FDex::Ripe')[1].split('default:')[0]; made = {int(n) for n in re.findall(r'case (\d+):|E\.How == (\d+)', made) for n in n if n}; assert {1, 4, 8, 44} <= made

def babies(i, have):
    """What its Egg holds, as Breeding.cpp's Bred does."""
    s, f, group = kinds[i][:3]; gender = mons[i]['gender']
    if s not in real or s == DITTO or group == UNKNOWN_GROUP or gender in (0, 255) and DITTO not in have: return set()
    row = eggs['rows'].get(str(i)); child, form = eggs['child'].get(str(s), [s, 0])
    if row: child = row[0]
    some = {29, 32} if s in (29, 32, 33, 34) else {313, 314} if s in (313, 314) else {489} if s == 490 else {child}
    some |= {other for c, _, other in eggs['incense'] if c in some}; out = {index(c, form if c == child else 0) for c in some}
    if row: out |= {child, index(child, row[1])}      # its own form only with an Everstone
    if s in (412, 413, 422, 423, 550) or any(r[0] == s and f <= r[2] for r in eggs['passed']): out.add(index(child, f))
    return out
evolves = lambda i: mons[i]['evolves']

# ---- scripts ----
shared = story['shared']; U16 = lambda d, p: struct.unpack_from('<H', d, p)[0]
def starts(d):
    p = 0; out = []
    while p + 4 <= len(d) and U16(d, p) != 0xFD13: out.append(p + 4 + struct.unpack_from('<I', d, p)[0] & 0xFFFFFFFF); p += 4
    return out
def walk(d, froms, var=None):
    """Every command on the way from these starts: {(place, command, operands, what `var` holds there)}."""
    out = set(); seen = set(); todo = [(p, None, ()) for p in froms]
    while todo:
        p, x, back = todo.pop()
        while (p, x, back) not in seen and p + 2 <= len(d):
            seen.add((p, x, back)); op = U16(d, p); form = C.get(str(op), [0, None])[1]
            if form is None: break      # a place's own command: what follows is not read
            q = p + 2 + sum(SIZE[c] for c in form)
            if q > len(d): break
            a = struct.unpack_from('<' + form.replace('A', 'H').replace('V', 'H'), d, p + 2); out.add((p, op, a, x))
            if var and op in (40, 42) and a[0] == var: x = a[1]
            to = q + a[-1] & 0xFFFFFFFF if op in (4, 0x1E, 0x1F, 0x20) else None
            if op in (4, 0x20): todo.append((to, x, (back + (q,))[-8:]))
            elif to is not None: todo.append((to, x, back))
            if op == 5 and back: q, back = back[-1], back[:-1]
            elif op in (2, 4, 5, 0x1D, 0x1E): break
            p = q
    return out
by = collections.defaultdict(list)
for z in range(len(g.zones)//48): by[g.zone(z)[3]].append(z)
own = [f for f in {*by, *(s[2] for s in shared)} if f < len(g.scripts)]; every = {f: walk(g.scripts[f], starts(g.scripts[f])) for f in own}; table = [struct.unpack_from('<27I', t) for t in g.rom.narc('a/1/6/3')]
only = collections.defaultdict(set)      # what only one version gives: (file, species), from the list of the scripts that ask
for part in re.split(r'^### ', told('notes/black-white/versions/scripts.md'), flags=re.M)[1:]:
    file = int(re.search(r'script file (\d+)', part)[1])
    for b, w in re.findall(r'- Black 2: (.*)\n  - White 2: (.*)', part):
        b, w = ({int(s) for s in re.findall(r'(?:CallWildBattle\w*\(|(?:PokemonPartyAdd|BoxAdd)\w*\(\d+, )(\d+)', t)} for t in (b, w)); only[BLACK2] |= {(file, s) for s in b - w}; only[WHITE2] |= {(file, s) for s in w - b}
def gifts(f, froms):
    """[(way, species with form, what is asked for it)] of these scripts of a file."""
    d = g.scripts[f]; out = set()
    for p, op, a, _ in walk(d, froms):
        if op == TRADE and a[0] < 0x4000: t = table[a[0]]; out.add(('trade', index(t[1], t[2]), t[23]))
        if op not in GIFT: continue
        at, form, way = GIFT[op]; s = a[at]; some = {s}
        if s >= 0x4000:
            some = {x for q, _, _, x in walk(d, froms, s) if q == p and x}
            if not some and s < 0x8000: some = {b[1] for c in every.values() for _, o, b, _ in c if o == 25 and b[0] == s}      # chosen by Boundless's code; the scripts only ask which it is
        out |= {(way, index(s, a[form] if form and a[form] < 0x4000 else 0), ANY) for s in some if s in real}
    return out
def called(numbers):
    """The shared scripts behind these numbers, and those they call."""
    out = set(); todo = list(numbers)
    while todo:
        n = todo.pop(); hit = next(((f, n - a) for a, b, f, _ in shared if a <= n <= b), None)
        if not hit or hit in out or hit[1] >= len(starts(g.scripts[hit[0]])): continue
        out.add(hit); todo += [a[0] for _, op, a, _ in walk(g.scripts[hit[0]], [starts(g.scripts[hit[0]])[hit[1]]]) if op in CALLS]
    return out

# ---- where: [(species with form, way, place, what is asked for it)] ----
BOTH = (BLACK2, WHITE2); today = {v: set() for v in BOTH}; rom = {v: set() for v in BOTH}
E = load('extracted/data/encounters.json'); wild = lambda v, i: turns.get(str(i), i) if v == WHITE2 else i
for way, tables in {'grass': 'wild', 'surf': 'surf', 'fishing': 'fishing', 'dark grass': 'dark', 'shaking grass': 'shaking', 'rippling surf': 'rippling'}.items():
    for z, pools in B[tables].items():
        for v in BOTH: today[v] |= {(w if str(w := wild(v, s[0])) in B['pictures'] else s[0], way, place(int(z)), ANY) for pool in pools for s in pool['slots'] if s[0] and pool['rate']}      # Version.cpp leaves one without a picture as it is
for z in range(len(g.zones)//48):
    n = struct.unpack_from('<H', g.zones, z*48 + 20)[0] & 0x1FFF
    for season in E[n].values() if n < len(E) else ():
        for group, pool in season['groups'].items():
            for v, other in ((BLACK2, 'tables_only_in_white2'), (WHITE2, 'tables_only_in_black2')):
                if pool['rate'] and n not in versions[other]: rom[v] |= {(wild(v, index(s['species'], s['form'])), group.replace('_', ' '), place(z), ANY) for s in pool['slots'] if s['species']}
def add(where, f, froms, at):
    for way, i, asked in gifts(f, froms):
        for v, other in ((BLACK2, WHITE2), (WHITE2, BLACK2)):
            if (f, base(i)) not in only[other]: where[v].add((i, way, at, asked))
numbers = collections.defaultdict(set)
for z, s in scenes.items():
    f = s['script']; add(today, f, starts(g.scripts[f]), place(int(z)))
    for n in [p['script'] for k in ('people', 'signs', 'triggers') for p in s[k]] + [a[0] for _, op, a, _ in every[f] if op in CALLS]: numbers[n].add(int(z))
for n, zs in numbers.items():
    for f, k in called([n]): add(today, f, [starts(g.scripts[f])[k]], place(min(zs)))
for f in own: add(rom, f, starts(g.scripts[f]), place(by[f][0]) if by[f] else 'shared script %d' % f)
hollows = {int(k): v['who'] for k, v in story['grottos'].items()}
for n, d in enumerate(g.rom.narc('a/2/7/3')):
    for v, half in ((WHITE2, 0), (BLACK2, 78)): rom[v] |= {(s, 'grotto', 'Hidden Grotto %d' % n, ANY) for k in (0, 26, 52) for s in struct.unpack_from('<4H', d, half + k)}
for v in BOTH:
    today[v] |= {(s, 'grotto', 'Hidden Grotto %d' % n, ANY) for n, s in hollows.items()}; rom[v] |= today[v]
    rom[v] |= {(index(t[1], t[2]), 'trade', 'Ferris wheel friend', ANY) for t in table[:24]}

def offered(where, ways):
    have = set()
    while True:      # a trade counts once what is asked for can be had
        new = grow(have | {i for i, _, _, asked in where if asked == ANY or asked in {base(h) for h in have}}, evolves, babies, ways)
        if new == have: return {base(i) for i in have} & real
        have = new

family = {s: s for s in real}
def head(s):
    while family[s] != s: s = family[s]
    return s
for i, p in enumerate(mons):
    if p and i in kinds and base(i) in real:
        for to in [*(base(e[2]) for e in p['evolves']), *map(base, babies(i, {DITTO}))]: family[head(to)] = head(base(i))
families = collections.defaultdict(set)
for s in real: families[head(s)].add(s)
grown_up = {base(e[2]) for i, p in enumerate(mons) if p and i in kinds for e in p['evolves'] if base(e[2]) != base(i)}; families = {min(m - grown_up): m for m in families.values()}      # called by their youngest; assert all(len({s in legends for s in m}) == 1 for m in families.values()), 'a family is half legendary'
plain = {k: m for k, m in families.items() if k not in legends}; ordinary = real - set(legends); home = {s for s, v in legends.items() if v['home'] == 'Unova'}

shown = {}
def show(title, some):
    if some and shown.get(title) == some: return print('%s (%d): the same as in Black 2' % (title, len(some)))
    shown[title] = some; print(textwrap.fill('%s (%d): %s' % (title, len(some), ', '.join(some) or 'none'), 160, subsequent_indent='    ', break_on_hyphens=False))
names = lambda some: [name[s] for s in sorted(some)]; rows = []; wrong = False; short = {BLACK2: 'Black 2', WHITE2: 'White 2'}; notes = {}
for v in BOTH:
    now, grown, all_ = offered(today[v], made), offered(today[v], None), offered(rom[v], None); notes[v] = now, grown, all_
    full = lambda have: (sum(bool(m & have) for m in plain.values()), sum(m <= have for m in plain.values()), len(ordinary & have), len(home & have))
    rows += [(short[v] + ' today', *full(now)), (short[v] + ', all of the ROM', *full(all_))]; wrong |= bool((ordinary | home) - now)
print('version | families: one of them, of %d | families: all of them | ordinary Pokemon, of %d | Unova\'s legendaries, of %d' % (len(plain), len(ordinary), len(home)))
for r in rows: print(*r, sep=' | ')
for v in BOTH:
    now, grown, all_ = notes[v]; gone = {k: m for k, m in plain.items() if not m & now}; print('\n== %s, today ==' % short[v])
    for what, where in (('today', today[v]), ('all of the ROM', rom[v])): print('species by way,', what + ':', ', '.join('%s %d' % (w, n) for w, n in sorted(collections.Counter(w for w, _ in {(w, base(i)) for i, w, _, _ in where}).items())))
    show('families missing, only in zones not converted', names(k for k, m in gone.items() if m & all_)); show('families missing, nowhere', names(k for k, m in gone.items() if not m & all_))
    rest = ordinary - now - {s for m in gone.values() for s in m}
    show('family is there, its way of evolving is not made yet', names(rest & grown)); show('family is there, this one only from zones not converted', names(rest & all_ - grown)); show('family is there, this one nowhere', names(rest - all_))
    show("Unova's legendaries missing, only in zones not converted", names(home - now & all_)); show("Unova's legendaries missing, nowhere", names(home - now - all_))
    at = collections.defaultdict(set)
    for i, way, where, _ in today[v]:
        if base(i) in legends and base(i) not in home: at[base(i)].add('%s %s' % (way, where))
    show('foreign legendaries offered', ['%s (%s; %s)' % (name[s], legends[s]['home'], ', '.join(sorted(at[s]))) for s in sorted(at)]); show('foreign legendaries by evolving those', names((now & set(legends)) - home - set(at)))
    show('foreign legendaries in the ROM, not offered yet', names((all_ & set(legends)) - home - now))
sys.exit('--strict' in sys.argv and wrong)
