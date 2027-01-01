# Black/White: what the ROM gives, what Black 2 already has, how much work it is

Research, 1 January 2027. No Black or White ROM is on this PC, so nothing here was run on one. **C** = confirmed by a source or by our Black 2 ROM, **G** = guess or estimate.
How to hold both games in one save: `../campaigns/README.md`.

**In short.** The formats are nearly the same; mostly folder numbers, text-bank numbers and lists change. The map *data* converts with little work. The work is the story commands, the scenes played one by one, and the new models.
One Black **or** White ROM is enough for nearly everything of both versions.

## 1. The converters

Same in both games (**C**): NARC, compression, models and textures (`nds.py`, `nitro.py`); text encryption [A]; zone header of 48 bytes, with area, matrix, script, text, music, encounter, event and camera fields where `aspertia.py` reads them [A]; map matrix, map pieces, tiles [A, D];
area record of 10 bytes [A]; people, signs, doors, triggers (36, 20, 20, 22 bytes) [A, D]; encounter tables of 232 bytes, one or four seasons [A]; trainers' teams of 8, 10, 16 or 18 bytes [A]. Script files: zone x 2, checked on all 615 zones of Black 2, and on Black's known script numbers [U].

| What | Black/White | Black 2 | Source |
|---|---|---|---|
| zones, matrices, map pieces, textures, area list | `a/0/1/2`, `0/0/9`, `0/0/8`, `0/1/4`, `0/1/3` | the same | C [A] |
| system text, story text | `a/0/0/2` (288 banks), `0/0/3` (472) | the same (495, 676) | C [A] |
| scripts | `a/0/5/7` (899 files) | `0/5/6` (1,289) | C [A, U] |
| people, signs, doors | `a/1/2/5` | `1/2/6` | C [A, D, U] |
| wild Pokemon | `a/1/2/6` (112 tables) | `1/2/7` (135) | C [A, U] |
| trainers, teams, their speech | `a/0/9/2`, `0/9/3` (616), `0/9/0` | `0/9/1`, `0/9/2` (814), `0/8/9` | C [U, A] |
| Pokemon, moves, level-up moves, evolutions | `a/0/1/6`, `0/2/1`, `0/1/8`, `0/1/9` | the same | C [U] |
| eggs' moves, trades | `a/1/2/3`, `1/6/5` | `1/2/4`, `1/6/3` | C [U] |
| people's pictures | `a/0/4/9` | `0/4/8` | C [D] |
| their list | `a/0/4/8` | `0/4/7` | G (one file, 28-byte rows fit its size) |
| props outside, inside | `a/2/2/5`, `2/2/6`: **not** there (packed data of another kind) | `2/2/5`, `2/2/6` | the place is open |
| props' textures | `a/1/7/6` (52), `1/7/7` (64) | `1/7/4`, `1/7/5` | G |
| trainers' fronts, backs | `a/0/7/2`, `0/7/3` | `0/7/1`, `0/7/2` | C [D] |
| effects of the field | `a/0/7/5` | `0/7/4` | C [D] |
| sound archive | `wb_sound_data.sdat` | `swan_sound_data.sdat` | C [A] |

Text banks differ too [U]: Pokemon 70 (90), moves 203 (403), items 54 (64), Abilities 182 (374), trainers 190 (382), classes 191 (383).

| Converter | Verdict |
|---|---|
| `nds.py`, `nitro.py` | unchanged |
| `aspertia.py` | its reading is right; needs other paths, a room list, and without Boundless's special cases (`castelia`, `driftveil`, `nimbasa`, TM table). Also: four tunes a zone, one per season; it takes only the first. Ground heights are found by their first numbers; Black/White's table is longer (1,314, not 1,285 [D]), so check |
| `gen5_data.py` | all but `parse_personal`, which wants 76 bytes; Black/White's record has 60: the same fields without the four last words (**C** [A]) |
| `data.py`, `battle.py` | banks, paths and checks are Boundless's. Only teams and wild tables are needed if the rules stay Boundless's (question 1) |
| `animation.py` | should work, the picture archive is alike (20 files a Pokemon); hardly needed, Boundless has them all |
| `sound.py` | other file name; same kind of archive. Its checked sequence numbers are Black 2's: compare names (**G**) |
| `commands.json` | 178 documented Black/White commands [B]: 166 have the same number and size here. Different: 0x06, 0x07, 0x18, 0x45, 0x86, 0x175, 0x1A0, 0x1A6, 0x1D7, 0x1F2, 0x3E8, 0x3F3; of these 0x06, 0x07, 0x18, 0x45 are probably just badly documented. The documents cover only part of the table: a complete Black/White list must be made from the ROM's own code |
| `shared` list of script numbers | another table: 46 rows, in the code [A] |
| `opening.py`, `title.py`, `options.py`, `card.py`, `call.py`, `shop.py`, `eggs.py`, `walk.py`, `overpass.py`, `medals.py` | tied to Black 2's files, overlays or Boundless's code: rewrite or leave out. Shops lie in Black/White's code (overlay 21), 26 of them [U] |

