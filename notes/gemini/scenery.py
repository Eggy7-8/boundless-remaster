"""Generate and post-process original 2012 DS-style HD-2D pixel-art scenery.

Writes strictly inside this script's directory:
  - 6 far battle backdrops (1024x256, horizontally seamless, <=32 colors, alpha=255)
  - 5 top-down ground patches (256x256, ragged round mask, alpha in {0,255}, <=32 colors)
  - 4 ruined stone pillars (128x256, front view, alpha in {0,255}, <=32 colors)

12 assets are post-processed from raw image-generation outputs in RAW_DIR.
3 assets (background-snow, ground-water, pillar-4) are drawn procedurally here
because the image generator hit quota / 503 capacity errors.
"""

from __future__ import annotations

from collections import deque
from pathlib import Path
import math
import random

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
RAW_DIR = Path(
    r"C:\Users\blake\.t3\userdata\providers\antigravity"
    r"\ac0a3dfd6dddb20962cecff6ee5fe65e19d3923be20e52c5ab52ff877f7e4c32"
    r"\antigravity-acp\brain\27013345-ef14-4b8a-9828-83901ec275df"
)

BAYER_4X4 = [
    [0, 8, 2, 10],
    [12, 4, 14, 6],
    [3, 11, 1, 9],
    [15, 7, 13, 5],
]


# ---------------------------------------------------------------------------
# Color / pixel helpers
# ---------------------------------------------------------------------------

def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp_rgb(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = clamp(t)
    return (
        int(round(lerp(c1[0], c2[0], t))),
        int(round(lerp(c1[1], c2[1], t))),
        int(round(lerp(c1[2], c2[2], t))),
    )


def lum(rgb: tuple[int, int, int]) -> float:
    return 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]


