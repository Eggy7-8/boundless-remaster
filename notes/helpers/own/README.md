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
