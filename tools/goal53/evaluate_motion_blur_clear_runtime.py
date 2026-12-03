"""Create the pass/fail record for the packaged motion-blur review."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "evidence/goal53/runtime"
INDEX = RUNTIME / "goal53-motion-blur-clear-full-capture-index-20261128.json"
BUILD_LOG = RUNTIME / "goal53-motion-blur-clear-package-20261128.log"
CTEST_LOG = RUNTIME / "goal53-motion-blur-clear-simulator-ctest-20261128.log"
SOURCE = ROOT / "unreal/RampLabViewer/Source/RampLabIntegration/Private/RampLabWorldActor.cpp"
OUTPUT = RUNTIME / "goal53-motion-blur-clear-assessment-20261128.json"


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def main() -> None:
    index = json.loads(INDEX.read_text(encoding="utf-8"))
    build = BUILD_LOG.read_text(encoding="utf-8", errors="replace")
    ctest = CTEST_LOG.read_text(encoding="utf-8", errors="replace")
    source = SOURCE.read_text(encoding="utf-8")
    if "BUILD SUCCESSFUL" not in build:
        raise RuntimeError("Successful protected-camera package build is required")
    if "100% tests passed out of 232" not in ctest:
        raise RuntimeError("The complete 232-test simulator regression is required")
    if "bOverride_MotionBlurAmount = true" not in source or "MotionBlurAmount = 0.0f" not in source:
        raise RuntimeError("Motion blur override is missing from the viewer camera")
    if "CameraFocus = ToWorld({-180.0, 250.0}, 100.0f); CameraDistance = 72000.0f; CameraYaw = -28.0f; CameraPitch = -24.0f;" not in source:
        raise RuntimeError("Protected local Overview camera edit was not restored")

    summary = index["summary"]
    views = index["reference_views"]
    if len(views) != 12 or not summary["all_reference_views_1920x1200"]:
        raise RuntimeError("Expected 12 unchanged 1920x1200 reference views")
    if not summary["all_reference_views_have_simulation_state"]:
        raise RuntimeError("Every reference view must contain live simulator state")
    if not summary["all_sampled_frames_over_500ms_zero"]:
        raise RuntimeError("The no-long-frame requirement failed")

    assessment = {
        "goal": "53",
        "candidate": "motion-blur-clear",
        "result": "INCOMPLETE",
        "rendering_change": {
            "camera": "existing RampLabWorldActor camera",
            "motion_blur_override": 0.0,
            "purpose": "reduce high-speed replay smearing without changing camera or simulator movement",
            "source": SOURCE.relative_to(ROOT).as_posix(),
        },
        "visual_review": {
            "taxi_aircraft_detail": "PARTIAL: packaged Taxi view has sharper windows, wing edges and landing gear than the V6 comparison; visible asset forms remain simplified.",
            "airport_overview": "FAIL: broad apron and sparse airport dressing remain dominant.",
            "production_aircraft_gse": "FAIL: aircraft and equipment remain below the requested production-quality bar.",
            "three_view_portfolio": "FAIL: fewer than three fixed packaged views meet the original portfolio gate.",
        },
        "runtime": {
            "package_log": BUILD_LOG.relative_to(ROOT).as_posix(),
            "package_log_sha256": sha(BUILD_LOG),
            "protected_overview_camera_restored": True,
            "camera_source_sha256_after_build": sha(SOURCE),
            "capture_index": INDEX.relative_to(ROOT).as_posix(),
            "capture_index_sha256": sha(INDEX),
            "runtime_type": index["runtime"],
            "resolution": index["requested_resolution"],
            "reference_views": len(views),
            "all_views_have_live_simulation_state": True,
            "fixed_fps_range": [summary["reference_fps_min"], summary["reference_fps_max"]],
            "fixed_fps_gate_minimum": 45.0,
            "fixed_fps_gate_passed": summary["reference_fps_gate_passed"],
            "warmed_overview_fps": summary["warmed_overview_fps_samples"],
            "warmed_overview_gate_passed": summary["warmed_overview_fps_gate_passed"],
            "sampled_frames_over_500ms_zero": summary["all_sampled_frames_over_500ms_zero"],
            "release_ctest": "232/232",
            "ctest_log": CTEST_LOG.relative_to(ROOT).as_posix(),
            "ctest_log_sha256": sha(CTEST_LOG),
        },
        "authority_and_scope": {
            "simulator_or_scenario_sources_changed": False,
            "safety_validation_changed": False,
            "airport_operational_geometry_changed": False,
            "original_cameras_or_acceptance_thresholds_changed": False,
            "cesium_enabled": True,
            "kauo_status": "DATA_BLOCKED",
            "zero_spend": True,
        },
        "goal53_complete": False,
        "human_asset_action_required": False,
    }
    OUTPUT.write_text(json.dumps(assessment, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(assessment, indent=2))


if __name__ == "__main__":
    main()
