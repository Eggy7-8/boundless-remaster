# Boundless's own systems

`change.patch` is against 8ae3f0a. `systems.md` lists what the hack adds and where in the ROM it was seen.
`change.patch` has every part; `part2.patch` and so on only that part, on top of the ones before.
After applying: `convert/battle.py` (new `own` block in battle.json), then what always follows it, then `convert/walk.py ROM` (after battle.py, which empties `mons/`), build, `convert/import.ps1`.

## Part 1: rules, options on Select, items, move relearner (`Own.cpp`)

- Level cap by badges (15, 21, 28, 34 ...): no Exp. Points from it on, Candies stop.
- Difficulty: Trainers' levels one or two lower on Easy, higher on Challenge (by zone, from the ROM); on Challenge they use all the thinking the battle code has. A partner's team is not changed.
- Select (Tab on the keyboard): the hack's own script 10862 with Auto Run and Infinite Repel.
- Mints, Ability Capsule and Patch, Bottle Caps, Mochi, the six vitamins and the endless Rare Candy work on the party.
- "Move relearner" in the party's menu; Egg moves too when switched on at the Wii.
- Lists of answers longer than the screen now go along with the cursor (the Wii's lists).
- Check: `-OwnCheck`.
- Nothing new is saved: the switches are the story's variables.

Differences: an Ability Patch used a second time gives back the first normal Ability (the game goes by a hidden number that is not kept here). Vitamins stop at 100 as in Black 2; not checked whether the hack changed that.

## Part 2: the walking Pokemon (`Walking.cpp`, `convert/walk.py`)

- The first Pokemon of the party that can fight walks behind the player, in all 400 pictures the hack has; through doors, over the borders of the places, on the wet ground's reflection too. Hidden on the Bicycle, while surfing, beside a story partner and when a scene puts it away (variable 0x5004); then it jumps out of its Ball.
- A on it: the hack's own rules choose from 1023 answers with movement, bubble, cry, words and Yes/No questions; friendship and mood change as they say.
- Check: inside `-OwnCheck` (every answer, movement and picture is there; 7400 talks all find an answer).
- Saved: nothing new (friendship was already). The mood starts at 0 again after loading.

Differences: the rules about the ground know only tall grass, and none knows about shade. When the player walks north it is behind them for the camera, so little of a small one is seen.

## Part 3: the DexNav (`DexNav.cpp`), save version 11

- In the menu, or by using the key item: who lives in the grass and on the water here (season's list, rustling grass and rippling water too), search level, chain, level bonus, Hidden Ability.
- A on one already seen: it hides at most 9 steps away, marked in the field, and flees after 20 steps or in another place, which breaks the chain. Chances for Hidden Ability, held item, Egg move and perfect stats by search level, and the level bonus by chain, are the hack's tables. Losing or running breaks the chain.
- The menu has five large entries once the DexNav is owned; everything else in it keeps its place.
- Check: inside `-OwnCheck`. `convert/battle.py` must run again (two new lists), no new pictures.
- **Saved, version 11, after the RepelSteps of version 10 and in this order**: search levels (map), chain, chain's Pokemon, medal counts (map), medals (map), medal rank. The last three are already there for part 4, so that it needs no version 12. All are empty in older saves. The next helper's fields: version 12, after these (`OwnFields` in Menus.cpp).

Differences: no shiny Pokemon (the remaster has none); the ROM's DexNav rolls more often for one from a chain of 50 on. R does not repeat the last search, as R is the registered item here. The screen's look and its lines "In the grass" and "On the water" are ours.

## Part 4: Black 2's Medals (`Medals.cpp`, `convert/medals.py`)

- After applying: `convert/aspertia.py` (two commands more in commands.json: 1000 and 1001, which Boundless adds; without them Mr. Medal's script stops), then what follows it, then `convert/medals.py ROM` (after battle.py; it belongs in `all.sh` with card and walk), build, `convert/import.ps1`.
- All 255 Medals with their names, words, pictures and conditions from the ROM. Mr. Medal stands in a Pokemon Center when something is waiting, gives the Medals and Hint Medals with the game's own messages, and raises the rank.
- Medal Box in the menu and as a key item: five sorts (L and R), picture, date, words. A Hint Medal shows what it asks for.
- Counted now: steps, saves, Bicycle rides, battles, fished catches, evolutions, shopping and money spent, nicknames, super effective hits, moves without effect, Splash, Struggle, boulders moved, catches in a day, boxed Pokemon, all of a type, all of a sort; and whatever the scripts count themselves (heals, television, trash cans, hidden items, vending machines, Eggs hatched ...).
- **Saved**: the last three fields of version 11 (see part 3): counts by the ROM's own number (0xF000 and 0xF001 are ours: the day, and its catches), Medals (lowest three bits how far, from the fifth on the day since year 1), rank. Older saves begin at 0.
- Also in this part: Cut, Surf and Strength work when the machine is in the Bag though nobody knows the move, as in Boundless (file 1243).
- For tests: `-Set R0:5000` sets a count.
- Check: inside `-OwnCheck`.

Not counted, so these Medals cannot be earned yet: Trainer Tips signs, all bridges, all towns, Exp. Points in a day, Hidden Grottoes, Pokerus, shiny Pokemon, Premier Balls from the shop, Fly, and everything in places not made or that needs other players. The sorts' names (Adventure, Battle ...), the numbers in the empty bays and the light round a given Medal are ours; the ROM's sound for it was not looked for, so it is silent.

## Checks of the whole (parts 1 to 4 on 8ae3f0a)

-OwnCheck, -BattleCheck, -SaveCheck, -DexCheck, -BoxCheck, -ShopCheck, -FieldItemsCheck: 0 wrong. `convert/story.ps1`: all 15 pieces right, run one after another with `-Only`.
Not tried by playing: a DexNav search on the water, a chain over several battles, a rise in Medal rank, a battle at the level cap. The chain and the level cap are covered by the rule checks; the water search and the rank rise by nothing.
