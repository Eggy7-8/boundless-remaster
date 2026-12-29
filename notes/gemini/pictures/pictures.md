# Boundless Black 2 Pictures Notes

Module: `notes/gemini/pictures/pictures.py`
Target ROM: `Boundless Deluxe/roms/Boundless Black 2 v1.1.0.nds`
All code offsets below refer to decompressed `arm9.bin` (loaded at RAM `0x02004000`, total decompressed size `0xC62BC`), which includes Boundless's autoload segment 5 (RAM `0x021FD080`, `0x24A74` bytes, stored at `arm9` offset `0x9ABC0..0xBF634`) and autoload segment 6 (RAM `0x01FF93A0`, `0x6C28` bytes, stored at `arm9` offset `0xBF634..0xC625C`).

---

## 1. Trainer Battle Pictures (`trainer(class_id)`, `trainer_back(class_id=0)`)

### Confirmed
- **Archives** (verified via NARC path pointer table at `arm9` `0x02099A20` and getter `0x02033CE4`):
  - **Front pictures**: `a/0/7/1` (NARC ID `71` / `0x47`), `2534` files: `316` animated trainer groups (`0..315`, 8 files each: `[still RGCN, sheet RGCN, RECN, RNAN, RCMN, RAMN, MCSS, RLCN]`), plus `6` trailing files (`2528..2533`: 4 `RLCN`, 2 `RGCN`).
  - **Back pictures**: `a/0/7/2` (NARC ID `72` / `0x48`), `284` files: `35` trainer groups (`0..34`, same 8-file layout), plus `4` trailing `RLCN` files (`280..283`).
- **Trainer class -> picture index** (verified by disassembling `0x02030740` and `0x02033CF0..0x02033D4E` in `arm9`):
  - **Front**: `u16` array of `512` entries at RAM `0x0221C418` (`arm9` `0xB9F58`), indexed by `class_id`. Returns `pic_id`, whose 8 files in `a/0/7/1` are `pic_id * 8 + 0..7`.
  - **Back**: `36`-entry table of `(u16 class_id, u16 back_pic_id)` at RAM `0x0221C850` (`arm9` `0xBA390`). If `class_id` is not in the table, `0x02030764` checks byte `+1` of the `512 x 4`-byte class metadata table at RAM `0x0221BC18` (`arm9` `0xB9758`) and falls back to `0` (if `1`) or `1` (otherwise).
  - **Nate's back picture**: `class_id = 0` maps to `a/0/7/2` group `0` (files `0..7`, `48x128` RGBA), confirmed visually in `extracted/pictures/trainers_back.png` and `trainers_leaders_players.png`.
- **Verification**:
  - Rendered and inspected `trainers_front.png`, `trainers_leaders_players.png`, `trainer_145_hugh_frames.png`, `trainer_119_marlon_frames.png`, and `trainers_back.png`.
  - Classes `145` (Hugh -> `p127`, 15 frames), `4` (School Kid M -> `p4`), `5` (School Kid F -> `p5`), `2` (Youngster -> `p2`), `3` (Lass -> `p3`), `58` (Janitor -> `p57`), `89` (Alder -> `p88`), `147..164` (Boss Trainers -> `p17, p18, p24, p25, p48, p49, p69, p70`), `112..119` (Unova Gym Leaders -> `p94..p101`), `199/200` (Pokestar Hero/Heroine -> `p157/p158` black placeholder squares; playable Nate/Rosa are classes `0` and `1`).
  - All `171` trainer classes tested (every class used in `extracted/data/trainers.json` plus `0, 1, 169, 194`) render with uniform frame dimensions per class and positive durations.

### Inferred / Caveats
- Three `a/0/7/1` groups (`94` Elesa, `131` Fantina, `156` Masked Man) have MCSS texture rectangles where `v + h > sheet.height` (`128`), causing `convert/animation.py`'s strict bounds check to raise `ValueError('MCSS texture bounds')`. `pictures.py` clips out-of-bounds MCSS crops to the sheet bounds; in `trainers_leaders_players.png` all three render cleanly, though hardware behavior on those specific out-of-bounds cells (clip vs wrap) was not tested on an emulator.
- The `6` trailing files in `a/0/7/1` (`2528..2533`) and `4` trailing `RLCN`s in `a/0/7/2` (`280..283`) are not referenced by `0x0221C418` or `0x0221C850`.

---

## 2. Box Icon Colours and Files (`icon(index)`)

