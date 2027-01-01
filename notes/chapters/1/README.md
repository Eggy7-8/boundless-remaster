# Chapter 1: Chargestone Cave to the sixth badge

Read from the ROM's scripts, tiles and code; nothing here was played. Zones: 194 (done) entrance, 195-197 cave, 107 Mistralton,
108 Gym, 109 Center, 110 tower of the runway, 111 cargo service, 112 house, 337 Route 7, 338-342 Celestial Tower, 343/344 houses on Route 7.
**Skip** 291, 297, 306 (the Entralink's copies, empty scripts) and 607 (N's memory, Memory Link only, comes back by var 4192).

Numbers: `F` flag (decimal), `V` var (hex). **Script places are the ROM's**; a tile in the remaster is that minus the zone's corner:
194 (96,320), 107 (64,256), 337 (96,224), all others (0,0). `-At` below is already in the remaster's tiles.

| Tool here (read-only) | For |
|---|---|
| `reader.py ROM 107 f388:252` | a zone with its scripts and words; `missing 107 108` = commands with no case in the C++ |
| `uses.py ROM F788 V40D2 C262 R7400` | who sets or asks a flag, var, command, shared script |
| `tables.py BOUNDLESS ORIGINAL` | wild, trainers, items, missing looks and sounds; **its output is in `tables.txt`** |
| `stones.py ROM` | the floating stones, and where each push sends them |
| `thumb.py ROM 94 [from to]` | the code of an overlay |

## 1. The story in order

No gate at the cave: after the Tournament (191, file 382 s3: V40C6=5, V40CA=1, V40C9=1, F962 set) the road is free. Route 6's scenes are in.

| # | Zone, file | Starts when | What happens | Sets |
|---|---|---|---|---|
| 1 | 195, 390 s1/s2 | on coming in | if V40D2==1 and V40F0==4: F788. If V40D2==0: Bianca (person 13) put at 11,48 | |
| 2 | 195 s3 | tiles 8-11,50, V40D2==0 | Bianca: "If you push the floating stones, they move!" With V40F0==4 they leave; else they wait at 37,37 by the broken bridge | V40D2=1 (F788) |
| 3 | 195 s4 | tiles 47,41-42, V40D3==0 | N (person 11): "my ideal place"; sound 1369, gone | V40D3=1, F789 |
| 4 | 196, 392 s1 | talk | Bianca (F790) on Tynamo. s2/s3 two Nugget brothers 40/41,52: Nugget + Big Nugget | F296 |
| 5 | 107, 214 s5 | 100-104,301, V40C2==0 | music 1089; Juniper gives the **Master Ball**; Skyla comes; Juniper goes to the Tower | V40C2=1, F765, F699 |
| 6a | 338, 676 s2 | talk to Juniper 17,15 (F766), V40C2==1 | Lucky Egg | V40C2=2 |
| 6b | the same | V40C2==3 and the badge | Lucky Egg, they leave for the runway | V40C2=4, F766 set, F768 clear |
| 7 | 108, 216 s5 | 10-12,48, V409F==0 | the guide is blown from z 37, Fresh Water, camera tour | V409F=1, F112 |
| 8 | 108 s1 | talk to Skyla 11,2 | battle, Jet Badge, TM62 (389), Altarianite (672) | V40C1=1, V40C2+1, F2419, F149-152, F332 |
| 9 | 107 s6 | map script V40C1==1 (door of the Gym 78,268) | Skyla: "a quick hop in my plane!" V40C2==3: Juniper comes too ("Lentimas Town"), F767, F768 clear, F766 set. Else: "go get the professor", F767 clear | V40C1=2, V40C2+1, F765, F699, F1006 |
| 10 | 111, 222 s3 | talk to Skyla 17,19 (F767), V40C2==4, Yes | Bianca runs in, film 0x154 **24**, then zone 458 at 617,305 | V40CB=1 (chapter 2 begins: 458 map script s1), F767-769, F790 set, F1006 clear |

So both orders work: Tower first or Gym first; each raises V40C2 to 4. Later flights: clerk in 111 s6 (needs the first one done; with item 630 Permit also to zone 584).

