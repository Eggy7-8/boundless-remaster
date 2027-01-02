"""Every surface as pixel art at the figures' own scale: art/textures/NAME.png (the painting) -> art/textures/px/NAME.png, 32 pixels a metre.
  python art/textures/pixel.py [names]
What matters most is drawn by hand below (DRAWN); the rest keeps its painting's pattern: reduced, few tones, joints as clean dark lines with a light edge."""
import json, math, os, random, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); SETS = json.load(open(HERE + '/list.json', encoding='utf8')); DENSE = 32
def ramp(mean, n=7, low=.42, high=1.30):
    """Tones of one colour as a painter mixes them: shade goes to blue, light to warm yellow. The middle one is the colour itself."""
    c = np.array(mean, float); R = []
    for i in range(n):
        k = i/(n - 1)*2 - 1
        if k < 0: f = 1 + k*(1 - low); d = c*f; R.append(d + (np.array([.72, .86, 1.25])*d - d)*(-k)*.55)
        else: f = 1 + k*(high - 1); d = c*f; R.append(d + (np.array([1.06, 1.02, .84])*d - d)*k*.8)
    return np.clip(np.array(R), 0, 255)
def mean(name): return np.asarray(Image.open(f'{HERE}/{name}.png').convert('RGB'), float).mean((0, 1))
def noise(n, cell, seed):
    """Soft noise that tiles."""
    g = np.random.default_rng(seed).random((n//cell, n//cell)); y, x = np.mgrid[0:n, 0:n]/cell; i, j = y.astype(int), x.astype(int); u, v = y - i, x - j; u, v = u*u*(3-2*u), v*v*(3-2*v); m = n//cell; a = lambda p, q: g[p % m, q % m]
    return (a(i, j)*(1-v) + a(i, j+1)*v)*(1-u) + (a(i+1, j)*(1-v) + a(i+1, j+1)*v)*u
class Sheet:
    def __init__(s, n=64, seed=1, base=3): s.n = n; s.a = np.full((n, n), base); s.r = random.Random(seed); s.seed = seed
    def dot(s, x, y, t): s.a[int(y) % s.n, int(x) % s.n] = t
    def row(s, x, y, w, t): [s.dot(x + i, y, t) for i in range(w)]
    def col(s, x, y, h, t): [s.dot(x, y + i, t) for i in range(h)]
    def stamp(s, x, y, rows):
        for j, line in enumerate(rows):
            for i, c in enumerate(line):
                if c != '.': s.dot(x + i, y + j, int(c))
def grass():
    s = Sheet(256, 4); n = noise(256, 64, 2)*.55 + noise(256, 16, 3)*.3 + noise(256, 4, 8)*.15; s.a[n < .36] = 2      # a few darker patches, then tufts set by hand-like marks
    T = [['5.5', '454', '.2.'], ['5..5', '.45.', '.22.'], ['.5.', '54.', '.2.'], ['5.', '45', '.2'], ['.5..5', '.4545', '..22.']]
    for _ in range(330): s.stamp(s.r.randrange(256), s.r.randrange(256), s.r.choice(T))
    for _ in range(260): x, y = s.r.randrange(256), s.r.randrange(256); s.row(x, y, 2, 2)
    return s
def dirt_path():
    s = Sheet(256, 5); n = noise(256, 64, 6)*.5 + noise(256, 16, 7)*.3 + noise(256, 4, 9)*.2; s.a[n > .62] = 4
    for _ in range(90): s.stamp(s.r.randrange(256), s.r.randrange(256), s.r.choice([['.55.', '5445', '1221'], ['55', '21'], ['.5.', '544', '121']]))
    for _ in range(300): s.row(s.r.randrange(256), s.r.randrange(256), s.r.choice((1, 2, 2, 3)), s.r.choice((2, 2, 4)))
    return s
def sand():
    s = Sheet(64, 7)
    for _ in range(15): x, y, w = s.r.randrange(64), s.r.randrange(64), s.r.randrange(5, 13); s.row(x, y, w, 2); s.row(x + 1, y + 1, w, 4)
    for _ in range(20): s.dot(s.r.randrange(64), s.r.randrange(64), s.r.choice((2, 5)))
    return s
def boards(wide, seed, nails=True):
    def f():
        s = Sheet(64, seed)
        for k, y in enumerate(range(0, 64, wide)):
            t = s.r.choice((3, 3, 4, 2)); s.a[y:y+wide] = t; s.row(0, y, 64, 1); s.row(0, y + 1, 64, min(5, t + 1)); s.row(0, y + wide - 1, 64, max(1, t - 1))
            for _ in range(wide//2): s.row(s.r.randrange(64), y + s.r.randrange(3, wide - 1), s.r.randrange(4, 15), t - 1 if s.r.random() < .7 else t + 1)
            x = (k*27 + 9) % 64; s.col(x, y, wide, 1); s.col(x + 1, y + 1, wide - 2, min(5, t + 1))
            if nails and wide > 9:
                for e in (-3, 4): s.dot(x + e, y + 4, 1); s.dot(x + e, y + wide - 4, 1)
        return s
    return f
def plaster():
    s = Sheet(64, 9); n = noise(64, 16, 10); s.a[n < .12] = 2      # nearly plain: a few trowel marks
    for _ in range(9): x, y = s.r.randrange(64), s.r.randrange(64); s.row(x, y, s.r.randrange(3, 7), 2); s.row(x + 1, y + 1, 3, 4)
    return s
def courses(w, h, seed, odd=.25, joint=1):
    def f():
        s = Sheet(64, seed, joint)
        for k, y in enumerate(range(0, 64, h)):
            for x in range(0, 64, w):
                x0 = x + (w//2 if k % 2 else 0); t = s.r.choice((2, 4)) if s.r.random() < odd else 3
                for j in range(1, h): s.row(x0 + 1, y + j, w - 1, t)
                s.row(x0 + 1, y + 1, w - 1, t + 1); s.col(x0 + 1, y + 1, h - 1, t + 1); s.row(x0 + 1, y + h - 1, w - 1, t - 1)
                if s.r.random() < .35: s.row(x0 + s.r.randrange(3, max(4, w - 3)), y + s.r.randrange(2, h - 1), 2, t - 1)
        return s
    return f
def roof_tiles():
    s = Sheet(48, 11)
    for k, y in enumerate(range(0, 48, 12)):
        for x in range(0, 48, 12):
            x0 = x + (6 if k % 2 else 0); t = s.r.choice((3, 3, 3, 3, 4))
            for j in range(12): s.row(x0, y + j, 12, t if j < 9 else t)
            s.col(x0, y, 12, 1); s.col(x0 + 1, y + 1, 9, t + 1); s.col(x0 + 11, y, 11, t - 1)
            for i, d in enumerate((2, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 2)): s.dot(x0 + i, y + 11 - d, 0); s.dot(x0 + i, y + 10 - d, t + 1); [s.dot(x0 + i, y + 11 - q, 1) for q in range(d)]
    return s
def rocks(seed, many, joint=1, low=.85):
    def f():
        n = 128; s = Sheet(n, seed); r = np.random.default_rng(seed); P = r.random((many, 2))*n; y, x = np.mgrid[0:n, 0:n]; D = []
        for p in P: dy = (y - p[0] + n/2) % n - n/2; dx = (x - p[1] + n/2) % n - n/2; D.append(np.maximum(np.abs(dx)*.72 + np.abs(dy)*.30, np.abs(dy)*1.05))      # blocky, broader than high
        D = np.array(D); o = np.argsort(D, 0); d0 = np.take_along_axis(D, o[:1], 0)[0]; d1 = np.take_along_axis(D, o[1:2], 0)[0]; k = o[0]; gap = d1 - d0
        fy = ((y - P[k, 0] + n/2) % n - n/2); fx = ((x - P[k, 1] + n/2) % n - n/2); tone = r.choice([2, 3, 3, 3], many)[k]; s.a = tone.copy(); s.a[(fy*1.0 + fx*.5) < -5] += 1; s.a[(fy + fx*.4) > 6] -= 1      # every stone has a lit and a shaded side
        for _ in range(150): a, b, w = s.r.randrange(n), s.r.randrange(n), s.r.randrange(2, 6); s.row(a, b, w, max(1, s.a[b, a] - 1)); s.row(a, b + 1, w - 1, min(5, s.a[b, a] + 1))
        s.a[gap < 1.5] = joint; edge = (gap >= 1.5) & (gap < 3) & (fy < 0); s.a[edge] = 5; s.a[gap < .6] = 0; return s
    return f
def bark():
    s = Sheet(64, 14)
    for x in range(0, 64, 5):
        y = s.r.randrange(64); h = s.r.randrange(26, 50); w = x + s.r.randrange(-1, 2); s.col(w, y, h, 1); s.col(w + 1, y + 2, h - 5, 4); s.col(w + 2, y + 6, h//2, 2)
    return s
def metal_painted():
    s = Sheet(64, 15)
    for k in (0, 32): s.col(k, 0, 64, 2); s.col(k + 1, 0, 64, 4)      # seams of the sheets
    for k, y in ((0, 6), (32, 38)): s.row(k, y, 32, 2); s.row(k, y + 1, 32, 4)
    return s
def speckle(seed, chips=34, patch=.16, cracks=0):
    """Asphalt, packed earth, rough floors: calm, with small chips that have a lit and a dark side."""
    def f():
        s = Sheet(64, seed); n = noise(64, 16, seed); s.a[n < patch] = 2
        for _ in range(chips): x, y, w = s.r.randrange(64), s.r.randrange(64), s.r.choice((1, 1, 2, 3)); s.row(x, y, w, 4); s.row(x, y + 1, w, 2) if s.r.random() < .6 else None
        for _ in range(cracks):
            x, y = s.r.randrange(64), s.r.randrange(64)
            for _ in range(s.r.randrange(9, 17)): s.dot(x, y, 1); s.dot(x, y + 1, 4); x += s.r.choice((0, 1, 1)); y += s.r.choice((-1, 0, 1))
        return s
    return f
def asphalt():
    """A runway: wide, dark, calm; a few large faint patches, single chips, one or two cracks."""
    s = Sheet(256, 61); n = noise(256, 64, 61)*.7 + noise(256, 16, 62)*.3; s.a[n < .22] = 2
    for _ in range(420): x, y = s.r.randrange(256), s.r.randrange(256); s.dot(x, y, 4); s.dot(x, y + 1, 2)
    for _ in range(40): s.row(s.r.randrange(256), s.r.randrange(256), s.r.choice((2, 3, 4)), s.r.choice((2, 4)))
    for _ in range(3):
        x, y = s.r.randrange(256), s.r.randrange(256)
        for _ in range(s.r.randrange(22, 40)): s.dot(x, y, 1); x += s.r.choice((0, 1, 1)); y += s.r.choice((-1, 0, 1))
    return s
def pavers(w, h, seed, odd=.2):
    """Street stones in courses, thin joints."""
    def f():
        s = courses(w, h, seed, odd, 1)(); s.a[s.a == 5] = 4; return s
    return f
def crystal():
    """Glowing crystal: long facets, upright streaks, a few glints."""
    s = Sheet(64, 61)
    for x in range(0, 64, 8): t = s.r.choice((2, 3, 3, 4)); s.a[:, x:x+8] = t; s.col(x, 0, 64, min(5, t + 1))
    for _ in range(26): x, y, h = s.r.randrange(64), s.r.randrange(64), s.r.randrange(5, 16); [s.dot(x + q//4, y + q, 4 if x % 2 else 2) for q in range(h)]
    for _ in range(9): x, y = s.r.randrange(64), s.r.randrange(64); s.stamp(x, y, ['.6.', '656', '.6.'] if x % 3 == 0 else ['6', '6', '5'])
    return s
def charge_floor():
    """Chargestone Cave's ground: calm packed stone, few marks, four metres before it repeats."""
    s = Sheet(128, 65); n = noise(128, 32, 65)*.6 + noise(128, 8, 66)*.4; s.a[n < .22] = 2
    for _ in range(46): x, y, w = s.r.randrange(128), s.r.randrange(128), s.r.choice((2, 2, 3, 4)); s.row(x, y, w, 4); s.row(x, y + 1, w, 2)
    for _ in range(5):
        x, y = s.r.randrange(128), s.r.randrange(128)
        for _ in range(s.r.randrange(8, 15)): s.dot(x, y, 1); s.dot(x, y + 1, 4); x += s.r.choice((0, 1, 1)); y += s.r.choice((-1, 0, 1))
    return s
def zigzag():
    """The Celestial Tower's blue floor: a band of zigzags."""
    s = Sheet(64, 62)
    for y in range(64):
        for x in range(64): k = (y + abs(x % 16 - 8)) % 16; s.dot(x, y, 1 if k in (0, 8) else 4 if k in (1, 9) else 3 if k < 8 else 2)
    return s
def cobbles(seed):
    """Rounded stones in rows, pale."""
    def f():
        s = Sheet(64, seed, 1)
        for k, y in enumerate(range(0, 64, 8)):
            x = -3 if k % 2 else 0; end = x + 64
            while x < end:
                w = s.r.choice((9, 11, 13)); w = end - x if end - x < w + 7 else w; t = s.r.choice((3, 3, 4, 2))
                for j in range(1, 8): c = j in (1, 7); s.row(x + 1 + c, y + j, w - 1 - 2*c, t + (1 if j == 1 else -1 if j == 7 else 0))
                s.col(x + 1, y + 2, 4, t + 1); x += w
        return s
    return f
def villa(slant):
    """Undella's terraces: square slabs with a lit and a shaded edge; slant: a groove from corner to corner, turned from slab to slab."""
    def f():
        s = Sheet(64, 71)
        for i in (0, 32):
            for j in (0, 32):
                if s.r.random() < .3: s.a[j:j+32, i:i+32] = 4
                if slant:
                    for k in range(3, 30): x = i + (k if (i == j) else 32 - k); s.dot(x, j + k, 2); s.dot(x, j + k - 1, 4)
                s.row(i, j, 32, 1); s.col(i, j, 32, 1); s.row(i + 1, j + 1, 31, 5); s.col(i + 1, j + 1, 31, 5); s.row(i + 1, j + 31, 31, 2); s.col(i + 31, j + 1, 31, 2)
        for _ in range(12): s.row(s.r.randrange(64), s.r.randrange(64), 2, 2)
        return s
    return f
def stones(seed, many, joint=1, n=128):
    """Round stones of many sizes, close together: cobbles on a river bank, a street of big ones."""
    def f():
        s = Sheet(n, seed); q = np.random.default_rng(seed); G = int(round(many**.5)); c = n/G; y, x = np.mgrid[0:n, 0:n]; D = []
        for i in range(G):
            for j in range(G): px = (i + .5*(j % 2) + .5 + q.uniform(-.28, .28))*c; py = (j + .5 + q.uniform(-.28, .28))*c; D.append(np.hypot((x - px + n/2) % n - n/2, ((y - py + n/2) % n - n/2)*1.12)*q.uniform(.88, 1.14))
        D = np.array(D); o = np.argsort(D, 0); d0, d1 = (np.take_along_axis(D, o[k:k+1], 0)[0] for k in (0, 1)); k = o[0]; gap = d1 - d0; t = q.choice([2, 3, 3, 3, 4], len(D))[k]; s.a = t.copy()
        up = np.roll(k, 1, 0) != k; s.a[gap < 2.2] = joint; s.a[(gap >= 2.2) & (np.roll(gap, 1, 0) < 2.2)] = 5; s.a[(gap >= 2.2) & (np.roll(gap, -1, 0) < 2.2)] = np.maximum(1, t - 1)[(gap >= 2.2) & (np.roll(gap, -1, 0) < 2.2)]
        return s
    return f
def bridge_pave():
    """Village Bridge: worn flagstones in rows, no two alike, their corners broken off."""
    s = Sheet(64, 91, 1)
    for k, y in enumerate(range(0, 64, 16)):
        x = (0, 11, 5, 17)[k]; end = x + 64
        while x < end:
            w = s.r.choice((17, 21, 25)); w = end - x if end - x < w + 13 else w; t = s.r.choice((3, 3, 4, 2)); a, b = s.r.randrange(1, 4), s.r.randrange(1, 4)
            for j in range(2, 16): c = max(0, a + 2 - j, b + j - 15); s.row(x + 2 + c, y + j, w - 2 - 2*c, t + (1 if j == 2 else -1 if j == 15 else 0))
            s.col(x + 2, y + 5, 8, t + 1)
            for _ in range(2): s.row(x + s.r.randrange(4, w - 5), y + s.r.randrange(5, 13), s.r.randrange(2, 5), t - 1)
            x += w
    return s
def bridge_slate():
    """The bridge's sides: long flat stones in uneven layers."""
    s = Sheet(128, 92, 1); y = 0
    for k, h in enumerate((10, 7, 12, 8, 11, 6, 10, 9, 12, 7, 11, 9, 16)):
        x = s.r.randrange(40); end = x + 128; h = min(h, 128 - y)
        while x < end:
            w = s.r.choice((26, 34, 44, 52)); w = end - x if end - x < w + 20 else w; t = s.r.choice((2, 3, 3, 4))
            for j in range(1, h): c = 2 if j in (1, h - 1) else 0; s.row(x + 1 + c, y + j, w - 1 - 2*c, t + (1 if j == 1 else -1 if j == h - 1 else 0))
            for _ in range(2): s.row(x + s.r.randrange(4, w - 12), y + s.r.randrange(2, max(3, h - 1)), s.r.randrange(5, 12), t - 1)
            x += w
        y += h
    return s
def beach():
    """Sand of a wide beach: soft wind ripples in groups, shells far apart, eight metres before it repeats."""
    s = Sheet(256, 73); n = noise(256, 64, 73); s.a[n > .74] = 4
    for _ in range(26):
        x, y, w = s.r.randrange(256), s.r.randrange(256), s.r.randrange(22, 58); p = s.r.random()*6
        for k in range(s.r.choice((1, 2, 3))):
            for i in range(4*k, w - 5*k):
                if (i + 7*k) % 19 < 15: q = y + 6*k + round(1.6*math.sin(i*.16 + p)); s.dot(x + i, q, 2); s.dot(x + i + 1, q + 1, 4)
    for _ in range(90): s.dot(s.r.randrange(256), s.r.randrange(256), s.r.choice((2, 2, 5)))
    for _ in range(5): s.stamp(s.r.randrange(256), s.r.randrange(256), ['.66.', '6556', '1221'])
    return s
def facets(s, seed, many, sx, sy, tones):
    """Big angular planes, each in one tone: the cells of stretched points; gives the gap to the next plane."""
    n = s.n; r = np.random.default_rng(seed); P = r.random((many, 2))*n; y, x = np.mgrid[0:n, 0:n]; D = []
    for p in P: dy = np.abs((y - p[0] + n/2) % n - n/2)/sy; dx = np.abs((x - p[1] + n/2) % n - n/2)/sx; D.append(np.maximum(dx + dy*.35, dy + dx*.25))
    D = np.array(D); o = np.argsort(D, 0); k = o[0]; s.a = r.choice(tones, many)[k]; return k, np.take_along_axis(D, o[1:2], 0)[0] - np.take_along_axis(D, o[:1], 0)[0]
def cave_wall():
    """Rock face: tall hewn planes in few tones, upright cracks far apart, chips that have a lit side. 4 m before it repeats."""
    s = Sheet(128, 101); k, gap = facets(s, 103, 17, 1, 2.3, [2, 3, 3, 4, 2]); t = s.a.copy(); s.a[(np.roll(k, 1, 1) != k) & (t < 4)] += 1; s.a[(np.roll(k, -1, 1) != k) & (t > 2)] -= 1
    for x, y, h in ((18, 6, 74), (57, 50, 62), (93, 20, 50), (112, 84, 66)):
        for q in range(h):
            if q % 9 == 4: x += s.r.choice((-1, 0, 1))
            s.dot(x, y + q, 0 if h*.15 < q < h*.8 else 1); s.dot(x + 1, y + q, 5 if q % 11 < 7 else 4)
            if h*.3 < q < h*.6: s.dot(x - 1, y + q, 1)
    for _ in range(14): x, y, w = s.r.randrange(128), s.r.randrange(128), s.r.choice((3, 4, 6)); s.row(x, y, w, 4); s.row(x + 1, y + 1, w - 1, 2)
    return s
def cave_floor():
    """Packed earth: one calm tone, grit in loose drifts, a few pebbles and hair cracks. No patches: the land's own shade makes the worn path. 16 m before it repeats."""
    n = 512; s = Sheet(n, 105); drift = noise(n, 64, 106)*.7 + noise(n, 16, 107)*.3; r = np.random.default_rng(108)
    for _ in range(5200):
        x, y = int(r.integers(n)), int(r.integers(n))
        if r.random() < (drift[y, x] - .3)*1.8: s.row(x, y, int(r.choice((1, 2, 2, 3))), int(r.choice((2, 4, 4))))
    for _ in range(64): s.stamp(s.r.randrange(n), s.r.randrange(n), s.r.choice((['.55.', '5444', '.222'], ['55', '22'], ['.5.', '544', '.22'])))
    for _ in range(11):
        x, y = s.r.randrange(n), s.r.randrange(n); d = s.r.choice((-1, 1))
        for q in range(s.r.randrange(16, 40)): s.dot(x, y, 1); s.dot(x, y + 1, 4); x += s.r.choice((0, 1, 1)); y += d*s.r.choice((0, 0, 1)) + (q % 7 == 3)*s.r.choice((-1, 1))
    return s
def cave_top():
    """Rock seen from above, in the dark: nearly nothing, a few wide planes one tone apart. 8 m before it repeats."""
    s = Sheet(256, 109); facets(s, 110, 20, 1, 1, [3, 3, 3, 4, 2])
    for _ in range(14): x, y, w = s.r.randrange(256), s.r.randrange(256), s.r.choice((4, 6, 9)); s.row(x, y, w, 2)
    return s
DRAWN = dict(cave_wall=cave_wall, cave_floor=cave_floor, cave_top=cave_top, beach=beach, grass_path=speckle(97, 16, 0), bridge_pave=bridge_pave, bridge_slate=bridge_slate, bridge_cobble=stones(93, 100), lacu_cobble=stones(94, 36, 4), lacu_slab=courses(32, 32, 95, .3), lacu_block=courses(64, 32, 96, .2), villa_slab=villa(True), villa_tile=villa(False), asphalt=asphalt, crystal=crystal, tower_zigzag=zigzag, tower_cobble=cobbles(63), tower_block=courses(32, 16, 64, .35), grass=grass, dirt_path=dirt_path, sand=sand, planks=boards(16, 21), wood=boards(32, 22, False), plaster=plaster, brick=courses(16, 8, 23), roof_tiles=roof_tiles, cliff_rock=rocks(31, 26), cliff_sand=rocks(32, 26), rock_grey=rocks(33, 30), cliff_top=rocks(34, 30), stone_wall=rocks(35, 34), bark=bark, metal_painted=metal_painted, michi02b=pavers(16, 8, 41), **{n: speckle(50 + i) for i, n in enumerate(('michi01b', '17miti00', '17miti02', 'c3_yuka', 'c3bay_yuka1', 'c3bay_yuka1_2', 'c3bay_yuka3', 'gake_michi', 'd0yuka_001', 'd0yuka_002', 'in27yuka001', '17kabe01', 'c3_line'))}, **{n: sand for n in ('sabaku01', 'sabaku_e01', 'sabaku_el_1o')}, carpet=speckle(70, 60, 0))
COLOUR = dict(cave_wall=(186, 178, 170), cave_floor=(206, 198, 186), cave_top=(176, 170, 166), beach=(217, 192, 148), grass_path=(134, 192, 84), bridge_pave=(164, 154, 124), bridge_slate=(104, 96, 74), bridge_cobble=(158, 160, 168), lacu_cobble=(142, 150, 156), lacu_slab=(198, 198, 180), lacu_block=(184, 184, 168), villa_slab=(196, 190, 178), villa_tile=(200, 194, 182), asphalt=(92, 95, 102), grass=(92, 158, 62), dirt_path=(206, 172, 110))
def drawn(name):
    s = DRAWN[name](); R = ramp(COLOUR.get(name) or mean(name)); k = dict(cave_wall=(.52, 1.22), cave_floor=(.80, 1.08), cave_top=(.82, 1.07), beach=(.6, 1.12), grass_path=(.7, 1.12), bridge_pave=(.5, 1.16), bridge_slate=(.5, 1.18), bridge_cobble=(.56, 1.16), lacu_cobble=(.62, 1.14), lacu_slab=(.62, 1.1), lacu_block=(.66, 1.1), villa_slab=(.66, 1.1), villa_tile=(.66, 1.1), asphalt=(.82, 1.16), tower_cobble=(.5, 1.14), tower_block=(.5, 1.1), grass=(.62, 1.45), plaster=(.55, 1.16), roof_tiles=(.45, 1.16), cliff_rock=(.56, 1.3), cliff_top=(.56, 1.25), dirt_path=(.5, 1.16), planks=(.42, 1.14), wood=(.5, 1.12), michi02b=(.62, 1.16), metal_painted=(.55, 1.12), carpet=(.7, 1.1), stone_wall=(.5, 1.2), c3_yuka=(.6, 1.25), c3bay_yuka1=(.6, 1.25), c3bay_yuka1_2=(.6, 1.25)).get(name); R = ramp(COLOUR.get(name) or mean(name), 7, *k) if k else R
    if name == 'cave_floor': R = np.outer(R.mean(1)/R[3].mean(), R[3])      # earth stays earth in its shade, no blue
    return R[np.clip(s.a, 0, 6)]
def joints(m):
    """Broken lines become whole, single specks go."""
    shut = lambda m, ax, k: ~wide(~wide(m, ax, k), ax, k)
    def wide(m, ax, k): return np.any([np.roll(m, q, ax) for q in range(-k, k + 1)], 0)
    def thin(m, ax, k): return wide(np.all([np.roll(m, q, ax) for q in range(-k, k + 1)], 0), ax, k)
    L = [thin(shut(m, ax, 4), ax, 5) for ax in (0, 1)]; near = sum(np.roll(m, (a, b), (0, 1)) for a in (-1, 0, 1) for b in (-1, 0, 1)); rest = m & (near >= 4)
    return L[0] | L[1] | rest
def reduced(name):
    """A painting's own pattern. Its joints come from the height picture, its areas get four tones each."""
    s = SETS[name]; im = Image.open(f'{HERE}/{name}.png').convert('RGB'); n = round(s['metres']*DENSE); a = np.asarray(im.resize((n*4, n*4), Image.BOX), float).reshape(n, 4, n, 4, 3).transpose(0, 2, 1, 3, 4).reshape(n, n, 16, 3); a = np.median(a, 2); g = a.mean(2)
    f = f'{HERE}/{name}_h.png'
    im = Image.fromarray(np.clip((a - a.mean((0, 1)))*1.25 + a.mean((0, 1)), 0, 255).astype('uint8')).quantize(9, Image.MEDIANCUT, dither=Image.NONE).convert('RGB'); out = np.asarray(im, float).copy()
    if os.path.exists(f):
        h = np.asarray(Image.open(f).convert('F').resize((n, n), Image.BOX), float); h = (h - h.min())/max(1e-6, np.ptp(h)); near = sum(np.roll(h, q, x) for q in (-2, 2) for x in (0, 1))/4; deep = near - h; m = joints(deep > max(.10, np.quantile(deep, .93))); lit = np.roll(m, 1, 0) & ~m; out[m] = a[m]*.55*np.array([.9, .95, 1.1]); out[lit] = np.clip(a[lit]*1.14, 0, 255)
    return out
# ---- plants: cut out, each in the colours of four seasons
def tones(*h): return np.array([[int(x[i:i+2], 16) for i in (0, 2, 4)] for x in h], float)
GREEN = dict(_=tones('0e3c3a', '17584a', '23794c', '37994c', '5cb84e', '92d45c', 'caee80'), _spring=tones('123c3c', '1c5c4c', '2c7e50', '46a256', '6cc05e', 'a0dc74', 'd6f29c'), _autumn=tones('4a1c20', '742a20', 'a04222', 'c86426', 'e48a30', 'f4b048', 'fcd880'), _winter=tones('123440', '1c4a52', '2a6460', '3c7c6c', '54947a', '7cb092', 'b0d0b4'))
def leafskirt():
    """One storey of a tree: four rows of leaves lying over each other, the lowest row ragged. 96 x 40, u goes round, top is the trunk."""
    w, h = 96, 40; a = np.full((h, w), -1); r = random.Random(5); a[:31] = 0
    L = ['...111...', '.1133441.', '113344551', '123445551', '123444541', '122344431', '.1233441.', '.1223341.', '..12231..', '..11221..', '...111...', '....1....']
    for k, (y, n, t) in enumerate(((27, 12, 0), (18, 12, 0), (9, 12, 0), (0, 12, 1))):      # from below to above, so the upper ones lie on top
        for i in range(n):
            x0 = round((i + (.5 if k % 2 else 0))*w/n) + r.choice((-1, 0, 0, 1)); y0 = y + r.choice((-1, 0, 0, 1, 2)); d = r.choice((-1, 0, 0, 0)) + t; flip = r.random() < .5
            for j, line in enumerate(L):
                for q, c in enumerate(line[::-1] if flip and j > 3 else line):
                    if c != '.' and 0 <= y0 + j < h: a[y0 + j, (x0 + q) % w] = max(0, min(6, int(c) + (d if c != '1' else min(0, d))))
    return a
def blades(w, h, many, seed, low=.5):
    """A bunch of grass seen from the front."""
    def f():
        a = np.full((h, w), -1); r = random.Random(seed)
        for i in range(many):
            x = w*(.5 + (r.random() - .5)*.62); lean = (x - w/2)/w*1.5 + r.uniform(-.25, .25); H = h*r.uniform(low, 1)*(1 - abs(x/w - .5)*.5); t = r.choice((3, 3, 4, 4)) if i > many*.45 else r.choice((2, 2, 3)); W = r.choice((2, 3))
            for j in range(int(H)):
                k = j/H; c = x + lean*h*.42*k*k; q = max(1, round(W*(1 - k**2.2))); b = int(round(c - q/2)); y = h - 1 - j
                for e in range(q):
                    if 0 <= b + e < w: a[y, b + e] = max(0, min(6, t + (1 if k > .6 else 0) - (2 if k < .2 else 0) + (1 if e == 0 and q > 1 else -1 if e == q - 1 and q > 1 else 0)))
        return a
    return f
def blossoms(seed, *petals):
    def f():
        a = blades(20, 20, 11, seed, .3)(); a[:9] = np.where(a[:9] >= 0, -1, -1); r = random.Random(seed)
        for i, (x, y) in enumerate(((3, 7), (9, 2), (14, 6), (7, 10))):
            for j in range(y + 3, 20): a[j, x + 1] = 1 if a[j, x + 1] < 0 else a[j, x + 1]
            for j, line in enumerate(('.b.', 'bcb', 'aba') if i % 2 else ('.bb.', 'bccb', 'bccb', '.aa.')):
                for q, c in enumerate(line):
                    if c != '.': a[y + j, x + q] = 10 + 'abc'.index(c) + 3*(i % len(petals))
        return a, petals
    return f
def frond():
    """A palm's leaf, its tip above: a light rib, leaflets that hang from it on both sides with gaps between."""
    w, h = 24, 48; a = np.full((h, w), -1); r = random.Random(9)
    for y in range(h):
        k = 1 - y/h; W = 11.5*math.sin(math.pi*min(1, .10 + k*.96))**.6
        for e in range(int(W) + 1):
            j = (y + e//2) % 5      # every leaflet: lit above, dark below, then a gap near its end
            if j == 4 and e > W*.35: continue
            for x in (11 - e, 12 + e): a[y, x] = (5, 4, 3, 2, 1)[j] - (1 if x > 11 else 0) + (1 if k > .7 and j < 2 else 0)
        a[y, 11] = 5 if k > .1 else 2
    return a
PLANTS = dict(palm_px=frond, leafskirt=leafskirt, kusa_px=blades(32, 24, 30, 3), kusa_px2=blades(32, 24, 26, 8), kusa_dark=blades(32, 32, 36, 5, .6), kusa_dark2=blades(32, 32, 32, 12, .6), tuft_px=blades(14, 9, 8, 4), bloom_a=blossoms(1, 'c85878 f79ab4 ffe48c', 'c8ccdc ffffff ffe48c'), bloom_b=blossoms(2, 'c8ccdc ffffff f8d048', 'd8a030 fce06c e89030'), bloom_c=blossoms(3, 'a02840 e8485c ffe48c', 'd07890 ffb8c8 fff0a0'), bloom_d=blossoms(4, '7a48a8 b878dc ffe48c', 'b8b0d8 f4ecff ffe48c'))
MEADOW = dict(_autumn=tones('6e3420', '96501f', 'c07a26', 'dc9c34', 'eebc48', 'f8d66c', 'fff0a8'), _winter=tones('24506a', '34687c', '4c8490', '68a0a2', '88b8b4', 'a8ccc4', 'c8e0d8'))
DARK = dict(_=tones('06202a', '0a3034', '10443e', '185844', '226c4a', '328252', '489a5c'), _autumn=tones('220c1c', '381424', '501e28', '6a2c2a', '843e2c', '9c5430', 'b46c36'), _winter=tones('081828', '0e2638', '163648', '204856', '2c5a64', '3c6e74', '508484'))
def plant(name):
    a = PLANTS[name](); a, petals = a if isinstance(a, tuple) else (a, ())
    for season, R in GREEN.items():
        grass = name not in ('leafskirt', 'palm_px'); dark = 'dark' in name; b = a.copy()
        if grass: R = DARK.get(season, DARK['_']) if dark else MEADOW.get(season, R)
        if grass and season == '_winter':      # snow lies on the blades
            R = np.vstack([R, tones('5f7fae', '9fb8da', 'dfeaf8')]); r = random.Random(3); y = np.arange(len(a))[:, None]/len(a); end = np.array([(.26 if dark else .36) + r.choice((-.12, -.06, 0, .06, .12)) for _ in range(a.shape[1])]); top = (a >= 0) & (y < end); b[top] = np.where(a >= 10, a, 9)[top]; b[(a >= 0) & (y >= end) & (y < end + .07) & (a < 10)] = 8
        R = np.vstack([R[:10], np.zeros((10 - len(R[:10]), 3)), *[tones(*p.split()) for p in petals]]); im = np.dstack([R[np.maximum(b, 0)], np.where(a >= 0, 255, 0)]); im[a < 0, :3] = R[1]; Image.fromarray(im.astype('uint8')).save(f'{HERE}/px/{name}{"" if season == "_" else season}.png')
if __name__ == '__main__':
    os.makedirs(HERE + '/px', exist_ok=True)
    for name in PLANTS:
        if not sys.argv[1:] or name in sys.argv[1:]: plant(name)
    for name, s in SETS.items():
        if sys.argv[1:] and name not in sys.argv[1:] or s.get('cutout') or '_ramp' in name or name == 'leaf_flat' or not os.path.exists(f'{HERE}/{name}.png') and name not in COLOUR: continue
        Image.fromarray(np.clip(drawn(name) if name in DRAWN else reduced(name), 0, 255).astype('uint8')).save(f'{HERE}/px/{name}.png')
