# Abilities, weather, screens and hazards

`change.patch` is against commit 8b219d4. Counted by `coverage.py`: moves **341 -> 585 right of 758**, Abilities **12 -> 235 right of 326**; the whole game 28% -> 36%.

## What it does

- **Abilities** (`BattleAbility.cpp`): hooks for entry, blocking a move, damage dealt and taken, contact, status, stat change, speed and order, a knock-out, leaving, end of turn. `Guards()` is the check that Mold Breaker ignores; an Ability is only named when it did something.
- **The field** (`BattleField.cpp`): sun, rain, sand, hail (5 turns, 8 with the rock), Reflect, Light Screen, Aurora Veil, Safeguard, Mist, Tailwind, Spikes, Toxic Spikes, Stealth Rock, Sticky Web, and the damage, accuracy and end-of-turn rules.
- **Moves**: those that become possible with these. `BattleEffects.h` names the effect numbers. Some moves share an effect number in the ROM's data but do different things (Parting Shot/Memento, Tidy Up/Dragon Dance, Captivate/Eerie Impulse), so those go by move number.
- **Weather at the start**: the ROM does begin a battle with the zone's weather, for good (`BtlServerFlow_StartBattle`), so rain and snow outside carry over as rain and hail.
- **Look** (`Weather.cpp`): rain and snow as outdoors; new are sand (tan veil, driving streaks) and sun (light warm tint).
- **Rain's sound**: the ROM's archive has no lasting rain loop. `sound.py` makes a quiet 2.6 s one from Rain Dance's own sound; it follows the weather's fade, outdoors and in battle.
- Moves that are not made still say so in the game.

## Apply

Order (ROM path as the argument for the first two):

1. `python -X utf8 convert/battle.py <ROM>` (needed: the game refuses the old `battle.json`, which lacks the new messages)
2. `python -X utf8 convert/sound.py <ROM>` (makes `rain.wav`)
3. `python -X utf8 notes/gemini/coverage/coverage.py`
4. `python -X utf8 convert/progress.py`, then build

If `README.md`, `notes/progress.json` or `notes/progress.svg` no longer apply, leave them out (`git apply --exclude=README.md --exclude='notes/progress.*'`); steps 3 and 4 write them again.

## Tests, all on 8b219d4

- Build without errors.
- `convert\test.ps1 'Q' -Size 960x540 -More '-BattleCheck'`: field and Abilities 267 fixed-number checks, 0 wrong; 6000 random battles with any Pokemon, Ability, move and item (76280 turns) without a fault; the older battle checks 0 wrong; evolving, weather and sound 0 wrong.
- Pictures looked at, 1720x720: rain from outside and from Rain Dance, hail (before the last two upstream commits); sand and sun (on da3e2d0, one commit before this one, which changes only the cave). For example `convert\test.ps1 "M P:Wild T W4 V:ab-sand-,0.4,1 W3 Q" -Fast -Size 1720x720 -At '427,15,58' -More '-Hour=12','-Seed=5','-Set=40A1:7,P449:20'`.
- Sound, with `-Record`: outdoors `-Weather=rain` is louder than `-Weather=none` in all eight parts of the recording (first part 1200 against 1175, last 1805 against 1678); a hidden battle showed it coming in with the weather. Nobody has listened to it, only the numbers were compared. Fading out was not recorded.

## Not done

- **Moves partly right (22)**: Twineedle, Thunder, Defense Curl, Snore, Magnitude, Twister, Swallow, Roost, Copycat, Dark Void, Hurricane, Relic Song, Hyperspace Fury, Shore Up, Photon Geyser, Double Iron Bash, Aura Wheel, Life Dew, Scale Shot, Shell Side Arm, Burning Jealousy, Population Bomb.
- **Moves that hit without their extra (63), as before**: among them Knock Off, U-turn, Volt Switch, Flip Turn, Rollout, Pursuit, Thief, Dragon Tail, Focus Punch, Earthquake and Surf (against Dig and Dive).
- **Moves not made (88)**: Protect and its kin, Substitute, the two-turn moves that hide (Fly, Dig, Dive), Roar and Whirlwind, Encore, Taunt, Disable, Trick Room, terrains, Baton Pass, Parting Shot, Hard Press and others.
- **Abilities partly right (9)**: Natural Cure, Unburden, Aroma Veil, Cheek Pouch, Ripen, Guard Dog, Canopy, One Blow, Rapid Flow.
- **Abilities not made (82)**: those for an ally, auras, Ruin, terrains, the three strongest weathers, form changes, item stealing, Illusion, Imposter, Neutralizing Gas and others.

`extracted/battle/coverage.json` has every name with what is missing.

## Unsure

- Fell Stinger, Last Respects, Bolt Beak and Dire Claw follow the modern games' rules, and Storm Commander's boost is counted as move power; not compared with Boundless while it runs.
- The ROM's field weather 1 (light rain) starts no rain in battle; here any rain does. No zone made so far has it.
- Trainers do not know about Abilities that absorb a move, so they may still pick one.
- Of the Berries only Oran works, as before.