### Confirmed
- **Archive**: `a/0/0/7` (`2876` members; `0` holds the 3 shared 16-color icon palettes).
- **Exact code and tables** (verified by disassembling `0x02020F9C` / `0x0202103C` in `arm9`, `0x021FD090` / `0x021FD0C0` / `0x021FD110` in autoload seg5, and checking `a/0/1/6` personal data):
  1. **`0 <= index < 650`**: `file = 8 + index * 2`, `palette = arm9[0x8C54C + index] & 15`.
  2. **`650 <= index < 709`** (vanilla forms & props):
     - If `index` is a form of base species `sp` (`685..699, 702..708`) with personal fields `sprite_offset = so` (`+0x1E`), `palette_forms = bool(flags & 0x80)` (`+0x21`):
       `file = 1378 + (so + form - 1) * 2`; `palette = arm9[0x8C54C + (sp if palette_forms else 686 + so + form)] & 15`.
     - Egg (`650`) -> `(1374, 0)`; Manaphy Egg / Pokestar props (`651..684, 700..701`) -> `(1376, 0)`.
  3. **`710 <= index <= 1085`** (Boundless Gen 6-9 base species):
     - `file = (index + 45) * 2` (from `0x021FD0EE`: `(index - 710 + 755) * 2`).
     - `palette = pal_710[index - 710] >> 14`, where `pal_710` is a `376`-entry `u16` array at RAM `0x02206922` (`arm9` `0xA4462`). (Lower 14 bits hold National Dex IDs.)
  4. **`1222 <= index <= 1546`** (forms):
     - Map `index` to `(species, form)` via `a/0/1/6` (`first_form`, `form_count`) and look up `(species, form)` in the `307`-entry `14`-byte struct table at RAM `0x02205498` (`arm9` `0xA2FD8`), struct `<5H...` = `(species, form, sprite_file, icon_file, icon_pal)`.
     - The `18` indices in `1222..1546` not in `0x02205498` (`1359..1374` Arceus forms 1..16, `1382` Blue-Striped Basculin, `1385` Zen Darmanitan) fall back via `0x02200EFC` / `0x02200F20` to `0x02020F9C` / `0x0202103C` (`(994, 0)`, `(1472, 0)`, `(1474, 0)`).
- **Verification**:
  - `icon(index)` agrees with all `650` base entries (`0..649`) and all `10` rows of `OWN` in `convert/battle.py` (`713, 716, 719, 721, 723, 725, 730, 733, 1309, 1323`).
  - All `1410` valid indices (`0..708`, `710..1085`, `1222..1546`) return a non-empty `RGCN` member in `a/0/0/7` and palette `0..2`.
  - Visually verified in `extracted/pictures/box_icons.png`.

### Inferred
- None for `icon(index)`; every branch and table comes directly from the ROM's own lookup functions (`0x021FD0C0`, `0x021FD110`, `0x02020F9C`, `0x0202103C`).

---

## 3. Item Icons from 639 On (`item(number)`)

### Confirmed
- **Archive**: `a/0/2/5` (`1689` files: `0..1686` are `RGCN`/`RLCN` icon/palette members; `1687` is `TML1`, `1688` is a `1547 x u16` table).
- **Exact code and tables** (verified by disassembling `0x02026680` -> `0x022120C4` -> `0x02211FC4` in `arm9` / seg5, identical to `0x020B3B04` / `0x020B3C04` in `arm9`):
  - `0 <= number <= 638` (except `534, 535`): `struct.unpack_from('<2H', arm9, 0x8CD50 + number * 4)`.
  - `number == 534` (Red Orb): `(1025, 1026)`; `number == 535` (Blue Orb): `(1027, 1028)`.
  - `639 <= number <= 1178`: `0x02211FC4` checks a sorted `211`-entry `u16` exclusion table of unused `"???"` item IDs at RAM `0x02213E6C` (`arm9` `0xB19AC`).
    - If `number` is in the exclusion table, it falls back to item `0` (`(1021, 1022)`).
    - Otherwise `idx = (number - 637) - count(x in excl if x < number)`, and `(picture_file, palette_file) = (0x401 + idx * 2, 0x401 + idx * 2 + 1)`.
- **Verification**:
  - Verified all `211` entries in `0x02213E6C` match the exact set of `"???"` items in `639..1178`.
  - Verified all `1179` items (`0..1178`) resolve to valid `RGCN` + `RLCN` pairs in `a/0/2/5` (`item(774) == (1299, 1300)` Rusted Sword, `item(1114) == (1667, 1668)` TM186).
  - Visually verified in `extracted/pictures/items_639_plus.png`.

### Inferred
- None for `item(number)`; `0x022120C4` / `0x02211FC4` is the exact game function called by `0x02026680`.