## 2. What Black 2 already has

- Black 2's zones 0 to 426 are Black/White's 427 zones under the same numbers (**C**: zone groups in Black's code [A] and Black's script numbers [U] fit). New ones start at 427.
- The outdoor pieces that could be compared keep number and name (0, 44, 67); rooms were renumbered, and dungeons too. So match **by the piece's inner name**, not its number. That a piece looks the same in both games is not proven; only a Black/White ROM can show it. Boundless changes 9 pieces of 1,065.
- **59** of the old zones are emptied: Route 10 (10), Victory Road (10), Relic Castle (23), N's Castle (11), five others.
- But 84 matrices that no zone uses are still there, with their rooms: five of N's Castle (with the four in use, all nine), Victory Road, Relic Castle, the cold storage, the museum's second floor. Useful for looking, before the ROM comes; people, doors and scripts are gone.
- `a/3/0/2` in Black 2 is Black/White's own Pokemon data (669 records) [P].

The remaster has **146** zones, 79 of them old ones.

| Place | Zones | Emptied | Rooms and pieces | Remade | Props | Remade | For Black/White |
|---|---|---|---|---|---|---|---|
| Nuvema Town | 8 | 0 | 8 | 0 | 36 | 12 | map there, models to make; people and story new |
| Route 1 | 2 | 0 | 5 | 1 | 8 | 2 | the same |
| Accumula Town | 9 | 0 | 6 | 3 | 50 | 33 | the same, rooms half done |
| Route 2 | 2 | 0 | 4 | 1 | 5 | 2 | the same |
| Striaton City | 10 | 0 | 10 | 3 | 64 | 38 | **changed**: the Gym is a restaurant in Black 2; Gym from the ROM |
| Dreamyard | 2 | 0 | 5 | 0 | 6 | 0 | **changed** (G): more overgrown in Black 2 |
| Route 3, Wellspring Cave | 6 | 0 | 17 | 7 | 36 | 24 | reusable |
| Nacrene City | 12 | 0 | 11 | 2 | 56 | 17 | **changed**: Lenora's Gym; Black 2 keeps copies for its flashback |
| Pinwheel Forest, Skyarrow Bridge | 7 | 0 | 25 | 0 | 11 | 2 | reusable, models to make |
| Castelia City | 34 | 0 | 36 | 29 | 87 | 69 | mostly done; **changed**: Gym |
| Route 4, Desert Resort | 6 | 0 | 21 | 21 | 36 | 36 | done; Route 4 **changed** (roadworks, G) |
| Nimbasa, Route 16, Route 5 | 41 | 2 | 70 | 52 | 84 | 77 | mostly done; **changed**: Gym |
| Driftveil, Route 6 | 17 | 0 | 25 | 23 | 73 | 72 | mostly done; **changed**: Gym; cold storage **new** |
| Chargestone to Opelucid | 65 | 1 | 101 | 11 | 154 | 78 | reusable; Mistralton, Icirrus, Opelucid **changed** (G how much) |
| Route 10, Victory Road | 25 | 20 | 6 | 1 | 12 | 11 | **new** |
| Pokemon League | 11 | 0 | 19 | 0 | 12 | 2 | changed in part (G) |
| N's Castle | 15 | 11 | 7 | 0 | 2 | 0 | **new** as a place; rooms are leftovers in Black 2 |
| East of Unova (after the story) | 53 | 2 | 119 | 5 | 110 | 27 | later |

"Props" are different models placed there. Gyms: Black 2's are other rooms or rebuilt; take every Gym from the Black/White ROM.

## 3. One ROM, two versions

Black and White are built from one source [W]. Of 247 files only **5** differ: `a/0/2/6`, `a/0/8/6`, `a/1/2/6` (wild Pokemon, 382 bytes), `a/1/7/8` (where they live, 296 bytes), `a/2/3/1`. In the code 71 small functions differ.

- **One ROM holds for both**: all scripts, texts, maps (Black City and White Forest too), trainers, models, music, both dragons. Scripts ask for the version: 21 Black, 20 White [W].
- **Only in the other ROM**: its wild tables and habitat pages, its title screen (G), its value of each constant in the code. The wild tables could be made from public lists, but not exactly; with the second ROM they are exact.
- Some trainers fight a Rotation Battle in one version and a Triple Battle in the other (Charles, Elina) [S]; their data is in both ROMs.

