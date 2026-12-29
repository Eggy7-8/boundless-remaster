"""Three battle stages matching clearing.py: street (427, 439), ranch (444, 445), gym (436, 489). Called by battle.py."""
import json, math, random, struct
from pathlib import Path
from PIL import Image
from nitro import glb
import clearing
from clearing_art import draw as draw_clearing

SPOTS = clearing.SPOTS
PIXEL = clearing.PIXEL
TREE = clearing.TREE


def _tex_size(out, key):
    return Image.open(out / 'textures' / (key + '.png')).size


def _read_glb_parts(path):
    d = path.read_bytes()
    jlen = struct.unpack_from('<I', d, 12)[0]
    j = json.loads(d[20:20 + jlen])
    buf = d[20 + jlen + 8:]

    def acc(idx):
        a = j['accessors'][idx]
        bv = j['bufferViews'][a['bufferView']]
        off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        fmt = {'VEC3': '3f', 'VEC2': '2f', 'VEC4': '4B', 'SCALAR': 'I'}[a['type']]
        sz = struct.calcsize('<' + fmt)
        return [struct.unpack_from('<' + fmt, buf, off + i * sz) for i in range(a['count'])]

    out = []
    min_y = 1e9
    for prim in j['meshes'][0]['primitives']:
        mat = j['materials'][prim['material']]['name']
        pos = acc(prim['attributes']['POSITION'])
        uv = acc(prim['attributes']['TEXCOORD_0'])
        col = acc(prim['attributes']['COLOR_0'])
        idx = [x[0] for x in acc(prim['indices'])]
        if pos:
            min_y = min(min_y, min(p[1] for p in pos))
        tris = [[(pos[idx[k]], uv[idx[k]], col[idx[k]][:3]) for k in range(i, i + 3)] for i in range(0, len(idx), 3)]
        out.append((mat, tris))
    return out, (0.0 if min_y > 1e8 else min_y)


