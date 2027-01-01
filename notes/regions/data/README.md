# Every region in this style: sources, formats, one engine, order, size

Research, 1 January 2027. **C** = confirmed (by a source or by a ROM on this PC), **G** = guess, estimate or from memory.
Only Boundless Black 2, Black 2 and SoulSilver are here; everything about other games comes from public code and documents.
Black/White: `../../black-white/data/README.md`. Two games in one save: `../../black-white/campaigns/README.md`.

**In short**
- Johto is the next region. SoulSilver was read today with `nds.py` and `nitro.py` **unchanged**: all 1,238 land and building models, all people, all 540 zones (section 7).
- Kanto: HeartGold/SoulSilver's maps carry the outside and most houses. About 80 rooms of Red's story are missing there and have to be built after FireRed.
- One interpreter is enough. The converters should translate other games' scripts into **the commands `Story.cpp` already runs**, not add an interpreter per game.
- From Kalos on nothing is converted into a finished look. The 3D games give the plan (where one can walk, who stands where, what is said); every map and every person is made by us.
- Galar and Paldea one to one are not realistic. Smaller maps of our own after them are.

## 1. Said by the user (1 January 2027)
Kanto: story from FireRed/LeafGreen, mainly from HeartGold/SoulSilver. Johto: HeartGold/SoulSilver. Hoenn: the three first games, then the continuation of Omega Ruby/Alpha Sapphire. Sinnoh: Platinum. From Kalos on "tricky with the 3D aspect" (section 4).
Everywhere Boundless's rules, items, menus and mechanics, and every Pokemon in every region, except Legendaries: those only in their own (section 5).

## 2. Sources
| Region | Source | Public code | Formats, and who reads them |
|---|---|---|---|
| Johto | HeartGold/SoulSilver | pret/pokeheartgold [H]: unfinished, but the data structures, all 853 script commands and the zone names are there (C) | DS: NARC, BMD0, BTX0, SDAT: ours |
| Kanto | the same, and FireRed/LeafGreen | pret/pokefirered [F]: builds the whole game; 425 maps as JSON (C) | GBA tile maps, scripts as text |
| Hoenn | Emerald, Ruby, Sapphire | pret/pokeemerald [E] 518 maps, pret/pokeruby [R] 394 maps; both build the whole game (C) | the same |
| Hoenn, Delta Episode | Omega Ruby/Alpha Sapphire | two unfinished decompilations, one at about 42 % of the game's own code [O]; CTRMap-F5 [T] reads zones, collision, texts and scripts of all 536 zones (C, by its own account) | 3DS: GARC, BCH models, Pawn scripts |
| Sinnoh | Platinum | pret/pokeplatinum [P]: nearly all C code (4 assembly files left), data as JSON and text; still calls itself unfinished (C) | DS, like Johto |
| Unova | done / Black/White | see `black-white/data` | ours |
| Kalos | X/Y | none found; pk3DS for tables, CTRMap for maps and their geometry, SPICA for models (C) | 3DS |
| Alola | Ultra Sun/Ultra Moon | Solstice, an unfinished decompilation [S]; pk3DS; **CTRMap-F5 refuses these games** (C) | 3DS, another map format |
| Galar | Sword/Shield | no decompilation found; pkNX for tables; swsh-pawn-decomp for scripts; Switch-Toolbox for models (C that they exist, not tried) | Switch |
| Paldea | Scarlet/Violet | pkNX "only for dumping data"; gftool for models and scenes (C that they exist) | Switch, another format again |
| Orre | Colosseum, XD | TeamOrre/xd-decomp: 13.4 % of the code matches; colosseum-decomp: "early setup" (C). GoD Tool edits trainers, scripts, texts | GameCube: FSYS archives, own scripts |

Music: DS archives go through `sound.py` with a new name (`gs_sound_data.sdat`, C that it is there, sound itself not tried). GBA music is MIDI in the decompilations (530 files in Emerald, 347 in FireRed, C) and needs the instruments too. 3DS, Switch and GameCube music need other tools (G).
No tool above was run today, and no dump but the DS ones was seen.

