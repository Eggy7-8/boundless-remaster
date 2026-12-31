# How to play

Double-click `Play.bat` in the project folder. Turn the PS5 controller on first (cable or Bluetooth).

| | PS5 controller | Keyboard |
|---|---|---|
| Walk | D-pad or left stick | arrows or WASD |
| Run | hold circle | hold X or left Shift |
| Talk, read, confirm | cross | Z or Enter |
| Back | circle | X or Backspace |
| Menu, with "Quit to desktop" | Options | Escape |
| Choose an answer | D-pad or left stick, then cross | arrows, then Z |

It opens on the title screen: cross, then "Continue" or "New game". Save in the menu (Options). Trainer battles are real; after a lost one you wake up where you were last healed indoors (at first, your own room).

The save is `saves\boundless.sav`; the one before it is `boundless.sav.bak`, which is taken by itself when the newer one is damaged. Copy both to keep them safe.

Wild battle: Options, then "Wild battle", while in the city.

The menu's row with the gear ("... confirms, ... runs") swaps cross and circle, and the names in the text follow.

# How to build, run and test

Paths: engine `C:\Users\blake\Epic Games\UE_5.9`, this project `C:\Users\blake\Documents\Boundless Remaster`. The ROM is only read, from
`Boundless Deluxe\roms\`. Needs Python with Pillow, and Visual Studio 2022 with C++ and the .NET Framework 4.8 SDK.

1. ROM to files (2 seconds, writes `extracted/`):
   Everything at once, the safe way: `bash convert/all.sh` (all converters in their order, then the import). Never run `aspertia.py` or `battle.py` alone: they empty folders that the others fill (options, Town Map, Pokedex, title pictures).
   `python -X utf8 convert\aspertia.py "C:\Users\blake\Documents\Boundless Deluxe\roms\Boundless Black 2 v1.1.0.nds"`
   Pokemon, moves, trainers and encounters, into `extracted/data/`: the same with `convert\data.py`.
   The wild battle, into `extracted/battle/` and `extracted/mons/`: the same with `convert\battle.py`, always after `aspertia.py`.
   Music, effects and cries, into `extracted/sound/` (30 seconds the first time, then only what is missing): the same with `convert\sound.py`, after `battle.py`.
   The title screen's art, and how the avatars throw: the same with `convert\title.py`, always after `battle.py` and `avatars.py`; its materials alone: `convert\import.ps1 -Title`.
   Professor Juniper's opening and Bianca's case: the same with `convert\opening.py`, always after `title.py`; then `convert\sound.py`.
   The options' words, the Town Map and the words for nicknames: the same with `convert\options.py`, always after `aspertia.py`.
   The maps themselves are drawn by `convert\map_art.py` (about 30 seconds, called by `options.py`; the world comes from `art/world/regions.png`). After a change: `options.py`, then `convert\import.ps1 -Maps` (30 seconds, only the maps).
   The logo at the start: `convert\boot.py`, always after `aspertia.py`; it needs no ROM. Tests with `-Play` skip it unless they get `-Boot`.
   The Pokedex: the same with `convert\pokedex.py`, after `battle.py`, and again when places are added (it lists who lives where).
   The Trainer Card: the same with `convert\card.py`, after `battle.py`. Both before step 3.
2. Compile the C++ (about 30 seconds): `...\UE_5.9\Engine\Build\BatchFiles\Build.bat BoundlessRemasterEditor Win64 Development "-Project=<project>\BoundlessRemaster.uproject"`
3. Files to Unreal assets (writes `Content/Boundless/`), after step 1 changed models, textures or sprites:
   `...\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe "<project>\BoundlessRemaster.uproject" -run=pythonscript "-script=<project>/convert/unreal_import.py" -unattended -nosplash -AllowCommandletRendering`
   (without a renderer it can't build materials; the first time ever it builds the engine's shaders for some minutes).
4. Test without a window: `convert\test.ps1 "rD5 S:street F Q" -Size 3440x1440`. The words press the controller's buttons:
   U D L R + tiles walk, r before it runs, A confirm, B cancel, M menu, W2 waits, G goes through a whole scene,
   C1 or CB answers the next question with the second row or back (after A or a trigger, put W1 before G), S:name saves `pictures\name.png`, F logs the frame rate, Q quits.
   `-Sound` uses the real audio engine (silent: the game isn't the window in front). `-More '-Record'` writes what would be heard to `pictures\sound.pcm`
   (16 bit, stereo, 32728 Hz) and `-More '-LogCmds=LogRemasterSound Verbose'` logs each sound.
   Y is like G but stops when the opening or the choice of the first Pokemon begins; K:Enter presses any key of the keyboard.
   Bare U D L R move a cursor. P:Save picks the row of a menu or question that begins with "Save" (P:Pok, P:Bag, P:Wild, P:Yes); a menu must be open or opening.
   Tests save to `saves\test.sav`, or `-More '-Save=name'` to `saves\name.sav`, never to the player's. In a battle, T waits for the next choice or the end, and X fights to the end with the first move.
   `-More '-Seed=5','-Set=P498:8,I4:9'` makes the luck repeat and gives a level 8 Tepig and nine Poke Balls. `-More '-BattleCheck'` tests the rules alone.
   `rN:12,5` walks to a tile by itself, through scenes and battles; `rN:z446` into that zone, `rN:p2` up to that person, `rN:s14` to that sign. `+:P59:60` gives a Pokemon at the front of the party, `+:` alone makes everyone well.
   `convert\story.ps1` plays the whole story by itself from New game to the fourth badge and the Driftveil Drawbridge (21 pieces, three at a time, about 8 minutes; `-InOrder` in one unbroken run) and says where it gets stuck: run it after every merge. `-From 5` starts at that piece. `-More '-SaveCheck'` tests damaged and old saves; `convert\controller_check.ps1` every screen with a controller; `convert\profile_field.ps1` the speed.
   `-Pad` also takes the real controller; F then logs which devices are there, the last one used and its left stick.
   `Z:zone,x,z` goes to another place at once. `-At 'zone,x,z'` (with the quotes) starts elsewhere without Mom's scene (427 the city, 435 the Center), and `-More '-Set=40A1:3,F742:0'` at another point
   of the story: variable 40A1 is 3 and flag 742 down. 40A1 counts the opening: 1 Hugh along, 3 met Bianca, 4 has a starter, 6 after the Center.
   `-Fast` runs about four times as fast. The log line after a walk says where it ended.

Run PowerShell, not Git Bash, for the engine's .bat files: the space in "Epic Games" breaks them there.
