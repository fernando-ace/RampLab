"""Generate a project-owned apron concrete texture with restrained slab variation."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "tools/goal53/assets/pavement/apron-wear/apron_wear.png"
OUT = ROOT / "tools/goal53/assets/pavement/apron-slabs"
SIZE = 1024
SEED = 530296
PANEL = 64
TILE_METERS = 128


def main() -> None:
    rng = random.Random(SEED)
    base = Image.open(SOURCE).convert("RGB")
    if base.size != (SIZE, SIZE):
        raise ValueError("Unexpected source dimensions")
    # Draw wrapped panels so both the staggered joints and tone field tile.
    tones = Image.new("L", (SIZE * 3, SIZE * 3), 128)
    draw = ImageDraw.Draw(tones)
    panels = []
    for row in range(SIZE // PANEL):
        offset = (row % 2) * (PANEL // 2)
        for col in range(SIZE // PANEL):
            panels.append((col * PANEL + offset, row * PANEL,
                           rng.randint(-18, 18), rng.randint(18, 28),
                           rng.random() < 0.82, rng.random() < 0.75))
    for tile_y in (-SIZE, 0, SIZE, SIZE * 2):
        for tile_x in (-SIZE, 0, SIZE, SIZE * 2):
            for x, y, tone, depth, horizontal, vertical in panels:
                x, y = x + tile_x + SIZE, y + tile_y + SIZE
                draw.rectangle((x, y, x + PANEL - 1, y + PANEL - 1), fill=128 + tone)
                if horizontal:
                    draw.line((x, y, x + PANEL - 1, y), fill=128 + tone - depth)
                if vertical:
                    draw.line((x, y, x, y + PANEL - 1), fill=128 + tone - depth)
    tones = tones.crop((SIZE, SIZE, SIZE * 2, SIZE * 2))
    tones = tones.filter(ImageFilter.GaussianBlur(0.35))
    result = ImageChops.add(base, tones.convert("RGB"), offset=-128)
    OUT.mkdir(parents=True, exist_ok=True)
    output = OUT / "apron_slabs.png"
    result.save(output, optimize=True)
    record = {
        "generator": "tools/goal53/generate_apron_slabs.py",
        "source": SOURCE.relative_to(ROOT).as_posix(),
        "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest().upper(),
        "seed": SEED, "dimensions": [SIZE, SIZE], "tile_meters": TILE_METERS,
        "panel_meters": TILE_METERS * PANEL / SIZE,
        "method": "Staggered, subtly varied concrete panels with intermittent softened joints.",
        "license": "Original RampLab procedural texture, derived from project-owned apron wear.",
        "sha256": hashlib.sha256(output.read_bytes()).hexdigest().upper(),
    }
    (OUT / "provenance.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
