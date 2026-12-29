"""Battle stages matching clearing.py: street, ranch, gym, cave, harbour, club, room, water. Called by battle.py."""
import json, math, random, re, struct, sys
from pathlib import Path
from PIL import Image
from nitro import Model, Textures, U16, glb
import clearing
from clearing_art import draw as draw_clearing
from cave_art import draw as draw_cave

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
    im.putdata([(r, g, b, 255 if a >= 128 else 0) for r, g, b, a in im.get_flattened_data()])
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
    b.quad('clearing_ground', [(-far, 0.16, -14.8), (far, 0.16, -14.8), (far, 0.16, -far), (-far, 0.16, -far)],
           [(-far / gtile, -14.8 / gtile), (far / gtile, -14.8 / gtile), (far / gtile, -far / gtile), (-far / gtile, -far / gtile)], .62)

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
    b.quad('clearing_ground', [(-far, 0, 12), (far, 0, 12), (far, 0, -far), (-far, 0, -far)],
           [(-far / tile, 12 / tile), (far / tile, 12 / tile), (far / tile, -far / tile), (-far / tile, -far / tile)], .64)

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
    grass = lambda x0, x1, z0, z1: b.quad('clearing_ground', [(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)],
        [(x0 / tile, z0 / tile), (x1 / tile, z0 / tile), (x1 / tile, z1 / tile), (x0 / tile, z1 / tile)], .62)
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


