# Where it stands (1 Jan 2027)

## 1 January 2027, night: chapter 2, Lentimas Town to the frozen Opelucid City (M1 in PLAN.md)
- **New zones**: Lentimas, Reversal Mountain, Strange House, Undella, Marine Tunnel's gate, Route 13, Lacunosa, Routes 12 and 11, Village Bridge, Opelucid and its Gym. Facts: `notes/chapters/2/`. Story pieces 36-46 in `convert/story.ps1`, each run and right. Piece 43 found that Opelucid and Route 7's trade house could not be saved in (people whose look a variable tells): mended in `Menus.cpp`.
- New: the flight back, the frigate's film over Opelucid (`FIce` in `Castelia.cpp`, `convert/frigate.py`), the city before and after the ice (`only`, `white` and `changed` in scenes.json), the Gym's dragon heads (`Dragons.cpp`, `-DragonCheck`), Village Bridge as a second floor, friends who heal, boulders into holes, Mega Evolution (`BattleMega.cpp`, `convert/megas.json`, `-MegaCheck`; no Mega pictures or cries exist in our files, the usual ones stay).
- All these places have new models (`art/models/land_*.py`, `opelucid.py`, `strange.py`, `undella.py`, `lentimas_town.py`, `village_bridge.py`).
- **Not yet**: triple and rotation battles (fought as single ones), voices of Village Bridge's music (0xA3-0xA5), White 2's houses in Opelucid and its Black City, tune of the frozen city when one comes back, cry 1495, light of the bridge's lamps on the ground, map84 (Route 13's edge at Lacunosa) still old, firs green in winter. Not played: White 2's side of the chapter, the Gym's right side.
- One import or game killed by a time limit no longer stops the others (`hd.py` holds a file lock that Windows frees).

## 1 January 2027: chapter 1, Chargestone Cave to the sixth badge (M1 in PLAN.md)
- **17 new zones**: 195-197 cave, 107-112 Mistralton, 337 Route 7, 338-342 Celestial Tower, 343/344 houses. Facts from the ROM and the order of the story: `notes/chapters/1/`. Story pieces 30-36 in `convert/story.ps1`.
- New: floating stones (`Stones.cpp`, `convert/stones.py`), the Gym's wind (`Wind.cpp`, `convert/wind.py`), the bell (commands 0x127-0x12A), the flight (`FFlight` in `Castelia.cpp`, test word `PreviewFlight`), pages of the PC for other games' boxes, the port's desk (`Port.cpp`, stand-in region only).
- After the flight the way ends with a message: Lentimas Town is chapter 2.
- **Grey surfaces at random**: `unreal_import.py` gave MPC_FieldWind new ids at every import, and the HD materials kept the old ones; the shader cache hid it in some starts. Now the collection is left as it is. If its parameters ever change, raise `VERSION` in `hd_import.py`. Look for "Failed to compile Material" in a game's log.

## 1 January 2027: groundwork for more than one game (M0 in PLAN.md)
- **One game's files** (`Games.h`, `Games.cpp`): `ReadGame(Game)` reads scenes, story and `game.json` from `extracted/<folder>`; all of them, or nothing changes. Numbers are block x 100,000 + the game's own (`Mine`, people `Ours`); Unova's sequels are block 0. What else a game owns (trainers, wild tables, town map, shops) still comes from Unova: to do with Black.
- **Save version 15**: `Parked` (whole saves of other games) and `Home` of each Pokemon. A parked save that is broken is kept and only closes its region. Files of the saved game missing: no Continue, and nothing is written.
- **Journeys** (`Regions.cpp`): `Access`, `Travel`, `Depart`, `Pool`, `Across` (PC to PC). Every journey counts all Pokemon, things and money before and after. Checks: `-SaveCheck`, `-TravelCheck`.
- **Stand-in region** (`convert/standin.py`, game 250, block 99): three places of Driftveil under new numbers, only for tests.
- **All Pokemon** (`convert/all_pokemon.py`, `convert/legends.json`): what each version offers today and in the whole ROM. Nowhere in Black 2: Torkoal and Turtonator. Still to make: 12 ways of evolving. Solosis has no picture, so White 2 keeps Gothita on Route 5.
- ROMs here: Black, FireRed, Emerald, Platinum (`roms/`, never in git), SoulSilver (beside the original project).

## 31 December 2026, evening: a new look for all of it ("very AI" -> made by hand)
- The user rejected the smooth, bevelled look. Now: pixel-art surfaces at one pixel size on sharp simple forms, "The look" in `notes/HD.md`. Pictures: `art/textures/pixel.py` -> `px/`. All models were rebuilt with it. The user has not judged it yet.
- Everything again: every script in `art/models` that has a `__main__`, `terrain.py` for all maps (about 3 minutes with 7 Blenders), then `convert/hd.py` (about 25 minutes for all).
- Pause menu: **Debug** (`PlayDebug` in `Options.cpp`) chooses season and time of day, seen at once; not kept in the save. It took the place of the tests' "Wild battle" cell.
- No snow in rooms. The border of snow is drawn in pixels (M_HD). Stairs one above the other are separate flights (`steps()`), smoke is `hd_smoke` + M_HD_Smoke.
- Still of the old kind: firs, Castelia's lime trees, hedges, lavender (single modelled leaves), and the patterned floors that are reduced from their paintings instead of drawn.

