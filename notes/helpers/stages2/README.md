# stages2 helper notes

What changed:
1. Five new battle stages in `convert/stages.py` built from Boundless Black 2 ROM textures and 3D models:
   - `cave`: underground rock floor (`d0yuka_001`/`002`), cliff ledges (`d0gake_001`/`002`), cavern walls (`d0iwa_01`), ROM boulders (`i50_39`), and rough stone stand circle (`stand_cave`).
   - `harbour`: Virbank concrete quay (`c13michi2a`, `c13_gawa01`, `c13_saku01`), animated sea (`sea_mizu1`), Virbank shipping containers/chimneys/tanks/warehouses (`o54` props 41, 42, 313, 314, 315, 397, 398), cranes (`map621`), concrete stand (`stand_street`), and outdoor sky.
   - `club`: Roxie's underground music club (`map890` stage riser, drums, mics, Koffing banner, rigging, paint splatters, speakers, brick walls, and dark club floor `in20_yuka02a`), brick pilasters, and dark plum stage ring (`stand_club`).
   - `room`: plain indoor room with warm oak floor (`m_h05_yuka`), wainscoted walls (`m_h05_kabe`), wall pillars, quiet side furniture (`i66` 11/19/25, `i67` 33), ceiling above camera view, and woven mat circle (`stand_room`).
   - `water`: animated sea (`sea_mizu1`), sandy shores & foam edge (`sea_simi.1`, `sea_zanami`), sea rocks (`o17` prop 54), distant pixel-art island hills, sea-foam ring (`stand_water`), and outdoor sky.
2. ROM zone mapping & indoor lighting (`Source/Remaster/BattleScreen.cpp`):
   - Extended `EBattleStage` and `StageFor` with the ROM zones for `harbour`, `club`, `water`, `cave`, and `room` (plus `!bFieldOutside` fallback).
   - Configured dedicated indoor battle lighting in `Clearing()` for `Cave`, `Club`, and `Room` (`Above = nullptr`), and guarded `Daylight()` so outdoor weather/hour ticks do not alter indoor stages.
3. Overcast battle sky blending (`convert/clearing.py`, `convert/unreal_import.py`, `Source/Remaster/RemasterGame.cpp`):
   - Generated `clearing_{rain,fog,snow}_{sky,dusk,night}.png` overcast cloud textures from `sky.png` palettes.
   - Added `M_Sky` (`Tex` -> `Overcast` blend via `OvercastMix`) for `clearing_sky` and `sea_mizu1` water shader support; `Daylight()` now drives `Overcast` and `OvercastMix` from `WeatherMix` (`Rain`, `Fog`, `Snow`).
4. Tall Trainer close-up framing (`Source/Remaster/BattleScreen.cpp`):
   - Framed `Aim()` for `Parade`, `Other.Came`, and `!Own.Quad` from the Trainer's sprite `Box.Height()` so tall Trainers (verified with Cheren, `-Foe=156`) keep their full head and face in frame at both `1920x1080` and `3440x1440`.

Rebuild order on integration:
1. `git apply notes/helpers/stages2/change.patch`
2. `python -X utf8 convert\battle.py "C:\Users\blake\Documents\Boundless Deluxe\roms\Boundless Black 2 v1.1.0.nds"`
3. Build C++ with `Build.bat` (`BoundlessRemasterEditor Win64 Development`)
4. `.\convert\import.ps1` (regenerates `M_Sky`, `M_WaterOpaque` for `sea_mizu1`, sky/stage textures, and stage meshes)

Checks run in `br-stages2` (rebased cleanly onto `5021000`):
- `python -X utf8 convert\battle.py ...`: exited 0; ran `clearing.make` and `stages.make`, 188 Pokemon exported.
- `Build.bat`: exited 0 (0 errors).
- `.\convert\test.ps1 "Q" -More @('-BattleCheck')`: `evolving check: 0 wrong`, `checks: 0 wrong`, `weather check: 0 wrong`, `sound check: 0 wrong`.
- Visual checks in `br-stages2` at `3440x1440` (and `1920x1080` for Cheren `-Foe=156 -Set=P501:14 -At 489,16,18`): Cheren head/face framing, `cave`, `harbour` (day/dusk/night/rain), `club`, `room` (`-At 428,6,6`), `water` (day/dusk/night/rain), and `clearing` under `fog` and `snow` (cave/club/water/harbour opened cleanly via `-Foe` after visual pass).
- `git apply --check notes\helpers\stages2\change.patch` on a fresh clone of `5021000`: passed (`exit 0`).
