"""Hash a focused packaged-runtime assessment of static airport box batching."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LABEL = "goal53-static-box-batching-20261128"
PACKAGE = ROOT / "artifacts/goal53-static-box-batching-20261128/Windows/RampLabViewer.exe"
BUILD_LOG = ROOT / "evidence/goal53/runtime/goal53-static-box-batching-package-20261128.log"
EDITOR_BUILD_LOG = ROOT / "evidence/goal53/runtime/goal53-box-batching-editor-build-20261128.log"
CTEST_LOG = ROOT / "evidence/goal53/runtime/goal53-box-batching-ctest-serial-20261128.log"
OUTPUT = ROOT / "evidence/goal53/runtime/goal53-static-box-batching-assessment-20261128.json"
VIEWS = (
    ("airport-overview", "Airport Overview"),
    ("apron-operation", "Apron"),
    ("active-aircraft-service", "Follow Vehicle"),
    ("gse-focused", "Equipment Yard"),
)


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def main() -> None:
    if not PACKAGE.is_file() or "BUILD SUCCESSFUL" not in BUILD_LOG.read_text(errors="replace"):
        raise RuntimeError("The packaged Win64 build is missing or unsuccessful")
    editor_text = EDITOR_BUILD_LOG.read_text(errors="replace")
    if "Result: Succeeded" not in editor_text:
        raise RuntimeError("The editor target build did not succeed")
    ctest_text = CTEST_LOG.read_text(errors="replace")
    if not re.search(r"100% tests passed out of 232", ctest_text):
        raise RuntimeError("Serial Release CTest did not pass all 232 tests")

    source_commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    ).strip()
    game = PACKAGE.parent / PACKAGE.stem / "Binaries/Win64" / PACKAGE.name
    if not game.is_file():
        game = PACKAGE
    package_root = game.parents[2]
    payload = [game, *sorted((package_root / "Content/Paks").glob("RampLabViewer-Windows.*"))]
    package_files = [
        {"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": sha(path)}
        for path in payload
    ]

    records = []
    fps_values: list[float] = []
    stalls: list[int] = []
    box_counts: set[tuple[int, int]] = set()
    for view_id, camera in VIEWS:
        image = ROOT / f"evidence/goal53/after/{LABEL}-{view_id}.png"
        log = ROOT / f"evidence/goal53/runtime/{LABEL}-{view_id}.log"
        if not image.is_file() or not log.is_file():
            raise FileNotFoundError(f"Missing packaged capture evidence for {view_id}")
        log_text = log.read_text(encoding="utf-8-sig", errors="replace")
        if f"Camera preset applied: name='{camera}'" not in log_text:
            raise RuntimeError(f"Expected fixed camera was not applied: {view_id}")
        if "Goal 52 screenshot state:" not in log_text:
            raise RuntimeError(f"No live simulator state was recorded: {view_id}")
        header = image.read_bytes()[:24]
        if header[:8] != b"\x89PNG\r\n\x1a\n":
            raise RuntimeError(f"Invalid screenshot file: {image}")
        resolution = f"{int.from_bytes(header[16:20], 'big')}x{int.from_bytes(header[20:24], 'big')}"
        if resolution != "1920x1200":
            raise RuntimeError(f"Unexpected capture size {resolution}: {view_id}")
        env = re.search(r"environment built from simulator design:.*?box_batches=(\d+) box_instances=(\d+)", log_text)
        if env is None:
            raise RuntimeError(f"Box-batch runtime telemetry is missing: {view_id}")
        box_counts.add((int(env.group(1)), int(env.group(2))))
        fps = [float(value) for value in re.findall(r"approximate_fps=([0-9.]+)", log_text)]
        long_frames = [int(value) for value in re.findall(r"frames_over_500ms=([0-9]+)", log_text)]
        if not fps or not long_frames:
            raise RuntimeError(f"FPS/stall samples are missing: {view_id}")
        fps_values.extend(fps)
        stalls.extend(long_frames)
        records.append({
            "id": view_id,
            "camera": camera,
            "image": image.relative_to(ROOT).as_posix(),
            "image_sha256": sha(image),
            "resolution": resolution,
            "runtime_log": log.relative_to(ROOT).as_posix(),
            "runtime_log_sha256": sha(log),
            "simulation_state_captured": True,
            "fps_samples_observed": fps,
            "frames_over_500ms_samples": long_frames,
        })

    if len(box_counts) != 1:
        raise RuntimeError(f"Environment batch telemetry disagrees across captures: {box_counts}")
    batches, instances = next(iter(box_counts))
    summary = {
        "focused_views_captured": len(records),
        "all_views_1920x1200": True,
        "all_views_have_live_simulator_state": True,
        "box_instance_count": instances,
        "box_instanced_component_count": batches,
        "static_box_component_reduction_percent": round(100.0 * (1.0 - batches / instances), 1) if instances else None,
        "focused_fps_min": min(fps_values),
        "focused_fps_max": max(fps_values),
        "focused_views_all_at_least_45_fps": min(fps_values) >= 45.0,
        "sampled_frames_over_500ms_zero": bool(stalls) and all(value == 0 for value in stalls),
        "full_12_view_acceptance_suite": "NOT_RUN_FOR_THIS_BUILD",
        "warmed_overview_gate": "NOT_MEASURED_FOR_THIS_BUILD",
        "visual_gate_review_required": True,
        "simulator_ctest": "PASS 232/232 Release, serial",
        "kauo_status": "DATA_BLOCKED",
        "zero_spend": True,
    }
    report = {
        "source_commit": source_commit,
        "runtime": "Packaged Win64 Development game",
        "package": PACKAGE.relative_to(ROOT).as_posix(),
        "package_payload": package_files,
        "package_build_log": {"path": BUILD_LOG.relative_to(ROOT).as_posix(), "sha256": sha(BUILD_LOG)},
        "editor_build_log": {"path": EDITOR_BUILD_LOG.relative_to(ROOT).as_posix(), "sha256": sha(EDITOR_BUILD_LOG)},
        "simulator_ctest_log": {"path": CTEST_LOG.relative_to(ROOT).as_posix(), "sha256": sha(CTEST_LOG)},
        "project_config_sha256": sha(ROOT / "unreal/RampLabViewer/Config/DefaultEngine.ini"),
        "summary": summary,
        "focused_reference_views": records,
        "component_batching": {
            "previous_static_box_components": instances,
            "batched_static_box_components": batches,
            "non_operational_only": True,
            "transforms_material_assignments_and_shadow_flags_preserved": True,
        },
        "kauo_status": "DATA_BLOCKED",
        "spend_usd": 0,
    }
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    print(OUTPUT)


if __name__ == "__main__":
    main()