def quantize_opaque_rgba(
    img: Image.Image,
    max_colors: int = 32,
    dither: bool = False,
    preserve_greens: int = 0,
    preserve_warm: int = 0,
) -> Image.Image:
    """Quantize only opaque pixels of an RGBA image to <= max_colors RGB values.

    Optionally reserves palette slots for minority green (moss/vines) or warm
    (moonlight/stars) pixels so median-cut never washes them into greys/blues.
    """
    rgba = img.convert("RGBA")
    w, h = rgba.size
    alpha = rgba.getchannel("A")
    a_bytes = alpha.tobytes()

    rgb_px = rgba.convert("RGB").load()
    opaque_coords: list[tuple[int, int]] = []
    opaque_rgb: list[tuple[int, int, int]] = []
    green_rgb: list[tuple[int, int, int]] = []
    warm_rgb: list[tuple[int, int, int]] = []

    for y in range(h):
        row = y * w
        for x in range(w):
            if a_bytes[row + x] >= 128:
                c = rgb_px[x, y]
                opaque_coords.append((x, y))
                opaque_rgb.append(c)
                if preserve_greens and c[1] > c[2] + 10 and c[1] >= c[0] - 4:
                    green_rgb.append(c)
                elif preserve_warm and c[0] > 180 and c[1] > 175 and c[0] >= c[2] + 6:
                    warm_rgb.append(c)

    if not opaque_rgb:
        return Image.new("RGBA", (w, h), (0, 0, 0, 0))

    def pick_palette(samples: list[tuple[int, int, int]], k: int) -> list[tuple[int, int, int]]:
        if not samples or k <= 0:
            return []
        strip = Image.new("RGB", (len(samples), 1))
        strip.putdata(samples)
        q = strip.quantize(colors=k, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        raw_pal = q.getpalette() or []
        used = sorted({b for b in q.tobytes()})
        out_c = []
        for idx in used:
            out_c.append((raw_pal[idx * 3], raw_pal[idx * 3 + 1], raw_pal[idx * 3 + 2]))
        return out_c[:k]

    g_pal = pick_palette(green_rgb, preserve_greens)
    w_pal = pick_palette(warm_rgb, preserve_warm)
    reserved = g_pal + w_pal
    # Deduplicate reserved
    seen: set[tuple[int, int, int]] = set()
    uniq_res: list[tuple[int, int, int]] = []
    for c in reserved:
        if c not in seen:
            seen.add(c)
            uniq_res.append(c)

    base_k = max(2, max_colors - len(uniq_res))
    base_pal = pick_palette(opaque_rgb, base_k)
    full_pal = list(uniq_res)
    for c in base_pal:
        if c not in seen and len(full_pal) < max_colors:
            seen.add(c)
            full_pal.append(c)

    # Map every opaque pixel to nearest palette color (fast cached lookup)
    nearest_cache: dict[tuple[int, int, int], tuple[int, int, int]] = {}
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    o_px = out.load()
    for (x, y), c in zip(opaque_coords, opaque_rgb):
        mapped = nearest_cache.get(c)
        if mapped is None:
            r, g, b = c
            best = full_pal[0]
            best_d = 1 << 30
            for pr, pg, pb in full_pal:
                dr = r - pr
                dg = g - pg
                db = b - pb
                d = 2 * dr * dr + 4 * dg * dg + 3 * db * db
                if d < best_d:
                    best_d = d
                    best = (pr, pg, pb)
            mapped = best
            nearest_cache[c] = mapped
        o_px[x, y] = (mapped[0], mapped[1], mapped[2], 255)
    return out


def make_horizontal_tileable(img: Image.Image, blend_width: int = 84) -> Image.Image:
    """Make an RGB image horizontally seamless using periodic half-shift cosine crossfade."""
    rgb = img.convert("RGB")
    w, h = rgb.size
    bw = min(blend_width, w // 4)
    src = rgb.load()
    dst_img = Image.new("RGB", (w, h))
    dst = dst_img.load()

    # Copy base shifted by W//2 so original outer edges meet in the center.
    # Actually crossfade near x=0/W directly while keeping interior intact:
    # Build two overlapped regions from a mirrored offset? No, pure periodic overlap:
    # Keep [bw .. w-bw] intact; blend right edge tail into left edge head symmetrically.
    half = bw
    for y in range(h):
        for x in range(w):
            dst[x, y] = src[x, y]

    # Blend region centered at the wrap boundary (x = w-half .. w-1 and x = 0 .. half-1).
    # Shift so the seam is in [0 .. 2*half-1].
    shifted = Image.new("RGB", (w, h))
    spx = shifted.load()
    for y in range(h):
        for x in range(w):
            # Take original right end and left start, blend smoothly with cosine.
            if x < half:
                t = 0.5 + 0.5 * (x / float(half))  # 0.5 at seam -> 1.0 at x=half
                w_right = 0.5 * (1.0 + math.cos(math.pi * (t - 0.5) * 2.0)) * 0.5
                # Simpler symmetric weight: at x=0 weight is 0.5 left + 0.5 right; at x=half weight is 1.0 left.
                alpha = 0.5 + 0.5 * math.sin((x / float(half)) * (math.pi / 2.0))
                p_l = src[x, y]
                p_r = src[(w - half) + x, y]
                # Crossfade p_r fading out as x moves right into interior
                spx[x, y] = lerp_rgb(p_r, p_l, alpha)
            elif x >= w - half:
                dist = (w - 1) - x  # 0 at right edge, half-1 moving left
                # At x=w-1 (dist=0), match x=0 smoothly!
                idx_l = (w - half) + (half - 1 - dist)  # wait simpler:
                u = (x - (w - half)) / float(half)  # 0 at w-half -> 1 at w
                # At u=0 -> pure src[x,y] (right interior); at u=1 -> matches x=0 blend (0.5 L + 0.5 R)
                alpha = 0.5 * math.sin((1.0 - u) * (math.pi / 2.0)) + 0.5
                p_r = src[x, y]
                p_l = src[x - (w - half), y]
                spx[x, y] = lerp_rgb(p_l, p_r, alpha)
            else:
                spx[x, y] = src[x, y]
    return shifted


def make_horizontal_tileable_periodic(img: Image.Image, overlap: int = 96) -> Image.Image:
    """Create a strictly seamless periodic tile by overlapping an extended strip."""
    rgb = img.convert("RGB")
    w, h = rgb.size
    ov = min(overlap, w // 3)
    body_w = w - ov
    src = rgb.load()
    out = Image.new("RGB", (body_w, h))
    dst = out.load()

    for y in range(h):
        for x in range(body_w):
            if x < ov:
                # Smooth S-curve crossfade from right tail (x + body_w) into left head (x)
                t = (x + 0.5) / float(ov)
                s = 0.5 - 0.5 * math.cos(math.pi * t)
                c_right = src[x + body_w, y]
                c_left = src[x, y]
                dst[x, y] = lerp_rgb(c_right, c_left, s)
            else:
                dst[x, y] = src[x, y]
    return out


# ---------------------------------------------------------------------------
# Periodic noise helpers for procedural assets
# ---------------------------------------------------------------------------

def hash2(ix: int, iy: int, seed: int) -> float:
    n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return n / 4294967295.0


def periodic_value_noise(x: float, y: float, px: int, py: int, seed: int) -> float:
    """Smooth value noise periodic in x (period px) and y (period py)."""
    ix = math.floor(x)
    iy = math.floor(y)
    fx = x - ix
    fy = y - iy
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)

    x0 = ix % px
    x1 = (ix + 1) % px
    y0 = iy % py
    y1 = (iy + 1) % py

    a = hash2(x0, y0, seed)
    b = hash2(x1, y0, seed)
    c = hash2(x0, y1, seed)
    d = hash2(x1, y1, seed)
    return lerp(lerp(a, b, ux), lerp(c, d, ux), uy)


def periodic_fbm(x: float, y: float, base_px: int, base_py: int, octaves: int, seed: int) -> float:
    total = 0.0
    amp = 0.5
    norm = 0.0
    freq = 1
    for o in range(octaves):
        total += amp * periodic_value_noise(x * freq, y * freq, base_px * freq, base_py * freq, seed + o * 97)
        norm += amp
        amp *= 0.5
        freq *= 2
    return total / norm


def worley_periodic(x: float, y: float, cells: int, seed: int) -> tuple[float, float]:
    """Return (d1, d2) distances to nearest two Worley points, periodic over [0, cells)."""
    gx = math.floor(x)
    gy = math.floor(y)
    d1 = 99.0
    d2 = 99.0
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cx = (gx + dx) % cells
            cy = (gy + dy) % cells
            px = gx + dx + 0.15 + 0.70 * hash2(cx, cy, seed)
            py = gy + dy + 0.15 + 0.70 * hash2(cx, cy, seed + 511)
            dist = math.hypot(px - x, py - y)
            if dist < d1:
                d2 = d1
                d1 = dist
            elif dist < d2:
                d2 = dist
    return d1, d2


# ---------------------------------------------------------------------------
# Backdrops: process generated 1344x756 -> 512x128 native -> 1024x256 (2x)
# ---------------------------------------------------------------------------

def process_generated_backdrop(
    filename: str,
    crop_box: tuple[int, int, int, int],
    overlap: int,
    max_colors: int = 32,
    preserve_warm: int = 0,
) -> Image.Image:
    raw = Image.open(RAW_DIR / filename).convert("RGB")
    cropped = raw.crop(crop_box)
    # Create strictly seamless periodic tile by overlapping tail onto head.
    tile = make_horizontal_tileable_periodic(cropped, overlap=overlap)
    # Downscale cleanly to native 512x128 DS pixel grid, then quantize <= 32 colors, upscale 2x NEAREST.
    native = tile.resize((512, 128), Image.Resampling.LANCZOS)
    native_rgba = quantize_opaque_rgba(
        native, max_colors=max_colors, dither=False, preserve_warm=preserve_warm
    )
    return native_rgba.resize((1024, 256), Image.Resampling.NEAREST)


def build_background_snow() -> Image.Image:
    """Procedurally draw an organic 2012 DS alpine mountain backdrop (512x128 -> 1024x256).

    All features wrap strictly periodically in x so left/right edges tile seamlessly.
    Uses multi-octave jagged ridgelines, Z-sorted overlapping mountain massifs with diagonal
    snow/rock strata, fluffy sunlit cumulus cloud banks, and branching frosted evergreens.
    """
    w, h = 512, 128

    sky_band = [
        (72, 110, 166),
        (92, 134, 190),
        (116, 162, 212),
        (148, 192, 228),
        (182, 218, 240),
        (216, 238, 248),
    ]
    cloud_hi = (250, 252, 255)
    cloud_mid = (224, 236, 246)
    cloud_sh = (182, 202, 224)

    far_lit = (226, 238, 248)
    far_mid = (186, 208, 230)
    far_sh = (140, 166, 202)
    far_deep = (118, 144, 184)

    mid_hi = (246, 250, 254)
    mid_lit = (224, 236, 248)
    mid_mid = (186, 208, 232)
    mid_sh = (120, 148, 188)
    mid_deep = (82, 108, 152)
    rock_hi = (106, 122, 152)
    rock_mid = (82, 98, 128)
    rock_sh = (58, 74, 106)

    pine_lit = (168, 202, 224)
    pine_mid = (90, 124, 158)
    pine_dark = (52, 76, 110)

    mist_1 = (226, 240, 250)
    mist_2 = (206, 226, 244)
    mist_3 = (184, 210, 234)

    img = Image.new("RGB", (w, h), sky_band[0])
    px = img.load()

    # 1. Dithered sky gradient with gentle upper-left sunlight glow (periodic in x).
    for y in range(h):
        for x in range(w):
            t = clamp(y / 84.0)
            dx = min(abs(x - 104), w - abs(x - 104))
            glow = max(0.0, 1.0 - math.hypot(dx / 155.0, (y - 16.0) / 58.0))
            t = clamp(t + glow * 0.25)
            pos = t * (len(sky_band) - 1)
            idx = int(pos)
            frac = pos - idx
            if idx >= len(sky_band) - 1:
                px[x, y] = sky_band[-1]
            else:
                thr = (BAYER_4X4[y % 4][x % 4] + 0.5) / 16.0
                px[x, y] = sky_band[idx + 1] if frac > thr else sky_band[idx]

    # Exact integer periods for cloud noise too
    def cloud_n(x: int, y: int, px_p: int, seed: int) -> float:
        return periodic_value_noise(x * px_p / float(w), y / 5.0, px_p, 26, seed)

    # 2. Fluffy multi-puff DS cumulus cloud banks (upper-left lit).
    cloud_banks = [
        [(62, 34, 16, 11), (82, 28, 20, 14), (105, 31, 18, 12), (126, 36, 15, 9), (44, 38, 12, 7)],
        [(238, 38, 14, 9), (256, 31, 18, 13), (278, 34, 16, 11), (296, 39, 13, 8)],
        [(396, 32, 16, 11), (418, 24, 22, 15), (442, 29, 18, 12), (464, 35, 14, 9), (378, 37, 12, 7)],
    ]
    for puffs in cloud_banks:
        # Compute flat cloud bottom for natural cumulus layering
        base_y = max(cy + ry // 2 for _, cy, _, ry in puffs)
        # First pass: shadow silhouette
        for cx, cy, rx, ry in puffs:
            for dy in range(-ry, ry + 1):
                y = cy + dy
                if y < 0 or y > base_y or y >= h:
                    continue
                for dx in range(-rx, rx + 1):
                    x = (cx + dx) % w
                    n = cloud_n(x, y, 72, 91)
                    if math.hypot(dx / rx, dy / ry) <= 0.96 + (n - 0.5) * 0.28:
                        px[x, y] = cloud_sh if dy > 0 else cloud_mid
        # Second pass: lit upper-left crowns
        for cx, cy, rx, ry in puffs:
            for dy in range(-ry, int(ry * 0.45) + 1):
                y = cy + dy
                if y < 0 or y > base_y - 2 or y >= h:
                    continue
                for dx in range(-rx, int(rx * 0.72) + 1):
                    x = (cx + dx) % w
                    n = cloud_n(x, y, 84, 113)
                    off_d = math.hypot((dx + rx * 0.16) / (rx * 0.88), (dy + ry * 0.18) / (ry * 0.84))
                    if off_d <= 0.92 + (n - 0.5) * 0.26:
                        if dy < -ry * 0.15 or dx < -rx * 0.15:
                            px[x, y] = cloud_hi
                        else:
                            px[x, y] = cloud_mid

    # 3. Organic jagged alpine massif renderer (each peak drawn individually in Z-order).
    def paint_massif_layer(
        ridge_base_y: float,
        amp1: float,
        amp2: float,
        seed: int,
        lit_col: tuple[int, int, int],
        mid_col: tuple[int, int, int],
        sh_col: tuple[int, int, int],
        deep_col: tuple[int, int, int],
        rock_cols: tuple[tuple[int, int, int], tuple[int, int, int], tuple[int, int, int]] | None,
        snowline_fade_y: int,
        fade_col: tuple[int, int, int],
        hero_peaks: list[tuple[int, float, float]],
    ) -> list[float]:
        # Build smooth-jagged periodic heightfield (exact integer periods for 100% seamless wrap!)
        hs = [0.0] * w
        for x in range(w):
            tx = x / float(w)
            n1 = 1.0 - abs(periodic_fbm(tx * 6.0, 0.2, 6, 4, 4, seed) * 2.0 - 1.0)
            n2 = 1.0 - abs(periodic_fbm(tx * 16.0, 0.7, 16, 4, 3, seed + 37) * 2.0 - 1.0)
            base_val = (n1 ** 1.45) * amp1 + (n2 ** 1.3) * amp2
            for p_x, p_h, p_w in hero_peaks:
                d = x - p_x
                if d > w / 2:
                    d -= w
                elif d < -w / 2:
                    d += w
                if abs(d) < p_w:
                    u = 1.0 - abs(d) / p_w
                    # Smoothbell taper at edges so ZERO vertical cliff cuts appear!
                    bell = u * u * (3.0 - 2.0 * u)
                    crag = (periodic_fbm(tx * 32.0, 0.4, 32, 4, 3, seed + p_x) - 0.5) * 7.0
                    base_val = max(base_val, (p_h + crag) * bell)
            hs[x] = ridge_base_y - base_val

        # Compute smoothed local peaks for curved natural ridgelines (no vertical cuts!)
        crests = []
        for x in range(w):
            if all(hs[x] <= hs[(x + dx) % w] for dx in range(-6, 7)):
                crests.append(x)

        for x in range(w):
            top = max(8, int(round(hs[x])))
            slope = (hs[(x + 3) % w] - hs[(x - 3) % w]) / 6.0
            broad_slope = (hs[(x + 12) % w] - hs[(x - 12) % w]) / 24.0

            for y in range(top, h):
                depth = y - top
                if y >= snowline_fade_y + 10:
                    px[x, y] = fade_col
                    continue
                tx = x / float(w)
                bend = (
                    periodic_value_noise(tx * 24.0, y / 10.0, 24, 16, seed + 211) - 0.5
                ) * 0.65
                # Smooth diagonal face shading using blended local + broad slope (zero vertical cuts!)
                face = slope * 2.1 + broad_slope * 3.4 + bend - (depth * 0.008)
                strata = periodic_fbm(tx * 40.0 + depth * 0.008, y / 7.0, 40, 18, 2, seed + 313)
                sub_ridge = math.sin(2.0 * math.pi * (x - y * 0.65) / w * 18.0 + strata * 3.2)

                if y >= snowline_fade_y:
                    t = (y - snowline_fade_y) / 10.0
                    if t > (BAYER_4X4[y % 4][x % 4] + 0.5) / 16.0:
                        px[x, y] = fade_col
                        continue

                if face < -0.55:
                    # Sunlit upper-left alpine snow face
                    if rock_cols and strata > 0.72 and depth > 9 and depth < 38 and sub_ridge < -0.25:
                        px[x, y] = rock_cols[0]
                    elif depth <= 3 or sub_ridge > 0.20:
                        px[x, y] = lit_col
                    else:
                        px[x, y] = mid_col
                elif face < 0.75:
                    # Soft transition bevel near ridge
                    if rock_cols and strata > 0.70 and depth > 8:
                        px[x, y] = rock_cols[1]
                    elif depth <= 2:
                        px[x, y] = lit_col
                    elif (x + y) % 2 == 0 and face < 0.15:
                        px[x, y] = mid_col
                    else:
                        px[x, y] = sh_col
                else:
                    # Cool periwinkle/indigo shadow slope with exposed diagonal crags
                    if rock_cols and strata > 0.64 and depth > 8 and depth < 42:
                        px[x, y] = rock_cols[2] if sub_ridge < 0.0 else rock_cols[1]
                    elif depth > 18 and sub_ridge < -0.25:
                        px[x, y] = deep_col
                    else:
                        px[x, y] = sh_col
        return hs

    # Far pale misty alpine range
    paint_massif_layer(
        ridge_base_y=92.0,
        amp1=24.0,
        amp2=12.0,
        seed=501,
        lit_col=far_lit,
        mid_col=far_mid,
        sh_col=far_sh,
        deep_col=far_deep,
        rock_cols=None,
        snowline_fade_y=84,
        fade_col=mist_2,
        hero_peaks=[(48, 42, 72), (178, 48, 84), (328, 44, 78), (442, 38, 66)],
    )

    # Mid hero mountain range (strong upper-left illumination & dark craggy rock outcrops)
    mid_h = paint_massif_layer(
        ridge_base_y=102.0,
        amp1=20.0,
        amp2=11.0,
        seed=709,
        lit_col=mid_hi,
        mid_col=mid_lit,
        sh_col=mid_sh,
        deep_col=mid_deep,
        rock_cols=(rock_hi, rock_mid, rock_sh),
        snowline_fade_y=96,
        fade_col=mist_3,
        hero_peaks=[(92, 46, 86), (254, 52, 92), (398, 44, 80)],
    )

    # 4. Distant rolling snow foothills fading into layered icy mist
    hill_h = [
        98.0
        + 4.5 * math.sin(2.0 * math.pi * x / w * 3.0 + 0.5)
        + 2.2 * math.sin(2.0 * math.pi * x / w * 8.0 + 1.2)
        for x in range(w)
    ]
    for x in range(w):
        top = int(round(hill_h[x]))
        slope = hill_h[(x + 2) % w] - hill_h[(x - 2) % w]
        for y in range(top, h):
            d = y - top
            if d == 0:
                px[x, y] = mid_hi if slope < 0.08 else mid_mid
            elif d < 4:
                px[x, y] = mid_lit if slope < 0.05 else mid_mid
            elif d < 9:
                px[x, y] = mist_3
            else:
                px[x, y] = mist_2

    # 5. Tiered branching frosted evergreen trees (far horizon silhouettes, periodic x)
    rng = random.Random(2014)
    for _ in range(110):
        tx = rng.randrange(w)
        base_y = int(round(hill_h[tx])) + rng.randint(0, 7)
        tiers = rng.randint(3, 5)
        y_cur = base_y
        # tiny dark trunk
        for ty in range(y_cur - 1, y_cur + 2):
            if 0 <= ty < h - 9:
                px[tx % w, ty] = pine_dark
        for t in range(tiers):
            span = max(1, (tiers - t) + rng.randint(0, 1))
            th = 3
            for r in range(th):
                y = y_cur - t * 3 - r
                if y < 0 or y >= h - 9:
                    continue
                hw = max(0, span - r)
                for dx in range(-hw, hw + 1):
                    x = (tx + dx) % w
                    if dx < 0 or (r == th - 1 and dx <= 0):
                        px[x, y] = pine_lit if (t >= tiers - 2 or dx == -hw) else pine_mid
                    elif dx == 0:
                        px[x, y] = pine_mid
                    else:
                        px[x, y] = pine_dark
        # Snowy apex tip
        apex_y = y_cur - tiers * 3
        if 0 <= apex_y < h - 9:
            px[tx % w, apex_y] = pine_lit

    # 6. Soft layered icy valley mist along the bottom (zero foreground ground!)
    for y in range(106, h):
        for x in range(w):
            wave = math.sin(2.0 * math.pi * x / w * 4.0 + y * 0.22) * 1.6
            eff = y + wave
            if eff >= 121:
                px[x, y] = mist_1
            elif eff >= 115:
                t = (eff - 115.0) / 6.0
                thr = (BAYER_4X4[y % 4][x % 4] + 0.5) / 16.0
                px[x, y] = mist_1 if t > thr else mist_2
            elif eff >= 110:
                t = (eff - 110.0) / 5.0
                thr = (BAYER_4X4[y % 4][x % 4] + 0.5) / 16.0
                px[x, y] = mist_2 if t > thr else mist_3

    rgba = quantize_opaque_rgba(img, max_colors=28, dither=False)
    return rgba.resize((1024, 256), Image.Resampling.NEAREST)


# ---------------------------------------------------------------------------
# Ground patches: 128x128 native -> ragged round mask -> 256x256 (2x)
# ---------------------------------------------------------------------------

def build_ground_mask(kind: str, size: int = 128) -> Image.Image:
    """Create a crisp binary alpha mask for a ragged round top-down battle pad."""
    cx = cy = (size - 1) / 2.0
    mask = Image.new("L", (size, size), 0)
    mpx = mask.load()

    seed_map = {
        "grass": 11,
        "sand": 23,
        "cave": 37,
        "snow": 53,
        "water": 71,
    }
    seed = seed_map[kind]

    for y in range(size):
        for x in range(size):
            dx = x - cx
            dy = y - cy
            dist = math.hypot(dx, dy)
            angle = math.atan2(dy, dx)

            # Base circular silhouette (~51 px radius inside 128x128 -> generous clean margin)
            r = 50.5
            if kind == "grass":
                # Irregular organic leafy meadow lobes (no regular sawtooth gear spikes!)
                r += 3.2 * math.sin(angle * 4.0 + 0.7) + 2.4 * math.cos(angle * 7.0 - 0.5)
                r += 1.6 * math.sin(angle * 11.0 + 2.1)
                n1 = periodic_value_noise((angle + math.pi) * 3.0, 2.0, 19, 8, seed)
                n2 = periodic_value_noise((angle + math.pi) * 7.0, 5.0, 44, 12, seed + 17)
                r += (n1 - 0.5) * 8.5 + (n2 - 0.5) * 4.5
            elif kind == "sand":
                r += 3.0 * math.sin(angle * 5.0 + 0.8) + 2.0 * math.cos(angle * 9.0 + 1.4)
                n = periodic_value_noise((angle + math.pi) * 4.5, 1.5, 29, 8, seed)
                r += (n - 0.5) * 4.5
            elif kind == "cave":
                # Angular fractured stone slab edge
                r += 3.4 * math.sin(angle * 6.0 + 0.4) + 2.5 * math.cos(angle * 11.0 + 0.9)
                step_a = round(angle * 18.0 / math.pi) * (math.pi / 18.0)
                n = periodic_value_noise((step_a + math.pi) * 5.0, 2.0, 32, 8, seed)
                r += (n - 0.5) * 7.5
            elif kind == "snow":
                # Soft puffy drift lobes
                r += 3.2 * math.sin(angle * 6.0 - 0.5) + 2.6 * math.cos(angle * 10.0 + 0.2)
                n = periodic_value_noise((angle + math.pi) * 4.0, 1.0, 25, 8, seed)
                r += (n - 0.5) * 4.0
            else:  # water
                # Organic wavy puddle edge
                r += 3.2 * math.sin(angle * 5.0 + 1.2) + 2.4 * math.sin(angle * 11.0 - 0.8)
                n = periodic_value_noise((angle + math.pi) * 5.0, 1.0, 32, 8, seed)
                r += (n - 0.5) * 4.5

            if dist <= r:
                mpx[x, y] = 255

    # Only add tiny organic rim-attached chips/pebbles on cave/snow/water — no distant floating dots!
    rng = random.Random(seed + 900)
    if kind == "cave":
        for _ in range(5):
            a = rng.uniform(0, math.tau)
            rad = rng.uniform(52.5, 55.5)
            px_i = int(round(cx + math.cos(a) * rad))
            py_i = int(round(cy + math.sin(a) * rad))
            if 4 <= px_i < size - 4 and 4 <= py_i < size - 4:
                for oy in range(2):
                    for ox in range(2):
                        mpx[px_i + ox, py_i + oy] = 255
    elif kind == "grass":
        # Small clustered tufts tucked close to the scalloped lobes
        for _ in range(10):
            a = rng.uniform(0, math.tau)
            rad = rng.uniform(50.5, 53.0)
            px_i = int(round(cx + math.cos(a) * rad))
            py_i = int(round(cy + math.sin(a) * rad))
            if 4 <= px_i < size - 4 and 4 <= py_i < size - 4:
                mpx[px_i, py_i] = 255
                mpx[px_i + 1, py_i] = 255
                mpx[px_i, py_i - 1] = 255

    # Remove single isolated holes inside the main patch for crisp solidity.
    m_copy = mask.copy()
    cpx = m_copy.load()
    for y in range(1, size - 1):
        for x in range(1, size - 1):
            if cpx[x, y] == 0:
                neighbors = sum(
                    1
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                    if cpx[x + dx, y + dy] == 255
                )
                if neighbors >= 3:
                    mpx[x, y] = 255
    # Also remove tiny isolated detached specks (< 12 px) so edges look crisp and deliberate.
    visited = bytearray(size * size)
    for y in range(size):
        for x in range(size):
            idx = y * size + x
            if mpx[x, y] == 255 and not visited[idx]:
                comp: list[tuple[int, int]] = []
                q_c: deque[tuple[int, int]] = deque([(x, y)])
                visited[idx] = 1
                while q_c:
                    cx_i, cy_i = q_c.popleft()
                    comp.append((cx_i, cy_i))
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = cx_i + dx, cy_i + dy
                        if 0 <= nx < size and 0 <= ny < size:
                            nidx = ny * size + nx
                            if not visited[nidx] and mpx[nx, ny] == 255:
                                visited[nidx] = 1
                                q_c.append((nx, ny))
                if len(comp) < 12:
                    for rx, ry in comp:
                        mpx[rx, ry] = 0
    return mask


def apply_ground_patch_finish(
    tex_128: Image.Image,
    kind: str,
) -> Image.Image:
    """Mask top-down texture to ragged round shape with upper-left rim lighting and crisp edge."""
    size = 128
    mask = build_ground_mask(kind, size)
    mpx = mask.load()
    tpx = tex_128.convert("RGB").load()

    # Palette tint shifts for outer 1px outline, upper-left highlight, and lower-right shade.
    edge_styles = {
        "grass": ((42, 72, 34), 1.12, 0.80),
        "sand": ((142, 108, 62), 1.10, 0.84),
        "cave": ((26, 26, 36), 1.18, 0.72),
        "snow": ((104, 134, 170), 1.09, 0.80),
        "water": ((22, 88, 126), 1.16, 0.82),
    }
    outline_rgb, hi_mul, sh_mul = edge_styles[kind]

    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    opx = out.load()

    def is_opaque(x: int, y: int) -> bool:
        return 0 <= x < size and 0 <= y < size and mpx[x, y] == 255

    for y in range(size):
        for x in range(size):
            if not is_opaque(x, y):
                continue
            r, g, b = tpx[x, y]
            # Check if this pixel sits on the outer edge (4-neighbor touches transparency)
            n_up = is_opaque(x, y - 1)
            n_dn = is_opaque(x, y + 1)
            n_lt = is_opaque(x - 1, y)
            n_rt = is_opaque(x + 1, y)
            if not (n_up and n_dn and n_lt and n_rt):
                # Keep crisp hue-matched exterior pixel outline
                opx[x, y] = (*outline_rgb, 255)
                continue

            # Inner bevel pixel (2nd ring from exterior): light from upper left!
            e_ul = (not is_opaque(x, y - 2)) or (not is_opaque(x - 2, y))
            e_dr = (not is_opaque(x, y + 2)) or (not is_opaque(x + 2, y))
            if e_ul and not e_dr:
                r = min(255, int(round(r * hi_mul + (14 if kind == "water" else 6))))
                g = min(255, int(round(g * hi_mul + (18 if kind == "water" else 6))))
                b = min(255, int(round(b * hi_mul + (20 if kind == "water" else 4))))
            elif e_dr and not e_ul:
                r = int(round(r * sh_mul))
                g = int(round(g * sh_mul))
                b = int(round(b * sh_mul))

            opx[x, y] = (r, g, b, 255)

    # Quantize strictly to <= 32 opaque colors.
    quant = quantize_opaque_rgba(out, max_colors=30, dither=False)
    return quant.resize((256, 256), Image.Resampling.NEAREST)


def process_generated_ground(filename: str, kind: str, crop_box: tuple[int, int, int, int] | None = None) -> Image.Image:
    raw = Image.open(RAW_DIR / filename).convert("RGB")
    if crop_box is not None:
        raw = raw.crop(crop_box)
    # Downscale to native 128x128 pixel grid
    tex_128 = raw.resize((128, 128), Image.Resampling.BOX)
    return apply_ground_patch_finish(tex_128, kind)


def build_ground_water() -> Image.Image:
    """Procedurally draw a crisp 2012 DS top-down shallow turquoise water patch (128x128 -> 256x256).

    Uses domain-warped periodic ripples and soft curved organic caustics (no straight polygon webs!).
    """
    size = 128
    deep_1 = (24, 98, 152)
    deep_2 = (34, 128, 180)
    mid_1 = (50, 158, 204)
    mid_2 = (74, 188, 222)
    aqua = (122, 218, 238)
    foam = (188, 242, 250)
    spark = (236, 253, 255)

    tex = Image.new("RGB", (size, size), mid_1)
    px = tex.load()

    for y in range(size):
        for x in range(size):
            # Smooth domain warp gives organic flowing water movement!
            wx = (periodic_fbm(x / 24.0, y / 24.0, 6, 6, 3, 19) - 0.5) * 18.0
            wy = (periodic_fbm(x / 24.0 + 3.1, y / 24.0 + 1.7, 6, 6, 3, 47) - 0.5) * 18.0
            sx = x + wx
            sy = y + wy

            # Smooth sinusoidal depth pockets
            depth = periodic_fbm(sx / 34.0, sy / 34.0, 4, 4, 3, 61)
            # Organic curved caustic ribbons via intersecting warped sine interference (zero straight lines!)
            w1 = math.sin(sx * 0.24 + sy * 0.14 + depth * 4.2)
            w2 = math.sin(-sx * 0.16 + sy * 0.27 + wx * 0.20)
            w3 = math.sin(sx * 0.19 - sy * 0.21 + wy * 0.18 + 1.3)
            # Bright narrow crest bands where warped wave fields align softly
            ribbon_a = max(0.0, 1.0 - abs(w1 + w2) * 1.45)
            ribbon_b = max(0.0, 1.0 - abs(w2 + w3) * 1.55)
            caustic = max(ribbon_a * 0.92, ribbon_b * 0.80)

            ul_bias = ((size - x) + (size - y)) / (2.0 * size)
            # Subtle flowing ripple ridges biased slightly toward upper-left sunlight
            ripple = math.sin(x * 0.12 + y * 0.20 + wx * 0.25)

            if caustic > 0.82 and ul_bias > 0.36:
                px[x, y] = spark
            elif caustic > 0.66 and (w1 + w2 > -0.15):
                px[x, y] = foam
            elif caustic > 0.44:
                px[x, y] = aqua
            else:
                v = depth * 0.66 + (ripple * 0.5 + 0.5) * 0.24 + (ul_bias - 0.5) * 0.22
                if v < 0.34:
                    px[x, y] = deep_1
                elif v < 0.49:
                    px[x, y] = deep_2
                elif v < 0.64:
                    px[x, y] = mid_1
                else:
                    px[x, y] = mid_2

    # Subtle clustered pixel specular glints along upper-left wave crests
    rng = random.Random(2028)
    for _ in range(28):
        gx = rng.randint(18, 108)
        gy = rng.randint(18, 108)
        if gx + gy < 160 and px[gx, gy] in (aqua, foam):
            px[gx, gy] = spark
            if gx + 1 < size and px[gx + 1, gy] in (mid_2, aqua, foam):
                px[gx + 1, gy] = spark if rng.random() < 0.45 else foam

    return apply_ground_patch_finish(tex, "water")


# ---------------------------------------------------------------------------
# Pillars: 64x128 native -> 128x256 (2x)
# ---------------------------------------------------------------------------

def extract_pillar_from_white(filename: str) -> Image.Image:
    """Cleanly flood-fill out the flat pure white exterior and pack into 64x128 -> 128x256."""
    raw = Image.open(RAW_DIR / filename).convert("RGB")
    w, h = raw.size
    rpx = raw.load()

    # Flood-fill from all 4 border edges through near-white neutral pixels.
    is_bg = bytearray(w * h)
    q: deque[tuple[int, int]] = deque()

    def looks_white(rgb: tuple[int, int, int]) -> bool:
        r, g, b = rgb
        return min(r, g, b) >= 210 and (max(r, g, b) - min(r, g, b)) <= 32

    for x in range(w):
        for y in (0, h - 1):
            if looks_white(rpx[x, y]) and not is_bg[y * w + x]:
                is_bg[y * w + x] = 1
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if looks_white(rpx[x, y]) and not is_bg[y * w + x]:
                is_bg[y * w + x] = 1
                q.append((x, y))

    while q:
        x, y = q.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h:
                idx = ny * w + nx
                if not is_bg[idx] and looks_white(rpx[nx, ny]):
                    is_bg[idx] = 1
                    q.append((nx, ny))

    # Build clean RGBA and crop tightly to opaque bbox.
    rgba = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    opx = rgba.load()
    min_x, min_y, max_x, max_y = w, h, -1, -1
    for y in range(h):
        row = y * w
        for x in range(w):
            if not is_bg[row + x]:
                opx[x, y] = (*rpx[x, y], 255)
                if x < min_x:
                    min_x = x
                if x > max_x:
                    max_x = x
                if y < min_y:
                    min_y = y
                if y > max_y:
                    max_y = y

    cropped = rgba.crop((min_x, min_y, max_x + 1, max_y + 1))
    cw, ch = cropped.size

    # Fit nicely inside native 64x128 with clean transparent margins (bottom-anchored).
    target_w, target_h = 64, 128
    max_fit_w = 54
    max_fit_h = 114
    scale = min(max_fit_w / cw, max_fit_h / ch)
    nw = max(1, int(round(cw * scale)))
    nh = max(1, int(round(ch * scale)))

    # Premultiplied-alpha safe resize: separate mask so no white bleeds in.
    alpha_small = cropped.getchannel("A").resize((nw, nh), Image.Resampling.BILINEAR)
    # Infill transparent RGB with nearest opaque color before resizing RGB.
    rgb_clean = Image.new("RGB", (cw, ch), (34, 44, 58))
    cpx = cropped.load()
    rcpx = rgb_clean.load()
    for y in range(ch):
        for x in range(cw):
            if cpx[x, y][3] == 255:
                rcpx[x, y] = cpx[x, y][:3]
    rgb_small = rgb_clean.resize((nw, nh), Image.Resampling.BOX)

    canvas = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    px_off = (target_w - nw) // 2
    py_off = target_h - nh - 5  # anchor base nicely near bottom with clean margin

    apx = alpha_small.load()
    rspx = rgb_small.load()
    capx = canvas.load()
    for y in range(nh):
        for x in range(nw):
            if apx[x, y] >= 128:
                r, g, b = rspx[x, y]
                # Remove faint JPEG white halo pixels touching exterior
                capx[px_off + x, py_off + y] = (r, g, b, 255)

    # Strip any 1px ultra-bright fringe pixels on the outer edge (artifact of JPEG edge bleed).
    cp_copy = canvas.copy()
    ccpx = cp_copy.load()
    for y in range(1, target_h - 1):
        for x in range(1, target_w - 1):
            r, g, b, a = ccpx[x, y]
            if a == 255 and lum((r, g, b)) > 175:
                touches_bg = any(
                    ccpx[x + dx, y + dy][3] == 0
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                )
                if touches_bg:
                    capx[x, y] = (34, 44, 58, 255)

    quant = quantize_opaque_rgba(canvas, max_colors=28, dither=False, preserve_greens=6)
    return quant.resize((128, 256), Image.Resampling.NEAREST)


def build_pillar_4() -> Image.Image:
    """Procedurally draw ruined twin-tiered shifted-drum stone pillar (64x128 -> 128x256).

    Designed to sit cohesively alongside pillars 1-3: dark blue-grey stone, crisp dark
    pixel exterior outline, strong upper-left lighting, deep cracks, olive moss tufts.
    """
    w, h = 64, 128
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = canvas.load()

    # Palette matching pillars 1-3 (14 stone/outline + 6 moss = 20 colors total).
    outline = (22, 28, 40, 255)
    s_dark = (40, 50, 68, 255)
    s_mid_d = (56, 69, 90, 255)
    s_mid = (76, 92, 114, 255)
    s_mid_l = (98, 116, 138, 255)
    s_hi = (128, 148, 168, 255)
    s_spec = (160, 178, 196, 255)

    crack = (28, 36, 50, 255)

    m_dark = (44, 62, 32, 255)
    m_mid = (66, 94, 40, 255)
    m_hi = (98, 132, 48, 255)
    m_lit = (132, 162, 62, 255)

    def fill_cyl_block(x0: int, x1: int, y0: int, y1: int, top_cap: bool = False, notch_l: list[int] | None = None, notch_r: list[int] | None = None, seam_rows: tuple[int, ...] = ()) -> None:
        bw = max(1, x1 - x0)
        for y in range(y0, y1 + 1):
            xl = x0
            xr = x1
            if notch_l and y in notch_l:
                xl += 2 if (y % 2 == 0) else 1
            if notch_r and y in notch_r:
                xr -= 2 if (y % 2 == 1) else 1
            for x in range(xl, xr + 1):
                u = (x - xl) / float(max(1, xr - xl))
                # Cylindrical shading lit strongly from upper left
                if y in seam_rows:
                    c = crack if u > 0.25 else s_dark
                elif top_cap and y <= y0 + 2:
                    c = s_spec if u < 0.28 else (s_hi if u < 0.58 else s_mid)
                elif u < 0.10:
                    c = s_mid_l
                elif u < 0.26:
                    c = s_hi if y < y0 + 18 else s_mid_l
                elif u < 0.45:
                    c = s_mid_l if (y < y0 + 12) else s_mid
                elif u < 0.66:
                    c = s_mid
                elif u < 0.84:
                    c = s_mid_d
                else:
                    c = s_dark
                # Subtle horizontal top highlight on carved blocks
                if y == y0 + 1 and u < 0.72:
                    c = s_spec if u < 0.34 else s_hi
                if y == y1 and y not in seam_rows:
                    c = s_dark if u > 0.35 else s_mid_d
                # Slight DS pixel weathering variation
                n = hash2(x, y, 404)
                if c == s_mid and n > 0.88:
                    c = s_mid_l
                elif c == s_mid and n < 0.10:
                    c = s_mid_d
                elif c == s_mid_l and n < 0.08:
                    c = s_mid
                elif c == s_mid_d and n > 0.90:
                    c = s_mid
                elif c == s_dark and n < 0.12:
                    c = crack
                px[x, y] = c

    # 1. Heavy broad stepped pedestal base (y = 97 .. 121)
    fill_cyl_block(9, 54, 114, 121, top_cap=True, notch_l=[116, 117], seam_rows=())
    fill_cyl_block(12, 51, 106, 113, top_cap=True, notch_r=[109], seam_rows=())
    fill_cyl_block(15, 48, 99, 105, top_cap=True, seam_rows=())
    # Carved molding lip above pedestal
    fill_cyl_block(17, 46, 94, 98, top_cap=True, seam_rows=())

    # Vertical block joints in pedestal
    for y in range(114, 122):
        px[25, y] = crack
        px[41, y] = crack
    for y in range(106, 114):
        px[19, y] = crack
        px[34, y] = crack
    for y in range(99, 106):
        px[29, y] = crack
        px[43, y] = crack

    # 2. Lower thick drum shaft (centered, y = 59 .. 93)
    fill_cyl_block(
        18, 45, 59, 93,
        top_cap=False,
        notch_l=[71, 72, 73, 84, 85],
        notch_r=[66, 67, 79, 80],
        seam_rows=(76,),
    )
    # Recessed decorative horizontal band molding around y = 63..66
    for y in (62, 66):
        for x in range(18, 46):
            if px[x, y][3] == 255:
                px[x, y] = crack if x > 28 else s_dark
    for x in range(18, 46):
        if px[x, 63][3] == 255:
            px[x, 63] = s_spec if x < 28 else (s_hi if x < 36 else s_mid)
        if px[x, 64][3] == 255:
            px[x, 64] = s_hi if x < 26 else (s_mid if x < 38 else s_mid_d)

    # 3. Shifted/slipped upper drum block! (offset +3px right, y = 34 .. 58)
    fill_cyl_block(
        22, 48, 34, 58,
        top_cap=False,
        notch_l=[45, 46],
        notch_r=[39, 40, 52, 53],
        seam_rows=(48,),
    )
    # Dark cast shadow tucked under the shifted seam (left underside overhang & gap)
    for x in range(21, 46):
        if px[x, 58][3] == 255:
            px[x, 58] = crack
        if px[x, 59][3] == 255:
            px[x, 59] = crack if x > 24 else s_dark

    # Exposed horizontal ledge on lower drum left shoulder where upper drum shifted off!
    for x in range(18, 23):
        px[x, 58] = s_hi if x < 21 else s_mid_l
        px[x, 59] = s_spec if x < 20 else s_hi

    # 4. Jagged rubble-toothed broken crown top on shifted upper drum (y = 14 .. 34)
    # Irregular stepped height profile (tallest tooth on left-center, sheared right side)
    top_profile = {
        22: 26, 23: 24, 24: 22, 25: 19, 26: 17, 27: 16, 28: 16,
        29: 18, 30: 21, 31: 23, 32: 20, 33: 18, 34: 19, 35: 22,
        36: 25, 37: 27, 38: 26, 39: 24, 40: 26, 41: 29, 42: 31,
        43: 32, 44: 33, 45: 34, 46: 35, 47: 37, 48: 39,
    }
    # Clear pixels above top_profile inside x=22..48
    for x, ty in top_profile.items():
        for y in range(0, ty):
            px[x, y] = (0, 0, 0, 0)
        # Draw crisp faceted broken stone top
        for y in range(ty, 36):
            if y < ty:
                continue
            u = (x - 22) / 26.0
            if y == ty:
                px[x, y] = s_spec if x <= 34 else s_hi
            elif y <= ty + 2:
                px[x, y] = s_hi if u < 0.42 else (s_mid if u < 0.72 else s_mid_d)
            else:
                if u < 0.25:
                    px[x, y] = s_hi
                elif u < 0.48:
                    px[x, y] = s_mid_l
                elif u < 0.70:
                    px[x, y] = s_mid
                else:
                    px[x, y] = s_dark if u > 0.85 else s_mid_d
        # Small dark broken inner cavity on upper-center crown
        if 30 <= x <= 40:
            cav_top = max(top_profile[x] + 2, 24)
            cav_bot = 31 - abs(x - 35) // 2
            for y in range(cav_top, cav_bot + 1):
                if px[x, y][3] == 255:
                    px[x, y] = s_dark if (x > 33 or y > cav_top + 1) else s_mid_d

    # 5. Deep branching pixel cracks across both drums and pedestal
    cracks = [
        # Upper drum diagonal crack
        (26, 22), (27, 23), (27, 24), (28, 25), (29, 26), (29, 27), (30, 28),
        (31, 29), (32, 30), (32, 31), (33, 32), (34, 33), (35, 34), (36, 35),
        (36, 36), (37, 37), (37, 38), (38, 39), (39, 40), (39, 41), (40, 42),
        # Branch off upper crack
        (33, 32), (32, 33), (31, 34), (30, 35), (29, 36),
        (36, 36), (35, 37), (34, 38),
        # Shifted seam vertical fissure
        (27, 48), (28, 49), (28, 50), (29, 51), (29, 52), (30, 53), (30, 54), (31, 55),
        # Lower shaft jagged crack
        (24, 67), (25, 68), (25, 69), (26, 70), (26, 71), (27, 72), (28, 73), (28, 74), (29, 75),
        (38, 76), (37, 77), (36, 78), (36, 79), (35, 80), (34, 81), (34, 82), (33, 83), (33, 84), (32, 85), (32, 86), (31, 87),
        (35, 80), (36, 81), (37, 82), (38, 83),
        # Pedestal hairline cracks
        (16, 114), (17, 115), (17, 116), (18, 117), (19, 118), (19, 119),
        (46, 106), (45, 107), (45, 108), (44, 109), (44, 110),
    ]
    for cx_p, cy_p in cracks:
        if 0 <= cx_p < w and 0 <= cy_p < h and px[cx_p, cy_p][3] == 255:
            px[cx_p, cy_p] = crack
            # Subtle upper-left bevel highlight beside major cracks
            if cx_p > 0 and px[cx_p - 1, cy_p][3] == 255 and px[cx_p - 1, cy_p] not in (crack, s_dark):
                px[cx_p - 1, cy_p] = s_hi if cx_p < 32 else s_mid_l

    # 6. Lush deep olive-green moss patches & creeping drips
    moss_clusters = [
        # Overhanging moss on broken left crown lip
        (25, 19, 4, 3), (27, 22, 3, 4), (24, 24, 3, 4), (26, 28, 2, 5), (23, 29, 2, 6),
        # Moss nestled right on the shifted shoulder ledge!
        (20, 56, 4, 3), (22, 59, 4, 3), (24, 60, 3, 4), (21, 61, 2, 4),
        # Subtle patch in upper crack crevice
        (34, 31, 3, 2), (39, 46, 3, 2),
        # Base & pedestal corner moss
        (15, 97, 4, 2), (13, 104, 4, 3), (12, 112, 5, 3), (11, 117, 4, 3),
        (44, 97, 4, 2), (46, 105, 4, 3), (48, 112, 4, 2), (50, 119, 3, 2),
        (28, 113, 3, 2),
    ]
    rng = random.Random(404)
    for mcx, mcy, rx, ry in moss_clusters:
        for dy in range(-ry, ry + 1):
            for dx in range(-rx, rx + 1):
                mx, my = mcx + dx, mcy + dy
                if not (0 <= mx < w and 0 <= my < h):
                    continue
                d = math.hypot(dx / max(1, rx), dy / max(1, ry))
                if d <= 0.95 + rng.uniform(-0.22, 0.25):
                    # Draw on opaque stone (or slight overhang right beneath lip)
                    if px[mx, my][3] == 255 or (my > 0 and px[mx, my - 1][3] == 255 and d < 0.72 and dy >= 0):
                        if dy < 0 and dx <= 0:
                            px[mx, my] = m_lit if rng.random() < 0.55 else m_hi
                        elif dy <= 0 or dx < 0:
                            px[mx, my] = m_hi if rng.random() < 0.6 else m_mid
                        elif dy >= ry - 1:
                            px[mx, my] = m_dark
                        else:
                            px[mx, my] = m_mid if rng.random() < 0.65 else m_dark

    # 7. Crisp 1px dark blue-charcoal exterior pixel outline around entire silhouette.
    snap = canvas.copy()
    spx = snap.load()
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if spx[x, y][3] == 0:
                if any(
                    spx[x + dx, y + dy][3] == 255
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                ):
                    px[x, y] = outline

    # Ensure strictly <= 32 opaque colors
    quant = quantize_opaque_rgba(canvas, max_colors=24, dither=False)
    return quant.resize((128, 256), Image.Resampling.NEAREST)


# ---------------------------------------------------------------------------
# Main build pipeline
# ---------------------------------------------------------------------------

def main() -> None:
    print("Building 6 far battle backdrops (1024x256)...")
    # Crop boxes selected from 1344x756 generated panoramas to keep distant scenery only (no foreground floor).
    backdrops = {
        "background-forest": process_generated_backdrop(
            "background_forest_1798505422654.jpg", (0, 188, 1344, 560), overlap=88, max_colors=30
        ),
        "background-cave": process_generated_backdrop(
            "background_cave_1798505436368.jpg", (235, 146, 1109, 488), overlap=64, max_colors=30
        ),
        "background-beach": process_generated_backdrop(
            "background_beach_1798505448014.jpg", (0, 128, 1344, 560), overlap=96, max_colors=30
        ),
        "background-city": process_generated_backdrop(
            "background_city_1798505417026.jpg", (0, 168, 1344, 592), overlap=56, max_colors=32
        ),
        "background-snow": build_background_snow(),
        "background-night": process_generated_backdrop(
            "background_night_1798505611468.jpg", (0, 198, 1344, 548), overlap=84, max_colors=28, preserve_warm=3
        ),
    }
    for name, img in backdrops.items():
        img.save(HERE / f"{name}.png", format="PNG")
        print(f"  saved {name}.png ({img.size})")

    print("Building 5 top-down ground patches (256x256)...")
    grounds = {
        # Crop single clean quadrant of ground_grass to avoid the faint 2x2 seam in the raw generation.
        "ground-grass": process_generated_ground("ground_grass_1798505420002.jpg", "grass", crop_box=(16, 16, 496, 496)),
        "ground-sand": process_generated_ground("ground_sand_1798505429134.jpg", "sand", crop_box=(128, 128, 896, 896)),
        "ground-cave": process_generated_ground("ground_cave_1798505446459.jpg", "cave", crop_box=(128, 128, 896, 896)),
        "ground-snow": process_generated_ground("ground_snow_1798505456235.jpg", "snow", crop_box=(128, 128, 896, 896)),
        "ground-water": build_ground_water(),
    }
    for name, img in grounds.items():
        img.save(HERE / f"{name}.png", format="PNG")
        print(f"  saved {name}.png ({img.size})")

    print("Building 4 ruined stone pillars (128x256)...")
    pillars = {
        "pillar-1": extract_pillar_from_white("pillar_1_1798505426095.jpg"),
        "pillar-2": extract_pillar_from_white("pillar_2_1798505442936.jpg"),
        "pillar-3": extract_pillar_from_white("pillar_3_1798505457142.jpg"),
        "pillar-4": build_pillar_4(),
    }
    for name, img in pillars.items():
        img.save(HERE / f"{name}.png", format="PNG")
        print(f"  saved {name}.png ({img.size})")

    print("Done.")


if __name__ == "__main__":
    main()
