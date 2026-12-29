"""The title screen's art, into extracted/ (never into git). Run after battle.py, which empties mons/.

    python title.py ROM

From the ROM: the player from behind, and Black Kyurem as a dark shape with only its ice and eyes alight. Drawn here: floor, ruins, sky, logo."""
import random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from animation import render
from nds import Rom
from PIL import Image, ImageFilter

OUT = Path(__file__).parent.parent / 'extracted'; rom = Rom(sys.argv[1])
NATE, KYUREM = 0, 744          # among the trainers seen from behind, eight files each; among the Pokemon, twenty each

def nate():
    f = rom.narc('a/0/7/2')[NATE*8:NATE*8 + 8]
    im = render([b'', b'', f[1], b'', *f[2:6], f[6], *[b'']*9, f[7], b''], 'front')[0][0][0]; return im.crop(im.getbbox())

def kyurem():
    im = render(rom.narc('a/0/0/4')[KYUREM*20:KYUREM*20 + 20], 'front')[0][0][0]; im = im.crop(im.getbbox()); dark, lit = Image.new('RGBA', im.size), Image.new('RGBA', im.size)
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = im.getpixel((x, y))
            if not a: continue
            v = (r*3 + g*6 + b)/10; dark.putpixel((x, y), (int(14 + v*.10), int(18 + v*.12), int(32 + v*.16), 255))
            if r > 190 and g > 170 and b < 110: lit.putpixel((x, y), (255, 196, 60, 255))                  # eyes and horns
            elif v > 178 and g > r: lit.putpixel((x, y), (70, 205, 255, 255))                              # the brightest of the ice
    return dark, lit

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

def ruin(seed, w, h):
    """A broken pillar: blocks of dark stone, bitten edges, a slanting torn top, lighter on its left edge."""
    luck = random.Random(seed); im = Image.new('RGBA', (w, h)); px = im.load(); slope = luck.uniform(-.5, .5); left = right = top = 0; tops = []
    for x in range(w):
        if x % luck.choice((3, 5, 7)) == 0: top = luck.randint(0, 9)
        tops.append(12 + abs(slope)*w*.5 + slope*(x - w/2) + top)
    for y in range(h):
        if y % 9 == 0: left, right = (luck.randint(0, 5) for _ in 'ab')
        for x in range(left, w - right):
            if y < tops[x]: continue
            row = y//22; seam = y % 22 == 0 or (x + row % 2*17) % 34 == 0; v = 62 - seam*12 + (x - left < 2)*16 + (y - tops[x] < 2)*18 + (luck.random() < .08)*-7
            px[x, y] = (int(v*.72), int(v*.86), int(v*1.25), 255)
    return im

def dusk(w=64, h=96):
    im = Image.new('RGBA', (w, h)); px = im.load(); stops = [(0, (44, 54, 84)), (.6, (70, 82, 112)), (.78, (100, 110, 128)), (.86, (134, 134, 128)), (1, (140, 132, 112))]
    for y in range(h):
        for x in range(w):
            k = min(1, (y//3*3 + (x + y) % 2*1.5)/(h - 1)); (a, p), (b, q) = next((s, e) for s, e in zip(stops, stops[1:]) if k <= e[0]); m = (k - a)/(b - a)
            px[x, y] = (*[int(i + (j - i)*m) for i, j in zip(p, q)], 255)
    return im

LETTERS = dict(B='######. ##...## ##...## ######. ##...## ##...## ##...## ######.', O='.#####. ##...## ##...## ##...## ##...## ##...## ##...## .#####.', U='##...## ##...## ##...## ##...## ##...## ##...## ##...## .#####.',
    N='##...## ###..## ####.## ##.#### ##..### ##...## ##...## ##...##', D='#####.. ##..##. ##...## ##...## ##...## ##...## ##..##. #####..', L='##..... ##..... ##..... ##..... ##..... ##..... ##..... #######',
    E='####### ##..... ##..... #####.. ##..... ##..... ##..... #######', S='.###### ##..... ##..... .#####. .....## .....## .....## ######.')
def twice(g):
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
        for y, row in enumerate(twice(twice([[p == '#' for p in r] for r in LETTERS[c].split()]))):
            for x, on in enumerate(row):
                if on: mask.putpixel((edge + i*step + x, edge + y), 255)
    im = Image.new('RGBA', mask.size)
    for size, ink in ((7, (120, 210, 255, 255)), (5, (8, 14, 34, 255))): im.paste(ink, (0, 0), mask.filter(ImageFilter.MaxFilter(size)))
    bands = [(255, 255, 255), (226, 246, 255), (178, 228, 255), (120, 200, 250), (30, 84, 170), (44, 112, 206), (70, 150, 236), (110, 190, 255)]
    for y in range(32):
        for x in range(mask.width):
            if mask.getpixel((x, y + edge)): im.putpixel((x, y + edge), (*bands[min(7, (y + (x + y) % 2)//4)], 255))
    return im

art = dict(zip(('kyurem', 'kyuremlit'), kyurem()), nate=nate(), floor=floor(), dusk=dusk(), ruin0=ruin(1, 90, 230), ruin1=ruin(2, 70, 150), ruin2=ruin(6, 120, 260))
assert 80 < art['nate'].height < 130 and art['kyurem'].width > 70 and sum(art['kyuremlit'].getchannel('A').histogram()[1:]) > 40, 'not the pictures expected'
for k, im in art.items(): im.save(OUT / 'mons' / (k + '.png'))
logo().save(OUT / 'ui' / 'logo.png'); print({k: im.size for k, im in art.items()}, 'logo', logo().size)
