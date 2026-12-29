# Battle stages (`street`, `ranch`, `gym`)

Apply `change.patch` to base `b9c3075` (`git apply --check change.patch` passed on a fresh clone). Adds `convert/stages.py` (called from `convert/battle.py`) and zone-based stage selection in `Source/Remaster/BattleScreen.cpp` (`StageFor(Zone)`: `427, 439 -> street`, `444, 445 -> ranch`, `436, 489 -> gym`, all else `clearing`).

## What it does
- `street` (`extracted/meshes/street.glb`, `stand_street.png`): ROM stone pavers (`t210_C12_tile02_3o` at `6.25 cm/px`), raised curb/sidewalk, picket fence/hedges, ROM town houses (`o52_304/305/306`, `o53_308/309/311`) with matte vertex tints, trees behind, and `clearing_sky` day/dusk/night sky.
- `ranch` (`extracted/meshes/ranch.glb`, `stand.png`): open meadow (`t214_grass01ax_3o`), 3D post-and-rail wooden fences sliced from `t214_54saku2_3g`, stacked ROM hay bales (`map618` `t214_54roll_3c`) + straw, barn/cart (`o53_312`, `o53_134`), ROM hills (`t210_C12_yama001/003/004_3c`), trees, and `clearing_sky` day/dusk/night sky.
- `gym` (`extracted/meshes/gym.glb`, `stand_gym.png`): warm matte clay battle court (`t258_out65_zimen1_3o`) with chalk court markings & Pokeball center circle inside a darker slate border (`zimen2`), enclosing brick/plaster/wood school-gym walls, blackboard (`t286_in05_sch_b2_3o`), softly lit windows (`t286_in05_sch_mado_3c`), posters, scoreboard, ROM benches (`map1001`), and indoor directional + overhead/fill lights. `Source/Remaster/RemasterGame.cpp` restricts `Daylight()` ticks to `(bOutside || Above)` so indoor battles keep indoor lighting.

## Converters and build order
1. `python -X utf8 convert\aspertia.py "<ROM>"`
2. `python -X utf8 convert\data.py "<ROM>"`
3. `python -X utf8 convert\battle.py "<ROM>"` (runs `clearing.make` and `stages.make` with non-empty GLB and sky self-checks)
4. `UnrealEditor-Cmd.exe "<project>\BoundlessRemaster.uproject" -run=pythonscript "-script=<project>/convert/unreal_import.py" -unattended -nosplash -AllowCommandletRendering`
5. `& "$env:USERPROFILE\Epic Games\UE_5.9\Engine\Build\BatchFiles\Build.bat" BoundlessRemasterEditor Win64 Development "-Project=<project>\BoundlessRemaster.uproject"`

## Verification
- `.\convert\test.ps1 "Q" -Size 960x540 -More '-BattleCheck'` on `b9c3075`: `checks: 0 wrong; battles won 3531, lost 352, got away 534, caught 583, 29852 turns`, `sound check: 0 wrong`.
- `3440x1440` `-Fast` battle-start film strips (`V:` + `T` + `S:`) reviewed visually at day (`-Hour=12`) and night (`-Hour=22`):
  - `street` (`-At "427,15,58"`): `M P:Wild A V:street_day_,0.45,10 T S:street_day_idle Q` (and `-Hour=22`). Matte pavers, readable stone standing circles, calm lower-right menu, no gaps during ball-throw tilt.
  - `ranch` (`-At "445,33,17"`): `U A W0.8 A A V:ranch_day_,0.6,14 T S:ranch_day_idle Q` (and `-Hour=22`). Crisp post-and-rail fences, hay bales, hills, stars at night.
  - `gym` (`-At "489,16,18"`): `R A W0.8 A A W2.5 V:gym_v2_,0.6,14 T S:gym_v2_idle Q` (and `-Hour=22`, plus final `final_gym_` check on `b9c3075`). Warm indoor light, clear court lines/standing circles, unchanged between `-Hour=12` and `-Hour=22`.
  - `clearing` comparison (`-At "446,27,11"`): `W1.5 A A W0.3 A V:clr_day_,0.6,14 T S:clr_day_idle Q`.

## Unfinished or unsure
- Dusk (`-Hour=18.5`) shares `clearing_sky`'s existing `Daylight()` swap and was not captured separately; zones `439`, `444`, and `436` use the same `StageFor(Zone)` lookup table as `427`, `445`, and `489` and were not entered directly in battle tests because no wild grass/trainer triggers sit on their maps.
- Working copy left at: `C:\Users\blake\AppData\Local\Temp\br-stages`


Lead's note: the `gym` stage was rebuilt outdoors in `stages.py` (the ROM's court, map 1001, lies outside), and its indoor lighting removed.
