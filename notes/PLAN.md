# Boundless Remaster: the plan (28 Dec 2026)

Engine: **Unreal 5.9**, the user's choice (I had recommended Godot 4.7). The game code is C++ and the assets are made by scripts,
so nearly everything is plain text in git. What comes from the ROM is in `extracted/` and `Content/`, never in git.

## From the ROM, by script

| What | Where in the ROM | How | State |
|---|---|---|---|
| Maps (3D models) | `a/0/0/8`, layout `a/0/0/9`, textures `a/0/1/4` | `convert/nitro.py` -> .glb and .png -> Unreal | done for Aspertia; same script for every map |
| Buildings and props | `a/2/2/5` outside, `a/2/2/6` inside, textures `a/1/7/4`, `a/1/7/5` | same | done for Aspertia; doors and moving signs do not move yet |
| Collisions, ground heights | second part of each map piece, height tables in the game's code | `convert/aspertia.py` | done |
| People, signs, doors | `a/1/2/6`, zone list `a/0/1/2` | same | done, with the story deciding who is there |
| People's pictures | `a/0/4/8`, list `a/0/4/7` | sprite strips | done, any character by number |
| Text and its font | story `a/0/0/3`, system `a/0/0/2`, font `a/0/2/3` | done, button names become "the button you use" | done |
| Pokemon, moves, trainers, learnsets, encounters | `a/0/1/6`, `a/0/2/1`, `a/0/9/1`+`a/0/9/2`, `a/0/1/8`, `a/1/2/7` | `convert/data.py` -> JSON tables, checked against the ROM | done, used by the wild battle |
| Pokemon pictures | `a/0/0/4` | `convert/animation.py`, and Boundless's own `B2ST` strips -> strips of frames | done for 15 Pokemon |
| Music and sounds | `swan_sound_data.sdat` | sequences and samples -> audio files | later |

Against Black 2, Boundless changed or added 1,120 map pieces, 1,443 Pokemon records and 377 story text files, so always read the Boundless ROM.

## Rebuilt by hand, in C++

- **The field**: walking, camera, light, doors, talking (`Source/Remaster`). The first version is Aspertia.
- **Story scripts** (`a/0/5/6`): the ROM's scripts are small programs, and `Story.cpp` runs them as they are, command by command (the
  decompilation github.com/fuddlesworth/pokebw2 documents them), so Boundless's story stays exact. Done for what Aspertia's opening uses;
  each new town will need some more commands (the log's "left out" lines say which).
- **Battles**: the rules (damage, abilities, items, Fairy type) written new and tested against the original game, with data from the ROM.
  Boundless's own battle code changes have to be found one at a time.
- **Menus**: drawn new in HD from the designs in Boundless Deluxe (`previews\`, `boundless_*.h`), the Summary as the original looks.
- **Saving**: a new, small save file, so it is instant. Old saves can't be loaded, at least at first.
- **Look**: lights, depth blur, weather, water, grass that moves. Scenery past the edge of each map, for ultrawide.

## Order

1. Aspertia City: done. 2. Script interpreter and the rest of Aspertia's story start: done, for the user to look at. 3. Pokemon data and one wild battle: done. The title screen: done.
4. Menus and saving (done 28 Dec: Pokemon, Bag, Save). 5. Route 19 to Floccesy, then town by town.
