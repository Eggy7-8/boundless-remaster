"""Brendan and May for the field, in Black 2's style, in Ruby's red, Sapphire's blue and Emerald's green: heads drawn here, on the bodies of Hilbert and Hilda, whose steps they take. Part of avatars.py."""
from PIL import Image
STYLES = {'Ruby': ('f66a4a', 'c53939', '73c55a', '4a9c31'), 'Sapphire': ('4a94f6', '2952b4', 'ffc55a', 'c58b31'), 'Emerald': ('4ac57b', '217b4a', 'f68b4a', 'bd5229')}      # the clothes, their shade; the bag and shoes, their shade
INK = dict(W='ffffff', w='cedeef', s='9cadd6', k='000000', o='42424a', h='4a3939', j='d69c73', l='ffd6bd', b='a56b42', B='c58b52', c='6b4229')
HEADS = {'Brendan': ('Hilbert', """
..........kkkkkk
........kkWWWWWWkk
.......kWWWWWWWWWWk
......kWWWWWWWWWWwwk
.....kWWWWWWWWWWWWwsk
.....kWWWWWWWWWWWwwsk
.....kWWWWWWWWWWWwwsk
.....kwWWWWWWWWWwwssk
.....kwwWWWWWWwwwsssk
.....kosswwwwwwwsssok
.....koooosssssssoook
.....kaaoooooooooodak
.....jkhhooooooohhhkj
......kkhhhhhhhhhhkk
.......khhhhhhhhhhk
........kkhhhhhhkk""", """
..........kkkkkk
........kkWWWWWWkk
.......kWWWWWWWWWWk
......kWWWWWWWWWWwwk
.....kWWWWWWWWWWWwwsk
.....kWWWWWWWWWWWwwsk
.....kwWWWWWWWWWWwwsk
.....kwWoooooooooowsk
.....koooooaddaoooook
....kkooooaaddaaoooohk
....khhoooddooddooohhk
.....khhhjjjjjjjjhhhk
.....khhlWkllllkWlhhk
.....kjhlWkllllkWlhjk
......kkjllllllllljkk
.......kkjjlllljjkk""", """
..........kkkkkk
........kkWWWWWWkkk
.......kWWWWWWWWWwwkk
......kWWWWWWWWWWWwwsk
......kWWWWWWWWWWWwwssk
.....kWWWWWWWWWWWWwwssk
.....kooWWWWWWWWWWwwsssk
.....kaaooWWWWWWWwwwsssk
.....kaadooooWWWwwwssssk
.....koooooooooowwsssskk
......khooooooooossssk
......kllhhhoooohsssk
......kWklhhjjhhhkkk
......kWkllljjhhhk
......kllllllljhkk
.......kkjllljkk"""), 'May': ('Hilda', """
.........kkkkkkkk
.......kkaaaaaaaakk
......kaaaaWWWWaaaak
.....kaaaaWWWWWWaaadk
.....kaaaaWWaaWWaaadk
.....kaaaaaWWWWaaaddk
....kbdaaaaaaaaaaaddbk
...kbbbddaaaaaaaaddbbbk
..kbBbbbbddddddddbbbbBbk
..kbBbckbbbddddbbbbkcbBbk
..kbbckbbbbbddbbbbbbkcbbk
..kbbckbbBbbbbbbBbbbkcbck
...kbckcbBbbbbbbBbbckkbck
...kck.kcbbbbbbbbbck.kck
....k...kccbbbbbcck...k
.........kkccccckk""", """
......kaakkkkkkkkaak
......kaaaaaaaaaaaadk
......kaaaWWaaWWaaadk
.....kaaaWWaaaaWWaaadk
.....kaaaaaaaaaaaaaadk
.....kddbbbbbbbbbbbddk
....kbdbbBBbbbbbBBbbdbk
...kbbbbBBbbbbbbbBBbbbbk
..kbBbbbbbbbcbbbbbbbbbBbk
..kbBbckbbbcjcbbbbbkcbBbk
..kbbckcbbcjljccbbckcbbbk
..kbbckcbWkllllkWbckcbbck
...kbck.klWkllkWlk.kbck
...kck..kjllllllljk.kck
....k...kkjlllljkk...k
.........kkjjjjkk""", """
.........kkkkkkkaak
.......kkaaaaaaaaaak
......kaaWWaaaaaaadk
.....kaaWWaaaaaaaaddk
.....kaaaaaaaaaaaaddkaak
.....kbbdaaaaaaaadddaaadk
.....kbBbbddaaaaddbbkkddk
.....kbBbbbbddddbbbbbkkk
....kbbbbbbbbbbbbBbbbk
....kbbjlcbbkbbbbBBbbbk
.....kcllWkcckbbbbBBbbbk
......klWkllckcbbbbBbbbk
......klWklljjkcbbbbbbck
......kllllljjkkcbbbbck
.......kjlllljk.kccck
........kkjjjk...kkk""")}
rgb = lambda x: (*bytes.fromhex(x), 255)

