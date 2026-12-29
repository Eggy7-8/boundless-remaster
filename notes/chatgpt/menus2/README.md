# Pause and party menus

Based on `e52eac1`. Apply `menus2.patch` from the project root.

- The pause HUD uses a tinted field view, diagonal bands, a local clock and location, and round buttons for the available actions.
- The party HUD uses a vertical roster and the selected Pokémon’s front sprite. Field, battle switch, and battle item targeting share this layout. Confirmation and action choices use slanted strips at the right edge.
- Verified `git apply --check` against archived HEAD. A trial apply reproduced all edited source files byte for byte, preserving their original line endings. Unreal 5.9 Win64 Development Editor compiled and linked in the temporary copy.
- Offscreen tests at 960×540 and 3440×1440 exercised party reordering, Summary, Give, Save, and Wild battle. The tests also confirmed field Use, declining Save and Quit, switching during battle, and healing with a Potion in battle. A layout check covered all pause button availability states.
- Physical controller input and visual comparison of the rendered screens were not tested.
