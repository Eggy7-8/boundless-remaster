# castelia: from the ship's landing to the third badge

`change.patch` is made against commit `00ec4ad`. My copy: `%TEMP%\br-castelia` (its pictures are in `pictures\`). City, sewers and Gym come as one patch: when the city stood, the Gym already did too, and both use the same code for places whose tiles do not lie where they are seen.

## What it does

- **The zones**: the harbour road (28), the plaza (30), the avenues and lanes (31 to 35), the piers (36 to 40), the houses, shops, Center and offices on them (41 to 61), the sewers (495 to 499), the hidden clearing (500), its neighbour (501), Burgh's Gym (29) and his own room (488).
- **Streets on curves.** The ROM lays the tiles of the harbour road, the plaza and the Liberty Pier along rails (`a/0/7/8`). They are walked straight as tiles and shown on the curve, and the camera turns along as the original's does.
- **The ROM's own camera** for each street (`a/0/5/9`): the harbour road is seen from 21 degrees, the avenues from 27 to 43, the piers from 52. The sewers keep the usual steep view, or their walls would hide who walks behind them.
- **The ship's film** (0x154): nine seconds, first beside the ROM's own ship on open water, then up behind it, with Castelia ahead. Confirm skips it.
- **The badge's film** (0x19B), for all eight badges, boy and girl: the ROM's badge case rises, opens, the new badge shines and drops into its place, beside those won before. 4.8 seconds, Confirm shortens it. Roxie's badge has it now too.
- **Two Trainers at once** (0x86): one after the other, the second right after the first; the story only goes on when both are beaten. Losing to either is a defeat.
- **The Gym**: into a cocoon, along the thread with the camera, out of the other one, over three floors, and up to Burgh and back. The two cocoons that break open in the story (flags 265 and 266) stay closed until then.
- **Crowds**: ten people hurry up and down each avenue where the ROM asks for its rush of people (0x134), with the ROM's two pictures for them. Whoever finds somebody in the way waits about a second and turns round.
- **Story commands** new here: rail places 0x71, 0x72; 0x75 and 0x78 (off the Bicycle before boarding); 0x3A, 0x3B, 0x4A messages; money 0xFA, 0xFB; 0xFE, 0x102; 0x13F, 0x141, 0x142 are answered at once, our camera is always free.
- **Mended on the way:**
  - `nitro.py`: a normal on a lit material takes back the vertex colour. It made some houses black. About fifty models change slightly, some of them in earlier zones (Aspertia, homes, Centers, school); I compared four of those places before and after.
  - `Act`: hops are 44 to 51 and codes from 52 on were read two too low.
  - `unreal_import.py` deletes an old mesh before it imports it again; old material slots stayed on it.
  - Very wide models are cut into pieces of 32 tiles, or their shade turns black.
- `convert\story.ps1` goes on from the ship to the third badge: pieces 11 to 15; piece 11 sails. HOW-TO names `Z:` too.

## Putting it in

`aspertia.py`, `data.py`, `battle.py`, `title.py`, `opening.py`, `options.py`, `pokedex.py`, `card.py`, `sound.py`, then build, then `convert\import.ps1`. Everything from `aspertia.py` on is needed: the zones, their models and pictures are new. `convert/castelia.py` is used by `aspertia.py` and is not run by itself.

## Replaying a scene

`convert\test.ps1 "<play>" -At <zone,x,z> -Fast -More '-Set=...','-Save=castelia','-Hour=12'`, always with `40A1:7,P59:70`.

| Scene | `-At` | `-Set` besides | Play |
|---|---|---|---|
| Sailing from Virbank, film | 452,6,6 | `40AC:8,F722:0,F723:0,40AE:0` | `W1 U1 A W2 A W2 A W2 A W1 A W15 G W1 Q` |
| Hugh on the pier | 40,6,14 | `40B2:1,F754:0` | `W1 G W1 Q` |
| The Bicycle | 28,60,13 | `40E2:1` | `W1 G W1 Q` |
| Iris and Clyde | 31,23,48 | `40B1:0` | `W1 R1 A G W1 Q` |
| Iris on the harbour road | 28,92,8 | `40B1:1,F751:0` | `W1 L9 W1 G W1 Q` |
| Iris at the sewers' pier | 28,114,9 | `40B1:2,F753:1` | `W1 L2 W1 G W1 Q` |
| Iris on the pier, after the sewers | 40,12,19 | `40B2:3,F752:1` | `W1 L2 W1 G W1 Q` |
| Hugh joins in the sewers | 495,85,20 | `40B3:0` | `W1 L2 W1 G W1 Q` |
| Further in | 495,57,20 | `40B3:0,F755:1` | `W1 L2 W1 G W1 Q` |
| Two grunts, Burgh, Colress, HM04 | 495,50,12 | `40B3:0,F755:1,4030:0` | `W1 U3 W1 G W1 Q` |
| The same, lost | 495,50,12 | `P501:5` for `P59:70`, `40B3:0,F755:1,4030:0` | `W1 U3 W1 G W2 Q` |
| A thread in the Gym | 29,16,14 | | `W1 U1 W1 U1 W4 G W1 Q` |
| Jack, last Trainer | 29,105,17 | `409D:0` | `W1 L1 W1 G W1 Q` |
| Burgh, badge film, TM76 | 488,15,11 | `P430:80` for `P59:70` (his Sizzlipede has Flash Fire), `40B3:1,40B4:0` | `W1 U1 A G W1 Q` |
| Colress on the plaza | 30,15,8 | `40B4:1,F756:0` | `W1 L3 W1 G W1 Q` |
| Casteliacone | 33,10,36 | `40B1:3` | `W1 U1 A G W1 Q` |
| TM70 Flash | 35,16,50 | `4137:0` | `W1 U2 W1 G W1 Q` |
| Three Trainers in the back street | 501,16,10 | `4147:0` | `W1 U3 W1 G W1 Q` |
| The survey office | 42,7,9 | `408E:1` | `W1 D4 W1 G W1 Q` |
| Down from Burgh's room | 488,15,18 | `40B3:1` | `W1 D3 W4 Q` |

Variables: `40B1`: 0 Iris and Clyde before the Gym, 1 Iris waits on the harbour road, 2 she runs ahead, 3 at the pier. `40B2`: 1 Hugh comes to the pier, 2 off to the sewers, 3 sewers done, 4 Iris has said goodbye. `40B3`: 1 sewers done, Burgh is in his Gym. `40B4`: 1 badge won, 2 Colress met on the plaza. `40E2`: 1 landed, 2 Bicycle given. Flags 751 to 756 hide the people of these scenes.

## What the tests showed

- **The whole story by itself** (`convert\story.ps1 -InOrder`), on `00ec4ad` with this patch: 15 of 15 pieces right in one unbroken run from New game to the third badge and Colress on the plaza, with real doors, the sewers and all three floors of the Gym on foot, saving and going on between the pieces. I used `-InOrder` only; run it so once, because the pieces side by side need its saves.
- **The scenes of the table** played to their end, the losing one too (it ends at the last place of rest). They ran on `7713f74` or just before it; after the last merge the story check played the main ones again, not the side scenes (Casteliacone, Flash, back street, survey, liner).
- `-BattleCheck` on `00ec4ad`: 0 wrong everywhere. Import: 0 problems, 0 save errors. Build: no errors.
- **Pictures**: every new zone looked at, outdoors by noon and at night, before the seasons came in; after the merges the harbour road, plaza, avenues, two piers, Gym and sewers again (four of them at night). It was winter then: Castelia's trees are brown, and I did not look at the other three seasons.
- **Frames a second** while running through the streets with the crowds, normal speed: at 1280x720 199 on the harbour road, 78 and 111 on the two avenues; at 3440x1440 81, 125 and 120. Another Unreal was open on the computer. An earlier measurement with the card free gave 145 to 195 and 105 to 125. Just after a place appears single frames take 50 to 75 ms, the very first 208 ms.

## Script commands left out

- **To be seen or heard:** 0x8B the tune when a Trainer looks up; the cocoon's own effects in the Gym (`GymInsectShowEffect`, `GymInsectPlayObject`); 0x23F place name; the victory party in the Gym.
- **Not needed here:** `FieldClose`, `FieldOpen`, `CallPlaceNameDisplay`, `HollowRival...`, `FunfestMission...`, `MedalDiscover`, `LastKeyWait`, `MessageWaitAdvance`, `Survey...`.
- The Center's entry script stops at command 1000 (wireless) with an error in the log, as in the earlier Centers.

## Unsure or simplified

- 0x154 always shows Castelia. It is right for this journey; the ferry back and the liner would need their own harbours.
- Two Trainers at once are fought alone, without Hugh at your side.
- The cocoons do not burst open. Two of them stand where the ROM's own code puts them; I placed those by hand.
- The crowd is simpler than the original's: it walks in straight lanes.
- Relic Passage is not made; the story to the badge does not enter it. Doors to 252, 326, 503, 551 and 632 still say that they are not part yet.
- Who is met on the curves talks in the direction of the tiles, which on the bends is turned with the street.
