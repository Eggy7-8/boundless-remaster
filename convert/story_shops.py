"""The stock of the shops that a story script opens itself (command 0x149), by their number there.

    python story_shops.py ROM
"""
import json, struct, sys
from pathlib import Path
from nds import Rom

FIRST = 6   # the records before are the marts' stock by badges, as in shop.py

if __name__ == '__main__':
    rom = Rom(sys.argv[1]); stock = rom.narc('a/2/8/2'); counts, = rom.narc('a/2/8/3')
    shops = {i - FIRST: struct.unpack_from(f'<{counts[i]}H', stock[i]) for i in range(FIRST, len(stock)) if 0 < counts[i] * 2 <= len(stock[i])}
    (Path(__file__).parent.parent / 'extracted/game/story_shops.json').write_text(json.dumps(shops))
    print(len(shops), 'shops')
