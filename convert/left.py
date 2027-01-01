"""Read-only: what of Black 2 is not in the remaster yet, by chapter (notes/PLAN.md). Zones, map pieces not remade, script commands, people.

    python -X utf8 convert/left.py ROM

Zones from 615 on are Boundless's own additions and are not counted here."""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True; ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / 'notes/black-white/data'))
from probe import Game, commands
from nds import pages, text
CHAPTERS = {'sixth badge': ['Chargestone Cave', 'Mistralton City', 'Route 7', 'Celestial Tower'],
    'seventh badge': ['Lentimas Town', 'Strange House', 'Reversal Mountain', 'Undella Town', 'Undella Bay', 'Undella Gate', 'Route 13', 'Lacunosa Town', 'Route 12', 'Village Bridge', 'Route 11', 'Opelucid City', 'Opelucid Gate'],
    'eighth badge': ['Marine Tube', 'Humilau City', 'Route 21'], 'Plasma finale': ['Seaside Cave', 'Plasma Frigate', 'Route 22', 'Giant Chasm'], 'League': ['Route 23', 'Victory Road', 'Pokémon League']}
g = Game(sys.argv[1]); names = [' '.join(' '.join(pages(v)).split()) for v in text(g.rom.narc('a/0/0/2')[109])]
done = {int(z) for z in json.loads((ROOT / 'extracted/game/scenes.json').read_text('utf8'))['scenes']}; remade = {p.stem for p in (ROOT / 'extracted/hd/meshes').iterdir()}
left = [z for z in range(615) if z not in done]; of = lambda z: names[g.zones[z*48 + 26]]
known = {n for c in CHAPTERS.values() for n in c}; assert known <= set(names), known - set(names)
def count(zs):
    ps = {p for z in zs for p in g.pieces(z) if not any(s == f'map{p}' or s.startswith(f'map{p}_') for s in remade)}
    return len(zs), len(ps), sum(len(commands(g.scripts[f])[1]) for f in {g.zone(z)[3] for z in zs} if f < len(g.scripts)), sum(g.counts(z)[1] for z in zs)
story = lambda z: of(z) in known and not (214 <= z <= 228 or 289 <= z <= 316)   # the old Victory Road and the Entralink's copies
print('chapter | zones | pieces to make | commands | people')
for c, n in CHAPTERS.items(): print(c, *count([z for z in left if of(z) in n and story(z)]), sep=' | ')
print('to the credits', *count([z for z in left if story(z)]), sep=' | ')
print('later, places Black/White has too', *count([z for z in left if not story(z) and z < 427]), sep=' | ')
print('later, only in Black 2', *count([z for z in left if not story(z) and z >= 427]), sep=' | ')
