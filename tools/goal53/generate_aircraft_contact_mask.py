"""Generate an original soft tire-contact mask for the synthetic A320."""
import math
from pathlib import Path
import struct
import zlib

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "tools/goal53/assets/aircraft-contact/tire_contact.png"


def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)


def main():
    size = 128
    rows = bytearray()
    for y in range(size):
        rows.append(0)
        for x in range(size):
            radius = math.hypot((x + 0.5) / size * 2 - 1, (y + 0.5) / size * 2 - 1)
            t = max(0.0, 1.0 - radius * radius)
            alpha = round(255 * 0.52 * t * t * t)
            rows.extend((14, 18, 22, alpha))
    data = b"\x89PNG\r\n\x1a\n"
    data += chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
    data += chunk(b"IDAT", zlib.compress(bytes(rows), 9)) + chunk(b"IEND", b"")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_bytes(data)


if __name__ == "__main__":
    main()
