"""The title screen's art, into extracted/ (never into git). Run after battle.py, which empties mons/.

    python title.py ROM

From the ROM: the player (from behind: throwers.py), and Black Kyurem as a dark shape with its ice and eyes apart. Drawn here: floor, ruins, ice, logo. Sky, puddles and light: title_import.py."""
import json, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from animation import render
from nds import Rom
from throwers import LIKE, THROWS, dress
from trainers import FRONTS as FACES, LUCAS, breathing, redrawn, styled, twice
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).parent.parent / 'extracted'; rom = Rom(sys.argv[1])
FRONTS = rom.narc('a/0/7/1'); KYUREM = 744      # its place among the pictures, twenty files each

THROWING = rom.narc('a/0/7/2'); known = lambda name: name in LIKE or name in THROWS; thrower = lambda name: LIKE[name][0] if name in LIKE else THROWS[name]

def moving(files, n, act=0): f = files[n*8:n*8 + 8]; return render([b'', b'', f[1], b'', *f[2:6], f[6], *[b'']*9, f[7], b''], 'front', act=act)[0]
def front(n):
    im = moving(FRONTS, n)[0][0]; return im.crop(im.getbbox())

def heroes():      # by the avatars' names; who has no picture in the ROM is drawn as in the field, only finer
    out = {}
    for path in sorted((OUT / 'avatars').glob('*.png')):
        name = path.stem
        if '.' in name: continue
        if known(name): im = dress(moving(THROWING, thrower(name), act=name not in ('Nate', 'Rosa'))[0][0], name); im = im.crop(im.getbbox())      # the act 1 of these two begins with the arm up
        else: im = Image.open(path).convert('RGBA').crop((0, 0, 32, 32)); im = twice(twice(im.crop(im.getbbox())))
        out[name] = breathing(im, im.height*(37 if known(name) else 38)//50)
    return out

def kyurem():      # all of its movement: a dark shape, and its ice and eyes alone
    shown = render(rom.narc('a/0/0/4')[KYUREM*20:KYUREM*20 + 20], 'front')[0]; strip = []; steps = []
    for im, t in shown:
        if im not in strip: strip.append(im)
        steps += [strip.index(im), t]
    boxes = [im.getbbox() for im in strip]; box = min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes); w, h = box[2] - box[0], box[3] - box[1]; im = Image.new('RGBA', (w*len(strip), h))
    for k, x in enumerate(strip): im.paste(x.crop(box), (k*w, 0))
    (OUT / 'game' / 'title.json').write_text(json.dumps(dict(frames=len(strip), steps=steps, idle=sum(steps[1:2*steps[::2].index(1, 2) + 2:2]), roar=sum(steps[1:2*steps[::2].index(15):2])))); a = np.array(im).astype(int); r, g, b, on = (a[..., k] for k in range(4)); v = (r*3 + g*6 + b)/10; dark, lit = np.zeros_like(a), np.zeros_like(a)
    dark[...] = np.stack([10 + v*.10, 14 + v*.13, 26 + v*.18, on], -1); dark[on == 0] = 0
    ice = (on > 0) & (v > 178) & (g > r); eyes = (on > 0) & (r > 190) & (g > 170) & (b < 110); lit[ice] = 70, 205, 255, 255; lit[ice & (v > 215)] = 190, 245, 255, 255; lit[eyes] = 255, 196, 60, 255
    return [Image.fromarray(x.astype('u1')) for x in (dark, lit)]

