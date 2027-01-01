# Black/White first, then Black 2/White 2: how one save holds them

Design, 1 January 2027. Nothing here is built. Read from the code as it stood that day, with other people's uncommitted changes in it; line numbers will move.
Names in `code` that are marked *new* do not exist yet.

## Said by the user (1 January 2027)

- The end of Black/White is the player's own choice: somewhere in the game they find something and agree to it. The user will work out what and where later. So `MoveOn` is only ever called by that choice; no automatic offer after the credits or on Continue.

## The decisions

1. **One number says which game it is**: the ROMs' own version number. White 20, Black 21, White 2 22, Black 2 23. `GameGetVersion` already answers 23 (`Story.cpp:305`). It gives the region, the part, the version and the theme at once. *New*: `FStory::Game = 23`.
2. **Only one game runs at a time.** Flags, vars, place and people need no change: they stay in the one `FStory`/`FSaved` and always belong to `Game`.
3. **The finished first game is put away whole, as a save inside the save** (*new* `FStory::Parked`). It is the bytes `Pack` already makes. The sequel starts from an empty `FStory`. Nothing is merged, so no number can clash.
4. **One file, one write.** Taking a Pokemon out of the parked game and putting it into the sequel happens in memory; both sides are saved by the same write. There is never one without the other, so nothing is lost or doubled.
5. **Collecting opens after the sequel's own story**, with the same man who swaps the version.
6. **Save version 14**, two new fields. Versions 1-13 load as Black 2 with nothing parked.
7. **New game starts Black 2 until the files of Black/White are there.** No switch to forget: the game looks for them.

## 1. What belongs to whom

"Copied" means: given to the sequel when it starts. The first game never runs again, so a copy is as good as sharing, and there is no second truth to keep equal.

| Thing | Where now | Belongs to | At the move to the sequel |
|---|---|---|---|
| Name, number | `Story.h:14`, `:18` | player | copied |
| Dex: Seen, Caught | `Story.h:16` | player | copied |
| Difficulty | `Story.h:14` | player | copied; the script may ask again (`Story.cpp:454`) |
| Avatar, options | `Options.cpp:48-69`, not in the save | this PC | nothing to do |
| Flags, Vars, Beaten, Badges | `Story.h:14` | one game | empty |
| Place, people, waiting triggers, tune | `RemasterGame.h:57-61` | one game | the sequel's start |
| Healing place | `Story.h:33`, default is zone 428 of Black 2 | one game | must come from the sequel's start, not from the default |
| Party, boxes, Day Care, Eggs | `Story.h:15`, `:23`, `:33` | one game | stay parked until collected |
| Bag, money, registered item, Repel | `Story.h:14`, `:30` | one game | stay parked until collected |
| Medals, counts, DexNav levels | `Story.h:31-32` | one game | stay parked; not collected |
| Began, play time | `Story.h:18`, `RemasterGame.h:59` | one game | new; the Card shows the running game's |

Boxes are **not** shared. With shared boxes a level 70 team would be one PC away from the sequel's first Gym.

One effect of the copied Dex: `Story.cpp:538` tells scripts how many were seen or caught, so people who reward that will do so earlier. Medals for catching (`Medals.cpp:58`) also come earlier, and the first-catch scene (`Pokedex.cpp:38`) is not shown again. I accept this.

Our own flags use numbers the ROM does not: places known `0xF000+` (`TownMap.cpp:19`) and Habitats `0xF100` (`Story.h:8`). *New*: `CLEARED = 0xF101`, this game's story is complete. It needs no new save field.

### Keeping the data files apart

Black 2 stays where it is, so nothing has to be converted again. Black/White get a folder of their own.

| Data | Black 2/White 2 | Black/White (*new*) |
|---|---|---|
| scenes, story, options, card, opening, title, calls, edges, over, shop, story_shops, and Unova's Dex order in dex (Black/White's list is another one) | `extracted/game/` | `extracted/bw/game/` |
| trainers, their speech, wild tables, places, arenas, cup | in `extracted/battle/battle.json` | `extracted/bw/battle/places.json`, laid over it |
| Pokemon, moves, items, Abilities, growth, type chart, battle words, pictures of Pokemon | `battle.json`, `extracted/data/` | **the same files**: one rule book, Boundless's |
| what differs by version | `GameGetVersion`, `ActorMessageVersioned` in the scripts; wild tables need a White 2 list | the same way |