def _stand_cave():
    """Weathered stone pad for caves."""
    luck = random.Random(31)
    n = 96
    im = Image.new('RGBA', (n, n))
    lumps = [(luck.uniform(4, 13) // 1, luck.uniform(0, 6.3), luck.uniform(.008, .022)) for _ in range(7)]
    for y in range(n):
        for x in range(n):
            u, v = (x + .5) / n * 2 - 1, (y + .5) / n * 2 - 1
            a = math.atan2(v, u)
            r = math.hypot(u, v) + sum(h * math.sin(k * a + s) for k, s, h in lumps)
            if r < .60:
                c = (142, 124, 106)
            elif r < .78:
                c = (122, 104, 89)
            elif r < .88:
                c = (86, 71, 62)
            elif r < .94:
                c = (48, 38, 37)
            else:
                continue
            if luck.random() < .10:
                c = tuple(max(0, k - 12) for k in c)
            im.putpixel((x, y), (*c, 255))
    return im


def _stand_club():
    """Dark stage pad with subtle plum rim for Roxie's music club."""
    luck = random.Random(37)
    n = 96
    im = Image.new('RGBA', (n, n))
    for y in range(n):
        for x in range(n):
            r = math.hypot((x + .5) / n * 2 - 1, (y + .5) / n * 2 - 1)
            if r < .68:
                c = (72, 68, 82)
            elif r < .80:
                c = (56, 52, 68)
            elif r < .88:
                c = (108, 74, 126)
            elif r < .93:
                c = (38, 34, 48)
            else:
                continue
            if luck.random() < .06:
                c = tuple(max(0, k - 8) for k in c)
            im.putpixel((x, y), (*c, 255))
    return im


def _stand_room():
    """Quiet woven oval mat for plain indoor rooms."""
    luck = random.Random(41)
    n = 96
    im = Image.new('RGBA', (n, n))
    for y in range(n):
        for x in range(n):
            r = math.hypot((x + .5) / n * 2 - 1, (y + .5) / n * 2 - 1)
            if r < .68:
                c = (158, 148, 134)
            elif r < .78:
                c = (138, 126, 112)
            elif r < .86:
                c = (94, 102, 112)
            elif r < .91:
                c = (66, 70, 78)
            else:
                continue
            if luck.random() < .08 and (x + y) % 2:
                c = tuple(max(0, k - 10) for k in c)
            im.putpixel((x, y), (*c, 255))
    return im


def _stand_water():
    """Soft sea-foam ripple ring for water and lake battles."""
    luck = random.Random(43)
    n = 96
    im = Image.new('RGBA', (n, n))
    lumps = [(luck.uniform(4, 12) // 1, luck.uniform(0, 6.3), luck.uniform(.005, .015)) for _ in range(6)]
    for y in range(n):
        for x in range(n):
            u, v = (x + .5) / n * 2 - 1, (y + .5) / n * 2 - 1
            a = math.atan2(v, u)
            r = math.hypot(u, v) + sum(h * math.sin(k * a + s) for k, s, h in lumps)
            if .52 <= r <= .60 or .78 <= r <= .90:
                c = (196, 224, 238) if r > .78 else (162, 202, 224)
            elif r < .90 and luck.random() < .04:
                c = (140, 184, 210)
            else:
                continue
            im.putpixel((x, y), (*c, 255))
    return im


def _solid_rgba(rgba):
    return Image.new('RGBA', (8, 8), rgba)


class _RomBank:
    """Lazy reader for ROM textures, prop models, and map geometry slices."""
    def __init__(self, out, mats, rom):
        self.out = out
        self.mats = mats
        self.rom = rom
        self.land = rom.narc('a/0/0/8')
        self.sets = rom.narc('a/0/1/4')
        self.props = {True: rom.narc('a/2/2/5'), False: rom.narc('a/2/2/6')}
        self.ptex = {True: rom.narc('a/1/7/4'), False: rom.narc('a/1/7/5')}
        self._set = {}
        self._bundle = {}

    def area_tex(self, set_id):
        if set_id not in self._set:
            self._set[set_id] = Textures(self.sets[set_id])
        return self._set[set_id]

    def bundle(self, prop_id, outdoor):
        key = (outdoor, prop_id)
        if key not in self._bundle:
            d = self.props[outdoor][prop_id]
            o = struct.unpack_from('<%dI' % (U16(d, 2) + 1), d, 4)
            parts = [d[o[i]:o[i + 1]] for i in range(len(o) - 1)]
            n = len(parts) // 2
            info = {U16(parts[i], 0): parts[n + i] for i in range(n)}
            self._bundle[key] = (info, Textures(self.ptex[outdoor][prop_id]))
        return self._bundle[key]

    def ensure_tex(self, tag, set_id, tex_name, pal_name=None, wrap='wrap', kind_override=None):
        T = self.area_tex(set_id)
        pal = pal_name if (pal_name and pal_name in T.pal) else (tex_name + '_pl' if tex_name + '_pl' in T.pal else next(iter(T.pal), None))
        im = T.image(tex_name, pal).convert('RGBA')
        a = set(im.getchannel('A').get_flattened_data())
        kind = kind_override or ('cutout' if 0 in a else 'opaque')
        if kind == 'cutout' and len(a - {0, 255}) > 0:
            im.putdata([(r, g, b, 255 if al >= 128 else 0) for r, g, b, al in im.get_flattened_data()])
        safe = re.sub(r'\W', '_', tex_name)
        key = f'{tag}_{safe}_3{kind[0]}'
        im.save(self.out / 'textures' / (key + '.png'))
        self.mats[key] = dict(kind=kind, sides=3, alpha=1, wrap=[wrap, wrap], glow=0, billboard=False, size=im.size)
        return key

    def emit_model(self, builder, model_bytes, tag, area_tex, prop_tex=None, *, origin=(0.0, 0.0, 0.0), at=(0.0, 0.0, 0.0),
                   yaw=0.0, scale=1.0, tint=0.62, skip_tex=(), only_tex=None, bounds=None, mat_glow=None):
        m = Model(model_bytes)
        own = Textures(model_bytes)
        banks = [b for b in (own, prop_tex, area_tex) if b is not None]
        rad = math.radians(yaw)
        cs, sn = math.cos(rad), math.sin(rad)
        t = tint if isinstance(tint, tuple) else (tint,) * 3
        ox, oy, oz = origin
        ax, ay, az = at
        emitted = 0
        for mi, _, tris in m.parts:
            M = m.materials[mi]
            tn = M.get('tex')
            if not tn or any(re.search(pat, tn, re.I) for pat in skip_tex):
                continue
            if only_tex is not None and tn not in only_tex:
                continue
            bank = next((b for b in banks if tn in b.tex), None)
            if not bank:
                continue
            pal = M['pal'] if (M['pal'] and M['pal'] in bank.pal) else (tn + '_pl' if tn + '_pl' in bank.pal else next(iter(bank.pal), None))
            im = bank.image(tn, pal).convert('RGBA')
            a = set(im.getchannel('A').get_flattened_data())
            if a == {0}:
                continue
            kind = 'cutout' if 0 in a else 'opaque'
            if M['alpha'] < 31:
                kind = 'glass'
            wrap = M['wrap']
            safe = re.sub(r'\W', '_', tn)
            key = f'{tag}_{safe}_{wrap}{kind[0]}'
            if key not in self.mats:
                im.save(self.out / 'textures' / (key + '.png'))
                wraps = [('clamp', 'mirror' if wrap >> 2 + i & 1 else 'wrap')[wrap >> i & 1] for i in (0, 1)]
                self.mats[key] = dict(kind=kind, sides=3, alpha=M['alpha'] / 31 if M['alpha'] else 1, wrap=wraps,
                                      glow=mat_glow(tn) if mat_glow else 0, billboard=False, size=im.size)
            builder.ensure(key)
            for tri in tris:
                if bounds:
                    cx = sum(v[0][0] for v in tri) / 48.0
                    cy = sum(v[0][1] for v in tri) / 48.0
                    cz = sum(v[0][2] for v in tri) / 48.0
                    x0, x1, y0, y1, z0, z1 = bounds
                    if not (x0 <= cx <= x1 and y0 <= cy <= y1 and z0 <= cz <= z1):
                        continue
                out_tri = []
                for (px, py, pz), uv, col, _ in tri:
                    px0 = (px / 16.0 - ox) * scale
                    py0 = (py / 16.0 - oy) * scale
                    pz0 = (pz / 16.0 - oz) * scale
                    rx = px0 * cs + pz0 * sn + ax
                    rz = -px0 * sn + pz0 * cs + az
                    c = tuple(max(0, min(255, round(col[i] * t[i]))) for i in range(3))
                    out_tri.append(((rx, py0 + ay, rz), uv, c, None))
                builder.parts[key][1].append(out_tri)
                emitted += 1
        return emitted

    def emit_prop(self, builder, prop_id, bundle_num, outdoor, set_id, tag, x, y, z, yaw=0.0, scale=1.0, tint=0.62, origin=None):
        info, ptex = self.bundle(bundle_num, outdoor)
        at = self.area_tex(set_id)
        mb = info[prop_id]
        if origin is None:
            m = Model(mb)
            ys = [v[0][1] / 16.0 for _, _, tris in m.parts for tri in tris for v in tri]
            origin = (0.0, min(ys) if ys else 0.0, 0.0)
        return self.emit_model(builder, mb, tag, at, ptex, origin=origin, at=(x, y, z), yaw=yaw, scale=scale,
                               tint=tint, skip_tex=(r'kage', r'_air$'))

    def emit_land(self, builder, land_id, set_id, tag, **kw):
        d = self.land[land_id]
        n = U16(d, 2)
        o = struct.unpack_from('<%dI' % (n + 1), d, 4)
        model_bytes = d[o[0]:o[1]]
        return self.emit_model(builder, model_bytes, tag, self.area_tex(set_id), None,
                               skip_tex=(r'kage', r'_air$', r'light_hikari'), **kw)


def _make_cave(out, mats):
    """A cavern of dripstone around the arena, open at the back into a misty hall with light falling in; art from cave_art.py."""
    b = _Builder(out, mats, seed=53); luck = b.luck
    for n, im in draw_cave().items():
        tiled = n in ('deep', 'ground', 'wall', 'side')
        b.add_mat('cave_' + n.replace('-', '_'), im, 'opaque' if tiled else 'cutout', 0 if n == 'ground' else 1, 'wrap' if tiled else 'clamp')
    # the ground, brighter in the middle, into the mist at the back
    def light(x, z):
        k = max(.30, 1 - math.hypot(x / 26, (z + 6) / 30) ** 1.5 * .75); mist = min(1, max(0, (-z - 14) / 30))
        return tuple(round(255 * k * ((1 - mist) * w + mist * c)) for w, c in zip((.95, .90, .84), (.50, .62, .78)))
    xs = range(-60, 61, 6); zs = range(14, -47, -6); T = 6.4
    for x0, x1 in zip(xs, xs[1:]):
        for z0, z1 in zip(zs, zs[1:]):
            v = [((x, 0, z), (x / T, z / T), light(x, z), None) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]
            b.parts['cave_ground'][1].extend(([v[0], v[1], v[2]], [v[0], v[2], v[3]]))
    # the hall behind
    wide, px = 110, .095; w, h = 640 * px, 300 * px; low = -h * .19
    b.quad('cave_deep', [(-wide, low, -46), (wide, low, -46), (wide, low + h, -46), (-wide, low + h, -46)], [(.52 - wide / w, 1), (.52 + wide / w, 1), (.52 + wide / w, 0), (.52 - wide / w, 0)], .8)
    for i in range(17): b.stand('cave_mound_%d' % (i % 2), -20 + i * 2.5 + luck.uniform(-.6, .6), -44.5 + luck.random() * 2, .9, luck.uniform(.05, .085))      # no straight line where the ground ends
    # walls at both sides, from the opening round to the camera, and the rock above the opening
    def wall(key, path, y0, y1, px, tints):
        w, h = (s * px for s in _tex_size(out, key)); u = 0
        for (xa, za), (xb, zb), la, lb in zip(path, path[1:], tints, tints[1:]):
            u2 = u + math.hypot(xb - xa, zb - za) / w; ca, cb = ((round(255 * k),) * 3 for k in (la, lb))
            v = [((xa, y0, za), (u, 1 - y0 / h), ca, None), ((xb, y0, zb), (u2, 1 - y0 / h), cb, None), ((xb, y1, zb), (u2, 1 - y1 / h), cb, None), ((xa, y1, za), (u, 1 - y1 / h), ca, None)]
            b.parts[key][1].extend(([v[0], v[1], v[2]], [v[0], v[2], v[3]])); u = u2
    for s in (-1, 1):
        wall('cave_wall', [(s * 13, -36), (s * 19, -31), (s * 27, -27), (s * 60, -24)], 0, 30, .085, (1, .95, .8, .6))
        wall('cave_side', [(s * 21, -20), (s * 25, -13), (s * 27, -4), (s * 27, 14)], 0, 26, .075, (.95, .85, .7, .5))
        for i, (x, z, px) in enumerate(((13, -35.5, .10), (15.5, -34, .085), (10.6, -36.5, .07), (19, -30, .10), (23.5, -27.5, .09), (29, -25, .11), (36, -24, .11))): b.stand('cave_far_%d' % ((i + (s > 0)) % 4), s * x, z, 1., px)
        for i, (x, z, px) in enumerate(((21, -19.5, .075), (17.4, -18.6, .055), (23.6, -14, .075), (12.6, -17.5, .042), (26, -8, .075))): b.stand('cave_near_%d' % ((i * 3 + (s > 0)) % 4), s * x, z, .95, px)
        for x, z, n, px in ((10.2, -16.6, 0, .05), (14.8, -16.2, 1, .06), (19, -15, 0, .07), (8.4, -15.4, 2, .045), (16.5, -11.5, 2, .06), (22, -9, 0, .07)): b.stand('cave_rock_%d' % n, s * x + luck.uniform(-.6, .6), z, 1., px)
        for x, z, n, px in ((11.6, -15.9, 0, .042), (17.9, -14.2, 1, .06), (7.4, -26, 2, .06), (25, -20.5, 0, .08)): b.stand('cave_glass_%d' % n, s * x, z, 1., px)
    wall('cave_wall', [(-60, -33), (60, -33)], 11.5, 34, .085, (.72, .72))
    for row, (z, y, px, step, kind, dim) in enumerate(((-32.8, 11.6, .06, 3.4, 'hang', .85), (-24, 12, .06, 5.2, 'hang', .6), (-15, 11, .05, 7.5, 'drip', .75))):
        x = -46 + luck.random() * step
        while x < 46:
            n = 'cave_%s_%d' % (kind, luck.randrange(4)); w, h = (s * px for s in _tex_size(out, n)); b.stand(n, x, z + luck.uniform(-.4, .4), dim, px, y=y - h + 0.0); x += step * luck.uniform(.6, 1.4)
        if row: wall('cave_side', [(-60, z - .5), (60, z - .5)], y - .1, y + 22, .075, (.45, .45))
    for _ in range(16):                             # small stones about the arena, none under the two
        x, z = luck.uniform(-15, 15), luck.uniform(-15, 3)
        if all(math.hypot(x - q[0], z - q[1]) > q[2] + .8 for q in SPOTS): b.stand('cave_rock_%d' % luck.choice((1, 2, 2)), x, z, 1., luck.uniform(.009, .015))
    b.finish('cave')


def _make_harbour(out, mats, bank):
    b = _Builder(out, mats, seed=61)
    b.add_sky()
    concrete_k = bank.ensure_tex('s218', 218, 'c13michi2a', wrap='wrap', kind_override='opaque')
    pad_k = bank.ensure_tex('s218', 218, 'c13_yuka01', wrap='wrap', kind_override='opaque')
    quay_k = bank.ensure_tex('s218', 218, 'c13_gawa01', wrap='wrap', kind_override='opaque')
    base_k = bank.ensure_tex('s218', 218, 'c13_dodai01', wrap='wrap', kind_override='opaque')
    rail_k = bank.ensure_tex('s218', 218, 'c13_saku01', wrap='wrap', kind_override='cutout')
    sea_k = bank.ensure_tex('s218', 218, 'sea_mizu1', wrap='wrap', kind_override='opaque')

    far, tile = 95, 2.2
    pier_z = -13.8
    # Virbank concrete quay foreground (calm slate grey, matte so lower-right battle menu stays crisp)
    b.quad(concrete_k, [(-far, 0, 14), (far, 0, 14), (far, 0, pier_z), (-far, 0, pier_z)],
           [(-far / tile, 14 / tile), (far / tile, 14 / tile), (far / tile, pier_z / tile), (-far / tile, pier_z / tile)], (.50, .52, .56))
    # Curb/coping along the pier edge and concrete drop into the harbour water
    b.quad(pad_k, [(-far, 0.02, pier_z + 0.8), (far, 0.02, pier_z + 0.8), (far, 0.02, pier_z), (-far, 0.02, pier_z)],
           [(-far / 2, 0), (far / 2, 0), (far / 2, .4), (-far / 2, .4)], (.48, .50, .54))
    b.quad(quay_k, [(-far, -2.6, pier_z), (far, -2.6, pier_z), (far, 0, pier_z), (-far, 0, pier_z)],
           [(-far / 2, 1), (far / 2, 1), (far / 2, 0), (-far / 2, 0)], (.48, .50, .54))
    # Harbour sea from pier_z to horizon (-100m); animated via sea_mizu1 shader in unreal_import.py
    w_tile = 4.5
    b.quad(sea_k, [(-far, -2.2, pier_z), (far, -2.2, pier_z), (far, -2.2, -98), (-far, -2.2, -98)],
           [(-far / w_tile, pier_z / w_tile), (far / w_tile, pier_z / w_tile), (far / w_tile, -98 / w_tile), (-far / w_tile, -98 / w_tile)], (.62, .68, .76))
    # Far seawall breakwater across harbour mouth
    b.quad(base_k, [(-far, -2.4, -46), (far, -2.4, -46), (far, 0.8, -46), (-far, 0.8, -46)],
           [(-far / 3, 1), (far / 3, 1), (far / 3, 0), (-far / 3, 0)], (.42, .45, .50))

    # Iron dock railing along pier edge (leave small open loading bay behind the fighters? keep continuous low rail)
    for x0, x1 in ((-55, -5.0), (6.5, 55)):
        b.quad(rail_k, [(x0, 0, pier_z + 0.12), (x1, 0, pier_z + 0.12), (x1, 0.95, pier_z + 0.12), (x0, 0.95, pier_z + 0.12)],
               [(0, 1), ((x1 - x0) / 1.5, 1), ((x1 - x0) / 1.5, 0), (0, 0)], (.58, .60, .64))

    # Real ROM Virbank Complex props: shipping containers (o54 41/42), chimney (398), industrial tanks (397), electrical units (315)
    # Placed on flanks and across the harbour pier behind, keeping center calm behind Spot(1)
    props = [
        (41, -13.2, 0.0, -10.5, 12, 1.35, (.56, .58, .60)),
        (42, -16.8, 0.0, -12.0, -8, 1.35, (.56, .56, .58)),
        (41, -14.8, 2.55, -11.5, 4, 1.35, (.54, .56, .58)),
        (42, 13.5, 0.0, -11.8, -14, 1.35, (.54, .56, .58)),
        (315, -9.8, 0.0, -12.4, 0, 1.25, (.58, .60, .60)),
        (315, 10.6, 0.0, -12.6, 90, 1.25, (.56, .58, .58)),
        # Across the harbour water: factory chimneys, tanks, brick warehouses (silhouette calmly at distance)
        (398, -22.0, -1.8, -32.0, 0, 1.65, (.46, .48, .52)),
        (398, 24.0, -1.8, -34.0, 15, 1.75, (.44, .46, .50)),
        (397, -14.5, -1.8, -30.5, 0, 1.40, (.48, .50, .54)),
        (397, 15.8, -1.8, -31.5, 90, 1.35, (.46, .48, .52)),
        (313, -30.0, -1.8, -35.0, 12, 1.60, (.46, .46, .50)),
        (314, 31.0, -1.8, -36.0, -10, 1.60, (.44, .46, .50)),
    ]
    for pid, px, py, pz, yaw, sc, tint in props:
        bank.emit_prop(b, pid, 54, True, 218, 's218', px, py, pz, yaw, sc, tint)

    # Real 3D Virbank gantry cranes sliced directly from map 621
    crane_bounds = (10.5, 22.0, 0.0, 7.5, -14.5, -8.5)
    for cx, cz, cyaw in ((-8.2, -31.0, -18), (9.5, -33.0, 165)):
        bank.emit_land(b, 621, 218, 's218', only_tex={'c13_crane1', 'c13_crane2'}, bounds=crane_bounds,
                       origin=(16.0, 0.2, -11.5), at=(cx, -1.6, cz), yaw=cyaw, scale=1.45, tint=(.50, .50, .52))
    # Distant seasonal hills & harbour shoreline trees framing cranes/seawall so winter/autumn read cleanly in 16:9 and 21:9
    for i, hx in enumerate((-32, -16, 17, 34)):
        b.stand('t210_C12_yama003_3c' if i % 2 == 0 else 't210_C12_yama004_3c', hx, -64, (.44, .50, .58), .19, flip=(i % 2 == 1), y=-1.0)
    for x, z, light in ((-9.8, -22.5, .58), (-13.2, -25.0, .52), (9.8, -23.0, .56), (13.4, -25.5, .50)):
        b.stand('clearing_tree_' + str(b.luck.randint(1, 4)), x, z, light, TREE, y=-1.2)

    b.finish('harbour')


def _make_club(out, mats, bank):
    """Roxie's underground live music club (zone 502 / map 890): dark floor, stage, drums, speakers, banners."""
    b = _Builder(out, mats, seed=71)
    floor_k = bank.ensure_tex('s301', 301, 'in20_yuka02a', wrap='wrap', kind_override='opaque')
    wall_k = bank.ensure_tex('s301', 301, 'in20_kabe03c', wrap='wrap', kind_override='opaque')
    top_k = bank.ensure_tex('s301', 301, 'in20_kabe04', wrap='wrap', kind_override='opaque')
    ceil_k = 'stage_club_ceil'
    b.add_mat(ceil_k, _solid_rgba((24, 20, 32, 255)), 'opaque', wrap='clamp', sides=3)

    # Dark moody club floor (wide enough for 3440x1440 & Ball throw angles)
    far, tile = 55, 2.5
    b.quad(floor_k, [(-far, 0, 14), (far, 0, 14), (far, 0, -35), (-far, 0, -35)],
           [(-far / tile, 14 / tile), (far / tile, 14 / tile), (far / tile, -35 / tile), (-far / tile, -35 / tile)], (.42, .40, .48))

    # Surround dark brick walls and dark club ceiling (seamless across 3440x1440 left/right wings)
    b.quad(top_k, [(-far, 0, -24), (far, 0, -24), (far, 28, -24), (-far, 28, -24)],
           [(-far / 4, 4), (far / 4, 4), (far / 4, 0), (-far / 4, 0)], (.22, .20, .26))
    b.quad(wall_k, [(-far, 0, -18.5), (far, 0, -18.5), (far, 8.5, -18.5), (-far, 8.5, -18.5)],
           [(-far / 3, 2), (far / 3, 2), (far / 3, 0), (-far / 3, 0)], (.30, .28, .35))
    b.quad(ceil_k, [(-far, 13.5, 14), (far, 13.5, 14), (far, 13.5, -26), (-far, 13.5, -26)], [(0, 0), (1, 0), (1, 1), (0, 1)], .25)
    b.quad(wall_k, [(-17.5, 0, 14), (-17.5, 0, -24), (-17.5, 8.5, -24), (-17.5, 8.5, 14)], [(0, 2), (10, 2), (10, 0), (0, 0)], (.32, .30, .38))
    b.quad(wall_k, [(17.5, 0, -24), (17.5, 0, 14), (17.5, 8.5, 14), (17.5, 8.5, -24)], [(0, 2), (10, 2), (10, 0), (0, 0)], (.30, .28, .36))

    # Extract the REAL 3D live stage, speakers, drums, mic, Koffing banner, and club rigging from map 890 (Roxie's Gym)
    stage_tex = {
        'in20_yuka04', 'in20_kaidan02', 'in20_kabe02', 'in20_kabe03a', 'in20_kabe03b', 'in20_kabe03c',
        'in20_kabe03d', 'in20_kabe04', 'in20_kabe04b', 'in20_drum01', 'in20_mike01', 'in20_nuno01',
        'in20_nuno02', 'in20_paint01b', 'in20_paint03b', 'in20_paint04', 'in20_paint04b', 'in20_paint05',
        'in20_light01', 'in20_light02', 'in20_paper01', 'in20_saku01',
    }
    bank.emit_land(b, 890, 301, 's301', only_tex=stage_tex, bounds=(-13.8, -1.2, -0.05, 8.5, -16.0, -10.8),
                   origin=(-7.5, -0.1, -15.8), at=(0.0, 0.0, -18.2), yaw=0.0, scale=1.32, tint=(.56, .52, .60),
                   mat_glow=lambda tn: 0.14 if tn in ('in20_light02', 'in20_light08') else 0.0)
    # Brick pilasters cleanly framing the left & right edges of the stage against the back wall
    for px in (-9.6, 9.6):
        b.box(wall_k, px, 0, -17.6, 2.8, 8.5, 2.2, (.34, .32, .38), tile_uv=2.5)

    b.finish('club')


def _make_room(out, mats, bank):
    """A plain, calm indoor battle room built from the ROM's warm wood floor, paneled walls and quiet side furnishings."""
    b = _Builder(out, mats, seed=83)
    floor_k = bank.ensure_tex('s349', 349, 'm_h05_yuka', wrap='wrap', kind_override='opaque')
    wall_k = bank.ensure_tex('s349', 349, 'm_h05_kabe', wrap='wrap', kind_override='opaque')
    ceil_k = 'stage_room_ceil'
    b.add_mat(ceil_k, _solid_rgba((104, 98, 92, 255)), 'opaque', wrap='clamp', sides=3)

    # Warm oak wood floor (m_h05_yuka) & cream wainscoted wall (m_h05_kabe)
    far, tile, wtile = 55, 2.5, 3.0
    b.quad(floor_k, [(-far, 0, 14), (far, 0, 14), (far, 0, -20), (-far, 0, -20)],
           [(-far / tile, 14 / tile), (far / tile, 14 / tile), (far / tile, -20 / tile), (-far / tile, -20 / tile)], (.58, .54, .50))
    b.quad(wall_k, [(-far, 0, -16.5), (far, 0, -16.5), (far, 6.2, -16.5), (-far, 6.2, -16.5)],
           [(-far / wtile, 1), (far / wtile, 1), (far / wtile, 0), (-far / wtile, 0)], (.56, .54, .52))
    # Upper wall and ceiling above wall height so Ball throws see an indoor ceiling, never outside void
    b.quad(ceil_k, [(-far, 6.2, -16.5), (far, 6.2, -16.5), (far, 24, -16.5), (-far, 24, -16.5)], [(0, 0), (1, 0), (1, 1), (0, 1)], .64)
    b.quad(ceil_k, [(-far, 11.0, 14), (far, 11.0, 14), (far, 11.0, -18), (-far, 11.0, -18)], [(0, 0), (1, 0), (1, 1), (0, 1)], .58)
    b.quad(wall_k, [(-20, 0, 14), (-20, 0, -16.5), (-20, 6.2, -16.5), (-20, 6.2, 14)], [(0, 1), (10, 1), (10, 0), (0, 0)], (.48, .46, .46))
    b.quad(wall_k, [(20, 0, -16.5), (20, 0, 14), (20, 6.2, 14), (20, 6.2, -16.5)], [(0, 1), (10, 1), (10, 0), (0, 0)], (.46, .44, .44))

    # Wood pillars every 8m on back wall & restrained side-flank furniture so center behind foe stays calm
    for px in (-16.0, -8.0, 8.0, 16.0):
        b.box('t348_in67hasira01_3o', px, 0, -16.25, 0.55, 6.2, 0.4, (.50, .48, .45))
    props = [
        (11, 66, 348, -11.5, 0.0, -15.4, 0, 1.35, (.56, .54, .52)),
        (19, 66, 348, -7.8, 0.0, -15.2, 15, 1.30, (.56, .58, .54)),
        (19, 66, 348, 9.2, 0.0, -15.2, -20, 1.30, (.54, .56, .52)),
        (25, 66, 348, -4.2, 1.6, -16.4, 0, 1.25, (.52, .54, .58)),
        (25, 66, 348, 5.2, 1.6, -16.4, 0, 1.25, (.52, .54, .58)),
        (33, 67, 349, 12.2, 0.0, -15.1, 90, 1.25, (.54, .52, .50)),
    ]
    for pid, bun, aset, px, py, pz, yaw, sc, tint in props:
        bank.emit_prop(b, pid, bun, False, aset, f's{aset}', px, py, pz, yaw, sc, tint)

    b.finish('room')


def _make_water(out, mats, bank):
    """Sea / lake shore stage for water battles & surfing (Undella Bay / Humilau / Route 21)."""
    b = _Builder(out, mats, seed=97)
    b.add_sky()
    sea_k = bank.ensure_tex('s230', 230, 'sea_mizu1', wrap='wrap', kind_override='opaque')
    sand_k = bank.ensure_tex('s230', 230, 'sea_simi.1', wrap='wrap', kind_override='opaque')
    surf_k = bank.ensure_tex('s230', 230, 'sea_zanami', wrap='wrap', kind_override='cutout')

    far, wtile = 95, 5.0
    # Open water across the entire battleground (animated in M_WaterOpaque via sea_mizu1)
    b.quad(sea_k, [(-far, 0, 14), (far, 0, 14), (far, 0, -98), (-far, 0, -98)],
           [(-far / wtile, 14 / wtile), (far / wtile, 14 / wtile), (far / wtile, -98 / wtile), (-far / wtile, -98 / wtile)], (.66, .74, .82))

    # Sandy beach & foam spit along the far left & right shores (keeps lower-right menu dark/calm!)
    b.quad(sand_k, [(-far, 0.06, 6), (-11.5, 0.06, 6), (-15.0, 0.06, -24), (-far, 0.06, -24)],
           [(0, 0), (14, 0), (14, 12), (0, 12)], (.56, .54, .48))
    b.quad(surf_k, [(-11.8, 0.08, 6), (-10.2, 0.08, 6), (-13.6, 0.08, -24), (-15.2, 0.08, -24)],
           [(0, 0), (1, 0), (1, 8), (0, 8)], (.68, .72, .76))
    b.quad(sand_k, [(14.5, 0.06, -12), (far, 0.06, -12), (far, 0.06, -30), (13.0, 0.06, -30)],
           [(0, 0), (14, 0), (14, 8), (0, 8)], (.52, .50, .46))
    b.quad(surf_k, [(13.4, 0.08, -12), (14.8, 0.08, -12), (13.3, 0.08, -30), (11.9, 0.08, -30)],
           [(0, 0), (1, 0), (1, 6), (0, 6)], (.64, .68, .72))

    # Distant pixel-art island hills far along the left/right sea horizon (keeps center horizon open sea + sky!)
    for i, hx in enumerate((-52, -36, -20, 22, 38, 54)):
        b.stand('t210_C12_yama003_3c' if i % 2 == 0 else 't210_C12_yama004_3c', hx, -58, (.44, .50, .58), .14, flip=(i % 3 == 0), y=-0.4)
    # Quiet coastal trees and seasonal beach tufts along the sandy flanks
    for x, z, light in ((-15.5, -14.0, .66), (-18.5, -19.5, .58), (17.5, -18.5, .62), (20.5, -24.0, .54)):
        b.stand('clearing_tree_' + str(b.luck.randint(1, 4)), x, z, light, TREE, y=0.06)
    for x, z in ((-13.8, -11.5), (-16.2, -16.8), (15.5, -16.2), (18.2, -21.0)):
        b.stand('clearing_tuft_' + str(b.luck.randint(1, 2)), x, z, .68, .032, y=0.06)

    # Real ROM coastal sea rocks (o17 54 searock1.1 faces front: keep yaw within +/-8 deg)
    sea_rocks = [
        (54, -9.2, -0.04, -12.8, 6, 1.30, (.62, .64, .66)),
        (54, -7.2, -0.04, -14.6, -6, 0.85, (.62, .64, .66)),
        (54, -12.8, -0.04, -6.5, 8, 1.45, (.64, .66, .68)),
        (54, 11.4, -0.04, -15.4, -6, 1.40, (.58, .60, .64)),
        (54, 14.2, -0.04, -17.4, 5, 1.10, (.56, .58, .62)),
        (54, 8.8, -0.04, -18.5, 6, 0.85, (.54, .56, .60)),
    ]
    for pid, rx, ry, pz, yaw, sc, tint in sea_rocks:
        bank.emit_prop(b, pid, 17, True, 70, 's70', rx, ry, pz, yaw, sc, tint)

    b.finish('water')


def _stand_desert():
    """Wind-rippled desert sand battle circle with pebble rim."""
    luck = random.Random(101)
    n = 96
    im = Image.new('RGBA', (n, n))
    lumps = [(luck.uniform(4, 13) // 1, luck.uniform(0, 6.3), luck.uniform(.006, .018)) for _ in range(7)]
    for y in range(n):
        for x in range(n):
            u, v = (x + .5) / n * 2 - 1, (y + .5) / n * 2 - 1
            a = math.atan2(v, u)
            r = math.hypot(u, v) + sum(h * math.sin(k * a + s) for k, s, h in lumps)
            if r < .58:
                c = (158, 134, 92) if int((v * 14 + math.sin(u * 4) * 1.4)) % 3 else (148, 124, 84)
            elif r < .77:
                c = (138, 114, 78)
            elif r < .87:
                c = (98, 78, 52)
            elif r < .93:
                c = (52, 42, 30)
            else:
                continue
            if luck.random() < .09:
                c = tuple(max(0, k - 12) for k in c)
            im.putpixel((x, y), (*c, 255))
    return im


def _stand_lostlorn():
    """Mossy forest earth battle circle with dark leaf rim."""
    luck = random.Random(107)
    n = 96
    im = Image.new('RGBA', (n, n))
    lumps = [(luck.uniform(5, 14) // 1, luck.uniform(0, 6.3), luck.uniform(.008, .022)) for _ in range(7)]
    for y in range(n):
        for x in range(n):
            u, v = (x + .5) / n * 2 - 1, (y + .5) / n * 2 - 1
            a = math.atan2(v, u)
            r = math.hypot(u, v) + sum(h * math.sin(k * a + s) for k, s, h in lumps)
            if r < .58:
                c = (98, 104, 68)
            elif r < .78:
                c = (80, 88, 56)
            elif r < .88:
                c = (52, 62, 38)
            elif r < .94:
                c = (28, 38, 24)
            else:
                continue
            if luck.random() < .10:
                c = tuple(max(0, k - 10) for k in c)
            im.putpixel((x, y), (*c, 255))
    return im


def _lostlorn_leaves():
    """Dense fallen forest leaves cluster in muted Black 2 olive, rust, and amber tones."""
    luck = random.Random(109)
    n = 48
    im = Image.new('RGBA', (n, n), (0, 0, 0, 0))
    tones = [(92, 74, 42), (112, 84, 44), (74, 82, 46), (118, 66, 38), (62, 68, 38)]
    for _ in range(64):
        cx, cy = luck.randint(4, n - 5), luck.randint(4, n - 5)
        if math.hypot(cx - n / 2, cy - n / 2) > n * 0.44:
            continue
        col = luck.choice(tones)
        for dx, dy in ((0, 0), (1, 0), (0, 1), (-1, 0)):
            im.putpixel((cx + dx, cy + dy), (*col, 255))
        im.putpixel((cx + 1, cy + 1), (42, 40, 26, 255))
    return im


def _make_desert(out, mats, bank):
    """Route 4 / Desert Resort: undulating sand dunes, half-buried stone ruins, distant desert ridges."""
    b = _Builder(out, mats, seed=113)
    b.add_sky()
    sand_k = bank.ensure_tex('s22', 22, 'sabaku01', wrap='wrap', kind_override='opaque')
    dune_k = bank.ensure_tex('s22', 22, 'yamaga_s01', wrap='wrap', kind_override='opaque')
    cap_k = bank.ensure_tex('s22', 22, 'gake_futa', wrap='wrap', kind_override='opaque')

    far, tile = 95, 3.6
    # Calm matte desert sand across entire camera frustum
    b.quad(sand_k, [(-far, 0, 14), (far, 0, 14), (far, 0, -far), (-far, 0, -far)],
           [(-far / tile, 14 / tile), (far / tile, 14 / tile), (far / tile, -far / tile), (-far / tile, -far / tile)], (.50, .45, .38))

    # Continuous undulating 3D dune waves across full width (no split-gap seams)
    def dune_wave(z0, z1, h_base, amp, phase, tint, cap_depth=16.0):
        segs = 18
        xs = [-far + (2 * far * i) / segs for i in range(segs + 1)]
        ys = [h_base + amp * math.sin(i * 0.65 + phase) for i in range(segs + 1)]
        zs_f = [z0 - 1.2 * math.cos(i * 0.5 + phase) for i in range(segs + 1)]
        zs_b = [z1 - 1.2 * math.cos(i * 0.5 + phase) for i in range(segs + 1)]
        for i in range(segs):
            x0, x1 = xs[i], xs[i + 1]
            u0, u1 = x0 / 4.5, x1 / 4.5
            v = math.hypot(zs_b[i] - zs_f[i], ys[i]) / 4.0
            b.quad(dune_k, [(x0, 0.0, zs_f[i]), (x1, 0.0, zs_f[i + 1]), (x1, ys[i + 1], zs_b[i + 1]), (x0, ys[i], zs_b[i])],
                   [(u0, v), (u1, v), (u1, 0), (u0, 0)], tint)
            b.quad(cap_k, [(x0, ys[i], zs_b[i]), (x1, ys[i + 1], zs_b[i + 1]), (x1, ys[i + 1] - 0.3, zs_b[i + 1] - cap_depth), (x0, ys[i] - 0.3, zs_b[i] - cap_depth)],
                   [(u0, 4), (u1, 4), (u1, 0), (u0, 0)], tint)

    dune_wave(-18.0, -25.5, 2.3, 0.65, 0.4, (.47, .42, .35))
    dune_wave(-31.0, -42.0, 4.4, 1.10, 1.9, (.42, .37, .31), cap_depth=24.0)
    # Gentle low side dune shoulders
    b.quad(dune_k, [(-26, 0, 8), (-15.5, 0, 8), (-16.5, 0, -20), (-26, 1.6, -20)], [(0, 4), (2, 4), (2, 0), (0, 0)], (.48, .43, .36))
    b.quad(dune_k, [(16.5, 0, 6), (26, 0, 6), (26, 1.6, -21), (17.5, 0, -21)], [(0, 4), (2, 4), (2, 0), (0, 0)], (.46, .41, .34))

    # Distant desert ridges along far horizon
    for i, hx in enumerate((-56, -34, -12, 12, 35, 58)):
        b.stand('t210_C12_yama003_3c' if i % 2 == 0 else 't210_C12_yama004_3c', hx, -66, (.46, .39, .28), .16, flip=(i % 2 == 1), y=0.6)

    # Authentic ROM Relic Castle ruins & half-buried desert stone blocks (bun 5 pids 37, 38) + Route 4 sandbags (pid 36)
    for px, py, pz, yaw, sc, tint in (
        (-10.5, -0.35, -13.8, 22, 0.95, (.54, .48, .40)),
        (11.0, -0.45, -15.2, -18, 1.00, (.52, .46, .38)),
    ):
        bank.emit_prop(b, 37, 5, True, 22, 's22', px, py, pz, yaw, sc, tint)
    for px, py, pz, yaw, sc, tint in (
        (-6.2, -2.05, -16.5, 14, 0.90, (.54, .48, .40)),
        (7.4, -2.15, -17.2, -26, 0.95, (.52, .46, .38)),
        (-14.2, -2.00, -9.5, 32, 1.05, (.50, .44, .36)),
        (14.5, -2.10, -11.5, -35, 1.00, (.48, .42, .34)),
    ):
        bank.emit_prop(b, 38, 5, True, 22, 's22', px, py, pz, yaw, sc, tint)
    for pid, px, py, pz, yaw, sc, tint in (
        (36, -4.0, -0.10, -15.0, 22, 1.25, (.54, .48, .40)),
        (36, 4.2, -0.12, -15.8, -15, 1.15, (.52, .46, .38)),
        (153, -8.4, -0.30, -14.8, 12, 1.10, (.52, .46, .38)),
    ):
        bank.emit_prop(b, pid, 5, True, 22, 's22', px, py, pz, yaw, sc, tint)
    for px, pz in ((-11.2, -11.4), (-5.2, -15.8), (8.2, -13.6), (11.8, -16.2), (-9.0, -5.8)):
        b.stand('clearing_tuft_' + str(b.luck.randint(1, 2)), px, pz, (.62, .54, .38), .028)

    b.finish('desert')


def _emit_fwheel(b, bank, fx, fy, fz, yaw, sc, tint):
    """Emit Nimbasa's c04_fwheel_01 with unscaled wheel_a/b/c rim & spokes rescaled onto the hub."""
    bank.emit_prop(b, 129, 35, True, 142, 's142', fx, fy, fz, yaw, sc, tint, origin=(0.0, 0.0, 0.0))
    info, ptex = bank.bundle(35, True)
    m = Model(info[129])
    rad = math.radians(yaw)
    cs, sn = math.cos(rad), math.sin(rad)
    rgb = tuple(max(0, min(255, round(255 * c))) for c in (tint if isinstance(tint, tuple) else (tint,) * 3))
    s = sc / 16.0
    for mi, _, tris in m.parts:
        M = m.materials[mi]
        tn = M.get('tex')
        if tn not in ('wheel_a', 'wheel_b', 'wheel_c'):
            continue
        ys = [v[0][1] for tr in tris for v in tr]
        if not ys or max(ys) >= 15.0:
            continue
        k = f's142_fw_{tn}'
        if k not in b.mats:
            im = ptex.image(tn, M.get('pal', ''))
            kind = 'cutout' if tn == 'wheel_c' else 'opaque'
            b.add_mat(k, im, kind, wrap='wrap', sides=3)
        b.ensure(k)
        dst = b.parts[k][1]
        for tr in tris:
            pts = []
            for pos, uv, col, _ in tr:
                lx = pos[0] * 25.5 * s
                ly = ((pos[1] - 5.04) * 25.5 + 142.0) * s
                lz = pos[2] * s
                wx = fx + lx * cs - lz * sn
                wy = fy + ly
                wz = fz + lx * sn + lz * cs
                c = tuple(col[i] * rgb[i] // 255 for i in range(3))
                pts.append(((wx, wy, wz), uv, c, None))
            dst.append(pts)


def _make_fairground(out, mats, bank):
    """Nimbasa City fairground plaza: slate pavers, evening lamps, spoked Ferris wheel, city skyline."""
    b = _Builder(out, mats, seed=127)
    b.add_sky()
    pave_k = bank.ensure_tex('s142', 142, 'out36_yuka01', wrap='wrap', kind_override='opaque')
    trim_k = bank.ensure_tex('s142', 142, 'out36michi01', wrap='wrap', kind_override='opaque')
    med_k = bank.ensure_tex('s142', 142, 'out36_yuka06', wrap='clamp', kind_override='opaque')
    lamp_pole_k = 'stage_fair_pole'
    lamp_glow_k = 'stage_fair_lamp'
    b.add_mat(lamp_pole_k, _solid_rgba((58, 62, 72, 255)), 'opaque', wrap='clamp', sides=3)
    b.add_mat(lamp_glow_k, _solid_rgba((224, 182, 92, 255)), 'opaque', glow=0.24, wrap='clamp', sides=3)

    far, tile = 95, 2.6
    b.quad(pave_k, [(-far, 0, 14), (far, 0, 14), (far, 0, -24), (-far, 0, -24)],
           [(-far / tile, 14 / tile), (far / tile, 14 / tile), (far / tile, -24 / tile), (-far / tile, -24 / tile)], (.46, .48, .52))
    b.quad(trim_k, [(-far, 0, -24), (far, 0, -24), (far, 0, -far), (-far, 0, -far)],
           [(-far / 4, 0), (far / 4, 0), (far / 4, -18), (-far / 4, -18)], (.36, .40, .38))
    b.quad(med_k, [(-6.0, 0.02, -16.5), (6.0, 0.02, -16.5), (6.0, 0.02, -20.5), (-6.0, 0.02, -20.5)], [(0, 1), (1, 1), (1, 0), (0, 0)], (.48, .48, .54))

    # Spoked Ferris wheel (positioned back & framed so top gondola clears upper edge at 16:9 & 21:9)
    _emit_fwheel(b, bank, -14.5, 0.0, -48.0, 14.0, 1.06, (.52, .52, .58))
    # Nimbasa Stadium, Musical & city skyline blocks forming continuous park backdrop
    bank.emit_prop(b, 109, 6, True, 26, 's26', 6.5, 0.0, -48.0, -8.0, 0.92, (.46, .48, .54))
    bank.emit_prop(b, 108, 6, True, 26, 's26', 23.0, 0.0, -42.0, -18.0, 1.05, (.50, .52, .56))
    bank.emit_prop(b, 111, 6, True, 26, 's26', 38.0, 0.0, -36.0, -24.0, 1.00, (.46, .48, .54))
    bank.emit_prop(b, 147, 6, True, 26, 's26', -31.0, 0.0, -31.0, 16.0, 1.05, (.50, .52, .56))
    for pid, bx, bz, yaw, sc in (
        (94, -44.0, -35.0, 10.0, 1.05), (95, -24.0, -38.0, 4.0, 0.95),
        (94, 48.0, -35.0, -12.0, 1.05), (95, -5.0, -46.0, 0.0, 0.85),
    ):
        bank.emit_prop(b, pid, 6, True, 26, 's26', bx, 0.0, bz, yaw, sc, (.44, .46, .52))
    # Park hedge line along the plaza rail edge
    for hx in range(-44, 48, 4):
        if -5 < hx < 5:
            continue
        b.stand('clearing_bush_' + str(1 + abs(hx) % 2), hx, -24.2, (.38, .44, .40), .038)

    # Planters & evening lamps along foreground flanks (keeping Spot(1) and Fight menu calm)
    for px, pz, sc in ((-11.8, -14.5, 0.95), (12.2, -14.5, 0.95), (-18.5, -18.5, 1.0), (19.0, -18.5, 1.0)):
        bank.emit_prop(b, 131, 35, True, 142, 's142', px, 0.0, pz, 0.0, sc, (.54, .56, .54))
    for lx, lz in ((-9.2, -13.5), (9.6, -13.5), (-14.5, -21.0), (15.0, -21.0)):
        b.box(lamp_pole_k, lx, 0, lz, 0.16, 2.8, 0.16, .62)
        b.box(lamp_glow_k, lx, 2.8, lz, 0.42, 0.42, 0.42, (.92, .84, .64))

    b.finish('fairground')


def _make_lostlorn(out, mats, bank):
    """Lostlorn Forest: old dark wood, mossy ground, thick fallen leaves, soft light shafts."""
    b = _Builder(out, mats, seed=137)
    b.add_sky()
    grass_k = bank.ensure_tex('s202', 202, 'd2grass01ax', wrap='wrap', kind_override='opaque')
    path_k = bank.ensure_tex('s202', 202, 'd2michi02a', wrap='wrap', kind_override='opaque')
    cliff_k = bank.ensure_tex('s202', 202, 'd2_gake01', wrap='wrap', kind_override='opaque')
    b.add_mat('stage_lostlorn_leaves', _lostlorn_leaves(), 'cutout', wrap='clamp', sides=3)

    # Diagonal sunbeam quad using ROM's d2_hika02 soft gradient alpha -> clear calm canopy light shafts
    hika_T = bank.area_tex(202)
    him = hika_T.image('d2_hika02', next(iter(hika_T.pal))).convert('RGBA')
    beam_im = Image.new('RGBA', him.size)
    pxs = []
    for r, g, bl, _ in him.get_flattened_data():
        lum = (r + g + bl) / (3 * 255.0)
        a = max(0, min(255, round(255 * max(0.0, (lum - 0.12) * 0.40))))
        pxs.append((212, 222, 178, a))
    beam_im.putdata(pxs)
    b.add_mat('stage_lostlorn_beam', beam_im, 'glass', glow=0, wrap='clamp', sides=3)

    far, tile = 95, 3.4
    b.quad(grass_k, [(-far, 0, 14), (far, 0, 14), (far, 0, -far), (-far, 0, -far)],
           [(-far / tile, 14 / tile), (far / tile, 14 / tile), (far / tile, -far / tile), (-far / tile, -far / tile)], (.40, .44, .38))
    b.quad(path_k, [(-far, 0.015, -14.0), (far, 0.015, -14.0), (far, 0.015, -17.0), (-far, 0.015, -17.0)],
           [(-far / 3, 1), (far / 3, 1), (far / 3, 0), (-far / 3, 0)], (.42, .44, .40))
    b.quad(cliff_k, [(-far, 0, -34.0), (far, 0, -34.0), (far, 3.2, -34.0), (-far, 3.2, -34.0)],
           [(-far / 4, 1), (far / 4, 1), (far / 4, 0), (-far / 4, 0)], (.36, .40, .36))

    # Thick fallen leaves on the ground (avoiding stands & keeping Spot(0)/Spot(1) crisp)
    for _ in range(58):
        lx = b.luck.uniform(-22, 22)
        lz = b.luck.uniform(-16.5, 4.5)
        if all(math.hypot(lx - q[0], lz - q[1]) > q[2] + 0.45 for q in SPOTS):
            s = b.luck.uniform(1.15, 2.15)
            b.quad('stage_lostlorn_leaves', [(lx - s, 0.02, lz + s), (lx + s, 0.02, lz + s), (lx + s, 0.02, lz - s), (lx - s, 0.02, lz - s)],
                   [(0, 1), (1, 1), (1, 0), (0, 0)], b.luck.uniform(.64, .82))

    # Old solid tree stumps (pid 19) & mossy forest boulders (cleanly off to flanks away from HP bars)
    for px, pz, yaw, sc in ((-9.2, -12.0, 12, 1.15), (9.8, -13.0, -24, 1.10), (-13.2, -6.8, 42, 1.25)):
        bank.emit_prop(b, 19, 50, True, 202, 's202', px, 0.0, pz, yaw, sc, (.48, .50, .46))
    for rx, rz, rk in ((-11.2, -14.2, 1), (11.5, -14.5, 2), (7.6, -15.8, 1)):
        b.stand(f'clearing_rock_{rk}', rx, rz, (.46, .52, .46), .030)

    # Dark old forest ring (denser and deeper in value than Route 19 clearing)
    pick = lambda kind, n: f'{kind}_{b.luck.randint(1, n)}'
    for z, step, tint in ((-33, 3.0, (.26, .32, .28)), (-26, 3.4, (.34, .40, .36)), (-20, 3.8, (.42, .48, .42)), (-15.5, 5.2, (.48, .54, .46))):
        x = -38 + b.luck.random() * step
        while x < 38:
            if not (z > -18 and -5.0 < x < 5.5):
                b.stand(pick('clearing_tree', 4), x, z + b.luck.uniform(-1.0, 1.0), tint, TREE * b.luck.uniform(1.0, 1.18))
            x += step * b.luck.uniform(.75, 1.15)
    for side in (-1, 1):
        for z in (-12.5, -8.0, -3.5, 3.0):
            b.stand(pick('clearing_tree', 4), side * (11.5 + b.luck.random() * 2.5), z, (.44, .50, .44), TREE)
    for i in range(26):
        bx = -30 + i * 2.4 + b.luck.uniform(-.4, .4)
        b.stand(pick('clearing_bush', 2), bx, -15.2 + b.luck.uniform(-.6, .4), (.46, .52, .44), .036)

    # Diagonal translucent light shafts slanting through the canopy
    for bx, bz, w in ((-6.8, -14.5, 1.9), (-0.6, -18.0, 2.2), (6.5, -15.5, 1.9)):
        b.quad('stage_lostlorn_beam', [(bx - w, 0.1, bz), (bx + w, 0.1, bz), (bx - 2.6 + w, 13.5, bz - 3.5), (bx - 2.6 - w, 13.5, bz - 3.5)],
               [(0, 1), (1, 1), (1, 0), (0, 0)], (.78, .82, .68))

    b.finish('lostlorn')


def _stand_ring(seed, c_in, c_mid, c_out, c_rim):
    """Build a 64x64 irregular organic ground circle for a battle stage."""
    luck = random.Random(seed)
    n = 64
    im = Image.new('RGBA', (n, n), (0, 0, 0, 0))
    lumps = [(k, luck.random() * 6.28, luck.uniform(.02, .05)) for k in (3, 5, 7)]
    for y in range(n):
        for x in range(n):
            u, v = (x + .5) / n * 2 - 1, (y + .5) / n * 2 - 1
            a = math.atan2(v, u)
            r = math.hypot(u, v) + sum(h * math.sin(k * a + s) for k, s, h in lumps)
            if r < .58:
                c = c_in
            elif r < .78:
                c = c_mid
            elif r < .88:
                c = c_out
            elif r < .94:
                c = c_rim
            else:
                continue
            if luck.random() < .10:
                c = tuple(max(0, k - 10) for k in c)
            im.putpixel((x, y), (*c, 255))
    return im


def _stand_bridge():
    return _stand_ring(149, (92, 98, 108), (72, 78, 88), (50, 56, 66), (32, 36, 44))


def _stand_mine():
    return _stand_ring(151, (90, 80, 68), (68, 60, 50), (46, 40, 34), (28, 24, 20))


def _stand_marsh():
    return _stand_ring(157, (80, 86, 60), (62, 68, 46), (42, 48, 34), (26, 32, 24))


def _make_bridge(out, mats, bank):
    """Driftveil Drawbridge: dark steel road deck, truss girders, towers, wide water below, open sky."""
    b = _Builder(out, mats, seed=149)
    b.add_sky()
    deck_k = bank.ensure_tex('s30', 30, 'h02_hasi2', wrap='wrap', kind_override='opaque')
    steel_k = bank.ensure_tex('s30', 30, 'h02_hasi3', wrap='wrap', kind_override='opaque')
    sea_k = bank.ensure_tex('s30', 30, 'sea_mizu1', wrap='wrap', kind_override='opaque')

    far, tile = 95, 3.2
    # Wide dark river/bay water far below the bridge deck (visible through the open bridge railing!)
    b.quad(sea_k, [(-far, -11.5, 14), (far, -11.5, 14), (far, -11.5, -far), (-far, -11.5, -far)],
           [(-far / 6, 14 / 6), (far / 6, 14 / 6), (far / 6, -far / 6), (-far / 6, -far / 6)], (.26, .38, .48))

    # Steel asphalt bridge deck running left-right across the water (rotated UVs so lanes run horizontally)
    b.quad(deck_k, [(-far, 0, 14), (far, 0, 14), (far, 0, -14.2), (-far, 0, -14.2)],
           [(14 / tile, -far / tile), (14 / tile, far / tile), (-14.2 / tile, far / tile), (-14.2 / tile, -far / tile)], (.42, .44, .48))
    b.quad(steel_k, [(-far, 0.02, -13.6), (far, 0.02, -13.6), (far, 0.02, -14.5), (-far, 0.02, -14.5)],
           [(-far / 2.5, 1), (far / 2.5, 1), (far / 2.5, 0), (-far / 2.5, 0)], (.38, .40, .46))

    # Repeated ROM steel bridge girders, trusses, towers, and streetlamps seamlessly across full horizon
    truss = ('h02_hasi1', 'h02_hasi5', 'h02_hasi6', 'h02_hasi7', 'h02_light')
    for bx, cid in ((-48.0, 132), (-16.0, 133), (16.0, 132), (48.0, 133)):
        bank.emit_land(b, cid, 30, 's30', origin=(0.0, 0.0, 4.0), at=(bx, 0.0, -14.6),
                       scale=1.0, tint=(.46, .48, .54), only_tex=truss, bounds=(-16.0, 16.0, -2.5, 14.0, -10.0, 10.0))
    # Open safety railing curb + slim top rail so the water far below remains clearly visible between girders
    b.box(steel_k, 0.0, 0.0, -14.5, far * 2, 0.30, 0.35, (.40, .42, .48), tile_uv=2.5)
    b.box(steel_k, 0.0, 1.15, -14.5, far * 2, 0.16, 0.22, (.42, .44, .50), tile_uv=2.5)

    b.finish('bridge')


def _make_mine(out, mats, bank):
    """Clay's Gym / Relic Passage / Clay Tunnel: dark bedrock cavern, timber struts, lamps, rails, minecart."""
    b = _Builder(out, mats, seed=151)
    floor_k = bank.ensure_tex('s332', 332, 'd29bedrock', wrap='wrap', kind_override='opaque')
    wall_k = bank.ensure_tex('s332', 332, 'd29cliff', wrap='wrap', kind_override='opaque')
    rail_k = bank.ensure_tex('s332', 332, 'd29sen', wrap='wrap', kind_override='opaque')
    wood_k = bank.ensure_tex('s332', 332, 'd29wood1', wrap='wrap', kind_override='opaque')
    lamp_k = 'stage_mine_lamp'
    b.add_mat(lamp_k, _solid_rgba((224, 158, 72, 255)), 'opaque', glow=0.26, wrap='clamp', sides=3)

    far, tile = 55, 3.0
    # Dark matte bedrock floor and cavern ceiling (no void on Aim() ball throws)
    b.quad(floor_k, [(-far, 0, 14), (far, 0, 14), (far, 0, -far), (-far, 0, -far)],
           [(-far / tile, 14 / tile), (far / tile, 14 / tile), (far / tile, -far / tile), (-far / tile, -far / tile)], (.38, .35, .32))
    b.quad(wall_k, [(-far, 11.5, -far), (far, 11.5, -far), (far, 11.5, 16), (-far, 11.5, 16)],
           [(-far / 4, -far / 4), (far / 4, -far / 4), (far / 4, 4), (-far / 4, 4)], (.20, .18, .18))

    # Curved cavern rock wall surrounding background and flanks
    segs = 10
    for i in range(segs):
        a0 = math.pi * (0.06 + 0.88 * i / segs)
        a1 = math.pi * (0.06 + 0.88 * (i + 1) / segs)
        x0, z0 = -28 * math.cos(a0), -5.0 - 15.0 * math.sin(a0)
        x1, z1 = -28 * math.cos(a1), -5.0 - 15.0 * math.sin(a1)
        b.quad(wall_k, [(x0, 0, z0), (x1, 0, z1), (x1, 11.8, z1), (x0, 11.8, z0)], [(i, 3), (i + 1, 3), (i + 1, 0), (i, 0)], (.42, .38, .35))

    # Minecart iron track across back court + single ROM minecart (d29torok) tucked left away from nameplates
    b.quad(rail_k, [(-45, 0.02, -11.6), (45, 0.02, -11.6), (45, 0.02, -13.6), (-45, 0.02, -13.6)],
           [(-22, 1), (22, 1), (22, 0), (-22, 0)], (.48, .44, .40))
    bank.emit_land(b, 700, 332, 's332', origin=(11.98, 0.25, -1.52), at=(-7.8, 0.0, -12.6),
                   scale=1.15, tint=(.56, .52, .48), only_tex=('d29torok',), bounds=(10.0, 14.0, 0.0, 2.0, -3.5, 0.0))

    # Wooden mine support posts, crossbeams, and warm hanging oil lanterns
    for sx in (-10.2, 10.2, -16.8, 16.8):
        b.box(wood_k, sx, 0.0, -13.5, 0.55, 5.4, 0.55, (.52, .46, .38), tile_uv=2.0)
        b.box(wood_k, sx * 0.72, 4.8, -13.5, 6.2, 0.45, 0.45, (.48, .42, .35), tile_uv=2.0)
    for lx in (-10.2, 10.2):
        b.box(wood_k, lx, 3.3, -13.1, 0.14, 0.5, 0.35, (.45, .40, .34))
        b.box(lamp_k, lx, 2.7, -12.9, 0.38, 0.48, 0.38, (.95, .78, .46))

    # Cavern boulders along side edges cleanly away from fighters
    for rx, rz, yaw, sc in ((-12.8, -14.8, 18, 1.3), (12.8, -15.2, -22, 1.35), (-14.5, -6.5, 42, 1.4)):
        bank.emit_prop(b, 39, 50, False, 332, 's332', rx, 0.0, rz, yaw, sc, (.44, .40, .38))

    b.finish('mine')


def _make_marsh(out, mats, bank):
    """Route 8 / Moor of Icirrus: wet muddy banks, calm dark swamp puddles, boardwalk stakes, marsh trees."""
    b = _Builder(out, mats, seed=157)
    b.add_sky()
    water_k = bank.ensure_tex('s42', 42, 'mizu_sita2', wrap='wrap', kind_override='opaque')
    grass_k = bank.ensure_tex('s42', 42, 'grass01ax', wrap='wrap', kind_override='opaque')
    mud_k = bank.ensure_tex('s42', 42, 'sp_marsh', wrap='wrap', kind_override='opaque')
    stake_k = bank.ensure_tex('s42', 42, 'stake', wrap='wrap', kind_override='opaque')

    far, tile = 95, 3.2
    # Calm wet dark peat/grass ground across court (dark muted olive-mud so wet rain & fight menu never glare)
    b.quad(grass_k, [(-far, 0.0, 14), (far, 0.0, 14), (far, 0.0, -far), (-far, 0.0, -far)],
           [(-far / tile, 14 / tile), (far / tile, 14 / tile), (far / tile, -far / tile), (-far / tile, -far / tile)], (.32, .36, .28))
    # Shallow dark murky rainwater pond across mid-back swamp (-12.5..-20.5) + flanking puddles
    b.quad(water_k, [(-far, 0.01, -12.8), (far, 0.01, -12.8), (far, 0.01, -20.5), (-far, 0.01, -20.5)],
           [(-far / 5, 0), (far / 5, 0), (far / 5, -2), (-far / 5, -2)], (.20, .26, .26))
    for px, pz, rx, rz in ((-9.5, -2.5, 4.2, 2.4), (9.8, -5.5, 4.5, 2.8), (-13.5, -9.5, 4.8, 2.6)):
        b.quad(mud_k, [(px - rx, 0.012, pz + rz), (px + rx, 0.012, pz + rz), (px + rx, 0.012, pz - rz), (px - rx, 0.012, pz - rz)],
               [(0, 2), (2, 2), (2, 0), (0, 0)], (.30, .34, .28))

    # Wooden marsh stakes protruding from the shallow puddles + plank rail accents
    for sx, sz, h in ((-10.2, -13.2, 1.3), (-8.4, -14.8, 1.1), (8.2, -12.8, 1.25), (10.0, -14.5, 1.4), (-13.5, -7.8, 1.2)):
        b.box(stake_k, sx, -0.1, sz, 0.36, h, 0.36, (.46, .42, .36), tile_uv=1.2)
    b.box(stake_k, -9.3, 0.45, -14.0, 2.2, 0.22, 0.22, (.44, .40, .34))
    b.box(stake_k, 9.1, 0.45, -13.6, 2.2, 0.22, 0.22, (.44, .40, .34))

    # Marsh reed tufts & continuous damp wetland tree/bush treeline along back shore
    for px, pz in ((-11.2, -10.4), (-6.8, -12.0), (6.8, -11.5), (11.6, -12.2), (-9.4, -5.0), (10.4, -5.8)):
        b.stand('clearing_tuft_' + str(b.luck.randint(1, 2)), px, pz, (.42, .48, .32), .030)
    pick = lambda kind, n: f'{kind}_{b.luck.randint(1, n)}'
    for z, step, tint in ((-32, 3.4, (.24, .32, .30)), (-25, 3.8, (.30, .38, .34)), (-21.5, 4.8, (.36, .44, .38))):
        x = -38 + b.luck.random() * step
        while x < 38:
            if not (z > -23 and -5.0 < x < 5.0):
                b.stand(pick('clearing_tree', 4), x, z + b.luck.uniform(-0.8, 0.8), tint, TREE * b.luck.uniform(.95, 1.12))
            x += step * b.luck.uniform(.8, 1.2)
    for i in range(24):
        bx = -32 + i * 2.7 + b.luck.uniform(-.4, .4)
        b.stand(pick('clearing_bush', 2), bx, -21.2 + b.luck.uniform(-.5, .4), (.34, .42, .36), .036)
    for i, hx in enumerate((-52, -32, -12, 12, 32, 52)):
        b.stand('t210_C12_yama003_3c' if i % 2 == 0 else 't210_C12_yama004_3c', hx, -66, (.28, .34, .34), .16, flip=(i % 2 == 1), y=-0.4)

    b.finish('marsh')


def make(out, rom=None):
    if rom is None:
        from nds import Rom
        roms = sorted(Path(__file__).parent.parent.parent.joinpath('roms').glob('*.nds'))
        assert roms, 'ROM required for stages.py'
        rom = Rom(str(roms[0]))
    bank = _RomBank(out, json.loads((out / 'materials.json').read_text('utf8')), rom)
    mats = bank.mats
    draw_clearing()
    _stand_street().save(out / 'mons' / 'stand_street.png')
    _stand_gym().save(out / 'mons' / 'stand_gym.png')
    _stand_cave().save(out / 'mons' / 'stand_cave.png')
    _stand_club().save(out / 'mons' / 'stand_club.png')
    _stand_room().save(out / 'mons' / 'stand_room.png')
    _stand_water().save(out / 'mons' / 'stand_water.png')
    _stand_desert().save(out / 'mons' / 'stand_desert.png')
    _stand_lostlorn().save(out / 'mons' / 'stand_lostlorn.png')
    _stand_bridge().save(out / 'mons' / 'stand_bridge.png')
    _stand_mine().save(out / 'mons' / 'stand_mine.png')
    _stand_marsh().save(out / 'mons' / 'stand_marsh.png')
    _make_street(out, mats)
    _make_ranch(out, mats)
    _make_gym(out, mats)
    _make_cave(out, mats)
    _make_harbour(out, mats, bank)
    _make_club(out, mats, bank)
    _make_room(out, mats, bank)
    _make_water(out, mats, bank)
    _make_desert(out, mats, bank)
    _make_fairground(out, mats, bank)
    _make_lostlorn(out, mats, bank)
    _make_bridge(out, mats, bank)
    _make_mine(out, mats, bank)
    _make_marsh(out, mats, bank)
    for n in ('street', 'ranch', 'gym', 'harbour', 'water', 'desert', 'fairground', 'lostlorn', 'bridge', 'marsh'):
        assert any(m == 'clearing_sky' and tris for m, tris in _read_glb_parts(out / 'meshes' / f'{n}.glb')[0]), n
    for n in ('cave', 'club', 'room', 'mine'):
        parts = _read_glb_parts(out / 'meshes' / f'{n}.glb')[0]
        assert parts and all(m in mats for m, _ in parts), n
    (out / 'materials.json').write_text(json.dumps(mats), 'utf8')


if __name__ == '__main__':
    from nds import Rom
    make(Path(__file__).parent.parent / 'extracted', Rom(sys.argv[1]))
