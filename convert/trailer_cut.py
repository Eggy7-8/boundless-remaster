"""The trailer's cut (see trailer.py): which picture is seen when, the words on it, and the sound. All times are seconds of the title theme (its beat: 0.407); the film starts LEAD earlier, in silence but for a town's tune."""
import functools, json, math, os, re, subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent; EX = ROOT / 'extracted'; OUT = EX / 'trailer'; LEAD, END, RATE = 11.2, 124.0, 48000
BLUE, AQUA, NAVY, WHITE = (16, 146, 227), (92, 232, 218), (20, 27, 43), (255, 255, 255)
BEAT = 0.407; OPENS = 1.6
#       from   shot      its second  speed  what else (flash 0-1: white at its start; punch: how much closer it starts)
CUT = [(OPENS, 'look', .25, 1, {}), (4.38, 'plaza', 0, 1, dict(flash=.6, punch=.05)), (4.82, 'nimbasa', 0, 1, dict(flash=.6, punch=.05)), (5.27, 'dawn', 0, 1, dict(flash=.5)), (9.05, 'tower', .2, 1, dict(melt=.5)), (12.7, 'walk', .2, 1, dict(melt=.5)),
       (16.38, 'run', .3, 1, dict(flash=.6, punch=.06)), (18.02, 'street', .3, 1, dict(flash=.25)), (19.65, 'desert', .3, 1, dict(flash=.25)), (21.28, 'ship', 3.0, 1.35, dict(flash=.25)), (24.5, 'park', .2, 1, dict(flash=.25)),
       (26.3, 'lapse', 0, 1, dict(flash=.7)), (29.4, 'season0', .1, 1, dict(flash=.3)), (31.0, 'season1', .1, 1, dict(flash=.3)), (32.65, 'season2', .1, 1, dict(flash=.3)), (34.3, 'bridge', .1, 1, dict(flash=.3)), (36.5, 'harbour', .1, 1, dict(flash=.4)), (38.6, 'driftveil', .1, 1, dict(flash=.25)), (40.6, 'complex', .1, 1, dict(flash=.25)),
       (42.55, 'HEROES', 0, 1, {}), (49.5, 'elesa', .7, 1, dict(flash=.8)), (51.1, 'elesa', 3.45, 1.1, dict(flash=.3)), (53.5, 'elesa', 8.25, 1.05, dict(flash=.3)), (55.1, 'claw', .1, 1, dict(punch=.05)),
       (56.2, 'appear', 1.0, 1, dict(flash=.6)), (58.6, 'catch', 1.0, 1.15, {}), (60.7, 'catch', 7.4, 1, {}),
       (63.0, 'evolve', .1, 1, dict(flash=.3)), (64.2, 'evolve', 7.2, 1, {}), (69.2, 'pair', 1.5, 1, dict(flash=.3)), (71.2, 'pair', 6.0, 1, {}), (72.9, 'badge', .85, 1, dict(flash=.3)),
       (76.1, 'frigate', 0, 1, dict(melt=.5)), (79.1, 'plasma', .2, 1, dict(melt=.4)), (81.75, 'BLACK', 0, 1, {}), (83.18, 'title', .45, .56, {}), (86.57, 'title', 2.35, 1, dict(punch=.05))]
FAST = [('strike', 0), ('hydro', 0), ('bridge', .4), ('comet', 0), ('evolve', 0), ('flame', 0), ('run', .6), ('claw', 0), ('ship', 6.5), ('leaf', 0), ('elesa', 9.0), ('thunder', .27), ('desert', .6), ('blitz', 0), ('badge', 1.5), ('beam', 0), ('quake', 0)]      # two beats each; what is 0 starts just before its blow
LAST = (107.2, 107.94, 108.66, 109.12, 109.70, 109.99)
SAYS = [(5.75, 8.7, 'THE SAME UNOVA', .5), (9.5, 12.3, 'REBUILT TILE BY TILE', .2), (13.1, 16.1, 'WAITING FOR YOU', .84), (26.7, 29.1, 'DAY TO NIGHT', .5), (29.8, 34.0, 'SEASON TO SEASON', .5), (36.9, 42.2, 'CITY TO CITY', .5), (57.0, 58.5, 'FIND THEM', .84), (60.9, 62.8, 'CATCH THEM', .17), (64.4, 66.9, 'RAISE THEM', .84), (71.4, 72.8, 'FIGHT BESIDE THEM', .2), (76.7, 78.9, 'BUT UNDER THE ICE', .5), (79.6, 81.7, 'SOMETHING IS AWAKE', .2), (116.6, 120.6, 'UNOVA IS ONLY THE BEGINNING', .5)]      # the last: how far down

