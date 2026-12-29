#!/usr/bin/env python3
"""
Procedural pixel-art scenery generator for the Boundless Remaster clearing battle screen.
Produces crisp, hard-edged, un-antialiased 1:1 pixel art inspired by ref5.png:
  - tree-1.png .. tree-4.png  (160x176, RGBA, alpha 0/255, <=48 colors)
  - bush-1.png, bush-2.png    (96x48,   RGBA, alpha 0/255, <=48 colors)
  - tuft-1.png, tuft-2.png    (64x28,   RGBA, alpha 0/255, <=48 colors)
  - rock-1.png, rock-2.png    (48x32,   RGBA, alpha 0/255, <=48 colors)
  - ground.png                (256x256, RGBA, opaque, seamlessly tileable XY)
  - sky.png                   (512x160, RGBA, opaque, seamlessly tileable X)
  - overview.png              (dark-background contact sheet + tiled seam checks)
"""

from __future__ import annotations

import math
import os
import random
from typing import Callable

import numpy as np
from PIL import Image, ImageDraw

OUT_DIR = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# Color utilities & palettes inspired by ref5.png
# ---------------------------------------------------------------------------

def hex_rgba(h: str, a: int = 255) -> tuple[int, int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# Foliage ramps (index 0 = deepest shadow gap, last = brightest upper-left sunlit leaf tip)
# High contrast & vivid saturation closely matching ref5.png
FOLIAGE_WARM = [
    hex_rgb("#061b0b"),  # 0 deepest gap
    hex_rgb("#0b3012"),  # 1 deep shadow
    hex_rgb("#134a18"),  # 2 dark forest
    hex_rgb("#1e6d1c"),  # 3 mid-dark green
    hex_rgb("#2f8e1c"),  # 4 core green
    hex_rgb("#4cb31c"),  # 5 lit green
    hex_rgb("#73d11e"),  # 6 bright yellow-green
    hex_rgb("#9ee826"),  # 7 sunlit lime highlight
    hex_rgb("#c5f63c"),  # 8 crisp top sparkle
]

FOLIAGE_CLASSIC = [
    hex_rgb("#05190c"),
    hex_rgb("#0a2c14"),
    hex_rgb("#11471c"),
    hex_rgb("#1a6922"),
    hex_rgb("#288a23"),
    hex_rgb("#41ae21"),
    hex_rgb("#65cc20"),
    hex_rgb("#8ee42a"),
    hex_rgb("#b8f23e"),
]

FOLIAGE_COOL = [
    hex_rgb("#05180d"),
    hex_rgb("#092a17"),
    hex_rgb("#0f4321"),
    hex_rgb("#16612b"),
    hex_rgb("#218231"),
    hex_rgb("#35a432"),
    hex_rgb("#54c42d"),
    hex_rgb("#7dde32"),
    hex_rgb("#a8ed44"),
]

FOLIAGE_BRIGHT = [
    hex_rgb("#071e0c"),
    hex_rgb("#0d3413"),
    hex_rgb("#16521a"),
    hex_rgb("#23761d"),
    hex_rgb("#3a9c1e"),
    hex_rgb("#5bbe1c"),
    hex_rgb("#84da20"),
    hex_rgb("#b0ee2c"),
    hex_rgb("#d2f94b"),
]

# Bark ramps matching ref5's expressive warm-dark brown trunks
BARK_WARM = [
    hex_rgb("#160b05"),  # 0 deep crevice / crown shadow
    hex_rgb("#271409"),  # 1 dark shadow
    hex_rgb("#3d2211"),  # 2 dark bark
    hex_rgb("#563218"),  # 3 mid-dark brown
    hex_rgb("#704320"),  # 4 core brown
    hex_rgb("#8d582c"),  # 5 lit ochre-brown
    hex_rgb("#ad713c"),  # 6 upper-left rim
]

BARK_DARK = [
    hex_rgb("#130a06"),
    hex_rgb("#23130b"),
    hex_rgb("#361f12"),
    hex_rgb("#4c2d1b"),
    hex_rgb("#643c23"),
    hex_rgb("#7f502f"),
    hex_rgb("#9c683e"),
]

# Rock palette (cool slate grey, faceted upper-left lit)
ROCK_RAMP = [
    hex_rgb("#1a1f26"),  # 0 deepest crevice / underside
    hex_rgb("#2b323d"),  # 1 shadow
    hex_rgb("#3f4855"),  # 2 dark mid
    hex_rgb("#556170"),  # 3 neutral mid
    hex_rgb("#6f7d8d"),  # 4 lit mid
    hex_rgb("#8d9ba9"),  # 5 bright face
    hex_rgb("#b0bcc6"),  # 6 highlight bevel
    hex_rgb("#cdd6dc"),  # 7 crisp top edge
]

# Grass tuft ramp (matching sunlit edges of ref5)
TUFT_RAMP = [
    hex_rgb("#0a2b10"),
    hex_rgb("#134517"),
    hex_rgb("#1f641c"),
    hex_rgb("#308520"),
    hex_rgb("#47a622"),
    hex_rgb("#68c422"),
    hex_rgb("#8fde2c"),
    hex_rgb("#b8f044"),
]

# Moss ramp for rock feet (harmonized with ground & tufts)
MOSS_RAMP = [
    hex_rgb("#0f3312"),
    hex_rgb("#1c5219"),
    hex_rgb("#2d7521"),
    hex_rgb("#429927"),
    hex_rgb("#60bc29"),
    hex_rgb("#84d934"),
]

BAYER_4X4 = (
    np.array(
        [
            [0, 8, 2, 10],
            [12, 4, 14, 6],
            [3, 11, 1, 9],
            [15, 7, 13, 5],
        ],
        dtype=np.float32,
    )
    / 16.0
)

# ---------------------------------------------------------------------------
# Fast deterministic pixel noise helpers
# ---------------------------------------------------------------------------

def hash2(ix: np.ndarray | int, iy: np.ndarray | int, seed: int = 0) -> np.ndarray:
    ix = np.asarray(ix, dtype=np.int64)
    iy = np.asarray(iy, dtype=np.int64)
    h = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = (h ^ (h >> 16)) & 0xFFFFFFFF
    return h.astype(np.float32) / 4294967295.0


def value_noise_2d(x: np.ndarray, y: np.ndarray, seed: int = 0) -> np.ndarray:
    ix = np.floor(x).astype(np.int64)
    iy = np.floor(y).astype(np.int64)
    fx = x - ix
    fy = y - iy
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)
    v00 = hash2(ix, iy, seed)
    v10 = hash2(ix + 1, iy, seed)
    v01 = hash2(ix, iy + 1, seed)
    v11 = hash2(ix + 1, iy + 1, seed)
    nx0 = v00 + (v10 - v00) * ux
    nx1 = v01 + (v11 - v01) * ux
    return nx0 + (nx1 - nx0) * uy


def periodic_value_noise(
    x: np.ndarray, y: np.ndarray, period_x: int, period_y: int, seed: int = 0
) -> np.ndarray:
    ix = np.floor(x).astype(np.int64)
    iy = np.floor(y).astype(np.int64)
    fx = x - ix
    fy = y - iy
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)
    x0 = ix % period_x
    x1 = (ix + 1) % period_x
    y0 = iy % period_y
    y1 = (iy + 1) % period_y
    v00 = hash2(x0, y0, seed)
    v10 = hash2(x1, y0, seed)
    v01 = hash2(x0, y1, seed)
    v11 = hash2(x1, y1, seed)
    nx0 = v00 + (v10 - v00) * ux
    nx1 = v01 + (v11 - v01) * ux
    return nx0 + (nx1 - nx0) * uy


