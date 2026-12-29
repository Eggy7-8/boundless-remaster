# Robustness

Base **3882e59**. The isolated working copy is `%TEMP%\br-robust`.

## Saves

New saves are flushed to a temporary file, read back and validated. When a valid primary exists, the previous primary is installed as the backup before publishing the new primary. A corrupt or truncated primary can load its backup. Continue then tells the player what loaded. The next save repairs that primary and keeps the backup. A newer-format file remains intact and the title gives a short explanation.

The self-check writes isolated fixtures under `Saved/SaveCheck` and exercises saves 1–10, truncation, changed bytes, and a newer header. It checks that a valid backup survives repair and a normal write rotates the previous main file. Run `convert\test.ps1 'Q' -Size 960x540 -More @('-SaveCheck','-NullRHI')`.

The module builds with separate translation units to avoid pre-existing name collisions in a fresh unity build. Use the existing converter outputs.

SaveCheck reported **0 wrong**. The save patch passed `git apply --check` in a fresh clone at 3882e59.

## Frame time and loading

Unreal Insights isolated the main-thread spikes. The worst sampled zone load took 2311 ms, including 2057 ms in geometry construction. An individual async-loading flush reached 449 ms. Battle stage construction reached 161 ms. Sound loading peaked at 5 ms.

The patch starts loading destination meshes during the existing transition fade and warms battle assets when entering a zone. It reuses repeated mesh lookups within a build and assigns seasonal materials before render registration. The ordinary 427 → 435 doorway load took 336 ms before and 28 ms after.

| Resolution | Scene | Average ms | 1% low FPS | Slowest ms |
|---|---|---:|---:|---:|
| 1920×1080 | 427 | 6.10 → 6.08 | 114.4 → 92.5 | 10.27 → 13.35 |
| 1920×1080 | 445 | 6.28 → 6.01 | 27.6 → 36.0 | 157.33 → 92.42 |
| 1920×1080 | 446 | 6.86 → 6.74 | 12.0 → 13.7 | 375.23 → 387.44 |
| 1920×1080 | 448 | 6.05 → 5.93 | 73.3 → 93.1 | 31.76 → 17.13 |
| 1920×1080 | Battle | 6.26 → 5.98 | 29.4 → 95.9 | 219.10 → 22.54 |
| 3440×1440 | 427 | 8.19 → 8.29 | 95.1 → 56.2 | 10.99 → 39.21 |
| 3440×1440 | 445 | 16.45 → 8.26 | 5.3 → 27.4 | 520.48 → 103.42 |
| 3440×1440 | 446 | 22.96 → 9.26 | 1.2 → 10.3 | 2336.15 → 336.90 |
| 3440×1440 | 448 | 16.65 → 8.39 | 33.3 → 48.0 | 35.71 → 37.90 |
| 3440×1440 | Battle | 8.28 → 10.77 | 30.7 → 33.5 | 201.31 → 83.49 |
| 3440×1440 | 427 → 435 door | 8.44 → 7.95 | 13.5 → 33.1 | 343.99 → 45.51 |

These are sequential offscreen runs on the same machine. Startup and OS/Unreal caches differed between runs, so the numbers include run-to-run variation. The zone windows for 445, 446, and 448 include direct test jumps, which bypass the regular fade and its warmup. The battle window includes entry through the command screen. The 1% low uses the mean duration of the slowest 1% of frames. The cold jump to 446 is still the worst hitch at 1920×1080.

Reproduce the matrix with `convert\profile_field.ps1`. It writes an Unreal Insights trace and frame statistics under `Saved/FieldProfile`. The original reports and `before-insights.csv` are also in the isolated clone.

## Controller

Run `convert\controller_check.ps1`. The smoke test injects gamepad keys through the same input entry point as play. The title and opening run exercises the naming keyboard and advances to the house. Separate field fixtures cover pause, Bag, the Town Map, the Pok?dex list and detail page, options, battle commands, battle moves, the battle Bag, the PC boxes, and a shop purchase with checkout. Fixtures start at explicit locations, use a unique test slot, and assert the screen transitions from input.

The Town Map returns to the Bag when opened there and returns directly to the field when opened from its registered shortcut. The window mode control leaves hidden tests offscreen. Controller verification uses injected keys.

All **27 controller checkpoints passed**. The shop log confirms a purchase. The cumulative patch passed git apply --check on a fresh clone at 3882e59.
