# Field avatars

Open Options and select Avatar. Press left or right to change trainers. The choice is saved in local settings and does not change the name or story in your save.

The converter reads the supplied Boundless game and, when present alongside it, SoulSilver. Run `python convert/avatars.py "path to Boundless.nds"` to refresh only the local avatar images. Restart the game after adding sheets.

## Add an avatar

Put a transparent 768 by 32 PNG in `extracted/avatars`. Its filename without the extension is the display name. Use a short name without dots. The 24 square frames are arranged in one row.

- Walking occupies the first twelve frames, then running uses twelve more.
- Each set contains north, south, west and east in that order.
- Each direction has a resting pose and two alternating steps.

Optional matching sheets share the base filename. Use `.bike.png` for sixteen 32 by 32 frames, `.surf.png` for four 32 by 32 frames and `.fish.png` for twelve 64 by 64 frames. These use the corresponding Black 2 action layouts. Missing action sheets use the default trainer. Red reuses his walking poses when running.

The trainer card and story portraits are separate from the field avatar. Battle throws use the available matching back animation for Rosa and Lyra, with the default animation for other selections.

Keep supplied artwork and generated sheets out of Git.
