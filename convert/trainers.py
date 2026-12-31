"""The trainers the player can be, whole and from behind, for the title screen: the ROM has them so only from the front. Pose, legs and colours are the ROM's; heads and backs are drawn here.

Rows replace the picture's own, with its colours lettered in the order they first come (or `more`); patches lie over it, '.' keeps; swaps recolour a part: letters, to, rows, columns."""
from PIL import Image
from hoenn import STYLES
KEYS = 'abcdefghijklmnopqrstuvwxyz'
BAG = """.ddddddddd.
dMmmmmmmmyd
dMMmmmmmmyd
dMmmmmmmmyd
dmmmmmmmyyd
dyyyyyyyyyd
dMmmmmmmmyd
dMdddddddyd
dMmmmmmmmyd
dmmmmmmmmyd
dmmmmmmmyyd
dyyyyyyyyyd
.ddddddddd."""
BACKS = {
'Ethan': dict(front=206, at=1, more=dict(x='5a5a73'), rows="""
...........bbaccccabb
..........bbbaccccabbb
.........bbbbaccccabbbb
.........ebbbaccccabbbd
.........ebbbaccccabbbdf
.........ebbbaccccabbddf
........fdbbbaccccabbbddf
.......fbbddddddddddddbbdf
......fbbbbbbbbbbbbbbbbbbdf
......fdbbbbeeeeeeeebbbbddf
.......fddbbbbbbbbbbbbdddf
........fffddddddddddddfff
.........fbbdbbdbbdbbdbf
......ggg.fdbdbdbbdbdbdf
....gghiai.fdfdbddbdfdf
...gaiaihig..fghhhhgf
..bghiiaigfb.fjjjjjjf.k
.lbdhahgghfkjjjjjjjjkjb
lmbddfgfffnlkjjjjjjklnnd
lmlfdddnllnmlffffffffmlnn
nlllffnllllmfkjjjjjjkfmlln
.fnlllnllllnfjjjjjjjjkflnnn
...ffnffflllfjjjjjjjjkflnlln
.........ffnfjkkkkkkkxfnllllf
..........nlfjjjjjjjjkflnllllf
..........nlfjjkkkkjjkfln.fllllf
..........nlfjjjjjjjjkfnf..fllllf
...........nfkjjjjjjkxfnf..nllmlf
...........nnfkkkkkkxfnkf..flmmmlf
...........nllffffffffllf....nlmmln
...........nlllllllllllf....flmmlbf"""),
'Nate': dict(front=142, at=6, rows="""
......aaaaabbbbbabababbbbbbc
......abbbabbbbbbabbbbbbac
.......abbbbabbbbbbbbbabbc
......abbabbbbbabbbbbbbbbba
.....ab.afffffffffffffabbba
........affffffffffffffabbba
........abbabbbabbbabbbabacc
.......abbbabbbbabbbbabbc.a
.......ab.abbabbbbabbbabc
..........babbabbabbabaa
.........b.cabhiiiihbac.ba
.........b..chikkkkic..ba
............cikkkkkic..b
...........dmcchhhhclemml""", swaps=[('gn', 'e', (20, 24), (10, 17))]),
'Rosa': dict(front=143, at=4, rows="""
..bccbbcbcccbccccccbcbcccba
.abcbcccbcbccccccccccbcccca
.bcabccccabcccccccccccbccca
.bcbccccabccccccccccccbccba
.bcbccccabcccccbccccccbbbba
.acbccccagggggggggggggabbaa
..bcbccbaggggggggggggggaaba
..accbaaiiigggggggggiiiaaba
...accca.bccccbccccbcccbaaa
....baab.bccbccccbcccbcbaba
.....abb.bcccccbccccccbaabb
.....bcb..bccbcccccbccb.aba
....aca...bbcccbccbccb..aba
....bc.....bbkmmmmkbb..abb
...bcb......akmmmmka...aba
...bca....fffaklllkafff.aba
..bcc....fhhhfaaaaafhhhfabba
..bcb...fhhhheeeeeeehhhhfaaba
..bca...fhhhheeeeeeeehhhffb
.bcc...nhhhhheeeeeeeeehhhhffaaaaaa
.bcb..fhhhhaaheeeeeeehahhhaajgggggjaa
abca.ahhhfa.aheeeeeehhhhffahfggggfaaehaa"""),
'Hilbert': dict(front=146, at=2, rows="""
...........bbccccccccbd
..........bccccccccccccd
..........bccffffffffccd
.........bcffffffffffffcd
.........bfffffffffffffgd
.........bffffffffffffggd
.........bffffaaaaaffffgd
.........dgfffahhhaffffgd
.........dggggaaaaaggggdhh
........dddddddddddddddhhhhd
.......dhiihhihhhihhihhhhhhd
.......dhhhihhhihhhihhhdhhd
......hiidhhhihhihhhihhdhhhd
......hjkhdhhhihhihhhdhhdd
.....hkihhdhdhhhhhdhdddhd
.....hkkkiidddkkkkddhh.hd
....llhkkhhaldikkidlmldd
....lmlll.aammddddmmlmmlmmd""", swaps=[('fgk', 'm', (20, 37), (9, 21)), ('o', 'n', (20, 37), (9, 23))]),
'Hilda': dict(front=147, at=8, rows="""
........accffffffccaaabaac
.......chfffffffffcaaabac
.......cffffffffffffcaabc
.......cfffeeeeffffffcaac
......cfffffeeeffffffhcac
.....chfffffffffffffhcaaac
.....chffffffffffffhhcaaaac
.....cihhhhhhhhhhhhhicaaaac
......ciiiiiiiiiiiiicaaaaac
......caddaaddaaddaacaaaaac
.......caaddaaddaaddcaaaacc
.......cadadaadaadaacaaabc
.......cadaadadaadacaaac
.....aacdaadaadacdacaaac
....addmcaadaadacmcaaaac""", swaps=[('efijlmhk', 'g', (23, 32), (9, 14))]),
'Red': dict(front=187, at=5, more=dict(y='8b7b29', M='e6de8b'), rows="""
.......cbbbbbbaaaaaaaaad
.......cabbbbaaaaaaaaaad
.......caaaaaaaaaaaaaaad
.......caaaaahhhhhaaaacd
........caaahiiiihaaacd
........ccccchhhhhccccd
.........dddddddddddddd
........dhhghhhhhhhhghhd
........dhghhhghhhghhhhd
.........dhhhghhhghhhhd
..........dhdhhghhdhhd
...........ddkkkkkkdd
..........dcijkkkjicdd
.........dcaaijjjiaaacd
........dhdaaaaaaaaaammdd......ddd""", swaps=[('eg', 'a', (20, 37), (9, 20)), ('eglf', 'c', (20, 34), (18, 23))], patches=[(11, 20, BAG)]),
'Lyra': dict(front=270, at=5, rows="""
........acccccccccbbbbabd
........accccccccccbbbabd
........accccccccccbbbbbd
.........acccccccccbbbad
.........aeeeeeeeeeeeeed
........aefffffffffffffed
........defffffeefffffffd
....gj...deeeefeefeeeeed
....gjjggdgjgjggjggjgjgd....ggg
.....gjjjdgjggjgjgjggjgdgggjjjg
.....ggjggdggjggjggjggdgggjjjjg
.......gggddgjggjggjgddgjjgg
.........dggddggggggddggjjd
........dgggd.dikkid.ddjjg
.........ddd..cikkic...ddd
............eeccccceeell
............effdffdffdkkl
............efdmffmdffdlike
...........effdmmmmdfmedkkkle"""),
'Dawn': dict(front=202, at=5, rows="""
.........acccccccccccccbaa
........accccccccccccccba
........accccccccccccccbba
........acbcbcbcbcbcbcbaa
........ecbcbcbcbcbcbcbf
.......eeacbcbcbcbcbcbcf
.......eggaaaaaaaaaaaaeef
......eagggggegggeggggggagf
......eggeggggegggegggggggf
.......egggegggggegggegggf
.......eeggggegggggegggeff
........egeggggeggggegeef
........fegggegggegggeef
........feggeggggeggeeef""", swaps=[('cbaegf', 'n', (22, 35), (13, 22))], patches=[(9, 19, """fegggegggeggef
feggegggegggef
fegggegggegeef
.feggeggegegf
.fegegggegeef
..feggeggegf
..ffegegeff
....ffffff""")]),
'Brendan': dict(front=197, at=4, more=dict(m='73c55a', y='4a9c31', M='b4e694'), rows="""
...........accccccccccccbd
..........accccccccccccccbd
..........accccccccccccccbbd
..........accccccccccccccbbbd
..........abccccccccccccbbbbd
..........aabbccccccccbbbaabbd
..........eaaabbbbbbbbaaaaebbbd
..........degaaaaaaaaaaaagdbbdd
...........deeaaaaaaaaaeed.bbd
...........dleeeeeeeeeeld..ba
............dleleelellled.bd
.............dllellelled..d
.............ddhjjjjhdd
..............dhjjjjhd
.............deeggggeed.......hh""", swaps=[('mnce', 'f', (19, 35), (11, 23))], patches=[(12, 20, BAG)]),
'May': dict(front=276, at=5, rows="""
........ahaggcccccggaff
.......ahhaggggggggahgf
.......fhaiiiiiiiiiiha
......fhhaiiihiiihiiihf
......ahhaiihiiiiihiiif
......ahhiiihiiihiihiia
......fhhiihiiihiiihihif
.......fihihiiihiihihaha
.......fiaihiihiiihihafhhha
......aiiahhihihihhhaffhhihf
......fiiaahhhhhhhhaafaiiiif
....aaiiihafahkllkhafa.aiiihhf
...fiiihia..ffkllkff...aiiihf
....ffhiih.fkffkkffkf..fihiia
.....fiiii..fkkllkkf..aiihia
......fhiia.ffggggff...ffiif
..aa...fff.fkgcccccgkff..ff""", swaps=[('bm', 'g', (22, 28), (12, 22))]),
'Lucas': dict(front=187, at=4, more=dict(m='e6e6f6', y='5a7bcd', M='ffffff', q='29416a', r='3a5a8c', s='4a7bbd', t='38609c'), rows="""
......cabbbbbbbaaaaaaaac
.....cabbbbbbaaaaaaaaaaac
.....caaaaaaaaaaaaaaaaaac
......ccaaaaaaaaaaaaaacc
.......dccccccccccccccd
.......dqrqqrqqrqqrqqrd
.......drqqrqqrqqrqqrqd
........dqrqqrqqrqqrqd
........dqqrqqrqqrqqrd
.........dqqrqqrqqrqd
.........dfffffffffffd
..........dfefefefefd
.........dssffffffffsd
........dstssssssssstdd
........ddtssssssssstmmd......ddd""", swaps=[('ablfeg', 's', (19, 37), (9, 20)), ('m', 't', (19, 37), (18, 24)), ('eglfa', 't', (19, 34), (20, 24))], patches=[(11, 20, BAG)])}
RECOLOUR = {'Brendan': ('f66a4a', 'c53939', '73c55a', '4a9c31', 'b4e694'), 'May': ('f66a4a', 'c53939', 'ffc55a', 'c58b41')}      # clothes, their shade, bag and shoes, their shade; hoenn.py says in which

