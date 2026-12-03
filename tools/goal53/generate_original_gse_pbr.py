"""Generate seamless project-owned PBR micro-surface maps for original GSE."""
from __future__ import annotations

import hashlib
import json
import math
import random
import struct
import zlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "tools/goal53/assets/original-gse/pbr"
SIZE = 1024


def write_png(path: Path, width: int, height: int, pixels: bytes) -> None:
    def chunk(kind: bytes, payload: bytes) -> bytes:
        return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)

    rows = b"".join(b"\0" + pixels[y * width * 4:(y + 1) * width * 4] for y in range(height))
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", width, height, 8, 6, 0, 0, 0))
    data += chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b"")
    path.write_bytes(data)


def generate() -> dict:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(5301)
    albedo = bytearray(SIZE * SIZE * 4)
    roughness = bytearray(SIZE * SIZE * 4)
    normal = bytearray(SIZE * SIZE * 4)

    # Integer spatial frequencies make the detail tile seamless at its edges.
    for y in range(SIZE):
        v = y / SIZE
        for x in range(SIZE):
            u = x / SIZE
            phase = 2.0 * math.pi
            orange_peel = (math.sin(phase * (17 * u + 11 * v))
                           + math.sin(phase * (31 * u - 23 * v)) * 0.55
                           + math.sin(phase * (73 * u + 47 * v)) * 0.20)
            weave = math.sin(phase * 47 * u) * math.sin(phase * 53 * v)
            fine = rng.uniform(-1.0, 1.0)
            index = (y * SIZE + x) * 4
            value = max(0, min(255, round(246 + orange_peel * 1.7 + fine * 1.4)))
            albedo[index:index + 4] = bytes((value, value, value, 255))

            rough = max(0, min(255, round(219 + orange_peel * 5.0 + fine * 5.0)))
            roughness[index:index + 4] = bytes((rough, rough, rough, 255))

            dx = (math.cos(phase * (17 * u + 11 * v)) * 17
                  + math.cos(phase * (31 * u - 23 * v)) * 31 * 0.55
                  + math.cos(phase * (73 * u + 47 * v)) * 73 * 0.20) * 2.0 * math.pi * 0.0009
            dy = (math.cos(phase * (17 * u + 11 * v)) * 11
                  - math.cos(phase * (31 * u - 23 * v)) * 23 * 0.55
                  + math.cos(phase * (73 * u + 47 * v)) * 47 * 0.20) * 2.0 * math.pi * 0.0009
            dx += math.cos(phase * 47 * u) * math.sin(phase * 53 * v) * 47 * 2.0 * math.pi * 0.00045
            dy += math.sin(phase * 47 * u) * math.cos(phase * 53 * v) * 53 * 2.0 * math.pi * 0.00045
            # Keep the generated relief beneath a degree of normal tilt so
            # small painted and textile parts retain a manufactured finish.
            nx, ny, nz = -dx * 0.18, -dy * 0.18, 1.0
            length = math.sqrt(nx * nx + ny * ny + nz * nz)
            normal[index:index + 4] = bytes((
                round((nx / length * 0.5 + 0.5) * 255),
                round((ny / length * 0.5 + 0.5) * 255),
                round((nz / length * 0.5 + 0.5) * 255), 255))

    records = []
    for name, pixels in (("T_GSE_MicroAlbedo", albedo),
                         ("T_GSE_MicroNormal", normal),
                         ("T_GSE_MicroRoughness", roughness)):
        path = OUTPUT / f"{name}.png"
        write_png(path, SIZE, SIZE, bytes(pixels))
        records.append({"name": name, "path": str(path.relative_to(ROOT)).replace("\\", "/"),
                        "bytes": path.stat().st_size,
                        "sha256": hashlib.sha256(path.read_bytes()).hexdigest().upper()})
    manifest = {
        "generator": "tools/goal53/generate_original_gse_pbr.py",
        "rights": "Original deterministic procedural texture maps created for RampLab; no source imagery or third-party texture data.",
        "resolution": f"{SIZE}x{SIZE}",
        "tileable": True,
        "map_intent": {"albedo": "near-neutral micro-variation multiplied by each authored component color",
                       "normal": "subtle orange-peel and woven micro-relief",
                       "roughness": "subtle neutral variation multiplied by authored component roughness"},
        "maps": records,
    }
    (OUTPUT / "provenance.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return manifest


if __name__ == "__main__":
    generate()
