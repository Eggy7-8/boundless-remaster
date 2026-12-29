# lesson-pc: Bianca's catching lesson, and the PC

`change.patch` is against commit 067c20d (cloned at 30562bb, then rebased as the project moved on).

## What was wrong
Both script commands were skipped ("left out"): `CallCaptureDemo` (0x179) and `CallPC` (0x14F). The PC tile had no handler at all.

## What it does
- **Lesson (Route 19):** a battle that plays by itself. Bianca throws out Lillipup Lv.5, it uses a move on a Purrloin Lv.2 (which is kept at 1 HP or more), then the ROM's two lines and Bianca's Ball, which always holds. The species and levels are read from the ROM's own code. Bianca is drawn from their back picture in the ROM (trainer class 38). Party, Bag, money and Pokemon are left as they were; the script then goes on.
- **PC:** the tile runs the ROM's script 10090, with its words, menus and the descriptions under the choices.
- **Boxes:** deposit, withdraw, move and swap, summary (the existing screen), release with a question, 24 boxes with the ROM's names (L1/R1, or up to the name and left/right). The last Pokemon that can fight cannot be put away or released. A deposit heals HP and status. A released Pokemon's held item returns to the Bag.
- **Full party:** a catch goes to the shown box, else the next free place, with the ROM's "transferred to BOX n" line. Before, it was let go.
- **Saves:** version 6. Saves of versions 1 to 5 load. An older build cannot read a version 6 save.

## To deliver
`git apply notes/helpers/lesson-pc/change.patch`, then:
1. `python -X utf8 convert\aspertia.py <rom>` (the PC tile)
2. `convert\battle.py <rom>` (box words, lesson lines, Bianca's picture)
3. `convert\title.py <rom>`, then `opening.py <rom>`, then `sound.py <rom>`
4. Build, then `convert\import.ps1`

## Checks (on 067c20d)
- Build: succeeded.
- `-BoxCheck`: `box check: 0 wrong` (moving, full party, full box, every box full, last Pokemon, release, save and load, older save).
- `-BattleCheck`: `checks: 0 wrong` (now includes the lesson, 40 seeds); `sound check: 0 wrong`.
- `-ShopCheck`: `shop check: 0 wrong`; the weather check that runs with `-BattleCheck` also says 0 wrong.

Lesson, with pictures (the story goes on, the party stays at one):

    .\convert\test.ps1 "U3 W2 A W1.5 A W1.5 A W1.5 A W1.5 A W1.5 A W1.5 A W1 V:y,1.5,16 W28 G Q" -Size 1920x1080 -At '437,21,29' -More '-Set=40A1:6,P501:5','-Save=lesson','-Seed=5'

PC, up to a first deposit:

    .\convert\test.ps1 "W1 U W0.3 A W2 A W2.5 C0 W2.5 A W2.5 A W2.5 A W1 C1 W1.5 S:z1 Q" -Size 1920x1080 -At '435,4,12' -More '-Set=40A1:6,P501:8,P504:5,P506:7','-Save=pc','-Seed=5'

Also played by hand-written scripts and looked at, on earlier commits: the last-Pokemon refusal, summary, release, move, changing box, "Continue Box operations?", switching off, saving in game and loading it from the title, withdraw, and a catch with a full party (it went to BOX 1). Box screen seen at 960x540, 1920x1080 and 3440x1440.

With other helpers building, the engine can take over `test.ps1`'s 100 seconds to start (it waits for UnrealBuildTool). I ran a copy with a longer limit.

## Unfinished or unsure
- "Battle Box" and "Move items" say "(This is not made yet.)".
- "Nate's PC" opens, but Mailbox does nothing. "Help" says its line and closes the PC. Neither traps the player.
- All 24 boxes are open from the start (the original opens 8 first). No jumping to a box by name. A `shortcut:` comment in `Boxes.cpp` says so.
- The action menu in the box screen covers part of the right-hand panel while it is open.
- Professor's PC did not appear in the menu at this point of the story; not checked later.
- Zone 435 logs `command 1000 at 75 of file 1276 is unknown` on entry. This patch does not touch that.
- Not tried: a real controller, keyboard, the Xbox button layout.