def bodies(name, style):      # which of the body's colours become which
    main, shade, bag, dark = STYLES[style]
    if name == 'Brendan': return {'427bc6': main, '73a5e7': main, '39529c': shade, 'ffffff': bag, 'cedeef': bag, 'adbdd6': dark, 'ef6b6b': bag, '9c5a6b': dark}
    return {'634239': shade, '7b5a52': main, '422939': '393942', 'ffffff': main, 'cedeef': main, 'adbdd6': shade, 'ef5a9c': 'ffc55a', 'c65284': 'c58b41', '844263': '8b5a29', '427bc6': '5a5a63', '39529c': '42424a'}

def strip(name, style, base):
    """base: the strip of 24 whose body it is; north, south, west, east, three steps each, then the same running"""
    own, *heads = HEADS[name]; ink = {k: rgb(v) for k, v in (INK | dict(a=STYLES[style][0], d=STYLES[style][1])).items()}; to = {rgb(a): rgb(b) for a, b in bodies(name, style).items()}; out = Image.new('RGBA', base.size); frames = [base.crop((i*32, 0, i*32 + 32, 32)) for i in range(24)]; q = out.load()
    for i, f in enumerate(frames):
        face = i//3 % 4; stand = frames[face*3].getbbox(); now = f.getbbox(); down = now[1] - stand[1]; along = 0 if face < 2 else now[0] - stand[0] if face == 2 else now[2] - stand[2]; p = f.load(); head = heads[min(face, 2)].strip('\n').split('\n')
        for y in range(20 + down, 32):
            for x in range(32):
                far = abs(x - 15.5); ink4 = '%02x%02x%02x' % p[x, y][:3] in ('634239', '7b5a52', '422939', '000000')
                loose = i in (7, 8, 10, 11) and ink4 and far > 4 and y < 22 + down if name == 'Brendan' else i in (13, 14) and far > 4 and y < 23 + down or i in (4, 5, 16, 17) and ink4 and far > 6 + (i < 6)*.6 and y < 24 + down      # ends of the other's hair
                if p[x, y][3] and not loose: q[i*32 + x, y] = to.get(p[x, y], p[x, y])
        for y, row in enumerate(head, 4 + down):
            for x, c in enumerate(row, 3):
                x = (31 - x if face == 3 else x) + along
                if c != '.' and 0 <= x < 32 and 0 <= y < 32: q[i*32 + x, y] = ink[c]
    return out

RIDERS = {'Ethan': ('f76b4a', 'c63939', 'efefff', 'bdb5d6'), 'Lyra': ('ff6b63', 'ce3939', 'ffde5a', 'ce9c39'), 'Red': ('f76b4a', 'c63939', 'ce9c00', '8c5229'), 'Lucas': ('5a84e7', '39638c', 'ffde5a', 'ce9c39'), 'Dawn': ('ef94c6', 'c66b9c', 'ffde5a', 'ce9c39'), 'Lucas Platinum': ('5a84e7', '39638c', 'cecede', 'ada5ce'), 'Dawn Platinum': ('f76b4a', 'c63939', 'efefff', 'bdb5d6')}
RIDERS |= {f'{who} {k}': (*v[:2], *(v[2:] if who == 'Brendan' else ('ffc55a', 'c58b41'))) for who in HEADS for k, v in STYLES.items()}      # clothes and bicycle, their shade; bag and shoes, their shade

