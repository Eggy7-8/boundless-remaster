# seasons helper notes

What changed (against `8b219d4`):
1. Shared season calculation (`Source/Remaster/RemasterGame.h`, `RemasterGame.cpp`, `Evolve.cpp`, `Story.cpp`):
   - Added shared `int SeasonNow()` (`0` spring .. `3` winter via `(FDateTime::Now().GetMonth() - 1) % 4`, with `-Season=0..3` CLI override) and exposed `float HourNow()`.
   - Updated `Evolve.cpp` `Night()` to call `SeasonNow()`.
   - Updated `Story.cpp` opcodes `0xCD` (`RTCGetTimePeriod`, using Black 2's seasonal hour table `[5/4/6/7, 10/9/10/11, 17/19/17/17, 20/21/20/19]`) and `0xD2` (`RTCGetSeason` -> `SeasonNow()`).
   - Updated `RemasterGame.cpp` `HoursFor(int Season)` and `Daylight()` so sun/sky intensity, dawn/dusk/night curves, and painted battle/lookout sky cutoffs shift with the season.
2. Seasonal outdoor zones and materials (`convert/aspertia.py`, `convert/unreal_import.py`, `RemasterGame.cpp`, `RemasterGame.h`):
   - Left `ROOMS` / `SEE` zone list unchanged. When `areas[a*10 + 9] == 1` outdoors, `aspertia.py` reads `N['sets'][tex + 0..3]`, keeps geometry hidden in Spring (`a == {0}`, e.g. `kisetu_yuki` snow, `54ochiba01c` leaves, `54rabender`, `C12_saien05`) with 8x8 transparent PNGs in inactive seasons, deduplicates identical frames, emits `_s1.._s3` variants only where textures differ, and records `seasons` in `extracted/game/scenes.json`.
   - `unreal_import.py` keeps matching seasonal `kusa_ec`, `water`, and `crown` (`54ki02a[xy]` included) `field_material` shaders automatically (`MI_<key>_s<n>`).
   - `ARemasterGame::Build()` swaps only the current `SeasonNow()` material instances via `ApplySeason()`, without duplicating meshes or loading unused seasons.
3. Outdoor battle stages (`convert/clearing_art.py`, `convert/clearing.py`, `convert/stages.py`, `BattleScreen.cpp`):
   - Added 4-season palettes for trees, bushes, grass tufts, and ground (`clearing_ground` calibrated to neutral `.62` vertex tint so winter frost/snow stays matte with zero white glare) shared across `clearing`, `street`, `ranch`, and `gym`.
   - Added seasonal horizon hills/trees to `harbour`, beach grass tufts to `water`, and seasonal `t210_C12_yama*`/`t214_hana01*` mappings into `battle.json['seasons']`, applied in `ARemasterGame::Clearing()`. `cave` stays unchanged.
4. Seasonal wild encounters & ROM season splash (`convert/battle.py`, `Battle.h`, `Battle.cpp`, `BattleScreen.cpp`):
   - Preserved 4-season encounter pools (e.g. zone `446`) in `battle.json` (`wild[z]` array of 1 or 4 `{rate, slots}` objects) and selected by `SeasonNow()` in `FDex::FGrass::Pool()` / `Meet()`.
   - Decoded all 4 season splash titles from `a/1/5/0` cleanly -> `extracted/ui/season0..3.png` -> `T_season0..3`, shown via `ARemasterHUD::DrawSeason()` on entering the first outdoor zone in a new season.

Rebuild order on integration:
1. `git apply notes/helpers/seasons/change.patch`
2. Run converters in order (`aspertia.py`, `data.py`, `battle.py`, `sound.py`, `title.py`, `opening.py`, `boot.py`) against the ROM.
3. Build C++ (`Build.bat BoundlessRemasterEditor Win64 Development`) and run `.\convert\import.ps1`.

Size growth & performance (`%TEMP%\br-seasons`, rebased onto `8b219d4`):
- Added seasonal assets: `242` PNGs in `extracted/textures` (`227,051` B) + `4` PNGs in `extracted/ui` (`2,331` B) -> `+4,093,962` B (`3.90` MB) in `Content/Boundless` (`242` textures `2,956,925` B, `242` material instances `1,089,762` B, `4` UI textures `47,275` B; total `47,891,658` B). Zero mesh duplication.
- Frame rate (`-Size 1920x1080 -Hour=12`): zone `427` Spring `157.3` FPS (`8.4` ms slowest) vs Winter `154.8` FPS (`8.3` ms); zone `448` Spring `167.6` FPS vs Winter `151.5` FPS (`24.2` ms).

Checks run after final code/asset edit:
- `Build.bat`: exited 0; `unreal_import.py`: `REMASTER done, 0 problems`.
- `.\convert\test.ps1 "Q" -More @('-BattleCheck')`: `evolving check: 0 wrong`, `checks: 0 wrong; battles won 3531, lost 352, got away 534, caught 583, 29852 turns`, `weather check: 0 wrong`, `sound check: 0 wrong`.
- Visual checks (`-Size 1920x1080`): all 11 outdoor zones (`427, 437, 439, 444, 445, 446, 448, 456, 457, 489, 614`) across all 4 seasons at `-Hour=12`; night checks (`-Hour=22`) on `427`, `445`, `448`; season banner entry (`428` -> `427` Winter); all 6 outdoor battle stages (`clearing, street, ranch, gym, harbour, water`) in Autumn (`-Season=2`) and Winter (`-Season=3`) (re-captured `clearing`, `ranch`, `harbour` after final texture/placement polish).
- `git apply --check notes/helpers/seasons/change.patch` on a fresh clone of `8b219d4`: passed (`exit 0`).