One rule book is what makes collecting possible: a Pokemon number means the same in both games. The Black/White converter therefore translates every species, move and item number in scripts, teams and wild tables into Boundless's numbers, by name, and stops on a name it cannot find. Boundless moved some: item 431 is its DexNav.

Separate files are not enough, because the C++ itself knows Black 2's numbers:

| Number | Places that would go wrong | Answer |
|---|---|---|
| Zones | `Zone == 445`, `427`, `428`, `29`, `97` (`RemasterGame.cpp:308`, `:339`, `:386`, `:592`, `:891`); `StageFor` (`BattleScreen.cpp:47-67`); `WAY` (`TownMap.cpp:46`); `Floccesy` (`RemasterGame.cpp:147`) | converter adds **10000** to every Black/White zone; `FRunner::Move` (`Story.cpp:159`) adds it to the scripts' own. Then none of these match by accident. `Dex.Arenas` is a list by zone (`BattleScreen.cpp:69`): look up `Zone % 10000` |
| Script files | `Goals` (`Story.cpp:168`), `OwnFrom` (`:154`), file 890 (`:343`) | converter adds 10000 as well |
| People's pictures | assets are named by number: `MI_sprite_%d` (`RemasterGame.cpp:618`, `Travel.cpp:18`, `Water.cpp:64`, `FieldItems.cpp:74`); speakers' names by picture (`Story.cpp:137-144`) | converter adds **4000**, and the runner does where a script names one (`Story.cpp:403`). Not 10000: numbers from 8192 on mean "not a person" (`Story.cpp:246`) |
| Map models | `ModelPath` (`RemasterGame.cpp:157`) keeps names for good | names start with `bw_` |
| Music | files named by number (`FieldItems.cpp:80`) | not checked whether the two games number alike; the converter must compare and rename |
| Flags and vars with a meaning in C++ | `0x40A1` running (`RemasterGame.cpp:718`), `0x40A0` (`:339`), `0x4153` (`Pokedex.cpp:184`), 2411 (`Nickname.cpp:28`), Medals' lists (`Medals.cpp:20-22`), 2404 and 2406 (`Water.cpp:24`), Boundless's `0x50xx` (`Own.cpp:6`) | each needs a look when Black/White come: same meaning, other number, or off |

## 2. The save

### Version 14

Every field of today stays. Two are added; the header (mark, version, checksum: `Menus.cpp:130`) does not change.

| Field | Type | Where in the body | Rule |
|---|---|---|---|
| `Game` | int32 | the very first four bytes, before `Zone` | 20 to 23 |
| `Parked` | count (at most 16), then for each: length, bytes | after `SaveBalls`, **before `SaveEggs`** | each is a full `Pack` with mark, version and checksum of its own; holds no parked game itself; no two of the same pair, none of the running pair |

- `Game` comes first because the right `scenes.json` must be loaded **before** `Unpack` can judge zone and people (`Menus.cpp:147`).
- `Parked` may not come last: the Egg block is left out when there are no Eggs, and the reader knows that by the end of the file (`Menus.cpp:104`). Anything behind it would be read as Eggs.
- The list has room for regions; Unova uses one entry.
- Size: a Pokemon takes about 150 bytes, so 720 in full boxes are about 110 KB. Two full games are far below the limit of 1 MB (`Menus.cpp:27`). Raise it before the third region.

```cpp
// Story.h, in FStory
int Game = 23;                     // the ROM's own number: 20 White, 21 Black, 22 White 2, 23 Black 2
TArray<TArray<uint8>> Parked;      // finished first games, each as Pack wrote it

// Menus.cpp
static void All(...)      { if (Version >= 14) Ar << G.Story.Game; /* then all as today */ }
int GameOf(const TArray<uint8>& D); // mark and checksum right? version < 14: 23, else the int32 at byte 12. 0: no save
bool Unpack(D, G, Data, Dex, bool bPlace = true); // bPlace false: leaves out zone, healing place, tiles, sprites, people
```

`bPlace = false` is for a save whose own game is not the one loaded. Party, boxes, Bag and Dex are still checked in full, since the rule book is shared.

### Old saves

