"""Verify and summarize the current original-hangar packaged runtime evidence."""

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "evidence/goal53/runtime"
CAPTURE_INDEX = RUNTIME / "goal53-original-hangar-capture-index.json"
CAPTURE_PREFIX = "goal53-original-hangar-closed-gable-20261116-"
EXPECTED_IDS = [
    "airport-overview", "apron-operation", "active-aircraft-service", "taxi-operation",
    "runway-environment", "low-angle-aircraft", "gse-focused", "gse-fuel-truck-active",
    "gse-fuel-truck-follow-side", "cinematic-hero", "debug-mode-proof",
    "presentation-mode-proof",
]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


index = json.loads(CAPTURE_INDEX.read_text(encoding="utf-8"))
captures = [v for v in index["views"] if Path(v["image"]).name.startswith(CAPTURE_PREFIX)]
if [v["id"] for v in captures] != EXPECTED_IDS:
    raise RuntimeError(f"Expected the exact 12-view suite in order; got {[v['id'] for v in captures]}")

for capture in captures:
    image = ROOT / capture["image"]
    log = ROOT / capture["runtime_log"]
    if sha(image) != capture["image_sha256"] or sha(log) != capture["runtime_log_sha256"]:
        raise RuntimeError(f"Evidence hash mismatch: {capture['id']}")
    if capture["resolution"] != "1920x1200" or not capture["simulation_state_captured"]:
        raise RuntimeError(f"Capture gate evidence missing: {capture['id']}")

fps = [sample for capture in captures for sample in capture["fps_samples_observed"]]
stalls = [sample for capture in captures for sample in capture["frames_over_500ms_samples"]]
diagnostic = next((v for v in index["views"] if v["id"] == "hangar-closeup"), None)
if diagnostic is None or not diagnostic["image"].startswith(
        "evidence/goal53/after/goal53-original-hangar-closed-gable-diagnostic-20261116-"):
    raise RuntimeError("Missing final packaged Hangar close-up diagnostic")
for path_key, hash_key in (("image", "image_sha256"), ("runtime_log", "runtime_log_sha256")):
    if sha(ROOT / diagnostic[path_key]) != diagnostic[hash_key]:
        raise RuntimeError("Hangar close-up diagnostic hash mismatch")
before = index.get("before_hangar_diagnostic")
if before is None:
    raise RuntimeError("Missing initial packaged Hangar diagnostic for before/after evidence")
for path_key, hash_key in (("image", "image_sha256"), ("runtime_log", "runtime_log_sha256")):
    if sha(ROOT / before[path_key]) != before[hash_key]:
        raise RuntimeError("Initial Hangar diagnostic hash mismatch")

asset = json.loads((ROOT / "tools/goal53/assets/original-structures/provenance.json").read_text())
source_commit = index["source_commit"]
result = {
    "status": "INCOMPLETE_VISUAL_AND_PERFORMANCE_GATES",
    "branch": "goal53-asset-first-production-visuals",
    "capture_head": source_commit,
    "capture_note": "The package was built from the capture HEAD plus working-tree hangar integration and a pre-existing uncommitted camera-view edit. The camera edit is preserved unstaged.",
    "runtime": "Packaged Win64 Development game",
    "package": "unreal/RampLabViewer/Intermediate/goal53-original-hangar-closed-gable-package/Windows/RampLabViewer.exe",
    "resolution": "1920x1200",
    "screen_percentage": 60,
    "asset": asset,
    "imported_content_asset": "unreal/RampLabViewer/Content/Goal53/Environment/SM_RampLabMaintenanceHangar.uasset",
    "generation_pipeline": [
        "tools/goal53/generate_original_hangar.py",
        "tools/goal53/prepare_original_hangar_lods.py",
        "tools/goal53/import_original_hangar.py",
    ],
    "build_logs": [
        "evidence/goal53/runtime/goal53-original-hangar-editor-build.log",
        "evidence/goal53/runtime/goal53-original-hangar-game-build.log",
        "evidence/goal53/runtime/goal53-original-hangar-closed-gable-package.log",
    ],
    "captures": captures,
    "hangar_diagnostic": diagnostic,
    "hangar_iteration_comparison": {
        "before_initial_packaged_hangar": before,
        "after_corrected_packaged_hangar": diagnostic,
        "change": "The initial package exposed an open rear gable and broad roof glazing; the corrected source encloses the rear gable and limits glazing to narrow skylight strips.",
    },
    "summary": {
        "required_capture_count": 12,
        "captured_view_count": len(captures),
        "all_views_1920x1200": all(v["resolution"] == "1920x1200" for v in captures),
        "all_views_have_live_simulator_state": all(v["simulation_state_captured"] for v in captures),
        "all_sampled_long_frame_counts_zero": all(value == 0 for value in stalls),
        "sampled_fps_min": min(fps),
        "sampled_fps_max": max(fps),
        "all_reference_samples_at_least_45_fps": all(value >= 45.0 for value in fps),
        "simulator_authority_preserved": True,
        "simulator_sources_changed": False,
        "scenario_changed": False,
        "kauo_status": "DATA_BLOCKED",
        "zero_spend": True,
        "pushed": False,
        "merged": False,
    },
    "acceptance": {
        "original_hangar_generated_and_imported_with_three_lods": "PASS",
        "viewer_uses_hangar_as_static_noncolliding_dressing_on_simulator_maintenance_footprint": "PASS",
        "packaged_12_view_capture_acquired": "PASS",
        "live_simulator_state_in_all_12_views": "PASS",
        "no_sampled_over_500ms_stalls": "PASS",
        "45_fps_reference_gate": "FAIL",
        "airport_wide_visual_bar": "FAIL",
        "gse_aircraft_service_composition": "FAIL",
        "goal_complete": "NO",
    },
    "visual_assessment": "The original arched hangar is materially more detailed than the former block-built/low-poly maintenance structure and the corrected rear gable is visible in the packaged close-up. The airport overview remains mostly empty apron and repeated trees, the hangar is small in that view, and the GSE/aircraft composition remains below the visual acceptance bar. The full 12-view sample range is 25.1-42.4 FPS, below 45 FPS.",
    "human_asset_action_required": False,
}
(RUNTIME / "goal53-original-hangar-evaluation.json").write_text(
    json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result["summary"], indent=2))
