"""Validate the complete packaged reference suite for the apron macro iteration."""
import hashlib
import json
import re
import struct
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "evidence/goal53/runtime"
LABEL = "goal53-apron-macro"
PACKAGE = ROOT / "unreal/RampLabViewer/Intermediate/goal53-apron-macro-package/Windows/RampLabViewer.exe"
BUILD_LOG = RUNTIME / f"{LABEL}-package.log"
CTEST_LOG = RUNTIME / f"{LABEL}-simulator-ctest.log"
EXPECTED = [
    ("airport-overview", "Airport Overview"), ("apron-operation", "Apron"),
    ("active-aircraft-service", "Follow Vehicle"), ("taxi-operation", "Follow Aircraft"),
    ("runway-environment", "Runway"), ("low-angle-aircraft", "Ramp Level"),
    ("gse-focused", "Equipment Yard"), ("gse-fuel-truck-active", "Follow Vehicle"),
    ("gse-fuel-truck-follow-side", "Follow Vehicle"), ("cinematic-hero", "Cinematic"),
    ("debug-mode-proof", "Cinematic"), ("presentation-mode-proof", "Cinematic"),
]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


if not PACKAGE.is_file() or "BUILD SUCCESSFUL" not in BUILD_LOG.read_text(encoding="utf-8", errors="replace"):
    raise RuntimeError("Successful packaged build and executable are required")
ctest_text = CTEST_LOG.read_text(encoding="utf-8", errors="replace")
if "100% tests passed out of 232" not in ctest_text:
    raise RuntimeError("The complete 232-test simulator regression log is required")
views = []
for view_id, camera in EXPECTED:
    image = ROOT / "evidence/goal53/after" / f"{LABEL}-{view_id}.png"
    log = RUNTIME / f"{LABEL}-{view_id}.log"
    if not image.is_file() or not log.is_file():
        raise RuntimeError(f"Missing packaged capture for {view_id}")
    with image.open("rb") as stream:
        header = stream.read(24)
    if header[:8] != b"\x89PNG\r\n\x1a\n":
        raise RuntimeError(f"Invalid PNG: {image}")
    width, height = struct.unpack(">II", header[16:24])
    log_text = log.read_text(encoding="utf-8", errors="replace")
    applied = re.findall(r"Camera preset applied: name='([^']+)'", log_text)
    if camera not in applied or "Goal 52 screenshot state:" not in log_text:
        raise RuntimeError(f"Wrong packaged camera or missing live state for {view_id}")
    fps = [float(value) for value in re.findall(r"approximate_fps=([0-9.]+)", log_text)]
    stalls = [int(value) for value in re.findall(r"frames_over_500ms=([0-9]+)", log_text)]
    if not fps or not stalls:
        raise RuntimeError(f"Missing performance measurements for {view_id}")
    views.append({
        "id": view_id, "camera": camera, "image": image.relative_to(ROOT).as_posix(),
        "image_sha256": sha(image), "resolution": f"{width}x{height}",
        "runtime_log": log.relative_to(ROOT).as_posix(), "runtime_log_sha256": sha(log),
        "simulation_state_captured": True, "fps_samples_observed": fps,
        "frames_over_500ms_samples": stalls,
    })

fps_values = [value for view in views for value in view["fps_samples_observed"]]
stalls = [value for view in views for value in view["frames_over_500ms_samples"]]
head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
index = {
    "source_commit": head, "runtime": "Packaged Win64 Development game",
    "package": PACKAGE.relative_to(ROOT).as_posix(), "package_sha256": sha(PACKAGE),
    "package_build_log": BUILD_LOG.relative_to(ROOT).as_posix(),
    "simulator_ctest_log": CTEST_LOG.relative_to(ROOT).as_posix(),
    "simulator_ctest_result": "232/232 passed",
    "working_tree_build_note": "Package includes the 55% CC0 concrete albedo blend and 104 m original macro map plus pre-existing local camera, engine-config, and runtime-config edits. Simulator and scenario sources are unchanged.",
    "material": {"asset": "/Game/Goal53/Materials/M_RampLabApronConcretePBR", "source": "Poly Haven Concrete Floor 01 plus original project-authored 512x512 macro variation", "licenses": ["CC0 1.0 Universal", "Original project-authored texture"], "micro_texture_scale_m": 2, "macro_texture_scale_m": 104},
    "views": views,
}
index_path = RUNTIME / f"{LABEL}-capture-index.json"
index_path.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
evaluation = {
    "status": "FULL_REFERENCE_SUITE_VISUAL_AND_PERFORMANCE_GATES_FAIL",
    "source_commit": head, "capture_index": index_path.relative_to(ROOT).as_posix(),
    "simulator_authority_preserved": True, "simulator_sources_changed": False,
    "scenario_changed": False, "kauo_status": "DATA_BLOCKED", "zero_spend": True,
    "summary": {
        "required_views": len(EXPECTED), "captured_views": len(views),
        "all_views_1920x1200": all(view["resolution"] == "1920x1200" for view in views),
        "all_views_have_live_simulator_state": all(view["simulation_state_captured"] for view in views),
        "all_sampled_frames_over_500ms_zero": all(value == 0 for value in stalls),
        "fps_sample_count": len(fps_values), "sampled_fps_min": min(fps_values),
        "sampled_fps_max": max(fps_values),
        "all_reference_samples_at_least_45_fps": all(value >= 45.0 for value in fps_values),
    },
    "visual_review": {
        "apron_grid": "No obvious tile grid in inspected overview and apron views.",
        "macro_texture": "The low-contrast map adds subtle broad concrete variation without square repetition; its effect is modest at the overview distance.",
        "airport_wide_visual_gate_passed": False,
        "remaining_deficiencies": [
            "airport overview remains sparse, with broad empty paving and green gaps",
            "active aircraft and GSE remain too simplified for the requested production bar",
            "fewer than three packaged views meet the portfolio-quality bar",
        ],
        "human_asset_action_required": False,
    },
    "acceptance": {"simulator_regression_232_passed": True,
        "original_macro_texture_generated_and_imported": True,
        "45_fps_requirement_passed": all(value >= 45.0 for value in fps_values),
        "airport_wide_production_visual_bar_passed": False, "goal_complete": False},
}
evaluation_path = RUNTIME / f"{LABEL}-evaluation.json"
evaluation_path.write_text(json.dumps(evaluation, indent=2) + "\n", encoding="utf-8")
print(json.dumps(evaluation, indent=2))
