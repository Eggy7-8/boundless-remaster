# Shop after Gamma Emerald, pause menu in black and technical aqua

## Applying

`git apply --3way notes/helpers/shop-pause/change.patch`

The patch is against commit 30562bb. A plain `git apply` passes on a fresh clone but not on the folder as it was at delivery: other
uncommitted work had changed `RemasterGame.h`. `--3way` merged without conflicts on a throwaway copy of that state, and that copy compiled.

Then, in this order (the ROM path as in HOW-TO):

1. `python -X utf8 convert\shop.py <ROM>` (the clerk's lines into `shop.json`; `aspertia.py` does it too)
2. `python -X utf8 convert\battle.py <ROM>` (now also renders Delibird, no. 225)
3. Compile
4. The Unreal import (HOW-TO step 3), for Delibird's picture

## Shop

- Counter: the game view with Black 2's "Welcome! May I help you?" and Buy / Sell / Cancel at the right edge.
- A red and a dark half close and meet in Delibird's face; they open on the shop. Leaving a list goes back the same way.
- Delibird moves at the left, hops at a trade (sparks when you buy), shakes its head when it can't be done.
- Goods: arrow-headed strips that slide in one after another, the chosen one further out, with picture, name, price (and how many you have, when selling).
- Under Delibird: name, how many in the Bag, the description. After a trade or a refusal Delibird's words stand there.
- Money at the upper left counts to its new value; a red "-" or green "+" tag drifts under it.
- Amount: all else dims; Black 2's "How many would you like?", arrows, the number, the cost. Then "That will be ... Is that OK?" with Buy / Back.
- Rules are unchanged. One difference in use: the "Purchase complete." box that had to be clicked away is gone.
- Accent is aqua, not Gamma Emerald's green, so that it matches the pause menu.

## Pause menu (new file `Pause.cpp`)

The game behind a near-black sheet with a thin aqua grid, slanting bands and C-Gear hexagons. Clock, place and money on top. Pokemon, Bag
and Save as large hexagons, the party in six places below, Wild battle / Button layout / Quit as slanted strips. Everything slides in one
after another; the chosen entry is filled and framed in aqua.

## Tests and what they showed

All with `convert\test.ps1`, pictures looked at:

- `test.ps1 "Q" -More '-ShopCheck'`: 0 wrong. `-More '-BattleCheck'`: 0 wrong (and sound check 0 wrong).
- Shop: `test.ps1 "W1 R1 A W1.5 P:Buy W1.5 D A U C0 W1.5 B" -Size 1920x1080 -At '435,9,16' -Fast -More '-Set=P498:8'`
  Seen at 960x540, 1920x1080, 3440x1440: buy, sell, too little money, a key item, pocket change, a list long enough to scroll, leaving.
- Menu: `test.ps1 "W1 V:m,0.05,8 M W1" -Size 960x540 -At '427,15,58' -Fast`
  Seen at all three sizes, with and without a party. Pokemon, Bag, Save, Button layout, Quit (answered No) and Wild battle each did their job.

## Not checked, or unsure

- No real controller, no listening, no frame rate measured.
- The shop's "full Bag" line and "Your wallet is full." were not seen on screen (the rules for both are in `-ShopCheck` or unchanged).
- Delibird's sprite has no closed eyes, so there is no happy face on the way out as in the video.
- Gamma Emerald blurs behind the amount chooser; here it only dims.
- The counter is the clerk's words from Black 2's script shops and TM department; whether the DS's own Mart screen uses the same was not proven.
