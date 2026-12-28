"""Reads Aspertia City and its rooms out of the Boundless ROM into extracted/ (never into git).

    python aspertia.py ROM

meshes/*.glb, textures/*.png, sprites/*.png, ui/*.png,
materials.json (how each texture is drawn), game/scenes.json (what the game itself reads)."""
import json, re, shutil, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from nds import Rom, narc, overlays, text
from nitro import Model, Textures, U16, U32, block, glb
from PIL import Image, ImageDraw

OUT = Path(__file__).parent.parent / 'extracted'
CITY, CENTER = 427, 435
ROOMS = [428, 429, 430, 431, 432, 433, 434, CENTER, 436, 489, 438]    # homes, Center, school, Gym, gate
HERO = 231
SEE = [(1, 21), (2, 21), (3, 21), (3, 20)]      # pieces of the world only seen from the city
BACKDROPS = (442, 443)                           # the lookout's painted night sky and clouds, for a scene of the DS: here they would stand in the land
UNIT = 16                                        # DS units to a tile; a tile is a metre in the .glb files

rom = Rom(sys.argv[1]); N = {k: rom.narc(v) for k, v in dict(zones='a/0/1/2', land='a/0/0/8', matrix='a/0/0/9', sets='a/0/1/4', people='a/1/2/6',
    story='a/0/0/3', scripts='a/0/5/6', actors='a/0/4/7', sprites='a/0/4/8', out_props='a/2/2/5', in_props='a/2/2/6', out_tex='a/1/7/4', in_tex='a/1/7/5').items()}
areas = rom.file('a/0/1/3')
materials = {}; done = {}; sprites = {}

def height_tables():
    """The game's own ground slopes and heights, found in its code by how they start."""
    for o in overlays(rom):
        a = o.find(struct.pack('<9h', 0, 0xFFE, 0, -0x727, 0xE4E, 0, 0xFAF, 0x323, 0)); b = o.find(struct.pack('<5i', -0x1FFDF, -0x17FE7, 0x2FFCF, 0, -0xF18E5))
        if a >= 0 and b >= 0: return lambda i: [v/4096 for v in struct.unpack_from('<3h', o, a + i*6)], lambda i: struct.unpack_from('<i', o, b + i*4)[0]/4096
    raise SystemExit('ground height tables not found in this ROM')
slope, offset = height_tables()

def header(zone): return struct.unpack_from('<24H', N['zones'][0], zone*48)
def area(zone):
    a = header(zone)[1]; props, tex = struct.unpack_from('<HH', areas, a*10); return props, tex, areas[a*10 + 6] == 1
def sections(d): n = U16(d, 2); o = struct.unpack_from('<%dI' % (n + 1), d, 4); return [d[o[i]:o[i+1]] for i in range(n)]

def save_model(name, data, outdoor, *banks):
    """One .glb, with its textures; returns its name."""
    if name in done: return name
    m = Model(data); parts = {}; own = Textures(data)
    for mat, bill, tris in m.parts:
        M = m.materials[mat]
        if not M['alpha'] and M['mode'] != 3 and M['tex'] is None: continue
        bank = next((b for b in (own, *banks) if M['tex'] in b.tex), None)
        if M['tex'] and not bank: print('  no texture', M['tex'], 'for', name); continue
        key = re.sub(r'\W', '_', '%s_%s' % (getattr(bank, 'tag', name), M['tex'])) if M['tex'] else '%s_flat%d' % (name, mat)
        kind = 'opaque'
        if M['tex']:
            im = bank.image(M['tex'], M['pal'] if M['pal'] in bank.pal else next(iter(bank.pal), None)); a = set(im.getchannel('A').get_flattened_data())
            kind = 'cutout' if 0 in a else 'opaque'
            if len(a - {0, 255}) > 0: kind = 'glass'
            if a == {0}: continue                       # another season's flowers or snow
        else: im = Image.new('RGBA', (8, 8), M['diffuse'] + (255,))
        if M['alpha'] < 31: kind = 'glass'
        if M['tex'] and 'kage' in M['tex']: continue       # painted shadows: the new game casts real ones
        wrap = M['wrap']; key += '_%d%s' % (wrap, kind[0])
        im.save(OUT / 'textures' / (key + '.png'))
        materials[key] = dict(kind=kind, sides=M['cull'], alpha=M['alpha']/31 if M['alpha'] else 1, wrap=[('clamp', 'mirror' if wrap >> 2 + i & 1 else 'wrap')[wrap >> i & 1] for i in (0, 1)],
                              glow=float(outdoor and not M['lights']), billboard=bill, size=im.size)
        parts.setdefault(key, []).extend(tris)
    glb(OUT / 'meshes' / (name + '.glb'), sorted(parts.items()), UNIT); done[name] = 1; return name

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
        if door != 0xFFFF and door in s.info:
            assert yaw == 0, 'shortcut: the door of a turned building is not turned with it'
            out += [dict(p, door=True) for p in s.place(door, x + at[0]/UNIT, y + at[1]/UNIT, z + at[2]/UNIT, yaw, area_tex)]
        return out

