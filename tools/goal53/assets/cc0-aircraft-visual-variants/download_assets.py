"""Download pinned CC0 aircraft GLBs without account or marketplace access."""

from __future__ import annotations

import hashlib
from pathlib import Path
from urllib.request import Request, urlopen


DESTINATION = Path(__file__).resolve().parent
ASSETS = {
    "twin-turboprop-commuter.glb": (
        "https://cdn.3dassets.dev/assets/32585/v1/model.glb",
        "065E4DAA34514EE75733210AF3EC2D76EE37D96862FA0FC4477A91463A958B5C",
    ),
    "regional-jet-airliner.glb": (
        "https://cdn.3dassets.dev/assets/32588/v1/model.glb",
        "B019187247DA4576ED516355025DBB4F385976662A3EF0EB2024D117DE7A6B90",
    ),
    "midsize-business-jet.glb": (
        "https://cdn.3dassets.dev/assets/32590/v1/model.glb",
        "C597F4642C0255FAEC15183F70AC0AF995E68066E8CEAA88FAA631B042968ABE",
    ),
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


for filename, (url, expected_hash) in ASSETS.items():
    destination = DESTINATION / filename
    if destination.exists():
        actual = sha256(destination.read_bytes())
        if actual != expected_hash:
            raise RuntimeError(f"Refusing to overwrite unexpected asset: {destination} ({actual})")
        print(f"GOAL53_CC0_AIRCRAFT_PRESENT {filename} sha256={actual}")
        continue
    request = Request(url, headers={"User-Agent": "RampLab-Goal53-Asset-Pipeline/1.0"})
    with urlopen(request, timeout=60) as response:
        content = response.read()
    actual = sha256(content)
    if actual != expected_hash:
        raise RuntimeError(f"Downloaded hash mismatch for {filename}: {actual}")
    destination.write_bytes(content)
    print(f"GOAL53_CC0_AIRCRAFT_DOWNLOADED {filename} bytes={len(content)} sha256={actual}")
