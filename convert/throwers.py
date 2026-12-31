"""How the avatars that the ROM shows only from the front look from behind, and how they throw: the ROM's own back pictures of Red (31), Leaf (32) and Lyra (33), all 31 frames, in other clothes. title.py uses it.

Each piece of clothing has colours of its own there, so most of it is a change of colours; a hat is one connected piece, which is what gets reshaped."""
from hoenn import STYLES
from PIL import Image

def rgb(c): return (*bytes.fromhex(c), 255)

def piece(p, w, h, inks, most=None):
    """The largest connected piece in these colours (that with the most of one of them), as a set of places."""
    worth = lambda got: sum(p[q] == most for q in got) if most else len(got)
    left = {(x, y) for y in range(h) for x in range(w) if p[x, y] in inks}; best = set()
    while left:
        todo = [left.pop()]; got = set(todo)
        while todo:
            x, y = todo.pop()
            for q in ((x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1)):
                if q in left: left.remove(q); got.add(q); todo.append(q)
        if worth(got) > worth(best): best = got
    return best

LIKE = dict(
    Ethan=(31, {'6a4a39': '3b3440', '523120': '241f29', '5a7bac': 'd8323e', '5a8ba4': 'f0665e', '295a83': 'a01c30', '203952': 'e4e6ee', '314a73': '30303c', '525252': 'c4c6d2', 'b4a49c': 'e6d6cc'}, ('31313d', '1f1f29')),
    Lucas=(31, {'6a4a39': '3f4f7d', '523120': '29325a', '5a7bac': '3f4152', '5a8ba4': '5d6076', '295a83': '2a2b3a', '203952': 'c8323c', '314a73': '4a78b4', '525252': 'dcdcec'}, ('d84848', 'a82a34')))
LIKE['Lucas Platinum'] = (31, LIKE['Lucas'][1] | {'5a7bac': '38629a', '5a8ba4': '5486be', '295a83': '264672', '314a73': '3a3d50'}, LIKE['Lucas'][2])
LIKE['Dawn'] = (32, {'835241': '3f4f82', '523120': '29325c', 'ac7331': '6480b8', '7bbdde': '3d3d4c', '528bb4': '282834', 'ff625a': 'f47aa6', 'c54141': 'c44878', 'ffc55a': 'e24a52'}, ('f8f8fc', 'c6cade'))
LIKE['Dawn Platinum'] = (32, LIKE['Dawn'][1] | {'7bbdde': 'e0506c', '528bb4': 'ae3050', 'ff625a': 'e0506c', 'c54141': 'ae3050', 'ffc55a': 'f4f4fa'}, LIKE['Dawn'][2])
for style, (main, shade, bag, dark) in STYLES.items():
    LIKE['Brendan ' + style] = (31, {'6a4a39': '4a3a3c', '523120': '2b2126', '5a7bac': main, '5a8ba4': main, '295a83': shade, '203952': '2c2c38', '314a73': '34343f', 'ffffff': '2c2c38', '525252': bag, '393931': '2a2a30'}, ('f4f4fa', 'c2c6da'))
    LIKE['May ' + style] = (33, {'314a83': main, '202029': shade, 'b40810': main, '7b1018': shade, '520810': shade, '7b4a31': 'a4683c', '623120': '7b4a31'}, (main, shade))

