"""The battle scenery: a clearing in the woods, of the ROM's own grass and rocks, the plants in clearing_art.py and Gemini's sky. Called by battle.py."""
import json, math, random, shutil
from pathlib import Path
from PIL import Image
from nitro import glb
from clearing_art import draw

HERE = Path(__file__).parent.parent; SKY = HERE / 'notes' / 'gemini' / 'clearing' / 'sky.png'
SPOTS = [(-1.65, 0, 1.75), (1.2, -7.6, 1.55)]      # where the two stand (as in BattleScreen.cpp) and how far their earth reaches; metres, x right, z to the camera
TREE = .042; PIXEL = .05                                         # of a Pokemon's picture

# Gemini's sky has 13 colours: eight of the air from top to bottom, then the clouds' from their shade to their rim
DAY = '1f9be8 2fa5ec 43b1f0 58bdf3 6fcaf6 88d7f9 a2e4fb bceffd 8cc7ef b0dbf7 d4eefc eef9ff ffffff'
HOURS = dict(dusk='4a3f86 6a4a92 8d5698 b06596 d07a8a e89478 f7b06c ffca78 6d4a86 9a5f98 cf7f96 f3a487 ffd9a0', night='070b22 0a102c 0e1637 121d43 17254f 1d2e5c 243868 2b4274 141b3c 1c2750 27366a 3a4e8a 8ea6dc')
OVERCAST = dict(
    rain=dict(
        sky='43505e 4b5968 546372 5e6d7c 687786 738290 7e8c9a 8996a3 3b4754 495664 596674 6a7784 7b8794',
        dusk='383a4a 424354 4d4d5e 595767 65616f 716b77 7d757f 877e86 313241 3e3e4d 4d4c5b 5e5b68 6f6b76',
        night='0b0f18 0e131e 121825 161e2c 1b2434 212b3d 273245 2e3a4e 080b12 0c101a 111724 182030 202a3c',
    ),
    fog=dict(
        sky='7a8590 838e99 8c97a2 96a1ab a0aab3 a9b3bc b3bcc4 bdc5cc 6d7782 7b8590 8a949e 9aa3ac aaafb7',
        dusk='5e5d6c 696776 747280 807d89 8c8892 98939c a39ea5 ae9ca8 525160 615f6e 716e7c 827e8b 948f9a',
        night='141a24 181f2a 1c2531 212b38 273240 2d3948 344050 3c4958 10151d 161d27 1d2532 252f3d 2f3a4a',
    ),
    snow=dict(
        sky='667483 707e8d 7a8897 8592a1 8f9cab 9aa6b4 a5b0bd b0bac6 596674 687584 798694 8b97a4 9ea9b5',
        dusk='4b4c5f 57566a 646175 726d80 80798b 8e8595 9b919f a79ca8 414254 504f63 605e72 726f82 858092',
        night='101622 141b2a 192132 1f283b 252f44 2b374d 323f56 39475f 0c111b 121825 192131 222b3e 2c374c',
    ),
)

def sky(hour, palette=None):
    rgb = lambda t: [tuple(bytes.fromhex(c)) for c in t.split()]; luck = random.Random(5)
    im = Image.open(SKY).convert('RGB'); target = palette or HOURS[hour]; swap = dict(zip(rgb(DAY), rgb(target))); air = set(rgb(target)[:8]); im.putdata([swap[c] for c in im.getdata()])
    if hour == 'night' and palette is None:
        for _ in range(260):
            x, y = luck.randrange(im.width), int(luck.random()**1.4*130)
            if im.getpixel((x, y)) in air: im.putpixel((x, y), luck.choice([(255, 255, 255), (178, 196, 240), (112, 132, 190)]))
    return im

def _tint(im, mult):
    im = im.convert('RGBA')
    im.putdata([(min(255, round(r * mult[0])), min(255, round(g * mult[1])), min(255, round(b * mult[2])), a) for r, g, b, a in im.get_flattened_data()])
    return im

def ground_tex(out, season):
    """Matte battleground grass/frost/snow per season, calibrated so neutral (.62) vertex tint keeps snow glare-free."""
    suffix = '' if season == 0 else '_s%d' % season
    p = out / 'textures' / ('t214_grass01ax_3o%s.png' % suffix)
    im = Image.open(p if p.exists() else out / 'textures' / 't214_grass01ax_3o.png').convert('RGBA')
    if season == 0: return _tint(im, (.36 / .62, .60 / .62, .33 / .62))
    if season == 1: return _tint(im, (.36 / .62, .58 / .62, .38 / .62))
    if season == 2: return _tint(im, (.52 / .62, .45 / .62, .25 / .62))
    # Winter: calm matte frost-dusted snow keeping grass pixel contrast, capped well below glare
    px = list(im.get_flattened_data())
    lums = [(r * 0.3 + g * 0.6 + b * 0.1) / 255.0 for r, g, b, _ in px]
    lo, hi = min(lums), max(max(lums), min(lums) + 1e-4)
    im.putdata([(124 + round(56 * (l - lo) / (hi - lo)) - 4, 124 + round(56 * (l - lo) / (hi - lo)), 124 + round(56 * (l - lo) / (hi - lo)) + 8, px[i][3]) for i, l in enumerate(lums)])
    return im

def season_materials(out):
    """Mapping from base material name -> [s0, s1, s2, s3] for outdoor battle stages."""
    foliage = [*('clearing_tree_%d' % i for i in (1, 2, 3, 4)), *('clearing_%s_%d' % (k, i) for k in ('bush', 'tuft') for i in (1, 2))]
    return {k: [k, '%s_s1' % k, '%s_s2' % k, '%s_s3' % k] for k in ['clearing_ground', *foliage]}