### Our converters for Generation 4 (HeartGold/SoulSilver C by test, Platinum G from its code)
| Converter | HeartGold/SoulSilver | Platinum |
|---|---|---|
| `nds.py` files, NARC, code | unchanged | should be unchanged |
| `nds.py` `text` | new: another cipher (two lines of code, [H] `msgdata.c`) and the games' own letter table | the same new one |
| `nitro.py` models, textures | **unchanged, 1,238 of 1,238 models** | should be unchanged (669 map models, 593 props) |
| `aspertia.py` | ideas only: other headers (24 bytes, in the code), matrices, map pieces, events, heights | like SoulSilver's with small differences (map piece without the extra block, G) |
| heights | new: BDHC, plates with slopes; documented, not tried | the same |
| `gen5_data.py` | not usable, other sizes. Little is needed: only teams and wild tables, since rules are Boundless's | the same |
| `animation.py`, `battle.py` | not needed: Boundless has the Pokemon. Trainers' battle pictures are of another, scrambled kind (G) | the same |
| people's pictures | BTX0, read unchanged: 832 sprite files, 8,253 pictures, most 32 x 32 | the same kind (G) |

### GBA maps as input
A GBA map is a grid of numbers, no model. Each square has 10 bits for a picture of 16 x 16, 2 for collision, 4 for a level (C, [E] `global.fieldmap.h`). So:
- Simpler than DS: where one can walk, water, grass, ledges, doors, signs, people and scripts are all in readable files. No height problem: levels are whole steps.
- Harder than DS: **there is no building, only squares.** Emerald draws its world with 16,986 such squares in 88 sets, FireRed with 10,903 in 68 (C). A rule per square gives land, water, trees, fences and floors; every house, rock face and piece of furniture must be found as a group of squares and given a model of ours.
- That suits this project: its land is already made by rules per material and its houses are our own models. New is a "group of squares -> model" list per tile set. Scale is the same: one square, one tile.
- Look: GBA towns are flat. Height steps, land past the edges and lighting have to be invented.

## 3. The first four regions
### Kanto from two games

HeartGold/SoulSilver has **199 Kanto zones** (Routes 26 to 28, Tohjo Falls and the League included), three years after Red's story. By zone names of both decompilations (C; that rooms are missing is C, how close the rest is, is G):

| | In HeartGold/SoulSilver | To add after FireRed (its number of maps) |
|---|---|---|
| Towns, routes | all, newer layout | Cinnabar before the eruption; Route 23 (2) |
| Lavender | Radio Tower | Pokemon Tower (7) |
| Celadon | Game Corner, store, flats | Rocket Hideout (5) |
| Saffron | Silph Co.'s lobby and one room | Silph Co. (12 with the lift) |
| Vermilion | harbour, S.S. Aqua | S.S. Anne (26) |
| Fuchsia | Pal Park | Safari Zone (9) |
| Cinnabar | Poke Center only; Gym in the Seafoam Islands | Mansion (4), Gym, laboratory, shop (6) |
| Mt. Moon | one floor and the square | two floors below (2) |
| others | Viridian Forest, Rock Tunnel, Power Plant (broken and repaired), Seafoam, Cerulean Cave, Victory Road: there | museum's upper floor, the other underground path, two League rooms |
| Sevii Islands | nothing | 164 maps with their caves, towers and event islands: **leave out at first** |

Method (recommended):
1. **Maps**: HeartGold/SoulSilver's. Missing rooms: FireRed's grid as the ground plan, in the same style.
2. **Two times of the same zone.** The engine can already swap a piece of map after an event (`only` in scenes.json). Red's time uses the FireRed changes; coming from Johto, the same zones in their later state.
3. **Story, people, trainers**: FireRed's scripts through the translator. Their positions fit FireRed's map, not ours. Every scene needs its places moved: by door, sign and counter where both games have the same, by hand otherwise. This, not the commands, is the real work.
4. **Leaders and levels**: FireRed's (Koga and Giovanni have Gyms; in HeartGold/SoulSilver Janine and Blue do).
5. Two games, two journeys: number them as two games (section 6), sharing models.

### Johto
As it is. New for the engine: Pokemon that follow (about 1,500 of the 66,209 commands only steer them; can be left out at first), calls by phone, day, morning and night tables, berries and Apricorns, the Safari Zone. Pokeathlon, Battle Frontier, radio games: leave out.

