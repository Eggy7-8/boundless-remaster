"""Reads Aspertia City, Route 19 to Floccesy Ranch and their rooms out of the Boundless ROM into extracted/ (never into git).

    python aspertia.py ROM

meshes/*.glb, textures/*.png, sprites/*.png, ui/*.png,
materials.json (how each texture is drawn), game/scenes.json and game/story.json (what the game itself reads)."""
import base64, json, math, re, shutil, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from nds import Rom, blz, narc, overlays, pages, text
from nitro import Model, Textures, U16, U32, block, glb
from PIL import Image, ImageDraw
from shop import write_shops
import castelia, driftveil, nimbasa

OUT = Path(__file__).parent.parent / 'extracted'
CITY, CENTER = 427, 435
HABITAT = {"It's a mode in the Pok\u00e9dex!": "It's a mode in the DexNav!", 'To use it, open up the Pok\u00e9dex\nand tap the Habitat List button': 'To use it, open up the DexNav\nand press {btn:L} or {btn:R}', 'on the lower left of the Touch Screen!': 'to switch to the Habitat List!'}      # what Bianca says of it
ROOMS = [428, 429, 430, 431, 432, 433, 434, CENTER, 436, 489, 438,    # homes, Center, school, Gym, gate
         437, 439, 440, 441, 442, 443, 446, 444, 445, 614,          # Route 19, Floccesy Town, its rooms, Route 20, the ranch's gate, the ranch, Pledge Grove
         447, 448, 449, 450, 451, 452, 453, 454, 455, 502, 456, 457,     # Virbank City's gate, itself, its homes, the way to the studios, Center, Gym and stage, the Complex
         28, 29, 488, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 53, 54, 55, 56, 58, 59, 60, 61,     # Castelia City: the road round the harbour, Gym, plaza, streets, piers, Center, houses and their floors
         495, 496, 497, 498, 499, 500, 501,     # the sewers and what they lead to
         326, 327, 519, 328, 520, 521, 522, 523, 524, 525, 157, 159, 158, 490,     # Route 4 and its houses, the Desert Resort, Join Avenue
         62, 63, 64, 65, 585, 66, 77, 79, 80, 84, 85, 88, 89, 91, 92, 93, 94, 95,     # Nimbasa City: Gym, amusement park, Center, roller coaster, Gear Station, Musical Theater, stadiums, homes, gates
         329, 330, 383, 384, 253, 518,     # Route 5, its trailer, Route 16, the Driftveil Drawbridge, the inside of a Hidden Grotto
         *range(96, 107), *range(543, 551), 331, 332, 333, 336, 194,     # Driftveil City: Gym, market, Center, hotel, homes; Route 6 and its houses, the entrance of Chargestone Cave
         191, 192, 193, 552, 503, 504, 505, 506, 507, 603,     # the World Tournament, the Plasma Frigate, Relic Passage, Clay Tunnel
         195, 196, 197, 607, 107, 108, 109, 110, 111, 112, 337, 338, 339, 340, 341, 342, 343, 344,     # Chargestone Cave, Mistralton City: itself, Gym, Center, homes, hangar; Route 7, Celestial Tower, the two houses there
         458, 459, 460, 608, 461, *range(531, 543), 462, *range(510, 515), *range(569, 573),     # Lentimas Town, Reversal Mountain (as Black 2 and as White 2), the Strange House
         412, 413, 414, 415, 416, 417, 599, 240, 372, 370, 371, 373,     # Undella Town and Bay, its gate, Route 13
         *range(406, 412), 368, *range(255, 263), 605, 366, 369, 365, 367, *range(120, 136), 601]     # Lacunosa Town, Route 12, Village Bridge, Route 11, Opelucid City
HERO, CYCLING, SURFING, FISHING, SMASH, ROSA = 231, 232, 233, 239, 206, 240
SEE = [(1, 21), (2, 21), (3, 21), (3, 20)]      # pieces of the world only seen from the city
BACKDROPS = (442, 443)                           # the lookout's painted night sky and clouds, for a scene of the DS: here they would stand in the land
UNIT = 16                                        # DS units to a tile; a tile is a metre in the .glb files

rom = Rom(sys.argv[1]); N = {k: rom.narc(v) for k, v in dict(zones='a/0/1/2', land='a/0/0/8', matrix='a/0/0/9', sets='a/0/1/4', people='a/1/2/6',
    story='a/0/0/3', scripts='a/0/5/6', actors='a/0/4/7', sprites='a/0/4/8', effects='a/0/7/4', out_props='a/2/2/5', in_props='a/2/2/6', out_tex='a/1/7/4', in_tex='a/1/7/5').items()}
areas = rom.file('a/0/1/3'); lenses = castelia.cameras(rom)
materials = {}; season_mats = {}; done = {}; lamps = {'o15_286': [[x, 2.6, z] for x in (0, 15) for z in (0, 7)], 'o15_303': [[0, 2.6, 0]]}; sprites = {}      # lamps: Village Bridge's have no painted glow that tells where their light is

def height_tables():
    """The game's own ground slopes and heights, found in its code by how they start."""
    for o in overlays(rom):
        a = o.find(struct.pack('<9h', 0, 0xFFE, 0, -0x727, 0xE4E, 0, 0xFAF, 0x323, 0)); b = o.find(struct.pack('<5i', -0x1FFDF, -0x17FE7, 0x2FFCF, 0, -0xF18E5))
        if a >= 0 and b >= 0: return lambda i: [v/4096 for v in struct.unpack_from('<3h', o, a + i*6)], lambda i: struct.unpack_from('<i', o, b + i*4)[0]/4096
    raise SystemExit('ground height tables not found in this ROM')
