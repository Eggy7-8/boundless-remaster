"""The trailer: films scenes in the game, cuts them to Black 2's title theme and mixes the sound. Everything goes to extracted/trailer (never into git).
  python -X utf8 convert/trailer.py shoot [names]   films (only what is missing, or the ones named); add  full  for 3440x1440 at 60 pictures a second
  python -X utf8 convert/trailer.py cut             the film, from the draft's pictures; with  full  from the real ones
The camera's words (Film:...) are in Source/Remaster/Film.cpp. M: seconds of the music; the film starts LEAD seconds before it."""
import json, os, re, subprocess, sys, time, uuid
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent; OUT = ROOT / 'extracted' / 'trailer'
FULL = 'full' in sys.argv; W, H, FPS = (3440, 1440, 60) if FULL else (1280, 536, 30); TAKES = ROOT / 'pictures' / ('takes' if FULL else 'draft')
ETHAN = ['-Avatar=Ethan']; TEAM = 'P448:60'      # who walks behind the player
SKY = 'Film:sky,30'

def field(at, view, secs, before='', after='', hour=12, sky=SKY, more=(), team=TEAM, wait=1.5):
    if view.startswith('WITH'): view = view[4:]; before += ' Film:with'
    return dict(at=at, play=f'W2 Film:bare {sky} {before} Film:0.01;{view.split(";")[0]};{view.split(";")[0]} W{wait} @ Film:{secs + .3};{view} {after}', secs=secs, more=[f'-Hour={hour}', f'-Set={team}', *more])
def fight(mine, move, foe, arena, secs, view='', hour=12, lead=0.5, more=(), level=60):
    look = f'Film:{secs + .3};{view}' if view else ''
    return dict(at='446,30,13', play=f'W1 M W1 P:Wild T Film:bare W1 A W0.6 A W{lead} @ {look} W{secs} Q', secs=secs, more=[f'-Hour={hour}', f'-Set=P{mine}:{level},M{move}:0', f'-Wild={foe}', f'-Arena={arena}', *more])
def track(*views): return 'WITH' + ';'.join(views)      # the camera goes with the player: places are measured from them

SHOTS = dict(
    look=field('427,5,6', '5.5,4,11.6,0,13,15,34,25;6.5,-6,12.5,4,7,17,38,20;8,-14,14,8,5,20,40,15', 3.2, sky=''),
    plaza=field('30,17,34', '17,14,3,-6,7,30,36,15;17,14,3,2,7,28,36,15', 1),
    nimbasa=field('62,28,40', '32,30,4,18,8,38,33,15;32,30,4,12,8,36,33,15', 1),
    dawn=field('96,40,40', '50,24,3,24,8,48,34,14;50,22,4,2,6,38,34,14', 4, hour=6.1),
    tower=field('439,16,40', '17,24,7,26,8,36,33,14;17,24,6,14,6,28,33,14', 4, hour=6.8),
    walk=field('445,38,39', track('1,0,1.1,14,9,9,34,40', '1.5,0,1,-8,6,7.5,34,40'), 4, after='R18', hour=6.6),
    run=field('62,26,51', track('1,0,1.2,14,8,9,36,40', '2,0,1.2,-10,6,8,36,40'), 2, after='rR22'),
    ship=dict(at='452,6,6', play='W1 U1 A W2 A W2 A W2 A W3.2 A @ W9 Q', secs=7.6, more=['-Set=40AC:8,F722:0,F723:0,40AE:0', '-Hour=12']),
    street=field('30,4,18', track('1,0,1.3,10,9,9,36,40', '2,0,1.3,-10,7,8.5,36,40'), 2, after='rR22'),
    desert=field('158,18,22', track('1,0,1.2,16,6,9,36,40', '2,0,1.2,-8,5,8,36,40'), 2, after='rR20'),
    bridge=field('253,60,47', track('3,0,1.2,-35,38,17,38,30', '3,0,1.2,-10,30,12,38,30'), 2.4, after='rR26', hour=17.2),
    park=field('64,48,20', '40,10,5,-22,4,34,37,14;52,10,7,8,-1,30,37,14', 2.4, hour=18.2),
    lapse=field('62,28,40', '32,28,5,10,10,44,36,12;32,28,6,-6,7,38,36,12', 3.6, before='Film:hour,16.5,16.5,1', after='Film:hour,16.5,21,3.4'),
    harbour=field('191,33,44', '30,24,3,26,10,44,34,14;30,24,4,6,8,34,34,14', 2.6, hour=16.8),
    driftveil=field('96,40,40', '50,20,3,-26,10,50,34,14;50,18,4,-10,7,42,34,14', 2.6, hour=18.4),
    complex=field('457,16,30', '16,30,4,-28,9,42,34,14;16,28,5,-12,6,34,34,14', 2.6, hour=20.5),
    elesa=dict(at='63,15,6', play='W2 N:15,5 U1 Film:bare @ A G W12 Q', secs=10, more=['-Set=409B:3,4142:1,P445:60', '-Hour=12']),
    catch=dict(at='446,30,13', play='W1 M W1 P:Wild T Film:bare W0.5 @ PreviewThrow:2,3 W12 Q', secs=9.9, more=['-Set=P448:60', '-Wild=130', '-Hour=18.2']),
    appear=dict(at='446,30,13', play='W1 M W1 Film:bare @ P:Wild W8 Q', secs=3.7, more=['-Set=P448:60', '-Wild=130', '-Hour=18.2']),
    evolve=dict(at='446,30,13', play='W2 M W1 R W0.4 A W1.2 R W0.6 A W0.8 A W1 A W1.5 A W0.5 @ W1.2 A W1 A W14 Q', secs=12.4, more=['-Set=P129:19,I50:3,5001:100', '-Hour=12']),
    pair=dict(at='446,30,13', play='W1 M W1 Film:bare @ P:Wild W9 Q', secs=7.9, more=['-Set=P445:60,P59:60', '-Pair', '-Hour=21']),
    badge=dict(at='62,32,40', play='W1 @ X:3 W5 Q', secs=4.2, more=['-Hour=12']),
    frigate=field('552,16,40', '16,28,6,-20,8,40,36,14;16,24,8,-6,4,32,36,14', 3.2, hour=22),
    plasma=field('96,70,47', track('-1.5,0,1.1,-89,10,8,34,20', '-2.5,0,1.3,-84,6,6,34,20'), 3.2, after='L9', hour=22, more=['-Set=40C3:0'], wait=1),
    title=dict(at='', play='W30 Q', secs=9.5, more=['-Save=qteam01', '-Hour=12'], reel=True, slow=2),
    flame=fight(59, 53, 130, 0, 1.8, hour=20.5),
    hydro=fight(503, 56, 376, 7, 1.8),
    thunder=fight(405, 87, 130, 4, 1.8, hour=21),
    quake=fight(445, 89, 248, 9, 1.8),
    beam=fight(149, 63, 248, 0, 1.8, hour=18.4),
    comet=fight(373, 434, 130, 4, 1.8), leaf=fight(497, 437, 503, 0, 1.8), claw=fight(445, 337, 373, 9, 1.8), strike=fight(612, 200, 445, 13, 1.8), blitz=fight(59, 394, 497, 0, 1.8, hour=18.4),
    end=field('427,5,6', '6,4,10.4,-10,3,11,36,25;6,2,11.2,6,1,15,38,20', 3, sky='', hour=18.3),
    **{f'season{n}': field('439,16,40', f'17,26,5,{-11.5 + 6.6*n:.1f},12,40,34,14;17,26,5,{-3.6 + 6.6*n:.1f},12,40,34,14', 1.8, more=[f'-Season={(0, 2, 3)[n]}'], hour=11) for n in range(3)})      # one flight, cut from spring to autumn to winter

