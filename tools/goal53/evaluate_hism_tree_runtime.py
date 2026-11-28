"""Index and assess the packaged HISM tree-rendering candidate."""
from __future__ import annotations

import csv
import hashlib
import json
import re
import struct
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
LABEL = "goal53-hism-tree-20261128"
TRACE_LABEL = "goal53-hism-tree-insights-20261128"
PACKAGE = ROOT / "artifacts/goal53-hism-tree-visibility-20261128/Windows/RampLabViewer"
RUNTIME = ROOT / "evidence/goal53/runtime"
IMAGES = ROOT / "evidence/goal53/after"
OUTPUT = RUNTIME / f"{LABEL}-assessment.json"
VIEWS = (
    ("airport-overview", "Airport Overview"),
    ("apron-operation", "Apron"),
    ("active-aircraft-service", "Follow Vehicle"),
    ("taxi-operation", "Follow Aircraft"),
    ("runway-environment", "Runway"),
    ("low-angle-aircraft", "Ramp Level"),
    ("gse-focused", "Equipment Yard"),
    ("gse-fuel-truck-active", "Follow Vehicle"),
    ("gse-fuel-truck-follow-side", "Follow Vehicle"),
    ("cinematic-hero", "Cinematic"),
    ("debug-mode-proof", "Cinematic"),
    ("presentation-mode-proof", "Cinematic"),
)


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def png_dimensions(path: Path) -> tuple[int, int]:
    with path.open("rb") as stream:
        header = stream.read(24)
    if len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Invalid PNG: {path}")
    return struct.unpack(">II", header[16:24])


def runtime_view(view_id: str, camera: str, source_commit: str) -> dict[str, object]:
    image = IMAGES / f"{LABEL}-{view_id}.png"
    log = RUNTIME / f"{LABEL}-{view_id}.log"
    log_text = log.read_text(errors="replace")
    applied = [line for line in log_text.splitlines() if "Camera preset applied: name='" in line]
    if not applied or f"name='{camera}'" not in applied[-1]:
        raise RuntimeError(f"Wrong or missing camera for {view_id}")
    fps = [float(value) for value in re.findall(r"approximate_fps=([0-9.]+)", log_text)]
    stalls = [int(value) for value in re.findall(r"frames_over_500ms=([0-9]+)", log_text)]
    width, height = png_dimensions(image)
    return {
        "id": view_id,
        "camera": camera,
        "mode": "debug" if view_id == "debug-mode-proof" else "presentation",
        "source_commit": source_commit,
        "image": rel(image),
        "image_sha256": sha(image),
        "resolution": f"{width}x{height}",
        "runtime_log": rel(log),
        "runtime_log_sha256": sha(log),
        "simulation_state_captured": "Goal 52 screenshot state:" in log_text,
        "fps_samples_observed": fps,
        "frames_over_500ms_samples": stalls,
    }


def frame_stats(path: Path) -> dict[str, float]:
    with path.open(newline="", encoding="utf-8-sig") as stream:
        rows = csv.DictReader(stream)
        frame = next(row for row in rows if row["Name"] == "Frame")
    average_s = float(frame["I.Avg"])
    median_s = float(frame["I.Med"])
    return {
        "samples": float(frame["Count"]),
        "average_frame_ms": average_s * 1000.0,
        "median_frame_ms": median_s * 1000.0,
        "maximum_frame_ms": float(frame["I.Max"]) * 1000.0,
        "fps_from_average_frame_time": 1.0 / average_s if average_s > 0 else None,
        "fps_from_median_frame_time": 1.0 / median_s if median_s > 0 else None,
    }


