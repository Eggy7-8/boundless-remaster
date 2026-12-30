"""Build a disposable 2x field texture cache. Never modify the source artwork."""
from pathlib import Path
import json
import re
import numpy as np
from PIL import Image

def enlarge(image, wrap):
    # Scale2x with per-axis sampler addressing. Work on complete RGBA pixels so
    # cutout edges stay sharp and a transparent texel cannot smear across a seam.
    src = np.asarray(image.convert("RGBA")).copy()
    src[src[:,:,3] == 0] = 0
    c = src.view(np.uint32)[:,:,0]
    def neighbor(axis, shift):
        n = np.roll(c, shift, axis=axis)
        if wrap[1-axis] != "wrap":
            i = 0 if shift > 0 else -1
            if axis: n[:,i] = c[:,i]
            else: n[i] = c[i]
        return n
    n, s = neighbor(0,1), neighbor(0,-1)
    w, e = neighbor(1,1), neighbor(1,-1)
    corner = (n != s) & (w != e)
    out = np.empty((2*c.shape[0], 2*c.shape[1]), dtype=np.uint32)
    for y, row in enumerate((n,s)):
        for x, col in enumerate((w,e)):
            out[y::2,x::2] = np.where(corner & (row == col), row, c)
    return Image.fromarray(out.view(np.uint8).reshape(*out.shape,4))

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1] / "extracted"
    dest = root / "field2x"
    dest.mkdir(exist_ok=True)
    count = 0
    for name, mat in json.loads((root / "materials.json").read_text()).items():
        if not re.match(r"^[to][0-9]+_",name): continue
        src = root / "textures" / (name+".png")
        if not src.exists(): continue
        with Image.open(src) as im:
            if max(im.size) > 512: continue
            enlarge(im,mat["wrap"]).save(dest / src.name)
            count += 1
    print("Field textures prepared",count)
