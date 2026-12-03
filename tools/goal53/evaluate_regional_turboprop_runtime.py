"""Index packaged runtime evidence for the CC0 regional turboprop variant."""
from __future__ import annotations

import hashlib
import json
import re
import struct
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LABEL = "goal53-regional-turboprop-active-20261116"
PACKAGE = ROOT / "unreal/RampLabViewer/Intermediate/goal53-regional-turboprop-active-package/Windows/RampLabViewer.exe"
PACKAGE_LOG = ROOT / "evidence/goal53/runtime/goal53-regional-turboprop-active-package.log"
VIEWS = (
    ("airport-overview", "Airport Overview"), ("apron-operation", "Apron"),
    ("active-aircraft-service", "Follow Vehicle"), ("taxi-operation", "Follow Aircraft"),
    ("runway-environment", "Runway"), ("low-angle-aircraft", "Ramp Level"),
    ("gse-focused", "Equipment Yard"), ("gse-fuel-truck-active", "Follow Vehicle"),
    ("gse-fuel-truck-follow-side", "Follow Vehicle"), ("cinematic-hero", "Cinematic"),
    ("debug-mode-proof", "Cinematic"), ("presentation-mode-proof", "Cinematic"),
)

def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()

if not PACKAGE.is_file() or "BUILD SUCCESSFUL" not in PACKAGE_LOG.read_text(encoding="utf-8", errors="replace"):
    raise RuntimeError("Packaged executable or successful package-build evidence is missing")
source_commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
views = []
for view_id, camera in VIEWS:
    image = ROOT / "evidence/goal53/after" / f"{LABEL}-{view_id}.png"
    log = ROOT / "evidence/goal53/runtime" / f"{LABEL}-{view_id}.log"
    if not image.is_file() or not log.is_file():
        raise RuntimeError(f"Missing packaged capture for {view_id}")
    header = image.read_bytes()[:24]
    if header[:8] != b"\x89PNG\r\n\x1a\n":
        raise RuntimeError(f"Invalid PNG: {image}")
    width, height = struct.unpack(">II", header[16:24])
    log_text = log.read_text(encoding="utf-8", errors="replace")
    if f"Camera preset applied: name='{camera}'" not in log_text:
        raise RuntimeError(f"Wrong camera in {view_id}")
    fps = [float(x) for x in re.findall(r"approximate_fps=([0-9.]+)", log_text)]
    stalls = [int(x) for x in re.findall(r"frames_over_500ms=([0-9]+)", log_text)]
    live = "Goal 52 screenshot state:" in log_text
    if not fps or not stalls or not live:
        raise RuntimeError(f"Missing FPS/stall/live-state evidence in {view_id}")
    variant = "Synthetic aircraft visual variant: id=1 flight=AX101 mesh=CC0RegionalTurboprop" in log_text
    views.append({
        "id": view_id, "camera": camera,
        "image": image.relative_to(ROOT).as_posix(), "image_sha256": sha256(image),
        "resolution": f"{width}x{height}",
        "runtime_log": log.relative_to(ROOT).as_posix(), "runtime_log_sha256": sha256(log),
        "simulation_state_captured": live, "regional_turboprop_selected": variant,
        "fps_samples_observed": fps, "frames_over_500ms_samples": stalls,
    })

fps_samples = [sample for view in views for sample in view["fps_samples_observed"]]
stall_samples = [sample for view in views for sample in view["frames_over_500ms_samples"]]
index = {
    "source_commit": source_commit,
    "runtime": "Packaged Win64 Development game",
    "package": PACKAGE.relative_to(ROOT).as_posix(), "package_sha256": sha256(PACKAGE),
    "package_build_log": PACKAGE_LOG.relative_to(ROOT).as_posix(),
    "requested_resolution": "1920x1200",
    "working_tree_build_note": "Package includes the viewer-only mesh selector and pre-existing local overview-camera and engine-config edits; simulator and scenario source is unchanged.",
    "views": views,
}
index_path = ROOT / "evidence/goal53/runtime" / f"{LABEL}-capture-index.json"
index_path.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
evaluation = {
    "status": "AIRCRAFT_VARIANT_RUNTIME_PASS_VISUAL_AND_FPS_GATES_FAIL",
    "capture_index": index_path.relative_to(ROOT).as_posix(),
    "summary": {
        "capture_count": len(views),
        "all_views_1920x1200": all(v["resolution"] == "1920x1200" for v in views),
        "all_views_have_live_simulator_state": all(v["simulation_state_captured"] for v in views),
        "variant_selected_in_overview_service_taxi": all(v["regional_turboprop_selected"] for v in views if v["id"] in {"airport-overview", "active-aircraft-service", "taxi-operation"}),
        "fps_sample_count": len(fps_samples), "fps_min": min(fps_samples), "fps_max": max(fps_samples),
        "all_samples_meet_45_fps": all(x >= 45.0 for x in fps_samples),
        "all_sampled_frames_over_500ms_zero": all(x == 0 for x in stall_samples),
        "kauo_status": "DATA_BLOCKED",
    },
    "visual_review": {
        "aircraft_fleet_variety": "Improved by a distinct CC0 turboprop visual variant for AX101; no aircraft type is added to simulator data.",
        "airport_composition": "FAIL; broad empty grass areas and disconnected pavement remain.",
        "pavement_material_quality": "FAIL; apron grid repetition and low-detail material remain obvious.",
        "gse_quality": "FAIL; project-owned tractor and trailers still read as simplified at the yard view.",
        "portfolio_view_count": "FAIL; fewer than three inspected views meet the original bar.",
        "human_asset_action_required": False,
    },
    "simulator_authority": "Only viewer-side mesh selection changed. Identity, position, heading, state, and movement remain sourced from C++ simulator snapshots; no simulator or scenario files changed.",
    "cesium_for_unreal": "Available locally, version 2.29.1, Apache-2.0.",
}
(ROOT / "evidence/goal53/runtime" / f"{LABEL}-evaluation.json").write_text(json.dumps(evaluation, indent=2) + "\n", encoding="utf-8")
print(json.dumps(evaluation, indent=2))
