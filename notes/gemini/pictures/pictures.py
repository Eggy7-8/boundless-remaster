"""Read trainer battle pictures, box icon indices, and item icon indices from the Boundless Black 2 ROM."""
from __future__ import annotations

from math import ceil, floor
from pathlib import Path
import struct
import sys

from PIL import Image

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
ROM_PATH = ROOT.parent / "Boundless Deluxe" / "roms" / "Boundless Black 2 v1.1.0.nds"

if str(ROOT / "convert") not in sys.path:
    sys.path.insert(0, str(ROOT / "convert"))

from animation import bank, compose, matrix, raw, render, sample, sequences  # noqa: E402
from nds import Rom, blz, lz, narc  # noqa: E402

# ARM9 / autoload segment 5 constants (verified in ROM Boundless Black 2 v1.1.0)
ARM9_RAM = 0x02004000
SEG5_OFF = 0x9ABC0
SEG5_RAM = 0x021FD080
SEG5_LEN = 0x24A74

OFF_BOX_PAL_VANILLA = 0x8C54C
OFF_ITEM_VANILLA = 0x8CD50

ADDR_FORM_TABLE = 0x02205498      # 307 entries x 14 bytes: (species, form, sprite, icon_file, icon_pal, ...)
FORM_COUNT = 307
ADDR_PAL_710 = 0x02206922         # 376 x u16 for species 710..1085 (bits 14..15 = icon palette)
PAL_710_COUNT = 376
ADDR_ITEM_EXCL = 0x02213E6C       # 211 x u16 of unused '???' item IDs in 639..1178
ITEM_EXCL_COUNT = 211
ADDR_TR_FRONT = 0x0221C418        # 512 x u16: trainer_class -> a/0/7/1 picture group
TR_CLASS_COUNT = 512
ADDR_TR_BACK = 0x0221C850         # 36 x (u16 trainer_class, u16 a/0/7/2 picture group)
TR_BACK_COUNT = 36
ADDR_TR_CLASS_META = 0x0221BC18   # 512 x 4 bytes; byte +1 is gender/fallback (0 or 1)


def _seg_off(addr: int) -> int:
    return SEG5_OFF + (addr - SEG5_RAM)


