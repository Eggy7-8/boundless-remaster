"""Extracts Substitute sprites (mons/subf.png, subb.png) and ROM battle/field particle atlas (ui/rom_fx.png)."""
import json, struct, sys
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from animation import render
from nds import Rom

OUT = Path(__file__).parent.parent / 'extracted'

def _decode_spt(d, p):
    _, fl, tlen, poff, plen, *_ = struct.unpack_from('<4s7I', d, p)
    fmt = fl & 7
    w = 8 << ((fl >> 4) & 7); h = 8 << ((fl >> 8) & 7)
    bpp = 1 if fmt in (1, 4, 6) else 0.5 if fmt == 3 else 0.25 if fmt == 2 else 2
    if int(w * h * bpp) != tlen:
        for hh in (8, 16, 32, 64, 128):
            if int(w * hh * bpp) == tlen:
                h = hh; break
    tex = d[p + 32 : p + 32 + tlen]; pal_raw = d[p + poff : p + poff + plen]
    pal = [tuple((c >> k & 31) * 255 // 31 for k in (0, 5, 10)) for c in struct.unpack_from(f'<{len(pal_raw) // 2}H', pal_raw)]
    im = Image.new('RGBA', (w, h))
    for i in range(w * h):
        x, y = i % w, i // w
        if fmt == 1 and i < len(tex):
            v = tex[i]; im.putpixel((x, y), (*(pal[v & 31] if (v & 31) < len(pal) else (255, 255, 255)), (v >> 5) * 255 // 7))
        elif fmt == 6 and i < len(tex):
            v = tex[i]; im.putpixel((x, y), (*(pal[v & 7] if (v & 7) < len(pal) else (255, 255, 255)), (v >> 3) * 255 // 31))
        elif fmt == 3 and i // 2 < len(tex):
            ci = (tex[i // 2] >> (4 * (i & 1))) & 15
            im.putpixel((x, y), (*(pal[ci] if ci < len(pal) else (0, 0, 0)), 0 if ci == 0 else 255))
        elif fmt == 4 and i < len(tex):
            ci = tex[i]; im.putpixel((x, y), (*(pal[ci] if ci < len(pal) else (0, 0, 0)), 0 if ci == 0 else 255))
        elif fmt == 2 and i // 4 < len(tex):
            ci = (tex[i // 4] >> (2 * (i & 3))) & 3
            im.putpixel((x, y), (*(pal[ci] if ci < len(pal) else (0, 0, 0)), 0 if ci == 0 else 255))
    return im

def _spt_at(narc_data, idx, which):
    d = narc_data[idx]; pos = 0; k = 0
    while (pos := d.find(b' TPS', pos)) >= 0:
        if k == which:
            return _decode_spt(d, pos)
        pos += 4; k += 1
    raise KeyError(f'SPT {idx}.{which} missing')

def _fit32(im):
    if im.width == 32 and im.height == 32:
        return im
    if max(im.width, im.height) <= 32:
        out = Image.new('RGBA', (32, 32))
        out.paste(im, ((32 - im.width) // 2, (32 - im.height) // 2), im)
        return out
    return im.resize((32, 32), Image.NEAREST)

# Curated 8x8 ROM particle sprite slots (0..63), matched & visually verified from a/0/0/6, a/0/4/6, a/0/7/5
ATLAS_SPEC = [
    # Row 0: Fire, Blue Flame, Lightning, Water
    ('flame0', 'p6', 160, 1), ('flame1', 'p6', 160, 2), ('flame2', 'p6', 160, 3),
    ('bflame0', 'p6', 724, 2), ('bflame1', 'p6', 724, 3),
    ('bolt0', 'p6', 252, 4), ('bolt1', 'p6', 252, 6), ('water_drop', 'p6', 620, 2),
    # Row 1: Bubble, Grass/Leaf, Petals, Rock, Spike, Fang Up/Down
    ('bubble', 'p6', 148, 0), ('leaf', 'p6', 242, 1), ('leaf_bite', 'p6', 242, 2), ('petal', 'p6', 248, 1),
    ('stone', 'p6', 581, 1), ('sharp_rock', 'p6', 334, 0), ('fang_up', 'p6', 209, 2), ('fang_dn', 'p6', 209, 3),
    # Row 2: Slashes, Hands, Fist, Foot, Star, Sparkle
    ('claw3', 'p6', 255, 6), ('crescent', 'p6', 580, 4), ('fist', 'p6', 168, 2), ('slap_red', 'p6', 166, 2),
    ('foot', 'p6', 190, 2), ('star', 'p6', 163, 2), ('sparkle', 'p6', 146, 2), ('dust', 'p6', 167, 7),
    # Row 3: Rings, Swirl, Safeguard, Heart, Confusion, Sleep, Mist, Smoke
    ('ring', 'p6', 40, 4), ('swirl', 'p6', 15, 1), ('angel', 'p6', 356, 1), ('heart', 'p6', 248, 0),
    ('duck', 'p6', 149, 0), ('sleep_z', 'p6', 268, 1), ('mist', 'p6', 161, 1), ('smoke', 'p6', 164, 1),
    # Row 4: Poison, Spike/Needle, Shadow, Bell, Music Notes, Eye, Anger
    ('poison0', 'p6', 459, 1), ('poison1', 'p6', 459, 3), ('spike', 'p6', 198, 3), ('roots', 'p6', 701, 1),
    ('shadow_orb', 'p6', 535, 4), ('bell', 'p6', 385, 4), ('note1', 'p6', 212, 1), ('note2', 'p6', 212, 3),
    # Row 5: Status/Misc sprites
    ('eye', 'p6', 382, 3), ('anger', 'p6', 377, 0), ('burst', 'p6', 166, 3), ('bee', 'p6', 633, 1),
    ('red_x', 'p6', 509, 0), ('sun_gear', 'p6', 167, 6), ('starburst', 'p6', 165, 2), ('gift', 'p6', 387, 0),
    # Row 6: Evolution/Level/Heal, Ice, Fireball, Green Crescent
    ('evo_glow', 'n75', 30, 0), ('evo_swirl', 'n75', 30, 1), ('heal_ring', 'n75', 27, 1), ('boom', 'p6', 295, 1),
    ('fireball', 'p6', 295, 3), ('frost', 'p6', 490, 4), ('icicle', 'p6', 577, 0), ('g_slash', 'p6', 301, 2),
    # Row 7: Extra move accents (Egg, Spoon, Ghost, Ring, ConcRing, Arc, Seal, Cloud)
    ('egg', 'p6', 290, 2), ('spoon', 'p6', 303, 1), ('ghost_face', 'p6', 306, 2), ('c_ring', 'p6', 205, 0),
    ('slap_blk', 'p6', 166, 1), ('arc', 'p6', 162, 3), ('seal', 'p6', 457, 3), ('white_orb', 'p6', 164, 0),
]

def generate(rom):
    mons = rom.narc('a/0/0/4')
    pack = [b''] * 20
    pack[0] = pack[2] = mons[15020]; pack[4] = mons[15021]; pack[5] = mons[15022]; pack[6] = mons[15023]; pack[7] = mons[15024]; pack[8] = mons[15025]
    pack[9] = pack[11] = mons[15026]; pack[13] = mons[15027]; pack[14] = mons[15028]; pack[15] = mons[15029]; pack[16] = mons[15030]; pack[17] = mons[15031]
    pack[18] = mons[15032]; pack[19] = mons[15033]
    (OUT / 'mons').mkdir(parents=True, exist_ok=True)
    for side, code in (('front', 'f'), ('back', 'b')):
        im = render(pack, side)[0][0][0]
        im.save(OUT / 'mons' / f'sub{code}.png')

    narcs = dict(p6=rom.narc('a/0/0/6'), p46=rom.narc('a/0/4/6'), n75=rom.narc('a/0/7/5'))
    sheet = Image.new('RGBA', (8 * 32, 8 * 32))
    slots = {}
    for i, (name, nk, idx, which) in enumerate(ATLAS_SPEC):
        im = _fit32(_spt_at(narcs[nk], idx, which))
        sheet.paste(im, ((i % 8) * 32, (i // 8) * 32), im)
        slots[name] = i
    (OUT / 'ui').mkdir(parents=True, exist_ok=True)
    (OUT / 'battle').mkdir(parents=True, exist_ok=True)
    sheet.save(OUT / 'ui' / 'rom_fx.png')
    (OUT / 'battle' / 'rom_fx.json').write_text(json.dumps(dict(cell=32, cols=8, slots=slots), indent=2), 'utf8')
    print(f'effects_art: subf/subb + {len(slots)} ROM particle sprites -> ui/rom_fx.png')

if __name__ == '__main__':
    generate(Rom(sys.argv[1]))