def part(t, a, b): return min(1., max(0., (t - a)/(b - a)))
def out(t): return 1 - (1 - t)**3
def soft(t): return t*t*(3 - 2*t)
def noise(i): v = math.sin(i*12.9898)*43758.5453; return v - math.floor(v)

# ---- pictures
def setup(full):
    global W, H, FPS, TAKES, KIND
    KIND = '.bmp' if full else '.png'; W, H, FPS, TAKES = (3440, 1440, 60, 'takes') if full else (1280, 536, 30, 'draft'); TAKES = ROOT / 'pictures' / TAKES
def rate(shot): return FPS*(2 if shot == 'title' else 1)
@functools.lru_cache(2)
def take(shot, n):
    n = max(0, n); most = count(shot) - 1; return Image.open(TAKES / shot / f'{min(n, most):02d}{KIND}').convert('RGB')
@functools.lru_cache(None)
def count(shot): return len(list((TAKES / shot).glob('*' + KIND)))
@functools.lru_cache(None)
def heard(shot):      # (second, 'sound' or 'cry', number) of a take, from its log
    n, got = 0, []
    for l in (TAKES / f'{shot}.log').read_text('utf8', 'replace').splitlines():
        if m := re.search(r'Tracing Screenshot "(\d+)"', l): n = int(m[1]) + 1
        elif (m := re.search(r'LogRemasterSound: Verbose: (sound|cry) (\d+)', l)) and 0 < n < count(shot): got.append((n/rate(shot), m[1], int(m[2])))
    return got
@functools.lru_cache(None)
def plan():
    cut = list(CUT)
    for i, (shot, at) in enumerate(FAST):
        if not at:
            blows = [s for s, k, n in heard(shot) if n in (1379, 1380, 1381)] if shot != 'evolve' else [s for s, k, n in heard(shot) if n == 2015]; at = max(0, (blows or [1.0])[0] - .5)
        cut.append((93.38 + i*2*BEAT, shot, at, 1, dict(flash=.45, punch=.045)))
    cut.append((LAST[0], 'end', .4, 1, dict(flash=.5))); cut += [(LAST[1], 'title', 9.0, 1, dict(flash=.5, punch=.08)), (LAST[2], 'HERO', 0, 1, dict(flash=.5)), (LAST[3], 'look', 1.2, 1, dict(flash=.5, punch=.08)), (LAST[4], 'LOGO', 0, 1, {}), (115.6, 'WORLD', 0, 1, {}), (END, 'BLACK', 0, 1, {})]
    return cut
def closer(im, by):
    if by < 1e-4: return im
    w, h = W/(1 + by), H/(1 + by); return im.resize((W, H), Image.BICUBIC, ((W - w)/2, (H - h)/2, (W + w)/2, (H + h)/2))
def tint(im, ink, a): return im if a <= .004 else Image.blend(im, Image.new('RGB', im.size, ink), min(1, a))