### Hoenn and the Delta Episode
- Emerald's maps and scripts as the base (468 script files). Ruby/Sapphire differ in the villain team, the dragon at the end, the Champion, some Gym and Mossdeep scenes (G); Ruby's repository has both. Handle it like Black 2/White 2: the version is a number that the scripts ask.
- Contradiction to settle: in Ruby/Sapphire and the remakes **Steven** is Champion, in Emerald Wallace; the Delta Episode needs Steven. See question 2.
- **The Delta Episode is small**: Littleroot, Petalburg, Rustboro, Granite Cave, Mossdeep's Space Center, Meteor Falls, then Sky Pillar and space [D] (the last two G here). All but space are in the GBA Hoenn. New: Zinnia and some others as sprites, the space scene, Mega Evolution (the remaster has no Mega Stones yet), Rayquaza and Deoxys, a fight against five at once (as a double battle).
- It should be **staged by hand** in our own commands, from the texts of the user's own Omega Ruby or Alpha Sapphire. 3DS scripts need not run for it; CTRMap-F5 lists which calls each one makes. Sky Pillar and Meteor Falls in the GBA shape.

### Sinnoh
The user is right: Platinum is enough. Platinum has the whole Diamond/Pearl story and adds the Distortion World, more of Cyrus, Looker, the Battle Frontier; the third to fifth Gyms are in another order, and three Gyms and Galactic's buildings are rebuilt [L]. Only in Diamond/Pearl: the ending at Spear Pillar with one dragon, old teams, plainer clothes. Nothing there is worth a second conversion. pret/pokediamond stays useful only to look things up.
One hard place: the Distortion World, with walkable walls and a turning camera. Make it a scene of its own, as N's Castle.

## 4. From Kalos on
What is different: models instead of sprites for everybody; movement without tiles from Alola on (one source only, G); cameras that turn; scripts in Pawn, a real programming language (functions, arrays) whose work is done by calls into the game: 30,426 calls in Omega Ruby/Alpha Sapphire alone, 801 kinds named (C [T]).
What helps: Omega Ruby/Alpha Sapphire maps still carry a grid of walkable tiles (width, height, one number a tile) next to model and collision (C [G6]). X/Y are of the same kind (G, likely: the same editor opens both).

### Maps: the options
| | Way | Result | Work |
|---|---|---|---|
| A | Import the game's models, shrink the textures to pixels | Fast, but it looks like the smooth models that the user rejected. Buildings have their fine detail in textures. Also the game's own art, not ours | small |
| B | **Plan from the game, models from us**: read the walkable grid or sample the collision from above, one tile a metre; take heights, doors, people, signs, props' places; then build with `kit.py` and the land rules, as all of Unova now | fits the look; what is done today, with another reader in front | large |
| C | **Maps of our own after the original**: the same places in the same order, 1/3 to 1/10 of the ground, drawn as a tile grid by us, the original only to look at | fits the look and walking on tiles; no longer exact | large, but it can be limited |
| D | Render the 3D scene from our camera into flat pictures | parallax, light, seasons and depth do not work | no |

Recommended: **B for Kalos**; B for Alola's towns and rooms, C for its open routes; **C for Galar** (towns, routes; Wild Area as four or five connected zones); **C for Paldea**, no other way.
Lumiose needs C in any case: a round city with a camera at street level (G).
First step for Kalos, once there is a dump: one small town and one route, from grid to walkable plain boxes, before any model.

### People
Needed for each: 4 directions with 3 steps, 32 x 32, plus run/ride/surf for avatars, and a battle picture.
- **Reuse**: Boundless holds 3,966 files of people's pictures, Generation 4 another 832. Passers-by, workers, Nurse, clerk, many trainer kinds can stand in for Kalos to Paldea at once. By eye perhaps 60 to 70 % of the people of a town (G).
- **Draw new**: named people and the region's own trainer kinds: about 60 to 120 for each region (G).
- How: our own way from `hoenn.py` (a new head and colours on a body that already walks), with a drawn battle picture of about 96 x 96. The 3D model is only to look at. Turning 3D renders into pixels automatically gives mud at 32 pixels; good as an underlay, not as the result.
- Fan sprites exist for many (Pokemon overworlds of Generations 6 to 9, some trainers), each pack with its own terms; the XY sprite project asked for a credits page and no paid games [K]. Ask the artist before one is used, and keep a list of names. Do not build a region on them.

