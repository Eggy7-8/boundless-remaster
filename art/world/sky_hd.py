"""The battles' painted sky, in the old one's layout (clouds stand low, blue on top, goes on sideways without a seam), for every hour and weather: art/world/sky/clearing_*.png.
  python -X utf8 art/world/sky_hd.py"""
import math, random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent.parent; OUT = HERE / 'sky'; OUT.mkdir(exist_ok=True); W, H = 2048, 1024      # 160 x 50 m in the battle
src = (ROOT / 'convert/clearing.py').read_text('utf8'); space = {}; exec(src[src.index('DAY ='):src.index('def sky(')], space)      # the hours' colours are the old sky's own
X, Y = np.meshgrid(np.arange(W)*160/W, 50 - np.arange(H)*50/H)      # metres: x along, y up from the picture's foot
PX = W/160; PY = H/50
def blur(a, r):
    k = np.exp(-.5*(np.arange(-3*r, 3*r + 1)/r)**2); k /= k.sum(); m = 3*r
    for ax in (0, 1): p = np.pad(a, [(m, m) if i == ax else (0, 0) for i in (0, 1)], mode='edge'); a = sum(w*np.take(p, range(i, i + a.shape[ax]), ax) for i, w in enumerate(k))
    return a
def cloud(luck, x, y, wide, tall):
    """A heap of round puffs, flat below, lit from the upper left; painted in a window of its own: (rows, columns, light, where it is)."""
    puffs = []; n = max(3, round(wide/tall*1.5))
    for i in range(n):      # big heads side by side, the highest near the middle
        t = (i + .5)/n*2 - 1 + luck.uniform(-.12, .12); top = tall*(1 - .72*abs(t)**1.5)*luck.uniform(.78, 1.05); r = top*luck.uniform(.36, .46); puffs += [(x + t*wide*.40, y + top - r, r), (x + t*wide*.42 + luck.uniform(-.3, .3)*r, y + r*.55, r*luck.uniform(.95, 1.2))]
    for times, lo, hi in ((7, .34, .55), (3, .30, .5)):      # smaller ones all over their rims, and on those again
        for px, py, r in list(puffs):
            for _ in range(times): a = luck.uniform(-.35, 3.5); puffs.append((px + math.cos(a)*r*.80, max(y + .1*tall, py + math.sin(a)*r*.80), r*luck.uniform(lo, hi)))
    x0, x1 = (f(p[0] + s*p[2] for p in puffs) for f, s in ((min, -1), (max, 1))); top = max(p[1] + p[2] for p in puffs); c0, c1 = int(x0*PX) - 8, int(x1*PX) + 8; r0, r1 = max(0, int((50 - top)*PY) - 8), min(H, int((50 - y)*PY) + 40); C = np.arange(c0, c1); X = C/PX; Y = 50 - np.arange(r0, r1)/PY
    Z = np.full((r1 - r0, c1 - c0), -1e3); L = np.zeros(Z.shape)
    for px, py, r in puffs:
        i0, i1 = np.searchsorted(-Y, (-py - r, -py + r)); j0, j1 = np.searchsorted(X, (px - r, px + r))
        if i1 <= i0 or j1 <= j0: continue
        dx = X[None, j0:j1] - px; dy = Y[i0:i1, None] - py; q = dx*dx + dy*dy; z = np.sqrt(np.maximum(0, r*r - q)); s = (slice(i0, i1), slice(j0, j1)); front = (q < r*r) & (z + r*.25 > Z[s]); Z[s] = np.where(front, z + r*.25, Z[s]); L[s] = np.where(front, .5 + .5*(-.50*dx + .74*dy + .45*z)/r*.55 - .02, L[s])
    on = ((Z > -999) & True).astype(float)*np.clip((Y[:, None] - y + .10*tall)/(.30*tall), 0, 1)**1.5; up = np.clip((Y[:, None] - y)/tall, 0, 1); return slice(r0, r1), C % W, np.clip(.58*L + .62*up**.6, 0, 1), on
