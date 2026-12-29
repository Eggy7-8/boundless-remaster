# Breeding and Eggs (part 1), shiny Pokemon and more Medals (part 2)

`change.patch` is everything against main 9c00207; `part1.patch` and then `part2.patch` are the same in two steps. The working copy is `%TEMP%\br-breeding`.

## After applying

On commit 9c00207 both ways apply cleanly. With main's uncommitted `Arenas` line in `Battle.h` one hunk there fails on its context alone: commit first and use `git apply --3way change.patch`, or add the `Rolls`/`Shines` line by hand.

Run the whole `convert/all.sh` once (about 8 minutes with the import), then build:

- `eggs.py` is new (behind medals): `game/eggs.json`, and two pictures to import, `ui/egg.png` and `ui/mini650.png`.
- `battle.py` also makes everything that can hatch from what is there (549 Pokemon instead of about 410), and the shiny pictures.
- `extracted/shiny/` (18 MB) is read by the game as it is and is **not** imported. A build for others must take it along, like `extracted/sound`.
- `shop.py` has one sentence more.

## Part 1: Eggs

- **The Egg**: the ROM's own picture (group 683) and party icon, and its words: "Egg", from whom, the four hints of the Egg Watch, "Oh?", what hatched, the nickname question. The drawn oval is gone. The day of the memo is left out, because no date is kept.
- **Breeding** (`Breeding.cpp`): after Boundless's own code. What differs from plain Black 2:
  - Destiny Knot: 5 inherited IVs instead of 3; the mother passes Egg moves on too; Mirror Herb: on leaving, its holder takes the other's Egg moves into empty slots.
  - Regional forms come out only if a parent of that form holds an Everstone; tables for the forms and for those only one form evolves into (Obstagoon, Clodsire, Perrserker).
  - TM moves of the father go by Boundless's own table.
- **The chance** is not asked every 256 steps: a counter grows by 16 a step and asks at every 17th with `rand(1600) < chance`. 50 for the same species, 20 for different ones, 80 and 40 with the Oval Charm. (70 and 88 are for Pokemon of different Trainers, which the remaster does not have.)
- **Hatching**: a cycle is 257 steps, two at a time with Flame Body, Magma Armor and, new in Boundless, Steam Engine. It counts for the Medals (record 9). The walking Pokemon is the first that is not an Egg.
- **The day care's commands**: 235 to 248, 255, 258, 262, 271, 574, the money plate (64 to 66) and the names (85, 91). The price is 100 for each level and 100 more. Shared scripts: 2200 the Day-Care Man, 2201 the Lady, 2250 hatching. No zone that exists has them; they are tested by a switch.
- **Eggs may go into boxes** and come back, but cannot be released.
- **Handed out Eggs**: none of the zones that exist gives one (scripts in 146, 602, 465 and Johto do). The command (271) works, tested only by the check.

### Saved, version 12

- Every saved Pokemon has one more field at the end of its record: shiny (part 2 uses it).
- The Egg block stays last. New in it: for each party member from whom the Egg is; behind the two places the step counter and the waiting Egg's seed; then the number of Eggs in boxes, each with place, steps, from whom. The block is also written when only a box holds an Egg. Versions 1 to 11 load as before.

### Useful for others

- Boundless's TMs: a table at 0x221417a (99 rows: item 1024 to 1122, move, .., number) names the unnamed TMs exactly; who can learn them: `a/0/2/5` file 0x697 ("TML1", 194 bytes for each machine, a bit for each Pokemon).
- An Egg's pictures: battle graphics groups 683 and 684 (Manaphy's), icons 1374 and 1376 with palette 1.

### Tried

```powershell
.\convert\test.ps1 'Q' -Size 960x540 -More '-EggCheck','-NullRHI'
.\convert\test.ps1 'W1 O:2201 W1 C0 W1 A W1.5 S:choose K:Down W0.4 A W2 S:left C1 Q' -At '427,16,38' -More '-Set=40A1:7,P196:36,P449:36'
.\convert\test.ps1 'W1 O:2200 W1 C0 W1.5 S:got Q' -At '427,16,38' -More '-Set=40A1:7','-CareTest','-EggTest'
```

`O:<number>` in a test starts a script, `C0` goes on to the next question and takes the first answer. `-CareTest` puts two Patrat into the day care, together with `-EggTest` an Egg waits there.

## Part 2: shiny Pokemon (`Shiny.cpp`)

- **Pictures**: battle, summary, boxes, evolving, hatching, behind the player and in the water. Fronts and backs in the ROM's shiny palettes; the walking ones are the ROM's own shiny pictures. `animation.py` moves equal colours of a palette one step apart (not visible), so that each can be exchanged.
- **Chance**, from the code: 1 in 8192 for each roll; 3 rolls with the Shiny Charm (632), for wild ones and Eggs; Trainers never. DexNav: 0, 1, 2, 3, 4, 6 more rolls of 1 in 4096 by search level, 4 more from a chain of 50 on, 12 from 100 on.
- **Marks**: a star in the summary, the boxes and the DexNav, a sparkle when it comes out. Star and sparkle pictures are the ROM's particles, but **their place, colour and movement are ours**: the ROM's own shiny effect, its sound and its summary star were not found. So it is silent.
- The small party icons have no shiny colours, as in the ROM.

## Part 2: Medals, Premier Balls, BP

- Counted now, after the ROM's tables (0x21e66bc on): Trainer Tips (flags 2660 to 2677), Hidden Grottoes (2640 to 2659), trains (2678 to 2687), bridges (2493 to 2495), towns (24 flags), Exp. Points in a day, a shiny Pokemon in party or box, Premier Balls. They go by flags the scripts set, so bridges, towns, trains and grottoes can only be earned when all those places exist.
- Ten or more Poke Balls (only those) at once: a Premier Ball, with the ROM's sentence.
- The Wii's BP (command 0x188, 9999) are kept under our own record 0xF002, and nothing shows or spends them yet. They do not count for "BP Wealthy".
- Still not counted: Pokerus, Fly, and what needs other players or places not made.

## Changed on the way

- The Pokemon behind the player no longer vanishes while an Egg in the first place hatches (`Lead`).

## Checks

All with 0 wrong: `-BattleCheck` (with evolving, weather, sound, water, field, moves, doubles), `-SaveCheck`, `-DexCheck`, `-BoxCheck`, `-ShopCheck`,
`-FieldItemsCheck`, `-OwnCheck` (walk, DexNav, medal), `-EggCheck` (egg; breeding, 1119 kinds), `-ShinyCheck` (549 Pokemon with pictures).
`convert/story.ps1`: pieces 1 to 15 right. After that came one line in `DexNav.cpp` (the star before the first step); only `-OwnCheck` and
`-ShinyCheck` ran again after it, 0 wrong.

Switches: `-ShinyCheck`; `-Shiny` makes every new Pokemon and the party shiny.

**Not checked**: evolving and hatching of a shiny one, its reflection in the water, the sparkle in double battles and of Trainers' side, the Medals by playing (only by the rule check), what the Wii says with its BP, the two Johto and later scripts that hand out Eggs, breeding by really walking to an Egg (the check walks 1,700,000 steps, the played scene starts with a waiting Egg).
