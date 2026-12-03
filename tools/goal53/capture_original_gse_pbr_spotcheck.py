"""Capture packaged airport overview and GSE views after original PBR integration."""
from __future__ import annotations

import json
import os
import runpy
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "unreal/RampLabViewer/Intermediate/goal53-original-gse-pbr-refined-package/Windows/RampLabViewer.exe"
BUILD_SOURCE_COMMIT = "820ab93"
LABEL = "goal53-original-gse-pbr-refined"
VIEWS = (
    ("airport-overview", "Airport Overview", 8.0, False, 10.0),
    ("gse-focused", "Equipment Yard", 6.5, False, 10.0),
)


def main() -> None:
    if not PACKAGE.is_file():
        raise FileNotFoundError(PACKAGE)
    os.environ["RAMPLAB_CAPTURE_EXECUTABLE"] = str(PACKAGE)
    os.environ["RAMPLAB_CAPTURE_LABEL"] = LABEL
    capture = runpy.run_path(str(ROOT / "tools/goal53/capture_goal53_packaged_runtime.py"),
                             run_name="goal53_capture_module")
    results = [capture["capture"](view, BUILD_SOURCE_COMMIT) for view in VIEWS]
    game_binary = PACKAGE.parent / PACKAGE.stem / "Binaries/Win64" / PACKAGE.name
    package_root = game_binary.parents[2]
    package_files = [game_binary] + sorted((package_root / "Content/Paks").glob("RampLabViewer-Windows.*"))
    fps = [value for view in results for value in view["fps_samples_observed"]]
    stalls = [value for view in results for value in view["frames_over_500ms_samples"]]
    record = {
        "source_commit": BUILD_SOURCE_COMMIT,
        "working_tree_build_note": "Original GSE meshes, UVs, material instances, and project-owned PBR detail maps were generated/imported after 820ab93. Protected camera/config worktree state was present at build time. Simulator and scenario sources are unchanged.",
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
            "captured_views": len(results),
            "all_views_1920x1200": all(view["resolution"] == "1920x1200" for view in results),
            "all_views_have_live_state": all(view["simulation_state_captured"] for view in results),
            "fps_sample_count": len(fps),
            "fps_min": min(fps) if fps else None,
            "fps_max": max(fps) if fps else None,
            "all_spotcheck_samples_at_least_45_fps": bool(fps) and min(fps) >= 45.0,
            "all_sampled_frames_over_500ms_zero": bool(stalls) and all(value == 0 for value in stalls),
            "full_12_view_gate_replaced": False,
            "kauo_status": "DATA_BLOCKED",
            "zero_spend": True,
        },
        "visual_review": {
            "production_visual_gate_passed": False,
            "awaiting_direct_packaged_review": False,
            "observations": [
                "PBR micro-normal response is restrained and no longer creates patchy highlights",
                "airport overview remains sparse with disconnected pale apron areas",
                "equipment-yard framing remains dominated by a blank dark depot facade and empty paving",
                "original GSE silhouettes remain below the production-quality close-view bar",
            ],
        },
        "views": results,
    }
    output = ROOT / "evidence/goal53/runtime/goal53-original-gse-pbr-refined-capture-index.json"
    output.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
