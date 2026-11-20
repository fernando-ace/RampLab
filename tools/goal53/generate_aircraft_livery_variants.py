"""Generate unbranded A320 livery variants from the attributed source texture."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "Intermediate/goal53-static-fbx/amvlab-a320-textures/UV_1KLM_random01_no_logo.png"
OUTPUT = ROOT / "tools/goal53/assets/amvlab-aircraft-models/liveries"
MANIFEST = OUTPUT / "provenance.json"
LICENSE = "CC BY 4.0; derived texture adaptation of A320_nologo by amvlab"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def recolor(
    source: Image.Image,
    bright_hue: int,
    dark_hue: int,
    saturation_scale: float,
    value_scale: float,
) -> Image.Image:
    rgba = source.convert("RGBA")
    hsv = rgba.convert("RGB").convert("HSV")
    pixels = hsv.load()
    alpha = rgba.getchannel("A")
    for y in range(hsv.height):
        for x in range(hsv.width):
            hue, saturation, value = pixels[x, y]
            # Recolor only the source's saturated cyan/navy paint. This keeps
            # white surfaces, windows, metallic panels, shading and alpha.
            if 105 <= hue <= 180 and saturation >= 72 and value >= 24:
                pixels[x, y] = (
                    bright_hue if value >= 105 else dark_hue,
                    round(saturation * saturation_scale),
                    round(value * value_scale),
                )
    result = hsv.convert("RGB").convert("RGBA")
    result.putalpha(alpha)
    return result


def main() -> None:
    if not SOURCE.is_file():
        raise FileNotFoundError(
            f"{SOURCE} is missing; run convert_amvlab_a320_with_cc0_gear.py first"
        )
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with Image.open(SOURCE) as image:
        source = image.copy()

    variants = [
        ("amber", "T_AmvlabA320Livery_Amber.png", 14, 250, 0.66, 0.88, "copper amber with deep oxblood"),
        ("forest", "T_AmvlabA320Livery_Forest.png", 78, 108, 0.48, 0.78, "muted sage with deep spruce"),
        ("slate", "T_AmvlabA320Livery_Slate.png", 156, 162, 0.42, 0.76, "restrained slate blue with midnight navy"),
    ]
    output_records = []
    for key, filename, bright_hue, dark_hue, saturation_scale, value_scale, palette in variants:
        destination = OUTPUT / filename
        recolor(source, bright_hue, dark_hue, saturation_scale, value_scale).save(destination, optimize=True)
        output_records.append({
            "variant": key,
            "path": destination.relative_to(ROOT).as_posix(),
            "sha256": sha256(destination),
            "palette": palette,
        })

    manifest = {
        "source": {
            "path": SOURCE.relative_to(ROOT).as_posix(),
            "sha256": sha256(SOURCE),
            "upstream_model": "tools/goal53/assets/amvlab-aircraft-models/A320_nologo.glb",
            "license": LICENSE,
            "attribution": "A320_nologo by amvlab, CC BY 4.0; changes made.",
        },
        "generator": "tools/goal53/generate_aircraft_livery_variants.py",
        "method": (
            "Preserve alpha and unsaturated pixels; re-hue only saturated cyan/navy "
            "paint, scaling saturation and value to the recorded restrained palette."
        ),
        "variants": output_records,
        "unreal_assets": [],
    }
    for asset in (
        "T_AmvlabA320Livery_Amber.uasset",
        "M_AmvlabA320Livery_Amber.uasset",
        "T_AmvlabA320Livery_Forest.uasset",
        "M_AmvlabA320Livery_Forest.uasset",
        "T_AmvlabA320Livery_Slate.uasset",
        "M_AmvlabA320Livery_Slate.uasset",
    ):
        asset_path = ROOT / "unreal/RampLabViewer/Content/Goal53/Aircraft" / asset
        manifest["unreal_assets"].append({
            "path": asset_path.relative_to(ROOT).as_posix(),
            "sha256": sha256(asset_path) if asset_path.is_file() else None,
        })
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
