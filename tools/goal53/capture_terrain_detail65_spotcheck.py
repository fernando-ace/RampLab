"""Capture packaged overview/apron evidence for the 65% terrain-detail blend."""
from __future__ import annotations

import json
import os
import runpy
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "unreal/RampLabViewer/Intermediate/goal53-terrain-detail65-package/Windows/RampLabViewer.exe"
BUILD_SOURCE_COMMIT = "677ffaf"
LABEL = "goal53-terrain-detail65"
VIEWS = (("airport-overview", "Airport Overview", 8.0, False, 10.0),
         ("apron-operation", "Apron", 8.0, False, 10.0))


def main() -> None:
    if not PACKAGE.is_file():
        raise FileNotFoundError(PACKAGE)
    os.environ["RAMPLAB_CAPTURE_EXECUTABLE"] = str(PACKAGE)
    os.environ["RAMPLAB_CAPTURE_LABEL"] = LABEL
    capture_module = runpy.run_path(
        str(ROOT / "tools/goal53/capture_goal53_packaged_runtime.py"),
        run_name="goal53_capture_module",
    )
    results = [capture_module["capture"](view, BUILD_SOURCE_COMMIT) for view in VIEWS]
    record = {
        "source_commit": BUILD_SOURCE_COMMIT,
        "working_tree_build_note": "Viewer terrain blend changed to 0.65; package also includes previously recorded local camera/config state. Simulator and scenario sources are unchanged.",
        "runtime": "Packaged Win64 Development game",
        "package": str(PACKAGE.relative_to(ROOT)).replace("\\", "/"),
        "package_sha256": capture_module["sha"](PACKAGE),
        "build_log": "evidence/goal53/runtime/goal53-terrain-detail65-package.log",
        "material_change": {
            "asset": "/Game/RampLab/Materials/M_DemoAirportTerrainFieldsV3",
            "parameter": "FieldDetailStrength",
            "previous": 0.45,
            "current": 0.65,
            "texture_scale_unchanged": 0.00018,
        },
        "views": results,
    }
    output = ROOT / "evidence/goal53/runtime/goal53-terrain-detail65-capture-index.json"
    output.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
