"""Generate original, softly worn rubber and service stains for apron stands."""
from pathlib import Path
import hashlib
import json
import math
import random

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "tools/goal53/assets/pavement/service-wear"
SIZE = 1024
METERS = 44.0
SEED = 530260


def main():
    rng = random.Random(SEED)
    wear = Image.new("L", (SIZE, SIZE))
    draw = ImageDraw.Draw(wear)
    def point(x, y):
        return ((x / METERS + 0.5) * SIZE, (y / METERS + 0.5) * SIZE)

    # Several passes of narrow main-wheel traces, feathered and broken by
    # weather. The center remains clear of a conspicuous rectangular slab.
    for side in (-1, 1):
        for pass_index in range(11):
            x = side * 3.8 + rng.uniform(-0.55, 0.55)
            start = rng.uniform(-20, -10)
            end = rng.uniform(1, 18)
            phase = rng.uniform(0, math.tau)
            for step in range(48):
                t = step / 47
                y = start + (end - start) * t
                xx = x + 0.13 * math.sin(phase + t * 4)
                if rng.random() < 0.19:
                    continue
                a = point(xx, y)
                b = point(xx + 0.01, y + (end - start) / 42)
                strength = round((36 + 15 * math.sin(t * math.pi)) * rng.uniform(0.55, 1.0))
                draw.line((a, b), fill=strength, width=rng.choice((2, 3, 4)))

    # Sweeping service-vehicle turns at the margins of the stand.
    for side in (-1, 1):
        for _ in range(7):
            center_x = side * rng.uniform(12, 15)
            center_y = rng.uniform(-12, 2)
            radius = rng.uniform(3.0, 5.3)
            points = []
            for step in range(40):
                angle = -1.1 + step / 39 * 1.85
                points.append(point(center_x + side * radius * math.cos(angle),
                                    center_y + radius * math.sin(angle)))
            draw.line(points, fill=rng.randrange(18, 36), width=rng.choice((2, 3)))

    # Small irregular fluid and equipment stains, with soft edges.
    for _ in range(32):
        x = rng.uniform(-16, 16)
        y = rng.uniform(-17, 17)
        rx, ry = rng.uniform(0.08, 0.55), rng.uniform(0.10, 0.8)
        a = point(x - rx, y - ry)
        b = point(x + rx, y + ry)
        draw.ellipse((*a, *b), fill=rng.randrange(10, 32))
    wear = wear.filter(ImageFilter.GaussianBlur(1.7))
    # Fade the map at its edges so the plane cannot reveal a square border.
    alpha = wear.load()
    for y in range(SIZE):
        for x in range(SIZE):
            edge = min(x, y, SIZE - 1 - x, SIZE - 1 - y)
            fade = min(1.0, edge / 35.0)
            alpha[x, y] = round(alpha[x, y] * fade * rng.uniform(0.76, 1.0))
    image = Image.new("RGBA", wear.size, (32, 35, 36, 0))
    image.putalpha(wear)
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / "service_wear.png"
    image.save(target, optimize=True)
    manifest = {"generator": "tools/goal53/generate_apron_service_wear.py",
                "seed": SEED, "size_pixels": SIZE, "footprint_m": METERS,
                "license": "Original project-owned procedural texture",
                "sha256": hashlib.sha256(target.read_bytes()).hexdigest()}
    (OUT / "provenance.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest))


if __name__ == "__main__":
    main()
