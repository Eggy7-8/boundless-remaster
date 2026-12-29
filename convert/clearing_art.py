"""Trees, bushes and grass for the battles, drawn here after Black 2's own (notes: notes/ART.md): a bell of leaf tiers, each tier in its own tone from
dark teal below to mint on top, each ending in a fringe of leaves with a dark line under it; a short trunk on a star of roots. As fine as a Pokemon's picture."""
import math, random
from PIL import Image

hexes = lambda s: [tuple(bytes.fromhex(h)) for h in s.split()]
TIERS = [hexes(s) for s in ('105a52 08734a 088463 0c8a62', '08734a 188c52 219c63 21ad73', '188c52 219c52 29a552 29b55a', '219c52 29b55a 29c652 31ce52', '29b55a 31ce52 52de63 6ce870')]     # dark line, shade, face, light
WARM = [hexes(s) for s in ('21525a 087363 08846b 10946b', '106363 188463 18945a 29a552', '18945a 29a552 31bd4a 31ce4a', '29a552 31bd4a 31ce4a 52de4a', '31bd4a 31ce4a 52de4a 73e75a')]
BARK = hexes('524229 735a21 846b21 967c30')
SEASON_PALETTES = [
    # 0 Spring (original clearing)
    (TIERS, WARM, hexes('086308 107310 298c21 4abd31 7bce52')),
    # 1 Summer (rich cool teal-emerald from BW2 set 215)
    ([hexes(s) for s in ('084a4a 086352 0c765a 108463', '085a4a 107652 188c5a 219c63', '106b4a 18844a 219c52 29ad5a', '187c4a 21944a 29ad52 31bd5a', '218c4a 29a552 39bd5a 52cf63')],
     [hexes(s) for s in ('104a52 08635a 087663 108463', '105a5a 18765a 188452 219452', '187652 218c4a 29a54a 31b54a', '218c4a 29a54a 31b54a 42c64a', '29a54a 31b54a 42c64a 5ad652')],
     hexes('085210 106318 217c29 319c39 52bd52')),
    # 2 Autumn (warm ochre/amber/burnt-orange from BW2 set 216)
    ([hexes(s) for s in ('4a2910 6b3910 844a18 945a21', '5a3110 7c4a18 965a18 a86b21', '6b3910 8c5a18 ad6b21 bd7c29', '7c4210 9c6b21 bd7c21 ce8c31', '8c5218 ad7c29 ce9431 de9c42')],
     [hexes(s) for s in ('5a2110 7c2910 9c3918 b54a18', '6b2910 943910 ad4a18 c65a21', '7c3110 ad4a18 c65a21 d66b29', '8c3910 BD5218 d66b29 e07c31', '9c4210 ce6321 e07c31 eb8c39')],
     hexes('4a3910 634a18 8c6b21 ad8431 c69c42')),
    # 3 Winter (cool slate-teal pine with calm matte frost/snow highlights, no bright white)
    ([hexes(s) for s in ('183942 214a52 295a63 396b73', '214a52 295a63 396b73 4a7c84', '295a63 396b73 4a7c84 638c94', '39636b 4a737c 6b8c94 849ea6', '4a6b73 6b848c 8ca0a8 a6b6be')],
     [hexes(s) for s in ('1c3642 254654 2e5666 3e6878', '244452 2e5464 3e6676 527886', '2e5262 3e6676 527a88 6b8e9a', '3e5c6c 527282 738e9a 8ea4ae', '526b78 738794 92a2ac aab6be')],
     hexes('293939 394a4a 526363 6b7c7c 849696')),
]

def leaf(px, x0, y0, w, h, turn, ink, lit, inside=lambda x, y: True):
    """A rounded leaf hanging from (x0, y0), turned outwards; lit on its upper left, with a dark line round its end."""
    c, s = math.cos(turn), math.sin(turn); R = int(max(w, h)) + 2
    for y in range(int(y0) - 3, int(y0) + R + 1):
        for x in range(int(x0) - R, int(x0) + R + 1):
            u = (x - x0)*c + (y - y0)*s; t = (-(x - x0)*s + (y - y0)*c)/h                    # across, along
            if not 0 <= t <= 1: continue
            half = w/2*(1 if t < .45 else math.sqrt(max(0, 1 - ((t - .45)/.55)**2)))
            if abs(u) > half or not inside(x, y): continue
            q = u/max(half, .1); rim = t > .45 and ((t - .45)/.55)**2 + (2*u/w)**2 > .72
            px[x, y] = ink[0 if rim else 3 if lit and -.75 < q < .15 and .3 < t < .72 else 1 if q > .5 or t < .12 else 2]

