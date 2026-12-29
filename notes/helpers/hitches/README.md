# Field transition hitches

Base commit `5acd59f`. Working copy `%TEMP%\br-hitches`. No converters need to be rerun when the refreshed assets for this revision are in place.

The field keeps its existing neighbor mesh preload. Approaching a doorway or seam prepares one destination, including character materials, sprites visible across the destination's borders, the current seasonal overrides, and the local field tune. Normal doors use the existing fade. A walked seam keeps the current scene visible until the destination is ready. The debug teleport uses the same preparation. Battle entry prepares the selected stage during the existing transition.

`Play.bat` and the offscreen test runner skip editor Python for game launches. The game uses Unreal's async loading thread and async post-load when launched through those entry points. The Python plugin remains available for editor imports.

## Benchmark

```powershell
.\convert\hitch_check.ps1 -Size 3440x1440 -Label measurement -Trace -TimeoutSeconds 90
```

The named windows include travel preparation, the actual scene swap, and time immediately after the swap. The runner checks that all named zones were reached and exits nonzero when a frame exceeds 50 ms or the route is incomplete. Logs and optional Insights traces go to `Saved/HitchCheck`. Memory is peak process working set and excludes dedicated GPU memory.

At 3440×1440, the completed baseline and patched runs used the same paths with Insights enabled. Labels are `base5retry` and `final5`. The Castelia, Route 4, and Driftveil rows use the same scripted teleports on both builds. The Nimbasa Park door and the two seam crossings use walking input.

| Transition | Slowest frame before | Slowest frame after | Zone commit before | Zone commit after |
| --- | ---: | ---: | ---: | ---: |
| Nimbasa City to Park, 62 to 64 | 1,014.14 ms | 41.06 ms | 994.76 ms | 5.08 ms |
| Castelia harbour, 28 | 352.97 ms | 20.52 ms | 345.95 ms | 5.59 ms |
| Route 4, 326 | 1,767.32 ms | 18.91 ms | 1,743.36 ms | 12.64 ms |
| Driftveil City, 96 | 1,215.54 ms | 20.02 ms | 1,182.10 ms | 12.54 ms |
| Eastbound seam, 437 to 439 | 40.36 ms | 31.65 ms | 37.90 ms | 10.09 ms |
| Westbound seam, 439 to 437 | 15.31 ms | 21.76 ms | 8.11 ms | 5.00 ms |

The Park door trigger to scene commit took about 1.25 s before and 0.26 s after. The latter is close to the 0.24 s fade-out in the transition code. Peak process working sets in the matched runs were 3,110.1 to 2,935.3 MiB for Park, 3,257.0 to 3,128.3 MiB for the district sequence, and 3,079.7 to 2,925.3 MiB for the seams.

A separate cold baseline timed out and still recorded a 503 ms Castelia frame and a 79.84 ms eastbound seam frame. The table uses the completed paired runs.

## Trace findings

The Park trace assigns 899.80 ms of a 1,014.14 ms frame to `BuildFieldGeometry`. One nested `FlushAsyncLoading` wait took 336.74 ms. Castelia's cold trace also showed static mesh compilation waits of up to 51.15 ms while reading the mesh's material slots.

In the first patched trace, geometry for Route 4 and Driftveil took about 8 to 9 ms, while `LoadFieldZone` still took 77 to 84 ms. The remaining nested package waits were outside geometry construction. Loading the visible neighbor sprite materials before the swap cut their final zone commits to about 13 ms each.

The earlier startup trace also located about 258 ms of editor Python work on a 307 ms initial frame. Runtime launch flags remove that startup work. Startup warming still had individual frames above 50 ms. Timing from a click on `Play.bat` to the title was outside these transition windows.

## Verification

The editor built successfully. The binary patch passed `git apply --check` on a fresh checkout of `5acd59f`.

```powershell
.\convert\test.ps1 'Q' -Size 960x540 -More @('-BattleCheck','-NullRHI')
.\convert\test.ps1 'Q' -Size 960x540 -More @('-OwnCheck','-NullRHI')
16..21 | ForEach-Object { powershell.exe -NoProfile -File .\convert\story.ps1 -Only $_ }
```

Both rule checks reported **0 wrong**. Story pieces **16 through 21** all reported right.

Reviewed before-and-after offscreen captures of all four destinations at 3440x1440, with noon, spring, and a fixed gameplay seed. Geometry, framing, lighting, and materials matched by eye. Water animation and NPC positions varied between captures. The Park and Castelia transition strips showed the destination complete as the picture faded in, with no visible asset pop-in in the sampled frames. The captures and traces are in the working copy's `Pictures` and `Saved/HitchCheck` folders.
