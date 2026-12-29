# Move animations

Apply `change.patch` to base `30562bb`. The patch adds original pixel effects in `Source/Remaster/MoveShow.cpp` and connects them to the existing battle show. It assigns 32 early moves their own animation and selects a fallback for other moves from their type, category, targeting, contact, sound, stat changes, or name. The fallback set includes beams, thrown projectiles, falling hits, ground effects, waves, close hits, powders, auras, and stat changes.

Ranged moves use a wider shot through projectile travel, then the camera closes in on damage. Contact moves retain the hop and leave room for both sprites. The palette avoids full-screen flashes. Sound starts on the existing act and hit events. The length of a move's existing sound can add up to 0.10 seconds to its windup. The longest added wait compared with the previous show is 0.41 seconds for a physical ground attack and its impact. The patch is limited to battle presentation and its self-check.

## Build and data

Reuse the existing Content and extracted data. For a fresh build, run the existing ROM converters in this order with the usual ROM path as the argument to each script.

    python -X utf8 convert/aspertia.py ROM
    python -X utf8 convert/data.py ROM
    python -X utf8 convert/battle.py ROM
    python -X utf8 convert/title.py ROM
    python -X utf8 convert/sound.py ROM

Use the existing Unreal import in `notes/HOW-TO.md` if Content is missing. Build in PowerShell.

    & "$env:USERPROFILE\Epic Games\UE_5.9\Engine\Build\BatchFiles\Build.bat" BoundlessRemasterEditor Win64 Development "-Project=$PWD\BoundlessRemaster.uproject"

## Verification

The Unreal build compiled and linked the delivery patch with zero errors. `git apply --check change.patch` passed in a fresh clone at `30562bb`.

    .\convert\test.ps1 'Q' -Size 960x540 -More '-BattleCheck'

The battle rules and sound checks each reported `0 wrong`. The move resolver reported `920 numbers, 42 effects, 0 wrong`.

The offscreen film suite scheduled the ordinary Act and Hit events for Oshawott and Rockruff in both directions. I reviewed five frames per side for 14 moves during the 960x540 daylight pass and 15 during the 960x540 night pass. The 3440x1440 pass captured Tackle and Scratch from both sides. The night pass showed the wider framing during projectile travel and the continuous Earthquake rise and fall added after the first daylight review.

The working copy has the film strips, the temporary harness patch, and the montage script in `pictures/`. To repeat the film suite, apply `pictures/film-harness.patch` with `git apply --ignore-space-change` in a disposable copy, then rebuild and run the relevant command.

    .\convert\test.ps1 'W2 M P:Wild A W45 Q' -Fast -Sound -Size 960x540 -At '427,15,58' -More '-Hour=12','-MoveFilm=day','-Seed=5','-Set=P501:14'
    .\convert\test.ps1 'W2 M P:Wild A W53 Q' -Fast -Sound -Size 960x540 -At '427,15,58' -More '-Hour=22','-MoveFilm=night','-Seed=5','-Set=P501:14'
    .\convert\test.ps1 'W2 M P:Wild A W15 Q' -Fast -Sound -Size 3440x1440 -At '427,15,58' -More '-Hour=12','-MoveFilm=wide','-Seed=5','-Set=P501:14'
    python pictures/film-sheets.py day night wide

The shared Unreal SDK validation lock delayed some launches. The timeout after the night captures and the partial ultrawide run came from the stock test wrapper.

The production build also ran an ordinary wild battle from the Fight menu. The capture shows Tail Whip, the foe's Leer, and Water Gun with a target close-up on impact. The log recorded the Water Gun and super-effective impact cues.

    .\convert\test.ps1 'W2 M P:Wild A T A R V:real-status,0.16,20 A T A L D V:real-water,0.16,20 A W5 Q' -Fast -Sound -Size 960x540 -At '427,15,58' -More '-Hour=12','-Seed=5','-Set=P501:7','-LogCmds=LogRemasterSound Verbose'

The animation draws on the local reference stills and time-coded battle notes. Existing sound cues and clip lengths drive timing. The offscreen tests verify cue dispatch and the footage verifies visual timing. Listening verification is still open.
