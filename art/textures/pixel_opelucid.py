"""Opelucid City's surfaces as pixel art, 32 pixels a metre -> art/textures/px/op_*.png. Each is the old picture's pattern drawn anew, so it lies where the old one lay.
  python art/textures/pixel_opelucid.py
op_plate, op_road, op_kerb: Black 2's steel plates, dark road, kerb with a line of light; op_slab, op_cobble, op_coping, op_wall: White 2's old stone; *_ice: the same under frost; op_ice: the sheet of ice, op_snow: the snow on it, op_gym: the Gym's walls, op_gem: the crystals."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixel import HERE, Image, Sheet, math, noise, np, ramp, random
H = lambda *c: np.array([[int(x[i:i+2], 16) for i in (0, 2, 4)] for x in c], float)
def save(name, a, R): Image.fromarray(np.clip(R[a], 0, 255).astype('uint8')).save(f'{HERE}/px/{name}.png')
def plate():
    """Two metres: four plates with a step in their border, between them a groove with a line of light."""
    a = np.full((64, 64), 4); r = random.Random(3)
    for Y in (0, 32):
        for X in (0, 32):      # the groove runs through the picture's middle and along its border
            for y in range(32):
                for x in range(32):
                    u = x if X else 31 - x; v = y if Y else 31 - y; d = min(u, v); k = 0 if d == 0 else 1 if d == 1 else 2 if d == 2 else 6 if d == 3 else 5 if d < 9 else 3 if d == 9 else 4; a[Y + y, X + x] = k
            for _ in range(5): x, y, w = X + r.randrange(4, 24), Y + r.randrange(4, 27), r.choice((2, 3, 5)); q = a[y, x:x + w]; q[q == 4] = 5
    return a
def road():
    """One metre of dark blocks that lock into each other, thin light joints."""
    a = np.full((32, 32), 2); n = noise(32, 8, 5); a[n > .74] = 3
    for P in (((8, 0), (8, 8), (24, 8), (24, 0)),): pass
    line = [(0, 16), (8, 16), (8, 6), (16, 6), (16, 0)], [(16, 6), (24, 6), (24, 16), (32, 16)], [(16, 32), (16, 25), (25, 25), (25, 16)]
    for L in line:
        for (x0, y0), (x1, y1) in zip(L, L[1:]):
            for i in range(max(abs(x1 - x0), abs(y1 - y0)) + 1):
                x, y = x0 + np.sign(x1 - x0)*i, y0 + np.sign(y1 - y0)*i; a[y % 32, x % 32] = 0
                if a[(y + 1) % 32, x % 32] != 0: a[(y + 1) % 32, x % 32] = 4
    return a
def kerb():
    """The plates' border towards the road: one metre, its upper side is the plates'. Seen along the road: step, groove of light, step."""
    a = np.full((32, 32), 4)
    for y, k in ((0, 3), (1, 6), (2, 6), (9, 5), (10, 5), (11, 3), (12, 2), (13, 1), (14, 0), (15, 0), (16, 1), (17, 2), (18, 7), (19, 7)): a[y] = k
    a[3:9] = 4; a[20:] = 8; a[20] = 9; a[4:9, 15:17] = 3; a[3:9, 17] = 5; return a
def slab(seed=7):
    """Two metres of old flags: a big one and small ones round it, moss in the joints."""
    a = np.full((64, 64), 1); r = random.Random(seed)
    for x, y, w, h in ((14, 14, 36, 34), (0, 14, 13, 16), (0, 31, 13, 17), (51, 14, 13, 22), (51, 37, 13, 11), (14, 0, 17, 13), (32, 0, 18, 13), (51, 0, 13, 13), (0, 0, 13, 13), (0, 49, 22, 15), (23, 49, 19, 15), (43, 49, 21, 15)):
        t = r.choice((3, 3, 3, 4)); a[y:y+h, x:x+w] = t; a[y, x:x+w] = t + 1; a[y:y+h, x] = t + 1; a[y+h-1, x:x+w] = 2; a[y:y+h, x+w-1] = 2
        for _ in range(w*h//130): p, q = x + r.randrange(2, w - 3), y + r.randrange(3, h - 2); a[q, p:p + r.choice((1, 2, 3))] = r.choice((2, t + 1))
    for i in range(13): a[40 - i, 20 + i*2//1 if i < 14 else 0] = 2; a[41 - i, 20 + i*2] = 5 if i % 3 else 2      # the crack across the big one
    for _ in range(16):      # moss sits in the corners
        x, y = r.randrange(64), r.randrange(64)
        if a[y, x] != 1: continue
        for p, q in ((0, 0), (1, 0), (0, 1), (-1, 0), (1, 1)): a[(y + q) % 64, (x + p) % 64] = 6 if (p + q) % 2 else 7
    return a
def cobble():
    a = np.full((32, 32), 1); r = random.Random(4); S = [(0, 2), (16, 0), (30, 4), (7, 13), (22, 12), (0, 23), (14, 24), (27, 25)]
    for y in range(32):
        for x in range(32):
            D = sorted((math.hypot((x - p + 16) % 32 - 16, ((y - q + 16) % 32 - 16)*1.1), i) for i, (p, q) in enumerate(S)); e = D[1][0] - D[0][0]
            if e > 1.5: p, q = S[D[0][1]]; dy = (y - q + 16) % 32 - 16; a[y, x] = (4 if D[0][1] % 3 == 0 else 3) + (1 if e < 3.4 and dy < 0 else -1 if e < 3.4 and dy > 0 else 0)
    for x, y in ((11, 7), (26, 19), (4, 30)): a[y, x:x + 3] = 6; a[(y + 1) % 32, x + 1] = 7
    return a
def coping():
    """A metre of cut kerb stone, its upper side towards the flags, moss in the seam."""
    a = np.full((32, 32), 3); a[0:2] = 6; a[2] = 5; a[3:16] = 4; a[16] = 2; a[17:19] = 1; a[19] = 5; a[20:29] = 3; a[29] = 2; a[30:] = 1; a[2:17, 16] = 1; a[3:16, 17] = 5; a[20:29, 0] = 1; a[20:29, 1] = 5; a[2:6, 14:18] = 6; a[6:9, 16] = 7; a[9, 5:9] = 3; a[12, 22:27] = 5; return a
def wall():
    a = np.full((32, 32), 1); r = random.Random(9)
    for y, h, X in ((0, 10, (0, 13, 25)), (10, 11, (6, 19)), (21, 11, (0, 11, 23))):
        for i, x in enumerate(X):
            w = (X[i + 1] if i + 1 < len(X) else X[0] + 32) - x; t = r.choice((2, 3, 3, 4))
            for q in range(h - 1):
                for p in range(w - 1): a[y + q, (x + p) % 32] = t + 1 if q == 0 or p == 0 else t - 1 if q == h - 2 else t
    return a
def ice():
    """Four metres: big plates of clear ice, white cracks that run on, glints slanting the same way."""
    n = 128; a = np.full((n, n), 3); g = noise(n, 32, 3)*.65 + noise(n, 16, 4)*.35; a[g < .40] = 2; a[g > .66] = 4; r = random.Random(12); S = [(r.randrange(n), r.randrange(n)) for _ in range(8)]; noise_ = noise(n, 16, 9)
    for y in range(n):
        for x in range(n):
            D = sorted(math.hypot((x - p + 64) % n - 64, (y - q + 64) % n - 64) for p, q in S); e = D[1] - D[0]
            if e < .9 and noise_[y, x] > .42: a[y, x] = 5
            elif e < 2.0: a[y, x] = min(4, a[y, x] + 1)
    for _ in range(26):
        x, y, l = r.randrange(n), r.randrange(n), r.randrange(4, 13)
        for i in range(l): a[(y - i) % n, (x + i) % n] = 5; a[(y - i + 1) % n, (x + i) % n] = 5 if l > 9 else a[(y - i + 1) % n, (x + i) % n]
    return a
def snow():
    """Two metres of wind-packed snow: soft steps of blue shade, a few glints."""
    a = np.full((64, 64), 2); g = noise(64, 32, 21)*.6 + noise(64, 16, 22)*.4; a[g < .40] = 1; a[g > .58] = 3; a[g < .28] = 0; r = random.Random(5)
    for _ in range(18): a[r.randrange(64), r.randrange(64)] = 4
    return a
def gem():
    """Two metres of crystal: calm, a few slanting planes of light inside, hair cracks."""
    a = np.full((64, 64), 3); r = random.Random(6)
    for x0, w, t in ((4, 9, 4), (17, 3, 4), (36, 13, 2), (54, 4, 4)):
        for y in range(64):
            for i in range(w): a[y, (x0 + i + (63 - y)//2*2) % 64] = t
    for _ in range(7):
        x, y = r.randrange(64), r.randrange(64)
        for i in range(r.randrange(5, 12)): a[y % 64, x % 64] = 5; y -= 1; x += r.choice((0, 1, 1))
    return a
def gym():
    """The Gym's shaft: four by four carved tiles of 2.2 m, worn, in two heights; plain grooves for a pattern."""
    a = np.full((256, 256), 1); r = random.Random(8)
    for j in range(4):
        for i in range(4):
            X, Y = i*64, j*64; t = 4 if (i + j*3) % 4 in (1, 2) else 3; q = np.full((64, 64), t); q[:3] = 0; q[:, :3] = 0; q[3:5, 3:] = t + 2; q[3:, 3:5] = t + 1; q[61:, 3:] = 1; q[3:, 62:] = 1; q[10:12, 10:56] = t - 1; q[54:56, 10:56] = t + 1; q[10:56, 10:12] = t - 1; q[10:56, 54:56] = t + 1
            if (i + j*2) % 4 < 2:      # every second pair of tiles has a stepped diamond cut into it
                for y in range(18, 47, 2):
                    for x in range(18, 47, 2):
                        d = abs(x - 32) + abs(y - 32)
                        if d in (12, 14) or d <= 2: q[y:y + 2, x:x + 2] = t - 2 if y < 32 else t + 1
            for _ in range(3): x, y, n = r.randrange(6, 52), r.randrange(6, 56), r.randrange(4, 9); [q.__setitem__((min(63, y + k//2), x + k), 1) for k in range(n)]
            a[Y:Y + 64, X:X + 64] = q
    return a
def frost(a, R, seed, much=.50):
    """The same under frost: paler and bluer, white where it lies thick (its border in steps of two pixels)."""
    n = len(a); g = noise(n//2, n//8, seed)*.6 + noise(n//2, n//16, seed + 1)*.4; g = np.kron(g, np.ones((2, 2))); C = R[a]; grey = C.mean(-1, keepdims=True); C = (grey*.5 + C*.5)*.50 + np.array([196, 216, 234])*.50; C[g > much] = C[g > much]*.68 + np.array([232, 242, 250])*.32; return C
if __name__ == '__main__':
    K = H('3a9ca6', '1d6a76', '3f7f88', '7fa4a6', '93b6b4', 'a2c4c0', 'b8d6d0', '54646f', '5a6876', '6b7a88')      # light, groove, its side, ... plate; 7-9: the road's rim
    ROAD = H('748494', '56636f', '5f6d7b', '64727f', '586571'); STONE = H('5a5440', '7c7454', 'a4956a', 'b8a878', 'c6b688', 'd4c698', '6f9050', '86a860'); GREY = H('565448', '6e6c5c', '8c8672', '9e9884', 'aca692', 'bcb6a0', '5f8a58', '7aa06c'); WALL = H('3e3a34', '4c473e', '68614f', '777060', '857e6c', '948c78')
    sheets = dict(plate=(plate(), K), road=(road(), ROAD), kerb=(kerb(), K), slab=(slab(), STONE), cobble=(cobble(), GREY), coping=(coping(), GREY), wall=(wall(), WALL))
    for i, (n, (a, R)) in enumerate(sheets.items()): save('op_' + n, a, R); Image.fromarray(np.clip(frost(a, R, 20 + 2*i, .58 if len(a) > 32 else 9), 0, 255).astype('uint8')).save(f'{HERE}/px/op_{n}_ice.png')
    save('op_gym', gym(), H('1c1e24', '2c2e36', '42454f', '5a5d68', '6c707c', '7f8390', '949aa6')); save('op_snow', snow(), H('b0c8e0', 'bfd4e8', 'cddeec', 'd8e6f1', 'e8f2f8')); save('op_ice', ice(), H('5a8cb8', '6c9fc8', '86b6d8', '98c4e0', 'a8d0e8', 'bcdcee', 'dceef6')); save('op_gem', gem(), H('3c78b0', '5494c8', '6caed8', '80c0e4', '94cdea', 'bce2f4', 'dcf0f8'))
    a = plate(); assert (a[0] == 0).any() and (a[31:33, 31:33] == 0).all(), 'the grooves meet in the middle'      # where the old picture's gap was
