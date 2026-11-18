"""Capture the unchanged Goal 53 packaged suite for the luggage-detail iteration."""
from __future__ import annotations

import hashlib
import json
import os
import runpy
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "unreal/RampLabViewer/Intermediate/goal53-luggage-detail-package/Windows/RampLabViewer.exe"
LABEL = "goal53-luggage-detail-20261117"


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
                             run_name="goal53_luggage_capture_module")
    source_commit = capture["subprocess"].check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    views = capture["VIEWS"]
    results = [capture["capture"](view, source_commit) for view in views]
    warm = capture["capture"](
        ("warmed30-airport-overview", "Airport Overview", 35.0, False, 10.0), source_commit)
    reference_fps = [value for view in results for value in view["fps_samples_observed"]]
    stalls = [value for view in results + [warm] for value in view["frames_over_500ms_samples"]]
    package_binary = PACKAGE.parent / PACKAGE.stem / "Binaries/Win64" / PACKAGE.name
    package_root = package_binary.parents[2]
    files = [package_binary] + sorted((package_root / "Content/Paks").glob("RampLabViewer-Windows.*"))
    build_log = ROOT / "evidence/goal53/runtime/goal53-luggage-detail-package-20261117.log"
    import_log = ROOT / "evidence/goal53/runtime/goal53-luggage-detail-import-20261117.log"
    document = {
        "runtime": "Packaged Win64 Development game",
        "package": str(PACKAGE.relative_to(ROOT)).replace("\\", "/"),
        "package_sha256": sha(PACKAGE),
        "package_files": [{"path": str(path.relative_to(ROOT)).replace("\\", "/"),
                           "bytes": path.stat().st_size, "sha256": sha(path)} for path in files],
        "build_log_sha256": sha(build_log),
        "import_log_sha256": sha(import_log),
        "source_commit": source_commit,
        "working_tree_note": "Package includes the focused original GSE source and asset reimport described in the Goal 53 report.",
        "summary": {
            "required_views": len(views),
            "captured_views": len(results),
            "all_views_1920x1200": all(view["resolution"] == "1920x1200" for view in results),
            "all_views_have_live_state": all(view["simulation_state_captured"] for view in results),
            "reference_fps_min": min(reference_fps) if reference_fps else None,
            "reference_fps_max": max(reference_fps) if reference_fps else None,
            "all_reference_samples_at_least_45_fps": bool(reference_fps)
                and min(reference_fps) >= 45.0,
            "warmed_overview_fps_samples": warm["fps_samples_observed"],
            "warmed_overview_min_fps": min(warm["fps_samples_observed"] or [0.0]),
            "warmed_overview_requirement_passed": bool(warm["fps_samples_observed"])
                and min(warm["fps_samples_observed"]) >= 45.0,
            "all_sampled_frames_over_500ms_zero": bool(stalls) and all(value == 0 for value in stalls),
            "visual_acceptance": "requires direct review; this focused luggage iteration does not establish a Goal 53 visual pass",
            "kauo_status": "DATA_BLOCKED",
            "zero_spend": True,
        },
        "views": results,
        "warmed_30_second_overview": warm,
    }
    output = ROOT / "evidence/goal53/runtime/goal53-luggage-detail-full-capture-index-20261117.json"
    output.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(document, indent=2))


if __name__ == "__main__":
    main()