### Pokemon: nearly solved
- **Battle pictures: nothing to make.** All 1,025 species have pictures in Boundless's ROM; 333 of them have moving strips of Boundless's own (C, counted in `a/0/0/4`: 1,436 sets). The remaster has converted 639, counted with forms, because only those are met so far.
- **Data: nothing to make.** `battle.json` has 1,547 records, 920 moves, 414 Abilities. Mega Evolution, Dynamax, Z-Moves and Terastal as systems are another matter: leave all but Mega out, and that only for Hoenn and Kalos.
- **In the field**: SoulSilver has walking pictures for 493 species (G, from its feature of followers). Boundless has a small icon for all (2,876 files), which the grotto figure already uses. For standing figures that is enough; walking ones for 500 species would be a project of its own.
- Warning: **Boundless's numbers are not the National Dex's from 650 on** (Chespin, 650, is 809 there). Convert by name, never by number.

## 5. Every Pokemon in every region, Legendaries only at home
### How Boundless does it in Unova (C, counted from its tables and scripts)

| | |
|---|---|
| Wild tables | 7,792 places; 670 of the 1,025 species are met wild |
| By generation, 1 to 9 | 99, 63, 90, 61, 118, 45, 49, 65, 80 wild |
| A family (all that evolve into each other) | 448 without a Legendary: **428 are wild**, about 300 of them in the first form |
| The other 20 | 19 are first partners and sit in the Hidden Grottos (65 kinds there); for Perrserker no source was found (its Meowth is a form, not traced) |
| One table of grass | 12 places, 11.2 different Pokemon on average, 144 of 197 with 12 different ones: **wide and thin** |
| How often one species comes | 195 in one table only, 121 in two, 84 in three, the most in 34 |
| Strength by level | sum of base stats about 307 up to level 19, 364 in the 20s, 413 in the 30s, 467 in the 40s, 490 above |
| Lists used | grass 12, dark grass 12, rustling grass 12, water 5, rippling water 5, fishing 5, rippling fishing 5 |

So "every Pokemon" means: **one wild place for a form of every family**, the rest by evolving or breeding. Not 1,025 species in the grass.

### Method for a region with old tables
1. **Who must be there**: the 448 ordinary families by Boundless's own data, each with the youngest form that suits a wild place. First partners may go to grottos or a gift.
2. **Room**: Johto has 68 places with grass or cave tables, Kanto 43 (C). With 12 places each that is 816 and 516; two places for each family need about 900. So use the three times of day Generation 4 already has (2,448 and 1,548), plus water, rods and a rare list for rustling grass. The remaster's tables already hold four lists for the seasons; time of day can use that slot, with a mark which of the two it means. Hoenn has no such times: give it the same.
3. **The original stays the character of the place**: its own Pokemon keep at least half of the chance (the 20, 20 and one or two of the 10 % places), and nobody of the original list is dropped. The newcomers share the rest.
4. **Where a newcomer lives**: learn it from Boundless. Mark each table by what it is (meadow, wood, cave, water, sea, snow, desert, town, ruin), take the kinds where Boundless puts the family, and score each free place: habitat first, then a type that suits, then how near its strength is to the line above, minus a price for the same type again in that place.
5. **Choose**: families with the fewest suitable places first, each to its best place; a second round for the second place. The same seed gives the same result. A short list by hand overrules it.
6. **Levels** come from the original place, adjusted by Boundless's level rules; a form above its evolving level only where the level allows it.
7. **Tests that stop the converter**: each of the 448 families has a source; at least 80 % before the sixth badge; none only behind the credits; no Legendary from elsewhere; each chance adds up to 100; no table with the same species more than three times. Print what lies outside the strength line.
8. Orre has hardly any grass: it would need hunting places of our own, as XD's PokeSpots.

