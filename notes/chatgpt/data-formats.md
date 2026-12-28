# Black 2 · NARC member layouts

**CONFIRMED** All six paths match the [archive index](https://github.com/fuddlesworth/pokebw2/blob/main/docs/data.md). Each heading cites the unpacker and repacker for every row below it. Offsets are hex from member start, sizes are decimal bytes. Unsigned little-endian unless signed explicitly. Lists of equal-width fields follow disk order. Bit 0 is least significant.

## a/0/1/6 · Personal · 76 bytes

**CONFIRMED** [species_data.py](https://github.com/fuddlesworth/pokebw2/blob/main/tools/data/species_data.py)

|Offset|Bytes|Meaning|
|---|---|---|
|00|6×1|HP, Attack, Defense, Speed, Sp. Attack, Sp. Defense|
|06|2×1|Primary and secondary type IDs|
|08|2×1|Catch rate, evolution stage|
|0A|2|EV yields in stat order, 2 bits each. Bit 12 underground. Writer expects bits 13–15 clear|
|0C|3×2|Common, rare, very rare held item IDs|
|12|4×1|Gender ratio, hatch value, friendship, growth table ID|
|16|2×1|Egg groups|
|18|3×1|Ability 1, ability 2, hidden ability|
|1B|1|Flee value|
|1C|2×2|First alternate personal index, sprite offset|
|20|1|Form count|
|21|1|Color bits 0–5, asymmetric bit 6, palette forms bit 7|
|22|3×2|Base EXP, height, weight|
|28|4×4|Machine compatibility words, low word first|
|38|5×4|Tutor masks, type tutor then four shops in table order|

## a/0/1/8 · Level-up · 4(n+1) bytes

**CONFIRMED** [species_data.py](https://github.com/fuddlesworth/pokebw2/blob/main/tools/data/species_data.py)

|Offset|Bytes|Meaning|
|---|---|---|
|4i|2|Move ID for row i, starting at 0|
|4i+2|2|Level|
|4n|4|Terminator FF FF FF FF, including when n=0|

## a/0/2/1 · Move · 36 bytes

**CONFIRMED** [move_data.py](https://github.com/fuddlesworth/pokebw2/blob/main/tools/data/move_data.py)

|Offset|Bytes|Meaning|
|---|---|---|
|00|6×1|Type, quality, category, power, accuracy, PP|
|06|1|Signed priority|
|07|1|Min hits low nibble, max high|
|08|2|Condition ID|
|0A|6×1|Condition chance, duration mode, min turns, max turns, critical stage, flinch chance|
|10|2|Battle effect ID|
|12|2×1|Signed drain and signed healing values|
|14|1|Target|
|15|3×1|Stat selectors|
|18|3×1|Signed stage deltas|
|1B|3×1|Chances, paired by index with selectors and deltas|
|1E|2|Marker 53 53|
|20|4|Move flags|

## a/0/9/1 · Trainer · 20 bytes

**CONFIRMED** [trainer_data.py](https://github.com/fuddlesworth/pokebw2/blob/main/tools/data/trainer_data.py)

|Offset|Bytes|Meaning|
|---|---|---|
|00|1|Team format. Bit 0 explicit moves, bit 1 held items|
|01|3×1|Class, battle style, party count|
|04|4×2|Trainer bag item IDs|
|0C|4|AI flags|
|10|2×1|Heals (0/1), money parameter|
|12|2|Reward item ID|

## a/0/9/2 · Team · offsets per slot

**CONFIRMED** [trainer_data.py](https://github.com/fuddlesworth/pokebw2/blob/main/tools/data/trainer_data.py) — Match trainer by member index. Format 0/1/2/3 gives stride 8/16/10/18 respectively. Length = count × stride. Party bytes alone are ambiguous.

|Offset|Bytes|Meaning|
|---|---|---|
|00|1|Difficulty|
|01|1|Gender low nibble, ability high|
|02|2×1|Level, zero padding|
|04|2×2|Species, form|
|08|2|Held item only if bit 1 set|
|08 or 0A|4×2|Moves only if bit 0 set, start at 0A when item present|

## a/1/2/7 · Wild · offsets per season

**CONFIRMED** [encounter_data.py](https://github.com/fuddlesworth/pokebw2/blob/main/tools/data/encounter_data.py) — One 0xE8 block all year or four (0x3A0 total) in spring, summer, autumn, winter order. Each slot at +0 has u16 species bits 0–10 and form bits 11–15, then minimum and maximum levels at +2 and +3 (one byte each).

|Offset|Bytes|Meaning|
|---|---|---|
|00|7×1|Rates in group order below|
|07|1|Flags|
|08|12×4|Grass|
|38|12×4|Dark grass|
|68|12×4|Shaking grass|
|98|5×4|Surf|
|AC|5×4|Rippling surf|
|C0|5×4|Fishing|
|D4|5×4|Rippling fishing|

## Unconfirmed

- **GUESS** Boundless may extend species, forms, Fairy IDs, moves, effects, flags and compatibility tables. Vanilla wild slots fit only 11 species bits. No evidence here for a replacement encoding.
- **GUESS** Hack-specific lengths, marker changes, encounter flag meanings and difficulty-to-IV conversions remain unverified. Preserve raw values.
