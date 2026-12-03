"""Index and evaluate the two packaged views for the apron contrast iteration."""
from __future__ import annotations

import hashlib
import json
import re
import struct
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LABEL = "goal53-apron-pbr-contrast"
PACKAGE = ROOT / "unreal/RampLabViewer/Intermediate/goal53-apron-pbr-contrast-package/Windows/RampLabViewer.exe"
BUILD_LOG = ROOT / "evidence/goal53/runtime/goal53-apron-pbr-contrast-package.log"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


if not PACKAGE.is_file() or "BUILD SUCCESSFUL" not in BUILD_LOG.read_text(encoding="utf-8", errors="replace"):
    raise RuntimeError("Successful packaged build and executable are required")

views = []
for view_id, camera in (("airport-overview", "Airport Overview"), ("apron-operation", "Apron")):
    image = ROOT / "evidence/goal53/after" / f"{LABEL}-{view_id}.png"
    log = ROOT / "evidence/goal53/runtime" / f"{LABEL}-{view_id}.log"
    if not image.is_file() or not log.is_file():
        raise RuntimeError(f"Missing packaged evidence for {view_id}")
    with image.open("rb") as stream:
        header = stream.read(24)
    if header[:8] != b"\x89PNG\r\n\x1a\n":
        raise RuntimeError(f"Invalid PNG: {image}")
    width, height = struct.unpack(">II", header[16:24])
    text = log.read_text(encoding="utf-8", errors="replace")
    if f"Camera preset applied: name='{camera}'" not in text or "Goal 52 screenshot state:" not in text:
        raise RuntimeError(f"Missing expected packaged camera or live state in {view_id}")
    fps = [float(value) for value in re.findall(r"approximate_fps=([0-9.]+)", text)]
    stalls = [int(value) for value in re.findall(r"frames_over_500ms=([0-9]+)", text)]
    if not fps or not stalls:
        raise RuntimeError(f"Missing performance samples in {view_id}")
    views.append({
        "id": view_id,
        "camera": camera,
        "image": image.relative_to(ROOT).as_posix(),
        "image_sha256": sha(image),
        "resolution": f"{width}x{height}",
        "runtime_log": log.relative_to(ROOT).as_posix(),
        "runtime_log_sha256": sha(log),
        "simulation_state_captured": True,
        "fps_samples_observed": fps,
        "frames_over_500ms_samples": stalls,
    })

fps_values = [value for view in views for value in view["fps_samples_observed"]]
stall_values = [value for view in views for value in view["frames_over_500ms_samples"]]
index = {
    "source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
    "runtime": "Packaged Win64 Development game",
    "package": PACKAGE.relative_to(ROOT).as_posix(),
    "package_sha256": sha(PACKAGE),
    "package_build_log": BUILD_LOG.relative_to(ROOT).as_posix(),
    "working_tree_build_note": "Package includes the 55% CC0 concrete albedo blend and pre-existing local camera, engine-config, and runtime-config edits. Simulator and scenario sources are unchanged.",
    "material": {"asset": "/Game/Goal53/Materials/M_RampLabApronConcretePBR", "source": "Poly Haven Concrete Floor 01", "license": "CC0 1.0 Universal", "albedo_blend": 0.55, "physical_tile_width_m": 2},
    "views": views,
}
index_path = ROOT / "evidence/goal53/runtime" / f"{LABEL}-capture-index.json"
index_path.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
evaluation = {
    "status": "APRON_CONTRAST_IMPROVED_SPOTCHECK_ONLY_GOAL53_GATES_FAIL",
    "capture_index": index_path.relative_to(ROOT).as_posix(),
    "summary": {
        "captured_views": len(views),
        "all_views_1920x1200": all(view["resolution"] == "1920x1200" for view in views),
        "all_views_have_live_simulator_state": all(view["simulation_state_captured"] for view in views),
        "fps_sample_count": len(fps_values),
        "fps_min": min(fps_values),
        "fps_max": max(fps_values),
        "all_samples_at_least_45_fps": all(value >= 45 for value in fps_values),
        "all_sampled_frames_over_500ms_zero": all(value == 0 for value in stall_values),
    },
    "visual_review": {
        "apron_grid": "The inspected synthetic apron shows continuous concrete without the earlier prominent square grid.",
        "pavement_material": "Raising the CC0 albedo blend to 55% adds visible fine aggregate texture; broad-scale wear and patch variation remain limited.",
        "airport_composition": "FAIL; the packaged overview still has broad empty areas and sparse airport infrastructure.",
        "portfolio_quality": "FAIL; this two-view spotcheck does not satisfy the three-view portfolio gate.",
        "human_asset_action_required": False,
    },
    "simulator_authority": "Viewer-side apron material parameter only; simulator geometry, identity, routing, movement, and scenario sources are unchanged.",
    "kauo_status": "DATA_BLOCKED",
    "cesium_for_unreal": "Available locally, version 2.29.1, Apache-2.0",
}
evaluation_path = ROOT / "evidence/goal53/runtime" / f"{LABEL}-evaluation.json"
evaluation_path.write_text(json.dumps(evaluation, indent=2) + "\n", encoding="utf-8")
print(json.dumps(evaluation, indent=2))
