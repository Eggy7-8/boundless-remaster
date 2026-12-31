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
def lay(x, y, wide, tall, away=0., layers=5):
    """A cloud: billow before billow, each white at its scalloped rim and blue further down; the foot fades out."""
    m = tall*.35 + 1; c0, c1 = int((x - wide/2 - m)*PX), int((x + wide/2 + m)*PX); r0, r1 = max(0, int((50 - y - tall*1.25)*PY)), min(H, int((50 - y + tall*.12)*PY)); C = np.arange(c0, c1); X = C/PX; Y = 50 - np.arange(r0, r1)[:, None]/PY; at = np.ix_(range(r0, r1), C % W); shift = luck.uniform(-.16, .16)
    foot = np.clip((Y - y + tall*.08 + .02*tall*np.sin(X*5/tall))/(.26*tall), 0, 1)**1.4
    for k in range(layers):
        d = k/(layers - 1); edge = np.full(X.shape, -99.); high = tall*(1 - .72*d); reach = wide/2*(.50 + .50*d); n = max(4, round(2*reach/(tall*(.27 - .07*d)))); mid = shift*wide*(1 - d) + luck.uniform(-.05, .05)*wide
        for i in range(n):
            t = (i + luck.uniform(.2, .8))/n*2 - 1; r = tall*luck.uniform(.13, .29)*(1 - .25*d)*(1 - .45*abs(t)); h = high*(1 - abs(t)**2.8*.9)*luck.uniform(.80, 1.0); q = x + mid + t*reach
            for px, py, s in ((q, y + h - r, r), *((q + luck.uniform(-1, 1)*r, y + h - r*luck.uniform(.4, 1.1), r*luck.uniform(.35, .6)) for _ in range(4))): dx = X - px; on = np.abs(dx) < s; edge[on] = np.maximum(edge[on], py + np.sqrt(s*s - dx[on]**2))
        k9 = np.exp(-.5*(np.arange(-60, 61)/22.)**2); k9 /= k9.sum(); calm = np.convolve(np.pad(np.maximum(edge, y), 60, mode='edge'), k9, 'valid'); on = blur((Y < edge).astype(float), 1)*foot; side = np.clip((X - x)/wide + .5, 0, 1)      # the right is turned away from the sun
        s = np.clip(1.02 - ((.45*edge + .55*calm) - Y)/(tall*(.46 - .12*d)), 0, 1)**.9*(.80 + .20*np.clip((Y - y)/tall*1.6 + .25, 0, 1)) - .16*side; s = blur(s, 2)
        old = mask[at]*(1 - on); new = on + old; w = on/np.maximum(new, 1e-4); shade[at] = shade[at]*(1 - w) + s*w; far[at] = far[at]*(1 - w) + away*w; mask[at] = new
luck = random.Random(12); shade = np.zeros((H, W)); mask = np.zeros((H, W)); far = np.zeros((H, W))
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
