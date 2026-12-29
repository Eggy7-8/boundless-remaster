# Effects (`notes/helpers/effects/`)

Implemented against `8ae3f0a` (`main`, with doubles). Working clone kept at `%TEMP%\br-effects` (branch `effects`). After applying `change.patch`: run `python convert\battle.py "<ROM>"` and `unreal_import.py` (`AllowCommandletRendering`) to import `subf.png`, `subb.png`, and `rom_fx.png`. `BattleScreen.cpp` changes are limited to +7 lines.

## Part 1: Battle field and status looks (done)

- **ROM assets (`convert/effects_art.py`, hooked from `convert/battle.py`)**:
  - Extracts Black 2 Substitute front/back sprites from `a/0/0/4[15020..15033]` -> `extracted/mons/subf.png`, `subb.png` (`MI_mon_subf`, `MI_mon_subb`).
  - Decodes 64 curated ROM battle/field particle sprites from `a/0/0/6`, `a/0/4/6`, and `a/0/7/5` (`TPS` SPT formats 1/2/3/4/6) into an 8x8 atlas `extracted/ui/rom_fx.png` (+ metadata in `extracted/battle/rom_fx.json`).
- **Snapshot-synced battle field visuals (`Source/Remaster/BattleFieldFx.h`, `Source/Remaster/BattleFieldFx.cpp`)**:
  - Added `FBattleFieldSnap` + `EShow::Field` (`PushField()` in `Battle.cpp` / `BattleDouble.cpp`) so field, screen, hazard, Substitute, and status changes render at the exact turn message step in both singles (`0..1`) and doubles (`0..3`), asking `Spot(Who, ...)` / `Mid(Side, ...)`.
  - Kept `BattleScreen.cpp` changes to 7 lines (`Open`, `Close`, `Show`, `Stand`, `DrawFight`).
  - **Four Terrains**: matte feathered 3D ground disk (`M_Glass`, zero glare) + slow small ROM particles (`Bolt0`/`Sparkle` Electric, `Leaf`/`Petal` Grassy, `Mist`/`Dust` Misty, `Sparkle`/`Swirl` Psychic).
  - **Rooms & Gravity**: calm cues for Trick Room (isometric grid + `Swirl`), Wonder Room (teal `Sparkle`), Magic Room (`Star` ring), and Gravity (downward pixel streaks + ground rings).
  - **Substitute**: 3D `subf`/`subb` doll at `Spot(Who, ...)`, stepping the active fighter slightly behind it and swapping cleanly on `EShow::Places` (Ally Switch).
  - **Transform & Form changes**: `EShow::Shape` swirl/glow morph burst (including `RelicSong` in `BattleMoves.cpp`).
  - **Barriers & Side fields**: beveled 3D translucent barrier panes (`M_Glass`) + crisp pixel accents for Reflect, Light Screen, Aurora Veil, Safeguard (`Angel`), Mist (`Mist` puffs), Tailwind, and Pledge fields (`Rainbow`, `FireSea`, `Swamp`).
  - **Entry hazards**: Stealth Rock (orbiting `SharpRock`/`Stone`), Spikes / Toxic Spikes (`Spike` rows), and Sticky Web around `Mid(Side, ...)`.
  - **Targets & statuses**: Leech Seed (`Roots` + drifting `Leaf`), trapping coils/elemental rings (`Flame`/`WaterDrop`/`Smoke`/`Bee`/rings), Curse (`GhostFace`), Confusion (orbiting `Duck`s), Sleep (`SleepZ`), Burn (`Flame`), Poison (`Poison`), Paralysis (`Bolt`), and Freeze (`Frost`).

## Part 2: Move animations audit & 60+ most-met BW2 moves (done)

