"""Read-only: every place in a Black 2 ROM's scripts that sets or asks a flag or variable.

    python -X utf8 notes/chapters/1/uses.py ROM F788 V40D2 ...      also C262 (a command), R7400 (a shared script)"""
import struct, sys; sys.dont_write_bytecode = True
from reader import C, OWN, Reader, name, walk
from probe import U16, U32
FLAG = {0x10, 0x23, 0x24, 0x25}
def main(rom, *want):
    r = Reader(rom); g = r.g; n = len(g.zones)//48; zones = {}; init = {}
    for z in range(n): zones.setdefault(g.zone(z)[3], []).append(z); init.setdefault(g.zone(z)[4], []).append(z)
    hits = {w: [] for w in want}; place = lambda zs: ' '.join('%d %s' % (z, r.places[g.zones[z*48 + 26]]) for z in zs[:2])
    for f, d in enumerate(g.scripts):
        if f in init:
            p = 0
            while p + 6 <= len(d) and (k := U16(d, p)):
                v = U32(d, p + 2); p += 6
                if k == 1:
                    q = p + v
                    while q + 6 <= len(d) and U16(d, q):
                        w = struct.unpack_from('<3H', d, q); q += 6
                        if (x := 'V%X' % w[0]) in hits: hits[x].append('map script of %s: == %d runs script %d' % (place(init[f]), *w[1:]))
            continue
        starts, code, *_ = walk(d, OWN(f)); order = sorted(starts)
        for p, (op, a, _) in code.items():
            form = C[str(op)][1]
            for w in want:
                v = int(w[1:], 10 if w[0] == 'F' or w[0] == 'R' else 16)
                if w[0] == 'F' and op in FLAG and a[0] == v or w[0] == 'V' and any(k in 'AV' and x == v for k, x in zip(form, a)) or w[0] == 'C' and op == v or w[0] == 'R' and op in (0x1C, 0x21) and a[0] == v:
                    near = max((s for s in order if s <= p), default=0); i = starts.index(near) + 1 if near in starts else 0
                    hits[w].append('file %d (%s) script %d @%x: %s %s' % (f, place(zones.get(f, [])) or 'shared', i, p, C[str(op)][0], ' '.join(map(name, a))) + (''.join(' <%s %d>' % ({1: '==', 2: '>', 3: '<=', 4: '>=', 5: '!=', 0: '<'}[code[q][1][0]], code[m][1][0]) for m in [code[p][2]] if m in code and code[m][0] == 8 for q in [code[m][2]] if q in code and code[q][0] == 0x11) if op == 9 else ''))
    for z in range(n):
        e = g.events[g.zone(z)[11]]
        if len(e) < 8: continue
        a, b, c, d = e[4:8]; p = 8 + a*20
        for i in range(b):
            v = struct.unpack_from('<18H', e, p + i*36)
            if 'F%d' % v[4] in hits: hits['F%d' % v[4]].append('hides person %d (looks %d) in %s' % (v[0], v[1], place([z])))
        p += b*36 + c*20
        for i in range(d):
            v = struct.unpack_from('<11H', e, p + i*22)
            if 'V%X' % v[2] in hits: hits['V%X' % v[2]].append('trigger in %s at %d,%d: == %d runs script %d' % (place([z]), v[5], v[6], v[1], v[0]))
    for w, h in hits.items(): print('##', w, len(h)); [print('  ', x) for x in h[:40]]
if __name__ == '__main__': main(*sys.argv[1:])
