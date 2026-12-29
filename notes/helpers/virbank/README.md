# virbank: from Route 20 to the second badge

`change.patch` is made against commit `067c20d`. My copy: `%TEMP%\br-virbank` (its pictures are in `pictures\`).

## What it does

- **Twelve zones**, all read from the ROM like the earlier ones: Virbank's gate (447), Virbank City (448), its homes (449 to 451), the harbour house (452), the way to Pokestar Studios (453), Center (454), Gym hall (455) and stage (502), Virbank Complex outside (456) and inside (457). Route 20, the city and the Complex are walked without a break; every door works.
- **The story up to the Toxic Badge**, and after it Team Plasma at the dock, HM01, the grunt on Route 20 and the captain's return, up to the moment the ship sails (Castelia, zone 38, is not made).
- **Boundless' own changes** come from its scripts: Lt. Surge guards the stage until the power is back, and Roxie only fights once Nicky and Billy Jo have stopped playing.
- **Wild Pokemon** of the Complex, trainers' pictures, moving sea and grass.
- **A bug of the finished zones:** item balls and trees to cut were never drawn. They have one picture, and the game asked for their third (`Pose` in `RemasterGame.cpp`). They are visible now, everywhere.
- **Another one:** picking up a ball in a finished zone made the wrong person vanish; the script now knows who it belongs to (variable 8011).

Pokestar Studios (566, 568, 574, 586) is not included: the story to the badge and the ship runs without it. Its door says "This way isn't part of the first piece yet."

## Putting it in

`battle.py`, one line, conflicts with the newest commit (`5021000`), which changed the same check. Use `git apply --3way` and keep both conditions:

    sizes = [...]; assert kept[2] - kept[0] == 96 or all(min(...) - 14 < ... for k in (0, 1)), (i, box, kept)

that is, my `sizes = ...` line with `kept[2] - kept[0] == 96 or` put in front of `all(`. The other four files merge by themselves. Merged like this, `data.py` and `battle.py` ran through on `5021000` (252 Pokemon with pictures) and it built without errors; the import and the game were not run on it, only on `067c20d`.

Then, in this order: `aspertia.py`, `data.py`, `battle.py`, `title.py`, `opening.py`, `sound.py` (and `boot.py` on the newest commit), then `convert\import.ps1`, then build. `aspertia.py` empties the folder for the interface's pictures, so the ones after it must always follow. Without the new `story.json` the game stops at Mom's call.

## Replaying a scene

`convert\test.ps1 "<play>" -At <zone,x,z> -Fast -More '-Set=...','-Save=virbank','-Hour=12'`. `G` plays a scene and its battles (after walking into a trigger put `W1` before it, or it comes too early). `P59:70` gives an Arcanine that wins everything. Always set `40A1:7`.

| Scene | `-At` | `-Set` besides `40A1:7,P59:70` | Play |
|---|---|---|---|
| Mom calls | 448,2,10 | `40AC:0` | `W1 R1 W1 G W1 Q` |
| Captain and Roxie quarrel | 448,12,10 | `40AC:1` | `W1 R1 W1 G W1 Q` |
| Foreman asks for help | 457,16,26 | `40AC:2` | `W1 L1 A G W1 Q` |
| Isaac, the last worker | 457,29,51 | `40AC:2,F306:1,F308:1,F309:1` | `W1 R1 A G W1 Q` |
| Power is back, TM94 | 457,16,26 | `40AC:2,F306:1,F307:1,F308:1,F309:1` | `W1 L1 A G W1 Q` |
| Lt. Surge refuses | 455,8,3 | `40AC:2,40AA:1` | `W1 U1 A G W1 Q` |
| Lt. Surge fights | 455,8,3 | `40AC:2,40AA:1,F12464:1` | `W1 U1 A G W1 Q` |
| Roxie, badge | 502,9,3 | `40AC:2,F12464:1,F12465:1,F270:1,F271:1` | `W1 L1 A G W1 Q` |
| Dock, grunt, HM01 | 448,46,30 | `40AC:3,F726:1,F725:1,F724:0` | `W1 R1 W1 G W1 A G W1 Q` |
| Grunt on Route 20 | 446,27,26 | `40AC:6,40AB:5,F701:0,F702:0,F726:1` | `W1 D1 A G W1 Q` |
| Captain is back | 448,46,30 | `40AC:7,F726:0,F725:1,F724:1` | `W1 R1 W1 G W1 Q` |
| Off to the ship | 452,6,6 | `40AC:8,F722:0,F723:0` | `W1 U1 A G W1 Q` |

Variables: `40AC` is the city's story: 0 arrival, 1 call taken, 2 quarrel seen, 3 badge won (4 also starts the dock scene), 5 dock, 6 HM01, 7 grunt on Route 20 beaten, 8 captain back. `40AA` Gym hall entered, `40AD` leaving the Gym, `40AB` Route 20. Flags: 306 foreman asked, 307 Isaac, 308 Mitchell, 309 Nathan, 12464 power on, 12465 Surge beaten, 270 Nicky, 271 Billy Jo.

## What the tests showed

- Every scene of the table played to its end, with its battles won. The badge, TM09 and the place were saved, and a new start went on from there ("goes on: zone 502 at 3,6").
- `-BattleCheck`: 0 wrong (3531 won, 352 lost, 534 got away, 583 caught); weather and sound checks 0 wrong too. Last import: 0 problems. Build: no errors.
- Also played: nurse, both clerks, the Great Ball trade, an item ball (picked up, still gone after coming back), the tree to cut (457, 4,24, needs `I420:1`), a wild Koffing. Wild Pokemon are rare: Boundless' table says 1 step in 100.
- All twelve zones looked at by noon and at night; the sea moves.

## Script commands left out

- **To be seen or heard, worth making later:** 0x154 the ship's film; 0x19B the badge's film; 0x11E the Gym's victory party; 0x291, 0x292 the band's moving instruments; 0xA4 their parts of the tune do not fall silent one by one; 0x8B the tune when a trainer looks up; 0x13F, 0x141, 0x142 camera moves; 0x22D, 0x19C, 0xC7 effects, also of Cut; 0x2AC leaf pile; 0x17A the gate's notice board; 0x23F place name.
- **Not needed here:** waits 0x2E, 0x2F, 0x30, 0x32, 0x4B, 0x8E; 0x75; 0xD2 season; 0xDA; 0x14A, 0x14B; 0x276 Funfest; 0x2DA.
- **In the Center:** 1000 (wireless), 1001, 1005, 1006 (Mystery Gift, Medals). The Center's entry script stops at 1000 with an error in the log, as in the earlier Centers.

## Unsure or simplified

- Mom's call is words on black, without faces. The foreman's Habitat List question is always "not full".
- The power cut is only told in words; I found nothing in the scripts that darkens the city.
- On an ultrawide screen the land ends in sight at the west and east of the Complex, as it already does at the ranch.
- Two trainers at once still fight one after the other. Battle stages are left to `stages2`.
- `battle.py` checked a Pokemon's first frame against its still picture; Koffing's gas comes and goes, so it now compares with the smallest and largest frame. Nincada (back) and Sewaddle (front) stand still.