def ice(seed, w, h, shards):
    """A bundle of ice needles: each with a lit side, a dark side and a bright ridge, in few colours."""
    luck = random.Random(seed); im = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(im); ink = [(10, 20, 44), (24, 58, 100), (44, 104, 156), (96, 176, 214), (206, 242, 252)]
    each = sorted(((abs(k - (shards - 1)/2), k) for k in range(shards)), reverse=True)
    for off, k in each:
        side = k - (shards - 1)/2; foot = w/2 + side*w*.15; tall = h*(1 - off*.22)*luck.uniform(.82, .99); tip = foot + side*w*.16 + luck.uniform(-3, 3); half = w*luck.uniform(.085, .125); neck = h - tall*luck.uniform(.70, .82); mid = lambda y: foot + (tip - foot)*(h - y)/tall
        l, r, c = mid(neck) - half, mid(neck) + half, mid(neck) - half*.25; top = h - tall
        d.polygon([(foot - half*.8, h), (l, neck), (tip, top), (r, neck), (foot + half*.8, h)], fill=ink[0])
        d.polygon([(foot - half*.8 + 1, h), (l + 1, neck), (tip, top + 2), (c, neck + 3), (foot - half*.2, h)], fill=ink[2]); d.polygon([(foot - half*.2, h), (c, neck + 3), (tip, top + 2), (r - 1, neck), (foot + half*.8 - 1, h)], fill=ink[1])
        d.line([(l + 1, neck), (tip, top + 1)], fill=ink[3]); d.line([(c, neck + 3), (tip, top + 2)], fill=ink[4]); d.line([(c, neck + 3), (foot - half*.2, h)], fill=ink[3])
        for _ in range(3): y = luck.uniform(neck + 8, h - 6); x = mid(y) - half*.5; d.line([(x, y), (x + half*.5, y - luck.uniform(4, 10))], fill=ink[3])
    return im

