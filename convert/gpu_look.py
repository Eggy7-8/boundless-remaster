"""Puts the same place from two runs of gpu_cost.py side by side, at their real pixels, and says how far apart they are.

  python -X utf8 convert/gpu_look.py base other [--at 1200,500 --size 640] PLACE..."""
import argparse, pathlib
import numpy as np
from PIL import Image
D = pathlib.Path(__file__).resolve().parents[1] / 'pictures/draft/gpu'
p = argparse.ArgumentParser(); p.add_argument('runs'); p.add_argument('places', nargs='+'); p.add_argument('--at', default='1400,450'); p.add_argument('--size', default='620,560'); p.add_argument('--big', type=int, default=1)
a = p.parse_args(); x, y = map(int, a.at.split(',')); w, h = map(int, a.size.split(',')); runs = a.runs.split(',')
rows = []
for place in a.places:
    ims = [Image.open(D / f'{r}_{place}.png').convert('RGB') for r in runs]; first = np.asarray(ims[0], float)
    for r, im in zip(runs[1:], ims[1:]): d = np.abs(np.asarray(im, float) - first).mean(2); print(place, r, f'mean difference {d.mean():.2f} of 255, over 16: {100*(d > 16).mean():.1f}%')
    rows.append(np.hstack([np.asarray(im.crop((x, y, x + w, y + h)).resize((w*a.big, h*a.big), 0)) for im in ims]))
Image.fromarray(np.vstack(rows)).save(D / 'look.png')