slope, offset = height_tables()

ALL = [CITY, *ROOMS]
def header(zone): return struct.unpack_from('<24H', N['zones'][0], zone*48)
def area(zone):
    a = header(zone)[1]; props, tex = struct.unpack_from('<HH', areas, a*10); return props, tex, areas[a*10 + 6] == 1
def sections(d): n = U16(d, 2); o = struct.unpack_from('<%dI' % (n + 1), d, 4); return [d[o[i]:o[i+1]] for i in range(n)]

def grass_tiles(tris):
    """Clip long grass strips into half-tile cells so a foot can deflect the layers locally."""
    def clip(poly, axis, edge, sign):
        out = []
        for a, b in zip(poly[-1:] + poly[:-1], poly):
            da, db = (a[0][axis] - edge)*sign, (b[0][axis] - edge)*sign
            if (da < 0 < db) or (db < 0 < da):
                t = da/(da - db)
                lerp = lambda u, v: tuple(x + (y - x)*t for x, y in zip(u, v))
                out.append((lerp(a[0], b[0]), lerp(a[1], b[1]), tuple(round(v) for v in lerp(a[2], b[2])), a[3]))
            if db >= 0: out.append(b)
        return out

    half = UNIT//2
    for tri in tris:
        lo = [math.floor(min(v[0][axis] for v in tri)/half) for axis in (0, 2)]
        hi = [math.ceil(max(v[0][axis] for v in tri)/half) for axis in (0, 2)]
        for x in range(lo[0], hi[0]):
            strip = clip(clip(list(tri), 0, x*half, 1), 0, (x + 1)*half, -1)
            for z in range(lo[1], hi[1]):
                poly = clip(clip(strip, 2, z*half, 1), 2, (z + 1)*half, -1)
                for i in range(1, len(poly) - 1):
                    a, b, c = (v[0] for v in (poly[0], poly[i], poly[i + 1]))
                    if abs((b[0] - a[0])*(c[2] - a[2]) - (b[2] - a[2])*(c[0] - a[0])) > 1e-8:
                        yield poly[0], poly[i], poly[i + 1]

def tex_bank(tex_id, seasonal=False):
    T = Textures(N['sets'][tex_id]); T.tag = 't%d' % tex_id
    if seasonal: T.seasons = [T] + [Textures(N['sets'][tex_id + s]) for s in range(1, 4)]
    return T

def has_tex(bank, name): return name in bank.tex or any(name in b.tex for b in getattr(bank, 'seasons', ()))

def sheer(im):
    """See-through glass; a house with a few soft edges is none."""
    count = im.convert('RGBA').getchannel('A').histogram(); soft = sum(count[1:255]); return soft > 0 and not (count[255] > .7*sum(count) and soft < .12*sum(count))