@functools.lru_cache(24)
def font(px, style='Bold'): return ImageFont.truetype(f'C:/Windows/Fonts/BarlowCondensed-{style}.ttf', px)
@functools.lru_cache(24)
def words(text, px, style='Bold', wide=.0):      # a mask with the letters, spaced
    f = font(px, style); x = [0]
    for c in text: x.append(x[-1] + f.getlength(c) + wide*px)
    m = Image.new('L', (int(x[-1] - wide*px) + px//2, int(px*1.3)), 0); d = ImageDraw.Draw(m)
    for c, at in zip(text, x): d.text((at + px*.1, 0), c, 255, f)
    return m.crop(m.getbbox())
def ink(im, mask, at, colour, a=1.):
    im.paste(Image.new('RGB', mask.size, colour), (round(at[0]), round(at[1])), mask if a >= 1 else mask.point(lambda v: int(v*a)))
def slant(im, box, colour, lean=.21):      # the logo's box: leaning to the right
    x0, y0, x1, y1 = box; s = lean*(y1 - y0); ImageDraw.Draw(im).polygon([(x0 + s, y0), (x1 + s, y0), (x1, y1), (x0, y1)], fill=colour)
@functools.lru_cache(8)
def shade(w, h): return Image.fromarray((np.clip(1 - np.hypot(*np.meshgrid(np.linspace(-1, 1, w//8), np.linspace(-1, 1, h//8))), 0, 1)**.8*150).astype('u1')).resize((w, h), Image.BICUBIC)
def say(im, t, a, b, text, down):      # a line of light uncovers the words, and closes over them again
    go, end = out(part(t, a, a + .45)), part(t, b - .3, b); px = int(H*.1); m = words(text, px, 'SemiBold', .2); w = m.width; x, y = (W - w)/2, H*down - m.height/2; big = shade(int(w*1.5), px*5)
    ink(im, big, ((W - big.width)/2, H*down - big.height/2), (0, 0, 0), go*(1 - end)); cut = int(w*go); from_ = int(w*end**2)
    if cut > from_: ink(im, m.crop((from_, 0, cut, m.height)), (x + from_, y), WHITE)
    d = ImageDraw.Draw(im); thick = max(1, H//360)
    if go < 1: d.rectangle((x + cut, y - px*.25, x + cut + thick, y + m.height + px*.25), fill=AQUA)
    line = w*.5*go*(1 - end); d.rectangle((W/2 - line, y + m.height + px*.42, W/2 + line, y + m.height + px*.42 + thick - 1), fill=AQUA)
def shout(im, t, text):      # slams in
    p = part(t, 0, .1); px = int(H*.3*(1.35 - .35*out(p)) + H*.012*t); px -= px % 2; m = words(text, px, 'ExtraBoldItalic', .02); x, y = (W - m.width)/2, (H - m.height)/2
    ink(im, m, (x + H*.008, y + H*.008), (0, 0, 0), .55); ink(im, m, (x, y), WHITE)

@functools.lru_cache(1)
def letters(): return json.loads((EX / 'game' / 'scenes.json').read_text('utf8'))['font']['chars'], Image.open(EX / 'ui' / 'light.png').convert('RGBA')
@functools.lru_cache(8)
def old(text, k):      # in the DS game's own letters
    chars, sheet = letters(); line = Image.new('RGBA', (len(text)*12, 15)); x = 0
    for c in text: n, left, wide = chars[str(ord(c))]; line.alpha_composite(sheet.crop((n % 16*12, n//16*15, n % 16*12 + 12, n//16*15 + 15)), (x + left, 0)) if c != ' ' else None; x += wide
    line = line.crop((0, 0, x, 15)); return line.resize((x*k, 15*k), Image.NEAREST)
@functools.lru_cache(4)
def ds(n): return Image.open(OUT / 'ds' / f'{n:03d}.png').convert('RGB')

def opening(t):      # Unova in the box it came in, until that no longer holds it
    im = Image.new('RGB', (W, H)); up = soft(part(t, -LEAD + .5, -LEAD + 2)); strain = part(t, -1.4, OPENS)**2; go = out(part(t, OPENS - .06, OPENS + .42)); wob = H*.012*strain*(1 if t < OPENS else 0)
    k = .40 + .035*part(t, -LEAD, OPENS) + .02*strain*math.sin(t*50); h = H*k; w = h*4/3; cx, cy = W/2 + math.sin(t*97)*wob, H*.46 + math.sin(t*131)*wob; cx += (W/2 - cx)*go; cy += (H/2 - cy)*go; w += (W*1.04 - w)*go; h += (H*1.04 - h)*go
    box = [round(v) for v in (cx - w/2, cy - h/2, cx + w/2, cy + h/2)]; size = (box[2] - box[0], box[3] - box[1])
    if t >= OPENS - .06: s = take('look', int(max(0, t - OPENS + .25)*FPS)); f = min(1, size[0]/W*(H/size[1])); pic = s.resize(size, Image.BICUBIC, ((W - W*f)/2, 0, (W + W*f)/2, H))
    else: pic = ds(min(599, int((t + LEAD)*42) + 60)); pic = pic.resize((1024, 768), Image.NEAREST).resize(size, Image.BICUBIC)
    glow = strain*(1 - go) + .12*up*(1 - strain)
    if glow > .01 and go < 1:
        r = int(H*.05*(1 + 2*strain)); g = Image.new('L', (W//8, H//8)); ImageDraw.Draw(g).rectangle([v//8 for v in box], fill=int(255*min(1, glow))); g = g.filter(ImageFilter.GaussianBlur(r/8)).resize((W, H), Image.BICUBIC); im.paste(Image.new('RGB', (W, H), tuple(int(c*.8) for c in BLUE)), (0, 0), g)
    im.paste(tint(pic, (0, 0, 0), 1 - up) if up < 1 else pic, box[:2]); d = ImageDraw.Draw(im); thick = max(1, H//300)
    if go < 1 and up > 0: c = tuple(int((a + (b - a)*strain)*up) for a, b in zip((120, 130, 140), AQUA)); d.rectangle((box[0] - thick*3, box[1] - thick*3, box[2] + thick*3, box[3] + thick*3), outline=c, width=thick)
    for a, b, text in ((-LEAD + 1.6, -6.6, 'Unova, 2012.'), (-6.0, -2.6, 'It has been in this box ever since.'), (-2.0, 1.3, 'Not anymore.')):
        if a < t < b: m = old(text, max(1, H//240)); part_ = part(t, a, a + .25)*(1 - part(t, b - .25, b)); m = m.copy(); m.putalpha(m.getchannel('A').point(lambda v: int(v*part_))); im.paste(m, (round((W - m.width)/2), round(H*.80)), m)
    if t > OPENS - .06: splinters(im, t - OPENS, H*.3)
    return tint(im, WHITE, .85*(1 - part(t, OPENS, OPENS + .5))**2 if t >= OPENS else 0)
def splinters(im, t, start, n=70, seed=0, centre=None):
    d = ImageDraw.Draw(im); cx, cy = centre or (W/2, H/2)
    for i in range(n):
        r, q, z = noise(i + seed), noise(i*3.7 + seed + 9), noise(i*7.1 + seed + 5); fly = out(part(t, 0, .7 + r*.6)); side = H*(.006 + .022*q)*(1 - fly)
        if side < 1 or t < 0: continue
        a = r*2*math.pi; far = start + fly*H*(.4 + 1.1*z); x, y = cx + math.cos(a)*far*1.5, cy + math.sin(a)*far; d.rectangle((x, y, x + side*2.4, y + side), fill=(AQUA, WHITE, BLUE)[i % 3])

HERO = [n.replace(' ', '_') for n in ('Red', 'Lyra', 'Brendan Ruby', 'Brendan Sapphire', 'Brendan Emerald', 'May Ruby', 'May Sapphire', 'May Emerald', 'Lucas', 'Lucas Platinum', 'Dawn', 'Dawn Platinum', 'Hilbert', 'Hilda', 'Nate', 'Rosa', 'Ethan')]
@functools.lru_cache(6)
def hero(i):
    im = Image.open(EX / 'title' / f'front {HERO[i].replace("_", " ")}.png').convert('RGBA'); im = im.crop(im.getbbox()); a = np.asarray(im).reshape(-1, 4); a = a[a[:, 3] > 128][:, :3].astype(float); sat = (a.max(1) - a.min(1))*(np.abs(a[:, 0] - a[:, 2]) > 20)
    skin = (a[:, 0] > a[:, 1]) & (a[:, 1] > a[:, 2]) & (a[:, 0] > 175) & (a[:, 2] > 90); sat[skin] = 0; top = a[sat >= np.percentile(sat, 88)]; key, n = np.unique((top//24).astype(int), axis=0, return_counts=True); c = key[n.argmax()]*24 + 12
    k = max(1, round(H*.86/im.height)); return im.resize((im.width*k, im.height*k), Image.NEAREST), tuple(int(v*.9) for v in c)
def grid(im, bright):
    d = ImageDraw.Draw(im); sq = H/22.5; c = tuple(int(a + (b - a)*bright) for a, b in zip(NAVY, BLUE)); t = max(1, H//1080)
    for i in range(int(W/sq) + 2): x = W/2 % sq + (i - 1)*sq; d.rectangle((x, 0, x + t - 1, H), fill=c)
    for i in range(24): d.rectangle((0, i*sq, W, i*sq + t - 1), fill=c)
def heroes(t):      # one a beat, the player's own last
    i = min(16, int(t/BEAT)); u = t - i*BEAT; pic, colour = hero(i); im = Image.new('RGB', (W, H), NAVY); grid(im, .12); side = 1 if i % 2 else -1; last = i == 16
    slide = 1 - out(part(u, 0, .16)); mid = W/2 + side*W*(0 if last else .13); far = side*W*.6*slide
    bw = W*(.27 if not last else .27 + 1.3*out(part(u, 0, .22))); slant(im, (mid - bw/2 + far*.6, -2, mid + bw/2 + far*.6, H + 2), colour)
    for j in range(5): y = H*(.08 + .19*j + .05*noise(i*5 + j)); x = (noise(i*9 + j)*W + u*W*(1.3 + noise(j))*-side) % (W*1.4) - W*.2; ImageDraw.Draw(im).rectangle((x, y, x + W*.16, y + H*.006*(1 + j % 3)), fill=(WHITE, AQUA, BLUE)[j % 3])
    name = HERO[i].split('_')[0].upper(); m = words(name, int(H*.62), 'ExtraBoldItalic', .0); ink(im, m, (W/2 - side*W*.17 - m.width/2 - side*u*W*.05 if not last else (W - m.width)/2, H*.5 - m.height/2), WHITE, .16 if not last else .3)
    drift = -side*u*H*.12; x, y = mid - pic.width/2 + far + drift, H*1.02 - pic.height + H*.06*slide; im.paste((0, 0, 0), (round(x + H*.02), round(y + H*.012)), pic.getchannel('A').point(lambda v: v*.45)); im.paste(pic, (round(x), round(y)), pic)
    if not last: small = words(name, int(H*.1), 'ExtraBoldItalic', .05); sx = W/2 - side*W*.2 - small.width/2; ink(im, small, (sx + side*W*.1*slide*-1, H*.74), WHITE)
    say_ = words('BE ANYONE', int(H*.05), 'SemiBold', .35); ink(im, say_, (W*.045, H*.07), WHITE); no = words(f'{i + 1:02d} / 17', int(H*.05), 'SemiBold', .2); ink(im, no, (W*.955 - no.width, H*.07), AQUA)
    return tint(im, WHITE, .5*(1 - part(u, 0, .12)))

@functools.lru_cache(4)
def logo(n, w): return Image.open(EX / 'ui' / f'boot_{n}.png').getchannel('A').resize((w, w//4), Image.LANCZOS)
def mark(t):      # BOUND slams in, LESS breaks out
    burst = LAST[5] - LAST[4]; hit = math.exp(-(t - burst)*4) if t > burst else 0; knock = math.exp(-t*12); im = Image.new('RGB', (W, H), NAVY); grid(im, min(1, .08 + .5*hit)); w = int(min(W*.6, H*1.25)*(1 + .05*part(t, burst, 6))); w -= w % 4; one = w/2048; shake = H*(.012*hit + .008*knock)
    x, y = (W - w)/2 + math.sin(t*97)*shake, (H*.94 - 356*one)/2 + math.sin(t*131)*shake
    if t > burst:
        go = out(part(t, burst, burst + .2)); over = math.sin(part(t, burst + .14, burst + .48)*math.pi)*26*one; ink(im, logo('less', w), (x + (go - 1)*800*one + over, y), WHITE); splinters(im, t - burst, 0, 60, 3, (x + 1250*one, y + 178*one))
    ink(im, logo('fill', w), (x, y), NAVY); ink(im, logo('bound', w), (x, y), BLUE)
    if knock > .02: ink(im, logo('fill', w), (x, y), WHITE, .8*knock)
    a = part(t, .9, 1.5)
    if a > 0: m = words('REMASTER', int(H*.062), 'SemiBold', .2 + .55*out(a)); ink(im, m, ((W - m.width)/2, y + 356*one + H*.075), WHITE, a)
    return tint(tint(im, WHITE, .6*hit*hit), (0, 0, 0), part(t, 4.9, 5.7))
@functools.lru_cache(1)
def world():
    w = Image.open(EX / 'map' / 'world.png'); s = Image.new('RGBA', (w.width + 3000, w.height + 1200), (13, 42, 84, 255)); s.alpha_composite(w, (1500, 600)); return s.convert('RGB')
def atlas(t):      # from Unova out to everything that is still dark
    go = soft(part(t, .1, 5.2)); high = 600*(2600/600)**go; w = high*W/H; cx, cy = 1500 + 825 + (1646 - 825)*go, 600 + 1465 + (1290 - 1465)*go; im = world().resize((W, H), Image.BICUBIC, (cx - w/2, cy - high/2, cx + w/2, cy + high/2), reducing_gap=2)
    a = part(t, 5.3, 5.8)*(1 - part(t, 8, 8.4)); im = tint(im, (0, 0, 0), max(1 - part(t, 0, .8), .25, part(t, 5, 5.6)))
    if a > 0:
        for i, l in enumerate(('A fan project in progress, made for love of the games.', 'Not affiliated with or endorsed by Nintendo, Game Freak, Creatures or The Pokémon Company.')): m = words(l, int(H*.032), 'Medium', .04); ink(im, m, ((W - m.width)/2, H*(.46 + .065*i)), (205, 214, 226), a)
    return im
def picture(t):
    cut = plan()
    if t < OPENS + .45: return opening(t)
    i = max(k for k, c in enumerate(cut) if c[0] <= t); at, shot, first, speed, more = cut[i]; u = t - at
    if shot == 'BLACK': im = Image.new('RGB', (W, H))
    elif shot == 'HEROES': im = heroes(u)
    elif shot == 'HERO': im = Image.new('RGB', (W, H), NAVY); grid(im, .3); pic, c = hero(16); slant(im, (W*.3, -2, W*.7, H + 2), c); im.paste(pic, ((W - pic.width)//2, H - pic.height), pic)
    elif shot == 'LOGO': im = mark(u)
    elif shot == 'WORLD': im = atlas(u)
    else: im = closer(take(shot, int((first + u*speed)*rate(shot) + 1e-4)), more.get('punch', 0)*(1 - out(part(u, 0, .5))))
    if (m := more.get('melt')) and u < m: b = cut[i - 1]; im = Image.blend(take(b[1], int((b[2] + (t - b[0])*b[3])*rate(b[1]))), im, soft(u/m))
    im = tint(im, WHITE, more.get('flash', 0)*(1 - part(u, 0, .22))**2)
    if 81.45 < t < 81.75: im = tint(im, (0, 0, 0), part(t, 81.45, 81.75))
    for a, b, text, down in SAYS:
        if a < t < b: im = im.copy(); say(im, t, a, b, text, down)
    for a, b, text in ((LAST[1], LAST[2], 'YOUR TEAM'), (LAST[2], LAST[3], 'YOUR HERO'), (LAST[3], LAST[4], 'YOUR UNOVA')):
        if a <= t < b: im = im.copy(); shout(im, t - a, text)
    return im
def drawn(a): full, i = a; setup(full); return np.asarray(picture(i/FPS - LEAD)).tobytes()

# ---- sound
@functools.lru_cache(None)
def clip(name):
    for p in (EX / 'sound' / f'{name}.wav', OUT / 'music' / f'{name}.wav'):
        if p.exists(): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(p), '-f', 'f32le', '-ar', str(RATE), '-ac', '2', '-'], capture_output=True, check=True).stdout, 'f4').reshape(-1, 2).copy()
    print('no sound', name); return np.zeros((1, 2), 'f4')
def through(x, low, high):      # keeps what lies between two pitches
    f = np.fft.rfft(x, axis=0); hz = np.fft.rfftfreq(len(x), 1/RATE)[:, None]; return np.fft.irfft(f/np.sqrt(1 + (low/np.maximum(hz, 1))**6)/np.sqrt(1 + (hz/high)**6), len(x), axis=0).astype('f4')
def sound(path):
    mix = np.zeros((int((LEAD + END)*RATE), 2), 'f4'); rnd = np.random.default_rng(5); beat = lambda s: np.arange(int(s*RATE))/RATE
    def put(m, x, gain=1., fade=0.):
        i = int((m + LEAD)*RATE); x = x if i >= 0 else x[-i:]; i = max(0, i); x = x[:len(mix) - i]*gain
        if fade: k = min(len(x), int(fade*RATE)); x = x.copy(); x[-k:] *= np.linspace(1, 0, k)[:, None]
        mix[i:i + len(x)] += x
    def boom(long=2.2, deep=34): s = beat(long); y = np.sin(2*np.pi*(deep*s + 26*(1 - np.exp(-s*9))/9*2.2))*np.exp(-s*2.6)*np.minimum(1, s*400); y = np.tanh(y*1.8)*.8; n = through(rnd.normal(size=(len(s), 2)), 60, 900)*np.exp(-s*7)[:, None]*.9; return (y[:, None] + n).astype('f4')
    def rise(long): s = beat(long); p = s/long; a = through(rnd.normal(size=(len(s), 2)), 300, 1800); b = through(rnd.normal(size=(len(s), 2)), 1800, 9000); tone = np.sin(2*np.pi*(90*s + 160*long*p**3/3))*p**2*.25; return ((a*(1 - p)[:, None] + b*p[:, None])*(p**2.5)[:, None]*.5 + tone[:, None]).astype('f4')
    def whoosh(long=.5): s = beat(long); return (through(rnd.normal(size=(len(s), 2)), 500, 5000)*(np.sin(np.pi*s/long)**3)[:, None]*.4).astype('f4')
    put(0, clip('s0'), .92)
    town = clip('1104')[:int(12.4*RATE)]; small = through(town, 420, 3000); level = lambda x, to: x*to/np.sqrt((x**2).mean()); put(-LEAD + .4, level(small, .1), 1, 1.0)      # out of a very small speaker
    for k in range(7): put(-3.6 + k*.72 - k*k*.012, boom(.6, 46), .16 + .07*k)
    put(OPENS - 3.2, rise(3.2), .8); put(OPENS, boom(3), .95); put(OPENS, clip('2015'), .6)
    for m, g in ((4.38, .6), (4.82, .6), (5.27, .75), (16.38, .7), (26.3, .8), (42.55, .6), (49.5, .8), (56.2, .6), (83.18, 1), (86.57, .8), (93.38, .9), (LAST[1], .8), (LAST[2], .8), (LAST[3], .8), (LAST[4], .9), (LAST[5], 1), (115.9, .55)): put(m, boom(), g*.75)
    for m in (15.1, 25.0, 41.3, 92.1): put(m, rise(1.28), .45)
    for k in range(3): put(76.6 + k*1.63, boom(1.4, 30), .5)
    put(81.6, rise(1.5), .5); put(83.18, clip(json.loads((EX / 'sound' / 'sound.json').read_text())['moves'].get('87', 1706)), .8); put(LAST[5], clip('2015'), .5); put(82.0, whoosh(1.1), .4)
    for i in range(17): put(42.55 + i*BEAT - .06, whoosh(.22), .35)
    for a, *_ in SAYS: put(a - .05, whoosh(.55), .28)
    cut = plan()
    for (a, shot, first, speed, more), (b, *_) in zip(cut, cut[1:]):
        if not shot[0].islower() or shot == 'look' or a >= LAST[1]: continue
        for s, kind, n in heard(shot):
            m = a + (s - first)/speed
            if a - 1e-6 <= m < b and n not in (1356, 1352, 1370, 1376): put(m, clip(f'cry{n}' if kind == 'cry' else n)[:int(3.5*RATE)], (.95 if n == 646 else .6) if kind == 'cry' else .5, .15)
    put(115.7, level(clip('1104')[:int(8.2*RATE)].copy(), .085), 1, 3.0); put(114.2, through((rnd.normal(size=(int(9.5*RATE), 2))*np.sin(np.linspace(0, np.pi, int(9.5*RATE)))[:, None]).astype('f4'), 60, 320), .16)
    mix *= 0.6/np.percentile(np.abs(mix), 99.7); mix = np.where(np.abs(mix) > .6, np.sign(mix)*(.6 + .27*np.tanh((np.abs(mix) - .6)/.27)), mix); mix[-int(.4*RATE):] *= np.linspace(1, 0, int(.4*RATE))[:, None]
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(RATE), '-ac', '2', '-i', '-', '-c:a', 'pcm_s16le', str(path)], input=mix.astype('f4').tobytes(), check=True)

def make(full, times=None):
    setup(full); OUT.mkdir(exist_ok=True); name = OUT / ('Boundless Remaster trailer.mp4' if full else 'draft.mp4'); sound(OUT / 'sound.wav'); n = int((LEAD + END)*FPS)
    enc = ['-c:v', 'libx264', '-preset', 'slow' if full else 'veryfast', '-crf', '16' if full else '20', '-pix_fmt', 'yuv420p', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709']
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', str(OUT / 'sound.wav'), *enc, '-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart', '-shortest', str(name)], stdin=subprocess.PIPE)
    with ProcessPoolExecutor(5) as pool:
        for k in range(0, n, 240):      # not all at once: a picture is 15 MB
            for b in pool.map(drawn, [(full, i) for i in range(k, min(n, k + 240))], chunksize=6): p.stdin.write(b)
    p.stdin.close(); assert p.wait() == 0; print(name, n, 'pictures')
