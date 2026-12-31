# The new assets ("HD"): everything around the figures is made from scratch

The user's order (31 December 2026): "remaster all assets from scratch ... just like gamma emerald did". How Gamma Emerald looks (pictures/gamma-emerald/): the ORIGINAL pixel sprites
for people and Pokemon, in a world that is newly modelled. So: figures, Pokemon, icons and portraits stay the ROM's own pixels; every ground, cliff, tree, house, prop and room is new.
Its files are never opened or copied; only the way of working is followed. The design is Black 2's own: same building, same colours, same place and size, recognised at once. notes/ART.md still counts (nothing glares, teal to mint trees).

## What "new" means
- **Form**: real thickness. Walls with plinth, corner posts, frames, sills, roof overhang, ridge and gutter; windows set back 6 to 10 cm with frame and glass; doors set back; railings with posts and round bars.
  Every hard edge is bevelled (2 to 5 cm on props, 4 to 8 cm on buildings, 2 segments), smooth shaded with weighted normals. No bare box, no paper-thin plate, no picture of a window on a flat wall.
- **Surface**: painted, clean, stylised (as a good modern HD-2D game or animated film). Large calm shapes with a few hand-made accents. NO pixel grid, NO photo, NO noise, no text or signs that mean nothing, no baked light direction or shadows, no black outlines.
  Colours are measured on the original texture (extracted/textures) and kept within a few steps; darks lean to blue.
- **Size**: 1 tile = 1 metre = 1 Blender unit. A figure is about 1.4 high. Triangles: small prop 300 to 3000, tree 3000 to 8000 (leaf cards count), house 5000 to 25000, piece of land up to 150000.
- **Same place**: a new model has the old one's name, origin, footprint, door place and height (within 0.1 where the player can touch it), because walls, doors and heights of the game stay.

## Files
- `art/textures/NAME.png` 1024x1024, sRGB colour, tileable in both directions, covers 2x2 m unless its line in `art/textures/list.json` says another `metres`. `NAME_h.png` (grey, 16 or 8 bit): height, white is high. Cards with alpha: `NAME.png` RGBA, `cutout: true`.
  list.json: `{"NAME": {"metres": 2, "rough": 0.9, "bump": 0.03, "cutout": false, "season": ["NAME", "NAME", "NAME_autumn", "NAME"]}}`. The importer makes normal, roughness and shade out of the height.
- `art/models/*.py`: Blender scripts (run by `C:/Users/blake/Documents/Blender/blender-5.3.1-windows-x64/blender.exe -b --factory-startup -P script.py -- args`). They use `art/models/kit.py`. Output: `extracted/hd/meshes/OLDNAME.glb` (Y up, the old .glb's axes: x east, y up, z south).
- Material slots in a new model are called `HD_NAME` (texture) or `HD_NAME__RRGGBB` (the texture times this sRGB colour) or `HD_flat__RRGGBB`. Glass `HD_glass`, windows that shine in the evening `HD_window`, water `HD_water`, leaves that move `HD_leaf_...`, grass `HD_grass_...`.
  UVs are in metres divided by the texture's `metres`. Vertex colour (white where nothing else is meant) carries shade in corners: 1 open, down to 0.45 in deep corners.
- `python -X utf8 convert/hd.py NAME...` imports the new models over the old ones (only what changed); `extracted/hd/previews/NAME.png` is a Blender picture next to the old model.
- Scripts and textures go into git (they are our own work); models made from them, and anything out of the ROM, do not.

## How to work (for everyone who makes a part)
1. Look at the old one: `bash convert/blend.sh view pictures/draft/NAME_old.png extracted/meshes/o52_305.glb` (several .glb stand side by side; `--from x,y,z` the way the camera looks from, `--at`, `--size`). Its slots are pictures in extracted/textures/SLOT.png: open the ones that matter, they show what everything is meant to be.
2. Write a script `art/models/NAME.py` that uses `kit.py` (read it: Model.box, prism, lathe, cyl, tube, ball, window, tiles, rail, save). Many models in one script is fine; share what repeats. Add to kit.py only what many need, small, and never change what is there for others.
3. Run it: `bash convert/blend.sh art/models/NAME.py`. Compare new with old in one picture: `bash convert/blend.sh view OUT.png extracted/meshes/X.glb extracted/hd/meshes/X.glb` from the front (`--from .15,-1,.5`) and once from behind or the side; READ the picture and correct what is wrong. In its place: `bash convert/blend.sh view OUT.png --zone 427 --at 12,50 --size 20` (tile x,z of the zone; zones are in extracted/game/scenes.json, `models` says which model stands where).
   The game's camera looks from the south, 40 to 50 degrees down, from about 14 m: the front and the roof matter most, the back is only ever seen for free-standing things. Things must read at that distance: strong shapes first, then details.
4. Doors: the leaf is often its own model (`door` in scenes.json's models) and opens; keep its hinge side, size and place, and leave the opening free (dark inside).
5. Land: `art/models/terrain.py` replaces every material of a map piece by a rule. More rules go into `art/models/land_*.py` (`RULES = [(pattern of the material's name without area number and ending, function(land, slot, faces))]`); it is the way to remake all 330 pieces, so write rules for the kind of thing, not for one piece.
6. Textures: use what is in art/textures/list.json with a tint. A slot name whose texture is not painted yet is allowed when it is on the list in "Textures wanted" below; add wanted ones there (one line: name, what it shows, colours).
7. Work only in your own files, never run git (the lead commits), no Unreal runs unless told. Pictures for yourself go to pictures/draft/ with your own prefix. Slow things (over a minute) in parts and at most three Blender runs at once.
Signs keep their meaning (a Center's sign, the Gym's emblem): model the emblem as shapes. Text on a sign that the old picture only hints at becomes a few quiet lines, never made-up letters.

## Textures wanted
(name: what; colours)
- c12_tile, c12_tile02, c12_tile02_b, c12_tile03, c12_tile04, c12_tile05, c12_tile06, c12_tile06_b, c12_tile07, c12_tile07_b: Aspertia's paving, same pattern and same lie as extracted/textures/t210_C12_tile*_3o.png
- wood: calm painted wood grain, near white, no board joints, tileable, to be tinted (floors, furniture, skirting of all rooms; flat colours until then)
- carpet: soft short pile, near white, very quiet, to be tinted (rugs and carpets of all rooms; flat colours until then)
- marble: quiet veins, near white, to be tinted (halls: map859, map981, map1011; flat colours until then)

## In the game
New models are imported to /Game/Boundless/hd/meshes/NAME; the game takes those first (ModelPath in RemasterGame.cpp) and the ROM's otherwise. extracted/hd/places/NAME.bin lists what stands on a piece of land (drawn as copies: Strew). Seasons: list.json's `season`; snow lies by itself on what looks up in winter; HD_window shines in the evening (MPC_Season).
- cliff_top: rock seen from above, big rounded boulders packed close, calm; brown b48b46, joints 7c5c34 (land_routes.py uses gake_michi with a tint until then: gake_futa, ga_s_futa)
- cliff_sand: like cliff_rock in light sandstone cfaa66 (ga_s01a, iwa01; now sand with a tint)
- leaf_flat: plain white leaf surface, 4 px will do; hd_import.py must give it the moving leaf material (its colour is in the vertex colours: firs, lime trees, hedges, plants in pots)
See-through: `clear__RRGGBB` (water in basins, glass one looks through; the colour's alpha, kit's `sway=`, is how solid: give 1) and `beam__RRGGBB` (cones of light). `lamp__RRGGBB` glows always, `window` only in the evening.