def crown(px, cx, top, high, wide, tones, luck, count):
    """Tier over tier, the lowest first: each a bowl turned over, its fringe hanging lowest in the middle."""
    step = high/(count + .35)
    for k in range(count):
        ink = tones[min(len(tones) - 1, round(k*(len(tones) - 1)/max(1, count - 1)))]; f = (count - 1 - k)/max(1, count - 1)      # 1 the lowest, 0 the cap
        r = wide/2*(.70 + .55*f - .25*f*f); foot = top + step*(count - k) - step*.15; dome = step*(1.35 if k < count - 1 else 1.05)
        for y in range(int(foot - dome), int(foot) + 1):
            half = r*math.sqrt(max(0, 1 - ((foot - y)/dome)**2.2))
            for x in range(round(cx - half), round(cx + half) + 1): u = (x - cx)/r; v = (foot - y)/dome; away = math.hypot(u + .35, (v - .75)*.8); px[x, y] = ink[1 if away > .85 else 3 if k == count - 1 and away < .36 else 2]
        size = max(8, wide/6.4)
        if k:                                       # the shadow it throws on the tier below
            low = tones[min(len(tones) - 1, round((k - 1)*(len(tones) - 1)/max(1, count - 1)))][0]
            for x in range(round(cx - r*.97), round(cx + r*.97) + 1):
                for y in range(int(foot), int(foot + step*.42*math.sqrt(max(0, 1 - ((x - cx)/r)**2)) + step*.12)):
                    if (x, y) in px: px[x, y] = low
        for down, share, turn in ((-.66, .62, .2), (-.38, .82, .25), (-.05, .95, .3))[k == count - 1 and count > 2:]:
            n = max(4, round(r*share*2/size*1.75))
            for i in sorted(range(n), key=lambda i: -abs(i - (n - 1)/2)):
                a = (i - (n - 1)/2)/((n - 1)/2)*1.42; x = cx + r*share*math.sin(a); y = foot + step*(down - .22 + .34*math.cos(a)); side = ink if a < .7 else [ink[0], ink[1], ink[1], ink[2]]
                leaf(px, x + luck.uniform(-1, 1), y + luck.uniform(-1, 1), size*(.62 + .42*math.cos(a)), step*.5 + luck.uniform(-1, 1.5), -a*turn, side, luck.random() < .8 - .35*a)

def picture(px, w, h):
    im = Image.new('RGBA', (w, h))
    for (x, y), c in px.items():
        if 0 <= x < w and 0 <= y < h: im.putpixel((x, y), (*c, 255))
    return im

def tree(seed, wide, high, tones, count, w=144, h=176):
    luck = random.Random(seed); px = {}; cx = w//2; foot = h - 1; trunk = 34; r = wide*.085
    for y in range(foot - trunk - 24, foot + 1):
        half = r + max(0, y - (foot - 11))**1.35*.62
        for x in range(round(cx - half), round(cx + half) + 1):
            u = (x - cx)/half; px[x, y] = BARK[0 if abs(u) > .86 or y < foot - trunk + 5 else 1 if u > .2 else 3 if -.5 < u < -.25 and y % 9 < 6 else 2]
    for x in range(round(cx - r*2.3), round(cx + r*2.3)):        # the roots' points
        if (x - cx) % 7 > 3: px.pop((x, foot), None); px.pop((x, foot - 1), None)
    crown(px, cx, foot - trunk - high + 6, high, wide, tones, luck, count); return picture(px, w, h)

def bush(seed, wide, high, tones, w=96, h=48):
    """Humps like those of the hedges at the city's edge."""
    luck = random.Random(seed); px = {}
    for at, part in ((-.27, .8), (.29, .72), (0, 1)): crown(px, w/2 + at*wide, h - high*part - 1, high*part + 4, wide*.52*(.8 + part*.25), tones, luck, 2)
    return picture(px, w, h)

def tuft(seed, palette=SEASON_PALETTES[0][2], w=48, h=26):
    """Broad leaves from one root, as Black 2's tall grass has."""
    luck = random.Random(seed); px = {}; blades = [(-1.15, .66), (1.15, .66), (-.72, .85), (.74, .82), (-.3, .97), (.34, .94), (0, .8)]
    for lean, size in blades:
        lean += luck.uniform(-.08, .08); long = h*size*(1.05 + abs(lean)*.12)
        for s in range(int(long*2)):
            t = s/(long*2); bend = lean*(.6 + .5*t); x = w/2 + math.sin(bend)*t*long + lean*3; y = h - 1 - math.cos(bend)*t*long; half = 4.2*math.sin(math.pi*min(1, .28 + t*.74))
            for d in range(-round(half + .4), round(half + .4) + 1):
                tone = 0 if abs(d) >= half else (4 if t > .55 else 3) if d < 0 else 2 if t > .3 else 1
                px[round(x + d), round(y)] = palette[tone]
    return picture(px, w, h)

def draw(season=0):
    tiers, warm, blades = SEASON_PALETTES[season]
    return {'tree-1': tree(1, 112, 122, tiers, 4), 'tree-2': tree(2, 104, 138, tiers, 5), 'tree-3': tree(3, 122, 122, warm, 4), 'tree-4': tree(4, 122, 132, tiers, 4),
            'bush-1': bush(1, 88, 40, tiers[1:4]), 'bush-2': bush(2, 78, 44, tiers[:3]), 'tuft-1': tuft(1, blades), 'tuft-2': tuft(5, blades)}

if __name__ == '__main__':      # a look at them, three times as big
    import sys
    all = draw(); sheet = Image.new('RGB', (1800, 800), (90, 120, 70)); x = y = 0
    for im in all.values():
        im = im.resize((im.width*3, im.height*3), 0)
        if x + im.width > 1800: x = 0; y = 540
        sheet.paste(im, (x, y), im); x += im.width + 6
    sheet.save(sys.argv[1])
