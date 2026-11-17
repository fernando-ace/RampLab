"""Capture packaged GSE yard and airport overview after fence material repair."""

from __future__ import annotations

import json
import os
import runpy
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = Path(os.environ.get("RAMPLAB_GOAL53_CAPTURE_PACKAGE",
    str(ROOT / "unreal/RampLabViewer/Intermediate/goal53-fence-materials-package/Windows/RampLabViewer.exe")))
LABEL = os.environ.get("RAMPLAB_GOAL53_CAPTURE_LABEL", "goal53-fence-materials-spotcheck-20261117")
BASE_COMMIT = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()


def main() -> None:
    os.environ["RAMPLAB_CAPTURE_EXECUTABLE"] = str(PACKAGE)
    os.environ["RAMPLAB_CAPTURE_LABEL"] = LABEL
    capture = runpy.run_path(str(ROOT / "tools/goal53/capture_goal53_packaged_runtime.py"),
                             run_name="goal53_fence_materials_capture_module")
    views = []
    view_ids = [item for item in os.environ.get(
        "RAMPLAB_GOAL53_SPOTCHECK_VIEWS", "airport-overview,gse-focused").split(",") if item]
    for view_id in view_ids:
        view = next(item for item in capture["VIEWS"] if item[0] == view_id)
        views.append(capture["capture"](view, BASE_COMMIT))
    output = Path(os.environ.get("RAMPLAB_GOAL53_CAPTURE_INDEX",
        str(ROOT / "evidence/goal53/runtime/goal53-fence-materials-spotcheck-20261117.json")))
    output.write_text(json.dumps({"runtime": "Packaged Win64 Development game",
        "package": str(PACKAGE.relative_to(ROOT)).replace("\\", "/"),
        "views": views, "visual_review_required": True,
        "kauo_status": "DATA_BLOCKED", "zero_spend": True}, indent=2) + "\n",
        encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
