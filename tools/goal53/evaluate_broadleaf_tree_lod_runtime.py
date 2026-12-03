"""Validate packaged runtime evidence for the three-LOD tree mesh import."""
from __future__ import annotations

import hashlib
import json
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "evidence/goal53/runtime"
PACKAGE = ROOT / "unreal/RampLabViewer/Intermediate/goal53-tree-lod-450-multilod-package/Windows/RampLabViewer.exe"
PACKAGE_LOG = RUNTIME / "goal53-tree-lod-450-multilod-package.log"
IMPORT_LOG = RUNTIME / "goal53-broadleaf-lods-import-retry.log"
LABEL = "goal53-tree-lod-450-multilod"
VIEWS = (
    ("airport-overview", "Airport Overview"),
    ("apron-operation", "Apron"),
    ("active-aircraft-service", "Follow Vehicle"),
    ("gse-focused", "Equipment Yard"),
)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def png_size(path: Path) -> str:
    raw = path.read_bytes()[:24]
    if raw[:8] != b"\x89PNG\r\n\x1a\n":
        raise RuntimeError(f"Invalid PNG: {path}")
    return f"{struct.unpack('>I', raw[16:20])[0]}x{struct.unpack('>I', raw[20:24])[0]}"


def read_view(view_id: str, camera: str, label: str = LABEL) -> dict:
    image = ROOT / f"evidence/goal53/after/{label}-{view_id}.png"
    log = RUNTIME / f"{label}-{view_id}.log"
    if not image.is_file() or not log.is_file():
        raise FileNotFoundError(f"Missing packaged evidence for {label}/{view_id}")
    text = log.read_text(encoding="utf-8", errors="replace")
    if f"Camera preset applied: name='{camera}'" not in text:
        raise RuntimeError(f"Wrong camera in {log}")
    if "Goal 52 screenshot state:" not in text:
        raise RuntimeError(f"Missing live simulator state in {log}")
    trees = [int(x) for x in re.findall(r"tree_instances=([0-9]+)", text)]
    if not trees or trees[-1] != 437:
        raise RuntimeError(f"Expected 437 simulator-filtered tree instances in {log}")
    fps = [float(x) for x in re.findall(r"approximate_fps=([0-9.]+)", text)]
    stalls = [int(x) for x in re.findall(r"frames_over_500ms=([0-9]+)", text)]
    if not fps or not stalls:
        raise RuntimeError(f"Missing runtime telemetry in {log}")
    return {
        "id": view_id,
        "camera": camera,
        "image": image.relative_to(ROOT).as_posix(),
        "image_sha256": sha(image),
        "resolution": png_size(image),
        "runtime_log": log.relative_to(ROOT).as_posix(),
        "runtime_log_sha256": sha(log),
        "simulation_state_captured": True,
        "tree_mesh": "SM_BroadleafTreeLOD",
        "tree_instances": trees[-1],
        "fps_samples_observed": fps,
        "frames_over_500ms_samples": stalls,
    }


if not PACKAGE.is_file() or not PACKAGE_LOG.is_file() or not IMPORT_LOG.is_file():
    raise FileNotFoundError("Missing package or import evidence")
build_text = PACKAGE_LOG.read_text(encoding="utf-8", errors="replace")
import_text = IMPORT_LOG.read_text(encoding="utf-8", errors="replace")
if "BUILD SUCCESSFUL" not in build_text:
    raise RuntimeError("Packaged Win64 build did not report success")
if "GOAL53_BROADLEAF_TREE_LODS_READY" not in import_text or "lods=3" not in import_text:
    raise RuntimeError("Static mesh import log does not prove three LODs")

views = [read_view(view_id, camera) for view_id, camera in VIEWS]
warm = read_view("airport-overview", "Airport Overview", "goal53-tree-lod-450-multilod-warmed30")
all_views = views + [warm]
fps = [value for item in all_views for value in item["fps_samples_observed"]]
stalls = [value for item in all_views for value in item["frames_over_500ms_samples"]]
source = ROOT / "unreal/RampLabViewer/Source/RampLabIntegration/Private/RampLabAirportEnvironment.cpp"
manifest = json.loads((ROOT / "tools/goal53/assets/SM_BroadleafTree_LODs.json").read_text())
evaluation = {
    "status": "THREE_LOD_IMPORT_AND_CAPTURE_PASS_FPS_AND_VISUAL_GATES_STILL_FAIL",
    "source_commit": __import__("subprocess").check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
    "working_tree_source_sha256": sha(source),
    "runtime": "packaged Win64 Development game",
    "package": PACKAGE.relative_to(ROOT).as_posix(),
    "package_sha256": sha(PACKAGE),
    "package_build_log": PACKAGE_LOG.relative_to(ROOT).as_posix(),
    "import_log": IMPORT_LOG.relative_to(ROOT).as_posix(),
    "asset_source_manifest": manifest,
    "captured_views": views,
    "warmed_30_second_overview": warm,
    "summary": {
        "targeted_capture_count": len(views),
        "all_views_1920x1200": all(item["resolution"] == "1920x1200" for item in all_views),
        "all_views_have_live_simulator_state": all(item["simulation_state_captured"] for item in all_views),
        "all_sampled_long_frame_counts_zero": bool(stalls) and all(value == 0 for value in stalls),
        "spotcheck_fps_min": min(value for item in views for value in item["fps_samples_observed"]),
        "spotcheck_fps_max": max(value for item in views for value in item["fps_samples_observed"]),
        "warmed_30s_fps_min": min(warm["fps_samples_observed"]),
        "warmed_30s_fps_max": max(warm["fps_samples_observed"]),
        "all_reference_samples_at_least_45_fps": bool(fps) and all(value >= 45.0 for value in fps),
        "simulator_sources_changed": False,
        "scenario_changed": False,
        "kauo_status": "DATA_BLOCKED",
        "goal_complete": False,
    },
    "visual_review": {
        "near_lod_0_geometry_and_material_slots_preserved": True,
        "airport_overview_composition_passed": False,
        "gse_aircraft_service_composition_passed": False,
        "assessment": "LOD silhouettes are visually consistent at overview scale; this is a performance optimization, not a production visual pass.",
    },
}
out = RUNTIME / "goal53-tree-lod-450-multilod-evaluation.json"
out.write_text(json.dumps(evaluation, indent=2) + "\n", encoding="utf-8")
print(json.dumps(evaluation, indent=2))
