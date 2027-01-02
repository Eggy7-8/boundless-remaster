# All converters in their order, then the import (about 8 minutes). Never one alone: aspertia empties textures, ui and game (edges.py fills in the last again), battle empties mons, and the later ones fill them again.
cd "$(dirname "$0")/.."; export PYTHONIOENCODING=utf8
R="C:/Users/blake/Documents/Boundless Deluxe/roms/Boundless Black 2 v1.1.0.nds"
c(){ for f in "$@"; do echo "$f: $(python -X utf8 convert/$f.py "$R" 2>&1 | tail -n 1 | cut -c1-160)"; done; }
c aspertia dragons overpass stones frigate wind data battle; python -X utf8 convert/edges.py | tail -n 1; (python -X utf8 convert/game.py; c sound shop story_shops & c title opening & wait); c balls options pokedex card walk medals eggs call; python -X utf8 convert/boot.py | tail -n 1
powershell -File convert/import.ps1 2>&1 | grep -iE "problem|error" | tail -n 3 | cut -c1-120; echo done
