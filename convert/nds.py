"""Read-only access to files in a Nintendo DS ROM."""
import mmap, struct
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
        if v[:1] == [0xF100]:           # packed: 9 bits a letter, 15 bits used of each number
            bits = sum(w << 15*j for j, w in enumerate(v[1:])); v = []
            while (c := bits & 0x1FF) not in (0, 0x1FF): v.append(c); bits >>= 9
        out.append(v)
    return out

def overlays(rom):
    """Every code overlay, uncompressed."""
    at, size = struct.unpack_from('<II', rom.d, 0x50)
    for p in range(at, at + size, 32):
        fid, flags = struct.unpack_from('<II', rom.d, p + 24); a, b = struct.unpack_from('<II', rom.d, rom.fat + fid*8)
        yield blz(rom.d[a:b]) if flags >> 24 & 1 else rom.d[a:b]
