# What Boundless v1.1.0 adds to Black 2

Found by comparing the two ROMs, file by file and script by script. Both have the same 318 files; the archives inside grew. The hack's own code is one new block of 150 KB in arm9 (0x21FD080 to 0x2221AF4) and a bigger ITCM block (0x1FF93A0 on); about 700 places in the game's old code jump into it.

`a/0/5/6` file N script M = a script; "bank" = `a/0/0/2` (system) or `a/0/0/3` (story) texts. "var" = a script variable; the block reads the first ones straight from 0x220C434.

State is that of main at 8ae3f0a. "Built, part N" = now in this folder's patch; **missing** = a player meets it before the third badge and it is not made.

## Met between New game and the third badge

| System | Where in the ROM | In the remaster |
|---|---|---|
| **Walking Pokemon**: the first healthy one of the party walks behind the player, jumps out of its Ball, can be talked to, has a mood | code 0x220C440 to 0x220F6xx; pictures `a/0/4/8` from 975 on (row and shiny); rules, answers, movements `a/0/7/4` 190 to 194; talk: shared script 10851, bank 407; comes out after the starter: file of zone 427 script 7; var 0x5004 to 0x5006 | Built, part 2 |
| **Level cap**: Exp. stops at 15, 21, 28, 34, 38, 45, 53, 58, 74 with 0 to 8 badges; Candies stop there too | table 0x22157F4, code 0x2215714 to 0x22157E4; var 0x5001 can raise it, but no script sets it | Built, part 1 |
| **Difficulty from the start**: Mom hands over the keys and lets choose Easy, Normal or Challenge | zone 428 script 3, bank 173 | Built, part 1 |
| ... what it does: Trainers' levels one or two lower (Easy) or higher (Challenge) | Black 2's own code 0x20185D0; how many: `a/0/1/2`, top 3 bits of the zone's 0x22 (1 up to Virbank, 2 in Castelia) | Built, part 1 |
| ... Challenge: every Trainer thinks with the AI bits 0x107 | new code 0x2219168, called at 0x2017E90 | Built, part 1 |
| **Options on Select**: Auto Run, Infinite Repel | shared script 10862, bank 440; var 0x500F and 0x5011, read at 0x1FFFEE8 and 0x1FFFF04 | Built, part 1 |
| **DexNav**: a key item from Bianca on Route 19, then an entry in the menu: who lives here, look for one of them, chains | item 431; zone 437 script 1, bank 601; code 0x22138D0 to 0x2215A00; its own save block "DXNV"; shared scripts 10201 and 10202, bank 205 | Built, part 3; without shiny Pokemon |
| **The Wii at home**: gives endless Rare Candies, Balls, Bottle Caps, Mints, Capsules, EV items, Shards; most BP; Egg Move teaching on or off | zone 428 script 6, bank 173; var 0x508A | The gifts come and Egg Moves work (part 1); the BP command (0x188) still does nothing; where BP are spent was not looked for |
| **Mints, Ability Capsule and Patch, Bottle Caps, Fresh Start Mochi** used on a Pokemon | items 749 to 771, 811, 812, 823; bank 178 | Built, part 1 |
| **Infinite Rare Candy** | item 887 | Built, part 1 |
| **Move relearner in the party menu** | code 0x2219458 to 0x2219B3C ("relearn.c"), bank 178 | Built, part 1 |
| HM moves outside of battle need only the machine, no Pokemon that knows them (Cut, Surf, Strength, Waterfall, Dive, Rock Climb) | file 1243 scripts 1, 3, 5, 7, 12, 18 | Built, part 4: the first three; the others belong to later places |
| Mr. Medal in every Pokemon Center: two commands of its own check and give the Medals | file 1276, commands 1000 and 1001 | Built, part 4 |
| Fairy type, moves to 919, abilities to 413, Pokemon to 1025 with forms | `a/0/2/1`, `a/0/1/6`, `a/0/1/8`; banks of names | Already |
| New held items, new ways to evolve | `a/0/2/4` 639 to 1178 | Already, except Mega Stones |
| Other wild Pokemon, Trainers' teams, item balls | `a/1/2/7`, `a/0/9/1`, `a/0/9/2`, file 1240 | Already (read from this ROM) |
| New people and quests: three Trainers from Kalos (zone 436), Kubfu (440), Lt. Surge and the blackout (455, 457), Pop Roxie (448), Burgh's Scizorite (488), Galactic at the pier (37), Looker (41), Pikachunite (48), Meowthite (53), sewers (500), Pledge Grove (614) | their zones' files in `a/0/5/6` | The scripts run; the Mega Stones they give do nothing yet |

## Later places or later in the story

| System | Where in the ROM |
|---|---|
| Mega Evolution: the ring from Colress, stones 639 to 728 and 850 to 880 | zone 525; code around 0x1FFB45C |
| Johto after the League: some 260 new zones, badges, texts | story banks 676 to 940, zones from 615 on, bank 495 |
| Oak in Aspertia | zone 427 script 35 |
| Rock Climb, riding on Spinarak, moving platforms | "rock_climb.c", "spinarak_ride.c", "blackthorn_platforms.c" in the block |
| Wild Pokemon that stand in the field in groups | "wild_groups.c", 0x221A8F4 to 0x221AB0C |
| Tournaments of Heroes and Leaders, new shops for BP and Shards | file 1249 and the zones' own files |
| Memories, Plates and items that change a form | items 781 to 798 and others |
| TRs, one use each | items after 887 |

## Not looked at closely

- What the 84 jumps out of overlay 36 (the field) each do; only those of the systems above were followed.
- Levels above 100 have Exp. needs in the code (0x220243C); nothing before the third badge reaches them.
