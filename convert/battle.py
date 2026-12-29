"""Reads what the first wild battle needs out of the Boundless ROM into extracted/ (never into git). Run data.py first.

    python battle.py ROM

battle/battle.json: Pokemon, moves, the grass of Route 19, types, experience, and the game's own battle messages.
mons/*.png: front and back of the Pokemon that can be met there and of the three starters; the ball."""
import json, math, random, shutil, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from nds import Rom, lz, pages, text
from animation import render
from nitro import Textures, U16
from PIL import Image

OUT = Path(__file__).parent.parent / 'extracted'
GRASS = 437                     # Route 19, next to Aspertia, which has no tall grass of its own
STARTERS = [495, 498, 501]
BALL = 110                      # a ball lying on the ground, among the people's pictures
rom = Rom(sys.argv[1]); banks = rom.narc('a/0/0/2'); pictures = rom.narc('a/0/0/4')
load = lambda name: json.loads((OUT / 'data' / (name + '.json')).read_text('utf8'))
pokemon, moves, encounters, names = load('pokemon'), load('moves'), load('encounters'), load('names')

def index(species, form): return pokemon[species]['first_form'] + form - 1 if form else species
def files(i):
    """Where a Pokemon's 20 picture files begin. Boundless's own come after some odd files, and its other forms after those."""
    if i < 650: return i*20
    if 710 <= i < 1222: return (i + 43)*20 + 5
    if i >= 1222: return (i - 93)*20 + 5
    raise ValueError('no pictures of %d' % i)

