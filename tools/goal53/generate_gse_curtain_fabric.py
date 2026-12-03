"""Create deterministic, tileable coated-fabric detail maps for baggage curtains."""
from __future__ import annotations

import hashlib
import json
import math
import struct
import zlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "tools/goal53/assets/original-gse/pbr"
SIZE = 1024


def write_png(path: Path, pixels: bytes) -> None:
    def chunk(kind: bytes, payload: bytes) -> bytes:
        return (struct.pack(">I", len(payload)) + kind + payload
                + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF))

    rows = b"".join(b"\0" + pixels[y * SIZE * 4:(y + 1) * SIZE * 4] for y in range(SIZE))
    header = struct.pack(">2I5B", SIZE, SIZE, 8, 6, 0, 0, 0)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
    data += chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b"")
    path.write_bytes(data)


def generate() -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    albedo = bytearray(SIZE * SIZE * 4)
    normal = bytearray(SIZE * SIZE * 4)
    roughness = bytearray(SIZE * SIZE * 4)

    for y in range(SIZE):
        v = y / SIZE
        for x in range(SIZE):
            u = x / SIZE
            phase = 2.0 * math.pi
            # Broad PVC mottling. High-frequency albedo grain made a false
            # checker on the small folded end panels after Unreal UV projection.
            drift = math.sin(phase * (5.0 * u + 0.17 * math.sin(phase * 2.0 * v)))
            drift += 0.48 * math.sin(phase * (11.0 * u - 3.0 * v))
            drift += 0.22 * math.sin(phase * (23.0 * u + 7.0 * v))
            # Pressed-panel weld lines repeat at a practical curtain-bay interval.
            seam_distance = abs(((u * 5.0 + 0.5) % 1.0) - 0.5)
            seam = math.exp(-((seam_distance / 0.018) ** 2))
            shade = 238.0 + drift * 9.0 - seam * 46.0
            value = max(0, min(255, round(shade)))

            # Normalize the relief into useful normal-map amplitude. The underlying
            # curtain mesh already carries the same broad folds in actual geometry.
            nx = 0.20 * math.sin(phase * (5.0 * u + 0.17 * math.sin(phase * 2.0 * v)))
            ny = 0.035 * math.sin(phase * (2.0 * v + 0.04 * math.sin(phase * 5.0 * u)))
            nx += seam * (1.0 - seam_distance / 0.018) * 0.12
            nz = 1.0
            length = math.sqrt(nx * nx + ny * ny + nz * nz)
            i = (y * SIZE + x) * 4
            albedo[i:i + 4] = bytes((value, value, value, 255))
            normal[i:i + 4] = bytes((round((nx / length * 0.5 + 0.5) * 255),
                                      round((ny / length * 0.5 + 0.5) * 255),
                                      round((nz / length * 0.5 + 0.5) * 255), 255))
            rough = max(0, min(255, round(204.0 + drift * 12.0 + seam * 24.0)))
            roughness[i:i + 4] = bytes((rough, rough, rough, 255))

    records = []
    for name, pixels in (("T_GSE_CurtainAlbedo", albedo),
                         ("T_GSE_CurtainNormal", normal),
                         ("T_GSE_CurtainRoughness", roughness)):
        path = OUT / f"{name}.png"
        write_png(path, bytes(pixels))
        records.append({"file": path.name, "bytes": path.stat().st_size,
                        "sha256": hashlib.sha256(path.read_bytes()).hexdigest().upper()})

    result = {
        "generator": "tools/goal53/generate_gse_curtain_fabric.py",
        "rights": "Original deterministic project-authored maps; no source imagery or third-party texture data.",
        "material": "Coated baggage-curtain PVC: broad mottling, pressed-bay weld seams, directional fabric relief and distinct roughness.",
        "resolution": f"{SIZE}x{SIZE}",
        "tileable": True,
        "periodic_frequency_rule": "All procedural harmonics use integer tile frequencies.",
        "maps": records,
    }
    (OUT / "curtain-fabric-provenance.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    generate()
