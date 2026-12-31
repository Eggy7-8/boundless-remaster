"""The new assets into the game:  python -X utf8 convert/hd.py [model names]   (all that changed, when none are named)"""
import json, os, re, subprocess, sys, time
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parent.parent; HD = ROOT / 'extracted/hd'; (HD / 'tex').mkdir(parents=True, exist_ok=True); began = time.time()
def normal(name, s):
    """Height picture -> the way the surface faces (green: down, as Unreal wants it)."""
    a, b = ROOT / f'art/textures/{name}_h.png', HD / f'tex/{name}_n.png'
    if not a.exists() or (b.exists() and b.stat().st_mtime > max(a.stat().st_mtime, (ROOT / 'art/textures/list.json').stat().st_mtime)): return
    h = np.asarray(Image.open(a).convert('F')); h = h/max(1, h.max())*s.get('bump', .03); px = s.get('metres', 2)/h.shape[1]; roll = lambda k, x: np.roll(h, k, x)
    dx = (roll(-1, 1) - roll(1, 1))/(2*px); dy = (roll(-1, 0) - roll(1, 0))/(2*px); n = np.dstack([-dx, -dy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True); Image.fromarray(((n*.5 + .5)*255).round().astype('uint8')).save(b)
for n, s in json.load(open(ROOT / 'art/textures/list.json', encoding='utf8')).items():
    if s.get('bump'): normal(n, s)
lock = HD / 'importing'      # one import at a time: they write the same materials
while True:
    try: lock.mkdir(); break
    except FileExistsError:
        if time.time() - lock.stat().st_mtime > 2400: lock.rmdir()
        time.sleep(2)
os.environ['HD_WANT'] = json.dumps(sys.argv[1:]); log = ROOT / 'Saved/Logs/hd.log'
try: subprocess.run([os.environ['USERPROFILE'] + '/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe', str(ROOT / 'BoundlessRemaster.uproject'), '-run=pythonscript', f'-script={(ROOT / "convert/hd_import.py").as_posix()}', '-unattended', '-nosplash', '-AllowCommandletRendering', '-Multiprocess', f'-abslog={log}'], stdout=subprocess.DEVNULL)
finally: lock.rmdir()
L = [l for l in log.read_text('utf8', 'replace').splitlines() if re.search(r'REMASTER|LogPython: Error|Traceback|MaterialEditor.*Error|error X\d+|Failed to compile', l)]; print('\n'.join(l[:400] for l in L[:40])); print(f'{time.time() - began:.0f} s'); sys.exit(not any('REMASTER hd:' in l for l in L))
