"""The Trainer Card out of the ROM: its words, the player's picture, the Gym Leaders' and the badges. Run after pokedex.py (battle.py empties mons/), then import.

    python card.py ROM

game/card.json: words, badges, leaders, the picture's frames. mons/card.png: the player from the front, straightening up once. ui/leaders.png: eight side by side.
ui/badges.png: the game's own models of them, seen from the front, 256 by 256 each; below them the dark outlines of those not won.
badges/: the models themselves, for the scene in which one is won (badge_import.py)."""
import json, struct, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent.parent / 'notes' / 'gemini' / 'pictures')]
import pictures as P
from nds import Rom, lz, pages, text
from nitro import Model, Textures, glb, normal

OUT = Path(__file__).parent.parent / 'extracted'; SIZE, FINER = 256, 2
rom = Rom(sys.argv[1]); banks = rom.narc('a/0/0/2'); card = [lz(f) if f[:1] == b'\x11' else f for f in rom.narc('a/0/3/9')]

def solid(f, i):
    """badges/badge0.glb to badge7.glb, upright, a metre long, their edges sharp and their curves round; the pictures four times as fine."""
    m, t = Model(f), Textures(f); at = np.array([v[0] for *_, part in m.parts for q in part for v in q]); mid = (at.min(0) + at.max(0))/2; long = np.ptp(at, 0).max(); parts = {}; round_ = {}; (OUT / 'badges').mkdir(exist_ok=True)
    for k, _, part in m.parts:
        M = m.materials[k]; key = 'badge%d_%s' % (i, M['tex']); parts.setdefault(key, []).extend([[((v[0][0] - mid[0], mid[2] - v[0][2], v[0][1] - mid[1]), v[1], v[2]) for v in q] for q in part])
        im = t.image(M['tex'], M['pal']); w, h = im.size; big = Image.new('RGB', (3*w, 3*h)); [big.paste(im, (x*w, y*h)) for x in range(3) for y in range(3)]; big.resize((12*w, 12*h), Image.BICUBIC).crop((4*w, 4*h, 8*w, 8*h)).save(OUT / 'badges' / (key + '.png'))     # it goes on past its edges, as the original's does
    spot = lambda v: tuple(round(x, 2) for x in v[0]); every = [q for part in parts.values() for q in part if np.linalg.norm(np.cross(np.subtract(q[1][0], q[0][0]), np.subtract(q[2][0], q[0][0]))) > 1e-6]
    for q in every:
        for v in q: round_.setdefault(spot(v), []).append(normal([(*v, 0) for v in q]))
    def way(v, n): s = sum(np.array(o) for o in round_[spot(v)] if np.dot(o, n) > .72); return tuple(float(x) for x in s/np.linalg.norm(s))
    glb(OUT / 'badges' / ('badge%d.glb' % i), [(k, [[(*v, way(v, normal([(*w, 0) for w in q]))) for v in q] for q in part if q in every]) for k, part in parts.items()], long, True)

def badge(f):
    """The model lies on its back: seen from above."""
    m, t = Model(f), Textures(f); tris = [(m.materials[k], np.array([[*v[0], *v[1], *v[2]] for v in q], float)) for k, _, part in m.parts for q in part]
    every = np.concatenate([q for _, q in tris]); low, high = every[:, :3].min(0), every[:, :3].max(0); mid = (low + high)/2; n = SIZE*FINER; big = (n - 10*FINER)/max(high[0] - low[0], high[2] - low[2])
    out = np.zeros((n, n, 4), np.uint8); depth = np.full((n, n), -1e9); skins = {}
    for M, q in tris:
        skin = skins.setdefault(M['tex'], np.array(t.image(M['tex'], M['pal']))); h, w = skin.shape[:2]
        x, y, z = (q[:, 0] - mid[0])*big + n/2, (q[:, 2] - mid[2])*big + n/2, q[:, 1]; area = (x[1] - x[0])*(y[2] - y[0]) - (x[2] - x[0])*(y[1] - y[0])
        if abs(area) < 1e-6: continue
        X, Y = (slice(int(max(0, v.min())), int(min(n, v.max() + 2))) for v in (x, y)); gx, gy = np.meshgrid(np.arange(X.start, X.stop) + .5, np.arange(Y.start, Y.stop) + .5)
        b = ((gx - x[0])*(y[2] - y[0]) - (x[2] - x[0])*(gy - y[0]))/area; c = ((x[1] - x[0])*(gy - y[0]) - (gx - x[0])*(y[1] - y[0]))/area; a = 1 - b - c
        mix = lambda v: a*v[0] + b*v[1] + c*v[2]; far = mix(z); ink = skin[np.floor(mix(q[:, 4])*h).astype(int) % h, np.floor(mix(q[:, 3])*w).astype(int) % w].copy()
        hit = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6) & (far > depth[Y, X]) & (ink[..., 3] > 127)
        ink[..., :3] = ink[..., :3]*np.stack([mix(q[:, k]) for k in (5, 6, 7)], -1).clip(0, 255)/255; depth[Y, X][hit] = far[hit]; out[Y, X][hit] = ink[hit]
    return Image.fromarray(out).convert('RGBa').resize((SIZE, SIZE), Image.LANCZOS).convert('RGBA')

