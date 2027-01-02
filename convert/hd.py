"""The new assets into the game:  python -X utf8 convert/hd.py [model names]   (all that changed, when none are named)"""
import hashlib, json, msvcrt, os, re, struct, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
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
lock = open(HD / 'importing.lock', 'w')      # one import at a time: they write the same materials; Windows frees it when this one is killed
while True:
    try: msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1); break
    except OSError: time.sleep(2)
def unreal(k, **env):
    """One Unreal without a window; its lines that matter."""
    log = ROOT / f'Saved/Logs/hd{k}.log'
    subprocess.run([os.environ['USERPROFILE'] + '/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe', str(ROOT / 'BoundlessRemaster.uproject'), '-run=pythonscript', f'-script={(ROOT / "convert/hd_import.py").as_posix()}', '-unattended', '-nosplash', '-AllowCommandletRendering', '-Multiprocess', f'-abslog={log}'], stdout=subprocess.DEVNULL, env=os.environ | {n: json.dumps(v) for n, v in env.items()})
    L = [l for l in log.read_text('utf8', 'replace').splitlines() if re.search(r'REMASTER|LogPython: Error|Traceback|error X\d+|Failed to compile', l) and 'Display: LogPython' not in l]
    if not any('REMASTER hd:' in l for l in L): L.append(f'!! hd{k}.log ends without a result: {env.get("HD_WANT", "")}')
    return L
def slots(f):
    d = open(f, 'rb').read(20); d = open(f, 'rb').read(20 + struct.unpack('<I', d[12:16])[0]); return [re.sub(r'\.\d+$', '', m['name']) for m in json.loads(d[20:]).get('materials', [])]
def marks(f): return hashlib.md5(open(f, 'rb').read()).hexdigest()
try:
    kept = HD / 'done'; kept.mkdir(exist_ok=True); all_ = sorted((HD / 'meshes').glob('*.glb')); names = set(sys.argv[1:])      # done/NAME: the mark of the model that is in the game
    want = [f for f in all_ if (not names or f.stem in names) and not ((kept / f.stem).exists() and (kept / f.stem).read_text() == marks(f))]
    used = sorted({s for f in all_ for s in slots(f)}); pics = sorted(ROOT.glob('art/textures/**/*.png')); look = hashlib.md5((marks(ROOT / 'art/textures/list.json') + marks(ROOT / 'convert/hd_import.py') + ''.join(f'{p.name}{p.stat().st_mtime_ns}' for p in pics)).encode()).hexdigest(); seen = HD / 'looks.json'
    had = json.loads(seen.read_text()) if seen.exists() else {}; new = used if had.get('look') != look else [k for k in used if k not in had['slots']]; out = []      # only the materials that are new, unless a texture or a rule changed
    if new:
        out += unreal('_looks', HD_SLOTS=new)
        if not any(l.startswith('!!') for l in out): seen.write_text(json.dumps(dict(look=look, slots=used)))
    print(f'{len(want)} models to import, looks after {time.time() - began:.0f} s', flush=True); part = [w.stem for w in want]; size = 30
    with ThreadPoolExecutor(3) as pool:
        for L in pool.map(lambda i: unreal(i//size, HD_WANT=part[i:i+size]), range(0, len(part), size)): out += L; print('\n'.join(l[:400] for l in L), flush=True)
    print('\n'.join(l[:400] for l in out if '!!' in l or 'rror' in l) or 'no errors')
finally: lock.close()
print(f'{time.time() - began:.0f} s'); sys.exit(any('!!' in l for l in out))
