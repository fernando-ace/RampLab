"""Create a deterministic, seamless neutral concrete albedo using only stdlib."""
from __future__ import annotations

import hashlib
import json
import math
import random
import struct
import zlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "tools/goal53/assets/pavement/original-ramp-lab-concrete/albedo.png"
SIZE = 1024
SEED = 53016


def periodic_noise_grid(cells: int, rng: random.Random) -> list[list[float]]:
    return [[rng.uniform(-1.0, 1.0) for _ in range(cells)] for _ in range(cells)]


def sample_periodic(grid: list[list[float]], x: float, y: float) -> float:
    n = len(grid)
    x0, y0 = math.floor(x), math.floor(y)
    fx, fy = x - x0, y - y0
    # Smooth interpolation avoids visible lattice edges while preserving a tile seam.
    fx = fx * fx * (3.0 - 2.0 * fx)
    fy = fy * fy * (3.0 - 2.0 * fy)
    a = grid[y0 % n][x0 % n] * (1.0 - fx) + grid[y0 % n][(x0 + 1) % n] * fx
    b = grid[(y0 + 1) % n][x0 % n] * (1.0 - fx) + grid[(y0 + 1) % n][(x0 + 1) % n] * fx
    return a * (1.0 - fy) + b * fy


def png_chunk(kind: bytes, data: bytes) -> bytes:
    payload = kind + data
    return struct.pack(">I", len(data)) + payload + struct.pack(">I", zlib.crc32(payload) & 0xFFFFFFFF)


def main() -> None:
    rng = random.Random(SEED)
    octaves = [(periodic_noise_grid(cells, rng), weight) for cells, weight in
               ((3, .34), (7, .25), (15, .18), (31, .12), (63, .075), (127, .045))]
    fine = periodic_noise_grid(SIZE, rng)
    rows = bytearray()
    for y in range(SIZE):
        rows.append(0)  # PNG filter: None
        for x in range(SIZE):
            nx, ny = x / SIZE, y / SIZE
            broad = sum(sample_periodic(grid, nx * len(grid), ny * len(grid)) * weight
                        for grid, weight in octaves)
            grain = sample_periodic(fine, x, y) * .035
            # Neutral, mildly warm gray concrete with restrained mottling and aggregate.
            value = max(0.0, min(1.0, .485 + broad * .095 + grain))
            base = round(value * 255)
            # Tiny neutral chroma offsets avoid a synthetic flat gray without directional streaks.
            rows.extend((max(0, min(255, base + 2)), base, max(0, min(255, base - 3)), 255))
    raw = bytes(rows)
    png = (b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 6, 0, 0, 0))
           + png_chunk(b"IDAT", zlib.compress(raw, 9)) + png_chunk(b"IEND", b""))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_bytes(png)
    provenance = {
        "asset": str(OUTPUT.relative_to(ROOT)).replace("\\", "/"),
        "generator": "tools/goal53/generate_concrete_albedo.py",
        "license": "Original RampLab project-owned procedural image; no third-party source pixels.",
        "method": "Seamless periodic multi-scale value noise with restrained fine aggregate; standard-library only.",
        "dimensions": [SIZE, SIZE],
        "seed": SEED,
        "bytes": len(png),
        "sha256": hashlib.sha256(png).hexdigest().upper(),
        "tileable": True,
        "directional_grain": False,
    }
    (OUTPUT.parent / "provenance.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(provenance, indent=2))


if __name__ == "__main__":
    main()
