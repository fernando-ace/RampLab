"""Extract embedded GLB image payloads for deterministic offline transcoding."""

import json
import struct
from pathlib import Path


def extract(source: Path, output_dir: Path) -> list[Path]:
    data = source.read_bytes()
    if data[:4] != b"glTF":
        raise ValueError(f"Not a binary glTF: {source}")
    json_length, json_kind = struct.unpack_from("<II", data, 12)
    if json_kind != 0x4E4F534A:
        raise ValueError("First GLB chunk must be JSON")
    document = json.loads(data[20 : 20 + json_length].decode("utf-8").rstrip(" \t\r\n\0"))
    binary_offset = 20 + json_length
    binary_length, binary_kind = struct.unpack_from("<II", data, binary_offset)
    if binary_kind != 0x004E4942:
        raise ValueError("Second GLB chunk must be BIN")
    binary = data[binary_offset + 8 : binary_offset + 8 + binary_length]
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for index, image in enumerate(document.get("images", [])):
        view = document["bufferViews"][image["bufferView"]]
        start = view.get("byteOffset", 0)
        end = start + view["byteLength"]
        suffix = {"image/ktx2": ".ktx2", "image/png": ".png", "image/jpeg": ".jpg"}.get(image["mimeType"])
        if not suffix:
            raise ValueError(f"Unsupported image MIME type: {image['mimeType']}")
        path = output_dir / f"{image.get('name', f'texture-{index}')}{suffix}"
        path.write_bytes(binary[start:end])
        paths.append(path)
    return paths


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("glb", type=Path)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    for path in extract(args.glb, args.output_dir):
        print(path)
