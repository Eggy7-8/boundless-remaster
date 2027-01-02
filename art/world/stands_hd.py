"""The ground under a Pokemon in battle, painted smooth (512 x 512, same names, same reach as extracted/mons/stand*.png): art/world/stands/.   python -X utf8 art/world/stands_hd.py"""
from pathlib import Path
import numpy as np
from PIL import Image
OUT = Path(__file__).resolve().parent/'stands'; OUT.mkdir(exist_ok=True); N = 512; Y, X = np.mgrid[0:N, 0:N]; u, v = (X + .5)/N*2 - 1, (Y + .5)/N*2 - 1; A = np.arctan2(v, u); R = np.hypot(u, v)
hexed = lambda h: np.array(tuple(bytes.fromhex(h)), float)
def soft(seed, cells):
    g = np.random.default_rng(seed).uniform(-1, 1, (cells, cells)); return np.asarray(Image.fromarray(g.astype('f4')).resize((N, N), Image.BICUBIC), float)
def step(a, b, x): t = np.clip((x - a)/(b - a), 0, 1); return t*t*(3 - 2*t)
def stand(name, inner, mid, rim, edge, wavy=.03, seed=1, stones=0, ring=False):
    r = R + sum(np.sin(k*A + s)*wavy/k**.6 for k, s in ((3, seed), (5, seed*2.1), (8, seed*3.7), (13, seed*1.3))); n = .6*soft(seed, 7) + .4*soft(seed + 9, 17); c = hexed(inner) + (hexed(mid) - hexed(inner))*step(.25, .70, r + .12*n)[..., None]; c = c + (hexed(rim) - c)*step(.74, .88, r + .05*n)[..., None]; c *= (1 + .07*n + .03*soft(seed + 4, 60))[..., None]; a = r < .93
    if ring: a = ((r > .52) & (r < .59)) | ((r > .80) & (r < .90)); c = np.where((r > .7)[..., None], hexed(inner), hexed(mid))*(1 + .04*n)[..., None]
    q = np.random.default_rng(seed)
    for _ in range(stones):
        t, d, w = q.uniform(0, 6.28), .84*np.sqrt(q.uniform(.05, 1)), q.uniform(.008, .022); x, y = np.cos(t)*d, np.sin(t)*d; k = np.hypot(u - x, (v - y)*1.2); c = np.where((np.hypot(u - x - w*.3, (v - y - w*.5)*1.2) < w)[..., None], c*.80, c); c = np.where((k < w)[..., None], hexed(edge)*(1.05 - .25*(v - y + w)[..., None]/w/2), c)
    Image.fromarray(np.dstack([np.clip(c, 0, 255), a*255]).round().astype('uint8')).save(OUT/f'{name}.png')
stand('stand', 'd8b070', 'c89c5c', '9c7440', 'c4ac84', stones=26); stand('stand_street', 'a49c8e', '928c80', '5c6068', 'b4ae a2'.replace(' ', ''), .008, 2); stand('stand_cave', 'a89c90', '938880', '5a5254', 'b8aca0', .04, 3, 18); stand('stand_cave_red', '7e5d4e', '6e4f42', '40292a', '94705e', .04, 13, 18); stand('stand_volcano', 'b88a6a', 'a2755a', '70483a', '9c948e', .04, 14, 24); stand('stand_club', '4c4858', '3c3848', '6c4a7e', '5c5468', 0, 4); stand('stand_room', '9e9486', '8a7e70', '5c646e', 'a89c8c', 0, 5)
stand('stand_desert', 'b0945f', '9c7f52', '6a5438', 'b89c6c', .035, 6, 22); stand('stand_lostlorn', '626844', '505838', '344028', '80683c', .045, 7, 18); stand('stand_bridge', '5c626c', '484e58', '32384 2'.replace(' ', ''), '6c727c', .006, 8); stand('stand_mine', '5e5042', '483e34', '2e2822', '7a6650', .04, 9, 26); stand('stand_marsh', '50563c', '3e442e', '2a3022', '6a6a4c', .045, 10, 12); stand('stand_gym', 'd6d0be', 'd6d0be', 'd6d0be', 'd6d0be', 0, 11); stand('stand_water', 'c4e0ee', 'a2cae0', 'c4e0ee', 'c4e0ee', .018, 12, ring=True)
g = np.asarray(Image.open(OUT/'stand_gym.png')).copy(); g[..., 3] = ((R > .80) & (R < .90))*255; Image.fromarray(g).save(OUT/'stand_gym.png')      # chalk only
F = sorted(OUT.glob('*.png')); s = Image.new('RGB', (1200, 800), (90, 140, 70))
for i, f in enumerate(F): p = Image.open(f).resize((200, 200)); s.paste(p, (i % 6*200, i//6*200), p)
s.save(OUT.parent.parent.parent/'pictures/draft/bs_stands.png')
