# The master plan

1 January 2027. This is the one plan. It joins the studies in `black-white/` and `regions/` with the user's decisions; where they differ, this file counts, and `regions/README.md` for what the user said.
Now: `STATUS.md`. How: `HOW-TO.md`. Look: `HD.md`, `ART.md`. What to fix: `FEEDBACK.md`. Numbers of other games are estimates unless marked "counted".

## 1. What it will be

One game, one save, one hero with whatever avatar the player likes. Choose a region, choose a version, play its story from a fresh start, become its Champion, travel on by boat or plane.

| Rule | |
|---|---|
| Look | Gamma Emerald's way: original pixel figures in a newly made pixel-art world |
| Rules | Boundless's everywhere: Pokemon, moves, Abilities, items, menus, comforts |
| Pokemon | every ordinary one in every region and version; legendaries only in their own region |
| Versions | change the theme, scenes, people and chances; a man swaps them after the story |
| Travel | any time from the port. Until you are Champion there, team and things stay where you came from. Then: global access |
| Unova | Black/White first, then Black 2/White 2, no way back. The step between them is an option found in the game; **the user designs it** |
| Every region and Orre | stays in the plan |

## 2. The road

One **B2** = all that was made from 28 December to 1 January: 146 zones, 208 map pieces, 30,664 commands. It took five long days.

| | Milestone | Size in B2 | Needs from the user | Done when |
|---|---|---|---|---|
| **M0** | Groundwork (section 3) | 0.1 | | the stand-in region can be visited and left, nothing lost |
| **M1** | Black 2 and White 2 to the credits | 1 | playing each chapter | story check runs from New game to the Hall of Fame in both versions |
| **M2** | Black and White, and with them all places the two games share | 1.5 | a Black or White ROM (own dump, English); the idea for the ending | New game starts with Black/White; moving on to Black 2 works |
| **M3** | Black 2's time after the League | 0.3 | which facilities matter | the man, both versions' legendaries, every Unova Pokemon check right |
| **M4** | Johto | 1.5 to 2 | nothing, SoulSilver is here | second real region: boat, desk, global access for real |
| **M5** | Kanto | 1.5 to 2.5, Sevii Islands 0.5 to 1 | a FireRed ROM | Champion Blue; Johto and Kanto stand side by side |
| **M6** | Sinnoh | 2 to 3 | a Platinum ROM | Distortion World, Cynthia |
| **M7** | Hoenn with the Delta Episode | 2.5 to 4 | an Emerald ROM; Omega Ruby or Alpha Sapphire for Delta's texts | Steven, then Rayquaza and Deoxys |
| **M8** | Kalos, the first made wholly by hand | 3 to 5 | X or Y | |
| **M9** | Alola, Galar, Paldea, Orre, one after the other | 3 to 7 each | their games | |
| **M10** | The common ending at sea | 0.2 | the idea approved | all regions in the game are done |

M1 to M7 are about 10 to 14 B2, M8 and M9 another 15 to 30. Nothing of a later milestone is promised on screen before it works.

**Why this order.** M1 before Black/White: the League is what unlocks the swap, global access and the ending, and all its data is here. M2 before M3: of the 312 zones left after the credits, **272 are places Black/White has too** (counted); building them once for both saves most of M3. Johto before Kanto: its ROM is here, all of it reads with our tools, and half of Kanto's maps come along. Kanto before Hoenn: it brings the translator for GBA scripts on maps we already have. Sinnoh can move ahead of Kanto if its ROM comes first.

**Always running beside it:** the user's play notes come first, then the milestone; the look (firs, hedges, lavender, lime trees, reduced floors by hand, remaining rooms); performance (section 6).

## 3. M0: groundwork, all possible today

| # | Step | Test |
|---|---|---|
| 1 | `ReadGame(Game)`: one game's files from its own folder, swapped in only when all were read | story check; ten loads in a row; files taken away: save unchanged |
| 2 | `game.json` for what is a fixed number in C++ (start, badges, bicycle tune, running shoes ...). No new `Zone == 445` in code | story check |
| 3 | Numbers in blocks: **block x 100,000 + the game's own**, added by one helper when a script uses a number | Unova's numbers stay the same |
| 4 | Save version 15: `Parked` (whole saves of other games) and `Home` of each Pokemon; `MAX_SAVE` 8 MB | `-SaveCheck`, old versions, broken pieces |
| 5 | `Access`, `Pool`, `Travel` without pictures | `-TravelCheck`: 1,000 random journeys, nothing lost or doubled |
| 6 | Stand-in region behind `-StandIn`; world map with states; desk scene; PC pages of other games | leave, begin, return, become Champion, bring the team |
| 7 | The check of all Pokemon: what Unova offers in each version, each legendary's home in one list | prints what is missing; must be empty at the end of M3 |

