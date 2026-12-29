"""Reads Pokemon, moves, trainers and wild encounters out of the Boundless ROM into extracted/data/ (never into git).

    python data.py ROM

pokemon.json, moves.json and trainers.json: lists, by the game's own numbers (past the last name come other forms); null where there is none.
encounters.json: by the number a zone has for them. names.json: items, abilities, types, natures and trainer classes, by number;
and chart, how strong an attack type (row) is on another (column): 0, 2 half, 4 plain, 8 double."""
import json, re, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from nds import Rom, blz, pages, text
import gen5_data as g

OUT = Path(__file__).parent.parent / 'extracted' / 'data'
rom = Rom(sys.argv[1]); banks = rom.narc('a/0/0/2')
def names(bank): return [''.join(chr(c) for c in v if c < 0xF000) for v in text(banks[bank])]
def at(l, i): return l[i] if i < len(l) else ''

species, move_names, trainer_names = names(90), names(403), names(382)
others = dict(items=names(64), abilities=names(374), types=names(398), natures=names(27), classes=names(383))
code, _, _, size = struct.unpack_from('<4I', rom.d, 0x20); code = blz(rom.d[code:code + size]); n = len(others['types'])
where = code.find(bytes([4, 4, 4, 4, 4, 2, 4, 0, 2] + [4]*9)); others['chart'] = [list(code[where + i*n:where + i*n + n]) for i in range(n)]    # found by its first row, Normal's
NOT_ONE = 709          # its place in the list of Pokemon holds another table
pokemon = [None if i == NOT_ONE else dict(name=at(species, i), **g.parse_personal(p), learns=g.parse_learnset(l)['entries'], evolves=g.parse_evolutions(e))
           for i, (p, l, e) in enumerate(zip(rom.narc('a/0/1/6'), rom.narc('a/0/1/8'), rom.narc('a/0/1/9'), strict=True))]
moves = [dict(name=n, **g.parse_move(d)) for n, d in zip(move_names, rom.narc('a/0/2/1'), strict=True)]
teams = rom.narc('a/0/9/2')       # after the trainers' own come 57 lists of natures, IVs and EVs; whose they are is not known yet
trainers = [None]
for i, d in enumerate(rom.narc('a/0/9/1')[1:], 1):
    t = g.parse_trainer(d); trainers.append(dict(name=trainer_names[i], **t, **(g.parse_team(teams[i], t['kind'], t['count']) if t['count'] else dict(party=[]))))
encounters = [g.parse_encounters(d) for d in rom.narc('a/1/2/7')]

# numbers that point nowhere, or a well-known Pokemon or move that looks wrong, mean it was read wrong
b = pokemon[1]; assert b['name'] == 'Bulbasaur' and list(b['stats'].values()) == [45, 49, 49, 45, 65, 65] and [others['types'][t] for t in b['types']] == ['Grass', 'Poison']
q = next(m for m in moves if m['name'] == 'Earthquake'); assert (q['power'], q['accuracy'], q['pp'], others['types'][q['type']]) == (100, 100, 10, 'Ground')
chart = lambda a, d: others['chart'][others['types'].index(a)][others['types'].index(d)]
assert where > 0 and {v for r in others['chart'] for v in r} == {0, 2, 4, 8} and (chart('Dragon', 'Fairy'), chart('Fairy', 'Dragon'), chart('Water', 'Fire'), chart('Electric', 'Ground')) == (0, 8, 8, 0)
real = lambda i: i < len(species) and species[i]
for p in filter(None, pokemon):
    assert max(p['types']) < len(others['types']) and max(p['abilities']) < len(others['abilities']) and max(p['held_items']) < len(others['items'])
    assert all(0 < r['move'] < len(moves) and r['level'] <= 100 for r in p['learns'])
for m in (m for t in trainers[1:] for m in t['party']):
    assert real(m['species']) and m['level'] and m.get('item', 0) < len(others['items']) and max(m.get('moves', [0])) < len(moves), m
for s in (s for e in encounters for v in e.values() for k in v['groups'].values() for s in k['slots']): assert (not s['species'] or real(s['species'])) and s['min_level'] <= s['max_level'] <= 100, s

# evolving: well-known lines, and every plain sentence of the man in Boundless who tells how a Pokemon evolves
grows = lambda name: [(e['method'], e['param'], species[e['species']], e['form']) for e in pokemon[species.index(name)]['evolves']]
assert grows('Bulbasaur') == [(4, 16, 'Ivysaur', -1)] and grows('Dewott') == [(4, 36, 'Samurott', -1), (44, 108, 'Samurott', 1)] and grows('Swadloon') == [(1, 0, 'Leavanny', -1)] and grows('Pawmo') == [(38, 1000, 'Pawmot', -1)]
kinds = {(e['method'], e['param']) for p in pokemon if p for e in p['evolves']}; item = {n: i for i, n in reversed(list(enumerate(others['items'])))}; told = set()
for s in (' '.join(' '.join(pages(v)).split()) for v in text(banks[395])[65:]):
    for ask, kind in ((r'at Lv\. (\d+)\.', 4), (r'at Lv\. (\d+) during the day', 32), (r'at Lv\. (\d+) at night', 33), (r'at Lv\. (\d+) while it is raining', 35), (r'at Lv\. (\d+) if it is \u2640', 24), (r'walk (1,000) steps', 38), (r'use an? ([^.]*?) on it\.', 8)):
        for v in re.findall(ask, s):
            k = item[v] if kind == 8 else int(v.replace(',', '')); told.add((kind, k)); assert (kind, k) in kinds or kind == 8 and (44, k) in kinds, (s, kind, k)
    for v in re.findall(r'at Lv\. (\d+) with a Dark-type', s): assert (34, others['types'].index('Dark') << 8 | int(v)) in kinds, s
assert len(told) > 60, len(told)
real_form = lambda e: real(e['species']) and e['form'] < pokemon[e['species']]['form_count']
assert all(real_form(e) for p in pokemon if p for e in p['evolves'])

assert trainers[156]['name'] == 'Cheren' and trainers[169]['name'] == 'Seymour'

OUT.mkdir(parents=True, exist_ok=True)
for name, what in dict(pokemon=pokemon, moves=moves, trainers=trainers, encounters=encounters, names=others).items(): (OUT / (name + '.json')).write_text(json.dumps(what, ensure_ascii=False), 'utf8')
print(len(pokemon) - 1, 'Pokemon and forms', len(moves), 'moves', len(trainers) - 1, 'trainers', len(encounters), 'encounter tables')
