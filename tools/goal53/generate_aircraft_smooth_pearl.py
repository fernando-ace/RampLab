"""Refine the pearl A320 waterline at the texture's native 2048px resolution."""
from pathlib import Path
import hashlib
import json
import math
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
DIRECTORY = ROOT / "tools/goal53/assets/amvlab-aircraft-models/liveries"
SOURCE = DIRECTORY / "T_AmvlabA320Livery_Pearl.png"
OUTPUT = DIRECTORY / "T_AmvlabA320Livery_SmoothPearl.png"


def coverage(y, center, half_width):
    return max(0.0, min(1.0, half_width + 0.5 - abs(y - center)))


def main():
    image = Image.open(SOURCE).convert("RGB")
    if image.size != (2048, 2048):
        raise ValueError("Expected the 2048px pearl atlas")
    original = image.copy()
    pixels = image.load()
    for window_y in (298, 675):
        for px in range(230, 1900):
            x = (px + 0.5) / 2
            # Preserve the door outlines and the original UV island boundaries.
            if 148 < x < 176 or 760 < x < 792:
                continue
            boundary = (window_y + 18 * max(0, (150 - x) / 130) ** 2
                        - 33 * max(0, (x - 780) / 190) ** 1.4)
            for py in range(max(0, round((boundary + 2) * 2)),
                            min(2048, round((boundary + 13) * 2))):
                r, g, b = original.getpixel((px, py))
                # Keep dark door, window and seam pixels. The colored waterline
                # itself is replaced by a continuous, antialiased curve.
                if min(r, g, b) < 25 or max(r, g, b) - min(r, g, b) > 95:
                    continue
                belly = round(237 - 17 * max(0.0, min(1.0,
                    ((py + 0.5) / 2 - window_y - 18) / 105)) ** 2)
                color = (belly, belly + 1, belly + 2)
                navy = coverage(py + 0.5, (boundary + 5.0) * 2, 3.8)
                gold = coverage(py + 0.5, (boundary + 8.2) * 2, 0.8)
                for alpha, paint in ((navy, (36, 61, 79)), (gold, (153, 116, 64))):
                    color = tuple(round(a * (1 - alpha) + b * alpha)
                                  for a, b in zip(color, paint))
                pixels[px, py] = color
    image.save(OUTPUT, optimize=True)
    manifest = {
        "source": SOURCE.relative_to(ROOT).as_posix(),
        "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "upstream": "A320_nologo by amvlab, CC BY 4.0",
        "license_url": "https://creativecommons.org/licenses/by/4.0/",
        "changes": "Continuous antialiased fuselage waterline; preserves window and door islands.",
        "output_sha256": hashlib.sha256(OUTPUT.read_bytes()).hexdigest(),
        "generator": Path(__file__).relative_to(ROOT).as_posix(),
    }
    OUTPUT.with_suffix(".provenance.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
