"""Professor Juniper's opening and the choice of the first Pokemon, out of the ROM into extracted/ (never into git). Run after title.py.

    python opening.py ROM

game/opening.json: the words, the laboratory's room, pictures and camera; game/case.bin, game/ball.bin: Bianca opening her case, frame by frame, and a Ball;
mons/: Juniper, the player and the Pokemon she shows; textures/ and materials.json: what the room, Bianca and the Ball are painted with."""
import json, math, struct, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import aspertia
from animation import raw, render
from nds import pages, text
from nitro import FX, FX16, ID, Model, Textures, U16, U32, block, node_matrix, table
from PIL import Image

OUT = aspertia.OUT; rom = aspertia.rom; LAB = 396
SHOWN = 573                     # Cinccino, the only Pokemon the opening's own code (overlay 294) names
INTRO, CASE = rom.narc('a/1/6/8'), [f if f[:4] == b'RGCN' else raw(f) for f in rom.narc('a/2/0/2')]
LAST = 150                      # by then the case is open and the camera down at it

# ---- joint animations (BCA0) ----
def joints(d):
    """-> frames, and for each node how it moves: functions of the frame for place, turn and size, or None"""
    b = block(d, b'JNT0'); a = b + U32(d, table(d, b + 8)[0][1]); count = U16(d, a + 6); pivots, turns = a + U32(d, a + 12), a + U32(d, a + 16); nodes = []
    def curve(p, size):
        info, at = U32(d, p), a + U32(d, p + 4); end = info >> 16 & 0xFFF; wide = not info >> 28 & 3; step = 1 << (info >> 30)
        return (lambda f: at + size(wide)*(end//step + f - end if f > end else f//step)), wide
    def turned(v):
        if v & 0x8000:              # one axis stays
            q = pivots + (v & 0x7FFF)*6; k = U16(d, q); A, B = FX16(d, q + 2), FX16(d, q + 4); row, col = divmod(k & 15, 3); r = [0]*9; r[k & 15] = -1 if k & 16 else 1
            rs = [i for i in range(3) if i != row]; cs = [i for i in range(3) if i != col]
            r[rs[0]*3 + cs[0]] = A; r[rs[0]*3 + cs[1]] = B; r[rs[1]*3 + cs[0]] = -B if k & 32 else B; r[rs[1]*3 + cs[1]] = -A if k & 64 else A; return r
        w = struct.unpack_from('<5h', d, turns + v*10); last = 0
        for i in (4, 0, 1, 2, 3): last = last << 3 | w[i] & 7
        last = ((last & 0x1FFF) ^ 0x1000) - 0x1000; A = [x/32768 for x in (w[0] & ~7, w[1] & ~7, w[2] & ~7)]; B = [(w[3] >> 3)/4096, (w[4] >> 3)/4096, last/4096]
        return A + B + [A[1]*B[2] - A[2]*B[1], A[2]*B[0] - A[0]*B[2], A[0]*B[1] - A[1]*B[0]]
    for n in range(count):
        p = a + U16(d, a + 20 + n*2); flags = U16(d, p); p += 4; place = size = turn = None
        if flags & 1: nodes.append(None); continue
        def channel(still, pair):
            nonlocal p
            if still: v = FX(d, p); p += 8 if pair else 4; return lambda f: v
            get, wide = curve(p, lambda w: (4 if w else 2)*(2 if pair else 1)); p += 8; return lambda f: (FX if wide else FX16)(d, get(f))
        if not flags & 6: place = [channel(flags >> 3 + i & 1, False) for i in range(3)]
        if not flags & 0xC0:
            if flags & 0x100: turn = lambda f, r=turned(U16(d, p)): r; p += 4
            else: turn = lambda f, get=curve(p, lambda w: 2)[0]: turned(U16(d, get(f))); p += 8
        if not flags & 0x600: size = [channel(flags >> 11 + i & 1, True) for i in range(3)]
        nodes.append((place, turn, size))
    return U16(d, a + 4), nodes

def pose(d, nodes, f):
    b = block(d, b'MDL0'); m = b + U32(d, table(d, b + 8)[0][1]); out = []
    for (_, q), node in zip(table(d, m + 0x40), nodes):
        own = node_matrix(d, m + 0x40 + U32(d, q))
        if not node: out.append(own); continue
        place, turn, size = node; long = [math.sqrt(sum(own[k*4 + c]**2 for k in range(3))) for c in range(3)]
        t = [g(f) for g in place] if place else own[3::4]; s = [g(f) for g in size] if size else long; r = turn(f) if turn else [own[c*4 + k]/(long[k] or 1) for k in range(3) for c in range(3)]
        assert abs(sum(v*v for v in r) - 3) < .05, (f, r)
        out.append([v for i in range(3) for v in (r[i]*s[0], r[3 + i]*s[1], r[6 + i]*s[2], t[i])])
    return out

# ---- moving models, as the game reads them: numbers of corners, triangles' corners and frames; uv, colour, triangles; then place and normal of each corner for every frame ----
materials = json.loads((OUT / 'materials.json').read_text('utf8'))
def paint(bank, tex, pal, key, kind, wrap, glow=0.):
    im = bank.image(tex, pal if pal in bank.pal else next(iter(bank.pal))); im.save(OUT / 'textures' / (key + '.png')); materials[key] = dict(kind=kind, sides=3, alpha=1, wrap=wrap, glow=glow, billboard=False, size=im.size); return key

def bake(name, d, models, skip, extra=()):
    bank = Textures(d); parts = []
    for n, (mat, _, tris) in enumerate(models[0].parts):
        M = models[0].materials[mat]
        if M['name'] in skip: continue
        im = bank.image(M['tex'], M['pal'] if M['pal'] in bank.pal else next(iter(bank.pal))); kind = 'cutout' if 0 in im.getchannel('A').tobytes() else 'opaque'
        wrap = [('clamp', 'mirror' if M['wrap'] >> 2 + i & 1 else 'wrap')[M['wrap'] >> i & 1] for i in (0, 1)]; key = 'case_' + ''.join(c if c.isalnum() else '_' for c in M['tex'] + '_%d' % M['wrap'])
        parts.append((paint(bank, M['tex'], M['pal'], key, kind, wrap), [[v for t in m.parts[n][2] for v in t] for m in models]))
    parts += [(key, [corners]*len(models)) for key, corners in extra]
    uv = []; ink = []; tris = []; sections = []; places = [[] for _ in models]; turns = [[] for _ in models]
    for key, frames in parts:
        seen = {}; first = len(uv); run = []; few = frames[::max(1, len(frames)//5)]
        for i, v in enumerate(frames[0]):
            k = (v[1], v[2], *(tuple(round(x, 3) for x in f[i][0]) for f in few))
            if k not in seen: seen[k] = (len(seen), i); uv.append(v[1]); ink.append((*v[2], 255))
            run.append(seen[k][0])
        pick = [i for _, i in seen.values()]; same = {}; group = np.array([same.setdefault(tuple(tuple(round(x, 2) for x in f[i][0]) for f in few), len(same)) for i in pick]); T = np.array(run).reshape(-1, 3)
        for f, corners in enumerate(frames):
            P = np.array([corners[i][0] for i in pick]); face = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); N = np.zeros((len(same), 3))
            for c in range(3): np.add.at(N, group[T[:, c]], face)       # soft over what lies in one place, whatever its picture
            N = N[group]; N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); places[f].append(P); turns[f].append(N)
        sections.append(dict(paint=key, first=first, count=len(seen), tri=len(tris), tris=len(run))); tris += run
    with open(OUT / 'game' / (name + '.bin'), 'wb') as out:
        out.write(struct.pack('<3i', len(uv), len(tris), len(models))); out.write(np.array(uv, '<f4').tobytes()); out.write(np.array(ink, 'u1').tobytes()); out.write(np.array(tris, '<i4').tobytes())
        for p, n in zip(places, turns): out.write(np.concatenate([np.concatenate(p), np.concatenate(n)], 1).astype('<f4').tobytes())
    return sections

def case():
    bianca = CASE[34]; length, nodes = joints(CASE[35]); assert length > LAST and len(nodes) == 25
    models = [Model(bianca, pose(bianca, nodes, f)) for f in range(LAST + 1)]; tile = next(m for m in models[0].materials if m['name'].startswith('C12_tile'))
    floor = next(t for mat, _, t in models[0].parts if models[0].materials[mat] is tile); corners = [v for t in floor for v in t]; y = min(v[0][1] for v in corners)
    a, b = min(corners, key=lambda v: v[0][0]), max(corners, key=lambda v: v[0][0]); across = (b[1][0] - a[1][0])/(b[0][0] - a[0][0])       # its own floor, as far as one can see
    bank = Textures(bianca); key = paint(bank, tile['tex'], tile['pal'], 'case_floor', 'opaque', ['wrap', 'wrap']); n = 190; at = lambda x, z: ((x, y, z), (x*across, z*abs(across)), (225, 225, 225), None)
    ground = [at(-n, n), at(n, n), at(n, -n), at(-n, n), at(n, -n), at(-n, -n)]
    sections = bake('case', bianca, models, ('pks_white_1', 'lambert27', tile['name']), [(key, ground)])
    paint(bank, 'bell_f.2', 'bell_f.2_pl', 'case_face2', 'cutout', ['clamp', 'clamp'])                      # from frame 43 on, by the game's own list
    ball = CASE[39]; balls = bake('ball', ball, [Model(ball)], ('spot_light',))
    eye = [struct.unpack_from('<6f', CASE[38], 8 + f*24) for f in range(LAST + 1)]; assert struct.unpack_from('<I', CASE[38])[0] == length and all(-60 < e[0] < 0 and not e[1] and not e[2] for e in eye)
    return dict(case=sections, ball=balls, floor=y, camera=[[round(e[i], 3) for i in (0, 3, 4, 5)] for e in eye])         # camera: down, x, up, towards us

# ---- pictures ----
def strip(shown, name):
    ims = []; steps = []
    for im, t in shown:
        if im not in ims: ims.append(im)
        steps += [ims.index(im), t]
    w, h = ims[0].size; sheet = Image.new('RGBA', (w*len(ims), h)); [sheet.paste(im, (k*w, 0)) for k, im in enumerate(ims)]; sheet.save(OUT / 'mons' / (name + '.png')); boxes = [im.getbbox() for im in ims]
    return dict(size=[w, h], box=[*boxes[0][:3], max(b[3] for b in boxes)], frames=len(ims), steps=steps)

def alone(im):
    """Without what flies free of the largest piece; and where that was."""
    left = {(x, y) for y in range(im.height) for x in range(im.width) if im.getpixel((x, y))[3]}; pieces = []
    while left:
        todo = [left.pop()]; piece = set(todo)
        while todo:
            x, y = todo.pop()
            for q in ((x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1)):
                if q in left: left.remove(q); piece.add(q); todo.append(q)
        pieces.append(piece)
    pieces.sort(key=len); out = im.copy(); [out.putpixel(q, (0, 0, 0, 0)) for p in pieces[:-1] for q in p]; free = pieces[-2] if len(pieces) > 1 else ()
    return out, free and [round(sum(q[i] for q in free)/len(free)) for i in (0, 1)]

def juniper():
    """Black 2's own: she throws her Ball up and catches it. Kept until it is highest, then once more with it gone: that one flies as a Ball of its own."""
    f = [raw(v) if v[:1] == b'\x11' else v for v in INTRO[24:31]]; shown = render([b'', b'', f[1], b'', f[0], f[3], f[5], f[6], INTRO[26], *[b'']*9, f[4], b''], 'front')[0]
    free = [(k, *alone(im)) for k, (im, _) in enumerate(shown)]; k, empty, at = min((v for v in free if v[2]), key=lambda v: v[2][1]); assert at and at[1] < 40 and 100 < shown[0][0].height < 150
    return dict(strip([*shown[:k + 1], (empty, 60)], 'juniper'), ball=at)

def shown(kind):
    out = []; left = 0; first = rom.narc('a/0/0/4')[kind*20:kind*20 + 20]
    for im, t in render(first, 'front')[0]:         # a new picture at most every 4 ticks, as battle.py does
        if out and left > 0: out[-1][1] += t; left -= t
        else: out.append([im, t]); left = 4 - t
    return strip(out, '%df' % kind)

def player():
    bank = Textures(raw(INTRO[22])); im = bank.image('int_swan_m.2', 'int_swan_m.2_pl'); im = im.crop(im.getbbox()); im.save(OUT / 'mons' / 'player.png'); assert im.height > 200 and im.getpixel((im.width//2, 60))[3]; return list(im.size)

if __name__ == '__main__':
    aspertia.sprite = lambda code: code         # nobody but her is in the room
    room = aspertia.scene(LAB); room['models'] = [m for m in room['models'] if tuple(m['at']) != (6.5, 0, 10.5)]; materials.update(aspertia.materials) # without the plant in front of the player
    words = lambda bank: [pages(v) for v in text(bank)]; opening = words(rom.narc('a/0/0/2')[54]); lookout = words(rom.narc('a/0/0/3')[169]); kinds = words(rom.narc('a/0/0/2')[464])
    say = {k: opening[i] for k, i in dict(welcome=6, name=7, pokemon=8, research=9, you=10, ask=16, right=17, yes=19, no=20, wonderful=21, entrust=32, go=33).items()}
    say.update({k: lookout[i] for k, i in dict(water=35, fire=36, grass=37, choose=38, sure=39).items()}, **{'kind%d' % i: kinds[i] for i in (495, 498, 501)}, named=words(rom.narc('a/0/0/2')[101])[0])
    assert say['name'][0].startswith('My name is Professor Juniper') and say['right'] == ['Your name is {w0}?'] and say['go'][-1].startswith("Let's go visit") and say['kind498'] == ['Fire Pig Pok\u00e9mon'] and say['grass'][0].startswith('The Grass-type')
    data = dict(say=say, room=dict(models=room['models']), juniper=juniper(), shown=dict(shown(SHOWN), kind=SHOWN), player=player(), **case())
    (OUT / 'materials.json').write_text(json.dumps(materials, indent=1), 'utf8'); (OUT / 'game' / 'opening.json').write_text(json.dumps(data, ensure_ascii=False), 'utf8')
    print(len(room['models']), 'models in the room,', data['juniper']['frames'], 'pictures of Juniper,', data['shown']['frames'], 'of the Pokemon,', (OUT / 'game' / 'case.bin').stat().st_size >> 20, 'MB of Bianca,', sum(s['count'] for s in data['case']), 'corners')
