"""The Town Map, and Black 2's words for the options and for nicknames, out of the ROM into extracted/ (never into git). Run after aspertia.py.

    python options.py ROM

ui/townmap.png: Unova with its roads; game/options.json: the places on it, which place each zone belongs to, and the words."""
import json, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from nds import Rom, lz, pages, text
from nitro import rgb
from PIL import Image

OUT = Path(__file__).parent.parent / 'extracted'
WIDE, HIGH = 256, 168           # Boundless put a second land to the right of Unova and left what is below empty
WHITE_FOREST = 424              # stands where Black City does; only one of them is in each version

def tiles(d):
    p = d.index(b'RAHC'); size, at = struct.unpack_from('<2I', d, p + 24); return d[p + 8 + at:p + 8 + at + size]
def colours(d):
    p = d.index(b'TTLP'); at, = struct.unpack_from('<I', d, p + 20); return [rgb(v) for v in struct.unpack_from('<256H', d, p + 8 + at)]

def picture(files):
    land = lz(files[23]); ink = [rgb(v) for v in struct.unpack_from('<256H', land)]; assert len(land) == 512 + 512*256
    im = Image.new('RGB', (512, 256)); im.putdata([ink[v] for v in land[512:]]); im = im.crop((0, 0, WIDE, HIGH)); px = im.load()
    cells = struct.unpack('<4096H', lz(files[24])); chars, ink = tiles(lz(files[22])), colours(lz(files[21])); roads = 0        # the roads: 64 x 64 tiles of 8 x 8
    for y in range(HIGH):
        for x in range(WIDE):
            v = cells[y//8*64 + x//8]; c = chars[(v & 1023)*64 + (7 - y % 8 if v & 2048 else y % 8)*8 + (7 - x % 8 if v & 1024 else x % 8)]
            if c: px[x, y] = ink[c]; roads += 1
    assert 2000 < roads < 12000, roads
    return im

def lands(rom, names, said):
    """-> [x, y, how near counts, from x, y, to x, y, the flag that shows it or 0, name, what is said of it, what is there], and zone -> place"""
    d = lz(rom.narc('a/0/8/5')[1]); zones = rom.narc('a/0/1/2')[0]; out = []; first = {}
    for at in range(0, len(d) - 53, 54):
        v = struct.unpack_from('<27h', d, at)
        if v[2] >= WIDE or v[0] == WHITE_FOREST: continue
        notes = [said[i] for i in v[17:24] if i >= 0]; first[v[0]] = len(out)
        out.append([v[2], v[3], v[10], *v[6:10], 0 if v[16] == -1 else v[16], names[zones[v[0]*48 + 26]], notes[0], notes[1:]])     # a flag below 0: the game's own code decides, so never here
    here = {z: first[p] for z in range(len(zones)//48) if (p := struct.unpack_from('<H', zones, z*48 + 24)[0]) in first}
    return out, here

if __name__ == '__main__':
    rom = Rom(sys.argv[1]); banks = rom.narc('a/0/0/2'); page = lambda bank, i: '\n'.join(pages(text(banks[bank])[i])); line = lambda m: ' '.join(' '.join(pages(m)).split())
    places, here = lands(rom, [line(m) for m in text(banks[109])], [line(m) for m in text(banks[377])])
    words = {k: page(32, i) for k, i in dict(title=0, speed=1, scene=2, style=3, sound=4, slow=10, mid=11, fast=12, on=13, off=14, shift=15, set=16, speed_said=25, scene_said=26, style_said=27).items()}
    words.update(map=page(365, 1), nickname=page(101, 1), caught=page(441, 175))
    assert words['speed'] == 'TEXT SPEED' and words['style_said'].startswith('You can choose to switch') and words['map'] == 'Town Map' and words['nickname'] == "{w0}'s nickname?" and words['caught'] == 'Give a nickname to the\ncaught {w0}?'
    spot = lambda z: places[here[z]]; assert spot(428)[8:11:2] == ['Aspertia City', ['Aspertia City Gym', "Trainers' School", 'Pok\u00e9mon Center']] and spot(438)[8] == 'Route 19' and spot(8 + 20)[:2] == [132, 130]
    im = picture(rom.narc('a/0/8/4')); im.save(OUT / 'ui' / 'townmap.png'); (OUT / 'game' / 'options.json').write_text(json.dumps(dict(words=words, places=places, here=here), ensure_ascii=False), 'utf8')
    print('Town Map', im.size, len(places), 'places,', len(here), 'zones;', len(words), 'words')
