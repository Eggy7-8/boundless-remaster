# Trainer move selection

Base commit **0d77805**. The isolated checkout is `%TEMP%\br-moves-rest`.

Trainers prefer a move that can affect the target. The score accounts for type immunities, absorbing and blocking abilities, ability bypass, reflected moves, status immunities, and supported effects already active or at their limits. The preview runs the same block conditions as execution with their effects suppressed. If all moves with PP are ineffective, the trainer can still spend PP.

The first patch covers trainer move choice. The coverage classifications stay the same. Running `notes/gemini/coverage/coverage.py` regenerated the report with 585 complete, 22 partial, 63 damage-only, and 88 unimplemented active moves. Use the existing converter outputs.

## Verification

- `git apply --check` passed in a fresh clone at 0d77805.
- The fixed-number cases check absorption, type immunity, ability bypass, direct and delayed status failure, fallback with no effective moves, and preservation of HP and the message queue during scoring.
- Run the engine checks with `convert\test.ps1 'Q' -Size 960x540 -More @('-BattleCheck','-NullRHI')`.
- Win64 Development editor build passed. The field suite reported **276 checks, 0 wrong** and completed **6,000 randomized battles in 77,610 turns**. The main battle, evolving, weather and sound checks each reported **0 wrong**.

## Held and Bag recovery

Apply `change2.patch` after `change.patch`. The second patch enables held recovery through the Bag's existing HP, PP, and status data. Ten recovery berries have those fields in the copied data. Held HP recovery uses the existing half-HP trigger, PP recovery waits for depletion, and a status cure triggers when its matching condition is present. The held item is spent on a useful effect and respects held-item suppression. The Bag retains its existing use rules.

The new checks cover HP and PP triggers, a permanent status cure, confusion, suppression, single consumption, and recovery from the Bag. The converter outputs remain sufficient. The 88 unimplemented, 22 partial, and 63 damage-only active moves remain in their existing coverage groups. Stat-boost and damage-weakening berries still lack support.

- The incremental Win64 Development editor build succeeded. The final -BattleCheck reported **289 fixed checks, 0 wrong** and completed **6,000 randomized battles in 77,610 turns**. The main battle, evolving, weather and sound checks also reported **0 wrong**.
- Both patches were checked in order in a fresh verification clone at 0d77805. The coverage script regenerated the same counts.