class _Builder:
    def __init__(self, out, mats, seed):
        self.out = out
        self.mats = mats
        self.luck = random.Random(seed)
        self.parts = {}

    def ensure(self, key):
        if key not in self.parts:
            self.parts[key] = (key, [])

    def add_mat(self, key, im, kind='opaque', glow=0, wrap='clamp', sides=3):
        im = im.convert('RGBA')
        im.save(self.out / 'textures' / (key + '.png'))
        self.mats[key] = dict(kind=kind, sides=sides, alpha=1, wrap=[wrap, wrap], glow=glow, billboard=False, size=im.size)
        self.ensure(key)
        return im.size

    def quad(self, key, corners, uvs, light=1.):
        self.ensure(key)
        c = tuple(round(255 * v) for v in (light if isinstance(light, tuple) else (light,) * 3))
        v = [(p, uv, c, None) for p, uv in zip(corners, uvs)]
        self.parts[key][1].extend(([v[0], v[1], v[2]], [v[0], v[2], v[3]]))

    def box(self, key, cx, y0, cz, wx, wy, wz, light=1., tile_uv=None):
        x0, x1 = cx - wx / 2, cx + wx / 2
        y1 = y0 + wy
        z0, z1 = cz - wz / 2, cz + wz / 2
        uv = (lambda w, h: [(0, 1), (w / tile_uv, 1), (w / tile_uv, 1 - h / tile_uv), (0, 1 - h / tile_uv)]) if tile_uv else (lambda w, h: [(0, 1), (1, 1), (1, 0), (0, 0)])
        self.quad(key, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], uv(wx, wy), light)
        self.quad(key, [(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)], uv(wx, wy), light)
        self.quad(key, [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], uv(wz, wy), light)
        self.quad(key, [(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)], uv(wz, wy), light)
        self.quad(key, [(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)], uv(wx, wz), light)

    def stand(self, key, x, z, light=1., pixel=PIXEL, flip=None, y=0.0):
        w, h = (s * pixel for s in _tex_size(self.out, key))
        flip = self.luck.random() < .5 if flip is None else flip
        a, b = (1, 0) if flip else (0, 1)
        self.quad(key, [(x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y + h, z), (x - w / 2, y + h, z)], [(a, 1), (b, 1), (b, 0), (a, 0)], light)

    def _emit_tris(self, mat, tris, origin, x, y, z, yaw_deg=0.0, scale=1.0, tint=0.72):
        rad = math.radians(yaw_deg)
        cs, sn = math.cos(rad), math.sin(rad)
        t = tint if isinstance(tint, tuple) else (tint,) * 3
        ox, oy, oz = origin
        self.ensure(mat)
        for tri in tris:
            out_tri = []
            for (px, py, pz), uv, col in tri:
                px0, py0, pz0 = (px - ox) * scale, (py - oy) * scale, (pz - oz) * scale
                rx = px0 * cs + pz0 * sn + x
                rz = -px0 * sn + pz0 * cs + z
                c = tuple(max(0, min(255, round(col[i] * t[i]))) for i in range(3))
                out_tri.append(((rx, py0 + y, rz), uv, c, None))
            self.parts[mat][1].append(out_tri)

    def add_prop(self, mesh_name, x, y, z, yaw_deg=0.0, scale=1.0, tint=0.72):
        tris_by_mat, min_y = _read_glb_parts(self.out / 'meshes' / f'{mesh_name}.glb')
        for mat, tris in tris_by_mat:
            self._emit_tris(mat, tris, (0.0, min_y, 0.0), x, y, z, yaw_deg, scale, tint)

    def add_slice(self, mesh_name, mat_name, box_xz, x, y, z, yaw_deg=0.0, scale=1.0, tint=0.72, as_mat=None):
        """Extract one ROM sub-object from a map .glb by XZ bounds, centered at its XZ midpoint and min Y."""
        x0, x1, z0, z1 = box_xz
        tris_by_mat, _ = _read_glb_parts(self.out / 'meshes' / f'{mesh_name}.glb')
        picked = []
        for mat, tris in tris_by_mat:
            if mat != mat_name:
                continue
            for tri in tris:
                cx = sum(v[0][0] for v in tri) / 3
                cz = sum(v[0][2] for v in tri) / 3
                if x0 <= cx <= x1 and z0 <= cz <= z1:
                    picked.append(tri)
        assert picked, (mesh_name, mat_name, box_xz)
        xs = [v[0][0] for tri in picked for v in tri]
        ys = [v[0][1] for tri in picked for v in tri]
        zs = [v[0][2] for tri in picked for v in tri]
        origin = ((min(xs) + max(xs)) / 2, min(ys), (min(zs) + max(zs)) / 2)
        self._emit_tris(as_mat or mat_name, picked, origin, x, y, z, yaw_deg, scale, tint)

    def add_sky(self):
        wide, high = 160, 50
        self.quad('clearing_sky', [(-wide, -4, -100), (wide, -4, -100), (wide, high - 4, -100), (-wide, high - 4, -100)],
                  [(0, 1), (2 * wide / (high * 3.2), 1), (2 * wide / (high * 3.2), 0), (0, 0)], .72)

    def finish(self, name):
        glb(self.out / 'meshes' / f'{name}.glb', [self.parts[n] for n in self.parts if self.parts[n][1]], 1)


