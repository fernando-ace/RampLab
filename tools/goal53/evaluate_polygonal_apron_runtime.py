"""Hash and evaluate the Goal 53 polygonal pavement package captures."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "evidence/goal53/runtime"
MANIFEST = RUNTIME / "goal53-packaged-runtime.json"
PREFIX = "goal53-polygonal-apron-material-20261116-"
EXPECTED = [
    "airport-overview", "apron-operation", "active-aircraft-service", "taxi-operation",
    "runway-environment", "low-angle-aircraft", "gse-focused", "gse-fuel-truck-active",
    "gse-fuel-truck-follow-side", "cinematic-hero", "debug-mode-proof", "presentation-mode-proof",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
views = [view for view in manifest["views"] if Path(view["image"]).name.startswith(PREFIX)]
if [view["id"] for view in views] != EXPECTED:
    raise RuntimeError(f"Expected 12 views in order; got {[view['id'] for view in views]}")

for view in views:
    for path_key, hash_key in (("image", "image_sha256"), ("runtime_log", "runtime_log_sha256")):
        path = ROOT / view[path_key]
        if sha256(path) != view[hash_key]:
            raise RuntimeError(f"SHA-256 mismatch: {view[path_key]}")
    if view["resolution"] != "1920x1200" or not view["simulation_state_captured"]:
        raise RuntimeError(f"Missing packaged runtime proof for {view['id']}")

fps = [sample for view in views for sample in view["fps_samples_observed"]]
stalls = [sample for view in views for sample in view["frames_over_500ms_samples"]]
head = __import__("subprocess").check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
for view in views:
    view["source_commit"] = head

index = {
    "source_commit": head,
    "runtime": manifest["runtime"],
    "requested_resolution": manifest["requested_resolution"],
    "packaged_executable": "unreal/RampLabViewer/Intermediate/goal53-polygonal-apron-material-package/Windows/RampLabViewer.exe",
    "build_log": "evidence/goal53/runtime/goal53-polygonal-apron-material-package.log",
    "capture_note": "Actual packaged Win64 Development runtime with live simulator state. Package includes the preserved pre-existing local engine-config and camera-preset edits; those edits are excluded from this asset commit. Scenery remains viewer-side.",
    "views": views,
}
index_path = RUNTIME / "goal53-polygonal-apron-capture-index.json"
index_path.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")

evaluation = {
    "status": "VISUAL_GATE_BLOCKED",
    "source_commit": head,
    "runtime": manifest["runtime"],
    "capture_index": index_path.relative_to(ROOT).as_posix(),
    "simulator_authority_preserved": True,
    "simulator_sources_or_scenario_changed": False,
    "kauo_status": "DATA_BLOCKED",
    "zero_spend": True,
    "summary": {
        "required_views": len(EXPECTED),
        "captured_views": len(views),
        "all_views_1920x1200": all(view["resolution"] == "1920x1200" for view in views),
        "all_views_have_live_simulator_state": all(view["simulation_state_captured"] for view in views),
        "all_sampled_long_frame_counts_zero": all(value == 0 for value in stalls),
        "sampled_fps_min": min(fps),
        "sampled_fps_max": max(fps),
        "all_reference_samples_at_least_45_fps": all(value >= 45.0 for value in fps),
    },
    "visual_review": {
        "simulator_footprint_surfaces_render_in_packaged_runtime": True,
        "airport_wide_visual_gate_passed": False,
        "remaining_deficiencies": [
            "apron and taxiway still show a conspicuous repeated texture pattern",
            "overview remains mostly empty with broad grass gaps between operational surfaces",
            "GSE close-up remains stylized and below production realism",
            "aircraft low-angle and service compositions still have visible presentation defects",
            "airport dressing and building scale remain insufficient for the requested polished commercial-simulator bar",
        ],
    },
    "acceptance": {
        "polygonal_surface_rendering_fixed": True,
        "45_fps_requirement_passed": all(value >= 45.0 for value in fps),
        "airport_wide_production_visual_bar_passed": False,
        "goal_complete": False,
    },
}
evaluation_path = RUNTIME / "goal53-polygonal-apron-evaluation.json"
evaluation_path.write_text(json.dumps(evaluation, indent=2) + "\n", encoding="utf-8")
print(json.dumps(evaluation, indent=2))
