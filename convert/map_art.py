"""The maps of Unova and of the world, drawn as land seen from above and a little from the south: heights, trees, towns, sun and shadows.
unova() starts from the ROM's own map (coast, mountains, sand), world() from art/world/regions.png, the user's picture of all regions.
Both give RGBA; alpha 255 is land, below that it is water: the farther from the shore, the lower. M_Map (map_import.py) moves it."""
import math
import numpy as np
from PIL import Image, ImageDraw

LEAN = 0.8                                  # how much of a height shows
K = 8                                       # texels to one pixel of the ROM's map
PAD = (48, 40, 56, 40)                      # of the ROM's pixels, more land and sea around it: left, top, right, bottom
hexes = lambda s: np.array([[int(h[i:i+2], 16) for i in (0, 2, 4)] for h in s.split()], np.float32)
TREES = hexes('0f4a4c 0f6350 157a50 22934f 2fae52 58cc62')
GRASS = hexes('3f9058 4fa35c 62b565 7cc772')
MEADOW = hexes('6fbd68 86cd72 a0da80')
SAND = hexes('c79f62 d9b676 e7cb8d f3dfaa')
ROCK = hexes('46566a 5b6d80 74879a 93a4b1 b5c1c6')
DARK = hexes('3c3344 524558 6b5a66 85707a')
SNOW = hexes('b9d2e4 d6e7f1 f0f8fc')
CLIFF = hexes('5c4238 755545 8f6a50')
DEEP = hexes('74dbe0 4fc0dc 37a2d2 2b83c1 2468ab 1f5596')
ROADS = hexes('b98a4c f2cd84 ffe6a8')

def blur(a, r):
    r = int(round(r)); a = a.astype(np.float32)
    if r < 1: return a
    for _ in range(2):
        for ax in (0, 1):
            p = np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in (0, 1)], 'edge').cumsum(ax, dtype=np.float64); n = a.shape[ax]
            a = ((np.take(p, range(2*r + 1, n + 2*r + 1), ax) - np.take(p, range(n), ax)) / (2*r + 1)).astype(np.float32)
    return a
def grow(a, size): return np.asarray(Image.fromarray(a.astype(np.float32)).resize(size, Image.BICUBIC))
def noise(rng, shape, cell, turns=4):
    out = np.zeros(shape, np.float32); part = 1.0
    for _ in range(turns):
        if cell < 2: break
        g = rng.random((int(shape[0]/cell) + 3, int(shape[1]/cell) + 3), np.float32); big = grow(g, (int(g.shape[1]*cell), int(g.shape[0]*cell)))
        out += (big[:shape[0], :shape[1]] - 0.5)*part; part *= 0.5; cell /= 2
    return out                              # about -0.8 to 0.8
def step(a, tones): return tones[np.clip((a*len(tones)).astype(int), 0, len(tones) - 1)]

