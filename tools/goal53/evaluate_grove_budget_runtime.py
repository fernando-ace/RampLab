"""Hash a focused packaged-runtime check for the synthetic airport tree budget."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "evidence/goal53/runtime"
PREFIX = "goal53-grove-budget-450-"
VIEW_IDS = ("airport-overview", "apron-operation", "active-aircraft-service", "gse-focused")
CAMERAS = {
    "airport-overview": "Airport Overview",
    "apron-operation": "Apron",
    "active-aircraft-service": "Follow Vehicle",
    "gse-focused": "Equipment Yard",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def normalize_log(path: Path) -> str:
    content = path.read_text(encoding="utf-8-sig", errors="replace")
    content = "\n".join(line.rstrip() for line in content.splitlines()) + "\n"
    path.write_text(content, encoding="utf-8", newline="\n")
    return content


source_commit = subprocess.check_output(
    ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
).strip()
package_log = RUNTIME / f"{PREFIX}package.log"
package_log_text = normalize_log(package_log)
if "BUILD SUCCESSFUL" not in package_log_text:
    raise RuntimeError("The packaged build did not report success")
package = ROOT / "unreal/RampLabViewer/Intermediate/goal53-grove-budget-450-package/Windows/RampLabViewer.exe"
if not package.is_file():
    raise FileNotFoundError(package)

views = []
for view_id in VIEW_IDS:
    image = ROOT / "evidence/goal53/after" / f"{PREFIX}{view_id}.png"
    log = RUNTIME / f"{PREFIX}{view_id}.log"
    if not image.is_file() or not log.is_file():
        raise RuntimeError(f"Missing package capture for {view_id}")
    log_text = normalize_log(log)
    header = image.read_bytes()[:24]
    if header[:8] != b"\x89PNG\r\n\x1a\n":
        raise RuntimeError(f"Invalid PNG: {image}")
    resolution = f"{int.from_bytes(header[16:20], 'big')}x{int.from_bytes(header[20:24], 'big')}"
    if resolution != "1920x1200":
        raise RuntimeError(f"Unexpected resolution for {view_id}: {resolution}")
    if f"Camera preset applied: name='{CAMERAS[view_id]}'" not in log_text:
        raise RuntimeError(f"Camera preset did not apply for {view_id}")
    fps = [float(value) for value in re.findall(r"approximate_fps=([0-9.]+)", log_text)]
    stalls = [int(value) for value in re.findall(r"frames_over_500ms=([0-9]+)", log_text)]
    if not fps or not stalls or "Goal 52 screenshot state:" not in log_text:
        raise RuntimeError(f"Missing live runtime evidence for {view_id}")
    tree_counts = [int(value) for value in re.findall(r"tree_instances=([0-9]+)", log_text)]
    if not tree_counts or tree_counts[-1] != 437:
        raise RuntimeError(f"Unexpected placed tree count for {view_id}: {tree_counts}")
    views.append({
        "id": view_id,
        "camera": CAMERAS[view_id],
        "image": image.relative_to(ROOT).as_posix(),
        "image_sha256": sha256(image),
        "resolution": resolution,
        "runtime_log": log.relative_to(ROOT).as_posix(),
        "runtime_log_sha256": sha256(log),
        "simulation_state_captured": True,
        "tree_instances_placed": tree_counts[-1],
        "fps_samples_observed": fps,
        "frames_over_500ms_samples": stalls,
    })

warm_image = ROOT / "evidence/goal53/after/goal53-grove-budget-450-warmed30-airport-overview.png"
warm_log = RUNTIME / "goal53-grove-budget-450-warmed30-airport-overview.log"
warm_text = normalize_log(warm_log)
if not warm_image.is_file() or "Goal 52 screenshot state:" not in warm_text:
    raise RuntimeError("Missing warmed overview package evidence")
warm_header = warm_image.read_bytes()[:24]
warm_fps = [float(value) for value in re.findall(r"approximate_fps=([0-9.]+)", warm_text)]
warm_stalls = [int(value) for value in re.findall(r"frames_over_500ms=([0-9]+)", warm_text)]
if warm_header[:8] != b"\x89PNG\r\n\x1a\n" or not warm_fps or not warm_stalls:
    raise RuntimeError("Invalid warmed overview evidence")
warm = {
    "image": warm_image.relative_to(ROOT).as_posix(),
    "image_sha256": sha256(warm_image),
    "runtime_log": warm_log.relative_to(ROOT).as_posix(),
    "runtime_log_sha256": sha256(warm_log),
    "resolution": f"{int.from_bytes(warm_header[16:20], 'big')}x{int.from_bytes(warm_header[20:24], 'big')}",
    "fps_samples_observed": warm_fps,
    "frames_over_500ms_samples": warm_stalls,
}

index = {
    "source_commit": source_commit,
    "runtime": "packaged Win64 Development game",
    "requested_resolution": "1920x1200",
    "package": package.relative_to(ROOT).as_posix(),
    "package_sha256": sha256(package),
    "package_build_log": package_log.relative_to(ROOT).as_posix(),
    "package_build_log_sha256": sha256(package_log),
    "working_tree_source": "unreal/RampLabViewer/Source/RampLabIntegration/Private/RampLabAirportEnvironment.cpp",
    "working_tree_source_sha256": sha256(ROOT / "unreal/RampLabViewer/Source/RampLabIntegration/Private/RampLabAirportEnvironment.cpp"),
    "tree_budget_candidate": 450,
    "placement_filter_result": 437,
    "baseline_tree_instances": 1746,
    "note": "Package used the 450 candidate with the preserved local camera/config working-tree edits. Tree dressing is static, non-colliding, and remains derived from the synthetic viewer environment; no simulator or scenario code changed.",
    "log_normalization": "Build and runtime logs have trailing line whitespace removed and UTF-8 LF line endings; other content is preserved.",
    "views": views,
    "warmed_30_second_overview": warm,
}
index_path = RUNTIME / "goal53-grove-budget-450-capture-index.json"
index_path.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")

all_fps = [value for view in views for value in view["fps_samples_observed"]]
all_fps.extend(warm_fps)
all_stalls = [value for view in views for value in view["frames_over_500ms_samples"]]
all_stalls.extend(warm_stalls)
evaluation = {
    "status": "FOCUSED_RUNTIME_IMPROVEMENT_GATES_STILL_FAIL",
    "source_commit": source_commit,
    "capture_index": index_path.relative_to(ROOT).as_posix(),
    "paired_baseline_fps": {
        "airport-overview": {"baseline": 36.1, "tree_budget_450": views[0]["fps_samples_observed"]},
        "apron-operation": {"baseline": 40.2, "tree_budget_450": views[1]["fps_samples_observed"]},
        "active-aircraft-service": {"baseline": 37.5, "tree_budget_450": views[2]["fps_samples_observed"]},
        "gse-focused": {"baseline": 37.9, "tree_budget_450": views[3]["fps_samples_observed"]},
    },
    "summary": {
        "captured_required_views": len(views),
        "all_views_1920x1200": all(view["resolution"] == "1920x1200" for view in views),
        "all_views_have_live_simulator_state": all(view["simulation_state_captured"] for view in views),
        "all_sampled_long_frame_counts_zero": all(value == 0 for value in all_stalls),
        "focused_fps_min": min(value for view in views for value in view["fps_samples_observed"]),
        "focused_fps_max": max(value for view in views for value in view["fps_samples_observed"]),
        "warmed_30s_fps_min": min(warm_fps),
        "warmed_30s_fps_max": max(warm_fps),
        "all_reference_samples_at_least_45_fps": all(value >= 45.0 for value in all_fps),
        "tree_instance_reduction_percent": round((1 - 437 / 1746) * 100, 1),
    },
    "visual_review": {
        "airport_tree_density_reduced": True,
        "repeated_tree_canopy_silhouettes_remain": True,
        "airport_wide_visual_gate_passed": False,
        "goal_complete": False,
    },
}
evaluation_path = RUNTIME / "goal53-grove-budget-450-evaluation.json"
evaluation_path.write_text(json.dumps(evaluation, indent=2) + "\n", encoding="utf-8")
print(json.dumps(evaluation, indent=2))
