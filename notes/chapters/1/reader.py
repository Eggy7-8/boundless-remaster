"""Read-only: a zone's people, doors, triggers and whole scripts with their words, out of a Black 2 ROM.

    python -X utf8 notes/chapters/1/reader.py ROM zone ...       zones, with their script files
    python -X utf8 notes/chapters/1/reader.py ROM f388:252 ...   a script file with the text file it uses
    python -X utf8 notes/chapters/1/reader.py ROM missing zone ...   commands Story.cpp does not do (also in the shared scripts they call)

A command marked !! has no case in Story.cpp or Medals.cpp/Breeding.cpp."""
import collections, json, re, struct, sys
from pathlib import Path
sys.dont_write_bytecode = True; ROOT = Path(__file__).resolve().parents[3]; sys.path[:0] = [str(ROOT / 'convert'), str(ROOT / 'notes/black-white/data')]
from nds import pages, text
from probe import Game, C, SIZE, U16, U32
J = json.loads((ROOT / 'convert/commands.json').read_text('utf8')); SHARED = J['shared']
CPP = ''.join((ROOT / 'Source/Remaster' / f).read_text('utf8') for f in ('Story.cpp', 'Medals.cpp', 'Breeding.cpp', 'Tournament.cpp'))
DONE = {int(v, 0) for v in re.findall(r'(?:case |Op == )(0x[0-9A-Fa-f]+|\d+)\b', CPP)}
OWN = lambda f: 1000 if f in (384, 386, 1277, 1278, 1279) else 2000 if 1104 <= f <= 1167 else 0
TEXT = {0x34: 0, 0x35: 0, 0x38: 0, 0x43: 0, 0x3A: 0, 0x4A: 0, 0xAF: 0}
FAR = {0x3C, 0x3D, 0x48}

def name(v): return 'var %X' % v if 0x4000 <= v < 0xC000 else str(v)
def walk(d, own=0, only=None):
    """{place: (number, operands, where it ends)}, the scripts' starts, the places jumped to, and movements"""
    starts = []; p = 0; code = {}; jumps = set(); moves = {}; bad = {}
    while p + 4 <= len(d) and U16(d, p) != 0xFD13: starts.append(p + 4 + U32(d, p) & 0xFFFFFFFF); p += 4
    todo = [a for i, a in enumerate(starts) if only is None or i in only]
    while todo:
        p = todo.pop()
        while p not in code and p + 2 <= len(d):
            op = U16(d, p); op += own*(op >= 1000)
            if str(op) not in C: bad[p] = op; break
            form = C[str(op)][1]; q = p + 2; a = []
            for k in form:
                if q + SIZE[k] > len(d): break
                a.append(d[q] if k == 'B' else U32(d, q) if k == 'I' else U16(d, q)); q += SIZE[k]
            code[p] = op, a, q
            if op in (4, 0x1E, 0x1F, 0x20): t = q + a[-1] & 0xFFFFFFFF; jumps.add(t); todo.append(t); a[-1] = t
            if op == 0x64:
                t = q + a[-1] & 0xFFFFFFFF; a[-1] = t; m = []; r = t
                while r + 4 <= len(d) and U16(d, r) != 0xFE: m.append((U16(d, r), U16(d, r + 2))); r += 4
                moves[t] = m
            if op in (2, 5, 0x1D, 0x1E): break
            p = q
    return starts, code, jumps, moves, bad

