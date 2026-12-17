"""Capture the Goal 53 packaged reference suite with scenario-aware targets."""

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
BASE_CAPTURE = ROOT / "tools/goal53/capture_goal53_packaged_runtime.py"
FUEL_VEHICLE_ID = "1"  # internship_showcase.yaml: fleet.vehicles[0] is fuel_1
VIEW_OVERRIDES = {
    # The recorded CLI dispatches AX101 fuel at sim 755 s and AR401 at 1100 s.
    # The baggage-cart outage backup is runtime vehicle 3. Capture its earlier
    # simulator-assigned AX101 unloading window, before it departs for the later
    # delayed load task. The packaged startup delay is included in this offset.
    "active-aircraft-service": (134.0, "3"),
    "gse-fuel-truck-active": (82.0, FUEL_VEHICLE_ID),
    "gse-fuel-truck-follow-side": (112.0, FUEL_VEHICLE_ID),
}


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
    parser.add_argument("--cinematic-light", action="store_true", help="Measure the warm presentation profile")
    parser.add_argument("--rhi", choices=("default", "d3d11"), default="default")
    parser.add_argument("--view", action="append", help="capture one view ID; repeatable")
    parser.add_argument("--warmed-overview", action="store_true",
                        help="capture the unchanged 35-second warmed Overview sample")
    parser.add_argument("--warmed-overview-only", action="store_true",
                        help="capture only the unchanged 35-second warmed Overview sample")
    parser.add_argument("--minimum-capture-delay", type=float, default=0.0,
                        help="wait at least this many seconds for short views to finish rendering")
    args = parser.parse_args()
    if args.minimum_capture_delay < 0:
        parser.error("minimum capture delay must be nonnegative")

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
    os.environ["RAMPLAB_CAPTURE_CINEMATIC_LIGHT"] = "1" if args.cinematic_light else "0"
    os.environ["RAMPLAB_CAPTURE_WRITE_SHARED_MANIFEST"] = "0"
    os.environ.setdefault("RAMPLAB_CAPTURE_NO_SOUND", "1")
    os.environ.setdefault("RAMPLAB_CAPTURE_CAMERA_DIAGNOSTICS", "0")

    spec = importlib.util.spec_from_file_location("goal53_base_capture", BASE_CAPTURE)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load existing capture harness: {BASE_CAPTURE}")
    capture = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = capture
    spec.loader.exec_module(capture)
    capture.LABEL = args.label
    capture.WRITE_SHARED_CAPTURE_MANIFEST = False

    source_commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    ).strip()
    view_ids = {view[0] for view in capture.VIEWS}
    requested = set(args.view or (set() if args.warmed_overview_only else view_ids))
    unknown = requested - view_ids
    if unknown:
        parser.error("unknown view ID(s): " + ", ".join(sorted(unknown)))

    results = []
    for view in capture.VIEWS:
        view_id, camera, original_delay, debug, speed, *camera_override = view
        if view_id not in requested:
            continue
        delay, vehicle_id = VIEW_OVERRIDES.get(view_id, (original_delay, ""))
        delay = max(delay, args.minimum_capture_delay)
        capture.FOLLOW_VEHICLE_ID = vehicle_id
        result = capture.capture((view_id, camera, delay, debug, speed, *camera_override), source_commit)
        result["screenshot_delay_seconds"] = delay
        result["follow_vehicle_id_override"] = vehicle_id or None
        results.append(result)
        print(json.dumps(result), flush=True)

    warm = None
    if args.warmed_overview or args.warmed_overview_only:
        capture.FOLLOW_VEHICLE_ID = ""
        warm = capture.capture(
            ("warmed30-airport-overview", "Airport Overview", 35.0, False, 10.0),
            source_commit,
        )
        results.append(warm)
        print(json.dumps(warm), flush=True)

    scenario_digest = sha256(scenario)
    fixed_results = [item for item in results if item["id"] != "warmed30-airport-overview"]
    fps_by_view = {
        item["id"]: min(item["fps_samples_observed"])
        for item in fixed_results if item["fps_samples_observed"]
    }
    fps_fails = {key: value for key, value in fps_by_view.items() if value < 45.0}
    stalls = sum(sum(item["frames_over_500ms_samples"]) for item in results)
    project_config = ROOT / "unreal/RampLabViewer/Config/DefaultEngine.ini"
    scalability = ROOT / "unreal/RampLabViewer/Config/DefaultScalability.ini"
    document = {
        "source_commit": source_commit,
        "runtime": "Packaged Win64 Development game",
        "graphics_rhi_override": args.rhi,
        "cinematic_light": args.cinematic_light,
        "runtime_cvars": None,
        "requested_resolution": "1920x1200",
        "scenario": str(scenario.relative_to(ROOT)).replace("\\", "/"),
        "scenario_sha256": scenario_digest,
        "package": str(executable.relative_to(ROOT)).replace("\\", "/"),
        "package_executable_sha256": sha256(executable),
        "project_config_sha256": sha256(project_config),
        "project_scalability_config_sha256": sha256(scalability),
        "complete_fixed_suite": requested == view_ids,
        "summary": {
            "view_count": len(results),
            "reference_fps_min": min(fps_by_view.values(), default=None),
            "reference_fps_max": max(fps_by_view.values(), default=None),
            "views_below_45_fps": fps_fails,
            "frames_over_500ms_samples": stalls,
        },
        "reference_views": results,
    }
    if warm is not None:
        document["warmed_overview"] = warm
        document["summary"]["warmed_overview_fps_samples"] = warm["fps_samples_observed"]
        document["summary"]["warmed_overview_fps_gate_passed"] = bool(
            warm["fps_samples_observed"] and min(warm["fps_samples_observed"]) >= 45.0
        )
    index = ROOT / "evidence/goal53/runtime" / f"{args.label}-index.json"
    index.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"index": str(index.relative_to(ROOT)), "summary": document["summary"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
