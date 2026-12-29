"""Eggs out of the ROM: their pictures, their words, and what Boundless's breeding goes by (Breeding.cpp). Run after battle.py, then import.

    python eggs.py ROM

game/eggs.json: words; for every Pokemon by number: species, form, groups, cycles (of 257 steps); child: what comes out of a species' Egg; rows: the regional forms;
passed: forms that go from mother to child; incense, power: items; machines: the moves of TMs a child may learn from its father. ui/egg.png, ui/mini650.png
"""
import json, struct, sys
from pathlib import Path
from PIL import Image
from nds import Rom, blz, lz, overlays, pages, text
from animation import render

OUT = Path(__file__).parent.parent / 'extracted'; rom = Rom(sys.argv[1]); d = rom.d
pokemon = json.loads((OUT / 'data/pokemon.json').read_text('utf8')); kinds = json.loads((OUT / 'battle/battle.json').read_text('utf8'))['pokemon']
at, _, ram, size = struct.unpack_from('<4I', d, 0x20); arm9 = blz(d[at:at + size]); mark = arm9.find(bytes.fromhex('2106c0de')) - 28; first, last, q = (v - ram for v in struct.unpack_from('<3I', arm9, mark)); parts = [(ram, arm9[:q])]
for t in range(first, last, 16): to, n = struct.unpack_from('<2I', arm9, t); parts.append((to, arm9[q:q + n])); q += n
heads, _ = struct.unpack_from('<2I', d, 0x50); parts.append((struct.unpack_from('<I', d, heads + 36*32 + 4)[0], list(overlays(rom))[36]))
def code(a, form, n=1):
    """n rows out of the game's own code, by where it lies in memory."""
    size = struct.calcsize(form); part, b = next((p, b) for b, p in reversed(parts) if b <= a and a + size*n <= b + len(p)); return [struct.unpack_from(form, part, a - b + size*i) for i in range(n)]
index = lambda species, form: pokemon[species]['first_form'] + form - 1 if form else species

of = {i: (i, 0) for i, p in enumerate(kinds) if p and p['name']}
for s, p in enumerate(pokemon):
    if p and p['first_form'] and of.get(s) == (s, 0): of.update({index(s, f): (s, f) for f in range(1, p['form_count']) if index(s, f) < len(pokemon) and pokemon[index(s, f)]})
base = [struct.unpack_from('<H', f)[0] for f in rom.narc('a/0/2/0')]
child = {s: [base[s], 0] for s, f in of.values() if not f and s < min(649, len(base))}; child.update({m: [c, f if s == c else 0] for m, c, s, f in code(0x2206C5C, '<4H', 0xA4)})
rows = {index(s, f): [bs, bf, [m for m, in code(p, '<H', n)] if n else []] for s, f, bs, bf, p, n in code(0x220717C, '<4H2I', 50)}
passed = [list(r) for r in code(0x2206C14, '<4H', 9)]; incense = [list(r) for r in code(0x21D217C, '<3I', 12) if r[0]]; power = [v for v, in code(0x21D214C, '<I', 6)]

# which machine teaches what: by its number up to 100 a bit in the Pokemon's own data, above that in Boundless's table, which its breeding asks up to number 648 only
item = {i: (move, int(n)) for i, move, _, n, _ in code(0x221417A, '<3H2B', 99)}; words = {i: pokemon[i]['machine_words'] for i in of}
table = rom.narc('a/0/2/5')[0x697]; tag, _, wide = struct.unpack_from('<4s2H', table); assert tag == b'TML1'
tms = {int(k): v for k, v in json.loads((OUT / 'game/story.json').read_text('utf8'))['tms'].items() if int(k) < 1024}; bit = lambda i: i - 328 if i < 420 else i - 618 + 92 if i > 425 else i - 420 + 95
def taught(i): return [m for t, m in tms.items() if words[i][bit(t)//32] >> bit(t) % 32 & 1] + [m for m, n in item.values() if 100 < n < 255 and table[8 + (n - 101)*wide + i//8] >> i % 8 & 1]
children = {c for c, f in child.values()}; machines = {i: taught(i) for i, (s, f) in of.items() if s in children and s <= 648}

T = {b: [pages(m) for m in text(rom.narc('a/0/0/2')[b])] for b in (2, 14, 90, 111, 380)}; H = [pages(m) for m in text(rom.narc('a/0/0/3')[408])]
said = dict(oh=H[0], hatched=H[1], nickname=H[2], useless=T[2][91], hold=T[14][32], release=T[14][28], battle=T[2][89], soon=T[380][88], near=T[380][89], far=T[380][90], long=T[380][91], memo=[T[380][84][0].split('\n', 1)[1]], couple=T[111][1], hunter=T[111][2], name=T[90][650])
print({k: v for k, v in said.items() if k in ('name', 'couple')}, len(machines), 'children')

pictures = rom.narc('a/0/0/4'); frames, _ = render(pictures[683*20:684*20], 'front'); im = frames[0][0]; im.crop(im.getbbox()).save(OUT / 'ui/egg.png')      # 683, 684: the Egg and Manaphy's, after the 650 Pokemon and some odd ones
icons = rom.narc('a/0/0/7'); c = lz(icons[0]); at = c.find(b'TTLP') + 24; ink = [(0, 0, 0, 0)] + [tuple((v >> s & 31)*255//31 for s in (0, 5, 10)) + (255,) for v in struct.unpack_from('<15H', c, at + 34)]
g = lz(icons[1374]); p = g.find(b'RAHC') + 8; tiles = g[p + struct.unpack_from('<I', g, p + 20)[0]:]; mini = Image.new('RGBA', (32, 64))
for k in range(32*64): mini.putpixel((k//64 % 4*8 + k % 8, k//256*8 + k % 64//8), ink[tiles[k//2] >> 4*(k & 1) & 15])
mini.save(OUT / 'ui/mini650.png')

assert child[25] == [172, 0] and child[113] == [440, 0] and power == [294, 289, 290, 291, 292, 293] and incense[0] == [298, 254, 183] and rows[index(20, 1)][:2] == [19, 1] and 526 in machines[504]
(OUT / 'game/eggs.json').write_text(json.dumps(dict(words=said, kinds={i: [s, f, *pokemon[i]['egg_groups'], pokemon[i]['hatch']] for i, (s, f) in of.items()}, forms={s: p['first_form'] for s, p in enumerate(pokemon) if p and p['first_form']},
    child=child, rows=rows, passed=passed, incense=incense, power=power, machines=machines), ensure_ascii=False), 'utf8')
