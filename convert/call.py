"""Calls on the Xtransceiver out of the ROM: who speaks, their words, their faces and what is behind them. The game reads these files itself; nothing to import.

    python call.py ROM

game/calls.json: for each call, by the number the scripts give it, who is on the screen and every line [who, words]. calls/faces.png: five across, 320 by 192 each: the whole picture, then nine
squares of 64 of the face alone (from 32,66): eyes open to shut from the left, mouth shut to open from above. calls/rooms.png: 17 of 128 by 192: a room, a cave, then town, woods, hills, sea, desert by day, evening and night."""
import json, struct, sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent))
from nds import Rom, lz, pages, text

OUT = Path(__file__).parent.parent / 'extracted'; rom = Rom(sys.argv[1]); banks = rom.narc('a/0/0/2')
files = [lz(f) if f[:1] in (b'\x10', b'\x11') else f for f in rom.narc('a/1/3/2')]
JUNIPER, ROSA, NATE, HUGH, CHEREN, BIANCA, MOM, NOBODY = range(8)      # NOBODY: "audio only"
# picture, its colours, the eyes and mouth that go on it: colours, tiles, cells. Boundless's own five after N have none
FACES = [(14 + 2*i, i, (0, 8, 12, 16, 20, 24, 4, None, 32, 36, 40, 44, 48, 52)[i]) for i in range(14)] + [(164, 163, 122), (171, 170, None), (178, 177, None), (185, 184, None), (192, 191, None), (197, 196, None)]
# who speaks each message; the others on the screen are those who speak in the same call. 9 is N's, long after: left out with the rest of its story
CALLS = {1: [MOM], 2: [NOBODY]*2, 3: [NOBODY]*2, 4: [MOM], 5: [CHEREN, BIANCA, BIANCA, CHEREN, BIANCA], 6: [JUNIPER, BIANCA, JUNIPER, CHEREN, JUNIPER, BIANCA, JUNIPER], 7: [HUGH], 8: [HUGH]}
SIZES = [[(8, 8), (16, 16), (32, 32), (64, 64)], [(16, 8), (32, 8), (32, 16), (64, 32)], [(8, 16), (8, 32), (16, 32), (32, 64)]]

def colours(f): at = f.find(b'TTLP') + 24; v = np.frombuffer(f, '<u2', (len(f) - at)//2, at).astype(int); return np.stack([v & 31, v >> 5 & 31, v >> 10 & 31, 0*v + 31], 1)*255//31
def tiles(f): at = f.find(b'RAHC') + 8; size, off = struct.unpack_from('<II', f, at + 16); return f[at + off:at + off + size]

def picture(i, ink):
    t = np.frombuffer(tiles(files[i]), 'u1').reshape(24, 16, 8, 8).swapaxes(1, 2).reshape(192, 128); im = colours(files[ink])[t].astype('u1'); r, g, b = (im[..., k].astype(int) for k in range(3))
    im[t == 0] = 0; im[(g > 170) & (r < 60) & (b < 90)] = 0; return Image.fromarray(im)      # what is behind them was green

def cells(at):
    ink, t, f = colours(files[at]), tiles(files[at + 1]), files[at + 2]; head = f.find(b'KBEC') + 8; n, big, off = struct.unpack_from('<HHI', f, head); step = 16 if big & 1 else 8; out = []
    for i in range(n):
        k, _, first = struct.unpack_from('<HHI', f, head + off + i*step); im = np.zeros((192, 128, 4), 'u1')
        for j in reversed(range(k)):
            a, b, c = struct.unpack_from('<3H', f, head + off + n*step + first + 6*j); w, h = SIZES[a >> 14][b >> 14]; x, y = 64 + (b & 511) - (512 if b & 256 else 0), 104 + (a & 255) - (256 if a & 128 else 0); assert not b & 0x3000
            for q in range(w*h//64):
                for p in range(64):
                    if v := t[(c & 1023)*128 + q*32 + p//2] >> 4*(p & 1) & 15: im[y + q//(w//8)*8 + p//8, x + q % (w//8)*8 + p % 8] = ink[(c >> 12)*16 + v]
        out.append(Image.fromarray(im))
    return out

(OUT / 'calls').mkdir(exist_ok=True); sheet = Image.new('RGBA', (1600, 768))
for i, (pic, ink, moves) in enumerate(FACES):
    im = picture(pic, ink); x, y = i % 5*320, i//5*192; sheet.paste(im, (x, y)); parts = moves is not None and cells(44 + moves)
    if parts: assert len(parts) == 6 and all(32 <= b[0] and b[2] <= 96 and 66 <= b[1] and b[3] <= 130 for b in (p.getbbox() for p in parts)), i
    for eyes in range(3):
        for mouth in range(3):
            face = im.copy()
            if parts and eyes: face.alpha_composite(parts[eyes])
            if parts and mouth: face.alpha_composite(parts[3 + mouth])
            sheet.paste(face.crop((32, 66, 96, 130)), (x + 128 + eyes*64, y + mouth*64))
sheet.save(OUT / 'calls' / 'faces.png'); rooms = Image.new('RGB', (17*128, 192))
for i in range(17): rooms.paste(Image.fromarray(colours(files[129 + 2*i])[np.frombuffer(tiles(files[130 + 2*i]), 'u1').reshape(24, 16, 8, 8).swapaxes(1, 2).reshape(192, 128)][..., :3].astype('u1')), (i*128, 0))
rooms.save(OUT / 'calls' / 'rooms.png'); done = {}
for n, who in CALLS.items():
    said = [pages(t) for t in text(banks[384 + n])]; assert len(said) == len(who), n
    done[n] = dict(who=list(dict.fromkeys(who)), lines=[[w, p] for w, p in zip(who, said)])
assert 'Virbank' in ' '.join(done[1]['lines'][0][1]) and 'Bianca told me' in done[6]['lines'][0][1][1]
(OUT / 'game' / 'calls.json').write_text(json.dumps(done, ensure_ascii=False), 'utf8'); print(len(FACES), 'faces,', len(done), 'calls')
