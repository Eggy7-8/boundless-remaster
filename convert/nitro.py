"""Nintendo DS models (BMD0) and textures (BTX0/TEX0) -> triangles, images and .glb files."""
import json, struct
from math import sqrt
from PIL import Image

U16 = lambda d, p: struct.unpack_from('<H', d, p)[0]
U32 = lambda d, p: struct.unpack_from('<I', d, p)[0]
FX = lambda d, p: struct.unpack_from('<i', d, p)[0] / 4096
FX16 = lambda d, p: struct.unpack_from('<h', d, p)[0] / 4096

def table(d, p):
    """A Nitro name table at p -> [(name, position of its entry)]."""
    n = d[p + 1]; e = p + U16(d, p + 6); size = U16(d, e); names = e + U16(d, e + 2)
    return [(d[names + i*16:names + i*16 + 16].split(b'\0')[0].decode('ascii', 'replace'), e + 4 + i*size) for i in range(n)]

def block(d, kind):
    for i in range(U16(d, 14)):
        p = U32(d, 16 + i*4)
        if d[p:p+4] == kind: return p

# ---- textures ----
rgb = lambda c: tuple((v << 3) | (v >> 2) for v in (c & 31, c >> 5 & 31, c >> 10 & 31))

class Textures:
    def __init__(s, d):
        s.d = d; s.b = b = block(d, b'TEX0'); s.tex = {}; s.pal = {}
        if b is None: return
        s.tex = {n: U32(d, p) for n, p in table(d, b + U16(d, b + 0xE))}
        s.pal = {n: U16(d, p) << 3 for n, p in table(d, b + U16(d, b + 0x34))}
    def image(s, name, pal):
        d, b, prm = s.d, s.b, s.tex[name]
        w, h, fmt = 8 << (prm >> 20 & 7), 8 << (prm >> 23 & 7), prm >> 26 & 7
        off = (prm & 0xFFFF) << 3; clear0 = prm >> 29 & 1
        pb = b + U32(d, b + 0x38) + s.pal.get(pal, 0)
        color = lambda i: rgb(U16(d, pb + i*2)) if pb + i*2 + 2 <= len(d) else (0, 0, 0)
        px = [(0, 0, 0, 0)] * (w*h)
        if fmt == 5:
            t = b + U32(d, b + 0x24) + off; x = b + U32(d, b + 0x28) + off // 2
            for k in range(w*h // 16):
                bits, info = U32(d, t + k*4), U16(d, x + k*2); q = (info & 0x3FFF) * 2; m = info >> 14
                c = [color(q), color(q + 1)]
                mix = lambda a, z: tuple((c[0][i]*a + c[1][i]*z) // (a + z) for i in range(3))
                if m == 0: c += [color(q + 2), None]
                elif m == 1: c += [mix(1, 1), None]
                elif m == 2: c += [color(q + 2), color(q + 3)]
                else: c += [mix(5, 3), mix(3, 5)]
                for j in range(16):
                    v = c[bits >> j*2 & 3]
                    if v: px[(k // (w//4) * 4 + j//4) * w + k % (w//4) * 4 + j % 4] = v + (255,)
        else:
            t = b + U32(d, b + 0x14) + off
            for i in range(w*h):
                if fmt == 7:
                    v = U16(d, t + i*2); px[i] = rgb(v) + (255 * (v >> 15),); continue
                if fmt == 1: v = d[t + i]; px[i] = color(v & 31) + ((v >> 5) * 255 // 7,); continue
                if fmt == 6: v = d[t + i]; px[i] = color(v & 7) + ((v >> 3) * 255 // 31,); continue
                bpp = {2: 2, 3: 4, 4: 8}[fmt]
                v = d[t + i*bpp//8] >> (i*bpp % 8) & ((1 << bpp) - 1)
                if v or not clear0: px[i] = color(v) + (255,)
        im = Image.new('RGBA', (w, h)); im.putdata(px); return im

# ---- models ----
ID = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0]                       # 3x4, row by row
def mul(a, b):
    return [sum(a[r*4 + k] * b[k*4 + c] for k in range(3)) + (a[r*4 + 3] if c == 3 else 0) for r in range(3) for c in range(4)]
def apply(m, v): return tuple(m[r*4]*v[0] + m[r*4+1]*v[1] + m[r*4+2]*v[2] + m[r*4+3] for r in range(3))
def turn(m, v): return tuple(m[r*4]*v[0] + m[r*4+1]*v[1] + m[r*4+2]*v[2] for r in range(3))

def node_matrix(d, p):
    f = U16(d, p); a = FX16(d, p + 2); p += 4; t = (0, 0, 0); s = (1, 1, 1); r = [1, 0, 0, 0, 1, 0, 0, 0, 1]
    if not f & 1: t = [FX(d, p + i*4) for i in range(3)]; p += 12
    if not f & 2:
        if f & 8:
            A, B = FX16(d, p), FX16(d, p + 2); p += 4; k = f >> 4 & 15; row, col = divmod(k, 3)
            r = [0] * 9; r[k] = -1 if f & 0x100 else 1
            rs = [i for i in range(3) if i != row]; cs = [i for i in range(3) if i != col]
            r[rs[0]*3 + cs[0]] = A; r[rs[0]*3 + cs[1]] = B
            r[rs[1]*3 + cs[0]] = -B if f & 0x200 else B; r[rs[1]*3 + cs[1]] = -A if f & 0x400 else A
        else: r = [a] + [FX16(d, p + i*2) for i in range(8)]; p += 16
    if not f & 4: s = [FX(d, p + i*4) for i in range(3)]
    # the DS stores matrices for row vectors: turned over here
    return [v for i in range(3) for v in (r[i]*s[0], r[3+i]*s[1], r[6+i]*s[2], t[i])]

ARGS = {0x10:1,0x11:0,0x12:1,0x13:1,0x14:1,0x15:0,0x16:16,0x17:12,0x18:16,0x19:12,0x1A:9,0x1B:3,0x1C:3,0x20:1,0x21:1,0x22:1,
        0x23:2,0x24:1,0x25:1,0x26:1,0x27:1,0x28:1,0x29:1,0x2A:1,0x2B:1,0x30:1,0x31:1,0x32:1,0x33:1,0x34:32,0x40:1,0x41:0}

class Model:
    """parts: [(material number, billboard, [three (position, uv, colour, normal) each])]"""
    def __init__(s, d, pose=None):      # pose: a matrix for each node, instead of the model's own
        b = block(d, b'MDL0'); s.name, p = table(d, b + 8)[0]; m = b + U32(d, p); s.parts = []
        sbc, mat, shp = (m + U32(d, m + i) for i in (4, 8, 12)); s.scale = FX(d, m + 0x1C)
        nodes = [m + 0x40 + U32(d, q) for _, q in table(d, m + 0x40)]
        s.materials = []
        for n, q in table(d, mat + 4):
            q = mat + U32(d, q); f = U16(d, q + 0x1E); prm = U32(d, q + 0x14); e = q + 0x2C; sc, tr, rot = [1, 1], [0, 0], [0, 1]
            if f & 1:
                if not f & 2: sc = [FX(d, e), FX(d, e + 4)]; e += 8
                if not f & 4: rot = [FX16(d, e), FX16(d, e + 2)]; e += 4
                if not f & 8: tr = [FX(d, e), FX(d, e + 4)]
            poly = U32(d, q + 0xC); dif = U32(d, q + 4)
            s.materials.append(dict(name=n, size=(U16(d, q + 0x20), U16(d, q + 0x22)), scale=sc, move=tr, rot=rot, wrap=prm >> 16 & 15,
                alpha=poly >> 16 & 31, lights=poly & 15, cull=poly >> 6 & 3, mode=poly >> 4 & 3, diffuse=rgb(dif & 0x7FFF),
                ambient=rgb(dif >> 16 & 0x7FFF), emission=rgb(U32(d, q + 8) >> 16 & 0x7FFF), tex=None, pal=None))
        for key, o in (('tex', 0), ('pal', 2)):
            for n, q in table(d, mat + U16(d, mat + o)):
                for i in range(d[q + 2]): s.materials[d[mat + U16(d, q) + i]][key] = n
        shapes = [shp + U32(d, q) for _, q in table(d, shp)]
        stack = {i: ID for i in range(32)}; cur = ID; scaled = 1; now = 0; bill = False; p = sbc
        while True:
            c = d[p]; op, fl = c & 31, c >> 5; p += 1
            if op == 1: break
            if op == 2: p += 2
            elif op == 3: cur = stack[d[p]]; p += 1
            elif op == 4: now = d[p]; p += 1
            elif op == 5: s.draw(d, shapes[d[p]], now, cur, stack, scaled, bill); p += 1
            elif op == 6:
                n = d[p]; p += 3; dst = src = None
                if fl & 1: dst = d[p]; p += 1
                if fl & 2: src = d[p]; p += 1
                cur = mul(stack[src] if src is not None else cur, pose[n] if pose else node_matrix(d, nodes[n]))
                if dst is not None: stack[dst] = cur
            elif op in (7, 8): bill = True; p += 1 + (fl & 1) + (fl >> 1 & 1)
            elif op == 9:                   # where several bones pull at the skin: each from how it stood when the skin was put on
                dst, count = d[p], d[p + 1]; p += 2; cur = [0]*12
                for _ in range(count):
                    q = m + U32(d, m + 16) + d[p + 1]*84; v = [FX(d, q + i*4) for i in range(12)]; back = [v[i + j*3] for i in range(3) for j in range(4)]
                    cur = [a + b*d[p + 2]/256 for a, b in zip(cur, mul(stack[d[p]], back))]; p += 3
                stack[dst] = cur
            elif op == 10: p += 8
            elif op == 11: scaled = 1 if fl & 1 else s.scale
            elif op in (12, 13): p += 2
            elif op: raise ValueError('unknown model command %d' % op)
    def draw(s, d, q, mat, cur, stack, scale, bill):
        p = q + U32(d, q + 8); end = p + U32(d, q + 12); M = s.materials[mat]; out = []; v = [0, 0, 0]
        uv = (0, 0); col = M['diffuse'] if M['lights'] else (255, 255, 255); nrm = None; kind = 0; run = []; w, h = M['size']; S = [scale]*3
        def close():
            if kind == 0: out.extend(run[i:i+3] for i in range(0, len(run) - 2, 3))
            elif kind == 1:
                for i in range(0, len(run) - 3, 4): a, b, c, e = run[i:i+4]; out.extend(([a, b, c], [a, c, e]))
            elif kind == 2:
                for i in range(len(run) - 2): a, b, c = run[i:i+3]; out.append([b, a, c] if i & 1 else [a, b, c])
            else:
                for i in range(0, len(run) - 3, 2): a, b, c, e = run[i:i+4]; out.extend(([a, b, e], [a, e, c]))
        s16 = lambda x: ((x & 0xFFFF) ^ 0x8000) - 0x8000
        s10 = lambda x: ((x & 1023) ^ 512) - 512
        while p < end:
            ops = d[p:p+4]; p += 4
            for op in ops:
                if not op: continue
                a = struct.unpack_from('<%dI' % ARGS[op], d, p); p += 4 * ARGS[op]
                if op == 0x14: cur = stack[a[0] & 31]; S = [1]*3          # the scale comes again after it, as 0x1B
                elif op == 0x1B: S = [S[i] * (((a[i] ^ 0x80000000) - 0x80000000) / 4096) for i in range(3)]
                elif op == 0x20: col = rgb(a[0])
                elif op == 0x21:
                    nrm = turn(cur, [s10(a[0] >> i*10) / 512 for i in range(3)])
                    if M['lights']: col = M['diffuse']       # the light's own work: a colour given before it counts no more
                elif op == 0x22:
                    x, y = s16(a[0]) / 16, s16(a[0] >> 16) / 16; (sn, cs), (sx, sy), (tx, ty) = M['rot'], M['scale'], M['move']
                    uv = ((x*cs*sx + y*sn*sx) / w - tx, (-x*sn*sy + y*cs*sy) / h - ty) if w and h else (0, 0)
                elif op == 0x40: kind = a[0] & 3; run = []
                elif op == 0x41: close(); run = []
                elif 0x23 <= op <= 0x28:
                    if op == 0x23: v = [s16(a[0]) / 4096, s16(a[0] >> 16) / 4096, s16(a[1]) / 4096]
                    elif op == 0x24: v = [s10(a[0] >> i*10) / 64 for i in range(3)]
                    elif op == 0x28: v = [v[i] + s10(a[0] >> i*10) / 4096 for i in range(3)]
                    else:
                        i, j = {0x25: (0, 1), 0x26: (0, 2), 0x27: (1, 2)}[op]; v = v[:]; v[i] = s16(a[0]) / 4096; v[j] = s16(a[0] >> 16) / 4096
                    run.append((apply(cur, [v[i] * S[i] for i in range(3)]), uv, col, nrm))
        s.parts.append((mat, bill, out))

def normal(t):
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = (v[0] for v in t); ux, uy, uz = bx-ax, by-ay, bz-az; vx, vy, vz = cx-ax, cy-ay, cz-az
    n = (uy*vz - uz*vy, uz*vx - ux*vz, ux*vy - uy*vx); l = sqrt(sum(x*x for x in n)); return tuple(x/l for x in n) if l else (0, 1, 0)

def glb(path, parts, unit, soft=False):
    """parts: [(material name, triangles)], one .glb with a primitive each; `unit` DS units to a metre; soft: each corner has a direction of its own."""
    data = bytearray(); views = []; acc = []; prims = []; mats = []
    def put(raw, target=34962): 
        data.extend(b'\0' * (-len(data) % 4)); views.append(dict(buffer=0, byteOffset=len(data), byteLength=len(raw), target=target)); data.extend(raw); return len(views) - 1
    for name, tris in parts:
        verts = {}; idx = []
        for t in tris:
            n = normal(t)
            for p, uv, c, own in t: idx.append(verts.setdefault((tuple(x/unit for x in p), uv, c, own if soft else n), len(verts)))
        vs = list(verts)
        if not vs: continue
        def a(rows, f, kind, comp, **k): acc.append(dict(bufferView=put(b''.join(struct.pack(f, *r) for r in rows)), componentType=comp, count=len(rows), type=kind, **k)); return len(acc) - 1
        ps = [v[0] for v in vs]
        at = dict(POSITION=a(ps, '<3f', 'VEC3', 5126, min=[min(p[i] for p in ps) for i in range(3)], max=[max(p[i] for p in ps) for i in range(3)]),
                  NORMAL=a([v[3] for v in vs], '<3f', 'VEC3', 5126), TEXCOORD_0=a([v[1] for v in vs], '<2f', 'VEC2', 5126),
                  COLOR_0=a([v[2] + (255,) for v in vs], '<4B', 'VEC4', 5121, normalized=True))
        i = put(struct.pack('<%dI' % len(idx), *idx), 34963); acc.append(dict(bufferView=i, componentType=5125, count=len(idx), type='SCALAR'))
        prims.append(dict(attributes=at, indices=len(acc) - 1, material=len(mats))); mats.append(dict(name=name, doubleSided=True))
    j = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name=path.stem)], meshes=[dict(name=path.stem, primitives=prims)],
             materials=mats, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(data))])
    j = json.dumps(j).encode(); j += b' ' * (-len(j) % 4); data.extend(b'\0' * (-len(data) % 4))
    path.write_bytes(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(data)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(data), 0x4E4942) + data)