## 31 December 2026: every asset made anew (Gamma Emerald's way)
- All land, buildings, rooms, objects and battle stages are new models with painted textures; people and Pokemon stay the ROM's pixel sprites. Contract, names, how to make and import one: `notes/HD.md`; models `art/models`, textures `art/textures`, land rules `terrain.py` + `land_*.py`.
- Import: `python -X utf8 convert/hd.py` (only what changed; run it again until "0 problems": a game that is open holds its files). Do NOT build the C++ while it runs. The game takes a new model when there is one (`ModelPath`), else the ROM's.
- Seasons and evening light are in the materials (`MPC_Season`, `seasons.json`), in battles too. Skies and ground circles: `convert/sky_hd.py` (again after a whole `unreal_import.py`).
- Weak: ways seen from behind in Castelia's zone 28, pipes in Virbank Complex, `c3_kanban/common/saku` are still reliefs. Rooms 981, 715, 1014 and map622 are at the limit of 150,000 triangles.
- Checked: whole story run (29 of 29), about 100 fps at 3440x1440. The trailer waits until the user asks for it.

## 31 December 2026, night: six areas at once
- **Attacks** (`MoveShow.cpp`, `BattleFieldFx.cpp`): sizes follow attacker and target; streams, beams, bolts, falling rocks, quakes and cuts fill the way, light and debris on the hit.
- **Held items** (`BattleItems.cpp` and others): Leftovers, Life Orb, Choice items, type items, Gems, Exp. Share, Amulet Coin (`Rich`) and more; Cursed Body. Not yet: Mega Stones, Red Card, Eject Button.
- **The field** (`Living.cpp`): doors open and close (26 of 51 outdoor doors have a model for it), Pidove, moths, fireflies, petals and leaves, prints in sand. Not yet: footsteps by ground.
- **Edges**: Castelia's zones go on past their ends; `Build` leaves out models that the ROM forgot in empty squares (drawbridge). 437, 445, 96, 457 and 489 have small open corners.
- **Story**: the stalls at Driftveil and the Tournament sell (`convert/story_shops.py`) and answer across the counter; massage and the Petilil trade work.
- **Menus**: bag, summary and save panel in black and aqua. Party and boxes are still dark grey.

