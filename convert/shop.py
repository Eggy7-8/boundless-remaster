"""Read the Poké Mart stock for the game's shared clerk script.

    python shop.py ROM
"""
import json, struct, sys
from pathlib import Path
from nds import Rom, overlays, pages, text


def shops(rom):
    stock = rom.narc('a/2/8/2')
    counts, = rom.narc('a/2/8/3')
    # Black 2 (US) shop code uses this table to index the stock archive by badge count.
    # Boundless keeps the table at the same offset in overlay 36.
    code = next((o for i, o in enumerate(overlays(rom)) if i == 36), b'')
    badges = list(code[0x5133C:0x5133C + 9])
    if len(badges) != 9 or badges != sorted(badges) or any(i >= 6 for i in badges) or len(stock) < 32 or len(counts) < 32:
        raise ValueError('Black 2 Poké Mart stock or badge lookup could not be located')
    # The first six records are badge stock. The next 26 are fixed cash shops.
    item_count = len(rom.narc('a/0/2/4'))
    rows = []
    for i in range(32):
        count = counts[i]
        if count * 2 > len(stock[i]):
            raise ValueError(f'Poké Mart stock record {i} is truncated')
        row = struct.unpack_from(f'<{count}H', stock[i])
        if any(not 0 < item < item_count for item in row):
            raise ValueError(f'Poké Mart stock record {i} contains an invalid item')
        rows.append(row)
    return dict(badges=badges, stock=rows, said=said(rom))


def said(rom):
    """The clerk's own words: the mart's and the Bag's message files."""
    story = rom.narc('a/0/0/3'); mart, clerk, bag = text(story[610]), text(story[614]), text(rom.narc('a/0/0/2')[6])
    line = lambda m: ' '.join(' '.join(pages(m)).split())
    lines = {k: line(m) for k, m in dict(greet=clerk[0], again=clerk[2], broke=mart[0], how=mart[2], total=mart[5], full=mart[10],
                                          cant=bag[77], sellhow=bag[78], pay=bag[79], sold=bag[80]).items()}
    lines['thanks'] = line(mart[8]).split(' You put')[0]      # the TM Case's line, without the case
    lines['bonus'] = line(text(story[613])[15]); assert 'Premier Ball' in lines['bonus']
    if not lines['greet'].startswith('Welcome!') or lines['thanks'] != 'Here you are! Thank you!' or '{w2}' not in lines['total']:
        raise ValueError('Black 2 mart messages are not where they were')
    return lines


def write_shops(rom, out):
    out.mkdir(parents=True, exist_ok=True)
    (out / 'shop.json').write_text(json.dumps(shops(rom)), encoding='utf8')


if __name__ == '__main__':
    write_shops(Rom(sys.argv[1]), Path(__file__).parent.parent / 'extracted' / 'game')