def save_model(name, data, outdoor, *banks, moved={}, drop=()):
    """One .glb, with its textures; returns its name."""
    if name in done: return name
    m = Model(data); parts = {}; far = {}; own = Textures(data)
    for mat, bill, tris in m.parts:
        M = m.materials[mat]
        if not M['alpha'] and M['mode'] != 3 and M['tex'] is None: continue
        if M['tex'] and M['tex'].startswith(drop): continue
        if M['name'] in moved: tris = [tuple((v[0], tuple(a + b - c for a, b, c in zip(v[1], M['move'], moved[M['name']])), *v[2:]) for v in t) for t in tris]
        bank = next((b for b in (own, *banks) if has_tex(b, M['tex'])), None)
        if M['tex'] and not bank: print('  no texture', M['tex'], 'for', name); continue
        key = re.sub(r'\W', '_', '%s_%s' % (getattr(bank, 'tag', name), M['tex'])) if M['tex'] else '%s_flat%d' % (name, mat)
        kind = 'opaque'; ims = None
        if M['tex']:
            if getattr(bank, 'seasons', None):
                ims = [b.image(M['tex'], M['pal'] if M['pal'] in b.pal else next(iter(b.pal), None)).convert('RGBA') if M['tex'] in b.tex else Image.new('RGBA', (8, 8), (0, 0, 0, 0)) for b in bank.seasons]
                alphas = [set(x.getchannel('A').get_flattened_data()) for x in ims]
                if all(a == {0} for a in alphas): continue
                kind = 'cutout' if any(0 in a for a in alphas) else 'opaque'
                if any(map(sheer, ims)): kind = 'glass'
                ims = [Image.new('RGBA', (8, 8), (0, 0, 0, 0)) if a == {0} else x for x, a in zip(ims, alphas)]
                im = ims[0]
            else:
                im = bank.image(M['tex'], M['pal'] if M['pal'] in bank.pal else next(iter(bank.pal), None)); a = set(im.getchannel('A').get_flattened_data())
                kind = 'cutout' if 0 in a else 'opaque'
                if sheer(im): kind = 'glass'
                if a == {0}: continue                       # another season's flowers or snow
        else: im = Image.new('RGBA', (8, 8), M['diffuse'] + (255,))
        if M['alpha'] < 31: kind = 'glass'
        if M['tex'] and 'kisetu_yuki' in M['tex']: kind = 'cutout'      # snow on the ground: see-through it takes no light and looks like a grey stain
        if M['tex'] and 'light_hikari' in M['tex']:       # painted glow of lamps: the new game has real light, in the same places
            for t in tris:
                at = [sum(v[0][i] for v in t)/3/UNIT for i in range(3)]
                if all(math.dist(at, l) > 1.5 for l in lamps.setdefault(name, [])): lamps[name].append([round(v, 2) for v in at])
            continue
        if re.fullmatch(r'c03_slamp0\d|c03_slampkg', M['tex'] or '', re.I) or (M['tex'] == 'light' and name.startswith('map')):      # Castelia's: patches of light on the ground
            if 'pkg' not in M['tex']: castelia.glows(tris, lamps.setdefault(name, []))
            continue
        if re.fullmatch(r'slamp03|r04_b_lamp02|out\d+gai02', M['tex'] or ''): castelia.glows(tris, lamps.setdefault(name, []))      # street lamps that are only modelled: Nimbasa's, Route 4's
        if re.fullmatch('w_gra|gra_w', M['tex'] or '', re.I): continue      # shade painted between houses
        if M['tex'] and 'kage' in M['tex']: continue       # painted shadows
        if M['tex'] and M['tex'].endswith('_air'): continue      # a painted haze before the mountains: grey stripes under the new sky
        wrap = M['wrap']; key += '_%d%s' % (wrap, kind[0])
        wraps = [('clamp', 'mirror' if wrap >> 2 + i & 1 else 'wrap')[wrap >> i & 1] for i in (0, 1)]
        shines = float(outdoor and (not M['lights'] or bool(re.fullmatch(r'out\d+gai02', M['tex'] or ''))) and not re.match('c3_kumo_a|c03_foun', M['tex'] or ''))       # clouds and Castelia's fountain take the light of the hour
        if ims:
            by_bytes = {}; slots = []
            for s, sim in enumerate(ims):
                raw = sim.tobytes()
                if raw not in by_bytes:
                    sk = key if not by_bytes else '%s_s%d' % (key, s)
                    by_bytes[raw] = (sk, sim)
                    sim.save(OUT / 'textures' / (sk + '.png'))
                    materials[sk] = dict(kind=kind, sides=M['cull'], alpha=M['alpha']/31 if M['alpha'] else 1, wrap=wraps, glow=shines, billboard=bill, size=sim.size)
                slots.append(by_bytes[raw][0])
            if len(set(slots)) > 1: season_mats[key] = slots
        else:
            im.save(OUT / 'textures' / (key + '.png'))
            materials[key] = dict(kind=kind, sides=M['cull'], alpha=M['alpha']/31 if M['alpha'] else 1, wrap=wraps,
                                  glow=shines, billboard=bill, size=im.size)
        if outdoor and re.fullmatch(r'kusa_ec[123]s?', M['tex'] or '', re.I): tris = grass_tiles(tris)
        (far if name.startswith('map') and ('_yama' in (M['tex'] or '') or M['tex'] == 'c3_sky2') else parts).setdefault(key, []).extend(tris)
    if far: glb(OUT / 'meshes' / (name + '_far.glb'), sorted(far.items()), UNIT); done[name + '_far'] = 1      # mountains: a model of their own, to go on past their piece
    done[name] = []
    if not parts: return name       # it was only paint
    for i, part in enumerate(castelia.quarters(parts, UNIT) if name not in ('ship', 'frigate') else [parts]):
        own = name + '_%d' % i*bool(i); glb(OUT / 'meshes' / (own + '.glb'), sorted(part.items()), UNIT); done[name] += [own]*bool(i)
    return name

class Bundle:
    """The props of an area: id -> model, with the door some have."""
    def __init__(s, number, outdoor):
        s.outdoor = outdoor; s.tag = ('o' if outdoor else 'i') + str(number); d = N['out_props' if outdoor else 'in_props'][number]; o = struct.unpack_from('<%dI' % (U16(d, 2) + 1), d, 4)
        s.tex = Textures(N['out_tex' if outdoor else 'in_tex'][number]); s.tex.tag = s.tag
        parts = [d[o[i]:o[i+1]] for i in range(len(o) - 1)]; n = len(parts)//2
        s.info = {U16(parts[i], 0): (parts[n + i], U16(parts[i], 4), struct.unpack_from('<3h', parts[i], 6)) for i in range(n)}
    def place(s, i, x, y, z, yaw, area_tex):
        model, door, at = s.info[i]
        out = [dict(mesh=save_model('%s_%d' % (s.tag, i), model, s.outdoor, s.tex, area_tex), at=[x, y, z], yaw=yaw)]
        out += [dict(out[0], mesh=m) for m in done[out[0]['mesh']]]
        if out[0]['mesh'] in lamps: out[0]['lamps'] = lamps[out[0]['mesh']]
        if door != 0xFFFF and door in s.info:
            assert yaw == 0, 'shortcut: the door of a turned building is not turned with it'
            out += [dict(p, door=True) for p in s.place(door, x + at[0]/UNIT, y + at[1]/UNIT, z + at[2]/UNIT, yaw, area_tex)]
        return out

