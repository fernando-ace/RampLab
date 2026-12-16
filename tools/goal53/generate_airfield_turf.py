"""Generate a seamless, original airfield field-color map at landscape scale."""
import hashlib
import json
import math
from pathlib import Path
import random

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'tools/goal53/assets/pavement/airfield-turf'
SIZE = 1024
TILE_METERS = 960
SEED = 530238


def periodic_field(width, height, rng):
    """Upsample a repeated noise lattice and crop its center tile."""
    small = Image.new('L', (width, height))
    small.putdata([rng.randrange(45, 211) for _ in range(width * height)])
    tiled = Image.new('L', (width * 3, height * 3))
    for x in range(3):
        for y in range(3):
            tiled.paste(small, (x * width, y * height))
    enlarged = tiled.resize((SIZE * 3, SIZE * 3), Image.Resampling.BICUBIC)
    return enlarged.crop((SIZE, SIZE, SIZE * 2, SIZE * 2))


def main():
    rng = random.Random(SEED)
    broad = periodic_field(8, 10, rng).load()
    patches = periodic_field(42, 37, rng).load()
    warp = periodic_field(7, 9, rng).load()
    pixels = bytearray()
    for y in range(SIZE):
        for x in range(SIZE):
            # Mowing passes follow the field with gentle deviations. An integer
            # number of passes makes the color map seamless at its edges.
            stripe = math.sin(math.tau * (60 * y / SIZE + (warp[x, y] - 128) / 180))
            wet = (broad[x, y] - 128) / 83
            local = (patches[x, y] - 128) / 83
            grain = rng.uniform(-1.5, 1.5)
            color = (88 + 12 * wet + 5 * local + 4 * stripe + grain,
                     103 + 9 * wet + 4 * local + 4 * stripe + grain,
                     58 + 7 * wet + 3 * local + 2 * stripe + grain)
            pixels.extend(max(0, min(255, round(value))) for value in color)
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / 'airfield_turf.png'
    Image.frombytes('RGB', (SIZE, SIZE), bytes(pixels)).save(target, optimize=True)
    manifest = {'generator': 'tools/goal53/generate_airfield_turf.py', 'seed': SEED,
                'tile_meters': TILE_METERS, 'dimensions': [SIZE, SIZE], 'seamless': True,
                'license': 'Original RampLab project-owned procedural image',
                'sha256': hashlib.sha256(target.read_bytes()).hexdigest().upper()}
    (OUT / 'provenance.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