## 4. Systems

| System | In the remaster | Needed for the main story |
|---|---|---|
| Triple, Rotation Battles | no (single and double only) | probably not (G): no source says any is forced; the listed ones are side trainers [S]. As plain double battles at first |
| C-Gear | no | Fennel gives it in a scene; the scene is needed, the device is not (G) |
| Entralink | no | no (G) |
| Musical | the building, not the show | a scene with Bianca and a Prop Case at most; no show (G) |
| Battle Subway | the station, not the fights | no (G) |
| N: speech in Accumula, Ferris wheel, Dragonspiral Tower, castle, flight | no | **yes**; each is a scene of its own, N's Castle the largest |
| Catching the dragon before N | no | **yes** [S] |
| Cheren and Bianca, both starters by yours | as Hugh's | yes |
| The three Striaton leaders, by your starter | no | **yes** (Lillipup 12 and a monkey 14 [S]) |
| Seasons, calls on the Xtransceiver, double battles, Surf, the title | yes | yes, other calls |

## 5. Size

| | Zones | Map pieces | Scripts | Commands |
|---|---|---|---|---|
| Done for Black 2 (zones) | 146 | 208 | 989 | 30,664 |
| Black 2, all zones | 615 | 1,065 | 2,931 | 75,920 (and 18,258 in shared files) |
| Black/White, all | 427 (C) | 649 (C) | about 2,000 (G) | about 68,000 with shared files (G, from the archive's 447,336 bytes at Black 2's 6.5 a command) |
| Black/White, story to the credits | about 330 (G) | about 450 (G) | | about 45,000 (G) |
| First slice | 33 | 38, shared rooms counted twice | 183 in Black 2's version | about 5,200 in Black 2's version; 5,000 to 8,000 (G) |

So the whole first story is roughly 1.5 times what has been done for Black 2 so far, less the towns already modelled. Of the 131 kinds of commands in Black 2's version of the slice, at most 30 have no case in `Story.cpp`, many of them plain waiting or Black 2's own; expect 10 to 30 new ones.

**First slice: Nuvema Town to the Trio Badge**: zones 389-405, 317-320, 6-15, 152-153. No wall in the way: no Surf, no cave, wild Pokemon on two routes and in the Dreamyard, one Gym. In order:
1. A game table (paths, banks, room list) for the converters; the 33 zones walkable in the ROM's own models.
2. The complete command list, then the scenes: the gift box, the fight in the bedroom, Juniper, Accumula's speech, N, Striaton, the monkey, the Gym, then Fennel and Team Plasma.
3. New models: about 30 rooms and pieces and some 80 props are not remade (counts per place, shared ones counted twice).

No walkthrough could be opened, so the order of scenes in Striaton is from memory; the scripts will say.

## Questions for the user

1. **Whose rules: plain Black/White or Boundless?** Recommended: Boundless's Pokemon, moves, Fairy type and Abilities in both games; otherwise teams cannot be carried over.
2. **Which wild Pokemon and trainers?** Recommended: the original places, species and teams of Black/White. Boundless has none for this story, and only Unova's 156 appear, as then.
3. **How hard?** Recommended: the ROM's levels as Normal, and a harder choice later made by rule (levels and full movesets), not by hand.
4. **Which ROM first?** Recommended: your own dump of either, English (codes IRBO Black, IRAO White); the other one later for its wild tables.

## Sources

- [A] github.com/Project-Holon/aletheia (Black's decompilation): `docs/ASSETS.md`, `src/game/arm9/zonedata.c`, `tr_tool.c`, `poke_personal_types.h`, `src/game/ov010/eventdata_system.c`, `field_encount_st.c`, `script_sys.c`. [W] its `docs/WHITE.md`, `src/game/version.h`.
- [P] github.com/fuddlesworth/pokebw2: `docs/data.md`, `generated/zones.txt`. [B] github.com/PlatinumMaster/BeaterScript: `BW.yml`, `B2W2.yml`.
- [D] ds-pokemon-hacking.github.io, Generation V: maps, zone entities, sprite locations. [U] Universal Pokemon Randomizer ZX, `gen5_offsets.ini` (also has checksums of the files, to test a dump). [S] serebii.net/blackwhite: `versionbattle`, `gyms`, `plasma`.
- Could not be read: Bulbapedia, StrategyWiki, Project Pokemon, walkthroughs. PKHeX and pk3DS were not looked at.
- Own counts: `probe.py` (sizes, scripts, compared with Boundless), `probe_old.py` (leftover rooms), `probe_slice.py` (the table above), all read only, run on the plain Black 2 ROM. `probe.py` knows Black/White's paths already, so it is the first thing to run on a new dump; not tested on one.
