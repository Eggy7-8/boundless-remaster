# The moves that were still missing

`change.patch` is cumulative, against commit 3882e59. Work goes on group by group; this is the state after **groups A to E**.

## Apply

`change-E-only.patch` is the last group alone, for a project that already has A to D; it applied cleanly to the real one at 05:30 on 29 December.

1. `python -X utf8 convert/battle.py <ROM>` (needed: the game refuses the old `battle.json`, which lacks the new messages)
2. `python -X utf8 notes/gemini/coverage/coverage.py`, `python -X utf8 convert/progress.py`, then build

`Remaster.Build.cs` turns the unity build off: `Options.cpp`, `Pokedex.cpp` and another file each have an `Ink` in an unnamed namespace, and a fresh clone did not compile when they were joined.

## A: shields, locks and what comes later (`BattleMoves.cpp`)

Protect, Detect, Endure, King's Shield, Spiky Shield, Baneful Bunker, Obstruct, Wide Guard, Quick Guard, Feint, Hyperspace Hole, Hyper Drill, Mighty Cleave; Magic Coat, Snatch; Substitute; Disable, Encore, Taunt, Torment, Heal Block, Embargo, Imprison, Throat Chop; Destiny Bond, Grudge, Perish Song; Wish, Future Sight, Doom Desire; Lock-On. Abilities: Aroma Veil, One Blow, Rapid Flow, Unseen Fist.

- `Barred()` says in the game's words why a move cannot be used; the menu greys it out, trainers skip it.
- Which moves a shield or a substitute lets through is read from the ROM's move flags, so sound moves are stopped by a substitute unless the ROM marks them.

## B: hiding, forced and own switches

Fly, Dig, Dive, Bounce, Phantom Force, Shadow Force and what reaches them (Gust, Twister, Thunder, Hurricane, Sky Uppercut, Earthquake, Magnitude, Fissure, Surf, Whirlpool); Bide, Focus Punch, Rage; Whirlwind, Roar, Circle Throw, Dragon Tail; U-turn, Volt Switch, Flip Turn, Parting Shot, Baton Pass, Teleport, Pursuit, Healing Wish, Lunar Dance; Power Herb. Abilities: Guard Dog, Suction Cups, Wimp Out, Emergency Exit.

- A turn can now stop in the middle (`Resume()`): after the player's U-turn the party opens, and the rest of the turn follows the choice.
- The foe now chooses its move before the player's Pokemon is changed, not after it has seen the new one (Pursuit needs that).
- A trainer changes Pokemon only through such moves; which one comes is drawn by lot. Experience then goes to who fought since the last change (`Fought` starts again).
- A Pokemon that hides leaves the picture by the same way as a fainted one, and comes back.

## C: calling and copying

Metronome, Mirror Move, Copycat, Sleep Talk, Assist, Me First, Mimic, Sketch, Transform, Snore; the Ability Imposter.

- `Slots()` gives the moves as they are now. What Mimic and Transform change is kept apart from the party, so nothing of it can get into a saved game; Sketch does change the party.
- The one that transforms is drawn as its target.
- The lists of moves that cannot be called are those of the newer games, not read from the ROM.

## Group D: terrains, rooms, Gravity, items and Berries (`BattleItems.cpp`, `BattleField.cpp`)

