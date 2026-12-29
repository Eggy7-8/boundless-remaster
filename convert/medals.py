"""Black 2's Medals out of the ROM: a/2/3/5 what each asks for, its name and words, the pictures. Run after battle.py, then import.

    python medals.py ROM

game/medals.json: medals [name, words, what is counted, how many, picture, special, hint, its rank], ranks, words, catch: by Medal, the Pokemon of its type. ui/medals.png: 28 pictures side by side, the last one a Hint Medal's."""
import json, struct, sys
from pathlib import Path
from PIL import Image
from nds import Rom, lz, pages, text

OUT = Path(__file__).parent.parent / 'extracted'; rom = Rom(sys.argv[1]); banks = rom.narc('a/0/0/2'); T = {k: [pages(m) for m in text(banks[k])] for k in (78, 80, 83, 84)}
data = b''.join(rom.narc('a/2/3/5')); assert len(data) == 255*12
medals = []
for i in range(255):
    goal, what, special, sort, hint, rank = struct.unpack_from('<2I4B', data, i*12); medals.append([T[83][i][0], ' '.join(' '.join(T[80][i]).split()), what, goal, sort, special, hint, rank])
types = json.loads((OUT / 'battle/battle.json').read_text('utf8'))['types']; dex = [struct.unpack_from('<H3B', f) for f in ([d[k:k + 8] for d in rom.narc('a/2/3/9') for k in range(0, len(d), 8)])]
catch = {i: [s for s, a, b, needed in dex if needed and types.index(m[0].split('-')[0]) in (a, b)] for i, m in enumerate(medals) if m[0].endswith('-type Catcher')}
words = dict(goal=T[78][0], collected=T[78][1], hints=T[78][2], date=T[78][18], hint=T[83][255]); words = {k: v[0] for k, v in words.items()}

f = [lz(q) if q[:1] in (b'\x10', b'\x11') else q for q in rom.narc('a/2/3/8')]; at = f[0].find(b'TTLP') + 24; ink = [tuple((v >> k & 31)*255//31 for k in (0, 5, 10)) + (255,) for v in struct.unpack_from('<96H', f[0], at)]
at = f[1].find(b'RAHC') + 8; tiles = f[1][at + struct.unpack_from('<I', f[1], at + 20)[0]:]; sheet = Image.new('RGBA', (28*32, 32)); px = sheet.load()
for k in range(28):
    for y in range(32):
        for x in range(32):
            t = (k*16 + y//8*4 + x//8)*64 + y % 8*8 + x % 8; v = tiles[t//2] >> 4*(t & 1) & 15
            if v: px[k*32 + x, y] = ink[min(k, 25)//5*16 + v] if k < 27 else ink[80 + v]

assert medals[7][:4] == ['Light Walker', 'A Medal to praise light walkers who took 5,000 steps on the land of Unova.', 0, 5000] and medals[0][6] >= 0 and [T[84][k][0] for k in range(5)] == ['Trainee', 'Rookie', 'Elite', 'Master', 'Legend'] and words['date'] == 'Date Obtained'
assert len(catch) == 17 and all(catch.values()) and all(0 <= m[4] < 27 for m in medals)
(OUT / 'game' / 'medals.json').write_text(json.dumps(dict(medals=medals, ranks=[T[84][k][0] for k in range(5)], words=words, catch=catch), ensure_ascii=False), 'utf8'); sheet.save(OUT / 'ui' / 'medals.png')
print(len(medals), 'medals;', ', '.join('%s %d' % (medals[i][0], len(v)) for i, v in list(catch.items())[:3]))
