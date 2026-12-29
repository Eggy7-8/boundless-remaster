"""Original HD-2D / DS-style pixel-art battle effects sprite sheet generator.

Generates:
  - effects.png    (384x1056 RGBA, 8 frames x 22 rows, 48x48 cells, crisp pixel art)
  - effects.json   ({"cell":48,"frames":8,"fps":20,"rows":{...}})
  - effects_x4.png (1536x4224 nearest-neighbour preview on mid-grey background)
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Callable

from PIL import Image

CELL = 48
FRAMES = 8
FPS = 20

ROW_NAMES = [
    "Normal",
    "Fighting",
    "Flying",
    "Poison",
    "Ground",
    "Rock",
    "Bug",
    "Ghost",
    "Steel",
    "Fire",
    "Water",
    "Grass",
    "Electric",
    "Psychic",
    "Ice",
    "Dragon",
    "Dark",
    "Fairy",
    "Hit",
    "Heal",
    "StatUp",
    "StatDown",
]

# Palette colors per row: index 0 is always transparent (0, 0, 0, 0).
# Indices 1..k are opaque RGB tuples (at most 8 colors per row).
PALETTES: dict[str, list[tuple[int, int, int]]] = {
    "Normal": [
        (44, 42, 54),     # 1 dark outline
        (108, 108, 128),  # 2 slate
        (172, 172, 188),  # 3 silver-grey
        (228, 224, 210),  # 4 warm cream
        (255, 236, 172),  # 5 pale gold
        (255, 255, 255),  # 6 white core
    ],
    "Fighting": [
        (64, 18, 20),     # 1 dark maroon outline
        (164, 36, 32),    # 2 crimson
        (228, 82, 38),    # 3 vermilion
        (250, 148, 52),   # 4 orange
        (255, 218, 96),   # 5 warm yellow
        (255, 250, 236),  # 6 flash white
    ],
    "Flying": [
        (36, 66, 92),     # 1 deep sky-slate outline
        (84, 148, 200),   # 2 sky blue
        (146, 208, 238),  # 3 pale cyan
        (196, 224, 236),  # 4 feather silver
        (224, 246, 255),  # 5 wind mist
        (255, 255, 255),  # 6 pure white
    ],
    "Poison": [
        (40, 14, 54),     # 1 deep plum outline
        (96, 32, 128),    # 2 dark violet
        (162, 58, 204),   # 3 toxic purple
        (216, 98, 234),   # 4 vivid magenta
        (146, 232, 74),   # 5 acid lime
        (236, 252, 196),  # 6 toxic highlight
    ],
    "Ground": [
        (52, 32, 18),     # 1 dark umber outline
        (108, 68, 36),    # 2 earth brown
        (158, 106, 60),   # 3 clay
        (208, 156, 92),   # 4 ochre sand
        (238, 204, 150),  # 5 pale dust
        (252, 236, 204),  # 6 impact grit
    ],
    "Rock": [
        (44, 38, 34),     # 1 dark charcoal-brown
        (90, 80, 70),     # 2 shadow stone
        (138, 124, 108),  # 3 mid stone
        (184, 168, 146),  # 4 light stone
        (224, 212, 192),  # 5 facet edge
        (255, 242, 206),  # 6 chip spark
    ],
    "Bug": [
        (28, 46, 18),     # 1 deep forest outline
        (74, 114, 34),    # 2 olive carapace
        (136, 188, 48),   # 3 lime green
        (198, 234, 84),   # 4 chartreuse
        (226, 248, 224),  # 5 wing sheen
        (246, 174, 46),   # 6 amber eye/accent
    ],
    "Ghost": [
        (24, 14, 48),     # 1 abyssal indigo
        (64, 34, 108),    # 2 deep phantom
        (118, 68, 178),   # 3 spectral violet
        (174, 124, 226),  # 4 eerie lavender
        (222, 200, 252),  # 5 pale ectoplasm
        (138, 246, 236),  # 6 wisp cyan
    ],
    "Steel": [
        (38, 46, 58),     # 1 gunmetal outline
        (86, 100, 118),   # 2 steel shadow
        (142, 158, 178),  # 3 chrome mid
        (202, 216, 230),  # 4 bright silver
        (255, 255, 255),  # 5 specular white
        (255, 178, 68),   # 6 weld spark
    ],
    "Fire": [
        (66, 16, 16),     # 1 deep ember outline
        (168, 34, 22),    # 2 crimson
        (232, 92, 24),    # 3 flame orange
        (250, 178, 44),   # 4 golden yellow
        (255, 236, 124),  # 5 pale yellow
        (255, 254, 232),  # 6 white core
    ],
    "Water": [
        (18, 46, 98),     # 1 deep navy outline
        (36, 96, 176),    # 2 ocean blue
        (64, 162, 232),   # 3 bright aqua
        (128, 216, 250),  # 4 sky cyan
        (204, 244, 255),  # 5 seafoam
        (255, 255, 255),  # 6 pure white
    ],
    "Grass": [
        (22, 56, 24),     # 1 deep pine outline
        (46, 114, 42),    # 2 leaf dark
        (88, 172, 58),    # 3 vibrant leaf
        (148, 216, 78),   # 4 fresh green
        (212, 244, 132),  # 5 sunlit tip
        (246, 252, 220),  # 6 petal highlight
    ],
    "Electric": [
        (48, 38, 14),     # 1 dark bronze outline
        (148, 108, 18),   # 2 deep amber
        (232, 184, 28),   # 3 electric gold
        (255, 236, 74),   # 4 bright yellow
        (255, 252, 172),  # 5 pale lemon
        (255, 255, 255),  # 6 white arc
    ],
    "Psychic": [
        (56, 18, 56),     # 1 deep plum outline
        (136, 36, 118),   # 2 dark magenta
        (216, 72, 176),   # 3 psychic pink
        (248, 134, 212),  # 4 neon rose
        (254, 198, 240),  # 5 pale psi
        (255, 250, 255),  # 6 white core
    ],
    "Ice": [
        (26, 62, 106),    # 1 deep glacier outline
        (66, 136, 198),   # 2 ice blue
        (124, 202, 240),  # 3 frost cyan
        (188, 238, 252),  # 4 pale frost
        (236, 252, 255),  # 5 ice sheen
        (255, 255, 255),  # 6 pure white
    ],
    "Dragon": [
        (38, 18, 68),     # 1 deep dragon indigo
        (74, 52, 158),    # 2 royal scale blue
        (126, 86, 216),   # 3 mystic violet
        (220, 72, 132),   # 4 dragon crimson
        (252, 176, 68),   # 5 wyrm gold
        (255, 248, 224),  # 6 flare white
    ],
    "Dark": [
        (18, 14, 28),     # 1 pitch void
        (46, 28, 66),     # 2 shadow plum
        (86, 48, 116),    # 3 dark dusk
        (164, 128, 198),  # 4 fang lavender-white
        (226, 46, 72),    # 5 crimson glint
        (254, 216, 228),  # 6 glint/fang edge
    ],
    "Fairy": [
        (88, 28, 68),     # 1 deep berry outline
        (186, 72, 146),   # 2 rose pink
        (244, 136, 200),  # 3 pastel pink
        (255, 194, 228),  # 4 blossom pink
        (255, 236, 136),  # 5 fairy gold
        (255, 255, 255),  # 6 twinkle white
    ],
    "Hit": [
        (58, 24, 16),     # 1 dark umber outline
        (178, 62, 24),    # 2 burnt orange
        (244, 132, 36),   # 3 bright orange
        (255, 214, 72),   # 4 impact yellow
        (255, 246, 176),  # 5 cream
        (255, 255, 255),  # 6 pure white
    ],
    "Heal": [
        (18, 74, 46),     # 1 deep emerald outline
        (40, 148, 86),    # 2 emerald
        (86, 214, 132),   # 3 bright mint
        (156, 246, 188),  # 4 soft mint
        (234, 255, 212),  # 5 warm glow
        (255, 255, 255),  # 6 pure white
    ],
    "StatUp": [
        (72, 18, 24),     # 1 deep crimson outline
        (184, 44, 38),    # 2 red-orange
        (242, 92, 54),    # 3 coral
        (255, 176, 64),   # 4 bright amber
        (255, 234, 140),  # 5 pale gold
        (255, 255, 255),  # 6 pure white
    ],
    "StatDown": [
        (20, 30, 74),     # 1 deep navy outline
        (46, 76, 168),    # 2 royal blue
        (82, 138, 224),   # 3 cobalt
        (138, 196, 248),  # 4 sky blue
        (204, 234, 255),  # 5 pale ice
        (255, 255, 255),  # 6 pure white
    ],
}


class CellBuffer:
    """Discrete 48x48 indexed pixel canvas with safe inner-margin clamping."""

    def __init__(self, size: int = CELL, margin: int = 1) -> None:
        self.size = size
        self.margin = margin
        self.grid: list[list[int]] = [[0] * size for _ in range(size)]

    def in_bounds(self, x: int, y: int) -> bool:
        return self.margin <= x < self.size - self.margin and self.margin <= y < self.size - self.margin

    def pset(self, x: int, y: int, c: int) -> None:
        if c <= 0:
            return
        if self.in_bounds(x, y):
            self.grid[y][x] = c

    def pget(self, x: int, y: int) -> int:
        if 0 <= x < self.size and 0 <= y < self.size:
            return self.grid[y][x]
        return 0

    def erase(self, x: int, y: int) -> None:
        if 0 <= x < self.size and 0 <= y < self.size:
            self.grid[y][x] = 0

    def line(self, x0: int, y0: int, x1: int, y1: int, c: int, thickness: int = 1) -> None:
        """Crisp Bresenham line."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        while True:
            if thickness <= 1:
                self.pset(x, y, c)
            elif thickness == 2:
                self.pset(x, y, c)
                self.pset(x + 1, y, c)
                self.pset(x, y + 1, c)
            else:
                self.circle(x, y, thickness * 0.5, c, fill=True)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def circle(self, cx: float, cy: float, r: float, c: int, fill: bool = True) -> None:
        if r < 0.4:
            self.pset(round(cx), round(cy), c)
            return
        x0 = max(self.margin, int(math.floor(cx - r - 1)))
        x1 = min(self.size - 1 - self.margin, int(math.ceil(cx + r + 1)))
        y0 = max(self.margin, int(math.floor(cy - r - 1)))
        y1 = min(self.size - 1 - self.margin, int(math.ceil(cy + r + 1)))
        r_out = (r + 0.35) ** 2
        r_in = max(0.0, r - 0.85) ** 2
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                d2 = (x - cx) ** 2 + (y - cy) ** 2
                if fill:
                    if d2 <= r_out:
                        self.pset(x, y, c)
                else:
                    if r_in <= d2 <= r_out:
                        self.pset(x, y, c)

    def ellipse(
        self,
        cx: float,
        cy: float,
        rx: float,
        ry: float,
        c: int,
        fill: bool = True,
        angle: float = 0.0,
        ring_thickness: float = 1.15,
    ) -> None:
        if rx <= 0.3 or ry <= 0.3:
            return
        bound = max(rx, ry) + 2
        x0 = max(self.margin, int(math.floor(cx - bound)))
        x1 = min(self.size - 1 - self.margin, int(math.ceil(cx + bound)))
        y0 = max(self.margin, int(math.floor(cy - bound)))
        y1 = min(self.size - 1 - self.margin, int(math.ceil(cy + bound)))
        ca = math.cos(-angle)
        sa = math.sin(-angle)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                dx = x - cx
                dy = y - cy
                ux = dx * ca - dy * sa
                uy = dx * sa + dy * ca
                val = math.sqrt((ux / rx) ** 2 + (uy / ry) ** 2)
                if fill:
                    if val <= 1.02:
                        self.pset(x, y, c)
                else:
                    step = ring_thickness / max(1.0, min(rx, ry))
                    if 1.0 - step <= val <= 1.02:
                        self.pset(x, y, c)

    def poly(self, pts: list[tuple[float, float]], c: int) -> None:
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y_min = max(self.margin, int(math.floor(min(ys))))
        y_max = min(self.size - 1 - self.margin, int(math.ceil(max(ys))))
        n = len(pts)
        for y in range(y_min, y_max + 1):
            py = y + 0.05
            intersections: list[float] = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= py < y2) or (y2 <= py < y1):
                    t = (py - y1) / (y2 - y1)
                    intersections.append(x1 + t * (x2 - x1))
            intersections.sort()
            for i in range(0, len(intersections) - 1, 2):
                x_start = max(self.margin, int(math.ceil(intersections[i] - 0.35)))
                x_end = min(self.size - 1 - self.margin, int(math.floor(intersections[i + 1] + 0.35)))
                for x in range(x_start, x_end + 1):
                    self.pset(x, y, c)

    def stamp(
        self,
        rows: list[str],
        cx: int,
        cy: int,
        mapping: dict[str, int],
        flip_x: bool = False,
        flip_y: bool = False,
    ) -> None:
        h = len(rows)
        w = len(rows[0]) if h else 0
        ox = cx - w // 2
        oy = cy - h // 2
        for r in range(h):
            sr = (h - 1 - r) if flip_y else r
            line = rows[sr]
            for col in range(w):
                sc = (w - 1 - col) if flip_x else col
                ch = line[sc]
                if ch in mapping:
                    self.pset(ox + col, oy + r, mapping[ch])

    def sparkle(self, cx: int, cy: int, arm: int, c_edge: int, c_core: int) -> None:
        """Crisp 4-point pixel sparkle star."""
        if arm <= 0:
            self.pset(cx, cy, c_core)
            return
        for d in range(1, arm + 1):
            c = c_core if d <= max(1, arm // 2) else c_edge
            self.pset(cx + d, cy, c)
            self.pset(cx - d, cy, c)
            self.pset(cx, cy + d, c)
            self.pset(cx, cy - d, c)
        if arm >= 3:
            self.pset(cx + 1, cy + 1, c_edge)
            self.pset(cx - 1, cy + 1, c_edge)
            self.pset(cx + 1, cy - 1, c_edge)
            self.pset(cx - 1, cy - 1, c_edge)
        self.pset(cx, cy, c_core)

    def outline(self, outline_c: int, diagonals: bool = False, only_colors: set[int] | None = None) -> None:
        """Adds a crisp 1px outline into empty neighbors."""
        offsets = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        if diagonals:
            offsets += [(-1, -1), (1, -1), (-1, 1), (1, 1)]
        to_paint: list[tuple[int, int]] = []
        for y in range(self.margin, self.size - self.margin):
            for x in range(self.margin, self.size - self.margin):
                if self.grid[y][x] != 0:
                    continue
                hit = False
                for dx, dy in offsets:
                    nx, ny = x + dx, y + dy
                    val = self.pget(nx, ny)
                    if val != 0 and val != outline_c:
                        if only_colors is None or val in only_colors:
                            hit = True
                            break
                if hit:
                    to_paint.append((x, y))
        for x, y in to_paint:
            self.grid[y][x] = outline_c

    def to_rgba(self, palette: list[tuple[int, int, int]]) -> Image.Image:
        img = Image.new("RGBA", (self.size, self.size), (0, 0, 0, 0))
        px = img.load()
        for y in range(self.size):
            for x in range(self.size):
                idx = self.grid[y][x]
                if idx > 0:
                    r, g, b = palette[idx - 1]
                    px[x, y] = (r, g, b, 255)
        return img


def star_poly(
    cx: float,
    cy: float,
    points: int,
    r_outer: float,
    r_inner: float,
    rot: float = 0.0,
) -> list[tuple[float, float]]:
    pts: list[tuple[float, float]] = []
    for i in range(points * 2):
        ang = rot + i * math.pi / points
        r = r_outer if i % 2 == 0 else r_inner
        pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    return pts


def draw_chevron_arrow(
    buf: CellBuffer,
    cx: int,
    cy: int,
    scale: int,
    direction: int,  # -1 = UP, +1 = DOWN
    c_body: int,
    c_hi: int,
) -> None:
    """Draws a crisp pixel-art arrow/chevron pointing up (-1) or down (+1)."""
    if scale <= 1:
        pts = [
            (cx, cy + direction * 4),
            (cx - 4, cy),
            (cx - 1, cy),
            (cx - 1, cy - direction * 4),
            (cx + 1, cy - direction * 4),
            (cx + 1, cy),
            (cx + 4, cy),
        ]
        buf.poly(pts, c_body)
        buf.line(cx, cy + direction * 3, cx - 2, cy + direction * 1, c_hi)
        buf.line(cx, cy + direction * 2, cx, cy - direction * 3, c_hi)
    else:
        pts = [
            (cx, cy + direction * 7),
            (cx - 7, cy),
            (cx - 3, cy),
            (cx - 3, cy - direction * 7),
            (cx + 3, cy - direction * 7),
            (cx + 3, cy),
            (cx + 7, cy),
        ]
        buf.poly(pts, c_body)
        buf.line(cx, cy + direction * 6, cx - 5, cy + direction * 1, c_hi)
        buf.line(cx - 1, cy + direction * 5, cx - 1, cy - direction * 6, c_hi)


# ---------------------------------------------------------------------------
# Hand-crafted pixel-art stamps
# ---------------------------------------------------------------------------

LEAF_STAMPS = [
    [
        "....11..",
        "...1451.",
        "..13451.",
        ".123531.",
        ".125321.",
        "125321..",
        ".1221...",
        "11......",
    ],
    [
        "..1111..",
        ".134541.",
        "12553321",
        ".122321.",
        "..1111..",
    ],
]

FEATHER_STAMPS = [
    [
        ".....11.",
        "....1561",
        "...14561",
        "..13541.",
        ".13431..",
        ".1231...",
        "1511....",
        "1.......",
    ],
    [
        ".11.....",
        "1651....",
        "16541...",
        ".14531..",
        "..13431.",
        "...1321.",
        "....1151",
        ".......1",
    ],
]

DROPLET_STAMPS = [
    [
        "..1..",
        ".141.",
        "13541",
        "12331",
        ".121.",
        "..1..",
    ],
    [
        "...1...",
        "..141..",
        ".13641.",
        "1256321",
        "1233321",
        "1223221",
        ".12221.",
        "..111..",
    ],
]

# Bold martial-arts punching fist (facing right, 21x15)
FIST_RIGHT_STAMP = [
    ".....111111111.......",
    "...1155544443311.....",
    "..155444144143221....",
    ".15444441331332221...",
    "144433331221222221...",
    "1333222222222222221..",
    "1332221111111222221..",
    ".12211444433112221...",
    ".1221443332221221....",
    "..11133222221111.....",
    "....122222221........",
    ".....1111111.........",
]

# Clean round toxic bubbles (diameter 5 and 7 — never boxy!)
BUBBLE_ROUND_5 = [
    ".111.",
    "15431",
    "14331",
    "13221",
    ".111.",
]

BUBBLE_ROUND_7 = [
    "..111..",
    ".15431.",
    "1543321",
    "1433321",
    "1332221",
    ".12221.",
    "..111..",
]

SKULL_CLOUD_STAMP = [
    "...111111...",
    "..13444431..",
    ".1345445431.",
    ".1311441131.",
    ".1311331131.",
    "..13311331..",
    "...123321...",
    "...121221...",
    "....1111....",
]

# Crisp winged moth/beetle sprites (11x9 and 9x7) — unmistakable insect wings + body!
MOTH_BIG_STAMP = [
    "..1.....1..",
    ".51..1..15.",
    "54511611545",
    "54513431545",
    ".512343215.",
    "..1233321..",
    ".512232215.",
    "541.121.145",
    ".1..111..1.",
]

MOTH_MED_STAMP = [
    ".55...55.",
    "545161545",
    "541343145",
    ".1123211.",
    "..12221..",
    "...111...",
]

GEAR_STAMP = [
    "...11..11...",
    "...141141...",
    ".1113443111.",
    "143321123341",
    "13321..12331",
    ".1121..1211.",
    ".1121..1211.",
    "13321..12331",
    "143321123341",
    ".1113443111.",
    "...141141...",
    "...11..11...",
]

HEART_STAMP = [
    ".11..11.",
    "14311331",
    "14433321",
    "13333221",
    ".132221.",
    "..1221..",
    "...11...",
]

PLUS_SMALL = [
    ".11.",
    "1431",
    "1321",
    ".11.",
]

PLUS_MED = [
    "..11..",
    "..141.",
    "114511",
    "134321",
    "..121.",
    "..11..",
]

PLUS_LARGE = [
    "...111...",
    "...141...",
    "...151...",
    "111464111",
    "134563221",
    "111332111",
    "...121...",
    "...121...",
    "...111...",
]


# ---------------------------------------------------------------------------
# Effect Generators (22 rows, 8 frames each)
# ---------------------------------------------------------------------------

def fx_normal(f: int, rng: random.Random) -> CellBuffer:
    """Kinetic shockwave burst: asymmetric starburst flash + expanding dust ring."""
    b = CellBuffer(margin=2)
    cx, cy = 24, 24

    if f == 0:
        b.poly(star_poly(cx, cy, 4, 6.5, 2.0, rot=0.2), 5)
        b.circle(cx, cy, 2.5, 6, fill=True)
    elif f in (1, 2, 3):
        # Asymmetric 8-point kinetic flash (alternating long/short rays)
        ro_main = [11, 16, 18][f - 1]
        ro_sub = [7, 11, 12][f - 1]
        pts: list[tuple[float, float]] = []
        for i in range(16):
            ang = i * math.pi / 8 + 0.12 * f
            if i % 2 == 1:
                r = 3.5 + f * 0.6
            elif i % 4 == 0:
                r = ro_main
            else:
                r = ro_sub
            pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
        b.poly(pts, 4 if f < 3 else 3)
        b.poly(star_poly(cx, cy, 4, ro_main * 0.65, 2.8, rot=0.12 * f), 5)
        b.circle(cx, cy, 3.5 if f == 3 else 2.5, 6, fill=True)
        # Expanding broken shockwave arcs
        if f >= 2:
            rr = 11 if f == 2 else 15
            for i in range(4):
                a0 = i * math.pi / 2 + 0.25
                for s in range(7):
                    ang = a0 + s * 0.14
                    b.pset(round(cx + math.cos(ang) * rr), round(cy + math.sin(ang) * rr), 3)
    elif f == 4:
        # Hollowed expanding shockwave + crisp radial speed lines
        for i in range(12):
            ang = i * math.pi / 6 + 0.2
            r1 = 10 if i % 2 == 0 else 13
            r2 = 19 if i % 2 == 0 else 17
            b.line(
                round(cx + math.cos(ang) * r1),
                round(cy + math.sin(ang) * r1),
                round(cx + math.cos(ang) * r2),
                round(cy + math.sin(ang) * r2),
                4 if i % 2 == 0 else 3,
            )
        b.sparkle(cx, cy, 4, 4, 6)
    elif f == 5:
        for i in range(8):
            ang = i * math.pi / 4 + 0.25
            x0 = round(cx + math.cos(ang) * 14)
            y0 = round(cy + math.sin(ang) * 14)
            x1 = round(cx + math.cos(ang) * 19)
            y1 = round(cy + math.sin(ang) * 19)
            b.line(x0, y0, x1, y1, 3)
            b.pset(x1, y1, 5)
    elif f == 6:
        for i in range(6):
            ang = i * math.pi / 3 + 0.2
            sx = round(cx + math.cos(ang) * 18)
            sy = round(cy + math.sin(ang) * 18)
            b.pset(sx, sy, 3)
            b.pset(round(cx + math.cos(ang) * 20), round(cy + math.sin(ang) * 20), 5 if i % 2 == 0 else 4)
    else:
        for i in range(4):
            ang = i * math.pi / 2 + 0.4
            b.pset(round(cx + math.cos(ang) * 20), round(cy + math.sin(ang) * 20), 3)
            b.pset(round(cx + math.cos(ang) * 21), round(cy + math.sin(ang) * 21), 4)

    b.outline(1, diagonals=False)
    return b


def fx_fighting(f: int, rng: random.Random) -> CellBuffer:
    """Fierce punching fist slamming right into a directional cone shockwave."""
    b = CellBuffer(margin=2)
    cx, cy = 24, 24
    fist_map = {"1": 1, "2": 2, "3": 3, "4": 4, "5": 5}

    if f == 0:
        # Motion streak + small fist charging from left
        b.line(6, 25, 16, 25, 4, thickness=2)
        b.line(8, 24, 16, 24, 6)
        b.stamp(FIST_RIGHT_STAMP, 17, cy, fist_map)
    elif f == 1:
        # Fist strikes center + vertical shock crescent
        b.stamp(FIST_RIGHT_STAMP, 20, cy, fist_map)
        b.ellipse(29, cy, 4.5, 11, 5, fill=False, ring_thickness=1.8)
        b.sparkle(29, cy, 5, 4, 6)
    elif f in (2, 3, 4):
        # Peak: huge punch impact + forward cone burst & shock-lines (NO enclosing ring!)
        if f in (2, 3):
            b.stamp(FIST_RIGHT_STAMP, 19 + (f - 2), cy, fist_map)
        # Forward/radial martial impact cone on right
        impact_x = 28
        for i in range(9):
            ang = -1.25 + i * (2.5 / 8)
            r1 = 4 if f < 4 else 9
            r2 = [13, 16, 17][f - 2] + (2 if i % 2 == 0 else 0)
            b.line(
                round(impact_x + math.cos(ang) * r1),
                round(cy + math.sin(ang) * r1),
                round(impact_x + math.cos(ang) * r2),
                round(cy + math.sin(ang) * r2),
                5 if i % 2 == 0 else 3,
                thickness=2 if f == 3 and i in (3, 4, 5) else 1,
            )
        # Trailing speed-lines on left
        for dy in (-6, 0, 6):
            b.line(5, cy + dy, 12, cy + dy, 4 if dy == 0 else 3)
        if f == 3:
            b.poly(star_poly(impact_x, cy, 6, 8, 3, rot=0.1), 6)
        elif f == 4:
            b.sparkle(impact_x, cy, 6, 4, 6)
    elif f == 5:
        for i in range(8):
            ang = i * math.pi / 4 + 0.25
            x0 = round(cx + math.cos(ang) * 14)
            y0 = round(cy + math.sin(ang) * 14)
            x1 = round(cx + math.cos(ang) * 20)
            y1 = round(cy + math.sin(ang) * 20)
            b.line(x0, y0, x1, y1, 3)
            b.pset(x1, y1, 5)
    elif f == 6:
        for i in range(6):
            ang = i * math.pi / 3 + 0.3
            sx = round(cx + math.cos(ang) * 18)
            sy = round(cy + math.sin(ang) * 18)
            b.sparkle(sx, sy, 1, 3, 5)
    else:
        for i in range(4):
            ang = i * math.pi / 2 + 0.5
            b.pset(round(cx + math.cos(ang) * 20), round(cy + math.sin(ang) * 20), 2)
            b.pset(round(cx + math.cos(ang) * 21), round(cy + math.sin(ang) * 21), 4)

    b.outline(1, diagonals=False)
    return b


def fx_flying(f: int, rng: random.Random) -> CellBuffer:
    """Swirling S-curved wind gale ribbons + drifting notched feathers."""
    b = CellBuffer(margin=2)
    cx, cy = 24, 24

    def wind_spiral(t_start: float, t_end: float, phase: float, rad_scale: float, c_main: int, c_hi: int) -> None:
        steps = 44
        prev = None
        for s in range(steps + 1):
            u = s / steps
            ang = phase + (t_start + u * (t_end - t_start))
            rad = (3.5 + u * 15.5) * rad_scale
            px = round(cx + math.cos(ang) * rad)
            py = round(cy + math.sin(ang) * rad * 0.72)
            if prev is not None:
                c = c_hi if 0.25 < u < 0.75 else c_main
                b.line(prev[0], prev[1], px, py, c, thickness=2 if 0.3 < u < 0.7 else 1)
            prev = (px, py)

    if f == 0:
        wind_spiral(0.0, 2.8, 0.2, 0.45, 2, 5)
        b.stamp(FEATHER_STAMPS[0], 25, 23, {"1": 1, "2": 2, "3": 3, "4": 4, "5": 5, "6": 6})
    elif f in (1, 2, 3, 4):
        scale = [0.7, 0.92, 1.05, 1.08][f - 1]
        phase = f * 0.75
        wind_spiral(0.2, 4.4, phase, scale, 2, 5)
        wind_spiral(0.2, 4.4, phase + math.pi, scale, 3, 6)
        num_feathers = 3 if f == 1 else 4
        for i in range(num_feathers):
            ang = phase + i * (2 * math.pi / num_feathers) + 0.5
            r = [9, 13, 15, 17][f - 1]
            fx = round(cx + math.cos(ang) * r)
            fy = round(cy + math.sin(ang) * r * 0.8)
            st = FEATHER_STAMPS[i % 2]
            b.stamp(st, fx, fy, {"1": 1, "2": 2, "3": 3, "4": 4, "5": 5, "6": 6}, flip_x=(i >= 2))
    elif f == 5:
        wind_spiral(1.5, 4.6, 3.8, 1.12, 2, 4)
        for i in range(3):
            ang = 0.8 + i * 2.1
            b.stamp(
                FEATHER_STAMPS[i % 2],
                round(cx + math.cos(ang) * 17),
                round(cy + math.sin(ang) * 14),
                {"1": 1, "2": 2, "3": 3, "4": 4, "5": 5, "6": 6},
            )
    elif f == 6:
        for i in range(3):
            ang = 1.2 + i * 2.1
            fx = round(cx + math.cos(ang) * 18)
            fy = round(cy + math.sin(ang) * 15)
            b.line(fx - 2, fy + 2, fx + 2, fy - 2, 5)
            b.pset(fx + 2, fy - 2, 6)
            b.pset(fx - 1, fy + 1, 2)
    else:
        for i in range(3):
            ang = 1.5 + i * 2.1
            fx = round(cx + math.cos(ang) * 19)
            fy = round(cy + math.sin(ang) * 16)
            b.pset(fx, fy, 4)
            b.pset(fx + 1, fy - 1, 6)

    b.outline(1, diagonals=False)
    return b


def fx_poison(f: int, rng: random.Random) -> CellBuffer:
    """Bubbling toxic sludge splash + truly round specular bubbles + skull miasma."""
    b = CellBuffer(margin=2)
    cx, cy = 24, 24

    def round_bubble(bx: int, by: int, large: bool, acid: bool) -> None:
        if acid:
            mp = {"1": 1, "2": 2, "3": 5, "4": 5, "5": 6}
        else:
            mp = {"1": 1, "2": 2, "3": 3, "4": 4, "5": 6}
        b.stamp(BUBBLE_ROUND_7 if large else BUBBLE_ROUND_5, bx, by, mp)

    if f == 0:
        round_bubble(cx, cy + 2, True, False)
        round_bubble(cx - 5, cy + 4, False, True)
    elif f == 1:
        b.ellipse(cx, cy + 9, 10, 3.8, 2, fill=True)
        b.ellipse(cx, cy + 8, 8, 2.5, 3, fill=True)
        round_bubble(cx - 6, cy + 1, True, False)
        round_bubble(cx + 6, cy - 1, True, True)
        round_bubble(cx, cy - 6, False, False)
    elif f in (2, 3, 4):
        pool_rx = [13, 15, 13][f - 2]
        b.ellipse(cx, cy + 11, pool_rx, 4.2, 2, fill=True)
        b.ellipse(cx, cy + 10, pool_rx - 2, 2.8, 3, fill=True)
        # Dripping/splashing acid tendrils
        for sx in (-10, -5, 5, 10):
            h = 7 if f == 3 else 5
            b.line(cx + sx, cy + 9, cx + sx + (1 if sx > 0 else -1), cy + 9 - h, 5 if abs(sx) == 5 else 3)

        skull_y = [23, 19, 16][f - 2]
        b.stamp(SKULL_CLOUD_STAMP, cx, skull_y, {"1": 1, "2": 2, "3": 3, "4": 4, "5": 6})

        b_positions = [
            (cx - 12, cy + 2 - (f - 2) * 3, True, False),
            (cx + 12, cy + 1 - (f - 2) * 3, True, True),
            (cx - 8, cy - 9 - (f - 2) * 2, False, True),
            (cx + 9, cy - 10 - (f - 2) * 2, False, False),
        ]
        for bx, by, lg, ac in b_positions:
            round_bubble(bx, by, lg, ac)
    elif f == 5:
        for bx, by, br, c in [(14, 17, 3.0, 4), (33, 15, 2.8, 5), (24, 11, 3.5, 4)]:
            b.circle(bx, by, br, c, fill=False)
            b.pset(bx - 1, by - 1, 6)
        round_bubble(19, 27, False, True)
        round_bubble(29, 29, False, False)
    elif f == 6:
        for bx, by, c in [(13, 14, 5), (34, 13, 4), (22, 10, 6), (27, 25, 3), (18, 29, 5)]:
            b.pset(bx - 1, by, c)
            b.pset(bx + 1, by, c)
            b.pset(bx, by - 1, 6)
            b.pset(bx, by + 1, c)
    else:
        for bx, by, c in [(12, 12, 5), (35, 11, 4), (24, 9, 3)]:
            b.pset(bx, by, c)
            b.pset(bx + 1, by, 6)

    b.outline(1, diagonals=False)
    return b


def fx_ground(f: int, rng: random.Random) -> CellBuffer:
    """Cracking earth fissure with erupting jagged earth pillars & flying dirt clods."""
    b = CellBuffer(margin=2)
    cx, base_y = 24, 37

    def spike(sx: int, width: float, height: float, lean: float = 0.0) -> None:
        if height < 2:
            return
        pts = [
            (sx - width, base_y),
            (sx + lean, base_y - height),
            (sx + width, base_y),
        ]
        b.poly(pts, 2)
        lit = [
            (sx - width + 1, base_y - 1),
            (sx + lean, base_y - height + 1),
            (sx + lean * 0.4, base_y - 1),
        ]
        b.poly(lit, 3)
        b.line(round(sx - width + 1), base_y - 1, round(sx + lean), round(base_y - height + 1), 4)

    if f == 0:
        b.line(16, base_y, 32, base_y, 2, thickness=2)
        b.line(19, base_y - 1, 29, base_y - 1, 5)
        b.poly([(22, base_y), (24, base_y - 5), (26, base_y)], 3)
    elif f == 1:
        b.ellipse(cx, base_y, 13, 3, 2, fill=True)
        spike(cx - 7, 4, 11, -2)
        spike(cx, 5, 16, 0)
        spike(cx + 7, 4, 10, 2)
    elif f in (2, 3, 4):
        h_scale = [0.92, 1.08, 0.95][f - 2]
        b.ellipse(cx, base_y, 16, 3.5, 2, fill=True)
        spike(cx - 10, 4.5, 16 * h_scale, -3)
        spike(cx + 10, 4.5, 15 * h_scale, 3)
        spike(cx, 6.5, 25 * h_scale, 0)
        for dx, dy in [(-14, -2), (14, -2), (-6, -3), (7, -3)]:
            b.circle(cx + dx, base_y + dy, 2.5 if f == 3 else 2.0, 5, fill=True)
        t = f - 1
        for sx, vx, vy in [(-8, -3.5, -6), (8, 3.5, -6), (-3, -1.8, -8), (4, 2.0, -7.5)]:
            px = round(cx + sx + vx * t)
            py = round(base_y - 12 + vy * t + 1.4 * t * t)
            b.circle(px, py, 1.5, 3, fill=True)
            b.pset(px, py - 1, 5)
    elif f == 5:
        spike(cx - 9, 3.5, 8, -2)
        spike(cx, 4.5, 11, 0)
        spike(cx + 9, 3.5, 7, 2)
        for dx in (-14, -6, 6, 14):
            b.circle(cx + dx, base_y - 2, 2.2, 5, fill=True)
        for px, py in [(12, 20), (35, 19), (18, 14), (30, 15)]:
            b.circle(px, py, 1.3, 4, fill=True)
    elif f == 6:
        b.line(11, base_y, 37, base_y, 2)
        for px, py, r in [(14, 33, 2.0), (24, 31, 2.2), (34, 33, 1.8), (19, 25, 1.0), (29, 26, 1.0)]:
            b.circle(px, py, r, 5 if r > 1.5 else 4, fill=True)
    else:
        for px, py in [(15, 35), (23, 34), (32, 35), (26, 31)]:
            b.pset(px, py, 4)
            b.pset(px + 1, py, 5)

    b.outline(1, diagonals=False)
    return b


def fx_rock(f: int, rng: random.Random) -> CellBuffer:
    """Heavy faceted polygonal boulders slamming together & shattering into rock chips."""
    b = CellBuffer(margin=2)
    cx, cy = 24, 24

    def boulder(bx: float, by: float, rad: float, rot: float) -> None:
        if rad < 1.5:
            b.pset(round(bx), round(by), 3)
            return
        pts = []
        n = 6
        for i in range(n):
            ang = rot + i * 2 * math.pi / n
            rr = rad * (0.85 + 0.22 * ((i * 37) % 3 - 1))
            pts.append((bx + math.cos(ang) * rr, by + math.sin(ang) * rr))
        b.poly(pts, 2)
        lit = [pts[0], pts[1], pts[2], (bx, by)]
        b.poly(lit, 3)
        b.line(round(pts[1][0]), round(pts[1][1]), round(pts[2][0]), round(pts[2][1]), 5)
        b.line(round(bx), round(by), round(pts[4][0]), round(pts[4][1]), 1)

    if f == 0:
        boulder(cx, cy, 4.5, 0.3)
        b.sparkle(cx, cy, 4, 5, 6)
    elif f == 1:
        boulder(cx - 5, cy - 3, 6.0, 0.2)
        boulder(cx + 5, cy + 3, 5.5, 1.1)
        b.sparkle(cx, cy, 6, 5, 6)
    elif f in (2, 3, 4):
        spread = [5.5, 8.5, 11.5][f - 2]
        sz = [7.5, 8.0, 6.5][f - 2]
        boulder(cx - spread, cy - spread * 0.5, sz, 0.2 + f * 0.2)
        boulder(cx + spread, cy - spread * 0.4, sz * 0.9, 1.3 + f * 0.2)
        boulder(cx - spread * 0.4, cy + spread * 0.85, sz * 0.85, 2.2 + f * 0.2)
        boulder(cx + spread * 0.6, cy + spread * 0.7, sz * 0.75, 0.7 + f * 0.2)
        if f in (2, 3):
            b.sparkle(cx, cy, 8 if f == 3 else 6, 5, 6)
        for i in range(6):
            ang = i * math.pi / 3 + 0.4
            sr = spread + 5 + (f - 2) * 2
            sx = cx + math.cos(ang) * sr
            sy = cy + math.sin(ang) * sr
            b.poly([(sx, sy - 2), (sx + 2, sy + 1), (sx - 2, sy + 2)], 4 if i % 2 else 3)
    elif f == 5:
        for i in range(6):
            ang = i * math.pi / 3 + 0.5
            boulder(cx + math.cos(ang) * 14, cy + math.sin(ang) * 14, 3.3, ang)
    elif f == 6:
        for i in range(6):
            ang = i * math.pi / 3 + 0.7
            sx = round(cx + math.cos(ang) * 17)
            sy = round(cy + math.sin(ang) * 17)
            b.circle(sx, sy, 1.3, 3, fill=True)
            b.pset(sx, sy, 5)
    else:
        for i in range(4):
            ang = i * math.pi / 2 + 0.6
            b.pset(round(cx + math.cos(ang) * 19), round(cy + math.sin(ang) * 19), 3)
            b.pset(round(cx + math.cos(ang) * 20), round(cy + math.sin(ang) * 20), 4)

    b.outline(1, diagonals=False)
    return b


def fx_bug(f: int, rng: random.Random) -> CellBuffer:
    """Large readable winged insects fluttering out from snapping pincer mandibles."""
    b = CellBuffer(margin=2)
    cx, cy = 24, 24
    bug_map = {"1": 1, "2": 2, "3": 3, "4": 4, "5": 5, "6": 6}

    def pincers(open_amt: float) -> None:
        # Twin curved insect mandibles snapping shut around center
        for side in (-1, 1):
            pts = [
                (cx + side * (10 + open_amt), cy + 7),
                (cx + side * (13 + open_amt), cy - 1),
                (cx + side * (4 + open_amt * 0.8), cy - 8),
                (cx + side * (8 + open_amt * 0.8), cy - 1),
            ]
            b.poly(pts, 3)
            b.line(round(pts[1][0]), round(pts[1][1]), round(pts[2][0]), round(pts[2][1]), 4)

    if f == 0:
        b.stamp(MOTH_BIG_STAMP, cx, cy, bug_map)
    elif f in (1, 2, 3, 4):
        if f <= 3:
            pincers([4.0, 1.0, 2.5][f - 1])
            if f == 2:
                b.sparkle(cx, cy, 4, 4, 6)
        count = [3, 4, 4, 4][f - 1]
        rad = [10, 13, 15, 17][f - 1]
        for i in range(count):
            ang = f * 0.55 + i * (2 * math.pi / count) + 0.3
            bx = round(cx + math.cos(ang) * rad)
            by = round(cy + math.sin(ang) * rad * 0.85)
            st = MOTH_BIG_STAMP if (i + f) % 2 == 0 else MOTH_MED_STAMP
            b.stamp(st, bx, by, bug_map, flip_x=(math.cos(ang) < 0))
    elif f == 5:
        for i in range(4):
            ang = 2.8 + i * (math.pi / 2)
            bx = round(cx + math.cos(ang) * 16)
            by = round(cy + math.sin(ang) * 15)
            b.stamp(MOTH_MED_STAMP, bx, by, bug_map, flip_x=(i % 2 == 1))
    elif f == 6:
        for i in range(4):
            ang = 3.2 + i * (math.pi / 2)
            bx = round(cx + math.cos(ang) * 18)
            by = round(cy + math.sin(ang) * 16)
            b.pset(bx - 1, by, 5)
            b.pset(bx + 1, by, 5)
            b.pset(bx, by, 3)
            b.pset(bx, by - 1, 6)
    else:
        for i in range(3):
            ang = 3.6 + i * 2.1
            b.pset(round(cx + math.cos(ang) * 19), round(cy + math.sin(ang) * 17), 4)
            b.pset(round(cx + math.cos(ang) * 19) + 1, round(cy + math.sin(ang) * 17), 5)

    b.outline(1, diagonals=False)
    return b


def fx_ghost(f: int, rng: random.Random) -> CellBuffer:
    """Flickering spectral wraith flame + glowing hollow eyes + curling wisps."""
    b = CellBuffer(margin=2)
    cx, cy = 24, 24

    def wisp(wx: float, wy: float, r: float, tail_dx: float, tail_dy: float, cyan: bool = False) -> None:
        steps = 8
        for s in range(steps):
            u = s / steps
            px = round(wx + tail_dx * u)
            py = round(wy + tail_dy * u + math.sin(u * 3.14) * 2)
            rr = max(0.8, r * (1.0 - u * 0.8))
            b.circle(px, py, rr, 2 if u > 0.5 else 3, fill=True)
        b.circle(wx, wy, r, 4, fill=True)
        b.circle(wx, wy, max(0.8, r * 0.55), 6 if cyan else 5, fill=True)

    def spectral_hood(scale: float, rise: float) -> None:
        # Flame-shaped hooded phantom silhouette (narrow crown, ragged floating hem)
        y_top = cy - 12 * scale - rise
        y_bot = cy + 10 * scale - rise
        pts = [
            (cx, y_top - 3),
            (cx - 7 * scale, y_top + 4),
            (cx - 10 * scale, y_bot - 3),
            (cx - 6 * scale, y_bot + 2),
            (cx - 2 * scale, y_bot - 3),
            (cx + 2 * scale, y_bot + 2),
            (cx + 6 * scale, y_bot - 3),
            (cx + 10 * scale, y_bot + 1),
            (cx + 7 * scale, y_top + 4),
        ]
        b.poly(pts, 2)
        inner = [
            (cx, y_top + 1),
            (cx - 5 * scale, y_top + 6),
            (cx - 6 * scale, y_bot - 4),
            (cx + 6 * scale, y_bot - 4),
            (cx + 5 * scale, y_top + 6),
        ]
        b.poly(inner, 3)
        # Glowing slanted hollow cyan eyes
        for side in (-1, 1):
            ex = round(cx + side * 3.5 * scale)
            ey = round(cy - 3 * scale - rise)
            b.line(ex - side, ey - 1, ex + side, ey, 6, thickness=1)
            b.pset(ex, ey, 6)
            b.pset(ex, ey + 1, 5)

    if f == 0:
        wisp(cx, cy, 3.5, 0, 6, cyan=True)
    elif f == 1:
        spectral_hood(0.75, 0)
        wisp(cx - 9, cy + 2, 2.8, -3, 5, cyan=True)
        wisp(cx + 9, cy - 2, 2.8, 3, 5, cyan=False)
    elif f in (2, 3, 4):
        sc = [1.0, 1.12, 0.88][f - 2]
        rise = [0, 1, 4][f - 2]
        spectral_hood(sc, rise)
        for i in range(4):
            ang = f * 0.85 + i * math.pi / 2
            r_orb = [13, 15, 17][f - 2]
            wx = cx + math.cos(ang) * r_orb
            wy = cy + math.sin(ang) * r_orb
            wisp(wx, wy, 2.6 if f < 4 else 2.0, -math.sin(ang) * 6, math.cos(ang) * 6, cyan=(i % 2 == 0))
    elif f == 5:
        for i in range(5):
            ang = 0.4 + i * (2 * math.pi / 5)
            wx = cx + math.cos(ang) * 15
            wy = cy + math.sin(ang) * 15 - 2
            wisp(wx, wy, 1.9, -math.sin(ang) * 5, math.cos(ang) * 5 - 2, cyan=(i % 2 == 0))
    elif f == 6:
        for i in range(5):
            ang = 0.6 + i * 1.25
            b.circle(cx + math.cos(ang) * 17, cy + math.sin(ang) * 17, 1.2, 6 if i % 2 else 4, fill=True)
    else:
        for i in range(3):
            ang = 0.8 + i * 2.1
            b.pset(round(cx + math.cos(ang) * 19), round(cy + math.sin(ang) * 19), 6 if i == 0 else 4)

    b.outline(1, diagonals=False)
    return b


def fx_steel(f: int, rng: random.Random) -> CellBuffer:
    """Sweeping clashing metallic blade slashes + spinning cogs + steel clang glints."""
    b = CellBuffer(margin=2)
    cx, cy = 24, 24
    gear_map = {"1": 1, "2": 2, "3": 3, "4": 4}

    def crescent_slash(angle: float, span: float, bend: float, c_body: int, c_hi: int) -> None:
        ca, sa = math.cos(angle), math.sin(angle)
        nx, ny = -sa, ca
        pts_outer = []
        pts_inner = []
        steps = 12
        for s in range(steps + 1):
            u = -1.0 + 2.0 * s / steps
            arch = (1.0 - u * u) * bend
            ox = cx + ca * (u * span) + nx * (arch + (1.0 - u * u) * 2.6)
            oy = cy + sa * (u * span) + ny * (arch + (1.0 - u * u) * 2.6)
            ix = cx + ca * (u * span) + nx * arch
            iy = cy + sa * (u * span) + ny * arch
            pts_outer.append((ox, oy))
            pts_inner.append((ix, iy))
        b.poly(pts_outer + list(reversed(pts_inner)), c_body)
        for p in pts_outer[2:-2]:
            b.pset(round(p[0]), round(p[1]), c_hi)

    if f == 0:
        crescent_slash(-0.75, 11, 4, 4, 5)
        b.sparkle(cx, cy, 4, 4, 5)
    elif f == 1:
        b.stamp(GEAR_STAMP, cx, cy, gear_map)
        crescent_slash(-0.75, 16, 6, 4, 5)
    elif f in (2, 3, 4):
        span = [16, 18, 17][f - 2]
        crescent_slash(-0.75, span, 6, 4, 5)
        crescent_slash(0.75, span, -6, 3, 5)
        off = [9, 12, 14][f - 2]
        b.stamp(GEAR_STAMP, cx - off, cy - off + 2, gear_map)
        b.stamp(GEAR_STAMP, cx + off, cy + off - 2, gear_map)
        b.sparkle(cx, cy, 9 if f == 3 else 6, 4, 5)
        for i in range(4):
            ang = i * math.pi / 2 + 0.4 + f * 0.25
            sx = round(cx + math.cos(ang) * (off + 5))
            sy = round(cy + math.sin(ang) * (off + 5))
            b.pset(sx, sy, 6)
            b.pset(sx + 1, sy, 5)
    elif f == 5:
        for i in range(4):
            ang = i * math.pi / 2 + 0.6
            sx = round(cx + math.cos(ang) * 16)
            sy = round(cy + math.sin(ang) * 16)
            b.sparkle(sx, sy, 3, 4, 5)
            b.pset(sx + 2, sy - 2, 6)
    elif f == 6:
        for i in range(4):
            ang = i * math.pi / 2 + 0.8
            sx = round(cx + math.cos(ang) * 18)
            sy = round(cy + math.sin(ang) * 18)
            b.sparkle(sx, sy, 2, 3, 5)
    else:
        for sx, sy in [(11, 11), (37, 13), (14, 36)]:
            b.pset(sx, sy, 5)
            b.pset(sx + 1, sy, 6)

    b.outline(1, diagonals=False)
    return b


def fx_fire(f: int, rng: random.Random) -> CellBuffer:
    """Roaring asymmetric S-curling pixel flames + detached licks + embers."""
    b = CellBuffer(margin=2)
    cx, base_y = 24, 37

    def wild_flame(fx: float, fy: float, w: float, h: float, sway: float, phase: float, c_out: int, c_in: int) -> None:
        steps = max(4, int(h))
        for i in range(steps):
            u = i / steps
            # Tapered teardrop flame with curling tip
            taper = math.sin(min(1.0, u * 1.15) * math.pi * 0.82) * (1.0 - u * 0.45)
            width_here = w * taper
            x_mid = fx + math.sin(u * 4.8 + phase) * sway * (0.3 + u * 0.9)
            y_here = round(fy - i)
            if width_here < 0.55:
                b.pset(round(x_mid), y_here, c_out)
                continue
            for dx in range(-int(width_here), int(width_here) + 1):
                c = c_in if abs(dx) < width_here * 0.5 and u < 0.72 else c_out
                b.pset(round(x_mid + dx), y_here, c)

    if f == 0:
        wild_flame(cx, base_y - 4, 4.5, 11, 2.0, 0.0, 2, 4)
        wild_flame(cx, base_y - 4, 2.0, 6, 1.2, 0.0, 5, 6)
    elif f == 1:
        wild_flame(cx - 5, base_y - 2, 4.5, 16, -3.5, 0.4, 2, 3)
        wild_flame(cx + 5, base_y - 1, 4.5, 14, 3.0, 1.1, 2, 3)
        wild_flame(cx, base_y, 6.5, 22, 2.5, 0.2, 3, 4)
        wild_flame(cx, base_y - 1, 3.2, 12, 1.5, 0.2, 5, 6)
    elif f in (2, 3, 4):
        sw = [3.8, -4.2, 4.5][f - 2]
        # Asymmetric outer roaring licks
        wild_flame(cx - 10, base_y - 3, 4.5, [19, 22, 18][f - 2], -4.0, f * 0.9, 2, 3)
        wild_flame(cx + 10, base_y - 2, 4.5, [17, 24, 20][f - 2], 4.2, f * 1.1, 2, 3)
        wild_flame(cx - 3, base_y, 7.5, [27, 30, 25][f - 2], sw, f * 0.7, 2, 3)
        wild_flame(cx + 3, base_y - 1, 6.0, [23, 27, 22][f - 2], -sw * 0.8, f * 0.8, 3, 4)
        # White-hot inner core
        wild_flame(cx, base_y - 2, 3.5, [15, 17, 13][f - 2], sw * 0.5, f * 0.7, 5, 6)
        # Detached flying fire wisps & embers
        for ex, ey in [(-12, -20), (12, -22), (-5, -28), (6, -27)]:
            b.circle(cx + ex, base_y + ey - (f - 2) * 2, 1.3, 4, fill=True)
            b.pset(cx + ex, base_y + ey - (f - 2) * 2 - 1, 6)
    elif f == 5:
        wild_flame(cx - 8, base_y - 8, 3.0, 11, -3.0, 1.2, 2, 4)
        wild_flame(cx + 8, base_y - 10, 3.0, 10, 3.0, 2.0, 2, 4)
        wild_flame(cx, base_y - 16, 2.8, 10, 2.0, 0.5, 3, 5)
        for ex, ey in [(12, 16), (35, 14), (23, 8), (28, 11), (18, 22)]:
            b.circle(ex, ey, 1.2, 4, fill=True)
            b.pset(ex, ey, 6)
    elif f == 6:
        for ex, ey, c in [(15, 16, 3), (32, 14, 4), (22, 9, 5), (27, 19, 3), (18, 24, 4)]:
            b.circle(ex, ey, 1.1, c, fill=True)
            b.pset(ex, ey - 1, 6)
    else:
        for ex, ey in [(16, 12), (31, 10), (24, 7)]:
            b.pset(ex, ey, 4)
            b.pset(ex, ey - 1, 5)

    b.outline(1, diagonals=False)
    return b


def fx_water(f: int, rng: random.Random) -> CellBuffer:
    """Curling wave splash crown + central water jet + pointed teardrop droplets."""
    b = CellBuffer(margin=2)
    cx, cy = 24, 24
    drop_s = {"1": 1, "2": 2, "3": 3, "4": 4, "5": 5, "6": 6}

    def wave_curl(wx: int, wy: int, side: int, scale: float) -> None:
        # Curling wave crest arching outward then hooking inward
        pts = [
            (wx, wy + 7 * scale),
            (wx + side * 6 * scale, wy + 5 * scale),
            (wx + side * 9 * scale, wy - 2 * scale),
            (wx + side * 5 * scale, wy - 8 * scale),
            (wx + side * 1 * scale, wy - 6 * scale),
            (wx + side * 4 * scale, wy - 2 * scale),
            (wx + side * 2 * scale, wy + 4 * scale),
        ]
        b.poly(pts, 2)
        inner = [
            (wx + side * 1 * scale, wy + 5 * scale),
            (wx + side * 5 * scale, wy + 3 * scale),
            (wx + side * 7 * scale, wy - 2 * scale),
            (wx + side * 4 * scale, wy - 6 * scale),
            (wx + side * 3 * scale, wy - 2 * scale),
        ]
        b.poly(inner, 3)
        b.circle(wx + side * 3 * scale, wy - 6.5 * scale, 2.0, 5, fill=True)
        b.pset(round(wx + side * 3 * scale), round(wy - 7 * scale), 6)

    if f == 0:
        b.stamp(DROPLET_STAMPS[1], cx, cy, drop_s)
        b.ellipse(cx, cy + 6, 5, 2, 3, fill=False)
    elif f == 1:
        b.ellipse(cx, cy + 9, 10, 3.5, 2, fill=True)
        b.ellipse(cx, cy + 8, 8, 2.2, 4, fill=True)
        wave_curl(cx - 5, cy + 2, -1, 0.7)
        wave_curl(cx + 5, cy + 2, +1, 0.7)
        b.stamp(DROPLET_STAMPS[1], cx, cy - 8, drop_s)
    elif f in (2, 3, 4):
        sc = [0.95, 1.12, 1.0][f - 2]
        # Asymmetric curling wave crests left & right + central splash plume
        b.ellipse(cx, cy + 10, 12 * sc, 3.5, 2, fill=True)
        wave_curl(cx - 6, cy + 3, -1, sc)
        wave_curl(cx + 6, cy + 3, +1, sc)
        # Central splash spire
        b.poly([(cx - 4, cy + 9), (cx - 1, cy - 6 * sc), (cx + 1, cy - 6 * sc), (cx + 4, cy + 9)], 3)
        b.line(cx, cy + 7, cx, round(cy - 5 * sc), 5)
        b.pset(cx, round(cy - 6 * sc), 6)
        # Foam rim bubbles (smooth dots, not crosses)
        for fx, fy in [(-8, 8), (-3, 7), (4, 8), (9, 7)]:
            b.circle(cx + fx, cy + fy, 1.2, 6 if abs(fx) < 5 else 5, fill=True)
        # Teardrop droplets arcing outward
        t = f - 1
        droplets = [
            (-9 - t * 2, -7 - t * 2, 1),
            (9 + t * 2, -7 - t * 2, 1),
            (0, -11 - t * 2, 1 if f == 3 else 0),
            (-14 - t, 0 - t, 0),
            (14 + t, 0 - t, 0),
        ]
        for dx, dy, sz in droplets:
            b.stamp(DROPLET_STAMPS[sz], cx + dx, cy + dy, drop_s)
    elif f == 5:
        for dx, dy, sz in [(-14, -6, 0), (14, -6, 0), (0, -15, 0), (-11, 8, 0), (11, 8, 0)]:
            b.stamp(DROPLET_STAMPS[sz], cx + dx, cy + dy, drop_s)
        b.ellipse(cx, cy + 9, 13, 4, 4, fill=False)
    elif f == 6:
        for dx, dy in [(-16, -8), (16, -8), (0, -17), (-12, 10), (12, 10)]:
            b.circle(cx + dx, cy + dy, 1.4, 4, fill=True)
            b.pset(cx + dx, cy + dy - 1, 6)
    else:
        for dx, dy in [(-17, -9), (17, -9), (0, -18)]:
            b.pset(cx + dx, cy + dy, 4)
            b.pset(cx + dx, cy + dy - 1, 6)

    b.outline(1, diagonals=False)
    return b


def fx_grass(f: int, rng: random.Random) -> CellBuffer:
    """Whirling pointed serrated leaves with central midribs + curling vine tendrils."""
    b = CellBuffer(margin=2)
    cx, cy = 24, 24
    leaf_map = {"1": 1, "2": 2, "3": 3, "4": 4, "5": 5}

    def vine(phase: float, rad_max: float) -> None:
        steps = 36
        prev = None
        for s in range(steps + 1):
            u = s / steps
            ang = phase + u * 4.2
            rad = 3.0 + u * rad_max
            px = round(cx + math.cos(ang) * rad)
            py = round(cy + math.sin(ang) * rad * 0.85)
            if prev is not None:
                b.line(prev[0], prev[1], px, py, 3 if u > 0.4 else 2, thickness=1)
            prev = (px, py)

    if f == 0:
        b.stamp(LEAF_STAMPS[0], cx, cy, leaf_map)
        b.sparkle(cx, cy, 3, 5, 6)
    elif f in (1, 2, 3, 4):
        rad_max = [10, 14, 16, 17][f - 1]
        phase = f * 0.7
        vine(phase, rad_max)
        vine(phase + math.pi, rad_max)
        count = 4 if f == 1 else 6
        for i in range(count):
            ang = phase + i * (2 * math.pi / count) + 0.35
            r = [8, 12, 14.5, 16][f - 1]
            lx = round(cx + math.cos(ang) * r)
            ly = round(cy + math.sin(ang) * r * 0.88)
            b.stamp(LEAF_STAMPS[i % 2], lx, ly, leaf_map, flip_x=(math.cos(ang) < 0), flip_y=(math.sin(ang) > 0.3))
        if f in (2, 3):
            b.sparkle(cx, cy, 4, 5, 6)
    elif f == 5:
        for i in range(5):
            ang = 3.5 + i * (2 * math.pi / 5)
            lx = round(cx + math.cos(ang) * 17)
            ly = round(cy + math.sin(ang) * 15)
            b.stamp(LEAF_STAMPS[i % 2], lx, ly, leaf_map, flip_x=(i % 2 == 1))
    elif f == 6:
        for i in range(5):
            ang = 3.8 + i * (2 * math.pi / 5)
            lx = round(cx + math.cos(ang) * 18)
            ly = round(cy + math.sin(ang) * 16)
            b.line(lx - 2, ly + 1, lx + 2, ly - 1, 4)
            b.pset(lx + 1, ly - 1, 5)
    else:
        for i in range(3):
            ang = 4.1 + i * 2.1
            b.pset(round(cx + math.cos(ang) * 19), round(cy + math.sin(ang) * 17), 4)
            b.pset(round(cx + math.cos(ang) * 19) + 1, round(cy + math.sin(ang) * 17), 5)

    b.outline(1, diagonals=False)
    return b


def fx_electric(f: int, rng: random.Random) -> CellBuffer:
    """Sharp angular zigzagging forked lightning bolts + static Z-sparks."""
    b = CellBuffer(margin=2)
    cx, cy = 24, 24

    def bolt(x0: int, y0: int, ang: float, length: float, segs: int, seed_offset: int, thick: int) -> None:
        brng = random.Random(1200 + f * 31 + seed_offset)
        px, py = float(x0), float(y0)
        perp_x, perp_y = -math.sin(ang), math.cos(ang)
        for s in range(1, segs + 1):
            u = s / segs
            jitter = brng.choice([-4, -3, 3, 4]) if s < segs else 0
            nx = x0 + math.cos(ang) * (length * u) + perp_x * jitter
            ny = y0 + math.sin(ang) * (length * u) + perp_y * jitter
            c = 6 if (thick > 1 and u < 0.65) else (4 if u < 0.8 else 3)
            b.line(round(px), round(py), round(nx), round(ny), c, thickness=thick if u < 0.6 else 1)
            if thick > 1:
                b.line(round(px), round(py), round(nx), round(ny), 6 if u < 0.5 else 5, thickness=1)
            if s == segs // 2 and length > 10:
                fang = ang + brng.choice([-0.65, 0.65])
                fx1 = nx + math.cos(fang) * (length * 0.4)
                fy1 = ny + math.sin(fang) * (length * 0.4)
                b.line(round(nx), round(ny), round(fx1), round(fy1), 4, thickness=1)
            px, py = nx, ny

    if f == 0:
        bolt(cx, 6, math.pi / 2, 18, 4, 1, 2)
        b.sparkle(cx, cy, 4, 4, 6)
    elif f in (1, 2, 3, 4):
        n_bolts = [4, 6, 7, 5][f - 1]
        length = [13, 17, 19, 18][f - 1]
        thick = 2 if f in (2, 3) else 1
        for i in range(n_bolts):
            ang = f * 0.45 + i * (2 * math.pi / n_bolts)
            bolt(cx, cy, ang, length, 4, i * 17, thick)
        b.circle(cx, cy, 4 if f == 3 else 3, 5, fill=True)
        b.circle(cx, cy, 2, 6, fill=True)
    elif f == 5:
        for i in range(5):
            ang = 0.3 + i * (2 * math.pi / 5)
            sx = round(cx + math.cos(ang) * 12)
            sy = round(cy + math.sin(ang) * 12)
            bolt(sx, sy, ang, 7, 2, i * 11, 1)
    elif f == 6:
        for i in range(4):
            ang = 0.7 + i * (math.pi / 2)
            sx = round(cx + math.cos(ang) * 16)
            sy = round(cy + math.sin(ang) * 16)
            b.line(sx - 2, sy - 2, sx + 1, sy, 4)
            b.line(sx + 1, sy, sx - 1, sy + 2, 5)
    else:
        for i in range(3):
            ang = 1.0 + i * 2.1
            sx = round(cx + math.cos(ang) * 18)
            sy = round(cy + math.sin(ang) * 18)
            b.pset(sx, sy, 4)
            b.pset(sx + 1, sy - 1, 6)

    b.outline(1, diagonals=False)
    return b


def fx_psychic(f: int, rng: random.Random) -> CellBuffer:
    """Tilted elliptical psi-wave rings + third-eye core + floating mind orbs."""
    b = CellBuffer(margin=2)
    cx, cy = 24, 24

    if f == 0:
        b.ellipse(cx, cy, 6, 3, 3, fill=False, angle=-0.35)
        b.circle(cx, cy, 2.2, 5, fill=True)
        b.pset(cx, cy, 6)
    elif f in (1, 2, 3, 4):
        rings = [
            (10, 4.5, -0.42, 3),
            (15, 7.0, 0.42, 4),
            (19, 9.2, -0.42, 5 if f < 4 else 3),
        ]
        count = 2 if f == 1 else 3
        scale = [0.75, 0.92, 1.02, 1.06][f - 1]
        for rx, ry, ang, col in rings[:count]:
            b.ellipse(cx, cy, rx * scale, ry * scale, col, fill=False, angle=ang + f * 0.12, ring_thickness=1.4)
        if f <= 3:
            b.ellipse(cx, cy, 5, 3.2, 4, fill=True)
            b.circle(cx, cy, 2.0, 6, fill=True)
        else:
            b.sparkle(cx, cy, 5, 4, 6)
        for i in range(4):
            ang = f * 0.6 + i * math.pi / 2
            ox = round(cx + math.cos(ang) * 16 * scale)
            oy = round(cy + math.sin(ang) * 11 * scale)
            b.circle(ox, oy, 1.5, 5, fill=True)
            b.pset(ox, oy, 6)
    elif f == 5:
        b.ellipse(cx, cy, 18, 9, 3, fill=False, angle=-0.2)
        b.ellipse(cx, cy, 13, 6, 4, fill=False, angle=0.5)
        for i in range(4):
            ang = 0.8 + i * math.pi / 2
            b.circle(cx + math.cos(ang) * 17, cy + math.sin(ang) * 12, 1.3, 5, fill=True)
    elif f == 6:
        for i in range(6):
            ang = i * math.pi / 3 + 0.3
            b.circle(cx + math.cos(ang) * 17, cy + math.sin(ang) * 12, 1.1, 4 if i % 2 else 5, fill=True)
    else:
        for i in range(3):
            ang = i * 2.1 + 0.5
            b.pset(round(cx + math.cos(ang) * 18), round(cy + math.sin(ang) * 13), 4)
            b.pset(round(cx + math.cos(ang) * 18) + 1, round(cy + math.sin(ang) * 13), 6)

    b.outline(1, diagonals=False)
    return b


def fx_ice(f: int, rng: random.Random) -> CellBuffer:
    """Crisp 6-pointed snowflake smoothly shattering into faceted ice spears."""
    b = CellBuffer(margin=2)
    cx, cy = 24, 24

    def snowflake(sx: int, sy: int, r: float, rot: float, c_arm: int, c_tip: int) -> None:
        for i in range(6):
            ang = rot + i * math.pi / 3
            x1 = round(sx + math.cos(ang) * r)
            y1 = round(sy + math.sin(ang) * r)
            b.line(sx, sy, x1, y1, c_arm)
            b.pset(x1, y1, c_tip)
            if r >= 7:
                mx = sx + math.cos(ang) * (r * 0.62)
                my = sy + math.sin(ang) * (r * 0.62)
                for side in (-1, 1):
                    bang = ang + side * 0.85
                    bx = round(mx + math.cos(bang) * (r * 0.32))
                    by = round(my + math.sin(bang) * (r * 0.32))
                    b.line(round(mx), round(my), bx, by, c_tip)
        b.circle(sx, sy, 2.0 if r >= 8 else 1.2, 6, fill=True)

    def ice_prism(px: float, py: float, ang: float, length: float, width: float) -> None:
        ca, sa = math.cos(ang), math.sin(ang)
        pa_x, pa_y = -sa, ca
        tip = (px + ca * length, py + sa * length)
        base = (px - ca * length * 0.5, py - sa * length * 0.5)
        left = (px + pa_x * width, py + pa_y * width)
        right = (px - pa_x * width, py - pa_y * width)
        b.poly([tip, left, base, right], 2)
        b.poly([tip, left, (px, py)], 4)
        b.line(round(tip[0]), round(tip[1]), round(left[0]), round(left[1]), 6)

    if f == 0:
        snowflake(cx, cy, 6, 0.0, 4, 6)
    elif f in (1, 2, 3):
        sf_r = [9, 13, 14][f - 1]
        snowflake(cx, cy, sf_r, f * 0.14, 4, 6)
        n_shards = 4 if f == 1 else 6
        dist = [11, 14, 16][f - 1]
        for i in range(n_shards):
            ang = i * (2 * math.pi / n_shards) + 0.3
            ice_prism(cx + math.cos(ang) * dist, cy + math.sin(ang) * dist, ang, 4.5 if f == 3 else 3.8, 2.2)
    elif f == 4:
        # Smooth transition: central crystal shrinks/cracks as 6 ice spears shoot outward
        snowflake(cx, cy, 7, 0.5, 3, 5)
        for i in range(6):
            ang = i * math.pi / 3 + 0.3
            ice_prism(cx + math.cos(ang) * 15, cy + math.sin(ang) * 15, ang, 4.8, 2.2)
    elif f == 5:
        # No popping central snowflake — only the 6 shards spinning further out + center glint
        for i in range(6):
            ang = i * math.pi / 3 + 0.35
            ice_prism(cx + math.cos(ang) * 17, cy + math.sin(ang) * 17, ang, 3.4, 1.7)
        b.sparkle(cx, cy, 3, 4, 6)
    elif f == 6:
        for i in range(6):
            ang = i * math.pi / 3 + 0.4
            sx = round(cx + math.cos(ang) * 19)
            sy = round(cy + math.sin(ang) * 19)
            b.sparkle(sx, sy, 2, 4, 6)
    else:
        for i in range(3):
            ang = i * 2.1 + 0.5
            b.pset(round(cx + math.cos(ang) * 20), round(cy + math.sin(ang) * 20), 4)
            b.pset(round(cx + math.cos(ang) * 20) + 1, round(cy + math.sin(ang) * 20), 6)

    b.outline(1, diagonals=False)
    return b


def fx_dragon(f: int, rng: random.Random) -> CellBuffer:
    """Fierce triple dragon-claw gouges + spiraling wyrm-fire aura."""
    b = CellBuffer(margin=2)
    cx, cy = 24, 24

    def claw_slash(ox: int, oy: int, span: int, progress: float, thick: int) -> None:
        steps = 22
        max_s = max(2, int(steps * progress))
        for s in range(max_s):
            u = s / steps
            px = round(ox - span + u * span * 2.0)
            py = round(oy + span - u * span * 2.0 - math.sin(u * math.pi) * 4.0)
            if 0.2 < u < 0.8:
                b.circle(px, py, 1.1 if thick >= 2 else 0.7, 4, fill=True)
                b.pset(px, py, 6 if thick >= 2 else 5)
            else:
                b.pset(px, py, 4)

    def wyrm_ring(phase: float, rad: float) -> None:
        steps = 24
        prev = None
        for s in range(steps + 1):
            u = s / steps
            ang = phase + u * 2.8
            r = 5.0 + u * rad
            px = round(cx + math.cos(ang) * r)
            py = round(cy + math.sin(ang) * r)
            if prev is not None:
                b.line(prev[0], prev[1], px, py, 3 if u < 0.5 else 5, thickness=1)
            prev = (px, py)

    if f == 0:
        b.circle(cx, cy, 3.5, 4, fill=True)
        b.circle(cx, cy, 1.8, 6, fill=True)
        wyrm_ring(0.2, 6)
    elif f in (1, 2, 3, 4):
        prog = [0.65, 1.0, 1.0, 1.0][f - 1]
        wyrm_ring(f * 0.7, [9, 12, 14, 15][f - 1])
        wyrm_ring(f * 0.7 + math.pi, [9, 12, 14, 15][f - 1])
        span = [10, 13, 14, 13][f - 1]
        for offset in (-6, 0, 6):
            claw_slash(cx + offset, cy + offset // 2, span, prog, 2 if f in (2, 3) else 1)
    elif f == 5:
        for i in range(6):
            ang = i * math.pi / 3 + 0.3
            b.line(
                round(cx + math.cos(ang) * 12),
                round(cy + math.sin(ang) * 12),
                round(cx + math.cos(ang) * 18),
                round(cy + math.sin(ang) * 18),
                4 if i % 2 else 3,
            )
            b.pset(round(cx + math.cos(ang) * 18), round(cy + math.sin(ang) * 18), 5)
    elif f == 6:
        for i in range(5):
            ang = i * 1.25 + 0.5
            sx = round(cx + math.cos(ang) * 18)
            sy = round(cy + math.sin(ang) * 18)
            b.circle(sx, sy, 1.1, 4 if i % 2 else 5, fill=True)
    else:
        for i in range(3):
            ang = i * 2.1 + 0.7
            b.pset(round(cx + math.cos(ang) * 19), round(cy + math.sin(ang) * 19), 5)
            b.pset(round(cx + math.cos(ang) * 20), round(cy + math.sin(ang) * 20), 4)

    b.outline(1, diagonals=False)
    return b


def fx_dark(f: int, rng: random.Random) -> CellBuffer:
    """Sinister curved shadow jaws/fangs snapping shut + crimson eyes + dark wisps."""
    b = CellBuffer(margin=2)
    cx, cy = 24, 24

    def shadow_jaws(gap: float, width_scale: float) -> None:
        # Curved upper gumline & lower gumline (crescent arches, NOT a box/circle!)
        for jaw_sign in (-1, 1):
            arch_pts_outer = []
            arch_pts_inner = []
            for s in range(9):
                u = -1.0 + 2.0 * s / 8
                x = cx + u * 14 * width_scale
                curve = (1.0 - u * u) * 5.0
                y_gum = cy + jaw_sign * (gap + 3.0 + curve)
                arch_pts_outer.append((x, y_gum + jaw_sign * 4.0))
                arch_pts_inner.append((x, y_gum))
            b.poly(arch_pts_outer + list(reversed(arch_pts_inner)), 2)

            # 4 sharp gleaming fangs pointing toward center
            for idx, dx in enumerate([-10, -4, 4, 10]):
                fx = cx + dx * width_scale
                u = dx / 14.0
                y_gum = cy + jaw_sign * (gap + 2.5 + (1.0 - u * u) * 5.0)
                fh = (8.0 if idx in (0, 3) else 6.0) * width_scale
                fw = 2.4 if idx in (0, 3) else 1.9
                tip_y = y_gum - jaw_sign * fh
                b.poly([(fx - fw, y_gum), (fx + fw, y_gum), (fx, tip_y)], 4)
                b.line(round(fx), round(y_gum), round(fx), round(tip_y), 6)

    if f == 0:
        b.ellipse(cx, cy, 8, 2.5, 2, fill=True)
        b.line(cx - 5, cy, cx + 5, cy, 5)
        b.pset(cx, cy, 6)
    elif f in (1, 2, 3, 4):
        # Dark ragged shadow puffs flanking the jaws
        if f >= 2:
            for i in range(6):
                ang = i * math.pi / 3 + f * 0.3
                sx = cx + math.cos(ang) * (13 + f)
                sy = cy + math.sin(ang) * (12 + f)
                b.circle(sx, sy, 2.5 if f == 3 else 2.0, 2, fill=True)
                b.line(round(sx), round(sy), round(cx + math.cos(ang) * (18 + f)), round(cy + math.sin(ang) * (16 + f)), 3)
        gap = [6.5, 4.5, 1.8, 3.0][f - 1]
        w_sc = [0.78, 0.95, 1.05, 1.0][f - 1]
        shadow_jaws(gap, w_sc)
        # Glowing crimson slit eyes above the upper jaw
        if f in (2, 3):
            for ex in (-6, 6):
                b.line(cx + ex - 2, cy - 13, cx + ex + 2, cy - 12, 5)
                b.pset(cx + ex, cy - 13, 6)
    elif f == 5:
        for i in range(6):
            ang = i * math.pi / 3 + 0.4
            wx = round(cx + math.cos(ang) * 15)
            wy = round(cy + math.sin(ang) * 15)
            b.circle(wx, wy, 2.0, 2, fill=True)
            b.pset(wx, wy, 4 if i % 2 else 5)
    elif f == 6:
        for i in range(4):
            ang = i * math.pi / 2 + 0.6
            b.circle(cx + math.cos(ang) * 17, cy + math.sin(ang) * 17, 1.3, 3, fill=True)
            b.pset(round(cx + math.cos(ang) * 17), round(cy + math.sin(ang) * 17), 5)
    else:
        for i in range(3):
            ang = i * 2.1 + 0.8
            b.pset(round(cx + math.cos(ang) * 19), round(cy + math.sin(ang) * 19), 3)
            b.pset(round(cx + math.cos(ang) * 19) + 1, round(cy + math.sin(ang) * 19), 5)

    b.outline(1, diagonals=False)
    return b


def fx_fairy(f: int, rng: random.Random) -> CellBuffer:
    """Twinkling 4-point sparkle stars + pixel hearts + swirling magic dust ribbon."""
    b = CellBuffer(margin=2)
    cx, cy = 24, 24
    heart_map = {"1": 1, "2": 2, "3": 3, "4": 4}

    if f == 0:
        b.sparkle(cx, cy, 5, 4, 6)
        b.pset(cx - 4, cy - 3, 5)
        b.pset(cx + 4, cy + 3, 5)
    elif f in (1, 2, 3, 4):
        rad = [9, 13, 15, 17][f - 1]
        for s in range(18):
            u = s / 18
            ang = f * 0.55 + u * 5.2
            rr = 4 + u * rad
            px = round(cx + math.cos(ang) * rr)
            py = round(cy + math.sin(ang) * rr * 0.85)
            b.pset(px, py, 5 if s % 3 == 0 else 4)
        if f in (2, 3):
            b.stamp(HEART_STAMP, cx, cy, heart_map)
        else:
            b.sparkle(cx, cy, 5, 3, 6)
        for i in range(4):
            ang = f * 0.4 + i * math.pi / 2 + 0.3
            sx = round(cx + math.cos(ang) * rad)
            sy = round(cy + math.sin(ang) * rad * 0.9)
            arm = 4 if (i + f) % 2 == 0 else 3
            b.sparkle(sx, sy, arm, 5 if i % 2 == 0 else 3, 6)
    elif f == 5:
        for i in range(5):
            ang = i * (2 * math.pi / 5) + 0.3
            sx = round(cx + math.cos(ang) * 16)
            sy = round(cy + math.sin(ang) * 15)
            b.sparkle(sx, sy, 3 if i % 2 == 0 else 2, 4, 6)
    elif f == 6:
        for i in range(5):
            ang = i * (2 * math.pi / 5) + 0.6
            sx = round(cx + math.cos(ang) * 18)
            sy = round(cy + math.sin(ang) * 17)
            b.sparkle(sx, sy, 1, 5, 6)
    else:
        for i in range(3):
            ang = i * 2.1 + 0.9
            b.pset(round(cx + math.cos(ang) * 19), round(cy + math.sin(ang) * 18), 5)
            b.pset(round(cx + math.cos(ang) * 19) + 1, round(cy + math.sin(ang) * 18), 6)

    b.outline(1, diagonals=False)
    return b


def fx_hit(f: int, rng: random.Random) -> CellBuffer:
    """Sharp comic/RPG starburst flash + perpendicular cross-lines + impact sparks."""
    b = CellBuffer(margin=2)
    cx, cy = 24, 24

    if f == 0:
        b.poly(star_poly(cx, cy, 6, 7, 2.5, 0.2), 4)
        b.circle(cx, cy, 2, 6, fill=True)
    elif f in (1, 2, 3, 4):
        ro = [13, 17, 19, 17][f - 1]
        ri = [4.5, 6.0, 5.5, 4.0][f - 1]
        if f <= 3:
            b.poly(star_poly(cx, cy, 9, ro, ri, rot=0.15 * f), 3 if f < 3 else 2)
            b.poly(star_poly(cx, cy, 9, ro * 0.72, ri * 0.75, rot=0.15 * f), 4)
            b.poly(star_poly(cx, cy, 5, ro * 0.48, ri * 0.5, rot=0.15 * f), 6)
        else:
            pts = star_poly(cx, cy, 9, ro, ri, rot=0.6)
            for i in range(len(pts)):
                p1 = pts[i]
                p2 = pts[(i + 1) % len(pts)]
                b.line(round(p1[0]), round(p1[1]), round(p2[0]), round(p2[1]), 3)
        for i in range(4):
            ang = i * math.pi / 2 + 0.45
            sx = round(cx + math.cos(ang) * (ro + 2))
            sy = round(cy + math.sin(ang) * (ro + 2))
            b.circle(sx, sy, 1.0, 5, fill=True)
            b.pset(sx, sy, 6)
    elif f == 5:
        for i in range(8):
            ang = i * math.pi / 4 + 0.2
            b.line(
                round(cx + math.cos(ang) * 13),
                round(cy + math.sin(ang) * 13),
                round(cx + math.cos(ang) * 19),
                round(cy + math.sin(ang) * 19),
                3,
            )
            b.pset(round(cx + math.cos(ang) * 19), round(cy + math.sin(ang) * 19), 5)
    elif f == 6:
        for i in range(6):
            ang = i * math.pi / 3 + 0.3
            sx = round(cx + math.cos(ang) * 18)
            sy = round(cy + math.sin(ang) * 18)
            b.pset(sx, sy, 4)
            b.pset(sx + 1, sy, 6)
    else:
        for i in range(4):
            ang = i * math.pi / 2 + 0.4
            b.pset(round(cx + math.cos(ang) * 20), round(cy + math.sin(ang) * 20), 3)
            b.pset(round(cx + math.cos(ang) * 21), round(cy + math.sin(ang) * 21), 5)

    b.outline(1, diagonals=False)
    return b


def fx_heal(f: int, rng: random.Random) -> CellBuffer:
    """Rising pixel plus (+) crosses + soft uplifting base ring + sparkles."""
    b = CellBuffer(margin=2)
    cx, base_y = 24, 34
    p_map = {"1": 1, "2": 2, "3": 3, "4": 4, "5": 5, "6": 6}

    if f == 0:
        b.ellipse(cx, base_y, 7, 2.5, 3, fill=False)
        b.stamp(PLUS_SMALL, cx, base_y - 6, p_map)
    elif f in (1, 2, 3, 4):
        rx = [11, 14, 15, 13][f - 1]
        b.ellipse(cx, base_y + 1, rx, 3.5, 3 if f < 4 else 2, fill=False)
        b.ellipse(cx, base_y, rx - 3, 2.2, 4, fill=False)
        rise = (f - 1) * 3.5
        b.stamp(PLUS_LARGE if f in (2, 3) else PLUS_MED, cx, round(27 - rise), p_map)
        b.stamp(PLUS_MED, cx - 10, round(30 - rise * 1.1), p_map)
        b.stamp(PLUS_MED, cx + 10, round(29 - rise * 0.9), p_map)
        if f >= 2:
            b.stamp(PLUS_SMALL, cx - 6, round(19 - rise * 0.8), p_map)
            b.stamp(PLUS_SMALL, cx + 7, round(20 - rise * 0.85), p_map)
    elif f == 5:
        b.stamp(PLUS_MED, cx, 13, p_map)
        b.stamp(PLUS_SMALL, cx - 11, 17, p_map)
        b.stamp(PLUS_SMALL, cx + 11, 16, p_map)
        b.sparkle(cx - 5, 24, 2, 4, 6)
        b.sparkle(cx + 6, 25, 2, 4, 6)
    elif f == 6:
        for sx, sy in [(cx, 10), (cx - 11, 13), (cx + 11, 12), (cx - 4, 18), (cx + 5, 19)]:
            b.sparkle(sx, sy, 2 if sx == cx else 1, 4, 6)
    else:
        for sx, sy in [(cx, 8), (cx - 10, 11), (cx + 10, 10)]:
            b.pset(sx, sy, 4)
            b.pset(sx, sy - 1, 6)

    b.outline(1, diagonals=False)
    return b


def fx_stat_change(f: int, direction: int) -> CellBuffer:
    """Crisp upward (direction=-1) or downward (direction=+1) arrows & motion chevrons."""
    b = CellBuffer(margin=2)
    cx, cy = 24, 24
    shift = (f - 3) * 2.2 * direction

    def streak(sx: int, y_mid: int, length: int, c: int) -> None:
        b.line(sx, y_mid - length // 2, sx, y_mid + length // 2, c)

    def mini_chevron(mx: int, my: int, c: int) -> None:
        b.pset(mx, my + direction * 2, c)
        b.pset(mx - 1, my + direction, c)
        b.pset(mx + 1, my + direction, c)
        b.pset(mx - 2, my, c)
        b.pset(mx + 2, my, c)

    if f == 0:
        draw_chevron_arrow(b, cx, round(cy - direction * 5), 1, direction, 3, 5)
    elif f in (1, 2, 3, 4):
        for sx, h_str in [(-14, 11), (-7, 15), (7, 15), (14, 11)]:
            streak(cx + sx, round(cy + shift * 0.4), h_str, 3 if abs(sx) == 14 else 4)
        draw_chevron_arrow(b, cx, round(cy + shift * 0.7), 2, direction, 3, 5)
        draw_chevron_arrow(b, cx - 12, round(cy + shift * 0.9 - direction * 4), 1, direction, 4, 6)
        draw_chevron_arrow(b, cx + 12, round(cy + shift * 0.9 - direction * 4), 1, direction, 4, 6)
        if f in (2, 3):
            b.sparkle(cx, round(cy + shift * 0.7 + direction * 3), 3, 5, 6)
    elif f == 5:
        draw_chevron_arrow(b, cx, round(cy + direction * 6), 1, direction, 3, 5)
        mini_chevron(cx - 11, round(cy + direction * 7), 4)
        mini_chevron(cx + 11, round(cy + direction * 7), 4)
    elif f == 6:
        for sx in (-11, 0, 11):
            mini_chevron(cx + sx, round(cy + direction * 11), 5 if sx == 0 else 4)
    else:
        for sx in (-10, 0, 10):
            yy = round(cy + direction * 13)
            b.pset(cx + sx, yy + direction, 5)
            b.pset(cx + sx - 1, yy, 3)
            b.pset(cx + sx + 1, yy, 3)

    b.outline(1, diagonals=False)
    return b


GENERATORS: dict[str, Callable[[int, random.Random], CellBuffer]] = {
    "Normal": fx_normal,
    "Fighting": fx_fighting,
    "Flying": fx_flying,
    "Poison": fx_poison,
    "Ground": fx_ground,
    "Rock": fx_rock,
    "Bug": fx_bug,
    "Ghost": fx_ghost,
    "Steel": fx_steel,
    "Fire": fx_fire,
    "Water": fx_water,
    "Grass": fx_grass,
    "Electric": fx_electric,
    "Psychic": fx_psychic,
    "Ice": fx_ice,
    "Dragon": fx_dragon,
    "Dark": fx_dark,
    "Fairy": fx_fairy,
    "Hit": fx_hit,
    "Heal": fx_heal,
    "StatUp": lambda f, r: fx_stat_change(f, -1),
    "StatDown": lambda f, r: fx_stat_change(f, +1),
}


def build_sheet() -> Image.Image:
    width = FRAMES * CELL
    height = len(ROW_NAMES) * CELL
    sheet = Image.new("RGBA", (width, height), (0, 0, 0, 0))

    for row_idx, name in enumerate(ROW_NAMES):
        pal = PALETTES[name]
        gen = GENERATORS[name]
        for frame_idx in range(FRAMES):
            rng = random.Random(row_idx * 1000 + frame_idx * 37)
            buf = gen(frame_idx, rng)
            cell_img = buf.to_rgba(pal)
            sheet.paste(cell_img, (frame_idx * CELL, row_idx * CELL))

    return sheet


def build_preview(sheet: Image.Image) -> Image.Image:
    w, h = sheet.size
    pw, ph = w * 4, h * 4
    bg = Image.new("RGBA", (pw, ph), (128, 128, 128, 255))
    px = bg.load()

    cell4 = CELL * 4
    for y in range(ph):
        if y % cell4 == 0 or y % cell4 == cell4 - 1:
            for x in range(pw):
                px[x, y] = (110, 110, 110, 255)
    for x in range(pw):
        if x % cell4 == 0 or x % cell4 == cell4 - 1:
            for y in range(ph):
                px[x, y] = (110, 110, 110, 255)

    upscaled = sheet.resize((pw, ph), Image.Resampling.NEAREST)
    return Image.alpha_composite(bg, upscaled).convert("RGB")


def verify_sheet(sheet: Image.Image) -> None:
    expected_w = FRAMES * CELL
    expected_h = len(ROW_NAMES) * CELL
    assert sheet.size == (expected_w, expected_h), f"Bad sheet size: {sheet.size}"
    assert sheet.mode == "RGBA", f"Expected RGBA, got {sheet.mode}"

    px = sheet.load()
    for row_idx, name in enumerate(ROW_NAMES):
        row_colors: set[tuple[int, int, int]] = set()
        for frame_idx in range(FRAMES):
            opaque_count = 0
            x_off = frame_idx * CELL
            y_off = row_idx * CELL
            for ly in range(CELL):
                for lx in range(CELL):
                    r, g, b, a = px[x_off + lx, y_off + ly]
                    assert a in (0, 255), f"Invalid alpha {a} at {name} f{frame_idx+1} ({lx},{ly})"
                    if a == 255:
                        opaque_count += 1
                        row_colors.add((r, g, b))
                        assert 0 < lx < CELL - 1 and 0 < ly < CELL - 1, (
                            f"Edge pixel touched at {name} frame {frame_idx+1} ({lx},{ly})"
                        )
            if frame_idx < 7:
                assert opaque_count > 0, f"Frame {frame_idx+1} is empty for {name}"
        assert len(row_colors) <= 8, f"Row {name} has {len(row_colors)} colors (>8)"


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    sheet = build_sheet()
    verify_sheet(sheet)

    sheet_path = out_dir / "effects.png"
    sheet.save(sheet_path, format="PNG")

    reloaded = Image.open(sheet_path)
    verify_sheet(reloaded)

    meta = {
        "cell": CELL,
        "frames": FRAMES,
        "fps": FPS,
        "rows": {name: idx for idx, name in enumerate(ROW_NAMES)},
    }
    (out_dir / "effects.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    preview = build_preview(reloaded)
    preview.save(out_dir / "effects_x4.png", format="PNG")
    print(f"Generated {sheet_path} ({reloaded.size}), effects.json, and effects_x4.png ({preview.size}).")


if __name__ == "__main__":
    main()