- The four terrains (5 turns, 8 with the Terrain Extender) with their power, healing, and what they keep away; Grassy Glide, Ice Spinner, Psyblade; the Abilities that make or use them. Trick Room, Wonder Room, Magic Room, Gravity (it also ends Fly, Bounce and Magnet Rise and bars the ROM's "barred by gravity" moves, greyed in the menu).
- Knock Off, Thief, Covet, Trick, Switcheroo, Bestow, Fling, Natural Gift, Pluck, Bug Bite, Incinerate, Recycle, Belch, Judgment, Techno Blast, Multi-Attack. Fling's power and effect, Natural Gift's power and type and what a Berry does are read from the ROM's item data (`goods` in `battle.json` is five numbers longer).
- Berries: the five stat Berries, Lansat, Starf, Micle, Custap, Enigma, Jaboca, Rowap, the five that may confuse, and the 17 that weaken an attack. With them Gluttony, Ripen, Cheek Pouch, Harvest, Sticky Hold, Magician, Pickpocket and Unburden are whole.
- **The player's things**: an item that was taken, swapped or knocked off comes back when the battle ends; one that was used up, thrown, eaten or burnt is gone. What was taken from a wild Pokemon is kept, from a trainer's not (`FBattle::Return`).
- Unsure: that coming back, Knock Off's half more power against a held item and the terrains' 1.3 are the modern games' rules, not read from the ROM's code. A terrain is only told, not drawn.

## Group E: the rest (`BattleMoves.cpp`, "the last ones")

- Pay Day (the coins are added after a won battle), Conversion, Conversion 2, Camouflage, Nature Power, Secret Power, Psycho Shift, Power Trick, Guard and Power Split, Acupressure, Miracle Eye, Telekinesis, Smack Down, Thousand Arrows, Present, Beat Up, Stockpile, Spit Up, Swallow, Uproar, Rollout, Ice Ball, Defense Curl, Last Resort, Echoed Voice, Retaliate, Fusion Flare and Bolt, Sky Drop, Strength Sap, Hard Press, Chatter, Roost, Shore Up, and Boundless's own (Stomping Tantrum, Lash Out, Spectral Thief, Plasma Fists, Photon Geyser, Shell Side Arm, Aura Wheel, Raging Bull, Scale Shot, Burning Jealousy, Eerie Spell, Population Bomb, Glaive Rush, Salt Cure, Syrup Bomb, Rage Fist, Gigaton Hammer, Blood Moon, Hydro Steam, Fickle Beam, Hyperspace Fury ...).
- `FBattle::Place` says where the battle is (town, cave, grass, water) for Nature Power and its like; `BattleScreen.cpp` sets it from the battle stage.
- Counted as right because one against one they are plain attacks: Flame Burst, Round, the three Pledges, Life Dew; and Tera Blast and Tera Starstorm, because the ROM's own text says there is no Terastal in battle.

## Not made

- **Only for double battles (5)**: Follow Me, Rage Powder, After You, Ally Switch, Quash. They still say so in the game. Helping Hand fails, as it does one against one.
- **Partly**: Relic Song changes Meloetta's type and stats, but not its picture (the game has none of it yet).
- **Pictures**: no doll for Substitute, nothing drawn for terrains, rooms or Gravity; there are only the messages.

## Unsure

- Rules of the modern games that were not read from the ROM's code: Boundless's own moves; odds of a second Protect (1/2, 1/4 ...); which moves Metronome and the others may not call; Dark Void works for everybody, as the ROM's text names no owner; Chatter never confuses, as the ROM's data gives it 0 of 100; Sky Drop refuses 200 kg and more.
- Trainers judge a move by its damage and by whether it would fail. They do not plan with Trick Room, terrains or Stockpile, and change Pokemon only through a move.

## Tests (on 3882e59 with this patch)

- `convert\test.ps1 'Q' -Size 960x540 -More '-BattleCheck','-NullRHI'`: moves 413 fixed-number checks, 0 wrong; field and Abilities 289, 0 wrong; 6000 battles with any Pokemon, Ability, move and item (78020 turns) without a fault; the older battle checks, evolving, weather and sound 0 wrong. The project's other checks were not run.
- `git apply --check` is clean on 7713f74; not built or run there.
- Hidden battles looked at: Dig; Baton Pass (the party opens in the middle of the turn); Grassy Terrain. Not looked at: Transform's picture, Sky Drop's two that vanish, the money line of Pay Day.
- Counted by `coverage.py`: moves 585 -> 752 right of 758, Abilities 235 -> 262 right of 326; the whole game 42.9 %.