## 30 December 2026, night: walkways, backs, throws, two battle buttons
- **Heights stop the player** (`Reach`, `STAIR` 1.05 tiles a step, as the ROM and the story's walks): no more walking up on Virbank Complex's walkways, only by stairs. Where one way goes over another (its pipes, Virbank's bridges) the ROM has a second floor: `convert/overpass.py` -> `extracted/game/over.json`, `Bridges`, `FFigure::bOver`. Only where the two floors differ in height: else it swallowed the way out of Virbank Complex. The pipes are walked along on top; sideways off them one hops down into the gardens (`Alight`), which have no other way in. Trainers no longer see up or down a wall. Under a pipe a figure is set back in depth (`Under` in M_Sprite), so that no head comes through.
- **Avatars from behind** (`convert/throwers.py`): all 17 are the ROM's own back pictures; Ethan, Lucas, Brendan, Dawn and May wear their clothes on Red's, Leaf's and Lyra's. So all have the ROM's real throw (31 pictures), and stand so on the title screen: near the camera, so that the screen ends where the ROM's picture does. Nothing is drawn under them (hand-drawn legs were tried and refused). The old redrawn backs in `trainers.py` are gone.
- **Sizes on the title**: each of the team by its height in the Pokedex (`Size` in `Title.cpp`, a narrowed scale), the wide ones shared out between the sides. In battle and while evolving too (`CmOf`, `Tall` in `BattleScreen.cpp`, used by `Evolve.cpp`): a gentler scale on the near side, so that the head stays under the plate. Test: `-Wild=595` chooses the wild one.
- **Battle**: the upper button (R) at the commands runs from a wild battle, option QUICK RUN; its sign stands on RUN, which is seen going down first (`Fleeing`); the left one (C) uses the last item again (`Shortcuts`, `UseLast`): on the same Pokemon if it helps there, else on the one that is out.
- **Habitats are in the DexNav** now (L1/R1, tab HABITAT), no longer a tab of the Pokedex. A Pokedex page has a button (upper one) that shows the places where this Pokemon lives (`Nature.Only`).
- Options: the avatar is seen whole, in a window over the rows.

## 30 December 2026, evening: catching and the Pokedex entry
- Catching was made anew (`Catch.cpp`): the Ball that is used is the one seen, in all 26 kinds (`convert/balls.py`, after shop.py: item pictures into `extracted/balls`, colours into `extracted/game/balls.json`). A new kind gets its own scene, `DrawRegister`. Test word `PreviewThrow:3,2`: a Great Ball that shakes twice; `,3` holds.
- A Pokemon keeps the Ball it was caught in (`FMon::Ball`, saves version 13) and comes out of it. `FBattle::Rate`: what each Ball does; the ones made of Apricorns are plain so far.

## 30 December 2026: a new title screen, Brendan and May, avatars that stay themselves

- **Trailer** (`convert/trailer.py`, `convert/trailer_cut.py`): films about 40 scenes in the game, one picture at a time, and cuts them to the title theme (small draft: `trailer.py shoot`, then `cut`; the real one, 3440x1440 at 60: the same with `full`). Effects and cries are taken from each take's own log, so they stay in step. Result: `extracted/trailer/` (never in git). The camera is `Film.cpp`: the test words `Film:...`, which players never reach; `-Reel=name,count` films from the very first picture. The "Out of Bounds" logo closes the film.
- **Title screen** (`Title.cpp`, `FTitleShow`): the player's avatar and the save's own party (shiny ones too; the three first partners before there is a save) from behind on wet stone, before Black Kyurem, whose ice lights up. Opening of 6 seconds: lightning, it wakes, roars, the camera draws back over the team, the logo lands; any press skips it. Menu along the bottom; each of the team hops in turn with name and level. Continue and New game: it roars and the camera rushes in. Test scripts without `-At` still begin with `W2 A W0.5 A`; the first seconds are only seen with `-Boot`.
- Art: `convert/title.py` (into `extracted/title`, read while the game runs; the views from behind: `convert/throwers.py`); materials `convert/title_import.py`, alone with `import.ps1 -Title` (25 seconds). The logo is unchanged.
- **Six new avatars** (`convert/hoenn.py`): Brendan and May in Ruby's red, Sapphire's blue, Emerald's green. Heads drawn there, on Hilbert's and Hilda's steps. All avatars without pictures of their own now ride, surf and fish as themselves (their head on Hilbert's or Nate's body, in their colours) instead of turning into Nate.
- In battle every avatar throws the first Ball: Hilbert, Hilda and Red as in the ROM, the others from their title picture, leaning row by row (`throws()` in `title.py`, `extracted/backs`, `FDex::Throws`). They also stand in the band before a Leader's battle.
- Seen from the front (`front NAME.png`, `ARemasterHUD::Self`) they are also on the Trainer Card, in the options, on calls and in the professor's opening. Lucas is drawn on Red's body.
- Tests: `-Avatar=May Ruby` chooses one without touching the player's settings.

## 30 December 2026, night: calls, where people go when they leave, Pledge Grove, Route 20, double battles

- Calls on the Xtransceiver have a picture of their own (`Call.cpp`, story command 0x155): everybody on it in a pane with the ROM's own portrait, blinking and talking, before the ROM's backdrops, with static as it opens. Pictures and words: `convert/call.py` (8 calls; part of `all.sh`, no import needed). The field stays visible behind, though the script blacks it out. Professor Juniper's call is in now. Not made: N's call (9). Players without a portrait in the ROM are seen as in the field.
- People who leave (`Story.cpp`, 0x6C and 0x64): the original takes them away just past its small picture, which this one shows. Now they walk on: to a place from `Goals` (exceptions, by script file and offset), else a door close by or straight ahead, else out of view. Those put down in sight walk there if it is near. The Captain runs into the Pokestar Studios gate.
- Since 31 December people walk into a scene from outside the picture and are gone before the next line; some of Boundless's own figures (sprite numbers from 8192) still appear in place.
- `edges.py` no longer lays pieces with trees over paths (Pledge Grove), and `trim()` cuts the ranch's forest (`map620.glb`) where it stuck out over Route 20's gorge. After a new conversion of the meshes, run it again before the import.
- Double battles: smaller earth patches, the log on the right as in single ones; in a narrow window one line of it under the foe's Balls.

## 30 December 2026, late night: rustling grass, wild Pokemon in caves and sand, how often they come

- `Phenomena.cpp`, by the ROM's rules (overlay 36; unchanged in Boundless): from the first badge on, every 20 steps there is a chance of 10 % that something stirs within 5 tiles: grass rustles, dust rises in caves, a shadow glides over the Driftveil Drawbridge, water ripples while surfing. Walking in: a battle from the zone's own table, or in dust (60 %) and shadows (80 %) an item (the ROM's script 10133). Sounds 1749 to 1752.
- Wild Pokemon came far too rarely in 12 zones, Route 19 among them: the "rate" of a table is a line of the ROM's own table of climbing chances, not a percentage (`FClimb`). On Route 19 one now comes after about 10 steps in the grass instead of 100.
- Cave floors and deep sand had no wild Pokemon at all: they have their own letter `,` in `scenes.json` now (tiles with the ROM's encounter flag).
- Tests: `Stir` makes something stir near the player, `Stir:1,0` one tile to the right (needs no badge); `-OwnCheck` includes the rules.
- Not made: fishing in rippling water (the ROM's own table for it is not converted), Abilities and items that make wild ones rarer or more frequent.

## 30 December 2026, late night: the badge scene, the Exp. sound, the Habitat List

- The scene in which a badge is won is new (`Card.cpp`, `FAward`; models from `convert/card.py`, `convert/badge_import.py`, `import.ps1 -Badges`): the ROM's own badge in 3D rises, turns, shows its name and leader and flies into its slot. Test word `X:0` to `X:7`. A new material may be black the first time it is seen: open the scene once after an import.
- The Exp. bar sounds as in the ROM: 1389 while it rises, 1390 when a level is full.
- Pokedex, third tab: the Habitat List (`Pokedex.cpp`), after Bianca's explanation. Places known, land (tall, dark and rustling grass), water, fishing, by season; each with its chance in percent (`FDex::Odds`, as the battles use them). A range such as 5-10% means that parts of the place differ. All tables compared with the ROM's bytes: 0 differences.

## 30 December 2026, night: Floccesy Town, long move sounds, the Town Map's known places, the menu's sound

- `edges.py` had laid mirrored ranch over Floccesy Town and Route 20 (it only looked at the zone it was filling). A piece may now hardly touch the map's own ground anywhere in the valley (`ground`).
- A move's sound lasts 1.5 seconds at most and fades (`USpeaker::Move`); the ROM's go on for up to 5.
- The Town Map shows only places the player was in or that a text named (the rest lies under a dark mist, `ARemasterHUD::Cloud`; `Learn` in `TownMap.cpp`; flags 0xF000 + the place's number in `options.json`, so that order must stay). The original shows them all and hides only N's Castle, the Plasma Frigate, the Abyssal Ruins and Unity Tower. Saves from before are credited up to the furthest place that shows in them (`Recall`).
- The menu was silent in every real game: `bAsked` of the title stayed set after "Continue". Tests with `-At` skip the title, so they never showed it; test sounds and menus through the title too (no `-At`, `-Save=` a copy).

## 30 December 2026, evening: land past the maps' ends, dodging, the Center's Balls

- `convert/edges.py` (5 seconds, after `aspertia.py`; part of `all.sh`) finds what the 21:9 picture sees past the end of each outdoor map and mirrors the nearest piece of land there: `extracted/game/edges.json`, read by `ARemasterGame::Build`. Still open: zones with a camera of their own (28, 30, 37, 500, part of 501). Aspertia's surroundings stay by hand.
- A move that misses shows its target leaping aside (`EShow::Dodge`); not when asleep, frozen or already out of sight, nor with battle scenes off.
- Each Ball on the Center's machine sounds with 1384, which the ROM's own code plays there (overlay 33).

## 30 December 2026: the maps of Unova and of the world

- The user's plan: every main Pokemon region in this style. At the start the player chooses a region; its Champion may travel on to any other, in any order. For now only Unova.
- Town Map (`TownMap.cpp`, `convert/map_art.py`, `convert/map_import.py`): Unova as a landscape, triangle zooms out to the world after the user's picture, every region but Unova grey and locked.
- On the world: only the nine main regions with their islands, and Orre (the user plans to adapt Colosseum and XD). Side games' lands are cut away by `KEPT` in `map_art.py`; the others say "Coming soon".
- Not made: choosing a region at New game, saving which regions are open, travelling. Unova alone is lit, inside the world's picture itself; a second region needs a mask for each.
- Not run since: the whole `unreal_import.py`, which now also calls `map_import.py`.

## 29 December 2026, afternoon: Driftveil's story, breeding, shiny Pokemon

- Driftveil City to the way into Chargestone Cave: Clay's mine and the fifth badge, the tournament, the Plasma Frigate, Route 6 (`Driftveil.cpp`, `convert/driftveil.py`; scenes in `notes/helpers/driftveil/README.md`). Part 1; its `story.ps1` pieces from 22 and the last pictures come with part 2.
- Breeding after Boundless's own code with the ROM's Egg (`Breeding.cpp`, `convert/eggs.py`), shiny Pokemon (`Shiny.cpp`, `-Shiny` makes all new ones shiny, `-ShinyCheck`), Premier Balls, more Medals. No zone built so far has a day care, so it is tested by switches (`notes/helpers/breeding/README.md`).
- Places load ahead in threads (`Travel.cpp`): the slowest frame of a change of place is under 50 ms at 3440x1440 (it was up to 1.7 s). `convert/hitch_check.ps1` measures it.
- Saves are version 12; the next saved field needs 13. The Egg block stays last. `extracted/shiny/` is read by the game directly.

## 29 December 2026, late morning: Nimbasa, the fourth badge, Medals

- Playable to the Bolt Badge and the Driftveil Drawbridge (`Nimbasa.cpp`, `convert/nimbasa.py`): Route 4, Join Avenue's way through, the city, the park, the roller coaster, Elesa's Gym, Route 5 with its Hidden Grotto, Route 16. `notes/helpers/nimbasa/README.md` has a table to replay each scene and what is simplified.
- All 255 Medals with Mr. Medal and the Medal Box (`Medals.cpp`, `convert/medals.py`); `notes/helpers/own/README.md` lists those that cannot be earned yet. Saves were version 11 then.
- `convert/story.ps1` has 21 pieces. When pieces are new, run it `-InOrder` first: side by side they need each other's saves.
- Pokemon that only live in rustling grass or rippling water get their battle pictures too now (`convert/battle.py`; the DexNav check found four without one).
- Six more battle places (`-Arena=9` to `14`: desert, fairground, forest, bridge, mine, marsh). Zones without an entry of their own in `StageFor` go by the ROM's battle place (`arenas` in battle.json). A battle has the field's weather, sandstorm too; the place alone never brings any.
- "Wild battle" stands in the menu only in tests (`-Play`), there in every zone; players no longer see it in Aspertia.
- Helpers at work: Driftveil part 2, Mistralton to the sixth badge, start-up time and long sessions. Gemini's quota is used up until about 4 January 2027.

## 29 December 2026, after midnight: Virbank and the second badge

- The story goes on to the Toxic Badge and to the ship for Castelia (`notes/helpers/virbank/README.md` has a table to replay each scene and the script commands left out). Item balls and trees to cut are visible now, in all zones.
- Battle places: woods, street, ranch, Gym, cave, harbour, club, room, water. `-Arena=0` to `8` in a test opens one of them anywhere. The sky turns grey in rain, fog and snow.
- The cave is drawn by `convert/cave_art.py` (dripstone, crystals, a misty hall behind); the ROM's own cave ground is only a blurred gradient, its colours were kept.
- The first battle after an import can start before its pictures are ready (names and Pokemon missing in a test): run it again.
- In since then: battle weather and Abilities, Pokedex and Trainer Card (saves 8), options, Town Map and nicknames (saves 9), TMs, key items, Bicycle and Repel (saves 10), the four seasons (`-Season=0` to `3`; December is winter), Trainers who choose moves that work, held Berries that heal. The next saved field needs version 11.
- Converters, strictly: aspertia, data, battle, then title and opening (battle empties their folder), sound, shop, balls, options, pokedex, card, boot; then `import.ps1`.
- By the morning also: 752 of 758 moves, terrains, rooms, all Berries; saves that repair themselves; zones that load ahead; Surf, fishing, Cut, Strength, Rock Smash, reflections (`Water.cpp`).
- `convert/story.ps1` plays the story by itself from New game to the ship at Virbank: it went through whole on 29 December.
- Not made: medals (Mr. Medal gives "0 Hint Medals"), Pokestar Studios.
- Castelia to the Insect Badge is in (`Castelia.cpp`, `convert/castelia.py`, `notes/helpers/castelia/`): the city, sewers, Gym and the ship over; `convert/story.ps1` has 15 pieces. At night the deep streets get more light from the sky (`Daylight`), and Burgh's Gym less sun (`Light`).
- Two against two is in (`BattleDouble.cpp`, `BattleScreenTwo.cpp`, `notes/helpers/doubles/README.md`): pairs of Trainers, a friend at the player's side, pairs in dark grass. A Trainer without pictures (no built place has them) is passed over with a message, by `FDex::Shown`.
- In the story check a Pokemon handed over with `+:P…` must be healed between battles, or its first move runs out and the run hangs; one that lives in no built place has no picture (a grey board, tests only).
- Boundless's own rules, part 1 (`Own.cpp`; list with places in the ROM: `notes/helpers/own/systems.md`): level cap by badges, difficulty, Select options (Tab), Mints and Caps, move relearner in the party menu. Part 2: the first Pokemon walks behind the player and can be talked to (`Walking.cpp`, `convert/walk.py`). Part 3: DexNav (`DexNav.cpp`), saves version 11; next new field needs 12. Check: `-OwnCheck`.
- Eggs (`Eggs.cpp`, `-EggCheck`, `-EggTest`, with `-EggKind=95` for another kind): carried, saved, left out of battles, hatched with a scene; two day care places. Open: breeding itself, the ROM's Egg picture and words (now a drawn stand-in), Route 3's scripts.
- Battle effects (`BattleFieldFx.cpp`, `MoveShow.cpp`, `convert/effects_art.py`): 60 more moves with their own look, level-up, evolving, the Center's healing tray, terrains, rooms, Substitute, barriers, hazards, status looks, also with four out.
- Switches without a value (`-EggTest`, `-Pair`) only reach the game from PowerShell itself: Git Bash joins `'-A','-B'` into one word.
- Helpers at work: Nimbasa to the fourth badge, effects in battle, Boundless's own systems, day care.
- Not checked: sound by ear, a real controller, an older real save with version 10.

## 28 December 2026, late night: the user's list after playing

- `notes/FEEDBACK.md` is the list, with what is done. Done tonight: moving battle camera and Trainer's challenge, lookout's skyline, rooms' camera, seamless ways between zones, Alder's jump, Running Shoes, shop with Delibird, pause menu, move animations, Juniper's opening with a typed name (`Opening.cpp`), the starter scene (`Starters.cpp`). Saves were version 5 then.
- Converters in this order: aspertia, data, battle, title, opening, sound, shop, boot; then `import.ps1`.
- Tests: `V:<name>,<seconds>,<count>` takes a row of pictures; `K:<key>`; `Y` goes on until such a scene begins. `test.ps1` passes `-Multiprocess`, so it no longer waits for other builds.
- Not checked: sound by ear, a real controller, the stall on the first walk into a town after the preload, Alder's jump since the slower camera return, saving after a purchase, a whole run from new game to badge.
- Later the same night: battle stages by place, weather, moving water and grass, the logo at the start (`Boot.cpp`, `convert/boot.py`), Bianca's lesson, PC boxes (saves 6), evolving (saves 7). The feedback list is done.
- Helpers at work: Virbank to the second badge, battle weather with abilities and rain's sound, more battle stages, trainer card, Pokedex, options with Town Map.

## 28 December 2026, late: Bag in battle, fifth move, the videos, GitHub

- The Bag works in battle (medicine, berries, X items, balls) and a fifth move asks which one to forget (`notes/chatgpt/growing`). Seen in the game: X Attack, Razor Shell for Water Sport. A Potion used in battle is only covered by `-BattleCheck`.
- `notes/video/gamma-emerald.md`: what the look to follow does, from the user's videos. Next work comes from there.
- Every commit uploads itself to github.com/Eggy7-8/boundless-remaster (private) through `.git/hooks/post-commit`; `.git/upload.log` says how it went.

## 28 December 2026, night: the ranch, the Gym, the first badge

- Played scene by scene without a window, each started at its point of the story (not yet in one go from a new game): the ranch (Hugh, the owner, Herdier, Team Plasma), Alder afterwards, Shauna, Tierno and Trevor in the school, the Gym's court with both Trainers and Cheren, Bianca with the C-Gear, the hiker and Cheren with Hugh on Route 20.
- `convert/aspertia.py` collects the trainers the scripts call (`foes`), `battle.py` makes their pictures. Boundless's block B2ST has two kinds of pictures: 5 is LZ, 6 is deflate against a first picture that lies before them.
- TM names come from the table in the game's code (`tms` in story.json).
- Command 0x1D9 is who, facing, x, height, z. Read wrongly before: people stood elsewhere, and saving was refused after such scenes. A refused save now logs the line of the rule it breaks.
- ChatGPT's patches are in: about 20 moves with confusion and binding (`notes/chatgpt/moves`), and review findings 5 to 13 (`notes/chatgpt/fixes`). Saves are version 4. Rare Candy works. No old save (version 1 to 3) was there to try.
- The Gym Leader's tune is 1132; that 1150 is the one for beating a Leader is inferred from the order of the names.
- With other programs filling the graphics card's memory, three tests at once take over 100 seconds: run them one by one at 960x540.
- Left out: shops, items in battle, a fifth move, evolving, using TMs.

## 28 December 2026, evening: battle scenery, light, music

- Battles have a stage of their own (`convert/clearing.py`, drawn by `convert/clearing_art.py` after the rules in `notes/ART.md`); the painted city is gone. Smaller leaning plates, both teams' balls, the trainer stays in sight, new buttons.
- Light outdoors turned down (sun 2.6, sky 1.6): the ground had been nearly white.
- The music stopped after a minute because nothing held Unreal's sound component. Held now; played on past 72 seconds.
- With the DualSense's speaker as Windows' sound output, Unreal's whole mixer ran 15 to 19 times too fast in tests without a window. Not ours; not checked by ear.
- Gamma Emerald's package is encrypted: only its look is followed.
- Every battle is in the woods, also indoors.

## 28 December 2026: trainer battles, and the way to Floccesy Ranch

Made: trainers (their ROM teams, pictures, words, prize money, sight, loss), zones 437 and 439 to 446 and 614, walking from one into the next, tall grass with the ROM's own rates (1 or 2 steps in 100), ledges, the ROM's tables for box and item icons (`notes/gemini/pictures`).
Played without a window: from the title through Hugh's first battle to the Center; the gate; Bianca and Alder on Route 19; into Floccesy Town; a trainer on the ranch won and lost; both battles in Alder's house.
Not played yet: the ranch's story (Hugh, Herdier, Team Plasma), Route 20, Pledge Grove, a lost wild battle, ledges, an encounter in the grass, speed in the new zones.
Missing: about 20 moves say "not made yet", Bianca's catching demo, items in battle, shops.
Next: the real bugs of `notes/chatgpt/review.md` (saving first), then the ranch's story to the Gym.


Aspertia City (zone 427) and its rooms: walking, collisions, doors, stairs, people, signs, small menu. 127 fps alone at 3440x1440.

- **Controller**: Unreal's GameInput needs the section `[GameInputPlatformSettings_Windows GameInputPlatformSettings]` in `Config/DefaultInput.ini`.
  With it the log says "PS5 Controller ... Using PlatformUserId 0". Its "will not be processed" warning is only about the general
  controller route; the gamepad route handles it. **Still to check: real button presses in the game** (the controller was off on the last tests).
- **Southern houses**: right since commit 5047df9 (north is plus in the ROM's prop places); each door model is centred on its door tile.
- **Light**: sun 3.2, sky 3. Before (5 and 1.6), lit ground was 1.3 to 1.9 times as bright as its own texture.
- **Edges**: woods mirrored east and west at x -8 and 40, the hills north-west at x -25; the south has its own woods.
  The DS's night sky and clouds for the lookout (props 442, 443) are left out: they stood in the land as a dark slab.
- **View**: the same height of world at 16:9 and ultrawide. Unreal takes the angle as the camera's own shape's, so that shape must be set too.
- **Story**: `Source/Remaster/Story.cpp` runs the ROM's own scripts, command by command. A new game starts with Mom coming home and has been
  played through off-screen to her farewell outside the Center: Hugh along, his turn-backs, Bianca, the three starters, Pokedex, Center tour,
  Running Shoes, Town Map. `convert/aspertia.py` writes the scripts, texts and triggers (`extracted/game/story.json`, `scenes.json`);
  `convert/commands.json` lists each command's name and operands. A command the game does not do yet is skipped by its size and logged once
  as "left out". Unknown ones (1000 and 1011, from Boundless's own plugins) stop that script: seen only in the Center's and the city's setup.
- **Title screen**: see the top.
- **Icons** in battle (types, commands, male and female) are ChatGPT's, `notes/chatgpt/icons.png`; `battle.py` copies them to `extracted/ui/`.
- **Wild battle**: "Wild battle" in the menu, in the city. `convert/battle.py` takes the grass of Route 19, moves, types, growth, messages and the
  animated pictures from the ROM; `Battle.cpp` has the rules and no pictures, `BattleScreen.cpp` the show. With no Pokemon yet, one is lent.
  Fight, switch, Poke Balls, run, exp and levels work. 5,000 random battles run through with no rule broken (`-BattleCheck`). At 3440x1440: 114 fps.
- **Menus and saving** (`Menus.cpp`): Pokemon (move, summary with three pages, take an item), Bag (five pockets, use and give), Save, and Continue
  on the title. After the user's own designs in Boundless Deluxe's `previews/`. A save is checked before it replaces the old one, which stays as
  `.bak`; saving over another journey asks first. Tested: round trip, a damaged save, `-BattleCheck` for the items. Not yet: TMs, key items, choosing
  the move for an Ether, Pokedex, trainer card, options, boxes. Items numbered 639 and up have no picture. The small Pokemon pictures of
  Boundless's own need a row each in `OWN` (`convert/battle.py`): their table in the game was not found.
- **Sound** (`Sound.cpp`, files from `convert/sound.py`, which uses ChatGPT's reader of the ROM's archive): each zone's music, the title's, wild battle,
  low HP and victory, jingles, menu clicks, doors, bumps, blows, balls, cries, and what the story's scripts ask for. One mixer of our own, so that
  loops fit to the sample. Checked by numbers and a recording, not yet by ear. Boundless's own Pokemon cry from wave archive number + 1580.
  A tune the log says is missing ("no sound 1088") goes into `MUSIC` in `convert/sound.py`. Not yet: volume settings, trainers' tunes, footsteps,
  waterfalls and machines, most moves (146 have one sound; Tackle and others use sounds the game picks in its animations).
- **Its look** follows Gamma Emerald (the user's pictures, `pictures/gamma-emerald/`, not in git) with Black 2's font, colours and Pokemon; all
  panels, dirt patches and the sky are drawn by our own code. The menu and text boxes have the same look.
- **Not in battles yet**: moves that numbers alone don't describe say "(This move is not made yet.)", most abilities, held items, a fifth move
  (not learned), evolving, trainers, female pictures, move animations. A lost battle heals on the spot. Whether Boundless changed
  the damage or catch formulas is not known.
- **Stand-ins in the story**: every trainer battle counts as won and says so; the shop says it is not made; no nicknames; the party, bag and money are
  in the menus.
- **Movement codes**: from 73 on, the ROM's are two higher than in the decompilation's `movements.h`. Flag 2406 is up while someone walks along.
- **Inferred, not proven**: that a new game starts with script 17 of zone 428 and the player at 13,5.
- **Pokemon, moves, trainers, encounters**: `convert/data.py` writes them to `extracted/data/`; the battle uses its own cut of them.

## Gemini's files (`notes/gemini/`, 28 Dec)

- `effects/`: in use, the pictures of blows, healing and changed stats in battle. `background-city.png`: in use, the battle's far view.
  The other backdrops, grounds and pillars wait for their places. `menus/`: `status.png` and `pockets.png` are in use; badges, trainer card,
  Pokedex, options and box pictures wait for those screens.
- `modern/`: rules of 289 newer moves, 154 abilities, 9 balls, from public sources; not used yet, only looked through.
- `coverage/coverage.md`: what the battle can't do yet, by how many Pokemon need it: 341 of 758 moves right, 65 partly, 124 only do damage, 228 not
  made; 12 of 326 abilities right. It found a real mistake (AncientPower), now repaired. Build next from its list, top first.

## ChatGPT's files (`notes/chatgpt/`), checked against the ROM on 28 Dec

- `scripts.md`: all 51 commands have the right operands. In `a/0/5/6` the even files are scripts, the odd ones the maps' own tables.
- `data-formats.md`, `gen5_data.py`: right for every record of Boundless, except that a trainer's "heals" byte can also be 2 (218 trainers,
  meaning not known). `convert/gen5_data.py` is the copy in use. Record 709 of the Pokemon is another table, not a Pokemon.
  After the trainers' teams come 57 extra lists that look like natures, IVs and EVs (HP Atk Def Spe SpA SpD); whose they are is not known.
- `battle-rules.md`: its ten examples add up. Its guess about types is settled by the chart in Boundless's own code: Ghost and Dark do plain
  damage to Steel, all else as it says. Not used yet, and Boundless's other battle changes are still unknown.

- `evolutions.json`: right for methods 0 to 28. Boundless has its own as well, not in the list: 32 to 39 and 41 to 45 (`a/0/1/9`). Guesses from
  who uses them: 32 level by day, 33 level by night, 35 level in rain, 36/37 friendship by day/night, 38 1,000 steps, 39 friendship of 160.
- `battle-items.json`: all 93 names and numbers match the ROM. Not in it: the balls 492 to 500 (Fast, Level, Lure, Heavy, Love, Friend, Moon, Sport, Park).
- `move-effects.json`: what 340 moves do. Its numbers are Black 2's; Boundless changed 29 powers, 14 PP, 6 accuracies, 5 priorities and some types,
  so take numbers only from `moves.json`. Moves 560 and up are Boundless's own and not covered.
- Gamma Emerald itself is in the user's Downloads. Its file list was read, nothing was run or taken out: it is another maker's art. We follow its look only.

Not done: doors and moving signs don't move, and Running Shoes don't matter yet (you can always run). Next: `PLAN.md`, "Order".

## Evening of 28 Dec: the hour of the day and the new menus

- The light follows the PC's clock (`Hours[]` in `RemasterGame.cpp`; `-Hour=22` for tests), in town and in battle: day, dusk, night, cloud shadows,
  lamps over the doors. Seen at 12, 18.5, 20 and 22. The battle has its own dusk and night sky (`sky()` in `convert/clearing.py`).
- ChatGPT's `menus2`: full-screen pause menu, slanted Pokemon list (also in battle), choices at the right edge. BattleCheck afterwards: 0 wrong.
- Every commit uploads itself to the private GitHub repository (`.git/hooks/post-commit`, log `.git/upload.log`).
- What Gamma Emerald looks like and the order of work: `notes/video/gamma-emerald.md`. Not checked: frame rate with the new light.
- The shop (`Shop.cpp`, `convert/shop.py`; made by ChatGPT, tested here): the clerks in the Center buy and sell; stock and badge steps from the ROM
  (`a/2/8/2`, `a/2/8/3`, table in overlay 36), selling at half price. `-ShopCheck`: 0 wrong. Badge steps beyond 0 not seen in the game.
- The front page (`README.md`) with the progress bar is written by `convert/progress.py` before every commit (`.git/hooks/pre-commit`): tick things off in `notes/progress.json`. The user's own list of what to fix: `notes/FEEDBACK.md`.

## 1 January 2027: grass by season, dark grass, stairs, habitats by part

- Season materials (`_s1`..`_s3`) take their settings from the summer picture (`hd_import.py` `instance`): autumn and winter grass was not cut out. New grass colours; dark grass has its own plants (`hd_kusa_dark_a/b`), set where the ROM has `kusa_ec1s`.
- `steps()` no longer takes narrow sloping rails for a second flight (Virbank Complex's stairs were 0.5 m too high).
- The Habitat List has a line for each part of a place where other kinds live (`PARTS` in `Pokedex.cpp`): Tinkatink is only in Virbank Complex outer (zone 456). `-DexCheck` meets 4000 in each of the 95 tables and compares them with the list.

## 1 January 2027, later: the healing machine, quick save

- The Center's healing scene is new (`Healing.cpp`): it had gone with the old machine model, as it looked for a picture of that one. Each Ball of its own kind flies into its dish of `i1_34`, light and rings, the monitor fills everyone's HP from what it was (`NoteHurt`, as the ROM heals by 0x104), the Balls return to the nurse. Change `healer` in `rooms_1.py` and the measures at the top of `Healing.cpp` go along. `PreviewHeal` in `-Play` shows it.
- Triangle / Y / R in the pause menu saves at once and stays there ("Saved!"); a save from another journey still asks first (`QuickSave`, `StoreSave`).

## 1 January 2027, night: lighter on the graphics card, Black 2 and White 2, plans for the other regions

- Measured with `convert/gpu_cost.py` (six places, 3440x1440, RTX 3070 Ti, GPU ms): 446 8.57 -> 6.43, 427 8.83 -> 6.69, 28 7.96 -> 5.80, 435 7.68 -> 5.52, battle 7.88 -> 5.60. The settings are in `Config/DefaultScalability.ini` (TSR history 100 %, cheaper Lumen probes); `convert/gpu_look.py` puts old and new pictures side by side: no difference seen.
- Option FRAME RATE (60, 120, no limit; 60 at first). In a full-screen menu the world behind it is not drawn, and without focus the game runs at 20 fps (`EaseOff`, `Options.cpp`). Measured before: 98 % and 293 W; at 60 fps 43 % and 165 W; menu open 19 % and 33 W. `-Limit` lets a test obey the limit.
- **Versions** (`Version.cpp`): `FStory::Game` is the ROM's own number (22 White 2, 23 Black 2), in saves from version 14 on; older saves are Black 2, and the file as it was is kept once as `*.kept-*`. The ROM's scripts ask for it themselves (0xE0, 0x49).
  Colours: every menu rectangle goes through `Dye`; pictures, effects and battle buttons keep theirs (`bPlain`). Wild Pokemon: `convert/white2_wild.json`, pairs that go both ways, so no family is missing from either version.
  Swap: pause menu, Debug, VERSION; and a man in Aspertia's Pokemon Center once the story is done (flag 61697, set by the Hall of Fame; `-Set=F61697:1`).
  Left out on purpose: White 2's own Route 4, frigate doors and the seasonal market rooms (Black 2's are used, see `notes/black-white/versions/README.md`), Basculin's stripes, the title's Kyurem. White 2 fights Boundless's Black 2 trainers, as Boundless never changed White 2's.
- **Plans, nothing built:** Black/White before the sequel (`notes/black-white/`), and travel, story and data for the other regions (`notes/regions/`). The user's rules: every region works like Boundless with all Pokemon, legendaries only in their own region; global access comes from becoming Champion.

## 2 January 2027: play notes of chapter 2

- **Name plate** in battle grows with a long name (`Plate`). **Bag**: item picture centred, sixth tab Mega Stones (`MEGA_POCKET`, computed from `megas.json`; the ROM's pocket numbers are untouched), also in the shop's selling list (not looked at there).
- **Caves**: new rock rules (`land_caves.py`, `land_reversal.py`, `land_charge.py`; surfaces `cave_wall`, `cave_floor`, `cave_top`): calm floor, big faceted rock, dark tops. In the game: 195-197, 333, 503-507, 531-542. Behind a cave's rock it is plain black.
- **Battle stages**: `cave` new, `cave_red` (531-542), `volcano` (458, 461). `-Arena=4`, `15`, `16`. New grounds under a Pokemon get their material in `convert/sky_hd.py`, which now runs by itself after a whole import.
- Surfaces without relief had Unreal's `DefaultNormal`, a slab pattern; now `FlatNormal` (`hd_import.py`).
- Frozen Opelucid has its Center again; Village Bridge's lamps light the road, still weakly.
- **Left, begun but not finished** (scripts `land_caves.py`, `land_charge.py`, `land_reversal.py`, `rooms_50.py` were edited after the last import; build and look before importing): pale strips outside the cave in 196, flat bright lava edge in 540, old round breakable rock in 333 and 505. Not looked at: White 2's Opelucid, frame rate in the big caves.