Beside the way:
- 337 s5: tile 136,243-245, V4099==0: Mom's call (0x155 4 0). `calls.json` already has call 4. V4099=1.
- 342 s2: the bell, sign 16,10: Yes, music down (0x240 64 30), sound 1968, the bell swings, 0x241 60. F408; Route 7 s4 clears it.
- 339: School Kid Alberta 455, tiles 22,16-18, V40EF==0; afterwards they stand in 109 (F828).
- The Tower's quest (fights 457-460, V40EE) begins in Humilau: later chapter. Mesprit, Jirachi, Zapdos, Regieleki, Spectrier: after the story.
- Skyla's Memory Link scenes ask 0x2B2: answer 0.

## 2. Commands and rules that are missing

**Must be made (seen on the way):**

| Number | Form | Where | What |
|---|---|---|---|
| 0x154 Demo | A A (number first) | 111 s3 | number 24 = the plane. **Now it plays Castelia's ship whatever the number** |
| 0x28E GymFireCannon | H | 108 s5 | a wind blast for the scene |
| 0x2BB | | 108 | sound of the propellers |
| 0x127, 128, 129, 12A | VAAA, A, AA, A | 342 s2 | take hold of a model, let go, play its movement, wait for it (the bell, prop 290) |
| 0x240 / 0x241 | AA / A | 342 | music to a loudness in n frames / back |
| 0x214 | AAAA | 344 | picture of a Pokemon (641, 642, 645) |
| 0x14A / 0x14B | - | 111 | field on / off round the film |
| 0x79 | AAV | shared 10520, Route 7 | the person's own number = **level of the false item (Foongus 590, lv 36)**; now it would be 5. Persons 117,268 F932 and 103,238 F933 |
| 0x2D4 | V | 112 | how many TMs: gifts at 10, 20, 35, 50, 70, 95 (F450-455) |
| 0xB9 | AV | 111 | how many of an item (10 Sweet Hearts for a Heart Scale) |
| 0x11B | VVA | 111 | a Pokemon's two types |
| 0x1B4, 1B5, 22F | | 343 | trades: only number 24 is known. Here it is **26** (Emolga for Gigalith, F256) |
| map script kind **3** | | several | "after the field opens again" (battle, menu). `at_times` in aspertia.py drops it |

