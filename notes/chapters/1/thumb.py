"""Read-only: a code overlay of a DS ROM as Thumb assembly, enough of it to read tables and rules.

    python -X utf8 notes/chapters/1/thumb.py ROM overlay [from to]        (hex addresses; overlay -1 is arm9)"""
import struct, sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'convert'))
from nds import Rom, blz
def load(rom):
    at, size = struct.unpack_from('<II', rom.d, 0x50); a, _, ram, s = struct.unpack_from('<4I', rom.d, 0x20); out = {-1: (ram, blz(rom.d[a:a + s]))}
    for p in range(at, at + size, 32):
        n, ram, _, _, _, _, fid, fl = struct.unpack_from('<8I', rom.d, p); a, b = struct.unpack_from('<II', rom.d, rom.fat + fid*8); out[n] = ram, blz(rom.d[a:b]) if fl >> 24 & 1 else bytes(rom.d[a:b])
    return out
SH = ('lsl', 'lsr', 'asr'); IM = ('mov', 'cmp', 'add', 'sub'); ALU = 'and eor lsl lsr asr adc sbc ror tst neg cmp cmn orr mul bic mvn'.split(); CC = 'eq ne hs lo mi pl vs vc hi ls ge lt gt le al svc'.split(); RG = 'str strh strb ldrsb ldr ldrh ldrb ldrsh'.split()
def regs(m, extra=''): return '{' + ' '.join(['r%d' % i for i in range(8) if m >> i & 1] + [extra]*bool(extra)) + '}'
def line(d, ram, p):
    """(text, size) of the instruction at address p"""
    u = lambda a: struct.unpack_from('<H', d, a - ram)[0] if 0 <= a - ram <= len(d) - 2 else 0
    w = lambda a: struct.unpack_from('<I', d, a - ram)[0] if 0 <= a - ram <= len(d) - 4 else 0
    h = u(p); a, b, c = h & 7, h >> 3 & 7, h >> 6 & 7; i5 = h >> 6 & 31; r, i8 = h >> 8 & 7, h & 255; t = h >> 11
    if t < 3: return '%s r%d, r%d, #%d' % (SH[t], a, b, i5), 2
    if t == 3: return '%s r%d, r%d, %s%d' % (('add', 'sub')[h >> 9 & 1], a, b, '#' if h >> 10 & 1 else 'r', c), 2
    if t < 8: return '%s r%d, #%d' % (IM[t - 4], r, i8), 2
    if h >> 10 == 16: return '%s r%d, r%d' % (ALU[i5 & 15], a, b), 2
    if h >> 10 == 17:
        o = h >> 8 & 3; lo, hi = a | h >> 4 & 8, h >> 3 & 15
        return ('%s r%d' % (('bx', 'blx')[h >> 7 & 1], hi) if o == 3 else '%s r%d, r%d' % (('add', 'cmp', 'mov')[o], lo, hi)), 2
    if t == 9: at = (p + 4 & ~3) + i8*4; return 'ldr r%d, =0x%x   ; @%x' % (r, w(at), at), 2
    if t in (10, 11): return '%s r%d, [r%d, r%d]' % (RG[h >> 9 & 7], a, b, c), 2
    if t in (12, 13, 14, 15): k = (4, 4, 1, 1)[t - 12]; return '%s%s r%d, [r%d, #%d]' % (('str', 'ldr')[t & 1], 'b' if k == 1 else '', a, b, i5*k), 2
    if t in (16, 17): return '%s r%d, [r%d, #%d]' % (('strh', 'ldrh')[t & 1], a, b, i5*2), 2
    if t in (18, 19): return '%s r%d, [sp, #%d]' % (('str', 'ldr')[t & 1], r, i8*4), 2
    if t in (20, 21): return 'add r%d, %s, #%d' % (r, ('pc', 'sp')[t & 1], i8*4), 2
    if h >> 8 == 0xB0: return '%s sp, #%d' % (('add', 'sub')[h >> 7 & 1], (h & 127)*4), 2
    if h >> 8 & 0xFE == 0xB4: return 'push ' + regs(i8, 'lr' if h >> 8 & 1 else ''), 2
    if h >> 8 & 0xFE == 0xBC: return 'pop ' + regs(i8, 'pc' if h >> 8 & 1 else ''), 2
    if t in (24, 25): return '%s r%d!, %s' % (('stm', 'ldm')[t & 1], r, regs(i8)), 2
    if h >> 12 == 13: return 'b%s 0x%x' % (CC[h >> 8 & 15], p + 4 + (i8 - 256*(i8 > 127))*2), 2
    if t == 28: o = h & 0x7FF; return 'b 0x%x' % (p + 4 + (o - 2048*(o > 1023))*2), 2
    if t == 30:
        n = u(p + 2); o = (h & 0x7FF) << 12 | (n & 0x7FF) << 1; o -= (o >> 22 & 1) << 23; to = p + 4 + o
        return ('bl 0x%x' % to if n >> 11 == 31 else 'blx 0x%x' % (to & ~3)), 4
    return '.half 0x%04x' % h, 2
def dump(d, ram, p, end):
    while p < end: s, n = line(d, ram, p); print('%x  %s' % (p, s)); p += n
if __name__ == '__main__':
    assert line(bytes.fromhex('10b5'), 0, 0) == ('push {r4 lr}', 2) and line(bytes.fromhex('7047'), 0, 0)[0] == 'bx r14' and line(bytes.fromhex('fff7feff'), 0, 0)[0] == 'bl 0x0'
    ram, d = load(Rom(sys.argv[1]))[int(sys.argv[2])]; dump(d, ram, *(int(v, 16) for v in sys.argv[3:5]) if len(sys.argv) > 4 else (ram, ram + len(d)))
