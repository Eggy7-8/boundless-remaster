# Field life

Base commit `437f03e`. Engine and converters were run in `C:\Users\blake\AppData\Local\Temp\br-field-life`.

- Water moves its existing textures a texel at a time. A small diffuse highlight pattern drifts over the surface. Water materials have full roughness and zero specular.
- Existing grass surfaces are subdivided into half-tile cells. Three layers sway and dip at up to four recent world-space footsteps. The player, followers, and walking or scripted NPCs share the same step hook. Moving crowns use a separate low-amplitude material displacement. Virtual shadow maps keep cached shadows for the swaying scenery.
- Small particles mark running steps, grass rustles and wet steps. Snow can leave short-lived footprints. Ground effects use the existing spark list.
- Rain darkens the daylight and adds streaks and ground impacts. Fog uses the existing height fog. Snow, leaves and petals add drifting particles. Weather blends over 2.5 seconds and keeps the same clock across outdoor boundaries and battle. Battle rules use their existing inputs.
- The extractor reads the low six bits of zone-header word 14. It recognizes rain (1?2), snow (4?5), and fog (8?9). The mapping was inferred from the ROM?s nonzero zone entries and the field weather command. All three requested zones are clear in the ROM. The runtime also responds to the field weather script command. Missing and unsupported header values default to clear.
- Use `-Weather=clear`, `rain`, `fog`, `leaves`, `petals` or `snow` to test outdoor weather. Indoor areas suppress the override, and battles inherit the field appearance.

## Build and conversion

Apply `change.patch`. Use the read-only original ROM path from `notes/HOW-TO.md`.

1. Run `python -X utf8 convert/aspertia.py <ROM>` for the scene metadata and subdivided meshes.
2. Run `python -X utf8 convert/battle.py <ROM>`, `python -X utf8 convert/title.py <ROM>`, then `python -X utf8 convert/shop.py <ROM>` to restore their output after the scene extraction. Run `convert/data.py` before `battle.py` if its output is missing. Run `convert/sound.py` after `battle.py` when building the audio library from scratch.
3. Build `BoundlessRemasterEditor Win64 Development` with UE 5.9. Run the `convert/unreal_import.py` commandlet from `notes/HOW-TO.md`, with `-RenderOffscreen -AllowCommandletRendering -Multiprocess`. The full import logged zero problems. A second import rebuilt the two water materials after the visual review. Neither import reported shader compilation errors. On this copy the converter test reused the existing battle, title, shop and audio extraction.
4. The patch passed `git apply --check` on a fresh clone of `437f03e`.

## Verification

The final UE 5.9 build succeeded. `convert/test.ps1 'Q' -Size 960x540 -More '-BattleCheck'` reported zero wrong in the battle, move animation, weather blend and sound checks.

The hidden tests used `convert/test.ps1` at 3440×1440. I inspected the noon, dusk and night film strips for Aspertia City, Route 19 and Floccesy Ranch. The films are under `pictures/film-*.png` in the working copy. The capture scripts and logs are in `Saved/FieldLife`.

| Location | Start | Noon | Dusk | Night |
| --- | --- | --- | --- | --- |
| Aspertia City | `427,15,58` | Clear | Rain | Clear |
| Route 19 | `437,30,18` | Clear | Fog | Petals |
| Floccesy Ranch | `445,51,16` | Clear | Leaves | Snow |

- Use `-More '-Hour=12','-Set=40A1:7'` for the noon tests, and `-Hour=18.5` or `-Hour=22` with the weather from the table for the later hours. The scripts capture adjacent frames with `V:<name>,<interval>,<count>`.
- Aspertia's pond surface moved between fixed-camera frames. Its first film showed broad pale highlights already painted into the texture. The second material pass reduced them. The dusk rain film showed faint streaks and a splash beside the running player.
- Route 19 showed a local grass dip during the walk. The haze softened the distant bank at dusk. The ranch river stayed teal at noon and dark blue at night beneath visible snow particles.
- `-At '437,63,23' -More '-Hour=12','-Weather=rain','-Set=40A1:7'` with `V:cross-rain-,0.21,8 R1 W3 Q` crossed into zone 439. The load took 24 ms. The film showed the rain continuing past the boundary.
- `-At '427,15,58' -More '-Hour=12','-Weather=rain','-Set=40A1:7,P498:8'` with `M P:Wild W2 V:battle-rain-,0.65,4 W3 Q` opened a wild battle with rain.

## Performance at 3440×1440

These are eight-second clear-noon samples after warmup. Film capture starts after the second `F` and is outside the measurement. Test command `convert/test.ps1 'W7 F W8 F Q' -Size 3440x1440 -At '<start>' -More '-Hour=12','-Set=40A1:7'`. The Route 19 and ranch runs with effects used a five-second warmup. Frame time is the reciprocal of average fps. The comparison uses the faster baseline sample for each location. Route 19 and the ranch showed substantial baseline run-to-run variation.

| Location | Before fps (first / repeat) | After fps | Before ms/frame | After ms/frame | Change ms/frame | Slowest frame before / after (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Aspertia City | 114.7 / 119.7 | 117.6 | 8.35 | 8.50 | +0.15 | 10.3 / 23.6 |
| Route 19 | 45.7 / 118.4 | 116.4 | 8.45 | 8.59 | +0.15 | 10.4 / 12.1 |
| Floccesy Ranch | 114.2 / 61.9 | 120.9 | 8.76 | 8.27 | -0.49 | 14.8 / 11.3 |

Route 19 in rain averaged 117.3 fps at noon, with a slowest frame of 10.7 ms. Aspertia City in rain averaged 118.0 fps at dusk, with a slowest frame of 12.5 ms. After the initial import, a cold Aspertia sample included a 1.59 s frame. A final Aspertia repeat with other Unreal work on the machine averaged 43.4 fps, with a slowest frame of 44.8 ms. Other Unreal sessions prevented an isolated Aspertia repeat. The 60 fps target was met in the main samples. It was missed in that contended run, and cold starts and zone loads can exceed the 16.7 ms budget.

## Limitations

No converted field rain sound could be verified in the sound archive, so rain has no dedicated ambience. Snow footprints are temporary visual marks. The three test zones provided no natural weather from the header, so rain, fog, leaves, petals and snow were exercised with the override. No sand footprint surface is present in the tested routes.

Lead's note: rain and snow were made stronger after looking at them. Still open: rain has no sound, and the battle's painted sky stays blue in the rain. No zone of the finished part has weather in the ROM.
