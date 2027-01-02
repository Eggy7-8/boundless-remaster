# Chapter 2, part B: Lacunosa Town to the frozen Opelucid City

Read from the ROM's scripts, tiles and code; nothing here was played. Zones: 406 Lacunosa, 407 Center, 408-411 houses; 368 Route 12; 369 gate; 255 Village Bridge,
256-261 houses on it (257 sandwiches), 605 under it; 366 gate; 365 Route 11, 367 house; 120 Opelucid, 121 Gym, 122 Center, 123/124 Drayden's house, 125-130 134 135 houses, 131 133 gates.
**Skip** 601 (Iris and Drayden's Memory Link), 262 (empty), 132 (no use on this way), 633 (hack's house under the bridge, door 65,39: after the credits), 634 (gate to the hack's new Route 10, door 430,134).

Numbers: `F` flag (decimal), `V` var (hex). **Script places are the ROM's**; a tile in the remaster is that minus the zone's corner:
406 (640,160), 368 (576,160), 365 (448,160), 120 (384,128), all others (0,0). `-At` below is already in the remaster's tiles.
**[S]** the story needs it, **[O]** optional, **[L]** after the credits, may be skipped now.

| Tool here (read-only) | For |
|---|---|
| `tablesB.py BOUNDLESS ORIGINAL` | wild, trainers, items, missing looks and sounds; **output in `tablesB.txt`** |
| `groundB.py ROM` | Opelucid thawed and frozen in both versions, what Routes 9 and 11 lose, the bridge's rails, ways round the scenes; **output in `groundB.txt`** |
| `../1/reader.py`, `uses.py`, `thumb.py` | as in chapter 1. Script files: 406 f812, 409 f818, 368 f736, 255 f510, 365 f730, 120 f240, 121 f242, 123 f246. Overlay 99 = the Gym |

The way: 370 (Route 13) → 406 → 368 → **369** → 255 → **366** → 365 → 133 → 120. 120 also → 131 → 348 (Route 9).

## 1. The story in order [S]

| # | Zone, file | Starts when | What happens | Sets |
|---|---|---|---|---|
| 1 | 406, 812 s3 | 667,171-172 or 668-671,183, V40CC==0 | Juniper (person 6, F778), Bianca (9, F779) walk you to the door 652,169. By day an old woman (made, look 251) asks you in; at night (0xCD RTCGetDayPart 3 or 4) other words. Warp to 409 at 6,9 | V40CC=1, F960, F776, F2482, F780 |
| 2 | 409, 818 s3 | reserved by 1 | the tale of the Giant Chasm | V40CC=2, V40CE=1, F781, F782, F784 clear |
| 3 | 406 s4 | map script V40CC==2 | Juniper and Bianca on Zekrom (B2) or Reshiram (W2), Yes/No, "ask Drayden" | V40CC=3, F778, F779 |
| 4 | 406 s5 | 649,186-187, V40CE==1, or talk to Hugh 649,185 (person 12, F784) | Music 1266, Zinzolin (10) and Grunt (11, F785), camera. Yes: **battle with Hugh at your side** (0x86: 701/702/703 by V4030, against 705 and 704). No: V40CE=2, asked again at 647,185-187 (s6) or by talk (s16). Then: "It might be in Opelucid City!" | V40CE=3, V40CC=4, F784, F785 |
| 5 | 255, 510 s9 | rails: line 8, x ≈60 and ≈56, V40D4==0 | **Stonewall** (person 8) closes the whole width. Yes: battle 177, Barbaracite (708). No: pushed back | V40D4=1 |
| 6 | 120, 240 s8 | 440,173-177, V40D5==0 | Iris (11, F793): "Drayden is my grandpa", to the Gym | V40D5=1, F793, F2481 |
| 7 | 121, 242 s15 | 21-25,52, V4145==0 | the guide, Fresh Water, camera tour (0x143) | V4145=1, F114 |
| 8 | 121 s12 | talk to Drayden 15,13 (F799) | battle 159, on difficulty 2: 770. Legend Badge (0x19B 9 boy, 61 girl; 0xD6 6), TM82 (item 409), Drampanite (712) | V40D6=1, F2420, trainers 381-385 beaten |
| 9 | 120 s9, s10, s11 | map script V40D6==1; 415-421,171 (V40D6==2); 415-421,163 (V40D6==3) | Drayden leads you to his house | V40D6=2, 3, 4; V40D9=1; F794 clear then set, F799, F800 clear |
| 10 | 123, 246 s3 | map script V40D9==1 | the DNA Splicers, sound 2266, 0x148 shake, "Boom!"; warp to 120 | V40D9=2, V40D7=1, F800, F2553, F794 clear, F1034 clear |
| 11 | 120 s21 | reserved by 10 | "What was that?", **film 0x154 number 14 (B2) or 15 (W2)** between 0x14B and 0x14A | F444, F993 (townspeople gone), F1009; F795, F796, F1010 clear; **0xDA 0 1 1: frozen** |
| 12 | 120 s31 | reserved by 11 | you are hidden (movement 69), person 19 stands in for you; Haxorus is thrown out, Dragon Tail on the ice does nothing; music 1240, Zinzolin and two Grunts; then music 1241 | V40D7=2, F795, F1034, F2546, F2553 clear |
| 13 | 120 s15, s16, s19 | talk: 430,168; 404,160; 424,145 | **three Grunts** 585, 586, 587. Each V40D7+1. At 5: Zinzolin appears at 405,145 | F795 clear |
| 14 | 120 s14 | talk to Zinzolin 405,145 | battle 584. Drayden heals, brings the Splicers out of the Gym (0x22D 628); the **Shadow Triad** (8, 9, 10) steal them | V40D7+1, V40D8=1, F795, F796, F797 and F798 clear, then F798 |
| 15 | 120 s12 / s34 | 440,173-177, V40D8==1, or talk to Shadow 442,175 | battle 583, Drayden, Xtransceiver 0x155 **5**, Cheren (made, music 1087): hide-out near Humilau | **V40D8=2, V411E=1, V40DE=1, V4146=1**, F797, F947, F775, F986 clear |

Row 15 is the end of part B. The three Grunts at 430,180, 424,174 and 426,174 only talk. The scene tiles of rows 1, 4 and 6 cannot be walked round (`groundB.txt`);
Stonewall can: with Surf there is a way under the bridge. On foot there is none. Opelucid needs no HM.

**What opens outside (chapter 3):**
- 414, f828 (Undella's gate to the Marine Tube, door 736,298 in 412): the cleaner (person 1, F947) turns you back at 13,7-9 (s5) while V411E==0. After row 15 they are gone and person 3 (F986) is there. Leads to 464.
- 412 s12 (734,300-302; 739,299-302; 751-755,299), V4146==1: Hugh's call 0x155 **7**, V4146=2. Or 240 s3 (781-782,266): call **8**. Calls 5, 7 and 8 are in `calls.json`.
- 515 Seaside Cave s1 also asks V40D8==2: trainer 580. 465 Humilau s3 (789,174) waits for V40DE==1.

Beside the way:
- 406 at night [O]: day part 3/4 hides the townspeople (F780, F787) and shows them at home in 408-411 (F786). By the clock, on every entry.
- 411 [O] souvenir once a day (F2784): item 151, 165 or 154. 407: shop 11, and s5 tells with whom you won each badge (0x11F).
- 368: nothing but trainers, items and grass. 366, 369: talk and a board (0x17A).
- 365 **Virizion** [O] (person 0, F801): 470,173-177 s3, V40DA==0, moves to 468,173; talk s4: level 50, or 65 when F300 is set. Sets F801, F300/F301. False items at 494,167 (F934) and 500,180 (F935), level by 0x79 as in chapter 1.
- 365: 367 gives item 138 (F384) through shared 2800; the condition was not read.
- 257 [O]: Baker 335 (F456); after F2400 they want a Honey Gather Pokemon for three of item 157 (F457) [L]. 261: full rest for the party. 258: fishing once a day, needs Route 8's Hip Waders first (F792, F2753, V4182). 260 daily talk (F2754-2756).
- 605 s1 [O]: map script V400A==0, the singer throws you out to 255 31,39 (F466); then the man at 31.5,35.5 on the bridge gives 5 of item 158 (F468). 255 s13: thirsty Hoopster wants Fresh Water (V4108 3→4, F861; the one before is on another bridge).
- 120 houses [O]: 126 mimic game, 127 musical prop once a day (0x2EE, F2730), 130 Tympole choir (F338, sound 1339), 134 item 228 (F236), 124 item 539 (F240) and Ring Target 543 (F241). 122: shop 8; medal paint 0x26E.
- [L] Leon 403,173 (859, F12650/12651, V4072==4), 123's Draco Meteor tutor (shared 2280), 255's Calyrex and 633's Marshadow (F12674, F12675), all asks of 0x2B2 (answer 0).
- **Not there:** no Ditto, no ice puzzle, no Hidden Grotto, no weather. In the frozen city the ice only closes tiles.

## 2. Commands and rules that are missing

| Number | Form | Where | What |
|---|---|---|---|
| 0x154 | A A | 120 s21 | numbers 14 and 15. **Now every number but 24 plays Castelia's ship** |
| 0x2A4-0x2A9 | -, A, -, -, -, - | 121 | the dragons, see 3 |
| 0x20E, 20F, 210, 211 | 6A, 4A, A, A | 120 s31 | a Pokemon thrown out of its ball and called back (`SpecialPokemon…`) |
| 0x22D | A | 120 s14 | field effect **628**: the DNA Splicers shown, sound 1780 |
| 0x148 | 8A | 123 s3 | the camera shakes |
| 0x14A / 0x14B | - | 120 | field on / off round the film (also in chapter 1) |
| 0x24C | - | 120 s31 | the surroundings' sound goes on |
| 0x8B | A | 120 | the music of trainer A's class before the fight |
| 0xA3 / 0xA4 / 0xA5 | A, A, VA | 255 | a voice of the music on, off, is it on. **Trap:** 0xA5 now answers Roxie's V4000-4003 whatever the zone |
| 0x7D | AAAA | 255 s14 | a person put on the rails: `8 8 2 12` = person 8, line 8; which of 2 and 12 is the front and how the side is counted was not read |
| 0x73 | AA | 120 | a person's way of moving (5) |
| 0x17A | A | 131, 133, 366, 369 | the gate's board |
| 0x11E / 0x11F | A / AV | 121, 407 | keep the party that won the badge / name it. 0x11E now, else the saves lack it |
| 0x11A, 0x21E, 0x2EE, 0x1D1, 1D2, 1D4, 109, 10B | | 258, 127, 2280 | [O]/[L] day a Pokemon was met, random Pokemon, prop, move tutor |

Harmless, do nothing: 2E 2F 30 32 37 4B 8E 175 262 276 2B2 2B5 2C5 2D3 279.
**Triple** (trainer 384, style 2) and **rotation battle** (385, style 3; also 726 and 729 on the bridge, style 2): the C++ knows single, double and partner only.
Movement codes 69, 70 (hide, show), 71-74, 159, 161, 184, 185 (the Triad's jumps and vanishing): check each, I did not.

## 3. The Gym: dragon heads

Overlay 99, models `a/1/6/0`. Hall at the bottom (z 49-57), everything else is one tall room, pieces 867 and 953, header camera 32, music 1222. You stand on the hero dragon's head; it rides between ten places:

| Level | Left | Middle | Right | Height |
|---|---|---|---|---|
| 0 | | 15,28 | | 6 |
| 1 | 4,16 | 11,20 | 18,16 | 22 |
| 2 | 9,21 | 17,25 | 25,21 | 46 |
| 3 | | 15,21 | | 57 |

- V4000 north, 4001 south, 4002 west, 4003 east: 1 = that arrow is lit. Step on the lit tile beside the centre (s2-s5): sound 2187, back to the centre, face up, ride (0x2A5 0-3).
- Lit: level 0 north, only through the gate. Level 1 and 2 middle: west, east, south, and north through the gate. Left side: east. Right side: west. Level 3: south.
- **Gates:** V40CF, 40D0, 40D1 for levels 0, 1, 2. The fight sets 1; the lamp scene (2188) sets 2 and opens north. For level 0 by stepping on 15,28 (s13, 0x2A7), for the others at the end of the next ride.
- Who: 381 at 15,19 (level 0); 383 left or 382 right (level 1, one is enough); 384 left/right 25,11 triple or 385 9,11 rotation (level 2, one is enough; each asks for 3 able Pokemon). Drayden 15,13, height 60. Statues 21/25,49.
- On the side rides of levels 1 and 2 the other dragon's head carries the trainer to you (persons 2-5; enemy models 0-3, animations 4-13).
- Hero dragon: model 14 `hero_dra_move`, arrows 15-20, **paths 21-26** (1100 frames of 9 floats each, where the rider stands; I did not decode which float is what). One long animation, cut in frames:

| Ride | Frames | Ride | Frames |
|---|---|---|---|
| 0 north | 0-179 | 1 south | 179-0 backwards |
| 1 to left / back | 199-259 / 259-289 | 1 to right / back | 299-359 / 359-389 |
| 1 north | 399-579 | 2 south | 579-399 backwards |
| 2 to left / back | 599-659 / 659-689 | 2 to right / back | 699-759 / 759-789 |
| 2 north | 799-979 | 3 south | 980-1099 |

- Camera: 2 north changes to camera kind 42 from frame 30 until 80 before the end. Sounds: 2182 at frame 5, 2183 at 10, 2184/2186 on landing with a shake, 2185 at 70 before the end of the last ride.
- **The ROM's tile grid only has levels 0 and 1** (heights 6 and 22). Levels 2 and 3 are floors laid by the overlay (3x3, corner or centre not read): 16,23; 24,19; 8,19 at 46; 14,19 at 57; narrow strips lead on to the trainers and Drayden. The converter must add them by hand. 0x2A6 = light the arrows anew; 0x2A8/0x2A9 free and make the memory round a battle: nothing to do.

- **Corrections after building it:** files 15-20 are the hero dragon's animations, the arrows are part of model 14; file 21 is the rider, 22-26 the carried people; camera 42 runs from 80 to 30 frames before the end of the last ride; only rail file 4 joins the hall to the first head, a stair at x 15, z 45 to 31.

## 4. The frozen city

- **Pieces** change by `a/0/1/0` (16-byte rows: matrix, kind, values): kind 0 season, 1 version, 3+n event n of 0xDA (the C++ keeps V4031+n). Event 0:

| | Black 2 | frozen | White 2 | frozen |
|---|---|---|---|---|
| NW, NE | 74, 76 | 356, 358 | 200, 202 | 352, 353 |
| SW, SE | 75, 77 | 357, 359 | 201, 203 | 354, 355 |

- Also frozen: Route 9 (348) 70→401, 71→402 and Route 11 (365) 72→403, 73→404.
- **The tiles change too**, not as in Driftveil (`driftveil.CHANGES` demands the same grid): 96 in B2, 115 in W2, 26+10 on Route 11. Drawn in `groundB.txt`, `X` = ice. Grid and models must swap together on V4031.
- Doors to 125, 127, 129 and 134 go to 0,0 by 0x1D8 while F444 is set. Open stay 121, 122, 123, 131, 133, 634.
- People: F993 takes the townspeople, F1009/F1010 change 124's. Lines after F444 are in the scripts.
- Music 1241 starts in row 12 by 0x98. How the ROM plays it again after leaving and coming back was **not found**: row 14/15's 0x9E plays the map's tune, header 1033 all year. F2546/F2553 may have to do with it (nothing in these scripts asks them).
- The ice stays until the credits: shared 1242 s2 clears F444, F2546, F993, F1009 and 0xDA 0 0 0. In this chapter it never thaws.
- **The film** 14/15: models `a/1/5/8`, 82 `city_plasma_come…` and following, 379 `plasma_ship_fly_`. Length, camera and sounds not read. 14 and 15 differ by the version's city.

## 5. Village Bridge

- Main map 96x64, pieces 188-193; the bridge is rail file 18 (`a/0/7/8`, tiles in 43): 17 lines, **all dead straight on z 32.5** from x 1.5 to 94.5. Order from the west 2,1,3,4,5,6,14,16,15,7,8,9,10,11,12,13,0.
- Heights 0, up to 2 (x 8.5-10.5), 4 (15.5-17.5), 6 (22.5-24.5), level to 71.4, then down 4 (73.5), 2 (80.5), 0 (87.5). Walkable z 29-34, at the houses wider. So an ordinary second floor as `overpass.py` makes is enough; no bends.
- Under it the ordinary grid goes through: x 31-34 (west bank), 56-62 (east bank), water between.
- Doors on the north side, z ≈26: 256 x 13.5, **257** 20.5, 259 27.5, 258 68.5, 260 75.5, 261 82.5. They, five persons and Stonewall's two triggers are given in rails (line, front, side), not tiles.
- Persons: Russo 33.5,29.5; Stonewall 58.4,31.5; 11 at 76.5,30.5; Hoopster 21.5,33.5; the ghost's man 31.5,35.5.
- **The music grows by talking:** tune 1058 holds all voices; 0xA3/0xA4 n opens or closes one: 1 Derleth 78,10 whistles, 2 Russo sings, 3 Aickman 7,12, 4 Koontz 32,43 (V400A-400D = talked to). The same system as Roxie's band. Which tracks of 1058 belong to which n was not read (arm9 0x20324f8 → 0x2032c60).

## 6. Other things

- **Looks missing:** 117 (365), 150 and 315 (255, 261), 162, **229 Drayden, 322 Haxorus** (120); later 8603, 8617, 8618, 336-338. Made by script only: 251, 223, 322.
- **Trap:** looks 162/163 in 120 are V4020/4021 as in zone 343, not Rosa: person 18 is a townsperson (205 B2, 151 W2); **person 19 is you** (231 boy, 240 girl) and must wear the chosen avatar.
- **Music missing:** 1021 Lacunosa, 1050-1053 Routes 11 and 12 by season, 1058, 1033, 1222, 1239, 1241; cry 640. **Faces:** Zinzolin, Shadow, Drayden and others, list in `tablesB.txt` (`NO FACE`, `NO PICTURE`): run battle.py again.
- **Encounters, trainers, items** in `tablesB.txt`. Grass on 368 (44-49), 255 and 365 (45-51), surf and fishing on 255 and 365; no seasons. All three differ from the original, so do nearly all teams. Levels: 701-705 47-50, Gym 49-50, Drayden 51-53, Grunts 51-52, Zinzolin 53-54, Shadow 52-53. 381-385 and 701-705 stand in `trainers.json`, not in the table.
- Hack's balls: 406 641,180 item 722 (F12744); 365 483,166 item 689 (F12742); 368 590,182 item 685 (F12731) and 634,166 item 1098 (F12790); 255 70,8 item 1117 (F12473), 40,12 Reins of Unity.
- Seasons: only the music. No frozen river, no snow read.
- **White 2:** the words (0x49), Reshiram instead of Zekrom, film 15, other city pieces and house insides (matrices 68/67, 161/160 for 123-130, 134, 135). Its city is not the same place: 230 other tiles, gardens one step lower, plaza 2 tiles further south; row 10's way out is 418,164 instead of 418,162. `white2_wild.json` was not compared. Oddity: in thawed W2 the tiles before the door to 634 (430,135) are solid.

## 7. Work list

Run as `convert\test.ps1 "words" -At '..' -More '-Set=..'`. Made from the scripts; **none was tried**. `4031:1` is the frozen city.

| # | What | Where | Test |
|---|---|---|---|
| 1 | [S] Looks, music, faces | aspertia.py, sound.py, battle.py | every zone loads; `left.py` shows 0 |
| 2 | [S] Looks 162/163 in 120, person 19 = avatar | as chapter 1's zone 343 | `-At '120,36,46'`: a townsperson, no Rosa |
| 3 | [S] Lacunosa: Juniper, tale, dragon | nothing new | `-At '406,29,11' -Set=40CC:0,F778:0,F779:0`, walk west; then by night |
| 4 | [S] Hugh at your side | 0x86 exists; partner's faces | `-At '406,12,26' -Set=40CC:3,40CE:1,F784:0,P448:60`, walk west; also say No, then 647 |
| 5 | [S] **Village Bridge**: second floor, rail places to tiles | overpass.py, aspertia.py; 0x7D | `-At '255,4,32'`, walk to 92; below: `-At '255,58,14'`, walk south to 36 |
| 6 | [S] Stonewall | 5 first | `-At '255,62,32' -Set=40D4:0,P448:60`, west; No pushes back |
| 7 | [O] Voices of the bridge | read arm9 first; Speaker; 0xA3-A5 | talk to `-At '255,78,11'` |
| 8 | [S] Route 11, 12, gates | 0x17A, 0x79 | `-At '368,20,15'`; `-At '365,46,7'` |
| 9 | [O] Virizion | nothing new | `-At '365,24,15' -Set=40DA:0,F801:0,P448:60`, west |
| 10 | [S] Iris | nothing new | `-At '120,60,47' -Set=40D5:0,F793:0`, west |
| 11 | [S] **Gym**: dragons, arrows, gates, camera | new small file; decode paths 21-26 | scene `-At '121,23,54' -Set=4145:0`; rides `-At '121,15,29' -Set=4145:1,40CF:2,40D0:2,40D1:2` |
| 12 | [S] **Triple and rotation battle** | Battle.cpp, BattleScreen.cpp | from 11's ride, with `P448:60,P445:60,P373:60`: trainers at 25,11 and 9,11. Till then fight both as single: say so in the code |
| 13 | [S] Drayden, badge, TM82, stone, 0x11E | 0x19B has 9 and 61; look once | from 11's last ride, with `P448:60` (15,14 is no tile of the grid, `-At` cannot start there) |
| 14 | [S] To the house, Splicers, shake | 0x148 | `-At '120,21,17' -Set=40D6:1,F799:1,F794:0`; house: `-At '120,34,37' -Set=40D6:3` |
| 15 | [S] **Frozen city**: pieces and grid, doors | driftveil.py's way with a second grid; W2 by version | `-At '120,40,46' -Set=4031:1,F444:1,F993:1`, try the ice, both versions |
| 16 | [S] **Film 14/15** | Story.cpp 0x154; `FStaging::Flight` as pattern | `-At '123,9,12' -Set=40D9:1,40D6:4,F800:0` |
| 17 | [S] Haxorus, Zinzolin comes | 0x20E-211, movement 69 | goes on from 16 |
| 18 | [S] Three Grunts | 0x8B | `-At '120,46,41' -Set=4031:1,F444:1,F993:1,F796:0,40D7:2,P448:60` |
| 19 | [S] Zinzolin, Splicers, Triad | 0x22D 628, 0x73, movements 71-74, 184, 185 | `-At '120,21,18' -Set=4031:1,F444:1,F993:1,F795:0,40D7:5,P448:60` |
| 20 | [S] Shadow, call 5, Cheren | nothing new | `-At '120,54,47' -Set=4031:1,F444:1,F993:1,40D8:1,F797:0,P448:60`, east |
| 21 | [S] Tune of the frozen city on coming back | read first; until then ask F444 | go into 122 and out again |
| 22 | [O] Mimic game, choir, prop, daily things | 0x2EE, 0x21E, 0x11A | `-At '126,..'` and so on, by door |
| 23 | [S] Story walk | story.ps1, after part A's pieces | all of section 1, then White 2 |

The remaster stops after number 20 until chapter 3: 412, 414 and 240 are in part A, 464 and 465 are not.