Regional forms count as belonging to their family; put the form of the region there first (Alolan in Alola), others as rare ones.

### Legendaries: the conflict in Unova today (report only, nothing was changed)
Counted from wild tables, grottos and all story scripts. National numbers; in brackets the zone, `L` level. Zones from 615 on are Boundless's own additions.
**83 Legendaries and Mythicals of other regions are in Boundless's Unova.** None is in a Hidden Grotto. Two are in wild tables; three are gifts or joined ones; 78 are fought where they stand.

| Home | Count | Number (zone) |
|---|---|---|
| Kanto | 5 of 5 | 144 (232, 1241), 145 (195, 1221), 146 (461, 1222), 150 (325), 151 (636) |
| Johto | 6 of 6 | 243 (1034), 244 (1036), 245 (1168), 249 (1253), 250 (1216), 251 (156) |
| Hoenn | 10 of 10 | 377 (611), 378 (612), 379 (613), 380 and 381 (152), 382 (248), 383 (507), 384 (1248), 385 (342), 386 (1246) |
| Sinnoh | 12 of 14 | 480 (16), 481 (342), 482 (475), 483 (532), 484 (516), 485 (534, 540), 486 (509), 487 (631), 488 (263), 491 (513), 492 (616), 493 (1244); not found: 489, 490 |
| Hisui, so Sinnoh | 1 | 905 (374) |
| Kalos | 6 of 6 | 716 (1120), 717 (1053), 718 (1050, 1182), 719 (593), 720 (504), 721 (1093) |
| Alola, with Ultra Beasts | 15 of 27 | **wild: 772 (238, grass and rustling, L78-80), 808 (456 and 457, L13-15)**; gifts: 789 (396, L5), 803 (232, L40); 785 (178), 786 (385), 787 (376), 788 (247), 794 (630), 795 (629), 797 (628), 798 (627), 801 (561), 802 (633), 807 (154) |
| | | 773, 790, 791, 792, 804, 809 by evolving; not found: 793, 796, 799, 800, 805, 806 |
| Galar | 10 of 11 | gift: 891 (440, L10); 888 (614), 889 (335), 890 (635), 893 (155), 894 (197), 895 (208), 896 (203), 897 (338), 898 (255); 892 by evolving |
| Paldea | 18 of 18 | 1001 (346), 1002 (620), 1003 (158), 1004 (458), 1007 (1220), 1008 (1245), 1009 (1053), 1010 (1178), 1014 (1227), 1015 (1120), 1016 (1129), 1017 (588), 1020 (1046), 1021 (1079), 1022 (1055), 1023 (1040), 1024 (624), 1025 (1124) |

- Most stand at level 75 to 100; the exceptions are the gifts and the two wild ones.
- In zones the remaster has today: 383 (507), 720 (504), 888 (614), 891 (440), 1003 (158), and 808 wild in Virbank Complex (456, 457). Unova's own 13 are all there too.
- Not traced: eleven commands that take the species from a variable, trades, and files with commands we cannot read (147 places). A few more could hide there. Whether each fight can really be reached was not checked.
- Those that the originals gave only by events (Mew, Celebi, Jirachi and others) need a scene of their own at home.
- 808/809 come from no region's main game: Kanto is the least odd home (G).

How to apply the rule later: a list `species -> home` in the shared rule book; the converters refuse a wild place away from home; in Unova a person or fight whose species is not at home is left out **as soon as its own region is playable**. What was caught before stays caught. Until then leaving them in Unova is the only way to have them (question 3).

## 6. One engine
### What the code does today (read, not changed)

- `aspertia.py` (not a `story.py`) writes `story.json`: the ROM's script files as bytes, the command list (739 names with their argument forms), shared script numbers, texts, names. `FRunner::Step` reads the bytes and has about 245 cases.
- Zones, script files, people's pictures, flags and variables are bare numbers of the ROM, in data, asset names and C++. 27 lines compare `Zone` with a fixed number.
- `FStory::Game` (22, 23) exists since today and is in save version 14; files still come from one fixed folder.