def riding(name, own, base, stand):
    """the one of whom no picture riding exists. own: their strip of 24; base: Hilbert on the bicycle (16) or on a Pokemon's back (4); stand: his 24. Finds where his head is in each and puts theirs there"""
    main, shade, bag, dark = RIDERS[name]; to = {rgb(a): rgb(b) for a, b in {'427bc6': main, '73a5e7': main, '39529c': shade, 'ffffff': bag, 'cedeef': bag, 'adbdd6': dark, 'ef6b6b': bag, '9c5a6b': dark}.items()}; n = base.width//32; out = Image.new('RGBA', base.size); b, st, o, q = base.load(), stand.load(), own.load(), out.load(); low = name.split()[0] not in HEADS      # low: their heads sit a pixel lower than his
    for i in range(n):
        face = i if n == 4 else i - 12 if i > 11 else i//3
        def off(at): return sum(st[face*96 + x, y] != (b[i*32 + x + at[0], y + at[1]] if 0 <= x + at[0] < 32 and 0 <= y + at[1] < 32 else 0) for y in range(5, 15) for x in range(32) if st[face*96 + x, y][3])
        along, down = min(((x, y) for x in range(-7, 8) for y in range(-5, 8)), key=off); assert off((along, down)) < 110, (i, along, down)
        for y in range(20 + down, 32):
            for x in range(32):
                if b[i*32 + x, y][3]: q[i*32 + x, y] = to.get(b[i*32 + x, y], b[i*32 + x, y])
        for y in range(20 + low):
            for x in range(32):
                if o[face*96 + x, y][3] and 0 <= x + along < 32 and 0 <= y + down - low: q[i*32 + x + along, y + down - low] = o[face*96 + x, y]
    return out

FISHERS = RIDERS | {'Hilbert': ('427bc6', '39529c', 'ffffff', 'adbdd6'), 'Hilda': ('ffffff', 'adbdd6', 'ef5a9c', 'c65284')}

def fishing(name, own, base, stand):
    """the same for the rod. base: Nate with it (12 of 64x64: north, south, west, four each); stand: his 24. His head goes pixel by pixel, as the rod is before it"""
    main, shade, bag, dark = FISHERS[name]; to = {rgb(a): rgb(b) for a, b in {'395ace': main, '214284': shade, 'ffffff': bag, 'bdc6d6': dark}.items()}; out = Image.new('RGBA', base.size); b, st, o, q = base.load(), stand.load(), own.load(), out.load(); low = name.split()[0] not in (*HEADS, 'Hilbert', 'Hilda')
    hair = {rgb(c) for c in ('736342', '524231', '392121', 'ef7342', 'bd4a29', '943121')}
    for i in range(12):
        face = i//4; his = {(x, y): st[face*96 + x, y] for y in range(20) for x in range(32) if st[face*96 + x, y][3]}
        def off(at): return sum(c != b[i*64 + x + at[0], y + at[1]] for (x, y), c in his.items() if y < 15)
        along, down = min(((x, y) for x in range(6, 27) for y in range(6, 27)), key=off); assert off((along, down)) < 110, (i, along, down)
        head = {(x + along, y + down - low): o[face*96 + x, y] for y in range(20 + low) for x in range(32) if o[face*96 + x, y][3]}
        for y in range(64):
            for x in range(64):
                c = b[i*64 + x, y]; mine = c[3] and his.get((x - along, y - down)) != c and not (y - down < 25 and c in hair or y - down < 15 and c == rgb('000000')) and not ((x, y) in head and y - down > 15 and c == rgb('000000'))
                if mine: q[i*64 + x, y] = to.get(c, c)
                elif (x, y) in head: q[i*64 + x, y] = head[x, y]
    return out