Versions 1-13 get `Game = 23` and no parked game. They go on exactly where they were and are never asked to play Black first. A game from before this change refuses version 14 by itself and leaves it alone (`Menus.cpp:240`, `:278`).

### Writing

The writing of today is good and stays: lock, new file, read back and check, old one becomes `.bak`, rename (`Menus.cpp:268-317`). Three places break with two games in one slot and **must** change with it:

1. **`WriteSave` judges the files on disk by the loaded data** (`Menus.cpp:277`). Right after the move the file is still Black and the data is Black 2's. `bMain` would be false, so `bOwnMain` too (`:279`), and the player would be told that the slot holds a save the game cannot read. Call `Unpack` with `bPlace = (GameOf(bytes) == the loaded game)` there.
2. **`ReadSave` falls back to `.bak` whenever `Unpack` fails** (`Menus.cpp:255-260`). If Black's files are missing on this PC, a healthy save would count as damaged, and the repair could write over it (`:280`). Missing files must act like "needs a newer version": stop, touch nothing, for reading and writing.
3. **`.bak` lasts one save.** After the move, the second save removes the last copy of Black. Before a write that changes `Game`, or raises the version, copy the file to `boundless.sav.kept-<id>`, the way `.replaced-` is made (`:302`). One line. It happens a few times in a player's life, so nothing needs to clean up.

### When a piece is broken or missing

| What | What happens |
|---|---|
| File cut off or changed | as today: `.bak`, a notice, repair at the next save |
| `.bak` is from the game before | it loads; the player stands at the end of Black and moves on again |
| Parked bytes do not open although the whole file's checksum is right (a fault of ours, or a rule made stricter) | the sequel **still loads**. The bytes are kept and written back unchanged. The man says he cannot open the case now. Never refuse the whole save, never drop the bytes |
| `Game` outside 20-23, or a parked game inside a parked one | refused, `.bak` |
| Data files of `Game` missing | "The files of this game are missing."; no Continue, nothing written, no `.bak` |
| Stopped while moving on, before the first save | the file is still the finished Black; move on again |
| Power cut during the write | as today: old or new file, both whole |

## 3. Moving on

