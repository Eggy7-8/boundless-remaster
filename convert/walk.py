"""The Pokemon that walks behind the player, which Boundless adds: ROM -> extracted/mons/w*.png and shiny/w*.png (8 pictures each: north, south, west, east, two each), ui/emotes.png and game/walk.json.
Run after battle.py, which empties mons/:  python convert/walk.py ROM"""
import bisect, json, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from nds import Rom, blz, pages, text
from nitro import Textures
from PIL import Image

OUT = Path(__file__).parent.parent / 'extracted'; rom = Rom(sys.argv[1]); pictures = rom.narc('a/0/4/8'); effects = rom.narc('a/0/7/4')
at, _, ram, size = struct.unpack_from('<4I', rom.d, 0x20); arm9 = blz(rom.d[at:at + size]); p = arm9.find(bytes.fromhex('2106c0de')); start, end, data = struct.unpack_from('<3I', arm9, p - 28)
HACK = 0x21FD080; q = data - ram      # the hack's own block, loaded behind the rest
for t in range(start - ram, end - ram, 16):
    to, long = struct.unpack_from('<2I', arm9, t)
    if to == HACK: break
    q += long
else: raise SystemExit("the hack's block is missing")
code = lambda a, form: struct.unpack_from(form, arm9, q + a - HACK)
KNOWN = code(0x220FE74, '<34I'); BEFORE = code(0x220F75C, '<34H'); FORMS = code(0x220FC98, '<238H')
def row(species, form):
    """Its place among the pictures: every species in turn, each with its other forms behind it."""
    if species > 0x43F or not KNOWN[species >> 5] >> (species & 31) & 1: return None
    key = species << 5 | form; i = bisect.bisect_left(FORMS, key)
    if form and (i == len(FORMS) or FORMS[i] != key): return None
    return BEFORE[species >> 5] + bin(KNOWN[species >> 5] & (1 << (species & 31)) - 1).count('1') + bool(form) + i
def strip(T):
    fr = [T.image(n, next(iter(T.pal))) for n in T.tex]; w, h = fr[0].size; im = Image.new('RGBA', (w*len(fr), h)); [im.paste(f, (i*w, 0)) for i, f in enumerate(fr)]; return im, len(fr)

pokemon = json.loads((OUT / 'data/pokemon.json').read_text('utf8')); battle = json.loads((OUT / 'battle/battle.json').read_text('utf8')); scenes = json.loads((OUT / 'game/scenes.json').read_text('utf8'))['scenes']
form = {p['first_form'] + k: (s, k + 1) for s, p in enumerate(pokemon) if p and p['name'] and p['first_form'] for k in range(p['form_count'] - 1)}
sizes = {}
for i in map(int, battle['pictures']):
    r = row(*form.get(i, (i, 0)))
    if r is None: r = row(form.get(i, (i, 0))[0], 0)      # a form without its own walks as the first
    if r is None: print('  %d has no walking pictures' % i); continue
    im, n = strip(Textures(pictures[975 + 2*r])); assert n >= 8, i; im = im.crop((0, 0, 8*im.height, im.height))      # one has four more
    strip(Textures(pictures[976 + 2*r]))[0].crop((0, 0, *im.size)).save(OUT / 'shiny' / ('w%d.png' % i))
    im.save(OUT / 'mons' / ('w%d.png' % i)); sizes[i] = im.height
assert sizes[498] == 32 and row(1, 0) == 0 and len({row(s, 0) for s in (1, 4, 19, 25, 498)}) == 5
faces = [strip(Textures(effects[159 + i]))[0] for i in range(28)]; im = Image.new('RGBA', (28*16, 16)); [im.paste(f, (i*16, 0)) for i, f in enumerate(faces)]; im.save(OUT / 'ui' / 'emotes.png')      # 14 feelings, two pictures each

said = [pages(m) for m in text(rom.narc('a/0/0/3')[407])]; assert said[23][0].startswith('A strange sound')
places = struct.unpack('<%dH' % (len(effects[191])//2), effects[191])
answers = []
for r in struct.iter_unpack('<40sIHHbbH', effects[192]):
    turns = []
    for k in range(5):
        move, word, sound, feeling = struct.unpack_from('<HHHB', r[0], k*8)
        if move == 0xFFFF: break
        turns.append([move, word + 16 if word else 0, sound, feeling])
    answers.append(dict(turns=turns, asks=[r[2], r[3]] if r[1] else [], friend=r[4], mood=r[5]))      # move: 1 on; a place in `moves`; asks: the answers' numbers, 1 on, to yes and to no
moves = [[list(struct.unpack_from('<6b', effects[193], i*80 + k*8)) for k in range(10) if effects[193][i*80 + k*8] != 0xFF] for i in range(len(effects[193])//80)]      # facing (0 as it is, 1 north, 2 south, 3 west, 4 east), 30ths of a second, pixels east, up and south, 1: cries and shows what it feels
kinds = list(effects[194]); (OUT / 'game' / 'walk.json').write_text(json.dumps(dict(rules=effects[190].hex(), zones={z: places[int(z)*2:int(z)*2 + 2] for z in scenes}, answers=answers, moves=moves, kinds={i: kinds[form.get(i, (i, 0))[0]] if form.get(i, (i, 0))[0] < len(kinds) else 0 for i in sizes},
    said=said, natures=list(code(0x220F708, '<25B')), sizes=sizes), ensure_ascii=False), 'utf8')
print(len(sizes), 'walking Pokemon,', len(answers), 'answers,', len(moves), 'movements')
