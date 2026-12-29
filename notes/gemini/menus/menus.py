#!/usr/bin/env python3
"""
Original HD-2D menu pixel art generator for Boundless Remaster.
Deterministic Python + Pillow script outputting native-size crisp pixel art
with alpha strictly 0 or 255, dark 1px outlines, upper-left lighting,
menus.json metadata, and a 3x nearest-neighbour overview.png.
"""

from __future__ import annotations

import json
import math
import os
import random
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

from PIL import Image

OUT_DIR = Path(__file__).resolve().parent

RGBA = Tuple[int, int, int, int]
RGB = Tuple[int, int, int]

# Shared palette constants
TRANSPARENT: RGBA = (0, 0, 0, 0)
OUTLINE: RGBA = (20, 18, 27, 255)  # #14121B crisp dark ink outline

BAYER_4X4 = (
    (0, 8, 2, 10),
    (12, 4, 14, 6),
    (3, 11, 1, 9),
    (15, 7, 13, 5),
)

# Crisp original 5x7 bitmap font (uppercase, digits, basic punctuation)
FONT_5X7: Dict[str, List[str]] = {
    "A": [
        ".###.",
        "#...#",
        "#...#",
        "#####",
        "#...#",
        "#...#",
        "#...#",
    ],
    "B": [
        "####.",
        "#...#",
        "#...#",
        "####.",
        "#...#",
        "#...#",
        "####.",
    ],
    "C": [
        ".####",
        "#....",
        "#....",
        "#....",
        "#....",
        "#....",
        ".####",
    ],
    "D": [
        "####.",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "####.",
    ],
    "E": [
        "#####",
        "#....",
        "#....",
        "####.",
        "#....",
        "#....",
        "#####",
    ],
    "F": [
        "#####",
        "#....",
        "#....",
        "####.",
        "#....",
        "#....",
        "#....",
    ],
    "G": [
        ".####",
        "#....",
        "#....",
        "#..##",
        "#...#",
        "#...#",
        ".###.",
    ],
    "H": [
        "#...#",
        "#...#",
        "#...#",
        "#####",
        "#...#",
        "#...#",
        "#...#",
    ],
    "I": [
        ".###.",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
        ".###.",
    ],
    "J": [
        "..###",
        "...#.",
        "...#.",
        "...#.",
        "#..#.",
        "#..#.",
        ".##..",
    ],
    "K": [
        "#...#",
        "#..#.",
        "#.#..",
        "##...",
        "#.#..",
        "#..#.",
        "#...#",
    ],
    "L": [
        "#....",
        "#....",
        "#....",
        "#....",
        "#....",
        "#....",
        "#####",
    ],
    "M": [
        "#...#",
        "##.##",
        "#.#.#",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
    ],
    "N": [
        "#...#",
        "##..#",
        "#.#.#",
        "#..##",
        "#...#",
        "#...#",
        "#...#",
    ],
    "O": [
        ".###.",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        ".###.",
    ],
    "P": [
        "####.",
        "#...#",
        "#...#",
        "####.",
        "#....",
        "#....",
        "#....",
    ],
    "Q": [
        ".###.",
        "#...#",
        "#...#",
        "#...#",
        "#.#.#",
        "#..#.",
        ".##.#",
    ],
    "R": [
        "####.",
        "#...#",
        "#...#",
        "####.",
        "#.#..",
        "#..#.",
        "#...#",
    ],
    "S": [
        ".####",
        "#....",
        "#....",
        ".###.",
        "....#",
        "....#",
        "####.",
    ],
    "T": [
        "#####",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
    ],
    "U": [
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        ".###.",
    ],
    "V": [
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        ".#.#.",
        "..#..",
    ],
    "W": [
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "#.#.#",
        "##.##",
        "#...#",
    ],
    "X": [
        "#...#",
        "#...#",
        ".#.#.",
        "..#..",
        ".#.#.",
        "#...#",
        "#...#",
    ],
    "Y": [
        "#...#",
        "#...#",
        ".#.#.",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
    ],
    "Z": [
        "#####",
        "....#",
        "...#.",
        "..#..",
        ".#...",
        "#....",
        "#####",
    ],
    "0": [
        ".###.",
        "#..##",
        "#.#.#",
        "#.#.#",
        "#.#.#",
        "##..#",
        ".###.",
    ],
    "1": [
        "..#..",
        ".##..",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
        ".###.",
    ],
    "2": [
        ".###.",
        "#...#",
        "....#",
        "..##.",
        ".#...",
        "#....",
        "#####",
    ],
    "3": [
        "####.",
        "....#",
        "....#",
        ".###.",
        "....#",
        "....#",
        "####.",
    ],
    "4": [
        "...#.",
        "..##.",
        ".#.#.",
        "#..#.",
        "#####",
        "...#.",
        "...#.",
    ],
    "5": [
        "#####",
        "#....",
        "#....",
        "####.",
        "....#",
        "....#",
        "####.",
    ],
    "6": [
        ".###.",
        "#....",
        "#....",
        "####.",
        "#...#",
        "#...#",
        ".###.",
    ],
    "7": [
        "#####",
        "....#",
        "...#.",
        "..#..",
        ".#...",
        ".#...",
        ".#...",
    ],
    "8": [
        ".###.",
        "#...#",
        "#...#",
        ".###.",
        "#...#",
        "#...#",
        ".###.",
    ],
    "9": [
        ".###.",
        "#...#",
        "#...#",
        ".####",
        "....#",
        "....#",
        ".###.",
    ],
    " ": [
        ".....",
        ".....",
        ".....",
        ".....",
        ".....",
        ".....",
        ".....",
    ],
    ".": [
        ".....",
        ".....",
        ".....",
        ".....",
        ".....",
        "##...",
        "##...",
    ],
    ":": [
        ".....",
        ".#...",
        ".#...",
        ".....",
        ".#...",
        ".#...",
        ".....",
    ],
    "-": [
        ".....",
        ".....",
        ".....",
        ".###.",
        ".....",
        ".....",
        ".....",
    ],
    "_": [
        ".....",
        ".....",
        ".....",
        ".....",
        ".....",
        ".....",
        "#####",
    ],
    "(": [
        "..#..",
        ".#...",
        ".#...",
        ".#...",
        ".#...",
        ".#...",
        "..#..",
    ],
    ")": [
        ".#...",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
        "..#..",
        ".#...",
    ],
    "/": [
        "....#",
        "...#.",
        "...#.",
        "..#..",
        ".#...",
        ".#...",
        "#....",
    ],
    "+": [
        ".....",
        "..#..",
        "..#..",
        "#####",
        "..#..",
        "..#..",
        ".....",
    ],
    ",": [
        ".....",
        ".....",
        ".....",
        ".....",
        "..#..",
        "..#..",
        ".#...",
    ],
}


# ---------------------------------------------------------------------------
# Color & Drawing Helpers
# ---------------------------------------------------------------------------


def hex_rgba(h: str, a: int = 255) -> RGBA:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def lerp_rgb(c1: RGB, c2: RGB, t: float) -> RGB:
    t = max(0.0, min(1.0, t))
    return (
        int(round(c1[0] + (c2[0] - c1[0]) * t)),
        int(round(c1[1] + (c2[1] - c1[1]) * t)),
        int(round(c1[2] + (c2[2] - c1[2]) * t)),
    )


def dither_pick(x: int, y: int, c1: RGB, c2: RGB, t: float) -> RGBA:
    t = max(0.0, min(1.0, t))
    threshold = (BAYER_4X4[y & 3][x & 3] + 0.5) / 16.0
    rgb = c2 if t > threshold else c1
    return (rgb[0], rgb[1], rgb[2], 255)


def dither_ramp(x: int, y: int, colors: Sequence[RGB], t: float) -> RGBA:
    if len(colors) == 1:
        r, g, b = colors[0]
        return (r, g, b, 255)
    t = max(0.0, min(1.0, t)) * (len(colors) - 1)
    i = min(int(math.floor(t)), len(colors) - 2)
    frac = t - i
    return dither_pick(x, y, colors[i], colors[i + 1], frac)


def add_outline(img: Image.Image, outline_color: RGBA = OUTLINE) -> Image.Image:
    """Add crisp 4-neighbor outer outline around all opaque pixels."""
    w, h = img.size
    src = img.load()
    out = img.copy()
    dst = out.load()
    for y in range(h):
        for x in range(w):
            if src[x, y][3] == 0:
                hit = False
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if 0 <= nx < w and 0 <= ny < h and src[nx, ny][3] == 255:
                        hit = True
                        break
                if hit:
                    dst[x, y] = outline_color
    return out


def set_px(px, x: int, y: int, col: RGBA, w: int, h: int) -> None:
    if 0 <= x < w and 0 <= y < h:
        px[x, y] = col


def draw_text_5x7(
    img: Image.Image,
    x: int,
    y: int,
    text: str,
    color: RGBA,
    spacing: int = 1,
    shadow: RGBA | None = None,
    shadow_offset: Tuple[int, int] = (0, 1),
) -> None:
    w, h = img.size
    px = img.load()
    text = text.upper()
    cx = x
    if shadow is not None:
        sx_off, sy_off = shadow_offset
        for ch in text:
            glyph = FONT_5X7.get(ch, FONT_5X7[" "])
            for gy, row in enumerate(glyph):
                for gx, bit in enumerate(row):
                    if bit == "#":
                        set_px(px, cx + gx + sx_off, y + gy + sy_off, shadow, w, h)
            cx += 5 + spacing
    cx = x
    for ch in text:
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "#":
                    set_px(px, cx + gx, y + gy, color, w, h)
        cx += 5 + spacing


def text_5x7_width(text: str, spacing: int = 1) -> int:
    if not text:
        return 0
    return len(text) * 5 + (len(text) - 1) * spacing


def in_chamfer_rect(x: int, y: int, rx: int, ry: int, rw: int, rh: int, c: int) -> bool:
    if x < rx or x >= rx + rw or y < ry or y >= ry + rh:
        return False
    lx = x - rx
    ly = y - ry
    rx_d = (rx + rw - 1) - x
    ry_d = (ry + rh - 1) - y
    if lx + ly < c:
        return False
    if rx_d + ly < c:
        return False
    if lx + ry_d < c:
        return False
    if rx_d + ry_d < c:
        return False
    return True


def chamfer_dist_edge(x: int, y: int, rx: int, ry: int, rw: int, rh: int, c: int) -> Tuple[int, str]:
    """Return min Manhattan-ish edge distance and quadrant orientation for bevel shading."""
    lx = x - rx
    ly = y - ry
    rx_d = (rx + rw - 1) - x
    ry_d = (ry + rh - 1) - y
    tl = lx + ly - c
    tr = rx_d + ly - c
    bl = lx + ry_d - c
    br = rx_d + ry_d - c
    d = min(lx, ly, rx_d, ry_d, tl, tr, bl, br)
    # Classify highlight (upper-left) vs shadow (lower-right)
    if d == ly or d == lx or d == tl:
        return d, "hi"
    if d == ry_d or d == rx_d or d == br:
        return d, "sh"
    return d, "mid"


def draw_panel(
    img: Image.Image,
    x: int,
    y: int,
    w: int,
    h: int,
    chamfer: int,
    fill: RGBA,
    border_outer: RGBA,
    rim_hi: RGBA,
    rim_mid: RGBA,
    rim_sh: RGBA,
    inner_shadow: RGBA | None = None,
    recessed: bool = False,
    fill_alt: RGBA | None = None,
) -> None:
    """Draw a crisp HD-2D chamfered panel with upper-left directional bevel."""
    iw, ih = img.size
    px = img.load()
    for py in range(max(0, y), min(ih, y + h)):
        for pxx in range(max(0, x), min(iw, x + w)):
            if not in_chamfer_rect(pxx, py, x, y, w, h, chamfer):
                continue
            d, side = chamfer_dist_edge(pxx, py, x, y, w, h, chamfer)
            if d == 0:
                px[pxx, py] = border_outer
            elif d == 1:
                if recessed:
                    px[pxx, py] = rim_sh if side == "hi" else (rim_hi if side == "sh" else rim_mid)
                else:
                    px[pxx, py] = rim_hi if side == "hi" else (rim_sh if side == "sh" else rim_mid)
            elif d == 2 and inner_shadow is not None and side == "hi":
                px[pxx, py] = inner_shadow
            else:
                if fill_alt is not None and ((py - y) % 2 == 1):
                    px[pxx, py] = fill_alt
                else:
                    px[pxx, py] = fill


def draw_ascii_sprite(
    img: Image.Image,
    art: Sequence[str],
    palette: Dict[str, RGBA],
    ox: int = 0,
    oy: int = 0,
) -> None:
    w, h = img.size
    px = img.load()
    for r, row in enumerate(art):
        for c, ch in enumerate(row):
            if ch != "." and ch != " ":
                set_px(px, ox + c, oy + r, palette[ch], w, h)


def point_in_poly(x: float, y: float, poly: Sequence[Tuple[float, float]]) -> bool:
    inside = False
    n = len(poly)
    px1, py1 = poly[0]
    for i in range(1, n + 1):
        px2, py2 = poly[i % n]
        if ((py1 > y) != (py2 > y)) and (
            x < (px2 - px1) * (y - py1) / (py2 - py1 + 1e-12) + px1
        ):
            inside = not inside
        px1, py1 = px2, py2
    return inside


