"""The Pokedex out of the ROM: its two orders, what it says of each Pokemon, where they live, and all box icons. Run after battle.py, then import.

    python pokedex.py ROM

game/dex.json: unova and national, the Pokemon in the order of their numbers (Victini, 0, first; Bulbasaur, 1, first). entries, by number of the
Pokemon or form: whose form it is, kind, height, weight, description. where, by Pokemon: [place, ways to meet it]. ui/dexmini.png: icons by national number, two pictures each."""
import collections, json, re, struct, sys
from pathlib import Path
from PIL import Image
sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent.parent / 'notes' / 'gemini' / 'pictures')]
import pictures as P
from nds import Rom, lz, pages, text

OUT = Path(__file__).parent.parent / 'extracted'
rom = Rom(sys.argv[1]); banks = rom.narc('a/0/0/2'); read = P.Pictures(sys.argv[1])
lines = lambda bank: [' '.join(' '.join(pages(v)).split()) for v in text(banks[bank])]
load = lambda name: json.loads((OUT / name).read_text('utf8'))
pokemon, encounters, battle, scenes = load('data/pokemon.json'), load('data/encounters.json'), load('battle/battle.json'), load('game/scenes.json')['scenes']
OWN = 710                                 # Boundless's added Pokemon begin here in the game's own numbers; in the texts elsewhere:
KIND, TEXT = -60, 23
FORMS = range(1109, 1271)                 # the texts of its added forms, in the order of the forms. Which is whose is told by height and weight

numbers = struct.unpack('<%dH' % OWN, rom.narc('a/0/1/6')[709][:2*OWN])                  # this "Pokemon" holds the Unova numbers; 999: none
at = {n: s for s, n in enumerate(numbers) if s and n != 999 and s < 650}; unova = [at[n] for n in range(len(at))]
national = list(struct.unpack('<1025H', rom.narc('a/0/9/7')[3]))                         # the search's list "by number"
kinds, said, tall, heavy = lines(464), lines(442), lines(451), lines(471)
number = lambda s: float((re.search(r'\d+\.?\d*', s.replace(',', '')) or [-9])[0])
inches = lambda s: (lambda m: int(m[1])*12 + int(m[2]) if m else -9)(re.match(r"(\d+)'(\d+)", s))
def fits(i, t): return abs(pokemon[i]['weight']*.220462 - number(heavy[t])) < .15 and abs(pokemon[i]['height']*3.937 - inches(tall[t])) <= 1.2
entries = {}
for s in national:
    t = s + TEXT if s >= OWN else s; assert fits(s, t), s
    entries[s] = [s, kinds[s + KIND if s >= OWN else s], tall[t], heavy[t], said[t]]
    p = pokemon[s]
    for i in range(p['first_form'], p['first_form'] + p['form_count'] - 1) if p['first_form'] else ():
        mine = [t for t in FORMS if fits(i, t)]; f = mine[0] if len(mine) == 1 else t
        entries[i] = [s, entries[s][1], tall[f], heavy[f], said[f]]
base = {i: e[0] for i, e in entries.items()}

WAYS = dict(grass='tall grass', dark_grass='tall grass', shaking_grass='tall grass', surf='surfing', rippling_surf='surfing', fishing='fishing', rippling_fishing='fishing')
zones = rom.narc('a/0/1/2')[0]; where = collections.defaultdict(dict)
for z in scenes:
    n = struct.unpack_from('<H', zones, int(z)*48 + 20)[0] & 0x1FFF
    for season in encounters[n].values() if n < len(encounters) else ():
        for group, g in season['groups'].items():
            for s in {v['species'] for v in g['slots'] if v['species'] and g['rate']}: where[s].setdefault(battle['places'][z], {})[WAYS[group]] = 1
for w in where.values():
    for place in w: w[place] = ', '.join(v for v in dict.fromkeys(WAYS.values()) if v in w[place])

# the icons
def inks(p, bank): return [(0, 0, 0, 0)] + [tuple((v >> s & 31)*255//31 for s in (0, 5, 10)) + (255,) for v in struct.unpack_from('<15H', p, p.find(b'TTLP') + 24 + bank*32 + 2)]
minis = rom.narc('a/0/0/7'); c = lz(minis[0]); colours = [inks(c, n) for n in range(3)]
sheet = Image.new('RGBA', (2048, (len(national) + 63)//64*64))
for k, s in enumerate(national):
    i, ink = read.icon(s); g = lz(minis[i]); p = g.find(b'RAHC') + 8; tiles = g[p + struct.unpack_from('<I', g, p + 20)[0]:]; im = Image.new('RGBA', (32, 64))
    im.putdata([colours[ink][tiles[t//2] >> 4*(t & 1) & 15] for y in range(64) for x in range(32) for t in [(y//8*4 + x//8)*64 + y % 8*8 + x % 8]]); sheet.paste(im, (k % 64*32, k//64*64))

lists, page, info = lines(478), lines(441), lines(362)
words = dict(unova=lists[0], national=lists[1], seen=lists[2], caught=lists[3], ht=page[10], wt=page[11], cry=page[181], nowhere=page[128], info=info[50], habitat=info[52], habitats=info[56], **{'season%d' % i: page[191 + i] for i in range(4)})
names = [p and p['name'] for p in battle['pokemon']]; name = lambda s: names[s]
assert unova[:4] == [494, 495, 496, 497] and len(unova) == 301 and name(unova[300]) == 'Genesect'
assert sorted(national) == [*range(1, 650), *range(OWN, 1086)] and [name(national[n - 1]) for n in (25, 650, 656, 1025)] == ['Pikachu', 'Chespin', 'Froakie', 'Pecharunt']
assert entries[656 + 54][1] == 'Bubble Frog Pok\u00e9mon' and entries[723][4].startswith('This Pok\u00e9mon can bond') and entries[498][2:4] == ['1\'08"', '21.8 lbs.']
assert base[1323] == 263 and entries[1309][4].startswith('After losing a territorial struggle') and set(map(int, battle['pictures'])) <= entries.keys()
assert list(words.values()) == ['UNOVA POK\u00c9DEX', 'NATIONAL POK\u00c9DEX', 'SEEN', 'OBTAINED', 'HT', 'WT', 'CRY', 'Area Unknown', 'INFO', 'HABITAT', 'HABITAT LIST', 'Spring', 'Summer', 'Autumn', 'Winter'] and where[713] == {'Route 19': 'tall grass'}
letters = load('game/scenes.json')['font']['chars']; assert not {c for e in entries.values() for v in e[1:] for c in v if str(ord(c)) not in letters}

(OUT / 'game' / 'dex.json').write_text(json.dumps(dict(unova=unova, national=national, entries=entries, unknown=[kinds[0], tall[0], heavy[0]], where={s: list(w.items()) for s, w in where.items()}, words=words), ensure_ascii=False), 'utf8')
sheet.save(OUT / 'ui' / 'dexmini.png'); print(len(unova), 'of Unova,', len(national), 'in all,', len(entries), 'entries with the forms;', len(where), 'live in the places there are')