PC = 214      # the tile the game's own code answers with script 10090, the PC (overlay 36's table of tiles)
GROUND = {4: '"', 6: ':', 61: '~', 63: '~', 65: '~', 67: '~', 68: '~'}; LEDGES = {114: '>', 115: '<', 117: 'v'}
def piece(file, zone, ox, oz, seen=None):
    """A 32x32-tile map piece whose first tile is at (ox, oz): its models and its tiles (# blocked, P the PC, . free, " tall grass, : dark grass, ~ water, > < v ledges to jump down, "," a cave's floor or deep sand where wild Pokemon live; height)."""
    props, tex, outdoor = area(zone); seasonal = lambda z: areas[header(z)[1]*10 + 9] == 1
    T = tex_bank(driftveil.ICE.get(file, tex), outdoor and seasonal(zone)); B = Bundle(props, outdoor)
    seen_z = seen or zone; other = area(seen_z)[1]; S = tex_bank(other, area(seen_z)[2] and seasonal(seen_z))      # where two zones meet, a piece also uses the other one's
    model, *grounds, placed = sections(N['land'][file]); cx, cz = ox + 16, oz + 16
    models = [dict(mesh=save_model('map%d' % file, model, outdoor, T, S, B.tex), at=[cx, 0, cz], yaw=0)]
    models += [dict(models[0], mesh=m) for m in done[models[0]['mesh']]]
    if models[0]['mesh'] in lamps: models[0]['lamps'] = lamps[models[0]['mesh']]
    if models[0]['mesh'] + '_far' in done: models.append(dict(models[0], mesh=models[0]['mesh'] + '_far'))
    iced = Bundle({266: 66, 270: 67}[driftveil.ICE[file]], True) if file in driftveil.ICE else B      # the frozen city has an area of its own, whose Center is another
    for i in range(U32(placed, 0)):
        x, y, z = (v/4096/UNIT for v in struct.unpack_from('<3i', placed, 4 + i*16)); yaw = U16(placed, 16 + i*16)*360/65536; n = struct.unpack_from('>H', placed, 18 + i*16)[0]
        if outdoor and n in BACKDROPS: continue
        if n in B.info: models += B.place(n, cx + x, y, cz - z, yaw, T)    # north is plus here, unlike everywhere else
        elif n in iced.info: models += iced.place(n, cx + x, y, cz - z, yaw, T)
        else: print('  prop', n, 'is not in bundle', B.tag)
    if not grounds: return models, 0, 0, []
    w, h, tiles = tiles_of(grounds[0]); return models, w, h, tiles