Harmless or for later: 2E 2F 30 31 32 4B 8B 8E 175 11E 23F 262 275 276 29B 2B2 2BE. In shared scripts only, and not needed for the way:
66 73 D3 D4 CE E5 100 121 12C 14E 1AA 1AF 1B0 1DB 1DD 1FB 1FC 22D 236 237 239 248 265 2C5 2D3 (Center's online desk, secret calls, item collector on the runway).
Movement codes: all that this chapter uses are there (182 is only in 607).

**Trap:** aspertia.py makes look 162 Rosa. In 343 persons 2 and 3 have looks 162/163 = vars 4020/4021: the trade house's two Pokemon (209 in Black 2, 129 in White 2; cries 546/548).

## 3. Mistralton Gym (108): the wind

Code: overlay 94. Models: `a/1/2/2` files 0 fan, 2 wind meter, 4 breaking crates, 7/9/11 three winds (with their movements 1, 3, 5/6, 8, 10, 12).
One clock for the whole hall (the field's frames): **0-59 still, 60-119 rising, at 120 the blast**, then from 0 again. The blast always goes **south**.
At the blast the player's tile counts (table at 0x21f05a4, one row per z):

- `.` open: blown south, tile by tile, until the next tile is not `.`, or someone stands there. The code does not ask whether a tile is blocked: 1,31 is blocked and still `.`, so one seems to be blown over it. Sounds 2078, 2076, 2072, 2079 / 2074. Nobody is hurt and nothing is lost.
- `1` sheltered: the blast passes, the player only braces.
- `4` still air: the clock stands. `2` (row 42, x 10-12): the first step here starts the clock; before it there is no wind. `3` (11,8): a blast by script, the last crate breaks and the way to Skyla stays open.

```
 0 .111111111111111111111.   17 ............1..........   34 ...1.....1........1111.
 1 ........1111111........   18 .....................1.   35 ...1111..1.1......1111.
 2 ........1444441........   19 .11111........11111111.   36 ...1111..11111....1111.
 3 ........1444441........   20 .11111.1......11111111.   37 ...1111..11111.........
 4 .111111114444411111111.   21 .11111........11111111.   38-40 .........11111.........
 5 .144444444444444444441.   22 .1.....................   41 .1.......11111.......1.
 6 .144444444444444444441.   23,24 all open              42 .111111111222111111111.
 7 .111111111141111111141.   25 ...........1.......1...   43-48 .........11111.........
 8 ..........131..........   26 ......111111...........   49,50 ..........111..........
 9-12 .111................   27 .......1111.11111......
13 .1.....................   28 ....1..1111.1111.......
14-16 all open               29 ............1111.......   30-32 all open   33 .....................1.
```
Fans and crates stand at (x,z) 10,8 12,8 1,13 12,17 21,18 7,20 1,22 19,25 6,26 16,27 4,28 21,33 3,34 1,41 21,41 9,42 13,42 (the code's list; which are fans and which crates is not read).

Trainers: 149 Flynn 20,33; 150 Winslow 2,41; 151 Ewing 10,25; 152 Chase 15,18; 332 Elron 3,20. Teams in `tables.txt`.
**Skyla**: 155, or 769 on difficulty 2; the same team in both: Skarmory 42 Rocky Helmet, Talonflame 42 Sharp Beak, Braviary 42 Sitrus, Kilowattrel 43 Magnet, Swanna 43 Damp Rock, Altaria 44 Altarianite (Mega).
Badge: 0x19B 8 (boy) / 60 (girl), sound 1306. Gym statues s7 at 13,45 and 9,45 (F2485). Music 1220. Medals: no command for one in 108; 111 has the pilot's Medal 57 (F375/376).

## 4. The cave's floating stones

Code: overlay 107. **They block the way: without pushing one cannot leave the south of 195.** A stone is a person with number 253, its model is the field effect `a/0/7/4` file 78 (`fishii_big`), not the bundle's `d6stone01-05`: those are never placed.

- Push: walk against it. It looks along the line (up to 32 tiles): only if the first thing in the way is a **solid electric crystal** (tile, low half 50 = `0x10032`) it flies there, sticks and never moves again (sounds 1742 push, 1699 hit). A wall, a person or another stone in the way: it only shakes (sound 1370).
- A stone that stands next to a crystal is stuck.
- The game writes them down as persons on the first visit and finds them again after loading, so the places last at least as long as the map's own memory does. Every change of zone empties that memory (overlay 35, `217e914`), so leaving puts them back; the way below works with that.

| Zone | Stones at (x,z) |
|---|---|
| 195 | 15,39 24,46 9,26 20,27 21,26 24,16 24,17 34,26 40,12 60,42 61,52 61,53 |
| 196 | 43,49 47,45 45,14 43,12 36,18 |
| 197 | 9,23 21,9 24,3 |

**A way through, worked out from the tiles by a search (7 pushes, a good test):**
195: 15,39 west 3; 9,26 east 6; 24,16 west 6; 24,17 south 6; 60,42 south 3. Then in 196: 45,14 west 4; 43,12 north 5. Then 195's north door.

Sparks (an effect when the player steps there, no more): 195 8,47 8,37 13,18 40,24 27,13 12,11 38,15 55,50 62,45 50,16 66,25 63,24 64,26 25,54; for 196/197 run `stones.py`.
Doors: 195 to 107 at 75,5; 195-196 at 66,50, 22,42, 55,5; 196-197 at 41,8 (197 is a dead end, lower floor). Ledges 0x10073 west, 0x10075 south.
No webs, no cut trees. The broken bridge (38,37 / 38,41) is only persons that go when F962 is set. Wild Pokemon on the whole floor (0x84000a), rate 7; "shaking grass" table = dust clouds.

**Celestial Tower**: 338-341 have round stairs; `castelia.RAILS` has all four already. Wild from 339 up. 342 is the roof with the bell.
**Route 7**: a person says "stand still on the raised walkway, you'll fall off!": how it works: `walkway.md`.

## 5. Other things

- Shops: 109 clerk 1 = by badges, clerk 2 = shop 6 (Repeat, Nest, Quick Ball and seven Mails; already in `shop.json`). 344: a woman heals the party (s4).
- New in Boundless: 107 Korrina 72,298 (trainer 869, item 885, F12757); mega stones 107 Staraptite 70,263, Venusaurite 87,345; 196 Ampharosite 32,43; 197 Glimmoranite 20,35; 337 Absolite 111,226; 340 Galladite 19,23; 342 Chandelurite 11,15; all wild tables; the Gym's teams. Unchanged scripts: 109-112, 339, 341, 343, 344. No piece of map changed.
- TM40 on the runway (69,329) lies there only after the badge, when 110 s2 has told of it (F615, F139).
- Hidden Grotto door on Route 7: signs 105/106,257 (shared 10800, file 1283).
- The plane: props `c6_plan_01` (61) and `c6_plan_02` (331) are placed by the map already. The film's own models: `a/1/5/8` files 331-375 (`plane_fukiyose`, `plane_take_off_*`).
- Looks missing: 105 Juniper, 228 Skyla, 316 Ducklett, 8329 Korrina (and after-story 8436 8614 8616 4630 8606). Faces of many foes: rerun battle.py.
- Music missing: 1031 Mistralton, 1079 Tower, 1089 Juniper, 1220 Gym; 1047-1049 (Route 7 has one tune **per season**, the converter takes only spring's). Cries 145 385 481 959 1070.
- White 2: only other words (107 s17, 110 s4) and the two Pokemon of 343. No pair of `white2_wild.json` was compared with these tables.

## 6. Work list

Run as `convert\test.ps1 "words" -At '..' -More '-Set=..'`. The values are made from the scripts; **none was tried**. People that a new game hides (F766-769, F615, F621, F828, F919) must be put in by hand if the test does not run shared script 1242.

| # | What | Where | Test |
|---|---|---|---|
| 1 | Zones, looks, music, faces | aspertia.py ROOMS (all but 342's extras are listed), sound.py, battle.py | every zone loads, `left.py` shows 0 for "sixth badge" |
| 2 | Map script kind 3; looks 162/163 by var; music by season | aspertia.py `at_times`, people, `music=`; Story.cpp | 343 shows two Pokemon, no Rosa: `-At '343,5,6'` |
| 3 | **Floating stones**: table to scenes.json, push, stick, save | new small file beside Castelia.cpp; `aspertia.py` extra; `Act`'s walking | `-At '195,16,39' -Set=40D2:1,F788:1`, walk west: the stone goes 3; then the 7 pushes above to 107 |
| 4 | Bianca and N | story.ps1, new piece 30 | `-At '195,9,52' -Set=40F0:4,F962:1`; N: `-At '195,46,41' -Set=40D2:1,F788:1` |
| 5 | Juniper and Skyla, Master Ball | nothing new | `-At '107,38,47' -Set=40D2:1` (walk north over z 45) |
| 6 | Foongus level (0x79) | Story.cpp | `-At '337,21,45'` |
| 7 | Mom's call | nothing new | `-At '337,39,20'`, step on 40,20 |
| 8 | Lucky Egg, both orders | nothing new | `-At '338,17,16' -Set=40C2:1,F766:0`; second: `40C2:3,B5:1,F766:0` |
| 9 | Bell: 0x127-12A, 240, 241 | Story.cpp, prop movement as in Castelia.cpp | `-At '342,16,11'` |
| 10 | **Gym wind**: table, clock, blast, fans, scene 0x28E, 0x2BB | new small file, pattern of FCrossing/cocoons; grid from this README's table via the ROM | `-At '108,11,49'` scene; `-At '108,1,33' -Set=409F:1`: the blast carries one to 1,40. Does the clock run without having crossed row 42? By the code no: let the save's var 409F or a first step there start it |
| 11 | Skyla, badge, TM62, stone | Story.cpp 0x19B has badge numbers 4-10 and 55-62, so 8 and 60 are in; look once | `-At '108,11,3' -Set=409F:1,40C2:1,P448:60` |
| 12 | Outside the Gym, both orders | nothing new | `-At '107,14,13' -Set=40C1:1,40C2:3` and `40C2:2` |
| 13 | **Flight film** and the way to 458 | Story.cpp 0x154 by number; Castelia.cpp `FStaging::Crossing` as pattern | `-At '111,17,20' -Set=40C2:4,40C1:2,F767:0,F768:0` |
| 14 | Trade 26, 0x214, 0x2D4, 0xB9, 0x11B | Story.cpp; trade.json source | `-At '343,5,6' -Set=P587:30`; `-At '112,4,6' -Set=I328:1,..` |
| 15 | Raised walkways of Route 7 | read the rule first; overpass.py | walk over them |
| 16 | Story walk, pieces 30-36 | story.ps1 | cave, city, Tower, Route 7, Gym, flight, White 2's words |

Not finished before chapter 2 exists: number 13 needs zone 458, or a stop after the film.
