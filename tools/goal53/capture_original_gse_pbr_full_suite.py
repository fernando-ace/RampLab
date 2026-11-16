"""Capture the unchanged 12-view Goal 53 suite from the refined GSE package."""
from __future__ import annotations

import json
import os
import runpy
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "unreal/RampLabViewer/Intermediate/goal53-original-gse-pbr-refined-package/Windows/RampLabViewer.exe"
BUILD_SOURCE_COMMIT = "820ab93"
LABEL = "goal53-original-gse-pbr-refined-full"


def main() -> None:
    if not PACKAGE.is_file():
        raise FileNotFoundError(PACKAGE)
    os.environ["RAMPLAB_CAPTURE_EXECUTABLE"] = str(PACKAGE)
    os.environ["RAMPLAB_CAPTURE_LABEL"] = LABEL
    capture = runpy.run_path(str(ROOT / "tools/goal53/capture_goal53_packaged_runtime.py"),
                             run_name="goal53_capture_module")
    results = [capture["capture"](view, BUILD_SOURCE_COMMIT) for view in capture["VIEWS"]]
    game_binary = PACKAGE.parent / PACKAGE.stem / "Binaries/Win64" / PACKAGE.name
    package_root = game_binary.parents[2]
    package_files = [game_binary] + sorted((package_root / "Content/Paks").glob("RampLabViewer-Windows.*"))
    fps = [value for view in results for value in view["fps_samples_observed"]]
    stalls = [value for view in results for value in view["frames_over_500ms_samples"]]
    record = {
        "source_commit": BUILD_SOURCE_COMMIT,
        "working_tree_build_note": "Package includes the original GSE UV unwrap, color-preserving surface material instances, and refined project-owned micro-normal maps generated/imported after 820ab93. Protected camera/config state was present at build time. Simulator/scenario sources are unchanged.",
        "runtime": "Packaged Win64 Development game",
        "package": str(PACKAGE.relative_to(ROOT)).replace("\\", "/"),
        "package_sha256": capture["sha"](PACKAGE),
        "package_files": [
            {"path": str(path.relative_to(ROOT)).replace("\\", "/"),
             "bytes": path.stat().st_size, "sha256": capture["sha"](path)}
            for path in package_files],
        "build_log": "evidence/goal53/runtime/goal53-original-gse-pbr-refined-package.log",
        "material": "/Game/Goal53/GSE/PBR/M_GSE_SurfaceDetail",
        "asset_manifest": "tools/goal53/assets/original-gse/pbr/provenance.json",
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
            "remaining_deficiencies": [
                "the synthetic overview still has disconnected pale apron, sparse facility context, and small aircraft",
                "the GSE camera is dominated by a blank dark depot facade and shadowed paving",
                "tractor, trailer, aircraft, and service meshes remain below the original production-quality visual bar",
            ],
        },
        "views": results,
    }
    output = ROOT / "evidence/goal53/runtime/goal53-original-gse-pbr-refined-full-capture-index.json"
    output.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
