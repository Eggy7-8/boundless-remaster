# stages3 (Part A checkpoint: desert, fairground, lostlorn)

Built and verified from `%TEMP%\br-stages3` against `5938377`.

## Stages in this checkpoint
- `-Arena=9` (`desert`): Route 4 / Desert Resort — ROM `s22` sand (`sabaku01`), undulating dune waves (`yamaga_s01`, `gake_futa`), Relic Castle / desert ruin stone blocks (`bun=5, pid=37, 38`) half-buried in sand, sandbags (`pid=36`), automatic sandstorm weather with early sky haze (`WeatherMix[Sand]` + `OvercastMix`).
- `-Arena=10` (`fairground`): Nimbasa City fairground — ROM `s142` plaza pavers (`out36_yuka01`, `out36michi01`, `out36_yuka06`), spoked Ferris wheel (`c04_fwheel_01` with `wheel_a/b/c` rim & spokes rescaled onto the `wheel_e` hub), Big Stadium (`pid=109`), Musical (`pid=111`), city buildings (`pid=94, 95, 108, 147`), evening lamps, and calm point lights.
- `-Arena=11` (`lostlorn`): Lostlorn Forest — ROM `s202` mossy forest floor (`d2grass01ax`, `d2michi02a`, `d2_gake01`), `d2_hika02` diagonal canopy light shafts, old dark stumps (`bun=50, pid=19`), boulders, dark outer tree ring, and scattered autumn-olive leaf clusters.

## ROM battle place & zone routing
- `convert/battle.py` exports `arenas` from ROM `a/0/1/2` (`H[15] & 0x3FF`, packing `btl = (A >> 5) & 0x1F` and `type = A & 0x1F`).
- `StageFor` maps zone `62, 64, 289, 585` -> `Fairground`; `Btl == 6` / `385, 386` -> `Lostlorn`; `Btl == 10` / `157, 326, 551` -> `Desert`.

## Checks so far
- `convert/battle.py` + `convert/stages.py` + `unreal_import.py`: 0 errors.
- `Build.bat`: Result: Succeeded.
- Visuals verified (`3440x1440` Day/Dusk/Night & `1920x1080` 2v2 `-Foe=175`).

Part B is in as well (taken from its copy when Gemini's quota ended): `-Arena=12` bridge, `13` mine (lights raised), `14` marsh.

Changed when taken in: no forced sandstorm or rain by place, the field's weather counts; Routes 19 and 20 keep the clearing; the Hidden Grotto gets the forest; the roller coaster keeps the Gym.