def styled(im, name):      # 'May Sapphire'
    who, _, style = name.partition(' ')
    if who not in RECOLOUR or style not in STYLES: return im
    main, shade, bag, dark = STYLES[style]; to = dict(zip(RECOLOUR[who], (main, shade, *((bag, dark, bag) if who == 'Brendan' else ('ffc55a', 'c58b41'))))); im = im.copy(); p = im.load()
    for y in range(im.height):
        for x in range(im.width):
            if p[x, y][3] and (c := '%02x%02x%02x' % p[x, y][:3]) in to: p[x, y] = (*bytes.fromhex(to[c]), 255)
    return im

def twice(im):      # Scale2x: slanted edges stay smooth
    w, h = im.size; p = im.load(); out = Image.new('RGBA', (w*2, h*2)); q = out.load(); at = lambda x, y: p[x, y] if 0 <= x < w and 0 <= y < h else (0, 0, 0, 0)
    for y in range(h):
        for x in range(w):
            e, b, d, f, k = p[x, y], at(x, y - 1), at(x - 1, y), at(x + 1, y), at(x, y + 1); same = b == k or d == f
            q[2*x, 2*y], q[2*x + 1, 2*y], q[2*x, 2*y + 1], q[2*x + 1, 2*y + 1] = (e, e, e, e) if same else (d if d == b else e, f if b == f else e, d if d == k else e, f if k == f else e)
    return out

