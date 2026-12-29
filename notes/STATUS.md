# Where it stands (28 Dec 2026)

Aspertia City (zone 427) and its rooms: walking, collisions, doors, stairs, people, signs, small menu. 127 fps alone at 3440x1440.

- **Controller**: Unreal's GameInput needs the section `[GameInputPlatformSettings_Windows GameInputPlatformSettings]` in `Config/DefaultInput.ini`.
  With it the log says "PS5 Controller ... Using PlatformUserId 0". Its "will not be processed" warning is only about the general
  controller route; the gamepad route handles it. **Still to check: real button presses in the game** (the controller was off on the last tests).
- **Southern houses**: right since commit 5047df9 (north is plus in the ROM's prop places); each door model is centred on its door tile.
- **Light**: sun 3.2, sky 3. Before (5 and 1.6), lit ground was 1.3 to 1.9 times as bright as its own texture.
- **Edges**: woods mirrored east and west at x -8 and 40, the hills north-west at x -25; the south has its own woods.
  The DS's night sky and clouds for the lookout (props 442, 443) are left out: they stood in the land as a dark slab.
- **View**: the same height of world at 16:9 and ultrawide. Unreal takes the angle as the camera's own shape's, so that shape must be set too.
- **Story**: `Source/Remaster/Story.cpp` runs the ROM's own scripts, command by command. A new game starts with Mom coming home and has been
  played through off-screen to her farewell outside the Center: Hugh along, his turn-backs, Bianca, the three starters, Pokedex, Center tour,
  Running Shoes, Town Map. `convert/aspertia.py` writes the scripts, texts and triggers (`extracted/game/story.json`, `scenes.json`);
  `convert/commands.json` lists each command's name and operands. A command the game does not do yet is skipped by its size and logged once
  as "left out". Unknown ones (1000 and 1011, from Boundless's own plugins) stop that script: seen only in the Center's and the city's setup.
- **Wild battle**: "Wild battle" in the menu, in the city. `convert/battle.py` takes the grass of Route 19, moves, types, growth, messages and the
  animated pictures from the ROM; `Battle.cpp` has the rules and no pictures, `BattleScreen.cpp` the show. With no Pokemon yet, one is lent.
  Fight, switch, Poke Balls, run, exp and levels work. 5,000 random battles run through with no rule broken (`-BattleCheck`). At 3440x1440: 114 fps.
- **Its look** follows Gamma Emerald (the user's pictures, `pictures/gamma-emerald/`, not in git) with Black 2's font, colours and Pokemon; all
  panels, dirt patches and the sky are drawn by our own code. The menu and text boxes have the same look.
- **Not in battles yet**: moves that numbers alone don't describe say "(This move is not made yet.)", most abilities, held items, a fifth move
  (not learned), evolving, trainers, female pictures, move animations, sounds. A lost battle heals on the spot. Whether Boundless changed
  the damage or catch formulas is not known.
- **Stand-ins in the story**: every trainer battle counts as won and says so; the shop says it is not made; no nicknames; the party, bag and money are
  only remembered, not shown. **No saving: closing the game starts the story over.**
- **Movement codes**: from 73 on, the ROM's are two higher than in the decompilation's `movements.h`. Flag 2406 is up while someone walks along.
- **Inferred, not proven**: that a new game starts with script 17 of zone 428 and the player at 13,5.
- **Pokemon, moves, trainers, encounters**: `convert/data.py` writes them to `extracted/data/`; the battle uses its own cut of them.

## ChatGPT's files (`notes/chatgpt/`), checked against the ROM on 28 Dec

- `scripts.md`: all 51 commands have the right operands. In `a/0/5/6` the even files are scripts, the odd ones the maps' own tables.
- `data-formats.md`, `gen5_data.py`: right for every record of Boundless, except that a trainer's "heals" byte can also be 2 (218 trainers,
  meaning not known). `convert/gen5_data.py` is the copy in use. Record 709 of the Pokemon is another table, not a Pokemon.
  After the trainers' teams come 57 extra lists that look like natures, IVs and EVs (HP Atk Def Spe SpA SpD); whose they are is not known.
- `battle-rules.md`: its ten examples add up. Its guess about types is settled by the chart in Boundless's own code: Ghost and Dark do plain
  damage to Steel, all else as it says. Not used yet, and Boundless's other battle changes are still unknown.

Not done: doors and moving signs don't move, no sound, no saving, and Running Shoes don't matter yet (you can always run). Next: `PLAN.md`, "Order".