### Recommended: one script language, and it is the one we have
Translate at conversion time **into Generation 5's commands**, the bytes `Story.cpp` runs. No new interpreter, no new text form, no second save state. Why it fits:
- Generation 3 and 4 scripts are built the same way: compare a variable, jump if (0 less, 1 equal, 2 greater, 3 less or equal, 4 greater or equal, 5 not). `Story.cpp` has the same pair with the **same numbers** (0x19/0x1A and 0x1F; `Compare`), the same calls and returns, variables from 0x4000 and passing ones from 0x8000 (C).
- A script file is laid out alike in Generations 4 and 5, and walks use the same first 24 codes (face, then five speeds in four directions, C).
- SoulSilver's 20 commonest commands are 76 % of all 66,209; 50 are 90 %, 100 are 95 % (C). Of those 50 nearly all have a counterpart; missing are the following Pokemon and the kinds of signs (read by name, G).

| From | Translator |
|---|---|
| Generation 4 | table: command -> our command and order of arguments; jumps worked out again, as lengths change |
| Generation 3 | the decompilation's script text -> the same table; `trainerbattle` and `msgbox` become several commands |
| Black/White | 166 of 178 known commands need nothing |
| Generation 6 on | **no translator**. Pawn is a whole language. Use its list of calls as a guide and write the scenes in our commands |
| Orre | the same: by hand |

New commands that no ROM has get numbers from **4000** on (the ROM's end below 1000, places' own use 1000 to 2999). What is not known becomes "left out: name" in the log, as today, and the converter prints how many per zone.
Needed for Kanto, Delta and Generation 6 on: a small **assembler**: a text file with our command names -> the same bytes. About a page of Python; `commands.json` is its whole dictionary.

Considered and not taken: one interpreter a game (five runners, each with doors, walking off, waiting: the 560 lines of `Story.cpp` five times); a new neutral language (all of Unova would have to be converted and tested again for nothing).

### One rule book
Pokemon, moves, items, Abilities, types, growth, battle words: only Boundless's `battle.json`. Each game's converter brings teams, wild tables, shops and gifts, translated **by name**, and stops at a name it does not find. Items that exist only elsewhere (Apricorns, Key Items, Mega Stones) get new numbers at the end, in one list for all games.

### Numbers that never clash
| | Rule |
|---|---|
| Games | the ROMs' own version numbers have gaps and do not cover Galar on. Own list, kept for good: block 0 Black 2/White 2, 1 Black/White, 2 Johto, 3 Kanto (Red's time), 4 Hoenn, 5 Sinnoh, 6 Kalos, 7 Alola, 8 Galar, 9 Paldea, 10 Orre |
| Zones, script files, texts, trainers, people, music | **number = block x 100,000 + the game's own**. Unova keeps all its numbers |
| Map models, textures | a prefix for each ROM, not for each game: `bw_`, `hg_`, `pt_`, `e_`. Kanto and Johto share `hg_` |
| Flags, variables | **no change.** Scripts have 16 bits for them, and only one journey runs at a time; each has its own `FStory` |
| What counts everywhere | name, Dex, "Champion of", what may travel: a small record of the player, outside any journey |
| Pokemon, moves, items | Boundless's, no blocks |

This differs from the campaigns note, which proposes 10,000 for Black/White zones and 4,000 for people. That works for one more game only: people from 8,192 on count as "not a person" (`Story.cpp:246`) and pictures 9001 to 9100+ are ours. With blocks the test must look at the number without its block.
Scripts hold 16-bit numbers, so the block is added when the runner **uses** one (`Move`, `Find`, `Appear`, battles, music), by one helper, `Mine(n) = Block*100000 + n`.

### What should change now, so that Unova does not block the rest
In this order; each is small and leaves the game as it is. None of it was done.
1. **Blocks instead of 10,000/4,000**, decided before the first Black/White file is written. Costs nothing today.
2. **`ReadGame(Game)`**: load the files of one game from its own folder (step 3 of the campaigns note, `RemasterGame.cpp`, `BeginPlay`). Everything else depends on it.
3. **`game.json` for each game**, for what is a number in C++ now: start zone and place (427, 428), hero's pictures, flag of the running shoes, badges, Hugh's name for 0x290, tunes of bicycle and surfing, regional Dex, town map, arenas. New code must not add another `Zone == 445`.
4. **Special cases by file** (`Goals`, `OwnFrom`, file 890) only in block 0. One `if`.
5. **Wild tables by period** with a mark: year, season or time of day.
6. Split `aspertia.py` when the first other game comes, not before: what only Boundless has (Castelia, Driftveil, Nimbasa) apart from what writes `scenes.json`. The real contract is **the form of `scenes.json` and `story.json`**; write that down in one page now. A new game needs only to write these two and `glb` files.
7. Trainers, places and wild tables out of `battle.json` into a file of each game (the campaigns note says the same).

