# Fixes against 0951271

| Finding | Change |
| --- | --- |
| 5 | Battle send-out, animation and HUD use a plain quad and fallback bounds when either side lacks a picture. Title lookups also check the sprite entry. The eligibility check in `Story.cpp` still skips scripted battles with missing art before they reach the renderer. Allowing those battles to start requires changing that check. |
| 6 | Bag medicine is limited to the medicine and berry pockets. Rare Candy grants exactly one level through the battle level-up rules, including HP growth and moves learned at that level. At level 100, or with Inf. Rare Candy, the Bag reports no effect and spends nothing. |
| 7 | Retained the locked tune selection, made the EndPlay frame counter atomic, and kept music clip setup separate from the effects cache. |
| 8 | Enabled automatic disposal of the world-local audio component. EndPlay stops it while it is valid. |
| 9 | Switching out restores the initial sleep counter. Waking and cures clear it. Save v4 stores it and validates its range. Saves v1–v3 use the remaining counter as the initial duration. The existing validation, overwrite and backup paths are preserved. |
| 10 | Struggle recoil rounds one quarter of maximum HP to the nearest point, with a one-point minimum. |
| 11 | A dedicated event starts the catch jingle after the ball animation and shakes. |
| 12 | The mixer selects pending music while the jingle plays and fades in that selection when the jingle ends. |
| 13 | The converter checks WAV headers, lengths and tune loop bounds before reusing files. It stages WAVs and the manifest beside their destinations before replacing them. |

`git apply --check`, actual application and `git diff --check` passed in a clean checkout of 0951271 using `core.whitespace=cr-at-eol`. A byte comparison confirmed that the applied files matched the edited copies and retained their original line endings.

Python syntax and synthetic recovery checks passed for missing and malformed manifests, an invalid loop, truncated WAVs, an interrupted staged write and an intact cache. Added cases to `FDex::Check` and `USpeaker::Check`.

Unverified in Unreal: compilation, the C++ checks, save migration with real save files, battle visuals and audio playback. No converter was run on ROM data.
