"""Written by ChatGPT (notes/chatgpt/pokemon_animation.py); two things put right after the ROM: the palettes say 4, not 3, and the poses' block is KBCM.

render(files, side, female=False, shiny=False) -> ([(RGBA, ticks)], (ox, oy)).
Supply 20 member byte strings. Coordinates of the animation pivot in output
pixels are (ox,oy). One pass from frame zero, including any intro. No I/O.

CONFIRMED layout and timing units (all binary readers below)
https://github.com/fuddlesworth/pokebw2/blob/main/tools/data/pokemon_graphics.py
https://github.com/fuddlesworth/pokebw2/blob/main/tools/data/nitro_2d.py
https://github.com/fuddlesworth/pokebw2/blob/main/tools/data/nitro_cells.py
https://github.com/fuddlesworth/pokebw2/blob/main/docs/cells-and-animations.md
CONFIRMED transforms, node clocks, OAM fields
https://github.com/fuddlesworth/pokebw2/blob/main/src/pml/pml_multi_cell_sprite.c
https://github.com/fuddlesworth/pokebw2/blob/main/lib/nnsys/src/g2d/g2d_MultiCellAnimation.c
https://problemkaputt.de/gbatek.htm#lcdobjoamattributes
GUESS policies for hack variants and rasterization listed at end.
"""
from math import cos, sin, pi, floor, ceil
from struct import unpack_from, pack, error
from PIL import Image


def check(ok, message):
    if not ok:
        raise ValueError(message)


def raw(b):
    if b[:1] != b'\x11':
        return b
    n = int.from_bytes(b[1:4], 'little')
    p = 4
    if not n:
        n, = unpack_from('<I', b, p)
        p += 4
    check(0 < n <= 16777216, 'invalid LZ11 size')
    out = bytearray()
    while len(out) < n:
        mask = b[p]
        p += 1
        for shift in reversed(range(8)):
            if len(out) == n:
                break
            a = b[p]
            p += 1
            if not (mask >> shift & 1):
                out.append(a)
                continue
            hi = a >> 4
            extra = 2 if hi == 1 else 1 if hi == 0 else 0
            word = int.from_bytes(b[p-1:p+1+extra], 'big')
            p += 1+extra
            distance = (word & 4095)+1
            length = (word >> 12) + (1 if hi >= 2 else 17 if not hi else 273-65536)
            check(distance <= len(out) and p <= len(b) and len(out)+length <= n,
                  'invalid LZ11 reference')
            for _ in range(length):
                out.append(out[-distance])
    return bytes(out)


def bank(b, sig, tag):
    check(b[:4] == sig and b[16:20] == tag, 'expected %r/%r, got %r' % (sig, tag, b[:4]))
    size, = unpack_from('<I', b, 20)
    check(8 <= size <= len(b)-16, 'bad Nitro block length')
    return b[24:16+size]


def apart(ink):
    """A palette without two equal colours: a step of one, which nobody sees, so that each can be exchanged for its shiny one."""
    seen = set(); out = []
    for c in ink:
        k = 0
        while c[3] and (now := (*c[:2], c[2] ^ k, c[3])) in seen: k += 1
        if c[3]: c = now; seen.add(c)
        out.append(c)
    return out


def read(b, fmt, p=0):
    return unpack_from('<'+fmt, b, p)


def sequences(b):
    count, total, table, frames, values = read(b, 'HHIII')
    result = []
    for i in range(count):
        n, loop, kind, mode, start = read(b, 'HHIII', table+16*i)
        kind &= 65535
        check(kind <= 2 and mode in (1,2,3,4) and loop < n, 'unsupported sequence type or loop')
        rows = []
        for j in range(n):
            ptr, ticks = read(b, 'IH', frames+start+j*8)
            q = values+ptr
            idx, = read(b, 'H', q)
            srt = (idx, 0, 4096, 4096, 0, 0)
            if kind == 1:
                srt = read(b, 'HHiihh', q)
            if kind == 2:
                srt = srt[:4]+read(b, 'hh', q+4)
            rows.append((ticks, srt))
        if mode >= 3:
            check(loop == 0, 'reverse with nonzero loop start')
            rows.extend(rows[-2:0:-1])
        period = sum(t for t,_ in rows[loop:])
        check(period, 'zero length loop')
        result.append((rows, period if mode in (2,4) else 0))
    return result


