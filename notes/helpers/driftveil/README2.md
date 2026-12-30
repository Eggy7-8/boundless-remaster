# driftveil, part 2: checks, seasons and what they brought up

`change2.patch` is made against commit `5acd59f` (Driftveil to the fifth badge). It holds only what is new since part 1. My copy: `%TEMP%\br-driftveil`.

**Ready to take in: all of it.** With this the task is done.

## What it changes

- **A crash mended** (`Water.cpp`): the reflections' material was held by a bare pointer. After a while in a room without water Unreal cleared it away, and the next place with water ended the game. Found on Route 6 after Cheren's talk; it could happen at any lake.
- **Wild battles in scenes**: a caught Pokemon, or one that got away, counted as a lost battle for the scene, and "was it caught?" was left out. Both are answered now, for every legendary to come as well.
- **`CallWildBattleEx`** is species, level, form (not form, level). The Hidden Grotto gives the same Pokemon as before.
- **Battles that never took place**: a Pokemon that only a scene brings had no battle pictures, and its battle silently counted as won. Converted now: Bulbasaur (Route 5's grotto), Zorua (N's gift, 570, and the wild Hisuian one, 1391), Groudon (507), Hoopa (504), Ting-Lu (158). They are a list by hand in `battle.py`; I searched the scripts of 125 zones for more, not those of 427 to 445, 489 and 614.
- Such a battle now writes `no pictures for the battle with <number>` into the log. Whoever makes new zones should look for it.
- **`story.ps1`**: pieces 22 to 29, from the drawbridge to the mouth of Chargestone Cave. The Gym is two pieces: to the third belt, and from there to Clay and back up.

## Putting it in

`battle.py` has new Pokemon, so `bash convert/all.sh`, build, `convert\import.ps1`.

## Checked

- `story.ps1 -InOrder` on 5acd59f: all 29 pieces right, from New game. It ran before the changes to wild battles and pictures. After the first of them pieces 20 to 29 ran again, all right; after the last pictures only piece 22, and the scenes in the table.
- Build without errors, import 0 problems, `-BattleCheck` and `-OwnCheck` 0 wrong, `git apply --check` on a fresh clone.
- Clay by himself, from his platform to Hugh outside, takes about 50 seconds. The run that went over its time did not repeat: the same battle ended normally, and the whole Gym passed as one piece too.
- Pictures of every new zone by day, and of all those outside at 21:00.
- **Nimbasa, Route 4, Route 5 (and Route 6) in spring, summer and autumn**: grass and trees change as they should, nothing to mend.
- **Side scenes**: Deerling's gift, Season Research Lab, market, homes, Big Root, Charles (won), the townsfolk, the wild Zorua: beaten, caught and run from, each with its own words.
- **Relic Passage**: its doors to Castelia's sewers (495), between 503 and 504, and from the Clay Tunnel (506) to Driftveil. The workers before 507 stand there as in the ROM. The passage was not walked from end to end: boulders bar the way.

Frame times at 1280 x 720 with full pictures, average: hall 5 ms, stadium 5 ms, frigate 5 ms, mine 7 ms, Route 6 6 to 8 ms, the cave's mouth 10 ms, Driftveil 16 ms, the tournament's grounds 17 ms. The last three were measured while the computer was busy with something else as well (Route 6 showed 26 ms in that run).

| Scene | `-At` | `-Set` besides `40A1:7` | Play |
|---|---|---|---|
| Charles | 96,8,34 | `40C3:5,40C5:1,F719:1,P430:80,P445:90,P112:80` | `W1 N:p0 A W1 C0 C0 W1 G W1 N:p0 A W1 G` |
| The wild Zorua (only with a Zorua in front) | 96,78,44 | `40C3:5,40C5:1,F719:1,5032:1,P570:60` | `W1 N:p21 A W1 G` |
| The same, caught | 96,78,44 | as above, and `I1:9` | `W1 N:p21 A W14 T D W0.3 A W1.5 A W1.5 A W12 B W2 B W4 A` |
| Hoopa, Groudon, Ting-Lu (after the League) | 504,38,25; 507,14,30; 158,41,74 | `F2400:1,P59:90` | `W1 N:p11 A W1 G`; `W1 D W0.3 A W1 G`; `W1 N:p22 A W1 G` |
| Grotto | 518,15,22 | `7F00:1,P59:70` | `W1 N:15,14 U1 W1 A W1 G X G` |
| Deerling | 332,6,8 | `40C9:2,40CA:1,P59:70` | `W1 N:p8 A W1 G` |
| Big Root | 550,7,8 | `P59:70` | `W1 N:p0 A W1 G` |

## Left out or unsure

- As in part 1: the big tournaments, the hall's lights and portraits, Cheren's and Colress's natures, map event 3, Deerling's looks by season. Charles asks for three Pokemon, but fights one against one.
- Groudon beat my level 90 Arcanine; the player then woke at home, as after any lost battle. Beating or catching him was not played.
- What sets `5032` to 1, so that the wild Zorua appears, was not looked for.
