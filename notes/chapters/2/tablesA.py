"""Read-only: the chapter's wild Pokemon, trainers, items, looks and sounds, and what differs from the original Black 2.

    python -X utf8 notes/chapters/2/tablesA.py BOUNDLESS ORIGINAL"""
import json, re, struct, sys; sys.dont_write_bytecode = True
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/2/', 1)[0] + '/1')
from reader import C, OWN, Reader, ROOT, SHARED, U16, U32, walk
ZONES = [458, 459, 460, 608, 461, *range(531, 543), 462, *range(510, 515), *range(569, 573), *range(412, 418), 599, 240, 372, 370, 371, 373]
r, o = Reader(sys.argv[1]), Reader(sys.argv[2]); g = r.g; L = lambda p: json.loads((ROOT / 'extracted' / p).read_text('utf8'))
B, enc, tr, sc = L('battle/battle.json'), L('data/encounters.json'), L('data/trainers.json'), L('game/scenes.json')
sp = lambda i, f=0: (r.species[i] if i < len(r.species) else '#%d' % i) + ('/%d' % f if f else ''); item = lambda i: r.items[i]
def people(q, z):
    e = q.g.events[q.g.zone(z)[11]]; a, b = e[4:6]; return [struct.unpack_from('<18H', e, 8 + a*20 + i*36) for i in range(b)]
def signs(q, z): e = q.g.events[q.g.zone(z)[11]]; return [struct.unpack_from('<4H3i', e, 8 + i*20) for i in range(e[4])]
def given(q, script):        # item and number of an item ball (7000) or a hidden one (8000)
    f = next(s for s in SHARED if s[0] <= script <= s[1]); _, code, *_ = walk(q.g.scripts[f[2]], 0, {script - f[0]}); v = {a[0]: a[1] for p, (op, a, _) in sorted(code.items(), reverse=True) if op in (0x28, 0x2A) and a[0] in (0x8000, 0x8001, 0x800C, 0x800D)}
    return v.get(0x800C, v.get(0x8000)), v.get(0x800D, v.get(0x8001))
print('== wild')
for z in ZONES:
    n = g.zone(z)[10] & 0x1FFF
    if n == 0x1FFF: continue
    for season, t in enc[n].items():
        for k, G in t['groups'].items():
            if G['rate'] or any(s['species'] for s in G['slots']): print(z, n, season, k, 'rate', G['rate'], ', '.join('%s %d-%d' % (sp(s['species'], s['form']), s['min_level'], s['max_level']) for s in G['slots']))
    print('   same as the original:', bytes(g.wild[n]) == bytes(o.g.wild[n]))
print('== trainers'); foes = set()
for z in ZONES:
    for v in people(r, z):
        if 3000 <= v[5] < 7000: foes.add((z, (v[5] - 3000) % 2000, v[14], v[15]))
    f = g.zone(z)[3]
    for op, a, _ in walk(g.scripts[f], OWN(f))[1].values():
        if op == 0x85: foes.add((z, a[0], -1, -1))
shown = {int(k) for k in B['pictures']} if isinstance(B['pictures'], dict) else set()
for z, t, x, y in sorted(foes):
    T = tr[t]; was = o.g.rom.narc('a/0/9/2') if t == min(f[1] for f in foes) else None
    print(z, t, r.classes[T['trainer_class']], T['name'], 'at %d,%d' % (x, y), 'style %s' % T['style'], 'face' if str(T['trainer_class']) in B['faces'] else 'NO FACE', 'speech' if str(t) in B['speech'] else 'NO SPEECH', '; '.join('%s%s %d%s' % (sp(m['species'], m['form']), '' if str(m['species']) in B['pictures'] else ' (NO PICTURE)', m['level'], ' @' + item(m['item']) if m.get('item') else '') for m in T['party']))
print('== items')
for z in ZONES:
    for kind, l in (('ball', [(v[5], v[14], v[15], v[4]) for v in people(r, z)]), ('hidden', [(v[0], v[4], v[5], v[1]) for v in signs(r, z)])):
        for s, x, y, h in l:
            if 7000 <= s < 7800 or 8000 <= s < 8800:
                i, n = given(r, s); j = given(o, s) if s < 7300 or s >= 8000 else (None, None); print(z, kind, s, '%d,%d' % (x, y), 'flag %d' % h, item(i) if i is not None and i < len(r.items) else i, n, '' if i == j[0] else '(was %s)' % (o.items[j[0]] if j[0] else None))
print('== looks not in extracted/sprites'); t = r.g.rom.narc('a/0/4/7')[0]; table = {U16(t, p): p for p in range(4, len(t), 28)}; have = {p.stem for p in (ROOT / 'extracted/sprites').glob('*.png')}
for z in ZONES:
    want = {v[1] for v in people(r, z)} | {a[4] for op, a, _ in walk(g.scripts[g.zone(z)[3]], OWN(g.zone(z)[3]))[1].values() if op == 0x69}
    print(z, [('%d' % v) + ('' if v in table else ' (told by a variable)') for v in sorted(want) if str(v) not in have])
print('== sounds not in extracted/sound'); have = {p.stem for p in (ROOT / 'extracted/sound').glob('*.wav')}; want = {}
for z in ZONES:
    for m in set(g.zone(z)[6:10]): want.setdefault('%d' % m, []).append('music of %d' % z)
    for p, (op, a, _) in walk(g.scripts[g.zone(z)[3]], OWN(g.zone(z)[3]))[1].items():
        if op in (0xA6, 0xA9, 0x98, 0x9F, 0xAB): want.setdefault(('cry' if op == 0xAB else '') + str(a[0]), []).append('%d @%x' % (z, p))
print({k: v[:3] for k, v in want.items() if k not in have})
print('== against the original')
for z in ZONES:
    a, b = g.zone(z), o.g.zone(z); d = []
    if bytes(g.scripts[a[3]]) != bytes(o.g.scripts[b[3]]): d.append('scripts')
    if bytes(g.scripts[a[4]]) != bytes(o.g.scripts[b[4]]): d.append('map scripts')
    if bytes(g.story[a[5]]) != bytes(o.g.story[b[5]]): d.append('words')
    if bytes(g.events[a[11]]) != bytes(o.g.events[b[11]]): d.append('events: people %d -> %d, signs %d -> %d, doors %s, triggers %s' % (*(x for k in (1, 0) for x in (o.g.counts(z)[k], g.counts(z)[k])), *('%d -> %d' % (o.g.counts(z)[k], g.counts(z)[k]) for k in (2, 3))) + ' new or changed: ' + str([(v[0], v[1], v[5]) for v in people(r, z) if v not in people(o, z)]))
    if a[:3] != b[:3] or a[6:11] != b[6:11] or a[12:] != b[12:]: d.append('header %s -> %s' % (b, a))
    if d_ := [p for p in g.pieces(z) if p < len(o.g.land) and bytes(g.land[p]) != bytes(o.g.land[p])]: d.append('map pieces %s' % d_)
    print(z, r.places[g.zones[z*48 + 26]], 'pieces', sorted(set(g.pieces(z))), '|', '; '.join(d) or 'the same')
