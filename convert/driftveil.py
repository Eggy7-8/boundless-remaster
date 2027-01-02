"""Driftveil City: the belts, lamps and lifts of Clay's mine. Not in the zone's own files: the game's code puts them there."""
import struct

MINE, LIFT, FILES, UNIT = 97, 98, 'a/1/3/8', 16
CHANGES = {338: (4, 406), 74: (0, 356), 75: (0, 357), 76: (0, 358), 77: (0, 359), 200: (0, 352), 201: (0, 354), 202: (0, 353), 203: (0, 355), 70: (0, 401), 71: (0, 402), 72: (0, 403), 73: (0, 404)}      # piece of map -> what has happened (a/0/1/0's own list, by the scripts' number for it), and the piece from then on: the frigate off Driftveil's coast, Opelucid and the routes beside it under the ice
WHITE = {74: 200, 75: 201, 76: 202, 77: 203}      # White 2's own Opelucid. shortcut: the list has more of them, the Black City's and the houses' insides in Opelucid (matrices 67, 160); when White 2 gets those
ICE = {**{f: 270 for f in range(352, 356)}, **{f: 266 for f in (*range(356, 360), *range(401, 405))}}      # the textures of the frozen pieces
def own(file): return 1000 if file in (384, 386, 1277, 1278, 1279) else 2000 if 1104 <= file <= 1167 else 0      # Story.cpp's OwnFrom

def mine(rom, zone, save, done):
    from nds import overlays
    N = rom.narc(FILES); own = lambda f: (save('mine%d' % f, N[f], False), ['mine%d' % f, *done['mine%d' % f]])[1]
    lift = lambda f, x, z: dict(at=[x, z], mesh=own(f))
    if zone == LIFT: return dict(lifts=[lift(5, 7.5, 4.5), lift(11, 7.5, 4.5)])      # the visitors', and Clay's
    code = list(overlays(rom))[96]; base = struct.unpack_from('<I', rom.d, struct.unpack_from('<I', rom.d, 0x50)[0] + 32*96 + 4)[0]; read = lambda a, f, n: [struct.unpack_from('<' + f, code, a - base + i*struct.calcsize('<' + f)) for i in range(n)]
    spots = read(0x21EFDAC, '3i', 41); pads = read(0x21EFF98, 'IBBBB', 82)      # a belt's ends: its kind, tile, way, and the lamp at the other end
    assert pads[0] == (0, 6, 8, 1, 6) and pads[-1] == (3, 34, 7, 2, 1) and spots[0] == (96*4096, 0, 200*4096)
    ends = {(x, z, w): (x, z + (-1, 1)[w]*(9 if k == 0 else 20)) if w < 2 else (x + (-1, 1)[w - 2]*(6 if k == 1 else 16), z) for k, x, z, w, _ in pads}
    assert all(any((x, z) == p[1:3] and p[3] == w ^ 1 for p in pads) for (_, _, w), (x, z) in ends.items())      # every belt's twin leads back
    return dict(belts=[dict(at=[x/4096/UNIT + .5, z/4096/UNIT + .5], mesh=own(0 if i < 18 else 1 if i < 37 else 2 if i < 40 else 3)) for i, (x, _, z) in enumerate(spots)],
                pads=[[x, z, w, *ends[x, z, w], lamp, k > 1] for k, x, z, w, lamp in pads], lamps=[[i % 6*10 + 6.5, i//6*11 + 7.5] for i in range(36)],
                lifts=[lift(5, 11.5, 87.5), lift(11, 46.5, 18.5), *(lift(9, x, z) for z in (29.5, 62.5) for x in (16.5, 46.5))])

RIVAL, CUP_LEVEL, TUNES = 824, 38, (1262, 1132, 1254, 1263)      # Hugh's Trainers for it, by the player's first Pokemon; Boundless's own level for the others; what is played in the three rounds, and when one is won
CUP_LOOKS = (291, 223, 250)      # Hugh, Cheren, Colress
def cup(rom):
    """The first World Tournament, Driftveil's: who is met in its three rounds (always Hugh, Cheren and Colress), who else stands on its board, and what the Pokemon of the last two are chosen from, the first of them for certain."""
    from nds import blz, pages, text
    at, _, _, size = struct.unpack_from('<4I', rom.d, 0x20); code = blz(rom.d[at:at + size]); where = 0x221b694 - 0x2004000 - 0x15E4C0      # Boundless's table of lines, in the part of the code that is moved
    banks = rom.narc('a/0/0/2'); lines, names = text(banks[407]), text(banks[409]); said = lambda who: {k: pages(lines[struct.unpack_from('<H', code, where + who*4)[0] + k]) for k in range(8)}; word = lambda who: pages(names[who])[0]
    table = rom.narc('a/2/4/7')[0]; first, choice, mons = (rom.narc('a/2/%d/%d' % divmod(f, 10)) for f in (48, 49, 50)); u16 = lambda d: struct.unpack('<%dH' % (len(d)//2), d); R = []
    for who in (55, 56, 57):
        kind, one = table[who*16 + 4], u16(first[who])[2]; pool = [one, *(m for m in u16(choice[who])[2:] if m != one)]
        R.append(dict(name=word(who), look=kind, said=said(who), pool=[(m[0], m[7], m[6], [v for v in m[1:5] if v]) for m in (struct.unpack('<8H', mons[i]) for i in pool)]))
    assert [r['look'] for r in R] == [145, 115, 186] and R[1]['name'] == 'Cheren' and R[2]['name'] == 'Colress' and R[0]['said'][3][0].startswith('Man! I lost')
    return dict(foes=R, others=[word(i) for i in range(78, 128) if table[i*16 + 5] & 1 and i % 2 == 0])