## 7. The experiment: SoulSilver, read only
`python -X utf8 -B soulsilver_probe.py ROM` (13 seconds; with `zones` a line for each zone). It imports `convert/nds.py` and `nitro.py`, writes nothing, stops where the ROM does not fit the layouts.

| | Johto | Kanto | all |
|---|---|---|---|
| Zones | 341 | 199 | 540 |
| Map pieces in use (12 are in both) | 412 | 246 | 646 of 676 |
| Kinds of props placed (90 in both) | 344 | 205 | 459 |
| Script files of the zones | 267 | 186 | |
| Scripts in them | 1,599 | 792 | 3,918 with shared ones |
| Commands | 41,063 | 17,283 | 66,209, 691 kinds |
| Signs, people, doors, triggers | 666, 1,684, 794, 162 | 368, 983, 523, 33 | |
| Wild tables, with grass or cave | 80, 68 | 55, 43 | |
| Species in them | 123 | 126 | |

- `nitro.py` read 676 of 676 map pieces (747,960 triangles), 340 of 340 outdoor and 222 of 222 indoor props, 106 of 106 texture sets, 832 sprite files. None failed. That a model is read does not prove it looks right: nothing was drawn.
- Every event file ends exactly where its four lists end: the layout is right.
- All zones' scripts can be followed to every end. The 25 unreadable places lie in 16 tiny files (4 to 24 bytes) that no zone uses and that are not scripts (lists for zones, by their look).

**Next, half a day's kind of step:** New Bark Town and Route 29 walkable with the ROM's own models under block 2. It needs the new text reader, BDHC heights, `scenes.json` for two zones and the translator for about 40 commands. If a rival scene then runs in `Story.cpp`, the approach is proven.

## 8. Size and order
Measure: what was done for Black 2 from 28 December to today = **1 B2** (146 zones, 208 pieces, 989 scripts, 30,664 commands). "x B2" is an estimate (G) of all work: models, scenes, tests. Zones, pieces and commands without a mark are counted.

| Region | Zones | Pieces or maps | Commands | To make | x B2 |
|---|---|---|---|---|---|
| Johto | 341 | 412 | 41,063 and shared ones | nearly all pieces, 344 kinds of props; people exist | 1.5 to 2 |
| Kanto, Red's time, no Sevii | about 199 and 80 | 246 and 80 | about 20,000 (G) | 115 more kinds of props, 80 rooms, all scenes moved | 1.5 to 2.5 |
| Sevii Islands | 164 | 164 | in the above | everything | 0.5 to 1 |
| Sinnoh | 596 headers, some empty | 669 | about 65,000 lines (G, from 25 files) | 593 props, Distortion World | 2 to 3 |
| Hoenn | 518 maps, about 400 without Frontier and link rooms (G) | 441 layouts | 30,000 to 50,000 lines (G) | every house from squares; heights | 2 to 3.5 |
| Delta Episode | about 15 (G) | 2 to 4 new (G) | 1,500 to 3,000 (G) | 10 people, space, Mega | 0.2 to 0.4 |
| Black/White | see its note | | | | about 1.5 |
| Orre, one game | 80 to 150 (G) | rooms, all new | by hand | all rooms, 60 people, Shadow Pokemon | 1.5 to 3 |
| Kalos | about 360 (361 files of wild tables, C) | as many | by hand, 20,000 or more (G) | everything, 60 to 120 people | 3 to 5 |
| Alola | 200 to 300 after shrinking (G) | the same | by hand | the same | 3 to 6 |
| Galar | 120 to 200 after shrinking (G) | the same | by hand | the same | 3 to 5 |
| Paldea | 100 to 180 after shrinking (G) | the same | by hand | the same, and its three open stories | 4 to 7 |

