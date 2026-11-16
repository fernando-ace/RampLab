"""Hash and evaluate the Goal 53 polygonal pavement package captures."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "evidence/goal53/runtime"
PREFIX = "goal53-polygonal-apron-material-20261116-"
EXPECTED = [
    "airport-overview", "apron-operation", "active-aircraft-service", "taxi-operation",
    "runway-environment", "low-angle-aircraft", "gse-focused", "gse-fuel-truck-active",
    "gse-fuel-truck-follow-side", "cinematic-hero", "debug-mode-proof", "presentation-mode-proof",
]
CAMERAS = {
    "airport-overview": "Airport Overview",
    "apron-operation": "Apron",
    "active-aircraft-service": "Follow Vehicle",
    "taxi-operation": "Follow Aircraft",
    "runway-environment": "Runway",
    "low-angle-aircraft": "Ramp Level",
    "gse-focused": "Equipment Yard",
    "gse-fuel-truck-active": "Follow Vehicle",
    "gse-fuel-truck-follow-side": "Follow Vehicle",
    "cinematic-hero": "Cinematic",
    "debug-mode-proof": "Cinematic",
    "presentation-mode-proof": "Cinematic",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


source_commit = sys.argv[1] if len(sys.argv) > 1 else subprocess.check_output(
    ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
).strip()
subprocess.run(["git", "cat-file", "-e", f"{source_commit}^{{commit}}"], cwd=ROOT, check=True)

views = []
for view_id in EXPECTED:
    image_path = ROOT / "evidence/goal53/after" / f"{PREFIX}{view_id}.png"
    log_path = RUNTIME / f"{PREFIX}{view_id}.log"
    if not image_path.is_file() or not log_path.is_file():
        raise RuntimeError(f"Missing packaged evidence for {view_id}")
    log_text = log_path.read_text(encoding="utf-8", errors="replace")
    camera = CAMERAS[view_id]
    if f"Camera preset applied: name='{camera}'" not in log_text:
        raise RuntimeError(f"Expected camera was not applied for {view_id}")
    with image_path.open("rb") as stream:
        header = stream.read(24)
    if header[:8] != b"\x89PNG\r\n\x1a\n":
        raise RuntimeError(f"Invalid PNG: {image_path}")
    width = int.from_bytes(header[16:20], "big")
    height = int.from_bytes(header[20:24], "big")
    fps = [float(value) for value in re.findall(r"approximate_fps=([0-9.]+)", log_text)]
    stalls = [int(value) for value in re.findall(r"frames_over_500ms=([0-9]+)", log_text)]
    view = {
        "id": view_id,
        "camera": camera,
        "mode": "debug" if view_id == "debug-mode-proof" else "presentation",
        "source_commit": source_commit,
        "image": image_path.relative_to(ROOT).as_posix(),
        "image_sha256": sha256(image_path),
        "resolution": f"{width}x{height}",
        "runtime_log": log_path.relative_to(ROOT).as_posix(),
        "runtime_log_sha256": sha256(log_path),
        "simulation_state_captured": "Goal 52 screenshot state:" in log_text,
        "fps_samples_observed": fps,
        "frames_over_500ms_samples": stalls,
    }
    if view["resolution"] != "1920x1200" or not view["simulation_state_captured"] or not fps or not stalls:
        raise RuntimeError(f"Missing packaged runtime proof for {view_id}")
    views.append(view)

fps = [sample for view in views for sample in view["fps_samples_observed"]]
stalls = [sample for view in views for sample in view["frames_over_500ms_samples"]]
index = {
    "source_commit": source_commit,
    "runtime": "packaged Win64 Development game",
    "requested_resolution": "1920x1200",
    "packaged_executable": "unreal/RampLabViewer/Intermediate/goal53-polygonal-apron-material-package/Windows/RampLabViewer.exe",
    "build_log": "evidence/goal53/runtime/goal53-polygonal-apron-material-package.log",
    "capture_note": "Actual packaged Win64 Development runtime with live simulator state. Package includes the preserved pre-existing local engine-config and camera-preset edits; those edits are excluded from this asset commit. Scenery remains viewer-side.",
    "views": views,
}
index_path = RUNTIME / "goal53-polygonal-apron-capture-index.json"
index_path.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")

evaluation = {
    "status": "VISUAL_GATE_BLOCKED",
    "source_commit": source_commit,
    "runtime": "packaged Win64 Development game",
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
