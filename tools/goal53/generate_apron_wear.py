"""Generate original, seamless concrete color with restrained wear and joints."""
import hashlib
import json
import math
from pathlib import Path
import random

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'tools/goal53/assets/pavement/apron-wear'
SIZE = 1024
TILE_METERS = 128
SEED = 530231


def main():
    rng = random.Random(SEED)
    field = [0.0] * (SIZE * SIZE)
    for frequency, strength in ((2, 3.5), (5, 2.5), (12, 1.8), (28, 1.0), (64, 0.7)):
        for _ in range(8):
            angle = rng.uniform(0, math.tau)
            fx, fy = round(frequency * math.cos(angle)), round(frequency * math.sin(angle))
            phase = rng.uniform(0, math.tau)
            xs = [math.cos(math.tau * fx * x / SIZE + phase) for x in range(SIZE)]
            ys = [math.sin(math.tau * fx * x / SIZE + phase) for x in range(SIZE)]
            yc = [math.cos(math.tau * fy * y / SIZE) for y in range(SIZE)]
            ysin = [math.sin(math.tau * fy * y / SIZE) for y in range(SIZE)]
            for y in range(SIZE):
                offset = y * SIZE
                for x in range(SIZE):
                    field[offset + x] += strength / 8 * (xs[x] * yc[y] - ys[x] * ysin[y])

    # Draw across wrapped copies so stains and occasional repaired joints meet
    # at tile edges. Most joints are faint or absent to avoid a checkerboard.
    wear = Image.new('L', (SIZE * 3, SIZE * 3), 128)
    draw = ImageDraw.Draw(wear)
    stains = [(rng.randrange(SIZE), rng.randrange(SIZE), rng.randrange(12, 55),
               rng.randrange(4, 16), rng.randrange(90, 116)) for _ in range(24)]
    for ox in (0, SIZE, SIZE * 2):
        for oy in (0, SIZE, SIZE * 2):
            for x, y, rx, ry, shade in stains:
                draw.ellipse((ox + x - rx, oy + y - ry, ox + x + rx, oy + y + ry), fill=shade)
    wear = wear.filter(ImageFilter.GaussianBlur(5)).crop((SIZE, SIZE, SIZE * 2, SIZE * 2))
    joints = Image.new('L', (SIZE, SIZE), 128)
    draw = ImageDraw.Draw(joints)
    step = SIZE // 16
    for row in range(16):
        for col in range(16):
            x, y = col * step, row * step
            if rng.random() < 0.38:
                draw.line((x, y, x + step - 1, y), fill=rng.randrange(110, 122), width=1)
            if rng.random() < 0.31:
                draw.line((x, y, x, y + step - 1), fill=rng.randrange(110, 122), width=1)
    wp, jp = wear.load(), joints.load()
    pixels = bytearray()
    for y in range(SIZE):
        for x in range(SIZE):
            value = round(124 + field[y * SIZE + x] + (wp[x, y] - 128) * 0.55
                          + (jp[x, y] - 128) * 0.55 + rng.uniform(-2.0, 2.0))
            value = max(0, min(255, value))
            pixels.extend((min(255, value + 2), value, max(0, value - 2)))
    OUT.mkdir(parents=True, exist_ok=True)
    output = OUT / 'apron_wear.png'
    Image.frombytes('RGB', (SIZE, SIZE), bytes(pixels)).save(output, optimize=True)
    manifest = {'generator': 'tools/goal53/generate_apron_wear.py', 'seed': SEED,
                'tile_meters': TILE_METERS, 'dimensions': [SIZE, SIZE], 'seamless': True,
                'license': 'Original RampLab project-owned procedural image',
                'sha256': hashlib.sha256(output.read_bytes()).hexdigest().upper()}
    (OUT / 'provenance.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