def dress(im, name):
    if name not in LIKE: return im
    base, swaps, (hat, fold) = LIKE[name]; im = im.copy(); w, h = im.size; p = im.load(); q = im.copy().load()
    for y in range(h):
        for x in range(w):
            if q[x, y][3] and (c := '%02x%02x%02x' % q[x, y][:3]) in swaps: p[x, y] = rgb(swaps[c])
    line = rgb({31: '202020', 32: '101010', 33: '000000'}[base]); at = lambda x, y: q[x, y] if 0 <= x < w and 0 <= y < h else (0, 0, 0, 0)
    if base == 31:
        cap = piece(q, w, h, {rgb('c54141')}); top = min(y for _, y in cap); low = max(y for _, y in cap); wide = {}
        for x, y in cap: wide.setdefault(y, []).append(x)
        edge = {y: max(v) for y, v in wide.items()}; end = max(edge.values())
        for x, y in cap: p[x, y] = rgb(fold if x < min(wide[y]) + 3 or y > low - 2 else hat)
        dark = {line, rgb('393931'), rgb('525252'), rgb('836a62')}
        for y in range(low - 9, low + 8):      # the peak
            for x in range(edge.get(y, end - 1) + 2, min(w, end + 9)):
                if q[x, y] in dark and not (y > low + 1 and x < end): p[x, y] = (0, 0, 0, 0)
        for y in range(low + 1):      # its light rim, and the Ball in the hand
            for x in range(w):
                if y < top - 3: p[x, y] = q[x, y]; continue
                if q[x, y] == rgb('525252') and p[x, y][3] and x > min(wide.get(max(y, top))) - 4: p[x, y] = line
                if q[x, y] == rgb('ffffff') and (y < top or x > end + 4): p[x, y] = q[x, y]
        for y in wide:      # the gap at the back of a cap: only a baseball cap has it
            for x in range(min(wide[y]), edge[y]):
                if (x, y) not in cap and y < low - 4 and q[x, y] != line: p[x, y] = rgb(fold if name != 'Ethan' else 'e0a030')
        if name == 'Ethan':
            for x, y in cap:
                if x > edge[y] - 9 and y < low - 1: p[x, y] = rgb('f8c840' if x > edge[y] - 8 else 'b07820')
        if name[:7] == 'Brendan':
            for x, y in cap:
                if low - 5 <= y - (end - x)//9 + 1 <= low - 2: p[x, y] = rgb(swaps['5a7bac'])
    elif base == 32:
        crown = piece(q, w, h, {rgb(c) for c in ('eee6ff', 'bdbdde', 'c54141', 'ff625a', 'cd9473')}, rgb('eee6ff')); band = {}
        for x, y in crown:
            if q[x, y] in (rgb('c54141'), rgb('ff625a')): band[x] = max(y, band.get(x, 0))
        mid = sorted(band.values())[len(band)//2]; over = [x for x, y in crown if y < mid - 7]; l, r = min(over) - 1, max(over) + 1; brim = set()
        for x, y in crown:
            b = band.get(min(max(x, min(band)), max(band))) or mid
            if (x < l or x > r) and y > mid - 7: brim.add((x, y)); p[x, y] = (0, 0, 0, 0)
            elif y > b: p[x, y] = rgb(fold)
            elif q[x, y] == rgb('eee6ff'): p[x, y] = rgb(hat)
            elif q[x, y] == rgb('bdbdde'): p[x, y] = rgb(fold)
        for x, y in brim:      # its outline goes too, and the hat gets one there
            for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
                if at(x + a, y + b) in (line, rgb('73736a')) and (x + a < l or x + a > r): p[x + a, y + b] = (0, 0, 0, 0)
        for x, y in crown - brim:
            for a in (-1, 1):
                if 0 <= x + a < w and (x + a, y) in brim or 0 <= x + a < w and p[x, y][3] and not p[x + a, y][3]: p[x + a, y] = line
    else:
        cloth = {rgb('f6f6f6'), rgb('b4b4b4')}; cap = piece(q, w, h, cloth | {line, rgb('b40810'), rgb('7b1018')}); shell = piece(q, w, h, cloth)
        red = {(x, y) for x, y in cap if q[x, y] in (rgb('b40810'), rgb('7b1018')) and y <= max(b for _, b in shell)}; end = max(x for x, _ in shell)
        low = max(y for _, y in red); far = max(x for x, _ in red); peak = {(x, y) for x, y in cap if q[x, y] in cloth and (x, y) not in shell and x > far - 6 and low - 10 < y < low + 6}
        for x, y in peak: p[x, y] = (0, 0, 0, 0)
        for x, y in peak:
            for a in (0, 1, 2):
                for b in (-1, 0, 1):
                    if at(x + a, y + b) == line and x + a > far: p[x + a, y + b] = (0, 0, 0, 0)
        for x, y in shell | red:
            for a, b in ((1, 0), (0, 1)):
                if x + a < w and not p[x + a, y + b][3]: p[x + a, y + b] = line
        blue = {(x, y) for y in range(h) for x in range(w) if q[x, y] in (rgb('314a83'), rgb('202029'))}      # May's shorts: the blue below the belt
        while blue:
            todo = [blue.pop()]; got = set(todo)
            while todo:
                x, y = todo.pop()
                for s in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if s in blue: blue.remove(s); got.add(s); todo.append(s)
            if max(y for _, y in got) > 104:
                for x, y in got if min(y for _, y in got) > 92 else [c for c in got if c[1] > 96]: p[x, y] = rgb('3a3a48' if q[x, y] == rgb('314a83') else '262630')
        for x, y in shell: p[x, y] = rgb(hat if q[x, y] == rgb('f6f6f6') else fold)
        for x, y in red: p[x, y] = rgb('f8f8fc' if q[x, y] == rgb('b40810') else 'c6cade')
    return im

THROWS = dict(Nate=0, Rosa=1, Hilbert=13, Hilda=14, Red=31, Lyra=33)
