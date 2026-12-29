"""Add an original sweeping tail treatment to the resident pearl A320 atlas."""
from pathlib import Path
import hashlib
import json
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
DIRECTORY = ROOT / "tools/goal53/assets/amvlab-aircraft-models/liveries"
SOURCE = DIRECTORY / "T_AmvlabA320Livery_SmoothPearl.png"
OUTPUT = DIRECTORY / "T_AmvlabA320Livery_SweptTail.png"


def main():
    image = Image.open(SOURCE).convert("RGB")
    if image.size != (2048, 2048):
        raise ValueError("Expected the 2048px resident pearl atlas")
    pixels = image.load()
    for top, bottom in ((0, 220), (400, 585)):
        for px in range(1440, 1980):
            x = (px + 0.5) / 2
            sweep = 172.0 - 0.72 * (x - 760) + 0.0008 * (x - 850) ** 2
            for py in range(top * 2, bottom * 2):
                r, g, b = pixels[px, py]
                if not (r < 80 and 25 < g < 90 and b > g + 12):
                    continue
                distance = (py + 0.5) / 2 - top - sweep
                for low, high, color in (
                    (23.0, 48.0, (70, 120, 143)),
                    (51.0, 55.0, (170, 133, 75)),
                ):
                    alpha = max(0.0, min(1.0, (distance - low) * 2 + 0.5,
                                         (high - distance) * 2 + 0.5))
                    if alpha:
                        r, g, b = (round(a * (1 - alpha) + c * alpha)
                                   for a, c in zip((r, g, b), color))
                pixels[px, py] = (r, g, b)
    image.save(OUTPUT, optimize=True)
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    manifest = {
        "source": SOURCE.relative_to(ROOT).as_posix(),
        "source_sha256": digest(SOURCE),
        "upstream": "A320_nologo by amvlab, CC BY 4.0",
        "license_url": "https://creativecommons.org/licenses/by/4.0/",
        "changes": "Original restrained blue and gold swept tail bands on the two fin UV islands.",
        "output_sha256": digest(OUTPUT),
        "generator": Path(__file__).resolve().relative_to(ROOT).as_posix(),
    }
    OUTPUT.with_suffix(".provenance.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