def _stand_street():
    """Calm stone battle circle with dark slate rim for paved streets."""
    luck = random.Random(7)
    n = 96
    im = Image.new('RGBA', (n, n))
    lumps = [(luck.uniform(4, 15) // 1, luck.uniform(0, 6.3), luck.uniform(.003, .012)) for _ in range(7)]
    for y in range(n):
        for x in range(n):
            u, v = (x + .5) / n * 2 - 1, (y + .5) / n * 2 - 1
            a = math.atan2(v, u)
            r = math.hypot(u, v) + sum(h * math.sin(k * a + s) for k, s, h in lumps)
            if r < .58:
                c = (164, 156, 142)
            elif r < .77:
                c = (146, 140, 128)
            elif r < .86:
                c = (104, 106, 110)
            elif r < .93:
                c = (54, 58, 66)
            else:
                continue
            if luck.random() < .08:
                c = tuple(max(0, k - 14) for k in c)
            im.putpixel((x, y), (*c, 255))
    return im


def _stand_gym():
    """A chalk ring on the sand."""
    luck = random.Random(11)
    n = 96
    im = Image.new('RGBA', (n, n))
    for y in range(n):
        for x in range(n):
            if .80 <= math.hypot((x + .5) / n * 2 - 1, (y + .5) / n * 2 - 1) <= .90 and luck.random() > .05:
                im.putpixel((x, y), (214, 208, 190, 255))
    return im


def _cutout_from(out, src_name, crop=None):
    im = Image.open(out / 'textures' / f'{src_name}.png').convert('RGBA')
    if crop:
        im = im.crop(crop)
    im.putdata([(r, g, b, 255 if a >= 128 else 0) for r, g, b, a in im.getdata()])
    return im


def _gym_court_lines():
    """Crisp 5cm/px chalk court markings (12.8m x 14.0m -> 256x280) with center Pokeball ring."""
    w, h = 256, 280
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    chalk = (202, 200, 190, 255)
    t = 3
    for y in range(h):
        for x in range(w):
            outer = (x < t or x >= w - t or y < t or y >= h - t)
            mid = abs(y - h // 2) < t
            dx, dy = x - w // 2, y - h // 2
            r = math.hypot(dx, dy)
            circle = abs(r - 36) < t or abs(r - 11) < (t - 0.5)
            band = abs(dy) < (t - 0.5) and 11 <= r <= 36
            if outer or mid or circle or band:
                im.putpixel((x, y), chalk)
    return im


def _make_street(out, mats):
    b = _Builder(out, mats, seed=13)
    b.add_sky()
    far = 90
    tile = 2.0  # 32x32 ROM stone pavers -> 6.25 cm/px
    b.quad('t210_C12_tile02_3o', [(-far, 0, 12), (far, 0, 12), (far, 0, -12.5), (-far, 0, -12.5)],
           [(-far / tile, 12 / tile), (far / tile, 12 / tile), (far / tile, -12.5 / tile), (-far / tile, -12.5 / tile)], (.50, .52, .56))
    b.quad('t210_C12_tile03_3o', [(-far, 0, -12.5), (far, 0, -12.5), (far, 0.16, -12.5), (-far, 0.16, -12.5)],
           [(-far / tile, 0), (far / tile, 0), (far / tile, .3), (-far / tile, .3)], (.48, .50, .54))
    b.quad('t210_C12_tile06_b_3o', [(-far, 0.16, -12.5), (far, 0.16, -12.5), (far, 0.16, -14.8), (-far, 0.16, -14.8)],
           [(-far / tile, 0), (far / tile, 0), (far / tile, -1.15), (-far / tile, -1.15)], (.52, .54, .58))
    gtile = 4.0
    b.quad('t214_grass01ax_3o', [(-far, 0.16, -14.8), (far, 0.16, -14.8), (far, 0.16, -far), (-far, 0.16, -far)],
           [(-far / gtile, -14.8 / gtile), (far / gtile, -14.8 / gtile), (far / gtile, -far / gtile), (-far / gtile, -far / gtile)], (.36, .60, .33))

    fence = _cutout_from(out, 't210_C12_saku01_3c')
    b.add_mat('stage_street_fence', fence, 'cutout', wrap='wrap', sides=3)
    for x0, x1 in ((-36, -4.5), (5.5, 36)):
        b.quad('stage_street_fence', [(x0, 0.16, -14.6), (x1, 0.16, -14.6), (x1, 1.06, -14.6), (x0, 1.06, -14.6)],
               [(0, 1), ((x1 - x0) / 0.9, 1), ((x1 - x0) / 0.9, 0), (0, 0)], .66)
    for x in (-12.5, -9.5, -6.2, 6.8, 10.2, 13.8):
        b.stand('clearing_bush_1' if int(abs(x)) % 2 else 'clearing_bush_2', x, -14.3, .82, .034, y=0.16)
    for x in (-3.2, -1.0, 1.2, 3.4):
        b.stand('clearing_bush_2', x, -15.2, .76, .030, y=0.16)

    # ROM town houses along left/right and deeper blocks; calm trees behind the fighters
    houses = [
        ('o52_305', -13.5, -18.5, 8.0, 1.05, (.64, .64, .66)),
        ('o53_308', -7.2, -19.2, 4.0, 1.05, (.62, .62, .64)),
        ('o52_306', -21.0, -19.5, 10.0, 1.05, (.60, .60, .62)),
        ('o53_311', 9.2, -19.0, -6.0, 1.10, (.62, .62, .64)),
        ('o52_304', 16.0, -18.8, -8.0, 1.05, (.60, .60, .62)),
        ('o53_309', 23.0, -20.0, -10.0, 1.05, (.56, .56, .58)),
        ('o52_306', -18.0, -29.0, 0.0, 1.05, (.46, .48, .52)),
        ('o53_308', 17.5, -29.5, 0.0, 1.05, (.46, .48, .52)),
        ('o53_309', -29.5, -23.0, 12.0, 1.05, (.48, .50, .54)),
        ('o52_305', 30.0, -23.5, -12.0, 1.05, (.48, .50, .54)),
    ]
    for mesh, hx, hz, yaw, sc, tint in houses:
        b.add_prop(mesh, hx, 0.16, hz, yaw, sc, tint)

    pick = lambda kind, n: f'{kind}_{b.luck.randint(1, n)}'
    for x, z, light in ((-2.5, -20.5, .82), (2.4, -21.5, .78), (-0.2, -25.0, .64), (-11.0, -25.5, .56), (11.5, -26.0, .56), (-5.5, -27.5, .52), (6.0, -28.0, .52)):
        b.stand(pick('clearing_tree', 4), x, z, light, TREE, y=0.16)
    for z, step, light in ((-38, 3.6, .34), (-32, 4.4, .44)):
        x = -38 + b.luck.random() * step
        while x < 38:
            b.stand(pick('clearing_tree', 4), x, z + b.luck.uniform(-1.0, 1.0), light, TREE, y=0.16)
            x += step * b.luck.uniform(.8, 1.2)
    for i in range(28):
        b.stand(pick('clearing_bush', 2), -42 + i * 3, -41, .30, .1, y=0.16)
    for x, z in ((-11.0, 9.0), (5.5, 9.5)):
        b.stand(pick('clearing_tree', 4), x, z, 1.0, TREE)

    b.finish('street')


def _make_ranch(out, mats):
    b = _Builder(out, mats, seed=19)
    b.add_sky()
    far = 90
    tile = 4.0
    b.quad('t214_grass01ax_3o', [(-far, 0, 12), (far, 0, 12), (far, 0, -far), (-far, 0, -far)],
           [(-far / tile, 12 / tile), (far / tile, 12 / tile), (far / tile, -far / tile), (-far / tile, -far / tile)], (.38, .62, .34))

    b.add_mat('stage_ranch_post', _cutout_from(out, 't214_54saku2_3g', (0, 0, 14, 16)), 'cutout', wrap='clamp', sides=3)
    b.add_mat('stage_ranch_rail', _cutout_from(out, 't214_54saku2_3g', (30, 4, 62, 12)), 'cutout', wrap='wrap', sides=3)
    b.add_mat('stage_ranch_straw', _cutout_from(out, 't214_54wara_3c'), 'cutout', wrap='clamp', sides=3)

    def fence_run(x0, z0, x1, z1, light=.72):
        dist = math.hypot(x1 - x0, z1 - z0)
        segs = max(1, round(dist / 2.2))
        dx, dz = (x1 - x0) / segs, (z1 - z0) / segs
        for i in range(segs):
            ax, az = x0 + i * dx, z0 + i * dz
            bx, bz = ax + dx, az + dz
            for y0, y1 in ((0.28, 0.50), (0.68, 0.90)):
                b.quad('stage_ranch_rail', [(ax, y0, az), (bx, y0, bz), (bx, y1, bz), (ax, y1, az)], [(0, 1), (1, 1), (1, 0), (0, 0)], light)
            b.box('stage_ranch_post', ax, 0, az, 0.16, 1.05, 0.16, (light * 0.92, light * 0.90, light * 0.86))
        b.box('stage_ranch_post', x1, 0, z1, 0.16, 1.05, 0.16, (light * 0.92, light * 0.90, light * 0.86))

    fence_run(-40, -14.2, -5.0, -14.2, .72)
    fence_run(6.5, -14.2, 40, -14.2, .72)
    fence_run(-11.5, 4.0, -15.5, -14.2, .76)
    fence_run(13.0, -1.5, 16.5, -14.2, .70)

    # Actual ROM hay bales from Floccesy Ranch (map618, t214_54roll_3c at [5.75, 10.0])
    hay_box = (4.6, 6.9, 8.8, 11.2)
    for hx, hy, hz, yaw, sc, tint in (
        (-8.4, 0, -16.8, 18, 1.0, (.72, .70, .64)),
        (-6.6, 0, -17.3, -12, 1.0, (.70, .68, .62)),
        (-7.5, 0.84, -17.1, 8, 0.95, (.74, .72, .66)),
        (10.6, 0, -17.6, -24, 1.0, (.68, .66, .60)),
        (12.4, 0, -18.2, 14, 1.0, (.66, .64, .58)),
    ):
        b.add_slice('map618', 't214_54roll_3c', hay_box, hx, hy, hz, yaw, sc, tint)
    for sx, sz in ((-8.0, -15.5), (-6.2, -15.9), (10.4, -16.1), (-11.2, -15.2)):
        b.quad('stage_ranch_straw', [(sx - .6, .02, sz + .6), (sx + .6, .02, sz + .6), (sx + .6, .02, sz - .6), (sx - .6, .02, sz - .6)],
               [(0, 1), (1, 1), (1, 0), (0, 0)], .68)

    b.add_prop('o53_312', -18.5, 0, -23.5, 16.0, 1.0, (.62, .62, .64))
    b.add_prop('o53_134', -11.5, 0, -18.5, 28.0, 1.0, (.52, .52, .54))

    for x, z in ((-9.8, -11.5), (-7.2, -12.8), (-10.8, -6.5), (8.2, -12.6), (11.0, -13.2)):
        b.quad('t214_hana01_1_3c', [(x - .4, .02, z + .4), (x + .4, .02, z + .4), (x + .4, .02, z - .4), (x - .4, .02, z - .4)],
               [(0, 1), (1, 1), (1, 0), (0, 0)], .72)
    for i in range(28):
        x = -24 + i * 1.7 + b.luck.uniform(-.4, .4)
        if -4.5 < x < 5.5:
            continue
        b.stand('clearing_tuft_' + str(b.luck.randint(1, 2)), x, -13.6 + b.luck.uniform(-.3, .5), .9, .034)
    for x, z, r in SPOTS:
        for i in range(20):
            a = 2 * math.pi * (i + b.luck.random() * .6) / 20
            b.stand('clearing_tuft_' + str(b.luck.randint(1, 2)), x + math.cos(a) * r, z - .2 + math.sin(a) * r, pixel=.014 if z > 0 else .010)

    for i in range(9):
        hx = -68 + i * 17
        b.stand('t210_C12_yama003_3c' if i % 2 == 0 else 't210_C12_yama004_3c', hx, -54, .66, .15, flip=(i % 3 == 0))
    for i in range(9):
        hx = -80 + i * 20
        b.stand('t210_C12_yama004_3c' if i % 2 == 0 else 't210_C12_yama001_3c', hx, -72, .50, .20, flip=(i % 2 == 1))
    for x, z, l in ((-26, -24, .75), (-13, -29, .62), (-4, -32, .58), (5.5, -31, .58), (15, -26, .70), (24, -22, .78), (-34, -21, .75), (34, -24, .70)):
        b.stand('clearing_tree_' + str(b.luck.randint(1, 4)), x, z, l, TREE)
    for i in range(22):
        bx = -40 + i * 3.8
        if abs(bx) > 7 or i % 2:
            b.stand('clearing_bush_' + str(b.luck.randint(1, 2)), bx, -36, .64, .055)
    for x, z in ((-10.5, 9.0), (5.5, 9.5)):
        b.stand('clearing_tree_' + str(b.luck.randint(1, 4)), x, z, 1.0, TREE)

    b.finish('ranch')


def _make_gym(out, mats):
    """The court behind Aspertia's Trainers' School, as on the ROM's own map 1001: outdoors, on sand."""
    b = _Builder(out, mats, seed=29)
    b.add_sky()
    w, back, tile = 13.5, -17.0, 4.0
    grass = lambda x0, x1, z0, z1: b.quad('t214_grass01ax_3o', [(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)],
        [(x0 / tile, z0 / tile), (x1 / tile, z0 / tile), (x1 / tile, z1 / tile), (x0 / tile, z1 / tile)], (.36, .60, .33))
    grass(-90, 90, back, -90); grass(-90, -w, 14, back); grass(w, 90, 14, back)
    b.quad('t258_out65_zimen1_3o', [(-w, 0, 14), (w, 0, 14), (w, 0, back), (-w, 0, back)],
           [(-w / tile, 14 / tile), (w / tile, 14 / tile), (w / tile, back / tile), (-w / tile, back / tile)], .66)
    b.add_mat('stage_gym_lines', _gym_court_lines(), 'cutout', wrap='clamp', sides=3)
    b.quad('stage_gym_lines', [(-6.4, 0.02, 3.0), (6.4, 0.02, 3.0), (6.4, 0.02, -11.4), (-6.4, 0.02, -11.4)], [(0, 1), (1, 1), (1, 0), (0, 0)], .84)

    b.add_mat('stage_gym_rail', _cutout_from(out, 't258_out_65_saku_2c'), 'cutout', wrap='wrap', sides=3)
    for p, q in (((-w, back), (w, back)), ((-w, 4), (-w, back)), ((w, back), (w, 4))):
        n = math.dist(p, q) / 2
        b.quad('stage_gym_rail', [(p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], 1.05, q[1]), (p[0], 1.05, p[1])], [(0, 1), (n, 1), (n, 0), (0, 0)], .72)
    bench_box = (8.8, 10.2, -10.0, -8.0)
    for x, z, yaw in ((-11.5, -12.5, 90), (-11.5, -7.0, 90), (11.5, -12.5, -90), (11.5, -7.0, -90)):
        b.add_slice('map1001', 't258_nagaisu_0c', bench_box, x, 0, z, yaw, 1.25, (.60, .60, .62))

    pick = lambda kind, n: f'{kind}_{b.luck.randint(1, n)}'
    for i in range(24):
        b.stand(pick('clearing_bush', 2), -30 + i * 2.6, back - 1.2 + b.luck.uniform(-.3, .3), .74, .034)
    for z, step, light in ((-40, 3.6, .36), (-32, 4.0, .48), (-25, 4.2, .62), (-20.5, 4.6, .76)):
        x = -40 + b.luck.random() * step
        while x < 40:
            b.stand(pick('clearing_tree', 4), x, z + b.luck.uniform(-.8, .8), light, TREE)
            x += step * b.luck.uniform(.8, 1.2)
    for side in (-1, 1):
        for z in (-14, -9.5, -5):
            b.stand(pick('clearing_tree', 4), side * (w + 3 + b.luck.random()), z, .8, TREE)
    b.finish('gym')


def make(out):
    mats = json.loads((out / 'materials.json').read_text('utf8'))
    draw_clearing()
    _stand_street().save(out / 'mons' / 'stand_street.png')
    _stand_gym().save(out / 'mons' / 'stand_gym.png')
    _make_street(out, mats)
    _make_ranch(out, mats)
    _make_gym(out, mats)
    for n in ('street', 'ranch', 'gym'):
        assert any(m == 'clearing_sky' and tris for m, tris in _read_glb_parts(out / 'meshes' / f'{n}.glb')[0]), n
    (out / 'materials.json').write_text(json.dumps(mats), 'utf8')