def tiles_of(ground):
    w, h = struct.unpack_from('<HH', ground); splits = 4 + w*h*8; tiles = []; whole = len(ground) == 4 + w*h*24      # Join Avenue's: each tile with its own slopes and heights, no table
    what = lambda kind: 'P' if kind & 0xFFFF == PC else LEDGES.get(kind & 0xFFFF) or ('~' if (kind & 0xFFFF) in (65, 68) else '#' if kind >> 16 & 1 else GROUND.get(kind & 0xFFFF, ',' if kind >> 16 & 6 == 4 else '.'))     # flag 4: wild Pokemon live here, 2: water
    for i in range(w*h):
        sh, off, kind = struct.unpack_from('<HHI', ground, 4 + i*8) if not whole else (0, 0, U32(ground, 24 + i*24)); x = (i % w)*16 + 8 - w*8; z = (i//w)*16 + 8 - h*8
        if sh & 3 == 2: s0, s1, o0, o1 = struct.unpack_from('<4H', ground, splits + off*8); sh = s1 << 2; off = o1    # the half at the middle
        if sh & 3 == 1: tiles.append((what(kind), 0)); continue
        n, down = ([v/4096 for v in struct.unpack_from('<3h', ground, 4 + i*24)], struct.unpack_from('<i', ground, 16 + i*24)[0]/4096) if whole else (slope(sh >> 2), offset(off)); tiles.append((what(kind), round(-(down + n[0]*x - n[2]*z)/n[1]/UNIT, 4)))
    return w, h, tiles

def machines():
    """item -> move of every TM and HM, from the game's own code."""
    at, _, _, size = struct.unpack_from('<4I', rom.d, 0x20); d = blz(rom.d[at:at + size]); p = d.find(struct.pack('<4H', 468, 337, 473, 347)); assert p > 0, 'no table of TMs'
    said = lambda bank: [[c for c in v if 32 < c < 0xF000] for v in text(rom.narc('a/0/0/2')[bank])]; goods, moves = said(63), said(402); own = {}
    for i in range(1024, 1123):     # Boundless's own, TM96 to 194, told by their descriptions, the moves' own. shortcut: ten that are worded differently have no name; when one of them is given to the player
        if same := [k for k, v in enumerate(moves) if v == goods[i]]: own[i] = same[-1]
    return {**dict(zip([*range(328, 426), 618, 619, 620], struct.unpack_from('<101H', d, p))), **own}     # TM01 to 92, the HMs, TM93 to 95

COMMANDS = json.loads((Path(__file__).parent / 'commands.json').read_text('utf8'))
SIZE = dict(B=1, H=2, I=4, A=2, V=2)
tunes = set(); foes = set()       # that the scripts ask for
def follow(d, own=0):
    """Checks that a script file can be read to every end, and returns the looks of the people it makes appear. own: what its place's own commands have more in commands.json."""
    todo = []; p = 0; seen = set(); looks = set(); given = {}; asked = set()     # given: the numbers put into each variable; asked: the variables that name a trainer
    while U16(d, p) != 0xFD13: todo.append(p + 4 + U32(d, p) & 0xFFFFFFFF); p += 4
    while todo:
        p = todo.pop()
        while p not in seen:
            seen.add(p); op = U16(d, p); op += own*(op >= 1000)
            if str(op) not in COMMANDS['commands']: print('  unknown command', op, 'at', hex(p)); break
            q = p + 2 + sum(SIZE[c] for c in COMMANDS['commands'][str(op)][1]); assert q <= len(d), hex(p)
            if op in (0x04, 0x1E, 0x1F, 0x20): todo.append(q + U32(d, q - 4) & 0xFFFFFFFF)
            if op in (0x98, 0x9F, 0x235) and U16(d, p + 2) < 0x4000: tunes.add(U16(d, p + 2))
            if op == 0x69: looks.add(U16(d, p + 10))
            if op == 0x28: given.setdefault(U16(d, p + 2), set()).add(U16(d, p + 4)); looks.update([U16(d, p + 4)] if 0x4020 <= U16(d, p + 2) < 0x4030 and U16(d, p + 4) else [])      # the looks a script picks for persons 162 to 177
            if op == 0x86: foes.update(v for v in struct.unpack_from('<3H', d, p + 2) if 0 < v < 0x4000)     # the partner and two trainers
            if op == 0x85: asked.add(U16(d, p + 2)); foes.update(v for v in (U16(d, p + 2), U16(d, p + 4)) if 0 < v < 0x4000)
            if op in (0x02, 0x05, 0x1D, 0x1E): break
            p = q
    foes.update(v for a in asked for v in given.get(a, ()) if v)
    return looks

def at_times(d):
    """A zone's own list of scripts: those for coming in (first, then with the people there), and those waiting for a variable's value."""
    first = []; then = []; when = []; p = 0
    while p + 6 <= len(d) and (kind := U16(d, p)):
        v = U32(d, p + 2); p += 6
        if kind == 2: first.append(v)
        elif kind == 4: then.append(v)
        elif kind == 1:
            q = p + v
            while U16(d, q): when.append(struct.unpack_from('<3H', d, q)); q += 6
    return dict(first=first, then=then, when=when)

def sprite(code):
    if code in sprites: return code
    t = N['actors'][0]; r = next((t[p:p+28] for p in range(4, len(t), 28) if U16(t, p) == code), None)
    if not r: return None                           # one whose looks the story decides
    T = Textures(N['sprites'][U16(r, 16)])
    fr = [T.image(n, next(iter(T.pal))) for n in T.tex]; w, h = fr[0].size; sheet = Image.new('RGBA', (w*len(fr), h))
    for i, f in enumerate(fr): sheet.paste(f, (i*w, 0))
    sheet.save(OUT / 'sprites' / ('%d.png' % code)); sprites[code] = dict(frames=len(fr), size=[w, h]); return code

def font(d):
    """The game's own dialogue letters -> ui/font.png, 16 to a row, and each character's place and width."""
    at = lambda k: d.find(k) + 8
    g = at(b'PLGC'); cw, ch, size, _, _, bpp = struct.unpack_from('<BBHBBB', d, g); g += 8; n = (U32(d, at(b'PLGC') - 4) - 16)//size
    sheet, light = (Image.new('RGBA', (16*cw, (n + 15)//16*ch)) for _ in 'ab')       # dark letters, and light ones for dark panels
    ink = [(0, 0, 0, 0), (82, 74, 82, 255), (173, 173, 181, 255), (255, 255, 255, 255)]; bright = [(0, 0, 0, 0), (250, 250, 252, 255), (52, 54, 66, 255), (0, 0, 0, 0)]
    for i in range(n):
        bits = int.from_bytes(d[g + i*size + 3:g + (i + 1)*size], 'big')   # after its left gap, width and step
        for p in range(cw*ch): at2 = (i % 16*cw + p % cw, i//16*ch + p//cw); v = bits >> ((size - 3)*8 - (p + 1)*bpp) & 3; sheet.putpixel(at2, ink[v]); light.putpixel(at2, bright[v])
    sheet.save(OUT / 'ui' / 'font.png'); light.save(OUT / 'ui' / 'light.png'); chars = {}; p = 0
    while (p := d.find(b'PAMC', p)) >= 0:
        a, b, kind = struct.unpack_from('<HHI', d, p + 8); q = p + 20; p += 4
        if kind == 0: chars.update({c: U16(d, q) + c - a for c in range(a, b + 1)})
        elif kind == 1: chars.update({c: U16(d, q + (c - a)*2) for c in range(a, b + 1)})
        else: chars.update({U16(d, q + 2 + i*4): U16(d, q + 4 + i*4) for i in range(U16(d, q))})
    return dict(cell=[cw, ch], chars={str(c): [i, d[g + i*size], d[g + i*size + 2]] for c, i in chars.items() if i < n})

WAYS = {2: '0123', 3: '0123', 4: '01', 5: '23', 6: '02', 7: '03', 8: '12', 9: '13', 10: '012', 11: '013', 12: '023', 13: '123', 45: '01', 46: '23', 39: '01', 40: '23', 42: '0123'}   # the last three are guesses. movement code -> where they turn at random (up down left right); 3 to 5 and the guesses also walk

def scene(zone, more=()):
    H = header(zone); m = N['matrix'][H[2]]; zoned, mw, mh = struct.unpack_from('<IHH', m); cells = struct.unpack_from('<%dI' % (mw*mh), m, 8)
    owner = struct.unpack_from('<%dI' % (mw*mh), m, 8 + 4*mw*mh) if zoned else [zone]*(mw*mh)
    mine = [(i % mw, i//mw) for i in range(mw*mh) if owner[i] == zone and cells[i] != 0xFFFFFFFF]
    x0, z0 = min(c[0] for c in mine)*32 - castelia.WEST.get(zone, 0), min(c[1] for c in mine)*32; models = []; grid = {}; changed = []
    if zoned and zone != CITY: more = [(cx, cz) for cz in range(mh) for cx in range(mw) if (cx, cz) not in mine and cells[cz*mw + cx] != 0xFFFFFFFF and any(abs(cx - a) < 2 and abs(cz - b) < 2 for a, b in mine)]
    beside = [dict(to=owner[cz*mw + cx], x=cx*32 - x0, z=cz*32 - z0) for cx, cz in more if zone != CITY and owner[cz*mw + cx] in ALL and any(abs(cx - a) + abs(cz - b) == 1 for a, b in mine)]    # walked into without a door
    for cx, cz in mine + list(more):
        ms, w, h, tiles = piece(cells[cz*mw + cx], owner[cz*mw + cx] if owner[cz*mw + cx] < len(N['zones'][0])//48 else zone, cx*32 - x0, cz*32 - z0, zone); models += ms
        base = cells[cz*mw + cx]; swaps = []      # other pieces of map in its place: in White 2, and after something has happened
        if H[2] == 0:
            if base in driftveil.WHITE: swaps.append((1, None, driftveil.WHITE[base]))
            for white, own in ((0, base), (1, driftveil.WHITE.get(base))):
                if own in driftveil.CHANGES: event, other = driftveil.CHANGES[own]; swaps.append((white if base in driftveil.WHITE else None, event, other))
        for m in ms:
            if base in driftveil.WHITE: m['white'] = 0
            if any(event is not None for _, event, _ in swaps): m['only'] = [next(event for _, event, _ in swaps if event is not None), 0]
        iced = {event for _, event, _ in swaps if event is not None}
        for white, event, other in swaps:
            later, _, _, there = piece(other, owner[cz*mw + cx], cx*32 - x0, cz*32 - z0, zone)
            models += [dict(m, **({} if white is None else dict(white=white)), **(dict(only=[event, 1]) if event is not None else dict(only=[min(iced), 0]) if iced else {})) for m in later]
            differ = [[cx*32 - x0 + i % w, cz*32 - z0 + i//w, *t] for i, (t, was) in enumerate(zip(there, tiles)) if t != was]
            if differ and (cx, cz) in mine: changed.append([white, event, differ])
        if (cx, cz) in mine: grid.update({(cx*32 - x0 + i % w, cz*32 - z0 + i//w): t for i, t in enumerate(tiles)})
    extra = dict(changed=changed) if changed else {}; rails = None; bend = {}
    if zone == nimbasa.COASTER: extra['coaster'] = nimbasa.coaster(rom, save_model, done)
    if zone == nimbasa.RUNWAY: extra['runway'] = nimbasa.runway(rom, save_model, done)
    if zone in (driftveil.MINE, driftveil.LIFT): extra['mine'] = driftveil.mine(rom, zone, save_model, done)
    if zone in castelia.RAILS:
        rails = castelia.Rails(rom, zone); bend = {k: v for k, v in rails.cells.items() if min(k) >= 0 and (v[4] or grid.get(k, '#')[0] == '#')}; grid.update({k: ('.' if v[4] else '#', v[3]) for k, v in bend.items()})
        if bend: extra['bend'] = [[*k, v[0] + castelia.WEST.get(zone, 0), *v[1:3], *v[5:]] for k, v in bend.items()]
    if zone == castelia.GYM:
        models += [dict(models[1], mesh=next(m['mesh'] for m in models if m['mesh'].endswith('_147')), at=at) for at in ([8, 0, 4.5], [25, 20, 15.5])]      # two that the ROM's code puts there: the way back from Burgh, and Jack's
        model, *grounds, _ = sections(N['land'][cells[0]]); props = [m['at'] for m in models if m['mesh'].split('_')[-1] in ('146', '147', '148')]; assert len(props) == 10
        grid, bend = castelia.floors(model, [{(i % 32, i//32): t for i, t in enumerate(tiles_of(g)[2])} for g in grounds], props); extra.update(bend=[[*k, *v, 0, 0, 0] for k, v in bend.items()], cocoons=castelia.cocoons(rom))
    floor = lambda x, y: x + y//castelia.FLOOR*castelia.ROOM if zone == castelia.GYM else x
    if zone == CITY:    # nothing lies east and west of it: the woods at its edge go on as in a mirror. A piece reaches 8 tiles past its 32
        models += [dict(m, at=[edge*2 - m['at'][0], *m['at'][1:]], mirror=1) for m in models if m['mesh'] in ['map%d' % cells[cz*mw + cx] for cx, cz in mine] for edge in (-8, 40)]
        models += [dict(m, at=[-25*2 - m['at'][0], *m['at'][1:]], mirror=1) for m in models if m['mesh'].startswith('map%d' % cells[21*mw + 1])]    # the hills north-west of it end at -25
    if zone == CITY: models += [dict(m, at=[32.4*2 - m['at'][0], *m['at'][1:]], mirror=1) for m in models if m['mesh'] == 'map%d_far' % cells[21*mw + 1] and 'mirror' not in m]    # and the mountains also end in the east
    W, D = max(k[0] for k in grid) + 1, max(k[1] for k in grid) + 1; e = N['people'][H[11]]; a, b, c, d = e[4:8]; p = 8
    signs = []; people = []; doors = []
    for i in range(a):
        s, _, _, railed, x, z, _ = struct.unpack_from('<4H3i', e, p); p += 20
        if railed and s: x, z = rails.tile(*struct.unpack_from('<3H', e, p - 12))
        if s: signs.append(dict(x=x - x0, z=z - z0, script=s))
    for i in range(b):
        v = [*struct.unpack_from('<18H', e, p)]; p += 36; picked = dict(look=0x4020 + v[1] - 162) if zone in (343, 120, 240) and v[1] in (162, 163) else {}; v[1] = 129 if picked else ROSA if v[1] == 162 else v[1]      # 162: whichever of the two heroes the player is not; in 343 the trade house's Pokemon, picked by its script
        if sprite(v[1]) is None: print('  person', v[0], 'has no looks of their own'); continue
        x, z = rails.tile(*v[14:17]) if rails and v[12] else (floor(v[14] - x0, v[17]), v[15] - z0)
        people.append(dict(id=v[0], sprite=v[1], x=x, z=z, facing=v[6], ways=[int(w) for w in WAYS.get(v[2], '')], walks=v[2] in (3, 4, 5, 39, 40, 42), sight=v[7] if v[3] else 0, area=[99 if r == 0xFFFF else r for r in v[10:12]],
                           script=v[5], hidden=v[4], **picked, **(dict(over=1) if zone == 255 and v[12] else {}), **(dict(param=v[7]) if 10520 <= v[5] < 10530 else {})))       # not there while the story has the flag "hidden" set
    for i in range(c):
        v = struct.unpack_from('<4H3H3H', e, p); p += 20
        x, z, w, h = rails.box(*v[4:9]) if v[3] else (v[4]//16 - x0, v[6]//16 - z0, *v[7:9])
        doors.append(dict(to=v[0], door=v[1], way=v[2] & 255, x=x, z=z, w=w, h=h))      # walked through going 1 down, 2 up, 3 or 4 sideways
    triggers = [dict(script=v[0], value=v[1], var=v[2], **(dict(over=1) if zone == 255 and v[4] else {}), **dict(zip('xzwh', rails.box(*v[5:10]) if v[4] else (floor(v[5] - x0, v[9]//16), v[6] - z0, *v[7:9])))) for v in (struct.unpack_from('<11H', e, p + i*22) for i in range(d))]
    if H[14] >> 9 not in (0, 24) and (area(zone)[2] or zone == castelia.GYM): extra['pitch'] = 20.75 if zone == 28 else lenses[H[14] >> 9][0]      # the harbour road's own camera is one of its rails'
    if zone == nimbasa.AVENUE: extra['pitch'] = lenses[H[14] >> 9][0]; models = [dict(m, shadeless=1) for m in models]      # under a roof of glass and steel: it would be dark
    if zone in (108, 338, 339, 340, 341): models = [dict(m, shadeless=1) if m['mesh'].startswith('map') else m for m in models]      # the Tower's and the hangar's high walls would shut the light out
    if zone in (nimbasa.AVENUE, nimbasa.BRIDGE): extra['away'] = lenses[H[14] >> 9][1]      # below the beams overhead
    if zone in range(495, 500): extra['pitch'] = lenses[0][0]      # the sewers' walls would hide who walks behind them, seen as flat as other rooms are here
    for look in follow(N['scripts'][H[3]], driftveil.own(H[3])): sprite(look)
    get = lambda x, z: grid.get((x, z), ('#', 0)); models = [m for m in models if (OUT / 'meshes' / (m['mesh'] + '.glb')).exists()]
    # The low bits separate rain variants, the desert sandstorm, snow, and the Giant Chasm haze.
    weather = {1: 'rain', 2: 'rain', 3: 'sand', 12: 'sand', 4: 'snow', 5: 'snow', 8: 'fog', 9: 'fog'}.get(H[14] & 0x3F, 'clear') if area(zone)[2] else 'clear'
    return dict(**extra, zone=zone, beside=beside, weather=weather, x0=x0, z0=z0, script=H[3], text=H[5], triggers=triggers, **at_times(N['scripts'][H[4]]), outside=area(zone)[2], music=H[6], **(dict(tunes=H[6:10]) if len(set(H[6:10])) > 1 else {}), w=W, h=D, blocked=[''.join(get(x, z)[0] for x in range(W)) for z in range(D)],
                height=[[get(x, z)[1] for x in range(W)] for z in range(D)], models=models, people=people, signs=signs, doors=doors)

if __name__ == '__main__':
    import avatars
    avatars.export(sys.argv[1])
    for d in ('meshes', 'textures', 'sprites', 'ui', 'game'): shutil.rmtree(OUT / d, ignore_errors=True); (OUT / d).mkdir(parents=True)
    scenes = {str(CITY): scene(CITY, SEE), **{str(z): scene(z) for z in ROOMS}}
    for s in (HERO, CYCLING, SURFING, FISHING, SMASH): sprite(s)
    save_model('hero_ride', N['effects'][49], True); save_model('boulder', N['sprites'][0], True)
    def effect_strip(code, fid, names, size):
        T = Textures(N['effects'][fid]); sheet = Image.new('RGBA', (size*len(names), size))
        for i, n in enumerate(names):
            im = T.image(n, next(iter(T.pal))); sheet.paste(im, (i*size + (size - im.width)//2, size - im.height))
        sheet.save(OUT / 'sprites' / ('%d.png' % code)); sprites[code] = dict(frames=len(names), size=[size, size])
    effect_strip(9001, 45, ['ripple.1', 'ripple.2', 'ripple.3', 'ripple.4'], 32)
    effect_strip(9002, 56, ['sibuki.1', 'sibuki.2'], 32)
    effect_strip(9003, 84, ['fishing_lure.1', 'fishing_lure.2', 'fishing_lure.3'], 16)
    effect_strip(9004, 82, ['slash', 'basi'], 32)
    effect_strip(9005, 94, ['mv_kusa.1', 'mv_kusa.2', 'mv_kusa.3'], 32)
    effect_strip(9006, 77, ['kemuri.1', 'kemuri.2', 'hahen1', 'hahen2'], 32)
    # what the game shows must hold together, or the conversion is wrong
    for z, s in scenes.items():
        for q in s['people'] + s['doors']: assert (0 <= q['x'] < s['w'] and 0 <= q['z'] < s['h']) or (z in ('406', '461') and q['x'] in (-1, -2, -6)), (z, q)      # those of Lacunosa and the mountain stand a step into the place beside them
    door = scenes[str(CITY)]['doors'][5]; assert door['to'] == CENTER and scenes[str(CENTER)]['doors'][0]['to'] == CITY
    city = scenes[str(CITY)]; own = [m['at'] for m in city['models'] if m.get('door')]    # doors stand where they are walked into (the school's has no model)
    assert sum(any(abs(x - q['x']) < 1.6 and abs(z - q['z'] - .5) < 1.1 for x, _, z in own) for q in city['doors']) == 5
    for z, s in scenes.items():     # where one zone can be left for the next on foot
        for b in s['beside']:
            t = scenes[str(b['to'])]; free = lambda q, x, y: 0 <= x < q['w'] and 0 <= y < q['h'] and q['blocked'][y][x] in '.,"'; dx, dz = s['x0'] - t['x0'], s['z0'] - t['z0']
            n = sum(free(s, x, y) and free(t, x + a + dx, y + c + dz) for y in range(s['h']) for x in range(s['w']) for a, c in ((1, 0), (-1, 0), (0, 1), (0, -1)) if not (0 <= x + a < s['w'] and 0 <= y + c < s['h'])); print(z, '->', b['to'], n, 'tiles wide')
    save_model('ship', rom.narc('a/1/4/8')[16], True); [sprite(k) for k in castelia.CROWD]
    shared = COMMANDS['shared']; files = {s['script'] for s in scenes.values()} | {g[2] for g in shared}; texts = {s['text'] for s in scenes.values()} | {g[3] for g in shared}
    tunes.update(driftveil.TUNES); [sprite(k) for k in driftveil.CUP_LOOKS]
    tms = machines(); assert tms[410] == 526 and tms[420] == 15 and tms[620] == 555 and tms[1024] == 581      # Work Up, Cut, Snarl
    phrases = {k: [''.join(map(chr, v)) for v in (text(rom.narc('a/0/0/2')[bank])[i] for i in some)] for k, bank, some in ((2, 164, (1, 16, 17, 14, 15, 35)), (3, 169, (10, 8, 1, 2, 4, 13)))}; assert phrases[2][0] == 'HELLO' and phrases[3][0] == 'WOW'
    story = dict(phrases=phrases, grottos=nimbasa.grottos(rom, sys.argv[1], OUT, sprites), tms=tms, commands=COMMANDS['commands'], shared=shared, scripts={f: base64.b64encode(N['scripts'][f]).decode() for f in files}, texts={t: [pages(v) for v in text(N['story'][t])] for t in texts},
                 names={k: [''.join(chr(c) for c in v if c < 0xF000) for v in text(rom.narc('a/0/0/2')[bank])] for k, bank in dict(species=90, items=64, natures=27, classes=383, moves=403).items()})
    for was, now in HABITAT.items():      # the Habitat List is in the DexNav here
        page, = (p for p in story['texts'][651] if was in p); page[page.index(was)] = now
    (OUT / 'materials.json').write_text(json.dumps(materials, indent=1)); (OUT / 'game' / 'story.json').write_text(json.dumps(story, ensure_ascii=False), 'utf8'); (OUT / 'game' / 'scenes.json').write_text(json.dumps(dict(hero=HERO, cycling_sprite=CYCLING, cycling_music=1012, surfing_sprite=SURFING, surfing_music=1013, fishing_sprite=FISHING, smash_sprite=SMASH, tunes=sorted(tunes), foes=sorted(foes), font=font(rom.narc('a/0/2/3')[0]), sprites=sprites, seasons=season_mats, scenes=scenes), ensure_ascii=False), 'utf8')
    write_shops(rom, OUT / 'game')
    for z, s in scenes.items(): print(z, s['w'], 'x', s['h'], len(s['models']), 'models', len(s['people']), 'people', len(s['signs']), 'signs', len(s['doors']), 'doors')
    print(len(done), 'meshes', len(materials), 'materials', len(sprites), 'sprites')
