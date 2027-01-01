"""ROM -> extracted/sound/: music, effects and cries as 32728 Hz stereo WAVs named by the ROM's numbers, and sound.json (loops, sounds of moves).
Run after battle.py: python -X utf8 convert/sound.py ROM. Reads the archive with ChatGPT's notes/chatgpt/sound/sound.py; only makes what is missing."""
import json, os, re, struct, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent; OUT = ROOT / 'extracted' / 'sound'; sys.path.insert(0, str(ROOT / 'notes' / 'chatgpt' / 'sound'))
import sound as S
FORMS = {p['first_form'] + k: i for i, p in enumerate(json.loads((ROOT / 'extracted/data/pokemon.json').read_text('utf8'))) if p and p['name'] and p['first_form'] for k in range(p['form_count'] - 1)}      # shortcut: other forms cry as the first form does
MUSIC = [1008, 1010, 1012, 1013, 1088, 1237, 1128, 1130, 1132, 1133, 1146, 1148, 1149, 1150]        # Professor Juniper's, evolving, Bicycle, Surf, two the opening's scripts ask for, wild, trainer, Gym Leader, rival, low HP, won against a wild one, against a trainer, against a Leader. 0 is the title's stream
archive = None
def start(rom): global archive; archive = S.Archive.from_rom(Path(rom))

def wav_path(job):
    kind, n = job
    return OUT / f'{"cry" if kind == "cry" else ""}{n}.wav'

def cached(job, loops):
    try:
        with wav_path(job).open('rb') as file:
            head = file.read(44); size = file.seek(0, 2) - 44
        if size < 8 or size % 4 or head != struct.pack('<4sI4s4sIHHIIHH4sI', b'RIFF', size + 36, b'WAVE', b'fmt ', 16, 1, 2, S.RATE, 4*S.RATE, 4, 16, b'data', size):
            return False
    except (OSError, struct.error):
        return False
    if job[0] != 'music': return True
    loop = loops.get(str(job[1]))
    return isinstance(loop, list) and len(loop) == 2 and all(type(n) is int for n in loop) and 0 <= loop[0] < loop[1] <= size // 4

def make(job):
    kind, n = job; loop = None
    if kind == 'cry':
        first = FORMS.get(n, n); sample = archive.sample(first if first < 650 else first + 1580, 0); pcm = np.asarray(sample.pcm, float).reshape(-1)*.35     # as loud as the archive's own sequence for them
        at = np.arange(int(len(pcm)*S.RATE/sample.rate))*sample.rate/S.RATE; pcm = np.interp(at, np.arange(len(pcm)), pcm); pcm = np.stack([pcm, pcm], 1)
    elif n == 0:
        stream = S.Stream(archive.file(archive.streams[0])); pcm = np.asarray(stream.decode(), float)*.45; loop = (stream.loop or 0, stream.frames); assert stream.rate == S.RATE and pcm.shape[1] == 2
    else:
        e = archive.sequences[n]; c = archive.commands(e)
        try: pcm, loop, peak = S.render_sequence(archive, e, c)
        except S.SustainedSequence: pcm, loop, peak = S.render_sequence(archive, e, c, 0, 1, 2*S.RATE)
        if kind == 'effect' and len(pcm) > 5*S.RATE: pcm = pcm[:5*S.RATE]*np.linspace(5, 0, 5*S.RATE).clip(0, 1)[:, None]      # shortcut: no more of the ones that go on until stopped (waterfalls, machines); when a place needs one
        if peak > 32766: pcm = pcm*(32766/peak)
    path = wav_path(job); stage = path.with_suffix(f'.{os.getpid()}.new')
    S.write_wav(stage, pcm, S.RATE); stage.replace(path)
    return kind, n, len(pcm), loop and [int(v) for v in loop]

def rain(n):      # the ROM has no rain that goes on; Rain Dance's is even throughout, so its end is faded over its start
    pcm = np.frombuffer((OUT / f'{n}.wav').read_bytes()[44:], '<i2').reshape(-1, 2)*.4; k = S.RATE//2; pcm = pcm[k//8:-k//8]; f = np.sqrt(np.linspace(0, 1, k))[:, None]
    body = pcm[:-k].copy(); body[:k] = body[:k]*f + pcm[-k:]*f[::-1]; S.write_wav(OUT / 'rain.wav', body, S.RATE)

if __name__ == '__main__':
    start(sys.argv[1]); battle = json.loads((ROOT / 'extracted/battle/battle.json').read_text('utf8')); game = json.loads((ROOT / 'extracted/game/scenes.json').read_text('utf8')); scenes = game['scenes']
    assert FORMS[1309] == 194 and FORMS[1323] == 263
    name = {i: e.name or '' for i, e in archive.sequences.items()}; own = {e.number: e.name for e in archive.wave_archives.values()}
    assert name[1104] == 'SEQ_BGM_SW_C_12' and name[1356] == 'SEQ_SE_DECIDE1' and all(own[i + 1580][12:].split('_')[-1] == battle['pokemon'][i]['name'].upper().replace('É', 'E') for i in (710, 713, 716, 719, 723, 733, 739))
    moves = {}      # the first sound of each move. shortcut: one at the start, where the game's animations play several in time; when moves are animated
    for i in sorted(name):
        m = re.match(r'SEQ_SE_W(\d+)_', name[i])
        if m: moves.setdefault(int(m[1]), i)
    music = {0, *MUSIC, *(t for t in game['tunes'] if t in name), *(z['music'] for z in scenes.values()), *(t for z in scenes.values() for t in z.get('tunes', ()))}
    jobs = [('music', n) for n in sorted(music)] + [('effect', n) for n in sorted(i for i in name if name[i].startswith('SEQ_ME_') or i in moves.values() or (name[i].startswith('SEQ_SE_') and not re.match(r'SEQ_SE_W\d', name[i])))] + [('cry', int(i)) for i in (*battle['pictures'], 573, 646)]      # and the one Juniper shows, and the title's
    manifest = OUT / 'sound.json'; OUT.mkdir(exist_ok=True)
    try: known = json.loads(manifest.read_text('utf8'))
    except (FileNotFoundError, ValueError): known = {}
    loops = known.get('loops') if isinstance(known, dict) else None
    if not isinstance(loops, dict): loops = {}
    todo = [j for j in jobs if not cached(j, loops)]
    with ProcessPoolExecutor(6, initializer=start, initargs=(sys.argv[1],)) as pool:
        for kind, n, long, loop in pool.map(make, todo, chunksize=4):
            if kind == 'music': loops[str(n)] = loop or [long - 1, long]      # one that ends stays silent
    assert all(str(n) in loops for n in music), 'a tune without a loop'
    rain(moves[240])
    stage = manifest.with_suffix(f'.{os.getpid()}.new'); stage.write_text(json.dumps(dict(loops=loops, moves=moves)), 'utf8'); stage.replace(manifest)
    print(len(jobs), 'sounds,', len(todo), 'new;', len(music), 'tunes;', len(moves), 'moves')
