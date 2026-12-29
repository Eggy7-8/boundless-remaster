"""The cavern of the battles in caves, drawn here pixel by pixel in the colours of the ROM's own cave battle ground (a/0/1/1: slate mist above, tan rock below). Called by stages.py."""
import math
import numpy as np
from PIL import Image

NEAR = '120e18 231b26 3a2b30 55403d 73594c 92765f b09678'       # rock from its shade to its rim, close by
MIDDLE = '1a1a2a 262739 35384c 474c61 5b6278 717a8e 8a95a6'      # the farther away, the more of the mist
FAR = '35435a 3d4d65 485a73 546882 627892 7289a2 859cb3'
GLASS = '0d3a55 14607c 1f8fa6 3cbfc9 7ce6e0 c9fff4'
rgb = lambda t: np.array([tuple(bytes.fromhex(c)) for c in t.split()], np.uint8)

def stones(w, h, luck, cell, tall=1.5, wrap=False):
    """Broken rock: every pixel's stone, how much its face looks to the light (upper left), and how near its edge is."""
    n = max(4, int(w*h/(cell*cell*tall))); X = luck.uniform(0, w, n); Y = luck.uniform(0, h, n); face = luck.uniform(-1, 1, n)
    y, x = np.mgrid[0:h, 0:w]; bend = 2.2*np.sin(y*.21 + 1.3) + 1.6*np.sin(x*2*math.pi*max(1, round(w/40))/w + y*.13); first = np.full((h, w), 1e9); second = first.copy(); who = np.zeros((h, w), int)
    for i in range(n):
        dx = np.abs(x + bend - X[i]); dx = np.minimum(dx, np.abs(w - dx)) if wrap else dx; d = np.hypot(dx, (y - Y[i])/tall)
        near = d < first; second = np.where(near, first, np.minimum(second, d)); who = np.where(near, i, who); first = np.where(near, d, first)
    side = ((X[who] - x) + (Y[who] - y)/tall)/cell            # the upper left of a stone is lit, its lower right dark
    return face[who]*.16 + np.clip(side, -1, 1)*.20, second - first

def paint(shape, light, edge, colours, rim=True):
    """From shape (which pixels are rock) and light (0 to 1) to a picture in few colours, with a dark outline and a lit upper left rim."""
    C = rgb(colours); k = np.clip((light*len(C)).astype(int), 1, len(C) - 1); k = np.where(edge < 1.1, np.maximum(k - 2, 0), k)
    p = np.pad(shape, 1); up, left, right = p[:-2, 1:-1], p[1:-1, :-2], p[1:-1, 2:]
    if rim: k = np.where(shape & (~up | ~left), len(C) - 2, k); k = np.where(shape & ~right, 0, k)
    out = np.zeros((*shape.shape, 4), np.uint8); out[..., :3] = C[k]; out[..., 3] = shape*255; return Image.fromarray(out, 'RGBA')

def spike(w, h, seed, colours, dim=1., hanging=False, blunt=.12):
    """A dripstone, standing or hanging: several cones grown together."""
    luck = np.random.default_rng(seed); y, x = np.mgrid[0:h, 0:w]; up = (y if hanging else h - 1 - y)/h; shape = np.zeros((h, w), bool); light = np.zeros((h, w)); best = np.full((h, w), -1.)
    for i in range(luck.integers(3, 5)):
        tall = 1. if i == 0 else luck.uniform(.35, .75); mid = w/2 + (0 if i == 0 else luck.uniform(-.27, .27)*w); half = w*(.24 if i == 0 else luck.uniform(.12, .2))
        t = np.clip(up/tall, 0, 1); r = half*((1 - t)**.8 + blunt*(t < .97)) + half*.7*np.clip(1 - up*7, 0, 1)**2 + .9*np.sin(y*.55 + i*2) + .7*np.sin(y*.23 + i); r = np.where((up < tall) & (r > 1), r, 0)
        off = (x - mid - 1.5*np.sin(y*.09 + i))/np.maximum(r, .01); inside = np.abs(off) < 1; front = (1 - i*.1)*np.sqrt(np.clip(1 - off**2, 0, 1)) + (i > 0)*.35
        new = inside & (front > best); best = np.where(new, front, best); shape |= inside
        light = np.where(new, .56 - off*.36 + .10*np.sin(y*.55 + i*2 + off*1.5), light)
    chip, edge = stones(w, h, luck, max(5, w/6), 2.2); light = (light + chip*.75)*dim*(1 - .35*np.clip(1 - up*3, 0, 1)*(not hanging))
    return paint(shape, light, edge, colours)

def boulder(w, h, seed, colours, dim=1.):
    luck = np.random.default_rng(seed); y, x = np.mgrid[0:h, 0:w]; u = (x + .5)/w*2 - 1; v = 1 - (y + .5)/h; a = np.arctan2(v, u)
    r = np.hypot(u, v)/(.90 + .06*np.sin(a*3 + seed) + .05*np.sin(a*7 + seed*2)); shape = r < 1; chip, edge = stones(w, h, luck, max(6, w/5), 1)
    return paint(shape, (.52 - u*.26 + (v - .45)*.42 + chip*1.1)*dim, edge, colours)

def wall(w, h, seed, colours, dim, floor=0.):
    """A wall of broken rock, the same at its left and right end; its top is left open where floor is above nothing."""
    luck = np.random.default_rng(seed); chip, edge = stones(w, h, luck, 17, 1.25, True); y, x = np.mgrid[0:h, 0:w]; q = 2*math.pi*x/w
    big = .13*np.sin(q*3 + 1) + .09*np.sin(q*7 + 2 + y*.03); return paint(np.ones((h, w), bool), (.44 + big + chip*1.05 - floor*y/h)*dim, edge, colours, False)