**What completes a game.** The ROM has a command for it, `CallGameClear` (0x156). Our runner leaves it out today (it falls into `default`, `Story.cpp:561`). Boundless Black 2 calls it in script files 290 and 1693, and file 290 asks flag 2400 (0x960) whether it is the first time. So 0x156 sets `CLEARED`, then shows Hall of Fame and credits. Black and White have a game-clear event with both as well (`EVENT_GAMECLEAR_*` in the decompilation's list). That it comes after N and Ghetsis, and Alder only later, is from memory: check it in the scripts.

**What is locked.** New game offers Black and White only. Black 2 and White 2 are entered from a finished first game. The sequel's version follows by default: Black to Black 2, White to White 2; the man can change it later.

**The steps** (*new* `MoveOn(int To)`, offered after the credits and again by Continue until it is taken):

1. Ask, with No chosen first: "There is no way back to Black. Your Pokemon and things are kept for you."
2. Refuse while a script, battle or staging runs, or without `CLEARED`.
3. `Pack` the running game; open the result again with `Unpack`. If that fails, stop; nothing has changed.
4. Load the sequel's files into new objects. Swap them in only if all were read.
5. `Fresh(To)`: an empty `FStory`; copy name, number, Dex, difficulty; run the new-game list (9600, today only in `BeginPlay`, `RemasterGame.cpp:114`); set the healing place; put the parked bytes in.
6. `Load` at the sequel's start. Leave `OwnSave` alone: it is the same journey, so no "another journey" question (`Menus.cpp:384`). `NewGame` does clear it (`RemasterGame.cpp:130`), so do not go through `NewGame`.
7. Do not save by itself. The file stays Black until the player saves.

### Collecting: the recommended way

After the sequel's `CLEARED`, the man offers: **Fetch Pokemon**, **Fetch things**, **Swap the version**.

Why then: Boundless's balance hangs on the level cap by badges (15, 21, 28 ... `Own.cpp:16`), and that cap only stops Exp. Points. I found no rule that makes a strong Pokemon disobey. A team of level 60 would walk through the whole sequel. After the story there is nothing left to break, and no second set of rules is needed.

| | After the story (recommended) | From the first badge, those up to the level cap |
|---|---|---|
| Balance | untouched | levels held, but moves from TMs, trained stats and held items come along at level 15 |
| Rules to write | none | cap check, strip items, withhold money and TMs, explain it all to the player |
| Joy | old friends come late | old friends come early |
| Bugs | one gate | a new gate at each badge |

The player should be told at the move that they come after the Champion, or they will look for them.

### The rules of handing over

| Case | Rule |
|---|---|
| Order | party, Day Care, boxes; all at once or one by one |
| Where to | boxes only, through `FreePlace` (`Boxes.cpp:27`). Not `Keep` (`:33`): it fills the party first |
| Boxes full | as many as fit; the rest stay with the man, as often as needed. Never `Keep` and ignore its -1: that is how one is lost |
| Held items | stay held |
| Shiny, Ball, nickname, nature, stats, Ability, friendship | the whole `FMon` is moved, nothing is made anew |
| Eggs | moved as Eggs with their steps. Day Care's waiting Egg (`Care.Seed`) is dropped, as no one has taken it |
| Wounds | healed, as boxes do (`Boxes.cpp:15`) |
| Levels above the cap | allowed: they only gain no Exp. until the cap is raised. 1 to 100 is still checked by `Unpack` |
| Their Trainer | an `FMon` has none; the Summary shows the player's name (`Menus.cpp:903`), which is the same person |
| Medicine, Balls, Berries, held things (pockets 0, 1, 3) | added up to 999 (`Shop.cpp:10`); what is over stays with the man |
| TMs (pocket 2) | one of each is enough (`Shop.cpp:21`): taken if missing |
| HMs, key items (items 420-425, pocket 4) | **never**. Scripts ask for them (`Story.cpp:434`), and the sequel gives its own |
| Money | added up to the limit (`MAX_CASH`, `Shop.cpp:10`); the rest stays |
| Legends and gifts that both games have | both are kept. They are different Pokemon, honestly caught |
| Twice the same one | impossible: it is taken out of the parked game in the same step, and both are in one file |

```cpp
// Moves what fits from Old to S and says what stayed. Touches nothing but the two, so a check needs no scene.
struct FFetched { int Mons = 0, Left = 0; };
FFetched Fetch(const FDex& Dex, FStory& S, FStory& Old, bool bMons);
// The caller: Unpack(parked, bPlace false) -> Fetch on copies of both -> Pack and check the parked one again -> only then put both in place
```

**A gift of this design:** Boundless's scripts already ask about the first game, through the Memory Link commands (0x2B2 to 0x2B7): 20 uses in the script files converted so far. They are left out today. With the first game parked whole, `MemoryLinkCheckFlag`, `GetVar`, `IsPlayerLinked` and the player's name can be answered from the real Black save. That is why the whole save is parked and not only its Pokemon.

## 4. Swapping the version inside a game

Black 2 and White 2 share zones, scripts, flags and vars, so a swap is `Game` 23 to 22 and a fresh `Load` of the place. Nothing is parked and nothing converted.

**No flag number differs.** The same flag stands for something else. In the nine converted files that ask for the version (12 times; 40 files and 78 times in the whole ROM):

| Kind | Example | Swapped in the middle of the story |
|---|---|---|
| Who stands there | Plasma Frigate, zone 552, file 1104: other people move, by vars `0x40F1` and `0x40F2` | someone may be left in the wrong place |
| Who fights | Nimbasa, zone 329, file 658: another trainer number | that one may be beaten already, or never be |
| One-time gift | Floccesy, zone 440, file 880: Gible in Black 2, else Dratini | the flag is set either way, the other one never comes |
| Words only | `ActorMessageVersioned`, always the third number today (`Story.cpp:318`); the second is the other version's | harmless |

| Part | Safe at any time | Only after the story |
|---|---|---|
| Theme, title, words | yes | |
| Wild Pokemon, shops | yes, from the next step or visit | |
| People, trainers, gifts, legends | | yes |

So: **the man only after `CLEARED`**, never with a script, battle or companion running. He loads the place anew without `Visit` (`RemasterGame.cpp:282-287` clears the zone's own numbers, `:333` puts the people out again). He must stand in a place that is the same in both versions.

**The debug menu** may swap at any time, as the user wishes. It writes the same `Game`, and its line should say that the story can get confused. It must not offer 20 and 21 while their files are missing.

One-time things need a short list per version (flag, what it gives). On the first swap those flags are cleared once, so the other version's gift can be had, and a mark per version stops a second round. This list can only be written with all scripts converted.

White 2's wild tables are not in the Boundless Black 2 ROM. They need a source of their own. Until then a swap changes theme, words and scripts.

Black to White works the same way, in the time between the credits and the move.

## 5. Order of work

Each step leaves a game that runs as today.

| # | Step | Test | Today? |
|---|---|---|---|
| 1 | `Game`, `Parked`, version 14, `GameOf`, `bPlace`, `.kept-` copy | `-SaveCheck`: versions 1-13 give 23; 14 round trip with and without Eggs; parked bytes come back equal; broken parked bytes still load; nested and wrong `Game` refused. Then load a **copy** of the player's save and compare party, boxes, flags | yes |
| 2 | Scripts and title ask `Game`: 0xE0 and 0x49 (`Story.cpp:305`, `:318`), "BLACK 2 DELUXE" (`Title.cpp:228`). Title uses `Saved.Story.Game`, as it is drawn before Continue | zone 440's gift and zone 64's words with 22 and 23 | yes |
| 3 | Take the loading of files out of `BeginPlay` (`RemasterGame.cpp:64-91`) into `ReadGame(int)`: new objects, swapped in only when all are read; `ReadSave` calls `GameOf` first | `story.ps1` all right; `ReadGame` ten times in a row, same zones, memory level; files taken away: notice, save file byte for byte the same | yes |
| 4 | 0x156 sets `CLEARED`; `Fresh`, `MoveOn` | **stand-in**: a copy of `extracted/game` as `extracted/bw/game` under `-Game=21`. Finish it by a test word, move on, stop before saving: still 21. Move on, save, load: 23, one parked, a `.kept-` file, no question asked | yes, with the stand-in |
| 5 | `Fetch` | like `-BoxCheck`: 720 into empty, nearly full and full boxes; party, Eggs, shinies, held items; 999 items; key items stay; before and after, the count of Pokemon in both together is equal | yes |
| 6 | The man: swap and fetch | stand before him without and with `CLEARED`; swap twice and compare the flags | rules yes; his place and words need the user |
| 7 | Memory Link commands answer from the parked game | zone 329's script with and without a parked game | partly; flag numbers need Black |
| 8 | Black/White converters with the shifted numbers (section 1) | every number found by name; no zone below 10000; no picture of a wrong person | no, needs the data |
| 9 | New game: region, then Black or White, only if `extracted/bw/game/scenes.json` is there | files away: Black 2 starts as today. Files there: Black 2 cannot be started | screen yes, real use no |
| 10 | More regions | a design of its own: `Regions[]` (`TownMap.cpp:14`, `:167`) and whether the party travels along | no |

Step 1 should be done together with the debug swap that is being made now. If that one keeps its version anywhere else, there will be two truths.

Seen on the way, not part of this: Battle Points are counted in two places, `Records[0xF002]` (`Story.cpp:448`) and var `0x7F10` (`Tournament.cpp:8`, `:65`).

## 6. Questions for the user

| # | Question | Recommendation |
|---|---|---|
| 1 | What completes Black/White: the credits after N and Ghetsis, or also beating Alder? | The credits. That is the end of the story; nobody is sent back for Alder |
| 2 | When can the old Pokemon be fetched: after the sequel's Champion, or some from the first badge? | After the Champion (section 3) |
| 3 | You have a Black 2 journey now. When Black arrives, starting it would ask to replace that one (a copy stays on disk, but the game cannot open it). Should there be several save slots first? | Yes, before step 9. `SaveFile` takes any name already (`Menus.cpp:234`), so it is mostly a screen |
| 4 | Is the hero of the sequel the same person (same name, number and Dex; the avatar can be changed), though in the original it is somebody else? | Yes. It makes the collecting make sense |
| 5 | After a swap, can the other version's one-time Pokemon be had as well? | Yes, each once |

## Not checked

- Nothing was compiled or run. Commands were counted by reading the ROM's scripts with our own command list; files with commands it does not know may hide a few more.
- There is no Black, White or White 2 ROM on this PC. All about their own numbers is an assumption until a converter has read them.
- How long changing the loaded game takes (step 3) was not measured.
