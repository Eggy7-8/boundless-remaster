# What is a fixed number of this game, for Games.cpp: extracted/game/game.json. Zone, tile. Port: where travellers arrive, on Castelia's pier without a story of its own; the clerk, person number desk, stands one tile north of it
import json, os
at = os.path.join(os.path.dirname(__file__), '../extracted/game/')
info = {'start': [428, 13, 5], 'begin': 17, 'rest': [428, 13, 5], 'port': [39, 13, 9], 'desk': 252, 'rival': 'Hugh'}
scenes = json.load(open(at + 'scenes.json', encoding='utf8'))['scenes']
for what in ('start', 'rest', 'port'):
    zone, x, z = info[what]; assert scenes[str(zone)]['blocked'][z][x] != '#', what
json.dump(info, open(at + 'game.json', 'w')); print('game.json', info)
