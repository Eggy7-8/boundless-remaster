"""Read-only: what the ground of part A's zones is made of, and whether one can walk from door to door.

    python -X utf8 notes/chapters/2/groundA.py ROM                 kinds of tiles in every zone, and the ways between its doors
    python -X utf8 notes/chapters/2/groundA.py ROM 370 [x0 z0 x1 z1]   the zone drawn (the ROM's places)"""
import collections, struct, sys
sys.dont_write_bytecode = True; HERE = __file__.replace('\\', '/').rsplit('/', 1)[0]; sys.path[:0] = [HERE + '/../1', HERE + '/../../../convert']
from reader import Reader
import aspertia          # only its reading of slopes and heights; it writes nothing when it is not run itself
ZONES = [458, 459, 460, 608, 461, *range(531, 543), 462, *range(510, 515), *range(569, 573), *range(412, 418), 240, 372, 370, 371, 373]
NEAR = [458, 461, 412, 240, 370, 406]; g = Reader(sys.argv[1]).g

def ground(z):
    """{(x, z): (letter, kind, height)} on the lowest floor, and the same of a second floor"""
    m = g.matrix[g.zone(z)[2]]; has, w, h = struct.unpack_from('<IHH', m); cells = struct.unpack_from('<%dI' % (w*h), m, 8); own = struct.unpack_from('<%dI' % (w*h), m, 8 + 4*w*h) if has else [z]*(w*h); floors = [{}, {}]
    for i, c in enumerate(cells):
        if c == 0xFFFFFFFF or own[i] != z: continue
        _, *ds, _ = aspertia.sections(bytes(g.land[c]))
        for f, d in enumerate(ds[:2]):
            if len(d) < 8: continue
            W, _, ts = aspertia.tiles_of(d)
            for t, (c_, y) in enumerate(ts): floors[f][i % w*32 + t % W, i//w*32 + t//W] = c_, struct.unpack_from('<I', d, 8 + t*8)[0], y
    return floors

def stuff(z):
    e = g.events[g.zone(z)[11]]; a, b, c, d = e[4:8]; p = 8 + a*20; people = [struct.unpack_from('<18H', e, p + i*36) for i in range(b)]; p += b*36
    return people, [struct.unpack_from('<4H3H3H', e, p + i*20) for i in range(c)]

def reach(t, start, solid, water, ledges=True):
    """every tile one gets to; a step up or down is at most 1.05"""
    seen = {start}; todo = [start]
    while todo:
        x, z = todo.pop()
        for dx, dz, l in ((1, 0, '>'), (-1, 0, '<'), (0, 1, 'v'), (0, -1, '')):
            n = x + dx, z + dz; k = t.get(n)
            if k and k[0] in '<>v':
                if k[0] != l or not ledges: continue
                n = n[0] + dx, n[1] + dz; k = t.get(n)
                if not k or k[0] in '#~': continue
            elif not k or k[0] in '#P' or k[0] == '~' and not water or abs(k[2] - t[x, z][2]) > 1.05 and '~' not in (k[0], t[x, z][0]): continue
            if n not in seen and n not in solid: seen.add(n); todo.append(n)
    return seen

LABELS = (('on foot', True, True, False), ('with Cut', False, True, False), ('with Cut and Strength', False, False, False), ('with Cut and Surf', False, True, True), ('with everything', False, False, True))
def ways(zones):
    """groups of doors and of borders to other zones that hang together; the zones of one land are read as one. shortcut: only the lowest floor, bridges must be looked at by eye"""
    t = {}; places = {}; cut = set(); rocks = set(); shut = {}
    for z in zones:
        t.update(ground(z)[0]); people, doors = stuff(z); cut |= {(v[14], v[15]) for v in people if v[5] == 10004}; rocks |= {(v[14], v[15]) for v in people if v[5] == 10000}
        for i, v in enumerate(doors):
            near = [(x + dx, y + dy) for x in range(v[4]//16, v[4]//16 + v[7]) for y in range(v[6]//16, v[6]//16 + v[8]) for dx, dy in ((0, 0), (0, 1), (0, -1), (1, 0), (-1, 0))]
            places['%d door %d to %d' % (z, i, v[0])] = near
    for z in NEAR:
        if z in zones or g.zone(z)[2] != 0 or g.zone(zones[0])[2] != 0: continue
        edge = {(x + dx, y + dy) for x, y in ground(z)[0] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))} & set(t)
        if edge: places['border to %d' % z] = sorted(edge)
    for k, v in places.items(): places[k] = [n for n in v if n in t and t[n][0] not in '#P<>v']
    for label, trees, stones, water in LABELS:
        solid = (cut if trees else set()) | (rocks if stones else set()); got = {k: [reach(t, n, solid, water) for n in v[:1] + v[-1:]] for k, v in places.items()}; lines = []
        for k in places:
            to = [o for o in places if o != k and any(r & set(places[o]) for r in got[k])]; lines.append('%s: %s' % (k, ', '.join(to) or 'nothing'))
        if lines != shut.get('last'): print('  ', label, '|', ' | '.join(lines)); shut['last'] = lines

def draw(z, box):
    fl = ground(z); t = fl[0]; people, doors = stuff(z); x0, z0, x1, z1 = box or (min(x for x, _ in t), min(y for _, y in t), max(x for x, _ in t), max(y for _, y in t)); at = {(v[14], v[15]): 'T' if 3000 <= v[5] < 7000 else 'i' if 7000 <= v[5] < 8000 else 'C' if v[5] == 10004 else 'B' if v[5] == 10000 else '@' for v in people}
    at.update({(v[4]//16 + i, v[6]//16 + j): 'D' for v in doors for i in range(v[7]) for j in range(v[8])}); print('x from', x0, '(@ person, T trainer, i item, C tree, B boulder, D door)')
    for y in range(z0, z1 + 1): print('%4d ' % y + ''.join(at.get((x, y)) or t.get((x, y), ' ')[0] for x in range(x0, x1 + 1)))

if __name__ == '__main__':
    assert reach({(0, 0): ('.', 0, 0), (1, 0): ('.', 0, 2), (0, 1): ('~', 0, 0)}, (0, 0), set(), False) == {(0, 0)}
    if len(sys.argv) > 2: draw(int(sys.argv[2]), [int(v) for v in sys.argv[3:7]])
    else:
        for z in ZONES:
            fl = ground(z); n = collections.Counter((k[0], k[1] & 0xFFFF, k[1] >> 16) for k in fl[0].values()); two = [p for p, k in fl[1].items() if p in fl[0] and abs(k[2] - fl[0][p][2]) > .5]
            print(z, 'weather %d' % (g.zone(z)[14] & 0x3F), 'camera %d' % (g.zone(z)[14] >> 9), 'second floor %d tiles' % len(two), ' '.join('%s%d/%x:%d' % (*k, v) for k, v in sorted(n.items()) if k[0] != '#' or k[1] not in (0,)))
            if len(stuff(z)[1]) > 1: ways([z])
        print('Lentimas and the foot of the mountain'); ways([458, 461]); print('Undella, the bay, Route 13, Lacunosa'); ways([412, 240]); ways([370, 406])
