"""Generate a deterministic, tileable grayscale apron color-modulation map."""
from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter, __version__ as PILLOW_VERSION

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "tools/goal53/assets/pavement/apron_macro/apron_macro_variation.png"
SIZE = 256
SEED = 530116


def periodic_noise(grid: int, seed: int) -> Image.Image:
    rng = random.Random(seed)
    base = Image.new("L", (grid, grid))
    base.putdata([rng.randrange(256) for _ in range(grid * grid)])
    tiled = Image.new("L", (grid * 3, grid * 3))
    for y in range(3):
        for x in range(3):
            tiled.paste(base, (x * grid, y * grid))
    enlarged = tiled.resize((SIZE * 3, SIZE * 3), Image.Resampling.BICUBIC)
    return enlarged.crop((SIZE, SIZE, SIZE * 2, SIZE * 2)).filter(ImageFilter.GaussianBlur(1.2))


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    # Keep the base texture at airport scale. The prior 23/47-cell bands
    # introduced 2–5 m stipple that read as a tiled checker from the camera.
    # Doubling map resolution and grid frequencies preserves the material's
    # established physical noise wavelength while allowing a 520 m world tile.
    fields = [periodic_noise(grid, SEED + index * 101) for index, grid in enumerate((10, 22))]
    weights = (0.58, 0.42)
    field_pixels = [list(field.get_flattened_data()) for field in fields]
    result = []
    for index in range(SIZE * SIZE):
        value = sum(pixels[index] * weight for pixels, weight in zip(field_pixels, weights))
        # Keep the image close to neutral gray so it modulates albedo gently.
        value = 128.0 + (value - 127.5) * 0.58
        result.append(max(0, min(255, round(value))))
    texture = Image.new("L", (SIZE, SIZE))
    texture.putdata(result)
    # The macro must stay below the camera's visible spatial frequency. At a
    # 260 m tile, blur pixel-scale detail into broad pavement mottling.
    texture = texture.filter(ImageFilter.GaussianBlur(3.0))

    # Broad, low contrast wear patches use wrapped distance so seams remain clean.
    wear = Image.new("L", (SIZE, SIZE), 255)
    wear_pixels = wear.load()
    # Patch centers were authored in a 512 px reference map. Centers scale
    # with the new 256 px output and the doubled world tile; radii scale by
    # one quarter so their real-world dimensions stay unchanged.
    reference_patches = [
        (74, 91, 31, 17, 0.08), (208, 137, 43, 23, 0.07),
        (346, 69, 27, 15, 0.06), (426, 260, 38, 22, 0.07),
        (117, 344, 34, 18, 0.06), (279, 411, 45, 20, 0.08),
        (470, 462, 24, 14, 0.05),
    ]
    patches = [(cx * SIZE / 512, cy * SIZE / 512,
                rx * SIZE / 1024, ry * SIZE / 1024, amount)
               for cx, cy, rx, ry, amount in reference_patches]
    for y in range(SIZE):
        for x in range(SIZE):
            darkening = 0.0
            for cx, cy, rx, ry, amount in patches:
                raw_dx = abs(x - cx) % SIZE
                raw_dy = abs(y - cy) % SIZE
                dx = min(raw_dx, SIZE - raw_dx) / rx
                dy = min(raw_dy, SIZE - raw_dy) / ry
                distance = dx * dx + dy * dy
                if distance < 4.0:
                    darkening += amount * (2.718281828 ** (-1.6 * distance))
            if darkening:
                wear_pixels[x, y] = round(255 * max(0.92, 1.0 - darkening))
    texture = ImageChops.multiply(texture, wear)
    texture.save(OUTPUT, optimize=True)
    manifest = {
        "generator": "tools/goal53/generate_apron_macro_texture.py",
        "pillow_version": PILLOW_VERSION,
        "generator_algorithm": "Seeded, periodic multi-scale Pillow noise with low-contrast wrapped wear patches",
        "seed": SEED,
        "dimensions_px": [SIZE, SIZE],
        "physical_tile_size_m": 520,
        "wear_patch_count": len(patches),
        "color_space": "linear grayscale modulation",
        "license": "Original project-authored texture; no third-party image or texture source",
        "sha256": hashlib.sha256(OUTPUT.read_bytes()).hexdigest().upper(),
    }
    provenance = OUTPUT.parent / "provenance.json"
    provenance.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