Steps 1 to 4 come **before** M1 goes far, as each new zone would otherwise add fixed numbers. Steps 5 and 6 may wait until the credits exist, but must be done before M2 ends.

Blocks: 0 Black 2/White 2, 1 Black/White, 2 Johto, 3 Kanto, 4 Hoenn, 5 Sinnoh, 6 Kalos, 7 Alola, 8 Galar, 9 Paldea, 10 Orre. `Game` in the save stays the games' own version number (22 White 2, 23 Black 2, 20 White, 21 Black, 7 and 8 for Johto ...); a table says which block, region, part and folder it has.

## 4. M1: Black 2 and White 2 to the credits

Counted with `convert/left.py`. The order inside a chapter comes from the scripts, not from memory.

| Chapter | Zones | Pieces to make | Commands | What is new in it |
|---|---|---|---|---|
| 1. Sixth badge: Chargestone Cave, Mistralton, Route 7, Celestial Tower | 18 | 26 | 3,035 | floating stones, the runway and cargo plane, Skyla's Gym |
| 2. Seventh badge: Lentimas, Strange House, Reversal Mountain, Undella, Lacunosa, Village Bridge, Opelucid | 73 | 76 | 9,931 | the flight, moving furniture, a mountain that differs by version, Drayden's Gym, the frozen city |
| 3. Eighth badge: Marine Tube, Humilau, Route 21 | 10 | 16 | 2,014 | the glass tunnel, town on the water, Marlon's Gym |
| 4. Team Plasma's finale: Seaside Cave, Plasma Frigate, Route 22, Giant Chasm | 30 | 58 | 4,555 | the flying ship, Kyurem, its fusion, Ghetsis |
| 5. League: Route 23, Victory Road, the Four, Iris, credits | 26 | 55 | 2,077 | four rooms, Hall of Fame, credits |
| **All** | **157** | **231** | **21,612** | |

Also in M1: Mega Evolution (Boundless gives the ring on Route 4 already, and Delta needs it later); the last moves and Abilities met on the way; White 2's own Route 4, frigate doors and market rooms; the title's other Kyurem; the story check played as White 2 as well.

**How a chapter is made**
1. Convert its zones; walk them in the ROM's own models. 2. Run its scripts; add missing commands; play the scenes with the original beside them. 3. New models by kind, not by piece; both seasons and night looked at. 4. Battles, Gym, trainers, wild tables, shops, medals. 5. Camera, sound, staging of the big scenes. 6. Checks (section 6), pictures, commit, notes. 7. The user plays it; notes are worked off before the next chapter starts.

## 5. The later milestones

### M2 Black and White
- First slice: Nuvema to the Trio Badge, 33 zones. First thing on a new dump: `black-white/data/probe.py`.
- Then Castelia to Opelucid on places that mostly exist; every Gym comes from the Black/White ROM. New: N's scenes, the three Striaton leaders, both dragons, N's Castle.
- Original species and teams keep the character of each place; wild tables are widened so that every ordinary Pokemon is there (`regions/data/`, section 5). Rotation and Triple Battles become double ones at first.
- Moving on: Black is parked whole; Black 2 starts fresh with the same name and avatar. Old friends come back after the sequel's Champion. Memory Link scenes are answered from the real Black save.
- New game then shows region, then Black or White. Black 2 cannot be chosen first.

### M3 After the League
The man and his swap are built. To do: each version's one-time gifts and legendaries once each; N, Tournament, Black City and White Forest, Treehollow and Tower, Abyssal Ruins, chambers, Boundless's own additions (265 zones from number 615 on, not yet looked at). Battle Subway, Musical, Pokestar Studios and Entralink only if the user wants them.

### M4 Johto
Proof first: New Bark Town and Route 29 with the ROM's own models and a rival scene running in `Story.cpp`. Other games' scripts are **translated into the commands `Story.cpp` already runs**; no second interpreter. Three times of day for wild Pokemon.
Its second half, Kanto three years on, belongs to Johto's journey as in the original: same team, no desk.

