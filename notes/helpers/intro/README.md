# intro: Professor Juniper's opening, and choosing the first Pokemon

Patch: `change.patch`, against 30562bb. Working copy: `C:\Users\blake\AppData\Local\Temp\br-intro`.

## What it does

- **Opening** (`Source/Remaster/Opening.cpp`). "New game" fades up on Juniper's laboratory (the ROM's own room, zone 396) with sunlight through
  a window. She stands at full height, throws her Ball, Cinccino drops out with its cry, the player steps in, the name is typed, and it fades to
  the bedroom and Mom's scene. Words, pictures, Pokemon and music (1008) come from the ROM.
  Confirm goes on quickly; Options/Escape skips to the name.
- **Name**: a board for the controller or the arrows; the keyboard's letters also type. Up to 7 letters, "Nate" is filled in. The game uses the name in
  the story, battles, menus and saves. Saves are now version 5; older ones still load, as Nate.
- **First Pokemon** (`Source/Remaster/Starters.cpp`). Black 2's own scene: its Bianca, case, Balls, movements and camera path, in the battle's
  clearing under the light of the hour. Left and right pick a Ball, it opens, the animated Pokemon drops out with its cry, name and kind, then
  "Is this the Pokemon you want?". NO puts it back. The story gets the same answer as before (0 Snivy, 1 Tepig, 2 Oshawott). If the
  converted files are missing, the old plain question comes instead.
- `Staging.h`: what the two scenes share. `convert/nitro.py`: skinned models (command 9), and a scale that was applied twice after command 0x14;
  `aspertia.py` run again with it gives all 133 meshes unchanged.

## After applying

1. `python -X utf8 convert\opening.py ROM` (after `title.py`; run it again whenever `aspertia.py`, `battle.py` or `title.py` ran)
2. `python -X utf8 convert\sound.py ROM` (adds tune 1008 and Cinccino's cry)
3. Build (new module: ProceduralMeshComponent, part of the engine), then `convert\import.ps1`

## Tests (all with `-Fast`; 1920x1080 and 3440x1440)

| Command | Showed |
|---|---|
| `test.ps1 "W2 A W0.5 P:New V:op,0.5,24 W4 A W1 A W0.6 A W1.5 A W4 A W1 Q"` | the opening up to the Pokemon |
| `test.ps1 "W2 A W0.5 P:New W4 A W0.5 M W1 A W0.6 A W0.8 K:BackSpace K:BackSpace K:BackSpace K:BackSpace K:Z K:O K:E K:Enter W0.8 A W1 G W1 M W1 P:Save W1 G W1 Q" -More '-Save=intro'` | skipped, "Zoe" typed, Mom says "Zoe! I'm home!", saved |
| the same save, then "Continue" | still Zoe; the same save rewritten as version 4 loads as Nate |
| name with the pad, "BACK", and answering NO once | back to the board, then on with the new name |
| `test.ps1 "W1 U2 W0.3 U W0.2 A Y V:sta,0.45,13 W7 V:stb,0.4,24 L W0.8 A W3.2 D A W1.2 R W0.5 R W0.8 A W3.4 A W3 G W1 Q" -At '427,4,8' -More '-Set=40A1:3,F742:0','-Hour=14'` | Snivy, NO, then Oshawott, YES: "Oshawott joins, level 5", and the script runs to its end |
| Tepig and Snivy chosen the same way; `-Hour=22` | right each time; night looks right |
| `test.ps1 "W1 Q" -At '427,4,8' -More '-BattleCheck'` | 0 wrong |

New test words: `Y` (like G, but stops when one of these scenes begins) and `K:<key>`.

A test that hangs before its first log line is waiting for another Unreal build: one build at a time on this computer.

## Left out, or not sure

- Boy or girl: left out, the field only has Nate. Hugh's name is not asked either, and Boundless's "How do you look?" lines are left out.
- One plant of the laboratory is left out: it stood in front of the player.
- The pictures were judged from films. Nobody has listened to the sound (it was off in these tests), and no real controller was used, only its simulated buttons.
- The Ball's yellow ring from the ROM is switched on for the picked Ball but can hardly be seen; the lifted Ball and arrows show the choice.
- What tune 1009 is for is unknown; it is not used.
