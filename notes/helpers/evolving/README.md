# Evolving

A Pokemon evolves after a battle in which it gained a level, after a Rare Candy, or by a stone from the bag, with a scene in the battle's own place.
Rules and scene are in the new `Source/Remaster/Evolve.cpp`; the shared files only got hooks.

- `change.patch`: against commit 437f03e, the one this was built and tested on. Checked on a fresh clone with `git apply --check`.
- `change-on-067c20d.patch`: the same, merged into 067c20d by hand. **It compiles, but was not played.** What had to change is under "Merging".

## Putting it in

ROM = the path of `Boundless Black 2 v1.1.0.nds`; run each with `python -X utf8`, in this order:

1. `convert\data.py ROM` (the ROM's evolution table into `extracted/data/pokemon.json`)
2. `convert\battle.py ROM` (about 30 s; new fields in `battle.json`, pictures of everything the wild ones and starters can become: 188 kinds)
3. `convert\title.py ROM` (always after `battle.py`)
4. `convert\sound.py ROM` (the tune 1010 and one cry are new)
5. Compile, then `convert\import.ps1` (137 s). It is needed: `M_Sprite` has a new number `Pale`, which turns a picture into its silhouette.

The game refuses an old `battle.json` with "Regenerate battle.json".

## What it does

**Data.** Read from the ROM (`a/0/1/9`), not from any list. `data.py` compares it with known lines and with the hack's own words: every plain sentence
of the man in text bank 395 ("evolves at Lv. N", "by day", "1,000 steps", "use a X on it"...) must have its row in the table. All do.

**Kinds made:** level; level by day or at night; level by sex; level with a Dark type in the party; friendship 220; friendship 160 at any time, by day or at night;
friendship and a Fairy move (Sylveon); 1,000 steps; stones, also those for one sex and for another form; an item held by day or at night; a known move; Wurmple's two ways.
Day and night are Black 2's hours of each season. An Everstone prevents all but stones.

**Left out** (the finished part of the game has none that needs them): friendship 220 by day only or at night only (2, 3), trades (5-7), Tyrogue (9-11), Nincada and Shedinja (14, 15),
beauty (16), a certain species in the party (22), special places (25-28), rain (35), an item used at night (41), Rockruff at dusk (43), Toxel by nature (45).

**After evolving:** new kind and numbers, HP raised by the difference (a fainted one stays fainted), ability of the same slot, experience and moves kept, a held item used up only where
that was the condition. Then the moves of this level and those the ROM teaches on evolving, with the game's own learn-a-move flow. `Evolve` changes only its own fields, so a nickname
will be kept once Pokemon have one (they have none yet).

**When:** as in Black 2, after a battle won, left or ended by a catch, but **not after a lost one** (the task said "won or not"; the ROM's code asks for a battle not lost).
Several in the party follow each other. A refused one asks again at its next level. B stops it, except with a stone.

**Friendship** is new: level +5/+4/+3, walking +2/+2/+1, fainting -1 (-5/-5/-10 against a much stronger foe), half as much again with a Soothe Bell. The amounts and the rules
above come from the public decompilation github.com/fuddlesworth/pokebw2, which was only read.

**Saves** are version 5: two numbers more for each Pokemon. Versions 1 to 4 still load, and then have the friendship of their kind and 0 steps.

## Tests and what they showed

| Command (`convert\test.ps1 ...`) | Seen |
|---|---|
| `"Q" -Size 960x540 -More '-BattleCheck'` | evolving 0 wrong, battles 0 wrong, sound 0 wrong |
| `"M P:Bag W1 A P:Use W1 A W1.5 A W0.5 A V:evo,0.7,18 W14 Q" -Size 1920x1080 -At '427,15,58' -More '-Set=P133:10,I82:2','-Hour=12'` | Eevee to Flareon by stone, day, 16:9; one stone used; back in the bag |
| the same with `I740:2`, `-Sound`, 3440x1440 | 110 frames a second; tune, five effects, both cries and the jingle at their moments (from the log; nobody listened) |
| `"M P:Wild T A W0.5 A T A W0.5 A T A W0.5 A T A W0.5 A W12 B W1 A W1 A W1 A T W2.2 A W0.6 A V:nite,0.7,24 W14.5 A W0.6 A W2 A W2 A W2 Q" -Fast -Size 3440x1440 -At '427,15,58' -More '-Set=P713:16','-Foe=139','-Hour=22','-Seed=3'` | level-up in battle, night, ultrawide; both moves taught; HP 7/45 became 13/51 |
| `"M P:Bag W1 R W0.5 A P:Use W1 A W1 A W1 A W1.5 A W0.5 A V:stop,0.5,18 W4 B W5 A W3 Q" -Fast -Size 3440x1440 -At '427,15,58' -More '-Set=P495:16,I50:5','-Hour=12'` | Rare Candy, stopped with B: "Huh? Snivy stopped evolving!"; the next candy asked again |
| two in one battle, 1920x1080, night | one after the other. Filmed with a line changed for the test (no level needed), changed back and rebuilt after |
| a copy of a real version 4 save, `-More '-Save=old2'` | loads, saves as version 5, loads again; same place, party, bag and flags |

After looking at the films: the silhouette went from near white to a matt blue-green, the flash is weaker and stays inside the strips, dust at the feet is gone,
the camera leaves room for wings, and at night the Pokemon has a little light of its own.

## Merging

- **Save version: git merges this without a conflict, and wrongly.** 067c20d uses version 5 for the player's name, `change.patch` for my two numbers. They need separate numbers, or
  existing saves break. The second patch makes mine 6. Whoever adds another version (the PC's boxes) must take the next one, and count 8 bytes more for each boxed Pokemon.
- Also changed in the second patch: the ground under the Pokemon follows the battle's place (street, Gym), the player and the people are hidden, and the weather waits during the scene.
- `convert/battle.py`'s loop over the pictures to make may also be changed by the PC helper.
- A Pokedex has to note the new kind in `PlayEvolve`, where `Dex.Evolve` is called.

## Unsure or unfinished

- Wurmple's way and a twin ability slot come from the sum of its own values and nature, as our Pokemon have no random number of their own as in the ROM.
- Walking adds friendship with a chance of one half every 128 steps; the 128 is my assumption. Luxury Balls, the place it was met and items don't change friendship yet.
- Not played: evolving after a battle in the story's own scenes, a real battle where two gain their level, and the friendship, steps and held item kinds (those only in `-BattleCheck`).
- `-BattleCheck` meets more trainers than before, as more have pictures. That showed a false alarm (it took "Wild Charge" for "wild"), so the check now minds capitals.
- Found, not changed: `FDex::Make` can give a Pokemon ability slot 1 although many kinds have none there, so it has no ability until it evolves.