- **Audited all 748 working moves (`Made()` in `Battle.cpp`)** and ranked the most-met moves up to Badge 3 across trainers (Lv <= 25) and wild/dark/surf/fish encounters in `extracted/battle/battle.json`.
- **Upgraded `Source/Remaster/MoveShow.cpp` (`ELook`, `LookOf`, `Draw`)**:
  - Replaced mismatched generic fallback hits by type/kind (`Poison` -> `Sludge`, `Bug` -> `BugSwarm`, `Ghost` -> `Ghost`, `Grass` -> `LeafCut`, `Ice` -> `Ice`, `Fairy` -> `Star`, normal/dark non-punch contact -> `Crush`).
  - Added 22 specialized move animations driven by `FBattleFieldFx::StampRomFx` (64 ROM particle sprites, matte palettes, 2v2-safe `Spot(Who, ...)` / `Mid(Side, ...)` coordinates):
    - Contact & strikes: `Peck`, `Claw`, `Slap`, `Roll`, `Crush`, `TailSlam`, `LeafCut`, `BugSwarm`, `Star`
    - Projectiles & elements: `Mud`, `Bubble`, `Sludge`, `Smoke`, `Ghost` (violet-tinted `ShadowOrb` + `GhostFace`), `Wisp`, `Ice`
    - Status & field moves: `EyeLook`, `Charm`, `BellSound`, `Focus`, `Shield`, `Hazard`

## Part 3: Level-up, Evolution, and Poké Center heal machine (done; badge film skipped)

- Badge award film skipped as instructed (`FStaging::Award` already exists in `Castelia.cpp`).
- **Level-up (`BattleFieldFx.h` / `BattleFieldFx.cpp`)**: added `LevelLeft[4]` on `EShow::Level` (plus `EShow::Places` swap in doubles) drawing a short golden `ERomFx::HealRing` sweep and spiraling `ERomFx::Star`/`Sparkle` flourish around `Spot(Who, ...)`, requiring zero extra lines in `BattleScreen.cpp`.
- **Evolution (`Source/Remaster/Evolve.cpp`)**: added matte aqua `ERomFx::HealRing`, morph `EvoSwirl`/`EvoGlow` + orbiting `Star`/`Sparkle` crystals in `ARemasterHUD::DrawEvolve`, plus a clean outward ring/star burst on completion (`EStep::Shown`) and softened screen flash (`0.42f`).
- **Poké Center heal machine (`Source/Remaster/Story.cpp`, `BattleFieldFx.cpp`, `RemasterGame.h`, `RemasterGame.cpp`)**: wired opcode `0x12F` (`PokecenPlayHealingSequence`) to `ARemasterGame::PlayHealFx`, turning the Nurse toward the tray, playing the ROM heal jingle (`1300`), placing 1–6 pixel Poké Balls onto the octagonal tray behind her, pulsing matte gold/aqua with `HealRing`, and floating `Note1`/`Note2` sprites via `ARemasterHUD::DrawHealFx`.

## Verification (run after final code edit)

- `unreal_import.py`: `REMASTER done, 0 problems` (run after Part 1 asset additions; no `convert/` or `Content/` changes afterward).
- `-BattleCheck`: `water check: 0 wrong`; `field, Abilities and their moves: 289 checks, 0 wrong`; `shields, locks and the other moves: 413 checks, 0 wrong`; `two against two: 77 checks, 0 wrong`; `evolving check: 0 wrong`; `checks: 0 wrong` (`31283` turns); `weather check: 0 wrong`; `sound check: 0 wrong`.
- `-BoxCheck`: `box check: 0 wrong`; `nickname check: 0 wrong`.
- `-FieldItemsCheck`: `field items check: 0 wrong`.
- `-ShopCheck`: `shop check: 0 wrong`.
- `-DexCheck`: not run against `dex.json` (`extracted/game/dex.json` absent in test mirror; `convert/pokedex.py` was not modified).
- Visual filmstrips inspected:
  - Part 1: 1920x1080 singles & 3440x1440 2v2 (`-Foe=175 -Set=P59:10,P501:10`) terrains, rooms, gravity, Substitute, barriers, hazards, Leech Seed, statuses.
  - Part 2: 68 top-met moves (`moves_sheet1.png..5.png` + `moves_ghost_fix.png`, `1280x720`).
  - Part 3: `p3_heal_sheet.png` (Zone `435` Nurse Joy 6-ball tray + notes), `p3_lvl_sheet.png` (`-Foe=712`, Espeon Lv10->11 golden ring/sparkles), `p3_evo_sheet.png` (Snivy->Servine morph aura + burst).
- `git apply --check` of `notes/helpers/effects/change.patch` on clean `8ae3f0a` worktree: exited 0.
