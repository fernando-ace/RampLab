"""Capture the unchanged Goal 53 view suite for the terminal and GSE iteration."""
from __future__ import annotations

import hashlib
import json
import os
import runpy
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "unreal/RampLabViewer/Intermediate/goal53-gse-lod0-package/Windows/RampLabViewer.exe"
BASE_COMMIT = "c29af27"
LABEL = "goal53-terminal-gse-lod0-full-20261117"


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def main() -> None:
    if not PACKAGE.is_file():
        raise FileNotFoundError(PACKAGE)
    os.environ["RAMPLAB_CAPTURE_EXECUTABLE"] = str(PACKAGE)
    os.environ["RAMPLAB_CAPTURE_LABEL"] = LABEL
    capture = runpy.run_path(str(ROOT / "tools/goal53/capture_goal53_packaged_runtime.py"),
                             run_name="goal53_capture_module")
    results = [capture["capture"](view, BASE_COMMIT) for view in capture["VIEWS"]]
    warm = capture["capture"](("warmed30-airport-overview", "Airport Overview", 35.0, False, 10.0), BASE_COMMIT)
    game_binary = PACKAGE.parent / PACKAGE.stem / "Binaries/Win64" / PACKAGE.name
    package_root = game_binary.parents[2]
    package_files = [game_binary] + sorted((package_root / "Content/Paks").glob("RampLabViewer-Windows.*"))
    all_results = results + [warm]
    fps = [value for view in all_results for value in view["fps_samples_observed"]]
    stalls = [value for view in all_results for value in view["frames_over_500ms_samples"]]
    build_logs = {}
    for name in ("goal53-gse-lod0-editor-build.log", "goal53-gse-lod0-game-build.log",
                 "goal53-gse-lod0-package.log"):
        path = ROOT / "evidence/goal53/runtime" / name
        build_logs[name] = {"path": str(path.relative_to(ROOT)).replace("\\", "/"), "sha256": sha(path)}
    record = {
        "base_commit": BASE_COMMIT,
        "working_tree_build_note": "Package contains the committed CC0 terminal hall and fixed GSE LOD0 adapter from c29af27. The screenshot helper records this base commit in each view.",
        "runtime": "Packaged Win64 Development game",
        "package": str(PACKAGE.relative_to(ROOT)).replace("\\", "/"),
        "package_sha256": sha(PACKAGE),
        "package_files": [{"path": str(path.relative_to(ROOT)).replace("\\", "/"),
                           "bytes": path.stat().st_size, "sha256": sha(path)} for path in package_files],
        "build_logs": build_logs,
        "summary": {
            "required_views": 12,
            "captured_views": len(results),
            "all_views_1920x1200": all(view["resolution"] == "1920x1200" for view in results),
            "all_views_have_live_state": all(view["simulation_state_captured"] for view in results),
            "fps_sample_count": len(fps),
            "fps_min": min(fps) if fps else None,
            "fps_max": max(fps) if fps else None,
            "all_reference_samples_at_least_45_fps": bool(fps) and min(fps) >= 45.0,
            "warmed_30_second_fps_samples": warm["fps_samples_observed"],
            "warmed_30_second_min_fps": min(warm["fps_samples_observed"] or [0.0]),
            "warmed_30_second_requirement_passed": bool(warm["fps_samples_observed"])
                and min(warm["fps_samples_observed"]) >= 45.0,
            "all_sampled_frames_over_500ms_zero": bool(stalls) and all(value == 0 for value in stalls),
            "airport_wide_visual_gate_passed": False,
            "three_portfolio_views_passed": False,
            "kauo_status": "DATA_BLOCKED",
            "zero_spend": True,
        },
        "visual_review": {
            "direct_packaged_review_required": True,
            "views": results,
            "warmed_30_second_overview": warm,
        },
    }
    output = ROOT / "evidence/goal53/runtime/goal53-terminal-gse-lod0-full-capture-index.json"
    output.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
