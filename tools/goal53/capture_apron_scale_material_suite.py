"""Capture the unchanged Goal 53 packaged views for the apron material iteration."""
from __future__ import annotations

import hashlib
import json
import os
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "unreal/RampLabViewer/Intermediate/goal53-apron-scale-material-package/Windows/RampLabViewer.exe"
LABEL = "goal53-apron-scale-material-20261118"
SOURCE_COMMIT = "6599029"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    if not PACKAGE.is_file():
        raise FileNotFoundError(PACKAGE)
    os.environ["RAMPLAB_CAPTURE_EXECUTABLE"] = str(PACKAGE)
    os.environ["RAMPLAB_CAPTURE_LABEL"] = LABEL
    capture = runpy.run_path(str(ROOT / "tools/goal53/capture_goal53_packaged_runtime.py"),
                             run_name="goal53_capture_module")
    views = [capture["capture"](view, SOURCE_COMMIT) for view in capture["VIEWS"]]
    warm = capture["capture"](("warmed30-airport-overview", "Airport Overview", 35.0, False, 10.0),
                               SOURCE_COMMIT)
    executable = PACKAGE.parent / PACKAGE.stem / "Binaries/Win64" / PACKAGE.name
    package_root = executable.parents[2]
    payload = [executable] + sorted((package_root / "Content/Paks").glob("RampLabViewer-Windows.*"))
    all_views = views + [warm]
    fps = [sample for view in all_views for sample in view["fps_samples_observed"]]
    stalls = [sample for view in all_views for sample in view["frames_over_500ms_samples"]]
    record = {
        "base_commit": SOURCE_COMMIT,
        "working_tree_build": True,
        "runtime": "Packaged Win64 Development game",
        "requested_resolution": "1920x1200",
        "package": str(PACKAGE.relative_to(ROOT)).replace("\\", "/"),
        "package_payload": [{"path": str(path.relative_to(ROOT)).replace("\\", "/"),
                             "bytes": path.stat().st_size, "sha256": sha(path)} for path in payload],
        "build_log": {"path": "evidence/goal53/runtime/goal53-apron-scale-material-package-20261118.log",
                      "sha256": sha(ROOT / "evidence/goal53/runtime/goal53-apron-scale-material-package-20261118.log")},
        "material": {"generator": "tools/goal53/generate_apron_macro_texture.py",
                     "material_generator": "tools/goal53/create_apron_pbr_material.py",
                     "tile_size_m": 520, "color_amplitude": 0.12, "wear_patch_count": 7},
        "summary": {
            "required_reference_views": 12,
            "captured_reference_views": len(views),
            "all_reference_views_1920x1200": all(v["resolution"] == "1920x1200" for v in views),
            "all_reference_views_have_simulation_state": all(v["simulation_state_captured"] for v in views),
            "reference_fps_min": min(s for v in views for s in v["fps_samples_observed"]),
            "reference_fps_max": max(s for v in views for s in v["fps_samples_observed"]),
            "reference_fps_gate_passed": min(s for v in views for s in v["fps_samples_observed"]) >= 45.0,
            "warmed_overview_fps_samples": warm["fps_samples_observed"],
            "warmed_overview_fps_gate_passed": min(warm["fps_samples_observed"]) >= 45.0,
            "all_sampled_frames_over_500ms_zero": bool(stalls) and all(s == 0 for s in stalls),
            "visual_gate_review_required": True,
            "kauo_status": "DATA_BLOCKED",
            "zero_spend": True,
        },
        "reference_views": views,
        "warmed_overview": warm,
    }
    output = ROOT / "evidence/goal53/runtime/goal53-apron-scale-material-full-capture-index-20261118.json"
    output.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record["summary"], indent=2))
    print(output)


if __name__ == "__main__":
    main()