### M5 Kanto
FireRed's story, people and teams on HeartGold/SoulSilver's land; the same zones have an earlier state. About 80 rooms are made after FireRed: Cinnabar, Pokemon Tower, Safari Zone, Rocket Hideout, Silph Co., S.S. Anne. The Sevii Islands follow as their own step.

### M6 Sinnoh
Platinum. Diamond and Pearl are the two themes with their own chances; Platinum's look is earned. The Distortion World is a scene of its own.

### M7 Hoenn
Emerald's maps and scripts as the base, Ruby or Sapphire as the version. **Steven is Champion and Wallace leads Sootopolis**, as in Ruby and Sapphire, so those scenes come from there and Steven's later battle in Meteor Falls goes. Rayquaza flies off in the main story and is caught in the Delta Episode, which is staged by hand.

### M8 and M9 From Kalos on
The games give the plan (where one walks, who stands where, what happens); maps, people and scenes are made by us. First a trial: one town and one route of Kalos as walkable plain boxes, then finished, to measure the work. Pokemon need nothing: all 1,025 have battle pictures in Boundless. People: reuse by colour and head, 60 to 120 new ones a region.
Size of the open lands (Wild Area, Paldea) is decided after that trial, with the user. In Orre one plays Wes's and Michael's part with one's own hero; its stolen legendaries go home to their region at the end.

### One story over all
The original stories stay as they are. Everywhere one is treated as a beginner until Champion; no line has to change for that. The clerk at every port, Wren, is the thread: few short scenes that hang on the number of titles, an end at sea. Details: `regions/story/`. Names and scenes of it are drafts until the user likes them.

## 6. Quality, for every step

| Check | When |
|---|---|
| `story.ps1`, 0 wrong | every chapter; both versions where scripts ask for it |
| `-SaveCheck`, and a copy of the player's own save | every change of the save |
| `-DexCheck`, battle checks | tables or rules changed |
| `hitch_check.ps1`, `gpu_cost.py` | new places; no place above 7 ms of GPU work at 3440x1440 on the user's card (today 5.5 to 6.7) |
| Pictures looked at: day, night, four seasons, both themes | every new place or screen |
| No ROM content in git; the player's save and settings untouched | always |
| Commit after every finished, checked change | always |

Never: smooth "AI" models, glare, sounds on menu moves, a hero other than the chosen avatar, a trailer before the user asks.

## 7. Decisions made here (the user may turn any of them)

| Question | Decided | Why |
|---|---|---|
| Legendaries of other regions in Unova (at least 83) | each stays until its region is playable, caught ones are kept | none is ever out of reach |
| Leaving a region unfinished | allowed from its port on; its team waits there | the user's own words; nothing can break |
| Black 2 after Black | its access is closed until its own Champion | else a strong team walks through it |
| With access | no level cap, opponents not raised | reward; rematches can come later |
| Pokedex | one for each region, and a page for the world | scripts give rewards by number |
| Collecting from the first game | after the sequel's Champion, through the same PC pages as all regions | one mechanism instead of two |
| HMs, key items, badges | never travel | scripts ask for them |
| Man who swaps | stays in Aspertia's Pokemon Center; the same man in each region's first Center | easy to find |

## 8. Risks

| Risk | Answer |
|---|---|
| The size: M1 to M9 are 25 to 40 times what exists | each milestone is a finished game by itself |
| New places look worse than the first ones, for speed | the user plays each chapter before the next |
| Scenes moved from one game's map to another's (Kanto) | doors, signs and counters as marks, the rest by hand; tried on Pallet Town first |
| Scripts ask for devices we leave out (C-Gear, phone, Pokeathlon) | the log lists what is left out in each zone; the scene is played, the device is not |
| One save for everything breaks | whole games parked, two copies, tests with random journeys |
| The graphics card | a fixed limit for each place |

## 9. Still open, only the user can say

1. Where and how the player agrees to move on from Black/White (before the end of M2).
2. ROMs: Black, FireRed, Emerald, Platinum and SoulSilver are here (1 January 2027). Later: Omega Ruby, as a decrypted .3ds.
3. Facilities worth having: Battle Subway, Tournament, Musical, Pokestar, Frontiers, Contests.
4. Whether they like Wren and the end at sea.

## 10. Next

M0 is done (1 January 2027). Chapters 1 and 2 of M1 are built: the user plays them (`Play chapter 1.bat`, `Play chapter 2.bat`), their notes come first, then chapter 3, on from Opelucid.
