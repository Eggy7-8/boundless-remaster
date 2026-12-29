"""ROM -> extracted/sound/: music, effects and cries as 32728 Hz stereo WAVs named by the ROM's numbers, and sound.json (loops, sounds of moves).
Run after battle.py: python -X utf8 convert/sound.py ROM. Reads the archive with ChatGPT's notes/chatgpt/sound/sound.py; only makes what is missing."""
import json, re, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent; OUT = ROOT / 'extracted' / 'sound'; sys.path.insert(0, str(ROOT / 'notes' / 'chatgpt' / 'sound'))
import sound as S
FORMS = {p['first_form'] + k: i for i, p in enumerate(json.loads((ROOT / 'extracted/data/pokemon.json').read_text('utf8'))) if p and p['name'] and p['first_form'] for k in range(p['form_count'] - 1)}      # shortcut: other forms cry as the first form does
MUSIC = [1088, 1237, 1128, 1130, 1133, 1146, 1148, 1149]        # two the opening's scripts ask for, wild, trainer, rival, low HP, won against a wild one, against a trainer. 0 is the title's stream
archive = None
def start(rom): global archive; archive = S.Archive.from_rom(Path(rom))

def make(job):
    kind, n = job; loop = None
    if kind == 'cry':
        sample = archive.sample(FORMS.get(n, n) if FORMS.get(n, n) < 650 else n + 1580, 0); pcm = np.asarray(sample.pcm, float).reshape(-1)*.35     # as loud as the archive's own sequence for them
        at = np.arange(int(len(pcm)*S.RATE/sample.rate))*sample.rate/S.RATE; pcm = np.interp(at, np.arange(len(pcm)), pcm); pcm = np.stack([pcm, pcm], 1)
    elif n == 0:
        stream = S.Stream(archive.file(archive.streams[0])); pcm = np.asarray(stream.decode(), float)*.45; loop = (stream.loop or 0, stream.frames); assert stream.rate == S.RATE and pcm.shape[1] == 2
    else:
        e = archive.sequences[n]; c = archive.commands(e)
        try: pcm, loop, peak = S.render_sequence(archive, e, c)
        except S.SustainedSequence: pcm, loop, peak = S.render_sequence(archive, e, c, 0, 1, 2*S.RATE)
        if kind == 'effect' and len(pcm) > 5*S.RATE: pcm = pcm[:5*S.RATE]*np.linspace(5, 0, 5*S.RATE).clip(0, 1)[:, None]      # shortcut: no more of the ones that go on until stopped (waterfalls, machines); when a place needs one
        if peak > 32766: pcm = pcm*(32766/peak)
    S.write_wav(OUT / f'{"cry" if kind == "cry" else ""}{n}.wav', pcm, S.RATE); return kind, n, len(pcm), loop and [int(v) for v in loop]

if __name__ == '__main__':
    start(sys.argv[1]); battle = json.loads((ROOT / 'extracted/battle/battle.json').read_text('utf8')); game = json.loads((ROOT / 'extracted/game/scenes.json').read_text('utf8')); scenes = game['scenes']
    assert FORMS[1309] == 194 and FORMS[1323] == 263
    name = {i: e.name or '' for i, e in archive.sequences.items()}; own = {e.number: e.name for e in archive.wave_archives.values()}
    assert name[1104] == 'SEQ_BGM_SW_C_12' and name[1356] == 'SEQ_SE_DECIDE1' and all(own[i + 1580][12:].split('_')[-1] == battle['pokemon'][i]['name'].upper().replace('É', 'E') for i in (710, 713, 716, 719, 723, 733, 739))
    moves = {}      # the first sound of each move. shortcut: one at the start, where the game's animations play several in time; when moves are animated
    for i in sorted(name):
        m = re.match(r'SEQ_SE_W(\d+)_', name[i])
        if m: moves.setdefault(int(m[1]), i)
    music = {0, *MUSIC, *(t for t in game['tunes'] if t in name), *(z['music'] for z in scenes.values())}
    jobs = [('music', n) for n in sorted(music)] + [('effect', n) for n in sorted(i for i in name if name[i].startswith('SEQ_ME_') or i in moves.values() or (name[i].startswith('SEQ_SE_') and not re.match(r'SEQ_SE_W\d', name[i])))] + [('cry', int(i)) for i in battle['pictures']]
    known = json.loads((OUT / 'sound.json').read_text('utf8')) if (OUT / 'sound.json').exists() else dict(loops={}); OUT.mkdir(exist_ok=True)
    todo = [j for j in jobs if not (OUT / f'{"cry" if j[0] == "cry" else ""}{j[1]}.wav').exists() or (j[0] == 'music' and str(j[1]) not in known['loops'])]; loops = known['loops']      # a tune whose loop was not written down is made again
    with ProcessPoolExecutor(6, initializer=start, initargs=(sys.argv[1],)) as pool:
        for kind, n, long, loop in pool.map(make, todo, chunksize=4):
            if kind == 'music': loops[str(n)] = loop or [long - 1, long]      # one that ends stays silent
    assert all(str(n) in loops for n in music), 'a tune without a loop'
    (OUT / 'sound.json').write_text(json.dumps(dict(loops=loops, moves=moves)), 'utf8'); print(len(jobs), 'sounds,', len(todo), 'new;', len(music), 'tunes;', len(moves), 'moves')
