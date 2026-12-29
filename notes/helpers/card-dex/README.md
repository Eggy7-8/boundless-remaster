# card-dex: Pokedex and Trainer Card

`change.patch` is made against 8b219d4 (applies there plainly and with `--3way`). No ROM content in it.

## What it does
- **Pokedex** (`Pokedex.cpp`): Unova's list (000 to 300) and the national one, left/right changes between them. Number, icon, name, caught mark, "-----" for
  unseen ones, totals. Held up/down gets faster, L1/R1 (PageUp/PageDown) turn nine rows. The page: moving sprite, kind, type, height, weight, description,
  cry (A), and left/right to HABITAT with the places. Up/down goes to the next seen one. One only seen shows the ROM's own "????? Pokemon" and no description.
- **Seen**: whatever comes out against the player, wild or a Trainer's (not in Bianca's lesson). **Caught**: `FStory::Keep` (catches, starter, gifts) and evolving.
  The first catch of a kind says the ROM's "data was added" and opens its page, before the message about the Box.
- **Trainer Card** (`Card.cpp`): front with name, ID number, money, Pokedex numbers, time, start and the player's picture; back with eight badges (outlines if not
  won), Leaders' portraits, the chosen badge's and Leader's name. Turns over in half a second, in perspective.
- **Save version 8**, one block at the end of `All`: seen, caught, ID number, start. The boxes' block became a function `Boxes`, as it returned early.
  **Nicknames (version 9): append after that block.** Older saves: party and boxes count as caught, the ID number comes from the file, the start stays "--".
- **Pause menu**: four hexagons (Pokedex new) and four smaller strips below (Card new); "Button layout" became "Buttons", "Quit to desktop" "Quit".
  `P:Pok` in tests still picks Pokemon; the Pokedex is `P:Pokéd`. `-Set` also takes `B0:1` for a badge.

## Order
1. `convert\pokedex.py "<ROM>"` and `convert\card.py "<ROM>"`, after `aspertia.py` and `battle.py` (seconds each). `pokedex.py` again whenever places are added.
2. Compile. 3. `convert\import.ps1` (new pictures; `badges` is imported smooth). Without `dex.json` or `card.json` the entries are simply missing.

## Tested, on 8b219d4 with the patch
- `-DexCheck` (new), `-BoxCheck`, `-ShopCheck`, `-BattleCheck`: 0 wrong each. DexCheck: seen/caught, forms, the first and second catch, versions 7 and 8, refused bad data.
- A version 7 save written by the build before the change: goes on from the title, 2 caught, the same ID number both times.
- A Trainer battle counted the Trainer's Pokemon as seen.

Tested before the merge with 8b219d4 (at 5021000), not repeated:
- `"W1 M P:Wild T D W0.3 A W1 A W14 ..."` with `-Set=P498:30,I1:5 -Seed=5`: first catch opens the page and goes back to the city; with six in the party a kind already
  caught only gives the Box message; saved as version 8 and loaded. Fleeing: seen 2, caught 1, page without its facts. A Rare Candy evolution runs through.
- Pictures looked at: list, page and card at 960x540, 1920x1080 and 3440x1440 (the card at 3440x1440 after the merge).

## Unsure or left out
- Boundless's added Pokemon are not in the ROM's Unova order, so the national list is open from the start. When the ROM itself gives it was not found out.
  The card counts by the national list.
- Texts of other forms are found by their height and weight; where that is not unique, the Pokemon's own text is shown.
- HABITAT also names surfing and fishing, which cannot be done yet. At most seven places are shown (three is the most now).
- Trainers beaten in older saves do not count as seen. The story's own Pokedex commands (221-223, 452-454) are still left out: the entry shows once one is seen.
- Not tested: a real controller, the cries by ear, the starter and gifts in the played story (only `Keep` in DexCheck).
- An options/Town Map helper also edits `Pause.cpp`; places are in `PauseAt`.