PARTS = [(0, 0, 8, 8), (8, 0, 4, 8), (0, 8, 8, 4), (8, 8, 4, 4)]     # a still picture is kept as four pieces: tiles across, down, wide, high
def inks(p):
    at = p.find(b'TTLP') + 24; ink = [tuple(v*255//31 for v in (c & 31, c >> 5 & 31, c >> 10 & 31)) + (255,) for c in struct.unpack_from('<16H', p, at)]; ink[0] = (0, 0, 0, 0); return ink

def still(i, back):
    first = files(i); d = lz(pictures[first + 9*back]); ink = inks(pictures[first + 18])
    c = d.find(b'RAHC') + 8; assert struct.unpack_from('<HHI', d, c) == (12, 12, 3), i
    tiles = d[c + struct.unpack_from('<I', d, c + 20)[0]:]; im = Image.new('RGBA', (96, 96)); t = 0
    for x, y, w, h in PARTS:
        for n in range(w*h):
            for k in range(64): im.putpixel(((x + n % w)*8 + k % 8, (y + n//w)*8 + k//8), ink[tiles[t*32 + k//2] >> 4*(k & 1) & 15])
            t += 1
    return im

def moving(i, back):
    """[(picture, 60ths of a second)]: the game's own movement. Boundless's added Pokemon keep theirs in a block of its own, B2ST."""
    first = files(i); own = pictures[first + 9*back + 8]; at = own.find(b'B2ST')
    if at < 0:
        out = []; left = 0
        for im, t in render(pictures[first:first + 20], 'back' if back else 'front')[0]:        # a new picture at most every 4 ticks
            if out and left > 0: out[-1][1] += t; left -= t
            else: out.append([im, t]); left = 4 - t
        return out
    b = own[at:]; kind, count, size = struct.unpack_from('<HHI', b, 4); w, h = struct.unpack_from('<HH', own, 4); assert kind == 5 and size == w*h//2, (i, kind, size, w, h)
    steps, table = struct.unpack_from('<I', b, 24)[0], struct.unpack_from('<I', b, 32)[0]; offs = struct.unpack_from('<%dI' % (count + 1), b, 36); ink = inks(pictures[first + 18]); ims = []
    for a, z in zip(offs, offs[1:]):
        d = lz(b[a:z]); assert len(d) == size, i
        im = Image.new('RGBA', (w, h)); im.putdata([ink[v] for c in d for v in (c & 15, c >> 4)]); ims.append(im)
    return [(ims[k], t) for k, t in struct.iter_unpack('<HH', b[table:table + steps*4])]

def patch():
    """The bare earth a Pokemon stands on, drawn here: earth, a dark rim, tufts of grass."""
    luck = random.Random(5); n = 96; im = Image.new('RGBA', (n, n)); lumps = [(luck.uniform(3, 17)//1, luck.uniform(0, 6.3), luck.uniform(.004, .02)) for _ in range(9)]
    for y in range(n):
        for x in range(n):
            u, v = (x + .5)/n*2 - 1, (y + .5)/n*2 - 1; a = math.atan2(v, u); r = math.hypot(u, v) + sum(h*math.sin(k*a + s) for k, s, h in lumps); tuft = .93 + .06*math.sin(a*41)*math.sin(a*17 + 1)
            if r < .55: c = (214, 180, 120)
            elif r < .78: c = (198, 160, 100)
            elif r < .85: c = (158, 118, 70)
            elif r < tuft: c = (74, 128, 50) if r < .9 else (98, 160, 62)
            else: continue
            if luck.random() < .07: c = tuple(k - 16 for k in c)
            im.putpixel((x, y), (*c, 255))
    return im

def sky():
    """The battle's sky, drawn here: blue bands, and clouds piled up from discs, lit from the upper left."""
    luck = random.Random(11); w, h = 1024, 128; im = Image.new('RGBA', (w, h)); px = im.load(); top, low = (38, 142, 222), (176, 226, 246)
    for y in range(h):
        for x in range(w):
            k = min(1, (int((y + (x % 2)*(y % 2)*3)/8)*8/(h - 28))**1.3); px[x, y] = (*[int(a + (b - a)*k) for a, b in zip(top, low)], 255)
    for far, many, big in ((1, 26, 7), (0, 15, 14)):       # small ones far away first
        for n in range(many):
            cx = (n + luck.uniform(.1, .9))*w/many; base = luck.uniform(88, 104) if far else luck.uniform(62, 98); wide = big*luck.uniform(1.8, 3.6); discs = []
            for _ in range(int(wide*1.1)): u = luck.gauss(0, .42); r = big*luck.uniform(.35, 1)*max(.3, 1 - abs(u)*.8); discs.append((cx + u*wide, base - r*luck.uniform(.2, 1.5)*max(.2, 1 - abs(u)), r))
            for y in range(max(0, int(base - big*4)), min(h, int(base) + 2)):
                for x in range(int(cx - wide*2.2), int(cx + wide*2.2)):
                    hit = [(a, b, r) for a, b, r in discs if (x - a)**2 + (y - b)**2 <= r*r]
                    if not hit: continue
                    lit = max(((a - x)*.5 + (b - y))/r for a, b, r in hit) + (x + y) % 2*.12; deep = (base - y)/(big*2.2)
                    px[x % w, y] = ((255, 255, 255) if lit > .1 and deep > .12 else (226, 241, 251) if lit > -.45 and deep > .05 else (190, 218, 241)) + (255,)
    return im

T = {b: [pages(v) for v in text(banks[b])] for b in (16, 18, 19)}
said = {k: T[19][i] for k, i in dict(appeared=1, go=11, back=26, hits=32, lost=57, grew=60, shake0=61, shake1=62, shake2=63, shake3=64, caught=65, dex=66,
    what=69, failed=71, away=72, stuck=73, exp=42, strong=78, weak=79, critical=81, empty=82).items()}
both = {k: [T[18][i], T[18][i + 1]] for k, i in dict(fainted=0, unaffected=210, avoided=213, poisoned=234, burned=255, burn=261, paralyzed=273, numb=276, frozen=288, ice=291, thawed=294,
    asleep=306, sleeping=309, woke=312, flinched=363, recoil=378, learned=688, drained=899, berry=908, restored=387, kept2=204, kept6=207).items()}     # the player's, the wild one's
both['hurt'] = next([T[18][i], T[18][i + 1]] for i, m in enumerate(T[18]) if m and 'hurt' in m[0] and 'poison' in m[0])
stats = {k: [[T[18][i + s*3], T[18][i + s*3 + 1]] for s in range(7)] for k, i in dict(up1=27, up2=48, up3=69, down1=90, down2=111, down3=132, top=153, bottom=174).items()}
used = [[T[16][m*3], T[16][m*3 + 1]] for m in range(len(moves))]

number = struct.unpack_from('<H', rom.narc('a/0/1/2')[0], GRASS*48 + 20)[0] & 0x1FFF
grass = [[index(s['species'], s['form']), s['min_level'], s['max_level']] for s in next(iter(encounters[number].values()))['groups']['grass']['slots']]
KEEP = ('name', 'type', 'quality', 'category', 'power', 'accuracy', 'pp', 'priority', 'condition', 'chance', 'min_turns', 'max_turns', 'crit_stage', 'flinch', 'drain', 'heal', 'target', 'min_hits', 'max_hits', 'flags')
ORDER = ('hp', 'attack', 'defense', 'special_attack', 'special_defense', 'speed')     # as the moves' stat numbers go
name = {i: p['name'] for i, p in enumerate(pokemon) if p}
for i, p in enumerate(pokemon):
    if p and p['name'] and p['first_form']: name.update({p['first_form'] + k: p['name'] for k in range(p['form_count'] - 1) if not name.get(p['first_form'] + k)})
data = dict(pokemon=[p and dict(name=name[i], stats=[p['stats'][k] for k in ORDER], evs=[p['ev_yields'][k] for k in ORDER], types=p['types'], catch=p['catch_rate'], exp=p['base_exp'], growth=p['growth'],
                        gender=p['gender_ratio'], abilities=p['abilities'], held=p['held_items'], learns=[[l['move'], l['level']] for l in p['learns']]) for i, p in enumerate(pokemon)],
            moves=[dict({k: m[k] for k in KEEP}, stats=[[s['stat'], s['stages'], s['chance']] for s in m['stat_changes'] if s['stat']]) for m in moves],
            growth=[list(struct.unpack('<101I', f)) for f in rom.narc('a/0/1/7')], chart=names['chart'], types=names['types'], abilities=names['abilities'], items=names['items'],
            grass=grass, starters=STARTERS, said=said, both=both, stats=stats, used=used)

# what is well known must come out right
assert said['appeared'] == ['A wild {w0} appeared!'] and used[33] == [['{w0} used\nTackle!'], ['The wild {w0} used\nTackle!']] and stats['down1'][1][1] == ["The wild {w0}'s Defense\nfell!"]
assert 'Exp. Points' in said['exp'][0]
assert 'severely' in stats['down3'][0][0][0] and "won't" in stats['top'][6][0][0] and len(grass) == 12 and all(name[g[0]] and 0 < g[1] <= g[2] < 10 for g in grass)
assert len({g[100] for g in data['growth']}) >= 6 and data['growth'][0][100] == 1000000 and sum(p is not None for p in data['pokemon']) == 1546

shutil.rmtree(OUT / 'mons', ignore_errors=True); (OUT / 'mons').mkdir(); (OUT / 'battle').mkdir(exist_ok=True); data['pictures'] = {}
for i in sorted({g[0] for g in grass} | set(STARTERS)):
    sides = []
    for back in (0, 1):
        shown = moving(i, back); strip = []; steps = []
        for im, t in shown:
            if im not in strip: strip.append(im)
            steps += [strip.index(im), t]
        w, h = strip[0].size; assert w*len(strip) <= 16384 and all(im.size == (w, h) for im in strip), i
        sheet = Image.new('RGBA', (w*len(strip), h))
        for k, im in enumerate(strip): sheet.paste(im, (k*w, 0))
        sheet.save(OUT / 'mons' / ('%d%s.png' % (i, 'fb'[back]))); box = strip[0].getbbox(); kept = still(i, back).getbbox()
        low = max(im.getbbox()[3] for im in strip if im.getbbox())
        assert abs((box[2] - box[0]) - (kept[2] - kept[0])) < 14 and abs((box[3] - box[1]) - (kept[3] - kept[1])) < 14, (i, box, kept)      # as big as its still picture
        sides.append(dict(size=[w, h], box=[*box[:3], low], frames=len(strip), steps=steps))
    data['pictures'][i] = sides      # box: left, top, right, bottom of what is drawn at first: its feet stand on the ground
actors = rom.narc('a/0/4/7')[0]; at = next(p for p in range(4, len(actors), 28) if U16(actors, p) == BALL); t = Textures(rom.narc('a/0/4/8')[U16(actors, at + 16)])
im = t.image(next(iter(t.tex)), next(iter(t.pal))); im = im.crop(im.getbbox()); im.save(OUT / 'mons' / 'ball.png'); im.save(OUT / 'ui' / 'ball.png'); shutil.copy(OUT.parent / 'notes' / 'chatgpt' / 'icons.png', OUT / 'ui' / 'icons.png'); patch().save(OUT / 'mons' / 'stand.png'); sky().save(OUT / 'mons' / 'sky.png')
(OUT / 'battle' / 'battle.json').write_text(json.dumps(data, ensure_ascii=False), 'utf8')
print(len(data['pictures']), 'Pokemon with pictures;', ', '.join('%s %d-%d' % (name[a], b, c) for a, b, c in grass), '; ball', im.size)
