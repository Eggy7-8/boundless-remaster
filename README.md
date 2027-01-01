<picture><source media="(prefers-color-scheme: light)" srcset="art/readme/hero-light.svg"><img src="art/readme/hero-dark.svg" alt="Boundless Remaster: every Pokemon region, one world, rebuilt by hand in HD-2D" width="100%"></picture>

**Boundless Remaster** rebuilds *Pokémon Boundless Black 2* from the ground up as an HD-2D game: pixel-art characters in a real 3D world with low sun, long shadows, weather and water. Unova comes first. The goal is every main region in this one style, in one save.

![59% of Black 2 done](notes/progress.svg)

<picture><source media="(prefers-color-scheme: light)" srcset="art/readme/journey-light.svg"><img src="art/readme/journey-dark.svg" alt="Choose a region, choose a version, finish its story, become Champion, travel on" width="100%"></picture>

## The world

<table>
<tr><td width="50%"><img src="art/readme/ranch.jpg" alt="Floccesy Ranch, spring" width="100%"><br><sub>Floccesy Ranch, spring</sub></td><td width="50%"><img src="art/readme/nimbasa.jpg" alt="Nimbasa City, after dark" width="100%"><br><sub>Nimbasa City, after dark</sub></td></tr>
<tr><td width="50%"><img src="art/readme/castelia.jpg" alt="Castelia City, late sun" width="100%"><br><sub>Castelia City, late sun</sub></td><td width="50%"><img src="art/readme/aspertia.jpg" alt="Aspertia City, autumn morning" width="100%"><br><sub>Aspertia City, autumn morning</sub></td></tr>
<tr><td width="50%"><img src="art/readme/harbor.jpg" alt="Virbank Complex, winter" width="100%"><br><sub>Virbank Complex, winter</sub></td><td width="50%"><img src="art/readme/lacunosa.jpg" alt="Route 19 and its woods" width="100%"><br><sub>Route 19 and its woods</sub></td></tr>
</table>

Everything above runs in the engine. The models and textures are this project's own, made in Blender by the scripts in `art/`. Day, night and the four seasons follow your PC's clock.

## What makes it different

| | |
|---|---|
| **The real story** | The original's scripts run command by command, so scenes, choices and events play out as they should. |
| **Battles rebuilt** | Rules written anew and checked against the original: 752 of 758 moves and 262 of 326 Abilities so far. |
| **Your version matters** | Black and White differ in story, wild Pokémon and the look of every menu. A man swaps your game to the other one after the story. *Black 2 and White 2 work.* |
| **First game, then sequel** | Unova begins with Black or White. Finishing it opens Black 2 or White 2, where your old team can join you later. *Planned.* |
| **Travel by boat or plane** | Every region starts fresh. Become its Champion for global access, and your teams and items travel with you. Every Pokémon lives in every region, but Legendaries only at home. *Planned.* |
| **Modern comforts** | DexNav, habitat list with real chances, quick save, quick run, level caps, Mints, full controller support. |
| **Made to run** | Drawn for ultrawide and 4K, with a frame limit and no wasted work for the graphics card. |

## How far it is

Playable now: from a new game in Aspertia City to the **fifth badge**. The percentages are of the whole of Black 2, to the end of what follows the League.

| Part | Weight | Done | |
|---|---:|---:|---|
| Story | 25% | `█████████░░░░░░░░░░░` 45% | 5 of 11 parts of the story |
| Places | 25% | `███░░░░░░░░░░░░░░░░░` 17% | 146 of 880 zones |
| Battle rules | 15% | `██████████████████░░` 90% | 752 of 758, 262 of 326 moves and abilities |
| Pokemon | 10% | `█████████░░░░░░░░░░░` 47% | 639 of 1372 with their moving pictures |
| Menus and systems | 15% | `████████████████████` 100% | 27 of 27 systems |
| Look and scenes | 10% | `████████████████████` 100% | 18 of 18 scenes and effects |

<details><summary><b>Everything behind the bars</b></summary>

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

## The road

- [x] Unova's Black 2, to the fifth badge
- [x] White 2 with its own theme, and the man who swaps the two
- [ ] Black 2 and White 2 to the League
- [ ] Black and White, which then come first
- [ ] After the League, with every Unova Legendary
- [ ] Travel, and Johto
- [ ] Kanto, Sinnoh, Hoenn with the Delta Episode
- [ ] Kalos, Alola, Galar, Paldea, Orre

The whole plan, with sizes and order: [notes/PLAN.md](notes/PLAN.md)

## Inside

```mermaid
flowchart LR
  ROM["Your own ROM"] --> C["convert/<br>Python"] --> X["extracted/<br>only on your PC"]
  ART["art/<br>Blender scripts"] --> U
  X --> U["Unreal Engine 5.9"]
  SRC["Source/<br>C++"] --> U --> G(["The game"])
```

| Folder | |
|---|---|
| `Source/` | The game: field, story, battles, menus, sound |
| `convert/` | Turns your ROM into maps, texts and sounds, and measures and tests the game |
| `art/` | Models, textures and logo, made for this project |
| `notes/` | [Where it stands](notes/STATUS.md), [the plan](notes/PLAN.md), [how to build it](notes/HOW-TO.md), [what to fix](notes/FEEDBACK.md) |

Nothing taken out of a ROM is in this repository: no maps, pictures, music or texts. It doesn't run without a ROM of your own.

<sub>A private, free fan project. Not made or approved by Nintendo, Creatures or GAME FREAK. Pokémon and its names belong to them.</sub>
