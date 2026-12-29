# Field items

Base commit **8b219d4**. The work and local checkpoints are in `%TEMP%\br-field-items`.

- In the Bag's TMs pocket, pick a TM or HM. Each party row shows whether the member can learn the move, already knows it, or is unable. A full moveset opens the level-up move replacement screen, including its cancel action and HM protection. Machines stay in the Bag.
- In Key Items, choose **Register** or **Deregister**. Press **R** on the keyboard, **Triangle** on PlayStation, or **Y** on Xbox in the field. The pause screen shows the shortcut, and the Bag marks the registered item. Story removal of the item clears the registration.
- Give the Bicycle with `-Bike` in a test. Use it from the Bag or through the shortcut. It moves at 12 tiles per second. Running Shoes move at 8. Entering an indoor zone dismounts the player, and indoor use gives a message.
- Repel, Super Repel and Max Repel last 100, 200 and 250 steps. Encounters below the first conscious party member's level are suppressed. The game shows a message on expiry. Escape Rope is refused without consuming it because the current map data supplies no supported escape destination.

## Generated data

The existing output order is **aspertia.py**, **data.py**, then **battle.py**. TM and HM move IDs come from `extracted/game/story.json`. Species and forms take their compatibility from `machine_words` in `extracted/data/pokemon.json`. The existing outputs worked as copied, so no converter changes are required.

The copied output has no dedicated cycling sprite or music. The bicycle uses the hero's running frames in motion and keeps the area music. If the project supplies a cycling sprite and track, `scenes.json` can select them through `cycling_sprite` and `cycling_music`. The sprite uses the existing sprite metadata and imported material format. The track uses the existing numbered WAV format.

## Save integration

`FieldItemSave` appends the registered item and remaining Repel steps. The isolated build reads its version 10 saves and legacy saves through version 7. When combining the other helpers, run `FieldItemSave` after the version 8 Pokédex and Trainer Card block and the version 9 nickname block in both `Pack` and `Unpack`. Retain `SAVE_VERSION = 10`. Use the combined build for version 8 and 9 save checks. Discard isolated version 10 test saves before using the combined build, whose earlier blocks are present in the version 10 payload.

## Verification

- Win64 Development editor build succeeded.
- `git apply --check` passed on a fresh clone checked out at 8b219d4, 68e8cb8 and 0d77805.
- FieldItemsCheck, BattleCheck, BoxCheck and ShopCheck each reported **0 wrong** on the final build.
- Run checks with `convert\test.ps1 'Q' -Size 960x540 -More @('-FieldItemsCheck','-NullRHI')`, swapping the check switch for `-BattleCheck`, `-BoxCheck` or `-ShopCheck`. `-FieldItemsCheck` covers TM and HM compatibility, move replacement, registration, a version 10 round trip, version 7 loading and Repel filtering.

- Capture command from the clone: `.\capture-field-items.ps1`. It runs `convert\test.ps1` offscreen at 960?540 and 3440?1440. The machine captures show all three compatibility states, the shared move replacement prompt and the updated status after learning. The bicycle captures show the Bag registration and indoor refusal. The wide run resumed the separately named test save and rode using the controller shortcut through scripted input.
- The Center logs an existing unknown story command 1000 on entry. The capture still reached the indoor Bicycle message at both resolutions. The Magikarp portrait is missing from the copied mini-icon output.
