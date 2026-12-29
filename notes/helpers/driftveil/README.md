# driftveil: from the drawbridge to the road to Chargestone Cave

`change.patch` is made against commit `9c00207` (Nimbasa). My copy: `%TEMP%\br-driftveil`.

**Ready to take in: part 1, the whole story of this stretch** (every scene in the table below played to its end). Still to come in part 2: `story.ps1` pieces from 22, the remaining pictures by day and at 21:00, frame rates, side scenes, Nimbasa and Routes 4 and 5 in the other seasons.

## What it does

- **The zones**: Driftveil City (96) with its Center, hotel, homes, market (105), gate (106) and Rood's house (104); Clay's Gym (98, 97); the tournament's grounds, hall and stadium (191 to 193); Route 6 (331) with its laboratory and house (332, 336) and the mouth of Mistralton Cave (333); the Plasma Frigate's deck (552); the way into Chargestone Cave (194); Relic Passage (503 to 507); the Hidden Power homes (543 to 550); 603.
- **Clay's mine**: belts, lamps and lifts, which the game's code places and not the map (`a/1/3/8` and overlay 96). Walk on from a belt's end the way it runs and it carries you; the lamp where you arrive goes on. The ROM paints darkness round each lamp; here the mine is dark and the lamps are real light.
- **The Driftveil Tournament**: entry with three Pokemon (they are lent copies, healed between rounds, no Bag), the board, the hall's calls, Hugh, Cheren and Colress with their own lines and tunes, the prize. Their Pokemon come from the ROM's own pools, at Boundless's level 38.
- **The frigate**: off the city's coast for as long as the ROM has it there (`a/0/1/0`), and its deck with the double battles beside Cheren and Hugh.
- N's Zorua, Clay's Excadrite, Surf from Cheren, Cobalion.
- A form without a number of its own in the ROM (Deerling's seasons) uses the ordinary one instead of stopping `battle.py`.

## Putting it in

`bash convert/all.sh` (all converters are needed; zones and Trainers are new), build, `convert\import.ps1`. `convert/driftveil.py` is used by `aspertia.py` and `battle.py` and is not run by itself.

## Replaying a scene

`convert\test.ps1 "<play>" -At <zone,x,z> -Fast -Limit 280 -More '-Set=...','-Save=nimbasa','-Hour=12'`, always with `40A1:7`, and with `P59:70` where no other `P` is named.

| Scene | `-At` | `-Set` besides | Play | Afterwards |
|---|---|---|---|---|
| Hugh and the grunts at the bridge | 96,70,47 | 40C3:0 | `W1 L9 W1 G` | 40C3=1 |
| Rood, his battle, his house, N's Zorua | 96,38,14 | 40C3:1 | `W1 L4 W1 G N:p4 A W1 G W2` | 40C3=3, F719 |
| The Gym's lift and first belts | 98,8,5 | 40C3:3,F719:1 | `W1 U1 A W1 G W1 N:6,61 U1 W4 G W1 N:7,51 W1 G N:8,51 R1 W4` | |
| Clay, badge, Excadrite, up again, Hugh outside | 97,46,20 | 40C3:3,F719:1,P430:80 | `W1 N:46,18 U1 A W1 G W1 G W1 G W1 N:z96 W1 G` | badge 4, 40C3=5, 40C5=1 |
| Clay shows the tournament | 96,16,22 | 40C3:5,40C5:1,F1001:1 | `W1 N:z106 W1 N:z191 W1 N:32,22 W1 G` | 40C6=1 |
| The tournament, whole | 192,15,12 | 40C6:1,F2441:1,F892:1,F891:1 | `W2 N:p0 A W1 C0 C0 W1 G W2 G` | 40C6=2 |
| The Shadow Triad, on board, the first grunts | 191,37,20 | 40C6:2 | `W1 G W1 N:z552 W1 G` | 40F0=2 |
| Beside Cheren | 552,11,31 | 40F0:2 | `W1 N:p1 A W1 G` | 40F0=3 |
| Beside Hugh, Zinzolin, thrown out | 552,11,31 | 40F0:3 | `W1 N:p0 A W1 G W2 G` | 40C6=5, 40C9=1, 40CA=1 |
| Route 6: Cheren's Surf, Cobalion, the cave | 331,61,53 | 40C9:1,40CA:1 | `W1 N:43,21 L1 G W1 G N:z331 W1 N:8,13 W1 G N:7,13 L1 W1 G W1 N:z194` | 40CA=2 |

In these lists a walk is dropped when a Trainer interrupts it, so name it twice. While a belt runs, wait (`W4`).

## Checked

Build without errors; import 0 problems; `-BattleCheck` 0 wrong; `-OwnCheck` 0 wrong; `git apply --check` on a fresh clone.

## Left out or unsure

- Only the Driftveil Tournament; the big ones later. The hall's moving lights, portraits and crowd are left out. Cheren's and Colress's natures are not read. Battle Points are only counted (variable 7F10), nothing sells for them yet.
- Deerling keeps one look in all seasons.
- The other change of map (event 3, matrix 9) is not done; nothing here needs it.
- White patches on the ground in the pictures are winter's snow (tests run by today's date); `-Season=0` shows spring.
- Relic Passage and the side houses are converted, but not walked through yet.
- One run of the Gym from the lift to Clay went over its 280 seconds in Clay's battle; the same battle by itself ends well.