def make(out):
    parts = {}; mats = json.loads((out / 'materials.json').read_text('utf8')); luck = random.Random(3); size = {}; own = lambda n: Image.open(out / 'textures' / (n + '.png'))
    art = dict(draw(0), sky=Image.open(SKY), ground=ground_tex(out, 0)); art['rock-1'], art['rock-2'] = own('o53_rock01_3c'), own('o53_searock1_1_3c')
    def use(name, kind, glow=0, wrap='clamp'):
        im = art[name].convert('RGBA'); key = 'clearing_' + name.replace('-', '_'); im.save(out / 'textures' / (key + '.png')); size[name] = im.size
        mats[key] = dict(kind=kind, sides=3, alpha=1, wrap=[wrap, wrap], glow=glow, billboard=False, size=im.size); parts[name] = (key, [])
    def quad(name, corners, uvs, light=1.):         # corners: low left, low right, high right, high left
        c = tuple(round(255*v) for v in (light if isinstance(light, tuple) else (light,)*3)); v = [(p, uv, c, None) for p, uv in zip(corners, uvs)]; parts[name][1].extend(([v[0], v[1], v[2]], [v[0], v[2], v[3]]))
    def stand(name, x, z, light=1., pixel=PIXEL, flip=None):
        w, h = (s*pixel for s in size[name]); flip = luck.random() < .5 if flip is None else flip; a, b = (1, 0) if flip else (0, 1)
        quad(name, [(x - w/2, 0, z), (x + w/2, 0, z), (x + w/2, h, z), (x - w/2, h, z)], [(a, 1), (b, 1), (b, 0), (a, 0)], light)
    use('ground', 'opaque', wrap='wrap'); use('sky', 'opaque', 1, 'wrap')
    for n in [*('tree-%d' % i for i in (1, 2, 3, 4)), *('%s-%d' % (k, i) for k in ('bush', 'tuft', 'rock') for i in (1, 2))]: use(n, 'cutout')
    for s in (1, 2, 3):
        gk = 'clearing_ground_s%d' % s; ground_tex(out, s).save(out / 'textures' / (gk + '.png')); mats[gk] = dict(mats['clearing_ground'])
        for n, im in draw(s).items():
            sk = 'clearing_%s_s%d' % (n.replace('-', '_'), s); im.convert('RGBA').save(out / 'textures' / (sk + '.png')); mats[sk] = dict(mats['clearing_' + n.replace('-', '_')])
    for h in HOURS: sky(h).save(out / 'textures' / ('clearing_%s.png' % h)); mats['clearing_' + h] = mats['clearing_sky']      # the game puts them in the sky's place
    for w, pal in OVERCAST.items():
        for h, p in pal.items():
            key = 'clearing_%s_%s' % (w, h); sky(h, p).save(out / 'textures' / (key + '.png')); mats[key] = mats['clearing_sky']
    pick = lambda kind, n: '%s-%d' % (kind, luck.randint(1, n))
    far = 90; tile = 4; quad('ground', [(-far, 0, 12), (far, 0, 12), (far, 0, -far), (-far, 0, -far)], [(-far/tile, 12/tile), (far/tile, 12/tile), (far/tile, -far/tile), (-far/tile, -far/tile)], .62)
    wide, high = 160, 50; quad('sky', [(-wide, -4, -100), (wide, -4, -100), (wide, high - 4, -100), (-wide, high - 4, -100)], [(0, 1), (2*wide/(high*3.2), 1), (2*wide/(high*3.2), 0), (0, 0)], .72)
    for z, step, light in ((-36, 3.2, .34), (-29, 3.8, .46), (-23, 4.6, .66), (-18, 6, .95)):      # row behind row, the farthest in the dark
        x = -34 + luck.random()*step
        while x < 34:
            if not (z > -20 and abs(x - 2.5) < 2.2): stand(pick('tree', 4), x, z + luck.uniform(-1.2, 1.2), light, TREE)
            x += step*luck.uniform(.75, 1.25)
    for i in range(26): stand(pick('bush', 2), -39 + i*3, -39, .3, .1)        # no sky between the trunks
    for side in (-1, 1):                            # the clearing's sides
        for z, x in ((-13, 12.5), (-8.5, 10.5), (-4, 8.6)): stand(pick('tree', 4), side*(x + luck.random()), z, .92, TREE)
    for x, z in ((-9.5, 9), (4.5, 9.5), (-15, 2), (13, 7)): stand(pick('tree', 4), x, z)       # behind the camera: only their shadows are seen
    for i in range(46):                             # its edge, a bow from side to side
        a = math.pi*(i + luck.random())/46; x, z = 1 + math.cos(a)*11.5, -3.5 - math.sin(a)*12; r = luck.random()
        if r < .3: stand(pick('bush', 2), x, z - .4, .9, .034)
        elif r < .42: stand(pick('rock', 2), x, z)
        for _ in range(2): stand(pick('tuft', 2), x + luck.uniform(-1.4, 1.4), z + luck.uniform(.1, .9), pixel=.036)
    for x, z, r in SPOTS:                           # grass around the bare earth
        for i in range(22): a = 2*math.pi*(i + luck.random()*.6)/22; stand(pick('tuft', 2), x + math.cos(a)*r, z - .2 + math.sin(a)*r, pixel=.015 if z > 0 else .011)
    glb(out / 'meshes' / 'clearing.glb', [parts[n] for n in parts], 1); (out / 'materials.json').write_text(json.dumps(mats), 'utf8')
