"""Create a restrained, unbranded A320 texture from the attributed AMVLab atlas."""
from pathlib import Path
import hashlib
import json
import math

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
DIRECTORY = ROOT / "tools/goal53/assets/amvlab-aircraft-models/liveries"
SOURCE = DIRECTORY / "T_AmvlabA320Livery_Slate.png"
OUTPUT = DIRECTORY / "T_AmvlabA320Livery_Pearl.png"


def is_blue_paint(rgb):
    r, g, b = rgb
    return 65 < r < 190 and g > 80 and b > 115 and b - r > 25 and b - g > 12


def is_white_paint(rgb):
    return min(rgb) > 232 and max(rgb) - min(rgb) < 18


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    source = Image.open(SOURCE).convert("RGB")
    if source.size != (1024, 1024):
        raise ValueError("The source atlas layout must be 1024 by 1024")
    result = source.copy()
    pixels = result.load()
    original = source.load()
    mask = Image.new("L", source.size)
    mask_pixels = mask.load()
    # The two fuselage sides occupy separate bands in the source UV atlas.
    # Protect cockpit glazing, windows, wings, engines and the tail.
    bands = ((210, 425, 298), (585, 805, 675))
    for top, bottom, window_y in bands:
        for x in range(12, 986):
            # Follow a smooth waterline. The first white pixel varies around
            # window and door cutouts, so it is unsuitable as a stripe guide.
            boundary = round(window_y
                + 18 * max(0, (150 - x) / 130) ** 2
                - 33 * max(0, (x - 780) / 190) ** 1.4)
            for y in range(top, bottom):
                rgb = original[x, y]
                blue = is_blue_paint(rgb)
                white = is_white_paint(rgb)
                if not (blue or white):
                    continue
                mask_pixels[x, y] = 255
                if blue:
                    # Slightly cool pearl enamel. Keep the tail's dark paint.
                    value = round(228 + 4 * math.cos((y - top) / 75 * math.pi))
                    pixels[x, y] = (value - 2, value, min(255, value + 1))
                else:
                    # A soft belly tone retains the source's surface markings.
                    t = max(0.0, min(1.0, (y - window_y - 18) / 105))
                    value = round(237 - 17 * t * t)
                    pixels[x, y] = (value, value + 1, value + 2)
            if boundary is not None and 115 <= x <= 950:
                # Run the narrow stripe just below the glazing, following the
                # source's nose and tail transition. Preserve dark door details.
                for y in range(boundary + 3, min(boundary + 7, bottom)):
                    if is_white_paint(original[x, y]) or is_blue_paint(original[x, y]):
                        pixels[x, y] = (36, 61, 79)
                y = boundary + 8
                if y < bottom and is_white_paint(original[x, y]):
                    pixels[x, y] = (153, 116, 64)

    # Carry the fuselage colors onto the two UV islands for the tail fin.
    # Restrict the sweep to the original navy paint to preserve island edges.
    for top, bottom in ((0, 220), (400, 585)):
        for x in range(720, 990):
            for y in range(top, bottom):
                r, g, b = original[x, y]
                if not (r < 80 and 25 < g < 90 and b > g + 12):
                    continue
                local_y = y - top
                sweep = 172.0 - 0.72 * (x - 760) + 0.0008 * (x - 850) ** 2
                distance = local_y - sweep
                if -8 <= distance <= 4:
                    pixels[x, y] = (117, 156, 171)
                elif 8 <= distance <= 10:
                    pixels[x, y] = (183, 142, 78)

    scale = 2
    result = result.resize((2048, 2048), Image.Resampling.LANCZOS)
    detail = Image.new("RGBA", result.size)
    draw = ImageDraw.Draw(detail)
    def line(points, color, width=1):
        draw.line([(round(x * scale), round(y * scale)) for x, y in points],
                  fill=color, width=width)

    # Fine panel joints and access panels on the fuselage paint only.
    for top, bottom, window_y in bands:
        for x in (185, 242, 304, 369, 435, 502, 568, 635, 700, 755, 814, 873):
            line(((x, top + 12), (x + 2, window_y - 9)), (73, 87, 94, 35))
            line(((x + 2, window_y + 13), (x + 4, bottom - 10)), (73, 87, 94, 42))
        for y in (window_y - 29, window_y + 31, window_y + 68):
            line(((165, y), (895, y)), (83, 96, 103, 28))
        for x in (274, 616):
            y = window_y + 32
            draw.rounded_rectangle((x * scale, y * scale, (x + 34) * scale,
                                    (y + 17) * scale), radius=3,
                                   outline=(79, 94, 101, 60), width=1)
    mask = mask.resize(result.size, Image.Resampling.NEAREST)
    detail.putalpha(Image.composite(detail.getchannel("A"), Image.new("L", result.size), mask))
    result = Image.alpha_composite(result.convert("RGBA"), detail).convert("RGB")
    result.save(OUTPUT, optimize=True)
    manifest = {
        "source": SOURCE.relative_to(ROOT).as_posix(),
        "source_sha256": digest(SOURCE),
        "upstream": "A320_nologo by amvlab, CC BY 4.0",
        "source_url": "https://github.com/amvlab/aircraft-models",
        "license_url": "https://creativecommons.org/licenses/by/4.0/",
        "changes": "Pearl enamel, narrow blue and gold cheatline, tail sweep, subtle panel joints and access panels; 2048px resampling.",
        "generator": Path(__file__).resolve().relative_to(ROOT).as_posix(),
        "output": OUTPUT.relative_to(ROOT).as_posix(),
        "output_sha256": digest(OUTPUT),
    }
    OUTPUT.with_suffix(".provenance.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
