# water (`3882e59`)

Built and tested in `C:\Users\blake\AppData\Local\Temp\br-water` against commit `3882e59`.
Deliverables: `change.patch` (UTF-8 unified diff, verified with `git apply --check` on `3882e59`) and this `README.md`.
`convert/aspertia.py` leaves `ROOMS` and `SEE` untouched for parallel Castelia City work.

## What was implemented
1. **Bicycle sprite & music (`convert/aspertia.py`, `convert/sound.py`, `Source/Remaster/FieldItems.cpp`, `RemasterGame.cpp`)**
   - Exported `CYCLING=232` and `SEQ_BGM_BICYCLE=1012`; Bicycle mount/dismount triggers `SE_SELECT` / bell `1375`, blocks while surfing, and `Pose()` selects frames `12 + Facing` when hopping (`F.Frames == 16`).
2. **Field moves (`Source/Remaster/Water.cpp`, `RemasterGame.cpp`, `Menus.cpp`, `Story.cpp`, `convert/aspertia.py`)**
   - **Cut** (`move 15` on `sprite 108` / `script 10004`), **Strength** (`move 70` on `boulder` `8195..8197` / `script 10000`, pushable once Strength is active), **Rock Smash** (`move 249` on `smash_sprite=206` / `script 10018`), and **Flash** (`move 148`, verified no finished zone `427..457, 489, 502, 614` requires Flash).
   - Enforces ROM badge rules (`0` badges required in Black 2 `script 1243`) and party move ownership, Black 2 confirmation prompts, 3D `boulder` mesh (`a/0/4/8[0]`), ROM effect strips `9004` (`slash`/`basi`) and `9006` (`kemuri`/`hahen`), and particle bursts. `-Boulder=x,y` and `-Smash=x,y` allow quick testing alongside `-Set=`.
3. **Surf & Shoreline Water (`convert/aspertia.py`, `convert/sound.py`, `convert/battle.py`, `Source/Remaster/Water.cpp`, `Battle.cpp`, `BattleScreen.cpp`, `FieldItems.cpp`)**
   - Mapped ROM shoreline water ground values `65` (`0x41`) and `68` (`0x44`) to `'~'` before the blocked `#` bit (per `ov36` `0x235e8` `IsShoreWater`); verified `Cross()` allows surf crossings only where the adjacent zone also has `'~'` (stopping at boundaries like Route 20 `(63,18)` -> `448 (0,18)` `'#'`).
   - Exported `SURFING=233`, 3D mount `hero_ride` (`a/0/7/4[49]`), `SEQ_BGM_NAMINORI=1013`, `9001` (`ripple`), `9002` (`sibuki`), bobbing, wake/ripples, seasonal `surf` encounter tables (weighted `[60,30,5,4,1]`), and `water` battle stage (`StageFor(..., bSurfing || WildKind > 0)`).
   - Fixed vanilla Gen 5 `sprite_offset` form fallback in `convert/battle.py` so Blue-Striped Basculin (`1382`) exports cleanly (`300 Pokemon with pictures`).
4. **Fishing (`convert/aspertia.py`, `Source/Remaster/Water.cpp`, `FieldItems.cpp`, `Battle.cpp`)**
   - Added Old Rod (`445`), Good Rod (`446`), Super Rod (`447`), `FISHING=239` (`64x64`, `Pose()` frames `0..11`), bobber `9003` (`fishing_lure`), `'!'` bubble, `"Oh! A bite!"`, `"Landed a Pokémon!"`, `"Not even a nibble..."`, `"Reeled it in too quickly!"`, `"Reeled it in too late!"`, seasonal `fishing` encounter tables (`[40,40,15,4,1]`), and `water` battle stage.
5. **Still-water reflections & rain wetness (`convert/unreal_import.py`, `Source/Remaster/Water.cpp`, `Weather.cpp`)**
   - Added `M_SpriteReflect` (`Glow=0.45`, `Alpha=0.44`) for figures standing on or directly north of `'~'` tiles, and `Wetness` on `MPC_FieldWind` darkening/smoothing outdoor non-water/non-sky opaque & cutout ground materials during/after rain (`-NoWaterFx` disables both for measurement).

## Measured FPS (`3440x1440`, `W4 F W5 F W5 F Q` steady-state)
- **Zone 446 (Route 20, 21 people, `-Weather=rain -Hour=13`)**: Reflections + Wetness ON reached `120.1 FPS` (slowest `15.8 ms`; second window throttled to `48.3 FPS`) vs `-NoWaterFx` `100.0 / 115.9 FPS` (earlier pre-tweak run: `47.8` vs `48.1 FPS`, `-0.6%`).
- **Zone 437 (Route 19, 8 people, clear `-Hour=13`)**: Reflections + Wetness ON measured `123.4 / 122.5 FPS` (`slowest 10.3 / 18.5 ms`), consistent with earlier `120.7` vs `123.3 FPS` (`-2.1%`).
- Overhead is well under the 10% limit, so both effects remain enabled.

## Verification
- **Converters & import (verified cleanly with no asset errors)**: `sound.py` (`1804` sounds, `31` tunes, `146` moves), `aspertia.py` (`159 meshes 844 materials 95 sprites`), `battle.py` (`300 Pokemon with pictures`), `unreal_import.py` (`REMASTER done, 0 problems`).
- **Run after the final C++ edit**:
  - **Engine build**: `BoundlessRemasterEditor Win64 Development` succeeded (`bUseUnity = false` in `Remaster.Build.cs`).
  - **Self-checks**: `-BattleCheck` (`water check: 0 wrong`, `289` field/ability checks `0 wrong`, `5000` wild + `3000` trainer battles `0 wrong`, evolving/weather/sound `0 wrong`), `-BoxCheck` (`box check: 0 wrong`, `nickname check: 0 wrong`), `-FieldItemsCheck` (`0 wrong`), `-ShopCheck` (`0 wrong`), `-DexCheck` (`0 wrong`).
  - **Visual & functional scripts (`test.ps1`)**: Cut (`457,4,25` slash `9004` + walk onto `(4,24)`), Rock Smash (`437,50,5` shards `9006` + walk onto `(51,6)`), Fishing (`446,18,1` lure `9003`), plus prior Strength boulder push (`437,50,5` -> `(51,5)`), Surfing (`437` + `446`, 4 directions, bobbing, reflections, `446 (63,18)` east border block), `'!'` bubble / `"Oh! A bite!"` / `"Landed a Pokémon!"`, and `water` stage battles.