def piece(file, zone, ox, oz):
    """A 32x32-tile map piece whose first tile is at (ox, oz): its models and its tiles (blocked, height)."""
    props, tex, outdoor = area(zone); T = Textures(N['sets'][tex]); T.tag = 't%d' % tex; B = Bundle(props, outdoor)
    model, ground, *_, placed = sections(N['land'][file]); cx, cz = ox + 16, oz + 16
    models = [dict(mesh=save_model('map%d' % file, model, outdoor, T, B.tex), at=[cx, 0, cz], yaw=0)]
    for i in range(U32(placed, 0)):
        x, y, z = (v/4096/UNIT for v in struct.unpack_from('<3i', placed, 4 + i*16)); yaw = U16(placed, 16 + i*16)*360/65536; n = struct.unpack_from('>H', placed, 18 + i*16)[0]
        if outdoor and n in BACKDROPS: continue
        if n in B.info: models += B.place(n, cx + x, y, cz - z, yaw, T)    # north is plus here, unlike everywhere else
        else: print('  prop', n, 'is not in bundle', B.tag)
    w, h = struct.unpack_from('<HH', ground); splits = 4 + w*h*8; tiles = []
    for i in range(w*h):
        sh, off, kind = struct.unpack_from('<HHI', ground, 4 + i*8); x = (i % w)*16 + 8 - w*8; z = (i//w)*16 + 8 - h*8
        if sh & 3 == 2: s0, s1, o0, o1 = struct.unpack_from('<4H', ground, splits + off*8); sh = s1 << 2; off = o1    # the half at the middle
        if sh & 3 == 1: tiles.append((kind >> 16 & 1, 0)); continue
        n = slope(sh >> 2); tiles.append((kind >> 16 & 1, round(-(offset(off) + n[0]*x - n[2]*z)/n[1]/UNIT, 4)))
    return models, w, h, tiles

BUTTON = re.compile(r'\b(A|B|X|Y|L|R|START|SELECT)(?=\s+[Bb]utton\b)|(?<=[Pp]ress )(L|R|START|SELECT)\b')
def pages(v):
    """A message's pages; {PLAYER}, {RIVAL} and buttons as {btn:B}, for the game to fill in."""
    out = ''; i = 0
    while i < len(v):
        if v[i] == 0xF000:
            code, n = v[i+1], v[i+2]
            if code in (0xBE00, 0xBE01): out += '\f'
            elif code == 0x100: out += '{PLAYER}' if v[i+3] == 0 else '{RIVAL}'
            i += 3 + n; continue
        out += '\n' if v[i] == 0xFFFE else chr(v[i]); i += 1
    return [BUTTON.sub(lambda m: '{btn:%s}' % m[0], p.strip()) for p in out.split('\f') if p.strip()]

# The script commands that only talk, wait or choose what comes next: number -> its operands. Any other ends the reading.
# Checked against the ROM; from notes/chatgpt/scripts.md and github.com/fuddlesworth/pokebw2 (tools/script/field_commands.json)
TALK = {0x03: 'H', 0x04: 'I', 0x05: '', 0x08: 'H', 0x09: 'H', 0x0A: 'H', 0x10: 'H', 0x11: 'H', 0x19: 'HH', 0x1A: 'HH', 0x1E: 'I', 0x1F: 'BI', 0x20: 'BI', 0x25: 'HH', 0x28: 'HH', 0x2A: 'HH',
        0x2E: '', 0x2F: '', 0x30: '', 0x31: '', 0x32: '', 0x34: 'HH', 0x36: '', 0x38: 'HB', 0x39: '', 0x3C: '5H', 0x3D: '4H', 0x3E: '', 0x3F: '', 0x43: 'HH', 0x44: '', 0x48: '6H', 0x4B: '',
        0x4C: 'B', 0x74: '', 0x8B: 'H', 0x97: 'HH', 0xA6: 'H', 0xA8: '', 0xAB: 'HH', 0xAC: '', 0xD5: 'HH', 0x276: 'HH', 0x290: 'B'}
ASKS = (0x47, 0xAF, 0xB2)       # yes or no, and lists to choose from
COMPARE = [lambda x, y: x < y, lambda x, y: x == y, lambda x, y: x > y, lambda x, y: x <= y, lambda x, y: x >= y, lambda x, y: x != y, lambda x, y: 1 in (x, y), lambda x, y: x == y == 1]

def said(zone, script):
    """What a script of the zone says at the very start of the story (no flag set, every variable 0), up to where it does more than talk."""
    if not script: return []
    d = N['scripts'][header(zone)[3]]; at = 0
    for _ in range(script):
        if U16(d, at) == 0xFD13: return []
        p = at + 4 + U32(d, at); at += 4
    bank = text(N['story'][header(zone)[5]]); out = []; var = {}; stack = []; back = []; last = (0, 0)
    value = lambda v: var.get(v, 0) if v >= 0x4000 else v
    for _ in range(400):            # a script can go round and round until something changes
        op = U16(d, p)
        if op in ASKS: out = out[:-1]       # nothing can be answered yet, so the question is left out
        if op not in TALK: break
        form = '<' + TALK[op]; a = struct.unpack_from(form, d, p + 2); p += 2 + struct.calcsize(form); n = None
        if op in (0x04, 0x1E, 0x1F, 0x20):
            if op < 0x1F or (stack.pop() != 1 if a[0] == 0xFF else COMPARE[a[0]](*last)):
                if op in (0x04, 0x20): back.append(p)
                p = p + a[-1] & 0xFFFFFFFF
        elif op == 0x05:
            if not back: break
            p = back.pop()
        elif op in (0x08, 0x09): stack.append(value(a[0]) if op == 0x09 else a[0])
        elif op == 0x0A: var[a[0]] = stack.pop()
        elif op == 0x10: stack.append(0)
        elif op == 0x11: y = stack.pop(); stack.append(int(COMPARE[a[0]](stack.pop(), y)))
        elif op in (0x19, 0x1A): last = var.get(a[0], 0), a[1] if op == 0x19 else var.get(a[1], 0)
        elif op in (0x28, 0x2A): var[a[0]] = value(a[1]) if op == 0x2A else a[1]
        elif op in (0x25, 0x97): var[a[1]] = 0
        elif op == 0xD5: var[a[0]] = 0
        elif op in (0x34, 0x38, 0x43): n = value(a[0])
        elif op in (0x3C, 0x3D, 0x48):
            if a[0] != 0x400: break         # a text file of another place
            n = value(a[1])                 # 0x48 has a second one, for a girl
        if n is not None: out.append(pages(bank[n]))
    return [q for m in out for q in m]

def sprite(code):
    if code in sprites: return code
    t = N['actors'][0]; r = next(t[p:p+28] for p in range(4, len(t), 28) if U16(t, p) == code); T = Textures(N['sprites'][U16(r, 16)])
    fr = [T.image(n, next(iter(T.pal))) for n in T.tex]; w, h = fr[0].size; sheet = Image.new('RGBA', (w*len(fr), h))
    for i, f in enumerate(fr): sheet.paste(f, (i*w, 0))
    sheet.save(OUT / 'sprites' / ('%d.png' % code)); sprites[code] = dict(frames=len(fr), size=[w, h]); return code

def font(d):
    """The game's own dialogue letters -> ui/font.png, 16 to a row, and each character's place and width."""
    at = lambda k: d.find(k) + 8
    g = at(b'PLGC'); cw, ch, size, _, _, bpp = struct.unpack_from('<BBHBBB', d, g); g += 8; n = (U32(d, at(b'PLGC') - 4) - 16)//size
    sheet = Image.new('RGBA', (16*cw, (n + 15)//16*ch)); ink = [(0, 0, 0, 0), (82, 74, 82, 255), (173, 173, 181, 255), (255, 255, 255, 255)]
    for i in range(n):
        bits = int.from_bytes(d[g + i*size + 3:g + (i + 1)*size], 'big')   # after its left gap, width and step
        for p in range(cw*ch): sheet.putpixel((i % 16*cw + p % cw, i//16*ch + p//cw), ink[bits >> ((size - 3)*8 - (p + 1)*bpp) & 3])
    sheet.save(OUT / 'ui' / 'font.png'); chars = {}; p = 0
    while (p := d.find(b'PAMC', p)) >= 0:
        a, b, kind = struct.unpack_from('<HHI', d, p + 8); q = p + 20; p += 4
        if kind == 0: chars.update({c: U16(d, q) + c - a for c in range(a, b + 1)})
        elif kind == 1: chars.update({c: U16(d, q + (c - a)*2) for c in range(a, b + 1)})
        else: chars.update({U16(d, q + 2 + i*4): U16(d, q + 4 + i*4) for i in range(U16(d, q))})
    return dict(cell=[cw, ch], chars={str(c): [i, d[g + i*size], d[g + i*size + 2]] for c, i in chars.items() if i < n})

def box():
    """The dialogue box, like the game's (white, grey double edge), drawn sharp: corners of 48, stretched between."""
    big = Image.new('RGBA', (512, 512)); d = ImageDraw.Draw(big)
    for edge, r, c in ((0, 150, (90, 90, 99, 255)), (16, 134, (165, 165, 173, 255)), (32, 118, (250, 250, 252, 255))): d.rounded_rectangle((edge, edge, 511 - edge, 511 - edge), r, c)
    big.resize((128, 128), Image.LANCZOS).save(OUT / 'ui' / 'box.png')

WAYS = {2: '0123', 3: '0123', 4: '01', 5: '23', 6: '02', 7: '03', 8: '12', 9: '13', 10: '012', 11: '013', 12: '023', 13: '123', 45: '01', 46: '23'}   # movement code -> where they turn at random (up down left right); 3 to 5 also walk
MOVED = {(CITY, 6): (8, 36)}     # shortcut: he blocks the school's door until the story moves him, back when there is a story

def scene(zone, more=()):
    H = header(zone); m = N['matrix'][H[2]]; zoned, mw, mh = struct.unpack_from('<IHH', m); cells = struct.unpack_from('<%dI' % (mw*mh), m, 8)
    owner = struct.unpack_from('<%dI' % (mw*mh), m, 8 + 4*mw*mh) if zoned else [zone]*(mw*mh)
    mine = [(i % mw, i//mw) for i in range(mw*mh) if owner[i] == zone and cells[i] != 0xFFFFFFFF]
    x0, z0 = min(c[0] for c in mine)*32, min(c[1] for c in mine)*32; models = []; grid = {}
    for cx, cz in mine + list(more):
        ms, w, h, tiles = piece(cells[cz*mw + cx], zone, cx*32 - x0, cz*32 - z0); models += ms
        if (cx, cz) in mine: grid.update({(cx*32 - x0 + i % w, cz*32 - z0 + i//w): t for i, t in enumerate(tiles)})
    if zone == CITY:    # nothing lies east and west of it: the woods at its edge go on as in a mirror. A piece reaches 8 tiles past its 32
        models += [dict(m, at=[edge*2 - m['at'][0], *m['at'][1:]], mirror=1) for m in models if m['mesh'] in ['map%d' % cells[cz*mw + cx] for cx, cz in mine] for edge in (-8, 40)]
        models += [dict(m, at=[-25*2 - m['at'][0], *m['at'][1:]], mirror=1) for m in models if m['mesh'] == 'map%d' % cells[21*mw + 1]]    # the hills north-west of it end at -25
    W, D = max(k[0] for k in grid) + 1, max(k[1] for k in grid) + 1; e = N['people'][H[11]]; a, b, c, d = e[4:8]; p = 8
    signs = []; people = []; doors = []
    for i in range(a):
        s, _, _, _, x, z, _ = struct.unpack_from('<4H3i', e, p); p += 20; said_ = said(zone, s) if s < 1000 else []
        if said_: signs.append(dict(x=x - x0, z=z - z0, says=said_))
    for i in range(b):
        v = struct.unpack_from('<18H', e, p); p += 36
        if v[4]: continue                                # only there at some point of the story
        x, z = MOVED.get((zone, v[0]), (v[14] - x0, v[15] - z0))
        people.append(dict(sprite=sprite(v[1]), x=x, z=z, facing=v[6], ways=[int(w) for w in WAYS.get(v[2], '')], walks=v[2] in (3, 4, 5), area=[99 if r == 0xFFFF else r for r in v[10:12]],
                           says=said(zone, v[5]) if v[5] < 1000 else []))
    for i in range(c):
        v = struct.unpack_from('<4H3H3H', e, p); p += 20
        doors.append(dict(to=v[0], door=v[1], way=v[2] & 255,   # walked through going 1 down, 2 up, 3 or 4 sideways
                           x=v[4]//16 - x0, z=v[6]//16 - z0, w=v[7], h=v[8]))
    get = lambda x, z: grid.get((x, z), (1, 0))
    return dict(zone=zone, outside=area(zone)[2], music=H[6], w=W, h=D, blocked=[''.join('#' if get(x, z)[0] else '.' for x in range(W)) for z in range(D)],
                height=[[get(x, z)[1] for x in range(W)] for z in range(D)], models=models, people=people, signs=signs, doors=doors)

if __name__ == '__main__':
    for d in ('meshes', 'textures', 'sprites', 'ui', 'game'): shutil.rmtree(OUT / d, ignore_errors=True); (OUT / d).mkdir(parents=True)
    scenes = {str(CITY): scene(CITY, SEE), **{str(z): scene(z) for z in ROOMS}}; sprite(HERO); box()
    # what the game shows must hold together, or the conversion is wrong
    for z, s in scenes.items():
        for q in s['people'] + s['doors']: assert 0 <= q['x'] < s['w'] and 0 <= q['z'] < s['h'], (z, q)
    door = scenes[str(CITY)]['doors'][5]; assert door['to'] == CENTER and scenes[str(CENTER)]['doors'][0]['to'] == CITY
    city = scenes[str(CITY)]; own = [m['at'] for m in city['models'] if m.get('door')]    # doors stand where they are walked into (the school's has no model)
    assert sum(any(abs(x - q['x']) < 1.6 and abs(z - q['z'] - .5) < 1.1 for x, _, z in own) for q in city['doors']) == 5
    assert all(p['says'] for z in (CITY, 429, 489) for p in scenes[str(z)]['people'])
    (OUT / 'materials.json').write_text(json.dumps(materials, indent=1)); (OUT / 'game' / 'scenes.json').write_text(json.dumps(dict(hero=HERO, font=font(rom.narc('a/0/2/3')[0]), sprites=sprites, scenes=scenes), ensure_ascii=False), 'utf8')
    for z, s in scenes.items(): print(z, s['w'], 'x', s['h'], len(s['models']), 'models', len(s['people']), 'people', len(s['signs']), 'signs', len(s['doors']), 'doors')
    print(len(done), 'meshes', len(materials), 'materials', len(sprites), 'sprites')
