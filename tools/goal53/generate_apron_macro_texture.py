"""Generate a deterministic, tileable airport-scale concrete variation map."""
from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter, __version__ as PILLOW_VERSION

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "tools/goal53/assets/pavement/apron_macro/apron_macro_variation.png"
SIZE = 1024
SEED = 530117
WORLD_TILE_METERS = 2048


def periodic_noise(grid: int, seed: int) -> Image.Image:
    """Upscale a wrapped random lattice into a seamless isotropic noise field."""
    rng = random.Random(seed)
    base = Image.new("L", (grid, grid))
    base.putdata([rng.randrange(256) for _ in range(grid * grid)])
    tiled = Image.new("L", (grid * 3, grid * 3))
    for y in range(3):
        for x in range(3):
            tiled.paste(base, (x * grid, y * grid))
    enlarged = tiled.resize((SIZE * 3, SIZE * 3), Image.Resampling.BICUBIC)
    return enlarged.crop((SIZE, SIZE, SIZE * 2, SIZE * 2))


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    # Each octave covers a different real surface scale over the full 2,048 m
    # map: roughly 256 m, 114 m, 51 m and 21 m. The field has no slab edges,
    # directional streaks, or recognizable single-patch motif.
    octave_grids = (8, 18, 40, 96)
    octave_weights = (0.36, 0.30, 0.22, 0.12)
    fields = [periodic_noise(grid, SEED + index * 101)
              for index, grid in enumerate(octave_grids)]
    field_pixels = [list(field.get_flattened_data()) for field in fields]

    # A subdued neutral modulation stays inside a realistic concrete range;
    # the existing 2 m aggregate texture retains its own low-strength PBR role.
    modulation = []
    for index in range(SIZE * SIZE):
        value = sum(pixels[index] * weight
                    for pixels, weight in zip(field_pixels, octave_weights))
        centered = (value - 127.5) * 0.72
        modulation.append(max(0, min(255, round(128.0 + centered))))
    texture = Image.new("L", (SIZE, SIZE))
    texture.putdata(modulation)

    # Broad, low-contrast staining has wrapped elliptical falloff so the map
    # remains seamless even when a stain crosses a texture boundary.
    wear = Image.new("L", (SIZE, SIZE), 255)
    wear_pixels = wear.load()
    rng = random.Random(SEED + 999)
    patches = []
    for _ in range(18):
        patches.append((rng.randrange(SIZE), rng.randrange(SIZE),
                        rng.randrange(28, 96), rng.randrange(18, 64),
                        rng.uniform(0.025, 0.065)))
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
                wear_pixels[x, y] = round(255 * max(0.88, 1.0 - darkening))
    texture = ImageChops.multiply(texture, wear)
    texture = texture.filter(ImageFilter.GaussianBlur(0.8))
    texture.save(OUTPUT, optimize=True)

    manifest = {
        "generator": "tools/goal53/generate_apron_macro_texture.py",
        "pillow_version": PILLOW_VERSION,
        "generator_algorithm": "Seeded wrapped four-octave lattice noise with broad wrapped oil and rubber wear",
        "seed": SEED,
        "dimensions_px": [SIZE, SIZE],
        "physical_tile_size_m": WORLD_TILE_METERS,
        "noise_octave_grid_counts": list(octave_grids),
        "noise_octave_weights": list(octave_weights),
        "wear_patch_count": len(patches),
        "color_space": "linear grayscale modulation; existing Unreal material amplitude 1.1",
        "license": "Original project-authored texture; no third-party image or texture source",
        "sha256": hashlib.sha256(OUTPUT.read_bytes()).hexdigest().upper(),
    }
    (OUTPUT.parent / "provenance.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
