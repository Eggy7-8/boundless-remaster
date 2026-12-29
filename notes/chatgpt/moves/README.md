# Generation V battle moves

## Moves the base rejects

The inventory uses every grass slot and level in the extracted battle data, every trainer whose entire team passes `FDex::Shown`, and all three level-five starters. It includes explicit trainer sets and reproduces `FDex::Make` for default sets.

- In a generated or explicit moveset — 35 Wrap, 48 Supersonic, 50 Disable, 67 Low Kick, 68 Counter, 73 Leech Seed, 109 Confuse Ray, 116 Focus Energy, 117 Bide, 118 Metronome, 150 Splash, 175 Flail, 180 Spite, 186 Sweet Kiss, 193 Foresight, 203 Endure, 213 Attract, 215 Heal Bell, 226 Baton Pass, 241 Sunny Day, 251 Beat Up, 267 Nature Power, 269 Taunt, 270 Helping Hand, 275 Ingrain, 278 Recycle, 281 Yawn, 300 Mud Sport, 316 Odor Sleuth, 346 Water Sport, 352 Water Pulse, 374 Fling, 383 Copycat, 390 Toxic Spikes, 486 Electro Ball, 611 Infestation, 853 Axe Kick.
- In a learnset at or below those levels, but absent from the generated or explicit sets — 182 Protect, 227 Encore, 260 Flatter, 273 Wish, 324 Signal Beam, 432 Defog.

## Implemented

- Low Kick and Grass Knot read the target's ROM weight in tenths of a kilogram. Flail and Reversal use the six Generation V HP bands.
- Focus Energy adds two critical-hit stages. Splash uses the ROM's no-effect message. Confusion handles direct and secondary effects, self-damage, recovery, and switching.
- Binding uses the ROM's duration data, including the application turn, and handles Grip Claw, Binding Band, Shed Shell, Smoke Ball, Run Away, and Rapid Spin. The trapping effect ends when its user leaves or faints. Later moves sharing the ROM's binding effect use its generic trap message where there is no dedicated entry.
- Copycat remembers the last move that actually started, including a miss or failed effect. It reuses the normal execution path and spends only Copycat's PP. Moves the Remaster still cannot execute are unavailable to Copycat.
- Also implemented Electro Ball, Leech Seed, Spite, Foresight and Odor Sleuth, Heal Bell, Helping Hand's singles failure, Yawn, Mud Sport and Water Sport, Flatter, and the crash effect used by Axe Kick. Trainer scoring uses current variable power and discounts several blocked or redundant choices.

## Remaining

Disable, Counter, Bide, Metronome, Endure, Attract, Baton Pass, Sunny Day, Beat Up, Nature Power, Taunt, Ingrain, Recycle, Fling, and Toxic Spikes still need effects. Protect, Encore, Wish, and Defog remain from the earlier learnset entries.

## Verification

`git apply --check` passed against the clean `33e167d` files with CRLF preserved in Battle.cpp. Python parsed the converter and ran its data and message extraction through the final pre-render assertions with the local Boundless ROM. Regenerate `extracted/battle/battle.json` with the updated `convert/battle.py` after applying the patch because the rules read new fields and messages.

The Unreal build, gameplay, and `FDex::Check` execution remain unverified. The patch adds deterministic checks to `FDex::Check` for the new mechanics.

References for timing and boundaries are [Flail power in BW](https://www.smogon.com/dex/bw/moves/flail/), [binding in Generation V](https://bulbapedia.bulbagarden.net/wiki/Bound), [confusion damage](https://bulbapedia.bulbagarden.net/wiki/Confusion_(status_condition)), and [Copycat's move history and exclusions](https://bulbapedia.bulbagarden.net/wiki/Copycat_(move)).
