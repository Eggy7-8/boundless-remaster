# Effects (`notes/helpers/effects/`)

Implemented against `8ae3f0a` (`main`, with doubles). After applying `change.patch`: run `python convert\battle.py "<ROM>"` and `unreal_import.py` (`AllowCommandletRendering`) to import `subf.png`, `subb.png`, and `rom_fx.png`.

## Part 1: Battle field and status looks (done)

- **ROM assets (`convert/effects_art.py`, hooked from `convert/battle.py`)**:
  - Extracts Black 2 Substitute front/back sprites from `a/0/0/4[15020..15033]` -> `extracted/mons/subf.png`, `subb.png` (`MI_mon_subf`, `MI_mon_subb`).
  - Decodes 64 curated ROM battle/field particle sprites from `a/0/0/6`, `a/0/4/6`, and `a/0/7/5` (`TPS` SPT formats 1/2/3/4/6) into an 8x8 atlas `extracted/ui/rom_fx.png`.
- **Snapshot-synced battle field visuals (`Source/Remaster/BattleFieldFx.h`, `Source/Remaster/BattleFieldFx.cpp`)**:
  - Added `FBattleFieldSnap` + `EShow::Field` (`PushField()` in `Battle.cpp` / `BattleDouble.cpp`) so every field, screen, hazard, Substitute, and status transition renders at the exact turn message step in both singles (`0..1`) and doubles (`0..3`), asking `Spot(Who, ...)` / `Mid(Side, ...)`.
  - Kept `BattleScreen.cpp` changes to 7 lines (`Reset`, `Close`, `OnShow`, `Tick`, `DrawBack`, `DrawFront`).
  - **Four Terrains**: matte feathered 3D ground disk (`M_Glass`, zero glare) + slow small ROM particles (`Bolt0`/`Sparkle` Electric, `Leaf`/`Petal` Grassy, `Mist`/`Dust` Misty, `Sparkle`/`Swirl` Psychic).
  - **Rooms & Gravity**: calm background/arena cues for Trick Room (isometric grid + `Swirl`), Wonder Room (teal `Sparkle`), Magic Room (`Star` ring), and Gravity (downward pixel streaks + ground rings).
  - **Substitute**: 3D `subf`/`subb` doll at `Spot(Who, ...)`, stepping the real Pokemon slightly behind it and swapping seamlessly on `EShow::Places` (Ally Switch).
  - **Transform & Form changes**: `EShow::Shape` swirl/glow morph burst (including `RelicSong`).
  - **Barriers & Side fields**: beveled 3D translucent barrier panes (`M_Glass`) + crisp pixel accents for Reflect, Light Screen, Aurora Veil, Safeguard (`Angel`), Mist (`Mist` puffs), Tailwind, and Pledge fields (`Rainbow`, `FireSea`, `Swamp`).
  - **Entry hazards**: Stealth Rock (orbiting `SharpRock`/`Stone`), Spikes / Toxic Spikes (`Spike` rows), and Sticky Web (ground cobweb) around `Mid(Side, 4)`.
  - **Targets & statuses**: Leech Seed (`Roots` + drifting `Leaf`), trapping coils/elemental rings (`Flame`/`WaterDrop`/`Smoke`/`Bee`/rings), Curse (`GhostFace`), Confusion (orbiting ROM `Duck`s), Sleep (rising `SleepZ`), Burn (`Flame`), Poison (`Poison`), Paralysis (`Bolt`), and Freeze (`Frost` crystal rim).

## Part 2: Move animations audit & 60+ most-met BW2 moves (done)

- **Audited all 748 working moves (`Made()` in `Battle.cpp`)** and ranked the most-met moves up to Badge 3 across trainers (Lv <= 25) and wild/dark/surf/fish encounters in `extracted/game/battle.json`.
- **Upgraded `Source/Remaster/MoveShow.cpp` (`ELook`, `LookOf`, `Draw`)**:
  - Replaced mismatched generic fallback hits by type/kind (`Poison` -> `Sludge`, `Bug` -> `BugSwarm`, `Ghost` -> `Ghost`, `Grass` -> `LeafCut`, `Ice` -> `Ice`, `Fairy` -> `Star`, normal/dark non-punch contact -> `Crush`).
  - Added 22 specialized move animations driven by `FBattleFieldFx::StampRomFx` (64 ROM particle sprites, matte palettes, 2v2-safe `Spot(Who, ...)` / `Mid(Side, ...)` coordinates):
    - Contact & strikes: `Peck`, `Claw`, `Slap`, `Roll`, `Crush`, `TailSlam`, `LeafCut`, `BugSwarm`, `Star`
    - Projectiles & elements: `Mud` (muted earth brown), `Bubble`, `Sludge`, `Smoke`, `Ghost` (violet-tinted `ShadowOrb` + `GhostFace`), `Wisp`, `Ice`
    - Status & field moves: `EyeLook`, `Charm`, `BellSound`, `Focus`, `Shield`, `Hazard`
- Checks on Part 2: `-BattleCheck` `0 wrong` (`water check: 0 wrong`, `289` field checks `0 wrong`, `413` move checks `0 wrong`, `77` double checks `0 wrong`, `evolving check: 0 wrong`, `31283` battle turns `0 wrong`, `weather check: 0 wrong`, `sound check: 0 wrong`); filmed and inspected 68 top-met moves via `V:` in `test.ps1` (`moves_sheet1.png..5.png` + `moves_ghost_fix.png`).