def sample(seq, tick):
    rows, period = seq
    total = sum(t for t,_ in rows)
    if tick >= total:
        tick = total-period+(tick-total)%period if period else total-1
    for t, state in rows:
        if tick < t:
            return state
        tick -= t
    raise ValueError('empty timeline')


def matrix(state, x=0, y=0):
    _, angle, sx, sy, dx, dy = state
    a = angle*pi/32768
    c, s = cos(a)/4096, sin(a)/4096
    return c*sx, -s*sy, dx+x, s*sx, c*sy, dy+y


def compose(m, n):
    a,b,c,d,e,f = m
    g,h,i,j,k,l = n
    return a*g+b*j,a*h+b*k,a*i+b*l+c,d*g+e*j,d*h+e*k,d*i+e*l+f


def patch(pixels, width, pal):
    check(max(pixels) < len(pal), 'palette bank missing')
    im = Image.new('RGBA', (width, len(pixels)//width))
    im.putdata([pal[i] for i in pixels])
    return im


def parts(cells, info, pixels, pal):
    n, flags, base, mapping, vram = read(cells, 'HHIII')
    check(flags in (0,1) and not vram, 'unsupported NCER transfer or cell attributes')
    size = 8+8*flags
    if info:
        count, = read(info, 'I')
        check(count == n and len(info) >= 12+48*n, 'MCSS cell count or size mismatch')
        check(len(pixels)%256 == 0, 'expected 256 pixel linear texture')
        sheet = patch(pixels, 256, pal)
    else:
        check(mapping < 4, 'only 1D OAM mapping supported')
    output = []
    dims = (((8,8),(16,16),(32,32),(64,64)),
            ((16,8),(32,8),(32,16),(64,32)),
            ((8,16),(8,32),(16,32),(32,64)))
    for i in range(n):
        row = []
        num, _, ptr = read(cells, 'HHI', base+i*size)
        if info:
            for offset in (24,0):
                x,y,w,h,u,v = read(info,'6i',12+48*i+offset)
                if not w and not h:
                    continue
                check(all(k%4096 == 0 for k in (w,h,u,v)), 'fractional texture rectangle')
                w,h,u,v = [k//4096 for k in (w,h,u,v)]
                check(w>0 and h>0 and 0<=u<=256-w and 0<=v<=sheet.height-h, 'MCSS texture bounds')
                # GUESS derived from DrawQuad: node translation uses 256
                # units/pixel, vertices span 1/16 at FX32 scale. Texture
                # coordinates and dimensions instead use 4096 per pixel.
                row.append((x/256,-y/256,sheet.crop((u,v,u+w,v+h))))
        else:
            for j in range(num):
                a,b,c = read(cells,'3H',base+n*size+ptr+j*6)
                check(not a & 256, 'hardware affine OAM requires external matrix')
                if a & 512:
                    continue
                check(a>>14 < 3 and not a & 0x3c00, 'unsupported OBJ shape, effect or depth')
                w,h = dims[a>>14][b>>14]
                first = (c&1023) << mapping
                check((first*64+w*h)<=len(pixels), 'OBJ tile outside sheet')
                indices = [pixels[first*64+(y//8*w//8+x//8)*64+y%8*8+x%8]+(c>>12)*16
                           for y in range(h) for x in range(w)]
                tile = patch(indices,w,pal)
                if b&4096:
                    tile = tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                if b&8192:
                    tile = tile.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                row.append(((c>>10)&3,j,((b+256)&511)-256,((a+128)&255)-128,tile))
            row = [r[2:] for r in sorted(row,reverse=True)]
        output.append(row)
    return output


def render(files, side, female=False, shiny=False, act=0):
    """Return frames and common pivot. Durations count 60 Hz ticks."""
    check(len(files)==20 and side in ('front','back'), 'need 20 members and front or back')
    try:
        return _render(files, 9 if side=='back' else 0, female, shiny, act)
    except (IndexError, error, KeyError) as exc:
        raise ValueError('truncated resource or invalid animation index: '+str(exc)) from exc


def _render(files, base, female, shiny, act):
    sheet = raw(files[base+3]) if female else b''
    g = bank(sheet or raw(files[base+2]),b'RGCN',b'RAHC')
    p = bank(raw(files[18+int(shiny)]),b'RLCN',b'TTLP')
    fmt,_,length,pos = read(p,'IIII')
    check(length%32==0 and pos+length<=len(p),'need RGB555 16-color palettes')
    pal = []
    for j in range(length//2):
        color, = read(p,'H',pos+2*j)
        pal.append(tuple(((color>>k)&31)*255//31 for k in (0,5,10))+(255 if j%16 else 0,))
    pal = apart(pal)
    fmt,_,layout,length,pos = read(g,'5I',4)
    check(fmt==3 and length and pos+length<=len(g),'expected 4bpp NCGR')
    pixels = [v for a in g[pos:pos+length] for v in (a&15,a>>4)]
    banks = {}
    for k in range(4,8):
        b = raw(files[base+k])
        banks[b[:4]] = b
    def get(sig, tag):
        check(sig in banks, 'missing '+repr(sig)+' in slots +4..+7')
        return bank(banks[sig],sig,tag)
    info = files[base+8]
    # A raw MCSS with 17 cells also begins with 0x11.
    c = get(b'RECN',b'KBEC')
    if info and info[:4]!=pack('<I',read(c,'H')[0]):
        info = raw(info)
    check(info or not layout, 'linear sheet needs +8 MCSS')
    cells = parts(c,info,pixels,pal)
    child = sequences(get(b'RNAN',b'KNBA'))
    roots = sequences(get(b'RAMN',b'KNBA'))
    check(roots,'no NMAR sequence')       # trainers have more than one: the first is standing still, a player's second the throw
    m = get(b'RCMN',b'KBCM')
    count,_,table,nodes = read(m,'HHII')
    timeline = []
    elapsed = 0
    bounds = [0,0,0,0]
    for ticks,root in roots[act][0]:
        check(elapsed+ticks <= 36000,'timeline too long')
        check(root[0]<count,'pose index outside NMCR')
        n,slots,off = read(m,'HHI',table+8*root[0])
        pose = [read(m,'HhhH',nodes+off+j*8) for j in range(n)]
        for tick in range(ticks):
            objects = []
            shared = {}
            for seq,x,y,attr in pose:
                slot = attr>>8
                check(slot<slots and (attr&255) in (0,1,32,33),'unsupported node attributes')
                state = shared.setdefault(slot,sample(child[seq],tick+(elapsed if attr&1 else 0)))
                mat = compose(matrix(root),matrix(state,x,y))
                for dx,dy,im in cells[state[0]]:
                    tr = compose(mat,(1,0,dx,0,1,dy))
                    objects.append((tr,im))
                    a,b,c,d,e,f = tr
                    for u in (0,im.width):
                        for v in (0,im.height):
                            xx,yy = round(a*u+b*v+c,8),round(d*u+e*v+f,8)
                            bounds = [min(bounds[0],xx),min(bounds[1],yy),
                                      max(bounds[2],xx),max(bounds[3],yy)]
            if timeline and timeline[-1][0]==objects:
                timeline[-1][1]+=1
            else:
                timeline.append([objects,1])
        elapsed += ticks
    x,y = map(floor,bounds[:2])
    size = ceil(bounds[2])-x,ceil(bounds[3])-y
    check(min(size)>0 and size[0]*size[1]*len(timeline)<=64000000,'empty or excessive canvas')
    out = []
    for objects,t in timeline:
        frame = Image.new('RGBA',size)
        for (a,b,c,d,e,f),im in (reversed(objects) if info else objects):
            det = a*e-b*d
            if not det:
                continue
            inv = (e,-b,e*(x-c)-b*(y-f),-d,a,a*(y-f)-d*(x-c))
            frame.alpha_composite(im.transform(size,Image.Transform.AFFINE,
                                               tuple(v/det for v in inv),Image.Resampling.NEAREST))
        out.append((frame,t))
    return out,(-x,-y)


def _test():
    def block(sig,tag,data):
        return pack('<4sHHIHH4sI',sig,65279,256,len(data)+24,16,1,tag,len(data)+8)+data
    def anim(sig,kind,rows):
        head = pack('<HHIIIII',1,len(rows),24,40,40+8*len(rows),0,0)
        head += pack('<HHIII',len(rows),0,kind,2,0)
        return block(sig,b'KNBA',head+b''.join(pack('<IHH',i*len(r),t,0)
                    for i,(t,r) in enumerate(rows))+b''.join(r for t,r in rows))
    def image(data,layout):
        return block(b'RGCN',b'RAHC',pack('<HH5I',1,32,3,0,layout,len(data),24)+data)
    files = [b'']*20
    files[2] = image(bytes([1])+bytes(31),0)
    files[18] = block(b'RLCN',b'TTLP',pack('<4I16H',3,0,32,16,0,31,*([0]*14)))
    files[4] = block(b'RECN',b'KBEC',pack('<HH5IHHI3H',1,0,24,0,0,0,0,1,0,0,0,4096,0))
    files[5] = anim(b'RNAN',65537,[(2,pack('<HHiihh',0,0,4096,4096,0,0)),
                                   (1,pack('<HHiihh',0,16384,8192,4096,0,0))])
    files[6] = block(b'RCMN',b'KBCM',pack('<HH4IHHIHhhH',1,0,20,28,0,0,1,1,0,0,0,0,32))
    files[7] = anim(b'RAMN',131072,[(3,bytes(2))])
    frames,origin = render(files,'front',True)
    assert origin==(8,0) and [t for _,t in frames]==[2,1]
    assert frames[0][0].getbbox()==(15,0,16,1)
    assert frames[1][0].getbbox()==(7,14,8,16)
    files[2] = image(bytes([1])+bytes(1023),1)
    files[8] = pack('<IHHhh12i',1,8,8,0,0,0,0,32768,32768,*([0]*8))+bytes(4)
    files[5],files[6] = files[6],files[5]
    frames,origin = render(files,'front')
    assert frames[0][0].getbbox()==(8,0,9,1)
    # Shift +1 right and 2 up in local space. Check a full back group.
    files[8] = files[8][:12]+pack('<ii',256,512)+files[8][20:]
    files[9:18] = files[:9]
    files[19] = files[18][:42]+pack('<H',992)+files[18][44:]
    shifted,(ox,oy) = render(files,'back',shiny=True)
    assert shifted[0][0].getpixel((ox+1,oy-2))==(0,255,0,255)
    assert raw(bytes([17,18,0,0,64,65,0,0,0]))==b'A'*18
    assert raw(bytes([17,18,1,0,64,65,16,0,0,0]))==b'A'*274
    assert raw(bytes([17,5,0,0,64,65,48,0]))==b'AAAAA'


if __name__=='__main__':
    _test()

# Unconfirmed (GUESS)
# Sequence 0 at one tick per display frame, reverse endpoint policy, nearest
# sampling and first-node-nearest MCSS depth may differ from hardware. No idle freezes,
# battle camera, external OBJ matrices, shadows or palette-only form lookup.
# Missing female sheet falls back to male. Empty +8 selects tiled OAM.