luck = random.Random(12); shade = np.zeros((H, W)); mask = np.zeros((H, W)); far = np.zeros((H, W))
def lay(x, y, wide, tall, away=0.):
    R, C, L, on = cloud(luck, x, y, wide, tall); on = blur(on, 2 if tall > 3 else 1); s = blur(L, 3); s = blur(.55*s + .45*(np.floor(s*5 + .5)/5), 2); at = np.ix_(range(R.start, R.stop), C)      # broad strokes of the brush, softened
    shade[at] = shade[at]*(1 - on) + s*on; far[at] = far[at]*(1 - on) + away*on; mask[at] = np.maximum(mask[at], on)
for i in range(13): lay(i*12.3 + luck.uniform(-4, 4), 6.6 + luck.uniform(-.4, .6), luck.uniform(12, 22), luck.uniform(1.6, 3.6), .66)      # the bank over the horizon
for x, y, w, t in ((16, 8.4, 36, 12), (49, 9.8, 20, 5.5), (79, 8.2, 44, 14.5), (112, 10.5, 18, 5), (136, 8.6, 32, 10)): lay(x, y, w, t, .08)
for x, y, w, t in ((36, 29, 17, 3.4), (100, 33, 21, 4), (128, 27.5, 12, 2.4), (62, 37, 11, 2), (152, 36, 16, 3)): lay(x, y, w, t, .22)
wisp = np.clip(sum(np.sin(X*2*math.pi*k/160*a + Y*b + c)*d for k, a, b, c, d in ((3, 1, .55, 0, .5), (5, 1, -.8, 2, .35), (11, 1, 1.9, 1, .22), (17, 1, -3.1, 4, .16))) - .35, 0, 1)*np.clip((Y - 24)/14, 0, 1)*.16
rgb = lambda t: np.array([tuple(bytes.fromhex(c)) for c in t.split()], float)
def paint(pal, name, stars=False):
    P = rgb(pal); t = np.clip((46 - Y)/42, 0, 1)*7; i = np.minimum(6, t.astype(int)); f = (t - i)[..., None]; air = P[:8][i]*(1 - f) + P[:8][i + 1]*f; C = P[8:]
    if stars:
        l = random.Random(5)
        for _ in range(420):
            x, y, r, b = l.randrange(W), int(l.random()**1.4*H*.75), l.choice((1, 1, 1, 2)), l.uniform(.35, 1); yy, xx = np.ogrid[-3:4, -3:4]; g = np.exp(-(xx*xx + yy*yy*4)/(r*r))*b
            for a in range(7):
                for c in range(7): air[min(H - 1, max(0, y + a - 3)), (x + c - 3) % W] += (np.array((230, 238, 255)) - air[min(H - 1, max(0, y + a - 3)), (x + c - 3) % W])*g[a, c]
    air = air*(1 - wisp[..., None]) + C[3]*wisp[..., None]; s = np.clip((shade - .16)/.72, 0, 1)*4; i = np.minimum(3, s.astype(int)); f = (s - i)[..., None]; c = C[i]*(1 - f) + C[i + 1]*f; c = c*(1 - far[..., None]) + air*far[..., None]*.6 + C[3]*far[..., None]*.4; im = air*(1 - mask[..., None]) + c*mask[..., None]
    rng = np.random.default_rng(1); Image.fromarray(np.clip(im + rng.uniform(-.5, .5, im.shape), 0, 255).round().astype('uint8')).save(OUT / f'clearing_{name}.png')
jobs = [(space['DAY'], 'sky'), *((p, k, k == 'night') for k, p in space['HOURS'].items()), *((p, f'{w}_{k}') for w, by in space['OVERCAST'].items() for k, p in by.items())]
with ThreadPoolExecutor(3) as pool: list(pool.map(lambda a: paint(*a), jobs))
s = Image.new('RGB', (2048, 1024))
for i, n in enumerate(('sky', 'dusk', 'night', 'rain_sky')): s.paste(Image.open(OUT / f'clearing_{n}.png').resize((1024, 512)), (i % 2*1024, i//2*512))
s.save(ROOT / 'pictures/draft/bs_sky_new.png')
