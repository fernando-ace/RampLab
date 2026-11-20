"""Generate a deterministic, tileable airport-scale concrete variation map."""
from __future__ import annotations

import hashlib
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter, __version__ as PILLOW_VERSION

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "tools/goal53/assets/pavement/apron_macro/apron_macro_variation.png"
SIZE = 1024
SEED = 530117
WORLD_TILE_METERS = 2048


def periodic_fourier_noise(seed: int, grids: tuple[int, ...],
                           weights: tuple[float, ...]) -> Image.Image:
    """Build seamless multi-scale noise from oriented periodic sine waves."""
    rng = random.Random(seed)
    values = [0.0] * (SIZE * SIZE)
    waves_per_octave = 8
    for grid, octave_weight in zip(grids, weights):
        for _ in range(waves_per_octave):
            angle = rng.uniform(0.0, math.tau)
            fx = round(grid * math.cos(angle))
            fy = round(grid * math.sin(angle))
            phase = rng.uniform(0.0, math.tau)
            x_phase = [math.tau * fx * x / SIZE + phase for x in range(SIZE)]
            x_sin = [math.sin(value) for value in x_phase]
            x_cos = [math.cos(value) for value in x_phase]
            y_phase = [math.tau * fy * y / SIZE for y in range(SIZE)]
            y_sin = [math.sin(value) for value in y_phase]
            y_cos = [math.cos(value) for value in y_phase]
            amplitude = octave_weight / waves_per_octave
            for y in range(SIZE):
                row = y * SIZE
                sin_y = y_sin[y]
                cos_y = y_cos[y]
                for x in range(SIZE):
                    values[row + x] += amplitude * (
                        x_sin[x] * cos_y + x_cos[x] * sin_y)

    # The weighted wave sum is bounded to [-1, 1]. Keep the modulation
    # restrained so macro wear enriches the material without reading as cells.
    pixels = [max(0, min(255, round(127.5 + value * 127.5 * 0.34)))
              for value in values]
    texture = Image.new("L", (SIZE, SIZE))
    texture.putdata(pixels)
    return texture


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    # Keep every octave broad enough to read as airport-scale tonal drift in
    # the fixed apron views. The former lattice noise made its interpolation
    # cells visible as a tiled pattern after world-projection/minification.
    # These periodic Fourier octaves cover about 1,024 m, 683 m, 341 m, and 171 m.
    octave_grids = (2, 3, 6, 12)
    octave_weights = (0.25, 0.35, 0.25, 0.15)
    texture = periodic_fourier_noise(SEED, octave_grids, octave_weights)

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
    texture = texture.filter(ImageFilter.GaussianBlur(1.0))
    texture.save(OUTPUT, optimize=True)

    manifest = {
        "generator": "tools/goal53/generate_apron_macro_texture.py",
        "pillow_version": PILLOW_VERSION,
        "generator_algorithm": "Seeded 32-wave periodic Fourier noise across four airport-scale wavelengths with broad wrapped oil and rubber wear; minimum noise feature about 171 m",
        "seed": SEED,
        "dimensions_px": [SIZE, SIZE],
        "physical_tile_size_m": WORLD_TILE_METERS,
        "noise_octave_grid_counts": list(octave_grids),
        "noise_octave_weights": list(octave_weights),
        "fourier_components_per_octave": 8,
        "macro_modulation_scale": 0.34,
        "gaussian_blur_radius_px": 1.0,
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
