"""Read-only access to files in a Nintendo DS ROM."""
import mmap, re, struct
class Rom:
    def __init__(s, path):
        s.f = open(path, 'rb'); s.d = mmap.mmap(s.f.fileno(), 0, access=mmap.ACCESS_READ)
        s.fnt, _, s.fat, _ = struct.unpack_from('<4I', s.d, 0x40)
        s.paths = {}; s._walk(0xF000, '')
    def _walk(s, d, base):
        off, fid, _ = struct.unpack_from('<IHH', s.d, s.fnt + (d & 0xFFF) * 8); p = s.fnt + off
        while (n := s.d[p]):
            name = s.d[p+1:p+1+(n & 127)].decode('ascii'); p += 1 + (n & 127)
            if n & 128:
                sub, = struct.unpack_from('<H', s.d, p); p += 2; s._walk(sub, base + name + '/')
            else: s.paths[base + name] = fid; fid += 1
    def file(s, path):
        a, b = struct.unpack_from('<II', s.d, s.fat + s.paths[path] * 8); return s.d[a:b]
    def narc(s, path): return narc(s.file(path))
def narc(d):
    assert d[:4] == b'NARC', d[:4]
    p = 16; n, = struct.unpack_from('<H', d, p + 8)
    r = struct.unpack_from('<%dI' % (2*n), d, p + 12)
    p += struct.unpack_from('<I', d, p + 4)[0]; p += struct.unpack_from('<I', d, p + 4)[0] + 8
    return [d[p+r[2*i]:p+r[2*i+1]] for i in range(n)]

def blz(d):
    """Nintendo's backward compression, used for code."""
    extra, = struct.unpack_from('<I', d, len(d) - 4)
    if not extra: return bytes(d)
    head = d[-5]; enc = struct.unpack_from('<I', d, len(d) - 8)[0] & 0xFFFFFF; keep = len(d) - enc
    src = d[keep:len(d) - head][::-1]; out = bytearray(); want = enc + extra; i = bit = flags = 0
    while len(out) < want and i < len(src):
        bit >>= 1
        if not bit: flags = src[i]; i += 1; bit = 0x80
        if flags & bit:
            v = src[i] << 8 | src[i+1]; i += 2
            for _ in range(min((v >> 12) + 3, want - len(out))): out.append(out[-(v & 0xFFF) - 3])
        else: out.append(src[i]); i += 1
    return bytes(d[:keep]) + bytes(out[::-1])

def text(d):
    """A message bank -> its messages, as lists of 16-bit characters."""
    n = struct.unpack_from('<H', d, 2)[0]; at, = struct.unpack_from('<I', d, 12); out = []
    for i in range(n):
        o, c, _ = struct.unpack_from('<IHH', d, at + 4 + i*8); v = list(struct.unpack_from('<%dH' % c, d, at + o)); k = v[-1] ^ 0xFFFF
        for j in reversed(range(c)): v[j] ^= k; k = (k >> 3 | k << 13) & 0xFFFF
        v = v[:-1]
        if v[:1] == [0xF100]:           # packed: 9 bits a letter
            bits = sum(w << 16*j for j, w in enumerate(v[1:])); v = [bits >> 9*j & 0x1FF for j in range((len(v) - 1)*16//9)]
            v = v[:next((j for j, c in enumerate(v) if c in (0, 0x1FF)), None)]
        out.append(v)
    return out

def overlays(rom):
    """Every code overlay, uncompressed."""
    at, size = struct.unpack_from('<II', rom.d, 0x50)
    for p in range(at, at + size, 32):
        fid, flags = struct.unpack_from('<II', rom.d, p + 24); a, b = struct.unpack_from('<II', rom.d, rom.fat + fid*8)
        yield blz(rom.d[a:b]) if flags >> 24 & 1 else rom.d[a:b]

BUTTON = re.compile(r'\b(A|B|X|Y|L|R|START|SELECT)(?=\s+[Bb]utton\b)|(?<=[Pp]ress )(L|R|START|SELECT)\b')
def pages(v):
    """A message's pages; names and numbers as {w0}, buttons as {btn:B}, for the game to fill in."""
    out = ''; i = 0
    while i < len(v):
        if v[i] == 0xF000:
            code, n = v[i+1], v[i+2]
            if code in (0xBE00, 0xBE01): out += '\f'
            elif 0x100 <= code < 0x300 and n: out += '{w%d}' % v[i+3]
            i += 3 + n; continue
        out += '\n' if v[i] == 0xFFFE else chr(v[i]); i += 1
    return [BUTTON.sub(lambda m: '{btn:%s}' % m[0], p.strip()) for p in out.split('\f') if p.strip()]

def lz(d):
    """Nintendo's forward compression (kind 0x11), used for pictures; anything else is given back as it is."""
    if d[0] != 0x11: return d
    size = int.from_bytes(d[1:4], 'little'); out = bytearray(); p = 4
    while len(out) < size:
        flags = d[p]; p += 1
        for bit in range(7, -1, -1):
            if len(out) >= size: break
            if not flags >> bit & 1: out.append(d[p]); p += 1; continue
            kind = d[p] >> 4
            if kind == 0: v = int.from_bytes(d[p:p+3], 'big'); p += 3; count = (v >> 12 & 0xFF) + 0x11
            elif kind == 1: v = int.from_bytes(d[p:p+4], 'big'); p += 4; count = (v >> 12 & 0xFFFF) + 0x111
            else: v = int.from_bytes(d[p:p+2], 'big'); p += 2; count = kind + 1
            for _ in range(count): out.append(out[-(v & 0xFFF) - 1])
    return bytes(out)
