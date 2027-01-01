"""What each part of the picture costs the graphics card, in milliseconds, in six places.

  python -X utf8 convert/gpu_cost.py NAME [--size 3440x1440] [--only 457,battle] [r.Some.CVar=1 ...]

Settings given are tried for this run only. Results stay in Saved/GpuCost/NAME.json and are printed beside an earlier run's with --than NAME.
The pictures of each place go to pictures/draft/gpu/NAME_*.png, to compare the look."""
import argparse, csv, json, pathlib, statistics, subprocess, threading, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
ENGINE = pathlib.Path.home() / 'Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe'
PLACES = {'457': '457,32,40', '446': '446,33,31', '427': '427,16,36', '28': '28,20,40', '435': '435,7,12'}

p = argparse.ArgumentParser(); p.add_argument('name'); p.add_argument('--size', default='3440x1440'); p.add_argument('--only', default=''); p.add_argument('--than'); p.add_argument('--rows', type=int, default=14); p.add_argument('--args', default=''); p.add_argument('cvars', nargs='*')
a = p.parse_args()
want = a.only.split(',') if a.only else [*PLACES, 'battle']
out = ROOT / 'Saved/GpuCost'; out.mkdir(parents=True, exist_ok=True); (ROOT / 'pictures/draft/gpu').mkdir(parents=True, exist_ok=True)
folder = ROOT / 'Saved/Profiling/CSV'; before = set(folder.glob('*.csv')) if folder.exists() else set()
measure = lambda n: f'F:x #:csvprofile~start W2 F:{n} #:csvprofile~stop W1 S:draft/gpu/{a.name}_{n} W0.3'
play = ' '.join(f'Z:{PLACES[n]} W3 {measure(n)}' for n in want if n != 'battle')
if 'battle' in want: play += f' Z:427,16,36 W3 M P:Wild T W3 {measure("battle")}'
w, h = a.size.split('x'); log = out / f'{a.name}.log'
cmd = [str(ENGINE), str(ROOT / 'BoundlessRemaster.uproject'), '-game', '-RenderOffscreen', '-windowed', f'-ResX={w}', f'-ResY={h}', '-ForceRes', '-nosplash', '-DisablePython', '-AsyncLoadingThread', '-AsyncPostLoad', '-novsync', '-Multiprocess', '-unattended', '-nosound', '-Save=qgpu', '-Seed=5', '-Hour=12', '-Season=1', '-Avatar=Ethan', '-Set=P498:20', '-At=427,16,36', f'-Play=W3 {play} Q', f'-abslog={log}', '-dpcvars=' + ','.join(['r.GPUCsvStatsEnabled=1', 't.MaxFPS=0', *a.cvars]), *a.args.split()]
subprocess.run(cmd, timeout=240)
files = sorted((f for f in folder.glob('*.csv') if f not in before), key=lambda f: f.stat().st_mtime)
assert len(files) == len(want), f'{len(files)} measurements instead of {len(want)}, see {log}'
result = {}
for n, f in zip(want, files):
    with f.open(encoding='utf-8', errors='replace', newline='') as h: rows = list(csv.reader(h))
    head = rows[0]; body = [r for r in rows[1:] if len(r) >= len(head) - 2 and r[0] != head[0] and not r[0].startswith('[')][5:]
    cost = {}
    for i, c in enumerate(head):
        if c.startswith('GPU/') or c in ('FrameTime', 'GPUTime', 'GameThreadTime', 'RenderThreadTime', 'RHIThreadTime') or c == 'RHI/DrawCalls' or c.endswith('PrimitivesDrawn'):
            try: cost[c] = round(statistics.median(float(r[i] or 0) for r in body), 3)
            except (ValueError, IndexError): pass
    result[n] = cost; f.unlink()
(out / f'{a.name}.json').write_text(json.dumps(result, indent=1))
old = json.loads((out / f'{a.than}.json').read_text()) if a.than else {}
for n, cost in result.items():
    was = old.get(n, {}); show = lambda c: f'{cost[c]:.2f}' + (f' (was {was[c]:.2f})' if c in was else '')
    print(f'\n{n}: ' + ', '.join(f'{c} {show(c)}' for c in cost if not c.startswith('GPU/')))
    for c in sorted((c for c in cost if c.startswith('GPU/')), key=lambda c: -cost[c])[:a.rows]: print(f'   {c[4:]:42} {show(c)}')
