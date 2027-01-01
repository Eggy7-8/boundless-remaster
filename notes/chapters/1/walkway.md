# Route 7's raised walkway (zone 337)

Read from overlay 36 of the ROM (`thumb.py ROM 36 219bd54 219bf80`); in the remaster: `Balance` in `Stones.cpp`, tiles from `convert/stones.py`.

- **Tiles**: the low half of a tile is 190 (`0xBE`, a narrow beam) or 191 (`0xBF`, its corners and ends). They lie on the second floor of the pieces, 2 tiles above the grass; `over.json` has them already.
- **Standing still** on a 190 tile: a counter goes up by one in every picture without a direction (`219be90`). At **60** (2 seconds) the player falls. A step, or leaving the beam, sets it to 0. Nothing happens on 191. The player's looks change to a balancing one (form 7).
- **Which way** (`219cc58`): first the way one looks, then east, west, north, south; the first tile that is no beam and not blocked.
- **The fall**: a hop of one tile (movement 52 + way), then down by half a tile a picture (`219c580`) to the grass. Nobody is hurt and nothing is lost.
- **Walking sideways** off the beam: down at once, the same fall (`219be18`).
- The counter is kept through a battle or a script (`219cd60` with 1, flag at +22).

Not read: whether one may run or ride on it. Not made: the balancing looks; the counter starts again after a battle.
