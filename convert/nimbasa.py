"""Nimbasa City: the roller coaster before the Gym. Its rails, carts and switches are not in the zone's own files: the game's code puts them there."""
import math, re, struct

COASTER, AVENUE, FILES, UNIT = 585, 490, 'a/2/9/2', 16
# rail: its model, two paths (as it lies first, and switched), its switch, and the tiles before it: a cart's path begins at the first
TRACKS = [dict(model=19, paths=(31, 32), switch=3, stops=((5, 39), (22, 8))),
          dict(model=20, paths=(33, 34), switch=0, stops=((22, 39), (14, 39), (16, 27))),
          dict(model=21, paths=(35, 36), switch=1, stops=((41, 40), (16, 15))),
          dict(model=22, paths=(37, 38), switch=2, stops=((34, 8), (49, 40)))]
SWITCHES = [(29, 33), (13, 16), (46, 41), (25, 9)]

def shift(d):
    """The picture's place at the end of a texture animation: material -> (u, v)."""
    from nitro import U16, U32, block, table
    p = block(d, b'SRT0'); q = p + U32(d, table(d, p + 8)[0][1]); last = U16(d, q + 4) - 1
    def value(kind, v): return v if kind & 1 << 29 else struct.unpack_from('<h', d, q + v + last*2)[0] if kind & 1 << 28 else struct.unpack_from('<i', d, q + v + last*4)[0]
    return {n: tuple(value(*struct.unpack_from('<Ii', d, e + k*8))/4096 for k in (3, 4)) for n, e in table(d, q + 8)}

def path(d):
    """A cart's way round, 30 places a second: where it is, its back's direction (its model looks west) and its own up, as [x, z, y] three times."""
    n = struct.unpack_from('<I', d)[0]; assert len(d) == 8 + n*24; out = []
    for k in range(1, n - 1):       # the first and the last are not on the rail
        a, b, c, x, y, z = struct.unpack_from('<6f', d, 8 + k*24); (sa, ca), (sb, cb), (sc, cc) = ((math.sin(math.radians(v)), math.cos(math.radians(v))) for v in (a, b, c))
        out.append([round(v, 4) for v in (x/UNIT, z/UNIT, y/UNIT, cc*cb, -sb, sc*cb, cc*sb*sa - sc*ca, cb*sa, sc*sb*sa + cc*ca)])
    return out

def coaster(rom, save, done):
    N = rom.narc(FILES); own = lambda name, f, by=None: (save(name, N[f], False, moved=shift(N[by]) if by else {}), [name, *done[name]])[1]; rails = []
    for i, T in enumerate(TRACKS):
        ways = []; x0, z0 = T['stops'][0][0] + .5, T['stops'][0][1] - 1.5
        for f in T['paths']:
            P = path(N[f]); stops = []
            for x, z in T['stops']:
                far, at = min((math.dist((x0 + p[0], z0 + p[1]), (x + .5, z - 1.5)), k) for k, p in enumerate(P))
                if far < .8: stops.append([x, z, at])
            ways.append(dict(path=P, stops=stops))
        rails.append(dict(at=[x0, z0], switch=T['switch'], ways=ways, mesh=[own('coaster_rail%d%s' % (i, 'ab'[s]), T['model'], 23 + i*2 + s) for s in (0, 1)]))
    assert [[[s[:2] for s in w['stops']] for w in r['ways']] for r in rails] == [[[[5, 39]], [[5, 39], [22, 8]]], [[[22, 39], [14, 39]], [[22, 39], [16, 27]]], [[[41, 40]], [[41, 40], [16, 15]]], [[[34, 8]], [[34, 8], [49, 40]]]]
    return dict(rails=rails, cart=own('coaster_cart', 0), switches=[dict(at=[x + .5, z + .5], mesh=[own('coaster_switch%d%s' % (i, 'ab'[s]), 2, 3 + i*2 + s) for s in (0, 1)]) for i, (x, z) in enumerate(SWITCHES)])

HOLLOW = 518      # the inside of every Hidden Grotto
def grottos(rom, path, out, sprites):
    """Who hides in the grottos the story has made so far, by its number for them, and their looks: a figure's number is 9100 + the Pokemon's."""
    import sys; from pathlib import Path; from PIL import Image; from nds import lz
    sys.path.insert(0, str(Path(__file__).parent.parent / 'notes' / 'gemini' / 'pictures')); import pictures; read = pictures.Pictures(path); R = {}; minis = rom.narc('a/0/0/7'); inks = lz(minis[0]); at = inks.find(b'TTLP') + 24
    for number in (1,):
        who, high, low, female = (struct.unpack_from('<%d%s' % (4, k), rom.narc('a/2/7/3')[number], p)[0] for k, p in (('H', 0), ('B', 8), ('B', 12), ('B', 16))); R[number] = dict(who=who, low=low, high=high, female=female)
        i, ink = read.icon(who); g = lz(minis[i]); p = g.find(b'RAHC') + 8; tiles = g[p + struct.unpack_from('<I', g, p + 20)[0]:]
        colours = [(0, 0, 0, 0)] + [tuple((v >> s & 31)*255//31 for s in (0, 5, 10)) + (255,) for v in struct.unpack_from('<15H', inks, at + ink*32 + 2)]
        im = Image.new('RGBA', (32, 32)); im.putdata([colours[tiles[t//2] >> 4*(t & 1) & 15] for y in range(32) for x in range(32) for t in [(y//8*4 + x//8)*64 + y % 8*8 + x % 8]])
        box = im.getbbox(); foot = Image.new('RGBA', (32, 32)); foot.paste(im.crop(box), (box[0], 32 - (box[3] - box[1]))); foot.save(out / 'sprites' / ('%d.png' % (9100 + who))); sprites[9100 + who] = dict(frames=1, size=[32, 32])
    assert R[1] == dict(who=1, low=32, high=33, female=12)      # Boundless's own on Route 5; Black 2's was a Minccino
    return R

RUNWAY, BRIDGE = 63, 253
def runway(rom, save, done):
    """Elesa's show: what the Gym's code lights up along the runway. Its models lie round the middles of the two pieces of map."""
    N = rom.narc('a/1/0/8'); R = {}; far, near = (16, 0, 16), (16, 0, 48)
    # the lamps of the floor come on one by one: they are shown as in the end
    for name, f, at in (('fans', 3, far), ('fans', 4, near), ('floor', 26, near), ('floor', 24, far), ('floor', 22, far), ('rhythm', 20, far), ('win', 28, far), ('win', 30, far), ('win', 32, far),
                        ('screen', 18, far), ('screen', 12, far), ('spots', 7, None), ('spots', 8, None), ('spots', 9, None), ('spots', 10, None)):
        mesh = 'runway%d' % f; save(mesh, N[f], False, moved=shift(N[f + 1]) if name == 'floor' else {}); R.setdefault(name, []).append(dict(at=at or (0, 0, 0), mesh=[mesh, *done[mesh]]))
    return R
