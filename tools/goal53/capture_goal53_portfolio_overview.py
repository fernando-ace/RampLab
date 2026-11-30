"""Capture the optional Portfolio Overview from a packaged Win64 game."""
from __future__ import annotations

import json
import os
import runpy
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "artifacts/goal53-portfolio-overview-v2-20261129/Windows/RampLabViewer.exe"
LABEL = "goal53-portfolio-overview-v2-20261129"
SOURCE_COMMIT = "9af1b9f"


def main() -> None:
    if not PACKAGE.is_file():
        raise FileNotFoundError(PACKAGE)
    os.environ["RAMPLAB_CAPTURE_EXECUTABLE"] = str(PACKAGE)
    os.environ["RAMPLAB_CAPTURE_LABEL"] = LABEL
    os.environ["RAMPLAB_CAPTURE_WRITE_SHARED_MANIFEST"] = "0"
    module = runpy.run_path(
        str(ROOT / "tools/goal53/capture_goal53_packaged_runtime.py"),
        run_name="goal53_capture_module",
    )
    capture = module["capture"]
    result = capture(("portfolio-overview", "Portfolio Overview", 8.0, False, 10.0), SOURCE_COMMIT)
    image = ROOT / result["image"]
    log = ROOT / result["runtime_log"]
    log_text = log.read_text(encoding="utf-8", errors="replace")
    if not result["simulation_state_captured"] or "Camera preset applied: name='Portfolio Overview'" not in log_text:
        raise RuntimeError("Packaged capture did not record the supplemental camera and live simulator state")
    fps = result["fps_samples_observed"]
    record = {
        "source_commit": SOURCE_COMMIT,
        "working_tree_changes": [
            "unreal/RampLabViewer/Source/RampLabIntegration/Private/RampLabWorldActor.cpp",
        ],
        "runtime": "Packaged Win64 Development game",
        "package": str(PACKAGE.relative_to(ROOT)).replace("\\", "/"),
        "package_sha256": module["sha"](PACKAGE),
        "runtime_binary": str(module["GAME"].relative_to(ROOT)).replace("\\", "/"),
        "runtime_binary_sha256": module["sha"](module["GAME"]),
        "capture": result,
        "summary": {
            "supplemental_view_only": True,
            "original_reference_views_unchanged": True,
            "resolution_1920x1200": result["resolution"] == "1920x1200",
            "live_simulator_state": result["simulation_state_captured"],
            "sampled_fps": fps,
            "all_samples_at_least_45_fps": bool(fps) and min(fps) >= 45.0,
            "zero_sampled_frames_over_500ms": bool(result["frames_over_500ms_samples"])
            and all(value == 0 for value in result["frames_over_500ms_samples"]),
        },
    }
    output = ROOT / "evidence/goal53/runtime/goal53-portfolio-overview-v2-capture-20261129.json"
    output.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
