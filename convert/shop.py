"""Read the Poké Mart stock for the game's shared clerk script.

    python shop.py ROM
"""
import json, struct, sys
from pathlib import Path
from nds import Rom, overlays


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
    return dict(badges=badges, stock=rows)


def write_shops(rom, out):
    out.mkdir(parents=True, exist_ok=True)
    (out / 'shop.json').write_text(json.dumps(shops(rom)), encoding='utf8')


if __name__ == '__main__':
    write_shops(Rom(sys.argv[1]), Path(__file__).parent.parent / 'extracted' / 'game')
