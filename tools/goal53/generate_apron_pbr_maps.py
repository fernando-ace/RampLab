"""Generate seamless project-owned concrete normal and roughness maps."""
from __future__ import annotations
import hashlib
import json
import math
import random
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "tools/goal53/assets/pavement/original-ramp-lab-concrete"
SIZE = 1024

def png(kind: bytes, width: int, height: int, channels: int, pixels: bytes) -> bytes:
    color_type = {1: 0, 3: 2}[channels]
    rows = bytearray()
    stride = width * channels
    for y in range(height):
        rows.append(0)
        rows.extend(pixels[y * stride:(y + 1) * stride])
    def chunk(name: bytes, data: bytes) -> bytes:
        body = name + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xffffffff)
    header = struct.pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(bytes(rows), 9)) + chunk(b"IEND", b"")

def noise_fields(seed: int):
    rng = random.Random(seed)
    octaves = [(cells, [[rng.uniform(-1.0, 1.0) for _ in range(cells)] for _ in range(cells)], weight)
               for cells, weight in ((4, .30), (9, .23), (19, .19), (39, .15), (79, .09), (157, .04))]
    fine = [[rng.uniform(-1.0, 1.0) for _ in range(SIZE)] for _ in range(SIZE)]
    def sample(grid, x, y):
        n = len(grid)
        ix, iy = math.floor(x), math.floor(y)
        fx, fy = x - ix, y - iy
        fx, fy = fx * fx * (3.0 - 2.0 * fx), fy * fy * (3.0 - 2.0 * fy)
        a = grid[iy % n][ix % n] * (1 - fx) + grid[iy % n][(ix + 1) % n] * fx
        b = grid[(iy + 1) % n][ix % n] * (1 - fx) + grid[(iy + 1) % n][(ix + 1) % n] * fx
        return a * (1 - fy) + b * fy
    def field(x, y):
        u, v = (x % SIZE) / SIZE, (y % SIZE) / SIZE
        value = sum(sample(grid, u * cells, v * cells) * weight for cells, grid, weight in octaves)
        value += sample(fine, x % SIZE, y % SIZE) * .06
        return value
    return field

def save(name: str, data: bytes, channels: int, license_text: str, method: str):
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = png(b"", SIZE, SIZE, channels, data)
    path.write_bytes(encoded)
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(encoded),
            "sha256": hashlib.sha256(encoded).hexdigest().upper(), "license": license_text,
            "method": method, "dimensions": [SIZE, SIZE], "tileable": True}

def main():
    height = noise_fields(53017)
    normal = bytearray()
    roughness = bytearray()
    for y in range(SIZE):
        for x in range(SIZE):
            dx = (height(x + 1, y) - height(x - 1, y)) * 2.0
            dy = (height(x, y + 1) - height(x, y - 1)) * 2.0
            nx, ny, nz = -dx, -dy, 1.0
            length = math.sqrt(nx * nx + ny * ny + nz * nz)
            normal.extend((round((nx / length * .5 + .5) * 255),
                           round((ny / length * .5 + .5) * 255),
                           round((nz / length * .5 + .5) * 255)))
            value = .79 + height(x + SIZE * .23, y + SIZE * .41) * .11
            roughness.append(round(max(0.58, min(0.94, value)) * 255))
    rights = "Original RampLab project-owned procedural texture; no third-party source pixels."
    records = [
        save("normal.png", bytes(normal), 3, rights,
             "Seamless tangent-style normal derived from multi-scale periodic concrete-height noise; restrained aggregate relief."),
        save("roughness.png", bytes(roughness), 1, rights,
             "Seamless multi-scale periodic roughness variation around matte cast concrete."),
    ]
    provenance_path = OUT / "pbr-provenance.json"
    provenance_path.write_text(json.dumps({"asset_set": "original RampLab apron concrete PBR", "generator": "tools/goal53/generate_apron_pbr_maps.py", "seed": 53017, "maps": records}, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"maps": records, "provenance": provenance_path.relative_to(ROOT).as_posix()}, indent=2))

if __name__ == "__main__":
    main()
