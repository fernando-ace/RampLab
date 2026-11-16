"""Hash and evaluate focused packaged-runtime pavement captures."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PREFIX = "goal53-concrete-projection-00012-contrast-"
VIEWS = (("airport-overview", "Airport Overview"), ("apron-operation", "Apron"))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


source_commit = subprocess.check_output(
    ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
).strip()
package_log = ROOT / "evidence/goal53/runtime/goal53-concrete-projection-00012-contrast-package.log"
package_log_text = package_log.read_text(encoding="utf-8-sig", errors="replace")
package_log_text = "\n".join(line.rstrip() for line in package_log_text.splitlines()) + "\n"
package_log.write_text(package_log_text, encoding="utf-8", newline="\n")
capture_records = []
for view_id, camera in VIEWS:
    image = ROOT / "evidence/goal53/after" / f"{PREFIX}{view_id}.png"
    log = ROOT / "evidence/goal53/runtime" / f"{PREFIX}{view_id}.log"
    if not image.is_file() or not log.is_file():
        raise RuntimeError(f"Missing packaged capture: {view_id}")
    log_text = log.read_text(encoding="utf-8-sig", errors="replace")
    # Unreal appends trailing spaces to routine log lines; normalize only line
    # endings/trailing whitespace so the archived evidence passes diff checks.
    log_text = "\n".join(line.rstrip() for line in log_text.splitlines()) + "\n"
    log.write_text(log_text, encoding="utf-8", newline="\n")
    header = image.read_bytes()[:24]
    if header[:8] != b"\x89PNG\r\n\x1a\n":
        raise RuntimeError(f"Invalid PNG: {image}")
    dimensions = f"{int.from_bytes(header[16:20], 'big')}x{int.from_bytes(header[20:24], 'big')}"
    if dimensions != "1920x1200":
        raise RuntimeError(f"Unexpected resolution for {view_id}: {dimensions}")
    if f"Camera preset applied: name='{camera}'" not in log_text:
        raise RuntimeError(f"Expected camera not applied: {view_id}")
    fps = [float(item) for item in re.findall(r"approximate_fps=([0-9.]+)", log_text)]
    stalls = [int(item) for item in re.findall(r"frames_over_500ms=([0-9]+)", log_text)]
    live_state = "Goal 52 screenshot state:" in log_text
    if not fps or not stalls or not live_state:
        raise RuntimeError(f"Missing runtime evidence for {view_id}")
    capture_records.append({
        "id": view_id,
        "camera": camera,
        "image": image.relative_to(ROOT).as_posix(),
        "image_sha256": sha256(image),
        "resolution": dimensions,
        "runtime_log": log.relative_to(ROOT).as_posix(),
        "runtime_log_sha256": sha256(log),
        "simulation_state_captured": live_state,
        "fps_samples_observed": fps,
        "frames_over_500ms_samples": stalls,
    })

index = {
    "source_commit": source_commit,
    "runtime": "packaged Win64 Development game",
    "requested_resolution": "1920x1200",
    "package_build_log": "evidence/goal53/runtime/goal53-concrete-projection-00012-contrast-package.log",
    "package_build_log_sha256": sha256(package_log),
    "material": {
        "concrete_texture": "tools/goal53/assets/pavement/original-ramp-lab-concrete/albedo.png",
        "license": "Original RampLab project-owned procedural image",
        "world_uv_per_centimeter": 0.00012,
        "surface_texture_strength": 0.55,
    },
    "working_tree_note": "Package includes this material edit and pre-existing local camera/config edits; those local edits are not included in the material commit.",
    "log_normalization": "Packaged build and runtime logs are normalized by removing trailing line whitespace and using UTF-8 LF; log content is otherwise preserved.",
    "views": capture_records,
}
(ROOT / "evidence/goal53/runtime/goal53-concrete-projection-00012-contrast-capture-index.json").write_text(
    json.dumps(index, indent=2) + "\n", encoding="utf-8"
)
fps = [sample for record in capture_records for sample in record["fps_samples_observed"]]
stalls = [sample for record in capture_records for sample in record["frames_over_500ms_samples"]]
evaluation = {
    "status": "FOCUSED_SPOTCHECK_ONLY",
    "source_commit": source_commit,
    "capture_index": "evidence/goal53/runtime/goal53-concrete-projection-00012-contrast-capture-index.json",
    "summary": {
        "captured_views": len(capture_records),
        "all_views_1920x1200": all(record["resolution"] == "1920x1200" for record in capture_records),
        "all_views_have_live_simulator_state": all(record["simulation_state_captured"] for record in capture_records),
        "all_sampled_long_frame_counts_zero": all(value == 0 for value in stalls),
        "sampled_fps_min": min(fps),
        "sampled_fps_max": max(fps),
        "all_samples_at_least_45_fps": all(value >= 45.0 for value in fps),
    },
    "visual_review": {
        "slab_scale_texture_repeat_reduced": True,
        "apron_material_is_still_simple": True,
        "airport_wide_visual_gate_evaluated": False,
        "goal_complete": False,
    },
}
(ROOT / "evidence/goal53/runtime/goal53-concrete-projection-00012-contrast-evaluation.json").write_text(
    json.dumps(evaluation, indent=2) + "\n", encoding="utf-8"
)
print(json.dumps(evaluation, indent=2))