def back(front, at, rows, more={}, patches=(), swaps=()):
    """front: picture -> its image"""
    im = front.copy(); p = im.load(); w, h = im.size; ink = {}
    for y in range(h):
        for x in range(w):
            if p[x, y][3] and p[x, y] not in ink.values(): ink[KEYS[len(ink)]] = p[x, y]
    own = {v: k for k, v in ink.items()}; ink |= {k: (*bytes.fromhex(v), 255) for k, v in more.items()}; ink['.'] = (0, 0, 0, 0)
    for letters, to, (top, end), (left, right) in swaps:
        for y in range(top, end):
            for x in range(left, right):
                if own.get(p[x, y], '-') in letters: p[x, y] = ink[to]
    for y, row in enumerate(rows.strip('\n').split('\n'), at):
        assert len(row) <= w, (y, row)
        for x, c in enumerate(row.ljust(w, '.')): p[x, y] = ink[c]
    for left, top, patch in patches:
        for y, row in enumerate(patch.split('\n'), top):
            for x, c in enumerate(row, left):
                if c != '.': p[x, y] = ink[c]
    return im

LUCAS = dict(at=3, more=BACKS['Lucas']['more'], swaps=[('b', 's', (19, 37), (8, 27)), ('a', 't', (19, 37), (8, 27))], rows="""
.......cabbbbbbbaaaaaac
......cabbbbbbbaaaaaaaac
......cabbbbbbaaaaaaaaaac
......caabbbaaaaaaaaaaaac
.......caaaaaaaaaaaaaaacc
........dccaaaaaaaaaccd
........dqqccccccccqqqd
........dqrqqrqkqrqqrqd
........dqqrqkqkkqkqrqd
.........dqkdfkkkdfkqd
.........djkdqkkkdqkjd
.........djkkkkkkkkkjd
..........djkkkiikkjd
...........dfjjjjjfd
..........dffefefeffd
..........dsffffffffd""")      # the ROM has no picture of him: Red's body from the front, his own head

def breathing(im, hip):      # two pictures side by side: the upper body sinks by one pixel and comes back
    out = Image.new('RGBA', (im.width*2, im.height)); out.paste(im, (0, 0)); out.paste(im.crop((0, 0, im.width, hip)), (im.width, 1)); out.paste(im.crop((0, hip + 1, im.width, im.height)), (im.width, hip + 1)); return out
