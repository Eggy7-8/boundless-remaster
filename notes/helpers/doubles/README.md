# Two against two

`change.patch` holds everything, against main 00ec4ad. After applying: `python convert\battle.py "<ROM>"` (battle.json has new messages and says which trainers bring two), then build.

## Part 1: the rules

- **The places**: 0 and 2 on the player's side, 1 and 3 on the other. Singles use 0 and 1 as before. `Facing(Who)` replaces every `!Who`; `Rest(Who)` is whoever waits for that place. The new part is `BattleDouble.cpp`; its check is `BattleDoubleCheck.cpp`.
- **Starting one**: `FBattle(Dex, Party, FTwo{ WildA, WildB, Trainer, Trainer2, Partner }, Seed, Weather)`. No trainer: a wild pair. One trainer: two of theirs at once. Two trainers: one each. Partner: a trainer with their own party beside the player.
- **A turn**: ask for 0 and 2 where `Asked(Who)` is true, give both orders to `Turn(A, B)`. `Targets(Who, Slot)` lists whom that move can be aimed at (empty: no choice). `bMustSwitch` asks for the place `Asks`, answered with `Switch(To)`.
- **Moves**: one, all beside it (Surf also hits the partner) or both foes, a random foe; three quarters of the damage for each of several; another target when the chosen one has fallen; screens take a third instead of a half.
- **Partners**: Follow Me, Rage Powder, Helping Hand, After You, Quash, Ally Switch, Round, the three Pledges with rainbow, sea of fire and swamp, Flame Burst, Life Dew, Wide and Quick Guard for both. Lightningrod, Storm Drain, Storm Commander, Telepathy, Plus, Minus, Battery, Power Spot, Steely Spirit, Friend Guard, Victory Star, Healer, Hospitality, Costar, Curious Medicine, Symbiosis, Receiver, Power of Alchemy, Stalwart, Propeller Tail, and the veils and Queenly Majesty for the one beside it.
- **Falling**: places are filled at the end of the turn, the player's first; no offer to change, as in the ROM. Each of the player's that met the fallen one gets Exp. Points. A Ball only when one wild Pokemon is left, with the ROM's own message.
- **Trainers** score each move for each target with the points they already used.

Checked: 77 checks and 4000 battles with anything (wild pairs, one trainer, two trainers, two trainers against the player and a partner), 0 wrong. Singles: 289 and 413 checks, 0 wrong; the 8000 plain battles end exactly as before (3561 won, 365 lost, 492 away, 582 caught, 31283 turns; trainers 604 to 2396). Of the 6000 battles with anything, every one is word for word the same until somebody uses Follow Me, Rage Powder, After You, Quash or Ally Switch, which now fail as in the game where they said "not made yet".

Left out: Flower Gift; trainers' tag strategy beyond what a move does to its own partner (so they never choose After You or Quash well); a wild pair can't be driven off by Roar or Teleport while both stand.

## Part 2: the picture

- `BattleScreenTwo.cpp` (new) holds the choosing; `BattleScreen.cpp` got places for four, a second trainer, a partner's back and a second Ball. One against one keeps its places, camera and plates.
- Each of the two is asked in turn ("What will ... do?", the ROM's words; its plate has an orange rim), then whom the move goes at when there is a choice: the other side above, the own side below, as they stand. Back undoes the first one's order, and an item it was given returns to the Bag.
- With four out the messages stand at the lower right, where no Pokemon is; the camera is farther off and sways half as much.
- Tests: `-Foe=175` a trainer with two, `-Foe2=` a second trainer, `-Ally=` a partner, `-Pair` two wild ones; `-Arena=0..8` as before.

## Part 3: where the ROM uses them

- **Trainers with two** (style 1 in the trainer data): two at once when at least two of the player's can fight. Alone the pair says so and does not fight.
- **Trainers who see the player**: the ROM's own script for that (3816) now runs for a pair (each of the two says their part) and for two trainers at once (they fight together). One alone goes on as before.
- **Scripts**: command 0x85 with a second trainer, 0x86 with a partner and two trainers. Who walks along is kept as variable 1 (the ROM starts at 0x4000), so the save's shape is unchanged.
- **Dark grass**: tile 6 (in 33 of the 36 zones that have such a table, in none of the other 183), `:` in the scenes. The ROM's code makes 40 of 100 a pair (overlay 36, 0x21546). Beside a partner always two.
- Rerun: `aspertia.py`, `battle.py`, `options.py` and the others after them, then the import (the partners' backs).

Checked: all rule checks 0 wrong, story-type battles end as before (the trainers' count is another one, as surfing and fishing in newer main, and the dark grass, brought more pictures and so more trainers into it). Pictures of all nine places at 1920x1080 and 3440x1440. Played: the Twins on Route 20 with two and with one Pokemon, a pair out of the dark grass, a Ball at two and at one, two trainers against the player and Hugh.

Story check (`-InOrder`): all 15 pieces right, 1 to 10 on 00ec4ad and 10 to 15 on 4e605c6 merged with this. The sewers of Castelia play command 0x86: two Grunts against the player and Hugh. Also seen: an own Pokemon falling and being replaced, and a lesson for the second one, with two out.

`change.patch` is against 00ec4ad. `lesson.patch` goes on top of it, also on 4e605c6 with `change.patch` merged: the test steps X and G answer "Which move should ... forget?". Without it the story check can stop in the Twins' battle when Tepig levels up; the game itself was right.

Not seen in the game itself: two single trainers seeing the player at once (the same battle was started by hand); a pair of wild ones beside a partner; both of the player's locked in a move. A pair pays what its data says, not twice; unchecked against the ROM's code.
