"""Validate the packaged synthetic-aircraft livery capture suite."""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "evidence/goal53/runtime"
MANIFEST = RUNTIME / "goal53-packaged-runtime.json"
PREFIX = "goal53-aircraft-livery-20261116-"
EXPECTED = [
    "airport-overview", "apron-operation", "active-aircraft-service", "taxi-operation",
    "runway-environment", "low-angle-aircraft", "gse-focused", "gse-fuel-truck-active",
    "gse-fuel-truck-follow-side", "cinematic-hero", "debug-mode-proof", "presentation-mode-proof",
]

def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()

manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
views = [view for view in manifest["views"] if Path(view["image"]).name.startswith(PREFIX)]
if [view["id"] for view in views] != EXPECTED:
    raise RuntimeError(f"Expected 12 captures, got {[view['id'] for view in views]}")
for view in views:
    for key, hash_key in (("image", "image_sha256"), ("runtime_log", "runtime_log_sha256")):
        if sha(ROOT / view[key]) != view[hash_key]:
            raise RuntimeError(f"Hash mismatch: {view[key]}")
    if view["resolution"] != "1920x1200" or not view["simulation_state_captured"]:
        raise RuntimeError(f"Invalid runtime evidence for {view['id']}")

fps = [sample for view in views for sample in view["fps_samples_observed"]]
stalls = [sample for view in views for sample in view["frames_over_500ms_samples"]]
head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
for view in views:
    view["source_commit"] = head
index = {
    "source_commit": head,
    "runtime": manifest["runtime"],
    "requested_resolution": manifest["requested_resolution"],
    "packaged_executable": "unreal/RampLabViewer/Intermediate/goal53-original-aircraft-livery-package/Windows/RampLabViewer.exe",
    "build_log": "evidence/goal53/runtime/goal53-original-aircraft-livery-package.log",
    "capture_note": "Packaged from commit plus preserved pre-existing local camera and config edits; those edits are excluded from the livery commit.",
    "views": views,
}
index_path = RUNTIME / "goal53-aircraft-livery-20261116-capture-index.json"
index_path.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
evaluation = {
    "status": "INCOMPLETE_VISUAL_AND_PERFORMANCE_GATES",
    "source_commit": head,
    "runtime": manifest["runtime"],
    "capture_index": str(index_path.relative_to(ROOT)).replace("\\", "/"),
    "asset_manifest": "tools/goal53/assets/amvlab-aircraft-models/",
    "simulator_authority_preserved": True,
    "simulator_sources_changed": False,
    "scenario_changed": False,
    "kauo_status": "DATA_BLOCKED",
    "zero_spend": True,
    "summary": {
        "required_views": len(EXPECTED),
        "captured_views": len(views),
        "all_views_1920x1200": all(v["resolution"] == "1920x1200" for v in views),
        "all_views_have_live_simulator_state": all(v["simulation_state_captured"] for v in views),
        "all_sampled_long_frame_counts_zero": all(value == 0 for value in stalls),
        "sampled_fps_min": min(fps),
        "sampled_fps_max": max(fps),
        "all_reference_samples_at_least_45_fps": all(value >= 45.0 for value in fps),
    },
    "visual_review": {
        "synthetic_aircraft_use_consistent_cc_by_livery": True,
        "airport_wide_visual_gate_passed": False,
        "remaining_deficiencies": [
            "wide view has disconnected apron slabs and very sparse airport dressing",
            "aircraft has an improved blue-white finish but visible geometry/shading artifacts and does not reach production quality",
            "active GSE remains small and stylized in the yard close-up",
            "service alignment and overall apron interaction remain visually rough",
        ],
    },
    "acceptance": {
        "aircraft_livery_improvement_visible_in_packaged_runtime": True,
        "45_fps_requirement_passed": all(value >= 45.0 for value in fps),
        "airport_wide_production_visual_bar_passed": False,
        "goal_complete": False,
    },
}
evaluation_path = RUNTIME / "goal53-aircraft-livery-20261116-evaluation.json"
evaluation_path.write_text(json.dumps(evaluation, indent=2) + "\n", encoding="utf-8")
print(json.dumps(evaluation, indent=2))
