# Options, Town Map, nicknames

`change.patch` is made against `8b219d4` (`git apply --3way`). Copy: `%TEMP%\br-options-map2`, committed there on top of that commit.

**Options** (`Options.cpp`; pause menu, where "Button layout" was): text speed, battle scene (move animations), battle style shift/set, music, sound, full screen/window, buttons. Left and right change a row at once. Kept in the config, section `Remaster`; tests (`-Play=`) use `RemasterTest` and never touch the player's. The title keeps its row for the buttons.

**Town Map** (`TownMap.cpp`; Bag, Key Items, item 442): the ROM's picture of Unova with 86 places, a free cursor, a card with name, description and facilities, the player's place blinking. N's Castle and the Abyssal Ruins only show with the story's flag.

**Nicknames** (`Nickname.cpp`): after a catch, and in the starter scene with Black 2's own questions ("No" goes back to the board). The board is the opening's, now `FNameBoard` in `Staging.h` / `Opening.cpp`: 7 letters there, 10 here. OK without letters, or with the kind's own name: no nickname. `Dex.Name(Mon)` gives the nickname everywhere; the summary's "Species" stays the kind.

## Putting it in

1. `python -X utf8 convert\options.py "<ROM>"`, always after `aspertia.py` (also in HOW-TO). It writes `extracted/ui/townmap.png` and `extracted/game/options.json`.
2. `convert\import.ps1` (one new texture, `T_townmap`), then build.

**Save**: version 9, one block at the very end (`SaveNicknames`, after `All` in `Pack` and `Unpack`): who by place, and the letters. Version 8's block belongs inside `All` under `Version >= 8`; keep `SAVE_VERSION = 9`. Put both patches in before anyone plays: a version 9 save made without the version 8 block can't be read once that block is in.

## Checked (`convert\test.ps1`, always with `-Save=optmap`)

| Test | Shown |
|---|---|
| `Q` with `-More '-BoxCheck'` | box check 0 wrong; nickname check 0 wrong: party, box, swap, full party, save and load, evolving, saves of versions 4, 6 and 7, names too long or with letters the font lacks |
| `-ShopCheck`, `-BattleCheck` | 0 wrong each; every second trainer battle now runs in the style SET and must never offer a change |
| `M W1 P:Options ...` | every row changes; seen at 960x540, 1920x1080, 3440x1440 |
| the same without `-Multiprocess`, twice | the second start has the first one's choices. `test.ps1` can't show this: with `-Multiprocess` Unreal writes no config |
| wild battle with BATTLE SCENE off | no move animation, HP falls, battle ends as usual |
| `M W1 P:Bag W1 L W1 A W1 S:mu ... Q` with `-Set=I442:1` | map, cursor, names, back to the Bag; from inside the Center too; three sizes |
| `M W1 P:Wild T D W0.2 A W1 A T W0.5 A W1.5 K:R K:E K:X W0.4 A ...` with `-Set=...,I1:9` | "Rex was transferred to BOX 1", saved, Continue, Rex in the PC's box |
| starter scene, `-At '427,4,8' -Set=40A1:3,F742:0` | "Leafy", No, "Lea", Yes, script runs to its end; Lea in the menu |

The scenes with a starter, saving and the PC ran on the first version of the patch (on `5021000`). On `8b219d4` I ran the three checks again and looked at map, options and naming after a catch.

## Not checked, or unsure

- Full screen/window on a real monitor. In the hidden test the picture did change to three quarters of its size.
- Volumes by ear.
- The evolution scene itself with a nickname was not watched; the rule check covers that it is kept.
- Rows the original doesn't have (MUSIC, SCREEN, BUTTONS), their descriptions and the button hints are my words.
- Boundless's second land and White Forest are not on the map; White Forest has the same spot as Black City.
- Nicknames can't be changed later: the Name Rater isn't made. `0x110` only answers "has a nickname"; `0x10D` still always gives the first Pokemon.
- Seen, not mine: after the starter scene the lookout is dark although `-Hour=14`, already before the naming screen.