class Land:
    """land: where it is; hill: 0 to 1, how much of a mountain; the rest: what covers it. unit: texels a tree is wide, about"""
    def __init__(s, land, hill, sand, dark, snow, meadow, clear, unit, tall, seed=5):
        rng = s.rng = np.random.default_rng(seed); s.shape = land.shape; s.unit = unit; s.land = land; near = blur(land, unit*2.2); n = noise(rng, s.shape, unit*9)
        ridge = 1 - np.abs(noise(rng, s.shape, unit*11, 5))*2.6; free = np.clip(1 - clear*1.6, 0, 1); hill = np.clip(hill*1.15, 0, 1)**1.4*free
        s.h = np.where(land, unit*(0.25 + 1.0*np.clip(near*2 - 1, 0, 1)*np.where(sand > .5, 0.45, 1) + 0.5*(n + .4)), 0) + np.where(land, hill*tall*np.clip(0.42 + 0.62*ridge, 0.15, 1.1), 0)
        s.h = np.maximum(s.h, 0); m = 0.5 + 0.75*n
        c = step(m, GRASS); put = lambda where, tones, v=m: np.copyto(c, step(v, tones), where=where[..., None])
        put(meadow > .5, MEADOW); put(sand + 0.25*n > .5, SAND, 0.5 + 0.6*noise(rng, s.shape, unit*5) + 0.18*np.sin(np.add.outer(np.arange(s.shape[0])*1.0, np.arange(s.shape[1])*0.35)/unit*1.6 + n*7))
        s.bare = hill > .16; put(s.bare & (sand < .5), ROCK, 0.25 + 0.5*hill + 0.5*n); put(s.bare & (dark > .5), DARK, 0.3 + 0.4*hill + 0.5*n)
        put(land & (snow*1.1 + (s.h/tall - .55)*0.9*(dark < .5) + 0.25*n > .62) & (hill > .05) | land & (snow > .8), SNOW, 0.75 + 0.5*n)
        s.c = c; s.face = np.where(s.bare[..., None], c*0.72, step(0.5 + n, CLIFF)); s.face[sand > .5] = SAND[0]*0.85; s.sand = sand; s.snow = snow; s.dark = dark
        off = blur(land, unit*5); s.sea = np.clip(1 - off*2.1, 0, 1) + 0.10*n
    def trees(s, where, gap):
        u = s.unit; kinds = []
        for i in range(8):
            r = u*(0.42 + 0.03*(i % 4)); R = int(r + 1); y, x = np.mgrid[-R:R+1, -R:R+1].astype(np.float32); d = np.hypot(x, y)/r; tall = u*(1.35 + 0.12*(i % 3))
            tier = np.clip(3 - np.floor(d*3.4 + 0.25*np.sin(np.arctan2(y, x)*5 + i)), 0, 3); top = tall*(0.42 + 0.58*np.sqrt(np.clip(1 - d*d, 0, 1)))
            lit = tier + np.where(-x - 0.8*y > r*0.25, 1.1, 0) + np.where(x + 0.8*y > r*0.55, -1, 0); kinds.append((R, d <= 1, top, np.clip(lit + 0.9, 0, 5)))
        H, W = s.shape; ys, xs = np.mgrid[u:H - u:gap*0.82, u:W - u:gap]; ys = ys + s.rng.uniform(-.3, .3, ys.shape)*gap; xs = xs + (np.arange(xs.shape[0]) % 2)[:, None]*gap/2 + s.rng.uniform(-.3, .3, xs.shape)*gap
        tone = noise(s.rng, s.shape, u*14); ground = s.h.copy()
        for y, x in zip(ys.ravel().astype(int), xs.ravel().astype(int)):
            if not (u <= x < W - u and u <= y < H - u) or not where[y, x]: continue
            R, on, top, lit = kinds[s.rng.integers(8)]; box = np.s_[y-R:y+R+1, x-R:x+R+1]; z = ground[y, x] + top; over = on & (z > s.h[box])
            if s.snow[y, x] > .45 and s.rng.random() < s.snow[y, x]: ink = np.where((lit > 2.4)[..., None], SNOW[np.clip(lit - 2, 0, 2).astype(int)], TREES[np.clip(lit, 0, 5).astype(int)])
            else: ink = TREES[np.clip(lit + (0.8 if tone[y, x] > .22 else -0.5 if tone[y, x] < -.2 else 0), 0, 5).astype(int)]
            s.h[box][over] = z[over]; s.c[box][over] = ink[over]; s.face[box][over] = TREES[0] if s.snow[y, x] <= .45 else TREES[1]
    def block(s, x, y, w, d, tall, wall, roof, windows=True, base=None):      # x, y: the middle of its foot
        x0, y0 = int(x - w/2), int(y - d/2); box = np.s_[max(0, y0):y0 + int(d), max(0, x0):x0 + int(w)]
        if not s.h[box].size: return
        z = (np.median(s.h[box]) if base is None else base) + tall; s.h[box] = z; roof = np.array(roof, np.float32); s.c[box] = roof; s.c[box][:1] = roof*0.8 + 60; s.c[box][:, :1] = roof*0.8 + 60; s.c[box][-1:] = roof*0.8
        wall = np.array(wall, np.float32); s.face[box] = wall
        if windows: s.face[box][:, 1::3] = wall*0.55 + np.array([20, 40, 60])
    def cone(s, x, y, r, tall, tones, hollow=0):
        R = int(r + 1); yy, xx = np.mgrid[-R:R+1, -R:R+1]; d = np.hypot(xx, yy)/r; x, y = int(x), int(y); box = np.s_[y-R:y+R+1, x-R:x+R+1]; n = noise(s.rng, d.shape, r*0.5)
        z = tall*np.clip(1 - d, 0, 1)**0.85*(1 + 0.35*n); inside = d < hollow; z[inside] = tall*(1 - hollow)**0.85*0.72; over = (d < 1) & (z > s.h[box]); s.h[box][over] = z[over]; ink = step(0.75 - d*0.5 + n*0.6, tones); s.c[box][over] = ink[over]; s.face[box][over] = ink[over]*0.75
        if hollow: s.c[box][inside] = step(0.5 + n[inside], hexes('d8421f f67a24 ffc24a'))
    def draw(s):
        H, W = s.shape; h = s.h; gy, gx = np.gradient(blur(h, 1)); light = 1 + np.clip((gx*0.75 + gy*0.55)*0.55, -.38, .26); light = np.round(light*9)/9
        shade = np.zeros(s.shape, bool); far = int(max(8, min(70, h.max()/0.8)))
        for i in range(1, far, 1 if far < 40 else 2):
            dy = int(i*0.55); shade[dy:, i:] |= h[:H - dy, :W - i] > h[dy:, i:] + 0.85*i + 0.6
        low = np.clip((blur(h, s.unit*1.5) - h)/s.unit*0.22, 0, .28); cool = np.array([0.56, 0.66, 0.80], np.float32); top = s.c*(light - low)[..., None]*np.where(shade[..., None], cool, 1)
        face = s.face*np.where(shade[..., None], cool, 0.92); water = step(s.sea, DEEP)*np.where(shade[..., None], 0.72, 1); wet = np.clip(1 - s.sea, 0, 1)*200
        out = np.zeros((H, W, 4), np.float32); seen = np.full(W, H); cols = np.arange(W)
        for y in range(H - 1, -1, -1):
            to = np.clip(np.round(y - h[y]*LEAN).astype(int), 0, H); tall = seen - to
            if (most := tall.max()) <= 0: continue
            wetrow = ~s.land[y] & (h[y] <= 0); a = np.where(wetrow, wet[y], 255); t = np.where(wetrow[:, None], water[y], top[y])
            for k in range(most):
                on = cols[tall > k]; r = to[on] + k; ink = t[on] if k == 0 else np.where((wetrow | (tall < 4))[on, None], t[on], face[y, on]*(1.0 if (k//3) % 2 else 0.88)); out[r, on, :3] = ink; out[r, on, 3] = a[on]
            seen = np.minimum(seen, to)
        return np.clip(out, 0, 255)

def chaikin(p, turns=3):
    for _ in range(turns):
        q = [p[0]]
        for a, b in zip(p, p[1:]): q += [(a[0]*.8 + b[0]*.2, a[1]*.8 + b[1]*.2), (a[0]*.2 + b[0]*.8, a[1]*.2 + b[1]*.8)]
        p = q + [p[-1]]
    return p

WAYS = [[(14,153),(14,134),(33,127)], [(33,127),(69,127)], [(33,127),(41,118)], [(74,43),(100,41),(108,41),(132,43)], [(132,43),(157,41),(165,41),(190,43)], [(190,43),(224,67)], [(224,67),(190,91)], [(190,91),(165,89),(153,89),(132,91)], [(132,91),(110,89),(98,89),(74,91)],
        [(74,91),(40,67)], [(40,67),(74,43)], [(132,43),(132,26),(154,26)], [(170,15),(184,16),(195,18),(196,34),(208,36),(235,36)], [(235,36),(235,54),(224,67)], [(187,67),(224,67)], [(132,91),(132,130)], [(115,104),(132,104)], [(132,130),(150,125),(172,118),(203,118)],
        [(203,118),(228,118)], [(228,118),(232,138),(232,158)], [(64,115),(69,127)], [(74,91),(77,103)], [(190,43),(208,36)], [(66,31),(74,43)], [(54,50),(57,55)], [(7,30),(40,67)]]
UNDER = [[(74,55),(72,77),(74,91)], [(77,103),(105,118),(132,130)], [(235,36),(251,40),(251,66),(224,67)], [(232,158),(204,159)]]     # tunnels, and ways over the water
SPANS = [((97,89),(111,89),'d6dde2'), ((152,89),(166,89),'f4f7fa'), ((98,41),(112,41),'8d9aa6'), ((155,41),(168,41),'a9744a'), ((150,125),(186,118),'e2503f')]     # bridges

def unova(land_picture, places):
    """land_picture: the ROM's map without its roads. -> picture, and for each place how many of the ROM's pixels its ground stands higher on it"""
    p = np.asarray(land_picture.convert('RGB'), np.float32); r, g, b = p[..., 0], p[..., 1], p[..., 2]; L, T, R, B = PAD; h0, w0 = r.shape; size = ((w0 + L + R)*K, (h0 + T + B)*K)
    sea = (b - r > 62) & (b > g + 14); sea[69:73, 95:106] |= True; sea[69:73, 161:171] |= True; sea[69:73, :95] &= False         # its two black bridges
    castle = np.zeros_like(sea); castle[122:166, 109:167] = True; town = castle & ~sea; bright = r + g + b
    sand = (r > g + 6) & (g > b + 14) & (r > 118) & ~town; rock = ~sea & ~sand & ~town & (g < np.maximum(r, b) + 7) & (bright > 105); rock[:32, 150:190] = False; meadow = (g > 138) & (g > r + 14) & (g > b + 14) & ~sea
    rock[56:80, 116:149] = False; rock = blur(rock, 1) > .55                                    # not the brown rims of the coasts
    v, u = np.mgrid[0:h0, 0:w0]; dark = np.hypot((u - 170)/16, (v - 13)/14) < 1
    def up(m, soft=1.0, more=None):          # more: what lies past the picture's edges, else nothing
        a = np.pad(m.astype(np.float32), ((T, B), (L, R)), 'edge' if more else 'constant')
        if more: more(a)
        return blur(grow(a, size), soft*K)
    def ends(a):                             # the land is a peninsula, as on the map of the world: sea to the west, east and south
        v, u = np.mgrid[0:a.shape[0], 0:a.shape[1]]; way = lambda t: 4.5*np.sin(t/11) + 2.5*np.sin(t/4.7 + 1); down = np.clip((v - T - h0 + 45)/45, 0, 2)
        a[u < 14 + way(v) + 14*down**2] = 1; a[u > L + w0 + 6 + way(v + 9) - 18*np.clip(1 - v/T, 0, 1)] = 1; a[(v > T + h0 + 11 + 0.8*way(u) - 0.25*np.abs(u - L + 4)) & (u < L + 40)] = 1; a[T + h0 + 2:, L + 40:] = 1
    rng = np.random.default_rng(3); shape = size[::-1]; rag = noise(rng, shape, 60, 5)
    wetness = up(sea, 0.55, ends); land = wetness + 0.16*rag < 0.5; at = lambda x, y: ((x + 0.5 + L)*K, (y + 0.5 + T)*K)
    hill = np.clip(up(rock, 1.6)*1.5 - 0.12, 0, 1); hill = np.maximum(hill, up(dark, 3)*0.75); yy, xx = np.mgrid[0:shape[0], 0:shape[1]]; X, Y = xx/K - L, yy/K - T
    snow = np.clip(1 - np.hypot((X - 68)/30, (Y - 36)/17), 0, 1)*2.2; snow = np.clip(snow, 0, 1)
    lines = Image.new('L', size); wide = Image.new('L', size); d1, d2 = ImageDraw.Draw(lines), ImageDraw.Draw(wide)
    for w in WAYS:
        q = [at(*v) for v in chaikin(w)]; d2.line(q, 255, int(3.4*K), 'curve')
    towns = [(v[0], v[1], v[8]) for v in places if v[8].endswith(('Town', 'City')) or 'League' in v[8]]
    for x, y, name in towns: cx, cy = at(x, y); q = (6.5 if name != 'Castelia City' else 9)*K; d2.ellipse((cx - q, cy - q*.85, cx + q, cy + q*.85), 255)
    clear = blur(np.asarray(wide, np.float32)/255, 0.5*K); citybox = up(town, 0.5)
    s = Land(land, hill*(citybox < .3), up(sand, 0.8), up(dark, 2), snow, up(meadow, 1.0), clear, K, 11*K)
    s.cone(*at(206, 75), 11*K, 13*K, DARK, 0.26)                                                                           # Reversal Mountain
    paved = land & (citybox > .45); s.c[paved] = step(0.5 + rag[paved], hexes('a9b0b3 bcc3c4 cdd2d1')); s.h[paved] = K*1.2; s.face[paved] = (110, 116, 124)
    # roads: on the ground, with a darker edge
    for w in WAYS:
        q = [at(*v) for v in chaikin(w)]; d1.line(q, 120, int(1.5*K), 'curve')
    for w in WAYS:
        q = [at(*v) for v in chaikin(w)]; d1.line(q, 255, int(0.95*K), 'curve')
    road = np.asarray(lines); on = (road > 60) & land; flat = blur(s.h, K); s.h[on] = flat[on]; s.c[on] = np.where((road[on] > 200)[:, None], step(0.6 + 0.5*rag[on], ROADS[1:]), ROADS[0]); s.face[on] = ROADS[0]
    free = land & (clear < .35) & (citybox < .2) & ~on; dense = noise(rng, shape, 110, 3); s.trees(free & (s.sand < .4) & ~((hill > .22) & (s.bare)) & (dense > np.where(up(meadow, 1) > .5, .28, -.24)), K*0.98)
    homes = np.random.default_rng(11); lift = lambda x, y: s.h[int((y + .5 + T)*K), int((x + .5 + L)*K)]
    ground = [round(float(lift(v[0], v[1]))*LEAN/K, 2) for v in places]
    def city(name, reach, count, tall, walls, roofs, big=(0.9, 1.6)):
        x, y = next((x, y) for x, y, n in towns if n.startswith(name)); spots = []
        for _ in range(count*30):
            a, q = homes.uniform(0, 2*math.pi), homes.uniform(.35, 1); u, v = x + math.cos(a)*reach*q, y + math.sin(a)*reach*.8*q
            cx, cy = at(u, v); w = homes.uniform(*big)*K
            if road[int(cy) - 4:int(cy) + 5, int(cx) - 5:int(cx) + 6].any() or not land[int(cy + w/2), int(cx)] or any(abs(cx - e) < (w + f)/2 + 3 and abs(cy - k) < (w + f)*.42 + 4 for e, k, f in spots): continue
            spots.append((cx, cy, w)); 
            if len(spots) >= count: break
        for cx, cy, w in sorted(spots, key=lambda v: v[1]): i = homes.integers(len(roofs.split())); s.block(cx, cy, w, w*.8, homes.uniform(*tall)*K, hexes(walls)[homes.integers(len(walls.split()))], hexes(roofs)[i])
    cream, stone = 'f0e4cc e2d6c4', 'c3ccd4 aab6c2'
    for name, *v in (('Aspertia', 6, 11, (.8, 1.7), cream, '4f8fc4 3b74a8 d9803c'), ('Floccesy', 5.5, 8, (.7, 1.2), cream, 'b5553f cf7a45'), ('Virbank', 6, 11, (.9, 2), 'b9a9b5 d3c8c4', '7a5a9a 5c4a86 9a6fae'), ('Nimbasa', 7, 14, (1, 3), 'f6e6ee e8e4f4', 'e65c8c f2b63c 58b8d8 8f6fd0'),
                     ('Driftveil', 6, 11, (.8, 1.8), 'e6d3b0 d6bf98', 'c2703e a85a34 d99a50'), ('Mistralton', 6, 8, (.7, 1.3), cream, '6fae7c 4f8f9c d8c06a'), ('Icirrus', 5.5, 9, (.7, 1.3), cream, 'eef6fb d4e6f0 5f86a6'), ('Opelucid', 6.5, 14, (1, 2.8), stone, '5a6f8e 6d86a4 8a6f5c'), ('Lacunosa', 5.5, 9, (.7, 1.3), cream, 'b0563c 8f4636'),
                     ('Undella', 5.5, 9, (.7, 1.3), 'ffffff eef4f6', '3fa9c9 f0f4f4 2f86b4'), ('Black City', 6.5, 16, (3, 7.5), '39404e 2c3240', '555f72 434c5e 6a7488'), ('Lentimas', 4.5, 7, (.6, 1), 'd8a878 c89060', 'b8683c a4522e'), ('Humilau', 4.5, 7, (.7, 1), 'e8cf9a d8b87c', 'c89a50 b07f3c'),
                     ('Nuvema', 5, 7, (.7, 1.2), cream, '5f94c8 c65a48'), ('Accumula', 5, 8, (.7, 1.3), cream, 'd8843f c4603c'), ('Striaton', 6, 10, (.8, 1.7), cream, '58a078 3f8468 c8a04c'), ('Nacrene', 5.5, 9, (.8, 1.5), 'd9c2a8 b98a6c', '9c5a44 7c4a3c 5f7f92'), ('Anville', 4.5, 6, (.6, 1), cream, '8a6a50 a87c50')): city(name, *v)
    # Castelia: blocks of towers, higher in the middle, and its piers
    for y in np.arange(124, 151, 3.4):
        for x in np.arange(112, 164, 2.9):
            cx, cy = at(x + homes.uniform(-.35, .35), y + homes.uniform(-.5, .5))
            if homes.random() < .14: continue
            if not paved[int(cy) - 8:int(cy) + 12, int(cx) - 10:int(cx) + 11].all() or road[int(cy) - 9:int(cy) + 10, int(cx) - 10:int(cx) + 11].any() or math.hypot(x - 132, y - 130) < 5: continue
            tall = homes.uniform(.9, 2.6) + 6.5*max(0, 1 - math.hypot(x - 137, (y - 138)*1.2)/19)*homes.uniform(.35, 1.4); i = homes.integers(4); s.block(cx, cy, homes.uniform(1.7, 2.2)*K, 1.7*K, tall*K, hexes('8fa6ba a9bccb 7489a0 c4c9cc')[i], hexes('b9cbd8 d3dee4 9fb4c6 e6e4da')[i])
    s.cone(*at(66, 31), 5*K, 2*K, SNOW); X0, Y0 = at(66, 31)
    for i in range(5): s.block(X0, Y0, (3.4 - .5*i)*K, (2.8 - .4*i)*K, 2.4*K if i == 0 else 1.9*K, (150, 160, 172), (206, 218, 228))                                                   # Dragonspiral Tower
    X0, Y0 = at(54, 50)
    for i in range(4): s.block(X0, Y0, (2.4 - .4*i)*K, (2 - .3*i)*K, 1.7*K, (196, 176, 206), (122, 96, 156))                                                                        # Celestial Tower
    X0, Y0 = at(170, 10); s.block(X0, Y0, 11*K, 5*K, 2*K, (190, 184, 172), (222, 216, 200))
    for dx in (-4.6, 4.6, -2.3, 2.3, 0): s.block(X0 + dx*K, Y0, 1.7*K, 1.7*K, (3 if abs(dx) > 4 else 4.6 if dx else 7)*K, (204, 198, 186), (236, 198, 92))                                # the League
    X0, Y0 = at(74, 145); s.block(X0, Y0, 1.1*K, 1.1*K, 5*K, (244, 244, 240), (222, 80, 60), False)                                                                                     # Liberty Garden's lighthouse
    X0, Y0 = at(99, 157); s.block(X0, Y0, 2.0*K, 1.7*K, 8*K, (150, 196, 216), (222, 240, 246))                                                                                         # Unity Tower
    X0, Y0 = at(132, 68); d = np.hypot((xx - X0)/K, (yy - Y0)/K*1.35); ring = (d > 9) & (d < 11.5); s.h[ring] = 1.5*K; s.c[ring] = (214, 196, 152); s.face[ring] = (150, 128, 92); s.h[d <= 9] = K; s.c[d <= 9] = step(0.6 + rag[d <= 9], MEADOW); s.cone(X0, Y0, 4*K, 5*K, TREES[2:])      # the Entralink and its tree
    out = s.draw(); ways = Image.fromarray(out.astype(np.uint8)); d = ImageDraw.Draw(ways); up1 = 1.1*K
    sc = lambda x, y, z=up1: (at(x, y)[0], at(x, y)[1] - z)
    for a, b, ink in SPANS:                                                                                               # after the drawing: one sees the water under them
        c = tuple(hexes(ink)[0].astype(int)) + (255,); low = tuple(int(v*.55) for v in c[:3]) + (255,); a0, b0 = at(*a), at(*b); sh = [(a0[0] + 5, a0[1] + 4), (b0[0] + 5, b0[1] + 4)]
        long = math.dist(a, b); n = max(2, int(long/3)); lift2 = 1.1*K + 3
        under = Image.new('L', size); ImageDraw.Draw(under).line(sh, 255, 9); px = np.asarray(ways).copy(); hit = (np.asarray(under) > 0) & (px[..., 3] < 250); px[hit, :3] = px[hit, :3]*0.62; ways = Image.fromarray(px); d = ImageDraw.Draw(ways)
        for i in range(n + 1): t = i/n; q = sc(a[0] + (b[0] - a[0])*t, a[1] + (b[1] - a[1])*t, 0); d.rectangle((q[0] - 2, q[1] - lift2, q[0] + 2, q[1] + 2), fill=low)
        A, Z = sc(*a, lift2), sc(*b, lift2); d.line([(A[0], A[1] + 6), (Z[0], Z[1] + 6)], low, 5); d.line([A, Z], c, 10); d.line([A, Z], (255, 230, 168, 255), 5)
        if long > 20 or ink == 'f4f7fa':
            tops = [.2, .4, .6, .8] if long > 20 else [.25, .75]; hgt = 4.2*K if long > 20 else 2.6*K; pts = [A]
            for t in tops:
                q = (A[0] + (Z[0] - A[0])*t, A[1] + (Z[1] - A[1])*t); d.rectangle((q[0] - 3, q[1] - hgt, q[0] + 2, q[1] + 10), fill=c); d.rectangle((q[0] + 1, q[1] - hgt, q[0] + 2, q[1] + 10), fill=low); pts.append((q[0], q[1] - hgt + 2))
            pts.append(Z)
            for u, v in zip(pts, pts[1:]):
                sag = [(u[0] + (v[0] - u[0])*t, u[1] + (v[1] - u[1])*t + math.sin(t*math.pi)*hgt*.45*(u != A and v != Z)) for t in np.linspace(0, 1, 9)]; d.line(sag, c, 2)
    for w in UNDER:                                                                                                       # dashes: under the ground or over the water
        q = chaikin(w); gone = 0.0
        for a, b in zip(q, q[1:]):
            n = max(1, int(math.dist(a, b)*4))
            for i in range(n):
                gone += math.dist(a, b)/n
                if gone % 2.4 < 1.25: v = sc(a[0] + (b[0] - a[0])*i/n, a[1] + (b[1] - a[1])*i/n, up1); d.ellipse((v[0] - 3, v[1] - 2, v[0] + 3, v[1] + 3), (72, 60, 50, 255)); d.ellipse((v[0] - 3, v[1] - 3, v[0] + 2, v[1] + 1), (255, 226, 150, 255))
    return ways, ground

# ---- the world ----
Z = 2                                       # texels to a pixel of the user's picture
OURS = [(299,628),(330,634),(396,622),(455,622),(500,634),(520,650),(532,690),(540,730),(520,770),(530,800),(522,835),(400,845),(300,850),(296,740)]      # around Unova

KEPT = [OURS,                               # the main games' regions with their islands, and Orre; every other land on the picture is taken away
    [(60,140),(255,140),(285,215),(250,260),(248,470),(235,625),(110,625),(60,420)], [(252,276),(331,276),(331,352),(252,352)],                                              # Galar and Crown Tundra, Isle of Armor
    [(238,470),(255,420),(350,335),(480,335),(515,415),(548,452),(528,520),(515,565),(535,630),(300,634),(302,560)], [(108,668),(283,668),(280,832),(108,832)],             # Kalos, Paldea
    [(598,760),(622,700),(690,662),(748,622),(800,655),(826,705),(806,770),(812,840),(770,893),(700,890),(640,862),(606,812)],                                               # Orre
    [(596,884),(700,884),(790,915),(858,915),(868,1012),(596,1016)], [(862,905),(905,876),(985,872),(1060,858),(1130,868),(1180,850),(1212,880),(1206,1012),(870,1030)],       # Hoenn, Johto and Kanto
    [(1138,385),(1385,385),(1385,480),(1330,560),(1262,606),(1215,596),(1138,570)], [(526,1040),(720,1040),(825,1160),(825,1262),(526,1262)],                                 # Sinnoh, Alola
    [(1074,1034),(1204,1034),(1204,1206),(1074,1206)], [(168,856),(275,880),(280,1034),(215,1034),(168,925)]]                                                                 # the Sevii Islands, Faraway Island

def world(picture):
    p = np.asarray(picture.convert('RGB')).astype(int); r, g, b = p[..., 0], p[..., 1], p[..., 2]; H, W = r.shape
    tone = lambda *c: np.any([np.abs(p - np.array([int(v[i:i+2], 16) for i in (0, 2, 4)])).max(-1) <= 5 for v in c], 0)
    sea = tone('27a8c2', '36c2d4', 'cdb55e', '20cdff', '97f7f7', '86e5ee') | (r > 235) & (g > 160) & (g < 0xbc) & (b > 0x56) & (b < 0x72)        # the last ones: routes over the water
    green = tone('7ec23d', '7dc23d', '97d455', '96d454', '4d8605', '65a827', '64a726', '869719', 'f7b945', 'f7b94d', 'f7b13d', 'f7a836', 'f39f12', 'db8d0b'); brown = tone('cbb93d', 'e0ba43', 'd7af38', 'cbb83d'); sand = tone('f3d605', 'f9e65b', 'f7c26d', 'f9c971', 'f9cc91'); white = tone('ffffff', 'ebebeb')
    kind = np.select([sea, green, brown, sand, white], [1, 2, 3, 4, 5], 0); kind[p.max(-1) < 60] = 0
    kind[374:436, 148:202] = 2              # a sign on Galar
    # letters, towns and lines: whatever is known around them
    alone = blur((kind == 5).astype(np.float32), 2) < .3; kind[(kind == 5) & alone] = 0
    while (kind == 0).any():
        best = np.zeros_like(kind); most = np.zeros(kind.shape, np.float32); q = np.pad(kind, 1, 'edge')
        for k in range(1, 6):
            m = (q == k).astype(np.float32); n = sum(m[1 + y:H + 1 + y, 1 + x:W + 1 + x] for y in (-1, 0, 1) for x in (-1, 0, 1)); best = np.where(n > most, k, best); most = np.maximum(most, n)
        kind = np.where(kind == 0, best, kind)
    keep = Image.new('L', (W, H)); d = ImageDraw.Draw(keep); warp = np.random.default_rng(4)
    for k in KEPT: d.polygon(k, 255)
    v, u = np.mgrid[0:H, 0:W]; keep = np.asarray(keep)[np.clip(v + noise(warp, (H, W), 44)*16, 0, H - 1).astype(int), np.clip(u + noise(warp, (H, W), 44)*16, 0, W - 1).astype(int)] > 0; kind[~keep] = 1       # cut along a coast, not a ruler
    size = (W*Z, H*Z); up = lambda m, soft=1.2: blur(grow(m.astype(np.float32), size), soft*Z); rng = np.random.default_rng(8); shape = size[::-1]; rag = noise(rng, shape, 26, 4)
    land = up(kind != 1, .8) + 0.10*rag > .5; snow = up(kind == 5, 2); brown = up(kind == 3, 3); sand = up(kind == 4, 2); far = noise(rng, shape, 170, 5)
    inner = np.clip(up(kind != 1, 9)*2 - 1.1, 0, 1); hill = np.clip(snow*0.8 + brown*np.clip(far*2.4 + .35, 0, 1) + np.clip(far*3 - 1.0, 0, .8)*(sand < .3), 0, 1)*inner
    s = Land(land, hill, sand, np.zeros(shape, np.float32), snow, np.clip(noise(rng, shape, 90)*2, 0, 1), np.zeros(shape, np.float32), 5, 34)
    s.trees(land & (sand < .35) & (snow < .5) & (hill < .2) & (noise(rng, shape, 60, 3) > np.where(brown > .5, .12, -.2)), 4.6); out = s.draw()
    m = Image.new('L', size); ImageDraw.Draw(m).polygon([(x*Z, y*Z) for x, y in OURS], 255); ours = blur(np.asarray(m, np.float32)/255, 3) + 0.25*rag > .5
    wet = out[..., 3] < 250; grey = (out[..., :3] @ np.array([.3, .59, .11], np.float32))[..., None]/255; locked = np.array([32, 40, 49]) + grey*np.array([118, 131, 142])          # shortcut: only Unova is lit, in the picture itself; a mask for each region when a second one can be played
    near = blur(np.asarray(m, np.float32)/255, 60)[..., None]; dim = out[..., :3]*np.array([.42, .5, .56]) ; out[..., :3] = np.where(wet[..., None], dim*(1 - near) + out[..., :3]*near, np.where(ours[..., None], out[..., :3], locked))
    for edge in (np.s_[:4], np.s_[-4:], np.s_[:, :4], np.s_[:, -4:]): out[edge] = (*DEEP[-1]*np.array([.42, .5, .56]), 0)      # what a wide screen shows beside the map
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
