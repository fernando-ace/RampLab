"""Capture the unchanged Goal 53 views with the imported CC0 hangar preferred."""
from __future__ import annotations

import json
import os
import runpy
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "unreal/RampLabViewer/Intermediate/goal53-innerscene-hangar-package/Windows/RampLabViewer.exe"
SOURCE_COMMIT = "767cfcb"
LABEL = "goal53-innerscene-hangar"


def main() -> None:
    if not PACKAGE.is_file():
        raise FileNotFoundError(PACKAGE)
    os.environ["RAMPLAB_CAPTURE_EXECUTABLE"] = str(PACKAGE)
    os.environ["RAMPLAB_CAPTURE_LABEL"] = LABEL
    capture = runpy.run_path(str(ROOT / "tools/goal53/capture_goal53_packaged_runtime.py"),
                             run_name="goal53_capture_module")
    results = [capture["capture"](view, SOURCE_COMMIT) for view in capture["VIEWS"]]
    game_binary = PACKAGE.parent / PACKAGE.stem / "Binaries/Win64" / PACKAGE.name
    package_root = game_binary.parents[2]
    package_files = [game_binary] + sorted((package_root / "Content/Paks").glob("RampLabViewer-Windows.*"))
    fps = [value for view in results for value in view["fps_samples_observed"]]
    stalls = [value for view in results for value in view["frames_over_500ms_samples"]]
    record = {
        "source_commit": SOURCE_COMMIT,
        "working_tree_build_note": "Package includes the viewer-side preference for the already imported Innerscene CC0 hangar on the synthetic maintenance pad. Existing local camera/config edits were present in the build; they are protected and not part of this commit. Simulator and scenario sources are unchanged.",
        "runtime": "Packaged Win64 Development game",
        "package": str(PACKAGE.relative_to(ROOT)).replace("\\", "/"),
        "package_sha256": capture["sha"](PACKAGE),
        "package_files": [
            {"path": str(path.relative_to(ROOT)).replace("\\", "/"),
             "bytes": path.stat().st_size, "sha256": capture["sha"](path)}
            for path in package_files],
        "build_log": "evidence/goal53/runtime/goal53-innerscene-hangar-package.log",
        "asset": {
            "unreal_path": "/Game/Goal53/Environment/SM_CC0AircraftHangar",
            "source": "tools/goal53/assets/aircraft-hangar-innerscene-cc0.glb",
            "source_sha256": "60DCE95A0BDBDC3AE047468A34721E146C63E990C6CE2847AD3B26AEFBAE0CA4",
            "license": "CC0 1.0; no attribution required",
        },
        "summary": {
            "required_views": 12,
            "captured_views": len(results),
            "all_views_1920x1200": all(view["resolution"] == "1920x1200" for view in results),
            "all_views_have_live_state": all(view["simulation_state_captured"] for view in results),
            "fps_sample_count": len(fps),
            "fps_min": min(fps) if fps else None,
            "fps_max": max(fps) if fps else None,
            "all_reference_samples_at_least_45_fps": bool(fps) and min(fps) >= 45.0,
            "all_sampled_frames_over_500ms_zero": bool(stalls) and all(value == 0 for value in stalls),
            "kauo_status": "DATA_BLOCKED",
            "zero_spend": True,
        },
        "visual_review": {
            "airport_wide_visual_gate_passed": False,
            "three_portfolio_views_passed": False,
            "awaiting_direct_packaged_review": False,
            "observations": [
                "the CC0 maintenance hangar adds a detailed curved roof and industrial door silhouette at the far field edge",
                "the airport overview remains dominated by disconnected pale apron areas and sparse context",
                "the Equipment Yard view remains dominated by a dark blank depot wall, empty paving, and simplified GSE",
                "the cinematic aircraft view still has excessive empty pavement and sparse airport dressing",
            ],
        },
        "views": results,
    }
    output = ROOT / "evidence/goal53/runtime/goal53-innerscene-hangar-capture-index.json"
    output.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