def shoot(name):
    s = SHOTS[name]; fps = FPS*s.get('slow', 1); n = int(s['secs']*fps) + 2; folder = TAKES / name; folder.mkdir(parents=True, exist_ok=True); [p.unlink() for p in folder.iterdir()]
    pic = f'{TAKES.name}/{name}/'; play = s['play'].replace('@', f'V:{pic},0,{n}'); play += '' if play.rstrip().endswith('Q') else f' W{s["secs"] + .6} Q'
    a = [f'{os.environ["USERPROFILE"]}/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe', str(ROOT / 'BoundlessRemaster.uproject'), '-game', '-RenderOffscreen', '-windowed', f'-ResX={W}', f'-ResY={H}', '-ForceRes', '-nosplash', '-DisablePython', '-novsync', '-Multiprocess', '-unattended', '-nosound', '-benchmark', f'-fps={fps}', '-Seed=5', '-LogCmds=LogRemasterSound Verbose', f'-Play={play}', f'-abslog={TAKES / (name + ".log")}', *(['-At=' + s['at']] if s['at'] else []), *(ETHAN if not any('Avatar' in m for m in s['more']) else []), *s['more']]
    if not any('-Season=' in m for m in a): a.append('-Season=0')
    if FULL: a.append('-RawFilm')      # packing a PNG of that size takes longer than drawing it
    if s.get('reel'): a.append(f'-Reel={pic},{n}')
    if not any('-Save=' in m for m in a): a.append('-Save=q' + uuid.uuid4().hex[:6])
    began = time.time(); p = subprocess.Popen(a)
    try: p.wait(1500 if FULL else 150); how = ''
    except subprocess.TimeoutExpired: p.kill(); how = ' STOPPED'
    log = (TAKES / (name + '.log')).read_text('utf8', 'replace'); bad = [l for l in log.splitlines() if re.search(r'LogRemaster\w*: Error|script: no|Fatal|Film: 8', l)]
    return f'{name}: {len(list(folder.iterdir()))} of {n} pictures, {time.time() - began:.0f} s{how} {bad[:2] or ""}'

if __name__ == '__main__':
    what = [a for a in sys.argv[1:] if a != 'full']
    if what[0] == 'shoot':
        names = what[1:] or [n for n in SHOTS if not any((TAKES / n).glob('*'))]
        with ThreadPoolExecutor(2 if FULL else 3) as pool:
            for line in pool.map(shoot, names): print(line, flush=True)
    else:
        import trailer_cut; trailer_cut.make(FULL)
