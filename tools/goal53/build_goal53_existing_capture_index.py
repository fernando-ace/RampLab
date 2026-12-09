"""Index complete Goal 53 captures already recorded for one package label.

This is useful after a long suite is interrupted and resumed in separate
commands. It reuses the existing capture harness' validation and hash logic,
but never launches a game for a view whose screenshot and runtime log already
exist, and never writes the shared packaged-runtime manifest.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
CAPTURE_SCRIPT = ROOT / "tools/goal53/capture_goal53_packaged_runtime.py"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executable", required=True, type=Path)
    parser.add_argument("--scenario", required=True, type=Path)
    parser.add_argument("--label", required=True)
    parser.add_argument("--rhi", choices=("default", "d3d11"), default="default")
    args = parser.parse_args()

    executable = args.executable.resolve()
    scenario = args.scenario.resolve()
    if not executable.is_file():
        parser.error(f"packaged executable not found: {executable}")
    if not scenario.is_file():
        parser.error(f"scenario not found: {scenario}")

    os.environ["RAMPLAB_CAPTURE_EXECUTABLE"] = str(executable)
    os.environ["RAMPLAB_CAPTURE_SCENARIO_FILE"] = str(scenario)
    os.environ["RAMPLAB_CAPTURE_LABEL"] = args.label
    os.environ["RAMPLAB_CAPTURE_RHI"] = args.rhi
    os.environ["RAMPLAB_CAPTURE_WRITE_SHARED_MANIFEST"] = "0"
    os.environ.setdefault("RAMPLAB_CAPTURE_NO_SOUND", "1")
    os.environ.setdefault("RAMPLAB_CAPTURE_CAMERA_DIAGNOSTICS", "0")

    spec = importlib.util.spec_from_file_location("goal53_capture_harness", CAPTURE_SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load capture harness: {CAPTURE_SCRIPT}")
    capture = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = capture
    spec.loader.exec_module(capture)
    capture.WRITE_SHARED_CAPTURE_MANIFEST = False

    commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    ).strip()
    fixed_views = [capture.capture(view, commit) for view in capture.VIEWS]
    warmed = capture.capture(
        ("warmed30-airport-overview", "Airport Overview", 35.0, False, 10.0), commit
    )

    all_views = [*fixed_views, warmed]
    fps_by_view = {
        item["id"]: min(item["fps_samples_observed"])
        for item in fixed_views if item["fps_samples_observed"]
    }
    all_fps = [
        sample for item in all_views for sample in item["fps_samples_observed"]
    ]
    all_stalls = [
        sample for item in all_views for sample in item["frames_over_500ms_samples"]
    ]
    scenario_digest = sha256(scenario)
    package_root = executable.parent
    game_binary = package_root / executable.stem / "Binaries/Win64" / executable.name
    config = ROOT / "unreal/RampLabViewer/Config/DefaultEngine.ini"
    scalability = config.parent / "DefaultScalability.ini"

    document = {
        "source_commit": commit,
        "package_source_binding": "Capture harness binds source HEAD; confirm any pre-commit build diff is committed unchanged before using this index.",
        "runtime": "Packaged Win64 Development game",
        "graphics_rhi_override": args.rhi,
        "runtime_cvars": None,
        "requested_resolution": "1920x1200",
        "scenario": str(scenario.relative_to(ROOT)).replace("\\", "/"),
        "scenario_sha256": scenario_digest,
        "package": str(executable.relative_to(ROOT)).replace("\\", "/"),
        "package_executable_sha256": sha256(executable),
        "game_binary": str(game_binary.relative_to(ROOT)).replace("\\", "/") if game_binary.is_file() else None,
        "game_binary_sha256": sha256(game_binary) if game_binary.is_file() else None,
        "project_config_sha256": sha256(config),
        "project_scalability_config_sha256": sha256(scalability),
        "complete_fixed_suite": len(fixed_views) == len(capture.VIEWS),
        "summary": {
            "view_count": len(fixed_views),
            "all_fixed_views_1920x1200": all(
                item["resolution"] == "1920x1200" for item in fixed_views
            ),
            "all_fixed_views_have_simulation_state": all(
                item["simulation_state_captured"] for item in fixed_views
            ),
            "reference_fps_min": min(all_fps) if all_fps else None,
            "reference_fps_max": max(all_fps) if all_fps else None,
            "reference_fps_gate_passed": bool(all_fps) and min(all_fps) >= 45.0,
            "views_below_45_fps": {
                key: value for key, value in fps_by_view.items() if value < 45.0
            },
            "warmed_overview_fps_samples": warmed["fps_samples_observed"],
            "warmed_overview_fps_gate_passed": bool(warmed["fps_samples_observed"])
                and min(warmed["fps_samples_observed"]) >= 45.0,
            "frames_over_500ms_samples_total": sum(all_stalls),
            "all_sampled_frames_over_500ms_zero": bool(all_stalls)
                and all(value == 0 for value in all_stalls),
            "kauo_status": "DATA_BLOCKED",
            "zero_spend": True,
        },
        "reference_views": fixed_views,
        "warmed_overview": warmed,
    }
    index = ROOT / "evidence/goal53/runtime" / f"{args.label}-index.json"
    if index.exists():
        raise FileExistsError(f"Refusing to overwrite existing index: {index}")
    index.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"index": str(index.relative_to(ROOT)), "summary": document["summary"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
