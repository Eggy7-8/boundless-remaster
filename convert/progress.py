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
<text x="400" y="40" fill="#fff" font-family="Consolas,monospace" font-size="22" font-weight="bold" text-anchor="middle">{total:.0f}% OF BLACK 2</text></svg>
''', 'utf8', newline='\n')
lists = lambda k, what: f'**{what}**\n\n' + '\n'.join([f'- [x] {t}' for t in P[k]['done']] + [f'- [ ] {t}' for t in P[k]['todo']]) + '\n'
both = lambda name, alt: f'<picture><source media="(prefers-color-scheme: light)" srcset="art/readme/{name}-light.svg"><img src="art/readme/{name}-dark.svg" alt="{alt}" width="100%"></picture>'
shot = lambda name, says: f'<td width="50%"><img src="art/readme/{name}.jpg" alt="{says}" width="100%"><br><sub>{says}</sub></td>'
done = len(P['story']['done'])
(HERE / 'README.md').write_text(f'''{both('hero', 'Boundless Remaster: every Pokemon region, one world, rebuilt by hand in HD-2D')}

**Boundless Remaster** rebuilds *Pokémon Boundless Black 2* from the ground up as an HD-2D game: pixel-art characters in a real 3D world with low sun, long shadows, weather and water. Unova comes first. The goal is every main region in this one style, in one save.

![{total:.0f}% of Black 2 done](notes/progress.svg)

{both('journey', 'Choose a region, choose a version, finish its story, become Champion, travel on')}

## The world

<table>
<tr>{shot('ranch', 'Floccesy Ranch, spring')}{shot('nimbasa', 'Nimbasa City, after dark')}</tr>
<tr>{shot('castelia', 'Castelia City, late sun')}{shot('aspertia', 'Aspertia City, autumn morning')}</tr>
<tr>{shot('harbor', 'Virbank Complex, winter')}{shot('lacunosa', 'Route 19 and its woods')}</tr>
</table>

Everything above runs in the engine. The models and textures are this project's own, made in Blender by the scripts in `art/`. Day, night and the four seasons follow your PC's clock.

## What makes it different

| | |
|---|---|
| **The real story** | The original's scripts run command by command, so scenes, choices and events play out as they should. |
| **Battles rebuilt** | Rules written anew and checked against the original: {C['moves'][0]} of {C['moves'][1]} moves and {C['abilities'][0]} of {C['abilities'][1]} Abilities so far. |
| **Your version matters** | Black and White differ in story, wild Pokémon and the look of every menu. A man swaps your game to the other one after the story. *Black 2 and White 2 work.* |
| **First game, then sequel** | Unova begins with Black or White. Finishing it opens Black 2 or White 2, where your old team can join you later. *Planned.* |
| **Travel by boat or plane** | Every region starts fresh. Become its Champion for global access, and your teams and items travel with you. Every Pokémon lives in every region, but Legendaries only at home. *Planned.* |
| **Modern comforts** | DexNav, habitat list with real chances, quick save, quick run, level caps, Mints, full controller support. |
| **Made to run** | Drawn for ultrawide and 4K, with a frame limit and no wasted work for the graphics card. |

## How far it is

Playable now: from a new game in Aspertia City to the **{['first','second','third','fourth','fifth','sixth','seventh','eighth'][done-1] if done < 9 else 'eighth'} badge**. The percentages are of the whole of Black 2, to the end of what follows the League.

| Part | Weight | Done | |
|---|---:|---:|---|
''' + '\n'.join(f'| {r[0]} | {r[1]}% | `{bar(share(r))}` {100*share(r):.0f}% | {", ".join(f"{a} of {b}" for a, b in r[2])} {r[3]} |' for r in ROWS) + f'''

<details><summary><b>Everything behind the bars</b></summary>

{lists('story', 'Story')}
{lists('systems', 'Menus and systems')}
{lists('look', 'Look and scenes')}
</details>

## The road

- [x] Unova's Black 2, to the fifth badge
- [x] White 2 with its own theme, and the man who swaps the two
- [ ] Black 2 and White 2 to the League
- [ ] Black and White, which then come first
- [ ] After the League, with every Unova Legendary
- [ ] Travel, and Johto
- [ ] Kanto, Sinnoh, Hoenn with the Delta Episode
- [ ] Kalos, Alola, Galar, Paldea, Orre

The whole plan, with sizes and order: [notes/PLAN.md](notes/PLAN.md)

## Inside

```mermaid
flowchart LR
  ROM["Your own ROM"] --> C["convert/<br>Python"] --> X["extracted/<br>only on your PC"]
  ART["art/<br>Blender scripts"] --> U
  X --> U["Unreal Engine 5.9"]
  SRC["Source/<br>C++"] --> U --> G(["The game"])
```

| Folder | |
|---|---|
| `Source/` | The game: field, story, battles, menus, sound |
| `convert/` | Turns your ROM into maps, texts and sounds, and measures and tests the game |
| `art/` | Models, textures and logo, made for this project |
| `notes/` | [Where it stands](notes/STATUS.md), [the plan](notes/PLAN.md), [how to build it](notes/HOW-TO.md), [what to fix](notes/FEEDBACK.md) |

Nothing taken out of a ROM is in this repository: no maps, pictures, music or texts. It doesn't run without a ROM of your own.

<sub>A private, free fan project. Not made or approved by Nintendo, Creatures or GAME FREAK. Pokémon and its names belong to them.</sub>
''', 'utf8', newline='\n')
print(f'{total:.1f}%')
