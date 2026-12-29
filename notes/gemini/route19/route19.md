# Route 19, Floccesy Town, and Floccesy Ranch

Findings from `Boundless Black 2 v1.1.0.nds` and `Source/Remaster` (`Story.cpp`, `RemasterGame.cpp`). Full JSON output is in `extracted/route19/`.

## 1. Zones (11 zones found by name and door links)

| Zone | Name | Size | Matrix & chunks | Out/In | Doors -> zone:door | Music (Spr/Sum/Aut/Win) |
|---:|---|---|---|---|---|---|
| 437 | Route 19 | 64x32 | m0: (1,21)=281, (2,21)=282 | Out | d0 -> 438:1 | 1176 / 1177 / 1178 / 1179 |
| 438 | Aspertia Gate | 32x32 | m12: (0,0)=826 | In | d0 -> 427:0, d1 -> 437:0 | 1065 |
| 439 | Floccesy Town | 32x64 | m0: (3,20)=284, (3,21)=283 | Out | d0->443:0, d1->441:0, d2->442:0, d3->440:0, d4->614:0 | 1186 |
| 440 | Floccesy Town (Alder's House) | 32x32 | m259: (0,0)=975 | In | d0 -> 439:3 | 1186 |
| 441 | Floccesy Town (House) | 32x32 | m261: (0,0)=977 | In | d0 -> 439:1 | 1186 |
| 442 | Floccesy Town (House) | 32x32 | m261: (0,0)=977 | In | d0 -> 439:2 | 1186 |
| 443 | Floccesy Town (Center) | 32x32 | m13: (0,0)=827 | In | d0 -> 439:0 | 1060 |
| 444 | Floccesy Ranch (Gate) | 32x32 | m0: (4,19)=285 | Out | d0 -> 445:0 | 1176 / 1177 / 1178 / 1179 |
| 445 | Floccesy Ranch | 64x64 | m255: (0,0)=617, (1,0)=619, (0,1)=618, (1,1)=620 | Out | d0 -> 444:0 | 1188 |
| 600 | Floccesy Town (Memory Link) | 32x32 | m401: (0,0)=1044 | In | none | 1095 |
| 614 | Pledge Grove | 32x64 | m414: (0,0)=821, (0,1)=822 | Out | d0 -> 439:4 | 1075 |

Zone 438 is already in `aspertia.py` (`parent=437`). Zone 600 (`parent=439`) is a doorless cutscene room (inferred: Memory Link flashback). Zone 446 (Route 20) sits on matrix 0 between 439 and 444.

## 2. Story in order (leaving Aspertia City until the first gym reopens)

Before leaving Aspertia City (427), `then` script 6 leaves person 6 blocking door 4 to the Gym (436) whenever `var 16545 >= 2` and `var 16552 == 0`.

1. **438, script 2** — Trigger at (1,11) 7x1, `var 16608 == 0`: Gatekeeper gives Potion (item 17 via shared 2805). Sets `var 16608 = 1`.
2. **437, script 1** — Trigger at (19,27) 5x1, `var 16547 == 0`: Bianca runs catching demo (`CallCaptureDemo`), gives DexNav (item 431 via 2805). Sets `var 16547 = 1`, `var 16545 = 8`; sets flags 987, 743, 744; resets flags 739, 740, 803.
3. **437, script 2** — Trigger at (59,21) 1x6, `var 16547 == 1`: Alder jumps down cliff, inspects starter (`var 16432`). Sets `var 16547 = 2`, flag 738.
4. **439, script 3** — Trigger at (12,54) 1x4, `var 16549 == 0`: Alder greets player. Sets `var 16549 = 1`. (`first` script 1 also repositions Alder via `ObjInitNPCGPosition` while `var 16549` is 1..3.)
5. **439, script 4** — Trigger at (16,30) 3x1, `var 16549 == 1`: Alder sends player via Route 20 (446) to Floccesy Ranch to deliver the second Town Map. Sets `var 16549 = 2`. (In 446, script 1 blocks the Virbank path while `var 16555 == 0`.)
6. **445, script 3** — Trigger at (41,45) 1x2, `var 16551 == 0`: Rival Hugh battles (`CallTrainerBattle` 166/167/168 by starter), owners arrive missing Herdier, player delivers Town Map, Hugh gives Potion (item 17 via 2805). Resets flag 727; sets `var 16551 = 1`.
7. **445, script 4** — Trigger at (21,33) 3x1, `var 16551 == 1`: Hugh walks north. Sets `var 16551 = 2`.
8. **445, script 5** — Trigger at (23,11) 1x3, `var 16551 == 2`: Hugh gives Parlyz Heal (item 22 via 2805). Sets `var 16551 = 3`.
9. **445, script 6** — Triggers at (43,12) 1x2 or (41,14) 2x1, `var 16551 == 3`: Hugh hears Herdier and spots Team Plasma. Sets `var 16551 = 4`.
10. **445, script 7** — Trigger at (50,24) 3x1, `var 16551 == 4`: Grunt flees and drops TM21 (item 348 via 2805), Herdier returns. Sets `var 16551 = 5`, `var 16549 = 3`, flags 728, 729.
11. **439, script 6 or 7** — Triggers at (16,27) 4x1 or (16,30) 4x1, `var 16549 == 3`: Alder invites player into his house (440). Sets `var 16549 = 4`, flag 731.
12. **440, script 3** — `when` on `var 16550 == 0`: Alder runs battles against School Kids Seymour and Cassie, heals party, says Cheren is back at Aspertia Gym. Sets `var 16550 = 1`, `var 16549 = 5`, `var 16547 = 3`; resets flag 730.
13. **439, shared script 10637** — `when` on `var 16549 == 5` when exiting 440: Mr. Medal and Alder give Medal Box (item 627 via 2805) and first Medal. Sets `var 16549 = 6`, `var 16552 = 1`, `var 16542 = 1`, flags 267, 730, 731. **Gym reopens**: in 427, `var 16552 >= 1` makes `then` script 6 move person 6 off door 4 to (36,741) and updates sign 17 / NPCs 11, 31.
14. **437, script 7** — Trigger at (58,21) 1x6, `var 16547 == 3` (on return south): Alder gives 5 Oran Berries (item 155 via 2805). Sets `var 16547 = 4`, flag 738.

## 3. Script commands used in this story arc not yet in Story.cpp

Counts are static occurrences across the 14 story steps above (including `RTCallGlobal` 2805). `Story.cpp` skips any command present in `commands.json` (`default:` logs "left out") and only halts on unknown opcodes (none appear in the main story arc). Therefore **no command below halts the script VM**, though skipping `ObjInitNPCGPosition` misplaces Alder and skipping `CallCaptureDemo` omits the catching tutorial.

| Num | Hex | Name | Ops | Count | What it must do | Story stops? |
|---:|---|---|---|---:|---|---|
| 46 | 0x02E | ActorsPauseAll | - | 14 | Pause idle NPC wandering | No |
| 47 | 0x02F | ActorsUnpauseAll | - | 14 | Resume NPC wandering | No |
| 48 | 0x030 | FinishAllEvents | - | 14 | End field event state | No |
| 166 | 0x0A6 | SEPlay | A | 8 | Play sound effect | No |
| 168 | 0x0A8 | SEWait | - | 8 | Wait for sound effect | No |
| 297 | 0x129 | BMHndAudioVisualAnimPlay | AA | 6 | Play building/door anim | No |
| 298 | 0x12A | BMHndAnimWait | A | 6 | Wait for building anim | No |
| 319 | 0x13F | EvCameraInit | - | 6 | Save camera state | No |
| 321 | 0x141 | EvCameraUnbind | - | 6 | Detach camera from player | No |
| 322 | 0x142 | EvCameraRebind | - | 5 | Reattach camera to player | No |
| 50 | 0x032 | LastKeyWait | - | 4 | Wait for A/B after text | No |
| 75 | 0x04B | MessageWaitAdvance | - | 4 | Wait for message advance | No |
| 169 | 0x0A9 | MEPlay | A | 4 | Play musical fanfare | No |
| 171 | 0x0AB | PVPlay | AA | 3 | Play Pokemon cry | No |
| 172 | 0x0AC | PVWait | - | 3 | Wait for Pokemon cry | No |
| 295 | 0x127 | BMCreateHandleByGPosition | VAAA | 3 | Bind door/prop handle | No |
| 296 | 0x128 | BMReleaseHandle | A | 3 | Release door/prop handle | No |
| 123 | 0x07B | ActorJumpToGPosition | AAAA | 2 | Arc actor jump to x,y,z | No (Alder stays on cliff until deleted) |
| 140 | 0x08C | CallTrainerLose | - | 2 | Handle trainer loss/blackout | No (`CallTrainerBattle` stubs win) |
| 142 | 0x08E | CallTrainerBattleEnd | - | 2 | Clean up trainer battle | No |
| 152 | 0x098 | BGMPlay | H | 2 | Play BGM track | No |
| 158 | 0x09E | BGMChangeMap | - | 2 | Restore zone BGM | No |
| 187 | 0x0BB | ItemGetPocket | AV | 2 | Write item's pocket ID | No (uses fallback text in 2805) |
| 473 | 0x1D9 | ObjInitNPCGPosition | AAAAA | 2 | Set NPC spawn x,y,z in `first` | No (Alder spawns at wrong end of 439) |
| 159 | 0x09F | BGMPlayPush | A | 1 | Push & play BGM track | No |
| 170 | 0x0AA | MEWait | - | 1 | Wait for fanfare | No |
| 373 | 0x175 | CallWildBattleEnd | - | 1 | Clean up wild/demo battle | No |
| 377 | 0x179 | CallCaptureDemo | - | 1 | Run Bianca's catching demo | No (demo skipped) |
| 411 | 0x19B | PlayFieldEffect | A | 1 | Play field visual effect | No |
| 557 | 0x22D | FieldEffect | A | 1 | Play item/field effect | No |
| 610 | 0x262 | HollowRivalSetValue | HH | 1 | Init Hollow/rival state (inferred) | No |
| 620 | 0x26C | WordSetMedalName | BA | 1 | Format medal name token | No (`{w1}` stays unreplaced) |
| 622 | 0x26E | MedalGetCount | BV | 1 | Read medal count into var | No |
| 625 | 0x271 | MedalAcknowledge | AA | 1 | Unlock/record medal | No |
| 670 | 0x29E | MedalGetFieldEffectID | AV | 1 | Get medal effect ID | No |
| 737 | 0x2E1 | MedalDiscoverInitial | - | 1 | Init medal tracking | No |

Side scripts in the 11 zones also use missing commands (notably `TrainerSayMessage`, `TrainerGetMessageTypes`, `ActorGetTrainerID`, `CheckPlayerFormModel`, `PlayerSetSpecialSequence`, `CallWildBattle`, `CallSeasonBanner`) plus Boundless plugin opcodes `1003` (zone 614 script 1) and `1000, 1001, 1005, 1006` (Pokecenter shared scripts 10635, 10638, 10105, 2106), which DO halt those individual side scripts in `Story.cpp`.

## 4. Trainers

Prize money byte is raw `money` from `a/0/9/1` (inferred formula: `money * 4 * max_level`). All listed trainers have `reward = 0` (no prize item).

| Zone | Person | Sight | ID | Class & Name | Team (Species Lv) | Script |
|---:|---|---:|---:|---|---|---|
| 445 | 0 (Hugh) | — | 166/167/168 | Rival (story) | Scraggy 7, Yamper 6, Tepig/Oshawott/Snivy 8 | z445 s3 |
| 445 | 6 | 2 | 180 | Youngster Kenny | Yungoos 7, Alolan Rattata 7, Bunnelby 8 | sh3180 |
| 445 | 4 | 3 | 181 | Lass Molly | Cottonee 6, Skitty 6, Spritzee 7 | sh3181 |
| 445 | 5 | 2 | 182 | Janitor Orville | Trubbish 7, Shellos 7, Mareep 8 | sh3182 |
| 440 | 1 | — | 169/747/749 | School Kid Seymour | Snivy: Bonsly 9, Silicobra 9, Panpour 10; Tepig: Magnemite 9, Grubbin 9, Pansage 10; Oshawott: Rolycoly 9, Hippopotas 9, Pansear 10 | z440 s3 |
| 440 | 0 | — | 170/748/750 | School Kid Cassie | Snivy: Snom 8, Pikipek 8, Pansear 9; Tepig: Phanpy 8, Nacli 8, Panpour 9; Oshawott: Dedenne 8, Plusle 8, Pansage 9 | z440 s3 |
| 440 | 2 (postgame) | — | 582 | Trainer Alder | Hawlucha 74, Bouffalant 74, Kleavor 75, Annihilape 75, Pinsir 75, Volcarona 76 (held items) | z440 s4 |

## 5. Wild Pokemon per zone

All four encounter zones (`437`, `444`, `445`, `614`) have single `all_year` tables (no seasonal species differences); `438, 439, 440, 441, 442, 443, 600` have no encounters (`0x1FFF` / `0xDFFF`).

- **437 (Route 19, enc 128)**: Grass / Shaking Grass (rate 1/1): Patrat 2-3, Fletchling 2-3, Skwovet 2-4, Purrloin 2-4, Smoliv 2-4, Galarian Zigzagoon 2-4, Pawmi 3-4, Cutiefly 3-4, Rockruff 3-4, Paldean Wooper 3-4, Pancham 4, Flabébé 4. Surf / Rippling (10/1): Basculin, Wiglett, Arrokuda, Dewpider, Tadbulb (5-15). Fishing / Rippling (50/1): Poliwhirl 40-50, Basculin 40-50, Barrskewda 45-55, Drednaw 45-55, Dhelmise 50.
- **444 (Floccesy Ranch Gate, enc 44)**: Surf / Rippling (10/1): Marill, Psyduck, Wooper, Ducklett, Lotad (5-15). Fishing / Rippling (50/1): Golduck 40-50, Azumarill 40-50, Quagsire 45-55, Swanna 45-55, Ludicolo 50. (No grass slots.)
- **445 (Floccesy Ranch, enc 45)**: Grass / Shaking Grass (rate 2/1): Lillipup 4-6, Wooloo 4-6, Mareep 5-7, Pidove 5-7, Psyduck 5-7, Yamper 5-7, Azurill 5-7, Bunnelby 5-7, Riolu 6-8, Skitty 6-8, Eevee 7-8, Miltank 7-8. Surf / Fishing: same as 444.
- **614 (Pledge Grove, enc 135)**: Grass / Shaking Grass (rate 1/1): Pachirisu, Wurmple, Venipede, Ekans, Plusle, Minun, Murkrow, Hisuian Voltorb, Galarian Farfetch'd, Nymble, Poltchgist, Farfetch'd (all 4-6).

## 6. Movement codes the remaster lacks

- **Script `ActorCommandExec` (ROM code -> adjusted `C` in `RemasterGame.cpp::Act`)**:
  - `100` (`C=98`, 3x total; 1x in step 14 `z437 s7` Alder, also `z440 s4`, `sh2100`): emote/nod or bow (inferred).
  - `154` (`C=152`, 9x in shared item-ball scripts `7001..7323`): player special-form pickup pose (inferred).
  - `101` (`C=99`, 3x in trainer scripts `3180..3182`): trainer alert/spot reaction (inferred; `Act` checks `101` instead of `99`).
  - `102` (`C=100`, 1x in `sh2100`), `104` (`C=102`, 1x in `sh2100`), `65` (`C=65`, 1x in `z600 s1`, likely 48-frame wait, inferred).
- **NPC `people` movement types** (not in `aspertia.py` `WAYS` / `walks`): `39` (445 p13 Mareep), `40` (445 p12 Mareep), `42` (445 p4 Lass Molly, patrolling trainer). Also `14..17` (face-locked U/D/L/R) work via `facing` without `WAYS`.

## 7. Whatever else would break

- **No doors between Matrix 0 zones**: Walking `437 -> 439 -> 446 (Route 20) -> 444` crosses chunk seams on Matrix 0 with no `door` entries (`RemasterGame.cpp` only transitions via `Doors` or `Move()`).
- **Shared map pieces**: `441` and `442` share matrix 261 / piece 977 (also used by 449, 451); `443` shares matrix 13 / piece 827 (18 zones); `438` shares matrix 12 / piece 826 (14 zones).
- **Seasons**: Zones `437, 439, 444, 445, 614` use `area 214` (`sets[214]`), which holds seasonal flower/snow/leaf textures (`kisetu_hana`, `kisetu_yuki`, `54ochiba01c`); `aspertia.py` drops all-transparent seasonal textures, and `Story.cpp` has no season switching (`RTCGetSeason`, `CallSeasonBanner`).
- **Heights and split tiles**: Walkable heights span `0.50..7.00` (437), `1.00..2.00` (439), `1.50..2.00` (444), `1.50..3.00` (445), `0.00..5.00` (614). Zone `445` has 27 walkable split-height tiles (`sh & 3 == 2`); `aspertia.py` keeps only `s1, o1` (~`2.25`). `Story.cpp` `0x6D` (`ActorSetGPosition`) ignores `Y`.
- **Ledges, tall grass, water, and tile behavior numbers**: `RemasterGame.cpp` only reads bit 16 (`blocked`). It ignores `kind & 0xFFFF`, breaking:
  - **Tall grass (`4`, `hi=36`)**: 137 tiles in 437, 330 in 445, 57 in 614 — no wild encounters trigger on step.
  - **Water (`61` `hi=86`, `63` `hi=22`)**: 68 tiles in 437, 139 in 445 have bit 16 = 0 (`blocked='.'`), so the player can walk onto water! (`65` shoreline has bit 16 = 1.)
  - **Ledges (`114` east, `115` west, `117` south, `hi=1`)**: bit 16 = 1 (`blocked='#'`), so one-way jumps act as solid walls (4 tiles `115` in 437; 3 `114`, 4 `115`, 10 `117` in 445).
  - Other behaviors seen: `0` (ground), `1` (wall), `2`/`30` (`hi=136`, puddles/soil/alcove, inferred), `3` (path), `31` (outdoor ground), `212/214/216/219/222/223` (indoor mats/doors/PC).
- **Other gaps**: Field trainer sight (`type=1, 6` in 445) is ignored; `CallTrainerBattle` / `CallFriendlyShopBuy` are stubs; items `>= 639` (`TM186` 1114, `Rusted Sword` 774) lack icons; `nds.py` `text()` unpacks `0xF100` at 15 bits instead of 16 bits, garbling compressed trainer names in `extracted/data/trainers.json`.

## Summary & Verification

- **Main numbers**: 11 zones (`437..445, 600, 614`), 15 doors in those 11 zones (22 checked with zone 427), 14 story steps to reopen Aspertia Gym, 36 missing `Story.cpp` commands in the story arc (0 fatal), 13 trainer entries (7 distinct NPCs/encounters), 4 wild encounter tables, 6 missing script movement codes + 3 missing NPC movement types, 11 ground items (9 balls, 2 hidden).
- **Checked**: `route19.py` verified zone 427 (`people`, `doors`, `signs`, `triggers`, `first/then/when`, `blocked`, `height`, script bytes, texts) matches `extracted/game/scenes.json` and `story.json`; all 22 doors (15 in target zones + 7 in zone 427) target valid zones and door indices; all non-plugin scripts parse cleanly to branch ends (`1003` in 614 s1 and `1000,1001,1005,1006` in Center shared scripts are Boundless plugin ops).
- **Not established**: Runtime behavior of Boundless plugin opcodes (`1000..1006`), exact animations of movement codes `65, 100, 101, 102, 104, 154` and NPC types `39, 40, 42`, and exact meaning of tile behaviors `2` and `30` (marked inferred).