def floor(n=1024, t=64):
    luck = random.Random(3); im = Image.new('RGBA', (n, n)); px = im.load(); tone = [[luck.randint(-7, 7) for _ in range(n//t + 1)] for _ in range(n//t + 1)]
    for y in range(n):
        for x in range(n):
            u, v = x % t, y % t; c = 98 + tone[y//t][x//t] + (luck.random() < .1)*-7 + (u == 2 or v == 2)*12 - (u > t - 3 or v > t - 3)*10
            if u < 2 or v < 2: c = 40
            px[x, y] = (c + 14, c + 2, c - 10, 255)
    for _ in range(150):                                   # cracks
        x, y = luck.randrange(n), luck.randrange(n); dx, dy = luck.choice((-1, 1)), luck.choice((-1, 1))
        for _ in range(luck.randint(6, 26)):
            px[x % n, y % n] = (44, 38, 38, 255); x, y = x + dx*(luck.random() < .8), y + dy*(luck.random() < .6)
    return im

STONE = [(9, 12, 24), (17, 22, 40), (25, 32, 54), (35, 44, 70), (48, 60, 90), (70, 86, 118)]; FROST = [(84, 130, 170), (150, 200, 226), (222, 244, 252)]
SIGNS = ['#####.#', '#...#.#', '#.#.#.#', '#.###.#', '#.....#', '#######', '.......', '#.#.#.#', '#.###.#', '#...#.#', '###.#.#', '..#.#..', '#.#.#.#', '#.#...#', '#.#####', '.......', '..###..', '.#...#.', '#..#..#', '.#...#.', '..###..', '.......']

def pillar(seed, w, h, slope):
    """A broken pillar of the old castle: courses of big stones, a carved band down its middle, frost on every ledge, the light of the beast on its right edge. And the carving alone, which glows."""
    luck = random.Random(seed); im = Image.new('RGBA', (w, h)); lit = Image.new('RGBA', (w, h)); p, q = im.load(), lit.load(); tops = []; top = 0; courses = []; y = 0
    for x in range(w):
        if x % luck.choice((4, 6, 9)) == 0: top = luck.randint(0, 10)
        tops.append(int(14 + (slope*(x - w/2) + abs(slope)*w/2) + top))
    while y < h: t = luck.choice((20, 24, 30)); courses.append((y, t, luck.randint(0, 40), luck.randint(0, 4), luck.randint(0, 4))); y += t
    tone = {}
    for c, (y0, t, shift, left, right) in enumerate(courses):
        for y in range(y0, min(h, y0 + t)):
            for x in range(left, w - right):
                if y < tops[x]: continue
                block = (x + shift)//46; u = (x + shift) % 46; v = y - y0; k = 2 + tone.setdefault((c, block), luck.choice((-1, 0, 0, 0, 1))) - (y > h*.72) - (x < w*.22)
                if u == 0 or v == 0: k = 0
                elif v == 1 or u == 1: k += 1
                elif v >= t - 2: k -= 1
                k += (luck.random() < .05) - (luck.random() < .05); edge = w - right - x
                ink = STONE[max(0, min(5, k + (edge < 5) + (edge < 3)))]
                p[x, y] = (*((int(ink[0]*.8), int(ink[1]*1.25 + 8), int(ink[2]*1.2 + 14)) if edge < 4 else ink), 255)
    mid = w//2 - 14      # the carving, two pixels to a dot
    for y in range(max(tops[mid:mid + 28]) + 14, h - 10):
        row = SIGNS[(y//2) % len(SIGNS)]
        for x in range(mid - 5, mid + 33):
            if p[x, y][3] and (x in (mid - 5, mid + 32)): p[x, y] = (*STONE[0], 255)
        for x in range(28):
            if row[x//4] == '#' and p[mid + x, y][3] and luck.random() > .02: p[mid + x, y] = (*STONE[0], 255); q[mid + x, y] = (60, 190, 235, 255)
    for _ in range(4):      # cracks
        x, y = luck.randrange(w), luck.randrange(h//5, h)
        for _ in range(luck.randint(20, 60)):
            if 0 <= x < w and 0 <= y < h and p[x, y][3]: p[x, y] = (*STONE[0], 255); q[x, y] = (0, 0, 0, 0)
            x += luck.choice((-1, 0, 0, 1)); y += 1
    for x in range(w):      # frost on top, hanging down here and there
        first = next((y for y in range(h) if p[x, y][3]), None)
        if first is None or first > h*.6: continue
        long = 4 + int(3*abs(((x*7 + seed) % 23)/11 - 1)) + (luck.random() < .12)*luck.randint(5, 14)
        for k in range(long):
            if first + k < h and p[x, first + k][3]: p[x, first + k] = (*FROST[2 if k < 2 else 1 if k < long*.6 else 0], 255); q[x, first + k] = (0, 0, 0, 0)
    return im, lit

def ledge(w=230, h=46, seed=4):
    """What the beast stands on: a broken platform under ice."""
    luck = random.Random(seed); im = Image.new('RGBA', (w, h)); p = im.load(); side = lambda y: int(8 + (h - y)*.55 + 5*((y//11) % 2))
    for y in range(h):
        for x in range(side(y), w - side(y)):
            bump = int(3 + 2.5*abs(((x*5) % 37)/18 - 1) + 2*abs(((x*3) % 53)/26 - 1))
            if y < bump: continue
            k = 2 - (y > h*.6) - (y % 11 == 0 or (x + y//11*17) % 38 == 0)*2 + (y % 11 == 1); ink = STONE[max(0, k)]
            long = bump + 5 + ((x*13) % 7 == 0)*6 + ((x*11) % 17 == 0)*10
            p[x, y] = (*(FROST[2] if y < bump + 2 else FROST[1] if y < bump + 4 else FROST[0] if y < long else ink), 255)
    return im

LETTERS = dict(B='######. ##...## ##...## ######. ##...## ##...## ##...## ######.', O='.#####. ##...## ##...## ##...## ##...## ##...## ##...## .#####.', U='##...## ##...## ##...## ##...## ##...## ##...## ##...## .#####.',
    N='##...## ###..## ####.## ##.#### ##..### ##...## ##...## ##...##', D='#####.. ##..##. ##...## ##...## ##...## ##...## ##..##. #####..', L='##..... ##..... ##..... ##..... ##..... ##..... ##..... #######',
    E='####### ##..... ##..... #####.. ##..... ##..... ##..... #######', S='.###### ##..... ##..... .#####. .....## .....## .....## ######.')
def bigger(g):
    """Scale2x: doubles pixels and keeps slanted edges smooth."""
    h, w = len(g), len(g[0]); at = lambda y, x: g[y][x] if 0 <= y < h and 0 <= x < w else 0; out = [[0]*w*2 for _ in range(h*2)]
    for y in range(h):
        for x in range(w):
            e, b, d, f, k = g[y][x], at(y - 1, x), at(y, x - 1), at(y, x + 1), at(y + 1, x); same = b == k or d == f
            out[2*y][2*x], out[2*y][2*x + 1], out[2*y + 1][2*x], out[2*y + 1][2*x + 1] = (e, e, e, e) if same else (d if d == b else e, f if b == f else e, d if d == k else e, f if k == f else e)
    return out

def logo(word='BOUNDLESS', step=30, edge=4):
    mask = Image.new('L', (len(word)*step + 2*edge, 32 + 2*edge))
    for i, c in enumerate(word):
        for y, row in enumerate(bigger(bigger([[p == '#' for p in r] for r in LETTERS[c].split()]))):
            for x, on in enumerate(row):
                if on: mask.putpixel((edge + i*step + x, edge + y), 255)
    im = Image.new('RGBA', mask.size)
    for size, ink in ((7, (120, 210, 255, 255)), (5, (8, 14, 34, 255))): im.paste(ink, (0, 0), mask.filter(ImageFilter.MaxFilter(size)))
    bands = [(255, 255, 255), (226, 246, 255), (178, 228, 255), (120, 200, 250), (30, 84, 170), (44, 112, 206), (70, 150, 236), (110, 190, 255)]
    for y in range(32):
        for x in range(mask.width):
            if mask.getpixel((x, y + edge)): im.putpixel((x, y + edge), (*bands[min(7, (y + (x + y) % 2)//4)], 255))
    return im

art = dict(floor=floor())      # imported; the rest is read by the game itself (Title.cpp)
for k, im in art.items(): im.save(OUT / 'mons' / (k + '.png'))
own = heroes() | dict(zip(('kyurem', 'kyuremlit'), kyurem())) | {f'ice{i}': ice(*a) for i, a in enumerate(((3, 90, 120, 5), (8, 70, 150, 3), (5, 120, 90, 7)))} | dict(ledge=ledge()); stones = [pillar(*a) for a in ((1, 96, 240, .35), (2, 78, 160, -.5), (6, 126, 270, .22))]; own |= {f'ruin{i}': a for i, (a, _) in enumerate(stones)} | {f'glyph{i}': b for i, (_, b) in enumerate(stones)}; (OUT / 'title').mkdir(exist_ok=True)
assert all(85 < im.height < 130 for k, im in own.items() if known(k)) and np.array(own['kyuremlit'])[..., 3].any((0, 1)), 'not the pictures expected'
for k, im in own.items(): im.save(OUT / 'title' / (k + '.png'))
logo().save(OUT / 'ui' / 'logo.png')
def throws():      # how the avatars throw the first Ball; one without a picture in the ROM leans back and then forward, row by row
    out = {}; (OUT / 'backs').mkdir(exist_ok=True)
    for name, im in sorted(heroes().items()):
        if name in ('Nate', 'Rosa', 'Lyra'): continue      # battle.py has theirs
        if known(name): shown = moving(THROWING, thrower(name), act=1); strip = [dress(s, name) for s, _ in shown]; steps = [x for k, (_, t) in enumerate(shown) for x in (k, t)]
        else:
            w, h = im.width//2, im.height*3//4; body = im.crop((0, 0, w, h)); strip = []; steps = [0, 6, 1, 3, 2, 3, 3, 16, 2, 2, 0, 2, 4, 2, 5, 4, 6, 6, 5, 3, 4, 60]
            for lean in (0, -4, -8, -12, 6, 14, 18):
                f = Image.new('RGBA', (w + 44, h + 6))
                for y in range(0, h, 2): f.paste(body.crop((0, y, w, y + 2)), (18 + round(lean*(1 - y/h)/2)*2, y + 6 + abs(lean)//6))
                strip.append(f)
        w, h = strip[0].size; sheet = Image.new('RGBA', (w*len(strip), h)); key = 3000 + len(out)
        for k, f in enumerate(strip): sheet.paste(f, (k*w, 0))
        sheet.save(OUT / 'backs' / f't{key}.png'); out[name] = dict(key=key, size=[w, h], box=strip[0].getbbox(), frames=len(strip), steps=steps)
    (OUT / 'game' / 'backs.json').write_text(json.dumps(out))
def faces():      # the avatars from the front, for the professor's opening
    for path in sorted((OUT / 'avatars').glob('*.png')):
        name = path.stem; own = FACES.get(name) or FACES.get(name.split()[0])
        if '.' in name: continue
        if own: im = front(own); im = twice(redrawn(im, **LUCAS) if name.startswith('Lucas') else styled(im, name))
        else: im = Image.open(path).convert('RGBA').crop((96, 0, 128, 32)); im = twice(twice(im.crop(im.getbbox())))
        im.save(OUT / 'title' / f'front {name}.png')
throws(); faces(); print({k: im.size for k, im in (art | own).items()}, 'logo', logo().size)
