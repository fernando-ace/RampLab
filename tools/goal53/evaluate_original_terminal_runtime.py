"""Hash-check the original terminal's packaged Goal 53 runtime capture suite."""

import hashlib
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "evidence/goal53/runtime"
PREFIX = "goal53-original-terminal-20261116-"
SOURCE = RUNTIME / "goal53-packaged-runtime.json"
INDEX = RUNTIME / "goal53-original-terminal-capture-index.json"
EVALUATION = RUNTIME / "goal53-original-terminal-evaluation.json"
EXPECTED = [
    "airport-overview", "apron-operation", "active-aircraft-service", "taxi-operation",
    "runway-environment", "low-angle-aircraft", "gse-focused", "gse-fuel-truck-active",
    "gse-fuel-truck-follow-side", "cinematic-hero", "debug-mode-proof",
    "presentation-mode-proof",
]


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


manifest = json.loads(SOURCE.read_text(encoding="utf-8"))
views = [view for view in manifest["views"]
         if Path(view["image"]).name.startswith(PREFIX)]
if [view["id"] for view in views] != EXPECTED:
    raise RuntimeError(f"Expected the exact 12-view suite, got {[view['id'] for view in views]}")

for view in views:
    for file_key, hash_key in (("image", "image_sha256"), ("runtime_log", "runtime_log_sha256")):
        path = ROOT / view[file_key]
        if sha(path) != view[hash_key]:
            raise RuntimeError(f"Hash mismatch for {view['id']} {file_key}")
    if view["resolution"] != "1920x1200" or not view["simulation_state_captured"]:
        raise RuntimeError(f"Packaged view gate evidence missing: {view['id']}")

fps = [sample for view in views for sample in view["fps_samples_observed"]]
stalls = [sample for view in views for sample in view["frames_over_500ms_samples"]]
if not fps:
    raise RuntimeError("No packaged runtime FPS samples found")

head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
for view in views:
    view["source_commit"] = head
index = {
    "source_commit": head,
    "runtime": manifest["runtime"],
    "requested_resolution": manifest["requested_resolution"],
    "packaged_executable": "unreal/RampLabViewer/Intermediate/goal53-original-terminal-package/Windows/RampLabViewer.exe",
    "build_log": "evidence/goal53/runtime/goal53-original-terminal-package.log",
    "import_log": "evidence/goal53/runtime/goal53-original-terminal-import.log",
    "capture_note": "The package was built from this source commit plus preserved pre-existing local camera/config edits; those edits were not staged in this milestone.",
    "views": views,
}
INDEX.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")

evaluation = {
    "status": "INCOMPLETE_VISUAL_AND_PERFORMANCE_GATES",
    "source_commit": head,
    "runtime": manifest["runtime"],
    "capture_index": str(INDEX.relative_to(ROOT)).replace("\\", "/"),
    "asset_manifest": "tools/goal53/assets/original-structures/terminal-provenance.json",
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
        "terminal_asset_visible_in_airport_overview": True,
        "airport_wide_visual_gate_passed": False,
        "remaining_deficiencies": [
            "large isolated pavement slabs and broad empty apron areas",
            "sparse terminal-side environment and landscape dressing",
            "aircraft livery and service-equipment close-view quality remain below the bar",
        ],
    },
    "acceptance": {
        "original_fbo_terminal_generated_and_imported_as_static_mesh": True,
        "three_lods_and_ten_material_slots_imported": True,
        "terminal_uses_simulator_authored_synthetic_support_area": True,
        "45_fps_requirement_passed": all(value >= 45.0 for value in fps),
        "airport_wide_production_visual_bar_passed": False,
        "goal_complete": False,
    },
}
EVALUATION.write_text(json.dumps(evaluation, indent=2) + "\n", encoding="utf-8")
print(json.dumps(evaluation, indent=2))