def slot(im):
    shape = im.getchannel('A'); out = Image.new('RGBA', im.size); out.paste((86, 92, 98, 255), (0, 0), shape); inner = shape.filter(ImageFilter.MinFilter(9)); out.paste((22, 24, 27, 255), (0, 0), inner); return out

def leaders():
    """Screen 38 of the card's files, its upper part: where the badges are kept, the portraits stand over them."""
    s, c, p = card[38], card[28], card[0]; at = p.find(b'TTLP') + 24; ink = [tuple((v >> k & 31)*255//31 for k in (0, 5, 10)) + (255,) for v in struct.unpack_from('<256H', p, at)]
    q = s.find(b'NRCS') + 20; tiles = c.find(b'RAHC') + 8; tiles += struct.unpack_from('<I', c, tiles + 20)[0]; im = Image.new('RGBA', (256, 88))
    for k, e in enumerate(struct.unpack_from('<352H', s, q)):
        for t in range(64):
            v = c[tiles + (e & 1023)*32 + t//2] >> 4*(t & 1) & 15; x, y = t % 8, t//8
            if v: im.putpixel((k % 32*8 + (7 - x if e & 1024 else x), k//32*8 + (7 - y if e & 2048 else y)), ink[(e >> 12)*16 + v])
    return im.crop((0, 13, 256, 79))

words = [' '.join(' '.join(pages(v)).split()) for v in text(banks[379])]; months = [' '.join(pages(v)) for v in text(banks[480])]; title = pages(text(banks[73])[42])[0]
data = dict(words=dict(title=title, name=words[0], dex=words[3], money=words[4], id=words[5], time=words[6], began=words[7], never=words[28]), months=months,
    leaders=[words[65 + 3*i] for i in range(8)], badges=[words[89 + 3*i].split(' Received')[0] for i in range(8)])
assert data['words'] == dict(title='TRAINER CARD', name='NAME', dex='POK\u00c9DEX', money='MONEY', id='ID No.', time='TIME', began='ADVENTURE STARTED', never='-- --, ---- --:--')
assert data['leaders'][0] == 'Aspertia City Gym Leader Cheren' and data['leaders'][7].endswith('Marlon') and data['badges'] == [b + ' Badge' for b in ('Basic', 'Toxic', 'Insect', 'Bolt', 'Quake', 'Jet', 'Legend', 'Wave')] and months[0] == 'Jan.' and months[11] == 'Dec.'

strip = []; steps = []
for im, t in P.Pictures(sys.argv[1]).trainer(0):
    if im not in strip: strip.append(im)
    steps += [strip.index(im), t]
w, h = strip[0].size; assert w*len(strip) <= 16384 and 50 < strip[0].getbbox()[3] - strip[0].getbbox()[1] < 90; sheet = Image.new('RGBA', (w*len(strip), h))
for k, im in enumerate(strip): sheet.paste(im, (k*w, 0))
sheet.save(OUT / 'mons' / 'card.png'); data['player'] = dict(size=[w, h], box=strip[steps[-2]].getbbox(), frames=len(strip), steps=steps)
won = [badge(card[56 + i]) for i in range(8)]; [solid(card[56 + i], i) for i in range(8)]; both = Image.new('RGBA', (8*SIZE, 2*SIZE))
for i, im in enumerate(won): assert im.getbbox()[3] - im.getbbox()[1] > 240, i; both.paste(im, (i*SIZE, 0)); both.paste(slot(im), (i*SIZE, SIZE))
both.save(OUT / 'ui' / 'badges.png'); leaders().save(OUT / 'ui' / 'leaders.png'); (OUT / 'game' / 'card.json').write_text(json.dumps(data, ensure_ascii=False), 'utf8'); print('8 badges,', len(strip), 'pictures of the player')
