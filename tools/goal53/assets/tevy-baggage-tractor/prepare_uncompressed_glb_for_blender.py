"""Decode a Meshopt GLB and BasisU textures into a Blender-compatible GLB.

The source is never modified. Run gltf-transform dequantize first so this script
receives uncompressed geometry without KHR_mesh_quantization. The official
Basis Universal transcoder expands the highest-resolution KTX2 mip to PNG.
"""

import json
import shutil
import subprocess
import struct
import tempfile
from pathlib import Path


def prepare(source: Path, output: Path, basisu: Path) -> None:
    data = source.read_bytes()
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF" or version != 2 or length != len(data):
        raise ValueError(f"Invalid GLB header: {source}")
    json_length, chunk_type = struct.unpack_from("<II", data, 12)
    if chunk_type != 0x4E4F534A:
        raise ValueError("First GLB chunk must be JSON")
    document = json.loads(data[20 : 20 + json_length].decode("utf-8").rstrip(" \t\r\n\0"))
    if any("EXT_meshopt_compression" in view.get("extensions", {}) for view in document.get("bufferViews", [])):
        raise ValueError("Run gltf-transform dequantize first; meshopt geometry remains compressed")

    binary_offset = 20 + json_length
    binary_length, binary_kind = struct.unpack_from("<II", data, binary_offset)
    if binary_kind != 0x004E4942:
        raise ValueError("Second GLB chunk must be BIN")
    binary = bytearray(data[binary_offset + 8 : binary_offset + 8 + binary_length])

    images = document.get("images", [])
    for image in images:
        if image.get("mimeType") != "image/ktx2":
            raise ValueError(f"Expected KTX2 source texture, got {image.get('mimeType')}")
        view = document["bufferViews"][image["bufferView"]]
        start = view.get("byteOffset", 0)
        end = start + view["byteLength"]
        with tempfile.TemporaryDirectory(prefix="goal53-basis-") as temp_name:
            temp_dir = Path(temp_name)
            ktx_path = temp_dir / f"{image.get('name', 'texture')}.ktx2"
            ktx_path.write_bytes(binary[start:end])
            subprocess.run(
                [str(basisu), "-unpack", "-no_ktx", "-etc1_only", "-file", str(ktx_path)],
                cwd=temp_dir,
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.STDOUT,
            )
            png_path = next(
                (candidate for candidate in temp_dir.glob("*.png") if "_0_0_0000" in candidate.name),
                None,
            )
            if png_path is None:
                raise RuntimeError(f"BasisU did not emit a base mip PNG for {image.get('name')}")
            png_bytes = png_path.read_bytes()
        while len(binary) % 4:
            binary.append(0)
        png_offset = len(binary)
        binary.extend(png_bytes)
        view["byteOffset"] = png_offset
        view["byteLength"] = len(png_bytes)
        image["mimeType"] = "image/png"

    for texture in document.get("textures", []):
        source_index = texture.get("extensions", {}).get("KHR_texture_basisu", {}).get("source")
        if source_index is not None:
            texture["source"] = source_index
        texture.pop("extensions", None)
    for key in ("KHR_texture_basisu", "EXT_meshopt_compression", "KHR_mesh_quantization"):
        document["extensionsUsed"] = [e for e in document.get("extensionsUsed", []) if e != key]
        document["extensionsRequired"] = [e for e in document.get("extensionsRequired", []) if e != key]
    document.pop("extensionsUsed", None) if not document.get("extensionsUsed") else None
    document.pop("extensionsRequired", None) if not document.get("extensionsRequired") else None

    payload = bytearray(struct.pack("<4sII", b"glTF", 2, 0))
    document["buffers"][0]["byteLength"] = len(binary)
    json_chunk = json.dumps(document, separators=(",", ":")).encode("utf-8")
    json_chunk += b" " * ((4 - len(json_chunk) % 4) % 4)
    for chunk_kind, chunk_data in ((0x4E4F534A, json_chunk), (0x004E4942, bytes(binary))):
        payload.extend(struct.pack("<II", len(chunk_data), chunk_kind))
        payload.extend(chunk_data)
    struct.pack_into("<I", payload, 8, len(payload))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(payload)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("basisu", type=Path)
    args = parser.parse_args()
    prepare(args.source, args.output, args.basisu.resolve())
    print(f"Prepared Blender-compatible geometry GLB: {args.output}")
