"""extracted/ui/items.png -> extracted/balls/ball<item>.png: each kind of Ball as it is thrown, and extracted/game/balls.json: its two colours.
Run after shop.py: python -X utf8 convert/balls.py. Five pictures of 32 by 32 side by side, the Ball's 18 in the middle: shut, ajar, open, its button lit, gone dark."""
import colorsys, json
from pathlib import Path
import numpy as np
from PIL import Image
OUT = Path(__file__).resolve().parent.parent / 'extracted'; BALLS = [*range(1, 17), *range(492, 501), 576]; N = 32
LIGHT = np.array([[255, 255, 255, 255], [214, 255, 252, 255], [120, 226, 220, 255]], np.uint8)

def halves(ball):      # the upper one ends with the black band, which hangs down towards the button
    y, x = np.mgrid[:N, :N]; above = y <= 18 - np.abs(x - 13) // 4; up, low = ball.copy(), ball.copy(); up[~above] = 0; low[above] = 0
    return up, low, above

def lifted(ball, by, lean):      # the upper half goes up and back; light shows between
    up, low, above = halves(ball); out = low.copy(); xs = np.where(ball[..., 3].any(0))[0]
    for x in xs[1:-1]:
        edge = int(np.where(above[:, x])[0].max()); rise = by + (x - 16) * lean // 9
        for k, y in enumerate(range(edge, edge - rise - 2, -1)): out[y, x] = LIGHT[min(k // 2, 2)] if by > 3 else LIGHT[k % 2]
    for x in xs:
        rise = by + (x - 16) * lean // 9; col = np.roll(up[:, x], -rise, 0); out[:, x][col[:, 3] > 0] = col[col[:, 3] > 0]
    return out

def colours(ball):      # the two that say most which Ball it is: bright, strong and much of it
    seen = {}
    for r, g, b, a in ball.reshape(-1, 4):
        if a: h, s, v = colorsys.rgb_to_hsv(r/255, g/255, b/255); k = (round(h*12) % 12 if s > .3 else -1 if v > .75 else -2); seen.setdefault(k, []).append((s*v + (.12 if k == -1 else 0), (int(r), int(g), int(b))))
    best = sorted(seen.values(), key=lambda c: -sum(v for v, _ in c)); best += best
    return ['%02X%02X%02X' % max(c)[1] for c in best[:2]]

if __name__ == '__main__':
    items = np.asarray(Image.open(OUT / 'ui/items.png').convert('RGBA')); (OUT / 'balls').mkdir(exist_ok=True); inks = {}
    for i in BALLS:
        ball = np.zeros((N, N, 4), np.uint8); ball[4:28, 4:28] = items[i // 32 * N:, i % 32 * N:][:24, :24]
        lit = ball.copy(); lit[18:21, 12:15] = [[255, 74, 60, 255]]; lit[19, 13] = 255; dark = ball.copy(); dark[..., :3] = dark[..., :3] * .42
        Image.fromarray(np.concatenate([ball, lifted(ball, 2, 1), lifted(ball, 6, 3), lit, dark], 1)).save(OUT / 'balls' / f'ball{i}.png'); inks[str(i)] = colours(ball)
    (OUT / 'game/balls.json').write_text(json.dumps(inks)); print(len(inks), 'Balls', inks)