def smoothstep(edge0: float, edge1: float, x: np.ndarray | float) -> np.ndarray | float:
    t = np.clip((x - edge0) / (edge1 - edge0 + 1e-8), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def make_canvas(w: int, h: int) -> np.ndarray:
    return np.zeros((h, w, 4), dtype=np.uint8)


def save_rgba(arr: np.ndarray, filename: str) -> None:
    path = os.path.join(OUT_DIR, filename)
    Image.fromarray(arr, mode="RGBA").save(path, format="PNG")


# ---------------------------------------------------------------------------
# Leaf cluster stamp renderer (heart of the ref5 look!)
# ---------------------------------------------------------------------------

def draw_leaf_cluster(
    canvas: np.ndarray,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    ramp: list[tuple[int, int, int]],
    global_light: float,
    seed: int,
    *,
    bayer: np.ndarray | None = None,
    scallops: int = 7,
    shade_bias: float = 0.0,
    tilt_x: float = 0.0,
    underside_drop: float = 0.25,
    sub_clusters: list[tuple[float, float, float, float]] | None = None,
    carve_interior: bool = True,
    cast_shadow_on_below: bool = True,
) -> None:
    """
    Paint a crisp, chunky pixel-art leafy bough cluster onto canvas.
    Built from scalloped overlapping lobes with leaf-sprig edges,
    strong upper-left illumination, internal leaf-overlap shadow arcs,
    and deep dark-green bottom recesses.
    """
    h, w, _ = canvas.shape
    pad = int(max(rx, ry) + 8)
    x0 = max(0, int(math.floor(cx - pad)))
    x1 = min(w, int(math.ceil(cx + pad + 1)))
    y0 = max(0, int(math.floor(cy - pad)))
    y1 = min(h, int(math.ceil(cy + pad + 1)))
    if x1 <= x0 or y1 <= y0:
        return

    rng = random.Random(seed)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)

    # Create sub-lobes forming a bumpy scalloped leaf puff (never a plain ellipse!)
    if sub_clusters is None:
        lobes: list[tuple[float, float, float, float, float]] = []
        # Central body
        lobes.append((0.0, 0.0, rx * 0.72, ry * 0.74, 0.0))
        for i in range(scallops):
            ang = (i / scallops) * math.tau + rng.uniform(-0.22, 0.22)
            # Slightly flatter underside, bumpier top and sides
            dist_r = rng.uniform(0.42, 0.62)
            lx = math.cos(ang) * rx * dist_r
            ly = math.sin(ang) * ry * dist_r
            if ly > 0:
                ly *= 0.85 + underside_drop * 0.4
            lrx = rx * rng.uniform(0.32, 0.46)
            lry = ry * rng.uniform(0.32, 0.48)
            lobes.append((lx, ly, lrx, lry, rng.uniform(-0.18, 0.22)))
        # Tiny corner leaf-tip puffs for jagged silhouette
        n_tips = rng.randint(2, 4)
        for _ in range(n_tips):
            ang = rng.uniform(0, math.tau)
            lx = math.cos(ang) * rx * rng.uniform(0.68, 0.86)
            ly = math.sin(ang) * ry * rng.uniform(0.65, 0.85)
            lobes.append((lx, ly, rx * 0.20, ry * 0.20, rng.uniform(-0.1, 0.1)))
    else:
        lobes = [(sx, sy, srx, sry, rng.uniform(-0.15, 0.15)) for (sx, sy, srx, sry) in sub_clusters]

    # Signed-distance union of lobes + subtle leaf serration noise
    field = np.full(xx.shape, 999.0, dtype=np.float32)
    lobe_light = np.zeros(xx.shape, dtype=np.float32)
    # Track nearest lobe index for crisp internal overlap shadow crescents
    lobe_owner = np.full(xx.shape, -1, dtype=np.int32)
    second_field = np.full(xx.shape, 999.0, dtype=np.float32)

    dx_base = xx - cx
    dy_base = yy - cy

    # Subtle coarse pixel-cluster edge perturbation
    edge_n = value_noise_2d(xx * 0.34, yy * 0.34, seed + 17) - 0.5
    edge_n2 = value_noise_2d(xx * 0.72, yy * 0.72, seed + 43) - 0.5

    for idx, (lx, ly, lrx, lry, lbias) in enumerate(lobes):
        dx = dx_base - lx + tilt_x * (dy_base / max(ry, 1.0))
        dy = dy_base - ly
        # Mildly boxy-organic leaf puff distance
        d = np.sqrt((dx / max(lrx, 1.0)) ** 2 + (dy / max(lry, 1.0)) ** 2) - 1.0
        d += edge_n * 0.22 + edge_n2 * 0.08
        # Update best & second best lobe
        better = d < field
        second_field = np.where(better, field, np.minimum(second_field, d))
        lobe_owner = np.where(better, idx, lobe_owner)
        # Directional upper-left lighting per individual lobe!
        ll = (-dx / max(lrx, 1.0)) * 0.56 + (-dy / max(lry, 1.0)) * 0.78 + lbias
        lobe_light = np.where(better, ll, lobe_light)
        field = np.where(better, d, field)

    mask = field <= 0.0
    if not np.any(mask):
        return

    # Cast palette-snapped dark green shadow onto already-drawn foliage beneath/right of cluster
    if cast_shadow_on_below:
        ramp_arr_s = np.array(ramp, dtype=np.int16)
        s_shift_y = int(round(max(2, ry * 0.19)))
        s_shift_x = int(round(max(1, rx * 0.10)))
        # Collect shadow union mask (single pass, palette-clean!)
        sh_mask = np.zeros((y1 - y0, x1 - x0), dtype=bool)
        for dy_s in range(0, s_shift_y + 1):
            for dx_s in range(0, s_shift_x + 1):
                if dx_s == 0 and dy_s == 0:
                    continue
                sh_mask[dy_s:, dx_s:] |= mask[: (y1 - y0) - dy_s, : (x1 - x0) - dx_s]
        dest = canvas[y0:y1, x0:x1]
        hit = sh_mask & (~mask) & (dest[:, :, 3] == 255)
        if np.any(hit):
            pts = dest[hit, :3].astype(np.int16)
            # Match each hit pixel to nearest foliage ramp index (skip non-foliage bark!)
            dists = np.sum((pts[:, None, :] - ramp_arr_s[None, :, :]) ** 2, axis=2)
            min_d = np.min(dists, axis=1)
            nearest_i = np.argmin(dists, axis=1)
            is_fol = min_d < 1600
            new_i = np.maximum(0, nearest_i - 2)
            updated = pts.copy()
            updated[is_fol] = ramp_arr_s[new_i[is_fol]]
            dest[hit, :3] = updated.astype(np.uint8)

    # Compute cluster-wide upper-left lighting
    nx = (dx_base) / max(rx, 1.0)
    ny = (dy_base) / max(ry, 1.0)
    cluster_light = (-nx * 0.56 - ny * 0.76)

    # Combine global tree lighting + cluster lighting + individual lobe bump lighting
    lit = global_light * 0.46 + cluster_light * 0.36 + lobe_light * 0.34 + shade_bias

    # Chunky crisp leaf-cluster variation (fewer noisy specks, bolder pixel chunks!)
    leaf_tex = value_noise_2d(xx * 0.36, yy * 0.36, seed + 101)
    lit += (leaf_tex - 0.5) * 0.24

    # Crisp dark crevice arcs between overlapping sub-lobes (reads as clustered leaves!)
    seam = (second_field - field)
    in_seam = mask & (seam < 0.16) & (field < -0.08) & (lobe_light < 0.28)
    lit = np.where(in_seam, lit - 0.44, lit)

    # Deepen bottom overhang edge of each cluster strongly (signature HD-2D contrast!)
    bottom_edge = mask & (ny > 0.20) & (field > -0.34)
    lit = np.where(bottom_edge, lit - 0.48, lit)

    # Bold sunlit leaf-cap rim on upper-left edge of cluster
    top_left_rim = mask & (nx * 0.58 + ny * 0.82 < -0.16) & (field > -0.26)
    lit = np.where(top_left_rim, lit + 0.34, lit)

    # Tiny internal dark-green leaf pockets for authentic pixel depth
    if carve_interior:
        pocket = (leaf_tex < 0.23) & (field < -0.20) & (lit < 0.30)
        lit = np.where(pocket, lit - 0.38, lit)

    # Crisp small leaf-cluster bright dapple highlights on sunlit top-left
    dapple = (leaf_tex > 0.74) & (lit > 0.26)
    lit = np.where(dapple, lit + 0.24, lit)

    # Quantize to ramp index with very restrained ordered dithering (cleaner pixel clusters!)
    if bayer is None:
        b = BAYER_4X4[yy.astype(np.int32) % 4, xx.astype(np.int32) % 4]
    else:
        b = bayer[y0:y1, x0:x1]

    n_colors = len(ramp)
    scaled = np.clip((lit + 0.78) / 1.62, 0.0, 1.0) * (n_colors - 1)
    idx_f = np.floor(scaled + (b - 0.5) * 0.22).astype(np.int32)
    idx_c = np.clip(idx_f, 0, n_colors - 1)

    # Optional tiny stray leaf-notch pixels carved along the outer silhouette
    edge_band = mask & (field > -0.14)
    notch = edge_band & (hash2(xx.astype(np.int32), yy.astype(np.int32), seed + 307) < 0.14) & (ny > 0.1)
    draw_mask = mask & (~notch)

    dest = canvas[y0:y1, x0:x1]
    ramp_arr = np.array(ramp, dtype=np.uint8)
    dest[draw_mask, :3] = ramp_arr[idx_c[draw_mask]]
    dest[draw_mask, 3] = 255


def add_stray_leaf_sprigs(
    canvas: np.ndarray,
    ramp: list[tuple[int, int, int]],
    seed: int,
    count: int = 40,
    light_dir: tuple[float, float] = (-0.6, -0.8),
) -> None:
    """Add tiny 2-4px crisp protruding leaf sprigs along the outer canopy silhouette."""
    h, w, _ = canvas.shape
    alpha = canvas[:, :, 3] == 255
    rng = random.Random(seed)
    # Find boundary pixels (opaque next to transparent)
    candidates = []
    for y in range(2, h - 45):
        for x in range(2, w - 2):
            if not alpha[y, x]:
                continue
            # Check neighbors
            n_empty = 0
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                if not alpha[y + dy, x + dx]:
                    n_empty += 1
            if n_empty >= 1:
                candidates.append((x, y))
    if not candidates:
        return
    rng.shuffle(candidates)
    placed = 0
    for x, y in candidates:
        if placed >= count:
            break
        # Pick outward direction
        dirs = [(dx, dy) for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, -1))
                if 1 <= x + dx < w - 1 and 1 <= y + dy < h - 1 and canvas[y + dy, x + dx, 3] == 0]
        if not dirs:
            continue
        # Only add mostly along top and sides
        dirs = [d for d in dirs if d[1] <= 0 or rng.random() < 0.25]
        if not dirs:
            continue
        dx, dy = rng.choice(dirs)
        nx, ny = x + dx, y + dy
        # Match & slightly brighten/darken relative to source pixel
        src = canvas[y, x, :3]
        # Find nearest ramp index
        best_i = min(range(len(ramp)), key=lambda i: (int(src[0]) - ramp[i][0]) ** 2 + (int(src[1]) - ramp[i][1]) ** 2 + (int(src[2]) - ramp[i][2]) ** 2)
        is_lit = (dx * light_dir[0] + dy * light_dir[1]) > 0.2
        sprig_i = min(len(ramp) - 1, best_i + (1 if is_lit else 0))
        if best_i <= 1:
            sprig_i = max(0, best_i)
        col = (*ramp[sprig_i], 255)
        canvas[ny, nx] = col
        # Add 1-2 extra pixels to form a tiny pointed leaf tip
        if rng.random() < 0.72 and 1 <= nx + dx < w - 1 and 1 <= ny + dy < h - 1:
            if canvas[ny + dy, nx + dx, 3] == 0:
                canvas[ny + dy, nx + dx] = (*ramp[max(0, sprig_i - (0 if is_lit else 1))], 255)
        if rng.random() < 0.45:
            sx, sy = nx + (0 if dx != 0 else rng.choice((-1, 1))), ny + (0 if dy != 0 else rng.choice((-1, 1)))
            if 1 <= sx < w - 1 and 1 <= sy < h - 1 and canvas[sy, sx, 3] == 0:
                canvas[sy, sx] = (*ramp[max(0, sprig_i - 1)], 255)
        placed += 1


# ---------------------------------------------------------------------------
# Trunk & root renderer
# ---------------------------------------------------------------------------

