"""The trainers the player can be, from the front: the ROM's pictures, some in other colours; from behind they are in throwers.py.

Rows replace the picture's own, with its colours lettered in the order they first come (or `more`); patches lie over it, '.' keeps; swaps recolour a part: letters, to, rows, columns."""
from PIL import Image
from hoenn import STYLES
KEYS = 'abcdefghijklmnopqrstuvwxyz'
FRONTS = {'Ethan': 206, 'Nate': 142, 'Rosa': 143, 'Hilbert': 146, 'Hilda': 147, 'Red': 187, 'Lyra': 270, 'Dawn': 202, 'Brendan': 197, 'May': 276, 'Lucas': 187}      # their pictures in the ROM; Lucas has none: Red's
RECOLOUR = {'Brendan': ('f66a4a', 'c53939', '73c55a', '4a9c31', 'b4e694'), 'May': ('f66a4a', 'c53939', 'ffc55a', 'c58b41')}      # clothes, their shade, bag and shoes, their shade; hoenn.py says in which

def styled(im, name):      # 'May Sapphire'
    who, _, style = name.partition(' ')
    if who not in RECOLOUR or style not in STYLES: return im
    main, shade, bag, dark = STYLES[style]; to = dict(zip(RECOLOUR[who], (main, shade, *((bag, dark, bag) if who == 'Brendan' else ('ffc55a', 'c58b41'))))); im = im.copy(); p = im.load()
    for y in range(im.height):
        for x in range(im.width):
            if p[x, y][3] and (c := '%02x%02x%02x' % p[x, y][:3]) in to: p[x, y] = (*bytes.fromhex(to[c]), 255)
    return im

def twice(im):      # Scale2x: slanted edges stay smooth
    w, h = im.size; p = im.load(); out = Image.new('RGBA', (w*2, h*2)); q = out.load(); at = lambda x, y: p[x, y] if 0 <= x < w and 0 <= y < h else (0, 0, 0, 0)
    for y in range(h):
        for x in range(w):
            e, b, d, f, k = p[x, y], at(x, y - 1), at(x - 1, y), at(x + 1, y), at(x, y + 1); same = b == k or d == f
            q[2*x, 2*y], q[2*x + 1, 2*y], q[2*x, 2*y + 1], q[2*x + 1, 2*y + 1] = (e, e, e, e) if same else (d if d == b else e, f if b == f else e, d if d == k else e, f if k == f else e)
    return out

def redrawn(front, at, rows, more={}, patches=(), swaps=()):
    """front: picture -> its image"""
    im = front.copy(); p = im.load(); w, h = im.size; ink = {}
    for y in range(h):
        for x in range(w):
            if p[x, y][3] and p[x, y] not in ink.values(): ink[KEYS[len(ink)]] = p[x, y]
    own = {v: k for k, v in ink.items()}; ink |= {k: (*bytes.fromhex(v), 255) for k, v in more.items()}; ink['.'] = (0, 0, 0, 0)
    for letters, to, (top, end), (left, right) in swaps:
        for y in range(top, end):
            for x in range(left, right):
                if own.get(p[x, y], '-') in letters: p[x, y] = ink[to]
    for y, row in enumerate(rows.strip('\n').split('\n'), at):
        assert len(row) <= w, (y, row)
        for x, c in enumerate(row.ljust(w, '.')): p[x, y] = ink[c]
    for left, top, patch in patches:
        for y, row in enumerate(patch.split('\n'), top):
            for x, c in enumerate(row, left):
                if c != '.': p[x, y] = ink[c]
    return im

LUCAS = dict(at=3, more={'m': 'e6e6f6', 'y': '5a7bcd', 'M': 'ffffff', 'q': '29416a', 'r': '3a5a8c', 's': '4a7bbd', 't': '38609c'}, swaps=[('b', 's', (19, 37), (8, 27)), ('a', 't', (19, 37), (8, 27))], rows="""
.......cabbbbbbbaaaaaac
......cabbbbbbbaaaaaaaac
......cabbbbbbaaaaaaaaaac
......caabbbaaaaaaaaaaaac
.......caaaaaaaaaaaaaaacc
........dccaaaaaaaaaccd
........dqqccccccccqqqd
........dqrqqrqkqrqqrqd
........dqqrqkqkkqkqrqd
.........dqkdfkkkdfkqd
.........djkdqkkkdqkjd
.........djkkkkkkkkkjd
..........djkkkiikkjd
...........dfjjjjjfd
..........dffefefeffd
..........dsffffffffd""")      # the ROM has no picture of him: Red's body from the front, his own head

def breathing(im, hip):      # two pictures side by side: the upper body sinks by one pixel and comes back
    out = Image.new('RGBA', (im.width*2, im.height)); out.paste(im, (0, 0)); out.paste(im.crop((0, 0, im.width, hip)), (im.width, 1)); out.paste(im.crop((0, hip + 1, im.width, im.height)), (im.width, hip + 1)); return out
