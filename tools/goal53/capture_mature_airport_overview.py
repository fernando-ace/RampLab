"""Capture one later, simulator-authored airport overview from the macro package.

This supplementary view uses the existing Airport Overview camera and advances
only through normal simulator playback. It does not edit the required 12-view
reference manifest or alter simulator state.
"""
from __future__ import annotations

import json
import os
import runpy
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "unreal/RampLabViewer/Intermediate/goal53-apron-macro-package/Windows/RampLabViewer.exe"
SOURCE_COMMIT = "f6c9a6c45f9866d2185d0cc91135ab5a8f721fd5"
LABEL = "goal53-apron-macro-mature"
EVIDENCE = ROOT / "evidence/goal53/runtime/goal53-apron-macro-mature-overview.json"


def main() -> None:
    if not PACKAGE.is_file():
        raise FileNotFoundError(PACKAGE)
    os.environ["RAMPLAB_CAPTURE_EXECUTABLE"] = str(PACKAGE)
    os.environ["RAMPLAB_CAPTURE_LABEL"] = LABEL
    capture_module = runpy.run_path(
        str(ROOT / "tools/goal53/capture_goal53_packaged_runtime.py"),
        run_name="goal53_capture_module",
    )
    result = capture_module["capture"](
        ("mature-airport-overview", "Airport Overview", 24.0, False, 20.0),
        SOURCE_COMMIT,
    )
    log = ROOT / result["runtime_log"]
    log_text = log.read_text(encoding="utf-8", errors="replace")
    state_lines = [line for line in log_text.splitlines() if "Goal 52 screenshot state:" in line]
    if not result["simulation_state_captured"] or not state_lines:
        raise RuntimeError("Capture did not record live simulator state")
    state = state_lines[-1].split("Goal 52 screenshot state:", 1)[1].strip()
    if "simulation_seconds=510" not in state:
        raise RuntimeError(f"Unexpected mature playback state: {state}")
    fps = result["fps_samples_observed"]
    stalls = result["frames_over_500ms_samples"]
    record = {
        "source_commit": SOURCE_COMMIT,
        "runtime": "Packaged Win64 Development game",
        "package": str(PACKAGE.relative_to(ROOT)).replace("\\", "/"),
        "package_sha256": capture_module["sha"](PACKAGE),
        "capture": result,
        "simulator_state": state,
        "summary": {
            "resolution_1920x1200": result["resolution"] == "1920x1200",
            "live_state_captured": True,
            "fps_min": min(fps) if fps else None,
            "fps_max": max(fps) if fps else None,
            "all_samples_at_least_45_fps": bool(fps) and min(fps) >= 45.0,
            "all_sampled_frames_over_500ms_zero": bool(stalls) and all(x == 0 for x in stalls),
        },
        "scope": "Supplementary mature-state view; does not replace or rewrite the required 12-view suite.",
    }
    EVIDENCE.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