def normalize3(v: Tuple[float, float, float]) -> Tuple[float, float, float]:
    l = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if l < 1e-9:
        return (0.0, 0.0, 1.0)
    return (v[0] / l, v[1] / l, v[2] / l)


def dot3(a: Tuple[float, float, float], b: Tuple[float, float, float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


LIGHT_DIR = normalize3((-0.68, -0.68, 0.62))


# ---------------------------------------------------------------------------
# 1. pockets.png — 5 cells of 24x24 in a row (120x24)
# ---------------------------------------------------------------------------


def make_pocket_items() -> Image.Image:
    """Items pocket: plump leather messenger satchel with brass buckle."""
    art = [
        "........................",
        "........................",
        "........................",
        "..........####..........",
        ".........#...##.........",
        "........#.....##........",
        "........#......#........",
        "......hhLLLLLLLLmm......",
        ".....hLLLLLLLLLLLLm.....",
        "....hLLLBBBBBBLLmmmd....",
        "...hLLLLBbbbbBLmmmddd...",
        "...hLLLmmbGGbmmmddddd...",
        "...LLmmmmbYYbmmdddddd...",
        "...mmmdddmGGmdddddddd...",
        "...ddLLddmmmmddLLdddd...",
        "...LLWWLLLLLLLLWWLLdd...",
        "...LLbbLLMMMMMMbbLLdd...",
        "...MMddMMMMMMMMddMMss...",
        "...MMddMMMMMMMMddMMss...",
        "....dMMMMMMMMMMMMsss....",
        ".....ssssssssssssss.....",
        "........................",
        "........................",
        "........................",
    ]
    pal = {
        "#": hex_rgba("#6E4124"),  # strap handle dark
        "h": hex_rgba("#F2C88D"),  # bright top-left leather highlight
        "L": hex_rgba("#D69B5C"),  # light tan leather
        "m": hex_rgba("#B3763E"),  # mid chestnut leather
        "d": hex_rgba("#875127"),  # deep flap shadow
        "M": hex_rgba("#A36935"),  # bag body mid
        "s": hex_rgba("#61371B"),  # deep bottom shadow
        "B": hex_rgba("#8A542A"),  # buckle strap border
        "b": hex_rgba("#522E15"),  # buckle strap shadow
        "G": hex_rgba("#FFF0A6"),  # gold buckle highlight
        "Y": hex_rgba("#DBA528"),  # gold buckle body
        "W": hex_rgba("#F2CA8A"),  # stitching/strap glint
    }
    img = Image.new("RGBA", (24, 24), TRANSPARENT)
    draw_ascii_sprite(img, art, pal)
    return add_outline(img)


def make_pocket_medicine() -> Image.Image:
    """Medicine pocket: apothecary glass bottle with cork and ruby elixir."""
    art = [
        "........................",
        "........................",
        "........................",
        "..........cccc..........",
        "..........cCCc..........",
        "..........cKKc..........",
        ".........gGGGGg.........",
        ".........gWggGg.........",
        "..........Wggd..........",
        "..........Wggd..........",
        "........gWWGGGGd........",
        ".......gWWrrrrrRd.......",
        "......gWPPppprrrRd......",
        "......gWPPPPrrRRRd......",
        "......gWwwwLwwLLRd......",
        "......gWwwLXLwwLRd......",
        "......gWwwXXXwwLRd......",
        "......gWwwLXLwwLRd......",
        "......gWwwwLwwLLRd......",
        ".......dRRRRRRRRd.......",
        "........dddddddd........",
        "........................",
        "........................",
        "........................",
    ]
    pal = {
        "c": hex_rgba("#D99E64"),  # cork light
        "C": hex_rgba("#AD713D"),  # cork mid
        "K": hex_rgba("#7A4A23"),  # cork dark
        "G": hex_rgba("#BEEBFF"),  # light glass rim
        "g": hex_rgba("#85C4DE"),  # mid glass
        "W": hex_rgba("#F2FDFF"),  # specular glass highlight
        "d": hex_rgba("#4A7D96"),  # dark glass shade
        "p": hex_rgba("#FFB5C5"),  # meniscus highlight
        "P": hex_rgba("#FF7A98"),  # bright potion
        "r": hex_rgba("#E63E62"),  # mid potion
        "R": hex_rgba("#A31F3F"),  # deep potion shadow
        "w": hex_rgba("#FFFBF2"),  # label cream
        "L": hex_rgba("#DFD2C0"),  # label shadow
        "X": hex_rgba("#E03A52"),  # medicine cross
    }
    img = Image.new("RGBA", (24, 24), TRANSPARENT)
    draw_ascii_sprite(img, art, pal)
    return add_outline(img)


def make_pocket_tms() -> Image.Image:
    """TMs pocket: sleek optical disc with iridescent cyan-magenta sheen."""
    img = Image.new("RGBA", (24, 24), TRANSPARENT)
    px = img.load()
    cx, cy = 11.5, 11.5
    for y in range(2, 22):
        for x in range(2, 22):
            dx = x - cx
            dy = y - cy
            dist = math.sqrt(dx * dx + dy * dy)
            if 2.4 <= dist <= 8.8:
                ang = math.atan2(dy, dx)  # -pi..pi
                # Diagonal prismatic reflection bands (upper-left bright, lower-right cool)
                band = math.sin(ang * 2.0 + 0.85)
                diag = (-dx - dy) / 14.0
                if dist > 7.7:
                    col = hex_rgba("#EEF8FF") if diag > 0.1 else hex_rgba("#6E829C")
                elif dist < 3.6:
                    col = hex_rgba("#DCE8F5") if diag > 0 else hex_rgba("#52647D")
                elif band > 0.62:
                    col = hex_rgba("#FFFFFF") if diag > -0.1 else hex_rgba("#B5F2FF")
                elif band > 0.22:
                    col = hex_rgba("#8EE6FA") if diag > 0 else hex_rgba("#7CBCE8")
                elif band > -0.18:
                    col = hex_rgba("#D6C4FF") if diag > -0.2 else hex_rgba("#9C9EE6")
                elif band > -0.58:
                    col = hex_rgba("#F7B5D8") if diag > 0 else hex_rgba("#B596C4")
                else:
                    col = hex_rgba("#A8C0D9") if diag > 0 else hex_rgba("#6E84A3")
                # Accent tiny golden center-ring groove on bottom right
                if 3.5 <= dist <= 4.3 and diag < -0.15:
                    col = hex_rgba("#46566E")
                px[x, y] = col
    return add_outline(img)


def make_pocket_berries() -> Image.Image:
    """Berries pocket: glossy indigo-blue plump berry with twin green leaves."""
    art = [
        "........................",
        "........................",
        "............ss..........",
        "...........sS...........",
        "......gg...s...GG.......",
        ".....gLLGG.s.GGLLg......",
        "......gMLLgGgLLMg.......",
        ".......gMMGggMMg........",
        "........gGGgGGg.........",
        ".......cBBBBBBcc........",
        "......cBWWcBBBccd.......",
        ".....cBWWcBBBBccdd......",
        "....cBWWBBBBBBccbdd.....",
        "....cBBBBBBBBBccbddd....",
        "....cBBBBBBBBbccbddd....",
        "....cBBBBbbbBBbcbddd....",
        ".....bbbbbbbbbbddddd....",
        ".....bbbbbdddddddds.....",
        "......ddddddddddss......",
        ".......dddddddsss.......",
        ".........ssssss.........",
        "........................",
        "........................",
        "........................",
    ]
    pal = {
        "s": hex_rgba("#5C3D24"),  # stem shadow
        "S": hex_rgba("#A37040"),  # stem light
        "G": hex_rgba("#A8F274"),  # leaf highlight
        "L": hex_rgba("#5DC447"),  # leaf mid-light
        "M": hex_rgba("#388F36"),  # leaf mid
        "g": hex_rgba("#235C2B"),  # leaf shade
        "W": hex_rgba("#EBF9FF"),  # crisp specular glint
        "c": hex_rgba("#8AC2FA"),  # soft sky-blue rim/bloom
        "B": hex_rgba("#4E8DF0"),  # bright berry blue
        "b": hex_rgba("#325EC4"),  # mid cobalt berry
        "d": hex_rgba("#20398F"),  # deep indigo shade
    }
    img = Image.new("RGBA", (24, 24), TRANSPARENT)
    px = img.load()
    for r, row in enumerate(art):
        for c, ch in enumerate(row):
            if ch == ".":
                continue
            if r >= 15 and ch == "s":
                px[c, r] = hex_rgba("#162159")
            else:
                px[c, r] = pal[ch]
    return add_outline(img)


def make_pocket_key() -> Image.Image:
    """Key Items pocket: ornate tilted brass-gold antique key."""
    art = [
        "........................",
        "........................",
        "........................",
        ".....HHHGG..............",
        "....HWGGgGG.............",
        "...HWG...GGg............",
        "...HG.....Ggm...........",
        "...HG.....Ggm...........",
        "....Ggg..ggm............",
        ".....gGHGGm.............",
        ".......mHHgm............",
        "........mHGgm...........",
        ".........mHGgm..........",
        "..........mHGgm.........",
        "...........mHGgm........",
        "............mHGgm.......",
        ".............mHGm.......",
        "..............mHGMm.....",
        ".............dDMGMMM....",
        "..............ddmMMm....",
        "...............d..dd....",
        "........................",
        "........................",
        "........................",
    ]
    pal = {
        "W": hex_rgba("#FFFDE0"),  # bright white-gold glint
        "H": hex_rgba("#FFE98A"),  # gold highlight
        "G": hex_rgba("#F2BD35"),  # rich gold
        "g": hex_rgba("#CF941F"),  # mid brass
        "M": hex_rgba("#B57B14"),  # antique brass
        "m": hex_rgba("#8A580B"),  # dark brass
        "D": hex_rgba("#C78B1E"),  # teeth lit side
        "d": hex_rgba("#6E4306"),  # deep teeth shadow
    }
    img = Image.new("RGBA", (24, 24), TRANSPARENT)
    draw_ascii_sprite(img, art, pal)
    return add_outline(img)


def build_pockets() -> Tuple[Image.Image, List[str]]:
    order = ["items", "medicine", "tms", "berries", "key_items"]
    makers = [
        make_pocket_items,
        make_pocket_medicine,
        make_pocket_tms,
        make_pocket_berries,
        make_pocket_key,
    ]
    sheet = Image.new("RGBA", (24 * len(makers), 24), TRANSPARENT)
    for i, fn in enumerate(makers):
        sheet.paste(fn(), (i * 24, 0))
    return sheet, order


# ---------------------------------------------------------------------------
# 2. status.png — 7 cells of 28x12 in a column (28x84)
# ---------------------------------------------------------------------------


def build_status() -> Tuple[Image.Image, List[str]]:
    specs = [
        # (label, hi, body, shade, deep, text_shadow)
        ("PAR", "#FFE566", "#D9A112", "#B37E08", "#7F5404", "#664002"),
        ("SLP", "#ACA2CC", "#7F749E", "#635982", "#473E61", "#332B4A"),
        ("FRZ", "#82D4F5", "#3A9FD1", "#2479A8", "#17557D", "#0F3D5C"),
        ("BRN", "#FFA166", "#DE5526", "#B33B16", "#80240C", "#5E1705"),
        ("PSN", "#D290EA", "#9A4BB8", "#763191", "#521D69", "#3B114D"),
        ("TOX", "#9E66BC", "#5E2B78", "#441A59", "#2C0E3C", "#1E072B"),
        ("FNT", "#9296A3", "#5B5F6B", "#424652", "#2D303B", "#1E2029"),
    ]
    sheet = Image.new("RGBA", (28, 12 * len(specs)), TRANSPARENT)
    for idx, (label, hi, body, shade, deep, tshad) in enumerate(specs):
        badge = Image.new("RGBA", (28, 12), TRANSPARENT)
        draw_panel(
            badge,
            x=0,
            y=0,
            w=28,
            h=12,
            chamfer=2,
            fill=hex_rgba(body),
            border_outer=OUTLINE,
            rim_hi=hex_rgba(hi),
            rim_mid=hex_rgba(body),
            rim_sh=hex_rgba(deep),
            fill_alt=None,
        )
        # Subtle lower gradient stripe inside rows 8..9 for DS polish
        px = badge.load()
        for x in range(2, 26):
            px[x, 9] = hex_rgba(shade)
        # 5x7 crisp white letters centered horizontally inside 28px (5+1+5+1+5 = 17px)
        tw = text_5x7_width(label, spacing=1)
        tx = (28 - tw) // 2  # 5
        ty = 2  # rows 2..8 = 7px tall, shadow falls cleanly on row 3..9
        draw_text_5x7(
            badge,
            tx,
            ty,
            label,
            color=(255, 255, 255, 255),
            spacing=1,
            shadow=hex_rgba(tshad),
            shadow_offset=(0, 1),
        )
        sheet.paste(badge, (0, idx * 12))
    return sheet, [s[0] for s in specs]


# ---------------------------------------------------------------------------
# 3. badges.png — 8 cells of 32x32 in 2 rows (256x64)
# ---------------------------------------------------------------------------


def shade_metal(
    colors: Sequence[RGB],
    nx: float,
    ny: float,
    nz: float = 0.65,
    spec_boost: float = 0.0,
) -> RGBA:
    """Directional upper-left metallic facet shading mapped cleanly with balanced midtones."""
    n = normalize3((nx, ny, nz))
    d = max(0.0, min(1.0, dot3(n, LIGHT_DIR) * 0.48 + 0.36 + spec_boost))
    idx = min(len(colors) - 1, max(0, int(round(d * (len(colors) - 1)))))
    r, g, b = colors[idx]
    return (r, g, b, 255)


def make_badge_verdant() -> Image.Image:
    """Badge 1: Diagonal twin-pointed leaf diamond with gold rim, midrib & rich emerald facets."""
    img = Image.new("RGBA", (32, 32), TRANSPARENT)
    px = img.load()
    gold = [
        (98, 62, 14),
        (158, 108, 24),
        (214, 164, 46),
        (248, 214, 102),
        (255, 246, 190),
    ]
    emerald = [
        (14, 62, 40),
        (26, 108, 64),
        (46, 162, 96),
        (98, 216, 138),
        (188, 250, 206),
    ]
    leaf_poly = [
        (24.0, 5.0),
        (24.5, 12.5),
        (21.0, 20.0),
        (14.0, 25.0),
        (7.5, 26.0),
        (7.0, 19.0),
        (10.5, 11.5),
        (17.5, 6.5),
    ]
    inner_poly = [
        (21.6, 7.4),
        (21.8, 12.8),
        (18.8, 18.8),
        (13.5, 22.6),
        (9.6, 23.4),
        (9.6, 18.6),
        (12.2, 12.8),
        (17.4, 8.8),
    ]
    for y in range(3, 29):
        for x in range(3, 29):
            fx, fy = x + 0.5, y + 0.5
            if not point_in_poly(fx, fy, leaf_poly):
                continue
            dx, dy = fx - 15.8, fy - 15.5
            if point_in_poly(fx, fy, inner_poly):
                # Signed distance to diagonal spine from (24,5) to (7.5,26)
                vx, vy = 7.5 - 24.0, 26.0 - 5.0
                vlen = math.sqrt(vx * vx + vy * vy)
                signed = ((fx - 24.0) * vy - (fy - 5.0) * vx) / vlen
                if abs(signed) < 0.95:
                    px[x, y] = shade_metal(gold, -0.3, -0.35, 0.72, 0.08)
                elif signed < 0:
                    # Upper-left jewel-cut emerald half with subtle vein facet
                    vein = -0.14 if (abs(fx + fy - 27.5) < 0.8 or abs(fx + fy - 33.5) < 0.8) else 0.0
                    px[x, y] = shade_metal(emerald, -0.45, -0.38, 0.68, vein)
                else:
                    # Lower-right rich shaded emerald half
                    vein = 0.08 if (abs(fx + fy - 30.5) < 0.8 or abs(fx + fy - 36.5) < 0.8) else 0.0
                    px[x, y] = shade_metal(emerald, 0.55, 0.52, 0.52, -0.14 + vein)
            else:
                px[x, y] = shade_metal(gold, dx / 9.5, dy / 9.5, 0.62)
    px[19, 8] = (255, 250, 210, 255)
    px[13, 12] = (210, 255, 224, 255)
    px[12, 13] = (176, 244, 198, 255)
    return add_outline(img)


def make_badge_cinder() -> Image.Image:
    """Badge 2: Rising 3-tongue flame crest in sculpted copper-bronze and crimson-amber facets."""
    img = Image.new("RGBA", (32, 32), TRANSPARENT)
    px = img.load()
    copper = [
        (88, 38, 16),
        (146, 68, 24),
        (202, 114, 42),
        (242, 178, 86),
        (255, 232, 164),
    ]
    flame = [
        (98, 14, 28),
        (164, 28, 32),
        (218, 66, 32),
        (248, 138, 42),
        (255, 224, 114),
    ]
    outer_poly = [
        (16.0, 3.5),
        (19.5, 10.5),
        (22.2, 8.2),
        (24.8, 15.0),
        (24.5, 21.5),
        (20.5, 26.2),
        (16.0, 27.5),
        (11.5, 26.2),
        (7.5, 21.5),
        (7.2, 15.0),
        (9.8, 8.2),
        (12.5, 10.5),
    ]
    inner_poly = [
        (16.0, 8.2),
        (18.5, 13.2),
        (21.0, 12.2),
        (22.2, 17.5),
        (21.0, 22.0),
        (16.0, 24.6),
        (11.0, 22.0),
        (9.8, 17.5),
        (11.0, 12.2),
        (13.5, 13.2),
    ]
    core_poly = [
        (16.0, 13.8),
        (18.8, 19.2),
        (17.6, 23.0),
        (16.0, 23.8),
        (14.4, 23.0),
        (13.2, 19.2),
    ]
    for y in range(3, 29):
        for x in range(3, 29):
            fx, fy = x + 0.5, y + 0.5
            if not point_in_poly(fx, fy, outer_poly):
                continue
            dx, dy = fx - 16.0, fy - 17.0
            if point_in_poly(fx, fy, core_poly):
                side = -0.35 if fx < 16.0 else 0.35
                px[x, y] = shade_metal(flame, side, 0.0, 0.7, 0.22 if fx < 16.0 else -0.02)
            elif point_in_poly(fx, fy, inner_poly):
                side_n = -0.25 if fx < 16.0 else 0.62
                px[x, y] = shade_metal(flame, side_n, dy / 10.0 + 0.15, 0.6, -0.08 if fx < 16.0 else -0.18)
            else:
                px[x, y] = shade_metal(copper, dx / 8.5, dy / 10.5, 0.6)
    px[15, 6] = (255, 242, 190, 255)
    px[14, 17] = (255, 248, 200, 255)
    px[15, 18] = (255, 234, 146, 255)
    return add_outline(img)


def make_badge_tide() -> Image.Image:
    """Badge 3: Sculpted teardrop wave medallion with crisp silver bezel and deep sapphire wave facets."""
    img = Image.new("RGBA", (32, 32), TRANSPARENT)
    px = img.load()
    silver = [
        (68, 82, 108),
        (114, 134, 166),
        (166, 188, 214),
        (212, 228, 244),
        (250, 253, 255),
    ]
    azure = [
        (14, 42, 98),
        (24, 78, 158),
        (46, 136, 214),
        (106, 196, 244),
        (206, 244, 255),
    ]
    for y in range(3, 29):
        for x in range(3, 29):
            fx, fy = x + 0.5, y + 0.5
            ty = (fy - 4.0) / 23.0
            if ty < 0.0 or ty > 1.0:
                continue
            half_w = 10.2 * math.sin(math.pi * (ty ** 0.72)) * (0.35 + 0.65 * math.sin(ty * math.pi * 0.68))
            if ty > 0.58:
                circ = math.sqrt(max(0.0, 9.2 * 9.2 - (fy - 18.2) ** 2))
                half_w = max(half_w, circ)
            dx = fx - 16.0
            if abs(dx) > half_w:
                continue
            edge = half_w - abs(dx)
            if edge < 2.2 or ty < 0.14 or fy > 25.3:
                px[x, y] = shade_metal(silver, dx / 9.2, (fy - 17.0) / 10.0, 0.62)
            else:
                wave_y = 17.6 + 2.8 * math.sin((fx - 10.5) * 0.38)
                if fy < wave_y - 1.3:
                    # Upper faceted sky-blue water plane (split left/right)
                    nx = -0.38 if fx < 16.0 else 0.32
                    px[x, y] = shade_metal(azure, nx, -0.15, 0.65, -0.05)
                elif abs(fy - wave_y) <= 1.3:
                    # Crisp foam wave crest line
                    px[x, y] = (224, 248, 255, 255) if fx < 17.5 else (138, 214, 250, 255)
                else:
                    # Rich deep sapphire lower water facet
                    nx = 0.25 if fx < 16.5 else 0.65
                    px[x, y] = shade_metal(azure, nx, 0.58, 0.52, -0.18)
    px[12, 12] = (255, 255, 255, 255)
    px[11, 13] = (224, 248, 255, 255)
    px[15, 6] = (255, 255, 255, 255)
    return add_outline(img)


def make_badge_volt() -> Image.Image:
    """Badge 4: Jagged lightning bolt emblem in dark bronze and blazing gold."""
    img = Image.new("RGBA", (32, 32), TRANSPARENT)
    px = img.load()
    bronze = [
        (68, 42, 14),
        (114, 72, 22),
        (170, 110, 32),
        (216, 162, 58),
        (250, 218, 120),
    ]
    gold = [
        (134, 78, 8),
        (202, 132, 14),
        (244, 192, 28),
        (255, 228, 84),
        (255, 252, 198),
    ]
    bolt_outer = [
        (20.5, 3.5),
        (25.2, 6.2),
        (19.0, 13.8),
        (25.0, 13.8),
        (11.8, 28.2),
        (8.5, 25.8),
        (13.8, 17.5),
        (7.5, 17.5),
    ]
    bolt_inner = [
        (20.0, 5.8),
        (22.4, 7.2),
        (16.0, 15.2),
        (21.4, 15.2),
        (12.2, 25.2),
        (11.2, 24.4),
        (16.4, 16.0),
        (10.6, 16.0),
    ]
    for y in range(3, 29):
        for x in range(3, 29):
            fx, fy = x + 0.5, y + 0.5
            if not point_in_poly(fx, fy, bolt_outer):
                continue
            dx, dy = fx - 16.0, fy - 15.5
            if point_in_poly(fx, fy, bolt_inner):
                spine_x = 18.5 - (fy - 6.0) * 0.34
                n_x = -0.42 if fx < spine_x else 0.52
                px[x, y] = shade_metal(gold, n_x, -0.25 + dy * 0.02, 0.65, 0.14 if fx < spine_x else -0.10)
            else:
                px[x, y] = shade_metal(bronze, dx / 9.2, dy / 10.5, 0.6)
    px[19, 7] = (255, 255, 224, 255)
    px[13, 15] = (255, 255, 218, 255)
    px[12, 16] = (255, 246, 178, 255)
    return add_outline(img)


def make_badge_plume() -> Image.Image:
    """Badge 5: Sweeping notched wing-feather pin in platinum pearl & sky-teal."""
    img = Image.new("RGBA", (32, 32), TRANSPARENT)
    px = img.load()
    plat = [
        (60, 78, 108),
        (102, 128, 164),
        (156, 186, 218),
        (206, 228, 246),
        (250, 254, 255),
    ]
    sky = [
        (28, 76, 114),
        (48, 122, 168),
        (88, 174, 214),
        (154, 216, 244),
        (222, 248, 255),
    ]
    wing_outer = [
        (5.5, 21.5),
        (7.2, 13.8),
        (12.8, 7.6),
        (21.2, 4.5),
        (26.5, 6.2),
        (22.2, 11.2),
        (25.2, 12.2),
        (20.0, 16.5),
        (23.0, 17.8),
        (16.8, 21.5),
        (18.6, 23.2),
        (11.5, 26.2),
        (7.2, 25.5),
    ]
    for y in range(3, 29):
        for x in range(3, 29):
            fx, fy = x + 0.5, y + 0.5
            if not point_in_poly(fx, fy, wing_outer):
                continue
            cross_v = (fy - 23.5) * 19.0 - (fx - 7.5) * (-17.5)
            dist_shaft = abs(cross_v) / 25.8
            if dist_shaft < 1.05:
                px[x, y] = shade_metal(plat, -0.35, -0.35, 0.72, 0.16)
            else:
                # Clear sculpted feather barb grooves across both vanes
                barb_phase = (fx * 0.42 + fy * 0.78) % 4.2
                groove = -0.22 if barb_phase < 0.85 else 0.04
                if cross_v < 0:
                    # Upper platinum-and-sky wing face
                    col_ramp = plat if barb_phase > 1.6 else sky
                    px[x, y] = shade_metal(col_ramp, -0.22, -0.28, 0.65, groove - 0.04)
                else:
                    # Lower shaded teal feather tips
                    px[x, y] = shade_metal(sky, 0.48, 0.42, 0.55, groove - 0.12)
    px[13, 9] = (255, 255, 255, 255)
    px[20, 6] = (242, 252, 255, 255)
    px[10, 18] = (240, 250, 255, 255)
    return add_outline(img)


def make_badge_bastion() -> Image.Image:
    """Badge 6: Wide hexagonal citadel mountain-shield in dark gunmetal iron and warm bronze."""
    img = Image.new("RGBA", (32, 32), TRANSPARENT)
    px = img.load()
    steel = [
        (46, 52, 68),
        (80, 90, 112),
        (124, 138, 164),
        (178, 190, 210),
        (228, 234, 246),
    ]
    bronze = [
        (68, 44, 28),
        (114, 76, 46),
        (164, 116, 74),
        (214, 168, 116),
        (246, 220, 174),
    ]
    outer = [
        (6.0, 8.5),
        (11.0, 8.5),
        (13.0, 5.2),
        (19.0, 5.2),
        (21.0, 8.5),
        (26.0, 8.5),
        (26.0, 18.0),
        (16.0, 26.8),
        (6.0, 18.0),
    ]
    inner = [
        (8.6, 10.6),
        (12.6, 10.6),
        (14.0, 8.2),
        (18.0, 8.2),
        (19.4, 10.6),
        (23.4, 10.6),
        (23.4, 16.8),
        (16.0, 23.8),
        (8.6, 16.8),
    ]
    peak = [
        (9.2, 19.6),
        (13.4, 13.6),
        (16.0, 9.6),
        (18.6, 13.6),
        (22.8, 19.6),
        (16.0, 23.4),
    ]
    for y in range(3, 29):
        for x in range(3, 29):
            fx, fy = x + 0.5, y + 0.5
            if not point_in_poly(fx, fy, outer):
                continue
            dx, dy = fx - 16.0, fy - 15.5
            if point_in_poly(fx, fy, inner):
                if point_in_poly(fx, fy, peak):
                    # Crisp lit left mountain face vs deep shaded right face
                    side = -0.52 if fx < 16.0 else 0.62
                    snow = 0.22 if fy < 12.6 and fx < 16.2 else 0.0
                    px[x, y] = shade_metal(bronze, side, -0.15 + dy * 0.03, 0.58, snow)
                else:
                    px[x, y] = shade_metal(steel, dx / 14.0, dy / 12.0, 0.62, -0.22)
            else:
                px[x, y] = shade_metal(steel, dx / 9.5, dy / 9.5, 0.6)
    px[14, 11] = (255, 244, 214, 255)
    px[15, 10] = (255, 244, 214, 255)
    px[7, 9] = (232, 238, 250, 255)
    return add_outline(img)


def make_badge_prism() -> Image.Image:
    """Badge 7: Sharp 6-pointed crystalline frost star with crisp alternating faceted arms."""
    img = Image.new("RGBA", (32, 32), TRANSPARENT)
    px = img.load()
    ice = [
        (24, 66, 118),
        (40, 118, 182),
        (86, 182, 232),
        (164, 228, 252),
        (246, 254, 255),
    ]
    cx, cy = 16.0, 16.0
    pts: List[Tuple[float, float]] = []
    for i in range(12):
        ang = -math.pi / 2.0 + i * (math.pi / 6.0)
        r = 12.2 if i % 2 == 0 else 5.2
        pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    for y in range(2, 30):
        for x in range(2, 30):
            fx, fy = x + 0.5, y + 0.5
            if not point_in_poly(fx, fy, pts):
                continue
            dx, dy = fx - cx, fy - cy
            dist = math.sqrt(dx * dx + dy * dy)
            if dist < 2.2:
                continue
            ang = math.atan2(dy, dx) + math.pi / 2.0
            sector = int(math.floor(ang / (math.pi / 6.0)))
            facet_ang = (sector + 0.5) * (math.pi / 6.0) - math.pi / 2.0
            nx = math.cos(facet_ang) * 0.85
            ny = math.sin(facet_ang) * 0.85
            alt = 0.08 if sector % 2 == 0 else -0.14
            px[x, y] = shade_metal(ice, nx, ny, 0.5, alt)
    px[15, 6] = (255, 255, 255, 255)
    px[10, 12] = (242, 252, 255, 255)
    return add_outline(img)


def make_badge_eclipse() -> Image.Image:
    """Badge 8: Crescent moon cradling a gleaming 4-point astral star."""
    img = Image.new("RGBA", (32, 32), TRANSPARENT)
    px = img.load()
    gold = [
        (98, 62, 18),
        (160, 106, 30),
        (218, 166, 52),
        (250, 218, 114),
        (255, 248, 202),
    ]
    violet = [
        (36, 18, 74),
        (70, 36, 138),
        (114, 70, 202),
        (168, 126, 238),
        (220, 198, 252),
    ]
    star_poly = [
        (20.2, 6.2),
        (21.4, 10.2),
        (25.4, 11.4),
        (21.4, 12.6),
        (20.2, 16.6),
        (19.0, 12.6),
        (15.0, 11.4),
        (19.0, 10.2),
    ]
    for y in range(2, 30):
        for x in range(2, 30):
            fx, fy = x + 0.5, y + 0.5
            d_outer = math.sqrt((fx - 15.2) ** 2 + (fy - 16.5) ** 2)
            d_cut = math.sqrt((fx - 19.8) ** 2 + (fy - 13.0) ** 2)
            in_moon = (d_outer <= 11.2) and (d_cut >= 8.2)
            in_star = point_in_poly(fx, fy, star_poly)
            if in_moon:
                edge = min(11.2 - d_outer, d_cut - 8.2)
                dx, dy = fx - 14.5, fy - 16.8
                if edge < 1.9:
                    px[x, y] = shade_metal(gold, dx / 9.8, dy / 9.8, 0.62)
                else:
                    px[x, y] = shade_metal(violet, dx / 9.5, dy / 9.5, 0.6, -0.04)
            elif in_star:
                dx, dy = fx - 20.2, fy - 11.4
                side = -0.32 if (dx + dy) < 0 else 0.48
                px[x, y] = shade_metal(gold, side, -0.25, 0.7, 0.16)
    px[8, 12] = (255, 248, 206, 255)
    px[20, 9] = (255, 255, 232, 255)
    return add_outline(img)


def make_empty_badge_slot(filled: Image.Image) -> Image.Image:
    """Turn a filled badge silhouette into a recessed dark slot with crisp inner bevel."""
    w, h = filled.size
    src = filled.load()
    slot = Image.new("RGBA", (w, h), TRANSPARENT)
    dst = slot.load()
    mask = [[src[x, y][3] == 255 for x in range(w)] for y in range(h)]
    for y in range(h):
        for x in range(w):
            if not mask[y][x]:
                continue
            has_n = y > 0 and mask[y - 1][x]
            has_s = y < h - 1 and mask[y + 1][x]
            has_w = x > 0 and mask[y][x - 1]
            has_e = x < w - 1 and mask[y][x + 1]
            if not has_n or not has_w:
                dst[x, y] = (16, 14, 22, 255)
            elif not has_s or not has_e:
                dst[x, y] = (72, 68, 88, 255)
            else:
                n2 = y > 1 and mask[y - 2][x]
                w2 = x > 1 and mask[y][x - 2]
                s2 = y < h - 2 and mask[y + 2][x]
                e2 = x < w - 2 and mask[y][x + 2]
                if not n2 or not w2:
                    dst[x, y] = (24, 22, 32, 255)
                elif not s2 or not e2:
                    dst[x, y] = (48, 44, 62, 255)
                else:
                    dst[x, y] = (34, 32, 46, 255)
    return slot


def build_badges() -> Tuple[Image.Image, List[str]]:
    order = [
        "verdant",
        "cinder",
        "tide",
        "volt",
        "plume",
        "bastion",
        "prism",
        "eclipse",
    ]
    makers = [
        make_badge_verdant,
        make_badge_cinder,
        make_badge_tide,
        make_badge_volt,
        make_badge_plume,
        make_badge_bastion,
        make_badge_prism,
        make_badge_eclipse,
    ]
    sheet = Image.new("RGBA", (32 * len(makers), 64), TRANSPARENT)
    for i, fn in enumerate(makers):
        b = fn()
        s = make_empty_badge_slot(b)
        sheet.paste(b, (i * 32, 0))
        sheet.paste(s, (i * 32, 32))
    return sheet, order


# ---------------------------------------------------------------------------
# 4. trainercard.png — 480x270 opaque (deep red + charcoal)
# ---------------------------------------------------------------------------


def build_trainercard() -> Tuple[Image.Image, Dict[str, Dict[str, int]], List[Dict[str, int]]]:
    w, h = 480, 270
    img = Image.new("RGBA", (w, h), hex_rgba("#19151C"))
    px = img.load()

    # Subtle diagonal-weave dark burgundy charcoal background + upper-left sheen
    for y in range(h):
        for x in range(w):
            t = max(0.0, min(1.0, (x * 0.55 + y) / (w * 0.55 + h)))
            base = dither_ramp(
                x,
                y,
                [(48, 20, 28), (32, 18, 24), (24, 17, 22), (18, 15, 20)],
                t,
            )
            # Subtle diamond weave texture
            if ((x + y) % 12 == 0) or ((x - y) % 12 == 0):
                base = (
                    min(255, base[0] + 6),
                    min(255, base[1] + 4),
                    min(255, base[2] + 5),
                    255,
                )
            px[x, y] = base

    # Header accent bar (top)
    for y in range(0, 28):
        for x in range(w):
            if y < 22:
                grad = dither_ramp(
                    x,
                    y,
                    [(166, 38, 56), (132, 28, 44), (92, 20, 32)],
                    x / float(w - 1),
                )
                px[x, y] = grad
            elif y == 22:
                px[x, y] = hex_rgba("#E87484")
            elif y == 23:
                px[x, y] = hex_rgba("#6E1626")
            elif y < 26:
                px[x, y] = hex_rgba("#291E26")
            else:
                px[x, y] = hex_rgba("#14121B")

    # Subtle geometric notch chevrons on right side of header bar
    for k in range(3):
        bx = 420 + k * 16
        for y in range(4, 19):
            shift = y - 4
            for x in range(bx - shift // 2, bx - shift // 2 + 5):
                if 0 <= x < w:
                    px[x, y] = hex_rgba("#B83346" if k % 2 == 0 else "#751B2A")

    # Bottom footer accent rail
    for y in range(254, h):
        for x in range(w):
            if y == 254:
                px[x, y] = hex_rgba("#14121B")
            elif y == 255:
                px[x, y] = hex_rgba("#9E283A")
            elif y == 256:
                px[x, y] = hex_rgba("#521520")
            else:
                px[x, y] = hex_rgba("#241921")

    # Main outer card body (cut corners)
    draw_panel(
        img,
        x=16,
        y=34,
        w=448,
        h=214,
        chamfer=8,
        fill=hex_rgba("#2B252E"),
        border_outer=OUTLINE,
        rim_hi=hex_rgba("#D94A5E"),
        rim_mid=hex_rgba("#942838"),
        rim_sh=hex_rgba("#571622"),
        inner_shadow=hex_rgba("#382C36"),
    )
    # Subtle horizontal brushed lines inside main card
    for y in range(38, 244):
        for x in range(20, 460):
            if in_chamfer_rect(x, y, 19, 37, 442, 208, 6):
                if (y % 4 == 0) and px[x, y] == hex_rgba("#2B252E"):
                    px[x, y] = hex_rgba("#262129")

    # Crisp accent horizontal divider between upper card and badge strip
    for x in range(28, 452):
        px[x, 184] = hex_rgba("#18141C")
        px[x, 185] = hex_rgba("#7A202F")

    # Subtle decorative rivets on outer card corners
    for rx, ry in ((26, 42), (452, 42), (26, 238), (452, 238)):
        for dy in range(2):
            for dx in range(2):
                px[rx + dx, ry + dy] = hex_rgba("#E07B89" if (dx + dy == 0) else "#591A26")

    # Empty panels (no text!)
    panels = {
        "name": {"x": 32, "y": 50, "width": 288, "height": 42},
        "money": {"x": 32, "y": 104, "width": 288, "height": 34},
        "info": {"x": 32, "y": 148, "width": 288, "height": 26},
        "portrait": {"x": 348, "y": 51, "width": 96, "height": 120},
        "badge_strip": {"x": 32, "y": 194, "width": 416, "height": 42},
    }

    # Draw recessed left panels
    for key in ("name", "money", "info"):
        p = panels[key]
        draw_panel(
            img,
            x=p["x"],
            y=p["y"],
            w=p["width"],
            h=p["height"],
            chamfer=4,
            fill=hex_rgba("#1A171E"),
            border_outer=hex_rgba("#110E14"),
            rim_hi=hex_rgba("#5C4854"),
            rim_mid=hex_rgba("#3D303A"),
            rim_sh=hex_rgba("#2B232A"),
            recessed=True,
        )
        # Left red accent bar inside each empty slot (leaves clean room for text)
        for ry in range(p["y"] + 6, p["y"] + p["height"] - 6):
            px[p["x"] + 5, ry] = hex_rgba("#C7364B")
            px[p["x"] + 6, ry] = hex_rgba("#872132")

    # Portrait frame around EXACT 96x120 empty inner opening
    pf = panels["portrait"]
    draw_panel(
        img,
        x=pf["x"] - 5,
        y=pf["y"] - 5,
        w=pf["width"] + 10,
        h=pf["height"] + 10,
        chamfer=5,
        fill=hex_rgba("#571B26"),
        border_outer=OUTLINE,
        rim_hi=hex_rgba("#EE7284"),
        rim_mid=hex_rgba("#B02E42"),
        rim_sh=hex_rgba("#4A121D"),
    )
    # Exact 96x120 recessed interior
    for y in range(pf["y"], pf["y"] + pf["height"]):
        for x in range(pf["x"], pf["x"] + pf["width"]):
            t = (y - pf["y"]) / float(pf["height"] - 1)
            col = dither_ramp(x, y, [(34, 24, 32), (24, 19, 26), (19, 15, 22)], t)
            if (x - pf["x"]) % 8 == 0 or (y - pf["y"]) % 8 == 0:
                col = (col[0] + 4, col[1] + 3, col[2] + 4, 255)
            px[x, y] = col
    # Inner 1px crisp dark border right along the edge outside the 96x120 opening
    for x in range(pf["x"] - 1, pf["x"] + pf["width"] + 1):
        px[x, pf["y"] - 1] = OUTLINE
        px[x, pf["y"] + pf["height"]] = OUTLINE
    for y in range(pf["y"] - 1, pf["y"] + pf["height"] + 1):
        px[pf["x"] - 1, y] = OUTLINE
        px[pf["x"] + pf["width"], y] = OUTLINE

    # Badge strip recessed empty panel
    bs = panels["badge_strip"]
    draw_panel(
        img,
        x=bs["x"],
        y=bs["y"],
        w=bs["width"],
        h=bs["height"],
        chamfer=5,
        fill=hex_rgba("#18151C"),
        border_outer=OUTLINE,
        rim_hi=hex_rgba("#5E4854"),
        rim_mid=hex_rgba("#3E3038"),
        rim_sh=hex_rgba("#292128"),
        recessed=True,
    )
    # 8 subtle corner bracket guides inside the badge strip (fits 32x32 badges cleanly)
    badge_slots: List[Dict[str, int]] = []
    slot_w, slot_h = 32, 32
    gap = 18
    total_w = 8 * slot_w + 7 * gap  # 256 + 126 = 382
    start_x = bs["x"] + (bs["width"] - total_w) // 2
    start_y = bs["y"] + (bs["height"] - slot_h) // 2
    tick = hex_rgba("#644C5C")
    for i in range(8):
        sx = start_x + i * (slot_w + gap)
        sy = start_y
        badge_slots.append({"x": sx, "y": sy, "width": slot_w, "height": slot_h})
        # Subtle L-ticks at corners (4px) without drawing inside slot center
        for d in range(3):
            px[sx - 1 + d, sy - 1] = tick
            px[sx - 1, sy - 1 + d] = tick
            px[sx + slot_w - d, sy - 1] = tick
            px[sx + slot_w, sy - 1 + d] = tick
            px[sx - 1 + d, sy + slot_h] = tick
            px[sx - 1, sy + slot_h - d] = tick
            px[sx + slot_w - d, sy + slot_h] = tick
            px[sx + slot_w, sy + slot_h - d] = tick

    return img, panels, badge_slots


# ---------------------------------------------------------------------------
# 5. pokedex.png — 480x270 opaque (crimson red + charcoal)
# ---------------------------------------------------------------------------


def build_pokedex() -> Tuple[Image.Image, Dict[str, Dict[str, int]]]:
    w, h = 480, 270
    img = Image.new("RGBA", (w, h), hex_rgba("#1A171D"))
    px = img.load()

    # Subtle crimson-tinted charcoal backdrop with crisp micro-grid
    for y in range(h):
        for x in range(w):
            t = max(0.0, min(1.0, (x * 0.4 + y) / (w * 0.4 + h)))
            col = dither_ramp(
                x,
                y,
                [(40, 18, 22), (28, 17, 21), (22, 16, 20), (17, 14, 18)],
                t,
            )
            if x % 16 == 0 or y % 16 == 0:
                col = (col[0] + 5, col[1] + 3, col[2] + 4, 255)
            px[x, y] = col

    # Stepped crimson index header bar (top)
    for y in range(0, 30):
        step_x = 185 if y < 22 else max(0, 185 - (y - 21) * 3)
        bar_h = 26 if y < 26 else 28
        for x in range(w):
            if y < 20 or (x < step_x and y < 26):
                col = dither_ramp(
                    x,
                    y,
                    [(208, 48, 60), (172, 34, 46), (128, 24, 34)],
                    x / float(w - 1),
                )
                px[x, y] = col
            elif y == 20 and x >= step_x:
                px[x, y] = hex_rgba("#FF828E")
            elif y == 21 and x >= step_x:
                px[x, y] = hex_rgba("#7A1622")
            elif y == 26 and x < step_x:
                px[x, y] = hex_rgba("#FF828E")
            elif y == 27 and x < step_x:
                px[x, y] = hex_rgba("#7A1622")
    # Small indicator lens pip in top-left header (original minimalist design)
    for dy in range(-5, 6):
        for dx in range(-5, 6):
            d = math.sqrt(dx * dx + dy * dy)
            cx, cy = 22 + dx, 12 + dy
            if d <= 5.2 and d > 4.0:
                px[cx, cy] = OUTLINE
            elif d <= 4.0 and d > 2.9:
                px[cx, cy] = hex_rgba("#DCE4EE")
            elif d <= 2.9:
                px[cx, cy] = hex_rgba("#A8F4FF") if (dx < 0 and dy < 0) else hex_rgba("#38A8D8")
    # Three tiny status pips beside the lens
    for i, col_h in enumerate(("#FF6B6B", "#FFD966", "#6BE08A")):
        sx = 34 + i * 8
        for dy in range(3):
            for dx in range(3):
                px[sx + dx, 9 + dy] = hex_rgba(col_h) if (dx + dy <= 2) else hex_rgba("#2B1A20")

    # Footer bar
    for y in range(252, h):
        for x in range(w):
            if y == 252:
                px[x, y] = OUTLINE
            elif y == 253:
                px[x, y] = hex_rgba("#C42B37")
            elif y == 254:
                px[x, y] = hex_rgba("#6E1722")
            else:
                px[x, y] = hex_rgba("#24181E")

    # Left outer list panel container
    draw_panel(
        img,
        x=16,
        y=36,
        w=220,
        h=208,
        chamfer=6,
        fill=hex_rgba("#28232B"),
        border_outer=OUTLINE,
        rim_hi=hex_rgba("#E85D6A"),
        rim_mid=hex_rgba("#A82A38"),
        rim_sh=hex_rgba("#5E1722"),
    )

    # Scrollbar track inside right edge of list panel
    sb_x, sb_y, sb_w, sb_h = 223, 44, 6, 192
    for y in range(sb_y, sb_y + sb_h):
        for x in range(sb_x, sb_x + sb_w):
            if x == sb_x or x == sb_x + sb_w - 1 or y == sb_y or y == sb_y + sb_h - 1:
                px[x, y] = hex_rgba("#14121B")
            else:
                px[x, y] = hex_rgba("#1D1921")
    # Small indicator thumb notch at top of track
    for y in range(sb_y + 2, sb_y + 28):
        for x in range(sb_x + 1, sb_x + sb_w - 1):
            px[x, y] = hex_rgba("#B83242") if x < sb_x + 3 else hex_rgba("#7A1D2A")

    # 8 empty list rows
    panels: Dict[str, Dict[str, int]] = {}
    row_x = 24
    row_w = 194
    row_h = 21
    row_gap = 3
    row_y0 = 46
    for i in range(8):
        ry = row_y0 + i * (row_h + row_gap)
        panels[f"list_row_{i}"] = {"x": row_x, "y": ry, "width": row_w, "height": row_h}
        draw_panel(
            img,
            x=row_x,
            y=ry,
            w=row_w,
            h=row_h,
            chamfer=3,
            fill=hex_rgba("#1B1820" if i % 2 == 0 else "#1F1B24"),
            border_outer=hex_rgba("#110E14"),
            rim_hi=hex_rgba("#524450"),
            rim_mid=hex_rgba("#382E37"),
            rim_sh=hex_rgba("#272027"),
            recessed=True,
        )
        # Tiny left red index tick on every row
        for dy in range(ry + 5, ry + row_h - 5):
            px[row_x + 4, dy] = hex_rgba("#B83242")

    # Right chassis wing behind the 128x128 picture frame
    draw_panel(
        img,
        x=250,
        y=36,
        w=214,
        h=142,
        chamfer=7,
        fill=hex_rgba("#2B252E"),
        border_outer=OUTLINE,
        rim_hi=hex_rgba("#E85D6A"),
        rim_mid=hex_rgba("#A82A38"),
        rim_sh=hex_rgba("#5E1722"),
    )
    # Decorative recessed vent slats flanking the 128x128 frame
    for side_x in (260, 434):
        for vy in range(60, 152, 8):
            for vx in range(side_x, side_x + 18):
                px[vx, vy] = hex_rgba("#18141C")
                px[vx, vy + 1] = hex_rgba("#4A2630")

    # EXACT 128x128 picture frame opening centered on right chassis
    pic_x = 293
    pic_y = 43
    pic_w = 128
    pic_h = 128
    panels["picture"] = {"x": pic_x, "y": pic_y, "width": pic_w, "height": pic_h}

    # Crisp metallic bezel right around the 128x128 inner opening
    draw_panel(
        img,
        x=pic_x - 4,
        y=pic_y - 4,
        w=pic_w + 8,
        h=pic_h + 8,
        chamfer=4,
        fill=hex_rgba("#751E2B"),
        border_outer=OUTLINE,
        rim_hi=hex_rgba("#F28894"),
        rim_mid=hex_rgba("#B83242"),
        rim_sh=hex_rgba("#4A121D"),
    )
    # Subtle quiet tech-grid background inside the empty 128x128 frame
    for y in range(pic_y, pic_y + pic_h):
        for x in range(pic_x, pic_x + pic_w):
            t = (y - pic_y) / float(pic_h - 1)
            col = dither_ramp(x, y, [(34, 29, 40), (26, 22, 32), (20, 17, 25)], t)
            if (x - pic_x) % 16 == 0 or (y - pic_y) % 16 == 0:
                col = (col[0] + 6, col[1] + 5, col[2] + 8, 255)
            px[x, y] = col
    # Dark 1px crisp inner rim outside the 128x128 window
    for x in range(pic_x - 1, pic_x + pic_w + 1):
        px[x, pic_y - 1] = OUTLINE
        px[x, pic_y + pic_h] = OUTLINE
    for y in range(pic_y - 1, pic_y + pic_h + 1):
        px[pic_x - 1, y] = OUTLINE
        px[pic_x + pic_w, y] = OUTLINE

    # Empty text panel below the 128x128 picture frame
    txt_x, txt_y, txt_w, txt_h = 250, 184, 214, 60
    panels["text"] = {"x": txt_x, "y": txt_y, "width": txt_w, "height": txt_h}
    draw_panel(
        img,
        x=txt_x,
        y=txt_y,
        w=txt_w,
        h=txt_h,
        chamfer=6,
        fill=hex_rgba("#1A171E"),
        border_outer=OUTLINE,
        rim_hi=hex_rgba("#E85D6A"),
        rim_mid=hex_rgba("#9E2838"),
        rim_sh=hex_rgba("#521520"),
    )
    # Subtle faint writing guide baseline ticks inside text panel
    for gy in (txt_y + 20, txt_y + 34, txt_y + 48):
        for gx in range(txt_x + 12, txt_x + txt_w - 12, 2):
            px[gx, gy] = hex_rgba("#27222D")

    return img, panels


# ---------------------------------------------------------------------------
# 6. options.png — 480x270 opaque (blue-grey + charcoal)
# ---------------------------------------------------------------------------


def build_options() -> Tuple[Image.Image, Dict[str, Dict[str, int]]]:
    w, h = 480, 270
    img = Image.new("RGBA", (w, h), hex_rgba("#191C22"))
    px = img.load()

    # Cool brushed slate blue-grey dark background
    for y in range(h):
        for x in range(w):
            t = max(0.0, min(1.0, (x * 0.4 + y) / (w * 0.4 + h)))
            col = dither_ramp(
                x,
                y,
                [(40, 49, 60), (29, 35, 44), (22, 26, 33), (17, 20, 26)],
                t,
            )
            if (x - y) % 18 == 0:
                col = (col[0] + 4, col[1] + 5, col[2] + 6, 255)
            px[x, y] = col

    # Top header bar
    for y in range(0, 28):
        for x in range(w):
            if y < 22:
                px[x, y] = dither_ramp(
                    x,
                    y,
                    [(86, 114, 140), (66, 90, 114), (48, 66, 86)],
                    x / float(w - 1),
                )
            elif y == 22:
                px[x, y] = hex_rgba("#B4CEE6")
            elif y == 23:
                px[x, y] = hex_rgba("#2B3D50")
            elif y < 26:
                px[x, y] = hex_rgba("#21262F")
            else:
                px[x, y] = OUTLINE

    # Footer accent rail
    for y in range(250, h):
        for x in range(w):
            if y == 250:
                px[x, y] = OUTLINE
            elif y == 251:
                px[x, y] = hex_rgba("#6E8FAD")
            elif y == 252:
                px[x, y] = hex_rgba("#384B5E")
            else:
                px[x, y] = hex_rgba("#1E232B")

    # Outer main panel frame
    draw_panel(
        img,
        x=20,
        y=38,
        w=440,
        h=202,
        chamfer=7,
        fill=hex_rgba("#262B34"),
        border_outer=OUTLINE,
        rim_hi=hex_rgba("#99B8D4"),
        rim_mid=hex_rgba("#5C7894"),
        rim_sh=hex_rgba("#334454"),
        inner_shadow=hex_rgba("#2F3642"),
    )

    # 7 empty option rows
    panels: Dict[str, Dict[str, int]] = {}
    row_x = 34
    row_w = 412
    row_h = 22
    gap = 4
    row_y0 = 49
    for i in range(7):
        ry = row_y0 + i * (row_h + gap)
        panels[f"row_{i}"] = {"x": row_x, "y": ry, "width": row_w, "height": row_h}
        draw_panel(
            img,
            x=row_x,
            y=ry,
            w=row_w,
            h=row_h,
            chamfer=3,
            fill=hex_rgba("#1B1F27" if i % 2 == 0 else "#1F242D"),
            border_outer=hex_rgba("#12151B"),
            rim_hi=hex_rgba("#56697D"),
            rim_mid=hex_rgba("#3C4B5C"),
            rim_sh=hex_rgba("#2A3440"),
            recessed=True,
        )
        # Subtle blue-grey left accent notch
        for dy in range(ry + 5, ry + row_h - 5):
            px[row_x + 5, dy] = hex_rgba("#7CA0BF")
            px[row_x + 6, dy] = hex_rgba("#4E6B85")
        # Subtle vertical divider mark separating label/value space without text
        for dy in range(ry + 6, ry + row_h - 6, 2):
            px[row_x + 220, dy] = hex_rgba("#323B47")

    return img, panels


# ---------------------------------------------------------------------------
# 7. saving.png — 8 frames of 24x24 in a row (192x24)
# ---------------------------------------------------------------------------


def build_saving() -> Tuple[Image.Image, List[str]]:
    """Looping 8-frame spinning octahedral crystal with flush gold girdle & clean sparkles."""
    frames = 8
    sheet = Image.new("RGBA", (24 * frames, 24), TRANSPARENT)
    cyan_ramp = [
        (16, 68, 108),
        (30, 124, 174),
        (68, 188, 228),
        (146, 232, 252),
        (232, 252, 255),
    ]
    gold_ramp = [
        (124, 76, 16),
        (184, 126, 26),
        (236, 188, 58),
        (255, 228, 124),
    ]

    # Clean elongated octahedron spinning around vertical Y axis
    top_v = (0.0, -6.4, 0.0)
    bot_v = (0.0, 6.4, 0.0)
    eq_r = 5.0
    pitch = 0.22
    cp, sp = math.cos(pitch), math.sin(pitch)

    def xform(v: Tuple[float, float, float], yaw: float) -> Tuple[float, float, float]:
        x, y, z = v
        cy, sy = math.cos(yaw), math.sin(yaw)
        x1 = x * cy + z * sy
        z1 = -x * sy + z * cy
        y2 = y * cp - z1 * sp
        z2 = y * sp + z1 * cp
        return (x1, y2, z2)

    def cross(a, b):
        return (
            a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0],
        )

    def sub(a, b):
        return (a[0] - b[0], a[1] - b[1], a[2] - b[2])

    for f in range(frames):
        frame = Image.new("RGBA", (24, 24), TRANSPARENT)
        px = frame.load()
        # 90-degree symmetry loop over 8 frames -> silky smooth continuous spin!
        yaw = f * (math.pi / (2.0 * frames))
        bob = round(math.sin(2.0 * math.pi * f / frames) * 0.85)
        cx, cy = 11.5, 11.5 + bob

        vt = xform(top_v, yaw)
        vb = xform(bot_v, yaw)
        eq = [
            xform((math.cos(i * math.pi / 2.0 + math.pi / 4.0) * eq_r, 0.0, math.sin(i * math.pi / 2.0 + math.pi / 4.0) * eq_r), yaw)
            for i in range(4)
        ]

        tris = []
        for i in range(4):
            a = eq[i]
            b = eq[(i + 1) % 4]
            tris.append((vt, b, a, True, i))
            tris.append((vb, a, b, False, i))

        visible = []
        for v0, v1, v2, is_top, fi in tris:
            n = normalize3(cross(sub(v1, v0), sub(v2, v0)))
            if n[2] > 0.02:
                avg_z = (v0[2] + v1[2] + v2[2]) / 3.0
                visible.append((avg_z, v0, v1, v2, n, is_top, fi))
        visible.sort(key=lambda t: t[0])

        # Rasterize crystal faces first
        for _, v0, v1, v2, n, is_top, fi in visible:
            poly = [(cx + v0[0], cy + v0[1]), (cx + v1[0], cy + v1[1]), (cx + v2[0], cy + v2[1])]
            # Distinct facet brightness between left/right & top/bottom
            boost = (0.08 if is_top else -0.14)
            col = shade_metal(cyan_ramp, n[0] * 1.15, n[1] * 0.9, n[2], boost)
            # Determine if pixel lies inside flush gold equatorial girdle band
            a_pt, b_pt = (v2, v1) if is_top else (v1, v2)
            for y in range(2, 22):
                for x in range(2, 22):
                    fx, fy = x + 0.5, y + 0.5
                    if not point_in_poly(fx, fy, poly):
                        continue
                    # Distance to equatorial segment inside this triangle
                    ax, ay = cx + a_pt[0], cy + a_pt[1]
                    bx, by = cx + b_pt[0], cy + b_pt[1]
                    ex, ey = bx - ax, by - ay
                    elen2 = ex * ex + ey * ey
                    if elen2 > 1e-6:
                        proj = max(0.0, min(1.0, ((fx - ax) * ex + (fy - ay) * ey) / elen2))
                        dist_eq = math.sqrt((fx - (ax + ex * proj)) ** 2 + (fy - (ay + ey * proj)) ** 2)
                    else:
                        dist_eq = 9.9
                    if dist_eq < 0.72:
                        px[x, y] = shade_metal(gold_ramp, n[0] * 0.9, -0.25, 0.7, 0.05)
                    else:
                        px[x, y] = col

        # Add clean crisp 1px specular ridge pip on upper-left top facet
        top_x = int(round(cx + vt[0]))
        top_y = int(round(cy + vt[1]))
        if 3 <= top_x <= 20 and 3 <= top_y + 2 <= 20 and px[top_x - 1, top_y + 2][3] == 255:
            px[top_x - 1, top_y + 2] = (255, 255, 255, 255)

        # Clean 1px dark outline
        frame = add_outline(frame)
        sheet.paste(frame, (f * 24, 0))

    return sheet, [f"frame_{i}" for i in range(frames)]


# ---------------------------------------------------------------------------
# 8. boxes.png — 4 cells of 240x160 in a row (960x160), quiet low-contrast
# ---------------------------------------------------------------------------


def draw_tree_canopy(px, w: int, h: int, cx: float, cy: float, rx: float, ry: float, col_hi: RGB, col_mid: RGB, col_sh: RGB, rng: random.Random) -> None:
    for y in range(max(0, int(cy - ry - 2)), min(h, int(cy + ry + 2))):
        for x in range(max(0, int(cx - rx - 2)), min(w, int(cx + rx + 2))):
            nx = (x - cx) / rx
            ny = (y - cy) / ry
            d = nx * nx + ny * ny
            if d <= 1.0 + 0.08 * math.sin(x * 0.65 + y * 0.4):
                shade = (nx * 0.45 + ny * 0.55) * 0.5 + 0.5
                px[x, y] = dither_ramp(x, y, [col_hi, col_mid, col_sh], shade)


def make_box_forest() -> Image.Image:
    """Quiet misty sage-green forest clearing wallpaper (240x160) with organic canopies."""
    w, h = 240, 160
    img = Image.new("RGBA", (w, h), (108, 128, 108, 255))
    px = img.load()
    rng = random.Random(101)

    # Soft misty morning sage sky
    sky_ramp = [(134, 152, 134), (118, 138, 120), (104, 124, 110)]
    for y in range(h):
        t = min(1.0, y / 106.0)
        for x in range(w):
            px[x, y] = dither_ramp(x, y, sky_ramp, t)

    # Smooth diagonal upper-left sunlight shafts (Bayer-blended, zero blocky stair-steps)
    for y in range(0, 128):
        for x in range(w):
            u = x - y * 0.55
            strength = 0.0
            for ray_u, ray_w in ((22.0, 26.0), (80.0, 20.0), (144.0, 18.0)):
                d = abs(u - ray_u) / ray_w
                if d < 1.0:
                    fall = (1.0 - d) * (1.0 - y / 150.0)
                    strength = max(strength, fall)
            if strength > 0.0:
                thr = (BAYER_4X4[y & 3][x & 3] + 0.5) / 16.0
                if strength * 0.85 > thr:
                    r, g, b, _ = px[x, y]
                    px[x, y] = (min(255, r + 9), min(255, g + 10), min(255, b + 6), 255)

    # Far hazy ridge silhouette
    for x in range(w):
        ridge_y = int(76 - 10 * math.sin(x * 0.032) - 6 * math.sin(x * 0.095 + 1.1))
        for y in range(max(0, ridge_y), h):
            px[x, y] = dither_ramp(x, y, [(98, 120, 102), (86, 108, 92)], min(1.0, (y - ridge_y) / 36.0))

    # Organic mid-ground layered rounded woodland & soft tufted pines
    for tx in range(10, w + 12, 24):
        cx = tx + rng.randint(-5, 5)
        top_y = rng.randint(52, 68)
        # 3 soft tiered bough crowns per pine instead of stiff cones
        for tier in range(3):
            cy = top_y + tier * 14
            rx = 9 + tier * 5 + rng.randint(-1, 2)
            ry = 8 + tier * 2
            draw_tree_canopy(px, w, h, cx, cy, rx, ry, (94, 120, 96), (78, 102, 82), (66, 88, 72), rng)

    # Soft misty veil over lower trees so background stays super quiet
    for y in range(74, 122):
        mist = 0.22 * math.sin((y - 74) / 48.0 * math.pi)
        for x in range(w):
            r, g, b, _ = px[x, y]
            px[x, y] = dither_pick(x, y, (r, g, b), (110, 132, 114), mist)

    # Soft rolling meadow floor
    for x in range(w):
        ground_y = int(112 + 4 * math.sin(x * 0.03 + 0.5) + 2 * math.cos(x * 0.07))
        for y in range(ground_y, h):
            t = min(1.0, (y - ground_y) / 48.0)
            px[x, y] = dither_ramp(x, y, [(96, 120, 88), (82, 104, 78), (70, 90, 68)], t)

    # Soft framing leafy bush canopies at left & right edges
    for cx, cy, rx, ry in (
        (14, 108, 22, 18),
        (36, 120, 20, 14),
        (228, 104, 24, 20),
        (202, 122, 22, 14),
    ):
        draw_tree_canopy(px, w, h, cx, cy, rx, ry, (96, 124, 88), (76, 102, 74), (62, 84, 64), rng)

    for _ in range(16):
        fx, fy = rng.randint(10, w - 10), rng.randint(120, h - 10)
        px[fx, fy] = (138, 156, 116, 255)
    for _ in range(8):
        px[rng.randint(16, w - 16), rng.randint(30, 100)] = (142, 160, 132, 255)

    return img


def make_box_sea() -> Image.Image:
    """Quiet coastal sea wallpaper (240x160) with soft shimmer & gentle foam curve."""
    w, h = 240, 160
    img = Image.new("RGBA", (w, h), (112, 138, 156, 255))
    px = img.load()
    rng = random.Random(202)

    horizon = 76
    sky_ramp = [(124, 148, 166), (136, 158, 174), (148, 166, 178)]
    for y in range(horizon):
        for x in range(w):
            px[x, y] = dither_ramp(x, y, sky_ramp, y / float(horizon))

    clouds = [(46, 34, 38, 9), (78, 30, 28, 10), (168, 44, 42, 10), (198, 40, 28, 8), (120, 56, 32, 6)]
    for cx, cy, rx, ry in clouds:
        for y in range(max(0, cy - ry), min(horizon, cy + ry)):
            for x in range(max(0, cx - rx), min(w, cx + rx)):
                nx = (x - cx) / float(rx)
                ny = (y - cy) / float(ry)
                if nx * nx + ny * ny <= 1.0 and ny <= 0.42:
                    px[x, y] = dither_ramp(x, y, [(162, 178, 186), (148, 164, 176)], (ny + 0.8) / 1.25)

    # Distant soft island headland
    for x in range(148, 224):
        frac = (x - 148) / 76.0
        ih = int(11 * math.sin(frac * math.pi) + 2.5 * math.sin(x * 0.25))
        for y in range(horizon - ih, horizon):
            px[x, y] = dither_ramp(x, y, [(112, 136, 150), (102, 126, 140)], (y - (horizon - ih)) / max(1.0, float(ih)))

    # Serene ocean body
    sea_ramp = [(102, 136, 156), (86, 120, 142), (72, 106, 128), (62, 92, 114)]
    for y in range(horizon, h):
        t = (y - horizon) / float(h - horizon)
        for x in range(w):
            px[x, y] = dither_ramp(x, y, sea_ramp, t)

    # Soft tapered sun reflection shimmer lane (no hard vertical edge)
    for y in range(horizon + 3, h - 16, 4):
        depth = (y - horizon) / float(h - horizon)
        half_span = 16.0 + depth * 36.0
        sun_cx = 58.0 + depth * 16.0
        for x in range(max(0, int(sun_cx - half_span)), min(w, int(sun_cx + half_span))):
            fall = 1.0 - abs(x - sun_cx) / half_span
            if rng.random() < fall * 0.42:
                px[x, y] = (138, 166, 180, 255)
        for _ in range(3):
            sx = rng.randint(8, w - 26)
            sw = rng.randint(8, 20)
            for x in range(sx, min(w, sx + sw)):
                px[x, y] = (114, 146, 164, 255)

    # Gentle curved shoreline with soft foam dither
    for x in range(w):
        shore = int(144 + 6 * math.sin(x * 0.022 + 0.8))
        if shore < h:
            px[x, shore] = (134, 156, 166, 255)
        if shore + 1 < h and (x % 3 != 0):
            px[x, shore + 1] = (118, 138, 148, 255)
        for y in range(shore + 2, h):
            px[x, y] = dither_ramp(x, y, [(120, 120, 114), (104, 104, 98)], (y - shore) / 14.0)

    return img


def make_box_cave() -> Image.Image:
    """Quiet slate-indigo subterranean cavern wallpaper (240x160)."""
    w, h = 240, 160
    img = Image.new("RGBA", (w, h), (58, 56, 72, 255))
    px = img.load()
    rng = random.Random(303)

    # Hazy central cavern glow fading gently outward (low contrast!)
    cx, cy = w * 0.46, h * 0.50
    cav_ramp = [(88, 92, 112), (72, 74, 92), (58, 58, 76), (48, 48, 62)]
    for y in range(h):
        for x in range(w):
            dx = (x - cx) / 138.0
            dy = (y - cy) / 92.0
            d = min(1.0, math.sqrt(dx * dx + dy * dy))
            px[x, y] = dither_ramp(x, y, cav_ramp, d)

    # Far layered cave pillar silhouettes
    for px_c, pw in ((64, 16), (176, 20)):
        for y in range(0, h):
            pinch = 1.0 - 0.35 * math.sin(y / float(h) * math.pi)
            hw = int(pw * pinch * 0.5 + 1.5 * math.sin(y * 0.14))
            for x in range(max(0, px_c - hw), min(w, px_c + hw)):
                side = (x - px_c) / max(1.0, float(hw))
                px[x, y] = dither_ramp(x, y, [(68, 70, 88), (54, 54, 70), (46, 46, 60)], side * 0.45 + 0.5)

    # Soft ceiling arch + rounded stalactites along top edge
    for x in range(w):
        edge = 18 + int(6 * math.cos((x - w * 0.5) * 0.024) + 12 * ((abs(x - w * 0.5) / (w * 0.5)) ** 2))
        if x % 19 in (0, 1, 2):
            edge += 8 + (x * 7) % 10
        elif x % 31 in (5, 6):
            edge += 14
        for y in range(0, min(h, edge)):
            t = min(1.0, (edge - y) / 20.0)
            px[x, y] = dither_ramp(x, y, [(58, 58, 74), (44, 44, 58)], t)

    # Soft stepped stone cavern floor
    for x in range(w):
        fl_y = int(124 + 5 * math.sin(x * 0.032 + 0.6) + 2 * math.cos(x * 0.11))
        for y in range(fl_y, h):
            t = min(1.0, (y - fl_y) / 36.0)
            px[x, y] = dither_ramp(x, y, [(66, 66, 84), (54, 54, 70), (44, 44, 58)], t)

    # Subtle small muted teal mineral crystals low on sides (never distracting)
    for bx, by, bh in ((28, 134, 14), (36, 138, 10), (206, 136, 12)):
        for dy in range(bh):
            hw = max(1, int((bh - dy) * 0.25))
            for dx in range(-hw, hw + 1):
                col = (94, 124, 132, 255) if dx < 0 else (68, 94, 104, 255)
                if 0 <= bx + dx < w and 0 <= by - dy < h:
                    px[bx + dx, by - dy] = col

    # Very faint dust motes
    for _ in range(14):
        px[rng.randint(24, w - 24), rng.randint(36, 118)] = (104, 116, 132, 255)

    return img


def make_box_night() -> Image.Image:
    """Quiet twilight indigo night sky wallpaper (240x160)."""
    w, h = 240, 160
    img = Image.new("RGBA", (w, h), (52, 58, 92, 255))
    px = img.load()
    rng = random.Random(404)

    # Smooth muted indigo-lavender twilight sky gradient
    sky_ramp = [(46, 54, 88), (58, 68, 106), (76, 86, 124), (96, 102, 136)]
    for y in range(h):
        t = min(1.0, y / 128.0)
        for x in range(w):
            px[x, y] = dither_ramp(x, y, sky_ramp, t)

    # Soft subtle crescent moon in upper-left
    mcx, mcy = 48.0, 34.0
    for y in range(18, 52):
        for x in range(32, 66):
            d_o = math.sqrt((x - mcx) ** 2 + (y - mcy) ** 2)
            d_c = math.sqrt((x - (mcx + 5.2)) ** 2 + (y - (mcy - 2.6)) ** 2)
            if d_o <= 11.0 and d_c >= 9.2:
                px[x, y] = (176, 180, 198, 255)
            elif d_o <= 15.0 and (BAYER_4X4[y & 3][x & 3] & 3) == 0:
                r, g, b, _ = px[x, y]
                px[x, y] = (min(255, r + 10), min(255, g + 10), min(255, b + 12), 255)

    # Soft scattered stars (quiet low-contrast specks)
    for _ in range(42):
        sx = rng.randint(6, w - 6)
        sy = rng.randint(6, 104)
        # Skip right over the moon disc
        if (sx - mcx) ** 2 + (sy - mcy) ** 2 < 18 ** 2:
            continue
        col = (146, 154, 182, 255) if rng.random() < 0.7 else (172, 178, 200, 255)
        px[sx, sy] = col
        if rng.random() < 0.12 and 1 < sx < w - 2 and 1 < sy < h - 2:
            dim = (112, 120, 152, 255)
            px[sx - 1, sy] = dim
            px[sx + 1, sy] = dim
            px[sx, sy - 1] = dim
            px[sx, sy + 1] = dim

    # Gentle layered misty mountain silhouettes
    for x in range(w):
        m1 = int(112 - 12 * math.sin(x * 0.024 + 0.4) - 6 * math.cos(x * 0.06))
        for y in range(m1, h):
            px[x, y] = dither_ramp(x, y, [(64, 70, 102), (52, 58, 88)], min(1.0, (y - m1) / 36.0))
    for x in range(w):
        m2 = int(128 - 9 * math.sin(x * 0.031 + 2.2) - 4 * math.sin(x * 0.08))
        for y in range(m2, h):
            px[x, y] = dither_ramp(x, y, [(48, 52, 82), (40, 44, 70)], min(1.0, (y - m2) / 30.0))

    return img


def build_boxes() -> Tuple[Image.Image, List[str]]:
    order = ["forest", "sea", "cave", "night_sky"]
    makers = [make_box_forest, make_box_sea, make_box_cave, make_box_night]
    sheet = Image.new("RGBA", (240 * len(makers), 160), (0, 0, 0, 255))
    for i, fn in enumerate(makers):
        sheet.paste(fn(), (i * 240, 0))
    return sheet, order


# ---------------------------------------------------------------------------
# Overview sheet (everything enlarged 3x nearest neighbour)
# ---------------------------------------------------------------------------


def make_checker(w: int, h: int, tile: int = 8) -> Image.Image:
    bg = Image.new("RGBA", (w, h), (38, 36, 46, 255))
    px = bg.load()
    for y in range(h):
        for x in range(w):
            if ((x // tile) + (y // tile)) & 1:
                px[x, y] = (52, 49, 62, 255)
    return bg


def scale3x(img: Image.Image) -> Image.Image:
    return img.resize((img.width * 3, img.height * 3), Image.NEAREST)


def build_overview(
    pockets: Image.Image,
    status: Image.Image,
    badges: Image.Image,
    saving: Image.Image,
    trainercard: Image.Image,
    pokedex: Image.Image,
    options: Image.Image,
    boxes: Image.Image,
) -> Image.Image:
    """Arrange every generated PNG enlarged strictly 3x nearest-neighbour."""
    # Sizes at 3x:
    # pockets: 360x72
    # status:  84x252
    # badges:  768x192
    # saving:  576x72
    # trainercard: 1440x810
    # pokedex:     1440x810
    # options:     1440x810
    # boxes:       2880x480
    pad = 36
    cw = 2880 + pad * 2
    # Row Y positions
    y_title = 24
    y_sprites = 72  # status (252 tall) sits cleanly alongside pockets/badges/saving
    y_screens_1 = y_sprites + 252 + 64
    y_screens_2 = y_screens_1 + 810 + 56
    y_boxes = y_screens_2 + 810 + 56
    ch = y_boxes + 480 + 48

    canvas = Image.new("RGBA", (cw, ch), hex_rgba("#16151C"))

    def label(x: int, y: int, text: str, col: RGBA = (224, 222, 232, 255)) -> None:
        # Draw text at 1x then scale 2x nearest? Keep 1x 5x7 crisp? On 2952px wide sheet, 2x bitmap font is super crisp!
        tw = text_5x7_width(text, spacing=1)
        tmp = Image.new("RGBA", (tw + 2, 9), TRANSPARENT)
        draw_text_5x7(tmp, 0, 0, text, col, spacing=1, shadow=(10, 9, 14, 255))
        tmp2 = tmp.resize((tmp.width * 2, tmp.height * 2), Image.NEAREST)
        canvas.alpha_composite(tmp2, (x, y))

    def paste_alpha_3x(x: int, y: int, img: Image.Image) -> None:
        s = scale3x(img)
        chk = make_checker(s.width, s.height, tile=12)
        chk.alpha_composite(s)
        canvas.paste(chk, (x, y))
        # Thin border
        px = canvas.load()
        for bx in range(x - 1, x + s.width + 1):
            px[bx, y - 1] = hex_rgba("#4A4658")
            px[bx, y + s.height] = hex_rgba("#4A4658")
        for by in range(y - 1, y + s.height + 1):
            px[x - 1, by] = hex_rgba("#4A4658")
            px[x + s.width, by] = hex_rgba("#4A4658")

    def paste_opaque_3x(x: int, y: int, img: Image.Image) -> None:
        s = scale3x(img)
        canvas.paste(s, (x, y))
        px = canvas.load()
        for bx in range(x - 1, x + s.width + 1):
            px[bx, y - 1] = hex_rgba("#4A4658")
            px[bx, y + s.height] = hex_rgba("#4A4658")
        for by in range(y - 1, y + s.height + 1):
            px[x - 1, by] = hex_rgba("#4A4658")
            px[x + s.width, by] = hex_rgba("#4A4658")

    label(pad, y_title, "BOUNDLESS REMASTER - MENUS OVERVIEW (3X NEAREST NEIGHBOUR)", (242, 210, 130, 255))

    # Row 1: transparent sprites & animations
    sx = pad
    label(sx, y_sprites, "STATUS.PNG (28X84 -> 7X 28X12)")
    paste_alpha_3x(sx, y_sprites + 22, status)

    bx = sx + 84 + 60
    label(bx, y_sprites, "BADGES.PNG (256X64 -> 8X2 OF 32X32)")
    paste_alpha_3x(bx, y_sprites + 22, badges)

    px_pos = bx + 768 + 60
    label(px_pos, y_sprites, "POCKETS.PNG (120X24 -> 5X 24X24)")
    paste_alpha_3x(px_pos, y_sprites + 22, pockets)

    label(px_pos, y_sprites + 130, "SAVING.PNG (192X24 -> 8X 24X24 LOOP)")
    paste_alpha_3x(px_pos, y_sprites + 152, saving)

    # Row 2: trainercard + pokedex
    label(pad, y_screens_1 - 24, "TRAINERCARD.PNG (480X270)")
    paste_opaque_3x(pad, y_screens_1, trainercard)

    x_right = pad + 1440 + 48 - 48  # keep inside cw: 2880+72=2952 -> two 1440 side-by-side = 2880!
    label(pad + 1440, y_screens_1 - 24, "POKEDEX.PNG (480X270)")
    # Slight overlap guard: widen canvas if needed -> let's just put x2 = pad + 1440 + 36? Better size canvas properly.
    # Actually handle spacing cleanly below:
    paste_opaque_3x(pad + 1440, y_screens_1, pokedex)

    # Row 3: options (centered)
    opt_x = pad + (2880 - 1440) // 2
    label(opt_x, y_screens_2 - 24, "OPTIONS.PNG (480X270)")
    paste_opaque_3x(opt_x, y_screens_2, options)

    # Row 4: boxes (full 2880x480)
    label(pad, y_boxes - 24, "BOXES.PNG (960X160 -> 4X 240X160: FOREST, SEA, CAVE, NIGHT SKY)")
    paste_opaque_3x(pad, y_boxes, boxes)

    return canvas


def build_overview_spaced(
    pockets: Image.Image,
    status: Image.Image,
    badges: Image.Image,
    saving: Image.Image,
    trainercard: Image.Image,
    pokedex: Image.Image,
    options: Image.Image,
    boxes: Image.Image,
) -> Image.Image:
    """Cleanly spaced overview sheet with every asset enlarged strictly 3x nearest-neighbour."""
    pad = 40
    gap = 40
    cw = max(2880, 1440 * 2 + gap) + pad * 2  # 3000px
    y_title = 24
    y_sprites = 72
    y_screens_1 = y_sprites + 286 + 56
    y_screens_2 = y_screens_1 + 810 + 60
    y_boxes = y_screens_2 + 810 + 60
    ch = y_boxes + 480 + 48

    canvas = Image.new("RGBA", (cw, ch), hex_rgba("#16151C"))

    def label(x: int, y: int, text: str, col: RGBA = (224, 222, 232, 255)) -> None:
        tw = text_5x7_width(text, spacing=1)
        tmp = Image.new("RGBA", (tw + 2, 9), TRANSPARENT)
        draw_text_5x7(tmp, 0, 0, text, col, spacing=1, shadow=(10, 9, 14, 255))
        tmp2 = tmp.resize((tmp.width * 2, tmp.height * 2), Image.NEAREST)
        canvas.alpha_composite(tmp2, (x, y))

    def border(x: int, y: int, w: int, h: int) -> None:
        px = canvas.load()
        for bx in range(x - 1, x + w + 1):
            px[bx, y - 1] = hex_rgba("#4E4A5C")
            px[bx, y + h] = hex_rgba("#4E4A5C")
        for by in range(y - 1, y + h + 1):
            px[x - 1, by] = hex_rgba("#4E4A5C")
            px[x + w, by] = hex_rgba("#4E4A5C")

    def paste_alpha_3x(x: int, y: int, img: Image.Image) -> None:
        s = scale3x(img)
        chk = make_checker(s.width, s.height, tile=12)
        chk.alpha_composite(s)
        canvas.paste(chk, (x, y))
        border(x, y, s.width, s.height)

    def paste_opaque_3x(x: int, y: int, img: Image.Image) -> None:
        s = scale3x(img)
        canvas.paste(s, (x, y))
        border(x, y, s.width, s.height)

    label(pad, y_title, "BOUNDLESS REMASTER - MENUS OVERVIEW (3X NEAREST NEIGHBOUR)", (242, 210, 130, 255))

    # Row 1: status, badges, pockets, saving
    sx = pad
    label(sx, y_sprites, "STATUS.PNG (28X84)")
    paste_alpha_3x(sx, y_sprites + 24, status)

    bx = sx + 84 + 140
    label(bx, y_sprites, "BADGES.PNG (256X64 -> 8X2 OF 32X32)")
    paste_alpha_3x(bx, y_sprites + 24, badges)

    px_pos = bx + 768 + 80
    label(px_pos, y_sprites, "POCKETS.PNG (120X24 -> 5X 24X24)")
    paste_alpha_3x(px_pos, y_sprites + 24, pockets)

    label(px_pos, y_sprites + 138, "SAVING.PNG (192X24 -> 8X 24X24 LOOP)")
    paste_alpha_3x(px_pos, y_sprites + 162, saving)

    # Row 2: trainercard + pokedex
    label(pad, y_screens_1 - 24, "TRAINERCARD.PNG (480X270)")
    paste_opaque_3x(pad, y_screens_1, trainercard)

    x_dex = pad + 1440 + gap
    label(x_dex, y_screens_1 - 24, "POKEDEX.PNG (480X270)")
    paste_opaque_3x(x_dex, y_screens_1, pokedex)

    # Row 3: options centered
    opt_x = (cw - 1440) // 2
    label(opt_x, y_screens_2 - 24, "OPTIONS.PNG (480X270)")
    paste_opaque_3x(opt_x, y_screens_2, options)

    # Row 4: boxes centered
    box_x = (cw - 2880) // 2
    label(box_x, y_boxes - 24, "BOXES.PNG (960X160 -> 4X 240X160: FOREST, SEA, CAVE, NIGHT SKY)")
    paste_opaque_3x(box_x, y_boxes, boxes)

    return canvas


# ---------------------------------------------------------------------------
# Verification Checks
# ---------------------------------------------------------------------------


def check_alpha_binary(name: str, img: Image.Image, must_be_opaque: bool = False) -> None:
    alphas = set(img.get_flattened_data(3))
    if must_be_opaque:
        assert alphas == {255}, f"{name}: expected opaque alpha {{255}}, got {sorted(alphas)}"
    else:
        assert alphas <= {0, 255}, f"{name}: non-binary alpha values found: {sorted(alphas)}"


def check_cell_margins(name: str, img: Image.Image, cell_w: int, cell_h: int, cols: int, rows: int) -> None:
    """Assert no opaque pixel touches the outer 1px edge of any cell."""
    px = img.load()
    for r in range(rows):
        for c in range(cols):
            ox, oy = c * cell_w, r * cell_h
            for y in range(cell_h):
                for x in range(cell_w):
                    if x == 0 or y == 0 or x == cell_w - 1 or y == cell_h - 1:
                        a = px[ox + x, oy + y][3]
                        assert a == 0, f"{name} cell ({c},{r}): opaque pixel touches edge at local ({x},{y})"


def check_animation_loop(name: str, img: Image.Image, frame_w: int, frame_h: int, frames: int) -> None:
    """Assert every frame is non-empty, padded, and ends fit smoothly inside bounds."""
    check_cell_margins(name, img, frame_w, frame_h, frames, 1)
    first_bbox = img.crop((0, 0, frame_w, frame_h)).getbbox()
    last_bbox = img.crop(((frames - 1) * frame_w, 0, frames * frame_w, frame_h)).getbbox()
    assert first_bbox is not None and last_bbox is not None, f"{name}: empty start or end frame"
    for f in range(frames):
        bbox = img.crop((f * frame_w, 0, (f + 1) * frame_w, frame_h)).getbbox()
        assert bbox is not None, f"{name}: empty frame {f}"
        l, t, r, b = bbox
        assert l >= 1 and t >= 1 and r <= frame_w - 1 and b <= frame_h - 1, (
            f"{name}: frame {f} bbox {bbox} violates 1px margin inside {frame_w}x{frame_h}"
        )


def check_panels(screen_name: str, width: int, height: int, panels: Dict[str, Dict[str, int]]) -> None:
    items = list(panels.items())
    for k, p in items:
        x, y, pw, ph = p["x"], p["y"], p["width"], p["height"]
        assert pw > 0 and ph > 0, f"{screen_name}.{k}: non-positive size"
        assert x >= 0 and y >= 0 and x + pw <= width and y + ph <= height, (
            f"{screen_name}.{k}: rect {(x, y, pw, ph)} outside {width}x{height}"
        )
    for i in range(len(items)):
        k1, a = items[i]
        for j in range(i + 1, len(items)):
            k2, b = items[j]
            overlap_x = max(0, min(a["x"] + a["width"], b["x"] + b["width"]) - max(a["x"], b["x"]))
            overlap_y = max(0, min(a["y"] + a["height"], b["y"] + b["height"]) - max(a["y"], b["y"]))
            assert overlap_x == 0 or overlap_y == 0, (
                f"{screen_name}: panels {k1} and {k2} overlap by {overlap_x}x{overlap_y}"
            )


def box_luminance_stats(img: Image.Image, order: List[str]) -> Dict[str, Dict[str, float]]:
    stats = {}
    for i, name in enumerate(order):
        cell = img.crop((i * 240, 0, (i + 1) * 240, 160))
        lums = []
        for r, g, b, _ in cell.get_flattened_data():
            lums.append(0.2126 * r + 0.7152 * g + 0.0722 * b)
        lo, hi = min(lums), max(lums)
        mean = sum(lums) / len(lums)
        std = math.sqrt(sum((v - mean) ** 2 for v in lums) / len(lums))
        stats[name] = {"min": round(lo, 1), "max": round(hi, 1), "std": round(std, 1)}
    return stats


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    pockets, pockets_order = build_pockets()
    status, status_order = build_status()
    badges, badges_order = build_badges()
    trainercard, tc_panels, tc_badge_slots = build_trainercard()
    pokedex, dex_panels = build_pokedex()
    options, opt_panels = build_options()
    saving, saving_order = build_saving()
    boxes, boxes_order = build_boxes()
    overview = build_overview_spaced(
        pockets, status, badges, saving, trainercard, pokedex, options, boxes
    )

    files = {
        "pockets.png": pockets,
        "status.png": status,
        "badges.png": badges,
        "trainercard.png": trainercard,
        "pokedex.png": pokedex,
        "options.png": options,
        "saving.png": saving,
        "boxes.png": boxes,
        "overview.png": overview,
    }
    for fname, im in files.items():
        im.save(OUT_DIR / fname)

    meta = {
        "style": {
            "outline_hex": "#14121B",
            "light_direction": "upper_left",
            "alpha_mode": "binary_0_or_255",
        },
        "assets": {
            "pockets": {
                "file": "pockets.png",
                "width": pockets.width,
                "height": pockets.height,
                "cell_width": 24,
                "cell_height": 24,
                "cols": 5,
                "rows": 1,
                "order": pockets_order,
            },
            "status": {
                "file": "status.png",
                "width": status.width,
                "height": status.height,
                "cell_width": 28,
                "cell_height": 12,
                "cols": 1,
                "rows": 7,
                "order": status_order,
            },
            "badges": {
                "file": "badges.png",
                "width": badges.width,
                "height": badges.height,
                "cell_width": 32,
                "cell_height": 32,
                "cols": 8,
                "rows": 2,
                "row_order": ["filled", "empty_slot"],
                "order": badges_order,
            },
            "saving": {
                "file": "saving.png",
                "width": saving.width,
                "height": saving.height,
                "cell_width": 24,
                "cell_height": 24,
                "cols": 8,
                "rows": 1,
                "frames": 8,
                "loop": True,
                "order": saving_order,
            },
            "boxes": {
                "file": "boxes.png",
                "width": boxes.width,
                "height": boxes.height,
                "cell_width": 240,
                "cell_height": 160,
                "cols": 4,
                "rows": 1,
                "order": boxes_order,
            },
        },
        "screens": {
            "trainercard": {
                "file": "trainercard.png",
                "width": 480,
                "height": 270,
                "accent": "deep_red",
                "panels": tc_panels,
                "badge_slots_inside_strip": tc_badge_slots,
            },
            "pokedex": {
                "file": "pokedex.png",
                "width": 480,
                "height": 270,
                "accent": "crimson_red",
                "panels": dex_panels,
            },
            "options": {
                "file": "options.png",
                "width": 480,
                "height": 270,
                "accent": "blue_grey",
                "panels": opt_panels,
            },
        },
    }
    (OUT_DIR / "menus.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    # Automated checks
    assert pockets.size == (120, 24)
    assert status.size == (28, 84)
    assert badges.size == (256, 64)
    assert trainercard.size == (480, 270)
    assert pokedex.size == (480, 270)
    assert options.size == (480, 270)
    assert saving.size == (192, 24)
    assert boxes.size == (960, 160)

    check_alpha_binary("pockets.png", pockets, must_be_opaque=False)
    check_alpha_binary("status.png", status, must_be_opaque=False)
    check_alpha_binary("badges.png", badges, must_be_opaque=False)
    check_alpha_binary("saving.png", saving, must_be_opaque=False)
    check_alpha_binary("trainercard.png", trainercard, must_be_opaque=True)
    check_alpha_binary("pokedex.png", pokedex, must_be_opaque=True)
    check_alpha_binary("options.png", options, must_be_opaque=True)
    check_alpha_binary("boxes.png", boxes, must_be_opaque=True)
    check_alpha_binary("overview.png", overview, must_be_opaque=True)

    check_cell_margins("pockets.png", pockets, 24, 24, 5, 1)
    check_cell_margins("badges.png", badges, 32, 32, 8, 2)
    check_animation_loop("saving.png", saving, 24, 24, 8)

    check_panels("trainercard", 480, 270, tc_panels)
    check_panels("pokedex", 480, 270, dex_panels)
    check_panels("options", 480, 270, opt_panels)

    assert tc_panels["portrait"]["width"] == 96 and tc_panels["portrait"]["height"] == 120
    assert dex_panels["picture"]["width"] == 128 and dex_panels["picture"]["height"] == 128
    assert len([k for k in dex_panels if k.startswith("list_row_")]) == 8
    assert len([k for k in opt_panels if k.startswith("row_")]) == 7

    # Also verify badge_slots lie inside badge_strip and don't overlap each other
    bs = tc_panels["badge_strip"]
    for i, s in enumerate(tc_badge_slots):
        assert (
            s["x"] >= bs["x"]
            and s["y"] >= bs["y"]
            and s["x"] + s["width"] <= bs["x"] + bs["width"]
            and s["y"] + s["height"] <= bs["y"] + bs["height"]
        ), f"badge_slot {i} outside badge_strip"

    stats = box_luminance_stats(boxes, boxes_order)
    print("ALL CHECKS PASSED")
    for fname, im in files.items():
        print(f"  {fname}: {im.size[0]}x{im.size[1]} alpha={sorted(set(im.get_flattened_data(3)))}")
    print("  boxes luminance stats:", json.dumps(stats))


if __name__ == "__main__":
    main()