def crystal(w, h, seed):
    luck = np.random.default_rng(seed); y, x = np.mgrid[0:h, 0:w]; C = rgb(GLASS); out = np.zeros((h, w, 4), np.uint8)
    for lean, tall, half in sorted([(luck.uniform(-.42, .42), luck.uniform(.4, .7), luck.uniform(.07, .11)) for _ in range(5)] + [(.06, .98, .13)], key=lambda c: -abs(c[0])):
        up = h - 1 - y; mid = w/2 + lean*up*.8 + lean*w*.18; r = half*w*np.clip((tall*h - up)/(half*w*1.6), 0, 1); off = (x - mid)/np.maximum(r, .01); inside = (np.abs(off) < 1) & (up < tall*h)
        k = np.where(off < -.35, 4, np.where(off < .3, 3, 1)); k = np.where((off < -.1) & (off > -.45), 5, k); k = np.where(np.abs(off) > 1 - 1/np.maximum(r, 1), 0, k); k = np.where(up < h*.12, np.maximum(k - 1, 0), k)
        out[inside, :3] = C[k[inside]]; out[inside, 3] = 255
    return Image.fromarray(out, 'RGBA')

def depths(w=640, h=300):
    """What lies behind everything: the cavern goes on, in mist, with light falling in from a crack above. Its left and right end fit together."""
    y, x = np.mgrid[0:h, 0:w]; C = rgb('0e111c 141927 1b2234 242e43 2f3d54 3d4e66 4e637b 647a91 8197aa'); q = 2*math.pi*x/w; middle = np.hypot((x - w*.53)/(w*.30), (y - h*.60)/(h*.42))
    v = .78*np.exp(-middle**1.6) + .14 + .035*np.sin(q*5 + y*.05) + .03*np.sin(q*11 - y*.09)
    for at, wide, lean, much in ((.50, .022, .16, .17), (.565, .012, .13, .13), (.44, .014, .20, .10)): v += much*(np.abs(x/w - at - lean*(y/h - .2)*.45) < wide*(.6 + y/h))*np.clip(1.15 - y/h, 0, 1)
    ripple = ((x + y) % 2)*.028; k = np.clip(((v + ripple)*len(C)).astype(int), 0, len(C) - 1); im = Image.fromarray(np.dstack([C[k], np.full((h, w), 255, np.uint8)]), 'RGBA')
    for i, (at, tall) in enumerate(((.04, .5), (.13, .36), (.24, .42), (.33, .22), (.70, .24), (.78, .46), (.88, .34), (.96, .4))):
        for hang in (False, True):
            s = spike(int(46 + 20*tall), int(h*tall*(.9 if hang else .75)), 200 + i*2 + hang, FAR, .62 + .25*(abs(at - .5) < .25), hang); im.alpha_composite(s, (max(0, min(w - s.width, int(at*w - s.width/2 + 14*hang))), 0 if hang else int(h*.80) - s.height))
    return im

def ground(n=128, seed=9):
    luck = np.random.default_rng(seed); y, x = np.mgrid[0:n, 0:n]; q = 2*math.pi/n
    v = .5 + .10*np.sin(q*(2*x + y)) + .08*np.sin(q*(3*y - x) + 1) + .07*np.sin(q*(5*x + 4*y) + 2) + luck.uniform(-.05, .05, (n, n)); C = rgb('5d4a40 6a5548 77614f 846d59 917a64'); im = C[np.clip((v*5).astype(int), 0, 4)]
    for _ in range(46):                                    # small flat stones
        cx, cy, r = luck.integers(0, n), luck.integers(0, n), luck.uniform(1.4, 4.2); dx, dy = (x - cx + n/2) % n - n/2, (y - cy + n/2) % n - n/2; d = np.hypot(dx, dy*1.5)
        im[(d < r + 1) & (dy > -1)] = (62, 49, 46); im[d < r] = (134, 115, 96); im[(d < r) & (dx + dy < -r*.3)] = (163, 144, 121)
    return Image.fromarray(im, 'RGB')

def draw():
    art = dict(deep=depths(), ground=ground(), wall=wall(320, 150, 5, MIDDLE, .82, .15), side=wall(320, 170, 8, NEAR, .72, .1))
    for i in range(4): art[f'far-{i}'] = spike(60, (120, 92, 150, 76)[i], 20 + i, MIDDLE, .92); art[f'hang-{i}'] = spike(54, (110, 74, 140, 90)[i], 40 + i, MIDDLE, .8, True)
    for i in range(4): art[f'near-{i}'] = spike(64, (84, 60, 110, 46)[i], 60 + i, NEAR, 1.); art[f'drip-{i}'] = spike(60, (96, 66, 120, 80)[i], 80 + i, MIDDLE, .6, True)
    for i in range(2): art[f'mound-{i}'] = boulder((120, 84)[i], (34, 22)[i], 30 + i, FAR, .62)
    for i in range(3): art[f'rock-{i}'] = boulder((58, 42, 30)[i], (38, 30, 18)[i], 3 + i, NEAR); art[f'glass-{i}'] = crystal((40, 32, 26)[i], (46, 32, 24)[i], 11 + i)
    return art

if __name__ == '__main__':
    import sys
    art = draw(); im = Image.new('RGB', (1000, 1100), (90, 40, 90)); x = y = high = 0
    for a in art.values():
        a = a.convert('RGBA')
        if x + a.width > 1000: x = 0; y += high + 4; high = 0
        im.paste(a, (x, y), a); x += a.width + 4; high = max(high, a.height)
    im.save(sys.argv[1])
