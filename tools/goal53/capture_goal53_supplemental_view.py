"""Capture a supplementary packaged-runtime view at a chosen sim time.

This utility uses the same Windows Graphics Capture harness as the fixed Goal
53 suite. It does not change the required camera presets or reference timings.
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
HARNESS = ROOT / "tools/goal53/capture_goal53_packaged_runtime.py"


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
    parser.add_argument("--camera", default="Airport Overview")
    parser.add_argument("--simulation-seconds", type=float, default=800.0)
    parser.add_argument("--playback-speed", type=float, default=10.0)
    parser.add_argument("--label", default="goal53-supplemental-active-overview")
    parser.add_argument("--rhi", choices=("default", "d3d11"), default="default")
    args = parser.parse_args()

    executable = args.executable.resolve()
    scenario = args.scenario.resolve()
    if not executable.is_file():
        parser.error(f"packaged executable not found: {executable}")
    if not scenario.is_file():
        parser.error(f"scenario not found: {scenario}")
    if args.simulation_seconds <= 0 or args.playback_speed <= 0:
        parser.error("simulation seconds and playback speed must be positive")

    os.environ["RAMPLAB_CAPTURE_EXECUTABLE"] = str(executable)
    os.environ["RAMPLAB_CAPTURE_SCENARIO_FILE"] = str(scenario)
    os.environ["RAMPLAB_CAPTURE_LABEL"] = args.label
    os.environ["RAMPLAB_CAPTURE_RHI"] = args.rhi
    os.environ["RAMPLAB_CAPTURE_WRITE_SHARED_MANIFEST"] = "0"
    os.environ["RAMPLAB_CAPTURE_NO_SOUND"] = "1"
    os.environ["RAMPLAB_CAPTURE_CAMERA_DIAGNOSTICS"] = "0"

    spec = importlib.util.spec_from_file_location("goal53_capture_harness", HARNESS)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load capture harness: {HARNESS}")
    harness = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = harness
    spec.loader.exec_module(harness)

    source_commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    ).strip()
    delay = args.simulation_seconds / args.playback_speed
    result = harness.capture(
        (args.label, args.camera, delay, False, args.playback_speed), source_commit
    )
    index = {
        "source_commit": source_commit,
        "runtime": "Packaged Win64 Development game",
        "graphics_rhi_override": args.rhi,
        "runtime_cvars": None,
        "camera": args.camera,
        "mode": "presentation",
        "scenario": str(scenario.relative_to(ROOT)).replace("\\", "/"),
        "scenario_sha256": sha256(scenario),
        "package_executable": str(executable.relative_to(ROOT)).replace("\\", "/"),
        "package_executable_sha256": sha256(executable),
        "target_simulation_seconds": args.simulation_seconds,
        "playback_speed": args.playback_speed,
        "screenshot_delay_seconds": delay,
        "capture": result,
    }
    index_path = ROOT / "evidence/goal53/runtime" / f"{args.label}-index.json"
    index_path.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"index": str(index_path.relative_to(ROOT)), "capture": result}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