def main() -> None:
    source_commit = __import__("subprocess").check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    ).strip()
    views = [runtime_view(view_id, camera, source_commit) for view_id, camera in VIEWS]
    fps = [sample for view in views for sample in view["fps_samples_observed"]]
    stalls = [sample for view in views for sample in view["frames_over_500ms_samples"]]
    overview_log = (RUNTIME / f"{LABEL}-airport-overview.log").read_text(errors="replace")
    environment_lines = [line for line in overview_log.splitlines()
                         if "Demo Airport environment built from simulator design:" in line]
    if not environment_lines:
        raise RuntimeError("Airport environment telemetry missing from Overview runtime")
    telemetry = environment_lines[-1]
    tree_count = re.search(r"tree_instances=(\d+)", telemetry)
    box_counts = re.search(r"box_batches=(\d+) box_instances=(\d+)", telemetry)
    if not tree_count or "tree_instance_component=HISM" not in telemetry or not box_counts:
        raise RuntimeError("Expected tree/box instance telemetry is missing")

    trace_index_path = RUNTIME / f"{TRACE_LABEL}-index.json"
    trace_index = json.loads(trace_index_path.read_text(encoding="utf-8"))
    trace_path = ROOT / trace_index["trace"]
    gpu = frame_stats(RUNTIME / f"{TRACE_LABEL}-gpu-warm-stats.csv")
    cpu = frame_stats(RUNTIME / f"{TRACE_LABEL}-cpu-warm-stats.csv")
    baseline_gpu = frame_stats(RUNTIME / "goal53-static-box-batching-insights-20261128-gpu-warm-stats.csv")
    payload = []
    for path in (PACKAGE / "Binaries/Win64/RampLabViewer.exe",
                 PACKAGE / "Content/Paks/RampLabViewer-Windows.pak",
                 PACKAGE / "Content/Paks/RampLabViewer-Windows.ucas",
                 PACKAGE / "Content/Paks/RampLabViewer-Windows.utoc"):
        payload.append({"path": rel(path), "bytes": path.stat().st_size, "sha256": sha(path)})

    minimum_fps = min(fps)
    assessment = {
        "source_commit": source_commit,
        "runtime": "Packaged Win64 Development game",
        "package_payload": payload,
        "package_build_log": {
            "path": "evidence/goal53/runtime/goal53-hism-tree-package-20261128.log",
            "sha256": sha(RUNTIME / "goal53-hism-tree-package-20261128.log"),
        },
        "editor_build_log": {
            "path": "evidence/goal53/runtime/goal53-hism-tree-editor-build-20261128.log",
            "sha256": sha(RUNTIME / "goal53-hism-tree-editor-build-20261128.log"),
        },
        "trace": {
            "path": rel(trace_path),
            "sha256": trace_index["trace_sha256"],
            "bytes": trace_path.stat().st_size,
            "image": trace_index["image"],
            "capture_seconds": trace_index["recording_seconds"],
            "warm_interval_seconds": [15, 34],
            "gpu_frame": gpu,
            "cpu_frame": cpu,
            "previous_static_ism_gpu_frame": baseline_gpu,
            "gpu_average_frame_time_improvement_percent": round(
                (1.0 - gpu["average_frame_ms"] / baseline_gpu["average_frame_ms"]) * 100.0, 2),
            "csv_exports": [
                {"path": rel(RUNTIME / f"{TRACE_LABEL}-{suffix}.csv"),
                 "sha256": sha(RUNTIME / f"{TRACE_LABEL}-{suffix}.csv")}
                for suffix in ("cpu-warm-stats", "gpu-warm-stats", "threads", "timers")
            ],
        },
        "summary": {
            "views_captured": len(views),
            "all_views_1920x1200": all(view["resolution"] == "1920x1200" for view in views),
            "all_views_have_live_simulator_state": all(view["simulation_state_captured"] for view in views),
            "reference_fps_min": minimum_fps,
            "reference_fps_max": max(fps),
            "fixed_views_all_at_least_45_fps": minimum_fps >= 45.0,
            "sampled_frames_over_500ms_zero": bool(stalls) and max(stalls) == 0,
            "tree_mesh": "SM_PolyHavenTreeSmall02Impostor",
            "tree_component_type": "HISM",
            "tree_instances": int(tree_count.group(1)),
            "box_batches": int(box_counts.group(1)),
            "box_instances": int(box_counts.group(2)),
            "warmed_overview_gpu_average_fps": gpu["fps_from_average_frame_time"],
            "warmed_overview_gpu_median_fps": gpu["fps_from_median_frame_time"],
            "warmed_overview_fps_samples": trace_index["fps_samples_observed"],
            "warmed_overview_fps_gate_pass": min(trace_index["fps_samples_observed"]) >= 45.0,
            "visual_gate_review_required": True,
            "visual_gate": "FAIL; packaged Overview and GSE remain sparse/stylized",
            "kauo_status": "DATA_BLOCKED",
            "zero_spend": True,
        },
        "views": views,
        "simulator_ctest": {
            "result": "PASS 232/232 Release, serial",
            "path": "evidence/goal53/runtime/goal53-box-batching-ctest-serial-20261128.log",
        },
        "kauo_status": "DATA_BLOCKED",
        "spend_usd": 0,
    }
    OUTPUT.write_text(json.dumps(assessment, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"assessment": rel(OUTPUT), "summary": assessment["summary"]}, indent=2))


if __name__ == "__main__":
    main()