def catmull_rom(pts: list[tuple[float, float, float]], samples: int = 80) -> list[tuple[float, float, float]]:
    """Interpolate (x, y, radius) control points smoothly."""
    if len(pts) < 2:
        return pts
    ext = [pts[0]] + pts + [pts[-1]]
    out = []
    segs = len(pts) - 1
    for i in range(segs):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        steps = max(4, samples // segs)
        for s in range(steps):
            t = s / steps
            t2 = t * t
            t3 = t2 * t
            res = []
            for k in range(3):
                v = 0.5 * (
                    (2 * p1[k])
                    + (-p0[k] + p2[k]) * t
                    + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                    + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3
                )
                res.append(v)
            out.append((res[0], res[1], max(1.0, res[2])))
    out.append(pts[-1])
    return out


def draw_trunk_with_roots(
    canvas: np.ndarray,
    trunk_pts: list[tuple[float, float, float]],
    branches: list[list[tuple[float, float, float]]],
    roots: list[list[tuple[float, float, float]]],
    ramp: list[tuple[int, int, int]],
    crown_shadow_y: float,
    seed: int,
    *,
    knot: tuple[float, float, float] | None = None,
) -> None:
    """
    Paint an expressive twisted/bent brown trunk with splayed roots gripping y=h-1,
    bark ridge striations following the curve, upper-left warm lighting, and deep
    crown shadow across the top section.
    """
    h, w, _ = canvas.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

    all_curves = [catmull_rom(trunk_pts, 100)]
    for br in branches:
        all_curves.append(catmull_rom(br, 48))
    for rt in roots:
        all_curves.append(catmull_rom(rt, 40))

    # Build closest-curve distance, normalized cross-section u in [-1, 1], and arc t
    best_dist = np.full((h, w), 999.0, dtype=np.float32)
    best_u = np.zeros((h, w), dtype=np.float32)
    best_v = np.zeros((h, w), dtype=np.float32)
    best_rad = np.ones((h, w), dtype=np.float32)
    is_root = np.zeros((h, w), dtype=bool)
    curve_id = np.zeros((h, w), dtype=np.int32)

    for cid, curve in enumerate(all_curves):
        root_flag = cid >= 1 + len(branches)
        pts = np.array(curve, dtype=np.float32)
        for i in range(len(pts) - 1):
            ax, ay, ar = pts[i]
            bx, by, br = pts[i + 1]
            minx = max(0, int(math.floor(min(ax - ar, bx - br) - 2)))
            maxx = min(w, int(math.ceil(max(ax + ar, bx + br) + 2)))
            miny = max(0, int(math.floor(min(ay - ar, by - br) - 2)))
            maxy = min(h, int(math.ceil(max(ay + ar, by + br) + 2)))
            if maxx <= minx or maxy <= miny:
                continue
            sx = xx[miny:maxy, minx:maxx]
            sy = yy[miny:maxy, minx:maxx]
            vx = bx - ax
            vy = by - ay
            seg_len2 = vx * vx + vy * vy + 1e-6
            t = np.clip(((sx - ax) * vx + (sy - ay) * vy) / seg_len2, 0.0, 1.0)
            px = ax + vx * t
            py = ay + vy * t
            rad = ar + (br - ar) * t
            dx = sx - px
            dy = sy - py
            dist = np.sqrt(dx * dx + dy * dy) - rad
            # Signed cross position relative to segment normal (pointing left-ish)
            seg_len = math.sqrt(seg_len2)
            nx = -vy / seg_len
            ny = vx / seg_len
            # Ensure normal points generally left/up
            if root_flag:
                # For roots, light top side relative to y
                u = (dy / np.maximum(rad, 1.0)) * 0.75 + (dx / np.maximum(rad, 1.0)) * 0.35
            else:
                if nx > 0.2:
                    nx, ny = -nx, -ny
                u = (dx * nx + dy * ny) / np.maximum(rad, 1.0)

            better = dist < best_dist[miny:maxy, minx:maxx]
            best_dist[miny:maxy, minx:maxx] = np.where(better, dist, best_dist[miny:maxy, minx:maxx])
            best_u[miny:maxy, minx:maxx] = np.where(better, np.clip(u, -1.2, 1.2), best_u[miny:maxy, minx:maxx])
            arc_v = (i + t) / max(1, len(pts) - 1)
            best_v[miny:maxy, minx:maxx] = np.where(better, arc_v, best_v[miny:maxy, minx:maxx])
            best_rad[miny:maxy, minx:maxx] = np.where(better, rad, best_rad[miny:maxy, minx:maxx])
            is_root[miny:maxy, minx:maxx] = np.where(better, root_flag, is_root[miny:maxy, minx:maxx])
            curve_id[miny:maxy, minx:maxx] = np.where(better, cid, curve_id[miny:maxy, minx:maxx])

    mask = best_dist <= 0.0
    if not np.any(mask):
        return

    # Cylindrical upper-left lighting on bark (u=+1 is left/top lit side, u=-1 is right/bottom shadow)
    # Wait: verify normal sign! For trunk going UP (vy < 0), nx = -vy > 0 -> flipped so nx < 0 (left side)!
    # So on left side of trunk, dx < 0 => u > 0 => LIT!
    # For roots, we want top side (dy < 0) lit -> let's flip sign for roots.
    u_lit = np.where(is_root, -best_u, best_u)
    lit = u_lit * 0.72 + 0.02

    # Flowing bark ridge striations parallel to the trunk curve
    n_warp = (value_noise_2d(xx * 0.14, yy * 0.10, seed + 13) - 0.5) * 0.35
    ridge_phase = (best_u * 3.1 + n_warp * 1.8) * math.pi + np.sin(best_v * 14.0 + curve_id * 1.7) * 0.65
    ridges = np.sin(ridge_phase)
    # Secondary fine crack lines
    cracks = value_noise_2d(best_u * 7.5 + curve_id * 3.1, best_v * 22.0, seed + 71)
    lit += ridges * 0.24
    lit = np.where((cracks < 0.22) & (best_rad > 3.5), lit - 0.42, lit)

    # Bark knot
    if knot is not None:
        kx, ky, kr = knot
        kd = np.sqrt(((xx - kx) / kr) ** 2 + ((yy - ky) / (kr * 1.35)) ** 2)
        in_knot = mask & (kd < 1.1)
        lit = np.where(in_knot & (kd < 0.55), lit - 0.55, lit)
        lit = np.where(in_knot & (kd >= 0.55) & (kd < 0.85), lit + 0.22, lit)
        lit = np.where(in_knot & (kd >= 0.85), lit - 0.28, lit)

    # Heavy crown shadow falling down onto the upper trunk!
    shadow_edge = crown_shadow_y + np.sin(xx * 0.22 + seed) * 3.5 + (value_noise_2d(xx * 0.25, yy * 0.25, seed + 91) - 0.5) * 5.0
    under_crown = smoothstep(shadow_edge + 14.0, shadow_edge - 4.0, yy)
    lit -= under_crown * 0.65

    # Ground contact darkening along bottom 3 px of roots
    ground_ao = smoothstep(h - 7.0, h - 1.0, yy)
    lit -= ground_ao * 0.34

    # Sharp dark outline edge only on the shadowed right side and under roots
    shadow_rim = mask & (u_lit < -0.72) & (best_dist > -1.3)
    lit = np.where(shadow_rim, lit - 0.42, lit)

    # Quantize to bark ramp
    b = BAYER_4X4[yy.astype(np.int32) % 4, xx.astype(np.int32) % 4]
    n_c = len(ramp)
    scaled = np.clip((lit + 0.88) / 1.72, 0.0, 1.0) * (n_c - 1)
    idx = np.clip(np.floor(scaled + (b - 0.5) * 0.32).astype(np.int32), 0, n_c - 1)

    ramp_arr = np.array(ramp, dtype=np.uint8)
    canvas[mask, :3] = ramp_arr[idx[mask]]
    canvas[mask, 3] = 255


# ---------------------------------------------------------------------------
# 1. Trees: tree-1 .. tree-4 (160x176)
# ---------------------------------------------------------------------------

def build_tree_1() -> np.ndarray:
    """Classic wide spreading oak: S-curved trunk, broad lush multi-tiered crown, warm classic green."""
    w, h = 160, 176
    canvas = make_canvas(w, h)
    foliage = FOLIAGE_CLASSIC
    bark = BARK_WARM

    # Back deep canopy silhouette / deep dark-green interior gaps first
    back_clusters = [
        (78, 92, 34, 24, -0.58, 101),
        (46, 98, 28, 20, -0.45, 102),
        (114, 96, 30, 22, -0.72, 103),
        (60, 66, 32, 24, -0.35, 104),
        (100, 64, 32, 24, -0.58, 105),
        (80, 38, 28, 20, -0.30, 106),
        (36, 80, 20, 17, -0.25, 107),
        (126, 78, 20, 17, -0.62, 108),
    ]
    for cx, cy, rx, ry, gl, sd in back_clusters:
        draw_leaf_cluster(canvas, cx, cy, rx, ry, foliage, gl, sd, shade_bias=-0.28, cast_shadow_on_below=False)

    # Expressive S-curved trunk (visible height ~48px from bottom y=175 up to canopy overhang ~y=124)
    trunk = [
        (78, 173, 14.5),
        (80, 162, 10.5),
        (75, 148, 8.8),
        (79, 132, 8.2),
        (82, 114, 7.6),
        (77, 94, 5.5),
    ]
    branches = [
        [(79, 128, 6.2), (62, 115, 4.4), (44, 104, 2.8)],
        [(80, 122, 5.8), (100, 112, 4.2), (118, 100, 2.6)],
        [(78, 112, 4.5), (72, 92, 3.0)],
    ]
    roots = [
        [(74, 163, 6.8), (62, 171, 4.6), (48, 174.5, 2.2)],
        [(78, 166, 6.0), (70, 174, 3.8)],
        [(83, 164, 6.5), (96, 171, 4.5), (112, 174.5, 2.2)],
        [(81, 168, 5.4), (88, 174.5, 3.2)],
    ]
    draw_trunk_with_roots(canvas, trunk, branches, roots, bark, crown_shadow_y=122, seed=11, knot=(75, 146, 3.3))

    # Front overhanging lower shadow boughs (wrapping over top of trunk)
    mid_clusters = [
        (56, 114, 24, 15, -0.34, 201),
        (104, 112, 24, 16, -0.58, 202),
        (80, 110, 23, 16, -0.44, 203),
        (30, 96, 20, 15, -0.10, 204),
        (128, 94, 21, 16, -0.55, 205),
        (48, 86, 26, 18, 0.05, 206),
        (84, 86, 27, 19, -0.16, 207),
        (114, 84, 24, 18, -0.44, 208),
    ]
    for cx, cy, rx, ry, gl, sd in mid_clusters:
        draw_leaf_cluster(canvas, cx, cy, rx, ry, foliage, gl, sd, scallops=7)

    # Upper sculpted sunny dome clusters (bright yellow-green upper left!)
    top_clusters = [
        (38, 68, 21, 16, 0.28, 301),
        (66, 62, 25, 18, 0.26, 302),
        (98, 60, 24, 18, -0.06, 303),
        (122, 66, 18, 15, -0.28, 304),
        (56, 40, 22, 16, 0.42, 305),
        (84, 34, 24, 17, 0.30, 306),
        (108, 44, 19, 15, -0.04, 307),
        (72, 20, 17, 12, 0.50, 308),
        (46, 52, 16, 13, 0.44, 309),
        (92, 50, 18, 13, 0.14, 310),
        (66, 80, 19, 14, 0.22, 311),
        (34, 82, 15, 12, 0.20, 312),
    ]
    for cx, cy, rx, ry, gl, sd in top_clusters:
        draw_leaf_cluster(canvas, cx, cy, rx, ry, foliage, gl, sd, scallops=6)

    # Accent sunlit tip caps upper left
    caps = [
        (62, 26, 12, 9, 0.62, 401),
        (44, 46, 13, 10, 0.58, 402),
        (28, 68, 12, 9, 0.50, 403),
        (78, 42, 13, 10, 0.48, 404),
        (48, 72, 13, 10, 0.40, 405),
        (24, 92, 11, 9, 0.26, 406),
    ]
    for cx, cy, rx, ry, gl, sd in caps:
        draw_leaf_cluster(canvas, cx, cy, rx, ry, foliage, gl, sd, scallops=5, carve_interior=False)

    add_stray_leaf_sprigs(canvas, foliage, seed=501, count=72)
    return canvas


def build_tree_2() -> np.ndarray:
    """Tall stately broadleaf (rounded columnar elm/oak crown — clearly broadleaf, NOT a pine cone!)."""
    w, h = 160, 176
    canvas = make_canvas(w, h)
    foliage = FOLIAGE_COOL
    bark = BARK_DARK

    back = [
        (78, 100, 32, 22, -0.58, 1101),
        (50, 98, 22, 18, -0.40, 1102),
        (106, 98, 22, 18, -0.72, 1103),
        (78, 66, 32, 24, -0.45, 1104),
        (50, 68, 22, 18, -0.22, 1105),
        (106, 68, 22, 18, -0.60, 1106),
        (78, 34, 28, 20, -0.30, 1107),
        (64, 22, 18, 14, -0.10, 1108),
    ]
    for cx, cy, rx, ry, gl, sd in back:
        draw_leaf_cluster(canvas, cx, cy, rx, ry, foliage, gl, sd, shade_bias=-0.26, cast_shadow_on_below=False)

    trunk = [
        (80, 173, 13.5),
        (79, 161, 9.2),
        (76, 146, 7.8),
        (79, 128, 7.2),
        (81, 108, 6.2),
    ]
    branches = [
        [(78, 130, 5.2), (60, 116, 3.6), (48, 104, 2.4)],
        [(80, 124, 4.8), (98, 114, 3.4), (112, 104, 2.2)],
    ]
    roots = [
        [(75, 164, 5.8), (62, 172, 4.2), (51, 174.5, 2.2)],
        [(79, 167, 5.5), (75, 174.5, 3.4)],
        [(84, 164, 5.8), (96, 172, 4.0), (108, 174.5, 2.2)],
    ]
    draw_trunk_with_roots(canvas, trunk, branches, roots, bark, crown_shadow_y=124, seed=22)

    # Tall domed columnar broadleaf boughs (broad rounded shoulders and domed top!)
    tiers = [
        # Lower skirt (narrower than middle shoulders for classic tall broadleaf silhouette)
        (52, 112, 20, 14, -0.18, 1201),
        (80, 114, 23, 14, -0.44, 1202),
        (106, 110, 20, 14, -0.66, 1203),
        # Lower-mid broad waist
        (42, 92, 21, 16, 0.22, 1204),
        (70, 90, 25, 17, 0.02, 1205),
        (102, 90, 24, 17, -0.40, 1206),
        (118, 86, 16, 13, -0.60, 1207),
        # Upper-mid broad rounded shoulders
        (44, 66, 22, 17, 0.36, 1208),
        (74, 62, 26, 18, 0.14, 1209),
        (104, 64, 23, 17, -0.34, 1210),
        # Rounded broad domed crown (NOT a cone tip!)
        (54, 40, 22, 16, 0.48, 1211),
        (84, 38, 23, 16, 0.12, 1212),
        (106, 46, 17, 13, -0.26, 1213),
        (68, 22, 21, 14, 0.52, 1214),
        (90, 24, 18, 13, 0.16, 1215),
    ]
    for cx, cy, rx, ry, gl, sd in tiers:
        draw_leaf_cluster(canvas, cx, cy, rx, ry, foliage, gl, sd, scallops=6)

    caps = [
        (66, 20, 13, 9, 0.68, 1301),
        (52, 38, 13, 10, 0.60, 1302),
        (44, 62, 13, 10, 0.52, 1303),
        (42, 88, 12, 9, 0.44, 1304),
        (76, 38, 12, 9, 0.48, 1305),
    ]
    for cx, cy, rx, ry, gl, sd in caps:
        draw_leaf_cluster(canvas, cx, cy, rx, ry, foliage, gl, sd, scallops=5, carve_interior=False)

    add_stray_leaf_sprigs(canvas, foliage, seed=1501, count=66)
    return canvas


def build_tree_3() -> np.ndarray:
    """Gnarled leaning twin-lobe forest tree: bent right-to-left trunk, warm lime-green foliage."""
    w, h = 160, 176
    canvas = make_canvas(w, h)
    foliage = FOLIAGE_WARM
    bark = BARK_WARM

    back = [
        (56, 86, 30, 22, -0.35, 2101),
        (98, 66, 32, 24, -0.58, 2102),
        (118, 92, 22, 18, -0.74, 2103),
        (74, 52, 26, 20, -0.25, 2104),
        (36, 98, 20, 16, -0.22, 2105),
    ]
    for cx, cy, rx, ry, gl, sd in back:
        draw_leaf_cluster(canvas, cx, cy, rx, ry, foliage, gl, sd, shade_bias=-0.28, cast_shadow_on_below=False)

    # Strongly curved leaning trunk (sweeping left then arching up into twin forks!)
    trunk = [
        (96, 173, 14.0),
        (92, 161, 10.2),
        (78, 148, 8.6),
        (72, 134, 8.0),
        (82, 118, 7.6),
        (90, 96, 6.2),
    ]
    branches = [
        # Prominent left bough reaching over to support the lower left lobe
        [(76, 126, 6.2), (56, 114, 4.5), (38, 102, 2.8)],
        # Right upper fork
        [(84, 114, 5.6), (104, 102, 4.0), (118, 88, 2.5)],
        # Tiny broken stub on right bend for organic character
        [(76, 142, 3.6), (86, 139, 2.2)],
    ]
    roots = [
        [(90, 164, 6.4), (74, 171, 4.5), (58, 174.5, 2.2)],
        [(95, 166, 6.2), (90, 174.5, 3.8)],
        [(101, 164, 6.6), (114, 171, 4.6), (126, 174.5, 2.2)],
        [(84, 166, 5.0), (76, 174.5, 2.8)],
    ]
    draw_trunk_with_roots(canvas, trunk, branches, roots, bark, crown_shadow_y=124, seed=33, knot=(82, 134, 3.0))

    # Left lower sunlit lobe + higher right main lobe (clearly asymmetric twin silhouette!)
    clusters = [
        # Left lobe
        (32, 104, 20, 15, 0.14, 2201),
        (58, 100, 22, 16, 0.02, 2202),
        (44, 82, 23, 17, 0.34, 2203),
        (68, 76, 22, 16, 0.22, 2204),
        (30, 88, 16, 13, 0.36, 2205),
        # Connecting bridge / gap leaves
        (88, 96, 20, 14, -0.45, 2206),
        # Main higher right lobe
        (118, 92, 22, 16, -0.60, 2207),
        (98, 74, 25, 18, -0.18, 2208),
        (124, 70, 21, 16, -0.50, 2209),
        (82, 50, 24, 18, 0.28, 2210),
        (108, 48, 23, 18, -0.14, 2211),
        (128, 56, 16, 13, -0.36, 2212),
        (96, 30, 22, 16, 0.26, 2213),
        (114, 32, 16, 13, -0.10, 2214),
        (72, 38, 18, 14, 0.44, 2215),
    ]
    for cx, cy, rx, ry, gl, sd in clusters:
        draw_leaf_cluster(canvas, cx, cy, rx, ry, foliage, gl, sd, scallops=6)

    caps = [
        (34, 76, 13, 10, 0.54, 2301),
        (54, 66, 13, 10, 0.52, 2302),
        (72, 34, 13, 10, 0.60, 2303),
        (92, 26, 14, 10, 0.52, 2304),
        (24, 94, 10, 8, 0.42, 2305),
    ]
    for cx, cy, rx, ry, gl, sd in caps:
        draw_leaf_cluster(canvas, cx, cy, rx, ry, foliage, gl, sd, scallops=5, carve_interior=False)

    add_stray_leaf_sprigs(canvas, foliage, seed=2501, count=70)
    return canvas


def build_tree_4() -> np.ndarray:
    """Lush full rounded double-canopy tree with thick forked trunk and vivid sunlit yellow-green left crown."""
    w, h = 160, 176
    canvas = make_canvas(w, h)
    foliage = FOLIAGE_BRIGHT
    bark = BARK_DARK

    back = [
        (78, 102, 36, 24, -0.58, 3101),
        (42, 104, 24, 20, -0.42, 3102),
        (116, 104, 24, 20, -0.74, 3103),
        (52, 72, 28, 22, -0.30, 3104),
        (106, 72, 28, 22, -0.60, 3105),
        (78, 52, 30, 22, -0.32, 3106),
    ]
    for cx, cy, rx, ry, gl, sd in back:
        draw_leaf_cluster(canvas, cx, cy, rx, ry, foliage, gl, sd, shade_bias=-0.26, cast_shadow_on_below=False)

    # Sturdy forked trunk
    trunk = [
        (76, 173, 16.0),
        (78, 160, 11.8),
        (80, 146, 10.2),
        (78, 132, 9.5),
    ]
    branches = [
        [(77, 134, 7.6), (60, 118, 5.4), (44, 106, 3.2)],
        [(80, 134, 7.2), (98, 120, 5.0), (114, 108, 3.0)],
        [(79, 130, 6.2), (76, 106, 4.0)],
    ]
    roots = [
        [(70, 163, 7.2), (56, 171, 5.0), (42, 174.5, 2.4)],
        [(75, 167, 6.2), (68, 174.5, 3.8)],
        [(83, 164, 7.0), (96, 171, 4.8), (112, 174.5, 2.2)],
        [(79, 167, 5.8), (86, 174.5, 3.6)],
    ]
    draw_trunk_with_roots(canvas, trunk, branches, roots, bark, crown_shadow_y=124, seed=44, knot=(82, 150, 3.4))

    # Asymmetric organic cloud-like broadleaf mass (no horizontal stripes!)
    clusters = [
        # Lower overhang (higher on right, dipping lower left-center so fork peeks through)
        (28, 110, 20, 15, 0.04, 3201),
        (54, 108, 22, 15, -0.28, 3202),
        (86, 114, 21, 14, -0.52, 3203),
        (114, 108, 23, 15, -0.64, 3204),
        (134, 96, 17, 14, -0.70, 3205),
        # Lower-mid varied masses
        (36, 86, 25, 19, 0.28, 3206),
        (70, 84, 28, 20, -0.02, 3207),
        (106, 88, 25, 18, -0.44, 3208),
        (126, 74, 19, 16, -0.56, 3209),
        # Asymmetric tall upper-left dome + tucked lower right crest
        (48, 60, 26, 20, 0.42, 3210),
        (82, 56, 29, 21, 0.14, 3211),
        (112, 62, 22, 17, -0.34, 3212),
        (60, 38, 24, 18, 0.50, 3213),
        (92, 42, 22, 16, 0.08, 3214),
        (70, 24, 19, 14, 0.54, 3215),
    ]
    for cx, cy, rx, ry, gl, sd in clusters:
        draw_leaf_cluster(canvas, cx, cy, rx, ry, foliage, gl, sd, scallops=7)

    caps = [
        (66, 30, 14, 10, 0.62, 3301),
        (46, 52, 15, 11, 0.56, 3302),
        (32, 76, 13, 10, 0.48, 3303),
        (56, 76, 13, 10, 0.40, 3304),
        (26, 100, 11, 9, 0.32, 3305),
    ]
    for cx, cy, rx, ry, gl, sd in caps:
        draw_leaf_cluster(canvas, cx, cy, rx, ry, foliage, gl, sd, scallops=5, carve_interior=False)

    add_stray_leaf_sprigs(canvas, foliage, seed=3501, count=76)
    return canvas


# ---------------------------------------------------------------------------
# 2. Bushes: bush-1.png, bush-2.png (96x48)
# ---------------------------------------------------------------------------

def build_bush_1() -> np.ndarray:
    """Wide low double-hump dense leafy bush touching bottom edge."""
    w, h = 96, 48
    canvas = make_canvas(w, h)
    foliage = FOLIAGE_CLASSIC

    back = [
        (24, 38, 18, 12, -0.45, 4101),
        (50, 35, 22, 14, -0.58, 4102),
        (74, 38, 18, 12, -0.70, 4103),
    ]
    for cx, cy, rx, ry, gl, sd in back:
        draw_leaf_cluster(canvas, cx, cy, rx, ry, foliage, gl, sd, shade_bias=-0.28, cast_shadow_on_below=False)

    front = [
        (16, 40, 13, 10, 0.05, 4201),
        (34, 34, 15, 12, 0.16, 4202),
        (54, 36, 16, 12, -0.18, 4203),
        (74, 38, 14, 11, -0.48, 4204),
        (84, 43, 10, 8, -0.60, 4205),
        (28, 26, 13, 10, 0.42, 4206),
        (46, 22, 14, 11, 0.30, 4207),
        (66, 26, 13, 10, -0.14, 4208),
        (36, 42, 13, 9, -0.26, 4209),
        (60, 42, 13, 9, -0.46, 4210),
    ]
    for cx, cy, rx, ry, gl, sd in front:
        draw_leaf_cluster(canvas, cx, cy, rx, ry, foliage, gl, sd, scallops=6)

    caps = [
        (42, 16, 9, 7, 0.56, 4301),
        (24, 24, 9, 7, 0.50, 4302),
        (14, 34, 8, 6, 0.36, 4303),
    ]
    for cx, cy, rx, ry, gl, sd in caps:
        draw_leaf_cluster(canvas, cx, cy, rx, ry, foliage, gl, sd, scallops=5, carve_interior=False)

    add_stray_leaf_sprigs(canvas, foliage, seed=4401, count=36)
    # Dark grounded base strip so bush firmly sits flat on ground at y=47
    _ground_bottom_edge(canvas, foliage[0], foliage[1])
    return canvas


def build_bush_2() -> np.ndarray:
    """Compact taller asymmetric leafy shrub with crisp crest on upper-left."""
    w, h = 96, 48
    canvas = make_canvas(w, h)
    foliage = FOLIAGE_WARM

    back = [
        (32, 36, 19, 13, -0.40, 4501),
        (56, 36, 20, 14, -0.62, 4502),
        (72, 40, 15, 11, -0.72, 4503),
    ]
    for cx, cy, rx, ry, gl, sd in back:
        draw_leaf_cluster(canvas, cx, cy, rx, ry, foliage, gl, sd, shade_bias=-0.28, cast_shadow_on_below=False)

    front = [
        (20, 41, 12, 9, 0.08, 4601),
        (36, 30, 15, 12, 0.24, 4602),
        (58, 32, 16, 12, -0.18, 4603),
        (74, 39, 13, 10, -0.52, 4604),
        (30, 20, 13, 10, 0.44, 4605),
        (48, 17, 15, 11, 0.34, 4606),
        (64, 24, 13, 10, -0.22, 4607),
        (42, 42, 14, 9, -0.30, 4608),
        (62, 43, 13, 8, -0.50, 4609),
        (39, 11, 10, 7, 0.54, 4610),
    ]
    for cx, cy, rx, ry, gl, sd in front:
        draw_leaf_cluster(canvas, cx, cy, rx, ry, foliage, gl, sd, scallops=6)

    caps = [
        (38, 11, 9, 6, 0.62, 4701),
        (26, 20, 8, 6, 0.54, 4702),
        (20, 32, 8, 6, 0.42, 4703),
    ]
    for cx, cy, rx, ry, gl, sd in caps:
        draw_leaf_cluster(canvas, cx, cy, rx, ry, foliage, gl, sd, scallops=5, carve_interior=False)

    add_stray_leaf_sprigs(canvas, foliage, seed=4801, count=34)
    _ground_bottom_edge(canvas, foliage[0], foliage[1])
    return canvas


def _ground_bottom_edge(canvas: np.ndarray, c_dark: tuple[int, int, int], c_mid: tuple[int, int, int]) -> None:
    """Darken bottom 2 rows of opaque pixels slightly and ensure solid bottom-edge contact."""
    h, w, _ = canvas.shape
    alpha = canvas[:, :, 3] == 255
    # Copy lowest opaque pixels down to h-1 where within 3 px
    for x in range(w):
        ys = np.where(alpha[:, x])[0]
        if len(ys) > 0 and ys[-1] >= h - 4:
            for y in range(ys[-1] + 1, h):
                canvas[y, x] = (*c_dark, 255)
    # Darken bottom row
    for x in range(w):
        if canvas[h - 1, x, 3] == 255:
            canvas[h - 1, x, :3] = c_dark
        if canvas[h - 2, x, 3] == 255 and (x % 3 != 0):
            canvas[h - 2, x, :3] = c_mid


# ---------------------------------------------------------------------------
# 3. Grass tufts: tuft-1.png, tuft-2.png (64x28)
# ---------------------------------------------------------------------------

def draw_blade(
    canvas: np.ndarray,
    x0: float,
    y0: float,
    height: float,
    bend: float,
    base_w: float,
    ramp: list[tuple[int, int, int]],
    shade_offset: int = 0,
) -> None:
    """Paint a crisp curved tapered pixel grass blade from base (x0,y0) upwards."""
    h, w, _ = canvas.shape
    steps = max(24, int(height * 2.5))
    n_c = len(ramp)
    for s in range(steps + 1):
        t = s / steps  # 0 = base, 1 = tip
        cx = x0 + bend * (t ** 1.65)
        cy = y0 - height * t + abs(bend) * 0.14 * (t ** 2.3)
        half_w = base_w * (1.0 - t * 0.96)
        ix0 = int(round(cx - half_w * 0.5))
        ix1 = int(round(cx + half_w * 0.5))
        iy = int(round(cy))
        if not (0 <= iy < h):
            continue
        for ix in range(ix0, ix1 + 1):
            if not (0 <= ix < w):
                continue
            # Light along height: dark base -> vivid mid -> bright yellow-green tip
            # Slight upper-left highlight on left side of wider blades
            side_boost = 0.08 if (ix == ix0 and ix1 > ix0) else (-0.06 if (ix == ix1 and ix1 > ix0) else 0.0)
            val = t * (n_c - 1) + shade_offset + side_boost * 4.0
            ci = int(np.clip(round(val), 0, n_c - 1))
            canvas[iy, ix] = (*ramp[ci], 255)


def build_tuft(seed: int, style: int) -> np.ndarray:
    """64x28 standing tall grass blades, bright tips, dark base."""
    w, h = 64, 28
    canvas = make_canvas(w, h)
    rng = random.Random(seed)
    ramp = TUFT_RAMP

    if style == 1:
        # Lush wide fan clump
        back_blades = [
            (11, 27, 13, -7, 2.4), (16, 27, 18, -6, 2.8), (22, 27, 21, -4, 3.0),
            (28, 27, 24, -1, 3.0), (34, 27, 23, 2, 3.0), (40, 27, 20, 5, 2.8),
            (46, 27, 17, 8, 2.6), (52, 27, 12, 9, 2.2),
        ]
        front_blades = [
            (8, 27, 9, -6, 2.0), (14, 27, 15, -8, 2.6), (20, 27, 22, -5, 2.8),
            (26, 27, 25, -2, 3.0), (31, 27, 26, 1, 2.8), (37, 27, 22, 4, 2.8),
            (43, 27, 18, 7, 2.5), (49, 27, 14, 8, 2.3), (55, 27, 9, 6, 1.9),
            (24, 27, 16, 3, 2.2), (35, 27, 14, -4, 2.1),
        ]
    else:
        # Asymmetric twin-spray clump (bigger left tuft, smaller right tuft, clean V gap — no crossing loop!)
        back_blades = [
            (8, 27, 11, -7, 2.2), (14, 27, 19, -5, 2.8), (20, 27, 25, -2, 3.0),
            (26, 27, 21, 3, 2.7),
            (40, 27, 14, -2, 2.4), (46, 27, 20, 2, 2.8), (52, 27, 16, 6, 2.5),
            (57, 27, 10, 6, 2.0),
        ]
        front_blades = [
            (11, 27, 15, -7, 2.5), (17, 27, 23, -4, 2.8), (23, 27, 26, 0, 3.0),
            (28, 27, 17, 4, 2.5), (32, 27, 11, 2, 2.0),
            (42, 27, 12, -1, 2.2), (45, 27, 18, 2, 2.6), (50, 27, 19, 5, 2.6),
            (55, 27, 13, 7, 2.2),
            (18, 27, 13, -1, 2.1), (48, 27, 11, 1, 2.0),
        ]

    for x0, y0, bh, bend, bw in back_blades:
        draw_blade(canvas, x0 + rng.uniform(-0.5, 0.5), y0, bh, bend, bw, ramp, shade_offset=-2)
    for x0, y0, bh, bend, bw in front_blades:
        draw_blade(canvas, x0 + rng.uniform(-0.5, 0.5), y0, bh, bend, bw, ramp, shade_offset=0)

    # Tiny dark root cushion linking bottom blades firmly to y=27
    xs_touch = np.where(canvas[27, :, 3] == 255)[0]
    if len(xs_touch) > 0:
        for x in range(int(xs_touch[0]), int(xs_touch[-1]) + 1):
            if canvas[26, x, 3] == 255 or canvas[27, x, 3] == 255:
                canvas[27, x] = (*ramp[0], 255)
    return canvas


# ---------------------------------------------------------------------------
# 4. Rocks: rock-1.png, rock-2.png (48x32)
# ---------------------------------------------------------------------------

def _point_in_poly(x: np.ndarray, y: np.ndarray, poly: list[tuple[float, float]]) -> np.ndarray:
    inside = np.zeros(x.shape, dtype=bool)
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        cond = ((y1 > y) != (y2 > y)) & (x < (x2 - x1) * (y - y1) / ((y2 - y1) + 1e-9) + x1)
        inside ^= cond
    return inside


def _dist_to_segment(x: np.ndarray, y: np.ndarray, a: tuple[float, float], b: tuple[float, float]) -> np.ndarray:
    vx = b[0] - a[0]
    vy = b[1] - a[1]
    l2 = vx * vx + vy * vy + 1e-9
    t = np.clip(((x - a[0]) * vx + (y - a[1]) * vy) / l2, 0.0, 1.0)
    dx = x - (a[0] + vx * t)
    dy = y - (a[1] + vy * t)
    return np.sqrt(dx * dx + dy * dy)


def _draw_rock_body(
    canvas: np.ndarray,
    silhouette: list[tuple[float, float]],
    facets: list[tuple[list[tuple[float, float]], int]],
    cracks: list[tuple[tuple[float, float], tuple[float, float]]],
    moss_caps: list[tuple[float, float, float, float]],
    seed: int,
) -> None:
    h, w, _ = canvas.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    mask = _point_in_poly(xx, yy, silhouette)
    if not np.any(mask):
        return

    # Base fill mid-dark
    idx_map = np.full((h, w), 3, dtype=np.int32)
    for poly, tone in facets:
        fm = mask & _point_in_poly(xx, yy, poly)
        idx_map[fm] = tone

    # Subtle stone grain (clean pixel-art facets, minimal speckles)
    n = value_noise_2d(xx * 0.38, yy * 0.38, seed + 19)
    idx_map = np.where(mask & (n > 0.84), np.minimum(len(ROCK_RAMP) - 1, idx_map + 1), idx_map)
    idx_map = np.where(mask & (n < 0.14), np.maximum(0, idx_map - 1), idx_map)

    # Crisp edge bevel highlight along top-left & dark border on bottom-right
    # Compute interior distance by checking 4-neighbors
    erode_ul = np.zeros_like(mask)
    erode_dr = np.zeros_like(mask)
    for dx, dy in ((-1, 0), (0, -1)):
        shifted = np.roll(np.roll(mask, -dy, axis=0), -dx, axis=1)
        erode_ul |= ~shifted
    for dx, dy in ((1, 0), (0, 1)):
        shifted = np.roll(np.roll(mask, -dy, axis=0), -dx, axis=1)
        erode_dr |= ~shifted
    idx_map = np.where(mask & erode_ul & (yy < h - 7), np.minimum(len(ROCK_RAMP) - 1, idx_map + 1), idx_map)
    idx_map = np.where(mask & erode_dr, np.maximum(0, idx_map - 2), idx_map)

    # Carve crisp dark fracture cracks
    for a, b in cracks:
        d = _dist_to_segment(xx, yy, a, b)
        idx_map = np.where(mask & (d < 0.75), np.maximum(0, idx_map - 3), idx_map)

    # Write stone pixels
    r_arr = np.array(ROCK_RAMP, dtype=np.uint8)
    canvas[mask, :3] = r_arr[np.clip(idx_map[mask], 0, len(ROCK_RAMP) - 1)]
    canvas[mask, 3] = 255

    # Clinging upper moss patches
    for mx, my, mrx, mry in moss_caps:
        d = np.sqrt(((xx - mx) / mrx) ** 2 + ((yy - my) / mry) ** 2)
        mn = value_noise_2d(xx * 0.65, yy * 0.65, seed + 88) - 0.5
        mm = mask & (d + mn * 0.55 < 1.0)
        if np.any(mm):
            mlit = (-(xx - mx) / mrx * 0.4 - (yy - my) / mry * 0.8 + (mn * 0.6))
            mi = np.clip(np.round((mlit + 0.7) / 1.45 * (len(MOSS_RAMP) - 1)).astype(np.int32), 0, len(MOSS_RAMP) - 1)
            m_arr = np.array(MOSS_RAMP, dtype=np.uint8)
            canvas[mm, :3] = m_arr[mi[mm]]

    # Lush mossy foot creeping up bottom 4-7 px across rock base (and firmly touching y=h-1!)
    _ground_bottom_edge(canvas, MOSS_RAMP[0], MOSS_RAMP[1])
    rng = random.Random(seed + 200)
    m_arr = np.array(MOSS_RAMP, dtype=np.uint8)
    for x in range(w):
        ys = np.where(canvas[:, x, 3] == 255)[0]
        if len(ys) == 0:
            continue
        bot = int(ys[-1])
        if bot < h - 5:
            continue
        mh = int(round(3.6 + 2.2 * math.sin(x * 0.45 + seed) + 1.4 * math.cos(x * 1.1)))
        mh = max(3, min(7, mh))
        # Slight upward moss blade spikes
        if rng.random() < 0.35:
            mh = min(8, mh + 1)
        # Cast dark moss shadow band right above moss
        sh_y = bot - mh
        if 0 <= sh_y < h and canvas[sh_y, x, 3] == 255:
            canvas[sh_y, x, :3] = ROCK_RAMP[1]
        for y in range(max(0, bot - mh + 1), bot + 1):
            if canvas[y, x, 3] == 0:
                continue
            t = (bot - y) / max(1, mh)  # 0 at bottom, 1 at top edge
            light_x = (1.0 - x / w) * 1.6
            mi = int(np.clip(round(t * 3.6 + light_x + (rng.random() - 0.5) * 0.45), 0, len(MOSS_RAMP) - 1))
            canvas[y, x, :3] = m_arr[mi]


def build_rock_1() -> np.ndarray:
    """Broad angular boulder + small companion side stone with mossy foot."""
    w, h = 48, 32
    canvas = make_canvas(w, h)

    # Small companion stone behind-right (extends to y=32 so raster hits y=31 cleanly!)
    sub_sil = [(32, 32), (34, 21), (41, 18), (46, 22), (46, 32)]
    sub_facets = [
        ([(33, 22), (41, 18), (42, 23), (36, 24)], 5),
        ([(33, 22), (36, 24), (36, 32), (32, 32)], 3),
        ([(41, 18), (46, 22), (46, 32), (36, 32), (36, 24), (42, 23)], 1),
    ]
    _draw_rock_body(canvas, sub_sil, sub_facets, [], [(39, 20, 3.8, 2.0)], seed=5101)

    # Main chunky faceted boulder
    sil = [
        (3, 32), (4, 21), (10, 11), (20, 6), (31, 8), (37, 16), (39, 32)
    ]
    facets = [
        # Bright sunlit top-left shelf
        ([(10, 11), (20, 6), (26, 11), (17, 15)], 6),
        # Upper-left lit face
        ([(4, 21), (10, 11), (17, 15), (15, 25), (3, 26)], 5),
        # Top-center flat bevel
        ([(20, 6), (31, 8), (29, 14), (26, 11)], 4),
        # Broad front neutral face
        ([(17, 15), (26, 11), (29, 14), (31, 26), (15, 25)], 3),
        # Right steep shadow face
        ([(29, 14), (31, 8), (37, 16), (39, 32), (31, 26)], 1),
        # Lower dark skirt
        ([(3, 26), (15, 25), (31, 26), (39, 32), (3, 32)], 2),
    ]
    cracks = [
        ((17, 15), (15, 25)),
        ((26, 11), (29, 14)),
        ((21, 18), (25, 23)),
    ]
    _draw_rock_body(canvas, sil, facets, cracks, [(16, 10, 6.0, 2.8)], seed=5102)
    return canvas


def build_rock_2() -> np.ndarray:
    """Taller slightly tilted peaked boulder with crisp slanted top shelf & mossy foot."""
    w, h = 48, 32
    canvas = make_canvas(w, h)

    sil = [
        (7, 32), (8, 19), (14, 9), (23, 3), (32, 6), (38, 17), (41, 32)
    ]
    facets = [
        # Crisp bright peak bevel
        ([(14, 9), (23, 3), (27, 9), (20, 13)], 7),
        # Sunlit left ridge
        ([(8, 19), (14, 9), (20, 13), (17, 25), (7, 26)], 5),
        # Upper-right sloped face
        ([(23, 3), (32, 6), (33, 14), (27, 9)], 4),
        # Central front chisel face
        ([(20, 13), (27, 9), (33, 14), (29, 25), (17, 25)], 3),
        # Deep shadowed right flank
        ([(33, 14), (32, 6), (38, 17), (41, 32), (29, 25)], 1),
        # Lower undercut base
        ([(7, 26), (17, 25), (29, 25), (41, 32), (7, 32)], 2),
    ]
    cracks = [
        ((20, 13), (17, 25)),
        ((27, 9), (33, 14)),
        ((23, 17), (27, 20)),
        ((11, 21), (15, 22)),
    ]
    _draw_rock_body(canvas, sil, facets, cracks, [(13, 13, 4.5, 2.5), (21, 5, 4.2, 2.0)], seed=5201)
    return canvas


# ---------------------------------------------------------------------------
# 5. Ground: ground.png (256x256, fully opaque, seamlessly tileable XY)
# ---------------------------------------------------------------------------

def build_ground() -> np.ndarray:
    """
    Quiet, deep saturated grass seen from straight above.
    Base around #3f8f2c with patches of #57a832 and #2f7526.
    Only quiet blade marks — no flowers, no stones.
    Mathematically seamless in both X and Y.
    """
    w, h = 256, 256
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

    # Multi-octave periodic value noise (periods divide 256 seamlessly!)
    n1 = periodic_value_noise(xx / 64.0, yy / 64.0, 4, 4, seed=6001)
    n2 = periodic_value_noise(xx / 32.0, yy / 32.0, 8, 8, seed=6002)
    n3 = periodic_value_noise(xx / 16.0, yy / 16.0, 16, 16, seed=6003)
    n4 = periodic_value_noise(xx / 8.0, yy / 8.0, 32, 32, seed=6004)
    n_micro = periodic_value_noise(xx / 4.0, yy / 4.0, 64, 64, seed=6005)

    height_f = n1 * 0.44 + n2 * 0.28 + n3 * 0.16 + n4 * 0.08 + n_micro * 0.04
    # Normalize around 0.5
    height_f = (height_f - 0.5) * 1.45 + 0.5

    # Clean, rich saturated pixel-art grass palette anchored on requested hexes:
    # #2f7526 (dark patch), #3f8f2c (base), #57a832 (light patch)
    grass_ramp = [
        hex_rgb("#266322"),  # 0 subtle deep hollow
        hex_rgb("#2f7526"),  # 1 dark patch (requested)
        hex_rgb("#378329"),  # 2 mid-dark transition
        hex_rgb("#3f8f2c"),  # 3 core base (requested)
        hex_rgb("#4b9c2f"),  # 4 mid-light transition
        hex_rgb("#57a832"),  # 5 light patch (requested)
        hex_rgb("#63b438"),  # 6 soft sunlit highlight
    ]
    b = BAYER_4X4[yy.astype(np.int32) % 4, xx.astype(np.int32) % 4]
    idx_f = np.clip(height_f, 0.0, 1.0) * 5.0 + 0.45
    idx = np.clip(np.floor(idx_f + (b - 0.5) * 0.24).astype(np.int32), 0, 5)

    arr = np.zeros((h, w, 4), dtype=np.uint8)
    g_arr = np.array(grass_ramp, dtype=np.uint8)
    arr[:, :, :3] = g_arr[idx]
    arr[:, :, 3] = 255

    # Scatter quiet wrapped grass-blade tick marks (no flowers, no stones)
    rng = random.Random(6100)
    placed: list[tuple[int, int]] = []
    target_marks = 210
    attempts = 0
    while len(placed) < target_marks and attempts < 6000:
        attempts += 1
        mx = rng.randrange(w)
        my = rng.randrange(h)
        # Keep quiet minimum distance (toroidal)
        ok = True
        for px, py in placed[-80:]:
            dx = min(abs(mx - px), w - abs(mx - px))
            dy = min(abs(my - py), h - abs(my - py))
            if dx * dx + dy * dy < 13 * 13:
                ok = False
                break
        if not ok:
            continue
        placed.append((mx, my))

        local_idx = int(idx[my, mx])
        kind = rng.choice(("v_light", "v_dark", "pair_dark", "single_light", "triple_soft"))

        def put(ox: int, oy: int, tone: int) -> None:
            px = (mx + ox) % w
            py = (my + oy) % h
            ti = int(np.clip(tone, 0, len(grass_ramp) - 1))
            arr[py, px, :3] = grass_ramp[ti]

        if kind == "v_light":
            put(0, 0, local_idx - 2)
            put(-1, -1, local_idx + 1)
            put(1, -1, local_idx + 1)
            if rng.random() < 0.55:
                put(0, -1, local_idx + 1)
        elif kind == "v_dark":
            put(0, 0, local_idx - 2)
            put(-1, -1, local_idx - 1)
            put(1, -2, local_idx - 1)
        elif kind == "pair_dark":
            put(0, 0, local_idx - 2)
            put(2, 0, local_idx - 2)
            put(0, -1, local_idx - 1)
            put(3, -1, local_idx - 1)
        elif kind == "single_light":
            put(0, 0, local_idx - 2)
            put(0, -1, local_idx + 1)
            put(1, -2, local_idx + 1)
        else:
            put(0, 0, local_idx - 2)
            put(1, 0, local_idx - 2)
            put(-1, -1, local_idx + 1)
            put(0, -2, local_idx + 1)
            put(2, -1, local_idx + 1)

    return arr


# ---------------------------------------------------------------------------
# 6. Sky: sky.png (512x160, fully opaque, tileable left-right)
# ---------------------------------------------------------------------------

def build_sky() -> np.ndarray:
    """
    Vivid blue (#1f9be8) at top to light cyan at bottom.
    Big white cumulus clouds with light blue shade.
    Mathematically tileable left-right (X). No land, no buildings.
    """
    w, h = 512, 160
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

    sky_ramp = [
        hex_rgb("#1f9be8"),  # 0 requested vivid blue top
        hex_rgb("#2fa5ec"),  # 1
        hex_rgb("#43b1f0"),  # 2
        hex_rgb("#58bdf3"),  # 3
        hex_rgb("#6fcaf6"),  # 4
        hex_rgb("#88d7f9"),  # 5
        hex_rgb("#a2e4fb"),  # 6
        hex_rgb("#bceffd"),  # 7 light cyan bottom
    ]
    t = np.clip(yy / (h - 1.0), 0.0, 1.0)
    b = BAYER_4X4[yy.astype(np.int32) % 4, xx.astype(np.int32) % 4]
    # Gentle smooth ordered dither bands for authentic pixel-art sky
    s_idx = np.clip(np.floor(t * (len(sky_ramp) - 1) + (b - 0.5) * 0.65).astype(np.int32), 0, len(sky_ramp) - 1)

    arr = np.zeros((h, w, 4), dtype=np.uint8)
    sr_arr = np.array(sky_ramp, dtype=np.uint8)
    arr[:, :, :3] = sr_arr[s_idx]
    arr[:, :, 3] = 255

    # Cloud palette (generous crisp white cumulus tops -> soft light blue underside shade)
    cloud_ramp = [
        hex_rgb("#8cc7ef"),  # 0 crisp cool belly shadow
        hex_rgb("#b0dbf7"),  # 1 light sky-blue shade
        hex_rgb("#d4eefc"),  # 2 pale ice-blue transition
        hex_rgb("#eef9ff"),  # 3 bright off-white
        hex_rgb("#ffffff"),  # 4 crisp sunlit white crown
    ]

    # Build wrapped cumulus banks as collections of puffs (cx, cy, rx, ry, bias)
    clouds: list[list[tuple[float, float, float, float, float]]] = [
        # Bank A (hero billowing cumulus centered around x=105)
        [
            (46, 114, 28, 17, -0.10),
            (72, 96, 32, 26, 0.14),
            (108, 68, 38, 36, 0.34),
            (144, 84, 34, 28, 0.08),
            (172, 108, 28, 18, -0.18),
            (104, 114, 48, 16, -0.20),
            (142, 116, 34, 15, -0.25),
        ],
        # Bank B (big cumulus straddling seam x=512/0 so wrapping is visibly seamless!)
        [
            (466, 108, 28, 18, -0.10),
            (494, 82, 34, 32, 0.24),
            (524, 94, 32, 25, 0.02),
            (550, 112, 24, 16, -0.20),
            (504, 116, 46, 15, -0.22),
        ],
        # Bank C (mid-right towering billowing cloud with sky gap from Bank A!)
        [
            (268, 112, 26, 16, -0.08),
            (294, 88, 34, 28, 0.24),
            (328, 58, 38, 34, 0.38),
            (362, 76, 34, 28, 0.12),
            (390, 102, 28, 20, -0.10),
            (332, 114, 54, 16, -0.24),
        ],
        # High small sunlit cumulus puff left
        [
            (196, 42, 17, 12, 0.22),
            (214, 36, 20, 15, 0.36),
            (232, 44, 15, 11, 0.06),
        ],
        # High small puff right
        [
            (414, 46, 17, 11, 0.18),
            (432, 40, 19, 14, 0.32),
            (448, 48, 14, 10, 0.02),
        ],
    ]

    # Periodic horizontal field so x=0 and x=511 wrap identically
    px_n = periodic_value_noise(xx / 16.0, yy / 16.0, 32, 16, seed=7001) - 0.5
    c_arr = np.array(cloud_ramp, dtype=np.uint8)

    for bank in clouds:
        field = np.full((h, w), 999.0, dtype=np.float32)
        puff_lit = np.zeros((h, w), dtype=np.float32)
        base_y = max(cy + ry * 0.62 for _, cy, _, ry, _ in bank)
        top_y = min(cy - ry for _, cy, _, ry, _ in bank)
        span_y = max(12.0, base_y - top_y)

        for cx, cy, rx, ry, lbias in bank:
            dx = xx - cx
            dx = (dx + w * 0.5) % w - w * 0.5
            dy = yy - cy
            d = np.sqrt((dx / rx) ** 2 + (dy / ry) ** 2) - 1.0 + px_n * 0.16
            better = d < field
            ll = (-dx / rx) * 0.42 + (-dy / ry) * 0.72 + lbias
            puff_lit = np.where(better, ll, puff_lit)
            field = np.where(better, d, field)

        # Gentle scalloped flat cumulus base (not ruler-straight!)
        scallop = np.sin(xx * 0.09 + top_y) * 2.2
        flat_cut = (yy - base_y + scallop + px_n * 4.5) / 6.5
        field = np.maximum(field, flat_cut)
        mask = field <= 0.0
        if not np.any(mask):
            continue

        # Generous fluffy pure-white upper ~65%, thinner light-blue cushion along bottom ~35%!
        v_rel = (yy - top_y) / span_y  # 0 top -> 1 bottom
        lit = (1.0 - v_rel) * 0.92 + puff_lit * 0.34 + px_n * 0.14
        belly = smoothstep(0.68, 0.98, v_rel)
        lit -= belly * 0.64
        crown = (field > -0.24) & (puff_lit > 0.10) & (v_rel < 0.76)
        lit = np.where(crown, lit + 0.36, lit)

        scaled = np.clip((lit + 0.02) / 0.88, 0.0, 1.0) * (len(cloud_ramp) - 1)
        ci = np.clip(np.floor(scaled + (b - 0.5) * 0.28).astype(np.int32), 0, len(cloud_ramp) - 1)
        arr[mask, :3] = c_arr[ci[mask]]

    return arr


# ---------------------------------------------------------------------------
# Verification & overview sheet
# ---------------------------------------------------------------------------

EXPECTED = {
    "tree-1.png": (160, 176, True),
    "tree-2.png": (160, 176, True),
    "tree-3.png": (160, 176, True),
    "tree-4.png": (160, 176, True),
    "bush-1.png": (96, 48, True),
    "bush-2.png": (96, 48, True),
    "tuft-1.png": (64, 28, True),
    "tuft-2.png": (64, 28, True),
    "rock-1.png": (48, 32, True),
    "rock-2.png": (48, 32, True),
    "ground.png": (256, 256, False),
    "sky.png": (512, 160, False),
}


def verify_all() -> bool:
    ok = True
    print("=== Programmatic Asset Checks ===")
    for name, (ew, eh, is_cutout) in EXPECTED.items():
        path = os.path.join(OUT_DIR, name)
        img = Image.open(path).convert("RGBA")
        arr = np.array(img)
        h, w, _ = arr.shape
        alphas = np.unique(arr[:, :, 3])
        issues = []

        if (w, h) != (ew, eh):
            issues.append(f"size {w}x{h} != {ew}x{eh}")

        if is_cutout:
            if not set(alphas.tolist()).issubset({0, 255}):
                issues.append(f"bad alpha values: {alphas.tolist()[:10]}")
            if not np.any(arr[h - 1, :, 3] == 255):
                issues.append("does NOT touch bottom edge")
            opaque_rgb = arr[arr[:, :, 3] == 255][:, :3]
            n_colors = len(np.unique(opaque_rgb, axis=0))
            if n_colors > 48:
                issues.append(f"colors {n_colors} > 48")
            # Check bounding box
            ys, xs = np.where(arr[:, :, 3] == 255)
            extra = f"colors={n_colors:2d}/48, bbox=({xs.min()},{ys.min()})..({xs.max()},{ys.max()}), bottom_px={(arr[h-1,:,3]==255).sum()}"
        else:
            if not (len(alphas) == 1 and alphas[0] == 255):
                issues.append(f"not fully opaque: alphas={alphas.tolist()[:10]}")
            rgb = arr[:, :, :3].reshape(-1, 3)
            n_colors = len(np.unique(rgb, axis=0))
            # Check tile seams (mean abs diff between opposite borders vs median interior step)
            lr_diff = float(np.mean(np.abs(arr[:, 0, :3].astype(float) - arr[:, -1, :3].astype(float))))
            int_x = float(np.mean(np.abs(arr[:, :-1, :3].astype(float) - arr[:, 1:, :3].astype(float))))
            tb_diff = float(np.mean(np.abs(arr[0, :, :3].astype(float) - arr[-1, :, :3].astype(float))))
            int_y = float(np.mean(np.abs(arr[:-1, :, :3].astype(float) - arr[1:, :, :3].astype(float))))
            if name == "ground.png":
                # Warn if border diff is much higher than interior adjacent diff
                if lr_diff > max(8.0, int_x * 2.2):
                    issues.append(f"X seam spike: border={lr_diff:.2f} vs interior={int_x:.2f}")
                if tb_diff > max(8.0, int_y * 2.2):
                    issues.append(f"Y seam spike: border={tb_diff:.2f} vs interior={int_y:.2f}")
                extra = f"colors={n_colors}, X_seam={lr_diff:.2f}(int {int_x:.2f}), Y_seam={tb_diff:.2f}(int {int_y:.2f})"
            else:
                if lr_diff > max(8.0, int_x * 2.5):
                    issues.append(f"X seam spike: border={lr_diff:.2f} vs interior={int_x:.2f}")
                extra = f"colors={n_colors}, X_seam={lr_diff:.2f}(int {int_x:.2f})"

        status = "PASS" if not issues else "FAIL"
        if issues:
            ok = False
        print(f"  [{status}] {name:12s} {w:3d}x{h:<3d} | {extra}" + (f" | ISSUES: {'; '.join(issues)}" if issues else ""))
    return ok


def build_overview() -> None:
    """
    Build overview.png: all cut-outs on a dark background at 1:1 pixel scale,
    plus tiled seam checks for sky (2x1) and ground (2x2), and a quick
    layered forest-edge mockup band so we can judge ref5 look & cohesion!
    """
    bg = (22, 24, 30, 255)
    cw, ch = 1080, 920
    sheet = Image.new("RGBA", (cw, ch), bg)
    draw = ImageDraw.Draw(sheet)

    def paste_with_label(name: str, x: int, y: int, scale: int = 1) -> None:
        img = Image.open(os.path.join(OUT_DIR, name)).convert("RGBA")
        if scale > 1:
            img = img.resize((img.width * scale, img.height * scale), Image.Resampling.NEAREST)
        # Subtle baseline guide
        draw.line([(x - 4, y + img.height), (x + img.width + 4, y + img.height)], fill=(65, 72, 86, 255), width=1)
        sheet.alpha_composite(img, (x, y))
        draw.text((x, y + img.height + 5), f"{name} ({img.width // scale}x{img.height // scale})", fill=(205, 212, 224, 255))

    draw.text((20, 10), "BOUNDLESS REMASTER - CLEARING PIXEL ART OVERVIEW (1:1 native pixels on dark background)", fill=(235, 240, 248, 255))

    # Row 1: 4 trees at 1:1
    tx = 24
    for i in range(1, 5):
        paste_with_label(f"tree-{i}.png", tx, 38)
        tx += 176
    # Bushes, tufts, rocks at 1:1 AND 2x inset on right
    paste_with_label("bush-1.png", 734, 42)
    paste_with_label("bush-2.png", 848, 42)
    paste_with_label("tuft-1.png", 734, 122)
    paste_with_label("tuft-2.png", 814, 122)
    paste_with_label("rock-1.png", 894, 118)
    paste_with_label("rock-2.png", 956, 118)

    # Row 1b right: 2x magnified bushes/tufts/rocks for crisp pixel inspection
    draw.text((734, 174), "2x zoom detail:", fill=(150, 162, 180, 255))
    paste_with_label("bush-1.png", 734, 194, scale=2)
    paste_with_label("bush-2.png", 734, 312, scale=2)
    paste_with_label("tuft-1.png", 938, 194, scale=2)
    paste_with_label("tuft-2.png", 938, 272, scale=2)
    paste_with_label("rock-1.png", 938, 350, scale=2)
    paste_with_label("rock-2.png", 938, 436, scale=2)

    # Row 2: Sky tiled 2x horizontally (seam right at x=512+24=536)
    draw.text((24, 244), "sky.png tiled 2x horizontally (512x160 x 2, seam marked with faint top/bottom ticks):", fill=(205, 212, 224, 255))
    sky = Image.open(os.path.join(OUT_DIR, "sky.png")).convert("RGBA")
    sheet.alpha_composite(sky, (24, 264))
    sheet.alpha_composite(sky, (24 + 512, 264))
    # Tiny seam tick marks outside image
    draw.line([(24 + 512, 258), (24 + 512, 263)], fill=(255, 196, 80, 255))
    draw.line([(24 + 512, 425), (24 + 512, 430)], fill=(255, 196, 80, 255))
    # Crop rightmost edge right side of sheet so canvas stays compact
    # Wait: sky 2x is 1024px wide -> fits in 1080! (24 + 1024 = 1048)

    # Wait: fix overlap with 2x zoom detail on right! Move sky below y=430 or move 2x zoom right below trees!
    # Let's do a super clean non-overlapping layout right below.
    sheet = Image.new("RGBA", (1100, 960), bg)
    draw = ImageDraw.Draw(sheet)

    def place(name: str, x: int, y: int, scale: int = 1, label: str | None = None) -> None:
        img = Image.open(os.path.join(OUT_DIR, name)).convert("RGBA")
        ow, oh = img.size
        if scale > 1:
            img = img.resize((ow * scale, oh * scale), Image.Resampling.NEAREST)
        draw.line([(x - 4, y + img.height), (x + img.width + 4, y + img.height)], fill=(65, 72, 86, 255), width=1)
        sheet.alpha_composite(img, (x, y))
        txt = label if label is not None else f"{name} ({ow}x{oh})"
        draw.text((x, y + img.height + 4), txt, fill=(205, 212, 224, 255))

    draw.text((24, 12), "BOUNDLESS REMASTER - CLEARING PIXEL ART OVERVIEW (1:1 native pixels on dark background)", fill=(235, 240, 248, 255))

    # Row 1: Trees 1..4 at 1:1
    tx = 24
    for i in range(1, 5):
        place(f"tree-{i}.png", tx, 36)
        tx += 174

    # Right side of Row 1: Bushes, tufts, rocks at 1:1
    place("bush-1.png", 738, 40)
    place("bush-2.png", 860, 40)
    place("tuft-1.png", 738, 122)
    place("tuft-2.png", 838, 122)
    place("rock-1.png", 738, 178)
    place("rock-2.png", 860, 178)

    # Row 2: Sky tiled 2x horizontally (seam at x=24+512=536)
    draw.text((24, 242), "sky.png tiled 2x horizontally (seam tick in amber at x=512):", fill=(205, 212, 224, 255))
    sheet.alpha_composite(sky, (24, 260))
    sheet.alpha_composite(sky, (24 + 512, 260))
    draw.line([(24 + 512, 254), (24 + 512, 259)], fill=(255, 196, 80, 255))
    draw.line([(24 + 512, 421), (24 + 512, 426)], fill=(255, 196, 80, 255))

    # Row 3 left: ground.png tiled 2x2 (512x512 scaled down? No, keep 1:1 -> 256x256 + 256x256 in 440? Make canvas taller!)
    # We'll show ground 2x2 at 1:1 (512x512) on the left and a battle-edge mockup + 2x zoom sprites on the right!
    ground = Image.open(os.path.join(OUT_DIR, "ground.png")).convert("RGBA")
    draw.text((24, 438), "ground.png tiled 2x2 (1:1 pixels, seam ticks in amber):", fill=(205, 212, 224, 255))
    gx, gy = 24, 456
    sheet.alpha_composite(ground, (gx, gy))
    sheet.alpha_composite(ground, (gx + 256, gy))
    sheet.alpha_composite(ground, (gx, gy + 256))
    sheet.alpha_composite(ground, (gx + 256, gy + 256))
    draw.line([(gx + 256, gy - 5), (gx + 256, gy - 1)], fill=(255, 196, 80, 255))
    draw.line([(gx + 256, gy + 513), (gx + 256, gy + 517)], fill=(255, 196, 80, 255))
    draw.line([(gx - 5, gy + 256), (gx - 1, gy + 256)], fill=(255, 196, 80, 255))
    draw.line([(gx + 513, gy + 256), (gx + 517, gy + 256)], fill=(255, 196, 80, 255))

    # Wait: gy+512 = 968 -> extend height to 1000
    full = Image.new("RGBA", (1100, 1000), bg)
    full.alpha_composite(sheet, (0, 0))
    # Redraw bottom 256px of ground properly (since 960 cropped bottom 8px)
    full.alpha_composite(ground, (gx, gy + 256))
    full.alpha_composite(ground, (gx + 256, gy + 256))
    d2 = ImageDraw.Draw(full)
    d2.line([(gx + 256, gy + 513), (gx + 256, gy + 517)], fill=(255, 196, 80, 255))

    # Row 3 right top: 2x magnified cut-out details
    d2.text((560, 438), "2x zoom detail (bushes, tufts, rocks):", fill=(205, 212, 224, 255))
    def place_on(name: str, x: int, y: int, scale: int) -> None:
        img = Image.open(os.path.join(OUT_DIR, name)).convert("RGBA")
        ow, oh = img.size
        img = img.resize((ow * scale, oh * scale), Image.Resampling.NEAREST)
        d2.line([(x - 2, y + img.height), (x + img.width + 2, y + img.height)], fill=(65, 72, 86, 255))
        full.alpha_composite(img, (x, y))
        d2.text((x, y + img.height + 3), f"{name} 2x", fill=(180, 190, 205, 255))

    place_on("bush-1.png", 560, 456, 2)
    place_on("bush-2.png", 772, 456, 2)
    place_on("tuft-1.png", 560, 574, 2)
    place_on("tuft-2.png", 706, 574, 2)
    place_on("rock-1.png", 854, 566, 2)
    place_on("rock-2.png", 966, 566, 2)

    # Row 3 right bottom: Quick layered forest clearing mockup (1:1 pixels!)
    mx, my, mw, mh = 560, 670, 512, 298
    d2.text((mx, my - 18), "Layered clearing mockup (sky + trees + bushes + rocks + tufts + ground):", fill=(205, 212, 224, 255))
    mock = Image.new("RGBA", (mw, mh), (0, 0, 0, 255))
    mock.alpha_composite(sky, (0, 0))
    # Horizon ground band
    ground_strip = ground.crop((0, 0, 256, 138))
    mock.alpha_composite(ground_strip, (0, 160))
    mock.alpha_composite(ground_strip, (256, 160))
    # Back trees
    t1 = Image.open(os.path.join(OUT_DIR, "tree-1.png")).convert("RGBA")
    t2 = Image.open(os.path.join(OUT_DIR, "tree-2.png")).convert("RGBA")
    t3 = Image.open(os.path.join(OUT_DIR, "tree-3.png")).convert("RGBA")
    t4 = Image.open(os.path.join(OUT_DIR, "tree-4.png")).convert("RGBA")
    b1 = Image.open(os.path.join(OUT_DIR, "bush-1.png")).convert("RGBA")
    b2 = Image.open(os.path.join(OUT_DIR, "bush-2.png")).convert("RGBA")
    r1 = Image.open(os.path.join(OUT_DIR, "rock-1.png")).convert("RGBA")
    r2 = Image.open(os.path.join(OUT_DIR, "rock-2.png")).convert("RGBA")
    u1 = Image.open(os.path.join(OUT_DIR, "tuft-1.png")).convert("RGBA")
    u2 = Image.open(os.path.join(OUT_DIR, "tuft-2.png")).convert("RGBA")

    mock.alpha_composite(t4, (-30, 6))
    mock.alpha_composite(t2, (110, 4))
    mock.alpha_composite(t1, (226, 8))
    mock.alpha_composite(t3, (358, 10))
    mock.alpha_composite(b1, (28, 148))
    mock.alpha_composite(b2, (170, 146))
    mock.alpha_composite(b1, (300, 150))
    mock.alpha_composite(b2, (410, 148))
    mock.alpha_composite(r1, (124, 174))
    mock.alpha_composite(r2, (362, 172))
    mock.alpha_composite(u1, (4, 186))
    mock.alpha_composite(u2, (80, 198))
    mock.alpha_composite(u1, (228, 190))
    mock.alpha_composite(u2, (426, 186))
    full.alpha_composite(mock, (mx, my))
    d2.rectangle([mx, my, mx + mw - 1, my + mh - 1], outline=(80, 90, 108, 255))

    full.save(os.path.join(OUT_DIR, "overview.png"), format="PNG")
    print(f"\nSaved overview.png ({full.width}x{full.height})")


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    save_rgba(build_tree_1(), "tree-1.png")
    save_rgba(build_tree_2(), "tree-2.png")
    save_rgba(build_tree_3(), "tree-3.png")
    save_rgba(build_tree_4(), "tree-4.png")
    save_rgba(build_bush_1(), "bush-1.png")
    save_rgba(build_bush_2(), "bush-2.png")
    save_rgba(build_tuft(seed=5010, style=1), "tuft-1.png")
    save_rgba(build_tuft(seed=5020, style=2), "tuft-2.png")
    save_rgba(build_rock_1(), "rock-1.png")
    save_rgba(build_rock_2(), "rock-2.png")
    save_rgba(build_ground(), "ground.png")
    save_rgba(build_sky(), "sky.png")

    ok = verify_all()
    build_overview()
    if not ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
