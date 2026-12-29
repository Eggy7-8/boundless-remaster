<img src="art/logo/banner.svg" alt="Boundless Deluxe" width="100%">

# Boundless Remaster

An HD-2D remaster of Pokemon Boundless Black 2 in Unreal Engine 5.9. Private hobby project, in work.

![59% done](notes/progress.svg)

100% is the full game, from the first scene to what comes after the League.

| Part | Weight | Done | |
|---|---:|---:|---|
| Story | 25% | `█████████░░░░░░░░░░░` 45% | 5 of 11 parts of the story |
| Places | 25% | `███░░░░░░░░░░░░░░░░░` 17% | 146 of 880 zones |
| Battle rules | 15% | `██████████████████░░` 90% | 752 of 758, 262 of 326 moves and abilities |
| Pokemon | 10% | `█████████░░░░░░░░░░░` 47% | 639 of 1372 with their moving pictures |
| Menus and systems | 15% | `████████████████████` 100% | 27 of 27 systems |
| Look and scenes | 10% | `████████████████████` 100% | 18 of 18 scenes and effects |

Now playable: from a new game in Aspertia City to the first badge and Route 20.

<details><summary>The lists behind the bar</summary>

**Story**

- [x] Aspertia City to the first badge and Route 20
- [x] Virbank to the second badge
- [x] Castelia to the third badge
- [x] Nimbasa to the fourth badge
- [x] Driftveil to the fifth badge
- [ ] Mistralton to the sixth badge
- [ ] Opelucid to the seventh badge
- [ ] Humilau to the eighth badge
- [ ] Team Plasma's finale
- [ ] Pokemon League
- [ ] after the League

**Menus and systems**

- [x] Pokemon screen and summary
- [x] Bag
- [x] saving
- [x] sound and music
- [x] catching
- [x] Trainer battles
- [x] items in battle
- [x] learning moves
- [x] shop
- [x] day and night
- [x] Running Shoes
- [x] PC boxes
- [x] evolving
- [x] Pokedex
- [x] trainer card
- [x] options
- [x] Town Map
- [x] TMs
- [x] key items and Bicycle
- [x] nicknames
- [x] weather and seasons
- [x] field moves and surfing
- [x] fishing
- [x] double battles
- [x] Boundless's own systems
- [x] day care and Eggs
- [x] shiny Pokemon

**Look and scenes**

- [x] battle woods
- [x] title screen
- [x] pause menu
- [x] party screen
- [x] Trainer's challenge
- [x] moving battle camera
- [x] lookout's skyline
- [x] rooms' camera
- [x] Alder's jump
- [x] seamless ways between places
- [x] shop with Delibird
- [x] move animations
- [x] professor's opening
- [x] starter choice
- [x] battle stages by place
- [x] weather
- [x] water
- [x] Bianca's lesson

</details>

## What is in here

- `Source/`: the game, in C++.
- `convert/`: Python scripts that make every map, picture, text and sound from your own ROM.
- `art/`: the logo.
- `notes/`: where it stands (`STATUS.md`), the plan (`PLAN.md`), how to build and run it (`HOW-TO.md`), what to fix next (`FEEDBACK.md`).

Nothing taken out of the ROM is in here: no maps, pictures, music or texts. The scripts make them on your own computer, so the game does not run from this repository alone.