class Pictures:
    """Lazy reader for Boundless Black 2 trainer pictures, box icons, and item icons."""

    def __init__(self, rom_path: str | Path = ROM_PATH):
        self.rom_path = Path(rom_path)
        self.rom = Rom(str(self.rom_path))
        arm9_off, _, _, arm9_size = struct.unpack_from("<4I", self.rom.d, 0x20)
        self.code = blz(self.rom.d[arm9_off : arm9_off + arm9_size])

        self._tr_front_narc = None
        self._tr_back_narc = None
        self._personal = None
        self._idx_to_sf = None
        self._form_tbl = None
        self._pal_710 = None
        self._item_excl = None
        self._tr_front_tbl = None
        self._tr_back_tbl = None
        self._tr_meta = None

    def _init_trainers(self):
        if self._tr_front_tbl is None:
            self._tr_front_tbl = struct.unpack_from(
                f"<{TR_CLASS_COUNT}H", self.code, _seg_off(ADDR_TR_FRONT)
            )
            o_back = _seg_off(ADDR_TR_BACK)
            self._tr_back_tbl = {
                cid: pic
                for cid, pic in (
                    struct.unpack_from("<2H", self.code, o_back + i * 4)
                    for i in range(TR_BACK_COUNT)
                )
            }
            o_meta = _seg_off(ADDR_TR_CLASS_META)
            self._tr_meta = self.code[o_meta : o_meta + TR_CLASS_COUNT * 4]

    def _init_icons(self):
        if self._form_tbl is not None:
            return
        o_form = _seg_off(ADDR_FORM_TABLE)
        self._form_tbl = {}
        for i in range(FORM_COUNT):
            sp, fm, _, ico, pal = struct.unpack_from("<5H", self.code, o_form + i * 14)
            self._form_tbl[(sp, fm)] = (ico, pal)
        self._pal_710 = struct.unpack_from(
            f"<{PAL_710_COUNT}H", self.code, _seg_off(ADDR_PAL_710)
        )
        p_narc = narc(self.rom.file("a/0/1/6"))
        self._personal = []
        self._idx_to_sf = {}
        for sp, d in enumerate(p_narc):
            if sp == 709:
                self._personal.append(None)
                continue
            first_form, sprite_offset, form_count, flags = struct.unpack_from("<HHBB", d, 0x1C)
            self._personal.append((first_form, sprite_offset, form_count, bool(flags & 128)))
            if sp < 1222 and first_form and form_count > 1:
                for k in range(1, form_count):
                    self._idx_to_sf[first_form + k - 1] = (sp, k)
        for sp in range(min(1222, len(p_narc))):
            if sp != 709 and sp not in self._idx_to_sf:
                self._idx_to_sf[sp] = (sp, 0)

    def _init_items(self):
        if self._item_excl is None:
            self._item_excl = struct.unpack_from(
                f"<{ITEM_EXCL_COUNT}H", self.code, _seg_off(ADDR_ITEM_EXCL)
            )
            self._item_excl_set = set(self._item_excl)

    def trainer_pic_id(self, class_id: int, back: bool = False) -> int:
        """Return the 8-file group index in a/0/7/1 (front) or a/0/7/2 (back)."""
        self._init_trainers()
        if not 0 <= class_id < TR_CLASS_COUNT:
            raise ValueError(f"trainer class {class_id} out of range 0..{TR_CLASS_COUNT - 1}")
        if back:
            if class_id in self._tr_back_tbl:
                return self._tr_back_tbl[class_id]
            return 0 if self._tr_meta[class_id * 4 + 1] == 1 else 1
        return self._tr_front_tbl[class_id]

    def _render_trainer_group(self, g: list[bytes]) -> list[tuple[Image.Image, int]]:
        files = [b""] * 20
        files[2] = g[1]
        files[4:9] = g[2:7]
        files[18] = g[7]
        try:
            frames, _ = render(files, "front")
            return frames
        except ValueError as exc:
            if "MCSS texture bounds" not in str(exc):
                raise
        # Some vanilla trainer MCSS tables (e.g. a/0/7/1 groups 94, 131, 156) contain a cell
        # whose texture rect extends past sheet.height (either unused or clipped on hardware).
        g_pix = bank(raw(files[2]), b"RGCN", b"RAHC")
        p_pal = bank(raw(files[18]), b"RLCN", b"TTLP")
        _, _, length, pos = struct.unpack_from("<4I", p_pal, 0)
        pal = [
            tuple(((c >> k) & 31) * 255 // 31 for k in (0, 5, 10)) + (255 if j % 16 else 0,)
            for j, (c,) in enumerate(struct.iter_unpack("<H", p_pal[pos : pos + length]))
        ]
        _, _, _, length, pos = struct.unpack_from("<5I", g_pix, 4)
        pixels = [v for a in g_pix[pos : pos + length] for v in (a & 15, a >> 4)]
        sheet = Image.new("RGBA", (256, len(pixels) // 256))
        sheet.putdata([pal[i] for i in pixels])

        banks = {raw(files[k])[:4]: raw(files[k]) for k in range(4, 8)}
        c = bank(banks[b"RECN"], b"RECN", b"KBEC")
        info = files[8]
        if info and info[:4] != struct.pack("<I", struct.unpack_from("<H", c, 0)[0]):
            info = raw(info)
        n = struct.unpack_from("<H", c, 0)[0]
        cells = []
        for i in range(n):
            row = []
            for off in (24, 0):
                x, y, w, h, u, v = struct.unpack_from("<6i", info, 12 + 48 * i + off)
                if not w and not h:
                    continue
                w, h, u, v = [k // 4096 for k in (w, h, u, v)]
                crop = Image.new("RGBA", (w, h))
                cw, ch = min(w, 256 - u), min(h, sheet.height - v)
                if cw > 0 and ch > 0 and u >= 0 and v >= 0:
                    crop.paste(sheet.crop((u, v, u + cw, v + ch)), (0, 0))
                row.append((x / 256, -y / 256, crop))
            cells.append(row)

        child = sequences(bank(banks[b"RNAN"], b"RNAN", b"KNBA"))
        roots = sequences(bank(banks[b"RAMN"], b"RAMN", b"KNBA"))
        m = bank(banks[b"RCMN"], b"RCMN", b"KBCM")
        _, _, table, nodes = struct.unpack_from("<HHII", m, 0)
        timeline, elapsed, bounds = [], 0, [0, 0, 0, 0]
        for ticks, root in roots[0][0]:
            n_nodes, _, off = struct.unpack_from("<HHI", m, table + 8 * root[0])
            pose = [struct.unpack_from("<HhhH", m, nodes + off + j * 8) for j in range(n_nodes)]
            for tick in range(ticks):
                objects, shared = [], {}
                for seq, x, y, attr in pose:
                    slot = attr >> 8
                    state = shared.setdefault(slot, sample(child[seq], tick + (elapsed if attr & 1 else 0)))
                    mat = compose(matrix(root), matrix(state, x, y))
                    for dx, dy, im in cells[state[0]]:
                        tr = compose(mat, (1, 0, dx, 0, 1, dy))
                        objects.append((tr, im))
                        a, b, c0, d, e, f = tr
                        for uu in (0, im.width):
                            for vv in (0, im.height):
                                xx, yy = round(a * uu + b * vv + c0, 8), round(d * uu + e * vv + f, 8)
                                bounds = [min(bounds[0], xx), min(bounds[1], yy), max(bounds[2], xx), max(bounds[3], yy)]
                if timeline and timeline[-1][0] == objects:
                    timeline[-1][1] += 1
                else:
                    timeline.append([objects, 1])
            elapsed += ticks
        x, y = map(floor, bounds[:2])
        size = ceil(bounds[2]) - x, ceil(bounds[3]) - y
        out = []
        for objects, t in timeline:
            frame = Image.new("RGBA", size)
            for (a, b, c0, d, e, f), im in reversed(objects):
                det = a * e - b * d
                if not det:
                    continue
                inv = (e, -b, e * (x - c0) - b * (y - f), -d, a, a * (y - f) - d * (x - c0))
                frame.alpha_composite(
                    im.transform(size, Image.Transform.AFFINE, tuple(v / det for v in inv), Image.Resampling.NEAREST)
                )
            out.append((frame, t))
        return out

    def trainer(self, class_id: int, back: bool = False) -> list[tuple[Image.Image, int]]:
        """Return [(RGBA picture, duration in 60ths of a second)] for trainer class `class_id`."""
        pic = self.trainer_pic_id(class_id, back=back)
        if back:
            if self._tr_back_narc is None:
                self._tr_back_narc = narc(self.rom.file("a/0/7/2"))
            return self._render_trainer_group(self._tr_back_narc[pic * 8 : pic * 8 + 8])
        if self._tr_front_narc is None:
            self._tr_front_narc = narc(self.rom.file("a/0/7/1"))
        return self._render_trainer_group(self._tr_front_narc[pic * 8 : pic * 8 + 8])

    def icon(self, index: int) -> tuple[int, int]:
        """Return (file number, palette number) in a/0/0/7 for Pokemon/form `index`."""
        self._init_icons()
        if 0 <= index < 650:
            return 8 + index * 2, self.code[OFF_BOX_PAL_VANILLA + index] & 15
        if 650 <= index < 709:
            sp, fm = self._idx_to_sf[index]
            if fm == 0:
                # 650..684, 700, 701: Egg / Pokestar Studios props
                if index == 650:
                    return 8 + 683 * 2, 0
                return 8 + 684 * 2, 0
            _, so, _, pal_forms = self._personal[sp]
            file_no = 1378 + (so + fm - 1) * 2
            pal_idx = sp if pal_forms else 686 + so + fm
            return file_no, self.code[OFF_BOX_PAL_VANILLA + pal_idx] & 15
        if 710 <= index <= 1085:
            return (index + 45) * 2, self._pal_710[index - 710] >> 14
        if index >= 1222 and index in self._idx_to_sf:
            sp, fm = self._idx_to_sf[index]
            if (sp, fm) in self._form_tbl:
                return self._form_tbl[(sp, fm)]
            _, so, _, pal_forms = self._personal[sp]
            if so == 0 or pal_forms:
                return self.icon(sp)
            file_no = 1378 + (so + fm - 1) * 2
            pal_idx = sp if pal_forms else 686 + so + fm
            return file_no, self.code[OFF_BOX_PAL_VANILLA + pal_idx] & 15
        raise ValueError(f"no box icon for index {index}")

    def item(self, number: int) -> tuple[int, int]:
        """Return (picture file, palette file) in a/0/2/5 for item `number`."""
        self._init_items()
        if number == 534:
            return 1025, 1026
        if number == 535:
            return 1027, 1028
        if 0 <= number <= 638:
            return struct.unpack_from("<2H", self.code, OFF_ITEM_VANILLA + number * 4)
        if 639 <= number <= 1178 and number not in self._item_excl_set:
            idx = (number - 637) - sum(1 for x in self._item_excl if x < number)
            f = 0x401 + idx * 2
            return f, f + 1
        return struct.unpack_from("<2H", self.code, OFF_ITEM_VANILLA)


_DEFAULT: Pictures | None = None


def _default() -> Pictures:
    global _DEFAULT
    if _DEFAULT is None:
        _DEFAULT = Pictures(ROM_PATH)
    return _DEFAULT


def trainer(class_id: int, back: bool = False) -> list[tuple[Image.Image, int]]:
    """Return [(RGBA picture, duration in 60ths of a second)] for trainer class `class_id`."""
    return _default().trainer(class_id, back=back)


def trainer_back(class_id: int = 0) -> list[tuple[Image.Image, int]]:
    """Return [(RGBA picture, duration in 60ths of a second)] for trainer class back sprite (0 = Nate)."""
    return _default().trainer(class_id, back=True)


def icon(index: int) -> tuple[int, int]:
    """Return (file number, palette number) in a/0/0/7 for Pokemon/form `index`."""
    return _default().icon(index)


def item(number: int) -> tuple[int, int]:
    """Return (picture file, palette file) in a/0/2/5 for item `number`."""
    return _default().item(number)
