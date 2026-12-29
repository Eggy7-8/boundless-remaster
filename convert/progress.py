"""Writes README.md and notes/progress.svg: how much of the whole game is remade. Run by the pre-commit hook; tick things off in notes/progress.json.

What can be counted is counted in extracted/ (kept in progress.json, for a copy without it): zones, moves, abilities, Pokemon pictures."""
import json
from pathlib import Path

HERE = Path(__file__).parent.parent; FILE = HERE / 'notes' / 'progress.json'; X = HERE / 'extracted'
P = json.loads(FILE.read_text('utf8')); load = lambda f: json.loads((X / f).read_text('utf8'))
if (X / 'battle' / 'coverage.json').exists():
    c = load('battle/coverage.json'); n = lambda kind: [sum(v['status'] == 'right' for v in c[kind]), sum(not v['unused'] for v in c[kind])]
    # 880: the zones that differ from each other; the ROM's list has 1268 rows, most of the rest empty copies
    P['counts'] = dict(P.get('counts', {}), zones=[len(load('game/scenes.json')['scenes']), 880], pokemon=[len(load('battle/battle.json')['pictures']), 1372], moves=n('moves'), abilities=n('abilities'))
    FILE.write_text(json.dumps(P, indent=1), 'utf8', newline='\n')
C = P['counts']; part = lambda a, b: a/b; ticked = lambda k: (len(P[k]['done']), len(P[k]['done']) + len(P[k]['todo']))
ROWS = [('Story', 25, [ticked('story')], 'parts of the story'), ('Places', 25, [C['zones']], 'zones'), ('Battle rules', 15, [C['moves'], C['abilities']], 'moves and abilities'),
        ('Pokemon', 10, [C['pokemon']], 'with their moving pictures'), ('Menus and systems', 15, [ticked('systems')], 'systems'), ('Look and scenes', 10, [ticked('look')], 'scenes and effects')]
share = lambda r: sum(part(*x) for x in r[2])/len(r[2]); total = sum(r[1]*share(r) for r in ROWS)
assert sum(r[1] for r in ROWS) == 100 and 0 <= total <= 100
bar = lambda s, n=20: '█'*round(s*n) + '░'*(n - round(s*n))
(HERE / 'notes' / 'progress.svg').write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" width="800" height="64" role="img" aria-label="{total:.0f}% done">
<path d="M14 2H798L786 62H2Z" fill="#101216" stroke="#3fd8e0" stroke-width="2"/>
<path d="M22 10H{22 + 7.6*total + 4:.0f}L{14 + 7.6*total:.0f} 54H13Z" fill="#1fb6c4"/>
<text x="400" y="40" fill="#fff" font-family="Consolas,monospace" font-size="22" font-weight="bold" text-anchor="middle">{total:.0f}% OF THE WHOLE GAME</text></svg>
''', 'utf8', newline='\n')
lists = lambda k, what: f'**{what}**\n\n' + '\n'.join([f'- [x] {t}' for t in P[k]['done']] + [f'- [ ] {t}' for t in P[k]['todo']]) + '\n'
(HERE / 'README.md').write_text(f'''<img src="art/logo/banner.svg" alt="Boundless Deluxe" width="100%">

# Boundless Remaster

An HD-2D remaster of Pokemon Boundless Black 2 in Unreal Engine 5.9. Private hobby project, in work.

![{total:.0f}% done](notes/progress.svg)

100% is the full game, from the first scene to what comes after the League.

| Part | Weight | Done | |
|---|---:|---:|---|
''' + '\n'.join(f'| {r[0]} | {r[1]}% | `{bar(share(r))}` {100*share(r):.0f}% | {", ".join(f"{a} of {b}" for a, b in r[2])} {r[3]} |' for r in ROWS) + f'''

Now playable: from a new game in Aspertia City to the first badge and Route 20.

<details><summary>The lists behind the bar</summary>

{lists('story', 'Story')}
{lists('systems', 'Menus and systems')}
{lists('look', 'Look and scenes')}
</details>

## What is in here

- `Source/`: the game, in C++.
- `convert/`: Python scripts that make every map, picture, text and sound from your own ROM.
- `art/`: the logo.
- `notes/`: where it stands (`STATUS.md`), the plan (`PLAN.md`), how to build and run it (`HOW-TO.md`), what to fix next (`FEEDBACK.md`).

Nothing taken out of the ROM is in here: no maps, pictures, music or texts. The scripts make them on your own computer, so the game does not run from this repository alone.
''', 'utf8', newline='\n')
print(f'{total:.1f}%')