**All of it together is about 25 to 40 times what exists.** Generations 1 to 5 are about 9 to 14 of that, and can be converted in large part. The rest is mostly new work.

Order, and why:
1. **Black/White** (running): same formats, tests blocks and `ReadGame`.
2. **Johto**: the ROM is here, all of it reads, best loved of the remakes (G). Brings the Generation 4 converter.
3. **Kanto**: half of its maps and props come with Johto. Brings the GBA script translator on ground we already have.
4. **Sinnoh**: the same converter, best decompilation of the DS games. Needs the user's Platinum. Could come before Kanto if a quick success is wanted.
5. **Hoenn with Delta**: the script translator is there from Kanto; new is only squares -> models.
6. **Kalos**: first region made by hand, still close to a grid.
7. Then Orre **or** Alola by wish. Galar and Paldea last.

**Plainly unrealistic**
- Galar or Paldea one to one, above all an open world without seams.
- Running Generation 6 to 9 scripts themselves.
- Automatic pixel art from 3D models that looks made by hand.
- Every facility (Frontiers, Contests, Pokeathlon, Battle Maison, raids, picnics): leave out by default, one at a time by wish.
- Promising all ten regions. Promise Generations 1 to 5; say "later" for the others.

## 9. Questions for the user
1. **Kanto: Red's own story, or the visit three years later?** Recommended: Red's story as the journey of its own (FireRed's scenes on HeartGold/SoulSilver's maps), and the later state when one comes from Johto. Sevii Islands later.
2. **Hoenn: how do three games become one?** Recommended: Emerald's maps, the player chooses Ruby or Sapphire at the start, Emerald's extra events with both teams added, Steven as Champion so that the Delta Episode fits.
3. **Foreign Legendaries in Unova: when do they go?** Recommended: each stays until its own region can be played, then it is only there; caught ones are kept. Ultra Beasts and the Legendary Paradox Pokemon count as Legendary, ordinary Paradox Pokemon do not.
4. **May Alola, Galar and Paldea be smaller than in the games?** Recommended: yes, maps of our own after the original. Otherwise stop at Kalos.

## Sources
- [H] github.com/pret/pokeheartgold: `include/map_header.h`, `include/map_events_internal.h`, `include/wild_encounter.h`, `src/map_matrix.c`, `src/msgdata.c`, `src/data/map_headers.h`, `include/filesystem_files_def.h`, `asm/macros/script.inc`, `movement.inc`. [F] pret/pokefirered, [E] pret/pokeemerald, [R] pret/pokeruby, [P] pret/pokeplatinum: lists of files, script macros, `global.fieldmap.h`. Map pieces of HeartGold/SoulSilver: projectpokemon.org, topic 41695.
- [O] github.com/somefosterkid/ORAS-Decomp, lovinitvernon/oras-decomp. [T] hdent1232/CTRMap-F5 (its own README; not tried). [S] ShiromiyaG/Solstice. [G6] projectpokemon.org/wiki/ORAS_File_System; X/Y: "Pokemon X/Y RomFS GARC List". Tools: kwsch/pk3DS, kwsch/pkNX, gdkchan/SPICA, KillzXGaming/Switch-Toolbox, pkZukan/gftool, lincoln-lm/swsh-pawn-decomp.
- Orre: TeamOrre/xd-decomp (numbers from decomp.dev), TeamOrre/colosseum-decomp, PekanMmd/Pokemon-XD-Code.
- [D] serebii.net/omegarubyalphasapphire/deltaepisode.shtml. [L] nintendoeverything.com, "List of differences between Pokemon Platinum and Pokemon Diamond/Pearl". [K] smogon.com, X/Y Sprite Project and Smogon Sprite Project (read in search results only).
- Could not be opened: Bulbapedia, StrategyWiki.
- Own counts: `soulsilver_probe.py`; Boundless's tables, scripts and pictures by throw-away scripts on the Boundless ROM, `extracted/data` and `extracted/battle`. Lines of commands for the GBA games and Platinum: counted in 25 files each and scaled up, so 30 % either way.
