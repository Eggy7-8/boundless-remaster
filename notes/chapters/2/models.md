# Chapter 2: the models, for everyone who makes a part

Read `notes/HD.md` first: it is the law (pixel-art surfaces, sharp simple forms, nothing that looks "AI", same place and size as the old piece). Look at `art/models/mistralton.py`, `land_mistralton.py`, `celestial.py`, `land_charge.py` (chapter 1) as patterns, and REUSE: many props of the new areas (o16_21, o17_54 ...) are the same thing as one that is made already under another set's number (o9_21 ...). Compare the old .glb's first; then one line per copy is enough.

- Old pieces: `extracted/meshes/NAME.glb`, their pictures `extracted/textures/`. Where each stands: `extracted/game/scenes.json`, `models` of a zone.
- What is missing in a zone: meshes named there that have no `extracted/hd/meshes/NAME.glb` yet.
- New files of your own: `art/models/<area>.py` and `art/models/land_<area>.py` (rules, hooked into terrain.py with one line). `terrain.py`, `kit.py`, `pixel.py`, `list.json` are shared: small additions only, re-read the file just before you edit, never reformat.
- A land piece shared with another helper's area belongs to whoever has it on the list in their task.
- Blender: at most ONE run at a time for you (others work too). Import into the game ONLY with `bash /c/Users/blake/AppData/Local/Temp/rm/hd.sh NAME NAME ...` (it takes locks and may wait some minutes; never call hd.py yourself, never remove locks, never build C++, no git).
- Pictures in the game: `HOUR=12 SEASON=0 bash /c/Users/blake/AppData/Local/Temp/rm/shot.sh NAME ZONE,x,z` -> `pictures/draft/NAME.png` and .log (tile as in scenes.json). The new zones can be entered only after the lead's big import; until then judge in Blender (`bash convert/blend.sh view ... --zone Z --at x,z --size 20`). Look at every picture yourself, also winter (SEASON=3) for what stands outdoors and night (HOUR=22) where there are lamps and windows.
- "Failed to compile Material" in a log or grey surfaces: tell the lead, don't change hd_import.py or unreal_import.py.
- Leave alone: `play/` (the player's copy), `saves/`, `Source/`, `convert/`.
- Rooms: high walls that shut the light out, and roofs, as in chapter 1. What moves or opens (doors, furniture of the Strange House, heads of the Gym) keeps its own name, origin and axis.
- Report at the end (at most 25 lines): what is new, the pictures to look at, what is not done or not checked.
