# nimbasa: from Castelia to the fourth badge

`change.patch` is made against commit `0b3a8bd`. My copy: `%TEMP%\br-nimbasa` (its pictures are in `pictures\`).

**Ready to take in: all of it** (Route 4, Join Avenue's way through, Nimbasa City, the Gym, the story to the Driftveil Drawbridge). It comes as one patch, because the city and the Gym share their code.

## What it does

- **The zones**: Route 4's gate (51), Route 4 (326) and its houses (327, 328, 519 to 525), Join Avenue (490), Desert Resort (157 to 159), Nimbasa City (62) with its homes, Center, halls and gates (65, 66, 77, 79, 80, 84, 85, 88, 89, 91 to 95), the amusement park (64), the roller coaster (585), Elesa's Gym (63), Route 5 (329) with its trailer (330) and Hidden Grotto (518), Route 16 and its gate (383, 384), and the Driftveil Drawbridge (253).
- **The roller coaster** (585): rails, stops and cart from the ROM (`a/2/9/2`). The four switches turn the rails and the cart runs the way they lie, through the loop, to the two Trainers and the goal, and home.
- **Elesa's Gym**: the runway's lamps, rhythm, screens and audience (`a/1/0/8`), the change of scene after each Trainer, Elesa, the badge's film, and the walk back down the runway with her.
- **Join Avenue**: the welcome with the ROM's phrases; the way through is open.
- **Hidden Grotto** on Route 5 with Bulbasaur at level 32 or 33: in, battle, out again.
- **The ROM's own camera** on Join Avenue and the drawbridge: it hangs lower there than ours, below the beams. On the drawbridge the truss on the near side still stood before the player, so what rises above its railing is cut away (its shadow stays).
- **Sandstorm** in the Desert Resort (157, 158), as the ROM's zones ask for it.
- **Street lamps** of Nimbasa and Route 4 give light at night.
- Boundless's own TMs (items 1024 to 1122) get their names from the moves with the same description. Ten stay without a name.
- A test's `P` gift now takes the last place when the party is full. Before, a seventh Pokemon made the save unreadable (only in tests).
- `convert\story.ps1` goes on to the drawbridge: pieces 16 to 21.

## Putting it in

`bash convert/all.sh` (or the converters in its order; all are needed, the places and pictures are new), build, `convert\import.ps1`. `convert/nimbasa.py` is used by `aspertia.py` and is not run by itself.

## Replaying a scene

`convert\test.ps1 "<play>" -At <zone,x,z> -Fast -More '-Set=...','-Save=nimbasa','-Hour=12'`, always with `40A1:7`, and with `P59:70` where no other `P` is named.

| Scene | `-At` | `-Set` besides | Play |
|---|---|---|---|
| Colress on Route 4, Key Stone | 326,45,107 | `40B6:1` | `W1 U4 W1 G Q` |
| Welcome to Join Avenue | 490,12,76 | `410B:0` | `W1 U4 W1 G Q` |
| Valerie in the park | 64,68,12 | `5031:0,F669:1` | `W1 N:71,12 U1 W1 G X G W1 Q` |
| Roller coaster, there and home | 585,14,43 | | piece 18 of `story.ps1` |
| Gym, first two Trainers | 63,15,58 | `409B:0,4142:1` | `W1 U4 G X G W1 N:15,40 U1 W1 G X G W1 Q` |
| Gym, third Trainer | 63,15,26 | `409B:2,4142:1` | `W1 U2 W1 G X G W1 Q` |
| Elesa, badge, walk down the runway | 63,15,6 | `409B:3,4142:1,P445:90,M337:0` | `W1 N:15,5 U1 A W1 G X W1 G G W1 N:15,34 D1 W2 G W1 Q` |
| Hugh and Team Plasma | 62,27,21 | `40C0:1,F264:1,F761:0,F762:0` | `W1 N:26,21 L1 W1 G W1 Q` |
| The two grunts | 62,23,23 | `40C0:2,F264:1,F761:0,F762:0` | `W1 N:p0 A W1 G X G X G W1 Q` |
| Rosa and the Subway Bosses | 62,38,48 | `F764:0,F264:1,P59:80,P112:90,P445:90` | `W1 N:p5 A W1 G X G Q` |
| May before the Musical | 62,49,22 | `5052:0` | `W1 N:49,19 U1 W1 G Q` |
| A man before a house in the city | 62,17,53 | `4141:0,F1033:1` | `W1 N:15,52 W1 G Q` |
| Bianca on Route 5, Fly | 329,55,22 | `4139:0` | `W1 N:53,22 L1 W1 G Q` |
| Charles, the way to the bridge opens | 329,19,20 | `4139:1,F264:1,B3:1,5061:1,P59:70,P112:80,P445:90` | `W1 N:p8 A W1 G X G W2 Q` |
| Two Pokemon by the path | 329,32,10 | `5061:0,B3:1` | `W1 L2 W3 G W1 Q` |
| Hidden Grotto | 518,15,22 | `7F00:1` | `W1 N:15,14 U1 W1 A W1 G X G Q` |

Variables: `40B6`: 1 Colress waits on Route 4, 3 met. `410B`: 1 the avenue's welcome is over. `409B`: Trainers beaten in the Gym, 0 to 3. `409C`: 1 badge just won, 2 walked with Elesa. `40C0`: 1 Hugh waits in the city, 2 the grunts, 4 done. `4139`: 1 Bianca has given Fly. `4142`: 1 the Gym's guide has spoken. `5061`: 1 the two on Route 5 are gone. Flags: 264 Elesa beaten, 760 the crowd round Charles is gone, 761 and 762 Hugh and Team Plasma are gone, 764 Rosa and the Subway Bosses are gone.

`40B6`, `4139` and the like are kept in the save. `4000` to `401F` are not: each visit begins with them empty, so the coaster's switches have to be pressed in the play.

## What the tests showed

- **The story by itself** (`convert\story.ps1 -InOrder`): 21 of 21 pieces right in one unbroken run on `0b3a8bd` with this patch, from New game to the fourth badge and the drawbridge. I used `-InOrder` only; run it so once, because the pieces side by side need its saves.
- **The scenes of the table** were played to their end, most of them on `8ae3f0a`, before the last merge. They all ended as they should.
- On `0b3a8bd` with this patch: `-BattleCheck` and `-OwnCheck` 0 wrong, import 0 problems and 0 save errors, build without errors.
- **Pictures**: every new zone looked at by noon, the open places also at 21:00. It was winter in the tests; I did not look at the other seasons.
- **Frames a second** on average, normal speed, while running about: at 1280x720 132 to 177, at 3440x1440 94 to 125 (Nimbasa's streets, park, Route 4, avenue, Gym). Just after a place appears a single frame can take long: up to 0.7 s at 1280x720 and 1.2 s at 3440x1440, longest when the park appears.

## Unsure or simplified

- **Not made yet**: the avenue's shops and its office (491), the Musical's show, the stadiums' matches, the Battle Subway's trains (67 to 74), and what lies beyond Route 16. Their entrances or people are there.
- **Charles** asks for three Pokemon as in the original, but his rotation battle is fought one against one.
- **Rosa's battle**: she fights beside the player with the double battle code of the main version, against both Subway Bosses. The computer played it for me; I did not play it by hand.
- **Hidden Grottos**: only Route 5's, always with its first Pokemon. No items lie there.
- The phrases on the avenue are the ROM's; the player's own name stands where the original would take another player's.
- The lamps in the runway's floor are shown as they are at the end of their film; they do not come on one by one.
- The truss that is cut away on the drawbridge leaves short ends of its cables at the railing.
- The desert has no battle picture of its own; the Clearing is used.
- **Commands left out**: effects of doors, medals, `FunfestMission...`, `BGMAmbienceResume`, `LastKeyWait`. In zones 490, 66 and 491 the commands 1002, 1039, 1003 and 1025 are still unknown; none of the scenes above came to them. The Center's entry script stops at command 1000, as in the earlier Centers.
