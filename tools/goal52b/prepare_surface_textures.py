"""Prepare original generated airport albedo textures as deterministic seamless tiles."""

from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SOURCES = {
    "T_AirportConcrete": ROOT / "tools/goal52b/assets/T_AirportConcrete_G52B_v1.png",
    "T_AirportAsphalt": ROOT / "tools/goal52b/assets/T_AirportAsphalt_G52B_v1.png",
}
DESTINATION = ROOT / "unreal/RampLabViewer/Content/RampLab/Textures"


def match_periodic_edges(image: Image.Image, feather: int = 40) -> Image.Image:
    """Blend opposite borders toward a shared average, fading back to source."""
    image = image.convert("RGB")
    width, height = image.size
    feather = max(2, min(feather, width // 8, height // 8))
    pixels = image.load()

    for x in range(feather):
        amount = 1.0 - x / feather
        opposite = width - 1 - x
        for y in range(height):
            left = pixels[x, y]
            right = pixels[opposite, y]
            average = tuple((left[channel] + right[channel]) // 2 for channel in range(3))
            pixels[x, y] = tuple(round(left[channel] * (1 - amount) + average[channel] * amount)
                                  for channel in range(3))
            pixels[opposite, y] = tuple(round(right[channel] * (1 - amount) + average[channel] * amount)
                                        for channel in range(3))

    for y in range(feather):
        amount = 1.0 - y / feather
        opposite = height - 1 - y
        for x in range(width):
            top = pixels[x, y]
            bottom = pixels[x, opposite]
            average = tuple((top[channel] + bottom[channel]) // 2 for channel in range(3))
            pixels[x, y] = tuple(round(top[channel] * (1 - amount) + average[channel] * amount)
                                  for channel in range(3))
            pixels[x, opposite] = tuple(round(bottom[channel] * (1 - amount) + average[channel] * amount)
                                        for channel in range(3))
    return image


def main() -> None:
    DESTINATION.mkdir(parents=True, exist_ok=True)
    for name, source in SOURCES.items():
        if not source.is_file():
            raise FileNotFoundError(source)
        image = match_periodic_edges(Image.open(source))
        output = DESTINATION / f"{name}.png"
        image.save(output, format="PNG", optimize=True)
        print(f"GOAL52B_TILE_READY name={name} size={image.width}x{image.height} source={source} output={output}")


if __name__ == "__main__":
    main()
