# Chapter 2, part A: Lentimas Town to the end of Route 13

Read from the ROM's scripts, tiles and tables; nothing here was played. Zones: 458 Lentimas, 459 house, 460 Center, 608 house;
461 foot of Reversal Mountain, 531-536 the mountain in **Black 2**, 537-542 in **White 2**; 462, 510-514, 569-572 Strange House;
412 Undella Town, 413 Center, 414 gate of the Marine Tube, 415 house, 416 villa; 240 Undella Bay; 372 gate; 370 Route 13, 371/373 its houses.
**Skip** 599 (Skyla and Elesa's memory, Memory Link only) and 417 (empty house, no door leads in).

Numbers: `F` flag (decimal), `V` var (hex). **Script places are the ROM's**; a tile in the remaster is that minus the zone's corner:
458 (608,288), 461 (640,288), 412 (704,288), 240 (768,256), 370 (640,160), all others (0,0). `-At` below is already in the remaster's tiles.
**[S]** the story needs it, **[O]** optional, **[L]** after the credits, may be skipped now.

| Tool here (read-only) | For |
|---|---|
| `tablesA.py BOUNDLESS ORIGINAL` | wild, trainers, items, missing looks and sounds; **output in `tablesA.txt`** |
| `groundA.py ROM` / `groundA.py ROM 370 [x0 z0 x1 z1]` | kinds of tiles and which doors hang together (**output in `groundA.txt`**) / a zone drawn. Lowest floor only |
| `../1/reader.py`, `uses.py`, `thumb.py` | as in chapter 1. Script files: 458 f916:657, 461 f922:318, 531+n f(1062+2n), 462 f924:331, 510+n f(1020+2n), 569+n f(1138+2n), 412+n f(824+2n), 240 f480:305, 370 f740:582, 371 f742, 372 f744, 373 f746 |

## 1. The story in order [S]

Everything from Lentimas to Lacunosa can be walked without Cut, Strength, Surf or Dive.

| # | Zone, file | Starts when | What happens | Sets |
|---|---|---|---|---|
| 1 | 458, f916 s1 | map script V40CB==1 (the plane puts you at 617,305) | Juniper (person 2, F776) and Bianca (person 5, F777): Team Plasma, the two dragons, a Yes/No that only changes words, go to Drayden in Opelucid. Bianca runs ahead to the mountain | V40CB=2, V4120=1, F777 |
| 2 | 461, f922 s8/s7, **new in Boundless** | tile 659,296, V505E==0 (the only way to the cave), or talk to Snorlax | Snorlax (person 8, look 8593, F12638) sleeps at the cave door. Ethan (person 9, look 8356, F12639) plays the radio flute (music 2458), cry 143, **battle Snorlax lv 50**, then item 852 Snorlaxite G | V505E=1, F12638, F12639 |
| 3 | 533 (539) s3 | map script V4120==1 | Bianca (person 13, F959, at 8,9): "come with me, I'll take care of healing". Bicycle put away; shared 10535 makes her the partner: **trainer 4**, talk script 10538 | F427, V4121=1, V4120=2, F959, F2406 |
| 4 | 533 s5 | 36,56-59 and 44,55-59, V4121==1 | "This is the place!", points to the door 40,49 | V4121=2 |
| 5 | 534 (540) s4 [O] | 9-11,18, V4121==2 | the camera goes through Heatran's empty lair | V4121=3 |
| 6a | 536 (542) s1 | 26,25, V4120==2 | "Undella Town is right through here". Yes: she stays there (person 0, F960). No: you step back | V4120=3, V4121=3, F959; F960 clear |
| 6b | 533 s4 [O] | 5,9, V4120==2 (going back) | split up? Yes: she is gone, warp to 531 at 29,4 | V4120=1, F959 clear; with V4121==3 V4120=3, F959/F960 clear |
| 7 | 412, f824 s4 | 751-755,299, V40CD==0 | music 1237, Hugh runs in from z 307, **battle 378/379/380** by V4030, leaves, sound 1369 | V40CD=1 |
| 8 | 372, then 370 | - | gate, Route 13; its north border leads to 406 (part B) | - |

- Losing her: 533 s1 sets V4120=1 and clears F959 when V4120==2 but F2406 is off, so after a blackout or Escape Rope she waits at 8,9 again, with shorter words (F427).
- F776 and F960 are set again by Lacunosa (406 s3).
- Flying back: 458 s8, the worker at 617,303, Yes: film 0x154 **25**, then 111 at 14,19.

**Black 2 or White 2.** 461 and 412 carry both versions' doors on the same tile. Their map scripts (kinds 2 and 3) ask `GameGetVersion`:
23 (Black 2) moves the doors to 537/541/542 into the rock with 0x1D8, anything else those to 531/535/536. The C++ has both commands, so nothing is to be made,
but both scripts must run **before** a door can be touched, also after loading a save there. 531↔537, 532↔538 and so on up to 536↔542.

## 2. Ways through the maps

- 461: on foot from the town to the cave (654,294), **and to the Strange House (683,304)** by the sand in the south; for the House one needs not pass Snorlax. Two ledges hang on the cave only, by 535 (541): 667,306 (Smoke Ball, Escape Rope) and 673,299.
- Mountain: 531 → 533 (big cave) → 536 → Undella (709,299). From 533 also 535 (8,57), 532 (78,46, dead end), 534 (40,49, the lair).
- **Strange House [O]: the furniture that "moves" is not code.** 462, 511 and 514 are three copies of one hall, 510 and 512 two copies of one library, with the props placed differently; each door leads to the next copy:
  462 → 510 → 511 → 512 → 514 → 513 (the girl's room, door 18,12). Side rooms: 569, 570 from 511; 571, 572 from 514. The front door (17,31) of every hall leads outside, and coming in is always 462. So: build the rooms and it works.
- Route 13: bridges stand over other ground (323 tiles with a second floor): `overpass.py`.
- Undella Bay: the beach on foot; the rest and the door 782,262 to **Seaside Cave 515** need Surf.
- **Dive spots in the bay [L/O]**: four places of 3x3 tiles, kind 67 (0x43): 785-787,289-291; 800-802,275-277; 800-802,307-309; 815-817,289-291. The Abyssal Ruins are entered here with Dive. Dive (HM06) comes only from Hugh after the credits. Which spot leads to the ruins: unknown.
  **`GROUND` in aspertia.py does not know 67 and makes it dry floor in the middle of the sea: it must be `~`.**

## 3. Commands and rules that are missing

| What | Where | Need | To make |
|---|---|---|---|
| 0x154 with **25** | 458 s8 | [S] | Story.cpp:479 knows 24 only, every other number plays Castelia's ship. 25 = the flight back |
| **Partner heals you** | 533-536 | [S] | The C++ has 0x250-253, F2406, the partner in wild and double battles (`Alongside()`), **but heals nowhere after a battle**. The shared script 817 (two trainers seen at once) heals only if your own party is down and the partner won. Bianca's words promise more; where the ROM does it was not found. Proposal: heal after every battle won while F2406 is on |
| Partner over zones | 533↔534, 536 ... | [S] | she must still be there after a door and after saving and loading; 0x22E (A) only says "do not delete", harmless. To look at: bicycle and surfing beside her |
| Bianca's pictures | trainer 4 | [S] | Musharna 45, Simisear... see `tablesA.py`/trainers.json (518, 508, 619). `Alongside()` gives 0, and **she silently does not fight**, if one picture or her back (2038) is missing: rerun battle.py |
| **Boulder holes** | 370 | [O] | tiles of kind 29 (blocked). `TryPushBoulder` (Water.cpp) needs a free tile behind, so it only refuses. To make: the boulder falls in, the hole becomes floor, and this is kept |
| **Mega Evolution** | 412 | [O] | Hugh's Scrafty (Scraftinite) and Misty's Gyarados (Gyaradosite) hold stones; the C++ has no Mega. Same gap as Skyla in chapter 1; without it they fight as they are |
| Ground 67 | 240 | [S] if the bay is built | see above |
| 0x151 | 414 | [O] | picture of the Marine Tube (args 3 0) |
| 0x17A | 372 | [O] | the gate's board, sign 1,8, number 36 |
| 0x29B, 1FB, 1FC, 236, 237 | 415 | [O] | name of Join Avenue; the collector of shared 10482 |
| 0x275, 0x276, 0x262, 0x2D3, 0x265 | 413, 412 | leave out | Funfest, Hollow rivals, Nimbasa's calls (V412A, V412B, V4132) |
| 0x148 shake, 0x234 fall, 0x2D5 | 532, 534, 416 | [L] | |

Harmless: 2E 2F 30 32 4B 8B 8E 175 1DD 22D 22E 239 23F (place name).

**Looked for and not there**: every zone's weather is 0, no dark field and no Flash, no rule for heat or ash in scripts or ground, no webs, no waterfall tiles.
Whether the mountain draws a haze or ash of its own: unknown, not seen in what was read.

Traps:
- **Look 162 is a var** (V4020), here Jellicent 323 or 324; aspertia once took 162 for Rosa (chapter 1, work 2).
- 533 has 57 tiles of kind 65 (flags 0xC3) in single rows inside the rock (21,31; 31,16-22; 36-44,45 ...). They become `~`. Nobody can reach them; only see that no water is drawn there.
- 1242 s1 hides many people in a new game (F898 F900 F944 F960 F986 F683-689 ...). A test that skips it must set them by hand.

Boulder holes: 686-687,174-175 (boulder at 688,175, push west: shortcut in the north) and 688-689,251-252 (boulder at 688,254, push north: the pocket with Red Shard 692,245).
How many boulders fill a hole two tiles wide, and what the ROM saves, was not read. One boulder each is all there is.

## 4. Beside the way [O]

**Lentimas**: Center 460 with clerk 1 by badges, clerk 2 shop **25**. TM173 (item 1101) from person 9, 625,294 (F12792). Fire Stone 638,295. By the arguments of shared 2800: 608 gives TM57 (F118), 460 s2 Spell Tag (F294). 459: shared 2284 (moves; needs 0x109/0x10B, not looked into).

**Mountain**
- Person 16 in 533 (80,8): TM54 when zone 461's Habitat List is full (0x2CF, in the C++; F469). Doctor Derek, trainer 672, 43,54, heals afterwards.
- New: 533 Cameruptite 49,19 (F12654), TM192 90,57 (F12476); 536 TM174 28,7 (F12793). White 2's caves do not have them.

**Strange House**
- The girl (look 15, F898): 511 tiles 25,16-18, V4075==0 → 1; 514 tiles 17-19,19, V4075==1 → 2. Movement codes 61, 69, 70, 73 (float, appear, vanish): see that all four exist.
- 513 s1: the ball at 7,5 (F899) is the **Lunar Wing** (453); the girl appears behind you; V4073=1. It wakes Cresselia on Marvelous Bridge (263), which is [L].
- Balls: Spell Tag 510 13,10; Dusk Stone 512 23,13; TM177 569 9,1; Alakazite 570 1,10; Banettite 571 12,2; Rare Candy 572 12,2. 510 and 512 share the Dusk Stone (F1213). Wild Pokemon on the whole floor.

**Undella**
- **Misty** (new, person 10, look 8600, 740,307, F12647): trainer **856**, lv 48-50, then Gyaradosite (659). No gate before her.
- Balls: Berry Juice 709,310; Coalossalite G 724,290 (F12655); TM172 733,306 (F12791). 413: Prism Scale (F295), clerk 2 shop **12**.
- 414: V411E==0 and tiles 13,7-9: the cleaner (F947) sends you back. Opelucid (120 s12) sets V411E=1 and V4146=1: **shut until the seventh badge**. Then Hugh calls in 412 (0x155 7) and 240 (0x155 8, V4146=2): later chapter, calls.json has both.
- 416 is **Caitlin's villa** now: person 6 (F686) only says so.
- **Seasons**: summer (1) clears F678, so five guests stand in town (412 s3). Music per season: 412, 415, 416 have 1022-1025; 240, 370, 371, 373 have 1050-1053. Wild Pokemon of the bay differ in winter (Walrein, Dewgong). Pictures by season as elsewhere.
- Jellicent in the bay (person 8, 777,308 on the water, needs Surf, lv 40): Black 2 Mondays, White 2 Thursdays, once a day (F903, F2775). The battle's flags are 168 in Black 2, 200 in White 2: meaning not read.
- Balls in the bay: Splash Plate 790,309, Draco Plate 774,277, Swampertite 776,277 (F12735).

**Route 13**
- **Cobalion**: tiles 680-685,187 or 682-684,193, V40DB==0: camera, cry 638, V40DB=1. Talk (person 21, 684,190, F802): lv **50**, or 65 if met before (F302); F303 when caught; if not, 1242 s2 brings it back.
- Treasure hunter 683,237: a flute (65-69) once a day (F218, F2738). 371: Black 2 Power Lens (291), White 2 Power Band (292), F304.
- Charizardite X and Y 641/642,203 (F12753/12754). Cut trees 682,195 683,196 699,270. Hidden Grottos: signs 677/678,201 (shared 10801) and 699,173 (10802). South ledge 748-752,273.
- Tile 699,180 is kind 81: unknown.

**Trainers** (teams in `tablesA.txt`): 461: 467 468. Mountain B2: 515; 513 517 520-524 672 786 789. W2: 518; 514 516 519 521-524 672 787 788. House: 390 (570), 391 (571). 412: 378-380 (45-47), 856. 240: 313-318 (44-46). 370: 133 134 286-290 294 295 730 731 (46-48).

## 5. After the credits [L]: leave asleep

F2400 is the Champion. Chi-Yu 458 (F12678); Moltres 461 (F12621, V5055); Dialga's scene 532 (V503F==5) and grunt 853 in 533 (F12620); Heatran 534 (V4074, Magma Stone from Route 18)
with Heatranite (F12739/12740); Darkrai 513 (V503D==4) and Darkranite (F12737/12738); Cynthia and her guests 416 (V4098, spring and summer, trainer 456, music 1160);
Hugh's second battle 693-695 with HM06 Dive, and Zinzolin, 412 (V418F). They are people with flags: with the flags of 1242 set they do not show.

## 6. Things to import

- Zones: 414 is easily forgotten (its name is only "Bridge Gate", `left.py` does not count it). On 2027-01-01 someone was editing aspertia.py and 414 is in the list there; scenes.json had none of these zones yet.
- Looks: 15, 38-41, 93, 96, 115 Cobalion, 192, 215, 249, 291, 331, 332, 349 Heatran, 4407 Wingull; the hack's 8356 Ethan, 8593 Snorlax, 8600 Misty, 8580; [L] 8435 8578 8579 8621. Which are missing: end of `tablesA.txt`.
- Music: 1187 Lentimas, 1185 foot of the mountain, **1192 mountain B2 / 1191 W2**, 1193 House, 1022-1025, 1050-1053, 2458 flute. 1237 is there. Cries 143, 638.
- Faces missing: Swimmers 314-318, Black Belts and Battle Girls 523 524 730 731, Misty 856. Many Pokemon without a picture: rerun battle.py.
- Changed by Boundless: scripts of 458 461 532 533 534 536 540 513 569 570 571 412 416 240 370. **No piece of map changed**, all others as in the original.

**White 2**: other caves, music (1191), trainers and item places; 538 Flame Orb where 532 has Toxic Orb; Power Band; Jellicent; a few words in 458.
**Its caves 537-542 kept the original's wild Pokemon, lv 31-35** (Boldore, Woobat, Spoink, Skorupi, Grumpig), while Black 2's have the hack's, lv 41-44. Boundless White 2 would be ten levels too low: a decision for the user (proposal: levels +10, as `white2_wild.json` does for its pairs).

## 7. Work list

Run as `convert\test.ps1 "words" -At '..' -More '-Set=..'`. The values are made from the scripts, and every tile was checked to be floor; **none was tried**.

| # | What | Where | Test |
|---|---|---|---|
| 1 | Zones, looks, music by season and version, faces; ground 67 | aspertia.py, sound.py, battle.py | every zone loads; `-At '240,9,40'` is water all round |
| 2 | Landing | nothing new | `-At '458,9,17' -Set=40CB:1,F776:0,F777:0` |
| 3 | **Snorlax and Ethan** | nothing new; flute 2458 | `-At '461,20,8' -Set=505E:0,F12638:0,F12639:1`, walk west |
| 4 | Doors of both versions | nothing new | walk into 461's cave as Black 2: 531; as White 2: 537. Same from 412: `-At '412,6,11'` |
| 5 | **Bianca as partner**, healing | Story.cpp, BattleScreen.cpp `Settle` side | `-At '533,10,9' -Set=4120:1,F427:0,F959:0`; then a wild battle: two of yours fight, all healed after |
| 6 | The same over doors, save and load, blackout | | go on from 5 through 40,49 and back; save, load; lose once: she waits at 8,9 |
| 7 | The lair | nothing new | go on from 5 to 40,55 (V4121 2), then the door 40,49, walk north over z 18 |
| 8 | Parting | nothing new | from 5 to the door 91,9, in 536 over 26,25: No, then Yes; also back over 533 5,9 |
| 9 | Hugh, three starters | nothing new | `-At '412,49,12' -Set=40CD:0,4030:0` (1, 2), walk north |
| 10 | Gate and Route 13 to the north border | overpass.py | `-At '370,43,78'`, walk; bridges over and under |
| 11 | Flight back | Story.cpp 0x154 25; film as FFlight the other way | `-At '458,9,16' -Set=40CB:2`, talk north |
| 12 | Strange House | nothing new | `-At '462,17,30'`, walk all eleven rooms; girl `-At '511,24,17' -Set=4075:0,F898:1` east, `-At '514,18,20' -Set=4075:1,F898:1` north; wing `-At '513,7,6' -Set=F899:0`, talk north |
| 13 | Cobalion | nothing new | `-At '370,43,34' -Set=40DB:0,F802:0,F302:0`, walk north |
| 14 | **Boulder holes** | Water.cpp, saved state | `-At '370,49,15'` push west; `-At '370,48,95'` push north (Strength needed) |
| 15 | Cleaner, Misty, Jellicent | nothing new | `-At '414,12,8' -Set=411E:0,F947:0` east; `-At '412,36,20' -Set=F12647:0` north; 240 on the right weekday |
| 16 | Seasons of Undella | music, F678 | 412 with season 1: five guests; season 3: none |
| 17 | Presents | 0x151, 0x17A | `-At '371,5,6'` (Power Lens / Band); 608; Charizardites |
| 18 | Mega Evolution | battle code, its own job | Hugh's Scrafty, Misty's Gyarados |
| 19 | Story walk | story.ps1, new pieces | landing, Snorlax, Bianca to Undella, Hugh, Route 13; once as White 2 |