class Reader:
    def __init__(s, path):
        s.g = Game(path); n = s.g.rom.narc; s.bank = n('a/0/0/2'); s.words = {}
        said = lambda b: [' '.join(' '.join(pages(v)).split()) for v in text(s.bank[b])]
        s.items, s.species, s.classes, s.moves, s.places = said(64), said(90), said(383), said(403), said(109)
    def text(s, f, i):
        if f not in s.words: s.words[f] = [' | '.join(pages(v)).replace('\n', ' ') for v in text(s.g.story[f])] if f < len(s.g.story) else []
        return s.words[f][i] if i < len(s.words[f]) else '?'
    def script(s, f, t, out=print):
        d = s.g.scripts[f]; starts, code, jumps, moves, bad = walk(d, OWN(f)); last = None
        for p in sorted(code):
            for i, a in enumerate(starts):
                if a == p: out('--- script %d (file %d)' % (i + 1, f))
            op, a, q = code[p]
            if p != last and last is not None and p not in starts: out('   ~')
            last = q; n, form = C[str(op)]; say = ''
            if op in TEXT: say = ' "%s"' % s.text(t, a[0])
            if op in FAR: say = ' "%s"' % s.text(t if a[0] == 0x400 else a[0], a[1])
            if op == 0x49: say = ' B2 "%s" / W2 "%s"' % tuple(s.text(t if a[0] == 0x400 else a[0], a[i]) for i in (2, 1))
            if op in (0xB5, 0xB6, 0xB7, 0xB8) and a[0] < len(s.items): say = ' [%s]' % s.items[a[0]]
            if op == 0x64: say = ' ' + ' '.join('%d*%d' % m for m in moves[a[-1]])
            if op in (4, 0x1E, 0x1F, 0x20, 0x64): a = [*a[:-1], '@%x' % a[-1]]
            out('%s%5x %s%x %s %s%s' % ('>' if p in jumps else ' ', p, '' if op in DONE else '!!', op, n, ' '.join(v if isinstance(v, str) else name(v) for v in a), say))
        for p, op in bad.items(): out('   %x UNKNOWN %d' % (p, op))
    def zone(s, z, scripts=True, out=print):
        H = s.g.zone(z); e = s.g.events[H[11]]; a, b, c, d = e[4:8] if len(e) >= 8 else (0, 0, 0, 0); p = 8
        out('\n===== zone %d %s: area %d matrix %d scripts %d map-scripts %d text %d music %s wild %d events %d header %s' % (z, s.places[s.g.zones[z*48 + 26]], H[1], H[2], H[3], H[4], H[5], H[6:10], H[10], H[11], H[12:]))
        m = s.g.scripts[H[4]]; q = 0; kinds = []
        while q + 6 <= len(m) and (k := U16(m, q)):
            v = U32(m, q + 2); q += 6
            if k == 1:
                r = q + v
                while U16(m, r): kinds.append('when var %X == %d: script %d' % struct.unpack_from('<3H', m, r)); r += 6
            else: kinds.append('kind %d: script %d' % (k, v))
        out('map scripts: ' + '; '.join(kinds))
        for i in range(a):
            w = struct.unpack_from('<4H3i', e, p); p += 20
            out('sign %d: script %d kind %d x %d z %d y %d%s' % (i, w[0], w[1], w[4], w[5], w[6], ' RAIL' if w[3] else ''))
        for i in range(b):
            v = struct.unpack_from('<18H', e, p); p += 36
            out('person %d: looks %d move %d kind %d hidden-by %d script %d facing %d sight %d area %s x %d z %d y %d%s' % (v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7], v[10:12], v[14], v[15], v[17]/16 if v[17] < 32768 else v[17]/16 - 4096, ' RAIL' if v[12] else ''))
        for i in range(c):
            v = struct.unpack_from('<4H3H3H', e, p); p += 20; out('door %d: to %d/%d way %d x %d z %d y %d size %s%s' % (i, v[0], v[1], v[2], v[4]//16, v[6]//16, v[5]//16, v[7:9], ' RAIL' if v[3] else ''))
        for i in range(d):
            v = struct.unpack_from('<11H', e, p + i*22); out('trigger %d: script %d when var %X == %d x %d z %d w %d h %d y %d%s' % (i, v[0], v[2], v[1], v[5], v[6], v[7], v[8], v[9]//16, ' RAIL' if v[4] else ''))
        if scripts: s.script(H[3], H[5], out)
    def called(s, z):
        """The shared scripts a zone's people, signs, triggers and map scripts name themselves."""
        H = s.g.zone(z); e = s.g.events[H[11]]; a, b, c, d = e[4:8]; p = 8; out = [U16(e, p + i*20) for i in range(a)]; p += a*20
        out += [U16(e, p + i*36 + 10) for i in range(b)]; p += b*36 + c*20; out += [U16(e, p + i*22) for i in range(d)]; m = s.g.scripts[H[4]]; q = 0
        while q + 6 <= len(m) and (k := U16(m, q)):
            v = U32(m, q + 2); q += 6
            if k != 1: out.append(v)
        return {v for v in out if v >= 2000}
    def missing(s, zones):
        found = collections.defaultdict(lambda: collections.defaultdict(list)); todo = [(s.g.zone(z)[3], None, 'zone %d' % z) for z in zones]; done = set()
        for z in zones:
            for v in s.called(z): s.calls.setdefault(v, set()).add('zone %d' % z)
        seen = set()
        while todo or set(s.calls) - seen:
            if not todo:
                v = (set(s.calls) - seen).pop(); seen.add(v); r = next((r for r in SHARED if r[0] <= v <= r[1]), None)
                if r: todo.append((r[2], {v - r[0]}, 'shared %d' % v))
                continue
            f, only, who = todo.pop()
            if (f, str(only)) in done: continue
            done.add((f, str(only))); _, code, _, moves, bad = walk(s.g.scripts[f], OWN(f), only)
            for p, (op, a, _) in code.items():
                if op not in DONE: found[op][who].append('%x' % p)
                if op in (0x1C, 0x21) and 2000 <= a[0] < 0x4000: s.calls.setdefault(a[0], set()).add(who)
            for m in moves.values():
                for k, _ in m: s.walks.setdefault(k, set()).add(who)
            for p, op in bad.items(): found[-op][who].append('%x' % p)
        for op, w in sorted(found.items()): print('%x (%d)' % (op, op), *(C.get(str(op), ('?', '?'))), '; '.join('%s: %s' % (k, ' '.join(v[:4]) + (' ... %d' % len(v) if len(v) > 4 else '')) for k, v in w.items())[:400])
        print('shared scripts:', *('%d: %s;' % (k, ', '.join(sorted(v)[:4])) for k, v in sorted(s.calls.items()))); print('movement codes:', *('%d: %s;' % (k, ', '.join(sorted(v)[:3])) for k, v in sorted(s.walks.items())))
    calls = {}; walks = {}

if __name__ == '__main__':
    assert 0x19 in DONE and 0x1C in DONE and len(DONE) > 150; r = Reader(sys.argv[1]); args = sys.argv[2:]
    if args[0] == 'missing': r.missing([int(v) for v in args[1:]])
    else:
        seen = set()
        for v in args:
            if v[0] == 'f': r.script(*map(int, v[1:].split(':')))
            else: f = r.g.zone(int(v))[3]; r.zone(int(v), f not in seen); seen.add(f)
