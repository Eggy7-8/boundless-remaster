"""Verify pixel-art scenery assets in C:\\Users\\blake\\Documents\\Boundless Remaster\\notes\\gemini."""

from pathlib import Path
from PIL import Image
import hashlib
import sys

HERE = Path(__file__).resolve().parent

BACKGROUNDS = [
    "background-forest",
    "background-cave",
    "background-beach",
    "background-city",
    "background-snow",
    "background-night",
]

GROUNDS = [
    "ground-grass",
    "ground-sand",
    "ground-cave",
    "ground-snow",
    "ground-water",
]

PILLARS = [
    "pillar-1",
    "pillar-2",
    "pillar-3",
    "pillar-4",
]

EXPECTED = (
    [(name, (1024, 256), "background") for name in BACKGROUNDS]
    + [(name, (256, 256), "ground") for name in GROUNDS]
    + [(name, (128, 256), "pillar") for name in PILLARS]
)


def check_image(name: str, expected_size: tuple[int, int], kind: str) -> tuple[bool, str, str]:
    path = HERE / f"{name}.png"
    errors: list[str] = []
    if not path.is_file():
        return False, f"MISSING: {path.name}", ""

    with Image.open(path) as img:
        if img.size != expected_size:
            errors.append(f"size {img.size} != {expected_size}")

        rgba = img.convert("RGBA")
        pixels = list(rgba.get_flattened_data()) if hasattr(rgba, "get_flattened_data") else list(rgba.getdata())
        alphas = {p[3] for p in pixels}
        bad_alphas = alphas - {0, 255}
        if bad_alphas:
            errors.append(f"invalid alpha values ({len(bad_alphas)}): {sorted(bad_alphas)[:8]}")

        opaque_colors = {p[:3] for p in pixels if p[3] == 255}
        color_count = len(opaque_colors)
        if color_count > 32:
            errors.append(f"color count {color_count} > 32")
        if color_count == 0:
            errors.append("no opaque pixels")

        w, h = rgba.size
        transparent_count = sum(1 for p in pixels if p[3] == 0)
        extra = ""

        if kind == "background":
            if transparent_count > 0:
                errors.append(f"background has {transparent_count} transparent pixels")
            # Measure seam difference between left (x=0) and right (x=w-1) columns.
            diffs = []
            for y in range(h):
                p0 = rgba.getpixel((0, y))[:3]
                p1 = rgba.getpixel((w - 1, y))[:3]
                diffs.append(sum(abs(a - b) for a, b in zip(p0, p1)) / 3.0)
            avg_seam = sum(diffs) / len(diffs)
            max_seam = max(diffs)
            exact_match = sum(1 for d in diffs if d == 0.0)
            extra = f"seam avg={avg_seam:.1f} max={max_seam:.1f} exact={exact_match}/{h}"
            if avg_seam > 22.0:
                errors.append(f"left/right seam diff too high (avg={avg_seam:.1f})")
        else:
            if transparent_count == 0:
                errors.append("missing transparent exterior (0 transparent pixels)")
            corners = [
                rgba.getpixel((0, 0))[3],
                rgba.getpixel((w - 1, 0))[3],
                rgba.getpixel((0, h - 1))[3],
                rgba.getpixel((w - 1, h - 1))[3],
            ]
            if any(c != 0 for c in corners):
                errors.append(f"non-transparent corner(s): {corners}")
            opaque_pct = 100.0 * (len(pixels) - transparent_count) / len(pixels)
            extra = f"opaque={opaque_pct:.1f}%"
            if opaque_pct < 15.0 or opaque_pct > 90.0:
                errors.append(f"unexpected opaque coverage {opaque_pct:.1f}%")

        # Check all non-255 alpha pixels are strictly 0 (already checked) and RGB normalized for transparent
        digest = hashlib.sha256(rgba.tobytes()).hexdigest()[:12]

    if errors:
        return False, f"FAIL {name}.png: " + "; ".join(errors), digest
    return True, f"PASS {name}.png  {expected_size[0]}x{expected_size[1]}  colors={color_count:2d}  alpha={sorted(alphas)}  {extra}", digest


def main() -> int:
    all_ok = True
    pillar_hashes: dict[str, str] = {}
    for name, size, kind in EXPECTED:
        ok, msg, digest = check_image(name, size, kind)
        print(msg)
        if not ok:
            all_ok = False
        if kind == "pillar" and digest:
            pillar_hashes[name] = digest

    if len(pillar_hashes) == len(PILLARS) and len(set(pillar_hashes.values())) != len(PILLARS):
        print("FAIL: duplicate pillar image detected")
        all_ok = False

    if all_ok:
        print(f"\nALL {len(EXPECTED)} CHECKS PASSED")
        return 0
    print("\nCHECK FAILED")
    return 1


if __name__ == "__main__":
    sys.exit(main())
